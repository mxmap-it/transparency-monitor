"""Test senza rete del livello 1 PVL (C2-C4): classificazione, intestazioni, campionamento, stabilità, regola 3 giorni."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.core import origins  # noqa: E402
from visibilita_pa.products.pvl import level1 as l1  # noqa: E402

U = "https://gare.example.it/bando/123"


def r(**kw):
    base = {"curl_rc": 0, "status": 200, "final_url": U, "redirects": 0, "bytes": 40_000, "title": "Bando di gara 123",
            "signatures": [], "has_password_field": False, "content_type": "text/html"}
    return base | kw


def test_classificazione():
    assert l1.classify(U, r())["outcome"] == "ok_reachable"
    assert l1.classify("", r())["outcome"] == "invalid_url"
    assert l1.classify("https://www.x.it:asst.it/b", r())["outcome"] == "invalid_url"
    assert "not_https" in l1.classify("http://gare.example.it/b/1", r())["signals"]
    assert l1.classify(U, r(curl_rc=6, status=None, error="Could not resolve host"))["outcome"] == "dns_error"
    assert l1.classify(U, r(curl_rc=28, status=None))["outcome"] == "timeout"
    assert l1.classify(U, r(status=503))["outcome"] == "http_5xx"
    assert l1.classify(U, r(status=404))["outcome"] == "http_not_found"
    assert l1.classify(U, r(status=401))["outcome"] == "login_required"
    assert l1.classify(U, r(status=429))["outcome"] == "rate_limited"
    assert l1.classify(U, r(status=403, signatures=["Cloudflare"]))["outcome"] == "waf_blocked"
    assert l1.classify(U, r(signatures=["CAPTCHA"]))["outcome"] == "captcha"
    assert l1.classify(U, r(title="Pagina non trovata"))["outcome"] == "soft_404"
    assert l1.classify(U, r(has_password_field=True, title="Accedi al portale"))["outcome"] == "login_required"
    assert l1.classify(U, r(bytes=120))["outcome"] == "empty_page"
    assert l1.classify(U, r(bytes=120, content_type="application/pdf"))["outcome"] == "ok_reachable"
    home = l1.classify(U, r(final_url="https://gare.example.it/"))
    assert home["outcome"] == "ok_reachable" and "redirect_to_home" in home["signals"]


def test_tls_con_rilettura():
    k = l1.classify(U, r(curl_rc=60, status=None, error="SSL certificate problem"), r(verify=False))
    assert k["outcome"] == "tls_invalid" and k["tls_content_readable"] is True
    k = l1.classify(U, r(curl_rc=60, status=None), r(curl_rc=7, status=None))
    assert k["outcome"] == "tls_invalid" and k["tls_content_readable"] is False


def test_ogni_esito_ha_una_caratteristica_e_le_reti_sono_esiti():
    assert l1.NETWORK_OUTCOMES <= set(l1.OUTCOMES)


def test_intestazioni_ultimo_blocco():
    out = (b"HTTP/1.1 301 Moved\r\nLocation: https://a/\r\n\r\n"
           b"HTTP/2 200\r\nContent-Type: text/html\r\nServer: nginx\r\n\r\n<html>ok</html>")
    h, body = l1._split_headers(out)
    assert h["content-type"] == "text/html" and "location" not in h and body == b"<html>ok</html>"


def test_campionamento_un_url_per_mese():
    rows = [{"url": f"https://big.example/g?id={i}", "model": "https://big.example/g?id={v}", "host": "big.example",
             "month": f"2024-{1 + i % 3:02d}", "cigs": 1} for i in range(30)]
    rows += [{"url": "https://small.example/a", "model": "m2", "host": "small.example", "month": "2024-01", "cigs": 1}]
    s = l1.choose_sample(rows, seed="s1", host_threshold=10)
    big = [x for x in s if x["host"] == "big.example"]
    assert {x["reason"].split(":")[0] for x in big} <= {"month", "model_minimum"}
    assert len([x for x in big if x["reason"].startswith("month")]) == 3   # 3 mesi coperti
    assert len(big) == 5                                                   # minimo 5 per modello
    assert any(x["reason"] == "full_host" for x in s if x["host"] == "small.example")
    assert s == l1.choose_sample(rows, seed="s1", host_threshold=10)       # ripetibile
    assert s != l1.choose_sample(rows, seed="s2", host_threshold=10)       # il seme conta


def test_stabilita():
    a = {"outcome": "ok_reachable", "final_url": U, "body_sha256": "x"}
    assert l1.stability(None, a) == ["first_measure"]
    assert l1.stability(a, dict(a)) == ["stable"]
    assert "final_url_changed" in l1.stability(a, a | {"final_url": U + "/x"})
    assert l1.stability(a, a | {"outcome": "http_not_found"})[0] == "outcome:ok_reachable->http_not_found"


def test_regola_tre_giorni_sui_link():
    s = [(1, "2026-11-05T08:00:00Z", "timeout", {}), (2, "2026-11-06T08:00:00Z", "dns_error", {}),
         (3, "2026-11-08T08:00:00Z", "timeout", {})]
    assert l1.final_outcome(s)["confirmation"] == "confirmed (3 days)"
    assert l1.final_outcome(s[:2])["confirmation"] == "ko_provisional (2/3 days)"
    s2 = [(1, "2026-11-05T08:00:00Z", "timeout", {}), (2, "2026-11-06T08:00:00Z", "ok_reachable", {})]
    f = l1.final_outcome(s2)
    assert f["outcome"] == "ok_reachable" and f["confirmation"].startswith("not_reproduced")
    assert l1.final_outcome([(1, "2026-11-05T08:00:00Z", "http_not_found", {})])["confirmation"] == ""


def test_origini():
    assert origins.by_id("server") is origins.SERVER
    t = origins.by_id("tor/3")
    assert t.kind == "tor" and "socks5h://3:x@127.0.0.1:9050" in t.curl_args
    assert origins.tor("a").curl_args != origins.tor("b").curl_args   # circuiti isolati per slot


def test_casi_della_prova_di_fumo():
    # portale pubblico con un riquadro di accesso: non è C2 (bandi-altoadige.it, 5/11)
    k = l1.classify(U, r(has_password_field=True, title="Provincia Autonoma di Bolzano"))
    assert k["outcome"] == "ok_reachable" and "login_form_present" in k["signals"]
    assert l1.classify("https://x.example/login", r(has_password_field=True, final_url="https://x.example/login",
                                                     title="Portale"))["outcome"] == "login_required"
    # meta refresh in una pagina piccola (sintel -> arca, 5/11): curl non lo segue, lo segue measure_one
    page = {"bytes": 311, "_text": '<meta http-equiv="refresh" content="0; URL=http://www.arca.regione.lombardia.it" />'}
    assert l1.meta_refresh_target(page, "https://www.sintel.regione.lombardia.it/") == "http://www.arca.regione.lombardia.it"
    assert l1.meta_refresh_target(page | {"bytes": 50_000}, "https://a/") == ""
    # uscita Tor che non riesce a connettersi: errore dell'origine, non del sito
    assert l1.classify(U, r(curl_rc=97, status=None, error="Can't complete SOCKS5 connection"))["outcome"] == "origin_error"


def test_ooni_decide_il_basso_livello():
    from visibilita_pa.core import ooni
    known = ooni.known_failures()
    assert set(ooni.OUTCOME_BY_FAILURE) <= known                      # only OONI's own strings
    assert set(ooni.OUTCOME_BY_FAILURE.values()) | {"network_other", "network_disagreement"} <= set(l1.OUTCOMES)
    meas = lambda f, op, code=None: {"test_name": "urlgetter", "probe_asn": "AS12876", "test_keys": {
        "failure": f, "failed_operation": op, "requests": [{"response": {"code": code}}] if code else []}}
    k = l1.classify(U, r(curl_rc=28, status=None))
    a = ooni.apply(k, ooni.summary(meas("connection_reset", "tls_handshake")), l1.NETWORK_OUTCOMES)
    assert a["outcome"] == "connection_closed" and a["curl_outcome"] == "timeout"
    assert a["ooni"]["ooni_failure"] == "connection_reset"            # verbatim
    a = ooni.apply(k, ooni.summary(meas("weird_new_error", "connect")), l1.NETWORK_OUTCOMES)
    assert a["outcome"] == "network_other" and a["ooni"]["ooni_failure"] == "weird_new_error"
    a = ooni.apply(k, ooni.summary(meas(None, None, 200)), l1.NETWORK_OUTCOMES)
    assert a["outcome"] == "network_disagreement" and l1.is_network_outcome(a["outcome"])
    soft = l1.classify(U, r(title="Pagina non trovata"))
    assert ooni.apply(soft, ooni.summary(meas(None, None, 200)), l1.NETWORK_OUTCOMES)["outcome"] == "soft_404"
    assert ooni.apply(k, ooni.summary({"tool_error": "x"}), l1.NETWORK_OUTCOMES)["outcome"] == "timeout"
