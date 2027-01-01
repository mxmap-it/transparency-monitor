"""Regressione: gli strumenti la cui label è un insieme completo (at-tls, at-homecc, at-l5home) sostituiscono la label
intera, così le sezioni non più valide escono dal file; at-browser resta per chiave. Letture JSONL con ultima riga
troncata."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "at"))
import browser_sections as bs  # noqa: E402
import tls_sections as ts  # noqa: E402


def rec(eid, label):
    return {"entity_id": eid, "url": f"https://{eid}.it/at", "label": label, "after": {"status": "at_compliant"}}


def rows(p):
    return sorted((x["entity_id"], x["label"]) for x in map(json.loads, p.read_text(encoding="utf-8").splitlines()))


def _additions(tmp_path, label):
    p = tmp_path / "additions.jsonl"
    p.write_text(json.dumps(rec("OLD", label)) + "\n" + json.dumps(rec("X", "altra")) + "\n", encoding="utf-8")
    return p


def test_tls_sostituisce_la_label(tmp_path, monkeypatch):
    out = tmp_path / "tls.jsonl"
    out.write_text(json.dumps({"entity_id": "E1", "outcome": "section_present"}) + "\n{\"entity_id\": \"E2", encoding="utf-8")
    addp = _additions(tmp_path, ts.LABEL)
    seen = {}
    monkeypatch.setattr(ts, "chrome_check", lambda recs, path: {})
    monkeypatch.setattr(ts, "addition_records", lambda recs, chrome: seen.setdefault("r", recs) and [rec("E1", ts.LABEL)])
    assert ts.main(["--out", str(out), "--additions", str(addp)]) == 0
    assert [r["entity_id"] for r in seen["r"]] == ["E1"]
    assert rows(addp) == [("E1", ts.LABEL), ("X", "altra")]


def test_homecc_sostituisce_la_label(tmp_path, monkeypatch):
    addp = _additions(tmp_path, bs.HOMECC_LABEL)
    t = tmp_path / "targets.jsonl"
    t.write_text("", encoding="utf-8")
    monkeypatch.setattr(bs, "load_countercheck", lambda p: {})
    monkeypatch.setattr(bs, "homecc_addition_records", lambda targets, cc: [rec("E1", bs.HOMECC_LABEL)])
    bs.main(["--out", str(tmp_path / "o.jsonl"), "--homecc-targets", str(t), "--additions", str(addp)])
    assert rows(addp) == [("E1", bs.HOMECC_LABEL), ("X", "altra")]


def test_zero_record_esce_con_codice_1(tmp_path, monkeypatch):
    addp = _additions(tmp_path, bs.HOMECC_LABEL)
    before = addp.read_text(encoding="utf-8")
    t = tmp_path / "targets.jsonl"
    t.write_text("", encoding="utf-8")
    monkeypatch.setattr(bs, "load_countercheck", lambda p: {})
    monkeypatch.setattr(bs, "homecc_addition_records", lambda targets, cc: [])
    assert bs.main(["--out", str(tmp_path / "o.jsonl"), "--homecc-targets", str(t), "--additions", str(addp)]) == 1
    assert addp.read_text(encoding="utf-8") == before
    out = tmp_path / "tls.jsonl"
    out.write_text("", encoding="utf-8")
    addt = _additions(tmp_path, ts.LABEL)
    monkeypatch.setattr(ts, "chrome_check", lambda recs, path: {})
    monkeypatch.setattr(ts, "addition_records", lambda recs, chrome: [])
    assert ts.main(["--out", str(out), "--additions", str(addt)]) == 1


def test_browser_resta_per_chiave(tmp_path, monkeypatch):
    addp = _additions(tmp_path, bs.LABEL)
    monkeypatch.setattr(bs, "candidates", lambda run, disc: [])
    monkeypatch.setattr(bs, "addition_records", lambda cands: [rec("E1", bs.LABEL)])
    bs.main(["--out", str(tmp_path / "o.jsonl"), "--additions", str(addp)])
    assert rows(addp) == [("E1", bs.LABEL), ("OLD", bs.LABEL), ("X", "altra")]


def test_countercheck_ultima_riga_troncata(tmp_path):
    p = tmp_path / "cc.jsonl"
    p.write_text(json.dumps({"url": "u", "result": {"access_scope": "datacenter_blocked"}}) + "\n{\"url\": \"v",
                 encoding="utf-8")
    assert bs.load_countercheck(p) == {"u": {"access_scope": "datacenter_blocked"}}
