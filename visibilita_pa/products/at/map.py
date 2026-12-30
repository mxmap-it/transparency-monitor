"""AT map + static indexability profile (METODO «at-map-0.1», ROADMAP-AT A1).

    python -m visibilita_pa.products.at.map build    --run R --entities F.json [--limit N] [--parallel 8]
    python -m visibilita_pa.products.at.map cross-pvl --run R --pairs F.csv          # entity_id,url from PVL links
    python -m visibilita_pa.products.at.map export   --run R
    python -m visibilita_pa.products.at.map status   --run R
    python -m visibilita_pa.products.at.map remeasure --run R --host-re REGEX --label L [--limit N]
    python -m visibilita_pa.products.at.map recheck … / ladder-recheck …   # products/at/recheck.py (at-map-0.4)

For every entity: home page, AT link from the home (locate), L.190 URL, robots.txt of BOTH hosts
(institutional and section), meta/X-Robots-Tag, per-identity indexability verdicts (indexability.py),
anomaly conditions. Discovery routes 1, 2 and 5 of the method; route 3 (rendered DOM + internal_search)
and the client ladder on rejected sections with --ladder (A3, core/clients.py); route 4 (pvl_link) with
`cross-pvl` from pairs prepared out of the PVL runs.
Costs per entity: 3-5 requests. Same discipline as every scan: one Pacer, >= 5 s per IP, UA_BOT, no login,
no CAPTCHA. State: SQLite in lavoro/at-map/<run>.sqlite, restartable; one JSON per entity (at_map 0.2).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import os
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from visibilita_pa.core import clients, netguard  # noqa: E402
from visibilita_pa.core.common import ROOT, UA_BOT, now_utc, store_blob  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.core.probes import checks  # noqa: E402
from visibilita_pa.core.probes import locate  # noqa: E402
from visibilita_pa.products.at import indexability as ix  # noqa: E402
from visibilita_pa.products.at import rules  # noqa: E402

# 0.3 (1/12/2026): catena TLS incompleta completata via AIA (core/tls_aia.py), sottotipi TLS.
# 0.4 (2/12/2026, W1-2): firme WAF lette solo sulle risposte respinte (AT-18), stato del robots.txt registrato
# (AT-M3), tracce archiviate di pagina, robots e gradini (AT-08), via casa solo con uno slot di core/tunnel.py
# (AT-M1), ricontrollo confermabile con robots.txt dell'host istituzionale (products/at/recheck.py, AT-03, AT-02).
METHOD = "at-map-0.4.2"  # 0.4.1: ripresa con handshake debole (T-004); 0.4.2: link normativi non sono sezioni
# 0.4.2 (T-005, 9/12): il link «Amministrazione trasparente d.lgs. 33/2013» verso il testo della legge non è la sezione
RX_LEGAL_TEXT_HOST = re.compile(r"(^|\.)(normattiva\.it|gazzettaufficiale\.it|eur-lex\.europa\.eu)$", re.I)
WORK = Path(os.environ.get("AT_MAP_WORK", ROOT / "lavoro" / "at-map"))
CURL_DNS, CURL_CONNECT, CURL_TIMEOUT = {6}, {7}, {28}
CURL_TLS = {35, 51, 53, 54, 58, 59, 60, 64, 66, 77, 80, 82, 83, 90, 91}
# denominazioni canoniche della sezione (art. 9 d.lgs. 33/2013; det. ANAC 1134/2017 per le società);
# la verifica STRETTA per tipo di ente (società -> «Società trasparente») arriva col censimento tipizzato
import re as _re  # noqa: E402

RX_LABEL_CANONICAL = _re.compile(r"(amministrazione|societ[aà])\s+trasparente", _re.I)


def _host(u: str) -> str:
    """Host in minuscolo; "" se manca o se l'URL è malformato (es. «https://[www.x.it/»: urlsplit solleva ValueError)."""
    try:
        return (urlsplit(u or "").hostname or "").lower()
    except ValueError:
        return ""


def _norm_url(u: str) -> str:
    """`locate.norm_url` che non si ferma sugli URL malformati delle fonti: restano come sono, per il solo confronto."""
    try:
        return locate.norm_url(u)
    except ValueError:
        return (u or "").strip().lower()


def _header(intest: dict | None, name: str) -> str:
    """Intestazione senza distinzione di maiuscole: checks.curl conserva la grafia del server («Last-Modified» in
    HTTP/1.1, «last-modified» in HTTP/2). `name` in minuscolo."""
    return next((v for k, v in (intest or {}).items() if k.lower() == name), "")


# T-004 (8/12/2026): server che offrono solo DHE con chiave corta. OpenSSL 3 rifiuta l'handshake («dh key too
# small», rc 35), Chrome apre la pagina: si ripete la lettura con il livello di sicurezza 0, con la verifica del
# certificato ancora attiva, e la risorsa porta `weak_handshake`. Solo questo errore: altri rifiuti dell'handshake
# (es. protocollo vecchio) li rifiuta anche il browser.
WEAK_TLS_ERRORS = ("dh key too small",)
WEAK_TLS_ARGS = ("--ciphers", "DEFAULT@SECLEVEL=0")


def fetch_page(url: str) -> dict:
    """`checks.curl(url, UA_BOT)` con la ripresa dell'handshake debole (T-004). Da chiamare dentro il Pacer."""
    r = checks.curl(url, UA_BOT)
    err = (r.get("errore") or "").lower()
    if r.get("codice_curl") == 35 and any(e in err for e in WEAK_TLS_ERRORS):
        r2 = checks.curl(url, UA_BOT, extra_args=WEAK_TLS_ARGS)
        if r2.get("status"):
            r2["weak_handshake"] = (r.get("errore") or "")[:160]
            return r2
    return r


def access_outcome(r: dict) -> str:
    """Accessibility of one fetched resource, level1-style vocabulary (unified for real in A4)."""
    if not r or r.get("errore") == "curl non installato":
        return "tool_error"
    rc, status = r.get("codice_curl") or 0, r.get("status")
    if r.get("errore") == netguard.NON_PUBLIC:  # il sito manda a un indirizzo interno: da Internet non si apre
        return "connect_error"
    if rc in CURL_DNS:
        return "dns_error"
    if rc in CURL_CONNECT:
        return "connect_error"
    if rc in CURL_TIMEOUT or (rc == 0 and not status and "timeout" in (r.get("errore") or "")):
        return "timeout"
    if rc in CURL_TLS:
        return "tls_invalid"
    if rc:
        return "connection_closed"
    if not status:
        return "timeout"
    if status == 429 or status == 509:
        return "rate_limited"
    if status in (401, 407):
        return "login_required"
    if status == 403 or (r.get("firme") and any("CAPTCHA" not in f for f in r["firme"]) and status >= 400):
        return "waf_blocked"
    if any("CAPTCHA" in f for f in (r.get("firme") or [])):
        return "captcha"
    if status >= 500:
        return "http_5xx"
    if status == 404 or status == 410:
        return "http_not_found"
    if status >= 400:
        return "http_4xx"
    return "ok_reachable"


def rejected(r: dict) -> bool:
    """Risposta respinta (at-map-0.4, AT-18): nessuno status, status ≥ 400, titolo di blocco con corpo piccolo, oppure
    una firma di sfida (CAPTCHA, JS-challenge generica) su una pagina piccola. Le altre firme WAF su una pagina servita
    (l'header `x-iinfo` di Imperva sui 200, lo script `challenge-platform` di Cloudflare) non sono un rifiuto."""
    return not clients.served(r)


