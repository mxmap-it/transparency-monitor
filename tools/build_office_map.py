"""Costruisce la mappa «articolazione → ente IPA di appartenenza» (visibilita_pa/registry/ipa_offices.py) e ne
misura la copertura sulle stazioni appaltanti fuori dal perimetro IPA (decisione di Fabio del 1/12/2026,
decisions/office-aggregation-2026-12-01.md).

    .venv/bin/python tools/build_office_map.py [--sfe CSV] [--ipa CSV] [--overrides CSV] [--rules CSV] [--out CSV]

`--rules visibilita_pa/registry/office_rules.csv` aggiunge le articolazioni decise dalle regole di
indicepa-expand-extension-0.5 (tools/indicepa_expand/pruning/); senza, la mappa è quella della 0.4 (Monitor).

Scrive:
  lavoro/ipa/office-map-2026-12-01.csv    office_cf, office_name, parent_ipa_code, parent_cf, parent_name, match, source,
                                          autonomy (office | autonomous), group, basis
  lavoro/ipa/office-map-2026-12-01.json   sha256 degli ingressi, resoconto, copertura (CF e CIG) per fonte e per ente

Ingressi di default: dataset SFE di IndicePA scaricato il 1/12/2026 (lavoro/ipa/sfe-2026-12-01/, con SHA256SUMS),
dump IPA «enti» dell'11/11 (lo stesso del perimetro), eccezioni riviste a mano, perimetro e PVL livello 0 per la
copertura. Deterministico: nessuna data di esecuzione nei file.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visibilita_pa.registry import ipa_offices as io  # noqa: E402

L = ROOT / "lavoro"
DEFAULTS = {
    "sfe": L / "ipa" / "sfe-2026-12-01" / "unita-organizzative-sfe.csv",
    "ipa": L / "ipa" / "enti-2026-11-11.csv",
    "overrides": io.OVERRIDES,
    "rules": None,
    "perimeter": L / "at-map" / "ipa-reconcile-2026-11-11" / "perimeter.csv",
    "level0_entities": L / "pvl-level0" / "by_entity.csv",
    "out": L / "ipa" / "office-map-2026-12-01.csv",
}
COUNTED = ("cigs", "C1bis_no_pvl_notice", "C1_no_link")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rel(p: Path) -> str:
    p = Path(p).resolve()
    return str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else p.name


def coverage(links: dict, perimeter: Path, level0: Path) -> dict:
    """Copertura sulle stazioni appaltanti del PVL livello 0 che non sono nel perimetro IPA (`perimeter != in`,
    oppure assenti dal file del perimetro): CF e CIG risolti da SFE, dalle eccezioni o non risolti; per ente."""
    with open(perimeter, encoding="utf-8") as f:
        per = {r["cf"]: r["perimeter"] for r in csv.DictReader(f)}
    with open(level0, encoding="utf-8") as f:
        l0 = {r["entity_id"]: r for r in csv.DictReader(f)}
    inside = {cf for cf, p in per.items() if p == "in"}
    g = lambda r, k: int(r.get(k) or 0)  # noqa: E731
    out = {}
    for scope, cfs in (("perimeter_out", [c for c, p in per.items() if p != "in" and c in l0]),
                       ("level0_not_in_perimeter", [c for c in l0 if c not in inside])):
        by_match: dict[str, Counter] = defaultdict(Counter)
        by_parent: dict[tuple, Counter] = defaultdict(Counter)
        for cf in cfs:
            lk = links.get(cf)
            key = ("autonomous" if lk.autonomy == io.AUTONOMY_AUTONOMOUS else lk.match) if lk else "unresolved"
            by_match[key]["cfs"] += 1
            for k in COUNTED:
                by_match[key][k] += g(l0[cf], k)
            if lk and lk.autonomy == io.AUTONOMY_OFFICE:
                p = by_parent[(lk.parent_ipa_code, lk.parent_cf, lk.parent_name)]
                p["cfs"] += 1
                p[lk.match] += 1
                p["parent_in_perimeter"] = int(lk.parent_cf in inside)
                for k in COUNTED:
                    p[k] += g(l0[cf], k)
        out[scope] = {
            "cfs": len(cfs), "cigs": sum(g(l0[c], "cigs") for c in cfs),
            "by_match": {k: dict(v) for k, v in sorted(by_match.items())},
            "by_parent": [{"parent_ipa_code": k[0], "parent_cf": k[1], "parent_name": k[2], **dict(v)}
                          for k, v in sorted(by_parent.items(), key=lambda kv: (-kv[1]["cigs"], kv[0]))],
        }
    return out


def run(a) -> dict:
    sfe, ambiguous = io.read_sfe(a.sfe)
    ipa = io.read_ipa_entities(a.ipa)
    links, rep = io.build(sfe, io.read_overrides(a.overrides, *([a.rules] if a.rules else [])), ipa)
    io.write_map(a.out, links)
    summary = {
        "schema": "visibilita-pa.office-map/0.1",
        "decision": "decisions/office-aggregation-2026-12-01.md",
        "inputs": [{"role": k, "path": rel(getattr(a, k)), "sha256": sha256_file(getattr(a, k))}
                   for k in ("sfe", "ipa", "overrides", "rules", "perimeter", "level0_entities")
                   if getattr(a, k) and Path(getattr(a, k)).exists()],
        "output": {"path": rel(a.out), "sha256": sha256_file(a.out), "rows": len(links)},
        "by_match": dict(Counter(lk.match for lk in links.values() if lk.autonomy == io.AUTONOMY_OFFICE)),
        "autonomous": dict(Counter(lk.group or lk.parent_ipa_code for lk in links.values()
                                   if lk.autonomy == io.AUTONOMY_AUTONOMOUS)),
        "ambiguous_in_sfe": sorted(ambiguous),
        "report": {k: (sorted(v) if isinstance(v, list) else v) for k, v in rep.items()},
        "coverage": coverage(links, a.perimeter, a.level0_entities)
        if Path(a.perimeter).exists() and Path(a.level0_entities).exists() else {},
    }
    a.out.with_suffix(".json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return summary


def fmt(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for k, v in DEFAULTS.items():
        ap.add_argument("--" + k.replace("_", "-"), type=Path, default=v, dest=k)
    a = ap.parse_args(argv)
    s = run(a)
    print(f"scritto {rel(a.out)}: {s['output']['rows']} righe; articolazioni {s['by_match']}; "
          f"enti autonomi {s['autonomous']}")
    for scope, c in s["coverage"].items():
        print(f"\n{scope}: {fmt(c['cfs'])} CF, {fmt(c['cigs'])} CIG")
        for k, v in c["by_match"].items():
            print(f"  {k:12} {fmt(v['cfs']):>7} CF {fmt(v['cigs']):>9} CIG  C1-bis {fmt(v.get('C1bis_no_pvl_notice', 0))}"
                  f"  C1 {fmt(v.get('C1_no_link', 0))}")
        for p in c["by_parent"][:10]:
            print(f"  {p['parent_ipa_code']:10} {p['parent_name'][:45]:45} {fmt(p['cfs']):>5} CF {fmt(p['cigs']):>8} CIG"
                  f" (sfe {p.get('ipa_sfe', 0)}, override {p.get('override', 0)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
