"""Scomposizione dei cluster PVL C1bis_no_pvl_notice e C1_no_link per segnali di esenzione (piano A2, 5/11/2026).

Legge l'esito del livello 0 (cig_level0.parquet) e lo arricchisce con i campi CIG che il livello 0 non porta
(settore, oggetto, modalita' di realizzazione, strumento, flag urgenza/delega/riservato/PNRR, ipotesi di
collegamento, CPV, accordo quadro), prendendo per ogni CIG la versione piu' recente con lo stesso ordine dei
file del livello 0 (R1). Dagli avvisi PVL prende schede e tipologie per CIG e il numero di gara.

Uscite in --out (CSV aggregati, nessun nome di ente):
  dim_<campo>.csv     per ciascun campo: conteggi per esito (C1bis, C1, ok_has_link, altri) e quote
  famiglie_c1bis.csv  combinazioni procedura x settore x classe importo x esito procedura, solo C1-bis
  famiglie_c1.csv     combinazioni procedura x schede x classe importo, solo C1
  segnali.csv         conteggi dei segnali di esenzione usati in normativa/ESENZIONI-PVL.md
  query.sql           tutte le query eseguite, nell'ordine
Uso (server):  nice .venv/bin/python strumenti/pvl_esenzioni.py --level0 lavoro/pvl-level0/cig_level0.parquet \
   --cig-dir ~/analisi-spesa-ict/lavoro/cig_completo --pvl ~/analisi-spesa-ict/lavoro/pvl/link_cig.csv \
   --out lavoro/pvl-esenzioni
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

LOG: list[str] = []


def _files(cig_dir: Path) -> list[tuple[int, str]]:  # stesso ordine di level0._files (R1)
    monthly = sorted(cig_dir.glob("cig_csv_202[4-9]_*.csv"))
    batches = sorted(cig_dir.glob("20[2-9][0-9][0-1][0-9][0-3][0-9]-cig_csv.csv"))
    return [(i, str(p)) for i, p in enumerate([*monthly, *batches])]


EXTRA = ["cig", "numero_gara", "cig_accordo_quadro", "oggetto_principale_contratto", "settore",
         "cod_tipo_scelta_contraente", "modalita_realizzazione", "STRUMENTO_SVOLGIMENTO",
         "MODALITA_INDIZIONE_SPECIALI", "MODALITA_INDIZIONE_SERVIZI", "FLAG_URGENZA", "MOTIVO_URGENZA",
         "FLAG_DELEGA", "FUNZIONI_DELEGATE", "TIPO_APPALTO_RISERVATO", "IPOTESI_COLLEGAMENTO", "CIG_COLLEGAMENTO",
         "FLAG_PNRR_PNC", "cod_cpv", "flag_prevalente", "denominazione_amministrazione_appaltante",
         "DATA_COMUNICAZIONE_ESITO", "stato"]

AMOUNT = """CASE WHEN amount IS NULL THEN 'n.d.' WHEN amount < 5000 THEN 'a <5k' WHEN amount < 40000 THEN 'b 5-40k'
  WHEN amount < 140000 THEN 'c 40-140k' WHEN amount < 221000 THEN 'd 140-221k' WHEN amount < 1000000 THEN 'e 221k-1M'
  WHEN amount < 5538000 THEN 'f 1M-5,538M' ELSE 'g >=5,538M' END"""

# natura dell'ente: euristica sulla denominazione (il mirror CIG non ha un campo natura giuridica)
KIND = r"""CASE
  WHEN regexp_matches(n, '^COMUNE|COMUNE DI |CITTA'' DI |MUNICIPIO|ROMA CAPITALE') THEN 'comune'
  WHEN regexp_matches(n, 'UNIONE (DEI |DI )?COMUNI|COMUNITA'' MONTANA|CONSORZIO .*COMUNI') THEN 'unione/comunita'' montana'
  WHEN regexp_matches(n, 'PROVINCIA|CITTA'' METROPOLITANA|LIBERO CONSORZIO') THEN 'provincia/citta'' metropolitana'
  WHEN regexp_matches(n, '^REGIONE|GIUNTA REGIONALE|CONSIGLIO REGIONALE') THEN 'regione'
  WHEN regexp_matches(n, 'AZIENDA (SANITARIA|OSPEDALIER|U\.?S\.?L|SOCIO)|A\.?S\.?L\.?|\bASL\b|\bASST\b|\bATS\b|\bASP\b|\bAULSS\b|\bULSS\b|\bASUR\b|\bAST\b|\bIRCCS\b|POLICLINICO|OSPEDAL|ESTAR|SORESA|AZIENDA ZERO|SANITA') THEN 'sanita'''
  WHEN regexp_matches(n, 'ISTITUTO COMPRENSIVO|ISTITUTO (DI ISTRUZIONE|D''ISTRUZIONE|TECNICO|PROFESSIONALE|SUPERIORE|OMNICOMPRENSIVO)|LICEO|DIREZIONE DIDATTICA|CIRCOLO DIDATTICO|SCUOLA|\bI\.?C\.?\b|\bIIS\b|\bITIS?\b|CONVITTO|C\.?P\.?I\.?A|CONSERVATORIO|ACCADEMIA DI BELLE') THEN 'scuola/AFAM'
  WHEN regexp_matches(n, 'UNIVERSITA|POLITECNICO|ATENEO|SCUOLA NORMALE|\bSISSA\b|\bIMT\b') THEN 'universita'''
  WHEN regexp_matches(n, 'MINISTERO|PRESIDENZA DEL CONSIGLIO|PREFETTURA|QUESTURA|COMANDO|CARABINIERI|ESERCITO|MARINA|AERONAUTICA|GUARDIA DI FINANZA|POLIZIA|VIGILI DEL FUOCO|AGENZIA DELLE|TRIBUNALE|CORTE D|PROCURA') THEN 'stato/amm. centrali'
  WHEN regexp_matches(n, 'S\.?P\.?A\.?$|S\.?R\.?L\.?$|SOCIETA''|S\.C\.A\.?R\.?L|\bSPA\b|\bSRL\b') THEN 'societa'''
  WHEN regexp_matches(n, 'CONSORZIO|AUTORITA|ENTE|AGENZIA|CAMERA DI COMMERCIO|ISTITUTO|FONDAZIONE|AZIENDA|ORDINE') THEN 'altri enti'
  ELSE 'non classificato' END"""


def run(level0: Path, cig_dir: Path, pvl: Path, out: Path, threads: int, memory: str) -> None:
    import duckdb

    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "tmp"
    tmp.mkdir(exist_ok=True)
    c = duckdb.connect()
    c.execute(f"SET memory_limit='{memory}'; SET threads={threads}; SET preserve_insertion_order=false; "
              f"SET temp_directory='{tmp}'")

    def ex(sql: str):
        LOG.append(sql.strip() + ";")
        return c.execute(sql)

    files = _files(cig_dir)
    c.execute("CREATE TABLE file_rank(rank INTEGER, path VARCHAR)")
    c.executemany("INSERT INTO file_rank VALUES (?, ?)", files)
    LOG.append(f"-- file_rank: {len(files)} file CIG in ordine R1 (mensili 2024-2025, poi lotti AAAAMMGG)")
    paths = [p for _, p in files]
    cols = ", ".join(f"v.{x}" for x in EXTRA)

    ex(f"CREATE TABLE l0 AS SELECT * FROM read_parquet('{level0}')")
    ex(f"""CREATE TABLE extra AS SELECT * EXCLUDE (rn) FROM (
        SELECT {cols}, row_number() OVER (PARTITION BY v.cig ORDER BY r.rank DESC) rn
        FROM read_csv({paths}, delim=';', header=true, all_varchar=true, union_by_name=true,
                      ignore_errors=true, filename=true) v
        JOIN file_rank r ON r.path = v.filename
        WHERE v.cig IN (SELECT cig FROM l0)) WHERE rn = 1""")
    ex(f"""CREATE TABLE notices AS SELECT cig, string_agg(DISTINCT codice_scheda, ',' ORDER BY codice_scheda) schede,
        string_agg(DISTINCT tipologia, ',' ORDER BY tipologia) tipologie,
        bool_or(coalesce(indirizzo_internet_sa,'') <> '') has_sa_url,
        bool_or(coalesce(link_eform_ted,'') <> '') has_ted
        FROM read_csv('{pvl}', header=true, all_varchar=true) WHERE cig <> '' GROUP BY cig""")
    ex(f"""CREATE TABLE u AS SELECT l0.cig, l0.procedure, l0.region, l0.result, l0.published, l0.amount, l0.outcome,
        n.schede, n.tipologie, n.has_sa_url, n.has_ted, e.* EXCLUDE (cig),
        {AMOUNT} amount_class,
        upper(coalesce(e.denominazione_amministrazione_appaltante, '')) n
        FROM l0 LEFT JOIN extra e USING (cig) LEFT JOIN notices n USING (cig)""")
    ex(f"ALTER TABLE u ADD COLUMN entity_kind VARCHAR; UPDATE u SET entity_kind = {KIND}")
    # gara multi-lotto: un altro CIG dello stesso numero_gara ha un avviso PVL
    ex("""CREATE TABLE gara AS SELECT numero_gara, bool_or(schede IS NOT NULL) gara_in_pvl, count(*) lotti
        FROM u WHERE coalesce(numero_gara,'') <> '' GROUP BY 1""")
    ex("""ALTER TABLE u ADD COLUMN gara_in_pvl BOOLEAN; ALTER TABLE u ADD COLUMN lotti INTEGER;
        UPDATE u SET gara_in_pvl = g.gara_in_pvl, lotti = g.lotti FROM gara g WHERE u.numero_gara = g.numero_gara""")

    piv = ("count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, "
           "count(*) FILTER (WHERE outcome='C1_no_link') c1, "
           "count(*) FILTER (WHERE outcome='ok_has_link') ok, count(*) totale, "
           "round(100.0*count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice')/count(*),1) pct_c1bis, "
           "round(100.0*count(*) FILTER (WHERE outcome='C1_no_link')/count(*),1) pct_c1")

    def csv(name: str, sql: str):
        ex(f"COPY ({sql}) TO '{out / name}' (HEADER)")

    dims = {
        "procedura": "procedure", "esito_procedura": "result", "classe_importo": "amount_class",
        "settore": "settore", "natura_ente": "entity_kind", "regione": "region",
        "mese": "strftime(published, '%Y-%m')", "oggetto_contratto": "oggetto_principale_contratto",
        "modalita_realizzazione": "modalita_realizzazione", "strumento": "STRUMENTO_SVOLGIMENTO",
        "indizione_speciali": "MODALITA_INDIZIONE_SPECIALI", "indizione_servizi": "MODALITA_INDIZIONE_SERVIZI",
        "urgenza": "coalesce(FLAG_URGENZA,'') || ' | ' || coalesce(MOTIVO_URGENZA,'')",
        "delega": "coalesce(FLAG_DELEGA,'') || ' | ' || coalesce(FUNZIONI_DELEGATE,'')",
        "appalto_riservato": "TIPO_APPALTO_RISERVATO", "ipotesi_collegamento": "IPOTESI_COLLEGAMENTO",
        "pnrr": "FLAG_PNRR_PNC", "cig_accordo_quadro": "coalesce(cig_accordo_quadro,'') <> ''",
        "cpv_divisione": "left(cod_cpv, 2)", "gara_altro_lotto_in_pvl": "coalesce(gara_in_pvl, false)",
        "schede_pvl": "schede", "tipologie_pvl": "tipologie", "stato_cig": "stato",
        "comunicazione_esito": "coalesce(DATA_COMUNICAZIONE_ESITO,'') <> ''",
    }
    for name, expr in dims.items():
        csv(f"dim_{name}.csv", f"SELECT {expr} valore, {piv} FROM u GROUP BY 1 "
                               "HAVING count(*) FILTER (WHERE outcome IN ('C1bis_no_pvl_notice','C1_no_link')) > 0 "
                               "ORDER BY c1bis + c1 DESC")
    csv("famiglie_c1bis.csv", """SELECT procedure, settore, amount_class, result, count(*) cig,
        round(100.0*count(*)/sum(count(*)) OVER (),2) pct FROM u WHERE outcome='C1bis_no_pvl_notice'
        GROUP BY ALL ORDER BY cig DESC LIMIT 200""")
    csv("famiglie_c1.csv", """SELECT procedure, schede, amount_class, count(*) cig,
        round(100.0*count(*)/sum(count(*)) OVER (),2) pct FROM u WHERE outcome='C1_no_link'
        GROUP BY ALL ORDER BY cig DESC LIMIT 200""")
    csv("c1bis_procedura_x_natura.csv", """SELECT procedure, entity_kind, count(*) cig FROM u
        WHERE outcome='C1bis_no_pvl_notice' GROUP BY ALL ORDER BY cig DESC LIMIT 200""")
    csv("concentrazione_enti.csv", """WITH e AS (SELECT n, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis,
          count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY n)
        SELECT 'C1bis' cluster, k, sum(v) cig FROM (SELECT c1bis v, row_number() OVER (ORDER BY c1bis DESC) r FROM e),
          (VALUES (10),(100),(1000)) t(k) WHERE r <= k GROUP BY ALL
        UNION ALL SELECT 'C1', k, sum(v) FROM (SELECT c1 v, row_number() OVER (ORDER BY c1 DESC) r FROM e),
          (VALUES (10),(100),(1000)) t(k) WHERE r <= k GROUP BY ALL
        UNION ALL SELECT 'enti con C1bis', NULL, count(*) FILTER (WHERE c1bis > 0) FROM e
        UNION ALL SELECT 'enti con C1', NULL, count(*) FILTER (WHERE c1 > 0) FROM e ORDER BY 1, 2""")

    # famiglie a priorita' (ogni CIG di C1bis/C1 in una sola famiglia); ipotesi in normativa/ESENZIONI-PVL.md
    ex("""ALTER TABLE u ADD COLUMN famiglia VARCHAR; UPDATE u SET famiglia = CASE
      WHEN outcome = 'C1bis_no_pvl_notice' THEN CASE
        WHEN coalesce(cig_accordo_quadro,'') <> '' OR upper(modalita_realizzazione) LIKE '%DISCENDENTE DA ACCORDO QUADRO%'
          THEN 'B1 contratto discendente da AQ/convenzione'
        WHEN upper(modalita_realizzazione) LIKE 'SOLA TRACCIABILIT%' THEN 'B2 sola tracciabilita'' (P5)'
        WHEN upper(settore) LIKE '%SPECIAL%' THEN 'B3 settori speciali'
        WHEN upper(procedure) = 'AFFIDAMENTO DIRETTO' THEN 'B4 affidamento diretto >= 5k non da AQ'
        WHEN upper(procedure) LIKE '%SENZA PREVIA%' THEN 'B5 negoziata senza bando'
        WHEN upper(procedure) IN ('PROCEDURA APERTA','PROCEDURA RISTRETTA','PROCEDURA NEGOZIATA PREVIA PUBBLICAZIONE',
             'PROCEDURA DI GARA','DIALOGO COMPETITIVO','PROCEDURA COMPETITIVA CON NEGOZIAZIONE')
          THEN 'B6 procedura con bando'
        ELSE 'B7 altre procedure' END
      WHEN outcome = 'C1_no_link' THEN CASE
        WHEN published < DATE '2024-03-01' THEN 'L1 avvio PCP gen-feb 2024'
        WHEN list_sort(string_split(schede, ',')) = ['NAG'] THEN 'L2 solo scheda NAG'
        WHEN schede LIKE '%A3_6%' THEN 'L3 in house A3_6 con altre schede'
        WHEN regexp_matches(schede, '(^|,)(M1|M2)[^,]*') AND NOT regexp_matches(schede, '(^|,)(AD|A1|A2|P)') THEN 'L4 solo modifiche contrattuali'
        WHEN regexp_matches(schede, '(^|,)AD') THEN 'L5 scheda AD (AD3/AD2_x)'
        WHEN regexp_matches(schede, '(^|,)A2_') AND NOT regexp_matches(schede, '(^|,)P') THEN 'L6 solo esito sotto soglia (A2_x)'
        ELSE 'L7 altre schede' END END""")
    csv("famiglie_ipotesi.csv", """SELECT outcome, famiglia, count(*) cig,
        count(*) FILTER (WHERE upper(result)='AGGIUDICATA') aggiudicata, count(*) FILTER (WHERE result='') esito_vuoto,
        count(*) FILTER (WHERE amount >= 40000) da_40k, round(sum(amount)/1e6,1) importo_meur
        FROM u WHERE famiglia IS NOT NULL GROUP BY ALL ORDER BY 1, 2""")
    csv("famiglie_x_procedura.csv", """SELECT famiglia, procedure, amount_class, result, count(*) cig FROM u
        WHERE famiglia IS NOT NULL GROUP BY ALL ORDER BY famiglia, cig DESC""")
    csv("famiglie_x_natura.csv", """SELECT famiglia, entity_kind, count(*) cig FROM u
        WHERE famiglia IS NOT NULL GROUP BY ALL ORDER BY famiglia, cig DESC""")
    csv("famiglie_x_mese.csv", """SELECT famiglia, strftime(published, '%Y-%m') mese, count(*) cig FROM u
        WHERE famiglia IS NOT NULL GROUP BY ALL ORDER BY famiglia, mese""")
    csv("famiglie_x_segnali.csv", """SELECT famiglia, count(*) cig,
        count(*) FILTER (WHERE coalesce(DATA_COMUNICAZIONE_ESITO,'') <> '') con_data_esito,
        count(*) FILTER (WHERE coalesce(lotti,1) > 1) gara_multilotto,
        count(*) FILTER (WHERE gara_in_pvl) altro_lotto_in_pvl,
        count(*) FILTER (WHERE upper(coalesce(FLAG_URGENZA,'')) = '1') flag_urgenza,
        count(*) FILTER (WHERE FLAG_PNRR_PNC = '1') pnrr,
        count(*) FILTER (WHERE upper(oggetto_principale_contratto) = 'FORNITURE') forniture,
        count(*) FILTER (WHERE left(cod_cpv,2) = '33') cpv33_sanitari
        FROM u WHERE famiglia IS NOT NULL GROUP BY 1 ORDER BY 1""")
    csv("c1_mese_x_scheda.csv", """SELECT strftime(published, '%Y-%m') mese, schede, count(*) cig FROM u
        WHERE outcome='C1_no_link' GROUP BY ALL HAVING count(*) >= 50 ORDER BY 1, 3 DESC""")

    seg = {
        "C1bis totale": "outcome='C1bis_no_pvl_notice'",
        "C1bis settori speciali": "outcome='C1bis_no_pvl_notice' AND upper(settore) LIKE '%SPECIAL%'",
        "C1bis esito AGGIUDICATA": "outcome='C1bis_no_pvl_notice' AND upper(result)='AGGIUDICATA'",
        "C1bis esito vuoto": "outcome='C1bis_no_pvl_notice' AND result=''",
        "C1bis esito non aggiudicata/deserta/revocata": "outcome='C1bis_no_pvl_notice' AND result<>'' AND upper(result)<>'AGGIUDICATA'",
        "C1bis affidamento diretto": "outcome='C1bis_no_pvl_notice' AND upper(procedure)='AFFIDAMENTO DIRETTO'",
        "C1bis AD 5k-40k": "outcome='C1bis_no_pvl_notice' AND upper(procedure)='AFFIDAMENTO DIRETTO' AND amount>=5000 AND amount<40000",
        "C1bis AD >=40k": "outcome='C1bis_no_pvl_notice' AND upper(procedure)='AFFIDAMENTO DIRETTO' AND amount>=40000",
        "C1bis importo n.d. o 0": "outcome='C1bis_no_pvl_notice' AND coalesce(amount,0)=0",
        "C1bis altro lotto della gara in PVL": "outcome='C1bis_no_pvl_notice' AND gara_in_pvl",
        "C1bis cig_accordo_quadro valorizzato": "outcome='C1bis_no_pvl_notice' AND coalesce(cig_accordo_quadro,'')<>''",
        "C1bis ipotesi collegamento valorizzata": "outcome='C1bis_no_pvl_notice' AND coalesce(IPOTESI_COLLEGAMENTO,'')<>''",
        "C1bis urgenza": "outcome='C1bis_no_pvl_notice' AND upper(coalesce(FLAG_URGENZA,'')) IN ('S','SI','1','TRUE')",
        "C1bis procedura in delega": "outcome='C1bis_no_pvl_notice' AND upper(coalesce(FLAG_DELEGA,'')) IN ('S','SI','1','TRUE')",
        "C1bis appalto riservato": "outcome='C1bis_no_pvl_notice' AND coalesce(TIPO_APPALTO_RISERVATO,'')<>''",
        "C1bis negoziata senza bando": "outcome='C1bis_no_pvl_notice' AND upper(procedure) LIKE '%SENZA%PREVIA%'",
        "C1bis società (nome)": "outcome='C1bis_no_pvl_notice' AND entity_kind='societa'''",
        "C1bis stato/amm. centrali (nome)": "outcome='C1bis_no_pvl_notice' AND entity_kind='stato/amm. centrali'",
        "C1bis CPV difesa (35)": "outcome='C1bis_no_pvl_notice' AND left(cod_cpv,2)='35'",
        "C1 totale": "outcome='C1_no_link'",
        "C1 affidamento diretto": "outcome='C1_no_link' AND upper(procedure)='AFFIDAMENTO DIRETTO'",
        "C1 con eForm TED": "outcome='C1_no_link' AND has_ted",
        "C1 con indirizzo internet SA": "outcome='C1_no_link' AND has_sa_url",
        "C1 settori speciali": "outcome='C1_no_link' AND upper(settore) LIKE '%SPECIAL%'",
    }
    rows = " UNION ALL ".join(f"SELECT '{k.replace(chr(39), chr(39)*2)}' segnale, count(*) FILTER (WHERE {v}) cig FROM u"
                              for k, v in seg.items())
    csv("segnali.csv", rows)
    (out / "query.sql").write_text("\n\n".join(LOG) + "\n", encoding="utf-8")
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--level0", type=Path, required=True)
    ap.add_argument("--cig-dir", type=Path, required=True)
    ap.add_argument("--pvl", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--memory", default="8GB")
    a = ap.parse_args(argv)
    run(a.level0, a.cig_dir, a.pvl, a.out, a.threads, a.memory)
    return 0


if __name__ == "__main__":
    sys.exit(main())
