"""Regressione at-browser-0.3.1: la prova del browser si cerca su tutte le sezioni KO dell'ente, non solo sulla prima."""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "at"))
import browser_sections as bs  # noqa: E402

U1 = "https://web.spaggiari.eu/sdg/app/default/trasparenza.php?x=1"
U2 = "https://web.spaggiari.eu/sdg2/Trasparenza/APIT0008"
PROOF = {"entity_id": "E1", "run": "r", "level": "L3", "at_url": U2, "final_url": U2, "egress": "server",
         "ts": "2026-12-01T00:00:00Z", "dom_sha256": "d", "screenshot_sha256": "s", "method_version": "m"}


def _map(path, kind_acc):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE maps (entity_id TEXT, data TEXT)")
    res = [{"kind": "at_section", "accessibility": acc, "url": u} for u, acc in kind_acc]
    con.execute("INSERT INTO maps VALUES (?, ?)", ("E1", json.dumps({"resources": res})))
    con.commit()
    con.close()


def test_candidates_seconda_sezione_con_prova(tmp_path, monkeypatch):
    (tmp_path / "at-map").mkdir()
    _map(tmp_path / "at-map" / "m1.sqlite", [(U1, "waf_blocked"), (U2, "waf_blocked")])
    run = tmp_path / "run.json"
    run.write_text(json.dumps({"entities": [{"entity_id": "E1", "at": {"status": "at_not_measured"}}]}))
    monkeypatch.setattr(bs, "L", tmp_path)
    monkeypatch.setattr(bs, "browser_proofs", lambda db: {"E1": [PROOF]})
    out = bs.candidates(run, tmp_path / "disc.sqlite", maps=("m1",))
    assert len(out) == 1 and out[0]["url"] == U2 and out[0]["proof"]


def test_candidates_prova_in_altra_mappa(tmp_path, monkeypatch):
    (tmp_path / "at-map").mkdir()
    _map(tmp_path / "at-map" / "m1.sqlite", [(U1, "waf_blocked")])
    _map(tmp_path / "at-map" / "m2.sqlite", [(U2, "waf_blocked")])
    run = tmp_path / "run.json"
    run.write_text(json.dumps({"entities": [{"entity_id": "E1", "at": {"status": "at_not_measured"}}]}))
    monkeypatch.setattr(bs, "L", tmp_path)
    monkeypatch.setattr(bs, "browser_proofs", lambda db: {"E1": [PROOF]})
    out = bs.candidates(run, tmp_path / "disc.sqlite", maps=("m1", "m2"))
    assert [(c["map"], c["url"]) for c in out] == [("m2", U2)]


def test_l5_candidates_seconda_sezione(tmp_path, monkeypatch):
    (tmp_path / "at-map").mkdir()
    _map(tmp_path / "at-map" / "l5.sqlite", [(U1, "timeout"), (U2, "timeout")])
    disc = tmp_path / "disc.sqlite"
    con = sqlite3.connect(disc)
    cols = ("entity_id", "run", "level", "at_url", "final_url", "egress", "ts", "dom_sha256", "screenshot_sha256",
            "method_version")
    con.execute(f"CREATE TABLE attempts ({', '.join(cols)}, outcome TEXT)")
    con.execute(f"INSERT INTO attempts VALUES ({','.join('?' * 11)})", [*(PROOF[k] for k in cols[:2]), "L5",
                                                                         *(PROOF[k] for k in cols[3:]), "found"])
    con.commit()
    con.close()
    monkeypatch.setattr(bs, "L", tmp_path)
    out = bs.l5_candidates("l5", disc)
    assert [c["url"] for c in out] == [U2]
