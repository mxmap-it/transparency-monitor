"""Verifica e ricompone un run pubblicato in `data/runs/<run_id>/` (o in una sua copia).

Uso:
    python tools/release/import_run.py verify  <cartella del run>
    python tools/release/import_run.py join    <cartella del run> --table <tabella> --out <file>
    python tools/release/import_run.py sqlite  <cartella del run> --out <file.sqlite> [--table <tabella> ...]

- `verify` controlla, per ogni file del `manifest.json`, la dimensione e lo sha256, e che non ci siano file in più.
- `join` ricompone una tabella divisa in parti (`<nome>-part001.csv.gz`, ...) in un solo file dello stesso formato:
  CSV con una sola intestazione, JSONL concatenato, parquet unito. La compressione segue l'estensione di `--out`.
- `sqlite` carica le tabelle CSV/JSONL in un database SQLite (tutte, se non si passa `--table`), una tabella per
  nome, tutte le colonne come testo. Il parquet si legge meglio con DuckDB:
  `SELECT * FROM read_parquet('cig_level0-part*.parquet')`.

Solo libreria standard, salvo il parquet (DuckDB o pyarrow). Decisione di Fabio, D14, 7/12/2026: i file grandi si
dividono sotto i 50 MB e stanno in git, senza allegati di release.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import sqlite3
import sys
from pathlib import Path

csv.field_size_limit(sys.maxsize)
PART_RE = re.compile(r"^(?P<stem>.+)-part(?P<n>\d{3})\.(?P<ext>.+)$")


def load_manifest(run_dir: Path) -> dict:
    return json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))


def sha256_of(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(run_dir: Path) -> list[str]:
    """Errori trovati (lista vuota = run integro)."""
    m = load_manifest(run_dir)
    errors = []
    for name, f in m["files"].items():
        p = run_dir / name
        if not p.exists():
            errors.append(f"manca {name}")
            continue
        if p.stat().st_size != f["bytes"]:
            errors.append(f"{name}: {p.stat().st_size} byte, il manifest dice {f['bytes']}")
        elif sha256_of(p) != f["sha256"]:
            errors.append(f"{name}: sha256 diverso dal manifest")
    extra = sorted(p.name for p in run_dir.iterdir()
                   if p.is_file() and p.name not in m["files"] and p.name != "manifest.json")
    errors += [f"file non nel manifest: {n}" for n in extra]
    return errors


def tables(run_dir: Path) -> dict[str, list[str]]:
    """{tabella: [file nell'ordine]}: parti in ordine numerico, oppure il file unico."""
    m = load_manifest(run_dir)
    out: dict[str, list[tuple[int, str]]] = {}
    for name, f in m["files"].items():
        t = f.get("table")
        if not t:
            continue
        mm = PART_RE.match(name)
        out.setdefault(t, []).append((int(mm["n"]) if mm else 0, name))
    return {t: [n for _, n in sorted(v)] for t, v in out.items()}


def _open_text(p: Path, mode: str = "rt"):
    if p.name.endswith(".gz"):
        return gzip.open(p, mode, encoding="utf-8", newline="")
    return open(p, mode, encoding="utf-8", newline="")


def iter_rows(run_dir: Path, files: list[str]):
    """CSV: (header, righe) con l'intestazione controllata uguale in ogni parte. JSONL: (None, dict)."""
    if ".jsonl" in files[0]:
        def gen():
            for name in files:
                with _open_text(run_dir / name) as f:
                    for line in f:
                        if line.strip():
                            yield json.loads(line)
        return None, gen()
    with _open_text(run_dir / files[0]) as f:
        header = next(csv.reader(f))

    def gen():
        for name in files:
            with _open_text(run_dir / name) as f:
                r = csv.reader(f)
                h = next(r)
                if h != header:
                    raise ValueError(f"{name}: intestazione diversa dalla prima parte")
                yield from r
    return header, gen()


def join(run_dir: Path, table: str, out: Path) -> int:
    files = tables(run_dir)[table]
    if files[0].endswith(".parquet"):
        import duckdb
        glob = [str(run_dir / f) for f in files]
        con = duckdb.connect()
        con.execute("SET threads TO 1")
        con.execute(f"COPY (SELECT * FROM read_parquet({glob!r})) TO '{out}' (FORMAT parquet, COMPRESSION zstd)")
        return con.execute(f"SELECT count(*) FROM read_parquet('{out}')").fetchone()[0]
    header, rows = iter_rows(run_dir, files)
    n = 0
    raw = open(out, "wb")
    fh = gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) if out.name.endswith(".gz") else raw
    with io.TextIOWrapper(fh, encoding="utf-8", newline="") as t:
        if header is None:
            for o in rows:
                t.write(json.dumps(o, ensure_ascii=False, separators=(",", ":")) + "\n")
                n += 1
        else:
            w = csv.writer(t, lineterminator="\n")
            w.writerow(header)
            for row in rows:
                w.writerow(row)
                n += 1
    if fh is not raw:
        raw.close()
    return n


def to_sqlite(run_dir: Path, out: Path, only: list[str] | None = None) -> dict[str, int]:
    con = sqlite3.connect(out)
    counts = {}
    for table, files in tables(run_dir).items():
        if (only and table not in only) or files[0].endswith(".parquet"):
            continue
        header, rows = iter_rows(run_dir, files)
        con.execute(f'DROP TABLE IF EXISTS "{table}"')
        if header is None:
            con.execute(f'CREATE TABLE "{table}" (record TEXT)')
            rows = ([json.dumps(o, ensure_ascii=False)] for o in rows)
            ph = "?"
        else:
            con.execute(f'CREATE TABLE "{table}" ({", ".join(chr(34) + h + chr(34) + " TEXT" for h in header)})')
            ph = ", ".join("?" * len(header))
        cur = con.executemany(f'INSERT INTO "{table}" VALUES ({ph})', rows)
        counts[table] = con.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
        del cur
    con.commit()
    con.close()
    return counts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify")
    v.add_argument("run_dir")
    j = sub.add_parser("join")
    j.add_argument("run_dir")
    j.add_argument("--table", required=True)
    j.add_argument("--out", required=True)
    s = sub.add_parser("sqlite")
    s.add_argument("run_dir")
    s.add_argument("--out", required=True)
    s.add_argument("--table", action="append")
    a = ap.parse_args(argv)
    run_dir = Path(a.run_dir)
    if a.cmd == "verify":
        errors = verify(run_dir)
        for e in errors:
            print(e)
        print("ok" if not errors else f"{len(errors)} errori")
        return 1 if errors else 0
    if a.cmd == "join":
        expected = sum(load_manifest(run_dir)["files"][f].get("rows", 0) for f in tables(run_dir)[a.table])
        n = join(run_dir, a.table, Path(a.out))
        print(f"{a.table}: {n} righe in {a.out} (manifest: {expected})")
        return 0 if n == expected else 1
    available = tables(run_dir)
    unknown = sorted(set(a.table or []) - set(available))
    if unknown:
        print(f"tabelle non nel manifest: {', '.join(unknown)}; disponibili: {', '.join(sorted(available))}",
              file=sys.stderr)
        return 2
    for t in a.table or []:
        if available[t][0].endswith(".parquet"):
            print(f"{t}: parquet, non caricata; con DuckDB: SELECT * FROM read_parquet('{t}-part*.parquet')",
                  file=sys.stderr)
    counts = to_sqlite(run_dir, Path(a.out), a.table)
    files = load_manifest(run_dir)["files"]
    wrong = 0
    for t, n in counts.items():
        rows = [files[f].get("rows") for f in available[t]]
        expected = sum(rows) if all(r is not None for r in rows) else None
        print(f"{t}: {n} righe" + (f" (manifest: {expected})" if expected is not None else ""))
        wrong += expected is not None and n != expected
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
