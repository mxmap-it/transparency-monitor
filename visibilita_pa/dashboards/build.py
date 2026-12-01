"""Generatore del sito statico delle dashboard (ROADMAP R1.2-R1.3). Solo libreria standard.

Uso: python -m visibilita_pa.dashboards.build [--data run.json] [--out dest]   (anche posizionali: [run.json] [dest])
Default: build/dummy/run.json -> build/site/. Con dati dummy ogni pagina porta il banner di revisione.
Run veri (tools/make_real_data.py -> build/real/run.json -> build/site-real/, pubblico dal 1/12/2026 sera per
decisione di Fabio, decisions/publication-2026-12-01.md): banner con gli stati proposti (R2.5), fonti in ogni pagina,
stati non misurati mostrati come ignoti, nessuna pagina RUP, pagine ente solo per gli enti misurati; le denominazioni
dei soggetti privati con nomi di persona non si pubblicano (core/privacy.py, anche qui per i run.json vecchi).
Le pagine sono quelle della SPECIFICA §2: panoramica, ente, RUP (solo nel disegno con dati finti), piattaforma/hoster,
violazione, cambiamenti, articoli, metodo.
"""
from __future__ import annotations

import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core import privacy  # noqa: E402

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
.tw{max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch;margin:10px 0}.tw>table{margin:0}
main{overflow-wrap:break-word}code{overflow-wrap:anywhere;word-break:break-word}
.tw code{overflow-wrap:normal;word-break:normal}
pre{white-space:pre-wrap;overflow-wrap:anywhere}
.chip,.cf,.badge{white-space:nowrap}td .chip{display:inline-block;margin:1px 0}
button.autonomy{font:inherit;font-size:12px;cursor:pointer;border:1px solid var(--accent);color:var(--accent);
background:transparent;border-radius:999px;padding:2px 10px;white-space:normal;text-align:left}
button.autonomy:focus-visible,.ai-close:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.ai-backdrop{position:fixed;inset:0;background:rgba(0,0,0,.55);display:flex;align-items:flex-start;
justify-content:center;padding:16px;z-index:50;overflow:auto}
.ai-backdrop[hidden]{display:none}
.ai-dialog{background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:12px;
width:min(680px,100%);max-height:calc(100vh - 32px);overflow:auto;padding:16px 18px;margin-top:4vh;
box-shadow:0 10px 40px rgba(0,0,0,.35)}
.ai-dialog h2{margin:0 0 8px;font-size:19px}.ai-dialog h3{font-size:15px;margin:14px 0 4px}
.ai-dialog p,.ai-dialog li{font-size:14.5px;line-height:1.5}.ai-head{display:flex;gap:12px;justify-content:space-between;align-items:flex-start}
.ai-close{font:inherit;font-size:22px;line-height:1;background:transparent;color:var(--fg);border:1px solid var(--line);
border-radius:8px;min-width:40px;min-height:40px;cursor:pointer}
.ai-note{border:1px solid var(--line);border-left:4px solid var(--accent);background:var(--card);padding:10px 12px;
border-radius:8px;margin:12px 0}
.badge{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;border:1px dashed var(--muted);
color:var(--muted)}
details>summary{cursor:pointer;color:var(--muted)}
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
              "fonti discordanti": "warn",
              # codici dei run veri (tools/make_real_data.py)
              "at_compliant": "ok", "at_not_indexable": "warn", "at_browser_only": "warn",
              "at_datacenter_blocked": "warn", "at_not_measured": "muted", "at_not_live": "muted"}
STATUS_LABEL = {"at_compliant": "sezioni vive indicizzabili", "at_not_indexable": "accessibile ma non indicizzabile",
                "at_browser_only": "accessibile solo a browser",
                "at_datacenter_blocked": "raggiungibile da casa, bloccata ai datacenter",
                "at_not_measured": "non ancora misurata",
                "at_not_live": "non più sezione viva"}  # solo nei cambiamenti (map.py remeasure)
STATUS_COLOR = {"ok": "var(--ok)", "warn": "var(--warn)", "bad": "var(--bad)", "muted": "var(--muted)"}
# esiti AT dei run veri (verdetti at-map-0.2, products/at/indexability.VERDICTS) e nomi dei gestori
OUTCOME_LABEL = {"indexable": "indicizzabile", "blocked_robots_home": "bloccata dal robots.txt del sito istituzionale",
                 "blocked_robots_section": "bloccata dal robots.txt dell'host della sezione",
                 "blocked_noindex": "esclusa con noindex", "blocked_waf_ua": "respinta dal WAF per User-Agent",
                 "blocked_waf_ip": "respinta dal WAF per IP/ASN", "blocked_challenge": "challenge JavaScript",
                 "login_required": "richiede autenticazione", "rate_limited": "limite di traffico",
                 "datacenter_blocked": "bloccata ai datacenter, raggiungibile da casa",
                 "not_measured": "non ancora misurata", "not_decidable": "non decidibile"}
PLATFORM_LABEL = {"own_site": "sito proprio dell'ente", "other_third_party": "altri hoster terzi (< 10 enti)",
                  "not_measured": "non misurato"}
# schede PVL della pagina ente: run veri (stati giuridici «proposti», R2.5)
PVL_CARDS_REAL = [("cigs", "CIG dal 2024"), ("c1bis_missing", "senza avviso PVL (C1-bis, proposto)"),
                  ("c1_missing", "avviso senza link (C1, proposto)"),
                  ("unreachable", "link irraggiungibile, confermato (3 giorni e da casa)"),
                  ("unreachable_candidate", "link KO dal server, controprova da casa in corso (candidato)"),
                  ("datacenter_blocked", "link bloccato solo ai datacenter"),
                  ("unreachable_pending", "link KO non ancora confermato"),
                  ("generic", "link generico (C5)"), ("ok", "link raggiungibile"),
                  ("link_host_typo", "link con l'indirizzo scritto male (violazione)"),
                  ("link_legacy_govit", "link a un dominio .gov.it scaduto (violazione)"),
                  ("link_internal_host", "link a un host interno o di collaudo (violazione)"),
                  ("tls_incomplete_chain", "avviso tecnico: catena TLS incompleta, link raggiungibile (non violazione)"),
                  ("link_not_sampled", "link non nel campione L1"),
                  ("to_verify_under_5k", "esenzione < 5.000 € da verificare (proposto)"),
                  ("not_decidable", "non decidibili (recenti, adesioni, serie A)")]


# chiavi PVL che sono violazioni (tutti i livelli): la loro somma è il riquadro, la ciambella e la tabella per classe;
# un KO di un solo giorno (`unreachable_pending`) non è una violazione (regola dei 3 giorni)
PVL_VIOLATION_KEYS = ("c1bis_missing", "c1_missing", "unreachable", "unreachable_candidate", "generic",
                      "link_internal_host", "link_host_typo", "link_legacy_govit")
# la scala di confidenza riguarda il dato misurato, non la qualificazione giuridica (revisione R1.4 §3)
CF_SCOPE = ("La confidenza descrive il dato misurato, non la qualificazione giuridica: C1-bis e C1 sono letture "
            "misurate dello snapshot ANAC, ma i loro stati giuridici restano proposti fino alla validazione legale "
            "(R2.5).")
