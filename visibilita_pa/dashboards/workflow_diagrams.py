"""Workflow visuali del Monitor (T-008, Fabio 14/12/2026: «workflow visuali che spiegano come funziona ovunque»).

Ogni flusso è una colonna di passi dall'alto in basso (si legge anche sul telefono). Ogni passo ha:
- l'origine da cui parte la richiesta (server, casa, browser reale, LLM, offline);
- le uscite laterali, cioè gli esiti che lasciano il flusso con il loro colore.

Stesso stile dei diagrammi delle violazioni: SVG autonomo a colori fissi su fondo chiaro, che va bene anche per le
slide e si scarica come `diagrammi/flusso-<id>.svg`. I lavori del registro `pipeline/jobs.json` rimandano al loro
flusso con il campo `workflow` (test `tests/test_workflow_diagrams.py`).
"""
from __future__ import annotations

from html import escape

INK, MUTED, LINE = "#1a1a1a", "#5d7083", "#c5c7c9"
OK, KO, WARN, INFO = "#008055", "#cc334d", "#a66300", "#0066cc"
NODE_BG = "#f5f7fa"
FONT = "'Titillium Web', 'Segoe UI', Helvetica, Arial, sans-serif"
W = 760
ORIGIN = {"server": ("server", "#0066cc"), "casa": ("linea di casa", "#008055"), "browser": ("browser reale", "#6f42c1"),
          "llm": ("LLM", "#a66300"), "offline": ("offline", "#5d7083"), "umano": ("persona", "#17324d")}
TONE = {"ok": OK, "ko": KO, "warn": WARN, "info": INFO, "muted": MUTED}

