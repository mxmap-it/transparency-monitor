"""Test senza rete del ricontrollo confermabile della mappa AT (at-map-0.4, W1-2): universo congelato, misura con
lo stesso client, robots dell'host istituzionale, conferma (60 min / 3 giorni), rinvio degli host dell'imbuto, scala
dal server, coda residenziale solo come lista, tracce sempre presenti."""
import contextlib
import hashlib
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.core import clients, confirmation  # noqa: E402
from visibilita_pa.products.at import map as atmap  # noqa: E402
from visibilita_pa.products.at import recheck as rc  # noqa: E402

ROBOTS_OPEN = "User-agent: *\nDisallow:\n"
ROBOTS_DENY_ALL = "User-agent: *\nDisallow: /\n"


class FakePacer:
    def __init__(self, *a, **k):
        pass

    def __call__(self, host):
        return contextlib.nullcontext()

    def key_for(self, host):
        return "ip:" + {"shared.example": "1", "busy-home.it": "1"}.get(host, host)


def _env(monkeypatch, tmp_path, answers):
    """WORK, archivio, Pacer e curl finti. answers: url -> risposta di checks.curl."""
    blobs = {}

    def fake_blob(b):
        h = hashlib.sha256(b).hexdigest()
        blobs[h] = b
        return h
    monkeypatch.setattr(atmap, "WORK", tmp_path)
    monkeypatch.setattr(atmap, "store_blob", fake_blob)
    monkeypatch.setattr(rc, "store_blob", fake_blob)
    monkeypatch.setattr(rc, "Pacer", FakePacer)
    fetched = []

    def fake_curl(url, ua, **kw):
        fetched.append(url)
        assert ua == rc.UA_BOT  # stesso client e stesso UA della prima misura
        d = dict(answers.get(url) or {"status": 404, "codice_curl": 0, "intest": {}})
        d.setdefault("traccia_sha256", fake_blob(f"trace {url} {len(fetched)}".encode()))
        d.setdefault("finale", url)
        return d
    monkeypatch.setattr(atmap.checks, "curl", fake_curl)
    monkeypatch.setattr(rc.checks, "curl", fake_curl)
    return blobs, fetched


def _page(**kw):
    return {"status": 200, "codice_curl": 0, "titolo": "Amministrazione trasparente", "byte": 60000, "firme": [],
            "noindex": [], "sha256_corpo": "p" * 64, "intest": {}} | kw


def _robots(text, status=200):
    return {"status": status, "codice_curl": 0, "_html": text, "intest": {"content-type": "text/plain"}}


def test_section_state_and_network_keys():
    ok = {"Googlebot": "indexable", "Bingbot": "indexable", "tutti (*)": "indexable"}
    assert rc.section_state("ok_reachable", ok) == ("at_compliant", "indexable")
    ko = ok | {"Googlebot": "blocked_robots_home"}
    assert rc.section_state("ok_reachable", ko) == ("at_not_indexable", "blocked_robots_home")
    assert rc.section_state("waf_blocked", {}, "datacenter_blocked") == ("at_datacenter_blocked", "datacenter_blocked")
    assert rc.section_state("http_not_found", {}, "datacenter_blocked") == ("at_not_live", "http_not_found")
    assert rc.section_state("timeout", {}) == ("at_not_live", "timeout")
    assert rc.is_network_key("at_not_live|timeout") and rc.is_network_key("at_datacenter_blocked|datacenter_blocked")
    assert not rc.is_network_key("at_not_live|http_not_found") and not rc.is_network_key("at_compliant|indexable")
    rows = [{"ts": "2026-12-02T08:00:00Z", "status": "at_not_live", "outcome": "timeout"},
            {"ts": "2026-12-03T08:00:00Z", "status": "at_not_live", "outcome": "connect_error"},
            {"ts": "2026-12-04T08:00:00Z", "status": "at_not_live", "outcome": "timeout"}]
    k = rc.confirm(rows)
    # esito di rete confermato dal solo server: non «confirmed», serve anche la controprova da casa
    assert k["status"] == rc.SERVER_CONFIRMED and k["status_code"] == "at_not_live" and k["outcome_code"] == "timeout"


