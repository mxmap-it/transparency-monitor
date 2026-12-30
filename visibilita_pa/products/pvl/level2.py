"""PVL level 2 — quality of the documenti_di_gara_link: C5 (the link leads to the act of the specific procedure, not
to a home or a generic list) and C6 (the documents are there), with deterministic rules (METODO «PVL livello 2»,
method pvl-L2-0.3; 0.2 and 0.1 of 2/12: script links not read in 0.1; SPECIFICA §3.1, ROADMAP R5.1-R5.2).

D5 decided by Fabio on 2/12/2026 (proposal A, decisions/pending-2026-12/d05-pvl-level2.md):
- (a) «C5 statica» (pvl-L2-0.3): a link shared by different procedures that points to ANAC's generic open-data
  dashboard (`dati.anticorruzione.it/superset/dashboard/appalti`, or the CIG detail with a placeholder instead of a
  CIG, `?cig=CODICECIG`) is a generic link, C5 [I] (`static_c5`, reason `anac_generic_dashboard`); for calls for
  tender art. 88 c.1 d.lgs. 36/2023 [V] asks for the link where the documents are, for award notices and direct
  awards C5 stays [I] and is presented as a «rilievo»;
- (b) a language-model pass on the residue the rules do not decide is approved, on archived pages only, with model
  and prompt registered with the method version and a human sample that declares the error rate: not implemented
  yet, the residue stays `not_decidable` until then;
- (c) publication threshold (`PUBLISH_MIN_PRECISION`, `PUBLISH_MIN_SAMPLE`): no C5 or C6 outcome in public below
  95% precision on a stratified human sample of at least 200 cases (`publishable`).
No full run without D8. What a rule cannot decide stays `not_decidable`, with the reason.

    python -m visibilita_pa.products.pvl.level2 sample   --run R --seed S [--size 3000] [--busy-entities F.json]
    python -m visibilita_pa.products.pvl.level2 supplement --run R      # replaces URLs found busy at measure time
    python -m visibilita_pa.products.pvl.level2 measure  --run R [--parallel 16] [--limit N] [--retry-dns]
    python -m visibilita_pa.products.pvl.level2 revisit  --run R          # documents/tabs missed by an older rule
    python -m visibilita_pa.products.pvl.level2 classify --run R          # offline: archived bodies -> C5, C6
    python -m visibilita_pa.products.pvl.level2 export   --run R
    python -m visibilita_pa.products.pvl.level2 review   --run R --characteristic c5|c6 --set dev|eval [--n 100]
                                                           # eval: 100 decided cases, 50 per class, blind
    python -m visibilita_pa.products.pvl.level2 evaluate --run R --set eval
    python -m visibilita_pa.products.pvl.level2 show     --run R --review F.csv [--offset 0 --n 20]   # cards, blind
    python -m visibilita_pa.products.pvl.level2 status   --run R
    python -m visibilita_pa.products.pvl.level2 verify-warc --run R    # every C6 «present» read back from the WARC

Network (measure): the server only, the shared Pacer (>= 5 s per target IP, all processes), the same client as level 1
(curl, browser User-Agent with the project URL). Every page goes through `checks.curl`, which archives the trace with
the body; pages and downloaded documents also go into a WARC file (core/warc.py), the C6 evidence. At most
MAX_DOCS documents per page, MAX_DOC_BYTES each, and one sub-page («Documentazione») when the page has no documents.
`--busy-entities`: target IPs of a job that does not use the shared Pacer are left out (the AT run full-2026-12
started before W1-0), at sampling time and again before every request (`skipped_busy_ip`).
State on disk (SQLite in lavoro/pvl-level2/), restartable: `measure` only does what is missing.
"""
from __future__ import annotations

import argparse
import codecs
import csv
import ipaddress
import gzip
import hashlib
import json
import math
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from visibilita_pa.core import origins, scanner, warc  # noqa: E402
from visibilita_pa.core.common import ARCHIVE_DIR, ROOT, UA_BROWSER, now_utc, store_blob  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.core.probes import checks  # noqa: E402
from visibilita_pa.products.pvl.dedup import INVALID, normalise, url_id  # noqa: E402

METHOD = "pvl-L2-0.3"
SCHEMA = "visibilita-pa.pvl.level2/0.1"
WORK = Path(os.environ.get("PVL_L2_WORK", ROOT / "lavoro" / "pvl-level2"))
LEVEL1 = ROOT / "lavoro" / "pvl-level1" / "2026-11-pvl" / "level1.csv"
LINK_CIG = Path(os.path.expanduser("~mxmap.it")) / "analisi-spesa-ict" / "lavoro" / "pvl" / "link_cig.csv"
CIG_DIR = Path(os.path.expanduser("~mxmap.it")) / "analisi-spesa-ict" / "lavoro" / "cig_completo"
UA = UA_BROWSER  # same client as level 1 (pvl-L1): WAFs filter on the User-Agent too

MAX_DOCS = 2
MAX_DOC_BYTES = 15_000_000
MAX_PAGE_BYTES = 20_000_000  # page bodies: curl stops there (rc 63); checks.curl keeps the body in memory
DOC_TIMEOUT, CONNECT_TIMEOUT = 90, 15
DNS_RETRY_PAUSE = 5
MAX_CIGS_PER_URL = 500       # CIGs kept per URL for the matching (the count is always the full one)
MAX_OBJECTS_PER_URL = 40     # distinct objects compared with the page
IP_CAP = 10                  # sampled URLs per target IP
FOREIGN_LIST = 3             # >= 3 CIGs of other procedures and none of ours: a list
FOREIGN_MANY = 10            # >= 10 CIGs of other procedures: list-like even with ours
# D5 (c): publication threshold of C5 and C6, on a stratified human sample
PUBLISH_MIN_PRECISION = 0.95
PUBLISH_MIN_SAMPLE = 200
# D5 (a), «C5 statica»: ANAC's generic open-data dashboard, and the CIG detail with a placeholder instead of a CIG
ANAC_HOST = "dati.anticorruzione.it"
ANAC_GENERIC_PATHS = ("/superset/dashboard/appalti",)
ANAC_CIG_DETAIL = "/superset/dashboard/dettaglio_cig"
RX_CIG = re.compile(r"^[0-9A-Z]{10}$")

# --- strata of the sample (priority order: the first that applies) ---------------------------------------------------
STRATA = ("document", "home", "shared_10", "shared_2", "template", "single")
ALLOCATION = {"document": 150, "home": 300, "shared_10": 450, "shared_2": 600, "template": 900, "single": 600}
DOC_CONTENT_TYPES = re.compile(r"pdf|zip|pkcs7|octet-stream|msword|officedocument|opendocument|rtf|x-7z|rar", re.I)

# --- outcomes -----------------------------------------------------------------------------------------------------
C5_OUTCOMES = {
    "specific": "il link porta alla pagina (o all'atto) della procedura",
    "generic": "il link porta a una home, a una sezione o a un elenco, non alla procedura",
    "not_decidable": "le regole deterministiche non decidono (residuo per D5)",
}
C6_OUTCOMES = {
    "present": "documenti della procedura scaricabili dal link",
    "absent": "pagina della procedura senza documenti scaricabili",
    "not_decidable": "le regole deterministiche non decidono",
    "not_assessed": "C6 non si valuta: il link non porta alla procedura (C5 non «specific»)",
}
PAGE_OUTCOMES = ("page_ok", "page_error", "skipped_busy_ip")

# --- text and link rules ------------------------------------------------------------------------------------------
RX_CIG_ANY = re.compile(r"(?<![0-9A-Za-z])([0-9A-Fa-f]{10}|[Zz][0-9A-Fa-f]{9})(?![0-9A-Za-z])")
RX_CIG_UPPER = re.compile(r"(?<![0-9A-Za-z])([0-9A-F]{10}|Z[0-9A-F]{9})(?![0-9A-Za-z])")
RX_TAGS = re.compile(r"<[^>]+>")
RX_WS = re.compile(r"\s+")
RX_DROP = re.compile(r"(?is)<(script|style|noscript|template|select|svg|head)\b.*?</\1\s*>")
RX_COMMENT = re.compile(r"(?s)<!--.*?-->")
RX_A = re.compile(r"(?is)<a\b([^>]*)>(.*?)</a\s*>")
RX_HREF = re.compile(r"""(?is)\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""")
RX_ONCLICK = re.compile(r"""(?is)\bonclick\s*=\s*(?:"([^"]*)"|'([^']*)')""")
RX_QUOTED_URL = re.compile(r"""['"]((?:https?://|/)[^'"\s]+)['"]""")
RX_TITLE = re.compile(r"(?is)<title[^>]*>(.*?)</title>")
RX_H1 = re.compile(r"(?is)<h1\b[^>]*>(.*?)</h1\s*>")
RX_PASSWORD = re.compile(r"<input[^>]+type=[\"']?password", re.I)
RX_META_REFRESH = re.compile(r"""(?is)<meta\b[^>]*\bhttp-equiv\s*=\s*["']?refresh\b[^>]*\bcontent\s*=\s*"""
                             r"""(?:"([^"]*)"|'([^']*)'|([^\s>]+))""")
RX_REFRESH_CONTENT = re.compile(r"""(?is)^\s*(\d+)(?:\.\d*)?\s*[;,]\s*url\s*=\s*(.*?)\s*$""")
RX_NOSCRIPT = re.compile(r"(?is)<noscript\b.*?</noscript\s*>")
MAX_REFRESH_DELAY = 5        # a longer refresh is a session timeout, not a redirect (prossima versione)
RX_BUTTON = re.compile(r"(?is)<button\b([^>]*\bonclick\b[^>]*)>(.*?)</button\s*>")
RX_INPUT = re.compile(r"(?is)<input\b([^>]*\bonclick\b[^>]*)>")
RX_VALUE = re.compile(r"""(?is)\bvalue\s*=\s*["']([^"']*)["']""")
# script commands that open a tab, print or fold a block: not a document behind a script
SCRIPT_NOT_DOC = re.compile(r"tab\w*\s*\(|window\.print|\bprint\w*\s*\(|toggle|collapse|accordion", re.I)
# items of one procedure that carry a number but are not acts of a register («Chiarimento n. 3», «Allegato n. 2»):
# only when the word comes before the number of the item («Determina n. 12 – lotto 3» stays an act)
NOT_ACT_ITEM =re.compile(r"allegat|chiariment|modell|\blott|quesit|verbal|\bfaq\b|rispost|elaborat|tavol", re.I)
BODY_CAP = 3_000_000         # body bytes kept by checks.curl in the trace
TRUNCATION_SENSITIVE = {"shared_link_without_procedure", "section_page", "list_of_other_procedures"}
RX_HEADER_CHARSET = re.compile(r"""charset\s*=\s*["']?([A-Za-z0-9_\-:.]+)""", re.I)
RX_META_CHARSET = re.compile(rb"""<meta[^>]+charset\s*=\s*["']?([A-Za-z0-9_\-:.]+)""", re.I)
RX_JS_APP = re.compile(r"""id=["'](?:root|app|__next|__nuxt)["']|ng-app|ng-version|data-reactroot|__NEXT_DATA__|"""
                       r"""window\.__INITIAL_STATE__|<app-root""", re.I)
DOC_EXT = re.compile(r"\.(pdf|p7m|p7s|tsd|m7m|zip|rar|7z|docx?|xlsx?|odt|ods|rtf|dwg|dxf)(?:$|[?#;&])", re.I)
DOC_HREF = re.compile(r"download|scarica|getfile|get_file|getdoc|getattach|allegat|attachment|attach|openfile|"
                      r"viewfile|showfile|filedownload|downloadfile|dl\.php|/file/|fileid=|idallegato|iddocumento|"
                      r"documento\.|/documents?/[^/]+$|/media/|/blob|/uploads?/", re.I)
DOC_TEXT = re.compile(r"\b(scarica|download|pdf|p7m|allegat[oi]|document[oi]|bando|disciplinare|capitolato|"
                      r"determin[ae]|decreto|delibera|lettera\s+d.invito|avviso|verbale|provvedimento|modulo|"
                      r"modello|elaborat[oi]|progetto|computo|schema\s+di\s+contratto)\b", re.I)
# endpoints that only serve files: a link to them is a document whatever its text («253_2025_decisione a contrarre»)
DOC_ENDPOINT = re.compile(r"downloaddocumento|download\.(?:php|asp|aspx|do|action|jsp)|/download/|getfile|"
                          r"downloadfile|filedownload|dl\.php|downplink|getattach|openfile|scaricafile", re.I)
KEY_ACT = re.compile(r"determin|decret|delib|provvediment|bando|disciplinare|lettera|avviso|capitolato|"
                     r"aggiudic|affidament|contrarre|verbale", re.I)
NOT_PROCEDURE_DOC = re.compile(r"(?<![a-z])manual[eiy]?(?![a-z])|(?<![a-z])guid[ae](?![a-z])|istruzion|privacy|cookie|informativa|accessibilit|"
                               r"verifica\s+(?:della\s+)?firm|"
                               r"condizioni\s+(?:generali\s+)?d.uso|termini\s+(?:e\s+condizioni|d.uso)|\bfaq\b|"
                               r"(?<![a-z])logo(?![a-z])|(?<![a-z])banner(?![a-z])|favicon|regolamento\s+(?:della\s+|di\s+utilizzo\s+della\s+)?piattaforma|"
                               r"requisiti\s+(?:tecnici|di\s+sistema)|\.(?:png|jpe?g|gif|svg|ico|css|js)(?:$|[?#])",
                               re.I)
PLATFORM_DOC_ALWAYS = re.compile(r"istruzion|privacy|cookie|informativa|accessibilit|condizioni\s+(?:generali\s+)?d.uso|"
                                 r"termini\s+(?:e\s+condizioni|d.uso)|favicon|"
                                 r"regolamento\s+(?:della\s+|di\s+utilizzo\s+della\s+)?piattaforma", re.I)
