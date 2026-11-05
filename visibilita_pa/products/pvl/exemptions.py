"""PVL level 0 — exemption analysis of C1bis_no_pvl_notice and C1_no_link (plan A2; decisions/pvl-0.2.md). No network.

Every CIG of the two clusters gets exactly ONE family (first matching rule, fixed order) and every family has an
exemption status taken from FAMILIES below (the status is a PROPOSAL until Fabio decides: see decisions/pvl-0.2.md).
Input: cig_level0.parquet (products/pvl/level0.py), the CIG mirror files (latest version per CIG, same file rank as
level0 rule R1) and the PVL notices (link_cig.csv). Mirror column names (settore, modalita_realizzazione, ...) are
the source's own and are kept as they are.

Outputs in --out (aggregates only, no entity names):
  summary.json             totals, method version, input sha256, per family and per exemption status
  cube.csv                 drilldown cube: outcome x family x status x procedure x amount_class x pub_month x
                           entity_kind x region -> cigs, awarded, no_result (feeds the dashboard «exemptions»)
  families.csv             per family: cigs, awarded, no_result, from_40k, amount_meur
  signals.csv              counts of the single exemption signals (ESENZIONI-PVL.md)
  dim_<field>.csv          one-dimensional breakdowns by outcome
  queries.sql              every query executed, in order (reproducibility)
Run (server): nice .venv/bin/python -m visibilita_pa.products.pvl.exemptions
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

METHOD = "pvl-0.1+exemptions-0.1"

# family id -> (cluster, Italian label for the UI, proposed exemption status, basis in normativa/ESENZIONI-PVL.md)
# status: exempt_verified [V] | exempt_interpretation [I] | not_decidable | system_defect | candidate_non_compliance
FAMILIES = {
    "B1_framework_call_off": ("C1bis", "contratto discendente da accordo quadro/convenzione", "exempt_interpretation", "E2"),
    "B2_traceability_only": ("C1bis", "sola tracciabilità (P5)", "exempt_interpretation", "E3"),
    "B3_special_sectors": ("C1bis", "settori speciali", "not_decidable", "E9"),
    "B4_direct_award_from_5k": ("C1bis", "affidamento diretto ≥ 5.000 € non da accordo quadro", "candidate_non_compliance", "E1 (soglia)"),
    "B5_negotiated_no_notice": ("C1bis", "negoziata senza bando", "not_decidable", "E7, E8"),
    "B6_procedure_with_notice": ("C1bis", "procedura con bando", "candidate_non_compliance", "E8, E15"),
    "B7_other_procedures": ("C1bis", "altre procedure", "not_decidable", "E4, E5"),
    "L1_pcp_startup_2024": ("C1", "avvio PCP gennaio-febbraio 2024", "system_defect", "E10"),
    "L2_nag_only": ("C1", "solo scheda NAG", "exempt_interpretation", "E11"),
    "L3_in_house_mixed": ("C1", "in house A3_6 con altre schede", "not_decidable", "E6"),
    "L4_modifications_only": ("C1", "solo modifiche contrattuali", "not_decidable", "E12"),
    "L5_direct_award_notice": ("C1", "scheda AD (AD3/AD2_x)", "candidate_non_compliance", "E1 (soglia)"),
    "L6_award_below_threshold_only": ("C1", "solo esito sotto soglia (A2_x)", "candidate_non_compliance", "del. 263 art. 4.1"),
    "L7_other_schemas": ("C1", "altre schede", "not_decidable", "—"),
}

FAMILY_SQL = """CASE
  WHEN outcome = 'C1bis_no_pvl_notice' THEN CASE
    WHEN coalesce(cig_accordo_quadro,'') <> '' OR upper(modalita_realizzazione) LIKE '%DISCENDENTE DA ACCORDO QUADRO%'
      THEN 'B1_framework_call_off'
    WHEN upper(modalita_realizzazione) LIKE 'SOLA TRACCIABILIT%' THEN 'B2_traceability_only'
    WHEN upper(settore) LIKE '%SPECIAL%' THEN 'B3_special_sectors'
    WHEN upper(procedure) = 'AFFIDAMENTO DIRETTO' THEN 'B4_direct_award_from_5k'
    WHEN upper(procedure) LIKE '%SENZA PREVIA%' THEN 'B5_negotiated_no_notice'
    WHEN upper(procedure) IN ('PROCEDURA APERTA','PROCEDURA RISTRETTA','PROCEDURA NEGOZIATA PREVIA PUBBLICAZIONE',
         'PROCEDURA DI GARA','DIALOGO COMPETITIVO','PROCEDURA COMPETITIVA CON NEGOZIAZIONE') THEN 'B6_procedure_with_notice'
    ELSE 'B7_other_procedures' END
  WHEN outcome = 'C1_no_link' THEN CASE
    WHEN published < DATE '2024-03-01' THEN 'L1_pcp_startup_2024'
    WHEN list_sort(string_split(schemas_pvl, ',')) = ['NAG'] THEN 'L2_nag_only'
    WHEN schemas_pvl LIKE '%A3_6%' THEN 'L3_in_house_mixed'
    WHEN regexp_matches(schemas_pvl, '(^|,)(M1|M2)[^,]*') AND NOT regexp_matches(schemas_pvl, '(^|,)(AD|A1|A2|P)')
      THEN 'L4_modifications_only'
    WHEN regexp_matches(schemas_pvl, '(^|,)AD') THEN 'L5_direct_award_notice'
    WHEN regexp_matches(schemas_pvl, '(^|,)A2_') AND NOT regexp_matches(schemas_pvl, '(^|,)P') THEN 'L6_award_below_threshold_only'
    ELSE 'L7_other_schemas' END END"""

EXTRA = ["cig", "numero_gara", "cig_accordo_quadro", "oggetto_principale_contratto", "settore",
         "modalita_realizzazione", "STRUMENTO_SVOLGIMENTO", "FLAG_URGENZA", "FLAG_DELEGA", "TIPO_APPALTO_RISERVATO",
         "IPOTESI_COLLEGAMENTO", "FLAG_PNRR_PNC", "cod_cpv", "denominazione_amministrazione_appaltante",
         "DATA_COMUNICAZIONE_ESITO", "stato"]

AMOUNT_CLASS = """CASE WHEN amount IS NULL THEN 'n/a' WHEN amount < 5000 THEN 'a <5k' WHEN amount < 40000 THEN 'b 5-40k'
  WHEN amount < 140000 THEN 'c 40-140k' WHEN amount < 221000 THEN 'd 140-221k' WHEN amount < 1000000 THEN 'e 221k-1M'
  WHEN amount < 5538000 THEN 'f 1M-5.538M' ELSE 'g >=5.538M' END"""

# entity kind: heuristic on the contracting authority name (the CIG mirror has no legal-nature field)
ENTITY_KIND = r"""CASE
  WHEN regexp_matches(n, '^COMUNE|COMUNE DI |CITTA'' DI |MUNICIPIO|ROMA CAPITALE') THEN 'municipality'
  WHEN regexp_matches(n, 'UNIONE (DEI |DI )?COMUNI|COMUNITA'' MONTANA|CONSORZIO .*COMUNI') THEN 'union_of_municipalities'
  WHEN regexp_matches(n, 'PROVINCIA|CITTA'' METROPOLITANA|LIBERO CONSORZIO') THEN 'province_metro_city'
  WHEN regexp_matches(n, '^REGIONE|GIUNTA REGIONALE|CONSIGLIO REGIONALE') THEN 'region'
  WHEN regexp_matches(n, 'AZIENDA (SANITARIA|OSPEDALIER|U\.?S\.?L|SOCIO)|A\.?S\.?L\.?|\bASL\b|\bASST\b|\bATS\b|\bASP\b|\bAULSS\b|\bULSS\b|\bASUR\b|\bAST\b|\bIRCCS\b|POLICLINICO|OSPEDAL|ESTAR|SORESA|AZIENDA ZERO|SANITA') THEN 'health'
  WHEN regexp_matches(n, 'ISTITUTO COMPRENSIVO|ISTITUTO (DI ISTRUZIONE|D''ISTRUZIONE|TECNICO|PROFESSIONALE|SUPERIORE|OMNICOMPRENSIVO)|LICEO|DIREZIONE DIDATTICA|CIRCOLO DIDATTICO|SCUOLA|\bI\.?C\.?\b|\bIIS\b|\bITIS?\b|CONVITTO|C\.?P\.?I\.?A|CONSERVATORIO|ACCADEMIA DI BELLE') THEN 'school'
  WHEN regexp_matches(n, 'UNIVERSITA|POLITECNICO|ATENEO|SCUOLA NORMALE|\bSISSA\b|\bIMT\b') THEN 'university'
  WHEN regexp_matches(n, 'MINISTERO|PRESIDENZA DEL CONSIGLIO|PREFETTURA|QUESTURA|COMANDO|CARABINIERI|ESERCITO|MARINA|AERONAUTICA|GUARDIA DI FINANZA|POLIZIA|VIGILI DEL FUOCO|AGENZIA DELLE|TRIBUNALE|CORTE D|PROCURA') THEN 'central_state'
  WHEN regexp_matches(n, 'S\.?P\.?A\.?$|S\.?R\.?L\.?$|SOCIETA''|S\.C\.A\.?R\.?L|\bSPA\b|\bSRL\b') THEN 'company'
  WHEN regexp_matches(n, 'CONSORZIO|AUTORITA|ENTE|AGENZIA|CAMERA DI COMMERCIO|ISTITUTO|FONDAZIONE|AZIENDA|ORDINE') THEN 'other_body'
  ELSE 'unclassified' END"""

SIGNALS = {
    "C1bis_total": "outcome='C1bis_no_pvl_notice'",
    "C1bis_special_sectors": "outcome='C1bis_no_pvl_notice' AND upper(settore) LIKE '%SPECIAL%'",
    "C1bis_awarded": "outcome='C1bis_no_pvl_notice' AND upper(result)='AGGIUDICATA'",
    "C1bis_no_result": "outcome='C1bis_no_pvl_notice' AND result=''",
    "C1bis_framework_cig_set": "outcome='C1bis_no_pvl_notice' AND coalesce(cig_accordo_quadro,'')<>''",
    "C1bis_other_lot_in_pvl": "outcome='C1bis_no_pvl_notice' AND tender_in_pvl",
    "C1bis_urgency": "outcome='C1bis_no_pvl_notice' AND upper(coalesce(FLAG_URGENZA,'')) IN ('S','SI','1','TRUE')",
    "C1bis_delegated": "outcome='C1bis_no_pvl_notice' AND upper(coalesce(FLAG_DELEGA,'')) IN ('S','SI','1','TRUE')",
    "C1bis_reserved": "outcome='C1bis_no_pvl_notice' AND coalesce(TIPO_APPALTO_RISERVATO,'')<>''",
    "C1bis_company_by_name": "outcome='C1bis_no_pvl_notice' AND entity_kind='company'",
    "C1_total": "outcome='C1_no_link'",
    "C1_direct_award": "outcome='C1_no_link' AND upper(procedure)='AFFIDAMENTO DIRETTO'",
    "C1_with_ted_eform": "outcome='C1_no_link' AND has_ted",
    "C1_with_authority_url": "outcome='C1_no_link' AND has_authority_url",
    "C1_special_sectors": "outcome='C1_no_link' AND upper(settore) LIKE '%SPECIAL%'",
}

DIMENSIONS = {
    "procedure": "procedure", "result": "result", "amount_class": "amount_class", "sector": "settore",
    "entity_kind": "entity_kind", "region": "region", "pub_month": "strftime(published, '%Y-%m')",
    "contract_object": "oggetto_principale_contratto", "realisation_mode": "modalita_realizzazione",
    "framework_cig_set": "coalesce(cig_accordo_quadro,'') <> ''", "cpv_division": "left(cod_cpv, 2)",
    "pvl_schemas": "schemas_pvl", "other_lot_in_pvl": "coalesce(tender_in_pvl, false)",
}


def file_rank(cig_dir: Path) -> list[tuple[int, str]]:
    """Same order as level0 rule R1: monthly files, then dated update batches (latest wins)."""
    monthly = sorted(cig_dir.glob("cig_csv_202[4-9]_*.csv"))
    batches = sorted(cig_dir.glob("20[2-9][0-9][0-1][0-9][0-3][0-9]-cig_csv.csv"))
    return [(i, str(p)) for i, p in enumerate([*monthly, *batches])]


def sha256_of(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def run(level0: Path, cig_dir: Path, pvl: Path, out: Path, threads: int = 3, memory: str = "8GB") -> dict:
    import duckdb

    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "tmp"
    tmp.mkdir(exist_ok=True)
    log: list[str] = []
    c = duckdb.connect()
    c.execute(f"SET memory_limit='{memory}'; SET threads={threads}; SET preserve_insertion_order=false; "
              f"SET temp_directory='{tmp}'")

    def ex(sql: str):
        log.append(sql.strip() + ";")
        return c.execute(sql)

    def copy(name: str, sql: str):
        ex(f"COPY ({sql}) TO '{out / name}' (HEADER)")

    files = file_rank(cig_dir)
    c.execute("CREATE TABLE file_rank(rank INTEGER, path VARCHAR)")
    c.executemany("INSERT INTO file_rank VALUES (?, ?)", files)
    log.append(f"-- file_rank: {len(files)} CIG files in R1 order")
    paths = [p for _, p in files]
    cols = ", ".join(f"v.{x}" for x in EXTRA)
    ex(f"CREATE TABLE l0 AS SELECT * FROM read_parquet('{level0}')")
    ex(f"""CREATE TABLE extra AS SELECT * EXCLUDE (rn) FROM (
        SELECT {cols}, row_number() OVER (PARTITION BY v.cig ORDER BY r.rank DESC) rn
        FROM read_csv({paths}, delim=';', header=true, all_varchar=true, union_by_name=true,
                      ignore_errors=true, filename=true) v
        JOIN file_rank r ON r.path = v.filename
        WHERE v.cig IN (SELECT cig FROM l0 WHERE outcome IN ('C1bis_no_pvl_notice','C1_no_link'))) WHERE rn = 1""")
    ex(f"""CREATE TABLE notices AS SELECT cig, string_agg(DISTINCT codice_scheda, ',' ORDER BY codice_scheda) schemas_pvl,
        bool_or(coalesce(indirizzo_internet_sa,'') <> '') has_authority_url, bool_or(coalesce(link_eform_ted,'') <> '') has_ted
        FROM read_csv('{pvl}', header=true, all_varchar=true) WHERE cig <> '' GROUP BY cig""")
    ex(f"""CREATE TABLE u AS SELECT l0.cig, l0.procedure, l0.region, l0.result, l0.published, l0.amount, l0.outcome,
        n.schemas_pvl, n.has_authority_url, n.has_ted, e.* EXCLUDE (cig), {AMOUNT_CLASS} amount_class,
        upper(coalesce(e.denominazione_amministrazione_appaltante, '')) n
        FROM l0 LEFT JOIN extra e USING (cig) LEFT JOIN notices n USING (cig)
        WHERE l0.outcome IN ('C1bis_no_pvl_notice','C1_no_link')""")
    ex(f"ALTER TABLE u ADD COLUMN entity_kind VARCHAR; UPDATE u SET entity_kind = {ENTITY_KIND}")
    # multi-lot tender: another CIG of the same numero_gara has a PVL notice (lookup over ALL level-0 CIGs)
    ex(f"""CREATE TABLE tender AS SELECT e.numero_gara, bool_or(n.cig IS NOT NULL) tender_in_pvl
        FROM (SELECT DISTINCT numero_gara FROM u WHERE coalesce(numero_gara,'') <> '') g
        JOIN (SELECT v.cig, v.numero_gara FROM read_csv({paths}, delim=';', header=true, all_varchar=true,
              union_by_name=true, ignore_errors=true) v) e USING (numero_gara)
        LEFT JOIN notices n ON n.cig = e.cig GROUP BY 1""")
    ex("""ALTER TABLE u ADD COLUMN tender_in_pvl BOOLEAN;
        UPDATE u SET tender_in_pvl = t.tender_in_pvl FROM tender t WHERE u.numero_gara = t.numero_gara""")
    ex(f"ALTER TABLE u ADD COLUMN family VARCHAR; UPDATE u SET family = {FAMILY_SQL}")
    c.execute("CREATE TABLE fam(family VARCHAR, cluster VARCHAR, label VARCHAR, status VARCHAR, basis VARCHAR)")
    c.executemany("INSERT INTO fam VALUES (?, ?, ?, ?, ?)", [(k, *v) for k, v in FAMILIES.items()])
    log.append("-- fam: FAMILIES table from visibilita_pa/products/pvl/exemptions.py")

    copy("cube.csv", """SELECT u.outcome, u.family, f.status, u.procedure, u.amount_class,
        strftime(u.published, '%Y-%m') pub_month, u.entity_kind, u.region,
        count(*) cigs, count(*) FILTER (WHERE upper(u.result)='AGGIUDICATA') awarded,
        count(*) FILTER (WHERE coalesce(u.result,'')='') no_result
        FROM u JOIN fam f USING (family) GROUP BY ALL ORDER BY ALL""")
    copy("families.csv", """SELECT f.cluster, u.family, f.label, f.status, f.basis, count(*) cigs,
        count(*) FILTER (WHERE upper(u.result)='AGGIUDICATA') awarded, count(*) FILTER (WHERE coalesce(u.result,'')='') no_result,
        count(*) FILTER (WHERE u.amount >= 40000) from_40k, round(sum(u.amount)/1e6, 1) amount_meur
        FROM u JOIN fam f USING (family) GROUP BY ALL ORDER BY 2""")
    piv = ("count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1")
    for name, expr in DIMENSIONS.items():
        copy(f"dim_{name}.csv", f"SELECT {expr} value, {piv} FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC")
    copy("signals.csv", " UNION ALL ".join(f"SELECT '{k}' signal, count(*) FILTER (WHERE {v}) cigs FROM u"
                                           for k, v in SIGNALS.items()))
    totals = dict(c.execute("SELECT outcome, count(*) FROM u GROUP BY 1").fetchall())
    by_status = dict(c.execute("SELECT f.status, count(*) FROM u JOIN fam f USING (family) GROUP BY 1 ORDER BY 1").fetchall())
    by_family = dict(c.execute("SELECT family, count(*) FROM u GROUP BY 1 ORDER BY 1").fetchall())
    unassigned = c.execute("SELECT count(*) FROM u WHERE family IS NULL OR family NOT IN (SELECT family FROM fam)").fetchone()[0]
    summary = {"schema": "visibilita-pa.pvl.exemptions/0.1", "method_version": METHOD,
               "families_status": "proposed (decisions/pvl-0.2.md)", "totals": totals, "by_status": by_status,
               "by_family": by_family, "unassigned": unassigned,
               "inputs": {"level0": {"path": str(level0), "sha256": sha256_of(level0)},
                          "pvl": {"path": str(pvl), "bytes": pvl.stat().st_size},
                          "cig_files": len(files)}}
    (out / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "queries.sql").write_text("\n\n".join(log) + "\n", encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)
    return summary


def main(argv=None) -> int:
    root = Path(__file__).resolve().parents[3]
    home = Path(os.path.expanduser("~"))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--level0", type=Path, default=root / "lavoro" / "pvl-level0" / "cig_level0.parquet")
    ap.add_argument("--cig-dir", type=Path, default=home / "analisi-spesa-ict" / "lavoro" / "cig_completo")
    ap.add_argument("--pvl", type=Path, default=home / "analisi-spesa-ict" / "lavoro" / "pvl" / "link_cig.csv")
    ap.add_argument("--out", type=Path, default=root / "lavoro" / "pvl-exemptions")
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--memory", default="8GB")
    a = ap.parse_args(argv)
    print(json.dumps(run(a.level0, a.cig_dir, a.pvl, a.out, a.threads, a.memory), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
