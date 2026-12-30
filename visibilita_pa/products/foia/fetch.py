"""Accesso alle pagine per la misura dell'accesso civico: rete dal server o replay offline dall'archivio
(foia-pipeline, METODO «Accesso civico: pipeline»).

Due «fetcher» con la stessa interfaccia, così la misura è una sola funzione (`crawl.measure`):

- `LiveFetcher`: `checks.curl` (UA del progetto, completamento AIA) col `Pacer` (≥ 5 s per IP); ogni passo registra
  `trace_sha256` (log curl più corpo, `store_blob`), errore, codice curl, Last-Modified. Registri e moduli si
  scaricano con verifica dello status e si archiviano (`store_blob` del corpo più una traccia con le intestazioni).
- `ReplayFetcher`: rilegge le stesse risposte dall'archivio content-addressed, senza rete. Per i giri nuovi segue
  `trace_sha256`/`body_sha256` dei passi registrati; per il pilota foia-pilot-0.1 (passi senza hash) cerca la
  traccia per URL e ora di misura (`UrlIndex`). Una pagina che non c'è diventa `skipped=not_archived`, mai un esito.

Limiti per ente e per visita (ENT-R12 di accessociviconline, docs/spec/06): al massimo 30 pagine, 10 documenti e
20 MB. Su 403, 429 o CAPTCHA l'host si ferma per 7 giorni (ENT-R13), con il blocco registrato in
`lavoro/foia/host-blocks.sqlite` e condiviso fra i giri; su 429 vale anche Retry-After se è più lungo.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import subprocess
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from visibilita_pa.core import common, netguard
from visibilita_pa.core.common import UA_BOT, store_blob
from visibilita_pa.core.probes import basic as probe_basic, checks

PIPELINE = "foia-pipeline-0.3"  # 0.3: regola di conoscenza solo alla fine, error.html = errore tecnico
MAX_PAGES, MAX_DOCS, MAX_BYTES = 30, 10, 20_000_000  # ENT-R12, per ente e per visita
BLOCK_DAYS = 7  # ENT-R13
BLOCK_STATUS = {403: "http_403", 429: "http_429"}
SEP = b"\n\n@@CORPO@@\n"  # separatore fra log curl e corpo nei blob di `checks.curl`
TRACE_BODY_LIMIT = 3_000_000  # `checks.curl` archivia al massimo 3 MB di corpo
FILE_TIMEOUT = 90
WORK = common.ROOT / "lavoro" / "foia"
BLOCKS_DB = WORK / "host-blocks.sqlite"


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def host_of(url: str) -> str:
    return (urlsplit(url or "").hostname or "").lower()


def url_key(url: str) -> str:
    """Chiave di confronto di un URL richiesto: host minuscolo, porta solo se non standard, percorso e query,
    senza frammento (curl non lo manda)."""
    try:
        p = urlsplit((url or "").strip())
        port = p.port
    except ValueError:
        return ""
    h = (p.hostname or "").lower()
    if port and not ((p.scheme == "https" and port == 443) or (p.scheme == "http" and port == 80)):
        h = f"{h}:{port}"
    return h + (p.path or "/") + (f"?{p.query}" if p.query else "")


# --- limiti per ente ---------------------------------------------------------------------------------------

class Budget:
    """Limiti di ENT-R12 per una visita: pagine, documenti, byte."""

    def __init__(self, pages: int = MAX_PAGES, docs: int = MAX_DOCS, max_bytes: int = MAX_BYTES):
        self.max = {"page": pages, "file": docs}
        self.used = {"page": 0, "file": 0}
        self.max_bytes, self.bytes = max_bytes, 0

    def refuse(self, kind: str) -> str:
        """Motivo del rifiuto ("" se la richiesta si può fare)."""
        if self.used[kind] >= self.max[kind]:
            return "budget_pages" if kind == "page" else "budget_docs"
        if self.bytes >= self.max_bytes:
            return "budget_bytes"
        return ""

    def spend(self, kind: str, nbytes: int) -> None:
        self.used[kind] += 1
        self.bytes += max(0, int(nbytes or 0))

    def bytes_left(self) -> int:
        return max(0, self.max_bytes - self.bytes)


# --- blocchi per host --------------------------------------------------------------------------------------

def block_reason(status, signatures) -> str:
    if status in BLOCK_STATUS:
        return BLOCK_STATUS[status]
    if "CAPTCHA" in (signatures or []):
        return "captcha"
    return ""


class HostBlocks:
    """Stop di 7 giorni per host dopo 403, 429 o CAPTCHA (ENT-R13). Tabella `blocks`, una riga per evento."""

    def __init__(self, path: Path | str = BLOCKS_DB):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.c = sqlite3.connect(self.path, timeout=60, check_same_thread=False)
        self.c.execute("CREATE TABLE IF NOT EXISTS blocks(host TEXT, ts TEXT, until TEXT, status INTEGER, reason TEXT,"
                       " url TEXT, trace_sha256 TEXT, run_id TEXT)")
        self.c.execute("CREATE INDEX IF NOT EXISTS blocks_host ON blocks(host, until)")
        self.c.commit()

    def active(self, host: str, at: datetime) -> dict | None:
        with self.lock:
            r = self.c.execute("SELECT host, ts, until, status, reason, url, run_id FROM blocks WHERE host = ? AND"
                               " until > ? ORDER BY until DESC LIMIT 1", (host, iso(at))).fetchone()
        return dict(zip(("host", "ts", "until", "status", "reason", "url", "run_id"), r)) if r else None

    def add(self, host: str, at: datetime, status, reason: str, url: str, trace_sha256: str, run_id: str,
            retry_after: int = 0) -> str:
        until = at + max(timedelta(days=BLOCK_DAYS), timedelta(seconds=retry_after or 0))
        with self.lock:
            self.c.execute("INSERT INTO blocks VALUES (?,?,?,?,?,?,?,?)",
                           (host, iso(at), iso(until), status, reason, url, trace_sha256, run_id))
            self.c.commit()
        return iso(until)


def retry_after_seconds(headers: dict) -> int:
    v = next((v for k, v in (headers or {}).items() if k.lower() == "retry-after"), "")
    return int(v) if str(v).strip().isdigit() else 0


# --- visita di un ente ------------------------------------------------------------------------------------

@dataclass
class Visit:
    """Stato di una visita: limiti, passi registrati, segnali; `recorded` sono i passi del giro sorgente (replay)."""
    entity_id: str
    started: datetime
    run_id: str = ""
    budget: Budget = field(default_factory=Budget)
    steps: list = field(default_factory=list)
    signals: list = field(default_factory=list)
    recorded: list | None = None

    def signal(self, s: str) -> None:
        if s and s not in self.signals:
            self.signals.append(s)


def header(d: dict, name: str) -> str:
    return next((v for k, v in (d.get("intest") or {}).items() if k.lower() == name), "")


def step_record(role: str, kind: str, url: str, d: dict, ts: str) -> dict:
    return {"role": role, "kind": kind, "url": url, "status": d.get("status"), "final_url": d.get("finale") or "",
            "trace_sha256": d.get("traccia_sha256") or "", "body_sha256": d.get("sha256_corpo") or "",
            "bytes": d.get("byte") or 0, "curl_code": d.get("codice_curl"), "error": d.get("errore") or "",
            "content_type": header(d, "content-type"), "last_modified": header(d, "last-modified"),
            "tls_incomplete_chain": bool(d.get("tls_incomplete_chain")), "skipped": d.get("skipped") or "",
            "block": d.get("block") or "", "ts": ts}


def skipped(url: str, reason: str) -> dict:
    return {"url": url, "status": None, "finale": "", "_html": "", "skipped": reason, "errore": reason}


# --- tracce curl ------------------------------------------------------------------------------------------

_REQ = re.compile(r"^> [A-Z]+ (\S+) HTTP/[\d.]+\s*$")
_STATUS = re.compile(r"^< HTTP/[\d.]+ (\d{3})", re.M)
_CURL_ERR = re.compile(r"^curl: \((\d+)\) (.*)$", re.M)
_KEEP = ("server", "content-type", "x-robots-tag", "cf-ray", "cf-mitigated", "x-powered-by", "x-generator", "location",
         "retry-after", "x-iinfo", "x-cdn", "set-cookie", "via", "x-cache", "akamai-grn", "last-modified")


def trace_requests(trace: str) -> list[str]:
    """URL delle richieste di un log `curl -v`, nell'ordine (redirect compresi)."""
    urls, port, scheme, tls, pending = [], None, None, False, None
    for line in trace.splitlines():
        if line.startswith("* Connected to "):
            m = re.search(r"port (\d+)", line)
            port, tls, scheme = (int(m.group(1)) if m else port), False, None
        elif line.startswith("* SSL connection using") or line.startswith("* ALPN: server accepted"):
            tls = True
        elif line.startswith("* [HTTP/2]") and ":scheme: " in line:
            m = re.search(r":scheme: (\w+)\]", line)
            scheme = m.group(1) if m else scheme
        elif line.startswith("> "):
            m = _REQ.match(line)
            if m:
                pending = m.group(1)
            elif line.lower().startswith("> host: ") and pending is not None:
                h = line[8:].strip()
                sch = scheme or ("https" if port == 443 or tls else "http")
                urls.append(f"{sch}://{h}{pending}" if pending.startswith("/") else pending)
                pending = None
    return urls


