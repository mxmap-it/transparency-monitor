"""State of a PVL level-1 URL after the 3-day rule and the home (residential) counter-check.

Decision of Fabio, 1/12/2026 (review R1.4 §2, docs/REVIEW-R1.4-2026-12.md): a PVL link counts as «unreachable,
confirmed» (C2/C3) only after the counter-check from home. A network KO seen from the server on 3 different days
that the counter-check has not tried yet is a candidate (`ko_confirmed_residential_pending`), never confirmed:
about 2 such KO out of 3 turned out to be datacenter blocks.

pvl-home-check-0.2 (decision of Fabio on D15, 2/12/2026, proposal A): no exception for the HTTP outcomes «independent
of the origin» (404, other 4xx that are not access answers, login, soft-404, redirect loop). They are confirmed only
from home too, through their own source `pvl-level1-http*` with the same 2-URL-per-host sample: until the home
verdict they are candidates, whatever the server said on later passes (a «not_reproduced» network KO whose final
outcome is one of them included). Access answers (WAF, CAPTCHA, empty page, 401/403/429) are confirmed when home
sees the URL itself KO too (no inference from the host sample: a WAF answer can depend on the path and the client);
without a home verdict for the URL they stay `ko_pending` (not a violation), as before. The only written
exception stays TLS (`tls_invalid` confirmed on 3 days from the server; REVIEW §7.1).

Shared by the Transparency Monitor (tools/make_real_data.py) and the internal PVL level-1 dashboard
(dashboards/pvl_level1.py), so that both say «confirmed» for the same URLs.

URL states (codes; Italian labels live in the dashboards):
- `ko_confirmed`: KO from the server and KO from home too: the URL itself (`blocked_everywhere`, `invalid_url`), or,
  for network and HTTP outcomes, every sampled URL of its host in the same source group (the counter-check samples
  2 URLs per host and tries them all only if one passes); or a TLS KO confirmed on 3 days (outside the counter-check
  by method);
- `ko_confirmed_residential_pending`: candidate, home verdict still to come (network KO confirmed on 3 days from the
  server, or HTTP outcome independent of the origin);
- `ko_pending`: KO not yet confirmed (network or TLS on one day only, access answer not tried from home): not a
  violation;
- `datacenter_blocked`: KO from the server, OK from home (the citizen opens it, datacenter clients do not);
- `ok`, `ok_tls_incomplete_chain` (reachable, technical warning), `unknown` (discordant network outcome, tool error).
"""
from __future__ import annotations

import csv
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

METHOD = "pvl-home-check-0.2"
# counter-check verdicts meaning «passed from home» (residential-countercheck-0.1)
HOME_PASSED = frozenset({"datacenter_blocked", "recovered"})
# outcomes the counter-check takes on for source pvl-level1: same list as PVL_OUTCOMES in
# tools/residential/countercheck.py (tests/test_home_check.py checks it)
RESIDENTIAL_ELIGIBLE = frozenset({"http_5xx", "connection_closed", "connect_error", "network_other", "rate_limited",
                                  "network_disagreement", "dns_error", "timeout"})
# HTTP outcomes «independent of the origin» (D15, same list as level1_review.HTTP_OUTCOMES) and access answers
# (source `pvl-level1-access` of the counter-check: same lists as ACCESS_OUTCOMES / ACCESS_4XX there)
HTTP_OUTCOMES = frozenset({"http_not_found", "http_4xx", "login_required", "soft_404", "redirect_loop"})
ACCESS_OUTCOMES = frozenset({"waf_blocked", "captcha", "empty_page"})
ACCESS_4XX = frozenset({"401", "403", "429"})
HOME_KO = frozenset({"blocked_everywhere", "invalid_url"})
# sources of the counter-check read here; the sample unit is (host, group): internal sources together, every
# external list (`pvl-level1-http-2026-12`, …) on its own (residential-countercheck-0.2)
SOURCES = ("pvl-level1", "pvl-level1-access", "pvl-level1-tls-waf")
HTTP_SOURCE = "pvl-level1-http"
GROUP_INTERNAL, GROUP_HTTP = "internal", "http"


