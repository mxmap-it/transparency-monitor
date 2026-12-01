"""Test senza rete della verifica A4 (tools/pvl/a4_sample.py): campione deterministico e regole sul mirror locale."""
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "pvl"))
sys.path.insert(0, str(ROOT))
duckdb = pytest.importorskip("duckdb")
import a4_sample as a4  # noqa: E402

NP = "RSSMRA80A01H501U"
# cig, family, outcome, pub_month, entity_cf
STATUS = [
    ("BGAP000001", "B6_procedure_with_notice", "C1bis_no_pvl_notice", "2024-06", "E1"),
    ("BSDA000001", "B6_procedure_with_notice", "C1bis_no_pvl_notice", "2024-07", "E1"),
    ("BNOOUT0001", "B6_procedure_with_notice", "C1bis_no_pvl_notice", "2024-08", NP),      # RdO del MePA
    ("BLOT000001", "B6_procedure_with_notice", "C1bis_no_pvl_notice", "2024-09", "E2"),
    ("BCONF00001", "B4_direct_award_from_5k", "C1bis_no_pvl_notice", "2024-02", "E2"),
    ("BL5LINK001", "L5_direct_award_notice", "C1_no_link", "2024-05", "E3"),
    ("BL5OK00001", "L5_direct_award_notice", "C1_no_link", "2024-06", "E3"),
    ("BL6SDA0001", "L6_award_below_threshold_only", "C1_no_link", "2024-05", "E3"),
    ("BL6INA0001", "L6_award_below_threshold_only", "C1_no_link", "2024-06", "E3"),
    ("BL6NON0001", "L6_award_below_threshold_only", "C1_no_link", "2024-07", "E3"),  # SDA «none»: nessun sistema
    ("BEXEMPT001", "B1_framework_call_off", "C1bis_no_pvl_notice", "2024-06", "E3"),  # non candidata: fuori campione
]
MIRROR_HDR = ["cig", "numero_gara", "tipo_scelta_contraente", "modalita_realizzazione", "oggetto_gara", "oggetto_lotto",
              "stato", "DATA_CANCELLAZIONE", "ESITO", "DATA_COMUNICAZIONE_ESITO", "data_scadenza_offerta",
              "DATA_ULTIMO_PERFEZIONAMENTO", "cf_amministrazione_appaltante", "data_pubblicazione"]


def _notice(ida, cig, link=None, sda=None, active=True, obscured=False, cig_key="cig"):
    fields = {"documenti_di_gara_link": link} if link is not None else {}
    item = {cig_key: cig, "tipo_oggetto": "lotto"}
    if sda:
        item["sistema_dinamico_acquisizione"] = sda
    return {"idAvviso": ida, "codiceScheda": "AD3", "attivo": active, "oscurato": obscured,
            "templates": [{"template": {"sections": [{"name": "B", "fields": fields},
                                                      {"name": "C", "items": [item]}]}}]}


def _blob(d: Path, content: list, name: str | None = None) -> str:
    raw = json.dumps({"content": content}).encode()
    h = hashlib.sha256(raw).hexdigest()
    n = name or h
    p = d / n[:2] / n[2:4] / f"{n}.json.gz"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(gzip.compress(raw))
    return n