def from_trace(blob: bytes, sha: str) -> dict:
    """Ricostruisce dal blob di `checks.curl` lo stesso dizionario che `checks.curl` aveva restituito."""
    tb, _, body = blob.partition(SEP)
    trace = tb.decode("utf-8", "replace")
    reqs = trace_requests(trace)
    statuses = _STATUS.findall(trace)
    status = int(statuses[-1]) if statuses else None
    m = _CURL_ERR.search(trace)
    testo = body.decode("utf-8", "replace")
    intest = checks._ultime_intestazioni(trace)
    d = {"url": reqs[0] if reqs else "", "status": status, "finale": reqs[-1] if reqs else "",
         "redirect": max(0, len(reqs) - 1), "byte": len(body), "codice_curl": int(m.group(1)) if m else 0,
         "errore": m.group(2).strip() if m else "", "sha256_corpo": hashlib.sha256(body).hexdigest() if body else "",
         "intest": {k: v for k, v in intest.items() if k.lower() in _KEEP}, "traccia_sha256": sha, "_html": testo,
         "body_truncated": len(body) >= TRACE_BODY_LIMIT}
    d["firme"] = probe_basic.firme(status, intest, testo) if status else []
    d["noindex"] = probe_basic.noindex(intest, testo) if status and status < 400 else []
    d["titolo"] = (re.search(r"<title[^>]*>(.*?)</title>", testo, re.I | re.S) or [None, ""])[1].strip()[:160]
    return d


