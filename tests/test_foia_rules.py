"""Regole di estrazione dell'accesso civico (visibilita_pa/products/foia/rules.py, foia-0.2).

Fixture reali in tests/fixture/foia/real/: pagine del pilota del 1/12/2026 riprese dai corpi archiviati (fonte e sha256
in SOURCES.json), ridotte (senza script, stili e attributi non strutturali) e con caselle nominative e nomi di
persona sostituiti. Si leggono come le legge il crawler: byte decodificati in UTF-8 con sostituzione.
Il flusso del crawler (navigazione, sotto-pagine, registro) è coperto da tests/test_foia_crawl.py (W1-9).
"""
import json
import re
from datetime import date
from pathlib import Path

import pytest

from visibilita_pa.products.foia import rules as R

FIX = Path(__file__).parent / "fixture" / "foia"
REAL = FIX / "real"
SOURCES = json.loads((REAL / "SOURCES.json").read_text(encoding="utf-8"))
BASE = "https://www.comune.esempio.it/trasparenza/"
TODAY = date(2026, 12, 1)


def page(name):
    return (FIX / name).read_bytes().decode("utf-8", "replace")


def real(name):
    return page(f"real/{name}"), SOURCES[name]["url"]


def facts(name):
    html, url = real(name)
    return R.page_facts(html, url)


def detail(name):
    return R.outcome_detail(True, True, facts(name))


# --- fixture reali: provenienza e dati personali --------------------------------------------------------------

def test_real_fixtures_are_declared_and_without_personal_mailboxes():
    files = {p.name for p in REAL.glob("*.html")}
    assert files == set(SOURCES) and len(files) >= 20
    for name, src in SOURCES.items():
        assert re.fullmatch(r"[0-9a-f]{64}", src["body_sha256"]) and src["url"].startswith("http"), name
        html = page(f"real/{name}")
        assert "<script" not in html.lower(), name
        for a in R.EMAIL.findall(html):
            local = a.split("@")[0].lower()
            # le caselle nominative rimaste sono quelle sostituite (nome.cognome@, ncognome@)
            if R.PERSONAL_LOCAL.fullmatch(local) and not R.FUNCTIONAL_HINT.search(local) and not R.is_pec(a):
                assert local == "nome.cognome", (name, a)


# --- FOIA-03: trasparenza-pa.net ------------------------------------------------------------------------------

def test_tpn_root_with_query_is_not_the_home():
    html, url = real("tpn_start.html")
    assert R.find_other_contents_link(html, url) == "https://trasparenza-pa.net/?codcli=SS16447&node=68"
    assert not R._is_home("https://trasparenza-pa.net/?codcli=SS16447&node=26178")
    assert R._is_home("https://trasparenza-pa.net/") and R._is_home("https://www.comune.x.it")


def test_tpn_access_link_found_by_text_on_other_contents():
    html, url = real("tpn_other_contents.html")
    assert R.find_access_link(html, url) == ("https://trasparenza-pa.net/?codcli=SS16447&node=26178", "link_text")


def test_tpn_knowledge_rule_when_the_page_has_no_link():
    html, url = real("tpn_start.html")
    assert R.find_access_link(html, url) == ("https://trasparenza-pa.net/?codcli=SS16447&node=26178",
                                             "knowledge_rule")
    assert R.knowledge_url("https://www.trasparenza-pa.net/?codcli=SC1&node=44", "other_contents") == \
        "https://www.trasparenza-pa.net/?codcli=SC1&node=68"
    assert R.knowledge_url("https://www.comune.x.it/?codcli=SC1", "access") == ""
    assert R.knowledge_url("https://trasparenza-pa.net/", "access") == ""


def test_tpn_platform_error_page():
    html, url = real("tpn_error_argo.html")
    assert R.page_error(html) == "error"
    d = R.outcome_detail(True, True, R.page_facts(html, url))
    assert (d["outcome"], d["reason"]) == (R.NOT_DECIDABLE, "access_page_error")


# --- FOIA-07 / FOIA-M2: contenuto principale, ufficio e recapiti nello stesso blocco -----------------------------

