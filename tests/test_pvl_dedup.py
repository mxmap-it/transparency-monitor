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


# --- pvl-L1-0.4: link scritti male (W1-3) --------------------------------------------------------------------

from visibilita_pa.products.pvl import dedup  # noqa: E402

MALFORMED_EXAMPLES = [  # (link come pubblicato, sottotipo, il browser non può nemmeno fare la richiesta) — dati reali
    ("htps://www.aslto4.piemonte.it/", "scheme_invalid", True),
    ("ttps://eprocurement.gruppofs.it/", "scheme_invalid", True),
    ("tender://carbinia/id/219", "scheme_invalid", True),
    ("www.https://www.comune.teti.nu.it/", "scheme_invalid", True),
    ("chrome-extension://efaidnbmnnnibpcajpcglclefindmkaj/https://www.arapabruzzo.it/x.php", "scheme_invalid", True),
    ("file://192.168.10.200/scambio/x.xml", "scheme_invalid", True),
    ("mailto:ufficio@comune.example.it", "scheme_invalid", True),
    ("http://https//www.tadino.it", "scheme_doubled", True),
    ("http://https;//www.comune.anguillara-sabazia.roma.it", "scheme_doubled", True),
    ("http://https\\\\www.cividale.net/", "scheme_doubled", True),
    ("//https//www.comune.savona.it/it/topics/trasparenza-amministrativa", "scheme_doubled", True),
    ("https://www.https//www.prefettura.it/alessandria/multidip/index.htm", "scheme_doubled", True),
    ("httpshttps://trasparenza.cadf.it/trasparenza/", "scheme_doubled", True),
    ("http://www.comune di sinsicola.nu.it/", "host_invalid_chars", True),
    ("https://www.soresa,it/Pagine/Bandi.aspx", "host_invalid_chars", True),
    ("http://via carlo alberto, 16- 10123 torino/", "host_invalid_chars", True),
    ("https://www1.prefettura.it>catania>index.php/", "host_invalid_chars", True),
    ("https://www.x.it:asst-rhodense.it/bandi", "host_invalid_chars", True),
    ("http://www.acquistinretepa.it_5886861/", "host_invalid_chars", True),
    ("http://amministrazionetrasparente.uniroma2/", "host_invalid_chars", True),
    ("https://www/", "host_missing", True),
    ("https://acquisirete/", "host_missing", True),
    ("http://localhost/", "host_missing", True),
    ("http://-----/", "host_missing", True),
    ("https://", "host_missing", True),
    ("http:////", "host_missing", True),
    ("http://acquisti.retiambiente/", "host_missing", True),
    ("http://brescia.aciinfo.local/amministrazione-trasparente/", "host_missing", True),
    ("http://\\\\fileserver\\allegatierp\\navision\\x.pdf", "host_missing", True),
    ("http://\\\\10.62.240.106\\documenti\\acquisti nuova procedura/", "host_missing", True),  # rete interna
    ("http://192.168.0.198/", "host_missing", True),
    ("http://[fe80::1]/bandi", "host_missing", True),
    ("[21/2 11:15] Nome Cognome https://www.italgas.it/fornitori/bandi-avvisi/", "host_invalid_chars", True),
    ("https://dati.anticorruzionhttps//cento.trasparenza-valutazione-merito.it/web/", "concatenated", True),
    ("https://www.carabinieri.it/in-vostro-aiuto/amm-trasp/garehttps://www.carabinieri.it/in-vostro-aiuto/x",
     "concatenated", False),
    ("https://ismea.acquistitelematici.it/; https://www.ismea.it/flex/cm/pages/ServeBLOB.php/L/IT/IDPagina/12767",
     "concatenated", False),
    ("https://www.ariaspa.it/ - https://www.asst-bergamoest.it/", "concatenated", False),
]
NOT_MALFORMED = [  # il browser li apre: decide la misura
    "https://gare.example.it/bando?id=7",
    "gare.example.it/x",                                                   # senza schema: http, come normalise
    "https://appalti.atc.torino.it/PortaleAppalti/it/esiti/codice/STS 002_2024-1",   # spazi nel percorso
    "https://servizi.provincia.so.it/L190/?idSezione=297186&ricerca= 950-2026",       # spazi nella query
    "https://www.acquisti.stradeanas.it\\web\\login.html/",               # barre rovesciate → «/»
    "https://comune.volla.na.it\\/",
    "http://sabap_ssnu.beniculturali.it/it/625/determine-2024",           # trattino basso: decide il DNS
    "https://web.archive.org/web/20240101000000/https://www.comune.example.it/",
    "https://www.google.com/url?q=https://www.comune.example.it/&sa=D",
    "http://31.44.31.250/bandi",
    "https://www.comunedi città.it/".replace(" ", ""),                    # IDN
    "https://www.x.it:8443/bandi",
    "HTTPS://Gare.Example.IT:443/bando?id=7#top",
    "http://[2a00:1450:4001:80e::200e]/bandi",                             # IPv6 letterale pubblico
    "https:\\\\www.sardegnacat.it",                                        # normalise no, il browser sì
    "https:www.comune.cremona.it",
]


