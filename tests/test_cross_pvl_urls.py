from visibilita_pa.products.at.map import pair_url_problem


def test_pair_url_problem():
    assert pair_url_problem("https://www.trasparenza-pa.net/?codcli=sc28656&node=3") == ""
    assert pair_url_problem("https://a.it/x\x00y") == "invalid_url_control_char"
    assert pair_url_problem("https://a.it/x\nhttps://b.it") == "invalid_url_control_char"
    assert pair_url_problem("https://www.comune.gorizia.it › it › amministrazione-trasparente") == "invalid_url_space"
    assert pair_url_problem("http://Portale Trasparenza Comune") == "invalid_url_space"
    assert pair_url_problem("https:///trasparenza") == "invalid_url_host"
