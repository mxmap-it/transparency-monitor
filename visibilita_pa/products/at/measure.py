"""Misura completa di un ente (metodo 1.2.0): home, individuazione della sezione AT, rete, robots, identità, browser.

`misura_ente` produce un dizionario autosufficiente (log completi negli sha256 dell'archivio); la classificazione
è separata (`visibilita_pa.products.at.outcome`) ed è una funzione pura: lo stesso input dà sempre lo stesso esito.
"""
from __future__ import annotations

import re
import time
from urllib.parse import urlsplit

from visibilita_pa.core.common import UA_BOT, UA_BROWSER, PROJECT_PAGE, now_utc
from visibilita_pa.core.probes import locate as trova, checks as v
from visibilita_pa.core import robots

MOTORI = {"*": "*", "Googlebot": "Googlebot", "Bingbot": "bingbot"}
RX_ERR_TLS = re.compile(r"SSL|TLS|certificate|dh key", re.I)
_CACHE_HOST: dict[str, dict] = {}


def _host(u: str) -> str:
    return (urlsplit(u or "").hostname or "").lower()


def _con_ritmo(ritmo, url, f, *a, **k):
    with ritmo(_host(url)):
        return f(*a, **k)


def rete_host(ritmo, url: str) -> dict:
    """DNS, TCP, TLS e robots.txt: una volta per host e per esecuzione."""
    h = _host(url)
    sch = urlsplit(url).scheme or "https"
    chiave = f"{sch}://{h}"
    if chiave in _CACHE_HOST:
        return _CACHE_HOST[chiave]
    porta = 443 if sch == "https" else 80
    d = {"host": h, "schema": sch, "dns": v.dns_completo(h)}
    ind = d["dns"]["sistema"]["a"][:1] + d["dns"]["sistema"]["aaaa"][:1]
    d["tcp"] = v.tcp(ind, porta) if ind else {}
    if sch == "https" and ind:
        d["tls"] = v.tls_completo(h)
    if ind:
        rb = _con_ritmo(ritmo, url, v.curl, f"{sch}://{h}/robots.txt", UA_BOT,
                        verifica=d.get("tls", {}).get("tipo", "valido") == "valido")
        testo = rb.pop("_html", "")
        d["robots"] = {k: rb.get(k) for k in ("status", "errore", "traccia_sha256", "sha256_corpo", "byte", "finale")}
        # senza distinzione di maiuscole: checks.curl conserva la grafia del server (minuscola in HTTP/2)
        ct = next((v for k, v in (rb.get("intest") or {}).items() if k.lower() == "content-type"), "") or ""
        if rb.get("status") and rb["status"] < 300 and testo and "html" not in ct.lower():
            d["robots"]["stato"], d["robots"]["_testo"] = "presente", testo
        elif rb.get("status") and 400 <= rb["status"] < 500:
            d["robots"]["stato"] = "assente (4xx: tutto consentito)"
        elif rb.get("status") and rb["status"] < 400:
            d["robots"]["stato"] = "non valido (HTML o vuoto: tutto consentito)"
        else:
            d["robots"]["stato"] = "irraggiungibile (5xx/errore)"
    _CACHE_HOST[chiave] = d
    return d


def valuta_robots(rete: dict, at: str, url_l190: str = "") -> dict:
    rb = rete.get("robots") or {}
    if rb.get("stato") != "presente":
        return {"stato": rb.get("stato", "non letto"), "blocchi": []}
    g = robots.analizza(rb["_testo"])
    p = urlsplit(at)
    percorsi = [(p.path or "/") + (("?" + p.query) if p.query else "")]
    if url_l190 and _host(url_l190) == _host(at):
        q = urlsplit(url_l190.strip())
        percorsi.append(q.path + (("?" + q.query) if q.query else ""))
    blocchi = []
    for nome, ua in MOTORI.items():
        for pa in percorsi:
            ok, regola = robots.consentito(g, ua, pa)
            if not ok:
                blocchi.append({"agente": nome, "percorso": pa, "regola": regola})
    return {"stato": "presente", "blocchi": blocchi, "sha256": rb.get("sha256_corpo")}


def https_o_http(ritmo, url: str, ua: str) -> dict:
    """Home dell'ente: se https non si connette, si prova http (molti siti in IndicePA sono registrati senza schema)."""
    r = _con_ritmo(ritmo, url, v.curl, url, ua)
    if not r.get("status") and url.startswith("https://") and re.search(r"connect|resolve|SSL|timed out|reset", r.get("errore", ""), re.I):
        r2 = _con_ritmo(ritmo, url, v.curl, "http://" + url[8:], ua)
        r2["tentato_prima"] = {k: r.get(k) for k in ("url", "errore", "codice_curl")}
        if r2.get("status"):
            return r2
    return r


