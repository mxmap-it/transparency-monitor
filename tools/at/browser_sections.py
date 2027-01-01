"""Sezioni AT che respingono ogni client automatico ma che Chrome vero apre (T-004, METODO at-browser-0.1).

La mappa AT misura con la scala dei client del server (bot dichiarato, UA da browser, Chromium headless) e, per una
parte, con la controprova da casa: per queste sezioni tutti i gradini ricevono 403 (firma WAF). L'imbuto di scoperta
le ha però trovate e validate con Chrome vero (livello L2-L4: DOM e screenshot archiviati, sha256 in `attempts`).
Per il metodo è il caso «accessibile solo a browser» (`at_browser_only`, scala dei client, A3 del 6/11): la sezione
c'è ed è viva, ma i client automatici, motori compresi, sono respinti.

Una sezione entra solo se:
- nella mappa di dicembre ha accesso `waf_blocked` e la scala del server non ha trovato un client accettato;
- nell'imbuto c'è un tentativo `found` a L2-L4 per lo stesso ente e lo stesso URL (normalizzato) o per lo stesso
  host con la stessa pagina d'arrivo: è la prova che un browser la apre.
La risorsa diventa viva (`ok_reachable`) con il browser come client che passa; i verdetti di indicizzabilità restano
quelli misurati (robots letti, WAF per le identità respinte), da cui lo stato (`make_real_data.section_state`).

    .venv/bin/python tools/at/browser_sections.py --out lavoro/at-map/browser-sections-2026-12.jsonl \
        [--additions lavoro/at-map/additions-2026-12.jsonl]
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "at"))

from visibilita_pa.core.probes import locate  # noqa: E402
from visibilita_pa.core.common import now_utc  # noqa: E402

# 0.3 (9/12): controprova da casa delle sezioni KO dal server degli enti non misurati; 0.3.1 (28/12): per ente si
# guardano tutte le sezioni KO e tutte le mappe, non solo la prima
METHOD = "at-browser-0.3.1"
HOMECC_LABEL = "at-homecc-2026-12"
HOMECC_CAUSE = ("sezione KO dal server (WAF, timeout, connessione chiusa) letta dalla linea di casa: bloccata ai datacenter, "
                "confermata dalla controprova residenziale (at-browser-0.3, 9/12/2026)")
LABEL = "at-browser-2026-12"
CAUSE = "sezione respinta a ogni client automatico ma aperta da Chrome vero nell'imbuto (at-browser-0.1, T-004)"
L = ROOT / "lavoro"
MAPS = ("at-home-2026-12", "at-alt-2026-12", "at-expand-2026-12")
BROWSER_LEVELS = ("L2", "L3", "L4")


def browser_proofs(db: Path) -> dict[str, list[dict]]:
    """{entity_id: [tentativi found a L2-L4]} dell'imbuto, con le impronte di DOM e screenshot."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    out: dict[str, list[dict]] = {}
    for row in con.execute("SELECT entity_id, run, level, at_url, final_url, egress, ts, dom_sha256, "
                           "screenshot_sha256, method_version FROM attempts WHERE outcome='found' AND level IN "
                           f"({','.join('?' * len(BROWSER_LEVELS))}) ORDER BY ts", BROWSER_LEVELS):
        k = ("entity_id", "run", "level", "at_url", "final_url", "egress", "ts", "dom_sha256", "screenshot_sha256",
             "method_version")
        d = dict(zip(k, row))
        out.setdefault(d["entity_id"], []).append(d)
    con.close()
    return out


def matching_proof(url: str, proofs: list[dict]) -> dict | None:
    n = locate.norm_url(url)
    for p in reversed(proofs):  # la più recente
        if n in (locate.norm_url(p["at_url"] or ""), locate.norm_url(p["final_url"] or "")):
            return p
    return None


