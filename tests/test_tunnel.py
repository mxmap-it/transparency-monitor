"""Test senza rete di core/tunnel.py (W1-0: slot del tunnel residenziale, finestra, priorità) e di
tools/ops/blacklist_check.py (campione, verdetti, allarme)."""
import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core import tunnel  # noqa: E402

NIGHT = datetime(2026, 12, 2, 3, 0, tzinfo=tunnel.TZ)
DAY = datetime(2026, 12, 2, 12, 0, tzinfo=tunnel.TZ)


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    """Slot in una cartella del test e nessun processo legacy (salvo dove il test li simula)."""
    monkeypatch.setattr(tunnel, "SLOT_DIR", tmp_path)
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [])


def test_night_window():
    assert tunnel.in_night_window(NIGHT)
    assert tunnel.in_night_window(datetime(2026, 12, 2, 0, 0, tzinfo=tunnel.TZ))
    assert not tunnel.in_night_window(datetime(2026, 12, 2, 7, 0, tzinfo=tunnel.TZ))
    assert not tunnel.in_night_window(datetime(2026, 12, 1, 23, 59, tzinfo=tunnel.TZ))
    # 23:30 UTC del 1/12 = 00:30 a Roma
    assert tunnel.in_night_window(datetime(2026, 12, 1, 23, 30, tzinfo=timezone.utc))


def test_no_slot_outside_window():
    assert tunnel.acquire_slot("blacklist-check", now=DAY) is None
    assert tunnel.slots_in_use() == 0


def test_three_slots_fourth_refused():
    slots = [tunnel.acquire_slot("blacklist-check", now=NIGHT) for _ in range(3)]
    assert all(slots) and sorted(s.index for s in slots) == [1, 2, 3]
    assert tunnel.slots_in_use() == 3 == tunnel.connections_in_use()
    assert tunnel.acquire_slot("countercheck", now=NIGHT) is None  # anche il più importante: il tetto è 3
    held = tunnel.held_slots()
    assert {h["job"] for h in held} == {"blacklist-check"} and all(h["pid"] == os.getpid() for h in held)
    slots[1].release()
    assert tunnel.slots_in_use() == 2
    again = tunnel.acquire_slot("at-04-home", now=NIGHT)
    assert again is not None and again.index == 2
    for s in slots + [again]:
        s.release()
    assert tunnel.slots_in_use() == 0


def test_slot_freed_when_process_dies(tmp_path):
    code = ("import sys; sys.path.insert(0, sys.argv[1]); from datetime import datetime; from pathlib import Path; "
            "from visibilita_pa.core import tunnel; tunnel._cmdlines = lambda: []; "  # i lavori veri della notte no
            "s = tunnel.acquire_slot('map-ladder', now=datetime(2026, 12, 2, 3, 0, tzinfo=tunnel.TZ), "
            "base=Path(sys.argv[2])); print(s.index, flush=True); sys.stdin.read()")
    p = subprocess.Popen([sys.executable, "-c", code, str(ROOT), str(tmp_path)], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    try:
        assert p.stdout.readline().strip() == "1"
        assert tunnel.slots_in_use() == 1
        assert tunnel.held_slots()[0]["job"] == "map-ladder"
    finally:
        p.kill()
        p.wait(timeout=10)
    assert tunnel.slots_in_use() == 0  # il kernel libera il flock del processo morto


def test_legacy_jobs_count(monkeypatch):
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [
        (11, "bash -c flock -n x nice .venv/bin/python -m visibilita_pa.products.at.map cross-pvl-residential --run r"),
        (12, "/x/.venv/bin/python -m visibilita_pa.products.at.map cross-pvl-residential --run r"),
        (13, "tail -f log/at-map-cross-pvl.log")])
    assert tunnel.connections_in_use() == 1  # un frammento conta una volta sola, come pgrep
    a, b = tunnel.acquire_slot("blacklist-check", now=NIGHT), tunnel.acquire_slot("blacklist-check", now=NIGHT)
    assert a and b
    assert tunnel.acquire_slot("blacklist-check", now=NIGHT) is None  # 1 legacy + 2 slot = 3
    a.release(), b.release()
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [(21, ".venv/bin/python tools/residential/countercheck.py run")])
    assert tunnel.connections_in_use() == 3
    assert tunnel.acquire_slot("cross-pvl-residential", now=NIGHT) is None
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [(31, ".venv/bin/python -m visibilita_pa.products.at.discovery "
                                                            "residential --run all --parallel 3")])
    assert tunnel.connections_in_use() == 3  # L5 dell'imbuto: 3 connessioni, dal lato sicuro


