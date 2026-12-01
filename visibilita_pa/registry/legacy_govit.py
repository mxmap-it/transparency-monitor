"""Domini .gov.it scaduti e host interni (decisione di Fabio del 1/12/2026, METODO «Domini .gov.it scaduti»).

Molti enti non centrali (soprattutto scuole) dichiarano ancora in IndicePA un sito `.gov.it` che non risolve più in
DNS: dal 2020-2021 le scuole sono passate a `.edu.it` e il dominio `.gov.it` è riservato alle amministrazioni
centrali. Lo stesso vale per i link pubblicati nella PVL, dove compaiono anche host interni o di collaudo
(`redazione-sito.int.guardiacostiera.gov.it`, `sitointernet-val.int.…`).

- **Lato IPA** (`ipa_site_legacy_govit`): ente non centrale il cui sito `.gov.it` dichiarato non risolve. Si cerca
  il sito che lo sostituisce (`<radice>.edu.it` per le scuole, poi `<radice>.it`) e lo si conferma sulla pagina
  stessa: codice fiscale, codice meccanografico (scuole) o denominazione. Confermato: «sito dichiarato in IPA
  scaduto, sostituito da X», e la mappa AT usa X. Altrimenti «sito non trovato». Mai una violazione.
- **Lato PVL**: un link a un host `.gov.it` che non risolve (`invalid_link_legacy_govit`) o a un host interno o di
  collaudo (`invalid_link_internal_host`) è un difetto del link, non una sezione AT e non una nuova categoria di
  violazione.

**Violazioni tipizzate (legacy-govit-0.2, decisione di Fabio del 1/12/2026 sera).** Un link PVL scritto male È una
violazione, con un tipo esplicito e mai un semplice «irraggiungibile». Tre tipi, in quest'ordine:
1. `invalid_link_internal_host`: host interno o di collaudo (sotto il dominio registrato un'etichetta `int`, `*-val`
   o `redazione-*`);
2. `invalid_link_host_typo`: l'host non risolve nel DNS e (a) differisce solo per `www.` da un host vivo dello
   stesso ente (host che l'ente stesso, o un ufficio dello stesso ente aggregato, usa in altri link PVL o dichiara
   in IPA), oppure (b) è nell'elenco esplicito di varianti sbagliate `link_host_typos.csv`, rivisto a mano, con
   l'host corretto vivo;
3. `invalid_link_legacy_govit`: host `.gov.it` che non risolve, né con né senza `www.`, e non è un refuso.
«Non risolve» è l'unico criterio di «non serve»: non si fanno richieste HTTP ai refusi. Il dato è deterministico:
livello `measured`.

Solo codici, host e denominazioni di enti: nessun dato personale.
"""
from __future__ import annotations

import re
import socket
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
import csv

DEFECT_IPA = "ipa_site_legacy_govit"
LINK_LEGACY = "invalid_link_legacy_govit"
LINK_INTERNAL = "invalid_link_internal_host"
LINK_TYPO = "invalid_link_host_typo"
LINK_DEFECTS = (LINK_INTERNAL, LINK_TYPO, LINK_LEGACY)
TYPOS = Path(__file__).with_name("link_host_typos.csv")
STATUS_REPLACED = "replaced"          # sito scaduto, sostituto confermato sulla pagina
STATUS_NOT_FOUND = "not_found"        # sito scaduto, nessun sostituto confermato
STATUS_RESOLVES = "resolves"          # il .gov.it risolve: nessun difetto
STATUSES = (STATUS_REPLACED, STATUS_NOT_FOUND, STATUS_RESOLVES)
# amministrazioni centrali (Codice_Categoria IPA): per loro il .gov.it è il dominio proprio
CENTRAL_CATEGORIES = {"C1", "C2", "C10", "C11"}
SCHOOL_CATEGORY = "L33"
LABELS = {
    STATUS_REPLACED: "sito dichiarato in IPA scaduto, sostituito da {successor}",
    STATUS_NOT_FOUND: "sito dichiarato in IPA scaduto, sito non trovato",
    LINK_LEGACY: "link a un dominio .gov.it che non esiste più",
    LINK_INTERNAL: "link a un host interno o di collaudo, non raggiungibile dal pubblico",
    LINK_TYPO: "link con l'indirizzo scritto male (host inesistente, variante di un host vivo)",
}


def read_typos(path: Path = TYPOS) -> dict[str, str]:
    """{host sbagliato: host corretto} dall'elenco esplicito rivisto a mano."""
    if not path or not Path(path).exists():
        return {}
    with open(path, encoding="utf-8", newline="") as f:
        return {r["typo_host"].strip().lower(): r["correct_host"].strip().lower() for r in csv.DictReader(f)}


