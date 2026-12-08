"""Ricontrollo confermabile della mappa AT (METODO «Ricontrollo confermabile», at-map-0.4; W1-2, gap AT-03, AT-02,
AT-04, AT-18, AT-M3, AT-08).

    python -m visibilita_pa.products.at.map recheck init   --run 2026-12            # universo congelato, nessuna rete
    python -m visibilita_pa.products.at.map recheck run    --run 2026-12 [--days 3] [--parallel 6]
    python -m visibilita_pa.products.at.map ladder-recheck --run 2026-12 [--parallel 3]
    python -m visibilita_pa.products.at.map recheck queue  --run 2026-12            # lista per casa: NON parte
    python -m visibilita_pa.products.at.map recheck status --run 2026-12
    python -m visibilita_pa.products.at.map recheck verify --run 2026-12 [--sample 100]
    python -m visibilita_pa.products.at.map recheck add-ladder --run 2026-12 --source issue-1 --url URL …  # bersagli in più

Che cosa fa:
- `init` congela l'universo: le sezioni AT di `build/real/run.json` (una riga per ente e URL), l'host del sito
  istituzionale di ogni ente (IPA, dagli ingressi dell'imbuto) e i bersagli della scala (le sezioni
  `datacenter_blocked` della mappa cross-pvl e quelle «solo browser»). Registra sha256 e data degli ingressi.
- `run` misura ogni URL una volta per giorno UTC, per `--days` giorni diversi (3), con lo **stesso client e lo stesso
  UA della prima misura** (`checks.curl`, `UA_BOT`) e il Pacer condiviso (≥ 5 s per IP, fra processi). Per ogni URL:
  pagina, robots.txt dell'host della sezione e dell'host istituzionale dell'ente (con lo stato della lettura), tracce
  archiviate. Per ogni ente: verdetti per identità, stato e conferma (`core.confirmation.confirm_series`: ≥ 60 min
  per robots, noindex e WAF; 3 giorni UTC diversi per gli esiti di rete), `ko_days` e storia. La mappa cross-pvl non
  si tocca: tutto sta in `lavoro/at-map/recheck-<run>.sqlite`.
- Gli host che l'imbuto (`discovery run`) deve ancora visitare si rinviano (stesso IP): home, `known_at` e `l190_url`
  degli enti in coda, più ogni host che l'imbuto ha toccato negli ultimi 30 minuti (piattaforme, candidati). Il run
  dell'imbuto avviato prima del Pacer condiviso non vede i nostri turni. Si riprovano ogni 10 minuti; dopo il
  `.finished` dell'imbuto nessun rinvio.
- Un URL si rimisura anche dopo i 3 giorni, entro `--max-span`, finché la sua conferma è aperta (`ko_provisional` o
  `measured`). Gli esiti di rete chiedono ≥ 12 ore fra due misure e ≥ 36 ore fra la prima e l'ultima della coda;
  confermati dal server diventano `server_confirmed`, non `confirmed`: per il Monitor serve anche la controprova da casa.
- `ladder` (= `map ladder-recheck`) fa la scala dal server (bot, UA da browser, Chromium headless) sui bersagli della
  scala, con le firme lette solo sulle risposte respinte (`clients.run_ladder_served`). Mai il tunnel, mai il Chrome
  condiviso. I candidati `blocked_waf_ip` vanno nella coda residenziale, che si prepara soltanto (D8/D14).
- Ripartibile: tutto è per (URL, giorno). Stop: `kill <pid>` (SIGTERM, finisce l'URL in corso) oppure il file
  `lavoro/at-map/recheck-<run>.stop`. PID in `recheck-<run>.pid` / `ladder-<run>.pid`.
"""
from __future__ import annotations

import argparse
import csv
import fcntl
import hashlib
import json
import os
import random
import signal
import sqlite3
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from visibilita_pa.core import clients, confirmation  # noqa: E402
from visibilita_pa.core.common import ARCHIVE_DIR, ROOT, UA_BOT, now_utc, store_blob  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.core.probes import checks  # noqa: E402
from visibilita_pa.products.at import indexability as ix  # noqa: E402
from visibilita_pa.products.at import map as atmap  # noqa: E402
from visibilita_pa.products.at import rules  # noqa: E402

METHOD = atmap.METHOD
DEFAULT_RUN_JSON = ROOT / "build" / "real" / "run.json"
# OPS-05: le date stanno negli ingressi, non nel codice. Imbuto ed enti seguono --run (full-<run>); perimetro e mappa
# cross-pvl sono gli ingressi del ciclo di novembre, parametri --perimeter e --maps.
DEFAULT_PERIMETER = ROOT / "lavoro" / "at-map" / "ipa-reconcile-2026-11-11" / "perimeter.csv"
DEFAULT_MAPS = ROOT / "lavoro" / "at-map" / "cross-pvl-2026-11.sqlite"
DISCOVERY_DB = ROOT / "lavoro" / "at-discovery" / "discovery.sqlite"


def discovery_run_for(run: str) -> str:
    return f"full-{run}"


def entities_for(run: str) -> Path:
    return ROOT / "lavoro" / "at-discovery" / f"{discovery_run_for(run)}-entities.json"


FUNNEL_RECENT_SECONDS = 1800  # host toccati dall'imbuto negli ultimi 30 minuti: rinviati anche se non sono home
DEFER_POLL = 600          # s fra due controlli della coda dell'imbuto
NETWORK_MIN_GAP = 12 * 3600   # s fra due misure di un URL con esito di rete (3 giorni UTC non in 25 ore)
NETWORK_MIN_SPAN = 36 * 3600  # s fra la prima e l'ultima misura della coda di rete per la conferma
SERVER_CONFIRMED = "server_confirmed"  # esito di rete confermato dal server: per il Monitor serve anche casa
OPEN_CONFIRMATIONS = (confirmation.PROVISIONAL, confirmation.MEASURED)
CONFIRM_RULE = "recheck-confirm-2"  # 2/12: server_confirmed, ≥ 36 h sulla coda di rete, rimisura delle conferme aperte
RATE_COOLDOWN = 3600  # s di pausa per un IP che risponde 429/509 (limite di traffico): il resto del gruppo aspetta
MAX_FAILURES = 2          # eccezioni dello strumento sullo stesso URL nello stesso giorno, poi si passa oltre
LADDER_CLIENTS = ("bot", "browser_ua", "browser_headless")

# esiti di accessibilità che dipendono dall'origine o dalla rete: regola dei 3 giorni (METODO 1.3.0)
NETWORK_ACCESS = {"dns_error", "connect_error", "timeout", "connection_closed", "http_5xx", "tls_invalid",
                  "waf_blocked", "rate_limited", "captcha"}
