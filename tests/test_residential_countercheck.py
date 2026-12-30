import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "countercheck", Path(__file__).resolve().parents[1] / "tools/residential/countercheck.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)


def test_sample_is_deterministic_and_bounded():
    urls = [{"item_id": f"id{i}"} for i in range(10)]
    a = cc.sample_of(urls, 2)
    assert len(a) == 2
    assert a == cc.sample_of(list(reversed(urls)), 2)


def test_host_of_tolerates_bad_urls():
    assert cc.host_of("https://WWW.Comune.it/x") == "www.comune.it"
    assert cc.host_of("http://[bad") == ""


def _row(c, item_id, host, server_outcome, verdict, ts, phase="sample", home_kind=None, home_error=None,
         home_accepted=0):
    cols = [r[1] for r in c.execute("PRAGMA table_info(results)")]
    vals = dict(source="pvl-level1", item_id=item_id, url=f"https://{host}/{item_id}", host=host,
                server_outcome=server_outcome, phase=phase, home_accepted=home_accepted, verdict=verdict, exit_ip="x",
                ts=ts, method_version=cc.METHOD, home_kind=home_kind, home_error=home_error)
    c.execute(f"INSERT INTO results({','.join(vals)}) VALUES({','.join('?' * len(vals))})", tuple(vals.values()))
    assert set(vals) <= set(cols)


def test_requeue_contested_moves_only_the_contested_rows(tmp_path, monkeypatch):
    import types
    monkeypatch.setattr(cc, "DB", tmp_path / "countercheck-2026-11.sqlite")
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    c = cc.db()
    _row(c, "a", "www.difesa.it", "timeout", "blocked_everywhere", "2026-11-26T01:10:00+00:00")       # moved
    _row(c, "b", "x.it", "http_5xx", "blocked_everywhere", "2026-11-30T16:43:59+00:00", "escalation")  # moved
    _row(c, "c", "x.it", "timeout", "blocked_everywhere", "2026-11-30T16:44:00+00:00")                 # after
    _row(c, "d", "y.it", "timeout", "blocked_everywhere", "2026-11-24T23:59:59+00:00")                 # before
    _row(c, "e", "y.it", "waf_blocked", "blocked_everywhere", "2026-11-27T02:00:00+00:00")             # not network
    _row(c, "f", "z.it", "timeout", "datacenter_blocked", "2026-11-27T02:00:00+00:00")                 # passed
    c.commit()
    a = types.SimpleNamespace(dry_run=True, anytime=True)
    assert cc.cmd_requeue_contested(a) == 0
    assert c.execute("SELECT count(*) FROM results").fetchone()[0] == 6
    a.dry_run = False
    assert cc.cmd_requeue_contested(a) == 0
    c = cc.db()
    assert {r[0] for r in c.execute("SELECT item_id FROM results")} == {"c", "d", "e", "f"}
    moved = c.execute("SELECT item_id, reason, requeued_at, ts FROM results_requeued ORDER BY item_id").fetchall()
    assert [m[0] for m in moved] == ["a", "b"] and all(m[1].startswith("contested-tunnel") and m[2] for m in moved)
    assert len(list(tmp_path.glob("countercheck-2026-11.pre-requeue-*.sqlite"))) == 1
    # x.it: only an escalation was requeued and its sample (c) is rejected from home: the run never redoes it
    p = cc.requeued_pending(c)
    assert dict(p["sample"]) == {"www.difesa.it": 1} and dict(p["dead_escalation"]) == {"x.it": 1}
    assert cc.requeued_pending_hosts(c) == {"www.difesa.it"}
    _row(c, "g", "x.it", "timeout", "datacenter_blocked", "2026-12-02T00:30:00+00:00", home_accepted=1)  # passed
    c.commit()
    assert cc.requeued_pending_hosts(c) == {"www.difesa.it", "x.it"}  # the escalation is live again
    _row(c, "a", "www.difesa.it", "timeout", "blocked_everywhere", "2026-12-02T01:00:00+00:00")  # measured again
    c.commit()
    assert cc.requeued_pending_hosts(c) == {"x.it"}
    assert cc.cmd_requeue_contested(a) == 0  # idempotent: nothing left in the period
    assert c.execute("SELECT count(*) FROM results_requeued").fetchone()[0] == 2


