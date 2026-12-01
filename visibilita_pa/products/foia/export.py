"""Export dell'accesso civico (foia-pipeline): schema interno `civic_access/1.0` ed export compatibile con
Accesso Civico Online (`civic_access_aco/1.0`, chiavi italiane del contratto esterno). **Non pubblica nulla**: scrive
in `lavoro/foia/runs/<run_id>/export/`; la pubblicazione e la sede restano decisioni di Fabio (D8, D12).

    .venv/bin/python -m visibilita_pa.products.foia.export --run ID [--previous ID] [--validate]

File scritti:
- `civic_access.json` e `.csv`: una riga per ente (schema interno);
- `forms.csv`: un modulo per riga (sha256, formato, tipo, pagina d'origine);
- `changes.csv`: differenze di campo rispetto al giro `--previous` (FOIA-18);
- `datapackage.json`: descrizione Frictionless dei tre file;
- `aco/`: `enti.json`, `enti.csv`, `moduli.csv`, `moduli/<sha256>.<ext>`, `cambiamenti.csv`, `schema.json`,
  `datapackage.json` e `LEGGIMI.md` (metodo, versione, limiti) con le chiavi della spec 0.1 (analisi-spesa-ict #87,
  § 3-4). È il contenuto di un giro (`giri/AAAA-MM-GG/` della spec): `ultimo/` e la radice si compongono solo alla
  pubblicazione, che non c'è (D8, D12);
- `export-manifest.json`: sha256 dei file, conteggi ed errori di validazione; enti dell'universo, righe in errore
  (non esportate) ed enti senza riga, così un giro incompleto non esporta meno enti senza dirlo.

Ogni riga si valida sul suo schema (`core.contracts.errors` più campi non dichiarati, pattern e intervalli). Le pagine
condivise da più enti portano `shared_page` (FOIA-16). L'esito «violazione» dell'export ACO resta
`non_verificabile` finché il manifest del giro non dichiara la validazione sul gold set (`violation_validated`).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core import contracts  # noqa: E402
from visibilita_pa.products.foia import crawl as C, fetch as F, routing  # noqa: E402

SCHEMA = ("civic_access", "1.0")
ACO_SCHEMA = ("civic_access_aco", "1.0")
ACO_SCHEMA_VERSION = "1.0.0"
REGISTER_FORMATS = ("pdf", "xlsx", "csv", "html")

# mappa degli enum interni → contratto esterno ACO (spec 0.1 § 4)
ACO_OFFICE_TYPE = {"dedicated": "dedicato", "urp": "urp", "protocol": "protocollo", "rpct": "rpct", "other": "altro",
                   "not_indicated": "non_indicato"}
ACO_REGISTER = {"foia_register_present": "presente", "foia_register_stale": "fermo_oltre_6_mesi",
                "foia_register_missing": "assente", "foia_register_undated": "non_verificabile",
                "not_verifiable": "non_verificabile"}
ACO_ROUTING = {"dedicated_office": "ufficio_dedicato", "indicated_office": "ufficio_indicato", "urp": "urp",
               "ipa_pec": "pec_ipa", "not_routable": "non_instradabile"}
ACO_FORM_KIND = {"generalized": "generalizzato", "simple": "semplice", "documentary": "documentale",
                 "review": "riesame", "unknown": "sconosciuto"}
VIOLATION_OUTCOMES = ("foia_office_missing", "foia_office_missing_candidate")
# etichette italiane per la motivazione dell'instradamento (ENT-R30); i dati restano codici
ROUTING_LABELS = {"dedicated_office": "ufficio dedicato all'accesso civico indicato in AT",
                  "indicated_office": "ufficio indicato in AT per le istanze",
                  "urp": "Ufficio relazioni con il pubblico",
                  "ipa_pec": "domicilio digitale dell'ente in IndicePA (ripiego)",
                  "not_routable": "nessun recapito accettabile"}
SOURCE_LABELS = {"at_access_page": "pagina dell'accesso civico", "ipa_unit": "unità organizzativa in IndicePA",
                 "ipa_pec": "IndicePA", "": ""}
MATCH_LABELS = {"entity": "PEC presente in IndicePA per l'ente", "unit": "PEC di un'unità organizzativa in IndicePA",
                "": "PEC non presente in IndicePA"}
# campi confrontati fra due giri (changes.csv) e loro nome nel contratto ACO (cambiamenti.csv)
CHANGE_FIELDS = {"access_page_url": "pagina_accesso_civico", "office_name": "ufficio_nome",
                 "office_type": "ufficio_tipo", "office_pec": "ufficio_pec", "office_email": "ufficio_email",
                 "form_generalized_sha256": "modulo_generalizzato_sha256",
                 "form_simple_sha256": "modulo_semplice_sha256", "register_present": "registro_presente",
                 "register_last_entry": "registro_ultima_voce", "obligation_outcome": "esito_obbligo_ufficio",
                 "register_outcome": "esito_registro", "routing_rule": "instradamento_consigliato",
                 "routing_contact": "instradamento_recapito"}
FORM_COLUMNS = ["entity_id", "kind", "url", "sha256", "format", "bytes", "found_on_url", "measured_on", "run_id"]
ACO_FORM_COLUMNS = ["cf", "url", "sha256", "formato", "tipo", "campi_riconosciuti"]
CHANGE_COLUMNS = ["entity_id", "field", "previous", "current", "previous_run", "current_run"]
ACO_CHANGE_COLUMNS = ["cf", "campo", "valore_precedente", "valore_nuovo", "giro_precedente", "giro"]


def _first(xs) -> str | None:
    xs = [x for x in xs or [] if x]
    return xs[0] if xs else None


def _fmt(f: str) -> str | None:
    f = (f or "").lower()
    if not f:
        return None
    return f if f in REGISTER_FORMATS else "other"


def _form_sha(forms: list[dict], kind: str) -> str | None:
    return next((f["sha256"] for f in forms if f.get("kind") == kind and f.get("sha256")), None)


def record(r: dict, ipa_code: str = "", calibration: dict | None = None) -> dict:
    """Riga dello schema interno da un esito di `crawl.measure` (anche del pilota 0.1, con i campi che ha)."""
    f = r.get("facts") or {}
    ipa = r.get("ipa") or routing.ipa_context(pec=r.get("ipa_pec", ""))
    rt = routing.route(f, ipa, calibration) if calibration or not r.get("routing") else r["routing"]
    forms = r.get("forms") or []
    found = bool(r.get("access_url"))
    reg_state = r.get("register_state") or "not_verifiable"
    return {
        "schema_version": SCHEMA[1], "run_id": r.get("run_id") or "", "entity_id": r["entity_id"],
        "ipa_code": ipa.get("ipa_code") or ipa_code or "", "name": r.get("name", ""),
        "category": r.get("category", ""), "region": r.get("region", ""), "autonomous": bool(r.get("autonomous")),
        "start_url": r.get("start_url", ""), "start_source": r.get("start_source", ""),
        "ipa_pec": r.get("ipa_pec") or ipa.get("pec") or "",
        "access_page_url": r.get("access_url") or None, "office_name": f.get("office_name") or None,
        "office_type": rt["office_type"], "office_pec": _first(f.get("pec")), "office_email": _first(f.get("email")),
        "office_phone": (f.get("contact_block") or {}).get("phone") or None, "online_channel_url": r.get("online_channel_url") or None,
        "rpct_contact": (f.get("rpct") or {}).get("contact") or None,
        "substitute_power_indicated": bool(f.get("has_substitute")),
        "substitute_power_contact": (f.get("substitute") or {}).get("contact") or None,
        "form_generalized_sha256": _form_sha(forms, "generalized"), "form_simple_sha256": _form_sha(forms, "simple"),
        "forms_count": sum(1 for x in forms if x.get("sha256")),
        "register_present": bool(r.get("register_url")) if found else False,
        "register_last_entry": r.get("register_last") or None, "register_format": _fmt(r.get("register_format", ""))
        if r.get("register_url") else None, "register_source": r.get("register_source") or None,
        "obligation_outcome": r.get("outcome", ""), "outcome_reason": r.get("outcome_reason") or None,
        "not_decidable_reason": r.get("not_decidable_reason") or None,
        "missing_elements": list(r.get("missing_elements") or []), "register_outcome": reg_state,
        "routing_rule": rt["rule"], "routing_contact": rt["contact"], "routing_source": rt["contact_source"],
        "routing_ipa_match": rt["ipa_match"], "routing_needs_review": bool(rt["needs_review"]),
        "simple_access_rule": rt["simple_access"]["rule"], "simple_access_contact": rt["simple_access"]["contact"],
        "confidence": {"office": (calibration or {}).get("office"), "routing": rt.get("confidence")},
        "field_confidence_prior": {k: v.get("confidence") for k, v in (f.get("fields") or {}).items()},
        "evidence_url": r.get("evidence_url", ""), "evidence_sha256": r.get("evidence_sha256", ""),
        "evidence_trace_sha256": r.get("evidence_trace_sha256", ""),
        "access_last_modified": r.get("access_last_modified") or None, "field_sources": r.get("field_sources") or {},
        "measured_on": (r.get("measured") or "")[:10], "method_version": r.get("method_version", ""),
        "pipeline_version": r.get("pipeline_version") or C.PILOT_FLOW, "signals": list(r.get("signals") or []),
        "shared_page": False, "shared_with": 0}


def mark_shared(records: list[dict]) -> None:
    by_page = defaultdict(list)
    for x in records:
        if x.get("access_page_url"):
            by_page[x["access_page_url"].rstrip("/")].append(x)
    for xs in by_page.values():
        if len(xs) > 1:
            for x in xs:
                x.update(shared_page=True, shared_with=len(xs) - 1)
                if "shared_page" not in x["signals"]:
                    x["signals"].append("shared_page")


def motivation(x: dict) -> str:
    """Motivazione italiana dell'instradamento consigliato (ENT-R30), dai codici e dalle prove."""
    rule, src = x["routing_rule"], x.get("routing_source", "")
    s = ROUTING_LABELS[rule]
    if src == "at_access_page":
        s += (f" ({SOURCE_LABELS[src]} {x.get('access_page_url') or ''}, sha256 {x.get('evidence_sha256', '')[:12]}, "
              f"visitata il {x['measured_on']})")
    elif src:
        s += f" ({SOURCE_LABELS[src]})"
    if rule in ("dedicated_office", "indicated_office", "urp"):
        s += f"; {MATCH_LABELS[x.get('routing_ipa_match', '')]}"
    if x.get("routing_needs_review"):
        s += "; altri recapiti trovati da verificare"
    return s


