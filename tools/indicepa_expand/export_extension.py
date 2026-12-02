"""indicepa-expand: export riproducibile dell'«estensione di IndicePA» (metodo indicepa-expand-extension-0.5.2).

Per ogni organizzazione di expand.sqlite (enti stazioni appaltanti in ANAC ma assenti da IndicePA) decide se,
secondo il criterio di METODO.md («Estensione di IndicePA»), dovrebbe stare in IndicePA e perché, oppure perché
no. Dalla 0.5.2 nessuna riga è tolta: persone fisiche e imprese individuali sono tra le non incluse con il loro motivo. Basi normative: diagnosi/indicepa-expand/
OBLIGATION-CLASS-2026-11.md; quelle che il repository non documenta sono marcate «da verificare».
0.2 (1/12/2026, decisione di Fabio): un CF che è un'articolazione di un ente già in IndicePA (mappa
lavoro/ipa/office-map-*.csv di tools/build_office_map.py: dataset SFE di IndicePA ed eccezioni riviste a mano) non è
un ente a sé: motivo `office_of_ipa_entity`, con l'ente di appartenenza; vale prima di ogni altro motivo.
0.3 (1/12/2026, decisione di Fabio): un ufficio con autonomia propria (sito e sezione AT propri, o autonomo per
legge: `autonomy = autonomous` nella mappa) è un ente a sé e torna alla classificazione normale; le colonne dicono
l'ente collegato e la base dell'autonomia.
0.4 (1/12/2026 sera, decisione di Fabio): le unità di un ente autonomo (Guardia costiera, Vigili del fuoco,
Esercito, Marina, Aeronautica) sono articolazioni di quell'ente: motivo `office_of_autonomous_entity`, con l'ente
nelle colonne `parent_*`; l'ente autonomo stesso segue la classificazione normale.
Denominazioni (2/12/2026, decisions/publication-2026-12-01.md): come le danno le fonti; Fabio ha revocato la regola
del 1/12 sera che toglieva quelle di società di persone, imprese di famiglia e condomini e i siti che ne ripetevano il
nome (integrità e originalità dei dati pubblici). Resta solo l'elenco rivisto a mano (WITHHELD_NAMES).
0.5 (1/12/2026 notte, decisione dell'agente su delega di Fabio, decisions/indicepa-expand-pruning-2026-12-01.md):
sfoltimento con regole riproducibili (tools/indicepa_expand/pruning/). Le articolazioni decise dalle regole entrano
nella mappa degli uffici (registry/office_rules.csv); gli altri motivi stanno in registry/entity_status.csv: successore
in IPA (`merged_into_ipa_entity`), cessato o soppresso (`ceased`), già in IPA con un altro identificativo
(`already_in_ipa`), quotata per strumenti finanziari (`listed_company`), ente di diritto privato non societario
(`private_law_body`), ordine professionale da includere. Ogni riga ha la regola (`rule_id`), l'evidenza
(`rule_evidence`), il tipo di legame con l'ente delle colonne `parent_*` (`parent_relation`) e le segnalazioni che non
cambiano il motivo (`flags`). Il run porta `changes-from-2026-11.csv` (motivo nel run 0.4 e motivo nuovo per CF).
0.5.1 (2/12/2026, correzioni delle verifiche indipendenti del run 0.5; run `indicepa-expand-extension-2026-12r1`, che
sostituisce `indicepa-expand-extension-2026-12` senza riscriverlo): scuole annesse ai convitti anche con la sede
«convitto nazionale», scuole riconosciute anche dal sito e da altre abbreviazioni, ambiti territoriali senza
preposizione, padre degli uffici scolastici da SFE, sezione AT identica o ufficio regionale (niente «CF più basso»),
nomi canonici degli enti autonomi, CF iscritti in IPA dopo l'11/11 (`already_in_ipa`), elenco esplicito dei file delle
fonti con più file (anche nel manifest), sha256 della mappa degli uffici e dello stato dal file passato, fonti con lo
stesso id ma file diversi rifiutate. In più `changes-from-2026-12.csv`: le correzioni rispetto al run 0.5.
0.5.2 (2/12/2026, decisione di Fabio «dobbiamo solo creare cose utili» e casi particolari decisi dall'agente; run
`indicepa-expand-extension-2026-12r2`, che sostituisce il run 0.5.1 senza riscriverlo): tolte le esclusioni del
1/12. Il nome di 01467250245 torna quello della fonte; le persone fisiche (CF di 16 caratteri) e le imprese
individuali non sono più tolte dai file: sono non incluse con il motivo `natural_person` o `individual_enterprise`,
con i dati originali, e restano fuori dal conteggio delle organizzazioni. CF, denominazione, categoria, sito e sezione
AT si pubblicano come nella fonte (nessuna sostituzione). Un ente autonomo per ufficio scolastico regionale; Fondo
edifici di culto e Fondo di assistenza per il personale della Polizia di Stato enti autonomi
(`legal_person_by_law`). `changes-from-2026-12r1.csv`: le righe che cambiano rispetto al run 0.5.1.

    .venv/bin/python tools/indicepa_expand/export_extension.py [--db PATH] [--at-db PATH] [--office-map PATH]
        [--status PATH] [--baseline DIR] [--out DIR]

Scrive in `lavoro/release/2026-12/runs/indicepa-expand-extension-2026-12/`:
  extension.csv       enti inclusi (dovrebbero stare in IndicePA)
  not-included.csv    organizzazioni non incluse, con il motivo
  extension.json      entrambi gli elenchi, conteggi, basi normative, etichette italiane dei codici
  changes-from-2026-11.csv  CF il cui motivo cambia rispetto al run 0.4 (motivo vecchio e nuovo, regola)
  README.md           descrizione per il repo dati
  manifest.json       run-manifest/0.1 + sha256 dei file e degli ingressi + comando di generazione + registri dei
                      motivi e delle regole (con le fonti)

Deterministico: nessuna data «di oggi» nei file di dati; con gli stessi ingressi gli sha256 non cambiano.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import re
import sqlite3
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from visibilita_pa.products.at.rules import ALBO, resource_rule  # noqa: E402
from visibilita_pa.registry import ipa_offices  # noqa: E402

_spec = importlib.util.spec_from_file_location("export_runs", ROOT / "tools" / "release" / "export_runs.py")
_er = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_er)
Redactor, is_personal_cf, CODE_REPO = _er.Redactor, _er.is_personal_cf, _er.CODE_REPO

sys.path.insert(0, str(ROOT / "tools" / "indicepa_expand"))
from pruning import rules as pruning_rules  # noqa: E402
from pruning import sources as pruning_sources  # noqa: E402

METHOD_VERSION = "indicepa-expand-extension-0.5.2"
RUN_ID = "indicepa-expand-extension-2026-12r2"
BASELINE_RUN_ID = "indicepa-expand-extension-2026-11"
# run sostituito da questo (metodo 0.5.1): elenco delle righe che cambiano, per CF
CORRECTED_RUN_ID = "indicepa-expand-extension-2026-12r1"
CORRECTED_METHOD = "0.5.1"
COMMAND = "python3 tools/indicepa_expand/export_extension.py"
DATA_REPO = "https://github.com/mxmap-it/transparency-monitor"
# ingressi congelati (copie di sola lettura del 1/12/2026): la mappa AT viva cambia con la rimisura
INPUTS = ROOT / "lavoro" / "release" / "2026-11" / "inputs"
DEFAULT_DB = INPUTS / "expand-2026-12-01.sqlite"
DEFAULT_AT_DB = INPUTS / "cross-pvl-2026-11.snapshot-2026-12-01.sqlite"
# mappa degli uffici con le regole 0.5.2 (tools/build_office_map.py --rules visibilita_pa/registry/office_rules.csv)
OFFICE_MAP_REL = "lavoro/release/2026-12/office-map-2026-12r2.csv"
DEFAULT_OFFICE_MAP = ROOT / OFFICE_MAP_REL
DEFAULT_STATUS = ROOT / "visibilita_pa" / "registry" / "entity_status.csv"
DEFAULT_BASELINE = ROOT / "data" / "runs" / BASELINE_RUN_ID
DEFAULT_CORRECTED = ROOT / "data" / "runs" / CORRECTED_RUN_ID
DEFAULT_OUT = ROOT / "lavoro" / "release" / "2026-12" / "runs" / RUN_ID
CHANGES_FILE = "changes-from-2026-11.csv"
CORRECTIONS_FILE = "changes-from-2026-12r1.csv"

# --- criterio ------------------------------------------------------------------------------------------------
# Categorie (anagrafe tributaria, dal registro ANAC; ripiego sulla natura AUSA) che OBLIGATION-CLASS §1 punto 3
# indica come amministrazioni dell'art. 1 c.2 d.lgs. 165/2001 «in larga parte»: inferenza, quindi `candidate`.
PA_CATEGORIES = {
    "ENTI PUBBLICI NON ECONOMICI", "AMMINISTRAZIONI PUBBLICHE", "COMUNE", "UNIONE DI COMUNI",
    "ISTITUTO E SCUOLA PUBBLICA DI OGNI ORDINE E GRADO", "ENTI OSPEDALIERI",
}
EPE_CATEGORIES = {"ENTI PUBBLICI ECONOMICI"}
# soggetti di diritto privato: senza il censimento MEF non c'è prova di controllo pubblico
PRIVATE_LAW = re.compile(
    r"^(SOCIET|ASSOCIAZ|FONDAZ|ALTRE SOCIETA' COOPERAT|CONDOMIN|OPERE PIE|ORGANIZZAZIONI|ALTRE ORGANIZZAZIONI|"
    r"CASSE MUTUE|CONSORZI CON|CONSORZI SENZA)")
TUEL_MARK = "D.LGS 18 AGOSTO 2000"   # «S.p.A., aziende speciali e consorzi» del TUEL: natura mista, non decidibile
COMPANY = re.compile(r"^SOCIET")
# soggetti che non sono organizzazioni (0.5.2: righe pubblicate con i dati originali, motivo proprio, fuori dal
# conteggio delle organizzazioni): CF di persona fisica (16 caratteri) o natura «imprese individuali»
INDIVIDUAL = re.compile(r"IMPRES\w*\s+INDIVIDUAL", re.I)
NOT_ORGANISATION_REASONS = ("natural_person", "individual_enterprise")
# colonne copiate dalle fonti pubbliche: si pubblicano come sono (nessuna sostituzione del Redactor)
SOURCE_COLUMNS = {"cf", "name", "category_source", "region", "website", "at_section_url", "ausa_code"}

INCLUDED_REASONS = ("public_control_mef", "public_administration_category", "public_economic_entity_category")
OFFICE_REASONS = ("office_of_ipa_entity", "office_of_autonomous_entity")
EXCLUDED_REASONS = OFFICE_REASONS + ("already_in_ipa", "merged_into_ipa_entity", "ceased", "listed_company",
                                     "minority_stake", "private_law_body", "no_public_control_evidence",
                                     "undetermined_category") + NOT_ORGANISATION_REASONS
# registro dei motivi: esito (included | office | excluded) e precedenza nel criterio (classify)
REASON_OUTCOME = {**{r: "included" for r in INCLUDED_REASONS}, **{r: "office" for r in OFFICE_REASONS},
                  **{r: "excluded" for r in EXCLUDED_REASONS if r not in OFFICE_REASONS}}
REASON_PRECEDENCE = {"natural_person": 0, "individual_enterprise": 0, "office_of_ipa_entity": 1, "office_of_autonomous_entity": 2, "already_in_ipa": 3,
                     "merged_into_ipa_entity": 4, "ceased": 5, "listed_company": 6, "private_law_body": 6,
                     "public_control_mef": 7, "public_administration_category": 7,
                     "public_economic_entity_category": 7, "minority_stake": 8, "no_public_control_evidence": 8,
                     "undetermined_category": 8}

# basi normative: testo dei riferimenti come in OBLIGATION-CLASS-2026-11.md; «da verificare» se il repo non le dà
TRANSPARENCY_BASIS = {
    "public_control_mef": "d.lgs. 33/2013 art. 2-bis c.2 lett. b (società in controllo pubblico, TUSP art. 2 "
                          "lett. b e m); del. ANAC 1134/2017",
    "public_administration_category": "d.lgs. 33/2013 art. 2-bis c.1 (amministrazioni dell'art. 1 c.2 "
                                      "d.lgs. 165/2001)",
    "public_economic_entity_category": "d.lgs. 33/2013 art. 2-bis c.2 lett. a (enti pubblici economici)",
    "listed_company": "d.lgs. 33/2013 art. 2-bis c.2 lett. b: le società quotate sono escluse",
    "minority_stake": "d.lgs. 33/2013 art. 2-bis c.3: obblighi limitati all'attività di pubblico interesse",
    "no_public_control_evidence": "non determinabile: art. 2-bis c.2 lett. c o c.3 d.lgs. 33/2013 da verificare",
    "undetermined_category": "non determinabile con le fonti attuali",
    "natural_person": "non è un'amministrazione: persona fisica",
    "individual_enterprise": "non è un'amministrazione: impresa individuale",
    "ceased": "",
    "already_in_ipa": "",
    "merged_into_ipa_entity": "obblighi in capo all'ente successore, già in IndicePA",
    "private_law_body": "d.lgs. 33/2013 art. 2-bis c.2 lett. c (requisiti non misurati); iscrizione in IPA non dovuta "
                        "per il CAD art. 2 c.2 lett. c, che riguarda solo le società",
    "office_of_ipa_entity": "obblighi in capo all'ente di appartenenza, già in IndicePA",
    "office_of_autonomous_entity": "obblighi in capo all'ente autonomo di appartenenza (corpo, forza armata, istituto, "
                                   "ufficio scolastico regionale o ufficio con autonomia propria)",
}
IPA_BASIS = {
    "public_administration_category": "d.lgs. 82/2005 (CAD) art. 6-ter e art. 2 c.2 lett. a: iscrizione "
                                      "obbligatoria",
    "public_control_company": "d.lgs. 82/2005 (CAD) art. 6-ter e art. 2 c.2 lett. c (società a controllo "
                              "pubblico, escluse le quotate)",
    "to_verify": "da verificare",
}

LABELS = {  # codice -> testo italiano mostrato (AGENTS.md: le etichette stanno qui, non nei dati)
    "reason": {
        "public_control_mef": "Controllo pubblico (censimento MEF 2023)",
        "public_administration_category": "Amministrazione pubblica: nessuna esenzione",
        "public_economic_entity_category": "Ente pubblico economico",
        "listed_company": "Società quotata",
        "minority_stake": "Partecipazione pubblica di minoranza",
        "no_public_control_evidence": "Diritto privato, nessuna prova di controllo pubblico",
        "undetermined_category": "Natura giuridica non determinabile",
        "natural_person": "Persona fisica (non è un'amministrazione)",
        "individual_enterprise": "Impresa individuale (non è un'amministrazione)",
        "ceased": "Cessato o soppresso",
        "already_in_ipa": "Già in IndicePA (anche con un altro codice fiscale)",
        "merged_into_ipa_entity": "Soppresso o accorpato: il successore è in IndicePA",
        "private_law_body": "Ente di diritto privato non societario",
        "office_of_ipa_entity": "Articolazione di un ente già in IPA",
        "office_of_autonomous_entity": "Articolazione di un ente autonomo (corpo, forza armata, istituto, ufficio "
                                       "scolastico regionale)",
    },
    "office_match": {"ipa_sfe": "dataset SFE di IndicePA", "override": "eccezione rivista a mano o regola"},
    "parent_relation": {"office_of": "articolazione dell'ente", "unit_of": "unità dell'ente autonomo",
                        "linked_to": "ente autonomo collegato all'ente", "successor": "successore",
                        "same_entity": "stesso ente, già in IndicePA con un altro identificativo"},
    "flags": {k: v[0] for k, v in pruning_rules.FLAGS.items()},
    "rule": {r["id"]: r["label"] for r in pruning_rules.BASE_RULES + pruning_rules.PRUNING_RULES},
    "autonomy": {"office": "articolazione (non è un ente a sé)", "autonomous": "ente autonomo collegato a un ente IPA"},
    "confidence": {"confirmed": "confermato", "measured": "misurato", "candidate": "candidato",
                   "unknown": "ignoto"},
    "at_source": {"at_map": "mappa AT (link PVL)", "beta_probe": "sonda della beta"},
}

REASON_EXPLANATION = {  # spiegazione estesa di ogni motivo (registro dei motivi del run, pagina pubblica)
    "public_control_mef": "Nel censimento MEF delle partecipazioni pubbliche 2023 almeno un'amministrazione socia "
                          "dichiara un tipo di controllo, oppure le quote dirette pubbliche superano il 50%. Le "
                          "società in controllo pubblico hanno gli obblighi di trasparenza delle PA «in quanto "
                          "compatibili» (art. 2-bis c.2 lett. b d.lgs. 33/2013) e l'IPA le censisce (art. 2 c.2 "
                          "lett. c CAD). Confermato se il sito dell'ente conferma il controllo pubblico.",
    "public_administration_category": "La categoria giuridica (anagrafe tributaria, dal registro ANAC) è «ente "
                                      "pubblico non economico», «amministrazione pubblica», comune, unione di "
                                      "comuni, scuola o ente ospedaliero: in larga parte amministrazioni dell'art. "
                                      "1 c.2 d.lgs. 165/2001, per cui l'iscrizione in IPA è obbligatoria e non c'è "
                                      "esenzione dagli obblighi di trasparenza. È un'inferenza dalla categoria: "
                                      "livello «candidato».",
    "public_economic_entity_category": "La categoria giuridica è «ente pubblico economico»: obblighi di trasparenza "
                                       "«in quanto compatibili» (art. 2-bis c.2 lett. a d.lgs. 33/2013). La base per "
                                       "l'iscrizione in IPA va verificata. Livello «candidato».",
    "listed_company": "Società quotata secondo il censimento MEF (azioni o, dalla 0.5, strumenti finanziari diversi "
                      "dalle azioni: TUSP art. 2 c.1 lett. p): l'art. 2-bis c.2 lett. b d.lgs. 33/2013 esclude le "
                      "quotate, e l'IPA censisce le società a controllo pubblico escluse le quotate.",
    "minority_stake": "Partecipazione pubblica senza controllo (censimento MEF): obblighi di trasparenza limitati "
                      "all'attività di pubblico interesse (art. 2-bis c.3) e nessun obbligo di iscrizione in IPA "
                      "documentato.",
    "private_law_body": "Fondazione o associazione che il censimento MEF dà in controllo pubblico con il test delle "
                        "società: il CAD (art. 2 c.2 lett. c) censisce in IPA solo le società a controllo pubblico, e "
                        "l'ente non è nell'elenco ISTAT S13. Restano possibili obblighi di trasparenza (art. 2-bis c.2 "
                        "lett. c), da misurare a parte.",
    "no_public_control_evidence": "Soggetto di diritto privato (società, associazione, fondazione, consorzio, "
                                  "cooperativa…) assente dal censimento MEF: con le fonti attuali non c'è prova di "
                                  "controllo pubblico. Alcuni potrebbero rientrare nell'art. 2-bis c.2 lett. c "
                                  "(enti privati finanziati o controllati da PA): da verificare.",
    "undetermined_category": "Categoria assente, sconosciuta o non decidibile (ad esempio «altri enti con "
                             "personalità giuridica», consorzi tra enti locali, aziende speciali) e nessun dato "
                             "MEF: non si può dire se l'ente debba stare in IPA. Livello «ignoto».",
    "natural_person": "Il codice fiscale è quello di una persona fisica (16 caratteri): non è un'amministrazione né "
                      "un'organizzazione, quindi non entra nel conteggio delle organizzazioni. Dalla 0.5.2 la riga si "
                      "pubblica con i dati originali della fonte (decisione di Fabio del 2/12/2026).",
    "individual_enterprise": "La natura giuridica nella fonte (registro ANAC o AUSA) è «imprese individuali»: non è "
                             "un'amministrazione e non entra nel conteggio delle organizzazioni. Dalla 0.5.2 la riga si "
                             "pubblica con i dati originali della fonte, motivo compreso (decisione di Fabio del "
                             "2/12/2026); gli altri dati della riga (MEF, AUSA) restano visibili.",
    "ceased": "L'organizzazione non esiste più con questo codice fiscale: registrazione AUSA «cessata» o stato "
              "cessato nel censimento MEF, oppure (dalla 0.5) soppressione per legge, cancellazione da IndicePA "
              "senza attività successiva, scuola che non è più un'istituzione autonoma, quando il successore non si "
              "può determinare. Un ente cessato non va iscritto.",
    "already_in_ipa": "L'ente è già in IndicePA: alla riconciliazione con il dump IPA dell'11/11/2026, nel dump del "
                      "1/12/2026 (dalla 0.5.1: iscritto dopo la riconciliazione), oppure (dalla 0.5) con un altro "
                      "codice fiscale (partita IVA, CF nuovo della stessa scuola o dello stesso comune, ente indicato "
                      "nelle colonne parent_*).",
    "merged_into_ipa_entity": "L'organizzazione è stata soppressa, fusa o accorpata e il successore è già in "
                              "IndicePA (colonne parent_*): camere di commercio accorpate, comuni fusi, scuole "
                              "accorpate dal dimensionamento, aziende sanitarie riordinate, autorità portuali, enti "
                              "statali soppressi. La prova (legge, storico IPA, anagrafe MIM, ISTAT) è nella colonna "
                              "rule_evidence.",
    "office_of_autonomous_entity": "Unità di un ente autonomo collegato a un ente IPA (Guardia costiera, Vigili "
                                   "del fuoco, Esercito, Marina, Aeronautica, istituti MiC con autonomia speciale, "
                                   "dalla 0.5.2 uffici scolastici regionali con i loro ambiti territoriali…): "
                                   "gli obblighi sono dell'ente autonomo, indicato nella riga.",
    "office_of_ipa_entity": "Ufficio di un ente già in IndicePA (reparto, comando, questura, prefettura, ufficio "
                            "giudiziario, ufficio scolastico…) che fa gare con un codice fiscale proprio. Non è un "
                            "ente a sé: gli obblighi di trasparenza sono dell'ente di appartenenza, indicato nella "
                            "riga. Fonti: dataset IndicePA delle unità organizzative che ricevono fatture "
                            "elettroniche (SFE), eccezioni riviste a mano e, dalla 0.5, regole riproducibili (host "
                            "del file L.190, denominazione per tipo di ufficio, anagrafe MIM). Prevale su ogni altro "
                            "motivo.",
}

# residential3: riprova unica dei rc97 del 26/11 (confirm_sites.py --recheck-rc97), la più recente
SITE_CHECK_SOURCES = ("confirm_crawl_residential3", "confirm_crawl_residential2", "confirm_crawl_residential", "confirm_crawl")
CONF_RANK = {"confirmed": 0, "measured": 1, "candidate": 2}

# --- fonti e provenienza (richiesta di Fabio del 1/12: ogni campo con la sua fonte, tutto riproducibile) ----------
# path: copia locale (sha256 calcolato all'export, se il file c'è); used_for: come entra nell'export
SOURCES = [
    {"id": "anac_l190", "name": "ANAC, registro delle comunicazioni art. 1 c.32 L. 190/2012 (anni 2015-2023)",
     "url": "https://dati.anticorruzione.it/rest/legge190/ricerca", "downloaded": "2026-11-03",
     "path": "lavoro/beta/enti.csv.gz",
     "used_for": "universo (CF delle stazioni appaltanti), denominazione, categoria, regione, host del file L.190"},
    {"id": "ipa_enti", "name": "IndicePA, dataset «enti»",
     "url": "https://indicepa.gov.it/ipa-dati/dataset/enti", "downloaded": "2026-11-11",
     "path": "lavoro/ipa/enti-2026-11-11.csv",
     "used_for": "riconciliazione (assenti da IPA, già in IPA), enti di appartenenza delle articolazioni"},
    {"id": "ipa_sfe", "name": "IndicePA, dataset «Unità organizzative che ricevono fatture elettroniche» (SFE)",
     "url": "https://indicepa.gov.it/ipa-dati/dataset/unita-organizzative-che-ricevono-fatture-elettroniche",
     "downloaded": "2026-12-01", "path": "lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv",
     "used_for": "articolazioni di enti IPA (mappa degli uffici)"},
    {"id": "ipa_ou", "name": "IndicePA, dataset «Unità organizzative» (solo codici e padre, senza responsabili)",
     "url": "https://indicepa.gov.it/ipa-dati/dataset/unita-organizzative", "downloaded": "2026-12-01",
     "path": "lavoro/ipa/ou-2026-12-01/ou-ministries.json",
     "used_for": "assegnazione dei reparti alle Forze armate (eccezioni riviste a mano)"},
    {"id": "ausa", "name": "ANAC, Anagrafe unica delle stazioni appaltanti (AUSA), dataset «stazioni appaltanti»",
     "url": "https://dati.anticorruzione.it/opendata/dataset/stazioni-appaltanti", "downloaded": "2026-11-03",
     "path": "lavoro/ausa/stazioni-appaltanti_csv.csv",
     "used_for": "codice AUSA, natura giuridica, stato (attivo/cessato), indirizzo (comune, provincia)"},
    {"id": "mef_2023", "name": "MEF, Dipartimento del Tesoro, censimento delle partecipazioni pubbliche, anno 2023",
     "url": "https://www.dt.mef.gov.it/it/attivita_istituzionali/partecipazioni_pubbliche/ (open data; URL del file "
            "non annotato al download)", "downloaded": "2026-11-11",
     "path": "lavoro/mef/dati_partecipazioni_anno_2023.csv",
     "used_for": "classe di obbligo (controllo pubblico, minoranza, quotata), quota pubblica, tipo di controllo, "
                 "stato giuridico"},
    {"id": "site_crawl", "name": "Crawl dei siti dal server e controprova da casa (indicepa-expand, ≥5 s per host)",
     "url": "", "downloaded": "2026-11-11/2026-11-26", "path": "",
     "used_for": "conferma del sito, seconda validazione del controllo pubblico (registrati in expand.sqlite)"},
    {"id": "expand_db", "name": "indicepa-expand, database dei fatti (copia congelata del 1/12/2026)",
     "url": "", "downloaded": "2026-12-01", "path": "lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite",
     "used_for": "ingresso diretto dell'export: tutti i fatti sopra, con fonte e livello per fatto"},
    {"id": "at_map", "name": "Mappa AT dai link PVL, run cross-pvl-2026-11 (copia congelata del 1/12/2026)",
     "url": "", "downloaded": "2026-12-01",
     "path": "lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite",
     "used_for": "sezione «Amministrazione trasparente» trovata dai link PVL"},
    {"id": "office_overrides", "name": "Eccezioni riviste a mano (articolazioni, enti autonomi, reparti)",
     "url": "https://github.com/mxmap-it/transparency-monitor/blob/main/visibilita_pa/registry/office_overrides.csv",
     "downloaded": "", "path": "visibilita_pa/registry/office_overrides.csv",
     "used_for": "articolazioni non in SFE, enti autonomi (con base e fonte per riga), reparti di corpi e forze"},
    {"id": "office_rules", "name": "Articolazioni decise dalle regole di sfoltimento 0.5 (tools/indicepa_expand/pruning)",
     "url": "https://github.com/mxmap-it/transparency-monitor/blob/main/visibilita_pa/registry/office_rules.csv",
     "downloaded": "", "path": "visibilita_pa/registry/office_rules.csv",
     "used_for": "articolazioni con regola, fonte ed evidenza per riga (rule_id, rule_evidence)"},
    {"id": "entity_status", "name": "Motivi e segnalazioni decisi dalle regole di sfoltimento 0.5 (tools/indicepa_expand/pruning)",
     "url": "https://github.com/mxmap-it/transparency-monitor/blob/main/visibilita_pa/registry/entity_status.csv",
     "downloaded": "", "path": "visibilita_pa/registry/entity_status.csv",
     "used_for": "successore in IPA, cessato, già in IPA con altro CF, quotata, ente di diritto privato, segnalazioni"},
    {"id": "office_map", "name": "Mappa articolazione → ente (tools/build_office_map.py da ipa_sfe, ipa_enti, "
                                 "office_overrides, office_rules)", "url": "", "downloaded": "2026-12-01",
     "path": OFFICE_MAP_REL,
     "used_for": "motivi office_of_ipa_entity e office_of_autonomous_entity, colonne parent_*, autonomy (sha256 del "
                 "file passato con --office-map)"},
    {"id": "legacy_govit", "name": "Siti IPA .gov.it scaduti e loro sostituti (tools/legacy_govit.py)",
     "url": "", "downloaded": "2026-12-01", "path": "lavoro/ipa/legacy-govit-2026-12-01.csv",
     "used_for": "non usato da questo export (Monitor)"},
]
# colonna -> (fonti, come si ricava)
COLUMN_PROVENANCE = {
    "cf": (["anac_l190"], "codice fiscale della stazione appaltante"),
    "name": (["anac_l190", "ausa"], "denominazione ANAC L.190, altrimenti AUSA, come nella fonte"),
    "category_source": (["anac_l190", "ausa"], "categoria giuridica del registro ANAC; se vuota, natura AUSA"),
    "region": (["anac_l190"], "regione del registro ANAC"),
    "municipality": (["ausa"], "comune dall'indirizzo AUSA"),
    "province": (["ausa"], "provincia dall'indirizzo AUSA"),
    "included": (["expand_db", "office_map"], "esito del criterio (METODO, «Estensione di IndicePA»)"),
    "reason": (["ipa_enti", "ausa", "mef_2023", "anac_l190", "office_map", "entity_status"],
               "primo motivo del criterio che vale"),
    "other_reasons": (["mef_2023", "anac_l190"], "altri motivi di inclusione"),
    "confidence": (["mef_2023", "site_crawl", "office_map"], "livello della prova del motivo principale"),
    "transparency_basis": ([], "riferimento normativo del motivo (tabella nel codice, fonte OBLIGATION-CLASS)"),
    "ipa_basis": ([], "base dell'iscrizione in IPA per il motivo («da verificare» se non documentata)"),
    "legal_status": (["mef_2023", "ausa"], "stato MEF, altrimenti stato AUSA"),
    "in_liquidation": (["mef_2023"], "stato MEF in liquidazione o procedura concorsuale"),
    "mef_public_share": (["mef_2023"], "quota pubblica diretta"),
    "mef_control_type": (["mef_2023"], "tipo di controllo dichiarato dalle PA socie"),
    "control_check": (["site_crawl"], "seconda validazione del controllo pubblico sul sito"),
    "website": (["anac_l190", "site_crawl"], "sito al livello più alto disponibile"),
    "website_confidence": (["site_crawl"], "livello del sito"),
    "website_check": (["site_crawl"], "esito del crawl di conferma"),
    "at_section_url": (["at_map", "anac_l190"], "sezione AT dalla mappa dei link PVL, altrimenti candidata della beta"),
    "at_section_source": (["at_map"], "at_map o beta_probe"),
    "at_section_confidence": (["at_map"], "measured per la mappa, livello del fatto per la beta"),
    "ausa_code": (["ausa"], "codice AUSA"),
    "parent_ipa_code": (["office_map", "ipa_sfe", "office_overrides"], "ente IPA di appartenenza o collegato"),
    "parent_cf": (["office_map", "ipa_sfe", "office_overrides"], "CF dell'ente di appartenenza o collegato"),
    "parent_name": (["office_map", "ipa_enti", "office_overrides"], "denominazione dell'ente di appartenenza"),
    "office_match": (["office_map"], "ipa_sfe o override"),
    "autonomy": (["office_map", "office_overrides"], "office o autonomous"),
    "autonomy_basis": (["office_overrides", "dpcm_57_2024"], "base dell'autonomia (norma o sezione AT propria)"),
    "rule_id": (["office_map", "entity_status"], "regola che ha deciso il motivo principale (registro `rules` del "
                                                 "manifest, con le fonti)"),
    "rule_evidence": (["office_rules", "entity_status", "ipa_sfe"], "prova per riga della regola (host del file L.190, "
                                                                     "UO IPA, legge, storico IPA, anagrafe MIM…)"),
    "parent_relation": (["office_map", "entity_status"], "legame con l'ente delle colonne parent_*: office_of, unit_of, "
                                                         "linked_to, successor, same_entity"),
    "flags": (["entity_status"], "segnalazioni che non cambiano il motivo (codici, etichette in labels.flags)"),
}


def sources_with_sha(data_root: Path = ROOT, files: dict[str, Path] | None = None) -> list[dict]:
    """Fonti con sha256 della copia locale: i file in `lavoro/` (fuori da git) si cercano sotto `data_root`, quelli
    del repository sotto ROOT. `files` dà il file effettivamente letto per una fonte (0.5.1, verifica della
    riproduzione: lo sha256 di `office_map` e di `entity_status` viene dal file passato all'export, non dal percorso
    predefinito)."""
    out = []
    for s in SOURCES:
        p = ((data_root if s["path"].startswith("lavoro/") else ROOT) / s["path"]) if s["path"] else None
        if files and files.get(s["id"]) is not None:
            p = Path(files[s["id"]])
        out.append({**s, "sha256": sha256_file(p) if p and p.exists() else ""})
    return out


def all_sources(data_root: Path = ROOT, files: dict[str, Path] | None = None) -> list[dict]:
    """Fonti dell'export e delle regole di sfoltimento, ciascuna una volta. Un id presente in entrambi gli elenchi
    deve indicare lo stesso file (0.5.1: `ipa_ou` indicava due file diversi e vinceva il primo); altrimenti errore.
    Le fonti con più file portano l'elenco dei file (nome, URL, data, sha256)."""
    out = sources_with_sha(data_root, files)
    have = {x["id"]: x for x in out}
    for x in pruning_sources.with_sha(data_root):
        if x["id"] in have:
            if have[x["id"]]["path"] != x["path"]:
                raise ValueError(f"fonte {x['id']}: file diversi nell'export ({have[x['id']]['path']}) e nelle regole "
                                 f"({x['path']})")
            continue
        out.append({"id": x["id"], "name": x["name"], "url": x["url"], "downloaded": x.get("retrieved", ""),
                    "path": x["path"], "used_for": x["used_for"], "sha256": x["sha256"],
                    **({"files": x["files"]} if "files" in x else {})})
    return out


