"""Coda dei contributori: i compiti presi restano com'erano; prova a secco di un gruppo di stadi (#6)."""
import importlib.util
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _mod(name):
    spec = importlib.util.spec_from_file_location(f"pipeline_{name}_t6", ROOT / "pipeline" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


run = _mod("run")
queue = _mod("queue")


def _write_run(path, n, skip=()):
    ents = [{"entity_id": f"{i:011d}", "name": f"Ente {i}", "region": "Lazio", "category": "Comuni",
             "at": {"status": "at_not_measured"}} for i in range(n) if i not in skip]
    path.write_text(json.dumps({"run_id": "r1", "entities": ents}), encoding="utf-8")


@pytest.fixture
def research(tmp_path):
    for d in ("claims", "results"):
        (tmp_path / d).mkdir()
    _write_run(tmp_path / "run.json", 100)

    def generate():
        assert queue.main(["--data", str(tmp_path / "run.json"), "--out", str(tmp_path / "queue")]) == 0
        return {p.stem: p.read_text(encoding="utf-8") for p in (tmp_path / "queue").glob("*.md")}
    return tmp_path, generate


def _all_entities(tasks, tmp_path):
    return [e for t in tasks for e in queue.task_entities(tmp_path / "queue" / f"{t}.md")]


def test_claimed_task_survives_a_changed_run(research):
    tmp_path, generate = research
    before = generate()
    claimed = sorted(before)[1]
    (tmp_path / "claims" / f"{claimed}.md").write_text(f"agente X, {date.today().isoformat()}\n", encoding="utf-8")
    assert generate() == before                       # stesso run: stessa coda, claim o no
    _write_run(tmp_path / "run.json", 100, skip={0})   # un ente esce dai negativi: i blocchi scorrono
    after = generate()
    assert after[claimed] == before[claimed]
    ents = _all_entities(after, tmp_path)
    assert len(ents) == len(set(ents))                # nessun ente del compito preso riproposto in un altro


@pytest.mark.parametrize("days,results,kept", [(14, False, True), (15, False, False), (15, True, True)])
def test_claim_expires_after_14_days_without_results(research, days, results, kept):
    tmp_path, generate = research
    claimed = sorted(generate())[0]
    when = date.today() - timedelta(days=days)
    (tmp_path / "claims" / f"{claimed}.md").write_text(f"agente X, {when:%d/%m/%Y}\n", encoding="utf-8")
    if results:
        (tmp_path / "results" / f"{claimed}.csv").write_text("entity_id\n", encoding="utf-8")
    active = queue.active_claims(tmp_path / "claims", tmp_path / "results", date.today())
    assert active == ({claimed} if kept else set())


def test_claim_without_a_readable_date_holds(research):
    tmp_path, generate = research
    claimed = sorted(generate())[0]
    (tmp_path / "claims" / f"{claimed}.md").write_text("agente X\n", encoding="utf-8")
    assert queue.active_claims(tmp_path / "claims", tmp_path / "results", date.today()) == {claimed}


def test_dry_run_of_a_group_accepts_outputs_of_earlier_stages(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run, "ROOT", tmp_path)  # clone pulito: nessun build/
    assert run.main(["run", "demo", "--dry-run"]) == 0
    assert "[tests]" in capsys.readouterr().out
    assert run.main(["run", "demo-site", "--dry-run"]) == 2  # da solo l'ingresso manca davvero


def test_real_run_still_needs_the_input_on_disk(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run, "ROOT", tmp_path)
    st = {"id": "s", "title": "t", "cmd": ["true"], "inputs": ["a.json"]}
    assert run.run_stage(st, {}, network=False, dry_run=False, produced=frozenset({"a.json"})) == 2
    assert "a.json" in capsys.readouterr().out
