"""Indice delle prove: dallo sha256 di un corpo alla traccia archiviata che lo contiene (W1-12, evidence-index-0.2).

L'archivio `archivio/blobs/sha256/ab/cd/<sha>` è content-addressed (`core.common.store_blob`, che qui non si tocca).
Ogni richiesta di `checks.curl` vi scrive una *traccia*: lo stderr di `curl -v` (risoluzione, connessione, TLS, richieste
e intestazioni di ogni passo, redirect, errore) seguito da `\\n\\n@@CORPO@@\\n` e dal corpo, troncato a 3.000.000 di byte.
Le misure registrano lo sha256 del corpo (`sha256_corpo`, `page_sha256`, `robots_sha256`, `home_sha256`, …) ma non
quello della traccia (gap AT-08): questo indice ricostruisce il collegamento all'indietro, offline e senza rete.

Indice in `lavoro/evidence/body-index.sqlite` (fuori da git; il contenuto dell'archivio non si pubblica):
- `blobs`: un record per file dell'archivio (tipo, formato, dimensione, mtime, integrità del nome);
- `bodies`: i corpi contenuti in ciascun blob, con URL richiesto, URL finale, status, User-Agent, IP, troncamento;
  `text_sha256` è lo sha256 del corpo decodificato in UTF-8 (errori sostituiti) e ricodificato, quando differisce da
  quello dei byte: è l'impronta che `map.fetch_robots` registra per robots.txt (`sha256(text.encode())`);
- `refs`: dove i database e i file di misura citano uno sha256 presente nell'indice (fonte, run, chiave, elemento, ts);
- `ref_stats`: per fonte, run e chiave, quanti sha256 citati si ritrovano nell'archivio;
- `dirs`: mtime delle cartelle foglia già lette, per l'aggiornamento incrementale.

Tipi di blob (`kind`): `curl_trace` (checks.curl), `http_dump` (dump di probes.extended, requests o curl), `har`
(Playwright, probes.extended), `raw` (il blob è il corpo stesso: HTML del browser, fonti scaricate, moduli).

Le misure citano il corpo, non la traccia: il legame traccia → run è quindi per corpo (`via: body`) e vale per tutte
le tracce con quel corpo. La traccia di una misura si sceglie con il suo ts: `find_trace(sha, at=ts)` (0.2: `at` in
ISO 8601 con scostamento convertito in UTC, o data sola = giorno UTC).

I DB di misura si aprono in sola lettura (`mode=ro`); quelli in WAL vanno letti come mxmap.it (STATE, incidente
«readonly database»): `tools/evidence/build_index.py` si esegue come mxmap.it.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from pathlib import Path
from urllib.parse import urlsplit

from visibilita_pa.core.common import ARCHIVE_DIR, ROOT

INDEX_VERSION = "evidence-index-0.2"
PARSER_VERSION = "evidence-index-0.1"   # lettore dei blob (colonna blobs.parser_version): invariato nella 0.2
INDEX_DB =Path(os.environ.get("VPA_EVIDENCE_INDEX", ROOT / "lavoro" / "evidence" / "body-index.sqlite"))

TRACE_MARK = b"\n\n@@CORPO@@\n"   # separatore scritto da checks.curl fra stderr e corpo
TRUNCATE_AT = 3_000_000           # checks.curl archivia al massimo questi byte del corpo

KINDS = ("curl_trace", "http_dump", "har", "raw")
KIND_RANK = {k: i for i, k in enumerate(KINDS)}   # ordine di preferenza in find_trace
MEDIA = ("html", "xml", "json", "pdf", "zip", "gzip", "text", "binary", "empty")

_HEX64 = re.compile(r"[0-9a-f]{64}")
_HEX_PREFIX = re.compile(r"[0-9a-f]{8,64}")
_SHA_KEY = re.compile(r'"([A-Za-z0-9_]*sha256[A-Za-z0-9_]*)"\s*:\s*"([0-9a-f]{64})"')

SCHEMA = """
CREATE TABLE IF NOT EXISTS blobs(
  sha256 TEXT PRIMARY KEY, kind TEXT, media TEXT, size INTEGER, mtime TEXT, integrity_ok INTEGER,
  n_bodies INTEGER, error TEXT, parser_version TEXT, indexed_at TEXT);
CREATE TABLE IF NOT EXISTS bodies(
  blob_sha256 TEXT, part INTEGER, body_sha256 TEXT, text_sha256 TEXT, body_len INTEGER, truncated INTEGER,
  url TEXT, final_url TEXT,
  host TEXT, status INTEGER, statuses TEXT, content_type TEXT, user_agent TEXT, ip TEXT, curl_rc INTEGER, error TEXT,
  PRIMARY KEY(blob_sha256, part));
CREATE INDEX IF NOT EXISTS bodies_body ON bodies(body_sha256);
CREATE INDEX IF NOT EXISTS bodies_text ON bodies(text_sha256);
CREATE INDEX IF NOT EXISTS bodies_url ON bodies(url);
CREATE INDEX IF NOT EXISTS bodies_final ON bodies(final_url);
CREATE INDEX IF NOT EXISTS bodies_host ON bodies(host);
CREATE TABLE IF NOT EXISTS refs(
  sha256 TEXT, source TEXT, run TEXT, label TEXT, key TEXT, item TEXT, ts TEXT,
  PRIMARY KEY(sha256, source, run, label, key, item));
CREATE INDEX IF NOT EXISTS refs_run ON refs(run);
CREATE TABLE IF NOT EXISTS ref_stats(
  source TEXT, run TEXT, key TEXT, cited INTEGER, found INTEGER, PRIMARY KEY(source, run, key));