def test_ladder_and_case_list_jobs_count(monkeypatch):
    """ops-pace-0.2: `map … --ladder` e run_cases_tunnel.py usano il tunnel senza slot (AT-M1): riempiono il tunnel."""
    ladder = ".venv/bin/python -m visibilita_pa.products.at.map build --run r --entities e.json --ladder --parallel 8"
    for cmd in (ladder, ".venv/bin/python tools/residential/run_cases_tunnel.py --parallel 8"):
        monkeypatch.setattr(tunnel, "_cmdlines", lambda cmd=cmd: [(41, cmd)])
        assert tunnel.connections_in_use() == 3, cmd
        assert tunnel.acquire_slot("countercheck", now=NIGHT) is None
    jobs = {".venv/bin/python -m visibilita_pa.products.at.map build --run r --entities e.json": 0,  # senza scala
            ".venv/bin/python -m visibilita_pa.products.at.map cross-pvl-residential --run r --ladder": 1,
            ".venv/bin/python visibilita_pa/products/at/map.py build --ladder": 3}
    for cmd, n in jobs.items():
        monkeypatch.setattr(tunnel, "_cmdlines", lambda cmd=cmd: [(42, cmd)])
        assert tunnel.connections_in_use() == n, cmd


def test_legacy_connections_except_fragments(monkeypatch):
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [
        (51, ".venv/bin/python tools/residential/countercheck.py run"),
        (52, ".venv/bin/python -m visibilita_pa.products.at.map build --run r --ladder")])
    assert tunnel.legacy_connections() == 6
    assert tunnel.legacy_connections(except_fragments=["countercheck.py run"]) == 3
    assert tunnel.legacy_connections(except_fragments=["map build"]) == 6  # solo frammenti di LEGACY_JOBS


def test_discovery_fragments_are_legacy_patterns():
    """I frammenti di discovery.TUNNEL_JOBS stanno in LEGACY_JOBS: l'L5 li esclude da `legacy_connections` senza
    contarli due volte."""
    import re
    from visibilita_pa.products.at import discovery as d
    patterns = {p for p, _, _ in tunnel.LEGACY_JOBS}
    assert {re.escape(p) for p, _ in d.TUNNEL_JOBS} | {re.escape("discovery residential")} <= patterns


def test_slot_expires_at_end_of_window():
    s = tunnel.acquire_slot("blacklist-check", now=NIGHT)
    assert s is not None
    assert not s.expired(NIGHT) and not s.should_yield(NIGHT)
    assert s.expired(DAY) and s.should_yield(DAY)  # alle 07:00 lo slot non vale più, anche col tunnel libero
    assert s.expired(datetime(2026, 12, 2, 7, 0, tzinfo=tunnel.TZ))
    s.release()


def test_pids_command(capsys):
    s = tunnel.acquire_slot("at-04-home", now=NIGHT)
    assert tunnel.main(["pids"]) == 0
    assert capsys.readouterr().out.split() == [str(os.getpid())]
    s.release()
    assert tunnel.main(["pids"]) == 0
    assert capsys.readouterr().out == ""


def _wait_marker(tmp_path, job, pid=None):
    d = tmp_path / tunnel.WAIT_SUBDIR
    d.mkdir(exist_ok=True)
    pid = pid or os.getpid()
    (d / f"{job}.{pid}.wait").write_text(json.dumps({"job": job, "pid": pid, "since": "x"}))


