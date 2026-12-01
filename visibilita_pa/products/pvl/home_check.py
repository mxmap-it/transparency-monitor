"""State of a PVL level-1 URL after the 3-day rule and the home (residential) counter-check.

Decision of Fabio, 1/12/2026 (review R1.4 §2, docs/REVIEW-R1.4-2026-12.md): a PVL link counts as «unreachable,
confirmed» (C2/C3) only after the counter-check from home. A network KO seen from the server on 3 different days
that the counter-check has not tried yet is a candidate (`ko_confirmed_residential_pending`), never confirmed:
about 2 such KO out of 3 turned out to be datacenter blocks.

Shared by the Transparency Monitor (tools/make_real_data.py) and the internal PVL level-1 dashboard
(dashboards/pvl_level1.py), so that both say «confirmed» for the same URLs.

URL states (codes; Italian labels live in the dashboards):
- `ko_confirmed`: KO on 3 days from the server and KO from home too: the URL itself (`blocked_everywhere`,
  `invalid_url`), or every sampled URL of its host (the counter-check samples 2 URLs per host and tries them all
  only if one passes); or a KO that does not depend on the origin and is outside the counter-check by method
  (`tls_invalid`: the certificate is the same from every IP);
- `ko_confirmed_residential_pending`: KO on 3 days from the server, counter-check still to do (candidate);
- `ko_pending`: KO not yet confirmed on 3 days (one day only: not a violation);
- `datacenter_blocked`: KO from the server, OK from home (the citizen opens it, datacenter clients do not);
- `ok`, `ok_tls_incomplete_chain` (reachable, technical warning), `unknown` (discordant network outcome, tool error).
"""
from __future__ import annotations

import csv
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

METHOD = "pvl-home-check-0.1"
# counter-check verdicts meaning «passed from home» (residential-countercheck-0.1)
HOME_PASSED = frozenset({"datacenter_blocked", "recovered"})
# outcomes the counter-check takes on for source pvl-level1: same list as PVL_OUTCOMES in
# tools/residential/countercheck.py (tests/test_home_check.py checks it)
RESIDENTIAL_ELIGIBLE = frozenset({"http_5xx", "connection_closed", "connect_error", "network_other", "rate_limited",
                                  "network_disagreement", "dns_error", "timeout"})
SOURCES = ("pvl-level1", "pvl-level1-access")


def url_state(outcome: str, characteristic: str, confirmation: str, residential: str) -> str:
    """State of a PVL L1 URL before the host-sample rule. residential: the counter-check verdict ('' if not done)."""
    if residential == "datacenter_blocked":
        return "datacenter_blocked"
    if residential == "recovered":
        return "ok"
    conf = (confirmation or "").split(" ")[0]
    if outcome == "ok_reachable" or conf == "not_reproduced":
        return "ok"
    if characteristic in ("C2", "C3"):
        return "ko_confirmed" if conf == "confirmed" else "ko_pending"
    return "unknown"  # network_disagreement, tool_error


def final_state(outcome: str, characteristic: str, confirmation: str, host: str, url_verdict: str | None,
                host_verdicts: dict | None, readable: str = "", tls_incomplete: frozenset | set = frozenset()) -> str:
    """Final state of a URL (module docstring). url_verdict: counter-check verdict of the URL, None if not tried;
    host_verdicts: Counter of the counter-check verdicts of its host; readable: `tls_content_readable` of L1."""
    if outcome == "tls_invalid" and (host or "").lower() in tls_incomplete and readable in ("True", "true", "1"):
        return "ok_tls_incomplete_chain"  # chain completed via AIA, content read: reachable (tls-aia-0.1)
    st = url_state(outcome, characteristic, confirmation, url_verdict or "")
    if st == "ko_confirmed" and outcome in RESIDENTIAL_ELIGIBLE and url_verdict is None:
        hv = host_verdicts or {}
        if not (hv.get("blocked_everywhere") and not HOME_PASSED & {k for k, n in hv.items() if n}):
            return "ko_confirmed_residential_pending"
    return st


def load_residential(path: Path) -> tuple[dict, dict, dict]:
    """({url_id: verdict}, {host: Counter(verdict)}, meta) for the PVL L1 sources of the counter-check."""
    by_url, by_host, meta = {}, defaultdict(Counter), {"rows": 0, "first_ts": "", "last_ts": "", "method": ""}
    if not path or not Path(path).exists():
        return by_url, by_host, meta
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    for item, host, verdict in c.execute("SELECT item_id, host, verdict FROM results "
                                         f"WHERE source IN {SOURCES!r}"):
        by_url[item] = verdict or ""
        by_host[host][verdict or ""] += 1
    r = c.execute("SELECT count(*), min(ts), max(ts), group_concat(DISTINCT method_version) FROM results").fetchone()
    meta = {"rows": r[0], "first_ts": r[1] or "", "last_ts": r[2] or "", "method": r[3] or ""}
    c.close()
    return by_url, by_host, meta


def load_tls_incomplete(path: Path | None) -> set[str]:
    """Hosts whose TLS chain completes via AIA (per-host diagnosis, tools/tls_recheck.py)."""
    if not path or not Path(path).exists():
        return set()
    with open(path, encoding="utf-8") as f:
        return {r["host"] for r in csv.DictReader(f) if r["subtype"] == "tls_incomplete_chain"}
