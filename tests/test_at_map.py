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
                 "worst_googlebot": "blocked_robots_section", "any_indexable": True, "albo": 0}
    assert ix.entity_summary([])["worst_googlebot"] == ""
    dead = _sec("home_link", acc="timeout") | {"indexability": {"Googlebot": "unreachable"}}
    assert ix.entity_summary([dead]) == {"sections": 1, "live": 0, "indexable_live": 0,
                                         "engines_blocked_live": 0, "worst_googlebot": "", "any_indexable": False, "albo": 0}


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


def test_active_block_only_on_rejected_answers():
    """at-map-0.4 (AT-18): un 200 servito con l'header x-iinfo (Imperva) o lo script challenge-platform di Cloudflare
    non è un blocco; lo è un 403 con le stesse firme, un titolo di blocco con corpo piccolo, una sfida CAPTCHA."""
    page = {"status": 200, "titolo": "Amministrazione trasparente", "byte": 80000}
    assert atmap.active_block(page | {"firme": ["Imperva/Incapsula"]}) == ""
    assert atmap.active_block(page | {"firme": ["Cloudflare challenge"]}) == ""
    assert atmap.active_block(page | {"firme": ["Radware/ShieldSquare"]}) == ""
    assert atmap.access_outcome(page | {"codice_curl": 0, "firme": ["Imperva/Incapsula"]}) == "ok_reachable"
    assert atmap.active_block({"status": 403, "firme": ["Imperva/Incapsula"]}) == "blocked_waf_ua"
    assert atmap.active_block({"status": 403, "firme": ["Cloudflare challenge"]}) == "blocked_challenge"
    assert atmap.active_block({"status": 200, "titolo": "Access denied", "byte": 900,
                               "firme": ["Imperva/Incapsula"]}) == "blocked_waf_ua"
    assert atmap.active_block({"status": 200, "titolo": "verifica", "byte": 3000, "firme": ["CAPTCHA"]}) == "blocked_challenge"
    # indicizzabilità della pagina servita: nessun blocco attivo
    v = ix.indexability(**K | {"active_block": atmap.active_block(page | {"firme": ["Imperva/Incapsula"]}),
                               "same_host": True})
    assert v["Googlebot"] == "indexable"


def test_fetch_robots_states(monkeypatch):
    """at-map-0.4 (AT-M3): robots 503 o rete = robots_unreachable, 404 = robots_absent, 200 = robots_ok; il verdetto
    resta «nessun divieto» (RFC 9309 non applicata alla lettera, dichiarato in METODO); traccia sempre presente."""
    import contextlib
    blobs = {}

    def fake_blob(b):
        import hashlib
        h = hashlib.sha256(b).hexdigest()
        blobs[h] = b
        return h
    monkeypatch.setattr(atmap, "store_blob", fake_blob)
    answers = {"a.it": {"status": 503, "codice_curl": 0, "traccia_sha256": "t503", "intest": {}},
               "b.it": {"status": None, "codice_curl": 28, "errore": "timeout"},
               "c.it": {"status": 404, "codice_curl": 0, "traccia_sha256": "t404", "intest": {}},
               "d.it": {"status": 200, "codice_curl": 0, "traccia_sha256": "t200", "_html": ROBOTS_DENY_ALL,
                        "intest": {"content-type": "text/plain"}}}
    monkeypatch.setattr(atmap.checks, "curl", lambda url, ua, **kw: dict(answers[url.split("/")[2]]))
    P = lambda host: contextlib.nullcontext()  # noqa: E731
    a = atmap.fetch_robots_full(P, "a.it", {})
    assert a["state"] == "robots_unreachable" and a["text"] is None and a["trace_sha256"] == "t503"
    b = atmap.fetch_robots_full(P, "b.it", {})
    assert b["state"] == "robots_unreachable" and b["trace_sha256"] in blobs  # niente traccia di curl: esito archiviato
    assert atmap.fetch_robots_full(P, "c.it", {})["state"] == "robots_absent"
    d = atmap.fetch_robots_full(P, "d.it", {})
    assert d["state"] == "robots_ok" and blobs[d["sha256"]] == ROBOTS_DENY_ALL.encode()  # testo archiviato
    assert atmap.fetch_robots(P, "d.it", {}) == (ROBOTS_DENY_ALL, d["sha256"])
    v = ix.indexability(**K | {"robots_section": a["text"], "same_host": True})
    assert v["Googlebot"] == "indexable"