@pytest.fixture()
def world(tmp_path):
    con = duckdb.connect()
    con.execute("CREATE TABLE s(cig VARCHAR, entity_cf VARCHAR, entity_id VARCHAR, entity_relation VARCHAR, "
                "in_perimeter BOOLEAN, outcome VARCHAR, family VARCHAR, status VARCHAR, hypothesis VARCHAR, pub_month VARCHAR)")
    for cig, fam, outcome, month, cf in STATUS:
        con.execute("INSERT INTO s VALUES (?, ?, ?, 'self', true, ?, ?, 'x', 'E1', ?)", [cig, cf, cf, outcome, fam, month])
    cs = tmp_path / "cig_status.parquet"
    con.execute(f"COPY s TO '{cs}' (FORMAT parquet)")
    cig_dir = tmp_path / "cig"
    cig_dir.mkdir()

    def row(cig, tender, result="AGGIUDICATA", subject="FORNITURA", deadline="2024-06-20", published="2024-06-01"):
        r = dict.fromkeys(MIRROR_HDR, "")
        r.update(cig=cig, numero_gara=tender, tipo_scelta_contraente="PROCEDURA APERTA", oggetto_gara=subject,
                 stato="ATTIVO", ESITO=result, DATA_ULTIMO_PERFEZIONAMENTO="2024-06-01", cf_amministrazione_appaltante="E1",
                 data_pubblicazione=published, data_scadenza_offerta=deadline)
        return ";".join(r[h] for h in MIRROR_HDR)
    (cig_dir / "cig_csv_2024_06.csv").write_text("\n".join([";".join(MIRROR_HDR),
        row("BGAP000001", "G1", result=""), row("BSDA000001", "CONSIP_FARMACI_42", result=""),
        row("BNOOUT0001", "CONSIP_RDO_77", result=""), row("BLOT000001", "G4", result="", deadline="2024-08-01"),
        row("BLOT000002", "G4"), row("BCONF00001", "G5", result=""), row("BL5LINK001", "G6"), row("BL5OK00001", "G7"),
        row("BL6SDA0001", "G8"), row("BL6INA0001", "G9"), row("BL6NON0001", "G10"),
        row("BLATEST001", "G11", published="2024-07-01")]) + "\n", encoding="utf-8")
    # lotto di aggiornamento: BCONF00001 riceve l'esito (vince la versione più recente, R1)
    (cig_dir / "20261001-cig_csv.csv").write_text("\n".join([";".join(MIRROR_HDR), row("BCONF00001", "G5")]) + "\n",
                                                   encoding="utf-8")
    awards = tmp_path / "awards.csv"
    awards.write_text('"cig";"esito"\n"BCONF00001";"AGGIUDICATA"\n', encoding="utf-8")
    pvl = tmp_path / "link_cig.csv"
    pvl.write_text("\n".join(["cig,id_avviso,codice_scheda,documenti_di_gara_link",
                              "BLOT000002,n0,P1_16,https://x.example/g4", "BL5LINK001,n1,AD3,", "BL5OK00001,n2,AD3,",
                              "BL6SDA0001,n3,A2_29,", "BL6INA0001,n4,A2_29,", "BL6NON0001,n5,A2_29,"]) + "\n",
                   encoding="utf-8")
    blobs = tmp_path / "blobs"
    good = _blob(blobs, [
        _notice("g1", "BGAP000001"),                                     # C1-bis che l'estrazione non ha visto
        _notice("c1", "BCONF00001", cig_key="cig_collegato"),            # solo citato: non spiega nulla
        _notice("n1", "BL5LINK001", link="https://x.example/doc"),
        _notice("n2", "BL5OK00001", link=""),
        _notice("n3", "BL6SDA0001", sda="Sistema dinamico di acquisizione istituito"),
        _notice("n4", "BL6INA0001", obscured=True),
        _notice("n5", "BL6NON0001", sda="none"),
    ])
    bad = _blob(blobs, [_notice("z", "BNOOUT0001")], name="0" * 64)     # sha256 diverso dal nome: si scarta
    idx = tmp_path / "indice.jsonl"
    idx.write_text("\n".join(json.dumps({"sha256": h}) for h in (good, good, bad)) + "\n", encoding="utf-8")
    args = ["--cig-status", str(cs), "--out", str(tmp_path / "out"), "--cig-dir", str(cig_dir), "--awards",
            str(awards), "--pvl", str(pvl), "--pvl-index", str(idx), "--blobs", str(blobs), "--threads", "1",
            "--memory", "512MB"]
    return args, tmp_path / "out"


