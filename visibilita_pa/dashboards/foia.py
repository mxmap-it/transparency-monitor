"""Pagina «Accesso civico (sperimentale)» del pilota foia-pilot-0.1 (docs/FOIA-PILOT.md).

    .venv/bin/python -m visibilita_pa.dashboards.foia [--out build/foia/index.html]

Legge `lavoro/foia/foia-pilot-2026-12.sqlite`. Pubblica dal 1/12/2026 sera, anche in /public/foia/ (decisione di
Fabio di togliere la password a tutto il cruscotto, decisions/publication-2026-12-01.md): misura sperimentale, esiti
non validati e fuori dal Monitor. Esiti legali e stato del registro (soft law) sono due assi separati: il registro
non è mai una violazione.

Una pagina di sfida anti-bot (es. validate.perfdrive.com di Radware) non è la sezione AT: se la prova del pilota è
l'URL di una sfida, l'URL non si mostra (porta i cookie della sfida nella query) e l'esito diventa «non decidibile»
(`challenge_evidence`). La correzione vera va nel crawler; qui vale anche per il database del pilota già scritto.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from visibilita_pa.products.foia import rules as R  # noqa: E402

OUT = ROOT / "build" / "foia" / "index.html"
WORK = ROOT / "lavoro" / "foia"
DB = WORK / "foia-pilot-2026-12.sqlite"  # giro del pilota foia-pilot-0.1
# host e marcatori delle pagine di sfida anti-bot (WAF): mai una prova, mai un URL da pubblicare
CHALLENGE_HOSTS = ("perfdrive.com", "captcha-delivery.com", "hcaptcha.com", "recaptcha.net")
CHALLENGE_MARKERS = ("/cdn-cgi/challenge-platform", "__cf_chl", "/_Incapsula_Resource", "/.well-known/sgcaptcha")
LABEL_SHORT = {R.COMPLIANT: "conforme", R.OFFICE_MISSING: "ufficio non indicato", R.NOT_FOUND: "non trovato",
               R.NOT_DECIDABLE: "non decidibile", R.REGISTER_PRESENT: "aggiornato", R.REGISTER_MISSING: "assente",
               R.REGISTER_STALE: "fermo > 6 mesi", R.REGISTER_UNDATED: "data non leggibile"}
MISSING_LABEL = {"office": "ufficio", "contacts": "recapiti", "form_or_modalities": "modulo o modalità",
                 "substitute_power": "potere sostitutivo"}
CSS = """
:root{--bg:#fafaf8;--fg:#1a1a1a;--muted:#5b5b56;--card:#fff;--line:#e3e2dd;--accent:#1a5fb4;--warn:#8a5a00;
--warn-bg:#fbf0d9;--ok:#18794a;--bad:#a8321f;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#161614;--fg:#ececea;--muted:#a6a69e;--card:#201f1d;--line:#3a3935;
--accent:#80aef5;--warn:#e7b25a;--warn-bg:#3a2d14;--ok:#6fd39b;--bad:#f08a78;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1100px;margin:0 auto;padding:16px 16px 48px}a{color:var(--accent);overflow-wrap:anywhere}
h1{font-size:24px;margin:8px 0}h2{font-size:19px;margin:28px 0 8px;border-top:1px solid var(--line);padding-top:8px}
.pilot{background:var(--warn-bg);border:1px solid var(--line);border-left:4px solid var(--warn);border-radius:8px;padding:10px 12px;margin:10px 0}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.card .n{font-size:24px;font-weight:700}.card .l{color:var(--muted);font-size:13px}
.muted{color:var(--muted)}.small{font-size:13px}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;background:var(--card);font-size:14px}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{font-weight:600}
td.num{text-align:right;font-variant-numeric:tabular-nums}
input{font:inherit;width:100%;max-width:420px;padding:8px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--fg)}
.b{display:inline-block;border-radius:999px;padding:1px 8px;font-size:12px;border:1px solid var(--line);white-space:nowrap}
.b.foia_compliant{color:var(--ok)}.b.foia_office_missing{color:var(--bad)}
@media (max-width:700px){#rows thead{display:none}#rows,#rows tbody,#rows tr,#rows td{display:block;width:100%}
#rows tr{border:1px solid var(--line);border-radius:10px;margin:0 0 10px;padding:6px 10px}
#rows td{border:0;padding:2px 0}#rows td[data-l]::before{content:attr(data-l) ": ";color:var(--muted);font-size:12px}}
"""
JS = r"""
(function(){var D=JSON.parse(document.getElementById('data').textContent),q=document.getElementById('q'),
tb=document.querySelector('#rows tbody'),cnt=document.getElementById('count');
function esc(s){return String(s||'').replace(/[&<>"]/g,function(c){return '&#'+c.charCodeAt(0)+';'})}
function render(){var t=q.value.trim().toLowerCase();var rows=D.filter(function(r){return !t||r.s.indexOf(t)>=0});
cnt.textContent=rows.length+' enti';tb.innerHTML=rows.slice(0,300).map(function(r){return '<tr>'+
'<td data-l="Ente"><b>'+esc(r.name)+'</b><br><span class="small muted">'+esc(r.cf)+' · '+esc(r.category)+'</span></td>'+
'<td data-l="Piattaforma">'+esc(r.platform)+'</td>'+
'<td data-l="Esito"><span class="b '+esc(r.outcome)+'">'+esc(r.outcome_l)+'</span>'+(r.missing?'<br><span class="small muted">manca: '+esc(r.missing)+'</span>':'')+'</td>'+
'<td data-l="Registro (soft law)">'+esc(r.register)+(r.register_last?'<br><span class="small muted">ultima voce '+esc(r.register_last)+'</span>':'')+'</td>'+
'<td data-l="Ufficio e recapito">'+esc(r.office)+(r.contact?'<br><span class="small">'+esc(r.contact)+' <span class="muted">('+esc(r.contact_source)+')</span></span>':'')+'</td>'+
'<td data-l="Prova">'+(r.evidence?'<a href="'+esc(r.evidence)+'" rel="nofollow noopener">pagina</a><br><span class="small muted">'+esc(r.sha)+' · '+esc(r.date)+'</span>':'—')+'</td></tr>'}).join('')}
q.addEventListener('input',render);render()})();
"""


def e(x) -> str:
    return html.escape(str(x if x is not None else ""))


def load(db: Path) -> list[dict]:
    import sqlite3
    if not db.exists():
        return []
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    rows = [json.loads(d) for (d,) in c.execute("SELECT data FROM results ORDER BY entity_id")]
    c.close()
    return rows


def challenge_evidence(url: str | None) -> bool:
    """URL di una pagina di sfida anti-bot (host della sfida o marcatore nel percorso)."""
    if not url:
        return False
    host = urlsplit(url).hostname or ""
    return host.endswith(CHALLENGE_HOSTS) or any(m in url for m in CHALLENGE_MARKERS)


def drop_challenge_evidence(r: dict) -> dict:
    """Una sfida anti-bot non è una lettura della sezione AT: esito «non decidibile», nessuna prova mostrata."""
    urls = [r.get("evidence_url"), r.get("access_url"), r.get("register_url")]
    if not any(challenge_evidence(u) for u in urls):
        return r
    return {**r, "outcome": R.NOT_DECIDABLE, "missing_elements": [], "register_state": "", "facts": {},
            "evidence_url": "", "evidence_sha256": "", "evidence_date": "", "access_url": "", "register_url": "",
            "outcome_note": "challenge_evidence"}


def render(rows: list[dict], review: dict | None = None) -> str:
    rows = [drop_challenge_evidence(r) for r in rows]
    methods = ", ".join(sorted({r.get("method_version", "") for r in rows if r.get("method_version")})) or R.METHOD
    oc = Counter(r.get("outcome", "") for r in rows)
    rc = Counter(r.get("register_state", "") for r in rows if r.get("register_state"))
    plat: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        plat[r.get("platform") or "—"][r.get("outcome", "")] += 1
    cards = "".join(f'<div class="card"><div class="n">{oc.get(k, 0)}</div><div class="l">{e(R.LABELS[k])}</div></div>'
                    for k in R.OUTCOMES)
    reg = "".join(f'<div class="card"><div class="n">{rc.get(k, 0)}</div><div class="l">{e(R.LABELS[k])}</div></div>'
                  for k in R.REGISTER_STATES)
    prow = "".join(f"<tr><td>{e(p)}</td>" + "".join(f'<td class=num>{c.get(k, 0)}</td>' for k in R.OUTCOMES) +
                   f"<td class=num>{sum(c.values())}</td></tr>"
                   for p, c in sorted(plat.items(), key=lambda kv: -sum(kv[1].values())))
    data = [{"cf": r["entity_id"], "name": r.get("name", ""), "category": r.get("category", ""),
             "platform": r.get("platform", ""), "outcome": r.get("outcome", ""),
             "outcome_l": LABEL_SHORT.get(r.get("outcome", ""), r.get("outcome", "")),
             "missing": ", ".join(MISSING_LABEL.get(m, m) for m in r.get("missing_elements") or []),
             "register": LABEL_SHORT.get(r.get("register_state", ""), "—"), "register_last": r.get("register_last", ""),
             "office": (r.get("facts") or {}).get("office_name", ""), "contact": r.get("contact", ""),
             "contact_source": r.get("contact_source", ""), "evidence": r.get("evidence_url", ""),
             "sha": (r.get("evidence_sha256") or "")[:12], "date": r.get("evidence_date", "")} for r in rows]
    for d in data:
        d["s"] = " ".join(str(v) for v in d.values()).lower()
    rev = ""
    if review:
        rev = (f"<h2>Verifica a mano</h2><p>{e(review.get('summary', ''))}</p>")
    js_data = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Accesso civico (sperimentale)</title><style>{CSS}</style></head><body><main>
<p class="small muted"><a href="../index.html">visibilita-pa</a> · accesso civico</p>
<h1>Accesso civico (sperimentale)</h1>
<div class="pilot" role="note"><b>Pilota sperimentale.</b> Misura su un campione di {len(rows)} enti
(metodo <code>{e(methods)}</code>): esiti <b>non validati</b>, da verificare ente per ente (la verifica a mano in fondo
alla pagina trova errori del crawler); non è un dato del Transparency Monitor e non cambia i suoi numeri. L'ufficio
per l'accesso civico è un obbligo di pubblicazione; il registro degli accessi è una raccomandazione ANAC (soft law) e
non è mai una violazione. Una pagina di sfida anti-bot al posto della sezione AT vale «non decidibile».</div>
<h2>Esiti (obbligo di pubblicazione)</h2><div class="cards">{cards}</div>
<h2>Registro degli accessi (raccomandazione, contato a parte)</h2><div class="cards">{reg}</div>
<h2>Per piattaforma della sezione AT</h2><div class="tw"><table><tr><th>piattaforma</th>
{''.join(f'<th class=num>{e(LABEL_SHORT[k])}</th>' for k in R.OUTCOMES)}<th class=num>enti</th></tr>{prow}</table></div>
<h2>Enti</h2><p><label>Cerca per nome, CF, piattaforma, esito: <input id="q" type="search" autocomplete="off"></label>
<span id="count" class="muted small"></span></p>
<div class="tw"><table id="rows"><thead><tr><th>ente</th><th>piattaforma</th><th>esito</th><th>registro</th>
<th>ufficio e recapito</th><th>prova</th></tr></thead><tbody></tbody></table></div>
{rev}
<h2 id="metodo">Metodo</h2>
<ul>
<li><b>Fonti normative</b> (<code>normativa/FOIA-ACCESSO-CIVICO.md</code>): art. 5 c.3 d.lgs. 33/2013 (istanza «ad
altro ufficio indicato dall'amministrazione nella sezione Amministrazione trasparente»); delibera ANAC 1310/2016,
allegato 1, «Altri contenuti – Accesso civico» (uffici, modalità, recapiti, potere sostitutivo: aggiornamento
tempestivo); registro degli accessi: Linee guida ANAC 1309/2016 § 9 e circolare 2/2017 § 9, raccomandazione da
aggiornare almeno ogni sei mesi.</li>
<li><b>Partenza</b>: la sezione AT viva della mappa AT (enti aggregati come nel Monitor); link «Accesso civico» per
testo o URL, anche passando da «Altri contenuti».</li>
<li><b>Esiti</b>: conforme = ufficio e almeno un recapito (PEC o email istituzionale); ufficio non indicato = pagina
trovata senza ufficio o recapiti; non trovato = sezione AT letta ma sottosezione non trovata (può essere un limite
del crawler, es. menu in JavaScript: non è una violazione finché non si verifica); non decidibile = sezione AT non
misurabile. Gli elementi mancanti (modulo, potere sostitutivo) sono indicati a parte.</li>
<li><b>Registro</b>: link per testo o URL; formato; data più recente leggibile (HTML, PDF, xlsx, ods, csv); «fermo»
se più vecchia di sei mesi.</li>
<li><b>Recapiti</b>: solo caselle funzionali; senza recapito pubblicato si usa la PEC IPA dell'ente
(<code>contact_source=ipa_pec</code>), ma l'esito resta «ufficio non indicato».</li>
<li><b>Prove</b>: URL, sha256 e data della pagina per ogni esito. Ritmo ≥5 s per host, UA del progetto, verifica TLS
con completamento AIA.</li>
</ul>
<script type="application/json" id="data">{js_data}</script><script>{JS}</script>
</main></body></html>"""


def build(db: Path | None = None, out: Path = OUT) -> Path:
    rows = load(db or DB)
    rv = WORK / "manual-review-2026-12.json"
    review = json.loads(rv.read_text(encoding="utf-8")) if rv.exists() else None
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(rows, review), encoding="utf-8")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    print(f"scritta {build(out=a.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
