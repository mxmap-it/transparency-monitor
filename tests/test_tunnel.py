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
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core import tunnel  # noqa: E402


@pytest.fixture(autouse=True)
def _no_live_window_extension(monkeypatch, tmp_path):
    """I test non leggono la finestra estesa vera del server (lavoro/residential/window-extension.json)."""
    monkeypatch.setattr(tunnel, "WINDOW_EXTENSION", tmp_path / "no-window-extension.json")

NIGHT = datetime(2026, 12, 2, 3, 0, tzinfo=tunnel.TZ)
DAY = datetime(2026, 12, 2, 12, 0, tzinfo=tunnel.TZ)


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    """Slot in una cartella del test e nessun processo legacy (salvo dove il test li simula). Per i test delle regole
    0.1-0.3 la controprova è finita e ogni lavoro può tenere fino a 3 slot; i test della regola g1 (ops-pace-0.4)
    rimettono i valori veri."""
    monkeypatch.setattr(tunnel, "SLOT_DIR", tmp_path)
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [])
    monkeypatch.setattr(tunnel, "DEFAULT_JOB_SLOTS", tunnel.MAX_CONNECTIONS)
    (tmp_path / tunnel.COUNTERCHECK_MARKER).touch()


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
    """run_cases_tunnel.py usa il tunnel senza slot: riempie il tunnel. `map … --ladder` dalla at-map-0.4 prende uno
    slot per ogni prova da casa: non è più un lavoro legacy (4/12; prima bloccava tutto il progetto durante la build)."""
    ladder = ".venv/bin/python -m visibilita_pa.products.at.map build --run r --entities e.json --ladder --parallel 8"
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [(40, ladder)])
    assert tunnel.connections_in_use() == 0
    for cmd in (".venv/bin/python tools/residential/run_cases_tunnel.py --parallel 8",):
        monkeypatch.setattr(tunnel, "_cmdlines", lambda cmd=cmd: [(41, cmd)])
        assert tunnel.connections_in_use() == 3, cmd
        assert tunnel.acquire_slot("countercheck", now=NIGHT) is None
    jobs = {".venv/bin/python -m visibilita_pa.products.at.map build --run r --entities e.json": 0,  # senza scala
            ".venv/bin/python -m visibilita_pa.products.at.map cross-pvl-residential --run r --ladder": 1,
            ".venv/bin/python visibilita_pa/products/at/map.py build --ladder": 0}
    for cmd, n in jobs.items():
        monkeypatch.setattr(tunnel, "_cmdlines", lambda cmd=cmd: [(42, cmd)])
        assert tunnel.connections_in_use() == n, cmd


def test_legacy_connections_except_fragments(monkeypatch):
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [
        (51, ".venv/bin/python tools/residential/countercheck.py run"),
        (52, ".venv/bin/python -m visibilita_pa.products.at.map build --run r --ladder")])
    assert tunnel.legacy_connections() == 3  # la build con --ladder prende slot (at-map-0.4): non conta
    assert tunnel.legacy_connections(except_fragments=["countercheck.py run"]) == 0
    assert tunnel.legacy_connections(except_fragments=["map build"]) == 3  # solo frammenti di LEGACY_JOBS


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
    order = ["countercheck", "cross-pvl-residential", "indicepa-recheck", "at-04-home", "at-discovery-l5",
             "d7-second-origin", "map-ladder", "foia-l5"]  # ordine di D8 (g1, Fabio 2/12)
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
        (63, ".venv/bin/python tools/residential/run_cases_tunnel.py --parallel 8")])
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

    def consume(self, n=1):  # ops-pace-0.4: tetto della notte (g1), qui sempre libero
        return True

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


# --- regola g1 di D8 (ops-pace-0.4): dopo la controprova, uno slot per lavoro, tetto di 2.800 URL per notte -----------

def test_g1_waits_for_countercheck_finished(tmp_path):
    (tmp_path / tunnel.COUNTERCHECK_MARKER).unlink()
    assert tunnel.gate_reason("at-discovery-l5", NIGHT) == "countercheck_not_finished"
    assert tunnel.acquire_slot("at-discovery-l5", now=NIGHT) is None
    assert tunnel.acquire_slot("map-ladder", now=NIGHT) is None
    s = tunnel.acquire_slot("countercheck", now=NIGHT)  # approvata il 24/11: non aspetta se stessa
    assert s is not None
    s.release()
    (tmp_path / tunnel.COUNTERCHECK_MARKER).touch()
    s = tunnel.acquire_slot("at-discovery-l5", now=NIGHT)
    assert s is not None
    s.release()


