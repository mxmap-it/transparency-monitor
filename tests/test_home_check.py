"""PVL home check (decision of Fabio 1/12/2026, review R1.4): «confirmed» only after the counter-check from home."""
import ast
from collections import Counter
from pathlib import Path

from visibilita_pa.products.pvl import home_check as hc

ROOT = Path(__file__).resolve().parents[1]


def test_eligible_outcomes_match_the_countercheck():
    tree = ast.parse((ROOT / "tools" / "residential" / "countercheck.py").read_text(encoding="utf-8"))
    pvl = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
               and any(getattr(t, "id", "") == "PVL_OUTCOMES" for t in n.targets))
    assert set(ast.literal_eval(pvl)) == hc.RESIDENTIAL_ELIGIBLE


def test_final_state():
    f = hc.final_state
    # network KO on 3 days, not tried from home: candidate, never confirmed
    assert f("timeout", "C3", "confirmed", "h", None, None) == "ko_confirmed_residential_pending"
    # the URL itself KO from home
    assert f("timeout", "C3", "confirmed", "h", "blocked_everywhere", Counter(blocked_everywhere=1)) == "ko_confirmed"
    # the host sample all KO from home
    assert f("dns_error", "C3", "confirmed", "h", None, Counter(blocked_everywhere=2)) == "ko_confirmed"
    # one URL of the host passed from home: the others are queued, still candidates
    assert f("timeout", "C3", "confirmed", "h", None,
             Counter(blocked_everywhere=1, datacenter_blocked=1)) == "ko_confirmed_residential_pending"
    assert f("timeout", "C3", "confirmed", "h", "datacenter_blocked", None) == "datacenter_blocked"
    assert f("timeout", "C3", "confirmed", "h", "recovered", None) == "ok"
    # TLS: outside the counter-check by method (same certificate from every IP); incomplete chain is reachable
    assert f("tls_invalid", "C3", "confirmed", "h", None, None) == "ko_confirmed"
    assert f("tls_invalid", "C3", "confirmed", "h", None, None, "True", {"h"}) == "ok_tls_incomplete_chain"
    # one day only: not a violation
    assert f("timeout", "C3", "pending", "h", None, None) == "ko_pending"
