"""Regressione: fixture_da_misure ricalcola gli attesi su tutte le fixture presenti, anche quelle dei lanci precedenti."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("fixture_da_misure", ROOT / "strumenti" / "fixture_da_misure.py")
fm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fm)


def test_attesi_coprono_le_fixture_vecchie(tmp_path, monkeypatch):
    fix = tmp_path / "fixture"
    (fix / "misure").mkdir(parents=True)
    (fix / "misure" / "a.json").write_text(json.dumps({"x": 1}), encoding="utf-8")
    src = tmp_path / "src"
    src.mkdir()
    (src / "b.json").write_text(json.dumps({"x": 2}), encoding="utf-8")
    monkeypatch.setattr(fm, "FIX", fix)
    monkeypatch.setattr(fm.esito, "classifica", lambda m: {"esito": f"e{m['x']}"})
    fm.main([str(src)])
    attesi = json.loads((fix / "attesi.json").read_text(encoding="utf-8"))
    assert sorted(attesi) == ["a", "b"]
    assert attesi["a"]["esito"] == "e1"
