"""indicepa-expand: quick confirmation crawl of candidate websites (decision
perimetro-2026-11-11 p.5). For each entity whose `website` fact is still `candidate`
and has no `site_check` yet, fetch the homepage and look for the fiscal code or the
name's distinctive tokens. A match upgrades the website fact to `measured`
(source confirm_crawl); every check is recorded as a `site_check` fact + log row.

Resumable; >=5 s between requests (same-host rule covers all hosts here).
Usage: python tools/indicepa_expand/confirm_sites.py [--limit N] [--db PATH]

Via casa (`--retry-errors`, `--recheck-home-errors`, `--recheck-rc97`; ops-pace-0.4, regola g1 di D8): uno slot di
core/tunnel.py (lavoro `indicepa-recheck`, subito dopo controprova e cross-pvl-residential) per tutto il ripasso, e
prima di ogni sito `Slot.admit_url()` (un URL del tetto comune della notte). Senza slot, a finestra chiusa, a tetto
raggiunto o con un lavoro più importante in attesa: rc 2, nulla registrato per il sito non mandato, il ripasso
riprende da lì. Esiti e classificazione invariati.
`--recheck-rc97`: una sola riprova da casa dei 1.061 `error curl_rc97` del ripasso del 26/11 (tunnel conteso, OPS-14),
fonte `confirm_crawl_residential3`; prima di scrivere copia il DB in `expand.before-recheck-rc97.sqlite`.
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
TUNNEL_JOB = "indicepa-recheck"  # nome in visibilita_pa/core/tunnel.PRIORITY (rc97 e ripassi indicepa)
RC97_BACKUP = "expand.before-recheck-rc97.sqlite"
STOP = {"di", "del", "della", "delle", "dei", "degli", "e", "per", "la", "il", "lo",
        "srl", "spa", "s.r.l.", "s.p.a.", "societa", "azienda", "ente", "comune",
        "provincia", "regione", "istituto", "consorzio"}


def tokens(name: str) -> list[str]:
    ws = re.findall(r"[a-zà-ú]{4,}", name.lower())
    return [w for w in ws if w not in STOP][:4]


def tunnel_ok(socks: str) -> bool:
    """The tunnel really reaches the internet (an open port is not enough: a stale session keeps it open
    while every request fails, which made the 18/11 retry record false 'error from home' rows)."""
    import subprocess
    # 4/12: dal vecchio tunnel mxmap.it Google cade sempre in TLS; con un solo sito di riserva un suo errore fermava
    # il ripasso («tunnel perso» 7 volte il 4/12). Basta che uno risponda.
    for i, target in enumerate(("https://www.google.com/", "https://www.wikipedia.org/", "https://example.com/",
                                "https://api.ipify.org/", "https://www.wikipedia.org/")):
        if i:
            time.sleep(5)
        if subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "25", "--socks5-hostname", socks, target],
                          capture_output=True).returncode == 0:
            return True
    return False


def take_slot(job: str = TUNNEL_JOB):
    """Uno slot del tunnel per il ripasso (regola g1), o None dopo aver stampato perché."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from visibilita_pa.core import tunnel
    slot = tunnel.acquire_slot(job)
    if slot is None:
        reason = "outside_window" if not tunnel.in_night_window() else tunnel.gate_reason(job) or "no_slot"
        print(f"nessuno slot del tunnel ({reason}): nulla da fare")
    return slot


def backup_once(db: str, name: str = RC97_BACKUP) -> Path:
    """Copia del DB prima del primo ripasso che lo scrive (API di backup di sqlite); non sovrascrive una copia esistente."""
    dst = Path(db).with_name(name)
    if not dst.exists():
        part = dst.with_name(dst.name + ".part")
        src, out = sqlite3.connect(db), sqlite3.connect(part)
        try:
            src.backup(out)
        finally:
            out.close()
            src.close()
        part.replace(dst)
    return dst


