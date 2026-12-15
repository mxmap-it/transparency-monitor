"""Spiegazione grafica di ogni classe di violazione (regola di progetto di Fabio, 9/12/2026).

Per ogni classe: un diagramma che mostra, tecnicamente, perché il presupposto della violazione normativa si verifica
(chi chiede la pagina, dove si rompe la catena, che cosa resta fuori) e la fascia «obbligo → che cosa accade qui».
Le stesse immagini servono per le slide: ogni diagramma è un SVG autonomo (colori fissi su fondo chiaro, nessuna
dipendenza dal foglio di stile del sito) che la pagina incorpora e che si esporta anche come file
(`diagrammi/<codice>.svg`).

Una nuova classe di violazione non entra nel Monitor senza il suo diagramma (test `test_violation_diagrams`).
Le citazioni fra «» sono testuali e verificate (METODO «Base normativa», SPECIFICA tabella C1-C9 [V]); il resto è sintesi.
"""
from __future__ import annotations

from html import escape

# palette fissa (Bootstrap Italia, fondo chiaro): funziona uguale nel sito, nei PDF e nelle slide
INK, MUTED, LINE, ACCENT = "#1a1a1a", "#5d7083", "#c5c7c9", "#0066cc"
OK, KO, WARN = "#008055", "#cc334d", "#a66300"
NODE_BG, OBL_BG, OBL_LINE, FIND_BG, FIND_LINE = "#f5f7fa", "#eef5fc", "#0066cc", "#fdf0f2", "#cc334d"
FONT = "'Titillium Web', 'Segoe UI', Helvetica, Arial, sans-serif"
W = 760

ART9 = ("Art. 9 c.1 d.lgs. 33/2013: le amministrazioni «non possono disporre filtri e altre soluzioni tecniche atte ad "
        "impedire ai motori di ricerca web di indicizzare ed effettuare ricerche all'interno della sezione»")
ART9_HOME = ("Art. 9 c.1 d.lgs. 33/2013: nella home page dei siti istituzionali è collocata la sezione «Amministrazione "
             "trasparente», organizzata in sotto-sezioni secondo l'all. A (sintesi)")
ART27 = ("Art. 27 c.3 d.lgs. 36/2023: la documentazione dev'essere «costantemente accessibile attraverso il "
         "collegamento» indicato nell'avviso")
ART88 = ("Art. 88 c.1 d.lgs. 36/2023: l'avviso riporta «il collegamento ipertestuale presso il quale i documenti di gara "
         "sono accessibili»; art. 85 c.4: accessibili fino all'esecuzione del contratto (sintesi)")