@pytest.mark.parametrize("name, footer_pec", [
    ("sondrio_footer_pec.html", "protocollo@cert.comune.sondrio.it"),
    ("castorano_halley_footer.html", "protocollo@pec.comune.castorano.ap.it"),
    ("galilei_school_protocol_number.html", "alic82500v@pec.istruzione.it"),
    ("esteri_footer_widgets.html", "ministero.affariesteri@cert.esteri.it"),
    ("gssi_law_quote.html", "protocollo@pec.gssi.it"),
    ("gargallo_school_menu_office.html", "srpc08000r@pec.istruzione.it"),
])
def test_footer_contacts_never_make_a_page_compliant(name, footer_pec):
    # conformi «da piè di pagina» del pilota 0.1 (FOIA-M2): la PEC sta solo in header o footer
    f = facts(name)
    assert R.outcome_detail(True, True, f)["outcome"] == R.OFFICE_MISSING_CANDIDATE
    assert footer_pec not in f["pec"] and footer_pec in f["site_pec"]
    assert f["fields"].get("office_pec", {}).get("level") in (None, "low")


def test_menu_labels_are_not_offices():
    assert facts("sondrio_footer_pec.html")["office_name"] != "Area Privata Credits"
    assert "Scolastico Regionale" not in facts("gargallo_school_menu_office.html")["office_name"]
    assert R.office_name("Area Privata Credits. Per presentare l'istanza…") == ""
    assert R._clean_office("Ufficio Relazioni con il Pubblico Domande frequenti") == "Ufficio Relazioni con il Pubblico"


def test_protocol_number_is_not_the_protocol_office():
    f = facts("galilei_school_protocol_number.html")
    assert not f["office_name"].startswith("Protocollo") and f["office_type"] != "protocol"
    assert R.office_name("Richiesta di accesso civico: Protocollo 12238/2022 del 18/10/2022") == ""
    assert R.office_name("L'istanza va presentata all'Ufficio Protocollo del Comune") == "Ufficio Protocollo del Comune"


def test_law_text_only_page_is_a_candidate():
    # pagina che copia l'art. 5 (URP citato dalla legge) con la PEC solo nel piè di pagina
    d = detail("monti_law_text_only.html")
    assert (d["outcome"], d["reason"]) == (R.OFFICE_MISSING_CANDIDATE, "contacts_not_in_content")
    assert not facts("monti_law_text_only.html")["contact_block"]


def test_rpct_with_pec_in_the_same_block_capitalised():
    f = facts("mase_rpct_block.html")
    assert R.outcome_detail(True, True, f)["outcome"] == R.COMPLIANT
    assert f["office_type"] == "rpct" and f["contact_block"]["via"] == "block"
    assert f["contact_block"]["pec"] == ["trasparenza@pec.minambiente.it"] and f["pec"][0] == "trasparenza@pec.minambiente.it"
    assert f["fields"]["office_pec"]["level"] == "high" and f["fields"]["office_pec"]["confidence"] >= 0.7
    assert "mase@pec.mase.gov.it" in f["site_pec"]  # PEC istituzionale del piè di pagina, tenuta a parte


def test_rpct_legalmail_block():
    f = facts("lazio_rpct_legalmail.html")
    assert R.outcome_detail(True, True, f)["outcome"] == R.COMPLIANT and f["office_type"] == "rpct"
    assert f["contact_block"]["pec"] == ["anticorruzione@regione.lazio.legalmail.it"]
    assert f["rpct"]["contact"] == "anticorruzione@regione.lazio.legalmail.it"


def test_personal_institutional_mailbox_counts_but_is_not_kept():
    f = facts("unipg_personal_mailbox.html")
    d = R.outcome_detail(True, True, f)
    assert d["outcome"] == R.COMPLIANT and f["contact_block"]["personal"] >= 1
    assert not any(a.startswith("nome.cognome@") for a in f["pec"] + f["email"] + f["site_email"])


