"""Pagina dei percorsi probatori (tools/build_paths_page.py): rende anche senza fonti, non inventa numeri,
segna il confine fra misura passiva e attiva, identificatori in inglese."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("paths_page", ROOT / "tools" / "build_paths_page.py")
pp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pp)


def _empty() -> dict:
    return {"generated": "2026-12-03T08:00:00Z", "errors": ["imbuto AT: OperationalError"], "funnel": None,
            "recheck": None, "countercheck": None, "pvl_l1": None, "pvl_l2": None, "monitor": None}


def _full() -> dict:
    s = _empty()
    s["errors"] = []
    s["funnel"] = {"total": 100, "status": {"found_from_home": 60, "not_found_from_home": 5, "no_home_url": 10,
                                            "home_unreachable": 20, "captcha_challenge": 3, "found_not_linked": 2},
                   "found_at": {"L0": 50, "L2": 6, "L4": 4}, "attempts": {"L0": {"found": 50, "not_found": 5}},
                   "attempts_total": 200, "per_entity": {"1": 70, "5": 20}, "evidence": {"attempts": 200,
                   "screenshots": 40, "dom": 120}, "l5_queue": 23, "l5_done": 0, "not_found_known_at": 2,
                   "known_at_entities": 30, "by_entity": {}}
    s["recheck"] = {"confirmations": {"confirmed": 3}, "days": [["2026-12-02", "at_not_live", 2]], "measures": 9,
                    "ndays": 3, "transitions": [["at_compliant", "at_not_indexable", 1], ["at_not_indexable",
                                                                                         "at_compliant", 2]],
                    "changed_from_first": 3, "chain_diff": 1, "ladder": {}}
    s["countercheck"] = {"verdicts": {"recovered": 4, "datacenter_blocked": 5, "blocked_everywhere": 1},
                         "deferred": 1, "screenshots": 0, "first": "2026-11-22", "last": "2026-12-03"}
    s["pvl_l2"] = {"c5": {"specific": 1, "generic": 1, "not_decidable": 1}, "c6": {"present": 1},
                   "c5_not_decidable": [["js_rendered", 1]], "urls": 3}
    s["monitor"] = {"headline": {"at": {"confirmed": 7, "candidate": 8}, "pvl": {"confirmed": 9, "candidate": 10}},
                    "months": ["2026-11"], "regions": [{"region": "<Molise>", "entities": 1, "at_confirmed": 0,
                                                        "at_candidate": 1, "pvl_confirmed": 0, "pvl_candidate": 0,
                                                        "funnel_not_found": 0}], "generated": "x"}
    return s


def test_renders_without_sources():
    html = pp.render(_empty(), 0)
    assert "fonte non disponibile" in html and "fonti non disponibili" in html
    assert "name=\"robots\"" not in html  # D9: nessun noindex nelle pagine pubbliche


def test_renders_real_shape_and_escapes():
    s = _full()
    html = pp.render(s, 2)
    assert "&lt;Molise&gt;" in html and "<Molise>" not in html
    assert "misura passiva" in html and "misura attiva" in html  # confine passivo/attivo nei grafici
    assert "Richiesta di accesso civico" in html and "non implementata" in html
    k = pp.kpis(s)
    assert k["attempts_median"] == 1 and k["attempts_max"] == 5
    assert k["funnel_done"] == 100 and k["l2_not_decidable"] == 1


def test_history_one_row_per_day(tmp_path, monkeypatch):
    monkeypatch.setattr(pp, "CACHE", tmp_path)
    k = pp.kpis(_full())
    assert pp.append_history(k) == 1
    assert pp.append_history(k) == 1
    rows = (tmp_path / "kpi-history.jsonl").read_text().splitlines()
    assert len(rows) == 1 and json.loads(rows[0])["date"] == "2026-12-03"


def test_identifiers_in_english():
    keys = list(pp.kpis(_full())) + list(pp.SEG_CLASS) + list(pp.STATE_LABEL)
    for k in keys:
        assert re.fullmatch(r"[A-Za-z0-9_]+", k), k
