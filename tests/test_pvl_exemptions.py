"""Test senza rete dell'analisi delle esenzioni PVL e della dashboard «exemptions» (riproducibilità)."""
import csv
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.products.pvl import exemptions as ex  # noqa: E402
from visibilita_pa.dashboards import exemptions as dash  # noqa: E402

STATUSES = {"exempt_verified", "exempt_interpretation", "system_defect", "not_decidable", "candidate_non_compliance"}


def test_ogni_famiglia_della_regola_ha_uno_stato():
    in_sql = set(re.findall(r"'([BL]\d_[a-z0-9_]+)'", ex.FAMILY_SQL))
    assert in_sql == set(ex.FAMILIES), "FAMILY_SQL e FAMILIES devono avere le stesse famiglie"
    for k, (cluster, label, status, basis) in ex.FAMILIES.items():
        assert cluster == ("C1bis" if k.startswith("B") else "C1")
        assert status in STATUSES and label and basis


def test_identificatori_in_inglese():
    # le chiavi dei dati nuovi sono in inglese (regola AGENTS.md); le etichette in italiano stanno solo nella UI
    for k in [*ex.FAMILIES, *ex.SIGNALS, *ex.DIMENSIONS, *dash.DIMS, *dash.MEASURES]:
        assert re.fullmatch(r"[A-Za-z0-9_]+", k), k


