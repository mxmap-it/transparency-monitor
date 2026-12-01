"""tools/pvl/b1_parent_split.py (W1-16, scheda D11): tipo del CIG padre dei contratti B1 su un mirror finto.
Nessuna rete; file temporanei sotto la basetemp di pytest."""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADER = ["cig", "cig_accordo_quadro", "oggetto_gara", "oggetto_lotto", "importo_lotto", "importo_complessivo_gara",
          "data_pubblicazione", "modalita_realizzazione", "cf_amministrazione_appaltante"]


def _tool():
    spec = importlib.util.spec_from_file_location("b1_parent_split", ROOT / "tools" / "pvl" / "b1_parent_split.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _write(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, delimiter=";", quoting=csv.QUOTE_ALL)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in HEADER})


def test_parent_kinds_codes_and_art111_bound(tmp_path):
    import duckdb

    mirror = tmp_path / "cig"
    mirror.mkdir()
    # padri: anni vecchi e nuovi, modalità dichiarate o solo nell'oggetto
    _write(mirror / "cig_csv_2022_05.csv", [
        {"cig": "P_OLD_AQ", "modalita_realizzazione": "ACCORDO QUADRO", "data_pubblicazione": "2022-05-02",
         "importo_lotto": "500000"},
        {"cig": "P_CONV", "modalita_realizzazione": "CONVENZIONE", "data_pubblicazione": "2022-05-03",
         "importo_lotto": "9000000", "cf_amministrazione_appaltante": "05359681003"},
    ])
    _write(mirror / "cig_csv_2024_02.csv", [
        {"cig": "P_AQ", "modalita_realizzazione": "ACCORDO QUADRO", "data_pubblicazione": "2024-02-01",
         "importo_lotto": "300000.50"},
        {"cig": "P_AQ_SMALL", "modalita_realizzazione": "ACCORDO QUADRO", "data_pubblicazione": "2024-02-01",
         "importo_lotto": "90000"},
        {"cig": "P_TXT_CONV", "modalita_realizzazione": "CONTRATTO D'APPALTO", "data_pubblicazione": "2024-02-05",
         "oggetto_gara": "GARA PER LA STIPULA DI UNA CONVENZIONE AI SENSI DELL'ART. 26", "importo_lotto": "1000000"},
        {"cig": "P_SDA", "modalita_realizzazione": "CONTRATTO D'APPALTO", "data_pubblicazione": "2024-02-06",
         "oggetto_gara": "APPALTO SPECIFICO PER LA FORNITURA DI FARMACI", "importo_lotto": "1000000"},
        {"cig": "P_MUTE", "modalita_realizzazione": "CONTRATTO D'APPALTO", "data_pubblicazione": "2024-02-07",
         "oggetto_gara": "FARMACI 2025", "importo_lotto": "1000000"},
        # figli (B1) con il loro padre
        {"cig": "C1", "cig_accordo_quadro": "P_AQ"}, {"cig": "C2", "cig_accordo_quadro": "P_AQ_SMALL"},
        {"cig": "C3", "cig_accordo_quadro": "P_OLD_AQ"}, {"cig": "C4", "cig_accordo_quadro": "P_CONV"},
        {"cig": "C5", "cig_accordo_quadro": "P_TXT_CONV"}, {"cig": "C6", "cig_accordo_quadro": "P_SDA"},
        {"cig": "C7", "cig_accordo_quadro": "P_MUTE"}, {"cig": "C8", "cig_accordo_quadro": "MISSING"},
        {"cig": "C9", "cig_accordo_quadro": ""},
    ])
    # lotto di aggiornamento: il padre di C2 cambia (vince l'ultima versione, come R1)
    _write(mirror / "20260401-cig_csv.csv", [{"cig": "C2", "cig_accordo_quadro": "P_AQ"}])
    status = tmp_path / "cig_status.parquet"
    c = duckdb.connect()
    c.execute("CREATE TABLE s(cig VARCHAR, in_perimeter BOOLEAN, family VARCHAR)")
    c.executemany("INSERT INTO s VALUES (?, ?, ?)", [(f"C{i}", i != 4, "B1_framework_call_off") for i in range(1, 10)]
                  + [("X1", True, "B4_direct_award_from_5k")])
    c.execute(f"COPY s TO '{status}' (FORMAT parquet)")

    out = tmp_path / "out" / "split.csv"
    s = _tool().run(status, mirror, out, threads=1, memory="512MB", tmp=tmp_path / "duck")
    kinds = {k: v["cigs"] for k, v in s["by_parent_kind"].items()}
    assert kinds == {"framework_agreement": 3, "convention": 2, "dps_specific_contract": 1, "undetermined": 1,
                     "parent_not_found": 1, "no_parent_cig": 1}
    assert s["b1_cigs"] == 9 and s["b1_cigs_in_perimeter"] == 8
    # [V] art. 111 c.3: solo accordo quadro, nuovo codice, lotto ≥ 140.000 € (C1, e C2 dopo l'aggiornamento)
    assert s["art111c3_upper_bound"] == {"cigs": 2, "cigs_in_perimeter": 2}
    assert s["by_kind_and_code"]["framework_agreement/dlgs50"]["cigs"] == 1
    assert s["by_kind_and_basis"]["convention/object_text"]["cigs"] == 1
    assert s["by_kind_and_consip"]["convention/consip"] == {"cigs": 1, "cigs_in_perimeter": 0}
    with out.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert sum(int(r["cigs"]) for r in rows) == 9
    assert json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))["csv"]["rows"] == len(rows)
    assert not (tmp_path / "duck").exists()