def active_block(r: dict) -> str:
    """Blocco attivo letto dalle firme, solo sulle risposte respinte (at-map-0.4; fino alla 0.3 anche sui 200)."""
    if not rejected(r):
        return ""
    firme = r.get("firme") or []
    if any("CAPTCHA" in f or "challenge" in f.lower() for f in firme):
        return "blocked_challenge"
    if firme:
        return "blocked_waf_ua"
    return ""


ROBOTS_OK = "robots_ok"                   # 2xx testuale: si applica
ROBOTS_ABSENT = "robots_absent"           # 4xx (o 2xx non testuale, troppi redirect): niente è negato (RFC 9309)
ROBOTS_UNREACHABLE = "robots_unreachable"  # 5xx, 429, rete, timeout, TLS: RFC 9309 chiederebbe «tutto negato»
ROBOTS_STATES = (ROBOTS_OK, ROBOTS_ABSENT, ROBOTS_UNREACHABLE)


def robots_state(r: dict, text: str | None) -> str:
    """Stato della lettura di robots.txt (at-map-0.4, AT-M3). Il verdetto di indicizzabilità NON cambia: un robots
    irraggiungibile si legge ancora come «nessun divieto», ma lo stato si registra e si dichiara."""
    status = r.get("status") or 0
    if text is not None:
        return ROBOTS_OK
    if not status or status >= 500 or status == 429:
        return ROBOTS_UNREACHABLE
    return ROBOTS_ABSENT


def ensure_trace(r: dict, url: str = "") -> str:
    """sha256 della traccia archiviata della richiesta (`traccia_sha256` del risultato di checks.curl, chiave ereditata);
    se curl non l'ha scritta (processo scaduto, curl assente) si archivia l'esito stesso, così ogni misura rimanda a
    una prova nell'archivio. Nei dati nuovi il campo si chiama `trace_sha256`."""
    if not r.get("traccia_sha256"):
        rec = {"url": url or r.get("url", ""), "status": r.get("status"), "errore": r.get("errore") or "",
               "codice_curl": r.get("codice_curl"), "secondi": r.get("secondi"), "ts": now_utc(),
               "note": "nessuna traccia di curl: esito registrato"}
        r["traccia_sha256"] = store_blob(json.dumps(rec, ensure_ascii=False, sort_keys=True).encode())
    return r["traccia_sha256"]


def fetch_robots_full(pacer: Pacer, host: str, cache: dict, origin_args: tuple = ()) -> dict:
    """robots.txt dell'host con lo stato della lettura (at-map-0.4). Cache per host. Ritorna
    {host, text, sha256, status, error, content_type, state, trace_sha256, last_modified, final_url, ts}:
    `text` e `sha256` come `fetch_robots` (testo solo con 200 testuale; sha256 del testo UTF-8, l'impronta che
    l'indice delle prove ritrova), il testo archiviato come blob, `trace_sha256` = traccia di curl."""
    if host in cache:
        return cache[host]
    with pacer(host):
        r = checks.curl(f"https://{host}/robots.txt", UA_BOT, extra_args=tuple(origin_args))
    intest = r.get("intest") or {}
    text = r.get("_html") if (r.get("status") == 200 and "text" in (_header(intest, "content-type") or "text")) else None
    sha = store_blob(text.encode()) if text else ""
    cache[host] = {"host": host, "text": text, "sha256": sha, "status": r.get("status"),
                   "error": (r.get("errore") or "")[:300], "content_type": _header(intest, "content-type"),
                   "state": robots_state(r, text), "trace_sha256": ensure_trace(r, f"https://{host}/robots.txt"),
                   "last_modified": _header(intest, "last-modified"), "final_url": r.get("finale") or "",
                   "ts": now_utc()}
    return cache[host]


def robots_evidence(d: dict | None) -> dict:
    """Riassunto della lettura di robots.txt per la risorsa (senza il testo, che sta nell'archivio)."""
    if not d:
        return {}
    return {k: d.get(k) for k in ("host", "state", "status", "error", "sha256", "trace_sha256")}


def fetch_robots(pacer: Pacer, host: str, cache: dict) -> tuple[str | None, str]:
    """(text or None, sha256). Cached per host. 404/no-answer -> None (RFC 9309: nothing denied).
    Dalla 0.4 la cache contiene la lettura completa (`fetch_robots_full`)."""
    d = fetch_robots_full(pacer, host, cache)
    return d["text"], d["sha256"]


def resource(kind: str, url: str, via: str, home_host: str, **extra) -> dict:
    h = _host(url)
    rel = "same_domain" if h == home_host else ("subdomain" if h.endswith("." + ".".join(home_host.split(".")[-2:])) else "third_party")
    rid = hashlib.sha256(f"{kind}|{url}".encode()).hexdigest()[:16]
    r = {"resource_id": rid, "kind": kind, "host": h, "url": url, "relation": rel if home_host else "",
         "discovered_via": via, "first_seen": now_utc(), "last_seen": now_utc(), **extra}
    if kind == "at_section":
        r["role"] = ix.role(r)
    return r


LADDER_TRIGGERS = {"waf_blocked", "captcha", "login_required", "rate_limited", "http_4xx"}


# OPS-05: inputs with a date are parameters; the defaults below are the inputs of the 2026-11 cycle, not code paths
DEFAULT_COUNTERCHECK_DB = ROOT / "lavoro" / "residential" / "countercheck-2026-11.sqlite"


def default_changes_path(now=None) -> Path:
    """remeasure changes file of the current UTC month (was fixed to changes-2026-12.jsonl)."""
    from datetime import datetime, timezone
    return WORK / f"changes-{(now or datetime.now(timezone.utc)).strftime('%Y-%m')}.jsonl"


def changes_path_for(label: str, now=None) -> Path:
    """File dei cambi di un'etichetta: quello che contiene già le sue righe (una rimisura ripresa il mese dopo continua
    lì e non si divide fra due file), altrimenti quello del mese UTC corrente."""
    for p in sorted(WORK.glob("changes-*.jsonl")):
        with p.open(encoding="utf-8") as f:
            if any(json.loads(ln).get("label") == label for ln in f if ln.strip()):
                return p
    return default_changes_path(now)


TUNNEL_JOB = "map-ladder"  # nome del lavoro in core/tunnel.PRIORITY (scala di map e coda residenziale del recheck)
CROSS_PVL_RESIDENTIAL_JOB = "cross-pvl-residential"  # nome in core/tunnel.PRIORITY (subito dopo la controprova)
_queue_lock = threading.Lock()


def residential_queue_path() -> Path:
    return WORK / "residential-queue.jsonl"


def enqueue_residential(url: str, reason: str, source: str = "map") -> None:
    """Mette un candidato blocked_waf_ip nella coda residenziale (una riga JSON): la coda NON parte da sola, si lancia
    solo con l'ok di Fabio (D8/D14) e con uno slot del tunnel."""
    rec = {"url": url, "reason": reason, "source": source, "queued": now_utc(), "method_version": METHOD}
    with _queue_lock:
        path = residential_queue_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")


