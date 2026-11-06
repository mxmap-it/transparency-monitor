"""Merge the residential night results into the archive and produce the comparison (A6, server side).

    .venv/bin/python tools/residential/merge.py [--night YYYY-MM-DD]

Reads lavoro/residential/incoming/<night>/results.jsonl (sha256 verified), matches each case with the
case_list, derives `access_scope` (PROBING-METHOD §1): accepted at home + blocked at the datacenter ->
datacenter_blocked (partial access = candidate violation with cause); refused everywhere -> the site's
own problem. Writes lavoro/residential/<night>/comparison.json and keeps the screenshots as evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "lavoro" / "residential"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--night", default=str(date.today()))
    a = ap.parse_args()
    inc = WORK / "incoming" / a.night
    res = inc / "results.jsonl"
    if not res.exists():
        print(f"nothing to merge: {res} missing")
        return 1
    want = (inc / "results.sha256").read_text().split()[0]
    if hashlib.sha256(res.read_bytes()).hexdigest() != want:
        print("results signature mismatch: refusing to merge")
        return 1
    case_list = {c["case_id"]: c for c in json.loads((WORK / "case_list.json").read_text(encoding="utf-8"))["cases"]}
    rows, scopes = [], Counter()
    for line in res.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        c = case_list.get(r["case_id"], {})
        scope = ("datacenter_blocked" if r.get("accepted") else
                 "unavailable_everywhere" if r.get("error") or not r.get("status") else
                 "blocked_everywhere")
        scopes[scope] += 1
        rows.append({"case_id": r["case_id"], "entity_id": c.get("entity_id", ""), "url": r["url"],
                     "server_accessibility": c.get("server_accessibility", ""), "reason": c.get("reason", ""),
                     "residential_status": r.get("status"), "residential_title": r.get("title", ""),
                     "residential_accepted": bool(r.get("accepted")), "access_scope": scope,
                     "ip": r.get("ip", ""), "asn": r.get("asn", ""), "ts": r.get("ts", ""),
                     "screenshot_sha256": r.get("screenshot_sha256", ""), "error": r.get("error", "")})
    dest = WORK / a.night
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "comparison.json").write_text(json.dumps(
        {"night": a.night, "cases": rows, "by_scope": dict(scopes.most_common())},
        ensure_ascii=False, indent=1), encoding="utf-8")
    if (inc / "shots").exists():
        shutil.copytree(inc / "shots", dest / "shots", dirs_exist_ok=True)
    print(json.dumps({"night": a.night, "cases": len(rows), "by_scope": dict(scopes)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
