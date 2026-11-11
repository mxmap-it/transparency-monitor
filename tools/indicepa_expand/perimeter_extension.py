"""indicepa-expand: export the perimeter extension (decision perimetro-2026-11-11 p.2):
out-of-IPA entities whose obligation_class is controllo_pubblico (same transparency
duties as PAs, quotate excluded by art. 2-bis c.2 lett. b) join the full AT run.

Usage: python tools/indicepa_expand/perimeter_extension.py
Output: lavoro/indicepa-expand/perimeter-extension.csv
"""
from __future__ import annotations

import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    db = ROOT / "lavoro" / "indicepa-expand" / "expand.sqlite"
    con = sqlite3.connect(db)
    cur = con.cursor()
    rows = cur.execute("""
        SELECT e.cf, e.name, e.category, e.region,
            (SELECT value FROM facts WHERE cf=e.cf AND field='mef_stato') stato,
            (SELECT value FROM facts WHERE cf=e.cf AND field='mef_quota_pubblica') quota,
            (SELECT value FROM facts WHERE cf=e.cf AND field='mef_tipo_controllo') ctrl,
            (SELECT value FROM facts WHERE cf=e.cf AND field='website'
             ORDER BY confidence='confirmed' DESC, confidence='measured' DESC LIMIT 1) site,
            (SELECT confidence FROM facts WHERE cf=e.cf AND field='website'
             ORDER BY confidence='confirmed' DESC, confidence='measured' DESC LIMIT 1) site_cf
        FROM entities e
        JOIN facts o ON o.cf=e.cf AND o.field='obligation_class'
            AND o.value='controllo_pubblico'
        ORDER BY e.cf""").fetchall()
    out = ROOT / "lavoro" / "indicepa-expand" / "perimeter-extension.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cf", "name", "category", "region", "mef_stato", "quota_pubblica",
                    "tipo_controllo", "website", "website_confidence"])
        w.writerows(rows)
    liq = sum(1 for r in rows if "liquidazione" in (r[4] or "").lower())
    cess = sum(1 for r in rows if "essat" in (r[4] or ""))
    attive = sum(1 for r in rows if (r[4] or "").startswith("Attiva"))
    print(f"perimeter extension: {len(rows)} controllo_pubblico "
          f"(attive {attive}, in liquidazione {liq}, cessate {cess}) -> {out}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