class _Slot:
    index = 1

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def should_yield(self, now=None):
        return False

    def consume(self, n=1, now=None):  # ops-pace-0.4: tetto della notte (g1), qui sempre libero
        return True


def test_residential_countercheck(monkeypatch, tmp_path):
    """blocked_waf_ip candidate + slot + tunnel up: the ladder re-runs from the residential origin and
    the result carries origin_id and merge-semantics access_scope; no tunnel -> None and the case goes to the
    residential queue."""
    import json
    from visibilita_pa.core import clients, origins, tunnel
    from visibilita_pa.products.at import map as atmap

    class P:  # pacer stub
        def __call__(self, host):
            import contextlib
            return contextlib.nullcontext()

    monkeypatch.setattr(atmap, "WORK", tmp_path)
    monkeypatch.setattr(tunnel, "acquire_slot", lambda job, **kw: _Slot())
    monkeypatch.setattr(origins, "first_residential_available", lambda: None)
    assert atmap.residential_countercheck("https://x.it/at", P()) is None
    q = [json.loads(x) for x in (tmp_path / "residential-queue.jsonl").read_text().splitlines()]
    assert q[0]["url"] == "https://x.it/at" and q[0]["reason"] == "tunnel_down"

    monkeypatch.setattr(origins, "first_residential_available", lambda: origins.residential("fabio"))
    ok = clients.normalize("bot", {"status": 200, "titolo": "AT", "byte": 50000, "traccia_sha256": "tr"})
    seen = {}
    def fake_ladder(url, pacer, pw=None, clients=None, first=None, origin=None):
        seen["origin"] = origin
        return [ok]
    monkeypatch.setattr(atmap.clients, "run_ladder_served", fake_ladder)
    r = atmap.residential_countercheck("https://x.it/at", P())
    assert seen["origin"].id == "residential/fabio"
    assert r["access_scope"] == "datacenter_blocked" and r["accepted_by"] == "bot"
    assert r["traces"][0]["trace_sha256"] == "tr" and r["tunnel_slot"] == 1

    rej = clients.normalize("bot", {"status": 403, "titolo": "denied", "byte": 1000})
    monkeypatch.setattr(atmap.clients, "run_ladder_served", lambda *a, **k: [rej])
    assert atmap.residential_countercheck("https://x.it/at", P())["access_scope"] == "blocked_everywhere"


def test_residential_countercheck_queues_outside_window(monkeypatch, tmp_path):
    """at-map-0.4 (AT-M1): alle 12:00 niente tunnel, nemmeno con il tunnel su: il caso va in coda."""
    import json
    from datetime import datetime
    from visibilita_pa.core import origins, tunnel
    monkeypatch.setattr(atmap, "WORK", tmp_path)
    monkeypatch.setattr(origins, "first_residential_available", lambda: origins.residential("fabio"))
    called = []
    monkeypatch.setattr(atmap.clients, "run_ladder_served", lambda *a, **k: called.append(1) or [])
    noon = datetime(2026, 12, 2, 12, 0, tzinfo=tunnel.TZ)
    assert tunnel.acquire_slot(atmap.TUNNEL_JOB, now=noon) is None
    assert atmap.residential_countercheck("https://x.it/at", lambda h: __import__("contextlib").nullcontext(),
                                          now=noon) is None
    assert called == []
    q = [json.loads(x) for x in (tmp_path / "residential-queue.jsonl").read_text().splitlines()]
    assert q == [q[0]] and q[0]["reason"] == "outside_window" and q[0]["method_version"] == atmap.METHOD


