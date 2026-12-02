"""Scrittura di file WARC 1.1 compressi (un membro gzip per record), senza dipendenze esterne (W1-6, pvl-L2-0.1).

Serve come prova di C6 (SPECIFICA §3.1: «documenti scaricabili; sha256 e WARC»): ogni pagina PVL letta al livello 2 e
ogni documento scaricato finiscono in un file `.warc.gz` che si rigioca con gli strumenti standard (warcio,
ReplayWeb.page) e si verifica col digest di ogni record.

Tipi di record usati:
- `warcinfo`: uno all'inizio di ogni file (software, versione del metodo, run);
- `resource`: il contenuto così come curl lo ha consegnato (il corpo decompresso con `--compressed`, quindi non la
  risposta HTTP grezza: per questo non è un record `response`), con `Content-Type` del server, digest sha256 del
  blocco e del contenuto, IP del server;
- `metadata`: JSON con URL chiesto, URL finale, status, intestazioni, sha256 della traccia di curl nell'archivio e
  sha256 del corpo; rimanda al record `resource` con `WARC-Refers-To` (o sta da solo se il corpo non c'è).

Ogni record è un membro gzip a sé: un file si può allungare (ripresa del lavoro) e un record si estrae da solo con
l'offset e la lunghezza registrati negli esiti (`read_record`). La scrittura è serializzata da un lock (più fili).
I documenti scaricati si scrivono in streaming dal file su disco (`resource_file`), senza tenerli in memoria.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

WARC_VERSION = "WARC/1.1"
CHUNK = 1 << 20


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def record_id() -> str:
    return f"<urn:uuid:{uuid.uuid4()}>"


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _header(warc_type: str, length: int, block_digest: str, *, target_uri: str = "", content_type: str = "",
            date: str = "", rid: str = "", extra: dict | None = None) -> tuple[str, bytes]:
    """(WARC-Record-ID, intestazione del record) per un blocco di `length` byte con digest `block_digest`."""
    rid = rid or record_id()
    fields = [("WARC-Type", warc_type), ("WARC-Record-ID", rid), ("WARC-Date", date or _now())]
    if target_uri:
        fields.append(("WARC-Target-URI", target_uri))
    for k, v in (extra or {}).items():
        if v not in (None, ""):
            fields.append((k, str(v)))
    if content_type:
        fields.append(("Content-Type", content_type))
    fields.append(("WARC-Block-Digest", block_digest))
    if warc_type in ("resource", "response"):
        fields.append(("WARC-Payload-Digest", block_digest))
    fields.append(("Content-Length", str(length)))
    return rid, (WARC_VERSION + "\r\n" + "".join(f"{k}: {_clean(v)}\r\n" for k, v in fields) + "\r\n").encode("utf-8")


def build_record(warc_type: str, block: bytes, **kw) -> tuple[str, bytes]:
    """(WARC-Record-ID, record non compresso). `extra`: campi WARC aggiuntivi (nome → valore)."""
    rid, head = _header(warc_type, len(block), digest(block), **kw)
    return rid, head + block + b"\r\n\r\n"


def _clean(v: str) -> str:
    """I valori dei campi WARC stanno su una riga."""
    return " ".join(str(v).split())


class WarcWriter:
    """Accoda record a un file `.warc.gz`. Il primo record di un file nuovo è `warcinfo`."""

    def __init__(self, path: Path, info: dict):
        self.path = Path(path)
        self.info = info
        self._lock = threading.Lock()
        self.warcinfo_id = ""

    def _ensure_info(self, fh) -> None:
        if self.warcinfo_id:
            return
        if self.path.exists() and self.path.stat().st_size > 0:
            self.warcinfo_id = _first_record_id(self.path)
            if self.warcinfo_id:
                return
        block = "".join(f"{k}: {_clean(v)}\r\n" for k, v in self.info.items()).encode("utf-8")
        rid, raw = build_record("warcinfo", block, content_type="application/warc-fields",
                                extra={"WARC-Filename": self.path.name})
        fh.write(gzip.compress(raw))
        self.warcinfo_id = rid

    def write(self, warc_type: str, block: bytes, **kw) -> dict:
        """Scrive un record; ritorna {file, offset, length, record_id} per ritrovarlo."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with open(self.path, "ab") as fh:
                self._ensure_info(fh)
                extra = dict(kw.pop("extra", None) or {})
                extra.setdefault("WARC-Warcinfo-ID", self.warcinfo_id)
                rid, raw = build_record(warc_type, block, extra=extra, **kw)
                member = gzip.compress(raw)
                fh.seek(0, os.SEEK_END)
                offset = fh.tell()
                fh.write(member)
                fh.flush()
        return {"file": self.path.name, "offset": offset, "length": len(member), "record_id": rid}

    def write_file(self, warc_type: str, src: Path, **kw) -> dict:
        """Come `write`, ma il blocco è il file `src`, letto a pezzi di 1 MB due volte (digest, poi copia nel membro
        gzip): in memoria non c'è mai il documento intero (W1-6, dopo l'OOM del 2/12)."""
        src = Path(src)
        h, n = hashlib.sha256(), 0
        with open(src, "rb") as f:
            while b := f.read(CHUNK):
                h.update(b)
                n += len(b)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with open(self.path, "ab") as fh:
                self._ensure_info(fh)
                extra = dict(kw.pop("extra", None) or {})
                extra.setdefault("WARC-Warcinfo-ID", self.warcinfo_id)
                rid, head = _header(warc_type, n, "sha256:" + h.hexdigest(), extra=extra, **kw)
                fh.seek(0, os.SEEK_END)
                offset = fh.tell()
                with gzip.GzipFile(fileobj=fh, mode="wb") as gz, open(src, "rb") as f:
                    gz.write(head)
                    while b := f.read(CHUNK):
                        gz.write(b)
                    gz.write(b"\r\n\r\n")
                fh.flush()
                length = fh.tell() - offset
        return {"file": self.path.name, "offset": offset, "length": length, "record_id": rid}

    def resource_file(self, uri: str, src: Path, content_type: str, ip: str = "", date: str = "") -> dict:
        return self.write_file("resource", src, target_uri=uri, content_type=content_type or "application/octet-stream",
                               date=date, extra={"WARC-IP-Address": ip})

    def resource(self, uri: str, body: bytes, content_type: str, ip: str = "", date: str = "") -> dict:
        return self.write("resource", body, target_uri=uri, content_type=content_type or "application/octet-stream",
                          date=date, extra={"WARC-IP-Address": ip})

    def metadata(self, uri: str, meta: dict, refers_to: str = "", date: str = "") -> dict:
        body = json.dumps(meta, ensure_ascii=False, sort_keys=True).encode("utf-8")
        return self.write("metadata", body, target_uri=uri, content_type="application/json", date=date,
                          extra={"WARC-Refers-To": refers_to})


