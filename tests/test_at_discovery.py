"""Test dell'imbuto di scoperta AT (at-discovery-0.1): funzioni pure senza rete e livelli L0-L4 su fixture HTML
servite da un server HTTP locale (tests/fixture/discovery: banner dei cookie, link nel piè di pagina, link con sola
immagine, link creato da JavaScript, gestore JS su un elemento non link, iframe della stessa origine e di altra
origine, menu a scomparsa, percorso noto senza link, falso «Trasparenza», CAPTCHA).
I test col browser girano solo dove Playwright ha Chromium (utente mxmap.it); L4 solo con Google Chrome e Xvfb."""
import re
import shutil
import sys
import threading
from datetime import datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.core import common  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.products.at import discovery as d  # noqa: E402

FIX = Path(__file__).parent / "fixture" / "discovery"
LANDING = (FIX / "amministrazione-trasparente" / "index.html").read_text(encoding="utf-8")


# --- funzioni pure -----------------------------------------------------------------------------------

def test_identifiers_in_english():
    for k in [*d.LEVELS, *d.ATTEMPT_OUTCOMES, *d.ENTITY_OUTCOMES, *d.LINK_KINDS, *(k for k, _ in d.SUBSECTIONS)]:
        assert re.fullmatch(r"[A-Za-z0-9_]+", k), k
    assert set(d.ENTITY_OUTCOMES) <= set(d.LABELS) and set(d.LEVELS) <= set(d.LABELS)
    assert set(d.LEVEL_METHOD) == set(d.LEVELS)


def test_validate_landing():
    v = d.validate_landing(LANDING, "https://www.comune.prova.it/amministrazione-trasparente/",
                           "https://www.comune.prova.it/")
    assert v["valid"] and "heading_and_subsections" in v["reasons"] and v["n_subsections"] >= 8
    # la home stessa non vale, anche se ha il menu della sezione
    v = d.validate_landing(LANDING, "https://www.comune.prova.it/", "https://comune.prova.it")
    assert not v["valid"] and v["is_home"]
    # pagina che parla di «trasparenza» ma non è la sezione
    fake = (FIX / "trasparenza-prezzi" / "index.html").read_text(encoding="utf-8")
    v = d.validate_landing(fake, "https://x.it/trasparenza-prezzi/", "https://x.it/")
    assert not v["valid"] and v["heading"]
    # menu di una home con parole generiche: non basta
    home = "<title>Comune</title><h1>Comune</h1><nav>Organizzazione Personale Bilanci Performance Provvedimenti</nav>"
    assert not d.validate_landing(home, "https://x.it/servizi", "https://x.it/")["valid"]
    # piattaforma AT nota con due sotto-sezioni
    plat = "<title>Portale</title><p>Disposizioni generali</p><p>Bandi di gara e contratti</p>"
    assert d.validate_landing(plat, "https://trasparenza-pa.net/?codcli=X", "https://x.it/")["valid"]


def test_captcha_kind():
    cap = (FIX / "captcha" / "index.html").read_text(encoding="utf-8")
    assert d.captcha_kind(cap, "Verifica di sicurezza") == "captcha"
    assert d.captcha_kind("<html><body>x</body></html>", "Just a moment...") == "js_challenge"
    # un reCAPTCHA nel modulo contatti di una pagina piena non è un muro
    full = "<div class='g-recaptcha'></div>" + "<p>testo lungo della home</p>" * 200
    assert d.captcha_kind(full, "Comune di Prova") == ""


def test_knowledge_and_sitemap():
    html = ('<script>var menu = {"items":[{"url":"\\/amministrazione-trasparente\\/"}]};</script>'
            '<div data-href="https://trasparenza-pa.net/?codcli=SG1234"></div>'
            '<a href="/privacy">Privacy</a>')
    c = d.knowledge_candidates(html, "https://www.comune.prova.it/")
    assert c[0] == ("https://trasparenza-pa.net/?codcli=SG1234", "platform_url")
    assert ("https://www.comune.prova.it/amministrazione-trasparente/", "script_url") in c
    xml = ("<urlset><url><loc>https://x.it/servizi/</loc></url>"
           "<url><loc>https://x.it/amministrazione-trasparente/bandi/</loc></url>"
           "<url><loc>https://x.it/amministrazione-trasparente/</loc></url></urlset>")
    at, ch = d.sitemap_candidates(xml)
    assert at[0] == "https://x.it/amministrazione-trasparente/" and ch == []
    idx = "<sitemapindex><sitemap><loc>https://x.it/page-sitemap.xml</loc></sitemap></sitemapindex>"
    assert d.sitemap_candidates(idx) == ([], ["https://x.it/page-sitemap.xml"])
    assert d.robots_sitemaps("User-agent: *\nSitemap: https://x.it/s.xml\n") == ["https://x.it/s.xml"]


