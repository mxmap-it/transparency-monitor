"""Which AT-map resources count towards an entity's AT verdict.

Decisions:
- decisions/albo-pretorio-2026-12-01.md (Fabio, 1/12/2026): the albo pretorio (legal notice board, art. 32
  l. 69/2009) may lawfully be closed to search-engine indexing. An albo resource is still recorded and shown,
  but it never makes the entity non-compliant with art. 9 d.lgs. 33/2013.
- review R1.4 (docs/REVIEW-R1.4-2026-12.md): a platform error page (e.g. trasparenza-pa.net/error.html, where an
  expired PVL link lands) and a search-engine results URL pasted in the PVL are not AT sections at all.
- legacy .gov.it cleanup (Fabio, 1/12/2026): an internal or staging host (`.int.`, `-val`, `redazione-`, e.g.
  redazione-sito.int.guardiacostiera.gov.it) reached through a PVL link is not an AT section either.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

ALBO_SEGMENT = re.compile(r"^(albo[-_ ]?pretorio|albopretorio|albo[-_ ]?on[-_ ]?line|albo)$", re.I)
ERROR_PAGE = re.compile(r"/(error|errore|404)\.html?$", re.I)
SEARCH_HOST = re.compile(r"(^|\.)(google\.[a-z.]+|bing\.com|duckduckgo\.com|search\.yahoo\.com)$", re.I)

# reasons; "albo_pretorio" keeps the resource on the page, the other two drop it from the map
ALBO = "albo_pretorio"
NOT_A_SECTION = ("error_page", "search_engine_url", "internal_host")


def resource_rule(url: str) -> str | None:
    """None for an ordinary AT resource, otherwise the reason it does not count towards the verdict."""
    try:
        p = urlsplit(url or "")
    except ValueError:
        return None
    host, path = (p.hostname or "").lower(), p.path or "/"
    if SEARCH_HOST.search(host) and (path.startswith("/search") or "q=" in (p.query or "")):
        return "search_engine_url"
    if ERROR_PAGE.search(path):
        return "error_page"
    from visibilita_pa.registry.legacy_govit import internal_host
    if internal_host(host):
        return "internal_host"
    segments = [s for s in path.split("/") if s]
    if any(ALBO_SEGMENT.match(s) for s in segments):
        return ALBO
    return None


def counts_for_verdict(url: str) -> bool:
    return resource_rule(url) is None


def apply_rules(resources: list[dict]) -> tuple[list[dict], list[dict]]:
    """(kept, excluded) for one entity's resources. Error pages and search-engine URLs leave the map
    (excluded: {resource_id, url, rule}); albo resources stay, flagged `rule: "albo_pretorio"`, and the
    verdict functions (indexability.entity_verdict/entity_summary) skip them. Input dicts are not modified."""
    kept, excluded = [], []
    for r in resources:
        why = resource_rule(r.get("url", "")) if r.get("kind") == "at_section" else None
        if why in NOT_A_SECTION:
            excluded.append({"resource_id": r.get("resource_id", ""), "url": r.get("url", ""), "rule": why})
        elif why == ALBO:
            kept.append(r | {"rule": ALBO})
        else:
            kept.append({k: v for k, v in r.items() if k != "rule"})
    return kept, excluded
