"""Esegue le regole di sfoltimento e scrive le tabelle del registro (metodo indicepa-expand-extension-0.5.2).

    .venv/bin/python -m tools.indicepa_expand.pruning.run [--data-root DIR] [--check] [--summary FILE]

Scrive (deterministico: stesso ingresso, stessi byte):
  visibilita_pa/registry/office_rules.csv    articolazioni decise dalle regole (formato di office_overrides.csv + rule_id)
  visibilita_pa/registry/entity_status.csv   motivi non di articolazione e segnalazioni, una riga per CF
Con --check non scrive: confronta con le tabelle del registro e esce con 1 se differiscono.
Precedenza: rules.PRECEDENCE (una sola regola per CF). Una riga già rivista a mano in office_overrides.csv prevale
sempre su una regola (conflitti nel resoconto).
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "pruning"

from . import ceased, defence, interior, justice_other, non_pa, reconcile, rules, schools, sources  # noqa: E402
from .common import ROOT, Ctx, Decision  # noqa: E402

REGISTRY = ROOT / "visibilita_pa" / "registry"
OFFICE_RULES = REGISTRY / "office_rules.csv"
ENTITY_STATUS = REGISTRY / "entity_status.csv"
OFFICE_COLUMNS = ["office_cf", "office_name", "action", "autonomy", "group", "parent_ipa_code", "parent_cf",
                  "parent_name", "reason", "basis", "source", "rule_id", "confidence"]
STATUS_COLUMNS = ["cf", "name", "rule_id", "reason", "flags", "parent_ipa_code", "parent_cf", "parent_name",
                  "parent_relation", "confidence", "evidence"]
FAMILIES = [("reconcile", reconcile), ("interior", interior), ("defence", defence), ("justice_other", justice_other),
            ("schools", schools), ("ceased", ceased), ("non_pa", non_pa)]
RELATION = {"merged_into_ipa_entity": "successor", "already_in_ipa": "same_entity"}


def collect(ctx: Ctx) -> list[Decision]:
    out = []
    for _, mod in FAMILIES:
        out += mod.run(ctx)
    return out


def consolidate(ctx: Ctx, decisions: list[Decision]) -> tuple[list[dict], list[dict], dict]:
    prec = {rid: i for i, rid in enumerate(rules.PRECEDENCE)}
    main: dict[str, Decision] = {}
    flags: dict[str, set] = defaultdict(set)
    flag_ev: dict[str, list] = defaultdict(list)
    report = {"overruled": Counter(), "manual_override_wins": []}
    for d in decisions:
        if d.kind == "flag":
            flags[d.cf].add(d.flag)
            flag_ev[d.cf].append(d.evidence)
            continue
        if d.rule_id not in prec:
            raise ValueError(f"regola senza registro: {d.rule_id}")
        for f in (d.flag or "").split(";"):
            if f:
                flags[d.cf].add(f)
        if d.kind == "office" and d.cf in ctx.overrides:
            report["manual_override_wins"].append(d.cf)
            continue
        cur = main.get(d.cf)
        if cur is None or prec[d.rule_id] < prec[cur.rule_id]:
            if cur is not None:
                report["overruled"][f"{cur.rule_id} < {d.rule_id}"] += 1
            main[d.cf] = d
        else:
            report["overruled"][f"{d.rule_id} < {cur.rule_id}"] += 1
    unknown = {f for fs in flags.values() for f in fs} - set(rules.FLAGS)
    if unknown:
        raise ValueError(f"segnalazioni senza etichetta: {sorted(unknown)}")
    office, status = [], []
    for cf in sorted(main):
        d = main[cf]
        if d.kind == "office":
            auto = bool(d.extra.get("autonomous"))
            office.append({
                "office_cf": cf, "office_name": d.office_name or ctx.run[cf]["name"],
                "action": "separate" if auto else "aggregate", "autonomy": "autonomous" if auto else "office",
                "group": d.group, "parent_ipa_code": d.parent_ipa_code, "parent_cf": d.parent_cf,
                "parent_name": d.parent_name,
                "reason": (f"ente autonomo collegato: {d.office_name or ctx.run[cf]['name']}" if auto
                           else d.extra.get("text", "")),
                "basis": d.basis, "source": d.extra.get("source") or d.evidence, "rule_id": d.rule_id,
                "confidence": d.confidence})
    for cf in sorted(set(main) | set(flags)):
        d = main.get(cf)
        fl = set(flags.get(cf, ()))
        if d is not None:
            fl.discard("removed_from_ipa")      # la cancellazione è già nell'evidenza della regola che decide
        if d is not None and d.kind == "office" and not fl:
            continue
        if d is None and not fl:
            continue
        is_status = d is not None and d.kind == "status"
        status.append({
            "cf": cf, "name": ctx.run[cf]["name"], "rule_id": d.rule_id if is_status else "",
            "reason": d.reason if is_status else "", "flags": ";".join(sorted(fl)),
            "parent_ipa_code": d.parent_ipa_code if is_status else "", "parent_cf": d.parent_cf if is_status else "",
            "parent_name": d.parent_name if is_status else "",
            "parent_relation": RELATION.get(d.reason, "") if is_status and d.parent_cf else "",
            "confidence": d.confidence if is_status else "",
            "evidence": d.evidence if is_status else " | ".join(flag_ev.get(cf, []))})
    report["by_rule"] = dict(sorted(Counter(d.rule_id for d in main.values()).items()))
    report["by_rule_and_reason"] = {f"{k[0]} → {k[1]}": v for k, v in sorted(Counter(
        (d.rule_id, d.reason or ("autonomous" if d.extra.get("autonomous") else "")) for d in main.values()).items())}
    report["flags"] = dict(sorted(Counter(f for fs in flags.values() for f in fs).items()))
    report["overruled"] = dict(sorted(report["overruled"].items()))
    return office, status, report


def to_csv(cols: list[str], rows: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, cols, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in cols})
    return buf.getvalue()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-root", default=str(ROOT), help="cartella che contiene lavoro/")
    ap.add_argument("--check", action="store_true", help="confronta con il registro senza scrivere")
    ap.add_argument("--summary", default="", help="resoconto JSON (conteggi per regola, conflitti)")
    a = ap.parse_args(argv)
    sources.verify(Path(a.data_root))       # 0.5.1: file delle fonti con più file tutti presenti, sha256 attesi
    ctx = Ctx(Path(a.data_root))
    office, status, report = consolidate(ctx, collect(ctx))
    texts = {OFFICE_RULES: to_csv(OFFICE_COLUMNS, office), ENTITY_STATUS: to_csv(STATUS_COLUMNS, status)}
    if a.summary:
        Path(a.summary).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if a.check:
        bad = [p.name for p, t in texts.items() if not p.exists() or p.read_text(encoding="utf-8") != t]
        print("registro coerente con le regole" if not bad else f"diversi: {', '.join(bad)}")
        return 1 if bad else 0
    for p, t in texts.items():
        p.write_text(t, encoding="utf-8")
    print(f"office_rules.csv: {len(office)} righe; entity_status.csv: {len(status)} righe")
    print(json.dumps({k: report[k] for k in ("by_rule", "flags")}, ensure_ascii=False, indent=1))
    if report["manual_override_wins"]:
        print("righe riviste a mano che prevalgono:", " ".join(report["manual_override_wins"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
