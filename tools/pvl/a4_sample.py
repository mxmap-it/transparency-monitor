"""Verifica A4 del livello 0 PVL: campione deterministico delle non conformità candidate, controllato solo sul
mirror locale (decisions/pvl-0.2.md, D5; piano docs/MEASUREMENT-GOAL-2026-12.md, W1-4).

Nessuna richiesta di rete. Vietate l'API della scheda CIG (dietro CAPTCHA) e Superset (PIANO §RUP): le prove sono
i file già scaricati da analisi-spesa-ict, con il loro sha256.
  - CIG BDNCP: tutte le versioni del CIG nei file del mirror (stesso ordine di R1 del livello 0);
  - aggiudicazioni BDNCP (`aggiudicazioni_csv.csv`);
  - avvisi PVL estratti (`link_cig.csv`) e, soprattutto, le **risposte grezze dell'API PVL archiviate**
    (`archivio/blobs/sha256/..`, una per pagina di 1.000 avvisi, indice in `lavoro/pvl/indice.jsonl`): ogni blob è
    riletto, il suo sha256 è ricalcolato e confrontato con il nome, e il CIG è cercato in tutto il testo, non solo
    nei campi che l'estrazione ha tenuto.

Campione: per ogni famiglia con stato `candidate_non_compliance` in `exemptions.FAMILIES` e per ogni mese di
pubblicazione, il CIG (o i `--per-cell` CIG) con lo sha256 più basso di «<seme>:<cig>». Stesso seme, stesso campione.

Esito per CIG (`verdict`), regole in ordine, la prima che vale:
  1. `explained_extraction_gap`  C1-bis: il CIG compare come oggetto (lotto) di un avviso in una risposta grezza
                                 dell'API PVL; C1: un avviso grezzo del CIG ha `documenti_di_gara_link` valorizzato.
                                 Il caso non è C1-bis o C1. Un CIG citato altrove (es. come CIG collegato di un'altra
                                 procedura) si registra in `archive_mentions_other` ma non spiega nulla.
  2. `explained_sda`             appalto specifico di un sistema dinamico (E15): gara `CONSIP_FARMACI` (SDAPA
                                 farmaci), oppure «sistema dinamico», «SDA», «SDAPA», «appalto specifico» nell'oggetto,
                                 oppure il campo `sistema_dinamico_acquisizione` dell'avviso con un valore affermativo
                                 («Sistema dinamico di acquisizione utilizzabile…» o i codici eForms `dps-list`,
                                 `dps-nlist`; «Nessun sistema dinamico…» e «none» dicono che non c'è).
  3. `unresolved_inactive_notice` C1: tutti gli avvisi del CIG risultano non attivi o oscurati.
  4. `unresolved_other_lot_in_pvl` C1-bis: un altro CIG della stessa gara (`numero_gara`) ha un avviso PVL: la
                                 pubblicazione può stare sotto un altro lotto.
  5. `unresolved_no_outcome`     C1-bis: nessun esito nel CIG, nessuna data di comunicazione dell'esito, nessuna
                                 aggiudicazione: dal mirror non si può escludere una procedura mai partita.
  6. `confirmed`                 nessuna spiegazione trovata nel mirror locale.
Tasso di conferma = confirmed / campione, per famiglia e in totale, con intervallo di Wilson al 95%.

Uscite in --out: a4_sample.csv (una riga per CIG, nessun nome, codici fiscali di persone fisiche oscurati),
a4_summary.json (seme, regole, conteggi, tassi, sha256 di ogni ingresso e dei blob letti).

    nice .venv/bin/python tools/pvl/a4_sample.py --cig-status esiti/pvl-exemptions/<data>/cig_status.parquet \\
        --out esiti/pvl-exemptions/<data> [--level0-summary lavoro/pvl-level0/<ciclo>/summary.json]
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from visibilita_pa.products.pvl import exemptions as ex  # noqa: E402

# la verifica A4 fa parte del metodo delle esenzioni (registro di METODO.md: exemptions-0.2)
METHOD = ex.EXEMPTIONS_METHOD
SCHEMA = "visibilita-pa.pvl.a4/0.1"
SEED = "a4-2026-12"
VERDICTS = ["explained_extraction_gap", "explained_sda", "unresolved_inactive_notice", "unresolved_other_lot_in_pvl",
            "unresolved_no_outcome", "confirmed"]
RULES_IT = {
    "explained_extraction_gap": "C1-bis: il CIG è oggetto di un avviso in una risposta grezza dell'API PVL archiviata; "
                                "C1: un avviso grezzo del CIG ha documenti_di_gara_link valorizzato",
    "explained_sda": "appalto specifico di un sistema dinamico (E15): gara CONSIP_FARMACI, testo dell'oggetto o campo "
                     "sistema_dinamico_acquisizione dell'avviso",
    "unresolved_inactive_notice": "C1: tutti gli avvisi del CIG non attivi o oscurati",
    "unresolved_no_outcome": "C1-bis: nessun esito, nessuna data di comunicazione dell'esito, nessuna aggiudicazione: "
                             "dal mirror non si esclude una procedura mai partita",
    "unresolved_other_lot_in_pvl": "C1-bis: un altro CIG della stessa gara ha un avviso PVL",
    "confirmed": "nessuna spiegazione nel mirror locale",
}
SDA_TEXT = re.compile(r"SISTEMA DINAMICO|\bSDAPA\b|\bSDA\b|APPALTO SPECIFICO|APPALTI SPECIFICI")
SDA_TENDER = ("CONSIP_FARMACI",)
# valori affermativi del campo sistema_dinamico_acquisizione (vocabolario dell'archivio PVL al 3/11/2026:
# «Nessun sistema dinamico di acquisizione» 640.922, «Sistema dinamico … solo da committenti elencati» 111.723,
# «none» 35.346, «Sistema dinamico … anche da committenti non elencati» 6.793, «dps-nlist» 104, «dps-list» 53)
SDA_FIELD = re.compile(r"^(SISTEMA DINAMICO|DPS-)", re.IGNORECASE)
MIRROR_COLUMNS = ["cig", "numero_gara", "tipo_scelta_contraente", "modalita_realizzazione", "oggetto_gara",
                  "oggetto_lotto", "stato", "DATA_CANCELLAZIONE", "ESITO", "DATA_COMUNICAZIONE_ESITO",
                  "data_scadenza_offerta", "DATA_ULTIMO_PERFEZIONAMENTO", "cf_amministrazione_appaltante",
                  "data_pubblicazione"]
SAMPLE_COLUMNS = ["cig", "family", "pub_month", "entity_cf", "entity_id", "verdict", "hypothesis", "procedure",
                  "tender_id", "result", "result_notified_on", "offer_deadline", "perfected_on", "award_records",
                  "mirror_versions", "latest_file", "latest_file_sha256", "extract_notices", "extract_with_link",
                  "archive_notices", "archive_active_notices", "archive_link_found", "archive_mentions_other", "sda_signal",
                  "other_lots_in_pvl", "archive_blob_sha256"]
HOME = Path(os.path.expanduser("~"))
ASI = Path(os.environ.get("ANALISI_SPESA_ICT", HOME / "analisi-spesa-ict"))


def sha256_file(p: Path) -> str:
    return ex.sha256_of(Path(p))


def wilson(x: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervallo di Wilson al 95% per x successi su n."""
    if n == 0:
        return (0.0, 1.0)
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def candidate_families() -> list[str]:
    return [f for f, (_, _, status, _) in ex.FAMILIES.items() if status == "candidate_non_compliance"]