def _fake_outputs(d: Path):
    rows = [
        ["C1bis_no_pvl_notice", "B1_framework_call_off", "exempt_interpretation", "AFFIDAMENTO DIRETTO", "b 5-40k",
         "2024-05", "municipality", "LOMBARDIA", "10", "9", "1"],
        ["C1_no_link", "L1_pcp_startup_2024", "system_defect", "AFFIDAMENTO DIRETTO", "b 5-40k",
         "2024-01", "health", "LAZIO", "4", "4", "0"],
    ]
    with (d / "cube.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(dash.DIMS + dash.MEASURES)
        w.writerows(rows)
    (d / "summary.json").write_text(json.dumps({"schema": "s", "method_version": ex.METHOD, "totals": {},
                                                "unassigned": 0, "inputs": {"level0": {"sha256": "x"}, "cig_files": 1,
                                                                            "pvl": {"bytes": 1}}}), encoding="utf-8")


def test_dashboard_riproducibile(tmp_path):
    _fake_outputs(tmp_path)
    a = dash.build(tmp_path, tmp_path / "a.html", "abc123").read_bytes()
    b = dash.build(tmp_path, tmp_path / "b.html", "abc123").read_bytes()
    assert a == b
    t = a.decode("utf-8")
    assert "abc123" in t and "B1_framework_call_off" in t and "</script>" in t
    assert t.count("</script>") == 1  # i dati incorporati non chiudono lo script


def test_scaricabili_riproducibili_e_senza_nomi(tmp_path):
    _fake_outputs(tmp_path)
    out = tmp_path / "site"
    p = dash.build(tmp_path, out / "exemptions.html", "abc123", "2026-12-01")
    first = {n: (out / n).read_bytes() for n in ("exemptions-cube.csv", "exemptions-cube.json")}
    page = p.read_text(encoding="utf-8")
    dash.build(tmp_path, out / "exemptions.html", "abc123", "2026-12-01")
    for n, b in first.items():
        assert (out / n).read_bytes() == b
        assert dash.sha256_bytes(b) in page  # la pagina mostra lo sha256 di ogni file
    rows = list(csv.DictReader(first["exemptions-cube.csv"].decode("utf-8").splitlines()))
    assert list(rows[0]) == dash.DOWNLOAD_DIMS + dash.MEASURES  # nessuna colonna con enti o regioni
    assert sum(int(r["cigs"]) for r in rows) == 14
    doc = json.loads(first["exemptions-cube.json"])
    assert doc["license"] == "CC BY 4.0" and doc["legal_status"] == "proposed" and len(doc["rows"]) == 2
    assert "01/12/2026" in page and "Uso interno" not in page
    assert "in attesa di validazione giuridica" in page


def test_ipotesi_e1_e15_complete():
    assert [h[0] for h in dash.HYPOTHESES] == [f"E{i}" for i in range(1, 16)]
    assert set(dash.FAMILY_RULES) == set(ex.FAMILIES)
    assert set(dash.STATUS_INFO) == STATUSES


# --- exemptions-0.2: stato per CIG (cig_status.parquet), aggregazione degli uffici, differenza dichiarata ---------

CIG_HDR = ["cig", "tipo_scelta_contraente", "cf_amministrazione_appaltante", "denominazione_amministrazione_appaltante",
           "sezione_regionale", "data_pubblicazione", "importo_lotto", "stato", "DATA_CANCELLAZIONE", "ESITO",
           *[x for x in ex.EXTRA if x not in ("cig", "denominazione_amministrazione_appaltante", "stato")]]
NP = "RSSMRA80A01H501U"  # codice fiscale di persona fisica di prova


def _cig_row(cig, proc, cf, pub, amount="100000", result="AGGIUDICATA", **kw):
    r = dict.fromkeys(CIG_HDR, "")
    r.update(cig=cig, tipo_scelta_contraente=proc, cf_amministrazione_appaltante=cf,
             denominazione_amministrazione_appaltante="ENTE " + cf, sezione_regionale="LAZIO", data_pubblicazione=pub,
             importo_lotto=amount, stato="ATTIVO", ESITO=result, settore="SETTORI ORDINARI",
             modalita_realizzazione="CONTRATTO D'APPALTO", numero_gara="G-" + cig)
    r.update(kw)
    return ";".join(r[h] for h in CIG_HDR)


@pytest.fixture()
def mirror(tmp_path):
    pytest.importorskip("duckdb")
    from visibilita_pa.products.pvl import level0
    d = tmp_path / "cig"
    d.mkdir()
    (d / "cig_csv_2024_06.csv").write_text("\n".join([";".join(CIG_HDR),
        _cig_row("BP1B6", "PROCEDURA APERTA", "P1", "2024-06-03", result=""),            # B6 dell'ente IPA
        _cig_row("BO1B4", "AFFIDAMENTO DIRETTO", "O1", "2024-06-04", amount="20000"),   # B4 dell'ufficio di P1
        _cig_row("BA1B1", "AFFIDAMENTO DIRETTO", "A1", "2024-06-05", cig_accordo_quadro="9000000000"),  # B1 autonomo
        _cig_row("BO2L6", "PROCEDURA NEGOZIATA SENZA PREVIA PUBBLICAZIONE", "O2", "2024-06-06"),       # L6
        _cig_row("BNPB5", "PROCEDURA NEGOZIATA SENZA PREVIA PUBBLICAZIONE", NP, "2024-06-07", result=""),  # B5
        _cig_row("BZZL5", "AFFIDAMENTO DIRETTO", "Z9", "2024-06-08"),                  # L5 fuori perimetro
        _cig_row("BP1OK", "PROCEDURA APERTA", "P1", "2024-06-09"),
    ]) + "\n", encoding="utf-8")
    (d / "20261001-cig_csv.csv").write_text("\n".join([";".join(CIG_HDR),
        _cig_row("BNEW", "PROCEDURA APERTA", "P1", "2026-10-01")]) + "\n", encoding="utf-8")
    pvl = tmp_path / "link_cig.csv"
    pvl.write_text("\n".join([
        "cig,id_avviso,codice_scheda,data_pubblicazione,documenti_di_gara_link,indirizzo_internet_sa,link_eform_ted",
        "BO2L6,n1,A2_29,2024-07-01T06:00:00.000+00:00,,,",
        "BZZL5,n2,AD3,2024-07-02T06:00:00.000+00:00,,,",
        "BP1OK,n3,P1_16,2024-06-10T06:00:00.000+00:00,https://x.example/g,,",
    ]) + "\n", encoding="utf-8")
    l0 = tmp_path / "l0"
    level0.run(d, pvl, l0, threads=1, memory="512MB")
    omap = tmp_path / "office-map.csv"
    omap.write_text("\n".join([
        "office_cf,office_name,parent_ipa_code,parent_cf,parent_name,match,source,autonomy,group,basis",
        "O1,Ufficio uno,p1,P1,Ente P1,ipa_sfe,sfe,office,,",
        "O2,Ufficio due,x9,X9,Ente fuori,ipa_sfe,sfe,office,,",
        "A1,Museo autonomo,p1,P1,Ente P1,override,manual,autonomous,,legge",
    ]) + "\n", encoding="utf-8")
    per = tmp_path / "perimeter.csv"
    per.write_text("cf,perimeter\nP1,in\nX9,out\nZ9,out\n", encoding="utf-8")
    return d, pvl, l0 / "cig_level0.parquet", omap, per, tmp_path


def _status(path):
    import duckdb
    return {r[0]: r[1:] for r in duckdb.connect().execute(
        f"SELECT cig, entity_cf, entity_id, entity_relation, in_perimeter, family, status, hypothesis, pub_month "
        f"FROM '{path}'").fetchall()}


def test_cig_status_families_and_aggregated_entities(mirror):
    from visibilita_pa.products.pvl import level0
    d, pvl, l0, omap, per, tmp = mirror
    s = ex.run(l0, d, pvl, tmp / "out", threads=1, memory="512MB", office_map=omap, perimeter=per)
    st = _status(tmp / "out" / "cig_status.parquet")
    assert st["BP1B6"] == ("P1", "P1", "self", True, "B6_procedure_with_notice", "candidate_non_compliance", "E8, E15", "2024-06")
    assert st["BO1B4"][:5] == ("O1", "P1", "office", True, "B4_direct_award_from_5k")      # ufficio aggregato al padre
    assert st["BA1B1"][:5] == ("A1", "A1", "autonomous", True, "B1_framework_call_off")    # autonomo a parte, nel perimetro
    assert st["BO2L6"][:5] == ("O2", "O2", "office_parent_outside", False, "L6_award_below_threshold_only")
    assert st["BNPB5"][:5] == (ex.REDACTED_ENTITY, ex.REDACTED_ENTITY, "self", False, "B5_negotiated_no_notice")
    assert st["BZZL5"][:5] == ("Z9", "Z9", "self", False, "L5_direct_award_notice")
    assert "BP1OK" not in st and "BNEW" not in st                                          # solo C1-bis e C1
    cs = s["cig_status"]
    assert cs["rows"] == sum(s["totals"].values()) == 6 and cs["by_status"] == s["by_status"]
    assert cs["by_status_in_perimeter"] == {"candidate_non_compliance": 2, "exempt_interpretation": 1}
    assert cs["natural_person_rows"] == 1 and cs["entities"] == {"raw": 6, "aggregated": 5}
    assert s["method_version"] == level0.METHOD + "+" + ex.EXEMPTIONS_METHOD == "pvl-0.1.2+exemptions-0.2.1"
    assert list(_status(tmp / "out" / "cig_status.parquet")) == sorted(st)  # righe in ordine di CIG
    assert NP not in (tmp / "out" / "queries.sql").read_text(encoding="utf-8")


def test_no_office_map_no_aggregation(mirror):
    d, pvl, l0, *_, tmp = mirror
    s = ex.run(l0, d, pvl, tmp / "out", threads=1, memory="512MB")
    st = _status(tmp / "out" / "cig_status.parquet")
    assert st["BO1B4"][1:4] == ("O1", "self", False) and s["cig_status"]["office_map"] is None


def test_declared_difference_and_reproduction(mirror):
    import duckdb
    d, pvl, l0, omap, per, tmp = mirror
    other = tmp / "redacted.parquet"  # come l'export pubblicabile: persone fisiche oscurate nel livello 0
    duckdb.connect().execute(f"""COPY (SELECT * REPLACE (CASE WHEN entity_id = '{NP}' THEN '{ex.REDACTED_ENTITY}'
        ELSE entity_id END AS entity_id) FROM '{l0}') TO '{other}' (FORMAT parquet)""")
    out = tmp / "out"
    assert ex.main(["--level0", str(l0), "--cig-dir", str(d), "--pvl", str(pvl), "--out", str(out), "--threads", "1",
                    "--memory", "512MB", "--office-map", str(omap), "--perimeter", str(per),
                    "--compare-level0", str(other)]) == 0
    diff = json.loads((out / "level0_difference.json").read_text(encoding="utf-8"))
    assert diff["rows_differing_by_column"] == {"entity_id": 1} and diff["rows_only_a"] == diff["rows_only_b"] == 0
    assert diff["cig_status"]["rows_differing_by_column"] == {}        # stessi stati, stessi enti dopo l'oscuramento
    assert not any(p.name.startswith("other-") for p in out.iterdir())  # la cartella temporanea non resta
    s = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert s["level0_difference"] == "level0_difference.json"
    # --expect: stessi numeri di un run precedente
    out2 = tmp / "out2"
    assert ex.main(["--level0", str(l0), "--cig-dir", str(d), "--pvl", str(pvl), "--out", str(out2), "--threads", "1",
                    "--memory", "512MB", "--office-map", str(omap), "--perimeter", str(per),
                    "--expect", str(out / "summary.json")]) == 0
    r = json.loads((out2 / "summary.json").read_text(encoding="utf-8"))["reproduces"]
    assert all(r["equal"].values()) and r["cig_status_equal_by_status"]


def test_new_identifiers_in_english():
    for k in [*ex.CIG_STATUS_COLUMNS, *ex.ENTITY_RELATIONS, ex.REDACTED_ENTITY, ex.EXEMPTIONS_METHOD.replace("-", "_").replace(".", "_")]:
        assert re.fullmatch(r"[A-Za-z0-9_]+", k), k


def test_stable_dimension_order(mirror):
    """exemptions-0.2.1: pareggi dei dim_*.csv in ordine di valore, signals.csv nell'ordine di SIGNALS."""
    d, pvl, l0, omap, per, tmp = mirror
    outs = [tmp / "o1", tmp / "o2"]
    for out in outs:
        ex.run(l0, d, pvl, out, threads=2, memory="512MB", office_map=omap, perimeter=per)
    names = sorted(p.name for p in outs[0].iterdir() if p.suffix in (".csv", ".parquet"))
    assert "dim_procedure.csv" in names and "signals.csv" in names
    for name in names:
        assert (outs[0] / name).read_bytes() == (outs[1] / name).read_bytes(), name
    dim = (outs[0] / "dim_region.csv").read_text(encoding="utf-8").splitlines()[1:]
    assert len(dim) == 1 and dim[0].startswith("LAZIO,")
    proc = [r.split(",") for r in (outs[0] / "dim_procedure.csv").read_text(encoding="utf-8").splitlines()[1:]]
    keys = [(-(int(r[-2]) + int(r[-1])), r[0]) for r in proc]
    assert keys == sorted(keys)                                          # totale decrescente, poi valore
    sig = [r.split(",")[0] for r in (outs[0] / "signals.csv").read_text(encoding="utf-8").splitlines()[1:]]
    assert sig == list(ex.SIGNALS)
