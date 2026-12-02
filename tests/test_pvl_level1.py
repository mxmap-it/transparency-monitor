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


# --- pvl-L1-0.4: link scritti male e forma del browser (W1-3) --------------------------------------------------

def test_malformed_links_are_invalid_url_whatever_the_response():
    for link in ("htps://www.aslto4.piemonte.it/", "http://www.comune di x.it/", "https://acquisirete/",
                 "http://https//www.tadino.it", ""):
        for resp in (r(), r(curl_rc=6, status=None), r(curl_rc=3, status=None, error="Malformed input")):
            k = l1.classify(link, resp)
            assert (k["outcome"], k["violation_type"]) == ("invalid_url", "invalid_link_malformed"), link
            assert k["malformed_kind"] in l1.MALFORMED_LABELS and l1.OUTCOMES[k["outcome"]] == "C2"
            assert k["detail"].startswith("link scritto male") and k["method_version"] == "pvl-L1-0.4"


def test_concatenated_link_counts_only_with_an_http_error():
    glued = "https://gare.example.it/garehttps://gare.example.it/gare-appalto"
    k = l1.classify(glued, r(status=404))
    assert (k["outcome"], k["malformed_kind"]) == ("invalid_url", "concatenated") and "HTTP 404" in k["detail"]
    ok = l1.classify(glued, r())
    assert ok["outcome"] == "ok_reachable" and "concatenated_url" in ok["signals"]
    to = l1.classify(glued, r(curl_rc=28, status=None))
    assert to["outcome"] == "timeout" and "concatenated_url" in to["signals"]  # rete: decide la controprova
    assert l1.classify(glued, r(status=403))["outcome"] == "http_4xx"           # accesso negato: non è il link
    assert l1.classify(glued, r(bytes=10))["outcome"] == "empty_page"           # boxxapps: vuota e poi raggiungibile


def test_curl_rejections():
    k = l1.classify(U, r(curl_rc=1, status=None, error='Protocol "htps" not supported or disabled in libcurl'))
    assert (k["outcome"], k["malformed_kind"]) == ("invalid_url", "scheme_invalid")
    spaces = "https://gare.example.it/codice/STS 002_2024-1"   # il browser lo apre: si rimisura nella sua forma
    k = l1.classify(spaces, r(curl_rc=3, status=None, error="URL rejected: Malformed input to a URL function"))
    assert k["outcome"] == "tool_error" and "forma del browser" in k["detail"]
    assert l1.classify(spaces, r(status=404))["outcome"] == "http_not_found"
    assert l1.classify(U, r(curl_rc=92, status=None, error="HTTP/2 stream 1"))["outcome"] == "tool_error"
    assert set(l1.MALFORMED_LABELS) == set(__import__("visibilita_pa.products.pvl.dedup", fromlist=["x"]).MALFORMED_KINDS)


class _Pacer:
    def __call__(self, host):
        import contextlib
        return contextlib.nullcontext()

    def backoff(self, host, s):
        pass


def test_measure_one_requests_the_browser_form_and_nothing_for_malformed(monkeypatch):
    calls = []
    monkeypatch.setattr(l1, "fetch", lambda url, origin, *a, **k: calls.append(url) or r(final_url=url))
    monkeypatch.setattr(l1.ooni, "available", lambda: False)
    m = l1.measure_one("htps://www.aslto4.piemonte.it/", origins.SERVER, _Pacer())
    assert calls == [] and m["outcome"] == "invalid_url" and m["malformed_kind"] == "scheme_invalid"
    m = l1.measure_one("https://gare.example.it/codice/STS 002", origins.SERVER, _Pacer())
    assert calls == ["https://gare.example.it/codice/STS%20002"] and m["outcome"] == "ok_reachable"
    assert m["fetch"]["fetch_url"] == "https://gare.example.it/codice/STS%20002"
    calls.clear()
    m = l1.measure_one(U, origins.SERVER, _Pacer())
    assert calls == [U] and "fetch_url" not in m["fetch"]            # stesso URL della prima misura


