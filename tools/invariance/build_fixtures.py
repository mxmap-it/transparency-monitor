"""Fixture d'invarianza sui dati reali di novembre 2026 (W1-14, gap OPS-13 del piano docs/MEASUREMENT-GOAL-2026-12.md).

Le fixture della 1.2.x (`tests/fixture/misure`, `attesi.json`) coprono solo il metodo AT 1.x. Qui si congelano
campioni REALI, anonimizzati, con l'esito che il codice di oggi ne ricava, per i metodi in uso:

| parte              | campione                                                     | funzioni sotto controllo                     |
|--------------------|--------------------------------------------------------------|----------------------------------------------|
| `pvl_level1`       | 200 URL del run 2026-11-pvl, stratificati per esito, con     | level1.classify, ooni.apply, final_outcome   |
|                    | tutti i tentativi (regola dei 3 giorni)                      | (regola dei 3 giorni), caratteristica C2/C3  |
| `at_map`           | ≥ 100 risorse della mappa cross-pvl-2026-11, enti interi     | map.section_status, rules.rule_of, ruolo,    |
|                    |                                                              | verdetto per ente, make_real_data.at_entity  |
| `countercheck`     | 50 righe della controprova residenziale (fonte × verdetto)   | clients.summary/classify, home_check         |
| `discovery_pilot`  | i 180 enti del pilota dell'imbuto (pilot-2026-12-01)         | discovery.entity_outcome, l5_reason          |
| `real_data`        | mini-ingresso di tools/make_real_data.py (14 enti scelti per | make_real_data.main (importato, non          |
|                    | caso: stati AT, uffici, autonomi, link scritti male, TLS…)   | modificato): run.json intero                 |

Anonimizzazione: solo i campi che le funzioni leggono (liste bianche); niente IP (né del server né di casa), niente
origin_id con nomi, niente intestazioni, nomi di persone, email o PEC (le colonne IPA e SFE dei responsabili e dei
recapiti non entrano). URL, host e codici fiscali sono quelli degli enti pubblici, già pubblici nelle fonti.

Due passi:
- `extract` (come mxmap.it: legge i DB in sola lettura) scrive gli ingressi `<parte>.inputs.json` e, per
  `real_data`, la cartella `real_data/`; poi esegue `freeze`;
- `freeze --reason "<versione di METODO>"` ricalcola gli esiti attesi `<parte>.expected.json` dagli ingressi
  congelati, con il codice di oggi, e registra il motivo in `manifest.json`. Si usa SOLO dopo un cambio di metodo
  dichiarato in METODO.md (stessa regola di attesi.json): il test `tests/test_invariance.py` fallisce finché gli
  esiti cambiano senza che le fixture siano rigenerate. Ogni voce della storia dice con quale codice: commit e file
  modificati (`code`, dalla invariance-0.2). Con file non committati in visibilita_pa/ o tools/ `freeze` ed
  `extract` si rifiutano: si congela da un checkout pulito, oppure con `--allow-dirty`, che registra i file
  modificati nella voce (le versioni lette dal codice sono allora quelle dell'albero di lavoro, non del commit).
- `check` confronta gli esiti di oggi con quelli congelati ed elenca le differenze.

Uso:
    sudo -u mxmap.it .venv/bin/python tools/invariance/build_fixtures.py extract
    .venv/bin/python tools/invariance/build_fixtures.py freeze --reason "pvl-L1-0.4: rc 3 come invalid_url" [--only pvl_level1] [--allow-dirty]
    .venv/bin/python tools/invariance/build_fixtures.py check
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import importlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

FIX = ROOT / "tests" / "fixture" / "invariance"
L = ROOT / "lavoro"
VERSION = "invariance-0.2"
SEED = "invariance-2026-12-01"
PARTS = ("pvl_level1", "at_map", "countercheck", "discovery_pilot", "real_data")

SOURCES = {
    "pvl_level1_db": L / "pvl-level1" / "2026-11-pvl.sqlite",
    "pvl_level1_csv": L / "pvl-level1" / "2026-11-pvl" / "level1.csv",
    "countercheck_db": L / "residential" / "countercheck-2026-11.sqlite",
    "at_map_db": L / "at-map" / "cross-pvl-2026-11.sqlite",
    "discovery_db": L / "at-discovery" / "discovery.sqlite",
}
DISCOVERY_RUN = "pilot-2026-12-01"

# mini-ingresso di make_real_data: un ente per caso (scelti sul run.json del 1/12 sera fra gli enti con 5-200 CIG)
REAL_DATA_ENTITIES = {
    "00050460856": "AT in regola, un URL PVL confermato KO",
    "00008010803": "AT non indicizzabile (robots), KO confermati e candidati",
    "00053930384": "AT bloccata ai datacenter, catena TLS incompleta, URL bloccati ai datacenter",
    "01486510421": "AT accessibile solo a browser",
    "00040060865": "AT non misurata, un candidato",
    "00046840864": "solo albo pretorio (non conta): AT non misurata; URL bloccati ai datacenter",
    "80000040677": "ente con un'articolazione aggregata (SFE)",
    "00608860581": "ente autonomo collegato a un ministero",
    "80002690487": "ente con un ente autonomo collegato",
    "92094410807": "ente autonomo, link con refuso dell'host",
    "02326130511": "link a host interni",
    "01275660320": "link a un .gov.it scaduto",
    "00179840699": "sito IPA .gov.it scaduto, sito non trovato",
    "01464570702": "sezione AT rimisurata (cambiamento registrato)",
}


# --- utilità ---------------------------------------------------------------------------------------

def key(s: str) -> str:
    return hashlib.sha256((s + SEED).encode()).hexdigest()


def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def ro(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=120)


def pick(d: dict, keys) -> dict:
    return {k: d[k] for k in keys if k in d and d[k] not in (None, "", [], {})}


def stratified(groups: dict[str, list[str]], total: int) -> list[str]:
    """Al più `total` elementi, ripartiti alla pari fra i gruppi (il resto dei gruppi piccoli va agli altri),
    nell'ordine deterministico di sha256(id + seme)."""
    groups = {g: sorted(v, key=key) for g, v in groups.items() if v}
    quota, out, left = {g: 0 for g in groups}, [], total
    while left > 0:
        open_ = [g for g in sorted(groups) if quota[g] < len(groups[g])]
        if not open_:
            break
        share = max(1, left // len(open_))
        for g in open_:
            add = min(share, len(groups[g]) - quota[g], left)
            quota[g] += add
            left -= add
            if left <= 0:
                break
    for g in sorted(groups):
        out += groups[g][:quota[g]]
    return out


# --- PVL livello 1 -----------------------------------------------------------------------------------

L1_FETCH = ("status", "final_url", "redirects", "curl_rc", "error", "content_type", "bytes", "title",
            "has_password_field", "signatures", "tls_incomplete_chain", "tls_subtype", "tls_verify_code", "meta_refresh")
L1_OONI = ("ooni_version", "ooni_experiment", "ooni_failure", "ooni_failed_operation", "ooni_http_status",
           "ooni_tool_error")
L1_OUT = ("outcome", "detail", "signals", "tls_content_readable", "tls_subtype", "curl_outcome")


def l1_minimal(d: dict) -> dict:
    out = {"fetch": {k: d["fetch"][k] for k in L1_FETCH if k in (d.get("fetch") or {})}}
    if d.get("fetch_noverify"):
        out["fetch_noverify"] = {"status": d["fetch_noverify"].get("status")}
    if d.get("ooni"):
        out["ooni"] = {k: d["ooni"][k] for k in L1_OONI if k in d["ooni"]}
    return out


def extract_pvl_level1(n: int = 200) -> list[dict]:
    c = ro(SOURCES["pvl_level1_db"])
    first = defaultdict(list)
    for uid, outcome in c.execute("SELECT url_id, outcome FROM measures WHERE origin = 'server' AND attempt = 1"):
        first[outcome].append(uid)
    chosen = stratified(first, n)
    items = []
    for uid in sorted(chosen, key=key):
        url, host = c.execute("SELECT url, host FROM urls WHERE url_id = ?", (uid,)).fetchone()
        att = [{"attempt": a, "ts": ts, "stored_outcome": o, "data": l1_minimal(json.loads(d))}
               for a, ts, o, d in c.execute("SELECT attempt, ts, outcome, data FROM measures WHERE url_id = ? AND "
                                            "origin = 'server' ORDER BY attempt", (uid,))]
        items.append({"url_id": uid, "url": url, "host": host, "attempts": att})
    return items


def l1_classify(url: str, d: dict) -> dict:
    from visibilita_pa.core import ooni
    from visibilita_pa.products.pvl import level1
    k = level1.classify(url, d.get("fetch") or {}, d.get("fetch_noverify"))
    if k["outcome"] not in level1.NO_OONI_OUTCOMES and d.get("ooni"):  # come measure_one (pvl-L1-0.4)
        k = ooni.apply(k, d["ooni"], level1.NETWORK_OUTCOMES)
    return {x: k[x] for x in L1_OUT if x in k}


def compute_pvl_level1(items: list[dict]) -> list[dict]:
    from visibilita_pa.products.pvl import level1
    out = []
    for it in items:
        ks, series = [], []
        for a in it["attempts"]:
            k = l1_classify(it["url"], a["data"])
            ks.append(k)
            series.append((a["attempt"], a["ts"], k["outcome"], a["data"]))
        f = level1.final_outcome(series)
        out.append({"url_id": it["url_id"], "attempts": ks,
                    "final": {"outcome": f["outcome"], "characteristic": level1.OUTCOMES.get(f["outcome"], ""),
                              "confirmation": f["confirmation"], "ko_days": f["ko_days"]}})
    return out


# --- mappa AT ------------------------------------------------------------------------------------------

RES_KEYS = ("resource_id", "kind", "host", "url", "relation", "discovered_via", "role", "accessibility",
            "indexability", "accepted_by", "first_seen", "last_seen", "page_sha256", "robots_section_sha256")
EVIDENCE_KEYS = ("client", "ts", "method_version", "engines_blocked", "title", "status", "server_outcome",
                 "active_block", "final_url", "remeasure_label")
LADDER_KEYS = ("client", "status", "kind", "accepted", "firme", "titolo")
RESIDENTIAL_KEYS = ("accepted_by", "active_block", "tls_chain_incomplete", "access_scope", "ts")


def ladder(cl) -> list[dict]:
    return [{k: x.get(k) for k in LADDER_KEYS} for x in (cl or []) if isinstance(x, dict)]


def resource_minimal(r: dict) -> dict:
    out = {k: r[k] for k in RES_KEYS if k in r}
    ev = r.get("evidence") or {}
    out["evidence"] = {k: ev[k] for k in EVIDENCE_KEYS if k in ev}
    if "origin_id" in ev:
        out["evidence"]["origin_id"] = ev["origin_id"].split("/")[0]   # «residential/<nome>» → «residential»
    if r.get("clients"):
        out["clients"] = ladder(r["clients"])
    if r.get("residential"):
        rs = r["residential"]
        out["residential"] = {k: rs[k] for k in RESIDENTIAL_KEYS if k in rs}
        out["residential"]["origin_id"] = (rs.get("origin_id") or "").split("/")[0]
        out["residential"]["clients"] = ladder(rs.get("clients"))
    if r.get("remeasured"):
        out["remeasured"] = r["remeasured"]
    return out


def at_stratum(r: dict) -> str:
    from visibilita_pa.products.at import rules
    ixv = (r.get("indexability") or {}).get("Googlebot", "")
    return "|".join([r.get("kind", ""), r.get("accessibility", ""), ixv, rules.rule_of(r) or "",
                     ((r.get("residential") or {}).get("access_scope") or ""), r.get("discovered_via", ""),
                     "remeasured" if r.get("remeasured") else ""])


def extract_at_map(n: int = 100, max_resources: int = 6) -> list[dict]:
    c = ro(SOURCES["at_map_db"])
    maps = {eid: json.loads(d) for eid, d in c.execute("SELECT entity_id, data FROM maps")}
    perimeter = {}
    with open(L / "at-map" / "ipa-reconcile-2026-11-11" / "perimeter.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            perimeter[row["cf"]] = row.get("ipa_site") or ""
    by_stratum = defaultdict(set)
    for eid, m in maps.items():
        if len(m.get("resources") or []) <= max_resources:
            for r in m["resources"]:
                by_stratum[at_stratum(r)].add(eid)
    chosen, count = [], 0
    rounds = 0
    while count < n and rounds < 20:
        for s in sorted(by_stratum, key=key):
            cand = sorted(by_stratum[s] - set(chosen), key=key)
            if cand and count < n:
                chosen.append(cand[0])
                count += len(maps[cand[0]]["resources"])
        rounds += 1
    out = []
    for eid in sorted(chosen, key=key):
        m = maps[eid]
        out.append({"entity_id": eid, "ipa_site": perimeter.get(eid, ""), "updated": m.get("updated", ""),
                    "resources": [resource_minimal(r) for r in m["resources"]]})
    return out


def compute_at_map(entities: list[dict]) -> list[dict]:
    import make_real_data as mr
    atmap = importlib.import_module("visibilita_pa.products.at.map")
    from visibilita_pa.products.at import indexability as ix, rules
    out = []
    for m in entities:
        doc = {"entity_id": m["entity_id"], "updated": m["updated"], "resources": m["resources"]}
        v = atmap.apply_rules_to_map(doc)
        at = mr.at_entity(doc, m["ipa_site"])
        out.append({
            "entity_id": m["entity_id"],
            "resources": [{"resource_id": r["resource_id"], "section_status": list(atmap.section_status(r)),
                           "rule": rules.rule_of(r) or "", "role": ix.role(r),
                           "engines_blocked": ix.engines_blocked(r.get("indexability") or {})}
                          for r in m["resources"]],
            "entity_verdict": v["entity_verdict"]["verdict"],
            "blocked_sections": [b["resource_id"] for b in v["entity_verdict"]["blocked_sections"]],
            "albo_sections": [b["resource_id"] for b in v["entity_verdict"]["albo_sections"]],
            "excluded": [[x.get("resource_id", ""), x.get("rule", "")] for x in v["excluded_resources"]],
            "entity_summary": v["entity_summary"],
            "monitor": {"status": at["status"], "outcome": at.get("outcome", ""), "verdict": at.get("verdict", ""),
                        "platform": at.get("platform", ""), "confidence": mr.confidence.level(at["signals"])}})
    return out


# --- controprova residenziale ---------------------------------------------------------------------------

def extract_countercheck(n: int = 50) -> list[dict]:
    import duckdb
    c = ro(SOURCES["countercheck_db"])
    rows = {}
    groups = defaultdict(list)
    for (source, item_id, url, host, server_outcome, lad, active_block, verdict, srv_ok, home_acc, home_kind,
         ts) in c.execute("SELECT source, item_id, url, host, server_outcome, ladder, active_block, verdict, "
                          "server_now_accepted, home_accepted, home_kind, ts FROM results"):
        try:
            lad = json.loads(lad or "[]")
        except ValueError:
            continue
        if not isinstance(lad, list) or not all(isinstance(x, dict) and {"client", "accepted", "kind"} <= set(x)
                                                for x in lad):
            continue
        rid = f"{source}|{item_id}"
        rows[rid] = {"source": source, "item_id": item_id, "url": url, "host": host, "server_outcome": server_outcome,
                     "ladder": ladder(lad), "stored": {"active_block": active_block or "", "verdict": verdict or "",
                                                        "server_now_accepted": srv_ok, "home_accepted": home_acc,
                                                        "home_kind": home_kind or ""},
                     "date": (ts or "")[:10]}
        groups[f"{source}|{verdict}"].append(rid)
    chosen = stratified(groups, n)
    hosts = {rows[r]["host"] for r in chosen if rows[r]["source"].startswith("pvl-level1")}
    host_verdicts = defaultdict(Counter)
    for host, verdict in c.execute("SELECT host, verdict FROM results WHERE source IN ('pvl-level1', "
                                   "'pvl-level1-access')"):
        if host in hosts:
            host_verdicts[host][verdict or ""] += 1
    uids = [rows[r]["item_id"] for r in chosen if rows[r]["source"].startswith("pvl-level1")]
    l1 = {}
    if uids:
        d = duckdb.connect()
        d.execute("SET threads=2; SET memory_limit='2GB'")
        inlist = ",".join(f"'{u}'" for u in uids if all(ch in "0123456789abcdef" for ch in u))
        for uid, outcome, ch, conf, readable, status in d.execute(
                f"""SELECT url_id, outcome, coalesce(characteristic, ''), coalesce(confirmation, ''),
                coalesce(tls_content_readable, ''), coalesce(status, '') FROM read_csv('{SOURCES["pvl_level1_csv"]}',
                header=true, all_varchar=true) WHERE url_id IN ({inlist})""").fetchall():
            l1[uid] = {"outcome": outcome, "characteristic": ch, "confirmation": conf, "tls_content_readable": readable,
                       "status": status}
    out = []
    for rid in sorted(chosen, key=key):
        r = rows[rid]
        if r["source"].startswith("pvl-level1"):
            r["level1"] = l1.get(r["item_id"], {})
            r["host_verdicts"] = dict(sorted(host_verdicts[r["host"]].items()))
        out.append(r)
    return out


def compute_countercheck(rows: list[dict]) -> list[dict]:
    from visibilita_pa.core import clients
    from visibilita_pa.products.pvl import home_check
    out = []
    for r in rows:
        s = clients.summary(r["ladder"])
        e = {"source": r["source"], "item_id": r["item_id"], "accepted_by": s["accepted_by"],
             "active_block": s["active_block"], "tls_chain_incomplete": s["tls_chain_incomplete"],
             "home_passed": r["stored"]["verdict"] in home_check.HOME_PASSED}
        if r.get("level1"):
            l1 = r["level1"]
            args = (l1["outcome"], l1["characteristic"], l1["confirmation"], r["host"])
            e["url_state"] = home_check.url_state(l1["outcome"], l1["characteristic"], l1["confirmation"],
                                                  r["stored"]["verdict"])
            # status (401/403/429 = risposta di accesso, pvl-home-check-0.2): aggiunto alle fixture il 2/12
            kw = {"status": l1.get("status", "")}
            e["final_state"] = home_check.final_state(*args, r["stored"]["verdict"], Counter(r["host_verdicts"]),
                                                      l1["tls_content_readable"], **kw)
            e["final_state_without_url_verdict"] = home_check.final_state(*args, None, Counter(r["host_verdicts"]),
                                                                          l1["tls_content_readable"], **kw)
        out.append(e)
    return out


# --- imbuto AT (pilota) ---------------------------------------------------------------------------------

def attempt_minimal(level, outcome, at_url, link_kind, method_version, egress, ts, detail) -> dict:
    d = json.loads(detail or "{}")
    det = pick(d, ("reason", "home_access"))
    if d.get("candidates"):
        det["candidates"] = [{k: c.get(k) for k in ("score", "access")} for c in d["candidates"] if isinstance(c, dict)]
    return {"level": level, "outcome": outcome, "at_url": at_url or "", "link_kind": link_kind or "",
            "method_version": method_version or "", "egress": egress or "", "ts": ts or "", "detail": det}


def extract_discovery_pilot() -> list[dict]:
    c = ro(SOURCES["discovery_db"])
    ents = c.execute("SELECT entity_id, stratum FROM entities WHERE run = ? ORDER BY entity_id",
                     (DISCOVERY_RUN,)).fetchall()
    status = {eid: {"outcome": o, "level": lv, "l5_pending": lp} for eid, o, lv, lp in c.execute(
        "SELECT entity_id, outcome, level, l5_pending FROM entity_status WHERE run = ?", (DISCOVERY_RUN,))}
    out = []
    for eid, stratum in ents:
        att = [attempt_minimal(*a) for a in c.execute(
            "SELECT level, outcome, at_url, link_kind, method_version, egress, ts, detail FROM attempts WHERE run = ? "
            "AND entity_id = ? ORDER BY id", (DISCOVERY_RUN, eid))]
        out.append({"entity_id": eid, "stratum": stratum, "attempts": att, "stored": status.get(eid, {})})
    return out


def compute_discovery_pilot(entities: list[dict]) -> list[dict]:
    d = importlib.import_module("visibilita_pa.products.at.discovery")
    out = []
    for e in entities:
        o = d.entity_outcome(e["attempts"])
        out.append({"entity_id": e["entity_id"], "outcome": o["outcome"], "level": o.get("level", ""),
                    "at_url": o.get("at_url", ""), "link_kind": o.get("link_kind", ""),
                    "levels_tried": o.get("levels_tried", []), "l5_reason": d.l5_reason(o, e["attempts"])})
    return out


# --- mini-ingresso di make_real_data ---------------------------------------------------------------------

RD = FIX / "real_data"
IPA_KEEP = ("Codice_IPA", "Denominazione_ente", "Codice_fiscale_ente", "Codice_Categoria", "Codice_comune_ISTAT",
            "Sito_istituzionale")  # niente responsabili, indirizzi, email e PEC
SFE_KEEP = ("Codice_fiscale_sfe", "Codice_comune_ISTAT")
DEFAULT_INPUTS = None  # riempito da _mr_defaults()


def _mr_defaults() -> dict:
    import make_real_data as mr
    return dict(mr.DEFAULTS)


def _csv_rows(path: Path, pred, keep=None, encoding="utf-8"):
    with open(path, encoding=encoding, newline="") as f:
        r = csv.DictReader(f)
        cols = list(keep) if keep else r.fieldnames
        return cols, [{k: row.get(k, "") for k in cols} for row in r if pred(row)]


def _write_csv(path: Path, cols, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cols), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def _jsonl_rows(path: Path, pred) -> list[dict]:
    out = []
    if not path.exists():
        return out
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            try:
                rec = json.loads(ln)
            except ValueError:
                continue
            if isinstance(rec, dict) and pred(rec):
                out.append(rec)
    return out


def extract_real_data() -> dict:
    import duckdb
    P = _mr_defaults()
    chosen = set(REAL_DATA_ENTITIES)
    # chiusura sulle articolazioni e sugli enti autonomi collegati (mappa degli uffici)
    om_cols, om = _csv_rows(P["office_map"], lambda r: True)
    cfs = set(chosen)
    for _ in range(3):  # articolazioni ed enti autonomi collegati, poi le articolazioni di questi
        cfs |= {r["office_cf"] for r in om if r["parent_cf"] in cfs}
    om_rows = [r for r in om if r["office_cf"] in cfs or r["parent_cf"] in cfs]
    if RD.exists():
        for p in sorted(RD.rglob("*"), reverse=True):
            p.unlink() if p.is_file() else p.rmdir()
    RD.mkdir(parents=True, exist_ok=True)
    _write_csv(RD / "office-map.csv", om_cols, om_rows)
    cols, rows = _csv_rows(P["perimeter"], lambda r: r["cf"] in cfs)
    _write_csv(RD / "perimeter.csv", cols, rows)
    cols, rows = _csv_rows(P["ipa"], lambda r: r["Codice_fiscale_ente"] in cfs, IPA_KEEP)
    _write_csv(RD / "ipa.csv", cols, rows)
    with gzip.open(P["beta"], "rt", encoding="utf-8") as f:
        brow = [{"cf": r["cf"], "categoria": r.get("categoria", "")} for r in csv.DictReader(f) if r["cf"] in cfs]
    _write_csv(RD / "beta.csv", ["cf", "categoria"], brow)
    c = ro(P["at_map"])
    maps = [{"entity_id": eid, "ts": ts, "data": json.loads(d)} for eid, ts, d in
            c.execute("SELECT entity_id, ts, data FROM maps ORDER BY entity_id") if eid in cfs]
    for m in maps:
        m["data"]["resources"] = [resource_minimal(r) for r in m["data"].get("resources") or []]
    dump(RD / "at-map.json", maps)
    cols, rows = _csv_rows(P["level0_entities"], lambda r: r["entity_id"] in cfs)
    _write_csv(RD / "level0-by-entity.csv", cols, rows)
    for name in ("level0_summary", "level1_summary", "perimeter_summary"):
        if P[name].exists():
            dump(RD / f"{name.replace('_', '-')}.json", load(P[name]))
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='3GB'")
    inlist = ",".join(f"'{x}'" for x in sorted(cfs))
    l0 = d.execute(f"SELECT cig, entity_id, outcome FROM read_parquet('{P['level0_parquet']}') "
                   f"WHERE entity_id IN ({inlist}) ORDER BY cig").fetchall()
    _write_csv(RD / "level0.csv", ["cig", "entity_id", "outcome"],
               [dict(zip(("cig", "entity_id", "outcome"), r)) for r in l0])
    cigs = sorted({r[0] for r in l0 if r[2] == "ok_has_link"})
    d.execute("CREATE TEMP TABLE want(cig VARCHAR)")
    d.executemany("INSERT INTO want VALUES (?)", [(x,) for x in cigs])
    links = d.execute(f"""SELECT p.cig, p.documenti_di_gara_link FROM read_csv('{P['link_cig']}', header=true,
        all_varchar=true) p JOIN want USING (cig) WHERE coalesce(p.documenti_di_gara_link, '') <> ''
        ORDER BY p.cig, p.documenti_di_gara_link""").fetchall()
    _write_csv(RD / "link-cig.csv", ["cig", "documenti_di_gara_link"],
               [{"cig": a, "documenti_di_gara_link": b} for a, b in links])
    from visibilita_pa.products.pvl.dedup import normalise, url_id
    uids = sorted({url_id(b.split(" | ")[0].strip()) for _, b in links if normalise(b.split(" | ")[0].strip())})
    d.execute("CREATE TEMP TABLE uids(url_id VARCHAR)")
    d.executemany("INSERT INTO uids VALUES (?)", [(u,) for u in uids])
    l1cols = ["url_id", "url", "host", "outcome", "characteristic", "confirmation", "tls_content_readable",
              "method_version", "status"]
    l1 = d.execute(f"""SELECT {', '.join(l1cols)} FROM read_csv('{P['level1']}', header=true, all_varchar=true)
        JOIN uids USING (url_id) ORDER BY url_id""").fetchall()
    _write_csv(RD / "level1.csv", l1cols, [dict(zip(l1cols, r)) for r in l1])
    hosts = {r[2] for r in l1}
    cc = ro(P["residential"])
    res = [dict(zip(("source", "item_id", "host", "verdict", "ts", "method_version"), r)) for r in cc.execute(
        "SELECT source, item_id, host, verdict, ts, method_version FROM results ORDER BY source, item_id")
        if r[2] in hosts]
    _write_csv(RD / "residential.csv", ["source", "item_id", "host", "verdict", "ts", "method_version"], res)
    dump(RD / "at-changes.json", _jsonl_rows(P["at_changes"], lambda r: r.get("entity_id") in cfs))
    adds = _jsonl_rows(P["at_additions"], lambda r: r.get("entity_id") in cfs)
    for a in adds:
        if isinstance(a.get("resource"), dict):
            a["resource"] = resource_minimal(a["resource"])
    dump(RD / "at-additions.json", adds)
    cols, rows = _csv_rows(P["legacy_govit"], lambda r: r["cf"] in cfs)
    _write_csv(RD / "legacy-govit.csv", cols, rows)
    cols, rows = _csv_rows(P["sfe"], lambda r: (r.get("Codice_fiscale_sfe") or "").strip() in cfs, SFE_KEEP,
                           encoding="utf-8-sig")
    _write_csv(RD / "sfe.csv", cols, rows)
    cols, rows = _csv_rows(P["tls_diagnosis"], lambda r: r["host"] in hosts)
    _write_csv(RD / "tls-diagnosis.csv", cols, rows)
    cols, rows = _csv_rows(P["pvl_link_defects"], lambda r: r["cf"] in cfs)
    _write_csv(RD / "link-defects.csv", cols, rows)
    extract_real_data_d1(d, P, cfs, set(uids))
    return {"entities": sorted(chosen), "closure": sorted(cfs - chosen), "cigs": len(l0), "links": len(links),
            "level1_urls": len(l1), "residential_rows": len(res), "maps": len(maps)}


EX_COLS = ["cig", "entity_cf", "outcome", "family", "status"]


def extract_real_data_d1(d, P: dict, cfs: set, uids: set) -> None:
    """Ingressi aggiunti il 2/12 (confidence-0.2, D2 e D4): lo stato per CIG delle esenzioni degli enti scelti e le
    righe della riclassificazione pvl-L1-0.4 dei loro URL."""
    inlist = ",".join(f"'{x}'" for x in sorted(cfs))
    ex = d.execute(f"SELECT {', '.join(EX_COLS)} FROM read_parquet('{P['exemptions']}') "
                   f"WHERE entity_cf IN ({inlist}) ORDER BY cig").fetchall() if Path(P["exemptions"]).exists() else []
    _write_csv(RD / "exemptions.csv", EX_COLS, [dict(zip(EX_COLS, r)) for r in ex])
    cols, rows = (_csv_rows(P["level1_reclass"], lambda r: r["url_id"] in uids) if Path(P["level1_reclass"]).exists()
                  else (["url_id", "violation_type"], []))
    _write_csv(RD / "level1-reclass.csv", cols, rows)


def materialize_real_data(work: Path) -> list[str]:
    """Ricostruisce dagli ingressi testuali i file binari che make_real_data legge (SQLite, Parquet, gzip) in `work`
    e restituisce gli argomenti di make_real_data.main."""
    import duckdb
    work.mkdir(parents=True, exist_ok=True)
    m = sqlite3.connect(work / "map.sqlite")
    m.execute("CREATE TABLE maps(entity_id TEXT PRIMARY KEY, ts TEXT, data TEXT)")
    m.executemany("INSERT INTO maps VALUES (?,?,?)", [(x["entity_id"], x["ts"], json.dumps(x["data"], ensure_ascii=False))
                                                      for x in load(RD / "at-map.json")])
    m.commit()
    m.close()
    r = sqlite3.connect(work / "residential.sqlite")
    r.execute("CREATE TABLE results(source TEXT, item_id TEXT, host TEXT, verdict TEXT, ts TEXT, method_version TEXT)")
    with open(RD / "residential.csv", encoding="utf-8") as f:
        r.executemany("INSERT INTO results VALUES (?,?,?,?,?,?)",
                      [(x["source"], x["item_id"], x["host"], x["verdict"], x["ts"], x["method_version"])
                       for x in csv.DictReader(f)])
    r.commit()
    r.close()
    d = duckdb.connect()
    d.execute(f"COPY (SELECT * FROM read_csv('{RD / 'level0.csv'}', header=true, all_varchar=true) ORDER BY cig) "
              f"TO '{work / 'level0.parquet'}' (FORMAT parquet)")
    (work / "exemptions").mkdir(exist_ok=True)
    d.execute(f"COPY (SELECT * FROM read_csv('{RD / 'exemptions.csv'}', header=true, all_varchar=true) ORDER BY cig) "
              f"TO '{work / 'exemptions' / 'cig_status.parquet'}' (FORMAT parquet)")
    d.close()
    with open(RD / "beta.csv", encoding="utf-8") as src, gzip.open(work / "beta.csv.gz", "wt", encoding="utf-8") as dst:
        dst.write(src.read())
    for name, rec in (("changes.jsonl", "at-changes.json"), ("additions.jsonl", "at-additions.json")):
        with open(work / name, "w", encoding="utf-8") as f:
            for x in load(RD / rec):
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
    (work / "discovery").mkdir(exist_ok=True)
    s = lambda n: RD / n  # noqa: E731
    args = ["--perimeter", s("perimeter.csv"), "--perimeter-summary", s("perimeter-summary.json"),
            "--ipa", s("ipa.csv"), "--beta", work / "beta.csv.gz", "--at-map", work / "map.sqlite",
            "--level0-entities", s("level0-by-entity.csv"), "--level0-summary", s("level0-summary.json"),
            "--level0-parquet", work / "level0.parquet", "--level1", s("level1.csv"),
            "--level1-summary", s("level1-summary.json"), "--link-cig", s("link-cig.csv"),
            "--residential", work / "residential.sqlite", "--at-changes", work / "changes.jsonl",
            "--office-map", s("office-map.csv"), "--at-additions", work / "additions.jsonl",
            "--legacy-govit", s("legacy-govit.csv"), "--sfe", s("sfe.csv"), "--tls-diagnosis", s("tls-diagnosis.csv"),
            "--pvl-link-defects", s("link-defects.csv"), "--at-discovery", work / "discovery",
            "--level1-reclass", s("level1-reclass.csv"), "--exemptions", work / "exemptions" / "cig_status.parquet",
            "--expand-extension", work / "none-expand.csv", "--alt-entries-db", work / "none-alt.sqlite",
            "--at-recheck", work / "none-recheck.sqlite",
            "--tls-chrome", work / "none-tls-chrome.jsonl",
            "--foia-manifests", work / "none-foia.json",
            "--out", work / "run.json"]
    return [str(a) for a in args]


def _counts(x: dict) -> tuple:
    """Conteggi di una voce di classifica (tutti i campi numerici, host escluso)."""
    return tuple(v for k, v in sorted(x.items()) if k != "host" and isinstance(v, (int, float)))


def canonical_ties(run: dict) -> dict:
    """Ordine canonico dei SOLI pareggi nelle classifiche degli articoli: dentro ogni gruppo di voci consecutive con
    gli stessi conteggi, per host; l'ordine fra i gruppi resta quello di make_real_data, così un cambio
    dell'ordinamento principale (es. crescente invece di decrescente) cambia l'uscita e l'invarianza lo vede
    (invariance-0.2; la 0.1 riordinava tutta la classifica).
    make_real_data lascia i pareggi nell'ordine delle righe di `cig_links` (DuckDB, SELECT DISTINCT senza ORDER BY,
    2 thread), che cambia da un'esecuzione all'altra: run.json non è riproducibile byte per byte e, con il taglio ai
    primi N, nemmeno nel contenuto (difetto per W2-0/W2-7, STATE 1/12)."""
    for art in run.get("articles") or []:
        data = art.get("data")
        if isinstance(data, list) and all(isinstance(x, dict) and "host" in x for x in data):
            art["data"] = [y for _, grp in groupby(data, key=_counts) for y in sorted(grp, key=lambda y: y["host"])]
    return run


def normalize_run(run: dict, work: Path, canonical: bool = True) -> dict:
    """run.json senza ciò che dipende dal momento o dalla cartella: `generated` e i percorsi assoluti; con
    `canonical` anche i pareggi delle classifiche in ordine canonico (canonical_ties)."""
    text = json.dumps(run, ensure_ascii=False, sort_keys=True)
    pairs = [(str(work), "<work>"), (str(RD), "<inputs>")]
    for p, tag in list(pairs):  # make_real_data scrive i percorsi relativi alla radice del repo
        if p.startswith(str(ROOT) + "/"):
            pairs.append((p[len(str(ROOT)) + 1:], tag))
    for p, tag in pairs + [(str(ROOT), "<root>")]:
        text = text.replace(p, tag)
    out = json.loads(text)
    out.pop("generated", None)
    return canonical_ties(out) if canonical else out


def compute_real_data(work: Path, canonical: bool = True) -> dict:
    import make_real_data as mr
    args = materialize_real_data(work)
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        rc = mr.main(args)
    assert rc == 0, rc
    return normalize_run(json.loads((work / "run.json").read_text(encoding="utf-8")), work, canonical)


# --- comandi ------------------------------------------------------------------------------------------

EXTRACT = {"pvl_level1": extract_pvl_level1, "at_map": extract_at_map, "countercheck": extract_countercheck,
           "discovery_pilot": extract_discovery_pilot}
COMPUTE = {"pvl_level1": compute_pvl_level1, "at_map": compute_at_map, "countercheck": compute_countercheck,
           "discovery_pilot": compute_discovery_pilot}


def compute(part: str):
    if part == "real_data":
        with tempfile.TemporaryDirectory(prefix="invariance-", dir=_work_root()) as t:
            return compute_real_data(Path(t))
    return COMPUTE[part](load(FIX / f"{part}.inputs.json"))


def _work_root() -> str:
    """Cartella di lavoro sotto lavoro/ (regola del server: niente /tmp); nella CI la crea."""
    d = ROOT / "lavoro" / ".invariance"
    d.mkdir(parents=True, exist_ok=True)
    return str(d)


def expected_path(part: str) -> Path:
    return (RD / "expected-run.json") if part == "real_data" else FIX / f"{part}.expected.json"


def diff(part: str) -> list[str]:
    """Differenze fra gli esiti di oggi e quelli congelati (elenco leggibile, vuoto se invariati)."""
    got, want = compute(part), load(expected_path(part))
    if part == "real_data":
        return _diff_obj(want, got, "run")
    out = []
    w = {x.get("url_id") or x.get("entity_id") or f"{x.get('source')}|{x.get('item_id')}": x for x in want}
    g = {x.get("url_id") or x.get("entity_id") or f"{x.get('source')}|{x.get('item_id')}": x for x in got}
    for k in sorted(set(w) | set(g)):
        if w.get(k) != g.get(k):
            out += _diff_obj(w.get(k), g.get(k), k)
    return out


def _diff_obj(a, b, path: str, limit: int = 200) -> list[str]:
    out: list[str] = []

    def rec(x, y, p):
        if len(out) >= limit:
            return
        if isinstance(x, dict) and isinstance(y, dict):
            for k in sorted(set(x) | set(y)):
                rec(x.get(k), y.get(k), f"{p}.{k}")
        elif isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
            for i, (u, v) in enumerate(zip(x, y)):
                rec(u, v, f"{p}[{i}]")
        elif x != y:
            out.append(f"{p}: atteso {json.dumps(x, ensure_ascii=False)[:160]} · oggi {json.dumps(y, ensure_ascii=False)[:160]}")
    rec(a, b, path)
    return out


def manifest() -> dict:
    p = FIX / "manifest.json"
    return load(p) if p.exists() else {"version": VERSION, "seed": SEED, "parts": {}, "history": []}


def code_versions() -> dict:
    from visibilita_pa.core import versions
    return {k: [v for vals in locs.values() for v in vals] for k, locs in versions.code_versions().items()}


CODE_PATHS = ("visibilita_pa", "tools")  # il codice che calcola gli esiti


def git_state() -> dict:
    """Commit di HEAD e file non committati (modificati o nuovi) del codice che calcola gli esiti: la voce della
    storia dice così con quale codice sono stati congelati gli attesi."""
    def git(*args):
        r = subprocess.run(["git", "-c", "safe.directory=*", "-C", str(ROOT), *args], capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else ""
    head = git("rev-parse", "--short=12", "HEAD").strip()
    dirty = sorted(ln[3:] for ln in git("status", "--porcelain", "--", *CODE_PATHS).splitlines() if ln.strip())
    return {"commit": head or "?", "dirty": dirty}


def dirty_guard(a) -> dict | None:
    """Stato git del codice; None (e messaggio) se l'albero è sporco e manca --allow-dirty."""
    g = git_state()
    if g["dirty"] and not getattr(a, "allow_dirty", False):
        print("file non committati nel codice che calcola gli esiti:\n  " + "\n  ".join(g["dirty"][:20])
              + "\ncongela da un checkout pulito (git clone/worktree di HEAD) oppure con --allow-dirty, che li "
                "registra nella storia del manifest", file=sys.stderr)
        return None
    return g


def cmd_extract(a) -> int:
    if dirty_guard(a) is None:
        return 2
    m = manifest()
    for part in a.only or PARTS:
        if part == "real_data":
            info = extract_real_data()
        else:
            items = EXTRACT[part]()
            dump(FIX / f"{part}.inputs.json", items)
            info = {"items": len(items)}
        src = {k: {"path": str(v.relative_to(ROOT)), "bytes": v.stat().st_size,
                   "mtime": datetime.fromtimestamp(v.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
               for k, v in SOURCES.items() if v.exists()}
        m["parts"][part] = {"extracted": now(), "info": info, "sources": src}
        print(f"{part}: {info}")
    m["version"], m["seed"] = VERSION, SEED
    dump(FIX / "manifest.json", m)
    return cmd_freeze(argparse.Namespace(only=a.only, reason=a.reason or f"{VERSION}: estrazione",
                                         allow_dirty=getattr(a, "allow_dirty", False)))


def cmd_freeze(a) -> int:
    if not a.reason:
        print("serve --reason: la versione di METODO.md che giustifica i nuovi esiti attesi", file=sys.stderr)
        return 2
    g = dirty_guard(a)
    if g is None:
        return 2
    m = manifest()
    changed = {}
    for part in a.only or PARTS:
        before = diff(part) if expected_path(part).exists() else ["(nuovo)"]
        dump(expected_path(part), compute(part))
        changed[part] = len(before)
        m["parts"].setdefault(part, {})["frozen"] = now()
    m.setdefault("history", []).append({"ts": now(), "reason": a.reason, "changed": changed,
                                        "code": g, "code_versions": code_versions()})
    m["version"] = VERSION
    dump(FIX / "manifest.json", m)
    print(json.dumps(changed, ensure_ascii=False))
    return 0


def cmd_check(a) -> int:
    bad = 0
    for part in a.only or PARTS:
        d = diff(part)
        bad += bool(d)
        print(f"{part}: {'invariato' if not d else f'{len(d)} differenze'}")
        for line in d[:40]:
            print("  " + line)
    return 1 if bad else 0


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("extract", "freeze", "check"):
        p = sub.add_parser(name)
        p.add_argument("--only", nargs="*", choices=PARTS)
        p.add_argument("--reason", default="")
        p.add_argument("--allow-dirty", action="store_true",
                       help="congela anche con file non committati nel codice (registrati nella storia)")
    a = ap.parse_args(argv)
    return {"extract": cmd_extract, "freeze": cmd_freeze, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