def aco_record(x: dict, violation_validated: bool = False) -> dict:
    """Riga del contratto esterno ACO (spec 0.1 § 4) dalla riga interna."""
    out = x["obligation_outcome"]
    esito = ("conforme" if out == "foia_compliant" else
             "violazione" if out in VIOLATION_OUTCOMES and violation_validated else "non_verificabile")
    reg = ACO_REGISTER.get(x["register_outcome"], "non_verificabile") if x.get("access_page_url") else "non_verificabile"
    fmt = x.get("register_format")
    return {"cf": x["entity_id"], "codice_ipa": x.get("ipa_code", ""), "denominazione": x["name"],
            "categoria": x.get("category", ""), "regione": x.get("region", ""), "pec_ipa": x["ipa_pec"],
            "pagina_accesso_civico": x.get("access_page_url"), "ufficio_nome": x.get("office_name"),
            "ufficio_tipo": ACO_OFFICE_TYPE[x["office_type"]], "ufficio_pec": x.get("office_pec"),
            "ufficio_email": x.get("office_email"), "ufficio_telefono": x.get("office_phone"),
            "canale_online": x.get("online_channel_url"), "rpct_recapito": x.get("rpct_contact"),
            "potere_sostitutivo_recapito": x.get("substitute_power_contact"),
            "modulo_generalizzato_sha256": x.get("form_generalized_sha256"),
            "modulo_semplice_sha256": x.get("form_simple_sha256"), "registro_presente": x["register_present"],
            "registro_ultima_voce": x.get("register_last_entry"),
            "registro_formato": ("altro" if fmt == "other" else fmt) if fmt else None,
            "esito_obbligo_ufficio": esito, "esito_registro": reg,
            "instradamento_consigliato": ACO_ROUTING[x["routing_rule"]],
            "instradamento_recapito": x["routing_contact"], "instradamento_motivazione": motivation(x),
            "confidenza": (x.get("confidence") or {}).get("routing"), "prova_sha256": x.get("evidence_sha256", ""),
            "prova_url": x.get("evidence_url", ""), "rilevato_il": x["measured_on"],
            "metodo_versione": f"{x['method_version']}+{x['pipeline_version']}", "schema_versione": ACO_SCHEMA_VERSION}


