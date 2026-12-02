"""IndicePA arricchito: pagina pubblica statica del rilascio mensile (issue #4).

Legge data/releases/indicepa-arricchito/<ultimo>/ (manifest.json, conflicts.csv, ipa_discrepancies.csv) e scrive
build/public/indicepa-arricchito/index.html, più una copia dei file piccoli scaricabili in data/. I file grandi
restano allegati alla release GitHub. Nessun nome di persona nella pagina (docs/WEB.md): solo conteggi, codici e
denominazioni degli enti.

    .venv/bin/python tools/indicepa_enriched/build_public_page.py [--release AAAA-MM] [--out DIR]
Chiamato anche da tools/build_hub.py (build_public). Deterministico: stesso rilascio, stessi byte.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RELEASES = ROOT / "data" / "releases" / "indicepa-arricchito"
DEFAULT_OUT = ROOT / "build" / "public" / "indicepa-arricchito"
GH = "https://github.com/mxmap-it/transparency-monitor"
SMALL = ["ipa_discrepancies.csv", "cf_ipa_bridge.csv", "conflicts.csv", "conflict_rules.csv", "geo_osm.csv",
         "CHANGES.csv", "manifest.json", "schema.json", "datapackage.json", "LEGGIMI.md"]
DISC_LABEL = {
    "missing_entity": "ente che dovrebbe stare in IndicePA e non c'è",
    "site_domain_nonexistent": "sito dichiarato con dominio inesistente",
    "site_govit_expired": "sito .gov.it dichiarato e scaduto",
    "category_not_municipality": "classificato «Comune» ma non è un comune",
    "category_reclassified": "categoria diversa da quella osservata",
    "site_missing_found_elsewhere": "nessun sito in IndicePA, sito trovato da un progetto",
    "pec_missing_found_elsewhere": "nessuna PEC in IndicePA, PEC trovata da un progetto",
}
FIELD_LABEL = {"website": "sito istituzionale (host)", "at_url": "sezione AT (host)",
               "at_art9_class": "esito art. 9", "art2bis_basis": "categoria art. 2-bis",
               "parent_ipa_code": "ente padre (codice IPA)", "region": "regione"}


def e(x) -> str:
    return html.escape(str(x))


def n(x) -> str:
    return f"{x:,}".replace(",", ".")


def latest() -> Path:
    ds = sorted(p for p in RELEASES.glob("*") if (p / "manifest.json").exists())
    if not ds:
        raise SystemExit("nessun rilascio in data/releases/indicepa-arricchito/")
    return ds[-1]


CSS = """:root{--bg:#f7f7f5;--card:#fff;--fg:#1d1d1b;--mut:#6b6b66;--line:#e3e2dd;--acc:#2456c9;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#141413;--card:#1e1e1c;--fg:#ecebe6;--mut:#9d9c96;--line:#33322f;--acc:#7aa2ff;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif}
main{max-width:900px;margin:0 auto;padding:16px}a{color:var(--acc);overflow-wrap:anywhere}
h1{font-size:24px;margin:8px 0}h2{font-size:15px;margin:28px 0 8px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut)}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:10px 0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.kpi b{display:block;font-size:22px;font-variant-numeric:tabular-nums}.kpi span{color:var(--mut);font-size:13px}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}
th,td{border-bottom:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}
td.r,th.r{text-align:right;font-variant-numeric:tabular-nums}.mut{color:var(--mut);font-size:13px}
code{font-size:13px}"""


def build(release: Path | None = None, out: Path = DEFAULT_OUT) -> Path:
    rel = release or latest()
    m = json.loads((rel / "manifest.json").read_text(encoding="utf-8"))
    st, r = m["stats"], m["release"]
    tag = f"indicepa-arricchito-{r}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "data").mkdir(exist_ok=True)
    for f in SMALL:
        if (rel / f).exists():
            shutil.copyfile(rel / f, out / "data" / f)
    with open(rel / "ipa_discrepancies.csv", encoding="utf-8") as f:
        disc = list(csv.DictReader(f))
    with open(rel / "conflicts.csv", encoding="utf-8") as f:
        conf = list(csv.DictReader(f))
    ex_disc = defaultdict(list)
    for d in disc:
        if len(ex_disc[d["type"]]) < 3:
            ex_disc[d["type"]].append(d)
    by = defaultdict(dict)
    for c in conf:
        by[(c["entity_id"], c["field"])][c["project"]] = c["value"]
    pairs = defaultdict(Counter)
    for (eid, fld), v in by.items():
        if fld == "at_art9_class":
            pairs[fld][(v.get("transparency-monitor", ""), v.get("analisi-spesa-ict", ""))] += 1
    big = [f for f in m["outputs"] if f.endswith((".parquet", ".jsonl.gz")) or f in
           ("entities.csv", "values.csv.gz", "indicators.csv.gz")]

    H = [f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<link rel="icon" href="data:,"><title>IndicePA arricchito {e(r)}</title><style>{CSS}</style></head><body><main>
<p class="mut"><a href="../index.html">Transparency Monitor</a> · dati pubblici</p>
<h1>IndicePA arricchito — rilascio {e(r)}</h1>
<p>Un rilascio al mese che unisce ciò che i progetti <a href="{GH}">transparency-monitor</a>,
<a href="https://github.com/mxmap-it/analisi-spesa-ict">analisi-spesa-ict</a> e <a href="https://mxmap.it">mxmap.it</a>
sanno sugli enti pubblici in più rispetto a <a href="https://indicepa.gov.it/ipa-dati/">IndicePA</a>. Ogni valore porta
progetto, fonte, data e livello (V verificato, R dedotto, candidato); quando due progetti non concordano, il rilascio lo
dice in una tabella di conflitti con la regola che sceglie. Metodo <code>{e(m['method_version'])}</code>, schema
<code>{e(m['schema_version'])}</code>, codice al commit <a href="{GH}/commit/{e(m['code']['commit'])}"><code>{e(m['code']['commit'][:10])}</code></a>.
Licenza <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.it">CC BY-SA 4.0</a>; le coordinate OpenStreetMap
(<code>geo_osm.csv</code>) sono ODbL 1.0.</p>
<div class="kpis">
<div class="kpi"><b>{n(st['entities'])}</b><span>enti</span></div>
<div class="kpi"><b>{n(st['outside_ipa'])}</b><span>fuori IndicePA</span></div>
<div class="kpi"><b>{n(st['values'])}</b><span>valori con provenienza</span></div>
<div class="kpi"><b>{n(sum(st['ipa_discrepancies_by_type'].values()))}</b><span>discrepanze con IndicePA</span></div>
<div class="kpi"><b>{n(st['bridge_rows'])}</b><span>righe del ponte CF ↔ codice IPA</span></div>
</div>
<h2>Scaricare</h2>
<div class="card">Tutti i file, anche Parquet e JSON Lines, e le copie congelate degli ingressi
(<code>inputs.tar.gz</code>): <a href="{GH}/releases/tag/{tag}">release {e(tag)}</a>. Metodo, fonti con sha256,
licenze e limiti: <a href="data/LEGGIMI.md">LEGGIMI.md</a>. Qui: """ +
         " · ".join(f'<a href="data/{f}">{f}</a>' for f in SMALL if (rel / f).exists()) + "</div>",
         "<h2>Copertura per tema</h2><div class='tw'><table><tr><th>tema</th><th class='r'>enti con almeno un valore</th>"
         "<th class='r'>%</th></tr>"]
    for k, v in st["coverage_by_theme"].items():
        H.append(f"<tr><td>{e(k)}</td><td class='r'>{n(v)}</td><td class='r'>{100 * v / st['entities']:.1f}</td></tr>")
    H.append(f"<tr><td>10 indicatori (tabella a parte)</td><td class='r'>{n(st['indicators_entities'])}</td>"
             f"<td class='r'></td></tr></table></div>")
    H.append("<h2>Conflitti fra progetti</h2><div class='tw'><table><tr><th>campo</th><th class='r'>enti confrontabili</th>"
             "<th class='r'>in conflitto</th></tr>")
    for fld, lab in FIELD_LABEL.items():
        H.append(f"<tr><td>{e(lab)}</td><td class='r'>{n(st['comparable_entities_by_field'].get(fld, 0))}</td>"
                 f"<td class='r'>{n(st['conflicts_entities_by_field'].get(fld, 0))}</td></tr>")
    H.append("</table></div><p class='mut'>Esito art. 9, transparency-monitor contro analisi-spesa-ict (giro del 3/11): "
             + "; ".join(f"{e(a)} / {e(b)} {n(c)}" for (a, b), c in pairs["at_art9_class"].most_common(6)) +
             ". Le differenze mescolano metodo, data della misura e cambiamenti reali: sono il punto di partenza del "
             "confronto per la convergenza, non errori accertati. Regole di scelta: <a href='data/conflict_rules.csv'>"
             "conflict_rules.csv</a> (proposte).</p>")
    H.append("<h2>Discrepanze con IndicePA</h2><div class='tw'><table><tr><th>tipo</th><th class='r'>enti</th>"
             "<th>esempi</th></tr>")
    for t, c in sorted(st["ipa_discrepancies_by_type"].items(), key=lambda x: -x[1]):
        ex = "; ".join(f"{e(d['name'] or d['entity_id'])} ({e(d['ipa_code'] or d['entity_id'])})" for d in ex_disc[t])
        H.append(f"<tr><td>{e(DISC_LABEL.get(t, t))}<br><span class='mut'><code>{e(t)}</code></span></td>"
                 f"<td class='r'>{n(c)}</td><td class='mut'>{ex}</td></tr>")
    H.append("</table></div><p class='mut'>Ogni riga di <a href='data/ipa_discrepancies.csv'>ipa_discrepancies.csv</a> "
             "ha evidenza, livello, raccomandazione e metrica: è pronta come raccomandazione ad AgID, ma nessuna "
             "comunicazione parte senza l'approvazione di Fabio Pietrosanti.</p>")
    H.append("<h2>Ponte CF ↔ codice IPA</h2><div class='tw'><table><tr><th>relazione</th><th class='r'>righe</th></tr>")
    for k, v in sorted(st["bridge_by_relation"].items(), key=lambda x: -x[1]):
        H.append(f"<tr><td><code>{e(k)}</code></td><td class='r'>{n(v)}</td></tr>")
    H.append("</table></div>")
    H.append("<h2>Fonti</h2><div class='tw'><table><tr><th>ingresso</th><th>progetto</th><th>data</th><th>sha256</th></tr>")
    for i in m["inputs"]:
        H.append(f"<tr><td><a href='{e(i['url'])}'>{e(i['id'])}</a><br><span class='mut'>{e(i['description'])}</span></td>"
                 f"<td>{e(i['project'])}</td><td>{e(i['date'])}</td><td><code>{e(i['sha256'][:16])}…</code></td></tr>")
    H.append(f"""</table></div><h2>Riproduzione</h2><div class="card"><code>nice .venv/bin/python
tools/indicepa_enriched/build.py --release {e(r)} --inputs-dir DIR</code> (con <code>inputs.tar.gz</code> della release
estratto in DIR) rigenera gli stessi byte di CSV e JSON; <code>--check</code> confronta gli sha256.</div>
<p class="mut">Issue: <a href="{GH}/issues/4">transparency-monitor#4</a>. File grandi nella release: {len(big)}.</p>
</main></body></html>
""")
    page = "\n".join(H)
    (out / "index.html").write_text(page, encoding="utf-8")
    return out / "index.html"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", help="AAAA-MM (predefinito: l'ultimo)")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args()
    print(build(RELEASES / a.release if a.release else None, a.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