CREATE TABLE IF NOT EXISTS dirs(path TEXT PRIMARY KEY, mtime_ns INTEGER, scanned_at TEXT);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
"""


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def blob_path(sha: str, archive: Path = ARCHIVE_DIR) -> Path:
    """Percorso del blob nell'archivio (stessa regola di store_blob)."""
    return archive / "blobs" / "sha256" / sha[:2] / sha[2:4] / sha


def text_sha256(body: bytes) -> str:
    """sha256 del corpo letto come testo UTF-8 (errori sostituiti) e ricodificato: coincide con lo sha256 dei byte
    quando il corpo è UTF-8 valido."""
    return hashlib.sha256(body.decode("utf-8", "replace").encode("utf-8")).hexdigest()


# --- riconoscimento e lettura dei blob (funzioni pure) ----------------------------------------------------------

def sniff_media(body: bytes) -> str:
    if not body:
        return "empty"
    head = body[:512].lstrip()
    low = head[:256].lower()
    if body[:5] == b"%PDF-":
        return "pdf"
    if body[:4] == b"PK\x03\x04":
        return "zip"
    if body[:2] == b"\x1f\x8b":
        return "gzip"
    if low.startswith(b"<?xml") and b"<html" not in body[:2048].lower():
        return "xml"
    if low.startswith((b"<!doctype html", b"<html", b"<head", b"<body", b"<!--", b"<meta", b"<script", b"<div",
                       b"<title", b"<?xml")):
        return "html"
    if head[:1] in (b"{", b"["):
        return "json"
    if head[:1] == b"<":
        return "xml"
    sample = body[:2048]
    if b"\x00" in sample:
        return "binary"
    try:
        sample.decode("utf-8")
        return "text"
    except UnicodeDecodeError:
        return "binary" if sum(b < 9 or 13 < b < 32 for b in sample) > len(sample) // 20 else "text"


def classify(data: bytes) -> str:
    """Tipo del blob: curl_trace, http_dump, har o raw."""
    if TRACE_MARK in data[:400_000]:
        return "curl_trace"
    if data.startswith((b"# origine ", b"# curl")):
        return "http_dump"
    head = data[:4096].lstrip()
    if head[:1] == b"{" and b'"log"' in head[:200] and b'"entries"' in data[:2_000_000]:
        return "har"
    return "raw"