def draw(rows, seed: str = SEED, per_cell: int = 1) -> list[dict]:
    """rows: dict con cig, family, pub_month (e altri campi). Per (famiglia, mese) i per_cell CIG con sha256 più basso."""
    cells: dict[tuple, list] = defaultdict(list)
    for r in rows:
        key = hashlib.sha256(f"{seed}:{r['cig']}".encode()).hexdigest()
        cells[(r["family"], r["pub_month"])].append((key, r))
    out = []
    for cell in sorted(cells):
        out += [r for _, r in sorted(cells[cell], key=lambda t: t[0])[:per_cell]]
    return out


def load_candidates(cig_status: Path, con) -> list[dict]:
    fams = candidate_families()
    q = (f"SELECT cig, family, pub_month, entity_cf, entity_id, hypothesis, outcome FROM read_parquet('{cig_status}') "
         f"WHERE family IN ({', '.join('?' for _ in fams)})")
    cols = ["cig", "family", "pub_month", "entity_cf", "entity_id", "hypothesis", "outcome"]
    return [dict(zip(cols, r)) for r in con.execute(q, fams).fetchall()]


def mirror_evidence(con, cig_dir: Path, cigs: list[str]) -> tuple[dict, dict]:
    """(versioni per CIG in ordine R1, CIG della stessa gara) dal mirror dei CIG."""
    files = ex.file_rank(cig_dir)
    paths = [p for _, p in files]
    con.execute("CREATE OR REPLACE TABLE file_rank(rank INTEGER, path VARCHAR)")
    con.executemany("INSERT INTO file_rank VALUES (?, ?)", files)
    con.execute("CREATE OR REPLACE TABLE sample(cig VARCHAR)")
    con.executemany("INSERT INTO sample VALUES (?)", [(c,) for c in cigs])
    con.execute(f"""CREATE OR REPLACE TABLE allv AS SELECT v.*, r.rank FROM read_csv({paths}, delim=';', header=true,
        all_varchar=true, union_by_name=true, ignore_errors=true, filename=true) v JOIN file_rank r ON r.path = v.filename
        WHERE v.cig IN (SELECT cig FROM sample) OR v.numero_gara IN (
          SELECT DISTINCT x.numero_gara FROM read_csv({paths}, delim=';', header=true, all_varchar=true,
            union_by_name=true, ignore_errors=true) x WHERE x.cig IN (SELECT cig FROM sample) AND coalesce(x.numero_gara, '') <> '')""")
    have = {r[0] for r in con.execute("DESCRIBE allv").fetchall()}
    sel = ", ".join(f'"{c}"' if c in have else f"NULL AS \"{c}\"" for c in MIRROR_COLUMNS)
    versions: dict[str, list[dict]] = defaultdict(list)
    for r in con.execute(f"SELECT {sel}, filename, rank FROM allv WHERE cig IN (SELECT cig FROM sample) ORDER BY cig, rank").fetchall():
        d = dict(zip([*MIRROR_COLUMNS, "filename", "rank"], r))
        versions[d["cig"]].append(d)
    siblings: dict[str, set] = defaultdict(set)
    for gara, cig in con.execute("SELECT DISTINCT numero_gara, cig FROM allv WHERE coalesce(numero_gara, '') <> ''").fetchall():
        siblings[gara].add(cig)
    return versions, siblings