# «come si misura» per classe di violazione (codici `code` di tools/make_real_data.py)
HOW_MEASURED = {
    "at_not_indexable": "un passaggio dal server sulle sezioni trovate dai link PVL (at-map-0.2): si leggono il "
                        "robots.txt del sito istituzionale e dell'host della sezione e i meta/header noindex, per "
                        "ogni motore; basta un motore bloccato",
    "at_browser_only": "la sezione respinge i client automatici: si sale la scala dei client (bot dichiarato, "
                       "Chromium headless, Chrome reale) e si registra il primo che passa; se passa solo un browser "
                       "la sezione è «solo a browser»",
    "at_datacenter_blocked": "il server è respinto, la controprova residenziale (stesso URL da una connessione di "
                             "casa) passa: la sezione è bloccata ai client dei datacenter, quindi anche a motori e IA",
    "at_missing": "non misurata: il giro AT completo dalla home (R4.5) non è ancora stato fatto",
    "c1bis_missing": "livello 0: lettura dello snapshot del mirror ANAC, CIG senza avviso nella PVL",
    "c1_missing": "livello 0: lettura dello snapshot del mirror ANAC, avviso senza link ai documenti di gara",
    "unreachable": "livello 1: link KO dal server in 3 giorni diversi e KO anche dalla controprova da casa "
                   "(l'URL stesso o il campione del suo host); esclusi i link bloccati solo ai datacenter",
    "link_internal_host": "host del link ai documenti di gara con un'etichetta interna o di collaudo (`int`, `*-val`, "
                          "`redazione-*`): nessuno lo può aprire dall'esterno; METODO legacy-govit-0.2",
    "link_host_typo": "host del link che non risolve nel DNS ed è una variante sbagliata di un host vivo dell'ente "
                      "(solo `www.` di differenza, o elenco esplicito di refusi rivisto a mano); METODO legacy-govit-0.2",
    "link_legacy_govit": "host .gov.it del link che non risolve nel DNS né con né senza `www.` (dominio scaduto); "
                         "METODO legacy-govit-0.2",
    "unreachable_candidate": "livello 1: link KO dal server in 3 giorni diversi, non ancora riprovato da casa; "
                             "finché manca la controprova resta candidato (circa 2 KO su 3 si sono rivelati "
                             "blocchi del datacenter)",
    "generic": "non ancora misurato (livello 2 PVL)",
}
# cambiamenti tra due misure (codici di tools/make_real_data.py; i run dummy portano già il testo)
DIRECTION_LABEL = {"improved": "migliorato", "worsened": "peggiorato", "changed": "cambiato"}
CAUSE_LABEL = {"robots_changed": "robots.txt modificato", "robots_txt_changed": "robots.txt modificato",
               "noindex_changed": "noindex modificato", "waf_changed": "WAF modificato"}
RULE_BADGE = {"albo_pretorio": "albo pretorio: non decide lo stato AT"}
# come è stata trovata una sezione AT (codici della mappa at-map-0.2 e dell'imbuto at-discovery-0.1)
VIA_LABEL = {"pvl_link": "link PVL", "home_link": "link dalla home", "redirect": "redirect",
             "anac_l190": "URL del file L. 190 (ANAC)", "manual": "inserito a mano"}
KIND_LABEL = {"institutional_site": "sito istituzionale", "at_section": "sezione AT",
              "doc_host": "host dei documenti di gara"}
RELATION_LABEL = {"same_domain": "stesso dominio dell'ente", "third_party": "gestore terzo"}


def lab(status: str) -> str:
    return STATUS_LABEL.get(status, status)


def at_bad(x: dict) -> bool:
    """Sezione AT non in regola: solo stati misurati con esito avverso, mai i non misurati."""
    return STATUS_CLS.get(x["at"]["status"]) in ("warn", "bad")


def pvl_viol(p: dict) -> int:
    """CIG con violazione PVL (tutti i livelli); le chiavi non misurate (None) non contano."""
    return sum(p.get(k) or 0 for k in PVL_VIOLATION_KEYS)


def num(v) -> str:
    return "non misurato" if v is None else f"{v:,}".replace(",", ".") if isinstance(v, int) else e(v)


def e(x) -> str:
    return html.escape(str(x))


def sources_html(run: dict) -> str:
    """Fonti, run e date del run vero: in fondo a ogni pagina."""
    src = run.get("sources") or []
    if not src:
        return ""
    return ("<br>Fonti: " + " · ".join(
        f'{e(s["name"])} (<code>{e(s["run_id"])}</code>{", " + e(s["method"]) if s.get("method") else ""}, '
        f'{e(s["date"])})' for s in src) + f" · generato {e(run.get('generated', ''))}")


AUTONOMY_TAG = "ente autonomo non presente in IndicePA"


def autonomy_button(label: str = AUTONOMY_TAG) -> str:
    return (f'<button type="button" class="autonomy" data-autonomy-info aria-haspopup="dialog" '
            f'aria-controls="autonomy-info">{e(label)}</button>')


def autonomy_note(run: dict) -> str:
    """Nota per panoramica e Metodo che apre il riquadro sugli enti autonomi."""
    ai = run.get("autonomy_info")
    if not ai:
        return ""
    return (f'<div class="ai-note"><b>{num(ai["entities"])} enti autonomi non presenti in IndicePA</b> sono nel '
            f'perimetro, con le loro {num(ai["units"])} articolazioni e {num(ai.get("cigs", 0))} CIG: reparti e corpi '
            f'(Esercito, Marina, Aeronautica, Guardia costiera, Vigili del fuoco), istituti con autonomia speciale del '
            f'Ministero della cultura e altri uffici con sito e sezione AT propri. '
            f'{autonomy_button("Perché e come li abbiamo individuati")}</div>')


def autonomy_dialog(run: dict) -> str:
    """Riquadro esplicativo accessibile (role=dialog, aria-modal, Esc, focus intrappolato)."""
    ai = run.get("autonomy_info")
    if not ai:
        return ""
    groups = ", ".join(f"{e(k)} ({num(v)})" for k, v in ai.get("groups", {}).items())
    return f"""<div class="ai-backdrop" id="autonomy-info" hidden>
<div class="ai-dialog" role="dialog" aria-modal="true" aria-labelledby="ai-title" aria-describedby="ai-desc" tabindex="-1">
<div class="ai-head"><h2 id="ai-title">Enti autonomi non presenti in IndicePA</h2>
<button type="button" class="ai-close" data-ai-close aria-label="Chiudi">×</button></div>
<p id="ai-desc">Questi enti fanno gare come <b>stazioni appaltanti con un codice fiscale proprio</b>, hanno un
<b>sito proprio</b> e una <b>sezione «Amministrazione trasparente» propria</b>. In IndicePA, però, compaiono solo come
uffici di un ministero (per esempio i reparti come unità organizzative del Ministero della Difesa) oppure non
compaiono affatto. Nel Monitor sono enti a sé: {num(ai["entities"])} enti, con {num(ai["units"])} articolazioni.</p>
<h3>Come abbiamo deciso l'autonomia</h3>
<ul>
<li>È autonomo un ufficio con <b>sito e sezione «Amministrazione trasparente» propri</b>, o che per legge dovrebbe
averli anche se mancano; questa regola prevale su quello che dicono IndicePA e i suoi dati di fatturazione.</li>
<li><b>Un ente per corpo</b>: Guardia costiera e Vigili del fuoco sono ciascuno un ente, con le loro unità.</li>
<li><b>Esercito, Marina e Aeronautica</b> sono enti autonomi separati dal Ministero della Difesa, con i loro reparti;
al Ministero restano gli uffici interforze e centrali.</li>
<li><b>Ministero della cultura</b>: gli istituti, i musei e i parchi dotati di autonomia speciale dal DPCM 15 marzo
2024, n. 57, art. 24 (testo verificato su Normattiva).</li>
<li>Gli uffici con sezione AT solo su un dominio di un altro ente o su una piattaforma generica non bastano: restano
articolazioni dell'ente di appartenenza.</li>
</ul>
<p class="muted">Gruppi principali: {groups}.</p>
<h3>Da dove viene il collegamento tra unità ed ente</h3>
<ul>
<li>Il dataset IndicePA delle <b>unità organizzative che ricevono fatture elettroniche</b> (SFE): per ogni ufficio
il codice fiscale usato e l'ente di cui fa parte ({num(ai.get("sfe_units", 0))} articolazioni).</li>
<li>Una <b>tabella rivista a mano</b>, con il motivo e la fonte di ogni riga, per gli uffici che SFE non conosce e per
assegnare reparti e unità al loro corpo o alla loro forza armata ({num(ai.get("override_units", 0))} articolazioni),
con l'albero delle unità organizzative di IndicePA dove c'è.</li>
</ul>
<h3>Perché conta</h3>
<p>Senza questo passaggio i loro contratti <b>sparirebbero</b> dal monitoraggio, perché il codice fiscale non è in
IndicePA, oppure verrebbero <b>attribuiti all'ente sbagliato</b>, per esempio tutti al ministero. Così ogni violazione
resta in capo a chi ha la propria sezione «Amministrazione trasparente» e può correggerla.</p>
<p class="muted">Dettagli e casi incerti nella pagina Metodo (sezione «Articolazioni di enti IPA») e nelle decisioni
del progetto. Premi Esc o il pulsante × per chiudere.</p>
</div></div>
<script>
(function(){{var bd=document.getElementById('autonomy-info');if(!bd)return;var dlg=bd.querySelector('[role=dialog]'),last=null;
function items(){{return [].slice.call(dlg.querySelectorAll('a[href],button,[tabindex]:not([tabindex="-1"])')).filter(function(x){{return !x.disabled&&x.offsetParent!==null;}});}}
function open(ev){{last=ev&&ev.currentTarget||document.activeElement;bd.hidden=false;document.body.style.overflow='hidden';
var f=items();(f[0]||dlg).focus();}}
function close(){{bd.hidden=true;document.body.style.overflow='';if(last&&last.focus)last.focus();}}
[].forEach.call(document.querySelectorAll('[data-autonomy-info]'),function(b){{b.addEventListener('click',open);}});
[].forEach.call(bd.querySelectorAll('[data-ai-close]'),function(b){{b.addEventListener('click',close);}});
bd.addEventListener('click',function(ev){{if(ev.target===bd)close();}});
document.addEventListener('keydown',function(ev){{if(bd.hidden)return;
if(ev.key==='Escape'){{ev.preventDefault();close();return;}}
if(ev.key==='Tab'){{var f=items();if(!f.length){{ev.preventDefault();return;}}var a=f[0],z=f[f.length-1];
if(ev.shiftKey&&document.activeElement===a){{ev.preventDefault();z.focus();}}
else if(!ev.shiftKey&&document.activeElement===z){{ev.preventDefault();a.focus();}}}}}});}})();
</script>"""