# Ogni specifica: righe (attori e passaggi da sinistra a destra), fascia normativa, didascalia.
# nodo = (titolo, sottotitolo); passo = (esito «ok»|«ko»|«warn», etichetta sopra la freccia)
SPECS: dict[str, dict] = {
    "at_not_indexable": {
        "title": "Sezione AT non indicizzabile",
        "rows": [
            {"label": "motore di ricerca", "nodes": [("Crawler", "Googlebot, Bingbot…"), ("robots.txt / noindex",
                                                                                         "del sito dell'ente"),
                                                     ("Indice del motore", "sezione assente")],
             "steps": [("ok", "chiede la sezione"), ("ko", "«Disallow» o noindex")]},
            {"label": "cittadino", "nodes": [("Ricerca web", "«amministrazione trasparente» + ente"),
                                             ("Risultati", "nessun link alla sezione")],
             "steps": [("ko", "non la trova")]},
        ],
        "obligation": ART9,
        "finding": "Il robots.txt o il meta/header noindex sono istruzioni tecniche che dicono ai motori di non "
                   "indicizzare la sezione: è esattamente la «soluzione tecnica» vietata. Basta un motore bloccato.",
    },
    "at_browser_only": {
        "title": "Sezione AT respinta ai client automatici",
        "rows": [
            {"label": "client automatico", "nodes": [("Crawler o bot", "dichiarato, headless"),
                                                     ("WAF / challenge", "firewall applicativo"),
                                                     ("Sezione AT", "non letta")],
             "steps": [("ok", "richiesta"), ("ko", "403 o verifica «sei umano?»")]},
            {"label": "browser con persona", "nodes": [("Chrome reale", "con JavaScript"), ("WAF / challenge", ""),
                                                       ("Sezione AT", "visibile")],
             "steps": [("ok", "richiesta"), ("ok", "verifica superata")]},
        ],
        "obligation": ART9,
        "finding": "I motori sono client automatici: un firewall che li respinge e lascia passare solo il browser "
                   "impedisce di indicizzare la sezione, anche se una persona la vede.",
    },
    "at_datacenter_blocked": {
        "title": "Sezione AT bloccata ai datacenter",
        "rows": [
            {"label": "dal datacenter", "nodes": [("Server di misura", "IP di datacenter, come i motori"),
                                                  ("Sito dell'ente", "filtro per indirizzo IP"),
                                                  ("Sezione AT", "non raggiungibile")],
             "steps": [("ok", "stessa richiesta"), ("ko", "403, timeout, connessione chiusa")]},
            {"label": "da casa (controprova)", "nodes": [("Linea domestica", "IP residenziale"),
                                                         ("Sito dell'ente", ""), ("Sezione AT", "risponde 200")],
             "steps": [("ok", "stessa richiesta"), ("ok", "passa")]},
        ],
        "obligation": ART9,
        "finding": "La stessa richiesta passa da casa e viene respinta dal datacenter: il blocco è sull'origine. I "
                   "crawler dei motori e delle IA lavorano dai datacenter, quindi la sezione resta fuori dagli indici.",
    },
    "at_unstructured": {
        "title": "Pagina AT senza la struttura obbligatoria",
        "rows": [
            {"label": "dalla home", "nodes": [("Home dell'ente", "link «Amministrazione trasparente»"),
                                              ("Pagina con quel titolo", "solo un elenco di documenti"),
                                              ("Sotto-sezioni all. A", "mancano (< 3 di primo livello)")],
             "steps": [("ok", "il link c'è"), ("ko", "struttura assente")]},
        ],
        "obligation": ART9_HOME,
        "finding": "Il nome c'è, la sezione no: senza le sotto-sezioni di primo livello (Disposizioni generali, "
                   "Organizzazione, Bandi di gara e contratti…) i dati obbligatori non sono dove la norma li colloca.",
    },
    "at_tls_invalid": {
        "title": "Sezione AT con certificato TLS non valido",
        "rows": [
            {"label": "browser", "nodes": [("Chrome reale", "verifica il certificato"),
                                           ("Avviso di sicurezza", "«La connessione non è privata»"),
                                           ("Sezione AT", "solo se si accetta il rischio")],
             "steps": [("warn", "certificato scaduto, altrui o autofirmato"), ("warn", "clic su «Procedi»")]},
            {"label": "client che verifica il certificato", "nodes": [("Client automatico", "curl, crawler, app"),
                                                                       ("Connessione rifiutata", "TLS non verificato")],
             "steps": [("ko", "handshake fallito")]},
        ],
        "obligation": ART9 + "; Raccomandazioni AgID sul TLS (proposto)",
        "finding": "Davanti alla sezione c'è un avviso che invita a non proseguire e i client che verificano il "
                   "certificato si fermano: la sezione esiste (la misuriamo oltre il certificato) ma non è "
                   "pienamente accessibile. Stato proposto, da validare.",
    },
    "at_missing": {
        "title": "Sezione AT assente o introvabile dalla home",
        "rows": [
            {"label": "dalla home", "nodes": [("Home dell'ente", "menu, piè di pagina, link"),
                                              ("Ricerca della sezione", "testo, immagini, menu a scomparsa"),
                                              ("Sezione AT", "nessun collegamento")],
             "steps": [("ok", "si leggono tutti i link"), ("ko", "nessuna pagina valida")]},
        ],
        "obligation": ART9_HOME,
        "finding": "La norma colloca la sezione nella home: se dalla home non si arriva a una sezione valida, il "
                   "cittadino (e il motore) non ha un punto d'accesso.",
    },
    "c1bis_candidate": {
        "title": "Avviso PVL assente (C1-bis)",
        "rows": [
            {"label": "procedura", "nodes": [("Stazione appaltante", "CIG della procedura"),
                                             ("Piattaforma (PCP)", "scheda da trasmettere"),
                                             ("BDNCP / PVL", "nessun avviso per il CIG")],
             "steps": [("ok", "avvia la procedura"), ("ko", "avviso mai pubblicato")]},
        ],
        "obligation": "Artt. 27 c.1-2 e 84-85 d.lgs. 36/2023: la pubblicità legale avviene con la pubblicazione in "
                      "BDNCP e da lì decorrono gli effetti; precedente: del. ANAC 529/2025 (sintesi)",
        "finding": "Senza avviso nella PVL la procedura non ha pubblicità legale: nessuno può conoscerla né "
                   "contestarla nei termini. Stato proposto, da validare (open data ANAC).",
    },
    "c1_candidate": {
        "title": "Link PVL mancante (C1)",
        "rows": [
            {"label": "avviso", "nodes": [("Avviso nella PVL", "CIG, importo, procedura"),
                                          ("Campo «documenti di gara»", "vuoto"),
                                          ("Documenti di gara", "nessuna strada per leggerli")],
             "steps": [("ok", "l'avviso c'è"), ("ko", "il link no")]},
        ],
        "obligation": ART88,
        "finding": "L'avviso è pubblicato ma senza il collegamento: il lettore della PVL non ha il percorso verso "
                   "bando, disciplinare e capitolato che la norma richiede. Stato proposto, da validare.",
    },
    "unreachable": {
        "title": "Link PVL irraggiungibile, confermato",
        "rows": [
            {"label": "dal server", "nodes": [("Avviso nella PVL", "link ai documenti"), ("Host del link", ""),
                                              ("Documenti", "non raggiungibili")],
             "steps": [("ok", "si segue il link"), ("ko", "DNS, TLS, HTTP o rete KO")]},
            {"label": "da casa e dopo 3 giorni", "nodes": [("Linea domestica", "seconda origine"), ("Host del link", ""),
                                                           ("Documenti", "ancora KO")],
             "steps": [("ok", "stessa richiesta"), ("ko", "KO di nuovo")]},
        ],
        "obligation": ART27,
        "finding": "Il collegamento c'è ma non porta ai documenti, né dal server né da una connessione di casa e "
                   "in giorni diversi: la documentazione non è «costantemente accessibile».",
    },
    "unreachable_candidate": {
        "title": "Link PVL KO dal server, controprova in corso",
        "rows": [
            {"label": "dal server", "nodes": [("Avviso nella PVL", "link ai documenti"), ("Host del link", ""),
                                              ("Documenti", "KO dal server")],
             "steps": [("ok", "si segue il link"), ("ko", "KO")]},
            {"label": "da casa", "nodes": [("Linea domestica", "controprova"), ("Host del link", ""),
                                           ("Esito", "non ancora misurato")],
             "steps": [("warn", "in coda"), ("warn", "?")]},
        ],
        "obligation": ART27,
        "finding_label": "QUANDO DIVENTA VIOLAZIONE",
        "finding": "Il KO dal server da solo non basta: potrebbe essere un blocco dei datacenter. Diventa violazione "
                   "solo se la controprova da casa e la ripetizione nei giorni lo confermano.",
    },
    "generic": {
        "title": "Link PVL generico (C5)",
        "rows": [
            {"label": "avviso", "nodes": [("Avviso nella PVL", "CIG specifico"), ("Pagina generica", "home o elenco"),
                                          ("Atti della procedura", "da cercare a mano")],
             "steps": [("ok", "si segue il link"), ("ko", "non porta all'atto")]},
        ],
        "obligation": ART88,
        "finding": "Il collegamento deve portare ai documenti di quella gara: una pagina valida per migliaia di "
                   "procedure non è il collegamento «presso il quale i documenti sono accessibili».",
    },
    "link_internal_host": {
        "title": "Link PVL a un host interno o di collaudo",
        "rows": [
            {"label": "da Internet", "nodes": [("Avviso nella PVL", "link ai documenti"),
                                               ("Host interno o di test", "intranet, localhost, collaudo"),
                                               ("Documenti", "visibili solo dentro l'ente")],
             "steps": [("ok", "si segue il link"), ("ko", "non esiste fuori dall'ente")]},
        ],
        "obligation": ART27,
        "finding": "L'indirizzo punta a una macchina che il pubblico non può raggiungere: per chiunque fuori "
                   "dall'ente il collegamento non porta a nulla.",
    },
    "link_host_typo": {
        "title": "Link PVL con l'host scritto male",
        "rows": [
            {"label": "da Internet", "nodes": [("Avviso nella PVL", "link ai documenti"),
                                               ("Host con refuso", "es. «comune.xyz.itt»"),
                                               ("Documenti", "sul sito giusto, non raggiungibili")],
             "steps": [("ok", "si segue il link"), ("ko", "il nome non esiste")]},
        ],
        "obligation": ART27,
        "finding": "Un refuso nel nome dell'host porta a un dominio che non esiste (o di altri): i documenti "
                   "esistono, ma non «attraverso il collegamento».",
    },
    "link_legacy_govit": {
        "title": "Link PVL a un dominio .gov.it scaduto",
        "rows": [
            {"label": "da Internet", "nodes": [("Avviso nella PVL", "link ai documenti"),
                                               ("Dominio .gov.it", "scaduto o non più risolto"),
                                               ("Documenti", "non raggiungibili")],
             "steps": [("ok", "si segue il link"), ("ko", "il dominio non risponde")]},
        ],
        "obligation": ART27,
        "finding": "L'ente è passato a un nuovo dominio senza mantenere il vecchio: i link già pubblicati nella PVL "
                   "smettono di funzionare mentre l'obbligo di accessibilità è ancora in corso.",
    },
    "link_malformed": {
        "title": "Link PVL scritto male",
        "rows": [
            {"label": "browser", "nodes": [("Avviso nella PVL", "campo link"),
                                           ("Indirizzo non valido", "schema errato, spazi, due URL incollati"),
                                           ("Documenti", "nessuna richiesta possibile")],
             "steps": [("ok", "si legge il campo"), ("ko", "il browser non può aprirlo")]},
        ],
        "obligation": ART27,
        "finding": "Con un indirizzo sintatticamente sbagliato nessun browser può nemmeno fare la richiesta: il "
                   "collegamento non porta ai documenti per costruzione.",
    },
    "foia_office_missing": {
        "title": "Accesso civico: ufficio o recapiti non indicati",
        "rows": [
            {"label": "cittadino", "nodes": [("Sezione AT", "«Altri contenuti – Accesso civico»"),
                                             ("Pagina dell'accesso civico", "trovata"),
                                             ("Ufficio e recapiti", "non indicati")],
             "steps": [("ok", "si apre la sottosezione"), ("ko", "a chi scrivere? manca")]},
            {"label": "istanza", "nodes": [("Richiesta di documenti", "accesso semplice o generalizzato"),
                                           ("Destinatario", "da indovinare")],
             "steps": [("warn", "senza un indirizzo pubblicato")]},
        ],
        "obligation": "Art. 5 c.3 d.lgs. 33/2013 e del. ANAC 1310/2016 all. 1: nella sezione AT si pubblicano gli "
                      "uffici a cui presentare l'istanza di accesso civico, con recapiti e modalità (sintesi)",
        "finding": "La pagina c'è ma non dice a quale ufficio rivolgersi né con quale recapito: il cittadino non ha "
                   "il canale che la norma vuole pubblicato. Il registro degli accessi è una raccomandazione ANAC e "
                   "non entra mai fra le violazioni.",
    },
    "wb_info_missing": {
        "title": "Whistleblowing: informazioni sul canale assenti dal sito",
        "rows": [
            {"label": "segnalante", "nodes": [("Sito dell'ente", "home e sezione AT"),
                                              ("Sezione dedicata", "canale, procedure, presupposti"),
                                              ("Come segnalare", "non si trova")],
             "steps": [("ok", "si cerca la sezione"), ("ko", "informazioni assenti")]},
        ],
        "obligation": "Art. 5 c.1 lett. e) d.lgs. 24/2023: informazioni chiare su canale, procedure e presupposti "
                      "per le segnalazioni, pubblicate anche in una sezione dedicata del sito (sintesi)",
        "finding": "Chi vuole segnalare un illecito non trova sul sito come farlo: le informazioni che la norma "
                   "impone di rendere facilmente accessibili non sono pubblicate.",
    },
    "wb_channel_unreachable": {
        "title": "Whistleblowing: canale interno non raggiungibile",
        "rows": [
            {"label": "segnalante esterno", "nodes": [("Pagina del whistleblowing", "link al canale"),
                                                      ("Piattaforma di segnalazione", "canale interno"),
                                                      ("Segnalazione", "non si può inviare")],
             "steps": [("ok", "si segue il link"), ("ko", "irraggiungibile o solo rete interna")]},
        ],
        "obligation": "Art. 4 d.lgs. 24/2023: i soggetti del settore pubblico attivano canali interni di "
                      "segnalazione che garantiscono la riservatezza del segnalante (sintesi)",
        "finding": "Il canale indicato non risponde da Internet, anche da una connessione di casa e in giorni "
                   "diversi, o è riservato alla rete interna: chi segnala dall'esterno non può usarlo.",
    },
}


