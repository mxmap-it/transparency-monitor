"""Pacing per IP di destinazione (ROADMAP R0.2).

Una richiesta alla volta e almeno `interval` secondi fra due richieste verso lo stesso
**indirizzo IP**, qualunque sia il nome host: due host sullo stesso server condividono
lo stesso turno (lezione della beta: 509 Spaggiari, DIAGNOSI riga 1). IPv6 raggruppa
per /64. Se il DNS non risolve, la chiave ripiega sul nome host.

Interfaccia compatibile con `comune.Ritmo` (che resta solo per compatibilità):

    pacer = Pacer()
    with pacer(host):
        ... una richiesta ...
    pacer.backoff(host, 60)   # dopo 429/509: nessuna richiesta a quell'IP per 60 s
"""
from __future__ import annotations

import ipaddress
import socket
import threading
import time


def _resolve(host: str) -> str:
    """Primo indirizzo del host, IPv4 preferito (le scansioni del progetto viaggiano in IPv4)."""
    for fam in (socket.AF_INET, socket.AF_INET6):
        try:
            return socket.getaddrinfo(host, 443, fam, socket.SOCK_STREAM)[0][4][0]
        except OSError:
            continue
    raise OSError(f"nessun indirizzo per {host}")


class Pacer:
    def __init__(self, interval: float | None = None, resolver=None):
        if interval is None:
            from visibilita_pa.nucleo.comune import INTERVALLO_HOST
            interval = INTERVALLO_HOST
        self.interval = float(interval)
        self._resolver = resolver or _resolve
        self._lock = threading.Lock()
        self._keys: dict[str, tuple[threading.Lock, list[float]]] = {}
        self._host_key: dict[str, str] = {}

    def key_for(self, host: str) -> str:
        """Chiave di pacing del host: IP (IPv4) o rete /64 (IPv6); `host:<nome>` se il DNS non risolve."""
        host = (host or "").strip().lower()
        if not host:
            return "host:"
        with self._lock:
            k = self._host_key.get(host)
        if k:
            return k
        try:
            addr = ipaddress.ip_address(self._resolver(host))
            k = str(addr) if addr.version == 4 else str(ipaddress.ip_network(f"{addr}/64", strict=False))
        except (OSError, ValueError):
            k = "host:" + host
        with self._lock:
            self._host_key[host] = k
        return k

    def _slot(self, key: str):
        with self._lock:
            if key not in self._keys:
                self._keys[key] = (threading.Lock(), [0.0])
            return self._keys[key]

    def __call__(self, host: str):
        lk, last = self._slot(self.key_for(host))
        return _Turn(lk, last, self.interval)

    def backoff(self, host: str, seconds: float) -> None:
        """Dopo un 429/509: la prossima richiesta verso quell'IP attende almeno `seconds` da adesso."""
        lk, last = self._slot(self.key_for(host))
        with lk:
            last[0] = max(last[0], time.monotonic() + seconds - self.interval)


class _Turn:
    def __init__(self, lk: threading.Lock, last: list[float], interval: float):
        self._lk, self._last, self._interval = lk, last, interval

    def __enter__(self):
        self._lk.acquire()
        wait = self._last[0] + self._interval - time.monotonic()
        if wait > 0:
            time.sleep(wait)

    def __exit__(self, *a):
        self._last[0] = time.monotonic()
        self._lk.release()