# --- validazione -------------------------------------------------------------------------------------------

def validate(rows: list[dict], name: str, version: str) -> list[str]:
    """Errori di validazione: sottoinsieme di `core.contracts` più `additionalProperties`, `pattern`, `minimum` e
    `maximum` (anche un livello sotto, per `confidence`)."""
    schema = contracts.load(name, version)
    props = schema.get("properties") or {}
    errs = []
    for i, row in enumerate(rows):
        where = f"[{i}] {row.get('entity_id') or row.get('cf') or ''}"
        errs += [f"{where} {e}" for e in contracts.errors(row, schema)]
        if schema.get("additionalProperties") is False:
            errs += [f"{where} $.{k}: campo non dichiarato" for k in row if k not in props]
        for k, sub in props.items():
            v = row.get(k)
            checks = [(k, v, sub)] + [(f"{k}.{kk}", (v or {}).get(kk), ss) for kk, ss in
                                      (sub.get("properties") or {}).items() if isinstance(v, dict)]
            for path, val, sc in checks:
                if val is None or isinstance(val, bool):
                    continue
                if "pattern" in sc and isinstance(val, str) and not re.search(sc["pattern"], val):
                    errs.append(f"{where} $.{path}: {val!r} non rispetta {sc['pattern']}")
                if isinstance(val, (int, float)):
                    if "minimum" in sc and val < sc["minimum"]:
                        errs.append(f"{where} $.{path}: {val} < {sc['minimum']}")
                    if "maximum" in sc and val > sc["maximum"]:
                        errs.append(f"{where} $.{path}: {val} > {sc['maximum']}")
    return errs


