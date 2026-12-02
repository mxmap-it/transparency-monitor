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

**legacy-govit-0.4 (W1-5, 2/12/2026).** La regola (a) dei refusi vale per **tutti i domini**, non solo `.gov.it`
(es. `unina.it` senza record d'indirizzo accanto a `www.unina.it` dell'ente). «Non risolve» diventa una risposta DNS
definitiva (`dns_status`: `nxdomain` o `nodata`); un errore temporaneo (`temporary`, `servfail`) si riprova e, se
resta, l'host non si tipizza (non è una prova). Ogni riga porta la prova: stato DNS dell'host scritto e dell'host
corretto e da dove viene il legame con l'ente (`evidence`). Il quarto tipo dei link malformati (D4) ha qui solo la
mappatura (`link_violation_type`): il nome è quello proposto e attende Fabio, e non entra in `LINK_DEFECTS`.

**legacy-govit-0.4.1 (correzioni della verifica di W1-5, 2/12/2026).** Per la regola (a) l'host corretto deve essere
«vivo dell'ente» come chiede il piano: dichiarato in IPA dall'ente, oppure con almeno un link ok (`ok_reachable` dal
server nel livello 1, o accettato da casa nella controprova); risolvere nel DNS non basta più (`alive_basis`,
ALIVE_BASES). Un host scritto che aveva link ok non è un refuso: ha smesso di risolvere (host dismesso), e resta senza
tipo finché Fabio non decide come chiamarlo. Anche il lato IPA usa il «non risolve» della 0.4 (definitivo, da due
origini): un errore non definitivo dà `dns_unknown`, mai «scaduto». Per host, accanto alla fotografia DNS del giorno,
quella di un calcolo precedente (`host_dns_previous`): prova in più, non condizione. I conteggi dei CIG non contano le
righe senza CIG.