def _host_of(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def parse_curl_trace(data: bytes) -> dict:
    """Legge una traccia di checks.curl: richieste e redirect, status, UA, IP, codice ed errore di curl, corpo.

    Con HTTP/2 curl stampa l'URL completo («OPENED stream for …»); con HTTP/1.x l'URL si ricompone da porta, `Host:` e
    percorso; i redirect seguiti con -L sono annunciati da «Issue another request to this URL: '…'»."""
    i = data.find(TRACE_MARK)
    head = data[:i].decode("utf-8", "replace") if i >= 0 else data.decode("utf-8", "replace")
    body = data[i + len(TRACE_MARK):] if i >= 0 else b""
    requests: list[dict] = []
    statuses: list[int] = []
    content_type = ua = ip = error = resolved_host = ""
    port, tls, rc = None, False, None
    next_url = stream_url = ""
    for line in head.splitlines():
        if line.startswith("> "):
            m = re.match(r"> ([A-Z]+) (\S+) HTTP/[\d.]+", line)
            if m:
                requests.append({"method": m[1], "path": m[2], "host": "", "url": next_url or stream_url,
                                 "port": port, "tls": tls})
                next_url = stream_url = ""
            elif line.lower().startswith("> host:") and requests:
                requests[-1]["host"] = line.split(":", 1)[1].strip()
            elif line.lower().startswith("> user-agent:"):
                ua = line.split(":", 1)[1].strip()
        elif line.startswith("< "):
            m = re.match(r"< HTTP/[\d.]+ (\d{3})", line)
            if m:
                statuses.append(int(m[1]))
                content_type = ""
            elif line.lower().startswith("< content-type:"):
                content_type = line.split(":", 1)[1].strip()
        elif line.startswith("*"):
            s = line.lstrip("* ").strip()
            m = re.match(r"Connected to (\S+) \(([^)]*)\) port (\d+)", s)
            if m:
                ip, port, tls = m[2], int(m[3]), False
                continue
            if s.startswith(("SSL connection using", "TLSv1", "ALPN: server")) or "SSL certificate verify" in s:
                tls = True
            m = re.search(r"OPENED stream for (\S+)", s)
            if m:
                stream_url = m[1]
            m = re.match(r"Issue another request to this URL: '([^']*)'", s)
            if m:
                next_url = m[1]
            m = (re.match(r"Host (\S+?):\d+ was resolved", s) or re.match(r"Could not resolve host: (\S+)", s)
                 or re.match(r"SOCKS5 connect to (\S+?):\d+", s) or re.match(r"Failed to connect to (\S+) port", s))
            if m and not resolved_host:
                resolved_host = m[1].lower()
            m = re.match(r"Trying (\S+?):\d+\.\.\.", s)
            if m and not ip:
                ip = m[1].strip("[]")
        elif line.startswith("curl: ("):
            m = re.match(r"curl: \((\d+)\) (.*)", line)
            if m:
                rc, error = int(m[1]), m[2].strip()
    urls = []
    for r in requests:
        if r["url"]:
            urls.append(r["url"])
            continue
        host = r["host"] or resolved_host
        scheme = "https" if r["port"] == 443 or (r["port"] != 80 and r["tls"]) else "http"
        path = r["path"] if r["path"].startswith("/") else "/" + r["path"]
        urls.append(f"{scheme}://{host}{path}" if host else "")
    url = urls[0] if urls else ""
    final = urls[-1] if urls else ""
    return {"body": body, "url": url, "final_url": final, "host": _host_of(final) or _host_of(url) or resolved_host,
            "status": statuses[-1] if statuses else None, "statuses": statuses, "content_type": content_type,
            "user_agent": ua, "ip": ip, "curl_rc": rc, "error": error,
            "truncated": len(body) >= TRUNCATE_AT}


def parse_http_dump(data: bytes) -> dict:
    """Dump di probes.extended: `tentativo_http` (requests, «# origine …») o `tentativo_curl` («# curl …»).

    Il corpo si ricompone come nel codice che ha scritto il dump, così lo sha256 coincide con `sha256_corpo`
    quando il corpo originale era UTF-8 valido (requests decodifica il testo prima di archiviarlo)."""
    text = data.decode("utf-8", "replace")
    if text.startswith("# curl"):
        lines = text.split("\n", 3)
        url = lines[1][2:].strip() if len(lines) > 1 and lines[1].startswith("# ") else ""
        m = re.search(r"^# exit [^\n]*\n\n", text, re.M)
        out = text[m.end():] if m else ""
        tail = out.rsplit("@@CURL@@", 1)
        meta = tail[1].split() if len(tail) == 2 else []
        blocks = re.split(r"\r?\n\r?\n", tail[0])
        header_blocks = [b for b in blocks if re.match(r"HTTP/\S+ \d{3}", b)]
        body = "\n\n".join(b for b in blocks if b not in header_blocks)
        statuses = [int(b.split()[1]) for b in header_blocks]
        ct = ""
        if header_blocks:
            for ln in header_blocks[-1].splitlines()[1:]:
                if ln.lower().startswith("content-type:"):
                    ct = ln.split(":", 1)[1].strip()
        final = meta[1] if len(meta) > 1 else url
        status = int(meta[0]) if meta and meta[0].isdigit() and meta[0] != "000" else (statuses[-1] if statuses else None)
        return {"body": body.encode("utf-8") if body else b"", "url": url, "final_url": final,
                "host": _host_of(final) or _host_of(url), "status": status, "statuses": statuses, "content_type": ct,
                "user_agent": "curl (default)", "ip": "", "curl_rc": None, "error": "", "truncated": False}
    gets = list(re.finditer(r"^>>> GET (\S+)", text, re.M))
    errs = list(re.finditer(r"^!!! errore: [^\n]*", text, re.M))
    last = max([m.end() for m in gets + errs] or [0])
    j = text.find("\n\n", last)
    body = text[j + 2:] if j >= 0 else ""
    header = text[:j] if j >= 0 else text
    statuses = [int(s) for s in re.findall(r"^<<< \S*\s*(\d{3})\s*$", header, re.M)]
    ua = (re.search(r"^# User-Agent: ([^\n]*)", text, re.M) or [None, ""])[1]
    ct = ""
    if gets:
        seg = text[gets[-1].end():j if j >= 0 else len(text)]
        for ln in seg.splitlines():
            if ln.lower().startswith("content-type:"):
                ct = ln.split(":", 1)[1].strip()
    url = gets[0][1] if gets else ""
    final = gets[-1][1] if gets else ""
    return {"body": body.encode("utf-8") if body else b"", "url": url, "final_url": final,
            "host": _host_of(final) or _host_of(url), "status": statuses[-1] if statuses else None,
            "statuses": statuses, "content_type": ct, "user_agent": ua, "ip": "", "curl_rc": None,
            "error": errs[-1][0][len("!!! errore: "):] if errs else "", "truncated": False}


def parse_har(data: bytes) -> list[dict]:
    """HAR di Playwright: un corpo per voce con contenuto (testo o base64)."""
    try:
        har = json.loads(data.decode("utf-8", "replace"))
    except ValueError:
        return []
    out = []
    for e in (har.get("log") or {}).get("entries") or []:
        req, resp = e.get("request") or {}, e.get("response") or {}
        content = resp.get("content") or {}
        txt = content.get("text")
        if txt is None:
            body = b""
        elif content.get("encoding") == "base64":
            try:
                body = base64.b64decode(txt)
            except ValueError:
                body = b""
        else:
            body = txt.encode("utf-8")
        url = req.get("url") or ""
        ua = next((h.get("value", "") for h in req.get("headers") or [] if (h.get("name") or "").lower() == "user-agent"), "")
        out.append({"body": body, "url": url, "final_url": url, "host": _host_of(url), "status": resp.get("status"),
                    "statuses": [resp.get("status")] if resp.get("status") else [],
                    "content_type": content.get("mimeType") or "", "user_agent": ua,
                    "ip": e.get("serverIPAddress") or "", "curl_rc": None, "error": "", "truncated": False})
    return out


def parse_blob(data: bytes) -> tuple[str, str, list[dict]]:
    """(kind, media del corpo principale, corpi). Per `raw` il corpo è il blob stesso."""
    kind = classify(data)
    if kind == "curl_trace":
        parts = [parse_curl_trace(data)]
    elif kind == "http_dump":
        parts = [parse_http_dump(data)]
    elif kind == "har":
        parts = parse_har(data)
    else:
        parts = [{"body": data, "url": "", "final_url": "", "host": "", "status": None, "statuses": [],
                  "content_type": "", "user_agent": "", "ip": "", "curl_rc": None, "error": "", "truncated": False}]
    main = next((p["body"] for p in parts if p["body"]), b"")
    return kind, sniff_media(main), parts


# --- indice ---------------------------------------------------------------------------------------------------

def connect(db: Path = INDEX_DB, readonly: bool = False) -> sqlite3.Connection:
    """Indice in journal DELETE (non WAL): i lettori, anche come ubuntu, non creano -shm/-wal."""
    if readonly:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=60)
    else:
        db.parent.mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(db, timeout=60)
        c.execute("PRAGMA journal_mode=DELETE")
        c.executescript(SCHEMA)
    c.row_factory = sqlite3.Row
    return c


