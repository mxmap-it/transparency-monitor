"""Regressione: additions.write sostituisce per (ente, URL, label), scrive in modo atomico e non perde righe."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "at"))
import additions as add  # noqa: E402


def rec(eid, url, label, st="at_compliant"):
    return {"entity_id": eid, "url": url, "label": label, "after": {"status": st}}


def rows(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]


def test_doppio_lancio_non_cancella(tmp_path):
    p = tmp_path / "additions.jsonl"
    add.write(p, [rec("A", "u1", "L"), rec("B", "u2", "L")], "L")
    add.write(p, [], "L")  # rilancio con zero record: nulla sparisce
    add.write(p, [rec("A", "u1", "L", "at_robots_blocked")], "L")
    r = rows(p)
    assert [(x["entity_id"], x["after"]["status"]) for x in r] == [("A", "at_robots_blocked"), ("B", "at_compliant")]


def test_replace_label_esplicito(tmp_path):
    p = tmp_path / "additions.jsonl"
    add.write(p, [rec("A", "u1", "L"), rec("B", "u2", "M")], "L")
    with pytest.raises(ValueError):
        add.write(p, [], "L", replace_label=True)
    add.write(p, [rec("C", "u3", "L")], "L", replace_label=True)
    assert [(x["entity_id"], x["label"]) for x in rows(p)] == [("C", "L"), ("B", "M")]


def test_riga_illeggibile_ferma(tmp_path):
    p = tmp_path / "additions.jsonl"
    p.write_text(json.dumps(rec("A", "u1", "L")) + "\n{troncata\n", encoding="utf-8")
    with pytest.raises(ValueError):
        add.write(p, [rec("B", "u2", "L")], "L")
    assert "troncata" in p.read_text(encoding="utf-8")
    assert not (tmp_path / "additions.jsonl.tmp").exists()
