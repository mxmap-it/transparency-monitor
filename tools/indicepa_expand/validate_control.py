"""indicepa-expand: independent validation of controllo_pubblico via the entity's own
website (decision perimetro-2026-11-11 p.2, update 11/11 evening: MEF self-declaration
alone is not enough). For each entity with obligation_class=controllo_pubblico and a
website fact, fetch the homepage and look for self-declared transparency signals:

    societa_trasparente   a "Società trasparente" / "Amministrazione trasparente" link
    dlgs33                mention of d.lgs. 33/2013
    l190                  mention of L. 190/2012 / anticorruzione section
    socio_pubblico        "socio unico ... [comune|provincia|regione]" / "in house" /
                          "a totale capitale pubblico" / "controllo pubblico"

Any signal -> fact control_evidence (source site_crawl, measured). societa_trasparente
or socio_pubblico counts as independent confirmation: obligation_class is upgraded to
confirmed (two independent sources: MEF census + the entity's own site). Resumable,
>=5 s per request. Usage: ... validate_control.py [--limit N]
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
PATTERNS = [
    ("societa_trasparente", re.compile(
        r"societ.{1,3}\s*trasparente|amministrazione\s*trasparente", re.I)),
    ("dlgs33", re.compile(r"d\.?\s*lgs\.?\s*(?:n\.?\s*)?33[/\s]*2013|decreto\s+legislativo\s+33", re.I)),
    ("l190", re.compile(r"l(?:egge)?\.?\s*(?:n\.?\s*)?190[/\s]*2012|anticorruzione", re.I)),
    ("socio_pubblico", re.compile(
        r"socio\s+unico|in\s*house|totale\s+capitale\s+pubblico|controllo\s+pubblico|"
        r"capitale\s+interamente\s+pubblico|societ.{1,3}\s+partecipat", re.I)),
]
CONFIRMING = {"societa_trasparente", "socio_pubblico"}


def fetch(url: str) -> tuple[str, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read(400_000).decode("utf-8", "replace"), ""
    except Exception as e:  # noqa: BLE001 - every failure is a recorded outcome
        return "", f"{type(e).__name__}"[:60]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=100000)
    ap.add_argument("--db", default=str(ROOT / "lavoro" / "indicepa-expand" / "expand.sqlite"))
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db)
    cur = con.cursor()
    todo = cur.execute("""
        SELECT e.cf,
            (SELECT value FROM facts WHERE cf=e.cf AND field='website'
             ORDER BY confidence='confirmed' DESC, confidence='measured' DESC LIMIT 1)
        FROM entities e
        JOIN facts o ON o.cf=e.cf AND o.field='obligation_class' AND o.value='controllo_pubblico'
        WHERE NOT EXISTS (SELECT 1 FROM facts c WHERE c.cf=e.cf AND c.field='control_check')
        ORDER BY e.cf LIMIT ?""", (a.limit,)).fetchall()
    n_conf = n_sig = n_none = n_err = 0
    for cf, site in todo:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if not site:
            verdict = "no_website"
        else:
            html, err = fetch(site)
            if err:
                verdict, n_err = f"error {err}", n_err + 1
            else:
                found = [name for name, rx in PATTERNS if rx.search(html)]
                for name in found:
                    cur.execute("INSERT OR REPLACE INTO facts VALUES (?,?,?,?,?,?,?)",
                                (cf, "control_evidence", name, "site_crawl", "measured", ts, ts))
                if CONFIRMING & set(found):
                    verdict = "confirmed " + "+".join(found)
                    n_conf += 1
                    cur.execute("UPDATE facts SET confidence='confirmed', last_seen=? "
                                "WHERE cf=? AND field='obligation_class'", (ts, cf))
                    cur.execute("INSERT INTO log VALUES (?,?,?,?,?,?)",
                                (ts, cf, "obligation_class", "controllo_pubblico",
                                 "mef+site_crawl", "upgraded_confirmed"))
                elif found:
                    verdict, n_sig = "signals " + "+".join(found), n_sig + 1
                else:
                    verdict, n_none = "no_signals", n_none + 1
        cur.execute("INSERT OR REPLACE INTO facts VALUES (?,?,?,?,?,?,?)",
                    (cf, "control_check", f"{verdict} @{site or '-'}",
                     "site_crawl", "measured", ts, ts))
        con.commit()
        time.sleep(5)
    print(f"checked {len(todo)}: confirmed {n_conf}, signals {n_sig}, "
          f"no_signals {n_none}, error {n_err}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