def _iso_mtime(st: os.stat_result) -> str:
    return datetime.fromtimestamp(st.st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def index_blob(conn: sqlite3.Connection, path: Path, st: os.stat_result | None = None) -> str:
    """Indicizza un file dell'archivio; restituisce il kind. Il nome del file deve essere lo sha256 del contenuto."""
    st = st or path.stat()
    sha = path.name
    data = path.read_bytes()
    real = hashlib.sha256(data).hexdigest()
    ok = int(real == sha)
    err = ""
    try:
        kind, media, parts = parse_blob(data)
    except Exception as e:  # noqa: BLE001 — un blob illeggibile si registra, non ferma l'indice
        kind, media, parts, err = "raw", sniff_media(data), [], f"{type(e).__name__}: {e}"[:300]
    conn.execute("DELETE FROM bodies WHERE blob_sha256 = ?", (sha,))
    rows = []
    for n, p in enumerate(parts):
        body = p["body"]
        bsha = real if kind == "raw" else (hashlib.sha256(body).hexdigest() if body else "")
        tsha = text_sha256(body) if body else ""
        rows.append((sha, n, bsha, "" if tsha == bsha else tsha, len(body), int(bool(p["truncated"])), p["url"], p["final_url"], p["host"],
                     p["status"], json.dumps(p["statuses"]), p["content_type"][:200], p["user_agent"][:300],
                     p["ip"], p["curl_rc"], p["error"][:300]))
    conn.executemany("INSERT OR REPLACE INTO bodies VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    conn.execute("INSERT OR REPLACE INTO blobs VALUES (?,?,?,?,?,?,?,?,?,?)",
                 (sha, kind, media, st.st_size, _iso_mtime(st), ok, len(rows), err, PARSER_VERSION, now_utc()))
    return kind


def _leaf_dirs(archive: Path):
    root = archive / "blobs" / "sha256"
    if not root.is_dir():
        return
    for top in sorted(os.listdir(root)):
        if not re.fullmatch(r"[0-9a-f]{2}", top) or not (root / top).is_dir():
            continue
        for leaf in sorted(os.listdir(root / top)):
            p = root / top / leaf
            if re.fullmatch(r"[0-9a-f]{2}", leaf) and p.is_dir():
                yield f"{top}/{leaf}", p


def build(db: Path = INDEX_DB, archive: Path = ARCHIVE_DIR, full: bool = False, reparse: bool = False,
          batch: int = 2000, log=None, sources=None, refs: bool = True, root: Path | None = None) -> dict:
    """Aggiorna l'indice. Incrementale per mtime: una cartella foglia (ab/cd) si rilegge solo se la sua mtime è
    cambiata dall'ultima lettura (store_blob vi crea i file con un rename, che aggiorna la mtime); dentro la cartella
    si leggono solo i nomi non ancora indicizzati (i blob non si sovrascrivono mai). `full` rilegge tutte le
    cartelle, `reparse` anche i blob già indicizzati (nuova versione del parser)."""
    conn = connect(db)
    known_dirs = dict(conn.execute("SELECT path, mtime_ns FROM dirs").fetchall())
    known = {r[0] for r in conn.execute("SELECT sha256 FROM blobs")}
    c = {"dirs_seen": 0, "dirs_scanned": 0, "blobs_new": 0, "blobs_skipped": 0, "partial_files": 0,
         "by_kind": {}, "started": now_utc()}
    pending = 0
    for rel, p in _leaf_dirs(archive):
        c["dirs_seen"] += 1
        mt = p.stat().st_mtime_ns          # prima di elencare: un file aggiunto dopo cambia la mtime
        if not full and known_dirs.get(rel) == mt:
            continue
        c["dirs_scanned"] += 1
        with os.scandir(p) as it:
            for f in it:
                if not _HEX64.fullmatch(f.name):
                    c["partial_files"] += f.name.endswith(".part")
                    continue
                if f.name in known and not reparse:
                    c["blobs_skipped"] += 1
                    continue
                if not f.is_file(follow_symlinks=False):
                    continue
                k = index_blob(conn, Path(f.path), f.stat())
                known.add(f.name)
                c["blobs_new"] += 1
                c["by_kind"][k] = c["by_kind"].get(k, 0) + 1
                pending += 1
        conn.execute("INSERT OR REPLACE INTO dirs VALUES (?,?,?)", (rel, mt, now_utc()))
        if pending >= batch:
            conn.commit()
            pending = 0
            if log:
                log(f"{now_utc()} {rel} nuovi={c['blobs_new']} cartelle={c['dirs_scanned']}/{c['dirs_seen']}")
    conn.commit()
    if refs:
        c["refs"] = collect_refs(conn, root=root or ROOT, sources=sources, log=log)
    c["finished"] = now_utc()
    for k, v in (("index_version", INDEX_VERSION), ("last_build", c["finished"]), ("archive", str(archive)),
                 ("last_build_counters", json.dumps(c, ensure_ascii=False))):
        conn.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (k, v))
    conn.commit()
    conn.close()
    return c


