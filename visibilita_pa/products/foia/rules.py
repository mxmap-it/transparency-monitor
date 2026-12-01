"""Regole di estrazione della misura sperimentale dell'accesso civico (foia-pilot-0.1, docs/FOIA-PILOT.md).

Funzioni pure, senza rete: link alla sottosezione «Accesso civico», link al registro degli accessi, contatti
(PEC ed email istituzionali), ufficio, modulo, potere sostitutivo, data dell'ultima voce del registro, esiti.
Base normativa: normativa/FOIA-ACCESSO-CIVICO.md.

Dati personali: si tengono solo caselle funzionali (PEC, o email il cui nome locale non sembra «nome.cognome»);
del registro si tiene solo la data più recente, non il contenuto; il nome dell'ufficio si ferma prima di eventuali
nomi di persona («dott.», «sig.», due puntini).
"""
from __future__ import annotations

import re
from datetime import date
from html import unescape
from urllib.parse import urljoin, urlsplit

METHOD = "foia-pilot-0.1"

# esiti (asse legale) e stato del registro (asse soft law, contato a parte)
COMPLIANT, OFFICE_MISSING = "foia_compliant", "foia_office_missing"
NOT_FOUND, NOT_DECIDABLE = "foia_not_found", "foia_not_decidable"
OUTCOMES = (COMPLIANT, OFFICE_MISSING, NOT_FOUND, NOT_DECIDABLE)
REGISTER_PRESENT, REGISTER_MISSING = "foia_register_present", "foia_register_missing"
REGISTER_STALE, REGISTER_UNDATED = "foia_register_stale", "foia_register_undated"
REGISTER_STATES = (REGISTER_PRESENT, REGISTER_MISSING, REGISTER_STALE, REGISTER_UNDATED)
STALE_DAYS = 183  # «almeno ogni sei mesi» (LG ANAC 1309/2016 § 9)
LABELS = {
    COMPLIANT: "ufficio per l'accesso civico indicato, con recapiti",
    OFFICE_MISSING: "pagina dell'accesso civico senza ufficio o recapiti (omessa pubblicazione)",
    NOT_FOUND: "sottosezione «Accesso civico» non trovata nella sezione AT (da verificare)",
    NOT_DECIDABLE: "sezione AT non misurabile",
    REGISTER_PRESENT: "registro degli accessi aggiornato negli ultimi sei mesi",
    REGISTER_MISSING: "registro degli accessi assente (raccomandazione ANAC non seguita)",
    REGISTER_STALE: "registro degli accessi fermo da più di sei mesi (raccomandazione ANAC non seguita)",
    REGISTER_UNDATED: "registro degli accessi presente, data dell'ultima voce non leggibile",
}

_A = re.compile(r"<a\b[^>]*?href\s*=\s*[\"']?([^\"' >]+)[^>]*>(.*?)</a>", re.I | re.S)
_TAGS = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")
ACCESS_TEXT = re.compile(r"accesso\s+civico|accesso\s+generalizzato|\bfoia\b", re.I)
ACCESS_HREF = re.compile(r"accesso[-_ ]?civico|accessocivico|accesso[-_]generalizzato|/foia\b", re.I)
OTHER_TEXT = re.compile(r"^\s*altri\s+contenuti", re.I)
OTHER_HREF = re.compile(r"altri[-_]?contenuti", re.I)
REGISTER_TEXT = re.compile(r"registro\s+(?:degli\s+|delle\s+)?(?:accessi|richieste\s+di\s+accesso|istanze)", re.I)
REGISTER_HREF = re.compile(r"registro[-_]?(?:degli[-_]?)?accessi|registrodegliaccessi|registro[-_]accesso", re.I)
FORM_TEXT = re.compile(r"\b(modul[oi]|modell[oi]|fac[-\s]?simile|istanza\s+online|richiedi|presenta\s+(?:una\s+)?"
                       r"(?:richiesta|istanza))\b", re.I)