def test_rank_and_classify():
    links = [{"href": "/privacy", "abs": "https://x.it/privacy", "text": "Privacy", "attr": "", "img_src": ""},
             {"href": "#", "abs": "https://x.it/#", "text": "Amministrazione trasparente", "attr": "", "img_src": "",
              "onclick": "go()", "tag": "a"},
             {"href": "/at/", "abs": "https://x.it/at/", "text": "", "attr": "", "img_src":
                 "banner amministrazione trasparente", "has_img": True}]
    r = d.rank_links(links)
    assert [t[2]["text"] for t in r][0] == "Amministrazione trasparente"
    assert d.classify_link(r[0][2], r[0][1]) == "js"
    assert d.classify_link(r[1][2], r[1][1]) == "image_filename"
    assert d.classify_link({"in_frame": True}, "testo del link") == "iframe"
    assert d.classify_link({"in_shadow": True, "abs": "https://x"}, "testo del link") == "shadow_dom"


def test_entity_outcome_and_levels():
    a = lambda lv, o, **k: {"level": lv, "outcome": o, "ts": "2026-12-01T10:00:00Z", **k}  # noqa: E731
    o = d.entity_outcome([a("L0", "not_found"), a("L1", "found_not_linked", at_url="u1"), a("L2", "found", at_url="u2")])
    assert o["outcome"] == "found_from_home" and o["level"] == "L2" and o["at_url"] == "u2"
    o = d.entity_outcome([a("L0", "not_found"), a("L1", "found_not_linked", at_url="u1"), a("L2", "not_found")])
    assert o["outcome"] == "found_not_linked" and o["level"] == "L1"
    o = d.entity_outcome([a("L0", "home_unreachable"), a("L2", "home_unreachable"), a("L4", "not_found")])
    assert o["outcome"] == "not_found_from_home"
    o = d.entity_outcome([a("L0", "home_unreachable"), a("L4", "captcha_challenge")])
    assert o["outcome"] == "captcha_challenge"
    o = d.entity_outcome([a("L0", "home_unreachable"), a("L4", "error")])
    assert o["outcome"] == "home_unreachable"
    # L1 non apre la home: il suo «non trovato» non basta per «non raggiungibile dalla home» (0.2)
    o = d.entity_outcome([a("L0", "home_unreachable"), a("L1", "not_found"), a("L2", "home_unreachable")])
    assert o["outcome"] == "home_unreachable"
    # vale l'ultimo tentativo di ogni livello
    o = d.entity_outcome([a("L0", "not_found"), {**a("L0", "home_unreachable"), "ts": "2026-12-01T11:00:00Z"}])
    assert o["outcome"] == "home_unreachable"
    assert d.parse_levels("L0-L4") == ["L0", "L1", "L2", "L3", "L4"] and d.parse_levels("L3,L0") == ["L0", "L3"]
    rome = ZoneInfo("Europe/Rome")
    assert d.in_night_window(datetime(2026, 12, 2, 3, 0, tzinfo=rome))
    assert not d.in_night_window(datetime(2026, 12, 2, 7, 0, tzinfo=rome))


def test_store_recipes(tmp_path):
    s = d.Store(tmp_path / "x.sqlite")
    base = {"entity_id": "E", "url": "https://x.it/", "egress": "datacenter", "ts": "2026-12-01T10:00:00Z"}
    s.attempt("r", base | {"level": "L1", "method_version": "m", "outcome": "found_not_linked", "at_url": "https://x.it/at/",
                           "link_kind": "known_path"})
    assert s.best_recipe("E")["home_reachable"] is False
    s.attempt("r", base | {"level": "L3", "method_version": "m", "outcome": "found", "at_url": "https://x.it/at/",
                           "link_kind": "js", "click_path": [{"action": "click"}]})
    r = s.best_recipe("E")
    assert r["home_reachable"] and r["level"] == "L3" and r["click_path"] == [{"action": "click"}]
    s.attempt("r", base | {"level": "L0", "method_version": "m", "outcome": "found", "at_url": "https://x.it/at/",
                           "link_kind": "text"})
    assert s.best_recipe("E")["level"] == "L0"


