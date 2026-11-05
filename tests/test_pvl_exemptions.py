"""Test senza rete dell'analisi delle esenzioni PVL e della dashboard «exemptions» (riproducibilità)."""
import csv
import json
import re
import sys
from pathlib import Path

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
