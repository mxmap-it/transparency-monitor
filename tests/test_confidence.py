"""confidence-0.1: derived levels (decisions/confidence-0.1.md)."""
from visibilita_pa.core import confidence as cf


def test_unknown_outcomes():
    for out in ("not_decidable", "network_disagreement", "not_decidable_too_recent", "not_found"):
        assert cf.level({"outcome": out}) == "unknown"


def test_candidate_signals():
    assert cf.level({"inferred": True}) == "candidate"                       # pvl-L1 sampling by model
    assert cf.level({"non_probative": True}) == "candidate"                  # ai_fetch index-vs-fetch
    assert cf.level({"active_block": "blocked_waf_ip"}) == "candidate"       # single origin (at-map A3)
    # KO for 3 days from the server, not yet retried from home (review R1.4)
    assert cf.level({"outcome": "unreachable", "ko_days": 3, "countercheck_pending": True}) == "candidate"


def test_network_three_day_rule():
    assert cf.level({"outcome": "unreachable", "ko_days": 1}) == "measured"
    assert cf.level({"outcome": "unreachable", "ko_days": 3}) == "confirmed"
    assert cf.level({"outcome": "tls_error"}) == "measured"


def test_confirmed_and_default():
    assert cf.level({"outcome": "accessible", "confirmation": "confirmed"}) == "confirmed"
    assert cf.level({"outcome": "accessible", "confirmation": "not_reproduced"}) == "confirmed"
    # counter-check settles blocked_waf_ip from a second origin
    assert cf.level({"active_block": "blocked_waf_ip", "access_scope": "datacenter_blocked"}) == "confirmed"
    assert cf.level({"outcome": "accessible"}) == "measured"                 # one pass, no rule satisfied


def test_tally_has_every_level():
    t = cf.tally([{"inferred": True}, {"outcome": "accessible"}])
    assert t == {"confirmed": 0, "measured": 1, "candidate": 1, "unknown": 0}
