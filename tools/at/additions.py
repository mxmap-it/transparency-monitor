"""Misure AT aggiunte da run separati della mappa (METODO at-map-0.2, «Perimetro del verdetto e rimisura»).

Serve quando una sezione va misurata mentre il DB principale (`cross-pvl-2026-11.sqlite`) è scritto da un altro
lavoro (rimisura con lock `lavoro/at-map/remeasure.lock`): la misura si fa con `map.py build` in un run a parte e
qui diventa un record per sezione in `lavoro/at-map/additions-2026-12.jsonl`, con la stessa forma dei record di
`changes-2026-12.jsonl` (before/after, detected, label, cause) più la risorsa misurata (`resource`).
tools/make_real_data.py aggiunge la risorsa alla mappa dell'ente e il record ai cambiamenti.

Gli entity_id dei run di misura possono avere un suffisso («80234710582-esercito»): la sezione si attacca al CF
prima del trattino, salvo `--attach ID=CF` (es. le Forze armate, enti autonomi dal 1/12 sera:
`--attach 80234710582-marina=97447760584`). Entrano solo sezioni AT vive (`ok_reachable`) che contano secondo products/at/rules.py; le
altre si contano nel resoconto (`not_live`), non diventano risorse.

    .venv/bin/python tools/at/additions.py --run difesa-2026-12 --run difesa-forces-2026-12 \\
        --label difesa-2026-12-01 [--out lavoro/at-map/additions-2026-12.jsonl]

Deterministico: con gli stessi DB di misura il file non cambia (righe ordinate, chiavi ordinate). Per lo stesso
(ente, URL, label) la riga si sostituisce, le altre righe del file restano.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from visibilita_pa.products.at import rules  # noqa: E402
import make_real_data as mr  # noqa: E402

AT_DIR = ROOT / "lavoro" / "at-map"
CAUSE = "sezione misurata in un run separato (non presente nella mappa di novembre)"


def records(run_db: Path, label: str, attach: dict | None = None, structure: str = "") -> tuple[list[dict], list[dict]]:
    """(record da aggiungere, sezioni non vive) dal DB di un run di `map.py build`."""
    attach = attach or {}
    con = sqlite3.connect(f"file:{run_db}?mode=ro", uri=True)
    out, not_live = [], []
    for eid, ts, data in con.execute("SELECT entity_id, ts, data FROM maps ORDER BY entity_id"):
        cf = attach.get(eid) or eid.split("-")[0]
        for r in json.loads(data).get("resources", []):
            if r.get("kind") != "at_section" or rules.rule_of(r) is not None:
                continue
            if r.get("accessibility") != "ok_reachable":
                not_live.append({"entity_id": cf, "measure_id": eid, "url": r.get("url", ""),
                                 "accessibility": r.get("accessibility", "")})
                continue
            if structure:  # es. «unstructured»: pagine AT senza la struttura obbligatoria (at-confirm, 8/12)
                r = {**r, "structure": structure}
            st, outcome, _ = mr.section_state(r)
            when = (r.get("last_seen") or (r.get("evidence") or {}).get("ts") or ts or "")
            out.append({"entity_id": cf, "measure_id": eid, "url": r["url"], "host": r.get("host", ""),
                        "resource_id": r.get("resource_id", ""), "label": label, "cause": CAUSE,
                        "detected": when, "run": run_db.stem,
                        "before": {"status": mr.AT_NOT_MEASURED},
                        "after": {"status": st, "outcome": outcome, "measured_on": when,
                                  "robots_sha256": r.get("robots_section_sha256", "")},
                        "resource": {**r, "discovered_via": r.get("discovered_via") or "home_link",
                                     "added_by": label}})
    con.close()
    return out, not_live


def write(out_path: Path, recs: list[dict], label: str) -> int:
    keep = []
    if out_path.exists():
        for ln in out_path.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(ln)
            except ValueError:
                continue
            if rec.get("label") != label:
                keep.append(rec)
    allr = sorted(keep + recs, key=lambda r: (r.get("label", ""), r["entity_id"], r["url"]))
    out_path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in allr),
                        encoding="utf-8")
    return len(allr)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", action="append", required=True, help="run di map.py build (lavoro/at-map/<run>.sqlite)")
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", type=Path, default=AT_DIR / "additions-2026-12.jsonl")
    ap.add_argument("--attach", action="append", default=[], help="ID_di_misura=CF a cui attaccare le sezioni")
    ap.add_argument("--structure", default="", choices=["", "unstructured"],
                    help="marca le sezioni del run (unstructured: pagina AT senza struttura, stato at_unstructured)")
    a = ap.parse_args(argv)
    attach = dict(x.split("=", 1) for x in a.attach)
    recs, not_live = [], []
    for run in a.run:
        db = Path(run) if run.endswith(".sqlite") else AT_DIR / f"{run}.sqlite"
        r, n = records(db, a.label, attach, a.structure)
        recs += r
        not_live += n
    n = write(a.out, recs, a.label)
    print(f"{a.out}: {len(recs)} sezioni aggiunte con label {a.label} ({n} righe nel file)")
    for r in recs:
        print(f"  + {r['entity_id']:12} {r['after']['status']:22} {r['url']}")
    for r in not_live:
        print(f"  - {r['entity_id']:12} non viva ({r['accessibility']}): {r['url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