# tabs of a procedure page that hold its documents, best first (Maggioli PortaleAppalti: «Documentazione di gara» on a
# tender, «Altri atti e documenti» on an award)
SUBPAGE_TEXTS = tuple(re.compile(rf"^\s*(?:{x})\s*$", re.I) for x in (
    r"documentazione\s+di\s+gara|documenti\s+di\s+gara|documentazione\s+(?:della\s+)?procedura",
    r"documentazione|documenti(?:\s+della\s+procedura|\s+allegati)?|bando\s+e\s+allegati|scarica\s+(?:i\s+)?documenti",
    r"allegati|atti(?:\s+di\s+gara|\s+della\s+procedura)?|altri\s+atti\s+e\s+documenti|atti\s+e\s+documenti",
    r"pubblicazioni"))  # acquistitelematici/DigitalPA: «Pubblicazioni» of the tender
# the platform says the procedure is not there (a soft «not found» that level 1 did not catch from the title)
NOT_AVAILABLE = re.compile(r"appalto\s+in\s+fase\s+di\s+definizione\s+o\s+non\s+pubblicato|"
                           r"(?:procedura|gara|bando|avviso|appalto|pagina|contenuto)\s+(?:richiest[ao]\s+)?non\s+"
                           r"(?:trovat[ao]|disponibile|pubblicat[ao]|esistente|più\s+disponibile)|"
                           r"nessun(?:a)?\s+(?:risultato|procedura|gara|bando)\s+(?:trovat[ao]|corrisponde|presente)|"
                           r"la\s+pagina\s+(?:richiesta|che\s+stai\s+cercando)\s+non|page\s+not\s+found|"
                           r"errore\s+404|non\s+(?:è|e')\s+(?:stat[ao]\s+)?(?:trovat[ao]|possibile\s+trovare)", re.I)
SECTION_TITLE = re.compile(r"^\s*(?:bandi(?:\s+di\s+gara)?(?:\s+e\s+(?:contratti|avvisi|gare))?|gare(?:\s+e\s+appalti)?|"
                           r"elenco\s+(?:delle\s+)?(?:gare|bandi|procedure|avvisi)|procedure\s+(?:in\s+corso|aperte|"
                           r"di\s+gara|di\s+affidamento)|avvisi(?:\s+e\s+bandi)?|amministrazione\s+trasparente|"
                           r"albo\s+(?:pretorio|on\s*-?\s*line)|bandi\s+e\s+gare|appalti(?:\s+e\s+contratti)?|"
                           r"ricerca\s+(?:gare|bandi|procedure)|home\s*page|homepage|benvenut[oi])\b", re.I)
HOME_FILES = {"home.html", "home.htm", "homepage.html", "homepage.wp", "home.wp", "home.php", "home.jsp", "home.aspx"}
HOME_TITLE = re.compile(r"^\s*(?:home\s*page|homepage|home|pagina\s+iniziale|benvenut[oi])\s*$", re.I)
TITLE_SEPARATORS = re.compile(r"\s*(?:\||\s[-–—:»]\s)\s*")
LOGIN_URL = re.compile(r"(?:^|\.)(?:login\.microsoftonline\.com|accounts\.google\.com|login\.live\.com)$|"
                       r"/(?:signin|sign-in|login|logon|initlogin\.do|oauth2?/authorize|saml2?/|shibboleth|idp/)|"
                       r"[?&](?:returnurl|redirect_uri)=", re.I)
LOGIN_TITLE = re.compile(r"\b(?:accedi|accesso\s+all.account|login|log\s+in|sign\s+in|autenticazione|authentication|"
                         r"anmeldung)\b", re.I)
CHALLENGE = re.compile(r"verifichiamo\s+che\s+non\s+sei\s+un\s+bot|checking\s+your\s+browser|just\s+a\s+moment|"
                       r"verifica\s+di\s+sicurezza|attention\s+required|enable\s+javascript\s+and\s+cookies|"
                       r"ddos\s+protection|are\s+you\s+a\s+robot|non\s+sono\s+un\s+robot|captcha", re.I)
SEARCH_ENGINE = re.compile(r"^(?:www\.|search\.|it\.search\.)?(?:bing|google|duckduckgo|yahoo|ecosia|yandex)\.[a-z.]{2,6}$",
                           re.I)
FILE_SHARING = re.compile(r"(?:^|\.)(?:drive\.google\.com|docs\.google\.com|dropbox\.com|sharepoint\.com|"
                          r"onedrive\.live\.com|1drv\.ms|wetransfer\.com|we\.tl|box\.com|mega\.nz)$", re.I)
# a register of acts (SiscomWeb «vis_cat.asp?idcat=…&anno=…»): >= 5 document links, >= 80% of them numbered acts
ACT_NUMBER = re.compile(r"\b(?:n\.?|nr\.?|num\.?|numero|det(?:ermina(?:zione)?)?\.?|delib(?:era(?:zione)?)?\.?|decreto|"
                        r"ordinanza|prot\.?)\s*(?:n\.?\s*)?\d{1,5}\b", re.I)
ACT_LIST_MIN, ACT_LIST_SHARE = 5, 0.8
SHARED_PROCEDURES = 3        # a page without the procedure, linked by >= 3 procedures: not the act of each of them
HOME_PATHS = {"", "/index.php", "/index.html", "/index.htm", "/index.jsp", "/index.asp", "/index.aspx",
              "/default.aspx", "/default.asp", "/home", "/home.html", "/home.php", "/it", "/it/home", "/web",
              "/portal", "/portale", "/main", "/start", "/welcome"}
HOME_QUERIES = {"", "lang=it", "l=it", "language=it"}
STOP = set("""della delle dello degli dei del per con nella nelle nello negli nel alla alle allo agli sulla sulle sullo
sugli dalla dalle dallo dagli tra fra presso mediante relativo relativa relativi relative servizio servizi fornitura
forniture lavori affidamento affidamenti procedura procedure anno anni comune ente oggetto gara appalto acquisto
diretto diretta dell sull dall all nell periodo durata mesi mese tipo vari varie vario lotto lotti cig cup tramite""".split())
MAGIC = ((b"%PDF", "pdf"), (b"PK\x03\x04", "zip"), (b"\xd0\xcf\x11\xe0", "ole"), (b"Rar!", "rar"),
         (b"7z\xbc\xaf", "7z"), (b"{\\rtf", "rtf"), (b"\x30\x80", "p7m"), (b"\x30\x82", "p7m"), (b"\x30\x83", "p7m"),
         (b"AC10", "dwg"))


# --- pure helpers ---------------------------------------------------------------------------------------------------

def visible_text(html: str) -> str:
    """Text a reader sees: no scripts, styles, head, select options, comments or tags."""
    h = RX_COMMENT.sub(" ", html or "")
    h = RX_DROP.sub(" ", h)
    return RX_WS.sub(" ", unescape(RX_TAGS.sub(" ", h))).strip()


