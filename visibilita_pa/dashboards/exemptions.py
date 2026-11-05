"""Analytical dashboard «exemptions» (PVL level 0, C1-bis and C1): drilldown on quantities and categories.

Self-contained static HTML (stdlib only, no CDN): data embedded from the outputs of products/pvl/exemptions.py.
Reproducible: the page shows method version, input sha256, code commit and the exact commands that rebuild it;
the same inputs always give the same page (sorted, no timestamps except the one written in summary.json).

Usage: python -m visibilita_pa.dashboards.exemptions --data lavoro/pvl-exemptions --out build/exemptions.html \
          [--commit <git sha>]
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from visibilita_pa.products.pvl.exemptions import FAMILIES  # noqa: E402

DIMS = ["outcome", "status", "family", "procedure", "amount_class", "pub_month", "entity_kind", "region"]
MEASURES = ["cigs", "awarded", "no_result"]

# UI labels (Italian, the language of the interface); keys are the English codes in the data
LABELS = {
    "dims": {"outcome": "cluster", "status": "stato dell'esenzione (proposto)", "family": "famiglia",
             "procedure": "tipo di procedura", "amount_class": "classe d'importo", "pub_month": "mese di pubblicazione",
             "entity_kind": "tipo di ente (dal nome)", "region": "regione"},
    "outcome": {"C1bis_no_pvl_notice": "C1-bis · nessun avviso PVL", "C1_no_link": "C1 · avviso senza link"},
    "status": {"exempt_verified": "esente [V]", "exempt_interpretation": "esente per nostra interpretazione [I]",
               "system_defect": "difetto di sistema (avvio PCP)", "not_decidable": "non decidibile dal mirror",
               "candidate_non_compliance": "non conformità candidata"},
    "entity_kind": {"municipality": "comune", "union_of_municipalities": "unione/comunità montana",
                    "province_metro_city": "provincia/città metropolitana", "region": "regione", "health": "sanità",
                    "school": "scuola/AFAM", "university": "università", "central_state": "Stato/amm. centrali",
                    "company": "società", "other_body": "altri enti", "unclassified": "non classificato"},
    "family": {k: f"{k.split('_')[0]} · {v[1]}" for k, v in FAMILIES.items()},
    "basis": {k: v[3] for k, v in FAMILIES.items()},
}


def load(data: Path) -> dict:
    with (data / "cube.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    dicts = {d: sorted({r[d] or "" for r in rows}) for d in DIMS}
    index = {d: {v: i for i, v in enumerate(dicts[d])} for d in DIMS}
    encoded = sorted([index[d][r[d] or ""] for d in DIMS] + [int(r[m]) for m in MEASURES] for r in rows)
    summary = json.loads((data / "summary.json").read_text(encoding="utf-8"))
    return {"dims": DIMS, "measures": MEASURES, "dict": dicts, "rows": encoded, "summary": summary, "labels": LABELS}


PAGE = r"""<title>Esenzioni PVL</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
:root{--bg:#f7f6f2;--fg:#1d1c19;--muted:#615f57;--card:#fff;--line:#e2dfd6;--accent:#1f5fa8;--chip:#eceae3;
--s-exempt_verified:#2e7d4f;--s-exempt_interpretation:#7fae8f;--s-system_defect:#8c7ab8;--s-not_decidable:#b9a36a;
--s-candidate_non_compliance:#b8432f}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#171613;--fg:#ecebe6;--muted:#a7a49a;
--card:#211f1c;--line:#3a3833;--accent:#82b4ec;--chip:#2c2a26;--s-exempt_verified:#5cbf86;--s-exempt_interpretation:#8fc3a0;
--s-system_defect:#a796d6;--s-not_decidable:#d2bd7f;--s-candidate_non_compliance:#e8775f;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#171613;--fg:#ecebe6;--muted:#a7a49a;--card:#211f1c;--line:#3a3833;--accent:#82b4ec;
--chip:#2c2a26;--s-exempt_verified:#5cbf86;--s-exempt_interpretation:#8fc3a0;--s-system_defect:#a796d6;
--s-not_decidable:#d2bd7f;--s-candidate_non_compliance:#e8775f;color-scheme:dark}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--fg);font:15px/1.5 "IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif}
.wrap{max-width:1120px;margin:0 auto;padding-block:20px 48px;padding-left:max(16px,env(safe-area-inset-left,0px));
padding-right:max(16px,env(safe-area-inset-right,0px))}
h1{font-size:24px;margin:0 0 4px;text-wrap:balance}h2{font-size:17px;margin:26px 0 8px}
.muted{color:var(--muted)}.small{font-size:13px}
.warn{border:1px dashed var(--s-candidate_non_compliance);border-radius:8px;padding:8px 12px;margin:12px 0;font-size:14px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:14px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;cursor:pointer;min-width:0}
.card .n{font-size:22px;font-weight:700;font-variant-numeric:tabular-nums}.card .l{font-size:13px;color:var(--muted)}
.card i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:middle}
.controls{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}
select,button{font:inherit;padding:4px 8px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--fg)}
.crumbs{display:flex;flex-wrap:wrap;gap:6px}
.crumb{background:var(--chip);border-radius:999px;padding:2px 10px;font-size:13px;cursor:pointer;border:0;color:var(--fg)}
.crumb::after{content:" ×";color:var(--muted)}
.tbl{overflow-x:auto}table{border-collapse:collapse;width:100%;background:var(--card);font-size:14px}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:middle}
th{font-weight:600;color:var(--muted);font-size:12.5px;letter-spacing:.03em;text-transform:uppercase}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr.row{cursor:pointer}tr.row:hover td{background:var(--chip)}
.stack{display:flex;height:12px;min-width:120px;border-radius:3px;overflow:hidden;background:var(--chip)}
.stack span{display:block;height:100%}
.months{display:flex;align-items:flex-end;gap:2px;height:110px;margin:8px 0 2px;overflow-x:auto}
.months div{flex:1 0 12px;display:flex;flex-direction:column-reverse;cursor:pointer}
.months span{display:block}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:13px;color:var(--muted)}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:middle}
code,pre{font-family:"IBM Plex Mono",ui-monospace,Consolas,monospace;font-size:12.5px}
code{overflow-wrap:anywhere}
pre{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px;overflow-x:auto}
</style>
<div class="wrap">
<h1>Esenzioni PVL: perché mancano avviso o link</h1>
<p class="muted">CIG dal 2024 senza avviso di pubblicità legale (C1-bis) o con avviso ma senza link ai documenti (C1),
divisi in famiglie, ognuna con lo stato di esenzione proposto. Clicca una riga, una scheda o un mese per filtrare;
clicca un filtro per toglierlo.</p>
<div class="warn"><b>Uso interno, non validato.</b> Gli stati di esenzione sono <b>proposte</b> in attesa di decisione
(decisions/pvl-0.2.md). Le righe [I] richiedono il parere di un giurista. Nessun nome di ente.</div>
<div class="cards" id="cards"></div>
<div class="legend" id="legend"></div>
<h2>Andamento per mese di pubblicazione</h2>
<div class="months" id="months"></div><div class="small muted" id="monthsAxis"></div>
<h2>Scomposizione</h2>
<div class="controls"><label>raggruppa per <select id="dim"></select></label>
<label>misura <select id="measure"><option value="cigs">CIG</option><option value="awarded">di cui aggiudicati</option>
<option value="no_result">di cui senza esito</option></select></label>
<div class="crumbs" id="crumbs"></div></div>
<div class="tbl"><table><thead><tr id="thead"></tr></thead><tbody id="tbody"></tbody></table></div>
<h2>Riproducibilità</h2>
<div class="small" id="repro"></div>
</div>
<script>
const D = __DATA__;
const L = D.labels, DI = Object.fromEntries(D.dims.map((d,i)=>[d,i])), MI = Object.fromEntries(D.measures.map((m,i)=>[m,D.dims.length+i]));
const STATUS_ORDER = ["exempt_verified","exempt_interpretation","system_defect","not_decidable","candidate_non_compliance"];
let filters = {}, groupBy = "family", measure = "cigs";
const fmt = n => n.toLocaleString("it-IT", {useGrouping: "always"});
const pct = (a, b) => (b ? 100 * a / b : 0).toLocaleString("it-IT", {minimumFractionDigits: 1, maximumFractionDigits: 1});
const lab = (d,v) => (L[d] && L[d][v]) || v || "(vuoto)";
const val = (r,d) => D.dict[d][r[DI[d]]];
function rows(){ return D.rows.filter(r => Object.entries(filters).every(([d,v]) => val(r,d) === v)); }
function sumBy(rs, d){ const m = new Map(); for (const r of rs){ const k = val(r,d); const s = m.get(k) || {t:0, st:{}};
  const x = r[MI[measure]]; s.t += x; const st = val(r,"status"); s.st[st] = (s.st[st]||0) + x; m.set(k,s);} return m; }
