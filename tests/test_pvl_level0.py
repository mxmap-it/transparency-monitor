"""Test senza rete del livello 0 PVL (R2.2-R2.3): una riga per regola R1-R7 di products/pvl/level0.py."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
duckdb = pytest.importorskip("duckdb")

from visibilita_pa.products.pvl import level0  # noqa: E402

HDR = ("cig;tipo_scelta_contraente;cf_amministrazione_appaltante;denominazione_amministrazione_appaltante;"
       "sezione_regionale;data_pubblicazione;importo_lotto;stato;DATA_CANCELLAZIONE;ESITO")


def _write(p: Path, rows):
    p.write_text(HDR + "\n" + "\n".join(";".join(r) for r in rows) + "\n", encoding="utf-8")


@pytest.fixture()
def esito(tmp_path):
    cig = tmp_path / "cig"
    cig.mkdir()
    _write(cig / "cig_csv_2024_03.csv", [
        ("BOK1", "PROCEDURA APERTA", "E1", "Ente uno", "LAZIO", "2024-03-01", "100000", "ATTIVO", "", "AGGIUDICATA"),
        ("BNOPVL", "PROCEDURA APERTA", "E1", "Ente uno", "LAZIO", "2024-03-02", "100000", "ATTIVO", "", "AGGIUDICATA"),
        ("BNOLINK", "PROCEDURA APERTA", "E2", "Ente due", "LAZIO", "2024-03-03", "100000", "ATTIVO", "", "AGGIUDICATA"),
        ("BINHOUSE", "AFFIDAMENTO DIRETTO A SOCIETA' IN HOUSE", "E2", "Ente due", "LAZIO", "2024-03-04", "100000", "ATTIVO", "", "AGGIUDICATA"),
        ("BADES", "AFFIDAMENTO DIRETTO IN ADESIONE AD ACCORDO QUADRO/CONVENZIONE", "E2", "Ente due", "LAZIO", "2024-03-05", "100000", "ATTIVO", "", "AGGIUDICATA"),
        ("BAD4K", "AFFIDAMENTO DIRETTO", "E3", "Ente tre", "LAZIO", "2024-03-06", "4000", "ATTIVO", "", "AGGIUDICATA"),
        ("BAD4KPVL", "AFFIDAMENTO DIRETTO", "E3", "Ente tre", "LAZIO", "2024-03-06", "4000", "ATTIVO", "", "AGGIUDICATA"),
        ("BBATCH", "PROCEDURA APERTA", "E3", "Ente tre", "LAZIO", "2024-03-07", "100000", "ATTIVO", "", "AGGIUDICATA"),
        ("A0001", "PROCEDURA NEGOZIATA PER AFFIDAMENTI SOTTO SOGLIA", "E3", "Ente tre", "LAZIO", "2024-03-08", "100000", "ATTIVO", "", ""),
        ("BOLD", "PROCEDURA APERTA", "E3", "Ente tre", "LAZIO", "2023-12-31", "100000", "ATTIVO", "", "AGGIUDICATA"),
    ])
    # lotto di aggiornamento 2026: rivede BATCH (cancellato) e porta un CIG recente (data massima del mirror)
    _write(cig / "20261001-cig_csv.csv", [
        ("BBATCH", "PROCEDURA APERTA", "E3", "Ente tre", "LAZIO", "2024-03-07", "100000", "CANCELLATO", "2026-09-01", "AGGIUDICATA"),
        ("BRECENT", "PROCEDURA APERTA", "E3", "Ente tre", "LAZIO", "2026-10-01", "100000", "ATTIVO", "", "AGGIUDICATA"),
    ])
    pvl = tmp_path / "link_cig.csv"
    rows = ["cig,id_avviso,codice_scheda,documenti_di_gara_link",
            "BOK1,a1,P1_16,https://x.example/gara/1",
            "BNOLINK,a2,P1_16,",
            "BAD4KPVL,a3,AD3,https://x.example/ad/3"]
    # A3_6: schema senza campo link (>= 1.000 CIG, 0% con link) -> R7 «non applicabile»
    rows += [f"H{i},h{i},A3_6," for i in range(1000)] + ["BINHOUSE,h-x,A3_6,"]
    pvl.write_text("\n".join(rows) + "\n", encoding="utf-8")
    s = level0.run(cig, pvl, tmp_path / "out", lag_days=90, threads=1, memory="512MB")
    con = duckdb.connect()
    res = dict(con.execute(f"SELECT cig, outcome FROM '{tmp_path / 'out' / 'cig_level0.parquet'}'").fetchall())
    return s, res, tmp_path / "out"


def test_regole(esito):
    s, res, _ = esito
    assert res["BOK1"] == "ok_has_link"
    assert res["BNOPVL"] == "C1bis_no_pvl_notice"                      # R6
    assert res["BNOLINK"] == "C1_no_link"                               # R7
    assert res["BINHOUSE"] == "not_applicable_schema_without_link"      # R7, schema senza campo
    assert res["BADES"] == "not_decidable_framework_adhesion"           # R4
    assert res["BAD4K"] == "to_verify_direct_award_under_5k"            # R5
    assert res["BAD4KPVL"] == "ok_has_link"                             # R5 solo se manca l'avviso
    assert res["BBATCH"] == "excluded_cancelled"                        # R1: il lotto 2026 vince sul mensile
    assert res["BRECENT"] == "not_decidable_too_recent"                 # R3
    assert "BOLD" not in res                                            # R2: prima del 1/1/2024
    assert res["A0001"] == "not_decidable_non_pcp_series"              # R8: serie diversa da B
    assert s["schemas_without_link_field"] == ["A3_6"]
    assert s["method_version"] == level0.METHOD


def test_output_e_somme(esito):
    s, _, out = esito
    for f in ("summary.json", "by_procedure.csv", "by_month.csv", "by_entity.csv", "by_amount.csv", "schema_link.csv"):
        assert (out / f).exists(), f
    t = s["totals"]
    assert t["cigs"] == sum(t[o] for o in level0.OUTCOMES)  # ogni CIG in esattamente un esito
    assert json.loads((out / "summary.json").read_text(encoding="utf-8"))["totals"] == t


def test_c7_c9_and_provenance(tmp_path):
    """pvl-0.1.1: colonne C7/C9 dalle date degli avvisi, sha256 di ogni ingresso, nessuna sovrascrittura."""
    cig = tmp_path / "cig"
    cig.mkdir()
    _write(cig / "cig_csv_2024_03.csv", [
        ("BOK1", "PROCEDURA APERTA", "E1", "Ente uno", "LAZIO", "2024-03-01", "100000", "ATTIVO", "", "AGGIUDICATA"),
        ("BNOLINK", "PROCEDURA APERTA", "E2", "Ente due", "LAZIO", "2024-03-03", "100000", "ATTIVO", "", "AGGIUDICATA"),
        ("BNOPVL", "PROCEDURA APERTA", "E1", "Ente uno", "LAZIO", "2024-03-02", "100000", "ATTIVO", "", "AGGIUDICATA"),
    ])
    _write(cig / "20261001-cig_csv.csv", [
        ("BRECENT", "PROCEDURA APERTA", "E3", "Ente tre", "LAZIO", "2026-10-01", "100000", "ATTIVO", "", ""),
    ])
    pvl = tmp_path / "link_cig.csv"
    pvl.write_text("\n".join([
        "cig,id_avviso,codice_scheda,data_pubblicazione,documenti_di_gara_link",
        "BOK1,a1,P1_16,2024-03-05T10:00:00.000+00:00,",
        "BOK1,a2,A1_29,2024-06-10T10:00:00.000+00:00,https://x.example/gara/1",
        "BNOLINK,a3,P1_16,2024-12-30T23:00:00.000+00:00,",
    ]) + "\n", encoding="utf-8")
    out = tmp_path / "out"
    s = level0.run(cig, pvl, out, lag_days=90, threads=1, memory="512MB")
    con = duckdb.connect()
    rows = {r[0]: r[1:] for r in con.execute(
        "SELECT cig, outcome, c7_window_start::VARCHAR, c7_window_end_min::VARCHAR, c7_in_window, "
        f"c9_effective_from::VARCHAR, c9_link_from::VARCHAR, c9_status FROM '{out / 'cig_level0.parquet'}'").fetchall()}
    assert rows["BOK1"] == ("ok_has_link", "2024-03-05", "2030-01-01", True, "2024-03-05", "2024-06-10", "notice_with_link")
    assert rows["BNOLINK"] == ("C1_no_link", "2024-12-30", "2030-01-01", True, "2024-12-30", None, "notice_without_link")
    # senza avviso la finestra parte dalla pubblicazione del CIG e gli effetti non decorrono
    assert rows["BNOPVL"] == ("C1bis_no_pvl_notice", "2024-03-02", "2030-01-01", True, None, None, "no_notice")
    assert rows["BRECENT"][-1] == "not_assessed" and rows["BRECENT"][2] == "2032-01-01"
    assert s["method_version"] == level0.METHOD == "pvl-0.1.2"
    assert s["c7_c9"]["outside_window"] == 0 and s["c7_c9"]["c9_status"]["no_notice"] == 1
    # provenienza: uno sha256 per ogni file CIG, nell'ordine R1, più link_cig
    h = s["inputs"]["sha256"]
    assert [x["file"] for x in h] == ["cig_csv_2024_03.csv", "20261001-cig_csv.csv", "link_cig.csv"]
    assert h[-1]["sha256"] == level0.sha256_file(pvl) and all(len(x["sha256"]) == 64 for x in h)
    # un run esistente non si sovrascrive (il file letto dal Monitor resta quello)
    with pytest.raises(SystemExit):
        level0.run(cig, pvl, out, lag_days=90, threads=1, memory="512MB")


def test_cli_requires_cycle(tmp_path):
    with pytest.raises(SystemExit):
        level0.main(["--cig-dir", str(tmp_path), "--pvl", str(tmp_path / "x.csv")])


def test_deterministic_outputs(tmp_path):
    """pvl-0.1.2: stessi ingressi, stessi file (schemas in ordine, nome dell'ente dal CIG più recente, pareggi ordinati)."""
    cig = tmp_path / "cig"
    cig.mkdir()
    _write(cig / "cig_csv_2024_03.csv", [
        ("BA1", "PROCEDURA APERTA", "E1", "ENTE UNO SPA", "LAZIO", "2024-03-01", "100000", "ATTIVO", "", "AGGIUDICATA"),
        ("BA2", "PROCEDURA APERTA", "E1", "ENTE UNO S.P.A.", "LAZIO", "2024-03-05", "100000", "ATTIVO", "", "AGGIUDICATA"),
        ("BB1", "PROCEDURA RISTRETTA", "E2", "Ente due", "MOLISE", "2024-03-02", "100000", "ATTIVO", "", "AGGIUDICATA"),
        ("BB2", "PROCEDURA RISTRETTA", "E2", "Ente due", "MOLISE", "2024-03-02", "100000", "ATTIVO", "", "AGGIUDICATA"),
    ])
    _write(cig / "20261001-cig_csv.csv", [
        ("BRECENT", "PROCEDURA APERTA", "E3", "Ente tre", "LAZIO", "2026-10-01", "100000", "ATTIVO", "", ""),
    ])
    pvl = tmp_path / "link_cig.csv"
    pvl.write_text("\n".join([
        "cig,id_avviso,codice_scheda,data_pubblicazione,documenti_di_gara_link",
        "BA1,a1,P1_16,2024-03-05T10:00:00.000+00:00,", "BA1,a2,A1_29,2024-06-10T10:00:00.000+00:00,",
        "BA1,a3,AD3,2024-06-11T10:00:00.000+00:00,", "BB1,b1,P1_16,2024-03-05T10:00:00.000+00:00,",
    ]) + "\n", encoding="utf-8")
    outs = [tmp_path / "r1", tmp_path / "r2"]
    for out in outs:
        level0.run(cig, pvl, out, lag_days=90, threads=2, memory="512MB", hash_inputs=False)
    files = sorted(p.name for p in outs[0].iterdir() if p.name != "summary.json")
    assert "cig_level0.parquet" in files and "tmp" not in files
    for name in files:
        assert (outs[0] / name).read_bytes() == (outs[1] / name).read_bytes(), name
    con = duckdb.connect()
    rows = con.execute(f"SELECT cig, schemas FROM '{outs[0] / 'cig_level0.parquet'}'").fetchall()
    assert [r[0] for r in rows] == sorted(r[0] for r in rows)          # righe in ordine di CIG
    assert dict(rows)["BA1"] == "A1_29,AD3,P1_16"                       # schede in ordine alfabetico
    ent = (outs[0] / "by_entity.csv").read_text(encoding="utf-8").splitlines()
    assert ent[1].startswith("E1,ENTE UNO S.P.A.,LAZIO,")              # nome del CIG più recente
    assert [x.split(",")[0] for x in ent[1:]] == ["E1", "E2", "E3"]     # pareggi per entity_id
