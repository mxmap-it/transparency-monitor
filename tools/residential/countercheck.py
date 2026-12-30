"""Residential counter-check of the server-side failures that may depend on the origin IP (residential-countercheck-0.3).

    .venv/bin/python tools/residential/countercheck.py run [--slot fabio] [--parallel 3] [--sample 2] [--until 07:00]
                                                          [--screenshots host|all|none] [--slot-wait 600]
    .venv/bin/python tools/residential/countercheck.py status
    .venv/bin/python tools/residential/countercheck.py report      # -> build/residential/index.html
    .venv/bin/python tools/residential/countercheck.py requeue-contested [--criterion server-network|home-network|
                                                                        home-proxy|browser-form]
                                                                        [--since ISO] [--before ISO] [--dry-run]
    .venv/bin/python tools/residential/countercheck.py health [--stall-minutes 40] [--restart]
    .venv/bin/python tools/residential/countercheck.py reclassify-malformed [--dry-run]   (0.1 rows of links written wrong)
    .venv/bin/python tools/residential/countercheck.py screenshots [--limit N]   # closing screenshots, backfill
  every command also takes --run 2026-11 --level1-run 2026-11-pvl --cross-run cross-pvl-2026-11
  --tls-diagnosis lavoro/tls-diagnosis-2026-12-01.csv --sources-dir lavoro/residential/sources (OPS-05)

Sources:
  cross-pvl          pairs of run cross-pvl-2026-11 rejected from the server (WAF, captcha, network, 5xx)
  pvl-level1         KO confirmed on 3 days of run 2026-11-pvl with a network/5xx outcome
                     (tls_invalid excluded: certificate validity does not depend on the client IP)
  pvl-level1-access  access answers of PVL L1 (WAF, CAPTCHA, 401/403/429, empty page, tool error)
  pvl-level1-tls-waf (0.2) tls_invalid of PVL L1 on hosts whose certificate is the default one of a WAF or proxy
                     appliance (FortiWEB, WatchGuard Fireware...): the appliance may answer so only to some origins
  <name>             (0.2) every lavoro/residential/sources/<name>.csv (columns url, server_outcome; optional
                     item_id, host, status, client): URL lists of other packages (e.g. W1-3, pvl-level1-http-2026-12);
                     written as <name>.csv.part and renamed, never rewritten in place

Per host (sampling, confirmed by Fabio 24/11): `--sample` URLs first; if home gets through on at least one, every
URL of that host is tested (escalation). 0.2: the sample is drawn per host and group of sources (the internal sources
together, as in 0.1; each external source on its own, with its own escalation). An external URL whose server outcome
is an HTTP answer of the site (404, 401, other 4xx but 403/429) is checked from home with the client of the first
measure only (PVL L1: curl with the browser UA, `browser_ua`), the server retry too; the rest climbs the ladder. A URL accepted from home is re-fetched at once from the server: server still
KO -> `datacenter_blocked`; server OK too -> `recovered` (the site changed since the server measurement, not an origin
block). Not accepted from home -> `blocked_everywhere`. Network failures do not climb the ladder.
Tunnel lost during a fetch -> the result is discarded and the run stops with rc 2 (the watchdog restarts it when the
tunnel is back); never recorded as a failure.
0.2 (W1-1): one slot of core/tunnel.py per worker (night window only; no slot -> rc 2); evidence of every answer
(sha256 of the body: the curl trace is archived by checks.curl and found by the evidence index; text blob for the
browser rungs); one origin snapshot per night (ASN, sha256 of the exit IP: the home IP never leaves the local DB);
closing screenshots (PROBING-METHOD §4, P8: WebP < 80 KB, from home and, for datacenter_blocked, from the server);
stall watchdog (`health`, called by scripts/jobs_watchdog.sh) with lavoro/residential/health.json.
0.3 (2/12, night of 1-2/12): an error of the SOCKS proxy ("connection to proxy closed", SOCKS handshake, "Proxy CONNECT
aborted", curl rc 97) never makes a verdict. Tunnel probe failing -> tunnel lost (no write, wait, probe again, redo).
Tunnel fine -> one retry, then the URL is deferred (table `deferred`, no row in results) with the server-side DNS
answer of its host: a host that does not resolve from the server either is held (ssh -D closes the channel when the
home end cannot resolve or connect: not distinguishable from a tunnel failure), a deferral seen on 3 nights is held;
the others are retried at the next session. Brake: over the last 50 home measures of a session, more than 60% network
failures (deferrals of hosts dead in DNS excluded) -> pause of the session, alarm `brake` in health.json, strict probe;
the 3rd brake of a session stops it (rc 2). PVL L1 candidates read the pvl-L1-0.4 reclassification
(level1-reclass.csv) when present: `invalid_url` is no candidate, `fetch_url` (browser form) is what is fetched.
Resumable: results in lavoro/residential/countercheck-<run>.sqlite, one row per (source, item_id).
"""
from __future__ import annotations

import argparse
import csv
import fcntl
import hashlib
import html
import json
import os
import re
import signal
import sqlite3
import subprocess
import sys
import threading
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core import clients, netguard, origins, tunnel  # noqa: E402
from visibilita_pa.core.common import store_blob  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402

METHOD = "residential-countercheck-0.3"
JOB = "countercheck"  # name in core.tunnel.PRIORITY
TZ = ZoneInfo("Europe/Rome")
WORK = ROOT / "lavoro" / "residential"
DEFAULT_RUN, DEFAULT_LEVEL1_RUN, DEFAULT_CROSS_RUN = "2026-11", "2026-11-pvl", "cross-pvl-2026-11"
DEFAULT_TLS_DIAGNOSIS = ROOT / "lavoro" / "tls-diagnosis-2026-12-01.csv"
RX_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,47}$")

# set by configure() (defaults: the November counter-check, same files as residential-countercheck-0.1)
RUN = DEFAULT_RUN
LEVEL1_RUN, CROSS_RUN = DEFAULT_LEVEL1_RUN, DEFAULT_CROSS_RUN
TLS_DIAGNOSIS = DEFAULT_TLS_DIAGNOSIS
SOURCES_DIR = WORK / "sources"
DB = WORK / f"countercheck-{RUN}.sqlite"
LOCK = WORK / "countercheck.lock"
HEALTH = WORK / "health.json"
SHOTS = WORK / "screenshots" / RUN
OUT = ROOT / "build" / "residential" / "index.html"


def configure(run: str = DEFAULT_RUN, level1_run: str = DEFAULT_LEVEL1_RUN, cross_run: str = DEFAULT_CROSS_RUN,
              sources_dir: str | Path | None = None, tls_diagnosis: str | Path | None = None) -> None:
    """Run parameters (OPS-05): with the defaults every path is the one of residential-countercheck-0.1."""
    global RUN, LEVEL1_RUN, CROSS_RUN, TLS_DIAGNOSIS, SOURCES_DIR, DB, LOCK, HEALTH, SHOTS, OUT
    for name in (run, level1_run, cross_run):
        if not RX_NAME.match(name):
            raise SystemExit(f"nome di run non valido: {name!r}")
    RUN, LEVEL1_RUN, CROSS_RUN = run, level1_run, cross_run
    TLS_DIAGNOSIS = Path(tls_diagnosis) if tls_diagnosis else DEFAULT_TLS_DIAGNOSIS
    SOURCES_DIR = Path(sources_dir) if sources_dir else WORK / "sources"
    default = run == DEFAULT_RUN
    DB = WORK / f"countercheck-{run}.sqlite"
    LOCK = WORK / ("countercheck.lock" if default else f"countercheck-{run}.lock")
    HEALTH = WORK / ("health.json" if default else f"health-{run}.json")
    SHOTS = WORK / "screenshots" / run
    OUT = ROOT / "build" / "residential" / ("index.html" if default else f"index-{run}.html")


CROSS_OUTCOMES = ("waf_blocked", "captcha", "rate_limited", "http_5xx", "connection_closed", "connect_error",
                  "timeout", "dns_error")
PVL_OUTCOMES = ("http_5xx", "connection_closed", "connect_error", "network_other", "rate_limited",
                "network_disagreement", "dns_error", "timeout")
# access answers of PVL L1 (not subject to the 3-day rule, so never "confirmed"): the most likely origin
# blocks, added 24/11 (source pvl-level1-access); 401/403/429 only among the generic 4xx
ACCESS_OUTCOMES = ("waf_blocked", "captcha", "empty_page", "tool_error")
ACCESS_4XX = ("401", "403", "429")
# 0.2: default certificate of a WAF or TLS proxy appliance (issuer of the leaf in the TLS diagnosis of 1/12):
# the appliance may present it only to some clients or origins, so the failure may depend on the origin
RX_WAF_CERT = re.compile(r"FortiWEB|Fortinet|Fireware HTTPS Proxy|WatchGuard|BIG-IP|Barracuda|Imperva|Incapsula",
                         re.I)
BUILTIN_SOURCES = ("cross-pvl", "pvl-level1", "pvl-level1-access", "pvl-level1-tls-waf")
SOURCE_TITLES = {"cross-pvl": "Sezioni AT dai link PVL (cross-pvl)",
                 "pvl-level1": "PVL livello 1, KO su 3 giorni dal server",
                 "pvl-level1-access": "PVL livello 1, accesso negato dal server (WAF, 403, CAPTCHA)",
                 "pvl-level1-tls-waf": "PVL livello 1, certificato predefinito di un WAF (FortiWEB…)"}
RX_SOURCE = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
INTERNAL = "internal"  # sampling group of the built-in sources (the external sources sample on their own)
# 0.2 (verification of 2/12): an HTTP answer of the site does not depend on the client, so a confirmation pass uses the
# client of the first measure only (PVL L1 fetches with curl and the browser UA: clients "browser_ua"). Not for
# 401/403/429 under http_4xx (access answers, client-dependent). The `client` column of a source overrides it.
HTTP_ANSWER_OUTCOMES = ("http_not_found", "login_required")
LADDER = "ladder"
SINGLE_CLIENTS = ("bot", "browser_ua")
DEFAULT_EXTERNAL_CLIENT = "browser_ua"
# a link written wrong as published (no scheme, "ttps://", "www.https://"): nobody can open it, not an origin block
RX_MALFORMED = re.compile(r'^(URL rejected|Protocol "[^"]*" not supported)')
# cheapest and most informative first: WAF/5xx answer fast, timeouts cost 60 s each
ORDER = {o: i for i, o in enumerate(("waf_blocked", "captcha", "http_4xx", "empty_page", "tool_error",
                                     "rate_limited", "http_5xx", "tls_invalid", "connection_closed",
                                     "connect_error", "network_other", "network_disagreement", "dns_error",
                                     "timeout"))}
PARALLEL_CAP = 3  # TUNNEL-REPORT 6/11: one SSH session degrades above 3 in parallel
# 12/12 (Fabio): up to 50-60 in parallel on different hosts while the H24 window is open: tunnel.max_connections()
CLOSING_VERDICTS = ("datacenter_blocked", "blocked_everywhere")  # PROBING-METHOD §4: confirmed cases only
SHOT_MAX_BYTES = 80_000
SHOT_QUALITIES = (60, 45, 30, 20)
# (scale %, quality): full size first; only if still >= 80 KB at quality 20, smaller (verification of 2/12)
SHOT_STEPS = tuple((100, q) for q in SHOT_QUALITIES) + ((75, 30), (75, 20), (50, 30), (50, 20))
SHOT_VIEWPORT = {"width": 1280, "height": 800}

