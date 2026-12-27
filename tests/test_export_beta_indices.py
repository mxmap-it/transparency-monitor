"""Cartella pubblica della beta AT (products/at/export_beta.py, #6), senza rete: gli indici si rigenerano quante volte si vuole
senza perdere dashboard.json, e un'esportazione interrotta non blocca le successive."""
import gzip
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.products.at import export_beta as eb  # noqa: E402
from visibilita_pa.products.at import pec_beta  # noqa: E402


def files(root: Path) -> dict:
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def add_round(public: Path, name: str, outcome: str, complete: bool = True) -> Path:
    pub = public / "giri" / name
    (pub / "schede").mkdir(parents=True)
    rows = [{k: "" for k in eb.CAMPI + eb.CAMPI_DIAG} | {"cf": "1", "esito": outcome, "dettaglio_esito": "d" * 200}]
    eb._gz(pub / "enti.json.gz", json.dumps({"enti": rows}))
    eb._gz(pub / "enti.csv.gz", "cf\n1\n")
    (pub / "dashboard.json").write_text(eb._dashboard(name, rows) if hasattr(eb, "_dashboard") else "{}")
    if complete:
        (pub / "riepilogo.json").write_text(json.dumps({"enti": 1, "esiti": {outcome: 1}, "violazioni_art9": 0}))
    return pub


@pytest.fixture
def public(monkeypatch, tmp_path):
    monkeypatch.setattr(eb, "PUBLIC_DIR", tmp_path)
    monkeypatch.setattr(pec_beta, "esporta_stato_invii", lambda dest: dest.write_text("{}"))
    return tmp_path


def test_indices_are_repeatable(public):
    add_round(public, "2026-11-03", "accessibile")
    add_round(public, "2026-12-03", "noindex")
    eb.aggiorna_indici()
    first = files(public)
    assert json.loads(first["ultimo/dashboard.json"])["giro"] == "2026-12-03" and first["ultimo/GIRO"] == b"2026-12-03\n"
    assert not any(k.startswith("giri/") and k.endswith("dashboard.json") for k in first)
    eb.aggiorna_indici()
    assert files(public) == first


def test_interrupted_round_is_ignored_by_the_indices_and_can_be_exported_again(public, monkeypatch):
    add_round(public, "2026-11-03", "accessibile")
    add_round(public, "2026-12-03", "noindex", complete=False)
    eb.aggiorna_indici()
    assert [g["giro"] for g in json.loads((public / "indice.json").read_text())["giri"]] == ["2026-11-03"]

    class Reached(Exception):
        pass

    def reached(*a):
        raise Reached
    monkeypatch.setattr(eb, "connect_db", lambda: None)
    monkeypatch.setattr(eb, "righe_run", reached)
    with pytest.raises(Reached):  # interrotto: si rifà senza --forza
        eb.esporta("2026-12", "2026-12-03")
    with pytest.raises(SystemExit, match="già pubblicato"):  # completo: resta protetto
        eb.esporta("2026-11", "2026-11-03")


def test_gzip_is_never_left_half_written(tmp_path, monkeypatch):
    dest = tmp_path / "x.txt.gz"
    eb._gzb(dest, b"abc")
    assert gzip.decompress(dest.read_bytes()) == b"abc" and [p.name for p in tmp_path.iterdir()] == ["x.txt.gz"]

    def crash(self, data):
        raise OSError("disco pieno")
    monkeypatch.setattr(gzip.GzipFile, "write", crash)
    with pytest.raises(OSError):
        eb._gzb(tmp_path / "y.txt.gz", b"abc")
    assert not (tmp_path / "y.txt.gz").exists()
