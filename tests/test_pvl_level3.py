"""PVL livello 3 (pvl-L3-0.1, W1-6): indicatore C8 per URL dalla catena robots.txt e dal corpo del livello 2."""
from __future__ import annotations

import re

from visibilita_pa.products.pvl import level3 as l3

ROBOTS_ALL = "User-agent: *\nAllow: /\n"
ROBOTS_GARE = "User-agent: *\nDisallow: /gare/\n"
ROBOTS_AI = "User-agent: GPTBot\nDisallow: /\n\nUser-agent: CCBot\nDisallow: /\n\nUser-agent: *\nAllow: /\n"


def rec(state="robots_ok", text=None):
    return {"state": state, "text": text}


def test_identifiers_in_english():
    for k in [*l3.C8_VALUES, *l3.EXPORT_FIELDS, l3.ROBOTS_OK, l3.ROBOTS_ABSENT, l3.ROBOTS_UNREACHABLE, l3.ROBOTS_SKIPPED]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k


def test_origin_and_path():
    assert l3.origin_of("HTTPS://Gare.Example.it:8443/a?b=1") == "https://gare.example.it:8443"
    assert l3.path_of("https://gare.example.it/a/b?x=1") == "/a/b?x=1"
    assert l3.path_of("https://gare.example.it") == "/"


def test_robots_state_like_the_at_map():
    assert l3.robots_state(200, "") == l3.ROBOTS_OK
    assert l3.robots_state(404, None) == l3.ROBOTS_ABSENT
    assert l3.robots_state(503, None) == l3.ROBOTS_UNREACHABLE
    assert l3.robots_state(429, None) == l3.ROBOTS_UNREACHABLE
    assert l3.robots_state(None, None) == l3.ROBOTS_UNREACHABLE


def test_indicator_values():
    ok = [(rec(text=ROBOTS_ALL), "/gare/1")]
    assert l3.indicator("page_ok", ok, [])["c8"] == "indexable"
    r = l3.indicator("page_ok", [(rec(text=ROBOTS_GARE), "/gare/1")], [])
    assert r["c8"] == "blocked_robots" and "Googlebot" in r["engines_denied"]
    assert l3.indicator("page_ok", ok, ['<meta name="robots" content="noindex">'])["c8"] == "blocked_noindex"
    assert l3.indicator("page_ok", [(rec(l3.ROBOTS_UNREACHABLE), "/gare/1")], [])["c8"] == "robots_unreachable"
    assert l3.indicator("page_ok", [(rec(l3.ROBOTS_ABSENT), "/gare/1")], [])["c8"] == "indexable"
    assert l3.indicator("page_ok", [(rec(l3.ROBOTS_SKIPPED), "/gare/1")], [])["c8"] == "not_decidable"
    assert l3.indicator("page_error", ok, [])["c8"] == "not_decidable"


def test_indicator_chain_worst_link_wins():
    chain = [(rec(text=ROBOTS_ALL), "/link/1"), (rec(text=ROBOTS_GARE), "/gare/9")]
    assert l3.indicator("page_ok", chain, [])["c8"] == "blocked_robots"
    chain = [(rec(text=ROBOTS_GARE), "/link/1"), (rec(text=ROBOTS_ALL), "/gare/9")]
    assert l3.indicator("page_ok", chain, [])["c8"] == "indexable"


def test_ai_crawlers_are_a_separate_indicator():
    r = l3.indicator("page_ok", [(rec(text=ROBOTS_AI), "/gare/1")], [])
    assert r["c8"] == "indexable" and r["ai_blocked"] == ["CCBot", "GPTBot"]


ROBOTS_MAGGIOLI = ("User-agent: *\nDisallow: /\n\nUser-agent: googlebot\nUser-agent: bingbot\nDisallow: /\n"
                   "Allow: /PortaleAppalti/it/procedure/codice/*\n")


def test_generic_only_denial_is_its_own_value():
    """Maggioli PortaleAppalti (campione 2026-12-sample): «*» escluso, Googlebot e Bingbot ammessi sulla pagina della
    procedura. Non è «blocked_robots» (i due motori la leggono), ma non è nemmeno «indexable» senza dirlo."""
    r = l3.indicator("page_ok", [(rec(text=ROBOTS_MAGGIOLI), "/PortaleAppalti/it/procedure/codice/G02878")], [])
    assert r["c8"] == "blocked_robots_generic" and r["engines_denied"] == ["tutti (*)"]
    r = l3.indicator("page_ok", [(rec(text=ROBOTS_MAGGIOLI), "/PortaleAppalti/it/homepage.wp")], [])
    assert r["c8"] == "blocked_robots" and "Googlebot" in r["engines_denied"]
    # noindex prevale sull'esclusione del solo gruppo «*»
    r = l3.indicator("page_ok", [(rec(text=ROBOTS_MAGGIOLI), "/PortaleAppalti/it/procedure/codice/G1")], ["noindex"])
    assert r["c8"] == "blocked_noindex"