def test_g1_one_slot_per_job(monkeypatch):
    monkeypatch.setattr(tunnel, "DEFAULT_JOB_SLOTS", 1)
    a = tunnel.acquire_slot("at-04-home", now=NIGHT)
    assert a is not None
    assert tunnel.acquire_slot("at-04-home", now=NIGHT) is None  # il secondo slot dello stesso lavoro no
    b = tunnel.acquire_slot("foia-l5", now=NIGHT)
    assert b is not None  # un altro lavoro sì, entro le 3 connessioni
    a.release(), b.release()
    cc = [tunnel.acquire_slot("countercheck", now=NIGHT) for _ in range(3)]
    assert all(cc)  # la controprova tiene i suoi 3 fili
    for s in cc:
        s.release()


def test_g1_night_cap_shared(monkeypatch):
    monkeypatch.setattr(tunnel, "NIGHT_URL_CAP", 10)
    a = tunnel.acquire_slot("at-04-home", now=NIGHT)
    b = tunnel.acquire_slot("at-discovery-l5", now=NIGHT)
    assert a.consume(6, NIGHT) and not a.should_yield(NIGHT)
    assert not b.consume(5, NIGHT)  # 6 + 5 > 10: rifiutato tutto, niente registrato
    assert b.consume(4, NIGHT)
    nb = tunnel.night_budget(NIGHT)
    assert nb["used"] == 10 and nb["remaining"] == 0 and nb["jobs"] == {"at-04-home": 6, "at-discovery-l5": 4}
    assert nb["refused"] == {"at-discovery-l5": 5} and nb["night"] == "2026-12-02"
    assert not a.consume(1, NIGHT) and a.should_yield(NIGHT) and b.should_yield(NIGHT)
    a.release(), b.release()
    assert tunnel.gate_reason("foia-l5", NIGHT) == "night_cap_reached"
    assert tunnel.acquire_slot("foia-l5", now=NIGHT) is None
    # la notte dopo il registro riparte da zero
    tomorrow = datetime(2026, 12, 3, 1, 0, tzinfo=tunnel.TZ)
    assert tunnel.night_budget(tomorrow)["remaining"] == 10
    s = tunnel.acquire_slot("foia-l5", now=tomorrow)
    assert s is not None
    s.release()


def test_g1_countercheck_counted_never_refused(monkeypatch):
    monkeypatch.setattr(tunnel, "NIGHT_URL_CAP", 5)
    cc = tunnel.acquire_slot("countercheck", now=NIGHT)
    for _ in range(7):
        cc.record(1, NIGHT)  # oltre il tetto: si registra, non si rifiuta
    assert cc.consume(1, NIGHT) and not cc.should_yield(NIGHT)
    nb = tunnel.night_budget(NIGHT)
    assert nb["used"] == 8 and nb["jobs"] == {"countercheck": 8}
    cc.release()
    assert tunnel.acquire_slot("at-discovery-l5", now=NIGHT) is None  # la notte della fine: agli altri il residuo


def test_g1_outside_window_nothing_recorded():
    assert not tunnel.consume("at-04-home", 1, now=DAY)
    assert tunnel.night_budget(DAY)["remaining"] == 0 and tunnel.night_of(DAY) is None
    assert not list((tunnel.SLOT_DIR / tunnel.BUDGET_SUBDIR).glob("*.json")) if (
        tunnel.SLOT_DIR / tunnel.BUDGET_SUBDIR).exists() else True


