"""Diagnosi TLS per host e completamento della catena via AIA (decisions/tls-incomplete-chain-2026-12-01.md).

Molti server inviano solo il certificato foglia e non l'intermedio. curl, che verifica solo con le radici di sistema,
fallisce («unable to get local issuer certificate», rc 60; openssl 20/21). I browser e i motori di ricerca invece
scaricano l'intermedio dall'URL «CA Issuers» dell'estensione Authority Information Access (AIA) del foglio e
completano la catena: il sito è accessibile.

Qui si fa lo stesso, e la verifica resta completa contro le radici di sistema:
1. `openssl s_client -verify_hostname` sull'host: codice di verifica e certificato foglia;
2. se manca l'emittente (codici 2, 20, 21): si legge l'URL «CA Issuers» del foglio, si scarica l'intermedio (DER o
   PEM o PKCS#7), lo si mette in cache in `lavoro/tls-aia-cache/` con sha256 e URL di origine;
3. si ripete la verifica con un pacchetto fatto delle radici di sistema più gli intermedi in cache.

Esiti (`subtype`): `tls_ok` (verifica riuscita senza aiuto), `tls_incomplete_chain` (riuscita solo con l'intermedio
AIA: NON è una violazione, è un avviso tecnico), oppure un difetto vero: `tls_expired`, `tls_hostname_mismatch`,
`tls_self_signed`, `tls_untrusted_root`, `tls_unverifiable_chain` (anche con AIA), `tls_handshake_failed` (nessun
handshake). Ogni esito porta il codice di verifica di openssl.

Rete: una connessione TLS per diagnosi e una richiesta per intermedio (cache per URL), ≥5 s tra due richieste allo
stesso host (`PACE`). Nessun dato personale.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "lavoro" / "tls-aia-cache"
SYSTEM_ROOTS = Path("/etc/ssl/certs/ca-certificates.crt")
PACE = 5.5
TIMEOUT = 25

OK, INCOMPLETE = "tls_ok", "tls_incomplete_chain"
EXPIRED, HOSTNAME, SELF_SIGNED = "tls_expired", "tls_hostname_mismatch", "tls_self_signed"
UNTRUSTED_ROOT, UNVERIFIABLE, HANDSHAKE = "tls_untrusted_root", "tls_unverifiable_chain", "tls_handshake_failed"
SUBTYPES = (OK, INCOMPLETE, EXPIRED, HOSTNAME, SELF_SIGNED, UNTRUSTED_ROOT, UNVERIFIABLE, HANDSHAKE)
DEFECTS = (EXPIRED, HOSTNAME, SELF_SIGNED, UNTRUSTED_ROOT, UNVERIFIABLE, HANDSHAKE)
ISSUER_MISSING = {2, 20, 21}   # unable to get issuer certificate / local issuer / verify the first certificate
LABELS = {
    INCOMPLETE: "avviso tecnico: il server non invia il certificato intermedio; browser e motori di ricerca completano "
                "la catena (AIA) e il sito è raggiungibile",
    EXPIRED: "certificato scaduto o non ancora valido", HOSTNAME: "certificato emesso per un altro nome",
    SELF_SIGNED: "certificato autofirmato", UNTRUSTED_ROOT: "catena che termina in una radice non riconosciuta",
    UNVERIFIABLE: "catena non verificabile nemmeno con l'intermedio AIA", HANDSHAKE: "handshake TLS non riuscito",
}

_last: dict[str, float] = {}
_lock = threading.Lock()
_memo: dict[str, dict] = {}


def _pace(host: str) -> None:
    with _lock:
        wait = _last.get(host, 0) + PACE - time.monotonic()
        _last[host] = time.monotonic() + max(0.0, wait)
    if wait > 0:
        time.sleep(wait)


def subtype_for(code: int | None, used_aia: bool = False) -> str:
    """Sottotipo dal codice di verifica di openssl (X509_V_ERR_*)."""
    if code is None:
        return HANDSHAKE
    if code == 0:
        return INCOMPLETE if used_aia else OK
    if code in (9, 10):
        return EXPIRED
    if code == 62:
        return HOSTNAME
    if code == 18:
        return SELF_SIGNED
    if code == 19:
        return UNTRUSTED_ROOT
    return UNVERIFIABLE


_VERIFY = re.compile(r"Verify return code: (\d+)")
_PEM = re.compile(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----", re.S)


def parse_s_client(text: str) -> tuple[int | None, list[str]]:
    """(codice di verifica, certificati PEM nell'ordine inviato dal server) dall'uscita di `s_client -showcerts`."""
    codes = _VERIFY.findall(text)
    certs = _PEM.findall(text)
    return (int(codes[-1]) if codes and certs else None), certs


def s_client(host: str, cafile: Path | None = None, port: int = 443) -> tuple[int | None, list[str]]:
    _pace(host)
    cmd = ["openssl", "s_client", "-connect", f"{host}:{port}", "-servername", host, "-verify_hostname", host,
           "-showcerts", "-CAfile", str(cafile or SYSTEM_ROOTS)]
    try:
        p = subprocess.run(cmd, input=b"", capture_output=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return None, []
    return parse_s_client(p.stdout.decode("utf-8", "replace"))


def cert_info(pem: str) -> dict:
    """issuer, scadenza e URL «CA Issuers» (AIA) di un certificato PEM."""
    p = subprocess.run(["openssl", "x509", "-noout", "-issuer", "-enddate", "-ext", "authorityInfoAccess"],
                       input=pem.encode(), capture_output=True, timeout=20)
    t = p.stdout.decode("utf-8", "replace")
    issuer = (re.search(r"^issuer=\s*(.*)$", t, re.M) or [None, ""])[1].strip()
    end = (re.search(r"^notAfter=(.*)$", t, re.M) or [None, ""])[1].strip()
    aia = re.findall(r"CA Issuers - URI:(\S+)", t)
    return {"issuer": issuer, "not_after": end, "aia_url": aia[0] if aia else ""}


def to_pem(data: bytes) -> str:
    """DER, PEM o PKCS#7 -> PEM (il primo certificato); "" se non leggibile."""
    if b"-----BEGIN CERTIFICATE-----" in data:
        m = _PEM.search(data.decode("latin-1"))
        return m.group(0) + "\n" if m else ""
    for cmd in (["openssl", "x509", "-inform", "DER"], ["openssl", "pkcs7", "-inform", "DER", "-print_certs"]):
        p = subprocess.run(cmd, input=data, capture_output=True, timeout=20)
        m = _PEM.search(p.stdout.decode("latin-1"))
        if p.returncode == 0 and m:
            return m.group(0) + "\n"
    return ""


def _index(cache: Path) -> dict:
    f = cache / "index.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def fetch_issuer(url: str, cache: Path = CACHE) -> dict | None:
    """Intermedio dall'URL AIA, in cache per URL: {url, sha256 (del PEM), file, fetched}."""
    cache.mkdir(parents=True, exist_ok=True)
    with _lock:
        idx = _index(cache)
        if url in idx and (cache / idx[url]["file"]).exists():
            return idx[url]
    from urllib.parse import urlsplit
    from visibilita_pa.core import netguard
    if netguard.url_interno(url):  # l'indirizzo lo scrive il certificato del sito
        return None
    _pace(urlsplit(url).hostname or url)
    try:
        p = subprocess.run(["curl", *netguard.PROTO_ARGS, "-sS", "-L", "--max-time", "30", "-A", "visibilita-pa/1.2 (AIA)", url],
                           capture_output=True, timeout=45)
    except subprocess.TimeoutExpired:
        return None
    pem = to_pem(p.stdout) if p.returncode == 0 else ""
    if not pem:
        return None
    sha = hashlib.sha256(pem.encode()).hexdigest()
    rec = {"url": url, "sha256": sha, "file": f"{sha}.pem",
           "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with _lock:
        (cache / rec["file"]).write_text(pem, encoding="utf-8")
        idx = _index(cache)
        idx[url] = rec
        (cache / "index.json").write_text(json.dumps(idx, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        _write_bundle(cache, idx)
    return rec


def _write_bundle(cache: Path, idx: dict) -> Path:
    out = cache / "bundle.pem"
    parts = [SYSTEM_ROOTS.read_text(encoding="utf-8")]
    parts += [(cache / r["file"]).read_text(encoding="utf-8") for _, r in sorted(idx.items())
              if (cache / r["file"]).exists()]
    out.write_text("\n".join(parts), encoding="utf-8")
    return out


def bundle(cache: Path = CACHE) -> Path:
    """Radici di sistema + intermedi AIA in cache (per `curl --cacert` e `s_client -CAfile`)."""
    f = cache / "bundle.pem"
    if not f.exists():
        cache.mkdir(parents=True, exist_ok=True)
        with _lock:
            _write_bundle(cache, _index(cache))
    return f


def diagnose(host: str, cache: Path = CACHE) -> dict:
    """Diagnosi TLS di un host (memo per processo). Vedi il docstring del modulo."""
    if host in _memo:
        return _memo[host]
    code, certs = s_client(host)
    d = {"host": host, "verify_code": code, "subtype": subtype_for(code), "leaf_issuer": "", "leaf_not_after": "",
         "aia_url": "", "aia_sha256": "", "verify_code_with_aia": "",
         "measured": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if certs:
        info = cert_info(certs[0])
        d.update(leaf_issuer=info["issuer"], leaf_not_after=info["not_after"], aia_url=info["aia_url"])
    if code in ISSUER_MISSING and d["aia_url"]:
        rec = fetch_issuer(d["aia_url"], cache)
        if rec:
            d["aia_sha256"] = rec["sha256"]
            code2, _ = s_client(host, bundle(cache))
            d["verify_code_with_aia"] = "" if code2 is None else code2
            d["subtype"] = subtype_for(code2, used_aia=True) if code2 is not None else UNVERIFIABLE
        else:
            d["subtype"] = UNVERIFIABLE
    elif code in ISSUER_MISSING:
        d["subtype"] = UNVERIFIABLE
    _memo[host] = d
    return d


def missing_issuer_error(curl_rc: int | None, error: str) -> bool:
    """curl rc 60 (o un messaggio di emittente locale mancante): candidato al completamento AIA."""
    return curl_rc == 60 or bool(re.search(r"unable to get local issuer|unable to verify the first certificate",
                                           error or "", re.I))
