"""Una pagina letta da un sito non deve mai portare il programma su un indirizzo interno (server, rete di casa).

I siti scrivono link e redirect: se uno finisce su un indirizzo privato, di loopback o locale, la risposta si scarta,
non si archivia nulla e l'errore è «non_public_target». Un controllo solo, usato da curl, requests, urllib e browser.

- curl diretto: si guarda l'indirizzo che ha risposto (`remote_ip`).
- curl con proxy (tunnel di casa, DNS remoto): `remote_ip` è quello del proxy, quindi si guarda il nome dell'URL finale.
- browser: si guarda il nome della pagina aperta. requests: si guarda ogni passo prima di partire (`sessione`).

Limiti: con curl e browser la richiesta del redirect parte prima del controllo; un nome che il DNS di casa risolve in
modo diverso da quello del server non si riconosce.
"""
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlsplit

NON_PUBLIC = "non_public_target"
# solo http e https, alla prima richiesta e nei redirect: un link non legge mai file: o altri schemi
PROTO_ARGS = ("--proto", "=http,https", "--proto-redir", "=http,https")
_PROXY_ARGS = ("--proxy", "-x", "--preproxy", "--socks4", "--socks4a", "--socks5", "--socks5-hostname")
AMMESSI: set[str] = set()  # solo per i test con un sito locale (tests/conftest.py, `local_site_allowed`)


class NonPublicTarget(RuntimeError):
    def __init__(self, url: str = ""):
        super().__init__(NON_PUBLIC)
        self.url = url


def ip_non_pubblico(ip: str) -> bool:
    """True se l'indirizzo è privato, di loopback o locale. Vuoto o non un indirizzo = False."""
    ip = (ip or "").strip("[]").split("%")[0]
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return ip not in AMMESSI and not (getattr(a, "ipv4_mapped", None) or a).is_global


def _indirizzi(host: str) -> list[str]:
    """Indirizzi del nome secondo il sistema (legge anche le forme «127.1» e «2130706433»). Non risolto = []."""
    try:
        return sorted({x[4][0] for x in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)})
    except (OSError, UnicodeError):
        return []


def url_interno(url: str) -> bool:
    """True se l'host dell'URL è, o si risolve in, almeno un indirizzo non pubblico. Host assente o non risolto: False."""
    try:
        host = (urlsplit(url or "").hostname or "").rstrip(".")
    except ValueError:
        return False
    return bool(host) and any(ip_non_pubblico(i) for i in _indirizzi(host))


def con_proxy(args) -> bool:
    return any(str(a).split("=")[0] in _PROXY_ARGS for a in args or ())


def risposta_interna(remote_ip: str, finale: str, args=()) -> bool:
    """La risposta di curl arriva da un indirizzo interno? `args`: gli argomenti extra di curl (il proxy, se c'è)."""
    return url_interno(finale) if con_proxy(args) else ip_non_pubblico(remote_ip)


def verifica_pagina(pg) -> None:
    """Da chiamare dopo `goto` e prima di leggere o fotografare la pagina (Playwright)."""
    if url_interno(pg.url):
        raise NonPublicTarget(pg.url)


def sessione(sess=None):
    """Sessione requests che controlla ogni passo, redirect compresi, prima di mandare la richiesta."""
    import requests
    from requests.adapters import HTTPAdapter

    class _Guardia(HTTPAdapter):
        def send(self, request, *a, **kw):
            if url_interno(request.url):
                raise requests.exceptions.ConnectionError(NON_PUBLIC, request=request)
            return super().send(request, *a, **kw)

    sess = sess or requests.Session()
    sess.mount("http://", _Guardia())
    sess.mount("https://", _Guardia())
    return sess