# --- cambiamenti fra giri ----------------------------------------------------------------------------------

def changes(prev: list[dict], cur: list[dict], prev_run: str, cur_run: str) -> list[dict]:
    p = {x["entity_id"]: x for x in prev}
    out = []
    for x in cur:
        y = p.get(x["entity_id"])
        if y is None:
            out.append({"entity_id": x["entity_id"], "field": "entity", "previous": "", "current": "new",
                        "previous_run": prev_run, "current_run": cur_run})
            continue
        for k in CHANGE_FIELDS:
            a, b = y.get(k), x.get(k)
            if (a or None) != (b or None) and not (a in (None, "", False) and b in (None, "", False)):
                out.append({"entity_id": x["entity_id"], "field": k, "previous": "" if a is None else a,
                            "current": "" if b is None else b, "previous_run": prev_run, "current_run": cur_run})
    seen = {x["entity_id"] for x in cur}
    out += [{"entity_id": e, "field": "entity", "previous": "present", "current": "", "previous_run": prev_run,
             "current_run": cur_run} for e in p if e not in seen]
    return out


# --- Frictionless ------------------------------------------------------------------------------------------

def _fields(name: str, version: str) -> list[dict]:
    sc = contracts.load(name, version)
    out = []
    for k, v in sc["properties"].items():
        t = v.get("type")
        t = [x for x in (t if isinstance(t, list) else [t]) if x != "null"][0] if t else "any"
        ftype = {"string": "string", "boolean": "boolean", "integer": "integer", "number": "number",
                 "array": "array", "object": "object"}.get(t, "any")
        fd = {"name": k, "type": ftype}
        if v.get("description"):
            fd["description"] = v["description"]
        enum = [e for e in v.get("enum") or [] if e is not None]
        if enum:
            fd["constraints"] = {"enum": enum}
        out.append(fd)
    return out


