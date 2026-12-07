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

METHOD = "at-browser-0.1"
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
    out, seen = [], set()
    for m in maps:
        db = L / "at-map" / f"{m}.sqlite"
        if not db.exists():
            continue
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        for eid, data in con.execute("SELECT entity_id, data FROM maps ORDER BY entity_id"):
            if eid not in nm or eid in seen:
                continue
            for r in json.loads(data).get("resources", []):
                ev = r.get("evidence") or {}
                if r.get("kind") != "at_section" or r.get("accessibility") != "waf_blocked" or ev.get("accepted_by"):
                    continue
                p = matching_proof(r["url"], proofs.get(eid, []))
                out.append({"entity_id": eid, "map": m, "url": r["url"], "proof": p, "resource": r})
                seen.add(eid)
                break
        con.close()
    return out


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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-json", type=Path, default=ROOT / "build" / "real" / "run.json")
    ap.add_argument("--discovery-db", type=Path, default=L / "at-discovery" / "discovery.sqlite")
    ap.add_argument("--out", type=Path, required=True, help="resoconto JSONL dei candidati (con o senza prova)")
    ap.add_argument("--additions", type=Path, default=None)
    a = ap.parse_args(argv)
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
        n = add.write(a.additions, recs, LABEL)
        print(f"{a.additions}: {len(recs)} sezioni con label {LABEL} ({n} righe nel file)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