def test_page_level_contact_when_the_block_says_where_to_send():
    # «La richiesta… va presentata al Responsabile della trasparenza» + PEC della scuola altrove nel contenuto
    f = facts("sfera_school_page_contacts.html")
    assert R.outcome_detail(True, True, f)["outcome"] == R.COMPLIANT
    assert f["contact_block"]["via"] == "page" and f["office_type"] == "dedicated"
    assert f["fields"]["office_name"]["level"] == "low"


def test_block_with_office_and_contacts_and_typed_forms():
    f = facts("piemonte_block_forms.html")
    assert R.outcome_detail(True, True, f)["outcome"] == R.COMPLIANT and f["contact_block"]["via"] == "block"
    assert {x["kind"] for x in f["forms"]} >= {"simple", "generalized", "review"}
    assert f["has_form"] and f["form_url"] == f["forms"][0]["url"]


def test_forms_typed_with_file_format():
    f = facts("protezionecivile_forms.html")
    kinds = {(x["kind"], x["format"]) for x in f["forms"]}
    assert ("generalized", "docx") in kinds and ("review", "pdf") in kinds
    assert R.outcome_detail(True, True, f)["outcome"] == R.COMPLIANT


def test_halley_main_sidebar_is_content_not_chrome():
    f = facts("valbrona_halley_main_sidebar.html")
    assert R.outcome_detail(True, True, f)["outcome"] == R.COMPLIANT
    assert f["contact_block"]["email"] == ["segretario@comune.valbrona.co.it"]
    assert {x["kind"] for x in f["subpage_links"]} >= {"simple", "generalized"}


def test_feedback_widget_is_not_an_error_page():
    # «Si è verificato un problema nella votazione, riprovare più tardi» in un h2 del widget di gradimento
    html, url = real("aulss1_feedback_widget.html")
    assert R.page_error(html) == ""
    assert R.outcome_detail(True, True, R.page_facts(html, url))["outcome"] == R.COMPLIANT


# --- FOIA-01: esiti candidati, pagine sbagliate o vuote -------------------------------------------------------

def test_wrong_page_is_not_found_not_a_violation():
    d = detail("dag_mef_home_off_topic.html")
    assert (d["outcome"], d["reason"]) == (R.NOT_FOUND, "access_page_off_topic")


def test_portlet_page_without_static_content_is_not_decidable():
    f = facts("tvm_portlet_empty.html")
    assert f["content_scope"] == "empty"
    assert R.outcome_detail(True, True, f) == {"outcome": R.NOT_DECIDABLE, "missing": [], "reason": "content_empty"}


def test_candidate_is_never_the_legacy_violation_label():
    for name in SOURCES:
        if name.startswith(("tpn_", "gvcc_")):
            continue
        assert R.outcome_detail(True, True, facts(name))["outcome"] in R.OUTCOME_CODES
    assert all("omessa pubblicazione" not in v for v in R.LABELS.values())
    assert R.LEGACY_OUTCOMES[R.OFFICE_MISSING] == R.OFFICE_MISSING_CANDIDATE


# --- FOIA-M1 (contratto con W1-9): sotto-pagine -----------------------------------------------------------------

def test_subpages_simple_and_generalized():
    f = facts("moena_subpages.html")
    kinds = [x["kind"] for x in f["subpage_links"]]
    assert "simple" in kinds and "generalized" in kinds
    assert all(set(x) == {"kind", "url", "text"} for x in f["subpage_links"])
    assert {k for k, _ in R.KIND_RX} == {"review", "documentary", "simple", "generalized"}


def test_register_links_are_not_subpages():
    html, url = real("penna_register_links.html")
    f = R.page_facts(html, url)
    assert not any("registro" in x["text"].lower() for x in f["subpage_links"])
    assert R.find_register_link(html, url)[0] and len(R.register_candidates(html, url)) >= 2


# --- ruoli senza nomi (ENT-R41) ---------------------------------------------------------------------------------

def test_substitute_role_without_person_name():
    f = facts("aslbi_substitute_role.html")
    assert f["has_substitute"] and f["substitute"]["role"] == "Direttore Amministrativo"
    assert "Cognome" not in json.dumps(f, ensure_ascii=False)