def _cols(cols: list[str]) -> list[dict]:
    return [{"name": c, "type": "integer" if c == "bytes" else "string"} for c in cols]


def datapackage(aco: bool = False) -> dict:
    """Descrizione Frictionless Data Package dei file dell'export (interno o ACO)."""
    if aco:
        return {"name": "accesso-civico", "title": "Open data accesso civico (contratto Accesso Civico Online)",
                "licenses": [{"name": "CC-BY-4.0", "path": "https://creativecommons.org/licenses/by/4.0/"}],
                "resources": [
                    {"name": "enti", "path": "enti.csv", "format": "csv", "schema": {"fields": _fields(*ACO_SCHEMA)}},
                    {"name": "moduli", "path": "moduli.csv", "format": "csv", "schema": {"fields": _cols(ACO_FORM_COLUMNS)}},
                    {"name": "cambiamenti", "path": "cambiamenti.csv", "format": "csv",
                     "schema": {"fields": _cols(ACO_CHANGE_COLUMNS)}}]}
    return {"name": "civic-access", "title": "Accesso civico: uffici, recapiti, moduli e registri (schema interno 1.0)",
            "licenses": [{"name": "CC-BY-4.0", "path": "https://creativecommons.org/licenses/by/4.0/"}],
            "resources": [
                {"name": "civic_access", "path": "civic_access.csv", "format": "csv",
                 "schema": {"fields": _fields(*SCHEMA)}},
                {"name": "forms", "path": "forms.csv", "format": "csv", "schema": {"fields": _cols(FORM_COLUMNS)}},
                {"name": "changes", "path": "changes.csv", "format": "csv", "schema": {"fields": _cols(CHANGE_COLUMNS)}}]}


# --- scrittura ---------------------------------------------------------------------------------------------

def _csv_value(v):
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False, sort_keys=True)
    if isinstance(v, bool):
        return "true" if v else "false"
    return "" if v is None else v


def write_csv(path: Path, rows: list[dict], cols: list[str]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: _csv_value(r.get(k)) for k in cols})


def build(run_id: str, previous: str = "", violation_validated: bool | None = None,
          calibration: dict | None = None) -> dict:
    """Righe interne, ACO, moduli e cambiamenti di un giro, con gli errori di validazione."""
    results = C.load_results(run_id)
    manifest = C.read_manifest(run_id)
    if violation_validated is None:
        violation_validated = bool(manifest.get("violation_validated"))
    codes = {}
    ipa_p = C.latest("ipa/enti-*.csv")
    if ipa_p and any(not (r.get("ipa") or {}).get("ipa_code") for r in results):
        codes = {cf: v["ipa_code"] for cf, v in C.ipa_index(ipa_p).items()}
    recs = [record(r, codes.get(r["entity_id"], ""), calibration) for r in results]
    for x in recs:
        x["run_id"] = x["run_id"] or run_id
    mark_shared(recs)
    forms = [{**fm, "entity_id": r["entity_id"], "measured_on": (r.get("measured") or "")[:10], "run_id": run_id}
             for r in results for fm in r.get("forms") or [] if fm.get("sha256")]
    aco = [aco_record(x, violation_validated) for x in recs]
    ch = []
    if previous:
        prev = [record(r, codes.get(r["entity_id"], ""), calibration) for r in C.load_results(previous)]
        ch = changes(prev, recs, previous, run_id)
    errs = validate(recs, *SCHEMA) + validate(aco, *ACO_SCHEMA)
    return {"records": recs, "aco": aco, "forms": forms, "changes": ch, "errors": errs,
            "violation_validated": violation_validated, "coverage": coverage(run_id, manifest, len(recs))}