function stack(st, t){ return '<div class="stack">' + STATUS_ORDER.filter(s=>st[s]).map(s =>
  `<span style="width:${100*st[s]/t}%;background:var(--s-${s})" title="${lab("status",s)}: ${fmt(st[s])}"></span>`).join("") + "</div>"; }
function setFilter(d,v){ filters[d] = v; if (groupBy === d){ const nx = D.dims.find(x => !(x in filters)); if (nx) groupBy = nx; } render(); }
function render(){
  const rs = rows(), tot = rs.reduce((a,r)=>a+r[MI[measure]],0);
  const bys = sumBy(rs,"status");
  document.getElementById("cards").innerHTML = `<div class="card" onclick="filters={};render()"><div class="n">${fmt(tot)}</div><div class="l">totale nella selezione</div></div>` +
    STATUS_ORDER.map(s => { const x = (bys.get(s)||{t:0}).t; return `<div class="card" onclick='setFilter("status","${s}")'><div class="n">${fmt(x)}</div>
    <div class="l"><i style="background:var(--s-${s})"></i>${lab("status",s)} · ${pct(x,tot)}%</div></div>`; }).join("");
  document.getElementById("legend").innerHTML = STATUS_ORDER.map(s => `<span><i style="background:var(--s-${s})"></i>${lab("status",s)}</span>`).join("");
  const bm = sumBy(rs,"pub_month"), months = [...bm.keys()].sort(), mx = Math.max(1,...[...bm.values()].map(x=>x.t));
  document.getElementById("months").innerHTML = months.map(m => { const s = bm.get(m); return `<div title="${m}: ${fmt(s.t)}" onclick='setFilter("pub_month","${m}")'>` +
    STATUS_ORDER.filter(k=>s.st[k]).map(k => `<span style="height:${100*s.st[k]/mx}px;background:var(--s-${k})"></span>`).join("") + "</div>"; }).join("");
  document.getElementById("monthsAxis").textContent = months.length ? `${months[0]} … ${months[months.length-1]} (${months.length} mesi)` : "";
  const sel = document.getElementById("dim");
  sel.innerHTML = D.dims.filter(d => !(d in filters)).map(d => `<option value="${d}" ${d===groupBy?"selected":""}>${L.dims[d]}</option>`).join("");
  document.getElementById("crumbs").innerHTML = Object.entries(filters).map(([d,v]) =>
    `<button class="crumb" onclick='delete filters["${d}"];render()'>${L.dims[d]}: ${lab(d,v)}</button>`).join("");
  const g = sumBy(rs, groupBy), keys = [...g.keys()].sort((a,b) => groupBy==="pub_month" ? a.localeCompare(b) : g.get(b).t - g.get(a).t);
  const basis = groupBy === "family";
  document.getElementById("thead").innerHTML = `<th>${L.dims[groupBy]}</th>${basis?"<th>ipotesi</th>":""}<th class="num">${document.getElementById("measure").selectedOptions[0].text}</th><th class="num">%</th><th>composizione per stato</th>`;
  document.getElementById("tbody").innerHTML = keys.map(k => { const s = g.get(k); return `<tr class="row" onclick='setFilter("${groupBy}",${JSON.stringify(k)})'>
    <td>${lab(groupBy,k)}</td>${basis?`<td class="small muted">${L.basis[k]||""}</td>`:""}<td class="num">${fmt(s.t)}</td><td class="num">${pct(s.t,tot)}</td><td>${stack(s.st,s.t)}</td></tr>`; }).join("");
}
document.getElementById("dim").onchange = e => { groupBy = e.target.value; render(); };
document.getElementById("measure").onchange = e => { measure = e.target.value; render(); };
const S = D.summary;
document.getElementById("repro").innerHTML = `<p>Metodo <code>${S.method_version}</code> · schema <code>${S.schema}</code> ·
 codice <code>__COMMIT__</code> · ${fmt(D.rows.length)} celle del cubo.<br>
 Ingresso livello 0: <code>${S.inputs.level0.sha256}</code> · file CIG: ${S.inputs.cig_files} · avvisi PVL: ${fmt(S.inputs.pvl.bytes)} byte.<br>
 Totali: C1-bis ${fmt(S.totals.C1bis_no_pvl_notice)}, C1 ${fmt(S.totals.C1_no_link)}; CIG senza famiglia: ${S.unassigned}.</p>
 <pre>.venv/bin/python -m visibilita_pa.products.pvl.level0
.venv/bin/python -m visibilita_pa.products.pvl.exemptions
.venv/bin/python -m visibilita_pa.dashboards.exemptions --data lavoro/pvl-exemptions --out build/exemptions.html --commit __COMMIT__</pre>
 <p class="muted">Stessi ingressi e stesso commit producono la stessa pagina: le famiglie e i loro stati sono nel codice
 (<code>visibilita_pa/products/pvl/exemptions.py</code>, tabella FAMILIES), le query eseguite in <code>queries.sql</code>.</p>`;
render();
</script>
"""


def build(data: Path, out: Path, commit: str) -> Path:
    d = load(data)
    blob = json.dumps(d, ensure_ascii=False, separators=(",", ":"), sort_keys=True).replace("</", "<\\/")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(PAGE.replace("__DATA__", blob).replace("__COMMIT__", html.escape(commit)), encoding="utf-8")
    return out


def main(argv=None) -> int:
    root = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=root / "lavoro" / "pvl-exemptions")
    ap.add_argument("--out", type=Path, default=root / "build" / "exemptions.html")
    ap.add_argument("--commit", default="unknown")
    a = ap.parse_args(argv)
    print(build(a.data, a.out, a.commit))
    return 0


if __name__ == "__main__":
    sys.exit(main())