def award_evidence(con, path: Path, cigs: list[str]) -> dict:
    if not path or not Path(path).exists():
        return {}
    out: dict[str, int] = Counter()
    for (cig,) in con.execute(f"SELECT cig FROM read_csv('{path}', delim=';', header=true, all_varchar=true, "
                              f"ignore_errors=true) WHERE cig IN (SELECT cig FROM sample)").fetchall():
        out[cig] += 1
    return out


def extract_evidence(con, path: Path, cigs: set[str]) -> dict:
    """Avvisi di link_cig.csv per i CIG dati: {cig: [(id_avviso, codice_scheda, has_link)]}."""
    con.execute("CREATE OR REPLACE TABLE want(cig VARCHAR)")
    con.executemany("INSERT INTO want VALUES (?)", [(c,) for c in sorted(cigs)])
    out: dict[str, list] = defaultdict(list)
    for cig, ida, sch, link in con.execute(
            f"SELECT cig, id_avviso, codice_scheda, coalesce(documenti_di_gara_link, '') <> '' FROM read_csv('{path}', "
            f"header=true, all_varchar=true) WHERE cig IN (SELECT cig FROM want)").fetchall():
        out[cig].append((ida, sch, bool(link)))
    return out


def _walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from _walk(v, f"{path}.{k}" if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _walk(v, f"{path}[{i}]")
    else:
        yield path, o


def notice_facts(notice: dict, cig: str) -> dict:
    links, sda, where = [], [], []
    for path, v in _walk(notice):
        key = path.rsplit(".", 1)[-1]
        if key == "documenti_di_gara_link" and isinstance(v, str) and v.strip():
            links.append(v.strip())
        if key == "sistema_dinamico_acquisizione" and isinstance(v, str) and v.strip():
            sda.append(v.strip())
        if isinstance(v, str) and cig in v:
            where.append(path)
    return {"id": notice.get("idAvviso"), "schema": notice.get("codiceScheda"),
            "active": notice.get("attivo") is not False and notice.get("oscurato") is not True,
            "links": len(links), "sda": sorted(set(sda)), "where": where,
            "as_item": any(re.search(r"\.items\[\d+\]\.cig$", w) for w in where)}


def archive_scan(index: Path, blobs: Path, cigs: list[str]) -> tuple[dict, dict]:
    """Cerca i CIG in tutte le risposte grezze archiviate. ({cig: [fatti dell'avviso + blob]}, resoconto)."""
    hashes = []
    seen = set()
    with open(index, encoding="utf-8") as f:
        for line in f:
            try:
                h = json.loads(line).get("sha256")
            except ValueError:
                continue
            if h and h not in seen:
                seen.add(h)
                hashes.append(h)
    pat = re.compile(b"|".join(re.escape(c.encode()) for c in sorted(cigs)))
    found: dict[str, list] = defaultdict(list)
    rep = Counter()
    for h in hashes:
        p = blobs / h[:2] / h[2:4] / f"{h}.json.gz"
        if not p.exists():
            rep["missing"] += 1
            continue
        raw = gzip.decompress(p.read_bytes())
        rep["read"] += 1
        rep["bytes"] += len(raw)
        if hashlib.sha256(raw).hexdigest() != h:
            rep["sha256_mismatch"] += 1
            continue
        hits = {m.group(0).decode() for m in pat.finditer(raw)}
        if not hits:
            continue
        rep["blobs_with_hits"] += 1
        for n in json.loads(raw).get("content") or []:
            s = json.dumps(n, ensure_ascii=False)
            for cig in hits:
                if cig in s:
                    found[cig].append({**notice_facts(n, cig), "blob": h})
    rep["blobs"] = len(hashes)
    return found, dict(rep)


def sda_signal(latest: dict, notices: list[dict]) -> str:
    gara = (latest.get("numero_gara") or "").upper()
    if gara.startswith(SDA_TENDER):
        return "tender_" + gara.split("_")[0].lower() + "_" + gara.split("_")[1].lower()
    text = f"{latest.get('oggetto_gara') or ''} {latest.get('oggetto_lotto') or ''}".upper()
    if SDA_TEXT.search(text):
        return "object_text"
    for n in notices:
        if any(SDA_FIELD.match(v) for v in n["sda"]):
            return "notice_field"
    return ""


def judge(row: dict, latest: dict, awards: int, archive: list, other_lots: int) -> str:
    """archive: solo gli avvisi grezzi in cui il CIG è oggetto (lotto) dell'avviso."""
    c1bis = row["outcome"] == "C1bis_no_pvl_notice"
    if c1bis and archive:
        return "explained_extraction_gap"
    if not c1bis and any(n["links"] for n in archive):
        return "explained_extraction_gap"
    if sda_signal(latest, archive):
        return "explained_sda"
    if not c1bis and archive and not any(n["active"] for n in archive):
        return "unresolved_inactive_notice"
    if c1bis and other_lots:
        return "unresolved_other_lot_in_pvl"
    if c1bis and not (latest.get("ESITO") or "").strip() and not (latest.get("DATA_COMUNICAZIONE_ESITO") or "").strip() \
            and not awards:
        return "unresolved_no_outcome"
    return "confirmed"


def run(a) -> dict:
    import duckdb

    con = duckdb.connect()
    con.execute(f"SET memory_limit='{a.memory}'; SET threads={a.threads}")
    cands = load_candidates(a.cig_status, con)
    sample = draw(cands, a.seed, a.per_cell)
    cigs = [r["cig"] for r in sample]
    versions, siblings = mirror_evidence(con, a.cig_dir, cigs)
    awards = award_evidence(con, a.aggiudicazioni, cigs)
    sib_of = {}
    for r in sample:
        latest = (versions.get(r["cig"]) or [{}])[-1]
        gara = latest.get("numero_gara") or ""
        sib_of[r["cig"]] = sorted(siblings.get(gara, set()) - {r["cig"]}) if gara else []
    extract = extract_evidence(con, a.pvl, set(cigs) | {s for v in sib_of.values() for s in v})
    archive, scan = archive_scan(a.pvl_index, a.blobs, cigs)
    file_sha = {}
    if a.level0_summary and Path(a.level0_summary).exists():
        for x in json.loads(Path(a.level0_summary).read_text(encoding="utf-8"))["inputs"].get("sha256", []):
            if x.get("role") == "cig":
                file_sha[x["file"]] = x["sha256"]
    rows = []
    for r in sample:
        vs = versions.get(r["cig"]) or []
        latest = vs[-1] if vs else {}
        fname = Path(latest.get("filename") or "").name
        if fname and fname not in file_sha:
            file_sha[fname] = sha256_file(Path(latest["filename"]))
        arch = [n for n in archive.get(r["cig"], []) if n["as_item"]]
        mentions = len({n["id"] for n in archive.get(r["cig"], []) if not n["as_item"]})
        other = sum(1 for s in sib_of[r["cig"]] if extract.get(s))
        verdict = judge(r, latest, awards.get(r["cig"], 0), arch, other)
        rows.append({
            "cig": r["cig"], "family": r["family"], "pub_month": r["pub_month"], "entity_cf": r["entity_cf"],
            "entity_id": r["entity_id"], "verdict": verdict, "hypothesis": r["hypothesis"],
            "procedure": latest.get("tipo_scelta_contraente") or "", "tender_id": latest.get("numero_gara") or "",
            "result": latest.get("ESITO") or "", "result_notified_on": (latest.get("DATA_COMUNICAZIONE_ESITO") or "")[:10],
            "offer_deadline": (latest.get("data_scadenza_offerta") or "")[:10],
            "perfected_on": (latest.get("DATA_ULTIMO_PERFEZIONAMENTO") or "")[:10],
            "award_records": awards.get(r["cig"], 0), "mirror_versions": len(vs), "latest_file": fname,
            "latest_file_sha256": file_sha.get(fname, ""),
            "extract_notices": len(extract.get(r["cig"], [])),
            "extract_with_link": sum(1 for x in extract.get(r["cig"], []) if x[2]),
            "archive_notices": len({n["id"] for n in arch}), "archive_active_notices": len({n["id"] for n in arch if n["active"]}),
            "archive_link_found": any(n["links"] for n in arch), "archive_mentions_other": mentions,
            "sda_signal": sda_signal(latest, arch),
            "other_lots_in_pvl": other, "archive_blob_sha256": ";".join(sorted({n["blob"] for n in arch})),
        })
    for r in rows:  # nessun codice fiscale di persona fisica in chiaro
        for k in ("entity_cf", "entity_id"):
            if re.fullmatch(ex.NATURAL_PERSON_CF, (r[k] or "").upper()):
                r[k] = ex.REDACTED_ENTITY
    a.out.mkdir(parents=True, exist_ok=True)
    with open(a.out / "a4_sample.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, SAMPLE_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["family"], r["pub_month"], r["cig"])))
    fam_size = Counter(r["family"] for r in cands)
    month_size = Counter((r["family"], r["pub_month"]) for r in cands)
    by_family = {}
    for fam in candidate_families():
        fr = [r for r in rows if r["family"] == fam]
        x = sum(1 for r in fr if r["verdict"] == "confirmed")
        lo, hi = wilson(x, len(fr))
        weighted = sum(month_size[(fam, r["pub_month"])] for r in fr if r["verdict"] == "confirmed")
        by_family[fam] = {"population": fam_size[fam], "sample": len(fr), "confirmed": x,
                          "confirmation_rate": round(x / len(fr), 4) if fr else None,
                          "wilson95": [round(lo, 4), round(hi, 4)],
                          "verdicts": dict(sorted(Counter(r["verdict"] for r in fr).items())),
                          "month_weighted_confirmed": weighted}
    x = sum(1 for r in rows if r["verdict"] == "confirmed")
    lo, hi = wilson(x, len(rows))
    summary = {
        "schema": SCHEMA, "method_version": METHOD, "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seed": a.seed, "per_cell": a.per_cell, "network": "none (solo mirror locale: niente API della scheda CIG né Superset)",
        "families": candidate_families(), "rules": RULES_IT,
        "sample": len(rows), "cells": len(month_size), "confirmed": x,
        "confirmation_rate": round(x / len(rows), 4) if rows else None, "wilson95": [round(lo, 4), round(hi, 4)],
        "verdicts": dict(sorted(Counter(r["verdict"] for r in rows).items())), "by_family": by_family,
        "note": ("month_weighted_confirmed: somma, sui mesi con il caso confermato, dei CIG candidati di quel mese "
                 "(stima indicativa: un caso per strato, nessun intervallo)"),
        "archive": scan,
        "inputs": {
            "cig_status": {"path": str(a.cig_status), "sha256": sha256_file(a.cig_status)},
            "cig_files": dict(sorted(file_sha.items())),
            "aggiudicazioni": ({"path": str(a.aggiudicazioni), "sha256": sha256_file(a.aggiudicazioni)}
                               if a.aggiudicazioni and Path(a.aggiudicazioni).exists() else None),
            "pvl_extract": {"path": str(a.pvl), "sha256": sha256_file(a.pvl)},
            "pvl_index": {"path": str(a.pvl_index), "sha256": sha256_file(a.pvl_index)},
            "level0_summary": str(a.level0_summary) if a.level0_summary else None,
        },
    }
    (a.out / "a4_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cig-status", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", default=SEED)
    ap.add_argument("--per-cell", type=int, default=1)
    ap.add_argument("--cig-dir", type=Path, default=ASI / "lavoro" / "cig_completo")
    ap.add_argument("--aggiudicazioni", type=Path, default=ASI / "lavoro" / "aggiudicazioni" / "aggiudicazioni_csv.csv")
    ap.add_argument("--pvl", type=Path, default=ASI / "lavoro" / "pvl" / "link_cig.csv")
    ap.add_argument("--pvl-index", type=Path, default=ASI / "lavoro" / "pvl" / "indice.jsonl")
    ap.add_argument("--blobs", type=Path, default=ASI / "archivio" / "blobs" / "sha256")
    ap.add_argument("--level0-summary", type=Path, help="summary.json del livello 0 con gli sha256 dei file CIG")
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--memory", default="4GB")
    s = run(ap.parse_args(argv))
    print(json.dumps({k: s[k] for k in ("sample", "cells", "confirmed", "confirmation_rate", "wilson95", "verdicts",
                                        "archive")}, indent=1, ensure_ascii=False))
    for fam, v in s["by_family"].items():
        print(f"{fam:34} {v['confirmed']:>3}/{v['sample']:<3} {v['confirmation_rate']}  {v['wilson95']}  {v['verdicts']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