def residential_countercheck(url: str, pacer: Pacer, pw=None, now=None) -> dict | None:
    """Second-origin confirmation of a blocked_waf_ip CANDIDATE (probe-0.2): re-runs the ladder
    through the first home line whose reverse tunnel is up. Same shared pacer: one rhythm per host
    whatever the origin. access_scope follows merge.py semantics.
    at-map-0.4 (AT-M1): only with a slot of core/tunnel.py (window 00-07 Europe/Rome, 3 connections for the whole
    project, priority). Outside the window, without a slot, with the window closing or with no tunnel up: None,
    and the case goes to the residential queue (`enqueue_residential`) instead of the tunnel. `now`: for tests."""
    from visibilita_pa.core import origins, tunnel
    slot = tunnel.acquire_slot(TUNNEL_JOB, now=now)
    if slot is None:
        enqueue_residential(url, "outside_window" if not tunnel.in_night_window(now) else "no_slot")
        return None
    with slot:
        o = origins.first_residential_available()
        if o is None:
            enqueue_residential(url, "tunnel_down")
            return None
        if slot.should_yield(now):
            enqueue_residential(url, "yielded")
            return None
        if not slot.consume(1, now):  # ops-pace-0.4, regola g1 di D8: un URL del tetto comune della notte
            enqueue_residential(url, "night_cap")
            return None
        attempts = clients.run_ladder_served(url, pacer, pw=pw, origin=o)
    s = clients.summary(attempts)
    last = attempts[-1]
    scope = ("datacenter_blocked" if s["accepted_by"] else
             "unavailable_everywhere" if last["kind"] in ("network", "tls") else
             "blocked_everywhere")
    return s | {"origin_id": o.id, "access_scope": scope, "ts": now_utc(), "traces": clients.traces(attempts),
                "tunnel_slot": slot.index}


def map_entity(e: dict, pacer: Pacer, robots_cache: dict, pw=None, ladder: bool = False) -> dict:
    """e: {entity_id, name, home_url, l190_url}. Returns the at_map 0.2 document for one entity.
    ladder+pw: client ladder on rejected sections (A3) and browser discovery fallback (route 3)."""
    home_url = e.get("home_url") or ""
    l190 = e.get("l190_url") or ""
    defects: list[str] = []  # difformità tecnico-normative dell'ente (METODO at-map-0.2, per le PEC ad hoc)
    if l190 and "://" not in l190:
        l190 = "https://" + l190  # registri ANAC con URL senza schema (visti nel pilota)
        defects.append("l190_url_without_scheme")
    home_host = _host(home_url)
    resources: list[dict] = []
    home_r, at_link = {}, {}
    if home_url:
        with pacer(home_host):
            home_r = checks.curl(home_url, UA_BOT)
        if access_outcome(home_r) == "dns_error" and ".gov.it" in home_host:
            # scuole e unioni migrate d'ufficio da .gov.it a .edu.it (2018-19): dominio vecchio nel censimento
            alt = home_url.replace(".gov.it", ".edu.it")
            with pacer(_host(alt)):
                r_alt = checks.curl(alt, UA_BOT)
            if access_outcome(r_alt) == "ok_reachable":
                home_url, home_host, home_r = alt, _host(alt), r_alt
                defects.append("ipa_site_outdated_gov_it")
        target = locate.rimando(home_r.get("_html") or "", home_r.get("finale") or home_url)
        if target and _host(target) and access_outcome(home_r) == "ok_reachable":
            with pacer(_host(target)):
                home_r = checks.curl(target, UA_BOT)
            home_host = _host(home_r.get("finale") or target)
        resources.append(resource("institutional_site", home_url, "manual", home_host,
                                  accessibility=access_outcome(home_r)))
        at_link = locate.link_at(home_r.get("_html") or "", home_r.get("finale") or home_url)
        if at_link and RX_LEGAL_TEXT_HOST.search(_host(at_link["url"])):
            at_link = {}
        if at_link:
            # il COME è fatto il link è esso stesso oggetto di misura (decisione di Fabio, 6/11 sera):
            # un nostro problema di rilevamento è spesso una difformità dell'ente da notificare
            if not at_link.get("accessibile", True):
                defects.append("at_link_image_only")
            label = (at_link.get("etichetta") or "").strip()
            if label and not RX_LABEL_CANONICAL.search(label):
                defects.append("at_label_nonstandard")
    # candidate AT sections: home link + L.190 (deduplicated by final URL later)
    candidates: list[tuple[str, str]] = []
    # vie scartate come doppioni (per norm_url dell'URL tenuto): finiscono in `also_via` della risorsa, così un URL
    # L.190 uguale al link della home non risulta «superato» (anac_l190_stale)
    also_via: dict[str, list[str]] = defaultdict(list)
    if at_link:
        candidates.append((at_link["url"], "home_link"))
    if l190 and locate.norm_url(l190) not in {locate.norm_url(u) for u, _ in candidates}:
        candidates.append((l190, "anac_l190"))
    elif l190 and candidates:
        also_via[locate.norm_url(l190)].append("anac_l190")
    # sezioni trovate dall'imbuto di scoperta (products/at/discovery.py, at-discovery-0.1): si misurano come le altre
    # e portano nella risorsa il livello, il metodo e il tipo di link che le hanno trovate
    disc_by_url: dict[str, dict] = {}
    for d in e.get("discovered") or []:
        # discovery.py esporta «known_path» per le sezioni non raggiunte dalla home: qui (e in anomalies) è «known_url»
        via_d = "known_url" if d.get("via") == "known_path" else d.get("via") or "home_link"
        if d.get("url") and locate.norm_url(d["url"]) not in {locate.norm_url(u) for u, _ in candidates}:
            candidates.append((d["url"], via_d))
        if d.get("url"):
            disc_by_url[locate.norm_url(d["url"])] = d.get("discovery") or {}
    home_acc = access_outcome(home_r) if home_url else "no_home_url"
    if ladder and pw is not None and not at_link and home_url and home_acc != "dns_error":
        # browser vero su OGNI home senza link AT (anche TLS/WAF/timeout: il browser può passare o leggere
        # oltre il certificato; richiesta di Fabio, 6/11 sera). La resa è PROVA anche quando non trova nulla.
        f = clients.find_section_browser(pw, home_r.get("finale") or home_url, pacer,
                                         ignore_https=home_acc == "tls_invalid")
        if resources:
            resources[0]["home_rendered"] = {k: f[k] for k in ("found", "via", "final_url", "title", "bytes",
                                                               "trasparen_occurrences", "block_title", "error",
                                                               "ignore_https")}
        if (f["found"] and not RX_LEGAL_TEXT_HOST.search(_host(f["url"]))
                and locate.norm_url(f["url"]) not in {locate.norm_url(u) for u, _ in candidates}):
            candidates.append((f["url"], f["via"]))
    seen_final: set[str] = set()
    kept_by_final: dict[str, dict] = {}
    for url, via in candidates:
        with pacer(_host(url)):
            r = fetch_page(url)
        final = r.get("finale") or url
        if locate.norm_url(final) in seen_final:
            kept = kept_by_final.get(locate.norm_url(final))
            if kept is not None and via not in [kept["discovered_via"], *kept.get("also_via", [])]:
                kept.setdefault("also_via", []).append(via)
            continue
        seen_final.add(locate.norm_url(final))
        acc = access_outcome(r)
        act, lad = active_block(r), None
        if ladder and (act or acc in LADDER_TRIGGERS):
            attempts = clients.run_ladder_served(final, pacer, pw=pw, first=clients.normalize("bot", r))
            lad = clients.summary(attempts) | {"traces": clients.traces(attempts)}
            if lad["active_block"] in ix.ACTIVE_BLOCKS:
                act = lad["active_block"]
            if lad["accepted_by"]:
                acc = "ok_reachable"  # someone honest gets through: the section is live, the block is per client
            elif lad["active_block"] == "blocked_waf_ip":
                # candidate by definition: confirm at once from a second origin when a tunnel is up
                lad["residential"] = residential_countercheck(final, pacer, pw)
                if lad["residential"] and lad["residential"]["accepted_by"]:
                    acc = "ok_reachable"  # live from home: the block is on the datacenter IP
        sec_host = _host(final)
        rb_home = fetch_robots_full(pacer, home_host, robots_cache) if home_host else None
        rb_sec = rb_home if sec_host == home_host else fetch_robots_full(pacer, sec_host, robots_cache)
        robots_home, sha_home = (rb_home["text"], rb_home["sha256"]) if rb_home else (None, "")
        robots_sec, sha_sec = rb_sec["text"], rb_sec["sha256"]
        # il percorso del link conta solo se il link sta sull'host istituzionale: il percorso di un altro dominio non
        # si giudica con il robots.txt del sito istituzionale (come recheck.py: «/»). Percorsi con la query (ix._path)
        home_link_path = ix._path(at_link["url"]) if at_link and _host(at_link["url"]) == home_host else "/"
        ver_acc = "ok_reachable" if (lad and act in ix.ACTIVE_BLOCKS) else acc
        verdicts = ix.indexability(robots_home=robots_home, home_link_path=home_link_path,
                                   robots_section=robots_sec, section_path=ix._path(final),
                                   noindex_markers=r.get("noindex") or [], active_block=act,
                                   accessibility=ver_acc, same_host=sec_host == home_host)
        via_final = "redirect" if _host(url) != sec_host else via
        disc = disc_by_url.get(locate.norm_url(url)) or disc_by_url.get(locate.norm_url(final))
        extra_disc = {"discovery": disc} if disc else {}
        if via == "known_url":
            via_final = "known_url"  # sezione esistente non raggiunta dalla home: resta secondaria anche senza `discovery`
        extra = {"clients": lad["clients"], "accepted_by": lad["accepted_by"], "ladder_traces": lad["traces"]} if lad else {}
        if lad and lad.get("residential"):
            extra["residential"] = lad["residential"]
        resources.append(resource("at_section", final, via if via_final == "redirect" and via == "anac_l190" else via_final,
                                  home_host, accessibility=acc, indexability=verdicts,
                                  robots_home_sha256=sha_home, robots_section_sha256=sha_sec,
                                  robots={"home": robots_evidence(rb_home), "section": robots_evidence(rb_sec)},
                                  trace_sha256=ensure_trace(r, url),
                                  page_sha256=r.get("sha256_corpo") or "",
                                  evidence={"origin_id": "server", "client": (lad or {}).get("accepted_by") or "bot",
                                            "ts": now_utc(), "method_version": METHOD, "title": r.get("titolo") or "",
                                            "status": r.get("status"), "engines_blocked": ix.engines_blocked(verdicts),
                                            **({"tls_incomplete_chain": True} if r.get("tls_incomplete_chain") else {}),
                                            **({"weak_handshake": r["weak_handshake"]} if r.get("weak_handshake") else {}),
                                            **({"tls_subtype": r["tls_subtype"]} if acc == "tls_invalid" and r.get("tls_subtype") else {}),
                                            **({"at_label": at_link.get("etichetta", ""),
                                                "link_reason": at_link.get("motivo", ""),
                                                "link_accessible": at_link.get("accessibile", True)}
                                               if at_link and via == "home_link" else {}),
                                            **extra}, **extra_disc))
        kept_by_final[locate.norm_url(final)] = resources[-1]
        if also_via.get(locate.norm_url(url)):
            resources[-1]["also_via"] = list(also_via[locate.norm_url(url)])
    anoms = ix.anomalies(l190, resources)
    defects += [a for a in ("anac_l190_stale", "section_not_linked_from_home") if a in anoms]
    return {"entity_id": e["entity_id"], "name": e.get("name", ""), "updated": now_utc(),
            "anomalies": anoms, "publication_defects": sorted(set(defects)), "resources": resources,
            "entity_summary": ix.entity_summary(resources), "entity_verdict": ix.entity_verdict(resources),
            "method_version": METHOD}