def page(dest: Path, rel: str, title: str, body: str, run: dict):
    up = "../" * rel.count("/")
    nav = "".join(f'<a href="{up}{h}">{t}</a>' for h, t in NAV if run.get("rup", True) or h != "rup.html")
    dummy = ('<div class="dummy">⚠ <b>DATI FINTI (dummy)</b> generati per la revisione del disegno con Fabio '
             '(ROADMAP R1.4): distribuzioni prese dal pilota, nomi e numeri inventati.</div>') if run.get("dummy") else ""
    if run.get("review"):
        dummy = ('<div class="dummy">⚠ <b>VERSIONE DI REVISIONE</b> (ROADMAP R1.4) sui dati veri di novembre '
                 '2026. Gli stati giuridici (C1-bis, C1, esenzioni) sono <b>proposti, non validati</b> fino alla '
                 'validazione legale (R2.5); ciò che non è misurato è mostrato come ignoto, mai come violazione.</div>')
    style = f'<link rel="stylesheet" href="{up}style.css">' if run.get("css_file") else f"<style>{CSS}</style>"
    body = wrap_tables(body)
    doc = f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<link rel="icon" href="data:,">
<title>{e(title)} — Transparency Monitor</title>{style}</head><body>
<header><div class="in"><b>Transparency Monitor</b> <span class="muted">· osservatorio PVL e Amministrazione trasparente</span>
<nav>{nav}</nav></div></header><main>{dummy}{body}
<footer>Run <b>{e(run['run_id'])}</b> · metodo <b>{e(run['method_version'])}</b> · dati CC BY 4.0 ·
feed di riferimento: <a href="https://github.com/mxmap-it/transparency-monitor/tree/main/data">transparency-monitor/data</a> ·
ogni numero è rigenerabile dal run e dal metodo versionato (<a href="{up}metodo.html">Metodo</a>).{sources_html(run)}</footer>
</main>{autonomy_dialog(run) if 'data-autonomy-info' in body else ''}</body></html>"""
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(doc, encoding="utf-8")


def wrap_tables(body: str) -> str:
    """Ogni tabella in un contenitore che scorre di lato da solo: sul telefono la pagina non scorre (R1.4 §5)."""
    body = re.sub(r"<table(?=[ >])", '<div class="tw"><table', body)
    return body.replace("</table>", "</table></div>")


def chip(status: str) -> str:
    return f'<span class="chip {STATUS_CLS.get(status, "")}">{e(lab(status))}</span>'


def trend_html(vals, months: int) -> str:
    """Barrette del trend; con un solo mese una barra sola non dice nulla: «primo mese» (R1.4 §4)."""
    if not vals:
        return ""
    if months == 1 or len(vals) == 1:
        return '<span class=muted>primo mese</span>'
    return spark(vals)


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
    cig = sum(x["pvl"]["cigs"] for x in ents)
    bad = sum(pvl_viol(x["pvl"]) for x in ents)
    nbad = sum(1 for x in ents if at_bad(x))
    if run.get("review"):
        unm = st.get("at_not_measured", 0)
        cards = [(len(ents), "enti nel perimetro IPA"), (len(ents) - unm, "enti con sezione AT misurata"),
                 (nbad, "enti con sezione AT non in regola (tra i misurati)"), (cig, "CIG dal 2024 (mirror ANAC)"),
                 (bad, "CIG con violazione PVL, tutti i livelli (stati proposti)")]
    else:
        cards = [(len(ents), "enti monitorati"), (cig, "CIG con avviso PVL"), (bad, "CIG con violazione PVL"),
                 (nbad, "enti con sezione AT non in regola"),
                 (sum(len(x["notices"]) for x in ents), "PEC preparate nel ciclo")]
    body = "<h1>Panoramica nazionale</h1>"
    body += '<div class="cards">' + "".join(f'<div class="card"><div class="n">{num(n)}</div><div class="l">{e(l)}</div></div>'
                                            for n, l in cards) + "</div>"
    body += autonomy_note(run)
    for nt in run.get("notes") or []:
        body += f'<div class="note">{e(nt)}</div>'
    # --- qualità del dato (confidence-0.1): il denominatore resta onesto --------------------------
    at_t, pvl_t = cf_at_tally(ents), cf_pvl_tally(ents)
    excl = sum(at_t[lv] for lv in ("measured", "candidate", "unknown"))
    body += "<h2>Qualità del dato (scala di confidenza)</h2>"
    if run.get("review"):
        body += (f'<div class="note">In questa versione di revisione i conteggi includono <b>tutti i livelli</b>; '
                 f'verso gli enti conteranno solo gli esiti {cfchip("confirmed")}. Oggi <b>{num(excl)}</b> enti hanno '
                 f'un esito AT non ancora confermato (<a href="approfondimento.html">coda di approfondimento</a>). '
                 f'Scala: <b>{e(run.get("confidence_version", "confidence-0.1"))}</b>, livello derivato dai '
                 f'campi misurati, mai assegnato a mano.</div>')
    else:
        body += (f'<div class="note">Ogni numero di questa vista pubblica conta solo esiti '
                 f'{cfchip("confirmed")}; sono esclusi <b>{excl}</b> enti con esito non ancora confermato '
                 f'(<a href="approfondimento.html">coda di approfondimento</a>). '
                 f'Scala: <b>{e(run.get("confidence_version", "confidence-0.1"))}</b>, livello derivato dai '
                 f'campi misurati, mai assegnato a mano.</div>')
    body += '<div class="duo">'
    body += ('<div class="card"><h3 style="margin-top:0">Sezioni AT per livello</h3>' + donut(at_t, "AT") +
             cfbar(at_t) + "".join(f'<div>{cfchip(lv)} <b>{num(at_t[lv])}</b> enti</div>' for lv in CF_LEVELS) + "</div>")
    body += ('<div class="card"><h3 style="margin-top:0">Violazioni PVL per livello</h3>' + donut(pvl_t, "PVL") +
             cfbar(pvl_t) + "".join(f'<div>{cfchip(lv)} <b>{num(pvl_t[lv])}</b> CIG</div>' for lv in CF_LEVELS) + "</div>")
    body += "</div>" + cflegend()
    if run.get("review"):
        body += (f'<p class=muted>{e(CF_SCOPE)} Sezioni AT: un blocco per IP è confermato solo dalla controprova da '
                 'casa e ogni altro esito AT viene da un solo passaggio dal server, quindi pochi enti sono già '
                 '«confermati»: non è un errore del grafico.</p>')
    body += "<h2>Stato delle sezioni «Amministrazione trasparente»</h2>"
    body += bar([(st.get(s, 0), STATUS_COLOR[c]) for s, c in STATUS_CLS.items()])
    body += "<table><tr><th>stato (tassonomia §5.4)</th><th class=num>enti</th><th class=num>%</th></tr>"
    for s, n in st.most_common():
        body += f"<tr><td>{chip(s)}</td><td class=num>{num(n)}</td><td class=num>{100 * n / len(ents):.0f}%</td></tr>"
    body += discovery_overview(run)
    months = len(run.get("months") or []) or 5
    head = "trend" if months == 1 else f"trend {months} mesi"
    body += ("</table><h2>Violazioni per classe (con trend)</h2><table><tr><th>classe</th><th>norma</th>"
             f"<th class=num>casi</th><th>{head}</th></tr>")
    for cls, v in run["violations"].items():
        unit = f' <span class=muted>{e(v["unit"])}</span>' if v.get("unit") and v["count"] is not None else ""
        body += (f'<tr><td><a href="violazioni.html#{e(slug(cls))}">{e(cls)}</a></td><td class=muted>{e(v["norm"])}</td>'
                 f"<td class=num>{num(v['count'])}{unit}</td><td>{trend_html(v['trend'], months)}</td></tr>")
    body += "</table><h2>Per regione</h2><table><tr><th>regione</th><th class=num>enti</th><th class=num>non in regola (AT)</th><th>confidenza (AT)</th></tr>"
    reg = Counter(x["region"] for x in ents)
    regbad = Counter(x["region"] for x in ents if at_bad(x))
    groups = defaultdict(list)
    for x in ents:
        groups[x["region"]].append(x)
    for r0, n in reg.most_common():
        body += (f"<tr><td>{e(r0)}</td><td class=num>{num(n)}</td><td class=num>{num(regbad.get(r0, 0))}</td>"
                 f"<td>{cfbar(cf_at_tally(groups[r0]))}</td></tr>")
    body += "</table>" + cflegend()
    body += "<h2>Per categoria</h2><table><tr><th>categoria</th><th class=num>enti</th><th class=num>non in regola (AT)</th><th class=num>violazioni PVL</th><th>confidenza (AT)</th></tr>"
    cats = defaultdict(list)
    for x in ents:
        cats[x["category"]].append(x)
    for cat in sorted(cats):
        grp = cats[cat]
        gbad = sum(1 for x in grp if at_bad(x))
        gviol = sum(pvl_viol(x["pvl"]) for x in grp)
        body += (f"<tr><td>{e(cat)}</td><td class=num>{num(len(grp))}</td><td class=num>{num(gbad)}</td>"
                 f"<td class=num>{num(gviol)}</td><td>{cfbar(cf_at_tally(grp))}</td></tr>")
    body += "</table>" + cflegend()
    page(dest, "index.html", "Panoramica", body, run)


def discovery_overview(run: dict) -> str:
    """Conteggi dell'imbuto di scoperta AT dalla home per livello (at-discovery-0.1)."""
    from visibilita_pa.products.at.discovery import LABELS as DL, LEVELS
    d = run.get("at_discovery") or {}
    if not d:
        return ""
    oc, fl, nl = d.get("outcomes") or {}, d.get("found_at_level") or {}, d.get("not_linked_at_level") or {}
    b = ("<h2>Scoperta della sezione AT dalla home (imbuto L0–L5)</h2>"
         f'<p class=muted>{num(d["entities"])} enti passati nell\'imbuto (run {e(", ".join(d.get("runs") or []))}, '
         f'metodo <code>{e(d.get("method_version", ""))}</code>). Il livello è il primo che ha trovato la sezione '
         'dalla home; «non raggiungibile dalla home» solo dopo che tutti i livelli sono falliti. Il livello è un dato '
         '(«solo con JavaScript», «solo dopo il banner»), non una violazione.</p>'
         "<table><tr><th>livello</th><th class=num>trovata dalla home</th><th class=num>esistente, non collegata</th></tr>")
    for lv in LEVELS:
        if fl.get(lv) or nl.get(lv):
            b += (f"<tr><td>{e(DL.get(lv, lv))}</td><td class=num>{num(fl.get(lv, 0))}</td>"
                  f"<td class=num>{num(nl.get(lv, 0))}</td></tr>")
    b += "</table><table><tr><th>esito per ente</th><th class=num>enti</th></tr>"
    for k, n in sorted(oc.items(), key=lambda t: -t[1]):
        b += f"<tr><td>{e(DL.get(k, k))}</td><td class=num>{num(n)}</td></tr>"
    b += "</table>"
    if d.get("l5_pending"):
        b += f'<p class=muted>{num(d["l5_pending"])} enti in coda per la prova residenziale notturna (L5).</p>'
    return b


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def ent_link(x: dict, up: str = "") -> str:
    """Nome dell'ente, con link alla sua pagina solo se la pagina esiste (run veri: solo enti misurati)."""
    if x.get("page", True):
        return f'<a href="{up}{e(x["entity_id"])}.html">{e(x["name"])}</a>'
    return e(x["name"])


