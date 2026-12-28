"""Regressione: `import_run.py sqlite` esce con errore per una tabella chiesta ma assente dal manifest e confronta
le righe caricate con quelle del manifest, come già fa `join`."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("import_run", ROOT / "tools" / "release" / "import_run.py")
imp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(imp)


def _run(tmp_path, rows_in_manifest):
    run = tmp_path / "run"
    run.mkdir(parents=True)
    p = run / "level1-part001.csv.gz"
    with gzip.open(p, "wt", encoding="utf-8", newline="") as f:
        f.write("a,b\n1,2\n3,4\n")
    data = p.read_bytes()
    files = {p.name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "table": "level1",
                      "rows": rows_in_manifest}}
    (run / "manifest.json").write_text(json.dumps({"files": files}))
    return run


def test_unknown_table_is_an_error(tmp_path, capsys):
    run = _run(tmp_path, 2)
    assert imp.main(["sqlite", str(run), "--out", str(tmp_path / "x.sqlite"), "--table", "level_1"]) == 2
    assert "level_1" in capsys.readouterr().err


def test_row_count_checked_against_manifest(tmp_path):
    run = _run(tmp_path, 2)
    assert imp.main(["sqlite", str(run), "--out", str(tmp_path / "ok.sqlite")]) == 0
    run2 = _run(tmp_path / "b", 5)
    assert imp.main(["sqlite", str(run2), "--out", str(tmp_path / "ko.sqlite")]) == 1