def test_requeue_contested_home_network(tmp_path, monkeypatch):
    """Verification of 2/12: a network failure seen from home in the contested period, whatever the server outcome,
    goes back in the queue; a link written wrong ("ttps://") does not; the dry run only reads, at any hour."""
    import fcntl
    import types
    monkeypatch.setattr(cc, "DB", tmp_path / "countercheck-2026-11.sqlite")
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    c = cc.db()
    t = "2026-11-25T05:00:00+00:00"
    _row(c, "a", "a.it", "http_4xx", "blocked_everywhere", t, "escalation", "network",
         "Connection timed out after 15006 milliseconds")                                       # moved
    _row(c, "b", "b.it", "waf_blocked", "blocked_everywhere", t, "sample", "network", "")       # moved
    _row(c, "c", "c.it", "waf_blocked", "blocked_everywhere", t, "sample", "network",
         'Protocol "ttps" not supported or disabled in libcurl')                                 # link written wrong
    _row(c, "d", "d.it", "http_4xx", "blocked_everywhere", t, "sample", "waf", "")              # a real answer
    _row(c, "e", "e.it", "http_4xx", "blocked_everywhere", "2026-12-01T05:00:00+00:00", "sample", "network", "")
    c.commit()
    with open(cc.LOCK, "a") as lf:  # the counter-check runs: the dry run still answers, the move is refused
        fcntl.flock(lf, fcntl.LOCK_EX)
        a = types.SimpleNamespace(dry_run=True, anytime=False, criterion="home-network")
        assert cc.cmd_requeue_contested(a) == 0
        a.dry_run, a.anytime = False, True
        assert cc.cmd_requeue_contested(a) == 2
    assert cc.cmd_requeue_contested(a) == 0
    c = cc.db()
    assert {r[0] for r in c.execute("SELECT item_id FROM results")} == {"c", "d", "e"}
    moved = c.execute("SELECT item_id, reason FROM results_requeued ORDER BY item_id").fetchall()
    assert [m[0] for m in moved] == ["a", "b"] and all(m[1].endswith("home-network") for m in moved)


def test_reclassify_malformed_links_of_0_1(tmp_path, monkeypatch):
    """Verification of 2/12 (second pass): the 0.1 rows of links written wrong ("ttps://", curl "Protocol ... not
    supported") become invalid_url as in 0.2, without requests; the rows before go to results_reclassified, after a
    copy of the DB; refused while the counter-check holds the lock; idempotent."""
    import fcntl
    import types
    monkeypatch.setattr(cc, "DB", tmp_path / "countercheck-2026-11.sqlite")
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    c = cc.db()
    t = "2026-12-02T03:00:00+00:00"
    _row(c, "a", "a.it", "tool_error", "blocked_everywhere", t, "sample", "network",
         'Protocol "ttps" not supported or disabled in libcurl')                                 # reclassified
    _row(c, "b", "b.it", "tool_error", "blocked_everywhere", t, "sample", "network",
         'Protocol "www.https" not supported or disabled in libcurl')                            # reclassified
    _row(c, "c", "c.it", "timeout", "blocked_everywhere", t, "sample", "network",
         "Connection timed out after 15006 milliseconds")                                       # a real failure
    _row(c, "d", "d.it", "tool_error", "datacenter_blocked", t, "sample", "network",
         'Protocol "ttps" not supported or disabled in libcurl')                                 # not blocked_everywhere
    c.commit()
    a = types.SimpleNamespace(dry_run=False, anytime=True)
    with open(cc.LOCK, "a") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        assert cc.cmd_reclassify_malformed(a) == 2
    assert cc.cmd_reclassify_malformed(a) == 0
    c = cc.db()
    got = dict(c.execute("SELECT item_id, verdict FROM results"))
    assert got == {"a": "invalid_url", "b": "invalid_url", "c": "blocked_everywhere", "d": "datacenter_blocked"}
    assert {r[0] for r in c.execute("SELECT home_kind FROM results WHERE item_id IN ('a','b')")} == {"invalid_url"}
    kept = c.execute("SELECT item_id, verdict FROM results_reclassified ORDER BY item_id").fetchall()
    assert kept == [("a", "blocked_everywhere"), ("b", "blocked_everywhere")]
    assert len(list(tmp_path.glob("countercheck-2026-11.pre-reclassify-*.sqlite"))) == 1
    assert cc.cmd_reclassify_malformed(a) == 0  # idempotent: nothing left, no new copy
    assert len(list(tmp_path.glob("countercheck-2026-11.pre-reclassify-*.sqlite"))) == 1


def test_requeue_contested_refused_while_running(tmp_path, monkeypatch):
    import fcntl
    import types
    monkeypatch.setattr(cc, "DB", tmp_path / "cc.sqlite")
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    with open(tmp_path / "countercheck.lock", "a") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        assert cc.cmd_requeue_contested(types.SimpleNamespace(dry_run=False, anytime=True)) == 2


# --- residential-countercheck-0.2 (W1-1) -----------------------------------------------------------------------
import csv  # noqa: E402
import hashlib  # noqa: E402
import os  # noqa: E402
import sqlite3  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import types  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402

import pytest  # noqa: E402

from visibilita_pa.core import tunnel  # noqa: E402

NIGHT = datetime(2026, 12, 2, 3, 0, tzinfo=tunnel.TZ)


@pytest.fixture(autouse=True)
def _defaults(monkeypatch, tmp_path):
    # the live window extension of the server (H24, raised max_connections) never reaches the tests
    monkeypatch.setattr(tunnel, "WINDOW_EXTENSION", tmp_path / "no-window-extension.json")
    yield
    cc.configure()  # module state back to the November run


