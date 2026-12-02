"""Controllo leggero: i consumatori dei dati per ente usano l'ultima versione pubblicata? (issue #4 § 6, punto 3)

Legge consumers.json: per ogni consumatore apre il file in cui dichiara la versione usata e la confronta con l'ultima
versione pubblicata dal produttore (le cartelle dei run o dei rilasci in questo repository). Stampa una riga per
consumatore ed esce con 1 se qualcuno è indietro (adatto a cron o CI). Un file di dichiarazione assente vale come
«nessuna dichiarazione» se la voce è optional, altrimenti come errore.

    python3 tools/indicepa_enriched/check_consumers.py [--json]
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def run_key(name: str):
    """Ordine dei run: data (AAAA-MM) e poi numero di revisione (r1, r2…); il run senza revisione viene prima."""
    m = re.search(r"(\d{4}-\d{2})(?:r(\d+))?$", name)
    return (m.group(1), int(m.group(2) or 0)) if m else ("", 0)


def latest(glob: str) -> str:
    names = [p.name for p in ROOT.glob(glob) if p.is_dir() and (p / "manifest.json").exists()]
    return max(names, key=run_key) if names else ""


def main() -> int:
    cfg = json.loads((HERE / "consumers.json").read_text(encoding="utf-8"))
    rows, behind = [], 0
    for c in cfg["consumers"]:
        ds = cfg["datasets"][c["dataset"]]
        last = latest(ds["runs_glob"])
        root = Path(os.environ.get(c["root_env"], c["root_default"]))
        f = root / c["file"]
        used, state = "", ""
        if not f.exists():
            state = "no_declaration" if c.get("optional") else "error_missing_file"
        else:
            m = re.search(c["pattern"], f.read_text(encoding="utf-8"), re.M)
            used = m.group(1) if m else ""
            if not used:
                state = "error_no_match"
            elif run_key(used) < run_key(last):
                state = "behind"
            else:
                state = "up_to_date"
        if state in ("behind", "error_missing_file", "error_no_match"):
            behind += 1
        rows.append({"consumer": c["consumer"], "dataset": c["dataset"], "file": c["file"], "used": used,
                     "latest": last, "state": state})
    if "--json" in sys.argv:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print(f"{r['state']:<20} {r['consumer']:<20} {r['dataset']:<20} usata {r['used'] or '-':<40} "
                  f"ultima {r['latest'] or '-'}  ({r['file']})")
    return 1 if behind else 0


if __name__ == "__main__":
    sys.exit(main())