def test_segretario_as_office_and_substitute():
    f = facts("moena_subpages.html")
    assert f["office_name"] == "Segretario comunale" and f["office_type"] == "other"
    assert f["substitute"]["role"] == "Segretario comunale"


# --- FOIA-M4: tedesco (GVCC, Alto Adige) ------------------------------------------------------------------------

def test_gvcc_german_navigation_with_lost_umlauts():
    html, url = real("gvcc_index_de.html")
    assert "�" in html  # latin-1 letto come UTF-8, come fa curl
    assert R.find_other_contents_link(html, url).endswith("id=F7153AFB-E2A2-42F3-E040-1BACC3225CF7&level=2")
    base = "https://transparenz.gvcc.net/Transparenz/TDetails?gemeinde=99999&id=AAAA-0000&level=2"
    other = page("gvcc_other_contents_de.html")
    assert R.find_access_link(other, base) == (
        "https://transparenz.gvcc.net/Transparenz/TDetails?gemeinde=99999&id=AAAA-0002&level=3", "link_text")
    assert R.find_register_link(other, base)[0].endswith("id=AAAA-0003&level=3")


def test_gvcc_german_access_page():
    base = "https://transparenz.gvcc.net/Transparenz/TDetails?gemeinde=99999&id=AAAA-0002&level=3"
    html = page("gvcc_access_de.html")
    f = R.page_facts(html, base)
    assert R.outcome_detail(True, True, f)["outcome"] == R.COMPLIANT
    assert f["office_name"] == "Sekretariat" and f["contact_block"]["pec"] == ["sekretariat.beispiel@legalmail.example"]
    assert "gemeinde.beispiel@legalmail.example" in f["site_pec"]
    assert f["has_substitute"] and f["substitute"]["role"].startswith("Gemeindesekret")
    assert {(x["kind"], x["format"]) for x in f["forms"]} == {("generalized", "pdf"), ("simple", "pdf")}
    assert R.latest_date(R.text_of(html), TODAY) == "2026-10-15"
    assert R.office_type("Bürgerschalter") == "urp" and R.office_type("Protokollamt") == "protocol"


# --- confidenza, modello linguistico, compatibilità ---------------------------------------------------------------

def test_field_confidence_and_ipa_match():
    f = facts("sondrio_footer_pec.html")
    plain = R.field_confidence(f)
    assert plain["office_pec"] == {"value": "protocollo@cert.comune.sondrio.it", "via": "site_chrome", "level": "low",
                                   "confidence": R.PRIOR_CONFIDENCE["low"]}
    assert plain["office_pec"]["confidence"] < R.ROUTING_MIN_CONFIDENCE
    ipa = R.field_confidence(f, {"protocollo@cert.comune.sondrio.it"})
    assert ipa["office_pec"]["via"] == "ipa_match" and ipa["office_pec"]["confidence"] >= R.ROUTING_MIN_CONFIDENCE
    assert set(R.PRIOR_CONFIDENCE) == {"high", "medium", "low"}
    assert all(0 <= v <= 1 for v in R.PRIOR_CONFIDENCE.values())


def test_llm_hook_only_on_residual_and_never_changes_outcome():
    f = facts("gssi_law_quote.html")
    res = R.llm_residual(f)
    assert "office_pec" in res and "office_name" not in res
    m = R.merge_llm(f, {"office_pec": "Scrivere a protocollo@pec.gssi.it", "office_name": "altro"}, "model-x",
                    "a" * 64, "b" * 64)
    assert m["fields"]["office_pec"] == {"value": "protocollo@pec.gssi.it", "via": "llm", "level": "low",
                                         "confidence": R.PRIOR_CONFIDENCE["low"]}
    assert m["fields"]["office_name"] == f["fields"]["office_name"]  # non residuo: non si tocca
    assert R.outcome_detail(True, True, m) == R.outcome_detail(True, True, f)
    assert R.llm_residual(facts("tvm_portlet_empty.html")) == []


