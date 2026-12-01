"""Pipeline dell'accesso civico (visibilita_pa/products/foia/crawl.py e fetch.py): replay, limiti, blocchi, errori,
partenza, secondo livello, registro, giri. Nessuna rete esterna: le pagine «vive» vengono da un server HTTP locale
(127.0.0.1) letto con il vero `checks.curl`, così il replay si confronta con tracce curl reali."""
import http.server
import json
import re
import sqlite3
import threading
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from visibilita_pa.core import common
from visibilita_pa.core.probes import checks
from visibilita_pa.products.foia import crawl as C, fetch as F, rules as R

T0 = datetime(2026, 12, 2, 10, 0, 0, tzinfo=timezone.utc)

AT = """<html><body><h1>Amministrazione trasparente</h1><ul>
<li><a href="/trasparenza/altri-contenuti">Altri contenuti</a></li></ul></body></html>"""
OTHER = """<html><body><h1>Altri contenuti</h1><ul>
<li><a href="/trasparenza/altri-contenuti/accesso-civico">Accesso civico</a></li></ul></body></html>"""
ACCESS = """<html><body><main><h1>Accesso civico</h1>
<p>L'istanza di accesso civico generalizzato va presentata all'Ufficio Relazioni con il Pubblico,
PEC: <a href="mailto:protocollo@pec.comune.esempio.it">protocollo@pec.comune.esempio.it</a>.</p>
<p><a href="/trasparenza/registro-degli-accessi">Registro degli accessi</a></p></main></body></html>"""
REGISTER = """<html><body><main><h1>Registro degli accessi</h1><table><tr><td>03/02/2026</td><td>Accolto</td></tr>
<tr><td>12 settembre 2026</td><td>Accolto</td></tr></table></main></body></html>"""


@pytest.fixture
def archive(tmp_path, monkeypatch):
    a = tmp_path / "archivio"
    monkeypatch.setattr(common, "ARCHIVE_DIR", a)
    return a


class _Site(http.server.BaseHTTPRequestHandler):
    pages: dict = {}

    def do_GET(self):  # noqa: N802
        p = self.pages.get(self.path)
        if p is None:
            self.send_response(404)
            self.end_headers()
            return
        if isinstance(p, tuple) and p[0] == "redirect":
            self.send_response(301)
            self.send_header("Location", p[1])
            self.end_headers()
            return
        status, body, ctype = p if isinstance(p, tuple) else (200, p, "text/html; charset=utf-8")
        data = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Last-Modified", "Mon, 30 Nov 2026 10:00:00 GMT")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


@pytest.fixture
def site():
    pages = {"/trasparenza/": AT, "/trasparenza/altri-contenuti": OTHER,
             "/trasparenza/altri-contenuti/accesso-civico": ACCESS,
             "/trasparenza/registro-degli-accessi": REGISTER, "/vecchia": ("redirect", "/trasparenza/")}
    handler = type("H", (_Site,), {"pages": pages})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", pages
    srv.shutdown()


def entity(start, **kw):
    return {"entity_id": "00000000001", "name": "Comune di Esempio", "start_url": start,
            "ipa_pec": "comune.esempio@pec.it", "platform": "own_site", **kw}


def live(blocks=None, **kw):
    return F.LiveFetcher(None, blocks, "test-run", **kw)


# --- tracce curl e replay --------------------------------------------------------------------------------

def test_from_trace_matches_real_curl(archive, site):
    base, _ = site
    d = checks.curl(base + "/vecchia", common.UA_BOT)  # redirect 301 → /trasparenza/
    blob = F.read_blob(d["traccia_sha256"])
    r = F.from_trace(blob, d["traccia_sha256"])
    for k in ("status", "finale", "sha256_corpo", "_html", "byte", "titolo", "codice_curl"):
        assert r[k] == d[k], k
    assert F.header(r, "content-type") == F.header(d, "content-type")
    assert F.trace_requests(blob.partition(F.SEP)[0].decode()) == [base + "/vecchia", base + "/trasparenza/"]


