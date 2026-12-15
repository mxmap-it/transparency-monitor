"""Derived confidence level (decisions/confidence-0.1.md, approved by Fabio with D1 on 2/12/2026) and the double
statistic of the public numbers (confidence-0.2, decision of Fabio on D1 and D2, 2/12/2026); confidence-0.3 (Fabio,
15/12/2026): PVL links that cannot lead to an accessible host are confirmed violations.

The level is NEVER measured: it is a pure function of fields the runs already record
(outcome, ko_days, confirmation, active_block, access_scope, inferred/non_probative flags),
so it is recomputable retroactively on every run without re-measuring.

    confirmed  reproduced per its type's rule, evidence archived -> the only publishable level
    measured   one complete direct measurement, reproduction rule not yet satisfied
    candidate  indirect clue: single origin, inference, LLM extraction, non-probative source
    unknown    not decidable with current means -> the "approfondimento" queue (with candidate)

Double statistic (confidence-0.2): every public headline number shows two figures side by side, never summed:
    confirmed  «confermato»: level `confirmed`
    candidate  «non conformità candidata»: a violation at level `measured` or `candidate`, not yet confirmed; anyone
               can check it with the instructions of the public page «Come verificare» (verifica.html)
`unknown` is never a violation: it stays in the "approfondimento" queue.
"""
from __future__ import annotations

from collections import Counter

VERSION = "confidence-0.3"
LEVELS = ("confirmed", "measured", "candidate", "unknown")
# the two public figures (confidence-0.2): {figure: levels it sums}
PUBLIC_FIGURES = {"confirmed": ("confirmed",), "candidate": ("measured", "candidate")}

# outcomes that are by definition undecidable (METODO 1.3.0, pvl-0.1, at-map-0.2 vocabularies)
UNKNOWN_OUTCOMES = frozenset({
    "not_decidable", "network_disagreement", "not_decidable_too_recent", "not_found", "nag",
})
# PVL links that cannot lead to an accessible host, read from the text of the published link (legacy-govit, D4):
# the automated transparency check is impossible, so the violation is confirmed; the type says why (Fabio, 15/12/2026,
# confidence-0.3: «se l'host non è accessibile non è possibile fare un controllo automatizzato della trasparenza e
# quindi è una violazione»)
LINK_TEXT_OUTCOMES = frozenset({"invalid_link_host", "invalid_link_syntax"})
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
    if (r.get("outcome") or "") in LINK_TEXT_OUTCOMES:
        return "confirmed"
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


def split(t: dict) -> dict:
    """{"confirmed": n, "candidate": n} from a tally {level: n} (confidence-0.2): the two public figures."""
    return {fig: sum(int(t.get(lv) or 0) for lv in lvs) for fig, lvs in PUBLIC_FIGURES.items()}


def public_figure(lv: str) -> str:
    """Public figure of a level: "confirmed", "candidate" or "" (unknown: not a violation)."""
    return next((fig for fig, lvs in PUBLIC_FIGURES.items() if lv in lvs), "")
