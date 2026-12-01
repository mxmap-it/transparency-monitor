"""Which AT-map resources count towards an entity's AT verdict.

Decisions:
- decisions/albo-pretorio-2026-12-01.md (Fabio, 1/12/2026): the albo pretorio (legal notice board, art. 32
  l. 69/2009) may lawfully be closed to search-engine indexing, or be unreachable. An albo resource is still recorded
  and shown, but it never decides the entity's AT state (art. 9 d.lgs. 33/2013): only the AT section does
  («Conta solo AT, albo pretorio può non essere raggiungibile», Fabio, 1/12 evening).
- review R1.4 (docs/REVIEW-R1.4-2026-12.md): a platform error page (e.g. trasparenza-pa.net/error.html, where an
  expired PVL link lands) and a search-engine results URL pasted in the PVL are not AT sections at all.
- legacy .gov.it cleanup (Fabio, 1/12/2026): an internal or staging host (`.int.`, `-val`, `redazione-`, e.g.
  redazione-sito.int.guardiacostiera.gov.it) reached through a PVL link is not an AT section either.

How the albo is recognised (rule `albo-1`, 1/12/2026 evening, METODO «Albo pretorio»). Any of:
1. the most specific path segment that names either the albo or the transparency section names the albo: the
   segment holds the word «albo» as a token (`albo`, `albo-pretorio`, `dettaglio-albo-pretorio`, `12-albo-pretorio`,
   `albopretorio.aspx`, `albo-pretorio-online`) and does not also name the transparency section
   (`albo-pretorio-e-amministrazione-trasparente` is a landing page for both). So /web/trasparenza/dettaglio-albo-
   pretorio is the albo inside the AT tree, /albopretorio/ita/trasparenza_amministrativa.asp is the AT page inside
   the albo tree;
2. the page title recorded by the map (server or home fetch) names the albo pretorio and not the transparency
   section, e.g. «Albo Pretorio - Comune di Podenzana» served at albo.studiok.it/podenzana/trasparenza/: the
   vendor's albo product answers on a `/trasparenza/` path, so the URL alone cannot tell;
3. the host's first label is an albo name (`albo.`, `albo-…`, `albopretorio…`) and the path does not name the
   transparency section. With a transparency path the host alone is not enough: albo.comune.montelupo-fiorentino
   .fi.it/web/trasparenza/trasparenza is titled «Amministrazione Trasparente» and stays an AT section.
«Names the transparency section»: `trasparen…` (trasparenza, trasparente, AmministrazioneTrasparente) or the
decree itself (`DL33`, `dlgs33`, `d.lgs.33`, as in albo.ipav.it/PubblicazioneFTP/DL33/Pubblicazione.htm).
A name that only contains «albo» (Albosaggia, Pralboino, a school named «G. Albo») is never a match: tokens must
be equal to an albo word.
"""
from __future__ import annotations

import html
import re
from collections.abc import Iterable
from urllib.parse import unquote, urlsplit

ALBO_RULE_VERSION = "albo-1"
# words that name the albo pretorio when they are a whole token of a path segment or of the first host label
ALBO_TOKENS = frozenset({"albo", "albopretorio", "albopretorioonline", "albopretorionline", "alboonline",
                         "albonline"})
TOKEN_SPLIT = re.compile(r"[^a-z]+")
FILE_SUFFIX = re.compile(r"\.(html?|aspx?|php|jsp)$")
# trasparenza, trasparente, AmministrazioneTrasparente; DL33, dlgs33, d.lgs.33 (publications under d.lgs. 33/2013)
AT_WORD = re.compile(r"trasparen|d\.?\s?lgs\.?[\s_-]?33(?!\d)|(?<![a-z])dl[\s_-]?33(?!\d)", re.I)
ALBO_TITLE = re.compile(r"\balbo[\s_-]*(pretorio|on[\s_-]*line)\b", re.I)
ERROR_PAGE = re.compile(r"/(error|errore|404)\.html?$", re.I)
SEARCH_HOST = re.compile(r"(^|\.)(google\.[a-z.]+|bing\.com|duckduckgo\.com|search\.yahoo\.com)$", re.I)

