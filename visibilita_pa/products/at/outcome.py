"""Classificazione (1.3.0: invariata rispetto alla 1.2.1; cambia solo la conferma degli esiti di rete in run.finale) di una misura (`sonde.misura.misura_ente`). Funzione pura e deterministica.

Correzioni rispetto alla 1.1.0-beta (vedi DIAGNOSI-BETA.md):
- un certificato non valido non è mai un «blocco WAF» (nella beta: bot con errore TLS + browser senza verifica = WAF);
- un errore di rete del bot non è un rifiuto: conta solo una risposta HTTP di rifiuto o una pagina di blocco;
- 509/429 sono «limite di traffico», non «irraggiungibile»; si riprova più piano prima di concludere;
- 5xx a tutti i client (browser compresi) è «errore del server», non «blocco»;
- DNS: «dominio inesistente» solo se anche i resolver pubblici rispondono NXDOMAIN;
- la via «browser normale» (Chrome reale con undetected-chromedriver) è registrata a parte: se solo lei accede,
  il sito blocca i client automatici, compreso un browser reale headless.
"""
from __future__ import annotations

import re

VERSIONE = "1.3.0"


def _acc(r: dict | None) -> bool | None:
    if not r:
        return None
    if r.get("status") is None:
        # Chrome via WebDriver: se il Performance API non espone lo stato, conta il contenuto (senza firme né titolo di blocco)
        return bool(not r.get("errore") and (r.get("byte") or 0) > 2000 and not r.get("firme") and not _titolo_blocco(r))
    # 3xx come stato FINALE (dopo -L) = redirect non seguibile (ciclo, Location assente o non valida): nessun contenuto
    return 200 <= r["status"] < 300 and not r.get("firme") and not _titolo_blocco(r)


def _titolo_blocco(r: dict) -> bool:
    t = r.get("titolo") or ""
    return bool(re.search(r"access denied|accesso negato|^\s*403|forbidden|request rejected|attention required|just a moment",
                          t, re.I)) and (r.get("byte") or 0) < 30000


def _rete(r: dict) -> str:
    e = (r or {}).get("errore") or ""
    for rx, t in ((r"resolve|name or service|NXDOMAIN", "DNS"), (r"timed out|timeout", "timeout"),
                  (r"refused", "connessione rifiutata"), (r"reset|empty reply|recv failure|closed", "connessione chiusa dal server"),
                  (r"SSL|TLS|certificate", "TLS"), (r"unreachable|no route", "rete irraggiungibile")):
        if re.search(rx, e, re.I):
            return t
    return "errore di rete" if e else ""