def _first_record_id(path: Path) -> str:
    try:
        with gzip.open(path, "rb") as fh:
            head = fh.read(4096).split(b"\r\n\r\n", 1)[0].decode("utf-8", "replace")
    except (OSError, EOFError):
        return ""
    for line in head.split("\r\n"):
        if line.lower().startswith("warc-record-id:"):
            return line.split(":", 1)[1].strip()
    return ""


def read_record(path: Path, offset: int, length: int) -> tuple[dict, bytes]:
    """(campi WARC, blocco) del record che inizia a `offset` (membro gzip di `length` byte)."""
    with open(path, "rb") as fh:
        fh.seek(offset)
        raw = gzip.decompress(fh.read(length))
    head, _, rest = raw.partition(b"\r\n\r\n")
    lines = head.decode("utf-8").split("\r\n")
    fields = {k.strip(): v.strip() for k, _, v in (x.partition(":") for x in lines[1:])}
    n = int(fields.get("Content-Length", "0"))
    return fields, rest[:n]


def iter_records(path: Path):
    """(campi, blocco) di ogni record del file, in ordine (per le verifiche e i test). Legge in streaming: in memoria
    c'è un record alla volta."""
    with gzip.open(path, "rb") as buf:
        while True:
            line = buf.readline()
            if not line:
                return
            if not line.strip():
                continue
            head = [line.decode("utf-8").rstrip("\r\n")]
            while True:
                x = buf.readline()
                if x in (b"\r\n", b"\n", b""):
                    break
                head.append(x.decode("utf-8").rstrip("\r\n"))
            fields = {k.strip(): v.strip() for k, _, v in (h.partition(":") for h in head[1:])}
            block = buf.read(int(fields.get("Content-Length", "0")))
            buf.read(4)
            yield fields, block
