"""Registro delle regole del metodo indicepa-expand-extension-0.5.1: per ogni `rule_id` etichetta, che cosa fa, motivo
che produce, fonti (id di sources.py o di export_extension.SOURCES), decisione e proposta d'origine.

Le regole «base» ripetono il criterio 0.4 (motivo ricavato da SFE, eccezioni riviste, riconciliazione, AUSA/MEF,
categoria ANAC). Le regole di sfoltimento sono quelle dei moduli di famiglia di questo pacchetto; `precedence` dice
chi vince se due regole decidono lo stesso CF (prima l'articolazione, poi «già in IPA», poi successore o cessazione
per legge, poi le scuole, poi le cancellazioni da IPA, infine le correzioni del controllo pubblico).
"""
from __future__ import annotations

DECISION = "decisions/indicepa-expand-pruning-2026-12-01.md"
OFFICE_DECISION = "decisions/office-aggregation-2026-12-01.md"

BASE_RULES = [
    {"id": "office_ipa_sfe", "family": "base", "label": "Articolazione da SFE (IndicePA)",
     "text": "Il CF fattura come unità organizzativa di un ente IPA (dataset SFE): è un ufficio di quell'ente.",
     "reasons": ["office_of_ipa_entity"], "sources": ["ipa_sfe", "ipa_enti", "dm_55_2013_art1", "dm_55_2013_art3"],
     "decision": OFFICE_DECISION},
    {"id": "office_override", "family": "base", "label": "Articolazione da eccezione rivista a mano",
     "text": "Riga `aggregate` di office_overrides.csv, con il motivo per riga.",
     "reasons": ["office_of_ipa_entity"], "sources": ["office_overrides"], "decision": OFFICE_DECISION},
    {"id": "office_autonomous_override", "family": "base", "label": "Unità di un ente autonomo (eccezione rivista)",
     "text": "Riga di office_overrides.csv che somma il CF a un ente autonomo (corpo, forza armata, istituto MiC, "
             "ufficio scolastico regionale), con il motivo e la fonte per riga.",
     "reasons": ["office_of_autonomous_entity"], "sources": ["office_overrides", "ipa_sfe"], "decision": OFFICE_DECISION},
    {"id": "ipa_reconcile", "family": "base", "label": "Già in IndicePA (riconciliazione)",
     "text": "Alla riconciliazione con il dump IPA dell'11/11/2026 il CF risulta già iscritto.",
     "reasons": ["already_in_ipa"], "sources": ["ipa_enti", "expand_db"], "decision": ""},
    {"id": "natural_person_source", "family": "base", "label": "Persona fisica",
     "text": "0.5.2: CF di persona fisica (16 caratteri): non è un'amministrazione; riga pubblicata con i dati originali, "
             "fuori dal conteggio delle organizzazioni.", "reasons": ["natural_person"],
     "sources": ["anac_l190", "expand_db"], "decision": ""},
    {"id": "individual_enterprise_source", "family": "base", "label": "Impresa individuale",
     "text": "0.5.2: natura giuridica «imprese individuali» nel registro ANAC o in AUSA: non è un'amministrazione; riga "
             "pubblicata con i dati originali, fuori dal conteggio delle organizzazioni; il motivo che il criterio "
             "darebbe è in other_reasons.", "reasons": ["individual_enterprise"],
     "sources": ["anac_l190", "ausa", "expand_db"], "decision": ""},
    {"id": "ceased_ausa_mef", "family": "base", "label": "Cessato in AUSA o nel MEF",
     "text": "Registrazione AUSA «CESSATO» o stato cessato nel censimento MEF 2023.",
     "reasons": ["ceased"], "sources": ["ausa", "mef_2023"], "decision": ""},
    {"id": "mef_public_control", "family": "base", "label": "Controllo pubblico (MEF 2023)",
     "text": "Controllo dichiarato o quote dirette pubbliche oltre il 50% nel censimento MEF; confermato sul sito.",
     "reasons": ["public_control_mef"], "sources": ["mef_2023", "site_crawl"], "decision": ""},
    {"id": "category_public_administration", "family": "base", "label": "Categoria di amministrazione pubblica",
     "text": "Categoria del registro ANAC tra enti pubblici non economici, amministrazioni pubbliche, comuni, unioni, "
             "scuole, enti ospedalieri.", "reasons": ["public_administration_category"], "sources": ["anac_l190", "ausa"],
     "decision": ""},
    {"id": "category_public_economic_entity", "family": "base", "label": "Categoria di ente pubblico economico",
     "text": "Categoria del registro ANAC «enti pubblici economici».", "reasons": ["public_economic_entity_category"],
     "sources": ["anac_l190", "ausa"], "decision": ""},
    {"id": "mef_listed", "family": "base", "label": "Società quotata (azioni, MEF 2023)",
     "text": "Emittente di azioni quotate secondo il MEF.", "reasons": ["listed_company"], "sources": ["mef_2023"],
     "decision": ""},
    {"id": "mef_minority", "family": "base", "label": "Partecipazione di minoranza (MEF 2023)",
     "text": "Partecipata senza controllo pubblico secondo il MEF.", "reasons": ["minority_stake"],
     "sources": ["mef_2023"], "decision": ""},
    {"id": "category_private_law", "family": "base", "label": "Diritto privato senza dati MEF",
     "text": "Categoria di diritto privato (società, associazioni, fondazioni, consorzi…) e nessun dato MEF.",
     "reasons": ["no_public_control_evidence"], "sources": ["anac_l190", "ausa", "mef_2023"], "decision": ""},
    {"id": "fallback_undetermined", "family": "base", "label": "Natura non determinabile",
     "text": "Nessuna fonte decide la natura giuridica.", "reasons": ["undetermined_category"], "sources": ["anac_l190"],
     "decision": ""},
]

