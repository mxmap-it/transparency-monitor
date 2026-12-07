"""Measurement origins (ROADMAP R3.2): where a request leaves from. Every measurement records its `origin_id`.

Origins available on the server today (5/11/2026):
  server   direct from the server (datacenter IP, ASN recorded by the caller)
  residential  through the reverse SSH tunnel from Fabio's desktop (SOCKS5 on 127.0.0.1:1080, DNS
           included: socks5h). The desktop only keeps the tunnel (tools/residential/tunnel.ps1);
           everything runs server-side and exits from the home line (decision of Fabio, 6/11 late).
           The native desktop agent stays as the FINAL confirmation tier (real Chrome on Windows).
Not used, by decision of Fabio (D14, 7/12/2026): Tor (removed, not even for diagnosis) and VPNGate. Old rows with
`origin_id` «tor/…» stay readable in the databases; no new measurement can leave from Tor.

Politeness does not depend on the origin: the caller uses ONE Pacer for all origins, so the target IP sees at most
one request every HOST_INTERVAL seconds whatever the origin (METODO, ritmo per IP).
"""
from __future__ import annotations

import json
import shutil
import socket
import subprocess
from dataclasses import dataclass, field

TOR_CHECK_URL = "https://check.torproject.org/api/ip"


@dataclass(frozen=True)
class Origin:
    id: str                      # "server" | "residential/<slot>" (old rows may read "tor/<slot>")
    kind: str                    # "server" | "residential"
    curl_args: tuple[str, ...] = field(default_factory=tuple)

    def describe(self) -> dict:
        return {"origin_id": self.id, "origin_kind": self.kind}


SERVER = Origin("server", "server")

# Residential tunnels: one reverse SSH tunnel per home line, one SOCKS port each (slot "fabio" = 1080).
# More lines (friends', with their consent) register here or via VPA_RESIDENTIAL_TUNNELS="name:port,...".
RESIDENTIAL_TUNNELS: dict[str, int] = {"fabio": 1080}


def _tunnels() -> dict[str, int]:
    import os
    extra = os.environ.get("VPA_RESIDENTIAL_TUNNELS", "")
    out = dict(RESIDENTIAL_TUNNELS)
    for part in filter(None, (p.strip() for p in extra.split(","))):
        name, _, port = part.partition(":")
        if port.isdigit():
            out[name] = int(port)
    return out


def residential(slot: str = "fabio") -> Origin:
    port = _tunnels()[slot]
    return Origin(f"residential/{slot}", "residential", ("--proxy", f"socks5h://127.0.0.1:{port}"))


def residential_available(slot: str = "fabio", timeout: float = 2.0) -> bool:
    """True when that home line's reverse tunnel is up (its SOCKS port answers on the server)."""
    try:
        with socket.create_connection(("127.0.0.1", _tunnels().get(slot, 0)), timeout=timeout):
            return True
    except OSError:
        return False


def first_residential_available() -> Origin | None:
    """The first home line whose tunnel is up, or None: the automatic counter-check origin."""
    for slot in _tunnels():
        if residential_available(slot):
            return residential(slot)
    return None


def available() -> list[Origin]:
    out = [SERVER]
    for slot in _tunnels():
        if residential_available(slot):
            out.append(residential(slot))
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


def proxy_url(origin: Origin) -> str | None:
    """Browser-usable proxy URL for an origin, or None for a direct origin.

    Chromium takes `socks5://` (DNS goes through the proxy anyway) and ignores SOCKS credentials,
    so the scheme is rewritten and credentials are dropped: a Tor origin through a browser rung
    still exits via Tor but WITHOUT per-slot circuit isolation (recorded limit)."""
    for i, a in enumerate(origin.curl_args):
        if a == "--proxy":
            url = origin.curl_args[i + 1].replace("socks5h://", "socks5://")
            if "@" in url:
                scheme, _, rest = url.partition("://")
                url = f"{scheme}://{rest.rpartition('@')[2]}"
            return url
    return None


def by_id(origin_id: str) -> Origin:
    if origin_id == "server":
        return SERVER
    if origin_id == "tor" or origin_id.startswith("tor/"):
        raise ValueError("Tor is not an origin any more (decision of Fabio, D14, 7/12/2026)")
    if origin_id == "residential" or origin_id.startswith("residential/"):
        return residential(origin_id.split("/", 1)[1] if "/" in origin_id else "fabio")
    raise ValueError(f"unknown origin: {origin_id}")