def test_dashboard_still_renders_pilot_rows():
    # dashboards/foia.py (W1-10) legge OUTCOMES, LABELS, METHOD e le etichette brevi del pilota ogni ora
    from visibilita_pa.dashboards import foia as D
    assert R.OUTCOMES == (R.COMPLIANT, R.OFFICE_MISSING, R.NOT_FOUND, R.NOT_DECIDABLE)
    rows = [{"entity_id": "1", "outcome": R.OFFICE_MISSING, "register_state": R.REGISTER_MISSING, "facts": {}},
            {"entity_id": "2", "outcome": R.OFFICE_MISSING_CANDIDATE, "facts": facts("mase_rpct_block.html")}]
    html = D.render(rows)
    assert "omessa pubblicazione" not in html and "candidato" in html


# --- regole del pilota rimaste (HTML sintetico) ---------------------------------------------------------------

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
    assert f["office_type"] == "urp" and f["contact_block"]["via"] == "block"


def test_outcomes():
    full = R.page_facts(page("accesso_civico.html"), BASE)
    assert R.outcome(True, True, full) == (R.COMPLIANT, [])
    empty = R.page_facts(page("accesso_vuoto.html"), BASE)
    res, missing = R.outcome(True, True, empty)
    # «Pagina in aggiornamento.» è una frase: la pagina si legge e l'ufficio manca (candidato, non violazione)
    assert res == R.OFFICE_MISSING_CANDIDATE
    assert set(missing) == {"office", "contacts", "form_or_modalities", "substitute_power"}
    assert R.outcome(True, False, None) == (R.NOT_FOUND, [])
    assert R.outcome(False, False, None) == (R.NOT_DECIDABLE, [])
    # fatti del pilota 0.1, senza le chiavi nuove: recapiti della pagina intera come allora
    legacy = {"office_name": "URP", "pec": ["a@pec.x.it"], "email": [], "has_form": False, "has_substitute": False,
              "mentions_access": True}
    assert R.outcome(True, True, legacy) == (R.COMPLIANT, ["form_or_modalities", "substitute_power"])
    assert R.outcome(True, True, {**legacy, "mentions_access": False})[0] == R.NOT_FOUND


def test_has_form_only_with_a_link():
    html = "<main><h1>Accesso civico</h1><p>Per la richiesta si può usare il modulo disponibile in ufficio.</p></main>"
    f = R.page_facts(html, BASE)
    assert not f["has_form"] and f["forms"] == [] and "form_or_modalities" in R.outcome(True, True, f)[1]
    html2 = ('<main><h1>Accesso civico</h1><p><a href="https://servizi.x.it/istanze-online/accesso">Presenta la '
             'richiesta online</a></p></main>')
    f2 = R.page_facts(html2, BASE)
    assert f2["online_channel_url"].endswith("/istanze-online/accesso") and f2["has_form"] and not f2["forms"]


def test_register_dates_and_state():
    last = R.latest_date(R.text_of(page("registro.html")), TODAY)
    assert last == "2026-10-01"                                              # la data futura è scartata
    assert R.register_state(True, last, TODAY) == R.REGISTER_PRESENT
    assert R.register_state(True, "2026-04-30", TODAY) == R.REGISTER_STALE  # oltre sei mesi
    assert R.register_state(True, "", TODAY) == R.REGISTER_UNDATED
    assert R.register_state(False, "", TODAY) == R.REGISTER_MISSING


def test_register_entry_date_ignores_page_dates():
    text = "Registro degli accessi. Richiesta 12/03/2026, decisione 30/03/2026. Ultimo aggiornamento: 28/11/2026"
    assert R.latest_date(text, TODAY) == "2026-11-28"
    assert R.latest_entry_date(text, TODAY) == "2026-03-30"
    assert R.latest_entry_date("Pubblicato il 01/10/2026", TODAY) == ""


