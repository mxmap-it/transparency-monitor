"""Percorsi probatori: pagina pubblica degli imbuti AT e PVL, della matrice degli stati e dei KPI (3/12/2026).

Analisi: docs/PERCORSI-PROBATORI.md (richiesta di Fabio del 3/12: passaggio JavaScript e modello linguistico per il
PVL, agente per i negativi AT, stati precisi per percorso e tentativi, valore peritale, ciclo continuo, statistiche
longitudinali). La pagina mostra i numeri veri dei lavori in corso, letti in SOLA LETTURA:
  - imbuto AT `full-2026-12`        lavoro/at-discovery/discovery.sqlite (WAL)
  - ricontrollo AT                  lavoro/at-map/recheck-2026-12.sqlite (WAL)
  - controprova residenziale        lavoro/residential/countercheck-2026-11.sqlite
  - PVL livello 1 `2026-12-pvl`     lavoro/pvl-level1/2026-12-pvl.sqlite (journal, 885 MB: letto al più ogni 6 ore,
                                    conteggi in cache, perché un lettore ferma lo scrittore per qualche secondo)
  - PVL livello 2 e 3 (campione)    lavoro/pvl-level2/2026-12-sample.sqlite, lavoro/pvl-level3/2026-12-sample.sqlite
  - Monitor                         build/real/run.json (doppia statistica, regioni)
Una fonte che non si apre diventa «non disponibile» nella pagina: la pagina non si ferma mai.

Scrive build/public/percorsi/index.html e aggiunge una riga al giorno a lavoro/paths-page/kpi-history.jsonl (seme
della serie longitudinale dei KPI, docs/PERCORSI-PROBATORI.md §8.3). Nessun IP di casa, nessun segreto: solo conteggi.
Chiamata anche da tools/build_hub.py (ogni ora). Uso, come mxmap.it:
    .venv/bin/python tools/build_paths_page.py [--out DIR] [--no-history]
"""
from __future__ import annotations

import argparse
import html
import json
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

WORK = ROOT / "lavoro"
OUT = ROOT / "build" / "public" / "percorsi"
CACHE = WORK / "paths-page"
GH = "https://github.com/mxmap-it/transparency-monitor"
DOC = f"{GH}/blob/main/docs/PERCORSI-PROBATORI.md"
FUNNEL_RUN = "full-2026-12"
PVL_L1_RUN = "2026-12-pvl"
PVL_L1_TTL = 6 * 3600
LEVELS = ("L0", "L1", "L2", "L3", "L4")

# precisione misurata (METODO, «Metodo PVL — livello 2», verifica alla cieca di W1-6: agenti, non persone)
PRECISION = [
    ("C5", "generic", "eval", 50, 45, "0,786-0,957"),
    ("C5", "specific", "eval", 50, 49, "0,895-0,997"),
    ("C6", "present", "eval (0.1)", 50, 49, "0,895-0,997"),
    ("C6", "absent", "eval (0.1)", 50, 33, "0,522-0,776"),
    ("C6", "present", "eval2 (0.2)", 50, 49, "0,895-0,997"),
    ("C6", "absent", "eval2 (0.2)", 50, 38, "0,626-0,857"),
    ("C6", "absent", "eval2h (0.2, lettura da ratificare)", 50, 47, "0,838-0,979"),
]
PUBLISH_MIN_PRECISION, PUBLISH_MIN_SAMPLE = 0.95, 200  # level2.publishable (D5 c)


def e(x) -> str:
    return html.escape(str(x))


def num(v) -> str:
    if v is None:
        return "n.d."
    if isinstance(v, float):
        return f"{v:.1f}".replace(".", ",")
    return f"{v:,}".replace(",", ".")


def pct(a, b) -> str:
    return "n.d." if not b or a is None else f"{100 * a / b:.1f}%".replace(".", ",")


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ro(path: Path, timeout: float = 30) -> sqlite3.Connection:
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=timeout)
    c.execute(f"PRAGMA busy_timeout={int(timeout * 1000)}")
    return c


def safe(fn, errors: list, name: str):
    try:
        return fn()
    except Exception as exc:  # noqa: BLE001  (una fonte non disponibile non ferma la pagina)
        errors.append(f"{name}: {type(exc).__name__}")
        return None


# --- raccolta ------------------------------------------------------------------------------------

def funnel_stats() -> dict:
    c = ro(WORK / "at-discovery" / "discovery.sqlite")
    total = c.execute("SELECT count(*) FROM entities WHERE run = ?", (FUNNEL_RUN,)).fetchone()[0]
    st = Counter()
    found_at = Counter()
    for outcome, level, n in c.execute("SELECT outcome, level, count(*) FROM entity_status WHERE run = ? "
                                       "GROUP BY 1, 2", (FUNNEL_RUN,)):
        st[outcome] += n
        if outcome == "found_from_home":
            found_at[level] += n
    attempts = {}
    for level, outcome, n in c.execute("SELECT level, outcome, count(*) FROM attempts WHERE run = ? GROUP BY 1, 2",
                                       (FUNNEL_RUN,)):
        attempts.setdefault(level, {})[outcome] = n
    per_entity = Counter()
    for n, k in c.execute("SELECT n, count(*) FROM (SELECT count(*) n FROM attempts WHERE run = ? GROUP BY entity_id)"
                          " GROUP BY 1", (FUNNEL_RUN,)):
        per_entity[n] = k
    shots = c.execute("SELECT count(*), sum(screenshot != ''), sum(dom_sha256 != '') FROM attempts WHERE run = ?",
                      (FUNNEL_RUN,)).fetchone()
    l5 = c.execute("SELECT count(*), sum(done IS NOT NULL) FROM queue WHERE run = ? AND level = 'L5'",
                   (FUNNEL_RUN,)).fetchone()
    by_entity = dict(c.execute("SELECT entity_id, outcome FROM entity_status WHERE run = ?", (FUNNEL_RUN,)))
    c.close()
    known = {}
    p = WORK / "at-discovery" / f"{FUNNEL_RUN}-entities.json"
    if p.exists():
        known = {x["entity_id"]: bool(x.get("known_at")) for x in json.loads(p.read_text(encoding="utf-8"))}
    nf_known = sum(1 for k, o in by_entity.items() if o == "not_found_from_home" and known.get(k))
    return {"total": total, "status": dict(st), "found_at": dict(found_at), "attempts": attempts,
            "attempts_total": sum(sum(v.values()) for v in attempts.values()),
            "per_entity": {str(k): v for k, v in sorted(per_entity.items())},
            "evidence": {"attempts": shots[0], "screenshots": shots[1] or 0, "dom": shots[2] or 0},
            "l5_queue": l5[0], "l5_done": l5[1] or 0, "not_found_known_at": nf_known,
            "known_at_entities": sum(known.values()), "by_entity": by_entity}


def recheck_stats() -> dict:
    c = ro(WORK / "at-map" / "recheck-2026-12.sqlite")
    conf = dict(c.execute("SELECT confirmation, count(*) FROM confirmations GROUP BY 1"))
    days = [list(r) for r in c.execute("SELECT day, section_status, count(*) FROM rechecks GROUP BY 1, 2 ORDER BY 1")]
    measures, ndays = c.execute("SELECT count(*), count(DISTINCT day) FROM rechecks").fetchone()
    trans, changed, chain_diff = Counter(), 0, 0
    for (hist, cf) in c.execute("SELECT history, changed_from_first FROM confirmations"):
        h = json.loads(hist or "{}")
        first = (h.get("first") or {}).get("status") or ""
        rs = sorted(h.get("rechecks") or [], key=lambda r: r.get("ts", ""))
        if not first or not rs:
            continue
        last = rs[-1]
        trans[(first, last.get("section_status") or last.get("status") or "")] += 1
        if (last.get("status") or "") != (last.get("section_status") or last.get("status") or ""):
            chain_diff += 1
        changed += int(cf or 0)
    ladder = dict(c.execute("SELECT coalesce(accepted_by, ''), count(*) FROM ladder GROUP BY 1"))
    c.close()
    return {"confirmations": conf, "days": days, "measures": measures, "ndays": ndays,
            "transitions": [[a, b, n] for (a, b), n in sorted(trans.items(), key=lambda kv: -kv[1])],
            "changed_from_first": changed, "chain_diff": chain_diff, "ladder": ladder}


