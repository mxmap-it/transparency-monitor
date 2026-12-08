"""Export dei run di novembre 2026 verso il repo dati `transparency-monitor` (solo staging, nessuna pubblicazione).

    .venv/bin/python tools/release/export_runs.py [--only <run_id>] [--out lavoro/release/2026-11] [--src <root>]

Scrive `<out>/runs/<run_id>/` (dati, README.md, manifest.json) e `<out>/schemas/<name>-<semver>.json`.
Ripetibile: ogni esecuzione riscrive da zero la cartella del run; i gzip hanno mtime 0, quindi con gli stessi
ingressi gli sha256 non cambiano. Decisione di Fabio del 24/11/2026 (decisions/finalization-2026-11-24.md).

Dati personali: nessun nome di RUP (esiti/rup-extraction non è un ingresso); i codici fiscali di persone fisiche
e gli indirizzi email (anche PEC) vengono sostituiti in ogni cella esportata; le stazioni appaltanti persone
fisiche del livello 0 perdono codice e nome; l'IP di uscita della connessione di casa (`exit_ip`) non si esporta;
l'origine `residential/<slot>` diventa `residential`. I conteggi delle sostituzioni sono nel manifest.

I database ancora in scrittura (controprova residenziale) si aprono in sola lettura (`mode=ro`).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import shutil
import sqlite3
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core import contracts  # noqa: E402

CODE_REPO = "mxmap-it/transparency-monitor"
MANIFEST_SCHEMA = "transparency-monitor.run-manifest/0.1"
LICENSE = "CC BY 4.0"
# Ogni file sta in git, sotto i 50 MB per cui GitHub avverte (limite rigido 100 MB): i file grandi si dividono in
# parti e `tools/release/import_run.py` li verifica e li ricompone (Fabio, D14, 7/12/2026: niente allegati di release).
MAX_FILE_BYTES = 49_000_000
ROLLOVER_BYTES = 45_000_000       # si chiude la parte prima: il compressore tiene dati in buffer
PARQUET_PART_BYTES = 40_000_000   # obiettivo per parte del parquet (la dimensione per riga è stimata)
REDACTED_ENTITY = "redacted_natural_person"
LEGAL_NOTE = ("Gli stati giuridici di questo dataset sono proposti dal progetto e attendono la validazione "
              "giuridica (R2.5): non sono accertamenti di violazione.")

csv.field_size_limit(sys.maxsize)

# --- dati personali -----------------------------------------------------------------------------------------

_OMO = "0-9LMNPQRSTUV"  # cifre e lettere di omocodia del codice fiscale
CF_RE = re.compile(rf"(?<![A-Za-z0-9])[A-Z]{{6}}[{_OMO}]{{2}}[ABCDEHLMPRST][{_OMO}]{{2}}[A-Z][{_OMO}]{{3}}[A-Z]"
                   r"(?![A-Za-z0-9])", re.IGNORECASE)
CF_FULL = re.compile(rf"[A-Z]{{6}}[{_OMO}]{{2}}[ABCDEHLMPRST][{_OMO}]{{2}}[A-Z][{_OMO}]{{3}}[A-Z]")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+(?:@|%40)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
RESIDENTIAL_SLOT_RE = re.compile(r"^residential/[^/\s]+$")


def is_personal_cf(value: str | None) -> bool:
    """Codice fiscale di persona fisica (16 caratteri), con almeno 5 cifre per escludere token casuali."""
    v = (value or "").strip().upper()
    return bool(CF_FULL.fullmatch(v)) and sum(ch.isdigit() for ch in v) >= 5


class Redactor:
    """Sostituisce codici fiscali di persone fisiche, email e lo slot dell'origine residenziale; conta tutto."""

    def __init__(self):
        self.counts: Counter = Counter()

    def _cf(self, m: re.Match) -> str:
        if sum(ch.isdigit() for ch in m.group(0)) < 5:
            return m.group(0)
        self.counts["personal_tax_code"] += 1
        return "redacted-cf"

    def _email(self, m: re.Match) -> str:
        self.counts["email"] += 1
        return "redacted-email"

    def text(self, s):
        if not isinstance(s, str) or not s:
            return s
        if RESIDENTIAL_SLOT_RE.match(s):
            self.counts["residential_slot"] += 1
            return "residential"
        if "@" in s or "%40" in s:
            s = EMAIL_RE.sub(self._email, s)
        return CF_RE.sub(self._cf, s)

    def obj(self, o):
        if isinstance(o, str):
            return self.text(o)
        if isinstance(o, list):
            return [self.obj(x) for x in o]
        if isinstance(o, dict):
            return {k: self.obj(v) for k, v in o.items()}
        return o

    def take(self) -> dict:
        out = dict(sorted(self.counts.items()))
        self.counts.clear()
        return out


# --- scrittura ----------------------------------------------------------------------------------------------

INT_RE = re.compile(r"-?(0|[1-9][0-9]*)")
NUM_RE = re.compile(r"-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][-+]?[0-9]+)?")
BOOLS = {"true", "false", "True", "False"}


def kind_of(v: str) -> str:
    """Tipo JSON di un valore CSV; i codici con zeri iniziali (codici fiscali, CPV) restano stringhe."""
    if v in BOOLS:
        return "boolean"
    if INT_RE.fullmatch(v):
        return "integer"
    if NUM_RE.fullmatch(v):
        return "number"
    return "string"


def merge_kind(a: str | None, b: str) -> str:
    if a is None or a == b:
        return b
    if {a, b} == {"integer", "number"}:
        return "number"
    return "string"