def blob_path(sha: str) -> Path:
    return common.ARCHIVE_DIR / "blobs" / "sha256" / sha[:2] / sha[2:4] / sha


def read_blob(sha: str) -> bytes | None:
    if not re.fullmatch(r"[0-9a-f]{64}", sha or ""):
        return None
    p = blob_path(sha)
    return p.read_bytes() if p.exists() else None


_DATE_HDR = re.compile(r"^< date:", re.I | re.M)


class UrlIndex:
    """Indice URL richiesto → tracce dell'archivio [(mtime, sha256, con intestazione Date)], per il replay dei giri
    senza hash nei passi. Si costruisce leggendo solo l'inizio di ogni blob (il log curl): circa 20 s su 90.000 blob.
    Le richieste fallite prima di partire (DNS, connessione) non hanno l'URL nel log e non entrano: nel replay
    restano «non archiviate», come allora restavano senza risposta."""

    def __init__(self, entries: dict[str, list[tuple]] | None = None):
        self.entries = entries or {}

    @classmethod
    def build(cls, hosts: set[str] | None = None, archive: Path | None = None) -> "UrlIndex":
        root = (archive or common.ARCHIVE_DIR) / "blobs" / "sha256"
        entries: dict[str, list[tuple[float, str]]] = {}
        for dp, _, fn in os.walk(root):
            for f in fn:
                if len(f) != 64:
                    continue
                p = os.path.join(dp, f)
                try:
                    with open(p, "rb") as fh:
                        head = fh.read(131072)
                    mt = os.path.getmtime(p)
                except OSError:
                    continue
                if not head.startswith(b"*"):
                    continue
                trace = head.partition(SEP)[0].decode("utf-8", "replace")
                reqs = trace_requests(trace)
                if not reqs:
                    continue
                k = url_key(reqs[0])
                if hosts is not None and k.split("/", 1)[0].split(":")[0] not in hosts:
                    continue
                entries.setdefault(k, []).append((mt, f, bool(_DATE_HDR.search(trace))))
        for v in entries.values():
            v.sort()
        return cls(entries)

    def candidates(self, url: str) -> list[tuple]:
        return self.entries.get(url_key(url), [])

    def pick(self, url: str, around: datetime, after: float = 0.0, window: float = 1800.0) -> str:
        """Traccia della richiesta fatta da una visita iniziata in `around`: la prima registrata da lì (meno 5 s)
        e dopo `after`, entro `window` secondi. Altrimenti, solo per i server che non mandano Date, la più recente
        precedente: quei server restituiscono byte identici e l'archivio non riscrive il blob, che conserva la data
        della prima volta. Una traccia precedente con Date non può essere la stessa risposta."""
        t0 = around.timestamp()
        cands = self.candidates(url)
        for mt, sha, _ in cands:
            if mt >= max(t0 - 5, after) and mt <= t0 + window:
                return sha
        older = [sha for mt, sha, dated in cands if mt < t0 - 5 and not dated]
        return older[-1] if older else ""

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.entries), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "UrlIndex":
        return cls({k: [tuple(x) for x in v] for k, v in json.loads(path.read_text(encoding="utf-8")).items()})


