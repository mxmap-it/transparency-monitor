"""Dati personali nelle pagine e nei file pubblici (regola del progetto: in pubblico solo aggregati, o nome e
iniziale del cognome; decisione di Fabio del 1/12/2026 sera di pubblicare tutto il cruscotto senza password,
decisions/publication-2026-12-01.md).

Due controlli, funzioni pure e senza rete:

- `withheld_name_reason`: la denominazione di un soggetto di diritto privato che per legge o per uso contiene il
  nome di persone fisiche (società di persone: s.n.c., s.a.s., società semplice o di fatto, «& C.»; imprese di
  famiglia: «e figli», «F.lli»; condomini). La riga resta, il nome no. Gli enti pubblici intitolati a persone
  (scuole, APSP, caserme, navi) restano col loro nome: per loro `public_body=True` e la regola non si applica,
  anche perché «SNC» in un indirizzo è «senza numero civico».
- `mask_ipv4`: gli IPv4 pubblici nel testo generato (STATE, code dei log) diventano «[IP omesso]», tranne quelli del
  server, che sono già nel nome del sito. Serve per non pubblicare l'uscita del tunnel residenziale (casa di una
  persona), senza scrivere quell'indirizzo nel codice.
"""
from __future__ import annotations

import ipaddress
import re

# società di persone: forma giuridica nella denominazione (artt. 2251-2324 c.c.: la ragione sociale contiene il nome
# di almeno un socio); senza spazi tra le lettere, per non confondere «S.A. S.R.L.»
_PARTNERSHIP = re.compile(
    r"(?<![\w.])(?:s\.?n\.?c|s\.?a\.?s|s\.?d\.?f)\.?(?![\w.])"
    r"|in\s+nome\s+collettivo|in\s+accomandita\s+semplice|societ\S{0,2}\s+(?:semplice|di\s+fatto)"
    r"|&(?:amp;)?\s*c(?![\w])\.?", re.I)
_FAMILY = re.compile(r"(?<![\w])(?:e\s+figli[oe]?|f\.?\s?lli|fratelli)(?![\w])", re.I)
_CONDOMINIUM = re.compile(r"(?<![\w])condomin", re.I)

WITHHELD_REASONS = {
    "partnership": "società di persone: la ragione sociale contiene il nome dei soci",
    "family_firm": "impresa di famiglia: la denominazione contiene nomi di persona",
    "condominium": "condominio: la denominazione può contenere nomi o indirizzi di persone",
}
WITHHELD_LABEL = "denominazione non pubblicata (soggetto privato con nomi di persona)"
# categorie IndicePA (etichette) che raccolgono soggetti di diritto privato: gestori di pubblici servizi,
# stazioni appaltanti, società; tutte le altre sono enti pubblici, anche quando sono intitolati a persone
PRIVATE_IPA_CATEGORIES = ("Gestori di Pubblici Servizi", "Stazioni Appaltanti", "Societa'")

# IP pubblici del server: sono già nel nome del sito (visibilita.51-158-36-151.sslip.io)
SERVER_IPS = frozenset({"51.158.36.151"})
_IPV4 = re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d{1,3}){3})(?![\w.]*\d)")
IP_MASK = "[IP omesso]"


def withheld_name_reason(name: str | None, public_body: bool = False) -> str:
    """Codice del motivo (chiave di WITHHELD_REASONS) se la denominazione non va pubblicata, altrimenti ""."""
    if public_body or not name:
        return ""
    if _PARTNERSHIP.search(name):
        return "partnership"
    if _FAMILY.search(name):
        return "family_firm"
    if _CONDOMINIUM.search(name):
        return "condominium"
    return ""


def public_name(name: str, public_body: bool = False) -> str:
    """La denominazione da pubblicare: quella vera, o WITHHELD_LABEL se contiene nomi di persona."""
    return WITHHELD_LABEL if withheld_name_reason(name, public_body) else name


# parole delle denominazioni che non sono nomi di persona (forme giuridiche, legami di famiglia, toponimi comuni)
_NAME_STOPWORDS = {"societa", "società", "accomandita", "semplice", "collettivo", "nome", "fatto", "fratelli", "figli",
                   "figlio", "figlie", "condominio", "condomini", "della", "dello", "delle", "degli", "altri", "piazza",
                   "piazzetta", "strada", "corso", "viale"}


def name_tokens(name: str | None) -> set[str]:
    """Parole di almeno 4 lettere di una denominazione, senza forme giuridiche e parole comuni."""
    return {w for w in re.findall(r"[^\W\d_]{4,}", (name or "").lower()) if w not in _NAME_STOPWORDS}


def mentions_name(text: str | None, name: str | None) -> bool:
    """Il testo (es. il dominio di un sito) contiene una parola della denominazione tolta: va tolto anche lui."""
    low = (text or "").lower()
    return bool(low) and any(w in low for w in name_tokens(name))


def is_private_ipa_category(label: str | None) -> bool:
    """Categoria IndicePA di soggetti di diritto privato (per `public_body=False`)."""
    return (label or "").startswith(PRIVATE_IPA_CATEGORIES)


def mask_ipv4(text: str, keep: frozenset[str] = SERVER_IPS) -> str:
    """Sostituisce con IP_MASK ogni IPv4 globale del testo che non sia in `keep` (loopback e reti private restano)."""
    def sub(m: re.Match) -> str:
        ip = m.group(1)
        try:
            addr = ipaddress.IPv4Address(ip)
        except ValueError:
            return ip
        return ip if ip in keep or not addr.is_global else IP_MASK
    return _IPV4.sub(sub, text or "")
