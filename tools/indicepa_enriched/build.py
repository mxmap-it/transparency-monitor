"""IndicePA arricchito: rilascio mensile che unisce ciò che i progetti sanno sugli enti oltre a IndicePA.

Issue: mxmap-it/transparency-monitor#4. Metodo: indicepa-enriched-1.0 (schema 1.0.0).

Legge SOLO file pubblicati o versionati dei progetti (elenco in inputs.json, con sha256 calcolato a ogni giro) e
non scrive mai negli altri repository. Scrive nella cartella del rilascio:

  cf_ipa_bridge.csv         ponte CF <-> codice IPA, una riga per coppia e fonte, con relazione e livello
  entities.csv              una riga per ente: anagrafica IndicePA pura (colonne ipa_*) e un valore scelto per campo
  values.csv.gz             formato lungo: ente, campo, valore, progetto, fonte, data, livello, versione del metodo
  conflicts.csv             stesso campo, valori diversi fra progetti, con la regola che sceglie
  ipa_discrepancies.csv     differenze con IndicePA, una per riga, pronte come raccomandazioni ad AgID
  indicators.csv            tema 10: indicatori per ente non anagrafici (SIOPE, PVL)
  geo_osm.csv               parti derivate da OpenStreetMap (ODbL), file separato con la sua licenza
  inputs/                   copie degli ingressi non versionati altrove (office-map, legacy-govit)
  *.parquet, *.jsonl.gz     gli stessi dati in Parquet e JSON Lines
  datapackage.json          descrizione Frictionless; schema.json (JSON Schema 1.0.0); CHANGES.csv; manifest.json

Uso (dalla radice del repository, con la .venv):
  nice .venv/bin/python tools/indicepa_enriched/build.py --release 2026-12
  nice .venv/bin/python tools/indicepa_enriched/build.py --release 2026-12 --inputs-dir DIR   # copie congelate
  nice .venv/bin/python tools/indicepa_enriched/build.py --release 2026-12 --check             # rifà e confronta sha256

Deterministico: stessi ingressi, stessi byte nei CSV (i Parquet dipendono dalla versione di DuckDB).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
METHOD = "indicepa-enriched-1.0"
SCHEMA_VERSION = "1.0.0"
LEVELS = {"V": 3, "R": 2, "candidato": 1}
csv.field_size_limit(10**9)

# ---------------------------------------------------------------------------------------------------------------
# Catalogo dei campi: nome (inglese), tema, descrizione (italiano). L'ordine è quello delle colonne di entities.csv.
FIELDS = [
    ("name", 0, "denominazione dell'ente"),
    ("category_code", 0, "codice categoria IndicePA (L6 comune, L33 scuola…)"),
    ("pec", 0, "PEC dell'ente dichiarata in IndicePA"),
    ("expand_included", 1, "fuori IndicePA: dovrebbe esserci (true) o no (false), secondo indicepa-expand"),
    ("expand_reason", 1, "motivo di indicepa-expand (codice)"),
    ("expand_rule_id", 1, "regola di indicepa-expand che ha deciso"),
    ("expand_flags", 1, "segnalazioni di indicepa-expand"),
    ("parent_ipa_code", 2, "codice IPA dell'ente padre, successore o ente collegato"),
    ("parent_cf", 2, "codice fiscale dell'ente padre, successore o ente collegato"),
    ("parent_relation", 2, "relazione con l'ente padre: office_of, successor, unit_of, same_entity, linked_to"),
    ("art2bis_basis", 3, "categoria art. 2-bis d.lgs. 33/2013, normalizzata (c1, c2a, c2b, c3)"),
    ("art2bis_type", 3, "tipo di soggetto secondo l'analisi dell'ambito soggettivo"),
    ("art2bis_outcome", 3, "esito dell'ambito soggettivo (includere, escludere, incerto…)"),
    ("public_control_chain", 3, "catena di controllo pubblico"),
    ("listed_securities", 3, "titoli quotati (ISIN), separati da punto e virgola"),
    ("analysis_url", 3, "URL della scheda di analisi"),
    ("mef_public_share", 3, "quota pubblica diretta dichiarata al MEF (censimento 2023), %"),
    ("mef_control_type", 3, "tipo di controllo dichiarato al MEF"),
    ("public_share_declared", 3, "quota pubblica dichiarata (società ICT), %"),
    ("ict_company_class", 3, "classe della società ICT pubblica (in-house, controllata…)"),
    ("legal_status", 3, "stato giuridico (fonte ANAC/AUSA)"),
    ("website", 4, "sito istituzionale (host)"),
    ("website_status", 4, "stato del sito .gov.it dichiarato in IndicePA (replaced, not_found, resolves)"),
    ("website_successor", 4, "sito che sostituisce il .gov.it scaduto"),
    ("site_diagnosis", 4, "diagnosi dell'indisponibilità persistente (D1 dominio inesistente … D7)"),
    ("mail_domain", 4, "dominio di posta usato (mxmap.it)"),
    ("mail_domain_source", 4, "via che ha trovato il dominio di posta"),
    ("at_url", 5, "URL della sezione Amministrazione trasparente"),
    ("at_art9_class", 5, "esito art. 9 normalizzato: accessible, blocked_robots, noindex, blocked_waf, other"),
    ("at_outcome", 5, "esito della misura AT come lo scrive il progetto"),
    ("at_platform", 5, "piattaforma della sezione AT"),
    ("at_measured_on", 5, "data della misura AT"),
    ("at_url_declared_wrong", 5, "URL AT dichiarato nei file L.190 risultato errato (true/false)"),
    ("civic_access_pec", 6, "PEC per l'accesso civico (o PEC dell'ente se assente in IndicePA)"),
    ("civic_access_email", 6, "email dedicata all'accesso civico"),
    ("civic_access_form", 6, "modulo online per l'accesso civico (sì/no)"),
    ("civic_access_page_url", 6, "pagina «Accesso civico» della sezione AT"),
    ("access_register_url", 6, "registro degli accessi"),
    ("rpct_name", 6, "nome dell'RPCT come pubblicato nella pagina d'origine (con fonte e data)"),
    ("civic_access_recipient_ipa_code", 6, "codice IPA dell'ente a cui indirizzare la richiesta"),
    ("mail_provider", 7, "fornitore di posta"),
    ("sovereignty_bucket", 7, "giurisdizione del fornitore di posta (bucket mxmap.it)"),
    ("mx_jurisdiction", 7, "giurisdizione dei server MX"),
    ("mx_records", 7, "record MX"),
    ("gateway", 7, "gateway di posta"),
    ("dkim_tenant", 7, "tenant cloud dedotto dal DKIM (prova di tenant)"),
    ("spf_includes", 7, "include SPF"),
    ("mail_confidence", 7, "confidenza della classificazione della posta (0-1)"),
    ("region", 8, "regione"),
    ("province", 8, "provincia (sigla)"),
    ("istat_municipality_code", 8, "codice ISTAT del comune"),
]
FIELD_THEME = {f: t for f, t, _ in FIELDS}
THEMES = {0: "anagrafica", 1: "esistenza", 2: "legami", 3: "ambito soggettivo", 4: "sito e dominio",
          5: "sezione AT", 6: "accesso civico", 7: "posta", 8: "geografia", 9: "discrepanze", 10: "indicatori"}

# Regola di scelta per il valore di entities.csv: livello più alto, poi l'ordine dei progetti (proposta, issue #4 § 6:
# transparency-monitor canonico per sito e sezione AT, mxmap.it per la posta, analisi-spesa-ict per l'analisi giuridica).
DEFAULT_ORDER = ["transparency-monitor", "analisi-spesa-ict", "indicepa", "mxmap.it"]
FIELD_ORDER = {
    "art2bis_basis": ["analisi-spesa-ict", "transparency-monitor"],
    "website": ["transparency-monitor", "indicepa", "analisi-spesa-ict", "mxmap.it"],
    "mail_domain": ["mxmap.it"],
    "name": ["indicepa", "transparency-monitor", "analisi-spesa-ict", "mxmap.it"],
    "category_code": ["indicepa", "mxmap.it"],
    "region": ["indicepa", "mxmap.it", "transparency-monitor", "analisi-spesa-ict"],
    "province": ["indicepa", "mxmap.it", "transparency-monitor"],
    "istat_municipality_code": ["indicepa", "mxmap.it"],
}
# campi confrontati fra progetti (IndicePA esclusa: le differenze con IndicePA vanno in ipa_discrepancies)
CONFLICT_FIELDS = ["website", "at_url", "at_art9_class", "art2bis_basis", "parent_ipa_code", "region"]
ART9_CLASSES = {"accessible", "blocked_robots", "noindex", "blocked_waf"}
CONFLICT_RULE = {
    "website": "vale transparency-monitor (fonte canonica del sito istituzionale, #4 § 6); poi livello più alto",
    "at_url": "confronto sull'host (stesso host e pagina diversa non è conflitto); vale transparency-monitor se ha "
              "misurato (fonte canonica AT, #4 § 3); altrimenti analisi-spesa-ict",
    "at_art9_class": "confronto solo fra esiti art. 9 (accessible, blocked_robots, noindex, blocked_waf); vale "
                     "transparency-monitor (misura più recente); la differenza può essere un cambiamento reale fra il "
                     "3/11 e la misura del monitor, o una differenza di metodo (controprova residenziale)",
    "art2bis_basis": "vale il livello più alto; a parità, analisi-spesa-ict (analisi giuridica per ente con prove)",
    "parent_ipa_code": "vale il livello più alto; a parità, transparency-monitor (office-map e indicepa-expand)",
    "region": "vale il livello più alto; a parità, l'ordine indicepa, mxmap.it, transparency-monitor, analisi-spesa-ict",
}


# ---------------------------------------------------------------------------------------------------------------
def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git_info(path: Path) -> dict:
    """Commit dell'ultimo cambiamento del file nel suo repository, se versionato."""
    try:
        d = path.parent
        top = subprocess.run(["git", "-C", str(d), "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                             check=True).stdout.strip()
        rel = os.path.relpath(path, top)
        tracked = subprocess.run(["git", "-C", top, "ls-files", "--error-unmatch", rel], capture_output=True).returncode == 0
        if not tracked:
            return {"git_tracked": False}
        c = subprocess.run(["git", "-C", top, "log", "-1", "--format=%H %cs", "--", rel], capture_output=True,
                           text=True).stdout.split()
        return {"git_tracked": True, "git_commit": c[0] if c else "", "git_date": c[1] if len(c) > 1 else ""}
    except Exception:  # noqa: BLE001
        return {"git_tracked": False}


def clean(v) -> str:
    if v is None:
        return ""
    v = str(v).strip()
    return "" if v.lower() in ("null", "none", "nan") else v


def host(u: str) -> str:
    u = clean(u).lower()
    if not u:
        return ""
    u = re.sub(r"^[a-z]+://", "", u).split("/")[0].split("?")[0].split("#")[0].split(":")[0].strip(".")
    return u[4:] if u.startswith("www.") else u


def at_norm(u: str) -> str:
    u = clean(u).lower()
    if not u:
        return ""
    u = re.sub(r"^[a-z]+://", "", u).split("#")[0]
    u = u[4:] if u.startswith("www.") else u
    h, _, p = u.partition("/")
    h = h.split(":")[0]
    return (h + "/" + p).rstrip("/")


def art2bis_norm(t: str) -> str:
    t = clean(t)
    if "quotate sono escluse" in t:
        return "excluded_listed"
    m = re.search(r"c\.\s*([123])(?:[^;()]*?lett\.\s*([a-c]))?", t)
    if not m or "non determinabile" in t:
        return ""
    return "c" + m.group(1) + (m.group(2) or "")


def conf_level(c: str) -> str:
    """Livelli dei progetti → V/R/candidato (LEGGIMI § Livelli)."""
    c = clean(c).lower()
    if c in ("v", "confirmed", "a"):
        return "V"
    if c in ("r", "measured", "b", "alta"):
        return "R"
    return "candidato"


ART9_TM = {"indexable": "accessible", "blocked_robots_section": "blocked_robots", "blocked_noindex": "noindex",
           "blocked_waf_ua": "blocked_waf", "blocked_challenge": "blocked_waf", "datacenter_blocked": "blocked_waf",
           "not_decidable": "other"}
ART9_ASI = {"accessibile": "accessible", "bloccato da robots.txt": "blocked_robots", "noindex": "noindex",
            "bloccato da WAF/anti-bot": "blocked_waf"}
GENERIC_MAIL = re.compile(r"(pec|legalmail|postacert|cert|arubapec|gmail|libero|virgilio|tiscali|hotmail|outlook|"
                          r"yahoo|alice|pecsicura|registerpec|sicurezzapostale|actaliscertymail|poste)\b")


# ---------------------------------------------------------------------------------------------------------------
class Inputs:
    def __init__(self, inputs_dir: Path | None):
        cfg = json.loads((HERE / "inputs.json").read_text(encoding="utf-8"))
        self.roots = cfg["roots"]
        self.items = {i["id"]: i for i in cfg["inputs"]}
        self.inputs_dir = inputs_dir
        self.meta: dict[str, dict] = {}

    def root(self, project: str) -> Path:
        r = self.roots[project]
        v = os.environ.get(r["env"], r["default"])
        p = Path(v)
        return p if p.is_absolute() else (ROOT / p)

    def path(self, iid: str) -> Path:
        it = self.items[iid]
        if self.inputs_dir:
            suf = "".join(Path(it["path"]).suffixes[-2:]) if it["path"].endswith(".gz") else Path(it["path"]).suffix
            return self.inputs_dir / f"{iid}{suf}"
        return self.root(it["project"]) / it["path"]

    def open(self, iid: str) -> Path:
        p = self.path(iid)
        if not p.exists():
            sys.exit(f"ingresso mancante: {iid} → {p} (scaricabile da {self.items[iid]['url']})")
        if iid not in self.meta:
            it = self.items[iid]
            m = {"id": iid, "project": it["project"], "description": it["description"], "url": it["url"],
                 "path": it["path"], "date": it["date"], "method": it.get("method", ""),
                 "license": it.get("license", self.roots[it["project"]]["license"]),
                 "sha256": sha256_file(p), "bytes": p.stat().st_size}
            if not self.inputs_dir:
                m.update(git_info(p))
            self.meta[iid] = m
        return p

    def csv(self, iid: str, delimiter: str = ",") -> list[dict]:
        p = self.open(iid)
        op = gzip.open if str(p).endswith(".gz") else open
        with op(p, "rt", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f, delimiter=delimiter))

    def json(self, iid: str):
        return json.loads(self.open(iid).read_text(encoding="utf-8"))

    def xlsx(self, iid: str) -> list[dict]:
        import duckdb  # lettura del dataset «Enti» di IndicePA (xlsx) senza dipendenze nuove
        p = self.open(iid)
        con = duckdb.connect()
        ext = ROOT / "lavoro" / "duckdb-ext"
        ext.mkdir(parents=True, exist_ok=True)
        con.execute(f"SET extension_directory='{ext}'")
        con.execute("INSTALL excel; LOAD excel")
        cur = con.execute(f"SELECT * FROM read_xlsx('{p}', all_varchar=true)")
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]