# --- download dei file (registri e moduli) ---------------------------------------------------------------

def curl_file(url: str, ua: str, max_bytes: int) -> dict:
    """Scarica un documento con verifica TLS (radici di sistema + intermedi AIA): corpo, status, content-type,
    traccia. Il corpo si archivia a parte (`store_blob`), la traccia senza corpo."""
    from visibilita_pa.core import tls_aia
    arg = ["curl", "-4", *netguard.PROTO_ARGS, "-sS", "-v", "-L", "--max-redirs", "8", "-m", str(FILE_TIMEOUT),
           "--max-filesize", str(max(1, max_bytes)), "--cacert", str(tls_aia.bundle()), "-A", ua, "-o", "-",
           "-w", "\n@@CURL@@%{json}", url]
    try:
        p = subprocess.run(arg, capture_output=True, timeout=FILE_TIMEOUT + 30)
    except subprocess.TimeoutExpired:
        return {"url": url, "status": None, "errore": "timeout del processo curl", "codice_curl": 28, "_data": b""}
    body, _, meta = p.stdout.rpartition(b"\n@@CURL@@")
    try:
        m = json.loads(meta.decode("utf-8", "replace"))
    except ValueError:
        m = {}
    if netguard.ip_non_pubblico(m.get("remote_ip", "")):
        return {"url": url, "status": None, "finale": m.get("url_effective", ""), "codice_curl": p.returncode,
                "errore": netguard.NON_PUBLIC, "byte": 0, "intest": {}, "traccia_sha256": "", "sha256_corpo": "",
                "_data": b""}
    trace = p.stderr.decode("utf-8", "replace")
    status = m.get("http_code") or None
    data = body if p.returncode == 0 and status and 200 <= status < 300 else b""
    intest = checks._ultime_intestazioni(trace)
    return {"url": url, "status": status, "finale": m.get("url_effective", ""), "codice_curl": p.returncode,
            "errore": (m.get("errormsg") or "") if p.returncode else "", "byte": len(body),
            "intest": {k: v for k, v in intest.items() if k.lower() in _KEEP},
            "traccia_sha256": store_blob(trace.encode() + SEP),
            "sha256_corpo": store_blob(data) if data else "", "_data": data}


# --- fetcher ----------------------------------------------------------------------------------------------

class LiveFetcher:
    """Rete dal server, col Pacer condiviso, i limiti di ENT-R12 e i blocchi per host di ENT-R13."""
    mode = "live"
    downloads_files = True

    def __init__(self, pacer, blocks: HostBlocks | None, run_id: str, ua: str = UA_BOT, page_get=None,
                 file_get=None, clock=utcnow, block_signal=None):
        self.pacer, self.blocks, self.run_id, self.ua, self.clock = pacer, blocks, run_id, ua, clock
        # segnale di stop dell'host: quello delle regole (rules.host_block_signal) se c'è, altrimenti block_reason
        self.block_signal = block_signal or (lambda d: block_reason(d.get("status"), d.get("firme")))
        self.page_get = page_get or checks.curl
        self.file_get = file_get or curl_file

    def _gate(self, url: str, visit: Visit, kind: str) -> str:
        why = visit.budget.refuse(kind)
        if why:
            visit.signal("budget_exhausted")
            return why
        h = host_of(url)
        if self.blocks and self.blocks.active(h, self.clock()):
            visit.signal("host_blocked")
            return "host_blocked"
        return ""

    def _after(self, url: str, d: dict, visit: Visit) -> None:
        h = host_of(d.get("finale") or url)
        why = self.block_signal(d)
        if why and self.blocks:
            ra = retry_after_seconds(d.get("intest"))
            d["block"] = f"{why} until {self.blocks.add(h, self.clock(), d.get('status'), why, url, d.get('traccia_sha256', ''), self.run_id, ra)}"
            visit.signal("host_blocked")
            if ra and self.pacer is not None:
                self.pacer.backoff(h, ra)

    def page(self, url: str, visit: Visit, role: str) -> dict:
        ts = iso(self.clock())
        why = self._gate(url, visit, "page")
        if why:
            d = skipped(url, why)
        else:
            if self.pacer is not None:
                with self.pacer(host_of(url)):
                    d = self.page_get(url, self.ua)
            else:
                d = self.page_get(url, self.ua)
            visit.budget.spend("page", d.get("byte") or 0)
            self._after(url, d, visit)
        visit.steps.append(step_record(role, "page", url, d, ts))
        return d

    def file(self, url: str, visit: Visit, role: str) -> dict:
        ts = iso(self.clock())
        why = self._gate(url, visit, "file")
        if why:
            d = {**skipped(url, why), "_data": b""}
        else:
            if self.pacer is not None:
                with self.pacer(host_of(url)):
                    d = self.file_get(url, self.ua, visit.budget.bytes_left())
            else:
                d = self.file_get(url, self.ua, visit.budget.bytes_left())
            visit.budget.spend("file", len(d.get("_data") or b""))
            self._after(url, d, visit)
        visit.steps.append(step_record(role, "file", url, d, ts))
        return d