def test_pilot_fixes_0_2():
    """Difetti del pilota del 1/12 (at-discovery-0.2), casi ridotti all'osso."""
    # link e sezione in tedesco (Alto Adige, piattaforma GVCC); lettere accentate perse da una decodifica sbagliata
    assert d.link_score_de("Transparente Verwaltung", "") == (100, "testo del link (tedesco)")
    de = (FIX / "german" / "transparenz.html").read_text(encoding="utf-8")
    v = d.validate_landing(de, "https://x.it/transparenz", "https://x.it/")
    assert v["valid"] and v["heading"] and v["n_subsections"] >= 9
    v = d.validate_landing("<h1>Amministrazione trasparente</h1>Attivit� e procedimenti, Bilanci, Enti controllati",
                           "https://x.it/at", "https://x.it/")
    assert "attivita_procedimenti" in v["subsections"] and v["valid"]
    # il piano anticorruzione «…e della trasparenza» non è l'indice della sezione
    ptpct = ("<title>Piano triennale della prevenzione della corruzione e della trasparenza</title>"
             "<p>Disposizioni generali Personale Bilanci</p>")
    assert not d.validate_landing(ptpct, "https://x.it/ptpct/", "https://x.it/")["heading"]
    # sezione di un altro ente su un altro sito: serve la prova del titolare
    other = LANDING.replace("Comune di Prova", "Comitato Olimpico")
    fed = {"entity_id": "06369180150", "name": "Federazione Italiana Motonautica"}
    v = d.validate_landing(other, "https://www.coni.it/at/", "https://www.fimconi.it/", fed)
    assert v["reasons"] and not v["valid"] and v["owner"] == ""
    assert d.validate_landing(other + " motonautica", "https://www.coni.it/at/", "https://www.fimconi.it/",
                              fed)["owner"] == "name:motonautica"
    assert d.validate_landing(other, "https://trasparenza.fimconi.it/", "https://www.fimconi.it/", fed)["valid"]
    assert d.registrable_domain("www.comune.pontevico.bs.it") == "pontevico.bs.it"
    assert d.registrable_domain("icscernusco.edu.it") == "icscernusco.edu.it"
    # home segnaposto o vuota; muro CAPTCHA dichiarato anche in una pagina lunga
    assert d.home_condition("<title>x</title>This domain may be for sale", "x") == "placeholder_page"
    assert d.home_condition("<h1>AlmaLinux Test Page</h1>Test Page for the HTTP Server on AlmaLinux") == "placeholder_page"
    assert d.home_condition("<html><body>Errore connessione all'ente</body></html>") == "empty_page"
    assert d.home_condition("<div id=app></div><script src=/app.js></script>") == ""  # SPA: decide il browser
    wall = ("<p>Gentile Visitatore, ti preghiamo di risolvere il CAPTCHA</p><script src='https://captcha.bitninja.io/'>"
            "</script>" + "<li>Italiano English Deutsch</li>" * 200)
    assert d.captcha_kind(wall, "Visitor anti-robot validation") == "captcha"
    # iframe che possono contenere la sezione
    assert d.iframe_candidates('<iframe src="https://suite.sogiscuola.com/x/amministrazione_trasparente.php">'
                               '<iframe src="https://www.youtube.com/embed/x">', "https://x.it/") == \
        ["https://suite.sogiscuola.com/x/amministrazione_trasparente.php"]