BASE_COLS = ("source", "item_id", "url", "host", "server_outcome", "phase", "home_accepted", "home_kind",
             "home_status", "accepted_by", "active_block", "ladder", "server_now_accepted", "server_now_kind",
             "verdict", "exit_ip", "ts", "method_version")
EXTRA_COLS = ("home_error", "home_body_sha256", "home_trace_sha256", "home_blob_sha256", "server_body_sha256",
              "server_trace_sha256", "server_blob_sha256", "snapshot_id", "screenshot_home", "screenshot_server")
COLS = BASE_COLS + EXTRA_COLS


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def host_of(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def db() -> sqlite3.Connection:
    """Read-write connection with the 0.1 schema. The 0.2 columns are added by migrate(), only by a command that
    holds the run lock: a 0.1 process (positional INSERT of 19 values) must never see the new columns."""
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, check_same_thread=False, timeout=60)
    c.execute("""CREATE TABLE IF NOT EXISTS results(source TEXT, item_id TEXT, url TEXT, host TEXT,
        server_outcome TEXT, phase TEXT, home_accepted INTEGER, home_kind TEXT, home_status INTEGER,
        accepted_by TEXT, active_block TEXT, ladder TEXT, server_now_accepted INTEGER, server_now_kind TEXT,
        verdict TEXT, exit_ip TEXT, ts TEXT, method_version TEXT, PRIMARY KEY(source, item_id))""")
    if "home_error" not in {r[1] for r in c.execute("PRAGMA table_info(results)")}:
        c.execute("ALTER TABLE results ADD COLUMN home_error TEXT")
    return c


def db_ro() -> sqlite3.Connection | None:
    """Read-only connection (status, report, health): never changes the schema; None if the DB does not exist."""
    if not DB.exists():
        return None
    return sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=60)


def migrate(c: sqlite3.Connection) -> None:
    have = {r[1] for r in c.execute("PRAGMA table_info(results)")}
    for col in EXTRA_COLS:
        if col not in have:
            c.execute(f"ALTER TABLE results ADD COLUMN {col} TEXT")
    c.execute("""CREATE TABLE IF NOT EXISTS origin_snapshots(snapshot_id TEXT PRIMARY KEY, origin_id TEXT,
        night TEXT, ip_sha256 TEXT, asn TEXT, as_org TEXT, country TEXT, is_datacenter INTEGER, started_at TEXT,
        ended_at TEXT, lookup_error TEXT, method_version TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS screenshots(source TEXT, item_id TEXT, role TEXT, url TEXT, host TEXT,
        verdict TEXT, origin_id TEXT, snapshot_id TEXT, sha256 TEXT, bytes INTEGER, quality INTEGER, path TEXT,
        status INTEGER, final_url TEXT, error TEXT, overlay TEXT, ts TEXT, method_version TEXT, scale INTEGER,
        PRIMARY KEY(source, item_id, role))""")
    if "scale" not in {r[1] for r in c.execute("PRAGMA table_info(screenshots)")}:
        c.execute("ALTER TABLE screenshots ADD COLUMN scale INTEGER")
    c.execute("""CREATE TABLE IF NOT EXISTS deferred(source TEXT, item_id TEXT, url TEXT, host TEXT, server_outcome TEXT,
        phase TEXT, reason TEXT, home_error TEXT, server_dns TEXT, nights INTEGER, last_night TEXT, first_ts TEXT,
        last_ts TEXT, method_version TEXT, PRIMARY KEY(source, item_id))""")
    c.commit()


def held(c: sqlite3.Connection) -> tuple[set[tuple[str, str]], set[str]]:
    """Deferrals the run no longer retries (0.3): items deferred on DEFER_HOLD_NIGHTS nights, and hosts whose last
    deferral found no address from the server either. ((source, item_id) set, host set); empty without the table."""
    if not c.execute("SELECT 1 FROM sqlite_master WHERE name='deferred'").fetchone():
        return set(), set()
    q = ("SELECT source, item_id, host, server_dns, nights FROM deferred d WHERE NOT EXISTS "
         "(SELECT 1 FROM results r WHERE r.source=d.source AND r.item_id=d.item_id)")
    keys, hosts = set(), set()
    for src, iid, host, dns, nights in c.execute(q):
        if dns == "no_address":
            hosts.add(host)
        elif (nights or 0) >= DEFER_HOLD_NIGHTS:
            keys.add((src, iid))
    return keys, hosts


# --- run lock --------------------------------------------------------------------------------------------------

def _proc_locks() -> list[tuple[int, int, int, int]]:
    """(pid, major, minor, inode) of the exclusive flock locks in /proc/locks."""
    try:
        text = Path("/proc/locks").read_text()
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        p = line.split()
        if "->" in p or len(p) < 6 or p[1] != "FLOCK" or p[3] != "WRITE":
            continue
        try:
            maj, mnr, ino = p[5].split(":")
            out.append((int(p[4]), int(maj, 16), int(mnr, 16), int(ino)))
        except ValueError:
            continue
    return out


def lock_holders(path: Path) -> list[int]:
    """PIDs holding an exclusive flock on `path` (the `flock` wrapper of the watchdog, or a process itself)."""
    try:
        st = path.stat()
    except FileNotFoundError:
        return []
    key = (os.major(st.st_dev), os.minor(st.st_dev), st.st_ino)
    return [pid for pid, maj, mnr, ino in _proc_locks() if (maj, mnr, ino) == key]


def acquire_run_lock():
    """The run lock: already held by our launcher (watchdog: `flock -n countercheck.lock …`) -> None, fine; free ->
    taken here (open file returned); held by anyone else -> SystemExit (one counter-check per run at a time)."""
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    holders = lock_holders(LOCK)
    if holders and set(holders) & tunnel._lineage(os.getpid()):
        return None
    lf = open(LOCK, "a")
    try:
        fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lf.close()
        raise SystemExit(f"{now()} controprova {RUN} già in esecuzione (lock {LOCK.name}): niente da fare")
    return lf


# --- sources ---------------------------------------------------------------------------------------------------

def waf_cert_hosts() -> set[str]:
    """Hosts whose TLS leaf comes from a WAF or proxy appliance (TLS diagnosis of 1/12, leaf_issuer)."""
    if not TLS_DIAGNOSIS.exists():
        return set()
    with TLS_DIAGNOSIS.open(encoding="utf-8", newline="") as f:
        return {r["host"].lower() for r in csv.DictReader(f) if RX_WAF_CERT.search(r.get("leaf_issuer") or "")}


def external_client(server_outcome: str, status: str = "", client: str = "") -> str:
    """Client of the home check of an external URL: the `client` column if valid; else the client of the first measure
    for an HTTP answer of the site (404, 401, other 4xx but 401/403/429), the full ladder otherwise."""
    if client in SINGLE_CLIENTS or client == LADDER:
        return client
    if server_outcome in HTTP_ANSWER_OUTCOMES or (server_outcome == "http_4xx" and status and status not in ACCESS_4XX):
        return DEFAULT_EXTERNAL_CLIENT
    return LADDER


def external_items(warn=print) -> list[dict]:
    """URL lists of other packages: one CSV per source in SOURCES_DIR (url, server_outcome; item_id, host, status and
    client optional). A bad file is skipped with a warning, never stops the run. The producer writes
    `<name>.csv.part` and renames it: a file is never read while it is being rewritten."""
    out = []
    for p in sorted(SOURCES_DIR.glob("*.csv")) if SOURCES_DIR.is_dir() else []:
        src = p.stem
        if not RX_SOURCE.match(src) or src in BUILTIN_SOURCES:
            warn(f"{now()} fonte esterna ignorata: nome {src!r} non valido o riservato")
            continue
        try:
            with p.open(encoding="utf-8", newline="") as f:
                rd = csv.DictReader(f)
                if not {"url", "server_outcome"} <= set(rd.fieldnames or ()):
                    warn(f"{now()} fonte esterna ignorata: {p.name} senza le colonne url e server_outcome")
                    continue
                seen, bad = set(), Counter()
                for r in rd:
                    url = (r.get("url") or "").strip()
                    iid = (r.get("item_id") or "").strip() or hashlib.sha256(url.encode()).hexdigest()
                    if not url or iid in seen:
                        continue
                    seen.add(iid)
                    outcome, want = (r.get("server_outcome") or "").strip(), (r.get("client") or "").strip()
                    if want and want not in SINGLE_CLIENTS and want != LADDER:
                        bad[want] += 1
                    out.append(dict(source=src, item_id=iid, url=url,
                                    host=((r.get("host") or "").strip().lower() or host_of(url)),
                                    server_outcome=outcome,
                                    client=external_client(outcome, (r.get("status") or "").strip(), want)))
                if bad:
                    warn(f"{now()} fonte esterna {p.name}: client non validi {dict(bad)}, uso la regola predefinita")
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            warn(f"{now()} fonte esterna ignorata: {p.name}: {exc}")
    return out


def level1_reclass() -> dict[str, tuple[str, str]]:
    """pvl-L1-0.4 reclassification of the PVL L1 run (W1-3, lavoro/pvl-level1/<run>/level1-reclass.csv), if present:
    url_id -> (outcome, fetch_url). A link written wrong is `invalid_url` (C2): nobody can open it, so it is no
    candidate of the counter-check; a link only the browser can open is fetched in the browser form (`fetch_url`)."""
    p = ROOT / "lavoro" / "pvl-level1" / LEVEL1_RUN / "level1-reclass.csv"
    if not p.exists():
        return {}
    with p.open(encoding="utf-8", newline="") as f:
        return {r["url_id"]: (r.get("outcome") or "", (r.get("fetch_url") or "").strip()) for r in csv.DictReader(f)}


def items(warn=print) -> list[dict]:
    """All candidate URLs of every source (deterministic order)."""
    out = []
    xdb = ROOT / "lavoro" / "at-map" / f"{CROSS_RUN}.sqlite"
    if xdb.exists():
        c = sqlite3.connect(xdb)
        q = f"SELECT entity_id, url, outcome FROM pairs_done WHERE outcome IN ({','.join('?' * len(CROSS_OUTCOMES))})"
        for eid, url, o in c.execute(q, CROSS_OUTCOMES):
            out.append(dict(source="cross-pvl", item_id=f"{eid}|{url}", url=url, host=host_of(url), server_outcome=o,
                            client=LADDER))
        c.close()
    csvp = ROOT / "lavoro" / "pvl-level1" / LEVEL1_RUN / "level1.csv"
    if csvp.exists():
        waf = waf_cert_hosts()
        reclass = level1_reclass()
        with csvp.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r["url_id"] in reclass:  # 0.3: the pvl-L1-0.4 outcome replaces the one of the run
                    outcome, fetch_url = reclass[r["url_id"]]
                    if outcome == "invalid_url":
                        continue
                    r = {**r, "outcome": outcome or r["outcome"], "url": fetch_url or r["url"]}
                host = r["host"] or host_of(r["url"])
                if r["confirmation"].startswith("confirmed") and r["outcome"] in PVL_OUTCOMES:
                    src = "pvl-level1"
                elif r["outcome"] in ACCESS_OUTCOMES or (r["outcome"] == "http_4xx" and r["status"] in ACCESS_4XX):
                    src = "pvl-level1-access"
                elif r["outcome"] == "tls_invalid" and host.lower() in waf:
                    src = "pvl-level1-tls-waf"
                else:
                    continue
                out.append(dict(source=src, item_id=r["url_id"], url=r["url"], host=host, server_outcome=r["outcome"],
                                client=LADDER))
    out += external_items(warn)
    return [i for i in out if i["host"]]


