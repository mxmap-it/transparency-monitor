"""Nessun programma tiene la risposta di un indirizzo interno (core/netguard.py): redirect veri verso un server locale."""
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from visibilita_pa.core import netguard, origins
from visibilita_pa.core.probes import basic, checks, extended
from visibilita_pa.products.at import map as atmap
from visibilita_pa.products.foia import fetch as foia
from visibilita_pa.products.pvl import level1

SECRET = b"<html><title>servizio interno</title>" + b"x" * 2000 + b"</html>"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.seen.append(self.path)
        if self.path == "/start":
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.2:{self.server.internal}/internal")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(SECRET)))
        self.end_headers()
        self.wfile.write(SECRET)

    def log_message(self, *a):
        pass


@pytest.fixture
def site(monkeypatch):
    """127.0.0.1 fa la parte del sito pubblico, 127.0.0.2 quella del servizio interno."""
    monkeypatch.setattr(netguard, "AMMESSI", {"127.0.0.1"})
    s, inner = HTTPServer(("127.0.0.1", 0), Handler), HTTPServer(("127.0.0.2", 0), Handler)
    s.seen = inner.seen = []
    s.internal = inner.server_port
    for x in (s, inner):
        threading.Thread(target=x.serve_forever, daemon=True).start()
    yield s, f"http://127.0.0.1:{s.server_port}/start"
    s.shutdown()
    inner.shutdown()


@pytest.fixture
def stored(monkeypatch):
    out = []
    for m in (checks, extended, foia, basic):
        monkeypatch.setattr(m, "store_blob", lambda b: out.append(b) or "x")
    return out


def test_curl_based_programs_drop_the_answer(site, stored):
    _, url = site
    r = checks.curl(url, "ua")
    assert (r["errore"], r["status"], r["_html"], r["traccia_sha256"]) == (netguard.NON_PUBLIC, None, "", "")
    assert atmap.access_outcome(r) == "connect_error"
    r = level1.fetch(url, origins.SERVER)
    assert (r["error"], r["status"], r["_text"], r["body_sha256"]) == (netguard.NON_PUBLIC, None, "", "")
    assert level1.classify("https://www.example.it/bando", r)["outcome"] == "connect_error"
    r = foia.curl_file(url, "ua", 10_000_000)
    assert (r["errore"], r["_data"]) == (netguard.NON_PUBLIC, b"")
    r = extended.tentativo_curl(url, [])
    assert (r["errore"], r["status"]) == (netguard.NON_PUBLIC, None) and "primi_kb" not in r
    assert not [b for b in stored if b"servizio interno" in b]


def test_requests_stop_before_the_internal_address(site, stored):
    s, url = site
    from contextlib import nullcontext
    r = basic.richiesta(netguard.sessione(), lambda h: nullcontext(), url, "ua")
    assert r["status"] is None and netguard.NON_PUBLIC in r["errore"] and r["corpo"] == b""
    r = extended.tentativo_http(url, "ua", [])
    assert netguard.NON_PUBLIC in r["errore"]
    assert s.seen == ["/start", "/start"]


def test_public_site_is_read_as_before(site, stored):
    s, _ = site
    url = f"http://127.0.0.1:{s.server_port}/page"
    assert checks.curl(url, "ua")["titolo"] == "servizio interno"
    assert level1.fetch(url, origins.SERVER)["status"] == 200
    assert foia.curl_file(url, "ua", 10_000_000)["_data"] == SECRET
    assert extended.tentativo_curl(url, [])["status"] == 200
    assert extended.tentativo_http(url, "ua", [])["status"] == 200


def test_with_a_proxy_the_final_name_decides():
    proxy = ("--proxy", "socks5h://127.0.0.1:1080")
    assert netguard.risposta_interna("127.0.0.1", "http://192.168.1.1/", proxy)  # apparecchio della rete di casa
    assert not netguard.risposta_interna("127.0.0.1", "https://8.8.8.8/", proxy)  # l'indirizzo è quello del proxy
    assert netguard.risposta_interna("127.0.0.1", "https://8.8.8.8/")


def test_internal_names():
    for u in ("http://localhost/", "http://127.1/", "http://2130706433/", "http://[::1]/", "http://10.0.0.1:8080/x"):
        assert netguard.url_interno(u), u
    for u in ("", "about:blank", "chrome-error://chromewebdata/", "https://8.8.8.8/", "https://nessuno.invalid/", "http://[x/"):
        assert not netguard.url_interno(u), u


def test_other_schemes_are_never_read(tmp_path, stored):
    f = tmp_path / "secret.html"
    f.write_bytes(SECRET)
    for body in (checks.curl(f.as_uri(), "ua")["_html"], level1.fetch(f.as_uri(), origins.SERVER)["_text"],
                 foia.curl_file(f.as_uri(), "ua", 10_000_000)["_data"]):
        assert not body


def test_browser_page_on_internal_address(site, stored):
    pw = pytest.importorskip("playwright.sync_api")
    _, url = site
    with pw.sync_playwright() as p:
        try:
            p.chromium.launch(headless=True).close()
        except Exception as exc:  # noqa: BLE001
            pytest.skip(f"chromium: {exc}"[:80])
        r = checks.browser_playwright(p, url)
    assert netguard.NON_PUBLIC in r["errore"] and "_html" not in r and stored == []