# --- riferimenti: chi cita uno sha256 (run, fonte) ----------------------------------------------------------------

@dataclass(frozen=True)
class RefSource:
    """Fonte di riferimenti. `sql` restituisce (run, label, item, ts, text): run NULL = nome del file senza
    estensione (senza il suffisso `.before-…` delle copie di sicurezza, che diventa la label); in `text` si cercano le
    coppie JSON «"…sha256…": "<64 hex>"». Per i file JSONL `sql` è vuoto e il run è il campo `label` o il nome.
    Con `run_from_dir` il run di riserva è il nome della cartella del file (giri in `runs/<run_id>/…`)."""
    name: str
    pattern: str
    sql: str = ""
    requires: tuple = ()
    run_from_dir: bool = False


AT_MAP_SQL = ("SELECT NULL, NULL, entity_id, ts, data FROM maps "
              "UNION ALL SELECT NULL, label, url, ts, data FROM remeasure_done")
REF_SOURCES = (
    RefSource("at_map", "lavoro/at-map/*.sqlite", AT_MAP_SQL, ("maps", "remeasure_done")),
    RefSource("at_map", "lavoro/at-map/*.sqlite", "SELECT NULL, NULL, entity_id, ts, data FROM maps", ("maps",)),
    RefSource("at_map_jsonl", "lavoro/at-map/*.jsonl"),
    RefSource("at_discovery", "lavoro/at-discovery/discovery.sqlite",
              "SELECT run, level, entity_id, ts, '{\"dom_sha256\": \"' || coalesce(dom_sha256,'') || '\", "
              "\"screenshot_sha256\": \"' || coalesce(screenshot_sha256,'') || '\"} ' || coalesce(detail,'') FROM attempts",
              ("attempts",)),
    RefSource("foia", "lavoro/foia/*.sqlite", "SELECT NULL, NULL, entity_id, ts, data FROM results", ("results",)),
    # giri della pipeline dell'accesso civico (W1-9): passi con trace_sha256 e body_sha256, run = cartella del giro
    RefSource("foia_runs", "lavoro/foia/runs/*/foia.sqlite", "SELECT NULL, NULL, entity_id, ts, data FROM results",
              ("results",), run_from_dir=True),
    RefSource("census", "lavoro/trasparenza/stato.sqlite",
              "SELECT run, tipo, cf, ts, '{\"grezzo_sha256\": \"' || coalesce(grezzo_sha256,'') || '\"} ' || "
              "coalesce(dati,'') FROM tentativi UNION ALL SELECT run, 'misure', cf, ts, dati FROM misure",
              ("tentativi", "misure")),
    RefSource("census_beta", "lavoro/beta/*.sqlite",
              "SELECT run, tipo, cf, ts, '{\"grezzo_sha256\": \"' || coalesce(grezzo_sha256,'') || '\"} ' || "
              "coalesce(dati,'') FROM tentativi", ("tentativi",)),
)


def _run_of(path: Path) -> tuple[str, str]:
    stem = path.name.rsplit(".", 1)[0]
    if ".before-" in stem:
        run, snap = stem.split(".before-", 1)
        return run, f"before-{snap}"
    return stem, ""


def _iter_source(src: RefSource, root: Path, done: set):
    """(file, run, label, item, ts, text) di una fonte; una fonte SQL vale per il primo schema compatibile."""
    for path in sorted(root.glob(src.pattern)):
        if not path.is_file() or path.stat().st_size == 0:
            continue
        run0, snap = _run_of(path)
        if src.run_from_dir:
            run0 = path.parent.name
        if not src.sql:
            with path.open(encoding="utf-8", errors="replace") as fh:
                for n, line in enumerate(fh, 1):
                    try:
                        o = json.loads(line)
                    except ValueError:
                        continue
                    yield (path, o.get("label") or run0, snap, o.get("entity_id") or str(n),
                           o.get("detected") or o.get("ts") or "", line)
            continue
        if (str(path), src.name) in done:
            continue
        try:
            con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=60)
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not set(src.requires) <= tables:
                con.close()
                continue
            done.add((str(path), src.name))
            for run, label, item, ts, text in con.execute(src.sql):
                yield path, run or run0, "/".join(x for x in (snap, label or "") if x), item or "", ts or "", text or ""
            con.close()
        except sqlite3.Error:
            continue


def collect_refs(conn: sqlite3.Connection, root: Path = ROOT, sources=None, log=None) -> dict:
    """Ricostruisce `refs` e `ref_stats` dai DB e file di misura. Si registrano solo i riferimenti a sha256 presenti
    nell'indice (come blob o come corpo); `ref_stats` conta citati e ritrovati per fonte, run e chiave."""
    found = {r[0] for r in conn.execute("SELECT sha256 FROM blobs")}
    found |= {r[0] for r in conn.execute("SELECT DISTINCT body_sha256 FROM bodies WHERE body_sha256 != ''")}
    found |= {r[0] for r in conn.execute("SELECT DISTINCT text_sha256 FROM bodies WHERE text_sha256 != ''")}
    conn.execute("DELETE FROM refs")
    conn.execute("DELETE FROM ref_stats")
    cited: dict[tuple, set] = {}
    done: set = set()
    n = 0
    for src in sources or REF_SOURCES:
        for path, run, label, item, ts, text in _iter_source(src, root, done):
            rows = []
            for key, sha in set(_SHA_KEY.findall(text)):
                cited.setdefault((src.name, run, key), set()).add(sha)
                if sha in found:
                    rows.append((sha, src.name, run, label, key, str(item), ts))
            if rows:
                conn.executemany("INSERT OR IGNORE INTO refs VALUES (?,?,?,?,?,?,?)", rows)
                n += len(rows)
        if log:
            log(f"{now_utc()} riferimenti {src.name}: {n}")
    conn.executemany("INSERT OR REPLACE INTO ref_stats VALUES (?,?,?,?,?)",
                     [(s, r, k, len(v), len(v & found)) for (s, r, k), v in cited.items()])
    conn.commit()
    return {"refs": conn.execute("SELECT count(*) FROM refs").fetchone()[0], "sources": len(cited)}