def test_priority_waiter_goes_first(tmp_path):
    _wait_marker(tmp_path, "countercheck")
    assert tunnel.acquire_slot("blacklist-check", now=NIGHT) is None
    _wait_marker(tmp_path, "map-ladder")  # i meno importanti non fermano nessuno
    (tmp_path / tunnel.WAIT_SUBDIR / f"countercheck.{os.getpid()}.wait").unlink()
    s = tunnel.acquire_slot("blacklist-check", now=NIGHT)
    assert s is not None
    s.release()
    _wait_marker(tmp_path, "countercheck", pid=999999999)  # processo morto: segnale ignorato
    s = tunnel.acquire_slot("blacklist-check", now=NIGHT)
    assert s is not None
    s.release()


def test_priority_table():
    order = ["countercheck", "cross-pvl-residential", "indicepa-recheck", "at-discovery-l5", "at-04-home",
             "blacklist-check", "map-ladder"]
    assert [j for j in tunnel.PRIORITY if j in order] == order
    assert tunnel.rank("countercheck") < tunnel.rank("map-ladder")
    with pytest.raises(ValueError):
        tunnel.acquire_slot("sconosciuto", now=NIGHT)
    assert {j for _, j, _ in tunnel.LEGACY_JOBS} <= set(tunnel.PRIORITY)


def test_wait_and_should_yield(tmp_path):
    low = [tunnel.acquire_slot("map-ladder", now=NIGHT) for _ in range(3)]
    assert all(low) and not low[0].should_yield(NIGHT)
    got = {}

    def waiter():
        got["slot"] = tunnel.acquire_slot("countercheck", wait=5, poll=0.05, now=NIGHT)

    t = threading.Thread(target=waiter)
    t.start()
    deadline = time.monotonic() + 3
    while not tunnel.waiters() and time.monotonic() < deadline:
        time.sleep(0.02)
    assert [w["job"] for w in tunnel.waiters()] == ["countercheck"]
    assert low[0].should_yield(NIGHT)  # un lavoro più importante aspetta e il tunnel è pieno
    assert tunnel.acquire_slot("blacklist-check", now=NIGHT) is None
    low[0].release()
    t.join(timeout=5)
    assert got["slot"] is not None and got["slot"].job == "countercheck"
    assert tunnel.waiters() == []  # segnale tolto
    for s in low[1:] + [got["slot"]]:
        s.release()


def test_status_without_slots():
    st = tunnel.status()
    assert st["connections_in_use"] == 0 and st["free"] == 3 and st["version"] == tunnel.TUNNEL_VERSION


def test_discovery_adds_slots(monkeypatch):
    from visibilita_pa.products.at import discovery as d

    class R:
        returncode = 1  # nessun processo legacy
    monkeypatch.setattr(d.subprocess, "run", lambda *a, **k: R())
    assert d.tunnel_connections_in_use() == 0
    a, b = tunnel.acquire_slot("at-04-home", now=NIGHT), tunnel.acquire_slot("blacklist-check", now=NIGHT)
    assert d.tunnel_connections_in_use() == 2
    a.release(), b.release()
    monkeypatch.setattr(tunnel, "slots_in_use", lambda base=None: 1 / 0)
    assert d.tunnel_connections_in_use() == d.TUNNEL_MAX  # slot illeggibili: tunnel pieno (fail closed)


def test_discovery_counts_unlisted_legacy_jobs(monkeypatch):
    """ops-pace-0.2: l'L5 conta `map … --ladder` e run_cases_tunnel.py (che i suoi TUNNEL_JOBS non conoscono), non
    conta due volte i suoi lavori e non conta se stesso."""
    from visibilita_pa.products.at import discovery as d

    class R:
        returncode = 1  # pgrep: nessun processo dei TUNNEL_JOBS
    monkeypatch.setattr(d.subprocess, "run", lambda *a, **k: R())
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [
        (61, "bash -c flock -n l5.lock nice .venv/bin/python -m visibilita_pa.products.at.discovery residential"),
        (62, ".venv/bin/python tools/residential/countercheck.py run")])  # contato da pgrep, qui no
    assert d.tunnel_connections_in_use() == 0
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [
        (63, ".venv/bin/python -m visibilita_pa.products.at.map build --run r --ladder")])
    assert d.tunnel_connections_in_use() == 3
    monkeypatch.setattr(tunnel, "legacy_connections", lambda except_fragments=(): 1 / 0)
    assert d.tunnel_connections_in_use() == d.TUNNEL_MAX  # illeggibili: tunnel pieno (fail closed)


