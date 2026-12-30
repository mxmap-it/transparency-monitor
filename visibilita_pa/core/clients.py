"""Client ladder (METODO «at-map-0.1» §blocchi attivi, PROBING-METHOD §3, ROADMAP-AT A3).

One resource, one origin, clients in escalation until one is accepted:

    bot            curl, UA_BOT (declared project crawler)
    browser_ua     curl, UA_BROWSER (browser User-Agent string, same TCP/TLS fingerprint as curl)
    browser_headless  Playwright Chromium headless (real browser engine, JS executed)
    browser_real   system Chrome via undetected-chromedriver (only where installed; server: xvfb-run)

The ladder stops at the first accepted answer: every extra step is only run on resources that reject the
previous client, so the ordinary cost stays one request. The verdict (`classify`) reads the whole ladder:
WHO gets through tells WHAT blocks — the User-Agent, the client engine (challenge), or the origin IP.
Honest identities only (no Googlebot/AI impersonation), no CAPTCHA solved, no login, Pacer rhythm.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from visibilita_pa.core import netguard
from visibilita_pa.core.common import UA_BOT, UA_BROWSER
from visibilita_pa.core.probes import checks

LADDER = ("bot", "browser_ua", "browser_headless", "browser_real")

# rejection kind of one attempt -> what the next rung can still change
KINDS = ("ok", "network", "tls", "login", "rate", "captcha", "waf", "http_error")

RX_TLS_ERROR = re.compile(r"SSL|TLS|certificat", re.I)


def kind(a: dict) -> str:
    """Rejection kind of one normalized attempt (pure)."""
    status, firme = a.get("status"), a.get("firme") or []
    if a.get("errore") and not status:
        # TLS failures are CLIENT-dependent (curl does not chase an incomplete chain via AIA,
        # a browser does), so they escalate to the browser rung instead of stopping as network
        return "tls" if RX_TLS_ERROR.search(a["errore"]) else "network"
    if status in (401, 407):
        return "login"
    if status in (429, 509):
        return "rate"
    if any("CAPTCHA" in f for f in firme):
        return "captcha"
    if firme or status == 403 or a.get("block_title"):
        return "waf"
    if (status or 0) >= 400:
        return "http_error"
    return "ok" if status else "network"


def accepted(a: dict) -> bool:
    return kind(a) == "ok" and checks.accettato(a) and not a.get("block_title")


def normalize(client: str, r: dict) -> dict:
    """`traccia_sha256` (at-map-0.4, W1-2): la traccia archiviata del tentativo, passata con la chiave ereditata del
    risultato di `checks.curl` come gli altri campi del tentativo (curl: richieste, redirect, header e corpo;
    Playwright: `corpo_sha256`, il corpo archiviato quando la pagina è respinta). Nei dati nuovi (`traces`, mappa,
    ricontrollo) si chiama `trace_sha256`. Campo in più: `kind` e `accepted` non cambiano."""
    a = {"client": client, "status": r.get("status"), "firme": r.get("firme") or [],
         "errore": (r.get("errore") or "")[:300], "titolo": r.get("titolo") or "",
         "finale": r.get("finale") or "", "byte": r.get("byte") or 0,
         "sha256_corpo": r.get("sha256_corpo") or "", "secondi": r.get("secondi"),
         "traccia_sha256": r.get("traccia_sha256") or r.get("corpo_sha256") or "",
         "block_title": checks.blocco_nel_titolo(r), "_html": r.get("_html", "")}
    a["kind"] = kind(a)
    a["accepted"] = accepted(a)
    return a


def attempt(client: str, url: str, pw=None, origin=None) -> dict:
    """One rung, normalized. pw: Playwright handle for browser_headless (required there).
    origin: a core.origins.Origin; None = direct (server). curl rungs take origin.curl_args,
    the headless rung takes origins.proxy_url(origin); browser_real ignores it (the real-Chrome
    tier runs from the desktop, already on its own line — PROBING-METHOD §2)."""
    curl_extra = tuple(getattr(origin, "curl_args", ()) or ())
    if client == "bot":
        return normalize(client, checks.curl(url, UA_BOT, extra_args=curl_extra))
    if client == "browser_ua":
        return normalize(client, checks.curl(url, UA_BROWSER, extra_args=curl_extra))
    if client == "browser_headless":
        if pw is None:
            return normalize(client, {"status": None, "errore": "playwright handle missing"})
        proxy = None
        if origin is not None:
            from visibilita_pa.core import origins as _origins
            proxy = _origins.proxy_url(origin)
        return normalize(client, checks.browser_playwright(pw, url, proxy=proxy))
    if client == "browser_real":
        try:
            return normalize(client, checks.browser_uc(url, UA_BOT.split(" ", 1)[-1]))
        except Exception as e:  # noqa: BLE001  (uc not installed / no display)
            return normalize(client, {"status": None, "errore": f"{type(e).__name__}: {e}"[:300]})
    raise ValueError(client)


def run_ladder(url: str, pacer, pw=None, clients=LADDER[:3], first: dict | None = None,
               origin=None) -> list[dict]:
    """Attempts in order until one is accepted. `first` is an already-normalized attempt for clients[0]
    (e.g. the bot fetch the caller already paid for); network errors do not escalate past one browser rung:
    the failure does not depend on the client."""
    host = urlsplit(url).hostname or ""
    attempts: list[dict] = [first] if first else []
    for client in clients[len(attempts):]:
        if attempts and attempts[-1]["accepted"]:
            break
        if attempts and attempts[-1]["kind"] == "network" and len(attempts) >= 2:
            break
        with pacer(host):
            attempts.append(attempt(client, url, pw, origin=origin))
    return attempts


def classify(attempts: list[dict]) -> str:
    """Active-block verdict code (at-map-0.1 vocabulary) from a ladder; '' = no active block (pure).
    The verdict is per origin: blocked_waf_ip stays a candidate until seen from a second origin."""
    if not attempts:
        return ""
    ok_at = next((a["client"] for a in attempts if a["accepted"]), None)
    if ok_at == attempts[0]["client"]:
        return ""
    if ok_at == "browser_ua":
        return "blocked_waf_ua"
    if ok_at in ("browser_headless", "browser_real"):
        # only-TLS rejections before the browser: no active block — the entity's chain is
        # incomplete (publication defect tls_chain_incomplete), the browser repairs it via AIA
        if all(a["kind"] == "tls" for a in attempts if not a["accepted"]):
            return ""
        return "blocked_challenge"
    kinds = {a["kind"] for a in attempts}
    for k, v in (("captcha", "blocked_challenge"), ("login", "login_required"), ("rate", "rate_limited")):
        if k in kinds:
            return v
    if kinds == {"network"}:
        return "unreachable"
    if kinds <= {"tls", "network"}:
        return "tls_error"
    if "waf" in kinds:
        return "blocked_waf_ip"
    return "not_decidable"


def summary(attempts: list[dict]) -> dict:
    """Compact, serializable trace of the ladder for the resource document."""
    return {"clients": [{k: a[k] for k in ("client", "status", "kind", "accepted", "firme", "titolo")}
                        for a in attempts],
            "accepted_by": next((a["client"] for a in attempts if a["accepted"]), ""),
            "active_block": classify(attempts),
            "tls_chain_incomplete": any(a["kind"] == "tls" for a in attempts)
                                    and any(a["accepted"] for a in attempts)}


# --- firme lette solo sulle risposte respinte (at-map-0.4, W1-2, gap AT-18) -----------------------------------
# `kind`/`accepted` qui sopra contano ogni firma WAF anche su una pagina servita (200 con l'header `x-iinfo` di
# Imperva, lo script `challenge-platform` che Cloudflare inietta nelle pagine normali, un riferimento a Radware):
# la pagina passa, ma risulta «waf» e la scala sale fino a un falso `blocked_waf_ip`. Restano invariate finché la
# controprova residenziale le usa (fino al suo `.finished`); la mappa AT dalla 0.4 usa queste funzioni nuove.
# Una risposta è SERVITA se ha status 2xx/3xx, nessun titolo di blocco con corpo piccolo e nessuna firma di sfida
# (CAPTCHA o JS-challenge generica, che `sonda.firme` toglie già dalle pagine grandi): lì le firme non contano.

CHALLENGE_SIGNATURES = ("CAPTCHA", "JS-challenge generica")
JUDGE = "served-0.1"


def served(a: dict) -> bool:
    """Vero se la risposta è una pagina servita: le firme WAF che porta non sono un rifiuto (pura)."""
    status = a.get("status") or 0
    if not (200 <= status < 400):
        return False
    if a.get("block_title") or checks.blocco_nel_titolo(a):
        return False
    return not any(f in CHALLENGE_SIGNATURES for f in (a.get("firme") or []))


def kind_served(a: dict) -> str:
    """Come `kind`, ma le firme contano solo sulle risposte respinte (pura)."""
    return "ok" if served(a) else kind(a)


def judge_served(a: dict) -> dict:
    """Copia del tentativo normalizzato con `kind` e `accepted` ricalcolati da `kind_served` (`judge` = versione)."""
    b = dict(a)
    b["kind"] = kind_served(b)
    status = b.get("status") or 0
    b["accepted"] = b["kind"] == "ok" and 200 <= status < 300 and not b.get("block_title")
    b["judge"] = JUDGE
    return b


def run_ladder_served(url: str, pacer, pw=None, clients=LADDER[:3], first: dict | None = None,
                      origin=None, attempt_fn=None) -> list[dict]:
    """Come `run_ladder`, con ogni tentativo giudicato da `judge_served`: si ferma alla prima pagina servita.
    `classify` e `summary` si applicano al risultato senza cambiamenti. `attempt_fn` serve ai test."""
    host = urlsplit(url).hostname or ""
    do = attempt_fn or attempt
    attempts: list[dict] = [judge_served(first)] if first else []
    for client in clients[len(attempts):]:
        if attempts and attempts[-1]["accepted"]:
            break
        if attempts and attempts[-1]["kind"] == "network" and len(attempts) >= 2:
            break
        with pacer(host):
            attempts.append(judge_served(do(client, url, pw, origin=origin)))
    return attempts


def traces(attempts: list[dict]) -> list[dict]:
    """Prove dei gradini: client, status, sha256 della traccia archiviata e del corpo (per l'indice delle prove)."""
    return [{"client": a.get("client", ""), "status": a.get("status"),
             "trace_sha256": a.get("traccia_sha256") or "", "body_sha256": a.get("sha256_corpo") or ""}
            for a in attempts]


# --- discovery with the browser (route 3: rendered home, then internal search) ---------------------

RX_AT = re.compile(r"amministrazione[-_ ]?trasparente|trasparenza", re.I)


SEARCH_FIELDS = ("input[type=search]", "input[name=q]", "input[name=s]", "input[name=search]",
                 "input[name=cerca]", "input[name=ricerca]", "input[name*=search i]", "input[name*=cerca i]",
                 "input[placeholder*=cerca i]", "input[aria-label*=cerca i]")


def find_section_browser(pw, home_url: str, pacer, ignore_https: bool = False) -> dict:
    """Rendered DOM first (JS menus, full CSS), then the site's own search form queried with
    «amministrazione trasparente». Runs on every home where curl found no AT link, reachable or not
    (browser may pass a challenge; ignore_https reads through an invalid certificate, recorded as such).
    Always returns the rendered-home EVIDENCE beside any find:
    {found, url, via, note, final_url, title, bytes, trasparen_occurrences, block_title, error}."""
    from urllib.parse import urljoin

    from visibilita_pa.core.probes import checks as _checks, locate
    host = urlsplit(home_url).hostname or ""
    out = {"found": False, "url": "", "via": "", "note": "", "final_url": "", "title": "",
           "bytes": 0, "trasparen_occurrences": 0, "block_title": False, "error": "",
           "ignore_https": ignore_https}
    br = pw.chromium.launch(headless=True)
    ctx = br.new_context(locale="it-IT", ignore_https_errors=ignore_https)
    ctx.set_default_timeout(45000)
    try:
        pg = ctx.new_page()
        with pacer(host):
            pg.goto(home_url, wait_until="domcontentloaded")
        from visibilita_pa.core.common import CHALLENGE_WAIT_MS
        pg.wait_for_timeout(CHALLENGE_WAIT_MS or 4000)
        netguard.verifica_pagina(pg)
        html = pg.content()
        out |= {"final_url": pg.url, "title": pg.title()[:160], "bytes": len(html),
                "trasparen_occurrences": len(re.findall(r"trasparen", html, re.I)),
                "block_title": bool(_checks.RX_TITOLO_BLOCCO.search(pg.title() or ""))}
        link = locate.link_at(html, pg.url)
        if link:
            return out | {"found": True, "url": link["url"], "via": "home_link", "note": "rendered_dom"}
        for sel in SEARCH_FIELDS:
            loc = pg.locator(sel)
            if loc.count() and loc.first.is_visible():
                loc.first.fill("amministrazione trasparente")
                with pacer(host):
                    loc.first.press("Enter")
                try:
                    pg.wait_for_load_state("domcontentloaded", timeout=20000)
                except Exception:  # noqa: BLE001
                    pass
                pg.wait_for_timeout(3000)
                netguard.verifica_pagina(pg)
                for m in re.finditer(r'href=["\']([^"\']+)["\']', pg.content()):
                    if RX_AT.search(m.group(1)):
                        return out | {"found": True, "url": urljoin(pg.url, m.group(1)),
                                      "via": "internal_search", "note": sel}
                out["note"] = f"searched:{sel}"
                break
        return out
    except Exception as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"[:200]
        return out
    finally:
        br.close()
