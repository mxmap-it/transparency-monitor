"""Indice delle prove dell'archivio (W1-12, evidence-index-0.2): sha256 del corpo → blob della traccia, URL, run.

Offline, nessuna richiesta di rete. L'indice sta in `lavoro/evidence/body-index.sqlite` (fuori da git) e non si
pubblica: contiene URL e metadati delle tracce, il contenuto resta nell'archivio. Da eseguire come mxmap.it, perché
legge in sola lettura anche DB in WAL ancora in scrittura (discovery.sqlite, beta):

    sudo -u mxmap.it -H bash -lc 'cd /home/mxmap.it/visibilita-pa && nice -n 10 ionice -c3 \\
        .venv/bin/python tools/evidence/build_index.py'          # aggiornamento incrementale (cartelle cambiate)
    .venv/bin/python tools/evidence/build_index.py --full        # rilegge tutte le cartelle (solo i nomi nuovi)
    .venv/bin/python tools/evidence/build_index.py --reparse     # rilegge anche i blob già indicizzati
    .venv/bin/python tools/evidence/build_index.py --stats [--run-json build/real/run.json] [--out FILE]
    .venv/bin/python tools/evidence/build_index.py --find 88fdea8f   # sha256 del corpo (o prefisso ≥ 8 cifre)
    .venv/bin/python tools/evidence/build_index.py --find 88fdea8f --at 2026-11-18T15:01:32Z  # la più vicina
    .venv/bin/python tools/evidence/build_index.py --find 88fdea8f --at 2026-11-18   # data sola: il giorno UTC
    .venv/bin/python tools/evidence/build_index.py --blob ec024cd6   # sha256 della traccia
    .venv/bin/python tools/evidence/build_index.py --url https://…   # tracce di un URL

L'aggiornamento è ripartibile: un'interruzione perde al più l'ultimo blocco non salvato, che si rilegge al giro dopo.
Un solo aggiornamento alla volta (lock su `lavoro/evidence/build.lock`).
"""
from __future__ import annotations

import argparse
import fcntl
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core import evidence  # noqa: E402
from visibilita_pa.core.common import ARCHIVE_DIR  # noqa: E402


def _print(o) -> None:
    print(json.dumps(o, ensure_ascii=False, indent=1, default=str))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=evidence.INDEX_DB)
    ap.add_argument("--archive", type=Path, default=ARCHIVE_DIR)
    ap.add_argument("--full", action="store_true", help="rilegge tutte le cartelle foglia")
    ap.add_argument("--reparse", action="store_true", help="rilegge anche i blob già indicizzati")
    ap.add_argument("--no-refs", action="store_true", help="non ricostruisce i riferimenti ai run")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--run-json", type=Path, default=None,
                    help="con --stats: quota di page_sha256 e robots_sha256 di questo run.json ritrovati")
    ap.add_argument("--out", type=Path, default=None, help="con --stats: scrive anche il JSON in questo file")
    ap.add_argument("--find", metavar="BODY_SHA256")
    ap.add_argument("--at", metavar="TS", help="con --find: ordina per distanza dal ts della misura (ISO 8601, "
                    "scostamento convertito in UTC, senza scostamento è UTC; con la sola data vale tutto il giorno UTC)")
    ap.add_argument("--blob", metavar="TRACE_SHA256")
    ap.add_argument("--url")
    a = ap.parse_args(argv)

    try:
        if a.find:
            _print(evidence.find_trace(a.find, db=a.db, at=a.at))
            return 0
        if a.blob:
            _print(evidence.blob_info(a.blob, db=a.db))
            return 0
    except ValueError as e:   # sha256 troppo corto o non esadecimale, ts della misura non riconosciuto
        print(f"errore: {e}", file=sys.stderr)
        return 2
    if a.url:
        _print(evidence.find_by_url(a.url, db=a.db))
        return 0
    if a.stats:
        s = evidence.stats(a.db, archive=a.archive, run_json=a.run_json)
        _print(s)
        if a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return 0

    a.db.parent.mkdir(parents=True, exist_ok=True)
    with open(a.db.parent / "build.lock", "w") as lk:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("un altro aggiornamento dell'indice è in corso", file=sys.stderr)
            return 2
        c = evidence.build(a.db, a.archive, full=a.full, reparse=a.reparse, refs=not a.no_refs,
                           log=lambda m: print(m, flush=True))
    _print(c)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