def candidates(run_json: Path, disc_db: Path, maps=MAPS) -> list[dict]:
    run = json.load(open(run_json, encoding="utf-8"))
    nm = {e["entity_id"] for e in run["entities"] if (e.get("at") or {}).get("status") == "at_not_measured"}
    proofs = browser_proofs(disc_db)
    # 28/12: si guardano tutte le sezioni waf_blocked dell'ente in tutte le mappe e si tiene la prima con la prova
    # del browser; solo se nessuna ce l'ha si registra la prima senza prova
    best: dict[str, dict] = {}
    for m in maps:
        db = L / "at-map" / f"{m}.sqlite"
        if not db.exists():
            continue
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        for eid, data in con.execute("SELECT entity_id, data FROM maps ORDER BY entity_id"):
            if eid not in nm or (best.get(eid) or {}).get("proof"):
                continue
            for r in json.loads(data).get("resources", []):
                ev = r.get("evidence") or {}
                if r.get("kind") != "at_section" or r.get("accessibility") != "waf_blocked" or ev.get("accepted_by"):
                    continue
                p = matching_proof(r["url"], proofs.get(eid, []))
                if p or eid not in best:
                    best[eid] = {"entity_id": eid, "map": m, "url": r["url"], "proof": p, "resource": r}
                if p:
                    break
        con.close()
    return [best[k] for k in sorted(best)]


def addition_records(cands: list[dict]) -> list[dict]:
    import make_real_data as mr
    out = []
    for c in cands:
        p = c["proof"]
        if not p:
            continue
        base = c["resource"]
        ev = {**(base.get("evidence") or {}), "method_version": METHOD, "accepted_by": "chrome_real",
              "browser_proof": {k: p[k] for k in ("run", "level", "egress", "ts", "dom_sha256", "screenshot_sha256",
                                                  "final_url", "method_version")}}
        res = {**base, "accessibility": "ok_reachable", "evidence": ev, "added_by": LABEL,
               "discovered_via": base.get("discovered_via") or "home_link"}
        st, outcome, _ = mr.section_state(res)
        out.append({"entity_id": c["entity_id"], "measure_id": c["entity_id"], "url": base["url"],
                    "host": base.get("host", ""), "resource_id": base.get("resource_id", ""), "label": LABEL,
                    "cause": CAUSE, "detected": p["ts"], "run": c["map"],
                    "before": {"status": mr.AT_NOT_MEASURED},
                    "after": {"status": st, "outcome": outcome, "measured_on": base.get("last_seen") or p["ts"],
                              "robots_sha256": base.get("robots_section_sha256", "")},
                    "resource": res})
    return out


L5_LABEL = "at-l5home-2026-12"
L5_CAUSE = ("sezione che il server non raggiunge (timeout, WAF, rete) ma che l'imbuto ha aperto e validato con Chrome "
            "dalla linea di casa (L5): bloccata ai datacenter, non conformità candidata (at-browser-0.2, 8/12/2026)")
SERVER_FAIL = ("timeout", "waf_blocked", "connect_error", "connection_closed", "http_5xx", "rate_limited", "captcha")


def l5_candidates(map_run: str, disc_db: Path) -> list[dict]:
    """Sezioni della mappa `map_run` che dal server falliscono, con un tentativo `found` a L5 (via casa) per lo stesso
    ente e URL nell'imbuto."""
    con = sqlite3.connect(f"file:{disc_db}?mode=ro", uri=True)
    proofs: dict[str, list[dict]] = {}
    k = ("entity_id", "run", "level", "at_url", "final_url", "egress", "ts", "dom_sha256", "screenshot_sha256",
         "method_version")
    for row in con.execute(f"SELECT {', '.join(k)} FROM attempts WHERE outcome='found' AND level='L5'"):
        d = dict(zip(k, row))
        proofs.setdefault(d["entity_id"], []).append(d)
    con.close()
    out = []
    m = sqlite3.connect(f"file:{L / 'at-map' / (map_run + '.sqlite')}?mode=ro", uri=True)
    for eid, data in m.execute("SELECT entity_id, data FROM maps ORDER BY entity_id"):
        for r in json.loads(data).get("resources", []):
            if r.get("kind") != "at_section" or r.get("accessibility") not in SERVER_FAIL:
                continue
            p = matching_proof(r["url"], proofs.get(eid, []))
            if p:  # 28/12: la prima sezione KO con prova, non la prima KO
                out.append({"entity_id": eid, "map": map_run, "url": r["url"], "proof": p, "resource": r})
                break
    m.close()
    return out


def load_countercheck(path: Path | None) -> dict[str, dict]:
    """{url: risultato} di tools/at/l5_countercheck.py (l'ultimo per URL)."""
    import resume  # 28/12: un'ultima riga troncata (l5_countercheck ucciso) non ferma la lettura
    out = {}
    if path and Path(path).exists():
        for d in resume.read_jsonl(path):
            out[d["url"]] = d.get("result") or {}
    return out


