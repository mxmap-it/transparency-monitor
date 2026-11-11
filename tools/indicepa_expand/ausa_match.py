"""indicepa-expand: join the AUSA registry (anagrafe unica stazioni appaltanti, ANAC
open data) against expand.sqlite. Explains the entities' presence in ANAC (they are
contracting authorities), recovers addresses, and gives a third, independent control
signal (flag_inHouse / flag_partecipata).

Facts written (source ausa, confidence measured):
    ausa_code, address, ausa_natura, ausa_stato, control_evidence=ausa_inhouse
Usage: python tools/indicepa_expand/ausa_match.py [--csv PATH]
"""
from __future__ import annotations

import argparse
import csv
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "indicepa_expand"))
from build_db import add_fact  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(ROOT / "lavoro" / "ausa" / "stazioni-appaltanti_csv.csv"))
    ap.add_argument("--db", default=str(ROOT / "lavoro" / "indicepa-expand" / "expand.sqlite"))
    a = ap.parse_args(argv)

    ausa: dict[str, dict] = {}
    with open(a.csv, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            cf = (r.get("codice_fiscale") or "").strip()
            if not cf:
                continue
            cur_row = ausa.get(cf)
            # keep the ATTIVO row if several registrations exist for the same CF
            if cur_row and cur_row["stato"] == "ATTIVO" and r.get("stato") != "ATTIVO":
                continue
            addr = ", ".join(x for x in [
                (r.get("indirizzo_odonimo") or "").strip(),
                (r.get("cap") or "").strip(),
                (r.get("citta_nome") or "").strip()] if x)
            if r.get("provincia_nome"):
                addr += f" ({r['provincia_nome'].strip()})"
            ausa[cf] = {"code": r.get("codice_ausa", ""), "addr": addr,
                        "natura": r.get("natura_giuridica_descrizione", ""),
                        "stato": r.get("stato", ""),
                        "inhouse": (r.get("flag_inHouse") or "").lower() == "true",
                        "partecipata": (r.get("flag_partecipata") or "").lower() == "true"}

    con = sqlite3.connect(a.db)
    cur = con.cursor()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    n = hits = inh = 0
    for (cf,) in cur.execute("SELECT cf FROM entities").fetchall():
        d = ausa.get(cf)
        if not d:
            continue
        hits += 1
        n += add_fact(cur, ts, cf, "ausa_code", d["code"], "ausa", "measured")
        n += add_fact(cur, ts, cf, "address", d["addr"], "ausa", "measured")
        n += add_fact(cur, ts, cf, "ausa_natura", d["natura"], "ausa", "measured")
        n += add_fact(cur, ts, cf, "ausa_stato", d["stato"], "ausa", "measured")
        if d["inhouse"]:
            inh += 1
            n += add_fact(cur, ts, cf, "control_evidence", "ausa_inhouse", "ausa", "measured")
        if d["partecipata"]:
            n += add_fact(cur, ts, cf, "control_evidence", "ausa_partecipata", "ausa", "measured")
    cur.execute("INSERT INTO snapshots VALUES (?,?,?,?,?)",
                (ts, "ausa", 0, n, f"matched {hits} of {len(ausa)} AUSA rows; inhouse {inh}"))
    con.commit()
    print(f"ausa: registry {len(ausa)} CFs, matched {hits}, facts added {n}, inhouse {inh}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
