"""Regole di estrazione della misura sperimentale dell'accesso civico (visibilita_pa/products/foia/rules.py)."""
import re
from datetime import date
from pathlib import Path

from visibilita_pa.products.foia import rules as R

FIX = Path(__file__).parent / "fixture" / "foia"
BASE = "https://www.comune.esempio.it/trasparenza/"


def page(name):
    return (FIX / name).read_text(encoding="utf-8")


def test_navigation_index_to_access_page():
    assert R.find_access_link(page("at_index.html"), BASE) == ("", "")
    assert R.find_other_contents_link(page("at_index.html"), BASE) == \
        "https://www.comune.esempio.it/trasparenza/altri-contenuti"
    url, how = R.find_access_link(page("altri_contenuti.html"), BASE)
    assert url == "https://www.comune.esempio.it/trasparenza/altri-contenuti/accesso-civico" and how == "link_text"
    reg, _ = R.find_register_link(page("altri_contenuti.html"), BASE)
    assert reg.endswith("/docs/registro_accessi_2026.pdf")  # il registro non è preso per l'accesso civico


def test_access_link_by_url_only():
    html = '<a href="/at/accesso-civico-generalizzato">Clicca qui</a><a href="/at/foia.pdf">FOIA</a>'
    assert R.find_access_link(html, BASE) == ("https://www.comune.esempio.it/at/accesso-civico-generalizzato",
                                             "link_href")


def test_page_facts_and_personal_data():
    f = R.page_facts(page("accesso_civico.html"), BASE)
    assert f["office_name"] == "Ufficio Relazioni con il Pubblico"           # senza «dott. Mario Rossi»
    assert f["pec"] == ["protocollo@pec.comune.esempio.it"]
    assert "urp@comune.esempio.it" in f["email"] and "segreteria@comune.esempio.it" in f["email"]
    assert "mario.rossi@comune.esempio.it" not in f["email"]                 # casella personale scartata
    assert "ufficio@finto.it" not in f["email"]                              # niente testo degli script
    assert f["has_form"] and f["form_url"].endswith("modulo-accesso-civico.pdf")
    assert f["has_substitute"] and f["register_url"].endswith("/trasparenza/registro-degli-accessi")


def test_outcomes():
    full = R.page_facts(page("accesso_civico.html"), BASE)
    assert R.outcome(True, True, full) == (R.COMPLIANT, [])
    empty = R.page_facts(page("accesso_vuoto.html"), BASE)
    res, missing = R.outcome(True, True, empty)
    assert res == R.OFFICE_MISSING and set(missing) == {"office", "contacts", "form_or_modalities", "substitute_power"}
    assert R.outcome(True, False, None) == (R.NOT_FOUND, [])
    assert R.outcome(False, False, None) == (R.NOT_DECIDABLE, [])


def test_register_dates_and_state():
    today = date(2026, 12, 1)
    last = R.latest_date(R.text_of(page("registro.html")), today)
    assert last == "2026-10-01"                                              # la data futura è scartata
    assert R.register_state(True, last, today) == R.REGISTER_PRESENT
    assert R.register_state(True, "2026-04-30", today) == R.REGISTER_STALE  # oltre sei mesi
    assert R.register_state(True, "", today) == R.REGISTER_UNDATED
    assert R.register_state(False, "", today) == R.REGISTER_MISSING


def test_file_format_and_pec():
    assert R.file_format("https://x.it/a/registro.XLSX?v=2") == "xlsx"
    assert R.file_format("https://x.it/registro", "application/pdf") == "pdf"
    assert R.file_format("https://x.it/registro", "text/html; charset=utf-8") == "html"
    assert R.is_pec("comune.x@legalmail.it") and R.is_pec("protocollo@pec.comune.x.it")
    assert not R.is_pec("urp@comune.x.it")


def test_register_is_soft_law_not_an_outcome():
    # il registro non decide mai l'esito legale (normativa/FOIA-ACCESSO-CIVICO.md)
    assert not set(R.REGISTER_STATES) & set(R.OUTCOMES)
    for k in [*R.OUTCOMES, *R.REGISTER_STATES]:
        assert re.fullmatch(r"[a-z_]+", k) and k in R.LABELS


def test_crawl_flow_with_fake_fetch(monkeypatch, tmp_path):
    from visibilita_pa.products.foia import crawl as C
    pages = {"https://www.comune.esempio.it/trasparenza/": page("at_index.html"),
             "https://www.comune.esempio.it/trasparenza/altri-contenuti": page("altri_contenuti.html"),
             "https://www.comune.esempio.it/trasparenza/altri-contenuti/accesso-civico": page("accesso_civico.html"),
             "https://www.comune.esempio.it/trasparenza/registro-degli-accessi": page("registro.html")}

    def fake_get(pacer, url):
        h = pages.get(url)
        return {"status": 200 if h else 404, "_html": h or "", "finale": url,
                "sha256_corpo": "ab" * 32 if h else ""}
    monkeypatch.setattr(C, "get", fake_get)
    e = {"entity_id": "00000000001", "name": "Comune di Esempio", "start_url": "https://www.comune.esempio.it/trasparenza/",
         "ipa_pec": "comune.esempio@pec.it", "platform": "own_site"}
    r = C.measure(e, None)
    assert r["outcome"] == R.COMPLIANT and r["access_how"] == "altri_contenuti/link_text"
    assert r["register_state"] == R.REGISTER_PRESENT and r["register_last"] == "2026-10-01"
    assert r["contact"] == "protocollo@pec.comune.esempio.it" and r["contact_source"] == "at_access_page"
    assert r["evidence_url"].endswith("/accesso-civico") and r["evidence_sha256"] == "ab" * 32
    # pagina vuota: ufficio non indicato, recapito di instradamento dalla PEC IPA
    pages["https://www.comune.esempio.it/trasparenza/altri-contenuti/accesso-civico"] = page("accesso_vuoto.html")
    r = C.measure(e, None)
    assert (r["outcome"], r["contact"], r["contact_source"]) == (R.OFFICE_MISSING, "comune.esempio@pec.it", "ipa_pec")
    # sezione AT non raggiungibile: non decidibile
    r = C.measure({**e, "start_url": "https://down.example/at"}, None)
    assert r["outcome"] == R.NOT_DECIDABLE and r["register_state"] == ""
