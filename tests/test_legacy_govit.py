"""Domini .gov.it scaduti e host interni (visibilita_pa/registry/legacy_govit.py, tools/legacy_govit.py):
decisione di Fabio del 1/12/2026. Nessuna rete: DNS e pagine sono finti."""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import legacy_govit as tool  # noqa: E402

from visibilita_pa.products.at import rules  # noqa: E402
from visibilita_pa.registry import ipa_offices  # noqa: E402
from visibilita_pa.registry import legacy_govit as lg  # noqa: E402


def test_internal_host_only_below_registered_domain():
    assert lg.internal_host("redazione-sito.int.guardiacostiera.gov.it")
    assert lg.internal_host("sitointernet-val.int.guardiacostiera.gov.it")
    assert lg.internal_host("redazione-comuni.regione.fvg.it")
    assert not lg.internal_host("www.asst-val.it") and not lg.internal_host("asst-val.it")
    assert not lg.internal_host("www.guardiacostiera.gov.it")


def test_dead_domain_needs_both_www_variants_dead():
    alive = {"www.guardiacostiera.gov.it": True}
    assert not lg.dead_domain("guardiacostiera.gov.it", alive)      # refuso: la variante www esiste
    assert lg.dead_domain("www.icfoo.gov.it", {})
    assert not lg.dead_domain("www.icfoo.edu.it", {})               # solo .gov.it


def test_candidates_and_confirmation():
    assert lg.candidates("www.icfoo.gov.it", school=True) == ["icfoo.edu.it", "icfoo.it"]
    assert lg.candidates("www.comune.bar.gov.it", school=False) == ["comune.bar.it", "comune.bar.edu.it"]
    assert lg.school_code("istsc_rmic81200x") == "RMIC81200X"
    assert lg.confirm("… C.F. 97000000001 …", "97000000001", "x") == "cf"
    assert lg.confirm("codice meccanografico rmic81200x", "97000000001", "x", "istsc_rmic81200x") == "school_code"
    assert lg.confirm("Benvenuti all'Istituto Comprensivo Via Roma!", "97000000001", "ISTITUTO COMPRENSIVO VIA ROMA") == "name"
    assert lg.confirm("pagina di un altro ente", "97000000001", "IC Foo", "istsc_rmic81200x") == ""


def test_internal_host_is_not_an_at_section():
    assert rules.resource_rule("https://redazione-sito.int.guardiacostiera.gov.it/trasparenza") == "internal_host"
    assert "internal_host" in rules.NOT_A_SECTION
    assert rules.resource_rule("https://www.guardiacostiera.gov.it/portale/amministrazione-trasparente") is None


def _defects(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(tool.DEFECT_COLUMNS)
        w.writerows(rows)


def test_drafts_target_and_text(tmp_path, monkeypatch):
    ipa = {"80234710582": {"ipa_code": "m_d", "name": "Ministero della Difesa", "category": "C1", "site": "",
                           "pec": "udc@postacert.difesa.it"}}
    links = {"80007120399": ipa_offices.OfficeLink("80007120399", "15 Stormo", "m_d", "80234710582",
                                                   "Ministero della Difesa", "ipa_sfe", "SFE X"),
             "80417530583": ipa_offices.OfficeLink("80417530583", "Comando generale", "m_inf", "97532760580",
                                                   "Ministero delle infrastrutture", "override", "at_map: x",
                                                   "autonomous", "Guardia costiera", "sito proprio")}
    assert tool.target_of("80007120399", ipa, links) == ("80234710582", "parent_of_office")
    assert tool.target_of("80417530583", ipa, links) == ("80417530583", "autonomous")
    assert tool.target_of("80234710582", ipa, links) == ("80234710582", "self")
    d = tmp_path / "defects.csv"
    _defects(d, [["80007120399", "Z1", "AV1", "2025-03-01", "documenti_di_gara_link", "https://old.gov.it/g/1",
                  "old.gov.it", lg.LINK_LEGACY],
                 ["80007120399", "Z2", "AV2", "2025-03-02", "indirizzo_internet_sa", "https://old.gov.it",
                  "old.gov.it", lg.LINK_LEGACY]])
    monkeypatch.setattr(tool, "DRAFTS", tmp_path / "drafts")
    monkeypatch.setattr(tool, "IPA_OUT", tmp_path / "none.csv")
    monkeypatch.setattr(tool, "read_ipa", lambda p: ipa)
    monkeypatch.setattr(tool.ipa_offices, "load_map", lambda p: links)
    assert tool.main(["drafts", "--defects", str(d)]) == 0
    idx = list(csv.DictReader(open(tmp_path / "drafts" / "index.csv", encoding="utf-8")))
    assert [(r["cf"], r["n_cig"], r["notified_as"], r["source_cfs"]) for r in idx] == \
        [("80234710582", "1", "parent_of_office", "80007120399")]           # solo il link ai documenti di gara
    t = (tmp_path / "drafts" / "80234710582.txt").read_text(encoding="utf-8")
    assert t.startswith("BOZZA — NON INVIATA") and "udc@postacert.difesa.it" in t
    assert "Al Responsabile della prevenzione della corruzione e della trasparenza" in t
    assert "art. 85, comma 4" in t and "Z1; AV1; 2025-03-01; https://old.gov.it/g/1" in t
    assert "80007120399" in t and "Z2" not in t


def test_identifiers_in_english():
    for k in [*lg.LINK_DEFECTS, *lg.STATUSES, lg.DEFECT_IPA, *tool.IPA_COLUMNS, *tool.DEFECT_COLUMNS]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k