# --- interrogazioni ---------------------------------------------------------------------------------------------

def _sha_clause(col: str, sha: str) -> tuple[str, tuple]:
    sha = sha.strip().lower().rstrip("….")
    if _HEX64.fullmatch(sha):
        return f"{col} = ?", (sha,)
    if _HEX_PREFIX.fullmatch(sha):   # prefisso di almeno 8 cifre: intervallo sull'indice
        return f"{col} >= ? AND {col} < ?", (sha, sha + "g")
    raise ValueError(f"sha256 non valido: {sha!r}")


def _runs(conn: sqlite3.Connection, blob: str, body: str = "", text: str = "") -> list[dict]:
    """Run che citano questo blob o il corpo che contiene. `via` dice che cosa citano:
    - `blob`: proprio questo file dell'archivio (lo sha256 della traccia, o del blob grezzo che è il corpo stesso);
    - `body`: lo sha256 dei byte del corpo, che è lo stesso in tutte le tracce con quel corpo;
    - `text`: lo sha256 del testo UTF-8 del corpo (robots.txt di `map.fetch_robots`), idem.
    Finché le misure non registrano la traccia (W1-2), quasi tutti i legami sono `body`: valgono per il corpo, non per
    la singola traccia, che si sceglie con il ts della misura (`find_trace(…, at=ts)`)."""
    via = {body: "body", text: "text", blob: "blob"}   # in quest'ordine: per un blob grezzo blob == body → `blob`
    via.pop("", None)
    if not via:
        return []
    q = ",".join("?" * len(via))
    rows = [dict(r) for r in conn.execute(
        f"SELECT source, run, label, key, sha256, count(*) AS items, min(ts) AS first_ts, max(ts) AS last_ts FROM refs "
        f"WHERE sha256 IN ({q}) GROUP BY source, run, label, key, sha256 ORDER BY first_ts, source, run, label, key",
        list(via))]
    for r in rows:
        r["via"] = via[r.pop("sha256")]
    return rows


_DATE_ONLY = re.compile(r"\d{4}-?\d{2}-?\d{2}")


def at_window(at: str | date | datetime) -> tuple[float, float, str]:
    """Istante della misura come intervallo UTC (inizio, fine in epoch, precisione), per `find_trace(at=…)`.
    - ISO 8601 completo (`2026-11-18T15:01:32Z`, con spazio al posto di `T`, con frazioni di secondo): un istante;
      lo scostamento (`+01:00`) si converte in UTC, un ts senza scostamento è già UTC (come i ts delle misure);
    - data sola (`2026-11-18`, come `measured_on` di run.json, che è la data UTC): l'intero giorno UTC, dalle 00:00:00
      alle 23:59:59, con precisione `day`.
    Un valore non riconosciuto solleva ValueError."""
    if isinstance(at, datetime):
        dt = at
    elif isinstance(at, date):
        dt, s = None, at.isoformat()
    else:
        s = (at or "").strip()
        if _DATE_ONLY.fullmatch(s):
            dt = None
        else:
            try:
                dt = datetime.fromisoformat(s)
            except ValueError:
                raise ValueError(f"ts della misura non valido: {at!r} (atteso ISO 8601, es. 2026-11-18T15:01:32Z "
                                 "o la data 2026-11-18)") from None
    if dt is None:
        try:
            d = date.fromisoformat(s)
        except ValueError:
            raise ValueError(f"data della misura non valida: {at!r}") from None
        t0 = datetime.combine(d, time(0, 0), timezone.utc).timestamp()
        return t0, t0 + 86399, "day"
    dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    t = float(int(dt.timestamp()))   # le mtime dell'indice sono al secondo
    return t, t, "second"


def _epoch(ts: str) -> float:
    """Epoch di una mtime dell'indice (`%Y-%m-%dT%H:%M:%SZ`, UTC)."""
    return datetime.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()


