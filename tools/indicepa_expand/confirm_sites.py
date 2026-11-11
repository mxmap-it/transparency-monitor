"""indicepa-expand: quick confirmation crawl of candidate websites (decision
perimetro-2026-11-11 p.5). For each entity whose `website` fact is still `candidate`
and has no `site_check` yet, fetch the homepage and look for the fiscal code or the
name's distinctive tokens. A match upgrades the website fact to `measured`
(source confirm_crawl); every check is recorded as a `site_check` fact + log row.

Resumable; >=5 s between requests (same-host rule covers all hosts here).
Usage: python tools/indicepa_expand/confirm_sites.py [--limit N] [--db PATH]
"""
from __future__ import annotations

import argparse
import re
import sqlite3
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UA = "Mozilla/5.0 (compatible; visibilita-pa/1.0; +https://github.com/mxmap-it)"
STOP = {"di", "del", "della", "delle", "dei", "degli", "e", "per", "la", "il", "lo",
        "srl", "spa", "s.r.l.", "s.p.a.", "societa", "azienda", "ente", "comune",
        "provincia", "regione", "istituto", "consorzio"}


def tokens(name: str) -> list[str]:
    ws = re.findall(r"[a-zà-ú]{4,}", name.lower())
    return [w for w in ws if w not in STOP][:4]


def fetch(url: str) -> tuple[str, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read(300_000).decode("utf-8", "replace").lower(), ""
    except Exception as e:  # noqa: BLE001 - every failure is a recorded outcome
        return "", f"{type(e).__name__}: {e}"[:160]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=50)
    ap.add_argument("--db", default=str(ROOT / "lavoro" / "indicepa-expand" / "expand.sqlite"))
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db)
    cur = con.cursor()
    todo = cur.execute(
        "SELECT f.cf, f.value, e.name FROM facts f JOIN entities e ON e.cf=f.cf "
        "WHERE f.field='website' AND f.confidence='candidate' "
        "AND NOT EXISTS (SELECT 1 FROM facts c WHERE c.cf=f.cf AND c.field='site_check') "
        "ORDER BY f.cf LIMIT ?", (a.limit,)).fetchall()
    n_ok = n_no = n_err = 0
    for cf, site, name in todo:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        html, err = fetch(site)
        if err:
            verdict, n_err = f"error {err}", n_err + 1
        else:
            hit_cf = cf in html and cf != "00000000000"
            toks = tokens(name)
            hit_name = toks and all(t in html for t in toks[:2])
            if hit_cf or hit_name:
                verdict = "match_cf" if hit_cf else "match_name"
                n_ok += 1
                cur.execute("UPDATE facts SET confidence='measured', last_seen=? "
                            "WHERE cf=? AND field='website' AND value=?", (ts, cf, site))
                cur.execute("INSERT INTO log VALUES (?,?,?,?,?,?)",
                            (ts, cf, "website", site, "confirm_crawl", "upgraded_measured"))
            else:
                verdict, n_no = "no_match", n_no + 1
        cur.execute("INSERT OR REPLACE INTO facts VALUES (?,?,?,?,?,?,?)",
                    (cf, "site_check", f"{verdict} @{site}", "confirm_crawl", "measured", ts, ts))
        cur.execute("INSERT INTO log VALUES (?,?,?,?,?,?)",
                    (ts, cf, "site_check", verdict, "confirm_crawl", "added"))
        con.commit()
        time.sleep(5)
    print(f"checked {len(todo)}: match {n_ok}, no_match {n_no}, error {n_err}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