SUBSTITUTE = re.compile(r"potere\s+sostitutivo|titolare\s+del\s+potere", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PEC_DOMAIN = re.compile(r"(^|\.)(pec|legalmail|postacert|cert|certmail|pecmail|cgn\.legalmail|actaliscertymail|"
                        r"arubapec|sicurezzapostale|postecert|pcert|asmepec|gigapec|mypec)\.|pec\.", re.I)
PERSONAL_LOCAL = re.compile(r"^[a-z]+[._-][a-z]+\d*$", re.I)  # nome.cognome
FUNCTIONAL_HINT = re.compile(r"(protocollo|urp|segreteria|ufficio|info|trasparenza|anticorruzione|accesso|"
                             r"rpct|direzione|affari|generali|comune|amministrazione|pec|posta|mail|servizi)", re.I)
OFFICE = re.compile(r"\b(Ufficio\s+[A-ZÀ-Üa-z][^.;:\n<>()]{2,80}|Ufficio\s+Relazioni\s+con\s+il\s+Pubblico|"
                    r"\bU\.?R\.?P\.?\b|Responsabile\s+(?:della\s+|per\s+la\s+)?(?:prevenzione\s+della\s+corruzione"
                    r"(?:\s+e\s+(?:della|per\s+la)\s+trasparenza)?|trasparenza|anticorruzione)|\bR\.?P\.?C\.?T\.?\b|"
                    r"Segreteria\s+[Gg]enerale|Segretari[oa]\s+(?:[Gg]enerale|[Cc]omunale)|"
                    r"(?:Ufficio\s+)?Protocollo(?:\s+[Gg]enerale)?|Settore\s+[A-ZÀ-Ü][^.;:\n<>()]{2,60}|"
                    r"Servizio\s+[A-ZÀ-Ü][^.;:\n<>()]{2,60}|Area\s+[A-ZÀ-Ü][^.;:\n<>()]{2,60}|"
                    r"Direzione\s+[A-ZÀ-Ü][^.;:\n<>()]{2,60})")
ACTION = re.compile(r"istanz|richiest|present|inoltr|rivolg|indirizz|trasmess|competent", re.I)
NAME_CUT = re.compile(r"\s*(?:[-–—,]|\bdott\.?|\bdr\.?|\bsig\.?|\bing\.?|\bavv\.?|\bprof\.?|\bresponsabile:).*$", re.I)
FILE_EXT = re.compile(r"\.(pdf|xlsx?|ods|odt|csv|docx?|zip)(?:$|[?#])", re.I)
DATE_PATTERNS = [
    (re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](20\d{2})\b"), lambda m: (int(m[3]), int(m[2]), int(m[1]))),
    (re.compile(r"\b(20\d{2})-(\d{2})-(\d{2})\b"), lambda m: (int(m[1]), int(m[2]), int(m[3]))),
]
MONTHS = {m: i + 1 for i, m in enumerate(["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
                                          "agosto", "settembre", "ottobre", "novembre", "dicembre"])}
MONTH_DATE = re.compile(r"\b(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s+(20\d{2})\b", re.I)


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


def find_access_link(html: str, base: str) -> tuple[str, str]:
    """(URL, come) del link alla sottosezione «Accesso civico»: testo, poi URL. come: link_text | link_href."""
    cands = []
    here = base.split("#")[0].rstrip("/")
    for t, u in links(html, base):
        if REGISTER_TEXT.search(t) or REGISTER_HREF.search(u):
            continue
        if (urlsplit(u).path or "/") == "/" or u.split("#")[0].rstrip("/") == here:
            continue  # link alla home o alla pagina stessa (banner, menu): non è la sottosezione
        if ACCESS_TEXT.search(t) and not FILE_EXT.search(u):
            cands.append((0 if re.fullmatch(r"\s*accesso\s+civico\s*", t, re.I) else 1, "link_text", u))
        elif ACCESS_HREF.search(u) and not FILE_EXT.search(u):
            cands.append((2, "link_href", u))
    return _best(cands)


def find_other_contents_link(html: str, base: str) -> str:
    """URL della sottosezione «Altri contenuti» (dove sta, di norma, l'accesso civico)."""
    for t, u in links(html, base):
        if OTHER_TEXT.search(t) or (OTHER_HREF.search(u) and not FILE_EXT.search(u)):
            return u
    return ""


def find_register_link(html: str, base: str) -> tuple[str, str]:
    cands = []
    for t, u in links(html, base):
        if REGISTER_TEXT.search(t):
            cands.append((0, "link_text", u))
        elif REGISTER_HREF.search(u):
            cands.append((1, "link_href", u))
    return _best(cands)


def file_format(url: str, content_type: str = "") -> str:
    m = FILE_EXT.search(url or "")
    if m:
        return m.group(1).lower()
    ct = (content_type or "").lower()
    for k, v in (("pdf", "pdf"), ("spreadsheetml", "xlsx"), ("ms-excel", "xlsx"), ("opendocument.spreadsheet", "ods"),
                 ("csv", "csv"), ("html", "html")):
        if k in ct:
            return v
    return "html" if url else ""


def is_pec(addr: str) -> bool:
    return bool(PEC_DOMAIN.search(addr.split("@", 1)[-1]))


def functional_emails(text: str) -> tuple[list[str], list[str]]:
    """(PEC, email istituzionali funzionali) nel testo; le caselle «nome.cognome» non PEC si scartano."""
    pecs, mails = [], []
    for a in dict.fromkeys(m.lower().strip(".") for m in EMAIL.findall(text or "")):
        local = a.split("@", 1)[0]
        if is_pec(a):
            pecs.append(a)
        elif not PERSONAL_LOCAL.fullmatch(local) or FUNCTIONAL_HINT.search(local):
            mails.append(a)
    return pecs, mails


def office_name(text: str) -> str:
    """Ufficio indicato per le istanze: la menzione di un ufficio più vicina (entro 400 caratteri) a una parola
    d'azione (istanza, richiesta, presentare, rivolgersi...) dopo la prima occorrenza dell'accesso civico; così i
    menu di navigazione restano fuori. Senza nomi di persona."""
    t = text or ""
    i = ACCESS_TEXT.search(t)
    start = max(0, (i.start() if i else 0) - 200)
    acts = [m.start() for m in ACTION.finditer(t, start)]
    best = None
    for m in OFFICE.finditer(t, start):
        d = min((abs(m.start() - a) for a in acts), default=10 ** 6)
        if d <= 400 and (best is None or d < best[0]):
            best = (d, m)
    if not best:
        return ""
    return NAME_CUT.sub("", best[1].group(1)).strip()[:90]


def latest_date(text: str, today: date) -> str:
    """Data più recente (ISO) tra quelle leggibili nel testo, non successiva a oggi; "" se nessuna."""
    found = []
    for rx, conv in DATE_PATTERNS:
        for m in rx.finditer(text or ""):
            try:
                found.append(date(*conv(m)))
            except ValueError:
                continue
    for m in MONTH_DATE.finditer(text or ""):
        try:
            found.append(date(int(m[3]), MONTHS[m[2].lower()], int(m[1])))
        except ValueError:
            continue
    found = [d for d in found if date(2013, 1, 1) <= d <= today]
    return max(found).isoformat() if found else ""


def page_facts(html: str, base: str) -> dict:
    """Fatti della pagina «Accesso civico»: ufficio, recapiti, modulo, potere sostitutivo, link al registro."""
    t = text_of(html)
    pecs, mails = functional_emails(t + " " + " ".join(re.findall(r"mailto:([^\"'?>\s]+)", html or "", re.I)))
    form = next((u for tx, u in links(html, base) if FORM_TEXT.search(tx) or re.search(r"modul|modell", u, re.I)), "")
    reg_url, reg_how = find_register_link(html, base)
    return {"office_name": office_name(t), "pec": pecs[:3], "email": mails[:3],
            "form_url": form, "has_form": bool(form) or bool(re.search(r"\bmodul[oi]\b", t, re.I)),
            "has_substitute": bool(SUBSTITUTE.search(t)), "register_url": reg_url, "register_how": reg_how,
            "register_inline": bool(REGISTER_TEXT.search(t)) and not reg_url,
            "mentions_access": bool(ACCESS_TEXT.search(t))}


def outcome(at_measurable: bool, access_found: bool, facts: dict | None) -> tuple[str, list[str]]:
    """(esito legale, elementi mancanti). Conforme se c'è un ufficio con almeno un recapito (PEC o email)."""
    if not at_measurable:
        return NOT_DECIDABLE, []
    if not access_found:
        return NOT_FOUND, []
    f = facts or {}
    contact = bool(f.get("pec") or f.get("email"))
    missing = [k for k, ok in (("office", bool(f.get("office_name"))), ("contacts", contact),
                               ("form_or_modalities", bool(f.get("has_form"))),
                               ("substitute_power", bool(f.get("has_substitute")))) if not ok]
    return (COMPLIANT if f.get("office_name") and contact else OFFICE_MISSING), missing


def register_state(register_found: bool, last: str, today: date) -> str:
    if not register_found:
        return REGISTER_MISSING
    if not last:
        return REGISTER_UNDATED
    return REGISTER_STALE if (today - date.fromisoformat(last)).days > STALE_DAYS else REGISTER_PRESENT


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