def _wrap(text: str, width: int) -> list[str]:
    out, cur = [], ""
    for w in text.split():
        if cur and len(cur) + 1 + len(w) > width:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return out + ([cur] if cur else [])


def _text(x: float, y: float, lines: list[str], size: int, fill: str, weight: str = "400", anchor: str = "middle",
          lh: float = 1.25) -> str:
    spans = "".join(f'<tspan x="{x:.0f}" dy="{0 if i == 0 else size * lh:.1f}">{escape(t)}</tspan>'
                    for i, t in enumerate(lines))
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{spans}</text>')


def _mark(x: float, y: float, kind: str) -> str:
    col = {"ok": OK, "ko": KO, "warn": WARN}[kind]
    glyph = {"ok": f'<path d="M{x-5:.0f} {y:.0f} l4 4 l7 -8" stroke="#fff" stroke-width="2.4" fill="none" '
                   f'stroke-linecap="round" stroke-linejoin="round"/>',
             "ko": f'<path d="M{x-4.5:.1f} {y-4.5:.1f} l9 9 M{x+4.5:.1f} {y-4.5:.1f} l-9 9" stroke="#fff" '
                   f'stroke-width="2.4" stroke-linecap="round"/>',
             "warn": f'<path d="M{x:.0f} {y-6:.0f} v7" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/>'
                     f'<circle cx="{x:.0f}" cy="{y+5:.0f}" r="1.5" fill="#fff"/>'}[kind]
    return f'<circle cx="{x:.0f}" cy="{y:.0f}" r="11" fill="{col}"/>{glyph}'