# reasons; "albo_pretorio" keeps the resource on the page, the other three drop it from the map
ALBO = "albo_pretorio"
NOT_A_SECTION = ("error_page", "search_engine_url", "internal_host")


def _tokens(text: str) -> list[str]:
    return [t for t in TOKEN_SPLIT.split(text.lower()) if t]


def _segment_kind(segment: str) -> str:
    """"at" if the segment names the transparency section, "albo" if it names the albo, "" otherwise."""
    s = FILE_SUFFIX.sub("", unquote(segment).lower())
    if AT_WORD.search(s):
        return "at"
    return "albo" if any(t in ALBO_TOKENS for t in _tokens(s)) else ""


def albo_path(path: str) -> bool:
    """Rule 1: the most specific segment naming the albo or the transparency section names the albo."""
    kinds = [k for k in (_segment_kind(s) for s in (path or "").split("/") if s) if k]
    return bool(kinds) and kinds[-1] == "albo"


def albo_host(host: str) -> bool:
    """The first host label names the albo (rule 3): albo.x.it, albo-asl.x.com, albopretorioonline.x.it."""
    toks = _tokens((host or "").split(".")[0])
    return bool(toks) and toks[0] in ALBO_TOKENS


def albo_title(titles: Iterable[str]) -> bool:
    """The recorded page title names the albo pretorio and not the transparency section (rule 2)."""
    text = " ".join(html.unescape(t) for t in titles if t)
    return bool(ALBO_TITLE.search(text)) and not AT_WORD.search(text)


def page_titles(r: dict) -> list[str]:
    """Titles recorded by the AT map for a resource: server evidence (a remeasure overwrites it), then the client
    ladder and the home fetch. If any of them names the transparency section, albo_title() says no."""
    out = [(r.get("evidence") or {}).get("title") or ""]
    for cl in (r.get("clients") or []) + ((r.get("residential") or {}).get("clients") or []):
        out.append(cl.get("titolo") or cl.get("title") or "")
    return [t for t in dict.fromkeys(out) if t]


def resource_rule(url: str, titles: Iterable[str] = ()) -> str | None:
    """None for an ordinary AT resource, otherwise the reason it does not count towards the verdict.
    `titles`: page titles recorded for the resource (page_titles); without them only the URL decides."""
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
    if albo_path(path):
        return ALBO
    if albo_title(titles):
        return ALBO
    if albo_host(host) and not AT_WORD.search(unquote(path)):
        return ALBO
    return None


def rule_of(r: dict) -> str | None:
    """resource_rule for a stored AT-map resource, with its recorded page titles."""
    return resource_rule(r.get("url", ""), page_titles(r))


def counts_for_verdict(url: str, titles: Iterable[str] = ()) -> bool:
    return resource_rule(url, titles) is None


def apply_rules(resources: list[dict]) -> tuple[list[dict], list[dict]]:
    """(kept, excluded) for one entity's resources. Error pages and search-engine URLs leave the map
    (excluded: {resource_id, url, rule}); albo resources stay, flagged `rule: "albo_pretorio"`, and the
    verdict functions (indexability.entity_verdict/entity_summary) skip them. Input dicts are not modified."""
    kept, excluded = [], []
    for r in resources:
        why = rule_of(r) if r.get("kind") == "at_section" else None
        if why in NOT_A_SECTION:
            excluded.append({"resource_id": r.get("resource_id", ""), "url": r.get("url", ""), "rule": why})
        elif why == ALBO:
            kept.append(r | {"rule": ALBO})
        else:
            kept.append({k: v for k, v in r.items() if k != "rule"})
    return kept, excluded