def countercheck_stats() -> dict:
    c = ro(WORK / "residential" / "countercheck-2026-11.sqlite")
    verdicts = dict(c.execute("SELECT verdict, count(*) FROM results GROUP BY 1"))
    sources = dict(c.execute("SELECT source, count(*) FROM results GROUP BY 1"))
    first, last = c.execute("SELECT min(ts), max(ts) FROM results").fetchone()
    deferred = c.execute("SELECT count(*) FROM deferred").fetchone()[0]
    shots = c.execute("SELECT count(*) FROM screenshots").fetchone()[0]
    requeued = c.execute("SELECT count(*) FROM results_requeued").fetchone()[0]
    c.close()
    return {"verdicts": verdicts, "sources": sources, "first": first, "last": last, "deferred": deferred,
            "screenshots": shots, "requeued": requeued}


def pvl_l1_stats() -> dict:
    """Conteggi del giro PVL L1 in corso, in cache per PVL_L1_TTL (il DB è in journal: un lettore ferma lo scrittore)."""
    cache = CACHE / "pvl-l1-cache.json"
    if cache.exists():
        d = json.loads(cache.read_text(encoding="utf-8"))
        if time.time() - d.get("_read_at_epoch", 0) < PVL_L1_TTL:
            return d
    db = WORK / "pvl-level1" / f"{PVL_L1_RUN}.sqlite"
    man = json.loads((WORK / "pvl-level1" / f"{PVL_L1_RUN}.manifest.json").read_text(encoding="utf-8"))
    c = ro(db, timeout=20)
    outcomes = dict(c.execute("SELECT outcome, count(*) FROM measures WHERE origin = 'server' GROUP BY 1"))
    measured = c.execute("SELECT count(DISTINCT url_id) FROM measures WHERE origin = 'server'").fetchone()[0]
    c.close()
    d = {"run": PVL_L1_RUN, "method_version": man.get("method_version"), "urls_chosen": man.get("urls_chosen"),
         "measured": measured, "outcomes": outcomes, "read_at": now_utc(), "_read_at_epoch": time.time()}
    CACHE.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return d


def pvl_l2_stats() -> dict:
    c = ro(WORK / "pvl-level2" / "2026-12-sample.sqlite")
    c5 = dict(c.execute("SELECT c5, count(*) FROM results GROUP BY 1"))
    c6 = dict(c.execute("SELECT c6, count(*) FROM results GROUP BY 1"))
    nd = [list(r) for r in c.execute("SELECT c5_reason, count(*) FROM results WHERE c5 = 'not_decidable' "
                                     "GROUP BY 1 ORDER BY 2 DESC")]
    c.close()
    out = {"c5": c5, "c6": c6, "c5_not_decidable": nd, "urls": sum(c5.values())}
    p3 = WORK / "pvl-level3" / "2026-12-sample.sqlite"
    if p3.exists():
        try:
            c = ro(p3)
            tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
            for t in tabs:
                cols = [r[1] for r in c.execute(f"PRAGMA table_info({t})")]
                if "c8" in cols:
                    out["c8"] = dict(c.execute(f"SELECT c8, count(*) FROM {t} GROUP BY 1"))
                    break
            c.close()
        except sqlite3.Error:
            pass
    return out


def monitor_stats(by_entity: dict | None) -> dict:
    run = json.loads((ROOT / "build" / "real" / "run.json").read_text(encoding="utf-8"))
    from visibilita_pa.dashboards.build import at_figs, cf_pvl_tally  # stesse cifre del Monitor
    from visibilita_pa.core import confidence
    regions = defaultdict(list)
    for x in run["entities"]:
        regions[x.get("region") or "n.d."].append(x)
    rows = []
    for r, grp in regions.items():
        a = at_figs(grp)
        pv = confidence.split(cf_pvl_tally(grp))
        nf = sum(1 for x in grp if (by_entity or {}).get(x["entity_id"]) == "not_found_from_home")
        rows.append({"region": r, "entities": len(grp), "at_confirmed": a["confirmed"], "at_candidate": a["candidate"],
                     "pvl_confirmed": pv["confirmed"], "pvl_candidate": pv["candidate"], "funnel_not_found": nf})
    rows.sort(key=lambda x: -x["entities"])
    return {"headline": run.get("headline") or {}, "generated": run.get("generated"), "months": run.get("months"),
            "method_version": run.get("method_version"), "entities": len(run["entities"]), "regions": rows}


def collect() -> dict:
    errors: list[str] = []
    s = {"generated": now_utc(), "errors": errors}
    s["funnel"] = safe(funnel_stats, errors, "imbuto AT")
    s["recheck"] = safe(recheck_stats, errors, "ricontrollo AT")
    s["countercheck"] = safe(countercheck_stats, errors, "controprova")
    s["pvl_l1"] = safe(pvl_l1_stats, errors, "PVL livello 1")
    s["pvl_l2"] = safe(pvl_l2_stats, errors, "PVL livello 2")
    s["monitor"] = safe(lambda: monitor_stats((s["funnel"] or {}).get("by_entity")), errors, "Monitor")
    return s


def kpis(s: dict) -> dict:
    f, l2, m, cc = s.get("funnel") or {}, s.get("pvl_l2") or {}, s.get("monitor") or {}, s.get("countercheck") or {}
    st = f.get("status") or {}
    done = sum(st.values()) if st else None
    hl = m.get("headline") or {}
    pe = f.get("per_entity") or {}
    n_ent = sum(pe.values())
    median = None
    if n_ent:
        acc, half = 0, n_ent / 2
        for k, v in sorted(((int(k), v) for k, v in pe.items())):
            acc += v
            if acc >= half:
                median = k
                break
    c5 = l2.get("c5") or {}
    return {
        "date": s["generated"][:10],
        "funnel_done": done, "funnel_total": f.get("total"),
        "funnel_found": st.get("found_from_home"), "funnel_not_found": st.get("not_found_from_home"),
        "attempts_median": median, "attempts_max": max((int(k) for k in pe), default=None),
        "at_confirmed": (hl.get("at") or {}).get("confirmed"), "at_candidate": (hl.get("at") or {}).get("candidate"),
        "pvl_confirmed": (hl.get("pvl") or {}).get("confirmed"),
        "pvl_candidate": (hl.get("pvl") or {}).get("candidate"),
        "l2_not_decidable": c5.get("not_decidable"), "l2_urls": l2.get("urls"),
        "countercheck": sum((cc.get("verdicts") or {}).values()) or None,
        "recheck_changed": (s.get("recheck") or {}).get("changed_from_first"),
    }


def append_history(k: dict) -> int:
    """Una riga al giorno (l'ultima rigenerazione del giorno vince). Ritorna il numero di giorni registrati."""
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / "kpi-history.jsonl"
    rows = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r["date"]] = r
    rows[k["date"]] = k
    p.write_text("".join(json.dumps(rows[d], ensure_ascii=False) + "\n" for d in sorted(rows)), encoding="utf-8")
    return len(rows)


# --- grafici (SVG in linea; colori: categorici 1-3 della palette di riferimento, validati con validate_palette.js su
#     #ffffff e #201f1d, le superfici delle card di site-real) ---------------------------------------------------

def tip_attrs(text: str) -> str:
    return f' tabindex="0" data-tip="{e(text)}"'


def funnel_html(rows: list[dict]) -> str:
    """Barre orizzontali in HTML (si adattano al telefono): enti ancora da risolvere all'ingresso di ogni livello.
    Una serie sola (slot 1); i livelli in coda o in progettazione in grigio, con l'etichetta. Valore alla punta,
    sotto la barra sugli schermi stretti."""
    vmax = max([r.get("n") or 0 for r in rows] + [1])
    out = ['<div class="funnel" role="list" aria-label="Imbuto AT: enti da risolvere per livello">']
    for r in rows:
        if r["state"] == "boundary":
            out.append('<div class="fbound" role="separator"><span>misura passiva ↑</span><span>misura attiva ↓</span></div>')
            continue
        w = max(0.6, 100 * (r["n"] or 0) / vmax)
        cls = "fbar" if r["state"] == "done" else "fbar planned"
        out.append(f'<div class="frow" role="listitem"><div class="flab">{e(r["label"])}</div>'
                   f'<div class="ftrack"><div class="{cls}" style="width:{w:.1f}%"{tip_attrs(r["tip"])}></div></div>'
                   f'<div class="fval">{e(r["value"])}</div></div>')
    out.append("</div>")
    return "".join(out)


SEG_CLASS = {"good": "s1", "pending": "s2", "bad": "s3", "nd": "s4"}
SEG_LABEL = {"good": "esito favorevole all'ente (trovata, raggiungibile, documenti presenti)",
             "pending": "in attesa di conferma o non ancora valutato",
             "bad": "esito avverso (KO, non trovata, generico, assente)",
             "nd": "non decidibile"}


