"""Instradamento delle richieste di accesso civico (visibilita_pa/products/foia/routing.py): test a tabella."""
import re

import pytest

from visibilita_pa.products.foia import routing as RT

IPA = RT.ipa_context("c_x", "Comune.X@PEC.it", ["comune.x@pec.it", "protocollo@pec.comune.x.it"],
                     [{"code": "UF1", "name": "Ufficio Relazioni con il Pubblico", "pecs": ["urp@pec.comune.x.it"]},
                      {"code": "UF2", "name": "Ufficio tecnico", "pecs": ["tecnico@pec.comune.x.it"]}])
IPA_NO_URP = {**IPA, "units": [u for u in IPA["units"] if u["code"] != "UF1"]}
AUTONOMOUS = RT.ipa_context()


@pytest.mark.parametrize("name,expected", [
    ("Ufficio Accesso civico", "dedicated"), ("Ufficio per l'accesso generalizzato (FOIA)", "dedicated"),
    ("Ufficio Relazioni con il Pubblico", "urp"), ("U.R.P.", "urp"), ("URP", "urp"),
    ("Ufficio Protocollo generale", "protocol"),
    ("Responsabile della prevenzione della corruzione e della trasparenza", "rpct"), ("RPCT", "rpct"),
    ("Settore Affari Generali", "other"), ("", "not_indicated")])
def test_office_type(name, expected):
    assert RT.office_type(name) == expected


# (fatti della pagina, contesto IPA, calibrazione) → (regola, recapito, fonte, corrispondenza IPA, da rivedere)
CASES = [
    # G2: ufficio dedicato con PEC indicata in AT e presente in IPA (ente)
    ({"office_name": "Ufficio Accesso civico", "pec": ["comune.x@pec.it"]}, IPA, None,
     ("dedicated_office", "comune.x@pec.it", "at_access_page", "entity", False)),
    # G2 con la PEC di un'unità organizzativa SFE (ENT-R34)
    ({"office_name": "Ufficio Accesso civico", "pec": ["URP@pec.comune.x.it"]}, IPA, None,
     ("dedicated_office", "urp@pec.comune.x.it", "at_access_page", "unit", False)),
    # G3: altro ufficio indicato
    ({"office_name": "Settore Affari Generali", "pec": ["protocollo@pec.comune.x.it"]}, IPA, None,
     ("indicated_office", "protocollo@pec.comune.x.it", "at_access_page", "entity", False)),
    # PEC dell'ufficio non in IPA e senza taratura: alternativa da rivedere, si scende all'URP dell'IPA (G4)
    ({"office_name": "Ufficio Accesso civico", "pec": ["foia@pec.altro.it"]}, IPA, None,
     ("urp", "urp@pec.comune.x.it", "ipa_unit", "unit", True)),
    # ... e, senza URP in IPA, alla PEC IPA (G5)
    ({"office_name": "Ufficio Accesso civico", "pec": ["foia@pec.altro.it"]}, IPA_NO_URP, None,
     ("ipa_pec", "comune.x@pec.it", "ipa_pec", "entity", True)),
    # con una taratura ≥ 0,7 per la regola la PEC non in IPA si accetta (confidenza alta più prova)
    ({"office_name": "Ufficio Accesso civico", "pec": ["foia@pec.altro.it"]}, IPA, {"dedicated_office": 0.93},
     ("dedicated_office", "foia@pec.altro.it", "at_access_page", "", False)),
    # taratura sotto soglia: non basta
    ({"office_name": "Ufficio Accesso civico", "pec": ["foia@pec.altro.it"]}, IPA_NO_URP, {"dedicated_office": 0.6},
     ("ipa_pec", "comune.x@pec.it", "ipa_pec", "entity", True)),
    # URP indicato in AT con PEC IPA
    ({"office_name": "URP", "pec": ["urp@pec.comune.x.it"]}, IPA, None,
     ("urp", "urp@pec.comune.x.it", "at_access_page", "unit", False)),
    # nessun ufficio: URP dell'IPA, poi PEC IPA
    ({"office_name": "", "pec": ["comune.x@pec.it"]}, IPA, None, ("urp", "urp@pec.comune.x.it", "ipa_unit", "unit", False)),
    ({}, IPA_NO_URP, None, ("ipa_pec", "comune.x@pec.it", "ipa_pec", "entity", False)),
    # solo email (non PEC): non instrada da sola
    ({"office_name": "Ufficio Accesso civico", "pec": [], "email": ["accesso@comune.x.it"]}, IPA_NO_URP, None,
     ("ipa_pec", "comune.x@pec.it", "ipa_pec", "entity", False)),
    # ente autonomo fuori IPA senza fonte accettabile: non instradabile
    ({"office_name": "Ufficio Accesso civico", "pec": ["foia@pec.ente.it"]}, AUTONOMOUS, None,
     ("not_routable", "", "", "", True)),
    ({}, AUTONOMOUS, None, ("not_routable", "", "", "", False)),
    # tipo d'ufficio dato dalle regole (rules.py) prevale sul nome
    ({"office_name": "Sportello", "office_type": "dedicated", "pec": ["comune.x@pec.it"]}, IPA, None,
     ("dedicated_office", "comune.x@pec.it", "at_access_page", "entity", False)),
]


@pytest.mark.parametrize("facts,ipa,cal,expected", CASES)
def test_routing_table(facts, ipa, cal, expected):
    r = RT.route(facts, ipa, cal)
    assert (r["rule"], r["contact"], r["contact_source"], r["ipa_match"], r["needs_review"]) == expected
    assert r["rule"] in RT.RULES and r["office_type"] in RT.OFFICE_TYPES


def test_simple_access_goes_to_rpct():
    r = RT.route({"rpct": {"role": "Segretario generale", "contact": "rpct@pec.comune.x.it"}}, IPA)
    assert r["simple_access"] == {"rule": "rpct_contact", "contact": "rpct@pec.comune.x.it"}
    assert RT.route({}, IPA)["simple_access"] == {"rule": "ipa_pec_rpct", "contact": "comune.x@pec.it"}
    assert RT.route({}, AUTONOMOUS)["simple_access"]["rule"] == "not_routable"


def test_no_person_names_and_english_identifiers():
    src = open(RT.__file__, encoding="utf-8").read()
    assert not re.search(r"\b_nome\b|nome_", src)
    for k in (*RT.RULES, *RT.OFFICE_TYPES):
        assert re.fullmatch(r"[a-z_]+", k)