def _csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def test_configure_parameters_and_defaults():
    cc.configure("2026-12", "2026-12-pvl", "cross-pvl-2026-12")
    assert cc.DB.name == "countercheck-2026-12.sqlite" and cc.LOCK.name == "countercheck-2026-12.lock"
    assert cc.HEALTH.name == "health-2026-12.json" and cc.LEVEL1_RUN == "2026-12-pvl"
    cc.configure()
    assert cc.DB.name == "countercheck-2026-11.sqlite" and cc.LOCK.name == "countercheck.lock"
    assert cc.HEALTH.name == "health.json" and cc.OUT.name == "index.html"
    with pytest.raises(SystemExit):
        cc.configure("../x")


def test_external_sources_and_waf_certificates(tmp_path, monkeypatch):
    monkeypatch.setattr(cc, "ROOT", tmp_path)
    cc.configure(sources_dir=tmp_path / "sources", tls_diagnosis=tmp_path / "tls.csv")
    _csv(tmp_path / "lavoro/pvl-level1/2026-11-pvl/level1.csv",
         ["url_id", "url", "host", "outcome", "confirmation", "status"],
         [["u1", "https://acquistinretepa.it/a", "acquistinretepa.it", "tls_invalid", "confirmed (3 days)", "301"],
          ["u2", "https://other.it/a", "other.it", "tls_invalid", "confirmed (3 days)", "301"],
          ["u3", "https://x.it/a", "x.it", "timeout", "confirmed (3 days)", ""],
          ["u4", "https://y.it/a", "y.it", "http_4xx", "", "403"]])
    _csv(tmp_path / "tls.csv", ["host", "subtype", "leaf_issuer"],
         [["acquistinretepa.it", "tls_hostname_mismatch", "C = CA, O = Fortinet Inc., OU = Fortinet, CN = FortiWEB"],
          ["other.it", "tls_hostname_mismatch", "C = US, O = Let's Encrypt, CN = R3"]])
    _csv(tmp_path / "sources/pvl-level1-http.csv", ["item_id", "url", "server_outcome", "status", "client"],
         [["h1", "https://z.it/404", "http_not_found", "404", ""], ["", "https://w.it/login", "login_required", "401", ""],
          ["h1", "https://z.it/dup", "http_not_found", "404", ""], ["h2", "https://z.it/410", "http_4xx", "410", ""],
          ["h3", "https://z.it/403", "http_4xx", "403", ""], ["h4", "https://z.it/b", "http_not_found", "404", "bot"],
          ["h5", "https://z.it/c", "http_not_found", "404", "lynx"]])
    _csv(tmp_path / "sources/pvl-level1.csv", ["url", "server_outcome"], [["https://q.it/", "timeout"]])  # reserved
    _csv(tmp_path / "sources/broken.csv", ["address"], [["https://q.it/"]])  # no url column
    warnings = []
    got = {(i["source"], i["item_id"]): i for i in cc.items(warn=warnings.append)}
    login = hashlib.sha256(b"https://w.it/login").hexdigest()
    assert set(got) == {("pvl-level1-tls-waf", "u1"), ("pvl-level1", "u3"), ("pvl-level1-access", "u4"),
                        *(("pvl-level1-http", x) for x in ("h1", "h2", "h3", "h4", "h5", login))}
    assert got[("pvl-level1-http", "h1")]["host"] == "z.it" and got[("pvl-level1-http", "h1")]["url"].endswith("404")
    # the client of the first measure (PVL L1: curl with the browser UA) for the HTTP answers of the site; the ladder
    # for access answers and for the built-in sources; the client column wins when valid
    client = {k[1]: v["client"] for k, v in got.items()}
    assert client["h1"] == client[login] == client["h2"] == client["h5"] == "browser_ua"
    assert client["h3"] == client["u3"] == client["u4"] == "ladder" and client["h4"] == "bot"
    assert len(warnings) == 3  # reserved name, missing columns, invalid client: never a crash


def _fake_attempt(accepted, kind="ok", client="bot", body="<html>ok</html>", status=200):
    return {"client": client, "status": status if accepted else 403, "kind": kind, "accepted": accepted,
            "firme": [], "titolo": "", "errore": "", "sha256_corpo": hashlib.sha256(body.encode()).hexdigest(),
            "_html": body}


def test_check_one_records_body_evidence(monkeypatch):
    home = _fake_attempt(True, body="<html>da casa</html>")
    server = _fake_attempt(False, kind="waf", body="<html>respinto</html>")
    calls = []

    def attempt(client, url, pw=None, origin=None):
        calls.append(origin)
        return home if origin is not None else server
    monkeypatch.setattr(cc.clients, "attempt", attempt)

    class P:
        def __call__(self, host):
            return self

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    it = dict(source="pvl-level1", item_id="u", url="https://x.it/a", host="x.it", server_outcome="waf_blocked")
    r = cc.check_one(it, types.SimpleNamespace(id="residential/fabio", curl_args=()), P(), {}, "ip")
    assert r["verdict"] == "datacenter_blocked" and r["method_version"] == "residential-countercheck-0.3"
    assert r["home_body_sha256"] == hashlib.sha256(b"<html>da casa</html>").hexdigest()
    assert r["server_body_sha256"] == hashlib.sha256(b"<html>respinto</html>").hexdigest()
    assert r["home_blob_sha256"] == ""  # curl: the body is in the trace archived by checks.curl
    assert set(cc.EXTRA_COLS) - {"snapshot_id", "screenshot_home", "screenshot_server"} <= set(r)