def find_trace(body_sha: str, db: Path = INDEX_DB, conn: sqlite3.Connection | None = None,
               with_runs: bool = True, at: str | date | datetime | None = None) -> list[dict]:
    """Blob che contengono il corpo con questo sha256 (anche un prefisso di ≥ 8 cifre): prima le corrispondenze sui
    byte, poi quelle sul testo (`matched_on`); le tracce prima dei blob grezzi e, a parità, il più vecchio prima.

    Lo stesso corpo (es. un robots.txt invariato) compare in molte tracce, e senza `at` la traccia di una misura non
    è necessariamente la prima. Con `at` (ts della misura: per la mappa AT il `ts` della riga, non `measured_on` di
    run.json; vedi `at_window`) l'ordine è per distanza fra la mtime del blob (momento della scrittura, cioè della
    richiesta) e la misura: ogni voce porta `seconds_from_at` (0 dentro l'intervallo, negativo se prima, positivo se
    dopo) e `at_precision` (`second`, o `day` con la sola data: allora tutte le tracce del giorno sono a 0 e restano
    in ordine di mtime).
    Ogni voce: trace_sha256, kind, url, final_url, status, mtime, truncated, user_agent, ip e, con `with_runs`, i run
    che citano il blob o il corpo, con `via` (`blob`, `body`, `text`: vedi `_runs`)."""
    window = at_window(at) if at else None   # prima di aprire l'indice: un ts sbagliato è ValueError; vuoto = senza
    own = conn is None
    conn = conn or connect(db, readonly=True)
    try:
        w1, a1 = _sha_clause("b.body_sha256", body_sha)
        w2, a2 = _sha_clause("b.text_sha256", body_sha)
        rows = [dict(r) for r in conn.execute(
            "SELECT b.body_sha256, b.text_sha256, b.blob_sha256 AS trace_sha256, b.part, k.kind, k.media, k.mtime, "
            "k.integrity_ok, b.url, b.final_url, b.host, b.status, b.content_type, b.user_agent, b.ip, b.curl_rc, "
            f"b.error, b.body_len, b.truncated, CASE WHEN {w1} THEN 'bytes' ELSE 'text' END AS matched_on "
            f"FROM bodies b JOIN blobs k ON k.sha256 = b.blob_sha256 WHERE ({w1}) OR ({w2})", a1 + a1 + a2)]
        if window:
            start, end, precision = window
            for r in rows:
                if not r["mtime"]:
                    r["seconds_from_at"] = None
                else:
                    t = _epoch(r["mtime"])
                    r["seconds_from_at"] = round(t - start) if t < start else round(t - end) if t > end else 0
                r["at_precision"] = precision
            rows.sort(key=lambda r: (r["matched_on"] != "bytes",
                                     1e12 if r["seconds_from_at"] is None else abs(r["seconds_from_at"]),
                                     KIND_RANK.get(r["kind"], 9), r["mtime"] or "", r["trace_sha256"]))
        else:
            rows.sort(key=lambda r: (r["matched_on"] != "bytes", KIND_RANK.get(r["kind"], 9), r["mtime"] or "",
                                     r["trace_sha256"]))
        if with_runs:
            for r in rows:
                r["runs"] = _runs(conn, r["trace_sha256"], r["body_sha256"], r["text_sha256"])
        return rows
    finally:
        if own:
            conn.close()


def find_by_url(url: str, db: Path = INDEX_DB, conn: sqlite3.Connection | None = None) -> list[dict]:
    """Blob in cui l'URL è stato richiesto o raggiunto (URL esatto), dal più vecchio."""
    own = conn is None
    conn = conn or connect(db, readonly=True)
    try:
        return [dict(r) for r in conn.execute(
            "SELECT b.blob_sha256 AS trace_sha256, b.part, b.body_sha256, k.kind, k.mtime, b.url, b.final_url, "
            "b.status, b.body_len, b.truncated FROM bodies b JOIN blobs k ON k.sha256 = b.blob_sha256 "
            "WHERE b.url = ? OR b.final_url = ? ORDER BY k.mtime, b.blob_sha256", (url, url))]
    finally:
        if own:
            conn.close()


def load_body(body_sha: str, db: Path = INDEX_DB, archive: Path = ARCHIVE_DIR,
              conn: sqlite3.Connection | None = None) -> bytes | None:
    """Byte del corpo con questo sha256 (64 cifre), ricavati dall'archivio e verificati; None se non c'è un corpo
    completo (assente o troncato) — per il replay offline."""
    if not _HEX64.fullmatch(body_sha or ""):
        raise ValueError("serve lo sha256 completo")
    for r in find_trace(body_sha, db=db, conn=conn, with_runs=False):
        if r["truncated"]:
            continue
        p = blob_path(r["trace_sha256"], archive)
        if not p.exists():
            continue
        data = p.read_bytes()
        if r["kind"] == "raw":
            body = data
        else:
            _, _, parts = parse_blob(data)
            body = parts[r["part"]]["body"] if r["part"] < len(parts) else b""
        if r["matched_on"] == "text":
            body = body.decode("utf-8", "replace").encode("utf-8")
        if hashlib.sha256(body).hexdigest() == body_sha:
            return body
    return None


def blob_info(sha: str, db: Path = INDEX_DB, conn: sqlite3.Connection | None = None) -> dict | None:
    """Record di un blob (per sha256 della traccia), con i corpi che contiene e i run che lo citano."""
    own = conn is None
    conn = conn or connect(db, readonly=True)
    try:
        where, args = _sha_clause("sha256", sha)
        r = conn.execute(f"SELECT * FROM blobs WHERE {where} LIMIT 1", args).fetchone()
        if not r:
            return None
        out = dict(r)
        out["bodies"] = [dict(x) for x in conn.execute("SELECT * FROM bodies WHERE blob_sha256 = ? ORDER BY part",
                                                       (out["sha256"],))]
        runs: dict[tuple, dict] = {}
        for b in out["bodies"] or [{"body_sha256": "", "text_sha256": ""}]:
            for r in _runs(conn, out["sha256"], b["body_sha256"], b["text_sha256"]):
                runs.setdefault((r["source"], r["run"], r["label"], r["key"], r["via"]), r)
        out["runs"] = sorted(runs.values(), key=lambda r: (r["first_ts"] or "", r["source"], r["run"], r["label"],
                                                           r["key"]))
        return out
    finally:
        if own:
            conn.close()


# --- statistiche ------------------------------------------------------------------------------------------------

def archive_files(archive: Path = ARCHIVE_DIR) -> dict[str, Path]:
    """Blob presenti ora nell'archivio (nome → percorso), esclusi i file temporanei `.part`."""
    out = {}
    for _, p in _leaf_dirs(archive):
        for x in os.listdir(p):
            if _HEX64.fullmatch(x):
                out[x] = p / x
    return out