def segbar(parts: list[tuple[str, int, str]]) -> str:
    """Barra segmentata sottile (8 px) senza testo: le cifre stanno nella tabella accanto. Spazio di 2 px fra i
    segmenti, estremità arrotondate."""
    tot = sum(n for _, n, _ in parts if n) or 1
    W = 400
    out = [f'<svg class="seg" viewBox="0 0 {W} 10" preserveAspectRatio="none" role="img" aria-label="'
           + e("; ".join(f"{lab}: {num(n)}" for _, n, lab in parts if n)) + '">']
    x = 0.0
    live = [(k, n, lab) for k, n, lab in parts if n]
    for i, (k, n, lab) in enumerate(live):
        w = W * n / tot
        ww = max(0.5, w - (2 if i < len(live) - 1 else 0))
        out.append(f'<rect class="{SEG_CLASS[k]}" x="{x:.1f}" y="1" width="{ww:.1f}" height="8" rx="4"'
                   f'{tip_attrs(f"{lab}: {num(n)} ({pct(n, tot)})")}/>')
        x += w
    out.append("</svg>")
    return "".join(out)


def legend() -> str:
    return ('<div class="legend">' + "".join(f'<span><i class="{SEG_CLASS[k]}"></i>{e(v)}</span>'
                                             for k, v in SEG_LABEL.items()) + "</div>")


# --- pagina --------------------------------------------------------------------------------------

CSS = """
.viz-root{--s1:#2a78d6;--s2:#1baf7a;--s3:#eb6834;--s4:#b9b7ae;--planned:#d9d7cf;--ink2:#52514e;--grid:#e1e0d9}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{--s1:#3987e5;--s2:#199e70;
--s3:#d95926;--s4:#5c5b56;--planned:#3a3935;--ink2:#c3c2b7;--grid:#2c2c2a}}
:root[data-theme="dark"] .viz-root{--s1:#3987e5;--s2:#199e70;--s3:#d95926;--s4:#5c5b56;--planned:#3a3935;
--ink2:#c3c2b7;--grid:#2c2c2a}
.funnel{max-width:820px;margin:14px 0}.frow{display:grid;grid-template-columns:140px minmax(0,1fr) 210px;gap:4px 10px;align-items:center;margin:8px 0}.flab{font-size:14px;text-align:right}.ftrack{height:22px}.fbar{height:22px;background:var(--s1);border-radius:0 4px 4px 0}.fbar.planned{background:var(--planned)}.fval{font-size:13px;color:var(--ink2)}.fbound,.sbound{display:flex;justify-content:space-between;gap:8px;border-top:2px solid var(--fg);margin:14px 0 6px;padding-top:4px;font-size:12.5px;color:var(--muted);max-width:820px}.sbound{grid-column:1/-1}.fbar:hover,.fbar:focus{opacity:.8;outline:none}@media (max-width:560px){.frow{grid-template-columns:96px minmax(0,1fr)}.flab{font-size:13px}.fval{grid-column:2;margin-top:-4px}}
svg.seg [data-tip]:hover,svg.seg [data-tip]:focus{opacity:.8;outline:none}
svg.seg{width:100%;height:10px;display:block;min-width:120px}
.s1{fill:var(--s1);background:var(--s1)}.s2{fill:var(--s2);background:var(--s2)}.s3{fill:var(--s3);background:var(--s3)}
.s4{fill:var(--s4);background:var(--s4)}
#tip{position:fixed;pointer-events:none;background:var(--card);color:var(--fg);border:1px solid var(--line);
border-radius:8px;padding:6px 9px;font-size:13px;box-shadow:0 4px 18px rgba(0,0,0,.18);max-width:300px;z-index:9}
#tip[hidden]{display:none}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:14px 0}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.kpi .n{font-size:25px;font-weight:650}.kpi .l{color:var(--muted);font-size:13px}.kpi .d{font-size:13px;margin-top:2px}
.stages{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin:12px 0}.stage{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}.stage .sh{font-size:14.5px;margin-bottom:8px}.stage .sn{display:block;font-size:20px;font-weight:650;margin-top:2px}.stage .sd{font-size:13.5px;margin-top:8px}
.plan{display:inline-block;font-size:12px;border:1px solid var(--muted);color:var(--muted);border-radius:999px;
padding:0 8px;white-space:nowrap}
.matrix td,.matrix th{font-size:13.5px}.matrix th{position:sticky;top:0}
table.heat td.num{font-variant-numeric:tabular-nums}
.toc{columns:2 220px;font-size:14.5px;padding-left:18px}
"""

JS = """<script>
(function(){var t=document.getElementById('tip');function show(ev){var el=ev.currentTarget;t.textContent=el.getAttribute('data-tip');
t.hidden=false;var r=el.getBoundingClientRect(),x=(ev.clientX||r.left+r.width/2)+12,y=(ev.clientY||r.top)+12;
x=Math.min(x,window.innerWidth-t.offsetWidth-8);t.style.left=x+'px';t.style.top=y+'px';}
function hide(){t.hidden=true;}document.querySelectorAll('[data-tip]').forEach(function(el){
el.addEventListener('pointermove',show);el.addEventListener('focus',show);el.addEventListener('pointerleave',hide);
el.addEventListener('blur',hide);});})();
</script>"""

HEADER = """<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">
<title>Percorsi probatori — Transparency Monitor</title>
<meta name="description" content="Imbuti AT e PVL, stati per percorso e tentativi, KPI e valore peritale delle prove.">
<link rel="stylesheet" href="../site-real/style.css"><style>{css}</style></head><body class="viz-root">
<header><div class="in"><b>Transparency Monitor</b> <span class="muted">· percorsi probatori</span>
<nav><a href="../site-real/index.html">Panoramica</a><a href="../site-real/violazioni.html">Violazioni</a>
<a href="../site-real/verifica.html">Come verificare</a><a href="../site-real/metodo.html">Metodo</a>
<a href="index.html">Percorsi probatori</a><a href="../index.html">Tutte le dashboard</a></nav></div></header><main>
"""


def stage_row(name: str, method: str, unit: str, n, parts, note: str, planned: bool = False) -> str:
    """Una scheda per stadio: nome e metodo, quantità, barra segmentata, cifre e regola. Si impila sul telefono."""
    bar = segbar(parts) if parts and not planned else '<span class="plan">in progettazione</span>'
    detail = "; ".join(f"{lab} {num(v)}" for _, v, lab in parts if v) if parts else ""
    return (f'<div class="stage"><div class="sh"><b>{e(name)}</b> <span class="muted">· {e(method)}</span>'
            + (f'<span class="sn">{num(n)} {e(unit)}</span>' if n is not None else "") + f'</div>{bar}'
            f'<div class="sd">{e(detail)}{"<br>" if detail and note else ""}<span class="muted">{note}</span></div></div>')


