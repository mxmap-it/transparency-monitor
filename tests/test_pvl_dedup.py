"""Test senza rete della deduplica dei link PVL (R3.1): normalizzazione e modello di URL."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.products.pvl.dedup import normalise, url_id, url_model  # noqa: E402


def test_normalizzazione():
    assert normalise("HTTPS://Gare.Example.IT:443/bando?id=7#top") == "https://gare.example.it/bando?id=7"
    assert normalise("gare.example.it/x") == "http://gare.example.it/x"          # senza schema
    assert normalise("http://a.example:8080") == "http://a.example:8080/"        # porta non standard tenuta
    assert normalise("https://a.example/p | https://b.example/q") == "https://a.example/p"  # primo di più link
    assert normalise("") == ""
    assert url_id("https://A.example/x") == url_id("https://a.example/x")
    assert normalise("https://www.a.example/") != normalise("https://a.example/")  # www è un altro host


def test_modello_di_url():
    a = url_model("https://x.tuttogare.it/gare/id12345-dettaglio")
    b = url_model("https://x.tuttogare.it/gare/id67890-dettaglio")
    assert a == b == "https://x.tuttogare.it/gare/id{n}-dettaglio"
    q1 = url_model("https://p.example/l190/?idSezione=1134254&id=&sort=")
    q2 = url_model("https://p.example/l190/?sort=x&idSezione=9&id=3")
    # anche le cifre dei segmenti fissi diventano {n} («l190» -> «l{n}»): scelta dichiarata, il modello resta
    # sullo stesso host e serve solo a dimensionare e campionare, non a identificare un URL
    assert q1 == q2 == "https://p.example/l{n}/?id={v}&idSezione={v}&sort={v}"
    u = url_model("https://p.example/doc/0bfc166d-2f32-4004-b395-a336e16b4f91/view")
    assert u == "https://p.example/doc/{id}/view"
    # host diversi = modelli diversi, anche con lo stesso percorso
    assert url_model("https://a.example/gara/1") != url_model("https://b.example/gara/1")


def test_url_malformati_sono_un_esito():
    # dato reale: «porta» che è un dominio. Non va scartato: è un URL non valido (C2)
    n = normalise("https://www.x.it:asst-rhodense.it/bandi")
    assert n.startswith("invalid:")
    assert url_model("https://www.x.it:asst-rhodense.it/bandi") == "invalid-url"
    assert url_model("http://") == "invalid-url"