def l5_addition_records(cands: list[dict], cc: dict[str, dict] | None = None) -> list[dict]:
    """Con la controprova da casa (`cc`) che dà `datacenter_blocked` la sezione è confermata; senza resta candidata."""
    import make_real_data as mr
    out = []
    for c in cands:
        p, base = c["proof"], c["resource"]
        conf = (cc or {}).get(base["url"]) or {}
        if conf.get("access_scope") == "datacenter_blocked":
            res_ev = {**conf, "browser_proof": {k: p[k] for k in ("run", "level", "egress", "ts", "dom_sha256",
                                                                  "screenshot_sha256", "final_url", "method_version")}}
            ev = {**(base.get("evidence") or {}), "method_version": "at-browser-0.2", "residential": res_ev,
                  "server_access": base.get("accessibility", "")}
            res = {**base, "accessibility": "ok_reachable", "evidence": ev, "residential": res_ev,
                   "added_by": L5_LABEL, "discovered_via": base.get("discovered_via") or "home_link"}
            st, outcome, _ = mr.section_state(res)
            out.append({"entity_id": c["entity_id"], "measure_id": c["entity_id"], "url": base["url"],
                        "host": base.get("host", ""), "resource_id": base.get("resource_id", ""), "label": L5_LABEL,
                        "cause": L5_CAUSE + "; confermata dalla controprova da casa", "detected": conf.get("ts") or p["ts"],
                        "run": c["map"], "before": {"status": mr.AT_NOT_MEASURED},
                        "after": {"status": st, "outcome": outcome, "measured_on": conf.get("ts") or p["ts"],
                                  "robots_sha256": base.get("robots_section_sha256", "")},
                        "resource": res})
            continue
        res_ev = {"origin_id": "residential", "accepted_by": "chrome_l5", "access_scope": "datacenter_blocked",
                  "proof": "l5_discovery", "ts": p["ts"],
                  "browser_proof": {k: p[k] for k in ("run", "level", "egress", "ts", "dom_sha256",
                                                      "screenshot_sha256", "final_url", "method_version")}}
        ev = {**(base.get("evidence") or {}), "method_version": "at-browser-0.2", "residential": res_ev,
              "server_access": base.get("accessibility", "")}
        res = {**base, "accessibility": "ok_reachable", "evidence": ev, "residential": res_ev, "added_by": L5_LABEL,
               "discovered_via": base.get("discovered_via") or "home_link"}
        st, outcome, _ = mr.section_state(res)
        out.append({"entity_id": c["entity_id"], "measure_id": c["entity_id"], "url": base["url"],
                    "host": base.get("host", ""), "resource_id": base.get("resource_id", ""), "label": L5_LABEL,
                    "cause": L5_CAUSE, "detected": p["ts"], "run": c["map"],
                    "before": {"status": mr.AT_NOT_MEASURED},
                    "after": {"status": st, "outcome": outcome, "measured_on": base.get("last_seen") or p["ts"],
                              "robots_sha256": base.get("robots_section_sha256", ""), "inferred": True},
                    "resource": res})
    return out