def norm(s: str) -> str:
    """Lowercase, no accents, only letters and digits separated by one space (for object matching)."""
    s = unicodedata.normalize("NFKD", (s or "").lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return RX_WS.sub(" ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


FUNCTION_WORDS = set("""a ad al alla alle allo ai agli all c d da dal dalla dalle dallo dai dagli dall di del della
delle dello dei degli dell e ed i il in nel nella nelle nello nei negli nell l la le lo gli per con su sul sulla
sulle sullo sui sugli un una uno o od tra fra""".split())


def content_words(s: str) -> str:
    """norm() without articles and prepositions: «fornitura annuale di prodotti» = «fornitura annuale prodotti»."""
    return " ".join(w for w in norm(s).split() if w not in FUNCTION_WORDS)


def tokens(s: str) -> list[str]:
    return [t for t in norm(s).split() if len(t) >= 4 and t not in STOP and not t.isdigit()]


def object_match(obj: str, page_content: str, page_tokens: set[str]) -> str:
    """How the object of a CIG appears in the page: exact | prefix | tokens | ''. `page_content`: content_words() of
    the page text (articles and prepositions out on both sides); `page_tokens`: its words."""
    o = content_words(obj)
    if len(o) >= 15 and f" {o} " in f" {page_content} ":
        return "exact"
    if len(o) > 60:
        cut = o[:60].rsplit(" ", 1)[0]
        if len(cut) >= 40 and f" {cut} " in f" {page_content} ":
            return "prefix"
    t = set(tokens(obj))
    if len(t) >= 4 and len(t & page_tokens) / len(t) >= 0.8:
        return "tokens"
    return ""


def is_home_url(url: str) -> bool:
    """Home of a site or of a platform: root-like path without a query, or a home file (homepage.wp, home.html…)
    whatever the query (Maggioli and FS add an action or a cache buster)."""
    p = urlsplit(url or "")
    path = (p.path or "").rstrip("/").lower()
    if path.rsplit("/", 1)[-1] in HOME_FILES:
        return True
    return path in HOME_PATHS and (p.query or "").lower() in HOME_QUERIES


def title_parts(title: str) -> list[str]:
    """«Portale gare d'appalto|Home», «Bandi di gara - Comune di X»: the parts of a title, each tested on its own."""
    return [x for x in TITLE_SEPARATORS.split(title or "") if x.strip()]


def _controls(html: str):
    """(attributes, inner HTML or label, is_anchor) of <a>, <button> and <input> with an onclick, in page order.
    The <a> are read with RX_A as before and the buttons apart, so an <a> inside a <button> (Bootstrap) is kept."""
    found = [(m.start(), m.group(1), m.group(2), True) for m in RX_A.finditer(html or "")]
    for m in RX_BUTTON.finditer(html or ""):
        found.append((m.start(), m.group(1), m.group(2), False))
    for m in RX_INPUT.finditer(html or ""):
        v = RX_VALUE.search(m.group(1))
        found.append((m.start(), m.group(1), v.group(1) if v else "", False))
    for _, attrs, inner, anchor in sorted(found, key=lambda x: x[0]):
        yield attrs, inner, anchor


def numbered_act(text: str) -> bool:
    """A numbered act of a register: ACT_NUMBER, and no item word (allegato, chiarimento, lotto…) before that number."""
    m = ACT_NUMBER.search(text or "")
    return bool(m) and not NOT_ACT_ITEM.search(text[:m.start()])


def script_url(attrs: str, href: str = "") -> str:
    """The quoted URL handed to a script: in a «javascript:» href, else in the onclick handler; '' if none."""
    sources = [href] if href.lower().startswith("javascript:") else []
    oc = RX_ONCLICK.search(attrs)
    if oc:
        sources.append(unescape(next(g for g in oc.groups() if g is not None)))
    for s in sources:
        q = RX_QUOTED_URL.search(s)
        if q:
            return q.group(1)
    return ""


def script_only_documents(html: str) -> int:
    """Script controls (a «javascript:» href or an onclick, <button>/<input> with onclick) whose text says document
    and whose URL cannot be read (ASP.NET __doPostBack): the document may be there, the rules cannot see it."""
    n = 0
    for attrs, inner, anchor in _controls(html):
        m = RX_HREF.search(attrs) if anchor else None
        href = unescape(next(g for g in m.groups() if g is not None)).strip() if m else ""
        scripted = href.lower().startswith("javascript:") or bool(RX_ONCLICK.search(attrs))
        if anchor and href and not href.startswith("#") and not href.lower().startswith("javascript:"):
            continue
        if not scripted or script_url(attrs, href):
            continue
        oc = RX_ONCLICK.search(attrs)
        handler = (href if href.lower().startswith("javascript:") else "") + " " + \
            (unescape(next(g for g in oc.groups() if g is not None)) if oc else "")
        if SCRIPT_NOT_DOC.search(handler):
            continue   # a tab, a print or a folding block, not a document
        text = visible_text(inner)
        if DOC_EXT.search(text) or DOC_TEXT.search(text):
            n += 1
    return n


def meta_refresh(html: str) -> str:
    """URL of a meta refresh a reader is sent to at once (delay <= MAX_REFRESH_DELAY), outside comments and
    <noscript>; HTML entities decoded and quotes around the URL removed. '' if none."""
    h = RX_NOSCRIPT.sub(" ", RX_COMMENT.sub(" ", html or ""))
    m = RX_META_REFRESH.search(h)
    if not m:
        return ""
    c = RX_REFRESH_CONTENT.match(unescape(next(g for g in m.groups() if g is not None)))
    if not c or int(c.group(1)) > MAX_REFRESH_DELAY:
        return ""
    return c.group(2).strip().strip("'\"").strip()


def decode_html(body: bytes, content_type: str = "") -> str:
    """Text of an HTML body: charset of the header, then of <meta charset>, then strict UTF-8, then cp1252
    (latin-1 and ascii read as cp1252, as browsers do). A UTF-8 sequence cut at the end of the body is dropped."""
    body = body or b""
    names = []
    h = RX_HEADER_CHARSET.search(content_type or "")
    if h:
        names.append(h.group(1))
    m = RX_META_CHARSET.search(body[:4096])
    if m:
        names.append(m.group(1).decode("ascii", "replace"))
    declared_utf8 = False
    for name in names:
        try:
            enc = codecs.lookup(name).name
        except LookupError:
            continue
        if enc in ("latin_1", "iso8859-1", "ascii"):
            enc = "cp1252"
        if enc != "utf-8":
            return body.decode(enc, "replace")
        declared_utf8 = True
        break
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError as e:
        if e.start >= len(body) - 3:
            try:
                return body[:e.start].decode("utf-8")
            except UnicodeDecodeError:
                pass
        return body.decode("utf-8" if declared_utf8 else "cp1252", "replace")


def links(html: str, base: str) -> list[tuple[str, str]]:
    """[(anchor text, absolute URL)] in document order (http/https only)."""
    out = []
    for attrs, inner, anchor in _controls(html):
        m = RX_HREF.search(attrs) if anchor else None
        href = unescape(next(g for g in m.groups() if g is not None)).strip() if m else ""
        if not href or href.startswith("#") or href.lower().startswith("javascript:"):
            # pvl-L2-0.2: a script link whose handler gets a quoted URL (Maggioli PortaleAppalti
            # «onclick="onDownloadSignedDoc('…/downloadDocumentoPubblico.action&id=…')"» with href="#"): that URL;
            # prossima versione: also the URL in a «javascript:» href and in the onclick of <button> and <input>
            href = script_url(attrs, href)
            if not href:
                continue
        if href.startswith(("mailto:", "tel:", "data:")):
            continue
        try:
            u = urljoin(base, href)
        except ValueError:
            continue
        if urlsplit(u).scheme not in ("http", "https"):
            continue
        title = re.search(r"""(?i)\btitle\s*=\s*["']([^"']*)["']""", attrs)
        text = visible_text(inner) or (unescape(title.group(1)) if title else "")
        out.append((text[:200], u))
    return out


def document_links(html: str, base: str) -> list[dict]:
    """Links that look like documents of the procedure (extension or download endpoint), platform manuals and
    privacy/cookie documents excluded. Order: key acts first (determina, bando, disciplinare…), then page order."""
    seen, out = set(), []
    for text, u in links(html, base):
        path = urlsplit(u).path + ("?" + urlsplit(u).query if urlsplit(u).query else "")
        ext = DOC_EXT.search(path)
        endpoint = DOC_ENDPOINT.search(path) or (DOC_HREF.search(path) and (DOC_TEXT.search(text) or DOC_EXT.search(text)
                                                                           or DOC_HREF.search(text)))
        if not (ext or endpoint):
            continue
        # prossima versione: the file name (not the folders: «/catalogo/») and the text, unless the text names an act
        name = path.rsplit("/", 1)[-1]
        # privacy, cookie, istruzioni… exclude even when the text names an act («Avviso cookie»)
        if PLATFORM_DOC_ALWAYS.search(text) or (NOT_PROCEDURE_DOC.search(text) and not KEY_ACT.search(text)) \
                or NOT_PROCEDURE_DOC.search(name):
            continue
        key = u.split("#")[0]
        if key in seen:
            continue
        seen.add(key)
        out.append({"url": key, "text": text, "kind": (ext.group(1).lower() if ext else "endpoint"),
                    "key_act": bool(KEY_ACT.search(text) or KEY_ACT.search(path))})
    out.sort(key=lambda d: (not d["key_act"],))  # stable: page order within the two groups
    return out


def subpage_link(html: str, base: str) -> str:
    """The «Documentazione»/«Allegati» tab of the same procedure: anchor text of that kind, same host, and the URL
    shares an identifier (>= 3 digits or a hex token) with the page URL."""
    host = urlsplit(base).hostname or ""
    ids = set(re.findall(r"\d{3,}|[0-9a-f]{8,}", base, re.I))
    best = (len(SUBPAGE_TEXTS), "")
    for text, u in links(html, base):
        rank = next((i for i, rx in enumerate(SUBPAGE_TEXTS) if rx.match(text or "")), None)
        if rank is None or rank >= best[0]:
            continue
        if (urlsplit(u).hostname or "") != host or u.split("#")[0] == base.split("#")[0]:
            continue
        if DOC_EXT.search(urlsplit(u).path):
            continue
        if ids & set(re.findall(r"\d{3,}|[0-9a-f]{8,}", u, re.I)):
            best = (rank, u)
    return best[1]


def magic(data: bytes) -> str:
    head = (data or b"")[:16]
    for sig, name in MAGIC:
        if head.startswith(sig):
            return name
    low = (data or b"")[:2048].lstrip().lower()
    if low.startswith((b"<!doctype html", b"<html", b"<head", b"<body")):
        return "html"
    if low.startswith(b"<?xml"):
        # XHTML (a login or error page) starts with an XML prolog too
        return "html" if b"<!doctype html" in low or b"<html" in low else "xml"
    return ""


COMPLETE_RC = (None, 0, 63)  # curl return codes of a complete answer (63: cut on purpose at the size cap)


def is_document(d: dict) -> bool:
    """A real document: 2xx, complete (curl rc 0, or 63 when cut at the cap), and the bytes (or, when too large to
    keep, the type) say document, not an HTML page; an XML signature served as text/html is a page."""
    if not d or not d.get("status") or not 200 <= d["status"] < 300:
        return False
    if d.get("curl_rc") not in COMPLETE_RC:
        return False
    m = d.get("magic") or ""
    if m == "xml" and "html" in (d.get("content_type") or "").lower():
        return False
    if m and m not in ("html",):
        return True
    ct = (d.get("content_type") or "").lower()
    return bool(d.get("too_large") and ct and "html" not in ct)


def page_features(html: str, url: str, final_url: str, cigs: list[str], family: set[str], objects: list[str],
                  content_type: str = "", doc_text: str = "") -> dict:
    """Facts about a page used by the C5/C6 rules (pure). `cigs`: the CIGs whose notice carries this link;
    `family`: those CIGs plus the lots of the same notices (not «foreign»); `objects`: oggetto_gara/oggetto_lotto."""
    is_doc_url = bool(doc_text) or bool(DOC_CONTENT_TYPES.search(content_type or "")) and "html" not in (content_type or "")
    clean = RX_COMMENT.sub(" ", html or "")  # conditional comments (old-IE warnings with their own <h1>) are not content
    title = visible_text((RX_TITLE.search(clean) or [None, ""])[1]) if not doc_text else ""
    h1 = visible_text((RX_H1.search(clean) or [None, ""])[1]) if not doc_text else ""
    body_text = doc_text if doc_text else visible_text(html)
    text = f"{title} {body_text}" if title else body_text  # the title is read too (a folder named after the tender)
    own = {c.upper() for c in cigs}
    found_ci = {t.upper() for t in RX_CIG_ANY.findall(text)} & own
    upper = {t for t in RX_CIG_UPPER.findall(text) if re.search(r"[A-F]", t[1:] if t[0] == "Z" else t)
             and sum(ch.isdigit() for ch in t) >= 2}
    fam = {c.upper() for c in family} | own
    foreign = upper - fam
    pn = content_words(text)
    pt = set(pn.split())
    om = ""
    for o in objects:
        m = object_match(o, pn, pt)
        if m == "exact" or (m and not om) or (m == "prefix" and om == "tokens"):
            om = m
        if om == "exact":
            break
    docs = document_links(html, final_url or url) if not doc_text else []
    parts = title_parts(title) + title_parts(h1)
    fu = urlsplit(final_url or url)
    host = (fu.hostname or "").lower()
    short = len(body_text) < 3000
    # prossima versione: «Chiarimento n. 3», «Allegato n. 2» are items of one procedure, not acts of a register
    numbered = sum(1 for d in docs if numbered_act(d["text"]))
    return {"text_chars": len(body_text), "cigs_found": sorted(found_ci), "foreign_cigs": len(foreign),
            "act_list": len(docs) >= ACT_LIST_MIN and numbered >= ACT_LIST_SHARE * len(docs),
            "script_doc_links": script_only_documents(html) if not doc_text else 0,
            "object_match": om, "doc_url": is_doc_url,
            "home": is_home_url(final_url or url) or any(HOME_TITLE.match(x) for x in parts),
            "section_title": any(SECTION_TITLE.match(x) for x in parts),
            "login": bool(LOGIN_URL.search(host) or LOGIN_URL.search(fu.path + ("?" + fu.query if fu.query else ""))
                          or (short and any(LOGIN_TITLE.search(x) for x in parts + [body_text[:300]])
                              and (bool(RX_PASSWORD.search(clean[:300_000])) or len(body_text) < 600))),
            "challenge": short and bool(CHALLENGE.search(f"{title} {body_text[:2000]}")),
            "search_engine": "results" if SEARCH_ENGINE.search(host) and fu.path.startswith("/search") else
                             "redirect" if SEARCH_ENGINE.search(host) else "",
            "file_sharing": bool(FILE_SHARING.search(host)),
            "subpage_candidate": bool(not doc_text and not docs and subpage_link(html, final_url or url)),
            "title": title[:200], "h1": h1[:200], "doc_links": len(docs),
            "not_available": bool(NOT_AVAILABLE.search(title) or NOT_AVAILABLE.search(h1) or
                                  (len(body_text) < 20_000 and NOT_AVAILABLE.search(body_text))),
            "js_shell": (not doc_text) and len(body_text) < 400 and bool(RX_JS_APP.search(html or "") or
                                                                        "<script" in (html or "").lower()),
            "login_form": bool(RX_PASSWORD.search((html or "")[:300_000]))}


def static_c5(url: str, n_procedures: int) -> bool:
    """«C5 statica» (D5 a, pvl-L2-0.3): the link, shared by different procedures (n_procedures >= 2), points to ANAC's
    generic open-data dashboard (no saved filter) or to the CIG detail with a placeholder instead of a real CIG
    (`?cig=CODICECIG`, `?cig=`, `?cig=0000000000`). A pure function of the link: no request."""
    if n_procedures < 2:
        return False
    try:
        p = urlsplit((url or "").strip())
    except ValueError:
        return False
    if (p.hostname or "").lower() != ANAC_HOST:
        return False
    path = p.path.rstrip("/")
    from urllib.parse import parse_qs
    q = parse_qs(p.query, keep_blank_values=True)
    if path in ANAC_GENERIC_PATHS:
        return not p.query
    if path == ANAC_CIG_DETAIL:
        cig = (q.get("cig") or [""])[0].strip().upper()
        return not RX_CIG.match(cig) or cig == "0000000000"
    return False


def publishable(precision: float, n: int) -> bool:
    """D5 (c): a C5 or C6 class can go public only with precision >= 95% on a human sample of >= 200 cases."""
    return n >= PUBLISH_MIN_SAMPLE and precision >= PUBLISH_MIN_PRECISION


def classify_c5(f: dict, n_procedures: int = 1, url: str = "") -> tuple[str, str]:
    """C5 from the page facts (pvl-L2-0.1). Returns (outcome, reason); the first rule that applies decides, in the
    order of METODO «PVL livello 2». `n_procedures`: procedures (id_appalto) whose notices carry this link. With
    `url`, the «C5 statica» rule (pvl-L2-0.3) comes first and needs no page."""
    if url and static_c5(url, n_procedures):
        return "generic", "anac_generic_dashboard"
    if f.get("page_outcome") != "page_ok":
        return "not_decidable", f"page_{f.get('page_outcome') or 'missing'}"
    matched = bool(f["cigs_found"]) or f["object_match"] in ("exact", "prefix")
    weak = f["object_match"] == "tokens"
    if f.get("challenge") and not matched:
        return "not_decidable", "bot_challenge"
    if f.get("login") and not matched:
        return "not_decidable", "login_required"       # a C2 finding (credentials), not a C5 one
    if f["doc_url"]:
        # prossima versione: a document that lists other procedures is a list, as a page is; tokens alone decide nothing
        if f["cigs_found"] and f["foreign_cigs"] >= FOREIGN_MANY:
            return ("generic", "document_list_with_procedure") if n_procedures >= SHARED_PROCEDURES \
                else ("not_decidable", "document_list_with_procedure")
        if matched and not f["cigs_found"] and f["foreign_cigs"] >= FOREIGN_LIST:
            return ("generic", "document_list_with_object") if n_procedures >= SHARED_PROCEDURES \
                else ("not_decidable", "document_list_with_object")
        if matched:
            return "specific", "document_with_procedure"
        return "not_decidable", "document_object_tokens_only" if weak else "document_without_match"
    if f.get("search_engine") == "results" and not matched:
        return "generic", "search_engine_results"
    if f.get("search_engine") == "redirect" and not matched:
        return "not_decidable", "search_engine_redirect"
    if f["home"]:
        return ("generic", "home_page") if not (matched or weak) else ("not_decidable", "home_mentions_procedure")
    if f.get("text_chars", 1) == 0 and not matched:
        # prossima versione: nothing was read, no finding about the link (a script shell stays «js_rendered»)
        return "not_decidable", "js_rendered" if f["js_shell"] else "empty_page"
    if f.get("act_list"):
        return "generic", "list_of_acts"   # a register of numbered acts, ours (if at all) one item among many
    if f["cigs_found"]:
        if f["foreign_cigs"] >= FOREIGN_MANY:
            return ("generic", "list_with_procedure") if n_procedures >= SHARED_PROCEDURES \
                else ("not_decidable", "list_with_procedure")
        return "specific", "cig_on_page"
    if f.get("not_available") and not f["object_match"]:
        return "not_decidable", "procedure_not_available"
    if f["object_match"] in ("exact", "prefix"):
        if f["foreign_cigs"] >= FOREIGN_LIST:
            return ("generic", "list_with_object") if n_procedures >= SHARED_PROCEDURES \
                else ("not_decidable", "list_with_object")
        return "specific", "object_on_page"
    if f["js_shell"]:
        return "not_decidable", "js_rendered"
    if f.get("file_sharing"):
        return "not_decidable", "file_sharing_folder"
    if f["foreign_cigs"] >= FOREIGN_LIST:
        return "generic", "list_of_other_procedures"
    if f["section_title"] and not weak:
        return "generic", "section_page"
    if n_procedures >= SHARED_PROCEDURES and not weak:
        return "generic", "shared_link_without_procedure"
    return "not_decidable", "no_procedure_match" if not weak else "object_tokens_only"


def classify_c6(c5: str, f: dict, docs: list[dict], subpage: dict | None) -> tuple[str, str]:
    """C6 (documents present) for the pages that lead to the procedure (pvl-L2-0.1). Returns (outcome, reason)."""
    if c5 != "specific":
        return "not_assessed", f"c5_{c5}"
    if f["doc_url"]:
        return "present", "link_is_document"
    if any(is_document(d) for d in docs):
        return "present", "document_downloaded" if not any(d.get("from_subpage") for d in docs if is_document(d)) \
            else "document_downloaded_from_subpage"
    if docs:
        errs = sorted({d.get("failure") or "not_a_document" for d in docs})
        return "not_decidable", "documents_not_downloaded:" + ",".join(errs)
    if f["doc_links"] or (subpage and subpage.get("doc_links")):
        return "not_decidable", "documents_not_checked"
    if not subpage and f.get("subpage_candidate"):
        return "not_decidable", "subpage_not_fetched"
    if f["js_shell"]:
        return "not_decidable", "js_rendered"
    if f["login_form"]:
        return "not_decidable", "login_form_on_page"
    if subpage and subpage.get("outcome") != "page_ok":
        return "not_decidable", "subpage_" + (subpage.get("outcome") or "missing")
    if f.get("script_doc_links"):
        return "not_decidable", "script_only_document"   # a document behind a script without a readable URL
    return "absent", "no_documents_on_page" + ("_or_subpage" if subpage else "")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, c - h), 4), round(min(1.0, c + h), 4))


