#!/usr/bin/env python3
"""Copia misure reali in tests/fixture/misure/ e registra l'esito atteso (guardia di invarianza).

    fixture_da_misure.py DIR_MISURE [--per-esito 3] [--accept-changes]
Si rilancia SOLO quando cambia il metodo (e si annota in METODO.md): altrimenti il test di invarianza deve passare.
"""
import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visibilita_pa.products.at import outcome as esito  # noqa: E402

FIX = ROOT / "tests" / "fixture"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--per-esito", type=int, default=3)
    ap.add_argument("--accept-changes", action="store_true",
                    help="accetta che cambi l'esito atteso di fixture già presenti (cambio di metodo dichiarato)")
    a = ap.parse_args(argv)
    per = defaultdict(list)
    for f in sorted(Path(a.dir).glob("*.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        if "errore_strumento" in m:
            continue
        k = esito.classifica(m)
        per[(k["esito"], k.get("meccanismo", ""))].append((f, m, k))
    # 28/12: gli attesi si ricalcolano su tutte le fixture (le presenti e le nuove), non solo su quelle copiate ora:
    # le vecchie restano casi di guardia e il test di invarianza non va in KeyError. Se l'atteso di una fixture già
    # registrata cambia, non si scrive nulla senza --accept-changes: il cambio va approvato, non assorbito.
    misure = {f.name: json.loads(f.read_text(encoding="utf-8")) for f in sorted((FIX / "misure").glob("*.json"))}
    for chiave, v in sorted(per.items()):
        for f, m, k in v[: a.per_esito]:
            misure[f.name] = m
    vecchi = json.loads((FIX / "attesi.json").read_text(encoding="utf-8")) if (FIX / "attesi.json").exists() else {}
    attesi, cambi = {}, []
    for name in sorted(misure):
        stem = Path(name).stem
        k = esito.classifica(misure[name])
        attesi[stem] = {"esito": k["esito"], "sha256": hashlib.sha256(json.dumps(k, sort_keys=True, ensure_ascii=False).encode()).hexdigest()}
        if stem in vecchi and vecchi[stem] != attesi[stem]:
            cambi.append(stem)
            print(f"  cambia {stem}: {vecchi[stem]['esito']} -> {attesi[stem]['esito']}")
    if cambi and not a.accept_changes:
        print(f"{len(cambi)} attesi cambiano: niente scritto (rilanciare con --accept-changes se il cambio è voluto)")
        return 1
    (FIX / "misure").mkdir(parents=True, exist_ok=True)
    for name, m in misure.items():
        (FIX / "misure" / name).write_text(json.dumps(m, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    (FIX / "attesi.json").write_text(json.dumps(attesi, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"{len(attesi)} fixture, {len(per)} classi")
    return 0


if __name__ == "__main__":
    sys.exit(main())