# ---------------------------------------------------------------------------------------------------------------
class Release:
    def __init__(self, inp: Inputs, release: str):
        self.inp = inp
        self.release = release
        self.values: list[tuple] = []        # (entity_id, field, value, project, source_id, source_ref, date, level, method)
        self.bridge: list[dict] = []
        self.discrepancies: list[dict] = []
        self.indicators: list[tuple] = []
        self.geo: list[dict] = []
        self.ipa: dict[str, dict] = {}       # cf -> riga IndicePA
        self.ipa_by_code: dict[str, dict] = {}
        self.entity_ids: set[str] = set()
        self.cf_by_code: dict[str, tuple[str, str]] = {}  # codice IPA non in IndicePA -> (cf, via)

    # -- valori ---------------------------------------------------------------------------------------------
    def add(self, eid, field, value, project, source_id, date, level, method="", ref=""):
        value = clean(value)
        if not eid or value == "":
            return
        self.entity_ids.add(eid)
        self.values.append((eid, field, value, project, source_id, clean(ref), date, level, method))

    def eid_cf(self, cf: str) -> str:
        cf = clean(cf).upper()
        return cf if cf and cf != "00000000000" else ""

    def eid_code(self, code: str) -> str:
        code = clean(code)
        if not code:
            return ""
        r = self.ipa_by_code.get(code) or self.ipa_by_code.get(code.lower())
        if r:
            return r["cf"] or f"ipa:{r['code']}"
        if code in self.cf_by_code:
            return self.cf_by_code[code][0]
        return f"ipa:{code}"

    # -- 0. IndicePA -----------------------------------------------------------------------------------------
    def load_ipa(self):
        it = self.inp.items["ipa_entities"]
        rows = self.inp.xlsx("ipa_entities")
        adm = {r["cod_amm"]: r for r in self.inp.csv("ipa_administrations", "\t")}
        for r in rows:
            r = {k: clean(v) for k, v in r.items()}
            code, cf = r["Codice_IPA"], r["Codice_fiscale_ente"].upper()
            a = adm.get(code, {})
            pec = next((r[f"Mail{i}"] for i in range(1, 6) if r.get(f"Tipo_Mail{i}", "").lower() == "pec"), "")
            rec = {"code": code, "cf": cf, "row": r, "pec": pec, "region": clean(a.get("Regione")),
                   "province": clean(a.get("Provincia")), "municipality": clean(a.get("Comune"))}
            self.ipa_by_code[code] = rec
            self.ipa_by_code.setdefault(code.lower(), rec)
            if cf:
                self.ipa[cf] = rec
        d, s = it["date"], "ipa_entities"
        for code, rec in sorted((k, v) for k, v in self.ipa_by_code.items() if k == v["code"]):
            eid = rec["cf"] or f"ipa:{code}"
            r = rec["row"]
            self.add(eid, "name", r["Denominazione_ente"], "indicepa", s, d, "V", "dump IndicePA")
            self.add(eid, "category_code", r["Codice_Categoria"], "indicepa", s, d, "V", "dump IndicePA")
            self.add(eid, "pec", rec["pec"], "indicepa", s, d, "V", "dump IndicePA")
            self.add(eid, "website", host(r["Sito_istituzionale"]), "indicepa", s, d, "V", "dump IndicePA")
            self.add(eid, "istat_municipality_code", r["Codice_comune_ISTAT"], "indicepa", s, d, "V", "dump IndicePA")
            self.add(eid, "region", rec["region"], "indicepa", "ipa_administrations", d, "V", "dump IndicePA")
            self.add(eid, "province", rec["province"], "indicepa", "ipa_administrations", d, "V", "dump IndicePA")
            if rec["cf"]:
                self.bridge.append({"cf": rec["cf"], "ipa_code": code, "relation": "entity", "ipa_ou_code": "",
                                    "ipa_ou_name": "", "project": "indicepa", "source_id": s, "level": "V",
                                    "note": "Codice_fiscale_ente del dataset Enti"})

    # -- ponte: SFE e UO -------------------------------------------------------------------------------------
    def load_sfe(self):
        ou = {}
        domains = defaultdict(set)
        for r in self.inp.csv("ipa_ou", "\t"):
            ou[(r["cod_amm"], r["cod_uni_ou"])] = r["des_ou"]
            for k in ("mail1", "mail2", "mail3", "mail_resp"):
                m = clean(r.get(k)).lower()
                if "@" in m:
                    dm = m.split("@", 1)[1]
                    if not GENERIC_MAIL.search(dm):
                        domains[dm].add(r["cod_amm"])
        self.ou_domains = domains
        seen = set()
        for r in self.inp.csv("ipa_sfe", "\t"):
            cf, code = clean(r["cf"]).upper(), clean(r["cod_amm"])
            if not cf or code not in self.ipa_by_code:
                continue
            ent = self.ipa_by_code[code]
            if cf == ent["cf"] or (cf, code) in seen:
                continue
            seen.add((cf, code))
            self.bridge.append({"cf": cf, "ipa_code": code, "relation": "office_sfe", "ipa_ou_code": r["cod_uni_ou"],
                                "ipa_ou_name": ou.get((code, r["cod_uni_ou"]), clean(r["des_ou"])),
                                "project": "indicepa", "source_id": "ipa_sfe", "level": "V",
                                "note": f"CF di un'unità di fatturazione dell'ente (verificato il {clean(r['dt_verifica_cf'])})"})

    # -- 1-5. transparency-monitor -----------------------------------------------------------------------------
    def load_expand(self):
        for sid in ("tm_expand_extension", "tm_expand_not_included"):
            it = self.inp.items[sid]
            d, m = it["date"], it["method"]
            for r in self.inp.csv(sid):
                eid = self.eid_cf(r["cf"])
                if not eid:
                    continue
                lv = conf_level(r["confidence"])
                P = "transparency-monitor"
                self.add(eid, "name", r["name"], P, sid, d, "V", m)
                self.add(eid, "expand_included", r["included"], P, sid, d, lv, m)
                self.add(eid, "expand_reason", r["reason"], P, sid, d, lv, m)
                self.add(eid, "expand_rule_id", r["rule_id"], P, sid, d, lv, m, r["rule_evidence"][:500])
                self.add(eid, "expand_flags", r["flags"], P, sid, d, lv, m)
                if r["parent_ipa_code"] or r["parent_cf"]:
                    plv = "V" if r["office_match"] == "ipa_sfe" else lv
                    self.add(eid, "parent_ipa_code", r["parent_ipa_code"], P, sid, d, plv, m)
                    self.add(eid, "parent_cf", r["parent_cf"], P, sid, d, plv, m)
                    self.add(eid, "parent_relation", r["parent_relation"] or "office_of", P, sid, d, plv, m)
                    if r["parent_ipa_code"]:
                        self.bridge.append({"cf": eid, "ipa_code": r["parent_ipa_code"],
                                            "relation": r["parent_relation"] or "office_of", "ipa_ou_code": "",
                                            "ipa_ou_name": "", "project": P, "source_id": sid, "level": plv,
                                            "note": f"{r['reason']}; {r['rule_id']}; office_match={r['office_match']}"})
                self.add(eid, "art2bis_basis", art2bis_norm(r["transparency_basis"]), P, sid, d, lv, m,
                         r["transparency_basis"])
                self.add(eid, "mef_public_share", r["mef_public_share"], P, sid, d, "V", m)
                self.add(eid, "mef_control_type", r["mef_control_type"], P, sid, d, "V", m)
                self.add(eid, "legal_status", r["legal_status"], P, sid, d, "V", m)
                self.add(eid, "website", host(r["website"]), P, sid, d, conf_level(r["website_confidence"]), m,
                         r["website_check"])
                self.add(eid, "at_url", r["at_section_url"], P, sid, d, "candidato", m, r["at_section_source"])
                self.add(eid, "region", r["region"], P, sid, d, "V", m)
                if r["included"] == "true" and eid not in self.ipa:
                    self.discrepancy(eid, "missing_entity", "iscrizione", "", r["name"], P, sid, it["url"], d, lv,
                                     f"motivo {r['reason']}, regola {r['rule_id']}; base IPA: {r['ipa_basis']}")

    def load_office_map(self):
        sid = "tm_office_map"
        it = self.inp.items[sid]
        for r in self.inp.csv(sid):
            eid = self.eid_cf(r["office_cf"])
            if not eid:
                continue
            lv = "V" if r["match"] == "ipa_sfe" else "candidato"
            rel = "office_of" if r["autonomy"] == "office" else "linked_to"
            P = "transparency-monitor"
            self.add(eid, "name", r["office_name"], P, sid, it["date"], "V", it["method"])
            self.add(eid, "parent_ipa_code", r["parent_ipa_code"], P, sid, it["date"], lv, it["method"], r["source"])
            self.add(eid, "parent_cf", r["parent_cf"], P, sid, it["date"], lv, it["method"])
            self.add(eid, "parent_relation", rel, P, sid, it["date"], lv, it["method"])
            self.bridge.append({"cf": eid, "ipa_code": r["parent_ipa_code"], "relation": rel, "ipa_ou_code": "",
                                "ipa_ou_name": "", "project": P, "source_id": sid, "level": lv,
                                "note": f"match={r['match']}; {r['source']}; {r['basis']}".strip("; ")})

    def load_legacy(self):
        sid = "tm_legacy_govit"
        it = self.inp.items[sid]
        for r in self.inp.csv(sid):
            eid = self.eid_cf(r["cf"]) or self.eid_code(r["ipa_code"])
            P = "transparency-monitor"
            lv = "R" if r["status"] != "replaced" or r["evidence"] in ("cf", "school_code") else "candidato"
            self.add(eid, "website_status", r["status"], P, sid, it["date"], lv, it["method"], r["checked_url"])
            self.add(eid, "website_successor", host(r["successor"]), P, sid, it["date"], lv, it["method"],
                     r["evidence"])
            if r["status"] == "replaced" and r["successor"]:
                self.add(eid, "website", host(r["successor"]), P, sid, it["date"], lv, it["method"], "legacy-govit")
            if r["status"] in ("replaced", "not_found"):
                rec = (f"aggiornare Sito_istituzionale con {host(r['successor'])}" if r["successor"]
                       else "verificare il sito istituzionale e aggiornarlo")
                self.discrepancy(eid, "site_govit_expired", "Sito_istituzionale", r["declared_site"],
                                 host(r["successor"]), P, sid, r["checked_url"] or it["url"], it["date"], lv, rec)

    def load_at_run(self):
        sid = "tm_at_run"
        it = self.inp.items[sid]
        d = self.inp.json(sid)
        m = d["method_version"] + "; " + d["confidence_version"]
        gen = d["generated"][:10]
        P = "transparency-monitor"
        for e in d["entities"]:
            eid = self.eid_cf(e["entity_id"])
            at = e["at"]
            self.add(eid, "name", e["name"], P, sid, gen, "V", m)
            if at["outcome"] != "not_measured":
                lv = conf_level(e["confidence"]["at"])
                res = at["resources"][0] if at["resources"] else {}
                date = at["measured_on"] or gen
                self.add(eid, "at_url", res.get("url", ""), P, sid, date, lv, m, res.get("discovered_via", ""))
                self.add(eid, "at_outcome", at["outcome"], P, sid, date, lv, m, res.get("page_sha256", ""))
                self.add(eid, "at_art9_class", ART9_TM.get(at["outcome"], "other"), P, sid, date, lv, m,
                         at["verdict"])
                self.add(eid, "at_measured_on", at["measured_on"], P, sid, date, lv, m)
                if e["platform"] not in ("not_measured", ""):
                    self.add(eid, "at_platform", e["platform"], P, sid, date, lv, m)
            pv = e["pvl"]
            if pv.get("measured"):
                for k in ("cigs", "has_link", "ok", "c1_missing", "c1bis_missing", "unreachable"):
                    self.indicators.append((eid, f"pvl_{k}", "", pv.get(k, 0), "CIG", P, sid, gen, "R", m))

    # -- 3-6, 9, 10. analisi-spesa-ict ----------------------------------------------------------------------
    def load_asi(self):
        P = "analisi-spesa-ict"
        it = self.inp.items["asi_ambito_enti"]
        for r in self.inp.csv("asi_ambito_enti"):
            eid = self.eid_cf(r["cf"])
            lv = conf_level(r["livello"])
            self.add(eid, "name", r["denominazione"], P, "asi_ambito_enti", it["date"], "V", it["method"])
            self.add(eid, "art2bis_type", r["tipo"], P, "asi_ambito_enti", it["date"], lv, it["method"])
            self.add(eid, "art2bis_outcome", r["esito"], P, "asi_ambito_enti", it["date"], lv, it["method"],
                     r["motivazione"][:500])
            self.add(eid, "art2bis_basis", art2bis_norm(r["base_giuridica"]), P, "asi_ambito_enti", it["date"], lv,
                     it["method"], r["base_giuridica"])
        it = self.inp.items["asi_ambito_public"]
        for r in self.inp.csv("asi_ambito_public"):
            eid = self.eid_cf(r["cf"])
            lv = conf_level(r["livello"])
            m = f"ambito-soggettivo {r['versione']}"
            self.add(eid, "public_control_chain", r["catena"], P, "asi_ambito_public", it["date"], lv, m)
            self.add(eid, "analysis_url", r["url_analisi"], P, "asi_ambito_public", it["date"], lv, m)
            self.add(eid, "art2bis_basis", art2bis_norm(r["categoria_art2bis"]), P, "asi_ambito_public",
                     it["date"], lv, m, r["categoria_art2bis"])
        isin = defaultdict(list)
        for r in self.inp.csv("asi_ambito_securities"):
            isin[self.eid_cf(r["cf"])].append(r["isin"])
        it = self.inp.items["asi_ambito_securities"]
        for eid, xs in isin.items():
            self.add(eid, "listed_securities", ";".join(sorted(set(xs))), P, "asi_ambito_securities", it["date"],
                     "V", it["method"])
        it = self.inp.items["asi_inhouse"]
        for r in self.inp.csv("asi_inhouse"):
            eid = self.eid_cf(r["cf"])
            self.add(eid, "name", r["denominazione"], P, "asi_inhouse", it["date"], "V")
            self.add(eid, "ict_company_class", r["classe"], P, "asi_inhouse", it["date"], "R", "", r["fonte_quota"])
            self.add(eid, "public_share_declared", r["quota_pubblica_dichiarata"], P, "asi_inhouse", it["date"], "V")
            self.add(eid, "website", host(r["sito"]), P, "asi_inhouse", it["date"], "R", "", r["fonte_sito"])
            self.add(eid, "region", r["regione"].title(), P, "asi_inhouse", it["date"], "V")
        # PEC trovate per gli enti che ne sono privi in IndicePA
        it = self.inp.items["asi_pec_contacts"]
        for r in self.inp.csv("asi_pec_contacts"):
            eid = self.eid_cf(r["cf"])
            lv = conf_level(r["livello"])
            self.add(eid, "civic_access_pec", r["pec"], P, "asi_pec_contacts", r["data"] or it["date"], lv,
                     r["strada"], f"{r['fonte_url']} sha256:{r['sha256']}")
            ipa = self.ipa.get(eid)
            if ipa and not ipa["pec"] and r["pec"]:
                self.discrepancy(eid, "pec_missing_found_elsewhere", "Mail (Tipo Pec)", "", r["pec"], P,
                                 "asi_pec_contacts", r["fonte_url"], r["data"], lv,
                                 "iscrivere la PEC (domicilio digitale) dell'ente in IndicePA", r["sha256"])
            elif not ipa and r["pec"] and eid not in self.ipa:
                pass  # ente fuori IndicePA: la discrepanza è già missing_entity, se incluso
        # destinatari dell'accesso civico (giro del 9/11)
        it = self.inp.items["asi_civic_recipients"]
        sid = "asi_civic_recipients"
        for r in self.inp.csv(sid):
            eid = self.eid_cf(r["cf"])
            d = (r["data"] or it["date"])[:10]
            self.add(eid, "name", r["ente"], P, sid, d, "V")
            if r["dest_codice_ipa"]:
                lv = conf_level(r["dest_att"])
                self.add(eid, "civic_access_recipient_ipa_code", r["dest_codice_ipa"], P, sid, d, lv, "",
                         r["dest_fonte"])
                self.add(eid, "civic_access_pec", r["dest_pec"], P, sid, d, lv, "", r["dest_fonte"])
                if eid not in self.ipa:  # ente fuori IndicePA ricondotto a un ente IPA: confrontabile con il padre
                    self.add(eid, "parent_ipa_code", r["dest_codice_ipa"], P, sid, d, lv, "", f"via {r['dest_via']}")
                if r["dest_codice_ipa"] != r["codice_ipa"]:
                    self.bridge.append({"cf": eid, "ipa_code": r["dest_codice_ipa"], "relation": "civic_access_recipient",
                                        "ipa_ou_code": "", "ipa_ou_name": r["dest_uo"], "project": P,
                                        "source_id": sid, "level": lv, "note": f"via {r['dest_via']}"})
            if r["accesso_email"]:
                self.add(eid, "civic_access_email", r["accesso_email"], P, sid, d, conf_level(r["accesso_email_att"]),
                         "", f"{r['accesso_email_url']} sha256:{r['accesso_email_sha256']}")
            if r["modulo_online"]:
                self.add(eid, "civic_access_form", r["modulo_online"], P, sid, d, "candidato")
            if r["url_accesso_civico"]:
                self.add(eid, "civic_access_page_url", r["url_accesso_civico"], P, sid, d,
                         conf_level(r["url_accesso_att"]), "", f"sha256:{r['url_accesso_civico_sha256']}")
            if r["url_registro_accessi"]:
                self.add(eid, "access_register_url", r["url_registro_accessi"], P, sid, d,
                         conf_level(r["registro_att"]))
            if r["rpct_nome"]:
                self.add(eid, "rpct_name", r["rpct_nome"], P, sid, d, "candidato", "",
                         f"{r['rpct_url']} sha256:{r['rpct_sha256']} ({r['rpct_ruolo']})")
            if r["url_at"]:
                self.add(eid, "at_url", r["url_at"], P, sid, d, conf_level(r["url_at_att"]))
        # monitor art. 9 di analisi-spesa-ict (giro del 3/11)
        it = self.inp.items["asi_transparency_census"]
        sid = "asi_transparency_census"
        for r in self.inp.csv(sid):
            eid = self.eid_cf(r["cf"]) or self.eid_code(r["ipa"])
            d = (r["ts"] or it["date"])[:10]
            self.add(eid, "name", r["denominazione"], P, sid, d, "V", it["method"])
            if r["at_url"]:
                self.add(eid, "at_url", r["at_url"], P, sid, d, "R", it["method"], r["at_provenienza"])
            if r["esito"]:
                lv = "R" if r["esito"] in ART9_ASI else "candidato"
                self.add(eid, "at_outcome", r["esito"], P, sid, d, lv, it["method"], r["dettaglio_esito"][:300])
                self.add(eid, "at_art9_class", ART9_ASI.get(r["esito"], "other"), P, sid, d, lv, it["method"])
                self.add(eid, "at_measured_on", d, P, sid, d, lv, it["method"])
            if r["piattaforma"] and r["piattaforma"] not in ("ignota", "(n.d.)"):
                self.add(eid, "at_platform", r["piattaforma"], P, sid, d, "R", it["method"], r["piattaforma_prova"][:200])
            if r["regione"]:
                self.add(eid, "region", r["regione"], P, sid, d, "V", it["method"])
        # indisponibilità persistenti (D1-D7)
        it = self.inp.items["asi_unavailability"]
        for r in self.inp.csv("asi_unavailability"):
            eid = self.eid_cf(r["cf"])
            self.add(eid, "site_diagnosis", r["diagnosi"], P, "asi_unavailability", it["date"], "R", "",
                     r["oggetto"])
            if r["diagnosi"].startswith("D1") and "IndicePA" in r["oggetto"] and eid in self.ipa:
                self.discrepancy(eid, "site_domain_nonexistent", "Sito_istituzionale", r["ipa"], "", P,
                                 "asi_unavailability", it["url"], it["date"], "R",
                                 "il dominio del sito dichiarato non esiste nel DNS: aggiornare Sito_istituzionale")
        # URL AT dichiarati errati (L.190)
        it = self.inp.items["asi_at_declared_wrong"]
        for r in self.inp.csv("asi_at_declared_wrong"):
            eid = self.eid_cf(r["cf"])
            self.add(eid, "at_url_declared_wrong", r["url_at_errato"].lower(), P, "asi_at_declared_wrong",
                     it["date"], "R", "R82", f"{r['at_url_dichiarato']} → {r['url_finale']} ({r['classe']})")
        # SIOPE (tema 10)
        it = self.inp.items["asi_siope_ict"]
        for r in self.inp.csv("asi_siope_ict"):
            eid = self.eid_cf(r["cf"])
            for y in ("2022", "2023", "2024", "2025"):
                for k, name in (("ict", "siope_ict_paid"), ("tlc", "siope_tlc_paid"), ("tot", "siope_total_paid")):
                    v = clean(r.get(f"{k}_{y}"))
                    if v:
                        self.indicators.append((eid, name, y, v, "EUR", P, "asi_siope_ict", it["date"], "V",
                                                "siope_ict_enti"))

    # -- 4, 7, 8, 9. mxmap.it -------------------------------------------------------------------------------
    def load_mxmap(self):
        P = "mxmap.it"
        it = self.inp.items["mx_dataset"]
        rows = self.inp.csv("mx_dataset", ";")
        site_hosts = defaultdict(set)
        for rec in self.ipa.values():
            h = host(rec["row"]["Sito_istituzionale"])
            if h:
                site_hosts[h].add(rec["cf"])
        names = defaultdict(set)
        for rec in self.ipa.values():
            names[re.sub(r"\W+", " ", rec["row"]["Denominazione_ente"].lower()).strip()].add(rec["cf"])
        # codici mxmap.it non (più) in IndicePA: abbinamento per dominio o per nome (livello candidato)
        for r in rows:
            code = r["codice_ipa"]
            if code in self.ipa_by_code:
                continue
            h = host(r["domain_used"]) or host(r["sito_istituzionale"])
            nm = re.sub(r"\W+", " ", r["denominazione"].lower()).strip()
            hit, via = "", ""
            if h and len(site_hosts.get(h, ())) == 1:
                hit, via = next(iter(site_hosts[h])), "domain_match"
            elif len(names.get(nm, ())) == 1:
                hit, via = next(iter(names[nm])), "name_match"
            if hit:
                self.cf_by_code[code] = (hit, via)
                self.bridge.append({"cf": hit, "ipa_code": code, "relation": via, "ipa_ou_code": "", "ipa_ou_name": "",
                                    "project": P, "source_id": "mx_dataset", "level": "candidato",
                                    "note": f"codice mxmap.it assente dal dump IndicePA; {via}: {h or nm}"})
        for r in rows:
            code = r["codice_ipa"]
            eid = self.eid_code(code)
            d = it["date"]
            band = conf_level(r["confidence_band"])
            self.add(eid, "name", r["denominazione"], P, "mx_dataset", d, "V")
            self.add(eid, "category_code", r["codice_categoria"], P, "mx_dataset", d, "R")
            self.add(eid, "website", host(r["sito_istituzionale"]), P, "mx_dataset", d, "V")
            self.add(eid, "mail_domain", r["domain_used"], P, "mx_dataset", d,
                     "R" if r["domain_source"] == "sito_istituzionale" else "candidato")
            self.add(eid, "mail_domain_source", r["domain_source"], P, "mx_dataset", d, "R")
            self.add(eid, "mail_provider", r["provider_display"], P, "mx_dataset", d, band, "",
                     r["classification_reason"][:300])
            self.add(eid, "sovereignty_bucket", r["sovereignty_bucket"], P, "mx_dataset", d, band)
            self.add(eid, "mx_jurisdiction", r["mx_jurisdiction"], P, "mx_dataset", d, "R")
            self.add(eid, "mx_records", r["mx_records"], P, "mx_dataset", d, "R")
            self.add(eid, "gateway", r["gateway"], P, "mx_dataset", d, "R")
            self.add(eid, "dkim_tenant", r["dkim_tenant"], P, "mx_dataset", d, "R")
            self.add(eid, "spf_includes", r["spf_includes"], P, "mx_dataset", d, "R")
            self.add(eid, "mail_confidence", r["classification_confidence"], P, "mx_dataset", d, "R")
            self.add(eid, "region", r["regione"], P, "mx_dataset", d, "V")
            self.add(eid, "province", r["provincia"], P, "mx_dataset", d, "V")
            self.add(eid, "istat_municipality_code", r["codice_comune_istat"], P, "mx_dataset", d, "V")
            ipa = self.ipa_by_code.get(code)
            if ipa:
                ic = ipa["row"]["Codice_Categoria"]
                # Le «L6 che non sono comuni» di mxmap.it (data/reports/l6_exclusions.csv) NON sono errori di
                # IndicePA: la categoria L6 è «Comuni e loro Consorzi e Associazioni» (LEGGIMI, Limiti).
                if r["codice_categoria"] and ic and r["codice_categoria"] != ic:
                    self.discrepancy(eid, "category_reclassified", "Codice_Categoria", ic, r["codice_categoria"], P,
                                     "mx_dataset", it["url"], d, "candidato",
                                     "categoria riclassificata da mxmap.it: verificare la categoria in IndicePA")
                if not host(ipa["row"]["Sito_istituzionale"]) and r["domain_used"] and r["domain_source"] in (
                        "manual_override", "aoo_uo_email_fallback", "email_non_pec_fallback"):
                    self.discrepancy(eid, "site_missing_found_elsewhere", "Sito_istituzionale", "", r["domain_used"],
                                     P, "mx_dataset", it["url"], d, "candidato",
                                     f"IndicePA senza sito; dominio trovato da mxmap.it ({r['domain_source']}): "
                                     "verificare e iscrivere il sito istituzionale")
        # geografia OSM (ODbL): file separato
        cw = self.inp.json("mx_osm_crosswalk")
        pts = self.inp.json("mx_geocoding")["points"]
        codes = set(cw.get("by_ipa", {})) | set(pts)
        for code in sorted(codes):
            p = pts.get(code, {})
            self.geo.append({"entity_id": self.eid_code(code), "ipa_code": code,
                             "osm_relation_id": cw.get("by_ipa", {}).get(code, ""),
                             "lat": p.get("lat", ""), "lon": p.get("lon", ""),
                             "geocode_source": p.get("geocode_source", ""), "address_used": p.get("address_used", ""),
                             "project": P, "source_id": ("mx_geocoding" if p else "mx_osm_crosswalk")})

    # -- discrepanze ----------------------------------------------------------------------------------------
    def discrepancy(self, eid, kind, ipa_field, ipa_value, observed, project, sid, evidence, date, level, rec, sha=""):
        self.discrepancies.append({"entity_id": eid, "type": kind, "ipa_field": ipa_field, "ipa_value": clean(ipa_value),
                                   "observed_value": clean(observed), "project": project, "source_id": sid,
                                   "evidence": clean(evidence), "evidence_sha256": sha, "date": date, "level": level,
                                   "recommendation": rec})

    def site_missing_from_projects(self, chosen_site):
        """IndicePA senza sito, ma un progetto ha trovato il sito (transparency-monitor o analisi-spesa-ict)."""
        have = {d["entity_id"] for d in self.discrepancies if d["type"] == "site_missing_found_elsewhere"}
        for cf, rec in self.ipa.items():
            if host(rec["row"]["Sito_istituzionale"]) or cf in have:
                continue
            v = chosen_site.get(cf)
            if v and v[1] in ("transparency-monitor", "analisi-spesa-ict"):
                self.discrepancy(cf, "site_missing_found_elsewhere", "Sito_istituzionale", "", v[0], v[1], v[2], "",
                                 v[3], v[4], "IndicePA senza sito; sito trovato da un progetto: verificare e iscriverlo")