def test_g1_cap_under_concurrency(monkeypatch):
    """Molti fili insieme non superano il tetto (decisione sotto lock)."""
    monkeypatch.setattr(tunnel, "NIGHT_URL_CAP", 50)
    granted = []

    def take():
        for _ in range(20):
            if tunnel.consume("map-ladder", 1, now=NIGHT):
                granted.append(1)
    ts = [threading.Thread(target=take) for _ in range(6)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert len(granted) == 50 and tunnel.night_budget(NIGHT)["used"] == 50


def test_g1_l5_takes_one_slot_after_countercheck(tmp_path, monkeypatch, capsys):
    """L5 dell'imbuto (ops-pace-0.4): senza il `.finished` della controprova niente slot e rc 3; con il marcatore uno
    slot solo, liberato alla fine; il Pacer dell'L5 registra ogni richiesta nel tetto della notte."""
    import sqlite3
    from types import SimpleNamespace
    from visibilita_pa.products.at import discovery as d
    monkeypatch.setattr(tunnel, "DEFAULT_JOB_SLOTS", 1)
    monkeypatch.setattr(tunnel, "in_night_window", lambda now=None: True)
    monkeypatch.setattr(d, "in_night_window", lambda now=None: True)
    monkeypatch.setattr(d, "tunnel_ok", lambda: (True, "203.0.113.1"))

    def empty_db():
        c = sqlite3.connect(":memory:")
        c.execute("CREATE TABLE queue(run, entity_id, level, reason, queued, done)")
        return c
    monkeypatch.setattr(d, "db", empty_db)
    monkeypatch.setattr(d, "Store", lambda: SimpleNamespace())
    a = SimpleNamespace(run="all", parallel=3, limit=0, smoke=False)
    (tmp_path / tunnel.COUNTERCHECK_MARKER).unlink()
    assert d.cmd_residential(a) == 3
    assert "countercheck_not_finished" in capsys.readouterr().out
    (tmp_path / tunnel.COUNTERCHECK_MARKER).touch()
    assert d.cmd_residential(a) == 0  # coda vuota: finito
    out = capsys.readouterr().out
    assert "parallel=1" in out and "slot=1" in out
    assert tunnel.slots_in_use() == 0  # slot liberato

    class P:
        def __call__(self, host):
            return host

        def key_for(self, host):
            return "k:" + host
    s = tunnel.acquire_slot(d.L5_JOB, now=NIGHT)
    cp = d._CountingPacer(P(), s)
    monkeypatch.setattr(tunnel, "night_of", lambda now=None: "2026-12-02")
    assert cp("a.it") == "a.it" and cp("b.it") == "b.it" and cp.key_for("x") == "k:x"
    assert tunnel.night_budget(NIGHT)["jobs"] == {d.L5_JOB: 2}
    s.release()


# --- ops-pace-0.4, 2/12 sera: cross-pvl-residential e ripassi indicepa (rc97) agli slot e al tetto della notte --------

def test_admit_url_reasons(monkeypatch):
    monkeypatch.setattr(tunnel, "DEFAULT_JOB_SLOTS", 1)
    monkeypatch.setattr(tunnel, "NIGHT_URL_CAP", 3)
    s = tunnel.acquire_slot("indicepa-recheck", now=NIGHT)
    assert s.admit_url(now=NIGHT) == "" and s.admit_url(2, NIGHT) == ""
    assert tunnel.night_budget(NIGHT)["jobs"] == {"indicepa-recheck": 3}
    assert s.admit_url(now=NIGHT) == "night_cap"
    assert s.admit_url(now=DAY) == "window_closed"
    s.release()
    monkeypatch.setattr(tunnel, "NIGHT_URL_CAP", 100)
    low = tunnel.acquire_slot("foia-l5", now=NIGHT)
    others = [tunnel.acquire_slot(j, now=NIGHT) for j in ("map-ladder", "blacklist-check")]
    tunnel.SLOT_DIR.joinpath(tunnel.WAIT_SUBDIR).mkdir(exist_ok=True)
    tunnel.SLOT_DIR.joinpath(tunnel.WAIT_SUBDIR, "w.wait").write_text(
        json.dumps({"job": "indicepa-recheck", "pid": os.getpid()}))
    assert low.admit_url(now=NIGHT) == "yielded"  # tunnel pieno e un lavoro più importante aspetta: niente URL
    assert tunnel.night_budget(NIGHT)["jobs"] == {"indicepa-recheck": 3}
    for x in [low, *others]:
        x.release()


def _expand_db(path):
    import sqlite3
    c = sqlite3.connect(path)
    c.executescript("""CREATE TABLE entities(cf TEXT PRIMARY KEY, name TEXT, category TEXT, region TEXT, status TEXT,
                         first_seen TEXT, last_seen TEXT);
      CREATE TABLE facts(cf TEXT, field TEXT, value TEXT, source TEXT, confidence TEXT, first_seen TEXT, last_seen TEXT,
                         PRIMARY KEY (cf, field, value, source));
      CREATE TABLE log(ts TEXT, cf TEXT, field TEXT, value TEXT, source TEXT, action TEXT);""")
    ts = "2026-11-26T01:00:00Z"
    for cf, name in (("00000000001", "ACQUE LOMBARDE SPA"), ("00000000002", "COMUNE DI PROVA"),
                     ("00000000003", "ALTRO ENTE")):
        c.execute("INSERT INTO entities VALUES (?,?,?,?,?,?,?)", (cf, name, "", "", "", ts, ts))
    rows = [("00000000001", "website", "https://a.example", "anac", "candidate"),
            ("00000000001", "site_check", "error curl_rc97 @https://a.example", "confirm_crawl_residential2", "measured"),
            ("00000000002", "website", "https://b.example", "anac", "candidate"),
            ("00000000002", "site_check", "error curl_rc97 @https://b.example", "confirm_crawl_residential2", "measured"),
            ("00000000003", "site_check", "error curl_rc28 @https://c.example", "confirm_crawl_residential2", "measured"),
            ("00000000001", "control_check", "error curl_rc97 @https://a.example", "site_crawl_residential2", "measured"),
            ("00000000001", "obligation_class", "controllo_pubblico", "mef_census_2023", "measured")]
    for r in rows:
        c.execute("INSERT INTO facts VALUES (?,?,?,?,?,?,?)", (*r, ts, ts))
    c.commit()
    c.close()


def _facts(path, field):
    import sqlite3
    c = sqlite3.connect(path)
    try:
        return {(cf, v, s) for cf, v, s in c.execute("SELECT cf, value, source FROM facts WHERE field=?", (field,))}
    finally:
        c.close()


@pytest.fixture
def indicepa(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "tools" / "indicepa_expand"))
    import confirm_sites as cs
    import validate_control as vc
    monkeypatch.setattr(tunnel, "DEFAULT_JOB_SLOTS", 1)
    monkeypatch.setattr(tunnel, "in_night_window", lambda now=None: True)
    monkeypatch.setattr(cs, "tunnel_ok", lambda socks: True)
    monkeypatch.setattr(cs.time, "sleep", lambda s: None)
    monkeypatch.setattr(vc.time, "sleep", lambda s: None)
    db = tmp_path / "expand.sqlite"
    _expand_db(db)
    return cs, vc, db