def svg(code: str) -> str:
    """Il diagramma della classe `code` come SVG autonomo (stringa); '' se la classe non ne ha."""
    s = SPECS.get(code)
    if not s:
        return ""
    nw, nh, row_h, top = 196, 70, 132, 28
    parts = []
    y = top
    for row in s["rows"]:
        n = len(row["nodes"])
        gap = (W - 40 - n * nw) / max(n - 1, 1)
        xs = [20 + i * (nw + gap) for i in range(n)] if n > 1 else [20]
        parts.append(_text(20, y - 6, [row["label"].upper()], 11, MUTED, "600", "start"))
        ny = y + 22
        for i, (title, sub) in enumerate(row["nodes"]):
            x = xs[i]
            last_ko = i == n - 1 and any(k == "ko" for k, _ in row["steps"][-1:])
            stroke = KO if last_ko else LINE
            parts.append(f'<rect x="{x:.0f}" y="{ny}" width="{nw}" height="{nh}" rx="8" fill="{NODE_BG}" '
                         f'stroke="{stroke}" stroke-width="{2 if last_ko else 1.2}"/>')
            sl = _wrap(sub, 30)[:2] if sub else []
            parts.append(_text(x + nw / 2, ny + (24 if len(sl) < 2 else 22) if sl else ny + 40,
                               _wrap(title, 26)[:1], 15, INK, "600"))
            if sl:
                parts.append(_text(x + nw / 2, ny + (44 if len(sl) < 2 else 40), sl, 12, MUTED, lh=1.2))
        for i, (kind, label) in enumerate(row["steps"]):
            x1, x2 = xs[i] + nw + 4, xs[i + 1] - 6
            col = {"ok": OK, "ko": KO, "warn": WARN}[kind]
            dash = ' stroke-dasharray="6 4"' if kind != "ok" else ""
            cy = ny + nh / 2
            parts.append(f'<line x1="{x1:.0f}" y1="{cy:.0f}" x2="{x2:.0f}" y2="{cy:.0f}" stroke="{col}" '
                         f'stroke-width="2.2"{dash} marker-end="url(#a-{code}-{kind})"/>')
            mx = (x1 + x2) / 2
            parts.append(_mark(mx, cy, kind))
            ll = _wrap(label, 22)[:2]
            parts.append(_text(mx, ny - 6 - 13.75 * (len(ll) - 1), ll, 11, col, "600"))
        y += row_h
    # fascia normativa: obbligo → che cosa accade qui
    bw = (W - 40 - 30) / 2
    ob, fi = _wrap(s["obligation"], 52), _wrap(s["finding"], 52)
    bh = 34 + 15 * max(len(ob), len(fi))
    parts.append(f'<rect x="20" y="{y}" width="{bw:.0f}" height="{bh}" rx="8" fill="{OBL_BG}" stroke="{OBL_LINE}"/>')
    parts.append(_text(32, y + 20, ["OBBLIGO"], 11, OBL_LINE, "700", "start"))
    parts.append(_text(32, y + 38, ob, 12.5, INK, "400", "start", 1.2))
    x2 = 20 + bw + 30
    parts.append(f'<line x1="{20 + bw + 4:.0f}" y1="{y + bh / 2:.0f}" x2="{x2 - 6:.0f}" y2="{y + bh / 2:.0f}" '
                 f'stroke="{MUTED}" stroke-width="2" marker-end="url(#a-{code}-n)"/>')
    parts.append(f'<rect x="{x2:.0f}" y="{y}" width="{bw:.0f}" height="{bh}" rx="8" fill="{FIND_BG}" '
                 f'stroke="{FIND_LINE}"/>')
    parts.append(_text(x2 + 12, y + 20, [s.get("finding_label", "PERCHÉ QUI NON È RISPETTATO")], 11, FIND_LINE, "700", "start"))
    parts.append(_text(x2 + 12, y + 38, fi, 12.5, INK, "400", "start", 1.2))
    h = y + bh + 12
    markers = "".join(
        f'<marker id="a-{code}-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{c}"/></marker>'
        for k, c in (("ok", OK), ("ko", KO), ("warn", WARN), ("n", MUTED)))
    desc = f'{s["title"]}. {s["finding"]} {s["obligation"]}'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h:.0f}" width="100%" role="img" '
            f'aria-labelledby="d-{code}-t d-{code}-d" font-family="{FONT}" style="max-width:{W}px;'
            f'background:#fff">'
            f'<title id="d-{code}-t">{escape(s["title"])}</title><desc id="d-{code}-d">{escape(desc)}</desc>'
            f'<defs>{markers}</defs><rect width="{W}" height="{h:.0f}" fill="#fff"/>{"".join(parts)}</svg>')


def write_files(dest_dir) -> list[str]:
    """Scrive `diagrammi/<codice>.svg` (per le slide); restituisce i codici scritti."""
    from pathlib import Path
    d = Path(dest_dir)
    d.mkdir(parents=True, exist_ok=True)
    out = []
    for code in SPECS:
        (d / f"{code}.svg").write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + svg(code), encoding="utf-8")
        out.append(code)
    return out