def test_rules_and_evidence(world):
    args, out = world
    assert a4.main(args) == 0
    rows = {r["cig"]: r for r in csv.DictReader((out / "a4_sample.csv").open(encoding="utf-8"))}
    assert set(rows) == {c for c, f, *_ in STATUS if f != "B1_framework_call_off"}
    v = {c: r["verdict"] for c, r in rows.items()}
    u = a4.UNEXPLAINED
    assert v == {"BGAP000001": "explained_extraction_gap", "BSDA000001": "explained_sda",
                 "BNOOUT0001": "unresolved_no_outcome", "BLOT000001": "unresolved_other_lot_in_pvl",
                 "BCONF00001": u, "BL5LINK001": "explained_extraction_gap", "BL5OK00001": u,
                 "BL6SDA0001": "explained_sda", "BL6INA0001": "unresolved_inactive_notice", "BL6NON0001": u}
    # prove contro «mai partita»: CIG perfezionato, scadenza delle offerte prima della data del mirror (1/7/2024)
    assert rows["BNOOUT0001"]["tender_group"] == "consip_rdo" and rows["BNOOUT0001"]["perfected_on"] == "2024-06-01"
    assert rows["BNOOUT0001"]["offer_deadline_passed"] == "True" and rows["BLOT000001"]["offer_deadline_passed"] == "False"
    assert rows["BSDA000001"]["tender_group"] == "consip_farmaci" and rows["BGAP000001"]["tender_group"] == "other"
    assert rows["BCONF00001"]["archive_mentions_other"] == "1" and rows["BCONF00001"]["latest_file"] == "20261001-cig_csv.csv"
    assert rows["BCONF00001"]["award_records"] == "1" and rows["BSDA000001"]["sda_signal"] == "tender_consip_farmaci"
    assert rows["BNOOUT0001"]["entity_cf"] == a4.ex.REDACTED_ENTITY and NP not in (out / "a4_sample.csv").read_text()
    assert len(rows["BL5LINK001"]["archive_blob_sha256"]) == 64
    s = json.loads((out / "a4_summary.json").read_text(encoding="utf-8"))
    assert s["sample"] == 10 and s["verdicts"][u] == 3 and s["network"].startswith("none")
    assert s["schema"] == "visibilita-pa.pvl.a4/0.2" and s["mirror_as_of"] == "2024-07-01"
    assert s["method_version"] == a4.ex.EXEMPTIONS_METHOD == "exemptions-0.2.1"
    assert s["archive"]["sha256_mismatch"] == 1 and s["archive"]["blobs"] == 2  # indice con righe ripetute
    assert "confirmation_rate" not in s and "confirmed" not in json.dumps(s["verdicts"])
    assert s["by_family"]["L5_direct_award_notice"]["unexplained"] == 1
    b6 = s["by_family"]["B6_procedure_with_notice"]
    assert b6["verdicts"]["unresolved_no_outcome"] == 1
    assert (b6["unexplained"], b6["unresolved"], b6["explained"]) == (0, 2, 2)
    assert (b6["rate_low"], b6["rate_high"]) == (0.0, 0.5)
    assert b6["unresolved_by_tender_group"] == {"consip_rdo": 1, "other": 1}
    # popolazione dal mirror (tutti i candidati, non solo il campione)
    pop = s["mirror_population"]["B6_procedure_with_notice"]
    assert pop["cigs"] == 4 and pop["no_outcome"] == 4 and pop["no_outcome_perfected"] == 4
    assert pop["no_outcome_offer_deadline_passed"] == 3                # BLOT000001 scade dopo la data del mirror
    assert pop["tender_group"] == {"consip_rdo": 1, "consip_farmaci": 1, "consip_other": 0, "other": 2}
    assert s["mirror_population"]["B4_direct_award_from_5k"]["no_outcome"] == 0  # BCONF00001 ha l'esito nel 2026
    est = s["estimate"]
    assert est["low"]["rate"] <= est["high"]["rate"] and "non riportato" in est["raw_sample_share"]
    assert est["low"]["ci95"][0] <= est["low"]["rate"] <= est["low"]["ci95"][1]
    assert set(s["inputs"]) == {"cig_status", "cig_files", "awards", "pvl_extract", "pvl_index", "level0_summary"}
    assert set(s["by_family"]) == {"B4_direct_award_from_5k", "B6_procedure_with_notice", "L5_direct_award_notice",
                                   "L6_award_below_threshold_only"}
    assert len(s["inputs"]["cig_files"]) == 2 and all(len(x) == 64 for x in s["inputs"]["cig_files"].values())


