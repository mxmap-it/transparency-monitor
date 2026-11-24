"""indicepa-expand: quick confirmation crawl of candidate websites (decision
perimetro-2026-11-11 p.5). For each entity whose `website` fact is still `candidate`
and has no `site_check` yet, fetch the homepage and look for the fiscal code or the
name's distinctive tokens. A match upgrades the website fact to `measured`
(source confirm_crawl); every check is recorded as a `site_check` fact + log row.

Resumable; >=5 s between requests (same-host rule covers all hosts here).
Usage: python tools/indicepa_expand/confirm_sites.py [--limit N] [--db PATH]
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
UA = "Mozilla/5.0 (compatible; visibilita-pa/1.0; +https://github.com/mxmap-it)"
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
    for i, target in enumerate(("https://www.google.com/", "https://www.wikipedia.org/", "https://www.google.com/")):
        if i:
            time.sleep(5)
        if subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "25", "--socks5-hostname", socks, target],
                          capture_output=True).returncode == 0:
            return True
    return False


def fetch(url: str, socks: str = "", insecure: bool = False) -> tuple[str, str]:
    """Plain fetch, or via the residential SOCKS tunnel (socks5h) with curl (`insecure`: TLS not verified)."""
    if socks:
        import subprocess
        p = subprocess.run(
            ["curl", "-sL", *(["-k"] if insecure else []), "-m", "25", "--socks5-hostname", socks, "-A", UA, url],
            capture_output=True)
        if p.returncode == 0 and p.stdout:
            return p.stdout[:300_000].decode("utf-8", "replace").lower(), ""
        return "", f"curl_rc{p.returncode}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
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
    ap.add_argument("--socks", default="127.0.0.1:1080")
    a = ap.parse_args(argv)
    socks = a.socks if (a.retry_errors or a.recheck_home_errors) else ""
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
        if todo and not tunnel_ok(socks):
            print("tunnel non raggiunge internet: nulla da fare")
            return 2
    else:
        todo = cur.execute(
            "SELECT f.cf, f.value, e.name FROM facts f JOIN entities e ON e.cf=f.cf "
            "WHERE f.field='website' AND f.confidence='candidate' "
            "AND NOT EXISTS (SELECT 1 FROM facts c WHERE c.cf=f.cf AND c.field='site_check') "
            "ORDER BY f.cf LIMIT ?", (a.limit,)).fetchall()
    n_ok = n_no = n_err = 0
    src = ("confirm_crawl_residential2" if a.recheck_home_errors
           else "confirm_crawl_residential" if socks else "confirm_crawl")
    for cf, site, name, *prev in todo:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        insecure = bool(prev) and prev[0].startswith("error curl_rc60")
        html, err = fetch(site, socks, insecure)
        if err and a.recheck_home_errors and not tunnel_ok(socks):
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