def trova_sezione(ritmo, pw, sito: str) -> dict:
    """Navigazione dalla home: link statico, poi rimandi (meta refresh/JS/frameset), poi DOM renderizzato."""
    out = {"sito": sito, "passi": []}
    if not sito:
        return out | {"esito": "nessun sito"}
    url = sito
    for _ in range(3):
        r = https_o_http(ritmo, url, UA_BROWSER)
        if r.get("status") in (429, 509):
            time.sleep(60)  # limite di traffico del provider (es. 509 di Spaggiari per IP): si riprova una volta, più piano
            r = https_o_http(ritmo, url, UA_BROWSER)
        if not v.accettato(r) and RX_ERR_TLS.search(r.get("errore") or "") and "tls_home" not in out:
            # decisione di Fabio (5/11 sera): certificato della home non valido -> l'esito sarà «tls invalido»,
            # ma si verifica comunque se il contenuto c'è: si ripete senza verifica e, se si legge, la
            # navigazione continua (e un'eventuale sezione trovata viene misurata per intero)
            host = urlsplit(url).hostname or ""
            out["tls_home"] = {"errore": (r.get("errore") or "")[:300],
                               "tipo": (v.tls_completo(host, urlsplit(url).port or 443).get("tipo") or "") if host else ""}
            r2 = _con_ritmo(ritmo, url, v.curl, url, UA_BROWSER, verifica=False)
            out["tls_home"]["leggibile_senza_verifica"] = bool(v.accettato(r2))
            if v.accettato(r2):
                r2["senza_verifica"] = True
                r = r2
        html = r.pop("_html", "")
        out["passi"].append({k: r.get(k) for k in ("url", "status", "finale", "errore", "traccia_sha256", "titolo", "byte", "ip")}
                            | ({"senza_verifica": True} if r.get("senza_verifica") else {}))
        if not v.accettato(r):
            out["esito"] = "home non leggibile"
            out["errore_home"] = r.get("errore") or f"HTTP {r.get('status')}"
            break
        base = r.get("finale") or url
        l = trova.link_at(html, base)
        if l:
            return out | {"esito": "trovata", "via": "html statico", "link": l, "url": l["url"]}
        if re.search(r"<title[^>]*>[^<]*trasparen", html, re.I):
            return out | {"esito": "trovata", "via": "la home è il portale della trasparenza", "url": base, "link": {}}
        nuovo = trova.rimando(html, base)
        if not nuovo or nuovo == url:
            break
        out["passi"][-1]["rimando"] = nuovo
        url = nuovo
    if pw is not None and out.get("esito") != "home non leggibile":
        with ritmo(_host(url)):
            b = v.browser_playwright(pw, url)
        html = b.pop("_html", "")
        out["passi"].append({k: b.get(k) for k in ("url", "status", "finale", "errore", "titolo", "byte")} | {"client": "playwright"})
        l = trova.link_at(html, b.get("finale") or url) if html else {}
        if l:
            return out | {"esito": "trovata", "via": "DOM renderizzato (JavaScript)", "link": l, "url": l["url"]}
    out.setdefault("esito", "nessun link riconoscibile")
    return out


