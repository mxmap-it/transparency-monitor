"""Famiglia «giustizia e altri uffici statali»: uffici periferici di Giustizia, Cultura, Salute, MIT e altri ministeri;
camere di commercio accorpate; enti statali soppressi con successore in IPA; segnalazioni (cancellati da IPA,
aziende speciali camerali).

- `chamber_of_commerce_merged` (R-GA01): vecchia camera provinciale → camera accorpata in IPA (DM MISE 16/2/2018,
  GU SG 57/2018, all. A e B; d.lgs. 219/2016). Provincia da AUSA (sigla) → tabella CCIAA_SUCC.
- `justice_office`, `culture_office`, `health_office`, `transport_office`, `ministry_office_other` (R-GA02..06):
  denominazione di ufficio periferico (regex per tipo) → ente IPA di appartenenza; evidenza per riga: UO IPA dello
  stesso ente nello stesso comune ISTAT dell'indirizzo AUSA.
- `port_authority_merged`, `state_body_suppressed` (R-GA07): ente soppresso per legge, successore in IPA.
- `legal_person_by_law` (0.5.2, casi particolari): CF che SFE mette sotto un ministero ma che è un ente con
  personalità giuridica propria per legge (testo congelato da Normattiva, frase controllata a ogni esecuzione): ente
  autonomo collegato (riga `separate` di office_overrides.csv) e amministrazione pubblica da includere.
- segnalazioni: `removed_from_ipa` (R-GA08, CF cancellato da IPA senza seconda fonte che provi la cessazione),
  `chamber_special_company` (R-GA09, azienda speciale di una camera di commercio).
Correzioni dei verificatori (1/12/2026, scratchpad ipaexp05/verify-ga): regex più larghe (archivi notarili, UNEP,
giudici di pace, provveditorati abbreviati, prima accoglienza solo con «giustizia» o «minori», polizia
penitenziaria, «sovrintendenza», direzioni del MIT), Rocca di Gradara alla Direzione regionale Musei nazionali
Marche, un solo criterio per i predecessori (al Ministero della cultura, senza decreto di confluenza), DG Turismo
non applicata (norma non congelata).
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from .common import Ctx, Decision, OFFICE_REASONS, host_of, scrub

CCIAA_SUCC = {
    "PR": ("ccem", "all. B: Parma, Piacenza, Reggio Emilia → CCIAA dell'Emilia"),
    "PC": ("ccem", "all. B: Parma, Piacenza, Reggio Emilia → CCIAA dell'Emilia"),
    "RE": ("ccem", "all. B: Parma, Piacenza, Reggio Emilia → CCIAA dell'Emilia"),
    "PG": ("cciaapg", "all. B: Perugia, Terni → CCIAA dell'Umbria"),
    "TR": ("cciaapg", "all. B: Perugia, Terni → CCIAA dell'Umbria"),
    "MT": ("cciaab", "all. B: Matera, Potenza → CCIAA della Basilicata"),
    "PZ": ("cciaab", "all. B: Matera, Potenza → CCIAA della Basilicata"),
    "LU": ("9RY1HG7E", "all. B: Lucca, Massa Carrara, Pisa → CCIAA della Toscana Nord-Ovest"),
    "MS": ("9RY1HG7E", "all. B: Lucca, Massa Carrara, Pisa → CCIAA della Toscana Nord-Ovest"),
    "PI": ("9RY1HG7E", "all. B: Lucca, Massa Carrara, Pisa → CCIAA della Toscana Nord-Ovest"),
    "AL": ("cciaaaa", "all. B: Alessandria, Asti → CCIAA di Alessandria-Asti"),
    "AT": ("cciaaaa", "all. B: Alessandria, Asti → CCIAA di Alessandria-Asti"),
    "AN": ("cciaan", "all. B: Ancona, Ascoli Piceno, Fermo, Macerata, Pesaro e Urbino → CCIAA delle Marche"),
    "AP": ("cciaan", "all. B: Ancona, Ascoli Piceno, Fermo, Macerata, Pesaro e Urbino → CCIAA delle Marche"),
    "FM": ("cciaan", "all. B: Ancona, Ascoli Piceno, Fermo, Macerata, Pesaro e Urbino → CCIAA delle Marche"),
    "MC": ("cciaan", "all. B: Ancona, Ascoli Piceno, Fermo, Macerata, Pesaro e Urbino → CCIAA delle Marche"),
    "PU": ("cciaan", "all. B: Ancona, Ascoli Piceno, Fermo, Macerata, Pesaro e Urbino → CCIAA delle Marche"),
    "AR": ("ccas", "all. B: Arezzo, Siena → CCIAA di Arezzo-Siena"),
    "SI": ("ccas", "all. B: Arezzo, Siena → CCIAA di Arezzo-Siena"),
    "BI": ("ccbvn", "all. B: Biella e Vercelli, Novara, Verbano Cusio Ossola → CCIAA Monte Rosa Laghi Alto Piemonte"),
    "VC": ("ccbvn", "all. B: Biella e Vercelli, Novara, Verbano Cusio Ossola → CCIAA Monte Rosa Laghi Alto Piemonte"),
    "NO": ("ccbvn", "all. B: Biella e Vercelli, Novara, Verbano Cusio Ossola → CCIAA Monte Rosa Laghi Alto Piemonte"),
    "VB": ("ccbvn", "all. B: Biella e Vercelli, Novara, Verbano Cusio Ossola → CCIAA Monte Rosa Laghi Alto Piemonte"),
    "BR": ("3KAFLSAH", "all. B: Brindisi, Taranto → CCIAA di Brindisi-Taranto"),
    "TA": ("3KAFLSAH", "all. B: Brindisi, Taranto → CCIAA di Brindisi-Taranto"),
    "CA": ("cciacaor", "all. B: Cagliari, Oristano → CCIAA di Cagliari-Oristano"),
    "OR": ("cciacaor", "all. B: Cagliari, Oristano → CCIAA di Cagliari-Oristano"),
    "CO": ("cccl", "all. B: Como, Lecco → CCIAA di Como-Lecco"),
    "LC": ("cccl", "all. B: Como, Lecco → CCIAA di Como-Lecco"),
    "CR": ("GY7G6Z8F", "all. B: Cremona, Mantova, Pavia → CCIAA di Cremona-Mantova-Pavia"),
    "MN": ("GY7G6Z8F", "all. B: Cremona, Mantova, Pavia → CCIAA di Cremona-Mantova-Pavia"),
    "PV": ("GY7G6Z8F", "all. B: Cremona, Mantova, Pavia → CCIAA di Cremona-Mantova-Pavia"),
    "FE": ("cciaafr", "all. B: Ferrara, Ravenna → CCIAA di Ferrara e Ravenna"),
    "RA": ("cciaafr", "all. B: Ferrara, Ravenna → CCIAA di Ferrara e Ravenna"),
    "FR": ("cciaafl", "all. B: Frosinone, Latina → CCIAA di Frosinone-Latina"),
    "LT": ("cciaafl", "all. B: Frosinone, Latina → CCIAA di Frosinone-Latina"),
    "PT": ("cciaapp", "all. B: Pistoia, Prato → CCIAA di Pistoia-Prato"),
    "PO": ("cciaapp", "all. B: Pistoia, Prato → CCIAA di Pistoia-Prato"),
    "PN": ("cciaapu", "all. B: Pordenone, Udine → CCIAA di Pordenone-Udine"),
    "UD": ("cciaapu", "all. B: Pordenone, Udine → CCIAA di Pordenone-Udine"),
    "RI": ("cciaarv", "all. B: Rieti, Viterbo → CCIAA di Rieti-Viterbo"),
    "VT": ("cciaarv", "all. B: Rieti, Viterbo → CCIAA di Rieti-Viterbo"),
    "CZ": ("cciaaccv", "all. B: Catanzaro, Crotone, Vibo Valentia → CCIAA di Catanzaro, Crotone e Vibo Valentia"),
    "KR": ("cciaaccv", "all. B: Catanzaro, Crotone, Vibo Valentia → CCIAA di Catanzaro, Crotone e Vibo Valentia"),
    "VV": ("cciaaccv", "all. B: Catanzaro, Crotone, Vibo Valentia → CCIAA di Catanzaro, Crotone e Vibo Valentia"),
    "FC": ("ccrfcr", "all. A: CCIAA della Romagna - Forlì-Cesena e Rimini"),
    "RN": ("ccrfcr", "all. A: CCIAA della Romagna - Forlì-Cesena e Rimini"),
    "CH": ("cciachpe", "all. A: CCIAA Chieti Pescara"),
    "PE": ("cciachpe", "all. A: CCIAA Chieti Pescara"),
    "MI": ("ccmm", "all. A: CCIAA Metropolitana di Milano - Monza-Brianza - Lodi"),
    "MB": ("ccmm", "all. A: CCIAA Metropolitana di Milano - Monza-Brianza - Lodi"),
    "LO": ("ccmm", "all. A: CCIAA Metropolitana di Milano - Monza-Brianza - Lodi"),
    "CT": ("cciarso", "all. A: CCIAA di Catania, Ragusa e Siracusa della Sicilia orientale"),
    "RG": ("cciarso", "all. A: CCIAA di Catania, Ragusa e Siracusa della Sicilia orientale"),
    "SR": ("cciarso", "all. A: CCIAA di Catania, Ragusa e Siracusa della Sicilia orientale"),
    "PA": ("cciaa", "all. A: CCIAA di Palermo ed Enna"),
    "EN": ("cciaa", "all. A: CCIAA di Palermo ed Enna"),
    "TV": ("cciaatb", "all. A: CCIAA di Treviso - Belluno"),
    "BL": ("cciaatb", "all. A: CCIAA di Treviso - Belluno"),
    "VE": ("cciaadl", "all. A: CCIAA di Venezia Rovigo Delta-Lagunare"),
    "RO": ("cciaadl", "all. A: CCIAA di Venezia Rovigo Delta-Lagunare"),
    "IM": ("cciaardl", "all. A: CCIAA Riviere di Liguria - Imperia La Spezia Savona"),
    "SP": ("cciaardl", "all. A: CCIAA Riviere di Liguria - Imperia La Spezia Savona"),
    "SV": ("cciaardl", "all. A: CCIAA Riviere di Liguria - Imperia La Spezia Savona"),
    "AQ": ("cciaags", "all. A: CCIAA del Gran Sasso d'Italia (L'Aquila e Teramo)"),
    "TE": ("cciaags", "all. A: CCIAA del Gran Sasso d'Italia (L'Aquila e Teramo; decreto istitutivo non congelato)"),
    "CB": ("ccm", "all. A: CCIAA del Molise (Campobasso e Isernia)"),
    "IS": ("ccm", "all. A: CCIAA del Molise (Campobasso e Isernia; decreto istitutivo non congelato)"),
    "GR": ("ccmt", "all. A: CCIAA della Maremma e del Tirreno (Livorno e Grosseto; decreto istitutivo non congelato)"),
    "LI": ("ccmt", "all. A: CCIAA della Maremma e del Tirreno (Livorno e Grosseto)"),
    "AV": ("cciaais", "all. A: CCIAA Irpinia Sannio (Avellino e Benevento)"),
    "BN": ("cciaais", "all. A: CCIAA Irpinia Sannio (Avellino e Benevento)"),
    "GO": ("cciaavg", "all. A: CCIAA Venezia Giulia (Gorizia e Trieste)"),
    "TS": ("cciaavg", "all. A: CCIAA Venezia Giulia (Gorizia e Trieste)"),
}
CANDIDATE_PROV = {"TE", "IS", "GR"}   # decreto istitutivo non scaricato: livello candidato
CCIAA_RX = re.compile(r"CAMERA (DI )?COMM|C\.C\.I\.A\.A|\bCCIAA\b", re.I)
NOT_CHAMBER = re.compile(r"AZIENDA|AZ\.|SPECIALE|S\.R\.L|SOCIETA|CONSORTILE|UNIONE REGIONALE|HOUSE", re.I)
NAME_PROV = {"ROVIGO": "RO", "PISTOIA": "PT", "UDINE": "UD", "PESARO": "PU", "VITERBO": "VT", "LUCCA": "LU",
             "PRATO": "PO", "MONZA": "MB", "CHIETI": "CH", "PIACENZA": "PC", "TRIESTE": "TS"}

# (tipo, regex sulla denominazione, ente IPA, parola chiave della UO omologa, regola)
TYPES = [
    ("dg_uepe", r"ESEC(UZIONE|\.)? ?PENALE ESTERNA|\bU\.?E\.?P\.?E\b", "m_dg", r"ESECUZIONE PENALE ESTERNA|\bEPE\b"),
    ("dg_dap_other", r"AGENTI DI CUSTODIA|POLIZIA PENITENZIARIA|GRUPPO OPERATIVO MOBILE|MAGAZZINO VESTIARIO "
                     r"CASERMAGGIO I\.I\.P\.P|MIN\.? ?GIUSTIZIA DIPART\.? ?AMM|^MAGAZZ CENTRALE VESTIARIO$", "m_dg", r"$^"),
    ("dg_penitentiary", r"CASA CIRCONDARIALE|CASA (DI )?RECLUSIONE|CASA RECLUSIONE|ISTITUTI? PENITENZIARI|\bI\.I\.P\.P\b",
     "m_dg", r"CASA CIRCONDARIALE|CASA (DI )?RECLUSIONE|ISTITUTO PENITENZIARIO"),
    ("dg_prap", r"PROVV(EDITORATO)?\.? ?REG(IONALE|\.)?.{0,20}(AMM(INISTRAZIONE|IN)?\.? ?PEN|PENITENZ)|D\.?P\.?A\.? ?PROVV|"
                r"PROVVEDITORATO REGIONALE AMMINISTRAZIONE PENITENZIARIA|PENITENZIARIA PROVV(EDITORATO|\.?TO)\.? ?REG",
     "m_dg", r"PROVVEDITORATO REGIONALE"),
    ("dg_juvenile", r"GIUSTIZIA MINORILE|OSSERVAZIONE PER MINORI|SERVIZIO SOCIALE PER MINORENNI|"
                    r"ISTITUTO PENALE (PER I )?MINOR|(GIUSTIZIA|MINOR).*PRIMA ?ACCOGLIENZA|PRIMA ?ACCOGLIENZA.*(GIUSTIZIA|MINOR)",
     "m_dg", r"MINORIL|PRIMA ACCOGLIENZA|SERVIZIO SOCIALE|PENALE PER I MINORENNI"),
    # «prima accoglienza» da sola è anche dei centri comunali per migranti: vale solo con il file L.190 su giustizia.it
    ("dg_juvenile_l190", r"PRIMA ?ACCOGLIENZA", "m_dg", r"PRIMA ACCOGLIENZA|MINORIL"),
    ("dg_cisia", r"C\.I\.S\.I\.A|COORD(INAMENTO)?\.? ?INTER(DISTR|\.)|SISTEMI INFORMATIVI AUTOMATIZZATI", "m_dg",
     r"COORDINAMENTO INTERDISTRETTUALE|SISTEMI INFORMATIVI"),
    ("dg_opg", r"OSPEDALE PSICHIATRICO GIUDIZIARIO", "m_dg", r"$^"),
    ("dg_notary_archive", r"ARCHIVI?O? NOTARIL", "m_dg", r"ARCHIVIO NOTARILE"),
    ("dg_bailiffs", r"UFFICIALI GIUDIZIARI|\bU\.?N\.?E\.?P\b", "m_dg", r"UFFICIALI GIUDIZIARI|UNEP"),
    ("dg_justice_peace", r"GIUDICE DI PACE", "m_dg", r"GIUDICE DI PACE"),
    ("cds_tar", r"\bT\.?A\.?R\b|TRIBUNALE AMMINISTRATIVO|GIUSTIZIA AMMINISTRATIVA", "cds", r"BOLZANO|TRIBUNALE"),
    ("sa_usmaf", r"SANITA'? MARITTIMA|\bU\.?S\.?M\.?A\.?F|S\.A\.S\.N", "m_sa", r"USMAF|SASN"),
    ("sa_vet", r"VETERINARIO", "m_sa", r"VETERINARI|PCF|UVAC|PIF"),
    ("sa_other", r"MIN(IST)?(ERO|\.)? ?(DELLA )?SALUTE", "m_sa", r"$^"),
    ("inf_ustif", r"IMP(IANTI|\.)? ?FISSI", "m_inf", r"IMPIANTI FISSI|USTIF"),
    ("inf_mctc", r"M\.?C\.?T\.?C|MOTORIZZAZIONE CIVILE|CENTRO PROVA AUTOVEICOLI", "m_inf",
     r"MOTORIZZAZIONE|CENTRO PROVA|PROVA AUTOVEICOLI"),
    ("inf_dg", r"MINISTERO (DELLE INFRASTRUTTURE|DEI TRASPORTI)|MIN\.? ?INFR|S\.I\.I\.T", "m_inf", r"$^"),
    ("paf_icqrf", r"ISPETTORATO CEN.{0,5}TRALE PER IL CONTROLLO DELLA QUALITA|\bI\.?C\.?Q\.?R\.?F", "m_paf",
     r"ICQRF|REPRESSIONE FRODI|QUALITA"),
    ("amte_dg", r"MINISTERO AMBIENTE|MINISTERO DELL'AMBIENTE", "m_amte", r"$^"),
    ("bac_soprintendenza", r"SO[PV]R+INTEND", "m_bac", r"SOPRINTENDENZA (ARCHEOLOGIA|SPECIALE)|BELLE ARTI"),
    ("bac_dg", r"MINISTERO (PER )?I BENI (E LE ATTIVITA'?)? ?CULTURALI|MINISTERO DEI BENI CULTURALI", "m_bac", r"$^"),
    ("bac_other", r"BIBLIOTECA DI ARCHEOLOGIA E STORIA DELL'ARTE|CENACOLO VINCIANO|ROCCA DI GRADARA", "m_bac",
     r"BIBLIOTECA|CENACOLO|GRADARA|MUSEI"),
    ("lps_dpl", r"DIREZIONE (PROVINCIALE|TERRITORIALE) DEL LAVORO", "inlavoro", r"ISPETTORATO (TERRITORIALE|D.AREA)"),
]
RULE_OF = {"dg": "justice_office", "cds": "justice_office", "bac": "culture_office", "sa": "health_office",
           "inf": "transport_office", "paf": "ministry_office_other", "amte": "ministry_office_other",
           "lps": "ministry_office_other"}
TEXT_OF = {"justice_office": "Ufficio periferico del Ministero della giustizia o della giustizia amministrativa",
           "culture_office": "Ufficio del Ministero della cultura senza autonomia speciale",
           "health_office": "Ufficio periferico del Ministero della salute",
           "transport_office": "Ufficio del Ministero delle infrastrutture e dei trasporti",
           "ministry_office_other": "Ufficio periferico di un ministero o di un'agenzia statale"}
EXCLUDE_NAME = re.compile(r"AZIENDA SPECIALE|S\.P\.A|S\.R\.L|FONDAZIONE|SOCIETA'|POLIZIA(?! PENITENZIARIA)|QUESTURA|"
                          r"CARABINIERI|VIGILI DEL FUOCO", re.I)
COAST_GUARD_NAME = re.compile(r"CIRCONDARIALE MARITTIMO|CAPITANERIA DI PORTO|LOCAMARE", re.I)
COAST_GUARD = ("80417530583", "Comando generale del Corpo delle capitanerie di porto - Guardia costiera",
               "Corpo delle capitanerie di porto - Guardia costiera")
# eccezioni per CF (prova per riga): (motivo, codice IPA, CF del padre, nome del padre, gruppo, evidenza)
OVERRIDES = {
    "97730670151": ("office_of_autonomous_entity", "", "97716720152",
                    "Direzione regionale Musei nazionali Lombardia", "",
                    "IPA UO 83O2OP «Museo del Cenacolo Vinciano - Milano» figlia di PEY8JN «Direzione regionale Musei "
                    "nazionali Lombardia» (istituto con autonomia speciale, DPCM 57/2024 art. 24)"),
    "94016960174": ("office_of_autonomous_entity", "", "97716720152",
                    "Direzione regionale Musei nazionali Lombardia", "",
                    "IPA UO ST986B «Grotte di Catullo e Museo archeologico di Sirmione» figlia di PEY8JN «Direzione "
                    "regionale Musei nazionali Lombardia» (istituto con autonomia speciale, DPCM 57/2024 art. 24)"),
    "80219830587": ("office_of_autonomous_entity", "", "96477020588", "Vittoriano e Palazzo Venezia", "",
                    "IPA UO FK4G7S «Biblioteca di Archeologia e Storia dell'Arte di Roma» figlia di SY6NCD «Vittoriano "
                    "e Palazzo Venezia» (istituto con autonomia speciale, DPCM 57/2024 art. 24)"),
    "92053430416": ("office_of_autonomous_entity", "", "91026490416",
                    "Palazzo ducale di Urbino - Direzione regionale Musei nazionali Marche", "",
                    "sito dichiarato (registro ANAC L.190) su musei.marche.beniculturali.it, cioè la Direzione "
                    "regionale Musei Marche, oggi «Palazzo ducale di Urbino - Direzione regionale musei nazionali "
                    "Marche» (91026490416, ente autonomo: DPCM 57/2024 art. 24 c.3 lett. b n.19)"),
    "80202150589": ("office_of_ipa_entity", "m_bac", "", "", "",
                    "ex Soprintendenza al Museo preistorico ed etnografico «L. Pigorini», confluita nel Museo delle "
                    "Civiltà: senza il decreto di confluenza congelato si attribuisce al Ministero della cultura "
                    "(criterio unico per i predecessori)"),
    "80218230581": ("office_of_ipa_entity", "m_bac", "", "", "",
                    "ex Soprintendenza speciale GNAM, oggi istituto autonomo: senza decreto di confluenza congelato si "
                    "attribuisce al Ministero della cultura (criterio unico per i predecessori)"),
    "80193150580": ("office_of_ipa_entity", "m_bac", "", "", "",
                    "Museo nazionale d'arte orientale, confluito nel Museo delle Civiltà: senza decreto di confluenza "
                    "congelato si attribuisce al Ministero della cultura (criterio unico per i predecessori)"),
    "80240910580": ("office_of_ipa_entity", "m_dg", "", "", "",
                    "sito dichiarato nel registro ANAC L.190: www.giustizia.it (magazzino centrale vestiario "
                    "dell'amministrazione penitenziaria, Roma)"),
}
NOT_APPLIED = {"97814710584"}   # DG Turismo ex MiBACT: DL 22/2021 non congelato, resta com'è (segnalata)

SUCCESSORS = [  # (regex, successore IPA, regola, base, fonti)
    (r"AUTORITA'? PORTUALE (DI )?GENOVA|AUTORITA'? PORTUALE DI SAVONA", "aspmalo", "port_authority_merged",
     "d.lgs. 169/2016 all. A: porti di Genova, Savona e Vado Ligure → AdSP del Mar Ligure occidentale"),
    (r"AUTORITA'? PORTUALE DI MARINA DI CARRARA", "aspmlo", "port_authority_merged",
     "d.lgs. 169/2016 all. A: porti di La Spezia e Marina di Carrara → AdSP del Mar Ligure orientale"),
    (r"AUTORITA'? PORTUALE PIOMBINO", "aspmt", "port_authority_merged",
     "d.lgs. 169/2016 all. A: porti di Livorno, Capraia, Piombino, Portoferraio, Rio Marina e Cavo → AdSP del Mar "
     "Tirreno settentrionale"),
    (r"AUTORITA'? PORTUALE DI (NAPOLI|SALERNO)", "aspmtc", "port_authority_merged",
     "d.lgs. 169/2016 all. A: porti di Napoli, Salerno e Castellammare di Stabia → AdSP del Mar Tirreno centrale"),
    (r"AUTORITA'? PORTUALE DI OLBIA", "APCag", "port_authority_merged",
     "d.lgs. 169/2016 all. A: porti di Cagliari, Olbia, Golfo Aranci… → AdSP del Mare di Sardegna"),
    (r"AUTORITA'? PORTUALE (DI )?(AUGUSTA|CATANIA)", "aspms", "port_authority_merged",
     "d.lgs. 169/2016 all. A: porti di Augusta e Catania → AdSP del Mare di Sicilia orientale"),
    (r"AUTORITA'? PORTUALE DI (BARI|BRINDISI)", "aspmm", "port_authority_merged",
     "d.lgs. 169/2016 all. A: porti di Bari, Brindisi, Manfredonia, Barletta e Monopoli → AdSP del Mare Adriatico "
     "meridionale"),
    (r"AUTORITA'? ?DI BACINO DEL FIUME (ARNO|SERCHIO)", "abdas", "state_body_suppressed",
     "DM 294/2016 (GU SG 27/2017) art. 1 c.2 e art. 12 c.1: soppressione e subentro dell'Autorità di bacino "
     "distrettuale dell'Appennino settentrionale"),
    (r"AUTORITA'? ?DI ?BACINO DEI FIUMI ISONZO", "abdda", "state_body_suppressed",
     "DM 294/2016 (GU SG 27/2017) art. 1 c.2 e art. 12 c.1: subentro dell'Autorità di bacino distrettuale delle Alpi "
     "orientali"),
    (r"ISTITUTO NAZIONALE DI ECONOMIA AGRARIA", "CRSA", "state_body_suppressed",
     "L. 190/2014 art. 1 c.381: l'INEA è incorporato nel CRA, che diventa CREA (testo da congelare: Normattiva serve "
     "solo una parte dell'articolo)"),
    (r"AGENZIA NAZIONALE PER LA SICUREZZA DELLE FERROVIE", "ansfisa", "state_body_suppressed",
     "DL 109/2018 art. 12: l'ANSF è soppressa e l'ANSFISA le succede a titolo universale"),
    (r"UNITA'?DI COMPLETAMENTO PER LA CAMPAGNA VACCINALE", "m_sa", "state_body_suppressed",
     "DL 24/2022 art. 2 c.2: dal 1/7/2023 l'Unità è soppressa e subentra il Ministero della salute"),
]


# 0.5.2: enti con personalità giuridica per legge che SFE mette sotto un ministero. Per CF: fonte congelata, frase
# che deve comparire nel testo (controllata a ogni esecuzione), riga attesa dell'elenco ISTAT S13 (o None)
LEGAL_PERSONS = {
    "97051910582": (("l_222_1985_art55", "in patrimonio unico con la denominazione di Fondo edifici di culto"),
                    ("l_222_1985_art56", "Il Fondo edifici di culto ha personalità giuridica"),
                    "Fondo edifici di culto"),
    "80183070582": (("dpr_244_2010", "dotato di personalità giuridica di diritto pubblico"),
                    None),
}


def _text(path) -> str:
    import html as _html
    s = re.sub(r"<[^>]+>", " ", path.read_text(encoding="utf-8", errors="replace"))
    return re.sub(r"\s+", " ", _html.unescape(s))


def legal_persons(ctx: Ctx) -> list[Decision]:
    out = []
    for cf, spec in sorted(LEGAL_PERSONS.items()):
        if cf not in ctx.run:
            continue
        *laws, s13_name = spec
        laws = [x for x in laws if x]
        o = ctx.overrides.get(cf)
        if not o or o.get("autonomy") != "autonomous":
            raise ValueError(f"legal_person_by_law: {cf} deve essere un ente autonomo in office_overrides.csv")
        ev = []
        for sid, phrase in laws:
            if phrase not in _text(ctx.files(sid)[0]):
                raise ValueError(f"legal_person_by_law: frase non trovata in {sid}: {phrase!r}")
            ev.append(f"{sid}: «{phrase}»")
        if s13_name:
            s13 = ctx.files("istat_s13_2026_text")[0].read_text(encoding="utf-8").splitlines()
            line = next((i + 1 for i, ln in enumerate(s13) if ln.strip() == s13_name), 0)
            if not line:
                raise ValueError(f"legal_person_by_law: {s13_name!r} non è nell'elenco S13")
            ev.append(f"elenco ISTAT S13 2026, riga {line}: «{s13_name}»")
        ev.append(f"SFE: fatture ricevute da UO di {o['parent_ipa_code']} con questo CF; ente autonomo collegato a "
                  f"{o['parent_ipa_code']} «{o['parent_name']}»")
        out.append(Decision(cf, "legal_person_by_law", "status", "public_administration_category",
                            confidence="measured", evidence="; ".join(ev)))
    return out


def run(ctx: Ctx) -> list[Decision]:
    out: list[Decision] = []
    out += legal_persons(ctx)
    out += chambers(ctx)
    out += state_offices(ctx)
    out += suppressed(ctx)
    out += flags(ctx)
    return out


def chambers(ctx: Ctx) -> list[Decision]:
    old = defaultdict(set)
    for cf, hs in ctx.ipa_history.items():
        for h in hs:
            if h["ds"] == "pec_ente_storico":
                old[cf].add(f"{h['code']} (cancellato {h['end'][:10]})")
    out = []
    for cf, x in ctx.run.items():
        if x["reason"] in ("office_of_ipa_entity", "already_in_ipa") or not CCIAA_RX.search(x["name"]) \
                or NOT_CHAMBER.search(x["name"]):
            continue
        prov = (ctx.ausa(cf).get("provincia_codice") or "").replace("IT-", "")
        if not prov:
            m = re.search(r"\b(" + "|".join(NAME_PROV) + r")\b", x["name"])
            prov = NAME_PROV.get(m.group(1), "") if m else ""
        if prov not in CCIAA_SUCC:
            continue
        code, ev = CCIAA_SUCC[prov]
        pcode, pcf, pname = ctx.ipa_entity(code)
        evidence = f"provincia AUSA {prov}; DM MISE 16/2/2018 {ev}; successore in IPA {code} ({pname})"
        if old.get(cf):
            evidence += "; ex ente IPA " + "; ".join(sorted(old[cf]))
        out.append(Decision(cf, "chamber_of_commerce_merged", "status", "merged_into_ipa_entity", pcode, pcf, pname,
                            confidence="candidate" if prov in CANDIDATE_PROV else "measured", evidence=evidence))
    return out


def state_offices(ctx: Ctx) -> list[Decision]:
    ou_by = defaultdict(list)
    for o in ctx.ou:
        ou_by[o["Codice_IPA"]].append(o)
    out = []
    for cf, x in ctx.run.items():
        if x["autonomy"] == "autonomous" or x["reason"] in OFFICE_REASONS or cf in NOT_APPLIED:
            continue
        if cf in OVERRIDES:
            reason, code, pcf, pname, group, ev = OVERRIDES[cf]
            rule = "justice_office" if code == "m_dg" else "culture_office"
            if code:
                code, pcf, pname = ctx.ipa_entity(code)
                text = TEXT_OF[rule]
            else:
                text = "Ufficio di un istituto del Ministero della cultura con autonomia speciale"
            out.append(Decision(cf, rule, "office", reason, code, pcf, pname, confidence="candidate", evidence=ev,
                                office_name=x["name"], group=group, extra={"text": text}))
            continue
        if EXCLUDE_NAME.search(x["name"]):
            continue
        if COAST_GUARD_NAME.search(x["name"]):
            out.append(Decision(cf, "coast_guard_l190_host", "office", "office_of_autonomous_entity", "",
                                COAST_GUARD[0], COAST_GUARD[1], confidence="candidate",
                                evidence="denominazione di ufficio marittimo periferico: unità del Corpo delle "
                                         "capitanerie di porto (un ente autonomo per corpo, decisione di Fabio)",
                                office_name=x["name"], group=COAST_GUARD[2],
                                extra={"text": f"articolazione del {COAST_GUARD[2]}", "by_name": True}))
            continue
        for tid, rx, parent, kw in TYPES:
            if not re.search(rx, x["name"], re.I):
                continue
            if tid == "dg_juvenile_l190" and not host_of(ctx.l190_url(cf)).endswith("giustizia.it"):
                continue
            rule = RULE_OF[tid.split("_")[0]]
            a = ctx.ausa(cf)
            comune = a.get("citta_codice", "")
            ev = [o for o in ou_by[parent] if o["Codice_comune_ISTAT"] == comune and re.search(kw, o["Descrizione_uo"], re.I)]
            if not ev and tid == "lps_dpl":   # comuni sardi: codici ISTAT cambiati, riscontro sul nome della sede
                city = a.get("citta_nome", "").title()
                ev = [o for o in ou_by[parent] if city and city in o["Descrizione_uo"]]
            evs = "; ".join(f"IPA UO {o['Codice_uni_uo']} «{o['Descrizione_uo']}» (comune {o['Codice_comune_ISTAT']})"
                            for o in ev[:2])
            evidence = f"tipo {tid} dalla denominazione; comune AUSA {a.get('citta_nome', '') or '-'}" + (
                f"; {evs}" if evs else "; nessuna UO IPA omologa nel comune (ufficio soppresso o accorpato)")
            code, pcf, pname = ctx.ipa_entity(parent)
            out.append(Decision(cf, rule, "office", "office_of_ipa_entity", code, pcf, pname, confidence="candidate",
                                evidence=scrub(evidence), office_name=x["name"], extra={"text": TEXT_OF[rule]}))
            break
    return out


def suppressed(ctx: Ctx) -> list[Decision]:
    out = []
    for cf, x in ctx.run.items():
        if x["reason"] in OFFICE_REASONS + ("already_in_ipa",):
            continue
        for rx, code, rule, basis in SUCCESSORS:
            if re.search(rx, x["name"], re.I):
                pcode, pcf, pname = ctx.ipa_entity(code)
                ev = f"{basis}; successore in IPA {pcode} ({pname}, CF {pcf}); comune AUSA " \
                     f"{ctx.ausa(cf).get('citta_nome', '') or '-'}"
                conf = "candidate" if code == "CRSA" else "measured"
                out.append(Decision(cf, rule, "status", "merged_into_ipa_entity", pcode, pcf, pname, confidence=conf,
                                    evidence=ev))
                break
    return out


def flags(ctx: Ctx) -> list[Decision]:
    out = []
    active = set(ctx.ipa_code_1201) | set(ctx.ipa_code_1111)
    for cf, x in ctx.run.items():
        if x["included"] != "true":
            continue
        h = [p for p in ctx.ipa_history.get(cf, []) if p["ds"] == "pec_ente_storico"]
        if not h or any(p["code"] in active for p in h):
            continue
        codes = sorted({p["code"] for p in h})
        cat = Counter(p["cat"] for p in h).most_common(1)[0][0]
        last = max(p["end"] for p in h)[:10]
        out.append(Decision(cf, "removed_from_ipa", "flag", flag="removed_from_ipa", confidence="measured",
                            evidence=f"IndicePA, storico delle PEC: ex codice {', '.join(codes)} («{cat}»), cancellato "
                                     f"il {last}; nessuna seconda fonte prova la cessazione"))
    for cf, x in ctx.run.items():
        if x["autonomy"] == "autonomous" or cf == "01873180440":   # Piceno Promozione: in revisione (MEF: attiva)
            continue
        if (re.search(r"AZIENDA ?/? ?SPECIALE", x["name"], re.I)
                and re.search(r"C\.?C\.?I\.?A\.?A|CAMERA DI COMMERCIO|CCIAA", x["name"], re.I)) \
                or cf in ("01516620497", "01586360933", "01601570995", "03011440926", "01523290086", "80048260634"):
            prov = (ctx.ausa(cf).get("provincia_codice") or "").replace("IT-", "")
            succ = CCIAA_SUCC.get(prov, (None, ""))[0]
            if not succ:
                com = ctx.ausa(cf).get("citta_codice")
                cand = [c for c, e in ctx.ipa_code_1201.items() if e["Codice_Categoria"] == "L35" and com
                        and com == e["Codice_comune_ISTAT"] and not re.search(r"Unione|Unioncamere", e["Denominazione_ente"], re.I)]
                succ = cand[0] if len(cand) == 1 else None
            ev = f"azienda speciale camerale (L. 580/1993 art. 2 c.5); camera di riferimento in IPA: {succ or 'n.d.'}"
            if re.search(r"\bEX\b", x["name"]):
                ev += "; denominazione «EX»: probabilmente cessata, da verificare"
            out.append(Decision(cf, "chamber_special_company", "flag", flag="chamber_special_company",
                                confidence="candidate", evidence=ev))
    return out
