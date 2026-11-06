"""Test dell'estrattore del RUP (dati finti, nessuna persona reale)."""
from visibilita_pa.products.pvl.rup import decide, public_name


def test_found_with_title():
    d = decide("Il Responsabile Unico del Progetto è il dott. Mario Rossi, funzionario del Settore.")
    assert d["status"] == "found" and d["name"] == "Mario Rossi" and d["confidence"] == "high"


def test_rup_acronym_uppercase():
    d = decide("R.U.P.: ing. GIANNI BIANCHI\nSettore Lavori")
    assert d["name"] == "Gianni Bianchi"


def test_label_without_name_is_uncertain():
    d = decide("Il Responsabile del procedimento è individuato con successivo atto.")
    assert d["status"] == "uncertain"


def test_no_label():
    assert decide("Determina di affidamento diretto.")["status"] == "no_label"


def test_public_name():
    assert public_name("Mario Rossi") == "Mario R."