def section_at(s: dict) -> str:
    f = s.get("funnel")
    if not f:
        return "<p class=muted>Imbuto AT: fonte non disponibile in questo momento.</p>"
    st, fa = f["status"], f["found_at"]
    done = sum(st.values())
    nohome = st.get("no_home_url", 0)
    residue = done - nohome - st.get("found_from_home", 0)
    rows, entering = [], residue
    for lv in reversed(LEVELS):
        entering += fa.get(lv, 0)
        rows.append((lv, entering, fa.get(lv, 0)))
    rows.reverse()
    names = {"L0": "L0 statico", "L1": "L1 conoscenza", "L2": "L2 headless", "L3": "L3 interazione",
             "L4": "L4 Chrome stealth"}
    chart = []
    for lv, n, found in rows:
        chart.append({"label": names[lv], "n": n, "state": "done",
                      "value": f"{num(n)} · trovate {num(found)}",
                      "tip": f"{names[lv]}: {num(n)} enti entrano, {num(found)} trovati dalla home a questo livello"})
    chart.append({"label": "L5 residenziale", "n": f["l5_queue"], "state": "planned",
                  "value": f"{num(f['l5_queue'])} in coda · provati {num(f['l5_done'])}",
                  "tip": f"Coda L5 (di notte, dalla linea di casa): {num(f['l5_queue'])} enti, {num(f['l5_done'])} provati"})
    l6 = st.get("not_found_from_home", 0) + st.get("found_not_linked", 0)
    chart.append({"label": "L6 agente (LLM)", "n": l6, "state": "planned",
                  "value": f"{num(l6)} enti · in progettazione",
                  "tip": f"Agente di ultima istanza, in progettazione: {num(l6)} enti oggi non trovati o non collegati"})
    chart.append({"state": "boundary"})
    chart.append({"label": "Richiesta di accesso civico", "n": None, "state": "planned",
                  "value": "ultima fase, dopo la misura passiva; non implementata",
                  "tip": "Stadio attivo: per i soli rilievi confermati, richiesta di accesso civico semplice (art. 5 c.1 "
                         "d.lgs. 33/2013). Non implementata, nessun invio."})
    tbl = "".join(f"<tr><td>{names[lv]}</td><td class=num>{num(n)}</td><td class=num>{num(fd)}</td></tr>"
                  for lv, n, fd in rows)
    att = f["attempts"]
    lvl_rows = ""
    for lv in LEVELS:
        a = att.get(lv) or {}
        lvl_rows += (f"<tr><td>{lv}</td><td class=num>{num(sum(a.values()))}</td><td class=num>{num(a.get('found'))}</td>"
                     f"<td class=num>{num(a.get('candidate_rejected'))}</td><td class=num>{num(a.get('not_found'))}</td>"
                     f"<td class=num>{num(a.get('home_unreachable'))}</td><td class=num>{num(a.get('captcha_challenge'))}</td>"
                     f"<td class=num>{num(a.get('skipped'))}</td></tr>")
    pe = f["per_entity"]
    pe_txt = ", ".join(f"{k} tentativi: {num(v)} enti" for k, v in pe.items() if v >= 3)
    return f"""
<h2 id="imbuto-at">Imbuto AT: dalla home alla sezione «Amministrazione trasparente»</h2>
<p>Run <code>{FUNNEL_RUN}</code> (metodo <code>at-discovery-0.2</code>): {num(done)} enti su {num(f['total'])} hanno un
esito ({pct(done, f['total'])}); {num(nohome)} non hanno un sito in IndicePA. Ogni barra è il numero di enti
<b>ancora da risolvere</b> quando entrano nel livello; a destra quanti il livello trova. Ci si ferma al primo livello
che trova la sezione: un ente fa un tentativo se L0 basta, cinque se servono tutti.</p>
{funnel_html(chart)}
<p class="muted">In grigio i livelli che non hanno ancora girato: L5 (prova notturna dalla linea di casa, coda pronta) e
L6, l'agente con modello linguistico per i soli negativi, in progettazione. Tutti questi livelli sono <b>misura
passiva</b>: leggono ciò che l'ente pubblica. Sotto la linea, l'unico stadio <b>attivo</b>: una richiesta di accesso
civico per i soli rilievi confermati, ultima fase della roadmap, non implementata.</p>
<details><summary>Tabella dell'imbuto</summary><div class="tw"><table><tr><th>livello</th>
<th class=num>enti che entrano</th><th class=num>trovate dalla home</th></tr>{tbl}
<tr><td>residuo dopo L4</td><td class=num>{num(residue)}</td><td></td></tr></table></div></details>
<div class="kpis">
<div class="kpi"><div class="n">{num(st.get('found_from_home'))}</div><div class="l">trovate dalla home</div>
<div class="d muted">L0 {num(fa.get('L0'))} · L2 {num(fa.get('L2'))} · L4 {num(fa.get('L4'))}</div></div>
<div class="kpi"><div class="n">{num(st.get('not_found_from_home'))}</div><div class="l">non trovate dalla home</div>
<div class="d muted">{num(f['not_found_known_at'])} con una sezione già nota da altre fonti</div></div>
<div class="kpi"><div class="n">{num(st.get('home_unreachable'))}</div><div class="l">home irraggiungibile</div>
<div class="d muted">CAPTCHA {num(st.get('captcha_challenge'))} · non collegate {num(st.get('found_not_linked'))}</div></div>
<div class="kpi"><div class="n">{num(f['attempts_total'])}</div><div class="l">tentativi registrati</div>
<div class="d muted">{num(f['evidence']['screenshots'])} con screenshot, {num(f['evidence']['dom'])} con DOM</div></div>
</div>
<details><summary>Tentativi per livello ed esito</summary><div class="tw"><table><tr><th>livello</th><th class=num>tentativi</th>
<th class=num>trovata</th><th class=num>candidato respinto</th><th class=num>non trovata</th><th class=num>home irraggiungibile</th>
<th class=num>CAPTCHA</th><th class=num>saltato</th></tr>{lvl_rows}</table></div>
<p class=muted>Tentativi per ente: {e(pe_txt)}.</p></details>
<div class="note"><b>Perché un «non trovata» non è ancora una violazione.</b> Oggi è una misura sola (un tentativo per
livello, un giorno, solo dal datacenter); il pilota ha dato 3 casi certi su 7. Di questi enti {num(f['not_found_known_at'])}
hanno già una sezione nota da link PVL o ANAC: l'imbuto non usa ancora quell'URL per riconoscere il link nella home.
Proposta: L5 di notte, poi l'agente L6 da quattro ingressi, poi la regola di conferma (D7).</div>
"""


def section_pvl(s: dict) -> str:
    l1, cc, l2 = s.get("pvl_l1") or {}, s.get("countercheck") or {}, s.get("pvl_l2") or {}
    o = l1.get("outcomes") or {}
    ok = o.get("ok_reachable")
    measured = sum(o.values()) if o else None
    pending_l1 = (l1.get("urls_chosen") or 0) - (measured or 0) if l1 else None
    rows = []
    rows.append(stage_row("L0 avviso e link", "pvl-0.1.2 + exemptions-0.2.1, mirror ANAC", "CIG", 756168,
                          [("bad", 107811, "non conformità candidate C1-bis/C1"),
                           ("nd", 648357, "esenti, non decidibili o difetto di sistema")],
                          "lettura del mirror: sempre «candidata», mai confermata (cifre di METODO confidence-0.2, 2/12)"))
    if l1:
        rows.append(stage_row("L1 raggiungibilità", f"{l1.get('method_version')}, run {l1.get('run')}", "URL",
                              l1.get("urls_chosen"),
                              [("good", ok, "raggiungibili"), ("pending", pending_l1, "non ancora misurati"),
                               ("bad", (measured or 0) - (ok or 0), "KO dal server (da confermare)")],
                              f"conteggi letti il {e(l1.get('read_at', ''))}"))
    rows.append(stage_row("Seconda misura dal server", "run 2026-12-recheck, stesso client", "URL", 29263,
                          [("pending", 29263, "in misura")], "non conferma un esito HTTP: serve casa (D15)"))
    v = cc.get("verdicts") or {}
    if v:
        rows.append(stage_row("Controprova da casa", "residential-countercheck-0.3, 2 URL per host", "URL",
                              sum(v.values()),
                              [("good", v.get("recovered", 0) + v.get("datacenter_blocked", 0),
                                "raggiungibili da casa (blocco ai datacenter o sistemati)"),
                               ("bad", v.get("blocked_everywhere", 0) + v.get("invalid_url", 0),
                                "KO anche da casa: confermati"),
                               ("pending", cc.get("deferred", 0), "rinviati (errore del proxy)")],
                              f"datacenter_blocked {num(v.get('datacenter_blocked'))}, recovered {num(v.get('recovered'))}"))
    c5, c6 = l2.get("c5") or {}, l2.get("c6") or {}
    if c5:
        rows.append(stage_row("L2 C5 (curl)", "pvl-L2-0.3, campione 2026-12-sample", "URL", sum(c5.values()),
                              [("good", c5.get("specific", 0), "link specifico"), ("bad", c5.get("generic", 0), "link generico"),
                               ("nd", c5.get("not_decidable", 0), "non decidibile")],
                              "nessun esito pubblico sotto il 95% di precisione umana"))
        rows.append(stage_row("L2 C6 (curl)", "pvl-L2-0.3, solo se C5 specifico", "URL", sum(c6.values()),
                              [("good", c6.get("present", 0), "documenti presenti"),
                               ("pending", c6.get("not_assessed", 0), "non valutato (C5 non specifico)"),
                               ("bad", c6.get("absent", 0), "documenti assenti"),
                               ("nd", c6.get("not_decidable", 0), "non decidibile")], "WARC: 794 su 794 ritrovati"))
    js = sum(n for r, n in (l2.get("c5_not_decidable") or []) if r in ("js_rendered",))
    rows.append(stage_row("L2-JS", "Chromium headless dell'imbuto AT, sul residuo di forma", "URL", js or None, [],
                          f"{num(js)} pagine costruite da JavaScript nel campione", planned=True))
    llm = sum(n for r, n in (l2.get("c5_not_decidable") or []) if r in (
        "home_mentions_procedure", "no_procedure_match", "document_without_match", "object_tokens_only",
        "list_with_procedure", "list_with_object", "js_rendered"))
    rows.append(stage_row("L2-LLM", "modello su pagine archiviate, uscita strutturata con citazioni", "URL", llm or None,
                          [], f"residuo di contenuto nel campione: {num(llm)} su {num(l2.get('urls'))}", planned=True))
    c8 = l2.get("c8") or {}
    if c8:
        good = c8.get("indexable", 0)
        bad = sum(v for k, v in c8.items() if k.startswith("blocked") or k == "robots_unreachable")
        rows.append(stage_row("L3 C8 indicizzabilità", "pvl-L3-0.1, indicatore, mai violazione", "URL", sum(c8.values()),
                              [("good", good, "indicizzabile"), ("bad", bad, "bloccato o robots irraggiungibile"),
                               ("nd", c8.get("not_decidable", 0), "non decidibile")], ""))
    else:
        rows.append(stage_row("L3 C8 indicizzabilità", "pvl-L3-0.1, campione", "URL", 3000,
                              [("good", 1042, "indicizzabile"), ("bad", 705 + 863 + 63 + 35, "bloccato o robots irraggiungibile"),
                               ("nd", 292, "non decidibile")], "valori di METODO (campione)"))
    rows.append('<div class="sbound" role="separator"><span>misura passiva ↑</span><span>misura attiva ↓</span></div>')
    rows.append(stage_row("Richiesta di accesso civico", "documenti di gara mancanti dopo tutti i livelli, solo rilievi "
                          "confermati", "", None, [], "ultima fase, dopo la misura passiva; non implementata",
                          planned=True))
    nd_rows = "".join(f"<tr><td><code>{e(r)}</code></td><td class=num>{num(n)}</td></tr>"
                      for r, n in (l2.get("c5_not_decidable") or []))
    return f"""
<h2 id="percorso-pvl">Percorso PVL: dall'avviso ai documenti di gara</h2>
<p>Il PVL non è un imbuto unico: ogni livello ha la sua unità (CIG o URL) e i livelli 2 e 3 girano oggi solo su un
campione di 3.000 URL. Per ogni stadio la barra divide gli esiti; le cifre sono a destra, la regola di conferma sotto.</p>
{legend()}
<div class="stages">{''.join(rows)}</div>
<details><summary>Perché C5 resta «non decidibile» (campione)</summary><div class="tw"><table><tr><th>motivo</th>
<th class=num>URL</th></tr>{nd_rows}</table></div><p class=muted>Pagine non lette, login e sfide anti-bot sono esiti di
accesso: vanno alla scala di client e alla controprova, non al modello linguistico. Al modello va solo il residuo di
contenuto, dopo L2-JS.</p></details>
"""