# --- state and commands ---------------------------------------------------------------------------

def db(run: str):
    import sqlite3
    WORK.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(WORK / f"{run}.sqlite", timeout=60, check_same_thread=False)
    c.executescript("""CREATE TABLE IF NOT EXISTS entities(entity_id TEXT PRIMARY KEY, data TEXT);
      CREATE TABLE IF NOT EXISTS maps(entity_id TEXT PRIMARY KEY, ts TEXT, data TEXT);
      CREATE TABLE IF NOT EXISTS pairs_done(entity_id TEXT, url TEXT, outcome TEXT, ts TEXT,
                                            PRIMARY KEY(entity_id, url));
      CREATE TABLE IF NOT EXISTS remeasure_done(label TEXT, url TEXT, outcome TEXT, ts TEXT, data TEXT,
                                                PRIMARY KEY(label, url));
      CREATE TABLE IF NOT EXISTS remeasure_changes(label TEXT, entity_id TEXT, url TEXT, data TEXT,
                                                   PRIMARY KEY(label, entity_id, url));""")
    return c


def failed_entities(c) -> set[str]:
    """Enti la cui mappa è solo un errore dello strumento (`error` e nessuna risorsa: se cross-pvl ha poi aggiunto
    sezioni la mappa si tiene)."""
    return {x for (x,) in c.execute("SELECT entity_id FROM maps WHERE json_extract(data, '$.error') IS NOT NULL"
                                    " AND COALESCE(json_array_length(data, '$.resources'), 0) = 0")}


