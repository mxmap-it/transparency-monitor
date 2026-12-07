"""Ingressi alternativi dell'imbuto AT quando il sito di IndicePA è sbagliato, assente o superato (T-002, METODO
at-entry-0.1, decisione di Fabio del 7/12/2026: ogni via di rilevamento è una funzionalità del software).

Il pilota T-001 ha mostrato che 6 falsi negativi su 10 nascono dal sito istituzionale scritto in IndicePA:
dominio sbagliato (`.srl` al posto di `.it`), sito assente (`https://---`), piattaforma superata (comuninrete),
pagina di una piattaforma di trasparenza al posto del sito. Qui si ricavano, per un ente negativo, altre home da cui
far ripartire lo stesso imbuto. Ogni candidato porta la sua fonte; la sezione trovata vale solo se la pagina passa la
stessa validazione di sempre, prova del titolare compresa (`discovery.validate_landing`).

Fonti, in ordine di affidabilità:
- `mail_domain`: dominio degli indirizzi email o PEC dell'ente in IndicePA, se è suo (usato da al più
  `MAIL_DOMAIN_MAX_ENTITIES` enti: i fornitori di PEC e le caselle gratuite sono condivisi da migliaia);
- `known_at_host`: host di una sezione AT già nota per l'ente (mappa di novembre, beta), se non è una piattaforma
  condivisa;
- `l190_host`: host dell'URL dichiarato nella relazione L.190 ad ANAC, con la stessa condizione;
- `ipa_stem`: il nome del sito IndicePA con il suffisso giusto (`pignataropatrimonio.srl` → `pignataropatrimonio.it`)
  o tolto il nome della piattaforma (`ente.comuninrete.at.it` → `ente.at.it`).

Funzioni pure: la rete (DNS, imbuto) è in `discovery.cmd_alt_entries`.
"""
from __future__ import annotations

import re
from collections import Counter
from urllib.parse import urlsplit

METHOD_VERSION = "at-entry-0.1"
MAIL_DOMAIN_MAX_ENTITIES = 3      # oltre: dominio condiviso (fornitore PEC, casella gratuita, ente capofila)
SHARED_HOST_MIN_ENTITIES = 4      # host di sezioni AT noti per almeno tanti enti: piattaforma, non sito dell'ente
MAX_CANDIDATES = 4
MAIL_PREFIXES = ("pec.", "cert.", "postacert.", "mail.", "posta.", "legalmail.", "pcert.", "certmail.")
# suffissi a due livelli usati in Italia per i siti degli enti (provincia.it, gov.it, edu.it…)
SECOND_LEVEL = {"gov.it", "edu.it"}
PLATFORM_LABELS = {"comuninrete", "trasparenza-pa", "halleysac", "halley", "gov-net", "urbismap", "studiok",
                   "trasparenzacomuni", "amministrazionetrasparente", "portaleamministrazionetrasparente"}
NON_IT_TLD_TO_IT = {"srl", "spa", "com", "net", "org", "eu", "info", "biz"}


def host_of(url: str) -> str:
    u = url if "://" in url else f"https://{url}"
    try:
        h = (urlsplit(u).hostname or "").lower().strip(".")
    except ValueError:
        return ""
    return h if re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", h or "") else ""


def site_key(host: str) -> str:
    """Dominio registrabile approssimato (senza lista dei suffissi pubblici): ultime 2 etichette, 3 per gov.it ed
    edu.it e per i domini geografici italiani a due livelli (`comune.x.tn.it` → `x.tn.it`)."""
    parts = host.removeprefix("www.").split(".")
    if len(parts) >= 3 and (".".join(parts[-2:]) in SECOND_LEVEL or (parts[-1] == "it" and len(parts[-2]) == 2)):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def mail_domain_counts(ipa_rows) -> Counter:
    """Quanti enti IndicePA usano ciascun dominio email (tolti i prefissi pec./cert./…)."""
    c: Counter = Counter()
    for r in ipa_rows:
        doms = {mail_site(r.get(f"Mail{i}") or "") for i in range(1, 6)}
        for d in doms - {""}:
            c[d] += 1
    return c


def mail_site(addr: str) -> str:
    if "@" not in addr:
        return ""
    d = addr.rsplit("@", 1)[1].strip().lower().strip(".")
    for p in MAIL_PREFIXES:
        if d.startswith(p) and d.count(".") >= 2:
            d = d[len(p):]
            break
    return d if re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", d) else ""


def shared_hosts(entities) -> set[str]:
    """Host delle sezioni AT note che compaiono per molti enti: piattaforme condivise, non siti."""
    c: Counter = Counter()
    for e in entities:
        for h in {host_of(u) for u in (e.get("known_at") or []) + [e.get("l190_url") or ""]} - {""}:
            c[h] += 1
    return {h for h, n in c.items() if n >= SHARED_HOST_MIN_ENTITIES}


def ipa_stem_candidates(home_url: str) -> list[str]:
    """Varianti del sito IndicePA: suffisso non italiano → `.it`; piattaforma nel nome → sito dell'ente."""
    h = host_of(home_url)
    if not h:
        return []
    h = h.removeprefix("www.")
    parts = h.split(".")
    out = []
    plat = [i for i, p in enumerate(parts) if p in PLATFORM_LABELS]
    if plat and plat[0] >= 1:  # ente.comuninrete.at.it → ente.at.it
        rest = parts[:plat[0]] + parts[plat[0] + 1:]
        if len(rest) >= 2:
            out.append(".".join(rest))
    if len(parts) == 2 and parts[1] in NON_IT_TLD_TO_IT and parts[0] not in PLATFORM_LABELS:  # pignataropatrimonio.srl → pignataropatrimonio.it
        out.append(f"{parts[0]}.it")
    return out


def candidates(entity: dict, ipa_row: dict | None, mail_counts: Counter, shared: set[str]) -> list[dict]:
    """Home alternative per un ente: [{"url", "source", "detail"}], al più MAX_CANDIDATES, mai lo stesso sito
    di IndicePA. Ordine: email dell'ente, sezioni note, L.190, varianti del nome del sito."""
    ipa_host = host_of(entity.get("home_url") or "")
    seen = {site_key(ipa_host)} if ipa_host else set()
    out: list[dict] = []

    def add(host: str, source: str, detail: str):
        host = host.removeprefix("www.")
        k = site_key(host)
        if not host or k in seen or len(out) >= MAX_CANDIDATES:
            return
        seen.add(k)
        out.append({"url": f"https://{host}/", "source": source, "detail": detail})

    for i in range(1, 6):
        d = mail_site((ipa_row or {}).get(f"Mail{i}") or "")
        if d and mail_counts.get(d, 0) <= MAIL_DOMAIN_MAX_ENTITIES:
            add(d, "mail_domain", f"Mail{i}")
    for u in entity.get("known_at") or []:
        h = host_of(u)
        if h and h not in shared:
            add(h, "known_at_host", u)
    h = host_of(entity.get("l190_url") or "")
    if h and h not in shared:
        add(h, "l190_host", entity["l190_url"])
    for h in ([] if ipa_host.removeprefix("www.") in shared or ipa_host in shared
              else ipa_stem_candidates(entity.get("home_url") or "")):
        add(h, "ipa_stem", entity.get("home_url") or "")
    return out
