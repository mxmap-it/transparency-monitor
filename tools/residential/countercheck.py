"""Residential counter-check of the server-side failures that may depend on the origin IP (probe-0.2).

    .venv/bin/python tools/residential/countercheck.py run [--slot fabio] [--parallel 3] [--sample 2]
    .venv/bin/python tools/residential/countercheck.py status
    .venv/bin/python tools/residential/countercheck.py report      # -> build/residential/index.html

Sources (fixed list, `SOURCES`):
  cross-pvl   pairs of run cross-pvl-2026-11 rejected from the server (WAF, captcha, network, 5xx)
  pvl-level1  KO confirmed on 3 days of run 2026-11-pvl with a network/5xx outcome
              (tls_invalid excluded: certificate validity does not depend on the client IP)

Per host (sampling, decision of the agent 22/11, to be validated): `--sample` URLs first; if home gets
through on at least one, every URL of that host is tested (escalation). A URL accepted from home is
re-fetched at once from the server: server still KO -> `datacenter_blocked`; server OK too ->
`recovered` (the site changed since the server measurement, not an origin block). Not accepted from home
-> `blocked_everywhere`. Network failures do not climb the ladder (they do not depend on the client).
Tunnel lost during a fetch -> the result is discarded and the run stops with rc 2 (the watchdog
restarts it when the tunnel is back); never recorded as a failure.
Resumable: results in lavoro/residential/countercheck-2026-11.sqlite, one row per (source, item_id).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import sqlite3
import sys
import threading
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core import clients, origins  # noqa: E402
from visibilita_pa.core.common import UA_BOT  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.core.probes import checks  # noqa: E402

DB = ROOT / "lavoro" / "residential" / "countercheck-2026-11.sqlite"
OUT = ROOT / "build" / "residential" / "index.html"
METHOD = "residential-countercheck-0.1"
CROSS_OUTCOMES = ("waf_blocked", "captcha", "rate_limited", "http_5xx", "connection_closed", "connect_error",
                  "timeout", "dns_error")
PVL_OUTCOMES = ("http_5xx", "connection_closed", "connect_error", "network_other", "rate_limited",
                "network_disagreement", "dns_error", "timeout")
# access answers of PVL L1 (not subject to the 3-day rule, so never "confirmed"): the most likely origin
# blocks, added 24/11 (source pvl-level1-access); 401/403/429 only among the generic 4xx
ACCESS_OUTCOMES = ("waf_blocked", "captcha", "empty_page", "tool_error")
ACCESS_4XX = ("401", "403", "429")
# cheapest and most informative first: WAF/5xx answer fast, timeouts cost 60 s each
ORDER = {o: i for i, o in enumerate(("waf_blocked", "captcha", "http_4xx", "empty_page", "tool_error",
                                     "rate_limited", "http_5xx", "connection_closed",
                                     "connect_error", "network_other", "network_disagreement", "dns_error",
                                     "timeout"))}
PARALLEL_CAP = 3  # TUNNEL-REPORT 6/11: one SSH session degrades above 3 in parallel


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def host_of(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def db() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, check_same_thread=False)
    c.execute("""CREATE TABLE IF NOT EXISTS results(source TEXT, item_id TEXT, url TEXT, host TEXT,
        server_outcome TEXT, phase TEXT, home_accepted INTEGER, home_kind TEXT, home_status INTEGER,
        accepted_by TEXT, active_block TEXT, ladder TEXT, server_now_accepted INTEGER, server_now_kind TEXT,
        verdict TEXT, exit_ip TEXT, ts TEXT, method_version TEXT, PRIMARY KEY(source, item_id))""")
    if "home_error" not in {r[1] for r in c.execute("PRAGMA table_info(results)")}:
        c.execute("ALTER TABLE results ADD COLUMN home_error TEXT")
    return c


def items() -> list[dict]:
    """All candidate URLs of both sources (deterministic order)."""
    out = []
    xdb = ROOT / "lavoro" / "at-map" / "cross-pvl-2026-11.sqlite"
    if xdb.exists():
        c = sqlite3.connect(xdb)
        q = f"SELECT entity_id, url, outcome FROM pairs_done WHERE outcome IN ({','.join('?' * len(CROSS_OUTCOMES))})"
        for eid, url, o in c.execute(q, CROSS_OUTCOMES):
            out.append(dict(source="cross-pvl", item_id=f"{eid}|{url}", url=url, host=host_of(url), server_outcome=o))
    csvp = ROOT / "lavoro" / "pvl-level1" / "2026-11-pvl" / "level1.csv"
    if csvp.exists():
        with csvp.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r["confirmation"].startswith("confirmed") and r["outcome"] in PVL_OUTCOMES:
                    src = "pvl-level1"
                elif r["outcome"] in ACCESS_OUTCOMES or (r["outcome"] == "http_4xx" and r["status"] in ACCESS_4XX):
                    src = "pvl-level1-access"
                else:
                    continue
                out.append(dict(source=src, item_id=r["url_id"], url=r["url"],
                                host=r["host"] or host_of(r["url"]), server_outcome=r["outcome"]))
    return [i for i in out if i["host"]]


def sample_of(urls: list[dict], k: int) -> list[dict]:
    """Deterministic sample: the k items with the smallest hash (stable across restarts)."""
    return sorted(urls, key=lambda i: hashlib.sha256(i["item_id"].encode()).hexdigest())[:k]


class TunnelLost(Exception):
    pass


_probe = {"ts": 0.0, "ok": False}
PROBE_TARGETS = ("https://www.google.com/", "https://www.wikipedia.org/")
TUNNEL_WAIT = 20 * 60  # seconds a worker waits for the tunnel before the run stops (rc 2, watchdog restarts)
_probe_lock = threading.Lock()


def tunnel_ok(origin) -> bool:
    """The tunnel really reaches the internet (not only: the SOCKS port is open). A stale session keeps
    the port open while every request fails: that was taken for 'KO from home' before 24/11. A success is
    cached 20 s; a failure is believed only after 3 probes on 2 targets (one slow answer of the home line
    used to stop the whole run, 24/11)."""
    import subprocess
    import time
    with _probe_lock:
        if _probe["ok"] and time.time() - _probe["ts"] < 20:
            return True
        ok = False
        for i, target in enumerate((PROBE_TARGETS * 2)[:3]):
            if i:
                time.sleep(5)
            r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "25", *origin.curl_args, target],
                               capture_output=True)
            if r.returncode == 0:
                ok = True
                break
        _probe.update(ts=time.time(), ok=ok)
        return ok


def wait_tunnel(origin, max_wait: int = TUNNEL_WAIT) -> bool:
    """Waits for the tunnel to come back (PC restart, line blip) instead of ending the run; True if back."""
    import time
    end = time.time() + max_wait
    while time.time() < end:
        time.sleep(30)
        if tunnel_ok(origin):
            return True
    return False


def check_one(it: dict, origin, pacer: Pacer, pw_box: dict, exit_ip: str, retried: bool = False) -> dict:
    url, host = it["url"], it["host"]
    with pacer(host):
        first = clients.attempt("bot", url, origin=origin)
    attempts = [first]
    if not first["accepted"] and first["kind"] != "network":
        if pw_box.get("pw") is None:
            from playwright.sync_api import sync_playwright
            pw_box["ctx"] = sync_playwright().start()
            pw_box["pw"] = pw_box["ctx"]
        attempts = clients.run_ladder(url, pacer, pw=pw_box["pw"], first=first, origin=origin)
    s = clients.summary(attempts)
    ok = bool(s["accepted_by"])
    err = attempts[-1].get("errore") or ""
    if not ok and err.startswith("URL rejected"):
        # malformed link as published in PVL (spaces, text after the URL): nobody can open it, not an origin block
        return dict(home_error=err[:200], home_accepted=0, home_kind="invalid_url", home_status=None,
                    accepted_by="", active_block="", ladder=json.dumps(s["clients"]), server_now_accepted=None,
                    server_now_kind=None, verdict="invalid_url", exit_ip=exit_ip, ts=now(), method_version=METHOD)
    # an error of the SOCKS proxy is a tunnel failure only while the tunnel probes fail too: with the tunnel up,
    # "connection to proxy closed" means the home end could not open the connection (DNS or TCP failure at home;
    # e.g. a domain that no longer exists). 25-26/11: second tunnel on 1080; 1/12: endless loop on 3 dead hosts.
    proxy_fail = any("proxy" in (a.get("errore") or "").lower() for a in attempts)
    if proxy_fail:
        _probe.update(ts=0.0, ok=False)  # fresh probe, not the cached one
    if not ok and ((proxy_fail and not retried) or not tunnel_ok(origin)):
        _probe.update(ts=0.0, ok=False)
        if proxy_fail and tunnel_ok(origin):  # tunnel fine: redo the URL once, then keep the verdict
            return check_one(it, origin, pacer, pw_box, exit_ip, retried=True)
        # a failure seen while the tunnel is down says nothing about the site: wait, then redo the URL
        print(f"{now()} tunnel non risponde durante {url}: attendo fino a {TUNNEL_WAIT // 60} min", flush=True)
        if not wait_tunnel(origin):
            raise TunnelLost(url)
        print(f"{now()} tunnel di nuovo su: riprovo {url}", flush=True)
        return check_one(it, origin, pacer, pw_box, exit_ip, retried)
    srv_ok, srv_kind = None, None
    if ok:  # same moment, from the server: separates an origin block from a site fixed since
        with pacer(host):
            srv = clients.attempt("bot", url)
        srv_ok, srv_kind = srv["accepted"], srv["kind"]
    verdict = ("recovered" if srv_ok else "datacenter_blocked") if ok else "blocked_everywhere"
    last = next((a for a in attempts if a["accepted"]), attempts[-1])
    return dict(home_error=(attempts[-1].get("errore") or "")[:200], home_accepted=int(ok), home_kind=last["kind"], home_status=last.get("status"),
                accepted_by=s["accepted_by"], active_block=s["active_block"], ladder=json.dumps(s["clients"]),
                server_now_accepted=None if srv_ok is None else int(srv_ok), server_now_kind=srv_kind,
                verdict=verdict, exit_ip=exit_ip, ts=now(), method_version=METHOD)


def deadline(until: str):
    """Next occurrence of HH:MM Europe/Rome as an aware datetime, or None."""
    if not until:
        return None
    from datetime import timedelta
    from zoneinfo import ZoneInfo
    tz = ZoneInfo("Europe/Rome")
    h, m = map(int, until.split(":"))
    t = datetime.now(tz).replace(hour=h, minute=m, second=0, microsecond=0)
    return t if t > datetime.now(tz) else t + timedelta(days=1)


def cmd_run(a) -> int:
    slot = a.slot
    end = deadline(getattr(a, "until", ""))
    paused = threading.Event()
    if not origins.residential_available(slot):
        print(f"{now()} tunnel residential/{slot} down: nothing done")
        return 2
    origin = origins.residential(slot)
    exit_ip = origins.exit_ip(origin).get("ip", "")
    if not exit_ip or not tunnel_ok(origin):
        print(f"{now()} tunnel residential/{slot}: porta aperta ma non esce su internet: nothing done", flush=True)
        return 2
    c = db()
    done = {(s, i): v for s, i, v in c.execute("SELECT source, item_id, home_accepted FROM results")}
    by_host: dict[str, list[dict]] = defaultdict(list)
    for it in items():
        by_host[it["host"]].append(it)
    first = requeued_pending_hosts(c)  # requeued hosts first (W1-1: before the night of 2-3/12)
    hosts = sorted(by_host, key=lambda h: (h not in first, min(ORDER.get(i["server_outcome"], 99) for i in by_host[h]), h))
    todo = [h for h in hosts if any((i["source"], i["item_id"]) not in done for i in by_host[h])]
    if a.limit_hosts:
        todo = todo[: a.limit_hosts]
    print(f"{now()} countercheck: {sum(map(len, by_host.values()))} URL, {len(hosts)} host, "
          f"{len(todo)} host da fare, exit ip {exit_ip}", flush=True)
    pacer, lock, stop = Pacer(), threading.Lock(), threading.Event()
    qi = iter(todo)
    stats = Counter()

    def record(it, phase, r):
        with lock:
            c.execute("INSERT OR REPLACE INTO results VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (it["source"], it["item_id"], it["url"], it["host"], it["server_outcome"], phase,
                       r["home_accepted"], r["home_kind"], r["home_status"], r["accepted_by"], r["active_block"],
                       r["ladder"], r["server_now_accepted"], r["server_now_kind"], r["verdict"], r["exit_ip"],
                       r["ts"], r["method_version"], r["home_error"]))
            c.commit()
            done[(it["source"], it["item_id"])] = r["home_accepted"]
            stats[r["verdict"]] += 1
            n = sum(stats.values())
            if n % 100 == 0:
                print(f"{now()} countercheck: {n} URL in questa sessione {dict(stats)}", flush=True)
            if n % 500 == 0:
                report()

    def worker():
        pw_box: dict = {}
        try:
            while not stop.is_set():
                if end and datetime.now(timezone.utc) >= end:
                    paused.set()
                    return
                with lock:
                    h = next(qi, None)
                if h is None:
                    return
                urls = by_host[h]
                sample = sample_of(urls, a.sample)
                sample_ids = {i["item_id"] for i in sample}
                for it in sample:
                    if stop.is_set():
                        return
                    if (it["source"], it["item_id"]) in done:
                        continue
                    record(it, "sample", check_one(it, origin, pacer, pw_box, exit_ip))
                if any(done.get((i["source"], i["item_id"])) for i in sample):
                    for it in urls:
                        if stop.is_set():
                            return
                        if it["item_id"] in sample_ids or (it["source"], it["item_id"]) in done:
                            continue
                        record(it, "escalation", check_one(it, origin, pacer, pw_box, exit_ip))
        except TunnelLost as exc:
            print(f"{now()} tunnel perso durante {exc}: stop (nessun esito registrato)", flush=True)
            stop.set()
        finally:
            if pw_box.get("ctx") is not None:
                pw_box["ctx"].stop()

    threads = [threading.Thread(target=worker) for _ in range(max(1, min(a.parallel, PARALLEL_CAP)))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if stop.is_set():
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
# session and by other jobs, so a network failure or a 5xx seen from home in that period says nothing about the site
CONTESTED_SINCE, CONTESTED_UNTIL = "2026-11-25T00:00", "2026-11-30T16:44"  # UTC, until 30/11 16:43:59Z
CONTESTED_OUTCOMES = ("timeout", "connection_closed", "connect_error", "network_other", "network_disagreement",
                      "dns_error", "http_5xx")
LOCK = DB.parent / "countercheck.lock"


def ensure_requeued(c: sqlite3.Connection) -> list[str]:
    """Table results_requeued: the columns of results plus reason and requeued_at (rows taken out of results
    to be measured again; kept, never deleted)."""
    cols = [r[1] for r in c.execute("PRAGMA table_info(results)")]
    c.execute("CREATE TABLE IF NOT EXISTS results_requeued(reason TEXT, requeued_at TEXT)")
    have = {r[1] for r in c.execute("PRAGMA table_info(results_requeued)")}
    for col in cols:
        if col not in have:
            c.execute(f'ALTER TABLE results_requeued ADD COLUMN "{col}"')
    return cols


def requeued_pending_hosts(c: sqlite3.Connection) -> set[str]:
    """Hosts with a requeued URL not measured again yet: the run does them first."""
    if not c.execute("SELECT 1 FROM sqlite_master WHERE name='results_requeued'").fetchone():
        return set()
    return {h for (h,) in c.execute("SELECT DISTINCT q.host FROM results_requeued q WHERE NOT EXISTS "
                                    "(SELECT 1 FROM results r WHERE r.source=q.source AND r.item_id=q.item_id)")}


def cmd_requeue_contested(a) -> int:
    """Moves to results_requeued the 'KO from home' rows of the contested period with a network or 5xx
    server outcome, after a backup copy; never while the counter-check runs nor inside the night window."""
    import fcntl
    from zoneinfo import ZoneInfo
    if not a.anytime and datetime.now(ZoneInfo("Europe/Rome")).hour < 7:
        print("finestra notturna 00-07: requeue rifiutato (--anytime per forzare a controprova ferma)")
        return 2
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    lf = open(LOCK, "a")
    try:
        fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("la controprova è in esecuzione (lock tenuto): requeue rifiutato")
        return 2
    try:
        c = db()
        where = (f"verdict='blocked_everywhere' AND ts >= ? AND ts < ? AND server_outcome IN "
                 f"({','.join('?' * len(CONTESTED_OUTCOMES))})")
        args = (CONTESTED_SINCE, CONTESTED_UNTIL, *CONTESTED_OUTCOMES)
        n = c.execute(f"SELECT count(*), count(DISTINCT host) FROM results WHERE {where}", args).fetchone()
        if a.dry_run or not n[0]:
            print(f"{n[0]} righe su {n[1]} host da rimettere in coda{' (prova a vuoto)' if a.dry_run else ''}")
            return 0
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        bak = DB.with_name(f"{DB.stem}.pre-requeue-{stamp}.sqlite")
        with sqlite3.connect(bak) as dst:
            c.backup(dst)
        cols = ensure_requeued(c)
        names = ",".join(f'"{x}"' for x in cols)
        reason = f"contested-tunnel {CONTESTED_SINCE}Z..{CONTESTED_UNTIL}Z network/5xx"
        with c:
            c.execute(f"INSERT INTO results_requeued(reason, requeued_at, {names}) "
                      f"SELECT ?, ?, {names} FROM results WHERE {where}", (reason, now(), *args))
            moved = c.execute(f"DELETE FROM results WHERE {where}", args).rowcount
        print(f"copia {bak.name}; {moved} righe su {n[1]} host spostate in results_requeued ({reason})")
        return 0
    finally:
        fcntl.flock(lf, fcntl.LOCK_UN)
        lf.close()


def summarize() -> dict:
    c = db()
    rows = c.execute("SELECT source, host, server_outcome, phase, verdict, accepted_by FROM results").fetchall()
    total = Counter(i["source"] for i in items())
    return dict(rows=rows, total=total)


def cmd_status(a) -> int:
    s = summarize()
    tested = Counter(r[0] for r in s["rows"])
    for src, n in s["total"].items():
        v = Counter(r[4] for r in s["rows"] if r[0] == src)
        print(f"{src}: {tested[src]}/{n} URL provati; {dict(v)}")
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
    for src, title in (("cross-pvl", "Sezioni AT dai link PVL (cross-pvl)"), ("pvl-level1", "PVL livello 1, KO su 3 giorni dal server"),
                       ("pvl-level1-access", "PVL livello 1, accesso negato dal server (WAF, 403, CAPTCHA)")):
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
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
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
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--slot", default="fabio")
    r.add_argument("--parallel", type=int, default=3)
    r.add_argument("--sample", type=int, default=2)
    r.add_argument("--limit-hosts", type=int, default=0, help="smoke test: only the first N hosts to do")
    r.add_argument("--until", default="", help="HH:MM Europe/Rome: stop cleanly at that time (night window, rc 3)")
    sub.add_parser("status")
    sub.add_parser("requeue-suspect")
    q = sub.add_parser("requeue-contested", help="rows of the contested tunnel period back in the queue")
    q.add_argument("--dry-run", action="store_true")
    q.add_argument("--anytime", action="store_true", help="also inside the 00-07 window (counter-check stopped)")
    sub.add_parser("report")
    a = ap.parse_args()
    if a.cmd == "run":
        return cmd_run(a)
    if a.cmd == "requeue-contested":
        return cmd_requeue_contested(a)
    if a.cmd == "requeue-suspect":
        return cmd_requeue_suspect(a)
    if a.cmd == "status":
        return cmd_status(a)
    print(f"scritto {report()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