def group_of(source: str) -> str:
    """Sampling group: the built-in sources together (the sample of 0.1 stays the same), each external source alone
    (its URLs never take the place of the built-in ones in a host's sample, and vice versa)."""
    return INTERNAL if source in BUILTIN_SOURCES else source


def unit_of(it: dict) -> tuple[str, str]:
    """Sampling unit (group, host)."""
    return (group_of(it["source"]), it["host"])


def sample_of(urls: list[dict], k: int) -> list[dict]:
    """Deterministic sample: the k items with the smallest hash (stable across restarts)."""
    return sorted(urls, key=lambda i: hashlib.sha256(i["item_id"].encode()).hexdigest())[:k]


# --- tunnel ----------------------------------------------------------------------------------------------------

class TunnelLost(Exception):
    pass


_probe = {"ts": 0.0, "ok": False}
PROBE_TARGETS = ("https://www.google.com/", "https://www.wikipedia.org/")
TUNNEL_WAIT = 20 * 60  # seconds a worker waits for the tunnel before the run stops (rc 2, watchdog restarts)
_probe_lock = threading.Lock()


def tunnel_ok(origin, strict: bool = False) -> bool:
    """The tunnel really reaches the internet (not only: the SOCKS port is open). A stale session keeps
    the port open while every request fails: that was taken for 'KO from home' before 24/11. A success is
    cached 20 s; a failure is believed only after 3 probes on 2 targets (one slow answer of the home line
    used to stop the whole run, 24/11).
    strict (0.3, after a proxy error or a brake): never the cached answer, and every target must answer (2 tries each):
    one answer out of three is not enough to call a tunnel healthy that has just closed a connection."""
    with _probe_lock:
        if not strict and _probe["ok"] and time.time() - _probe["ts"] < 20:
            return True
        if strict:
            ok = all(any(_probe_once(origin, t, pause=5 if i else 0) for i in range(2)) for t in PROBE_TARGETS)
        else:
            ok = any(_probe_once(origin, t, pause=5 if i else 0) for i, t in enumerate((PROBE_TARGETS * 2)[:3]))
        _probe.update(ts=time.time(), ok=ok)
        return ok


def _probe_once(origin, target: str, pause: float = 0) -> bool:
    if pause:
        time.sleep(pause)
    r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "25", *origin.curl_args, target], capture_output=True)
    return r.returncode == 0


# 0.3: errors of the SOCKS proxy (curl rc 97 CURLE_PROXY and its messages, rc 7 towards the proxy port; Chromium
# net::ERR_PROXY_*/ERR_SOCKS_*/ERR_TUNNEL_*). Through ssh -D they are also what a remote DNS or TCP failure looks like:
# the home end closes the channel without a SOCKS reply. Never a verdict (night of 1-2/12: 1.864 rows).
RX_PROXY_ERROR = re.compile(r"connection to proxy closed|proxy connect aborted|\bSOCKS[45]?[a-z]?\b|"
                            r"from proxy after CONNECT|Failed to connect to (?:127\.0\.0\.1|localhost) port|"
                            r"net::ERR_(?:PROXY|SOCKS|TUNNEL)_", re.I)


def is_proxy_error(err: str | None) -> bool:
    return bool(err) and bool(RX_PROXY_ERROR.search(err))