def entity_rows(ents) -> str:
    return "".join(
        f'<tr><td>{ent_link(x)}</td><td>{e(x["category"])}</td>'
        f'<td>{e(x["region"])}</td><td>{chip(x["at"]["status"])}</td><td>{cfchip(x["confidence"]["at"])}</td>'
        f'<td class=num>{num(x["pvl"]["cigs"])}</td><td class=num>{num(pvl_viol(x["pvl"]))}</td></tr>'
        for x in sorted(ents, key=lambda x: x["name"]))


ENT_HEAD = ("<table><tr><th>ente</th><th>categoria</th><th>regione</th><th>stato AT</th>"
            "<th>confidenza</th><th class=num>CIG</th><th class=num>CIG con violazioni</th></tr>")

SEARCH_JS = """<script>
(function(){var q=document.getElementById('q'),out=document.getElementById('res'),data=null;
function show(){var t=q.value.trim().toLowerCase();if(!data||t.length<3){out.innerHTML='';return;}
var r=[];for(var i=0;i<data.length&&r.length<60;i++){var d=data[i];
if(d[1].toLowerCase().indexOf(t)>=0||d[0].indexOf(t)===0)r.push(d);}
out.innerHTML=r.map(function(d){var n=d[1].replace(/[&<>"]/g,function(c){return '&#'+c.charCodeAt(0)+';'});
return '<li>'+(d[4]?'<a href="'+(d[5]||d[0])+'.html">'+n+'</a>':n)+' <span class=muted>· '+d[2]+' · '+d[3]+'</span></li>';}).join('')
||'<li class=muted>nessun ente</li>';}
q.addEventListener('input',function(){if(data)return show();fetch('index.json').then(function(r){return r.json();})
.then(function(j){data=j;show();});});})();
</script>"""


def build_entity_index_by_region(run, dest):
    """Indice per regione + ricerca (run veri, ~24.000 enti): una tabella sola sarebbe troppo pesante sul telefono."""
    ents = run["entities"]
    groups = defaultdict(list)
    for x in ents:
        groups[x["region"]].append(x)
    (dest / "enti").mkdir(parents=True, exist_ok=True)
    rows = [[x["entity_id"], x["name"], x["region"], lab(x["at"]["status"]), 1 if x.get("page", True) else 0]
            for x in sorted(ents, key=lambda x: x["name"])]
    # un'articolazione si trova per CF o nome e porta alla scheda dell'ente di appartenenza
    rows += [[o["entity_id"], f'{o["name"]} (articolazione di {x["name"]})', x["region"], lab(x["at"]["status"]),
              1 if x.get("page", True) else 0, x["entity_id"]]
             for x in sorted(ents, key=lambda x: x["name"]) for o in x.get("offices") or []]
    (dest / "enti" / "index.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")),
                                              encoding="utf-8")
    npage = sum(1 for x in ents if x.get("page", True))
    b = ("<h1>Enti</h1>"
         f'<p>{num(len(ents))} enti nel perimetro; pagina di dettaglio per i <b>{num(npage)}</b> con almeno una misura '
         '(sezione AT mappata o CIG nel mirror ANAC). Gli altri compaiono negli elenchi senza link: nessuna misura, '
         'stato ignoto.</p>'
         '<p><label>Cerca per nome o codice fiscale: <input id="q" type="search" autocomplete="off" '
         'style="width:100%;max-width:420px;padding:6px;font-size:16px"></label></p><ul id="res"></ul>' + SEARCH_JS +
         "<h2>Per regione</h2><table><tr><th>regione</th><th class=num>enti</th><th class=num>con pagina</th>"
         "<th class=num>AT misurata</th><th class=num>AT non in regola</th></tr>")
    for r0 in sorted(groups):
        grp = groups[r0]
        b += (f'<tr><td><a href="regione-{e(slug(r0))}.html">{e(r0)}</a></td><td class=num>{num(len(grp))}</td>'
              f'<td class=num>{num(sum(1 for x in grp if x.get("page", True)))}</td>'
              f'<td class=num>{num(sum(1 for x in grp if STATUS_CLS.get(x["at"]["status"]) != "muted"))}</td>'
              f'<td class=num>{num(sum(1 for x in grp if at_bad(x)))}</td></tr>')
        page(dest, f"enti/regione-{slug(r0)}.html", f"Enti — {r0}",
             f'<h1>Enti — {e(r0)}</h1><p><a href="index.html">← tutte le regioni</a></p>' + ENT_HEAD +
             entity_rows(grp) + "</table>", run)
    page(dest, "enti/index.html", "Enti", b + "</table>", run)