class TableSink:
    """CSV (o JSONL) scritto in streaming, gzip opzionale, diviso in parti sotto MAX_FILE_BYTES.

    Le parti si chiamano `<base>-part001.csv.gz`, ...; se ne basta una, prende il nome base."""

    def __init__(self, out_dir: Path, name: str, header: list[str] | None, redactor: Redactor,
                 table: str | None = None, rollover: int = ROLLOVER_BYTES):
        self.out_dir, self.name, self.header, self.red = out_dir, name, header, redactor
        self.table = table or name.split(".")[0]
        self.gz = name.endswith(".gz")
        self.jsonl = ".jsonl" in name
        self.rollover = rollover
        self.parts: list[tuple[Path, int]] = []
        self.kinds: list[str | None] = [None] * len(header or [])
        self.nullable = [False] * len(header or [])
        self._raw = self._fh = self._w = None
        self._rows = 0
        self._open()

    def _part_path(self, i: int) -> Path:
        stem, dot, ext = self.name.partition(".")
        return self.out_dir / f"{stem}-part{i:03d}.{ext}"

    def _open(self):
        p = self._part_path(len(self.parts) + 1)
        self._raw = open(p, "wb")
        if self.gz:
            self._fh = gzip.GzipFile(filename="", mode="wb", fileobj=self._raw, mtime=0, compresslevel=9)
        else:
            self._fh = self._raw
        self._text = io.TextIOWrapper(self._fh, encoding="utf-8", newline="")
        self._w = None if self.jsonl else csv.writer(self._text, lineterminator="\n")
        if self._w is not None:
            self._w.writerow(self.header)
        self._cur = p
        self._rows = 0

    def _close_part(self):
        self._text.flush()
        self._text.detach()
        if self.gz:
            self._fh.close()
        self._raw.close()
        self.parts.append((self._cur, self._rows))

    def write(self, row):
        if self.jsonl:
            self._text.write(json.dumps(self.red.obj(row), ensure_ascii=False, separators=(",", ":")) + "\n")
        else:
            row = ["" if v is None else self.red.text(v if isinstance(v, str) else _cell(v)) for v in row]
            for i, v in enumerate(row):
                if v == "":
                    self.nullable[i] = True
                elif self.kinds[i] != "string":
                    self.kinds[i] = merge_kind(self.kinds[i], kind_of(v))
            self._w.writerow(row)
        self._rows += 1
        if self._rows % 2000 == 0:
            self._text.flush()
            if self._raw.tell() >= self.rollover:
                self._close_part()
                self._open()

    def close(self) -> list[dict]:
        self._close_part()
        if len(self.parts) == 1:
            p, n = self.parts[0]
            final = self.out_dir / self.name
            p.rename(final)
            self.parts = [(final, n)]
        return [{"path": p, "rows": n, "table": self.table} for p, n in self.parts]

    def columns(self) -> dict:
        return {h: {"type": [self.kinds[i] or "string", "null"] if self.nullable[i] else (self.kinds[i] or "string")}
                for i, h in enumerate(self.header or [])}