def classifica(m: dict) -> dict:
    out = {"versione": VERSIONE, "segnali": [], "via_browser_normale": ""}
    if not m.get("at_url"):
        h = m.get("home") or {}
        if not h or h.get("esito") == "nessun sito":
            return out | {"esito": "url non valido", "dettaglio": "nessun URL: né registro ANAC né sito IndicePA"}
        if m.get("home_fonte") == "radice host L.190" and h.get("esito") != "trovata":
            # l'host del file L.190 è spesso un servizio o un fornitore (sigeg.giustizia.it, siscom.eu, urbi.it…), non il sito
            # dell'ente: la beta ne deduceva «irraggiungibile» o «sezione non individuata» (568 tribunali su sigeg)
            return out | {"esito": "url non valido", "dettaglio": "nessun sito dell'ente in IndicePA e l'host del file L.190 non porta "
                          f"alla sezione ({h.get('esito')}{(': ' + h.get('errore_home', '')) if h.get('errore_home') else ''})"[:300]}
        th = h.get("tls_home")
        if th:
            # decisione di Fabio (5/11 sera): certificato della home non valido = «tls invalido» (non «irraggiungibile»),
            # con la verifica se il contenuto c'è comunque. Se la sezione è stata trovata senza verifica, at_url esiste
            # e questo ramo non si applica: la sezione viene misurata per intero.
            out["segnali"].append("tls")
            det = th.get("tipo") or _rete({"errore": th.get("errore", "")}) or "certificato non valido"
            if th.get("leggibile_senza_verifica"):
                return out | {"esito": "tls invalido",
                              "dettaglio": f"home: {det}; il contenuto si legge ignorando il certificato ma non porta alla sezione"[:300]}
            return out | {"esito": "tls invalido",
                          "dettaglio": f"home: {det}; nessun contenuto neppure ignorando il certificato"[:300]}
        if h.get("esito") == "nessun link riconoscibile":
            return out | {"esito": "sezione non individuata", "dettaglio": "home letta (anche renderizzata) senza link alla sezione"}
        err = h.get("errore_home", "")
        tipo = _rete({"errore": err})
        if tipo == "TLS":  # misure vecchie, senza la ripetizione senza verifica
            out["segnali"].append("tls")
            return out | {"esito": "tls invalido", "dettaglio": f"home: {err}"[:300]}
        if err in ("HTTP 429", "HTTP 509"):
            return out | {"esito": "limite di traffico", "dettaglio": f"home: {err} anche dopo l'attesa"}
        if err.startswith("HTTP 4"):
            return out | {"esito": "url non valido", "dettaglio": f"home: {err}"}
        if err.startswith("HTTP 5"):
            return out | {"esito": "irraggiungibile", "dettaglio": f"home: errore del server ({err})"}
        return out | {"esito": "irraggiungibile", "dettaglio": f"home: {tipo or err}"[:300]}
    rete = m.get("rete") or {}
    dns = rete.get("dns") or {}
    if not dns.get("sistema", {}).get("a") and not dns.get("sistema", {}).get("aaaa"):
        return out | {"esito": "irraggiungibile", "dettaglio": f"DNS: {dns.get('esito', '?')}"}
    if rete.get("tcp") and not any(x.get("ok") for x in rete["tcp"].values()):
        e = "; ".join(sorted({re.sub(r"\[Errno \d+\] ", "", x.get("errore", "")) for x in rete["tcp"].values()}))
        return out | {"esito": "irraggiungibile", "dettaglio": f"TCP: {e}"[:300]}
    tls = (rete.get("tls") or {}).get("tipo", "valido")
    if m.get("tls_finale"):  # certificato non valido sull'host finale dopo un redirect
        tls = m["tls_finale"].get("tipo") or "certificato non valido dopo il redirect"
        tls = tls if tls != "valido" else "errore TLS dopo il redirect"
    if tls != "valido":
        out["segnali"].append("tls")
    i = m.get("identita") or {}
    bot = i.get("bot-ripetuto") or i.get("bot")
    bua = i.get("browser-ua-lento") or i.get("browser-ua")
    pw, uc = i.get("playwright"), i.get("chrome-uc")
    a = {"bot": _acc(bot), "browser-ua": _acc(bua), "playwright": _acc(pw), "chrome-uc": _acc(uc)}
    out["accettati"] = {k: x for k, x in a.items() if x is not None}
    if uc:
        out["via_browser_normale"] = "accessibile" if a["chrome-uc"] else ("CAPTCHA" if "CAPTCHA" in (uc.get("firme") or []) else "bloccato")
    firme = sorted({f for r in (bot, bua, pw, uc) if r for f in (r.get("firme") or [])})
    stati = [r.get("status") for r in (bot, bua, pw, uc) if r]
    if firme:
        out["firme"] = firme
    # 1. nessun client HTTP accettato
    if not a["bot"] and not a["browser-ua"]:
        http_tls = all(re.search(r"SSL|TLS|certificate|dh key", (r or {}).get("errore") or "", re.I) for r in (bot, bua))
        if http_tls and (a["playwright"] or a["chrome-uc"]):
            return out | {"esito": "tls invalido", "dettaglio": f"{tls}: i client HTTP falliscono la negoziazione TLS, i browser accedono"}
        if a["playwright"]:
            out["segnali"].append("waf")
            return out | {"esito": "bloccato da WAF/anti-bot", "meccanismo": "solo browser reale (i client HTTP sono respinti)",
                          "dettaglio": f"bot {_s(bot)}, UA browser {_s(bua)}, Chromium headless {_s(pw)}"}
        if a["chrome-uc"]:
            out["segnali"].append("waf")
            return out | {"esito": "bloccato da WAF/anti-bot", "meccanismo": "solo browser normale (anche il browser headless è respinto)",
                          "dettaglio": f"bot {_s(bot)}, UA browser {_s(bua)}, headless {_s(pw)}, Chrome reale {_s(uc)}"}
        if any(s in (429, 509) for s in stati):
            return out | {"esito": "limite di traffico", "dettaglio": f"HTTP {', '.join(str(s) for s in sorted(set(x for x in stati if x)))} anche dopo l'attesa"}
        if all(s is None for s in stati):
            tipo = _rete(bua) or _rete(bot)
            if tipo == "TLS" or (tls != "valido" and not stati):
                return out | {"esito": "tls invalido", "dettaglio": f"{tls}; nessun client riceve risposta"}
            if tipo == "timeout" and any(x.get("ok") for x in (rete.get("tcp") or {}).values()):
                return out | {"esito": "irraggiungibile", "meccanismo": "TCP accettato, nessuna risposta HTTP",
                              "dettaglio": "connessione TCP accettata ma nessuna risposta HTTP entro 60 s: possibile blocco dell'IP del "
                                           "datacenter (da verificare da IP residenziale)"}
            return out | {"esito": "irraggiungibile", "dettaglio": f"{tipo}: {(bua or {}).get('errore', '')}"[:300]}
        if firme:
            out["segnali"].append("waf")
            return out | {"esito": "bloccato da WAF/anti-bot", "meccanismo": "pagina di blocco riconosciuta, nessun client accettato",
                          "dettaglio": "; ".join(firme)}
        if any(s in (404, 410) for s in stati if s) and all((s or 0) < 500 for s in stati):
            return out | {"esito": "url non valido", "dettaglio": f"HTTP {_s(bua)}"}
        if all((s or 0) >= 500 for s in stati):
            return out | {"esito": "irraggiungibile", "dettaglio": f"errore del server a tutti i client (HTTP {_s(bua)})"}
        return out | {"esito": "accesso negato a tutti i client", "dettaglio": f"bot {_s(bot)}, UA browser {_s(bua)}, headless {_s(pw)}, Chrome reale {_s(uc)}"}
    # 2. il bot dichiarato è respinto, il browser no
    if not a["bot"] and a["browser-ua"]:
        if bot.get("status") in (429, 503, 509):
            out["segnali"].append("limite-bot")  # limite di traffico o servizio occupato: non è un filtro per identità
        elif bot.get("status"):
            out["segnali"].append("waf")
            return out | {"esito": "bloccato da WAF/anti-bot", "meccanismo": "per User-Agent (bot dichiarato respinto due volte)",
                          "dettaglio": f"bot {_s(i.get('bot'))} e {_s(i.get('bot-ripetuto'))}, UA browser {_s(bua)}"}
        else:
            out["segnali"].append("rete-bot")  # errore di rete solo sul bot: non è un rifiuto
    rb = m.get("robots") or {}
    if rb.get("blocchi"):
        out["segnali"].append("robots")
        return out | {"esito": "bloccato da robots.txt",
                      "dettaglio": "; ".join(f"{b['agente']} {b['percorso']} <- {b['regola']}" for b in rb["blocchi"][:4])}
    if m.get("noindex"):
        out["segnali"].append("noindex")
        return out | {"esito": "noindex", "dettaglio": m["noindex"][0][:200]}
    if tls != "valido":
        return out | {"esito": "tls invalido", "dettaglio": tls}
    return out | {"esito": "accessibile", "dettaglio": ""}


def _s(r: dict | None) -> str:
    if not r:
        return "-"
    return str(r["status"]) if r.get("status") else (_rete(r) or "errore")