MATRIX = [
    # stato, prodotto, percorso/livello, client, uscita, tentativi, prove, confermato quando, verifica
    ("Sezione trovata dalla home", "AT", "imbuto L0-L5, primo livello che trova", "curl → Chromium → Chrome stealth",
     "datacenter; casa per L5", "1-5 (uno per livello) + ricetta rigiocata", "URL finale, percorso dei clic, sha256 del DOM, screenshot",
     "dato positivo; la sezione entra nella mappa", ""),
    ("Sezione non trovata dalla home", "AT", "imbuto, tutti i livelli", "tutti", "solo datacenter (oggi)",
     "5 in un giorno", "candidati scartati e motivo per tentativo", "mai oggi (D7); proposta: L5 + agente L6 + 3 prove in ≥ 7 giorni da due origini",
     ""),
    ("Home irraggiungibile / CAPTCHA", "AT", "imbuto", "tutti", "datacenter, casa in coda L5", "fino a 5 + L5",
     "accesso della home (DNS, timeout, WAF), screenshot del muro", "regola dei 3 giorni o soglia di D7(b); CAPTCHA mai risolto", ""),
    ("Sezione non indicizzabile (robots, noindex)", "AT", "mappa + ricontrollo, catena con l'host istituzionale",
     "curl con UA del bot", "datacenter", "≥ 2 (fino a una al giorno)", "robots.txt e pagina con sha256 e traccia",
     "due misure concordi a ≥ 60 min", "at-robots"),
    ("Sezione respinta ai client automatici", "AT", "scala di client", "bot → UA browser → headless → Chrome", "datacenter",
     "1 per gradino", "traccia di ogni gradino", "due misure concordi a ≥ 60 min", "at-waf"),
    ("Bloccata ai soli datacenter", "AT/PVL", "scala + controprova", "bot e browser", "datacenter e casa",
     "3 giorni dal server + casa", "sha256 di corpo e traccia da casa e dal server, ASN dell'uscita",
     "KO dal server in 3 giorni UTC (≥ 36 h) e passa da casa", "at-datacenter"),
    ("Avviso assente / senza link (C1-bis, C1)", "PVL", "livello 0 + esenzioni", "lettura del mirror ANAC", "—",
     "1 lettura", "parquet con sha256 del mirror", "mai: resta candidata fino alla validazione legale (R2.5)", "c1bis"),
    ("Link irraggiungibile, rete (C3)", "PVL", "L1 + regola dei 3 giorni + controprova", "curl, UA browser; OONI", "datacenter e casa",
     "3 giorni + campione dell'host da casa", "traccia curl, misure OONI, verdetto da casa", "KO in 3 giorni e KO da casa", "c2c3"),
    ("Link con errore HTTP (404, login, soft-404)", "PVL", "L1 + seconda misura + controprova", "curl", "datacenter e casa",
     "≥ 2 dal server + casa", "traccia curl", "KO anche da casa (D15, nessuna eccezione)", "c2c3"),
    ("Accesso negato (WAF, CAPTCHA, 401/403/429)", "PVL", "L1 + controprova", "curl + scala di client", "datacenter e casa",
     "1 + casa sull'URL stesso", "traccia curl e da casa", "l'URL stesso KO da casa (niente inferenza dall'host)", "c2c3"),
    ("Certificato non valido", "PVL", "L1", "curl", "datacenter", "3 giorni", "traccia con l'errore TLS",
     "3 giorni dal server (unica eccezione scritta)", "c2c3"),
    ("Link scritto male, refuso, host interno, .gov.it scaduto", "PVL", "funzione pura del link (+ DNS)", "—", "—",
     "0-1", "testo del link nel mirror", "candidata (lettura del mirror)", "link-malformed"),
    ("Link generico / documenti assenti (C5, C6)", "PVL", "L2 curl; poi L2-JS e LLM (in progettazione)", "curl; poi Chromium; poi modello",
     "datacenter", "1 + revisit", "WARC di pagina e documenti", "mai pubblicato sotto il 95% su ≥ 200 casi umani", ""),
    ("Non decidibile", "AT/PVL", "qualunque", "—", "—", "tutti quelli previsti", "il motivo per tentativo",
     "mai una violazione", ""),
]


def section_matrix() -> str:
    head = ("<tr><th>stato finale</th><th>prodotto</th><th>percorso / livello</th><th>client</th><th>uscita</th>"
            "<th>tentativi</th><th>prove conservate</th><th>diventa «confermato» quando</th><th>verifica</th></tr>")
    body = ""
    for row in MATRIX:
        anchor = row[8]
        link = (f'<a href="../site-real/verifica.html#{e(anchor)}">come verificare</a>' if anchor
                else '<a href="../site-real/verifica.html">come verificare</a>')
        body += "<tr>" + "".join(f"<td>{e(c)}</td>" for c in row[:8]) + f"<td>{link}</td></tr>"
    return f"""
<h2 id="matrice">Matrice degli stati: chi decide che cosa, con quali prove</h2>
<p>Ogni riga è uno stato finale. Le colonne dicono quale percorso lo produce, con quale client e da quale rete, quanti
tentativi servono, che cosa resta come prova e quale regola lo rende «confermato». Chiunque può ripetere la verifica
con le istruzioni di <a href="../site-real/verifica.html">Come verificare</a>.</p>
<div class="tw"><table class="matrix">{head}{body}</table></div>
"""


