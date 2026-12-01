"""Test senza rete di core/tunnel.py (W1-0: slot del tunnel residenziale, finestra, priorità) e di
tools/ops/blacklist_check.py (campione, verdetti, allarme)."""
import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core import tunnel  # noqa: E402

NIGHT = datetime(2026, 12, 2, 3, 0, tzinfo=tunnel.TZ)
DAY = datetime(2026, 12, 2, 12, 0, tzinfo=tunnel.TZ)


@pytest.fixture(autouse=True)
def _isolato(tmp_path, monkeypatch):
    """Slot in una cartella del test e nessun processo legacy (salvo dove il test li simula)."""
    monkeypatch.setattr(tunnel, "SLOT_DIR", tmp_path)
    monkeypatch.setattr(tunnel, "_cmdlines", lambda: [])


def test_finestra_notturna():
    assert tunnel.in_night_window(NIGHT)
    assert tunnel.in_night_window(datetime(2026, 12, 2, 0, 0, tzinfo=tunnel.TZ))
    assert not tunnel.in_night_window(datetime(2026, 12, 2, 7, 0, tzinfo=tunnel.TZ))
    assert not tunnel.in_night_window(datetime(2026, 12, 1, 23, 59, tzinfo=tunnel.TZ))
    # 23:30 UTC del 1/12 = 00:30 a Roma
    assert tunnel.in_night_window(datetime(2026, 12, 1, 23, 30, tzinfo=timezone.utc))


def test_fuori_finestra_nessuno_slot():
    assert tunnel.acquire_slot("blacklist-check", now=DAY) is None
    assert tunnel.slots_in_use() == 0


def test_tre_slot_e_il_quarto_rifiutato():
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


def test_slot_liberato_quando_il_processo_muore(tmp_path):
    code = ("import sys; sys.path.insert(0, sys.argv[1]); from datetime import datetime; from pathlib import Path; "
            "from visibilita_pa.core import tunnel; "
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


def test_lavori_legacy_contano(monkeypatch):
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


def _wait_marker(tmp_path, job, pid=None):
    d = tmp_path / tunnel.WAIT_SUBDIR
    d.mkdir(exist_ok=True)
    pid = pid or os.getpid()
    (d / f"{job}.{pid}.wait").write_text(json.dumps({"job": job, "pid": pid, "since": "x"}))


def test_priorita_chi_aspetta_passa_avanti(tmp_path):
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


def test_tabella_di_priorita():
    order = ["countercheck", "cross-pvl-residential", "indicepa-recheck", "at-discovery-l5", "at-04-home",
             "blacklist-check", "map-ladder"]
    assert [j for j in tunnel.PRIORITY if j in order] == order
    assert tunnel.rank("countercheck") < tunnel.rank("map-ladder")
    with pytest.raises(ValueError):
        tunnel.acquire_slot("sconosciuto", now=NIGHT)
    assert {j for _, j, _ in tunnel.LEGACY_JOBS} <= set(tunnel.PRIORITY)


def test_attesa_e_should_yield(tmp_path):
    low = [tunnel.acquire_slot("map-ladder", now=NIGHT) for _ in range(3)]
    assert all(low) and not low[0].should_yield()
    got = {}

    def waiter():
        got["slot"] = tunnel.acquire_slot("countercheck", wait=5, poll=0.05, now=NIGHT)

    t = threading.Thread(target=waiter)
    t.start()
    deadline = time.monotonic() + 3
    while not tunnel.waiters() and time.monotonic() < deadline:
        time.sleep(0.02)
    assert [w["job"] for w in tunnel.waiters()] == ["countercheck"]
    assert low[0].should_yield()  # un lavoro più importante aspetta e il tunnel è pieno
    assert tunnel.acquire_slot("blacklist-check", now=NIGHT) is None
    low[0].release()
    t.join(timeout=5)
    assert got["slot"] is not None and got["slot"].job == "countercheck"
    assert tunnel.waiters() == []  # segnale tolto
    for s in low[1:] + [got["slot"]]:
        s.release()


def test_status_senza_slot():
    st = tunnel.status()
    assert st["connections_in_use"] == 0 and st["free"] == 3 and st["version"] == tunnel.TUNNEL_VERSION


def test_discovery_somma_gli_slot(monkeypatch):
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


def test_campione_deterministico():
    a = bc.build_sample(_rows(), 5, 3)
    b = bc.build_sample(list(reversed(_rows())), 5, 3)
    assert a == b
    groups = [s["group"] for s in a]
    assert groups.count("canary") == 5 and groups.count("blocked") == 3 and groups.count("control") == 2
    assert len({s["host"] for s in a}) == len(a)  # un URL per host


def att(ok, kind=None):
    return {"accepted": ok, "kind": kind or ("ok" if ok else "network"), "status": 200 if ok else None}


def test_verdetti_e_allarme():
    sample = [{"group": "canary", "host": "a", "url": "https://a/", "baseline": "recovered"},
              {"group": "canary", "host": "b", "url": "https://b/", "baseline": "recovered"},
              {"group": "blocked", "host": "c", "url": "https://c/", "baseline": "datacenter_blocked"},
              {"group": "control", "host": "g", "url": "https://g/", "baseline": "control"}]
    server = {"https://a/": att(True), "https://b/": att(False, "waf"), "https://c/": att(False), "https://g/": att(True)}
    home = {"https://b/": att(True), "https://c/": att(False)}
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


def test_controlli_falliti_e_tunnel_perso():
    sample = [{"group": "canary", "host": "a", "url": "https://a/", "baseline": "recovered"},
              {"group": "canary", "host": "b", "url": "https://b/", "baseline": "recovered"},
              {"group": "control", "host": "g", "url": "https://g/", "baseline": "control"}]

    def fh(u):
        raise bc.TunnelLost(u)
    res = bc.run_check(sample, lambda u: att(False), fh)
    assert res["home_reason"] == "tunnel_lost"
    assert [r["verdict"] for r in res["rows"]] == ["server_ko_home_unmeasured"] * 2 + ["control_failed"]
    s = bc.summarize(res["rows"])
    assert not s["controls_ok"]
    assert bc.exit_code({"rows": res["rows"], "summary": s, "home": {"available": False}}) == 2


def test_esito_scritto_su_file(tmp_path):
    result = {"method_version": bc.METHOD, "ts": "2026-12-02T03:00:00Z", "rows": [], "summary": {}, "home": {}}
    p = bc.write_result(result, tmp_path)
    assert p.name == "check-20261202T030000Z.json"
    assert bc.load_previous(tmp_path)["ts"] == "2026-12-02T03:00:00Z"


def test_solo_pagine_nel_campione():
    assert bc.is_page("https://a.it/") and bc.is_page("https://a.it/x/index.php?id=1") and bc.is_page("https://a.it/at")
    assert not bc.is_page("https://a.it/s3/allegati/pnrr.zip") and not bc.is_page("https://a.it/doc.PDF")
    rows = [{"verdict": "recovered", "host": "a.it", "url": "https://a.it/x.zip", "item_id": "1"},
            {"verdict": "recovered", "host": "b.it", "url": "https://b.it/at/", "item_id": "2"}]
    assert [s["host"] for s in bc.build_sample(rows, 5, 0, controls=())] == ["b.it"]