PRUNING_RULES = [
    # --- articolazioni (office_rules.csv) ------------------------------------------------------------------------
    {"id": "police_l190_host", "family": "interior", "proposal": "R-INT-01", "verdict": "accept_with_changes",
     "label": "Uffici della Polizia di Stato (host L.190)",
     "text": "Questure, Polizia stradale e ferroviaria, reparti mobili e di volo, autocentri: il file L.190 sta su "
             "poliziadistato.it (o interno.it con nome di polizia) → articolazione della Polizia di Stato (XZR4RNHR).",
     "reasons": ["office_of_ipa_entity"], "sources": ["anac_l190", "ipa_ou_interior", "ipa_enti", "ipa_sfe", "ausa",
                                                      "dpr_208_2001", "l_121_1981"]},
    {"id": "fire_brigade_l190_host", "family": "interior", "proposal": "R-INT-02", "verdict": "accept_with_changes",
     "label": "Comandi dei Vigili del fuoco (host L.190)",
     "text": "Comandi provinciali e scuole del Corpo nazionale: il file L.190 sta su vigilfuoco.it → unità del Corpo "
             "nazionale dei vigili del fuoco (ente autonomo). Esclusi i corpi di Trento, Bolzano e Aosta.",
     "reasons": ["office_of_autonomous_entity"], "sources": ["anac_l190", "ipa_ou_interior", "ausa", "dlgs_139_2006",
                                                             "office_overrides"]},
    {"id": "armed_forces_l190_host", "family": "defence", "proposal": "R01", "verdict": "accept_with_changes",
     "label": "Reparti di Esercito, Marina, Aeronautica (host L.190)",
     "text": "Il file L.190 sta su esercito.difesa.it, marina.difesa.it o aeronautica.difesa.it e il nome non è di un "
             "ufficio interforze → unità della forza armata (ente autonomo).",
     "reasons": ["office_of_autonomous_entity"], "sources": ["anac_l190", "ipa_sfe", "ausa", "ipa_enti", "office_overrides"]},
    {"id": "armed_forces_unit_at_ministry", "family": "defence", "proposal": "R06", "verdict": "accept",
     "label": "Reparto di una forza assegnato al Ministero da SFE",
     "text": "Unità di una forza armata che SFE attribuisce al Ministero della Difesa: si sposta alla forza.",
     "reasons": ["office_of_autonomous_entity"], "sources": ["anac_l190", "ipa_sfe"]},
    {"id": "defence_joint_l190", "family": "defence", "proposal": "R02", "verdict": "accept_with_changes",
     "label": "Uffici interforze del Ministero della Difesa",
     "text": "SMD, Segredifesa, contingenti e distaccamenti all'estero (file L.190 su www.difesa.it o nome interforze) "
             "→ articolazione del Ministero della Difesa (m_d).",
     "reasons": ["office_of_ipa_entity"], "sources": ["anac_l190", "ipa_sfe", "ipa_enti"]},
    {"id": "carabinieri_l190_host", "family": "defence", "proposal": "R03", "verdict": "accept_with_changes",
     "label": "Comandi dei Carabinieri (host L.190)", "text": "File L.190 su carabinieri.it → Arma dei Carabinieri (cc).",
     "reasons": ["office_of_ipa_entity"], "sources": ["anac_l190", "ipa_sfe", "ausa", "ipa_enti"]},
    {"id": "finance_guard_l190_host", "family": "defence", "proposal": "R04", "verdict": "accept_with_changes",
     "label": "Reparti della Guardia di Finanza (host L.190)", "text": "File L.190 su gdf.gov.it → Guardia di Finanza.",
     "reasons": ["office_of_ipa_entity"], "sources": ["anac_l190", "ipa_sfe", "ipa_enti"]},
    {"id": "coast_guard_l190_host", "family": "defence", "proposal": "R05 / R-GA05", "verdict": "accept_with_changes",
     "label": "Uffici della Guardia costiera",
     "text": "File L.190 su guardiacostiera.(gov.)it o nome di ufficio marittimo → unità del Corpo delle capitanerie "
             "di porto (ente autonomo).", "reasons": ["office_of_autonomous_entity"],
     "sources": ["anac_l190", "ipa_sfe", "ipa_enti", "office_overrides"]},
    {"id": "defence_industries_site", "family": "defence", "proposal": "R08", "verdict": "accept_with_changes",
     "label": "Stabilimento all'indirizzo dell'Agenzia Industrie Difesa",
     "text": "Indirizzo AUSA uguale a quello di una UO SFE dell'AID, unico occupante: unità dell'AID (padre da confermare).",
     "reasons": ["office_of_autonomous_entity"], "sources": ["ausa", "ipa_sfe", "anac_l190", "ipa_enti"]},
    {"id": "justice_office", "family": "justice_other", "proposal": "R-GA02", "verdict": "accept_with_changes",
     "label": "Uffici della Giustizia", "text": "UEPE, istituti penitenziari, PRAP, CISIA, giustizia minorile, OPG, "
     "archivi notarili, UNEP, giudici di pace (nome; per la prima accoglienza anche il file L.190 su giustizia.it) → "
     "Ministero della giustizia (m_dg); TRGA di Bolzano → giustizia amministrativa (cds).",
     "reasons": ["office_of_ipa_entity"], "sources": ["ipa_ou_20261201", "ipa_enti", "ausa", "anac_l190", "l_81_2014"]},
    {"id": "culture_office", "family": "justice_other", "proposal": "R-GA03", "verdict": "accept_with_changes",
     "label": "Uffici del Ministero della cultura",
     "text": "Soprintendenze, DG soppresse, uffici non autonomi → m_bac; uffici sotto un istituto con autonomia speciale "
             "nell'albero UO di IPA → quell'istituto.", "reasons": ["office_of_ipa_entity", "office_of_autonomous_entity"],
     "sources": ["ipa_ou_20261201", "ipa_enti", "ausa", "anac_l190", "dpcm_57_2024"]},
    {"id": "health_office", "family": "justice_other", "proposal": "R-GA04", "verdict": "accept",
     "label": "Uffici del Ministero della salute", "text": "USMAF-SASN, uffici veterinari, DG → m_sa.",
     "reasons": ["office_of_ipa_entity"], "sources": ["ipa_ou_20261201", "ipa_enti", "ausa"]},
    {"id": "transport_office", "family": "justice_other", "proposal": "R-GA05", "verdict": "accept_with_changes",
     "label": "Uffici del MIT", "text": "USTIF, motorizzazione e centri prova, direzioni e SIIT → m_inf.",
     "reasons": ["office_of_ipa_entity"], "sources": ["ipa_ou_20261201", "ipa_enti", "ausa", "dl_109_2018_art12"]},
    {"id": "ministry_office_other", "family": "justice_other", "proposal": "R-GA06", "verdict": "accept",
     "label": "Uffici di altri ministeri", "text": "Direzioni provinciali del lavoro → INL; ICQRF → m_paf; DG ambiente → m_amte.",
     "reasons": ["office_of_ipa_entity"], "sources": ["ipa_ou_20261201", "ipa_enti", "ausa"]},
    {"id": "school_annexed_to_boarding", "family": "schools", "proposal": "R01 (correzione)", "verdict": "accept_with_changes",
     "label": "Scuola annessa a un convitto",
     "text": "Codice MIM attivo con caratteristica «annesso a convitto»: articolazione del convitto in IPA.",
     "reasons": ["office_of_ipa_entity"], "sources": ["mim_school_registry", "ipa_enti_20261201", "ipa_pec_history"]},
    {"id": "school_office_mim", "family": "schools", "proposal": "R05", "verdict": "accept_with_changes",
     "label": "Uffici scolastici del MIM",
     "text": "0.5.2: un ente autonomo per ufficio scolastico regionale (d.lgs. 300/1999 art. 75 c.3); ex provveditorati, "
             "USP, ambiti territoriali e CSA sono sue articolazioni, anche con una sezione AT propria; ufficio regionale "
             "da SFE (UO «Ambito Territoriale di …») o dalla regione AUSA.",
     "reasons": ["office_of_autonomous_entity"],
     "sources": ["ipa_sfe", "ipa_enti", "office_overrides", "ausa", "base_run", "dlgs_300_1999_art75"]},
    {"id": "school_regional_office", "family": "schools", "proposal": "0.5.2 (casi particolari)", "verdict": "accept",
     "label": "Ufficio scolastico regionale",
     "text": "0.5.2: l'ufficio scolastico regionale (CF della UO SFE «RicezioneFattureContabilitaGenerale-<regione>» di "
             "m_pi) è un ente autonomo collegato al Ministero dell'istruzione e un'amministrazione dello Stato: incluso, "
             "qualunque sia la categoria del registro ANAC.",
     "reasons": ["public_administration_category"],
     "sources": ["ipa_sfe", "office_overrides", "dlgs_300_1999_art75"]},
    {"id": "legal_person_by_law", "family": "justice_other", "proposal": "0.5.2 (casi particolari)", "verdict": "accept",
     "label": "Ente con personalità giuridica per legge",
     "text": "0.5.2: un CF che SFE mette sotto un ministero ma che è un ente con personalità giuridica propria per legge "
             "(Fondo edifici di culto, L. 222/1985 artt. 55-56, unità a sé nell'elenco ISTAT S13; Fondo di assistenza "
             "per il personale della Polizia di Stato, d.P.R. 244/2010 art. 1) è un ente autonomo collegato al "
             "ministero e, come amministrazione pubblica, va incluso.",
     "reasons": ["public_administration_category"],
     "sources": ["ipa_sfe", "office_overrides", "istat_s13_2026_text", "l_222_1985_art55", "l_222_1985_art56",
                 "dpr_244_2010"]},
    # --- già in IPA ----------------------------------------------------------------------------------------------
    {"id": "ipa_registered_after_reconcile", "family": "reconcile", "proposal": "verifica dei dati 0.5, punto 5",
     "verdict": "accept", "label": "Iscritto in IndicePA dopo l'11/11",
     "text": "Il CF è già un ente nel dump IndicePA del 1/12/2026 (non in quello dell'11/11 usato per la "
             "riconciliazione): non va più proposto per l'iscrizione.",
     "reasons": ["already_in_ipa"], "sources": ["ipa_enti_20261201", "ipa_enti"]},
    {"id": "municipality_other_cf", "family": "ceased", "proposal": "R08", "verdict": "accept",
     "label": "Comune già in IPA con un altro CF", "text": "Comune attivo (ISTAT) già in IPA con lo stesso codice ISTAT.",
     "reasons": ["already_in_ipa"], "sources": ["istat_municipalities", "ipa_enti"]},
    {"id": "professional_order_in_ipa", "family": "non_pa", "proposal": "R08", "verdict": "accept",
     "label": "Ordine professionale già in IPA", "text": "Stessa denominazione in IPA con un altro CF.",
     "reasons": ["already_in_ipa"], "sources": ["ipa_enti"]},
    # --- soppressi, fusi, accorpati ------------------------------------------------------------------------------
    {"id": "chamber_of_commerce_merged", "family": "justice_other", "proposal": "R-GA01 / R04", "verdict": "accept_with_changes",
     "label": "Camere di commercio accorpate", "text": "Camera provinciale accorpata (DM MISE 16/2/2018): successore la "
     "camera accorpata in IPA, dalla provincia AUSA.", "reasons": ["merged_into_ipa_entity"],
     "sources": ["gu_2018_057", "gu_2018_057_dm", "gu_2017_219", "dlgs_219_2016", "ipa_enti_20261201",
                 "ipa_pec_history", "ausa"]},
    {"id": "port_authority_merged", "family": "justice_other", "proposal": "R-GA07 / R09", "verdict": "accept_with_changes",
     "label": "Autorità portuali", "text": "Autorità portuali sostituite dalle Autorità di sistema portuale (d.lgs. 169/2016).",
     "reasons": ["merged_into_ipa_entity"], "sources": ["gu_2016_203", "dlgs_169_2016", "ipa_enti"]},
    {"id": "state_body_suppressed", "family": "justice_other", "proposal": "R-GA07", "verdict": "accept_with_changes",
     "label": "Enti statali soppressi per legge", "text": "Autorità di bacino, INEA, ANSF, Unità per la campagna "
     "vaccinale: successore in IPA per legge.", "reasons": ["merged_into_ipa_entity"],
     "sources": ["gu_2017_027", "dl_109_2018_art12", "dl_24_2022_art2", "ipa_enti"]},
    {"id": "health_reform", "family": "ceased", "proposal": "R05", "verdict": "accept_with_changes",
     "label": "Aziende sanitarie riordinate", "text": "Aziende sanitarie e ospedaliere soppresse o incorporate dalle "
     "riforme regionali (tabella rivista con legge e successore).", "reasons": ["merged_into_ipa_entity", "ceased"],
     "sources": ["gu_3s_2016_025", "ipa_pec_history", "ipa_enti", "anac_cig_2024_2025"]},
    {"id": "local_body_suppressed", "family": "ceased", "proposal": "R06", "verdict": "accept",
     "label": "Comunità montane e province soppresse", "text": "Tabella rivista con legge, decorrenza e successore.",
     "reasons": ["merged_into_ipa_entity", "ceased"], "sources": ["l_56_2014", "ipa_enti", "anac_cig_2024_2025"]},
    {"id": "municipality_merged", "family": "ceased", "proposal": "R02", "verdict": "accept",
     "label": "Comuni fusi o incorporati", "text": "Comune nell'elenco ISTAT dei soppressi: successore il comune di "
     "destinazione, in IPA per codice ISTAT; legge regionale dalle variazioni ISTAT.", "reasons": ["merged_into_ipa_entity"],
     "sources": ["istat_suppressed", "istat_variations", "istat_municipalities", "ipa_enti", "ipa_pec_history"]},
    {"id": "professional_order_merged", "family": "non_pa", "proposal": "R05", "verdict": "accept_with_changes",
     "label": "Collegi IPASVI accorpati", "text": "Collegi di Firenze e Pistoia confluiti nell'OPI interprovinciale (ciifp).",
     "reasons": ["merged_into_ipa_entity"], "sources": ["ipa_enti", "ausa", "ipa_categories"]},
    {"id": "student_aid_merged", "family": "schools", "proposal": "R06", "verdict": "accept_with_changes",
     "label": "Enti per il diritto allo studio accorpati", "text": "ADISU, EDISU, ERSU, ARSSU accorpati nell'unico ente "
     "regionale in IPA (categoria L15); legge regionale non congelata.", "reasons": ["merged_into_ipa_entity"],
     "sources": ["ipa_enti_20261201", "ausa"]},
    # --- scuole --------------------------------------------------------------------------------------------------
    {"id": "school_ipa_history", "family": "schools", "proposal": "R01", "verdict": "accept_with_changes",
     "label": "Scuole cancellate da IndicePA", "text": "Il CF era una scuola statale in IPA (storico) con un codice oggi "
     "cancellato; successore dai plessi nelle anagrafi MIM 2015/16-2026/27.",
     "reasons": ["merged_into_ipa_entity", "already_in_ipa", "ceased"],
     "sources": ["ipa_pec_history", "ipa_domicile_history", "ipa_aoo_ceased", "ipa_enti_20261201", "mim_school_registry", "ausa"]},
    {"id": "school_mim_website", "family": "schools", "proposal": "R02", "verdict": "accept_with_changes",
     "label": "Scuole riconosciute dal sito (anagrafe MIM)", "text": "Il sito del file L.190 è quello di una scuola "
     "nell'anagrafe MIM: successore come sopra.", "reasons": ["merged_into_ipa_entity", "ceased"],
     "sources": ["expand_db", "mim_school_registry", "ipa_enti_20261201", "ausa"]},
    {"id": "school_mim_name", "family": "schools", "proposal": "R03", "verdict": "accept_with_changes",
     "label": "Scuole abbinate per nome e comune", "text": "Abbinamento nome+comune all'anagrafe MIM (da rivedere).",
     "reasons": ["merged_into_ipa_entity", "already_in_ipa", "ceased"],
     "sources": ["mim_school_registry", "ausa", "ipa_enti_20261201"]},
    {"id": "school_type_only", "family": "schools", "proposal": "R04", "verdict": "accept_with_changes",
     "label": "Scuole statali riconosciute solo dal nome", "text": "Tipologia di scuola statale nel nome e CF assente da "
     "IPA, dallo storico e dai siti MIM: non è una scuola attuale con quel CF.",
     "reasons": ["ceased", "merged_into_ipa_entity"], "sources": ["mim_school_registry", "ipa_enti_20261201", "expand_db"]},
    # --- cancellati da IPA ---------------------------------------------------------------------------------------
    {"id": "ipa_cancelled_body", "family": "ceased", "proposal": "R03", "verdict": "accept_with_changes",
     "label": "Enti pubblici cancellati da IndicePA senza attività", "text": "Ente di diritto pubblico cancellato da IPA "
     "e senza CIG 2024-2025 dopo la cancellazione.", "reasons": ["ceased", "merged_into_ipa_entity"],
     "sources": ["ipa_pec_history", "ipa_domicile_history", "ipa_enti", "anac_cig_2024_2025"]},
    # --- controllo pubblico --------------------------------------------------------------------------------------
    {"id": "listed_instruments", "family": "non_pa", "proposal": "R02", "verdict": "accept_with_changes",
     "label": "Quotate per strumenti finanziari", "text": "Emittenti di strumenti quotati diversi dalle azioni (MEF): "
     "società quotate per il TUSP, escluse dall'art. 2-bis c.2 lett. b e dal CAD lett. c.",
     "reasons": ["listed_company"], "sources": ["mef_2023", "tusp_art2", "dlgs_33_2013_art2bis", "cad_art2"]},
    {"id": "private_law_body_mef", "family": "non_pa", "proposal": "R03", "verdict": "accept_with_changes",
     "label": "Fondazioni e associazioni in controllo pubblico", "text": "Enti di diritto privato non societari: il CAD "
     "art. 2 c.2 lett. c vale solo per le società; non nell'elenco S13.", "reasons": ["private_law_body"],
     "sources": ["mef_2023", "istat_s13_2026", "istat_s13_2026_text", "cad_art2", "dlgs_33_2013_art2bis"]},
    {"id": "professional_order_include", "family": "non_pa", "proposal": "R09", "verdict": "accept_with_changes",
     "label": "Ordine professionale da includere", "text": "Ordine professionale (ente pubblico non economico) assente "
     "da IPA.", "reasons": ["public_administration_category"], "sources": ["ipa_enti", "ipa_categories"]},
]
FLAGS = {  # codice → (etichetta, regola d'origine)
    "removed_from_ipa": ("Cancellato da IndicePA, cessazione non provata", "R-GA08"),
    "chamber_special_company": ("Azienda speciale di una camera di commercio", "R-GA09"),
    "liquidation_no_cig": ("In liquidazione e senza CIG 2024-2025", "R10 cessati"),
    "minority_control_review": ("Controllo pubblico dichiarato da una minoranza: da verificare", "non-pa, revisione"),
    "listed_public_service_review": ("Quotata che gestisce servizi pubblici: da verificare", "non-pa R02"),
    "private_body_public_service_review": ("Ente privato che gestisce servizi alla persona: da verificare", "non-pa R03"),
    "school_active_not_in_ipa": ("Scuola attiva nel MIM ma non trovata in IPA: da verificare", "scuole R00 (respinta)"),
    "successor_uncertain": ("Successore incerto", "scuole R01-R04"),
    "successor_by_name_in_comune": ("Successore per nome nello stesso comune (non dal sito)", "scuole R02"),
    "own_domain_at_unverified": ("Ufficio con sezione AT propria non confermata", "scuole R05"),
    "ipab_possibly_privatised": ("IPAB forse trasformata in ente privato", "cessati R03"),
}
FLAG_RULES = {"removed_from_ipa", "chamber_special_company", "liquidation_no_cig", "minority_control_review"}
PRECEDENCE = [r["id"] for r in PRUNING_RULES]
BY_ID = {r["id"]: r for r in BASE_RULES + PRUNING_RULES}
for _r in PRUNING_RULES:
    _r.setdefault("decision", DECISION)