def test_trace_of_a_failed_request():
    blob = b"* Could not resolve host: nessuno.invalid\ncurl: (6) Could not resolve host: nessuno.invalid\n" + F.SEP
    r = F.from_trace(blob, "0" * 64)
    assert r["status"] is None and r["codice_curl"] == 6 and "resolve" in r["errore"] and not r["_html"]


def test_url_key():
    assert F.url_key("https://Example.it:443/a?b=1#frag") == "example.it/a?b=1"
    assert F.url_key("http://example.it:8080") == "example.it:8080/"


def test_live_then_replay_gives_the_same_measure(archive, site):
    base, _ = site
    e = entity(base + "/trasparenza/")
    a = C.measure(e, live(), started=T0, run_id="r1")
    assert a["outcome"] == R.COMPLIANT and a["access_how"] == "altri_contenuti/link_text"
    assert a["register_state"] == R.REGISTER_PRESENT and a["register_last"] == "2026-09-12"
    assert all(s["trace_sha256"] and F.read_blob(s["trace_sha256"]) for s in a["steps"])  # ogni passo ha la traccia
    assert a["access_last_modified"] == "Mon, 30 Nov 2026 10:00:00 GMT"
    b = C.measure({**e, "_recorded": a["steps"]}, F.ReplayFetcher(), started=T0, run_id="r1-replay")
    for k in ("outcome", "access_url", "facts", "register_state", "register_last", "evidence_sha256", "routing"):
        assert b[k] == a[k], k
    assert [s["trace_sha256"] for s in b["steps"]] == [s["trace_sha256"] for s in a["steps"]]


def test_replay_by_url_index_for_runs_without_hashes(archive, site, monkeypatch):
    base, _ = site
    e = entity(base + "/trasparenza/")
    t = datetime.now(timezone.utc).replace(microsecond=0)
    a = C.measure(e, live(), started=t)
    legacy_steps = [{"url": s["url"], "status": s["status"]} for s in a["steps"]]  # come il pilota 0.1
    idx = F.UrlIndex.build(hosts={"127.0.0.1"})
    b = C.measure({**e, "_recorded": legacy_steps}, F.ReplayFetcher(idx), started=t)
    assert (b["outcome"], b["access_url"], b["evidence_sha256"]) == (a["outcome"], a["access_url"], a["evidence_sha256"])
    # una visita di un giorno dopo non trova le sue pagine: «non archiviata» (le tracce hanno Date), mai un esito
    c = C.measure({**e, "_recorded": legacy_steps}, F.ReplayFetcher(idx), started=t + timedelta(days=1))
    assert c["outcome"] == R.NOT_DECIDABLE and c["steps"][0]["skipped"] == "not_archived"
    assert "not_archived" in c["signals"]


def test_url_index_older_blob_only_for_dateless_servers():
    t = datetime(2026, 12, 1, 14, 0, tzinfo=timezone.utc).timestamp()
    idx = F.UrlIndex({"h.it/a": [(t - 86400, "a" * 64, False)], "h.it/b": [(t - 86400, "b" * 64, True)],
                      "h.it/c": [(t - 86400, "c" * 64, False), (t + 30, "d" * 64, True)]})
    when = datetime.fromtimestamp(t, timezone.utc)
    assert idx.pick("https://h.it/a", when) == "a" * 64   # server senza Date: byte identici, stesso blob
    assert idx.pick("https://h.it/b", when) == ""         # con Date non può essere la stessa risposta
    assert idx.pick("https://h.it/c", when) == "d" * 64   # quella della visita, se c'è


# --- limiti e blocchi ------------------------------------------------------------------------------------

def fake_get(pages):
    def g(url, ua):
        h = pages.get(url)
        st, body = (h if isinstance(h, tuple) else (200, h)) if h is not None else (404, "")
        return {"url": url, "status": st, "_html": body, "finale": url, "byte": len(body), "firme": [],
                "intest": {}, "sha256_corpo": "ab" * 32 if body else "", "traccia_sha256": "cd" * 32}
    return g


