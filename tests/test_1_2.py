"""Test senza rete del metodo 1.2.0: individuazione della sezione, ricerca, confronto delle vie, classificazione,
invarianza (lo stesso input dà sempre lo stesso esito)."""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.products.at import outcome as esito  # noqa: E402
from visibilita_pa.core.probes import locate as trova  # noqa: E402

FIX = Path(__file__).parent / "fixture"


# --- individuazione della sezione -------------------------------------------------------------------

def test_link_solo_in_alt_dell_immagine():
    html = '<a href="/pagina/at"><img src="b.png" alt="Amministrazione Trasparente"></a>'
    assert trova.link_at(html, "https://www.comune.x.it/")["url"] == "https://www.comune.x.it/pagina/at"


def test_link_in_aria_label():
    html = '<a href="https://trasparenza.x.it/" aria-label="Amministrazione trasparente"><i class="ico"></i></a>'
    assert trova.link_at(html, "https://www.x.it/")["motivo"].startswith("alt/title/aria")


def test_testo_spezzato_e_base_href():
    html = '<base href="https://www.x.it/it/"><a href="ammtrasp"><span>Amministrazione</span>\n<span>Trasparente</span></a>'
    assert trova.link_at(html, "https://www.x.it/")["url"] == "https://www.x.it/it/ammtrasp"


def test_testo_vince_su_href():
    html = '<a href="/trasparenza-rifiuti">Trasparenza rifiuti</a><a href="/at">Amministrazione trasparente</a>'
    assert trova.link_at(html, "https://x.it/")["url"] == "https://x.it/at"


def test_esclusi_privacy_e_mailto():
    html = '<a href="mailto:trasparenza@x.it">trasparenza</a><a href="/privacy">Privacy e trasparenza</a>'
    assert trova.link_at(html, "https://x.it/") == {}


def test_rimandi_della_home():
    assert trova.rimando('<meta http-equiv="refresh" content="0; url=/portale/">', "https://x.it/") == "https://x.it/portale/"
    assert trova.rimando("<html><script>window.location.href='https://y.it/home'</script></html>", "https://x.it/") == "https://y.it/home"
    assert trova.rimando('<frameset><frame src="menu.htm"><frame src="principale.htm"></frameset>', "https://x.it/") == "https://x.it/principale.htm"
    grande = "<html>" + "<p>testo</p>" * 2000 + "<script>function f(){location.href='/x'}</script></html>"
    assert trova.rimando(grande, "https://x.it/") == ""


def test_presenza_ricerca():
    assert trova.classifica_presenza_ricerca({"campi_visibili": 1}) == "campo visibile"
    assert trova.classifica_presenza_ricerca({"campi_visibili": 0, "campi_nascosti": 1}) == "campo dietro un pulsante o un menu"
    assert trova.classifica_presenza_ricerca({"pulsanti": 1}) == "campo dietro un pulsante o un menu"
    assert trova.classifica_presenza_ricerca({"pagine_ricerca": ["https://x.it/cerca"]}) == "pagina di ricerca collegata"
    assert trova.classifica_presenza_ricerca({"campi_visibili": 0}) == "assente"


def test_confronto_vie():
    assert trova.confronta_vie("http://www.x.it/amministrazione-trasparente/", "https://x.it/amministrazione-trasparente") == "coincidono"
    assert trova.confronta_vie("https://x.it/at/index.php", "https://x.it/at/") == "coincidono"
    assert trova.confronta_vie("https://a.it/x", "https://b.it/y", impronta_anac="abc", impronta_home="abc") == "stessa sezione (indirizzi diversi)"
    assert trova.confronta_vie("https://a.it/web", "https://a.it/web/trasparenza") == "una contiene l'altra"
    assert trova.confronta_vie("", "https://a.it/") == "non confrontabili"


# --- classificazione ---------------------------------------------------------------------------------

def _m(bot=200, bua=200, pw=None, uc=None, tls="valido", firme_bot=(), robots=(), dns_ok=True, bot2=None, lento=None):
    def r(s, f=()):
        return None if s == "-" else ({"status": s, "firme": list(f)} if isinstance(s, int) else {"status": None, "errore": s})
    i = {"bot": r(bot, firme_bot), "browser-ua": r(bua)}
    if pw is not None:
        i["playwright"] = r(pw)
    if uc is not None:
        i["chrome-uc"] = r(uc)
    if bot2 is not None:
        i["bot-ripetuto"] = r(bot2)
    if lento is not None:
        i["browser-ua-lento"] = r(lento)
    return {"at_url": "https://x.it/at/", "rete": {"dns": {"sistema": {"a": ["1.2.3.4"] if dns_ok else [], "aaaa": []},
                                                        "esito": "risolve" if dns_ok else "inesistente (NXDOMAIN)"},
                                                "tcp": {"1.2.3.4": {"ok": True}}, "tls": {"tipo": tls}},
            "robots": {"stato": "presente", "blocchi": [{"agente": "*", "percorso": "/at/", "regola": "Disallow: /"}] if robots else []},
            "identita": {k: v for k, v in i.items() if v is not None}, "noindex": []}