def _run_json(tmp_path):
    ents = [{"entity_id": "E1", "at": {"resources": [
                {"kind": "at_section", "url": "https://sez.it/at", "host": "sez.it", "resource_id": "r1",
                 "discovered_via": "pvl_link", "rule": "", "status": "at_browser_only", "outcome": "blocked_waf_ua",
                 "measured_on": "2026-11-18", "page_sha256": "old", "robots_sha256": "rs"}]}},
            {"entity_id": "E2", "at": {"resources": [
                {"kind": "at_section", "url": "https://sez.it/at", "host": "sez.it", "resource_id": "r1",
                 "discovered_via": "pvl_link", "rule": "", "status": "at_compliant", "outcome": "indexable",
                 "measured_on": "2026-11-18"},
                {"kind": "at_section", "url": "https://dc.it/at", "host": "dc.it", "resource_id": "r2",
                 "discovered_via": "pvl_link", "rule": "", "status": "at_datacenter_blocked",
                 "outcome": "datacenter_blocked", "measured_on": "2026-11-24"}]}},
            {"entity_id": "E3", "at": {"resources": [
                {"kind": "at_section", "url": "https://shared.example/at", "host": "shared.example",
                 "resource_id": "r3", "discovered_via": "pvl_link", "status": "at_compliant", "outcome": "indexable"}]}},
            {"entity_id": "E4", "at": {"resources": []}}]
    p = tmp_path / "run.json"
    p.write_text(json.dumps({"run_id": "t", "generated": "2026-12-01T21:00:00Z", "entities": ents}))
    e = tmp_path / "entities.json"
    e.write_text(json.dumps([{"entity_id": "E1", "home_url": "https://www.comune-e1.it"},
                             {"entity_id": "E2", "home_url": "https://sez.it"},
                             {"entity_id": "E3", "home_url": "https://busy-home.it"}]))
    maps = tmp_path / "maps.sqlite"
    c = sqlite3.connect(maps)
    c.execute("CREATE TABLE maps(entity_id TEXT PRIMARY KEY, ts TEXT, data TEXT)")
    c.execute("INSERT INTO maps VALUES('E2','',?)", (json.dumps({"resources": [
        {"kind": "at_section", "url": "https://dc.it/at", "residential": {"access_scope": "datacenter_blocked"}}]}),))
    c.commit()
    c.close()
    return p, e, maps


def _args(tmp_path, **kw):
    import argparse
    p, e, maps = _run_json(tmp_path)
    d = dict(command="", run="t", run_json=str(p), entities=str(e), perimeter=str(tmp_path / "none.csv"),
             maps=str(maps), force=False, days=3, max_span=7, parallel=2, defer_funnel=False,
             discovery_db=str(tmp_path / "discovery.sqlite"), discovery_run="full", sample=100, seed="s")
    return argparse.Namespace(**(d | kw))


ANSWERS = {
    # 200 con l'header di Imperva: a novembre «solo browser», dalla 0.4 una pagina servita (AT-18)
    "https://sez.it/at": _page(firme=["Imperva/Incapsula"]),
    "https://sez.it/robots.txt": _robots(ROBOTS_OPEN),
    # il sito istituzionale di E1 nega tutto ai motori: la catena si interrompe (AT-02)
    "https://www.comune-e1.it/robots.txt": _robots(ROBOTS_DENY_ALL),
    "https://dc.it/at": {"status": 403, "codice_curl": 0, "firme": ["Akamai"], "titolo": "Access Denied", "byte": 400},
    # robots 503: robots_unreachable registrato, verdetto invariato (AT-M3)
    "https://dc.it/robots.txt": {"status": 503, "codice_curl": 0, "intest": {}},
    "https://shared.example/at": _page(),
}