# --- tools/ops/blacklist_check.py ------------------------------------------------------------------------------

spec = importlib.util.spec_from_file_location("blacklist_check", ROOT / "tools/ops/blacklist_check.py")
bc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bc)


def _rows():
    rows = []
    for i in range(30):
        rows.append({"verdict": "recovered", "host": f"ok{i}.example", "url": f"https://ok{i}.example/a",
                     "item_id": f"r{i}"})
        rows.append({"verdict": "recovered", "host": f"ok{i}.example", "url": f"https://ok{i}.example/b",
                     "item_id": f"r{i}b"})
        rows.append({"verdict": "datacenter_blocked", "host": f"ko{i}.example", "url": f"https://ko{i}.example/",
                     "item_id": f"d{i}"})
    return rows


def test_sample_is_deterministic():
    a = bc.build_sample(_rows(), 5, 3)
    b = bc.build_sample(list(reversed(_rows())), 5, 3)
    assert a == b
    groups = [s["group"] for s in a]
    assert groups.count("canary") == 5 and groups.count("blocked") == 3 and groups.count("control") == 2
    assert len({s["host"] for s in a}) == len(a)  # un URL per host


def _attempt(ok, kind=None):
    return {"accepted": ok, "kind": kind or ("ok" if ok else "network"), "status": 200 if ok else None}


def test_verdicts_and_alarm():
    sample = [{"group": "canary", "host": "a", "url": "https://a/", "baseline": "recovered"},
              {"group": "canary", "host": "b", "url": "https://b/", "baseline": "recovered"},
              {"group": "blocked", "host": "c", "url": "https://c/", "baseline": "datacenter_blocked"},
              {"group": "control", "host": "g", "url": "https://g/", "baseline": "control"}]
    server = {"https://a/": _attempt(True), "https://b/": _attempt(False, "waf"), "https://c/": _attempt(False), "https://g/": _attempt(True)}
    home = {"https://b/": _attempt(True), "https://c/": _attempt(False)}
    calls = []

    def fh(u):
        calls.append(u)
        return home[u]
    res = bc.run_check(sample, server.get, fh)
    v = {r["host"]: r["verdict"] for r in res["rows"]}
    assert v == {"a": "server_ok", "b": "server_blocked", "c": "blocked_everywhere", "g": "server_ok"}
    assert calls == ["https://b/", "https://c/"]  # da casa solo i respinti dal server, mai i controlli
    s = bc.summarize(res["rows"])
    assert s["alarm"] and s["new_blocks"] == ["b"] and s["controls_ok"]
    result = {"rows": res["rows"], "summary": s, "home": {"available": True}}
    assert bc.exit_code(result) == 1
    # senza casa: canary respinto ma non provato -> metà dei canary -> allarme prudente
    res2 = bc.run_check(sample, server.get, None, "out_of_window")
    s2 = bc.summarize(res2["rows"], previous={"rows": res["rows"]})
    assert res2["home_reason"] == "out_of_window"
    assert s2["alarm"] and s2["new_blocks"] == []
    assert {"host": "b", "group": "canary", "before": "server_blocked", "now": "server_ko_home_unmeasured"} \
        in s2["changes"]
    assert bc.exit_code({"rows": res2["rows"], "summary": s2, "home": {"available": False}}, home_required=True) == 3


def test_failed_controls_and_lost_tunnel():
    sample = [{"group": "canary", "host": "a", "url": "https://a/", "baseline": "recovered"},
              {"group": "canary", "host": "b", "url": "https://b/", "baseline": "recovered"},
              {"group": "control", "host": "g", "url": "https://g/", "baseline": "control"}]

    def fh(u):
        raise bc.TunnelLost(u)
    res = bc.run_check(sample, lambda u: _attempt(False), fh)
    assert res["home_reason"] == "tunnel_lost"
    assert [r["verdict"] for r in res["rows"]] == ["server_ko_home_unmeasured"] * 2 + ["control_failed"]
    s = bc.summarize(res["rows"])
    assert not s["controls_ok"]
    assert bc.exit_code({"rows": res["rows"], "summary": s, "home": {"available": False}}) == 2


