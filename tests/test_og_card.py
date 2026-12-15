"""Anteprima social (T-012): cifre solo da run.json, meta Open Graph e Twitter complete in ogni pagina."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("og_card", ROOT / "tools" / "og_card.py")
og = importlib.util.module_from_spec(spec)
sys.modules["og_card"] = og
spec.loader.exec_module(og)

RUN = {"run_id": "2026-12-review", "generated": "2026-12-15T09:48:06Z", "months": ["2026-12"],
       "entities": [{}] * 3, "headline": {"at": {"confirmed": 3711, "candidate": 1290},
                                          "pvl": {"confirmed": 114598, "candidate": 226405}}}


def test_figures_come_from_run_json():
    f = og.figures(RUN)
    assert f["entities"] == 3 and f["at_conf"] == 3711 and f["pvl_cand"] == 226405
    assert f["when"] == "15 dicembre 2026" and f["giro"] == "giro di dicembre 2026"


def test_card_writes_the_numbers_in_italian_format():
    s = og.card_svg(og.figures(RUN))
    for txt in ("3.711", "1.290", "114.598", "226.405", "Misuriamo la trasparenza di 3 enti pubblici",
                "giro di dicembre 2026"):
        assert txt in s, txt
    assert 'viewBox="0 0 1200 630"' in s
