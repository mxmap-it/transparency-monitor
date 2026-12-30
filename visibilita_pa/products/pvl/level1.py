"""PVL level 1 — reachability of the documenti_di_gara_link (characteristics C2-C4; ROADMAP R3.3; METODO «livello 1»).

    python -m visibilita_pa.products.pvl.level1 sample  --run R [--seed S]        # URLs to measure (sampling rule)
    python -m visibilita_pa.products.pvl.level1 measure --run R --origin server|tor [--input F.csv] [--parallel 8]
    python -m visibilita_pa.products.pvl.level1 recheck --run R --origin ...       # once a day: 3-day rule
    python -m visibilita_pa.products.pvl.level1 export  --run R [--previous P]     # outcomes + C4 stability
    python -m visibilita_pa.products.pvl.level1 status  --run R

Offline reclassification, second measures and the list for the home counter-check: products/pvl/level1_review.py.
Runner (no cron): scripts/pvl_level1.sh RUN [PREV].

One request per URL and origin (curl, honest browser User-Agent with the project URL), one thread per target IP,
>= HOST_INTERVAL seconds between requests to the same IP whatever the origin (one shared Pacer). State on disk
(SQLite in lavoro/pvl-level1/), restartable and idempotent. Classification is a pure function (`classify`).
Network outcomes become KO only after 3 different days (core/confirmation, METODO 1.3.0).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from visibilita_pa.core import confirmation as conf  # noqa: E402
from visibilita_pa.core import netguard, origins  # noqa: E402
from visibilita_pa.core import ooni  # noqa: E402
from visibilita_pa.core import scanner  # noqa: E402
from visibilita_pa.core.common import ROOT, UA_BROWSER, now_utc  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.core.probes.basic import firme as waf_signatures  # noqa: E402
from visibilita_pa.products.pvl.dedup import (INVALID, browser_form, malformed, normalise, url_id,  # noqa: E402
                                              url_model)

METHOD = "pvl-L1-0.4"  # 0.4: link scritti male (invalid_url con malformed_kind), richiesta nella forma del browser
# 0.3: catena TLS incompleta completata via AIA, sottotipi TLS
WORK = Path(os.environ.get("PVL_L1_WORK", ROOT / "lavoro" / "pvl-level1"))
TIMEOUT, CONNECT_TIMEOUT = 45, 15
MAX_BODY = 3_000_000

# outcome -> characteristic. Order of the docs: METODO § «PVL livello 1»
OUTCOMES = {
    "ok_reachable": "",
    "invalid_url": "C2", "login_required": "C2", "captcha": "C2",
    "dns_error": "C3", "connect_error": "C3", "timeout": "C3", "connection_closed": "C3", "tls_invalid": "C3",
    "http_5xx": "C3", "http_not_found": "C3", "http_4xx": "C3", "waf_blocked": "C3", "rate_limited": "C3",
    "soft_404": "C3", "empty_page": "C3", "redirect_loop": "C3", "network_other": "C3",
    "network_disagreement": "", "tool_error": "", "origin_error": "",
}
# 3-day rule (METODO 1.3.0): outcomes that depend on the network or on the origin
NETWORK_OUTCOMES = {"dns_error", "connect_error", "timeout", "connection_closed", "tls_invalid", "http_5xx", "rate_limited",
                    "network_other", "network_disagreement"}

RX_SOFT_404 = re.compile(r"\b(404|not found|pagina non trovata|pagina inesistente|non (è|e') (stata )?trovat[ao]|"
                         r"risorsa non (disponibile|trovata)|page not found|errore 404|nessun risultato|"
                         r"procedura non (trovata|disponibile)|bando non (trovato|disponibile))\b", re.I)
RX_LOGIN = re.compile(r"\b(login|accedi|accesso riservato|autenticazione|area riservata|sign in|spid|registrati)\b", re.I)
RX_PASSWORD = re.compile(r"<input[^>]+type=[\"']?password", re.I)
CURL_DNS, CURL_CONNECT, CURL_TIMEOUT, CURL_CLOSED = {6}, {7}, {28}, {52, 56}
CURL_TLS = {35, 51, 53, 54, 58, 59, 60, 64, 66, 77, 80, 82, 83, 90, 91}
CURL_REDIRECTS = {47}
CURL_ORIGIN = {5, 97}  # proxy failures: the origin, not the site (Tor exit could not connect)
# Link scritti male (pvl-L1-0.4): tipo di violazione deciso da Fabio il 2/12 (D4, decisions/pending-2026-12/d04-…), sottotipi
# in `dedup.MALFORMED_KINDS`. Etichette italiane per i dettagli degli esiti.
MALFORMED_VIOLATION = "invalid_link_malformed"
MALFORMED_LABELS = {
    "scheme_invalid": "schema diverso da http/https",
    "scheme_doubled": "schema ripetuto al posto dell'host",
    "host_invalid_chars": "caratteri non validi nell'host",
    "host_missing": "host assente, interno o senza un dominio esistente",
    "concatenated": "due indirizzi incollati",
}
# esiti HTTP che, per un link con due indirizzi incollati nel percorso, rendono il link scritto male (pvl-L1-0.4).
# Non la pagina vuota: legnaro.boxxapps.com rispondeva vuoto a novembre e poi con la pagina (controprova `recovered`)
CONCAT_FAILURES = frozenset({"http_not_found", "http_4xx", "soft_404", "redirect_loop"})
# esiti senza OONI: raggiungibile, oppure link scritto male (nessuna richiesta, o esito deciso dalla risposta HTTP)
NO_OONI_OUTCOMES = frozenset({"ok_reachable", "invalid_url"})
CURL_UNSUPPORTED = 1   # 'Protocol "x" not supported': schema non web (di norma già preso da `malformed`)
CURL_URL_REJECTED = 3  # curl rifiuta l'URL: con la forma del browser non dovrebbe più accadere
RX_META_REFRESH = re.compile(r"<meta[^>]+http-equiv=[\"']?refresh[^>]+content=[\"']?\s*\d+\s*;\s*url=([^\"'>]+)", re.I)


def is_network_outcome(outcome: str) -> bool:
    return outcome in NETWORK_OUTCOMES


# --- fetch ---------------------------------------------------------------------------------------

def fetch(url: str, origin: origins.Origin, ua: str = UA_BROWSER, verify: bool = True,
          cacert: str | None = None) -> dict:
    """One GET with curl through `origin`. Returns metadata, the <title>, signatures and the body sha256.
    TLS (pvl-L1-0.3): on a verification error the host is diagnosed (core/tls_aia.py); an incomplete chain
    that AIA completes is refetched with system roots + intermediate and marked `tls_incomplete_chain`."""
    exe = shutil.which("curl")
    if not exe:
        return {"curl_rc": -1, "error": "curl not installed"}
    # --globoff (pvl-L1-0.4): «[ ]» e «{ }» sono caratteri dell'URL, non intervalli e insiemi di curl. Senza, curl
    # rifiutava l'URL (rc=3) o ne chiedeva un altro («{x}» diventava «x», «[349-2024]» un intervallo di 1.676 URL)
    args = [exe, *netguard.PROTO_ARGS, "-sS", "-g", "-L", "--max-redirs", "10", "-m", str(TIMEOUT),
            "--connect-timeout", str(CONNECT_TIMEOUT),
            "--compressed", "-A", ua, "-H", "Accept: text/html,application/xhtml+xml,*/*;q=0.8",
            "-H", "Accept-Language: it-IT,it;q=0.9", "-D", "-", "-o", "-", "-w", "\n@@CURL@@%{json}",
            *origin.curl_args]
    if not verify:
        args.insert(1, "-k")
    if cacert:
        args[1:1] = ["--cacert", cacert]
    t0 = time.monotonic()
    try:
        p = subprocess.run(args + [url], capture_output=True, timeout=TIMEOUT + 20)
    except subprocess.TimeoutExpired:
        return {"curl_rc": 28, "error": "curl process timeout", "seconds": round(time.monotonic() - t0, 1)}
    out, _, meta = p.stdout.rpartition(b"\n@@CURL@@")
    try:
        m = json.loads(meta.decode("utf-8", "replace"))
    except ValueError:
        m = {}
    if netguard.risposta_interna(m.get("remote_ip", ""), m.get("url_effective", ""), origin.curl_args):
        return {"status": None, "final_url": m.get("url_effective", ""), "redirects": m.get("num_redirects", 0),
                "ip": m.get("remote_ip", ""), "seconds": m.get("time_total"), "curl_rc": p.returncode,
                "error": netguard.NON_PUBLIC, "content_type": "", "bytes": 0, "verify": verify, "body_sha256": "",
                "title": "", "has_password_field": False, "signatures": [], "headers": {}, "_text": ""}
    headers, body = _split_headers(out)
    body = body[:MAX_BODY]
    text = body.decode("utf-8", "replace")
    status = m.get("http_code") or None
    return {"status": status, "final_url": m.get("url_effective", ""), "redirects": m.get("num_redirects", 0),
            "ip": m.get("remote_ip", ""), "seconds": m.get("time_total"), "curl_rc": p.returncode,
            "error": (m.get("errormsg") or p.stderr.decode("utf-8", "replace").strip()[-300:]) if p.returncode else "",
            "content_type": headers.get("content-type", ""), "bytes": len(body), "verify": verify,
            "body_sha256": hashlib.sha256(body).hexdigest() if body else "",
            "title": (re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S) or [None, ""])[1].strip()[:200],
            "has_password_field": bool(RX_PASSWORD.search(text[:300_000])),
            "signatures": waf_signatures(status, headers, text) if status else [],
            "headers": {k: v for k, v in headers.items() if k in ("server", "location", "retry-after", "x-robots-tag")},
            "_text": text} | (_tls_retry(url, origin, ua, p.returncode, m, p.stderr)
                              if verify and not cacert and p.returncode in CURL_TLS else {})


def _tls_retry(url, origin, ua, rc, m, stderr) -> dict:
    from visibilita_pa.core.probes.checks import tls_retry
    first = {"codice_curl": rc, "errore": m.get("errormsg") or stderr.decode("utf-8", "replace")[-300:]}
    out = tls_retry(url, first, lambda bundle: _level1_as_checks(fetch(url, origin, ua, True, bundle)))
    tls = {k: v for k, v in out.items() if k.startswith("tls_")}
    return {**out["_level1"], **tls} if "_level1" in out else tls


def _level1_as_checks(r: dict) -> dict:
    """Adapter: tls_retry reads `codice_curl`; the refetched level1 result travels whole in `_level1`."""
    return {"codice_curl": r.get("curl_rc"), "_level1": r}


def _split_headers(out: bytes) -> tuple[dict, bytes]:
    """curl -D - writes every response header block (one per redirect) before the body: keep the last block."""
    headers: dict = {}
    rest = out
    while rest.startswith(b"HTTP/"):
        block, sep, after = rest.partition(b"\r\n\r\n")
        if not sep:
            block, sep, after = rest.partition(b"\n\n")
        headers = {}
        for line in block.decode("latin-1").splitlines()[1:]:
            k, _, v = line.partition(":")
            if k.strip():
                headers[k.strip().lower()] = v.strip()
        rest = after
    return headers, rest


# --- classification (pure) -----------------------------------------------------------------------

def invalid_link(kind: str, detail: str = "") -> dict:
    """Esito `invalid_url` (C2) di un link scritto male, con sottotipo e tipo di violazione (D4, deciso)."""
    return {"outcome": "invalid_url", "malformed_kind": kind, "violation_type": MALFORMED_VIOLATION,
            "detail": f"link scritto male: {MALFORMED_LABELS.get(kind, kind)}" + (f"; {detail}" if detail else "")}


def classify(url: str, r: dict, r_noverify: dict | None = None) -> dict:
    """Outcome of one measurement. `r_noverify` is the retry without certificate verification after a TLS error.

    pvl-L1-0.4: a link that a browser cannot even request (`dedup.malformed`) is `invalid_url` (C2) with its
    `malformed_kind`, whatever the response; a link with two addresses glued in the path is `invalid_url` only if the
    server answers with an HTTP error (`CONCAT_FAILURES`), otherwise it keeps its outcome with the signal
    `concatenated_url`."""
    kind, hard = malformed(url)
    out = {"method_version": METHOD, "signals": []}
    if hard:
        return out | invalid_link(kind)
    k = _classify_response(normalise(browser_form(url)), r, r_noverify, out)
    if kind == "concatenated":
        if k["outcome"] in CONCAT_FAILURES and r.get("status") != 403:
            return k | invalid_link(kind, f"il server risponde: {k.get('detail', '')}")
        k["signals"].append("concatenated_url")
    return k


def _classify_response(n: str, r: dict, r_noverify: dict | None, out: dict) -> dict:
    """Classification of the response for the URL `n` (normalised browser form of a link that is not malformed)."""
    if not n or n.startswith(INVALID):
        return out | {"outcome": "invalid_url", "detail": "URL non valido o vuoto"}
    if not n.startswith("https://"):
        out["signals"].append("not_https")
    if r.get("meta_refresh"):
        out["signals"].append(f"meta_refresh:{len(r['meta_refresh'])}")
    rc, status = r.get("curl_rc"), r.get("status")
    if r.get("tls_incomplete_chain"):
        out["signals"].append("tls_incomplete_chain")  # avviso tecnico, non una violazione (pvl-L1-0.3)
    if r.get("error") == netguard.NON_PUBLIC:
        return out | {"outcome": "connect_error", "detail": "il link porta a un indirizzo interno, non raggiungibile "
                                                            "da Internet (non_public_target)"}
    if rc in CURL_TLS or (rc and "SSL" in (r.get("error") or "")):
        readable = bool(r_noverify and r_noverify.get("status") and 200 <= r_noverify["status"] < 300)
        sub = r.get("tls_subtype") or ""
        return out | {"outcome": "tls_invalid", "tls_content_readable": readable, "tls_subtype": sub,
                      "tls_verify_code": r.get("tls_verify_code"),
                      "detail": "certificato non valido" + (f" ({sub})" if sub else "") +
                                ("; il contenuto si legge ignorando il certificato" if readable else "")}
    if rc in CURL_ORIGIN:
        return out | {"outcome": "origin_error", "detail": f"errore dell'origine (proxy), non del sito: {r.get('error', '')[:150]}"}
    if rc in CURL_REDIRECTS:
        return out | {"outcome": "redirect_loop", "detail": "più di 10 redirect"}
    if not status:
        if rc in CURL_DNS:
            return out | {"outcome": "dns_error", "detail": r.get("error", "")[:200]}
        if rc in CURL_CONNECT:
            return out | {"outcome": "connect_error", "detail": r.get("error", "")[:200]}
        if rc in CURL_CLOSED:
            return out | {"outcome": "connection_closed", "detail": r.get("error", "")[:200]}
        if rc in CURL_TIMEOUT:
            return out | {"outcome": "timeout", "detail": r.get("error", "")[:200]}
        if rc == CURL_UNSUPPORTED and "not supported" in (r.get("error") or ""):
            return out | invalid_link("scheme_invalid", f"curl rc=1: {r.get('error', '')[:150]}")
        if rc == CURL_URL_REJECTED:
            return out | {"outcome": "tool_error",
                          "detail": f"curl rc=3: {r.get('error', '')[:150]} (un browser apre il link: si rimisura "
                                    "nella forma del browser)"}
        return out | {"outcome": "tool_error", "detail": f"curl rc={rc}: {r.get('error', '')[:200]}"}
    final = r.get("final_url") or n
    if urlsplit(final).path in ("", "/") and urlsplit(n).path not in ("", "/"):
        out["signals"].append("redirect_to_home")  # hint for C5 (level 2), not a C3 failure
    if r.get("redirects"):
        out["signals"].append(f"redirects:{r['redirects']}")
    sig = r.get("signatures") or []
    title = r.get("title") or ""
    if "CAPTCHA" in sig:
        return out | {"outcome": "captcha", "detail": "pagina di CAPTCHA"}
    if status in (401, 407):
        return out | {"outcome": "login_required", "detail": f"HTTP {status}"}
    if status == 429 or status == 509:
        return out | {"outcome": "rate_limited", "detail": f"HTTP {status}"}
    if status >= 500:
        return out | {"outcome": "http_5xx", "detail": f"HTTP {status}"}
    if sig and status in (403, 405, 406, 428, 503, 200):
        return out | {"outcome": "waf_blocked", "detail": ", ".join(sig)}
    if status in (404, 410):
        return out | {"outcome": "http_not_found", "detail": f"HTTP {status}"}
    if status >= 400:
        return out | {"outcome": "http_4xx", "detail": f"HTTP {status}"}
    if status >= 300:
        return out | {"outcome": "redirect_loop", "detail": f"HTTP {status} come stato finale"}
    if r.get("has_password_field"):
        # a login box on a public portal page is not a C2 failure: only a page that IS a login page counts
        if RX_LOGIN.search(title) or RX_LOGIN.search(urlsplit(final).path):
            return out | {"outcome": "login_required", "detail": "pagina di accesso (campo password, titolo o percorso di login)"}
        out["signals"].append("login_form_present")
    if RX_SOFT_404.search(title):
        return out | {"outcome": "soft_404", "detail": f"HTTP 200 con titolo di errore: {title[:100]}"}
    if (r.get("bytes") or 0) < 512 and "pdf" not in (r.get("content_type") or "").lower():
        return out | {"outcome": "empty_page", "detail": f"HTTP 200 con {r.get('bytes')} byte"}
    return out | {"outcome": "ok_reachable", "detail": f"HTTP {status}"}


def stability(prev: dict | None, cur: dict) -> list[str]:
    """C4: what changed for the same URL between two runs (prev/cur = exported rows)."""
    if not prev:
        return ["first_measure"]
    ch = []
    if prev.get("outcome") != cur.get("outcome"):
        ch.append(f"outcome:{prev.get('outcome')}->{cur.get('outcome')}")
    if prev.get("final_url") != cur.get("final_url"):
        ch.append("final_url_changed")
    if prev.get("body_sha256") and cur.get("body_sha256") and prev["body_sha256"] != cur["body_sha256"]:
        ch.append("content_changed")
    return ch or ["stable"]


# --- sampling (METODO § «livello 1, campionamento per modello») ----------------------------------

def sample_key(uid: str, seed: str) -> str:
    return hashlib.sha256((uid + seed).encode()).hexdigest()


def choose_sample(rows: list[dict], seed: str, host_threshold: int = 2000, min_per_model: int = 5) -> list[dict]:
    """rows: {"url", "model", "host", "month", "cigs"}, one per (url, month). Small hosts: every URL.
    Large hosts: per model at least 1 URL per month with CIGs (minimum `min_per_model`), lowest sha256(url_id+seed)."""
    urls_by_host: dict[str, set] = defaultdict(set)
    for r in rows:
        urls_by_host[r["host"]].add(r["url"])
    chosen: dict[str, dict] = {}
    by_model_month: dict[tuple, list] = defaultdict(list)
    for r in rows:
        if len(urls_by_host[r["host"]]) <= host_threshold:
            chosen.setdefault(r["url"], {"url": r["url"], "model": r["model"], "host": r["host"], "reason": "full_host"})
        else:
            by_model_month[(r["model"], r["month"])].append(r)
    per_model: dict[str, set] = defaultdict(set)
    for (model, month), rs in sorted(by_model_month.items()):
        best = min(rs, key=lambda r: sample_key(url_id(r["url"]), seed))
        per_model[model].add(best["url"])
        chosen.setdefault(best["url"], {"url": best["url"], "model": model, "host": best["host"], "reason": f"month:{month}"})
    for model in per_model:
        if len(per_model[model]) < min_per_model:
            pool = sorted({r["url"] for (m, _), rs in by_model_month.items() if m == model for r in rs},
                          key=lambda u: sample_key(url_id(u), seed))
            for u in pool:
                if len(per_model[model]) >= min_per_model:
                    break
                if u not in per_model[model]:
                    per_model[model].add(u)
                    chosen.setdefault(u, {"url": u, "model": model, "host": urlsplit(u).hostname or "", "reason": "model_minimum"})
    return sorted(chosen.values(), key=lambda r: (r["host"], r["url"]))


# --- state and runner ----------------------------------------------------------------------------

def db(run: str) -> sqlite3.Connection:
    WORK.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(WORK / f"{run}.sqlite", timeout=60, check_same_thread=False)
    c.executescript("""CREATE TABLE IF NOT EXISTS urls(url_id TEXT PRIMARY KEY, url TEXT, model TEXT, host TEXT, reason TEXT);
      CREATE TABLE IF NOT EXISTS measures(url_id TEXT, origin TEXT, attempt INTEGER, ts TEXT, outcome TEXT, data TEXT,
                                          PRIMARY KEY(url_id, origin, attempt));""")
    return c


def meta_refresh_target(r: dict, base: str) -> str:
    """Target of an HTML meta refresh in a small page (curl does not follow it; a browser does)."""
    from urllib.parse import urljoin
    if (r.get("bytes") or 0) > 20_000:
        return ""
    m = RX_META_REFRESH.search(r.get("_text") or "")
    return urljoin(base, m.group(1).strip()) if m else ""


def measure_one(url: str, origin: origins.Origin, pacer: Pacer) -> dict:
    """One measurement of `url`. pvl-L1-0.4: a link that a browser cannot request is classified without any request
    (`invalid_url`); the others are requested in the browser form (`dedup.browser_form`: spaces and controls encoded,
    backslashes as slashes), recorded in `fetch.fetch_url` when it differs from `url`."""
    if malformed(url)[1]:
        return {"ts": now_utc(), "fetch": {}, "fetch_noverify": None, **origin.describe(), **classify(url, {})}
    page = browser_form(url)
    host = urlsplit(page).hostname or ""
    with pacer(host):
        r = fetch(page, origin)
    if r.get("curl_rc") in CURL_ORIGIN:
        # the origin failed (e.g. the tunnel could not connect): one retry, then origin_error
        with pacer(host):
            r = fetch(page, origin)
    hops = []
    while len(hops) < 3 and (target := meta_refresh_target(r, r.get("final_url") or page)):
        hops.append(target)
        with pacer(urlsplit(target).hostname or ""):
            r = fetch(target, origin)
    if hops:
        r["meta_refresh"] = hops
    if page != url:
        r["fetch_url"] = page
    r2 = None
    if r.get("curl_rc") in CURL_TLS:
        with pacer(host):
            r2 = fetch(page, origin, verify=False)
    if r.get("status") in (429, 509):
        ra = str((r.get("headers") or {}).get("retry-after", ""))
        pacer.backoff(host, float(ra) if ra.isdigit() else 60.0)
    k = classify(url, r, r2)
    if k["outcome"] not in NO_OONI_OUTCOMES and origin.kind == "server" and ooni.available():
        # every non-direct outcome: OONI measures DNS/TCP/TLS/HTTP and decides the low level (PROBING-METHOD §5).
        # Tor: miniooni cannot use our SOCKS proxy (its own Tunnel=tor is not tested yet), so no OONI from Tor.
        # OONI follows HTTP redirects but not meta refresh: measure the last hop, the one that gave the outcome
        target = hops[-1] if hops else page
        with pacer(urlsplit(target).hostname or ""):
            om = ooni.run(target)
        s = ooni.summary(om)
        if "ooni_tool_error" not in s:
            s["ooni_measurement_sha256"] = ooni.store(om)
        k = ooni.apply(k, s, NETWORK_OUTCOMES)
    for x in (r, r2):
        if x:
            x.pop("_text", None)
    return {"ts": now_utc(), "fetch": r, "fetch_noverify": r2, **origin.describe(), **k}


# A4: the engine lives in core/scanner.py and serves PVL and AT; these wrappers keep the public
# signatures of pvl-L1-0.2 (fixtures and scripts unchanged).

def run_measures(c: sqlite3.Connection, todo: list[tuple[str, str, int]], origin: origins.Origin, parallel: int):
    """todo: [(url_id, url, attempt)]. One thread per target IP key."""
    scanner.run_measures(c, todo, origin, parallel, measure_one, normalise)


def series(c: sqlite3.Connection, origin_id: str) -> dict[str, list[tuple[int, str, str, dict]]]:
    return scanner.series(c, origin_id)


def final_outcome(s: list[tuple[int, str, str, dict]]) -> dict:
    """3-day rule on the attempts of one URL from one origin."""
    return scanner.final_outcome(s, is_network_outcome)


# --- commands ------------------------------------------------------------------------------------

def cmd_sample(a):
    import duckdb
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='4GB'")
    rows = d.execute(f"""SELECT trim(split_part(p.documenti_di_gara_link, ' | ', 1)) link, strftime(o.published, '%Y-%m') pub_month,
        count(*) cigs FROM read_csv('{a.pvl}', header=true, all_varchar=true) p
        JOIN (SELECT cig, published FROM read_parquet('{a.level0}') WHERE outcome='ok_has_link') o USING (cig)
        WHERE coalesce(p.documenti_di_gara_link,'') <> '' GROUP BY 1, 2""").fetchall()
    norm, broken = [], {}
    for link, pub_month, cigs in rows:
        u = normalise(link)
        if u and not u.startswith(INVALID):
            norm.append({"url": u, "model": url_model(u), "host": urlsplit(u).hostname or "", "month": pub_month, "cigs": cigs})
        if malformed(link)[1]:  # the normalised URL when there is one, else the link as published
            key = u if u and not u.startswith(INVALID) else link.strip()
            broken.setdefault(key, {"url": key, "model": "invalid-url", "host": "", "reason": "malformed"})
        elif not u or u.startswith(INVALID):  # «https:\\\\www.x.it», «https:www.x.it»: normalise no, il browser sì
            broken.setdefault(link.strip(), {"url": link.strip(), "model": "invalid-url",
                                             "host": urlsplit(browser_form(link)).hostname or "",
                                             "reason": "browser_form"})
    chosen = choose_sample(norm, a.seed, a.host_threshold)
    # pvl-L1-0.4: every link a browser cannot request is in the run (classified without requests), sampled or not
    have = {r["url"] for r in chosen}
    chosen += [r for u, r in sorted(broken.items()) if u not in have]
    c = db(a.run)
    c.executemany("INSERT OR IGNORE INTO urls VALUES(?,?,?,?,?)",
                  [(url_id(r["url"]), r["url"], r["model"], r["host"], r["reason"]) for r in chosen])
    c.commit()
    (WORK / f"{a.run}.manifest.json").write_text(json.dumps({
        "run": a.run, "method_version": METHOD, "seed": a.seed, "host_threshold": a.host_threshold,
        "urls_distinct": len({r['url'] for r in norm}), "urls_chosen": len(chosen),
        "reasons": dict(Counter(r["reason"].split(":")[0] for r in chosen)), "created": now_utc()}, indent=1), encoding="utf-8")
    print(json.dumps({"urls_distinct": len({r['url'] for r in norm}), "urls_chosen": len(chosen)}))


def _load_input(c, path: str):
    """Input list (CSV with `url`, optional `url_id` and `reason`): the url_id of the list wins, so that a second
    measure keeps the id of the first run even for links that `normalise` does not keep identical."""
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            u = normalise(r["url"])
            c.execute("INSERT OR IGNORE INTO urls VALUES(?,?,?,?,?)",
                      (r.get("url_id") or url_id(r["url"]), r["url"], url_model(r["url"]),
                       r.get("host") or urlsplit(u).hostname or "", r.get("reason", "input")))
    c.commit()


def cmd_measure(a):
    c = db(a.run)
    if a.input:
        _load_input(c, a.input)
    origin = origins.by_id(a.origin)
    done = {u for (u,) in c.execute("SELECT url_id FROM measures WHERE origin=? AND attempt=1", (origin.id,))}
    todo = [(u, url, 1) for u, url in c.execute("SELECT url_id, url FROM urls ORDER BY url_id") if u not in done]
    if a.limit:
        todo = todo[:a.limit]
    run_measures(c, todo, origin, a.parallel)


def cmd_recheck(a):
    c = db(a.run)
    origin = origins.by_id(a.origin)
    today = conf.day_of(now_utc())
    urls = dict(c.execute("SELECT url_id, url FROM urls"))
    todo, provisional = [], 0
    for uid, s in series(c, origin.id).items():
        if not is_network_outcome(s[0][2]):
            continue
        sr = [(ts, o) for _, ts, o, _ in s]
        if conf.three_day(sr, is_network_outcome)["status"] != conf.PROVISIONAL:
            continue
        provisional += 1
        if conf.needs_measure_today(sr, is_network_outcome, today):
            todo.append((uid, urls[uid], max(x[0] for x in s) + 1))
    print(f"{now_utc()} recheck origin={origin.id}: provisional={provisional} today={len(todo)}", flush=True)
    if todo:
        run_measures(c, todo, origin, a.parallel)
    return 4 if provisional else 0


EXPORT_FIELDS = ["url_id", "url", "model", "host", "reason", "origin_id", "outcome", "characteristic", "confirmation",
                 "ko_days", "detail", "signals", "status", "final_url", "redirects", "ip", "seconds", "bytes",
                 "content_type", "body_sha256", "tls_content_readable", "curl_outcome", "ooni_failure", "ooni_failed_operation",
                 "ooni_http_status", "ooni_measurement_sha256", "stability", "ts", "method_version", "tls_subtype",
                 "malformed_kind", "violation_type", "fetch_url"]


def cmd_export(a):
    c = db(a.run)
    urls = {r[0]: r for r in c.execute("SELECT url_id, url, model, host, reason FROM urls")}
    prev: dict = {}
    if a.previous:  # only the URLs of this run (a second-measure run is small, the previous export is not)
        with open(WORK / a.previous / "level1.csv", encoding="utf-8") as f:
            prev = {(r["url_id"], r["origin_id"]): r for r in csv.DictReader(f) if r["url_id"] in urls}
    dest = WORK / a.run
    dest.mkdir(parents=True, exist_ok=True)
    rows = []
    for (origin_id,) in c.execute("SELECT DISTINCT origin FROM measures ORDER BY 1").fetchall():
        for uid, s in sorted(series(c, origin_id).items()):
            f = final_outcome(s)
            d, fe = f["data"], f["data"].get("fetch") or {}
            u = urls.get(uid, (uid, "", "", "", ""))
            row = {"url_id": uid, "url": u[1], "model": u[2], "host": u[3], "reason": u[4], "origin_id": origin_id,
                   "outcome": f["outcome"], "characteristic": OUTCOMES.get(f["outcome"], ""), "confirmation": f["confirmation"],
                   "ko_days": f["ko_days"], "detail": d.get("detail", ""), "signals": ";".join(d.get("signals", [])),
                   "status": fe.get("status") or "", "final_url": fe.get("final_url", ""), "redirects": fe.get("redirects", ""),
                   "ip": fe.get("ip", ""), "seconds": fe.get("seconds", ""), "bytes": fe.get("bytes", ""),
                   "content_type": fe.get("content_type", ""), "body_sha256": fe.get("body_sha256", ""),
                   "tls_content_readable": d.get("tls_content_readable", ""), "ts": d.get("ts", ""),
                   "curl_outcome": d.get("curl_outcome", ""),
                   **{x: (d.get("ooni") or {}).get(x) or "" for x in ("ooni_failure", "ooni_failed_operation",
                                                                     "ooni_http_status", "ooni_measurement_sha256")},
                   "method_version": d.get("method_version", METHOD), "tls_subtype": d.get("tls_subtype", ""),
                   "malformed_kind": d.get("malformed_kind", ""), "violation_type": d.get("violation_type", ""),
                   "fetch_url": fe.get("fetch_url", "")}
            row["stability"] = ";".join(stability(prev.get((uid, origin_id)), row)) if a.previous else ""
            rows.append(row)
    with (dest / "level1.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=EXPORT_FIELDS)
        w.writeheader()
        w.writerows(rows)
    summary = {"schema": "visibilita-pa.pvl.level1/0.1", "run": a.run, "method_version": METHOD, "generated": now_utc(),
               "urls": len(urls), "rows": len(rows),
               "by_origin_outcome": {o: dict(Counter(r["outcome"] for r in rows if r["origin_id"] == o).most_common())
                                     for o in sorted({r["origin_id"] for r in rows})},
               "confirmation": dict(Counter(r["confirmation"].split(" (")[0] for r in rows if r["confirmation"]))}
    (dest / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=1, ensure_ascii=False))


def cmd_status(a):
    c = db(a.run)
    by_reason = {r: {"urls": n, "measured": m} for r, n, m in c.execute(
        """SELECT u.reason, count(*), count(m.url_id) FROM urls u
           LEFT JOIN (SELECT DISTINCT url_id FROM measures WHERE attempt = 1) m USING (url_id) GROUP BY 1 ORDER BY 1""")}
    print(json.dumps({"urls": c.execute("SELECT count(*) FROM urls").fetchone()[0],
                      "measures": dict(c.execute("SELECT origin || '#' || attempt, count(*) FROM measures GROUP BY 1").fetchall()),
                      "by_reason": by_reason,
                      "first_outcomes": dict(c.execute("SELECT outcome, count(*) FROM measures WHERE attempt = 1 "
                                                       "GROUP BY 1 ORDER BY 2 DESC").fetchall())}, ensure_ascii=False))


def main(argv=None) -> int:
    home = Path(os.path.expanduser("~"))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["sample", "measure", "recheck", "export", "status"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--origin", default="server")
    ap.add_argument("--input", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--previous", default="")
    ap.add_argument("--seed", default="")
    ap.add_argument("--host-threshold", type=int, default=2000)
    ap.add_argument("--level0", default=str(ROOT / "lavoro" / "pvl-level0" / "cig_level0.parquet"))
    ap.add_argument("--pvl", default=str(home / "analisi-spesa-ict" / "lavoro" / "pvl" / "link_cig.csv"))
    a = ap.parse_args(argv)
    if a.command == "sample" and not a.seed:
        ap.error("--seed is required for sample (it goes in the run manifest)")
    return {"sample": cmd_sample, "measure": cmd_measure, "recheck": cmd_recheck, "export": cmd_export,
            "status": cmd_status}[a.command](a) or 0


if __name__ == "__main__":
    sys.exit(main())