# passo: (titolo, dettaglio, origine, [(tono, uscita)]); il passo successivo è sempre «il resto prosegue»
FLOWS: dict[str, dict] = {
    "overview": {
        "title": "Il Monitor in sette passi",
        "lead": "Dal perimetro degli enti alla pubblicazione: ogni esito passa da più origini e più giorni prima di "
                "diventare una violazione.",
        "steps": [
            ("Perimetro", "IndicePA, stazioni appaltanti ANAC, enti fuori IndicePA con sito confermato", "offline",
             [("muted", "ente senza sito: sito chiesto alle LLM, vale solo se validato")]),
            ("Misure dal server", "Amministrazione trasparente, link della PVL, accesso civico; 5 s tra due "
                                  "richieste allo stesso host, niente CAPTCHA né login", "server", []),
            ("Ricontrolli in giorni diversi", "un KO conta solo se si ripete: PVL in 3 giorni, sezioni AT "
                                              "rimisurate", "server", [("ok", "torna OK: nessun esito negativo")]),
            ("Controprove da altre origini", "linea di casa, browser reale, scala dei client", "casa",
             [("warn", "passa solo da casa: bloccato ai datacenter")]),
            ("Conferma dei negativi", "menu aperti, link letti in JavaScript, screenshot e OCR, ricerca con più "
                                      "LLM", "browser", [("info", "trovato qui: bug del software con ticket")]),
            ("Classificazione", "violazione con classe, norma e diagramma; provvisoria finché la conferma non "
                                "chiude", "offline", [("ko", "violazione confermata")]),
            ("Pubblicazione", "sito, dati scaricabili, snapshot settimanale con le prove per rifare tutto "
                              "altrove", "offline", []),
        ],
    },
    "at": {
        "title": "Amministrazione trasparente: trovare, misurare, confermare",
        "lead": "La sezione si cerca partendo dalla home, come farebbe una persona, con strumenti via via più "
                "pesanti. Solo quello che resta non trovato dopo tutti i gradini diventa un negativo.",
        "steps": [
            ("L0 · pagina statica", "la home senza JavaScript: link e testo «Amministrazione trasparente»",
             "server", [("ok", "trovata: alla mappa")]),
            ("L1 · indirizzi noti", "ancora senza JavaScript, con i percorsi tipici delle piattaforme dei gestori",
             "server", [("ok", "trovata: alla mappa")]),
            ("L2-L3 · browser headless e interazione", "la home con JavaScript, poi menu aperti e banner dei "
                                                        "cookie chiusi come farebbe una persona", "server",
             [("ok", "trovata: alla mappa"), ("warn", "esiste ma la home non la collega")]),
            ("L4 · Chrome desktop", "Chrome vero, per i siti che respingono i client automatici", "browser",
             [("warn", "solo il browser passa: respinta ai client automatici")]),
            ("L5 · linea di casa", "di notte, per gli enti che respingono il server", "casa",
             [("warn", "solo da casa: bloccata ai datacenter")]),
            ("Mappa della sezione", "raggiungibilità, robots.txt e noindex, struttura delle sotto-sezioni, TLS",
             "server", [("ko", "non indicizzabile, non strutturata, TLS non valido")]),
            ("Ricontrollo e scala dei client", "rimisura in giorni diversi; quale client passa", "server",
             [("ok", "esito non confermato: resta provvisorio")]),
            ("Conferma dei negativi", "tutti i menu, tutti i link in JavaScript, screenshot a pagina intera con "
                                      "OCR, poi più LLM", "llm", [("info", "trovata qui: bug del software")]),
            ("Esito", "sezione assente dalla home, o presente con le sue violazioni", "offline",
             [("ko", "violazione AT con diagramma")]),
        ],
    },
    "pvl": {
        "title": "Pubblicità a valore legale: i link dei documenti di gara",
        "lead": "Ogni avviso nella PVL deve portare a documenti di gara accessibili. Un link si dà per rotto solo "
                "dopo tre giorni diversi e la controprova da una linea di casa.",
        "steps": [
            ("Link dall'avviso", "il collegamento ai documenti di gara scritto nella PVL, per CIG", "offline",
             [("ko", "link scritto male: host sbagliato, indirizzo interno")]),
            ("Livello 1 · prima misura", "il link si apre e risponde?", "server", [("ok", "OK: link funzionante")]),
            ("Seconde misure", "lo stesso link in giorni diversi: il KO deve ripetersi tre volte", "server",
             [("ok", "torna OK: errore passeggero")]),
            ("Controprova da casa", "la stessa richiesta da una linea residenziale, sei connessioni al massimo",
             "casa", [("warn", "passa da casa: bloccato ai datacenter"),
                      ("ko", "fallisce anche da casa: documenti non accessibili")]),
            ("Livello 3 · campione", "i documenti di gara sono indicizzabili dai motori di ricerca?", "server",
             [("ko", "non indicizzabili")]),
            ("Esito", "violazione PVL con il suo tipo esplicito, per ente e stazione appaltante", "offline", []),
        ],
    },
    "foia": {
        "title": "Accesso civico: la pagina e i suoi contenuti",
        "lead": "Per ogni ente si cerca la pagina dell'accesso civico nella sezione Amministrazione trasparente e "
                "se ne controllano i contenuti obbligatori.",
        "steps": [
            ("Partenza dalla sezione AT", "la sezione trovata dall'imbuto AT, con le sue ricette di navigazione",
             "offline", [("muted", "sezione non trovata: si misura dopo")]),
            ("Pagina dell'accesso civico", "ricerca della sotto-sezione «Altri contenuti - Accesso civico»",
             "server", [("ko", "pagina assente")]),
            ("Contenuti", "ufficio competente, recapiti, registro degli accessi", "server",
             [("ko", "ufficio o recapiti mancanti"), ("warn", "registro assente o vecchio")]),
            ("Esito", "classe FOIA con norma e diagramma; nessuna PEC né comunicazione agli enti", "offline", []),
        ],
    },
    "release": {
        "title": "Pubblicazione, rilascio e replica",
        "lead": "Tutto quello che il Monitor misura esce pubblico e si può rifare altrove dagli stessi dati.",
        "steps": [
            ("Dati del Monitor", "build/real/run.json, dalle misure in lavoro/", "offline", []),
            ("Sito", "pagine per pilastro, ente, violazione; lavori in corso ogni 5 minuti", "offline", []),
            ("Rilascio dei dati", "export dei run con provenienza per riga e sha256", "offline", []),
            ("Snapshot settimanale", "ogni domenica, prove comprese; l'IP di casa è l'unica cosa tolta", "offline",
             [("info", "replica.sh scarica, verifica e ricompone tutto")]),
        ],
    },
}