def test_indicepa_rc97_takes_slot_and_counts(indicepa, monkeypatch):
    """--recheck-rc97: uno slot `indicepa-recheck`, un URL del tetto per sito, copia del DB prima di scrivere, solo le
    righe rc97 del ripasso precedente, stessi controlli (fonte residential3); slot liberato alla fine."""
    cs, vc, db = indicepa
    pages = {"https://a.example": ("acque lombarde spa 00000000001", ""), "https://b.example": ("", "curl_rc97")}
    seen = []

    def fake_fetch(url, socks="", insecure=False):
        seen.append((url, tunnel.slots_in_use(), tunnel.held_slots()[0]["job"]))
        return pages[url]
    monkeypatch.setattr(cs, "fetch", fake_fetch)
    assert cs.main(["--recheck-rc97", "--db", str(db), "--limit", "100"]) == 0
    assert seen == [("https://a.example", 1, "indicepa-recheck"), ("https://b.example", 1, "indicepa-recheck")]
    assert tunnel.slots_in_use() == 0
    assert tunnel.night_budget()["jobs"] == {"indicepa-recheck": 2}
    assert (db.parent / cs.RC97_BACKUP).exists()
    checks = _facts(db, "site_check")
    assert ("00000000001", "match_cf @https://a.example", "confirm_crawl_residential3") in checks
    assert ("00000000002", "error curl_rc97 @https://b.example", "confirm_crawl_residential3") in checks
    assert ("00000000003", "error curl_rc28 @https://c.example", "confirm_crawl_residential2") in checks  # non rc97
    assert ("00000000001", "datacenter_blocked", "confirm_crawl_residential3") in _facts(db, "site_access_scope")
    seen.clear()
    assert cs.main(["--recheck-rc97", "--db", str(db)]) == 0 and seen == []  # una riprova sola

    monkeypatch.setattr(vc, "fetch", lambda url, socks="": ("<a>Società trasparente</a>", ""))
    assert vc.main(["--recheck-rc97", "--db", str(db)]) == 0
    assert ("00000000001", "confirmed societa_trasparente @https://a.example", "site_crawl_residential3") in \
        _facts(db, "control_check")
    assert tunnel.night_budget()["jobs"] == {"indicepa-recheck": 3} and tunnel.slots_in_use() == 0