def test_tls_del_bot_non_e_waf():
    # beta: bot con errore TLS + browser senza verifica accettato = «WAF». Ora: tls invalido.
    k = esito.classifica(_m(bot=200, bua=200, tls="catena incompleta o CA sconosciuta"))
    assert k["esito"] == "tls invalido" and "waf" not in k["segnali"]


def test_errore_di_rete_del_bot_non_e_waf():
    k = esito.classifica(_m(bot="curl: (28) Operation timed out", bua=200))
    assert k["esito"] == "accessibile" and "rete-bot" in k["segnali"]


def test_waf_per_user_agent_solo_se_ripetuto():
    assert esito.classifica(_m(bot=403, bua=200, bot2=403))["meccanismo"].startswith("per User-Agent")
    assert esito.classifica(_m(bot=403, bua=200, bot2=200))["esito"] == "accessibile"


def test_509_e_limite_di_traffico():
    assert esito.classifica(_m(bot=509, bua=509, pw=509, uc=509, lento=509))["esito"] == "limite di traffico"
    assert esito.classifica(_m(bot=509, bua=509, lento=200))["esito"] == "accessibile"


def test_vie_dei_browser():
    k = esito.classifica(_m(bot=403, bua=403, pw=200))
    assert k["meccanismo"].startswith("solo browser reale")
    k = esito.classifica(_m(bot=403, bua=403, pw=403, uc=200))
    assert k["meccanismo"].startswith("solo browser normale") and k["via_browser_normale"] == "accessibile"
    k = esito.classifica(_m(bot=403, bua=403, pw=403, uc=403))
    assert k["esito"] == "accesso negato a tutti i client" and k["via_browser_normale"] == "bloccato"


def test_5xx_a_tutti_non_e_blocco():
    assert esito.classifica(_m(bot=500, bua=500, pw=500, uc=500))["esito"] == "irraggiungibile"


def test_dns_e_robots():
    assert esito.classifica(_m(dns_ok=False))["esito"] == "irraggiungibile"
    assert esito.classifica(_m(robots=True))["esito"] == "bloccato da robots.txt"


def test_invarianza_su_fixture():
    """Ogni misura reale archiviata in tests/fixture/misure/ ha l'esito atteso registrato: stesso input, stesso esito."""
    atteso = json.loads((FIX / "attesi.json").read_text(encoding="utf-8"))
    for f in sorted((FIX / "misure").glob("*.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        k1, k2 = esito.classifica(m), esito.classifica(json.loads(json.dumps(m)))
        assert k1 == k2
        assert k1["esito"] == atteso[f.stem]["esito"], f.stem
        h = hashlib.sha256(json.dumps(k1, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        assert h == atteso[f.stem]["sha256"], f"{f.stem}: classificazione cambiata (aggiornare attesi.json SOLO con un cambio di metodo)"


def test_tls_dopo_redirect_non_e_waf():
    # http -> https con catena incompleta: curl si ferma al 302 con errore SSL, il browser accede (beta e 1.2.0 grezza: «WAF»)
    m = _m(bot=302, bua=302, pw=200, uc=200)
    for k in ("bot", "browser-ua"):
        m["identita"][k]["errore"] = "SSL certificate problem: unable to get local issuer certificate"
    k = esito.classifica(m)
    assert k["esito"] == "tls invalido" and "waf" not in k["segnali"]


def test_timeout_con_tcp_accettato():
    m = _m(bot="Operation timed out after 60005 milliseconds", bua="Operation timed out after 60005 milliseconds",
           pw="net::ERR_TIMED_OUT", uc="TimeoutException")
    k = esito.classifica(m)
    assert k["esito"] == "irraggiungibile" and k["meccanismo"] == "TCP accettato, nessuna risposta HTTP"


# --- home con certificato non valido (decisione 5/11 sera: «tls invalido», con verifica del contenuto) ---

def test_home_tls_invalido_senza_contenuto():
    m = {"cf": "x", "home_fonte": "sito IndicePA",
         "home": {"esito": "home non leggibile", "errore_home": "SSL certificate problem: self-signed certificate",
                  "tls_home": {"errore": "SSL certificate problem: self-signed certificate",
                               "tipo": "autofirmato", "leggibile_senza_verifica": False}}}
    k = esito.classifica(m)
    assert k["esito"] == "tls invalido"
    assert "nessun contenuto" in k["dettaglio"] and "tls" in k["segnali"]


def test_home_tls_invalido_ma_contenuto_leggibile_senza_sezione():
    m = {"cf": "x", "home_fonte": "sito IndicePA",
         "home": {"esito": "nessun link riconoscibile",
                  "tls_home": {"errore": "SSL certificate problem: certificate has expired",
                               "tipo": "scaduto", "leggibile_senza_verifica": True}}}
    k = esito.classifica(m)
    assert k["esito"] == "tls invalido"
    assert "si legge ignorando il certificato" in k["dettaglio"]


def test_home_tls_misura_vecchia_senza_ripetizione():
    m = {"cf": "x", "home_fonte": "sito IndicePA",
         "home": {"esito": "home non leggibile", "errore_home": "SSL: unable to get local issuer certificate"}}
    k = esito.classifica(m)
    assert k["esito"] == "tls invalido" and k["dettaglio"].startswith("home:")