def test_budget_limits_pages_docs_bytes():
    b = F.Budget(pages=2, docs=1, max_bytes=100)
    assert b.refuse("page") == ""
    b.spend("page", 10)
    b.spend("page", 10)
    assert b.refuse("page") == "budget_pages" and b.refuse("file") == ""
    b.spend("file", 90)
    assert b.refuse("file") == "budget_docs"
    b2 = F.Budget()
    b2.spend("file", F.MAX_BYTES)
    assert b2.refuse("page") == "budget_bytes"
    assert (F.MAX_PAGES, F.MAX_DOCS, F.MAX_BYTES, F.BLOCK_DAYS) == (30, 10, 20_000_000, 7)  # ENT-R12, ENT-R13


def test_budget_refusal_is_a_step_not_a_request():
    calls = []
    fx = live(page_get=lambda u, ua: calls.append(u) or {"status": 200, "_html": "x", "byte": 1})
    v = F.Visit("x", T0, budget=F.Budget(pages=1))
    fx.page("https://a.it/1", v, "at_start")
    d = fx.page("https://a.it/2", v, "access")
    assert calls == ["https://a.it/1"] and d["skipped"] == "budget_pages" and "budget_exhausted" in v.signals
    assert v.steps[-1]["skipped"] == "budget_pages"


def test_host_block_seven_days_on_403_429_captcha(tmp_path):
    blocks = F.HostBlocks(tmp_path / "blocks.sqlite")
    now = [T0]
    pages = {"https://waf.it/a": (403, "no"), "https://waf.it/b": (200, "ok")}
    fx = live(blocks, page_get=fake_get(pages), clock=lambda: now[0])
    v = F.Visit("x", T0)
    fx.page("https://waf.it/a", v, "at_start")
    assert blocks.active("waf.it", T0)["reason"] == "http_403" and "host_blocked" in v.signals
    d = fx.page("https://waf.it/b", F.Visit("y", T0), "at_start")  # altro ente, stesso host: niente richiesta
    assert d["skipped"] == "host_blocked"
    now[0] = T0 + timedelta(days=7, seconds=1)
    assert fx.page("https://waf.it/b", F.Visit("z", now[0]), "at_start")["status"] == 200
    # 429 con Retry-After più lungo di 7 giorni; firma CAPTCHA anche su 200
    blocks.add("slow.it", T0, 429, "http_429", "u", "", "r", retry_after=10 * 86400)
    assert blocks.active("slow.it", T0 + timedelta(days=8))
    assert F.block_reason(200, ["CAPTCHA"]) == "captcha" and F.block_reason(200, []) == ""
    assert F.block_reason(429, []) == "http_429"


# --- esiti, errori tecnici, date ---------------------------------------------------------------------------

def test_technical_error_is_not_decidable_never_not_found():
    base = "https://www.comune.esempio.it"
    pages = {base + "/trasparenza/": AT, base + "/trasparenza/altri-contenuti": OTHER,
             base + "/trasparenza/altri-contenuti/accesso-civico": (503, "")}
    e = entity(base + "/trasparenza/")
    r = C.measure(e, live(page_get=fake_get(pages)), started=T0)
    assert r["outcome"] == R.NOT_DECIDABLE and r["not_decidable_reason"] == "technical_error:access"
    # il flusso del pilota li contava «non trovato» (FOIA-M3): resta così solo per il replay di confronto
    p = C.measure(e, live(page_get=fake_get(pages)), started=T0, flow=C.PILOT_FLOW)
    assert p["outcome"] == R.NOT_FOUND
    # un link rotto (404) resta «non trovato», non è un errore tecnico
    pages[base + "/trasparenza/altri-contenuti/accesso-civico"] = (404, "")
    assert C.measure(e, live(page_get=fake_get(pages)), started=T0)["outcome"] == R.NOT_FOUND


def test_register_error_is_undated_not_missing():
    base = "https://www.comune.esempio.it"
    pages = {base + "/trasparenza/": AT, base + "/trasparenza/altri-contenuti": OTHER,
             base + "/trasparenza/altri-contenuti/accesso-civico": ACCESS,
             base + "/trasparenza/registro-degli-accessi": (500, "")}
    r = C.measure(entity(base + "/trasparenza/"), live(page_get=fake_get(pages)), started=T0)
    assert r["register_state"] == R.REGISTER_UNDATED and r["register_error"] == "http_500"