# ---------------------------------------------------------------------------------------------------------------
RECOMMENDATION_METRIC = {
    "missing_entity": "numero di enti inclusi da indicepa-expand ancora assenti da IndicePA",
    "category_reclassified": "enti con categoria diversa fra IndicePA e mxmap.it",
    "site_govit_expired": "siti .gov.it dichiarati e scaduti (legacy-govit)",
    "site_domain_nonexistent": "siti dichiarati con dominio inesistente (diagnosi D1)",
    "site_missing_found_elsewhere": "enti senza Sito_istituzionale per cui un progetto ha trovato il sito",
    "pec_missing_found_elsewhere": "enti senza PEC in IndicePA per cui è stata trovata una PEC",
}


PROJECT_FIRST = {"website"}  # il sito: prima il progetto canonico (legacy-govit corregge IndicePA), poi il livello


def choose(vals: list[tuple], field: str):
    order = FIELD_ORDER.get(field, DEFAULT_ORDER)
    def key(v):
        lv, po = -LEVELS.get(v[7], 0), order.index(v[3]) if v[3] in order else 99
        return ((po, lv) if field in PROJECT_FIRST else (lv, po)) + (v[4], v[2])
    return sorted(vals, key=key)[0]


def norm_for_conflict(field: str, v: str) -> str:
    if field == "website":
        return host(v)
    if field == "at_url":
        return host(v)
    if field == "at_art9_class":
        return v if v in ART9_CLASSES else ""
    if field == "region":
        return re.sub(r"\W+", "", v.lower().replace("valle d'aosta/vallée d'aoste", "valle d'aosta"))[:8]
    if field == "at_platform":
        return re.sub(r"^www\.", "", v.lower())
    return v.strip().lower()