def test_init_freezes_universe(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path, ANSWERS)
    a = _args(tmp_path)
    assert rc.cmd_init(a) == 0
    c = rc.connect("t")
    assert c.execute("SELECT count(*), count(DISTINCT url) FROM targets").fetchone() == (4, 3)
    homes = dict(c.execute("SELECT entity_id, home_host FROM targets WHERE url='https://sez.it/at'").fetchall())
    assert homes == {"E1": "www.comune-e1.it", "E2": "sez.it"}
    assert dict(c.execute("SELECT url, grp FROM ladder_targets").fetchall()) == {
        "https://dc.it/at": "datacenter_blocked", "https://sez.it/at": "browser_only"}
    meta = dict(c.execute("SELECT key, value FROM meta").fetchall())
    assert meta["user_agent"] == rc.UA_BOT and len(meta["run_json_sha256"]) == 64 and meta["method_version"] == rc.METHOD


def test_run_measures_confirms_and_records_traces(monkeypatch, tmp_path):
    blobs, fetched = _env(monkeypatch, tmp_path, ANSWERS)
    a = _args(tmp_path)
    rc.cmd_init(a)
    days = iter(["2026-12-02T08:00:00", "2026-12-03T08:00:00", "2026-12-04T08:00:00"])
    real_dt = rc.datetime

    class FakeDT(real_dt):
        current = real_dt(2026, 12, 2, 8, 0, tzinfo=timezone.utc)

        @classmethod
        def now(cls, tz=None):
            return cls.current
    monkeypatch.setattr(rc, "datetime", FakeDT)
    def fake_now():
        return FakeDT.current.strftime("%Y-%m-%dT%H:%M:%SZ")
    monkeypatch.setattr(rc, "now_utc", fake_now)
    monkeypatch.setattr(atmap, "now_utc", fake_now)
    # tre giorni: il sonno fra un giorno e l'altro sposta l'orologio al giorno dopo
    sleeps = []

    def fake_sleep(stop, seconds):
        sleeps.append(seconds)
        try:
            FakeDT.current = real_dt.fromisoformat(next(days)).replace(tzinfo=timezone.utc)
        except StopIteration:
            stop.flag.set()
    monkeypatch.setattr(rc, "_sleep", fake_sleep)
    next(days)
    monkeypatch.setattr(rc.Stopper, "install", lambda self: None)
    assert rc.cmd_run(a) == 0
    c = rc.connect("t")
    assert (tmp_path / "recheck-t.finished").exists()
    assert c.execute("SELECT count(DISTINCT day) FROM fetches").fetchone()[0] == 3
    assert c.execute("SELECT count(*) FROM rechecks").fetchone()[0] == 12          # 4 sezioni x 3 giorni
    assert c.execute("SELECT count(*) FROM rechecks WHERE trace_sha256=''").fetchone()[0] == 0
    st = {(e, u): (s, o, k) for e, u, s, o, k in c.execute(
        "SELECT entity_id, url, status, outcome, confirmation FROM confirmations")}
    # AT-18: il falso «solo browser» diventa pagina servita; AT-02: il robots della home di E1 la chiude ai motori
    assert st[("E2", "https://sez.it/at")] == ("at_compliant", "indexable", "confirmed")
    assert st[("E1", "https://sez.it/at")] == ("at_not_indexable", "blocked_robots_home", "confirmed")
    # datacenter_blocked ancora respinta dal server: regola dei 3 giorni
    assert st[("E2", "https://dc.it/at")] == ("at_datacenter_blocked", "datacenter_blocked", rc.SERVER_CONFIRMED)
    ko = c.execute("SELECT ko_days, changed_from_first FROM confirmations WHERE url='https://dc.it/at'").fetchone()
    assert ko == ("2026-12-02,2026-12-03,2026-12-04", 0)
    # la sola sezione (stessi ingressi di novembre): il falso «solo browser» è ora in regola
    assert c.execute("SELECT section_status, section_outcome, section_confirmation, changed_from_first FROM "
                     "confirmations WHERE entity_id='E1'").fetchone() == ("at_compliant", "indexable", "confirmed", 1)
    assert c.execute("SELECT changed_from_first FROM confirmations WHERE entity_id='E2' AND "
                     "url='https://sez.it/at'").fetchone()[0] == 0
    states = dict(c.execute("SELECT host, state FROM robots WHERE day='2026-12-02'").fetchall())
    assert states["dc.it"] == "robots_unreachable" and states["sez.it"] == "robots_ok"
    rh = c.execute("SELECT robots_home_state, robots_home_host, same_host FROM rechecks WHERE entity_id='E1' LIMIT 1").fetchone()
    assert rh == ("robots_ok", "www.comune-e1.it", 0)
    # una pagina e un robots per host al giorno; la pagina condivisa da E1 ed E2 si misura una volta
    assert fetched.count("https://sez.it/at") == 3 and fetched.count("https://sez.it/robots.txt") == 3
    hist = json.loads(c.execute("SELECT history FROM confirmations WHERE entity_id='E1'").fetchone()[0])
    assert hist["first"]["status"] == "at_browser_only" and len(hist["rechecks"]) == 3
    # tutte le tracce citate sono nell'archivio (finto)
    for (t,) in c.execute("SELECT trace_sha256 FROM rechecks UNION SELECT trace_sha256 FROM robots"):
        assert t in blobs


