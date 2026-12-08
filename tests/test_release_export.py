"""Export dei run verso transparency-monitor (tools/release/export_runs.py) su ingressi sintetici, senza rete.

Le cartelle di prova stanno sotto lavoro/ (regola del server: niente /tmp) e si cancellano alla fine."""
import csv
import gzip
import hashlib
import importlib.util
import json
import shutil
import sqlite3
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("export_runs", ROOT / "tools/release/export_runs.py")
ex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex)

PERSON_CF = "RSSMRA80A01H501U"


@pytest.fixture
def work():
    d = ROOT / "lavoro" / "pytest-release" / uuid.uuid4().hex[:8]
    d.mkdir(parents=True)
    yield d
    shutil.rmtree(d, ignore_errors=True)
    try:
        d.parent.rmdir()
    except OSError:
        pass


def write_csv(p: Path, header, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def read_csv(p: Path):
    op = gzip.open if p.suffix == ".gz" else open
    with op(p, "rt", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def make_sources(src: Path, finished: bool = False):
    # livello 0
    l0 = src / "lavoro" / "pvl-level0"
    l0.mkdir(parents=True)
    (l0 / "summary.json").write_text(json.dumps({"method_version": "pvl-0.1", "generated": "2026-11-05T16:28:29Z",
                                                 "totals": {"cigs": 3}}))
    cnt = ["cigs", "ok_has_link"]
    for name, key in (("by_amount.csv", "amount_class"), ("by_month.csv", "pub_month"),
                      ("by_procedure.csv", "procedure"), ("by_result.csv", "result")):
        write_csv(l0 / name, [key] + cnt, [["x", 3, 1]])
    write_csv(l0 / "schema_link.csv", ["schema", "cigs", "with_link", "pct_link"], [["AD3", 3, 1, 33.3]])
    write_csv(l0 / "by_entity.csv", ["entity_id", "entity_name", "region"] + cnt,
              [["00000000001", "COMUNE DI PROVA", "R", 2, 1], [PERSON_CF, "MARIO ROSSI", "R", 1, 0],
               ["MRARSS70A41F205X", "MARIA ROSSI", "R", 4, 4]])
    import duckdb
    con = duckdb.connect()
    con.execute(f"""COPY (SELECT * FROM (VALUES ('C1', '00000000001', 'COMUNE DI PROVA', 'ok_has_link'),
                     ('C2', '{PERSON_CF}', 'MARIO ROSSI', 'C1_no_link'),
                     ('C3', '00000000001', 'COMUNE DI PROVA', 'C1bis_no_pvl_notice'))
                     t(cig, entity_id, entity_name, outcome)) TO '{l0 / "cig_level0.parquet"}' (FORMAT parquet)""")
    con.close()
    # esenzioni
    ex_dir = src / "esiti" / "pvl-exemptions" / "2026-11-05"
    ex_dir.mkdir(parents=True)
    (ex_dir / "summary.json").write_text(json.dumps({"method_version": "pvl-0.1+exemptions-0.1"}))
    (ex_dir / "queries.sql").write_text("SELECT 1;\n")
    (ex_dir / "README.md").write_text("interno\n")
    write_csv(ex_dir / "cube.csv", ["family", "status", "cigs"], [["B1", "exempt_interpretation", 5]])
    write_csv(ex_dir / "dim_region.csv", ["value", "c1bis", "c1"], [["R", 1, 2]])
    # livello 1: 3 URL, uno con email e codice fiscale nell'URL
    l1 = src / "lavoro" / "pvl-level1" / "2026-11-pvl"
    l1.mkdir(parents=True)
    (l1 / "summary.json").write_text(json.dumps({"method_version": "pvl-L1-0.2", "generated": "2026-11-16T23:30:52Z",
                                                 "rows": 3}))
    write_csv(l1 / "level1.csv", ["url_id", "url", "outcome", "bytes"],
              [["a1", "https://a.it/x", "waf_blocked", 10], ["b2", "https://b.it/y", "ok_reachable", 20],
               ["c3", f"https://c.it/owa/mario.rossi@comune.it/?cf={PERSON_CF}", "timeout", ""]])
    # controprova residenziale (ancora in scrittura nella realtà)
    rd = src / "lavoro" / "residential"
    rd.mkdir(parents=True)
    c = sqlite3.connect(rd / "countercheck-2026-11.sqlite")
    c.execute("""CREATE TABLE results(source TEXT, item_id TEXT, url TEXT, host TEXT, server_outcome TEXT,
        phase TEXT, home_accepted INTEGER, home_kind TEXT, home_status INTEGER, accepted_by TEXT, active_block TEXT,
        ladder TEXT, server_now_accepted INTEGER, server_now_kind TEXT, verdict TEXT, exit_ip TEXT, ts TEXT,
        method_version TEXT, home_error TEXT, PRIMARY KEY(source, item_id))""")
    rows = [("pvl-level1", "a1", "https://a.it/x", "a.it", "waf_blocked", "sample", 1, "ok", 200, "bot", "",
             "[]", 0, "waf", "datacenter_blocked", "203.0.113.7", "2026-11-24T10:00:00+00:00",
             "residential-countercheck-0.1", None),
            ("pvl-level1-access", "c3", "https://c.it/", "c.it", "timeout", "sample", 0, "network", None, "", "",
             "[]", 0, "network", "blocked_everywhere", "", "2026-11-24T11:00:00+00:00",
             "residential-countercheck-0.1", None),
            ("cross-pvl", "E1|https://e.it/at", "https://e.it/at", "e.it", "waf_blocked", "sample", 1, "ok", 200,
             "browser_headless", "", '[{"titolo": "scrivere a mario.rossi@comune.it"}]', 1, "ok", "recovered",
             "203.0.113.7", "2026-11-24T12:00:00+00:00", "residential-countercheck-0.1", None)]
    c.executemany(f"INSERT INTO results VALUES ({','.join('?' * 19)})", rows)
    c.commit()
    c.close()
    if finished:
        (rd / "countercheck-2026-11.finished").touch()
    # mappa AT
    at = src / "lavoro" / "at-map"
    at.mkdir(parents=True)
    c = sqlite3.connect(at / "cross-pvl-2026-11.sqlite")
    c.execute("CREATE TABLE maps(entity_id TEXT PRIMARY KEY, ts TEXT, data TEXT)")
    c.execute("CREATE TABLE pairs_done(entity_id TEXT, url TEXT, outcome TEXT, ts TEXT, PRIMARY KEY(entity_id, url))")
    rec = {"entity_id": "E1", "updated": "2026-11-18T00:00:00Z", "anomalies": [], "method_version": "at-map-0.2",
           "resources": [{"resource_id": "r1", "kind": "at_section", "host": "e.it", "url": "https://e.it/at",
                          "relation": "", "discovered_via": "pvl_link", "role": "secondary",
                          "accessibility": "ok_reachable",
                          "indexability": {"tutti (*)": "indexable", "Googlebot": "blocked_waf_ip"},
                          "evidence": {"origin_id": "server", "client": "bot", "ts": "t",
                                       "engines_blocked": ["Googlebot"]},
                          "residential": {"origin_id": "residential/someone", "access_scope": "datacenter_blocked",
                                          "accepted_by": "bot", "ts": "t2"}}]}
    bad = {"entity_id": "E2", "resources": [{"resource_id": "r2", "kind": "nonsense", "host": "f.it"}]}
    c.execute("INSERT INTO maps VALUES ('E1', '2026-11-18T00:00:00Z', ?)", (json.dumps(rec),))
    c.execute("INSERT INTO maps VALUES ('E2', '2026-11-19T00:00:00Z', ?)", (json.dumps(bad),))
    c.execute("INSERT INTO pairs_done VALUES ('E1', 'https://e.it/at', 'waf_blocked', 't')")
    c.commit()
    c.close()
    rc = at / "ipa-reconcile-2026-11-11"
    rc.mkdir()
    write_csv(rc / "perimeter.csv", ["cf", "name", "cls", "perimeter"], [["E1", "ENTE", "in_ipa", "in"]])
    (rc / "summary.json").write_text("{}")
    # indicepa-expand
    ie = src / "lavoro" / "indicepa-expand"
    ie.mkdir(parents=True)
    c = sqlite3.connect(ie / "expand.sqlite")
    c.execute("CREATE TABLE entities(cf TEXT PRIMARY KEY, name TEXT, category TEXT, region TEXT, status TEXT, "
              "first_seen TEXT, last_seen TEXT)")
    c.execute("CREATE TABLE facts(cf TEXT, field TEXT, value TEXT, source TEXT, confidence TEXT, first_seen TEXT, "
              "last_seen TEXT)")
    c.execute("CREATE TABLE log(ts TEXT, cf TEXT, field TEXT, value TEXT, source TEXT, action TEXT)")
    c.execute("CREATE TABLE snapshots(ts TEXT, source TEXT, entities INTEGER, facts_added INTEGER, note TEXT)")
    c.execute("INSERT INTO entities VALUES ('00000000001', 'ENTE', '', '', 'not_in_ipa_known', 't', 't')")
    c.execute("INSERT INTO facts VALUES ('00000000001', 'website', 'https://ente.it', 'ausa', 'confirmed', 't', "
              "'2026-11-20T00:00:00Z')")
    c.execute("INSERT INTO facts VALUES ('00000000001', 'pvl_host', 'ufficio@pec.ente.it', 'beta_probe', "
              "'candidate', '2026-11-11T00:00:00Z', '2026-11-11T00:00:00Z')")
    c.execute("INSERT INTO log VALUES ('2026-11-21T00:00:00Z', '00000000001', 'entity', 'ENTE', 'import', 'x')")
    c.commit()
    c.close()
    write_csv(ie / "perimeter-extension.csv", ["cf", "name", "website"], [["00000000001", "ENTE", "https://ente.it"]])


def check_manifest(run_dir: Path) -> dict:
    m = json.loads((run_dir / "manifest.json").read_text())
    assert m["immutable"] is True and m["license"] == "CC BY 4.0" and m["code"]["commit"]
    assert m["generated"] and m["staged"] and m["method_version"]
    for name, f in m["files"].items():
        p = run_dir / name
        assert hashlib.sha256(p.read_bytes()).hexdigest() == f["sha256"]
        assert p.stat().st_size == f["bytes"] < ex.MAX_FILE_BYTES
    assert "README.md" in m["files"]
    ex.contracts.validate(m, "run_manifest", "0.1")
    return m


def test_redactor():
    r = ex.Redactor()
    assert r.text(f"https://x.it/?cf={PERSON_CF.lower()}&a=1") == "https://x.it/?cf=redacted-cf&a=1"
    assert r.text("https://x.it/owa/mario.rossi@comune.it/") == "https://x.it/owa/redacted-email/"
    assert r.text("data=05%7C02%7Cmario.rossi%40giustizia.it%7C9") == "data=redacted-email%7C9"
    assert r.text("residential/fabio") == "residential"
    # token casuali di 16 caratteri e nomi di enti con '@' restano
    assert r.text("GAHBQAURALVARRLR") == "GAHBQAURALVARRLR"
    assert r.text("FONDAZIONE CRESCI@MO") == "FONDAZIONE CRESCI@MO"
    assert r.take() == {"email": 2, "personal_tax_code": 1, "residential_slot": 1}
    assert ex.is_personal_cf(PERSON_CF) and not ex.is_personal_cf("00000000001")


def test_sink_splits_in_parts_each_with_header(work):
    r = ex.Redactor()
    s = ex.TableSink(work, "big.csv.gz", ["a", "b"], r, rollover=1)
    for i in range(4500):
        s.write([str(i), "x" * 50])
    parts = s.close()
    assert len(parts) == 3 and [p["path"].name for p in parts][0] == "big-part001.csv.gz"
    rows = [row for p in parts for row in read_csv(p["path"])]
    assert len(rows) == 4500 == sum(p["rows"] for p in parts) and rows[-1]["a"] == "4499"
    assert s.columns() == {"a": {"type": "integer"}, "b": {"type": "string"}}
    single = ex.TableSink(work, "small.csv.gz", ["a"], r)
    single.write(["1"])
    assert [p["path"].name for p in single.close()] == ["small.csv.gz"]


def test_kind_inference_keeps_codes_as_strings():
    assert ex.kind_of("00000000001") == "string"
    assert ex.kind_of("09") == "string"
    assert ex.kind_of("12") == "integer" and ex.kind_of("0.5") == "number" and ex.kind_of("True") == "boolean"
    assert ex.kind_of("84.240.132.12") == "string" and ex.kind_of("nan") == "string"


def test_export_all_runs_on_synthetic_inputs(work):
    src, out = work / "src", work / "out"
    make_sources(src)
    assert ex.main(["--src", str(src), "--out", str(out)]) == 0
    runs = out / "runs"
    assert sorted(p.name for p in runs.iterdir()) == sorted(ex.EXPORTERS)

    # livello 0: persone fisiche oscurate, stato giuridico proposto
    d = runs / "pvl-level0-2026-11"
    m = check_manifest(d)
    assert m["legal_status"] == "proposed" and "R2.5" in m["legal_note"]
    assert m["files"]["cig_level0.parquet"]["rows"] == 3
    import duckdb
    got = duckdb.sql(f"SELECT entity_id, entity_name FROM '{d / 'cig_level0.parquet'}' WHERE cig='C2'").fetchall()
    assert got == [(ex.REDACTED_ENTITY, "")]
    ents = read_csv(d / "by_entity.csv")
    assert [e["entity_id"] for e in ents] == ["00000000001", ex.REDACTED_ENTITY]
    assert ents[1]["cigs"] == "5" and ents[1]["entity_name"] == ""
    assert m["personal_data"]["redactions"]["natural_person_cig_rows"] == 1
    assert "ROSSI" not in (d / "by_entity.csv").read_text()

    m = check_manifest(runs / "pvl-exemptions-2026-11")
    assert m["legal_status"] == "proposed" and "cube.csv" in m["files"] and "queries.sql" in m["files"]

    # livello 1: colonne residenziali, conteggi della controprova, URL ripuliti
    d = runs / "pvl-level1-2026-11"
    m = check_manifest(d)
    rows = read_csv(d / "level1.csv.gz")
    by = {r["url_id"]: r for r in rows}
    assert by["a1"]["residential_verdict"] == "datacenter_blocked"
    assert by["a1"]["residential_accepted_by"] == "bot" and by["a1"]["residential_ts"] == "2026-11-24T10:00:00Z"
    assert by["b2"]["residential_verdict"] == ""
    assert by["c3"]["residential_verdict"] == "blocked_everywhere"
    assert by["c3"]["url"] == "https://c.it/owa/redacted-email/?cf=redacted-cf"
    rc = m["residential_countercheck"]
    assert rc["rows_tested"] == 2 and rc["rows_with_verdict"] == 2 and rc["finished"] is False
    schema = json.loads((out / m["schemas"][0]["file"]).read_text())
    assert schema["$defs"]["level1"]["properties"]["bytes"]["type"] == ["integer", "null"]

    # mappa AT: JSONL, risorse, scostamenti dallo schema riportati e non scartati
    d = runs / "at-map-2026-11"
    m = check_manifest(d)
    with gzip.open(d / "at_map.jsonl.gz", "rt") as f:
        recs = [json.loads(x) for x in f]
    assert [r["entity_id"] for r in recs] == ["E1", "E2"]
    assert recs[0]["resources"][0]["residential"]["origin_id"] == "residential"
    assert recs[1]["resources"][0]["kind"] == "nonsense"
    assert any("nonsense" in e for e in m["schema_check"]["errors"])
    # dichiarato dallo schema at_map/0.4 (8/12/2026): non è più un campo non dichiarato
    assert "$.resources[*].residential" not in m["schema_check"]["undeclared_fields"]
    res = read_csv(d / "resources.csv.gz")
    assert res[0]["indexability_all"] == "indexable" and res[0]["indexability_googlebot"] == "blocked_waf_ip"
    assert res[0]["residential_access_scope"] == "datacenter_blocked"
    pairs = read_csv(d / "pvl_pairs.csv.gz")
    assert pairs[0]["residential_verdict"] == "recovered"
    assert m["residential_countercheck"]["rows_tested"] == 1
    assert (out / "schemas" / "at_map-0.4.json").exists() and "perimeter.csv" in m["files"]

    # indicepa-expand: fonte e confidenza conservate, email ripulite
    d = runs / "indicepa-expand-2026-11"
    m = check_manifest(d)
    facts = read_csv(d / "facts.csv.gz")
    assert facts[0]["source"] == "ausa" and facts[0]["confidence"] == "confirmed"
    assert facts[1]["value"] == "redacted-email"
    assert m["entities"] == 1 and m["generated"] == "2026-11-21T00:00:00Z"

    # controprova: niente IP di uscita
    d = runs / "residential-countercheck-2026-11"
    m = check_manifest(d)
    res = read_csv(d / "results.csv.gz")
    assert "exit_ip" not in res[0] and {r["exit_ip_recorded"] for r in res} == {"true", "false"}
    assert "203.0.113.7" not in gzip.open(d / "results.csv.gz", "rt").read()
    assert "mario.rossi" not in gzip.open(d / "results.csv.gz", "rt").read()
    assert m["residential_countercheck"]["rows_tested"] == 3 and m["generated"] == "2026-11-24T12:00:00Z"
    for run in runs.iterdir():
        assert (run / "README.md").read_text().startswith("# ")


def test_reexport_is_stable_and_records_finished(work):
    src, out = work / "src", work / "out"
    make_sources(src, finished=True)
    ex.main(["--src", str(src), "--out", str(out), "--only", "pvl-level1-2026-11"])
    m1 = json.loads((out / "runs/pvl-level1-2026-11/manifest.json").read_text())
    ex.main(["--src", str(src), "--out", str(out), "--only", "pvl-level1-2026-11"])
    m2 = json.loads((out / "runs/pvl-level1-2026-11/manifest.json").read_text())
    assert m1["files"]["level1.csv.gz"]["sha256"] == m2["files"]["level1.csv.gz"]["sha256"]
    assert m2["residential_countercheck"]["finished"] is True
    assert sorted(p.name for p in (out / "runs").iterdir()) == ["pvl-level1-2026-11"]


spec_imp = importlib.util.spec_from_file_location("import_run", ROOT / "tools/release/import_run.py")
imp = importlib.util.module_from_spec(spec_imp)
spec_imp.loader.exec_module(imp)


def test_limits_stay_under_github_warning():
    assert ex.ROLLOVER_BYTES < ex.MAX_FILE_BYTES <= 50_000_000


def test_import_run_verifies_and_joins_parts(work):
    """Parti scritte dall'export → verify ok, join ricompone le righe in ordine, sqlite le carica; un byte cambiato
    o un file in più fanno fallire verify (D14, 7/12/2026)."""
    r = ex.Redactor()
    s = ex.TableSink(work, "big.csv.gz", ["a", "b"], r, table="big", rollover=1)
    for i in range(4500):
        s.write([str(i), "y" * 40])
    files = {f["path"].name: {"rows": f["rows"], "table": "big"} for f in s.close()}
    j = ex.TableSink(work, "rec.jsonl.gz", None, r, table="rec")
    j.write({"k": 1})
    j.write({"k": 2})
    files.update({f["path"].name: {"rows": f["rows"], "table": "rec"} for f in j.close()})
    for name, f in files.items():
        p = work / name
        f.update(sha256=hashlib.sha256(p.read_bytes()).hexdigest(), bytes=p.stat().st_size)
    (work / "manifest.json").write_text(json.dumps({"files": files}))
    assert imp.verify(work) == []
    assert imp.tables(work)["big"] == ["big-part001.csv.gz", "big-part002.csv.gz", "big-part003.csv.gz"]
    out = work.parent / f"{work.name}-joined.csv.gz"
    try:
        assert imp.join(work, "big", out) == 4500
        rows = read_csv(out)
        assert [x["a"] for x in rows] == [str(i) for i in range(4500)]
    finally:
        out.unlink(missing_ok=True)
    db = work.parent / f"{work.name}.sqlite"
    try:
        assert imp.to_sqlite(work, db) == {"big": 4500, "rec": 2}
    finally:
        db.unlink(missing_ok=True)
    (work / "stray.txt").write_text("x")
    p = work / "big-part002.csv.gz"
    b = p.read_bytes()
    p.write_bytes(b[:-1] + bytes([b[-1] ^ 1]))
    errs = imp.verify(work)
    assert any("big-part002" in e for e in errs) and any("stray.txt" in e for e in errs)


def test_split_parquet_keeps_rows_in_order(work):
    duckdb = pytest.importorskip("duckdb")
    con = duckdb.connect()
    con.execute("SET threads TO 1")
    p = work / "t.parquet"
    con.execute(f"COPY (SELECT range AS i, md5(range::VARCHAR) AS h FROM range(200000)) TO '{p}' (FORMAT parquet)")
    old = ex.ROLLOVER_BYTES
    ex.ROLLOVER_BYTES = 1
    try:
        parts = ex.split_parquet(con, p, 200000, target=p.stat().st_size // 3)
    finally:
        ex.ROLLOVER_BYTES = old
    assert len(parts) >= 3 and not p.exists() and sum(n for _, n in parts) == 200000
    got = [r[0] for r in con.execute(f"SELECT i FROM read_parquet({[str(x) for x, _ in parts]!r})").fetchall()]
    assert got == list(range(200000))
