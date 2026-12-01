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
    # redazione, CMS e intranet (1/12): sotto il dominio registrato
    for h in ("editingei.difesa.it", "editingmm.difesa.it", "cms-prod.difesa.it", "portei-cms-prod.difesa.it",
              "intranet.esercito.difesa.it"):
        assert lg.internal_host(h), h
    for h in ("www.difesa.it", "editing.it", "www.editingsrl.it", "intranet.it", "www.cmsprodotti.it"):
        assert not lg.internal_host(h), h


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


def test_targets_and_drafts_disabled(capsys):
    ipa = {"80234710582": {"ipa_code": "m_d", "name": "Ministero della Difesa", "category": "C1", "site": "", "pec": ""}}
    links = {"80007120399": ipa_offices.OfficeLink("80007120399", "15 Stormo", "", "97981460583",
                                                   "Aeronautica Militare", "override", "reparto"),
             "97981460583": ipa_offices.OfficeLink("97981460583", "Aeronautica Militare", "m_d", "80234710582",
                                                   "Ministero della Difesa", "override", "x", "autonomous",
                                                   "Aeronautica Militare", "sito e AT propri")}
    assert tool.target_of("80007120399", ipa, links) == ("97981460583", "parent_of_office")
    assert tool.target_of("97981460583", ipa, links) == ("97981460583", "autonomous")
    assert tool.head_of("80007120399", links) == "97981460583" and tool.head_of("97981460583", links) == "97981460583"
    # comunicazioni sospese (Fabio, 1/12 sera): il comando non genera nulla
    assert tool.main(["drafts"]) == 2
    assert "comunicazioni sospese" in capsys.readouterr().err


def test_classify_link_host_types():
    alive = {"www.guardiacostiera.gov.it": True, "guardiacostiera.gov.it": False, "trasparenza.mit.gov.it": True,
             "www.inps.gov.it": False, "inps.gov.it": True, "www.icfoo.gov.it": False, "icfoo.gov.it": False}
    typos = {"traparenza.mit.gov.it": "trasparenza.mit.gov.it"}
    fam = {"www.guardiacostiera.gov.it"}
    assert lg.classify_link_host("redazione-sito.int.guardiacostiera.gov.it", alive, fam, typos) == \
        (lg.LINK_INTERNAL, "")
    assert lg.classify_link_host("guardiacostiera.gov.it", alive, fam, typos) == \
        (lg.LINK_TYPO, "www.guardiacostiera.gov.it")                     # solo www di differenza, host dell'ente
    assert lg.classify_link_host("traparenza.mit.gov.it", alive, set(), typos) == \
        (lg.LINK_TYPO, "trasparenza.mit.gov.it")                         # elenco esplicito
    assert lg.classify_link_host("www.inps.gov.it", alive, set(), typos) == ("", "")   # variante viva ma non dell'ente
    assert lg.classify_link_host("www.icfoo.gov.it", alive, set(), typos) == (lg.LINK_LEGACY, "")
    assert lg.classify_link_host("www.guardiacostiera.gov.it", alive, fam, typos) == ("", "")


def test_shipped_typo_list():
    typos = lg.read_typos()
    assert len(typos) >= 20 and all(v and v != k for k, v in typos.items())


def test_identifiers_in_english():
    for k in [*lg.LINK_DEFECTS, *lg.STATUSES, lg.DEFECT_IPA, *tool.IPA_COLUMNS, *tool.DEFECT_COLUMNS]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k
