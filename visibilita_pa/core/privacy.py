"""Indirizzi IP nelle pagine e nei file pubblici (pubblicazione senza password del 1/12/2026,
decisions/publication-2026-12-01.md).

`mask_ipv4`: gli IPv4 pubblici nel testo generato (STATE, code dei log) diventano «[IP omesso]», tranne quelli del
server, che sono già nel nome del sito. Serve per non pubblicare l'uscita del tunnel residenziale (casa di una
persona), senza scrivere quell'indirizzo nel codice. Funzione pura e senza rete.

Le denominazioni degli enti (IndicePA, ANAC) non passano di qui: si pubblicano come le danno le fonti. La regola
del 1/12 sera che toglieva le denominazioni di società di persone, imprese di famiglia e condomini (e i siti che
ne ripetevano il nome nel dominio) è stata revocata da Fabio il 2/12/2026 («i dati sono pubblici e devono rimanere
originali senza alterazioni»): integrità e originalità dei dati pubblici.
"""
from __future__ import annotations

import ipaddress
import re

# IP pubblici del server: sono già nel nome del sito (visibilita.51-158-36-151.sslip.io)
SERVER_IPS = frozenset({"51.158.36.151"})
_IPV4 = re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d{1,3}){3})(?![\w.]*\d)")
IP_MASK = "[IP omesso]"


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
