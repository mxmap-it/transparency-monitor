"""indicepa-expand: independent validation of controllo_pubblico via the entity's own
website (decision perimetro-2026-11-11 p.2, update 11/11 evening: MEF self-declaration
alone is not enough). For each entity with obligation_class=controllo_pubblico and a
website fact, fetch the homepage and look for self-declared transparency signals:

    societa_trasparente   a "Società trasparente" / "Amministrazione trasparente" link
    dlgs33                mention of d.lgs. 33/2013
    l190                  mention of L. 190/2012 / anticorruzione section
    socio_pubblico        "socio unico ... [comune|provincia|regione]" / "in house" /
                          "a totale capitale pubblico" / "controllo pubblico"

Any signal -> fact control_evidence (source site_crawl, measured). societa_trasparente
or socio_pubblico counts as independent confirmation: obligation_class is upgraded to
confirmed (two independent sources: MEF census + the entity's own site). Resumable,
>=5 s per request. Usage: ... validate_control.py [--limit N]

Via casa (`--retry-errors`, `--recheck-home-errors`, `--recheck-rc97`; ops-pace-0.4, regola g1 di D8): come
confirm_sites.py, uno slot di core/tunnel.py (lavoro `indicepa-recheck`) e `Slot.admit_url()` prima di ogni sito;
senza slot, a finestra chiusa, a tetto raggiunto o con un lavoro più importante in attesa: rc 2, il ripasso riprende da
lì. `--recheck-rc97`: una sola riprova da casa dei 32 `error curl_rc97` del ripasso precedente, fonte
`site_crawl_residential3`, dopo la copia del DB. Esiti e classificazione invariati.
"""
from __future__ import annotations

import argparse
import re
import sqlite3
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from visibilita_pa.core import netguard  # noqa: E402

UA = "Mozilla/5.0 (compatible; visibilita-pa/1.0; +https://github.com/mxmap-it)"
PATTERNS = [
    ("societa_trasparente", re.compile(
        r"societ.{1,3}\s*trasparente|amministrazione\s*trasparente", re.I)),
    ("dlgs33", re.compile(r"d\.?\s*lgs\.?\s*(?:n\.?\s*)?33[/\s]*2013|decreto\s+legislativo\s+33", re.I)),
    ("l190", re.compile(r"l(?:egge)?\.?\s*(?:n\.?\s*)?190[/\s]*2012|anticorruzione", re.I)),
    ("socio_pubblico", re.compile(
        r"socio\s+unico|in\s*house|totale\s+capitale\s+pubblico|controllo\s+pubblico|"
        r"capitale\s+interamente\s+pubblico|societ.{1,3}\s+partecipat", re.I)),
]
CONFIRMING = {"societa_trasparente", "socio_pubblico"}


def fetch(url: str, socks: str = "") -> tuple[str, str]:
    """Plain fetch, or via the residential SOCKS tunnel (socks5h: DNS remoto) with curl."""
    if socks:
        import subprocess
        p = subprocess.run(
            ["curl", *netguard.PROTO_ARGS, "-sL", "-w", "\n%{url_effective}",
             "-m", "25", "--socks5-hostname", socks, "-A", UA, url],
            capture_output=True)
        body, _, final = p.stdout.rpartition(b"\n")
        if netguard.url_interno(final.decode("utf-8", "replace")):
            return "", netguard.NON_PUBLIC
        if p.returncode == 0 and body:
            return body[:400_000].decode("utf-8", "replace"), ""
        return "", f"curl_rc{p.returncode}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            if netguard.url_interno(r.geturl()):
                return "", netguard.NON_PUBLIC
            return r.read(400_000).decode("utf-8", "replace"), ""
    except Exception as e:  # noqa: BLE001 - every failure is a recorded outcome
        return "", f"{type(e).__name__}"[:60]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=100000)
    ap.add_argument("--db", default=str(ROOT / "lavoro" / "indicepa-expand" / "expand.sqlite"))
    ap.add_argument("--retry-errors", action="store_true",
                    help="redo the control_check 'error' cases through the residential "
                         "SOCKS tunnel; residential success + datacenter error -> "
                         "site_access_scope=datacenter_blocked")
    ap.add_argument("--recheck-home-errors", action="store_true",
                    help="redo once the errors of the residential retry, which had no tunnel check: "
                         "the tunnel is verified before each failure is recorded")
    ap.add_argument("--recheck-rc97", action="store_true",
                    help="redo once from home the 'error curl_rc97' rows of the --recheck-home-errors pass: "
                         "same checks, source site_crawl_residential3, DB copied first")
    ap.add_argument("--socks", default="127.0.0.1:1080")
    a = ap.parse_args(argv)
    socks = a.socks if (a.retry_errors or a.recheck_home_errors or a.recheck_rc97) else ""
    verified = a.recheck_home_errors or a.recheck_rc97  # tunnel verified before each failure is recorded
    con = sqlite3.connect(a.db)
    cur = con.cursor()
    if a.retry_errors:
        todo = cur.execute("""
            SELECT c.cf,
                (SELECT value FROM facts WHERE cf=c.cf AND field='website'
                 ORDER BY confidence='confirmed' DESC, confidence='measured' DESC LIMIT 1)
            FROM facts c
            WHERE c.field='control_check' AND c.value LIKE 'error%'
              AND c.source='site_crawl'  -- residential errors are final: retrying them would loop
            ORDER BY c.cf LIMIT ?""", (a.limit,)).fetchall()
    elif a.recheck_home_errors:
        todo = cur.execute("""
            SELECT c.cf, substr(c.value, instr(c.value, ' @') + 2) FROM facts c
            WHERE c.field='control_check' AND c.value LIKE 'error%' AND c.source='site_crawl_residential'
            ORDER BY c.cf LIMIT ?""", (a.limit,)).fetchall()
    elif a.recheck_rc97:
        todo = cur.execute("""
            SELECT c.cf, substr(c.value, instr(c.value, ' @') + 2) FROM facts c
            WHERE c.field='control_check' AND c.value LIKE 'error curl_rc97 %'
              AND c.source='site_crawl_residential2'
            ORDER BY c.cf LIMIT ?""", (a.limit,)).fetchall()
    else:
        todo = cur.execute("""
        SELECT e.cf,
            (SELECT value FROM facts WHERE cf=e.cf AND field='website'
             ORDER BY confidence='confirmed' DESC, confidence='measured' DESC LIMIT 1)
        FROM entities e
        JOIN facts o ON o.cf=e.cf AND o.field='obligation_class' AND o.value='controllo_pubblico'
        WHERE NOT EXISTS (SELECT 1 FROM facts c WHERE c.cf=e.cf AND c.field='control_check')
        ORDER BY e.cf LIMIT ?""", (a.limit,)).fetchall()
    slot = None
    if todo and socks:
        from confirm_sites import backup_once, take_slot, tunnel_ok
        slot = take_slot()
        if slot is None:
            return 2
        if verified and not tunnel_ok(socks):
            slot.release()
            print("tunnel non raggiunge internet: nulla da fare")
            return 2
        if a.recheck_rc97:
            print(f"copia del DB: {backup_once(a.db)}")
    try:
        return _run(a, con, cur, todo, socks, verified, slot)
    finally:
        if slot is not None:
            slot.release()


