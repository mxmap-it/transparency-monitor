"""Ripresa dei lavori AT da un file JSONL di risultati (una riga per elemento, scritta in coda).

`load_done` conta come fatti solo gli elementi con un esito definitivo (`final`); un elemento con soli esiti non
definitivi (errori) si rifà, ma al più `max_attempts` volte. Un'ultima riga troncata (processo ucciso durante la
scrittura) si salta con un avviso; una riga illeggibile in mezzo al file ferma il lavoro.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Callable

MAX_ATTEMPTS = 3


def read_jsonl(path: Path) -> list[dict]:
    """Righe del file; salta solo l'ultima se troncata, altrimenti alza ValueError."""
    if not Path(path).exists():
        return []
    lines = [x for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    out = []
    for i, ln in enumerate(lines):
        try:
            out.append(json.loads(ln))
        except ValueError:
            if i == len(lines) - 1:
                print(f"avviso: {path}: ultima riga troncata, ignorata", file=sys.stderr)
                continue
            raise ValueError(f"{path}: riga {i + 1} illeggibile") from None
    return out


def load_done(path: Path, key: str, final: Callable[[dict], bool] = lambda d: True,
              max_attempts: int = MAX_ATTEMPTS) -> set:
    """Chiavi già fatte: con un esito definitivo o con almeno `max_attempts` tentativi non definitivi."""
    done, tries = set(), Counter()
    for d in read_jsonl(path):
        if key not in d:
            continue
        if final(d):
            done.add(d[key])
        else:
            tries[d[key]] += 1
    return done | {k for k, n in tries.items() if n >= max_attempts}
