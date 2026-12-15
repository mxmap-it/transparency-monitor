"""Generatore del sito statico delle dashboard (ROADMAP R1.2-R1.3). Solo libreria standard.

Uso: python -m visibilita_pa.dashboards.build [--data run.json] [--out dest]   (anche posizionali: [run.json] [dest])
Default: build/dummy/run.json -> build/site/. Con dati dummy ogni pagina porta il banner di revisione.
Run veri (tools/make_real_data.py -> build/real/run.json -> build/site-real/, pubblico dal 1/12/2026 sera per
decisione di Fabio, decisions/publication-2026-12-01.md): banner con gli stati proposti (R2.5), fonti in ogni pagina,
stati non misurati mostrati come ignoti, nessuna pagina RUP, pagine ente solo per gli enti misurati.
Le pagine sono quelle della SPECIFICA §2: panoramica, ente, RUP (solo nel disegno con dati finti), piattaforma/hoster,
violazione, cambiamenti, articoli, metodo; più «Come verificare» (verifica.html).
Doppia statistica (confidence-0.2, decisione di Fabio su D1 e D2 del 2/12/2026): ogni numero di testa AT e PVL ha due
cifre affiancate, «confermato» e «non conformità candidata», mai sommate; ogni cifra candidata porta alla spiegazione
di come chiunque può verificarla. Le pagine sono indicizzabili (D9, 2/12/2026: niente meta robots noindex).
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
from visibilita_pa.core import confidence, privacy  # noqa: E402
from visibilita_pa.dashboards import charts as CH  # noqa: E402
from visibilita_pa.dashboards import portal  # noqa: E402
from visibilita_pa.dashboards import perimeter_diagram as PD  # noqa: E402
from visibilita_pa.dashboards import violation_diagrams as VD  # noqa: E402
from visibilita_pa.dashboards import workflow_diagrams as WD  # noqa: E402

CSS = """
:root{--bg:#fff;--fg:#1a1a1a;--muted:#5d7083;--card:#fff;--line:#d9dadb;--accent:#0066cc;
--ok:#008758;--warn:#a66300;--bad:#cc334d;--chip:#f0f6fc}
.tm-main{max-width:1180px;overflow-wrap:break-word}
.dummy{background:#8a2be21a;border:1px dashed #8a2be2;color:inherit;padding:8px 12px;border-radius:8px;margin:14px 0;font-size:14px}
.tm-main h1{font-size:2rem;margin:8px 0 10px}.tm-main h2{font-size:1.5rem;margin:30px 0 10px}
.tm-main h3{font-size:1.15rem;margin:20px 0 8px}
.tm-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:16px 0}
.tm-card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.tm-card .n{font-size:26px;font-weight:700}.tm-card .l{color:var(--muted);font-size:13px}
.figs{display:flex;flex-wrap:wrap;gap:4px 22px;margin-top:4px}.figs .n{font-size:24px}
.tm-card.wide{grid-column:span 2}@media (max-width:520px){.tm-card.wide{grid-column:auto}}
.verify h3{margin-top:14px}.verify dt{font-weight:600;margin-top:6px}.verify dd{margin:2px 0 6px 0}
.tm-main table{border-collapse:collapse;width:100%;margin:10px 0;background:var(--card);font-size:15px}
.tm-main th,.tm-main td{border:1px solid var(--line);padding:6px 9px;text-align:left;vertical-align:top}
.tm-main th{background:var(--chip);font-weight:600}.tm-main td.num,.tm-main th.num{text-align:right}
.tm-chip{display:inline-block;padding:1px 9px;border-radius:999px;font-size:13px;background:var(--chip)}
.ok{color:var(--ok)}.warn{color:var(--warn)}.bad{color:var(--bad)}
.muted{color:var(--muted)}
.bar{display:flex;height:14px;border-radius:7px;overflow:hidden;border:1px solid var(--line);margin:6px 0}
.bar div{height:100%}
.spark{display:flex;gap:2px;align-items:flex-end;height:34px}.spark i{width:9px;background:var(--accent);opacity:.75;border-radius:2px 2px 0 0}
blockquote{border-left:3px solid var(--accent);margin:10px 0;padding:4px 12px;color:var(--muted);background:var(--card)}
.tm-run{margin-top:40px;color:var(--muted);font-size:14px;border-top:1px solid var(--line);padding-top:12px}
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
.tm-main code{overflow-wrap:anywhere;word-break:break-word}
.tw code{overflow-wrap:normal;word-break:normal}
pre{white-space:pre-wrap;overflow-wrap:anywhere}
.tm-chip,.cf,.tm-badge{white-space:nowrap}td .tm-chip{display:inline-block;margin:1px 0}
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
.tm-badge{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;border:1px dashed var(--muted);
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

STATUS_CLS = {"pienamente accessibile e indicizzabile": "ok", "accessibile ma non indicizzabile": "warn",
              "accessibile solo a browser": "warn", "bloccato dal datacenter": "warn",
              "sezione introvabile dalla home": "bad", "sezione assente o irraggiungibile": "bad",
              "fonti discordanti": "warn",
              # codici dei run veri (tools/make_real_data.py)
              "at_compliant": "ok", "at_not_indexable": "warn", "at_browser_only": "warn",
              "at_datacenter_blocked": "warn", "at_tls_invalid": "warn", "at_unstructured": "warn", "at_not_measured": "muted",
              "at_not_live": "muted"}
STATUS_LABEL = {"at_compliant": "sezioni vive indicizzabili", "at_not_indexable": "accessibile ma non indicizzabile",
                "at_browser_only": "accessibile solo a browser",
                "at_datacenter_blocked": "raggiungibile da casa, bloccata ai datacenter",
                "at_tls_invalid": "presente, ma con certificato TLS non valido",
                "at_unstructured": "presente, ma senza la struttura obbligatoria",
                "at_not_measured": "non ancora misurata",
                "at_not_live": "non più sezione viva"}  # solo nei cambiamenti (map.py remeasure)
STATUS_COLOR = {"ok": "var(--ok)", "warn": "var(--warn)", "bad": "var(--bad)", "muted": "var(--muted)"}
# esiti AT dei run veri (verdetti at-map-0.2, products/at/indexability.VERDICTS) e nomi dei gestori
OUTCOME_LABEL = {"indexable": "indicizzabile", "unstructured": "non strutturata secondo l'allegato A", "blocked_robots_home": "bloccata dal robots.txt del sito istituzionale",
                 "blocked_robots_section": "bloccata dal robots.txt dell'host della sezione",
                 "blocked_noindex": "esclusa con noindex", "blocked_waf_ua": "respinta dal WAF per User-Agent",
                 "blocked_waf_ip": "respinta dal WAF per IP/ASN", "blocked_challenge": "challenge JavaScript",
                 "login_required": "richiede autenticazione", "rate_limited": "limite di traffico",
                 "datacenter_blocked": "bloccata ai datacenter, raggiungibile da casa",
                 "not_measured": "non ancora misurata", "not_decidable": "non decidibile",
                 # difetti TLS della sezione (at-tls-0.1, tools/tls_recheck.py)
                 "tls_expired": "certificato TLS scaduto", "tls_hostname_mismatch": "certificato TLS di un altro nome",
                 "tls_unverifiable_chain": "certificato TLS non verificabile", "tls_self_signed": "certificato TLS autofirmato",
                 "tls_handshake_failed": "connessione TLS non riuscita", "tls_invalid": "certificato TLS non valido",
                 "tls_weak_handshake": "connessione TLS con parametri deboli, rifiutata dai browser"}
PLATFORM_LABEL = {"own_site": "sito proprio dell'ente", "other_third_party": "altri hoster terzi (< 10 enti)",
                  "not_measured": "non misurato"}
# schede PVL della pagina ente: run veri (stati giuridici «proposti», R2.5); C1-bis e C1 solo come non conformità
# candidate (D2), le letture grezze nella riga informativa
PVL_CARDS_REAL = [("cigs", "CIG dal 2024"),
                  ("c1bis_candidate", "senza avviso PVL, non conformità candidata (C1-bis, proposto)"),
                  ("c1_candidate", "avviso senza link, non conformità candidata (C1, proposto)"),
                  ("unreachable", "link irraggiungibile, confermato (3 giorni e da casa)"),
                  ("unreachable_candidate", "link KO dal server, controprova da casa in corso (candidato)"),
                  ("datacenter_blocked", "link bloccato solo ai datacenter"),
                  ("unreachable_pending", "link KO non ancora confermato"),
                  ("generic", "link generico (C5)"), ("ok", "link raggiungibile"),
                  ("link_host_typo", "link con l'indirizzo scritto male (violazione)"),
                  ("link_legacy_govit", "link a un dominio .gov.it scaduto (violazione)"),
                  ("link_internal_host", "link a un host interno o di collaudo (violazione)"),
                  ("link_malformed", "link scritto male (violazione)"),
                  ("tls_incomplete_chain", "avviso tecnico: catena TLS incompleta, link raggiungibile (non violazione)"),
                  ("link_not_sampled", "link non nel campione L1"),
                  ("to_verify_under_5k", "esenzione < 5.000 € da verificare (proposto)"),
                  ("not_decidable", "non decidibili (recenti, adesioni, serie A)")]


# tono di ogni esito PVL nella scheda ente (T-011): bad = violazione confermata, warn = candidata o da verificare,
# ok = in regola, muted = fuori misura o non decidibile
PVL_TONE = {"unreachable": "bad", "link_host_typo": "bad", "link_legacy_govit": "bad", "link_internal_host": "bad",
            "link_malformed": "bad", "c1bis_candidate": "warn", "c1_candidate": "warn", "unreachable_candidate": "warn",
            "datacenter_blocked": "muted", "unreachable_pending": "warn", "to_verify_under_5k": "warn",
            "ok": "ok", "tls_incomplete_chain": "ok", "generic": "muted", "link_not_sampled": "muted",
            "not_decidable": "muted"}
# chiavi PVL che sono violazioni (confermate e candidate): la loro somma è il riquadro e la tabella per classe; un KO
# di un solo giorno (`unreachable_pending`) non è una violazione (regola dei 3 giorni). C1-bis e C1 contano solo come
# non conformità candidate dello stato per CIG (D2); i run senza stato per CIG (dummy) usano le chiavi grezze.
PVL_VIOLATION_KEYS = ("c1bis_candidate", "c1_candidate", "unreachable", "unreachable_candidate", "generic",
                      "link_internal_host", "link_host_typo", "link_legacy_govit", "link_malformed")
PVL_VIOLATION_KEYS_RAW = ("c1bis_missing", "c1_missing", "unreachable", "unreachable_candidate", "generic",
                          "link_internal_host", "link_host_typo", "link_legacy_govit")
# doppia statistica (confidence-0.2): etichette delle due cifre e ancore della pagina «Come verificare» per classe
FIG_LABEL = {"confirmed": "confermato", "candidate": "non conformità candidata"}
VERIFY_PAGE = "verifica.html"
VERIFY_ANCHOR = {"c1bis_candidate": "c1bis", "c1_candidate": "c1", "unreachable": "c2c3",
                 "unreachable_candidate": "c2c3", "link_internal_host": "link-internal", "link_host_typo": "link-typo",
                 "link_legacy_govit": "link-govit", "link_malformed": "link-malformed",
                 "at_not_indexable": "at-robots", "at_browser_only": "at-waf", "at_datacenter_blocked": "at-datacenter",
                 "at_tls_invalid": "at-tls", "at_unstructured": "at-struttura"}
C1_INFO_LABEL = {"exempt_interpretation": "esenti per interpretazione", "not_decidable": "non decidibili",
                 "system_defect": "difetto di sistema (avvio della PCP)"}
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
    "at_tls_invalid": "la sezione trovata dall'imbuto non passa la verifica del certificato TLS (scaduto, di un altro "
                      "nome, non verificabile o autofirmato) e Chrome vero mostra un avviso di "
                      "sicurezza prima della pagina. La si legge comunque oltre il certificato, come farebbe chi "
                      "accetta l'avviso, la si valida e se ne misurano robots.txt e noindex (at-tls-0.1)",
    "at_unstructured": "la home collega una pagina intitolata «Amministrazione trasparente» (o «Società "
                       "trasparente») che non ha le sotto-sezioni di primo livello dell'allegato A del d.lgs. 33/2013 "
                       "(per esempio solo un elenco di documenti): trovata dall'imbuto di conferma dei negativi, che apre "
                       "tutti i menu e legge tutti i link; se ne misura comunque l'indicizzabilità (at-confirm)",
    "at_missing": "sezione non trovata dalla home dopo tutti i gradini dell'imbuto (L0-L5)",
    "c1bis_missing": "livello 0: lettura dello snapshot del mirror ANAC, CIG senza avviso nella PVL",
    "c1_missing": "livello 0: lettura dello snapshot del mirror ANAC, avviso senza link ai documenti di gara",
    "c1bis_candidate": "livello 0: CIG senza avviso nella PVL nello snapshot del mirror ANAC, che l'analisi delle "
                       "esenzioni (famiglie E1-E15, stati proposti) non spiega come esente, non decidibile o difetto di "
                       "sistema; restano fuori gli esenti per interpretazione, i non decidibili e i difetti di sistema",
    "c1_candidate": "livello 0: avviso senza link ai documenti di gara nello snapshot del mirror ANAC, non spiegato "
                    "dall'analisi delle esenzioni (stati proposti)",
    "link_malformed": "il link ai documenti di gara, così come è scritto nell'avviso, non si può aprire con un browser "
                      "(schema sbagliato o doppio, caratteri non validi nell'host, host assente, due indirizzi "
                      "incollati); funzione pura del testo del link, nessuna richiesta; METODO pvl-L1-0.4",
    "unreachable": "livello 1: link KO dal server in 3 giorni diversi e KO anche dalla controprova da casa "
                   "(l'URL stesso o, per gli errori di rete e HTTP, il campione del suo host); esclusi i link "
                   "bloccati solo ai datacenter",
    "link_internal_host": "host del link ai documenti di gara con un'etichetta interna o di collaudo (`int`, `*-val`, "
                          "`redazione-*`): nessuno lo può aprire dall'esterno; METODO legacy-govit-0.2",
    "link_host_typo": "host del link che non risolve nel DNS ed è una variante sbagliata di un host vivo dell'ente "
                      "(solo `www.` di differenza, o elenco esplicito di refusi rivisto a mano); METODO legacy-govit-0.2",
    "link_legacy_govit": "host .gov.it del link che non risolve nel DNS né con né senza `www.` (dominio scaduto); "
                         "METODO legacy-govit-0.2",
    "unreachable_candidate": "livello 1: link KO dal server (errore di rete in 3 giorni diversi, oppure errore HTTP "
                             "come 404, login o redirect senza fine), non ancora riprovato da casa; finché manca la "
                             "controprova resta candidato (circa 2 KO di rete su 3 si sono rivelati blocchi del "
                             "datacenter)",
    "generic": "regola «C5 statica» approvata (D5, 2/12/2026), ancora fuori dalle pagine: nessun C5 o C6 in "
               "pubblico sotto il 95% di precisione su un campione umano stratificato di almeno 200 casi",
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
    """CIG con violazione PVL (confermate e candidate); le chiavi non misurate (None) non contano."""
    keys = PVL_VIOLATION_KEYS if "c1bis_candidate" in p else PVL_VIOLATION_KEYS_RAW
    return sum(p.get(k) or 0 for k in keys)


def pvl_figs(x: dict) -> dict:
    """Doppia statistica PVL di un ente: {"confirmed", "candidate"} dal tally di confidenza (confidence-0.2)."""
    return confidence.split(x["confidence"]["pvl"])


def at_fig(x: dict) -> str:
    """Cifra pubblica dello stato AT di un ente: "confirmed", "candidate" o "" (in regola o non misurato)."""
    return confidence.public_figure(x["confidence"]["at"]) if at_bad(x) else ""


def at_figs(ents) -> dict:
    c = Counter(at_fig(x) for x in ents)
    return {"confirmed": c.get("confirmed", 0), "candidate": c.get("candidate", 0)}


def verify_link(anchor: str = "", up: str = "", text: str = "come verificarla") -> str:
    return f'<a href="{up}{VERIFY_PAGE}{"#" + anchor if anchor else ""}">{e(text)}</a>'


def fig_pair(f: dict, up: str = "", anchor: str = "") -> str:
    """Le due cifre affiancate: confermato e non conformità candidata (con il link a «Come verificare»)."""
    return (f'<div class="figs"><div><div class="n">{num(f["confirmed"])}</div><div class="l">'
            f'{FIG_LABEL["confirmed"]}</div></div><div><div class="n">{num(f["candidate"])}</div><div class="l">'
            f'{verify_link(anchor, up, FIG_LABEL["candidate"])}</div></div></div>')


def fig_card(label: str, f: dict, up: str = "", anchor: str = "") -> str:
    return f'<div class="tm-card wide"><div class="l"><b>{e(label)}</b></div>{fig_pair(f, up, anchor)}</div>'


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


PROVISIONAL = ('<div class="alert alert-warning" role="note" id="avviso-provvisorio"><b>Lavori in corso.</b> Le analisi '
               'sono ancora in corso e cambiano in modo significativo: <b>tutti i dati di questa pagina sono '
               'assolutamente provvisori</b>. Un ente segnato qui non è ancora accertato come non conforme.</div>')


def page(dest: Path, rel: str, title: str, body: str, run: dict, description: str = "", hero: str = ""):
    """Pagina con la cornice di Bootstrap Italia (portal.py): header, menu, avvisi, corpo, footer."""
    up = "../" * rel.count("/")
    dummy = ('<div class="dummy">⚠ <b>DATI FINTI (dummy)</b> generati per la revisione del disegno con Fabio '
             '(ROADMAP R1.4): distribuzioni prese dal pilota, nomi e numeri inventati.</div>') if run.get("dummy") else ""
    if run.get("review"):
        dummy = ('<div class="alert alert-info" role="note"><b>Stati proposti.</b> Dati veri dei giri di novembre e dicembre '
                 '2026. Gli stati giuridici (C1-bis, C1, esenzioni) sono <b>proposti, non validati</b> fino alla '
                 'validazione legale (R2.5); ciò che non è misurato è mostrato come ignoto, mai come violazione.</div>')
    if not run.get("dummy"):  # Fabio, D10, 7/12/2026: tutto pubblico, ma con l'avviso ben visibile
        # T-011: un solo riquadro (lavori in corso + stati proposti), non due avvisi impilati
        extra = ""
        if run.get("review"):
            extra = ('<p class="mb-0 mt-2"><b>Stati proposti.</b> Dati veri dei giri di novembre e dicembre 2026. Gli '
                     'stati giuridici (C1-bis, C1, esenzioni) sono <b>proposti, non validati</b> fino alla validazione '
                     'legale (R2.5); ciò che non è misurato è mostrato come ignoto, mai come violazione.</p>')
            dummy = ""
        dummy = PROVISIONAL[:-len("</div>")] + portal.beta_note(up) + extra + "</div>" + dummy
    style = f'<link rel="stylesheet" href="{up}style.css">' if run.get("css_file") else f"<style>{CSS}</style>"
    body = wrap_tables(body)
    desc = description or (f"{title}: Transparency Monitor, osservatorio civico su trasparenza e pubblicità "
                           "degli enti pubblici italiani.")
    run_line = (f"Run <b>{e(run['run_id'])}</b> · metodo <b>{e(run['method_version'])}</b> · dati CC BY 4.0 · "
                f'feed di riferimento: <a href="https://github.com/mxmap-it/transparency-monitor/tree/main/data">'
                f"transparency-monitor/data</a> · ogni numero è rigenerabile dal run e dal metodo versionato "
                f'(<a href="{up}documentazione/metodo.html">Metodo</a>).')
    # anteprima social (T-012): scheda con i dati del giro (tools/og_card.py); la data nell'indirizzo fa
    # rileggere l'immagine ai social quando il giro cambia
    hl = run.get("headline") or {}
    og_img = f'{portal.SITE_URL}og-image.png?v={e((run.get("generated") or "")[:10])}'
    og_alt = ("Transparency Monitor: " + (
        f'sezione AT non in regola in {num((hl.get("at") or {}).get("confirmed"))} enti confermati e '
        f'{num((hl.get("at") or {}).get("candidate"))} candidati; violazioni PVL in '
        f'{num((hl.get("pvl") or {}).get("confirmed"))} CIG confermati e {num((hl.get("pvl") or {}).get("candidate"))} '
        f'candidati, su {num(len(run.get("entities") or []))} enti pubblici' if hl.get("at") else
        "osservatorio civico sulla trasparenza degli enti pubblici"))
    doc = f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} — Transparency Monitor</title><meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)} — Transparency Monitor"><meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Transparency Monitor">
