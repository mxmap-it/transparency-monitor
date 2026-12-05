"""Regole di estrazione della misura dell'accesso civico (foia-0.2.1, correzioni della verifica di W1-8 sulla foia-0.2;
il pilota era foia-pilot-0.1, docs/FOIA-PILOT.md).

Funzioni pure, senza rete: link alla sottosezione «Accesso civico» (anche in tedesco, Alto Adige), contenuto
principale della pagina (senza header, nav, footer e aside), ufficio e recapiti cercati nello stesso blocco, tipo
d'ufficio, moduli tipizzati e canale online, RPCT e potere sostitutivo (solo ruolo e recapito), sotto-pagine
(semplice, generalizzato, documentale), registro degli accessi, pagine d'errore, esiti con motivo, confidenza per
campo e punto d'innesto dell'estrazione con modello linguistico sul residuo.
Base normativa: normativa/FOIA-ACCESSO-CIVICO.md. Contratto esterno: spec open data «accesso civico» 0.1
(analisi-spesa-ict #87) e accessociviconline docs/spec/06-mappatura-enti.md (ENT-R12, R31, R34, R41, R52).

Contratto con crawl.py e dashboards/foia.py: le firme di `page_facts`, `outcome` e delle altre funzioni del pilota
restano uguali; si aggiungono solo chiavi e funzioni. `OUTCOMES` resta la tupla del pilota 0.1, letta dalla dashboard.

Dati personali: si tengono solo caselle funzionali (email e PEC il cui nome locale non sembra «nome.cognome»: le
altre contano come recapito ma non si conservano); di RPCT e potere sostitutivo solo ruolo e recapito istituzionale,
mai il nome (ENT-R41), anche quando li propone il modello linguistico; del registro solo la data più recente; il nome
dell'ufficio si ferma prima di eventuali nomi di persona («dott.», «sig.», due puntini).
"""
from __future__ import annotations

import re
from datetime import date
from html import unescape
from html.parser import HTMLParser
from urllib.parse import parse_qs, urljoin, urlsplit

METHOD = "foia-0.2.1"
PILOT_METHOD = "foia-pilot-0.1"

# --- esiti (asse legale) e stato del registro (asse soft law, contato a parte) ---------------------------------
COMPLIANT, OFFICE_MISSING = "foia_compliant", "foia_office_missing"
OFFICE_MISSING_CANDIDATE = "foia_office_missing_candidate"
NOT_FOUND, NOT_DECIDABLE = "foia_not_found", "foia_not_decidable"
# tupla del pilota 0.1: dashboards/foia.py la usa con le sue etichette brevi (fino alla riscrittura di W1-10)
OUTCOMES = (COMPLIANT, OFFICE_MISSING, NOT_FOUND, NOT_DECIDABLE)
# codici prodotti da outcome() dalla foia-0.2: «ufficio non indicato» è solo un candidato, mai una violazione accertata
OUTCOME_CODES = (COMPLIANT, OFFICE_MISSING_CANDIDATE, NOT_FOUND, NOT_DECIDABLE)
LEGACY_OUTCOMES = {OFFICE_MISSING: OFFICE_MISSING_CANDIDATE}  # foia_office_missing del pilota era già un candidato
REGISTER_PRESENT, REGISTER_MISSING = "foia_register_present", "foia_register_missing"
REGISTER_STALE, REGISTER_UNDATED = "foia_register_stale", "foia_register_undated"
REGISTER_STATES = (REGISTER_PRESENT, REGISTER_MISSING, REGISTER_STALE, REGISTER_UNDATED)
STALE_DAYS = 183  # «almeno ogni sei mesi» (LG ANAC 1309/2016 § 9)
LABELS = {
    COMPLIANT: "ufficio per l'accesso civico indicato, con recapiti",
    OFFICE_MISSING: "pagina dell'accesso civico senza ufficio o recapiti riconosciuti (pilota 0.1: candidato da "
                    "verificare, non una violazione accertata)",
    OFFICE_MISSING_CANDIDATE: "pagina dell'accesso civico senza ufficio o recapiti riconosciuti dalle regole "
                              "(candidato da verificare, non una violazione accertata)",
    NOT_FOUND: "sottosezione «Accesso civico» non trovata nella sezione AT (da verificare)",
    NOT_DECIDABLE: "sezione AT o pagina dell'accesso civico non misurabile",
    REGISTER_PRESENT: "registro degli accessi aggiornato negli ultimi sei mesi",
    REGISTER_MISSING: "registro degli accessi assente (raccomandazione ANAC non seguita)",
    REGISTER_STALE: "registro degli accessi fermo da più di sei mesi (raccomandazione ANAC non seguita)",
    REGISTER_UNDATED: "registro degli accessi presente, data dell'ultima voce non leggibile",
}
# motivo dell'esito (outcome_detail): codice inglese, testo italiano
REASONS = {
    "at_not_measurable": "sezione AT non misurabile",
    "access_link_not_found": "link «Accesso civico» non trovato nella sezione AT",
    "access_page_soft_404": "il link porta a una pagina d'errore («pagina non trovata»)",
    "access_page_error": "la pagina dell'accesso civico dà un errore tecnico",
    "access_page_off_topic": "la pagina raggiunta non parla di accesso civico (link sbagliato)",
    "office_with_contacts": "ufficio indicato e recapito nel contenuto principale (blocco, vicinanza o pagina)",
    "content_empty": "contenuto principale vuoto nell'HTML statico (JavaScript o portlet)",
    "office_not_recognised": "nessun ufficio riconosciuto nel contenuto principale",
    "contacts_not_in_content": "ufficio riconosciuto, ma nessun recapito nel contenuto principale (solo nel piè di "
                               "pagina o da nessuna parte)",
}

# --- tipo d'ufficio (spec open data 1.0 `ufficio_tipo`; ACO 06 § 3) --------------------------------------------
OFFICE_TYPES = ("dedicated", "urp", "protocol", "rpct", "other", "not_indicated")
OFFICE_TYPE_EXPORT = {"dedicated": "dedicato", "urp": "urp", "protocol": "protocollo", "rpct": "rpct",
                      "other": "altro", "not_indicated": "non_indicato"}  # enum del contratto esterno (chiavi italiane)

# --- confidenza per campo (ENT-R52: un campo si usa solo con confidenza >= 0,7) --------------------------------
# livelli: high = regola esatta o stesso blocco; medium = vicinanza nel testo; low = pagina intera, piè di pagina o
# modello linguistico. I valori numerici sono a priori: li sostituisce la calibrazione sul gold set (W1-10).
PRIOR_CONFIDENCE = {"high": 0.9, "medium": 0.75, "low": 0.4}
LEVEL_BY_VIA = {"block": "high", "proximity": "medium", "page": "low"}  # ufficio e recapiti associati
ROUTING_MIN_CONFIDENCE = 0.7
VIAS = ("block", "proximity", "page", "site_chrome", "ipa_match", "knowledge_rule", "llm")
NEAR_CHARS = 300  # «entro N = 300 caratteri» (ACO 06 § 3)
ANCHOR_CHARS = 400  # distanza massima fra la menzione dell'ufficio e una parola d'azione o «accesso civico»

# --- limiti per ente e per host (ENT-R12, ENT-R13): li applica il crawler ----------------------------------------
MAX_PAGES_PER_ENTITY = 30
MAX_DOCS_PER_ENTITY = 10
MAX_DOC_BYTES = 20_000_000
HOST_BLOCK_DAYS = 7  # stop per host dopo 403, 429 o CAPTCHA

_A = re.compile(r"<a\b[^>]*?href\s*=\s*[\"']?([^\"' >]+)[^>]*>(.*?)</a>", re.I | re.S)
_TAGS = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")
_U = r"\S{1,2}"  # vocale con dieresi (ü, ue, U+FFFD dopo una decodifica sbagliata, Ã¼)
ACCESS_TEXT = re.compile(r"accesso\s+civico|accesso\s+generalizzato|\bfoia\b|" rf"b{_U}rger(?:innen)?\s*-?\s*zugang",
                         re.I)
ACCESS_HREF = re.compile(r"accesso[-_ ]?civico|accessocivico|accesso[-_]generalizzato|/foia\b|"
                         r"b(?:ue|u|%c3%bc)rgerzugang", re.I)
OTHER_TEXT = re.compile(r"^\s*(?:altri\s+contenuti|sonstige\s+inhalte)", re.I)
OTHER_HREF = re.compile(r"altri[-_]?contenuti|sonstige[-_]?inhalte", re.I)
REGISTER_TEXT = re.compile(r"registro\s+(?:degli\s+|delle\s+)?(?:accessi|richieste\s+di\s+accesso|istanze)|"
                           r"registro\s+(?:dell?['’]?\s*|delle\s+richieste\s+di\s+)?accesso\s+civico|"
                           rf"zugangsregister|register\s+(?:der|des)\s+(?:zugangs|b{_U}rgerzugang|antr)", re.I)
