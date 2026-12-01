"""Archivia una pagina di norma (Normattiva, ANAC…) in `normativa/prove/` con sha256 e provenienza.

Serve a rendere [V] una fonte citata nelle schede normative: il testo letto da noi deve stare nel repository,
con l'URL, la data e lo sha256 (SPECIFICA §0-bis, normativa/PVL.md). Una richiesta per file, con il Pacer
condiviso (≥ 5 s per IP fra tutti i processi del progetto) e lo User-Agent dichiarato del progetto. Da lanciare
come mxmap.it (il Pacer scrive in `lavoro/pacing/pacing.sqlite`).

    .venv/bin/python tools/norms/archive_norm.py <url> <dest relativa a normativa/prove/> [--expect "testo"]

Scrive il file, aggiorna `SHA256SUMS` della cartella di destinazione (formato `sha256sum -b`) e aggiunge una riga a
`normativa/prove/sources.csv` (file, url, retrieved_at, sha256, user_agent). Se `--expect` è dato e il testo non c'è
(per esempio una pagina d'errore), il file non si salva e il comando esce con 2.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core.common import UA_BOT  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402

PROVE = ROOT / "normativa" / "prove"
SOURCES = PROVE / "sources.csv"
SOURCES_FIELDS = ["file", "url", "retrieved_at", "sha256", "user_agent"]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def update_sums(folder: Path, name: str, digest: str) -> None:
    """Aggiunge o sostituisce la riga di `name` in `folder/SHA256SUMS`, senza toccare le altre."""
    sums = folder / "SHA256SUMS"
    lines = sums.read_text(encoding="utf-8").splitlines() if sums.exists() else []
    out, seen = [], False
    for ln in lines:
        parts = ln.split(maxsplit=1)
        if len(parts) == 2 and parts[1].lstrip("*") == name:
            out.append(f"{digest} *{name}")
            seen = True
        elif ln.strip():
            out.append(ln)
    if not seen:
        out.append(f"{digest} *{name}")
    sums.write_text("\n".join(out) + "\n", encoding="utf-8")


def add_source(rel: str, url: str, when: str, digest: str, ua: str) -> None:
    new = not SOURCES.exists()
    with SOURCES.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SOURCES_FIELDS)
        if new:
            w.writeheader()
        w.writerow({"file": rel, "url": url, "retrieved_at": when, "sha256": digest, "user_agent": ua})


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("url")
    ap.add_argument("dest", help="percorso relativo a normativa/prove/ (es. dlgs36-art32.html, foia/x.pdf)")
    ap.add_argument("--expect", default="", help="testo che la pagina deve contenere (controllo anti-errore)")
    a = ap.parse_args(argv)

    dest = (PROVE / a.dest).resolve()
    if PROVE.resolve() not in dest.parents:
        ap.error("la destinazione deve stare sotto normativa/prove/")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    host = a.url.split("/")[2]
    with Pacer()(host):
        p = subprocess.run(["curl", "-sS", "-L", "--max-time", "60", "-A", UA_BOT, "-o", str(tmp),
                            "-w", "%{http_code}", a.url], capture_output=True, text=True)
        when = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # fine dello scaricamento
    code = p.stdout.strip()
    if p.returncode != 0 or code != "200":
        tmp.unlink(missing_ok=True)
        print(f"errore: curl rc={p.returncode} http={code} {p.stderr.strip()}", file=sys.stderr)
        return 1
    if a.expect:
        text = tmp.read_bytes().decode("utf-8", errors="replace")
        if a.expect not in text:
            tmp.unlink(missing_ok=True)
            print(f"errore: «{a.expect}» assente nella risposta (pagina d'errore?)", file=sys.stderr)
            return 2
    tmp.replace(dest)
    digest = sha256_file(dest)
    update_sums(dest.parent, dest.name, digest)
    add_source(str(dest.relative_to(PROVE)), a.url, when, digest, UA_BOT)
    print(f"{digest}  {dest.relative_to(ROOT)}  ({dest.stat().st_size} byte, {when})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