def test_measure_date_is_the_visit_date_not_a_constant():
    src = Path(C.__file__).read_text(encoding="utf-8") + Path(F.__file__).read_text(encoding="utf-8")
    assert not re.search(r"date\(2026", src) and "TODAY" not in src
    base = "https://www.comune.esempio.it"
    pages = {base + "/trasparenza/": AT, base + "/trasparenza/altri-contenuti": OTHER,
             base + "/trasparenza/altri-contenuti/accesso-civico": ACCESS,
             base + "/trasparenza/registro-degli-accessi": REGISTER}
    early = C.measure(entity(base + "/trasparenza/"), live(page_get=fake_get(pages)),
                      started=datetime(2026, 6, 1, tzinfo=timezone.utc))
    assert early["register_last"] == "2026-02-03" and early["measured"] == "2026-06-01T00:00:00Z"


def test_old_signature_still_works(monkeypatch):
    pages = {"https://www.comune.esempio.it/trasparenza/": AT}
    monkeypatch.setattr(C, "get", lambda pacer, url: fake_get(pages)(url, ""))
    r = C.measure(entity("https://www.comune.esempio.it/trasparenza/"), None, started=T0)
    assert r["outcome"] == R.NOT_FOUND and r["steps"][0]["role"] == "at_start"


# --- secondo livello, registro, moduli -------------------------------------------------------------------

def fake_rules(facts_by_url: dict):
    """Regole vere, con `page_facts` sostituita: il contratto con rules.py (chiavi aggiunte) senza dipendere dalle
    regole d'estrazione del momento."""
    m = types.SimpleNamespace(**{k: getattr(R, k) for k in dir(R) if not k.startswith("__")})
    m.page_facts = lambda html, base: dict(facts_by_url.get(base, {}))
    return m


def test_second_level_subpages_and_field_provenance():
    base = "https://www.comune.esempio.it/trasparenza/altri-contenuti/accesso-civico"
    gen, simple = base + "/generalizzato", base + "/semplice"
    facts = {base: {"office_name": "", "pec": [], "email": [], "mentions_access": True,
                    "subpage_links": [{"kind": "generalized", "url": gen, "text": "Accesso civico generalizzato"},
                                      {"kind": "simple", "url": simple, "text": "Accesso civico semplice"}],
                    "register_url": "", "has_substitute": False},
             gen: {"office_name": "Ufficio Accesso civico", "office_type": "dedicated",
                   "pec": ["accesso@pec.comune.esempio.it"], "email": [],
                   "contact_block": {"via": "block", "pec": ["accesso@pec.comune.esempio.it"], "email": []},
                   "forms": [{"url": gen + "/modulo.pdf", "kind": "generalized", "format": "pdf"}]},
             simple: {"has_substitute": True, "substitute": {"role": "Segretario generale", "contact": ""}}}
    pages = {"https://www.comune.esempio.it/trasparenza/": AT,
             "https://www.comune.esempio.it/trasparenza/altri-contenuti": OTHER, base: "<p>accesso</p>",
             gen: "<p>gen</p>", simple: "<p>semplice</p>"}
    files = []
    fx = live(page_get=fake_get(pages), file_get=lambda u, ua, mx: files.append(u) or
              {"status": 200, "_data": b"%PDF-1.4", "sha256_corpo": "ef" * 32, "traccia_sha256": "12" * 32,
               "intest": {"Content-Type": "application/pdf"}})
    r = C.measure(entity("https://www.comune.esempio.it/trasparenza/"), fx, started=T0,
                  rules=fake_rules(facts))
    assert [s["kind"] for s in r["subpages"]] == ["generalized", "simple"] and "subpages_followed" in r["signals"]
    assert r["facts"]["office_name"] == "Ufficio Accesso civico" and r["facts"]["has_substitute"]
    assert r["field_sources"]["office_name"]["page"] == "subpage:generalized"
    assert r["field_sources"]["pec"]["url"] == gen and r["field_sources"]["has_substitute"]["page"] == "subpage:simple"
    assert r["outcome"] == R.COMPLIANT
    assert files == [gen + "/modulo.pdf"] and r["forms"][0]["sha256"] == "ef" * 32 and r["forms"][0]["kind"] == "generalized"
    assert r["routing"]["office_type"] == "dedicated"