def fetch(url: str, socks: str = "", insecure: bool = False) -> tuple[str, str]:
    """Plain fetch, or via the residential SOCKS tunnel (socks5h) with curl (`insecure`: TLS not verified)."""
    if socks:
        import subprocess
        p = subprocess.run(
            ["curl", *netguard.PROTO_ARGS, "-sL", "-w", "\n%{url_effective}", *(["-k"] if insecure else []),
             "-m", "25", "--socks5-hostname", socks, "-A", UA, url],
            capture_output=True)
        body, _, final = p.stdout.rpartition(b"\n")
        if netguard.url_interno(final.decode("utf-8", "replace")):
            return "", netguard.NON_PUBLIC
        if p.returncode == 0 and body:
            return body[:300_000].decode("utf-8", "replace").lower(), ""
        return "", f"curl_rc{p.returncode}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            if netguard.url_interno(r.geturl()):
                return "", netguard.NON_PUBLIC
            return r.read(300_000).decode("utf-8", "replace").lower(), ""
    except Exception as e:  # noqa: BLE001 - every failure is a recorded outcome
        return "", f"{type(e).__name__}: {e}"[:160]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=50)
    ap.add_argument("--db", default=str(ROOT / "lavoro" / "indicepa-expand" / "expand.sqlite"))
    ap.add_argument("--retry-errors", action="store_true",
                    help="redo the site_check 'error' cases through the residential tunnel; "
                         "success from home + datacenter error -> site_access_scope")
    ap.add_argument("--recheck-home-errors", action="store_true",
                    help="redo once the errors of the 18/11 residential retry, which had no tunnel check: "
                         "the tunnel is verified before each failure is recorded; certificate errors "
                         "(curl rc 60) are refetched without verification and recorded as site_tls=invalid")
    ap.add_argument("--recheck-rc97", action="store_true",
                    help="redo once from home the 'error curl_rc97' rows of the --recheck-home-errors pass "
                         "(26/11, tunnel contended): same checks, source confirm_crawl_residential3, DB copied first")
    ap.add_argument("--socks", default="127.0.0.1:1080")
    a = ap.parse_args(argv)
    socks = a.socks if (a.retry_errors or a.recheck_home_errors or a.recheck_rc97) else ""
    verified = a.recheck_home_errors or a.recheck_rc97  # tunnel verified before each failure is recorded
    con = sqlite3.connect(a.db)
    cur = con.cursor()
    if a.retry_errors:
        todo = cur.execute(
            "SELECT c.cf, (SELECT value FROM facts w WHERE w.cf=c.cf AND w.field='website' "
            " ORDER BY w.confidence='confirmed' DESC, w.confidence='measured' DESC LIMIT 1), "
            " e.name FROM facts c JOIN entities e ON e.cf=c.cf "
            "WHERE c.field='site_check' AND c.value LIKE 'error%' "
            # only datacenter errors: a residential error is final, retrying it would loop on the same rows
            "AND c.source='confirm_crawl' "
            "ORDER BY c.cf LIMIT ?", (a.limit,)).fetchall()
    elif a.recheck_home_errors:
        todo = cur.execute(
            "SELECT c.cf, substr(c.value, instr(c.value, ' @') + 2), e.name, c.value FROM facts c "
            "JOIN entities e ON e.cf=c.cf WHERE c.field='site_check' AND c.value LIKE 'error%' "
            "AND c.source='confirm_crawl_residential' ORDER BY c.cf LIMIT ?", (a.limit,)).fetchall()
    elif a.recheck_rc97:
        todo = cur.execute(
            "SELECT c.cf, substr(c.value, instr(c.value, ' @') + 2), e.name, c.value FROM facts c "
            "JOIN entities e ON e.cf=c.cf WHERE c.field='site_check' AND c.value LIKE 'error curl_rc97 %' "
            "AND c.source='confirm_crawl_residential2' ORDER BY c.cf LIMIT ?", (a.limit,)).fetchall()
    else:
        todo = cur.execute(
            "SELECT f.cf, f.value, e.name FROM facts f JOIN entities e ON e.cf=f.cf "
            "WHERE f.field='website' AND f.confidence='candidate' "
            "AND NOT EXISTS (SELECT 1 FROM facts c WHERE c.cf=f.cf AND c.field='site_check') "
            "ORDER BY f.cf LIMIT ?", (a.limit,)).fetchall()
    slot = None
    if todo and socks:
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
    n_ok = n_no = n_err = 0
    src = ("confirm_crawl_residential3" if a.recheck_rc97
           else "confirm_crawl_residential2" if a.recheck_home_errors
           else "confirm_crawl_residential" if socks else "confirm_crawl")
    for n, (cf, site, name, *prev) in enumerate(todo):
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        insecure = bool(prev) and prev[0].startswith("error curl_rc60")
        if slot is not None:
            reason = slot.admit_url()
            if reason:
                print(f"{ts} slot del tunnel lasciato ({reason}) a {n}/{len(todo)}: stop")
                con.commit()
                return 2
        html, err = fetch(site, socks, insecure)
        if err and verified and not tunnel_ok(socks):
            print(f"{ts} tunnel perso durante {site}: stop, nulla registrato")
            con.commit()
            return 2
        if insecure and not err:
            cur.execute("INSERT OR REPLACE INTO facts VALUES (?,?,?,?,?,?,?)",
                        (cf, "site_tls", "invalid", src, "measured", ts, ts))
        if not err and socks and not insecure:  # a certificate error is not an origin block
            cur.execute("INSERT OR REPLACE INTO facts VALUES (?,?,?,?,?,?,?)",
                        (cf, "site_access_scope", "datacenter_blocked", src, "measured", ts, ts))
            cur.execute("INSERT INTO log VALUES (?,?,?,?,?,?)",
                        (ts, cf, "site_access_scope", "datacenter_blocked", src, "added"))
        if err:
            verdict, n_err = f"error {err}", n_err + 1
        else:
            hit_cf = cf in html and cf != "00000000000"
            toks = tokens(name)
            hit_name = toks and all(t in html for t in toks[:2])
            if hit_cf or hit_name:
                verdict = "match_cf" if hit_cf else "match_name"
                n_ok += 1
                cur.execute("UPDATE facts SET confidence='measured', last_seen=? "
                            "WHERE cf=? AND field='website' AND value=?", (ts, cf, site))
                cur.execute("INSERT INTO log VALUES (?,?,?,?,?,?)",
                            (ts, cf, "website", site, src, "upgraded_measured"))
            else:
                verdict, n_no = "no_match", n_no + 1
        if socks:  # the retry supersedes the datacenter error row (keeps resumability)
            cur.execute("DELETE FROM facts WHERE cf=? AND field='site_check'", (cf,))
        cur.execute("INSERT OR REPLACE INTO facts VALUES (?,?,?,?,?,?,?)",
                    (cf, "site_check", f"{verdict} @{site}", src, "measured", ts, ts))
        cur.execute("INSERT INTO log VALUES (?,?,?,?,?,?)",
                    (ts, cf, "site_check", verdict, src, "added"))
        con.commit()
        time.sleep(5)
    print(f"checked {len(todo)}: match {n_ok}, no_match {n_no}, error {n_err}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
