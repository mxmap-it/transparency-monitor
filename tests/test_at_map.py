"""Test senza rete del metodo at-map-0.1: verdetti di indicizzabilità (catena), anomalie, accessibilità."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.products.at import indexability as ix  # noqa: E402
from visibilita_pa.products.at import map as atmap  # noqa: E402

ROBOTS_OPEN = "User-agent: *\nDisallow:\n"
ROBOTS_DENY_ALL = "User-agent: *\nDisallow: /\n"
ROBOTS_DENY_GOOGLE_AT = "User-agent: Googlebot\nDisallow: /amministrazione-trasparente\n"
ROBOTS_DENY_AI = "User-agent: GPTBot\nDisallow: /\nUser-agent: ClaudeBot\nDisallow: /\n"

K = dict(robots_home=ROBOTS_OPEN, home_link_path="/amministrazione-trasparente",
         robots_section=ROBOTS_OPEN, section_path="/", noindex_markers=[], active_block="",
         accessibility="ok_reachable", same_host=False)


def test_catena_robots():
    v = ix.indexability(**K)
    assert v["Googlebot"] == "indexable" and v["tutti (*)"] == "indexable"
    # la home nega ai motori il percorso del link: la sezione esterna aperta non basta
    v = ix.indexability(**K | {"robots_home": ROBOTS_DENY_GOOGLE_AT})
    assert v["Googlebot"] == "blocked_robots_home" and v["Bingbot"] == "indexable"
    # l'host della sezione nega a tutti
    v = ix.indexability(**K | {"robots_section": ROBOTS_DENY_ALL})
    assert v["Googlebot"] == "blocked_robots_section" and v["curl"] == "blocked_robots_section"
    # stesso host: il robots della home non si valuta due volte
    v = ix.indexability(**K | {"robots_home": ROBOTS_DENY_GOOGLE_AT, "same_host": True,
                               "section_path": "/altra-pagina"})
    assert v["Googlebot"] == "indexable"
    # robots mancanti (None): niente è negato (RFC 9309)
    v = ix.indexability(**K | {"robots_home": None, "robots_section": None})
    assert set(v.values()) == {"indexable"}


def test_identita_ai_e_motori():
    v = ix.indexability(**K | {"robots_section": ROBOTS_DENY_AI})
    assert v["GPTBot"] == "blocked_robots_section" and v["ClaudeBot"] == "blocked_robots_section"
    assert v["Googlebot"] == "indexable"
    assert ix.engines_blocked(v) == []                       # i crawler AI non sono violazione art. 9
    v2 = ix.indexability(**K | {"robots_section": ROBOTS_DENY_ALL})
    assert ix.engines_blocked(v2) == ["Bingbot", "Googlebot", "tutti (*)"]


def test_noindex_blocchi_attivi_e_rete():
    assert ix.indexability(**K | {"noindex_markers": ["X-Robots-Tag: noindex"]})["Googlebot"] == "blocked_noindex"
    assert ix.indexability(**K | {"active_block": "blocked_waf_ua"})["Googlebot"] == "blocked_waf_ua"
    assert ix.indexability(**K | {"accessibility": "timeout"})["Googlebot"] == "unreachable"
    assert ix.indexability(**K | {"accessibility": "tls_invalid"})["Googlebot"] == "tls_invalid"
    assert ix.indexability(**K | {"accessibility": "http_not_found"})["Googlebot"] == "not_decidable"
    # ordine: la rete vince sul robots (non si può dire «bloccata» di una pagina che non risponde)
    assert ix.indexability(**K | {"accessibility": "timeout", "robots_section": ROBOTS_DENY_ALL})["Googlebot"] == "unreachable"


def test_vocabolario_verdetti():
    assert set(ix.ACCESS_TO_VERDICT.values()) <= set(ix.VERDICTS)
    assert ix.ACTIVE_BLOCKS <= set(ix.VERDICTS)


def _sec(via, host="at.example.it", acc="ok_reachable", signals=None):
    return {"kind": "at_section", "host": host, "discovered_via": via, "accessibility": acc,
            "signals": signals or []}


def test_anomalie():
    assert ix.anomalies("", [_sec("home_link")]) == []
    # L.190 indicato ma nessuna sezione viva scoperta da lì
    assert "anac_l190_stale" in ix.anomalies("https://x.it/at", [_sec("home_link")])
    assert ix.anomalies("https://x.it/at", [_sec("anac_l190")]) == []
    # sezione trovata solo dai link PVL
    a = ix.anomalies("", [_sec("pvl_link")])
    assert "section_not_linked_from_home" in a
    # più sezioni vive su host diversi
    a = ix.anomalies("", [_sec("home_link"), _sec("pvl_link", host="trasparenza-pa.net")])
    assert "multiple_sections" in a
    assert "sources_disagree" in ix.anomalies("", [_sec("home_link", signals=["sources_disagree"])])


def test_link_at_immagine():
    # ancora con sola immagine: il nome file dell'img decide (caso consulentidellavoro.im.it, pilota),
    # ma il link è segnato NON accessibile: difformità da notificare (decisione di Fabio, 6/11 sera)
    from visibilita_pa.core.probes import locate
    html = ('<h4>Amministrazione Trasparente</h4>'
            '<a href="http://x.it/storico-articoli/389"><img src="/files/amministrazione-trasparente.png"></a>')
    link = locate.link_at(html, "https://y.it/")
    assert link and link["url"] == "http://x.it/storico-articoli/389"
    assert link["accessibile"] is False and "immagine" in link["motivo"]
    # con l'alt l'immagine è accessibile: nessuna difformità
    html2 = '<a href="http://x.it/at"><img src="/x.png" alt="Amministrazione trasparente"></a>'
    l2 = locate.link_at(html2, "https://y.it/")
    assert l2 and l2["accessibile"] is True
    # etichetta canonica vs no
    assert atmap.RX_LABEL_CANONICAL.search("Società Trasparente")
    assert atmap.RX_LABEL_CANONICAL.search("amministrazione  trasparente".replace("  ", " "))
    assert not atmap.RX_LABEL_CANONICAL.search("Trasparenza e merito")


def test_entity_summary():
    r_ok = _sec("home_link") | {"indexability": {"Googlebot": "indexable"}}
    r_ko = _sec("anac_l190", host="x.it") | {"indexability": {"Googlebot": "blocked_robots_section", "Bingbot": "blocked_robots_section"}}
    s = ix.entity_summary([r_ok, r_ko])
    assert s == {"sections": 2, "live": 2, "indexable_live": 1, "engines_blocked_live": 1,
                 "worst_googlebot": "blocked_robots_section", "any_indexable": True}
    assert ix.entity_summary([])["worst_googlebot"] == ""
    dead = _sec("home_link", acc="timeout") | {"indexability": {"Googlebot": "unreachable"}}
    assert ix.entity_summary([dead]) == {"sections": 1, "live": 0, "indexable_live": 0,
                                         "engines_blocked_live": 0, "worst_googlebot": "", "any_indexable": False}


def test_role_e_entity_verdict():
    prim = _sec("home_link") | {"indexability": {"Googlebot": "indexable", "tutti (*)": "indexable"}, "resource_id": "a", "url": "https://x.it/at"}
    sec_ko = _sec("pvl_link", host="trasparenza-pa.net") | {"indexability": {"Googlebot": "indexable", "tutti (*)": "blocked_robots_section"},
                                                            "resource_id": "b", "url": "https://trasparenza-pa.net/e"}
    assert ix.role(prim) == "primary" and ix.role(_sec("redirect")) == "primary"
    assert ix.role(sec_ko) == "secondary" and ix.role(_sec("anac_l190")) == "secondary"
    # regola di Fabio: UNA sezione viva bloccata ai motori = violazione, anche se la primaria è a posto
    v = ix.entity_verdict([prim, sec_ko])
    assert v["verdict"] == "violation_art9"
    assert v["blocked_sections"] == [{"resource_id": "b", "url": "https://trasparenza-pa.net/e", "role": "secondary",
                                      "discovered_via": "pvl_link", "engines_blocked": ["tutti (*)"], "googlebot": "indexable"}]
    assert ix.entity_verdict([prim])["verdict"] == "compliant_art9"
    assert ix.entity_verdict([_sec("home_link", acc="timeout")])["verdict"] == "no_live_section"
    assert ix.entity_verdict([])["verdict"] == "no_section_found"
    assert set(ix.ENTITY_VERDICTS) == {"compliant_art9", "violation_art9", "no_live_section", "no_section_found"}


def test_access_outcome():
    assert atmap.access_outcome({"codice_curl": 6, "status": None}) == "dns_error"
    assert atmap.access_outcome({"codice_curl": 28, "status": None}) == "timeout"
    assert atmap.access_outcome({"codice_curl": 60, "status": None}) == "tls_invalid"
    assert atmap.access_outcome({"codice_curl": 0, "status": 200, "firme": []}) == "ok_reachable"
    assert atmap.access_outcome({"codice_curl": 0, "status": 429}) == "rate_limited"
    assert atmap.access_outcome({"codice_curl": 0, "status": 403, "firme": ["Cloudflare"]}) == "waf_blocked"
    assert atmap.access_outcome({"codice_curl": 0, "status": 503}) == "http_5xx"
    assert atmap.access_outcome({"codice_curl": 0, "status": 404}) == "http_not_found"
    assert atmap.active_block({"firme": ["CAPTCHA"]}) == "blocked_challenge"
    assert atmap.active_block({"firme": ["Cloudflare"]}) == "blocked_waf_ua"
    assert atmap.active_block({"firme": []}) == ""


def test_residential_countercheck(monkeypatch):
    """blocked_waf_ip candidate + tunnel up: the ladder re-runs from the residential origin and
    the result carries origin_id and merge-semantics access_scope; no tunnel -> None (stays a
    candidate for the nightly queue)."""
    from visibilita_pa.core import clients, origins
    from visibilita_pa.products.at import map as atmap

    class P:  # pacer stub
        def __call__(self, host):
            import contextlib
            return contextlib.nullcontext()

    monkeypatch.setattr(origins, "first_residential_available", lambda: None)
    assert atmap.residential_countercheck("https://x.it/at", P()) is None

    monkeypatch.setattr(origins, "first_residential_available", lambda: origins.residential("fabio"))
    ok = clients.normalize("bot", {"status": 200, "titolo": "AT", "byte": 50000})
    seen = {}
    def fake_ladder(url, pacer, pw=None, clients=None, first=None, origin=None):
        seen["origin"] = origin
        return [ok]
    monkeypatch.setattr(atmap.clients, "run_ladder", fake_ladder)
    r = atmap.residential_countercheck("https://x.it/at", P())
    assert seen["origin"].id == "residential/fabio"
    assert r["access_scope"] == "datacenter_blocked" and r["accepted_by"] == "bot"

    rej = clients.normalize("bot", {"status": 403, "titolo": "denied", "byte": 1000})
    monkeypatch.setattr(atmap.clients, "run_ladder", lambda *a, **k: [rej])
    assert atmap.residential_countercheck("https://x.it/at", P())["access_scope"] == "blocked_everywhere"
