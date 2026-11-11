"""indicepa-expand: build/refresh the registry DB of out-of-IPA entities (decision
perimetro-2026-11-11 p.1). Idempotent: every run is a timestamped snapshot; new or
changed facts are appended to `log`, existing ones only refresh `last_seen`.

Usage: python tools/indicepa_expand/build_db.py [--db PATH]
Reads: lavoro/beta/enti.csv.gz (base), newest lavoro/at-map/ipa-reconcile-*/perimeter.csv
Writes: lavoro/indicepa-expand/expand.sqlite

Schema:
    entities(cf PK, name, category, region, status, first_seen, last_seen)
    facts(cf, field, value, source, confidence, first_seen, last_seen,
          PRIMARY KEY (cf, field, value, source))
    log(ts, cf, field, value, source, action)   -- action: added | entity_added
    snapshots(ts, source, entities, facts_added, note)
Fields so far: name, website, at_url, pvl_host, l190_year, reconcile_class, address,
pec, email, mail_system, obligation_class (the last five filled by later pipelines).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]

SCHEMA = """
CREATE TABLE IF NOT EXISTS entities(
  cf TEXT PRIMARY KEY, name TEXT, category TEXT, region TEXT, status TEXT,
  first_seen TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS facts(
  cf TEXT, field TEXT, value TEXT, source TEXT, confidence TEXT,
  first_seen TEXT, last_seen TEXT, PRIMARY KEY (cf, field, value, source));
CREATE TABLE IF NOT EXISTS log(
  ts TEXT, cf TEXT, field TEXT, value TEXT, source TEXT, action TEXT);
CREATE TABLE IF NOT EXISTS snapshots(
  ts TEXT, source TEXT, entities INTEGER, facts_added INTEGER, note TEXT);
CREATE INDEX IF NOT EXISTS idx_facts_cf ON facts(cf);
CREATE INDEX IF NOT EXISTS idx_facts_field ON facts(field);
"""


def site_from_url(url: str) -> str:
    if not url:
        return ""
    u = url.strip()
    if "://" not in u:
        u = "http://" + u
    p = urlsplit(u)
    host = (p.hostname or "").lower()
    return f"{p.scheme}://{host}" if host else ""


def upsert_entity(cur, ts, cf, name, category, region, status):
    row = cur.execute("SELECT name FROM entities WHERE cf=?", (cf,)).fetchone()
    if row is None:
        cur.execute("INSERT INTO entities VALUES (?,?,?,?,?,?,?)",
                    (cf, name, category, region, status, ts, ts))
        cur.execute("INSERT INTO log VALUES (?,?,?,?,?,?)",
                    (ts, cf, "entity", name, "import", "entity_added"))
        return 1
    cur.execute("UPDATE entities SET last_seen=?, status=COALESCE(NULLIF(?,''),status) "
                "WHERE cf=?", (ts, status, cf))
    return 0


def add_fact(cur, ts, cf, field, value, source, confidence) -> int:
    if not value:
        return 0
    row = cur.execute("SELECT 1 FROM facts WHERE cf=? AND field=? AND value=? AND source=?",
                      (cf, field, value, source)).fetchone()
    if row:
        cur.execute("UPDATE facts SET last_seen=? WHERE cf=? AND field=? AND value=? AND source=?",
                    (ts, cf, field, value, source))
        return 0
    cur.execute("INSERT INTO facts VALUES (?,?,?,?,?,?,?)",
                (cf, field, value, source, confidence, ts, ts))
    cur.execute("INSERT INTO log VALUES (?,?,?,?,?,?)", (ts, cf, field, value, source, "added"))
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "lavoro" / "indicepa-expand" / "expand.sqlite"))
    a = ap.parse_args(argv)
    db = Path(a.db)
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db)
    cur = con.cursor()
    cur.executescript(SCHEMA)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # reconcile classes (covers ALL input CFs; we keep only out-of-IPA here)
    rec = {}
    recs = sorted((ROOT / "lavoro" / "at-map").glob("ipa-reconcile-*/perimeter.csv"))
    if recs:
        with recs[-1].open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                rec[r["cf"]] = r["cls"]

    n_ent = n_facts = 0
    src = ROOT / "lavoro" / "beta" / "enti.csv.gz"
    with gzip.open(src, "rt", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("tipologia", "") != "non in IndicePA":
                continue
            cf = r["cf"]
            cls = rec.get(cf, "not_in_ipa_known")
            n_ent += upsert_entity(cur, ts, cf, r.get("denominazione", ""),
                                   r.get("categoria", ""), r.get("regione", ""), cls)
            n_facts += add_fact(cur, ts, cf, "name", r.get("denominazione", ""),
                                "anac_l190", "measured")
            n_facts += add_fact(cur, ts, cf, "website", site_from_url(r.get("url_l190", "")),
                                "anac_l190_host", "candidate")
            n_facts += add_fact(cur, ts, cf, "at_url", r.get("at_url", ""),
                                "beta_probe", "candidate")
            n_facts += add_fact(cur, ts, cf, "l190_year", r.get("anno_l190", ""),
                                "anac_l190", "measured")
            n_facts += add_fact(cur, ts, cf, "reconcile_class", cls,
                                "ipa_reconcile", "measured")
            for h in (r.get("pvl_sistemi") or "").split(";"):
                n_facts += add_fact(cur, ts, cf, "pvl_host", h.strip(), "beta_probe", "measured")

    cur.execute("INSERT INTO snapshots VALUES (?,?,?,?,?)",
                (ts, "beta+ipa_reconcile", n_ent, n_facts, "import from existing data"))
    con.commit()
    tot = cur.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    print(f"snapshot {ts}: entities new {n_ent} (total {tot}), facts added {n_facts}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
