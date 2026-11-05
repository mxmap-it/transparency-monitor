"""Test senza rete di core/pacing.py (R0.2) e della regola «ricerca solo su pagina accettata» (R0.1)."""
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.core.pacing import Pacer  # noqa: E402

IPS = {"a.example": "192.0.2.10", "b.example": "192.0.2.10", "c.example": "192.0.2.99",
       "v6a.example": "2001:db8:0:1::1", "v6b.example": "2001:db8:0:1::2", "v6c.example": "2001:db8:0:2::1"}


def resolver(host):
    try:
        return IPS[host]
    except KeyError:
        raise OSError("NXDOMAIN") from None


def test_due_host_stesso_ip_sono_serializzati():
    p = Pacer(interval=0.25, resolver=resolver)
    tempi = []

    def uno(host):
        with p(host):
            tempi.append(time.monotonic())

    t = [threading.Thread(target=uno, args=(h,)) for h in ("a.example", "b.example")]
    for x in t:
        x.start()
    for x in t:
        x.join()
    assert len(tempi) == 2 and abs(tempi[1] - tempi[0]) >= 0.25


def test_ip_diversi_non_si_aspettano():
    p = Pacer(interval=0.5, resolver=resolver)
    t0 = time.monotonic()
    with p("a.example"):
        pass
    with p("c.example"):
        pass
    assert time.monotonic() - t0 < 0.4


def test_chiavi():
    p = Pacer(interval=0, resolver=resolver)
    assert p.key_for("a.example") == p.key_for("b.example") == "192.0.2.10"
    assert p.key_for("c.example") == "192.0.2.99"
    # IPv6: stesso /64 -> stessa chiave; /64 diverso -> chiave diversa
    assert p.key_for("v6a.example") == p.key_for("v6b.example")
    assert p.key_for("v6a.example") != p.key_for("v6c.example")
    # DNS che non risolve -> ripiego sul nome host
    assert p.key_for("inesistente.example") == "host:inesistente.example"


def test_backoff():
    p = Pacer(interval=0.05, resolver=resolver)
    with p("a.example"):
        pass
    p.backoff("b.example", 0.4)  # stesso IP di a.example
    t0 = time.monotonic()
    with p("a.example"):
        pass
    assert time.monotonic() - t0 >= 0.35


# --- R0.1: la ricerca interna conta solo se valutata su una pagina accettata ------------------------

def _riga(identita):
    from visibilita_pa.products.at import run as giro
    return giro.riga({"cf": "x", "m": {"identita": identita}, "k": {"esito": "accessibile"}})


def test_ricerca_ignorata_su_pagina_respinta():
    r = _riga({"playwright": {"status": 403, "ricerca": {"campi_visibili": ["#q"]}}})
    assert r["ricerca"] == ""


def test_ricerca_classificata_su_pagina_accettata():
    r = _riga({"playwright": {"status": 200, "ricerca": {"campi_visibili": ["#q"]}}})
    assert r["ricerca"] == "campo visibile"
    r = _riga({"playwright": {"status": 200, "ricerca": {"campi_visibili": [], "pulsanti": []}},
               "chrome-uc": {"status": 403, "ricerca": {"campi_visibili": ["#q"]}}})
    assert r["ricerca"] == "assente"  # il chrome-uc respinto non conta, conta il playwright accettato
