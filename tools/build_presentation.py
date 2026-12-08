"""Presentazione del Transparency Monitor (3/12/2026): deck HTML autosufficiente e PDF, rigenerabili.

Pensata per un incontro con Transparency International Italia: è una presentazione rivolta a loro, non loro. Niente
loghi né marchi di TI, nessun nome di persona, nessun IP di casa, nessun segreto. Tutti i numeri vengono dalle fonti
del progetto al momento della generazione, ciascuno con la sua data:
  - build/real/run.json                              Monitor (doppia statistica, stati AT, classi PVL, perimetro)
  - tools/build_paths_page.py (funzioni di raccolta) imbuto AT full-2026-12, ricontrollo, controprova, PVL L2, in
                                                     SOLA LETTURA come la pagina «Percorsi probatori»
  - lavoro/paths-page/pvl-l1-cache.json              PVL L1 2026-12-pvl: solo la cache, mai il DB (in journal, un
                                                     lettore ferma lo scrittore)
  - build/public/indicepa-expand/data/manifest.json  enti fuori IndicePA
  - docs/WHISTLEBLOWING-DEFINIZIONI.md §13           base storica di giugno 2026 (costanti citate, metodo diverso)
Una fonte che non si apre ferma la generazione: in una presentazione un numero mancante non si sostituisce.

Uscite (build/ non è versionato; la cartella è vera, non un link, e build_hub.py la collega dall'indice pubblico):
  build/public/presentazione/index.html        deck 16:9: frecce, spazio, PagSu/PagGiù, Inizio/Fine, swipe; sugli
                                               schermi stretti le slide si impilano e si scorrono
  build/public/presentazione/presentazione.pdf una slide per pagina (1280×720 px), stampa di Chromium headless
  build/public/presentazione/numbers.json      i numeri usati, con fonte e data
Grafici in SVG in linea (skill dataviz: palette di riferimento, ordine categoriale blu-arancio-acqua-giallo validato
con validate_palette.js su #ffffff; rampa ordinale blu dal passo 250).

Uso, come mxmap.it (Chromium di playwright sta nella sua cache):
    sudo -u mxmap.it -H bash -lc 'cd ~/visibilita-pa && nice .venv/bin/python tools/build_presentation.py [--no-pdf]'
"""
from __future__ import annotations

import argparse
import hashlib
import html
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "build" / "public" / "presentazione"
SITE = "https://visibilita.51-158-36-151.sslip.io/public/"
GH = "https://github.com/mxmap-it/transparency-monitor"
W, H = 1280, 720  # misura di progetto di una slide (16:9)

# --- numeri ----------------------------------------------------------------------------------------


def e(x) -> str:
    return html.escape(str(x))


def num(v) -> str:
    if v is None:
        raise ValueError("numero mancante")
    return f"{v:,}".replace(",", ".")


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.0f}%"


def day(iso: str) -> str:
    """'2026-12-02T12:57:09Z' → '2/12/2026'."""
    d = datetime.fromisoformat(iso.replace("Z", "+00:00")[:25]) if "T" in iso else datetime.fromisoformat(iso)
    return f"{d.day}/{d.month}/{d.year}"


def span(s: str) -> str:
    """'2026-11-17 → 2026-12-01' → '17/11/2026-1/12/2026'."""
    return "-".join(day(x.strip()) for x in s.split("→"))


def stamp(iso: str) -> str:
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"{d.day}/{d.month}/{d.year} {d:%H:%M} UTC"


