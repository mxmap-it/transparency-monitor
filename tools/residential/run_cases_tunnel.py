"""Re-measure the residential case_list SERVER-SIDE through a reverse-tunnel origin (probe-0.2).

    .venv/bin/python tools/residential/run_cases_tunnel.py [--slot fabio] [--limit N] [--parallel N]

Same contract as the native desktop agent (tools/residential/agent.mjs) but orchestrated on the
server: the desktop only keeps the tunnel. Each case climbs the client ladder (bot -> browser_ua ->
browser_headless, honest identities, shared Pacer >=5 s per host) FROM the residential origin, so
the record says not only whether home gets through but WHICH client does. Results land in
lavoro/residential/incoming/<date>-tunnel/ in the agent's format: merge.py consumes them unchanged
(--night <date>-tunnel). Known limit (PROBING-METHOD §2): the headless rung through the tunnel is
Chromium-on-Linux with a residential IP; the real-Chrome-on-Windows agent stays the final tier.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import threading
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core import clients, origins  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402

WORK = ROOT / "lavoro" / "residential"
PARALLEL_CAP = 24  # tens are fine, never thousands (Fabio, 6/11); 30 Mbit home line


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--slot", default="fabio")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--parallel", type=int, default=8)
    a = ap.parse_args()
    if not origins.residential_available(a.slot):
        print(f"tunnel residential/{a.slot} is down: nothing to do")
        return 1
    origin = origins.residential(a.slot)

    raw = (WORK / "case_list.json").read_bytes()
    want = (WORK / "case_list.sha256").read_text().split()[0]
    if hashlib.sha256(raw).hexdigest() != want:
        print("case_list signature mismatch: refusing to run")
        return 1
    cases = json.loads(raw)["cases"]
    if a.limit:
        cases = cases[: a.limit]

    snap = origins.exit_ip(origin) | {"origin_id": origin.id}
    pacer = Pacer()
    groups: dict[str, list] = defaultdict(list)
    for c in cases:
        groups[urlsplit(c["url"]).hostname or ""].append(c)
    queues = sorted(groups.values(), key=len, reverse=True)
    n_workers = max(1, min(a.parallel, PARALLEL_CAP, len(queues)))
    print(f"{now()} tunnel run: {len(cases)} cases, {len(queues)} hosts, "
          f"parallel {n_workers}, origin {origin.id} ip {snap.get('ip', '?')}")

    results: list[dict] = []
    lock = threading.Lock()
    qi = iter(queues)

    def worker() -> None:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            while True:
                with lock:
                    q = next(qi, None)
                if q is None:
                    return
                for c in q:
                    attempts = clients.run_ladder(c["url"], pacer, pw=pw, origin=origin)
                    s = clients.summary(attempts)
                    last = attempts[-1]
                    acc = next((x for x in attempts if x["accepted"]), last)
                    r = {**snap, "case_id": c["case_id"], "url": c["url"], "ts": now(),
                         "client": f"ladder:{origin.id}", "accepted": bool(s["accepted_by"]),
                         "accepted_by": s["accepted_by"], "active_block": s["active_block"],
                         "status": acc.get("status"), "title": acc.get("titolo", ""),
                         "bytes": acc.get("byte", 0), "final_url": acc.get("finale", ""),
                         "error": last.get("errore", ""), "ladder": s["clients"]}
                    with lock:
                        results.append(r)
                        print(f"{r['ts']} {r['case_id']} {r['status'] or 'ERR'} "
                              f"accepted={r['accepted']} by={r['accepted_by'] or '-'}")

    threads = [threading.Thread(target=worker) for _ in range(n_workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    night = f"{date.today()}-tunnel"
    inc = WORK / "incoming" / night
    inc.mkdir(parents=True, exist_ok=True)
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results)
    (inc / "results.jsonl").write_text(body, encoding="utf-8")
    (inc / "results.sha256").write_text(
        hashlib.sha256(body.encode("utf-8")).hexdigest() + "  results.jsonl\n", encoding="utf-8")
    print(f"done: {len(results)} results in {inc} (merge with --night {night})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
