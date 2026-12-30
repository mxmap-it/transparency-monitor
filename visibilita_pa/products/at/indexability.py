"""Indexability verdicts for AT resources (METODO «at-map-0.1», ROADMAP-AT A2). Pure functions.

The verdict is on the CHAIN, per identity (taxonomy.ROBOTS_IDENTITA): a section is indexable only if the
institutional host's robots.txt lets the identity reach the home path AND the section host's robots.txt
allows the section path AND the page carries no noindex AND no active block (WAF/challenge/login/rate
limit) AND the resource is reachable. The worst link wins. Engines (*, Googlebot, Bingbot) decide the
art. 9 violation; AI crawlers and plain automation identities are an indicator (SPECIFICA §5, C8).
"""
from __future__ import annotations

from visibilita_pa.core import robots
from visibilita_pa.core.taxonomy import MOTORI, ROBOTS_IDENTITA
from visibilita_pa.products.at import rules

METHOD = "at-map-0.2"

# verdict code (English, stable) -> Italian label for pages and PEC
VERDICTS = {
    "indexable": "indicizzabile",
    "blocked_robots_home": "bloccata dal robots.txt del sito istituzionale",
    "blocked_robots_section": "bloccata dal robots.txt dell'host della sezione",
    "blocked_noindex": "esclusa con noindex (meta o X-Robots-Tag)",
    "blocked_waf_ua": "respinta dal WAF per User-Agent",
    "blocked_waf_ip": "respinta dal WAF per IP/ASN",
    "blocked_challenge": "bloccata da challenge JavaScript",
    "login_required": "richiede autenticazione",
    "rate_limited": "limite di traffico",
    "unreachable": "irraggiungibile",
    "tls_invalid": "certificato non valido",
    "not_decidable": "non decidibile con i dati raccolti",
}
# accessibility outcome (level1-style) -> verdict, when the resource itself does not answer
ACCESS_TO_VERDICT = {
    "dns_error": "unreachable", "connect_error": "unreachable", "timeout": "unreachable",
    "connection_closed": "unreachable", "network_other": "unreachable", "network_disagreement": "unreachable",
    "http_5xx": "unreachable", "tls_invalid": "tls_invalid", "rate_limited": "rate_limited",
    "login_required": "login_required", "waf_blocked": "blocked_waf_ua", "captcha": "blocked_challenge",
}
ACTIVE_BLOCKS = {"blocked_waf_ua", "blocked_waf_ip", "blocked_challenge", "login_required", "rate_limited"}


def _path(url: str) -> str:
    from urllib.parse import urlsplit
    p = urlsplit(url or "")
    return (p.path or "/") + (f"?{p.query}" if p.query else "")


def robots_denies(robots_text: str | None, path: str, identity: str) -> bool | None:
    """None = robots.txt missing/unreadable (nothing is denied, RFC 9309); True/False otherwise."""
    if robots_text is None:
        return None
    g = robots.analizza(robots_text)
    return not robots.consentito(g, ROBOTS_IDENTITA[identity], path or "/")[0]


def verdict(identity: str, *, robots_home: str | None, home_link_path: str, robots_section: str | None,
            section_path: str, noindex_markers: list[str], active_block: str = "",
            accessibility: str = "ok_reachable", same_host: bool = False) -> str:
    """One identity, one resource. Inputs may be partial: missing pieces -> not_decidable only when nothing
    else already decides. Order: reachability, chain robots (home then section), noindex, active blocks."""
    if accessibility in ACCESS_TO_VERDICT:
        return ACCESS_TO_VERDICT[accessibility]
    if accessibility not in ("ok_reachable", "", None):
        return "not_decidable"
    if not same_host and robots_denies(robots_home, home_link_path, identity):
        return "blocked_robots_home"
    if robots_denies(robots_section, section_path, identity):
        return "blocked_robots_section"
    if noindex_markers:
        return "blocked_noindex"
    if active_block:
        return active_block if active_block in ACTIVE_BLOCKS else "not_decidable"
    if robots_home is None and robots_section is None and same_host is False:
        # both robots unreadable: indexable by default per RFC 9309, but say we could not read them
        return "indexable"
    return "indexable"


def indexability(**kw) -> dict[str, str]:
    """Verdict for every identity. kw = the arguments of verdict() except identity."""
    return {i: verdict(i, **kw) for i in ROBOTS_IDENTITA}


def engines_blocked(verdicts: dict[str, str]) -> list[str]:
    """Engine identities whose verdict is not indexable: the art. 9 case (violation when confirmed)."""
    return sorted(i for i in MOTORI if verdicts.get(i) and verdicts[i] != "indexable")


