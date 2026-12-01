from visibilita_pa.products.at.rules import counts_for_verdict, resource_rule


def test_albo_segments():
    assert resource_rule("https://vertova.trasparenza-valutazione-merito.it/web/trasparenza/albo-pretorio") == "albo_pretorio"
    assert resource_rule("https://samugheo.trasparenza-valutazione-merito.it:443/albo-pretorio") == "albo_pretorio"
    assert resource_rule("https://x.it/albo/") == "albo_pretorio"


def test_not_albo():
    # transparency sections on hosts or towns whose name contains "albo"
    assert counts_for_verdict("https://albo.studiok.it/podenzana/trasparenza/")
    assert counts_for_verdict("https://www.comune.albosaggia.so.it/c014002/zf/index.php/trasparenza/index/index")
    assert counts_for_verdict("https://albo.comune.cortona.ar.it/jattipubblicazioni/AmministrazioneTrasparente")
    assert counts_for_verdict("https://trasparenza-pa.net/?codcli=SG27465")


def test_not_a_section():
    assert resource_rule("https://trasparenza-pa.net/error.html") == "error_page"
    assert resource_rule("https://www.google.com/search?q=albo+pretorio") == "search_engine_url"
