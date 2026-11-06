"""Build the SIGNED case_list for the residential agent (A6). Runs on the server.

    .venv/bin/python tools/residential/build_case_list.py [--runs pilot-2026-11,...] [--max N]

Open cases picked from the at-map runs: sections/homes with waf_blocked, captcha, timeout, http_5xx,
connection-level failures, and every blocked_waf_ip candidate from the client ladder — the cases where
only a residential view can separate datacenter blocking from a site broken for everyone
(PROBING-METHOD §2; decision of Fabio 6/11: candidates blocked_waf_ip go to the residential queue).
take_screenshot marks the cases whose NEXT confirmed observation closes them (two-screenshot rule).
Output: lavoro/residential/case_list.json + case_list.sha256.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
WORK = ROOT / "lavoro" / "residential"
OPEN_ACCESS = {"waf_blocked", "captcha", "timeout", "http_5xx", "connect_error", "connection_closed",
               "dns_error", "tls_invalid", "rate_limited"}


def cases_from_run(run: str) -> list[dict]:
    db = ROOT / "lavoro" / "at-map" / f"{run}.sqlite"
    if not db.exists():
        return []
    out = []
    c = sqlite3.connect(db)
    for (data,) in c.execute("SELECT data FROM maps"):
        m = json.loads(data)
        for r in m.get("resources", []):
            acc = r.get("accessibility") or ""
            ladder_ip = any(x.get("kind") == "waf" for x in (r.get("evidence", {}).get("clients") or [])) and \
                not r.get("evidence", {}).get("accepted_by")
            if r.get("kind") == "at_section" and (acc in OPEN_ACCESS or ladder_ip):
                out.append({"case_id": f"{m['entity_id']}-{r['resource_id']}", "entity_id": m["entity_id"],
                            "url": r["url"], "host": r["host"], "server_accessibility": acc,
                            "reason": "blocked_waf_ip_candidate" if ladder_ip else acc,
                            "run": run, "take_screenshot": True})
            if r.get("kind") == "institutional_site" and acc in OPEN_ACCESS and not r.get("home_rendered", {}).get("found"):
                out.append({"case_id": f"{m['entity_id']}-home", "entity_id": m["entity_id"],
                            "url": r["url"], "host": r["host"], "server_accessibility": acc,
                            "reason": f"home_{acc}", "run": run, "take_screenshot": True})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs", default="pilot-2026-11,pilot-nosec-r2")
    ap.add_argument("--max", type=int, default=200)
    a = ap.parse_args()
    seen, cases = set(), []
    for run in a.runs.split(","):
        for c in cases_from_run(run.strip()):
            if c["case_id"] not in seen:
                seen.add(c["case_id"])
                cases.append(c)
    cases = cases[: a.max]
    WORK.mkdir(parents=True, exist_ok=True)
    doc = {"generated": __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
           .strftime("%Y-%m-%dT%H:%M:%SZ"), "method": "probe-0.1/at-map-0.2", "cases": cases}
    raw = json.dumps(doc, ensure_ascii=False, indent=1).encode()
    (WORK / "case_list.json").write_bytes(raw)
    (WORK / "case_list.sha256").write_text(hashlib.sha256(raw).hexdigest() + "  case_list.json\n")
    print(f"case_list: {len(cases)} cases -> {WORK / 'case_list.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