def cmd_build(a):
    c = db(a.run)
    ents = json.loads(Path(a.entities).read_text(encoding="utf-8")) if a.entities else []
    for e in ents:
        c.execute("INSERT OR IGNORE INTO entities VALUES(?,?)", (e["entity_id"], json.dumps(e, ensure_ascii=False)))
    c.commit()
    done = {x for (x,) in c.execute("SELECT entity_id FROM maps")}
    failed = failed_entities(c)  # un errore dello strumento non è una misura: si riprova, una volta per avvio
    ents = c.execute("SELECT entity_id, data FROM entities").fetchall()
    todo = ([json.loads(d) for eid, d in ents if eid not in done]
            + [json.loads(d) for eid, d in ents if eid in failed])  # in coda: con --limit non tolgono posto ai nuovi
    if a.limit:
        todo = todo[:a.limit]
    pacer, robots_cache = Pacer(), {}
    lk = threading.Lock()
    tl = threading.local()

    def get_pw():
        if not a.ladder:
            return None
        if not hasattr(tl, "pw"):
            try:
                from playwright.sync_api import sync_playwright
                tl.pw = sync_playwright().start()
            except Exception as exc:  # noqa: BLE001
                print(f"{now_utc()} ladder off: playwright unavailable ({exc})", flush=True)
                tl.pw = None
        return tl.pw
    groups: dict[str, list] = defaultdict(list)
    for e in todo:
        groups[pacer.key_for(_host(e.get("home_url") or e.get("l190_url") or ""))].append(e)
    print(f"{now_utc()} build run={a.run} entities={len(todo)} ip_groups={len(groups)}", flush=True)
    done_n = [0]

    def work(group):
        for e in group:
            try:
                pw = get_pw()
                m = map_entity(e, pacer, robots_cache, pw=pw, ladder=a.ladder and pw is not None)
            except Exception as exc:  # noqa: BLE001
                m = {"entity_id": e["entity_id"], "updated": now_utc(), "anomalies": [],
                     "resources": [], "error": f"{type(exc).__name__}: {exc}"[:300], "method_version": METHOD}
            with lk:
                c.execute("INSERT OR REPLACE INTO maps VALUES(?,?,?)", (m["entity_id"], m["updated"],
                                                                        json.dumps(m, ensure_ascii=False)))
                c.commit()
                done_n[0] += 1
                if done_n[0] % 25 == 0 or done_n[0] == len(todo):
                    print(f"{now_utc()} {done_n[0]}/{len(todo)}", flush=True)

    with ThreadPoolExecutor(a.parallel) as ex:
        list(ex.map(work, sorted(groups.values(), key=len, reverse=True)))


def entity_l190(c, eid: str) -> str:
    """URL L.190 dell'ente dalla tabella entities ("" se manca): le anomalie ricalcolate dopo cross-pvl non perdono
    anac_l190_stale accertata dalla build."""
    row = c.execute("SELECT data FROM entities WHERE entity_id=?", (eid,)).fetchone()
    return (json.loads(row[0]).get("l190_url") or "") if row else ""


def pair_url_problem(url: str) -> str:
    """'' if the PVL link can be fetched as is, otherwise why not (control chars, spaces, no host)."""
    if any(ord(ch) < 32 or ch == "\x7f" for ch in url):
        return "invalid_url_control_char"
    if " " in url.strip() or "\u203a" in url:
        return "invalid_url_space"
    if not _host(url) or "." not in _host(url):
        return "invalid_url_host"
    return ""


def cmd_cross_pvl(a):
    """pairs CSV: entity_id,url — PVL document links of the entity that answer like an AT section.

    Resumable: every examined pair is recorded in `pairs_done` (outcome = why it was kept or skipped),
    so a restart skips what was already fetched. Malformed URLs are recorded, never fetched."""
    c = db(a.run)
    import re as _re
    rx = _re.compile(r"amministrazione[-_ ]?trasparente|trasparenza", _re.I)
    pacer, robots_cache, added, seen_n, fetched = Pacer(), {}, 0, 0, 0
    with open(a.pairs, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if a.limit and seen_n >= a.limit:
                break
            seen_n += 1
            eid, url = row["entity_id"], row["url"]
            if not rx.search(url):
                continue
            cur = c.execute("SELECT data FROM maps WHERE entity_id=?", (eid,)).fetchone()
            m = json.loads(cur[0]) if cur else {"entity_id": eid, "updated": now_utc(), "anomalies": [], "resources": [],
                                                "method_version": METHOD}
            if any(_norm_url(r.get("url", "")) == _norm_url(url) for r in m["resources"]):
                continue
            if c.execute("SELECT 1 FROM pairs_done WHERE entity_id=? AND url=?", (eid, url)).fetchone():
                continue

            def done(outcome):
                c.execute("INSERT OR REPLACE INTO pairs_done VALUES(?,?,?,?)", (eid, url, outcome, now_utc()))
                c.commit()

            problem = pair_url_problem(url)
            if problem:
                done(problem)
                continue
            try:
                with pacer(_host(url)):
                    r = fetch_page(url)
            except Exception as exc:  # noqa: BLE001 - one bad pair must not stop the run
                done(f"tool_error: {type(exc).__name__}")
                continue
            fetched += 1
            if fetched % 200 == 0:
                print(f"{now_utc()} cross-pvl: seen {seen_n}, fetched {fetched}, added {added}", flush=True)
            outcome = access_outcome(r)
            if outcome != "ok_reachable" or not rx.search((r.get("titolo") or "") + (r.get("finale") or "")):
                done(outcome if outcome != "ok_reachable" else "not_at_section")
                continue
            # due link PVL che rimandano alla stessa pagina sono una sezione sola (si salva l'URL finale)
            if any(_norm_url(x.get("url", "")) == _norm_url(r.get("finale") or url) for x in m["resources"]):
                done("duplicate")
                continue
            sec_host = _host(r.get("finale") or url)
            rb_sec = fetch_robots_full(pacer, sec_host, robots_cache)
            robots_sec, sha_sec = rb_sec["text"], rb_sec["sha256"]
            verdicts = ix.indexability(robots_home=None, home_link_path="/", robots_section=robots_sec,
                                       section_path=ix._path(r.get("finale") or url),
                                       noindex_markers=r.get("noindex") or [], active_block=active_block(r),
                                       accessibility="ok_reachable", same_host=True)
            m["resources"].append(resource("at_section", r.get("finale") or url, "pvl_link", "",
                                           accessibility="ok_reachable", indexability=verdicts,
                                           robots_section_sha256=sha_sec, page_sha256=r.get("sha256_corpo") or "",
                                           robots={"section": robots_evidence(rb_sec)},
                                           trace_sha256=ensure_trace(r, url),
                                           evidence={"origin_id": "server", "client": "bot", "ts": now_utc(),
                                                     "method_version": METHOD, "engines_blocked": ix.engines_blocked(verdicts)}))
            m["anomalies"] = ix.anomalies(entity_l190(c, eid), m["resources"])
            m["updated"] = now_utc()
            c.execute("INSERT OR REPLACE INTO maps VALUES(?,?,?)", (eid, m["updated"], json.dumps(m, ensure_ascii=False)))
            done("at_section_added")
            added += 1
    print(f"{now_utc()} cross-pvl: added {added} sections")


def apply_rules_to_map(m: dict) -> dict:
    """Export view of one entity map (rules.py): error/search URLs moved to `excluded_resources`, albo
    resources flagged `rule: "albo_pretorio"`, entity_summary/entity_verdict recomputed on that perimeter.
    The stored map is not changed."""
    kept, excluded = rules.apply_rules(m.get("resources") or [])
    return m | {"resources": kept, "excluded_resources": excluded,
                "entity_summary": ix.entity_summary(kept), "entity_verdict": ix.entity_verdict(kept)}


def cmd_export(a):
    c = db(a.run)
    dest = WORK / a.run
    dest.mkdir(parents=True, exist_ok=True)
    maps = [apply_rules_to_map(json.loads(d)) for (d,) in c.execute("SELECT data FROM maps ORDER BY entity_id")]
    with (dest / "at-map.jsonl").open("w", encoding="utf-8") as f:
        for m in maps:
            f.write(json.dumps(m, ensure_ascii=False, sort_keys=True) + "\n")
    sections = [r for m in maps for r in m["resources"] if r["kind"] == "at_section"]
    eng = Counter(v for r in sections for v in (r.get("evidence", {}).get("engines_blocked") and
                                                ["engines_blocked"] or ["engines_ok"]))
    summary = {"schema": "at_map/0.3", "run": a.run, "method_version": METHOD, "generated": now_utc(),
               "entities": len(maps), "sections": len(sections),
               "by_accessibility": dict(Counter(r.get("accessibility", "") for r in sections).most_common()),
               "by_via": dict(Counter(r.get("discovered_via", "") for r in sections).most_common()),
               "anomalies": dict(Counter(x for m in maps for x in m.get("anomalies", [])).most_common()),
               "engines": dict(eng),
               "googlebot": dict(Counter((r.get("indexability") or {}).get("Googlebot", "") for r in sections).most_common()),
               "entities_worst_googlebot": dict(Counter(
                   m["entity_summary"].get("worst_googlebot", "")
                   for m in maps).most_common()),
               "entity_verdicts": dict(Counter(
                   m["entity_verdict"].get("verdict", "")
                   for m in maps).most_common()),
               "by_role": dict(Counter(r.get("role") or ix.role(r) for r in sections).most_common()),
               "rules": {"albo_pretorio": sum(1 for r in sections if r.get("rule") == rules.ALBO),
                         **dict(Counter(x["rule"] for m in maps for x in m["excluded_resources"]).most_common())},
               "remeasured": dict(Counter(r["remeasured"]["label"] for r in sections if r.get("remeasured")).most_common())}
    (dest / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=1, ensure_ascii=False))