def test_register_most_recent_file_and_date_from_file(monkeypatch):
    base = "https://www.comune.esempio.it/trasparenza"
    reg_page = ("<main><h1>Registro degli accessi</h1><p>Aggiornato il 01/03/2026</p>"
                f'<a href="{base}/registro_accessi_2024.pdf">Registro 2024</a>'
                f'<a href="{base}/registro_accessi_2026_S1.csv">Registro 2026 primo semestre</a>'
                f'<a href="{base}/registro_accessi_2025.pdf">Registro 2025</a></main>')
    pages = {base + "/": AT, base + "/altri-contenuti": OTHER, base + "/altri-contenuti/accesso-civico": ACCESS,
             base + "/registro-degli-accessi": reg_page}
    got = []
    csv_body = b"data;esito\n10/05/2026;accolto\n30/06/2026;respinto\n"
    fx = live(page_get=fake_get(pages), file_get=lambda u, ua, mx: got.append(u) or
              {"status": 200, "_data": csv_body, "sha256_corpo": "aa" * 32, "traccia_sha256": "bb" * 32,
               "intest": {"Content-Type": "text/csv"}})
    r = C.measure(entity(base + "/"), fx, started=T0)
    if not hasattr(R, "pick_register_file"):  # regole del pilota: il primo file, come allora
        assert got == [base + "/registro_accessi_2024.pdf"]
        return
    assert got == [base + "/registro_accessi_2026_S1.csv"]
    assert r["register_last"] == "2026-06-30" and r["register_source"] == "file"
    assert r["register_file_sha256"] == "aa" * 32 and r["register_state"] == R.REGISTER_PRESENT


def test_entry_date_and_pick_fall_back_to_pilot_rules():
    old = types.SimpleNamespace(latest_date=R.latest_date)
    assert C.pick_register_file([("a", "u1"), ("b", "u2")], old) == "u1"
    assert C.entry_date("12/03/2026", T0.date(), old) == "2026-03-12"


# --- partenza e universo ---------------------------------------------------------------------------------

def _ent(eid, resources, **kw):
    return {"entity_id": eid, "name": f"Ente {eid}", "category": "Comuni", "region": "Lazio", "platform": "own_site",
            "at": {"status": "at_ok", "resources": resources}, **kw}


def test_start_for_prefers_recipe_then_home_then_pvl():
    res = [{"url": "https://e.it/amministrazione-trasparente/bandi/gara-1", "discovered_via": "pvl_link",
            "relation": "own_site"},
           {"url": "https://e.it/amministrazione-trasparente/", "discovered_via": "pvl_link", "relation": "own_site"},
           {"url": "https://albo.e.it/", "discovered_via": "home_link", "rule": "albo"}]
    x = _ent("1", res)
    assert C.start_for(x) == ("https://e.it/amministrazione-trasparente/", "pvl_link")  # la più vicina alla radice
    x["at"]["resources"].append({"url": "https://e.it/trasparenza", "discovered_via": "home_link"})
    assert C.start_for(x) == ("https://e.it/trasparenza", "home_link")
    assert C.start_for(x, {"at_url": "https://e.it/at", "level": "L0", "link_kind": "text"}) == \
        ("https://e.it/at", "recipe:L0/text")
    assert C.start_for(_ent("2", [])) == ("", "")