def discovery_html(x: dict) -> str:
    """Esito dell'imbuto di scoperta dalla home (at-discovery-0.1): un dato sull'ente, non una violazione."""
    from visibilita_pa.products.at.discovery import LABELS as DL, LINK_KIND_LABEL as KL
    d = x["at"].get("discovery")
    if not d:
        return ""
    tried = ", ".join(d.get("levels_tried") or [])
    if d["outcome"] == "found_from_home":
        txt = (f'Sezione <b>trovata al livello {e(d["level"])}</b> ({e(DL.get(d["level"], ""))}; metodo '
               f'<code>{e(d.get("method_version", ""))}</code>), {e(KL.get(d.get("link_kind", ""), d.get("link_kind", "")))}.')
        if d["level"] in ("L2", "L3", "L4", "L5"):
            txt += (' <span class=muted>Raggiungibile solo con un browser'
                    f'{" e interazione (banner, menu, clic)" if d["level"] != "L2" else " (JavaScript)"}: '
                    'un dato sulla facilità d\'accesso, non una violazione.</span>')
    elif d["outcome"] == "found_not_linked":
        txt = (f'Sezione esistente ({e(KL.get(d.get("link_kind", ""), ""))}, livello {e(d["level"])}) ma <b>non '
               f'raggiunta dalla home</b> con i livelli {e(tried)}.')
    else:
        txt = f'<b>{e(DL.get(d["outcome"], d["outcome"]))}</b> (livelli provati: {e(tried)}).'
    if d.get("l5_pending"):
        txt += ' <span class=muted>Prova residenziale (L5) in coda per la notte.</span>'
    return f'<p>Scoperta dalla home: {txt} <span class=muted>(imbuto L0–L5, pagina Metodo)</span></p>'


def resources_html(x: dict, run: dict) -> str:
    res = x["at"]["resources"]
    if not run.get("review"):
        return ("<table><tr><th>risorsa</th><th>host</th><th>relazione</th><th>scoperta via</th><th>esito</th></tr>" +
                "".join(f"<tr><td>{e(KIND_LABEL.get(r['kind'], r['kind']))}</td><td><code>{e(r['host'])}</code></td>"
                        f"<td>{e(RELATION_LABEL.get(r.get('relation', ''), r.get('relation', '')))}</td>"
                        f"<td>{e(VIA_LABEL.get(r.get('discovered_via', ''), r.get('discovered_via', '')))}</td>"
                        f"<td>{e(r.get('outcome', ''))}</td></tr>"
                        for r in res) + "</table>")
    if not res:
        return ('<p class=muted>Sezione non ancora misurata: la mappa AT di novembre parte dai link PVL e non ha '
                'trovato sezioni vive per questo ente; il giro AT completo (R4.5) non è ancora stato fatto. '
                'Stato <b>ignoto</b>, non una violazione.</p>')
    return ("<table><tr><th>sezione</th><th>gestore</th><th>scoperta via</th><th>esito</th><th>motori bloccati</th>"
            "<th>misurata</th><th>prove (sha256)</th></tr>" +
            "".join(f'<tr><td><a href="{e(r.get("url", ""))}" rel="nofollow noopener"><code>{e(r["host"])}</code></a>'
                    f'{" <span class=badge>" + e(RULE_BADGE[r["rule"]]) + "</span>" if r.get("rule") in RULE_BADGE else ""}'
                    f'{office_badge(r)}'
                    f'{" <span class=badge>avviso tecnico: catena TLS incompleta</span>" if r.get("tls_incomplete_chain") else ""}</td>'
                    f'<td>{e(PLATFORM_LABEL.get(r.get("relation", ""), r.get("relation", "")))}</td>'
                    f'<td>{e(VIA_LABEL.get(r.get("discovered_via", ""), r.get("discovered_via", "")))}'
                    f'{" · trovata al livello " + e((r.get("discovery") or {}).get("level", "")) if r.get("discovery") else ""}'
                    f'</td><td>{chip(r.get("status", ""))} '
                    f'{e(OUTCOME_LABEL.get(r.get("outcome", ""), r.get("outcome", "")))}</td>'
                    f'<td>{e(", ".join(r.get("engines_blocked") or []) or "—")}</td>'
                    f'<td>{e(r.get("measured_on", ""))}{" <span class=muted>(rimisura)</span>" if r.get("remeasured") else ""}</td>'
                    f'<td class=muted><code>{e((r.get("page_sha256") or "")[:12])}</code>'
                    f'{" robots <code>" + e(r["robots_sha256"][:12]) + "</code>" if r.get("robots_sha256") else ""}</td></tr>'
                    for r in res) + "</table>" +
            ('<p class=muted>L\'albo pretorio resta nella scheda ma non conta per lo stato AT dell\'ente: conta solo '
             'la sezione «Amministrazione trasparente». L\'albo può essere chiuso ai motori, o non raggiungibile '
             'dai datacenter anche su una piattaforma di terzi, senza violare l\'art. 9 c.1 d.lgs. 33/2013 '
             '(decisione del 1/12/2026). Si riconosce dal percorso, dal titolo della pagina o dal nome dell\'host '
             '(pagina Metodo).</p>'
             if any(r.get("rule") == "albo_pretorio" for r in res) else "") +
            ('<p class=muted>«avviso tecnico: catena TLS incompleta»: il server non invia il certificato '
             'intermedio; browser e motori di ricerca lo scaricano da soli (AIA) e la sezione è raggiungibile e '
             'indicizzabile. Non è una violazione; conviene correggere la configurazione del server.</p>'
             if any(r.get("tls_incomplete_chain") for r in res) else "") +
            ('<p class=muted>«articolazione»: sezione trovata dai link PVL di un ufficio dell\'ente con codice fiscale '
             'proprio. Conta per lo stato dell\'ente solo se sta sul dominio del suo sito istituzionale; le altre '
             'restano nella scheda ma non lo decidono (decisione del 1/12/2026).</p>'
             if any(r.get("office_cf") for r in res) else ""))


def linked_html(x: dict) -> str:
    """Enti autonomi collegati (decisione 1/12/2026): solo un collegamento, non sommati all'ente."""
    rows = x.get("linked_autonomous") or []
    if not rows:
        return ""

    def name(o):
        if o["in_perimeter"]:
            return f'<a href="{e(o["entity_id"])}.html">{e(o["name"])}</a>'
        return f'{e(o["name"])} <span class=muted>(fuori dal perimetro IPA)</span>'

    def at(o):
        return f'<a href="{e(o["at_url"])}" rel="nofollow noopener">sezione</a>' if o["at_url"] else "—"
    return (f"<h2>Enti autonomi collegati ({num(len(rows))})</h2>"
            "<p class=muted>Uffici legati all'ente che hanno sito e sezione «Amministrazione trasparente» propri, o "
            "che per legge dovrebbero averli: sono enti a sé, con CIG e AT propri, <b>non</b> contati qui "
            "(decisione del 1/12/2026).</p><table><tr><th>ente autonomo collegato</th><th>CF</th><th>corpo o rete</th>"
            "<th class=num>CIG (con le articolazioni)</th><th>sezione AT</th><th>base dell'autonomia</th></tr>" +
            "".join(f"<tr><td>{name(o)}</td><td><code>{e(o['entity_id'])}</code></td><td>{e(o['group']) or '—'}</td>"
                    f"<td class=num>{num(o['cigs'])}</td><td>{at(o)}</td><td class=muted>{e(o['basis'])}</td></tr>"
                    for o in rows) + "</table>")


OFFICE_MATCH_LABEL = {"ipa_sfe": "SFE di IndicePA", "override": "eccezione rivista a mano"}


def office_badge(r: dict) -> str:
    if not r.get("office_cf"):
        return ""
    scope = "" if r.get("office_scope") == "parent_site" else ", non conta"
    return f' <span class=badge>articolazione {e(r["office_cf"])}{scope}</span>'


