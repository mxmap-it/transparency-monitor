"""Test senza rete della scala di client (A3): kind, classify, run_ladder, coerenza col vocabolario AT."""
import contextlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.core import clients  # noqa: E402
from visibilita_pa.products.at import indexability as ix  # noqa: E402


def A(client, status=200, firme=None, errore="", titolo="pagina", byte=50000):
    a = clients.normalize(client, {"status": status, "firme": firme or [], "errore": errore,
                                   "titolo": titolo, "byte": byte})
    return a


def test_kind():
    assert A("bot")["kind"] == "ok" and A("bot")["accepted"]
    assert A("bot", None, errore="curl: (28) timeout")["kind"] == "network"
    assert A("bot", 401)["kind"] == "login"
    assert A("bot", 429)["kind"] == "rate"
    assert A("bot", 200, firme=["CAPTCHA"])["kind"] == "captcha"
    assert A("bot", 403)["kind"] == "waf"
    assert A("bot", 200, firme=["Cloudflare"])["kind"] == "waf"
    assert A("bot", 404)["kind"] == "http_error"
    # titolo di blocco con corpo piccolo: respinto anche con status 200
    a = A("bot", 200, titolo="Access Denied", byte=2000)
    assert a["kind"] == "waf" and not a["accepted"]


def test_classify():
    # bot accettato: nessun blocco attivo
    assert clients.classify([A("bot")]) == ""
    # bot respinto, UA browser passa: blocco sullo User-Agent
    assert clients.classify([A("bot", 403), A("browser_ua")]) == "blocked_waf_ua"
    # solo il browser vero passa: challenge
    assert clients.classify([A("bot", 403), A("browser_ua", 403), A("browser_headless")]) == "blocked_challenge"
    # nessuno passa, firme WAF: candidato blocco per IP (conferma da seconda origine)
    assert clients.classify([A("bot", 403), A("browser_ua", 403), A("browser_headless", 403)]) == "blocked_waf_ip"
    # CAPTCHA ovunque
    assert clients.classify([A("bot", 200, firme=["CAPTCHA"], byte=2000, titolo="verifica"),
                             A("browser_ua", 200, firme=["CAPTCHA"], byte=2000, titolo="verifica")]) == "blocked_challenge"
    assert clients.classify([A("bot", 401), A("browser_ua", 401)]) == "login_required"
    assert clients.classify([A("bot", 429), A("browser_ua", 429)]) == "rate_limited"
    # errori di rete per tutti: non è un blocco di client
    assert clients.classify([A("bot", None, errore="timeout"), A("browser_ua", None, errore="timeout")]) == "unreachable"
    assert clients.classify([]) == ""


def test_vocabolario():
    attivi = {"blocked_waf_ua", "blocked_challenge", "blocked_waf_ip", "login_required", "rate_limited"}
    assert attivi <= set(ix.VERDICTS) and attivi <= ix.ACTIVE_BLOCKS


class FakePacer:
    calls = 0

    @contextlib.contextmanager
    def __call__(self, host):
        FakePacer.calls += 1
        yield


def test_run_ladder(monkeypatch):
    seq = {"bot": A("bot", 403), "browser_ua": A("browser_ua", 403), "browser_headless": A("browser_headless")}
    monkeypatch.setattr(clients, "attempt", lambda c, u, pw=None, origin=None: seq[c])
    out = clients.run_ladder("https://x.it/at", FakePacer(), pw=object())
    assert [a["client"] for a in out] == ["bot", "browser_ua", "browser_headless"]
    assert clients.summary(out)["accepted_by"] == "browser_headless"
    # `first` già pagato: non si rifà il bot
    out = clients.run_ladder("https://x.it/at", FakePacer(), pw=object(), first=A("bot"))
    assert len(out) == 1 and out[0]["accepted"]
    # errore di rete: un solo gradino browser in più, poi stop
    seq2 = {"bot": A("bot", None, errore="timeout"), "browser_ua": A("browser_ua", None, errore="timeout"),
            "browser_headless": A("browser_headless", None, errore="timeout")}
    monkeypatch.setattr(clients, "attempt", lambda c, u, pw=None, origin=None: seq2[c])
    out = clients.run_ladder("https://x.it/at", FakePacer(), pw=object())
    assert len(out) == 2


def test_summary_serializzabile():
    import json
    s = clients.summary([A("bot", 403), A("browser_ua")])
    json.dumps(s)
    assert s["active_block"] == "blocked_waf_ua" and s["clients"][0]["kind"] == "waf"


def test_attempt_passes_origin(monkeypatch):
    """attempt() carries origin.curl_args to curl and origins.proxy_url to the headless rung."""
    from visibilita_pa.core import origins
    from visibilita_pa.core.probes import checks
    seen = {}
    monkeypatch.setattr(checks, "curl", lambda url, ua, **kw: seen.setdefault("curl", kw) or {"status": 200, "titolo": "x", "byte": 50000})
    monkeypatch.setattr(checks, "browser_playwright", lambda pw, url, **kw: seen.setdefault("pw", kw) or {"status": 200, "titolo": "x", "byte": 50000})
    o = origins.residential("fabio")
    clients.attempt("bot", "https://example.it/", origin=o)
    assert seen["curl"]["extra_args"] == ("--proxy", "socks5h://127.0.0.1:1080")
    clients.attempt("browser_headless", "https://example.it/", pw=object(), origin=o)
    assert seen["pw"]["proxy"] == "socks5://127.0.0.1:1080"
    # origin=None stays direct
    seen.clear()
    clients.attempt("bot", "https://example.it/")
    assert seen["curl"]["extra_args"] == ()


def test_proxy_url():
    from visibilita_pa.core import origins
    assert origins.proxy_url(origins.SERVER) is None
    assert origins.proxy_url(origins.residential("fabio")) == "socks5://127.0.0.1:1080"
    # Tor: scheme rewritten and slot credentials dropped (Chromium ignores SOCKS auth)
    assert origins.proxy_url(origins.tor("7")) == "socks5://127.0.0.1:9050"


def test_tls_kind_escalates_to_browser():
    """TLS failures are client-dependent: the ladder must reach the headless rung, and a browser
    pass after only-TLS rejections is NOT an active block but the tls_chain_incomplete defect."""
    tls = A("bot", None, errore="curl: (60) SSL certificate problem: unable to get local issuer certificate")
    assert tls["kind"] == "tls"
    seq = {"bot": tls, "browser_ua": A("browser_ua", None, errore="SSL certificate problem"),
           "browser_headless": A("browser_headless")}
    import pytest  # noqa: F401
    orig = clients.attempt
    try:
        clients.attempt = lambda c, u, pw=None, origin=None: seq[c]
        out = clients.run_ladder("https://x.it/at", FakePacer(), pw=object())
    finally:
        clients.attempt = orig
    assert [a["client"] for a in out] == ["bot", "browser_ua", "browser_headless"]
    s = clients.summary(out)
    assert s["accepted_by"] == "browser_headless"
    assert s["active_block"] == ""            # no block: the chain is the entity's defect
    assert s["tls_chain_incomplete"] is True
    # nobody passes, only TLS/network: tls_error, not unreachable
    seq2 = {k: A(k, None, errore="SSL connection timeout") for k in clients.LADDER[:3]}
    try:
        clients.attempt = lambda c, u, pw=None, origin=None: seq2[c]
        out2 = clients.run_ladder("https://x.it/at", FakePacer(), pw=object())
    finally:
        clients.attempt = orig
    assert clients.classify(out2) == "tls_error"