def test_due_urls_waits_60_minutes(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path, ANSWERS)
    c = rc.connect("t")
    c.execute("INSERT INTO fetches(url, day, ts) VALUES('u1', '2026-12-02', '2026-12-02T23:30:00Z')")
    now = datetime(2026, 12, 3, 0, 10, tzinfo=timezone.utc)
    assert rc.due_urls(c, ["u1", "u2"], "2026-12-03", 3, now) == ["u2"]
    assert rc.due_urls(c, ["u1"], "2026-12-03", 3, datetime(2026, 12, 3, 0, 31, tzinfo=timezone.utc)) == ["u1"]
    assert rc.due_urls(c, ["u1"], "2026-12-03", 1, datetime(2026, 12, 3, 5, 0, tzinfo=timezone.utc)) == []


def test_funnel_pending_hosts(tmp_path):
    db = tmp_path / "discovery.sqlite"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE entities(run TEXT, entity_id TEXT, stratum TEXT, data TEXT)")
    c.execute("CREATE TABLE entity_status(run TEXT, entity_id TEXT, outcome TEXT)")
    c.executemany("INSERT INTO entities VALUES('full', ?, '', ?)",
                  [("A", json.dumps({"home_url": "https://busy-home.it"})), ("B", json.dumps({"home_url": "http://done.it"}))])
    c.execute("INSERT INTO entity_status VALUES('full', 'B', 'found_from_home')")
    c.commit()
    assert rc.funnel_pending_hosts(db, "full", running=lambda run: True) == {"busy-home.it"}
    # imbuto fermato (nessun processo vivo): nessun rinvio, anche senza .finished
    assert rc.funnel_pending_hosts(db, "full", running=lambda run: False) is None
    (tmp_path / "full.finished").write_text("")
    assert rc.funnel_pending_hosts(db, "full", running=lambda run: True) is None
    assert rc.funnel_running("full-2026-12-nessuno") is False


def test_run_defers_hosts_in_funnel_queue(monkeypatch, tmp_path):
    """L'URL sullo stesso IP di una home in coda all'imbuto si rinvia (anche per il robots dell'host istituzionale)."""
    blobs, fetched = _env(monkeypatch, tmp_path, ANSWERS)
    a = _args(tmp_path, defer_funnel=True, days=1)
    rc.cmd_init(a)
    monkeypatch.setattr(rc, "funnel_pending_hosts", lambda db, run: {"busy-home.it"})
    monkeypatch.setattr(rc.Stopper, "install", lambda self: None)
    calls = []

    def fake_sleep(stop, seconds):
        calls.append(seconds)
        stop.flag.set()
    monkeypatch.setattr(rc, "_sleep", fake_sleep)
    rc.cmd_run(a)
    assert "https://shared.example/at" not in fetched and "https://sez.it/at" in fetched
    last = json.loads(rc.connect("t").execute("SELECT value FROM meta WHERE key='last_cycle'").fetchone()[0])
    assert last["deferred"] == 1