def kind_of(outcome: str, status: str = "") -> str:
    """Origin class of a level-1 outcome: network | tls | http | access | other."""
    if outcome in RESIDENTIAL_ELIGIBLE:
        return "network"
    if outcome == "tls_invalid":
        return "tls"
    if outcome in ACCESS_OUTCOMES or (outcome == "http_4xx" and (status or "") in ACCESS_4XX):
        return "access"
    if outcome in HTTP_OUTCOMES:
        return "http"
    return "other"


def group_of(source: str) -> str:
    return GROUP_HTTP if (source or "").startswith(HTTP_SOURCE) else GROUP_INTERNAL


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


def _host_all_ko(hv: dict | None) -> bool:
    """The counter-check sample of the host is all KO from home (and nothing of the host passed)."""
    hv = hv or {}
    return bool(hv.get("blocked_everywhere")) and not HOME_PASSED & {k for k, n in hv.items() if n}


def final_state(outcome: str, characteristic: str, confirmation: str, host: str, url_verdict: str | None,
                host_verdicts: dict | None, readable: str = "", tls_incomplete: frozenset | set = frozenset(),
                status: str = "", http_host_verdicts: dict | None = None) -> str:
    """Final state of a URL (module docstring). url_verdict: counter-check verdict of the URL, None if not tried;
    host_verdicts: Counter of the verdicts of its host in the internal sources; http_host_verdicts: the same in the
    `pvl-level1-http*` lists; readable: `tls_content_readable` of L1; status: HTTP status of L1 (401/403/429 are
    access answers)."""
    if outcome == "tls_invalid" and (host or "").lower() in tls_incomplete and readable in ("True", "true", "1"):
        return "ok_tls_incomplete_chain"  # chain completed via AIA, content read: reachable (tls-aia-0.1)
    kind = kind_of(outcome, status)
    if kind in ("http", "access") and characteristic in ("C2", "C3"):
        if url_verdict == "datacenter_blocked":
            return "datacenter_blocked"
        if url_verdict == "recovered":
            return "ok"
        if url_verdict in HOME_KO:
            return "ko_confirmed"
        if url_verdict is None and kind == "http" and _host_all_ko(http_host_verdicts):
            return "ko_confirmed"  # D15: the sample of the host in the `pvl-level1-http*` list decides for the host
        # D15: an HTTP KO is a candidate until home; an access answer not tried from home is not a violation
        return "ko_confirmed_residential_pending" if kind == "http" else "ko_pending"
    st = url_state(outcome, characteristic, confirmation, url_verdict or "")
    if st == "ko_confirmed" and kind == "network" and url_verdict is None and not _host_all_ko(host_verdicts):
        return "ko_confirmed_residential_pending"
    return st


def load_residential(path: Path) -> tuple[dict, dict, dict]:
    """({url_id: verdict}, {host: Counter(verdict)}, meta) for the PVL L1 sources of the counter-check. The host
    Counter of the internal sources is keyed by host; the one of the `pvl-level1-http*` lists by (GROUP_HTTP, host)."""
    by_url, by_host, meta = {}, defaultdict(Counter), {"rows": 0, "first_ts": "", "last_ts": "", "method": ""}
    if not path or not Path(path).exists():
        return by_url, by_host, meta
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    for source, item, host, verdict in c.execute(
            "SELECT source, item_id, host, verdict FROM results "
            f"WHERE source IN {SOURCES!r} OR source LIKE '{HTTP_SOURCE}%'"):
        by_url[item] = verdict or ""
        by_host[host if group_of(source) == GROUP_INTERNAL else (GROUP_HTTP, host)][verdict or ""] += 1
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