def section_kpi(s: dict, k: dict) -> str:
    m = s.get("monitor") or {}
    hl = m.get("headline") or {}
    at, pv = hl.get("at") or {}, hl.get("pvl") or {}
    prec = ""
    for cls, lab, ev, n, ok, wil in PRECISION:
        p = ok / n
        flag = "sotto 0,95" if p < PUBLISH_MIN_PRECISION else "≥ 0,95 ma campione < 200 e non umano"
        prec += (f"<tr><td>{cls} <code>{e(lab)}</code></td><td>{e(ev)}</td><td class=num>{n}</td><td class=num>{ok}</td>"
                 f"<td class=num>{f'{p:.2f}'.replace('.', ',')}</td><td class=num>{e(wil)}</td><td>{e(flag)}</td></tr>")
    f = s.get("funnel") or {}
    st = f.get("status") or {}
    fa = f.get("found_at") or {}
    found = st.get("found_from_home") or 0
    share = " · ".join(f"{lv} {pct(fa.get(lv, 0), found)}" for lv in LEVELS if fa.get(lv))
    l2n = k.get("l2_not_decidable")
    return f"""
<h2 id="kpi">KPI di uscita</h2>
<div class="kpis">
<div class="kpi"><div class="n">{pct(k.get('funnel_done'), k.get('funnel_total'))}</div><div class="l">copertura dell'imbuto AT</div>
<div class="d muted">{num(k.get('funnel_done'))} enti su {num(k.get('funnel_total'))}</div></div>
<div class="kpi"><div class="n">{num(at.get('confirmed'))} · {num(at.get('candidate'))}</div><div class="l">AT: confermati · candidati (enti)</div>
<div class="d muted">Monitor, run di novembre</div></div>
<div class="kpi"><div class="n">{num(pv.get('confirmed'))} · {num(pv.get('candidate'))}</div><div class="l">PVL: confermati · candidati (CIG)</div>
<div class="d muted">le due cifre non si sommano</div></div>
<div class="kpi"><div class="n">{pct(l2n, k.get('l2_urls'))}</div><div class="l">PVL C5 non decidibile</div>
<div class="d muted">{num(l2n)} su {num(k.get('l2_urls'))} URL del campione</div></div>
<div class="kpi"><div class="n">{num(k.get('attempts_median'))} · {num(k.get('attempts_max'))}</div><div class="l">tentativi per ente: mediana · massimo</div>
<div class="d muted">imbuto AT, run {FUNNEL_RUN}</div></div>
<div class="kpi"><div class="n">{pct(fa.get('L0', 0), found)}</div><div class="l">trovate già a L0 (statico)</div>
<div class="d muted">{e(share)}</div></div>
</div>
<h3>Precisione misurata (PVL livello 2)</h3>
<p class="muted">Verifica alla cieca di W1-6, fatta da agenti separati e non da persone, su 50 casi per classe; la
soglia di pubblicazione è {f'{PUBLISH_MIN_PRECISION:.2f}'.replace('.', ',')} su almeno {PUBLISH_MIN_SAMPLE} casi umani
(D5 c). Per questo nessun C5 o C6 è pubblico.</p>
<div class="tw"><table><tr><th>classe prevista</th><th>set</th><th class=num>n</th><th class=num>corretti</th>
<th class=num>precisione</th><th class=num>Wilson 95%</th><th>pubblicabile?</th></tr>{prec}</table></div>
<p class="muted">Precisione dell'imbuto AT (pilota, verifica a mano): trovate solo a L4 18 su 18; trovate dalla home
nessun falso positivo noto nella 0.2; «non raggiungibile dalla home» 3 su 7 certi.</p>
"""


EVIDENCE = [
    ("Richiesta e origine", "traccia curl -v (URL, redirect, IP del server, UA, status); uscita di casa come ASN e hash",
     "HAR anche dai browser; origine in ogni tentativo"),
    ("Risposta integra", "corpo nella traccia con sha256; WARC per il PVL L2; DOM e screenshot dell'imbuto",
     "WARC per giorno con record response; niente troncamento a 3 MB sulle prove dei rilievi"),
    ("Integrità", "archivio a indirizzo di contenuto (nome = sha256), indice delle prove evidence-index-0.2",
     "radice di Merkle giornaliera di blob e tentativi"),
    ("Ora certa", "orologio del server sincronizzato (NTP); ora della traccia = mtime del file",
     "marca temporale RFC 3161 sulla radice del giorno (fornitore da decidere)"),
    ("Catena di custodia", "permessi del server, git per il codice; copie dei DB fatte a mano",
     "registro append-only: chi, che cosa, quando, perché"),
    ("Metodo ripetibile", "METODO versionato; versione in ogni esito; commit solo nel PVL L1",
     "commit del codice in ogni tentativo; comando replay per rilievo"),
    ("Leggibile da un terzo", "screenshot dell'imbuto, WARC rigiocabili; nessuno screenshot nella controprova",
     "pacchetto «perizia» scaricabile per rilievo: README, prove, hash, marca, metodo"),
]


def section_evidence(s: dict) -> str:
    rows = "".join(f"<tr><td><b>{e(a)}</b></td><td>{e(b)}</td><td>{e(c)}</td></tr>" for a, b, c in EVIDENCE)
    cc = s.get("countercheck") or {}
    f = s.get("funnel") or {}
    return f"""
<h2 id="peritale">Valore peritale delle prove</h2>
<p>Una prova presentabile all'ente o ad ANAC deve dire che cosa è stato chiesto, quando, da dove, che cosa è tornato,
che non è stata alterata, e che chiunque può ripetere il controllo con il metodo della stessa versione.</p>
<div class="tw"><table><tr><th>requisito</th><th>oggi</th><th>in progettazione</th></tr>{rows}</table></div>
<p class="muted">Oggi: {num((f.get('evidence') or {}).get('screenshots'))} screenshot dell'imbuto;
{num(cc.get('screenshots'))} screenshot nella controprova (sospesi durante il giro); archivio delle tracce di 94.607 blob
al 1/12 con 0 errori d'integrità. Il contenuto dell'archivio non è pubblicato: pubblicarlo è una decisione di Fabio.</p>
<h3>Il pacchetto «perizia» proposto (uno per rilievo confermato)</h3>
<ul><li><code>README.it.md</code>: che cosa si contesta, norma, regola di conferma, come ripetere la verifica a mano;</li>
<li><code>finding.json</code>: stato, eventi e tutti i tentativi con percorso, livello, client, origine, ora, versione e commit;</li>
<li><code>evidence/*.warc.gz</code> e <code>*.png</code>: richieste, risposte, DOM, screenshot, trascrizioni del modello;</li>
<li><code>SHA256SUMS</code>, <code>merkle-proof.json</code>, <code>timestamp.tsr</code> (RFC 3161), <code>method.md</code>.</li></ul>
"""


STATE_LABEL = {"at_compliant": "in regola", "at_not_indexable": "non indicizzabile", "at_datacenter_blocked":
               "bloccata ai datacenter", "at_not_live": "non viva", "at_browser_only": "solo browser",
               "at_tls_invalid": "TLS non valido", "at_unstructured": "senza struttura"}


