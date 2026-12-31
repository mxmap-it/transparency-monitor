"""Regressione: la ripresa rifà gli errori (al più MAX_ATTEMPTS volte) e regge un'ultima riga troncata."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "at"))
import resume  # noqa: E402


def test_errori_non_contano_come_fatti(tmp_path):
    p = tmp_path / "out.jsonl"
    lines = [{"url": "a", "result": {"access_scope": "datacenter_blocked"}}, {"url": "b", "result": {"error": "x"}}]
    lines += [{"url": "c", "result": {"error": "x"}}] * resume.MAX_ATTEMPTS
    p.write_text("".join(json.dumps(x) + "\n" for x in lines) + '{"url": "d", "res', encoding="utf-8")
    done = resume.load_done(p, "url", lambda d: "error" not in (d.get("result") or {}))
    assert done == {"a", "c"}


def test_riga_rotta_in_mezzo(tmp_path):
    p = tmp_path / "out.jsonl"
    p.write_text('{"url": "a"}\n{rotta\n{"url": "b"}\n', encoding="utf-8")
    with pytest.raises(ValueError):
        resume.load_done(p, "url")


def test_file_assente(tmp_path):
    assert resume.load_done(tmp_path / "no.jsonl", "url") == set()