def role(resource: dict) -> str:
    """Section role (METODO at-map-0.2): `primary` = reachable from the institutional site (home_link,
    rendered DOM included, or a redirect that originated there); every other live route is `secondary`.
    discovered_via stays alongside: role + route typify the section."""
    if resource.get("kind") != "at_section":
        return ""
    return "primary" if resource.get("discovered_via") in ("home_link", "redirect") else "secondary"


# entity verdict codes (English, stable) -> Italian label
ENTITY_VERDICTS = {
    "compliant_art9": "tutte le sezioni vive sono indicizzabili dai motori",
    "violation_art9": "almeno una sezione viva non è indicizzabile dai motori",
    "no_live_section": "nessuna sezione viva (giudizio rinviato ai casi di accessibilità)",
    "no_section_found": "nessuna sezione trovata",
}


def entity_verdict(resources: list[dict]) -> dict:
    """Aggregated per-entity verdict (Fabio's rule, 6/11/2026): if even one live section is not
    indexable by the engine identities, the entity violates art. 9. Every blocked section is listed
    and validated individually, with its role and discovery route.
    rules.py: error pages and search-engine URLs are not sections; albo pretorio sections are listed in
    `albo_sections` but never count (decisions/albo-pretorio-2026-12-01.md)."""
    sections = _counted_sections(resources)
    live = [r for r in sections if (r.get("accessibility") or "") == "ok_reachable"]
    blocked = [r for r in live if engines_blocked(r.get("indexability") or {})]
    verdict = ("no_section_found" if not sections else "no_live_section" if not live else
               "violation_art9" if blocked else "compliant_art9")
    albo = [r for r in resources if r.get("kind") == "at_section" and rules.rule_of(r) == rules.ALBO]
    return {"verdict": verdict, "label": ENTITY_VERDICTS[verdict],
            "blocked_sections": [_brief(r) for r in blocked],
            "albo_sections": [_brief(r) | {"accessibility": r.get("accessibility", ""), "rule": rules.ALBO}
                              for r in albo]}


def _brief(r: dict) -> dict:
    return {"resource_id": r.get("resource_id", ""), "url": r.get("url", ""),
            "role": role(r), "discovered_via": r.get("discovered_via", ""),
            "engines_blocked": engines_blocked(r.get("indexability") or {}),
            "googlebot": (r.get("indexability") or {}).get("Googlebot", "")}


def _counted_sections(resources: list[dict]) -> list[dict]:
    """AT sections that count towards the entity verdict (rules.rule_of: URL and recorded page titles)."""
    return [r for r in resources if r.get("kind") == "at_section" and rules.rule_of(r) is None]


def entity_summary(resources: list[dict]) -> dict:
    """Descriptive per-entity aggregate (A2): counts beside the verdict, never a substitute for it.
    Same perimeter as entity_verdict (rules.py); `albo` counts the albo pretorio sections set aside."""
    sections = _counted_sections(resources)
    albo = sum(1 for r in resources if r.get("kind") == "at_section" and rules.rule_of(r) == rules.ALBO)
    live = [r for r in sections if (r.get("accessibility") or "") == "ok_reachable"]
    def gb(r):
        return (r.get("indexability") or {}).get("Googlebot", "")
    return {"sections": len(sections), "live": len(live),
            "indexable_live": sum(1 for r in live if gb(r) == "indexable"),
            "engines_blocked_live": sum(1 for r in live if ix_blocked(r)),
            "worst_googlebot": next((gb(r) for r in live if gb(r) != "indexable"), "indexable" if live else ""),
            "any_indexable": any(gb(r) == "indexable" for r in live), "albo": albo}


def ix_blocked(r: dict) -> bool:
    return bool(engines_blocked(r.get("indexability") or {}))


def anomalies(l190_url: str, resources: list[dict]) -> list[str]:
    """Entity-level anomaly conditions (METODO at-map-0.1). resources: at_map 0.2 resource dicts."""
    out = []
    sections = [r for r in resources if r.get("kind") == "at_section"]
    live = [r for r in sections if (r.get("accessibility") or "ok_reachable") == "ok_reachable"]
    vias = {r.get("discovered_via") for r in sections}
    # `also_via`: vie scartate come doppioni della stessa sezione (map.py), es. l'URL L.190 uguale al link della home
    if l190_url and sections and not any("anac_l190" in (r.get("discovered_via"), *(r.get("also_via") or []))
                                         for r in live):
        out.append("anac_l190_stale")
    if live and all(r.get("discovered_via") in ("pvl_link", "known_url") for r in live):
        out.append("section_not_linked_from_home")
    if len({r.get("host") for r in live}) > 1:
        out.append("multiple_sections")
    if "sources_disagree" in {s for r in resources for s in (r.get("signals") or [])}:
        out.append("sources_disagree")
    assert vias <= {"home_link", "internal_search", "anac_l190", "pvl_link", "redirect", "manual", "known_url", None}
    return out