def homecc_addition_records(targets: Path, cc: dict[str, dict], maps_dir: Path = L / "at-map") -> list[dict]:
    """at-browser-0.3: per ogni sezione di `targets` (JSONL `entity_id`, `url`, `map`) la controprova da casa che dà
    `datacenter_blocked` (accettata da casa, respinta dal server) la rende viva e bloccata ai datacenter, confermata.
    Gli altri esiti (bloccata anche da casa, irraggiungibile) lasciano la sezione non misurata. Nessuna candidata."""
    import make_real_data as mr
    out, conns = [], {}
    for ln in open(targets, encoding="utf-8"):
        t = json.loads(ln)
        conf = cc.get(t["url"]) or {}
        if conf.get("access_scope") != "datacenter_blocked" or not conf.get("accepted_by"):
            continue
        if t["map"] not in conns:
            conns[t["map"]] = sqlite3.connect(f"file:{maps_dir / (t['map'] + '.sqlite')}?mode=ro", uri=True)
        row = conns[t["map"]].execute("SELECT data FROM maps WHERE entity_id = ?", (t["entity_id"],)).fetchone()
        base = next((r for r in json.loads(row[0])["resources"] if r.get("kind") == "at_section"
                     and r.get("url") == t["url"]), None) if row else None
        if base is None:
            continue
        ev = {**(base.get("evidence") or {}), "method_version": METHOD, "residential": conf,
              "server_access": base.get("accessibility", "")}
        res = {**base, "accessibility": "ok_reachable", "evidence": ev, "residential": conf, "added_by": HOMECC_LABEL}
        st, outcome, _ = mr.section_state(res)
        out.append({"entity_id": t["entity_id"], "measure_id": t["entity_id"], "url": base["url"],
                    "host": base.get("host", ""), "resource_id": base.get("resource_id", ""), "label": HOMECC_LABEL,
                    "cause": HOMECC_CAUSE, "detected": conf.get("ts") or now_utc(), "run": t["map"],
                    "before": {"status": mr.AT_NOT_MEASURED},
                    "after": {"status": st, "outcome": outcome, "measured_on": conf.get("ts") or now_utc(),
                              "robots_sha256": base.get("robots_section_sha256", "")},
                    "resource": res})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-json", type=Path, default=ROOT / "build" / "real" / "run.json")
    ap.add_argument("--discovery-db", type=Path, default=L / "at-discovery" / "discovery.sqlite")
    ap.add_argument("--out", type=Path, required=True, help="resoconto JSONL dei candidati (con o senza prova)")
    ap.add_argument("--additions", type=Path, default=None)
    ap.add_argument("--l5-map", default="", help="mappa delle sezioni trovate da casa (es. at-l5-2026-12): prova L5")
    ap.add_argument("--countercheck", type=Path, default=L / "at-map" / "l5home-countercheck-2026-12.jsonl",
                    help="risultati di tools/at/l5_countercheck.py (conferme da casa)")
    ap.add_argument("--homecc-targets", type=Path, default=None,
                    help="at-browser-0.3: sezioni KO dal server rilette da casa (JSONL di l5_countercheck --targets)")
    a = ap.parse_args(argv)
    if a.homecc_targets:
        recs = homecc_addition_records(a.homecc_targets, load_countercheck(a.countercheck))
        print(f"{now_utc()} {len(recs)} sezioni KO dal server confermate da casa; stati "
              f"{dict(Counter(r['after']['status'] for r in recs))}")
        if a.additions:
            import additions as add
            # i bersagli sono l'insieme completo della label: si sostituisce tutta (sezioni smentite tolte)
            try:
                n = add.write(a.additions, recs, HOMECC_LABEL, replace_label=True)
            except ValueError as exc:  # zero sezioni con righe già presenti, o riga illeggibile: niente scritto
                print(f"{a.additions}: {exc}", file=sys.stderr)
                return 1
            print(f"{a.additions}: {len(recs)} sezioni con label {HOMECC_LABEL} ({n} righe nel file)")
        return 0
    if a.l5_map:
        cands = l5_candidates(a.l5_map, a.discovery_db)
        recs = l5_addition_records(cands, load_countercheck(a.countercheck))
        print(f"{now_utc()} {len(recs)} sezioni dal server KO con prova L5; stati "
              f"{dict(Counter(r['after']['status'] for r in recs))}")
        if a.additions:
            import additions as add
            # la mappa L5 è l'insieme completo della label: si sostituisce tutta
            try:
                n = add.write(a.additions, recs, L5_LABEL, replace_label=True)
            except ValueError as exc:  # zero sezioni con righe già presenti, o riga illeggibile: niente scritto
                print(f"{a.additions}: {exc}", file=sys.stderr)
                return 1
            print(f"{a.additions}: {len(recs)} sezioni con label {L5_LABEL} ({n} righe nel file)")
        return 0
    cands = candidates(a.run_json, a.discovery_db)
    with open(a.out, "w", encoding="utf-8") as f:
        for c in cands:
            f.write(json.dumps({"entity_id": c["entity_id"], "map": c["map"], "url": c["url"],
                                "host": c["resource"].get("host", ""), "proof": c["proof"], "ts": now_utc(),
                                "method_version": METHOD}, ensure_ascii=False) + "\n")
    recs = addition_records(cands)
    print(f"{now_utc()} {len(cands)} sezioni waf_blocked non misurate; con prova del browser {len(recs)}; "
          f"stati {dict(Counter(r['after']['status'] for r in recs))}")
    if a.additions:
        import additions as add
        # qui no: `candidates` vede solo gli enti ancora non misurati in run.json, quindi non è l'insieme completo
        # della label e si sostituisce per (ente, URL, label); le righe degli enti già integrati restano
        try:
            n = add.write(a.additions, recs, LABEL)
        except ValueError as exc:  # riga illeggibile nel file: niente scritto
            print(f"{a.additions}: {exc}", file=sys.stderr)
            return 1
        print(f"{a.additions}: {len(recs)} sezioni con label {LABEL} ({n} righe nel file)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