def cmd_status(a):
    c = db(a.run)
    print(json.dumps({"entities": c.execute("SELECT count(*) FROM entities").fetchone()[0],
                      "mapped": c.execute("SELECT count(*) FROM maps").fetchone()[0],
                      "errors": len(failed_entities(c))}))


def cmd_cross_pvl_residential(a):
    """Second pass on the cross-pvl pairs rejected from the server and accepted from home (verdict
    `datacenter_blocked` in the countercheck DB, `--countercheck-db`, default the November one): fetched again through the
    residential tunnel with the client ladder; when the page answers like an AT section it joins the map
    with access_scope `datacenter_blocked` and active block `blocked_waf_ip` — search engines crawl from
    datacenters, so the block weighs on indexability exactly like in map_entity. One connection at a time.
    Resumable: the pair outcome in `pairs_done` becomes `*_residential`. Tunnel down -> rc 2, nothing recorded.
    ops-pace-0.4 (regola g1 di D8): one slot of core/tunnel.py for the whole pass; before every pair
    `Slot.admit_url()` (one URL of the night cap per pair, i.e. per ladder; the robots.txt fetched from home is
    recorded afterwards, never refused). No slot, window closed, night cap reached or a more important job waiting:
    rc 2, the pair is left untouched and the next pass resumes from it. Outcomes and classification unchanged."""
    import re as _re
    import sqlite3 as _sq
    from visibilita_pa.core import origins, tunnel
    c = db(a.run)
    rx = _re.compile(r"amministrazione[-_ ]?trasparente|trasparenza", _re.I)
    cc = _sq.connect(a.countercheck_db or DEFAULT_COUNTERCHECK_DB)
    ok_home = {iid.split("|", 1)[1]: iid.split("|", 1)[0] for (iid,) in cc.execute(
        "SELECT item_id FROM results WHERE source='cross-pvl' AND verdict='datacenter_blocked'")}
    todo = [(eid, url, o) for eid, url, o in c.execute("SELECT entity_id, url, outcome FROM pairs_done")
            if url in ok_home and ok_home[url] == eid and not o.endswith("_residential")]
    if a.limit:
        todo = todo[: a.limit]
    print(f"{now_utc()} cross-pvl-residential: {len(todo)} coppie da rifare da casa", flush=True)
    pacer, robots_cache, added = Pacer(), {}, 0
    pw_ctx = None
    slot = None
    if todo:
        slot = tunnel.acquire_slot(CROSS_PVL_RESIDENTIAL_JOB)
        if slot is None:
            reason = ("outside_window" if not tunnel.in_night_window() else
                      tunnel.gate_reason(CROSS_PVL_RESIDENTIAL_JOB) or "no_slot")
            print(f"{now_utc()} cross-pvl-residential: nessuno slot del tunnel ({reason}): stop", flush=True)
            return 2
    try:
        for n, (eid, url, server_outcome) in enumerate(todo, 1):
            reason = slot.admit_url()
            if reason:
                print(f"{now_utc()} cross-pvl-residential: slot lasciato ({reason}) a {n - 1}/{len(todo)}: stop",
                      flush=True)
                return 2
            o = origins.first_residential_available()
            if o is None:
                print(f"{now_utc()} tunnel giu: stop", flush=True)
                return 2
            with pacer(_host(url)):
                first = clients.attempt("bot", url, origin=o)
            attempts = [first]
            if not first["accepted"] and first["kind"] != "network":
                if pw_ctx is None:
                    from playwright.sync_api import sync_playwright
                    pw_ctx = sync_playwright().start()
                attempts = clients.run_ladder(url, pacer, pw=pw_ctx, first=first, origin=o)
            s = clients.summary(attempts)
            acc = next((x for x in attempts if x["accepted"]), None)
            if acc is None and not any(origins.exit_ip(o).get("ip") or time.sleep(10) for _ in range(3)):
                # three probes before believing the tunnel is down: one slow answer is not a drop (24/11)
                print(f"{now_utc()} tunnel giu durante {url}: stop, nulla registrato", flush=True)
                return 2
            if acc is None:
                c.execute("UPDATE pairs_done SET outcome=?, ts=? WHERE entity_id=? AND url=?",
                          (f"{server_outcome}_not_accepted_residential", now_utc(), eid, url))
                c.commit()
                continue
            final = acc.get("finale") or url
            if not rx.search((acc.get("titolo") or "") + final):
                c.execute("UPDATE pairs_done SET outcome=?, ts=? WHERE entity_id=? AND url=?",
                          ("not_at_section_residential", now_utc(), eid, url))
                c.commit()
                continue
            cur = c.execute("SELECT data FROM maps WHERE entity_id=?", (eid,)).fetchone()
            m = json.loads(cur[0]) if cur else {"entity_id": eid, "updated": now_utc(), "anomalies": [],
                                                "resources": [], "method_version": METHOD}
            if any(_norm_url(r.get("url", "")) == _norm_url(final) for r in m["resources"]):
                c.execute("UPDATE pairs_done SET outcome=?, ts=? WHERE entity_id=? AND url=?",
                          ("duplicate_residential", now_utc(), eid, url))
                c.commit()
                continue
            sec_host = _host(final)
            if sec_host not in robots_cache:  # robots.txt from home too: the server is rejected by the WAF
                slot.record(1)  # ops-pace-0.4: counted in the night cap, never refused (the pair is already admitted)
                with pacer(sec_host):
                    rr = checks.curl(f"https://{sec_host}/robots.txt", UA_BOT, extra_args=tuple(o.curl_args))
                text = rr.get("_html") if rr.get("status") == 200 else None
                robots_cache[sec_host] = (text, hashlib.sha256(text.encode()).hexdigest() if text else "")
            robots_sec, sha_sec = robots_cache[sec_host]
            verdicts = ix.indexability(robots_home=None, home_link_path="/", robots_section=robots_sec,
                                       section_path=ix._path(final), noindex_markers=[],
                                       active_block="blocked_waf_ip", accessibility="ok_reachable",
                                       same_host=True)
            residential = s | {"origin_id": o.id, "access_scope": "datacenter_blocked", "ts": now_utc()}
            m["resources"].append(resource("at_section", final, "pvl_link", "", accessibility="ok_reachable",
                                           indexability=verdicts, robots_section_sha256=sha_sec, page_sha256="",
                                           clients=s["clients"], accepted_by=s["accepted_by"], residential=residential,
                                           evidence={"origin_id": "server", "client": "bot", "ts": now_utc(),
                                                     "method_version": METHOD, "server_outcome": server_outcome,
                                                     "active_block": "blocked_waf_ip", "title": acc.get("titolo") or "",
                                                     "engines_blocked": ix.engines_blocked(verdicts)}))
            m["anomalies"] = ix.anomalies(entity_l190(c, eid), m["resources"])
            m["updated"] = now_utc()
            c.execute("INSERT OR REPLACE INTO maps VALUES(?,?,?)", (eid, m["updated"], json.dumps(m, ensure_ascii=False)))
            c.execute("UPDATE pairs_done SET outcome=?, ts=? WHERE entity_id=? AND url=?",
                      ("at_section_added_residential", now_utc(), eid, url))
            c.commit()
            added += 1
            if n % 100 == 0:
                print(f"{now_utc()} cross-pvl-residential: {n}/{len(todo)}, aggiunte {added}", flush=True)
    finally:
        if pw_ctx is not None:
            pw_ctx.stop()
        if slot is not None:
            slot.release()
    print(f"{now_utc()} cross-pvl-residential: aggiunte {added} sezioni", flush=True)
    return 0

