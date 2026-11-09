"""Generatore del sito statico delle dashboard (ROADMAP R1.2-R1.3). Solo libreria standard.

Uso: python -m visibilita_pa.dashboards.build [run.json] [dest]
Default: build/dummy/run.json -> build/site/. Con dati dummy ogni pagina porta il banner di revisione.
Le pagine sono quelle della SPECIFICA §2: panoramica, ente, RUP (bozza non pubblica), piattaforma/hoster,
violazione, cambiamenti, articoli, metodo.
"""
from __future__ import annotations

import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

CSS = """
:root{--bg:#fafaf8;--fg:#1a1a1a;--muted:#5b5b56;--card:#fff;--line:#e3e2dd;--accent:#1a5fb4;
--ok:#1a7a3c;--warn:#b26a00;--bad:#b3261e;--chip:#eef1f6}
@media (prefers-color-scheme: dark){:root{--bg:#161614;--fg:#ececea;--muted:#a6a69e;--card:#201f1d;
--line:#3a3934;--accent:#7cb2ec;--ok:#59c27c;--warn:#e2a14a;--bad:#ef7b74;--chip:#2a2e36}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1060px;margin:0 auto;padding:0 16px 48px}
header{border-bottom:1px solid var(--line);margin-bottom:20px}
header .in{max-width:1060px;margin:0 auto;padding:14px 16px}
header b{font-size:18px}nav a{margin-right:14px;color:var(--accent);text-decoration:none;white-space:nowrap}
nav{margin-top:6px;display:flex;flex-wrap:wrap;gap:2px 0}
.dummy{background:#8a2be21a;border:1px dashed #8a2be2;color:inherit;padding:8px 12px;border-radius:8px;margin:14px 0;font-size:14px}
h1{font-size:26px;margin:18px 0 6px}h2{font-size:20px;margin:26px 0 8px}h3{font-size:16px;margin:18px 0 6px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:16px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.card .n{font-size:26px;font-weight:700}.card .l{color:var(--muted);font-size:13px}
table{border-collapse:collapse;width:100%;margin:10px 0;background:var(--card);font-size:14.5px}
th,td{border:1px solid var(--line);padding:6px 9px;text-align:left;vertical-align:top}
th{background:var(--chip)}td.num,th.num{text-align:right}
.chip{display:inline-block;padding:1px 9px;border-radius:999px;font-size:13px;background:var(--chip)}
.ok{color:var(--ok)}.warn{color:var(--warn)}.bad{color:var(--bad)}
.muted{color:var(--muted)}a{color:var(--accent)}
.bar{display:flex;height:14px;border-radius:7px;overflow:hidden;border:1px solid var(--line);margin:6px 0}
.bar div{height:100%}
.spark{display:flex;gap:2px;align-items:flex-end;height:34px}.spark i{width:9px;background:var(--accent);opacity:.75;border-radius:2px 2px 0 0}
blockquote{border-left:3px solid var(--accent);margin:10px 0;padding:4px 12px;color:var(--muted);background:var(--card)}
footer{margin-top:40px;color:var(--muted);font-size:13px;border-top:1px solid var(--line);padding-top:12px}
.cf{display:inline-block;padding:1px 9px;border-radius:999px;font-size:12.5px;border:1px solid var(--line)}
.cf-confirmed{background:color-mix(in srgb,var(--ok) 14%,transparent);color:var(--ok)}
.cf-measured{background:color-mix(in srgb,var(--accent) 14%,transparent);color:var(--accent)}
.cf-candidate{background:color-mix(in srgb,var(--warn) 16%,transparent);color:var(--warn)}
.cf-unknown{background:var(--chip);color:var(--muted)}
.legend{display:flex;flex-wrap:wrap;gap:8px 16px;font-size:13px;color:var(--muted);margin:6px 0}
.legend i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.duo{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;align-items:start}
.note{font-size:13.5px;color:var(--muted);background:var(--card);border:1px solid var(--line);
border-radius:8px;padding:8px 12px;margin:10px 0}
"""