def section_longitudinal(s: dict, days: int) -> str:
    r = s.get("recheck") or {}
    m = s.get("monitor") or {}
    trans = r.get("transitions") or []
    states = [x for x in STATE_LABEL if any(t[0] == x or t[1] == x for t in trans)]
    cell = {(a, b): n for a, b, n in trans}
    heat = "<tr><th>novembre ↓ / dicembre →</th>" + "".join(f"<th class=num>{e(STATE_LABEL[x])}</th>" for x in states) + "</tr>"
    for a in states:
        heat += f"<tr><th>{e(STATE_LABEL[a])}</th>"
        for b in states:
            n = cell.get((a, b), 0)
            style = "" if a == b else (' style="background:color-mix(in srgb,var(--s3) 18%,transparent)"' if n and
                                       b != "at_compliant" else ' style="background:color-mix(in srgb,var(--s1) 18%,'
                                       'transparent)"' if n else "")
            heat += f"<td class=num{style}>{num(n) if n else '·'}</td>"
        heat += "</tr>"
    improved = sum(n for a, b, n in trans if a != b and b == "at_compliant")
    worse = sum(n for a, b, n in trans if a == "at_compliant" and b != "at_compliant")
    reg = ""
    for x in m.get("regions") or []:
        reg += (f"<tr><td>{e(x['region'])}</td><td class=num>{num(x['entities'])}</td><td class=num>{num(x['at_confirmed'])}</td>"
                f"<td class=num>{num(x['at_candidate'])}</td><td class=num>{num(x['pvl_confirmed'])}</td>"
                f"<td class=num>{num(x['pvl_candidate'])}</td><td class=num>{num(x['funnel_not_found'])}</td></tr>")
    days_txt = " · ".join(f"{d[0]}: {num(d[2])} {STATE_LABEL.get(d[1], d[1])}" for d in (r.get("days") or [])
                          if d[1] != "at_compliant")
    v = (s.get("countercheck") or {}).get("verdicts") or {}
    return f"""
<h2 id="longitudinale">Andamento nel tempo</h2>
<p>Il ciclo continuo misurerà ogni rilievo più volte: da lì si vede se un ente migliora o peggiora, quanto tempo ci
mette a correggere e quanto dura una non conformità. Oggi c'è un solo ciclo completo (novembre) e alcune misure ripetute;
qui sotto i dati che esistono già, poi quelli <span class="plan">in progettazione</span>.</p>
<div class="kpis">
<div class="kpi"><div class="n">{num(r.get('changed_from_first'))}</div><div class="l">sezioni AT cambiate da novembre</div>
<div class="d muted">ricontrollo, {num(r.get('ndays'))} giorni, {num(r.get('measures'))} misure</div></div>
<div class="kpi"><div class="n">{num(improved)}</div><div class="l">passate a «in regola»</div>
<div class="d muted">contro {num(worse)} uscite da «in regola»</div></div>
<div class="kpi"><div class="n">{num(v.get('recovered'))}</div><div class="l">link PVL tornati raggiungibili</div>
<div class="d muted">KO dal server, poi raggiungibili alla controprova</div></div>
<div class="kpi"><div class="n">{num(days)}</div><div class="l">giorni nella serie dei KPI</div>
<div class="d muted">una riga al giorno da oggi</div></div>
</div>
<h3>Transizioni delle sezioni AT: novembre → ultimo ricontrollo</h3>
<p class="muted">Stessa sezione, stato di novembre (mappa, at-map-0.2) e stato all'ultima misura del ricontrollo di
dicembre <b>con le stesse regole di novembre</b> (verdetto della sola sezione, `section_status`). Il ricontrollo
at-map-0.4 valuta anche la catena con il robots.txt del sito istituzionale: con quella regola nuova
{num(r.get('chain_diff'))} sezioni cambierebbero stato in più. Confrontarle con novembre farebbe sembrare un
peggioramento degli enti quello che è un cambio di metodo: per questo le serie portano sempre la versione. Sono misure,
non ancora stati confermati. In blu le sezioni passate a «in regola», in arancio i peggioramenti. Esiti non in regola
per giorno: {e(days_txt)}.</p>
<div class="tw"><table class="heat">{heat}</table></div>
<h3>Per regione (primo punto della serie)</h3>
<p class="muted">Cifre del Monitor, ciclo {e(', '.join(m.get('months') or []))} (doppia statistica: confermato e
candidato non si sommano), più gli enti «non trovati dalla home» dell'imbuto di dicembre (dato, non violazione).</p>
<div class="tw"><table><tr><th>regione</th><th class=num>enti</th><th class=num>AT confermati</th><th class=num>AT candidati</th>
<th class=num>CIG PVL confermati</th><th class=num>CIG PVL candidati</th><th class=num>non trovate dalla home</th></tr>{reg}</table></div>
<h3>Modello delle serie <span class="plan">in progettazione</span></h3>
<ul><li><b>Istantanea per ciclo</b> di ogni rilievo: stato, livello di confidenza, livello e percorso che hanno deciso,
tentativi, versione del metodo; aggregati per ente, categoria, regione, provincia, piattaforma.</li>
<li><b>Cambi di metodo</b>: ogni aggregato porta la versione; al cambio si ricalcola anche il ciclo precedente con la
versione nuova sulle prove archiviate, così una regola nuova non sembra un miglioramento degli enti.</li>
<li><b>KPI</b>: tasso di miglioramento e di peggioramento, tempo di correzione (mediana e 90° percentile, con i casi
aperti come censurati), persistenza a 30/90/180 giorni, ricadute, errori nostri (rilievi smentiti) per percorso.</li></ul>
"""


BLOCKS_COLS = ("AT", "PVL", "Accesso civico", "Whistleblowing")
BLOCKS_STATUS = ("in produzione", "in produzione (L0-L1), campione (L2-L3)", "pilota", "in progettazione")
BLOCKS = [
    ("base normativa", "d.lgs. 33/2013 art. 9 c.1 [V]", "d.lgs. 36/2023 art. 88 c.1 [V] (bandi)",
     "d.lgs. 33/2013 artt. 5 c.3, 43, 45 [V]; del. ANAC 1310/2016 all. 1 [V]; l. 241/1990 art. 2 c.9-bis [V]; "
     "registro: LG ANAC 1309/2016 (soft law) [V]",
     "d.lgs. 24/2023 artt. 4-5 [R]; del. ANAC 311/2023 [R]; LG ANAC 1/2025 [R]; PIAO d.l. 80/2021 art. 6, "
     "PNA ANAC [R]; accessibilità l. 4/2004, AgID [R]"),
    ("unità", "ente (sezione AT)", "CIG e URL", "ente (pagina dell'accesso civico, registro)",
     "ente (pagina, canale, piattaforma, piano)"),
    ("ingressi", "home IndicePA, URL noto, URL L.190, ricerca online (da decidere)", "link del mirror ANAC",
     "radice della sezione AT, «Altri contenuti»", "home, AT «Prevenzione della corruzione», registro WhistleblowingPA"),
    ("statico L0-L1", "sì", "sì", "sì", "sì (con /api/public di GlobaLeaks)"),
    ("JavaScript L2-L3", "sì", "da fare (L2-JS)", "serve", "serve"),
    ("Chrome stealth, casa", "sì (L4, L5)", "controprova da casa", "da riusare", "da riusare"),
    ("modello linguistico", "agente L6 sui negativi", "giudice sul residuo C5/C6",
     "ufficio e potere sostitutivo sul residuo", "piano anticorruzione (PNA), canali, residuo della rubrica"),
    ("non conformità", "non indicizzabile; bloccata ai datacenter; non trovata solo dopo D7",
     "C1-bis, C1, C2/C3, link scritti male; C5/C6 sopra soglia", "ufficio e recapiti non pubblicati; registro = "
     "raccomandazione", "canale assente o inutilizzabile; informazioni non pubblicate; piano assente o incoerente [R]"),
    ("conferma", "60 min o 3 giorni + casa", "3 giorni + casa", "proposta: 2 letture a ≥ 7 giorni + campione umano",
     "proposta: 2 letture a ≥ 7 giorni, 2 origini + soglia umana"),
    ("prove", "traccia, DOM, screenshot", "traccia, WARC", "pagina con sha256, moduli",
     "WARC di pagina, canale, /api/public, policy e piano"),
    ("rischi", "WAF, iframe, segnaposto", "volumi, WAF, residuo C5", "pagine in JS, PEC del piè di pagina, nomi",
     "mai inviare segnalazioni; piattaforme condivise; nomi dei RPCT"),
    ("volumi", "23.813 enti", "790.710 URL", "10.352 enti con AT viva", "~23.000 enti; 7.550 nel registro"),
    ("cadenza", "per stato", "per stato", "mensile", "mensile; piano annuale"),
    ("KPI nel tempo", "miglioramento, tempo di correzione, persistenza", "idem per CIG e piattaforma",
     "ufficio pubblicato, registro a 6 mesi", "canale attivo, cambi di software, piano per anno, clic dalla home"),
]


def section_blocks() -> str:
    head = "<tr><th></th>" + "".join(f"<th>{e(c)}</th>" for c in BLOCKS_COLS) + "</tr>"
    st = "<tr><th>stato</th>" + "".join(f'<td><span class="plan">{e(x)}</span></td>' for x in BLOCKS_STATUS) + "</tr>"
    body = "".join("<tr><th>" + e(r[0]) + "</th>" + "".join(f"<td>{e(c)}</td>" for c in r[1:]) + "</tr>"
                   for r in BLOCKS)
    return f"""
<h2 id="blocchi">Lo stesso quadro per altre regole</h2>
<p>Imbuto, stati, tentativi, prove, ciclo e serie valgono anche per l'<b>accesso civico</b> (pilota su 200 enti) e
per il <b>whistleblowing</b> (in progettazione, definizioni riprese dal progetto Whistleblowing Monitor Italia). Oggi
sono solo definiti; lo sviluppo viene dopo la pulizia del ciclo AT e PVL. Norme: [V] verificata sulla fonte primaria,
[R] da verificare.</p>
<div class="tw"><table class="matrix">{head}{st}{body}</table></div>
<p class="muted">Whistleblowing, che cosa si verificherà: piano anticorruzione pubblicato e coerente (PIAO o PTPCT,
rubrica del PNA con il modello linguistico); software della piattaforma con versione; canali (piattaforma, email/PEC,
telefono, orale, canale esterno ANAC); accessibilità d'uso (nessun login da dipendente, anonimato, SPID/CIE) e
accessibilità web (WCAG/AgID): il perimetro lo conferma Fabio. Mai una segnalazione di prova.</p>
"""


