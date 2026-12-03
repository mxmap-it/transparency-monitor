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
  - docs/PERCORSI-PROBATORI.md §10                   fasi e impegno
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

# docs/PERCORSI-PROBATORI.md §10: fase, testo per chi non conosce il progetto, giorni min-max, nota
PHASES = [
    ("R10", "ora, priorità: ciclo continuo e percorsi probatori di AT e PVL", [
        ("F1", "Ingressi mancanti della ricerca della sezione AT (URL già noti, URL dichiarati ad ANAC)", 1, 2, ""),
        ("F2", "Registro unico di tentativi e rilievi", 4, 6, ""),
        ("F3", "Prove con valore peritale: archivio giornaliero, marca temporale, custodia, rigioco", 4, 6, ""),
        ("F4", "Documenti di gara costruiti da JavaScript: lettura con browser", 3, 4, ""),
        ("F5", "Modello linguistico sul residuo PVL, con citazioni e campione umano", 5, 7, "+ lavoro umano"),
        ("F6", "Agente di ultima istanza per le sezioni AT non trovate", 5, 8, ""),
        ("F7", "Pacchetto «perizia» scaricabile per rilievo", 2, 3, ""),
        ("F8", "Pulizia della pipeline per il ciclo continuo", 6, 10, ""),
        ("F9", "Ciclo continuo: rimisure, chiusure, notifiche preparate e spente", 4, 6, ""),
        ("F10", "Serie longitudinali e indicatori nel tempo", 4, 5, ""),
    ]),
    ("R11", "dopo: accesso civico e whistleblowing nello stesso quadro", [
        ("F11", "Accesso civico: dal pilota a un controllo con stati, prove e ciclo", 5, 8, ""),
        ("F12", "Whistleblowing: norme, pagina, canali, software, accessibilità, piano anticorruzione", 10, 15, ""),
    ]),
    ("R12", "ultima fase: lo stadio attivo", [
        ("F13", "Richiesta di accesso civico come sonda (innesto su una piattaforma esistente)", 4, 6, ""),
    ]),
]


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
    out.append(f'<div class="frow"><div class="flab">L5 · linea di casa</div>'
               f'{bar_svg(l5 / vmax, "pl", f"L5: {num(l5)} enti in coda, {num(l5done)} provati")}'
               f'<div class="fval"><b>{num(l5)}</b> in coda · di notte</div></div>')
    l6 = st.get("not_found_from_home", 0) + st.get("found_not_linked", 0)
    out.append(f'<div class="frow"><div class="flab">L6 · agente con modello</div>'
               f'{bar_svg(l6 / vmax, "pl", f"L6: {num(l6)} enti oggi non trovati o non collegati; in progettazione")}'
               f'<div class="fval"><b>{num(l6)}</b> enti · in progettazione</div></div>')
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


def roadmap_chart() -> str:
    """Impegno stimato per fase (giorni di lavoro, minimo-massimo) su un asse comune 0-15: barre di intervallo."""
    axis = 15
    out = ['<div class="road">']
    out.append('<div class="rrow raxis"><div></div><div class="rticks">' + "".join(
        f'<span style="left:{100 * t / axis:.2f}%">{t}</span>' for t in (0, 5, 10, 15)) +
        '</div><div class="rval">giorni</div></div>')
    for code, desc, phases in PHASES:
        out.append(f'<div class="rgroup"><b>{code}</b> · {e(desc)}</div>')
        for fc, text, lo, hi, note in phases:
            x0, x1 = 100 * lo / axis, 100 * hi / axis
            tip = f"{fc}: {text}; {lo}-{hi} giorni di lavoro {note}".strip()
            grid = "".join(f'<line x1="{100 * t / axis:.2f}%" x2="{100 * t / axis:.2f}%" y1="0" y2="14" class="grid"/>'
                           for t in (0, 5, 10, 15))
            out.append(f'<div class="rrow"><div class="rlab"><b>{fc}</b> {e(text)}</div>'
                       f'<svg class="rbar" width="100%" height="14" role="img" aria-label="{e(tip)}" data-tip="{e(tip)}"'
                       f' tabindex="0">{grid}<rect class="c1" x="{x0:.2f}%" y="2" width="{x1 - x0:.2f}%" height="10" rx="4"/>'
                       f'</svg><div class="rval">{lo}-{hi}{" " + e(note) if note else ""}</div></div>')
    out.append("</div>")
    return "".join(out)


# --- slide ----------------------------------------------------------------------------------------