def test_fetch_turns_off_curl_globbing(monkeypatch):
    import subprocess
    seen = []

    def fake_run(args, **k):
        seen.append(args)
        return subprocess.CompletedProcess(args, 3, b"", b"")
    monkeypatch.setattr(l1.subprocess, "run", fake_run)
    l1.fetch("https://a.example.it/x?p[a]=1&q={b}", origins.SERVER)
    args = seen[0]
    assert "-g" in args and args[-1] == "https://a.example.it/x?p[a]=1&q={b}"   # «[ ]» e «{ }» non sono intervalli
    assert args[args.index("-A") + 1] == l1.UA_BROWSER                         # stesso UA della prima misura


def test_no_ooni_on_invalid_url(monkeypatch):
    monkeypatch.setattr(l1, "fetch", lambda url, origin, *a, **k: r(status=404, final_url=url))
    monkeypatch.setattr(l1.ooni, "available", lambda: True)
    monkeypatch.setattr(l1.ooni, "run", lambda url: (_ for _ in ()).throw(AssertionError("OONI non serve")))
    m = l1.measure_one("https://gare.example.it/garehttps://gare.example.it/x", origins.SERVER, _Pacer())
    assert m["outcome"] == "invalid_url" and m["malformed_kind"] == "concatenated"


def test_export_fields_only_appended():
    old = ["url_id", "url", "model", "host", "reason", "origin_id", "outcome", "characteristic", "confirmation",
           "ko_days", "detail", "signals", "status", "final_url", "redirects", "ip", "seconds", "bytes",
           "content_type", "body_sha256", "tls_content_readable", "curl_outcome", "ooni_failure",
           "ooni_failed_operation", "ooni_http_status", "ooni_measurement_sha256", "stability", "ts",
           "method_version", "tls_subtype"]
    assert l1.EXPORT_FIELDS[:len(old)] == old
    assert l1.EXPORT_FIELDS[len(old):] == ["malformed_kind", "violation_type", "fetch_url"]


def test_input_list_keeps_the_url_id_of_the_first_run(tmp_path, monkeypatch):
    monkeypatch.setattr(l1, "WORK", tmp_path)
    p = tmp_path / "in.csv"
    p.write_text("url_id,url,host,reason\nabc,https://gare.example.it/a b,gare.example.it,tool_error_remeasure\n"
                 f",{U},,http_second_pass\n", encoding="utf-8")
    c = l1.db("t")
    l1._load_input(c, str(p))
    got = dict(c.execute("SELECT url_id, reason FROM urls").fetchall())
    assert got == {"abc": "tool_error_remeasure", l1.url_id(U): "http_second_pass"}


def test_runner_dry_run_passes_previous(tmp_path):
    import os
    import subprocess
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, DRY_RUN="1", PVL_L1_WORK=str(tmp_path))
    out = subprocess.run(["bash", str(root / "scripts" / "pvl_level1.sh"), "2026-12-pvl", "2026-11-pvl"],
                         capture_output=True, text=True, env=env, check=True).stdout
    lines = [x for x in out.splitlines() if x.startswith("+ ")]
    assert lines[0].endswith("sample --run 2026-12-pvl --seed sizing-2026-11-05 --host-threshold 2000")
    full = subprocess.run(["bash", str(root / "scripts" / "pvl_level1.sh"), "2026-12-pvl", "2026-11-pvl"],
                          capture_output=True, text=True, env=env | {"HOST_THRESHOLD": "100000000"}, check=True).stdout
    assert "--host-threshold 100000000" in full  # giro di dicembre su tutti gli URL (D8 e)
    assert any(x.endswith("recheck --run 2026-12-pvl --origin server --parallel 128") for x in lines)
    assert lines[-1].endswith("export --run 2026-12-pvl --previous 2026-11-pvl")
    env |= {"INPUT": "lavoro/pvl-level1/2026-12-recheck.input.csv", "HTTP_SOURCE": "x.csv", "NETWORK_SOURCE": "n.csv"}
    out = subprocess.run(["bash", str(root / "scripts" / "pvl_level1.sh"), "2026-12-recheck", "2026-11-pvl"],
                         capture_output=True, text=True, env=env, check=True).stdout
    assert "--input lavoro/pvl-level1/2026-12-recheck.input.csv" in out and "sample" not in out
    assert "level1_review compare --run 2026-11-pvl --with 2026-12-recheck" in out
    assert "http-source --run 2026-11-pvl --with 2026-12-recheck --out x.csv" in out
    assert "network-source --run 2026-11-pvl --with 2026-12-recheck --out n.csv" in out
    assert not list(tmp_path.iterdir())                                       # a secco: nessun file
