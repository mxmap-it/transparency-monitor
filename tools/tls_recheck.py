"""Ridiagnosi TLS per host dei dati esistenti (decisions/tls-incomplete-chain-2026-12-01.md).

Per ogni host con esito `tls_invalid` nel PVL livello 1 (`lavoro/pvl-level1/2026-11-pvl/level1.csv`) e nelle mappe AT
(run `cross-pvl-2026-11`, letto in sola lettura, e i run di misura aggiunti): un handshake openssl e, se manca
l'intermedio, il recupero AIA e una seconda verifica (core/tls_aia.py). Una riga per host, non per URL.

    .venv/bin/python tools/tls_recheck.py [--out lavoro/tls-diagnosis-2026-12-01.csv] [--workers 8]

Uscita: CSV host, origine, URL interessati, verify_code, subtype, issuer e scadenza del foglio, URL e sha256
dell'intermedio AIA, codice dopo AIA, ora della misura; più un .json con i conteggi per sottotipo.
Ritmo: ≥5 s tra due richieste allo stesso host (tls_aia.PACE); host diversi in parallelo.
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core import tls_aia  # noqa: E402

L = ROOT / "lavoro"
LEVEL1 = L / "pvl-level1" / "2026-11-pvl" / "level1.csv"
AT_RUNS = ["cross-pvl-2026-11", "difesa-2026-12", "difesa-forces-2026-12", "legacy-govit-2026-12",
           "legacy-govit-mim-2026-12"]
OUT = L / "tls-diagnosis-2026-12-01.csv"
COLUMNS = ["host", "sources", "urls", "readable_urls", "verify_code", "subtype", "leaf_issuer", "leaf_not_after",
           "aia_url", "aia_sha256", "verify_code_with_aia", "measured"]


def collect(at_runs=None, level1=True) -> dict[str, dict]:
    hosts: dict[str, dict] = defaultdict(lambda: {"sources": set(), "urls": 0, "readable_urls": 0})
    if level1 and LEVEL1.exists():
        with open(LEVEL1, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["outcome"] == "tls_invalid" and r["host"]:
                    h = hosts[r["host"].lower()]
                    h["sources"].add("pvl-level1")
                    h["urls"] += 1
                    h["readable_urls"] += r.get("tls_content_readable") in ("True", "true", "1")
    for run in at_runs or AT_RUNS:
        db = L / "at-map" / f"{run}.sqlite"
        if not db.exists():
            continue
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        for (data,) in con.execute("SELECT data FROM maps"):
            for r in json.loads(data).get("resources", []):
                if r.get("accessibility") == "tls_invalid" and r.get("host"):
                    h = hosts[r["host"].lower()]
                    h["sources"].add(f"at-map:{run}")
                    h["urls"] += 1
        con.close()
    return hosts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--at-runs", default="", help="mappe AT da leggere (virgole); default quelle di AT_RUNS")
    ap.add_argument("--no-level1", action="store_true", help="senza gli URL del PVL livello 1")
    a = ap.parse_args(argv)
    hosts = collect(a.at_runs.split(",") if a.at_runs else None, level1=not a.no_level1)
    print(f"{len(hosts)} host da diagnosticare", flush=True)
    done = 0

    def work(h):
        nonlocal done
        d = tls_aia.diagnose(h)
        done += 1
        if done % 50 == 0:
            print(f"  {done}/{len(hosts)}", flush=True)
        return d
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        diags = list(ex.map(work, sorted(hosts)))
    rows = []
    for d in diags:
        h = hosts[d["host"]]
        rows.append({**{k: d.get(k, "") for k in COLUMNS}, "sources": ";".join(sorted(h["sources"])),
                     "urls": h["urls"], "readable_urls": h["readable_urls"]})
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    summ = {"hosts": len(rows), "by_subtype": dict(Counter(r["subtype"] for r in rows)),
            "pvl_urls_by_subtype": dict(Counter({r["subtype"]: 0 for r in rows}) + Counter(
                {s: sum(r["urls"] for r in rows if r["subtype"] == s and "pvl-level1" in r["sources"])
                 for s in {r["subtype"] for r in rows}})),
            "aia_intermediates": len({r["aia_sha256"] for r in rows if r["aia_sha256"]})}
    a.out.with_suffix(".json").write_text(json.dumps(summ, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summ, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
