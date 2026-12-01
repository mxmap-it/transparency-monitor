"""PVL level 0: obligation perimeter and first-level irregularities from the ANAC mirror, no network (ROADMAP R2.2-R2.3).

Inputs (from analisi-spesa-ict on the server):
  --cig-dir   lavoro/cig_completo/   BDNCP CIG open data: monthly files cig_csv_YYYY_MM.csv (2024-2025)
                                     plus update batches YYYYMMDD-cig_csv.csv (2026), which also revise old CIGs
  --pvl       lavoro/pvl/link_cig.csv  one row per PVL notice x CIG (pvl_avvisi.py estrai)

Rules (method pvl-0.1, documented in METODO.md, legal basis in normativa/PVL.md):
  R1  latest version per CIG: update batches win over monthly files, later files over earlier ones
  R2  universe = latest version with data_pubblicazione >= 2024-01-01 (BDNCP regime, art. 225 c.2 [to verify])
      and not cancelled
  R3  too recent: published less than --lag-days before the newest date in the mirror -> not decidable
      (the result notice may legitimately not exist yet)
  R4  procedures "in adesione ad accordo quadro/convenzione" -> not decidable: in the mirror they have no PVL
      notice at all, the obligation for this kind of CIG must be verified first (R30 of the analisi-spesa-ict sheet)
  R8  CIG series other than the PCP "B" series (e.g. "A": 7,017 «procedura negoziata per affidamenti sotto
      soglia», never in PVL) -> not decidable until the nature of the series is verified
  R5  direct awards under 5,000 EUR -> separate bucket "to verify": transitional regime of the PCP web
      interface, not yet verified
  R6  C1-bis = in universe, decidable, no PVL notice at all (the del. ANAC 529/2025 case)
  R7  C1     = has PVL notices, none of them with documenti_di_gara_link, unless every notice uses a schema
      without the link field (empirically: link share 0% over >= 1,000 CIGs, e.g. A3_6 in-house) -> not applicable
Data columns added in pvl-0.1.1 (no change to the outcome of any CIG; METODO.md «esenzioni per CIG, A4, C7 e C9»):
  C7  c7_window_start   first PVL notice date (CIG publication date when there is no notice)
      c7_window_end_min 1 January of the 6th year after c7_window_start: art. 8 c.3 d.lgs. 33/2013 (5 years from
                        1 January of the following year); the end of the contract execution (art. 85 c.4) is not in
                        the mirror, so this is a lower bound
      c7_in_window      c7_window_end_min after the mirror snapshot: outside the window = data, never a violation
  C9  c9_effective_from first PVL notice date (legal effects run from the BDNCP publication, art. 27 c.1-2)
      c9_link_from      first notice date with documenti_di_gara_link
      c9_status         no_notice | notice_without_link | notice_with_link | not_assessed (derived from the outcome)
Deterministic outputs from pvl-0.1.2 (no change to any outcome or count): `schemas` lists the PVL schemas in
alphabetical order; by_entity.csv takes entity_name and region from the most recent CIG of the entity (published,
then cig); every ranking has a tie-breaker; cig_level0.parquet is ordered by cig. Same inputs, same files.
Outputs in --out (default lavoro/pvl-level0/<cycle>/; an existing run is never overwritten): summary.json with the
sha256 of every input file, by_procedure.csv, by_month.csv, by_entity.csv, by_amount.csv, by_result.csv,
schema_link.csv, cig_level0.parquet (cig_level0.parquet is working data, not published).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

METHOD = "pvl-0.1.2"
SCHEMA = "visibilita-pa.pvl.level0/0.2"
C9_STATUSES = ["no_notice", "notice_without_link", "notice_with_link", "not_assessed"]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def input_hashes(paths: list[str], pvl: Path) -> list[dict]:
    """sha256 and size of every input: the CIG files in R1 order, then link_cig.csv (provenance, PUBLIC-06)."""
    out = [{"role": "cig", "file": Path(x).name, "bytes": Path(x).stat().st_size, "sha256": sha256_file(Path(x))}
           for x in paths]
    out.append({"role": "pvl", "file": Path(pvl).name, "bytes": Path(pvl).stat().st_size, "sha256": sha256_file(Path(pvl))})
    return out


def _files(cig_dir: Path) -> list[tuple[int, str]]:
    monthly = sorted(cig_dir.glob("cig_csv_202[4-9]_*.csv"))
    batches = sorted(cig_dir.glob("20[2-9][0-9][0-1][0-9][0-3][0-9]-cig_csv.csv"))
    return [(i, str(p)) for i, p in enumerate([*monthly, *batches])]


def run(cig_dir: Path, pvl: Path, out: Path, lag_days: int = 90, threads: int = 2, memory: str = "4GB",
        overwrite: bool = False, hash_inputs: bool = True) -> dict:
    import duckdb

    if (out / "summary.json").exists() and not overwrite:
        raise SystemExit(f"{out} already holds a level-0 run (summary.json): choose another --cycle/--out "
                         "(the run read by the Monitor is never overwritten)")
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "tmp"
    tmp.mkdir(exist_ok=True)
    c = duckdb.connect()
    c.execute(f"SET memory_limit='{memory}'; SET threads={threads}; SET preserve_insertion_order=false; "
              f"SET temp_directory='{tmp}'")
    files = _files(cig_dir)
    if not files:
        raise SystemExit(f"no CIG files in {cig_dir}")
    c.execute("CREATE TABLE file_rank(rank INTEGER, path VARCHAR)")
    c.executemany("INSERT INTO file_rank VALUES (?, ?)", files)
    paths = [p for _, p in files]

    # R1: latest version per CIG
    c.execute(f"""CREATE TABLE cig_latest AS
      SELECT * EXCLUDE (rn) FROM (
        SELECT v.*, r.rank, row_number() OVER (PARTITION BY v.cig ORDER BY r.rank DESC) rn
        FROM read_csv({paths}, delim=';', header=true, all_varchar=true, union_by_name=true,
                      ignore_errors=true, filename=true) v
        JOIN file_rank r ON r.path = v.filename
        WHERE v.cig IS NOT NULL AND v.cig <> '')
      WHERE rn = 1""")
    snapshot = c.execute("SELECT max(TRY_CAST(data_pubblicazione AS DATE)) FROM cig_latest").fetchone()[0]

    # PVL notices aggregated per CIG (first notice dates for C7/C9 when the extract has data_pubblicazione)
    pvl_cols = {r[0] for r in c.execute(f"DESCRIBE SELECT * FROM read_csv('{pvl}', header=true, all_varchar=true)").fetchall()}
    day = ("TRY_CAST(left(data_pubblicazione, 10) AS DATE)" if "data_pubblicazione" in pvl_cols else "CAST(NULL AS DATE)")
    c.execute(f"""CREATE TABLE pvl AS
      SELECT cig, count(DISTINCT id_avviso) n_notices, string_agg(DISTINCT codice_scheda, ',' ORDER BY codice_scheda) schemas,
             bool_or(coalesce(documenti_di_gara_link, '') <> '') has_link,
             min({day}) first_notice, min({day}) FILTER (WHERE coalesce(documenti_di_gara_link, '') <> '') first_link_notice
      FROM read_csv('{pvl}', header=true, all_varchar=true) WHERE cig <> '' GROUP BY cig""")
    # R7: schemas without a link field (empirical, documented in the output)
    c.execute("""CREATE TABLE schema_link AS
      SELECT codice_scheda schema, count(DISTINCT cig) cigs,
             count(DISTINCT cig) FILTER (WHERE coalesce(documenti_di_gara_link,'') <> '') with_link
      FROM read_csv('""" + str(pvl) + """', header=true, all_varchar=true) WHERE cig <> '' GROUP BY 1""")
    no_field = [r[0] for r in c.execute(
        "SELECT schema FROM schema_link WHERE with_link = 0 AND cigs >= 1000 ORDER BY 1").fetchall()]
    nf_list = "[" + ", ".join("'" + s.replace("'", "''") + "'" for s in no_field) + "]::VARCHAR[]"

    c.execute(f"""CREATE TABLE u AS
      SELECT l.cig, l.cf_amministrazione_appaltante entity_id, l.denominazione_amministrazione_appaltante entity_name,
        l.tipo_scelta_contraente procedure, l.sezione_regionale region, coalesce(l.ESITO, '') result,
        TRY_CAST(l.data_pubblicazione AS DATE) published,
        TRY_CAST(replace(l.importo_lotto, ',', '.') AS DOUBLE) amount,
        coalesce(l.stato, '') status, coalesce(l.DATA_CANCELLAZIONE, '') cancelled_on,
        p.cig IS NOT NULL in_pvl, coalesce(p.has_link, false) has_link, p.schemas, p.n_notices,
        p.first_notice, p.first_link_notice
      FROM cig_latest l LEFT JOIN pvl p USING (cig)
      WHERE TRY_CAST(l.data_pubblicazione AS DATE) >= DATE '2024-01-01'""")
    c.execute(f"""ALTER TABLE u ADD COLUMN outcome VARCHAR;
      UPDATE u SET outcome = CASE
        WHEN upper(status) = 'CANCELLATO' OR cancelled_on <> '' THEN 'excluded_cancelled'
        WHEN published > DATE '{snapshot}' - INTERVAL {int(lag_days)} DAY THEN 'not_decidable_too_recent'
        WHEN upper(procedure) LIKE '%ADESIONE%' THEN 'not_decidable_framework_adhesion'
        WHEN cig NOT LIKE 'B%' THEN 'not_decidable_non_pcp_series'
        WHEN upper(procedure) = 'AFFIDAMENTO DIRETTO' AND amount < 5000 AND NOT in_pvl THEN 'to_verify_direct_award_under_5k'
        WHEN NOT in_pvl THEN 'C1bis_no_pvl_notice'
        WHEN has_link THEN 'ok_has_link'
        WHEN len(list_filter(string_split(schemas, ','), lambda s: NOT list_contains({nf_list}, s))) = 0
          THEN 'not_applicable_schema_without_link'
        ELSE 'C1_no_link' END""")
    # C7 obligation window and C9 effective date: data columns, they never change the outcome (pvl-0.1.1)
    c.execute(f"""ALTER TABLE u ADD COLUMN c7_window_start DATE; ALTER TABLE u ADD COLUMN c7_window_end_min DATE;
      ALTER TABLE u ADD COLUMN c7_in_window BOOLEAN; ALTER TABLE u ADD COLUMN c9_effective_from DATE;
      ALTER TABLE u ADD COLUMN c9_link_from DATE; ALTER TABLE u ADD COLUMN c9_status VARCHAR;
      UPDATE u SET c7_window_start = coalesce(first_notice, published), c9_effective_from = first_notice,
        c9_link_from = first_link_notice,
        c9_status = CASE outcome WHEN 'C1bis_no_pvl_notice' THEN 'no_notice' WHEN 'C1_no_link' THEN 'notice_without_link'
          WHEN 'ok_has_link' THEN 'notice_with_link' ELSE 'not_assessed' END;
      UPDATE u SET c7_window_end_min = make_date(year(c7_window_start) + 6, 1, 1);
      UPDATE u SET c7_in_window = c7_window_end_min > DATE '{snapshot}'""")
    c.execute("SET preserve_insertion_order=true")  # stable row order: same inputs, same file (pvl-0.1.2)
    c.execute(f"COPY (SELECT * FROM u ORDER BY cig) TO '{out / 'cig_level0.parquet'}' (FORMAT parquet, COMPRESSION zstd)")

    def csv(name, sql):
        c.execute(f"COPY ({sql}) TO '{out / name}' (HEADER)")

    piv = ("count(*) cigs, " + ", ".join(
        f"count(*) FILTER (WHERE outcome = '{o}') {o}" for o in OUTCOMES))
    csv("by_procedure.csv", f"SELECT procedure, {piv} FROM u GROUP BY 1 ORDER BY 2 DESC, 1")
    csv("by_month.csv", f"SELECT strftime(published, '%Y-%m') pub_month, {piv} FROM u GROUP BY 1 ORDER BY 1")
    csv("by_amount.csv", f"""SELECT CASE WHEN amount IS NULL THEN 'n.d.' WHEN amount < 5000 THEN 'a <5k'
        WHEN amount < 40000 THEN 'b 5-40k' WHEN amount < 140000 THEN 'c 40-140k' WHEN amount < 221000 THEN 'd 140-221k'
        WHEN amount < 1000000 THEN 'e 221k-1M' WHEN amount < 5538000 THEN 'f 1-5.5M' ELSE 'g >5.5M' END amount_class,
        {piv} FROM u GROUP BY 1 ORDER BY 1""")
    # name and region of the most recent CIG of the entity (published, then cig): one value, whatever the order
    latest = "coalesce(strftime(published, '%Y-%m-%d'), '') || cig"
    csv("by_entity.csv", f"SELECT entity_id, arg_max(entity_name, {latest}) entity_name, arg_max(region, {latest}) region, "
                         f"{piv} FROM u GROUP BY 1 ORDER BY C1bis_no_pvl_notice + C1_no_link DESC, 1")
    csv("by_result.csv", f"SELECT result, {piv} FROM u GROUP BY 1 ORDER BY 2 DESC, 1")
    csv("schema_link.csv", "SELECT *, round(100.0*with_link/cigs, 1) pct_link FROM schema_link ORDER BY cigs DESC, schema")

    tot = dict(zip(["cigs", *OUTCOMES], c.execute(f"SELECT {piv} FROM u").fetchone()))
    recon = dict(zip(["universe", "in_pvl", "with_link"], c.execute(
        "SELECT count(*), count(*) FILTER (WHERE in_pvl), count(*) FILTER (WHERE has_link) FROM u").fetchone()))
    c7c9 = dict(zip(["in_window", "outside_window", "window_end_min_first", "window_end_min_last", "with_effective_from",
                     "with_link_from"], c.execute(
        """SELECT count(*) FILTER (WHERE c7_in_window), count(*) FILTER (WHERE NOT c7_in_window),
           min(c7_window_end_min), max(c7_window_end_min), count(c9_effective_from), count(c9_link_from) FROM u""").fetchone()))
    c7c9["c9_status"] = dict(c.execute("SELECT c9_status, count(*) FROM u GROUP BY 1 ORDER BY 1").fetchall())
    hashes = input_hashes(paths, pvl) if hash_inputs else []
    summary = {
        "schema": SCHEMA, "method_version": METHOD,
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "inputs": {"cig_files": len(files), "first_file": Path(paths[0]).name, "last_file": Path(paths[-1]).name,
                   "pvl": str(pvl), "pvl_bytes": pvl.stat().st_size, "sha256": hashes},
        "mirror_snapshot_max_published": str(snapshot), "lag_days": lag_days,
        "schemas_without_link_field": no_field,
        "totals": tot,
        "c7_c9": c7c9,
        "reconciliation_with_pvl_analisi_2026_11_04": {
            "this_run": recon,
            "pvl_analisi": {"universe": 3734845, "in_pvl": 2611389, "with_link": 2431252},
            "note": "pvl_analisi takes any_value() per CIG and no cancellation filter; this run takes the latest "
                    "version (R1). Same universe expected; small differences explained in METODO.md"},
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    c.close()
    shutil.rmtree(tmp, ignore_errors=True)  # DuckDB spill files: not an output
    return summary


OUTCOMES = ["ok_has_link", "C1bis_no_pvl_notice", "C1_no_link", "not_applicable_schema_without_link",
            "to_verify_direct_award_under_5k", "not_decidable_framework_adhesion", "not_decidable_non_pcp_series",
            "not_decidable_too_recent",
            "excluded_cancelled"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    home = Path(os.path.expanduser("~"))
    ap.add_argument("--cig-dir", type=Path, default=home / "analisi-spesa-ict" / "lavoro" / "cig_completo")
    ap.add_argument("--pvl", type=Path, default=home / "analisi-spesa-ict" / "lavoro" / "pvl" / "link_cig.csv")
    ap.add_argument("--cycle", help="cycle name, e.g. 2026-12: output in lavoro/pvl-level0/<cycle>/")
    ap.add_argument("--out", type=Path, help="output directory (overrides --cycle)")
    ap.add_argument("--lag-days", type=int, default=90)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--memory", default="4GB")
    a = ap.parse_args(argv)
    if not a.out and not a.cycle:
        ap.error("--cycle or --out is required (lavoro/pvl-level0/cig_level0.parquet, read by the Monitor, "
                 "is never overwritten)")
    out = a.out or Path(__file__).resolve().parents[3] / "lavoro" / "pvl-level0" / a.cycle
    s = run(a.cig_dir, a.pvl, out, a.lag_days, a.threads, a.memory)
    print(json.dumps(s, ensure_ascii=False, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