def test_deterministic_sample():
    rows = [{"cig": f"B{i:09d}", "family": "F", "pub_month": f"2024-0{1 + i % 3}"} for i in range(30)]
    a = a4.draw(rows, "s1")
    assert a == a4.draw(list(reversed(rows)), "s1")            # non dipende dall'ordine delle righe
    assert sorted(r["pub_month"] for r in a) == ["2024-01", "2024-02", "2024-03"]  # uno per mese
    assert len(a4.draw(rows, "s1", per_cell=2)) == 6
    assert {r["cig"] for r in a} != {r["cig"] for r in a4.draw(rows, "other-seed")}


def test_sda_field_values():
    for v, sda in [("Nessun sistema dinamico di acquisizione", False), ("none", False), ("dps-list", True),
                   ("dps-nlist", True), ("Sistema dinamico di acquisizione utilizzabile solo da committenti elencati", True)]:
        assert (a4.sda_signal({}, [{"sda": [v]}]) == "notice_field") is sda, v


def test_wilson_mover_and_families():
    assert a4.wilson(0, 0) == (0.0, 1.0)
    lo, hi = a4.wilson(0, 10)
    assert lo == 0.0 and abs(hi - 0.2775) < 1e-3
    lo, hi = a4.wilson(5, 10)
    assert abs(lo - 0.2366) < 1e-3 and abs(hi - 0.7634) < 1e-3
    assert a4.candidate_families() == ["B4_direct_award_from_5k", "B6_procedure_with_notice", "L5_direct_award_notice",
                                       "L6_award_below_threshold_only"]
    for k in [*a4.VERDICTS, *a4.SAMPLE_COLUMNS, *a4.TENDER_GROUPS]:
        assert k.replace("_", "").isalnum() and k.isascii(), k
    assert set(a4.RULES_IT) == set(a4.VERDICTS) and "confirmed" not in a4.VERDICTS
    # MOVER: con un solo strato coincide con il suo intervallo; con due strati sta fra i due
    assert a4.mover([(1.0, 0.5, 0.2366, 0.7634)]) == pytest.approx((0.5, 0.2366, 0.7634))
    est, lo, hi = a4.mover([(0.5, 1.0, 0.7, 1.0), (0.5, 0.0, 0.0, 0.3)])
    assert est == 0.5 and (lo, hi) == pytest.approx((0.35, 0.65))  # ogni lato prende solo la distanza dello strato
    est, lo, hi = a4.mover([(0.5, 0.5, 0.3, 0.7), (0.5, 0.5, 0.3, 0.7)])
    assert (lo, hi) == pytest.approx((0.5 - 0.1 * 2 ** 0.5, 0.5 + 0.1 * 2 ** 0.5))
    assert [a4.tender_group(x) for x in ("CONSIP_RDO_1", "consip_farmaci_2", "CONSIP_GARE_3", "4080542", "")] == \
        ["consip_rdo", "consip_farmaci", "consip_other", "other", "other"]


def test_cli_options_in_english():
    import argparse
    parsers = []
    orig = argparse.ArgumentParser.parse_args

    def grab(self, *a, **k):
        parsers.append(self)
        raise SystemExit(0)
    argparse.ArgumentParser.parse_args = grab
    try:
        with pytest.raises(SystemExit):
            a4.main([])
    finally:
        argparse.ArgumentParser.parse_args = orig
    opts = {o for act in parsers[0]._actions for o in act.option_strings if o.startswith("--")}
    assert opts == {"--help", "--cig-status", "--out", "--seed", "--per-cell", "--cig-dir", "--awards", "--pvl",
                    "--pvl-index", "--blobs", "--level0-summary", "--threads", "--memory"}