# confidence-0.1 (decisions/confidence-0.1.md): etichette e colori dei livelli derivati
CF_LEVELS = ("confirmed", "measured", "candidate", "unknown")
CF_LABEL = {"confirmed": "confermato", "measured": "misurato", "candidate": "candidato", "unknown": "ignoto"}
CF_COLOR = {"confirmed": "var(--ok)", "measured": "var(--accent)", "candidate": "var(--warn)",
            "unknown": "var(--muted)"}
CF_DESC = {"confirmed": "riprodotto secondo la regola del suo tipo, prove archiviate — unico livello pubblicabile",
           "measured": "una misura diretta completa, conferma non ancora maturata",
           "candidate": "indizio indiretto: una sola origine, inferenza, LLM, fonte non probativa",
           "unknown": "non decidibile coi mezzi attuali — da approfondire"}
# costo stimato per salire di livello (vista «approfondimento»)
CF_UPGRADE = {"measured": "rimisura nei giorni successivi (già in coda automatica)",
              "candidate": "controprova da seconda origine (tunnel residenziale) o verifica umana del singolo caso",
              "unknown": "decisione di metodo o approfondimento manuale"}

NAV = [("index.html", "Panoramica"), ("enti/index.html", "Enti"), ("piattaforme.html", "Piattaforme"),
       ("violazioni.html", "Violazioni"), ("cambiamenti.html", "Cambiamenti"), ("articoli.html", "Articoli"),
       ("approfondimento.html", "Approfondimento"), ("metodo.html", "Metodo"), ("rup.html", "RUP")]

STATUS_CLS = {"pienamente accessibile e indicizzabile": "ok", "accessibile ma non indicizzabile": "warn",
              "accessibile solo a browser": "warn", "bloccato dal datacenter": "warn",
              "sezione introvabile dalla home": "bad", "sezione assente o irraggiungibile": "bad",
              "fonti discordanti": "warn"}


def e(x) -> str:
    return html.escape(str(x))


def page(dest: Path, rel: str, title: str, body: str, run: dict):
    up = "../" * rel.count("/")
    nav = "".join(f'<a href="{up}{h}">{t}</a>' for h, t in NAV)
    dummy = ('<div class="dummy">⚠ <b>DATI FINTI (dummy)</b> generati per la revisione del disegno con Fabio '
             '(ROADMAP R1.4): distribuzioni prese dal pilota, nomi e numeri inventati.</div>') if run.get("dummy") else ""
    doc = f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{e(title)} — Transparency Monitor</title><style>{CSS}</style></head><body>