def server_dns(host: str, timeout: float = 15) -> str:
    """DNS answer for the host from the server (system resolver, `getent ahosts`): ok, no_address (NXDOMAIN, SERVFAIL,
    no A/AAAA) or error. Evidence of a deferral only: never a verdict."""
    try:
        r = subprocess.run(["getent", "ahosts", host], capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return "error"
    return "ok" if r.returncode == 0 and r.stdout.strip() else ("no_address" if r.returncode == 2 else "error")


DEFER_HOLD_NIGHTS = 3  # a deferral seen on 3 different nights is held (rule of the 3 days)
BRAKE_WINDOW, BRAKE_SHARE, BRAKE_PAUSE, BRAKE_MAX = 50, 0.6, 10 * 60, 3


class Brake:
    """Sliding window of the last `size` home measures of a session: True = network failure from home (a deferral for
    a proxy error included), False = anything else; deferrals of hosts that do not resolve from the server and
    invalid_url are not counted. Trips when the window is full and the failures exceed `share`."""

    def __init__(self, size: int = BRAKE_WINDOW, share: float = BRAKE_SHARE):
        self.size, self.share, self.marks = size, share, []

    def add(self, failed: bool, ts: str = "") -> bool:
        self.marks = (self.marks + [(failed, ts)])[-self.size:]
        return self.tripped()

    def tripped(self) -> bool:
        return len(self.marks) >= self.size and sum(f for f, _ in self.marks) > self.share * self.size

    def snapshot(self) -> dict:
        return {"window": len(self.marks), "network_failures": sum(f for f, _ in self.marks),
                "first_ts": self.marks[0][1] if self.marks else "", "last_ts": self.marks[-1][1] if self.marks else ""}

    def reset(self) -> None:
        self.marks = []


def brake_counts(r: dict) -> bool | None:
    """What a result (verdict or deferral) adds to the brake: True, False or None (not counted)."""
    if r.get("deferred"):
        return None if r.get("server_dns") == "no_address" else True
    if r.get("verdict") == "invalid_url":
        return None
    return r.get("home_kind") == "network"


def write_alarm(entry: dict) -> None:
    """Adds an alarm to HEALTH (kept by `health`, which rewrites the file at every watchdog pass) and sets `brake`."""
    try:
        prev = json.loads(HEALTH.read_text())
    except (OSError, ValueError):
        prev = {}
    prev["alarms"] = (list(prev.get("alarms") or []) + [entry])[-20:]
    prev["brake"] = entry
    prev["alarm"] = True
    HEALTH.parent.mkdir(parents=True, exist_ok=True)
    tmp = HEALTH.with_name(f"{HEALTH.name}.{os.getpid()}.part")
    tmp.write_text(json.dumps(prev, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, HEALTH)


def wait_tunnel(origin, max_wait: int = TUNNEL_WAIT) -> bool:
    """Waits for the tunnel to come back (PC restart, line blip) instead of ending the run; True if back."""
    end = time.time() + max_wait
    while time.time() < end:
        time.sleep(30)
        if tunnel_ok(origin):
            return True
    return False


def take_slots(n: int, wait: float, base: Path | None = None, now_dt: datetime | None = None) -> list:
    """Up to n slots of the shared tunnel (core.tunnel, one per worker): waits up to `wait` s for the first one
    (signalled in tunnel-wait/, so lower-priority jobs give way), then takes the free ones. [] = none."""
    first = tunnel.acquire_slot(JOB, wait=wait, base=base, now=now_dt)
    if first is None:
        return []
    got = [first]
    while len(got) < n:
        s = tunnel.acquire_slot(JOB, base=base, now=now_dt)
        if s is None:
            break
        got.append(s)
    return got


def public_origin(origin_id: str) -> str:
    """Neutral label of an origin for the exportable fields (snapshot_id, screenshots.origin_id) and the screenshot
    band: the slot names of core.origins are the line owners' names (PROBING-METHOD §4: no personal data).
    residential/<slot> -> residential/line-<n>, n = rank of the slot's SOCKS port; the other origins unchanged."""
    if not origin_id.startswith("residential"):
        return origin_id
    slot = origin_id.partition("/")[2]
    ranked = sorted(origins._tunnels().items(), key=lambda kv: (kv[1], kv[0]))
    return next((f"residential/line-{n}" for n, (name, _) in enumerate(ranked, 1) if name == slot), "residential")


# --- evidence --------------------------------------------------------------------------------------------------

def evidence(prefix: str, a: dict | None) -> dict:
    """sha256 of the body (the curl trace with the body is archived by checks.curl and found by the evidence index
    from this sha256), trace sha256 when the client passes it, text blob for the browser rungs (no curl trace)."""
    out = {f"{prefix}_body_sha256": "", f"{prefix}_trace_sha256": "", f"{prefix}_blob_sha256": ""}
    if not a:
        return out
    out[f"{prefix}_body_sha256"] = a.get("sha256_corpo") or ""
    out[f"{prefix}_trace_sha256"] = a.get("traccia_sha256") or ""
    text = a.get("_html") or ""
    if text and (a.get("client") or "").startswith("browser_") and a.get("client") != "browser_ua":
        try:
            out[f"{prefix}_blob_sha256"] = store_blob(text.encode("utf-8", "replace")[:3_000_000])
        except OSError:
            pass
    return out


def _ripe(path: str, timeout: int = 20) -> dict:
    import urllib.request
    req = urllib.request.Request(f"https://stat.ripe.net/data/{path}", headers={"User-Agent": "visibilita-pa"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (fixed https host)
        return json.loads(r.read().decode("utf-8", "replace")).get("data") or {}


def asn_lookup(ip: str) -> dict:
    """ASN, holder and country of the exit IP from RIPEstat, queried from the server (never through home)."""
    out = {"asn": "", "as_org": "", "country": "", "lookup_error": ""}
    if not ip:
        out["lookup_error"] = "exit ip unknown"
        return out
    try:
        asns = _ripe(f"network-info/data.json?resource={ip}").get("asns") or []
        if asns:
            out["asn"] = f"AS{asns[0]}"
            out["as_org"] = (_ripe(f"as-overview/data.json?resource=AS{asns[0]}").get("holder") or "")[:200]
        loc = _ripe(f"rir-stats-country/data.json?resource={ip}").get("located_resources") or []
        out["country"] = (loc[0].get("location") or "") if loc else ""
    except Exception as exc:  # noqa: BLE001 (the snapshot is evidence, it never stops the run)
        out["lookup_error"] = f"{type(exc).__name__}: {exc}"[:200]
    return out


def origin_snapshot(c: sqlite3.Connection, origin_id: str, ip: str, lookup=asn_lookup) -> str:
    """One snapshot per origin, night (Europe/Rome date of the start) and exit IP. The IP is stored only as
    sha256 (the raw IP stays in results.exit_ip, never exported). The origin is stored with its neutral label."""
    origin_id = public_origin(origin_id)
    night = datetime.now(TZ).date().isoformat()
    ip_sha = hashlib.sha256(ip.encode()).hexdigest() if ip else ""
    row = c.execute("SELECT snapshot_id FROM origin_snapshots WHERE origin_id=? AND night=? AND ip_sha256=?",
                    (origin_id, night, ip_sha)).fetchone()
    if row:
        c.execute("UPDATE origin_snapshots SET ended_at=? WHERE snapshot_id=?", (now(), row[0]))
        c.commit()
        return row[0]
    n = c.execute("SELECT count(*) FROM origin_snapshots WHERE origin_id=? AND night=?", (origin_id, night)).fetchone()[0]
    sid = f"{origin_id}@{night}#{n + 1}"
    info = lookup(ip)
    c.execute("INSERT INTO origin_snapshots VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
              (sid, origin_id, night, ip_sha, info["asn"], info["as_org"], info["country"],
               0 if origin_id.startswith("residential") else None, now(), now(), info["lookup_error"], METHOD))
    c.commit()
    return sid


def close_snapshot(c: sqlite3.Connection, sid: str) -> None:
    if sid:
        c.execute("UPDATE origin_snapshots SET ended_at=? WHERE snapshot_id=?", (now(), sid))
        c.commit()


# --- closing screenshots (PROBING-METHOD §4, P8) ---------------------------------------------------------------

OVERLAY_JS = """(t) => { const d = document.createElement('div'); d.textContent = t;
 d.setAttribute('style', 'position:fixed;left:0;right:0;bottom:0;z-index:2147483647;background:rgba(0,0,0,.8);' +
  'color:#fff;font:13px/1.5 monospace;padding:6px 10px;white-space:pre-wrap;word-break:break-all');
 (document.body || document.documentElement).appendChild(d); }"""


ERROR_CARD = """<!doctype html><html lang="it"><head><meta charset="utf-8"></head>
<body style="font:18px/1.5 sans-serif;color:#202124;margin:120px 160px">
<h1 style="font-size:26px;font-weight:500">Impossibile raggiungere il sito</h1>
<p style="color:#5f6368">{url}</p><p style="font:14px monospace;color:#5f6368">{code}</p>
<p style="font-size:13px;color:#5f6368">Pagina d'errore della controprova (Chromium headless non mostra la propria):
il codice è quello restituito da Chromium.</p></body></html>"""


def to_webp(png: bytes) -> tuple[bytes, int, int]:
    """PNG -> WebP (ImageMagick) < 80 KB (PROBING-METHOD §4): quality 60, 45, 30, 20 at full size, then 75% and 50% of
    the size. Returns (data, quality, scale %); still >= 80 KB at 50% and quality 20 -> RuntimeError (no file)."""
    data = b""
    for scale, q in SHOT_STEPS:
        resize = ["-resize", f"{scale}%"] if scale != 100 else []
        p = subprocess.run(["convert", "png:-", *resize, "-quality", str(q), "webp:-"], input=png, capture_output=True,
                           timeout=60)
        if p.returncode or not p.stdout:
            raise RuntimeError(f"convert rc {p.returncode}: {p.stderr[:200]!r}")
        data = p.stdout
        if len(data) < SHOT_MAX_BYTES:
            return data, q, scale
    raise RuntimeError(f"oltre {SHOT_MAX_BYTES // 1000} KB anche al 50% e qualità 20 ({len(data)} byte)")


def capture(pw, url: str, proxy: str | None, overlay: str) -> dict:
    """Viewport 1280x800 of what Chromium shows (the page, or its own error page), with the overlay band."""
    out = {"status": None, "final_url": "", "error": "", "png": b""}
    br = pw.chromium.launch(headless=True, proxy={"server": proxy}) if proxy else pw.chromium.launch(headless=True)
    try:
        ctx = br.new_context(locale="it-IT", viewport=SHOT_VIEWPORT)
        pg = ctx.new_page()
        try:
            resp = pg.goto(url, timeout=45000, wait_until="domcontentloaded")
            out["status"] = resp.status if resp else None
            pg.wait_for_timeout(3000)
        except Exception as exc:  # noqa: BLE001 (a failed navigation is what the screenshot documents)
            out["error"] = f"{type(exc).__name__}: {exc}"[:300]
        out["final_url"] = pg.url
        internal = netguard.url_interno(pg.url)  # a redirect to an internal address is never photographed
        if internal:
            out |= {"status": None, "error": netguard.NON_PUBLIC}
        if internal or out["error"] and (pg.url.startswith("chrome-error://") or pg.url in ("", "about:blank")):
            # the headless shell has no error pages of its own: the same card for every failure, with Chromium's code
            code = (re.search(r"net::(ERR_[A-Z_]+)", out["error"]) or
                    re.search(r"(Timeout|non_public_target)", out["error"]) or [0, "?"])[1]
            pg.close()  # the error frame cannot be rewritten: a fresh page with the card
            pg = ctx.new_page()
            pg.set_content(ERROR_CARD.format(url=html.escape(url), code=html.escape(code)))
        for attempt in range(2):  # a late JS redirect can destroy the context once
            try:
                pg.evaluate(OVERLAY_JS, overlay)
                break
            except Exception as exc:  # noqa: BLE001
                if attempt:
                    out["error"] = (out["error"] + " | " if out["error"] else "") + f"overlay: {type(exc).__name__}"
                else:
                    pg.wait_for_timeout(1000)
        out["png"] = pg.screenshot(type="png", full_page=False)
        ctx.close()
    finally:
        br.close()
    return out


def take_screenshot(pw, it: dict, role: str, proxy: str | None, origin_id: str, snapshot_id: str,
                    verdict: str) -> dict:
    """One closing screenshot (citizen_view from home, datacenter_view from the server), stored as
    lavoro/residential/screenshots/<run>/<sha[:2]>/<sha>.webp; the row goes in the screenshots table."""
    ts = now()
    origin_id = public_origin(origin_id)  # never a person's name in the band nor in the table
    overlay = f"{it['url']}\n{ts} · {origin_id} · {METHOD}"
    row = dict(source=it["source"], item_id=it["item_id"], role=role, url=it["url"], host=it["host"],
               verdict=verdict, origin_id=origin_id, snapshot_id=snapshot_id, sha256="", bytes=0, quality=None,
               path="", status=None, final_url="", error="", overlay=overlay, ts=ts, method_version=METHOD, scale=None)
    try:
        cap = capture(pw, it["url"], proxy, overlay)
        row.update(status=cap["status"], final_url=cap["final_url"][:500], error=cap["error"])
        webp, q, scale = to_webp(cap["png"])
        sha = hashlib.sha256(webp).hexdigest()
        p = SHOTS / sha[:2] / f"{sha}.webp"
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            tmp = p.with_name(f"{sha}.{os.getpid()}.part")
            tmp.write_bytes(webp)
            os.replace(tmp, p)
        row.update(sha256=sha, bytes=len(webp), quality=q, scale=scale, path=str(p.relative_to(ROOT)))
    except Exception as exc:  # noqa: BLE001 (evidence only: a failed screenshot never changes the verdict)
        row["error"] = (row["error"] + " | " if row["error"] else "") + f"screenshot: {type(exc).__name__}: {exc}"[:300]
    return row


# --- one URL ---------------------------------------------------------------------------------------------------

def check_one(it: dict, origin, pacer: Pacer, pw_box: dict, exit_ip: str, retried: bool = False) -> dict:
    url, host = it["url"], it["host"]
    client = it.get("client") or LADDER
    with pacer(host):
        first = clients.attempt("bot" if client == LADDER else client, url, origin=origin)
    attempts = [first]
    if client == LADDER and not first["accepted"] and first["kind"] != "network":
        attempts = clients.run_ladder(url, pacer, pw=playwright(pw_box), first=first, origin=origin)
    s = clients.summary(attempts)
    ok = bool(s["accepted_by"])
    err = attempts[-1].get("errore") or ""
    if not ok and RX_MALFORMED.match(err):
        # malformed link as published in PVL (spaces, text after the URL): nobody can open it, not an origin block
        return dict(home_error=err[:200], home_accepted=0, home_kind="invalid_url", home_status=None,
                    accepted_by="", active_block="", ladder=json.dumps(s["clients"]), server_now_accepted=None,
                    server_now_kind=None, verdict="invalid_url", exit_ip=exit_ip, ts=now(), method_version=METHOD,
                    **evidence("home", attempts[-1]), **evidence("server", None))
    # 0.3: an error of the SOCKS proxy never makes a verdict (night of 1-2/12: 1.864 "connection to proxy closed"
    # recorded as blocked_everywhere because the tunnel probes passed; 0.1 of 1/12 read them as a failure of the site).
    # Probe failing -> tunnel lost: wait, probe again, redo. Probe passing -> redo once, then defer (no row in results).
    proxy_err = next((a.get("errore") for a in attempts if is_proxy_error(a.get("errore"))), "")
    if not ok and (proxy_err or not tunnel_ok(origin)):
        if not (proxy_err and tunnel_ok(origin, strict=True)):
            # a failure seen while the tunnel is down says nothing about the site: wait, then redo the URL
            print(f"{now()} tunnel non risponde durante {url}: attendo fino a {TUNNEL_WAIT // 60} min", flush=True)
            if not wait_tunnel(origin):
                raise TunnelLost(url)
            print(f"{now()} tunnel di nuovo su: riprovo {url}", flush=True)
            return check_one(it, origin, pacer, pw_box, exit_ip, retried)
        if proxy_err:
            if not retried:  # tunnel fine: redo the URL once
                return check_one(it, origin, pacer, pw_box, exit_ip, retried=True)
            return dict(deferred=True, reason="proxy_error", home_error=proxy_err[:200], server_dns=server_dns(host),
                        ts=now(), method_version=METHOD)
    srv_ok, srv_kind, srv = None, None, None
    if ok:  # same moment, from the server: separates an origin block from a site fixed since
        with pacer(host):  # single-client URLs: the same client from the server too
            srv = clients.attempt("bot" if client == LADDER else client, url)
        srv_ok, srv_kind = srv["accepted"], srv["kind"]
    verdict = ("recovered" if srv_ok else "datacenter_blocked") if ok else "blocked_everywhere"
    last = next((a for a in attempts if a["accepted"]), attempts[-1])
    return dict(home_error=(attempts[-1].get("errore") or "")[:200], home_accepted=int(ok), home_kind=last["kind"],
                home_status=last.get("status"), accepted_by=s["accepted_by"], active_block=s["active_block"],
                ladder=json.dumps(s["clients"]), server_now_accepted=None if srv_ok is None else int(srv_ok),
                server_now_kind=srv_kind, verdict=verdict, exit_ip=exit_ip, ts=now(), method_version=METHOD,
                **evidence("home", last), **evidence("server", srv))


def playwright(pw_box: dict):
    if pw_box.get("pw") is None:
        from playwright.sync_api import sync_playwright
        pw_box["ctx"] = sync_playwright().start()
        pw_box["pw"] = pw_box["ctx"]
    return pw_box["pw"]


def deadline(until: str):
    """Next occurrence of HH:MM Europe/Rome as an aware datetime, or None."""
    if not until:
        return None
    h, m = map(int, until.split(":"))
    t = datetime.now(TZ).replace(hour=h, minute=m, second=0, microsecond=0)
    return t if t > datetime.now(TZ) else t + timedelta(days=1)


def _key(it: dict) -> tuple[str, str]:
    return (it["source"], it["item_id"])


def requeued_pending(c: sqlite3.Connection, candidates: set[tuple[str, str]] | None = None) -> dict:
    """Requeued URLs not measured again yet, split as the run will treat them (verification of 2/12):
    - samples: always redone;
    - live escalations: redone, because a sample of the host passed from home or a requeued sample is still to do;
    - dead escalations: never redone, because the host's new sample was rejected from home (no escalation).
    With `candidates` (0.3), only the requeued URLs that are still candidates (not e.g. `invalid_url` for pvl-L1-0.4,
    nor held deferrals). Values: {kind: {host: n URL}}."""
    out: dict = {"sample": defaultdict(int), "escalation": defaultdict(int), "dead_escalation": defaultdict(int)}
    if not c.execute("SELECT 1 FROM sqlite_master WHERE name='results_requeued'").fetchone():
        return out
    q = ("SELECT DISTINCT q.source, q.item_id, q.host, q.phase FROM results_requeued q WHERE NOT EXISTS "
         "(SELECT 1 FROM results r WHERE r.source=q.source AND r.item_id=q.item_id)")
    agg: Counter = Counter()
    for src, iid, h, phase in c.execute(q):
        if candidates is None or (src, iid) in candidates:
            agg[(h, phase)] += 1
    rows = [(h, phase, n) for (h, phase), n in agg.items()]
    for h, phase, n in rows:
        if phase != "escalation":
            out["sample"][h] += n
    esc = {h for h, phase, _ in rows if phase == "escalation"}
    passed = set()
    if esc:
        q = (f"SELECT DISTINCT host FROM results WHERE phase='sample' AND home_accepted=1 "
             f"AND source IN ({','.join('?' * len(BUILTIN_SOURCES))})")
        passed = {h for (h,) in c.execute(q, BUILTIN_SOURCES)} & esc
    for h, phase, n in rows:
        if phase == "escalation":
            out["escalation" if (h in passed or h in out["sample"]) else "dead_escalation"][h] += n
    return out


def requeued_pending_hosts(c: sqlite3.Connection, candidates: set[tuple[str, str]] | None = None) -> set[str]:
    """Hosts with a requeued URL the run will still redo (samples, live escalations): the run does them first."""
    p = requeued_pending(c, candidates)
    return set(p["sample"]) | set(p["escalation"])


def has_work(urls: list[dict], done: dict, k: int) -> bool:
    """A unit still has work: a URL of its sample not measured, or a sample URL passed from home and an escalation URL
    not measured. (A unit whose sample was all rejected from home is closed, even with URLs never measured.)"""
    sample = sample_of(urls, k)
    if any((i["source"], i["item_id"]) not in done for i in sample):
        return True
    return any(done.get((i["source"], i["item_id"])) for i in sample) and any(
        (i["source"], i["item_id"]) not in done for i in urls)


def plan_hosts(by_unit: dict[tuple[str, str], list[dict]], done: dict, first: set[str], k: int = 2
               ) -> list[tuple[str, str]]:
    """Sampling units (group, host) with work left: the internal units of requeued hosts first (only internal URLs are
    ever requeued), then the internal sources, then the cheapest server outcome first, then by host name."""
    units = sorted(by_unit, key=lambda u: (not (u[0] == INTERNAL and u[1] in first), u[0] != INTERNAL,
                                           min(ORDER.get(i["server_outcome"], 99) for i in by_unit[u]), u[1], u[0]))
    return [u for u in units if has_work(by_unit[u], done, k)]


def cmd_run(a) -> int:
    end = deadline(getattr(a, "until", ""))
    run_lock = acquire_run_lock()
    paused = threading.Event()
    if not origins.residential_available(a.slot):
        print(f"{now()} tunnel residential/{a.slot} down: nothing done")
        return 2
    slots = take_slots(max(1, min(a.parallel, max(PARALLEL_CAP, tunnel.max_connections()))), a.slot_wait)
    if not slots:
        st = tunnel.status()
        print(f"{now()} nessuno slot del tunnel (finestra {'aperta' if st['night_window'] else 'chiusa'}, "
              f"connessioni in uso {st['connections_in_use']}/{st['max_connections']}): nothing done", flush=True)
        return 2
    c = None
    sid = ""
    try:
        origin = origins.residential(a.slot)
        exit_ip = origins.exit_ip(origin).get("ip", "")
        if not exit_ip or not tunnel_ok(origin):
            print(f"{now()} tunnel residential/{a.slot}: porta aperta ma non esce su internet: nothing done", flush=True)
            return 2
        c = db()
        migrate(c)
        oid = public_origin(origin.id)
        sid = origin_snapshot(c, oid, exit_ip)
        done = {(s, i): v for s, i, v in c.execute("SELECT source, item_id, home_accepted FROM results")}
        shot_keys = {(h, v) for h, v in c.execute("SELECT DISTINCT host, verdict FROM results "
                                                  "WHERE COALESCE(screenshot_home, '') != ''")}
        held_keys, dead_hosts = held(c)  # 0.3: deferrals not retried (host dead in DNS, 3 nights)
        by_unit: dict[tuple[str, str], list[dict]] = defaultdict(list)
        for it in items():
            if it["host"] not in dead_hosts and (it["source"], it["item_id"]) not in held_keys:
                by_unit[unit_of(it)].append(it)
        first = requeued_pending_hosts(c, {k for us in by_unit.values() for k in map(_key, us)})
        todo = plan_hosts(by_unit, done, first, a.sample)
        if a.limit_hosts:
            todo = todo[: a.limit_hosts]
        print(f"{now()} countercheck {RUN} ({METHOD}): {sum(map(len, by_unit.values()))} URL, "
              f"{len({u[1] for u in by_unit})} host, {len(todo)} host×gruppo da fare "
              f"({sum(u[0] == INTERNAL and u[1] in first for u in todo)} rimessi in coda, per primi), {len(slots)} slot, "
              f"rinviati fermi {len(held_keys)} URL e {len(dead_hosts)} host senza DNS, "
              f"snapshot {sid}, "
              f"screenshot {a.screenshots}", flush=True)
        pacer, lock, stop = Pacer(), threading.Lock(), threading.Event()
        qi = iter(todo)
        stats = Counter()
        brake, braked, gate_lock, trips = Brake(), threading.Event(), threading.Lock(), []
        skip: set[tuple[str, str]] = set()  # deferred in this session: not retried before the next one

        def brake_mark(r: dict) -> None:  # under lock
            flag = brake_counts(r)
            if flag is not None and brake.add(flag, r.get("ts") or now()):
                braked.set()

        def gate() -> bool:
            """Brake (0.3): the first worker that sees it tripped pauses the session (the others wait on gate_lock),
            writes the alarm and probes the tunnel strictly; the BRAKE_MAX-th trip stops the session. False = stop."""
            if not braked.is_set():
                return not stop.is_set()
            with gate_lock:
                if stop.is_set() or not braked.is_set():
                    return not stop.is_set()
                trips.append(now())
                with lock:
                    snap = brake.snapshot()
                last = len(trips) >= BRAKE_MAX
                entry = {"ts": now(), "kind": "brake", "job": f"residential-countercheck-{RUN}", "version": METHOD,
                         "trip": len(trips), "share_limit": BRAKE_SHARE, **snap,
                         "action": "stop" if last else f"pause {BRAKE_PAUSE // 60} min"}
                write_alarm(entry)
                print(f"{now()} freno: {snap['network_failures']}/{snap['window']} errori di rete da casa "
                      f"({snap['first_ts']} - {snap['last_ts']}), {entry['action']}", flush=True)
                if last:
                    stop.set()
                    return False
                time.sleep(BRAKE_PAUSE)
                if not tunnel_ok(origin, strict=True) and not wait_tunnel(origin):
                    print(f"{now()} freno: tunnel non tornato, stop (nessun esito registrato)", flush=True)
                    stop.set()
                    return False
                with lock:
                    brake.reset()
                braked.clear()
                return not stop.is_set()

        def record(it, phase, r):
            row = {**{k: it[k] for k in ("source", "item_id", "url", "host", "server_outcome")}, "phase": phase, **r}
            with lock:
                c.execute(f"INSERT OR REPLACE INTO results({','.join(COLS)}) VALUES({','.join('?' * len(COLS))})",
                          tuple(row.get(k) for k in COLS))
                c.commit()
                done[(it["source"], it["item_id"])] = r["home_accepted"]
                stats[r["verdict"]] += 1
                brake_mark(r)
                n = sum(stats.values())
                if n % 100 == 0:
                    print(f"{now()} countercheck: {n} URL in questa sessione {dict(stats)}", flush=True)
                if n % 500 == 0:
                    report()

        def want_shot(host: str, verdict: str) -> bool:
            if a.screenshots == "none" or verdict not in CLOSING_VERDICTS:
                return False
            if a.screenshots == "all":
                return True
            with lock:
                if (host, verdict) in shot_keys:
                    return False
                shot_keys.add((host, verdict))
                return True

        def shots(it: dict, r: dict, pw_box: dict, slot) -> dict:
            if not want_shot(it["host"], r["verdict"]) or slot.expired():
                return {}
            out, rows = {}, []
            with pacer(it["host"]):
                rows.append(take_screenshot(playwright(pw_box), it, "citizen_view", origins.proxy_url(origin),
                                            oid, sid, r["verdict"]))
            out["screenshot_home"] = rows[-1]["sha256"]
            if r["verdict"] == "datacenter_blocked":  # P8: the error seen from the server documents the partial access
                with pacer(it["host"]):
                    rows.append(take_screenshot(playwright(pw_box), it, "datacenter_view", None, "server", "",
                                                r["verdict"]))
                out["screenshot_server"] = rows[-1]["sha256"]
            with lock:
                for row in rows:
                    c.execute(f"INSERT OR REPLACE INTO screenshots({','.join(row)}) VALUES({','.join('?' * len(row))})",
                              tuple(row.values()))
                c.commit()
            return out

        def defer(it, phase, r):
            """0.3: a proxy error with the tunnel fine is no verdict: one row in `deferred` (nights counted)."""
            night = datetime.now(TZ).date().isoformat()
            key = (it["source"], it["item_id"])
            with lock:
                prev = c.execute("SELECT nights, last_night, first_ts FROM deferred WHERE source=? AND item_id=?",
                                 key).fetchone()
                nights = (prev[0] or 0) + (prev[1] != night) if prev else 1
                c.execute("INSERT OR REPLACE INTO deferred VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (*key, it["url"], it["host"], it["server_outcome"], phase, r["reason"], r["home_error"],
                           r["server_dns"], nights, night, prev[2] if prev else r["ts"], r["ts"], METHOD))
                c.commit()
                skip.add(key)
                if r["server_dns"] == "no_address":
                    dead_hosts.add(it["host"])
                stats["deferred"] += 1
                brake_mark(r)

        def measure(it, phase, pw_box, slot) -> bool:
            """False = the session stops (brake)."""
            if not gate():
                return False
            if it["host"] in dead_hosts or (it["source"], it["item_id"]) in skip:
                return True
            slot.record(1)  # ops-pace-0.4 (D8 g1): ogni URL via casa conta nel tetto della notte, mai rifiutato
            r = check_one(it, origin, pacer, pw_box, exit_ip)
            if r.get("deferred"):
                defer(it, phase, r)
                return True
            r["snapshot_id"] = sid
            r.update(shots(it, r, pw_box, slot))
            record(it, phase, r)
            return True

        def worker(slot):
            pw_box: dict = {}
            try:
                while not stop.is_set():
                    if (end and datetime.now(timezone.utc) >= end) or slot.expired():
                        paused.set()
                        return
                    with lock:
                        u = next(qi, None)
                    if u is None:
                        return
                    urls = by_unit[u]
                    sample = sample_of(urls, a.sample)
                    sample_ids = {i["item_id"] for i in sample}
                    for it in sample:
                        if stop.is_set():
                            return
                        if (it["source"], it["item_id"]) in done:
                            continue
                        if not measure(it, "sample", pw_box, slot):
                            return
                    if any(done.get((i["source"], i["item_id"])) for i in sample):
                        for it in urls:
                            if stop.is_set():
                                return
                            if slot.expired():
                                paused.set()
                                return
                            if it["item_id"] in sample_ids or (it["source"], it["item_id"]) in done:
                                continue
                            if not measure(it, "escalation", pw_box, slot):
                                return
            except TunnelLost as exc:
                print(f"{now()} tunnel perso durante {exc}: stop (nessun esito registrato)", flush=True)
                stop.set()
            finally:
                if pw_box.get("ctx") is not None:
                    pw_box["ctx"].stop()

        threads = [threading.Thread(target=worker, args=(s,)) for s in slots]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        if stop.is_set():
            if trips:
                print(f"{now()} freno scattato {len(trips)} volte: sessione ferma {dict(stats)}", flush=True)
            return 2
        if paused.is_set():
            print(f"{now()} fine della finestra notturna: pausa {dict(stats)}", flush=True)
            report()
            return 3  # resumable: no .finished marker
        if a.limit_hosts:
            print(f"{now()} smoke finito: {dict(stats)}", flush=True)
            report()
            return 1  # partial: never write the .finished marker
        print(f"{now()} countercheck finito: {dict(stats)}", flush=True)
        report()
        return 0
    finally:
        for s in slots:
            s.release()
        if c is not None:
            close_snapshot(c, sid)
            c.close()
        if run_lock is not None:
            run_lock.close()


def shot_backlog(c: sqlite3.Connection, limit: int = 0) -> list[dict]:
    """Closing cases without a screenshot, one per host and verdict (the first URL by item_id): the cases closed
    before residential-countercheck-0.2, or whose screenshot failed."""
    q = ("SELECT source, item_id, url, host, verdict, COALESCE(screenshot_home, '') FROM results WHERE verdict IN (?, ?) "
         "ORDER BY host, verdict, item_id")
    have, cases = set(), {}
    for src, iid, url, host, verdict, shot in c.execute(q, CLOSING_VERDICTS):  # one pass (no self-join: 25k rows)
        if shot:
            have.add((host, verdict))
        elif (host, verdict) not in cases:
            cases[(host, verdict)] = dict(source=src, item_id=iid, url=url, host=host, verdict=verdict)
    out = [v for k, v in cases.items() if k not in have]
    return out[:limit] if limit else out


def cmd_screenshots(a) -> int:
    """Closing screenshots of the cases already closed (backfill): same slots, window, pacer and lock as `run`."""
    end = deadline(getattr(a, "until", ""))
    run_lock = acquire_run_lock()
    if not origins.residential_available(a.slot):
        print(f"{now()} tunnel residential/{a.slot} down: nothing done")
        return 2
    slots = take_slots(max(1, min(a.parallel, max(PARALLEL_CAP, tunnel.max_connections()))), a.slot_wait)
    if not slots:
        print(f"{now()} nessuno slot del tunnel: nothing done", flush=True)
        return 2
    c, sid = None, ""
    try:
        origin = origins.residential(a.slot)
        exit_ip = origins.exit_ip(origin).get("ip", "")
        if not exit_ip or not tunnel_ok(origin):
            print(f"{now()} tunnel residential/{a.slot}: porta aperta ma non esce su internet: nothing done", flush=True)
            return 2
        c = db()
        migrate(c)
        oid = public_origin(origin.id)
        sid = origin_snapshot(c, oid, exit_ip)
        todo = shot_backlog(c, a.limit)
        print(f"{now()} screenshot di chiusura {RUN}: {len(todo)} casi (host × verdetto), {len(slots)} slot", flush=True)
        pacer, lock, qi, stats = Pacer(), threading.Lock(), iter(todo), Counter()

        def worker(slot):
            pw_box: dict = {}
            try:
                while not ((end and datetime.now(timezone.utc) >= end) or slot.expired()):
                    with lock:
                        it = next(qi, None)
                    if it is None:
                        return
                    rows = []
                    with pacer(it["host"]):
                        rows.append(take_screenshot(playwright(pw_box), it, "citizen_view", origins.proxy_url(origin),
                                                    oid, sid, it["verdict"]))
                    if it["verdict"] == "datacenter_blocked":
                        with pacer(it["host"]):
                            rows.append(take_screenshot(playwright(pw_box), it, "datacenter_view", None, "server", "",
                                                        it["verdict"]))
                    with lock:
                        for row in rows:
                            c.execute(f"INSERT OR REPLACE INTO screenshots({','.join(row)}) "
                                      f"VALUES({','.join('?' * len(row))})", tuple(row.values()))
                        c.execute("UPDATE results SET screenshot_home=?, screenshot_server=? WHERE source=? AND item_id=?",
                                  (rows[0]["sha256"], rows[1]["sha256"] if len(rows) > 1 else None, it["source"],
                                   it["item_id"]))
                        c.commit()
                        stats["ok" if rows[0]["sha256"] else "error"] += 1
            finally:
                if pw_box.get("ctx") is not None:
                    pw_box["ctx"].stop()

        threads = [threading.Thread(target=worker, args=(s,)) for s in slots]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        left = len(shot_backlog(c))
        print(f"{now()} screenshot di chiusura: {dict(stats)}, ne restano {left}", flush=True)
        return 0 if not left else 3
    finally:
        for s in slots:
            s.release()
        if c is not None:
            close_snapshot(c, sid)
            c.close()
        if run_lock is not None:
            run_lock.close()


# --- requeue ---------------------------------------------------------------------------------------------------

def cmd_requeue_suspect(a) -> int:
    """Drop the 'KO from home' rows that a dead tunnel may have produced before the 24/11 fix: every row of
    a session that could not read its exit IP, and every network failure. They are measured again."""
    c = db()
    n = c.execute("DELETE FROM results WHERE verdict='blocked_everywhere' AND (exit_ip='' OR home_kind='network') "
                  "AND home_error IS NULL").rowcount
    # 30/11: SOCKS proxy errors (a second tunnel was fighting for port 1080) and every KO of the window in which
    # the KO share jumped to 86-100% (25/11 19:30 - 26/11 01:00 UTC)
    # (only rows before the 1/12 fix: since then a proxy error is recorded only with the tunnel probes passing)
    n += c.execute("DELETE FROM results WHERE verdict='blocked_everywhere' AND ((lower(home_error) LIKE '%proxy%' "
                   "AND ts < '2026-12-01T07') OR ts BETWEEN '2026-11-25T19:30' AND '2026-11-26T01:00')").rowcount
    m = c.execute("UPDATE results SET verdict='invalid_url', home_kind='invalid_url' "
                  "WHERE verdict='blocked_everywhere' AND home_error LIKE 'URL rejected%'").rowcount
    c.commit()
    print(f"{n} esiti sospetti rimessi in coda; {m} link malformati riclassificati invalid_url")
    return 0


# contested period (W1-1, PVL-03/OPS-M1): from 25/11 to the 30/11 fix the tunnel was fought over by a second
# session and by other jobs, so a "KO from home" of that period may be the tunnel's, not the site's. Two criteria:
# - server-network (1/12): server outcome of network or 5xx, whatever home saw (the site may be down for everyone or
#   block only the datacenter: home is the only judge, and home was unreliable);
# - home-network (2/12, verification): a network failure seen FROM HOME (timeouts of 15 s through the tunnel), whatever
#   the server outcome; links written wrong ("ttps://": curl "Protocol ... not supported", "URL rejected") excluded.
CONTESTED_SINCE, CONTESTED_UNTIL = "2026-11-25T00:00", "2026-11-30T16:44"  # UTC, until 30/11 16:43:59Z
CONTESTED_OUTCOMES = ("timeout", "connection_closed", "connect_error", "network_other", "network_disagreement",
                      "dns_error", "http_5xx")
REQUEUE_CRITERIA = {
    "server-network": (f"server_outcome IN ({','.join(repr(o) for o in CONTESTED_OUTCOMES)})", "network/5xx"),
    "home-network": ("home_kind='network' AND COALESCE(home_error, '') NOT LIKE 'Protocol %' "
                     "AND COALESCE(home_error, '') NOT LIKE 'URL rejected%'", "home-network"),
    # 0.3 (2/12): a proxy error recorded as a verdict (0.1 of 1/12-2/12: "connection to proxy closed" with the probes
    # passing); measured again by 0.3, which defers it instead
    "home-proxy": ("home_kind='network' AND (lower(COALESCE(home_error, '')) LIKE '%proxy%' "
                   "OR lower(COALESCE(home_error, '')) LIKE '%socks%')", "home-proxy"),
    # 0.3 (2/12): `invalid_url` of the counter-check (curl refused the raw link) that pvl-L1-0.4 fetches in the browser
    # form (`fetch_url`, spaces encoded): measured again with fetch_url
    "browser-form": ("verdict='invalid_url' AND EXISTS (SELECT 1 FROM temp.browser_form b WHERE b.source=results.source "
                     "AND b.item_id=results.item_id)", "browser-form pvl-L1-0.4"),
}
# period of each criterion, UTC (--since/--before override it): the contested period; the night of 1-2/12 for the
# proxy errors (0.1 process from 2026-12-01T23:00:21Z); everything for the browser form
PROXY_NIGHT = ("2026-12-01T23:00", "2026-12-02T06:00")
REQUEUE_PERIOD = {"server-network": (CONTESTED_SINCE, CONTESTED_UNTIL), "home-network": (CONTESTED_SINCE, CONTESTED_UNTIL),
                  "home-proxy": PROXY_NIGHT, "browser-form": ("", "9999")}


def _browser_form_table(c: sqlite3.Connection) -> None:
    """temp.browser_form: pvl-level1 items that pvl-L1-0.4 does not call invalid_url but fetches in the browser form."""
    c.execute("CREATE TEMP TABLE IF NOT EXISTS browser_form(source TEXT, item_id TEXT, PRIMARY KEY(source, item_id))")
    c.execute("DELETE FROM temp.browser_form")
    rows = [(src, iid) for iid, (outcome, fetch_url) in level1_reclass().items()
            if outcome != "invalid_url" and fetch_url for src in ("pvl-level1", "pvl-level1-access")]
    c.executemany("INSERT OR IGNORE INTO temp.browser_form VALUES(?, ?)", rows)


def ensure_requeued(c: sqlite3.Connection, table: str = "results_requeued", at: str = "requeued_at") -> list[str]:
    """Table results_requeued: the columns of results plus reason and requeued_at (rows taken out of results
    to be measured again; kept, never deleted). Same shape for results_reclassified (rows before a reclassification)."""
    cols = [r[1] for r in c.execute("PRAGMA table_info(results)")]
    c.execute(f"CREATE TABLE IF NOT EXISTS {table}(reason TEXT, {at} TEXT)")
    have = {r[1] for r in c.execute(f"PRAGMA table_info({table})")}
    for col in cols:
        if col not in have:
            c.execute(f'ALTER TABLE {table} ADD COLUMN "{col}"')
    return cols


def cmd_requeue_contested(a) -> int:
    """Moves to results_requeued the 'KO from home' rows of the contested period that match the criterion (see
    REQUEUE_CRITERIA), after a backup copy; never while the counter-check runs nor inside the night window. The dry
    run only reads (any hour, no lock)."""
    crit = getattr(a, "criterion", "server-network")
    cond, label = REQUEUE_CRITERIA[crit]
    since, before = REQUEUE_PERIOD[crit]
    since, before = getattr(a, "since", None) or since, getattr(a, "before", None) or before
    verdict = "" if crit == "browser-form" else "verdict='blocked_everywhere' AND "
    where = f"{verdict}ts >= ? AND ts < ? AND {cond}"
    args = (since, before)
    prefix = "contested-tunnel" if crit in ("server-network", "home-network") else METHOD
    reason = f"{prefix} {since}Z..{before}Z {label}" if crit != "browser-form" else f"{prefix} {label}"
    if a.dry_run:
        c = db_ro()
        if c and crit == "browser-form":
            _browser_form_table(c)
        n = c.execute(f"SELECT count(*), count(DISTINCT host) FROM results WHERE {where}", args).fetchone() if c else (0, 0)
        if c:
            c.close()
        print(f"{n[0]} righe su {n[1]} host da rimettere in coda ({reason}; prova a vuoto)")
        return 0
    if not a.anytime and datetime.now(TZ).hour < 7:
        print("finestra notturna 00-07: requeue rifiutato (--anytime per forzare a controprova ferma)")
        return 2
    if run_processes():
        print("la controprova è in esecuzione (processo vivo): requeue rifiutato")
        return 2
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    lf = open(LOCK, "a")
    try:
        fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("la controprova è in esecuzione (lock tenuto): requeue rifiutato")
        lf.close()
        return 2
    try:
        c = db()
        if crit == "browser-form":
            _browser_form_table(c)
        n = c.execute(f"SELECT count(*), count(DISTINCT host) FROM results WHERE {where}", args).fetchone()
        if not n[0]:
            print(f"0 righe da rimettere in coda ({reason})")
            return 0
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        bak = DB.with_name(f"{DB.stem}.pre-requeue-{stamp}.sqlite")
        n_bak = 1
        while bak.exists():  # two requeues in the same second must not overwrite the first copy (2/12)
            n_bak += 1
            bak = DB.with_name(f"{DB.stem}.pre-requeue-{stamp}-{n_bak}.sqlite")
        dst = sqlite3.connect(bak)
        c.backup(dst)
        dst.close()
        cols = ensure_requeued(c)
        names = ",".join(f'"{x}"' for x in cols)
        with c:
            c.execute(f"INSERT INTO results_requeued(reason, requeued_at, {names}) "
                      f"SELECT ?, ?, {names} FROM results WHERE {where}", (reason, now(), *args))
            moved = c.execute(f"DELETE FROM results WHERE {where}", args).rowcount
        print(f"copia {bak.name}; {moved} righe su {n[1]} host spostate in results_requeued ({reason})")
        return 0
    finally:
        fcntl.flock(lf, fcntl.LOCK_UN)
        lf.close()


MALFORMED_WHERE = ("verdict='blocked_everywhere' AND (home_error LIKE 'URL rejected%' "
                   "OR home_error GLOB 'Protocol \"*\" not supported*')")


def cmd_reclassify_malformed(a) -> int:
    """Links written wrong measured by 0.1 ("ttps://", "www.https://": curl "Protocol ... not supported") are
    `invalid_url` as in 0.2 (Fabio 1/12: a link written wrong is a typed violation, never an origin block). No request:
    the home error already says it. The rows before the change are copied in results_reclassified (kept), after a
    backup of the DB; never while the counter-check runs nor inside the night window. The dry run only reads."""
    if a.dry_run:
        c = db_ro()
        n = c.execute(f"SELECT count(*), count(DISTINCT host) FROM results WHERE {MALFORMED_WHERE}").fetchone() \
            if c else (0, 0)
        if c:
            c.close()
        print(f"{n[0]} righe su {n[1]} host da riclassificare invalid_url (prova a vuoto)")
        return 0
    if not a.anytime and datetime.now(TZ).hour < 7:
        print("finestra notturna 00-07: riclassificazione rifiutata (--anytime per forzare a controprova ferma)")
        return 2
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    lf = open(LOCK, "a")
    try:
        fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("la controprova è in esecuzione (lock tenuto): riclassificazione rifiutata")
        lf.close()
        return 2
    try:
        c = db()
        n = c.execute(f"SELECT count(*), count(DISTINCT host) FROM results WHERE {MALFORMED_WHERE}").fetchone()
        if not n[0]:
            print("0 righe da riclassificare invalid_url")
            return 0
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        bak = DB.with_name(f"{DB.stem}.pre-reclassify-{stamp}.sqlite")
        dst = sqlite3.connect(bak)
        c.backup(dst)
        dst.close()
        cols = ensure_requeued(c, "results_reclassified", "reclassified_at")
        names = ",".join(f'"{x}"' for x in cols)
        with c:
            c.execute(f"INSERT INTO results_reclassified(reason, reclassified_at, {names}) "
                      f"SELECT ?, ?, {names} FROM results WHERE {MALFORMED_WHERE}",
                      (f"malformed-link {METHOD}: blocked_everywhere -> invalid_url", now()))
            m = c.execute(f"UPDATE results SET verdict='invalid_url', home_kind='invalid_url' "
                          f"WHERE {MALFORMED_WHERE}").rowcount
        print(f"copia {bak.name}; {m} righe su {n[1]} host riclassificate invalid_url (prima in results_reclassified)")
        return 0
    finally:
        fcntl.flock(lf, fcntl.LOCK_UN)
        lf.close()


# --- health (stall watchdog, W1-1 OPS-04) ----------------------------------------------------------------------

def _children() -> dict[int, list[int]]:
    out: dict[int, list[int]] = defaultdict(list)
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            ppid = tunnel._parent(int(d.name))
            if ppid:
                out[ppid].append(int(d.name))
    return out


def _cmdline(pid: int) -> str:
    try:
        return Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace").strip()
    except OSError:
        return ""


def _age_seconds(pid: int) -> float | None:
    """Seconds since the process started (/proc/<pid>/stat field 22, in clock ticks since boot)."""
    try:
        start = int(Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[19])
        uptime = float(Path("/proc/uptime").read_text().split()[0])
        return max(0.0, uptime - start / os.sysconf("SC_CLK_TCK"))
    except (OSError, ValueError, IndexError):
        return None


RUN_PATTERN = r"^\S*python[\d.]*\s+\S*countercheck\.py\b"  # the interpreter itself, not its flock/nice wrappers


def run_processes(pattern: str = RUN_PATTERN) -> list[int]:
    """The counter-check processes of this run: descendants of whoever holds the run lock (the watchdog's `flock`
    wrapper, or the process itself) whose command line matches. Nothing else is ever touched."""
    holders = lock_holders(LOCK)
    if not holders:
        return []
    kids, rx, out, seen = _children(), re.compile(pattern), [], set()
    stack = list(holders)
    while stack:
        pid = stack.pop()
        if pid in seen:
            continue
        seen.add(pid)
        if rx.search(_cmdline(pid)):
            out.append(pid)
        stack.extend(kids.get(pid, ()))
    return sorted(out)


def health(stall_minutes: float = 40, restart: bool = False, now_dt: datetime | None = None,
           pattern: str = RUN_PATTERN, tunnel_check=None) -> dict:
    """Is the counter-check alive but stuck? Inside the night window, a process alive for at least `stall_minutes`
    whose DB has no result newer than `stall_minutes` is stalled (30/11: a whole night lost with the process
    alive). The state goes to HEALTH (health.json) with the last alarms; with restart the process is stopped
    (TERM, then KILL after 30 s) and the watchdog's job line starts it again.
    Also an alarm (verification of 2/12): no process at all, the window open for at least `stall_minutes`, no
    `.finished` and no result in the last `stall_minutes` -> `not_running` (a run that dies at start, e.g. a new
    version, or a tunnel down all night); no action, the job line starts it when the tunnel is up."""
    real_time = now_dt is None  # ora reale: vale anche il recupero deciso da Fabio (tunnel.window_extension)
    now_dt = now_dt or datetime.now(timezone.utc)
    pids = run_processes(pattern)
    ages = [x for x in (_age_seconds(p) for p in pids) if x is not None]
    last = ""
    c = db_ro()
    if c is not None:
        try:
            last = c.execute("SELECT max(ts) FROM results").fetchone()[0] or ""
            try:  # un rinvio (0.3, errore del proxy, nessun verdetto) è lavoro fatto: non è un blocco (3/12)
                dlast = c.execute("SELECT max(last_ts) FROM deferred").fetchone()[0] or ""
                last = max(last, dlast)
            except sqlite3.Error:
                pass
        except sqlite3.Error:
            last = ""
        finally:
            c.close()
    since = None
    if last:
        try:
            since = (now_dt - datetime.fromisoformat(last)).total_seconds() / 60
        except ValueError:
            since = None
    in_window = tunnel.in_night_window() if real_time else tunnel.in_night_window(now_dt)
    finished = DB.with_suffix(".finished").exists() or (WORK / f"countercheck-{RUN}.finished").exists()
    age_min = (min(ages) / 60) if ages else None
    local = now_dt.astimezone(TZ)
    window_min = (local - local.replace(hour=0, minute=0, second=0, microsecond=0)).total_seconds() / 60
    tunnel_up = None
    if finished:
        status = "finished"
    elif not pids and in_window and window_min >= stall_minutes and (since is None or since >= stall_minutes):
        status = "not_running"
        tunnel_up = bool((tunnel_check or origins.residential_available)())
    elif not pids:
        status = "idle" if in_window else "outside_window"
    elif not in_window:
        status = "running_outside_window"
    elif age_min is not None and age_min >= stall_minutes and (since is None or since >= stall_minutes):
        status = "stalled"
    else:
        status = "ok"
    prev = {}
    try:
        prev = json.loads(HEALTH.read_text())
    except (OSError, ValueError):
        prev = {}
    alarms = list(prev.get("alarms") or [])[-19:]
    action = ""
    if status == "stalled":
        action = "none"
        if restart:
            action = "stopped" if stop_processes(pids) else "stop_failed"
        alarms.append({"ts": now_dt.isoformat(timespec="seconds"), "kind": "stalled", "pids": pids,
                       "last_result_ts": last, "minutes_since_last_result": None if since is None else round(since, 1),
                       "process_age_minutes": None if age_min is None else round(age_min, 1), "action": action})
    elif status == "not_running":
        action = "none"
        alarms.append({"ts": now_dt.isoformat(timespec="seconds"), "kind": "not_running", "pids": [],
                       "last_result_ts": last, "minutes_since_last_result": None if since is None else round(since, 1),
                       "tunnel_port_open": tunnel_up, "action": action})
    out = {"job": f"residential-countercheck-{RUN}", "version": METHOD, "checked_at": now_dt.isoformat(timespec="seconds"),
           "status": status, "action": action, "night_window": in_window, "pids": pids,
           "process_age_minutes": None if age_min is None else round(age_min, 1), "last_result_ts": last,
           "minutes_since_last_result": None if since is None else round(since, 1), "stall_minutes": stall_minutes,
           "tunnel_port_open": tunnel_up, "alarm": status in ("stalled", "not_running"), "alarms": alarms}
    if prev.get("brake"):  # 0.3: the last brake of the run (written by the run itself) stays visible
        out["brake"] = prev["brake"]
    HEALTH.parent.mkdir(parents=True, exist_ok=True)
    tmp = HEALTH.with_name(f"{HEALTH.name}.{os.getpid()}.part")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, HEALTH)
    return out


def stop_processes(pids: list[int], grace: float = 30.0) -> bool:
    """TERM, then KILL after `grace` s; True when they are all gone and the run lock is free."""
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for p in pids:
            try:
                os.kill(p, sig)
            except ProcessLookupError:
                pass
            except PermissionError:
                return False
        end = time.monotonic() + grace
        while time.monotonic() < end:
            if not any(Path(f"/proc/{p}").exists() and not _zombie(p) for p in pids):
                break
            time.sleep(0.5)
        else:
            continue
        break
    end = time.monotonic() + grace
    while lock_holders(LOCK) and time.monotonic() < end:
        time.sleep(0.5)
    return not lock_holders(LOCK)


def _zombie(pid: int) -> bool:
    try:
        return Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[0] == "Z"
    except (OSError, IndexError):
        return True


def cmd_health(a) -> int:
    h = health(a.stall_minutes, restart=a.restart)
    if h["alarm"] or a.verbose:  # the watchdog log gets a line only on alarm
        print(f"{h['checked_at']} health {h['job']}: {h['status']}"
              + (f" (ultimo esito {h['minutes_since_last_result']} min fa, azione {h['action']})" if h["alarm"] else ""))
    return 1 if h["alarm"] else 0


# --- status and report -----------------------------------------------------------------------------------------

def summarize() -> dict:
    """Rows of results and candidates per source (`keys`: the candidate (source, item_id) pairs)."""
    c = db_ro()
    rows = c.execute("SELECT source, host, server_outcome, phase, verdict, accepted_by FROM results").fetchall() if c else []
    if c:
        c.close()
    cand = items(warn=lambda *_: None)
    total = Counter(i["source"] for i in cand)
    return dict(rows=rows, total=total, keys={_key(i) for i in cand})


def cmd_status(a) -> int:
    s = summarize()
    tested = Counter(r[0] for r in s["rows"])
    for src in sorted(set(s["total"]) | set(tested), key=lambda x: (x not in BUILTIN_SOURCES, x)):
        v = Counter(r[4] for r in s["rows"] if r[0] == src)
        print(f"{src}: {tested[src]}/{s['total'].get(src, 0)} URL provati; {dict(v)}")
    c = db_ro()
    if c is not None:
        try:
            if c.execute("SELECT 1 FROM sqlite_master WHERE name='results_requeued'").fetchone():
                for reason, q, qh in c.execute("SELECT reason, count(*), count(DISTINCT host) FROM results_requeued "
                                               "GROUP BY 1 ORDER BY min(requeued_at)"):
                    print(f"rimessi in coda ({reason}): {q} URL su {qh} host")
                p = requeued_pending(c, s["keys"])
                print(f"ancora da rifare: {len(requeued_pending_hosts(c, s['keys']))} host; campioni {sum(p['sample'].values())} URL "
                      f"su {len(p['sample'])} host, escalation {sum(p['escalation'].values())} URL su "
                      f"{len(p['escalation'])} host; escalation che non si rifanno (nuovo campione respinto da casa): "
                      f"{sum(p['dead_escalation'].values())} URL su {len(p['dead_escalation'])} host")
            if c.execute("SELECT 1 FROM sqlite_master WHERE name='deferred'").fetchone():
                keys, hosts = held(c)
                d = c.execute("SELECT count(*), count(DISTINCT host), sum(server_dns='no_address') FROM deferred d "
                              "WHERE NOT EXISTS (SELECT 1 FROM results r WHERE r.source=d.source "
                              "AND r.item_id=d.item_id)").fetchone()
                print(f"rinviati per errore del proxy (0.3, nessun verdetto): {d[0]} URL su {d[1]} host; fermi: "
                      f"{len(hosts)} host senza indirizzo anche dal server ({d[2] or 0} URL), {len(keys)} URL rinviati "
                      f"in {DEFER_HOLD_NIGHTS} notti; gli altri si riprovano alla sessione successiva")
            if c.execute("SELECT 1 FROM sqlite_master WHERE name='screenshots'").fetchone():
                n, ok, big = c.execute("SELECT count(*), sum(sha256 != ''), sum(bytes >= ?) FROM screenshots",
                                       (SHOT_MAX_BYTES,)).fetchone()
                print(f"screenshot di chiusura: {n} ({ok or 0} salvati, {big or 0} oltre 80 KB); "
                      f"casi chiusi ancora senza screenshot (host × verdetto): {len(shot_backlog(c))}")
        finally:
            c.close()
    return 0


def e(x) -> str:
    return html.escape(str(x))


def fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")


VERDICT_LABEL = {"datacenter_blocked": "bloccato solo dal datacenter", "blocked_everywhere": "KO anche da casa",
                 "recovered": "ora funziona ovunque"}


def report() -> Path:
    s = summarize()
    rows = s["rows"]
    gen = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    parts = []
    sources = [x for x in BUILTIN_SOURCES if x != "pvl-level1-tls-waf" or s["total"].get(x)]
    sources += sorted(x for x in set(s["total"]) | {r[0] for r in rows} if x not in BUILTIN_SOURCES)
    for src in sources:
        title = SOURCE_TITLES.get(src, f"Fonte esterna {src}")
        rs = [r for r in rows if r[0] == src]
        host_v: dict[str, Counter] = defaultdict(Counter)
        for r in rs:
            host_v[r[1]][r[4]] += 1
        hv = Counter("datacenter_blocked" if v["datacenter_blocked"] else
                     ("recovered" if v["recovered"] else "blocked_everywhere") for v in host_v.values())
        uv = Counter(r[4] for r in rs)
        by_out = defaultdict(Counter)
        for r in rs:
            by_out[r[2]][r[4]] += 1
        t_rows = "".join(f"<tr><td>{e(o)}</td>" + "".join(f"<td class='n'>{fmt(by_out[o][k])}</td>" for k in VERDICT_LABEL)
                         + "</tr>" for o in sorted(by_out, key=lambda o: ORDER.get(o, 99)))
        top = sorted(((h, v) for h, v in host_v.items() if v["datacenter_blocked"]),
                     key=lambda x: -x[1]["datacenter_blocked"])[:30]
        h_rows = "".join(f"<tr><td>{e(h)}</td><td class='n'>{fmt(v['datacenter_blocked'])}</td>"
                         f"<td class='n'>{fmt(sum(v.values()))}</td></tr>" for h, v in top)
        parts.append(f"""<h2>{e(title)}</h2>
<p class="mut">{fmt(len(rs))} URL provati su {fmt(s['total'].get(src, 0))} candidati · {fmt(len(host_v))} host</p>
<div class="tiles">{''.join(f"<div class='tile'><span class='mut'>host: {e(VERDICT_LABEL[k])}</span><b>{fmt(hv[k])}</b><span class='mut'>{fmt(uv[k])} URL</span></div>" for k in VERDICT_LABEL)}</div>
<h3>Esito dal server × esito da casa (URL)</h3>
<div class="tw"><table><tr><th>esito dal server</th>{''.join(f"<th class='n'>{e(v)}</th>" for v in VERDICT_LABEL.values())}</tr>{t_rows}</table></div>
<h3>Host bloccati solo dal datacenter (primi 30)</h3>
<div class="tw"><table><tr><th>host</th><th class="n">URL ok da casa, KO dal server</th><th class="n">URL provati</th></tr>{h_rows}</table></div>""")
    from visibilita_pa.dashboards.pvl_level1 import CSS
    page = f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Controprova residenziale</title><style>{CSS}h3{{font-size:14px;margin:18px 0 8px}}</style></head><body><main>
<p class="mut"><a href="../index.html">← indice</a></p>
<h1>Controprova residenziale</h1>
<p class="mut">metodo {METHOD} · pagina generata {gen}</p>
<div class="note">Gli URL che dal server risultano KO (WAF, CAPTCHA, errori di rete, 5xx) vengono riprovati da una
connessione residenziale. Per ogni host si provano prima 2 URL e, se dalla connessione residenziale passano, tutti. Ogni
URL che passa viene subito riprovato anche dal server: se dal server è ancora KO il blocco dipende dall'IP del
datacenter, altrimenti il sito nel frattempo è cambiato. Stati <b>proposti, non validati</b> (ROADMAP R2.5).</div>
{''.join(parts)}
</main></body></html>"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    return OUT


def main() -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--run", default=DEFAULT_RUN, help="counter-check run: lavoro/residential/countercheck-<run>.sqlite")
    common.add_argument("--level1-run", default=DEFAULT_LEVEL1_RUN, help="PVL L1 run: lavoro/pvl-level1/<run>/level1.csv")
    common.add_argument("--cross-run", default=DEFAULT_CROSS_RUN, help="cross-pvl run: lavoro/at-map/<run>.sqlite")
    common.add_argument("--tls-diagnosis", default=str(DEFAULT_TLS_DIAGNOSIS), help="TLS diagnosis CSV (WAF certificates)")
    common.add_argument("--sources-dir", default=str(WORK / "sources"), help="external URL lists, one CSV per source")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", parents=[common])
    r.add_argument("--slot", default="fabio")
    r.add_argument("--parallel", type=int, default=3)
    r.add_argument("--sample", type=int, default=2)
    r.add_argument("--limit-hosts", type=int, default=0, help="smoke test: only the first N hosts to do")
    r.add_argument("--until", default="", help="HH:MM Europe/Rome: stop cleanly at that time (night window, rc 3)")
    r.add_argument("--screenshots", choices=("host", "all", "none"), default="host",
                   help="closing screenshots: one per host and verdict (default), every closing case, none")
    r.add_argument("--slot-wait", type=float, default=600, help="seconds to wait for the first tunnel slot")
    b = sub.add_parser("screenshots", parents=[common], help="closing screenshots of the cases closed without one")
    b.add_argument("--slot", default="fabio")
    b.add_argument("--parallel", type=int, default=3)
    b.add_argument("--limit", type=int, default=0)
    b.add_argument("--until", default="07:00")
    b.add_argument("--slot-wait", type=float, default=600)
    sub.add_parser("status", parents=[common])
    sub.add_parser("requeue-suspect", parents=[common])
    q = sub.add_parser("requeue-contested", parents=[common], help="rows of the contested tunnel period back in the queue")
    q.add_argument("--criterion", choices=tuple(REQUEUE_CRITERIA), default="server-network",
                   help="server-network (1/12): server outcome of network or 5xx; home-network (2/12): network failure "
                        "seen from home, links written wrong excluded; home-proxy (0.3): proxy error recorded as a "
                        "verdict, night of 1-2/12; browser-form (0.3): invalid_url that pvl-L1-0.4 fetches")
    q.add_argument("--since", default="", help="UTC ISO start of the period (default: the criterion's)")
    q.add_argument("--before", default="", help="UTC ISO end of the period, excluded (default: the criterion's)")
    q.add_argument("--dry-run", action="store_true")
    q.add_argument("--anytime", action="store_true", help="also inside the 00-07 window (counter-check stopped)")
    m = sub.add_parser("reclassify-malformed", parents=[common],
                       help="links written wrong of 0.1 (curl 'Protocol ... not supported') to invalid_url, no request")
    m.add_argument("--dry-run", action="store_true")
    m.add_argument("--anytime", action="store_true", help="also inside the 00-07 window (counter-check stopped)")
    h = sub.add_parser("health", parents=[common], help="stall watchdog: lavoro/residential/health.json")
    h.add_argument("--stall-minutes", type=float, default=40)
    h.add_argument("--restart", action="store_true", help="stop a stalled process (the watchdog starts it again)")
    h.add_argument("--verbose", action="store_true")
    sub.add_parser("report", parents=[common])
    a = ap.parse_args()
    configure(a.run, a.level1_run, a.cross_run, a.sources_dir, a.tls_diagnosis)
    if a.cmd == "run":
        return cmd_run(a)
    if a.cmd == "requeue-suspect":
        return cmd_requeue_suspect(a)
    if a.cmd == "requeue-contested":
        return cmd_requeue_contested(a)
    if a.cmd == "reclassify-malformed":
        return cmd_reclassify_malformed(a)
    if a.cmd == "health":
        return cmd_health(a)
    if a.cmd == "screenshots":
        return cmd_screenshots(a)
    if a.cmd == "status":
        return cmd_status(a)
    print(f"scritto {report()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
