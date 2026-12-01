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


def _row(c, item_id, host, server_outcome, verdict, ts, phase="sample"):
    cols = [r[1] for r in c.execute("PRAGMA table_info(results)")]
    vals = dict(source="pvl-level1", item_id=item_id, url=f"https://{host}/{item_id}", host=host,
                server_outcome=server_outcome, phase=phase, home_accepted=0, verdict=verdict, exit_ip="x", ts=ts,
                method_version=cc.METHOD)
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
    assert cc.requeued_pending_hosts(c) == {"www.difesa.it", "x.it"}
    _row(c, "a", "www.difesa.it", "timeout", "blocked_everywhere", "2026-12-02T01:00:00+00:00")  # measured again
    c.commit()
    assert cc.requeued_pending_hosts(c) == {"x.it"}
    assert cc.cmd_requeue_contested(a) == 0  # idempotent: nothing left in the period
    assert c.execute("SELECT count(*) FROM results_requeued").fetchone()[0] == 2


def test_requeue_contested_refused_while_running(tmp_path, monkeypatch):
    import fcntl
    import types
    monkeypatch.setattr(cc, "DB", tmp_path / "cc.sqlite")
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    with open(tmp_path / "countercheck.lock", "a") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        assert cc.cmd_requeue_contested(types.SimpleNamespace(dry_run=False, anytime=True)) == 2
