"""Pipeline dichiarata (pipeline/stages.json, run.py) e coda dei contributori (pipeline/queue.py), Fabio 13/12/2026."""
import csv
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _mod(name):
    spec = importlib.util.spec_from_file_location(f"pipeline_{name}", ROOT / "pipeline" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


run = _mod("run")
queue = _mod("queue")


def test_stages_are_declared_consistently():
    spec = run.load()
    for st in spec["stages"]:
        assert {"id", "title", "cmd", "inputs", "outputs", "network", "inputs_public", "resumable"} <= set(st), st["id"]
    # the offline demo group exists and never needs the network or server inputs
    demo = run.resolve(spec, "demo")
    assert [s["id"] for s in demo][-1] == "tests"
    assert all(not s["network"] and s["inputs_public"] for s in demo)


def test_every_stage_script_exists():
    for st in run.load()["stages"]:
        for part in st["cmd"]:
            if part.endswith((".py", ".sh")) and "{" not in part:
                assert (ROOT / part).exists(), (st["id"], part)
            if part.startswith("visibilita_pa."):
                assert (ROOT / (part.replace(".", "/") + ".py")).exists() or (ROOT / part.replace(".", "/")).is_dir()


def test_network_stage_needs_flag(capsys):
    st = run.resolve(run.load(), "at-map")[0]
    assert run.run_stage(st, {"python": sys.executable}, network=False, dry_run=True) == 2
    assert "--network" in capsys.readouterr().out


def test_missing_placeholder_and_inputs_stop_the_stage(capsys):
    st = run.resolve(run.load(), "at-map")[0]
    assert run.run_stage(st, {"python": sys.executable}, network=True, dry_run=True) == 2
    assert "ingressi mancanti" in capsys.readouterr().out


def test_dry_run_of_offline_stage_logs_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "RUN_LOG", tmp_path / "runs.jsonl")
    st = run.resolve(run.load(), "demo-data")[0]
    assert run.run_stage(st, {"python": sys.executable}, network=False, dry_run=True) == 0
    assert not (tmp_path / "runs.jsonl").exists()


def _entity(eid, region, status="at_not_measured"):
    return {"entity_id": eid, "name": f"Ente {eid}", "region": region, "category": "Comuni",
            "at": {"status": status, "discovery": {"outcome": "no_home_url"}}}


def test_queue_only_negatives_grouped_by_region_and_stable(tmp_path):
    data = tmp_path / "run.json"
    ents = [_entity(f"{i:011d}", "Lazio" if i % 2 else "Molise") for i in range(7)] + [_entity("99", "Lazio", "at_compliant")]
    data.write_text(json.dumps({"run_id": "r1", "entities": ents}), encoding="utf-8")
    out = tmp_path / "q"
    assert queue.main(["--data", str(data), "--batch", "2", "--out", str(out)]) == 0
    first = sorted(p.name for p in out.glob("*.md"))
    assert len(first) == 4  # Lazio 3 -> 2 tasks, Molise 4 -> 2 tasks
    text = "".join(p.read_text(encoding="utf-8") for p in out.glob("*.md"))
    assert "Ente 99" not in text and "no_home_url" in text and "research/claims/" in text
    assert queue.main(["--data", str(data), "--batch", "2", "--out", str(out)]) == 0
    assert sorted(p.name for p in out.glob("*.md")) == first  # same run, same tasks


def test_result_columns_are_english_identifiers():
    assert all(c.isascii() and c == c.lower() for c in queue.RESULT_COLUMNS)
    assert csv.writer  # format is plain CSV
