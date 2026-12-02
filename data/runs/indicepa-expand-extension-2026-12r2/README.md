# indicepa-expand — enti che dovrebbero stare in IndicePA (dicembre 2026, metodo 0.5.2)

Organizzazioni che risultano stazioni appaltanti nel registro ANAC (L. 190/2012) ma non sono in IndicePA, e che secondo il criterio del metodo `indicepa-expand-extension-0.5.2` dovrebbero esserci, con il motivo. Le organizzazioni non incluse sono in `not-included.csv`, ciascuna con il suo motivo e la regola che l'ha deciso. Persone fisiche e imprese individuali non sono amministrazioni: sono tra le non incluse, con i dati originali e il loro motivo, e fuori dal conteggio delle organizzazioni. Le articolazioni di enti già in IndicePA o di enti autonomi (reparti, comandi, questure, uffici giudiziari, uffici scolastici, scuole annesse ai convitti…) non sono enti a sé; le organizzazioni soppresse o accorpate hanno il successore in IndicePA.

- **run_id**: `indicepa-expand-extension-2026-12r2`; run di confronto: `indicepa-expand-extension-2026-11` (metodo 0.4, invariato)
- **Sostituisce**: `indicepa-expand-extension-2026-12r1` (metodo 0.5.1, pubblicato e lasciato com'è): elenco per CF delle righe che cambiano in `changes-from-2026-12r1.csv`
- **Metodo**: `indicepa-expand-extension-0.5.2` (METODO.md del repo del codice, sezione «Estensione di IndicePA»; decisione `decisions/indicepa-expand-pruning-2026-12-01.md`; commit `cf9ddf6`)
- **Dati aggiornati al**: 2026-11-26T13:49:38Z
- **Licenza**: CC BY 4.0 — citare «Transparency Monitor»
- **Stato giuridico**: classificazione **proposta**, in attesa della validazione giuridica (R2.5); non è un accertamento.

## Conteggi

- codici fiscali in indicepa-expand: 6933; organizzazioni esaminate: 6932; righe che non sono organizzazioni (persone fisiche, imprese individuali): 1
- **incluse: 966**
  - `public_control_mef`: 725
  - `public_administration_category`: 199
  - `public_economic_entity_category`: 42
- non incluse: 5967
  - `office_of_ipa_entity`: 1873
  - `office_of_autonomous_entity`: 621
  - `already_in_ipa`: 89
  - `merged_into_ipa_entity`: 1736
  - `ceased`: 400
  - `listed_company`: 10
  - `minority_stake`: 84
  - `private_law_body`: 32
  - `no_public_control_evidence`: 652
  - `undetermined_category`: 469
  - `natural_person`: 0
  - `individual_enterprise`: 1
- incluse con almeno una segnalazione da verificare: 152

## Cosa cambia rispetto al run 0.4

- organizzazioni con un motivo diverso: 2574; con l'esito cambiato: 1823 (da incluse a non incluse 1812, da non incluse a incluse 10); CF nuovi 1, non più presenti 0
- elenco per CF in `changes-from-2026-11.csv`; per regola:

| regola | righe cambiate |
|---|---:|
| `school_ipa_history` | 827 |
| `school_mim_website` | 367 |
| `school_type_only` | 238 |
| `municipality_merged` | 216 |
| `school_mim_name` | 178 |
| `health_reform` | 87 |
| `justice_office` | 74 |
| `chamber_of_commerce_merged` | 71 |
| `ipa_cancelled_body` | 64 |
| `police_l190_host` | 64 |
| `armed_forces_l190_host` | 63 |
| `fire_brigade_l190_host` | 57 |
| `school_office_mim` | 49 |
| `private_law_body_mef` | 32 |
| `local_body_suppressed` | 27 |
| `culture_office` | 25 |
| `office_autonomous_override` | 21 |
| `municipality_other_cf` | 17 |
| `health_office` | 11 |
| `port_authority_merged` | 11 |
| `student_aid_merged` | 10 |
| `ipa_registered_after_reconcile` | 9 |
| `ministry_office_other` | 7 |
| `school_regional_office` | 7 |
| `transport_office` | 7 |
| `defence_joint_l190` | 6 |
| `state_body_suppressed` | 6 |
| `listed_instruments` | 5 |
| `school_annexed_to_boarding` | 5 |
| `coast_guard_l190_host` | 2 |
| `legal_person_by_law` | 2 |
| `professional_order_merged` | 2 |
| `armed_forces_unit_at_ministry` | 1 |
| `carabinieri_l190_host` | 1 |
| `defence_industries_site` | 1 |
| `finance_guard_l190_host` | 1 |
| `individual_enterprise_source` | 1 |
| `professional_order_in_ipa` | 1 |
| `professional_order_include` | 1 |

## Cosa cambia rispetto al run `indicepa-expand-extension-2026-12r1` (metodo 0.5.1)

Il run 0.5.1 resta pubblicato e immutabile; questo run lo sostituisce (decisione `decisions/indicepa-expand-pruning-2026-12-01.md`, sezione «Versione 0.5.2»).

- righe che cambiano: 61 (motivo 61, solo ente di riferimento 0); esito cambiato 20: da incluse a non incluse 10, da non incluse a incluse 9
- elenco per CF, con l'ente di riferimento prima e dopo, in `changes-from-2026-12r1.csv`; per regola:

| regola | righe |
|---|---:|
| `school_office_mim` | 34 |
| `office_autonomous_override` | 17 |
| `school_regional_office` | 7 |
| `legal_person_by_law` | 2 |
| `individual_enterprise_source` | 1 |

## Regole e fonti

Ogni riga ha la regola che ha deciso il motivo (`rule_id`) e la prova (`rule_evidence`). Le regole, con le fonti (URL, data, sha256 della copia congelata), sono nel manifest, chiave `rules`.

| regola | righe | che cosa fa | fonti |
|---|---:|---|---|
| `office_ipa_sfe` | 1636 | Articolazione da SFE (IndicePA): Il CF fattura come unità organizzativa di un ente IPA (dataset SFE): è un ufficio di quell'ente. | `ipa_sfe`, `ipa_enti`, `dm_55_2013_art1`, `dm_55_2013_art3` |
| `office_override` | 40 | Articolazione da eccezione rivista a mano: Riga `aggregate` di office_overrides.csv, con il motivo per riga. | `office_overrides` |
| `office_autonomous_override` | 444 | Unità di un ente autonomo (eccezione rivista): Riga di office_overrides.csv che somma il CF a un ente autonomo (corpo, forza armata, istituto MiC, ufficio scolastico regionale), con il motivo e la fonte per riga. | `office_overrides`, `ipa_sfe` |
| `ipa_reconcile` | 3 | Già in IndicePA (riconciliazione): Alla riconciliazione con il dump IPA dell'11/11/2026 il CF risulta già iscritto. | `ipa_enti`, `expand_db` |
| `individual_enterprise_source` | 1 | Impresa individuale: 0.5.2: natura giuridica «imprese individuali» nel registro ANAC o in AUSA: non è un'amministrazione; riga pubblicata con i dati originali, fuori dal conteggio delle organizzazioni; il motivo che il criterio darebbe è in other_reasons. | `anac_l190`, `ausa`, `expand_db` |
| `ceased_ausa_mef` | 79 | Cessato in AUSA o nel MEF: Registrazione AUSA «CESSATO» o stato cessato nel censimento MEF 2023. | `ausa`, `mef_2023` |
| `mef_public_control` | 725 | Controllo pubblico (MEF 2023): Controllo dichiarato o quote dirette pubbliche oltre il 50% nel censimento MEF; confermato sul sito. | `mef_2023`, `site_crawl` |
| `category_public_administration` | 180 | Categoria di amministrazione pubblica: Categoria del registro ANAC tra enti pubblici non economici, amministrazioni pubbliche, comuni, unioni, scuole, enti ospedalieri. | `anac_l190`, `ausa` |
| `category_public_economic_entity` | 42 | Categoria di ente pubblico economico: Categoria del registro ANAC «enti pubblici economici». | `anac_l190`, `ausa` |
| `mef_listed` | 5 | Società quotata (azioni, MEF 2023): Emittente di azioni quotate secondo il MEF. | `mef_2023` |
| `mef_minority` | 84 | Partecipazione di minoranza (MEF 2023): Partecipata senza controllo pubblico secondo il MEF. | `mef_2023` |
| `category_private_law` | 652 | Diritto privato senza dati MEF: Categoria di diritto privato (società, associazioni, fondazioni, consorzi…) e nessun dato MEF. | `anac_l190`, `ausa`, `mef_2023` |
| `fallback_undetermined` | 469 | Natura non determinabile: Nessuna fonte decide la natura giuridica. | `anac_l190` |
| `police_l190_host` | 64 | Uffici della Polizia di Stato (host L.190): Questure, Polizia stradale e ferroviaria, reparti mobili e di volo, autocentri: il file L.190 sta su poliziadistato.it (o interno.it con nome di polizia) → articolazione della Polizia di Stato (XZR4RNHR). | `anac_l190`, `ipa_ou_interior`, `ipa_enti`, `ipa_sfe`, `ausa`, `dpr_208_2001`, `l_121_1981` |
| `fire_brigade_l190_host` | 57 | Comandi dei Vigili del fuoco (host L.190): Comandi provinciali e scuole del Corpo nazionale: il file L.190 sta su vigilfuoco.it → unità del Corpo nazionale dei vigili del fuoco (ente autonomo). Esclusi i corpi di Trento, Bolzano e Aosta. | `anac_l190`, `ipa_ou_interior`, `ausa`, `dlgs_139_2006`, `office_overrides` |
| `armed_forces_l190_host` | 63 | Reparti di Esercito, Marina, Aeronautica (host L.190): Il file L.190 sta su esercito.difesa.it, marina.difesa.it o aeronautica.difesa.it e il nome non è di un ufficio interforze → unità della forza armata (ente autonomo). | `anac_l190`, `ipa_sfe`, `ausa`, `ipa_enti`, `office_overrides` |
| `armed_forces_unit_at_ministry` | 1 | Reparto di una forza assegnato al Ministero da SFE: Unità di una forza armata che SFE attribuisce al Ministero della Difesa: si sposta alla forza. | `anac_l190`, `ipa_sfe` |
| `defence_joint_l190` | 6 | Uffici interforze del Ministero della Difesa: SMD, Segredifesa, contingenti e distaccamenti all'estero (file L.190 su www.difesa.it o nome interforze) → articolazione del Ministero della Difesa (m_d). | `anac_l190`, `ipa_sfe`, `ipa_enti` |
| `carabinieri_l190_host` | 1 | Comandi dei Carabinieri (host L.190): File L.190 su carabinieri.it → Arma dei Carabinieri (cc). | `anac_l190`, `ipa_sfe`, `ausa`, `ipa_enti` |
| `finance_guard_l190_host` | 1 | Reparti della Guardia di Finanza (host L.190): File L.190 su gdf.gov.it → Guardia di Finanza. | `anac_l190`, `ipa_sfe`, `ipa_enti` |
| `coast_guard_l190_host` | 2 | Uffici della Guardia costiera: File L.190 su guardiacostiera.(gov.)it o nome di ufficio marittimo → unità del Corpo delle capitanerie di porto (ente autonomo). | `anac_l190`, `ipa_sfe`, `ipa_enti`, `office_overrides` |
| `defence_industries_site` | 1 | Stabilimento all'indirizzo dell'Agenzia Industrie Difesa: Indirizzo AUSA uguale a quello di una UO SFE dell'AID, unico occupante: unità dell'AID (padre da confermare). | `ausa`, `ipa_sfe`, `anac_l190`, `ipa_enti` |
| `justice_office` | 74 | Uffici della Giustizia: UEPE, istituti penitenziari, PRAP, CISIA, giustizia minorile, OPG, archivi notarili, UNEP, giudici di pace (nome; per la prima accoglienza anche il file L.190 su giustizia.it) → Ministero della giustizia (m_dg); TRGA di Bolzano → giustizia amministrativa (cds). | `ipa_ou_20261201`, `ipa_enti`, `ausa`, `anac_l190`, `l_81_2014` |
| `culture_office` | 25 | Uffici del Ministero della cultura: Soprintendenze, DG soppresse, uffici non autonomi → m_bac; uffici sotto un istituto con autonomia speciale nell'albero UO di IPA → quell'istituto. | `ipa_ou_20261201`, `ipa_enti`, `ausa`, `anac_l190`, `dpcm_57_2024` |
| `health_office` | 11 | Uffici del Ministero della salute: USMAF-SASN, uffici veterinari, DG → m_sa. | `ipa_ou_20261201`, `ipa_enti`, `ausa` |
| `transport_office` | 7 | Uffici del MIT: USTIF, motorizzazione e centri prova, direzioni e SIIT → m_inf. | `ipa_ou_20261201`, `ipa_enti`, `ausa`, `dl_109_2018_art12` |
| `ministry_office_other` | 7 | Uffici di altri ministeri: Direzioni provinciali del lavoro → INL; ICQRF → m_paf; DG ambiente → m_amte. | `ipa_ou_20261201`, `ipa_enti`, `ausa` |
| `school_annexed_to_boarding` | 5 | Scuola annessa a un convitto: Codice MIM attivo con caratteristica «annesso a convitto»: articolazione del convitto in IPA. | `mim_school_registry`, `ipa_enti_20261201`, `ipa_pec_history` |
| `school_office_mim` | 49 | Uffici scolastici del MIM: 0.5.2: un ente autonomo per ufficio scolastico regionale (d.lgs. 300/1999 art. 75 c.3); ex provveditorati, USP, ambiti territoriali e CSA sono sue articolazioni, anche con una sezione AT propria; ufficio regionale da SFE (UO «Ambito Territoriale di …») o dalla regione AUSA. | `ipa_sfe`, `ipa_enti`, `office_overrides`, `ausa`, `base_run`, `dlgs_300_1999_art75` |
| `school_regional_office` | 16 | Ufficio scolastico regionale: 0.5.2: l'ufficio scolastico regionale (CF della UO SFE «RicezioneFattureContabilitaGenerale-<regione>» di m_pi) è un ente autonomo collegato al Ministero dell'istruzione e un'amministrazione dello Stato: incluso, qualunque sia la categoria del registro ANAC. | `ipa_sfe`, `office_overrides`, `dlgs_300_1999_art75` |
| `legal_person_by_law` | 2 | Ente con personalità giuridica per legge: 0.5.2: un CF che SFE mette sotto un ministero ma che è un ente con personalità giuridica propria per legge (Fondo edifici di culto, L. 222/1985 artt. 55-56, unità a sé nell'elenco ISTAT S13; Fondo di assistenza per il personale della Polizia di Stato, d.P.R. 244/2010 art. 1) è un ente autonomo collegato al ministero e, come amministrazione pubblica, va incluso. | `ipa_sfe`, `office_overrides`, `istat_s13_2026_text`, `l_222_1985_art55`, `l_222_1985_art56`, `dpr_244_2010` |
| `ipa_registered_after_reconcile` | 9 | Iscritto in IndicePA dopo l'11/11: Il CF è già un ente nel dump IndicePA del 1/12/2026 (non in quello dell'11/11 usato per la riconciliazione): non va più proposto per l'iscrizione. | `ipa_enti_20261201`, `ipa_enti` |
| `municipality_other_cf` | 17 | Comune già in IPA con un altro CF: Comune attivo (ISTAT) già in IPA con lo stesso codice ISTAT. | `istat_municipalities`, `ipa_enti` |
| `professional_order_in_ipa` | 1 | Ordine professionale già in IPA: Stessa denominazione in IPA con un altro CF. | `ipa_enti` |
| `chamber_of_commerce_merged` | 71 | Camere di commercio accorpate: Camera provinciale accorpata (DM MISE 16/2/2018): successore la camera accorpata in IPA, dalla provincia AUSA. | `gu_2018_057`, `gu_2018_057_dm`, `gu_2017_219`, `dlgs_219_2016`, `ipa_enti_20261201`, `ipa_pec_history`, `ausa` |
| `port_authority_merged` | 11 | Autorità portuali: Autorità portuali sostituite dalle Autorità di sistema portuale (d.lgs. 169/2016). | `gu_2016_203`, `dlgs_169_2016`, `ipa_enti` |
| `state_body_suppressed` | 6 | Enti statali soppressi per legge: Autorità di bacino, INEA, ANSF, Unità per la campagna vaccinale: successore in IPA per legge. | `gu_2017_027`, `dl_109_2018_art12`, `dl_24_2022_art2`, `ipa_enti` |
| `health_reform` | 87 | Aziende sanitarie riordinate: Aziende sanitarie e ospedaliere soppresse o incorporate dalle riforme regionali (tabella rivista con legge e successore). | `gu_3s_2016_025`, `ipa_pec_history`, `ipa_enti`, `anac_cig_2024_2025` |
| `local_body_suppressed` | 27 | Comunità montane e province soppresse: Tabella rivista con legge, decorrenza e successore. | `l_56_2014`, `ipa_enti`, `anac_cig_2024_2025` |
| `municipality_merged` | 216 | Comuni fusi o incorporati: Comune nell'elenco ISTAT dei soppressi: successore il comune di destinazione, in IPA per codice ISTAT; legge regionale dalle variazioni ISTAT. | `istat_suppressed`, `istat_variations`, `istat_municipalities`, `ipa_enti`, `ipa_pec_history` |
| `professional_order_merged` | 2 | Collegi IPASVI accorpati: Collegi di Firenze e Pistoia confluiti nell'OPI interprovinciale (ciifp). | `ipa_enti`, `ausa`, `ipa_categories` |
| `student_aid_merged` | 10 | Enti per il diritto allo studio accorpati: ADISU, EDISU, ERSU, ARSSU accorpati nell'unico ente regionale in IPA (categoria L15); legge regionale non congelata. | `ipa_enti_20261201`, `ausa` |
| `school_ipa_history` | 827 | Scuole cancellate da IndicePA: Il CF era una scuola statale in IPA (storico) con un codice oggi cancellato; successore dai plessi nelle anagrafi MIM 2015/16-2026/27. | `ipa_pec_history`, `ipa_domicile_history`, `ipa_aoo_ceased`, `ipa_enti_20261201`, `mim_school_registry`, `ausa` |
| `school_mim_website` | 367 | Scuole riconosciute dal sito (anagrafe MIM): Il sito del file L.190 è quello di una scuola nell'anagrafe MIM: successore come sopra. | `expand_db`, `mim_school_registry`, `ipa_enti_20261201`, `ausa` |
| `school_mim_name` | 178 | Scuole abbinate per nome e comune: Abbinamento nome+comune all'anagrafe MIM (da rivedere). | `mim_school_registry`, `ausa`, `ipa_enti_20261201` |
| `school_type_only` | 250 | Scuole statali riconosciute solo dal nome: Tipologia di scuola statale nel nome e CF assente da IPA, dallo storico e dai siti MIM: non è una scuola attuale con quel CF. | `mim_school_registry`, `ipa_enti_20261201`, `expand_db` |
| `ipa_cancelled_body` | 64 | Enti pubblici cancellati da IndicePA senza attività: Ente di diritto pubblico cancellato da IPA e senza CIG 2024-2025 dopo la cancellazione. | `ipa_pec_history`, `ipa_domicile_history`, `ipa_enti`, `anac_cig_2024_2025` |
| `listed_instruments` | 5 | Quotate per strumenti finanziari: Emittenti di strumenti quotati diversi dalle azioni (MEF): società quotate per il TUSP, escluse dall'art. 2-bis c.2 lett. b e dal CAD lett. c. | `mef_2023`, `tusp_art2`, `dlgs_33_2013_art2bis`, `cad_art2` |
| `private_law_body_mef` | 32 | Fondazioni e associazioni in controllo pubblico: Enti di diritto privato non societari: il CAD art. 2 c.2 lett. c vale solo per le società; non nell'elenco S13. | `mef_2023`, `istat_s13_2026`, `istat_s13_2026_text`, `cad_art2`, `dlgs_33_2013_art2bis` |
| `professional_order_include` | 1 | Ordine professionale da includere: Ordine professionale (ente pubblico non economico) assente da IPA. | `ipa_enti`, `ipa_categories` |

## File

| file | righe | sha256 |
|---|---:|---|
| `extension.csv` | 966 | `88269daf8ef27df2266f8b2f3579e54001d1bc4ce5069615af8659292391167e` |
| `not-included.csv` | 5967 | `1f3f1fcc5dc50c569dd60d1e997a21748c97845406e51e43aba2661a8df878ab` |
| `extension.json` | 6933 | `428dbe57b5064b95ba58348a2c43f2f48a7908fb20e9a2760ee04d8fd30c75f5` |
| `changes-from-2026-11.csv` | 2574 | `c55bb0c76d22e27ab42536ff3fd6fa8c9e99283df0244f95f1b34609e46b59d8` |
| `changes-from-2026-12r1.csv` | 61 | `d4a74feee185e81a6d16643e88dc2b44841d57f61023c431e46b597b6549b4fc` |

## Colonne principali

- `included`: `true` se l'ente dovrebbe stare in IndicePA
- `reason`: motivo principale (`public_control_mef`, `public_administration_category`, `public_economic_entity_category`, `office_of_ipa_entity`, `office_of_autonomous_entity`, `already_in_ipa`, `merged_into_ipa_entity`, `ceased`, `listed_company`, `minority_stake`, `private_law_body`, `no_public_control_evidence`, `undetermined_category`, `natural_person`, `individual_enterprise`); `other_reasons`: altri motivi di inclusione
- `rule_id`, `rule_evidence`: regola che ha deciso il motivo e prova per riga
- `parent_ipa_code`, `parent_cf`, `parent_name`, `parent_relation`: ente di riferimento e legame (`office_of` articolazione, `unit_of` unità di un ente autonomo, `linked_to` ente autonomo collegato, `successor` successore, `same_entity` stesso ente con un altro identificativo)
- `flags`: segnalazioni che non cambiano il motivo (etichette in `labels.flags` di `extension.json`)
- `confidence`: `confirmed` (confermato) | `measured` (misurato) | `candidate` (candidato) | `unknown` (ignoto)
- `transparency_basis`, `ipa_basis`: riferimenti normativi; «da verificare» dove il metodo non li documenta
- `category_source`: categoria giuridica come nel registro ANAC (ripiego: natura AUSA)
- `website`, `website_confidence`, `website_check`: sito ricostruito e verifica del crawl
- `at_section_url`, `at_section_source`: sezione «Amministrazione trasparente» (`at_map` = trovata dai link PVL; `beta_probe` = candidata della beta)
- `office_match`, `autonomy`, `autonomy_basis`: fonte dell'abbinamento a un ente e autonomia

Etichette italiane dei codici: chiave `labels` di `extension.json`; registro dei motivi con esito e spiegazione: chiave `reasons`.

## Fonti

| fonte | URL | scaricata o letta | copia locale | sha256 | uso |
|---|---|---|---|---|---|
| ANAC, registro delle comunicazioni art. 1 c.32 L. 190/2012 (anni 2015-2023) | https://dati.anticorruzione.it/rest/legge190/ricerca | 2026-11-03 | `lavoro/beta/enti.csv.gz` | `3e7d04cd6acfdbcb44ce5b2f9f0ac86ff62f0ce5424cce41261819264d038efe` | universo (CF delle stazioni appaltanti), denominazione, categoria, regione, host del file L.190 |
| IndicePA, dataset «enti» | https://indicepa.gov.it/ipa-dati/dataset/enti | 2026-11-11 | `lavoro/ipa/enti-2026-11-11.csv` | `41669c38a9cc02c79b2ee8d69f538257d25bb11631cd3b6b798dc75ff2b0fc19` | riconciliazione (assenti da IPA, già in IPA), enti di appartenenza delle articolazioni |
| IndicePA, dataset «Unità organizzative che ricevono fatture elettroniche» (SFE) | https://indicepa.gov.it/ipa-dati/dataset/unita-organizzative-che-ricevono-fatture-elettroniche | 2026-12-01 | `lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv` | `f4234784a52c3e7a4182fbb2c01d387d66d385fa8d8c08dcb516d1d182a2eb03` | articolazioni di enti IPA (mappa degli uffici) |
| IndicePA, dataset «Unità organizzative» (solo codici e padre, senza responsabili) | https://indicepa.gov.it/ipa-dati/dataset/unita-organizzative | 2026-12-01 | `lavoro/ipa/ou-2026-12-01/ou-ministries.json` | `700fac4b4d5340cfcd5bd575b56e21e3767353207e85b70743b78d3a06766273` | assegnazione dei reparti alle Forze armate (eccezioni riviste a mano) |
| ANAC, Anagrafe unica delle stazioni appaltanti (AUSA), dataset «stazioni appaltanti» | https://dati.anticorruzione.it/opendata/dataset/stazioni-appaltanti | 2026-11-03 | `lavoro/ausa/stazioni-appaltanti_csv.csv` | `e6d95eb19ed7165d5a6770101f5014bf84f065192e906560fad56379ae3a19f2` | codice AUSA, natura giuridica, stato (attivo/cessato), indirizzo (comune, provincia) |
| MEF, Dipartimento del Tesoro, censimento delle partecipazioni pubbliche, anno 2023 | https://www.dt.mef.gov.it/it/attivita_istituzionali/partecipazioni_pubbliche/ (open data; URL del file non annotato al download) | 2026-11-11 | `lavoro/mef/dati_partecipazioni_anno_2023.csv` | `c3c29c9d982879248e5f8dfa49b5cf6b63f6703e8839245ed017afe2dd278d2b` | classe di obbligo (controllo pubblico, minoranza, quotata), quota pubblica, tipo di controllo, stato giuridico |
| Crawl dei siti dal server e controprova da casa (indicepa-expand, ≥5 s per host) | — | 2026-11-11/2026-11-26 | — | `—` | conferma del sito, seconda validazione del controllo pubblico (registrati in expand.sqlite) |
| indicepa-expand, database dei fatti (copia congelata del 1/12/2026) | — | 2026-12-01 | `lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite` | `79156fde17f7e6fe1bbbf697b409a13edc735611d4cc35c5b6ae46387fb76213` | ingresso diretto dell'export: tutti i fatti sopra, con fonte e livello per fatto |
| Mappa AT dai link PVL, run cross-pvl-2026-11 (copia congelata del 1/12/2026) | — | 2026-12-01 | `lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite` | `92b79be22118eeb3fdc1f8f40357568bb6e8102edcb3b8a93752e0895b5fb04e` | sezione «Amministrazione trasparente» trovata dai link PVL |
| Eccezioni riviste a mano (articolazioni, enti autonomi, reparti) | https://github.com/mxmap-it/transparency-monitor/blob/main/visibilita_pa/registry/office_overrides.csv | — | `visibilita_pa/registry/office_overrides.csv` | `621a58066a35d6e6298d7da916465152cc95ddacab7b9abfa7cf1e659d3f99f7` | articolazioni non in SFE, enti autonomi (con base e fonte per riga), reparti di corpi e forze |
| Articolazioni decise dalle regole di sfoltimento 0.5 (tools/indicepa_expand/pruning) | https://github.com/mxmap-it/transparency-monitor/blob/main/visibilita_pa/registry/office_rules.csv | — | `visibilita_pa/registry/office_rules.csv` | `f3fc4c15ad44c6a3ce368068a34ac43756a0f840e2fb7d7d83a5d919b2353e31` | articolazioni con regola, fonte ed evidenza per riga (rule_id, rule_evidence) |
| Motivi e segnalazioni decisi dalle regole di sfoltimento 0.5 (tools/indicepa_expand/pruning) | https://github.com/mxmap-it/transparency-monitor/blob/main/visibilita_pa/registry/entity_status.csv | — | `visibilita_pa/registry/entity_status.csv` | `37d4f3c0774e6f4080fdbea5355b1de26a3f7ef226be0b9d3a03da03fe0b4d7f` | successore in IPA, cessato, già in IPA con altro CF, quotata, ente di diritto privato, segnalazioni |
| Mappa articolazione → ente (tools/build_office_map.py da ipa_sfe, ipa_enti, office_overrides, office_rules) | — | 2026-12-01 | `lavoro/release/2026-12/office-map-2026-12r2.csv` | `108924b5614e095b31b1f43dfe302496ce67fce8dc6d8df1c5fbd434ccc03dca` | motivi office_of_ipa_entity e office_of_autonomous_entity, colonne parent_*, autonomy (sha256 del file passato con --office-map) |
| Siti IPA .gov.it scaduti e loro sostituti (tools/legacy_govit.py) | — | 2026-12-01 | `lavoro/ipa/legacy-govit-2026-12-01.csv` | `50e38e09f0404b12156df9d023ab4a69a2bb65c737bf2d0fce4eadf452dd7f36` | non usato da questo export (Monitor) |
| Run pubblicato indicepa-expand-extension-2026-11 (metodo 0.4, congelato) | https://github.com/mxmap-it/transparency-monitor/tree/main/data/runs/indicepa-expand-extension-2026-11 | 2026-12-01 | `data/runs/indicepa-expand-extension-2026-11/manifest.json` | `88651822589018de4dbcf9fa9aaa8eb30c096a3d80219850b1930e11b142af6d` | universo delle regole (6.932 organizzazioni) e motivo di partenza |
| IndicePA, dataset «enti» (1/12/2026) | https://indicepa.gov.it/ipa-dati/datastore/dump/d09adf99-dc10-4349-8c53-27b1e5aa97b6?bom=False | 2026-12-01T21:45:05Z | `lavoro/release/2026-12/inputs/ipa/enti-2026-12-01.csv` | `6d639ff13068a1da93fac74f2b46c09ad6c1c075c7d5e5162d241f7a3718422c` | enti IPA attuali: scuole (Codice_MIUR, PEC, sito), camere di commercio, successori |
| IndicePA, «Storico delle pec cessate degli enti» | https://indicepa.gov.it/ipa-dati/datastore/dump/0e5b5f77-9d77-4a1c-92ae-86b4dc92e298?bom=False | 2026-12-01T21:40:42Z | `lavoro/release/2026-12/inputs/ipa/pec-ente-storico.csv` | `76024f4252299718c039c1f99ed265cf7d8f167b11c5c72b6b3dcb1e69d155d9` | CF già iscritti in IPA con un codice oggi cancellato (data di cessazione) |
| IndicePA, «Domicili digitali cessati» | https://indicepa.gov.it/ipa-dati/datastore/dump/59dcf093-4751-4d01-8e33-27049967e21c?bom=False | 2026-12-01T21:40:55Z | `lavoro/release/2026-12/inputs/ipa/domicili-digitali-cessati.csv` | `65a2d4336a90ed2f458d1dc3732445a66322a60dddbb57536fe8215a468ea0ea` | come sopra (storico dei domicili digitali) |
| IndicePA, «Aree organizzative omogenee cessate» (contiene nomi: mai pubblicato) | https://indicepa.gov.it/ipa-dati/datastore/dump/0986cb3b-72d5-4630-92b5-74c225c32ed7?bom=False | 2026-12-01T21:40:49Z | `lavoro/release/2026-12/inputs/ipa/aoo-cessate.csv` | `e29a8bc62d9adfc8d0f5f2700b225194fab7447eb7180df00f9970c7781d2777` | codici IPA cessati delle scuole (solo codici e denominazioni degli enti) |
| IndicePA, «Unità organizzative» di XZR4RNHR e m_it (campi ridotti) | https://indicepa.gov.it/ipa-dati/api/3/action/datastore_search?resource_id=b0aa1f6c-f135-4c8a-b416-396fed4e1a5d&limit=32000&filters=%7B%22Codice_IPA%22%3A%5B%22XZR4RNHR%22%2C%22m_it%22%5D%7D | 2026-12-01T21:40:49Z | `lavoro/release/2026-12/inputs/ipa/ou-interno.json` | `4063dfe8fcabc3b10e513dc24540cb5fc56b6ce6eaa1122e9aa37fa8bfad1e7a` | UO della Polizia di Stato e dei Vigili del fuoco dello stesso tipo e luogo (corroborazione) |
| IndicePA, «Unità organizzative» (1/12/2026, campi ridotti, senza responsabili) | https://indicepa.gov.it/ipa-dati/datastore/dump/b0aa1f6c-f135-4c8a-b416-396fed4e1a5d?bom=False&fields=Codice_IPA,Denominazione_ente,Codice_fiscale_ente,Codice_uni_uo,Codice_uni_aoo,Codice_uni_uo_padre,Descrizione_uo,Data_istituzione,Codice_comune_ISTAT,Codice_catastale_comune | 2026-12-01T21:42:56Z | `lavoro/release/2026-12/inputs/ipa/ou-reduced.csv` | `20f3db3760777e8b646c3a6f0e64c8cb17bc94749be54bf5d6f1e516b606d466` | UO omologa nello stesso comune (uffici statali), albero UO (istituti MiC autonomi) |
| IndicePA, «Categorie degli enti» | https://indicepa.gov.it/ipa-dati/datastore/dump/84ebb2e7-0e61-427b-a1dd-ab8bb2a84f07?bom=False | 2026-12-01 | `lavoro/release/2026-12/inputs/ipa/categorie-enti.csv` | `9889989d43c40b5ad4ae16d98121de4c86d9a93f65b500de4b39b87bd52ab6ee` | codici di categoria (C14 ordini, L33 scuole, L35 CCIAA) |
| MIM, anagrafe delle scuole statali e delle province autonome, a.s. 2015/16-2026/27 | https://dati.istruzione.it/opendata/opendata/catalogo/elements1/SCUANAGRAFESTAT<anno>.csv, SCUANAAUTSTAT<anno>.csv (un file per anno, elenco in «files») | 2026-12-01 | `lavoro/release/2026-12/inputs/mim/` | `cd49506415d5af44195539a2a5c8e4dc0dc734d3b3cc11a14a71d6364f87e278` | codici meccanografici, plessi, sedi di omnicomprensivi, scuole annesse ai convitti, siti delle scuole |
| ANAC, dataset «cig-2024» e «cig-2025» (24 file mensili) | https://dati.anticorruzione.it/opendata/dataset/cig-2024 ; https://dati.anticorruzione.it/opendata/dataset/cig-2025 | 2026-12-01 | `lavoro/release/2026-12/inputs/anac-cig/` | `bde4eb8d4ce5db9355c65a1cdf99be2441751bbfc8ea192c8dc00d0f4a77a07a` | attività dopo la cancellazione da IPA o dopo la soppressione (stazione appaltante o delegante) |
| ISTAT, Elenco dei comuni italiani | https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.csv | 2026-12-01T21:45:00Z | `lavoro/release/2026-12/inputs/istat/Elenco-comuni-italiani.csv` | `57eaf945182fc64fa05f80f1a5fb2a84cff55ebde2af6e3947a731776e7809e0` | comuni attivi (codice ISTAT, provincia) |
| ISTAT, Elenco dei comuni soppressi | https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-soppressi.zip | 2026-12-01T21:44:30Z | `lavoro/release/2026-12/inputs/istat/Elenco-comuni-soppressi.zip` | `47df4fe13f3dd6b81be31eb0178f42907101f0e6448c022ca6b011e426767151` | comuni estinti per fusione o incorporazione e comune di destinazione |
| ISTAT, Variazioni amministrative e territoriali dal 1991 | https://www.istat.it/storage/codici-unita-amministrative/Variazioni-amministrative-e-territoriali-dal-1991.zip | 2026-12-01T21:44:30Z | `lavoro/release/2026-12/inputs/istat/Variazioni-amministrative-e-territoriali-dal-1991.zip` | `222fa3cc0c36f65c7da9ebd65145d9d7f903b232f57bce610af5d36483384fba` | provvedimento (legge regionale) della fusione, per riga |
| ISTAT, elenco delle amministrazioni pubbliche (S13) 2026, GU 30/9/2026 | https://www.istat.it/wp-content/uploads/2026/09/ISTAT_lista_AAPP_30settembre2026_def.pdf | 2026-12-01 | `lavoro/release/2026-12/inputs/istat/ISTAT_lista_AAPP_30settembre2026_def.pdf` | `18e94d07383a86453599a81ab15bd82c6a713497e39f38b2eb9091d4fd7fab81` | enti di diritto privato nell'elenco S13 (restano inclusi) |
| ISTAT, elenco S13 2026: testo estratto dal PDF (numeri di riga citati in registry/pruning/istat_s13_matches.csv) | pdftotext -layout ISTAT_lista_AAPP_30settembre2026_def.pdf s13-2026.txt (poppler 24.02.0; stessi byte rifacendolo) | 2026-12-01 | `lavoro/release/2026-12/inputs/istat/s13-2026.txt` | `55d7806ec0a4be3a0304000823c1d2794adbd1f164879096f1319aa4e69bfc64` | riga dell'elenco S13 per ogni ente tenuto incluso (tabella istat_s13_matches.csv) |
| ISTAT, nota esplicativa all'elenco S13 2026 | https://www.istat.it/wp-content/uploads/2026/09/Nota-esplicativa-2026.pdf | 2026-12-01 | `lavoro/release/2026-12/inputs/istat/Nota-esplicativa-2026.pdf` | `581448a7b9170fe37dfa2c9b57f3d75bed941c66b9fe650a6d0cf6156869c4ab` | criteri dell'elenco S13 (lettura della verifica della famiglia non PA) |
| d.P.R. 208/2001 (testo dell'art. 31 L. 121/1981: articolazioni della Polizia di Stato) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:presidente.repubblica:decreto:2001-03-22;208 | 2026-12-01T22:44Z | `lavoro/release/2026-12/inputs/laws/dpr-208-2001.html` | `fad8efbcd1636f4ef2a6aa208f6d21a5ac4767f237f01c11062d5e20b9b09bdf` | base: questure, reparti e uffici della PS |
| d.lgs. 139/2006, art. 1 (Corpo nazionale dei vigili del fuoco) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2006-03-08;139 | 2026-12-01T22:44Z | `lavoro/release/2026-12/inputs/laws/dlgs-139-2006.html` | `b9f4caa2e203cbaab4b40e10acdc84562746940a1d591794e1d3122bc9b34235` | base: comandi provinciali del Corpo |
| GU SG n. 57 del 9/3/2018: DM MISE 16/2/2018 (camere di commercio, all. A e B) | https://www.gazzettaufficiale.it/eli/gu/2018/03/09/57/sg/pdf | 2026-12-01T21:44:38Z | `lavoro/release/2026-12/inputs/laws/gu-sg-2018-057.pdf` | `c3cdfbaa4c955287e714f0cedb7a3ec7375b50b3a1d47e91caa96273181ac2b4` | camere di commercio accorpate e successore |
| GU SG n. 219 del 19/9/2017: DM MISE 8/8/2017 (premesse con i decreti istitutivi) | https://www.gazzettaufficiale.it/eli/gu/2017/09/19/219/sg/pdf | 2026-12-01T21:45:26Z | `lavoro/release/2026-12/inputs/laws/gu-sg-2017-219.pdf` | `59907f2111d8cb63f352ca78bac15dfbb13e864b45fa0a77b13d034201d54d76` | camere già accorpate (all. A) |
| d.lgs. 219/2016 (riordino delle camere di commercio) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2016-11-25;219 | 2026-12-01T21:51:30Z | `lavoro/release/2026-12/inputs/laws/normattiva-dlgs-2016-219.html` | `6512d3fca91b6169654250464619a517b01e497a08deeae070f3a812e6bbd214` | base: accorpamento delle camere |
| GU SG n. 203 del 31/8/2016: d.lgs. 169/2016 (Autorità di sistema portuale, all. A) | https://www.gazzettaufficiale.it/eli/gu/2016/08/31/203/sg/pdf | 2026-12-01T21:50:54Z | `lavoro/release/2026-12/inputs/laws/gu-sg-2016-203.pdf` | `0e326f98b5ac05deeab61ebf0df3b66362941b6b56564c26efde9b4eeb7dbb24` | porti → AdSP |
| GU SG n. 27 del 2/2/2017: DM Ambiente 294/2016 (Autorità di bacino distrettuali) | https://www.gazzettaufficiale.it/eli/gu/2017/02/02/27/sg/pdf | 2026-12-01T21:51:18Z | `lavoro/release/2026-12/inputs/laws/gu-sg-2017-027.pdf` | `03b3ff7a746ca9b36a45cddea1b3cd3d92750909e87e73161595bab170741bcd` | autorità di bacino soppresse e subentro |
| DL 109/2018, art. 12 (ANSFISA subentra all'ANSF, soppressa) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legge:2018-09-28;109~art12 | 2026-12-01T22:35:39Z | `lavoro/release/2026-12/inputs/laws/normattiva-decreto.legge-2018-09-28-109-art12.html` | `38d745f14c5ab3bbc31c3cf00aa41cc46db47b09469633b5c536479878172c7b` | ANSF → ANSFISA |
| DL 24/2022, art. 2 c.2 (Unità campagna vaccinale soppressa, subentra il Ministero della salute) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legge:2022-03-24;24~art2 | 2026-12-01T22:35:56Z | `lavoro/release/2026-12/inputs/laws/normattiva-decreto.legge-2022-03-24-24-art2.html` | `b918d95e2ef2fc0cc90bb63227d0757daf4c7f4e40c00b873dabf656b69f3780` | Unità → m_sa |
| L. 56/2014 (città metropolitane, province) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:2014-04-07;56 | 2026-12-01T21:54:02Z | `lavoro/release/2026-12/inputs/laws/normattiva-l-2014-56.html` | `c5bad4cf8a9345edb0662e9bc7d8741fab698f5125b71157e349ad8111afc353` | Provincia di Milano → Città metropolitana |
| L. 81/2014 (chiusura degli ospedali psichiatrici giudiziari) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:2014-05-30;81 | 2026-12-01T21:54:05Z | `lavoro/release/2026-12/inputs/laws/normattiva-l-2014-81.html` | `1c2a4f9aa465ccbc721106c1583edcad40e2876f2054148f00cd7fa6f9de300c` | OPG chiusi (uffici del DAP) |
| GU 3a serie speciale n. 25 del 18/6/2016 (L.R. Toscana 84/2015, riordino sanitario) | https://www.gazzettaufficiale.it/eli/gu/2016/06/18/25/s3/pdf | 2026-12-01T21:51:23Z | `lavoro/release/2026-12/inputs/laws/gu-3s-2016-06-18-n25.pdf` | `9aae5ebe4d1abe32d5ee5b807efab78ced891a81554bbfdc50b7714326b27ee7` | USL toscane → 3 aziende USL |
| d.lgs. 33/2013, art. 2-bis (testo vigente) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2013-03-14;33~art2bis | 2026-12-01 | `lavoro/release/2026-12/inputs/laws/normattiva-dlgs-2013-33-art2bis.html` | `d7e66da60f8362f665a6025ce02d9bbc36f48e0c8c75d77f2a161c77d175ca16` | società quotate, enti di diritto privato |
| d.lgs. 82/2005 (CAD), art. 2 (testo vigente) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2005-03-07;82~art2 | 2026-12-01 | `lavoro/release/2026-12/inputs/laws/normattiva-dlgs-2005-82-art2.html` | `715109efc905170a6176195bc75c9f34aaa57e74f5f7d9be35652a5464d92b2c` | base IPA: lett. c solo società |
| d.lgs. 175/2016 (TUSP), art. 2 (definizione di società quotata) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2016-08-19;175~art2 | 2026-12-01 | `lavoro/release/2026-12/inputs/laws/normattiva-dlgs-2016-175-art2.html` | `a9e53b6da8ab5a6d20bd20a5ea15e827cbbd4435176c5f45aad8cf5bb4caaa28` | quotate: strumenti al 31/12/2015 |
| d.lgs. 175/2016 (TUSP), art. 1 (c.5: quotate e loro controllate) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2016-08-19;175~art1 | 2026-12-01 | `lavoro/release/2026-12/inputs/laws/normattiva-dlgs-2016-175-art1.html` | `13b9f8714c03b4df59eeec83d1aaeaa82d4ed8d9849e7b09b5858103c800986d` | regola respinta «controllate da quotate» (R01 non PA): il CAD lett. c esclude solo le quotate |
| L. 121/1981 (ordinamento dell'amministrazione della pubblica sicurezza) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:1981-04-01;121 | 2026-12-01T22:44Z | `lavoro/release/2026-12/inputs/laws/legge-121-1981.html` | `e27fbd057a937520f823d1156d2709440d5f2ec78f048d983b2136c552989f59` | base: articolazione della Polizia di Stato (art. 31) |
| DM MEF 3/4/2013 n. 55, art. 1 (fatturazione elettronica: ambito) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:ministero.economia.e.finanze:decreto:2013-04-03;55~art1 | 2026-12-01 | `lavoro/release/2026-12/inputs/laws/normattiva-dm-mef-2013-55-art1.html` | `3d481955c39b1e93b4b1fa856f8d529cec4542ba43e578bc5334b2db9c4efd96` | base di SFE: amministrazioni dell'art. 1 c.209 L. 244/2007 |
| DM MEF 3/4/2013 n. 55, art. 3 (uffici di fatturazione elettronica in IPA) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:ministero.economia.e.finanze:decreto:2013-04-03;55~art3 | 2026-12-01 | `lavoro/release/2026-12/inputs/laws/normattiva-dm-mef-2013-55-art3.html` | `73f822fa3545261a0cd5081fd558d6825ab7df0c345856561a12ef030268bd29` | base di SFE: gli uffici che ricevono fatture sono unità organizzative dell'ente in IPA |
| GU SG n. 57 del 9/3/2018, pagina del DM MISE 16/2/2018 (camere di commercio) | https://www.gazzettaufficiale.it/eli/id/2018/03/09/18A01664/sg | 2026-12-01T21:51:19Z | `lavoro/release/2026-12/inputs/laws/gu-2018-03-09-dm-mise-16-02-2018-cciaa.html` | `84e228583a80d9c75d39bd137e20dedd959d5fcb057c57851676d2358c3dd83a` | camere di commercio accorpate (testo del decreto; allegati nel PDF gu_2018_057) |
| L. 197/2022, art. 1 c.557-558 (dimensionamento della rete scolastica) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:2022-12-29;197 | 2026-12-01T21:54:09Z | `lavoro/release/2026-12/inputs/laws/normattiva-l-2022-197.html` | `ded44bf4a4c4cd1ee7d4df37280df64044d199b2c771554607af9e4c559d8ab7` | base: scuole accorpate dal dimensionamento dall'a.s. 2024/25 (registry/pruning/laws.csv) |
| d.lgs. 169/2016 (Autorità di sistema portuale) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2016-08-04;169 | 2026-12-01T21:59:40Z | `lavoro/release/2026-12/inputs/laws/normattiva-dlgs-2016-169.html` | `b37a1026f7cba6bdc8856e7abda7eb05cbcad7b282def5493d264334defdd4b7` | base: porti → AdSP (testo; allegato A nel PDF gu_2016_203) |
| DPCM 15 marzo 2024, n. 57, art. 24 (uffici del Ministero della cultura dotati di autonomia speciale) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:presidente.consiglio.ministri:decreto:2024-03-15;57~art24 | 2026-12-01T23:54:14Z | `lavoro/release/2026-12/inputs/laws/normattiva-dpcm-2024-57-art24.html` | `a87932a1d4bc5bbd89e673bcaaeba4441a545b1ec9a9b7e33f3d3b640d25d1cf` | enti autonomi del Ministero della cultura (base nelle eccezioni e negli uffici MiC delle regole) |
| d.lgs. 300/1999, art. 75 (uffici scolastici regionali «autonomi centri di responsabilità amministrativa») | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:1999-07-30;300~art75 | 2026-12-02T12:31:50Z | `lavoro/release/2026-12/inputs-r2/laws/normattiva-dlgs-1999-300-art75.html` | `325b0618594b566b8ad27324d61d969d4a7a4f63aac3acee6e71811518d189ff` | un ente autonomo per ufficio scolastico regionale; ambiti territoriali come sue articolazioni |
| L. 222/1985, art. 55 (Fondo edifici di culto: patrimonio unico) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:1985-05-20;222~art55 | 2026-12-02T12:31:56Z | `lavoro/release/2026-12/inputs-r2/laws/normattiva-l-1985-222-art55.html` | `59fa6da3e377cdfbfd93824ab7c7cd9ee3688ebd7b76bfa628a7b17b0c9ab057` | Fondo edifici di culto: istituzione |
| L. 222/1985, art. 56 (Fondo edifici di culto: personalità giuridica) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:1985-05-20;222~art56 | 2026-12-02T12:32:06Z | `lavoro/release/2026-12/inputs-r2/laws/normattiva-l-1985-222-art56.html` | `78cd6d15f2ebe83d7abc9cbfb4892e6d5129c203b155a964bc92fc88bb1bae47` | Fondo edifici di culto: ente autonomo (personalità giuridica), non articolazione del Ministero |
| d.P.R. 244/2010, art. 1 (Fondo di assistenza per il personale della Polizia di Stato: personalità giuridica di diritto pubblico) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:presidente.repubblica:decreto:2010-10-29;244 | 2026-12-02T12:32:50Z | `lavoro/release/2026-12/inputs-r2/laws/normattiva-dpr-2010-244.html` | `11b2a01bb45339419a3691a3f569746140020cdb74980dec684db403d307b2b8` | Fondo di assistenza per il personale della Polizia di Stato: ente autonomo, non articolazione |
| IndicePA, «Aree organizzative omogenee» (1/12/2026, campi ridotti) | https://indicepa.gov.it/ipa-dati/datastore/dump/cdaded04-f84e-4193-a720-47d6d5f422aa?bom=False&fields=Codice_IPA,Denominazione_ente,Codice_fiscale_ente,Codice_uni_aoo,Denominazione_aoo,Data_istituzione,Codice_comune_ISTAT,Codice_catastale_comune,Mail1 | 2026-12-01T21:46:28Z | `lavoro/release/2026-12/inputs/ipa/aoo-reduced.csv` | `8100b0901f0f27601dc722b7f258df6e761104bcfec46b8e87c7fb5e6c5c1b0a` | verifica indipendente degli uffici statali (AOO omologhe); non letto dalle regole |

Le righe del registro (`visibilita_pa/registry/…`) sono nel repository del codice al commit indicato sopra. Le fonti con più file (anagrafi MIM, file CIG) hanno come sha256 il digest dell'elenco «sha256  nome» dei file; l'elenco è in `lavoro/release/2026-12/inputs/SHA256SUMS` (fonti aggiunte dalla 0.5.2 in `lavoro/release/2026-12/inputs-r2/SHA256SUMS`).

## Provenienza delle colonne

| colonna | fonti | come si ricava |
|---|---|---|
| `cf` | `anac_l190` | codice fiscale della stazione appaltante |
| `name` | `anac_l190`, `ausa` | denominazione ANAC L.190, altrimenti AUSA, come nella fonte |
| `category_source` | `anac_l190`, `ausa` | categoria giuridica del registro ANAC; se vuota, natura AUSA |
| `region` | `anac_l190` | regione del registro ANAC |
| `municipality` | `ausa` | comune dall'indirizzo AUSA |
| `province` | `ausa` | provincia dall'indirizzo AUSA |
| `included` | `expand_db`, `office_map` | esito del criterio (METODO, «Estensione di IndicePA») |
| `reason` | `ipa_enti`, `ausa`, `mef_2023`, `anac_l190`, `office_map`, `entity_status` | primo motivo del criterio che vale |
| `other_reasons` | `mef_2023`, `anac_l190` | altri motivi di inclusione |
| `confidence` | `mef_2023`, `site_crawl`, `office_map` | livello della prova del motivo principale |
| `transparency_basis` | — | riferimento normativo del motivo (tabella nel codice, fonte OBLIGATION-CLASS) |
| `ipa_basis` | — | base dell'iscrizione in IPA per il motivo («da verificare» se non documentata) |
| `legal_status` | `mef_2023`, `ausa` | stato MEF, altrimenti stato AUSA |
| `in_liquidation` | `mef_2023` | stato MEF in liquidazione o procedura concorsuale |
| `mef_public_share` | `mef_2023` | quota pubblica diretta |
| `mef_control_type` | `mef_2023` | tipo di controllo dichiarato dalle PA socie |
| `control_check` | `site_crawl` | seconda validazione del controllo pubblico sul sito |
| `website` | `anac_l190`, `site_crawl` | sito al livello più alto disponibile |
| `website_confidence` | `site_crawl` | livello del sito |
| `website_check` | `site_crawl` | esito del crawl di conferma |
| `at_section_url` | `at_map`, `anac_l190` | sezione AT dalla mappa dei link PVL, altrimenti candidata della beta |
| `at_section_source` | `at_map` | at_map o beta_probe |
| `at_section_confidence` | `at_map` | measured per la mappa, livello del fatto per la beta |
| `ausa_code` | `ausa` | codice AUSA |
| `parent_ipa_code` | `office_map`, `ipa_sfe`, `office_overrides` | ente IPA di appartenenza o collegato |
| `parent_cf` | `office_map`, `ipa_sfe`, `office_overrides` | CF dell'ente di appartenenza o collegato |
| `parent_name` | `office_map`, `ipa_enti`, `office_overrides` | denominazione dell'ente di appartenenza |
| `office_match` | `office_map` | ipa_sfe o override |
| `autonomy` | `office_map`, `office_overrides` | office o autonomous |
| `autonomy_basis` | `office_overrides`, `dpcm_57_2024` | base dell'autonomia (norma o sezione AT propria) |
| `rule_id` | `office_map`, `entity_status` | regola che ha deciso il motivo principale (registro `rules` del manifest, con le fonti) |
| `rule_evidence` | `office_rules`, `entity_status`, `ipa_sfe` | prova per riga della regola (host del file L.190, UO IPA, legge, storico IPA, anagrafe MIM…) |
| `parent_relation` | `office_map`, `entity_status` | legame con l'ente delle colonne parent_*: office_of, unit_of, linked_to, successor, same_entity |
| `flags` | `entity_status` | segnalazioni che non cambiano il motivo (codici, etichette in labels.flags) |

## Versioni del metodo

- `indicepa-expand-extension-0.5.2` (2/12/2026, decisione di Fabio «solo cose utili» e casi particolari): nessuna riga tolta o mascherata (persone fisiche e imprese individuali tra le non incluse con i motivi `natural_person` e `individual_enterprise`, nome di 01467250245 come nella fonte, colonne delle fonti senza sostituzioni); un ente autonomo per ufficio scolastico regionale con gli ambiti territoriali come articolazioni; Fondo edifici di culto e Fondo di assistenza per il personale della Polizia di Stato enti autonomi per legge. Run `indicepa-expand-extension-2026-12r2`.
- `indicepa-expand-extension-0.5.1` (2/12/2026, correzioni delle verifiche indipendenti del run 0.5): scuole annesse ai convitti anche con la sede «convitto nazionale», scuole riconosciute anche dal sito e da altre abbreviazioni del nome, ambiti territoriali senza preposizione, padre degli uffici scolastici da SFE, dalla sezione AT identica o dall'ufficio regionale, nomi canonici degli enti autonomi, CF iscritti in IndicePA dopo l'11/11 come `already_in_ipa`, elenco esplicito dei file delle fonti con più file, fonti citate con il file giusto. Run `indicepa-expand-extension-2026-12r1`.
- `indicepa-expand-extension-0.5` (1/12/2026 notte, decisione dell'agente su delega di Fabio): sfoltimento con regole riproducibili per famiglia (Interno, Difesa, Giustizia e uffici statali, scuole e MIM, enti cessati, enti non PA), nuovi motivi `merged_into_ipa_entity` e `private_law_body`, colonne `rule_id`, `rule_evidence`, `parent_relation`, `flags`, file dei cambiamenti. Il run 0.4 resta pubblicato e immutabile.
- `indicepa-expand-extension-0.4` (1/12/2026 sera, decisione di Fabio): unità di corpi e Forze armate con il motivo `office_of_autonomous_entity`.
- `indicepa-expand-extension-0.3`, `0.2`, `0.1` (1/12/2026): enti autonomi, articolazioni di enti IPA, prima versione.

## Come rigenerare

Da un checkout pulito del repo del codice (`mxmap-it/transparency-monitor`) al commit indicato sopra, con le copie locali delle fonti (sha256 nella tabella «Fonti»; per le fonti con più file l'elenco dei file è nel manifest, chiave `sources`, voce `files`; `DATA` = cartella che contiene `lavoro/`). Bastano `python3` (3.11 o successivo) e la libreria standard: nessuna `.venv` da creare.

```
git checkout cf9ddf6
(cd tools/indicepa_expand && python3 -m pruning.sources --data-root $DATA --check && python3 -m pruning.run --data-root $DATA --check)
python3 tools/build_office_map.py --sfe $DATA/lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv --ipa $DATA/lavoro/ipa/enti-2026-11-11.csv --rules visibilita_pa/registry/office_rules.csv --out OUT/office-map-2026-12r2.csv
python3 tools/indicepa_expand/export_extension.py --data-root $DATA --db $DATA/lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite --at-db $DATA/lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite --office-map OUT/office-map-2026-12r2.csv --out OUT/run
sha256sum OUT/run/*
```

Il primo comando rifà le regole dalle fonti congelate e controlla che coincidano con le tabelle del registro. Gli sha256 attesi sono quelli della tabella «File» e di `manifest.json`: i file non contengono la data di esecuzione né percorsi locali, quindi coincidono byte per byte. La prova è registrata in `data/indicepa-expand.md` («Come riprodurre»).
