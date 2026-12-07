"""Portale Bootstrap Italia (visibilita_pa/dashboards/portal.py) e stato dei lavori (tools/build_status.py)."""
import importlib.util
from pathlib import Path

from visibilita_pa.dashboards import portal

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_status", ROOT / "tools/build_status.py")
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)


def test_render_md_ids_toc_and_tables():
    html, toc = portal.render_md("# T\n\n## Due cose\n\n### Sotto\n\n## Due cose\n\n| a | b |\n|---|---|\n| 1 | 2 |\n")
    assert 'id="due-cose"' in html and 'id="due-cose-2"' in html
    assert [t[:2] for t in toc] == [(2, "due-cose"), (3, "sotto"), (2, "due-cose-2")]
    assert '<table class="table table-sm">' in html


def test_markdown_raw_html_is_escaped():
    html, _ = portal.render_md("<script>alert(1)</script>\n")
    assert "<script>" not in html


def test_relative_links_go_to_github():
    out = portal._rewrite_links('<a href="decisions/x.md">x</a> <a href="#a">a</a> <a href="https://e.it">e</a>',
                                "docs/PERCORSI-PROBATORI.md")
    assert f'href="{portal.REPO}/blob/main/docs/decisions/x.md"' in out and 'href="#a"' in out
    assert 'href="https://e.it"' in out


def test_nav_marks_active_page_and_hides_rup_for_real_runs():
    h = portal.header({"rup": False}, "roadmap.html", "")
    assert 'class="nav-link active" href="roadmap.html" aria-current="page"' in h and "rup.html" not in h
    assert "non è un sito della pubblica amministrazione" in h


def test_progress_only_from_counter_lines():
    assert bs.PROGRESS_RE.search("2026-12-07T08:46:39Z 737750/790710 (6363/h)").groups() == ("737750", "790710")
    assert bs.PROGRESS_RE.search("2026-12-03T15:42:24Z scala: 600 URL; ultimo https://x.it/2026/12") is None


def test_roadmap_items_only_current_tables():
    todo, gates = bs.roadmap_items()
    ids = {x["id"] for x in todo + gates}
    assert ids and all(i.split(".")[0] in ("R11", "R12", "R13", "R14", "R15") for i in ids), ids
    assert not any(x["status"].lower().startswith("fatto") for x in todo + gates)
