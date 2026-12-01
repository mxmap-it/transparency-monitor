"""indicepa-expand: pagina pubblica «Enti che dovrebbero stare in IndicePA» (metodo indicepa-expand-extension-0.4).

Legge il run riproducibile scritto da export_extension.py (se manca lo genera) e scrive:
  build/public/indicepa-expand/index.html          pagina statica (obiettivo, metodo, norme, dashboard, download)
  build/public/indicepa-expand/data/page.json      righe compatte per la tabella della pagina
  build/public/indicepa-expand/data/<file del run> copia dei file scaricabili (CSV, JSON, manifest, README)

La base dati di lavoro (solo conteggi) resta build/indicepa-expand/index.html (build_dashboard.py). Uso:
    .venv/bin/python tools/indicepa_expand/build_public_page.py [--run DIR] [--out DIR]
Chiamato anche da tools/build_hub.py (cron orario).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "indicepa_expand"))
import export_extension as ext  # noqa: E402

DEFAULT_OUT = ROOT / "build" / "public" / "indicepa-expand"
DOWNLOADS = [("extension.csv", "CSV — enti inclusi"), ("not-included.csv", "CSV — organizzazioni non incluse"),
             ("extension.json", "JSON — inclusi e non inclusi"), ("manifest.json", "Manifest (sha256)")]
GITHUB_RUN = f"{ext.DATA_REPO}/tree/main/data/runs/{ext.RUN_ID}"
GITHUB_DOC = f"{ext.DATA_REPO}/blob/main/data/indicepa-expand.md"

CATEGORY_LABELS = {  # categoria grezza (anagrafe tributaria) -> testo leggibile
    "ENTI PUBBLICI NON ECONOMICI": "Ente pubblico non economico",
    "AMMINISTRAZIONI PUBBLICHE": "Amministrazione pubblica",
    "ENTI PUBBLICI ECONOMICI": "Ente pubblico economico",
    "SOCIETA' A RESPONSABILITA' LIMITATA": "Società a responsabilità limitata",
    "SOCIETA' PER AZIONI": "Società per azioni",
    "ALTRI ENTI ED ISTITUTI CON PERSONALITA' GIURIDICA": "Altro ente o istituto con personalità giuridica",
    "ORGANIZZAZIONI SENZA PERSONALITA', ESCLUSE LE COMUNIONI": "Organizzazione senza personalità giuridica",
    "ASSOCIAZIONI NON RICONOSCIUTE E COMITATI": "Associazione non riconosciuta o comitato",
    "ASSOCIAZIONI RICONOSCIUTE": "Associazione riconosciuta",
    "CONSORZI CON PERSONALITA' GIURIDICA": "Consorzio con personalità giuridica",
    "CONSORZI SENZA PERSONALITA' GIURIDICA": "Consorzio senza personalità giuridica",
    "FONDAZIONI": "Fondazione",
    "NATURA GIURIDICA SCONOSCIUTA": "Natura giuridica sconosciuta",
    "NON CLASSIFICATO": "Non classificato",
    "AZIENDE REGIONALI, PROVINCIALI, COMUNALI E LORO CONSORZI": "Azienda regionale, provinciale o comunale",
    "CONSORZI AI SENSI DELLA L.142/90": "Consorzio tra enti locali (L. 142/1990)",
    "ENTI OSPEDALIERI": "Ente ospedaliero",
    "COMUNE": "Comune",
    "UNIONE DI COMUNI": "Unione di comuni",
    "ISTITUTO E SCUOLA PUBBLICA DI OGNI ORDINE E GRADO": "Istituto o scuola pubblica",
    "SOCIETA' PER AZIONI,AZIENDE SPECIALI E CONSORZI DI CUI AGLI ARTT.31,113,114,115 E 116 DEL D.LGS 18 AGOSTO "
    "2000, N.267 (TESTO UNICO DELLE LEGGI SULL'ORDINAMENTO DEGLI ENTI LOCALI)":
        "S.p.A., azienda speciale o consorzio del TUEL (d.lgs. 267/2000)",
}


def category_label(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw:
        return "Non indicata"
    if raw in CATEGORY_LABELS:
        return CATEGORY_LABELS[raw]
    s = raw.lower().replace("amministarzione", "amministrazione")
    s = re.sub(r"([a-z])a'", r"\1à", s)
    s = re.sub(r"([a-z])e'", r"\1è", s).replace("dell'", "dell'")
    return s[:1].upper() + s[1:]


PAGE_COLS = ["cf", "name", "category", "region", "municipality", "province", "included", "reason",
             "other_reasons", "confidence", "in_liquidation", "website", "website_confidence", "at_section_url",
             "at_section_source", "parent_name", "autonomy"]


def page_rows(body: dict) -> list[list]:
    out = []
    for r in body["included"] + body["not_included"]:
        out.append([r["cf"], r["name"], category_label(r["category_source"]), r["region"], r["municipality"],
                    r["province"], 1 if r["included"] else 0, r["reason"], r["other_reasons"], r["confidence"],
                    1 if r["in_liquidation"] else 0, r["website"], r["website_confidence"], r["at_section_url"],
                    r["at_section_source"], r.get("parent_name", ""), r.get("autonomy", "")])
    return out


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""))


def n_it(n: int) -> str:
    return f"{n:,}".replace(",", ".")


# --- testi della pagina ---------------------------------------------------------------------------------------

REASON_TEXT = {  # spiegazione estesa di ogni motivo
    "public_control_mef": "Nel censimento MEF delle partecipazioni pubbliche 2023 almeno un'amministrazione socia "
                          "dichiara un tipo di controllo, oppure le quote dirette pubbliche superano il 50%. Le "
                          "società in controllo pubblico hanno gli obblighi di trasparenza delle PA «in quanto "
                          "compatibili» (art. 2-bis c.2 lett. b d.lgs. 33/2013) e l'IPA le censisce (art. 2 c.2 "
                          "lett. c CAD). Confermato se il sito dell'ente conferma il controllo pubblico.",
    "public_administration_category": "La categoria giuridica (anagrafe tributaria, dal registro ANAC) è «ente "
                                      "pubblico non economico», «amministrazione pubblica», comune, unione di "
                                      "comuni, scuola o ente ospedaliero: in larga parte amministrazioni dell'art. "
                                      "1 c.2 d.lgs. 165/2001, per cui l'iscrizione in IPA è obbligatoria e non c'è "
                                      "esenzione dagli obblighi di trasparenza. È un'inferenza dalla categoria: "
                                      "livello «candidato».",
    "public_economic_entity_category": "La categoria giuridica è «ente pubblico economico»: obblighi di trasparenza "
                                       "«in quanto compatibili» (art. 2-bis c.2 lett. a d.lgs. 33/2013). La base per "
                                       "l'iscrizione in IPA va verificata. Livello «candidato».",
    "listed_company": "Società quotata secondo il censimento MEF: l'art. 2-bis c.2 lett. b d.lgs. 33/2013 esclude "
                      "le quotate, e l'IPA censisce le società a controllo pubblico escluse le quotate.",
    "minority_stake": "Partecipazione pubblica senza controllo (censimento MEF): obblighi di trasparenza limitati "
                      "all'attività di pubblico interesse (art. 2-bis c.3) e nessun obbligo di iscrizione in IPA "
                      "documentato.",
    "no_public_control_evidence": "Soggetto di diritto privato (società, associazione, fondazione, consorzio, "
                                  "cooperativa…) assente dal censimento MEF: con le fonti attuali non c'è prova di "
                                  "controllo pubblico. Alcuni potrebbero rientrare nell'art. 2-bis c.2 lett. c "
                                  "(enti privati finanziati o controllati da PA): da verificare.",
    "undetermined_category": "Categoria assente, sconosciuta o non decidibile (ad esempio «altri enti con "
                             "personalità giuridica», consorzi tra enti locali, aziende speciali) e nessun dato "
                             "MEF: non si può dire se l'ente debba stare in IPA. Livello «ignoto».",
    "ceased": "Registrazione AUSA «cessata» (o stato cessato nel censimento MEF): un ente cessato non va iscritto.",
    "already_in_ipa": "Alla riconciliazione con il dump IPA risulta già presente in IndicePA.",
    "office_of_autonomous_entity": "Unità di un ente autonomo collegato a un ente IPA (Guardia costiera, Vigili "
                                   "del fuoco, Esercito, Marina, Aeronautica): gli obblighi sono dell'ente autonomo, "
                                   "indicato nella riga.",
    "office_of_ipa_entity": "Ufficio di un ente già in IndicePA (reparto, comando, questura, prefettura, ufficio "
                            "giudiziario…) che fa gare con un codice fiscale proprio. Non è un ente a sé: gli "
                            "obblighi di trasparenza sono dell'ente di appartenenza, indicato nella riga. Fonte: "
                            "dataset IndicePA delle unità organizzative che ricevono fatture elettroniche (SFE), "
                            "livello «misurato»; poche eccezioni riviste a mano sulla denominazione, livello "
                            "«candidato». Prevale su ogni altro motivo.",
}

LEGAL = [  # (riferimento, che cosa dice, fonte nel repository)
    ("d.lgs. 33/2013, art. 2-bis c.1",
     "obblighi di trasparenza pieni per le PA dell'art. 1 c.2 d.lgs. 165/2001",
     "diagnosi/indicepa-expand/OBLIGATION-CLASS-2026-11.md §1"),
    ("d.lgs. 33/2013, art. 2-bis c.2 lett. a",
     "enti pubblici economici e ordini professionali: obblighi «in quanto compatibili»",
     "OBLIGATION-CLASS-2026-11.md §1"),
    ("d.lgs. 33/2013, art. 2-bis c.2 lett. b",
     "società in controllo pubblico, escluse le quotate: obblighi «in quanto compatibili»",
     "OBLIGATION-CLASS-2026-11.md §1; decisions/perimetro-2026-11-11.md p.2"),
    ("d.lgs. 33/2013, art. 2-bis c.2 lett. c",
     "associazioni, fondazioni ed enti privati con bilancio oltre 500.000 euro finanziati in maggioranza da PA o "
     "con organi nominati da PA", "OBLIGATION-CLASS-2026-11.md §1"),
    ("d.lgs. 33/2013, art. 2-bis c.3",
     "società solo partecipate: obblighi limitati all'attività di pubblico interesse",
     "OBLIGATION-CLASS-2026-11.md §1; decisions/perimetro-2026-11-11.md p.2"),
    ("delibera ANAC 1134/2017", "criteri applicativi dell'art. 2-bis per società ed enti partecipati",
     "OBLIGATION-CLASS-2026-11.md §1"),
    ("d.lgs. 175/2016 (TUSP), art. 2 lett. b, m, n",
     "definizioni di controllo (art. 2359 c.c., anche congiunto), società a controllo pubblico, società a "
     "partecipazione pubblica", "OBLIGATION-CLASS-2026-11.md §1"),
    ("d.lgs. 82/2005 (CAD), art. 6-ter e art. 2 c.2",
     "l'IPA censisce (a) le PA dell'art. 1 c.2 d.lgs. 165/2001, iscrizione obbligatoria; (b) i gestori di "
     "pubblici servizi; (c) le società a controllo pubblico escluse le quotate",
     "OBLIGATION-CLASS-2026-11.md §1"),
    ("d.lgs. 165/2001, art. 1 c.2", "definizione delle amministrazioni pubbliche",
     "OBLIGATION-CLASS-2026-11.md §1"),
    ("L. 190/2012, art. 1 c.32; delibere ANAC 264-266/2023",
     "obbligo delle stazioni appaltanti di pubblicare i dati dei contratti: è il titolo per cui i 6.933 enti sono "
     "nel registro ANAC", "OBLIGATION-CLASS-2026-11.md §1"),
    ("D.L. 179/2012, art. 33-ter", "AUSA, anagrafe unica delle stazioni appaltanti: iscrizione obbligatoria",
     "OBLIGATION-CLASS-2026-11.md §1"),
]
TO_VERIFY = [
    "la base normativa dell'iscrizione in IPA degli enti pubblici economici (il repository documenta solo le "
    "lettere a, b, c dell'art. 2 c.2 CAD);",
    "la base dell'iscrizione in IPA degli enti non societari in controllo pubblico (fondazioni, consorzi, aziende "
    "speciali) che il censimento MEF classifica come controllati;",
    "l'applicazione dell'art. 2-bis c.2 lett. c ai soggetti privati assenti dal censimento MEF;",
    "l'uso dell'elenco ISTAT S13 come conferma della natura di PA (fonte prevista, non ancora usata);",
    "la validazione giuridica complessiva della classificazione (R2.5).",
]

CSS = """
:root{--bg:#f7f7f4;--fg:#1c1c1a;--muted:#5f5f59;--card:#fff;--line:#e2e1db;--chip:#eef0f4;--accent:#1f5bb8;
--ok:#18794a;--ok-bg:#e3f3ea;--mid:#1f5bb8;--mid-bg:#e5eefb;--warn:#8a5a00;--warn-bg:#fbf0d9;--unk:#5f5f59;
--unk-bg:#ecebe6;--bad:#a8321f;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#151514;--fg:#ebeae5;--muted:#a4a39c;
--card:#1f1f1d;--line:#363531;--chip:#2a2c31;--accent:#80aef5;--ok:#6fd39b;--ok-bg:#183326;--mid:#8db7f7;
--mid-bg:#1c2b44;--warn:#e7b25a;--warn-bg:#3a2d14;--unk:#b5b4ad;--unk-bg:#2c2b28;--bad:#f08a78;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#151514;--fg:#ebeae5;--muted:#a4a39c;--card:#1f1f1d;--line:#363531;--chip:#2a2c31;
--accent:#80aef5;--ok:#6fd39b;--ok-bg:#183326;--mid:#8db7f7;--mid-bg:#1c2b44;--warn:#e7b25a;--warn-bg:#3a2d14;
--unk:#b5b4ad;--unk-bg:#2c2b28;--bad:#f08a78;color-scheme:dark}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1180px;margin:0 auto;padding:16px 16px 56px}
a{color:var(--accent);overflow-wrap:anywhere}h1{font-size:26px;line-height:1.25;margin:12px 0 6px}
h2{font-size:20px;margin:34px 0 8px;padding-top:6px;border-top:1px solid var(--line)}h3{font-size:16px;margin:18px 0 6px}
p,li{max-width:78ch}code{overflow-wrap:anywhere;word-break:break-word}.muted{color:var(--muted)}.small{font-size:13px}
nav.toc{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:14px;margin:10px 0 4px}
.note{background:var(--warn-bg);color:var(--fg);border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:12px 0}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:14px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.card .n{font-size:26px;font-weight:700;font-variant-numeric:tabular-nums}.card .l{color:var(--muted);font-size:13px}
table.plain{border-collapse:collapse;width:100%;background:var(--card);font-size:14px;margin:8px 0}
table.plain th,table.plain td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
table.plain th{background:var(--chip);font-weight:600}table.plain td{overflow-wrap:anywhere}td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.badge{display:inline-block;border-radius:999px;padding:1px 9px;font-size:12.5px;font-weight:600;white-space:nowrap}
.c-confirmed{background:var(--ok-bg);color:var(--ok)}.c-measured{background:var(--mid-bg);color:var(--mid)}
.c-candidate{background:var(--warn-bg);color:var(--warn)}.c-unknown{background:var(--unk-bg);color:var(--unk)}
.controls{display:grid;grid-template-columns:2fr repeat(4,1fr);gap:8px;margin:12px 0}
.controls label{display:flex;flex-direction:column;font-size:12.5px;color:var(--muted);gap:3px;min-width:0}
input,select,button{font:inherit;color:var(--fg);background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 9px;min-width:0;width:100%}
button{cursor:pointer;width:auto}button:hover{border-color:var(--accent)}
.bar{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;margin:6px 0 10px;font-size:14px}
#rows{border-collapse:collapse;width:100%;background:var(--card);font-size:14px;table-layout:fixed}
#rows th,#rows td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;vertical-align:top;overflow-wrap:anywhere}
#rows th{background:var(--chip);font-weight:600;cursor:pointer;user-select:none;position:sticky;top:0}
#rows th[aria-sort=ascending]::after{content:" ▲";font-size:10px}#rows th[aria-sort=descending]::after{content:" ▼";font-size:10px}
#rows td a{font-size:13px}#rows .cf{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12.5px;color:var(--muted)}
#rows .why{font-size:13px}.why small{display:block;color:var(--muted)}
.dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px;margin:12px 0}
.dl a.btn{display:block;text-align:center;background:var(--accent);color:var(--bg);text-decoration:none;font-weight:600;border-radius:8px;padding:10px}
code,pre{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12.5px}
pre{background:var(--chip);border:1px solid var(--line);border-radius:8px;padding:10px;white-space:pre-wrap;overflow-wrap:anywhere}
.sha{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:11.5px;overflow-wrap:anywhere;color:var(--muted)}
footer{margin-top:40px;color:var(--muted);font-size:13px;border-top:1px solid var(--line);padding-top:10px}
@media (max-width:760px){
 .controls{grid-template-columns:1fr 1fr}.controls label.q{grid-column:1/-1}
 #rows thead{display:none}#rows,#rows tbody,#rows tr,#rows td{display:block;width:100%}
 #rows tr{border:1px solid var(--line);border-radius:10px;margin:0 0 10px;padding:6px 10px;background:var(--card)}
 #rows td{border:0;padding:3px 0}#rows td[data-l]::before{content:attr(data-l) ": ";color:var(--muted);font-size:12.5px}
 table.plain{font-size:13px}table.plain th,table.plain td{padding:5px 6px}
 table.stack tr:first-child{display:none}table.stack,table.stack tbody,table.stack tr,table.stack td{display:block;width:100%}
 table.stack tr{border-bottom:1px solid var(--line);padding:6px 0}table.stack td{border:0;padding:2px 6px}
 table.stack td[data-l]::before{content:attr(data-l) ": ";color:var(--muted);font-size:12px}
}
"""

JS = r"""
(function(){
const L=JSON.parse(document.getElementById('labels').textContent);
const $=s=>document.querySelector(s);
const st={rows:[],cols:{},shown:50,sort:['name',1]};
const q=$('#q'),fi=$('#f-inc'),fr=$('#f-reason'),fc=$('#f-conf'),fg=$('#f-region'),fa=$('#f-at');
const body=$('#rows tbody'),count=$('#count'),more=$('#more');
function fmt(n){return String(n).replace(/\B(?=(\d{3})+(?!\d))/g,'.')}
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function host(u){try{const x=new URL(u);return x.host.replace(/^www\./,'')+(x.pathname.length>1?'/…':'')}catch(e){return u}}
function link(u){return u?`<a href="${esc(u)}" rel="nofollow noopener" target="_blank">${esc(host(u))}</a>`:'<span class="muted">—</span>'}
function badge(c){return c?`<span class="badge c-${esc(c)}">${esc(L.confidence[c]||c)}</span>`:''}
function g(r,k){return r[st.cols[k]]}
function norm(s){return String(s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'')}
function filtered(){
  const t=norm(q.value.trim()),inc=fi.value,re=fr.value,co=fc.value,rg=fg.value,at=fa.value;
  return st.rows.filter(r=>{
    if(inc!=='all'&&String(g(r,'included'))!==inc)return false;
    if(re&&g(r,'reason')!==re&&!(g(r,'other_reasons')||'').split(';').includes(re))return false;
    if(co&&g(r,'confidence')!==co)return false;
    if(rg&&g(r,'region')!==rg)return false;
    if(at==='at_map'&&g(r,'at_section_source')!=='at_map')return false;
    if(at==='any'&&!g(r,'at_section_url'))return false;
    if(at==='none'&&g(r,'at_section_url'))return false;
    if(t&&!r._s.includes(t))return false;return true});
}
const CONF_ORDER={confirmed:0,measured:1,candidate:2,unknown:3};
function sortKey(r,k){if(k==='name'&&!g(r,'name'))return st.sort[1]>0?'\uffff':'';if(k==='confidence')return CONF_ORDER[g(r,k)]??9;if(k==='reason')return L.reason[g(r,k)]||'';
  if(k==='territory')return (g(r,'region')||'~')+' '+(g(r,'municipality')||'');return norm(g(r,k)).replace(/^[^a-z0-9]+/,'')}
function render(){
  const list=filtered();const [k,d]=st.sort;
  list.sort((a,b)=>{const x=sortKey(a,k),y=sortKey(b,k);return (x<y?-1:x>y?1:0)*d||(g(a,'cf')<g(b,'cf')?-1:1)});
  count.textContent=fmt(list.length)+(list.length===1?' ente':' enti');
  body.innerHTML=list.slice(0,st.shown).map(r=>{
    const others=(g(r,'other_reasons')||'').split(';').filter(Boolean).map(x=>L.reason[x]||x).join(', ');
    const terr=[g(r,'municipality'),g(r,'province')&&g(r,'province')!==g(r,'municipality')?'('+g(r,'province')+')':'',g(r,'region')].filter(Boolean).join(' ');
    const liq=g(r,'in_liquidation')?' <small>in liquidazione o procedura concorsuale</small>':'';
    const at=g(r,'at_section_url')?link(g(r,'at_section_url'))+`<br><small class="muted">${esc(L.at_source[g(r,'at_section_source')]||'')}</small>`:'<span class="muted">non trovata</span>';
    return `<tr><td data-l="Ente"><b>${esc(g(r,'name'))||'<span class="muted">denominazione non disponibile</span>'}</b><br><span class="cf">CF ${esc(g(r,'cf'))}</span></td>`+
    `<td data-l="Categoria">${esc(g(r,'category'))}</td><td data-l="Territorio">${esc(terr)||'<span class="muted">—</span>'}</td>`+
    `<td data-l="${g(r,'included')?'Perché in IPA':'Perché no'}" class="why">${g(r,'included')?'':'<b>Non incluso</b> · '}${esc(L.reason[g(r,'reason')]||g(r,'reason'))}${g(r,'parent_name')&&g(r,'autonomy')!=='autonomous'?` <b>${esc(g(r,'parent_name'))}</b>`:''}${g(r,'autonomy')==='autonomous'?`<small>ente autonomo collegato a ${esc(g(r,'parent_name'))}</small>`:''}<small>${esc(L.basis[g(r,'reason')]||'')}</small>${others?`<small>anche: ${esc(others)}</small>`:''}${liq}</td>`+
    `<td data-l="Livello">${badge(g(r,'confidence'))}</td>`+
    `<td data-l="Sito">${link(g(r,'website'))}${g(r,'website')?'<br>'+badge(g(r,'website_confidence')):''}</td>`+
    `<td data-l="Sezione AT">${at}</td></tr>`}).join('')||'<tr><td colspan="7">Nessun ente con questi filtri.</td></tr>';
  more.hidden=list.length<=st.shown;more.textContent='Mostra altri '+Math.min(100,list.length-st.shown)+' (di '+fmt(list.length)+')';
  document.querySelectorAll('#rows th[data-k]').forEach(th=>th.setAttribute('aria-sort',th.dataset.k===k?(d>0?'ascending':'descending'):'none'));
}
function reset(){st.shown=50;render()}
[q,fi,fr,fc,fg,fa].forEach(el=>el.addEventListener(el===q?'input':'change',reset));
$('#sort').addEventListener('change',e=>{const [k,d]=e.target.value.split(':');st.sort=[k,+d];reset()});
document.querySelectorAll('#rows th[data-k]').forEach(th=>th.addEventListener('click',()=>{
  const k=th.dataset.k;st.sort=[k,st.sort[0]===k?-st.sort[1]:1];reset()}));
more.addEventListener('click',()=>{st.shown+=100;render()});
document.querySelectorAll('[data-filter-reason]').forEach(a=>a.addEventListener('click',e=>{
  e.preventDefault();const r=a.dataset.filterReason;fi.value=a.dataset.inc;fr.value=r;fc.value='';q.value='';
  $('#dashboard').scrollIntoView();reset()}));
fetch('data/page.json').then(r=>{if(!r.ok)throw new Error(r.status);return r.json()}).then(d=>{
  d.cols.forEach((c,i)=>st.cols[c]=i);
  st.rows=d.rows.map(r=>{r._s=norm([r[st.cols.cf],r[st.cols.name],r[st.cols.municipality],r[st.cols.category],r[st.cols.website],r[st.cols.parent_name]].join(' '));return r});
  [...new Set(st.rows.map(r=>g(r,'region')).filter(Boolean))].sort().forEach(v=>fg.add(new Option(v,v)));
  $('#loading').hidden=true;render()}).catch(e=>{$('#loading').textContent='Dati non disponibili ('+e.message+').'});
})();
"""


def build(run_dir: Path = ext.DEFAULT_OUT, out: Path = DEFAULT_OUT) -> Path:
    if not (run_dir / "manifest.json").exists():
        ext.export(out=run_dir)
    m = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    body = json.loads((run_dir / "extension.json").read_text(encoding="utf-8"))
    if out.is_symlink():  # fino al 1/12 era un link alla dashboard interna
        out.unlink()
    data = out / "data"
    data.mkdir(parents=True, exist_ok=True)
    for name in ("extension.csv", "not-included.csv", "extension.json", "manifest.json", "README.md"):
        shutil.copyfile(run_dir / name, data / name)
    (data / "page.json").write_text(json.dumps({"cols": PAGE_COLS, "rows": page_rows(body)}, ensure_ascii=False,
                                               separators=(",", ":")), encoding="utf-8")
    (out / "index.html").write_text(render_page(m, body), encoding="utf-8")
    return out / "index.html"


def render_page(m: dict, body: dict) -> str:
    s = m["summary"]
    lab = ext.LABELS
    basis = {k: v for k, v in body["transparency_basis"].items()}
    labels_js = json.dumps({"reason": lab["reason"], "confidence": lab["confidence"], "at_source": lab["at_source"],
                            "basis": basis}, ensure_ascii=False).replace("</", "<\\/")
    inc_rows = "".join(
        f"<tr><td><a href='#dashboard' data-filter-reason='{k}' data-inc='1'>{esc(lab['reason'][k])}</a>"
        f"<br><span class='small muted'>{esc(REASON_TEXT[k])}</span></td><td class=num>{n_it(n)}</td></tr>"
        for k, n in s["included_by_reason"].items())
    exc_rows = "".join(
        f"<tr><td><a href='#dashboard' data-filter-reason='{k}' data-inc='0'>{esc(lab['reason'][k])}</a>"
        f"<br><span class='small muted'>{esc(REASON_TEXT[k])}</span></td><td class=num>{n_it(n)}</td></tr>"
        for k, n in s["not_included_by_reason"].items())
    conf = s["included_by_confidence"]
    cv = s["control_validation"]
    # riconciliazione dei controllati MEF con gli inclusi per controllo pubblico (revisione R1.4 §6)
    cv_total, cv_inc = sum(cv.values()), s["included_by_reason"].get("public_control_mef", 0)
    legal_rows = "".join(f"<tr><td data-l='riferimento'><b>{esc(a)}</b></td><td data-l='che cosa dice'>{esc(b)}</td>"
                         f"<td class='small' data-l='fonte'><code>{esc(c)}</code></td></tr>" for a, b, c in LEGAL)
    reason_opts = "".join(f"<option value='{k}'>{esc(lab['reason'][k])}</option>"
                          for k in ext.INCLUDED_REASONS + ext.EXCLUDED_REASONS)
    conf_opts = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in lab["confidence"].items())
    dl = "".join(
        f"<div class='card'><a class='btn' href='data/{f}' download>{esc(t)}</a>"
        f"<div class='small muted' style='margin-top:6px'>{n_it(m['files'][f]['bytes']) + ' byte' if f in m['files'] else ''}"
        f"{' · ' + n_it(m['files'][f]['rows']) + ' righe' if f in m['files'] and 'rows' in m['files'][f] else ''}</div>"
        f"<div class='sha'>{'sha256 ' + m['files'][f]['sha256'] if f in m['files'] else 'sha256 dei file nel manifest'}"
        f"</div></div>" for f, t in DOWNLOADS)
    inputs = "".join(f"<li><code>{esc(i.get('file') or i.get('path', ''))}</code> ({esc(i.get('role', ''))}) "
                     f"<span class='sha'>sha256 {esc(i['sha256'])}</span></li>" for i in m["generation"]["inputs"])
    sources = "".join(
        f"<tr><td data-l='fonte'><b>{esc(s['name'])}</b>"
        f"{'<br><a href=' + chr(39) + esc(s['url']) + chr(39) + '>' + esc(s['url']) + '</a>' if s.get('url', '').startswith('http') else ''}</td>"
        f"<td data-l='data'>{esc(s.get('downloaded') or '—')}</td>"
        f"<td data-l='uso' class='small'>{esc(s.get('used_for', ''))}"
        f"{'<div class=sha>sha256 ' + esc(s['sha256']) + '</div>' if s.get('sha256') else ''}</td></tr>"
        for s in m.get("sources", []))
    return f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Enti fuori IndicePA</title>
<meta name="description" content="Stazioni appaltanti assenti da IndicePA che, per obblighi di trasparenza, dovrebbero esserci: metodo, norme, elenco e dati scaricabili.">
<style>{CSS}</style></head><body><main>
<p class="small muted"><a href="../index.html">visibilita-pa</a> · indicepa-expand</p>
<h1>Enti che dovrebbero stare in IndicePA</h1>
<p>Stazioni appaltanti presenti nel registro ANAC ma assenti da IndicePA, con il motivo per cui dovrebbero esserci,
oppure per cui no. Run <code>{esc(m['run_id'])}</code>, metodo <code>{esc(m['method_version'])}</code>, dati
aggiornati al {esc((m.get('generated') or '')[:10])}.</p>
<div class="note"><b>Classificazione proposta, non validata giuridicamente.</b> Non è un accertamento di
violazione: indica dove le fonti pubbliche fanno ritenere che un ente sia tenuto all'iscrizione in IndicePA e agli
obblighi di trasparenza. Il livello di ogni riga dice quanto è solida la prova.</div>
<nav class="toc"><a href="#obiettivo">Obiettivo</a><a href="#metodo">Metodo</a><a href="#norme">Riferimenti
normativi</a><a href="#dashboard">Elenco degli enti</a><a href="#esclusi">Non inclusi</a><a href="#dati">Dati e
riproduzione</a></nav>
<div class="cards">
<div class="card"><div class="n">{n_it(s['entities_in_db'])}</div><div class="l">stazioni appaltanti in ANAC assenti da IndicePA (11/11/2026); {n_it(s['organisations'])} organizzazioni esaminate</div></div>
<div class="card"><div class="n">{n_it(s['included'])}</div><div class="l">dovrebbero stare in IndicePA secondo questo criterio</div></div>
<div class="card"><div class="n">{n_it(conf['confirmed'] + conf['measured'])}</div><div class="l">di cui con prova confermata o misurata (controllo pubblico); {n_it(conf['candidate'])} candidati per categoria</div></div>
<div class="card"><div class="n">{n_it(s['not_included'])}</div><div class="l">non incluse, ciascuna con il motivo</div></div>
<div class="card"><div class="n">{n_it(s['included_with_at_section'])}</div><div class="l">incluse con sezione «Amministrazione trasparente» trovata dai link PVL</div></div>
</div>

<h2 id="obiettivo">Obiettivo della ricerca</h2>
<p>IndicePA (IPA) è il registro di riferimento delle pubbliche amministrazioni, dei gestori di pubblici servizi e
delle società a controllo pubblico (art. 6-ter del Codice dell'amministrazione digitale, d.lgs. 82/2005). Da IPA
si ricavano domicilio digitale e codici per la fatturazione elettronica, ed è la base su cui si misura chi pubblica
che cosa: chi non è in IPA sfugge ai controlli sistematici, compreso il nostro monitoraggio della Pubblicità a
valore legale e delle sezioni «Amministrazione trasparente».</p>
<p>{n_it(s['entities_in_db'])} codici fiscali risultano stazioni appaltanti nel registro ANAC (hanno trasmesso, o
dovevano trasmettere, i dati dei contratti ai sensi dell'art. 1 c.32 L. 190/2012) ma non compaiono in IPA. La
domanda è: <b>quali di loro hanno gli stessi obblighi di trasparenza delle PA (d.lgs. 33/2013) e dovrebbero quindi
essere iscritti in IPA, e perché?</b> Per gli altri si dice perché restano fuori: articolazione di un ente già in IPA, partecipazione di minoranza,
società quotata, nessuna prova di controllo pubblico, natura non determinabile, ente cessato.</p>

<h2 id="metodo">Metodo</h2>
<h3>Fonti</h3>
<ol>
<li><b>Registro ANAC delle stazioni appaltanti (dati L. 190/2012)</b>: codice fiscale, denominazione, categoria
giuridica (anagrafe tributaria), regione, sito da cui l'ente pubblicava il file.</li>
<li><b>IndicePA</b>, dump «enti» (23.772 enti): riconciliazione sul codice fiscale dell'11/11/2026.</li>
<li><b>IndicePA, dataset «Unità organizzative che ricevono fatture elettroniche»</b> (SFE, scaricato il
1/12/2026 da <a href="https://indicepa.gov.it/ipa-dati/dataset/unita-organizzative-che-ricevono-fatture-elettroniche">indicepa.gov.it/ipa-dati</a>):
per ogni ufficio che riceve fatture elettroniche, il codice fiscale usato per la fatturazione e l'ente IPA di cui fa
parte. Serve a riconoscere le articolazioni di enti già in IPA.</li>
<li><b>AUSA</b>, anagrafe unica delle stazioni appaltanti (open data ANAC del 3/11/2026, 48.040 codici fiscali):
indirizzo, stato attivo o cessato, codice AUSA.</li>
<li><b>Censimento MEF delle partecipazioni pubbliche, anno 2023</b> (Dipartimento del Tesoro): per ogni
partecipata il tipo di controllo dichiarato dalle PA socie, le quote dirette, lo stato giuridico, il flag di
società quotata.</li>
<li><b>Crawl dei siti</b> dal server (almeno 5 secondi tra due richieste allo stesso host): conferma del sito
(codice fiscale o denominazione nella pagina) e segnali di controllo pubblico sulla home page.</li>
<li><b>Controprova residenziale</b>: gli errori di rete del server sono stati riprovati da una connessione
domestica, per separare i siti che respingono solo i datacenter dai siti irraggiungibili per tutti.</li>
<li><b>Mappa delle sezioni AT</b> dai link della Piattaforma per la pubblicità a valore legale (giro di novembre
2026): sezione «Amministrazione trasparente» quando trovata.</li>
</ol>
<h3>Passi</h3>
<ol>
<li>Riconciliazione con IPA sul codice fiscale: restano gli enti assenti (3 risultano già presenti).</li>
<li><b>Articolazioni di enti già in IPA</b> (dal metodo 0.2): molti codici fiscali sono uffici di un ente che è
già in IPA con il suo codice fiscale, per esempio i reparti di Esercito, Marina e Aeronautica (Ministero della
Difesa), i comandi dei Carabinieri, le Questure (Polizia di Stato), le Prefetture e i comandi dei Vigili del fuoco
(Ministero dell'Interno), gli uffici giudiziari (Ministero della Giustizia). Se il dataset SFE di IndicePA
attribuisce il codice fiscale a un ufficio di un ente IPA, l'organizzazione esce con il motivo «articolazione di un
ente già in IPA» e il nome dell'ente: gli obblighi di trasparenza e l'iscrizione sono dell'ente, non dell'ufficio.
Per i codici fiscali che SFE non conosce vale un piccolo elenco di eccezioni riviste a mano, ciascuna con il suo
motivo (<code>visibilita_pa/registry/office_overrides.csv</code>). Questo motivo prevale su tutti gli altri: lo
stesso criterio vale nel Transparency Monitor, dove i CIG di questi uffici sono contati nell'ente di
appartenenza.
Dal metodo 0.3 l'<b>autonomia prevale</b> su SFE e IPA: un ufficio con sito istituzionale e sezione
«Amministrazione trasparente» propri, o che per legge dovrebbe averli (musei e istituti del Ministero della cultura
dotati di autonomia speciale, Agenzia Industrie Difesa, Guardia costiera, Vigili del fuoco, commissari straordinari
con sito proprio…), è un <b>ente a sé</b> e viene classificato come ogni altro, con l'indicazione dell'ente
collegato. La base di ciascuno è nel file delle eccezioni.</li>
<li>Abbinamento con AUSA sul codice fiscale: chi ha la registrazione «cessata» esce dall'elenco.</li>
<li>Classe di obbligo dal censimento MEF: <i>quotata</i> se emette azioni quotate; <i>controllo pubblico</i> se
almeno una PA dichiara un tipo di controllo o le quote dirette pubbliche superano il 50%; altrimenti
<i>partecipazione di minoranza</i>.</li>
<li><b>Seconda validazione</b> del controllo pubblico sul sito dell'ente: un link «Società trasparente» o
«Amministrazione trasparente», oppure la dichiarazione di socio unico pubblico, in house, capitale interamente
pubblico. MEF più riscontro sul sito porta il livello a «confermato». Esito sui controllati MEF:
{n_it(cv.get('confirmed', 0))} confermati, {n_it(cv.get('signals', 0))} con soli segnali deboli (d.lgs. 33, L. 190),
{n_it(cv.get('no_signals', 0))} senza segnali, {n_it(cv.get('error', 0))} siti irraggiungibili anche dalla
connessione domestica. Dei {n_it(cv_total)} controllati MEF, {n_it(cv_inc)} sono tra gli inclusi
({n_it(conf.get('confirmed', 0))} confermati e {n_it(conf.get('measured', 0))} misurati); gli altri
{n_it(cv_total - cv_inc)} escono per un motivo che prevale (articolazione di un ente, cessato, già in IndicePA).</li>
<li>Criterio di inclusione, in quest'ordine: controllo pubblico MEF; categoria di amministrazione pubblica (ente
pubblico non economico, amministrazione pubblica, comune, unione di comuni, scuola, ente ospedaliero); ente
pubblico economico. Se più motivi valgono, il principale è quello con la prova più solida e gli altri restano
indicati.</li>
<li>Per ogni ente: sito ricostruito con il suo livello e sezione AT, dalla mappa dei link PVL o, in mancanza,
candidata dalla sonda della beta.</li>
</ol>
<h3>Livelli di confidenza</h3>
<table class="plain"><tr><th>livello</th><th>significato</th><th class=num>enti inclusi</th></tr>
<tr><td><span class="badge c-confirmed">confermato</span></td><td>due fonti indipendenti concordano: censimento MEF e sito dell'ente</td><td class=num>{n_it(conf['confirmed'])}</td></tr>
<tr><td><span class="badge c-measured">misurato</span></td><td>una fonte ufficiale (censimento MEF), non ancora riscontrata sul sito</td><td class=num>{n_it(conf['measured'])}</td></tr>
<tr><td><span class="badge c-candidate">candidato</span></td><td>dedotto per inferenza dalla categoria giuridica; per i siti: proposto, non ancora riscontrato dal crawl</td><td class=num>{n_it(conf['candidate'])}</td></tr>
<tr><td><span class="badge c-unknown">ignoto</span></td><td>le fonti non permettono di decidere (solo tra i non inclusi)</td><td class=num>{n_it(conf['unknown'])}</td></tr>
</table>
<h3>Limiti</h3>
<ul>
<li>Il censimento MEF è una fotografia al 2023, autodichiarata dalle PA socie: chi non risponde non c'è, le quote
indirette non sono sommate (il tipo di controllo dichiarato le compensa in parte).</li>
<li>La categoria giuridica viene dall'anagrafe tributaria: «ente pubblico non economico» e «amministrazione
pubblica» coincidono <i>in larga parte</i>, non sempre, con le PA dell'art. 1 c.2 d.lgs. 165/2001. Per questo quei
casi sono «candidati».</li>
<li>La seconda validazione legge solo la home page con espressioni semplici; un sito irraggiungibile non conferma
né smentisce.</li>
<li>L'elenco ISTAT S13 non è ancora usato; lo stato «cessato» viene da AUSA.</li>
<li>Le articolazioni si riconoscono solo se l'ufficio riceve fatture elettroniche con quel codice fiscale (SFE) o è
tra le eccezioni riviste a mano: un ufficio di un ente IPA che non compare in nessuna delle due fonti resta valutato
come ente a sé.</li>
<li>Sito e sezione AT mancanti non significano che non esistano: significano che le nostre fonti non li hanno
trovati.</li>
</ul>

<h2 id="norme">Riferimenti normativi</h2>
<p class="small muted">Solo riferimenti documentati nel repository del progetto; la colonna «fonte» indica dove.
Il testo è la nostra sintesi, non una citazione.</p>
<table class="plain stack"><tr><th>riferimento</th><th>che cosa dice</th><th>fonte nel repository</th></tr>{legal_rows}</table>
<h3>Da verificare</h3>
<ul>{''.join(f'<li>{esc(t)}</li>' for t in TO_VERIFY)}</ul>

<h2 id="dashboard">Elenco degli enti</h2>
<p class="small muted">Cerca per nome, codice fiscale, comune o sito. In partenza si vedono gli enti inclusi; il
filtro «Elenco» mostra anche i non inclusi. Le persone fisiche sono escluse. Tocca un'intestazione per ordinare.</p>
<div class="controls">
<label class="q">Cerca<input id="q" type="search" placeholder="nome, CF, comune, sito…" autocomplete="off"></label>
<label>Elenco<select id="f-inc"><option value="1">Inclusi</option><option value="0">Non inclusi</option><option value="all">Tutti</option></select></label>
<label>Motivo<select id="f-reason"><option value="">Tutti i motivi</option>{reason_opts}</select></label>
<label>Livello<select id="f-conf"><option value="">Tutti</option>{conf_opts}</select></label>
<label>Regione<select id="f-region"><option value="">Tutte</option></select></label>
<label>Sezione AT<select id="f-at"><option value="">Tutte</option><option value="at_map">Trovata dai link PVL</option><option value="any">Trovata o candidata</option><option value="none">Non trovata</option></select></label>
<label>Ordina<select id="sort"><option value="name:1">Nome A-Z</option><option value="name:-1">Nome Z-A</option><option value="confidence:1">Livello, dal più solido</option><option value="territory:1">Regione e comune</option><option value="category:1">Categoria</option><option value="cf:1">Codice fiscale</option></select></label>
</div>
<div class="bar"><b id="count">…</b><span id="loading" class="muted">caricamento dei dati…</span></div>
<table id="rows"><colgroup><col style="width:22%"><col style="width:12%"><col style="width:11%"><col style="width:21%"><col style="width:9%"><col style="width:12%"><col style="width:13%"></colgroup>
<thead><tr><th data-k="name">Ente</th><th data-k="category">Categoria</th><th data-k="territory">Territorio</th><th data-k="reason">Motivo</th><th data-k="confidence">Livello</th><th data-k="website">Sito</th><th data-k="at_section_url">Sezione AT</th></tr></thead>
<tbody></tbody></table>
<p><button id="more" hidden>Mostra altri</button></p>

<h2 id="esclusi">Perché un ente è incluso o no</h2>
<h3>Inclusi: {n_it(s['included'])}</h3>
<table class="plain"><tr><th>motivo</th><th class=num>enti</th></tr>{inc_rows}</table>
<p class="small muted">Tra gli inclusi, {n_it(s['included_in_liquidation'])} sono in liquidazione o in procedura
concorsuale: restano dentro, perché l'obbligo vale finché l'ente esiste.</p>
<h3>Non inclusi: {n_it(s['not_included'])}</h3>
<table class="plain"><tr><th>motivo</th><th class=num>organizzazioni</th></tr>{exc_rows}</table>
<p class="small muted">Persone fisiche escluse dall'elenco (codice fiscale personale o natura «imprese
individuali»): {n_it(s['natural_persons_excluded'])}. Denominazioni non pubblicate perché potrebbero essere un nome
di persona: {n_it(s.get('names_withheld', 0))}. Senza denominazione nelle fonti: le righe mostrano solo il codice
fiscale.</p>

<h2 id="dati">Dati e riproduzione</h2>
<p>I file contengono esattamente l'elenco di questa pagina. Sono generati da uno script con versione del metodo e
<code>run_id</code> fissi: con gli stessi ingressi gli sha256 non cambiano.</p>
<div class="dl">{dl}</div>
<h3 id="fonti">Fonti</h3>
<p class="small muted">Ogni colonna dei file ha la sua fonte: tabella «Provenienza delle colonne» nel
<a href="{GITHUB_RUN}">README del run</a> e chiave <code>column_provenance</code> di <code>manifest.json</code>.</p>
<table class="plain stack"><tr><th>fonte</th><th>scaricata o letta</th><th>uso e sha256 della copia</th></tr>{sources}</table>
<p>Istruzioni di riproduzione, con i comandi esatti e la prova byte per byte:
<a href="{GITHUB_DOC}#come-riprodurre">{GITHUB_DOC.replace('https://', '')}#come-riprodurre</a>.</p>
<h3>Comando di generazione</h3>
<pre>{esc(m['generation']['command'])}</pre>
<p class="small">Codice: repository del progetto <code>{esc(m['code']['repo'])}</code>, commit
<code>{esc(m['code']['commit'])}</code>, script <code>tools/indicepa_expand/export_extension.py</code>; metodo
descritto in <code>METODO.md</code>, sezione «Estensione di IndicePA». Ingressi:</p>
<ul class="small">{inputs}</ul>
<p>Dati e istruzioni di riproduzione su GitHub: <a href="{GITHUB_DOC}">{GITHUB_DOC.replace('https://', '')}</a>
(file del run in <a href="{GITHUB_RUN}">runs/{esc(m['run_id'])}</a>). Licenza CC BY 4.0, citare «Transparency
Monitor».</p>
<footer>visibilita-pa · indicepa-expand · run {esc(m['run_id'])} · metodo {esc(m['method_version'])} ·
nessuna PEC, email o nome di persona nei dati.</footer>
</main>
<script type="application/json" id="labels">{labels_js}</script>
<script>{JS}</script>
</body></html>
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", default=str(ext.DEFAULT_OUT))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    a = ap.parse_args(argv)
    p = build(Path(a.run), Path(a.out))
    print(f"scritta {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
