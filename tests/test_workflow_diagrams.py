"""Workflow visuali (visibilita_pa/dashboards/workflow_diagrams.py, T-008)."""
import xml.etree.ElementTree as ET
from html import escape

from visibilita_pa.dashboards import workflow_diagrams as WD


def test_every_flow_renders_valid_svg_with_text_alternative(tmp_path):
    for fid, f in WD.FLOWS.items():
        root = ET.fromstring(WD.svg(fid))
        assert root.tag.endswith("svg") and root.get("aria-label") == f["title"]
        for _t, _d, origin, exits in f["steps"]:
            assert origin in WD.ORIGIN and all(tone in WD.TONE for tone, _ in exits)
        assert all(escape(step[0]) in WD.text_alt(fid) for step in f["steps"])
    WD.write_files(tmp_path)
    assert {p.name for p in tmp_path.iterdir()} == {f"flusso-{fid}.svg" for fid in WD.FLOWS}


def test_no_ip_or_secrets_in_diagrams():
    import re
    for fid in WD.FLOWS:
        assert not re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", WD.svg(fid))
