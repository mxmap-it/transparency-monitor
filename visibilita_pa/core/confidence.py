"""Derived confidence level (decisions/confidence-0.1.md — PROPOSAL, pending Fabio's decision).

The level is NEVER measured: it is a pure function of fields the runs already record
(outcome, ko_days, confirmation, active_block, access_scope, inferred/non_probative flags),
so it is recomputable retroactively on every run without re-measuring.

    confirmed  reproduced per its type's rule, evidence archived -> the only publishable level
    measured   one complete direct measurement, reproduction rule not yet satisfied
    candidate  indirect clue: single origin, inference, LLM extraction, non-probative source
    unknown    not decidable with current means -> the "approfondimento" queue (with candidate)
"""
from __future__ import annotations

from collections import Counter

LEVELS = ("confirmed", "measured", "candidate", "unknown")

# outcomes that are by definition undecidable (METODO 1.3.0, pvl-0.1, at-map-0.2 vocabularies)
UNKNOWN_OUTCOMES = frozenset({
    "not_decidable", "network_disagreement", "not_decidable_too_recent", "not_found", "nag",
})
# network-dependent outcomes: the 3-day rule decides confirmation (METODO 1.3.0)
NETWORK_OUTCOMES = frozenset({
    "unreachable", "tls_error", "silent_ip_block", "ko_provisional",
})


def level(r: dict) -> str:
    """Confidence level of one outcome record (pure). Recognized fields, all optional:
    outcome, inferred, non_probative, active_block, access_scope, ko_days, confirmation,
    countercheck_pending (KO seen from the server only: the residential countercheck has not retried it yet,
    review R1.4 approved by Fabio 1/12/2026 -> single origin, candidate even after the 3-day rule)."""
    if (r.get("outcome") or "") in UNKNOWN_OUTCOMES:
        return "unknown"
    if r.get("inferred") or r.get("non_probative") or r.get("countercheck_pending"):
        return "candidate"
    # blocked_waf_ip is a candidate by definition until seen from a second origin (at-map-0.2)
    if r.get("active_block") == "blocked_waf_ip" and not r.get("access_scope"):
        return "candidate"
    if (r.get("outcome") or "") in NETWORK_OUTCOMES:
        return "confirmed" if (r.get("ko_days") or 0) >= 3 else "measured"
    # confirmed: second pass agreed ("confirmed"/"not_reproduced", METODO 1.2.0) or the
    # residential counter-check settled the origin question (access_scope, at-map-0.2)
    if r.get("confirmation") in ("confirmed", "not_reproduced") or r.get("access_scope"):
        return "confirmed"
    return "measured"


def tally(records) -> dict:
    """{level: count} over an iterable of records, every level always present."""
    c = Counter(level(r) for r in records)
    return {lv: c.get(lv, 0) for lv in LEVELS}
