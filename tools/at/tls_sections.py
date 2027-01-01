"""Sezioni AT dietro un certificato TLS non valido: si segnala il certificato e si guarda comunque la sezione
(decisione di Fabio, 7/12/2026: «se tls non va dobbiamo segnarlo ma dobbiamo comunque vedere se la sezione AT ci sia»).
METODO at-tls-0.1.

Per ogni ente ancora «non misurato» del Monitor la cui sezione trovata dall'imbuto ha esito `tls_invalid` nelle mappe
di dicembre:
- si legge la sezione oltre il certificato (curl -k, come fa il browser dopo l'avviso) e la si valida con la stessa
  `validate_landing` dell'imbuto, prova del titolare compresa;
- si leggono, sempre oltre il certificato, i robots.txt della home e dell'host della sezione e i marcatori noindex,
  e si calcola l'indicizzabilità come nella mappa (`indexability.indexability`, accesso `ok_reachable`);
- il difetto si segnala solo se Chrome vero rifiuta la pagina (errore di certificato o TLS): un URL per host nel
  Chrome condiviso (`chrome_check`); curl può rifiutare ciò che il browser accetta (handshake DHE corti);
- il sottotipo del difetto viene dalla diagnosi per host (`tools/tls_recheck.py`): scaduto, nome non corrispondente,
  catena non verificabile, autofirmato, handshake fallito, catena incompleta (avviso tecnico, decisione 1/12), ok.

Uscita: una riga JSON per ente in `--out`. Ritmo: Pacer, ≥5 s per host.

    .venv/bin/python tools/at/tls_sections.py --diagnosis lavoro/tls-diagnosis-at-2026-12-07.csv \
        --out lavoro/at-map/tls-sections-2026-12.jsonl
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.products.at import discovery as D  # noqa: E402
from visibilita_pa.products.at import indexability as ix  # noqa: E402
from visibilita_pa.products.at import map as M  # noqa: E402

METHOD = "at-tls-0.1.1"  # 0.1.1 (28/12): Chrome anche sull'host del link di partenza
L = ROOT / "lavoro"
# robots.txt letti oltre il certificato e anche con handshake deboli
ROBOTS_ARGS = ("-k", "--ciphers", "DEFAULT@SECLEVEL=0")
MAPS = ("at-home-2026-12", "at-alt-2026-12", "at-expand-2026-12")


def now() -> str:
    return M.now_utc()


def targets(run_json: Path, maps=MAPS) -> list[dict]:
    """Enti `at_not_measured` con almeno una sezione `tls_invalid` nelle mappe; una sezione per ente (la prima)."""
    run = json.load(open(run_json, encoding="utf-8"))
    nm = {e["entity_id"]: e for e in run["entities"] if (e.get("at") or {}).get("status") == "at_not_measured"}
    out: dict[str, dict] = {}
    for m in maps:
        db = L / "at-map" / f"{m}.sqlite"
        if not db.exists():
            continue
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        for eid, data in con.execute("SELECT entity_id, data FROM maps"):
            if eid not in nm or eid in out:
                continue
            d = json.loads(data)
            home = next((r for r in d.get("resources", []) if r.get("kind") == "institutional_site"), {})
            sec = next((r for r in d.get("resources", []) if r.get("kind") == "at_section"
                        and r.get("accessibility") == "tls_invalid"), None)
            if sec:
                out[eid] = {"entity_id": eid, "name": nm[eid].get("name", ""), "map": m, "url": sec["url"],
                            "home_url": home.get("url", ""), "discovered_via": sec.get("discovered_via", "")}
        con.close()
    return sorted(out.values(), key=lambda x: x["entity_id"])


def subtypes(path: Path) -> dict[str, str]:
    if not path or not path.exists():
        return {}
    return {r["host"]: r["subtype"] for r in csv.DictReader(open(path, encoding="utf-8"))}


def measure(t: dict, pacer: Pacer, sub: dict[str, str], robots_cache: dict) -> dict:
    host = M._host(t["url"])
    rec = {**t, "tls_subtype": sub.get(host, ""), "ts": now(), "method_version": METHOD}
    r = D._curl(t["url"], pacer, verify=False)
    if D._static_access(r) == "tls_invalid":
        # handshake rifiutato anche senza verifica (es. «dh key too small»): il server usa parametri deboli che
        # Chrome non accetta più; si legge abbassando il livello di sicurezza di OpenSSL e lo si registra
        rec["weak_handshake"] = (r.get("errore") or "")[:160]
        from visibilita_pa.core.probes import checks
        with pacer(host):
            r = checks.curl(t["url"], M.UA_BOT, verifica=False, extra_args=("--ciphers", "DEFAULT@SECLEVEL=0"))
    rec.update(status=r.get("status"), final_url=r.get("finale") or t["url"], page_sha256=r.get("sha256_corpo") or "",
               access_insecure=D._static_access(r))
    if not D._static_ok(r):
        return rec | {"outcome": "unreadable"}
    final = r.get("finale") or t["url"]
    v = D.validate_landing(r.get("_html") or "", final, t["home_url"], {"entity_id": t["entity_id"],
                                                                         "name": t["name"]})
    rec["valid"] = bool(v.get("valid"))
    rec["reasons"] = v.get("reasons", [])[:5]
    if not v.get("valid"):
        return rec | {"outcome": "not_a_section"}
    home_host = M._host(t["home_url"]) if t["home_url"] else M._host(final)
    sec_host = M._host(final)
    rb_home = M.fetch_robots_full(pacer, home_host, robots_cache, ROBOTS_ARGS)
    rb_sec = rb_home if sec_host == home_host else M.fetch_robots_full(pacer, sec_host, robots_cache, ROBOTS_ARGS)
    verdicts = ix.indexability(robots_home=rb_home["text"], home_link_path="/", robots_section=rb_sec["text"],
                               section_path=urlsplit(final).path or "/", noindex_markers=r.get("noindex") or [],
                               active_block=M.active_block(r), accessibility="ok_reachable",
                               same_host=sec_host == home_host)
    return rec | {"outcome": "section_present", "indexability": verdicts,
                  "engines_blocked": ix.engines_blocked(verdicts),
                  "robots": {"home": M.robots_evidence(rb_home), "section": M.robots_evidence(rb_sec)}}


# difetti che sono solo un avviso tecnico: catena incompleta (browser e motori la completano via AIA, decisione 1/12)
# e certificato tornato valido alla diagnosi
NOTICE_ONLY = ("tls_incomplete_chain", "tls_ok")
LABEL = "at-tls-2026-12"
CAUSE = "sezione letta oltre il certificato TLS non valido (at-tls-0.1, decisione di Fabio 7/12/2026)"


CERT_ERRORS = ("net::ERR_CERT", "net::ERR_SSL", "net::ERR_BAD_SSL")


def chrome_entry(rec: dict, chrome: dict[str, dict] | None) -> dict:
    """Prova di Chrome per la sezione: prima l'host di partenza, poi quello d'arrivo; vince quella con un errore di
    certificato, se c'è."""
    found = [c for h in dict.fromkeys((M._host(rec["url"]), M._host(rec.get("final_url") or rec["url"])))
             if (c := (chrome or {}).get(h))]
    return next((c for c in found if c.get("error", "").startswith(CERT_ERRORS)), found[0] if found else {})