<meta property="og:locale" content="it_IT"><meta property="og:url" content="{portal.SITE_URL}{rel}">
<meta property="og:image" content="{og_img}"><meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(og_alt)}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)} — Transparency Monitor">
<meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{og_img}">
<meta name="twitter:image:alt" content="{e(og_alt)}">
{portal.head_assets(up)}{style}<style>{portal.PORTAL_CSS}{CH.CSS}</style></head><body>
<a class="visually-hidden-focusable" href="#tm-main">Vai al contenuto</a>
{portal.header(run, rel, up)}
{hero}<main id="tm-main" class="container tm-main my-4">{dummy}{body}
<div class="tm-run small">{run_line}{sources_html(run)}</div>
</main>{portal.telegram_cta(up) if rel in ("index.html", "comunita.html") else ""}{portal.footer(run, up, run_line)}
{portal.telegram_fab(up)}{portal.json_ld(up) if rel == "index.html" else ""}{autonomy_dialog(run) if 'data-autonomy-info' in body else ''}
{portal.foot_assets(up)}</body></html>"""
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(doc, encoding="utf-8")


def wrap_tables(body: str) -> str:
    """Ogni tabella in un contenitore che scorre di lato da solo: sul telefono la pagina non scorre (R1.4 §5)."""
    body = re.sub(r"<table(?=[ >])", '<div class="tw"><table', body)
    return body.replace("</table>", "</table></div>")


def chip(status: str) -> str:
    return f'<span class="tm-chip {STATUS_CLS.get(status, "")}">{e(lab(status))}</span>'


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


def violation_rows(run: dict, prod: str) -> list[dict]:
    """Righe delle barre accoppiate per un pilastro: classi con almeno un caso, dalla più frequente (T-011)."""
    out = []
    for cls, v in run["violations"].items():
        if v.get("product") != prod or v.get("count") is None or not (v.get("confirmed") or v.get("candidate")):
            continue
        anchor = VERIFY_ANCHOR.get(v.get("code", ""), "")
        out.append({"label": cls, "sub": v.get("norm", ""), "href": f"violazioni.html#{slug(cls)}",
                    "confirmed": v.get("confirmed") or 0, "candidate": v.get("candidate") or 0,
                    "verify": f"{VERIFY_PAGE}#{anchor}" if anchor else VERIFY_PAGE})
    return sorted(out, key=lambda r: -(r["confirmed"] + r["candidate"]))


def home_review(run: dict) -> str:
    """Home del Monitor (T-011): dal risultato più importante al dettaglio. 1) i quattro pilastri con le due cifre e
    il denominatore; 2) lo stato delle sezioni AT; 3) le violazioni per tipo, AT e PVL; 4) dove si concentrano;
    5) come funziona; 6) approfondire: note, tabelle complete, imbuto, C1-bis e C1."""
    ents = run["entities"]
    st = Counter(x["at"]["status"] for x in ents)
    tot, unm = len(ents), st.get("at_not_measured", 0)
    measured = tot - unm
    cig = sum(x["pvl"]["cigs"] for x in ents)
    atf, pvf = at_figs(ents), confidence.split(cf_pvl_tally(ents))
    foia = portal._foia_outcomes(run)
    pm = (run.get("perimeter_funnel") or {}).get("monitor") or {}
    per = " · ".join(f"{num(pm[k])} {t}" for k, t in (("ipa", "in IndicePA"), ("expand", "fuori IndicePA"),
                                                          ("autonomous", "articolazioni autonome")) if pm.get(k))
    # 1) pilastri
    foia_tot = sum(foia.values()) if foia else 0
    cards = [
        CH.kpi_card("", "Amministrazione trasparente", "La sezione c'è, si raggiunge dalla home ed è leggibile da "
                    "cittadini, motori di ricerca e assistenti AI?", CH.figs(atf["confirmed"], atf["candidate"],
                                                                            VERIFY_PAGE),
                    f"enti con la sezione non in regola, su {num(measured)} enti con sezione AT misurata",
                    "violazioni.html#at", "Le violazioni AT"),
        CH.kpi_card("pvl", "Pubblicità legale dei contratti", "Ogni contratto ha il suo avviso nella piattaforma "
                    "ANAC, con un link ai documenti che funziona davvero?",
                    CH.figs(pvf["confirmed"], pvf["candidate"], VERIFY_PAGE),
                    f"CIG con una violazione PVL, su {num(cig)} CIG dal 2024 (mirror ANAC); stati proposti",
                    "pvl.html", "Il pilastro PVL"),
        CH.kpi_card("foia", "Accesso civico", "L'ente dice a chi chiedere i documenti, con quali recapiti?",
                    CH.figs(None, foia.get("foia_office_missing_candidate"), "") if foia else "",
                    (f"enti con la pagina ma senza ufficio o recapiti; {num(foia.get('foia_compliant'))} con la "
                     f"pagina completa, su {num(foia_tot)} enti; misura sperimentale") if foia else "",
                    "../foia/index.html", "L'accesso civico"),
        CH.kpi_card("wb", "Whistleblowing", "Il canale per segnalare illeciti è raggiungibile e protegge chi "
                    "segnala?", '<p class="mb-0"><span class="badge bg-secondary">in preparazione</span></p>', "",
                    "documentazione/whistleblowing.html", "Il metodo"),
    ]
    body = CH.section("sintesi", "I risultati in sintesi",
                      f"<b>{num(tot)} enti nel perimetro</b>" + (f" ({per})" if per else "") + ". Per ogni "
                      "obbligo due cifre, mai sommate: <b>confermato</b> (riprodotto secondo la regola del suo tipo) "
                      "e <b>non conformità candidata</b> (misurata, non ancora confermata, "
                      f'<a href="{VERIFY_PAGE}">verificabile da chiunque</a>).',
                      f'<div class="tm-kpis">{"".join(cards)}</div>')
    # 2) stato delle sezioni AT
    bad = sum(n for s0, n in st.items() if STATUS_CLS.get(s0) in ("warn", "bad"))
    split = CH.split_bar([("in regola", "ok", st.get("at_compliant", 0)), ("non in regola, confermati e candidati", "warn", bad),
                          ("non ancora misurata", "muted", unm)],
                         f"Stato delle sezioni AT di {num(tot)} enti")
    body += CH.section("at", "Amministrazione trasparente: come stanno le sezioni",
                       f"{num(measured)} enti con sezione AT misurata su {num(tot)}. «Non ancora misurata» non è "
                       "una violazione: è un dato che manca.", split)
    # 3) violazioni per tipo
    rows = lambda prod: violation_rows(run, prod)  # noqa: E731
    body += CH.section("violazioni-at", "Violazioni AT per tipo", "Enti per tipo di violazione della sezione "
                       "«Amministrazione trasparente», dal più frequente.",
                       CH.pair_bars(rows("at"), "Enti con la violazione: confermati e candidati, stessa scala",
                                    "enti"), ("violazioni.html", "Tutte le classi, con norma e diagramma"))
    body += CH.section("violazioni-pvl", "Violazioni PVL per tipo", "CIG per tipo di violazione della pubblicità "
                       "legale dei contratti (stati proposti), dal più frequente.",
                       CH.pair_bars(rows("pvl"), "CIG con la violazione: confermati e candidati, stessa scala",
                                    "CIG"), ("pvl.html", "Come funziona la catena PVL"))
    # 4) dove
    groups = defaultdict(list)
    for x in ents:
        groups[x["region"]].append(x)
    reg = []
    for r0, grp in groups.items():
        m = sum(1 for x in grp if x["at"]["status"] != "at_not_measured")
        if m >= 50 and r0 and r0 != "regione ignota":
            b0 = sum(1 for x in grp if at_bad(x))
            reg.append((r0, 100 * b0 / m, f"{100 * b0 / m:.1f}%".replace(".", ","),
                        f"{r0}: {b0} enti non in regola su {m} misurati"))
    reg.sort(key=lambda t: -t[1])
    body += CH.section("dove", "Dove si concentrano", "Quota di enti con la sezione AT non in regola sugli enti "
                       "misurati, per regione (confermati e candidati insieme; le due cifre separate sono nelle "
                       "tabelle qui sotto). Le dieci regioni più alte.",
                       CH.rank_bars(reg[:10], "Regioni con la quota più alta di sezioni AT non in regola"),
                       ("statistiche.html", "Tutte le regioni, le categorie di ente e i gestori"))
    # 5) come funziona
    body += CH.section("come-funziona", "Come funziona", "", WD.figure("overview"),
                       ("come-funziona.html", "Ogni flusso nel dettaglio"))
    # 6) approfondire
    status_tbl = "<table><tr><th>stato</th><th class=num>enti</th><th class=num>%</th></tr>" + "".join(
        f"<tr><td>{chip(s0)}</td><td class=num>{num(n)}</td><td class=num>{100 * n / tot:.0f}%</td></tr>"
        for s0, n in st.most_common()) + "</table>"
    months = len(run.get("months") or []) or 5
    vt = ("<table><tr><th>classe</th><th>norma</th>"
          f"<th class=num>{FIG_LABEL['confirmed']}</th><th class=num>{FIG_LABEL['candidate']}</th>"
          f"<th>{'trend' if months == 1 else f'trend {months} mesi'}</th></tr>")
    for cls, v in run["violations"].items():
        unit = f' <span class=muted>{e(v["unit"])}</span>' if v.get("unit") and v["count"] is not None else ""
        cand = (f'{num(v.get("candidate"))}{unit} · {verify_link(VERIFY_ANCHOR.get(v.get("code", ""), ""))}'
                if v.get("candidate") else (num(v.get("candidate")) if v["count"] is not None else "—"))
        conf = f'{num(v.get("confirmed"))}{unit}' if v["count"] is not None else num(None)
        vt += (f'<tr><td><a href="violazioni.html#{e(slug(cls))}">{e(cls)}</a></td>'
               f'<td class=muted>{e(v["norm"])}</td><td class=num>{conf}</td><td class=num>{cand}</td>'
               f"<td>{trend_html(v['trend'], months)}</td></tr>")
    vt += "</table>"
    notes = autonomy_note(run) + "".join(f'<div class="note">{e(nt)}</div>' for nt in run.get("notes") or [])
    body += CH.deep([
        ("Come leggere le due cifre", double_note(run)),
        ("Stato delle sezioni AT, stato per stato", status_tbl),
        ("Tutte le classi di violazione (tabella)", vt + c1_info_html(run)),
        ("Scoperta della sezione AT dalla home (imbuto L0–L5)", discovery_overview(run).replace("<h2>", "<h3>")
         .replace("</h2>", "</h3>")),
        ("Per regione e per categoria (tabelle complete)", regions_categories_review(ents).replace("<h2>", "<h3>")
         .replace("</h2>", "</h3>")),
        ("Note sui dati: perimetro, articolazioni, domini e certificati", notes),
    ])
    return body


def build_index(run, dest):
    ents = run["entities"]
    if run.get("review"):
        hero, _ = portal.home_hero(run)
        page(dest, "index.html", "Panoramica", home_review(run), run, hero=hero)
        return
    st = Counter(x["at"]["status"] for x in ents)
    cig = sum(x["pvl"]["cigs"] for x in ents)
    bad = sum(pvl_viol(x["pvl"]) for x in ents)
    nbad = sum(1 for x in ents if at_bad(x))
    if run.get("review"):
        unm = st.get("at_not_measured", 0)
        pm = (run.get("perimeter_funnel") or {}).get("monitor") or {}
        per = ("enti nel perimetro: " + ", ".join(f"{num(pm[k])} {t}" for k, t in (
            ("ipa", "in IndicePA"), ("expand", "fuori IndicePA"), ("autonomous", "articolazioni autonome"))
            if pm.get(k)) if pm else "enti nel perimetro")
        cards = [(len(ents), per), (len(ents) - unm, f"enti con sezione AT misurata, su {num(len(ents))}"),
                 (cig, "CIG dal 2024 (mirror ANAC)")]
    else:
        cards = [(len(ents), "enti monitorati"), (cig, "CIG con avviso PVL"), (bad, "CIG con violazione PVL"),
                 (nbad, "enti con sezione AT non in regola"),
                 (sum(len(x["notices"]) for x in ents), "PEC preparate nel ciclo")]
    body = "<h1>Panoramica nazionale</h1>"
    body += '<div class="tm-cards">' + "".join(f'<div class="tm-card"><div class="n">{num(n)}</div><div class="l">{e(l)}</div></div>'
                                            for n, l in cards)
    if run.get("review"):
        body += fig_card("enti con sezione AT non in regola (tra i misurati)", at_figs(ents))
        body += fig_card("CIG con violazione PVL (stati proposti)", confidence.split(cf_pvl_tally(ents)))
    body += "</div>"
    if run.get("review"):
        body += double_note(run)
    body += autonomy_note(run)
    for nt in run.get("notes") or []:
        body += f'<div class="note">{e(nt)}</div>'
    # --- qualità del dato (confidence-0.1): il denominatore resta onesto --------------------------
    at_t, pvl_t = cf_at_tally(ents), cf_pvl_tally(ents)
    excl = sum(at_t[lv] for lv in ("measured", "candidate", "unknown"))
    if not run.get("review"):
        body += "<h2>Qualità del dato (scala di confidenza)</h2>"
    if run.get("review"):
        pass  # doppia statistica nei riquadri (confidence-0.2): niente ciambelle dei quattro livelli
    else:
        body += (f'<div class="note">Ogni numero di questa vista pubblica conta solo esiti '
                 f'{cfchip("confirmed")}; sono esclusi <b>{excl}</b> enti con esito non ancora confermato '
                 f'(<a href="approfondimento.html">coda di approfondimento</a>). '
                 f'Scala: <b>{e(run.get("confidence_version", "confidence-0.1"))}</b>, livello derivato dai '
                 f'campi misurati, mai assegnato a mano.</div>')
    if not run.get("review"):
        body += '<div class="duo">'
        body += ('<div class="tm-card"><h3 style="margin-top:0">Sezioni AT per livello</h3>' + donut(at_t, "AT") +
                 cfbar(at_t) + "".join(f'<div>{cfchip(lv)} <b>{num(at_t[lv])}</b> enti</div>' for lv in CF_LEVELS) +
                 "</div>")
        body += ('<div class="tm-card"><h3 style="margin-top:0">Violazioni PVL per livello</h3>' + donut(pvl_t, "PVL") +
                 cfbar(pvl_t) + "".join(f'<div>{cfchip(lv)} <b>{num(pvl_t[lv])}</b> CIG</div>' for lv in CF_LEVELS) +
                 "</div>")
        body += "</div>" + cflegend()
    body += "<h2>Stato delle sezioni «Amministrazione trasparente»</h2>"
    body += bar([(st.get(s, 0), STATUS_COLOR[c]) for s, c in STATUS_CLS.items()])
    body += "<table><tr><th>stato (tassonomia §5.4)</th><th class=num>enti</th><th class=num>%</th></tr>"
    for s, n in st.most_common():
        body += f"<tr><td>{chip(s)}</td><td class=num>{num(n)}</td><td class=num>{100 * n / len(ents):.0f}%</td></tr>"
    body += discovery_overview(run)
    months = len(run.get("months") or []) or 5
    head = "trend" if months == 1 else f"trend {months} mesi"
    if run.get("review"):
        body += ("</table><h2>Violazioni per classe</h2><table><tr><th>classe</th><th>norma</th>"
                 f"<th class=num>{FIG_LABEL['confirmed']}</th><th class=num>{FIG_LABEL['candidate']}</th>"
                 f"<th>{head}</th></tr>")
        for cls, v in run["violations"].items():
            unit = f' <span class=muted>{e(v["unit"])}</span>' if v.get("unit") and v["count"] is not None else ""
            cand = (f'{num(v.get("candidate"))}{unit} · {verify_link(VERIFY_ANCHOR.get(v.get("code", ""), ""))}'
                    if v.get("candidate") else (num(v.get("candidate")) if v["count"] is not None else "—"))
            conf = f'{num(v.get("confirmed"))}{unit}' if v["count"] is not None else num(None)
            body += (f'<tr><td><a href="violazioni.html#{e(slug(cls))}">{e(cls)}</a></td>'
                     f'<td class=muted>{e(v["norm"])}</td><td class=num>{conf}</td><td class=num>{cand}</td>'
                     f"<td>{trend_html(v['trend'], months)}</td></tr>")
        body += "</table>" + c1_info_html(run)
    else:
        body += ("</table><h2>Violazioni per classe (con trend)</h2><table><tr><th>classe</th><th>norma</th>"
                 f"<th class=num>casi</th><th>{head}</th></tr>")
        for cls, v in run["violations"].items():
            unit = f' <span class=muted>{e(v["unit"])}</span>' if v.get("unit") and v["count"] is not None else ""
            body += (f'<tr><td><a href="violazioni.html#{e(slug(cls))}">{e(cls)}</a></td><td class=muted>{e(v["norm"])}</td>'
                     f"<td class=num>{num(v['count'])}{unit}</td><td>{trend_html(v['trend'], months)}</td></tr>")
        body += "</table>"
    if run.get("review"):
        body += regions_categories_review(ents)
        body += ('<h2>Come funziona</h2>' + WD.figure("overview")
                 + '<p>Ogni flusso nel dettaglio (AT, PVL, accesso civico, pubblicazione): <a href="come-funziona.html">come '
                 'funziona il Monitor</a>; che cosa gira adesso: <a href="lavori.html">lavori in corso</a>.</p>')
        hero, pillars = portal.home_hero(run)
        page(dest, "index.html", "Panoramica", pillars + body, run, hero=hero)
        return
    body += "<h2>Per regione</h2><table><tr><th>regione</th><th class=num>enti</th><th class=num>non in regola (AT)</th><th>confidenza (AT)</th></tr>"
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
    body += ('<h2>Come funziona</h2>' + WD.figure("overview")
             + '<p>Ogni flusso nel dettaglio (AT, PVL, accesso civico, pubblicazione): <a href="come-funziona.html">come '
             'funziona il Monitor</a>; che cosa gira adesso: <a href="lavori.html">lavori in corso</a>.</p>')
    hero, pillars = portal.home_hero(run)
    page(dest, "index.html", "Panoramica", pillars + body, run, hero=hero)


def double_note(run: dict) -> str:
    """Nota sotto i riquadri: che cosa sono le due cifre (confidence-0.2)."""
    return ('<div class="note"><b>Due cifre, mai sommate.</b> «Confermato»: la violazione è stata riprodotta secondo '
            'la regola del suo tipo (per i link irraggiungibili: KO dal server e anche dalla controprova da una '
            'connessione di casa; per le sezioni AT bloccate ai datacenter: controprova da casa; per i link PVL '
            'che non possono portare a un host accessibile, cioè scritti male, a un host interno, con un refuso o a '
            'un .gov.it scaduto: il testo del link pubblicato, che rende impossibile il controllo). «Non conformità '
            'candidata»: misurata ma non ancora confermata; chiunque può verificarla seguendo '
            f'{verify_link("", "", "le istruzioni per tipo")}. Gli stati giuridici di C1-bis e C1 restano proposti '
            f'fino alla validazione legale. Scala <code>{e(run.get("confidence_version", ""))}</code>.</div>')


def c1_info_html(run: dict) -> str:
    """Riga informativa di C1-bis e C1 (D2): gli stati che non sono violazioni."""
    c = run.get("c1_info") or {}
    if not c.get("available"):
        return ""
    rest = ", ".join(f"{num(c.get(s, 0))} {C1_INFO_LABEL[s]}" for s in C1_INFO_LABEL)
    return (f'<p class=muted>C1-bis e C1: delle {num(c["raw"])} letture dello snapshot del mirror ANAC (CIG senza '
            f'avviso o senza link), <b>{num(c["candidate"])}</b> sono non conformità candidate e stanno nella tabella; '
            f'le altre non sono violazioni: {rest} (stati proposti, analisi delle esenzioni, pagina '
            '<a href="../exemptions.html">Esenzioni PVL</a>).</p>')


def regions_categories_review(ents) -> str:
    """Tabelle per regione e per categoria con le due cifre (confidence-0.2)."""
    hc, hd = FIG_LABEL["confirmed"], FIG_LABEL["candidate"]
    b = ("<h2>Per regione</h2><table><tr><th>regione</th><th class=num>enti</th>"
         f"<th class=num>AT non in regola, {hc}</th><th class=num>AT non in regola, {hd}</th>"
         f"<th class=num>CIG PVL, {hc}</th><th class=num>CIG PVL, {hd}</th></tr>")
    groups, cats = defaultdict(list), defaultdict(list)
    for x in ents:
        groups[x["region"]].append(x)
        cats[x["category"]].append(x)

    def row(name, grp):
        a = at_figs(grp)
        pv = confidence.split(cf_pvl_tally(grp))
        return (f"<tr><td>{e(name)}</td><td class=num>{num(len(grp))}</td><td class=num>{num(a['confirmed'])}</td>"
                f"<td class=num>{num(a['candidate'])}</td><td class=num>{num(pv['confirmed'])}</td>"
                f"<td class=num>{num(pv['candidate'])}</td></tr>")
    for r0, grp in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        b += row(r0, grp)
    b += ("</table><h2>Per categoria</h2><table><tr><th>categoria</th><th class=num>enti</th>"
          f"<th class=num>AT non in regola, {hc}</th><th class=num>AT non in regola, {hd}</th>"
          f"<th class=num>CIG PVL, {hc}</th><th class=num>CIG PVL, {hd}</th></tr>")
    for cat in sorted(cats):
        b += row(cat, cats[cat])
    return b + "</table>"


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


def entity_rows(ents, review: bool = False) -> str:
    if review:  # doppia statistica (confidence-0.2): mai la somma di confermati e candidati
        return "".join(
            f'<tr><td>{ent_link(x)}</td><td>{e(x["category"])}</td><td>{e(x["region"])}</td>'
            f'<td>{chip(x["at"]["status"])}{" " + FIG_LABEL[at_fig(x)] if at_fig(x) else ""}</td>'
            f'<td class=num>{num(x["pvl"]["cigs"])}</td><td class=num>{num(pvl_figs(x)["confirmed"])}</td>'
            f'<td class=num>{num(pvl_figs(x)["candidate"])}</td></tr>'
            for x in sorted(ents, key=lambda x: x["name"]))
    return "".join(
        f'<tr><td>{ent_link(x)}</td><td>{e(x["category"])}</td>'
        f'<td>{e(x["region"])}</td><td>{chip(x["at"]["status"])}</td><td>{cfchip(x["confidence"]["at"])}</td>'
        f'<td class=num>{num(x["pvl"]["cigs"])}</td><td class=num>{num(pvl_viol(x["pvl"]))}</td></tr>'
        for x in sorted(ents, key=lambda x: x["name"]))


ENT_HEAD = ("<table><tr><th>ente</th><th>categoria</th><th>regione</th><th>stato AT</th>"
            "<th>confidenza</th><th class=num>CIG</th><th class=num>CIG con violazioni</th></tr>")
ENT_HEAD_REVIEW = ("<table><tr><th>ente</th><th>categoria</th><th>regione</th><th>stato AT</th>"
                   "<th class=num>CIG</th><th class=num>CIG con violazione, confermato</th>"
                   "<th class=num>CIG con violazione, non conformità candidata</th></tr>")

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
         'stato ignoto. <a href="#perimetro">Da dove vengono gli enti</a>.</p>'
         '<div class="tm-search my-4"><label for="q" class="form-label fw-semibold d-block mb-2">Cerca un ente per '
         'nome o codice fiscale</label><input id="q" class="form-control form-control-lg" type="search" '
         'autocomplete="off" placeholder="es. Comune di Bologna, 01232710374" aria-describedby="q-help" '
         'style="max-width:36rem"><small id="q-help" class="form-text text-muted">I risultati compaiono mentre '
         'scrivi.</small></div><ul id="res" class="list-unstyled" aria-live="polite"></ul>' + SEARCH_JS +
         "<h2>Per regione</h2><table><tr><th>regione</th><th class=num>enti</th><th class=num>con pagina</th>"
         "<th class=num>AT misurata</th><th class=num>AT non in regola</th></tr>")
    for r0 in sorted(groups):
        grp = groups[r0]
        b += (f'<tr><td><a href="regione-{e(slug(r0))}.html">{e(r0)}</a></td><td class=num>{num(len(grp))}</td>'
              f'<td class=num>{num(sum(1 for x in grp if x.get("page", True)))}</td>'
              f'<td class=num>{num(sum(1 for x in grp if STATUS_CLS.get(x["at"]["status"]) != "muted"))}</td>'
              f'<td class=num>{num(sum(1 for x in grp if at_bad(x)))}</td></tr>')
        page(dest, f"enti/regione-{slug(r0)}.html", f"Enti — {r0}",
             f'<h1>Enti — {e(r0)}</h1><p><a href="index.html">← tutte le regioni</a></p>' +
             (ENT_HEAD_REVIEW if run.get("review") else ENT_HEAD) + entity_rows(grp, run.get("review")) + "</table>",
             run)
    b += "</table>"
    if run.get("perimeter_funnel"):
        b += PD.html(run["perimeter_funnel"], e)
        (dest / "diagrammi").mkdir(parents=True, exist_ok=True)
        (dest / "diagrammi" / "perimetro.svg").write_text('<?xml version="1.0" encoding="UTF-8"?>\n' +
                                                         PD.svg(run["perimeter_funnel"]), encoding="utf-8")
    page(dest, "enti/index.html", "Enti", b, run)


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
        return ('<p class=muted>Sezione non ancora misurata: la mappa AT parte dai link PVL e non ha '
                'trovato sezioni vive per questo ente e l\'imbuto dalla home non ha ancora un esito misurabile. '
                'Stato <b>ignoto</b>, non una violazione.</p>')
    return ("<table><tr><th>sezione</th><th>gestore</th><th>scoperta via</th><th>esito</th><th>motori bloccati</th>"
            "<th>misurata</th><th>prove (sha256)</th></tr>" +
            "".join(f'<tr><td><a href="{e(r.get("url", ""))}" rel="nofollow noopener"><code>{e(r["host"])}</code></a>'
                    f'{" <span class=tm-badge>" + e(RULE_BADGE[r["rule"]]) + "</span>" if r.get("rule") in RULE_BADGE else ""}'
                    f'{office_badge(r)}'
                    f'{" <span class=tm-badge>avviso tecnico: catena TLS incompleta</span>" if r.get("tls_incomplete_chain") else ""}</td>'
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
    return f' <span class=tm-badge>articolazione {e(r["office_cf"])}{scope}</span>'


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
    b = '<h2 id="pvl">PVL</h2>'
    if run.get("review") and not p.get("measured"):
        return b + '<p class=muted>Nessun CIG dal 2024 nel mirror ANAC per questo codice fiscale.</p>'
    if run.get("review"):
        f = pvl_figs(x)
        b += CH.figs(f["confirmed"], f["candidate"], "../" + VERIFY_PAGE) + \
            f'<p class="tm-denom">CIG con violazione PVL, su {num(p.get("cigs"))} CIG dal 2024</p>'

        if x.get("cases_csv"):
            b += (f'<p>Elenco dei CIG con violazione, uno per riga, con la cifra, il tipo e il link: '
                  f'<a href="{e(x["entity_id"])}-cig.csv">{e(x["entity_id"])}-cig.csv</a> (CSV). Serve per '
                  f'{verify_link("", "../", "verificare ogni caso")}.</p>')
    if run.get("review"):  # T-011: esiti dei CIG come barre con il tono dello stato, non riquadri sparsi
        rows = [(l, p[k], f"{num(p[k])} CIG") for k, l in cards
                if k != "cigs" and isinstance(p.get(k), int) and p.get(k)]
        rows.sort(key=lambda r: -r[1])
        tone = {l: PVL_TONE.get(k, "") for k, l in cards}
        b += CH.panel(f"Che cosa succede ai {num(p.get('cigs'))} CIG dal 2024",
                      "Ogni CIG ha un solo esito; le barre sono sulla stessa scala.",
                      portal._bars(rows, cls_of=lambda l: tone.get(l, "")),
                      "Rosso: violazione confermata · arancione: candidata o da verificare · verde: link in regola · "
                      "grigio: fuori misura o non decidibile.")
    else:
        b += "<div class=tm-cards>"
        for k, l in cards:
            if k in p and not (k in ("link_legacy_govit", "link_internal_host", "link_host_typo", "link_malformed",
                                     "tls_incomplete_chain") and not p[k]):
                b += f'<div class="tm-card"><div class="n">{num(p[k])}</div><div class="l">{e(l)}</div></div>'
        b += "</div>"
    if run.get("review"):
        notes = ('<p class=muted>C1-bis e C1 sono letture dello snapshot del mirror ANAC (misurati, non ancora '
              'confermati sulla PVL); gli stati giuridici sono <b>proposti</b> fino alla validazione R2.5. '
              'Link irraggiungibili confermati: KO in 3 giorni diversi dal server e KO anche dalla controprova da '
              'casa; quelli non ancora riprovati da casa sono contati a parte come candidati. Un KO di un solo '
              'giorno non è una violazione. '
              '«Bloccato solo ai datacenter»: la controprova da una connessione domestica lo apre, quindi non è '
              'contato come irraggiungibile. Il campione L1 non copre ogni link: «non nel campione» = non misurato.</p>')
        notes += f'<p class=muted>{e(CF_SCOPE)}</p>'
        if p.get("c1bis_missing") or p.get("c1_missing"):
            rest = ", ".join(f"{num(p.get('c1_' + s, 0))} {C1_INFO_LABEL[s]}" for s in C1_INFO_LABEL)
            notes += (f'<p class=muted>C1-bis e C1 nello snapshot: {num(p["c1bis_missing"])} CIG senza avviso e '
                      f'{num(p["c1_missing"])} avvisi senza link; non conformità candidate '
                      f'{num(p.get("c1bis_candidate", 0) + p.get("c1_candidate", 0))}; non sono violazioni: {rest}.</p>')
        b += f'<details class="mt-3"><summary>Come leggere questi numeri</summary>{notes}</details>'
        return b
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
            why = ("ingressi alternativi, T-002, 7/12/2026" if x.get("ipa_site_fix") and
                   x["site_note"].startswith("sito in IndicePA errato") else "decisione del 1/12/2026")
            b += f"<p class=muted>Sito IPA: {e(x['site_note'])} (registro, non una violazione; {why}).</p>"
        cfx = x["confidence"]
        if run.get("review"):  # T-011: in alto il riepilogo dei due pilastri, il dettaglio sotto
            fig = at_fig(x)
            at_word = {"confirmed": "non in regola, confermato", "candidate": "non in regola, non conformità "
                       "candidata"}.get(fig, "")
            pf = pvl_figs(x)
            b += ('<div class="tm-kpis">'
                  + CH.kpi_card("", "Amministrazione trasparente", "Stato della sezione AT dell'ente.",
                                f'<p class="mb-1">{chip(x["at"]["status"])}</p>'
                                + (f'<p class="mb-0 fw-semibold">{e(at_word)}</p>' if at_word else ""),
                                "", "#at", "La sezione nel dettaglio", level=2)
                  + (CH.kpi_card("pvl", "Pubblicità legale dei contratti", "CIG con una violazione PVL.",
                                 CH.figs(pf["confirmed"], pf["candidate"], "../" + VERIFY_PAGE),
                                 f"su {num(p.get('cigs'))} CIG dal 2024", "#pvl", "I CIG nel dettaglio", level=2)
                     if p.get("measured") else "")
                  + "</div>")
            tag = ("" if not fig else f'<span class="cf cf-confirmed">{FIG_LABEL["confirmed"]}</span>' if fig ==
                   "confirmed" else f'<span class="cf cf-candidate">{FIG_LABEL["candidate"]}</span>')
            b += f"<h2 id=\"at\">Amministrazione trasparente {chip(x['at']['status'])} {tag}</h2>"
            if fig == "candidate":
                b += (f'<p class=muted>Non conformità candidata: misurata con un passaggio dal server, non ancora '
                      f'confermata. {verify_link(VERIFY_ANCHOR.get(x["at"]["status"], ""), "../", "Come verificarla")} '
                      'sulla sezione elencata qui sotto.</p>')
        else:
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
        hv = ("violazioni PVL (confermate · candidate)" if run.get("review") else "violazioni PVL")
        b += f"<h2>Storico e cambiamenti</h2><table><tr><th>mese</th><th>stato AT</th><th class=num>{hv}</th></tr>"
        for h in x["history"]:
            pv = "—" if h["pvl_violations"] is None else num(h["pvl_violations"])
            b += f"<tr><td>{e(h['month'])}</td><td>{chip(h['at_status'])}</td><td class=num>{pv}</td></tr>"
        now = x["at"].get("measured_on") if x["history"] and x["at"].get("measured_on") else run["run_id"][:7]
        cur = (f'{num(pvl_figs(x)["confirmed"])} · {num(pvl_figs(x)["candidate"])}' if run.get("review")
               else num(pvl_viol(p)))
        b += f"<tr><td><b>{e(now)}</b></td><td>{chip(x['at']['status'])}</td><td class=num>{cur}</td></tr></table>"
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
    if run.get("review"):  # T-011: prima la classifica dei gestori da sistemare, poi la tabella completa
        intro, rest = b.split("<table>", 1)
        top = [(PLATFORM_LABEL.get(n, n), p["blocked"], f'{num(p["blocked"])} su {num(p["entities"])}',
                f'{PLATFORM_LABEL.get(n, n)}: {num(p["blocked"])} enti non in regola su {num(p["entities"])} serviti')
               for n, p in sorted(run["platforms"].items(), key=lambda kv: -kv[1]["blocked"])
               if p["blocked"] and n not in ("own_site", "other_third_party", "not_measured")][:15]
        b = (intro + CH.section("gestori", "I gestori da cui partire", "Enti con la sezione AT non in regola per "
                                "gestore: una correzione del gestore li sistema tutti insieme.",
                                CH.panel("I 15 gestori con più enti non in regola", "", CH.rank_bars(
                                    top, "Gestori per enti non in regola"))
                                + '<p class="small text-muted mt-2">I siti propri degli enti e gli hoster con meno di '
                                '10 enti sono nella tabella completa.</p>')
             + CH.deep([("Tutti i gestori e gli hoster (tabella completa)", "<table>" + rest)]))
    if not run.get("review"):
        b += cflegend() + ('<p class=muted>«Da approfondire» = enti con esito candidato o ignoto sulla piattaforma: '
                           'dove il gestore è lo stesso, spesso anche la controprova è una sola per tutti.</p>')
    page(dest, "piattaforme.html", "Piattaforme", b, run)


# classi di accesso civico e whistleblowing (Fabio, 9/12/2026): stesso formato delle altre; le cifre vengono dai
# giri del loro prodotto quando ci sono (accesso civico: export dei giri FOIA), altrimenti la classe si descrive senza
EXTRA_CLASSES = (
    ("foia", "foia_office_missing", "pagina dell'accesso civico senza ufficio o recapiti",
     "art. 5 c.3 d.lgs. 33/2013; del. ANAC 1310/2016 all. 1",
     "dalla sezione AT viva si apre la sottosezione «Accesso civico» (per testo o indirizzo, poi da «Altri contenuti») e "
     "si cercano l'ufficio a cui presentare l'istanza e almeno un recapito funzionale (PEC o email); modulo e titolare "
     "del potere sostitutivo si registrano come elementi mancanti; il registro degli accessi si conta a parte"),
    ("wb", "wb_info_missing", "informazioni sul canale di whistleblowing assenti dal sito",
     "art. 5 c.1 lett. e) d.lgs. 24/2023",
     "dalla home e dalla sezione AT si cerca la sezione dedicata al whistleblowing e se ne legge il contenuto con una "
     "rubrica (canale, procedure, presupposti, RPCT); il percorso in clic è registrato come indicatore"),
    ("wb", "wb_channel_unreachable", "canale interno di whistleblowing non raggiungibile",
     "art. 4 d.lgs. 24/2023",
     "si segue il link al canale (piattaforma, email o PEC dedicata) e si verifica che risponda da Internet, con la "
     "regola dei 3 giorni e la controprova da casa; il software della piattaforma è censito; nessuna segnalazione "
     "viene mai inviata"),
)


def extra_violations(run: dict | None = None) -> dict:
    """{classe: v} per accesso civico e whistleblowing, nel formato di run["violations"]. L'accesso civico porta lo
    stato del suo blocco in run.json (R7: «sperimentale», come nelle statistiche): solo candidati, mai confermati."""
    foia = portal._foia_outcomes(run)
    status = ((run or {}).get("foia") or {}).get("status") or "experimental"
    out = {}
    for prod, code, cls, norm, how in EXTRA_CLASSES:
        n = foia.get("foia_office_missing_candidate") if code == "foia_office_missing" else None
        out[cls] = {"code": code, "product": prod, "norm": norm, "unit": "enti", "count": n,
                    "confirmed": 0 if n is not None else None, "candidate": n, "how": how,
                    **({"status": status} if prod == "foia" else {})}
    return out


VIOLATION_GROUPS = (
    ("at", "Amministrazione trasparente", "d.lgs. 33/2013",
     "Ogni ente pubblica i dati obbligatori in una sezione «Amministrazione trasparente» collegata dalla home, "
     "organizzata secondo l'allegato A e leggibile dai motori di ricerca: l'art. 9 c.1 vieta «filtri e altre "
     "soluzioni tecniche» che impediscano di indicizzarla. Qui si misura la sezione di ogni ente: se c'è, se è "
     "raggiungibile e da chi (persona, crawler, server di un datacenter), se i motori possono indicizzarla."),
    ("pvl", "Pubblicità legale dei contratti (PVL)", "d.lgs. 36/2023",
     "Ogni procedura di gara ha un avviso nella piattaforma per la pubblicità legale (PVL) di ANAC, con il "
     "collegamento ai documenti di gara. Da quella pubblicazione decorrono gli effetti legali e i documenti devono "
     "restare «costantemente accessibili attraverso il collegamento» (art. 27 c.3). Qui si misura, per ogni CIG, se "
     "l'avviso c'è, se ha il link e se il link porta davvero ai documenti."),
    ("foia", "Accesso civico", "d.lgs. 33/2013, art. 5",
     "Chiunque può chiedere i documenti, i dati e le informazioni dell'ente (accesso civico semplice e generalizzato). "
     "Perché il diritto funzioni l'ente pubblica nella sezione «Amministrazione trasparente» a quale ufficio "
     "rivolgersi, con quali recapiti e con quali modalità. Qui si misura se la pagina dell'accesso civico c'è e se dice "
     "a chi scrivere."),
    ("wb", "Whistleblowing", "d.lgs. 24/2023",
     "Chi viene a conoscenza di un illecito nell'ente deve poterlo segnalare in modo riservato. L'ente attiva un "
     "canale interno e pubblica sul sito informazioni chiare su come usarlo. Qui si misura se le informazioni sono "
     "pubblicate e se il canale è raggiungibile da Internet."),
)


def violation_preface(run: dict) -> str:
    """Prefazione della pagina Violazioni: che cosa è una violazione qui, le due cifre, come leggere i diagrammi."""
    return ("<p class=lead>Questa pagina elenca le classi di violazione che il Monitor misura, divise fra le due "
            "norme: la sezione <b>Amministrazione trasparente</b> dei siti degli enti (d.lgs. 33/2013), la "
            "<b>pubblicità legale dei contratti</b> nella PVL di ANAC (d.lgs. 36/2023), l'<b>accesso civico</b> "
            "(art. 5 d.lgs. 33/2013) e il <b>whistleblowing</b> (d.lgs. 24/2023).</p>"
            "<p>Per ogni classe un diagramma mostra <b>dove si rompe la catena tecnica</b> (chi chiede la pagina, "
            "che cosa risponde il sito, che cosa resta fuori) e, nella fascia in basso, <b>perché quel guasto "
            "tecnico realizza il presupposto della violazione</b>: a sinistra l'obbligo, a destra che cosa accade "
            "nel caso misurato. Frecce verdi: passaggio riuscito; rosse tratteggiate: passaggio respinto; "
            "arancioni: passaggio con avviso o non ancora misurato. Ogni diagramma si scarica in SVG.</p>")


def violation_block(cls: str, v: dict, run: dict, months: int) -> str:
    unit = f' {e(v["unit"])}' if v.get("unit") and v["count"] is not None else ""
    if v.get("count") is None and v.get("how"):
        cases = ""
    elif run.get("review") and v["count"] is not None:
        cases = (f'<b>{FIG_LABEL["confirmed"]}:</b> {num(v.get("confirmed"))}{unit} · '
                 f'<b>{FIG_LABEL["candidate"]}:</b> {num(v.get("candidate"))}{unit}'
                 + (f' ({verify_link(VERIFY_ANCHOR.get(v.get("code", ""), ""))})' if v.get("candidate") else ""))
    else:
        cases = f'<b>casi:</b> {num(v["count"])}{unit}'
    if run.get("review"):  # T-011: intestazione a scheda con le due cifre in evidenza
        anchor = VERIFY_ANCHOR.get(v.get("code", ""), "")
        if v.get("count") is None:
            figs_html = ('<p class="mb-0"><span class="badge bg-secondary">non misurata</span></p>'
                         if not v.get("how") else "")
        elif v.get("status") == "experimental":
            figs_html = CH.figs(None, v.get("candidate"), "")
        else:
            figs_html = CH.figs(v.get("confirmed"), v.get("candidate"),
                                f"{VERIFY_PAGE}#{anchor}" if anchor else VERIFY_PAGE)
        b = (f'<section class="tm-violation"><h3 id="{e(slug(cls))}">{e(cls)}</h3>'
             f'<p class="mb-1"><span class="badge bg-light text-dark border">Norma: {e(v["norm"])}</span>'
             + (f' <span class="text-muted small">{e(v["unit"])}</span>' if v.get("unit") and v["count"] is not None
                else "") + f'</p>{figs_html}')
    else:
        b = (f'<section class="tm-violation"><h3 id="{e(slug(cls))}">{e(cls)}</h3><p><b>Norma:</b> {e(v["norm"])}'
             f'{" · " + cases if cases else ""}</p>')
    if v.get("status") == "experimental":
        b += ('<p class=muted><b>Sperimentale:</b> misura in prova, esiti solo candidati; nessuna violazione è '
              'validata finché il metodo non è confermato.</p>')
    code = v.get("code", "")
    d = VD.svg(code)
    if d:
        b += (f'<figure class="tm-diagram">{d}<figcaption class="small muted"><a href="diagrammi/{e(code)}.svg" download>'
              f'Scarica il diagramma (SVG, per slide e documenti)</a></figcaption></figure>')
    if v.get("trend"):
        b += f'<p>Trend: {trend_html(v["trend"], months)}</p>' if months == 1 else spark(v["trend"])
    if v.get("note"):
        b += f'<p class=muted>{e(v["note"])}</p>'
    if run.get("review"):
        how = v.get("how") or HOW_MEASURED.get(code, "v. la pagina Metodo")
        b += (f'<p class=muted>Come si misura: {e(how)}. Dettagli nella pagina <a href="metodo.html">Metodo</a> '
              f'({e(run["method_version"])}).</p>')
    else:
        b += ('<p class=muted>Come si misura: v. la pagina <a href="metodo.html">Metodo</a> (versione '
              f'{e(run["method_version"])}); ogni caso elenca le prove (sha256, tracce, origine, client, date) '
              "e la persistenza (≥ 3 misure in giorni diversi). [Elenco degli enti coinvolti nel run vero]</p>")
    if v.get("top"):
        known = {x["entity_id"]: x for x in run["entities"]}
        summ = ("Enti con più casi (primi 20)" if v["product"] == "pvl" else
                "Enti coinvolti, i 20 con più CIG dal 2024 (peso dell'ente, non numero di casi AT)")  # T-008 R17
        b += (f"<details><summary>{e(summ)}</summary><table><tr><th>ente</th>"
              f"<th class=num>{'CIG del caso' if v['product'] == 'pvl' else 'CIG dal 2024'}</th></tr>" +
              "".join(f'<tr><td>{ent_link(known.get(t["entity_id"], t), "enti/")}</td><td class=num>{num(t["n"])}</td></tr>'
                      for t in v["top"]) + "</table></details>")
    return b + "</section>"


def build_violations(run, dest):
    b = "<h1>Violazioni</h1>" + violation_preface(run)
    t = cf_pvl_tally(run["entities"])
    if run.get("review"):
        b += CH.deep([("Come leggere le due cifre", double_note(run))], "Le due cifre")
        b += ('<p class="small text-muted mt-3">Accanto a ogni classe: <b>confermati · candidati</b>, nell\'unità '
              'della classe (enti o CIG).</p>')
    else:
        b += ('<div class="note">Confidenza complessiva delle violazioni PVL: ' + cfbar(t) +
              " ".join(f'{cfchip(lv)} <b>{num(t[lv])}</b>' for lv in CF_LEVELS) +
              ' — i conteggi qui sotto includono tutti i livelli; verso gli enti contano solo i confermati.</div>')
    months = len(run.get("months") or []) or 5
    allv = {**run["violations"], **(extra_violations(run) if run.get("review") else {})}
    groups = [(g, [(c, v) for c, v in allv.items() if v["product"] == g[0]]) for g in VIOLATION_GROUPS]
    other = [(c, v) for c, v in allv.items() if v["product"] not in {g[0] for g in VIOLATION_GROUPS}]
    b += '<nav class="tm-vtoc" aria-label="Classi di violazione"><div class="row">'
    for (prod, title, law, _), items in groups:
        b += (f'<div class="col-md-6 col-xl-3"><p class="mb-1"><a href="#gruppo-{prod}"><b>{e(title)}</b></a> '
              f'<span class=muted>({e(law)})</span></p><ul class="small">' +
              "".join(f'<li><a href="#{e(slug(c))}">{e(c)}</a>' + (
                  f' <span class="text-muted text-nowrap">{num(_v.get("confirmed"))} · {num(_v.get("candidate"))}</span>'
                  if run.get("review") and _v.get("count") is not None else "") + "</li>" for c, _v in items)
              + "</ul></div>")
    b += "</div></nav>"
    for (prod, title, law, intro), items in groups:
        b += f'<h2 id="gruppo-{prod}">{e(title)} <small class=muted>({e(law)})</small></h2><p>{e(intro)}</p>'
        if prod in WD.FLOWS:  # il flusso di misura del gruppo prima delle sue classi (T-008)
            b += f'<details class="mb-3"><summary>Come si arriva a questi esiti</summary>{WD.figure(prod)}</details>'
        b += "".join(violation_block(c, v, run, months) for c, v in items)
    if other:
        b += "<h2>Altre</h2>" + "".join(violation_block(c, v, run, months) for c, v in other)
    if run.get("review"):
        b += c1_info_html(run)
    VD.write_files(Path(dest) / "diagrammi")
    WD.write_files(Path(dest) / "diagrammi")
    page(dest, "violazioni.html", "Violazioni", b, run)


PVL_STEPS = (  # (codici sommati nel passo, passo della catena, domanda) — pagina del pilastro PVL (T-008 R1-R2)
    (("c1bis_candidate",), "Avviso pubblicato", "la procedura ha il suo avviso nella PVL di ANAC?"),
    (("c1_candidate",), "Link ai documenti", "l'avviso contiene il collegamento ai documenti di gara?"),
    (("link_malformed", "link_host_typo", "link_legacy_govit", "link_internal_host"), "Link scritto bene",
     "l'indirizzo si può aprire così come è scritto, verso un host pubblico e vivo?"),
    (("unreachable", "unreachable_candidate"), "Link raggiungibile",
     "il collegamento porta davvero ai documenti, anche da casa e in giorni diversi?"),
    (("generic",), "Link all'atto", "porta ai documenti di quella procedura, non a una pagina generica?"),
)


def build_pvl(run, dest):
    """Pagina del pilastro PVL (prima la scheda della panoramica portava a Violazioni: Fabio, 9/12/2026)."""
    vio = {v.get("code"): (cls, v) for cls, v in run["violations"].items()}
    ents = run["entities"]
    b = ("<h1>Pubblicità a valore legale (PVL)</h1>"
         '<p class=lead>Ogni procedura di gara ha un avviso nella piattaforma per la pubblicità legale di ANAC, con il '
         "collegamento ai documenti di gara. Da quella pubblicazione decorrono gli effetti legali e i documenti devono "
         "restare «costantemente accessibili attraverso il collegamento» (art. 27 c.3 d.lgs. 36/2023) fino "
         "all'esecuzione del contratto (art. 85 c.4).</p>"
         "<p>Il Monitor legge tutti gli avvisi del mirror ANAC (livello 0: l'avviso c'è, ha il link?) e segue i link "
         "(livello 1: il link si apre, porta ai documenti?), dal server e, per i KO, anche da una connessione di casa "
         "e in giorni diversi. Le cifre sono in CIG, cioè procedure, attribuite all'ente che le ha bandite.</p>")
    if run.get("review"):
        pv = confidence.split(cf_pvl_tally(ents))
        b += ('<div class="tm-kpis">' + CH.kpi_card("pvl", "CIG con violazione PVL", "Stati proposti, fino alla "
                                                    "validazione legale.",
                                                    CH.figs(pv["confirmed"], pv["candidate"], VERIFY_PAGE),
                                                    f"su {num(sum(x['pvl']['cigs'] for x in ents))} CIG dal 2024 "
                                                    "(mirror ANAC)", "#catena", "Dove si rompe la catena", level=2)
              + "</div>" + CH.deep([("Come leggere le due cifre", double_note(run))], "Le due cifre"))
    b += '<h2 id="catena">La catena, passo per passo</h2><ol class="tm-flow">'
    for codes, step, q in PVL_STEPS:
        have = [vio[c] for c in codes if c in vio]
        if not have:
            continue
        measured = [v for _c, v in have if v["count"] is not None]
        u = (have[0][1].get("unit") or "")
        if measured:
            conf = sum(v.get("confirmed") or 0 for v in measured)
            cand = sum(v.get("candidate") or 0 for v in measured)
            fig = (CH.figs(conf, cand, VERIFY_PAGE) + f'<p class="tm-denom">{e(u)}</p>') if run.get("review") else \
                f'<a class="small" href="violazioni.html#{e(slug(have[0][0]))}">{num(conf)} {u} confermati · {num(cand)} {u} candidati</a>'
        else:
            fig = '<p class="mb-0"><span class="badge bg-secondary">misura in preparazione</span></p>'
        links = "".join(f'<a class="d-block mt-1" href="violazioni.html#{e(slug(cls))}">{e(cls)}</a>'
                        for cls, _v in have)
        b += (f'<li><b>{e(step)}</b><br><span class="small">{e(q)}</span>{fig}'
              f'<div class="small mt-2">{links}</div></li>')
    b += "</ol>"
    b += '<h2>Come si misura</h2>' + WD.figure("pvl")
    others = [(cls, v) for cls, v in run["violations"].items() if v["product"] == "pvl"
              and v.get("code") not in {c for cs, *_ in PVL_STEPS for c in cs}]
    if others:
        b += ("<p>Altri difetti del link, ciascuno con il suo tipo: " +
              ", ".join(f'<a href="violazioni.html#{e(slug(c))}">{e(c)}</a>' for c, _ in others) + ".</p>")
    b += ('<h2>Approfondire</h2><ul>'
          '<li><a href="violazioni.html#gruppo-pvl">Le violazioni PVL</a>, con il diagramma che spiega ciascuna</li>'
          '<li><a href="../exemptions.html">Esenzioni PVL</a>: i CIG esenti o non decidibili e perché</li>'
          '<li><a href="../pvl-level1/index.html">PVL livello 1</a>: esiti dei link, KO su 3 giorni e controprova da casa</li>'
          '<li><a href="verifica.html">Come verificare</a> un caso da soli</li>'
          '<li><a href="documentazione/metodo.html">Metodo</a></li></ul>')
    page(dest, "pvl.html", "Pubblicità a valore legale", b, run)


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
        # T-011: prima la direzione e le cause, poi la tabella per host
        dirs = Counter(c["direction"] for c in ch)
        tone = {"improved": "ok", "worsened": "warn"}
        causes = Counter(c.get("cause", "") for c in ch)
        b += CH.section("direzione", "Che cosa è cambiato", f"{num(len(ch))} sezioni rimisurate con un esito diverso.",
                        CH.split_bar([(DIRECTION_LABEL.get(d, d), tone.get(d, "muted"), n) for d, n in dirs.most_common()],
                                     "Cambiamenti per direzione")
                        + '<div class="mt-3">' + CH.panel("Perché è cambiato", "Le cause più frequenti.", CH.rank_bars(
                            [(CAUSE_LABEL.get(k, k) or "—", n, num(n), f"{num(n)} sezioni") for k, n in
                             causes.most_common(8)], "Cause dei cambiamenti")) + "</div>")
        b += ("<h2>Per host</h2><table><tr><th>host</th><th>causa</th><th>direzione</th><th class=num>sezioni</th>"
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
    b = "<h1>Articoli</h1><p>Analisi generate dal software a ogni run e pubblicate subito, senza una revisione articolo per articolo (decisione del 7/12/2026): sono <b>provvisorie</b> come tutti i dati del Monitor.</p>"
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
    seen_h1, prev = False, 1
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
        m = re.match(r"(#{1,3}) ", s)
        if m:  # T-011: un solo h1 per pagina e nessun salto di livello (accessibilità)
            want = len(m.group(1))
            lvl = 1 if want == 1 and not seen_h1 else max(2, min(want, prev + 1))
            seen_h1 = seen_h1 or lvl == 1
            prev = lvl
            out.append(f"<h{lvl}>{inline(s[len(m.group(0)):])}</h{lvl}>")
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
    hd = run.get("headline") or {}
    hat, hpvl = hd.get("at") or {}, hd.get("pvl") or {}
    pvl_s = confidence.split(pvl_t)
    # T-008 R3-R4: le due cifre pubbliche come in Panoramica (candidato = misurato + candidato), poi la scala
    b += ('<p>Le cifre pubbliche, le stesse della Panoramica: violazioni AT <b>' + num(hat.get("confirmed")) +
          '</b> enti confermati e <b>' + num(hat.get("candidate")) + '</b> candidati; violazioni PVL <b>' +
          num(pvl_s["confirmed"]) + '</b> CIG confermati e <b>' + num(pvl_s["candidate"]) + '</b> candidati. '
          '«Candidato» qui somma i livelli «misurato» e «candidato» della scala.</p>')
    b += '<div class="tm-cards">'
    for lv in CF_LEVELS:
        b += (f'<div class="tm-card"><div class="n">{num(at_t[lv])}</div><div class="l">enti con esito AT di livello '
              f'«{e(CF_LABEL[lv])}» (conformi e non)</div></div>')
    b += (f'<div class="tm-card"><div class="n">{num(pvl_s["candidate"] + pvl_t["unknown"])}</div>'
          '<div class="l">CIG PVL sotto «confermato» (candidati e ignoti)</div></div></div>')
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
              f"<td class=muted>{'misura della sezione AT (imbuto dalla home)' if pname == 'not_measured' else 'una controprova sul gestore può chiudere tutti i suoi enti'}</td></tr>")
    b += "</table>"
    b += ("<h2>Coda degli enti</h2><p class=muted>Ordinata per peso (violazioni PVL) dentro ogni livello: "
          "da dove conviene partire.</p>"
          "<table><tr><th>ente</th><th>piattaforma</th><th>esito AT</th><th>livello</th>"
          f"<th class=num>{'CIG PVL, non conformità candidata' if run.get('review') else 'violazioni PVL'}</th>"
          "<th>prossimo passo</th></tr>")
    order = {"unknown": 0, "candidate": 1}
    shown = (lambda x: pvl_figs(x)["candidate"]) if run.get("review") else (lambda x: pvl_viol(x["pvl"]))
    for x in sorted(queue, key=lambda x: (order[x["confidence"]["at"]], -shown(x), x["name"]))[:30]:
        lv = x["confidence"]["at"]
        nxt = ("misura della sezione AT (imbuto dalla home)" if x["at"]["status"] == "at_not_measured" else CF_UPGRADE.get(lv, "—"))
        b += (f'<tr><td>{ent_link(x, "enti/")}</td>'
              f'<td class=muted>{e(PLATFORM_LABEL.get(x["platform"], x["platform"]))}</td>'
              f'<td>{e(OUTCOME_LABEL.get(x["at"]["outcome"], x["at"]["outcome"]))}</td><td>{cfchip(lv)}</td>'
              f'<td class=num>{num(pvl_figs(x)["candidate"] if run.get("review") else pvl_viol(x["pvl"]))}</td>'
              f'<td class=muted>{e(nxt)}</td></tr>')
    b += "</table>"
    months = run.get("months", [])
    if months and run.get("dummy"):
        b += ("<h2>Andamento della coda</h2><p class=muted>Quanti enti restano sotto «confermato» a ogni "
              "ciclo: la coda deve scendere. [Serie vera nel run reale; qui andamento finto]</p>" +
              spark([max(1, len(queue) + (7 - 3 * i)) for i in range(len(months))]))
    page(dest, "approfondimento.html", "Approfondimento", b, run)


VERIFY_INTRO = """<h1>Come verificare una non conformità candidata</h1>
<p>Ogni numero di testa ha due cifre. <b>Confermato</b>: la violazione è stata riprodotta secondo la regola del suo
tipo. <b>Non conformità candidata</b>: è stata misurata, ma la conferma non c'è ancora. Le due cifre non si sommano.
Qui sotto, per ogni tipo, che cosa aprire, che cosa guardare e quale esito conferma o smentisce il caso. Bastano un
browser e una connessione qualsiasi; per i link PVL l'elenco dei casi di un ente è nel file
<code>&lt;codice fiscale&gt;-cig.csv</code> della sua scheda (colonne <code>cig</code>, <code>figure</code>,
<code>violation_type</code>, <code>detail</code>, <code>link</code>).</p>
<p class=muted>Dove trovare un CIG: la scheda del CIG negli open data ANAC
(<code>https://dati.anticorruzione.it/superset/dashboard/dettaglio_cig/?cig=</code> seguito dal CIG) e la ricerca per
CIG della Piattaforma per la pubblicità legale (<code>https://pubblicitalegale.anticorruzione.it</code>).</p>"""

VERIFY_TYPES = [  # (ancora, titolo, che cosa aprire, che cosa guardare, conferma, smentisce)
    ("c1bis", "PVL, C1-bis: avviso assente (proposto)",
     "La ricerca per CIG della Piattaforma per la pubblicità legale e la scheda del CIG negli open data ANAC.",
     "Se per quel CIG c'è un avviso (bando, avviso di aggiudicazione o affidamento diretto). La colonna "
     "<code>detail</code> dice la famiglia della procedura nell'analisi delle esenzioni (per esempio "
     "<code>B6_procedure_with_notice</code>, procedura con bando).",
     "Nessun avviso per il CIG, e la procedura non rientra in un'esenzione (per esempio non è un appalto basato su un "
     "accordo quadro dell'art. 59 d.lgs. 36/2023, che ha l'avviso trimestrale raggruppato).",
     "L'avviso c'è (il mirror ANAC che leggiamo era più vecchio o incompleto), oppure la procedura rientra in "
     "un'esenzione: allora il caso esce, e conviene segnalarcelo."),
    ("c1", "PVL, C1: avviso senza link ai documenti di gara (proposto)",
     "L'avviso del CIG sulla Piattaforma per la pubblicità legale.",
     "Il campo del collegamento ai documenti di gara (art. 88 c.1 d.lgs. 36/2023: «il collegamento ipertestuale "
     "presso il quale i documenti di gara sono accessibili»).",
     "Il campo è vuoto e la procedura non rientra in un'esenzione.",
     "Il link c'è nell'avviso, oppure la procedura rientra in un'esenzione."),
    ("c2c3", "PVL, C2/C3: link ai documenti di gara irraggiungibile",
     "Il link della colonna <code>link</code>, con un browser, da una connessione di casa o del telefono, "
     "in due giorni diversi.",
     "Se si apre la pagina della procedura. La colonna <code>detail</code> dice che cosa ha visto il nostro server: "
     "<code>timeout</code>, <code>dns_error</code>, <code>connect_error</code> (errore di rete), "
     "<code>http_not_found</code> (404), <code>http_4xx</code>, <code>login_required</code>, "
     "<code>redirect_loop</code>, <code>soft_404</code> (errore della pagina), <code>tls_invalid</code> "
     "(certificato non valido).",
     "Anche da casa il link non si apre o dà lo stesso errore, in giorni diversi. È la nostra controprova: "
     "un caso «confermato» l'ha già superata.",
     "Da casa la pagina si apre: allora il blocco riguardava solo i server dei datacenter (non è irraggiungibile per "
     "il cittadino), oppure il problema è stato corretto."),
    ("link-malformed", "PVL, link scritto male (<code>invalid_link_malformed</code>)",
     "La scheda del CIG negli open data ANAC o l'avviso sulla PVL: il link come è scritto, non come lo correggerebbe "
     "un lettore.",
     "Il difetto indicato in <code>detail</code>: <code>scheme_invalid</code> (schema sbagliato, «htps://»), "
     "<code>scheme_doubled</code> («http://https//…»), <code>host_invalid_chars</code> (spazi o virgole nel nome "
     "del sito), <code>host_missing</code> (nome del sito assente o di una parte sola), <code>concatenated</code> "
     "(due indirizzi incollati).",
     "Il testo pubblicato ha il difetto e il browser non apre la pagina della procedura copiandolo così com'è.",
     "Il testo pubblicato è corretto (la nostra copia è diversa) o il browser apre la pagina."),
    ("link-internal", "PVL, link a un host interno (<code>invalid_link_internal_host</code>)",
     "Il link della colonna <code>link</code>.",
     "Il nome del sito: un nome interno, di redazione o di collaudo (<code>int</code>, <code>intranet</code>, "
     "<code>…-val</code>, <code>redazione-…</code>), un indirizzo di rete privata (192.168…, 10…) o un nome "
     "<code>.local</code> o <code>.lan</code>.",
     "Dall'esterno il nome non esiste o non risponde.",
     "Il sito è pubblico e apre la pagina della procedura."),
    ("link-typo", "PVL, refuso nell'indirizzo (<code>invalid_link_host_typo</code>)",
     "Il link della colonna <code>link</code> e lo stesso link con o senza <code>www.</code>.",
     "Se il nome scritto esiste nel DNS (per esempio con <code>nslookup</code> o aprendolo nel browser).",
     "Il nome scritto non esiste, la variante corretta sì ed è il sito dell'ente.",
     "Il nome scritto esiste e apre la pagina."),
    ("link-govit", "PVL, link a un dominio .gov.it scaduto (<code>invalid_link_legacy_govit</code>)",
     "Il link della colonna <code>link</code>, con e senza <code>www.</code>.",
     "Se il dominio .gov.it esiste ancora.",
     "Il dominio non esiste più né con né senza <code>www.</code>.",
     "Il dominio esiste e apre la pagina."),
    ("at-robots", "AT, sezione non indicizzabile (robots.txt o noindex)",
     "La sezione «Amministrazione trasparente» indicata nella scheda dell'ente; poi <code>/robots.txt</code> del suo "
     "sito e del sito istituzionale; poi il sorgente della pagina.",
     "Una regola <code>Disallow</code> che copre il percorso della sezione per <code>*</code>, Googlebot o Bingbot; "
     "oppure <code>&lt;meta name=\"robots\" content=\"noindex\"&gt;</code> nella pagina o l'intestazione "
     "<code>X-Robots-Tag: noindex</code>.",
     "La regola o il noindex ci sono anche a distanza di almeno un'ora (è la nostra conferma per questi esiti).",
     "Nessuna regola blocca la sezione: il robots.txt o la pagina sono cambiati, e il caso esce alla rimisura."),
    ("at-waf", "AT, sezione respinta ai client automatici (WAF o challenge)",
     "La sezione indicata nella scheda dell'ente, con un browser e con un client senza JavaScript (per esempio "
     "<code>curl</code> con uno User-Agent dichiarato).",
     "Se il client automatico riceve la pagina o un rifiuto (403, pagina di verifica, challenge JavaScript).",
     "Il browser apre la sezione, il client automatico no, anche a distanza di almeno un'ora.",
     "Anche il client automatico riceve la pagina."),
    ("at-datacenter", "AT, sezione bloccata ai soli datacenter (confermata)",
     "La sezione indicata nella scheda dell'ente, da casa e da un server in un datacenter.",
     "Se il datacenter riceve la pagina.",
     "Da casa si apre, dal datacenter no: è il caso confermato dalla nostra controprova.",
     "Anche dal datacenter si apre."),
    ("at-struttura", "AT, pagina senza la struttura obbligatoria",
     "La pagina «Amministrazione trasparente» indicata nella scheda dell'ente, raggiunta dal link nella home.",
     "Se la pagina elenca le sotto-sezioni di primo livello dell'allegato A del d.lgs. 33/2013 (Disposizioni generali, "
     "Organizzazione, Consulenti e collaboratori, Personale, Bandi di gara e contratti, Bilanci…).",
     "Le sotto-sezioni mancano o sono meno di tre: c'è solo un testo o un elenco di documenti.",
     "Le sotto-sezioni ci sono (anche se caricate dopo qualche secondo): il caso esce alla rimisura."),
    ("at-tls", "AT, sezione presente con certificato TLS non valido",
     "La sezione indicata nella scheda dell'ente, con un browser aggiornato.",
     "Se il browser mostra un avviso di sicurezza («La connessione non è privata» o simili) prima della pagina; "
     "accettando l'avviso, la pagina è la sezione «Amministrazione trasparente» dell'ente.",
     "L'avviso compare: il certificato è scaduto, di un altro nome, non verificabile o autofirmato.",
     "La pagina si apre senza avvisi: il certificato è stato sistemato, e il caso esce alla rimisura."),
]


def build_verify(run, dest):
    """Pagina «Come verificare» (confidence-0.2, decisione di Fabio su D1 e D2): per tipo, che cosa aprire, che cosa
    guardare, quale esito conferma e quale smentisce una non conformità candidata."""
    b = VERIFY_INTRO + '<div class="verify">'
    for anchor, title, what, look, yes, no in VERIFY_TYPES:
        b += (f'<h2 id="{anchor}">{title}</h2><dl><dt>Che cosa aprire</dt><dd>{what}</dd>'
              f'<dt>Che cosa guardare</dt><dd>{look}</dd><dt>Conferma</dt><dd>{yes}</dd>'
              f'<dt>Smentisce</dt><dd>{no}</dd></dl>')
    b += ('</div><p class=muted>Un caso smentito o corretto va segnalato: esce alla misura successiva, che resta '
          'pubblica con le sue prove. Le regole complete sono nella pagina <a href="metodo.html">Metodo</a>.</p>')
    page(dest, "verifica.html", "Come verificare", b, run)


def split_cases(run: dict, src: Path, dest: Path) -> int:
    """`enti/<cf>-cig.csv` dall'elenco dei casi accanto al run (make_real_data, `cases_file`): solo enti con pagina.
    Segna `cases_csv` sugli enti che hanno il file."""
    import csv
    import gzip
    name = run.get("cases_file")
    path = src.parent / name if name else None
    if not path or not path.exists():
        return 0
    pages = {x["entity_id"]: x for x in run["entities"] if x.get("page", True)}
    (dest / "enti").mkdir(parents=True, exist_ok=True)
    n, cur, fh, w = 0, None, None, None
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        fields = [c for c in r.fieldnames if c != "entity_id"]
        for row in r:  # ordinato per ente (make_real_data.write_cases)
            eid = row["entity_id"]
            if eid not in pages:
                continue
            if eid != cur:
                if fh:
                    fh.close()
                cur = eid
                fh = open(dest / "enti" / f"{eid}-cig.csv", "w", encoding="utf-8", newline="")
                w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
                w.writeheader()
                pages[eid]["cases_csv"] = True
                n += 1
            w.writerow(row)
    if fh:
        fh.close()
    return n


def build_method(run, dest):
    md = (ROOT / "METODO.md").read_text(encoding="utf-8")
    paths = ('<div class="note"><b>Percorsi probatori.</b> Imbuti AT e PVL con i numeri dei lavori in corso, matrice '
             'degli stati (quale percorso, quanti tentativi, quali prove, quando un esito è «confermato»), KPI e valore '
             'peritale delle prove: <a href="/public/percorsi/">pagina dei percorsi probatori</a>.</div>')
    paths += ('<details class="mb-3"><summary>Il Monitor in un diagramma</summary>' + WD.figure("overview") +
              '<p>Tutti i flussi: <a href="come-funziona.html">come funziona</a>.</p></details>')
    page(dest, "metodo.html", "Metodo", autonomy_note(run) + paths + md_min(privacy.mask_ipv4(md)), run)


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
    dest.mkdir(parents=True, exist_ok=True)
    split_cases(run, src, dest)
    if run.get("css_file"):
        (dest / "style.css").write_text(CSS, encoding="utf-8")
    portal.copy_assets(dest)
    steps = [build_index, build_entities, build_platforms, build_violations, build_pvl,
             build_changes, build_articles, build_insight, build_verify, build_method]
    if run.get("rup", True):  # i run veri non portano dati personali: nessuna pagina RUP
        steps.append(build_rup)
    for f in steps:
        f(run, dest)
    for f in portal.PORTAL_BUILDERS:
        f(run, dest, page)
    n = len(list(dest.rglob("*.html")))
    print(f"sito in {dest}: {n} pagine")
    return 0


if __name__ == "__main__":
    sys.exit(main())