# --- remeasure: same resources, new measurement, old one kept as history ------------------------------

def section_status(r: dict) -> tuple[str, str]:
    """(status, outcome) of one AT section; same codes as tools/make_real_data.section_state, plus
    `at_not_live` (outcome = accessibility) for a section that no longer answers like a live section."""
    acc = r.get("accessibility") or ""
    if acc != "ok_reachable":
        return "at_not_live", acc
    v = r.get("indexability") or {}
    blocked = ix.engines_blocked(v)
    if (r.get("residential") or {}).get("access_scope") == "datacenter_blocked":
        return "at_datacenter_blocked", "datacenter_blocked"
    waf = next((v[i] for i in blocked if v[i] in ix.ACTIVE_BLOCKS), "")
    if waf:
        return "at_browser_only", waf
    if blocked:
        return "at_not_indexable", v[blocked[0]]
    return "at_compliant", "indexable"


def measurement_snapshot(r: dict) -> dict:
    status, outcome = section_status(r)
    return {"outcome": outcome, "status": status, "robots_sha256": r.get("robots_section_sha256", ""),
            "measured_on": (r.get("evidence") or {}).get("ts") or r.get("last_seen", "")}


def fetch_robots_meta(pacer: Pacer, host: str, cache: dict) -> tuple[str | None, str, str]:
    """fetch_robots + the Last-Modified header: (text or None, sha256, last_modified). Cached per host."""
    if host not in cache:
        with pacer(host):
            r = checks.curl(f"https://{host}/robots.txt", UA_BOT)
        ok = r.get("status") == 200 and "text" in (_header(r.get("intest"), "content-type") or "text")
        text = r.get("_html") if ok else None
        cache[host] = (text, hashlib.sha256(text.encode()).hexdigest() if text else "",
                       _header(r.get("intest"), "last-modified"))
        print(f"{now_utc()} robots {host}: status={r.get('status')} sha256={cache[host][1][:12]} "
              f"last-modified={cache[host][2]!r}", flush=True)
    return cache[host]


def remeasure_url(url: str, pacer: Pacer, robots_cache: dict) -> dict:
    """One fetch of a stored pvl_link section, classified like cmd_cross_pvl (robots of the section host,
    no home in the chain). A page that now lands on an error page or search URL (rules.py) is not live."""
    with pacer(_host(url)):
        r = fetch_page(url)
    final = r.get("finale") or url
    acc, act = access_outcome(r), active_block(r)
    if acc == "ok_reachable" and rules.resource_rule(final) in rules.NOT_A_SECTION:
        acc = "not_at_section"
    text, sha, lm = fetch_robots_meta(pacer, _host(final), robots_cache)
    verdicts = ix.indexability(robots_home=None, home_link_path="/", robots_section=text,
                               section_path=ix._path(final), noindex_markers=r.get("noindex") or [],
                               active_block=act, accessibility=acc, same_host=True)
    return {"ts": now_utc(), "final_url": final, "accessibility": acc, "active_block": act,
            "http_status": r.get("status"), "title": r.get("titolo") or "", "noindex": r.get("noindex") or [],
            "page_sha256": r.get("sha256_corpo") or "", "robots_sha256": sha, "robots_last_modified": lm,
            # curl archivia sempre la traccia, salvo processo scaduto o curl assente (`errore`): lì si archivia l'esito
            "trace_sha256": ensure_trace(r, url) if r.get("errore") else r.get("traccia_sha256") or "",
            "indexability": verdicts}


def change_cause(before: dict, after: dict, last_modified: str) -> str:
    """Italian, for the change record and the pages."""
    if before["robots_sha256"] != after["robots_sha256"]:
        from email.utils import parsedate_to_datetime
        try:
            return f"robots.txt del gestore modificato il {parsedate_to_datetime(last_modified):%d/%m/%Y}"
        except (TypeError, ValueError):
            return "robots.txt del gestore modificato"
    if before["status"] == "at_not_live" or after["status"] == "at_not_live":
        return f"raggiungibilità cambiata ({before['outcome']} -> {after['outcome']})"
    return f"pagina cambiata ({before['outcome']} -> {after['outcome']})"


# prove della singola misura: non passano alla misura successiva (resterebbero a provare quella sbagliata)
PROOF_FIELDS = ("trace_sha256", "robots")
# esiti della scala e della controprova da casa della misura precedente: la rimisura è solo dal server, quindi se ora
# la sezione risponde il vecchio blocco è cessato e non deve prevalere (section_status guarda prima `residential`)
LADDER_FIELDS = ("residential", "clients", "accepted_by", "ladder_traces")
HISTORY_FIELDS = ("accessibility", "indexability", "robots_section_sha256", "page_sha256", "evidence",
                  "last_seen", "remeasured", *PROOF_FIELDS, *LADDER_FIELDS)