def _cell(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def sha256_of(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ro(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def utc(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git(*args) -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                              timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def norm_ts(ts: str | None) -> str | None:
    """'2026-11-24T20:31:07+00:00' -> '2026-11-24T20:31:07Z'."""
    if not ts:
        return None
    return ts.replace("+00:00", "Z")


class Run:
    """Contesto di un run: cartella di uscita, file scritti, schemi delle tabelle, note per il manifest."""

    def __init__(self, run_id: str, src: Path, out: Path):
        self.run_id, self.src, self.out = run_id, src, out
        self.dir = out / "runs" / run_id
        if self.dir.exists():
            shutil.rmtree(self.dir)
        self.dir.mkdir(parents=True)
        self.red = Redactor()
        self.files: dict[str, dict] = {}
        self.tables: dict[str, dict] = {}
        self.meta: dict = {}
        self.findings: list[str] = []
        self.extra_schemas: list[tuple[str, str]] = []

    def sink(self, name, header, table=None, **kw) -> TableSink:
        return TableSink(self.dir, name, header, self.red, table=table, **kw)

    def finish(self, sink: TableSink):
        for f in sink.close():
            self.files[f["path"].name] = {"rows": f["rows"], "table": f["table"]}
        if sink.header:
            self.tables[sink.table] = {"type": "object", "required": list(sink.header),
                                       "properties": sink.columns()}

    def copy_csv(self, src: Path, name: str | None = None, transform=None, gz: bool = False):
        name = name or src.name + (".gz" if gz else "")
        with open(src, newline="", encoding="utf-8") as f:
            r = csv.reader(f)
            header = next(r)
            rows = transform(header, r) if transform else r
            s = self.sink(name, header)
            for row in rows:
                s.write(row)
        self.finish(s)

    def copy_raw(self, src: Path, name: str | None = None, redact: bool = True):
        name = name or src.name
        dst = self.dir / name
        if redact and src.suffix in (".json", ".sql", ".md", ".txt"):
            dst.write_text(self.red.text(src.read_text(encoding="utf-8")), encoding="utf-8")
        else:
            shutil.copyfile(src, dst)
        self.files[name] = {}


def split_parquet(con, path: Path, rows: int, target: int = PARQUET_PART_BYTES) -> list[tuple[Path, int]]:
    """Divide un parquet troppo grande in `<stem>-part001.parquet`, ... nell'ordine delle righe (DuckDB a un thread
    conserva l'ordine d'inserimento). Restituisce [(percorso, righe)]; se basta un file, resta quello."""
    size = path.stat().st_size
    if size < ROLLOVER_BYTES or rows == 0:
        return [(path, rows)]
    k = -(-size // target)
    per = -(-rows // k)
    src = str(path).replace("'", "''")
    out = []
    for i in range(k):
        part = path.with_name(f"{path.stem}-part{i + 1:03d}{path.suffix}")
        con.execute(f"COPY (SELECT * FROM read_parquet('{src}') LIMIT {per} OFFSET {i * per}) TO "
                    f"'{str(part).replace(chr(39), chr(39) * 2)}' (FORMAT parquet, COMPRESSION zstd)")
        got = con.execute(f"SELECT count(*) FROM read_parquet('{str(part).replace(chr(39), chr(39) * 2)}')").fetchone()[0]
        out.append((part, got))
    assert sum(r for _, r in out) == rows, "righe perse nella divisione del parquet"
    path.unlink()
    return out


# --- run 1: livello 0 PVL -----------------------------------------------------------------------------------

def export_pvl_level0(run: Run):
    base = run.src / "lavoro" / "pvl-level0"
    summary = json.loads((base / "summary.json").read_text(encoding="utf-8"))
    run.copy_raw(base / "summary.json")
    for name in ("by_amount.csv", "by_month.csv", "by_procedure.csv", "by_result.csv", "schema_link.csv"):
        run.copy_csv(base / name)

    def merge_people(header, rows):
        i_id = header.index("entity_id")
        nums = [i for i, h in enumerate(header) if h not in ("entity_id", "entity_name", "region")]
        merged = None
        for row in rows:
            if is_personal_cf(row[i_id]):
                if merged is None:
                    merged = [""] * len(header)
                    merged[i_id] = REDACTED_ENTITY
                    for i in nums:
                        merged[i] = 0
                for i in nums:
                    merged[i] += int(row[i] or 0)
                run.red.counts["natural_person_entity_rows"] += 1
                continue
            yield row
        if merged is not None:
            yield [str(v) for v in merged]
    run.copy_csv(base / "by_entity.csv", transform=merge_people)

    import duckdb
    con = duckdb.connect()
    con.execute("SET threads TO 1")  # ordine e layout stabili
    src = str(base / "cig_level0.parquet").replace("'", "''")
    pat = CF_FULL.pattern
    cols = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{src}')").fetchall()
    sel = []
    for name, typ, *_ in cols:
        if name == "entity_id":
            sel.append(f"CASE WHEN regexp_full_match(upper(entity_id), '{pat}') THEN '{REDACTED_ENTITY}' "
                       f"ELSE entity_id END AS entity_id")
        elif name == "entity_name":
            sel.append(f"CASE WHEN regexp_full_match(upper(entity_id), '{pat}') THEN '' "
                       f"ELSE entity_name END AS entity_name")
        else:
            sel.append(f'"{name}"')
    n_people = con.execute(f"SELECT count(*) FROM read_parquet('{src}') "
                           f"WHERE regexp_full_match(upper(entity_id), '{pat}')").fetchone()[0]
    varchar = [n for n, t, *_ in cols if t == "VARCHAR" and n not in ("entity_id",)]
    email = EMAIL_RE.pattern.replace("(?:", "(")
    at_rows = con.execute(f"SELECT count(*) FROM read_parquet('{src}') WHERE "
                          + " OR ".join(f"regexp_matches(coalesce(\"{c}\", ''), '{email}')" for c in varchar)
                          ).fetchone()[0]
    if at_rows:
        run.findings.append(f"{at_rows} righe del parquet con un indirizzo email in una colonna testuale "
                            "(non sostituite)")
    out = run.dir / "cig_level0.parquet"
    con.execute(f"COPY (SELECT {', '.join(sel)} FROM read_parquet('{src}')) TO '{out}' "
                f"(FORMAT parquet, COMPRESSION zstd)")
    n = con.execute(f"SELECT count(*) FROM read_parquet('{out}')").fetchone()[0]
    left = con.execute(f"SELECT count(*) FROM read_parquet('{out}') "
                       f"WHERE regexp_full_match(upper(entity_id), '{pat}')").fetchone()[0]
    assert left == 0, "codici fiscali di persone fisiche rimasti nel parquet"
    parquet_parts = split_parquet(con, out, n)
    jtypes = {"VARCHAR": "string", "DOUBLE": "number", "BIGINT": "integer", "INTEGER": "integer",
              "BOOLEAN": "boolean", "DATE": "string"}
    run.tables["cig_level0"] = {"type": "object", "required": [c[0] for c in cols], "properties": {
        c[0]: {"type": [jtypes.get(c[1], "string"), "null"], **({"format": "date"} if c[1] == "DATE" else {})}
        for c in cols}}
    for part, rows in parquet_parts:
        run.files[part.name] = {"rows": rows, "table": "cig_level0"}
    run.red.counts["natural_person_cig_rows"] += n_people
    glob = str(run.dir / "cig_level0*.parquet").replace("'", "''")
    ents = con.execute(f"SELECT count(DISTINCT entity_id) FROM read_parquet('{glob}')").fetchone()[0]
    con.close()
    run.meta.update(method_version=summary.get("method_version", ""), generated=summary.get("generated"),
                    entities=ents, legal_status="proposed", legal_note=LEGAL_NOTE,
                    sources=["lavoro/pvl-level0/"], totals=summary.get("totals"))


# --- run 2: esenzioni ---------------------------------------------------------------------------------------

def export_pvl_exemptions(run: Run):
    base = run.src / "esiti" / "pvl-exemptions" / "2026-11-05"
    summary = json.loads((base / "summary.json").read_text(encoding="utf-8"))
    run.copy_raw(base / "summary.json")
    run.copy_raw(base / "queries.sql")
    for p in sorted(base.glob("*.csv")):
        run.copy_csv(p)
    run.meta.update(method_version=summary.get("method_version", ""),
                    generated=utc((base / "summary.json").stat().st_mtime),
                    legal_status="proposed", legal_note=LEGAL_NOTE,
                    sources=["esiti/pvl-exemptions/2026-11-05/"],
                    by_status=summary.get("by_status"))
    run.findings.append("summary.json cita lo sha256 del parquet del livello 0 originale; il parquet pubblicato "
                        "nel run pvl-level0-2026-11 ha sha256 diverso (righe di persone fisiche oscurate)")


# --- controprova residenziale -------------------------------------------------------------------------------

def countercheck_db(src: Path) -> Path:
    return src / "lavoro" / "residential" / "countercheck-2026-11.sqlite"


def countercheck_state(src: Path, sources: tuple[str, ...]) -> dict:
    db = countercheck_db(src)
    rows = 0
    if db.exists():
        c = ro(db)
        q = ",".join("?" * len(sources))
        rows = c.execute(f"SELECT count(*) FROM results WHERE source IN ({q})", sources).fetchone()[0]
        c.close()
    return {"sources": list(sources), "rows_tested": rows,
            "finished": (src / "lavoro" / "residential" / "countercheck-2026-11.finished").exists(),
            "method_version": "residential-countercheck-0.1", "read_at": now()}


def countercheck_map(src: Path, sources: tuple[str, ...]) -> dict:
    db = countercheck_db(src)
    if not db.exists():
        return {}
    c = ro(db)
    q = ",".join("?" * len(sources))
    out = {}
    for source, item, verdict, acc, ts in c.execute(
            f"SELECT source, item_id, verdict, accepted_by, ts FROM results WHERE source IN ({q}) "
            f"ORDER BY source", sources):
        out.setdefault(item, (verdict or "", acc or "", norm_ts(ts) or ""))
    c.close()
    return out


# --- run 3: livello 1 PVL -----------------------------------------------------------------------------------

RESIDENTIAL_COLUMNS = ["residential_verdict", "residential_accepted_by", "residential_ts"]


def export_pvl_level1(run: Run):
    base = run.src / "lavoro" / "pvl-level1" / "2026-11-pvl"
    summary = json.loads((base / "summary.json").read_text(encoding="utf-8"))
    run.copy_raw(base / "summary.json")
    sources = ("pvl-level1", "pvl-level1-access")
    state = countercheck_state(run.src, sources)
    cc = countercheck_map(run.src, sources)
    joined = Counter()
    with open(base / "level1.csv", newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        header = next(r)
        i_id = header.index("url_id")
        s = run.sink("level1.csv.gz", header + RESIDENTIAL_COLUMNS, table="level1")
        for row in r:
            v = cc.get(row[i_id], ("", "", ""))
            if v[0]:
                joined[v[0]] += 1
            s.write(row + list(v))
    run.finish(s)
    state["rows_with_verdict"] = sum(joined.values())
    state["by_verdict"] = dict(sorted(joined.items()))
    if state["rows_with_verdict"] != state["rows_tested"]:
        run.findings.append(f"controprova: {state['rows_tested']} righe provate, {state['rows_with_verdict']} "
                            "agganciate a url_id del livello 1")
    rows = sum(v["rows"] for v in run.files.values() if v.get("table") == "level1")
    if rows != summary.get("rows"):
        run.findings.append(f"righe esportate {rows} != summary.rows {summary.get('rows')}")
    run.meta.update(method_version=summary.get("method_version", ""), generated=summary.get("generated"),
                    residential_countercheck=state, sources=["lavoro/pvl-level1/2026-11-pvl/",
                                                             "lavoro/residential/countercheck-2026-11.sqlite"])


# --- run 4: mappa AT ----------------------------------------------------------------------------------------

IDENTITY_SLUGS = {"tutti (*)": "all", "bot del progetto": "project_bot"}


def identity_slug(name: str) -> str:
    return IDENTITY_SLUGS.get(name) or re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def undeclared(instance, schema: dict, path: str = "$") -> set[str]:
    """Percorsi (indici di lista come [*]) dei campi non dichiarati nello schema."""
    out: set[str] = set()
    if isinstance(instance, dict):
        props = schema.get("properties")
        if props is not None and "additionalProperties" not in schema:
            out |= {f"{path}.{k}" for k in instance if k not in props}
        for k, sub in (props or {}).items():
            if k in instance:
                out |= undeclared(instance[k], sub, f"{path}.{k}")
    elif isinstance(instance, list) and schema.get("items"):
        for x in instance:
            out |= undeclared(x, schema["items"], f"{path}[*]")
    return out


AT_SCHEMA_VERSION = "0.4"
RESOURCE_COLUMNS = ["entity_id", "resource_id", "kind", "host", "url", "relation", "discovered_via", "role",
                    "platform", "subsection", "first_seen", "last_seen", "accessibility", "accepted_by",
                    "robots_home_sha256", "robots_section_sha256", "page_sha256", "evidence_origin_id",
                    "evidence_client", "evidence_ts", "evidence_method_version", "evidence_server_outcome",
                    "evidence_active_block", "engines_blocked", "residential_access_scope",
                    "residential_accepted_by", "residential_active_block", "residential_ts"]


def export_at_map(run: Run):
    base = run.src / "lavoro" / "at-map"
    db = base / "cross-pvl-2026-11.sqlite"
    schema = contracts.load("at_map", AT_SCHEMA_VERSION)
    c = ro(db)
    identities: list[str] = []
    errs, extra = Counter(), Counter()
    methods = Counter()
    for (data,) in c.execute("SELECT data FROM maps ORDER BY entity_id"):
        d = json.loads(data)
        methods[d.get("method_version", "")] += 1
        for e in contracts.errors(d, schema):
            errs[re.sub(r"\[\d+\]", "[*]", e)] += 1
        for p in undeclared(d, schema):
            extra[p] += 1
        for res in d.get("resources", []):
            for k in (res.get("indexability") or {}):
                if k not in identities:
                    identities.append(k)
    idx_cols = [f"indexability_{identity_slug(k)}" for k in identities]
    jl = run.sink("at_map.jsonl.gz", None, table="at_map")
    rs = run.sink("resources.csv.gz", RESOURCE_COLUMNS + idx_cols, table="resources")
    n_res_resid = 0
    max_ts = ""
    for eid, ts, data in c.execute("SELECT entity_id, ts, data FROM maps ORDER BY entity_id"):
        d = json.loads(data)
        max_ts = max(max_ts, ts or "")
        jl.write(d)
        for res in d.get("resources", []):
            ev = res.get("evidence") or {}
            rz = res.get("residential") or {}
            n_res_resid += bool(rz)
            row = [eid, *(res.get(k, "") for k in RESOURCE_COLUMNS[1:14]),
                   res.get("robots_home_sha256", ""), res.get("robots_section_sha256", ""),
                   res.get("page_sha256", ""), ev.get("origin_id", ""), ev.get("client", ""), ev.get("ts", ""),
                   ev.get("method_version", ""), ev.get("server_outcome", ""), ev.get("active_block", ""),
                   ";".join(ev.get("engines_blocked") or []), rz.get("access_scope", ""),
                   rz.get("accepted_by", ""), rz.get("active_block", ""), rz.get("ts", "")]
            idx = res.get("indexability") or {}
            rs.write(row + [idx.get(k, "") for k in identities])
    run.finish(jl)
    run.finish(rs)
    run.files["at_map.jsonl.gz"]["schema"] = f"at_map/{AT_SCHEMA_VERSION}"

    # coppie (ente, link PVL) provate, con il verdetto della controprova residenziale dove c'è
    cc = countercheck_map(run.src, ("cross-pvl",))
    ps = run.sink("pvl_pairs.csv.gz", ["entity_id", "url", "outcome", "ts"] + RESIDENTIAL_COLUMNS,
                  table="pvl_pairs")
    for eid, url, outcome, ts in c.execute("SELECT entity_id, url, outcome, ts FROM pairs_done "
                                           "ORDER BY entity_id, url"):
        ps.write([eid, url, outcome, ts, *cc.get(f"{eid}|{url}", ("", "", ""))])
    run.finish(ps)
    n_maps = c.execute("SELECT count(*) FROM maps").fetchone()[0]
    c.close()

    rec = run.src / "lavoro" / "at-map" / "ipa-reconcile-2026-11-11"
    run.copy_csv(rec / "perimeter.csv")
    run.copy_raw(rec / "summary.json", "perimeter_summary.json")

    state = countercheck_state(run.src, ("cross-pvl",))
    state["resources_with_residential_evidence"] = n_res_resid
    if errs:
        run.findings += [f"at_map/{AT_SCHEMA_VERSION}: {n}× {e}" for e, n in errs.most_common()]
    if extra:
        run.findings += [f"at_map/{AT_SCHEMA_VERSION}: campo non dichiarato {p} ({n} record)"
                         for p, n in sorted(extra.items())]
    run.meta.update(method_version=",".join(sorted(m for m in methods if m)) or "at-map-0.2",
                    generated=max_ts or None, entities=n_maps, residential_countercheck=state,
                    schema_check={"schema": f"at_map/{AT_SCHEMA_VERSION}", "errors": dict(errs),
                                  "undeclared_fields": dict(sorted(extra.items()))},
                    crawl_finished=(base / "cross-pvl-2026-11.finished").exists(),
                    sources=["lavoro/at-map/cross-pvl-2026-11.sqlite", "lavoro/at-map/ipa-reconcile-2026-11-11/",
                             "lavoro/residential/countercheck-2026-11.sqlite"])
    run.extra_schemas = [("at_map", AT_SCHEMA_VERSION)]


# --- run 5: indicepa-expand ---------------------------------------------------------------------------------

def export_indicepa_expand(run: Run):
    base = run.src / "lavoro" / "indicepa-expand"
    c = ro(base / "expand.sqlite")
    for table, name in (("entities", "entities.csv"), ("facts", "facts.csv.gz"), ("snapshots", "snapshots.csv")):
        cur = c.execute(f"SELECT * FROM {table} ORDER BY rowid")
        s = run.sink(name, [d[0] for d in cur.description], table=table)
        for row in cur:
            s.write(row)
        run.finish(s)
    fields = Counter(r[0] for r in c.execute("SELECT field FROM facts"))
    personal = [f for f in fields if re.search(r"mail|pec|rup|person|responsab|rpct|phone|tel", f, re.I)]
    if personal:
        run.findings.append(f"campi dei fatti potenzialmente personali o di contatto: {personal}")
    n = c.execute("SELECT count(*) FROM entities").fetchone()[0]
    gen = c.execute("SELECT max(ts) FROM (SELECT max(last_seen) ts FROM facts UNION ALL "
                    "SELECT max(ts) FROM log)").fetchone()[0]
    c.close()
    run.copy_csv(base / "perimeter-extension.csv")
    run.meta.update(method_version="confidence-0.1", generated=gen, entities=n,
                    fact_fields=dict(sorted(fields.items())),
                    sources=["lavoro/indicepa-expand/expand.sqlite",
                             "lavoro/indicepa-expand/perimeter-extension.csv"])
    run.findings.append("nessuna versione di metodo dedicata in METODO.md: method_version = confidence-0.1 "
                        "(scala dei livelli di confidenza)")


# --- run 6: controprova residenziale ------------------------------------------------------------------------

def export_residential(run: Run):
    db = countercheck_db(run.src)
    c = ro(db)
    cur = c.execute("SELECT * FROM results ORDER BY source, item_id")
    cols = [d[0] for d in cur.description]
    i_ip = cols.index("exit_ip") if "exit_ip" in cols else None
    header = [h for h in cols if h != "exit_ip"] + (["exit_ip_recorded"] if i_ip is not None else [])
    s = run.sink("results.csv.gz", header, table="results")
    verdicts = Counter()
    for row in cur:
        row = list(row)
        verdicts[(row[0], row[cols.index("verdict")])] += 1
        if i_ip is not None:
            ip = row.pop(i_ip)
            row.append(bool(ip))
        s.write(row)
    run.finish(s)
    gen = c.execute("SELECT max(ts) FROM results").fetchone()[0]
    methods = sorted({m for (m,) in c.execute("SELECT DISTINCT method_version FROM results") if m})
    c.close()
    state = countercheck_state(run.src, ("cross-pvl", "pvl-level1", "pvl-level1-access"))
    state["by_source_verdict"] = {f"{a}/{b}": n for (a, b), n in sorted(verdicts.items())}
    run.meta.update(method_version=",".join(methods) or "residential-countercheck-0.1", generated=norm_ts(gen),
                    residential_countercheck=state,
                    sources=["lavoro/residential/countercheck-2026-11.sqlite"])
    if not state["finished"]:
        run.findings.append("controprova ancora in corso: il run va riesportato a fine fase 1")


# --- README ------------------------------------------------------------------------------------------------

DOCS = {
    "pvl-level0-2026-11": dict(
        title="PVL livello 0 — CIG senza avviso o senza link sulla PVL (novembre 2026)",
        what="Per ogni CIG del mirror ANAC (gennaio 2024 – settembre 2026) l'esito del confronto con la Piattaforma "
             "per la pubblicità a valore legale: avviso presente con link, avviso assente (C1-bis), avviso senza "
             "link (C1), casi non applicabili o non decidibili.",
        source="mirror dei CIG ANAC e `link_cig.csv` della PVL (vedi `summary.json`).",
        columns={"outcome": "esito del CIG (ok_has_link, C1bis_no_pvl_notice, C1_no_link, not_applicable_*, "
                            "to_verify_*, not_decidable_*, excluded_cancelled)",
                 "entity_id": f"codice fiscale della stazione appaltante; `{REDACTED_ENTITY}` se persona fisica",
                 "schemas": "schemi PVL degli avvisi del CIG"},
        caveats=["Stati giuridici **proposti**, in attesa della validazione giuridica R2.5.",
                 "I CIG pubblicati negli ultimi 90 giorni prima del mirror sono `not_decidable_too_recent`.",
                 f"Le stazioni appaltanti persone fisiche (codice fiscale di 16 caratteri) hanno codice "
                 f"`{REDACTED_ENTITY}` e nome vuoto; in `by_entity.csv` sono sommate in una riga."]),
    "pvl-exemptions-2026-11": dict(
        title="PVL — esenzioni dei CIG C1-bis e C1 (novembre 2026)",
        what="Classificazione dei CIG senza avviso (C1-bis) o senza link (C1) del livello 0 in famiglie di esenzione "
             "(B1-B7, L1-L7) e stati (esente per interpretazione, non decidibile, difetto di sistema, non "
             "conformità candidata). Cubo aggregato e scomposizioni: nessun dato per CIG e nessun nome di ente.",
        source="run `pvl-level0-2026-11`; query in `queries.sql`.",
        columns={"family": "famiglia di esenzione", "status": "stato proposto",
                 "cigs": "numero di CIG", "c1bis / c1": "CIG per cluster nelle tabelle `dim_*`"},
        caveats=["Stati e famiglie **proposti** (decisions/pvl-0.2.md), in attesa della validazione giuridica R2.5.",
                 "`amount_meur` in `families.csv` è gonfiato dagli accordi quadro: non è spesa."]),
    "pvl-level1-2026-11": dict(
        title="PVL livello 1 — raggiungibilità dei link PVL (novembre 2026)",
        what="Per ogni URL distinto dei link degli avvisi PVL: esito della richiesta dal server (datacenter), "
             "conferma su 3 giorni diversi per gli esiti di rete, basso livello da OONI, e — dove provato — "
             "verdetto della controprova dalla connessione residenziale.",
        source="giro `2026-11-pvl` del livello 1; controprova residenziale `countercheck-2026-11`.",
        columns={"url_id": "sha256 dell'URL originale", "outcome": "esito dal server",
                 "confirmation / ko_days": "regola dei 3 giorni per gli esiti di rete",
                 "residential_verdict": "datacenter_blocked (passa da casa, non dal server) | recovered "
                                        "(passa da entrambi oggi) | blocked_everywhere | vuoto = non provato",
                 "residential_accepted_by": "client che ha passato da casa (bot, browser_headless, browser_ua)",
                 "residential_ts": "ora della prova da casa"},
        caveats=["La controprova residenziale prova 2 URL per host e li estende a tutto l'host solo se uno passa: "
                 "vuoto non vuol dire «non bloccato». Righe provate all'export nel manifest.",
                 "Gli indirizzi email e i codici fiscali di persone fisiche presenti negli URL sono sostituiti da "
                 "`redacted-email` / `redacted-cf`: in quelle righe `url_id` non è più lo sha256 di `url`.",
                 "File diviso in parti sotto i 50 MB se necessario: `tools/release/import_run.py` le verifica e le ricompone."]),
    "at-map-2026-11": dict(
        title="Mappa delle sezioni «Amministrazione trasparente» dai link PVL (novembre 2026)",
        what="Per ogni ente, le risorse AT trovate (sito istituzionale, sezione, sottosezioni) incrociando i link "
             "PVL, con indicizzabilità per identità (motori, bot AI, client generici), anomalie e prove.",
        source="crawl `cross-pvl-2026-11`; perimetro dalla riconciliazione IPA dell'11/11.",
        columns={"at_map.jsonl.gz": f"un record per ente, schema `at_map/{AT_SCHEMA_VERSION}`",
                 "resources.csv.gz": "una riga per risorsa; `indexability_<identità>` per ogni identità",
                 "pvl_pairs.csv.gz": "coppie (ente, link PVL) provate, esito, verdetto residenziale se provato",
                 "perimeter.csv": "perimetro: cf, nome dell'ente, classe IPA, dentro/fuori, difetto"},
        caveats=["Alcuni campi dei record non sono dichiarati nello schema 0.3 (vedi `schema_check` nel manifest).",
                 "L'origine della prova residenziale è indicata solo come `residential`."]),
    "indicepa-expand-2026-11": dict(
        title="indicepa-expand — enti fuori IndicePA (novembre 2026)",
        what="Anagrafe ricostruita degli enti del perimetro ANAC L.190 non presenti in IndicePA: ente, fatti "
             "(campo → valore) con fonte, livello di confidenza e date, perimetro esteso delle partecipate.",
        source="input ANAC L.190 della beta, riconciliazione IPA, AUSA, censimento MEF 2023, crawl di conferma.",
        columns={"facts.source": "fonte del fatto", "facts.confidence": "candidate | measured | confirmed "
                 "(confidence-0.1)", "first_seen / last_seen": "prima e ultima osservazione"},
        caveats=["Verso l'esterno contano solo i fatti `confirmed`; `candidate` sono proposte da verificare.",
                 "Gli indirizzi sono quelli degli enti (AUSA); nessuna PEC o email è nei dati."]),
    "residential-countercheck-2026-11": dict(
        title="Controprova residenziale dei KO del server (novembre 2026)",
        what="Per ogni URL rifiutato dal server (datacenter) e riprovato da una connessione residenziale: esito dal "
             "server, esito da casa per client, nuovo tentativo dal server, verdetto.",
        source="`countercheck-2026-11` (fonti cross-pvl, pvl-level1, pvl-level1-access).",
        columns={"verdict": "datacenter_blocked | recovered | blocked_everywhere",
                 "phase": "sample (2 URL per host) | escalation (tutti gli URL dell'host)",
                 "ladder": "JSON: tentativi da casa per client",
                 "exit_ip_recorded": "l'IP di uscita del tunnel è stato letto (l'IP non si pubblica)"},
        caveats=["L'IP della connessione residenziale non è pubblicato.",
                 "`ladder` contiene i titoli delle pagine: email e codici fiscali sostituiti."]),
}


def write_readme(run: Run, manifest: dict):
    d = DOCS[run.run_id]
    lines = [f"# {d['title']}", "", d["what"], "",
             f"- **run_id**: `{run.run_id}`",
             f"- **Metodo**: `{manifest['method_version']}` (METODO.md del repo del codice, commit "
             f"`{manifest['code']['commit']}`)",
             f"- **Fonte**: {d['source']}",
             f"- **Generato**: {manifest.get('generated')}; preparato per la pubblicazione: {manifest['staged']}",
             f"- **Licenza**: CC BY 4.0 — citare «Transparency Monitor»"]
    if manifest.get("legal_status"):
        lines.append(f"- **Stato giuridico**: proposto — {LEGAL_NOTE}")
    rc = manifest.get("residential_countercheck")
    if rc:
        lines.append(f"- **Controprova residenziale**: {rc['rows_tested']} righe provate all'export"
                     f"{'' if rc['finished'] else ' (controprova ancora in corso)'}")
    lines += ["", "## File", "", "| file | righe |", "|---|---:|"]
    for name, f in manifest["files"].items():
        if name != "README.md":
            lines.append(f"| `{name}` | {f['rows']:,} |".replace(",", ".") if "rows" in f else f"| `{name}` | |")
    lines += ["", "## Colonne principali", ""]
    lines += [f"- `{k}`: {v}" for k, v in d["columns"].items()]
    lines += ["", f"Elenco completo e tipi: `schemas/{manifest['schemas'][0]['file'].split('/')[-1]}`.", "",
              "## Avvertenze", ""] + [f"- {c}" for c in d["caveats"]] + [""]
    (run.dir / "README.md").write_text("\n".join(lines), encoding="utf-8")


# --- manifest e schemi --------------------------------------------------------------------------------------

EXPORTERS = {
    "pvl-level0-2026-11": (export_pvl_level0, "pvl_level0"),
    "pvl-exemptions-2026-11": (export_pvl_exemptions, "pvl_exemptions"),
    "pvl-level1-2026-11": (export_pvl_level1, "pvl_level1"),
    "at-map-2026-11": (export_at_map, "at_map_tables"),
    "indicepa-expand-2026-11": (export_indicepa_expand, "indicepa_expand"),
    "residential-countercheck-2026-11": (export_residential, "residential_countercheck"),
}
TABLES_SCHEMA_VERSION = "0.1"


def write_schema(out: Path, name: str, version: str, body: dict) -> str:
    d = out / "schemas"
    d.mkdir(parents=True, exist_ok=True)
    rel = f"schemas/{name}-{version}.json"
    (out / rel).write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return rel


def export_run(run_id: str, src: Path, out: Path, staged: str | None = None) -> dict:
    fn, schema_name = EXPORTERS[run_id]
    run = Run(run_id, src, out)
    fn(run)
    commit = git("rev-parse", "--short", "HEAD") or "unknown"
    dirty = bool(git("status", "--porcelain"))
    schemas = []
    rel = write_schema(out, schema_name, TABLES_SCHEMA_VERSION, {
        "$id": f"{schema_name}/{TABLES_SCHEMA_VERSION}",
        "title": f"Tabelle del run {run_id} (una riga = un oggetto)",
        "description": "Tipi dedotti dai valori all'export; i CSV non distinguono stringa vuota e null.",
        "$defs": run.tables})
    schemas.append({"id": schema_name, "version": TABLES_SCHEMA_VERSION, "file": rel,
                    "tables": sorted(run.tables)})
    for name, ver in run.extra_schemas:
        body = contracts.load(name, ver)
        rel = write_schema(out, name, ver, body)
        schemas.append({"id": name, "version": ver, "file": rel})
    write_schema(out, "run_manifest", "0.1", contracts.load("run_manifest", "0.1"))

    redactions = run.red.take()
    meta = run.meta
    manifest = {"schema": MANIFEST_SCHEMA, "run_id": run_id, "generated": meta.pop("generated", None),
                "staged": staged or now(), "method_version": meta.pop("method_version"),
                "code": {"repo": CODE_REPO, "commit": commit, "dirty": dirty,
                         "note": "commit del codice all'export (tools/release/export_runs.py)"},
                "schemas": schemas}
    if "entities" in meta:
        manifest["entities"] = meta.pop("entities")
    manifest["files"] = {}
    manifest.update({"immutable": True, "license": LICENSE})
    if "legal_status" in meta:
        manifest["legal_status"] = meta.pop("legal_status")
        manifest["legal_note"] = meta.pop("legal_note")
    manifest.update(meta)
    manifest["personal_data"] = {"redactions": redactions,
                                 "policy": "nessun nome di persona; codici fiscali di persone fisiche, email e PEC "
                                           "sostituiti; IP della connessione residenziale non esportato"}
    manifest["findings"] = run.findings
    manifest["files"] = {k: dict(v) for k, v in sorted(run.files.items())}
    write_readme(run, manifest)
    run.files["README.md"] = {}
    files = {}
    for name in sorted(run.files):
        p = run.dir / name
        entry = {"sha256": sha256_of(p), "bytes": p.stat().st_size}
        entry.update({k: v for k, v in run.files[name].items()})
        files[name] = entry
    manifest["files"] = files
    parts: dict[str, list[str]] = {}
    for name in sorted(files):
        if "-part" in name and files[name].get("table"):
            parts.setdefault(files[name]["table"], []).append(name)
    if parts:
        manifest["parts"] = {"tables": parts, "how": "parti nell'ordine dell'elenco; CSV: ogni parte ha "
                             "l'intestazione; ricomporre con tools/release/import_run.py"}
    contracts.validate(manifest, "run_manifest", "0.1")
    (run.dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n",
                                           encoding="utf-8")
    too_big = [n for n, f in files.items() if f["bytes"] >= MAX_FILE_BYTES]
    if too_big:
        raise RuntimeError(f"{run_id}: file oltre {MAX_FILE_BYTES} byte: {too_big}")
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", choices=sorted(EXPORTERS), action="append")
    ap.add_argument("--out", default=str(ROOT / "lavoro" / "release" / "2026-11"))
    ap.add_argument("--src", default=str(ROOT), help="radice dei dati di ingresso (test)")
    a = ap.parse_args(argv)
    out, src = Path(a.out).resolve(), Path(a.src).resolve()
    staged = now()
    for run_id in a.only or list(EXPORTERS):
        m = export_run(run_id, src, out, staged)
        total = sum(f["bytes"] for f in m["files"].values())
        biggest = max(m["files"].items(), key=lambda kv: kv[1]["bytes"])
        print(f"{run_id}: {len(m['files'])} file, {total:,} byte, max {biggest[0]} {biggest[1]['bytes']:,}; "
              f"redazioni {m['personal_data']['redactions']}; rilievi {len(m['findings'])}", flush=True)
        for f in m["findings"]:
            print(f"  - {f}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