ADDR_RE = re.compile(r",\s*(\d{5}),\s*(.+?)\s*\(([^()]*)\)\s*$")

COLUMNS = ["cf", "name", "category_source", "region", "municipality", "province", "included", "reason",
           "other_reasons", "confidence", "transparency_basis", "ipa_basis", "legal_status", "in_liquidation",
           "mef_public_share", "mef_control_type", "control_check", "website", "website_confidence",
           "website_check", "at_section_url", "at_section_source", "at_section_confidence", "ausa_code",
           "parent_ipa_code", "parent_cf", "parent_name", "office_match", "autonomy", "autonomy_basis",
           "rule_id", "rule_evidence", "parent_relation", "flags"]
# livello dell'abbinamento a un ente IPA: SFE è una fonte ufficiale (misurato); un'eccezione rivista a mano sulla
# denominazione è un'inferenza (candidato)
OFFICE_CONFIDENCE = {ipa_offices.MATCH_SFE: "measured", ipa_offices.MATCH_OVERRIDE: "candidate"}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ro(p: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{p}?mode=ro", uri=True)


def load_facts(con) -> dict[str, dict[str, list[tuple[str, str, str]]]]:
    facts: dict[str, dict[str, list]] = {}
    for cf, field, value, source, conf in con.execute(
            "SELECT cf, field, value, source, confidence FROM facts ORDER BY cf, field, source, value"):
        facts.setdefault(cf, {}).setdefault(field, []).append((value or "", source, conf))
    return facts


def at_sections(at_db: Path | None, cfs: set[str]) -> dict[str, str]:
    """cf -> URL della sezione AT trovata dalla mappa (risorse at_section valide, prima la primaria)."""
    out: dict[str, str] = {}
    if not at_db or not Path(at_db).exists():
        return out
    con = ro(Path(at_db))
    for eid, data in con.execute("SELECT entity_id, data FROM maps ORDER BY entity_id"):
        if eid not in cfs:
            continue
        res = [r for r in json.loads(data).get("resources", []) if r.get("kind") == "at_section"
               and resource_rule(r.get("url", "")) is None]
        res.sort(key=lambda r: (r.get("role") != "primary", r.get("accessibility") != "ok_reachable",
                                r.get("url", "")))
        if res:
            out[eid] = res[0]["url"]
    con.close()
    return out


def best(vals: list[tuple[str, str, str]]) -> tuple[str, str]:
    if not vals:
        return "", ""
    v = sorted(vals, key=lambda x: (CONF_RANK.get(x[2], 9), x[0]))[0]
    return v[0], v[2]


def first(f: dict, field: str) -> str:
    vals = f.get(field) or []
    return vals[0][0] if vals else ""


INCLUDE_RULE = {"public_control_mef": "mef_public_control", "public_administration_category": "category_public_administration",
                "public_economic_entity_category": "category_public_economic_entity"}


def office_rule(link: ipa_offices.OfficeLink) -> str:
    if link.rule_id:
        return link.rule_id
    if link.match == ipa_offices.MATCH_SFE:
        return "office_ipa_sfe"
    return "office_override" if link.parent_ipa_code else "office_autonomous_override"


def classify(category: str, f: dict, reconcile: str, office: ipa_offices.OfficeLink | None = None,
             status: dict | None = None) -> tuple[bool, str, list[str], str, str]:
    """(incluso, motivo principale, altri motivi, confidenza, regola) per un'organizzazione. Ordine: articolazione
    (mappa degli uffici, 0.2-0.5), già in IPA alla riconciliazione, motivo deciso da una regola di sfoltimento (0.5,
    `entity_status.csv`), cessato in AUSA o MEF, motivi di inclusione, esclusioni MEF e di categoria."""
    if office:
        reason = "office_of_ipa_entity" if office.parent_ipa_code else "office_of_autonomous_entity"
        return False, reason, [], office.confidence or OFFICE_CONFIDENCE[office.match], office_rule(office)
    if reconcile == "in_ipa":
        return False, "already_in_ipa", [], "measured", "ipa_reconcile"
    if status and status.get("reason"):
        reason = status["reason"]
        return reason in INCLUDED_REASONS, reason, [], status["confidence"] or "candidate", status["rule_id"]
    obl = f.get("obligation_class") or []
    obl_value, obl_conf = (obl[0][0], obl[0][2]) if obl else ("", "")
    ausa_stato = first(f, "ausa_stato")
    mef_stato = first(f, "mef_stato")
    if ausa_stato == "CESSATO" or "essat" in mef_stato:
        return False, "ceased", [], "measured", "ceased_ausa_mef"
    reasons = []
    if obl_value == "controllo_pubblico":
        reasons.append(("public_control_mef", obl_conf))
    if category in PA_CATEGORIES:
        reasons.append(("public_administration_category", "candidate"))
    if category in EPE_CATEGORIES:
        reasons.append(("public_economic_entity_category", "candidate"))
    if reasons:
        reasons.sort(key=lambda r: CONF_RANK.get(r[1], 9))
        return True, reasons[0][0], [r[0] for r in reasons[1:]], reasons[0][1], INCLUDE_RULE[reasons[0][0]]
    if obl_value == "quotata":
        return False, "listed_company", [], obl_conf, "mef_listed"
    if obl_value == "partecipata_minoritaria":
        return False, "minority_stake", [], obl_conf, "mef_minority"
    if category and TUEL_MARK not in category and PRIVATE_LAW.match(category):
        return False, "no_public_control_evidence", [], "unknown", "category_private_law"
    return False, "undetermined_category", [], "unknown", "fallback_undetermined"


def ipa_basis(reason: str, category: str) -> str:
    if reason == "public_administration_category":
        return IPA_BASIS["public_administration_category"]
    if reason == "public_control_mef":
        return IPA_BASIS["public_control_company" if COMPANY.match(category) else "to_verify"]
    if reason == "public_economic_entity_category":
        return IPA_BASIS["to_verify"]
    return ""


def load_status(path: Path | None) -> dict[str, dict]:
    """{cf: riga} di visibilita_pa/registry/entity_status.csv (vuoto se il file manca: criterio 0.4)."""
    if not path or not Path(path).exists():
        return {}
    with open(path, encoding="utf-8", newline="") as fh:
        rows = {r["cf"]: r for r in csv.DictReader(fh)}
    bad = {r["reason"] for r in rows.values() if r["reason"]} - set(INCLUDED_REASONS + EXCLUDED_REASONS)
    if bad:
        raise ValueError(f"{path}: motivi sconosciuti {sorted(bad)}")
    unknown_flags = {f for r in rows.values() for f in r["flags"].split(";") if f} - set(LABELS["flags"])
    if unknown_flags:
        raise ValueError(f"{path}: segnalazioni senza etichetta {sorted(unknown_flags)}")
    return rows


def build_rows(db: Path, at_db: Path | None, office_map: Path | None = None,
               status_path: Path | None = None) -> tuple[list[dict], dict]:
    con = ro(db)
    facts = load_facts(con)
    ents = con.execute("SELECT cf, name, category, region FROM entities ORDER BY cf").fetchall()
    gen = con.execute("SELECT max(ts) FROM (SELECT max(last_seen) ts FROM facts UNION ALL "
                      "SELECT max(ts) FROM log)").fetchone()[0]
    con.close()
    at = at_sections(at_db, {e[0] for e in ents})
    offices = ipa_offices.load_map(office_map)
    statuses = load_status(status_path)
    rows, skipped = [], Counter()
    for cf, name, category, region in ents:
        f = facts.get(cf, {})
        category = (category or "").strip() or first(f, "ausa_natura").strip()
        name = name or first(f, "name")
        not_org = ("natural_person" if is_personal_cf(cf) else
                   "individual_enterprise" if INDIVIDUAL.search(category) else "")
        if not_org:
            skipped[not_org] += 1
        reconcile = first(f, "reconcile_class")
        link = offices.get(cf)
        office = link if link and link.autonomy == ipa_offices.AUTONOMY_OFFICE else None
        st = statuses.get(cf)
        included, reason, others, conf, rule_id = classify(category, f, reconcile, office, st)
        if not_org:
            # 0.5.2: non è un'amministrazione; il motivo che il criterio darebbe resta tra gli altri motivi
            others = [reason] + [x for x in others if x != reason]
            included, reason, conf, rule_id = False, not_org, "measured", f"{not_org}_source"
        addr = ADDR_RE.search(first(f, "address"))
        site, site_conf = best(f.get("website") or [])
        checks = {s: v for v, s, _ in f.get("site_check") or []}
        check = next((checks[s] for s in SITE_CHECK_SOURCES if s in checks), "")
        ctrl = first(f, "control_check")
        mef_stato = first(f, "mef_stato")
        if cf in at:
            at_url, at_src, at_conf = at[cf], "at_map", "measured"
        else:
            at_url, at_conf = best(f.get("at_url") or [])
            at_src = "beta_probe" if at_url else ""
        # ente di riferimento: articolazione o ente autonomo collegato (mappa), oppure successore o stesso ente (regola)
        p_code, p_cf, p_name, relation = "", "", "", ""
        if link:
            p_code, p_cf, p_name = link.parent_ipa_code, link.parent_cf, link.parent_name
            relation = ("linked_to" if link.autonomy == ipa_offices.AUTONOMY_AUTONOMOUS else
                        "office_of" if reason == "office_of_ipa_entity" else "unit_of")
        if not office and st and st.get("reason") and st.get("parent_cf"):
            p_code, p_cf, p_name, relation = st["parent_ipa_code"], st["parent_cf"], st["parent_name"], \
                st["parent_relation"]
        if office:
            evidence = office.source if office.rule_id or office.match == ipa_offices.MATCH_SFE else \
                f"eccezione rivista a mano: {office.source}"
        elif st and st.get("reason"):
            evidence = st["evidence"]
        else:
            evidence = ""
        flags = st["flags"] if st else ""
        if flags and not (st and st.get("reason")) and st.get("evidence") and not office:
            evidence = "segnalazione: " + st["evidence"]
        rows.append({
            "cf": cf, "name": name, "category_source": category, "region": region or "",
            "municipality": addr.group(2).title() if addr else "", "province": addr.group(3).title() if addr else "",
            "included": included, "reason": reason, "other_reasons": ";".join(others), "confidence": conf,
            "transparency_basis": TRANSPARENCY_BASIS[reason], "ipa_basis": ipa_basis(reason, category),
            "legal_status": mef_stato or first(f, "ausa_stato"),
            "in_liquidation": bool(re.search(r"liquidazione|concorsual", mef_stato, re.I)),
            "mef_public_share": first(f, "mef_quota_pubblica"), "mef_control_type": first(f, "mef_tipo_controllo"),
            "control_check": ctrl.split(" @")[0].split(" ")[0] if ctrl else "",
            "website": site, "website_confidence": site_conf, "website_check": check.split(" @")[0],
            "at_section_url": at_url or "", "at_section_source": at_src,
            "at_section_confidence": at_conf if at_url else "", "ausa_code": first(f, "ausa_code"),
            "parent_ipa_code": p_code, "parent_cf": p_cf, "parent_name": p_name,
            "office_match": office.match if office else "",
            "autonomy": link.autonomy if link else "",
            "autonomy_basis": link.basis if link and link.autonomy == ipa_offices.AUTONOMY_AUTONOMOUS else "",
            "rule_id": rule_id, "rule_evidence": evidence, "parent_relation": relation, "flags": flags,
        })
    meta = {"generated": gen, "entities_in_db": len(ents), "skipped": dict(skipped)}
    return rows, meta


# --- scrittura ------------------------------------------------------------------------------------------------

def _cell(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    return "" if v is None else str(v)


def _out(c: str, v, red: Redactor):
    """Valore pubblicato: le colonne copiate dalle fonti pubbliche come sono (0.5.2), le altre passano dal Redactor."""
    return v if c in SOURCE_COLUMNS else red.obj(v)


def write_csv(p: Path, rows: list[dict], red: Redactor):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow([_out(c, _cell(r[c]), red) for c in COLUMNS])
    p.write_text(buf.getvalue(), encoding="utf-8")


def git(*args) -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def summary(rows: list[dict], meta: dict) -> dict:
    inc = Counter(r["reason"] for r in rows if r["included"])
    exc = Counter(r["reason"] for r in rows if not r["included"])
    conf = Counter(r["confidence"] for r in rows if r["included"])
    return {
        "entities_in_db": meta["entities_in_db"],
        # 0.5.2: persone fisiche e imprese individuali sono righe del run ma non organizzazioni
        "organisations": sum(1 for r in rows if r["reason"] not in NOT_ORGANISATION_REASONS),
        "rows": len(rows),
        "included": sum(inc.values()),
        "not_included": sum(exc.values()),
        "not_organisations": {k: exc.get(k, 0) for k in NOT_ORGANISATION_REASONS},
        "included_by_reason": {k: inc.get(k, 0) for k in INCLUDED_REASONS},
        "not_included_by_reason": {k: exc.get(k, 0) for k in EXCLUDED_REASONS},
        "included_by_confidence": {k: conf.get(k, 0) for k in ("confirmed", "measured", "candidate", "unknown")},
        "offices_by_parent": dict(sorted(Counter(r["parent_name"] for r in rows if r["reason"] in
                                                 ("office_of_ipa_entity", "office_of_autonomous_entity")).items(),
                                         key=lambda kv: (-kv[1], kv[0]))),
        "autonomous_by_reason": dict(sorted(Counter(r["reason"] for r in rows
                                                    if r["autonomy"] == "autonomous").items())),
        "autonomous_included": sum(1 for r in rows if r["autonomy"] == "autonomous" and r["included"]),
        "included_in_liquidation": sum(1 for r in rows if r["included"] and r["in_liquidation"]),
        "included_with_website": sum(1 for r in rows if r["included"] and r["website_confidence"] in
                                     ("measured", "confirmed")),
        "included_with_at_section": sum(1 for r in rows if r["included"] and r["at_section_source"] == "at_map"),
        # seconda validazione del controllo pubblico (validate_control.py), su tutti i controllo_pubblico MEF
        "control_validation": dict(sorted(Counter(r["control_check"] for r in rows if r["control_check"]).items())),
        "by_outcome": {k: sum(1 for r in rows if REASON_OUTCOME[r["reason"]] == k)
                       for k in ("included", "office", "excluded")},
        "by_rule": dict(sorted(Counter(r["rule_id"] for r in rows).items())),
        "flags": dict(sorted(Counter(f for r in rows for f in r["flags"].split(";") if f).items())),
        "included_with_flags": sum(1 for r in rows if r["included"] and r["flags"]),
    }


def read_run(d: Path) -> dict[str, dict]:
    """{cf: riga} di un run pubblicato (extension.csv + not-included.csv)."""
    out = {}
    for name in ("extension.csv", "not-included.csv"):
        p = Path(d) / name
        if p.exists():
            with open(p, encoding="utf-8", newline="") as fh:
                out.update({r["cf"]: r for r in csv.DictReader(fh)})
    return out


CHANGE_COLUMNS = ["cf", "name", "from_included", "from_reason", "to_included", "to_reason", "rule_id",
                  "to_parent_ipa_code", "to_parent_name"]
CORRECTION_COLUMNS = ["cf", "name", "from_included", "from_reason", "from_parent_ipa_code", "from_parent_cf",
                      "to_included", "to_reason", "to_parent_ipa_code", "to_parent_cf", "to_parent_name", "rule_id"]


def changes(rows: list[dict], base: dict[str, dict], baseline_id: str = BASELINE_RUN_ID,
            parent: bool = False) -> tuple[list[dict], dict]:
    """Righe il cui motivo o esito cambia rispetto al run di confronto, e riepilogo (per coppia di motivi e per
    regola). Un CF assente dal run di confronto ha from_reason vuoto. Per le correzioni (`parent=True`) contano anche
    le righe con lo stesso motivo e un altro ente di riferimento (colonne from_parent_*)."""
    out = []
    for r in rows:
        b = base.get(r["cf"])
        same = b is not None and b["reason"] == r["reason"] and b["included"] == _cell(r["included"])
        if same and (not parent or b["parent_cf"] == r["parent_cf"]):
            continue
        c = {"cf": r["cf"], "name": r["name"], "from_included": b["included"] if b else "",
             "from_reason": b["reason"] if b else "", "to_included": _cell(r["included"]),
             "to_reason": r["reason"], "rule_id": r["rule_id"], "to_parent_ipa_code": r["parent_ipa_code"],
             "to_parent_name": r["parent_name"]}
        if parent:
            c.update(from_parent_ipa_code=b["parent_ipa_code"] if b else "", from_parent_cf=b["parent_cf"] if b else "",
                     to_parent_cf=r["parent_cf"])
        out.append(c)
    cur = {r["cf"] for r in rows}
    s = {"baseline_run_id": baseline_id, "changed_reason": sum(1 for c in out if c["from_reason"] != c["to_reason"]),
         "changed_rows": len(out),
         "changed_outcome": sum(1 for c in out if c["from_included"] != c["to_included"]),
         "included_to_not_included": sum(1 for c in out if c["from_included"] == "true" and c["to_included"] == "false"),
         "not_included_to_included": sum(1 for c in out if c["from_included"] == "false" and c["to_included"] == "true"),
         "new": sum(1 for c in out if not c["from_reason"]), "removed": len(set(base) - cur),
         "by_pair": dict(sorted(Counter(f"{c['from_reason']} → {c['to_reason']}" for c in out).items(),
                                key=lambda kv: (-kv[1], kv[0]))),
         "by_rule": dict(sorted(Counter(c["rule_id"] for c in out).items(), key=lambda kv: (-kv[1], kv[0])))}
    return out, s


def write_changes(p: Path, rows: list[dict], red: Redactor, cols: list[str] = CHANGE_COLUMNS) -> None:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)
    for c in rows:
        w.writerow([_out("cf" if k == "cf" else "name" if k == "name" else k, _cell(c[k]), red) for k in cols])
    p.write_text(buf.getvalue(), encoding="utf-8")


def rules_registry(rows: list[dict], srcs: list[dict]) -> list[dict]:
    """Regole usate nel run, con conteggio e fonti (URL, data, sha256 della copia congelata)."""
    used = Counter(r["rule_id"] for r in rows)
    src = {x["id"]: x for x in srcs}
    out = []
    for r in pruning_rules.BASE_RULES + pruning_rules.PRUNING_RULES:
        if not used.get(r["id"]):
            continue
        out.append({"id": r["id"], "family": r["family"], "label": r["label"], "text": r["text"],
                    "reasons": r["reasons"], "rows": used[r["id"]], "proposal": r.get("proposal", ""),
                    "verdict": r.get("verdict", ""), "decision": r.get("decision", ""),
                    "sources": [{k: src[i].get(k, "") for k in ("id", "name", "url", "downloaded", "path", "sha256")}
                                for i in r["sources"] if i in src]})
    missing = set(used) - {r["id"] for r in out}
    if missing:
        raise ValueError(f"regole senza registro: {sorted(missing)}")
    return out


def reasons_registry() -> list[dict]:
    return [{"code": k, "outcome": REASON_OUTCOME[k], "precedence": REASON_PRECEDENCE[k],
             "label": LABELS["reason"][k], "explanation": REASON_EXPLANATION[k],
             "transparency_basis": TRANSPARENCY_BASIS[k]}
            for k in sorted(REASON_OUTCOME, key=lambda k: (REASON_PRECEDENCE[k], k))]


def readme(m: dict) -> str:
    s, f, ch = m["summary"], m["files"], m["changes"]
    lines = [
        "# indicepa-expand — enti che dovrebbero stare in IndicePA (dicembre 2026, metodo 0.5.2)", "",
        "Organizzazioni che risultano stazioni appaltanti nel registro ANAC (L. 190/2012) ma non sono in "
        "IndicePA, e che secondo il criterio del metodo `" + METHOD_VERSION + "` dovrebbero esserci, con il "
        "motivo. Le organizzazioni non incluse sono in `not-included.csv`, ciascuna con il suo motivo e la regola "
        "che l'ha deciso. Persone fisiche e imprese individuali non sono amministrazioni: sono tra le non incluse, con i dati "
        "originali e il loro motivo, e fuori dal conteggio delle organizzazioni. Le articolazioni di enti già in IndicePA o di enti "
        "autonomi (reparti, comandi, questure, uffici giudiziari, uffici scolastici, scuole annesse ai convitti…) "
        "non sono enti a sé; le organizzazioni soppresse o accorpate hanno il successore in IndicePA.", "",
        f"- **run_id**: `{m['run_id']}`; run di confronto: `{m['baseline_run_id']}` (metodo 0.4, invariato)",
        f"- **Sostituisce**: `{m['corrects_run_id']}` (metodo {CORRECTED_METHOD}, pubblicato e lasciato com'è): elenco "
        f"per CF delle righe che cambiano in `{CORRECTIONS_FILE}`" if m.get("corrects_run_id") else "",
        f"- **Metodo**: `{m['method_version']}` (METODO.md del repo del codice, sezione «Estensione di "
        f"IndicePA»; decisione `{pruning_rules.DECISION}`; commit `{m['code']['commit']}`)",
        f"- **Dati aggiornati al**: {m['generated']}",
        "- **Licenza**: CC BY 4.0 — citare «Transparency Monitor»",
        "- **Stato giuridico**: classificazione **proposta**, in attesa della validazione giuridica (R2.5); "
        "non è un accertamento.", "",
        "## Conteggi", "",
        f"- codici fiscali in indicepa-expand: {s['entities_in_db']}; organizzazioni esaminate: "
        f"{s['organisations']}; righe che non sono organizzazioni (persone fisiche, imprese individuali): "
        f"{sum(s['not_organisations'].values())}",
        f"- **incluse: {s['included']}**"]
    lines += [f"  - `{k}`: {v}" for k, v in s["included_by_reason"].items()]
    lines += [f"- non incluse: {s['not_included']}"]
    lines += [f"  - `{k}`: {v}" for k, v in s["not_included_by_reason"].items()]
    lines += [f"- incluse con almeno una segnalazione da verificare: {s['included_with_flags']}", "",
              "## Cosa cambia rispetto al run 0.4", "",
              f"- organizzazioni con un motivo diverso: {ch['changed_reason']}; con l'esito cambiato: "
              f"{ch['changed_outcome']} (da incluse a non incluse {ch['included_to_not_included']}, da non incluse "
              f"a incluse {ch['not_included_to_included']}); CF nuovi {ch['new']}, non più presenti {ch['removed']}",
              f"- elenco per CF in `{CHANGES_FILE}`; per regola:", ""]
    lines += ["| regola | righe cambiate |", "|---|---:|"]
    lines += [f"| `{k}` | {v} |" for k, v in ch["by_rule"].items()]
    fx = m.get("corrections")
    if fx:
        lines += ["", f"## Cosa cambia rispetto al run `{m['corrects_run_id']}` (metodo {CORRECTED_METHOD})", "",
                  f"Il run {CORRECTED_METHOD} resta pubblicato e immutabile; questo run lo sostituisce (decisione "
                  f"`{pruning_rules.DECISION}`, sezione «Versione 0.5.2»).", "",
                  f"- righe che cambiano: {fx['changed_rows']} (motivo {fx['changed_reason']}, solo ente di "
                  f"riferimento {fx['changed_rows'] - fx['changed_reason']}); esito cambiato {fx['changed_outcome']}: "
                  f"da incluse a non incluse {fx['included_to_not_included']}, da non incluse a incluse "
                  f"{fx['not_included_to_included']}",
                  f"- elenco per CF, con l'ente di riferimento prima e dopo, in `{CORRECTIONS_FILE}`; per regola:", "",
                  "| regola | righe |", "|---|---:|"]
        lines += [f"| `{k}` | {v} |" for k, v in fx["by_rule"].items()]
    lines += ["", "## Regole e fonti", "",
              "Ogni riga ha la regola che ha deciso il motivo (`rule_id`) e la prova (`rule_evidence`). Le regole, con "
              "le fonti (URL, data, sha256 della copia congelata), sono nel manifest, chiave `rules`.", "",
              "| regola | righe | che cosa fa | fonti |", "|---|---:|---|---|"]
    for r in m["rules"]:
        srcs = ", ".join(f"`{x['id']}`" for x in r["sources"]) or "—"
        lines.append(f"| `{r['id']}` | {r['rows']} | {r['label']}: {r['text']} | {srcs} |")
    lines += ["", "## File", "", "| file | righe | sha256 |", "|---|---:|---|"]
    for name, e in f.items():
        lines.append(f"| `{name}` | {e.get('rows', '')} | `{e['sha256']}` |")
    lines += ["", "## Colonne principali", "",
              "- `included`: `true` se l'ente dovrebbe stare in IndicePA",
              "- `reason`: motivo principale (" + ", ".join(f"`{k}`" for k in INCLUDED_REASONS + EXCLUDED_REASONS)
              + "); `other_reasons`: altri motivi di inclusione",
              "- `rule_id`, `rule_evidence`: regola che ha deciso il motivo e prova per riga",
              "- `parent_ipa_code`, `parent_cf`, `parent_name`, `parent_relation`: ente di riferimento e legame "
              "(`office_of` articolazione, `unit_of` unità di un ente autonomo, `linked_to` ente autonomo collegato, "
              "`successor` successore, `same_entity` stesso ente con un altro identificativo)",
              "- `flags`: segnalazioni che non cambiano il motivo (etichette in `labels.flags` di `extension.json`)",
              "- `confidence`: `confirmed` (confermato) | `measured` (misurato) | `candidate` (candidato) | "
              "`unknown` (ignoto)",
              "- `transparency_basis`, `ipa_basis`: riferimenti normativi; «da verificare» dove il metodo non li "
              "documenta",
              "- `category_source`: categoria giuridica come nel registro ANAC (ripiego: natura AUSA)",
              "- `website`, `website_confidence`, `website_check`: sito ricostruito e verifica del crawl",
              "- `at_section_url`, `at_section_source`: sezione «Amministrazione trasparente» (`at_map` = trovata "
              "dai link PVL; `beta_probe` = candidata della beta)",
              "- `office_match`, `autonomy`, `autonomy_basis`: fonte dell'abbinamento a un ente e autonomia",
              "", "Etichette italiane dei codici: chiave `labels` di `extension.json`; registro dei motivi con esito "
              "e spiegazione: chiave `reasons`.", "",
              "## Fonti", "",
              "| fonte | URL | scaricata o letta | copia locale | sha256 | uso |", "|---|---|---|---|---|---|"]
    lines += [f"| {x['name']} | {x['url'] or '—'} | {x.get('downloaded') or '—'} | `{x['path']}` | "
              f"`{x['sha256'] or '—'}` | {x['used_for']} |".replace("| `` |", "| — |") for x in m["sources"]]
    lines += ["", "Le righe del registro (`visibilita_pa/registry/…`) sono nel repository del codice al commit indicato "
              "sopra. Le fonti con più file (anagrafi MIM, file CIG) hanno come sha256 il digest dell'elenco «sha256  "
              "nome» dei file; l'elenco è in `lavoro/release/2026-12/inputs/SHA256SUMS` (fonti aggiunte dalla 0.5.2 in "
              "`lavoro/release/2026-12/inputs-r2/SHA256SUMS`).", "",
              "## Provenienza delle colonne", "", "| colonna | fonti | come si ricava |", "|---|---|---|"]
    lines += [f"| `{c}` | {', '.join(f'`{x}`' for x in src) or '—'} | {how} |"
              for c, (src, how) in COLUMN_PROVENANCE.items()]
    lines += ["",
              "## Versioni del metodo", "",
              "- `indicepa-expand-extension-0.5.2` (2/12/2026, decisione di Fabio «solo cose utili» e casi "
              "particolari): nessuna riga tolta o mascherata (persone fisiche e imprese individuali tra le non incluse "
              "con i motivi `natural_person` e `individual_enterprise`, nome di 01467250245 come nella fonte, colonne "
              "delle fonti senza sostituzioni); un ente autonomo per ufficio scolastico regionale con gli ambiti "
              "territoriali come articolazioni; Fondo edifici di culto e Fondo di assistenza per il personale della "
              "Polizia di Stato enti autonomi per legge. Run `indicepa-expand-extension-2026-12r2`.",
              "- `indicepa-expand-extension-0.5.1` (2/12/2026, correzioni delle verifiche indipendenti del run 0.5): "
              "scuole annesse ai convitti anche con la sede «convitto nazionale», scuole riconosciute anche dal sito e "
              "da altre abbreviazioni del nome, ambiti territoriali senza preposizione, padre degli uffici scolastici "
              "da SFE, dalla sezione AT identica o dall'ufficio regionale, nomi canonici degli enti autonomi, CF "
              "iscritti in IndicePA dopo l'11/11 come `already_in_ipa`, elenco esplicito dei file delle fonti con più "
              "file, fonti citate con il file giusto. Run `indicepa-expand-extension-2026-12r1`.",
              "- `indicepa-expand-extension-0.5` (1/12/2026 notte, decisione dell'agente su delega di Fabio): "
              "sfoltimento con regole riproducibili per famiglia (Interno, Difesa, Giustizia e uffici statali, "
              "scuole e MIM, enti cessati, enti non PA), nuovi motivi `merged_into_ipa_entity` e "
              "`private_law_body`, colonne `rule_id`, `rule_evidence`, `parent_relation`, `flags`, file dei "
              "cambiamenti. Il run 0.4 resta pubblicato e immutabile.",
              "- `indicepa-expand-extension-0.4` (1/12/2026 sera, decisione di Fabio): unità di corpi e Forze armate "
              "con il motivo `office_of_autonomous_entity`.",
              "- `indicepa-expand-extension-0.3`, `0.2`, `0.1` (1/12/2026): enti autonomi, articolazioni di enti IPA, "
              "prima versione.", "",
              "## Come rigenerare", "",
              "Da un checkout pulito del repo del codice (`" + CODE_REPO + "`) al commit indicato sopra, con le "
              "copie locali delle fonti (sha256 nella tabella «Fonti»; per le fonti con più file l'elenco dei file è "
              "nel manifest, chiave `sources`, voce `files`; `DATA` = cartella che contiene `lavoro/`). Bastano "
              "`python3` (3.11 o successivo) e la libreria standard: nessuna `.venv` da creare.", "",
              "```",
              "git checkout " + m["code"]["commit"],
              "(cd tools/indicepa_expand && python3 -m pruning.sources --data-root $DATA --check "
              "&& python3 -m pruning.run --data-root $DATA --check)",
              "python3 tools/build_office_map.py --sfe $DATA/lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv "
              "--ipa $DATA/lavoro/ipa/enti-2026-11-11.csv --rules visibilita_pa/registry/office_rules.csv "
              f"--out OUT/{Path(OFFICE_MAP_REL).name}",
              "python3 tools/indicepa_expand/export_extension.py --data-root $DATA "
              "--db $DATA/lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite "
              "--at-db $DATA/lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite "
              f"--office-map OUT/{Path(OFFICE_MAP_REL).name} --out OUT/run",
              "sha256sum OUT/run/*", "```", "",
              "Il primo comando rifà le regole dalle fonti congelate e controlla che coincidano con le tabelle del "
              "registro. Gli sha256 attesi sono quelli della tabella «File» e di `manifest.json`: i file non contengono "
              "la data di esecuzione né percorsi locali, quindi coincidono byte per byte. La prova è registrata in "
              "`data/indicepa-expand.md` («Come riprodurre»).", ""]
    return "\n".join(lines)


def export(db: Path = DEFAULT_DB, at_db: Path | None = DEFAULT_AT_DB, out: Path = DEFAULT_OUT,
           office_map: Path | None = DEFAULT_OFFICE_MAP, data_root: Path = ROOT,
           status_path: Path | None = DEFAULT_STATUS, baseline: Path | None = DEFAULT_BASELINE,
           corrected: Path | None = DEFAULT_CORRECTED) -> dict:
    rows, meta = build_rows(db, at_db, office_map, status_path)
    out.mkdir(parents=True, exist_ok=True)
    red = Redactor()
    inc = [r for r in rows if r["included"]]
    exc = [r for r in rows if not r["included"]]
    write_csv(out / "extension.csv", inc, red)
    write_csv(out / "not-included.csv", exc, red)
    base = read_run(baseline) if baseline else {}
    ch_rows, ch = changes(rows, base)
    write_changes(out / CHANGES_FILE, ch_rows, red)
    # correzioni rispetto al run 0.5 che questo run sostituisce (0.5.1)
    fix_rows, fix = changes(rows, read_run(corrected), CORRECTED_RUN_ID, parent=True) if corrected else ([], {})
    if corrected:
        write_changes(out / CORRECTIONS_FILE, fix_rows, red, CORRECTION_COLUMNS)
    s = summary(rows, meta)
    srcs = all_sources(data_root, {"office_map": office_map, "entity_status": status_path, "at_map": at_db,
                                   "expand_db": db})
    rreg = rules_registry(rows, srcs)
    body = {"run_id": RUN_ID, "method_version": METHOD_VERSION, "generated": meta["generated"],
            "summary": s, "labels": LABELS, "transparency_basis": TRANSPARENCY_BASIS, "ipa_basis": IPA_BASIS,
            "reasons": reasons_registry(), "columns": COLUMNS,
            "included": [{c: _out(c, r[c], red) for c in COLUMNS} for r in inc],
            "not_included": [{c: _out(c, r[c], red) for c in COLUMNS} for r in exc]}
    (out / "extension.json").write_text(json.dumps(body, ensure_ascii=False, separators=(",", ":")) + "\n",
                                        encoding="utf-8")
    files = {"extension.csv": {"rows": len(inc)}, "not-included.csv": {"rows": len(exc)},
             "extension.json": {"rows": len(rows)}, CHANGES_FILE: {"rows": len(ch_rows)}}
    if corrected:
        files[CORRECTIONS_FILE] = {"rows": len(fix_rows)}
    for name, e in files.items():
        p = out / name
        e.update(sha256=sha256_file(p), bytes=p.stat().st_size)
    # ruolo e nome del file, non il percorso: il manifest non dipende da dove si trova il checkout
    inputs = [{"role": role, "file": Path(f).name, "sha256": sha256_file(Path(f))}
              for role, f in (("expand_db", db), ("at_map", at_db), ("office_map", office_map),
                              ("entity_status", status_path))
              if f and Path(f).exists()]
    m = {"schema": "transparency-monitor.run-manifest/0.1", "run_id": RUN_ID, "generated": meta["generated"],
         "method_version": METHOD_VERSION, "status": "published", "baseline_run_id": BASELINE_RUN_ID,
         "code": {"repo": CODE_REPO, "commit": git("rev-parse", "--short", "HEAD") or "unknown",
                  "note": "tools/indicepa_expand/export_extension.py, tools/indicepa_expand/pruning/"},
         "entities": len(rows), "files": files, "immutable": True, "license": "CC BY 4.0",
         "generation": {"command": COMMAND, "inputs": inputs,
                        "deterministic": "con gli stessi ingressi gli sha256 dei file non cambiano"},
         "summary": s, "changes": ch, **({"corrects_run_id": CORRECTED_RUN_ID, "corrections": fix} if corrected else {}),
         "reasons": reasons_registry(), "rules": rreg,
         "sources": srcs,
         "column_provenance": {c: {"sources": src, "derivation": how} for c, (src, how) in COLUMN_PROVENANCE.items()},
         "personal_data": {"not_organisations": s["not_organisations"],
                           "redactions": red.take(),
                           "policy": "dati delle fonti pubbliche pubblicati come sono (0.5.2, decisione di Fabio del "
                                     "2/12/2026): codice fiscale, denominazione, categoria, sito e sezione AT senza "
                                     "sostituzioni; persone fisiche e imprese individuali tra le non incluse con il "
                                     "loro motivo; nelle colonne derivate (evidenza, ente di riferimento) caselle di "
                                     "posta e CF di persona fisica sostituiti"},
         "legal_note": "Classificazione proposta, in attesa della validazione giuridica (R2.5)."}
    (out / "README.md").write_text(readme(m), encoding="utf-8")
    m["files"]["README.md"] = {"sha256": sha256_file(out / "README.md"), "bytes": (out / "README.md").stat().st_size}
    _er.contracts.validate(m, "run_manifest", "0.1")
    (out / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return m


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(DEFAULT_DB))
    ap.add_argument("--at-db", default=str(DEFAULT_AT_DB))
    ap.add_argument("--office-map", default=str(DEFAULT_OFFICE_MAP))
    ap.add_argument("--status", default=str(DEFAULT_STATUS), help="visibilita_pa/registry/entity_status.csv")
    ap.add_argument("--baseline", default=str(DEFAULT_BASELINE), help="run di confronto (cartella pubblicata)")
    ap.add_argument("--corrected", default=str(DEFAULT_CORRECTED), help="run 0.5 corretto da questo (cartella)")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--data-root", default=str(ROOT), help="cartella che contiene lavoro/ (per lo sha256 delle fonti)")
    a = ap.parse_args(argv)
    m = export(Path(a.db), Path(a.at_db) if a.at_db else None, Path(a.out),
               Path(a.office_map) if a.office_map else None, Path(a.data_root),
               Path(a.status) if a.status else None, Path(a.baseline) if a.baseline else None,
               Path(a.corrected) if a.corrected else None)
    s = m["summary"]
    print(f"{RUN_ID}: {s['organisations']} organizzazioni, incluse {s['included']} {s['included_by_reason']}, "
          f"non incluse {s['not_included']} {s['not_included_by_reason']}")
    print(f"cambiamenti rispetto a {BASELINE_RUN_ID}: {m['changes']['changed_reason']} motivi, "
          f"{m['changes']['changed_outcome']} esiti")
    for name, e in m["files"].items():
        print(f"  {name}  {e['sha256']}  {e['bytes']} byte")
    return 0


if __name__ == "__main__":
    sys.exit(main())
