"""Stall watchdog of the residential counter-check (W1-1, OPS-04): alive but the DB does not advance for 40 min
inside the night window -> alarm in health.json, stop; scripts/jobs_watchdog.sh starts it again."""
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("countercheck_wd", ROOT / "tools/residential/countercheck.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)

NIGHT_UTC = datetime(2026, 12, 2, 2, 0, tzinfo=timezone.utc)  # 03:00 Europe/Rome


@pytest.fixture
def run(tmp_path, monkeypatch):
    """A fake run: its own lock, DB and health.json in tmp, never the real ones."""
    monkeypatch.setattr(cc, "WORK", tmp_path)
    monkeypatch.setattr(cc, "DB", tmp_path / "countercheck-2026-11.sqlite")
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    monkeypatch.setattr(cc, "HEALTH", tmp_path / "health.json")
    c = sqlite3.connect(cc.DB)
    c.execute("CREATE TABLE results(source TEXT, item_id TEXT, ts TEXT)")
    c.execute("INSERT INTO results VALUES('s', '1', ?)", ((NIGHT_UTC - timedelta(hours=2)).isoformat(),))
    c.commit()
    c.close()
    # a process that looks like the counter-check and holds the run lock, like the watchdog's flock wrapper
    script = tmp_path / "countercheck.py"
    script.write_text("import fcntl, sys, time\nf = open(sys.argv[2], 'a')\nfcntl.flock(f, fcntl.LOCK_EX)\n"
                      "print('ok', flush=True)\ntime.sleep(600)\n")
    p = subprocess.Popen([sys.executable, str(script), "run", str(cc.LOCK)], stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "ok"
    yield p
    if p.poll() is None:
        p.kill()
    p.wait(timeout=10)


def test_stall_raises_the_alarm_and_stops_the_process(run):
    assert cc.run_processes() == [run.pid]
    h = cc.health(stall_minutes=0, restart=True, now_dt=NIGHT_UTC)
    assert h["status"] == "stalled" and h["alarm"] and h["action"] == "stopped"
    assert run.wait(timeout=10) != 0 and cc.lock_holders(cc.LOCK) == []  # the watchdog can start it again
    saved = json.loads(cc.HEALTH.read_text())
    assert saved["status"] == "stalled" and saved["alarms"][-1]["kind"] == "stalled"
    assert saved["alarms"][-1]["minutes_since_last_result"] == 120.0 and saved["alarms"][-1]["pids"] == [run.pid]


def test_recent_result_or_young_process_is_ok(run):
    c = sqlite3.connect(cc.DB)
    c.execute("INSERT INTO results VALUES('s', '2', ?)", ((NIGHT_UTC - timedelta(minutes=5)).isoformat(),))
    c.commit()
    c.close()
    assert cc.health(stall_minutes=40, restart=True, now_dt=NIGHT_UTC)["status"] == "ok"
    h = cc.health(stall_minutes=40, restart=True, now_dt=NIGHT_UTC + timedelta(hours=3))
    assert h["status"] == "ok"  # stale DB, but the process is seconds old (just restarted)
    assert run.poll() is None


def test_outside_the_window_never_stops(run):
    h = cc.health(stall_minutes=0, restart=True, now_dt=NIGHT_UTC.replace(hour=12))
    assert h["status"] == "running_outside_window" and not h["alarm"] and run.poll() is None


def test_idle_and_alarm_history_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(cc, "WORK", tmp_path)
    monkeypatch.setattr(cc, "DB", tmp_path / "none.sqlite")
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    monkeypatch.setattr(cc, "HEALTH", tmp_path / "health.json")
    cc.HEALTH.write_text(json.dumps({"alarms": [{"kind": "stalled", "ts": "x"}] * 25}))
    early = datetime(2026, 12, 1, 23, 20, tzinfo=timezone.utc)  # 00:20 Europe/Rome: the run may still be starting
    h = cc.health(now_dt=early, tunnel_check=lambda: True)
    assert h["status"] == "idle" and h["pids"] == [] and not h["alarm"] and len(h["alarms"]) == 19


def test_not_running_inside_the_window_is_an_alarm(tmp_path, monkeypatch):
    """Verification of 2/12: no process at 03:00 and no result for 2 h (a version that dies at start, a tunnel down
    all night) -> alarm not_running, no action; a recent result or the .finished -> no alarm."""
    monkeypatch.setattr(cc, "WORK", tmp_path)
    monkeypatch.setattr(cc, "DB", tmp_path / "countercheck-2026-11.sqlite")
    monkeypatch.setattr(cc, "LOCK", tmp_path / "countercheck.lock")
    monkeypatch.setattr(cc, "HEALTH", tmp_path / "health.json")
    c = sqlite3.connect(cc.DB)
    c.execute("CREATE TABLE results(source TEXT, item_id TEXT, ts TEXT)")
    c.execute("INSERT INTO results VALUES('s', '1', ?)", ((NIGHT_UTC - timedelta(hours=2)).isoformat(),))
    c.commit()
    h = cc.health(now_dt=NIGHT_UTC, tunnel_check=lambda: False)
    assert h["status"] == "not_running" and h["alarm"] and h["action"] == "none"
    assert h["alarms"][-1]["kind"] == "not_running" and h["alarms"][-1]["tunnel_port_open"] is False
    c.execute("INSERT INTO results VALUES('s', '2', ?)", ((NIGHT_UTC - timedelta(minutes=10)).isoformat(),))
    c.commit()
    c.close()
    assert cc.health(now_dt=NIGHT_UTC, tunnel_check=lambda: True)["status"] == "idle"
    (tmp_path / "countercheck-2026-11.finished").touch()
    assert cc.health(now_dt=NIGHT_UTC + timedelta(hours=2), tunnel_check=lambda: True)["status"] == "finished"


def test_watchdog_script_checks_health_before_restarting():
    sh = (ROOT / "scripts" / "jobs_watchdog.sh").read_text()
    i = sh.index("countercheck.py health")
    assert i < sh.index("job residential-countercheck-2026-11") and "--restart" in sh[i:i + 200]
    j = sh.index("job residential-countercheck-2026-11")
    assert "countercheck.py run --until 07:00 --screenshots none" in sh[j:j + 300]  # screenshots after the .finished
    assert subprocess.run(["bash", "-n", str(ROOT / "scripts" / "jobs_watchdog.sh")]).returncode == 0
