"""PVL level 3 — indexability of the documenti_di_gara_link: C8 as an INDICATOR, never a violation (METODO «PVL
livello 3», method pvl-L3-0.1; SPECIFICA §3.1; normativa/PVL.md §3: art. 9 d.lgs. 33/2013 binds the AT sections, for
the PVL link C8 is [I] and an indicator until the qualification is verified).

Same URLs as a level-2 run. The meta robots and the X-Robots-Tag come from the SAME body read at level 2 (no second
request to the page). New requests: one robots.txt per origin (scheme and host of the link and, after redirects, of the
final page), with checks.curl (trace archived) and the project's declared bot User-Agent, as the AT map does; the
shared Pacer and the busy IPs of the level-2 run apply.

    python -m visibilita_pa.products.pvl.level3 measure --run R [--parallel 16]   # robots.txt per origin
    python -m visibilita_pa.products.pvl.level3 export  --run R                   # C8 indicator per URL and per host
    python -m visibilita_pa.products.pvl.level3 status  --run R

Indicator per URL (`c8`), worst link of the chain wins (link host, then final host, then the page):
  not_decidable       the level-2 page is not readable now (or the robots.txt was not read: busy IP)
  blocked_robots      robots.txt denies the path to Googlebot or Bingbot (their own group, or «*» when they have none)
  blocked_robots_generic  only the «*» group denies it, while Googlebot and Bingbot have their own group that allows
                      it (Maggioli PortaleAppalti: «Disallow: /» for *, «Allow: /PortaleAppalti/it/procedure/codice/*»
                      for googlebot and bingbot): other engines and crawlers are out, the two main engines are not.
                      The AT map counts «*» as an engine (MOTORI): here it is a value of its own (W1-6, 2/12)
  robots_unreachable  a robots.txt answered 5xx/429 or did not answer: RFC 9309 says «assume complete disallow»;
                      the AT map reads it as «nothing denied» (at-map-0.4): here it is a value of its own
  blocked_noindex     meta robots / X-Robots-Tag noindex on the page
  indexable           none of the above
`ai_blocked`: AI crawler identities denied by robots.txt (GPTBot, ClaudeBot, CCBot, Google-Extended, PerplexityBot),
a separate indicator. Actual indexing (site: queries) is not measured here (W1-7, Chrome).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sqlite3
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from visibilita_pa.core.common import ROOT, UA_BOT, now_utc, store_blob  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.core.probes import checks  # noqa: E402
from visibilita_pa.core.taxonomy import MOTORI, ROBOTS_IDENTITA  # noqa: E402
from visibilita_pa.products.at.indexability import robots_denies  # noqa: E402
from visibilita_pa.products.pvl import level2  # noqa: E402

METHOD = "pvl-L3-0.1"
SCHEMA = "visibilita-pa.pvl.level3/0.1"
WORK = Path(os.environ.get("PVL_L3_WORK", ROOT / "lavoro" / "pvl-level3"))
AI_IDENTITIES = ("GPTBot", "ClaudeBot", "CCBot", "Google-Extended", "PerplexityBot")
C8_VALUES = {
    "indexable": "indicizzabile (robots.txt, meta robots e X-Robots-Tag non lo escludono)",
    "blocked_robots": "esclusa dal robots.txt per Googlebot o Bingbot",
    "blocked_robots_generic": "esclusa dal robots.txt solo per il gruppo «*» (Googlebot e Bingbot ammessi)",
    "robots_unreachable": "robots.txt irraggiungibile (5xx, 429 o nessuna risposta)",
    "blocked_noindex": "esclusa con noindex (meta robots o X-Robots-Tag)",
    "not_decidable": "non decidibile (pagina non letta ora, o robots.txt non letto)",
}
ROBOTS_OK, ROBOTS_ABSENT, ROBOTS_UNREACHABLE, ROBOTS_SKIPPED = ("robots_ok", "robots_absent", "robots_unreachable",
                                                                "robots_skipped_busy_ip")


def origin_of(url: str) -> str:
    p = urlsplit(url or "")
    return f"{p.scheme.lower()}://{p.netloc.lower()}" if p.scheme and p.netloc else ""


def path_of(url: str) -> str:
    p = urlsplit(url or "")
    return (p.path or "/") + (f"?{p.query}" if p.query else "")


def robots_state(status, text: str | None) -> str:
    """Same reading as the AT map (at-map-0.4): text only from a 2xx textual answer; 4xx = absent (nothing denied);
    5xx, 429 or no answer = unreachable."""
    if text is not None:
        return ROBOTS_OK
    if not status or status >= 500 or status == 429:
        return ROBOTS_UNREACHABLE
    return ROBOTS_ABSENT


def fetch_robots(origin: str, pacer: Pacer, busy: level2.Busy) -> dict:
    host = urlsplit(origin).hostname or ""
    if busy.hit(pacer, host):
        return {"origin": origin, "state": ROBOTS_SKIPPED, "ts": now_utc()}
    with pacer(host):
        r = checks.curl(f"{origin}/robots.txt", UA_BOT, extra_args=level2.pinned(pacer, origin))
    intest = r.get("intest") or {}
    ct = level2.header(intest, "content-type")
    text = r.get("_html") if (r.get("status") and 200 <= r["status"] < 300 and "text" in (ct or "text")) else None
    return {"origin": origin, "status": r.get("status"), "content_type": ct, "final_url": r.get("finale") or "",
            "error": (r.get("errore") or "")[:300], "state": robots_state(r.get("status"), text),
            "text_sha256": store_blob(text.encode("utf-8")) if text else "", "trace_sha256": r.get("traccia_sha256", ""),
            "ts": now_utc(), "method_version": METHOD}


def robots_text(rec: dict | None) -> str | None:
    if not rec or rec.get("state") != ROBOTS_OK or not rec.get("text_sha256"):
        return None
    sha = rec["text_sha256"]
    p = level2.ARCHIVE_DIR / "blobs" / "sha256" / sha[:2] / sha[2:4] / sha
    try:
        return p.read_bytes().decode("utf-8", "replace")
    except OSError:
        return None


def indicator(page_outcome: str, chain: list[tuple[dict | None, str]], noindex: list[str]) -> dict:
    """C8 for one URL (pure). chain: [(robots record, path)] for the link origin and the final origin."""
    denied_engines, denied_ai, states = set(), set(), []
    for rec, path in chain:
        st = (rec or {}).get("state") or "missing"
        states.append(st)
        text = robots_text(rec) if rec and "text" not in rec else (rec or {}).get("text")
        for ident in ROBOTS_IDENTITA:
            if robots_denies(text, path, ident):
                (denied_engines if ident in MOTORI else denied_ai if ident in AI_IDENTITIES else set()).add(ident)
    out = {"robots_states": states, "engines_denied": sorted(denied_engines), "ai_blocked": sorted(denied_ai),
           "noindex": noindex[:3]}
    if page_outcome != "page_ok":
        return out | {"c8": "not_decidable", "reason": f"page_{page_outcome or 'missing'}"}
    if denied_engines - {"tutti (*)"}:
        return out | {"c8": "blocked_robots", "reason": "robots_denies:" + ",".join(sorted(denied_engines))}
    if ROBOTS_UNREACHABLE in states:
        return out | {"c8": "robots_unreachable", "reason": "robots_unreachable"}
    if any(s in (ROBOTS_SKIPPED, "missing") for s in states):
        return out | {"c8": "not_decidable", "reason": "robots_not_read"}
    if noindex:
        return out | {"c8": "blocked_noindex", "reason": "noindex"}
    if denied_engines:
        return out | {"c8": "blocked_robots_generic", "reason": "robots_denies_generic_only"}
    return out | {"c8": "indexable", "reason": ""}


def db(run: str) -> sqlite3.Connection:
    WORK.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(WORK / f"{run}.sqlite", timeout=60, check_same_thread=False)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("CREATE TABLE IF NOT EXISTS robots(origin TEXT PRIMARY KEY, state TEXT, data TEXT)")
    return c


def _level2_pages(run: str) -> dict[str, dict]:
    """url_id -> {url, page measure} from the level-2 run (read only), URLs taken out of the sample left out."""
    c2 = sqlite3.connect(f"file:{level2.WORK / (run + '.sqlite')}?mode=ro", uri=True, timeout=60)
    urls = dict(c2.execute("SELECT url_id, url FROM urls"))
    try:
        excluded = {u for (u,) in c2.execute("SELECT url_id FROM sample_changes WHERE change='excluded_busy'")}
    except sqlite3.OperationalError:
        excluded = set()
    out = {}
    for uid, data in c2.execute("SELECT url_id, data FROM measures WHERE origin='server' AND attempt=1"):
        if uid in excluded:
            continue
        m = json.loads(data)
        out[uid] = {"url": urls.get(uid, ""), "outcome": m.get("outcome", ""), "page": m.get("page") or {}}
    c2.close()
    return out


def cmd_measure(a):
    pages = _level2_pages(a.run)
    manifest = json.loads((level2.WORK / f"{a.run}.manifest.json").read_text(encoding="utf-8"))
    busy = level2.busy_targets(manifest["inputs"].get("busy_entities") or "",
                               level2.WORK / f"{a.run}.busy-keys.json")
    want = set()
    for p in pages.values():
        for u in (p["url"], p["page"].get("final_url") or ""):
            o = origin_of(u)
            if o:
                want.add(o)
    c = db(a.run)
    done = {o for (o,) in c.execute("SELECT origin FROM robots WHERE state <> ?", (ROBOTS_SKIPPED,))}
    todo = sorted(want - done)
    print(f"{now_utc()} level3 {a.run}: origins {len(want)}, to read {len(todo)}", flush=True)
    pacer = Pacer()
    groups: dict[str, list] = defaultdict(list)
    with ThreadPoolExecutor(32) as ex:
        for o, k in zip(todo, ex.map(lambda o: pacer.key_for(urlsplit(o).hostname or ""), todo)):
            groups[k].append(o)

    def work(group):
        for o in group:
            try:
                r = fetch_robots(o, pacer, busy)
            except Exception as e:  # noqa: BLE001
                r = {"origin": o, "state": ROBOTS_UNREACHABLE, "error": f"tool: {type(e).__name__}: {e}"[:300],
                     "tool_error": True, "ts": now_utc()}
            with lock:
                c.execute("INSERT OR REPLACE INTO robots VALUES(?,?,?)", (o, r["state"], json.dumps(r)))
                c.commit()

    import threading
    lock = threading.Lock()
    with ThreadPoolExecutor(a.parallel) as ex:
        list(ex.map(work, sorted(groups.values(), key=len, reverse=True)))
    print(json.dumps(dict(c.execute("SELECT state, count(*) FROM robots GROUP BY 1").fetchall())))


EXPORT_FIELDS = ["url_id", "url", "final_url", "page_outcome", "c8", "reason", "engines_denied", "ai_blocked",
                 "robots_link_state", "robots_final_state", "noindex", "robots_link_trace_sha256",
                 "robots_final_trace_sha256", "page_trace_sha256", "method_version"]


def cmd_export(a):
    pages = _level2_pages(a.run)
    c = db(a.run)
    robots = {o: json.loads(d) for o, d in c.execute("SELECT origin, data FROM robots")}
    for rec in robots.values():
        rec["text"] = robots_text(rec)
    rows, hosts = [], defaultdict(Counter)
    for uid, p in sorted(pages.items()):
        page = p["page"]
        final = page.get("final_url") or p["url"]
        chain = [(robots.get(origin_of(p["url"])), path_of(p["url"]))]
        if origin_of(final) != origin_of(p["url"]):
            chain.append((robots.get(origin_of(final)), path_of(final)))
        noindex = list(page.get("noindex") or [])
        r = indicator(p["outcome"], chain, noindex)
        rows.append({"url_id": uid, "url": p["url"], "final_url": final, "page_outcome": p["outcome"], "c8": r["c8"],
                     "reason": r["reason"], "engines_denied": ";".join(r["engines_denied"]),
                     "ai_blocked": ";".join(r["ai_blocked"]), "robots_link_state": r["robots_states"][0],
                     "robots_final_state": r["robots_states"][-1], "noindex": " | ".join(r["noindex"])[:300],
                     "robots_link_trace_sha256": (chain[0][0] or {}).get("trace_sha256", ""),
                     "robots_final_trace_sha256": (chain[-1][0] or {}).get("trace_sha256", ""),
                     "page_trace_sha256": page.get("trace_sha256", ""), "method_version": METHOD})
        hosts[urlsplit(p["url"]).hostname or ""][r["c8"]] += 1
    dest = WORK / a.run
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "level3.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=EXPORT_FIELDS)
        w.writeheader()
        w.writerows(rows)
    with (dest / "hosts.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["host", "robots_state", "urls", *C8_VALUES])
        for h in sorted(hosts):
            st = (robots.get(f"https://{h}") or robots.get(f"http://{h}") or {}).get("state", "")
            w.writerow([h, st, sum(hosts[h].values()), *(hosts[h].get(k, 0) for k in C8_VALUES)])
    with_indicator = sum(1 for h in hosts if any(v for k, v in hosts[h].items() if k != "not_decidable"))
    summary = {"schema": SCHEMA, "run": a.run, "method_version": METHOD, "generated": now_utc(), "urls": len(rows),
               "c8": dict(Counter(r["c8"] for r in rows)), "reason": dict(Counter(r["reason"].split(":")[0]
                                                                                for r in rows).most_common()),
               "ai_blocked_urls": sum(1 for r in rows if r["ai_blocked"]),
               "ai_blocked_by_identity": dict(Counter(x for r in rows for x in r["ai_blocked"].split(";") if x)),
               "robots_origins": dict(Counter(r["state"] for r in robots.values())),
               "hosts": len(hosts), "hosts_with_indicator": with_indicator,
               "hosts_only_not_decidable": len(hosts) - with_indicator}
    (dest / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=1, ensure_ascii=False))


def cmd_status(a):
    c = db(a.run)
    print(json.dumps(dict(c.execute("SELECT state, count(*) FROM robots GROUP BY 1").fetchall())))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["measure", "export", "status"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--parallel", type=int, default=16)
    a = ap.parse_args(argv)
    return {"measure": cmd_measure, "export": cmd_export, "status": cmd_status}[a.command](a) or 0


if __name__ == "__main__":
    sys.exit(main())