def test_ladder_server_only_and_queue_list(monkeypatch, tmp_path):
    blobs, fetched = _env(monkeypatch, tmp_path, ANSWERS)
    a = _args(tmp_path)
    rc.cmd_init(a)
    monkeypatch.setattr(rc.Stopper, "install", lambda self: None)

    def fake_ladder(url, pacer, pw=None, clients=None, first=None, origin=None):
        assert origin is None and tuple(clients) == rc.LADDER_CLIENTS  # mai il tunnel, mai il Chrome condiviso
        if first["accepted"]:
            return [first]
        ua = rc.clients.normalize("browser_ua", {"status": 403, "firme": ["Akamai"], "titolo": "Access Denied",
                                                 "byte": 400, "traccia_sha256": "t-ua"})
        hl = rc.clients.normalize("browser_headless", {"status": 403, "firme": ["Akamai"], "titolo": "Access Denied",
                                                       "byte": 400, "corpo_sha256": "t-hl"})
        return [rc.clients.judge_served(x) for x in (first, ua, hl)]
    monkeypatch.setattr(rc.clients, "run_ladder_served", fake_ladder)

    class PW:
        def stop(self):
            pass
    import types
    monkeypatch.setitem(sys.modules, "playwright.sync_api",
                        types.SimpleNamespace(sync_playwright=lambda: types.SimpleNamespace(start=lambda: PW())))
    assert rc.cmd_ladder(a) == 0
    c = rc.connect("t")
    lad = {u: (b, acc) for u, b, acc in c.execute("SELECT url, active_block, accepted_by FROM ladder")}
    assert lad == {"https://dc.it/at": ("blocked_waf_ip", ""), "https://sez.it/at": ("", "bot")}
    assert (tmp_path / "ladder-t.finished").exists()
    att = json.loads(c.execute("SELECT attempts FROM ladder WHERE url='https://dc.it/at'").fetchone()[0])
    assert [x["trace_sha256"] for x in att][1:] == ["t-ua", "t-hl"] and all(x["trace_sha256"] for x in att)
    assert dict(c.execute("SELECT url, reason FROM residential_queue").fetchall()) == {
        "https://dc.it/at": "server_ladder_blocked_waf_ip"}
    assert rc.cmd_queue(a) == 0
    rows = (tmp_path / "recheck-t-residential-queue.csv").read_text().splitlines()
    assert rows[0] == "url,host,reason,source,queued,entities" and len(rows) == 2


def test_verify_reports_criteria(monkeypatch, tmp_path, capsys):
    _env(monkeypatch, tmp_path, ANSWERS)
    a = _args(tmp_path)
    rc.cmd_init(a)
    capsys.readouterr()
    assert rc.cmd_verify(a) == 1  # niente misurato ancora
    out = json.loads(capsys.readouterr().out)
    assert out["criteria"]["second_pass_ge_95pct"]["ok"] is False
    assert set(out["criteria"]) == {"second_pass_ge_95pct", "network_three_days", "ladder_100pct",
                                    "trace_sample_in_archive", "rechecks_without_trace_zero"}


def test_identifiers_in_english():
    import ast
    src = Path(rc.__file__).read_text(encoding="utf-8")
    cols = re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)\(([^;]*?)\);", rc.SCHEMA, re.S)
    names = [t for t, _ in cols] + [w.split()[0] for _, body in cols for w in body.replace("\n", " ").split(",")
                                    if w.strip() and not w.strip().startswith("PRIMARY")]
    italian = re.compile(r"traccia|esito|firme|titolo|errore|giorno|sezione|ente_|stato")
    assert not [n for n in names if italian.search(n)], names
    assert not italian.search(" ".join(rc.FETCH_COLS + rc.RECHECK_COLS))
    tree = ast.parse(src)
    funcs = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    assert not [f for f in funcs if italian.search(f)]


