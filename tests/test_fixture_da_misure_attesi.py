"""Regressione: fixture_da_misure ricalcola gli attesi su tutte le fixture presenti, anche quelle dei lanci precedenti,
e non assorbe da solo un cambio di esito atteso (serve --accept-changes)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("fixture_da_misure", ROOT / "strumenti" / "fixture_da_misure.py")
fm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fm)


def _setup(tmp_path, monkeypatch, classify):
    fix = tmp_path / "fixture"
    (fix / "misure").mkdir(parents=True)
    (fix / "misure" / "a.json").write_text(json.dumps({"x": 1}), encoding="utf-8")
    src = tmp_path / "src"
    src.mkdir()
    (src / "b.json").write_text(json.dumps({"x": 2}), encoding="utf-8")
    monkeypatch.setattr(fm, "FIX", fix)
    monkeypatch.setattr(fm.esito, "classifica", classify)
    return fix, src


def test_attesi_coprono_le_fixture_vecchie(tmp_path, monkeypatch):
    fix, src = _setup(tmp_path, monkeypatch, lambda m: {"esito": f"e{m['x']}"})
    assert fm.main([str(src)]) == 0
    attesi = json.loads((fix / "attesi.json").read_text(encoding="utf-8"))
    assert sorted(attesi) == ["a", "b"]
    assert attesi["a"]["esito"] == "e1"


def test_cambio_di_atteso_non_si_approva_da_solo(tmp_path, monkeypatch):
    fix, src = _setup(tmp_path, monkeypatch, lambda m: {"esito": f"e{m['x']}"})
    old = {"a": {"esito": "vecchio", "sha256": "0"}}
    (fix / "attesi.json").write_text(json.dumps(old), encoding="utf-8")
    assert fm.main([str(src)]) == 1
    assert json.loads((fix / "attesi.json").read_text(encoding="utf-8")) == old
    assert not (fix / "misure" / "b.json").exists()
    assert fm.main([str(src), "--accept-changes"]) == 0
    assert json.loads((fix / "attesi.json").read_text(encoding="utf-8"))["a"]["esito"] == "e1"