def coverage(run_id: str, manifest: dict, exported: int) -> dict:
    """Enti dell'universo del giro, righe per stato ed enti senza riga: le righe in errore (eccezioni del codice,
    `status=error`) non si esportano, e qui si contano."""
    st = C.row_status(run_id)
    ents = C.run_dir(run_id) / "entities.json"
    universe = len(json.loads(ents.read_text(encoding="utf-8"))) if ents.exists() else manifest.get("entities")
    rows = sum(st.values())
    return {"entities_in_universe": universe, "rows": rows, "error_rows": st.get("error", 0),
            "exported": exported, "entities_without_row": (universe - rows) if isinstance(universe, int) else None}


def readme(run_id: str, b: dict, manifest: dict) -> str:
    """LEGGIMI.md dell'export ACO (spec 0.1 § 3: metodo, versione, limiti)."""
    recs = b["records"]
    days = sorted({x["measured_on"] for x in recs if x.get("measured_on")})
    versions = sorted({f"{x['method_version']}+{x['pipeline_version']}" for x in recs})
    cov = {k: "?" if v is None else v for k, v in b["coverage"].items()}
    lines = [
        f"# Accesso civico: giro {run_id}", "",
        "Export compatibile con Accesso Civico Online (spec open data 0.1, analisi-spesa-ict #87). **Non pubblicato.**",
        "", "## Giro",
        f"- Misura: {days[0] if days else '-'} → {days[-1] if days else '-'} (data reale di visita, UTC).",
        f"- Versioni del metodo: {', '.join(versions) or '-'}; schema {ACO_SCHEMA_VERSION}.",
        f"- Enti esportati: {cov['exported']} su {cov['entities_in_universe']} dell'universo; righe in errore non "
        f"esportate: {cov['error_rows']}; enti senza riga: {cov['entities_without_row']}.",
        f"- Codice: {(manifest.get('code') or {}).get('commit', '') or 'non registrato'}.", "",
        "## Metodo", "",
        "METODO.md, sezione «Accesso civico: pipeline» (repository visibilita-pa): partenza dalla sezione AT, link",
        "«Accesso civico», sotto-pagine semplice e generalizzato, registro degli accessi (file più recente), moduli",
        "archiviati per sha256, instradamento consigliato (catena ufficio dedicato > ufficio indicato > URP > PEC IPA).",
        "", "## Limiti", "",
        "- `esito_obbligo_ufficio` vale `violazione` solo dopo la validazione sul gold set; prima è `non_verificabile`"
        + (" (validazione dichiarata per questo giro)." if b["violation_validated"] else " (non ancora validata)."),
        "- `confidenza` è vuota finché non c'è la taratura sul gold set: ACO usa allora `pec_ipa` (ENT-R52).",
        "- Un errore tecnico (rete, 5xx, 403/429, limiti per ente, host fermo) dà `non_verificabile`, mai un'omissione.",
        "- Niente `enti.parquet`, `rpct_nome` né `potere_sostitutivo_nome` (nessun nome di persona); `ufficio_tipo`",
        "  ha anche `altro`; in più `instradamento_recapito` e `instradamento_motivazione` (differenze da riportare",
        "  nella spec con l'ok di Fabio, D12).",
        "- Questo è il contenuto di un giro (`giri/AAAA-MM-GG/`); `ultimo/` e `cambiamenti.csv` della radice si",
        "  compongono alla pubblicazione, che non c'è ancora.",
        "", "Licenza CC BY 4.0.", ""]
    return "\n".join(lines)