def tls_defect(rec: dict, chrome: dict[str, dict] | None = None) -> str:
    """Difetto TLS che il Monitor segnala per la sezione; '' se è solo un avviso tecnico.

    Decide Chrome vero (`chrome_check`): il difetto si segnala solo se il browser rifiuta la pagina con un errore
    di certificato o di connessione TLS, cioè se chi visita vede l'avviso. Verifica del 7/12: Gazzetta Amministrativa
    offre solo DHE con chiave corta e curl/OpenSSL rifiutano, ma Chrome apre la pagina (200): non è un difetto per
    l'utente. Senza la prova di Chrome per l'host il difetto non si segnala. Si guardano l'host del link di partenza
    e quello d'arrivo dopo i redirect: basta che uno dei due dia un errore di certificato."""
    c = chrome_entry(rec, chrome)
    if not c or not c.get("error", "").startswith(CERT_ERRORS):
        return ""
    sub = rec.get("tls_subtype") or "tls_invalid"
    return sub if sub not in NOTICE_ONLY else "tls_invalid"


def chrome_check(recs: list[dict], out: Path) -> dict[str, dict]:
    """Un URL per host, aperto nel Chrome condiviso (scheda propria, CDP), ≥5 s fra due host: {host: {url, error,
    status, ts}}. Riprende dal file `out` (JSONL): un host già scritto non si riapre, nemmeno se in errore (l'errore
    di Chrome è la misura stessa); si salta solo un'ultima riga troncata."""
    import time
    from playwright.sync_api import sync_playwright
    sys.path.insert(0, str(ROOT / "tools" / "at"))
    import resume
    done = {d["host"]: d for d in resume.read_jsonl(out) if d.get("host")}
    todo = {}
    for r in recs:
        if r.get("outcome") == "section_present":
            # l'URL di partenza (Chrome segue i redirect) per il suo host, e l'URL d'arrivo per il proprio
            todo.setdefault(M._host(r["url"]), r["url"])
            todo.setdefault(M._host(r.get("final_url") or r["url"]), r.get("final_url") or r["url"])
    with sync_playwright() as pw, open(out, "a", encoding="utf-8") as f:
        ctx = pw.chromium.connect_over_cdp("http://127.0.0.1:9223").contexts[0]
        for host, url in sorted(todo.items()):
            if host in done:
                continue
            p = ctx.new_page()
            d = {"host": host, "url": url, "ts": now(), "error": "", "status": None}
            try:
                resp = p.goto(url, timeout=45000, wait_until="domcontentloaded")
                d["status"] = resp.status if resp else None
            except Exception as exc:  # noqa: BLE001
                d["error"] = str(exc).split("\n")[0].replace("Page.goto: ", "")[:200]
            finally:
                p.close()
            done[host] = d
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{now()} chrome {host} {d['status']} {d['error'][:80]}", flush=True)
            time.sleep(5)
    return done