class _Pacer:
    def __call__(self, host):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_check_one_single_client_from_home_and_server(monkeypatch):
    """An HTTP answer of the site is confirmed with the client of the first measure only, from home and from the
    server; the ladder never starts."""
    calls = []

    def attempt(client, url, pw=None, origin=None):
        calls.append((client, origin is not None))
        return _fake_attempt(origin is not None, client=client)
    monkeypatch.setattr(cc.clients, "attempt", attempt)
    monkeypatch.setattr(cc.clients, "run_ladder", lambda *a, **k: pytest.fail("ladder started"))
    it = dict(source="pvl-level1-http-2026-12", item_id="u", url="https://x.it/a", host="x.it",
              server_outcome="http_not_found", client="browser_ua")
    r = cc.check_one(it, types.SimpleNamespace(id="residential/fabio", curl_args=()), _Pacer(), {}, "ip")
    assert calls == [("browser_ua", True), ("browser_ua", False)] and r["verdict"] == "datacenter_blocked"
    assert [x["client"] for x in __import__("json").loads(r["ladder"])] == ["browser_ua"]
    calls.clear()
    monkeypatch.setattr(cc.clients, "attempt", lambda client, url, pw=None, origin=None: calls.append(client) or
                        dict(_fake_attempt(False, kind="http_error", client=client), status=404))
    r = cc.check_one(it, types.SimpleNamespace(id="residential/fabio", curl_args=()), _Pacer(), {}, "ip")
    assert calls == ["browser_ua"] and r["verdict"] == "blocked_everywhere" and r["server_now_kind"] is None


def test_link_written_wrong_is_invalid_url(monkeypatch):
    bad = dict(_fake_attempt(False, kind="network"), status=None,
               errore='Protocol "ttps" not supported or disabled in libcurl')
    monkeypatch.setattr(cc.clients, "attempt", lambda *a, **k: bad)
    it = dict(source="pvl-level1", item_id="u", url="ttps://x.it/a", host="x.it", server_outcome="tool_error")
    r = cc.check_one(it, types.SimpleNamespace(id="residential/fabio", curl_args=()), _Pacer(), {}, "ip")
    assert r["verdict"] == "invalid_url" and r["home_kind"] == "invalid_url"


def test_public_origin_never_a_name():
    assert cc.public_origin("residential/fabio") == "residential/line-1"
    assert cc.public_origin("residential/unknown") == "residential"
    assert cc.public_origin("server") == "server"


def test_evidence_stores_the_text_of_browser_rungs(monkeypatch):
    stored = []
    monkeypatch.setattr(cc, "store_blob", lambda b: stored.append(b) or hashlib.sha256(b).hexdigest())
    ev = cc.evidence("home", _fake_attempt(True, client="browser_headless", body="<p>è</p>"))
    assert ev["home_blob_sha256"] == hashlib.sha256("<p>è</p>".encode()).hexdigest() and len(stored) == 1


def test_origin_snapshot_one_per_night_and_ip_never_raw(tmp_path):
    c = sqlite3.connect(tmp_path / "x.sqlite")
    c.execute("CREATE TABLE results(source TEXT, item_id TEXT, PRIMARY KEY(source, item_id))")
    cc.migrate(c)
    look = lambda ip: {"asn": "AS3269", "as_org": "TIM", "country": "IT", "lookup_error": ""}  # noqa: E731
    a = cc.origin_snapshot(c, "residential/fabio", "203.0.113.7", lookup=look)
    assert cc.origin_snapshot(c, "residential/fabio", "203.0.113.7", lookup=look) == a
    b = cc.origin_snapshot(c, "residential/fabio", "203.0.113.8", lookup=look)
    assert a != b and a.endswith("#1") and b.endswith("#2") and a.startswith("residential/line-1@")
    dump = "\n".join(c.iterdump())
    assert "203.0.113" not in dump and "AS3269" in dump and "fabio" not in dump


def test_migrate_adds_columns_only_when_asked(tmp_path, monkeypatch):
    monkeypatch.setattr(cc, "DB", tmp_path / "cc.sqlite")
    c = cc.db()
    cols = [r[1] for r in c.execute("PRAGMA table_info(results)")]
    assert len(cols) == 19  # a 0.1 process (positional INSERT of 19 values) keeps working
    cc.migrate(c)
    assert [r[1] for r in c.execute("PRAGMA table_info(results)")] == list(cc.COLS)