def test_migrate_adds_section_only_columns(monkeypatch, tmp_path):
    """Un DB creato prima delle colonne della sola sezione: si aggiungono e si ricalcolano dalle prove salvate."""
    blobs, _ = _env(monkeypatch, tmp_path, ANSWERS)
    rc.cmd_init(_args(tmp_path))
    c = rc.connect("t")
    sha = hashlib.sha256(ROBOTS_DENY_ALL.encode()).hexdigest()
    p = tmp_path / "blob"
    p.write_text(ROBOTS_DENY_ALL)
    monkeypatch.setattr(rc, "blob_path", lambda x: p if x == sha else tmp_path / "missing")
    c.execute("INSERT INTO fetches(url, day, ts, final_url, noindex) VALUES('https://sez.it/at', '2026-12-01', "
              "'2026-12-01T23:30:00Z', 'https://sez.it/at', '[]')")
    c.execute("INSERT INTO rechecks(entity_id, url, day, ts, status, outcome, accessibility, active_block, "
              "robots_section_sha256) VALUES('E2', 'https://sez.it/at', '2026-12-01', '2026-12-01T23:30:00Z', "
              "'at_compliant', 'indexable', 'ok_reachable', '', ?)", (sha,))
    c.execute("INSERT INTO confirmations(entity_id, url, status) VALUES('E2', 'https://sez.it/at', 'at_compliant')")
    c.commit()
    rc.migrate(c)
    assert c.execute("SELECT section_status, section_outcome FROM rechecks").fetchone() == (
        "at_not_indexable", "blocked_robots_section")
    assert c.execute("SELECT section_status FROM confirmations").fetchone()[0] == "at_not_indexable"


def test_network_confirmation_needs_36_hours():
    """3 giorni UTC in circa 24 ore (23:55, 00:56, 00:00) non bastano: la coda di rete deve coprire ≥ 36 ore."""
    rows = [{"ts": "2026-12-01T23:55:00Z", "status": "at_not_live", "outcome": "timeout"},
            {"ts": "2026-12-02T00:56:00Z", "status": "at_not_live", "outcome": "timeout"},
            {"ts": "2026-12-03T00:00:00Z", "status": "at_not_live", "outcome": "timeout"}]
    k = rc.confirm(rows)
    assert k["status"] == confirmation.PROVISIONAL and k["days_needed"] == 1
    k = rc.confirm(rows + [{"ts": "2026-12-04T00:10:00Z", "status": "at_not_live", "outcome": "timeout"}])
    assert k["status"] == rc.SERVER_CONFIRMED
    # la funzione condivisa senza il nuovo parametro non cambia
    series = [(r["ts"], "x") for r in rows]
    assert confirmation.confirm_series(series, lambda o: True)["status"] == confirmation.CONFIRMED


def _confirm_rows(c, url, series):
    """Scrive fetches, rechecks e conferma di una serie [(ts, status, outcome)] per l'ente E."""
    for ts, st, out in series:
        c.execute("INSERT INTO fetches(url, day, ts) VALUES(?, ?, ?)", (url, ts[:10], ts))
        c.execute("INSERT INTO rechecks(entity_id, url, day, ts, status, outcome, section_status, section_outcome) "
                  "VALUES('E', ?, ?, ?, ?, ?, ?, ?)", (url, ts[:10], ts, st, out, st, out))
    rc.update_confirmation(c, {"entity_id": "E", "url": url})
    c.commit()