def misura_ente(ente: dict, ritmo, pw=None, uc: bool = False, completa: bool = False) -> dict:
    """ente: cf, sito_ipa, url_l190, at_url_anac (URL derivato dal registro ANAC, se c'è).
    completa=True (diagnosi): tutte le identità e i browser su tutti gli enti; altrimenti i browser solo dove servono."""
    m = {"cf": ente["cf"], "ts": now_utc(), "versione": v.VERSIONE, "ua_bot": UA_BOT, "ua_browser": UA_BROWSER}
    anac = ente.get("at_url_anac") or ""
    # home: sito IndicePA, altrimenti la radice dell'host del file L.190 (come la beta: «home-host-l190»)
    sito = ente.get("sito_ipa") or _radice(ente.get("url_l190") or "")
    m["home_fonte"] = "sito IndicePA" if ente.get("sito_ipa") else ("radice host L.190" if sito else "")
    m["home"] = trova_sezione(ritmo, pw, sito) if (sito and (completa or not anac)) else {}
    hu = m["home"].get("url") or ""
    if anac and hu and completa:
        # seconda via (navigazione dalla home) seguita fino all'URL finale, per confrontarla con la via ANAC
        r = _con_ritmo(ritmo, hu, v.curl, hu, UA_BROWSER)
        m["home_sezione"] = {"finale": r.get("finale"), "status": r.get("status"), "titolo": r.get("titolo"),
                             "impronta": v.impronta(r.pop("_html", "")), "traccia_sha256": r.get("traccia_sha256")}
    at = anac or hu
    m["at_url"], m["at_via"] = at, ("anac" if anac else ("home" if at else ""))
    if not at:
        return m
    m["rete"] = {k: x for k, x in rete_host(ritmo, at).items() if k != "robots"} | {
        "robots": {k: x for k, x in (rete_host(ritmo, at).get("robots") or {}).items() if k != "_testo"}}
    m["robots"] = valuta_robots(rete_host(ritmo, at), at, ente.get("url_l190") or "")
    tls_ok = m["rete"].get("tls", {}).get("tipo", "valido") == "valido"
    if not m["rete"]["dns"]["sistema"]["a"] and not m["rete"]["dns"]["sistema"]["aaaa"]:
        return m
    ident = {}
    ident["bot"] = _con_ritmo(ritmo, at, v.curl, at, UA_BOT, verifica=tls_ok)
    ident["browser-ua"] = _con_ritmo(ritmo, at, v.curl, at, UA_BROWSER, verifica=tls_ok)
    # TLS non valido DOPO un redirect (es. http -> https con catena incompleta): il certificato si misura sull'host
    # finale e i client HTTP si ripetono senza verifica, così l'esito non diventa un falso «WAF»
    err_tls = next((r.get("errore") for r in (ident["bot"], ident["browser-ua"]) if RX_ERR_TLS.search(r.get("errore") or "")), "")
    if err_tls and tls_ok:
        fin = urlsplit(ident["browser-ua"].get("finale") or ident["bot"].get("finale") or at)
        m["tls_finale"] = {"host": fin.hostname, "errore": err_tls[:300],
                           "tipo": v.tls_completo(fin.hostname, fin.port or 443).get("tipo") if fin.hostname else ""}
        tls_ok = False
        ident["bot-tls-errore"], ident["browser-ua-tls-errore"] = ident["bot"], ident["browser-ua"]
        ident["bot"] = _con_ritmo(ritmo, at, v.curl, at, UA_BOT, verifica=False)
        ident["browser-ua"] = _con_ritmo(ritmo, at, v.curl, at, UA_BROWSER, verifica=False)
    if completa:  # UA da browser della beta (Chrome/140, versione vecchia): l'età dell'UA conta per alcuni WAF?
        from visibilita_pa.core.common import UA_BROWSER_BETA
        ident["browser-ua-beta"] = _con_ritmo(ritmo, at, v.curl, at, UA_BROWSER_BETA, verifica=tls_ok)
    if m["rete"]["dns"]["sistema"]["aaaa"] and completa:
        ident["browser-ua-ipv6"] = _con_ritmo(ritmo, at, v.curl, at, UA_BROWSER, 6, tls_ok)
    if not v.accettato(ident["bot"]) and v.accettato(ident["browser-ua"]):
        time.sleep(30)  # conferma immediata del rifiuto del bot, 30 s dopo (la conferma a >= 60 min è nel giro 2)
        ident["bot-ripetuto"] = _con_ritmo(ritmo, at, v.curl, at, UA_BOT, verifica=tls_ok)
    if ident["bot"].get("status") in (429, 509) or ident["browser-ua"].get("status") in (429, 509):
        time.sleep(60)  # limite di traffico: si riprova una volta, più piano
        ident["browser-ua-lento"] = _con_ritmo(ritmo, at, v.curl, at, UA_BROWSER, verifica=tls_ok)
    noindex = []
    for k in ("browser-ua", "bot"):
        h = ident[k].get("_html", "")
        if v.accettato(ident[k]):
            noindex = ident[k].get("noindex") or []
            m["piattaforma_html_sha"] = ident[k].get("sha256_corpo")
            m["impronta_at"] = v.impronta(h)
            break
    m["noindex"] = noindex
    # Il browser serve sempre: dove la sezione è respinta (per la via «solo browser») e dove è accettata,
    # perché la ricerca interna si valuta solo sulla pagina renderizzata e accettata (DIAGNOSI righe 16-17;
    # nel pilota era valutata quasi solo sulle pagine respinte: difetto residuo n. 1 del §Pilota).
    if pw is not None:
        with ritmo(_host(at)):
            ident["playwright"] = v.browser_playwright(pw, at, ricerca=True)
    if uc and (completa or not v.accettato(ident.get("playwright") or ident["browser-ua"])):
        with ritmo(_host(at)):
            ident["chrome-uc"] = v.browser_uc(at, f"visibilita-pa (+{PROJECT_PAGE})", ricerca=True)
    m["identita"] = v.senza_html(ident)
    return m


def _radice(url: str) -> str:
    if not re.match(r"^\s*https?://", url or "", re.I):
        return ""
    p = urlsplit(url.strip())
    return f"{p.scheme}://{p.netloc}/"
