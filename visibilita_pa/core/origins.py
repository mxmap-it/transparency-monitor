"""Measurement origins (ROADMAP R3.2): where a request leaves from. Every measurement records its `origin_id`.

Origins available on the server today (5/11/2026):
  server   direct from the server (datacenter IP, ASN recorded by the caller)
  tor      through the local Tor SOCKS proxy (127.0.0.1:9050, installed by Fabio). Circuit isolation through SOCKS
           credentials (Tor's default IsolateSOCKSAuth): each `slot` gets its own circuit, so different slots usually
           leave from different exits. The exit IP is recorded with check.torproject.org. Choosing the exit COUNTRY
           needs ExitNodes in torrc (root): not available, so the country is recorded, not chosen.
Not available yet: VPNGate (needs OpenVPN as root), residential (Fabio's computer, R4.4).

Politeness does not depend on the origin: the caller uses ONE Pacer for all origins, so the target IP sees at most
one request every HOST_INTERVAL seconds whatever the origin (METODO, ritmo per IP).
Known limit (DIAGNOSI-BETA, 5/11): Halley/Boxxapps silently drops Tor exits; for those hosts Tor is not a
counter-check and a residential origin is needed.
"""
from __future__ import annotations

import json
import shutil
import socket
import subprocess
from dataclasses import dataclass, field

TOR_SOCKS = ("127.0.0.1", 9050)
TOR_CHECK_URL = "https://check.torproject.org/api/ip"


@dataclass(frozen=True)
class Origin:
    id: str                      # "server" | "tor" | "tor/<slot>"
    kind: str                    # "server" | "tor"
    curl_args: tuple[str, ...] = field(default_factory=tuple)

    def describe(self) -> dict:
        return {"origin_id": self.id, "origin_kind": self.kind}


SERVER = Origin("server", "server")


def tor(slot: str = "0") -> Origin:
    """Tor origin with an isolated circuit per slot (SOCKS user = slot)."""
    h, p = TOR_SOCKS
    return Origin(f"tor/{slot}", "tor", ("--proxy", f"socks5h://{slot}:x@{h}:{p}"))


def tor_available(timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection(TOR_SOCKS, timeout=timeout):
            return True
    except OSError:
        return False


def available() -> list[Origin]:
    out = [SERVER]
    if tor_available():
        out.append(tor("0"))
    return out


def exit_ip(origin: Origin, timeout: int = 30) -> dict:
    """Public exit of an origin: {"ip", "is_tor"} (empty on failure). For the server it reports the server's own IP."""
    exe = shutil.which("curl")
    if not exe:
        return {}
    try:
        p = subprocess.run([exe, "-sS", "-m", str(timeout), *origin.curl_args, TOR_CHECK_URL],
                           capture_output=True, text=True, timeout=timeout + 10)
        d = json.loads(p.stdout or "{}")
        return {"ip": d.get("IP", ""), "is_tor": bool(d.get("IsTor"))}
    except (subprocess.TimeoutExpired, ValueError):
        return {}


def by_id(origin_id: str) -> Origin:
    if origin_id == "server":
        return SERVER
    if origin_id == "tor" or origin_id.startswith("tor/"):
        return tor(origin_id.split("/", 1)[1] if "/" in origin_id else "0")
    raise ValueError(f"unknown origin: {origin_id}")