def classify_link_host(host: str, alive: dict[str, bool], entity_hosts: set[str],
                       typos: dict[str, str]) -> tuple[str, str]:
    """(tipo di violazione, host corretto) per l'host di un link PVL; ("", "") se l'host non ha difetti.

    alive: risoluzione DNS degli host .gov.it e delle varianti www (resolve_many); entity_hosts: host usati o
    dichiarati dallo stesso ente (aggregato)."""
    h = (host or "").lower()
    if not h:
        return "", ""
    if internal_host(h):
        return LINK_INTERNAL, ""
    if h in typos and alive.get(typos[h], True):
        return LINK_TYPO, typos[h]
    if not is_govit(h) or alive.get(h, True):
        return "", ""
    for v in variants(h)[1:]:
        if alive.get(v) and v in entity_hosts:
            return LINK_TYPO, v
    if dead_domain(h, alive):
        return LINK_LEGACY, ""
    return "", ""


def host_of(url: str) -> str:
    u = (url or "").strip()
    if not u:
        return ""
    if "://" not in u:
        u = "http://" + u
    try:
        return (urlsplit(u).hostname or "").lower().strip(".")
    except ValueError:
        return ""


def is_govit(host: str) -> bool:
    return host.endswith(".gov.it")


lg_is_govit = is_govit


def registrable_labels(host: str) -> int:
    """Etichette del dominio registrato: 3 per .gov.it/.edu.it (es. `interno.gov.it`), altrimenti 2."""
    return 3 if host.endswith((".gov.it", ".edu.it")) else 2


INTERNAL_LABELS = ("int", "intranet")


def internal_host(host: str) -> bool:
    """Host interno, di redazione o di collaudo: sotto il dominio registrato un'etichetta `int` o `intranet`, che
    finisce in `-val`, che comincia con `redazione-` o con `editing` (redazione del CMS, es. `editingei.difesa.it`),
    o che contiene `cms-prod` (back-end del CMS, es. `portei-cms-prod.difesa.it`). Il nome del dominio registrato non
    conta: `asst-val.it` è il dominio di un'ASST, non un collaudo."""
    labels = (host or "").lower().split(".")
    sub = labels[: max(0, len(labels) - registrable_labels(host or ""))]
    return any(lb in INTERNAL_LABELS or lb.endswith("-val") or lb.startswith(("redazione-", "editing"))
               or "cms-prod" in lb for lb in sub)


def variants(host: str) -> list[str]:
    """L'host e la sua variante con o senza `www.`: se una delle due risolve, il dominio esiste ancora."""
    return [host, host[4:]] if host.startswith("www.") else [host, "www." + host]


def dead_domain(host: str, alive: dict[str, bool]) -> bool:
    """Un host .gov.it è un dominio scaduto se né lui né la sua variante www risolvono nel DNS."""
    return lg_is_govit(host) and not any(alive.get(v) for v in variants(host))


def candidates(host: str, school: bool) -> list[str]:
    """Siti che possono sostituire un .gov.it scaduto: `<radice>.edu.it` (prima, per le scuole) e `<radice>.it`."""
    if not is_govit(host):
        return []
    stem = host[: -len(".gov.it")].removeprefix("www.")
    if not stem:
        return []
    out = [f"{stem}.edu.it", f"{stem}.it"] if school else [f"{stem}.it", f"{stem}.edu.it"]
    return out


def resolves(host: str, timeout: float = 8.0) -> bool:
    socket.setdefaulttimeout(timeout)
    try:
        return bool(socket.getaddrinfo(host, 443))
    except (socket.gaierror, socket.herror, UnicodeError, OSError):
        return False


def resolve_many(hosts, workers: int = 16) -> dict[str, bool]:
    hosts = sorted(set(hosts))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(zip(hosts, ex.map(resolves, hosts)))


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def school_code(ipa_code: str) -> str:
    """Codice meccanografico dal codice IPA di una scuola (`istsc_rmic81200x` -> `RMIC81200X`)."""
    m = re.fullmatch(r"istsc_([a-z0-9]{10})", (ipa_code or "").lower())
    return m.group(1).upper() if m else ""


def confirm(text: str, cf: str, name: str, ipa_code: str = "") -> str:
    """Prova che la pagina è dell'ente: `cf`, `school_code` o `name` (denominazione intera); "" se nessuna."""
    if cf and cf in text:
        return "cf"
    code = school_code(ipa_code)
    if code and code.lower() in text.lower():
        return "school_code"
    n = _norm(name)
    if len(n) >= 8 and n in _norm(text):
        return "name"
    return ""