def _run(a, con, cur, todo, socks, verified, slot):
    if verified:
        from confirm_sites import tunnel_ok
    n_conf = n_sig = n_none = n_err = 0
    for n, (cf, site) in enumerate(todo):
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        src = ("site_crawl_residential3" if a.recheck_rc97
               else "site_crawl_residential2" if a.recheck_home_errors
               else "site_crawl_residential" if socks else "site_crawl")
        if not site:
            verdict = "no_website"
        else:
            reason = slot.admit_url() if slot is not None else ""
            if reason:
                print(f"{ts} slot del tunnel lasciato ({reason}) a {n}/{len(todo)}: stop")
                con.commit()
                return 2
            html, err = fetch(site, socks)
            if err and verified and not tunnel_ok(socks):
                print(f"{ts} tunnel perso durante {site}: stop, nulla registrato")
                con.commit()
                return 2
            if err:
                verdict, n_err = f"error {err}", n_err + 1
            else:
                if socks:
                    # reachable from home, error from the datacenter: scope evidence
                    cur.execute("INSERT OR REPLACE INTO facts VALUES (?,?,?,?,?,?,?)",
                                (cf, "site_access_scope", "datacenter_blocked",
                                 src, "measured", ts, ts))
                    cur.execute("INSERT INTO log VALUES (?,?,?,?,?,?)",
                                (ts, cf, "site_access_scope", "datacenter_blocked",
                                 src, "added"))
                found = [name for name, rx in PATTERNS if rx.search(html)]
                for name in found:
                    cur.execute("INSERT OR REPLACE INTO facts VALUES (?,?,?,?,?,?,?)",
                                (cf, "control_evidence", name, src, "measured", ts, ts))
                if CONFIRMING & set(found):
                    verdict = "confirmed " + "+".join(found)
                    n_conf += 1
                    cur.execute("UPDATE facts SET confidence='confirmed', last_seen=? "
                                "WHERE cf=? AND field='obligation_class'", (ts, cf))
                    cur.execute("INSERT INTO log VALUES (?,?,?,?,?,?)",
                                (ts, cf, "obligation_class", "controllo_pubblico",
                                 "mef+" + src, "upgraded_confirmed"))
                elif found:
                    verdict, n_sig = "signals " + "+".join(found), n_sig + 1
                else:
                    verdict, n_none = "no_signals", n_none + 1
        if socks:  # the retry supersedes the datacenter error row (keeps resumability)
            cur.execute("DELETE FROM facts WHERE cf=? AND field='control_check'", (cf,))
        cur.execute("INSERT OR REPLACE INTO facts VALUES (?,?,?,?,?,?,?)",
                    (cf, "control_check", f"{verdict} @{site or '-'}",
                     src, "measured", ts, ts))
        con.commit()
        time.sleep(5)
    print(f"checked {len(todo)}: confirmed {n_conf}, signals {n_sig}, "
          f"no_signals {n_none}, error {n_err}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