def test_take_slots_one_per_worker_only_at_night(tmp_path, monkeypatch):
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [])
    monkeypatch.setattr(tunnel, "SLOT_DIR", tmp_path)
    got = cc.take_slots(3, 0, base=tmp_path, now_dt=NIGHT)
    assert len(got) == 3 and all(s.job == "countercheck" for s in got)
    assert cc.take_slots(1, 0, base=tmp_path, now_dt=NIGHT) == []  # the tunnel is full
    for s in got:
        s.release()
    assert cc.take_slots(3, 0, base=tmp_path, now_dt=NIGHT.replace(hour=12)) == []  # outside 00-07


def test_slot_holder_and_its_launchers_are_not_legacy(tmp_path, monkeypatch):
    """ops-pace-0.3: the counter-check holding slots counts for its slots; its watchdog launchers (`bash -c`,
    `flock`) and the same command line without slots (a 0.1 process) are still counted as legacy."""
    monkeypatch.setattr(tunnel, "SLOT_DIR", tmp_path)
    code = ("import sys; sys.path.insert(0, sys.argv[1]); from pathlib import Path; "
            "from visibilita_pa.core import tunnel; tunnel._cmdlines = lambda: []; "
            "s = tunnel.acquire_slot('countercheck', now=tunnel.datetime(2026, 12, 2, 3, 0, tzinfo=tunnel.TZ), "
            "base=Path(sys.argv[2])); print(s.index, flush=True); sys.stdin.read()")
    root = str(cc.ROOT)
    p = subprocess.Popen([sys.executable, "-c", code, root, str(tmp_path)], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    try:
        assert p.stdout.readline().strip() == "1"
        cmd = ".venv/bin/python tools/residential/countercheck.py run --until 07:00"
        monkeypatch.setattr(tunnel, "_cmdlines", lambda: [(p.pid, cmd), (os.getppid(), f"flock -n x nice {cmd}")])
        assert tunnel.legacy_jobs() == []  # holder: its slots; our launcher: not counted against ourselves
        assert tunnel.connections_in_use() == 1
        monkeypatch.setattr(tunnel, "_cmdlines", lambda: [(p.pid, cmd), (999999, cmd)])
        assert tunnel.connections_in_use() == 1 + 3  # same command without slots (a 0.1 process): legacy, 3
    finally:
        p.kill()
        p.wait(timeout=10)


def test_run_lock_refused_when_someone_else_holds_it(tmp_path, monkeypatch):
    import fcntl
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    code = ("import fcntl, sys; f = open(sys.argv[1], 'a'); fcntl.flock(f, fcntl.LOCK_EX); print('ok', flush=True); "
            "sys.stdin.read()")
    p = subprocess.Popen([sys.executable, "-c", code, str(cc.LOCK)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         text=True)
    try:
        assert p.stdout.readline().strip() == "ok"
        assert cc.lock_holders(cc.LOCK) == [p.pid]
        with pytest.raises(SystemExit):
            cc.acquire_run_lock()
    finally:
        p.kill()
        p.wait(timeout=10)
    lf = cc.acquire_run_lock()  # free: taken here
    assert lf is not None and cc.lock_holders(cc.LOCK) == [os.getpid()]
    assert cc.acquire_run_lock() is None  # held by ourselves (the watchdog's flock is our ancestor)
    fcntl.flock(lf, fcntl.LOCK_UN)
    lf.close()


def test_plan_hosts_requeued_first():
    its = [dict(source="pvl-level1", item_id="1", host="a.it", server_outcome="waf_blocked"),
           dict(source="pvl-level1", item_id="2", host="b.it", server_outcome="timeout"),
           dict(source="cross-pvl", item_id="3", host="c.it", server_outcome="waf_blocked"),
           dict(source="ext", item_id="4", host="a.it", server_outcome="waf_blocked")]
    by_unit = {}
    for it in its:
        by_unit.setdefault(cc.unit_of(it), []).append(it)
    i = cc.INTERNAL
    assert cc.plan_hosts(by_unit, {}, {"b.it"}) == [(i, "b.it"), (i, "a.it"), (i, "c.it"), ("ext", "a.it")]
    assert cc.plan_hosts(by_unit, {("pvl-level1", "1"): 1}, set()) == [(i, "c.it"), (i, "b.it"), ("ext", "a.it")]
    # a unit whose sample was all rejected from home is closed, even with URLs never measured
    many = {(i, "d.it"): [dict(source="pvl-level1", item_id=f"d{n}", host="d.it", server_outcome="timeout")
                          for n in range(4)]}
    sample = [x["item_id"] for x in cc.sample_of(many[(i, "d.it")], 2)]
    assert cc.plan_hosts(many, {("pvl-level1", sample[0]): 0}, set()) == [(i, "d.it")]  # sample not complete
    assert cc.plan_hosts(many, {("pvl-level1", x): 0 for x in sample}, set()) == []
    assert cc.plan_hosts(many, {("pvl-level1", sample[0]): 0, ("pvl-level1", sample[1]): 1}, set()) == [(i, "d.it")]


def test_external_source_samples_on_its_own():
    """Verification of 2/12: the URLs of an external list never take the place of the built-in ones in a host's sample
    (the sample of 0.1 stays the same), and they get their own sample and escalation."""
    internal = [dict(source="pvl-level1", item_id=f"i{n}", host="h.it", server_outcome="timeout") for n in range(5)]
    external = [dict(source="pvl-level1-http-2026-12", item_id=f"e{n}", host="h.it", server_outcome="http_not_found")
                for n in range(5)]
    by_unit = {}
    for it in internal + external:
        by_unit.setdefault(cc.unit_of(it), []).append(it)
    assert set(by_unit) == {(cc.INTERNAL, "h.it"), ("pvl-level1-http-2026-12", "h.it")}
    assert cc.sample_of(by_unit[(cc.INTERNAL, "h.it")], 2) == cc.sample_of(internal, 2)
    assert {i["source"] for i in cc.sample_of(by_unit[("pvl-level1-http-2026-12", "h.it")], 2)} == {
        "pvl-level1-http-2026-12"}
    assert cc.group_of("cross-pvl") == cc.group_of("pvl-level1-tls-waf") == cc.INTERNAL


def test_webp_under_80_kb(tmp_path):
    png = subprocess.run(["convert", "-size", "1280x800", "plasma:", "png:-"], capture_output=True, check=True).stdout
    webp, q, scale = cc.to_webp(png)
    assert webp[:4] == b"RIFF" and webp[8:12] == b"WEBP" and len(webp) < cc.SHOT_MAX_BYTES and q in cc.SHOT_QUALITIES
    assert scale == 100


def test_webp_smaller_or_refused(monkeypatch):
    """Verification of 2/12: above 80 KB at quality 20 the image is scaled down; still above at 50% -> error, no file."""
    png = subprocess.run(["convert", "-size", "1280x800", "xc:", "+noise", "Random", "png:-"], capture_output=True,
                         check=True).stdout
    size = lambda *a: len(subprocess.run(["convert", "png:-", *a, "webp:-"], input=png, capture_output=True,  # noqa
                                         check=True).stdout)
    full, half = size("-quality", "20"), size("-resize", "50%", "-quality", "20")
    assert half < full
    monkeypatch.setattr(cc, "SHOT_MAX_BYTES", half + 1)
    webp, q, scale = cc.to_webp(png)
    assert len(webp) <= half and scale < 100
    monkeypatch.setattr(cc, "SHOT_MAX_BYTES", 100)
    with pytest.raises(RuntimeError):
        cc.to_webp(png)


@pytest.fixture
def local_site(tmp_path, local_site_allowed):
    import http.server
    import threading
    (tmp_path / "www").mkdir()
    (tmp_path / "www" / "index.html").write_text("<html><title>Comune</title><body><h1>Amministrazione trasparente"
                                                 "</h1></body></html>", encoding="utf-8")
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=str(tmp_path / "www"), **k)  # noqa
    handler.log_message = None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/index.html"
    srv.shutdown()


def test_closing_screenshot_page_and_error_page(tmp_path, monkeypatch, local_site):
    """PROBING-METHOD §4 and P8: viewport 1280x800 with the overlay band, WebP < 80 KB, sha256 recorded; a page that
    does not open is photographed as Chromium's own error page."""
    pytest.importorskip("playwright")
    from playwright.sync_api import sync_playwright
    monkeypatch.setattr(cc, "ROOT", tmp_path)
    monkeypatch.setattr(cc, "SHOTS", tmp_path / "lavoro/residential/screenshots/2026-11")
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    closed = s.getsockname()[1]  # a port nobody listens on
    s.close()
    it = dict(source="pvl-level1", item_id="u", url=local_site, host="127.0.0.1")
    with sync_playwright() as pw:
        ok = cc.take_screenshot(pw, it, "citizen_view", None, "residential/fabio", "s#1", "datacenter_blocked")
        if "Executable doesn't exist" in ok["error"]:
            pytest.skip("chromium of Playwright not installed for this user (the counter-check runs as mxmap.it)")
        ko = cc.take_screenshot(pw, dict(it, item_id="v", url=f"http://127.0.0.1:{closed}/"), "datacenter_view", None,
                                "server", "", "datacenter_blocked")
    for row in (ok, ko):
        p = tmp_path / row["path"]
        assert row["sha256"] and p.read_bytes()[8:12] == b"WEBP" and 0 < row["bytes"] < 80_000
        assert hashlib.sha256(p.read_bytes()).hexdigest() == row["sha256"] and row["quality"] == 60
        assert row["scale"] == 100 and "fabio" not in row["overlay"] and "fabio" not in row["origin_id"]
        assert row["overlay"].startswith(row["url"]) and cc.METHOD in row["overlay"]
    assert ok["origin_id"] == "residential/line-1" and "residential/line-1" in ok["overlay"]
    assert ok["status"] == 200 and not ok["error"]
    assert ko["status"] is None and "ERR_CONNECTION_REFUSED" in ko["error"]
    assert ok["bytes"] != ko["bytes"]


# --- residential-countercheck-0.3 (2/12: proxy errors, brake, pvl-L1-0.4) ---------------------------------------

def _proxy_attempt(msg="connection to proxy closed"):
    return dict(_fake_attempt(False, kind="network"), status=None, errore=msg)


def test_proxy_errors_recognised():
    for msg in ("connection to proxy closed", "Proxy CONNECT aborted", "Can't complete SOCKS5 connection to x.it. (4)",
                "Unable to receive initial SOCKS5 response.", "Failed to connect to 127.0.0.1 port 1080 after 0 ms",
                "Error: Page.goto: net::ERR_SOCKS_CONNECTION_FAILED at https://x.it/",
                "Error: Page.goto: net::ERR_PROXY_CONNECTION_FAILED at https://x.it/"):
        assert cc.is_proxy_error(msg), msg
    for msg in ("", None, "Connection timed out after 15004 milliseconds", "Empty reply from server",
                "Error: Page.goto: net::ERR_CONNECTION_CLOSED at https://x.it/", "Failed to connect to x.it port 443"):
        assert not cc.is_proxy_error(msg), msg


def test_proxy_error_with_tunnel_up_is_deferred_never_a_verdict(monkeypatch):
    """Night of 1-2/12: the probes passed and 1.864 proxy errors became blocked_everywhere. 0.3: one retry, then a
    deferral with the server DNS answer, and no verdict."""
    calls, probes = [], []
    monkeypatch.setattr(cc.clients, "attempt", lambda *a, **k: calls.append(1) or _proxy_attempt())
    monkeypatch.setattr(cc, "tunnel_ok", lambda origin, strict=False: probes.append(strict) or True)
    monkeypatch.setattr(cc, "server_dns", lambda host: "no_address")
    it = dict(source="pvl-level1", item_id="u", url="https://dead.it/a", host="dead.it", server_outcome="dns_error")
    r = cc.check_one(it, types.SimpleNamespace(id="residential/fabio", curl_args=()), _Pacer(), {}, "ip")
    assert r["deferred"] and "verdict" not in r and r["server_dns"] == "no_address"
    assert r["home_error"] == "connection to proxy closed" and len(calls) == 2 and all(probes)  # strict probes only
    assert cc.brake_counts(r) is None  # a host dead in DNS never trips the brake
    assert cc.brake_counts(dict(r, server_dns="ok")) is True


def test_proxy_error_with_tunnel_down_waits_and_never_writes(monkeypatch):
    monkeypatch.setattr(cc.clients, "attempt", lambda *a, **k: _proxy_attempt("Proxy CONNECT aborted"))
    monkeypatch.setattr(cc, "tunnel_ok", lambda origin, strict=False: False)
    waited = []
    monkeypatch.setattr(cc, "wait_tunnel", lambda origin: waited.append(1) or False)
    it = dict(source="cross-pvl", item_id="u", url="https://x.it/a", host="x.it", server_outcome="timeout")
    with pytest.raises(cc.TunnelLost):
        cc.check_one(it, types.SimpleNamespace(id="residential/fabio", curl_args=()), _Pacer(), {}, "ip")
    assert waited == [1]


def test_strict_probe_needs_every_target(monkeypatch):
    answers = {"https://www.google.com/": True, "https://www.wikipedia.org/": False}
    monkeypatch.setattr(cc, "_probe_once", lambda origin, t, pause=0: answers[t])
    cc._probe.update(ts=0.0, ok=False)
    assert cc.tunnel_ok(None) is True  # lenient: one answer is enough
    assert cc.tunnel_ok(None, strict=True) is False  # strict: never the cache, every target


def test_brake_window():
    b = cc.Brake(size=50, share=0.6)
    for i in range(49):
        assert not b.add(True, f"t{i}")  # window not full yet
    assert b.add(True, "t49") and b.snapshot()["network_failures"] == 50
    b.reset()
    for i in range(50):
        b.add(i >= 20, f"t{i}")  # exactly 60%: not over
    assert not b.tripped()
    b.add(True, "t50")  # 31/50 in the sliding window
    assert b.tripped() and b.snapshot()["first_ts"] == "t1"
    assert cc.brake_counts({"verdict": "invalid_url", "home_kind": "invalid_url"}) is None
    assert cc.brake_counts({"verdict": "blocked_everywhere", "home_kind": "network"}) is True
    assert cc.brake_counts({"verdict": "blocked_everywhere", "home_kind": "waf"}) is False


def test_brake_alarm_kept_by_health(tmp_path, monkeypatch):
    monkeypatch.setattr(cc, "DB", tmp_path / "countercheck-2026-11.sqlite")
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    monkeypatch.setattr(cc, "HEALTH", tmp_path / "health.json")
    monkeypatch.setattr(cc, "WORK", tmp_path)
    cc.write_alarm({"ts": "2026-12-02T03:00:00+00:00", "kind": "brake", "trip": 1})
    h = cc.health(now_dt=datetime(2026, 12, 2, 9, 0, tzinfo=timezone.utc), pattern=r"^never$")
    assert h["brake"]["kind"] == "brake" and h["alarms"][-1]["kind"] == "brake"
    assert __import__("json").loads((tmp_path / "health.json").read_text())["brake"]["trip"] == 1


def test_held_deferrals(tmp_path, monkeypatch):
    monkeypatch.setattr(cc, "DB", tmp_path / "cc.sqlite")
    c = cc.db()
    cc.migrate(c)
    ins = "INSERT INTO deferred(source, item_id, host, server_dns, nights) VALUES(?,?,?,?,?)"
    c.executemany(ins, [("pvl-level1", "a", "dead.it", "no_address", 1), ("pvl-level1", "b", "x.it", "ok", 3),
                        ("pvl-level1", "c", "y.it", "ok", 2), ("pvl-level1", "d", "z.it", "no_address", 1)])
    _row(c, "d", "z.it", "timeout", "blocked_everywhere", "2026-12-03T01:00:00+00:00")  # measured since: not held
    c.commit()
    assert cc.held(c) == ({("pvl-level1", "b")}, {"dead.it"})


def test_pvl_level1_reclass_0_4(tmp_path, monkeypatch):
    """invalid_url of pvl-L1-0.4 is no candidate; a link only the browser opens is fetched in the browser form."""
    monkeypatch.setattr(cc, "ROOT", tmp_path)
    cc.configure(sources_dir=tmp_path / "sources", tls_diagnosis=tmp_path / "tls.csv")
    d = tmp_path / "lavoro/pvl-level1/2026-11-pvl"
    _csv(d / "level1.csv", ["url_id", "url", "host", "outcome", "confirmation", "status"],
         [["u1", "https://n.c./", "n.c.", "dns_error", "confirmed (3 days)", ""],
          ["u2", "https://x.it/a b", "x.it", "tool_error", "", ""],
          ["u3", "https://y.it/a", "y.it", "timeout", "confirmed (3 days)", ""]])
    _csv(d / "level1-reclass.csv", ["url_id", "outcome", "fetch_url"],
         [["u1", "invalid_url", ""], ["u2", "tool_error", "https://x.it/a%20b"]])
    got = {i["item_id"]: i for i in cc.items(warn=lambda *_: None)}
    assert set(got) == {"u2", "u3"} and got["u2"]["url"] == "https://x.it/a%20b"
    # browser-form requeue: the counter-check's invalid_url on u2 goes back in the queue, nothing else
    monkeypatch.setattr(cc, "DB", tmp_path / "countercheck-2026-11.sqlite")
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    c = cc.db()
    for iid in ("u2", "u3"):
        _row(c, iid, "x.it", "tool_error", "invalid_url", "2026-12-02T00:50:00+00:00", home_kind="invalid_url",
             home_error="URL rejected: Malformed input to a URL function")
    c.execute("UPDATE results SET source='pvl-level1-access' WHERE item_id='u2'")
    c.commit()
    a = types.SimpleNamespace(dry_run=False, anytime=True, criterion="browser-form", since="", before="")
    assert cc.cmd_requeue_contested(a) == 0
    assert {r[0] for r in cc.db().execute("SELECT item_id FROM results")} == {"u3"}


def test_requeue_home_proxy_night(tmp_path, monkeypatch):
    monkeypatch.setattr(cc, "DB", tmp_path / "countercheck-2026-11.sqlite")
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    c = cc.db()
    p = "connection to proxy closed"
    _row(c, "a", "a.it", "dns_error", "blocked_everywhere", "2026-12-02T04:00:00+00:00", "sample", "network", p)  # moved
    _row(c, "b", "b.it", "timeout", "blocked_everywhere", "2026-12-02T04:00:00+00:00", "sample", "network",
         "Connection timed out after 15004 milliseconds")                                       # not a proxy error
    _row(c, "c", "c.it", "dns_error", "blocked_everywhere", "2026-12-02T06:00:00+00:00", "sample", "network", p)  # after
    _row(c, "d", "d.it", "dns_error", "blocked_everywhere", "2026-12-01T23:00:25+00:00", "sample", "network",
         "Can't complete SOCKS5 connection to d.it. (4)")                                       # moved
    c.commit()
    a = types.SimpleNamespace(dry_run=False, anytime=True, criterion="home-proxy", since="", before="")
    assert cc.cmd_requeue_contested(a) == 0
    c = cc.db()
    assert {r[0] for r in c.execute("SELECT item_id FROM results")} == {"b", "c"}
    reasons = {r[0] for r in c.execute("SELECT reason FROM results_requeued")}
    assert reasons == {"residential-countercheck-0.3 2026-12-01T23:00Z..2026-12-02T06:00Z home-proxy"}
    a.anytime = False
    monkeypatch.setattr(cc, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: NIGHT)}))
    assert cc.cmd_requeue_contested(a) == 2  # inside the 00-07 window
