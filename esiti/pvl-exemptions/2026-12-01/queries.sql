-- file_rank: 31 CIG files in R1 order

CREATE TABLE l0 AS SELECT * FROM read_parquet('lavoro/pvl-level0/cig_level0.parquet');

CREATE TABLE extra AS SELECT * EXCLUDE (rn) FROM (
        SELECT v.cig, v.numero_gara, v.cig_accordo_quadro, v.oggetto_principale_contratto, v.settore, v.modalita_realizzazione, v.STRUMENTO_SVOLGIMENTO, v.FLAG_URGENZA, v.FLAG_DELEGA, v.TIPO_APPALTO_RISERVATO, v.IPOTESI_COLLEGAMENTO, v.FLAG_PNRR_PNC, v.cod_cpv, v.denominazione_amministrazione_appaltante, v.DATA_COMUNICAZIONE_ESITO, v.stato, row_number() OVER (PARTITION BY v.cig ORDER BY r.rank DESC) rn
        FROM read_csv(['/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_01.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_02.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_03.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_04.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_05.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_06.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_07.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_08.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_09.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_10.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_11.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_12.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_01.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_02.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_03.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_04.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_05.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_06.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_07.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_08.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_09.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_10.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_11.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_12.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260401-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260501-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260601-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260701-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260801-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260901-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20261001-cig_csv.csv'], delim=';', header=true, all_varchar=true, union_by_name=true,
                      ignore_errors=true, filename=true) v
        JOIN file_rank r ON r.path = v.filename
        WHERE v.cig IN (SELECT cig FROM l0 WHERE outcome IN ('C1bis_no_pvl_notice','C1_no_link'))) WHERE rn = 1;

CREATE TABLE notices AS SELECT cig, string_agg(DISTINCT codice_scheda, ',' ORDER BY codice_scheda) schemas_pvl,
        bool_or(coalesce(indirizzo_internet_sa,'') <> '') has_authority_url, bool_or(coalesce(link_eform_ted,'') <> '') has_ted
        FROM read_csv('/home/mxmap.it/analisi-spesa-ict/lavoro/pvl/link_cig.csv', header=true, all_varchar=true) WHERE cig <> '' GROUP BY cig;

CREATE TABLE u AS SELECT l0.cig, l0.entity_id entity_cf, l0.procedure, l0.region, l0.result, l0.published,
        l0.amount, l0.outcome, n.schemas_pvl, n.has_authority_url, n.has_ted, e.* EXCLUDE (cig), CASE WHEN amount IS NULL THEN 'n/a' WHEN amount < 5000 THEN 'a <5k' WHEN amount < 40000 THEN 'b 5-40k'
  WHEN amount < 140000 THEN 'c 40-140k' WHEN amount < 221000 THEN 'd 140-221k' WHEN amount < 1000000 THEN 'e 221k-1M'
  WHEN amount < 5538000 THEN 'f 1M-5.538M' ELSE 'g >=5.538M' END amount_class,
        upper(coalesce(e.denominazione_amministrazione_appaltante, '')) n
        FROM l0 LEFT JOIN extra e USING (cig) LEFT JOIN notices n USING (cig)
        WHERE l0.outcome IN ('C1bis_no_pvl_notice','C1_no_link');

ALTER TABLE u ADD COLUMN entity_kind VARCHAR; UPDATE u SET entity_kind = CASE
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
  ELSE 'unclassified' END;

CREATE TABLE tender AS SELECT e.numero_gara, bool_or(n.cig IS NOT NULL) tender_in_pvl
        FROM (SELECT DISTINCT numero_gara FROM u WHERE coalesce(numero_gara,'') <> '') g
        JOIN (SELECT v.cig, v.numero_gara FROM read_csv(['/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_01.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_02.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_03.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_04.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_05.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_06.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_07.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_08.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_09.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_10.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_11.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2024_12.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_01.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_02.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_03.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_04.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_05.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_06.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_07.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_08.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_09.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_10.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_11.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/cig_csv_2025_12.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260401-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260501-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260601-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260701-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260801-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20260901-cig_csv.csv', '/home/mxmap.it/analisi-spesa-ict/lavoro/cig_completo/20261001-cig_csv.csv'], delim=';', header=true, all_varchar=true,
              union_by_name=true, ignore_errors=true) v) e USING (numero_gara)
        LEFT JOIN notices n ON n.cig = e.cig GROUP BY 1;

ALTER TABLE u ADD COLUMN tender_in_pvl BOOLEAN;
        UPDATE u SET tender_in_pvl = t.tender_in_pvl FROM tender t WHERE u.numero_gara = t.numero_gara;

ALTER TABLE u ADD COLUMN family VARCHAR; UPDATE u SET family = CASE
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
    ELSE 'L7_other_schemas' END END;

-- fam: FAMILIES table from visibilita_pa/products/pvl/exemptions.py

COPY (SELECT u.outcome, u.family, f.status, u.procedure, u.amount_class,
        strftime(u.published, '%Y-%m') pub_month, u.entity_kind, u.region,
        count(*) cigs, count(*) FILTER (WHERE upper(u.result)='AGGIUDICATA') awarded,
        count(*) FILTER (WHERE coalesce(u.result,'')='') no_result
        FROM u JOIN fam f USING (family) GROUP BY ALL ORDER BY ALL) TO 'esiti/pvl-exemptions/2026-12-01/cube.csv' (HEADER);