class ReplayFetcher:
    """Replay offline: le stesse risposte, rilette dall'archivio. Nessuna richiesta di rete."""
    mode = "replay"
    downloads_files = True

    def __init__(self, url_index: UrlIndex | None = None):
        self.index = url_index

    def _recorded(self, url: str, visit: Visit, kind: str) -> dict | None:
        for s in visit.recorded or []:
            if not s.get("_used") and s.get("url") == url and s.get("kind", "page") == kind:
                s["_used"] = True
                return s
        return None

    def _from_index(self, url: str, visit: Visit) -> dict | None:
        if not self.index:
            return None
        after = getattr(visit, "_last_mtime", 0.0)
        sha = self.index.pick(url, visit.started, after=after)
        blob = read_blob(sha) if sha else None
        if blob is None:
            return None
        d = from_trace(blob, sha)
        mt = {c[1]: c[0] for c in self.index.candidates(url)}.get(sha, 0.0)
        if d.get("codice_curl") in checks.CURL_TLS_RC:  # riprova AIA di `checks.curl`: la traccia seguente
            nxt = [(c[0], c[1]) for c in self.index.candidates(url) if mt < c[0] <= mt + 120]
            for m, s in nxt:
                b = read_blob(s)
                r = from_trace(b, s) if b else None
                if r and r.get("status"):
                    d, mt = {**r, "tls_incomplete_chain": True}, m
                    break
        visit._last_mtime = max(after, mt - 5)
        return d

    def page(self, url: str, visit: Visit, role: str) -> dict:
        rec = self._recorded(url, visit, "page")
        d = None
        if rec and rec.get("skipped"):
            d = skipped(url, rec["skipped"])
        elif rec and rec.get("trace_sha256"):
            blob = read_blob(rec["trace_sha256"])
            if blob is not None:
                d = {**from_trace(blob, rec["trace_sha256"]),
                     "tls_incomplete_chain": bool(rec.get("tls_incomplete_chain"))}
        if d is None:
            d = self._from_index(url, visit)
        if d is None:
            d = skipped(url, "not_archived")
            visit.signal("not_archived")
        visit.budget.spend("page", d.get("byte") or 0)
        visit.steps.append(step_record(role, "page", url, d, rec.get("ts", "") if rec else ""))
        return d

    def file(self, url: str, visit: Visit, role: str) -> dict:
        rec = self._recorded(url, visit, "file")
        d = None
        if rec and rec.get("skipped"):
            d = {**skipped(url, rec["skipped"]), "_data": b""}
        elif rec:
            data = read_blob(rec.get("body_sha256", "")) if rec.get("body_sha256") else b""
            tb = read_blob(rec.get("trace_sha256", "")) if rec.get("trace_sha256") else None
            if data is not None and (tb is not None or not rec.get("trace_sha256")):
                intest = checks._ultime_intestazioni(tb.decode("utf-8", "replace")) if tb else {}
                d = {"url": url, "status": rec.get("status"), "finale": rec.get("final_url", ""),
                     "codice_curl": rec.get("curl_code"), "errore": rec.get("error", ""), "byte": rec.get("bytes", 0),
                     "intest": {k: v for k, v in intest.items() if k.lower() in _KEEP},
                     "traccia_sha256": rec.get("trace_sha256", ""), "sha256_corpo": rec.get("body_sha256", ""),
                     "_data": data or b""}
        if d is None:
            d = {**skipped(url, "not_archived"), "_data": b""}
            visit.signal("not_archived")
        visit.budget.spend("file", len(d.get("_data") or b""))
        visit.steps.append(step_record(role, "file", url, d, rec.get("ts", "") if rec else ""))
        return d
