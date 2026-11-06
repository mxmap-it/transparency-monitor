"""Common scan engine (ROADMAP-AT A4): series of measurements over URLs/resources, any product.

Extracted as-is from products/pvl/level1.py (pvl-L1-0.2) so that PVL and AT share one runner:
- run_measures: one thread per target-IP group, shared Pacer, idempotent writes into the `measures` table;
- series: the attempts of every unit from one origin, ordered;
- final_outcome: the 3-day rule (core/confirmation) applied to one series, network predicate injected.

The measure function is the product's own (PVL: measure_one on a tender URL; AT: a resource measure):
`measure(url, origin, pacer) -> dict` with at least {"ts", "outcome"}. No classification lives here.
"""
from __future__ import annotations

import json
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Callable
from urllib.parse import urlsplit

from visibilita_pa.core import confirmation as conf
from visibilita_pa.core.common import now_utc
from visibilita_pa.core.pacing import Pacer


def run_measures(c, todo: list[tuple[str, str, int]], origin, parallel: int,
                 measure: Callable[..., dict], normalise: Callable[[str], str] = lambda u: u):
    """todo: [(unit_id, url, attempt)]. One thread per target IP key; results into `measures`."""
    pacer = Pacer()
    groups: dict[str, list] = defaultdict(list)
    with ThreadPoolExecutor(32) as ex:
        keys = ex.map(lambda t: pacer.key_for(urlsplit(normalise(t[1])).hostname or ""), todo)
        for t, k in zip(todo, keys):
            groups[k].append(t)
    lk, done = threading.Lock(), [0]
    t0 = time.monotonic()
    print(f"{now_utc()} origin={origin.id} to measure={len(todo)} target IPs={len(groups)}", flush=True)

    def work(group):
        for uid, url, attempt in group:
            try:
                m = measure(url, origin, pacer)
            except Exception as e:  # noqa: BLE001
                m = {"ts": now_utc(), **origin.describe(), "outcome": "tool_error", "detail": f"{type(e).__name__}: {e}"[:300]}
            with lk:
                c.execute("INSERT OR REPLACE INTO measures VALUES(?,?,?,?,?,?)",
                          (uid, origin.id, attempt, m["ts"], m["outcome"], json.dumps(m, ensure_ascii=False)))
                c.commit()
                done[0] += 1
                if done[0] % 50 == 0 or done[0] == len(todo):
                    print(f"{now_utc()} {done[0]}/{len(todo)} ({done[0] / max(1, time.monotonic() - t0) * 3600:.0f}/h)", flush=True)

    with ThreadPoolExecutor(parallel) as ex:
        list(ex.map(work, sorted(groups.values(), key=len, reverse=True)))


def series(c, origin_id: str) -> dict[str, list[tuple[int, str, str, dict]]]:
    out: dict[str, list] = defaultdict(list)
    for uid, attempt, ts, outcome, data in c.execute(
            "SELECT url_id, attempt, ts, outcome, data FROM measures WHERE origin=? ORDER BY url_id, attempt", (origin_id,)):
        out[uid].append((attempt, ts, outcome, json.loads(data)))
    return out


def final_outcome(s: list[tuple[int, str, str, dict]], is_network: Callable[[str], bool]) -> dict:
    """3-day rule on the attempts of one unit from one origin."""
    first = s[0][2]
    if not is_network(first):
        return {"outcome": first, "confirmation": "", "ko_days": "", "data": s[0][3]}
    r = conf.three_day([(ts, o) for _, ts, o, _ in s], is_network)
    last = next(x for x in reversed(s) if x[2] == r["outcome"])
    label = {conf.CONFIRMED: f"confirmed ({len(r['ko_days'])} days)",
             conf.PROVISIONAL: f"{conf.PROVISIONAL} ({len(r['ko_days'])}/{conf.MIN_DAYS} days)",
             conf.NOT_REPRODUCED: f"not_reproduced ({first} -> {r['outcome']})"}[r["status"]]
    return {"outcome": r["outcome"], "confirmation": label, "ko_days": ",".join(r["ko_days"]), "data": last[3]}