def offices_html(x: dict) -> str:
    """Articolazioni con CF proprio contate nell'ente (decisione 1/12/2026): dettaglio per ufficio."""
    offs = x.get("offices") or []
    if not offs:
        return ""
    return (f"<h2>Articolazioni con codice fiscale proprio ({num(len(offs))})</h2>"
            "<p class=muted>Uffici dell'ente che compaiono come stazioni appaltanti con un codice fiscale loro "
            "(reparti, comandi, questure…). Non sono enti a sé: i loro CIG sono già sommati nei numeri PVL qui sopra. "
            "Fonte dell'abbinamento: dataset SFE di IndicePA (uffici che ricevono fatture elettroniche) o eccezione "
            "rivista a mano.</p>"
            "<table><tr><th>articolazione</th><th>CF</th><th class=num>CIG</th><th class=num>C1-bis</th>"
            "<th class=num>C1</th><th class=num>link irraggiungibili, confermati</th>"
            "<th class=num>link KO, candidati</th><th class=num>sezioni AT</th>"
            "<th>fonte</th></tr>" +
            "".join(f"<tr><td>{e(o['name'])}</td><td><code>{e(o['entity_id'])}</code></td>"
                    f"<td class=num>{num(o['cigs'])}</td><td class=num>{num(o['c1bis_missing'])}</td>"
                    f"<td class=num>{num(o['c1_missing'])}</td>"
                    f"<td class=num>{num(o['unreachable'])}</td><td class=num>{num(o['unreachable_candidate'])}</td>"
                    f"<td class=num>{num(o['at_sections'])}</td>"
                    f"<td>{e(OFFICE_MATCH_LABEL.get(o['match'], o['match']))}</td></tr>" for o in offs) + "</table>")


def pvl_html(x: dict, run: dict) -> str:
    p = x["pvl"]
    cards = PVL_CARDS_REAL if run.get("review") else [
        ("cigs", "CIG dal 2024"), ("c1_missing", "senza link (C1)"), ("unreachable", "link irraggiungibile (C3)"),
        ("generic", "link generico (C5)"), ("ok", "in regola")]
    b = "<h2>PVL</h2>"
    if run.get("review") and not p.get("measured"):
        return b + '<p class=muted>Nessun CIG dal 2024 nel mirror ANAC per questo codice fiscale.</p>'
    b += "<div class=cards>"
    for k, l in cards:
        if k in p and not (k in ("link_legacy_govit", "link_internal_host", "link_host_typo",
                                 "tls_incomplete_chain") and not p[k]):
            b += f'<div class="card"><div class="n">{num(p[k])}</div><div class="l">{e(l)}</div></div>'
    b += "</div>"
    if run.get("review"):
        b += ('<p class=muted>C1-bis e C1 sono letture dello snapshot del mirror ANAC (misurati, non ancora '
              'confermati sulla PVL); gli stati giuridici sono <b>proposti</b> fino alla validazione R2.5. '
              'Link irraggiungibili confermati: KO in 3 giorni diversi dal server e KO anche dalla controprova da '
              'casa; quelli non ancora riprovati da casa sono contati a parte come candidati. Un KO di un solo '
              'giorno non è una violazione. '
              '«Bloccato solo ai datacenter»: la controprova da una connessione domestica lo apre, quindi non è '
              'contato come irraggiungibile. Il campione L1 non copre ogni link: «non nel campione» = non misurato.</p>')
        b += f'<p class=muted>{e(CF_SCOPE)}</p>'
    cfx = x["confidence"]
    if any(cfx["pvl"].values()):
        b += ("<p>Confidenza delle violazioni PVL:</p>" + cfbar(cfx["pvl"]) + cflegend() +
              '<p class=muted>Verso l\'ente (PEC, pagina pubblica) contano solo i CIG '
              f'{cfchip("confirmed")}: {num(cfx["pvl"]["confirmed"])} su '
              f'{num(sum(cfx["pvl"].values()))}.</p>')
    return b


def build_entities(run, dest):
    ents = run["entities"]
    if run.get("entity_index") == "by_region":
        build_entity_index_by_region(run, dest)
    else:
        page(dest, "enti/index.html", "Enti", "<h1>Enti</h1>" + ENT_HEAD + entity_rows(ents) + "</table>", run)
    for x in ents:
        if not x.get("page", True):
            continue
        p = x["pvl"]
        b = (f"<h1>{e(x['name'])}</h1><p class=muted>{e(x['category'])} · {e(x['region'])} · CF {e(x['entity_id'])} · "
             f"piattaforma: {e(PLATFORM_LABEL.get(x['platform'], x['platform']))}</p>")
        if x.get("autonomous"):
            a = x["autonomous"]
            b += (f'<p>{autonomy_button()} <span class=muted>collegato a {e(a.get("linked_to", ""))}'
                  f'{" · " + e(a["group"]) if a.get("group") else ""}'
                  f'{" · " + num(a["units"]) + " articolazioni" if a.get("units") else ""}</span></p>'
                  f'<p class=muted>Base dell\'autonomia: {e(a.get("basis", ""))}</p>')
        if x.get("site_note"):
            b += (f"<p class=muted>Sito IPA: {e(x['site_note'])} (registro, non una violazione; decisione del "
                  "1/12/2026).</p>")
        cfx = x["confidence"]
        b += f"<h2>Amministrazione trasparente {chip(x['at']['status'])} {cfchip(cfx['at'])}</h2>"
        sig = cfx.get("at_signals") or {}
        if sig:
            b += (f'<p class=muted>Livello di confidenza: <b>{e(CF_LABEL[cfx["at"]])}</b> ({e(CF_DESC[cfx["at"]])}).</p>'
                  '<details><summary>Dettagli tecnici del livello</summary><p class=muted>' +
                  ", ".join(f"<code>{e(k)}={e(v)}</code>" for k, v in sig.items() if v not in ("", None)) +
                  "</p></details>")
        b += resources_html(x, run)
        b += discovery_html(x)
        if run.get("review"):
            b += "<p class=muted>Ricerca interna e coincidenza delle vie ANAC/home: non ancora misurate.</p>"
        else:
            b += (f"<p>Ricerca interna: <b>{e(x['at']['search'])}</b> · vie ANAC/home: <b>{e(x['at']['paths_agree'])}</b> · "
                  'ogni esito linka le sue prove (sha256, tracce) <span class=muted>[nel run vero]</span></p>')
        b += pvl_html(x, run)
        b += offices_html(x)
        b += linked_html(x)
        if x.get("rup"):
            b += ("<h3>RUP (solo nel disegno con dati finti: nome e iniziale)</h3><table><tr><th>RUP</th><th class=num>CIG</th><th class=num>violazioni</th></tr>" +
                  "".join(f"<tr><td>{e(r['display'])}</td><td class=num>{r['cigs']}</td><td class=num>{r['violations']}</td></tr>" for r in x["rup"]) + "</table>")
        b += "<h2>Storico e cambiamenti</h2><table><tr><th>mese</th><th>stato AT</th><th class=num>violazioni PVL</th></tr>"
        for h in x["history"]:
            pv = "—" if h["pvl_violations"] is None else num(h["pvl_violations"])
            b += f"<tr><td>{e(h['month'])}</td><td>{chip(h['at_status'])}</td><td class=num>{pv}</td></tr>"
        now = x["at"].get("measured_on") if x["history"] and x["at"].get("measured_on") else run["run_id"][:7]
        b += f"<tr><td><b>{e(now)}</b></td><td>{chip(x['at']['status'])}</td><td class=num>{num(pvl_viol(p))}</td></tr></table>"
        if x["at"].get("changes"):
            b += "<h3>Cambiamenti delle sezioni</h3>" + changes_table(x["at"]["changes"], run, with_entity=False)
        if not x["history"] and not x["at"].get("changes") and run.get("review"):
            b += "<p class=muted>Primo run: lo storico comincia da questo mese.</p>"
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
    if run.get("review"):
        b = b.replace("<table>", '<p class=muted>Qui «piattaforma» è il gestore dell\'host della sezione AT trovata dai '
                      'link PVL (dominio registrabile); solo enti con sezione misurata. «Bloccati» = almeno una sezione '
                      'viva non indicizzabile o respinta ai client automatici.</p><table>', 1)
    groups = defaultdict(list)
    for x in run["entities"]:
        groups[x["platform"]].append(x)
    if run.get("review"):
        # «da approfondire» era sempre 0 e la confidenza uguale su ogni riga: al loro posto la data della misura
        b = b.replace("<th>confidenza (AT)</th><th class=num>da approfondire</th>", "<th>misurata</th>")
    for n, p in sorted(run["platforms"].items(), key=lambda kv: -kv[1]["blocked"]):
        t = cf_at_tally(groups[n])
        if run.get("review"):
            days = sorted(x["at"].get("measured_on") or "" for x in groups[n] if x["at"].get("measured_on"))
            when = (days[0] if days[0] == days[-1] else f"{days[0]} → {days[-1]}") if days else "—"
            mid = f'<td style="white-space:nowrap">{e(when)}</td>'
        else:
            mid = f"<td>{cfbar(t)}</td><td class=num>{num(t['candidate'] + t['unknown'])}</td>"
        b += (f"<tr><td>{e(PLATFORM_LABEL.get(n, n))}</td><td class=num>{num(p['entities'])}</td>"
              f"<td class=\"num bad\">{num(p['blocked'])}</td>{mid}"
              f"<td class=muted>{e(p['fixable_note'])}</td></tr>")
    b += "</table>"
    if not run.get("review"):
        b += cflegend() + ('<p class=muted>«Da approfondire» = enti con esito candidato o ignoto sulla piattaforma: '
                           'dove il gestore è lo stesso, spesso anche la controprova è una sola per tutti.</p>')
    page(dest, "piattaforme.html", "Piattaforme", b, run)