def sample_key(uid: str, seed: str) -> str:
    return hashlib.sha256((uid + seed).encode()).hexdigest()


def stratum_of(r: dict) -> str:
    ct = (r.get("content_type") or "").lower()
    if DOC_CONTENT_TYPES.search(ct) and "html" not in ct:
        return "document"
    if is_home_url(r.get("url", "")) or "redirect_to_home" in (r.get("signals") or ""):
        return "home"
    n = int(r.get("n_procedures") or 0)  # procedures (id_appalto), not CIGs: the lots of one procedure share the link
    if n >= 10:
        return "shared_10"
    if n >= 2:
        return "shared_2"
    if int(r.get("model_urls") or 0) >= 20:
        return "template"
    return "single"


class Busy:
    """Targets of a job that does not use the shared Pacer: its hosts and the pacing keys (IPs) they resolve to. A
    request is left out if its host is one of them or resolves to one of those IPs (a CDN host can answer from
    another IP of the same origin, so the host counts too)."""

    def __init__(self, keys=(), hosts=()):
        self.keys = set(keys)
        self.hosts = {h.lower() for h in hosts}

    def __len__(self) -> int:
        return len(self.keys)

    def hit(self, key_of, host: str) -> bool:
        host = (host or "").lower()
        if not (self.keys or self.hosts):
            return False
        if host in self.hosts:
            return True
        return (key_of.key_for if hasattr(key_of, "key_for") else key_of)(host) in self.keys


def choose(rows: list[dict], seed: str, allocation: dict, key_of, busy: Busy, ip_cap: int = IP_CAP,
           per_ip: Counter | None = None) -> list[dict]:
    """Deterministic stratified draw: in each stratum the lowest sha256(url_id + seed) first, skipping busy targets
    (`Busy`), hosts that do not resolve now (they cannot be paced by IP) and IPs that already have `ip_cap` URLs
    (`per_ip`: URLs per IP already in the sample). `key_of(host)` = pacing key (IP), resolved now."""
    by_stratum: dict[str, list] = defaultdict(list)
    for r in rows:
        by_stratum[r["stratum"]].append(r)
    per_ip = Counter(per_ip or {})
    chosen = []
    for s in STRATA:
        pool = sorted(by_stratum.get(s, []), key=lambda r: sample_key(r["url_id"], seed))
        want, got, i = allocation.get(s, 0), 0, 0
        while got < want and i < len(pool):
            batch = pool[i:i + max(64, 4 * (want - got))]
            i += len(batch)
            hosts = sorted({r["host"] for r in batch})
            with ThreadPoolExecutor(32) as ex:
                keys = dict(zip(hosts, ex.map(key_of, hosts)))
            for r in batch:
                k = keys[r["host"]]
                if k in busy.keys or r["host"].lower() in busy.hosts:
                    r["skip"] = "busy_ip"
                    continue
                if k.startswith("host:"):
                    r["skip"] = "unresolved"
                    continue
                if per_ip[k] >= ip_cap:
                    continue
                per_ip[k] += 1
                chosen.append(r | {"ip_key": k})
                got += 1
                if got >= want:
                    break
    return chosen


# --- network ----------------------------------------------------------------------------------------------------------

def fetch_page(url: str, pacer: Pacer, busy: Busy) -> dict:
    """GET of a page with checks.curl (trace and body archived), meta refresh of small pages followed (<= 3 hops)."""
    hops, target = [], url
    while True:
        host = urlsplit(target).hostname or ""
        if busy.hit(pacer, host):
            return {"outcome": "skipped_busy_ip", "url": target, "meta_refresh": hops}
        if not public_target(pacer, target):
            return {"outcome": "page_error", "url": target, "final_url": target, "error": "non_public_target",
                    "meta_refresh": hops, "_html": ""}
        with pacer(host):
            r = checks.curl(target, UA, extra_args=page_args(pacer, target), solo_pubblici=True)
        dns_retry = False
        if dns_failure(r.get("codice_curl"), r.get("errore") or ""):
            # the local resolver (systemd-resolved) times out under load: one retry after a pause, recorded
            time.sleep(DNS_RETRY_PAUSE)
            with pacer(host):
                r = checks.curl(target, UA, extra_args=page_args(pacer, target), solo_pubblici=True)
            dns_retry = True
        html = r.pop("_html", "") or ""
        nxt = ""
        if len(hops) < 3 and (r.get("byte") or 0) <= 20_000:
            m = meta_refresh(html)
            if m:
                try:
                    nxt = urljoin(r.get("finale") or target, m)
                except ValueError:
                    nxt = ""
                if urlsplit(nxt).scheme.lower() not in ("http", "https"):
                    nxt = ""  # file:, ftp:… are never followed
        if not nxt:
            break
        hops.append(nxt)
        target = nxt
    status = r.get("status") or 0
    return {"outcome": page_outcome(status, r.get("codice_curl"), r.get("firme")), "url": target,
            "final_url": r.get("finale") or target,
            "status": status or None, "curl_rc": r.get("codice_curl"), "error": (r.get("errore") or "")[:300],
            "content_type": header(r.get("intest"), "content-type"), "bytes": r.get("byte"),
            "title": r.get("titolo", ""), "signatures": r.get("firme") or [], "noindex": r.get("noindex") or [],
            "x_robots_tag": header(r.get("intest"), "x-robots-tag"), "ip": r.get("ip", ""),
            "trace_sha256": r.get("traccia_sha256", ""), "body_sha256": r.get("sha256_corpo", ""),
            "tls_incomplete_chain": bool(r.get("tls_incomplete_chain")), "meta_refresh": hops, "dns_retry": dns_retry,
            **({"too_large": True} if r.get("codice_curl") == 63 else {}), "_html": html}


def page_args(pacer: Pacer, url: str) -> tuple[str, ...]:
    """Extra curl arguments for a page: the pinned IP and the size cap. A page link that is in fact an endless
    download (a Nextcloud share served as a zip on the fly) is cut at MAX_PAGE_BYTES (rc 63, `too_large`) instead of
    filling the memory for the whole curl timeout (OOM of 2/12, 10.7 GB)."""
    return (*pinned(pacer, url), *PROTO_ARGS, "--max-filesize", str(MAX_PAGE_BYTES))


# http and https only, on the first request and on redirects: a link or a refresh never reads file: or other schemes
PROTO_ARGS = ("--proto", "=http,https", "--proto-redir", "=http,https")


def page_outcome(status, curl_rc, signatures) -> str:
    """page_ok: a 2xx answer read to the end (curl rc 0, or 63 when cut on purpose at MAX_PAGE_BYTES) and no
    signature of an obstacle; an answer cut by a timeout or a broken connection is a page_error."""
    ok = 200 <= (status or 0) < 300 and not signatures and curl_rc in COMPLETE_RC
    return "page_ok" if ok else "page_error"


def public_target(pacer: Pacer, url: str) -> bool:
    """The URL is http(s) and its host does not resolve to a private, loopback or link-local address (a link or a
    refresh written by the site never reaches services of the server). Unresolved hosts are left to curl.
    Limit: only IPv4 is checked. For IPv6 the Pacer key is a /64 network, not an address, and the check says True;
    the risk is low because every request uses curl -4. HTTP redirects are followed by curl, so they are checked on
    the address that answered: the answer is dropped and nothing is archived."""
    p = urlsplit(url or "")
    if p.scheme.lower() not in ("http", "https"):
        return False
    key = pacer.key_for((p.hostname or "").lower()) if p.hostname else ""
    try:
        return ipaddress.ip_address(key).is_global
    except ValueError:
        return True


def pinned(pacer: Pacer, url: str) -> tuple[str, ...]:
    """curl `--resolve` for the host of `url` with the IPv4 the Pacer already resolved (its pacing key): the request
    goes to the IP that is paced, and the local resolver, slow under load, is not asked again for the first hop.
    Redirects to other hosts are resolved by curl as usual. Nothing for IPv6 or unresolved hosts."""
    p = urlsplit(url)
    host = (p.hostname or "").lower()
    key = pacer.key_for(host) if host else ""
    if not re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", key or ""):
        return ()
    ports = {p.port} if p.port else {80, 443}
    return tuple(x for port in sorted(ports) for x in ("--resolve", f"{host}:{port}:{key}"))


def header(headers: dict | None, name: str) -> str:
    """Header value whatever the case of its name (checks.curl keeps the server's spelling: «Content-Type»)."""
    name = name.lower()
    return next((v for k, v in (headers or {}).items() if k.lower() == name), "")


DOC_MAGIC = {"pdf", "zip", "ole", "rar", "7z", "rtf", "p7m", "dwg"}


def is_document_body(content_type: str, body: bytes) -> bool:
    """The page itself is a document: a document Content-Type (not HTML) or, when the type is missing or generic,
    the first bytes (a PDF on S3 without Content-Type)."""
    ct = (content_type or "").lower()
    if "html" in ct:
        return False
    return bool(DOC_CONTENT_TYPES.search(ct)) or magic(body) in DOC_MAGIC


def trace_headers(trace_sha: str) -> dict:
    """Headers of the last response in the archived curl trace (lowercase names)."""
    if not trace_sha:
        return {}
    p = ARCHIVE_DIR / "blobs" / "sha256" / trace_sha[:2] / trace_sha[2:4] / trace_sha
    try:
        raw = p.read_bytes()
    except OSError:
        return {}
    trace = raw.partition(b"\n\n@@CORPO@@\n")[0].decode("utf-8", "replace")
    return {k.lower(): v for k, v in checks._ultime_intestazioni(trace).items()}


def dns_failure(rc, error: str) -> bool:
    """curl could not resolve the name (rc 6) or timed out while resolving: a fault of the local resolver until a
    retry says otherwise (never a finding about the site at level 2)."""
    return rc == 6 or (rc == 28 and "resolv" in (error or "").lower())


def body_from_trace(trace_sha: str) -> bytes:
    """Body bytes stored by checks.curl (trace, «@@CORPO@@», body up to 3 MB)."""
    if not trace_sha:
        return b""
    p = ARCHIVE_DIR / "blobs" / "sha256" / trace_sha[:2] / trace_sha[2:4] / trace_sha
    try:
        raw = p.read_bytes()
    except OSError:
        return b""
    _, sep, body = raw.partition(b"\n\n@@CORPO@@\n")
    return body if sep else b""


def body_truncated(page: dict, body: bytes) -> bool:
    """The archived body is shorter than the answer (checks.curl keeps BODY_CAP bytes in the trace)."""
    return bool(body) and (page.get("bytes") or 0) > len(body)


def fetch_document(url: str, pacer: Pacer, busy: Busy, spool: Path) -> tuple[dict, Path | None]:
    """One document: GET with curl (same User-Agent), redirects, size limit. The trace (headers, no body) is archived;
    the body is written by curl to `spool` (a file under the run directory, never in memory) and goes from there to
    the WARC in streaming. Returns (record, path of the body or None); the caller removes the file."""
    host = urlsplit(url).hostname or ""
    if busy.hit(pacer, host):
        return {"url": url, "failure": "skipped_busy_ip"}, None
    if not public_target(pacer, url):
        return {"url": url, "failure": "non_public_target"}, None
    spool.parent.mkdir(parents=True, exist_ok=True)
    exe = shutil.which("curl") or "curl"
    args = [exe, "-4", *pinned(pacer, url), *PROTO_ARGS, "-sS", "-v", "-L", "--max-redirs", "8", "-m", str(DOC_TIMEOUT),
            "--connect-timeout", str(CONNECT_TIMEOUT), "--max-filesize", str(MAX_DOC_BYTES), "-A", UA, "-H",
            "Accept-Language: it-IT,it;q=0.9", "-o", str(spool), "-w", "%{json}", url]
    for attempt in (1, 2):
        spool.unlink(missing_ok=True)
        with pacer(host):
            try:
                p = subprocess.run(args, capture_output=True, timeout=DOC_TIMEOUT + 30)
            except subprocess.TimeoutExpired:
                spool.unlink(missing_ok=True)
                return {"url": url, "failure": "timeout"}, None
        if attempt == 1 and dns_failure(p.returncode, p.stderr.decode("utf-8", "replace")[-300:]):
            time.sleep(DNS_RETRY_PAUSE)
            continue
        break
    try:
        m = json.loads(p.stdout.decode("utf-8", "replace"))
    except ValueError:
        m = {}
    if checks.ip_non_pubblico(m.get("remote_ip", "")):   # a redirect ended on an internal address: nothing is kept
        spool.unlink(missing_ok=True)
        return {"url": url, "final_url": m.get("url_effective", ""), "failure": "non_public_target"}, None
    trace = p.stderr.decode("utf-8", "replace")
    status = m.get("http_code") or None
    head = checks._ultime_intestazioni(trace)
    ct = next((v for k, v in head.items() if k.lower() == "content-type"), "")
    cd = next((v for k, v in head.items() if k.lower() == "content-disposition"), "")
    cl = next((v for k, v in head.items() if k.lower() == "content-length"), "")
    size, h, first = 0, hashlib.sha256(), b""
    if spool.exists():
        with open(spool, "rb") as f:
            while b := f.read(1 << 20):
                if not first:
                    first = b[:2048]
                h.update(b)
                size += len(b)
    rec = {"url": url, "final_url": m.get("url_effective", ""), "status": status, "content_type": ct,
           "content_disposition": cd[:200], "content_length": cl, "bytes": size, "curl_rc": p.returncode,
           "ip": m.get("remote_ip", ""), "trace_sha256": store_blob(trace.encode("utf-8")),
           "sha256": h.hexdigest() if size else "", "magic": magic(first)}
    if p.returncode == 63:
        rec["too_large"] = True
    if not status:
        rec["failure"] = f"curl_{p.returncode}"
    elif not 200 <= status < 300:
        rec["failure"] = f"http_{status}"
    elif p.returncode not in COMPLETE_RC:
        rec["failure"] = f"curl_{p.returncode}"   # partial body (timeout, broken connection): not a document
    elif rec["magic"] == "html" or (rec["magic"] in ("", "xml") and "html" in ct.lower() and not rec.get("too_large")):
        rec["failure"] = "html_instead_of_document"
    if status and 200 <= status < 300 and size:
        return rec, spool
    spool.unlink(missing_ok=True)
    return rec, None