Solo codici, host e denominazioni di enti: nessun dato personale.
"""
from __future__ import annotations

import re
import socket
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
import csv

METHOD = "legacy-govit-0.4.1"  # versione del metodo (Registro delle revisioni di METODO.md)
DEFECT_IPA = "ipa_site_legacy_govit"
LINK_LEGACY = "invalid_link_legacy_govit"
LINK_INTERNAL = "invalid_link_internal_host"
LINK_TYPO = "invalid_link_host_typo"
LINK_DEFECTS = (LINK_INTERNAL, LINK_TYPO, LINK_LEGACY)
# Quarto tipo, link malformato (D4, decisions/pending-2026-12/d04-malformed-link-type.md): nome e perimetro decisi da
# Fabio il 2/12 (proposta A). Il tipo viene dal testo del link (`dedup.malformed`, pvl-L1-0.4), non da questo elenco
# degli host: resta fuori da LINK_DEFECTS, che sono i tipi dell'host; il Monitor lo applica (tools/make_real_data.py)
# con la precedenza di LINK_TYPE_ORDER.
LINK_MALFORMED = "invalid_link_malformed"
PENDING_TYPES: dict[str, str] = {}  # tipi con il nome ancora in attesa di Fabio (D4 decisa il 2/12)
LINK_TYPE_ORDER = (*LINK_DEFECTS, LINK_MALFORMED)  # precedenza per un CIG con più difetti
TYPOS = Path(__file__).with_name("link_host_typos.csv")
# stati DNS (dns_status): solo `nxdomain` e `nodata` sono «non risolve»; gli altri non provano nulla
DNS_OK = "ok"
DNS_NXDOMAIN = "nxdomain"      # il nome non esiste (EAI_NONAME), o non è un nome valido
DNS_NODATA = "nodata"          # il nome esiste ma non ha indirizzi (EAI_NODATA), es. dominio senza record A/AAAA
DNS_TEMPORARY = "temporary"    # errore temporaneo del resolver (EAI_AGAIN)
DNS_SERVFAIL = "servfail"      # errore non recuperabile del resolver (EAI_FAIL)
DNS_ERROR = "error"            # altro errore locale
DNS_DISAGREE = "disagree"      # il resolver pubblico non conferma il «non risolve» del server (confirm_dead)
DNS_DEAD = (DNS_NXDOMAIN, DNS_NODATA)
DNS_UNKNOWN = (DNS_TEMPORARY, DNS_SERVFAIL, DNS_ERROR, DNS_DISAGREE)
# da dove viene il legame fra l'host corretto e l'ente (colonna `evidence`)
EVIDENCE_IPA = "ipa_site"            # sito dichiarato in IPA dall'ente
EVIDENCE_PVL = "pvl_link"            # host usato dall'ente (o da un suo ufficio aggregato) in altri link PVL
EVIDENCE_TYPO_LIST = "typo_list"     # elenco esplicito rivisto a mano
# perché l'host corretto di un refuso per `www.` è «vivo dell'ente» (colonna `alive_basis`, dalla 0.4.1); il legame con
# l'ente (evidence) e il DNS vivo sono condizioni a parte. Il piano (W1-5): «usato in altri link ok oppure dichiarato
# in IPA». Senza nessuna di queste basi il refuso non si tipizza.
ALIVE_IPA = "ipa_site"               # dichiarato in IPA dall'ente
ALIVE_SERVER_OK = "server_ok"        # almeno un URL `ok_reachable` dal server nel livello 1
ALIVE_HOME_OK = "home_ok"            # almeno un URL accettato da casa nella controprova (host bloccati al datacenter)
ALIVE_TYPO_LIST = "typo_list"        # elenco esplicito rivisto a mano (regola (b), non dipende dagli esiti)
ALIVE_BASES = (ALIVE_IPA, ALIVE_SERVER_OK, ALIVE_HOME_OK, ALIVE_TYPO_LIST)
STATUS_REPLACED = "replaced"          # sito scaduto, sostituto confermato sulla pagina
STATUS_NOT_FOUND = "not_found"        # sito scaduto, nessun sostituto confermato
STATUS_RESOLVES = "resolves"          # il .gov.it risolve: nessun difetto
STATUS_DNS_UNKNOWN = "dns_unknown"    # (0.4.1) nessuna risposta definitiva: né scaduto né vivo, nessun difetto
STATUSES = (STATUS_REPLACED, STATUS_NOT_FOUND, STATUS_RESOLVES, STATUS_DNS_UNKNOWN)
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
    """{host sbagliato: host corretto} dall'elenco esplicito rivisto a mano. Un host con una virgola va fra
    virgolette: una riga con più di tre campi è un errore (fino alla 0.3 due righe con la virgola si leggevano
    spezzate e i due host finivano fra i `.gov.it` scaduti)."""
    if not path or not Path(path).exists():
        return {}
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    bad = [r.get("typo_host") for r in rows if None in r or not (r.get("correct_host") or "").strip()]
    if bad:
        raise ValueError(f"{path}: righe con campi in più o senza host corretto (virgole non fra virgolette?): {bad}")
    return {r["typo_host"].strip().lower(): r["correct_host"].strip().lower() for r in rows}


def classify_link_host(host: str, alive: dict[str, bool], entity_hosts: set[str],
                       typos: dict[str, str]) -> tuple[str, str]:
    """(tipo di violazione, host corretto) per l'host di un link PVL; ("", "") se l'host non ha difetti o se il DNS
    non dà una risposta definitiva.

    alive: {host: True se risolve, False se non risolve in modo definitivo}; un host assente (non interrogato, o con
    errore DNS temporaneo) non prova nulla: vale come vivo per l'host del link e come sconosciuto per le varianti
    (alive_from_dns). entity_hosts: host usati o dichiarati dallo stesso ente (aggregato).

    Dalla legacy-govit-0.4 la regola (a) dei refusi (`www.` di differenza da un host vivo dell'ente) vale per tutti i
    domini; il dominio scaduto resta solo `.gov.it` e chiede che entrambe le varianti non risolvano in modo
    definitivo."""
    h = (host or "").lower()
    if not h:
        return "", ""
    if internal_host(h):
        return LINK_INTERNAL, ""
    if h in typos and alive.get(typos[h], True):
        return LINK_TYPO, typos[h]
    if alive.get(h, True):
        return "", ""
    for v in variants(h)[1:]:
        if alive.get(v) and v in entity_hosts:
            return LINK_TYPO, v
    if is_govit(h) and all(alive.get(v) is False for v in variants(h)):
        return LINK_LEGACY, ""
    return "", ""


def alive_basis(correct_host: str, ipa_hosts: set[str], ok_counts: dict[str, dict[str, int]]) -> str:
    """Basi per cui l'host corretto di un refuso per `www.` è «vivo dell'ente» (regola del piano, legacy-govit-0.4.1),
    unite da `+` nell'ordine di ALIVE_BASES; "" se nessuna. ipa_hosts: host dichiarati in IPA dall'ente aggregato;
    ok_counts: {host: {ALIVE_SERVER_OK: n, ALIVE_HOME_OK: n}} (URL ok dal server nel livello 1, accettati da casa)."""
    c = ok_counts.get(correct_host) or {}
    got = {ALIVE_IPA: correct_host in ipa_hosts, ALIVE_SERVER_OK: c.get(ALIVE_SERVER_OK, 0) > 0,
           ALIVE_HOME_OK: c.get(ALIVE_HOME_OK, 0) > 0}
    return "+".join(b for b in ALIVE_BASES if got.get(b))


def was_reachable(host: str, ok_counts: dict[str, dict[str, int]]) -> bool:
    """L'host scritto aveva link ok (dal server o da casa): se ora non risolve ha smesso di funzionare, non è un refuso
    (legacy-govit-0.4.1)."""
    c = ok_counts.get(host) or {}
    return c.get(ALIVE_SERVER_OK, 0) > 0 or c.get(ALIVE_HOME_OK, 0) > 0


def link_violation_type(host_type: str, l1_outcome: str = "", not_normalisable: bool = False) -> str:
    """Tipo di violazione del link di un CIG (mappatura per W2-1): prima il tipo dell'host (classify_link_host), poi il
    link malformato, cioè URL non normalizzabile nel dedup (`dedup.normalise` → `invalid:`) o esito `invalid_url` del
    livello 1 (W1-3). "" se nessun tipo. LINK_MALFORMED ha il nome deciso con D4 (2/12)."""
    if host_type in LINK_DEFECTS:
        return host_type
    if not_normalisable or l1_outcome == "invalid_url":
        return LINK_MALFORMED
    return ""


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
    """Un host .gov.it è un dominio scaduto se né lui né la sua variante www risolvono nel DNS (regola della 0.1: un
    host senza risposta vale «non risolve»; dalla 0.4.1 il lato IPA usa dead_domain_confirmed)."""
    return lg_is_govit(host) and not any(alive.get(v) for v in variants(host))


def dead_domain_confirmed(host: str, alive: dict[str, bool]) -> bool:
    """Dominio .gov.it scaduto con il «non risolve» della 0.4: entrambe le varianti hanno una risposta definitiva
    (alive_from_dns dopo confirm_dead dà False); un host senza risposta definitiva non è scaduto."""
    return lg_is_govit(host) and all(alive.get(v) is False for v in variants(host))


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


_EAI = {getattr(socket, "EAI_NONAME", -2): DNS_NXDOMAIN, getattr(socket, "EAI_NODATA", -5): DNS_NODATA,
        getattr(socket, "EAI_AGAIN", -3): DNS_TEMPORARY, getattr(socket, "EAI_FAIL", -4): DNS_SERVFAIL}


def dns_status(host: str, resolver=socket.getaddrinfo) -> str:
    """Stato DNS di un host dal resolver del server (getaddrinfo, A e AAAA): `ok`, `nxdomain`, `nodata`, `temporary`,
    `servfail` o `error`. Un nome non valido (IDNA) è `nxdomain`: nessun resolver lo può risolvere."""
    try:
        return DNS_OK if resolver(host, 443) else DNS_NODATA
    except socket.gaierror as e:
        return _EAI.get(e.errno, DNS_ERROR)
    except UnicodeError:
        return DNS_NXDOMAIN
    except (socket.herror, OSError):
        return DNS_ERROR


def dns_many(hosts, workers: int = 16, retries: int = 2, pause: float = 5.0, status=dns_status) -> dict[str, str]:
    """{host: stato DNS}; gli stati non definitivi (DNS_UNKNOWN) si riprovano `retries` volte dopo `pause` secondi."""
    hosts = sorted(set(hosts))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        out = dict(zip(hosts, ex.map(status, hosts)))
        for _ in range(retries):
            todo = [h for h, s in out.items() if s in DNS_UNKNOWN]
            if not todo:
                break
            time.sleep(pause)
            out.update(zip(todo, ex.map(status, todo)))
    return out


PUBLIC_RESOLVERS = ("1.1.1.1", "8.8.8.8")  # seconda origine della risposta DNS (controprova dei «non risolve»)


def dns_status_public(host: str, nameservers=PUBLIC_RESOLVERS, timeout: float = 4.0, resolver=None) -> str:
    """Stato DNS di un host chiesto a un resolver pubblico (record A e AAAA, dnspython), con gli stessi codici di
    dns_status. Serve a confermare i «non risolve» del resolver del server: un refuso o un dominio scaduto si
    tipizzano solo se anche qui la risposta è definitiva."""
    import dns.exception
    import dns.name
    import dns.resolver
    if resolver is None:
        resolver = dns.resolver.Resolver(configure=False)
        resolver.nameservers = list(nameservers)
        resolver.timeout, resolver.lifetime = timeout, 3 * timeout
    try:
        dns.name.from_text(host)
    except (dns.exception.DNSException, UnicodeError, ValueError):
        return DNS_NXDOMAIN
    for rdtype in ("A", "AAAA"):
        try:
            ans = resolver.resolve(host, rdtype, raise_on_no_answer=False)
        except dns.resolver.NXDOMAIN:
            return DNS_NXDOMAIN
        except dns.resolver.NoNameservers:
            return DNS_SERVFAIL
        except dns.exception.Timeout:
            return DNS_TEMPORARY
        except (dns.exception.DNSException, UnicodeError, ValueError):
            return DNS_ERROR
        if ans.rrset:
            return DNS_OK
    return DNS_NODATA


def confirm_dead(statuses: dict[str, str], public: dict[str, str]) -> dict[str, str]:
    """Stati del server confermati dal resolver pubblico: un `nxdomain` o `nodata` del server resta tale solo se anche
    il resolver pubblico dà una risposta definitiva, altrimenti diventa `disagree` (nessuna prova). Gli host non
    chiesti al resolver pubblico restano come sono."""
    out = dict(statuses)
    for h, s in public.items():
        if out.get(h) in DNS_DEAD and s not in DNS_DEAD:
            out[h] = DNS_DISAGREE
    return out


def alive_from_dns(statuses: dict[str, str]) -> dict[str, bool]:
    """{host: vivo} per classify_link_host: True se risolve, False se la risposta è definitiva (`nxdomain`,
    `nodata`); gli host con stato non definitivo restano fuori."""
    return {h: s == DNS_OK for h, s in statuses.items() if s == DNS_OK or s in DNS_DEAD}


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