def test_malformed_kinds_on_real_links():
    for link, kind, hard in MALFORMED_EXAMPLES:
        assert dedup.malformed(link) == (kind, hard), link
        assert dedup.malformed_kind(link) == kind
        assert kind in dedup.MALFORMED_KINDS
    for link in NOT_MALFORMED:
        assert dedup.malformed(link) == ("", False), link


def test_every_link_normalise_rejects_is_malformed():
    for link in ("", "https://", "http:////", "//https//", "https://www.x.it:asst.it/b", "invalid:https://"):
        assert dedup.normalise(link) == "" or dedup.normalise(link).startswith(dedup.INVALID)
        assert dedup.malformed(link)[1], link


def test_browser_form():
    bf = dedup.browser_form
    assert bf("https://appalti.atc.torino.it/codice/STS 002_2024-1") == "https://appalti.atc.torino.it/codice/STS%20002_2024-1"
    assert bf("https://a.example.it/l190/?ricerca= 950-2026&x=1") == "https://a.example.it/l190/?ricerca=%20950-2026&x=1"
    assert bf("https://www.acquisti.stradeanas.it\\web\\login.html/") == "https://www.acquisti.stradeanas.it/web/login.html/"
    assert bf("https://a.example.it/x\x02y") == "https://a.example.it/x%02y"
    assert bf("gare.example.it/x#frammento") == "http://gare.example.it/x"
    assert bf("  https://a.example.it/x\n") == "https://a.example.it/x"
    assert bf("https://a.example.it") == "https://a.example.it/"
    assert bf("https://a.example.it/p | https://b.example.it/q") == "https://a.example.it/p"
    assert bf("https:\\\\www.sardegnacat.it") == "https://www.sardegnacat.it/"   # normalise lo rifiuta
    assert bf("https:www.comune.cremona.it") == "https://www.comune.cremona.it/"
    # come Chromium (osservato il 2/12 su un server locale): «[ ]» restano (curl con --globoff), «{ } | ^ ` " < >»
    # codificati nel percorso; nella query solo « " < > '»; i caratteri non ASCII in UTF-8; i «%» già presenti restano
    assert bf("https://a.example.it/p a\"b<c>d`e{f}g|h^i[j]k'l?q a\"b<c>d`e{f}g|h^i[j]k'l") == (
        "https://a.example.it/p%20a%22b%3Cc%3Ed%60e%7Bf%7Dg%7Ch%5Ei[j]k'l?q%20a%22b%3Cc%3Ed`e{f}g|h^i[j]k%27l")
    assert bf("https://a.example.it/città?q=più&r=%20") == "https://a.example.it/citt%C3%A0?q=pi%C3%B9&r=%20"
    for link, _, hard in MALFORMED_EXAMPLES:
        assert (bf(link) == "") is hard, link
    # un URL già normalizzato e pulito si richiede identico: stesso client e stesso URL della prima misura
    for link in ("https://gare.example.it/bando?id=7", "http://31.44.31.250/bandi", "https://www.x.it:8443/b"):
        assert bf(dedup.normalise(link)) == dedup.normalise(link)


def test_normalise_strict_and_normalise_unchanged():
    assert dedup.normalise("htps://www.aslto4.piemonte.it/") == "htps://www.aslto4.piemonte.it/"  # invariata
    assert dedup.normalise_strict("htps://www.aslto4.piemonte.it/").startswith(dedup.INVALID)
    assert dedup.normalise_strict("http://www.comune di x.it/").startswith(dedup.INVALID)
    assert dedup.normalise_strict("https://A.example.it/x y") == "https://a.example.it/x%20y"
    assert dedup.normalise_strict("https://a.example.it\\b") == "https://a.example.it/b"
    assert dedup.url_id("https://A.example.it/x") == dedup.url_id("https://a.example.it/x")  # url_id invariato


def test_tlds_from_the_public_suffix_list(tmp_path):
    text = ("// ===BEGIN ICANN DOMAINS===\nit\ngov.it\n*.ck\n!www.ck\nitalia\n// ===BEGIN PRIVATE DOMAINS===\n"
            "blogspot.com\n")
    assert dedup.tlds_from_psl(text) == frozenset({"it", "ck", "italia"})


def test_tlds_come_from_the_versioned_snapshot(tmp_path):
    # istantanea in registry/, non il pacchetto `publicsuffix` del sistema (assente sul runner della CI)
    got = dedup.tlds()
    assert {"it", "com", "eu", "org", "xn--p1ai"} <= got and not {"local", "lan", "retiambiente"} & got
    src = dedup.tld_source()
    assert src["path"] == "visibilita_pa/registry/icann_tlds.txt" and src["tlds"] == len(got) == int(
        dedup._tlds_header()["count"])
    assert len(src["sha256"]) == 64 and len(src["source_sha256"]) == 64
    snap = tmp_path / "t.txt"
    snap.write_text("# count: 2\nit\ncom\n", encoding="utf-8")
    assert dedup.tlds(snap) == frozenset({"it", "com"})
    import pytest
    with pytest.raises(OSError):                       # file mancante: errore, non regola saltata in silenzio
        dedup.tlds(tmp_path / "missing.txt")