def test_due_urls_keeps_open_confirmations_after_three_days(monkeypatch, tmp_path):
    """Esiti cambiati al 2° o 3° giorno: si rimisura oltre i 3 giorni finché la conferma è aperta (entro --max-span)."""
    _env(monkeypatch, tmp_path, ANSWERS)
    c = rc.connect("t")
    ok = ("at_compliant", "indexable")
    _confirm_rows(c, "u_net", [("2026-12-02T08:00:00Z", *ok), ("2026-12-03T08:00:00Z", "at_not_live", "timeout"),
                               ("2026-12-04T20:00:00Z", "at_not_live", "timeout")])
    _confirm_rows(c, "u_noindex", [("2026-12-02T08:00:00Z", *ok), ("2026-12-03T08:00:00Z", *ok),
                                   ("2026-12-04T08:00:00Z", "at_not_indexable", "noindex_meta")])
    _confirm_rows(c, "u_done", [("2026-12-02T08:00:00Z", *ok), ("2026-12-03T08:00:00Z", *ok),
                                ("2026-12-04T08:00:00Z", *ok)])
    conf = dict(c.execute("SELECT url, confirmation FROM confirmations").fetchall())
    assert conf == {"u_net": confirmation.PROVISIONAL, "u_noindex": confirmation.MEASURED, "u_done": "confirmed"}
    urls = ["u_net", "u_noindex", "u_done"]
    # 5/12 alle 01:00: noindex già oltre i 60 minuti; l'esito di rete aspetta 12 ore dall'ultima misura
    assert rc.due_urls(c, urls, "2026-12-05", 3, datetime(2026, 12, 5, 1, 0, tzinfo=timezone.utc)) == ["u_noindex"]
    assert rc.due_urls(c, urls, "2026-12-05", 3, datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc)) == [
        "u_net", "u_noindex"]
    _confirm_rows(c, "u_net", [("2026-12-05T09:00:00Z", "at_not_live", "timeout")])
    assert c.execute("SELECT confirmation FROM confirmations WHERE url='u_net'").fetchone()[0] == rc.SERVER_CONFIRMED
    assert rc.due_urls(c, urls, "2026-12-06", 3, datetime(2026, 12, 6, 9, 0, tzinfo=timezone.utc)) == ["u_noindex"]


def test_funnel_pending_hosts_platforms_and_recent_attempts(tmp_path):
    """Non solo le home: known_at, l190_url degli enti in coda e gli host toccati dall'imbuto negli ultimi 30 minuti."""
    db = tmp_path / "discovery.sqlite"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE entities(run TEXT, entity_id TEXT, stratum TEXT, data TEXT)")
    c.execute("CREATE TABLE entity_status(run TEXT, entity_id TEXT, outcome TEXT)")
    c.execute("CREATE TABLE attempts(id INTEGER PRIMARY KEY, run TEXT, entity_id TEXT, url TEXT, ts TEXT, "
              "final_url TEXT, at_url TEXT, detail TEXT)")
    c.execute("INSERT INTO entities VALUES('full', 'A', '', ?)", (json.dumps({
        "home_url": "https://www.comune.colonno.co.it", "l190_url": "https://l190.example.it/x",
        "known_at": ["https://servizionline.hspromilaprod.hypersicapp.net/cmscolonno/portale/trasparenza/t.aspx"]}),))
    c.execute("INSERT INTO attempts(run, entity_id, url, ts, final_url, at_url, detail) VALUES"
              "('full', 'B', 'https://www.liceo.edu.it', '2026-12-02T06:43:41Z', 'https://www.liceo.edu.it/', '', ?)",
              (json.dumps({"candidates": [{"url": "https://www.trasparenzascuole.it/Public/AT.aspx?x=1"}]}),))
    c.execute("INSERT INTO attempts(run, entity_id, url, ts, final_url, at_url, detail) VALUES"
              "('full', 'C', 'https://old.it', '2026-12-02T05:00:00Z', '', '', '{}')")
    c.commit()
    now = datetime(2026, 12, 2, 6, 50, tzinfo=timezone.utc)
    got = rc.funnel_pending_hosts(db, "full", running=lambda run: True, now=now)
    assert got == {"www.comune.colonno.co.it", "l190.example.it", "servizionline.hspromilaprod.hypersicapp.net",
                   "www.liceo.edu.it", "www.trasparenzascuole.it"}


def test_add_ladder_targets(monkeypatch, tmp_path, capsys):
    """Bersagli in più per la scala (issue #1: R45 ice.patisweb.it), con gli enti se l'URL è nell'universo."""
    _env(monkeypatch, tmp_path, ANSWERS)
    import argparse
    a0 = _args(tmp_path)
    rc.cmd_init(a0)
    a = argparse.Namespace(**(vars(a0) | dict(
        urls=["https://ice.patisweb.it/page/10/bandi-di-gara-e-contratti.html", "https://dc.it/at",
              "https://shared.example/at"], source="issue-1", grp="issue_1")))
    assert rc.cmd_add_ladder(a) == 0
    c = rc.connect("t")
    got = {u: (g, json.loads(e), s) for u, g, e, s in c.execute("SELECT * FROM ladder_targets")}
    assert got["https://ice.patisweb.it/page/10/bandi-di-gara-e-contratti.html"] == ("issue_1", [], "issue-1")
    assert got["https://shared.example/at"] == ("issue_1", ["E3"], "issue-1")
    assert got["https://dc.it/at"][0] == "datacenter_blocked"  # già bersaglio: resta com'era