def _wrap(text: str, width: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def svg(fid: str) -> str:
    f = FLOWS[fid]
    nx, nw, bx, bw = 24, 452, 500, 240
    parts, y = [], 16
    parts.append(f'<text x="{nx}" y="{y + 14}" font-size="17" font-weight="700" fill="{INK}">'
                 f'{escape(f["title"])}</text>')
    y += 34
    n = len(f["steps"])
    for i, (title, detail, origin, exits) in enumerate(f["steps"], 1):
        dl = _wrap(detail, 62)
        exit_lines = [(tone, _wrap(t, 38)) for tone, t in exits]
        ex_h = sum(10 + 15 * len(ls) for _, ls in exit_lines) + 6 * max(0, len(exit_lines) - 1)
        h = max(46 + 16 * len(dl), ex_h + 8)
        lab, col = ORIGIN[origin]
        parts.append(f'<rect x="{nx}" y="{y}" width="{nw}" height="{h}" rx="10" fill="{NODE_BG}" stroke="{LINE}"/>')
        parts.append(f'<rect x="{nx}" y="{y}" width="6" height="{h}" rx="3" fill="{col}"/>')
        parts.append(f'<circle cx="{nx + 28}" cy="{y + 22}" r="13" fill="{col}"/>'
                     f'<text x="{nx + 28}" y="{y + 27}" font-size="13" font-weight="700" fill="#fff" '
                     f'text-anchor="middle">{i}</text>')
        parts.append(f'<text x="{nx + 50}" y="{y + 27}" font-size="15" font-weight="700" fill="{INK}">'
                     f'{escape(title)}</text>')
        tw = 9 + 6.4 * len(lab)
        parts.append(f'<rect x="{nx + nw - tw - 10}" y="{y + 10}" width="{tw:.0f}" height="20" rx="10" fill="#fff" '
                     f'stroke="{col}"/><text x="{nx + nw - 10 - tw / 2:.0f}" y="{y + 24}" font-size="11.5" '
                     f'fill="{col}" text-anchor="middle">{escape(lab)}</text>')
        for k, ln in enumerate(dl):
            parts.append(f'<text x="{nx + 50}" y="{y + 50 + 16 * k}" font-size="13" fill="{MUTED}">{escape(ln)}</text>')
        ey = y + max(4, (h - ex_h) // 2)
        for tone, ls in exit_lines:
            c = TONE[tone]
            eh = 10 + 15 * len(ls)
            parts.append(f'<path d="M{nx + nw} {ey + eh / 2:.0f} H{bx - 4}" stroke="{c}" stroke-width="2" '
                         f'marker-end="url(#ah-{fid}-{tone})"/>')
            parts.append(f'<rect x="{bx}" y="{ey}" width="{bw}" height="{eh}" rx="8" fill="#fff" stroke="{c}" '
                         f'stroke-width="1.5"/>')
            for k, ln in enumerate(ls):
                parts.append(f'<text x="{bx + 10}" y="{ey + 19 + 15 * k}" font-size="12.5" fill="{INK}">'
                             f'{escape(ln)}</text>')
            ey += eh + 6
        y += h
        if i < n:
            parts.append(f'<path d="M{nx + 28} {y} V{y + 22}" stroke="{MUTED}" stroke-width="2" '
                         f'marker-end="url(#ah-{fid}-muted)"/>')
            y += 28
    y += 26
    parts.append(f'<text x="{nx}" y="{y}" font-size="11.5" fill="{MUTED}">Il colore del passo è l\'origine della '
                 f'richiesta; a destra gli esiti che escono dal flusso. Transparency Monitor.</text>')
    markers = "".join(f'<marker id="ah-{fid}-{t}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                      f'orient="auto"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>' for t, c in TONE.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {y + 14}" role="img" '
            f'aria-label="{escape(f["title"])}" font-family="{FONT}" style="max-width:100%;height:auto;'
            f'background:#fff"><defs>{markers}</defs>{"".join(parts)}</svg>')


def text_alt(fid: str) -> str:
    """Lo stesso flusso come elenco, per chi non vede il diagramma (lettori di schermo, stampa senza immagini)."""
    f = FLOWS[fid]
    items = []
    for title, detail, origin, exits in f["steps"]:
        ex = "".join(f"<li>{escape(t)}</li>" for _, t in exits)
        items.append(f"<li><b>{escape(title)}</b> ({escape(ORIGIN[origin][0])}): {escape(detail)}"
                     + (f"<ul>{ex}</ul>" if ex else "") + "</li>")
    return f'<ol class="small">{"".join(items)}</ol>'


def figure(fid: str, base: str = "") -> str:
    f = FLOWS[fid]
    return (f'<figure class="tm-diagram" id="{fid}">{svg(fid)}<figcaption class="small muted">{escape(f["lead"])} '
            f'<a href="{base}diagrammi/flusso-{fid}.svg" download>Scarica il diagramma (SVG)</a>.'
            f'<details><summary>Il flusso in testo</summary>{text_alt(fid)}</details></figcaption></figure>')


def write_files(dest) -> None:
    from pathlib import Path
    d = Path(dest)
    d.mkdir(parents=True, exist_ok=True)
    for fid in FLOWS:
        (d / f"flusso-{fid}.svg").write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + svg(fid), encoding="utf-8")
