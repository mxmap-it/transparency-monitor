"""T-002, ingressi alternativi (products/at/entry_points.py, METODO at-entry-0.1): casi del pilota T-001."""
from collections import Counter

from visibilita_pa.products.at import entry_points as ep


def test_ipa_stem_wrong_suffix_and_platform():
    assert ep.ipa_stem_candidates("https://www.pignataropatrimonio.srl") == ["pignataropatrimonio.it"]
    assert ep.ipa_stem_candidates("https://unionevalliastigiane.comuninrete.at.it/") == ["unionevalliastigiane.at.it"]
    assert ep.ipa_stem_candidates("https://www.trasparenza-pa.net/?codcli=SG19306") == []
    assert ep.ipa_stem_candidates("https://---") == []


def test_mail_domain_only_if_entity_specific():
    rows = [{"Mail1": f"x{i}@pec.it"} for i in range(10)] + [{"Mail1": "protocollo@pec.comune.esempio.it"}]
    mc = ep.mail_domain_counts(rows)
    assert mc["pec.it"] == 10 and mc["comune.esempio.it"] == 1
    e = {"entity_id": "1", "home_url": "https://---"}
    assert [c["url"] for c in ep.candidates(e, rows[-1], mc, set())] == ["https://comune.esempio.it/"]
    assert ep.candidates(e, rows[0], mc, set()) == []


def test_never_the_ipa_site_and_no_shared_platforms():
    e = {"entity_id": "1", "home_url": "https://www.comune.x.it", "known_at": ["https://comune.x.it/at",
         "https://trasparenza.plat.it/?e=1", "https://www.altro.it/trasparenza"], "l190_url": ""}
    got = ep.candidates(e, {}, Counter(), {"trasparenza.plat.it"})
    assert [c["url"] for c in got] == ["https://altro.it/"] and got[0]["source"] == "known_at_host"


def test_site_key_italian_geographic_domains():
    assert ep.site_key("www.comune.x.tn.it") == "x.tn.it" and ep.site_key("scuola.edu.it") == "scuola.edu.it"
    assert ep.site_key("a.b.example.it") == "example.it"
