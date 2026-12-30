"""A redirect of the site that ends on an internal address: the answer is dropped and nothing is archived."""
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from visibilita_pa.core.probes import checks
from visibilita_pa.products.pvl import level2 as l2


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/start":
            self.send_response(302)
            self.send_header("Location", "/internal")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body = b"%PDF-1.4 internal service"
        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture
def url():
    s = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}/start"
    s.shutdown()


class Pacer:
    def key_for(self, host):
        return "8.8.8.8" if host != "127.0.0.1" else host

    def __call__(self, host):
        import contextlib
        return contextlib.nullcontext()


def test_redirect_to_internal_address_is_dropped(url, tmp_path, monkeypatch):
    stored = []
    monkeypatch.setattr(checks, "store_blob", lambda b: stored.append(b) or "x")
    monkeypatch.setattr(l2, "store_blob", lambda b: stored.append(b) or "x")
    monkeypatch.setattr(l2, "public_target", lambda *a: True)  # the first URL is public, the redirect is not
    page = l2.fetch_page(url, Pacer(), l2.Busy())
    assert (page["outcome"], page["error"], page["_html"]) == ("page_error", "non_public_target", "")
    spool = tmp_path / "doc"
    rec, path = l2.fetch_document(url, Pacer(), l2.Busy(), spool)
    assert rec["failure"] == "non_public_target" and path is None and not spool.exists()
    assert stored == []


def test_non_public_addresses():
    for ip in ("127.0.0.1", "10.1.2.3", "192.168.1.1", "169.254.169.254", "::1", "::ffff:127.0.0.1", "[fd00::1]"):
        assert checks.ip_non_pubblico(ip), ip
    for ip in ("8.8.8.8", "2001:4860:4860::8888", ""):
        assert not checks.ip_non_pubblico(ip), ip
