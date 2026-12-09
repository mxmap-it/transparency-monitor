"""Regola di progetto (Fabio, 9/12/2026): ogni classe di violazione ha la sua spiegazione grafica."""
import xml.etree.ElementTree as ET
from pathlib import Path

from visibilita_pa.dashboards import violation_diagrams as VD

ROOT = Path(__file__).resolve().parents[1]


def test_every_violation_class_has_a_diagram():
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import make_real_data as mr
    codes = {c for c, *_ in mr.AT_CLASSES} | {c for c, *_ in mr.PVL_CLASSES} | {mr.AT_MISSING}
    assert codes <= set(VD.SPECS), f"classi senza diagramma: {sorted(codes - set(VD.SPECS))}"


def test_diagrams_are_wellformed_standalone_svg(tmp_path):
    for code in VD.SPECS:
        root = ET.fromstring(VD.svg(code))
        assert root.tag.endswith("svg") and root.get("role") == "img"
        assert root.find("{http://www.w3.org/2000/svg}title").text
    assert set(VD.write_files(tmp_path)) == set(VD.SPECS)
    assert (tmp_path / "at_not_indexable.svg").read_text().startswith("<?xml")
