"""Registro unico dei lavori (pipeline/jobs.json, T-008) e stato per «Lavori in corso» (tools/build_status.py)."""
import importlib.util
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_status_jobs", ROOT / "tools/build_status.py")
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)
JOBS = json.loads((ROOT / "pipeline/jobs.json").read_text(encoding="utf-8"))
KINDS = set(JOBS["kinds"])


def test_every_watchdog_job_is_in_the_registry():
    text = (ROOT / "scripts/jobs_watchdog.sh").read_text(encoding="utf-8")
    names = set(re.findall(r"^\s*(?:.*&&\s*)?(?:script_)?job ([a-z0-9-]+) ", text, re.M))
    names |= set(re.findall(r"^\s+(?:script_)?job ([a-z0-9-]+) ", text, re.M))
    ids = {j["id"] for j in JOBS["jobs"]}
    assert names and names <= ids, sorted(names - ids)


def test_registry_entries_are_complete_and_consistent():
    ids = {j["id"] for j in JOBS["jobs"]}
    stages = {s["id"] for s in json.loads((ROOT / "pipeline/stages.json").read_text())["stages"]}
    from visibilita_pa.dashboards import workflow_diagrams as WD
    assert len(ids) == len(JOBS["jobs"])
    for j in JOBS["jobs"]:
        assert j["kind"] in KINDS and j["pillar"] in bs_pillars() and j["what"], j["id"]
        assert sum(k in j["trigger"] for k in ("watchdog", "cron", "manual")) == 1, j["id"]
        assert not j.get("stage") or j["stage"] in stages, j["id"]
        assert j.get("workflow") in WD.FLOWS, j["id"]
        for n in j["needs"]:
            assert n in ("night", "tunnel") or (n.startswith("after:") and n[6:] in ids), (j["id"], n)
        if j["trigger"].get("cron"):
            assert bs.cron_next(j["trigger"]["cron"], datetime(2026, 12, 14, tzinfo=timezone.utc))


def bs_pillars():
    return {"AT", "PVL", "FOIA", "WB", "trasversale"}


def test_cron_next():
    t = datetime(2026, 12, 14, 7, 20, tzinfo=timezone.utc)  # lunedì 08:20 a Roma
    assert bs.cron_next("*/30 * * * *", t).strftime("%H:%M") == "08:30"
    assert bs.cron_next("30 3 * * 0", t).strftime("%Y-%m-%d %H:%M") == "2026-12-20 03:30"
    assert bs.cron_next("0 7 * * *", t).strftime("%Y-%m-%d %H:%M") == "2026-12-15 07:00"


def _job(tmp_path, **kw):
    j = {"id": "x", "title": "X", "pillar": "PVL", "kind": "misura", "what": "w", "trigger": {"watchdog": True},
         "needs": [], "log": "", "marker": "", "stop": [], "proc": "nessun-processo-così"}
    j.update(kw)
    return j


def test_states(tmp_path, monkeypatch):
    monkeypatch.setattr(bs, "ROOT", tmp_path)
    now = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)
    ctx = {"now": now, "night": False, "tunnel": False}
    dep = _job(tmp_path, id="dep", title="Lavoro prima", marker="dep.finished")
    by = {"dep": dep}
    w = bs.job_state(_job(tmp_path, needs=["night", "tunnel", "after:dep"]), [], ctx, by)
    assert w["state"] == "waiting" and len(w["reasons"]) == 3 and "aspetta: Lavoro prima" in w["reasons"]
    (tmp_path / "dep.finished").write_text("")
    r = bs.job_state(_job(tmp_path, needs=["after:dep"]), [], ctx, by)
    assert r["state"] == "ready" and r["next_run"]
    assert bs.job_state(_job(tmp_path), ["python nessun-processo-così"], ctx, by)["state"] == "running"
    assert bs.job_state(dep, [], ctx, by)["state"] == "done"
    (tmp_path / "x.stop").write_text("")
    assert bs.job_state(_job(tmp_path, stop=["x.stop"]), [], ctx, by)["state"] == "stopped"
    c = bs.job_state(_job(tmp_path, trigger={"cron": "30 3 * * 0"}), [], ctx, by)
    assert c["state"] == "scheduled" and c["next_run"] == "2026-12-20T02:30:00Z"
    m = bs.job_state(_job(tmp_path, trigger={"manual": True}), [], ctx, by)
    assert m["state"] == "waiting" and m["reasons"] == ["da lanciare a mano"]


def test_cron_human():
    assert bs.cron_human("*/30 * * * *") == "ogni 30 minuti"
    assert bs.cron_human("17 * * * *") == "ogni ora al minuto 17"
    assert bs.cron_human("30 2 * * *") == "ogni giorno alle 02:30"
    assert bs.cron_human("30 3 * * 0") == "ogni domenica alle 03:30"