<header><div class="in"><b>Transparency Monitor</b> <span class="muted">· osservatorio PVL e Amministrazione trasparente</span>
<nav>{nav}</nav></div></header><main>{dummy}{body}
<footer>Run <b>{e(run['run_id'])}</b> · metodo <b>{e(run['method_version'])}</b> · dati CC BY 4.0 ·
feed di riferimento: <a href="https://github.com/mxmap-it/transparency-monitor">transparency-monitor</a> ·
ogni numero è rigenerabile dal run e dal metodo versionato (<a href="{up}metodo.html">Metodo</a>).</footer>
</main></body></html>"""
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(doc, encoding="utf-8")


def chip(status: str) -> str:
    return f'<span class="chip {STATUS_CLS.get(status, "")}">{e(status)}</span>'


def spark(vals) -> str:
    mx = max(vals) or 1
    return '<div class="spark">' + "".join(f'<i style="height:{max(6, round(30 * v / mx))}px" title="{v}"></i>' for v in vals) + "</div>"


def bar(parts) -> str:  # [(n, colore)]
    tot = sum(n for n, _ in parts) or 1
    return '<div class="bar">' + "".join(f'<div style="width:{100 * n / tot:.1f}%;background:{c}" title="{n}"></div>'
                                         for n, c in parts if n) + "</div>"


def cfchip(lv: str) -> str:
    return f'<span class="cf cf-{e(lv)}" title="{e(CF_DESC[lv])}">{e(CF_LABEL[lv])}</span>'


def cfbar(t: dict) -> str:
    """Barra impilata dei quattro livelli da un tally {level: n}."""
    return bar([(t.get(lv, 0), CF_COLOR[lv]) for lv in CF_LEVELS])


def cflegend() -> str:
    return ('<div class="legend">' +
            "".join(f'<span><i style="background:{CF_COLOR[lv]}"></i>{e(CF_LABEL[lv])}</span>'
                    for lv in CF_LEVELS) + "</div>")


def donut(t: dict, label: str) -> str:
    """Ciambella SVG dei livelli di confidenza (solo stdlib, nessuna libreria)."""
    import math
    tot = sum(t.get(lv, 0) for lv in CF_LEVELS) or 1
    r, cx, cy, sw = 54, 70, 70, 22
    circ = 2 * math.pi * r
    off, segs = 0.0, []
    for lv in CF_LEVELS:
        n = t.get(lv, 0)
        if not n:
            continue
        frac = n / tot
        segs.append(f'<circle r="{r}" cx="{cx}" cy="{cy}" fill="none" stroke="{CF_COLOR[lv]}" '
                    f'stroke-width="{sw}" stroke-dasharray="{frac * circ:.2f} {circ:.2f}" '
                    f'stroke-dashoffset="{-off * circ:.2f}" transform="rotate(-90 {cx} {cy})">'
                    f'<title>{e(CF_LABEL[lv])}: {n}</title></circle>')
        off += frac
    pct = 100 * t.get("confirmed", 0) / tot
    return (f'<svg viewBox="0 0 140 140" width="140" height="140" role="img" aria-label="{e(label)}">' +
            "".join(segs) +
            f'<text x="{cx}" y="{cy - 2}" text-anchor="middle" font-size="22" font-weight="700" '
            f'fill="currentColor">{pct:.0f}%</text>'
            f'<text x="{cx}" y="{cy + 16}" text-anchor="middle" font-size="10" fill="var(--muted)">confermato</text></svg>')


def cf_at_tally(ents) -> dict:
    from collections import Counter as _C
    c = _C(x["confidence"]["at"] for x in ents)
    return {lv: c.get(lv, 0) for lv in CF_LEVELS}


def cf_pvl_tally(ents) -> dict:
    return {lv: sum(x["confidence"]["pvl"].get(lv, 0) for x in ents) for lv in CF_LEVELS}


def build_index(run, dest):
    ents = run["entities"]
    st = Counter(x["at"]["status"] for x in ents)
    ok = st.get("pienamente accessibile e indicizzabile", 0)
    cig = sum(x["pvl"]["cigs"] for x in ents)
    bad = sum(x["pvl"]["c1_missing"] + x["pvl"]["unreachable"] + x["pvl"]["generic"] for x in ents)
    cards = [(len(ents), "enti monitorati"), (cig, "CIG con avviso PVL"), (bad, "CIG con violazione PVL"),
             (len(ents) - ok, "enti con sezione AT non in regola"),
             (sum(len(x["notices"]) for x in ents), "PEC preparate nel ciclo")]
    body = "<h1>Panoramica nazionale</h1>"
    body += '<div class="cards">' + "".join(f'<div class="card"><div class="n">{n}</div><div class="l">{e(l)}</div></div>'
                                            for n, l in cards) + "</div>"
    # --- qualità del dato (confidence-0.1): il denominatore resta onesto --------------------------
    at_t, pvl_t = cf_at_tally(ents), cf_pvl_tally(ents)
    excl = sum(at_t[lv] for lv in ("measured", "candidate", "unknown"))
    body += "<h2>Qualità del dato (scala di confidenza)</h2>"
    body += (f'<div class="note">Ogni numero di questa vista pubblica conta solo esiti '
             f'{cfchip("confirmed")}; sono esclusi <b>{excl}</b> enti con esito non ancora confermato '
             f'(<a href="approfondimento.html">coda di approfondimento</a>). '
             f'Scala: <b>{e(run.get("confidence_version", "confidence-0.1"))}</b>, livello derivato dai '
             f'campi misurati, mai assegnato a mano.</div>')
    body += '<div class="duo">'
    body += ('<div class="card"><h3 style="margin-top:0">Sezioni AT per livello</h3>' + donut(at_t, "AT") +
             cfbar(at_t) + "".join(f'<div>{cfchip(lv)} <b>{at_t[lv]}</b> enti</div>' for lv in CF_LEVELS) + "</div>")
    body += ('<div class="card"><h3 style="margin-top:0">Violazioni PVL per livello</h3>' + donut(pvl_t, "PVL") +
             cfbar(pvl_t) + "".join(f'<div>{cfchip(lv)} <b>{pvl_t[lv]}</b> CIG</div>' for lv in CF_LEVELS) + "</div>")
    body += "</div>" + cflegend()
    body += "<h2>Stato delle sezioni «Amministrazione trasparente»</h2>"
    body += bar([(st.get(s, 0), {"ok": "var(--ok)", "warn": "var(--warn)", "bad": "var(--bad)"}[c])
                 for s, c in STATUS_CLS.items()])
    body += "<table><tr><th>stato (tassonomia §5.4)</th><th class=num>enti</th><th class=num>%</th></tr>"
    for s, n in st.most_common():
        body += f"<tr><td>{chip(s)}</td><td class=num>{n}</td><td class=num>{100 * n / len(ents):.0f}%</td></tr>"
    body += "</table><h2>Violazioni per classe (con trend)</h2><table><tr><th>classe</th><th>norma</th><th class=num>casi</th><th>trend 5 mesi</th></tr>"
    for cls, v in run["violations"].items():
        body += (f'<tr><td><a href="violazioni.html#{e(slug(cls))}">{e(cls)}</a></td><td class=muted>{e(v["norm"])}</td>'
                 f"<td class=num>{v['count']}</td><td>{spark(v['trend'])}</td></tr>")
    body += "</table><h2>Per regione</h2><table><tr><th>regione</th><th class=num>enti</th><th class=num>non in regola (AT)</th><th>confidenza (AT)</th></tr>"
    reg = Counter(x["region"] for x in ents)
    regbad = Counter(x["region"] for x in ents if x["at"]["status"] != "pienamente accessibile e indicizzabile")
    for r0, n in reg.most_common():
        body += (f"<tr><td>{e(r0)}</td><td class=num>{n}</td><td class=num>{regbad.get(r0, 0)}</td>"
                 f"<td>{cfbar(cf_at_tally([x for x in ents if x['region'] == r0]))}</td></tr>")
    body += "</table>" + cflegend()
    body += "<h2>Per categoria</h2><table><tr><th>categoria</th><th class=num>enti</th><th class=num>non in regola (AT)</th><th class=num>violazioni PVL</th><th>confidenza (AT)</th></tr>"
    for cat in sorted({x["category"] for x in ents}):
        grp = [x for x in ents if x["category"] == cat]
        gbad = sum(1 for x in grp if x["at"]["status"] != "pienamente accessibile e indicizzabile")
        gviol = sum(x["pvl"]["c1_missing"] + x["pvl"]["unreachable"] + x["pvl"]["generic"] for x in grp)
        body += (f"<tr><td>{e(cat)}</td><td class=num>{len(grp)}</td><td class=num>{gbad}</td>"
                 f"<td class=num>{gviol}</td><td>{cfbar(cf_at_tally(grp))}</td></tr>")
    body += "</table>" + cflegend()
    page(dest, "index.html", "Panoramica", body, run)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def build_entities(run, dest):
    ents = run["entities"]
    rows = "".join(
        f'<tr><td><a href="{e(x["entity_id"])}.html">{e(x["name"])}</a></td><td>{e(x["category"])}</td>'
        f'<td>{e(x["region"])}</td><td>{chip(x["at"]["status"])}</td><td>{cfchip(x["confidence"]["at"])}</td>'
        f'<td class=num>{x["pvl"]["cigs"]}</td><td class=num>{x["pvl"]["c1_missing"] + x["pvl"]["unreachable"] + x["pvl"]["generic"]}</td></tr>'
        for x in sorted(ents, key=lambda x: x["name"]))
    page(dest, "enti/index.html", "Enti",
         "<h1>Enti</h1><table><tr><th>ente</th><th>categoria</th><th>regione</th><th>stato AT</th>"
         "<th>confidenza</th><th class=num>CIG</th><th class=num>CIG con violazioni</th></tr>" + rows + "</table>", run)
    for x in ents:
        p = x["pvl"]
        b = f"<h1>{e(x['name'])}</h1><p class=muted>{e(x['category'])} · {e(x['region'])} · CF {e(x['entity_id'])} · piattaforma: {e(x['platform'])}</p>"
        cfx = x["confidence"]
        b += f"<h2>Amministrazione trasparente {chip(x['at']['status'])} {cfchip(cfx['at'])}</h2>"
        sig = cfx.get("at_signals") or {}
        if sig:
            b += ('<p class=muted>Perché questo livello: ' +
                  ", ".join(f"<code>{e(k)}={e(v)}</code>" for k, v in sig.items() if v not in ("", None)) +
                  f' → <b>{e(CF_LABEL[cfx["at"]])}</b> ({e(CF_DESC[cfx["at"]])}).</p>')
        b += ("<table><tr><th>risorsa</th><th>host</th><th>relazione</th><th>scoperta via</th><th>esito</th></tr>" +
              "".join(f"<tr><td>{e(r['kind'])}</td><td><code>{e(r['host'])}</code></td><td>{e(r.get('relation', ''))}</td>"
                      f"<td>{e(r.get('discovered_via', ''))}</td><td>{e(r.get('outcome', ''))}</td></tr>"
                      for r in x["at"]["resources"]) + "</table>")
        b += (f"<p>Ricerca interna: <b>{e(x['at']['search'])}</b> · vie ANAC/home: <b>{e(x['at']['paths_agree'])}</b> · "
              'ogni esito linka le sue prove (sha256, tracce) <span class=muted>[nel run vero]</span></p>')
        b += "<h2>PVL</h2><div class=cards>"
        for n, l in [(p["cigs"], "CIG dal 2024"), (p["c1_missing"], "senza link (C1)"),
                     (p["unreachable"], "link irraggiungibile (C3)"), (p["generic"], "link generico (C5)"), (p["ok"], "in regola")]:
            b += f'<div class="card"><div class="n">{n}</div><div class="l">{e(l)}</div></div>'
        b += "</div>"
        if any(cfx["pvl"].values()):
            b += ("<p>Confidenza delle violazioni PVL:</p>" + cfbar(cfx["pvl"]) + cflegend() +
                  '<p class=muted>Verso l\'ente (PEC, pagina pubblica) contano solo i CIG '
                  f'{cfchip("confirmed")}: {cfx["pvl"]["confirmed"]} su '
                  f'{sum(cfx["pvl"].values())}.</p>')
        if x["rup"]:
            b += ("<h3>RUP (vista non pubblica: nome e iniziale)</h3><table><tr><th>RUP</th><th class=num>CIG</th><th class=num>violazioni</th></tr>" +
                  "".join(f"<tr><td>{e(r['display'])}</td><td class=num>{r['cigs']}</td><td class=num>{r['violations']}</td></tr>" for r in x["rup"]) + "</table>")
        b += "<h2>Storico e cambiamenti</h2><table><tr><th>mese</th><th>stato AT</th><th class=num>violazioni PVL</th></tr>"
        for h in x["history"]:
            b += f"<tr><td>{e(h['month'])}</td><td>{chip(h['at_status'])}</td><td class=num>{h['pvl_violations']}</td></tr>"
        b += f"<tr><td><b>{e(run['run_id'][:7])}</b></td><td>{chip(x['at']['status'])}</td><td class=num>{p['c1_missing'] + p['unreachable'] + p['generic']}</td></tr></table>"
        b += "<h2>Notifiche</h2>"
        if x["notices"]:
            b += ("<table><tr><th>ciclo</th><th>tipo</th><th>inviata</th><th>esito</th></tr>" +
                  "".join(f"<tr><td>{e(n['cycle'])}</td><td>{e(n['kind'].upper())}</td><td>{e(n['sent'])}</td><td>{e(n['result'])}</td></tr>"
                          for n in x["notices"]) + "</table><p class=muted>Se al prossimo ciclo nulla cambia, la ri-notifica cita la precedente (SPECIFICA §6).</p>")
        else:
            b += "<p class=muted>Nessuna notifica in questo ciclo.</p>"
        page(dest, f"enti/{x['entity_id']}.html", x["name"], b, run)


def build_platforms(run, dest):
    b = ("<h1>Piattaforme e hoster</h1><p>Dove un gestore ospita molti enti, una sola correzione "
         "(robots.txt, WAF, limiti per IP, modello di URL) sistema tutti i suoi enti in un colpo solo.</p>"
         "<table><tr><th>piattaforma / hoster</th><th class=num>enti</th><th class=num>bloccati</th>"
         "<th>confidenza (AT)</th><th class=num>da approfondire</th><th>nota</th></tr>")
    ents = run["entities"]
    for n, p in sorted(run["platforms"].items(), key=lambda kv: -kv[1]["blocked"]):
        grp = [x for x in ents if x["platform"] == n]
        t = cf_at_tally(grp)
        b += (f"<tr><td>{e(n)}</td><td class=num>{p['entities']}</td><td class=num class=bad>{p['blocked']}</td>"
              f"<td>{cfbar(t)}</td><td class=num>{t['candidate'] + t['unknown']}</td>"
              f"<td class=muted>{e(p['fixable_note'])}</td></tr>")
    b += "</table>" + cflegend()
    b += ('<p class=muted>«Da approfondire» = enti con esito candidato o ignoto sulla piattaforma: dove il '
          'gestore è lo stesso, spesso anche la controprova è una sola per tutti.</p>')
    page(dest, "piattaforme.html", "Piattaforme", b, run)


def build_violations(run, dest):
    b = "<h1>Violazioni</h1><p>Una pagina per classe: definizione, norma, come si misura, enti coinvolti, trend.</p>"
    t = cf_pvl_tally(run["entities"])
    b += ('<div class="note">Confidenza complessiva delle violazioni PVL: ' + cfbar(t) +
          " ".join(f'{cfchip(lv)} <b>{t[lv]}</b>' for lv in CF_LEVELS) +
          ' — i conteggi qui sotto includono tutti i livelli; verso gli enti contano solo i confermati.</div>')
    for cls, v in run["violations"].items():
        b += f'<h2 id="{e(slug(cls))}">{e(cls)}</h2><p><b>Norma:</b> {e(v["norm"])} · <b>prodotto:</b> {e(v["product"].upper())} · <b>casi:</b> {v["count"]}</p>'
        b += spark(v["trend"])
        b += ('<p class=muted>Come si misura: v. la pagina <a href="metodo.html">Metodo</a> (versione '
              f'{e(run["method_version"])}); ogni caso elenca le prove (sha256, tracce, origine, client, date) '
              "e la persistenza (≥ 3 misure in giorni diversi). [Elenco degli enti coinvolti nel run vero]</p>")
    page(dest, "violazioni.html", "Violazioni", b, run)


def build_changes(run, dest):
    b = ("<h1>Registro dei cambiamenti</h1><p>Il diff di ogni run rispetto al precedente "
         "(<code>changes/</code> nel repo dati): che cosa è migliorato, che cosa è peggiorato.</p>"
         "<table><tr><th>mese</th><th>ente</th><th>cambiamento</th><th>direzione</th></tr>")
    for c in run["changes"]:
        cl = "ok" if c["direction"] == "migliorato" else "bad"
        b += (f'<tr><td>{e(c["month"])}</td><td><a href="enti/{e(c["entity_id"])}.html">{e(c["name"])}</a></td>'
              f'<td>{e(c["what"])}</td><td class="{cl}">{e(c["direction"])}</td></tr>')
    b += "</table>"
    page(dest, "cambiamenti.html", "Cambiamenti", b, run)


def build_articles(run, dest):
    b = "<h1>Articoli</h1><p>Analisi generate dal software a ogni run; ogni numero linka la misura. Pubblicati solo dopo revisione.</p>"
    for a in run["articles"]:
        b += f'<h2 id="{e(a["slug"])}">{e(a["title"])}</h2><p>{e(a["lead"])}</p><table>'
        ks = list(a["data"][0].keys())
        b += "<tr>" + "".join(f"<th>{e(k)}</th>" for k in ks) + "</tr>"
        for row in sorted(a["data"], key=lambda r: -list(r.values())[1]):
            b += "<tr>" + "".join(f"<td{' class=num' if isinstance(row[k], int) else ''}>{e(row[k])}</td>" for k in ks) + "</tr>"
        b += "</table>"
    page(dest, "articoli.html", "Articoli", b, run)


def md_min(text: str) -> str:
    """Conversione minima del Markdown di METODO.md (titoli, citazioni, liste, tabelle, codice inline)."""
    out, intab, inlist = [], False, False
    for ln in text.splitlines():
        s = ln.rstrip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                continue
            tag = "th" if not intab else "td"
            if not intab:
                out.append("<table>")
                intab = True
            out.append("<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in cells) + "</tr>")
            continue
        if intab:
            out.append("</table>")
            intab = False
        if s.startswith("- "):
            if not inlist:
                out.append("<ul>")
                inlist = True
            out.append(f"<li>{inline(s[2:])}</li>")
            continue
        if inlist and not s.startswith(("- ", "  ")):
            out.append("</ul>")
            inlist = False
        if s.startswith("### "):
            out.append(f"<h3>{inline(s[4:])}</h3>")
        elif s.startswith("## "):
            out.append(f"<h2>{inline(s[3:])}</h2>")
        elif s.startswith("# "):
            out.append(f"<h1>{inline(s[2:])}</h1>")
        elif s.startswith("> "):
            out.append(f"<blockquote>{inline(s[2:])}</blockquote>")
        elif s:
            out.append(f"<p>{inline(s)}</p>")
    if intab:
        out.append("</table>")
    if inlist:
        out.append("</ul>")
    return "\n".join(out)


def inline(s: str) -> str:
    s = e(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def build_insight(run, dest):
    """Pagina interna «Approfondimento»: la coda di ciò che NON è ancora confermato
    (confidence-0.1 regola 3: candidate + unknown ordinati = che cosa manca)."""
    ents = run["entities"]
    at_t, pvl_t = cf_at_tally(ents), cf_pvl_tally(ents)
    queue = [x for x in ents if x["confidence"]["at"] in ("candidate", "unknown")]
    b = ("<h1>Approfondimento (vista interna)</h1>"
         "<blockquote>Tutto ciò che ha confidenza più bassa di «confermato», con il costo stimato per salire "
         "di livello. Scala " + e(run.get("confidence_version", "confidence-0.1")) +
         ": il livello è derivato dai campi misurati, ricalcolabile su ogni run senza rimisurare.</blockquote>")
    b += '<div class="cards">'
    for lv in CF_LEVELS:
        b += (f'<div class="card"><div class="n">{at_t[lv]}</div><div class="l">enti AT {e(CF_LABEL[lv])}</div></div>')
    b += (f'<div class="card"><div class="n">{pvl_t["candidate"] + pvl_t["unknown"]}</div>'
          '<div class="l">CIG PVL da approfondire</div></div></div>')
    b += "<h2>La scala</h2><table><tr><th>livello</th><th>definizione</th><th>per salire di livello</th></tr>"
    for lv in CF_LEVELS:
        b += (f"<tr><td>{cfchip(lv)}</td><td>{e(CF_DESC[lv])}</td>"
              f"<td class=muted>{e(CF_UPGRADE.get(lv, '—'))}</td></tr>")
    b += "</table>"
    b += "<h2>Livello × esito AT</h2><table><tr><th>esito</th><th class=num>enti</th>"
    b += "".join(f"<th class=num>{e(CF_LABEL[lv])}</th>" for lv in CF_LEVELS) + "</tr>"
    for out in sorted({x["at"]["outcome"] for x in ents}):
        grp = [x for x in ents if x["at"]["outcome"] == out]
        t = cf_at_tally(grp)
        b += (f"<tr><td>{e(out)}</td><td class=num>{len(grp)}</td>" +
              "".join(f"<td class=num>{t[lv] or ''}</td>" for lv in CF_LEVELS) + "</tr>")
    b += "</table>"
    b += "<h2>Coda per piattaforma</h2><table><tr><th>piattaforma</th><th class=num>candidati</th><th class=num>ignoti</th><th>leva</th></tr>"
    for pname in sorted({x["platform"] for x in queue}):
        grp = [x for x in queue if x["platform"] == pname]
        nc = sum(1 for x in grp if x["confidence"]["at"] == "candidate")
        b += (f"<tr><td>{e(pname)}</td><td class=num>{nc}</td><td class=num>{len(grp) - nc}</td>"
              "<td class=muted>una controprova sul gestore può chiudere tutti i suoi enti</td></tr>")
    b += "</table>"
    b += ("<h2>Coda degli enti</h2><p class=muted>Ordinata per peso (violazioni PVL) dentro ogni livello: "
          "da dove conviene partire.</p>"
          "<table><tr><th>ente</th><th>piattaforma</th><th>esito AT</th><th>livello</th>"
          "<th class=num>violazioni PVL</th><th>prossimo passo</th></tr>")
    order = {"unknown": 0, "candidate": 1}
    for x in sorted(queue, key=lambda x: (order[x["confidence"]["at"]],
                                          -(x["pvl"]["c1_missing"] + x["pvl"]["unreachable"] + x["pvl"]["generic"])))[:30]:
        lv = x["confidence"]["at"]
        viol = x["pvl"]["c1_missing"] + x["pvl"]["unreachable"] + x["pvl"]["generic"]
        b += (f'<tr><td><a href="enti/{e(x["entity_id"])}.html">{e(x["name"])}</a></td>'
              f'<td class=muted>{e(x["platform"])}</td><td>{e(x["at"]["outcome"])}</td><td>{cfchip(lv)}</td>'
              f'<td class=num>{viol}</td><td class=muted>{e(CF_UPGRADE.get(lv, "—"))}</td></tr>')
    b += "</table>"
    months = run.get("months", [])
    if months:
        b += ("<h2>Andamento della coda</h2><p class=muted>Quanti enti restano sotto «confermato» a ogni "
              "ciclo: la coda deve scendere. [Serie vera nel run reale; qui andamento finto]</p>" +
              spark([max(1, len(queue) + (7 - 3 * i)) for i in range(len(months))]))
    page(dest, "approfondimento.html", "Approfondimento", b, run)


def build_method(run, dest):
    md = (ROOT / "METODO.md").read_text(encoding="utf-8")
    page(dest, "metodo.html", "Metodo", md_min(md), run)


def build_rup(run, dest):
    b = ("<h1>RUP (bozza, NON pubblica)</h1><blockquote>Vista per RUP con nome e iniziale del cognome "
         "(decisione 5/11). Resta fuori dal sito pubblico finché Fabio non decide (ANALISI A4): nel ciclo "
         "le violazioni per RUP viaggiano nella notifica all'ente, tramite l'RPCT.</blockquote>"
         "<table><tr><th>RUP</th><th>ente</th><th class=num>CIG</th><th class=num>violazioni</th></tr>")
    rups = [(r, x) for x in run["entities"] for r in x["rup"]]
    for r, x in sorted(rups, key=lambda t: -t[0]["violations"])[:40]:
        b += (f'<tr><td>{e(r["display"])}</td><td><a href="enti/{e(x["entity_id"])}.html">{e(x["name"])}</a></td>'
              f'<td class=num>{r["cigs"]}</td><td class=num>{r["violations"]}</td></tr>')
    b += "</table>"
    page(dest, "rup.html", "RUP (bozza)", b, run)


def main(argv=None):
    a = argv or sys.argv[1:]
    src = Path(a[0]) if a else ROOT / "build" / "dummy" / "run.json"
    dest = Path(a[1]) if len(a) > 1 else ROOT / "build" / "site"
    run = json.loads(src.read_text(encoding="utf-8"))
    for f in (build_index, build_entities, build_platforms, build_violations,
              build_changes, build_articles, build_insight, build_method, build_rup):
        f(run, dest)
    n = len(list(dest.rglob("*.html")))
    print(f"sito in {dest}: {n} pagine")
    return 0


if __name__ == "__main__":
    sys.exit(main())