def apply_remeasure(m: dict, url: str, meas: dict, label: str) -> list[dict]:
    """Updates in place every pvl_link section of map m with this url: the previous measurement goes to
    `history` (never dropped), the new one becomes current. Returns the change records (status changed)."""
    out = []
    for r in m.get("resources", []):
        if r.get("kind") != "at_section" or r.get("url") != url or r.get("discovered_via") != "pvl_link":
            continue
        before = measurement_snapshot(r)
        r.setdefault("history", []).append({k: r[k] for k in HISTORY_FIELDS if k in r})
        for k in PROOF_FIELDS + (LADDER_FIELDS if meas["accessibility"] == "ok_reachable" else ()):
            r.pop(k, None)
        if meas.get("trace_sha256"):
            r["trace_sha256"] = meas["trace_sha256"]
        r.update(accessibility=meas["accessibility"], indexability=meas["indexability"],
                 robots_section_sha256=meas["robots_sha256"], page_sha256=meas["page_sha256"], last_seen=meas["ts"],
                 remeasured={"label": label, "ts": meas["ts"]},
                 evidence={"origin_id": "server", "client": "bot", "ts": meas["ts"], "method_version": METHOD,
                           "remeasure_label": label, "title": meas["title"], "status": meas["http_status"],
                           "final_url": meas["final_url"], "robots_last_modified": meas["robots_last_modified"],
                           "engines_blocked": ix.engines_blocked(meas["indexability"])})
        after = measurement_snapshot(r)
        if (before["status"], before["outcome"]) != (after["status"], after["outcome"]):
            out.append({"entity_id": m["entity_id"], "url": url, "host": r.get("host", ""), "resource_id": r.get("resource_id", ""),
                        "before": before, "after": after, "robots_last_modified": meas["robots_last_modified"],
                        "detected": meas["ts"], "cause": change_cause(before, after, meas["robots_last_modified"]),
                        "label": label})
    if out or any(r.get("remeasured", {}).get("ts") == meas["ts"] for r in m.get("resources", [])):
        m["updated"] = meas["ts"]
    return out


def cmd_remeasure(a):
    """Re-measures every stored AT section whose host matches --host-re (one fetch per distinct URL).
    Resumable (`remeasure_done`, per label); excluded URLs (rules.py) are recorded, never fetched; one JSON
    line per changed (entity, url) in --changes, rebuilt from `remeasure_changes` at every start.
    Before the first write the run's sqlite is copied to <run>.before-remeasure-<label>.sqlite.
    Run it under `flock -n lavoro/at-map/remeasure.lock` (scripts/jobs_watchdog.sh)."""
    import re as _re
    import sqlite3 as _sq
    rx = _re.compile(a.host_re, _re.I)
    c = db(a.run)
    backup = WORK / f"{a.run}.before-remeasure-{a.label}.sqlite"
    if not backup.exists():
        part = backup.with_suffix(".part")
        b = _sq.connect(part)
        c.backup(b)
        b.close()
        part.rename(backup)
    targets: dict[str, list[str]] = defaultdict(list)
    for eid, d in c.execute("SELECT entity_id, data FROM maps"):
        for r in json.loads(d).get("resources", []):
            if r.get("kind") == "at_section" and rx.search(r.get("host") or "") and eid not in targets[r["url"]]:
                targets[r["url"]].append(eid)
    changes_path = Path(a.changes) if a.changes else changes_path_for(a.label)
    others = []
    if changes_path.exists():  # lines of other labels stay; this label's lines come from the table
        others = [ln for ln in changes_path.read_text(encoding="utf-8").splitlines()
                  if ln.strip() and json.loads(ln).get("label") != a.label]
    mine = [d for (d,) in c.execute("SELECT data FROM remeasure_changes WHERE label=? ORDER BY rowid", (a.label,))]
    part = changes_path.with_name(changes_path.name + ".part")  # mai un file a metà: le righe altrui stanno solo qui
    part.write_text("".join(x + "\n" for x in others + mine), encoding="utf-8")
    os.replace(part, changes_path)
    done = {u for (u,) in c.execute("SELECT url FROM remeasure_done WHERE label=?", (a.label,))}
    todo = sorted(u for u in targets if u not in done)
    total = len(todo)
    if a.limit:
        todo = todo[:a.limit]
    print(f"{now_utc()} remeasure run={a.run} label={a.label}: urls={len(targets)} done={len(done)} "
          f"todo={total} this_pass={len(todo)}", flush=True)
    pacer, robots_cache, n_changes = Pacer(), {}, 0
    for n, url in enumerate(todo, 1):
        why = rules.resource_rule(url)
        if why in rules.NOT_A_SECTION:
            c.execute("INSERT OR REPLACE INTO remeasure_done VALUES(?,?,?,?,?)",
                      (a.label, url, f"excluded_{why}", now_utc(), json.dumps({"rule": why})))
            c.commit()
            continue
        try:
            meas = remeasure_url(url, pacer, robots_cache)
        except Exception as exc:  # noqa: BLE001 - one bad URL must not stop the run
            c.execute("INSERT OR REPLACE INTO remeasure_done VALUES(?,?,?,?,?)",
                      (a.label, url, "tool_error", now_utc(), json.dumps({"error": f"{type(exc).__name__}: {exc}"[:300]})))
            c.commit()
            continue
        recs = []
        for eid in targets[url]:
            cur = c.execute("SELECT data FROM maps WHERE entity_id=?", (eid,)).fetchone()
            m = json.loads(cur[0])
            recs += apply_remeasure(m, url, meas, a.label)
            c.execute("UPDATE maps SET ts=?, data=? WHERE entity_id=?", (m.get("updated", ""), json.dumps(m, ensure_ascii=False), eid))
        lines = [json.dumps(x, ensure_ascii=False, sort_keys=True) for x in recs]
        for x, ln in zip(recs, lines):
            c.execute("INSERT OR REPLACE INTO remeasure_changes VALUES(?,?,?,?)", (a.label, x["entity_id"], url, ln))
        c.execute("INSERT OR REPLACE INTO remeasure_done VALUES(?,?,?,?,?)",
                  (a.label, url, meas["accessibility"], meas["ts"], json.dumps(meas, ensure_ascii=False)))
        c.commit()
        if lines:
            with changes_path.open("a", encoding="utf-8") as f:
                f.write("".join(ln + "\n" for ln in lines))
        n_changes += len(lines)
        if a.verbose or n % 50 == 0 or n == len(todo):
            print(f"{now_utc()} {n}/{len(todo)} {url} -> {meas['accessibility']} "
                  f"{ix.engines_blocked(meas['indexability']) or 'indexable'}; changes {n_changes}", flush=True)
    print(f"{now_utc()} remeasure {a.label}: pass done, {n_changes} change records", flush=True)
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("recheck", "ladder-recheck"):
        # ricontrollo confermabile (at-map-0.4): `map recheck <passo> …` e `map ladder-recheck …`
        from visibilita_pa.products.at import recheck
        return recheck.main(argv[1:] if argv[0] == "recheck" else ["ladder", *argv[1:]])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["build", "cross-pvl", "cross-pvl-residential", "export", "status",
                                            "remeasure"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--entities", default="")
    ap.add_argument("--pairs", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--ladder", action="store_true",
                    help="client ladder on rejected sections and browser discovery fallback (A3)")
    ap.add_argument("--host-re", default="", help="remeasure: regex on the resource host")
    ap.add_argument("--label", default="", help="remeasure: name of the pass (resume key)")
    ap.add_argument("--changes", default="", help="remeasure: JSONL of the changes (default: the file that already has this label, else "
                         "changes-<UTC month>.jsonl)")
    ap.add_argument("--countercheck-db", default="",
                    help="cross-pvl-residential: countercheck DB with the home verdicts (default the 2026-11 one)")
    ap.add_argument("--verbose", action="store_true", help="remeasure: one log line per URL")
    a = ap.parse_args(argv)
    if a.command == "remeasure" and not (a.host_re and a.label):
        ap.error("remeasure needs --host-re and --label")
    return {"build": cmd_build, "cross-pvl": cmd_cross_pvl, "cross-pvl-residential": cmd_cross_pvl_residential, "export": cmd_export,
            "status": cmd_status, "remeasure": cmd_remeasure}[a.command](a) or 0


if __name__ == "__main__":
    sys.exit(main())
