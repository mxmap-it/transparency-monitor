"""Misura per ente con log completi (metodo 1.2.0): la stessa sonda serve alla diagnosi della beta e al giro.

Per ogni ente, con un solo osservatore e in sequenza (>= HOST_INTERVAL secondi fra due richieste allo stesso host):
  1. DNS: resolver di sistema (A/AAAA) e due resolver pubblici (1.1.1.1, 9.9.9.9) con codice di risposta;
  2. TCP verso IPv4 e IPv6 (porta dello schema), con tempi ed errno;
  3. TLS: con SNI e verifica; senza verifica; senza SNI; con SECLEVEL=0 (chiavi DH corte): si distingue il tipo di errore;
  4. HTTP con curl (log -v completo nell'archivio): bot dichiarato e UA da browser con l'URL del progetto, IPv4;
  5. home dell'ente (sito IndicePA) e individuazione della sezione AT (trova.link_at, rimandi, DOM renderizzato);
  6. browser reale: Chromium headless di Playwright e, se richiesto, Chrome reale con undetected-chromedriver
     (via «browser normale», registrata a parte).
Nessun CAPTCHA risolto, nessuna rotazione di IP o proxy, nessun login. Il progresso è un file JSON per ente.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

from visibilita_pa.core import netguard
from visibilita_pa.core.common import HOST_INTERVAL, UA_BOT, UA_BROWSER, now_utc, store_blob
from visibilita_pa.core.probes import basic as sonda, locate as trova

VERSIONE = "1.2.1"
TIMEOUT_CONNESSIONE = 15
TIMEOUT_TOTALE = 60


class Passo:
    """Rispetta il ritmo per host dentro la misura di un ente (gli enti dello stesso host sono in serie)."""

    def __init__(self, intervallo: float = HOST_INTERVAL):
        self.intervallo, self.ultimo = intervallo, {}

    def __call__(self, url: str):
        h = (urlsplit(url).hostname or "").lower()
        att = self.ultimo.get(h, 0) + self.intervallo - time.monotonic()
        if att > 0:
            time.sleep(att)
        self.ultimo[h] = time.monotonic()


# --- rete ----------------------------------------------------------------------------------------

def dns_completo(host: str) -> dict:
    out = {"host": host, "sistema": {"a": [], "aaaa": [], "errore": ""}, "pubblici": {}}
    for fam, k in ((socket.AF_INET, "a"), (socket.AF_INET6, "aaaa")):
        try:
            out["sistema"][k] = sorted({x[4][0] for x in socket.getaddrinfo(host, 443, fam, socket.SOCK_STREAM)})
        except socket.gaierror as e:
            out["sistema"]["errore"] += f"{k}: {e.strerror or e} ({e.errno}); "
    try:
        import dns.resolver
        for ns in ("1.1.1.1", "9.9.9.9"):
            r = dns.resolver.Resolver(configure=False)
            r.nameservers, r.lifetime = [ns], 8
            esito = {}
            for tipo in ("A", "AAAA", "CNAME"):
                try:
                    esito[tipo] = sorted(str(x) for x in r.resolve(host, tipo))
                except dns.resolver.NXDOMAIN:
                    esito["rcode"] = "NXDOMAIN"
                    break
                except dns.resolver.NoAnswer:
                    esito[tipo] = []
                except dns.resolver.NoNameservers as e:
                    esito["rcode"] = "SERVFAIL"
                    esito["errore"] = str(e)[:300]
                    break
                except Exception as e:  # noqa: BLE001
                    esito["errore"] = f"{type(e).__name__}: {e}"[:300]
            esito.setdefault("rcode", "NOERROR" if (esito.get("A") or esito.get("AAAA") or esito.get("CNAME")) else esito.get("rcode", "?"))
            out["pubblici"][ns] = esito
    except ImportError:
        out["pubblici"] = {"errore": "dnspython non installato"}
    s = out["sistema"]
    pub = [v for v in out["pubblici"].values() if isinstance(v, dict)]
    if s["a"] or s["aaaa"]:
        out["esito"] = "risolve"
    elif pub and all(v.get("rcode") == "NXDOMAIN" for v in pub):
        out["esito"] = "inesistente (NXDOMAIN)"
    elif any(v.get("A") or v.get("AAAA") for v in pub):
        out["esito"] = "solo i resolver pubblici rispondono"
    else:
        out["esito"] = "nessuna risposta (SERVFAIL o timeout)"
    return out


def tcp(indirizzi: list[str], porta: int) -> dict:
    out = {}
    for ip in indirizzi[:2]:
        fam = socket.AF_INET6 if ":" in ip else socket.AF_INET
        t0 = time.monotonic()
        s = socket.socket(fam, socket.SOCK_STREAM)
        s.settimeout(TIMEOUT_CONNESSIONE)
        try:
            s.connect((ip, porta))
            out[ip] = {"ok": True, "ms": round((time.monotonic() - t0) * 1000)}
        except OSError as e:
            out[ip] = {"ok": False, "ms": round((time.monotonic() - t0) * 1000), "errore": f"{type(e).__name__}: {e}"}
        finally:
            s.close()
    return out


def _tls_una(host: str, porta: int, sni: bool, verifica: bool, seclevel0: bool = False) -> dict:
    ctx = ssl.create_default_context()
    if not verifica:
        ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
    if seclevel0:
        ctx.set_ciphers("DEFAULT:@SECLEVEL=0")
        ctx.minimum_version = ssl.TLSVersion.TLSv1
    t0 = time.monotonic()
    try:
        with socket.create_connection((host, porta), timeout=TIMEOUT_CONNESSIONE) as s, \
                ctx.wrap_socket(s, server_hostname=host if sni else None) as ss:
            der = ss.getpeercert(binary_form=True)
            c = ss.getpeercert() if verifica else {}
            return {"ok": True, "versione": ss.version(), "sha256_cert": hashlib.sha256(der).hexdigest() if der else "",
                    "emittente": " / ".join(v for k, v in (x[0] for x in c.get("issuer", [])) if k in ("organizationName", "commonName")),
                    "scadenza": c.get("notAfter", ""), "ms": round((time.monotonic() - t0) * 1000)}
    except ssl.SSLCertVerificationError as e:
        return {"ok": False, "errore": f"verifica: {e.verify_message} ({e.verify_code})", "ms": round((time.monotonic() - t0) * 1000)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "errore": f"{type(e).__name__}: {e}", "ms": round((time.monotonic() - t0) * 1000)}


def tls_completo(host: str, porta: int = 443) -> dict:
    out = {"sni_verifica": _tls_una(host, porta, True, True)}
    if not out["sni_verifica"]["ok"]:
        out["sni_senza_verifica"] = _tls_una(host, porta, True, False)
        out["senza_sni"] = _tls_una(host, porta, False, False)
        if not out["sni_senza_verifica"]["ok"]:
            out["seclevel0"] = _tls_una(host, porta, True, False, seclevel0=True)
    e = out["sni_verifica"].get("errore", "")
    out["tipo"] = ("valido" if out["sni_verifica"]["ok"] else
                   "catena incompleta o CA sconosciuta" if "unable to get local issuer" in e else
                   "certificato scaduto" if "expired" in e else
                   "nome non corrispondente" if "mismatch" in e or "match" in e else
                   "autofirmato" if "self" in e else
                   "solo crittografia obsoleta (DH corto/TLS vecchio)" if out.get("seclevel0", {}).get("ok") else
                   "richiede SNI diverso" if out.get("senza_sni", {}).get("ok") and not out.get("sni_senza_verifica", {}).get("ok") else
                   "nessun TLS sulla porta" if "WRONG_VERSION" in e.upper() else
                   "connessione assente" if re.search(r"timed out|refused|unreachable|reset", e, re.I) else "altro")
    return out


# --- HTTP con curl, log completo ------------------------------------------------------------------

ip_non_pubblico = netguard.ip_non_pubblico


def curl(url: str, ua: str, famiglia: int | None = 4, verifica: bool = True, extra_args: tuple = (),
         cacert: str | None = None, solo_pubblici: bool = True) -> dict:
    """extra_args: e.g. an origin's curl_args (("--proxy", "socks5h://127.0.0.1:1080") for residential).

    Catena TLS incompleta (decisions/tls-incomplete-chain-2026-12-01.md): se la verifica fallisce perché manca
    l'intermedio (rc 60) e l'intermedio si ottiene via AIA (core/tls_aia.py), la richiesta si ripete con le radici di
    sistema più l'intermedio (verifica completa) e il risultato porta `tls_incomplete_chain`. Altrimenti il
    risultato porta il sottotipo del difetto (`tls_subtype`, `tls_verify_code`).

    solo_pubblici: se un redirect del sito finisce su un indirizzo non pubblico la risposta si scarta e non si archivia
    nulla (errore «non_public_target»). Vale sempre, anche con il proxy di casa (core/netguard.py)."""
    exe = shutil.which("curl")
    if not exe:
        return {"errore": "curl non installato"}
    arg = [exe, *extra_args, *netguard.PROTO_ARGS, "-sS", "-L", "--max-redirs", "10",
           "-m", str(TIMEOUT_TOTALE), "--connect-timeout", str(TIMEOUT_CONNESSIONE),
           "-v", "--compressed", "-A", ua, "-H", "Accept: text/html,application/xhtml+xml,*/*;q=0.8",
           "-H", "Accept-Language: it-IT,it;q=0.9", "-o", "-", "-w",
           "\n@@CURL@@%{json}"]
    if famiglia:
        arg.insert(1, f"-{famiglia}")
    if not verifica:
        arg.insert(1, "-k")
    if cacert:
        arg[1:1] = ["--cacert", cacert]
    t0 = time.monotonic()
    try:
        p = subprocess.run(arg + [url], capture_output=True, timeout=TIMEOUT_TOTALE + 20)
    except subprocess.TimeoutExpired:
        return {"url": url, "status": None, "errore": "timeout del processo curl", "secondi": round(time.monotonic() - t0, 1)}
    corpo, _, meta = p.stdout.rpartition(b"\n@@CURL@@")
    try:
        m = json.loads(meta.decode("utf-8", "replace"))
    except ValueError:
        m = {}
    if solo_pubblici and netguard.risposta_interna(m.get("remote_ip", ""), m.get("url_effective", ""), extra_args):
        return {"url": url, "ua": ua, "famiglia": famiglia, "verifica": verifica, "status": None, "intest": {}, "firme": [],
                "noindex": [], "titolo": "", "sha256_corpo": "", "traccia_sha256": "",
                "finale": m.get("url_effective", ""), "ip": m.get("remote_ip", ""),
                "redirect": m.get("num_redirects", 0), "byte": 0, "codice_curl": p.returncode,
                "errore": netguard.NON_PUBLIC, "_html": ""}
    traccia = p.stderr.decode("utf-8", "replace")
    status = m.get("http_code") or None
    d = {"url": url, "ua": ua, "famiglia": famiglia, "verifica": verifica, "status": status,
         "finale": m.get("url_effective", ""), "redirect": m.get("num_redirects", 0), "ip": m.get("remote_ip", ""),
         "http": m.get("http_version", ""), "secondi": m.get("time_total"), "connect": m.get("time_connect"),
         "tls_ms": m.get("time_appconnect"), "byte": len(corpo), "codice_curl": p.returncode,
         "errore": (m.get("errormsg") or "") if p.returncode else "", "sha256_corpo": hashlib.sha256(corpo).hexdigest() if corpo else ""}
    testo = corpo.decode("utf-8", "replace")
    intest = _ultime_intestazioni(traccia)
    d["intest"] = {k: v for k, v in intest.items() if k.lower() in (
        "server", "content-type", "x-robots-tag", "cf-ray", "cf-mitigated", "x-powered-by", "x-generator", "location",
        "retry-after", "x-iinfo", "x-cdn", "set-cookie", "via", "x-cache", "akamai-grn", "last-modified")}
    d["firme"] = sonda.firme(status, intest, testo) if status else []
    d["noindex"] = sonda.noindex(intest, testo) if status and status < 400 else []
    d["titolo"] = (re.search(r"<title[^>]*>(.*?)</title>", testo, re.I | re.S) or [None, ""])[1].strip()[:160]
    d["traccia_sha256"] = store_blob((traccia + "\n\n@@CORPO@@\n").encode() + corpo[:3_000_000])
    d["_html"] = testo
    if verifica and not cacert and p.returncode in CURL_TLS_RC:
        d.update(tls_retry(url, d, lambda bundle: curl(url, ua, famiglia, True, extra_args, bundle, solo_pubblici)))
    return d


CURL_TLS_RC = {35, 51, 53, 54, 58, 59, 60, 64, 66, 77, 80, 82, 83, 90, 91}


def tls_retry(url: str, d: dict, refetch) -> dict:
    """Diagnosi TLS dell'host dopo un errore di verifica; con catena incompleta completabile via AIA ripete la
    richiesta con il pacchetto (verifica completa) e restituisce il nuovo risultato con `tls_incomplete_chain`."""
    from urllib.parse import urlsplit
    from visibilita_pa.core import tls_aia
    host = (urlsplit(url).hostname or "").lower()
    diag = tls_aia.diagnose(host)
    extra = {"tls_subtype": diag["subtype"], "tls_verify_code": diag["verify_code"]}
    if diag["subtype"] == tls_aia.INCOMPLETE and tls_aia.missing_issuer_error(d.get("codice_curl"), d.get("errore")):
        time.sleep(tls_aia.PACE)
        r = refetch(str(tls_aia.bundle()))
        if not r.get("codice_curl") or r.get("codice_curl") not in CURL_TLS_RC:
            return {**r, **extra, "tls_incomplete_chain": True, "tls_aia_sha256": diag["aia_sha256"]}
    return extra


def _ultime_intestazioni(traccia: str) -> dict:
    out: dict = {}
    for riga in traccia.splitlines():
        if riga.startswith("< HTTP/"):
            out = {}
        elif riga.startswith("< ") and ": " in riga:
            k, v = riga[2:].split(": ", 1)
            out[k.strip()] = v.strip()
    return out


def accettato(r: dict) -> bool:
    return bool(r) and bool(r.get("status")) and 200 <= r["status"] < 300 and not r.get("firme")


# --- browser --------------------------------------------------------------------------------------

def browser_playwright(pw, url: str, ua: str | None = None, ricerca: bool = False, proxy: str | None = None) -> dict:
    """proxy: e.g. "socks5://127.0.0.1:1080" to exit from the residential tunnel (DNS goes through it)."""
    t0 = time.monotonic()
    br = pw.chromium.launch(headless=True, proxy={"server": proxy}) if proxy else pw.chromium.launch(headless=True)
    ctx = br.new_context(locale="it-IT", user_agent=ua) if ua else br.new_context(locale="it-IT")
    d = {"client": f"playwright-chromium/{br.version} headless", "url": url}
    try:
        pg = ctx.new_page()
        d["ua"] = pg.evaluate("navigator.userAgent")
        resp = pg.goto(url, timeout=45000, wait_until="domcontentloaded")
        from visibilita_pa.core.common import CHALLENGE_WAIT_MS
        pg.wait_for_timeout(CHALLENGE_WAIT_MS or 6000)
        netguard.verifica_pagina(pg)
        html = pg.content()
        d |= {"status": resp.status if resp else None, "finale": pg.url, "titolo": pg.title()[:160],
              "byte": len(html), "sha256_corpo": hashlib.sha256(html.encode()).hexdigest(), "errore": "",
              "firme": sonda.firme(resp.status if resp else 0, resp.all_headers() if resp else {}, html)}
        d["impronta"] = impronta(html)
        if ricerca:
            d["ricerca"] = pg.evaluate(trova.JS_RICERCA)
        d["_html"] = html
        if not accettato(d):
            d["corpo_sha256"] = store_blob(html.encode())
    except Exception as e:  # noqa: BLE001
        d |= {"status": None, "errore": f"{type(e).__name__}: {e}"[:1000]}
    finally:
        ctx.close()
        br.close()
    d["secondi"] = round(time.monotonic() - t0, 1)
    return d


_UC: dict = {}
_UC_LK = __import__("threading").Lock()


def chromedriver_per_filo() -> str:
    """chromedriver della versione del Chrome installato, scaricato una volta (utente normale, senza sudo) e copiato
    per ogni filo: undetected-chromedriver modifica il binario e due processi non devono farlo sullo stesso file."""
    import threading
    import undetected_chromedriver as uc
    from visibilita_pa.core.common import ROOT
    with _UC_LK:
        if "base" not in _UC:
            p = uc.Patcher(version_main=chrome_reale_versione() or 0)
            p.auto()
            _UC["base"] = p.executable_path
    dest = ROOT / "lavoro" / "chromedriver" / f"chromedriver-{os.getpid()}-{threading.get_ident()}"
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(_UC["base"], dest)
    return str(dest)


def chrome_reale_versione() -> int:
    exe = shutil.which("google-chrome") or shutil.which("google-chrome-stable") or shutil.which("chrome")
    if not exe:
        return 0
    m = re.search(r"(\d+)\.", subprocess.run([exe, "--version"], capture_output=True, text=True).stdout)
    return int(m.group(1)) if m else 0


def browser_uc(url: str, suffisso_ua: str, ricerca: bool = False) -> dict:
    """Chrome reale (installato sul sistema) pilotato da undetected-chromedriver, con finestra (sul server: xvfb-run).
    L'UA è quello standard di Chrome più il suffisso del progetto; navigator.webdriver resta falso (è lo scopo del
    plugin). Nessun CAPTCHA risolto: se compare, si registra e basta."""
    import undetected_chromedriver as uc
    t0 = time.monotonic()
    d = {"url": url, "client": ""}
    drv = None
    try:
        o = uc.ChromeOptions()
        o.add_argument("--lang=it-IT")
        o.add_argument("--no-first-run")
        o.add_argument("--disable-dev-shm-usage")
        drv = uc.Chrome(options=o, headless=False, version_main=chrome_reale_versione() or None, use_subprocess=True,
                        driver_executable_path=chromedriver_per_filo())
        drv.set_page_load_timeout(45)
        ua = drv.execute_script("return navigator.userAgent")
        if suffisso_ua:
            drv.execute_cdp_cmd("Network.setUserAgentOverride", {"userAgent": f"{ua} {suffisso_ua}", "acceptLanguage": "it-IT,it"})
        d["client"] = f"chrome/{drv.capabilities.get('browserVersion')} undetected-chromedriver/{uc.__version__}"
        d["ua"] = drv.execute_script("return navigator.userAgent")
        d["webdriver"] = drv.execute_script("return navigator.webdriver")
        drv.get(url)
        time.sleep(6)
        if netguard.url_interno(drv.current_url):
            raise netguard.NonPublicTarget(drv.current_url)
        html = drv.page_source
        # lo stato HTTP non è esposto da WebDriver: si legge dal Performance API (se il sito lo consente)
        st = drv.execute_script("try{return performance.getEntriesByType('navigation')[0].responseStatus||null}catch(e){return null}")
        d |= {"status": st, "finale": drv.current_url, "titolo": (drv.title or "")[:160], "byte": len(html), "errore": "",
              "firme": sonda.firme(st or 200, {}, html), "impronta": impronta(html)}
        if ricerca:
            d["ricerca"] = drv.execute_script("return (" + trova.JS_RICERCA + ")()")
        d["_html"] = html
        if not accettato(d) or blocco_nel_titolo(d):
            d["corpo_sha256"] = store_blob(html.encode())
    except Exception as e:  # noqa: BLE001
        d |= {"status": None, "errore": f"{type(e).__name__}: {e}"[:1000]}
    finally:
        if drv:
            try:
                drv.quit()
            except Exception:  # noqa: BLE001
                pass
    d["secondi"] = round(time.monotonic() - t0, 1)
    return d


RX_TITOLO_BLOCCO = re.compile(r"access denied|accesso negato|forbidden|403|request rejected|attention required|"
                              r"just a moment|blocked|bloccat|not acceptable|errore 50\d|service unavailable", re.I)


def blocco_nel_titolo(d: dict) -> bool:
    return bool(RX_TITOLO_BLOCCO.search(d.get("titolo") or "")) and (d.get("byte") or 0) < 30000


def impronta(html: str) -> str:
    """Impronta del contenuto per riconoscere la stessa sezione sotto indirizzi diversi: titolo + testo dei link."""
    p = trova.analizza(html)
    tit = (re.search(r"<title[^>]*>(.*?)</title>", html or "", re.I | re.S) or [None, ""])[1].strip().lower()
    voci = sorted({l["testo"].lower() for l in p.link if 3 < len(l["testo"]) < 80})[:200]
    return hashlib.sha256((tit + "\n" + "\n".join(voci)).encode()).hexdigest()[:16] if voci else ""


def senza_html(d):
    if isinstance(d, dict):
        return {k: senza_html(v) for k, v in d.items() if k != "_html"}
    if isinstance(d, list):
        return [senza_html(x) for x in d]
    return d
