"""Test senza rete del livello 0 PVL (R2.2-R2.3): una riga per regola R1-R7 di products/pvl/level0.py."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
duckdb = pytest.importorskip("duckdb")

from visibilita_pa.products.pvl import level0  # noqa: E402

HDR = ("cig;tipo_scelta_contraente;cf_amministrazione_appaltante;denominazione_amministrazione_appaltante;"
       "sezione_regionale;data_pubblicazione;importo_lotto;stato;DATA_CANCELLAZIONE")


def _write(p: Path, rows):
    p.write_text(HDR + "\n" + "\n".join(";".join(r) for r in rows) + "\n", encoding="utf-8")


@pytest.fixture()
def esito(tmp_path):
    cig = tmp_path / "cig"
    cig.mkdir()
    _write(cig / "cig_csv_2024_03.csv", [
        ("OK1", "PROCEDURA APERTA", "E1", "Ente uno", "LAZIO", "2024-03-01", "100000", "ATTIVO", ""),
        ("NOPVL", "PROCEDURA APERTA", "E1", "Ente uno", "LAZIO", "2024-03-02", "100000", "ATTIVO", ""),
        ("NOLINK", "PROCEDURA APERTA", "E2", "Ente due", "LAZIO", "2024-03-03", "100000", "ATTIVO", ""),
        ("INHOUSE", "AFFIDAMENTO DIRETTO A SOCIETA' IN HOUSE", "E2", "Ente due", "LAZIO", "2024-03-04", "100000", "ATTIVO", ""),
        ("ADES", "AFFIDAMENTO DIRETTO IN ADESIONE AD ACCORDO QUADRO/CONVENZIONE", "E2", "Ente due", "LAZIO", "2024-03-05", "100000", "ATTIVO", ""),
        ("AD4K", "AFFIDAMENTO DIRETTO", "E3", "Ente tre", "LAZIO", "2024-03-06", "4000", "ATTIVO", ""),
        ("AD4KPVL", "AFFIDAMENTO DIRETTO", "E3", "Ente tre", "LAZIO", "2024-03-06", "4000", "ATTIVO", ""),
        ("BATCH", "PROCEDURA APERTA", "E3", "Ente tre", "LAZIO", "2024-03-07", "100000", "ATTIVO", ""),
        ("OLD", "PROCEDURA APERTA", "E3", "Ente tre", "LAZIO", "2023-12-31", "100000", "ATTIVO", ""),
    ])
    # lotto di aggiornamento 2026: rivede BATCH (cancellato) e porta un CIG recente (data massima del mirror)
    _write(cig / "20261001-cig_csv.csv", [
        ("BATCH", "PROCEDURA APERTA", "E3", "Ente tre", "LAZIO", "2024-03-07", "100000", "CANCELLATO", "2026-09-01"),
        ("RECENT", "PROCEDURA APERTA", "E3", "Ente tre", "LAZIO", "2026-10-01", "100000", "ATTIVO", ""),
    ])
    pvl = tmp_path / "link_cig.csv"
    rows = ["cig,id_avviso,codice_scheda,documenti_di_gara_link",
            "OK1,a1,P1_16,https://x.example/gara/1",
            "NOLINK,a2,P1_16,",
            "AD4KPVL,a3,AD3,https://x.example/ad/3"]
    # A3_6: schema senza campo link (>= 1.000 CIG, 0% con link) -> R7 «non applicabile»
    rows += [f"H{i},h{i},A3_6," for i in range(1000)] + ["INHOUSE,h-x,A3_6,"]
    pvl.write_text("\n".join(rows) + "\n", encoding="utf-8")
    s = level0.run(cig, pvl, tmp_path / "out", lag_days=90, threads=1, memory="512MB")
    con = duckdb.connect()
    res = dict(con.execute(f"SELECT cig, outcome FROM '{tmp_path / 'out' / 'cig_level0.parquet'}'").fetchall())
    return s, res, tmp_path / "out"


def test_regole(esito):
    s, res, _ = esito
    assert res["OK1"] == "ok_has_link"
    assert res["NOPVL"] == "C1bis_no_pvl_notice"                      # R6
    assert res["NOLINK"] == "C1_no_link"                               # R7
    assert res["INHOUSE"] == "not_applicable_schema_without_link"      # R7, schema senza campo
    assert res["ADES"] == "not_decidable_framework_adhesion"           # R4
    assert res["AD4K"] == "to_verify_direct_award_under_5k"            # R5
    assert res["AD4KPVL"] == "ok_has_link"                             # R5 solo se manca l'avviso
    assert res["BATCH"] == "excluded_cancelled"                        # R1: il lotto 2026 vince sul mensile
    assert res["RECENT"] == "not_decidable_too_recent"                 # R3
    assert "OLD" not in res                                            # R2: prima del 1/1/2024
    assert s["schemas_without_link_field"] == ["A3_6"]
    assert s["method_version"] == level0.METHOD


def test_output_e_somme(esito):
    s, _, out = esito
    for f in ("summary.json", "by_procedure.csv", "by_month.csv", "by_entity.csv", "by_amount.csv", "schema_link.csv"):
        assert (out / f).exists(), f
    t = s["totals"]
    assert t["cigs"] == sum(t[o] for o in level0.OUTCOMES)  # ogni CIG in esattamente un esito
    assert json.loads((out / "summary.json").read_text(encoding="utf-8"))["totals"] == t