PHASES = [
    ("F0", "analisi e questa pagina", "fatto"),
    ("F1", "ingressi mancanti dell'imbuto: URL AT noto e URL L.190; rielaborazione dei negativi", "1-2 giorni"),
    ("F2", "registro unico di tentativi e rilievi; tentativi e percorsi nella scheda ente", "4-6 giorni"),
    ("F3", "prove peritali: WARC per giorno, HAR, radice di Merkle, marca RFC 3161, custodia, replay", "4-6 giorni"),
    ("F4", "PVL L2-JS con il browser dell'imbuto", "3-4 giorni"),
    ("F5", "passaggio LLM PVL con cascata, citazioni verificate e campione umano ≥ 200 per classe", "5-7 giorni + lavoro umano"),
    ("F6", "agente L6 per i negativi AT (budget di passi, traccia di ogni passo)", "5-8 giorni"),
    ("F7", "pacchetto «perizia» scaricabile", "2-3 giorni"),
    ("F8", "pulizia per il ciclo continuo: scheduler, nomi di ciclo, eventi append-only, un solo giudizio dei client", "6-10 giorni"),
    ("F9", "ciclo continuo: rimisure dovute, transizioni, chiusure, notifiche preparate e spente", "4-6 giorni"),
    ("F10", "serie longitudinali: istantanee, aggregati, ponte fra versioni, KPI e grafici", "4-5 giorni"),
    ("F11", "accesso civico nel quadro comune (dal pilota a stati, tentativi, prove e ciclo)", "5-8 giorni, dopo F8-F10"),
    ("F12", "whistleblowing: norme archiviate, rubrica, software, canali, accessibilità, piano anticorruzione",
     "10-15 giorni, dopo F11"),
    ("F13", "stadio attivo: richiesta di accesso civico come sonda (ultima fase, non implementata)",
     "4-6 giorni per l'innesto, dopo tutto il resto e una decisione di Fabio"),
]


def section_plan() -> str:
    rows = "".join(f"<tr><td>{a}</td><td>{e(b)}</td><td>{e(c)}</td></tr>" for a, b, c in PHASES)
    return f"""
<h2 id="piano">Piano per fasi</h2>
<div class="tw"><table><tr><th>fase</th><th>contenuto</th><th>impegno</th></tr>{rows}</table></div>
<div class="note"><span class="plan">ultima fase, non implementata</span> <b>La richiesta di accesso civico come
sonda attiva.</b> Dopo tutta la misura passiva, per i soli documenti che risultano ancora mancanti in un rilievo
confermato, una richiesta di accesso civico semplice (art. 5 c.1 d.lgs. 33/2013) al posto di una segnalazione: se
l'ente indica che il documento c'era, l'errore è nostro e corregge il metodo; se lo pubblica, il caso si chiude; se
tace, la prova si rafforza. Ondate casuali con gruppo di controllo; si appoggia alla piattaforma di accesso civico del
progetto analisi-spesa-ict; nessun invio finché Fabio non scioglie la regola «nessuna comunicazione».</div>
<p><b>Da decidere (Fabio):</b> modello e budget del passaggio PVL e dell'agente AT; la ricerca online come ingresso
dell'agente; il fornitore della marca temporale RFC 3161; la pubblicazione dei pacchetti «perizia»; D7 (negativi AT
come dato o violazione); per il whistleblowing il perimetro dell'accessibilità e l'integrazione del progetto
esistente. Le notifiche agli enti restano spente: nessuna comunicazione.</p>
"""


def render(s: dict, days: int) -> str:
    k = kpis(s)
    errs = s.get("errors") or []
    b = [HEADER.format(css=CSS)]
    b.append(f"""<h1>Percorsi probatori</h1>
<p>Come il Monitor arriva a dire che una sezione «Amministrazione trasparente» (AT) o un link ai documenti di gara (PVL)
non è in regola: <b>quale percorso</b> lo ha deciso, <b>quanti tentativi</b> sono stati fatti, da quale rete, con quali
<b>prove</b>, e quando un esito diventa «confermato». Una non conformità candidata non è mai sommata a una confermata.</p>
<div class="note">Numeri veri dei lavori in corso, letti in sola lettura e aggiornati ogni ora. Le parti segnate
<span class="plan">in progettazione</span> non sono ancora attive: l'analisi completa è in
<a href="{DOC}">docs/PERCORSI-PROBATORI.md</a>. Nel progetto non c'era una pagina così: «Metodo» è il testo del
metodo, «Come verificare» dice come ripetere un controllo; questa li collega ai percorsi.</div>
<details><summary>Glossario</summary><dl class="verify">
<dt>AT</dt><dd>sezione «Amministrazione trasparente» del sito dell'ente (d.lgs. 33/2013).</dd>
<dt>PVL, CIG</dt><dd>Piattaforma per la pubblicità legale di ANAC; ogni procedura ha un codice CIG e, nell'avviso, il
link ai documenti di gara.</dd>
<dt>IndicePA</dt><dd>l'indice ufficiale delle pubbliche amministrazioni, da cui prendiamo enti e siti.</dd>
<dt>Imbuto a livelli</dt><dd>dal metodo più semplice (lettura del codice della pagina) al più costoso (browser vero,
linea residenziale, modello linguistico); ci si ferma al primo che risolve.</dd>
<dt>Datacenter, linea di casa, controprova</dt><dd>molti siti respingono i server dei datacenter ma non i cittadini:
un esito negativo si riprova da una connessione residenziale prima di dirlo confermato.</dd>
<dt>WAF, CAPTCHA</dt><dd>filtri anti-bot; non risolviamo mai un CAPTCHA.</dd>
<dt>Confermato, candidato, non decidibile</dt><dd>confermato: riprodotto secondo la regola del suo tipo; candidato:
misurato, conferma non ancora maturata; non decidibile: le regole non bastano, mai una violazione.</dd>
<dt>sha256, WARC, marca temporale</dt><dd>impronta che prova che un file non è cambiato; formato standard di
archiviazione del web; firma di un terzo che prova l'ora (RFC 3161).</dd></dl></details>
<ul class="toc"><li><a href="#imbuto-at">Imbuto AT</a></li><li><a href="#percorso-pvl">Percorso PVL</a></li>
<li><a href="#matrice">Matrice degli stati</a></li><li><a href="#kpi">KPI di uscita</a></li>
<li><a href="#peritale">Valore peritale</a></li><li><a href="#longitudinale">Andamento nel tempo</a></li>
<li><a href="#blocchi">Accesso civico e whistleblowing</a></li><li><a href="#piano">Piano per fasi</a></li></ul>""")
    b.append(section_at(s))
    b.append(section_pvl(s))
    b.append(section_matrix())
    b.append(section_kpi(s, k))
    b.append(section_evidence(s))
    b.append(section_longitudinal(s, days))
    b.append(section_blocks())
    b.append(section_plan())
    m = s.get("monitor") or {}
    cc = s.get("countercheck") or {}
    b.append(f"""<footer>Generata {e(s['generated'])} da <code>tools/build_paths_page.py</code> ·
fonti: imbuto <code>{FUNNEL_RUN}</code> (at-discovery-0.2), ricontrollo <code>recheck-2026-12</code> (at-map-0.4),
controprova <code>countercheck-2026-11</code> ({e((cc.get('first') or '')[:10])} → {e((cc.get('last') or '')[:10])}),
PVL L1 <code>{PVL_L1_RUN}</code>, PVL L2/L3 <code>2026-12-sample</code>, Monitor generato {e(m.get('generated') or '')}
{('· fonti non disponibili: ' + e(', '.join(errs))) if errs else ''} · dati CC BY 4.0 ·
<a href="{GH}">codice</a></footer></main><div id="tip" hidden></div>{JS}</body></html>""")
    return "\n".join(b)


def build(out: Path = OUT, history: bool = True) -> Path:
    s = collect()
    days = append_history(kpis(s)) if history else 0
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(render(s, days), encoding="utf-8")
    return out / "index.html"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--no-history", action="store_true", help="non scrivere la riga di kpi-history.jsonl")
    a = ap.parse_args(argv)
    p = build(a.out, history=not a.no_history)
    print(f"scritto {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