def write(run_id: str, b: dict, out: Path | None = None) -> Path:
    out = out or C.run_dir(run_id) / "export"
    (out / "aco" / "moduli").mkdir(parents=True, exist_ok=True)
    recs, aco = b["records"], b["aco"]
    (out / "civic_access.json").write_text(json.dumps(recs, ensure_ascii=False, indent=0), encoding="utf-8")
    write_csv(out / "civic_access.csv", recs, list(contracts.load(*SCHEMA)["properties"]))
    write_csv(out / "forms.csv", b["forms"], FORM_COLUMNS)
    write_csv(out / "changes.csv", b["changes"], CHANGE_COLUMNS)
    (out / "datapackage.json").write_text(json.dumps(datapackage(), ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "aco" / "enti.json").write_text(json.dumps(aco, ensure_ascii=False, indent=0), encoding="utf-8")
    write_csv(out / "aco" / "enti.csv", aco, list(contracts.load(*ACO_SCHEMA)["properties"]))
    write_csv(out / "aco" / "moduli.csv", [{"cf": f["entity_id"], "url": f["url"], "sha256": f["sha256"],
                                            "formato": f.get("format", ""),
                                            "tipo": ACO_FORM_KIND.get(f.get("kind", ""), "sconosciuto"),
                                            "campi_riconosciuti": ""} for f in b["forms"]], ACO_FORM_COLUMNS)
    write_csv(out / "aco" / "cambiamenti.csv",
              [{"cf": c["entity_id"], "campo": CHANGE_FIELDS.get(c["field"], c["field"]),
                "valore_precedente": c["previous"], "valore_nuovo": c["current"], "giro_precedente": c["previous_run"],
                "giro": c["current_run"]} for c in b["changes"]], ACO_CHANGE_COLUMNS)
    for f in b["forms"]:
        blob = F.blob_path(f["sha256"])
        dst = out / "aco" / "moduli" / f"{f['sha256']}.{f.get('format') or 'bin'}"
        if blob.exists() and not dst.exists():
            shutil.copyfile(blob, dst)
    shutil.copyfile(contracts.SCHEMAS_DIR / ACO_SCHEMA[0] / f"{ACO_SCHEMA[1]}.schema.json", out / "aco" / "schema.json")
    (out / "aco" / "LEGGIMI.md").write_text(readme(run_id, b, C.read_manifest(run_id)), encoding="utf-8")
    (out / "aco" / "datapackage.json").write_text(json.dumps(datapackage(aco=True), ensure_ascii=False, indent=1),
                                                  encoding="utf-8")
    files = {}
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name != "export-manifest.json":
            files[str(p.relative_to(out))] = hashlib.sha256(p.read_bytes()).hexdigest()
    man = {"run_id": run_id, "created": C.now(), "published": False, "schema": "/".join(SCHEMA),
           "aco_schema": "/".join(ACO_SCHEMA), "aco_schema_version": ACO_SCHEMA_VERSION,
           "violation_validated": b["violation_validated"], "entities": len(recs), "forms": len(b["forms"]),
           "changes": len(b["changes"]), "validation_errors": len(b["errors"]), **b["coverage"],
           "obligation_outcomes": dict(Counter(x["obligation_outcome"] for x in recs)),
           "aco_obligation_outcomes": dict(Counter(x["esito_obbligo_ufficio"] for x in aco)),
           "routing_rules": dict(Counter(x["routing_rule"] for x in recs)),
           "office_types": dict(Counter(x["office_type"] for x in recs)),
           "shared_pages": sum(1 for x in recs if x["shared_page"]), "files": files}
    (out / "export-manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--previous", default="")
    ap.add_argument("--validate", action="store_true", help="esce con 1 se ci sono errori di validazione")
    ap.add_argument("--calibration", default="", help="JSON {campo o regola: precisione tarata 0-1} dal gold set")
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    cal = json.loads(Path(a.calibration).read_text(encoding="utf-8")) if a.calibration else None
    b = build(a.run, a.previous, calibration=cal)
    out = write(a.run, b, Path(a.out) if a.out else None)
    print(f"{len(b['records'])} enti, {len(b['forms'])} moduli, {len(b['changes'])} cambiamenti -> {out}")
    print(f"errori di validazione: {len(b['errors'])}")
    cov = b["coverage"]
    if cov["error_rows"] or cov["entities_without_row"]:
        print(f"attenzione: {cov['error_rows']} righe in errore non esportate, {cov['entities_without_row']} enti "
              f"dell'universo senza riga")
    for e in b["errors"][:20]:
        print("  " + e)
    return 1 if a.validate and b["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