def test_entity_verdict_rules():
    """rules.py nel verdetto: l'albo pretorio resta elencato ma non conta (decisione di Fabio 1/12/2026);
    pagine di errore e URL di ricerca non sono sezioni."""
    ko = {"Googlebot": "blocked_robots_section", "Bingbot": "blocked_robots_section"}
    albo = _sec("pvl_link") | {"url": "https://x.it/albo-pretorio", "indexability": ko, "resource_id": "al"}
    err = _sec("pvl_link", host="trasparenza-pa.net") | {"url": "https://trasparenza-pa.net/error.html", "indexability": ko}
    ok = _sec("home_link") | {"url": "https://x.it/at", "indexability": {"Googlebot": "indexable"}}
    v = ix.entity_verdict([ok, albo, err])
    assert v["verdict"] == "compliant_art9" and v["blocked_sections"] == []
    assert [x["url"] for x in v["albo_sections"]] == ["https://x.it/albo-pretorio"]
    assert v["albo_sections"][0]["rule"] == "albo_pretorio"
    assert ix.entity_verdict([albo, err])["verdict"] == "no_section_found"
    s = ix.entity_summary([ok, albo, err])
    assert s["sections"] == 1 and s["albo"] == 1 and s["engines_blocked_live"] == 0


def test_export_apply_rules():
    ko = {"Googlebot": "blocked_robots_section"}
    m = {"entity_id": "e1", "resources": [
        _sec("pvl_link") | {"url": "https://x.it/albo", "indexability": ko, "resource_id": "a"},
        _sec("pvl_link") | {"url": "https://trasparenza-pa.net/error.html", "indexability": ko, "resource_id": "b"},
        _sec("pvl_link") | {"url": "https://www.google.it/search?q=at", "indexability": ko, "resource_id": "c"},
        _sec("pvl_link") | {"url": "https://trasparenza-pa.net/?codcli=SC1", "resource_id": "d",
                            "indexability": {"Googlebot": "indexable"}}]}
    out = atmap.apply_rules_to_map(m)
    assert [r["resource_id"] for r in out["resources"]] == ["a", "d"]
    assert out["resources"][0]["rule"] == "albo_pretorio" and "rule" not in out["resources"][1]
    assert out["excluded_resources"] == [
        {"resource_id": "b", "url": "https://trasparenza-pa.net/error.html", "rule": "error_page"},
        {"resource_id": "c", "url": "https://www.google.it/search?q=at", "rule": "search_engine_url"}]
    assert out["entity_verdict"]["verdict"] == "compliant_art9"
    assert len(m["resources"]) == 4  # la mappa salvata non cambia


def _pvl_res(url, verdicts, sha="old"):
    return {"resource_id": "r1", "kind": "at_section", "host": "trasparenza-pa.net", "url": url,
            "discovered_via": "pvl_link", "accessibility": "ok_reachable", "indexability": verdicts,
            "robots_section_sha256": sha, "page_sha256": "p0", "last_seen": "2026-11-18T10:00:00Z",
            "evidence": {"ts": "2026-11-18T10:00:00Z", "engines_blocked": ["Bingbot", "tutti (*)"]}}


def test_remeasure_history_and_change():
    url = "https://trasparenza-pa.net/?codcli=SC1&node=3"
    old = ix.indexability(**K | {"robots_section": ROBOTS_DENY_ALL, "same_host": True})
    m = {"entity_id": "e1", "resources": [_pvl_res(url, old)]}
    new = ix.indexability(**K | {"robots_section": ROBOTS_OPEN, "same_host": True})
    meas = {"ts": "2026-12-01T20:00:00Z", "final_url": url, "accessibility": "ok_reachable", "active_block": "",
            "http_status": 200, "title": "AT", "noindex": [], "page_sha256": "p1", "robots_sha256": "new",
            "robots_last_modified": "Sun, 29 Nov 2026 14:29:00 GMT", "indexability": new}
    recs = atmap.apply_remeasure(m, url, meas, "tpn")
    r = m["resources"][0]
    assert r["robots_section_sha256"] == "new" and r["remeasured"]["label"] == "tpn"
    assert r["history"][0]["robots_section_sha256"] == "old" and r["history"][0]["page_sha256"] == "p0"
    assert len(recs) == 1
    ch = recs[0]
    assert ch["entity_id"] == "e1" and ch["host"] == "trasparenza-pa.net"
    assert ch["before"] == {"outcome": "blocked_robots_section", "status": "at_not_indexable",
                            "robots_sha256": "old", "measured_on": "2026-11-18T10:00:00Z"}
    assert ch["after"] == {"outcome": "indexable", "status": "at_compliant", "robots_sha256": "new",
                           "measured_on": "2026-12-01T20:00:00Z"}
    assert ch["cause"] == "robots.txt del gestore modificato il 29/11/2026"
    # stessa misura di nuovo: nessun cambio, ma la storia si allunga e non si perde nulla
    assert atmap.apply_remeasure(m, url, meas | {"ts": "2026-12-02T01:00:00Z"}, "tpn") == []
    assert len(m["resources"][0]["history"]) == 2