class _FakeSlot:
    """Slot finto per home_fetcher: la finestra si chiude dopo `open_for` richieste."""

    def __init__(self, open_for=99, yield_after=99):
        self.calls, self.open_for, self.yield_after, self.released = 0, open_for, yield_after, False

    def expired(self):
        self.calls += 1
        return self.calls > self.open_for

    def should_yield(self):
        return self.calls > self.yield_after

    def release(self):
        self.released = True


class _Origin:
    id = "residential/test"


def _home_sample(n):
    return [{"group": "canary", "host": f"h{i}", "url": f"https://h{i}/", "baseline": "recovered"} for i in range(n)]


def test_home_stops_when_window_closes():
    """La finestra si guarda prima di ogni richiesta da casa: alle 07:00 la parte da casa si ferma e lo slot si libera."""
    slot, sent = _FakeSlot(open_for=2), []

    @contextmanager
    def pacer(host):
        yield

    def attempt(client, url, origin=None):
        sent.append(url)
        return _attempt(True)
    fh = bc.home_fetcher(slot, _Origin(), pacer, attempt, lambda: True)
    res = bc.run_check(_home_sample(4), lambda u: _attempt(False, "waf"), fh)
    assert sent == ["https://h0/", "https://h1/"] and slot.released
    assert res["home_reason"] == "window_closed"
    assert [r["verdict"] for r in res["rows"]] == ["server_blocked"] * 2 + ["server_ko_home_unmeasured"] * 2
    home = bc.home_summary(res, _Origin())
    assert home == {"available": False, "reason": "window_closed", "measured": 2, "origin_id": "residential/test"}


def test_home_yields_and_tunnel_lost():
    @contextmanager
    def pacer(host):
        yield
    slot = _FakeSlot(yield_after=1)
    fh = bc.home_fetcher(slot, _Origin(), pacer, lambda c, u, origin=None: _attempt(False), lambda: True)
    res = bc.run_check(_home_sample(3), lambda u: _attempt(False), fh)
    assert res["home_reason"] == "yielded" and slot.released
    assert sum(r["home"] is not None for r in res["rows"]) == 1
    slot = _FakeSlot()
    fh = bc.home_fetcher(slot, _Origin(), pacer, lambda c, u, origin=None: _attempt(False), lambda: False)
    res = bc.run_check(_home_sample(3), lambda u: _attempt(False), fh)
    assert res["home_reason"] == "tunnel_lost" and slot.released
    assert all(r["home"] is None for r in res["rows"])
    full = bc.run_check(_home_sample(1), lambda u: _attempt(True), None, "skipped")
    assert bc.home_summary(full) == {"available": False, "reason": "skipped", "measured": 0, "origin_id": ""}
    ok = bc.run_check(_home_sample(1), lambda u: _attempt(False), lambda u: _attempt(True))
    assert bc.home_summary(ok, _Origin())["available"] is True


def test_result_written_to_file(tmp_path):
    result = {"method_version": bc.METHOD, "ts": "2026-12-02T03:00:00Z", "rows": [], "summary": {}, "home": {}}
    p = bc.write_result(result, tmp_path)
    assert p.name == "check-20261202T030000Z.json"
    assert bc.load_previous(tmp_path)["ts"] == "2026-12-02T03:00:00Z"


def test_sample_has_only_pages():
    assert bc.is_page("https://a.it/") and bc.is_page("https://a.it/x/index.php?id=1") and bc.is_page("https://a.it/at")
    assert not bc.is_page("https://a.it/s3/allegati/pnrr.zip") and not bc.is_page("https://a.it/doc.PDF")
    rows = [{"verdict": "recovered", "host": "a.it", "url": "https://a.it/x.zip", "item_id": "1"},
            {"verdict": "recovered", "host": "b.it", "url": "https://b.it/at/", "item_id": "2"}]
    assert [s["host"] for s in bc.build_sample(rows, 5, 0, controls=())] == ["b.it"]