def test_pick_register_file_most_recent():
    files = [("Registro accessi 2024", "https://x.it/f/registro_2024.pdf"),
             ("Registro accessi 2025 I semestre", "https://x.it/f/registro_2025_1sem.xlsx"),
             ("Registro accessi 2025 II semestre", "https://x.it/f/registro_2025_2sem.xlsx"),
             ("Registro accessi 2023", "https://x.it/f/registro_2023.pdf")]
    assert R.pick_register_file(files) == "https://x.it/f/registro_2025_2sem.xlsx"
    assert R.pick_register_file([("a", "https://x.it/r.pdf"), ("b", "https://x.it/s.pdf")]) == "https://x.it/r.pdf"
    assert R.pick_register_file([]) == ""


def test_file_format_and_pec():
    assert R.file_format("https://x.it/a/registro.XLSX?v=2") == "xlsx"
    assert R.file_format("https://x.it/registro", "application/pdf") == "pdf"
    assert R.file_format("https://x.it/registro", "text/html; charset=utf-8") == "html"
    assert R.file_format("https://x.it/modulo", "application/vnd.openxmlformats-officedocument.wordprocessingml.document") \
        == "docx"
    assert R.is_pec("comune.x@legalmail.it") and R.is_pec("protocollo@pec.comune.x.it")
    assert not R.is_pec("urp@comune.x.it")
    assert R.functional_emails("scrivere a urp[at]comune.x.it")[1] == ["urp@comune.x.it"]


def test_office_type_table():
    for name, mailbox, expected in [
        ("Ufficio Accesso civico", "", "dedicated"), ("Ufficio Trasparenza", "", "dedicated"),
        ("Ufficio Relazioni con il Pubblico", "", "urp"), ("URP", "", "urp"),
        ("Ufficio Protocollo", "", "protocol"), ("Protocollo generale", "", "protocol"),
        ("Responsabile della prevenzione della corruzione e della trasparenza", "", "rpct"), ("RPCT", "", "rpct"),
        ("Settore Affari Generali", "", "other"), ("Settore Affari Generali", "protocollo@pec.x.it", "protocol"),
        ("", "accessocivico@pec.x.it", "dedicated"), ("", "", "not_indicated"), ("", "info@x.it", "not_indicated"),
    ]:
        assert R.office_type(name, mailbox) == expected, (name, mailbox)
    assert set(R.OFFICE_TYPE_EXPORT) == set(R.OFFICE_TYPES)


def test_host_block_signal_and_limits():
    assert R.host_block_signal({"status": 429}) == "rate"
    assert R.host_block_signal({"status": 403, "firme": []}) == "forbidden"
    assert R.host_block_signal({"status": 200, "firme": ["CAPTCHA hCaptcha"]}) == "captcha"
    assert R.host_block_signal({"status": 200}) == ""
    assert (R.MAX_PAGES_PER_ENTITY, R.MAX_DOCS_PER_ENTITY, R.MAX_DOC_BYTES, R.HOST_BLOCK_DAYS) == \
        (30, 10, 20_000_000, 7)


def test_register_is_soft_law_not_an_outcome():
    # il registro non decide mai l'esito legale (normativa/FOIA-ACCESSO-CIVICO.md)
    assert not set(R.REGISTER_STATES) & set(R.OUTCOMES + R.OUTCOME_CODES)
    for k in [*R.OUTCOMES, *R.OUTCOME_CODES, *R.REGISTER_STATES]:
        assert re.fullmatch(r"[a-z_]+", k) and k in R.LABELS


def test_identifiers_in_english():
    # codici e chiavi nuove in inglese (AGENTS.md); i testi italiani stanno solo nelle etichette
    f = R.page_facts(page("accesso_civico.html"), BASE)
    keys = [*f, *f["contact_block"], *R.REASONS, *R.OFFICE_TYPES, *R.VIAS, *R.PRIOR_CONFIDENCE, *R.LLM_FIELDS,
            *(k for k, _ in R.KIND_RX), *f["fields"]]
    for k in keys:
        assert re.fullmatch(r"[a-z][a-z0-9_]*", k), k
    assert R.METHOD == "foia-0.2" and R.PILOT_METHOD == "foia-pilot-0.1"