def test_indicepa_recheck_stops_without_slot_or_budget(indicepa, monkeypatch, tmp_path):
    """Controprova non finita: rc 2, nessun sito mandato, DB intatto e niente copia. Tetto della notte esaurito a metà:
    rc 2 al sito successivo, che resta in coda col suo esito di prima."""
    cs, vc, db = indicepa
    called = []
    monkeypatch.setattr(cs, "fetch", lambda url, socks="", insecure=False: called.append(url) or ("", "curl_rc97"))
    before = _facts(db, "site_check")
    (tmp_path / tunnel.COUNTERCHECK_MARKER).unlink()
    assert cs.main(["--recheck-rc97", "--db", str(db)]) == 2
    assert vc.main(["--recheck-rc97", "--db", str(db)]) == 2
    assert called == [] and _facts(db, "site_check") == before and not (db.parent / cs.RC97_BACKUP).exists()
    (tmp_path / tunnel.COUNTERCHECK_MARKER).touch()
    monkeypatch.setattr(tunnel, "NIGHT_URL_CAP", 1)
    assert cs.main(["--recheck-rc97", "--db", str(db)]) == 2
    assert called == ["https://a.example"] and tunnel.slots_in_use() == 0
    after = _facts(db, "site_check")
    assert ("00000000002", "error curl_rc97 @https://b.example", "confirm_crawl_residential2") in after
    assert tunnel.night_budget()["used"] == 1 and tunnel.night_budget()["refused"] == {}  # tetto già pieno: nulla chiesto


def test_indicepa_datacenter_pass_takes_no_slot(indicepa, monkeypatch, tmp_path):
    """Il crawl dal server (senza opzioni via casa) non tocca il tunnel: nessuno slot, nessun URL nel tetto."""
    cs, vc, db = indicepa
    (tmp_path / tunnel.COUNTERCHECK_MARKER).unlink()  # anche senza controprova finita
    monkeypatch.setattr(cs, "fetch", lambda url, socks="", insecure=False: ("", "URLError: x"))
    import sqlite3
    c = sqlite3.connect(db)
    c.execute("INSERT INTO entities VALUES ('00000000004','NUOVO ENTE','','','','t','t')")
    c.execute("INSERT INTO facts VALUES ('00000000004','website','https://d.example','anac','candidate','t','t')")
    c.commit()
    c.close()
    assert cs.main(["--db", str(db)]) == 0
    assert ("00000000004", "error URLError: x @https://d.example", "confirm_crawl") in _facts(db, "site_check")
    assert tunnel.night_budget()["used"] == 0