def pdf_text(data: bytes, pages: int = 5) -> str:
    """Text of the first pages of a PDF (pdftotext, poppler); '' if it cannot be read."""
    exe = shutil.which("pdftotext")
    if not exe or not data.startswith(b"%PDF"):
        return ""
    with tempfile.TemporaryDirectory(dir=WORK) as d:
        src = Path(d) / "doc.pdf"
        src.write_bytes(data)
        try:
            p = subprocess.run([exe, "-l", str(pages), "-q", str(src), "-"], capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            return ""
    return p.stdout.decode("utf-8", "replace")


class Measurer:
    """measure(url, origin, pacer) for core.scanner: page, preliminary C5, documents, WARC."""

    def __init__(self, run: str, c: sqlite3.Connection, busy: Busy):
        self.run, self.busy = run, busy
        self.writer = warc.WarcWriter(WORK / run / "warc" / f"pvl-level2-{run}-{os.getpid()}.warc.gz",
                                      {"software": f"visibilita-pa {METHOD} (curl)", "format": "WARC File Format 1.1",
                                       "run": run, "method_version": METHOD, "user-agent": UA,
                                       "description": "PVL livello 2: pagine dei documenti_di_gara_link e documenti "
                                                      "scaricati (prova di C6)"})
        rows = c.execute("SELECT u.url, u.url_id, u.n_procedures FROM urls u").fetchall()
        self.by_url = {r[0]: {"url_id": r[1], "n_procedures": r[2]} for r in rows}
        self.cigs: dict[str, list] = defaultdict(list)
        self.family: dict[str, set] = defaultdict(set)
        self.objects: dict[str, list] = defaultdict(list)
        for uid, cig, fam, obj in c.execute("SELECT url_id, cig, family, objects FROM cigs"):
            self.cigs[uid].append(cig)
            self.family[uid].update(json.loads(fam or "[]"))
            for o in json.loads(obj or "[]"):
                if o and o not in self.objects[uid] and len(self.objects[uid]) < MAX_OBJECTS_PER_URL:
                    self.objects[uid].append(o)

    def _warc_page(self, page: dict, body: bytes) -> dict:
        ref = {}
        if body:
            ref = self.writer.resource(page.get("final_url") or page["url"], body, page.get("content_type") or "",
                                       ip=page.get("ip", ""))
        meta = {k: v for k, v in page.items() if not k.startswith("_")}
        meta["method_version"] = METHOD
        mref = self.writer.metadata(page.get("final_url") or page["url"], meta, refers_to=ref.get("record_id", ""))
        return {"resource": ref, "metadata": mref}

    def __call__(self, url: str, origin, pacer: Pacer) -> dict:
        info = self.by_url.get(url, {})
        uid = info.get("url_id") or url_id(url)
        page = fetch_page(url, pacer, self.busy)
        out = {"ts": now_utc(), **origin.describe(), "method_version": METHOD, "outcome": page["outcome"]}
        if page["outcome"] == "skipped_busy_ip":
            return out | {"page": {k: v for k, v in page.items() if not k.startswith("_")}}
        html = page.pop("_html", "")
        body = body_from_trace(page.get("trace_sha256", ""))
        if body_truncated(page, body):
            page["body_truncated"] = True   # in the WARC metadata too: the archived body is the first BODY_CAP bytes
        ct = page.get("content_type") or ""
        if body and not page.get("body_truncated") and not is_document_body(ct, body):
            html = decode_html(body, ct)    # the declared charset, not always UTF-8
        page["warc"] = self._warc_page(page, body)
        doc_text = ""
        if page["outcome"] == "page_ok" and is_document_body(ct, body):
            doc_text = pdf_text(body)
            page["doc_text_chars"] = len(doc_text)
            if body:
                page["doc_blob_sha256"] = store_blob(body)
        f = page_features(html, url, page.get("final_url") or url, self.cigs.get(uid, []), self.family.get(uid, set()),
                          self.objects.get(uid, []), ct, doc_text)
        f["doc_url"] = f["doc_url"] or is_document_body(ct, body)
        f["page_outcome"] = page["outcome"]
        docs, subpage, candidates = [], None, []
        if page["outcome"] == "page_ok" and not f["doc_url"] and not f["home"]:
            candidates, docs, subpage = self.documents(url, html, page.get("final_url") or url, pacer)
        return out | {"page": page, "doc_links": [{k: d[k] for k in ("url", "text", "kind", "key_act")}
                                                 for d in candidates[:50]],
                      "docs": docs, "subpage": subpage}

    def _download(self, url: str, d: dict, pacer: Pacer) -> tuple[dict, str]:
        """One document link: download (spooled), WARC records, spool removed. Returns (record, HTML text when the
        answer is an HTML page of at most 2 MB, else '')."""
        spool = WORK / self.run / "spool" / f"{os.getpid()}-{threading.get_ident()}.part"
        rec, body = fetch_document(d["url"], pacer, self.busy, spool)
        rec |= {"text": d["text"][:120], "kind": d["kind"], "key_act": d["key_act"],
                "from_subpage": bool(d.get("from_subpage"))}
        html = ""
        try:
            if body and rec.get("failure") == "html_instead_of_document" and body.stat().st_size <= 2_000_000:
                html = decode_html(body.read_bytes(), rec.get("content_type") or "")
            if body or rec.get("status"):
                ref = self.writer.resource_file(rec.get("final_url") or d["url"], body,
                                                rec.get("content_type") or "application/octet-stream",
                                                ip=rec.get("ip", "")) if body else {}
                mref = self.writer.metadata(rec.get("final_url") or d["url"], {**rec, "method_version": METHOD,
                                            "page_url": url}, refers_to=ref.get("record_id", ""))
                rec["warc"] = {"resource": ref, "metadata": mref}
        finally:
            if body:
                body.unlink(missing_ok=True)
        return rec, html

    def documents(self, url: str, html: str, base: str, pacer: Pacer,
                  known_subpage: dict | None = None) -> tuple[list, list, dict | None]:
        """Document links of the page (or of its «Documentazione» tab when the page has none) and the download of
        the first MAX_DOCS of them, all into the WARC. Returns (candidates, downloads, sub-page). `known_subpage`
        (revisit): the tab already read and archived, used as it is instead of a new request."""
        docs, subpage = [], None
        candidates = document_links(html, base)
        if not candidates:
            sp_url = subpage_link(html, base)
            if known_subpage and known_subpage.get("trace_sha256"):
                sp = dict(known_subpage)
                sp_url = sp.get("url") or sp_url
                sp_html = decode_html(body_from_trace(sp["trace_sha256"]), sp.get("content_type") or "")
            elif sp_url:
                sp = fetch_page(sp_url, pacer, self.busy)
                sp_html = sp.pop("_html", "")
                sp["warc"] = self._warc_page(sp, body_from_trace(sp.get("trace_sha256", ""))) \
                    if sp["outcome"] != "skipped_busy_ip" else {}
            if sp_url:
                sp_docs = document_links(sp_html, sp.get("final_url") or sp_url) if sp["outcome"] == "page_ok" else []
                sp["doc_links"] = len(sp_docs)
                subpage = sp
                candidates = [d | {"from_subpage": True} for d in sp_docs]
        for d in candidates[:MAX_DOCS]:
            rec, html = self._download(url, d, pacer)
            docs.append(rec)
            if rec.get("failure") == "html_instead_of_document" and html:
                # pvl-L2-0.2: the «document» is a page that links the file (Maggioli: the signature-info page of a
                # signed document, with «det_….pdf.p7m» and «det_….pdf»): one hop to its first document link
                inner = [x for x in document_links(html, rec.get("final_url") or d["url"])
                         if x["url"] != d["url"] and x["url"] != rec.get("final_url")]
                rec["followed"] = bool(inner)
                if inner:
                    sub, _ = self._download(url, inner[0] | {"from_subpage": d.get("from_subpage")}, pacer)
                    docs.append(sub | {"via": d["url"]})
        return candidates, docs, subpage


# --- state ------------------------------------------------------------------------------------------------------------

def db(run: str) -> sqlite3.Connection:
    WORK.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(WORK / f"{run}.sqlite", timeout=60, check_same_thread=False)
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript("""
      CREATE TABLE IF NOT EXISTS urls(url_id TEXT PRIMARY KEY, url TEXT, host TEXT, ip_key TEXT, model TEXT,
        stratum TEXT, n_cigs INTEGER, n_procedures INTEGER, l1_final_url TEXT, l1_content_type TEXT, l1_signals TEXT);
      CREATE TABLE IF NOT EXISTS cigs(url_id TEXT, cig TEXT, family TEXT, objects TEXT, procedure_type TEXT,
        published TEXT, PRIMARY KEY(url_id, cig));
      CREATE TABLE IF NOT EXISTS measures(url_id TEXT, origin TEXT, attempt INTEGER, ts TEXT, outcome TEXT, data TEXT,
        PRIMARY KEY(url_id, origin, attempt));
      CREATE TABLE IF NOT EXISTS results(url_id TEXT PRIMARY KEY, c5 TEXT, c5_reason TEXT, c6 TEXT, c6_reason TEXT,
        features TEXT, method_version TEXT, ts TEXT);
      CREATE TABLE IF NOT EXISTS sample_changes(url_id TEXT PRIMARY KEY, change TEXT, ts TEXT);""")
    return c


def busy_hosts(path: str) -> set[str]:
    """Hosts of an entities file of the AT discovery run (home_url, l190_url, known_at). No network."""
    hosts = set()
    for e in json.loads(Path(path).read_text(encoding="utf-8")):
        for u in [e.get("home_url"), e.get("l190_url"), *(e.get("known_at") or [])]:
            h = urlsplit(normalise(u or "")).hostname if u else ""
            if h:
                hosts.add(h.lower())
    return hosts


def busy_targets(path: str, cache: Path | None = None) -> Busy:
    """Busy targets of a job outside the shared Pacer (the AT discovery run): its hosts and the pacing keys (IP)
    they resolved to, resolved once and cached next to the run."""
    if not path:
        return Busy()
    hosts = busy_hosts(path)
    if cache and cache.exists():
        return Busy(json.loads(cache.read_text(encoding="utf-8"))["keys"], hosts)
    p = Pacer(shared=False)
    socket.setdefaulttimeout(10)
    with ThreadPoolExecutor(64) as ex:
        keys = set(ex.map(p.key_for, sorted(hosts)))
    keys = {k for k in keys if not k.startswith("host:")}
    if cache:
        cache.write_text(json.dumps({"source": str(path), "hosts": len(hosts), "keys": sorted(keys),
                                     "created": now_utc()}), encoding="utf-8")
    return Busy(keys, hosts)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def _cig_files() -> list[str]:
    monthly = sorted(CIG_DIR.glob("cig_csv_202[4-9]_*.csv"))
    batches = sorted(CIG_DIR.glob("20[2-9][0-9][0-1][0-9][0-3][0-9]-cig_csv.csv"))
    return [str(p) for p in [*monthly, *batches]]


# --- commands ---------------------------------------------------------------------------------------------------------

def _population(a, d) -> tuple[list[dict], dict]:
    """Level-1 ok_reachable URLs with their stratum, and the links as written per url_id (counts of CIGs and
    procedures). `d`: a duckdb connection."""
    l1 = d.execute(f"""SELECT url_id, url, model, host, ip, final_url, content_type, signals,
        count(*) OVER (PARTITION BY model) model_urls
        FROM read_csv('{a.level1}', header=true, all_varchar=true)
        WHERE origin_id='server' AND outcome='ok_reachable'""").fetchall()
    print(f"{now_utc()} level1 ok_reachable: {len(l1)}", flush=True)
    # one row per distinct link as written: CIGs and procedures (id_appalto: the lots of one procedure share it)
    link_rows = d.execute(f"""SELECT trim(split_part(documenti_di_gara_link, ' | ', 1)) link, count(DISTINCT cig),
        count(DISTINCT nullif(id_appalto, '')) FROM {_pvl(a)}
        WHERE coalesce(documenti_di_gara_link, '') <> '' AND cig <> '' GROUP BY 1""").fetchall()
    by_uid: dict[str, dict] = defaultdict(lambda: {"links": [], "n_cigs": 0, "n_procedures": 0})
    for link, n_cigs, n_proc in link_rows:
        n = normalise(link)
        if not n or n.startswith(INVALID):
            continue
        b = by_uid[url_id(link)]
        b["links"].append(link)
        b["n_cigs"] += n_cigs   # two spellings of one URL rarely share a CIG: an upper bound, recounted below
        b["n_procedures"] += n_proc
    del link_rows
    rows = []
    for uid, url, model, host, ip, final, ct, sig, model_urls in l1:
        b = by_uid.get(uid) or {"n_cigs": 0, "n_procedures": 0}
        r = {"url_id": uid, "url": url, "model": model, "host": host, "ip": ip, "final_url": final,
             "content_type": ct, "signals": sig or "", "model_urls": model_urls, "n_cigs": b["n_cigs"],
             "n_procedures": b["n_procedures"]}
        r["stratum"] = stratum_of(r)
        rows.append(r)
    return rows, by_uid


def _pvl(a) -> str:
    return f"read_csv('{a.pvl}', header=true, all_varchar=true)"


def write_atomic(path: Path, text: str) -> None:
    """A file replaced in one step (temporary file, then os.replace): never half written."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _store_chosen(a, d, c: sqlite3.Connection, chosen: list[dict], by_uid: dict, change: str = "",
                  excluded: list[str] = (), commit: bool = True) -> dict:
    """CIGs, procedures, lots of the same procedures and CIG objects of the chosen URLs, written to the run DB
    together with the URLs `excluded` from the sample (one transaction, committed only with `commit`)."""
    pvl = _pvl(a)
    d.execute("CREATE OR REPLACE TEMP TABLE chosen_links(link VARCHAR, url_id VARCHAR)")
    d.executemany("INSERT INTO chosen_links VALUES (?, ?)",
                  [(lk, r["url_id"]) for r in chosen for lk in by_uid[r["url_id"]]["links"]])
    per_uid: dict[str, dict] = defaultdict(lambda: {"cigs": {}, "procedures": set()})
    for uid, cig, proc, kind, pub in d.execute(f"""SELECT c.url_id, p.cig, p.id_appalto, p.tipologia,
            left(p.data_pubblicazione, 10) FROM {pvl} p
            JOIN chosen_links c ON c.link = trim(split_part(p.documenti_di_gara_link, ' | ', 1))
            WHERE p.cig <> ''""").fetchall():
        per_uid[uid]["cigs"].setdefault(cig, (kind, pub))
        if proc:
            per_uid[uid]["procedures"].add(proc)
    d.execute("CREATE OR REPLACE TEMP TABLE chosen_proc(id_appalto VARCHAR)")
    d.executemany("INSERT INTO chosen_proc VALUES (?)", [(x,) for x in {p for v in per_uid.values()
                                                                         if len(v["procedures"]) <= 50
                                                                         for p in v["procedures"]}])
    proc_cigs: dict[str, set] = defaultdict(set)
    for proc, cig in d.execute(f"""SELECT DISTINCT p.id_appalto, p.cig FROM {pvl} p
            JOIN chosen_proc USING (id_appalto) WHERE p.cig <> ''""").fetchall():
        proc_cigs[proc].add(cig)
    want = {}
    for r in chosen:
        b = per_uid[r["url_id"]]
        cigs = sorted(b["cigs"])[:MAX_CIGS_PER_URL]
        fam = set()
        for p in b["procedures"]:
            fam |= proc_cigs.get(p, set())
        r["cigs"], r["family"] = cigs, sorted(fam - set(cigs))[:2000]
        r["n_cigs"], r["n_procedures"] = len(b["cigs"]), len(b["procedures"])
        r["cig_info"] = b["cigs"]
        for cg in cigs:
            want[cg] = None
    # CIG objects from the mirror (latest version per CIG: update batches after monthly files, as level 0 R1)
    files = _cig_files()
    d.execute("CREATE OR REPLACE TEMP TABLE want(cig VARCHAR)")
    d.executemany("INSERT INTO want VALUES (?)", [(x,) for x in want])
    paths = "[" + ", ".join("'" + p.replace("'", "''") + "'" for p in files) + "]"
    rank = {p: i for i, p in enumerate(files)}
    objs: dict[str, tuple] = {}
    for cig, og, ol, tipo, fn in d.execute(f"""SELECT v.cig, v.oggetto_gara, v.oggetto_lotto, v.tipo_scelta_contraente,
            v.filename FROM read_csv({paths}, delim=';', header=true, all_varchar=true, union_by_name=true,
            ignore_errors=true, filename=true) v JOIN want USING (cig)""").fetchall():
        if cig not in objs or rank.get(fn, -1) >= objs[cig][3]:
            objs[cig] = (og or "", ol or "", tipo or "", rank.get(fn, -1))
    ts = now_utc()
    for u in excluded:
        c.execute("INSERT OR REPLACE INTO sample_changes VALUES(?,?,?)", (u, "excluded_busy", ts))
    for r in chosen:
        c.execute("INSERT INTO urls VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                  (r["url_id"], r["url"], r["host"], r["ip_key"], r["model"], r["stratum"], r["n_cigs"],
                   r["n_procedures"], r["final_url"], r["content_type"], r["signals"]))
        if change:
            c.execute("INSERT OR REPLACE INTO sample_changes VALUES(?,?,?)", (r["url_id"], change, ts))
        for cg in r["cigs"]:
            kind, pub = r["cig_info"][cg]
            og, ol, tipo, _ = objs.get(cg, ("", "", "", -1))
            c.execute("INSERT OR IGNORE INTO cigs VALUES(?,?,?,?,?,?)",
                      (r["url_id"], cg, json.dumps(r["family"] if cg == r["cigs"][0] else []),
                       json.dumps(sorted({x for x in (og, ol) if x})), tipo or kind, pub))
    if commit:
        c.commit()
    return {"cig_files": files, "cigs": len(want), "cigs_with_object": sum(1 for x in want if x in objs)}


def cmd_sample(a):
    import duckdb
    c = db(a.run)
    if c.execute("SELECT count(*) FROM urls").fetchone()[0]:
        raise SystemExit(f"run {a.run} already sampled (the sample of a run is never redrawn; see `supplement`)")
    d = duckdb.connect()
    d.execute("SET threads=4; SET memory_limit='6GB'")
    rows, by_uid = _population(a, d)
    population = Counter(r["stratum"] for r in rows)
    busy = busy_targets(a.busy_entities, WORK / f"{a.run}.busy-keys.json")
    print(f"{now_utc()} population by stratum {dict(population)}; busy IP keys {len(busy)}", flush=True)
    alloc = {s: round(ALLOCATION[s] * a.size / sum(ALLOCATION.values())) for s in STRATA}
    chosen = choose(rows, a.seed, alloc, Pacer(shared=False).key_for, busy)
    skipped_busy = Counter(r["stratum"] for r in rows if r.get("skip") == "busy_ip")
    # restartable: the rows are committed only after the manifest is on disk (an interrupted sample leaves no URL)
    st = _store_chosen(a, d, c, chosen, by_uid, commit=False)
    files = st["cig_files"]
    manifest = {
        "run": a.run, "schema": SCHEMA, "method_version": METHOD, "seed": a.seed, "size": a.size, "created": now_utc(),
        "inputs": {"level1": {"file": str(a.level1), "sha256": sha256_file(Path(a.level1)), "run": "2026-11-pvl",
                              "filter": "origin_id=server AND outcome=ok_reachable"},
                   "link_cig": {"file": str(a.pvl), "sha256": sha256_file(Path(a.pvl))},
                   "cig_mirror": {"files": len(files), "first": Path(files[0]).name if files else "",
                                  "last": Path(files[-1]).name if files else ""},
                   "busy_entities": str(a.busy_entities or ""), "busy_ip_keys": len(busy)},
        "ip_cap": IP_CAP, "allocation": alloc,
        "strata": {s: {"population": population.get(s, 0), "sample": sum(1 for r in chosen if r["stratum"] == s),
                       "skipped_busy_ip": skipped_busy.get(s, 0)} for s in STRATA},
        "urls": len(chosen), "cigs_with_object": st["cigs_with_object"], "cigs": st["cigs"]}
    write_atomic(WORK / f"{a.run}.manifest.json", json.dumps(manifest, indent=1, ensure_ascii=False))
    c.commit()
    print(json.dumps(manifest["strata"], indent=1))


def cmd_supplement(a):
    """URLs whose first measure was `skipped_busy_ip` (the busy targets are checked again before every request:
    a CDN host or a host that did not resolve at sampling time can turn out busy) leave the sample; as many URLs of
    the same stratum take their place, with the same seed and order (the next ones not yet drawn), the same IP cap
    and the busy check on host and IP. Changes in `sample_changes` and in the manifest."""
    import duckdb
    c = db(a.run)
    c.execute("CREATE TABLE IF NOT EXISTS supplement_rounds(round INTEGER PRIMARY KEY, ts TEXT)")
    c.commit()
    mpath = WORK / f"{a.run}.manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    excluded = {u for (u,) in c.execute("SELECT url_id FROM sample_changes WHERE change='excluded_busy'")}
    skipped = [(u, s) for u, s in c.execute("""SELECT m.url_id, u.stratum FROM measures m JOIN urls u USING (url_id)
                                               WHERE m.origin='server' AND m.attempt=1 AND m.outcome='skipped_busy_ip'""")
               if u not in excluded]
    if not skipped:
        print(json.dumps({"skipped": 0}))
        return 0
    # restartable (prossima versione): exclusions, substitutes and their rows are written in one transaction at the
    # end, after the manifest; an interruption before leaves the DB as it was and the next run does it all again
    ts = now_utc()
    alloc = dict(Counter(s for _, s in skipped))
    in_sample = {u for (u,) in c.execute("SELECT url_id FROM urls")}
    excluded |= {u for u, _ in skipped}
    per_ip = Counter(k for u, k in c.execute("SELECT url_id, ip_key FROM urls") if u not in excluded)
    d = duckdb.connect()
    d.execute("SET threads=4; SET memory_limit='6GB'")
    rows, by_uid = _population(a, d)
    rows = [r for r in rows if r["url_id"] not in in_sample]
    busy = busy_targets(manifest["inputs"].get("busy_entities") or "", WORK / f"{a.run}.busy-keys.json")
    chosen = choose(rows, manifest["seed"], alloc, Pacer(shared=False).key_for, busy, per_ip=per_ip)
    round_no = 1 + committed_supplement_rounds(c, manifest)
    st = _store_chosen(a, d, c, chosen, by_uid, change=f"added_supplement_{round_no}",
                       excluded=[u for u, _ in skipped], commit=False)
    c.execute("INSERT OR REPLACE INTO supplement_rounds VALUES(?,?)", (round_no, ts))
    manifest["supplements"] = [x for x in manifest.get("supplements") or [] if x.get("round", 0) < round_no]
    manifest["supplements"].append({
        "round": round_no, "created": ts, "excluded_busy": dict(alloc), "added": dict(Counter(r["stratum"] for r in chosen)),
        "cigs": st["cigs"], "cigs_with_object": st["cigs_with_object"], "ledger": True})
    write_atomic(mpath, json.dumps(manifest, indent=1, ensure_ascii=False))
    c.commit()
    print(json.dumps(manifest["supplements"][-1]))


def committed_supplement_rounds(c: sqlite3.Connection, manifest: dict) -> int:
    """Number of the last supplement round committed: the round table (written in the same transaction as the
    rows), the rounds still named in `sample_changes`, and the manifest rounds written by the code before the
    table (without «ledger», written only after the commit). A round in the manifest with «ledger» but not in the
    table was never committed and does not count. Rows of a round later excluded do not lower the count."""
    n = c.execute("SELECT coalesce(max(round), 0) FROM supplement_rounds").fetchone()[0]
    for (ch,) in c.execute("SELECT DISTINCT change FROM sample_changes WHERE change LIKE 'added_supplement_%'"):
        tail = ch.rsplit("_", 1)[-1]
        if tail.isdigit():
            n = max(n, int(tail))
    for x in manifest.get("supplements") or []:
        if not x.get("ledger"):
            n = max(n, int(x.get("round") or 0))
    return n


def cmd_measure(a):
    c = db(a.run)
    manifest = json.loads((WORK / f"{a.run}.manifest.json").read_text(encoding="utf-8"))
    busy = busy_targets(manifest["inputs"].get("busy_entities") or "", WORK / f"{a.run}.busy-keys.json")
    origin = origins.SERVER
    done = {u for (u,) in c.execute("SELECT url_id FROM measures WHERE origin=? AND attempt=1", (origin.id,))}
    if a.retry_dns:
        # first measures lost to the local resolver (rc 6 or «Resolving timed out»): measured again, same attempt
        redo = {u for u, d in c.execute("SELECT url_id, data FROM measures WHERE origin=? AND attempt=1 AND "
                                        "outcome='page_error'", (origin.id,))
                if dns_failure((json.loads(d).get("page") or {}).get("curl_rc"),
                               (json.loads(d).get("page") or {}).get("error") or "")}
        print(f"{now_utc()} measured again after a resolver failure: {len(redo)}", flush=True)
        done -= redo
    todo = [(u, url, 1) for u, url in c.execute("SELECT url_id, url FROM urls ORDER BY url_id") if u not in done]
    if a.limit:
        todo = todo[:a.limit]
    print(f"{now_utc()} level2 {a.run}: to measure {len(todo)} (done {len(done)})", flush=True)
    scanner.run_measures(c, todo, origin, a.parallel, Measurer(a.run, c, busy), normalise)


def _load(c: sqlite3.Connection) -> tuple[dict, dict, dict, dict]:
    urls = {r[0]: dict(zip(("url_id", "url", "host", "ip_key", "model", "stratum", "n_cigs", "n_procedures"), r))
            for r in c.execute("SELECT url_id, url, host, ip_key, model, stratum, n_cigs, n_procedures FROM urls")}
    cigs, fam, objs = defaultdict(list), defaultdict(set), defaultdict(list)
    for uid, cig, f, o in c.execute("SELECT url_id, cig, family, objects FROM cigs"):
        cigs[uid].append(cig)
        fam[uid].update(json.loads(f or "[]"))
        for x in json.loads(o or "[]"):
            if x not in objs[uid] and len(objs[uid]) < MAX_OBJECTS_PER_URL:
                objs[uid].append(x)
    return urls, cigs, fam, objs


def classify_measure(m: dict, u: dict, cigs: list, fam: set, objs: list) -> dict:
    """Offline C5/C6 for one stored measure: the page body comes back from the archive (trace blob)."""
    page = m.get("page") or {}
    outcome = m.get("outcome")
    if outcome == "page_ok" and page.get("curl_rc") not in COMPLETE_RC:
        outcome = "page_error"   # prossima versione: an answer cut by a timeout is not a page read
    out = {"page_outcome": outcome}
    html, doc_text = "", ""
    ct = page.get("content_type") or header(trace_headers(page.get("trace_sha256", "")), "content-type")
    is_doc, truncated = False, False
    if page.get("trace_sha256"):
        body = body_from_trace(page["trace_sha256"])
        truncated = body_truncated(page, body)
        is_doc = is_document_body(ct, body)
        if is_doc:
            doc_text = pdf_text(body)
        else:
            html = decode_html(body, ct)
    f = page_features(html, u["url"], page.get("final_url") or u["url"], cigs, fam, objs, ct, doc_text)
    f |= out
    f["doc_url"] = f["doc_url"] or is_doc
    f["body_truncated"] = truncated
    c5, r5 = classify_c5(f, u.get("n_procedures") or 1, u["url"])
    c6, r6 = classify_c6(c5, f, m.get("docs") or [], m.get("subpage"))
    if truncated and not f["doc_url"]:
        # prossima versione: what is beyond the archived bytes is unknown, so no finding rests on an absence
        if c5 == "generic" and r5 in TRUNCATION_SENSITIVE:
            c5, r5, c6, r6 = "not_decidable", "body_truncated", "not_assessed", "c5_not_decidable"
        elif c6 == "absent":
            c6, r6 = "not_decidable", "body_truncated"
    f["docs_downloaded"] = sum(1 for d in m.get("docs") or [] if is_document(d))
    f["docs_tried"] = len(m.get("docs") or [])
    return {"c5": c5, "c5_reason": r5, "c6": c6, "c6_reason": r6, "features": f}


def cmd_revisit(a):
    """Second pass on measured pages, with the rules of today: a page read now, not a document and not a home, with
    no document tried and no sub-page read, but with document links or a «Documentazione»/«Pubblicazioni» tab by
    the current rules, gets them now (same client, Pacer, WARC). The measure keeps its page; `revisit` records when."""
    c = db(a.run)
    manifest = json.loads((WORK / f"{a.run}.manifest.json").read_text(encoding="utf-8"))
    busy = busy_targets(manifest["inputs"].get("busy_entities") or "", WORK / f"{a.run}.busy-keys.json")
    excluded = _excluded(c)
    todo = []
    for uid, data in c.execute("SELECT url_id, data FROM measures WHERE origin='server' AND attempt=1 "
                               "AND outcome='page_ok'").fetchall():
        m = json.loads(data)
        if uid in excluded or any(is_document(d) for d in m.get("docs") or []):
            continue
        page = m.get("page") or {}
        body = body_from_trace(page.get("trace_sha256", ""))
        ct = page.get("content_type") or header(trace_headers(page.get("trace_sha256", "")), "content-type")
        final = page.get("final_url") or ""
        if not body or is_document_body(ct, body) or is_home_url(final):
            continue
        html = decode_html(body, ct)
        tried = {d.get("url") for d in m.get("docs") or []}
        cands = [d["url"] for d in document_links(html, final)[:MAX_DOCS]]
        sub = m.get("subpage") or {}
        if not cands and sub.get("outcome") == "page_ok" and sub.get("trace_sha256"):
            # the tab already read: its document links by today's rules (script links since pvl-L2-0.2)
            cands = [d["url"] for d in document_links(decode_html(body_from_trace(sub["trace_sha256"]),
                                                                  sub.get("content_type") or ""),
                                                      sub.get("final_url") or sub.get("url") or "")[:MAX_DOCS]]
        unfollowed = any(d.get("failure") == "html_instead_of_document" and "followed" not in d
                         for d in m.get("docs") or [])
        if (cands and not set(cands) <= tried) or unfollowed or \
                (not cands and not m.get("subpage") and subpage_link(html, final)):
            todo.append((uid, final, html, m))
    print(f"{now_utc()} revisit {a.run}: {len(todo)} pages", flush=True)
    if a.limit:
        todo = todo[:a.limit]
    meas = Measurer(a.run, c, busy)
    pacer = Pacer()
    lock = threading.Lock()
    groups: dict[str, list] = defaultdict(list)
    for t in todo:
        groups[pacer.key_for(urlsplit(t[1]).hostname or "")].append(t)

    def work(group):
        for uid, final, html, m in group:
            try:
                cands, docs, sub = meas.documents(m.get("page", {}).get("url") or final, html, final, pacer,
                                                  known_subpage=m.get("subpage"))
            except Exception as e:  # noqa: BLE001
                cands, docs, sub = [], [{"url": final, "failure": f"tool_error: {type(e).__name__}"}], None
            m |= {"doc_links": [{k: d[k] for k in ("url", "text", "kind", "key_act")} for d in cands[:50]],
                  "docs": docs, "subpage": sub, "revisit": {"ts": now_utc(), "method_version": METHOD}}
            with lock:
                c.execute("UPDATE measures SET data=? WHERE url_id=? AND origin='server' AND attempt=1",
                          (json.dumps(m, ensure_ascii=False), uid))
                c.commit()

    with ThreadPoolExecutor(a.parallel) as ex:
        list(ex.map(work, sorted(groups.values(), key=len, reverse=True)))
    print(f"{now_utc()} revisit done", flush=True)


def _excluded(c: sqlite3.Connection) -> set[str]:
    """URLs taken out of the sample (busy targets at measure time, replaced by `supplement`)."""
    return {u for (u,) in c.execute("SELECT url_id FROM sample_changes WHERE change='excluded_busy'")}


def cmd_classify(a):
    c = db(a.run)
    urls, cigs, fam, objs = _load(c)
    excluded = _excluded(c)
    c.executemany("DELETE FROM results WHERE url_id=?", [(u,) for u in excluded])
    n = 0
    for uid, data in c.execute("SELECT url_id, data FROM measures WHERE origin='server' AND attempt=1").fetchall():
        if uid in excluded:
            continue
        m = json.loads(data)
        r = classify_measure(m, urls[uid], cigs[uid], fam[uid], objs[uid])
        c.execute("INSERT OR REPLACE INTO results VALUES(?,?,?,?,?,?,?,?)",
                  (uid, r["c5"], r["c5_reason"], r["c6"], r["c6_reason"], json.dumps(r["features"], ensure_ascii=False),
                   METHOD, now_utc()))
        n += 1
    c.commit()
    print(json.dumps(_summary(c), indent=1, ensure_ascii=False))
    return 0 if n else 2


def _summary(c: sqlite3.Connection) -> dict:
    rows = c.execute("""SELECT u.stratum, r.c5, r.c5_reason, r.c6, r.c6_reason FROM results r JOIN urls u USING (url_id)""").fetchall()
    excluded = _excluded(c)
    return {"urls": c.execute("SELECT count(*) FROM urls").fetchone()[0] - len(excluded),
            "excluded_busy": len(excluded), "classified": len(rows),
            "page_outcome": dict(Counter(o for u, o in c.execute(
                "SELECT url_id, outcome FROM measures WHERE origin='server' AND attempt=1") if u not in excluded)),
            "c5": dict(Counter(r[1] for r in rows)), "c5_reason": dict(Counter(r[2] for r in rows).most_common()),
            "c6": dict(Counter(r[3] for r in rows)),
            "c6_reason": dict(Counter(r[4].split(":")[0] for r in rows).most_common()),
            "c5_by_stratum": {s: dict(Counter(r[1] for r in rows if r[0] == s)) for s in STRATA},
            "c6_by_stratum": {s: dict(Counter(r[3] for r in rows if r[0] == s)) for s in STRATA}}


EXPORT_FIELDS = ["url_id", "url", "host", "stratum", "n_cigs", "n_procedures", "page_outcome", "status", "final_url",
                 "content_type", "c5", "c5_reason", "c6", "c6_reason", "cigs_found", "foreign_cigs", "object_match",
                 "home", "section_title", "js_shell", "doc_links", "docs_tried", "docs_downloaded", "doc_sha256",
                 "page_trace_sha256", "page_body_sha256", "warc_file", "ts", "method_version"]


def cmd_export(a):
    c = db(a.run)
    urls = {r[0]: r for r in c.execute("SELECT url_id, url, host, stratum, n_cigs, n_procedures FROM urls")}
    meas = {uid: json.loads(d) for uid, d in c.execute(
        "SELECT url_id, data FROM measures WHERE origin='server' AND attempt=1")}
    dest = WORK / a.run
    dest.mkdir(parents=True, exist_ok=True)
    rows = []
    versions = Counter()
    for uid, c5, r5, c6, r6, feat, ts, version in c.execute(
            "SELECT url_id, c5, c5_reason, c6, c6_reason, features, ts, method_version FROM results ORDER BY url_id"):
        versions[version or ""] += 1
        f, m, u = json.loads(feat), meas.get(uid, {}), urls[uid]
        p = m.get("page") or {}
        rows.append({"url_id": uid, "url": u[1], "host": u[2], "stratum": u[3], "n_cigs": u[4], "n_procedures": u[5],
                     "page_outcome": m.get("outcome", ""), "status": p.get("status") or "",
                     "final_url": p.get("final_url", ""), "content_type": p.get("content_type", ""),
                     "c5": c5, "c5_reason": r5, "c6": c6, "c6_reason": r6,
                     "cigs_found": len(f.get("cigs_found") or []), "foreign_cigs": f.get("foreign_cigs", 0),
                     "object_match": f.get("object_match", ""), "home": int(bool(f.get("home"))),
                     "section_title": int(bool(f.get("section_title"))), "js_shell": int(bool(f.get("js_shell"))),
                     "doc_links": f.get("doc_links", 0), "docs_tried": f.get("docs_tried", 0),
                     "docs_downloaded": f.get("docs_downloaded", 0),
                     "doc_sha256": ";".join(d.get("sha256", "") for d in m.get("docs") or [] if is_document(d)),
                     "page_trace_sha256": p.get("trace_sha256", ""), "page_body_sha256": p.get("body_sha256", ""),
                     "warc_file": ((p.get("warc") or {}).get("metadata") or {}).get("file", ""),
                     "ts": m.get("ts", ""), "method_version": version or ""})  # the version that classified it
    if set(versions) != {METHOD}:
        print(f"warning: results classified with {dict(versions)}, code at {METHOD}: run `classify` first",
              file=sys.stderr)
    with (dest / "level2.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=EXPORT_FIELDS)
        w.writeheader()
        w.writerows(rows)
    warcs = sorted((dest / "warc").glob("*.warc.gz"))
    summary = {"schema": SCHEMA, "run": a.run, "method_version": METHOD, "generated": now_utc(),
               "results_method_versions": dict(versions), **_summary(c),
               "warc": [{"file": p.name, "bytes": p.stat().st_size, "sha256": sha256_file(p)} for p in warcs],
               "manifest": json.loads((WORK / f"{a.run}.manifest.json").read_text(encoding="utf-8"))}
    (dest / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("urls", "classified", "c5", "c6")}, ensure_ascii=False))


# --- hand check: review sample and evaluation ---------------------------------------------------------------------

REVIEW_LABELS = {"c5": ("specific", "generic", "unclear"), "c6": ("present", "absent", "unclear")}
REVIEW_PLAN = {"c5": {"generic": 35, "specific": 35, "not_decidable": 30},
               "c6": {"present": 35, "absent": 35, "not_decidable": 30}}
# evaluation set (closing criterion of W1-6, critic §5: precision >= 90% on 100 hand-checked cases per characteristic):
# only DECIDED cases, half per class; the share of `not_decidable` is a coverage figure of the run, not an error
REVIEW_PLAN_EVAL = {"c5": {"generic": 50, "specific": 50}, "c6": {"present": 50, "absent": 50}}


def review_draw(results: list[tuple[str, str]], plan: dict, seed: str, exclude: set[str], n: int) -> list[tuple[str, str]]:
    """Stratified draw by predicted outcome (deterministic). Short strata give their places to the others."""
    by: dict[str, list] = defaultdict(list)
    for uid, pred in results:
        if uid not in exclude and pred in plan:
            by[pred].append(uid)
    for k in by:
        by[k].sort(key=lambda u: sample_key(u, seed))
    total = sum(plan.values())
    quota = {k: min(round(v * n / total), len(by[k])) for k, v in plan.items()}
    spare = n - sum(quota.values())
    for k in sorted(plan, key=lambda k: -len(by[k])):
        extra = min(spare, len(by[k]) - quota[k])
        quota[k] += max(0, extra)
        spare -= max(0, extra)
    return [(u, k) for k in plan for u in by[k][:quota[k]]]


def cmd_review(a):
    """Writes review-<char>-<set>.csv WITHOUT the prediction (blind hand check) and a key file with it."""
    c = db(a.run)
    ch = a.characteristic
    col = "c5" if ch == "c5" else "c6"
    # only pages read now: an unreadable page cannot be checked by hand (its C5/C6 is «not_decidable» by rule)
    res = [(u, p) for u, p, f in c.execute(f"SELECT url_id, {col}, features FROM results")
           if json.loads(f).get("page_outcome") == "page_ok"]
    dest = WORK / a.run / "review"
    dest.mkdir(parents=True, exist_ok=True)
    exclude = set()
    for p in dest.glob("review-*-*.key.csv"):
        if f"-{a.set}." in p.name and p.name.startswith(f"review-{ch}-"):
            continue
        with p.open(encoding="utf-8") as fh:
            exclude |= {r["url_id"] for r in csv.DictReader(fh)}
    if ch == "c6":
        res = [(u, p) for u, p in res if p != "not_assessed"]
    plan = (REVIEW_PLAN_EVAL if a.set.startswith("eval") else REVIEW_PLAN)[ch]
    drawn = review_draw(res, plan, f"{a.run}:{ch}:{a.set}", exclude, a.n)
    urls = dict(c.execute("SELECT url_id, url FROM urls"))
    target = dest / f"review-{ch}-{a.set}.csv"
    if target.exists() and not getattr(a, "force", False):
        with target.open(encoding="utf-8") as fh:
            if any((r.get("label") or "").strip() for r in csv.DictReader(fh)):
                raise SystemExit(f"{target.name} has hand labels: not rewritten (use --force to draw it again)")
    with target.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["url_id", "url", "label", "note"])
        for uid, _ in sorted(drawn, key=lambda x: sample_key(x[0], "order")):
            w.writerow([uid, urls[uid], "", ""])
    with (dest / f"review-{ch}-{a.set}.key.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["url_id", "predicted"])
        w.writerows(sorted(drawn))
    print(json.dumps({"characteristic": ch, "set": a.set, "drawn": len(drawn),
                      "by_predicted": dict(Counter(p for _, p in drawn)), "excluded": len(exclude)}))


def evaluate(pred: dict[str, str], label: dict[str, str], population: dict[str, int], positive: str,
             negative: str) -> dict:
    """Precision per predicted class (Wilson 95%), overall precision of the decisions and estimated recall of both
    classes, weighting the review strata by their population (`population`: predicted class -> URLs in the run)."""
    out = {"n": 0, "by_predicted": {}}
    cells: dict[tuple[str, str], int] = Counter()
    for uid, p in pred.items():
        lab = label.get(uid, "")
        if not lab:
            continue
        cells[(p, lab)] += 1
        out["n"] += 1
    for p in sorted({p for p, _ in cells}):
        n = sum(v for (pp, _), v in cells.items() if pp == p)
        row = {"n": n, "labels": {lab: v for (pp, lab), v in cells.items() if pp == p}}
        if p in (positive, negative):
            k = cells[(p, p)]
            row |= {"correct": k, "precision": round(k / n, 4) if n else None, "wilson95": wilson(k, n),
                    "error_rate": round(1 - k / n, 4) if n else None}
        out["by_predicted"][p] = row
    decided = [p for p in (positive, negative) if out["by_predicted"].get(p, {}).get("n")]
    k = sum(cells[(p, p)] for p in decided)
    n = sum(out["by_predicted"][p]["n"] for p in decided)
    out["decided_unweighted"] = {"n": n, "correct": k, "precision": round(k / n, 4) if n else None,
                                 "wilson95": wilson(k, n)}
    # population-weighted estimates (stratified by predicted class)
    share = {}
    for p, row in out["by_predicted"].items():
        tot = row["n"]
        share[p] = {lab: v / tot for lab, v in row["labels"].items()} if tot else {}
    est = {}
    for cls in (positive, negative):
        true_total = sum(population.get(p, 0) * share.get(p, {}).get(cls, 0) for p in share)
        hit = population.get(cls, 0) * share.get(cls, {}).get(cls, 0)
        est[cls] = {"estimated_true": round(true_total, 1), "recall": round(hit / true_total, 4) if true_total else None}
    wd = sum(population.get(p, 0) for p in decided)
    out["decided_weighted_precision"] = round(sum(population.get(p, 0) * share[p].get(p, 0) for p in decided) / wd, 4) \
        if wd else None
    out["recall_estimate"] = est
    unclear = sum(v for (_, lab), v in cells.items() if lab == "unclear")
    out["unclear_labels"] = unclear
    return out


def cmd_evaluate(a):
    c = db(a.run)
    dest = WORK / a.run / "review"
    report = {"run": a.run, "set": a.set, "method_version": METHOD, "generated": now_utc(),
              "threshold_precision": 0.90}
    for ch, pos, neg in (("c5", "generic", "specific"), ("c6", "absent", "present")):
        key, lab = dest / f"review-{ch}-{a.set}.key.csv", dest / f"review-{ch}-{a.set}.csv"
        if not key.exists() or not lab.exists():
            continue
        with key.open(encoding="utf-8") as fh:
            pred = {r["url_id"]: r["predicted"] for r in csv.DictReader(fh)}
        # the prediction is re-read from `results` to check the key is current (same method version)
        cur = dict(c.execute(f"SELECT url_id, {ch} FROM results"))
        stale = sorted(u for u in pred if cur.get(u) != pred[u])
        with lab.open(encoding="utf-8") as fh:
            labels = {r["url_id"]: r["label"].strip() for r in csv.DictReader(fh)}
        bad = sorted({v for v in labels.values() if v and v not in REVIEW_LABELS[ch]})
        if bad:
            raise SystemExit(f"{lab.name}: unknown labels {bad} (allowed: {REVIEW_LABELS[ch]})")
        readable = {u for u, f in c.execute("SELECT url_id, features FROM results")
                    if json.loads(f).get("page_outcome") == "page_ok"}
        population = Counter(v for u, v in cur.items() if u in readable and (ch != "c6" or v != "not_assessed"))
        ev = evaluate(pred, labels, dict(population), pos, neg)
        ev["stale_predictions"] = len(stale)
        ev["population"] = dict(population)
        ev["unlabelled"] = sum(1 for u in pred if not labels.get(u))
        ok = [ev["by_predicted"].get(p, {}).get("precision") for p in (pos, neg)]
        # a key that no longer matches the results measures an older rule: it never meets the threshold
        ev["meets_threshold"] = not stale and all(x is not None and x >= 0.90 for x in ok)
        report[ch] = ev
    out = dest / f"evaluation-{a.set}.json"
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=1, ensure_ascii=False))


LOOSE_FILE = re.compile(r"\.(?:pdf|p7m|p7s|zip|rar|7z|docx?|xlsx?|odt|ods|rtf)\b|download|scarica|allegat|documen|"
                        r"\bfile|atti\b|bando|determin|disciplinare|capitolato", re.I)


def evidence_card(m: dict, u: dict, cigs: list, objs: list, chars: int = 700) -> dict:
    """What the hand check looks at, from the archive only (no network): URL, final URL, title and h1, the CIGs and
    objects of the notices, the visible text (start and around the first CIG or object found), the document links
    and the download results. The prediction is NOT in the card (blind check)."""
    page = m.get("page") or {}
    body = body_from_trace(page.get("trace_sha256", ""))
    ct = page.get("content_type") or header(trace_headers(page.get("trace_sha256", "")), "content-type")
    is_doc = is_document_body(ct, body)
    html = "" if is_doc else RX_COMMENT.sub(" ", decode_html(body, ct))
    text = pdf_text(body) if is_doc else visible_text(html)
    t_norm = text.upper()
    hit = next((t_norm.find(c.upper()) for c in cigs if c.upper() in t_norm), -1)
    if hit < 0:
        for o in objs:
            k = norm(o)[:30]
            j = norm(text).find(k) if k else -1
            if j >= 0:
                hit = max(0, int(j * len(text) / max(1, len(norm(text)))))
                break
    card = {"url_id": u["url_id"], "url": u["url"], "final_url": page.get("final_url", ""),
            "page_outcome": m.get("outcome"), "status": page.get("status"), "content_type": ct,
            "title": (visible_text((RX_TITLE.search(html) or [None, ""])[1]) if html else "")[:160],
            "h1": (visible_text((RX_H1.search(html) or [None, ""])[1]) if html else "")[:160],
            "n_cigs": u.get("n_cigs"), "n_procedures": u.get("n_procedures"), "cigs": cigs[:3],
            "objects": [o[:160] for o in objs[:2]], "text_chars": len(text),
            "text_start": text[:chars], "text_at_match": text[max(0, hit - 200):hit + chars - 200] if hit >= 0 else "",
            "doc_links": [f"{d['text'][:60]} | {d['url'][-60:]}" for d in (m.get("doc_links") or [])[:6]],
            "docs": [{k: d.get(k) for k in ("status", "magic", "content_type", "bytes", "failure", "from_subpage")}
                     for d in m.get("docs") or []],
            "subpage": {k: (m.get("subpage") or {}).get(k) for k in ("url", "outcome", "doc_links")}
            if m.get("subpage") else None}
    # a wider lens than the rule, for the hand check of C6: every link that looks like a file or a download, on the
    # page and on the sub-page read, so that a document the rule missed is seen
    loose = []
    sub = m.get("subpage") or {}
    for h, base in ((html, page.get("final_url") or u["url"]),
                    (decode_html(body_from_trace(sub.get("trace_sha256", "")), sub.get("content_type") or "")
                     if sub else "",
                     sub.get("final_url") or "")):
        for t, link in links(h, base):
            if LOOSE_FILE.search(t) or LOOSE_FILE.search(urlsplit(link).path + "?" + urlsplit(link).query):
                loose.append(f"{t[:50]} | {link[-70:]}")
    card["loose_links"] = loose[:14]
    card["loose_links_total"] = len(loose)
    return card


def cmd_show(a):
    c = db(a.run)
    urls, cigs, fam, objs = _load(c)
    ids = [x.strip() for x in a.ids.split(",") if x.strip()]
    if a.review:
        with open(a.review, encoding="utf-8") as fh:
            ids += [r["url_id"] for r in csv.DictReader(fh)][a.offset:a.offset + a.n]
    for uid in ids:
        row = c.execute("SELECT data FROM measures WHERE url_id=? AND origin='server' AND attempt=1", (uid,)).fetchone()
        if not row:
            print(json.dumps({"url_id": uid, "missing": True}))
            continue
        print(json.dumps(evidence_card(json.loads(row[0]), urls[uid], cigs[uid], objs[uid], a.chars),
                         ensure_ascii=False, indent=None))


def warc_check(ref: dict, sha256: str, warc_dir: Path) -> str:
    """ok | missing | unreadable | digest_mismatch: the WARC record named by `ref` holds a block whose sha256 is
    `sha256` (the C6 evidence of one document)."""
    if not ref or not ref.get("file"):
        return "missing"
    try:
        fields, block = warc.read_record(warc_dir / ref["file"], ref["offset"], ref["length"])
    except (OSError, EOFError, ValueError, gzip.BadGzipFile):
        return "unreadable"
    got = hashlib.sha256(block).hexdigest()
    if got != sha256 or fields.get("WARC-Block-Digest") != "sha256:" + got:
        return "digest_mismatch"
    return "ok"


def cmd_verify_warc(a):
    """Every C6 «present» has its evidence in the WARC: the downloaded document (or the page that is the document)
    is read back from its record and its sha256 checked. Offline; writes warc-check.json next to the export."""
    c = db(a.run)
    wd = WORK / a.run / "warc"
    res = dict(c.execute("SELECT url_id, c6_reason FROM results WHERE c6='present'"))
    out, bad = Counter(), []
    for uid, data in c.execute("SELECT url_id, data FROM measures WHERE origin='server' AND attempt=1"):
        if uid not in res:
            continue
        m = json.loads(data)
        if res[uid] == "link_is_document":
            p = m.get("page") or {}
            body = body_from_trace(p.get("trace_sha256", ""))
            st = warc_check((p.get("warc") or {}).get("resource") or {}, hashlib.sha256(body).hexdigest(), wd)
            if st == "ok" and body_truncated(p, body):
                st = "truncated"   # the record holds only the first BODY_CAP bytes of the document
        else:
            sts = [warc_check((d.get("warc") or {}).get("resource") or {}, d.get("sha256", ""), wd)
                   for d in m.get("docs") or [] if is_document(d)]
            st = "ok" if "ok" in sts else (sts[0] if sts else "missing")
        out[st] += 1
        if st != "ok":
            bad.append({"url_id": uid, "c6_reason": res[uid], "check": st})
    report = {"run": a.run, "method_version": METHOD, "generated": now_utc(), "c6_present": len(res),
              "evidence": dict(out), "not_ok": bad}
    (WORK / a.run / "warc-check.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("c6_present", "evidence")}))
    # «truncated» is reported in not_ok but is not a failure: the record matches the archived bytes (exit code as
    # before for the callers; 1 only for missing or mismatching evidence)
    return 0 if out.get("ok", 0) + out.get("truncated", 0) == len(res) else 1


def cmd_status(a):
    c = db(a.run)
    print(json.dumps({"urls": c.execute("SELECT count(*) FROM urls").fetchone()[0],
                      "measures": dict(c.execute("SELECT outcome, count(*) FROM measures GROUP BY 1").fetchall()),
                      "results": c.execute("SELECT count(*) FROM results").fetchone()[0]}))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["sample", "supplement", "measure", "revisit", "classify", "export", "review",
                                        "evaluate", "show", "status", "verify-warc"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--seed", default="")
    ap.add_argument("--size", type=int, default=3000)
    ap.add_argument("--busy-entities", default="")
    ap.add_argument("--parallel", type=int, default=16)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--retry-dns", action="store_true", help="measure: redo first measures lost to the local resolver")
    ap.add_argument("--characteristic", choices=["c5", "c6"], default="c5")
    ap.add_argument("--set", default="eval")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--ids", default="", help="show: url_id separated by commas")
    ap.add_argument("--review", default="", help="show: a review CSV (cards of its rows)")
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--chars", type=int, default=700)
    ap.add_argument("--force", action="store_true", help="review: draw again a set that already has hand labels")
    ap.add_argument("--level1", default=str(LEVEL1))
    ap.add_argument("--pvl", default=str(LINK_CIG))
    a = ap.parse_args(argv)
    if a.command == "sample" and not a.seed:
        ap.error("--seed is required for sample (it goes in the run manifest)")
    if a.command == "sample" and a.size > 3000:
        ap.error("the level-2 sample is at most 3,000 URLs: the full run waits for D5 and D8")
    return {"sample": cmd_sample, "supplement": cmd_supplement, "measure": cmd_measure, "revisit": cmd_revisit, "classify": cmd_classify, "export": cmd_export,
            "review": cmd_review, "evaluate": cmd_evaluate, "show": cmd_show, "status": cmd_status,
            "verify-warc": cmd_verify_warc}[a.command](a) or 0


if __name__ == "__main__":
    sys.exit(main())