def build_violations(run, dest):
    b = "<h1>Violazioni</h1><p>Una pagina per classe: definizione, norma, come si misura, enti coinvolti, trend.</p>"
    t = cf_pvl_tally(run["entities"])
    b += ('<div class="note">Confidenza complessiva delle violazioni PVL: ' + cfbar(t) +
          " ".join(f'{cfchip(lv)} <b>{num(t[lv])}</b>' for lv in CF_LEVELS) +
          ' — i conteggi qui sotto includono tutti i livelli; verso gli enti contano solo i confermati.'
          + (f' {e(CF_SCOPE)}' if run.get("review") else "") + '</div>')
    months = len(run.get("months") or []) or 5
    for cls, v in run["violations"].items():
        unit = f' {e(v["unit"])}' if v.get("unit") and v["count"] is not None else ""
        b += (f'<h2 id="{e(slug(cls))}">{e(cls)}</h2><p><b>Norma:</b> {e(v["norm"])} · <b>prodotto:</b> '
              f'{e(v["product"].upper())} · <b>casi:</b> {num(v["count"])}{unit}</p>')
        if v.get("trend"):
            b += f'<p>Trend: {trend_html(v["trend"], months)}</p>' if months == 1 else spark(v["trend"])
        if v.get("note"):
            b += f'<p class=muted>{e(v["note"])}</p>'
        if run.get("review"):
            how = HOW_MEASURED.get(v.get("code", ""), "v. la pagina Metodo")
            b += (f'<p class=muted>Come si misura: {e(how)}. Dettagli nella pagina <a href="metodo.html">Metodo</a> '
                  f'({e(run["method_version"])}).</p>')
        else:
            b += ('<p class=muted>Come si misura: v. la pagina <a href="metodo.html">Metodo</a> (versione '
                  f'{e(run["method_version"])}); ogni caso elenca le prove (sha256, tracce, origine, client, date) '
                  "e la persistenza (≥ 3 misure in giorni diversi). [Elenco degli enti coinvolti nel run vero]</p>")
        if v.get("top"):
            known = {x["entity_id"]: x for x in run["entities"]}
            b += ("<details><summary>Enti con più casi (primi 20)</summary><table><tr><th>ente</th>"
                  f"<th class=num>{'CIG del caso' if v['product'] == 'pvl' else 'CIG dal 2024'}</th></tr>" +
                  "".join(f'<tr><td>{ent_link(known.get(t["entity_id"], t), "enti/")}</td><td class=num>{num(t["n"])}</td></tr>'
                          for t in v["top"]) + "</table></details>")
    page(dest, "violazioni.html", "Violazioni", b, run)


def change_what(c: dict) -> str:
    """Testo del cambiamento: i run dummy lo portano già, quelli veri portano i codici prima/dopo."""
    if c.get("what"):
        return e(c["what"])
    t = (f'<code>{e(c.get("host", ""))}</code>: {chip(c.get("before_status", ""))} → {chip(c.get("after_status", ""))}'
         if c.get("before_status") or c.get("after_status") else f'<code>{e(c.get("host", ""))}</code>')
    if c.get("cause"):
        t += f' <span class=muted>({e(CAUSE_LABEL.get(c["cause"], c["cause"]))})</span>'
    return t


def changes_table(changes: list[dict], run: dict, with_entity: bool = True, up: str = "") -> str:
    real = any("before_status" in c for c in changes)
    b = ("<table><tr><th>" + ("data" if real else "mese") + "</th>" + ("<th>ente</th>" if with_entity else "") +
         "<th>cambiamento</th><th>direzione</th>" + ("<th>prove (robots sha256 prima → dopo)</th>" if real else "") +
         "</tr>")
    for c in changes:
        d = DIRECTION_LABEL.get(c["direction"], c["direction"])
        cl = "ok" if d == "migliorato" else "bad" if d == "peggiorato" else "muted"
        ev = ""
        if real:
            ev = (f'<td class=muted><code>{e((c.get("robots_before") or "")[:12]) or "—"}</code> → '
                  f'<code>{e((c.get("robots_after") or "")[:12]) or "—"}</code>'
                  f'{"<br>Last-Modified " + e(c["robots_last_modified"]) if c.get("robots_last_modified") else ""}</td>')
        b += (f'<tr><td>{e(c.get("date") or c["month"])}</td>' +
              (f'<td><a href="{up}enti/{e(c["entity_id"])}.html">{e(c["name"])}</a></td>' if with_entity else "") +
              f'<td>{change_what(c)}</td><td class="{cl}">{e(d)}</td>{ev}</tr>')
    return b + "</table>"


def build_changes(run, dest):
    b = ("<h1>Registro dei cambiamenti</h1><p>Il diff di ogni run rispetto al precedente "
         "(<code>changes/</code> nel repo dati): che cosa è migliorato, che cosa è peggiorato.</p>")
    ch = run["changes"]
    if ch and any("before_status" in c for c in ch):
        agg = Counter((c.get("host", ""), c.get("cause", ""), c["direction"]) for c in ch)
        b += ("<h2>In sintesi</h2><table><tr><th>host</th><th>causa</th><th>direzione</th><th class=num>sezioni</th>"
              "<th class=num>enti</th></tr>")
        for (h, cause, d), n in agg.most_common(30):
            ents = len({c["entity_id"] for c in ch if (c.get("host", ""), c.get("cause", ""), c["direction"]) == (h, cause, d)})
            b += (f"<tr><td><code>{e(h)}</code></td><td>{e(CAUSE_LABEL.get(cause, cause) or '—')}</td>"
                  f"<td>{e(DIRECTION_LABEL.get(d, d))}</td><td class=num>{num(n)}</td><td class=num>{num(ents)}</td></tr>")
        b += ("</table><p class=muted>Ogni cambiamento confronta la misura di novembre con la rimisura della stessa "
              "sezione; le prove sono gli sha256 del robots.txt prima e dopo e la sua data Last-Modified.</p>"
              f"<details><summary>Tutti i cambiamenti ({num(len(ch))})</summary>" + changes_table(ch, run) +
              "</details>")
    else:
        b += changes_table(ch, run)
    if not ch:
        b += '<p class=muted>Primo run sui dati veri: il registro comincia dal prossimo run, nel confronto con questo.</p>'
    page(dest, "cambiamenti.html", "Cambiamenti", b, run)


ARTICLE_COL = {"cigs_bad": "CIG con link invalidi", "cigs_unreachable": "CIG con link irraggiungibile, confermato",
               "cigs_datacenter_blocked": "CIG bloccati ai datacenter", "entities_blocked": "enti bloccati"}