# esiti dal server che non smentiscono un blocco ai datacenter già visto da casa
NOT_A_BLOCK = {"ok_reachable", "http_not_found", "dns_error", "not_at_section"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS targets(entity_id TEXT, url TEXT, resource_id TEXT, host TEXT, home_host TEXT,
  discovered_via TEXT, rule TEXT, first_status TEXT, first_outcome TEXT, first_measured_on TEXT,
  first_page_sha256 TEXT, first_robots_sha256 TEXT, residential_scope TEXT, sections INTEGER,
  PRIMARY KEY(entity_id, url));
CREATE TABLE IF NOT EXISTS ladder_targets(url TEXT PRIMARY KEY, grp TEXT, entities TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS fetches(url TEXT, day TEXT, ts TEXT, final_url TEXT, http_status INTEGER,
  accessibility TEXT, active_block TEXT, signatures TEXT, title TEXT, noindex TEXT, page_sha256 TEXT,
  trace_sha256 TEXT, error TEXT, curl_rc INTEGER, client TEXT, user_agent TEXT, method_version TEXT,
  PRIMARY KEY(url, day));
CREATE TABLE IF NOT EXISTS robots(host TEXT, day TEXT, ts TEXT, status INTEGER, state TEXT, error TEXT,
  content_type TEXT, sha256 TEXT, trace_sha256 TEXT, last_modified TEXT, final_url TEXT, PRIMARY KEY(host, day));
CREATE TABLE IF NOT EXISTS rechecks(entity_id TEXT, url TEXT, day TEXT, ts TEXT, status TEXT, outcome TEXT,
  accessibility TEXT, active_block TEXT, indexability TEXT, engines_blocked TEXT, same_host INTEGER,
  robots_home_host TEXT, robots_home_state TEXT, robots_home_sha256 TEXT, robots_home_trace_sha256 TEXT,
  robots_section_host TEXT, robots_section_state TEXT, robots_section_sha256 TEXT, robots_section_trace_sha256 TEXT,
  page_sha256 TEXT, trace_sha256 TEXT, origin_id TEXT, method_version TEXT, section_status TEXT,
  section_outcome TEXT, PRIMARY KEY(entity_id, url, day));
CREATE TABLE IF NOT EXISTS confirmations(entity_id TEXT, url TEXT, updated TEXT, confirmation TEXT, status TEXT,
  outcome TEXT, since TEXT, ko_days TEXT, days_needed INTEGER, measures INTEGER, changed INTEGER,
  changed_from_first INTEGER, history TEXT, section_confirmation TEXT, section_status TEXT, section_outcome TEXT,
  PRIMARY KEY(entity_id, url));
CREATE TABLE IF NOT EXISTS ladder(url TEXT, day TEXT, ts TEXT, grp TEXT, attempts TEXT, accepted_by TEXT,
  active_block TEXT, trace_sha256 TEXT, judge TEXT, method_version TEXT, PRIMARY KEY(url, day));
CREATE TABLE IF NOT EXISTS residential_queue(url TEXT PRIMARY KEY, reason TEXT, source TEXT, queued TEXT,
  entities TEXT, detail TEXT);
"""


def work() -> Path:
    return atmap.WORK


def db_path(run: str) -> Path:
    return work() / f"recheck-{run}.sqlite"


def connect(run: str) -> sqlite3.Connection:
    p = db_path(run)
    p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(p, timeout=60, check_same_thread=False)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA busy_timeout=60000")
    c.executescript(SCHEMA)
    migrate(c)
    return c


ADDED_COLUMNS = {"rechecks": ("section_status", "section_outcome"),
                 "confirmations": ("section_confirmation", "section_status", "section_outcome")}


def migrate(c: sqlite3.Connection) -> None:
    """Colonne aggiunte dopo le prime misure del 1/12 (verdetto della sola sezione): si aggiungono e si ricalcolano
    dalle prove salvate (robots.txt della sezione dall'archivio, noindex e blocco dalla misura)."""
    added = False
    for table, cols in ADDED_COLUMNS.items():
        have = {r[1] for r in c.execute(f"PRAGMA table_info({table})")}
        for col in cols:
            if col not in have:
                c.execute(f"ALTER TABLE {table} ADD COLUMN {col} TEXT")
                added = True
    todo = c.execute("SELECT r.entity_id, r.url, r.day, r.accessibility, r.active_block, r.robots_section_sha256, "
                     "f.final_url, f.noindex, t.residential_scope FROM rechecks r JOIN fetches f ON f.url = r.url AND "
                     "f.day = r.day JOIN targets t ON t.entity_id = r.entity_id AND t.url = r.url "
                     "WHERE r.section_status IS NULL").fetchall()
    for eid, url, day, acc, act, rsha, final, noindex, scope in todo:
        text = None
        if rsha and blob_path(rsha).exists():
            text = blob_path(rsha).read_bytes().decode("utf-8")
        v = section_verdicts(text, final or url, json.loads(noindex or "[]"), act or "", acc)
        st, out = section_state(acc, v, scope or "")
        c.execute("UPDATE rechecks SET section_status=?, section_outcome=? WHERE entity_id=? AND url=? AND day=?",
                  (st, out, eid, url, day))
    rule = c.execute("SELECT value FROM meta WHERE key='confirm_rule'").fetchone()
    where = "" if (rule or [""])[0] != CONFIRM_RULE else "WHERE k.section_status IS NULL"
    stale = c.execute("SELECT t.* FROM targets t JOIN confirmations k ON k.entity_id = t.entity_id AND k.url = t.url "
                      + where).fetchall()
    if (rule or [""])[0] != CONFIRM_RULE:
        c.execute("INSERT OR REPLACE INTO meta VALUES('confirm_rule', ?)", (CONFIRM_RULE,))
        added = True
    cols = [d[1] for d in c.execute("PRAGMA table_info(targets)")]
    for row in stale:
        update_confirmation(c, dict(zip(cols, row)))
    if added or todo or stale:
        c.commit()


def utc_day(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).strftime("%Y-%m-%d")


def _host(u: str) -> str:
    return (urlsplit(u or "").hostname or "").lower()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


CODE_FILES = ("visibilita_pa/products/at/recheck.py", "visibilita_pa/products/at/map.py", "visibilita_pa/core/clients.py",
              "visibilita_pa/core/confirmation.py", "visibilita_pa/products/at/indexability.py",
              "visibilita_pa/core/probes/checks.py")


def code_commit() -> str:
    """Commit del codice che misura, con «+dirty» se i file della misura hanno modifiche non committate."""
    import subprocess
    try:
        head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=30).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", *CODE_FILES],
                               capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    return head + ("+dirty" if dirty else "")


def blob_path(sha: str) -> Path:
    return ARCHIVE_DIR / "blobs" / "sha256" / sha[:2] / sha[2:4] / sha


# --- stato e conferma (funzioni pure) -------------------------------------------------------------------------

def section_state(accessibility: str, verdicts: dict, residential_scope: str = "") -> tuple[str, str]:
    """(status, outcome) di una misura del ricontrollo; stessi codici di make_real_data.section_state più `at_not_live`
    (sezione che non risponde come sezione viva, outcome = accessibilità). Una sezione già vista bloccata ai datacenter
    dalla controprova resta `at_datacenter_blocked` finché il server è ancora respinto; se il server ora passa, lo stato
    si ricava dalla misura (il blocco è cessato, come «recovered» della controprova)."""
    if accessibility != "ok_reachable":
        if residential_scope == "datacenter_blocked" and accessibility not in NOT_A_BLOCK:
            return "at_datacenter_blocked", "datacenter_blocked"
        return "at_not_live", accessibility
    blocked = ix.engines_blocked(verdicts)
    waf = next((verdicts[i] for i in blocked if verdicts[i] in ix.ACTIVE_BLOCKS), "")
    if waf:
        return "at_browser_only", waf
    if blocked:
        return "at_not_indexable", verdicts[blocked[0]]
    return "at_compliant", "indexable"


def section_verdicts(robots_section: str | None, final_url: str, noindex: list, active_block: str,
                     accessibility: str) -> dict:
    """Verdetti della sola sezione (robots dell'host della sezione, noindex, blocchi): gli stessi ingressi della misura
    di novembre (cross-pvl), per confrontare like with like; la catena con l'host istituzionale è a parte."""
    return ix.indexability(robots_home=None, home_link_path="/", robots_section=robots_section,
                           section_path=urlsplit(final_url).path or "/", noindex_markers=noindex,
                           active_block=active_block, accessibility=accessibility, same_host=True)


def state_key(status: str, outcome: str) -> str:
    return f"{status}|{outcome}"


def is_network_key(key: str) -> bool:
    """Esito di rete o d'origine (regola dei 3 giorni): irraggiungibile, TLS, blocco per IP, bloccata ai datacenter."""
    status, _, outcome = key.partition("|")
    return status == "at_datacenter_blocked" or (status == "at_not_live" and outcome in NETWORK_ACCESS)


def confirm(rows: list[dict]) -> dict:
    """Conferma di una sezione dalle sue misure del ricontrollo (ordinate per ts)."""
    series = [(r["ts"], state_key(r["status"], r["outcome"])) for r in rows]
    c = confirmation.confirm_series(series, is_network_key, min_span_seconds=NETWORK_MIN_SPAN)
    if c["status"] == confirmation.CONFIRMED and is_network_key(c["outcome"]):
        c["status"] = SERVER_CONFIRMED  # dal solo server: «confermato» per il Monitor solo dopo la controprova da casa
    status, _, outcome = c["outcome"].partition("|")
    return c | {"status_code": status, "outcome_code": outcome}


# --- universo congelato ---------------------------------------------------------------------------------------

def load_home_hosts(entities: Path, perimeter: Path) -> dict[str, str]:
    """entity_id → host del sito istituzionale (IPA): ingressi dell'imbuto, poi perimetro dell'11/11."""
    out: dict[str, str] = {}
    if perimeter and perimeter.exists():
        with open(perimeter, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                site = (row.get("ipa_site") or "").strip()
                if site:
                    out[row["cf"]] = _host(site if "://" in site else "https://" + site)
    if entities and entities.exists():
        for e in json.loads(entities.read_text(encoding="utf-8")):
            u = (e.get("home_url") or "").strip()
            if u:
                out[e["entity_id"]] = _host(u if "://" in u else "https://" + u)
    return out


def section_rows(run_json: dict, home: dict[str, str]) -> list[dict]:
    """Una riga per (ente, URL); `sections` = risorse di run.json con quella coppia (uffici aggregati al padre con la
    stessa sezione): la copertura si conta sulle sezioni."""
    rows: dict[tuple[str, str], dict] = {}
    for e in run_json.get("entities") or []:
        eid = e["entity_id"]
        for r in (e.get("at") or {}).get("resources") or []:
            if r.get("kind") != "at_section" or not r.get("url"):
                continue
            if (eid, r["url"]) in rows:
                rows[(eid, r["url"])]["sections"] += 1
                continue
            rows[(eid, r["url"])] = {
                "sections": 1, "entity_id": eid, "url": r["url"], "resource_id": r.get("resource_id", ""),
                "host": r.get("host") or _host(r["url"]), "home_host": home.get(eid, ""),
                "discovered_via": r.get("discovered_via", ""), "rule": r.get("rule", ""),
                "first_status": r.get("status", ""), "first_outcome": r.get("outcome", ""),
                "first_measured_on": r.get("measured_on", ""), "first_page_sha256": r.get("page_sha256", ""),
                "first_robots_sha256": r.get("robots_sha256", ""),
                "residential_scope": "datacenter_blocked" if r.get("status") == "at_datacenter_blocked" else ""}
    return list(rows.values())


def ladder_rows(run_json: dict, maps_db: Path) -> dict[str, dict]:
    """Bersagli della scala: sezioni `datacenter_blocked` della mappa cross-pvl (controprova da casa del 24/11) e
    sezioni «solo browser» (run.json e mappa). url → {grp, entities, source}."""
    out: dict[str, dict] = {}

    def add(url, grp, eid, source):
        d = out.setdefault(url, {"grp": grp, "entities": set(), "source": set()})
        if grp == "datacenter_blocked":
            d["grp"] = grp
        d["entities"].add(eid)
        d["source"].add(source)
    if maps_db and maps_db.exists():
        c = sqlite3.connect(f"file:{maps_db}?mode=ro", uri=True)
        for eid, data in c.execute("SELECT entity_id, data FROM maps"):
            for r in json.loads(data).get("resources") or []:
                if r.get("kind") != "at_section":
                    continue
                if (r.get("residential") or {}).get("access_scope") == "datacenter_blocked":
                    add(r["url"], "datacenter_blocked", eid, "cross-pvl")
                elif (r.get("indexability") or {}).get("Googlebot") in ix.ACTIVE_BLOCKS:
                    add(r["url"], "browser_only", eid, "cross-pvl")
        c.close()
    for e in run_json.get("entities") or []:
        for r in (e.get("at") or {}).get("resources") or []:
            if r.get("kind") == "at_section" and r.get("status") == "at_browser_only":
                add(r["url"], "browser_only", e["entity_id"], "run.json")
    return {u: {"grp": d["grp"], "entities": sorted(d["entities"]), "source": sorted(d["source"])}
            for u, d in out.items()}


def cmd_init(a) -> int:
    c = connect(a.run)
    if c.execute("SELECT count(*) FROM targets").fetchone()[0] and not a.force:
        print(f"{now_utc()} universo già congelato in {db_path(a.run)} (--force per aggiungere)", flush=True)
        return 0
    run_json_path, ent_path = Path(a.run_json), Path(a.entities)
    run_json = json.loads(run_json_path.read_text(encoding="utf-8"))
    home = load_home_hosts(ent_path, Path(a.perimeter))
    rows = section_rows(run_json, home)
    lad = ladder_rows(run_json, Path(a.maps))
    cols = ("entity_id", "url", "resource_id", "host", "home_host", "discovered_via", "rule", "first_status",
            "first_outcome", "first_measured_on", "first_page_sha256", "first_robots_sha256", "residential_scope",
            "sections")
    c.executemany(f"INSERT OR IGNORE INTO targets({','.join(cols)}) VALUES({','.join('?' * len(cols))})",
                  [tuple(r[k] for k in cols) for r in rows])
    c.executemany("INSERT OR IGNORE INTO ladder_targets VALUES(?,?,?,?)",
                  [(u, d["grp"], json.dumps(d["entities"]), ",".join(d["source"])) for u, d in lad.items()])
    meta = {"run_id": f"at-map-recheck-{a.run}", "method_version": METHOD, "created": now_utc(),
            "run_json": str(run_json_path), "run_json_sha256": sha256_file(run_json_path),
            "run_json_generated": run_json.get("generated", ""), "run_json_run_id": run_json.get("run_id", ""),
            "entities_file": str(ent_path), "entities_sha256": sha256_file(ent_path) if ent_path.exists() else "",
            "maps_db": str(a.maps), "user_agent": UA_BOT, "client": "checks.curl", "days": str(a.days)}
    for k, v in meta.items():
        c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, v))
    c.commit()
    n_t, n_u, n_s = c.execute("SELECT count(*), count(DISTINCT url), sum(sections) FROM targets").fetchone()
    no_home = c.execute("SELECT count(*) FROM targets WHERE home_host=''").fetchone()[0]
    print(json.dumps({"targets": n_t, "urls": n_u, "sections": n_s, "no_home_host": no_home,
                      "ladder": dict(Counter(d["grp"] for d in lad.values()))}, ensure_ascii=False), flush=True)
    return 0


# --- rinvio degli host in coda all'imbuto ---------------------------------------------------------------------

def funnel_running(run: str = "full-2026-12") -> bool:
    """Vero se un processo `discovery run --run <run>` (L0-L4 dell'imbuto) è vivo, di qualunque utente."""
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            cmd = (d / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if "products.at.discovery run" in cmd and f"--run {run}" in cmd:
            return True
    return False


def _hosts_in(value) -> set[str]:
    """Host degli URL in un valore dell'imbuto (stringa, lista, dict annidati)."""
    out: set[str] = set()
    if isinstance(value, str):
        v = value.strip()
        if v.startswith(("http://", "https://")) or (v and "://" not in v and "." in v and " " not in v and "/" not in v[:1]):
            h = _host(v if "://" in v else "https://" + v)
            if h and "." in h:
                out.add(h)
    elif isinstance(value, list):
        for x in value:
            out |= _hosts_in(x)
    elif isinstance(value, dict):
        for k in ("url", "final_url", "at_url"):
            if k in value:
                out |= _hosts_in(value[k])
        for k in ("candidates",):
            if k in value:
                out |= _hosts_in(value[k])
    return out


def funnel_pending_hosts(discovery_db: Path = DISCOVERY_DB, run: str = "full-2026-12", running=funnel_running,
                         now: datetime | None = None, recent_seconds: int = FUNNEL_RECENT_SECONDS) -> set[str] | None:
    """Host che l'imbuto deve ancora visitare o sta visitando: home, `known_at` e `l190_url` degli enti del run senza
    esito, più gli host dei tentativi degli ultimi `recent_seconds` (url, final_url, at_url, candidati: le piattaforme
    che l'imbuto scopre strada facendo). None = nessun rinvio: DB assente, `.finished` presente, oppure nessun
    processo dell'imbuto vivo (un imbuto fermato non blocca il ricontrollo)."""
    if (discovery_db.parent / f"{run}.finished").exists() or not discovery_db.exists() or not running(run):
        return None
    try:
        c = sqlite3.connect(f"file:{discovery_db}?mode=ro", uri=True, timeout=30)
        rows = c.execute("SELECT e.data FROM entities e LEFT JOIN entity_status s ON s.run = e.run AND "
                         "s.entity_id = e.entity_id WHERE e.run = ? AND s.entity_id IS NULL", (run,)).fetchall()
        since = ((now or datetime.now(timezone.utc)) - timedelta(seconds=recent_seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
        recent = []
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='attempts'").fetchone():
            recent = c.execute("SELECT url, final_url, at_url, detail FROM attempts WHERE run = ? AND ts >= ?",
                               (run, since)).fetchall()
        c.close()
    except sqlite3.Error as exc:
        print(f"{now_utc()} coda dell'imbuto non leggibile ({exc}): rinvio di tutto per prudenza", flush=True)
        return {"*"}
    out: set[str] = set()
    for (data,) in rows:
        try:
            e = json.loads(data)
        except ValueError:
            continue
        for k in ("home_url", "known_at", "l190_url"):
            out |= _hosts_in(e.get(k) or "")
    for url, final_url, at_url, detail in recent:
        out |= _hosts_in([url or "", final_url or "", at_url or ""])
        try:
            out |= _hosts_in(json.loads(detail or "{}"))
        except ValueError:
            pass
    return out


def warm_keys(pacer: Pacer, hosts, workers: int = 32) -> None:
    hosts = [h for h in set(hosts) if h]
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(pacer.key_for, hosts))


class Stopper:
    def __init__(self, stop_file: Path):
        self.stop_file = stop_file
        self.flag = threading.Event()

    def install(self):
        def handler(signum, frame):
            print(f"{now_utc()} segnale {signum}: chiudo dopo l'URL in corso", flush=True)
            self.flag.set()
        signal.signal(signal.SIGTERM, handler)
        signal.signal(signal.SIGINT, handler)

    def stopped(self) -> bool:
        if not self.flag.is_set() and self.stop_file.exists():
            print(f"{now_utc()} trovato {self.stop_file}: chiudo", flush=True)
            self.flag.set()
        return self.flag.is_set()


def single_instance(path: Path):
    """Lock esclusivo per tutta la vita del processo (None se un altro processo lo tiene)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o664)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return None
    return fd


# --- misura ---------------------------------------------------------------------------------------------------

class RobotsDay:
    """robots.txt per host e giorno UTC: una lettura al giorno per host, registrata nella tabella `robots`."""

    def __init__(self, pacer, write):
        self.pacer, self.write = pacer, write
        self.cache: dict[str, dict] = {}
        self.locks: dict[str, threading.Lock] = defaultdict(threading.Lock)
        self.guard = threading.Lock()
        self.day = ""

    def get(self, host: str, day: str) -> dict:
        with self.guard:
            if day != self.day:
                self.cache, self.day = {}, day
            lk = self.locks[host]
        with lk:
            with self.guard:
                if host in self.cache and self.day == day:
                    return self.cache[host]
            d = atmap.fetch_robots_full(self.pacer, host, {})
            with self.guard:
                if self.day == day:
                    self.cache[host] = d
            self.write("INSERT OR REPLACE INTO robots VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (host, day, d["ts"], d["status"], d["state"], d["error"], d["content_type"], d["sha256"],
                        d["trace_sha256"], d["last_modified"], d["final_url"]))
            return d


def measure_url(url: str, targets: list[dict], pacer, robots: RobotsDay, day: str) -> tuple[dict, list[dict]]:
    """Una misura di un URL (stesso client e UA della prima misura) e i verdetti per ogni ente che lo cita."""
    with pacer(_host(url)):
        r = checks.curl(url, UA_BOT)
    trace = atmap.ensure_trace(r, url)
    ts = now_utc()
    final = r.get("finale") or url
    acc, act = atmap.access_outcome(r), atmap.active_block(r)
    if acc == "ok_reachable" and rules.resource_rule(final) in rules.NOT_A_SECTION:
        acc = "not_at_section"
    sec_host = _host(final)
    rb_sec = robots.get(sec_host, day) if sec_host else None
    fetch = {"url": url, "day": day, "ts": ts, "final_url": final, "http_status": r.get("status"),
             "accessibility": acc, "active_block": act, "signatures": json.dumps(r.get("firme") or [], ensure_ascii=False),
             "title": (r.get("titolo") or "")[:160], "noindex": json.dumps(r.get("noindex") or [], ensure_ascii=False),
             "page_sha256": r.get("sha256_corpo") or "", "trace_sha256": trace, "error": (r.get("errore") or "")[:300],
             "curl_rc": r.get("codice_curl"), "client": "bot", "user_agent": UA_BOT, "method_version": METHOD}
    out = []
    for t in targets:
        hh = t.get("home_host") or ""
        same = bool(hh) and hh == sec_host
        rb_home = rb_sec if same else (robots.get(hh, day) if hh else None)
        verdicts = ix.indexability(robots_home=(rb_home or {}).get("text"), home_link_path="/",
                                   robots_section=(rb_sec or {}).get("text"),
                                   section_path=urlsplit(final).path or "/", noindex_markers=r.get("noindex") or [],
                                   active_block=act, accessibility=acc, same_host=same)
        status, outcome = section_state(acc, verdicts, t.get("residential_scope") or "")
        sv = section_verdicts((rb_sec or {}).get("text"), final, r.get("noindex") or [], act, acc)
        s_status, s_outcome = section_state(acc, sv, t.get("residential_scope") or "")
        out.append({"section_status": s_status, "section_outcome": s_outcome,
                    "entity_id": t["entity_id"], "url": url, "day": day, "ts": ts, "status": status, "outcome": outcome,
                    "accessibility": acc, "active_block": act,
                    "indexability": json.dumps(verdicts, ensure_ascii=False, sort_keys=True),
                    "engines_blocked": ",".join(ix.engines_blocked(verdicts)), "same_host": int(same),
                    "robots_home_host": hh, "robots_home_state": (rb_home or {}).get("state", "no_home_host"),
                    "robots_home_sha256": (rb_home or {}).get("sha256", ""),
                    "robots_home_trace_sha256": (rb_home or {}).get("trace_sha256", ""),
                    "robots_section_host": sec_host, "robots_section_state": (rb_sec or {}).get("state", ""),
                    "robots_section_sha256": (rb_sec or {}).get("sha256", ""),
                    "robots_section_trace_sha256": (rb_sec or {}).get("trace_sha256", ""),
                    "page_sha256": r.get("sha256_corpo") or "", "trace_sha256": trace, "origin_id": "server",
                    "method_version": METHOD})
    return fetch, out


FETCH_COLS = ("url", "day", "ts", "final_url", "http_status", "accessibility", "active_block", "signatures", "title",
              "noindex", "page_sha256", "trace_sha256", "error", "curl_rc", "client", "user_agent", "method_version")
RECHECK_COLS = ("entity_id", "url", "day", "ts", "status", "outcome", "accessibility", "active_block", "indexability",
                "engines_blocked", "same_host", "robots_home_host", "robots_home_state", "robots_home_sha256",
                "robots_home_trace_sha256", "robots_section_host", "robots_section_state", "robots_section_sha256",
                "robots_section_trace_sha256", "page_sha256", "trace_sha256", "origin_id", "method_version",
                "section_status", "section_outcome")


HISTORY_COLS = ("ts", "day", "status", "outcome", "section_status", "section_outcome", "page_sha256", "trace_sha256",
                "robots_section_sha256", "robots_home_sha256", "robots_home_state")


def update_confirmation(c: sqlite3.Connection, t: dict) -> dict:
    """Conferma della catena (con il robots dell'host istituzionale) e della sola sezione; `changed_from_first`
    confronta la sola sezione con la misura di novembre (stessi ingressi)."""
    rows = [dict(zip(HISTORY_COLS, x)) for x in c.execute(
        f"SELECT {', '.join(HISTORY_COLS)} FROM rechecks WHERE entity_id=? AND url=? ORDER BY ts",
        (t["entity_id"], t["url"]))]
    if not rows:
        return {}
    k = confirm(rows)
    ks = confirm([{"ts": r["ts"], "status": r["section_status"] or r["status"],
                   "outcome": r["section_outcome"] or r["outcome"]} for r in rows])
    first = {"status": t.get("first_status", ""), "outcome": t.get("first_outcome", ""),
             "measured_on": t.get("first_measured_on", ""), "page_sha256": t.get("first_page_sha256", ""),
             "robots_sha256": t.get("first_robots_sha256", "")}
    changed_first = int(bool(first["status"]) and
                        (first["status"], first["outcome"]) != (ks["status_code"], ks["outcome_code"]))
    c.execute("INSERT OR REPLACE INTO confirmations(entity_id, url, updated, confirmation, status, outcome, since, "
              "ko_days, days_needed, measures, changed, changed_from_first, history, section_confirmation, "
              "section_status, section_outcome) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (t["entity_id"], t["url"], now_utc(), k["status"], k["status_code"], k["outcome_code"], k["since"],
               ",".join(k["ko_days"]), k["days_needed"], k["measures"], int(k["changed"]), changed_first,
               json.dumps({"first": first, "rechecks": rows}, ensure_ascii=False), ks["status"], ks["status_code"],
               ks["outcome_code"]))
    return k


def due_urls(c: sqlite3.Connection, urls: list[str], day: str, days: int, now: datetime,
             min_gap: float = confirmation.MIN_GAP_SECONDS, network_gap: float = NETWORK_MIN_GAP) -> list[str]:
    """URL da misurare oggi (una misura per giorno UTC):
    - meno di `days` giorni misurati, oppure una conferma ancora aperta (`ko_provisional`, `measured`) per uno degli
      enti che lo citano: i cambi del 2° o 3° giorno arrivano anche loro a conferma (il limite è `--max-span`);
    - ultima misura ≥ 60 min fa, ≥ `network_gap` (12 h) se l'esito attuale è di rete."""
    seen: dict[str, tuple[set, str]] = {}
    for url, d, ts in c.execute("SELECT url, day, ts FROM fetches"):
        s, last = seen.get(url, (set(), ""))
        s.add(d)
        seen[url] = (s, max(last, ts))
    open_: set[str] = set()
    net: set[str] = set()
    for url, conf, status, outcome in c.execute("SELECT url, confirmation, status, outcome FROM confirmations"):
        if conf in OPEN_CONFIRMATIONS:
            open_.add(url)
        if is_network_key(state_key(status or "", outcome or "")):
            net.add(url)
    now_s = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for u in urls:
        s, last = seen.get(u, (set(), ""))
        if day in s or (len(s) >= days and u not in open_):
            continue
        gap = network_gap if u in net else min_gap
        if last and confirmation.seconds_between(last, now_s) < gap:
            continue
        out.append(u)
    return out


def cmd_run(a) -> int:
    lock = single_instance(work() / f"recheck-{a.run}.lock")
    if lock is None:
        print(f"{now_utc()} un altro recheck {a.run} è in corso: esco", flush=True)
        return 1
    (work() / f"recheck-{a.run}.pid").write_text(f"{os.getpid()}\n")
    stop = Stopper(work() / f"recheck-{a.run}.stop")
    stop.install()
    c = connect(a.run)
    wl = threading.Lock()

    def write(sql, args=()):
        with wl:
            c.execute(sql, args)
            c.commit()
    targets: dict[str, list[dict]] = defaultdict(list)
    cols = [d[1] for d in c.execute("PRAGMA table_info(targets)")]
    for row in c.execute("SELECT * FROM targets"):
        t = dict(zip(cols, row))
        targets[t["url"]].append(t)
    if not targets:
        print(f"{now_utc()} nessun bersaglio: lanciare prima `recheck init`", flush=True)
        return 2
    urls = sorted(targets)
    first_day = c.execute("SELECT value FROM meta WHERE key='first_day'").fetchone()
    if not first_day:
        write("INSERT OR REPLACE INTO meta VALUES('first_day', ?)", (utc_day(),))
        first_day = (utc_day(),)
    last_day = (datetime.fromisoformat(first_day[0]) + timedelta(days=a.max_span - 1)).strftime("%Y-%m-%d")
    pacer = Pacer(job=f"at-map recheck {a.run}")
    robots = RobotsDay(pacer, write)
    homes = {t["home_host"] for ts_ in targets.values() for t in ts_ if t["home_host"]}
    write("INSERT OR REPLACE INTO meta VALUES(?, ?)", (f"run_start:{now_utc()}",
                                                       json.dumps({"pid": os.getpid(), "code_commit": code_commit(),
                                                                   "method_version": METHOD, "days": a.days})))
    print(f"{now_utc()} recheck {a.run}: {sum(map(len, targets.values()))} sezioni, {len(urls)} URL, "
          f"{len(homes)} host istituzionali; giorni {a.days}, ultimo giorno utile {last_day}; pid {os.getpid()}",
          flush=True)
    warm_keys(pacer, [_host(u) for u in urls] + list(homes))
    done_n = [0]
    failed: Counter = Counter()  # (url, giorno) -> eccezioni: dopo MAX_FAILURES l'URL aspetta il giorno dopo
    cooldown: dict[str, float] = {}  # chiave del Pacer (IP) -> monotonic fino a cui non si tocca (429/509)
    while not stop.stopped():
        now = datetime.now(timezone.utc)
        day = utc_day(now)
        if day > last_day:
            print(f"{now_utc()} oltre l'ultimo giorno utile {last_day}: chiudo", flush=True)
            # periodo chiuso: il ricontrollo è finito anche con conferme aperte (restano tali); senza il marcatore il
            # watchdog lo riavviava ogni 30 minuti (8/12/2026)
            (work() / f"recheck-{a.run}.finished").write_text(f"{now_utc()} periodo chiuso ({last_day})\n")
            break
        with wl:
            todo = [u for u in due_urls(c, urls, day, a.days, now) if failed[(u, day)] < MAX_FAILURES]
            left = len(todo)
            if not todo:
                per_url = dict(c.execute("SELECT url, count(DISTINCT day) FROM fetches GROUP BY url").fetchall())
                open_ = {u for (u,) in c.execute("SELECT DISTINCT url FROM confirmations WHERE confirmation IN (?, ?)",
                                                 OPEN_CONFIRMATIONS)}
                left = sum(1 for u in urls if per_url.get(u, 0) < a.days or u in open_)
        if not todo:
            if left == 0:
                (work() / f"recheck-{a.run}.finished").write_text(now_utc() + "\n")
                print(f"{now_utc()} recheck {a.run}: tutti gli URL hanno {a.days} giorni e conferme chiuse. Fine.",
                      flush=True)
                break
            print(f"{now_utc()} giorno {day} completo; {left} URL aspettano un altro giorno UTC o le ore minime "
                  f"fra due misure", flush=True)
            # le 12 ore fra due misure di un esito di rete possono scadere nello stesso giorno: si ricontrolla spesso
            _sleep(stop, min(DEFER_POLL, _seconds_to_next_day(now) + 60))
            continue
        pending = funnel_pending_hosts(Path(a.discovery_db), a.discovery_run) if a.defer_funnel else None
        busy: set[str] = set()
        if pending == {"*"}:
            busy = {"*"}
        elif pending:
            warm_keys(pacer, pending)
            busy = {pacer.key_for(h) for h in pending}
        groups: dict[str, list[str]] = defaultdict(list)
        deferred = cooling = 0
        mono = time.monotonic()
        for u in todo:
            k = pacer.key_for(_host(u))
            # anche il robots.txt dell'host istituzionale di ogni ente: è la home che l'imbuto sta visitando
            keys = {k} | {pacer.key_for(t["home_host"]) for t in targets[u] if t["home_host"]}
            if "*" in busy or keys & busy:
                deferred += 1
                continue
            if cooldown.get(k, 0) > mono or cooldown.get("host:" + _host(u), 0) > mono:
                cooling += 1
                continue
            groups[k].append(u)
        write("INSERT OR REPLACE INTO meta VALUES('last_cycle', ?)",
              (json.dumps({"ts": now_utc(), "day": day, "todo": len(todo), "deferred": deferred,
                           "rate_cooldown": cooling, "groups": len(groups),
                           "funnel_pending_hosts": len(pending or ())}),))
        print(f"{now_utc()} giorno {day}: {len(todo)} URL da misurare, {deferred} rinviati (host in coda "
              f"all'imbuto), {cooling} in pausa per limite di traffico, {len(groups)} gruppi per IP", flush=True)
        if not groups:
            _sleep(stop, DEFER_POLL)
            continue
        deadline = _seconds_to_next_day(now) + time.monotonic()

        def work_group(group: list[str]) -> None:
            for u in group:
                if stop.stopped() or time.monotonic() >= deadline:
                    return
                if cooldown.get("host:" + _host(u), 0) > time.monotonic():
                    continue  # sito in pausa per 509 in questo stesso giro
                try:
                    fetch, recs = measure_url(u, targets[u], pacer, robots, day)
                except Exception as exc:  # noqa: BLE001 - un URL difettoso non ferma il giro
                    failed[(u, day)] += 1
                    print(f"{now_utc()} errore su {u}: {type(exc).__name__}: {exc}"[:400], flush=True)
                    continue
                with wl:
                    c.execute(f"INSERT OR REPLACE INTO fetches({','.join(FETCH_COLS)}) VALUES"
                              f"({','.join('?' * len(FETCH_COLS))})", tuple(fetch[k] for k in FETCH_COLS))
                    for rec in recs:
                        c.execute(f"INSERT OR REPLACE INTO rechecks({','.join(RECHECK_COLS)}) VALUES"
                                  f"({','.join('?' * len(RECHECK_COLS))})", tuple(rec[k] for k in RECHECK_COLS))
                    for t in targets[u]:
                        update_confirmation(c, t)
                    c.commit()
                    done_n[0] += 1
                    if done_n[0] % 200 == 0:
                        print(f"{now_utc()} {done_n[0]} misure in questo processo; ultimo {u} -> "
                              f"{fetch['accessibility']}", flush=True)
                if fetch["accessibility"] == "rate_limited":
                    if fetch.get("http_status") == 509:
                        # 509 = banda del singolo sito esaurita (hosting condiviso): si ferma solo quel sito, non
                        # l'IP con decine di altre scuole (5/12: 963 URL fermi a una misura all'ora)
                        cooldown["host:" + _host(u)] = time.monotonic() + RATE_COOLDOWN
                        print(f"{now_utc()} limite di traffico da {_host(u)} (HTTP 509): pausa di "
                              f"{RATE_COOLDOWN // 60} minuti per questo sito", flush=True)
                        continue
                    # 429: l'IP chiede di rallentare: il gruppo si ferma e torna dopo RATE_COOLDOWN
                    cooldown[pacer.key_for(_host(u))] = time.monotonic() + RATE_COOLDOWN
                    print(f"{now_utc()} limite di traffico da {_host(u)} (HTTP {fetch['http_status']}): pausa di "
                          f"{RATE_COOLDOWN // 60} minuti per il suo IP", flush=True)
                    return
        with ThreadPoolExecutor(a.parallel) as ex:
            list(ex.map(work_group, sorted(groups.values(), key=len, reverse=True)))
        if (deferred or cooling) and not stop.stopped():
            _sleep(stop, 60)
    try:
        (work() / f"recheck-{a.run}.pid").unlink()
    except OSError:
        pass
    print(f"{now_utc()} recheck {a.run}: uscita, {done_n[0]} misure in questo processo", flush=True)
    return 0


def _seconds_to_next_day(now: datetime) -> float:
    nxt = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return (nxt - now).total_seconds()


def _sleep(stop: Stopper, seconds: float) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end and not stop.stopped():
        time.sleep(min(30, max(0.0, end - time.monotonic())))


# --- scala dal server -----------------------------------------------------------------------------------------

def ladder_record(url: str, grp: str, attempts: list[dict], day: str) -> dict:
    for at in attempts:  # pagina accettata dal browser headless: il corpo diventa la prova
        if not at.get("traccia_sha256") and at.get("_html"):
            at["traccia_sha256"] = store_blob(at["_html"].encode())
        if not at.get("traccia_sha256"):
            at["traccia_sha256"] = store_blob(json.dumps({"url": url, "client": at.get("client"),
                                                          "status": at.get("status"), "errore": at.get("errore") or "",
                                                          "ts": now_utc()}, sort_keys=True).encode())
    s = clients.summary(attempts)
    # chiavi del tentativo come in clients.summary (ereditate da checks.curl), più la prova con nome inglese
    keep = ("client", "status", "kind", "accepted", "firme", "titolo", "errore", "finale", "sha256_corpo",
            "block_title", "judge")
    rows = [{k: at.get(k) for k in keep} | {"trace_sha256": at["traccia_sha256"]} for at in attempts]
    return {"url": url, "day": day, "ts": now_utc(), "grp": grp, "attempts": json.dumps(rows, ensure_ascii=False),
            "accepted_by": s["accepted_by"], "active_block": s["active_block"],
            "trace_sha256": attempts[-1]["traccia_sha256"], "judge": clients.JUDGE, "method_version": METHOD}


def queue_reason_ladder(grp: str, rec: dict) -> str:
    """Perché un esito della scala va nella coda residenziale ('' = no)."""
    if rec["active_block"] == "blocked_waf_ip":
        return "server_ladder_blocked_waf_ip"
    if grp == "datacenter_blocked" and not rec["accepted_by"] and rec["active_block"] in ("unreachable", "tls_error",
                                                                                         "not_decidable"):
        return f"server_ladder_{rec['active_block']}"
    return ""


def cmd_ladder(a) -> int:
    lock = single_instance(work() / f"ladder-{a.run}.lock")
    if lock is None:
        print(f"{now_utc()} un'altra scala {a.run} è in corso: esco", flush=True)
        return 1
    (work() / f"ladder-{a.run}.pid").write_text(f"{os.getpid()}\n")
    stop = Stopper(work() / f"recheck-{a.run}.stop")
    stop.install()
    c = connect(a.run)
    wl = threading.Lock()
    todo_all = {u: (g, ents) for u, g, ents in c.execute("SELECT url, grp, entities FROM ladder_targets")}
    if not todo_all:
        print(f"{now_utc()} nessun bersaglio della scala: lanciare prima `recheck init`", flush=True)
        return 2
    pacer = Pacer(job=f"at-map ladder-recheck {a.run}")
    c.execute("INSERT OR REPLACE INTO meta VALUES(?, ?)", (f"ladder_start:{now_utc()}",
                                                           json.dumps({"pid": os.getpid(), "code_commit": code_commit(),
                                                                       "method_version": METHOD})))
    c.commit()
    warm_keys(pacer, [_host(u) for u in todo_all])
    failed: Counter = Counter()
    n = [0]
    try:
        while not stop.stopped():
            todo_all = {u: (g, ents) for u, g, ents in c.execute("SELECT url, grp, entities FROM ladder_targets")}
            done = {u for (u,) in c.execute("SELECT url FROM ladder")}
            todo = [u for u in todo_all if u not in done and failed[u] < MAX_FAILURES]
            if not todo and len(done) < len(todo_all):
                print(f"{now_utc()} scala: {len(todo_all) - len(done)} URL in errore dello strumento: chiudo", flush=True)
                break
            if not todo:
                (work() / f"ladder-{a.run}.finished").write_text(now_utc() + "\n")
                print(f"{now_utc()} scala dal server: {len(todo_all)} URL su {len(todo_all)}. Fine.", flush=True)
                break
            pending = funnel_pending_hosts(Path(a.discovery_db), a.discovery_run) if a.defer_funnel else None
            busy = {"*"} if pending == {"*"} else set()
            if pending and pending != {"*"}:
                warm_keys(pacer, pending)
                busy = {pacer.key_for(h) for h in pending}
            groups: dict[str, list[str]] = defaultdict(list)
            deferred = 0
            for u in todo:
                k = pacer.key_for(_host(u))
                if "*" in busy or k in busy:
                    deferred += 1
                else:
                    groups[k].append(u)
            print(f"{now_utc()} scala: {len(todo)} URL da fare, {deferred} rinviati, {len(groups)} gruppi", flush=True)
            if not groups:
                _sleep(stop, DEFER_POLL)
                continue

            def ladder_one(u, get_pw):
                grp, ents = todo_all[u]
                try:
                    with pacer(_host(u)):
                        first = clients.judge_served(clients.normalize("bot", checks.curl(u, UA_BOT)))
                    attempts = clients.run_ladder_served(u, pacer, pw=None if first["accepted"] else get_pw(),
                                                         clients=LADDER_CLIENTS, first=first)
                    rec = ladder_record(u, grp, attempts, utc_day())
                except Exception as exc:  # noqa: BLE001 - un URL difettoso non ferma la scala
                    failed[u] += 1
                    print(f"{now_utc()} scala, errore su {u}: {type(exc).__name__}: {exc}"[:400], flush=True)
                    return
                reason = queue_reason_ladder(grp, rec)
                with wl:
                    c.execute("INSERT OR REPLACE INTO ladder VALUES(?,?,?,?,?,?,?,?,?,?)",
                              tuple(rec[k] for k in ("url", "day", "ts", "grp", "attempts", "accepted_by",
                                                     "active_block", "trace_sha256", "judge", "method_version")))
                    if reason:
                        c.execute("INSERT OR REPLACE INTO residential_queue VALUES(?,?,?,?,?,?)",
                                  (u, reason, "ladder-recheck", now_utc(), ents,
                                   json.dumps({"grp": grp, "active_block": rec["active_block"]})))
                    c.commit()
                    n[0] += 1
                    if n[0] % 50 == 0:
                        print(f"{now_utc()} scala: {n[0]} URL; ultimo {u} -> {rec['accepted_by'] or '-'} "
                              f"{rec['active_block'] or ''}", flush=True)

            def work_group(group):
                box: dict = {}

                def get_pw():  # un Playwright per gruppo (filo), chiuso alla fine del gruppo
                    if "pw" not in box:
                        from playwright.sync_api import sync_playwright
                        box["pw"] = sync_playwright().start()
                    return box["pw"]
                try:
                    for u in group:
                        if stop.stopped():
                            return
                        ladder_one(u, get_pw)
                finally:
                    if "pw" in box:
                        try:
                            box["pw"].stop()
                        except Exception:  # noqa: BLE001
                            pass

            with ThreadPoolExecutor(a.parallel) as ex:
                list(ex.map(work_group, sorted(groups.values(), key=len, reverse=True)))
            if deferred and not stop.stopped():
                _sleep(stop, 60)
    finally:
        try:
            (work() / f"ladder-{a.run}.pid").unlink()
        except OSError:
            pass
    return 0


def cmd_add_ladder(a) -> int:
    """Aggiunge URL ai bersagli della scala (per esempio i casi dell'issue #1, R45 e R46, che non sono tutti fra le
    sezioni `datacenter_blocked`). Gli URL già presenti restano come sono; la scala in corso li prende al giro dopo."""
    c = connect(a.run)
    ents = defaultdict(set)
    for eid, url in c.execute("SELECT entity_id, url FROM targets"):
        ents[url].add(eid)
    added = 0
    for u in a.urls:
        if not u.startswith(("http://", "https://")):
            print(f"{now_utc()} non è un URL: {u}", flush=True)
            return 2
        cur = c.execute("INSERT OR IGNORE INTO ladder_targets VALUES(?,?,?,?)",
                        (u, a.grp, json.dumps(sorted(ents.get(u, ()))), a.source))
        added += cur.rowcount
    c.execute("INSERT OR REPLACE INTO meta VALUES(?, ?)", (f"ladder_added:{now_utc()}",
                                                           json.dumps({"source": a.source, "grp": a.grp,
                                                                       "urls": a.urls, "added": added})))
    c.commit()
    print(json.dumps({"added": added, "already": len(a.urls) - added,
                      "ladder_targets": c.execute("SELECT count(*) FROM ladder_targets").fetchone()[0]}), flush=True)
    return 0


# --- coda residenziale (solo la lista), stato, verifica -------------------------------------------------------

def cmd_queue(a) -> int:
    """Lista per la coda residenziale: candidati `blocked_waf_ip` della scala, sezioni con esito di rete o d'origine
    all'ultima misura (servono anche da casa per dirsi confermate). Si scrive soltanto: la coda parte con l'ok di Fabio
    (D8/D14), uno slot di core/tunnel.py e la finestra 00-07."""
    c = connect(a.run)
    rows = {}
    for u, reason, source, queued, ents, detail in c.execute("SELECT * FROM residential_queue"):
        rows[u] = {"url": u, "reason": reason, "source": source, "queued": queued, "entities": json.loads(ents or "[]")}
    for eid, url, conf, status, outcome, ko_days in c.execute(
            "SELECT entity_id, url, confirmation, status, outcome, ko_days FROM confirmations"):
        if is_network_key(state_key(status, outcome)) and status != "at_datacenter_blocked":
            d = rows.setdefault(url, {"url": url, "reason": f"server_{outcome}_{conf}", "source": "recheck",
                                      "queued": now_utc(), "entities": []})
            if eid not in d["entities"]:
                d["entities"].append(eid)
    mq = atmap.residential_queue_path()
    if mq.exists():
        for ln in mq.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(ln)
            except ValueError:
                continue
            rows.setdefault(rec["url"], {"url": rec["url"], "reason": f"map_{rec.get('reason')}", "source": "map",
                                         "queued": rec.get("queued", ""), "entities": []})
    out = work() / f"recheck-{a.run}-residential-queue.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["url", "host", "reason", "source", "queued", "entities"])
        for u in sorted(rows):
            d = rows[u]
            w.writerow([u, _host(u), d["reason"], d["source"], d["queued"], " ".join(sorted(d["entities"]))])
    hosts = {_host(u) for u in rows}
    summary = {"file": str(out), "urls": len(rows), "hosts": len(hosts),
               "by_reason": dict(Counter(d["reason"] for d in rows.values()).most_common()),
               "requests_max": 3 * len(rows),
               "note": "solo la lista: la coda via casa NON parte senza l'ok di Fabio (D8 g, D14)"}
    print(json.dumps(summary, ensure_ascii=False, indent=1), flush=True)
    return 0


def stats(c: sqlite3.Connection) -> dict:
    n_sec, n_url, n_pairs = c.execute("SELECT sum(sections), count(DISTINCT url), count(*) FROM targets").fetchone()
    n_sec = n_sec or 0
    measured = c.execute("SELECT COALESCE(sum(t.sections), 0) FROM targets t WHERE EXISTS (SELECT 1 FROM rechecks r "
                         "WHERE r.entity_id = t.entity_id AND r.url = t.url)").fetchone()[0]
    by_days = Counter(n for (n,) in c.execute("SELECT count(DISTINCT day) FROM rechecks GROUP BY entity_id, url"))
    conf = Counter(c.execute("SELECT confirmation FROM confirmations").fetchall())
    status = Counter(c.execute("SELECT status FROM confirmations").fetchall())
    section_status = Counter(c.execute("SELECT section_status FROM confirmations").fetchall())
    net = [(k, d) for k, st, out, d in c.execute("SELECT confirmation, status, outcome, ko_days FROM confirmations")
           if is_network_key(state_key(st or "", out or ""))]
    net_ever = {(e, u) for e, u, st, out in c.execute("SELECT entity_id, url, status, outcome FROM rechecks")
                if is_network_key(state_key(st or "", out or ""))}
    net_now = {(e, u) for e, u, st, out in c.execute("SELECT entity_id, url, status, outcome FROM confirmations")
               if is_network_key(state_key(st or "", out or ""))}
    lad_t = c.execute("SELECT count(*) FROM ladder_targets").fetchone()[0]
    lad_d = c.execute("SELECT count(DISTINCT url) FROM ladder").fetchone()[0]
    lad_by = Counter(c.execute("SELECT grp, active_block, accepted_by FROM ladder").fetchall())
    empty = c.execute("SELECT count(*) FROM rechecks WHERE trace_sha256='' OR trace_sha256 IS NULL").fetchone()[0]
    return {"sections": n_sec, "entity_url_pairs": n_pairs, "urls": n_url, "sections_rechecked": measured,
            "second_pass_share": round(measured / n_sec, 4) if n_sec else 0,
            "sections_by_recheck_days": {str(k): v for k, v in sorted(by_days.items())},
            "fetches_by_day": dict(c.execute("SELECT day, count(*) FROM fetches GROUP BY day").fetchall()),
            "confirmation": {k[0]: v for k, v in conf.most_common()},
            "status": {k[0]: v for k, v in status.most_common()},
            "section_only_status": {str(k[0]): v for k, v in section_status.most_common()},
            "changed_from_first": c.execute("SELECT count(*) FROM confirmations WHERE changed_from_first=1").fetchone()[0],
            "robots_home_blocks": c.execute("SELECT count(*) FROM confirmations WHERE outcome='blocked_robots_home'"
                                            ).fetchone()[0],
            "network_outcomes": {"sections": len(net), "server_confirmed": sum(1 for k, d in net if k == SERVER_CONFIRMED),
                                 "provisional": sum(1 for k, d in net if k == confirmation.PROVISIONAL),
                                 "three_days": sum(1 for k, d in net if d and len(d.split(",")) >= 3),
                                 "not_reproduced": len(net_ever - net_now)},
            "robots_states": dict(c.execute("SELECT state, count(*) FROM robots GROUP BY state").fetchall()),
            "ladder": {"targets": lad_t, "done": lad_d,
                       "by_group_block_client": {" ".join(x or "-" for x in k): v for k, v in lad_by.most_common()}},
            "residential_queue": c.execute("SELECT count(*) FROM residential_queue").fetchone()[0],
            "rechecks_without_trace": empty,
            "last_cycle": json.loads((c.execute("SELECT value FROM meta WHERE key='last_cycle'").fetchone() or ["{}"])[0])}


def cmd_status(a) -> int:
    c = connect(a.run)
    print(json.dumps(stats(c), ensure_ascii=False, indent=1), flush=True)
    return 0


def cmd_verify(a) -> int:
    """Criteri di chiusura di W1-2 con i numeri; campione di tracce ritrovate nell'archivio."""
    c = connect(a.run)
    s = stats(c)
    shas = [x for (x,) in c.execute("SELECT trace_sha256 FROM rechecks WHERE trace_sha256 != ''")]
    shas += [x for (x,) in c.execute("SELECT trace_sha256 FROM robots WHERE trace_sha256 != ''")]
    for (att,) in c.execute("SELECT attempts FROM ladder"):
        shas += [x.get("trace_sha256") for x in json.loads(att) if x.get("trace_sha256")]
    shas = sorted(set(shas))
    rnd = random.Random(a.seed)
    sample = rnd.sample(shas, min(a.sample, len(shas)))
    found = sum(1 for x in sample if blob_path(x).exists())
    n_net = s["network_outcomes"]["sections"]
    crit = {
        "second_pass_ge_95pct": {"ok": s["second_pass_share"] >= 0.95, "value": s["second_pass_share"]},
        # ogni esito di rete ancora presente è confermato dal server in 3 giorni UTC (≥ 24 h); quelli che non si
        # ripetono sono «non riprodotti» e chiudono il caso
        "network_three_days": {"ok": n_net > 0 and s["network_outcomes"]["server_confirmed"] == n_net,
                               "value": s["network_outcomes"]},
        "ladder_100pct": {"ok": s["ladder"]["targets"] > 0 and s["ladder"]["done"] == s["ladder"]["targets"],
                          "value": s["ladder"]},
        "trace_sample_in_archive": {"ok": len(sample) >= min(a.sample, 1) and found == len(sample),
                                    "value": f"{found}/{len(sample)}"},
        "rechecks_without_trace_zero": {"ok": s["rechecks_without_trace"] == 0, "value": s["rechecks_without_trace"]},
    }
    print(json.dumps({"criteria": crit, "stats": s}, ensure_ascii=False, indent=1), flush=True)
    return 0 if all(v["ok"] for v in crit.values()) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["init", "run", "ladder", "queue", "status", "verify", "add-ladder"])
    ap.add_argument("--run", required=True, help="nome del ricontrollo (DB lavoro/at-map/recheck-<run>.sqlite)")
    ap.add_argument("--run-json", default=str(DEFAULT_RUN_JSON))
    ap.add_argument("--entities", default="", help="enti con home_url (IPA); predefinito gli ingressi dell'imbuto "
                    "full-<run>")
    ap.add_argument("--perimeter", default=str(DEFAULT_PERIMETER))
    ap.add_argument("--maps", default=str(DEFAULT_MAPS), help="mappa cross-pvl (bersagli della scala)")
    ap.add_argument("--force", action="store_true", help="init: aggiunge all'universo già congelato")
    ap.add_argument("--days", type=int, default=confirmation.MIN_DAYS, help="giorni UTC diversi per URL")
    ap.add_argument("--max-span", type=int, default=7, help="giorni di calendario al massimo dal primo")
    ap.add_argument("--parallel", type=int, default=6)
    ap.add_argument("--no-defer-funnel", dest="defer_funnel", action="store_false",
                    help="non rinviare gli host in coda all'imbuto")
    ap.add_argument("--discovery-db", default=str(DISCOVERY_DB))
    ap.add_argument("--discovery-run", default="", help="run dell'imbuto da non pestare; predefinito full-<run>")
    ap.add_argument("--source", default="manual", help="add-ladder: da dove vengono gli URL (es. issue-1)")
    ap.add_argument("--grp", default="extra", help="add-ladder: gruppo dei bersagli aggiunti")
    ap.add_argument("--url", dest="urls", action="append", default=[],
                    help="add-ladder: URL da aggiungere ai bersagli della scala (ripetibile)")
    ap.add_argument("--sample", type=int, default=100)
    ap.add_argument("--seed", default="w1-2")
    a = ap.parse_args(argv)
    a.entities = a.entities or str(entities_for(a.run))
    a.discovery_run = a.discovery_run or discovery_run_for(a.run)
    if a.urls and a.command != "add-ladder":
        ap.error("--url solo con add-ladder")
    return {"add-ladder": cmd_add_ladder, "init": cmd_init, "run": cmd_run, "ladder": cmd_ladder, "queue": cmd_queue, "status": cmd_status,
            "verify": cmd_verify}[a.command](a) or 0


if __name__ == "__main__":
    sys.exit(main())
