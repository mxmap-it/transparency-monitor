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
Outputs in --out: summary.json, by_procedure.csv, by_month.csv, by_entity.csv, by_amount.csv, cig_level0.parquet
(cig_level0.parquet is working data, not published).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

METHOD = "pvl-0.1"


def _files(cig_dir: Path) -> list[tuple[int, str]]:
    monthly = sorted(cig_dir.glob("cig_csv_202[4-9]_*.csv"))
    batches = sorted(cig_dir.glob("20[2-9][0-9][0-1][0-9][0-3][0-9]-cig_csv.csv"))
    return [(i, str(p)) for i, p in enumerate([*monthly, *batches])]


def run(cig_dir: Path, pvl: Path, out: Path, lag_days: int = 90, threads: int = 2, memory: str = "4GB") -> dict:
    import duckdb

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

    # PVL notices aggregated per CIG
    c.execute(f"""CREATE TABLE pvl AS
      SELECT cig, count(DISTINCT id_avviso) n_notices, string_agg(DISTINCT codice_scheda, ',') schemas,
             bool_or(coalesce(documenti_di_gara_link, '') <> '') has_link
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
        p.cig IS NOT NULL in_pvl, coalesce(p.has_link, false) has_link, p.schemas, p.n_notices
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
    c.execute(f"COPY (SELECT * FROM u) TO '{out / 'cig_level0.parquet'}' (FORMAT parquet, COMPRESSION zstd)")

    def csv(name, sql):
        c.execute(f"COPY ({sql}) TO '{out / name}' (HEADER)")

    piv = ("count(*) cigs, " + ", ".join(
        f"count(*) FILTER (WHERE outcome = '{o}') {o}" for o in OUTCOMES))
    csv("by_procedure.csv", f"SELECT procedure, {piv} FROM u GROUP BY 1 ORDER BY 2 DESC")
    csv("by_month.csv", f"SELECT strftime(published, '%Y-%m') pub_month, {piv} FROM u GROUP BY 1 ORDER BY 1")
    csv("by_amount.csv", f"""SELECT CASE WHEN amount IS NULL THEN 'n.d.' WHEN amount < 5000 THEN 'a <5k'
        WHEN amount < 40000 THEN 'b 5-40k' WHEN amount < 140000 THEN 'c 40-140k' WHEN amount < 221000 THEN 'd 140-221k'
        WHEN amount < 1000000 THEN 'e 221k-1M' WHEN amount < 5538000 THEN 'f 1-5.5M' ELSE 'g >5.5M' END amount_class,
        {piv} FROM u GROUP BY 1 ORDER BY 1""")
    csv("by_entity.csv", f"SELECT entity_id, any_value(entity_name) entity_name, any_value(region) region, {piv} "
                         "FROM u GROUP BY 1 ORDER BY C1bis_no_pvl_notice + C1_no_link DESC")
    csv("by_result.csv", f"SELECT result, {piv} FROM u GROUP BY 1 ORDER BY 2 DESC")
    csv("schema_link.csv", "SELECT *, round(100.0*with_link/cigs, 1) pct_link FROM schema_link ORDER BY cigs DESC")

    tot = dict(zip(["cigs", *OUTCOMES], c.execute(f"SELECT {piv} FROM u").fetchone()))
    recon = dict(zip(["universe", "in_pvl", "with_link"], c.execute(
        "SELECT count(*), count(*) FILTER (WHERE in_pvl), count(*) FILTER (WHERE has_link) FROM u").fetchone()))
    summary = {
        "schema": "visibilita-pa.pvl.level0/0.1", "method_version": METHOD,
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "inputs": {"cig_files": len(files), "first_file": Path(paths[0]).name, "last_file": Path(paths[-1]).name,
                   "pvl": str(pvl), "pvl_bytes": pvl.stat().st_size},
        "mirror_snapshot_max_published": str(snapshot), "lag_days": lag_days,
        "schemas_without_link_field": no_field,
        "totals": tot,
        "reconciliation_with_pvl_analisi_2026_11_04": {
            "this_run": recon,
            "pvl_analisi": {"universe": 3734845, "in_pvl": 2611389, "with_link": 2431252},
            "note": "pvl_analisi takes any_value() per CIG and no cancellation filter; this run takes the latest "
                    "version (R1). Same universe expected; small differences explained in METODO.md"},
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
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
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[3] / "lavoro" / "pvl-level0")
    ap.add_argument("--lag-days", type=int, default=90)
    ap.add_argument("--threads", type=int, default=2)
    a = ap.parse_args(argv)
    s = run(a.cig_dir, a.pvl, a.out, a.lag_days, a.threads)
    print(json.dumps(s, ensure_ascii=False, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
