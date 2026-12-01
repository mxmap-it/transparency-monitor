"""Schede di decisione per Fabio (W1-16, decisions/pending-2026-12/): forma minima verificabile.

Criterio di chiusura del pacchetto: ogni scheda ha domanda chiusa, opzioni, proposta e numeri datati di run.json;
l'indice le elenca tutte. Nessuna rete, solo lettura dei file del repository.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CARDS_DIR = ROOT / "decisions" / "pending-2026-12"
REQUIRED_SECTIONS = ("## Domanda", "## Opzioni", "## Proposta", "## Numeri")
RUN_REF = re.compile(r"run\.json`?[:,] run `2026-11-review`, generato il 20\d\d-\d\d-\d\dT\d\d:\d\d:\d\dZ")
CARD_NAME = re.compile(r"d(\d\d)-[a-z0-9-]+\.md")


def _cards() -> list[Path]:
    return sorted(p for p in CARDS_DIR.glob("d*.md") if CARD_NAME.fullmatch(p.name))


def test_all_fifteen_cards_exist():
    numbers = [int(CARD_NAME.fullmatch(p.name).group(1)) for p in _cards()]
    assert numbers == list(range(1, 16)), numbers


def test_cards_have_closed_question_options_proposal_and_dated_numbers():
    for p in _cards():
        text = p.read_text(encoding="utf-8")
        n = int(CARD_NAME.fullmatch(p.name).group(1))
        assert text.startswith(f"# D{n} — "), p.name
        for sec in REQUIRED_SECTIONS:
            assert sec in text, (p.name, sec)
        # le opzioni sono almeno due, in grassetto (A., B., …)
        opts = text.split("## Opzioni", 1)[1].split("\n## ", 1)[0]
        assert len(re.findall(r"\*\*[A-C]\.\*\*", opts)) >= 2, p.name
        # la proposta nomina una delle opzioni
        prop = text.split("## Proposta", 1)[1].split("\n## ", 1)[0]
        assert re.search(r"\*\*[A-C]", prop), p.name
        # numeri con la data di run.json (stesso run per tutte le schede)
        assert RUN_REF.search(text.replace("\n", " ")), p.name
        assert "**Stato:**" in text, p.name


def test_index_lists_every_card_and_the_same_run():
    index = (CARDS_DIR / "README.md").read_text(encoding="utf-8")
    for p in _cards():
        assert f"]({p.name})" in index, p.name
    assert "16c1873bf5d5ad5d9a2e6afc4325721ee7c2bc10003646c44c5c666e7fd29b6c" in index


def test_card_file_names_and_csv_columns_in_english():
    for p in CARDS_DIR.iterdir():
        assert re.fullmatch(r"[a-z0-9-]+\.(md|csv|json)|README\.md", p.name), p.name
    with (CARDS_DIR / "d13-office-resources-elsewhere.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 49 and len({r["entity_id"] for r in rows}) == 24
    for k in rows[0]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k


def test_b1_parent_split_adds_up_and_matches_cards():
    """D11: B1 per tipo di padre (tools/pvl/b1_parent_split.py). Il CSV somma ai 468.980 CIG di B1, il riepilogo
    coincide col CSV, e le schede citano la quota [V] dell'art. 111 c.3 con lo stesso numero."""
    with (CARDS_DIR / "d11-b1-parent-split.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for k in rows[0]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k
    summary = json.loads((CARDS_DIR / "d11-b1-parent-split.json").read_text(encoding="utf-8"))
    total = sum(int(r["cigs"]) for r in rows)
    inside = sum(int(r["cigs_in_perimeter"]) for r in rows)
    assert total == summary["b1_cigs"] == 468980
    assert inside == summary["b1_cigs_in_perimeter"] == 450205
    v = sum(int(r["cigs"]) for r in rows if (r["parent_kind"], r["parent_code"], r["parent_amount_class"])
            == ("framework_agreement", "dlgs36", "ge_140k"))
    assert v == summary["art111c3_upper_bound"]["cigs"] == 111310
    by_kind = {k: x["cigs"] for k, x in summary["by_parent_kind"].items()}
    assert sum(by_kind.values()) == total
    for k, n in by_kind.items():
        assert n == sum(int(r["cigs"]) for r in rows if r["parent_kind"] == k), k
    assert not summary["cig_status"]["path"].startswith("/")
    for card in ("d02-c1-totals.md", "d11-pvl-exemptions-dossier.md"):
        assert "111.310" in (CARDS_DIR / card).read_text(encoding="utf-8"), card