def test_universe_freezes_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "RUNS", tmp_path / "runs")
    perim = tmp_path / "run.json"
    perim.write_text(json.dumps({"run_id": "monitor-x", "generated": "2026-12-01T21:00:00Z", "entities": [
        _ent("00000000001", [{"url": "https://e.it/at/", "discovered_via": "pvl_link"}]),
        _ent("00000000002", [], autonomous=True)]}), encoding="utf-8")
    ipa = tmp_path / "enti.csv"
    ipa.write_text("Codice_IPA,Codice_fiscale_ente,Mail1,Tipo_Mail1,Mail2,Tipo_Mail2\n"
                   "c_x,00000000001,comune@pec.e.it,Pec,info@e.it,Altro\n", encoding="utf-8")
    sfe = tmp_path / "uo.csv"
    sfe.write_text("Codice_fiscale_ente,Codice_uni_uo,Descrizione_uo,Mail1,Tipo_Mail1\n"
                   "00000000001,UF1,Ufficio Relazioni con il Pubblico,urp@pec.e.it,Pec\n", encoding="utf-8")
    disc = tmp_path / "discovery.sqlite"
    c = sqlite3.connect(disc)
    c.execute("CREATE TABLE recipes(entity_id TEXT, at_url TEXT, level TEXT, start_url TEXT, click_path TEXT, "
              "selector TEXT, link_kind TEXT, home_reachable INTEGER, validated INTEGER, first_ok TEXT, last_ok TEXT, "
              "last_fail TEXT, fail_count INTEGER DEFAULT 0, method_version TEXT, egress TEXT)")
    c.execute("INSERT INTO recipes(entity_id, at_url, level, link_kind, home_reachable, validated) VALUES "
              "('00000000001', 'https://e.it/amministrazione-trasparente', 'L0', 'text', 1, 1)")
    c.commit()
    c.close()
    a = types.SimpleNamespace(run_id="foia-test", perimeter=str(perim), entities_from="", ipa=str(ipa), sfe=str(sfe),
                              discovery=str(disc), force=False)
    assert C.cmd_universe(a) == 0
    ents = json.loads((tmp_path / "runs" / "foia-test" / "entities.json").read_text())
    m = json.loads((tmp_path / "runs" / "foia-test" / "manifest.json").read_text())
    assert ents[0]["start_url"] == "https://e.it/amministrazione-trasparente" and ents[0]["start_source"] == "recipe:L0/text"
    assert ents[0]["ipa"]["pec"] == "comune@pec.e.it" and ents[0]["ipa"]["units"][0]["pecs"] == ["urp@pec.e.it"]
    assert ents[1]["start_url"] == "" and ents[1]["ipa"]["pec"] == ""
    assert m["perimeter"]["sha256"] == C.sha256_file(perim) and m["perimeter"]["run_id"] == "monitor-x"
    assert m["status"] == "draft" and m["published"] is False and m["limits"]["pages"] == 30
    with pytest.raises(SystemExit):  # l'universo di un giro non si riscrive senza --force
        C.cmd_universe(a)


def test_run_records_exceptions_as_errors_and_retries(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "RUNS", tmp_path / "runs")
    d = tmp_path / "runs" / "foia-err"
    d.mkdir(parents=True)
    (d / "entities.json").write_text(json.dumps([entity("https://a.it/"), {**entity("https://b.it/"),
                                                                          "entity_id": "00000000002"}]))
    monkeypatch.setattr(F, "HostBlocks", lambda *a, **k: None)
    monkeypatch.setattr(C, "Pacer", lambda **k: None)
    calls = []

    def boom(e, fetcher, run_id=""):
        calls.append(e["entity_id"])
        if e["entity_id"] == "00000000002":
            raise RuntimeError("parser")
        return {**e, "outcome": R.NOT_DECIDABLE, "measured": "2026-12-02T10:00:00Z"}
    monkeypatch.setattr(C, "measure", boom)
    a = types.SimpleNamespace(run_id="foia-err", workers=2, limit=0)
    for _ in range(4):
        C.cmd_run(a)
    rows = {e: (s, n, json.loads(x)) for e, s, n, x in
            sqlite3.connect(d / "foia.sqlite").execute("SELECT entity_id, status, attempts, data FROM results")}
    assert rows["00000000001"][0] == "ok" and rows["00000000002"][0] == "error"
    assert "outcome" not in rows["00000000002"][2] and rows["00000000002"][2]["error"].startswith("RuntimeError")
    assert calls.count("00000000002") == C.MAX_ATTEMPTS and calls.count("00000000001") == 1
    assert not (d / "finished").exists()