def test_remeasure_resumable(monkeypatch, tmp_path):
    import json
    monkeypatch.setattr(atmap, "WORK", tmp_path)
    c = atmap.db("r")
    url = "https://trasparenza-pa.net/?codcli=SC1"
    old = ix.indexability(**K | {"robots_section": ROBOTS_DENY_ALL, "same_host": True})
    docs = {"e1": [_pvl_res(url, old), _pvl_res("https://trasparenza-pa.net/error.html", old)],
            "e2": [_pvl_res(url, old)], "e3": [_pvl_res("https://altro.it/at", old) | {"host": "altro.it"}]}
    for eid, res in docs.items():
        c.execute("INSERT INTO maps VALUES(?,?,?)", (eid, "", json.dumps({"entity_id": eid, "resources": res})))
    c.commit()
    fetched = []

    def fake_curl(u, ua, **kw):
        fetched.append(u)
        if u.endswith("/robots.txt"):
            return {"status": 200, "_html": ROBOTS_OPEN, "intest": {"content-type": "text/plain",
                                                                   "last-modified": "Sun, 29 Nov 2026 14:29:00 GMT"}}
        return {"status": 200, "codice_curl": 0, "finale": u, "titolo": "AT", "firme": [], "noindex": []}
    monkeypatch.setattr(atmap.checks, "curl", fake_curl)
    monkeypatch.setattr(atmap, "Pacer", lambda: (lambda host: __import__("contextlib").nullcontext()))
    args = ["remeasure", "--run", "r", "--host-re", r"(^|\.)trasparenza-pa\.net\.?$", "--label", "t"]
    assert atmap.main(args) == 0
    assert fetched == [url, "https://trasparenza-pa.net/robots.txt"]  # error.html escluso, URL misurato una volta
    lines = [json.loads(x) for x in (tmp_path / "changes-2026-12.jsonl").read_text().splitlines()]
    assert sorted(x["entity_id"] for x in lines) == ["e1", "e2"]
    done = dict(c.execute("SELECT url, outcome FROM remeasure_done"))
    assert done["https://trasparenza-pa.net/error.html"] == "excluded_error_page"
    e3 = json.loads(c.execute("SELECT data FROM maps WHERE entity_id='e3'").fetchone()[0])
    assert "history" not in e3["resources"][0]
    assert (tmp_path / "r.before-remeasure-t.sqlite").exists()
    # ripartenza: niente da rifare, il file dei cambi resta identico
    fetched.clear()
    assert atmap.main(args) == 0
    assert fetched == [] and len((tmp_path / "changes-2026-12.jsonl").read_text().splitlines()) == 2


def test_fetch_page_weak_handshake_retry(monkeypatch):
    from visibilita_pa.products.at import map as M
    calls = []

    def fake(url, ua, **kw):
        calls.append(kw.get("extra_args"))
        if not kw.get("extra_args"):
            return {"codice_curl": 35, "errore": "OpenSSL/3.0.13: error:0A00018A:SSL routines::dh key too small"}
        return {"status": 200, "codice_curl": 0}
    monkeypatch.setattr(M.checks, "curl", fake)
    r = M.fetch_page("https://x.it/")
    assert r["status"] == 200 and "dh key too small" in r["weak_handshake"] and calls[1] == M.WEAK_TLS_ARGS
    calls.clear()
    monkeypatch.setattr(M.checks, "curl", lambda url, ua, **kw: calls.append(1) or
                        {"codice_curl": 35, "errore": "unsupported protocol"})
    assert "weak_handshake" not in M.fetch_page("https://x.it/") and len(calls) == 1


def test_legal_text_link_is_not_a_section():
    assert atmap.RX_LEGAL_TEXT_HOST.search("www.normattiva.it")
    assert atmap.RX_LEGAL_TEXT_HOST.search("gazzettaufficiale.it")
    assert not atmap.RX_LEGAL_TEXT_HOST.search("trasparenza-pa.net")
    assert not atmap.RX_LEGAL_TEXT_HOST.search("comune.normattivax.it")