def write_csv(path: Path, header: list[str], rows) -> int:
    n = 0
    op = (lambda p: gzip.GzipFile(p, "wb", mtime=0)) if str(path).endswith(".gz") else (lambda p: open(p, "wb"))
    with op(path) as raw:
        f = io.TextIOWrapper(raw, encoding="utf-8", newline="")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow(r)
            n += 1
        f.flush()
        f.detach()
    return n


def build(release: str, out: Path, inputs_dir: Path | None, previous: Path | None) -> dict:
    inp = Inputs(inputs_dir)
    R = Release(inp, release)
    R.load_ipa()
    R.load_sfe()
    R.load_mxmap()      # prima: popola cf_by_code per i codici mxmap.it fuori dal dump
    R.load_expand()
    R.load_office_map()
    R.load_legacy()
    R.load_at_run()
    R.load_asi()

    out.mkdir(parents=True, exist_ok=True)
    (out / "inputs").mkdir(exist_ok=True)

    # ---- valori per ente e campo
    by_ef = defaultdict(list)
    for v in R.values:
        by_ef[(v[0], v[1])].append(v)
    chosen = {}
    for k, vals in by_ef.items():
        chosen[k] = choose(vals, k[1])

    # ---- conflitti
    conflicts = []
    comparable = Counter()
    for (eid, field), vals in sorted(by_ef.items()):
        if field not in CONFLICT_FIELDS:
            continue
        per_project = {}
        for v in sorted(vals, key=lambda v: (-LEVELS.get(v[7], 0), v[4])):
            if v[3] == "indicepa":
                continue
            per_project.setdefault(v[3], v)
        normed = {p: norm_for_conflict(field, v[2]) for p, v in per_project.items()}
        normed = {p: n for p, n in normed.items() if n}
        if len(normed) >= 2:
            comparable[field] += 1
        if len(set(normed.values())) < 2:
            continue
        ch = choose(list(per_project.values()), field)
        if field in ("website", "at_url", "at_art9_class", "at_platform") and "transparency-monitor" in per_project:
            ch = per_project["transparency-monitor"]
        for p, v in sorted(per_project.items()):
            if p not in normed:
                continue
            conflicts.append([eid, field, p, v[2], v[4], v[6], v[7], "chosen" if v is ch else "not_chosen",
                              f"rule_{field}"])
            # il valore scelto in entities.csv segue la regola del conflitto
        chosen[(eid, field)] = ch

    chosen_site = {eid: (v[2], v[3], v[4], v[6], v[7]) for (eid, f), v in chosen.items() if f == "website"}
    R.site_missing_from_projects(chosen_site)

    # ---- entità
    eids = sorted(R.entity_ids)
    ipa_cols = ["Codice_IPA", "Denominazione_ente", "Codice_fiscale_ente", "Tipologia", "Codice_Categoria",
                "Codice_natura", "Codice_ateco", "Ente_in_liquidazione", "Codice_MIUR", "Codice_ISTAT", "Acronimo",
                "Nome_responsabile", "Cognome_responsabile", "Titolo_responsabile", "Codice_comune_ISTAT",
                "Codice_catastale_comune", "CAP", "Indirizzo", "Mail1", "Tipo_Mail1", "Mail2", "Tipo_Mail2", "Mail3",
                "Tipo_Mail3", "Mail4", "Tipo_Mail4", "Mail5", "Tipo_Mail5", "Sito_istituzionale", "Url_facebook",
                "Url_linkedin", "Url_twitter", "Url_youtube", "Data_aggiornamento"]
    disc_by = defaultdict(list)
    for dd in R.discrepancies:
        disc_by[dd["entity_id"]].append(dd["type"])
    conf_by = Counter(c[0] for c in conflicts if c[7] == "chosen")
    bridge_parent = {}
    for b in R.bridge:
        if b["relation"] != "entity":
            bridge_parent.setdefault(b["cf"], b["ipa_code"])
    field_names = [f for f, _, _ in FIELDS]
    ent_header = (["entity_id", "cf", "ipa_code", "in_ipa", "bridged_ipa_code"] + field_names +
                  ["website_source", "at_url_source", "mail_web_domain_differs", "conflicts", "ipa_discrepancies"] +
                  ["ipa_" + c for c in ipa_cols])
    ent_rows = []
    for eid in eids:
        rec = R.ipa.get(eid) or (R.ipa_by_code.get(eid[4:]) if eid.startswith("ipa:") else None)
        cf = "" if eid.startswith("ipa:") else eid
        vals = [chosen[(eid, f)][2] if (eid, f) in chosen else "" for f in field_names]
        ws = chosen.get((eid, "website"))
        au = chosen.get((eid, "at_url"))
        md = chosen.get((eid, "mail_domain"))
        differs = ""
        if ws and md:
            a, b = host(ws[2]), host(md[2])
            differs = "false" if (a == b or a.endswith("." + b) or b.endswith("." + a)) else "true"
        row = ([eid, cf, rec["code"] if rec else "", "true" if rec else "false",
                "" if rec else bridge_parent.get(cf, "")] + vals +
               [ws[3] if ws else "", au[3] if au else "", differs, conf_by.get(eid, 0),
                ";".join(sorted(set(disc_by.get(eid, []))))] +
               [(rec["row"].get(c, "") if rec else "") for c in ipa_cols])
        ent_rows.append(row)

    files = {}
    def reg(name, n, license="CC-BY-SA-4.0"):
        files[name] = {"rows": n, "license": license}

    reg("entities.csv", write_csv(out / "entities.csv", ent_header, ent_rows))
    val_header = ["entity_id", "theme", "field", "value", "project", "source_id", "source_ref", "date", "level",
                  "method_version"]
    vals_sorted = sorted(R.values, key=lambda v: (v[0], FIELD_THEME[v[1]], v[1], v[3], v[4], v[2]))
    reg("values.csv.gz", write_csv(out / "values.csv.gz", val_header,
                                   ([v[0], FIELD_THEME[v[1]], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8]]
                                    for v in vals_sorted)))
    reg("conflicts.csv", write_csv(out / "conflicts.csv",
                                   ["entity_id", "field", "project", "value", "source_id", "date", "level", "decision",
                                    "rule_id"], conflicts))
    reg("conflict_rules.csv", write_csv(out / "conflict_rules.csv", ["rule_id", "field", "rule"],
                                        ([f"rule_{f}", f, CONFLICT_RULE[f]] for f in CONFLICT_FIELDS)))
    br_header = ["cf", "ipa_code", "relation", "ipa_ou_code", "ipa_ou_name", "project", "source_id", "level", "note"]
    br = sorted({tuple(b[h] for h in br_header) for b in R.bridge})
    reg("cf_ipa_bridge.csv", write_csv(out / "cf_ipa_bridge.csv", br_header, br))
    dh = ["discrepancy_id", "type", "entity_id", "ipa_code", "name", "ipa_field", "ipa_value", "observed_value",
          "project", "source_id", "evidence", "evidence_sha256", "date", "level", "recommendation", "metric"]
    disc = sorted(R.discrepancies, key=lambda d: (d["type"], d["entity_id"], d["observed_value"]))
    drows, seen = [], set()
    for d in disc:
        k = (d["type"], d["entity_id"], d["ipa_field"])
        if k in seen:
            continue
        seen.add(k)
        rec = R.ipa.get(d["entity_id"])
        nm = chosen.get((d["entity_id"], "name"))
        drows.append([f"{release}-{len(drows) + 1:05d}", d["type"], d["entity_id"], rec["code"] if rec else "",
                      nm[2] if nm else "", d["ipa_field"], d["ipa_value"], d["observed_value"], d["project"],
                      d["source_id"], d["evidence"], d["evidence_sha256"], d["date"], d["level"], d["recommendation"],
                      RECOMMENDATION_METRIC[d["type"]]])
    reg("ipa_discrepancies.csv", write_csv(out / "ipa_discrepancies.csv", dh, drows))
    ih = ["entity_id", "indicator", "year", "value", "unit", "project", "source_id", "date", "level", "method_version",
          "in_entities"]
    ind = sorted(R.indicators, key=lambda r: (r[0], r[1], r[2]))
    reg("indicators.csv.gz", write_csv(out / "indicators.csv.gz", ih,
                                    (list(r) + ["true" if r[0] in R.entity_ids else "false"] for r in ind)))
    gh = ["entity_id", "ipa_code", "osm_relation_id", "lat", "lon", "geocode_source", "address_used", "project",
          "source_id"]
    reg("geo_osm.csv", write_csv(out / "geo_osm.csv", gh, ([g[h] for h in gh] for g in R.geo)), "ODbL-1.0")

    # ---- CHANGES rispetto al rilascio precedente (valori scelti di entities.csv)
    ch_header = ["entity_id", "field", "previous_value", "value", "change"]
    changes = []
    if previous and (previous / "entities.csv").exists():
        with open(previous / "entities.csv", encoding="utf-8") as f:
            old = {r["entity_id"]: r for r in csv.DictReader(f)}
        new = {r[0]: dict(zip(ent_header, r)) for r in ent_rows}
        for eid in sorted(set(old) | set(new)):
            if eid not in old:
                changes.append([eid, "", "", "", "added"])
            elif eid not in new:
                changes.append([eid, "", "", "", "removed"])
            else:
                for fld in field_names:
                    a, b = old[eid].get(fld, ""), str(new[eid].get(fld, ""))
                    if a != b:
                        changes.append([eid, fld, a, b, "changed"])
    reg("CHANGES.csv", write_csv(out / "CHANGES.csv", ch_header, changes))

    # ---- copie degli ingressi non versionati altrove
    for iid, it in inp.items.items():
        if it.get("copy_into_release"):
            p = inp.open(iid)
            shutil.copyfile(p, out / "inputs" / f"{iid}{p.suffix}")

    # ---- Parquet e JSON Lines (DuckDB)
    export_formats(out, list(files))

    # ---- schema, datapackage, manifest
    schema = build_schema(ent_header, field_names)
    (out / "schema.json").write_text(json.dumps(schema, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    dp = build_datapackage(release, schema, files)
    (out / "datapackage.json").write_text(json.dumps(dp, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    stats = compute_stats(ent_rows, ent_header, R, conflicts, drows, br, ind)
    stats["comparable_entities_by_field"] = dict(comparable)
    manifest = {
        "schema": "indicepa-enriched.manifest/1", "release": release, "method_version": METHOD,
        "schema_version": SCHEMA_VERSION, "code": code_info(),
        "license": {"default": "CC-BY-SA-4.0", "geo_osm.csv": "ODbL-1.0"},
        "inputs": [inp.meta[k] for k in sorted(inp.meta)],
        "outputs": {}, "stats": stats,
    }
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name not in ("manifest.json", "LEGGIMI.md", ".gitignore"):
            manifest["outputs"][str(p.relative_to(out))] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "LEGGIMI.md").write_text(readme(manifest, conflicts), encoding="utf-8")
    (out / ".gitignore").write_text("# file grandi: allegati alla release GitHub indicepa-arricchito-" + release +
                                    "\n" + "\n".join(sorted(BIG)) + "\n", encoding="utf-8")
    return manifest


BIG = {"entities.csv", "values.csv.gz", "indicators.csv.gz", "*.parquet", "*.jsonl.gz"}
RELEASE_URL = "https://github.com/mxmap-it/transparency-monitor/releases/tag/indicepa-arricchito-{r}"
FILE_DESCR = {
    "entities.csv": "una riga per ente: chiavi, un valore scelto per ciascun campo dei temi 0-8, sorgente di sito e "
                    "sezione AT, numero di conflitti, tipi di discrepanza, anagrafica IndicePA pura (colonne ipa_*)",
    "values.csv.gz": "formato lungo: ogni valore di ogni progetto, con fonte, riferimento puntuale, data, livello e "
                     "versione del metodo",
    "conflicts.csv": "stesso campo, valori diversi fra progetti: una riga per progetto, con il valore scelto (chosen)",
    "conflict_rules.csv": "le regole che scelgono il valore in caso di conflitto (proposte, da confermare)",
    "cf_ipa_bridge.csv": "ponte CF ↔ codice IPA: una riga per coppia, relazione, fonte e livello",
    "ipa_discrepancies.csv": "differenze con IndicePA, una per riga, con evidenza, raccomandazione ad AgID e metrica",
    "indicators.csv.gz": "tema 10: indicatori per ente non anagrafici (SIOPE 2022-2025, conteggi PVL)",
    "geo_osm.csv": "coordinate e relazioni OpenStreetMap (licenza ODbL 1.0, file separato)",
    "CHANGES.csv": "cambiamenti dei valori scelti rispetto al rilascio precedente (vuoto al primo rilascio)",
}


def readme(m: dict, conflicts: list) -> str:
    st, r = m["stats"], m["release"]
    def n(x):
        return f"{x:,}".replace(",", ".")
    L = [f"# IndicePA arricchito — rilascio {r}", "",
         "Rilascio mensile che unisce ciò che i progetti mxmap.it sanno sugli enti pubblici in più rispetto a IndicePA "
         "(issue [mxmap-it/transparency-monitor#4](https://github.com/mxmap-it/transparency-monitor/issues/4)). "
         "Nessun progetto scrive negli altri: ognuno pubblica i propri file, questo script li legge, li confronta e li "
         "unisce. Ogni valore porta progetto, fonte, data, livello e versione del metodo; quando due progetti danno "
         "valori diversi il rilascio non sceglie in silenzio: entrambi stanno in `conflicts.csv`, con la regola.", "",
         f"Metodo `{m['method_version']}`, schema `{m['schema_version']}` (semver), codice "
         f"`{m['code']['path']}` al commit `{m['code']['commit'][:12]}`. Pagina pubblica: "
         "<https://visibilita.51-158-36-151.sslip.io/public/indicepa-arricchito/> (dominio provvisorio).", "",
         "## In numeri", "",
         f"- **{n(st['entities'])} enti**: {n(st['in_ipa'])} in IndicePA, {n(st['outside_ipa'])} fuori "
         "(stazioni appaltanti ANAC, uffici con CF proprio, società, enti misurati dai monitor).",
         f"- **{n(st['values'])} valori** in formato lungo: " + ", ".join(
             f"{k} {n(v)}" for k, v in sorted(st["values_by_project"].items())) + "; livelli " + ", ".join(
             f"{k} {n(v)}" for k, v in sorted(st["values_by_level"].items())) + ".",
         f"- **Ponte CF ↔ codice IPA**: {n(st['bridge_rows'])} righe (" + ", ".join(
             f"{k} {n(v)}" for k, v in sorted(st["bridge_by_relation"].items(), key=lambda x: -x[1])) + ").",
         f"- **Discrepanze con IndicePA**: {n(sum(st['ipa_discrepancies_by_type'].values()))} (" + ", ".join(
             f"{k} {n(v)}" for k, v in sorted(st["ipa_discrepancies_by_type"].items(), key=lambda x: -x[1])) + ").",
         f"- **Indicatori** (tema 10): {n(st['indicators_rows'])} righe per {n(st['indicators_entities'])} enti.",
         "", "Copertura per tema (enti con almeno un valore):", "", "| tema | enti |", "|---|---:|"]
    L += [f"| {k} | {n(v)} |" for k, v in st["coverage_by_theme"].items()]
    L += ["", "Conflitti fra progetti (enti con valori diversi, su enti confrontabili):", "",
          "| campo | enti confrontabili | in conflitto |", "|---|---:|---:|"]
    for f in CONFLICT_FIELDS:
        L.append(f"| {f} | {n(st['comparable_entities_by_field'].get(f, 0))} | "
                 f"{n(st['conflicts_entities_by_field'].get(f, 0))} |")
    L += ["", "## File", "", "| file | contenuto | dove |", "|---|---|---|"]
    for f, d in FILE_DESCR.items():
        big = f in BIG
        L.append(f"| `{f}` | {d} | {'release GitHub' if big else 'git e release'} |")
    L += ["", "Ogni tabella è anche in Parquet (`.parquet`) e JSON Lines (`.jsonl.gz`), allegati alla release "
          f"[`indicepa-arricchito-{r}`]({RELEASE_URL.format(r=r)}) insieme ai file grandi e a `inputs.tar.gz` "
          "(copie congelate di tutti gli ingressi). `datapackage.json` descrive le tabelle (Frictionless), "
          "`schema.json` è lo schema JSON versionato, `manifest.json` ha lo sha256 di ogni ingresso e di ogni file "
          "prodotto e il commit del codice. In `inputs/` stanno gli ingressi di transparency-monitor che non erano "
          "ancora pubblicati come file (mappa degli uffici, siti .gov.it scaduti).", "",
          "## Chiave, livelli, scelta", "",
          "- **Chiave**: codice fiscale dell'ente (`entity_id`); `ipa:<codice>` solo per i codici IPA senza CF. Il "
          "codice IPA sta in `ipa_code` (enti in IndicePA) o in `bridged_ipa_code` (enti fuori IndicePA collegati "
          "dal ponte a un ente IPA: ufficio di, successore, destinatario dell'accesso civico).",
          "- **Livelli**: `V` verificato su fonte primaria (IndicePA stessa, schede con prove, livello «confirmed» o "
          "«A»); `R` dedotto o misurato automaticamente («measured», «B», confidenza alta di mxmap.it); `candidato` "
          "da verificare (euristiche, «candidate», «C», arricchimenti da motori di ricerca o LLM). Ogni progetto ha "
          "la sua scala: la corrispondenza è in `conf_level()` dello script.",
          "- **Scelta del valore** in `entities.csv`: livello più alto, poi l'ordine dei progetti per campo "
          "(transparency-monitor canonico per sito istituzionale e sezione AT; mxmap.it per la posta; "
          "analisi-spesa-ict per l'analisi giuridica dell'ambito soggettivo; IndicePA per l'anagrafica). Per il sito "
          "vale prima il progetto (legacy-govit corregge i .gov.it scaduti di IndicePA). Le regole dei conflitti sono "
          "in `conflict_rules.csv`: sono **proposte**, da confermare da Fabio Pietrosanti.",
          "- **Persone**: i nomi già pubblici all'origine (responsabile in IndicePA, RPCT nella sezione AT dell'ente) "
          "si pubblicano per intero, con fonte e data (decisione di Fabio del 2/12/2026). I nomi RPCT sono estratti "
          "con un'euristica: livello `candidato`, con URL e sha256 della pagina d'origine in `source_ref`.", "",
          "## Licenze", "",
          "- Insieme del rilascio: **CC BY-SA 4.0** (<https://creativecommons.org/licenses/by-sa/4.0/deed.it>), "
          "decisione di Fabio del 2/12/2026. Citare «IndicePA arricchito, mxmap.it» e le fonti.",
          "- `geo_osm.csv` (e i suoi `.parquet`/`.jsonl.gz`): **ODbL 1.0**, © contributori OpenStreetMap "
          "(geocodifica Nominatim e relazioni OSM via Wikidata, da mxmap.it).",
          "- Fonti: IndicePA (AgID, CC BY 4.0); transparency-monitor (CC BY 4.0); analisi-spesa-ict e mxmap.it "
          "(CC BY-SA 4.0; dati ANAC di origine CC BY-SA).", "",
          "## Fonti (sha256)", "", "| id | progetto | data | sha256 | descrizione |", "|---|---|---|---|---|"]
    for i in m["inputs"]:
        L.append(f"| [`{i['id']}`]({i['url']}) | {i['project']} | {i['date']} | `{i['sha256'][:16]}…` | "
                 f"{i['description']} |")
    L += ["", "## Riproduzione", "", "Dalla radice di transparency-monitor, con la `.venv` (DuckDB per lo xlsx di "
          "IndicePA e per Parquet):", "", "```",
          f"tar xzf inputs.tar.gz -C lavoro/inputs-{r}      # dalla release, oppure i progetti accanto (inputs.json)",
          f"nice .venv/bin/python tools/indicepa_enriched/build.py --release {r} --inputs-dir lavoro/inputs-{r}",
          f"nice .venv/bin/python tools/indicepa_enriched/build.py --release {r} --check   # confronta gli sha256",
          "```", "", "I CSV e i JSON sono deterministici (stessi ingressi, stessi byte); i Parquet dipendono dalla "
          "versione di DuckDB.", "",
          "## Limiti", "",
          "- **Sezione AT**: il Transparency Monitor non ha ancora misurato 13.124 enti; il giro di analisi-spesa-ict "
          "è del 3/11. I conflitti su `at_url` e `at_art9_class` mescolano differenze di metodo, di data e "
          "cambiamenti reali: sono il punto di partenza del confronto per la convergenza (#4 § 6), non errori accertati.",
          "- **Accesso civico**: destinatari dal giro del 9/11 di analisi-spesa-ict (6.626 enti, 1.015 residui); il "
          "pilota di transparency-monitor (200 enti) è sperimentale e non entra; Whistleblowing Monitor escluso "
          "(licenza non trovata).",
          "- **mxmap.it**: almeno 9 domini sbagliati e 15 inferenze da PEC noti (mxmap.it#20) non sono ancora corretti "
          "alla fonte: i domini trovati con motori di ricerca o LLM hanno livello `candidato`.",
          "- **indicepa-expand**: entrano i CSV del run pubblicato; i fatti con la fonte per valore "
          "(`expand.sqlite`) non sono pubblicati.",
          "- **Tema 10**: mancano ancora le piattaforme di e-procurement per stazione appaltante (26.229 SA).",
          "- **Categoria**: `category_reclassified` confronta solo il codice categoria (nessuna differenza in questo "
          "rilascio); le riclassificazioni di mxmap.it per cluster non sono discrepanze di IndicePA. Le 154 «L6 che "
          "non sono comuni» di mxmap.it non sono errori di IndicePA: la categoria L6 è «Comuni e loro Consorzi e "
          "Associazioni», quindi consorzi e associazioni vi stanno correttamente; 6 di quelle 154 sono comuni veri "
          "scartati dal filtro di mxmap.it (codici IPA non standard, es. `c_f208A` Comune di Milis).",
          "- Le regole di scelta e la corrispondenza dei livelli sono proposte dell'agente, da confermare.", ""]
    return "\n".join(L)


def export_formats(out: Path, names: list[str]):
    import duckdb
    con = duckdb.connect()
    con.execute("SET threads=2; SET memory_limit='2GB'")
    for n in names:
        if n == "CHANGES.csv":
            continue
        src = out / n
        base = n.replace(".csv.gz", "").replace(".csv", "")
        rel = f"read_csv('{src}', all_varchar=true, header=true, quote='\"', escape='\"', delim=',', strict_mode=false)"
        con.execute(f"COPY (SELECT * FROM {rel}) TO '{out / (base + '.parquet')}' (FORMAT parquet, COMPRESSION zstd)")
        tmp = out / (base + ".jsonl")
        con.execute(f"COPY (SELECT * FROM {rel}) TO '{tmp}' (FORMAT json)")
        with open(tmp, "rb") as f, gzip.GzipFile(out / (base + ".jsonl.gz"), "wb", mtime=0) as g:
            shutil.copyfileobj(f, g)
        tmp.unlink()


def code_info() -> dict:
    def g(*a):
        return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    dirty = g("status", "--porcelain", "--", "tools/indicepa_enriched")
    return {"repository": "https://github.com/mxmap-it/transparency-monitor", "commit": g("rev-parse", "HEAD"),
            "path": "tools/indicepa_enriched/build.py", "uncommitted_changes_in_tool": bool(dirty),
            "sha256_build_py": sha256_file(HERE / "build.py"), "sha256_inputs_json": sha256_file(HERE / "inputs.json")}


DESCR = {
    "entity_id": "chiave dell'ente: codice fiscale; «ipa:<codice>» se IndicePA non ha il CF o se il codice è solo in mxmap.it",
    "cf": "codice fiscale dell'ente", "ipa_code": "codice IPA (se l'ente è in IndicePA)",
    "in_ipa": "true se il CF è nel dump IndicePA del rilascio",
    "bridged_ipa_code": "per gli enti fuori IndicePA: codice IPA collegato dal ponte (ufficio di, successore…)",
    "website_source": "progetto da cui viene il valore di website", "at_url_source": "progetto da cui viene at_url",
    "mail_web_domain_differs": "true se il dominio di posta (mxmap.it) non coincide con il sito scelto",
    "conflicts": "numero di campi in conflitto fra progetti", "ipa_discrepancies": "tipi di discrepanza con IndicePA",
}


def build_schema(ent_header, field_names) -> dict:
    fd = {f: d for f, _, d in FIELDS}
    props = {}
    for h in ent_header:
        d = DESCR.get(h) or fd.get(h) or (f"colonna «{h[4:]}» del dataset Enti di IndicePA, come scaricata"
                                           if h.startswith("ipa_") else "")
        props[h] = {"type": "string", "description": d}
        if h in fd:
            props[h]["x-theme"] = FIELD_THEME[h]
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": f"https://github.com/mxmap-it/transparency-monitor/schemas/indicepa_enriched/{SCHEMA_VERSION}.json",
        "title": "IndicePA arricchito", "version": SCHEMA_VERSION,
        "description": "Schema delle tabelle del rilascio mensile IndicePA arricchito (semver: una modifica che rompe "
                       "la compatibilità alza la versione principale e si annuncia un mese prima).",
        "x-themes": THEMES, "x-levels": {"V": "verificato su fonte primaria", "R": "dedotto o misurato automaticamente",
                                         "candidato": "da verificare"},
        "$defs": {
            "entity": {"type": "object", "properties": props, "required": ["entity_id"]},
            "value": {"type": "object", "required": ["entity_id", "field", "value", "project", "level"], "properties": {
                "entity_id": {"type": "string"}, "theme": {"type": "string"},
                "field": {"enum": field_names}, "value": {"type": "string"},
                "project": {"enum": ["indicepa", "transparency-monitor", "analisi-spesa-ict", "mxmap.it"]},
                "source_id": {"type": "string", "description": "id dell'ingresso in manifest.json"},
                "source_ref": {"type": "string", "description": "riferimento puntuale: URL, sha256, regola"},
                "date": {"type": "string"}, "level": {"enum": ["V", "R", "candidato"]},
                "method_version": {"type": "string"}}},
            "conflict": {"type": "object", "properties": {k: {"type": "string"} for k in
                         ["entity_id", "field", "project", "value", "source_id", "date", "level", "decision", "rule_id"]}},
            "ipa_discrepancy": {"type": "object", "properties": {"type": {"enum": sorted(RECOMMENDATION_METRIC)}}},
            "bridge": {"type": "object", "properties": {"relation": {"enum": [
                "entity", "office_sfe", "office_of", "successor", "unit_of", "same_entity", "linked_to",
                "civic_access_recipient", "domain_match", "name_match"]}}},
        },
    }


def build_datapackage(release, schema, files) -> dict:
    res = []
    for n, meta in files.items():
        base = n.replace(".csv.gz", "").replace(".csv", "")
        res.append({"name": base.lower().replace("_", "-"), "path": n, "format": "csv",
                    "compression": "gz" if n.endswith(".gz") else None, "encoding": "utf-8",
                    "licenses": [{"name": meta["license"]}], "x-rows": meta["rows"]})
    for r in res:
        if r["compression"] is None:
            del r["compression"]
    return {"name": f"indicepa-arricchito-{release}", "title": f"IndicePA arricchito {release}", "version": SCHEMA_VERSION,
            "licenses": [{"name": "CC-BY-SA-4.0", "path": "https://creativecommons.org/licenses/by-sa/4.0/"}],
            "homepage": "https://visibilita.51-158-36-151.sslip.io/public/indicepa-arricchito/",
            "sources": [{"title": "IndicePA", "path": "https://indicepa.gov.it/ipa-dati/"},
                        {"title": "transparency-monitor", "path": "https://github.com/mxmap-it/transparency-monitor"},
                        {"title": "analisi-spesa-ict", "path": "https://github.com/mxmap-it/analisi-spesa-ict"},
                        {"title": "mxmap.it", "path": "https://github.com/mxmap-it/mxmap.it"}],
            "resources": res}


def compute_stats(ent_rows, ent_header, R, conflicts, drows, br, ind) -> dict:
    ix = {h: i for i, h in enumerate(ent_header)}
    n = len(ent_rows)
    theme_cov = {}
    for t, name in THEMES.items():
        fs = [f for f, th, _ in FIELDS if th == t]
        if not fs:
            continue
        theme_cov[f"{t} {name}"] = sum(1 for r in ent_rows if any(r[ix[f]] for f in fs))
    field_cov = {f: sum(1 for r in ent_rows if r[ix[f]]) for f, _, _ in FIELDS}
    cf_conf = Counter(c[1] for c in conflicts if c[7] == "chosen")
    return {
        "entities": n, "in_ipa": sum(1 for r in ent_rows if r[ix["in_ipa"]] == "true"),
        "outside_ipa": sum(1 for r in ent_rows if r[ix["in_ipa"]] == "false"),
        "coverage_by_theme": theme_cov, "coverage_by_field": field_cov,
        "values": len(R.values), "values_by_project": dict(Counter(v[3] for v in R.values)),
        "values_by_level": dict(Counter(v[7] for v in R.values)),
        "conflicts_entities_by_field": dict(cf_conf),
        "ipa_discrepancies_by_type": dict(Counter(d[1] for d in drows)),
        "ipa_discrepancies_by_level": dict(Counter(d[13] for d in drows)),
        "bridge_rows": len(br), "bridge_by_relation": dict(Counter(b[2] for b in br)),
        "bridge_by_level": dict(Counter(b[7] for b in br)),
        "indicators_rows": len(ind), "indicators_entities": len({r[0] for r in ind}),
        "geo_osm_rows": len(R.geo),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--release", required=True, help="AAAA-MM")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--inputs-dir", type=Path, help="copie congelate degli ingressi (inputs.tar.gz della release)")
    ap.add_argument("--previous", type=Path, help="cartella del rilascio precedente (per CHANGES.csv)")
    ap.add_argument("--pack-inputs", type=Path, help="scrive un tar.gz con tutti gli ingressi per la release GitHub")
    ap.add_argument("--check", action="store_true", help="rigenera in lavoro/ e confronta gli sha256 dei CSV")
    a = ap.parse_args()
    out = a.out or ROOT / "data" / "releases" / "indicepa-arricchito" / a.release
    if a.check:
        tmp = ROOT / "lavoro" / "indicepa-enriched-check" / a.release
        if tmp.exists():
            shutil.rmtree(tmp)
        m = build(a.release, tmp, a.inputs_dir, a.previous)
        old = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        bad = [k for k, v in m["outputs"].items() if k.endswith((".csv", ".csv.gz", ".json")) and
               old["outputs"].get(k, {}).get("sha256") != v["sha256"]]
        print("riproduzione identica" if not bad else f"differenze: {bad}")
        return 1 if bad else 0
    m = build(a.release, out, a.inputs_dir, a.previous)
    if a.pack_inputs:
        inp = Inputs(a.inputs_dir)
        with tarfile.open(a.pack_inputs, "w:gz") as tf:
            for it in m["inputs"]:
                p = inp.path(it["id"])
                suf = "".join(p.suffixes[-2:]) if p.name.endswith(".gz") else p.suffix
                ti = tf.gettarinfo(str(p), arcname=f"{it['id']}{suf}")
                ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = 0, 0, 0, "", ""
                with open(p, "rb") as f:
                    tf.addfile(ti, f)
    print(json.dumps(m["stats"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