def test_l5_reason():
    a = lambda lv, o, **k: {"level": lv, "outcome": o, "ts": "2026-12-01T10:00:00Z", **k}  # noqa: E731
    o = {"outcome": "home_unreachable"}
    assert d.l5_reason(o, [a("L0", "home_unreachable", detail={"home_access": "waf_blocked"})]) == \
        "home_unreachable:waf_blocked"
    assert d.l5_reason(o, [a("L0", "home_unreachable", detail={"home_access": "placeholder_page"})]) == ""
    assert d.l5_reason(o, [a("L0", "home_unreachable", detail={"home_access": "login_required"})]) == ""
    assert d.l5_reason({"outcome": "captcha_challenge"}, []) == "captcha_challenge"
    blocked = {"candidates": [{"url": "https://documentale.x.it/L190/", "score": 105, "access": "timeout"}]}
    assert d.l5_reason({"outcome": "not_found_from_home"}, [a("L0", "candidate_rejected", detail=blocked)]) == \
        "candidate_blocked:timeout"
    weak = {"candidates": [{"url": "https://x.it/news", "score": 55, "access": "timeout"}]}
    assert d.l5_reason({"outcome": "not_found_from_home"}, [a("L0", "candidate_rejected", detail=weak)]) == ""
    assert d.l5_reason({"outcome": "found_from_home"}, []) == ""


# --- livelli sulle fixture ---------------------------------------------------------------------------

class _Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):  # noqa: N802
        p = Path(self.directory) / self.path.split("?")[0].lstrip("/")
        if p.is_dir():
            p = p / "index.html"
        if p.suffix == ".html" and p.exists():
            body = p.read_text(encoding="utf-8").replace("{{PORT}}", str(self.server.server_address[1])).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if p.suffix == ".png":
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.end_headers()
            return
        self.send_error(404)


@pytest.fixture(scope="module")
def server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(_Handler, directory=str(FIX)))
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture()
def env(tmp_path, monkeypatch, local_site_allowed):
    monkeypatch.setattr(d, "WORK", tmp_path)
    monkeypatch.setattr(common, "ARCHIVE_DIR", tmp_path / "archivio")
    return d.Store(tmp_path / "discovery.sqlite")


def _ctx(env, server, case):
    return d.Ctx("test", {"entity_id": case, "home_url": f"{server}/{case}/"}, Pacer(interval=0, resolver=lambda h: "127.0.0.1"),
                 env)


def _chromium_ok() -> bool:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch(headless=True).close()
        return True
    except Exception:  # noqa: BLE001
        return False


@pytest.fixture(scope="module")
def pw():
    if not _chromium_ok():
        pytest.skip("Playwright Chromium non disponibile per questo utente")
    from playwright.sync_api import sync_playwright
    p = sync_playwright().start()
    yield p
    p.stop()


@pytest.mark.parametrize("case,kind", [("static_footer", "text"), ("image_link", "image_filename")])
def test_l0_static(env, server, case, kind):
    a = d.level0(_ctx(env, server, case))
    assert a["outcome"] == "found" and a["link_kind"] == kind
    assert a["at_url"].endswith("/amministrazione-trasparente/") and a["dom_sha256"]


def test_l0_second_hop_from_intermediate_page(env, server):
    a = d.level0(_ctx(env, server, "school_hop"))
    assert a["outcome"] == "found" and a["at_url"].endswith("/amministrazione-trasparente/")
    assert a["click_path"][-1].get("hop_from", "").endswith("/link-esterno/")


def test_l0_rejects_fake_then_l1_known_path(env, server):
    c = _ctx(env, server, "fake_link")
    a = d.level0(c)
    assert a["outcome"] == "candidate_rejected"
    a = d.level1(c)
    assert a["outcome"] == "found_not_linked" and a["link_kind"] == "known_path"
    assert c.known_urls and c.known_urls[0].endswith("/amministrazione-trasparente/")


def test_l0_iframe_landing_and_german(env, server):
    a = d.level0(_ctx(env, server, "iframe_landing"))
    assert a["outcome"] == "found" and a["at_url"].endswith("/iframe_landing/pagina.html")
    assert a["detail"]["validation"]["iframe_src"].endswith("/amministrazione-trasparente/?include=1")
    assert a["click_path"][-1]["action"] == "read_iframe"
    a = d.level0(_ctx(env, server, "german"))
    assert a["outcome"] == "found" and a["at_url"].endswith("/german/transparenz.html") and a["link_kind"] == "text"


def test_l0_misses_js(env, server):
    assert d.level0(_ctx(env, server, "js_only"))["outcome"] == "not_found"


