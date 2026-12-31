"""Regressione: gc toglie le cartelle di lavoro snapshot-* rimaste da build interrotte (processo ucciso), che
contengono copie intere dei sqlite e altrimenti restano per sempre nello store."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("snapshot", ROOT / "tools" / "release" / "snapshot.py")
snap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snap)


def test_gc_removes_leftover_work_dirs(tmp_path):
    store = tmp_path / "store"
    (store / "2026-W50").mkdir(parents=True)
    (store / "2026-W50" / "manifest.json").write_text(json.dumps({"units": []}))
    (store / "packs").mkdir()
    left = store / "snapshot-abc123"
    left.mkdir()
    (left / "copy.sqlite").write_bytes(b"SQLite format 3\x00")
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"project": "t", "store": str(store), "include": []}))
    assert snap.main(["gc", "--config", str(cfg), "--keep", "4"]) == 0
    assert not left.exists()
    assert (store / "2026-W50" / "manifest.json").exists()
