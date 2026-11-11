"""indicepa-expand: derive obligation_class from the MEF census of public holdings
(decision perimetro-2026-11-11 p.2; legal basis in diagnosi/indicepa-expand/
OBLIGATION-CLASS-2026-11.md). Aggregates lavoro/mef/dati_partecipazioni_anno_*.csv
by the participated company's fiscal code and writes facts into expand.sqlite:

    obligation_class   controllo_pubblico | quotata | partecipata_minoritaria
    mef_quota_pubblica total direct public share (%% , sum across declaring PAs)
    mef_tipo_controllo distinct declared control types
    mef_stato          legal status (Attiva, In liquidazione..., Cessata...)

Classes follow art. 2-bis d.lgs. 33/2013 (c.2 lett. b: societa' in controllo pubblico,
quotate escluse; c.3: partecipate non di controllo, obblighi limitati) as applied by
delibera ANAC 1134/2017. Confidence: measured (official census, self-declared by PAs,
single source). Usage: python tools/indicepa_expand/mef_obligations.py [--csv PATH]
"""
from __future__ import annotations

import argparse
import csv
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "indicepa_expand"))
from build_db import add_fact  # noqa: E402

NO_CONTROL = {"", "nessuno", "nessun controllo"}


def norm_cf(s: str) -> str:
    return re.sub(r"[^0-9A-Z]", "", (s or "").upper())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="")
    ap.add_argument("--db", default=str(ROOT / "lavoro" / "indicepa-expand" / "expand.sqlite"))
    a = ap.parse_args(argv)
    src = Path(a.csv) if a.csv else sorted((ROOT / "lavoro" / "mef").glob(
        "dati_partecipazioni_anno_*.csv"))[-1]
    year = re.search(r"(\d{4})", src.name).group(1)

    agg: dict[str, dict] = {}
    with src.open(encoding="latin-1", newline="") as f:
        r = csv.reader(f, delimiter=";")
        hdr = next(r)
        ix = {h: i for i, h in enumerate(hdr)}
        for row in r:
            cf = norm_cf(row[ix["Partecipata Codice Fiscale"]])
            if not cf:
                continue
            d = agg.setdefault(cf, {"quota": 0.0, "ctrl": set(), "stato": set(),
                                    "quotata": False, "n_pa": 0})
            d["n_pa"] += 1
            try:
                d["quota"] += float((row[ix["Quota partecipazione diretta (%)"]] or "0"
                                     ).replace(",", "."))
            except ValueError:
                pass
            ctrl = (row[ix["Tipo controllo"]] or "").strip()
            if ctrl.lower() not in NO_CONTROL:
                d["ctrl"].add(ctrl)
            st = (row[ix["Partecipata Stato Giuridico"]] or "").strip()
            if st:
                d["stato"].add(st)
            if (row[ix["Emittente Azioni Quotate"]] or "").strip().upper() == "SI":
                d["quotata"] = True

    con = sqlite3.connect(a.db)
    cur = con.cursor()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    source = f"mef_census_{year}"
    n = hits = 0
    for (cf,) in cur.execute("SELECT cf FROM entities").fetchall():
        d = agg.get(norm_cf(cf))
        if not d:
            continue
        hits += 1
        if d["quotata"]:
            cls = "quotata"
        elif d["ctrl"] or d["quota"] > 50.0:
            cls = "controllo_pubblico"
        else:
            cls = "partecipata_minoritaria"
        n += add_fact(cur, ts, cf, "obligation_class", cls, source, "measured")
        n += add_fact(cur, ts, cf, "mef_quota_pubblica", f"{min(d['quota'], 100):.1f}",
                      source, "measured")
        n += add_fact(cur, ts, cf, "mef_tipo_controllo", "; ".join(sorted(d["ctrl"])),
                      source, "measured")
        n += add_fact(cur, ts, cf, "mef_stato", "; ".join(sorted(d["stato"])),
                      source, "measured")
    cur.execute("INSERT INTO snapshots VALUES (?,?,?,?,?)",
                (ts, source, 0, n, f"matched {hits} entities of {len(agg)} partecipate"))
    con.commit()
    print(f"{source}: partecipate in census {len(agg)}, matched {hits}, facts added {n}")
    for cls, c in cur.execute("SELECT value, COUNT(*) FROM facts WHERE field='obligation_class' "
                              "GROUP BY value"):
        print(f"  {cls}: {c}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
