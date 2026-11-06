"""OONI Probe as the low-level instrument (DNS, TCP, TLS, HTTP transaction): PROBING-METHOD.md §5, decision of Fabio 6/11.

We do not reinvent the network taxonomy: the failure string and the failed operation are OONI's, verbatim
(list in schemas/ooni-failures-v<VERSION>.txt). Our outcome is derived from them through OUTCOME_BY_FAILURE.

Autonomous setup (no contact with anyone but the targets), built by tools/ooni/build.sh:
  miniooni-vpa  --probe-services pointing at tools/ooni/backend.py (local), VPA_PROBE_IP set (no STUN/IP lookups)
  oohelperd-vpa our own control (web_connectivity test helper), system resolver (VPA_TH_SYSTEM_DNS)
Uploading to the OONI collector is always off (-n).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import socket
import subprocess
import sys
import uuid
from pathlib import Path

from visibilita_pa.core.common import ROOT

VERSION = "3.31.1"
DIR = ROOT / "vendor" / "ooni" / f"v{VERSION}"
MINIOONI = DIR / "miniooni-vpa"
OOHELPERD = DIR / "oohelperd-vpa"
BACKEND = ROOT / "tools" / "ooni" / "backend.py"
BACKEND_PORT, TH_PORT = 18767, 18765
WORK = Path(os.environ.get("OONI_WORK", ROOT / "lavoro" / "ooni"))
FAILURES_FILE = ROOT / "schemas" / f"ooni-failures-v{VERSION}.txt"

# operations below HTTP: here OONI's verdict is the outcome
LOW_OPERATIONS = {"resolve", "connect", "tls_handshake"}

# OONI failure string -> our outcome (level1.OUTCOMES). Not listed -> "network_other", failure kept verbatim.
OUTCOME_BY_FAILURE = {
    "dns_nxdomain_error": "dns_error", "dns_no_answer": "dns_error", "dns_refused_error": "dns_error",
    "dns_server_misbehaving": "dns_error", "dns_servfail_error": "dns_error", "dns_bogon_error": "dns_error",
    "dns_non_recoverable_failure": "dns_error", "dns_temporary_failure": "dns_error",
    "dns_address_family_not_supported": "dns_error",
    "connection_refused": "connect_error", "host_unreachable": "connect_error", "network_unreachable": "connect_error",
    "network_down": "connect_error",
    "generic_timeout_error": "timeout", "timed_out": "timeout",
    "connection_reset": "connection_closed", "eof_error": "connection_closed", "connection_aborted": "connection_closed",
    "ssl_invalid_hostname": "tls_invalid", "ssl_unknown_authority": "tls_invalid",
    "ssl_invalid_certificate": "tls_invalid", "ssl_failed_handshake": "tls_invalid",
}


def known_failures() -> set[str]:
    return {x.strip() for x in FAILURES_FILE.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")}


def available() -> bool:
    return MINIOONI.exists() and OOHELPERD.exists()


def probe_ip() -> str:
    """Public IP of this origin without asking anyone: VPA_PROBE_IP, else the source address of the default route."""
    if os.environ.get("VPA_PROBE_IP"):
        return os.environ["VPA_PROBE_IP"]
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))  # TEST-NET, no packet is sent by a UDP connect
        return s.getsockname()[0]


def _listening(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except OSError:
        return False


def ensure_services() -> None:
    """Start the local backend and our control (oohelperd) if they are not running."""
    WORK.mkdir(parents=True, exist_ok=True)
    if not _listening(TH_PORT):
        subprocess.Popen([str(OOHELPERD), "-api-endpoint", f"127.0.0.1:{TH_PORT}", "-pprof-endpoint", "127.0.0.1:18766"],
                         env={**os.environ, "VPA_TH_SYSTEM_DNS": "1"}, start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=open(WORK / "oohelperd.log", "ab"), stderr=subprocess.STDOUT)
    if not _listening(BACKEND_PORT):
        subprocess.Popen([sys.executable, str(BACKEND), str(BACKEND_PORT), f"http://127.0.0.1:{TH_PORT}"],
                         start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=open(WORK / "backend.log", "ab"), stderr=subprocess.STDOUT)


def run(url: str, experiment: str = "urlgetter", timeout: int = 150) -> dict:
    """One OONI measurement. Returns the raw measurement (dict), or {"tool_error": ...}."""
    ensure_services()
    tmp = WORK / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    out = tmp / f"{uuid.uuid4().hex}.jsonl"
    cmd = [str(MINIOONI), "--home", str(WORK / "home"), "-n", "-y", "--probe-services", f"http://127.0.0.1:{BACKEND_PORT}",
           "-o", str(out), experiment, "-i", url]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, env={**os.environ, "VPA_PROBE_IP": probe_ip()})
        if not out.exists():
            return {"tool_error": f"miniooni rc={p.returncode}: {p.stderr.decode(errors='replace')[-300:]}"}
        return json.loads(out.read_text(encoding="utf-8").splitlines()[0])
    except (subprocess.TimeoutExpired, ValueError, IndexError) as e:
        return {"tool_error": f"{type(e).__name__}: {e}"[:300]}
    finally:
        out.unlink(missing_ok=True)


def store(m: dict) -> str:
    """Keep the raw OONI measurement whole (readable with OONI tools): lavoro/ooni/raw/<sha256>.json.gz."""
    data = json.dumps(m, sort_keys=True, ensure_ascii=False).encode()
    sha = hashlib.sha256(data).hexdigest()
    d = WORK / "raw"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{sha}.json.gz"
    if not p.exists():
        p.write_bytes(gzip.compress(data, mtime=0))
    return sha


def summary(m: dict) -> dict:
    """OONI's verdict, verbatim. Pure."""
    if "tool_error" in m:
        return {"ooni_version": VERSION, "ooni_tool_error": m["tool_error"]}
    tk = m.get("test_keys") or {}
    req = (tk.get("requests") or [{}])[0] or {}
    return {"ooni_version": VERSION, "ooni_experiment": m.get("test_name", ""),
            "ooni_failure": tk.get("failure"), "ooni_failed_operation": tk.get("failed_operation"),
            "ooni_http_status": ((req.get("response") or {}).get("code")) or None,
            "ooni_probe_asn": m.get("probe_asn", "")}


def apply(k: dict, s: dict, network_outcomes: set[str]) -> dict:
    """Low level: OONI decides. k = our classification (level1.classify), s = summary(). Pure.

    - OONI failed below HTTP: outcome from OUTCOME_BY_FAILURE (unlisted string -> network_other), string kept verbatim;
    - OONI reached HTTP but curl saw a network error: network_disagreement (a network outcome, so the 3-day rule applies);
    - otherwise our outcome stays (HTTP and content level are ours: soft-404, login, WAF, ...).
    """
    k = {**k, "ooni": s}
    if "ooni_tool_error" in s:
        return k
    f, op = s.get("ooni_failure"), s.get("ooni_failed_operation")
    if f and op in LOW_OPERATIONS:
        k["curl_outcome"] = k["outcome"]
        k["outcome"] = OUTCOME_BY_FAILURE.get(f, "network_other")
    elif k["outcome"] in network_outcomes and k["outcome"] != "http_5xx" and k["outcome"] != "rate_limited":
        k["curl_outcome"] = k["outcome"]
        k["outcome"] = "network_disagreement"
    return k