@pytest.mark.parametrize("case,level,kind", [
    ("js_only", "L2", "text"), ("iframe_same", "L2", "iframe"), ("iframe_cross", "L3", "iframe"),
    ("onclick", "L3", "js"), ("banner", "L3", None), ("menu", "L3", "menu")])
def test_browser_levels(env, server, pw, case, level, kind):
    c = _ctx(env, server, case)
    a = d._browser_level(c, level, pw)
    assert a["outcome"] == "found", a.get("detail")
    assert a["at_url"].endswith("/amministrazione-trasparente/")
    assert a["screenshot"] and (env and (d.WORK / a["screenshot"]).exists())
    if kind:
        assert a["link_kind"] == kind
    if case == "banner":
        assert any(s.get("action") == "consent" for s in a["click_path"])
    if level == "L3" and case in ("iframe_cross", "onclick"):
        # al livello precedente non si trova: ogni livello aggiunge qualcosa
        assert d._browser_level(_ctx(env, server, case), "L2", pw)["outcome"] != "found"


def test_captcha_recorded(env, server, pw):
    a = d._browser_level(_ctx(env, server, "captcha"), "L2", pw)
    assert a["outcome"] == "captcha_challenge"


def test_funnel_stops_at_first_home_level(env, server, pw):
    c = _ctx(env, server, "js_only")
    get = lambda: pw  # noqa: E731
    out = d.funnel(c, ["L0", "L1", "L2", "L3", "L4"], get)
    assert [a["level"] for a in out][-1] == "L2"
    o = d.finish_entity(c, ["L0", "L1", "L2", "L3", "L4"], residential_planned=True)
    assert o["outcome"] == "found_from_home" and o["level"] == "L2"
    # replay: la ricetta L2 si rigioca per prima
    c2 = _ctx(env, server, "js_only")
    c2.hint = env.best_recipe("js_only")
    out = d.funnel(c2, ["L0", "L1", "L2", "L3", "L4"], get)
    assert [a["level"] for a in out] == ["L2"] and out[0]["outcome"] == "found"


def test_l4_stealth_chrome(env, server, pw):
    if not shutil.which("google-chrome") or not shutil.which("Xvfb"):
        pytest.skip("Google Chrome o Xvfb non installati")
    import random
    b = d.Browser(pw, "L4", random.Random(1))
    try:
        b.goto(f"{server}/static_footer/", Pacer(interval=0, resolver=lambda h: "127.0.0.1"))
        nav = b.page.evaluate("() => ({wd: navigator.webdriver, ua: navigator.userAgent, lang: navigator.language,"
                              " tz: Intl.DateTimeFormat().resolvedOptions().timeZone, plugins: navigator.plugins.length})")
    finally:
        b.close()
    assert not nav["wd"] and "Headless" not in nav["ua"] and nav["lang"].startswith("it")
    assert nav["tz"] == "Europe/Rome" and nav["plugins"] > 0
    a = d._browser_level(_ctx(env, server, "onclick"), "L4", pw)
    assert a["outcome"] == "found" and a["link_kind"] == "js" and "google-chrome" in a["detail"]["client"]


def test_make_real_data_discovery(tmp_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import json

    import make_real_data as mr
    (tmp_path / "a-outcomes.jsonl").write_text(
        json.dumps({"entity_id": "E1", "outcome": "not_found_from_home", "level": "", "updated": "2026-12-01T10:00:00Z",
                    "levels_tried": ["L0", "L1"], "l5_pending": True, "run": "a"}) + "\n", encoding="utf-8")
    (tmp_path / "b-outcomes.jsonl").write_text(
        json.dumps({"entity_id": "E1", "outcome": "found_from_home", "level": "L3", "updated": "2026-12-02T10:00:00Z",
                    "method_version": "at-discovery-0.1/L3-interaction-0.1", "link_kind": "js", "run": "b"}) + "\n",
        encoding="utf-8")
    disc = mr.load_discovery(tmp_path)
    assert disc["E1"]["level"] == "L3"  # vince il record più recente
    assert mr.load_discovery(tmp_path / "missing") == {}
    ents = [{"at": {"discovery": {k: disc["E1"].get(k) for k in mr.DISCOVERY_KEYS}}}, {"at": {}}]
    b = mr.discovery_block(disc, ents)
    assert b["entities"] == 1 and b["found_at_level"] == {"L3": 1} and b["method_version"] == "at-discovery-0.1"