def run_json_coverage(run_json: Path, conn: sqlite3.Connection, keys=("page_sha256", "robots_sha256")) -> dict:
    """Quota degli sha256 di run.json (risorse AT) che si ritrovano nell'archivio: come corpo di una traccia,
    solo come blob grezzo, o per niente. Conta sia le occorrenze (risorse) sia i valori distinti."""
    data = json.loads(Path(run_json).read_text(encoding="utf-8"))
    vals: dict[str, list[str]] = {k: [] for k in keys}

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in vals and isinstance(v, str):
                    vals[k].append(v)
                else:
                    walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    walk(data)
    out = {"run_json": str(run_json), "run_id": data.get("run_id"), "generated": data.get("generated")}
    via_text = {k: 0 for k in keys}
    for k, lst in vals.items():
        nonempty = [v for v in lst if v]
        distinct = sorted(set(nonempty))
        status = {}
        for v in distinct:
            kinds = {r[0] for r in conn.execute(
                "SELECT k.kind FROM bodies b JOIN blobs k ON k.sha256 = b.blob_sha256 "
                "WHERE b.body_sha256 = ? OR b.text_sha256 = ?", (v, v))}
            via_text[k] += bool(kinds) and not conn.execute(
                "SELECT 1 FROM bodies WHERE body_sha256 = ? LIMIT 1", (v,)).fetchone()
            status[v] = ("trace" if kinds & {"curl_trace", "http_dump", "har"} else "raw_only" if kinds else "missing")
        def share(pop):
            n = len(pop)
            c = {s: sum(1 for v in pop if status[v] == s) for s in ("trace", "raw_only", "missing")}
            return {"n": n, **c, "found_pct": round(100 * (c["trace"] + c["raw_only"]) / n, 2) if n else None,
                    "trace_pct": round(100 * c["trace"] / n, 2) if n else None}
        out[k] = {"occurrences": len(lst), "empty": len(lst) - len(nonempty),
                  "rows": share(nonempty), "distinct": share(distinct), "distinct_matched_on_text": via_text[k],
                  "missing_values": [v for v in distinct if status[v] == "missing"]}
    return out


def stats(db: Path = INDEX_DB, archive: Path | None = ARCHIVE_DIR, run_json: Path | None = None) -> dict:
    conn = connect(db, readonly=True)
    try:
        q = lambda s, *a: conn.execute(s, a).fetchall()  # noqa: E731
        meta = {r["key"]: r["value"] for r in q("SELECT key, value FROM meta")}
        out = {"index_version": meta.get("index_version"), "last_build": meta.get("last_build"), "db": str(db)}
        out["blobs"] = q("SELECT count(*) FROM blobs")[0][0]
        out["bytes"] = q("SELECT coalesce(sum(size),0) FROM blobs")[0][0]
        out["by_kind"] = {r[0]: r[1] for r in q("SELECT kind, count(*) FROM blobs GROUP BY 1 ORDER BY 2 DESC")}
        out["raw_media"] = {r[0]: r[1] for r in q("SELECT media, count(*) FROM blobs WHERE kind='raw' GROUP BY 1 ORDER BY 2 DESC")}
        out["integrity_failures"] = q("SELECT count(*) FROM blobs WHERE integrity_ok = 0")[0][0]
        out["parse_errors"] = q("SELECT count(*) FROM blobs WHERE error != ''")[0][0]
        out["bodies"] = {
            "rows": q("SELECT count(*) FROM bodies")[0][0],
            "with_body": q("SELECT count(*) FROM bodies WHERE body_sha256 != ''")[0][0],
            "distinct_body_sha256": q("SELECT count(DISTINCT body_sha256) FROM bodies WHERE body_sha256 != ''")[0][0],
            "truncated": q("SELECT count(*) FROM bodies WHERE truncated = 1")[0][0],
            "traces_without_body": q("SELECT count(*) FROM bodies b JOIN blobs k ON k.sha256=b.blob_sha256 "
                                     "WHERE k.kind='curl_trace' AND b.body_sha256=''")[0][0],
            "traces_without_url": q("SELECT count(*) FROM bodies b JOIN blobs k ON k.sha256=b.blob_sha256 "
                                    "WHERE k.kind='curl_trace' AND b.url=''")[0][0],
        }
        out["refs"] = q("SELECT count(*) FROM refs")[0][0]
        out["ref_stats"] = [dict(r) for r in q(
            "SELECT source, run, sum(cited) AS cited, sum(found) AS found FROM ref_stats GROUP BY source, run "
            "ORDER BY source, run")]
        out["dirs_indexed"] = q("SELECT count(*) FROM dirs")[0][0]
        if archive is not None:
            present = archive_files(archive)
            indexed = {r[0] for r in q("SELECT sha256 FROM blobs")}
            missing = [present[n] for n in present.keys() - indexed]
            started = json.loads(meta.get("last_build_counters") or "{}").get("started", "")
            out["archive_files"] = len(present)
            out["indexed_pct"] = round(100 * (len(present) - len(missing)) / len(present), 3) if present else None
            out["not_indexed"] = len(missing)
            # i blob scritti dopo l'avvio dell'ultimo aggiornamento entrano al prossimo: quelli più vecchi devono essere 0
            out["not_indexed_older_than_last_build"] = sum(
                1 for m in missing if _iso_mtime(m.stat()) < started) if started else len(missing)
            out["last_build_started"] = started
            out["indexed_not_in_archive"] = len(indexed - present.keys())
        if run_json:
            out["run_json_coverage"] = run_json_coverage(run_json, conn)
        return out
    finally:
        conn.close()