def paths_module():
    spec = importlib.util.spec_from_file_location("paths_page", ROOT / "tools" / "build_paths_page.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# base storica del whistleblowing: docs/WHISTLEBLOWING-DEFINIZIONI.md §13 (scan_run 20 del progetto Whistleblowing
# Monitor Italia, 15/6 19:06Z → 16/6 23:05Z, uscita datacenter). Metodo diverso: riferimento, non serie.
WB_BASELINE = [
    ("enti analizzati", 22878),
    ("sezione whistleblowing trovata", 14771),
    ("canale digitale presente", 8320),
    ("canale digitale raggiungibile", 7825),
    ("policy visibile", 10799),
    ("anonimato dichiarato", 4064),
]
WB_REGISTRY = 7550  # registro WhistleblowingPA, righe (§12)

def load_numbers() -> dict:
    run = json.loads((ROOT / "build" / "real" / "run.json").read_text(encoding="utf-8"))
    hl = run["headline"]
    ents = run["entities"]
    at_status: dict[str, int] = {}
    for x in ents:
        s = (x.get("at") or {}).get("status") or "at_not_measured"
        at_status[s] = at_status.get(s, 0) + 1
    viol = {v["code"]: v for v in run["violations"].values()}
    pvl_cigs = sum(((x.get("pvl") or {}).get("cigs") or 0) for x in ents)
    src = {}
    for s in run["sources"]:
        src.setdefault(s["run_id"], s)  # il primo vince (2026-11-pvl compare due volte: misura e riclassificazione)
    perimeter = src["ipa-reconcile-2026-11-11"]
    n = {
        "monitor": {
            "generated": run["generated"], "method_version": run["method_version"],
            "confidence_version": run["confidence_version"], "entities": len(ents),
            "perimeter_ipa": int(perimeter["detail"].split()[0]), "perimeter_date": perimeter["date"],
            "autonomous": run["autonomy_info"]["entities"], "office_cfs": 1942,
            "at": hl["at"], "pvl": hl["pvl"], "at_status": at_status, "pvl_cigs": pvl_cigs,
            "at_measured": len(ents) - at_status.get("at_not_measured", 0),
            "violations": {k: {"count": v.get("count"), "confirmed": v.get("confirmed"),
                               "candidate": v.get("candidate"), "norm": v.get("norm")} for k, v in viol.items()},
            "at_map_dates": src["cross-pvl-2026-11"]["date"], "pvl_l1_date": next(s["date"] for s in run["sources"] if s["run_id"] == "2026-11-pvl"),
            "countercheck_dates": src["countercheck-2026-11"]["date"],
            "mirror": src["pvl-level0"]["detail"], "c1": run["c1_info"],
        },
    }
    # «Office CFs»: la nota del Monitor li conta (1.942 CF di uffici ricondotti al loro ente); si rilegge dal testo
    for note in run["notes"]:
        if note.startswith("Articolazioni:"):
            n["monitor"]["office_cfs"] = int(note.split()[1].replace(".", ""))
    pp = paths_module()
    errors: list[str] = []
    n["generated"] = pp.now_utc()
    n["funnel"] = pp.safe(pp.funnel_stats, errors, "imbuto AT")
    n["recheck"] = pp.safe(pp.recheck_stats, errors, "ricontrollo AT")
    n["countercheck"] = pp.safe(pp.countercheck_stats, errors, "controprova")
    n["pvl_l2"] = pp.safe(pp.pvl_l2_stats, errors, "PVL livello 2")
    if errors:
        raise SystemExit("fonti non disponibili: " + "; ".join(errors))
    n["funnel"].pop("by_entity", None)
    l1 = json.loads((ROOT / "lavoro" / "paths-page" / "pvl-l1-cache.json").read_text(encoding="utf-8"))
    l1.pop("_read_at_epoch", None)
    n["pvl_l1"] = l1
    man = json.loads((ROOT / "build" / "public" / "indicepa-expand" / "data" / "manifest.json")
                     .read_text(encoding="utf-8"))
    n["expand"] = {"run_id": man["run_id"], "generated": man["generated"], "method": man["method_version"],
                   "organisations": man["summary"]["organisations"], "included": man["summary"]["included"]}
    n["wb_baseline"] = {"rows": WB_BASELINE, "registry": WB_REGISTRY, "source": "docs/WHISTLEBLOWING-DEFINIZIONI.md §13"}
    n["fixed"] = {"evidence_blobs": 94607, "evidence_blobs_date": "2026-12-01",
                  "source": "docs/PERCORSI-PROBATORI.md §1 e §4.5 (indice delle prove al 1/12)"}
    return n


# --- grafici (SVG in linea) -----------------------------------------------------------------------

def bar_svg(frac: float, cls: str, tip: str, h: int = 22) -> str:
    """Barra orizzontale: estremità dati arrotondata (4 px), quadrata alla linea di base."""
    w = max(0.4, min(100.0, 100 * frac))
    sq = f'<rect class="{cls}" x="0" y="0" width="{min(w, 1.0):.2f}%" height="{h}"/>' if w > 1 else ""
    return (f'<svg class="hbar" width="100%" height="{h}" role="img" aria-label="{e(tip)}" data-tip="{e(tip)}" '
            f'tabindex="0"><rect class="{cls}" x="0" y="0" width="{w:.2f}%" height="{h}" rx="4"/>{sq}</svg>')


def funnel_chart(n: dict) -> str:
    f = n["funnel"]
    st, fa = f["status"], f["found_at"]
    done = sum(st.values())
    residue = done - st.get("no_home_url", 0) - st.get("found_from_home", 0)
    levels = [("L0", "L0 · lettura statica"), ("L1", "L1 · percorsi noti"), ("L2", "L2 · browser con JavaScript"),
              ("L3", "L3 · menu, cookie, iframe"), ("L4", "L4 · browser reale")]
    rows, entering = [], residue
    for lv, _ in reversed(levels):
        entering += fa.get(lv, 0)
        rows.append(entering)
    rows.reverse()
    vmax = rows[0]
    out = ['<div class="funnel">']
    for (lv, label), ent in zip(levels, rows):
        found = fa.get(lv, 0)
        tip = f"{label}: {num(ent)} enti entrano, {num(found)} sezioni trovate a questo livello"
        out.append(f'<div class="frow"><div class="flab">{e(label)}</div>{bar_svg(ent / vmax, "c1", tip)}'
                   f'<div class="fval"><b>{num(ent)}</b> entrano · trovate {num(found)}</div></div>')
    l5, l5done = f["l5_queue"], f["l5_done"]
    out.append(f'<div class="frow"><div class="flab">L5 · rete residenziale</div>'
               f'{bar_svg(l5 / vmax, "pl", f"L5: {num(l5)} enti in coda, {num(l5done)} provati")}'
               f'<div class="fval"><b>{num(l5)}</b> in coda · di notte</div></div>')
    l6 = st.get("not_found_from_home", 0) + st.get("found_not_linked", 0)
    out.append(f'<div class="frow"><div class="flab">L6 · agente con IA</div>'
               f'{bar_svg(l6 / vmax, "pl", f"L6: {num(l6)} enti oggi non trovati o non collegati; in progettazione")}'
               f'<div class="fval"><b>{num(l6)}</b> enti · in sviluppo</div></div>')
    out.append('<div class="fline"><span>misura passiva: si legge ciò che l\'ente pubblica ↑</span>'
               '<span>↓ misura attiva</span></div>')
    out.append('<div class="frow active"><div class="flab">Stadio attivo</div><div class="fact">Richiesta di accesso '
               'civico semplice, solo per i rilievi confermati</div><div class="fval">ultima fase · non implementata'
               '</div></div></div>')
    return out[0] + "".join(out[1:])


def segbar(parts: list[tuple[str, int, str]], total: int) -> str:
    """Barra segmentata alta (28 px): parti proporzionali, 2 px di superficie fra le parti, quota scritta dentro solo
    se la parte vale almeno il 10% (sta anche sul telefono); i valori di tutte le parti sono nella legenda."""
    out = ['<div class="segbar" role="img" aria-label="' + e("; ".join(f"{lab}: {num(v)}" for _, v, lab in parts))
           + '">']
    for cls, v, lab in parts:
        if not v:
            continue
        share = v / total
        txt = pct(v, total) if share >= 0.10 else ""
        out.append(f'<div class="seg {cls}" style="flex:{v} 1 0" tabindex="0" '
                   f'data-tip="{e(lab)}: {num(v)} ({pct(v, total)})"><span>{txt}</span></div>')
    out.append("</div>")
    leg = "".join(f'<span><i class="{cls}"></i>{e(lab)} <b>{num(v)}</b></span>' for cls, v, lab in parts)
    return "".join(out) + f'<div class="legend">{leg}</div>'


def pvl_bars(n: dict) -> str:
    v = n["monitor"]["violations"]
    rows = [("link ai documenti irraggiungibile, confermato", v["unreachable"]["confirmed"], "c1"),
            ("link KO dal server, controprova da casa in corso", v["unreachable_candidate"]["candidate"], "c2"),
            ("avviso assente (C1-bis, stato proposto)", v["c1bis_candidate"]["candidate"], "c2"),
            ("avviso senza link ai documenti (C1, stato proposto)", v["c1_candidate"]["candidate"], "c2"),
            ("link scritto male (schema, host, indirizzi incollati)", v["link_malformed"]["candidate"], "c2"),
            ("refuso nel nome del sito", v["link_host_typo"]["candidate"], "c2"),
            ("host interno o di collaudo", v["link_internal_host"]["candidate"], "c2"),
            ("dominio .gov.it scaduto", v["link_legacy_govit"]["candidate"], "c2")]
    vmax = max(r[1] for r in rows)
    out = ['<div class="legend"><span><i class="c1"></i>confermato</span><span><i class="c2"></i>non conformità '
           'candidata</span></div><div class="pbars">']
    for lab, val, cls in rows:
        out.append(f'<div class="prow"><div class="plab">{e(lab)}</div>{bar_svg(val / vmax, cls, f"{lab}: {num(val)} CIG", 16)}'
                   f'<div class="pval">{num(val)}</div></div>')
    out.append("</div>")
    return "".join(out)


# --- slide ----------------------------------------------------------------------------------------
# Versione 2 (Fabio, 3/12): concisa. Mostra una vigilanza automatizzata a più livelli, su grandi quantità di enti e
# di dati, per i 4 pilastri; che cosa produce (dashboard pubbliche, notifiche agli enti, strumento per ANAC) e il
# ruolo di Transparency International Italia. I dettagli di metodo stanno nelle pagine pubbliche, non nel deck.

PILLARS = [
    ("AT", "Amministrazione trasparente", "d.lgs. 33/2013", "sezione presente, raggiungibile, indicizzabile",
     "in produzione"),
    ("PVL", "Pubblicità a valore legale", "d.lgs. 36/2023 art. 88", "avviso, link ai documenti di gara, link funzionante",
     "in produzione"),
    ("FOIA", "Accesso civico", "d.lgs. 33/2013 art. 5", "ufficio, modalità, recapiti, potere sostitutivo",
     "pilota"),
    ("WB", "Whistleblowing", "d.lgs. 24/2023", "canale, software, accessibilità, piano anticorruzione",
     "in progettazione"),
]


def slides(n: dict) -> list[dict]:
    m, f, cc, l1, ex = n["monitor"], n["funnel"], n["countercheck"], n["pvl_l1"], n["expand"]
    mon_day, gen_day = day(m["generated"]), day(n["generated"])
    at_s = m["at_status"]
    st = f["status"]
    f_done = sum(st.values())
    cc_total = sum(cc["verdicts"].values())
    S = []

    def add(title: str, body: str, source: str = "", cls: str = "") -> None:
        S.append({"title": title, "body": body, "source": source, "cls": cls})

    # 1
    add("", f"""
<div class="cover">
<p class="kick">Transparency Monitor</p>
<h1>Vigilanza automatizzata sulla trasparenza della pubblica amministrazione</h1>
<p class="lead">Un software che misura in automatico, senza chiedere nulla agli enti, la conformità di
<b>{num(m['entities'])} amministrazioni</b> su quattro pilastri: Amministrazione trasparente, Pubblicità a valore legale,
Accesso civico, Whistleblowing.</p>
<p class="meta">Presentazione per Transparency International Italia · dati al {gen_day}</p>
</div>""", cls="s-cover")

    # 2
    cards = "".join(
        f'<div class="pillar"><div class="pk">{e(k)}</div><h3>{e(t)}</h3><div class="pn">{e(norm)}</div>'
        f'<p>{e(what)}</p><span class="pst {"on" if s == "in produzione" else ""}">{e(s)}</span></div>'
        for k, t, norm, what, s in PILLARS)
    add("Quattro pilastri, un solo sistema di vigilanza", f"""
<div class="pillars">{cards}</div>
<p class="lead2">Stessa macchina per tutti e quattro: stessi livelli di misura, stessi stati, stesse prove, stesse
serie nel tempo. Un pilastro nuovo si aggiunge al sistema, non accanto.</p>""",
        "SPECIFICA §8; normativa archiviata nel progetto.")

    # 3
    add("Scala: tutti gli enti, tutti i bandi, in automatico", f"""
<div class="tiles big">
<div class="tile"><div class="n">{num(m['entities'])}</div><div class="l">enti pubblici sotto misura</div>
<div class="d">tutto IndicePA più {num(m['autonomous'])} enti autonomi; altre {num(ex['included'])} stazioni appaltanti
individuate fuori da IndicePA</div></div>
<div class="tile"><div class="n">{num(m['pvl_cigs'])}</div><div class="l">procedure di gara (CIG) analizzate</div>
<div class="d">dal 2024, dagli open data ANAC</div></div>
<div class="tile"><div class="n">{num(l1['urls_chosen'])}</div><div class="l">link ai documenti di gara aperti uno per uno</div>
<div class="d">{num(l1['measured'])} già misurati nel giro di dicembre</div></div>
<div class="tile"><div class="n">{num(f_done)}</div><div class="l">siti di enti esplorati per trovare la sezione AT</div>
<div class="d">{num(f['attempts_total'])} tentativi registrati, {num(f['evidence']['screenshots'])} screenshot</div></div>
</div>
<p class="lead2">Nessun questionario, nessuna autodichiarazione: il sistema legge ciò che l'ente pubblica, come lo
leggerebbe un cittadino, un giornalista o un'impresa concorrente.</p>""",
        f"Monitor del {stamp(m['generated'])}; run full-2026-12 e 2026-12-pvl letti il {stamp(n['generated'])}.")

    # 4
    add("Misura a più livelli, intelligenza artificiale dove le regole non bastano", f"""
<div class="cols-funnel">
<div>{funnel_chart(n)}</div>
<div class="side">
<p>Ogni ente passa dal metodo più semplice al più costoso e si ferma al primo che trova: lettura della pagina,
browser con JavaScript, interazione con menu e cookie, browser reale, connessione residenziale.</p>
<p><b>{pct(f['found_at'].get('L0', 0), st.get('found_from_home', 1))}</b> delle sezioni si trova già al primo
livello: il costo si concentra sui casi difficili.</p>
<p>Sul residuo lavora un <b>agente con modello linguistico</b> che naviga il sito come una persona. Ogni non
conformità resta legata a una regola scritta e a prove verificabili.</p>
</div></div>""", f"Run full-2026-12, {num(f_done)} enti su {num(f['total'])} al {stamp(n['generated'])}.")

    # 5
    total = m["entities"]
    parts = [("g", at_s.get("at_not_measured", 0), "non ancora misurata"),
             ("c1", at_s.get("at_compliant", 0), "in regola"),
             ("c2", at_s.get("at_not_indexable", 0), "non indicizzabile"),
             ("c3", at_s.get("at_datacenter_blocked", 0), "bloccata ai programmi"),
             ("c4", at_s.get("at_browser_only", 0), "solo per browser"),
             ("c4", at_s.get("at_tls_invalid", 0), "certificato TLS non valido"),
             ("c4", at_s.get("at_unstructured", 0), "senza struttura")]
    add("Primi risultati", f"""
<div class="cols2 res">
<div>
<div class="hero"><div class="hl">Amministrazione trasparente · enti non in regola</div>
<div class="hn"><span><b>{num(m['at']['confirmed'])}</b> confermati</span><span><b>{num(m['at']['candidate'])}</b>
da confermare</span></div><div class="hd">su {num(m['at_measured'])} enti con la sezione misurata</div></div>
<h3>Sezioni AT dei {num(total)} enti</h3>
{segbar(parts, total)}
</div>
<div>
<div class="hero"><div class="hl">Pubblicità a valore legale · procedure con violazione</div>
<div class="hn"><span><b>{num(m['pvl']['confirmed'])}</b> confermate</span><span><b>{num(m['pvl']['candidate'])}</b>
da confermare</span></div><div class="hd">su {num(m['pvl_cigs'])} CIG dal 2024</div></div>
{pvl_bars(n)}
</div></div>""", f"Monitor del {stamp(m['generated'])}. «Confermato»: riprodotto secondo la regola scritta del suo "
         f"tipo; ogni caso si può ricontrollare con la pagina «Come verificare».")

    # 6
    add("Che cosa produce", f"""
<div class="outs">
<div class="out"><div class="oi">1</div><h3>Dashboard pubbliche</h3><p>Lo stato di ogni ente, per pilastro, con
classifiche per tipo di ente e per territorio e l'andamento nel tempo. Già online.</p></div>
<div class="out"><div class="oi">2</div><h3>Comunicazioni informative agli enti</h3><p>Un messaggio automatico
all'RPCT che non accusa: spiega che cosa non abbiamo trovato, rimanda alla pagina dell'ente e chiede l'indirizzo
giusto. L'ente può mettersi in regola; noi correggiamo ciò che il software non vedeva. Progettate, oggi spente.</p></div>
<div class="out"><div class="oi">3</div><h3>Uno strumento per ANAC</h3><p>Elenco dei rilievi per ente, con prove
datate e riproducibili, filtri per priorità e storico: la base per una vigilanza su tutti gli enti, non a
campione.</p></div>
<div class="out"><div class="oi">4</div><h3>Serie nel tempo</h3><p>Ciclo continuo di misura: chi migliora, chi
peggiora, quanto tempo serve a correggere, per ente, categoria e area geografica.</p></div>
</div>""", f"Pagine pubbliche: {SITE}")

    # 6-bis
    add("Un approccio morbido: informare prima di contestare", """
<div class="flow soft">
<div class="fbox"><b>1 · Misura</b><br>automatica, su tutti gli enti</div>
<div class="farrow">→</div>
<div class="fbox"><b>2 · Prima i nostri errori</b><br>ciò che non troviamo si analizza per gruppi e a campione:
spesso è un limite del software</div>
<div class="farrow">→</div>
<div class="fbox"><b>3 · Messaggio all'ente</b><br>all'RPCT, una campagna per volta (AT, accesso civico,
whistleblowing): «forse è un nostro limite tecnico, ci aiuta?»</div>
<div class="farrow">→</div>
<div class="fout">
<div><b>L'ente ci indica la sezione</b>: il software la verifica e impara a trovarla</div>
<div><b>L'ente si accorge del problema</b>: pubblica e il caso si chiude con merito</div>
<div><b>Nessuna risposta</b>: solo allora la non conformità si valida</div></div>
</div>
<div class="cols2 soft-cols">
<div><h3>Una pagina pubblica per ogni ente</h3><p>Che cosa abbiamo testato e misurato, gli esiti, i
cambiamenti nel tempo, come verificare. Ottimizzata per i motori di ricerca. Un modulo per suggerire l'indirizzo
corretto, che il software controlla da solo.</p></div>
<div><h3>Collaborazione, non sanzione</h3><p>Gli enti si ravvedono senza costi; le loro risposte ci fanno
scoprire e diagnosticare ciò che il software non sapeva rilevare. Il messaggio ringrazia e invita alla comunità del
progetto.</p></div>
</div>""", "decisions/verification-campaign-2026-12-05.md; ROADMAP R13. Oggi nessun invio.")

    # 7
    add("Il ruolo di Transparency International Italia", """
<div class="actors">
<div class="act mon"><h3>Transparency Monitor</h3><p>misura automatica e continua dei quattro pilastri</p></div>
<div class="arr">→</div>
<div class="act ti"><h3>Transparency International Italia</h3><p>dà priorità, lettura giuridica e voce pubblica ai
risultati; accompagna chi vigila e chi deve adeguarsi</p></div>
<div class="arr">→</div>
<div class="act tgt">
<div><b>ANAC</b>: supporto alla vigilanza con rilievi già documentati</div>
<div><b>Enti</b>: un messaggio informativo e il modo per mettersi in regola o correggerci</div>
<div><b>Cittadini e stampa</b>: dashboard aperte e dati riusabili</div></div>
</div>
<p class="lead2">Obiettivo comune: il massimo livello di conformità degli enti sulle norme di trasparenza, con un
controllo diffuso che non dipende dalle forze ispettive.</p>""")

    # 8
    add("Roadmap", f"""
<div class="steps">
<div class="step on"><div class="sk">Ora</div><h3>AT e PVL in ciclo continuo</h3><p>misura su tutti gli enti,
conferma, prove con valore peritale, agente con modello linguistico sul residuo</p></div>
<div class="step"><div class="sk">Poi</div><h3>Accesso civico e Whistleblowing</h3><p>stessa macchina:
recapiti e potere sostitutivo; canali, software, accessibilità, piano anticorruzione</p></div>
<div class="step"><div class="sk">Infine</div><h3>Verifica partecipata con gli enti</h3><p>pagina pubblica per
ente; messaggio informativo all'RPCT, una campagna per volta; solo dopo lo scambio si valida la non conformità</p></div>
<div class="step fut"><div class="sk">Sviluppi futuri</div><h3>Dentro i documenti</h3><p>lettura e
interpretazione dei singoli documenti di gara con l'intelligenza artificiale</p></div>
</div>""", "ROADMAP R10-R13.")

    # 9
    links = [("Indice pubblico", f"{SITE}index.html"),
             ("Transparency Monitor: enti e violazioni", f"{SITE}site-real/index.html"),
             ("Come verificare una non conformità", f"{SITE}site-real/verifica.html"),
             ("Metodo: imbuti, stati, prove", f"{SITE}percorsi/index.html"),
             ("Codice, metodo e dati (EUPL 1.2, CC BY 4.0)", GH)]
    lis = "".join(f'<li><span>{e(a)}</span><a href="{e(b)}">{e(b.replace("https://", ""))}</a></li>' for a, b in links)
    add("Link", f"""<ul class="links">{lis}</ul>
<p class="note">Numeri generati il {stamp(n['generated'])}; le pagine pubbliche si aggiornano da sole.</p>""")
    return S


# --- pagina ---------------------------------------------------------------------------------------

CSS = """
:root{--bg:#eeeeea;--paper:#fafaf8;--card:#fff;--fg:#1a1a1a;--muted:#5b5b56;--line:#e3e2dd;--accent:#1a5fb4;
--chip:#eef1f6;--c1:#2a78d6;--c2:#eb6834;--c3:#1baf7a;--c4:#eda100;--g:#c9c7bf;--pl:#d9d7cf;--grid:#e1e0d9;
color-scheme:light}
*{box-sizing:border-box}html,body{margin:0;background:var(--bg);color:var(--fg)}
body{font:16px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--accent)}
.slide{width:1280px;height:720px;background:var(--paper);position:relative;overflow:hidden;padding:44px 64px 54px;
display:flex;flex-direction:column}
.slide>h2{font-size:31px;line-height:1.15;margin:0 0 18px;letter-spacing:-.01em;max-width:1100px}
.slide .body{flex:1;min-height:0;font-size:17px}
.slide .foot{position:absolute;left:64px;right:64px;bottom:16px;display:flex;justify-content:space-between;gap:24px;
font-size:12px;color:var(--muted);border-top:1px solid var(--line);padding-top:7px}
.slide .foot .src{max-width:1000px}.slide .foot>span:last-child{white-space:nowrap}
h3{font-size:17px;margin:0 0 8px;color:var(--fg)}
p{margin:0 0 10px}ul,ol{margin:0 0 10px;padding-left:22px}li{margin:0 0 5px}
.cols2{display:grid;grid-template-columns:1fr 1fr;gap:28px}.cols2.tight{gap:28px;margin-top:14px}
.box{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px}
blockquote{margin:0 0 12px;padding:6px 12px;border-left:3px solid var(--accent);background:var(--chip);
font-size:15.5px;border-radius:0 6px 6px 0}blockquote cite{display:block;font-style:normal;color:var(--muted);
font-size:13px;margin-top:4px}
.why{margin-top:18px;background:var(--card);border:1px solid var(--line);border-left:4px solid var(--accent);
border-radius:8px;padding:12px 16px;font-size:16.5px}
.note{font-size:14px;color:var(--muted)}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.tile .n{font-size:34px;font-weight:650;line-height:1.1}.tile .l{font-size:15px;font-weight:600;margin:4px 0}
.tile .d{font-size:13px;color:var(--muted)}
.tiles.small{grid-template-columns:1fr 1fr;gap:10px}.tiles.small .n{font-size:26px}
.t{border-collapse:collapse;width:100%;font-size:14.5px;background:var(--card)}
.t th,.t td{border:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}
.t th{background:var(--chip);font-weight:600}.t td.num{text-align:right;font-variant-numeric:tabular-nums}
.t.ev td,.t.ev th{font-size:14px;padding:6px 9px}.t.ev td:first-child{font-weight:600;width:22%}
.t.blocks{table-layout:fixed}.t.blocks td,.t.blocks th{font-size:13.5px}.t+.note{margin-top:8px}.t.blocks td:first-child{font-weight:600;color:var(--muted);width:9%}
.pack{margin-top:14px;background:var(--card);border:1px solid var(--line);border-left:4px solid var(--c3);
border-radius:8px;padding:10px 14px;font-size:15px}
.states{display:grid;grid-template-columns:150px 1fr;gap:6px 10px;margin:0 0 14px}
.states dt,.states dd{margin:0}
.pill{display:inline-block;border-radius:999px;padding:1px 10px;font-size:13.5px;font-weight:600;border:1px solid}
.pill.ok{color:#0f5f30;border-color:#1a7a3c;background:#e6f2ea}.pill.cand{color:#7a4800;border-color:#b26a00;
background:#fbf0e0}.pill.nd{color:var(--muted);border-color:var(--line);background:var(--chip)}
.ex{background:var(--chip);border-radius:8px;padding:8px 12px;font-size:15px}
/* funnel */
.cols-funnel{display:grid;grid-template-columns:1fr 310px;gap:30px}
.funnel{margin-top:4px}
.frow{display:grid;grid-template-columns:215px minmax(0,1fr) 250px;gap:12px;align-items:center;margin:0 0 11px}
.flab{font-size:15px;text-align:right}.fval{font-size:14px;color:var(--muted)}.fval b{color:var(--fg)}
.fline{display:flex;justify-content:space-between;border-top:2px solid var(--fg);margin:16px 0 10px;padding-top:4px;
font-size:13px;color:var(--muted)}
.frow.active .fact{border:1.5px solid var(--fg);border-radius:8px;padding:7px 10px;font-size:14.5px;background:var(--card)}
.side{font-size:15.5px}
svg.hbar{display:block;overflow:visible}svg.hbar:focus{outline:2px solid var(--accent);outline-offset:2px}
.c1{fill:var(--c1);background:var(--c1)}.c2{fill:var(--c2);background:var(--c2)}.c3{fill:var(--c3);background:var(--c3)}
.c4{fill:var(--c4);background:var(--c4)}.g{fill:var(--g);background:var(--g)}.pl{fill:var(--pl);background:var(--pl)}
/* results */
.res{grid-template-columns:1fr 1fr;gap:32px}
.hero{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 16px;margin-bottom:10px}
.hero .hl{font-size:14px;color:var(--muted);font-weight:600}.hero .hn{display:flex;gap:2px 26px;flex-wrap:wrap;font-size:15px}
.hero .hn b{font-size:36px;font-weight:650;margin-right:4px}.hero .hd{font-size:13px;color:var(--muted)}
.segbar{display:flex;gap:2px;height:28px;margin:6px 0 8px}
.seg{border-radius:4px;min-width:2px;display:flex;align-items:center;padding-left:7px;font-size:13px;font-weight:600;
color:#fff;overflow:visible;white-space:nowrap}.seg.g{color:#0b0b0b}.seg.c4{color:#0b0b0b}
.legend{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13px;color:var(--muted);margin:2px 0 8px}
.legend i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.legend b{color:var(--fg);font-weight:600}
.pbars{margin-top:4px}.prow{display:grid;grid-template-columns:260px minmax(0,1fr) 72px;gap:10px;align-items:center;
margin:0 0 8px}.plab{font-size:13.5px;line-height:1.25}.pval{font-size:14px;text-align:right;font-variant-numeric:tabular-nums}
/* roadmap */
.cols-road{display:grid;grid-template-columns:1fr 300px;gap:28px}
.road{font-size:13.5px}.rrow{display:grid;grid-template-columns:430px minmax(0,1fr) 92px;gap:10px;align-items:center;
margin:0 0 3px}.rlab{line-height:1.2}.rval{font-size:12.5px;color:var(--muted)}
.rgroup{margin:8px 0 3px;font-size:13.5px;color:var(--muted)}.rgroup b{color:var(--fg)}
.raxis{margin-bottom:0}.rticks{position:relative;height:16px;font-size:11.5px;color:var(--muted)}
.rticks span{position:absolute;transform:translateX(-50%)}
svg.rbar{display:block;overflow:visible}svg.rbar .grid{stroke:var(--grid);stroke-width:1}
.tot{list-style:none;padding:0}.tot li{margin:0 0 4px}
/* flow */
.flow{display:grid;grid-template-columns:1fr 32px 1.25fr 32px 1.5fr;align-items:center;gap:8px;margin-bottom:18px}
.fbox{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;font-size:15px}
.farrow{text-align:center;font-size:24px;color:var(--muted)}
.fout{display:grid;gap:6px}.fout div{background:var(--card);border:1px solid var(--line);border-radius:8px;
padding:6px 12px;font-size:14.5px}
.warnbox{background:#fbf0e0;border:1px solid #e9c99a;border-radius:8px;padding:8px 12px;font-size:14.5px}
.checks li{margin-bottom:9px}
.flow.soft{grid-template-columns:1fr 28px 1.15fr 28px 1.3fr 28px 1.5fr;margin:6px 0 34px}
.flow.soft .fbox{font-size:18px;padding:14px 16px}.flow.soft .fout{gap:10px}.flow.soft .fout div{font-size:17px;padding:10px 14px}
.soft-cols h3{font-size:21px}.soft-cols p{font-size:18.5px}
.wb .t td{font-size:14px;padding:4px 8px}
.qs{font-size:17px}.qs li{margin-bottom:11px}.lead2{color:var(--muted);font-size:16px}
.links{list-style:none;padding:0;font-size:16.5px}.links li{display:grid;grid-template-columns:400px 1fr;gap:16px;
padding:7px 0;border-bottom:1px solid var(--line)}.links a{overflow-wrap:anywhere}
code{font-size:.92em;background:var(--chip);padding:0 4px;border-radius:4px}
/* cover */
.s-cover{background:linear-gradient(180deg,var(--paper) 0,var(--paper) 70%,#f0f3f8 100%)}
.cover{margin-top:70px;max-width:1040px}.cover .kick{font-size:18px;font-weight:650;color:var(--accent);
letter-spacing:.03em;text-transform:uppercase;margin-bottom:16px}
.cover h1{font-size:44px;line-height:1.12;margin:0 0 22px;letter-spacing:-.015em}
.cover .lead{font-size:21px;color:var(--fg);max-width:960px}.cover .meta{font-size:17px;color:var(--muted);margin-top:34px}
.cover .caveat{font-size:15px;color:var(--muted);border-top:1px solid var(--line);padding-top:10px;margin-top:20px;max-width:860px}
/* v2: pilastri, prodotti, attori, roadmap */
.pillars{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:22px}
.pillar{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:22px;min-height:300px;display:flex;flex-direction:column}
.pillar .pk{font-size:30px;font-weight:700;color:var(--accent)}.pillar h3{font-size:21px;margin:4px 0}
.pillar .pn{font-size:15px;color:var(--muted);margin-bottom:10px}.pillar p{font-size:18px;flex:1}
.pst{align-self:flex-start;border-radius:999px;padding:2px 11px;font-size:13px;font-weight:600;background:var(--chip);color:var(--muted)}
.pst.on{background:#e6f2ea;color:#0f5f30}
.tiles.big{grid-template-columns:1fr 1fr;gap:20px;margin-bottom:26px}.tiles.big .tile{padding:18px 22px}.tiles.big .n{font-size:56px}.tiles.big .l{font-size:21px}
.tiles.big .d{font-size:16px}
.lead2{font-size:20px;color:var(--fg)}
.outs{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.out{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:22px 24px 16px 70px;position:relative}
.out .oi{position:absolute;left:18px;top:16px;width:34px;height:34px;border-radius:50%;background:var(--accent);color:#fff;
font-weight:700;display:flex;align-items:center;justify-content:center}.out h3{font-size:22px}.out p{font-size:18.5px}
.actors{display:grid;grid-template-columns:1fr 36px 1.2fr 36px 1.4fr;gap:10px;align-items:center;margin:10px 0 26px}
.act{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px 22px;font-size:18px}.act h3{font-size:21px}
.act.ti{border:2px solid var(--accent)}.act.tgt{display:grid;gap:8px;background:none;border:none;padding:0}
.act.tgt div{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;font-size:17.5px}
.arr{text-align:center;font-size:28px;color:var(--muted)}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:10px}
.step{background:var(--card);border:1px solid var(--line);border-top:5px solid var(--g);border-radius:10px;padding:20px 20px;min-height:330px}
.step.on{border-top-color:var(--accent)}.step.fut{border-style:dashed;border-top-style:solid}
.step .sk{font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);margin-bottom:6px}
.step h3{font-size:22px}.step p{font-size:18px}
/* deck mode */
html.deck,html.deck body{height:100%;overflow:hidden}
html.deck .slide{position:absolute;left:50%;top:50%;transform-origin:center center;display:none;
box-shadow:0 6px 30px rgba(0,0,0,.12)}
html.deck .slide.on{display:flex}
#nav{position:fixed;right:10px;top:8px;display:flex;gap:6px;align-items:center;font-size:13px;color:var(--muted);
z-index:5;opacity:.35;transition:opacity .2s}#nav:hover,#nav:focus-within{opacity:1}#nav button{font:inherit;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;
min-width:40px;min-height:36px;cursor:pointer}#nav button:focus-visible{outline:2px solid var(--accent)}
html:not(.deck) #nav{display:none}
#tip{position:fixed;pointer-events:none;background:var(--card);color:var(--fg);border:1px solid var(--line);
border-radius:8px;padding:6px 9px;font-size:13px;box-shadow:0 4px 18px rgba(0,0,0,.18);max-width:320px;z-index:9}
#tip[hidden]{display:none}
/* stacked mode (narrow screens) */
@media (max-width:820px),(orientation:portrait) and (max-width:1100px){
 body{font-size:15px}
 .slide{width:auto;height:auto;margin:0 0 14px;padding:22px 16px 12px;overflow:visible}
 .slide>h2{font-size:22px}.slide .body{font-size:15px}
 .slide .foot{position:static;margin-top:16px;flex-direction:column;gap:2px;font-size:11.5px}
 .pillars,.outs,.steps,.tiles.big,.actors{grid-template-columns:1fr}.arr{transform:rotate(90deg)}
 .cols2,.cols-funnel,.cols-road,.res,.cols2.tight{grid-template-columns:1fr;gap:16px}
 .tiles{grid-template-columns:1fr 1fr}.tile .n{font-size:26px}
 .frow{grid-template-columns:118px minmax(0,1fr);gap:4px 10px}.flab{font-size:13px}.fval{grid-column:2;font-size:12.5px;margin-top:-4px}
 .frow.active .fact{grid-column:2}
 .prow{grid-template-columns:1fr 64px;gap:2px 8px}.prow svg{grid-column:1/-1;grid-row:2}.plab{font-size:13px}
 .rrow{grid-template-columns:minmax(0,1fr) 80px;gap:2px 8px}.rrow svg{grid-column:1/-1;grid-row:2}.rlab{font-size:13px}
 .raxis{display:none}
 .flow,.flow.soft{grid-template-columns:1fr}.farrow{transform:rotate(90deg);height:20px}
 .t{display:block;overflow-x:auto}.t.blocks{table-layout:auto}.t.blocks td,.t.blocks th{min-width:120px}
 .links li{grid-template-columns:1fr;gap:0}
 .states{grid-template-columns:120px 1fr}
 .cover{margin-top:10px}.cover h1{font-size:28px}.cover .lead{font-size:17px}
 .hero .hn b{font-size:28px}
}
@media (max-width:420px){.tiles{grid-template-columns:1fr}}
@page{size:1280px 720px;margin:0}
@media print{html,body{background:var(--paper)}#nav,#tip{display:none!important}
 .slide{display:flex!important;position:relative!important;left:auto!important;top:auto!important;transform:none!important;
 box-shadow:none!important;break-after:page;page-break-after:always;margin:0!important}
 html.deck,html.deck body{height:auto;overflow:visible}}
"""

JS = """
(function(){
var root=document.documentElement,S=[].slice.call(document.querySelectorAll('.slide')),i=0,N=S.length;
var mq=window.matchMedia('(max-width:820px),(orientation:portrait) and (max-width:1100px)');
var cnt=document.getElementById('cnt');
function fit(){if(!root.classList.contains('deck'))return;var s=Math.min(window.innerWidth/%(W)d,(window.innerHeight)/%(H)d);
S.forEach(function(x){x.style.transform='translate(-50%%,-50%%) scale('+s+')';});}
function show(k){i=Math.max(0,Math.min(N-1,k));S.forEach(function(x,j){x.classList.toggle('on',j===i);});
cnt.textContent=(i+1)+' / '+N;if(location.hash!=='#'+(i+1))history.replaceState(null,'','#'+(i+1));}
function mode(){var deck=!mq.matches&&!window.matchMedia('print').matches;root.classList.toggle('deck',deck);
S.forEach(function(x){x.style.transform='';});if(deck){fit();show(i);}}
var h=parseInt((location.hash||'#1').slice(1),10);if(h>0)i=h-1;
mode();if(mq.addEventListener)mq.addEventListener('change',mode);else mq.addListener(mode);
window.addEventListener('resize',fit);
window.addEventListener('beforeprint',function(){root.classList.remove('deck');S.forEach(function(x){x.style.transform='';});});
window.addEventListener('afterprint',mode);
document.addEventListener('keydown',function(ev){if(!root.classList.contains('deck'))return;
var k=ev.key;if(k==='ArrowRight'||k==='PageDown'||k===' '||k==='ArrowDown'){show(i+1);ev.preventDefault();}
else if(k==='ArrowLeft'||k==='PageUp'||k==='ArrowUp'){show(i-1);ev.preventDefault();}
else if(k==='Home'){show(0);ev.preventDefault();}else if(k==='End'){show(N-1);ev.preventDefault();}});
document.getElementById('prev').onclick=function(){show(i-1);};document.getElementById('next').onclick=function(){show(i+1);};
var x0=null,y0=null;document.addEventListener('touchstart',function(ev){x0=ev.touches[0].clientX;y0=ev.touches[0].clientY;},{passive:true});
document.addEventListener('touchend',function(ev){if(x0===null||!root.classList.contains('deck'))return;
var dx=ev.changedTouches[0].clientX-x0,dy=ev.changedTouches[0].clientY-y0;if(Math.abs(dx)>50&&Math.abs(dx)>Math.abs(dy))show(i+(dx<0?1:-1));x0=null;});
window.addEventListener('hashchange',function(){var k=parseInt(location.hash.slice(1),10);if(k>0&&k-1!==i)show(k-1);});
var t=document.getElementById('tip');function tip(ev){var el=ev.currentTarget;t.textContent=el.getAttribute('data-tip');t.hidden=false;
var r=el.getBoundingClientRect(),x=(ev.clientX||r.left+r.width/2)+12,y=(ev.clientY||r.top)+14;
x=Math.min(x,window.innerWidth-t.offsetWidth-8);t.style.left=x+'px';t.style.top=y+'px';}
function untip(){t.hidden=true;}
document.querySelectorAll('[data-tip]').forEach(function(el){el.addEventListener('pointermove',tip);el.addEventListener('focus',tip);
el.addEventListener('pointerleave',untip);el.addEventListener('blur',untip);});
})();
""" % {"W": W, "H": H}


def render(n: dict) -> str:
    S = slides(n)
    N = len(S)
    parts = []
    for k, s in enumerate(S, 1):
        title = f"<h2>{e(s['title'])}</h2>" if s["title"] else ""
        src = f'<span class="src">Fonti: {e(s["source"])}</span>' if s["source"] else '<span class="src"></span>'
        parts.append(f'<section class="slide {s["cls"]}" id="s{k}" aria-label="Slide {k} di {N}">{title}'
                     f'<div class="body">{s["body"]}</div><div class="foot">{src}'
                     f'<span>Transparency Monitor · {k} / {N}</span></div></section>')
    desc = ("Transparency Monitor: vigilanza automatizzata sulla trasparenza della PA su quattro pilastri "
            "(Amministrazione trasparente, PVL, accesso civico, whistleblowing).")
    return f"""<!doctype html><html lang="it" class="deck"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">
<meta name="description" content="{e(desc)}">
<title>Transparency Monitor — presentazione</title><style>{CSS}</style></head><body>
{''.join(parts)}
<div id="nav"><button id="prev" aria-label="Slide precedente">←</button><span id="cnt">1 / {N}</span>
<button id="next" aria-label="Slide successiva">→</button></div><div id="tip" hidden></div>
<script>{JS}</script></body></html>"""


def write_pdf(html_path: Path, pdf_path: Path) -> int:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": W, "height": H})
        pg.goto(html_path.as_uri())
        pg.emulate_media(media="print")
        pg.evaluate("document.documentElement.classList.remove('deck')")
        pg.pdf(path=str(pdf_path), width=f"{W}px", height=f"{H}px", print_background=True,
               margin={"top": "0", "right": "0", "bottom": "0", "left": "0"}, prefer_css_page_size=True)
        n = pg.evaluate("document.querySelectorAll('.slide').length")
        br.close()
    return n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--no-pdf", action="store_true")
    a = ap.parse_args(argv)
    n = load_numbers()
    a.out.mkdir(parents=True, exist_ok=True)
    page = render(n)
    p = a.out / "index.html"
    p.write_text(page, encoding="utf-8")
    (a.out / "numbers.json").write_text(json.dumps(n, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{p} ({len(page):,} byte, sha256 {hashlib.sha256(page.encode()).hexdigest()[:12]})")
    if not a.no_pdf:
        pdf = a.out / "presentazione.pdf"
        k = write_pdf(p, pdf)
        print(f"{pdf} ({k} slide)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
