"""Dati personali nelle pagine pubbliche (core/privacy.py; decisione di Fabio del 1/12/2026 sera di togliere la
password a tutto il cruscotto, decisions/publication-2026-12-01.md)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from visibilita_pa.core import privacy  # noqa: E402
from visibilita_pa.dashboards import build, foia  # noqa: E402

# ragioni sociali inventate con la stessa forma di quelle trovate dalla scansione del 1/12
PRIVATE = [
    ("Centro Analisi di Mario Bianchi e C. S.N.C.", "partnership"),
    ("TERMOIDRAULICA VERDI SAS", "partnership"),
    ("casa di cura Villa X di a.rossi & C. s.a.s.", "partnership"),
    ("SCUOLA PRIVATA DI ANNA E LUCIA NERI & C SNC", "partnership"),
    ("M/BP NAVE DI GIANNI &AMP; PINO SDF", "partnership"),
    ("PROBA SOCIETA' IN ACCOMANDITA SEMPLICE DI LUCA BRUNI", "partnership"),
    ("BRUNO GIALLI E FIGLI", "family_firm"),
    ("PAOLO AZZURRI E FIGLIO AUTOLINEE S.R.L.", "family_firm"),
    ("Rossi Fratelli S.r.l.", "family_firm"),
    ('CONDOMINIO "PDL MARIO ROSSI ED ALTRI"', "condominium"),
]
KEEP = ["ACQUE SPA", "SOCIETA' PULA SERVIZI E AMBIENTE S.R.L. CON DENOMINAZIONE ABBREVIATA S.PULA S.A. S.R.L.",
        "Comune di Prova", "Ordine Degli Architetti P.P. e C. della Provincia di Avellino", ""]


def test_withheld_name_reason():
    for name, reason in PRIVATE:
        assert privacy.withheld_name_reason(name) == reason, name
        assert privacy.public_name(name) == privacy.WITHHELD_LABEL
    for name in KEEP:
        assert privacy.withheld_name_reason(name) == "", name
    # enti pubblici intitolati a persone, e «SNC» = senza numero civico: restano
    for name in ("ISTITUTO COMPRENSIVO - FRATELLI CERVI", "DIREZIONE DIDATTICA V.ORCHIDEE SNC 20089 ROZZANO"):
        assert privacy.withheld_name_reason(name, public_body=True) == ""
        assert privacy.public_name(name, public_body=True) == name


def test_private_ipa_categories():
    assert privacy.is_private_ipa_category("Gestori di Pubblici Servizi")
    assert privacy.is_private_ipa_category("Stazioni Appaltanti Gestori di Pubblici Servizi")
    assert not privacy.is_private_ipa_category("Istituti di Istruzione Statale di Ogni Ordine e Grado")
    assert not privacy.is_private_ipa_category(None)


def test_mask_ipv4():
    s = "uscita 203.0.113.9 (casa), server 51.158.36.151, SOCKS 127.0.0.1:1080, LAN 192.168.1.4, ip 8.8.8.8."
    out = privacy.mask_ipv4(s)
    assert "8.8.8.8" not in out and out.count(privacy.IP_MASK) == 1  # 203.0.113.0/24 è documentazione
    assert "51.158.36.151" in out and "127.0.0.1:1080" in out and "192.168.1.4" in out
    assert privacy.mask_ipv4("exit ip 212.0.0.1 ok") == f"exit ip {privacy.IP_MASK} ok"
    assert privacy.mask_ipv4("versione 1.2.3.4.5") == "versione 1.2.3.4.5"  # non è un IPv4


def test_build_withholds_names_from_old_runs():
    run = {"entities": [
        {"entity_id": "00000000001", "name": "TERMOIDRAULICA VERDI SAS", "category": "Gestori di Pubblici Servizi",
         "at": {"changes": [{"entity_id": "00000000001", "name": "TERMOIDRAULICA VERDI SAS"}]}},
        {"entity_id": "00000000002", "name": "ISTITUTO COMPRENSIVO F.LLI CERVI",
         "category": "Istituti di Istruzione Statale di Ogni Ordine e Grado", "at": {}}],
        "changes": [{"entity_id": "00000000001", "name": "TERMOIDRAULICA VERDI SAS"}],
        "violations": {"x": {"top": [{"entity_id": "00000000001", "name": "TERMOIDRAULICA VERDI SAS", "n": 1}]}}}
    assert build.withhold_private_names(run) == 1
    assert "VERDI" not in json.dumps(run)
    assert run["entities"][1]["name"] == "ISTITUTO COMPRENSIVO F.LLI CERVI"


def test_foia_challenge_evidence_is_not_a_proof():
    url = "https://validate.perfdrive.com/?ssa=abc&ssc=https%3A%2F%2Fwww.example.it%2F&ssx=eyJ1"
    row = {"entity_id": "80000000000", "name": "Regione X", "outcome": "foia_not_found", "evidence_url": url,
           "evidence_sha256": "ab" * 32, "evidence_date": "2026-12-01", "method_version": "foia-pilot-0.1"}
    assert foia.challenge_evidence(url) and not foia.challenge_evidence("https://www.example.it/at")
    fixed = foia.drop_challenge_evidence(row)
    assert fixed["outcome"] == "foia_not_decidable" and fixed["evidence_url"] == ""
    page = foia.render([row])
    assert "perfdrive" not in page and "ssx=" not in page
    assert "uso interno" not in page and "non è\npubblicata" not in page


def test_hub_texts_and_public_index():
    import build_hub as hub
    for _, title, desc in hub.DASHBOARDS:
        for word in ("interna", "uso interno", "solo interna", "con password"):
            assert word not in title + desc, (title, word)
    idx = hub.PUBLIC_INDEX
    assert idx.index("site-real/index.html") < idx.index("site/index.html")
    for href in ("site-real/index.html", "pvl-level1/index.html", "residential/index.html", "foia/index.html",
                 "indicepa-expand/index.html", "exemptions.html", "../index.html", "../state.html"):
        assert f'href="{href}"' in idx, href
    assert "dati finti" in idx and {"site", "site-real", "pvl-level1", "residential", "foia"} <= set(hub.PUBLIC_LINKS)


def test_mentions_name():
    name = "AUTOSERVIZI F.LLI VERDINI S.N.C. DI VERDINI MARCO E VERDINI ANNA"
    assert privacy.mentions_name("http://fratelliverdini.com", name)
    assert not privacy.mentions_name("https://www.comune.belvi.nu.it", name)
    assert not privacy.mentions_name("", name)
    assert not privacy.mentions_name("http://fratelli.example", "BIANCHI FRATELLI SNC")  # «fratelli» non basta