REGISTER_HREF = re.compile(r"registro[-_]?(?:degli[-_]?)?accessi|registrodegliaccessi|registro[-_]accesso|"
                           r"zugangsregister", re.I)
FORM_TEXT = re.compile(r"\b(modul[oi]|modell[oi]|fac[-\s]?simile|istanza\s+online|richiedi|presenta\s+(?:una\s+)?"
                       r"(?:richiesta|istanza))\b", re.I)
SUBSTITUTE = re.compile(r"potere\s+sostitutivo|titolare\s+del\s+potere|ersatzbefugnis|ersatzbefugt", re.I)
RPCT_TEXT = re.compile(r"responsabile\s+(?:della\s+|per\s+la\s+)?prevenzione\s+della\s+corruzione|\bR\.?P\.?C\.?T\.?\b|"
                       r"antikorruption", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
OBFUSCATED_AT = re.compile(r"\s*[\[(]\s*(?:at|chiocciola)\s*[\])]\s*", re.I)
OBFUSCATED_DOT = re.compile(r"\s*[\[(]\s*(?:dot|punto)\s*[\])]\s*", re.I)
PEC_DOMAIN = re.compile(r"(^|\.)(pec|legalmail|postacert|cert|certmail|pecmail|cgn\.legalmail|actaliscertymail|"
                        r"arubapec|sicurezzapostale|postecert|pcert|asmepec|gigapec|mypec)\.|pec\.", re.I)
PERSONAL_LOCAL = re.compile(r"^[a-z]+[._-][a-z]+\d*$", re.I)  # nome.cognome
FUNCTIONAL_HINT = re.compile(r"(protocollo|urp|segreteria|ufficio|info|trasparenza|anticorruzione|accesso|"
                             r"rpct|direzione|affari|generali|comune|amministrazione|pec|posta|mail|servizi)", re.I)
# PEC nominativa: due parole di sole lettere (≥ 3). Le PEC d'ente hanno spesso la stessa forma (istituzionale.verbania,
# regione.lazio) o sono sigle (dg-a, mn-abr): servono gli indizi d'ente, oltre a FUNCTIONAL_HINT.
PERSONAL_PEC_LOCAL = re.compile(r"[a-z]{3,}[._-][a-z]{3,}", re.I)
ENTITY_HINT = re.compile(r"(?:^|[._-])(?:istituzional|regione|provincia|citta|unione|consorzi|comunit|asl|asp|ausl|"
                         r"ulss|ats|asst|azienda|ospedal|universit|ateneo|istitut|scuol|liceo|ministero|prefettura|"
                         r"questura|tribunal|procura|camera|ordine|ente|parco|agenzi|autorit|archivi|museo|bibliotec|"
                         r"soprintend|dipartiment|segretari|sindac|presiden|giunta|consigli|gabinetto|dirigen|"
                         r"commissari|polizia|tecnic|ragioneria|tribut|anagrafe|personale|sociali|lavori|pubblic|"
                         r"urbanistic|ediliz|suap|ambiente|cultura|elettoral|demografic|finanz|bilancio|economato|"
                         r"contabil|patrimonio|contratt|appalti|gare|legale|avvocatura|risorse|sport|turismo|commercio|"
                         r"cimiter|manutenzion|viabilit|mobilit|informatic|innovazione|comunicazione|stampa|"
                         r"gemeinde|bezirk|sekretar|protokoll|verwaltung|amt|b(?:ue|ü)rger|stadt|markt|schul|landes)",
                         re.I)
PHONE = re.compile(r"\b(?:tel(?:efono)?\.?|telefon)\s*:?\s*((?:\+39\s?)?0\d[\d\s./-]{4,12}\d)", re.I)
OFFICE = re.compile(r"\b(Ufficio\s+[A-ZÀ-Üa-z][^.;:\n<>()|]{2,80}|"
                    r"(?i:ufficio\s+(?:per\s+le\s+)?(?:protocollo(?:\s+generale)?|relazioni\s+con\s+il\s+pubblico|"
                    r"accesso\s+civico|trasparenza|segreteria(?:\s+generale)?|affari\s+generali|anticorruzione))|"
                    r"\bU\.?R\.?P\.?\b|\bUrp\b|"
                    r"(?i:responsabile\s+(?:della\s+|per\s+la\s+)?(?:prevenzione\s+della\s+corruzione"
                    r"(?:\s+e\s+(?:della|per\s+la)\s+trasparenza)?|trasparenza|anticorruzione))|\bR\.?P\.?C\.?T\.?\b|"
                    r"(?i:segreteria\s+generale|segretari[oa]\s+(?:generale|comunale))|"
                    r"(?:Ufficio\s+)?Protocollo(?:\s+[Gg]enerale)?|Settore\s+[A-ZÀ-Ü][^.;:\n<>()|]{2,60}|"
                    r"Servizio\s+[A-ZÀ-Ü][^.;:\n<>()|]{2,60}|Area\s+[A-ZÀ-Ü][^.;:\n<>()|]{2,60}|"
                    r"Direzione\s+[A-ZÀ-Ü][^.;:\n<>()|]{2,60}|"
                    r"Unit[àa]\s+[Oo]perativa\s+[A-ZÀ-Ü][^.;:\n<>()|]{2,60}|Segreteria\b|"
                    rf"Amt\s+f{_U}r\s+[A-ZÄÖÜ][^.;:\n<>()|]{{2,60}}|B{_U}rgerschalter|B{_U}rgerservice|Protokollamt|"
                    rf"(?:Gemeinde|General)sekret{_U}r(?:in)?|Sekretariat)")
# «ufficio che detiene i dati», «ufficio competente»: formule generiche (anche del testo dell'art. 5), non un ufficio
GENERIC_OFFICE = re.compile(r"^ufficio\s+(?:che|competente|indicato|stesso|di\s+cui|del(?:la|lo)?\s+"
                            r"(?:procedimento|responsabile|ente|amministrazione))\b", re.I)
# blocco che indica dove presentare la richiesta (per associare i recapiti del resto della pagina all'ufficio)
DIRECTIVE = re.compile(r"(?:va|vanno|deve|devono|pu[òo]|possono|potr[àa]|potranno)\s+essere\s+(?:presentat|inoltrat|"
                       r"inviat|indirizzat|trasmess|rivolt)|(?:va|vanno)\s+(?:presentat|inoltrat|inviat|indirizzat|"
                       r"trasmess|rivolt)|rivolgersi|si\s+presenta(?:no)?\s|(?:presentare|inviare|inoltrare|indirizzare)\s+"
                       r"(?:la\s+|le\s+)?(?:richiest|istanz|domand)", re.I)
OTHER_ROLE_CONTEXT = re.compile(r"riesame|ricors|difensore\s+civico|potere\s+sostitutivo|di\s+cui\s+all'?\s*art|"
                                r"commi?\s+\d|legittimazione\s+soggettiva|decreto\s+legislativo", re.I)
ACTION = re.compile(r"istanz|richiest|present|inoltr|rivolg|indirizz|trasmess|trasmett|competent|invia|invii|"
                    r"spedi|deposit|consegn|contatt|antr[aä]g|einreich|richten|zust[aä]ndig", re.I)
NAME_CUT = re.compile(r"\s*(?:[-–—,]|\bdott\.?|\bdr\.?|\bsig\.?|\bing\.?|\bavv\.?|\bprof\.?|\bresponsabile:|"
                      r"\bdomande\s+frequenti\b|\bscuola\s+in\s+chiaro\b|\biscrizioni\b|\bcredits\b).*$", re.I)
# etichette di menu e di servizio prese per uffici nel pilota (Area Privata Credits, URP … Domande frequenti)
MENU_OFFICE = re.compile(r"^(?:area\s+(?:privata|riservata|personale|utente|download|stampa|clienti|docenti|"
                         r"genitori|studenti)|servizio\s+(?:non\s+disponibile|clienti|online)|"
                         r"ufficio\s+scolastico\s+(?:regionale|provinciale|territoriale)|ufficio\s+stampa)\b", re.I)
PROTOCOL_AFTER = re.compile(r"\s*(?:n\.|nr\.?|num\.?|n°|\d|d'intesa|di\s+intesa|informatico)", re.I)
PROTOCOL_NUMBER = re.compile(r"^protocollo\s*(?:n\.?|nr\.?|num\.?|\d|d'intesa|di\s+intesa|informatico)", re.I)
LAW_QUOTE = re.compile(r"ufficio\s+che\s+detiene\s+i\s+dati|altro\s+ufficio\s+indicato\s+dall", re.I)
FILE_EXT = re.compile(r"\.(pdf|xlsx?|ods|odt|csv|docx?|rtf|p7m|zip)(?:$|[?#])", re.I)
FORM_FILE = re.compile(r"\.(pdf|docx?|odt|rtf)(?:$|[?#])", re.I)
FORM_LINK_TEXT = re.compile(r"\bmodul[oi]\b|\bmodell[oi]\b|\bmod\.\s*\d|fac[-\s]?simile|\bformulario\b|schema\s+di\s+"
                            r"(?:istanza|richiesta)|formular|vordruck", re.I)
FORM_HREF = re.compile(r"modul|modell|fac[-_]?simile|formular|vordruck", re.I)
NOT_FORM = re.compile(r"regolamento|disciplinare|linee\s+guida|circolare|delibera|informativa|privacy|verordnung",
                      re.I)
ONLINE_TEXT = re.compile(r"istanz[ae]\s+on[-\s]?line|sportello\s+(?:telematico|digitale|on[-\s]?line|unico)|"
                         r"compila(?:re)?\s+on[-\s]?line|servizi?\s+on[-\s]?line|(?:richiesta|istanza|domanda)\s+"
                         r"on[-\s]?line|modulo\s+on[-\s]?line|presenta(?:re)?\s+on[-\s]?line|online[-\s]?formular|"
                         r"online[-\s]?antrag", re.I)
ONLINE_HREF = re.compile(r"istanze[-_]?on[-_]?line|sportello(?:telematico|[-_]telematico|digitale)|servizi[-_]?online|"
                         r"/procedimenti/|/moduli[-_]online", re.I)
KIND_RX = (  # tipo di sotto-pagina o di modulo; l'ordine conta (riesame prima di generalizzato)
    ("review", re.compile(rf"riesame|{_U}berpr{_U}fung", re.I)),
    ("documentary", re.compile(r"documental|accesso\s+agli\s+atti|\bl\.?\s*241|akteneinsicht|verwaltungsunterlagen|"
                               r"dokumentenzugang", re.I)),
    ("simple", re.compile(r"semplice|einfach", re.I)),
    ("generalized", re.compile(r"generalizzat|\bfoia\b|allgemein|generalisiert", re.I)),
)
SOFT_404 = re.compile(r"\b404\b|pagina\s+non\s+(?:trovata|esistente|disponibile)|page\s+not\s+found|not\s+found|"
                      r"non\s+(?:è|e'|e`)\s+stat[ao]\s+(?:trovat|possibile\s+trovare)|la\s+pagina\s+(?:richiesta|"
                      r"che\s+stai\s+cercando)\s+non|contenuto\s+non\s+(?:trovato|disponibile)|"
                      r"nicht\s+gefunden|seite\s+existiert\s+nicht", re.I)
# nel corpo (pagine corte) solo frasi: un «404» nudo può essere un telefono («0783 404 111») o una delibera (n. 404)
SOFT_404_BODY = re.compile(r"(?:errore|error|codice|fehler)\s*:?\s*404\b|\b404\s*[-–:]?\s*(?:not\s+found|pagina|page|"
                           r"nicht)|pagina\s+non\s+(?:trovata|esistente|disponibile)|page\s+not\s+found|"
                           r"non\s+(?:è|e'|e`)\s+stat[ao]\s+(?:trovat|possibile\s+trovare)|la\s+pagina\s+(?:richiesta|"
                           r"che\s+stai\s+cercando)\s+non|contenuto\s+non\s+(?:trovato|disponibile)|"
                           r"seite\s+(?:wurde\s+)?nicht\s+gefunden|seite\s+existiert\s+nicht", re.I)
ERROR_PAGE = re.compile(r"si\s+(?:è|e')\s+verificato\s+un\s+errore|errore\s+(?:interno|del\s+server|imprevisto)|"
                        r"internal\s+server\s+error|service\s+unavailable|\berror\s+50\d\b|\berrore\s+50\d\b|"
                        r"riprova(?:re)?\s+pi[uù]\s+tardi|si\s+prega\s+di\s+riprovare|ein\s+fehler\s+ist\s+aufgetreten",
                        re.I)
DATE_PATTERNS = [
    (re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](20\d{2})\b"), lambda m: (int(m[3]), int(m[2]), int(m[1]))),
    (re.compile(r"\b(20\d{2})-(\d{2})-(\d{2})\b"), lambda m: (int(m[1]), int(m[2]), int(m[3]))),
]
MONTHS = {m: i + 1 for i, m in enumerate(["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
                                          "agosto", "settembre", "ottobre", "novembre", "dicembre"])}
MONTHS_DE = {"januar": 1, "jänner": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4, "mai": 5, "juni": 6,
             "juli": 7, "august": 8, "september": 9, "oktober": 10, "november": 11, "dezember": 12}
MONTH_DATE = re.compile(r"\b(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s+(20\d{2})\b", re.I)
MONTH_DATE_DE = re.compile(r"\b(\d{1,2})\.?\s+(" + "|".join(MONTHS_DE) + r"|m\S{1,2}rz)\s+(20\d{2})\b", re.I)
# date di servizio della pagina (pubblicazione, aggiornamento): non sono voci del registro
PAGE_DATE_CONTEXT = re.compile(r"(?:aggiorna\w*|pubblica\w*|modifica\w*|inserit\w*|data\s+di\s+"
                               r"(?:pubblicazione|creazione)|creat\w*\s+il|\bstand\b|aktualisiert)\W{0,20}(?:\w+\W{1,3}){0,3}$",
                               re.I)
# regola di conoscenza (trasparenza-pa.net): «Accesso civico» è node=26178 e «Altri contenuti» node=68 per ogni
# codcli; verificata sui 2.739 link «Accesso civico» di 1.427 codcli nei corpi archiviati (un'eccezione)
KNOWLEDGE_NODES = {"trasparenza-pa.net": {"access": "26178", "other_contents": "68"}}


def text_of(html: str) -> str:
    return _WS.sub(" ", unescape(_TAGS.sub(" ", re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", html or "")))).strip()


def links(html: str, base: str) -> list[tuple[str, str]]:
    """[(testo, URL assoluto)] dei link della pagina, nell'ordine."""
    out = []
    for href, inner in _A.findall(html or ""):
        href = unescape(href).strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        try:
            out.append((text_of(inner)[:200], urljoin(base, href)))
        except ValueError:
            continue
    return out


def _best(cands: list[tuple[int, str, str]]) -> tuple[str, str]:
    if not cands:
        return "", ""
    cands.sort(key=lambda c: c[0])
    return cands[0][2], cands[0][1]


def _is_home(u: str) -> bool:
    """Radice del sito senza query: link alla home (banner, logo). /?codcli=…&node=… non è la home."""
    p = urlsplit(u)
    return (p.path or "/") == "/" and not p.query


def knowledge_url(url: str, kind: str) -> str:
    """URL ricavato da una regola di conoscenza della piattaforma (kind: access | other_contents); "" se non c'è."""
    p = urlsplit(url or "")
    k = KNOWLEDGE_NODES.get((p.hostname or "").lower().removeprefix("www."))
    codcli = parse_qs(p.query).get("codcli")
    if not k or not codcli or kind not in k:
        return ""
    return f"{p.scheme or 'https'}://{p.netloc}/?codcli={codcli[0]}&node={k[kind]}"


def find_access_link(html: str, base: str, knowledge: bool = True) -> tuple[str, str]:
    """(URL, come) del link alla sottosezione «Accesso civico»: testo, poi URL, poi regola di conoscenza della
    piattaforma. come: link_text | link_href | knowledge_rule.
    Con `knowledge=False` la regola di conoscenza non scatta: il crawler che vuole registrare la prova scritta quando
    c'è chiama così la partenza e «Altri contenuti», e solo alla fine `knowledge_url(partenza, "access")` (foia-0.2.1;
    con il default la regola scatta già sulla partenza, come nella foia-0.2)."""
    cands = []
    here = base.split("#")[0].rstrip("/")
    for t, u in links(html, base):
        if REGISTER_TEXT.search(t) or REGISTER_HREF.search(u):
            continue
        if _is_home(u) or u.split("#")[0].rstrip("/") == here:
            continue  # link alla home o alla pagina stessa (banner, menu): non è la sottosezione
        if ACCESS_TEXT.search(t) and not FILE_EXT.search(u):
            exact = re.fullmatch(rf"\s*(?:accesso\s+civico|b{_U}rgerzugang)\s*", t, re.I)
            cands.append((0 if exact else 1, "link_text", u))
        elif ACCESS_HREF.search(u) and not FILE_EXT.search(u):
            cands.append((2, "link_href", u))
    if not cands and knowledge:
        k = knowledge_url(base, "access")
        if k and k.rstrip("/") != here:
            cands.append((3, "knowledge_rule", k))
    return _best(cands)


def find_other_contents_link(html: str, base: str) -> str:
    """URL della sottosezione «Altri contenuti» (dove sta, di norma, l'accesso civico)."""
    for t, u in links(html, base):
        if OTHER_TEXT.search(t) or (OTHER_HREF.search(u) and not FILE_EXT.search(u)):
            return u
    return knowledge_url(base, "other_contents")


def find_register_link(html: str, base: str) -> tuple[str, str]:
    cands = []
    for t, u in links(html, base):
        if REGISTER_TEXT.search(t):
            cands.append((0, "link_text", u))
        elif REGISTER_HREF.search(u):
            cands.append((1, "link_href", u))
    return _best(cands)


def register_candidates(html: str, base: str) -> list[dict]:
    """Tutti i link al registro della pagina (indice AT, «Altri contenuti», pagina dell'accesso civico), nell'ordine:
    [{url, text, how}]. Il crawler li cerca in tutte e tre le pagine (FOIA-08)."""
    out, seen = [], set()
    for t, u in links(html, base):
        how = "link_text" if REGISTER_TEXT.search(t) else "link_href" if REGISTER_HREF.search(u) else ""
        if how and u not in seen:
            seen.add(u)
            out.append({"url": u, "text": t, "how": how})
    return out


_HALF2 = re.compile(r"(?<![a-z0-9])(?:ii|2|secondo)\s*[°^o]?\s*[-_ ]?sem|sem(?:estre)?\s*[-_ ]?(?:ii|2)(?![0-9])|"
                    r"(?<![a-z0-9])s2(?![0-9])|31[-_.]12", re.I)
_HALF1 = re.compile(r"(?<![a-z0-9])(?:i|1|primo)\s*[°^o]?\s*[-_ ]?sem|sem(?:estre)?\s*[-_ ]?(?:i|1)(?![0-9i])|"
                    r"(?<![a-z0-9])s1(?![0-9])|30[-_.]06", re.I)


def _period_key(s: str) -> tuple[int, int]:
    """(anno, mese equivalente) più recente citato in un nome di file o in un'etichetta del registro: secondo
    semestre = 12, primo = 6, mese scritto in lettere = il suo numero, altrimenti 0."""
    years = [int(y) for y in re.findall(r"(?<!\d)(20[1-3]\d)(?!\d)", s)]
    if not years:
        return (0, 0)
    low = s.lower()
    months = [MONTHS[m] for m in re.findall("|".join(MONTHS), low)]
    part = 12 if _HALF2.search(low) else 6 if _HALF1.search(low) else max(months, default=0)
    return (max(years), part)


def pick_register_file(files: list[tuple[str, str]]) -> str:
    """Sceglie il file del registro più recente fra [(testo, URL)] (anno e semestre nel nome o nell'etichetta); a
    parità resta il primo della pagina. Sostituisce `files[0]` del pilota (FOIA-08)."""
    if not files:
        return ""
    ranked = sorted(enumerate(files), key=lambda iu: (_period_key(iu[1][0] + " " + iu[1][1]), -iu[0]), reverse=True)
    return ranked[0][1][1]


def file_format(url: str, content_type: str = "") -> str:
    m = FILE_EXT.search(url or "")
    if m:
        return m.group(1).lower()
    ct = (content_type or "").lower()
    for k, v in (("pdf", "pdf"), ("spreadsheetml", "xlsx"), ("ms-excel", "xlsx"), ("opendocument.spreadsheet", "ods"),
                 ("wordprocessingml", "docx"), ("msword", "doc"), ("opendocument.text", "odt"),
                 ("csv", "csv"), ("html", "html")):
        if k in ct:
            return v
    return "html" if url else ""


def is_pec(addr: str) -> bool:
    return bool(PEC_DOMAIN.search(addr.split("@", 1)[-1]))


def _deobfuscate(text: str) -> str:
    return OBFUSCATED_DOT.sub(".", OBFUSCATED_AT.sub("@", text or ""))


def personal_pec(addr: str) -> bool:
    """PEC nominativa («mario.rossi@pec…»): due parole di sole lettere, senza indizi di casella d'ufficio o d'ente."""
    local = (addr or "").split("@", 1)[0]
    return bool(PERSONAL_PEC_LOCAL.fullmatch(local)) and not FUNCTIONAL_HINT.search(local) \
        and not ENTITY_HINT.search(local)


def functional_emails(text: str) -> tuple[list[str], list[str]]:
    """(PEC, email istituzionali funzionali) nel testo; le caselle «nome.cognome», anche PEC, si scartano (chi le
    deve contare come recapito usa `_contacts_in`)."""
    pecs, mails = [], []
    for a in dict.fromkeys(m.lower().strip(".") for m in EMAIL.findall(_deobfuscate(text))):
        local = a.split("@", 1)[0]
        if is_pec(a):
            if not personal_pec(a):
                pecs.append(a)
        elif not PERSONAL_LOCAL.fullmatch(local) or FUNCTIONAL_HINT.search(local):
            mails.append(a)
    return pecs, mails


# --- contenuto principale e blocchi (html.parser della libreria standard) --------------------------------------

_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
_SKIP = {"script", "style", "noscript", "template", "svg", "select", "button", "iframe", "object"}
_BLOCK = {"address", "article", "aside", "blockquote", "body", "caption", "center", "dd", "details", "dialog", "div",
          "dl", "dt", "fieldset", "figcaption", "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6",
          "header", "hr", "html", "li", "main", "nav", "ol", "p", "pre", "section", "summary", "table", "tbody",
          "td", "tfoot", "th", "thead", "tr", "ul", "#root"}
_CLOSES_P = _BLOCK - {"#root", "body", "html", "td", "th", "tr", "li", "dd", "dt"}
_CHROME_TAGS = {"nav", "aside", "footer"}
_CHROME_ROLES = {"navigation", "banner", "contentinfo", "complementary", "search", "menubar", "menu"}
# id/classi di contorno: «forti» sempre (navbar, header, footer, briciole, cookie…), «deboli» (nav, menu, sidebar…)
# solo se il contenitore non si dichiara contenuto principale (Halley: `halley-main-sidebar` è il contenuto)
_CHROME_STRONG = {"navbar", "megamenu", "breadcrumb", "breadcrumbs", "skiplink", "skiplinks", "cookie", "cookies",
                  "cookiebar", "footer", "header", "masthead", "topbar", "toolbar", "mainmenu", "mainnav"}
_CHROME_WEAK = {"nav", "navigation", "menu", "submenu", "sidebar", "social", "share", "offcanvas"}
_MAIN_TOKENS = {"main", "content", "contenuto", "contenuti", "page", "article", "corpo", "body"}
_MAIN_MENU = re.compile(r"main[-_]?(?:menu|nav)", re.I)


class _Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag: str, attrs: dict, parent):
        self.tag, self.attrs, self.children, self.parent = tag, attrs, [], parent


class _Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = _Node("#root", {}, None)
        self.cur = self.root
        self.skip: list[str] = []
        self.title: list[str] = []
        self.in_title = False

    def _close_to(self, tags: set[str], stop: set[str]) -> None:
        n = self.cur
        while n is not None and n.tag not in stop:
            if n.tag in tags:
                self.cur = n.parent or self.root
                return
            n = n.parent

    def handle_starttag(self, tag, attrs):
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.append(tag)
            return
        if tag in _SKIP:
            self.skip.append(tag)
            return
        if tag == "title":
            self.in_title = True
            return
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag in _VOID:
            if tag == "br":
                self.cur.children.append(" ")
            elif tag == "img" and a.get("alt"):
                self.cur.children.append(f" {a['alt']} ")
            return
        if tag in _CLOSES_P:
            self._close_to({"p"}, {"div", "td", "th", "li", "section", "article", "main", "body", "#root"})
        if tag == "li":
            self._close_to({"li"}, {"ul", "ol", "#root"})
        elif tag in ("td", "th"):
            self._close_to({"td", "th"}, {"tr", "table", "#root"})
        elif tag == "tr":
            self._close_to({"tr"}, {"table", "tbody", "thead", "tfoot", "#root"})
        elif tag in ("dt", "dd"):
            self._close_to({"dt", "dd"}, {"dl", "#root"})
        n = _Node(tag, a, self.cur)
        self.cur.children.append(n)
        self.cur = n

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
            return
        if tag == "title":
            self.in_title = False
            return
        n = self.cur
        while n is not None and n.tag != "#root":
            if n.tag == tag:
                self.cur = n.parent or self.root
                return
            n = n.parent

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_title:
            self.title.append(data)
            return
        self.cur.children.append(data)


def _text(n: _Node, skip=None) -> str:
    """Testo del nodo. Iterativo (5/12): pagine con HTML malformato annidano oltre mille livelli e la versione
    ricorsiva andava in RecursionError (11 enti di foia-2026-12). Stesso ordine e stessi spazi della ricorsiva."""
    out: list[str] = []
    _SP = object()  # marcatore: uno spazio dopo un blocco
    stack: list = list(reversed(n.children))
    while stack:
        c = stack.pop()
        if c is _SP:
            out.append(" ")
        elif isinstance(c, str):
            out.append(c)
        elif skip is None or c not in skip:
            block = c.tag in _BLOCK
            if block:
                out.append(" ")
                stack.append(_SP)
            stack.extend(reversed(c.children))
    return _WS.sub(" ", "".join(out)).strip()


def _iter(n: _Node):
    stack = [n]
    while stack:
        x = stack.pop()
        yield x
        stack.extend(reversed([c for c in x.children if isinstance(c, _Node)]))


def _has_ancestor(n: _Node, tags: set[str]) -> bool:
    p = n.parent
    while p is not None:
        if p.tag in tags:
            return True
        p = p.parent
    return False


def _chrome_by_attr(n: _Node) -> bool:
    if (n.attrs.get("role") or "").lower() in _CHROME_ROLES:
        return True
    raw = f"{n.attrs.get('id', '')} {n.attrs.get('class', '')}".strip()
    if not raw:
        return False
    tokens = {t.lower() for t in re.split(r"[\s_-]+", raw) if t}
    if tokens & _CHROME_STRONG or _MAIN_MENU.search(raw):
        return True
    return bool(tokens & _CHROME_WEAK) and not tokens & _MAIN_TOKENS


def _page_header(n: _Node) -> bool:
    """<header> della pagina (banner), da saltare: fuori da main, article e section; dentro una section solo se ha
    role=banner o contiene una nav (l'header di una section è il titolo della sezione, cioè contenuto)."""
    if _has_ancestor(n, {"main", "article"}):
        return False
    if not _has_ancestor(n, {"section"}):
        return True
    return (n.attrs.get("role") or "").lower() == "banner" or any(
        x.tag == "nav" or (x.attrs.get("role") or "").lower() == "navigation" for x in _iter(n) if x is not n)


def _content(tree: _Tree) -> tuple[_Node, set, str]:
    """(radice del contenuto, nodi di contorno da saltare, ambito): <main> o role=main se c'è e ha testo, altrimenti
    il body; si saltano nav, aside, footer, l'header della pagina (`_page_header`) e i contenitori con id o classe di
    menu, intestazione, piè di pagina o briciole (mai un contenitore con più di metà del testo)."""
    mains = [n for n in _iter(tree.root) if n.tag == "main" or (n.attrs.get("role") or "").lower() == "main"]
    root, scope = tree.root, "body"
    if mains:
        best = max(mains, key=lambda n: len(_text(n)))
        if len(_text(best)) >= 80:
            root, scope = best, "main"
    total = max(1, len(_text(root)))
    chrome: set = set()
    for n in _iter(root):
        if n is root or n.tag in ("html", "body") or any(a in chrome for a in _ancestors(n, root)):
            continue
        if n.tag in _CHROME_TAGS or (n.tag == "header" and _page_header(n)):
            chrome.add(n)
        elif _chrome_by_attr(n) and len(_text(n)) <= total / 2:
            chrome.add(n)
    return root, chrome, scope


def _ancestors(n: _Node, stop: _Node):
    p = n.parent
    while p is not None and p is not stop:
        yield p
        p = p.parent


def _blocks(root: _Node, chrome: set) -> list[dict]:
    """Blocchi di testo del contenuto, in ordine: [{text, mailto, start, end}] (offset nel testo unito con «\\n»)."""
    blocks: list[dict] = []
    buf: list[str] = []
    mailto: list[str] = []

    def flush():
        t = _WS.sub(" ", "".join(buf)).strip()
        if t or mailto:
            blocks.append({"text": t, "mailto": list(mailto)})
        buf.clear()
        mailto.clear()

    # iterativo (5/12), come _text: HTML malformato annida oltre mille livelli
    _FLUSH = object()
    stack: list = list(reversed(root.children))
    while stack:
        c = stack.pop()
        if c is _FLUSH:
            flush()
            continue
        if isinstance(c, str):
            buf.append(c)
            continue
        if c in chrome:
            continue
        if c.tag == "a":
            h = c.attrs.get("href", "")
            if h.lower().startswith("mailto:"):
                mailto.append(unescape(h[7:].split("?")[0]).strip())
        if c.tag in _BLOCK:
            flush()
            stack.append(_FLUSH)
        stack.extend(reversed(c.children))
    flush()
    pos = 0
    for b in blocks:
        b["start"], b["end"] = pos, pos + len(b["text"])
        pos = b["end"] + 1
    return blocks


def _content_links(root: _Node, chrome: set, base: str) -> list[tuple[str, str]]:
    out = []
    for n in _iter(root):
        if n.tag != "a" or any(a in chrome for a in _ancestors(n, root.parent)) or n in chrome:
            continue
        href = unescape(n.attrs.get("href", "")).strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        try:
            out.append((_text(n)[:200], urljoin(base, href)))
        except ValueError:
            continue
    return out


def page_error(html: str) -> str:
    """Pagina d'errore servita con 200 (soft-404 o errore della piattaforma): not_found | error | ""."""
    tree = _parse(html)
    root, chrome, _ = _content(tree)
    return _page_error(tree, " ".join(b["text"] for b in _blocks(root, chrome)))


def _page_error(tree: "_Tree", body: str) -> str:
    """Titolo e h1 con le forme brevi («404», «not found»); il corpo, se corto, solo con frasi (SOFT_404_BODY)."""
    title = _WS.sub(" ", "".join(tree.title)).strip()
    heads = " ".join(_text(n) for n in _iter(tree.root) if n.tag == "h1")[:600]
    short = body if len(body) <= 1500 else ""
    for kind, rx, rx_body in (("not_found", SOFT_404, SOFT_404_BODY), ("error", ERROR_PAGE, ERROR_PAGE)):
        if rx.search(title) or rx.search(heads) or (short and rx_body.search(short)):
            return kind
    return ""


def _parse(html: str) -> _Tree:
    t = _Tree()
    try:
        t.feed(html or "")
        t.close()
    except Exception:  # noqa: BLE001 - HTML rotto: si tiene quello che si è letto
        pass
    return t


# --- ufficio, recapiti, ruoli ----------------------------------------------------------------------------------

def _clean_office(raw: str) -> str:
    name = NAME_CUT.sub("", raw).strip()[:90]
    if not name or MENU_OFFICE.match(name) or PROTOCOL_NUMBER.match(name) or GENERIC_OFFICE.match(name):
        return ""
    if re.fullmatch(r"(?:Ufficio|Servizio|Settore|Area|Direzione)\s*", name, re.I):
        return ""
    return name


def _office_mentions(text: str) -> list[tuple[int, int, str]]:
    out = []
    for m in OFFICE.finditer(text or ""):
        name = _clean_office(m.group(1))
        if name.lower().startswith("protocollo") and PROTOCOL_AFTER.match(text, m.end()):
            continue  # «Protocollo 12238/2022 del…»: numero di protocollo di un documento, non l'ufficio
        if name:
            out.append((m.start(), m.start() + len(name), name))
    return out


def office_name(text: str) -> str:
    """Ufficio indicato per le istanze: la menzione di un ufficio più vicina (entro 400 caratteri) a una parola
    d'azione (istanza, richiesta, presentare, rivolgersi...) dopo la prima occorrenza dell'accesso civico; così i
    menu di navigazione restano fuori. Senza nomi di persona né etichette di menu."""
    t = text or ""
    i = ACCESS_TEXT.search(t)
    start = max(0, (i.start() if i else 0) - 200)
    acts = [m.start() for m in ACTION.finditer(t, start)]
    best = None
    for s, _, name in _office_mentions(t[start:]):
        s += start
        d = min((abs(s - a) for a in acts), default=10 ** 6)
        if d <= 400 and (best is None or d < best[0]):
            best = (d, name)
    return best[1] if best else ""


def office_type(name: str, mailbox: str = "") -> str:
    """Tipo dell'ufficio indicato (OFFICE_TYPES) dal nome o, in mancanza, dalla casella del recapito."""
    if name:
        t = _office_type_of(name)
        if t != "other" or not mailbox:
            return t
    t = _office_type_of((mailbox or "").split("@")[0]) if mailbox else "other"
    return t if t != "other" else ("other" if name else "not_indicated")


def _office_type_of(s: str) -> str:
    low = (s or "").lower()
    if re.search(rf"accesso\s*civico|accessocivico|\bfoia\b|b{_U}rgerzugang", low):
        return "dedicated"
    # «Responsabile della trasparenza» è l'RPCT (l. 190/2012 art. 1 c. 7, ruoli unificati dal d.lgs. 97/2016)
    if re.search(r"\br\.?p\.?c\.?t\.?\b|prevenzione\s+della\s+corruzione|anticorruzione|antikorruption|"
                 r"transparenzverantwortlich|responsabile\s+(?:(?:della|per\s+la|alla|di)\s+)?trasparenza", low):
        return "rpct"
    if re.search(rf"\bu\.?r\.?p\.?\b|relazioni\s+con\s+il\s+pubblico|b{_U}rgerschalter|b{_U}rgerservice", low):
        return "urp"
    if re.search(r"protocoll|protokoll", low):
        return "protocol"
    if re.search(r"trasparenza|transparenz", low):
        return "dedicated"
    return "other"


def _contacts_in(text: str, extra: list[str] = ()) -> tuple[list[str], list[str], int]:
    """(PEC, email funzionali, numero di caselle nominative): le nominative contano come recapito, non si conservano."""
    joined = " ".join([text or "", *extra])
    pecs, mails = functional_emails(joined)
    every = {m.lower().strip(".") for m in EMAIL.findall(_deobfuscate(joined))}
    return pecs, mails, len(every - set(pecs) - set(mails))


ROLE = re.compile(r"(Segretari[oa]\s+(?:[Gg]enerale|[Cc]omunale)|Diret(?:tore|trice)\s+(?:[Gg]enerale|[Aa]mministrativ[oa]|"
                  r"[Ss]anitari[oa])|Dirigente\s+(?:[Ss]colastico|[Gg]enerale|del\s+[A-ZÀ-Üa-z][^.;:\n|]{2,40})|"
                  r"Sindac[oa]|Presidente|Rettore|Capo\s+(?:di\s+Gabinetto|del\s+Dipartimento)|"
                  r"Responsabile\s+(?:della\s+|per\s+la\s+)?prevenzione\s+della\s+corruzione(?:\s+e\s+(?:della|per\s+la)\s+"
                  r"trasparenza)?|\bR\.?P\.?C\.?T\.?\b|(?:Gemeinde|General)sekret\S{1,2}r(?:in)?|B\S{1,2}rgermeister(?:in)?|"
                  r"Generaldirektor(?:in)?)")


def _role_near(text: str, anchor: re.Pattern) -> dict:
    """Ruolo e recapito istituzionale vicino a un'ancora (RPCT, potere sostitutivo): solo il ruolo, mai il nome."""
    m = anchor.search(text or "")
    if not m:
        return {}
    win = text[m.start(): m.end() + NEAR_CHARS]
    r = ROLE.search(win, m.end() - m.start())
    pecs, mails = functional_emails(win)
    return {"role": NAME_CUT.sub("", r.group(1)).strip() if r else "", "contact": (pecs or mails or [""])[0]}


def _kind(text: str) -> str:
    for k, rx in KIND_RX:
        if rx.search(text or ""):
            return k
    return "unknown"


def _forms(links_: list[tuple[str, str]]) -> tuple[list[dict], str]:
    """(moduli da scaricare tipizzati, canale online): solo link, mai la sola parola «modulo» nel testo."""
    forms, online, seen = [], "", set()
    for t, u in links_:
        if NOT_FORM.search(t) or NOT_FORM.search(u.rsplit("/", 1)[-1]):
            continue
        is_file = bool(FORM_FILE.search(u))
        if (FORM_LINK_TEXT.search(t) or FORM_HREF.search(u)) and (is_file or FORM_LINK_TEXT.search(t)) \
                and not ONLINE_TEXT.search(t):
            if u not in seen:
                seen.add(u)
                forms.append({"url": u, "kind": _kind(f"{t} {u}"), "format": file_format(u) if is_file else "html",
                              "text": t[:120]})
        elif not online and not is_file and (ONLINE_TEXT.search(t) or ONLINE_HREF.search(u)):
            online = u
    return forms, online


def _subpages(links_: list[tuple[str, str]], base: str) -> list[dict]:
    """Sotto-pagine dell'accesso civico (semplice, generalizzato, documentale, riesame) fra i link dati: page_facts
    passa prima quelli del contenuto principale e poi gli altri della pagina, menu e piè di pagina compresi (alcune
    piattaforme elencano le sotto-pagine solo nel menu della sezione)."""
    here = base.split("#")[0].rstrip("/")
    out, seen = [], set()
    for t, u in links_:
        if FILE_EXT.search(u) or u.split("#")[0].rstrip("/") == here or _is_home(u) or u in seen:
            continue
        if NOT_FORM.search(t) or FORM_LINK_TEXT.search(t) or REGISTER_TEXT.search(t):
            continue
        if ACCESS_TEXT.search(t) or re.search(r"accesso\s+(?:documentale|agli\s+atti)|akteneinsicht", t, re.I):
            kind = _kind(t)
            if kind == "unknown" and not re.fullmatch(rf"\s*(?:accesso\s+civico|b{_U}rgerzugang)\s*", t, re.I):
                kind = "other_access"
            if kind != "unknown":
                seen.add(u)
                out.append({"kind": kind, "url": u, "text": t[:120]})
    return out


def _is_empty(blocks: list[dict]) -> bool:
    """Contenuto principale vuoto nell'HTML statico: meno di 80 caratteri e nessuna frase (≥ 3 parole chiuse da
    punteggiatura, o ≥ 6 parole); restano solo etichette e briciole (portlet o pagine riempite da JavaScript)."""
    if sum(len(b["text"]) for b in blocks) >= 80:
        return False
    for b in blocks:
        words = b["text"].split()
        if len(words) >= 6 or (len(words) >= 3 and re.search(r"[.!?;:]\s*$", b["text"])):
            return False
    return True


def _office_key(name: str) -> str:
    """Chiave per riconoscere lo stesso ufficio in due punti della pagina: il tipo, o il nome se il tipo è «altro»."""
    t = _office_type_of(name)
    return t if t != "other" else _WS.sub(" ", (name or "").lower()).strip()[:60]


TITLED_NAME = re.compile(r"\b((?:[Dd]ott|[Dd]r|[Ss]ig|[Ii]ng|[Aa]vv|[Pp]rof|[Gg]eom|[Rr]ag)\.?(?:ssa|ra)?\.?)\s*"
                         r"[A-ZÀ-Ü][\w'’-]+(?:\s+[A-ZÀ-Ü][\w'’-]+){0,2}")


def _redact(text: str) -> str:
    """Estratto del blocco senza dati personali (ENT-R41): caselle nominative e nomi preceduti da un titolo."""
    pecs, mails = functional_emails(text)
    keep = set(pecs) | set(mails)
    text = EMAIL.sub(lambda m: m.group(0) if m.group(0).lower().strip(".") in keep else "[casella nominativa]", text)
    return TITLED_NAME.sub(lambda m: m.group(1) + " [nome]", text)


def _anchors(text: str, titled: bool = False) -> list[int]:
    """Posizioni delle parole d'azione e delle menzioni dell'accesso civico nel testo del contenuto. Se il <title>
    parla di accesso civico e il contenuto è corto (≤ ANCHOR_CHARS), tutta la pagina è in tema: ancora in testa."""
    out = [m.start() for m in ACTION.finditer(text)] + [m.start() for m in ACCESS_TEXT.finditer(text)]
    return out + [0] if titled and len(text) <= ANCHOR_CHARS else out


def _pick_office(text: str, blocks: list[dict], titled: bool = False) -> dict:
    """Menzione d'ufficio scelta e recapiti associati (via): `block` se un recapito sta nello stesso blocco, `proximity`
    se entro 300 caratteri, `page` se il blocco dell'ufficio dice dove presentare la richiesta («va presentata al…»,
    fuori dal testo di legge e da riesame o potere sostitutivo) e il recapito sta altrove nel contenuto principale.
    In ogni caso l'ufficio deve essere legato alle richieste (foia-0.2.1): la menzione sta entro 400 caratteri da una
    parola d'azione (istanza, richiesta, presentare, rivolgersi, contattare…) o da «accesso civico» (`_anchors`),
    oppure lo stesso ufficio (stesso tipo, o stesso nome se il tipo è «altro») è menzionato così altrove nella pagina
    (il blocco dei contatti in fondo). Un ufficio qualsiasi con la sua email, lontano da ogni riferimento alle
    richieste, non è l'ufficio per l'accesso civico. A parità vince la più vicina a quelle parole; le citazioni
    dell'art. 5 c.3 («ufficio che detiene i dati… altro ufficio indicato») valgono meno e non prendono i recapiti della
    pagina."""
    acts = _anchors(text, titled)
    page_contacts = _contacts_in(text, [a for b in blocks for a in b["mailto"]])
    rank = {"block": 0, "proximity": 1, "page": 2, "": 3}
    best = None
    mentions = _office_mentions(text)
    dists = [min((abs(s - a) for a in acts), default=10 ** 6) for s, _, _ in mentions]
    anchored = {_office_key(n) for (_, _, n), d in zip(mentions, dists) if d <= ANCHOR_CHARS}
    for (s, e, name), d_act in zip(mentions, dists):
        blk = next((b for b in blocks if b["start"] <= s <= b["end"]), None)
        pecs, mails, pers = _contacts_in(blk["text"], blk["mailto"]) if blk else ([], [], 0)
        via = "block" if (pecs or mails or pers) else ""
        if not via:
            lo, hi = max(0, s - NEAR_CHARS), e + NEAR_CHARS
            near = [b for b in blocks if b["end"] >= lo and b["start"] <= hi]
            pecs, mails, pers = _contacts_in(text[lo:hi], [a for b in near for a in b["mailto"]])
            via = "proximity" if (pecs or mails or pers) else ""
        if d_act > ANCHOR_CHARS and (not via or _office_key(name) not in anchored):
            continue  # ufficio mai legato alle richieste: voce di menu, rubrica o testo generico, anche con recapito
        law = bool(LAW_QUOTE.search(text[max(0, s - 250): e + 250]))
        btxt = (blk or {}).get("text", "")
        if not via and not law and any(page_contacts) and DIRECTIVE.search(btxt) \
                and not OTHER_ROLE_CONTEXT.search(btxt):
            (pecs, mails, pers), via = page_contacts, "page"
        score = (rank[via], law, d_act)
        if best is None or score < best[0]:
            phone = PHONE.search(btxt if via == "block" else text[max(0, s - NEAR_CHARS): e + NEAR_CHARS])
            best = (score, {"office": name, "via": via, "pec": pecs[:3], "email": mails[:3], "personal": pers,
                            "phone": _WS.sub(" ", phone.group(1)).strip() if phone else "",
                            "text": _redact(btxt[:300] if via == "block" else text[max(0, s - 100): e + 200][:300]),
                            "law_quote": law})
    return best[1] if best else {}


def page_facts(html: str, base: str) -> dict:
    """Fatti della pagina «Accesso civico»: ufficio e recapiti nello stesso blocco del contenuto principale, tipo
    d'ufficio, moduli e canale online, potere sostitutivo e RPCT (ruolo e recapito), link al registro, sotto-pagine,
    pagina d'errore, confidenza per campo. Le chiavi del pilota restano; `pec`/`email` ora vengono dal contenuto
    principale (prima quelli del blocco dell'ufficio), quelli di header e piè di pagina stanno in `site_pec`/`site_email`."""
    tree = _parse(html)
    root, chrome, scope = _content(tree)
    blocks = _blocks(root, chrome)
    text = "\n".join(b["text"] for b in blocks)
    title = _WS.sub(" ", "".join(tree.title)).strip()
    pick = _pick_office(text, blocks, titled=bool(ACCESS_TEXT.search(title)))
    if _is_empty(blocks) and not pick.get("via"):  # una pagina corta con ufficio e recapito non è vuota
        scope = "empty"
    main_mailto = [a for b in blocks for a in b["mailto"]]
    pecs, mails = functional_emails(text + " " + " ".join(main_mailto))
    all_pecs, all_mails = functional_emails(text_of(html) + " " + " ".join(
        re.findall(r"mailto:([^\"'?>\s]+)", html or "", re.I)))
    office = pick.get("office", "") if pick.get("via") else (office_name(text) or pick.get("office", ""))
    block_pec, block_mail = pick.get("pec", []), pick.get("email", [])
    pecs = list(dict.fromkeys(block_pec + pecs))
    mails = list(dict.fromkeys(block_mail + mails))
    clinks = _content_links(root, chrome, base)
    forms, online = _forms(clinks)
    reg_url, reg_how = find_register_link(html, base)
    mentions = bool(ACCESS_TEXT.search(text) or ACCESS_TEXT.search(title))
    otype = office_type(office, (block_pec or block_mail or [""])[0])
    f = {"office_name": office, "pec": pecs[:3], "email": mails[:3],
         "form_url": (forms[0]["url"] if forms else online), "has_form": bool(forms or online),
         "has_substitute": bool(SUBSTITUTE.search(text)), "register_url": reg_url, "register_how": reg_how,
         "register_inline": bool(REGISTER_TEXT.search(text)) and not reg_url,
         "mentions_access": mentions,
         # chiavi aggiunte dalla foia-0.2
         "content_scope": scope, "page_error": _page_error(tree, text), "office_type": otype,
         "contact_block": {k: pick.get(k) for k in ("via", "pec", "email", "personal", "phone", "text", "law_quote")}
         if pick.get("via") else {},
         "site_pec": [a for a in all_pecs if a not in pecs][:3], "site_email": [a for a in all_mails if a not in mails][:3],
         "forms": forms[:10], "online_channel_url": online,
         "rpct": _role_near(text, RPCT_TEXT), "substitute": _role_near(text, SUBSTITUTE),
         "subpage_links": _subpages(clinks + [x for x in links(html, base) if x not in clinks], base)}
    f["fields"] = field_confidence(f)
    return f


def field_confidence(facts: dict, ipa_pecs: set[str] | frozenset = frozenset()) -> dict:
    """Confidenza per campo: {campo: {value, via, level, confidence}}. Una PEC che coincide con una PEC IPA dell'ente
    (ente, AOO o UO: ENT-R34) sale a «high» per l'instradamento; la PEC del solo piè di pagina resta «low» e non vale
    per l'obbligo. `confidence` è il valore a priori del livello (PRIOR_CONFIDENCE) finché non c'è la calibrazione."""
    out: dict = {}
    ipa = {p.lower() for p in ipa_pecs}

    def put(field, value, via, level):
        if value:
            out[field] = {"value": value, "via": via, "level": level, "confidence": PRIOR_CONFIDENCE[level]}
    cb = facts.get("contact_block") or {}
    via = cb.get("via", "")
    level = LEVEL_BY_VIA.get(via, "low")  # block = high, proximity = medium, page (o nessuna) = low
    put("office_name", facts.get("office_name", ""), via or "page", level)
    put("office_type", facts.get("office_type", "") if facts.get("office_name") else "", via or "page", level)
    for kind in ("pec", "email"):
        vals = cb.get(kind) or []
        if vals:
            v = vals[0]
            # un recapito associato all'ufficio solo a livello di pagina resta «low» (sotto la soglia ENT-R52),
            # salvo che coincida con una PEC IPA dell'ente (ENT-R34)
            put(f"office_{kind}", v, "ipa_match" if v in ipa else via, "high" if v in ipa else level)
        elif kind == "pec" and facts.get("site_pec"):
            v = facts["site_pec"][0]
            put("office_pec", v, "ipa_match" if v in ipa else "site_chrome", "high" if v in ipa else "low")
    put("office_phone", cb.get("phone", ""), via, "medium")
    put("online_channel", facts.get("online_channel_url", ""), "page", "medium")
    for fm in facts.get("forms") or []:
        if fm.get("kind") in ("simple", "generalized") and f"form_{fm['kind']}" not in out:
            put(f"form_{fm['kind']}", fm["url"], "page", "high" if FORM_FILE.search(fm["url"]) else "medium")
    for key in ("rpct", "substitute"):
        r = facts.get(key) or {}
        put(f"{key}_role", r.get("role", ""), "proximity", "medium")
        c = r.get("contact", "")
        put(f"{key}_contact", c, "ipa_match" if c in ipa else "proximity", "high" if c in ipa else "medium")
    put("register_url", facts.get("register_url", ""), facts.get("register_how") or "page",
        "high" if facts.get("register_how") == "link_text" else "medium")
    return out


def outcome_detail(at_measurable: bool, access_found: bool, facts: dict | None) -> dict:
    """{outcome, missing, reason}. Conforme se c'è un ufficio indicato e almeno un recapito (PEC, email funzionale o
    casella istituzionale nominativa, che si conta ma non si conserva) nel contenuto principale: nel blocco
    dell'ufficio, entro 300 caratteri o altrove nella pagina; i recapiti del solo header o piè di pagina non bastano.
    Altrimenti candidato. Pagina d'errore o fuori tema: non trovato; errore tecnico o contenuto vuoto nell'HTML
    statico: non decidibile. I fatti del pilota (senza le chiavi nuove) si leggono come allora."""
    if not at_measurable:
        return {"outcome": NOT_DECIDABLE, "missing": [], "reason": "at_not_measurable"}
    if not access_found:
        return {"outcome": NOT_FOUND, "missing": [], "reason": "access_link_not_found"}
    f = facts or {}
    err = f.get("page_error", "")
    if err == "not_found":
        return {"outcome": NOT_FOUND, "missing": [], "reason": "access_page_soft_404"}
    if err == "error":
        return {"outcome": NOT_DECIDABLE, "missing": [], "reason": "access_page_error"}
    if f.get("content_scope") == "empty":
        return {"outcome": NOT_DECIDABLE, "missing": [], "reason": "content_empty"}
    if f.get("mentions_access") is False:
        return {"outcome": NOT_FOUND, "missing": [], "reason": "access_page_off_topic"}
    if "contact_block" in f:
        cb = f.get("contact_block") or {}
        contact = bool(cb.get("pec") or cb.get("email") or cb.get("personal"))
    else:  # fatti del pilota 0.1
        contact = bool(f.get("pec") or f.get("email"))
    missing = [k for k, ok in (("office", bool(f.get("office_name"))), ("contacts", contact),
                               ("form_or_modalities", bool(f.get("has_form"))),
                               ("substitute_power", bool(f.get("has_substitute")))) if not ok]
    if f.get("office_name") and contact:
        return {"outcome": COMPLIANT, "missing": missing, "reason": "office_with_contacts"}
    reason = "office_not_recognised" if not f.get("office_name") else "contacts_not_in_content"
    return {"outcome": OFFICE_MISSING_CANDIDATE, "missing": missing, "reason": reason}


def outcome(at_measurable: bool, access_found: bool, facts: dict | None) -> tuple[str, list[str]]:
    """(esito legale, elementi mancanti): vedi outcome_detail."""
    d = outcome_detail(at_measurable, access_found, facts)
    return d["outcome"], d["missing"]


# --- registro --------------------------------------------------------------------------------------------------

def latest_date(text: str, today: date) -> str:
    """Data più recente (ISO) tra quelle leggibili nel testo, non successiva a oggi; "" se nessuna."""
    found = _dates(text, today, skip_page_dates=False)
    return max(found).isoformat() if found else ""


def latest_entry_date(text: str, today: date) -> str:
    """Come latest_date, ma senza le date di servizio della pagina («aggiornato il», «pubblicato il», «data di
    pubblicazione»…): servono le date delle voci del registro (richiesta o decisione), non quella della pagina."""
    found = _dates(text, today, skip_page_dates=True)
    return max(found).isoformat() if found else ""


def _dates(text: str, today: date, skip_page_dates: bool) -> list[date]:
    t = text or ""
    found = []

    def add(m, y, mo, d):
        if skip_page_dates and PAGE_DATE_CONTEXT.search(t[max(0, m.start() - 60): m.start()]):
            return
        try:
            found.append(date(y, mo, d))
        except ValueError:
            pass
    for rx, conv in DATE_PATTERNS:
        for m in rx.finditer(t):
            add(m, *conv(m))
    for m in MONTH_DATE.finditer(t):
        add(m, int(m[3]), MONTHS[m[2].lower()], int(m[1]))
    for m in MONTH_DATE_DE.finditer(t):
        mo = MONTHS_DE.get(m[2].lower(), 3 if m[2].lower().startswith("m") else 0)
        add(m, int(m[3]), mo, int(m[1]))
    return [d for d in found if date(2013, 1, 1) <= d <= today]


def register_state(register_found: bool, last: str, today: date) -> str:
    if not register_found:
        return REGISTER_MISSING
    if not last:
        return REGISTER_UNDATED
    return REGISTER_STALE if (today - date.fromisoformat(last)).days > STALE_DAYS else REGISTER_PRESENT


# --- partenza, host, blocchi -----------------------------------------------------------------------------------

def at_root(url: str) -> str:
    """Radice della sezione AT: il percorso fino al segmento che contiene «trasparen»; vuoto se è già la radice."""
    p = urlsplit(url or "")
    segs = [s for s in (p.path or "").split("/") if s]
    for i, s in enumerate(segs):
        if "trasparen" in s.lower():
            root = f"{p.scheme}://{p.netloc}/" + "/".join(segs[:i + 1]) + "/"
            return "" if root.rstrip("/") == url.split("?")[0].split("#")[0].rstrip("/") else root
    return ""


def host(url: str) -> str:
    return (urlsplit(url or "").hostname or "").lower()


def host_block_signal(result: dict) -> str:
    """Segnale di stop per l'host (ENT-R13) da un risultato di `checks.curl`: rate (429), forbidden (403), captcha
    (firma CAPTCHA) o ""; il crawler sospende l'host per HOST_BLOCK_DAYS giorni e non risolve mai CAPTCHA."""
    status = result.get("status")
    if any("CAPTCHA" in str(f).upper() for f in result.get("firme") or []):
        return "captcha"
    if status == 429:
        return "rate"
    if status == 403:
        return "forbidden"
    return ""


# --- punto d'innesto dell'estrazione con modello linguistico (spec open data § 5, ACO 06 § 3) ------------------
# Le regole vengono prima; il modello si usa solo sul residuo, solo su pagine già archiviate (sha256), con modello e
# prompt registrati, e la sua estrazione ha confidenza «low»: non decide mai l'esito e non instrada da sola (ENT-R31).
# Il passaggio non è attivo: lo aggiunge il pacchetto W1-8b (PROBING P6).
LLM_FIELDS = ("office_name", "office_pec", "office_email", "rpct_role", "rpct_contact", "substitute_role",
              "substitute_contact", "online_channel")


def llm_residual(facts: dict) -> list[str]:
    """Campi che le regole non hanno risolto nel contenuto principale di una pagina dell'accesso civico leggibile
    (assenti, o presi solo da header e piè di pagina): il residuo per il modello."""
    if facts.get("page_error") or facts.get("content_scope") == "empty" or facts.get("mentions_access") is False:
        return []
    fields = facts.get("fields") or {}
    return [k for k in LLM_FIELDS if k not in fields or fields[k].get("via") == "site_chrome"]


HONORIFIC = re.compile(r"^\s*(?:dott(?:\.?ssa|oressa)?|dr|sig(?:\.?ra|nora|\.?na)?|ing|avv|prof(?:\.?ssa)?|geom|rag|"
                       r"arch|on)\b\.?", re.I)
PERSON_NAME = re.compile(r"[A-ZÀ-Ü][a-zà-ÿ'’]+(?:\s+[A-ZÀ-Ü][a-zà-ÿ'’]+){1,3}|[A-ZÀ-Ü'’]{2,}(?:\s+[A-ZÀ-Ü'’]{2,}){1,3}")
OFFICE_WORD = re.compile(r"ufficio|servizio|settore|area|direzione|segreteria|sportello|\burp\b|protocollo|"
                         r"responsabile|segretari|dirigente|sindac|presiden|rettore|diret|\bcapo\b|unit[àa]|rpct|"
                         r"trasparenza|anticorruzione|\bamt\b|sekret|b\S{1,2}rger|protokoll|gemeinde", re.I)


def looks_like_person(s: str) -> bool:
    """Valore con forma di nome di persona: titolo in testa («Dott.», «Sig.ra») o due-quattro parole con l'iniziale
    maiuscola (o tutte maiuscole) senza parole d'ufficio o di ruolo."""
    s = (s or "").strip()
    return bool(HONORIFIC.match(s)) or (bool(PERSON_NAME.fullmatch(s)) and not OFFICE_WORD.search(s))


def _role_only(v: str) -> str:
    """Solo il ruolo (ROLE) da un valore che può contenere un nome; "" se resta solo un nome (ENT-R41)."""
    r = ROLE.search(v)
    if r:
        return NAME_CUT.sub("", r.group(1)).strip()
    v = NAME_CUT.sub("", v).strip()
    return "" if not v or looks_like_person(v) else v


def merge_llm(facts: dict, extracted: dict, model: str, prompt_sha256: str, page_sha256: str) -> dict:
    """Fatti con i campi proposti dal modello (solo quelli del residuo), via «llm» e livello «low»; l'esito non cambia.
    Si tengono solo ruoli e caselle funzionali (ENT-R41): dei ruoli resta il ruolo senza il nome, il nome dell'ufficio
    passa per gli stessi filtri delle regole, e un valore con forma di nome di persona si scarta."""
    out = {**facts, "fields": dict(facts.get("fields") or {})}
    for k in llm_residual(facts):
        v = (extracted or {}).get(k)
        if not v or not isinstance(v, str):
            continue
        if k.endswith(("_pec", "_email", "_contact")):
            pecs, mails = functional_emails(v)
            v = (pecs or mails or [""])[0]
        elif k.endswith("_role"):
            v = _role_only(v)
        elif k == "office_name":
            v = _clean_office(v)
            v = "" if looks_like_person(v) else v
        if v:
            out["fields"][k] = {"value": v[:200], "via": "llm", "level": "low", "confidence": PRIOR_CONFIDENCE["low"]}
    out["llm"] = {"model": model, "prompt_sha256": prompt_sha256, "page_sha256": page_sha256}
    return out