def addition_records(recs: list[dict], chrome: dict[str, dict] | None = None) -> list[dict]:
    """Record per `lavoro/at-map/additions-2026-12.jsonl` (forma di tools/at/additions.py) per le sezioni presenti:
    la risorsa della mappa con l'accesso letto oltre il certificato, l'indicizzabilità misurata così e, nelle prove,
    il difetto TLS (`tls_defect`, o `tls_notice` per gli avvisi tecnici)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import make_real_data as mr
    out = []
    for rec in recs:
        if rec.get("outcome") != "section_present":
            continue
        con = sqlite3.connect(f"file:{L / 'at-map' / (rec['map'] + '.sqlite')}?mode=ro", uri=True)
        row = con.execute("SELECT data FROM maps WHERE entity_id=?", (rec["entity_id"],)).fetchone()
        con.close()
        base = next((r for r in json.loads(row[0]).get("resources", []) if r.get("url") == rec["url"]), {}) if row else {}
        defect = tls_defect(rec, chrome)
        cc = chrome_entry(rec, chrome)
        ev = {**(base.get("evidence") or {}), "ts": rec["ts"], "method_version": METHOD, "status": rec.get("status"),
              "engines_blocked": rec.get("engines_blocked") or [],
              **({"tls_defect": defect} if defect else {"tls_notice": rec.get("tls_subtype") or "tls_invalid"}),
              **({"weak_handshake": rec["weak_handshake"]} if rec.get("weak_handshake") else {}),
              **({"chrome": {k: cc.get(k) for k in ("status", "error", "ts")}} if cc else {})}
        res = {**base, "accessibility": "ok_reachable", "indexability": rec["indexability"], "robots": rec["robots"],
               "robots_home_sha256": rec["robots"]["home"].get("sha256", ""),
               "robots_section_sha256": rec["robots"]["section"].get("sha256", ""),
               "page_sha256": rec.get("page_sha256", ""), "evidence": ev, "last_seen": rec["ts"],
               "discovered_via": base.get("discovered_via") or rec.get("discovered_via") or "home_link",
               "added_by": LABEL}
        st, outcome, _ = mr.section_state(res)
        out.append({"entity_id": rec["entity_id"], "measure_id": rec["entity_id"], "url": rec["url"],
                    "host": base.get("host") or M._host(rec["url"]), "resource_id": base.get("resource_id", ""),
                    "label": LABEL, "cause": CAUSE, "detected": rec["ts"], "run": rec["map"],
                    "before": {"status": mr.AT_NOT_MEASURED},
                    "after": {"status": st, "outcome": outcome, "measured_on": rec["ts"],
                              "robots_sha256": res["robots_section_sha256"]},
                    "resource": res})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-json", type=Path, default=ROOT / "build" / "real" / "run.json")
    ap.add_argument("--diagnosis", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--additions", type=Path, default=None,
                    help="niente misura: scrive i record delle sezioni presenti in questo file di additions")
    a = ap.parse_args(argv)
    if a.additions:
        sys.path.insert(0, str(ROOT / "tools" / "at"))
        import additions as add
        import resume
        all_recs = resume.read_jsonl(a.out)
        chrome = chrome_check(all_recs, a.out.with_suffix(".chrome.jsonl"))
        recs = addition_records(all_recs, chrome)
        # il file delle misure è l'insieme completo della label: si sostituisce tutta (difetti rientrati tolti)
        try:
            n = add.write(a.additions, recs, LABEL, replace_label=True)
        except ValueError as exc:  # zero sezioni con righe già presenti, o riga illeggibile: niente scritto
            print(f"{a.additions}: {exc}", file=sys.stderr)
            return 1
        print(f"{a.additions}: {len(recs)} sezioni con label {LABEL} ({n} righe nel file)")
        return 0
    ts = targets(a.run_json)
    sys.path.insert(0, str(ROOT / "tools" / "at"))
    import resume
    done = resume.load_done(a.out, "entity_id", lambda d: d.get("outcome") != "error")
    ts = [t for t in ts if t["entity_id"] not in done][: a.limit or None]
    sub = subtypes(a.diagnosis)
    print(f"{now()} tls-sections: {len(ts)} enti (già fatti {len(done)})", flush=True)
    pacer, cache = Pacer(job="at-tls-sections"), {}
    n = 0

    def work(t):
        try:
            return measure(t, pacer, sub, cache)
        except Exception as exc:  # noqa: BLE001
            return {**t, "outcome": "error", "error": f"{type(exc).__name__}: {exc}"[:200], "ts": now(),
                    "method_version": METHOD}
    with open(a.out, "a", encoding="utf-8") as f, ThreadPoolExecutor(a.workers) as ex:
        for rec in ex.map(work, ts):
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            n += 1
            print(f"{now()} {n}/{len(ts)} {rec['entity_id']} {rec['outcome']} {rec.get('tls_subtype', '')} "
                  f"{','.join(rec.get('engines_blocked') or [])}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