COPY (SELECT f.cluster, u.family, f.label, f.status, f.basis, count(*) cigs,
        count(*) FILTER (WHERE upper(u.result)='AGGIUDICATA') awarded, count(*) FILTER (WHERE coalesce(u.result,'')='') no_result,
        count(*) FILTER (WHERE u.amount >= 40000) from_40k, round(sum(u.amount)/1e6, 1) amount_meur
        FROM u JOIN fam f USING (family) GROUP BY ALL ORDER BY 2) TO 'esiti/pvl-exemptions/2026-12-01/families.csv' (HEADER);

COPY (SELECT procedure value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_procedure.csv' (HEADER);

COPY (SELECT result value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_result.csv' (HEADER);

COPY (SELECT amount_class value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_amount_class.csv' (HEADER);

COPY (SELECT settore value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_sector.csv' (HEADER);

COPY (SELECT entity_kind value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_entity_kind.csv' (HEADER);

COPY (SELECT region value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_region.csv' (HEADER);

COPY (SELECT strftime(published, '%Y-%m') value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_pub_month.csv' (HEADER);

COPY (SELECT oggetto_principale_contratto value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_contract_object.csv' (HEADER);

COPY (SELECT modalita_realizzazione value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_realisation_mode.csv' (HEADER);

COPY (SELECT coalesce(cig_accordo_quadro,'') <> '' value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_framework_cig_set.csv' (HEADER);

COPY (SELECT left(cod_cpv, 2) value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_cpv_division.csv' (HEADER);

COPY (SELECT schemas_pvl value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_pvl_schemas.csv' (HEADER);

COPY (SELECT coalesce(tender_in_pvl, false) value, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') c1bis, count(*) FILTER (WHERE outcome='C1_no_link') c1 FROM u GROUP BY 1 ORDER BY c1bis + c1 DESC) TO 'esiti/pvl-exemptions/2026-12-01/dim_other_lot_in_pvl.csv' (HEADER);

COPY (SELECT 'C1bis_total' signal, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice') cigs FROM u UNION ALL SELECT 'C1bis_special_sectors' signal, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice' AND upper(settore) LIKE '%SPECIAL%') cigs FROM u UNION ALL SELECT 'C1bis_awarded' signal, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice' AND upper(result)='AGGIUDICATA') cigs FROM u UNION ALL SELECT 'C1bis_no_result' signal, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice' AND result='') cigs FROM u UNION ALL SELECT 'C1bis_framework_cig_set' signal, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice' AND coalesce(cig_accordo_quadro,'')<>'') cigs FROM u UNION ALL SELECT 'C1bis_other_lot_in_pvl' signal, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice' AND tender_in_pvl) cigs FROM u UNION ALL SELECT 'C1bis_urgency' signal, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice' AND upper(coalesce(FLAG_URGENZA,'')) IN ('S','SI','1','TRUE')) cigs FROM u UNION ALL SELECT 'C1bis_delegated' signal, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice' AND upper(coalesce(FLAG_DELEGA,'')) IN ('S','SI','1','TRUE')) cigs FROM u UNION ALL SELECT 'C1bis_reserved' signal, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice' AND coalesce(TIPO_APPALTO_RISERVATO,'')<>'') cigs FROM u UNION ALL SELECT 'C1bis_company_by_name' signal, count(*) FILTER (WHERE outcome='C1bis_no_pvl_notice' AND entity_kind='company') cigs FROM u UNION ALL SELECT 'C1_total' signal, count(*) FILTER (WHERE outcome='C1_no_link') cigs FROM u UNION ALL SELECT 'C1_direct_award' signal, count(*) FILTER (WHERE outcome='C1_no_link' AND upper(procedure)='AFFIDAMENTO DIRETTO') cigs FROM u UNION ALL SELECT 'C1_with_ted_eform' signal, count(*) FILTER (WHERE outcome='C1_no_link' AND has_ted) cigs FROM u UNION ALL SELECT 'C1_with_authority_url' signal, count(*) FILTER (WHERE outcome='C1_no_link' AND has_authority_url) cigs FROM u UNION ALL SELECT 'C1_special_sectors' signal, count(*) FILTER (WHERE outcome='C1_no_link' AND upper(settore) LIKE '%SPECIAL%') cigs FROM u) TO 'esiti/pvl-exemptions/2026-12-01/signals.csv' (HEADER);

CREATE TABLE cig_status AS SELECT u.cig,
        CASE WHEN np THEN 'redacted_natural_person' ELSE u.entity_cf END entity_cf,
        CASE WHEN np THEN 'redacted_natural_person' ELSE coalesce(m.entity_id, u.entity_cf) END entity_id,
        CASE WHEN np THEN 'self' ELSE coalesce(m.relation, 'self') END entity_relation,
        NOT np AND coalesce(m.entity_id, u.entity_cf) IN (SELECT cf FROM inside) in_perimeter,
        u.outcome, u.family, f.status, f.basis hypothesis, strftime(u.published, '%Y-%m') pub_month
        FROM (SELECT *, regexp_full_match(upper(coalesce(entity_cf, '')), '[A-Z]{6}[0-9LMNPQRSTUV]{2}[ABCDEHLMPRST][0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{3}[A-Z]') np FROM u) u
        JOIN fam f USING (family) LEFT JOIN emap m ON m.cf = u.entity_cf;

COPY (SELECT cig, entity_cf, entity_id, entity_relation, in_perimeter, outcome, family, status, hypothesis, pub_month FROM cig_status ORDER BY cig) TO 'esiti/pvl-exemptions/2026-12-01/cig_status.parquet' (FORMAT parquet, COMPRESSION zstd);