def build_articles(run, dest):
    b = "<h1>Articoli</h1><p>Analisi generate dal software a ogni run; ogni numero linka la misura. Pubblicati solo dopo revisione.</p>"
    for a in run["articles"]:
        if not a["data"]:
            continue
        b += f'<h2 id="{e(a["slug"])}">{e(a["title"])}</h2><p>{e(a["lead"])}</p><table>'
        ks = list(a["data"][0].keys())
        b += "<tr>" + "".join(f"<th>{e(ARTICLE_COL.get(k, k))}</th>" for k in ks) + "</tr>"
        for row in sorted(a["data"], key=lambda r: -list(r.values())[1]):
            b += "<tr>" + "".join(f"<td class=num>{num(row[k])}</td>" if isinstance(row[k], int) else
                                  f"<td><code>{e(row[k])}</code></td>" if k == "host" else
                                  f"<td>{e(row[k])}</td>" for k in ks) + "</tr>"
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
    """Pagina «Approfondimento»: la coda di ciò che NON è ancora confermato
    (confidence-0.1 regola 3: candidate + unknown ordinati = che cosa manca)."""
    ents = run["entities"]
    at_t, pvl_t = cf_at_tally(ents), cf_pvl_tally(ents)
    queue = [x for x in ents if x["confidence"]["at"] in ("candidate", "unknown")]
    b = ("<h1>Approfondimento</h1>"
         "<blockquote>Tutto ciò che ha confidenza più bassa di «confermato», con il costo stimato per salire "
         "di livello. Scala " + e(run.get("confidence_version", "confidence-0.1")) +
         ": il livello è derivato dai campi misurati, ricalcolabile su ogni run senza rimisurare.</blockquote>")
    b += '<div class="cards">'
    for lv in CF_LEVELS:
        b += (f'<div class="card"><div class="n">{num(at_t[lv])}</div><div class="l">enti AT {e(CF_LABEL[lv])}</div></div>')
    b += (f'<div class="card"><div class="n">{num(pvl_t["candidate"] + pvl_t["unknown"])}</div>'
          '<div class="l">CIG PVL da approfondire</div></div></div>')
    b += "<h2>La scala</h2><table><tr><th>livello</th><th>definizione</th><th>per salire di livello</th></tr>"
    for lv in CF_LEVELS:
        b += (f"<tr><td>{cfchip(lv)}</td><td>{e(CF_DESC[lv])}</td>"
              f"<td class=muted>{e(CF_UPGRADE.get(lv, '—'))}</td></tr>")
    b += "</table>"
    b += "<h2>Livello × esito AT</h2><table><tr><th>esito</th><th class=num>enti</th>"
    b += "".join(f"<th class=num>{e(CF_LABEL[lv])}</th>" for lv in CF_LEVELS) + "</tr>"
    by_out = defaultdict(list)
    for x in ents:
        by_out[x["at"]["outcome"]].append(x)
    for out in sorted(by_out):
        grp = by_out[out]
        t = cf_at_tally(grp)
        b += (f"<tr><td>{e(OUTCOME_LABEL.get(out, out))}</td><td class=num>{num(len(grp))}</td>" +
              "".join(f"<td class=num>{num(t[lv]) if t[lv] else ''}</td>" for lv in CF_LEVELS) + "</tr>")
    b += "</table>"
    b += "<h2>Coda per piattaforma</h2><table><tr><th>piattaforma</th><th class=num>candidati</th><th class=num>ignoti</th><th>leva</th></tr>"
    by_plat = defaultdict(list)
    for x in queue:
        by_plat[x["platform"]].append(x)
    for pname in sorted(by_plat):
        grp = by_plat[pname]
        nc = sum(1 for x in grp if x["confidence"]["at"] == "candidate")
        b += (f"<tr><td>{e(PLATFORM_LABEL.get(pname, pname))}</td><td class=num>{num(nc)}</td><td class=num>{num(len(grp) - nc)}</td>"
              f"<td class=muted>{'giro AT completo (R4.5)' if pname == 'not_measured' else 'una controprova sul gestore può chiudere tutti i suoi enti'}</td></tr>")
    b += "</table>"
    b += ("<h2>Coda degli enti</h2><p class=muted>Ordinata per peso (violazioni PVL) dentro ogni livello: "
          "da dove conviene partire.</p>"
          "<table><tr><th>ente</th><th>piattaforma</th><th>esito AT</th><th>livello</th>"
          "<th class=num>violazioni PVL</th><th>prossimo passo</th></tr>")
    order = {"unknown": 0, "candidate": 1}
    for x in sorted(queue, key=lambda x: (order[x["confidence"]["at"]], -pvl_viol(x["pvl"])))[:30]:
        lv = x["confidence"]["at"]
        nxt = ("giro AT completo (R4.5)" if x["at"]["status"] == "at_not_measured" else CF_UPGRADE.get(lv, "—"))
        b += (f'<tr><td>{ent_link(x, "enti/")}</td>'
              f'<td class=muted>{e(PLATFORM_LABEL.get(x["platform"], x["platform"]))}</td>'
              f'<td>{e(OUTCOME_LABEL.get(x["at"]["outcome"], x["at"]["outcome"]))}</td><td>{cfchip(lv)}</td>'
              f'<td class=num>{num(pvl_viol(x["pvl"]))}</td><td class=muted>{e(nxt)}</td></tr>')
    b += "</table>"
    months = run.get("months", [])
    if months and run.get("dummy"):
        b += ("<h2>Andamento della coda</h2><p class=muted>Quanti enti restano sotto «confermato» a ogni "
              "ciclo: la coda deve scendere. [Serie vera nel run reale; qui andamento finto]</p>" +
              spark([max(1, len(queue) + (7 - 3 * i)) for i in range(len(months))]))
    page(dest, "approfondimento.html", "Approfondimento", b, run)


def build_method(run, dest):
    md = (ROOT / "METODO.md").read_text(encoding="utf-8")
    page(dest, "metodo.html", "Metodo", autonomy_note(run) + md_min(privacy.mask_ipv4(md)), run)


def build_rup(run, dest):
    b = ("<h1>RUP (bozza del disegno, dati finti)</h1><blockquote>Vista per RUP con nome e iniziale del cognome "
         "(decisione 5/11), solo nel disegno con dati finti: sui dati veri non c'è finché Fabio non decide "
         "(ANALISI A4); nel ciclo le violazioni per RUP viaggiano nella notifica all'ente, tramite "
         "l'RPCT.</blockquote>"
         "<table><tr><th>RUP</th><th>ente</th><th class=num>CIG</th><th class=num>violazioni</th></tr>")
    rups = [(r, x) for x in run["entities"] for r in x["rup"]]
    for r, x in sorted(rups, key=lambda t: -t[0]["violations"])[:40]:
        b += (f'<tr><td>{e(r["display"])}</td><td><a href="enti/{e(x["entity_id"])}.html">{e(x["name"])}</a></td>'
              f'<td class=num>{r["cigs"]}</td><td class=num>{r["violations"]}</td></tr>')
    b += "</table>"
    page(dest, "rup.html", "RUP (bozza)", b, run)


def withhold_private_names(run: dict) -> int:
    """Denominazioni di soggetti privati con nomi di persona (società di persone, imprese di famiglia, condomini):
    non si pubblicano, nemmeno da un run.json scritto prima della regola (core/privacy.py). Ritorna quante."""
    hidden = {}
    for x in run["entities"]:
        name = privacy.public_name(x["name"], public_body=not privacy.is_private_ipa_category(x.get("category")))
        if name != x["name"]:
            hidden[x["entity_id"]], x["name"] = name, name
    if hidden:
        for c in run.get("changes") or []:
            c["name"] = hidden.get(c.get("entity_id"), c.get("name"))
        for v in (run.get("violations") or {}).values():
            for t in v.get("top") or []:
                t["name"] = hidden.get(t.get("entity_id"), t.get("name"))
        for x in run["entities"]:
            for c in x["at"].get("changes") or []:
                c["name"] = hidden.get(c.get("entity_id"), c.get("name"))
    return len(hidden)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Sito statico delle dashboard")
    ap.add_argument("data_pos", nargs="?", type=Path, help=argparse.SUPPRESS)
    ap.add_argument("out_pos", nargs="?", type=Path, help=argparse.SUPPRESS)
    ap.add_argument("--data", type=Path, help="run.json (default build/dummy/run.json)")
    ap.add_argument("--out", type=Path, help="cartella del sito (default build/site)")
    a = ap.parse_args(argv if argv is not None else sys.argv[1:])
    src = a.data or a.data_pos or ROOT / "build" / "dummy" / "run.json"
    dest = a.out or a.out_pos or ROOT / "build" / "site"
    run = json.loads(src.read_text(encoding="utf-8"))
    if not run.get("dummy"):
        withhold_private_names(run)
    dest.mkdir(parents=True, exist_ok=True)
    if run.get("css_file"):
        (dest / "style.css").write_text(CSS, encoding="utf-8")
    steps = [build_index, build_entities, build_platforms, build_violations,
             build_changes, build_articles, build_insight, build_method]
    if run.get("rup", True):  # i run veri non portano dati personali: nessuna pagina RUP
        steps.append(build_rup)
    for f in steps:
        f(run, dest)
    n = len(list(dest.rglob("*.html")))
    print(f"sito in {dest}: {n} pagine")
    return 0


if __name__ == "__main__":
    sys.exit(main())