def test_cross_pvl_residential_takes_slot_and_counts(tmp_path, monkeypatch, capsys):
    """map cross-pvl-residential: uno slot `cross-pvl-residential`, un URL del tetto per coppia (robots.txt da casa
    registrato, mai rifiutato); senza slot o a tetto raggiunto rc 2 e la coppia resta da fare."""
    import sqlite3
    from types import SimpleNamespace
    from visibilita_pa.core import origins
    from contextlib import nullcontext
    from visibilita_pa.core import clients
    from visibilita_pa.products.at import map as atmap
    monkeypatch.setattr(tunnel, "DEFAULT_JOB_SLOTS", 1)
    monkeypatch.setattr(tunnel, "in_night_window", lambda now=None: True)
    monkeypatch.setattr(atmap, "WORK", tmp_path / "at-map")
    monkeypatch.setattr(atmap, "Pacer", lambda: (lambda host: nullcontext()))  # niente DB del ritmo condiviso
    cc = sqlite3.connect(tmp_path / "cc.sqlite")
    cc.execute("CREATE TABLE results(item_id TEXT, source TEXT, verdict TEXT)")
    pairs = [("E1", "https://a.example/at"), ("E2", "https://b.example/trasparenza")]
    for eid, url in pairs:
        cc.execute("INSERT INTO results VALUES (?,?,?)", (f"{eid}|{url}", "cross-pvl", "datacenter_blocked"))
    cc.commit()
    cc.close()
    c = atmap.db("r")
    for eid, url in pairs:
        c.execute("INSERT INTO pairs_done VALUES (?,?,?,?)", (eid, url, "waf_blocked", "t"))
    c.commit()
    monkeypatch.setattr(origins, "first_residential_available", lambda: origins.residential("fabio"))
    sent = []

    def fake_attempt(client, url, origin=None, **kw):
        sent.append((url, tunnel.held_slots()[0]["job"]))
        return clients.normalize("bot", {"status": 200, "titolo": "Amministrazione trasparente", "byte": 50000, "finale": url})
    monkeypatch.setattr(atmap.clients, "attempt", fake_attempt)
    monkeypatch.setattr(atmap.checks, "curl", lambda *a, **k: {"status": 404})
    a = SimpleNamespace(run="r", countercheck_db=str(tmp_path / "cc.sqlite"), limit=0)
    outcomes = lambda: dict(((e, u), o) for e, u, o in atmap.db("r").execute("SELECT entity_id, url, outcome FROM pairs_done"))  # noqa: E731

    (tmp_path / tunnel.COUNTERCHECK_MARKER).unlink()
    assert atmap.cmd_cross_pvl_residential(a) == 2 and sent == []
    assert "countercheck_not_finished" in capsys.readouterr().out
    (tmp_path / tunnel.COUNTERCHECK_MARKER).touch()
    monkeypatch.setattr(tunnel, "NIGHT_URL_CAP", 2)  # coppia 1 + robots.txt di a.example: la coppia 2 non parte
    assert atmap.cmd_cross_pvl_residential(a) == 2
    assert sent == [("https://a.example/at", "cross-pvl-residential")] and tunnel.slots_in_use() == 0
    o = outcomes()
    assert o[("E1", "https://a.example/at")] == "at_section_added_residential"
    assert o[("E2", "https://b.example/trasparenza")] == "waf_blocked"
    nb = tunnel.night_budget()
    assert nb["jobs"] == {"cross-pvl-residential": 2} and nb["refused"] == {}
    monkeypatch.setattr(tunnel, "NIGHT_URL_CAP", 100)
    assert atmap.cmd_cross_pvl_residential(a) == 0  # riprende dalla coppia lasciata
    assert outcomes()[("E2", "https://b.example/trasparenza")] == "at_section_added_residential"
    assert tunnel.night_budget()["jobs"] == {"cross-pvl-residential": 4}


def test_max_connections_from_window_extension(tmp_path, monkeypatch):
    """Fabio 12/12: con la finestra H24 aperta il tetto si alza (max_connections del file), mai oltre il soffitto;
    a finestra chiusa, senza campo o con `now` dei test resta MAX_CONNECTIONS."""
    ext = tmp_path / "ext.json"
    monkeypatch.setattr(tunnel, "WINDOW_EXTENSION", ext)
    assert tunnel.max_connections() == tunnel.MAX_CONNECTIONS  # nessun file
    now = datetime.now(tunnel.TZ)
    span = {"from": (now - timedelta(hours=1)).isoformat(), "until": (now + timedelta(hours=1)).isoformat()}
    ext.write_text(json.dumps(span))
    assert tunnel.max_connections() == tunnel.MAX_CONNECTIONS  # finestra senza campo
    ext.write_text(json.dumps({**span, "max_connections": 24}))
    assert tunnel.max_connections() == 24
    assert len(tunnel.slot_paths()) == 24
    assert tunnel.job_slots("countercheck") == 24 and tunnel.job_slots("foia-l5") == tunnel.DEFAULT_JOB_SLOTS
    assert tunnel.max_connections(NIGHT) == tunnel.MAX_CONNECTIONS  # ora dei test: mai il file
    ext.write_text(json.dumps({**span, "max_connections": 500}))
    assert tunnel.max_connections() == tunnel.MAX_CONNECTIONS_CEILING
    ext.write_text(json.dumps({"from": (now - timedelta(hours=2)).isoformat(),
                               "until": (now - timedelta(hours=1)).isoformat(), "max_connections": 24}))
    assert tunnel.max_connections() == tunnel.MAX_CONNECTIONS  # finestra scaduta