def slides(n: dict) -> list[dict]:
    m, f, rc, cc, l1, l2, ex = (n["monitor"], n["funnel"], n["recheck"], n["countercheck"], n["pvl_l1"],
                                n["pvl_l2"], n["expand"])
    mon_day, gen_day = day(m["generated"]), day(n["generated"])
    at_s = m["at_status"]
    st = f["status"]
    f_done = sum(st.values())
    cc_v = cc["verdicts"]
    cc_total = sum(cc_v.values())
    S = []

    def add(title: str, body: str, source: str = "", kicker: str = "", cls: str = "") -> None:
        S.append({"title": title, "body": body, "source": source, "kicker": kicker, "cls": cls})

    # 1
    add("", f"""
<div class="cover">
<p class="kick">Transparency Monitor</p>
<h1>Misurare dall'esterno, senza chiedere nulla, quanto le pubbliche amministrazioni rispettano gli obblighi di
trasparenza</h1>
<p class="lead">Sezioni «Amministrazione trasparente» (d.lgs. 33/2013) e link ai documenti di gara nella Pubblicità a
valore legale (d.lgs. 36/2023): progetto, metodo, risultati e roadmap.</p>
<p class="meta">Presentazione per Transparency International Italia · testo e dati al {gen_day}</p>
<p class="caveat">Progetto indipendente. Stati e conteggi sono <b>proposti</b>: la validazione giuridica non è ancora
fatta. Ciò che non è misurato è ignoto, mai una violazione.</p>
</div>""", cls="s-cover")

    # 2
    add("Il problema: dati pubblici che non si trovano o non si aprono", """
<div class="cols2">
<div class="box"><h3>Sezioni «Amministrazione trasparente» nascoste o bloccate</h3>
<blockquote>Le amministrazioni «non possono disporre filtri e altre soluzioni tecniche atte ad impedire ai motori di
ricerca web di indicizzare ed effettuare ricerche all'interno della sezione».<cite>art. 9 c.1 d.lgs. 33/2013</cite></blockquote>
<ul><li><b>robots.txt</b> o <b>noindex</b> che escludono i motori di ricerca;</li>
<li>filtri anti-bot che respingono i programmi o interi <b>datacenter</b>, ma non il visitatore da casa;</li>
<li>sezione che esiste ma <b>non è collegata</b> dalla home.</li></ul></div>
<div class="box"><h3>Link ai documenti di gara mancanti o rotti</h3>
<blockquote>L'avviso contiene «il collegamento ipertestuale presso il quale i documenti di gara sono accessibili».
<cite>art. 88 c.1 d.lgs. 36/2023</cite></blockquote>
<ul><li><b>avviso</b> assente nella Piattaforma per la pubblicità legale (PVL) di ANAC;</li>
<li>avviso <b>senza link</b>, o link <b>irraggiungibile</b> (404, DNS, certificato, login);</li>
<li>link <b>scritto male</b>: refuso nel nome del sito, host interno, dominio .gov.it scaduto.</li></ul></div>
</div>
<div class="why"><b>Perché conta per l'integrità.</b> La trasparenza è uno strumento di prevenzione della corruzione
(l. 190/2012) perché rende possibile il controllo diffuso: giornalisti, ricercatori, cittadini, imprese concorrenti.
Un dato pubblicato ma invisibile ai motori o ai programmi non si trova e non si confronta; un bando senza documenti
raggiungibili non si verifica. Un ostacolo tecnico non è neutro, ma va dimostrato con la stessa cura di un'accusa.</div>
""", "Testi normativi archiviati nel progetto (art. 9 verificato su Normattiva il 3/11/2026).")

    # 3
    add("Che cosa misuriamo e su chi", f"""
<div class="tiles">
<div class="tile"><div class="n">{num(m['entities'])}</div><div class="l">enti nel perimetro del Monitor</div>
<div class="d">{num(m['perimeter_ipa'])} da IndicePA (riconciliazione del {day(m['perimeter_date'])}) + {num(m['autonomous'])}
enti autonomi assenti da IndicePA (musei autonomi, corpi, forze armate…)</div></div>
<div class="tile"><div class="n">{num(f['total'])}</div><div class="l">enti nella ricerca della sezione AT di dicembre</div>
<div class="d">quelli senza una sezione già misurata o senza un percorso dalla home; {num(f_done)} con un esito al {gen_day}</div></div>
<div class="tile"><div class="n">{num(l1['urls_chosen'])}</div><div class="l">link ai documenti di gara in misura</div>
<div class="d">dai CIG dal 2024 del mirror ANAC ({num(m['pvl_cigs'])} CIG del perimetro); {num(l1['measured'])} misurati al {day(l1['read_at'])}</div></div>
<div class="tile"><div class="n">{num(ex['included'])}</div><div class="l">organizzazioni che dovrebbero stare in IndicePA</div>
<div class="d">su {num(ex['organisations'])} stazioni appaltanti assenti da IndicePA (dati al {day(ex['generated'])}); oggi
non ancora nel perimetro del Monitor</div></div>
</div>
<div class="cols2 tight">
<div><h3>Amministrazione trasparente (AT) · unità: l'ente</h3><p>La sezione esiste, si raggiunge dalla home, è
indicizzabile dai motori e leggibile da un programma come da una persona.</p></div>
<div><h3>Pubblicità a valore legale (PVL) · unità: il CIG e il suo link</h3><p>L'avviso c'è, contiene il link, il
link si apre e porta alla procedura e ai suoi documenti.</p></div>
</div>
<p class="note">Gli uffici con codice fiscale proprio ({num(m['office_cfs'])} CF: comandi, questure, prefetture,
uffici giudiziari…) sono contati nell'ente da cui dipendono, secondo il dataset delle strutture di IndicePA.</p>
""", f"Monitor generato il {stamp(m['generated'])}; ricerca AT run full-2026-12 e PVL run 2026-12-pvl letti il "
         f"{stamp(n['generated'])}; indicepa-expand run {ex['run_id']}.")

    # 4
    add("L'imbuto: dal metodo più semplice al più costoso, ci si ferma al primo che trova", f"""
<div class="cols-funnel">
<div>{funnel_chart(n)}</div>
<div class="side">
<p>Ogni barra è il numero di enti <b>ancora da risolvere</b> quando entrano nel livello. Su {num(f_done)} enti con un
esito, {num(st.get('found_from_home', 0))} sezioni sono state trovate dalla home: {pct(f['found_at'].get('L0', 0), st.get('found_from_home', 1))}
già con la sola lettura del codice della pagina.</p>
<p><b>Livelli in grigio</b>: L5 ripete la prova da una connessione di casa, di notte; L6 è un agente con modello
linguistico, solo per chi resta negativo. Il modello non decide mai che una pagina è la sezione: la conferma resta
una regola scritta.</p>
<p><b>Mai</b>: risolvere CAPTCHA, fare login, fingersi Google o Bing. Client dichiarato, almeno 5 s tra due
richieste allo stesso sito.</p>
</div></div>""", f"Run full-2026-12 (metodo at-discovery-0.2), in corso: {num(f_done)} enti su {num(f['total'])} al "
         f"{stamp(n['generated'])}; {num(f['attempts_total'])} tentativi registrati.")

    # 5
    pilot = "3 su 7"
    add("Rigore: «non possiamo sbagliare»", f"""
<div class="cols2">
<div>
<h3>Due cifre, mai sommate</h3>
<dl class="states">
<dt><span class="pill ok">confermato</span></dt><dd>riprodotto secondo la regola scritta del suo tipo</dd>
<dt><span class="pill cand">candidato</span></dt><dd>misurato, ma la conferma non è ancora maturata</dd>
<dt><span class="pill nd">non decidibile</span></dt><dd>le regole non bastano: mai una violazione</dd>
<dt><span class="pill nd">non misurato</span></dt><dd>ignoto: mai una violazione</dd>
</dl>
<h3>Regole di conferma</h3>
<table class="t"><tr><th>esito</th><th>diventa «confermato» se</th></tr>
<tr><td>pagina che risponde (robots, noindex)</td><td>due misure concordi a distanza di almeno 60 minuti</td></tr>
<tr><td>errore di rete o del sito</td><td>KO in 3 giorni diversi dal server <b>e</b> KO anche da una linea di casa</td></tr>
<tr><td>blocco ai soli datacenter</td><td>respinto dal server, raggiungibile da casa</td></tr>
<tr><td>giudizio sul contenuto</td><td>precisione ≥ 95% su ≥ 200 casi verificati da persone; oggi nessuno è pubblicato</td></tr></table>
</div>
<div>
<h3>Chiunque può verificare</h3>
<p>Per ogni tipo di non conformità la pagina <a href="{SITE}site-real/verifica.html">Come verificare</a> dice
<b>che cosa aprire</b>, <b>che cosa guardare</b>, quale esito <b>conferma</b> e quale <b>smentisce</b>. Bastano un browser
e una connessione qualsiasi.</p>
<p class="ex">Esempio: link PVL irraggiungibile → si apre il link dal telefono o da casa, in due giorni diversi. Se si
apre, il blocco riguardava solo i datacenter o il problema è stato corretto, e il caso esce.</p>
<h3>Misuriamo anche i nostri errori</h3>
<p>Le sezioni «non trovate dalla home» oggi non sono violazioni: nel pilota i casi certi erano {pilot}. Diventeranno
rilievi solo dopo la linea di casa, l'agente e tre prove in almeno 7 giorni.</p>
</div></div>""", f"Scala di confidenza {m['confidence_version']}; metodo «non trovata dalla home»: decisione aperta (D7).")

    # 6
    total = m["entities"]
    parts = [("g", at_s.get("at_not_measured", 0), "non ancora misurata"),
             ("c1", at_s.get("at_compliant", 0), "in regola"),
             ("c2", at_s.get("at_not_indexable", 0), "non indicizzabile (candidato)"),
             ("c3", at_s.get("at_datacenter_blocked", 0), "bloccata ai soli datacenter (confermato)"),
             ("c4", at_s.get("at_browser_only", 0), "solo per browser (candidato)")]
    add("Risultati al " + mon_day, f"""
<div class="cols2 res">
<div>
<div class="hero"><div class="hl">Amministrazione trasparente · enti con sezione non in regola</div>
<div class="hn"><span><b>{num(m['at']['confirmed'])}</b> confermati</span><span><b>{num(m['at']['candidate'])}</b>
candidati</span></div><div class="hd">su {num(m['at_measured'])} enti con la sezione misurata</div></div>
<div class="hero"><div class="hl">PVL · CIG con violazione</div>
<div class="hn"><span><b>{num(m['pvl']['confirmed'])}</b> confermati</span><span><b>{num(m['pvl']['candidate'])}</b>
candidati</span></div><div class="hd">su {num(m['pvl_cigs'])} CIG dal 2024 del perimetro</div></div>
<h3>Stato delle sezioni AT dei {num(total)} enti</h3>
{segbar(parts, total)}
</div>
<div><h3>PVL, per tipo (CIG)</h3>{pvl_bars(n)}
<p class="note">C1-bis e C1: sui {num(m['c1']['raw'])} CIG senza avviso o senza link, {num(m['c1']['candidate'])} sono
candidati; gli altri sono esenti ({num(m['c1']['exempt_interpretation'])}), non decidibili
({num(m['c1']['not_decidable'])}) o un difetto di sistema ({num(m['c1']['system_defect'])}).</p></div>
</div>""", f"Monitor run 2026-11-review, generato il {stamp(m['generated'])}: mappa AT {span(m['at_map_dates'])}; PVL "
         f"livello 1 del {day(m['pvl_l1_date'])}; controprova da casa {span(m['countercheck_dates'])}; mirror ANAC "
         f"aggiornato al {day(m['mirror'].split()[-1])}.")

    # 7
    ev_shots = f["evidence"]["screenshots"]
    add("Prove con valore peritale: che cosa c'è e che cosa arriva", f"""
<table class="t ev"><tr><th>requisito di una perizia</th><th>oggi</th><th>in arrivo (roadmap R10)</th></tr>
<tr><td>che cosa è stato chiesto, quando, da dove</td><td>traccia di ogni richiesta (URL, redirect, client, stato);
linea di casa registrata solo come operatore di rete</td><td>catena delle richieste anche dai browser (HAR)</td></tr>
<tr><td>la risposta integra</td><td>corpo con impronta sha256; archivi WARC per il campione PVL; DOM e
{num(ev_shots)} screenshot della ricerca AT</td><td>archivio WARC giornaliero con indice, senza troncamenti</td></tr>
<tr><td>non alterata dopo</td><td>archivio a indirizzo di contenuto: {num(n['fixed']['evidence_blobs'])} file al
{day(n['fixed']['evidence_blobs_date'])}, 0 errori d'integrità</td><td>radice di Merkle giornaliera di prove e tentativi</td></tr>
<tr><td>l'ora, da una fonte terza</td><td>orologio del server sincronizzato (NTP)</td><td><b>marca temporale
RFC 3161</b> sulla radice del giorno (fornitore da scegliere: qualificato eIDAS o gratuito)</td></tr>
<tr><td>catena di custodia</td><td>permessi del server, git per il codice</td><td>registro append-only: chi, che
cosa, quando, perché</td></tr>
<tr><td>metodo ripetibile</td><td>metodo versionato, versione in ogni esito</td><td>commit del codice in ogni tentativo;
comando che <b>rigioca</b> una decisione dalle prove</td></tr></table>
<div class="pack"><b>Pacchetto «perizia», uno per rilievo confermato</b>: che cosa si contesta e con quale norma; tutti
i tentativi (percorso, livello, client, rete, ora, versione); prove WARC e screenshot; impronte SHA256; prova di
Merkle; marca temporale; estratto del metodo alla versione usata. Pensato per essere presentato all'ente o ad ANAC.</div>
""", f"docs/PERCORSI-PROBATORI.md §4.5 e §5.5; screenshot letti il {stamp(n['generated'])}. "
         "La pubblicazione dei pacchetti è una decisione aperta.")

    # 8
    tr = {(a, b): k for a, b, k in rc["transitions"]}
    to_ok = sum(k for (a, b), k in tr.items() if a != "at_compliant" and b == "at_compliant")
    from_ok = sum(k for (a, b), k in tr.items() if a == "at_compliant" and b != "at_compliant")
    days = sorted({d for d, _, _ in rc["days"]})
    add("Ciclo continuo e analisi nel tempo", f"""
<div class="cols2">
<div>
<h3>Rimisure decise dallo stato, non giri isolati</h3>
<table class="t"><tr><th>stato del rilievo</th><th>prossima misura</th></tr>
<tr><td>nuovo esito avverso sulla pagina</td><td>dopo 60 minuti, poi il giorno dopo</td></tr>
<tr><td>nuovo esito di rete</td><td>una al giorno per 3 giorni, poi da casa di notte</td></tr>
<tr><td>sezione non trovata</td><td>linea di casa, agente, nuova prova dopo 7 giorni</td></tr>
<tr><td>confermato</td><td>ogni 7 giorni: persiste o si chiude come corretto</td></tr>
<tr><td>in regola</td><td>ogni 30 giorni</td></tr>
<tr><td>non decidibile</td><td>solo con una nuova versione del metodo</td></tr></table>
<p class="note">Le notifiche agli enti sono progettate e <b>spente</b>: oggi nessuna comunicazione.</p>
</div>
<div>
<h3>Indicatori per ente, categoria, regione, piattaforma</h3>
<ul><li>tasso di miglioramento e di peggioramento;</li><li>tempo di correzione (mediana e 90° percentile);</li>
<li>persistenza a 30, 90, 180 giorni; ricadute;</li><li>errori nostri: rilievi smentiti, per percorso.</li></ul>
<p>Ogni numero porta la versione del metodo: quando una regola cambia, il ciclo precedente si ricalcola sulle prove
archiviate, così un cambio di metodo non sembra un miglioramento degli enti.</p>
<h3>Già oggi</h3>
<div class="tiles small">
<div class="tile"><div class="n">{num(rc['changed_from_first'])}</div><div class="l">sezioni AT con uno stato diverso da
novembre</div><div class="d">ricontrollo {day(days[0])}-{day(days[-1])}: {num(to_ok)} passate «in regola», {num(from_ok)} uscite
(misure, non ancora confermate)</div></div>
<div class="tile"><div class="n">{num(cc_v.get('recovered', 0))}</div><div class="l">link PVL tornati raggiungibili</div>
<div class="d">KO dal server, poi raggiungibili alla controprova (corretti o blocco intermittente)</div></div>
</div></div></div>""", f"Ricontrollo recheck-2026-12 (at-map-0.4) e controprova countercheck-2026-11 letti il "
         f"{stamp(n['generated'])}. Una sola serie mensile completa finora (novembre 2026).")

    # 9
    add("Quattro blocchi, un solo quadro", """
<table class="t blocks"><tr><th></th><th>Amministrazione trasparente</th><th>Link PVL ai documenti di gara</th>
<th>Accesso civico</th><th>Whistleblowing</th></tr>
<tr><td>stato</td><td>in produzione</td><td>in produzione (raggiungibilità); contenuto su campione</td><td>pilota su 200
enti</td><td>in progettazione</td></tr>
<tr><td>norma</td><td>d.lgs. 33/2013 art. 9 c.1</td><td>d.lgs. 36/2023 art. 88 c.1; artt. 27 e 85</td><td>d.lgs.
33/2013 art. 5; del. ANAC 1310/2016; l. 241/1990 art. 2 c.9-bis</td><td>d.lgs. 24/2023 artt. 4-5; del. ANAC 311/2023;
LG ANAC 1/2025; PIAO (d.l. 80/2021) <i>da verificare</i></td></tr>
<tr><td>unità</td><td>ente</td><td>CIG e link</td><td>ente</td><td>ente</td></tr>
<tr><td>non conformità</td><td>sezione non indicizzabile o bloccata ai datacenter</td><td>avviso o link assente; link
irraggiungibile o scritto male</td><td>ufficio e recapiti non pubblicati (il registro degli accessi è solo una
raccomandazione)</td><td>canale interno assente o inutilizzabile; informazioni o piano anticorruzione assenti</td></tr>
<tr><td>conferma</td><td>60 minuti, o 3 giorni + casa</td><td>3 giorni + casa</td><td>proposta: 2 letture a ≥ 7 giorni
+ campione umano</td><td>proposta: 2 letture a ≥ 7 giorni da 2 reti + soglia umana</td></tr>
<tr><td>prove</td><td>traccia, DOM, screenshot</td><td>traccia, WARC</td><td>pagina con sha256, moduli</td><td>pagina,
canale, policy e piano in WARC</td></tr></table>
<p class="note">Stessi livelli di ricerca, stesso ritmo delle richieste, stesse prove, stessi stati e stesse serie: un
blocco nuovo si aggiunge al quadro, non accanto. Le norme del whistleblowing vanno ancora verificate sulla fonte
primaria prima di diventare regole.</p>
""", "SPECIFICA §8; docs/PERCORSI-PROBATORI.md §9.")

    # 10
    add("Accesso civico come controllo di conformità (misura passiva)", """
<div class="cols2">
<div>
<h3>Che cosa si verifica, ente per ente</h3>
<p>Nella sezione AT, «Altri contenuti – Accesso civico»:</p>
<ul><li><b>ufficio competente, modalità e recapiti</b> per presentare la richiesta (d.lgs. 33/2013 art. 5 c.3;
del. ANAC 1310/2016, all. 1);</li>
<li><b>titolare del potere sostitutivo</b> in caso di ritardo o silenzio (l. 241/1990 art. 2 c.9-bis);</li>
<li><b>registro degli accessi</b>: raccomandazione (LG ANAC 1309/2016), indicatore, <b>mai</b> una violazione.</li></ul>
<h3>A che punto è</h3>
<p>Pilota su 200 enti (metodo foia-0.2.1): esiti sperimentali, non validati, <b>fuori dal Monitor</b>. Il giro pieno
riguarderebbe gli enti con la sezione AT viva, circa 7 ore di misura.</p>
</div>
<div>
<h3>Le difficoltà emerse dal pilota</h3>
<ul><li>pagine costruite da JavaScript e iframe: serve il livello con browser;</li>
<li>piattaforme condivise fra enti, recapiti solo nel piè di pagina;</li>
<li>nomi di persona nelle pagine: dati personali, da trattare con una regola esplicita.</li></ul>
<h3>Conferma proposta</h3>
<p>Due letture concordi a distanza di almeno 7 giorni; sottosezione cercata da due ingressi (radice della sezione e
«Altri contenuti»); campione verificato da persone prima di pubblicare.</p>
<p class="note">Distinto dallo <b>stadio attivo</b> (slide 13): qui si legge la pagina, non si invia nulla.</p>
</div></div>""", "Pilota in docs/FOIA-PILOT.md; norme in normativa/FOIA-ACCESSO-CIVICO.md; scelte aperte nella scheda D12.")

    # 11
    wb_rows = "".join(f"<tr><td>{e(a)}</td><td class=num>{num(b)}</td></tr>" for a, b in WB_BASELINE)
    add("Whistleblowing: che cosa verificheremo", f"""
<div class="cols2 wb">
<div>
<ul class="checks">
<li><b>Pagina dedicata</b> con le informazioni su canale, procedure e presupposti (d.lgs. 24/2023 art. 5).</li>
<li><b>Canale interno</b> utilizzabile e aperto anche a segnalanti esterni; canali censiti: piattaforma, email o PEC,
telefono, incontro; canale esterno ANAC indicato o no.</li>
<li><b>Software</b> della piattaforma, con versione dove si legge (es. GlobaLeaks).</li>
<li><b>Accessibilità d'uso</b>: nessun login da dipendente, anonimato, SPID/CIE richiesti o no; e
<b>accessibilità web</b> (WCAG/AgID), come indicatore.</li>
<li><b>Piano anticorruzione</b> pubblicato e coerente: sezione del PIAO o PTPCT, letta su una griglia di elementi del
PNA, con citazioni verificabili.</li></ul>
<p class="note">Mai una segnalazione di prova, mai un account. Norme da verificare sulla fonte primaria prima di
diventare regole.</p>
</div>
<div>
<h3>Base storica di giugno 2026</h3>
<p class="warnbox"><b>Metodo diverso, non confrontabile come tendenza.</b> Giro completo di un progetto precedente
(15-16/6/2026): altra ricerca, altro client, nessuna conferma, nessuna prova d'ora. È un riferimento, non il primo
punto di una nostra serie.</p>
<table class="t">{wb_rows}</table>
<p class="note">Registro pubblico WhistleblowingPA: {num(WB_REGISTRY)} enti, usato solo come controllo interno
finché la licenza non è chiara.</p>
</div></div>""", "docs/WHISTLEBLOWING-DEFINIZIONI.md (§9-10 requisiti, §12 fonti, §13 base storica).")

    # 12
    tot = {code: (sum(p[2] for p in ph), sum(p[3] for p in ph)) for code, _, ph in PHASES}
    add("Roadmap: prima la misura passiva, poi i nuovi blocchi, per ultimo lo stadio attivo", f"""
<div class="cols-road">
<div>{roadmap_chart()}</div>
<div class="side">
<p><b>Giorni di lavoro stimati</b>, non date. Fasi in parallelo dove possibile.</p>
<ul class="tot"><li><b>R10</b> · {tot['R10'][0]}-{tot['R10'][1]} giorni</li><li><b>R11</b> · {tot['R11'][0]}-{tot['R11'][1]}
giorni</li><li><b>R12</b> · {tot['R12'][0]}-{tot['R12'][1]} giorni per l'innesto</li></ul>
<p><b>Decisioni aperte</b> che condizionano i tempi: fornitore della marca temporale, modello e budget del passaggio
con modello linguistico, regola per le sezioni non trovate, perimetro dell'accessibilità, avvio dello stadio attivo.</p>
<p class="note">Il passaggio con modello sul residuo PVL è stimato in 100-300 $ per ciclo mensile; l'agente AT in
250-650 $ per giro (prezzi di listino al 3/12/2026).</p>
</div></div>""", "docs/PERCORSI-PROBATORI.md §10 (fasi F1-F13) e §5.3-5.4 (costi); ROADMAP R10-R12.")

    # 13
    add("Stadio attivo (R12): la richiesta di accesso civico come sonda", """
<div class="flow">
<div class="fbox">Rilievo <b>confermato</b> dopo tutti i livelli passivi, con il pacchetto «perizia» pronto</div>
<div class="farrow">→</div>
<div class="fbox">Richiesta di <b>accesso civico semplice</b> (art. 5 c.1 d.lgs. 33/2013) per i documenti mancanti;
risposta attesa entro 30 giorni (c.6)</div>
<div class="farrow">→</div>
<div class="fout">
<div><b>(a) c'era</b>: era un nostro falso negativo → corregge il metodo</div>
<div><b>(b) l'ente pubblica</b>: rilievo chiuso come corretto, con la data</div>
<div><b>(c) silenzio o rifiuto</b>: il rilievo resta, con una prova in più</div></div>
</div>
<div class="cols2">
<div><h3>Disegno della misura</h3>
<ul><li><b>Ondate randomizzate</b> (estrazione con seme dichiarato), stratificate per categoria e regione.</li>
<li>Gli enti delle ondate successive sono il <b>gruppo di controllo</b>: l'effetto della richiesta si separa dai
miglioramenti spontanei e dai cambi di metodo.</li>
<li>Prima ondata proposta: 100-200 enti, per stimare il nostro tasso di falsi negativi.</li></ul></div>
<div><h3>Etica e carico</h3>
<ul><li>Richiedente reale e dichiarato; una richiesta per ente e per ciclo; solo obblighi già scaduti.</li>
<li>Campagna pubblica: testo, criteri, ondate, esiti aggregati.</li>
<li>Risposte lette da regole e modello, riviste al 100% da persone.</li></ul>
<p class="warnbox"><b>Non implementata.</b> Nessun invio: oggi vale la regola «nessuna comunicazione agli enti».</p></div>
</div>""", "docs/PERCORSI-PROBATORI.md, Appendice; SPECIFICA §8; ROADMAP R12.")

    # 14
    add("Dati aperti e riproducibilità", f"""
<div class="cols2">
<div>
<h3>Tutto pubblico</h3>
<ul><li>Codice e metodo: <a href="{GH}">github.com/mxmap-it/transparency-monitor</a> (codice EUPL 1.2, dati
CC BY 4.0).</li>
<li><b>METODO</b> versionato con registro delle revisioni; la versione viaggia in ogni esito e in ogni export (oggi
{e(m['method_version'].split(' · ')[0])}, {e(m['confidence_version'])} e altre, una per prodotto).</li>
<li>Ogni run ha un manifesto con impronte sha256 e il commit del codice; i run pubblicati non si riscrivono.</li>
<li>Norme citate con copia archiviata e impronta; legenda [V] verificata, [R] da verificare.</li>
<li>Test di invarianza: un cambio di classificazione non dichiarato fa fallire i test.</li></ul>
</div>
<div>
<h3>Che cosa può fare un terzo</h3>
<ul><li>scaricare i casi per ente (CSV) e ricontrollarli a mano con «Come verificare»;</li>
<li>rieseguire un run con gli stessi ingressi e ottenere gli stessi file (stesse impronte);</li>
<li>leggere, per ogni non conformità, percorso, tentativi e regola di conferma nella pagina «Percorsi probatori»;</li>
<li>riusare l'elenco degli enti fuori IndicePA e l'IndicePA arricchito mensile.</li></ul>
<p class="note">Nessun nome di persona fisica viene aggiunto dai nostri dati; i dati di fonte pubblica sono
pubblicati come sono.</p>
</div></div>""", "README, METODO.md, LICENSE (EUPL 1.2), LICENSE-DATI (CC BY 4.0).")

    # 15
    add("Dove Transparency International Italia potrebbe contribuire: domande aperte", """
<p class="lead2">Spunti per la discussione, non proposte già decise: nessun impegno è dato per scontato.</p>
<ol class="qs">
<li><b>Priorità.</b> Quali obblighi e quali tipi di ente contano di più per la prevenzione della corruzione, dal punto
di vista di TI Italia?</li>
<li><b>Validazione.</b> Ha senso un campione di casi verificati da persone esterne al progetto, per la soglia del 95%
su almeno 200 casi?</li>
<li><b>Lettura giuridica.</b> Chi potrebbe esaminare gli stati proposti (avviso o link assente) e le norme ancora da
verificare?</li>
<li><b>Whistleblowing.</b> Quali criteri di accessibilità del canale contano davvero per chi segnala?</li>
<li><b>Accesso civico come sonda.</b> Esperienze di campagne di richieste: identità del richiedente, carico sugli
enti piccoli, tono.</li>
<li><b>Uso dei risultati.</b> Quando e come un rilievo confermato dovrebbe arrivare all'ente o ad ANAC?</li>
</ol>""")

    # 16
    links = [("Indice pubblico di tutte le pagine", f"{SITE}index.html"),
             ("Transparency Monitor: panoramica, enti, violazioni", f"{SITE}site-real/index.html"),
             ("Come verificare una non conformità", f"{SITE}site-real/verifica.html"),
             ("Percorsi probatori: imbuti, stati, prove", f"{SITE}percorsi/index.html"),
             ("Enti che dovrebbero stare in IndicePA", f"{SITE}indicepa-expand/index.html"),
             ("Codice, metodo e dati", GH),
             ("Questa presentazione (PDF)", f"{SITE}presentazione/presentazione.pdf")]
    lis = "".join(f'<li><span>{e(a)}</span><a href="{e(b)}">{e(b.replace("https://", ""))}</a></li>' for a, b in links)
    add("Link e contatti", f"""
<ul class="links">{lis}</ul>
<p>Domande, errori trovati, casi da ricontrollare: issue sul repository pubblico
(<a href="{GH}/issues">github.com/mxmap-it/transparency-monitor/issues</a>).</p>
<p class="note">Numeri di questa presentazione generati il {stamp(n['generated'])} da <code>tools/build_presentation.py</code>;
ognuno porta la sua data nella riga delle fonti. Le pagine pubbliche si aggiornano da sole e possono già mostrare
cifre più recenti.</p>""")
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
 .cols2,.cols-funnel,.cols-road,.res,.cols2.tight{grid-template-columns:1fr;gap:16px}
 .tiles{grid-template-columns:1fr 1fr}.tile .n{font-size:26px}
 .frow{grid-template-columns:118px minmax(0,1fr);gap:4px 10px}.flab{font-size:13px}.fval{grid-column:2;font-size:12.5px;margin-top:-4px}
 .frow.active .fact{grid-column:2}
 .prow{grid-template-columns:1fr 64px;gap:2px 8px}.prow svg{grid-column:1/-1;grid-row:2}.plab{font-size:13px}
 .rrow{grid-template-columns:minmax(0,1fr) 80px;gap:2px 8px}.rrow svg{grid-column:1/-1;grid-row:2}.rlab{font-size:13px}
 .raxis{display:none}
 .flow{grid-template-columns:1fr}.farrow{transform:rotate(90deg);height:20px}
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
    desc = ("Presentazione del Transparency Monitor: misura passiva della conformità della PA agli obblighi di "
            "trasparenza (Amministrazione trasparente, PVL), metodo, risultati e roadmap.")
    return f"""<!doctype html><html lang="it" class="deck"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">
<meta name="robots" content="noindex"><meta name="description" content="{e(desc)}">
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
