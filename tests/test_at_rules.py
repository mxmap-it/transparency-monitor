from visibilita_pa.products.at.rules import apply_rules, counts_for_verdict, page_titles, resource_rule, rule_of


def test_albo_segments():
    assert resource_rule("https://vertova.trasparenza-valutazione-merito.it/web/trasparenza/albo-pretorio") == "albo_pretorio"
    assert resource_rule("https://samugheo.trasparenza-valutazione-merito.it:443/albo-pretorio") == "albo_pretorio"
    assert resource_rule("https://x.it/albo/") == "albo_pretorio"


def test_albo_word_inside_a_segment():
    # rule albo-1 (1/12/2026 evening): the word «albo» as a token of a longer segment, or a file name
    assert resource_rule("https://acate.trasparenza-valutazione-merito.it/web/trasparenza/dettaglio-albo-pretorio") == "albo_pretorio"
    assert resource_rule("https://alleghe.trasparenza-valutazione-merito.it/web/trasparenza/menu-albo-pretorio") == "albo_pretorio"
    assert resource_rule("https://comune.montegabbione.tr.it/amministrazione-trasparente/12-albo-pretorio/") == "albo_pretorio"
    assert resource_rule("https://www.trasparenzapa.it/ente/albopretorio.aspx?comune=G626") == "albo_pretorio"
    assert resource_rule("https://www.provincia.viterbo.it/trasparenza/271-albo_pretorio.html") == "albo_pretorio"
    assert resource_rule("https://www.parcobracciano.it/ente-gestore/amministrazione-trasparente/albo-pretorio-online/") == "albo_pretorio"


def test_most_specific_segment_decides():
    # the AT page inside the albo tree is AT; a landing page for both is AT
    assert counts_for_verdict("http://www.atorifiuticuneo.it/albopretorio/ita/trasparenza_amministrativa.asp")
    assert counts_for_verdict("https://incontracirie.comune-online.it/web/albo/dettaglio-trasparenza")
    assert counts_for_verdict("https://www.comune.portosantelpidio.fm.it/it/page/albo-pretorio-e-amministrazione-trasparente")


def test_albo_by_page_title():
    # Podenzana (review R1.4 §4, Fabio 1/12 evening): the vendor's albo answers on a /trasparenza/ path
    url = "https://albo.studiok.it/podenzana/trasparenza/"
    assert counts_for_verdict(url)  # the URL alone cannot tell
    assert resource_rule(url, ["Albo Pretorio - Comune di Podenzana"]) == "albo_pretorio"
    r = {"kind": "at_section", "url": url, "evidence": {"title": "Albo Pretorio - Comune di Podenzana"},
         "residential": {"clients": [{"titolo": "Albo Pretorio - Comune di Podenzana"}]}}
    assert page_titles(r) == ["Albo Pretorio - Comune di Podenzana"]
    assert rule_of(r) == "albo_pretorio"
    kept, excluded = apply_rules([r])
    assert kept[0]["rule"] == "albo_pretorio" and not excluded
    assert resource_rule("https://trasparenza-palifm.nuvolapalitalsoft.it/caraffa/",
                         ["Comune di Caraffa di Catanzaro &#8211; Albo Pretorio Online"]) == "albo_pretorio"
    # a title that names the transparency section is never the albo
    assert counts_for_verdict("https://www.trasparenza-pa.net/?codcli=sc28774&node=44",
                              ['Amministrazione Trasparente - ISTITUTO COMPRENSIVO "G.ALBO"'])
    assert counts_for_verdict("https://albo.comune.montelupo-fiorentino.fi.it/web/trasparenza/trasparenza",
                              ["Amministrazione Trasparente"])


def test_albo_host():
    assert resource_rule("https://albo.studiok.it/podenzana/") == "albo_pretorio"
    assert resource_rule("https://albopretorioonline.example.it/atti/") == "albo_pretorio"
    # an albo host with a transparency path, or a d.lgs. 33 publication, stays AT
    assert counts_for_verdict("https://albo-arpal.regione.puglia.it/web/trasparenza/trasparenza")
    assert counts_for_verdict("https://albo.ipav.it/PubblicazioneFTP/DL33/Pubblicazione.htm")


def test_not_albo():
    # transparency sections on hosts or towns whose name contains "albo"
    assert counts_for_verdict("https://www.comune.albosaggia.so.it/c014002/zf/index.php/trasparenza/index/index")
    assert counts_for_verdict("https://albo.comune.cortona.ar.it/jattipubblicazioni/AmministrazioneTrasparente")
    assert counts_for_verdict("https://www.comune.pralboino.bs.it/Amministrazione-Trasparente/Bandi-di-gara-e-contratti")
    assert counts_for_verdict("https://alboistituzionedistrettoceramico.trasparenza-valutazione-merito.it/web/trasparenza/x")
    assert counts_for_verdict("https://trasparenza-pa.net/?codcli=SG27465")


def test_not_a_section():
    assert resource_rule("https://trasparenza-pa.net/error.html") == "error_page"
    assert resource_rule("https://www.google.com/search?q=albo+pretorio") == "search_engine_url"