def test_defaults_follow_run():
    """OPS-05: nessuna data fissa per imbuto ed enti, seguono --run."""
    assert rc.discovery_run_for("2027-01") == "full-2027-01"
    assert rc.entities_for("2027-01").name == "full-2027-01-entities.json"
    assert atmap.default_changes_path(datetime(2027, 1, 5, tzinfo=timezone.utc)).name == "changes-2027-01.jsonl"


def test_run_pauses_ip_on_rate_limit(monkeypatch, tmp_path):
    """Un 509 ferma il suo sito per RATE_COOLDOWN: gli altri URL dello stesso sito aspettano."""
    answers = dict(ANSWERS) | {"https://shared.example/at": {"status": 509, "codice_curl": 0, "intest": {}}}
    blobs, fetched = _env(monkeypatch, tmp_path, answers)
    a = _args(tmp_path, days=1)
    rc.cmd_init(a)
    c = rc.connect("t")
    # un secondo URL sullo stesso IP, misurato dopo nel gruppo (ordine degli URL)
    c.execute("INSERT INTO targets(entity_id, url, host, home_host, sections) VALUES('E9', 'https://shared.example/zz', "
              "'shared.example', '', 1)")
    c.commit()
    monkeypatch.setattr(rc.Stopper, "install", lambda self: None)
    monkeypatch.setattr(rc, "_sleep", lambda stop, seconds: stop.flag.set())
    rc.cmd_run(a)
    assert "https://shared.example/at" in fetched and "https://shared.example/zz" not in fetched
    last = json.loads(rc.connect("t").execute("SELECT value FROM meta WHERE key='last_cycle'").fetchone()[0])
    assert last["rate_cooldown"] == 1 and last["groups"] == 0


@pytest.mark.parametrize("status,other_fetched", [(509, True), (429, False)])
def test_rate_limit_scope_509_site_429_ip(monkeypatch, tmp_path, status, other_fetched):
    """5/12: il 509 (banda del singolo sito, hosting condiviso) ferma solo quel sito; il 429 ferma tutto l'IP.
    Prima un 509 di una scuola fermava per un'ora decine di altre scuole sullo stesso IP."""
    answers = dict(ANSWERS) | {"https://shared.example/at": {"status": status, "codice_curl": 0, "intest": {}}}
    blobs, fetched = _env(monkeypatch, tmp_path, answers)
    a = _args(tmp_path, days=1)
    rc.cmd_init(a)
    c = rc.connect("t")
    # un altro sito sullo stesso IP (FakePacer: busy-home.it e shared.example hanno lo stesso IP), misurato dopo
    c.execute("INSERT INTO targets(entity_id, url, host, home_host, sections) VALUES('E8', 'https://shared.example/zz2', "
              "'shared.example', '', 1)")
    c.execute("INSERT INTO targets(entity_id, url, host, home_host, sections) VALUES('E9', 'https://shared.example/~/zz', "
              "'shared.example', '', 1)")
    c.commit()
    monkeypatch.setattr(rc.Stopper, "install", lambda self: None)
    monkeypatch.setattr(rc, "_sleep", lambda stop, seconds: stop.flag.set())
    monkeypatch.setattr(rc, "_host", lambda u: "busy-home.it" if "/~/" in u else u.split("/")[2])
    rc.cmd_run(a)
    assert "https://shared.example/at" in fetched
    assert "https://shared.example/zz2" not in fetched  # stesso sito: aspetta in entrambi i casi
    assert ("https://shared.example/~/zz" in fetched) is other_fetched
