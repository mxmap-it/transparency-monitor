"""Fonti delle regole di sfoltimento (metodo indicepa-expand-extension-0.5.2).

Ogni fonte ha un URL ufficiale, la data di download o di lettura e la copia locale congelata. Le copie nuove stanno in
`lavoro/release/2026-12/inputs/` (SHA256SUMS accanto, scritto da `inputs_docs`); lo sha256 si
calcola dalla copia a ogni esecuzione, così il registro non può divergere dai file.

Una fonte può avere più file (anagrafi MIM di più anni, file mensili dei CIG): allora l'elenco dei file è **esplicito**
(`files`: nome, sha256, URL, data), `files_of` si ferma con un errore se un file manca o se nella cartella ce n'è uno
in più che il glob della fonte prenderebbe (0.5.1, verifica della riproduzione: con un glob un file mancante o in più
cambiava le regole in silenzio), e `verify` controlla lo sha256 di ogni file. Lo sha256 della fonte è il digest
dell'elenco «sha256  nome» dei file **ordinato per nome**, una riga per file, senza a capo finale.

0.5.2 (2/12/2026): le fonti nuove della 0.5.2 stanno in una cartella a parte, `lavoro/release/2026-12/inputs-r2/`
(SHA256SUMS proprio e SOURCES.md di tutte le fonti), così la cartella della 0.5.1 (con il suo SOURCES.md) resta
identica e il run 0.5.1 si riproduce ancora da un clone al suo commit.

Fonti ammesse (indicazione di Fabio): IndicePA, MIM, ANAC, MEF, ISTAT, Gazzetta Ufficiale, Normattiva.

    python -m pruning.sources [--data-root DIR] [--write | --check]   (da tools/indicepa_expand/)
scrive (o controlla) SHA256SUMS e SOURCES.md della cartella degli ingressi congelati.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
INPUTS_REL = "lavoro/release/2026-12/inputs"
INPUTS_R2_REL = "lavoro/release/2026-12/inputs-r2"   # 0.5.2: fonti aggiunte dopo il run 0.5.1

IPA_DUMP = "https://indicepa.gov.it/ipa-dati/datastore/dump/"
MIM_CAT = "https://dati.istruzione.it/opendata/opendata/catalogo/elements1/"
NORMATTIVA = "https://www.normattiva.it/uri-res/N2Ls?"
CIG_DL = "https://dati.anticorruzione.it/opendata/download/dataset/"


def _f(name: str, sha256: str, retrieved: str, url: str) -> dict:
    return {"name": name, "sha256": sha256, "retrieved": retrieved, "url": url}


# anagrafi MIM congelate (scuole statali e province autonome); SOURCE.txt della famiglia scuole, 1/12/2026
MIM_FILES = [_f(n, h, t, MIM_CAT + n) for n, h, t in [
    ("SCUANAAUTSTAT20151620160831.csv", "4cdba9d1bc0ef0835d988372f25fb9f9bc3f2fc39d187eca2536bf3a6f0304ea", "2026-12-01T21:44:51Z"),
    ("SCUANAAUTSTAT20262720260901.csv", "bafc5754fce0f597a5744d3e42768c674bd2212f2ec38a3e8bbf92e83701fbee", "2026-12-01T21:44:40Z"),
    ("SCUANAGRAFESTAT20151620160831.csv", "c03a43f9bd69959839e6c668a0b145cebf03a717a6ca7476160f747f88db7411", "2026-12-01T21:44:29Z"),
    ("SCUANAGRAFESTAT20161720170831.csv", "84dd542188ab65e9400e4210f60e06b947c0c00b0ff1bc028da75a5797322d8a", "2026-12-01T21:44:21Z"),
    ("SCUANAGRAFESTAT20171820170901.csv", "688b01836fde0e8ebb38c8759181dd778af4b4892f8f0b8fcaab49af5fbd0d5c", "2026-12-01T21:44:13Z"),
    ("SCUANAGRAFESTAT20181920190831.csv", "795989900b674e6eaf4acba5ed8e3a8149e96c011c129c9abb3892db109af912", "2026-12-01T21:44:05Z"),
    ("SCUANAGRAFESTAT20192020200831.csv", "9f51065ddffc8e242c2960d561e20a86b3578b0b9a26f65ce1e5c16b41c373ab", "2026-12-01T21:43:57Z"),
    ("SCUANAGRAFESTAT20202120210831.csv", "e8593f41ed799a9114a095a0c9b3e5d3067ec2b3526b4209766cded977b36923", "2026-12-01T21:43:49Z"),
    ("SCUANAGRAFESTAT20212220220831.csv", "d8d6edbaa4e8e486c98d1097a7545aaedcc8164f38d3c38599f876534844f255", "2026-12-01T21:43:41Z"),
    ("SCUANAGRAFESTAT20222320230831.csv", "85d463505bba9e3e98acd62a34efa10a32ac5aca9912db406b38738b1bba6569", "2026-12-01T21:43:34Z"),
    ("SCUANAGRAFESTAT20232420240831.csv", "21455ecb7b7bb337da15ee7350802e27992635c92d06b894780ef5e5f926fc7d", "2026-12-01T21:43:26Z"),
    ("SCUANAGRAFESTAT20242520250831.csv", "91fac2ac891aa111ad448123e33a0118a854ce58237f985d21b1d7424f0be6fa", "2026-12-01T21:43:18Z"),
    # copia di lavoro/mim/SCUANAGRAFESTAT20252620250901.csv (scaricato il 1/12/2026, SOURCE.txt), stessi byte
    ("SCUANAGRAFESTAT20252620250901.csv", "15cc3040ecdb004794a1e35e161784c924355d67294c750bd614e9176b92a42d", "2026-12-01"),
    ("SCUANAGRAFESTAT20262720260901.csv", "d27524bad636b07932f0abcc78336f5b0b7be7d93f47729c4b72e875694ae818", "2026-12-01T21:43:10Z"),
]]
# CIG ANAC 2024-2025, un file per mese (downloads.tsv della famiglia cessati, 1/12/2026)
CIG_FILES = [_f(f"cig_csv_{n[:4]}_{n[5:]}.zip", h, t, f"{CIG_DL}cig-{n[:4]}/filesystem/cig_csv_{n[:4]}_{n[5:]}.zip")
             for n, h, t in [
    ("2024-01", "efe81759821aa292c5f1476b103e6e4a3965b18de825d19277376bfdbefa4cee", "2026-12-01T21:40:15Z"),
    ("2024-02", "498c6a358a882943ecd4a66f78a3b275714136370a03f521cc4837a626b491fe", "2026-12-01T21:40:22Z"),
    ("2024-03", "a83be3c989c67d370e4890904700f68303749fbdd1b2835f0190ae5c4e1cf126", "2026-12-01T21:40:29Z"),
    ("2024-04", "28d02a34ae63d8aeb8fb002297da886200d80f812a4b79bc40a3836fbc921e29", "2026-12-01T21:40:35Z"),
    ("2024-05", "3aa17c7166bda16728e24cd4ad3ae6b093d9ffa417cb2f4396bfbe1f03d81e93", "2026-12-01T21:40:44Z"),
    ("2024-06", "ca7954fd97ac300638ae6c8b9a646730e96cd81c7c2362608c04359a49870566", "2026-12-01T21:40:51Z"),
    ("2024-07", "2fc3900190dbde984bbbcc20b1a06fcdb67501fae0f9c4dc28e4f4b986ccb0b6", "2026-12-01T21:40:59Z"),
    ("2024-08", "1b538d4e4d698758fee5a58e9a0b45d5b5d1c512b513ce83c9820eb6ca05f898", "2026-12-01T21:41:05Z"),
    ("2024-09", "a9c13999d805c92f8501e8fc928f9a0a9ab958dd42fb1864282dd0f17fb1495b", "2026-12-01T21:41:12Z"),
    ("2024-10", "617825370125354056dcee2726b4c146e4ee27d33bd7a376e9e763a2089b009c", "2026-12-01T21:41:21Z"),
    ("2024-11", "f9ac3ebbb1de6d51d67bf4f1ffe4656661b0d65662e0485ae8860e2f9f1e5e73", "2026-12-01T21:41:29Z"),
    ("2024-12", "eafee656b2941f15e75bff5c05d381282db9bedcc6727bfab3aff9d5473905d4", "2026-12-01T21:41:39Z"),
    ("2025-01", "8133cd5ea2b592b4e48afa1eb0ec2db1a831f00a254de077518f8263818a371c", "2026-12-01T21:41:47Z"),
    ("2025-02", "ddeb33a5c46fd3f1c4f2988c73e28ca148628670848b8a2a86fd12bffd02045f", "2026-12-01T21:41:56Z"),
    ("2025-03", "231c2f7713af92c1aef4314a42ccafddb2914d5a6730d8159d13bd54590f3a1f", "2026-12-01T21:42:04Z"),
    ("2025-04", "2b8651f49312bca7e356a63b29dc47da5945dfbf7b78bed57ce9aaff54ba1055", "2026-12-01T21:42:13Z"),
    ("2025-05", "8f4ef20c3d7a3bf43ff2181341b063e86abc10e0e09232cffd11d3e193aac7b4", "2026-12-01T21:42:23Z"),
    ("2025-06", "9006c457b0604f7040a2826ba0294da55379f75cd2756dcf1ad93a90276ebf34", "2026-12-01T21:42:31Z"),
    ("2025-07", "ad0c6265c81e78749d703e6a474e387e043ec69f2e5400264fcd4f91599315e8", "2026-12-01T21:42:41Z"),
    ("2025-08", "c16e7aa06d6fb0e0880cf797e6d04fdedf37e076c2fd83563dc4f4973e6b539f", "2026-12-01T21:42:48Z"),
    ("2025-09", "1b7d009a7120b92444f9ffc8d986a75bdd008cf86623721692e7f74bbf9ff154", "2026-12-01T21:42:56Z"),
    ("2025-10", "6e7e467cbb008cc846ee096d3b8e1955fe338d3426a913f0750218bca52901d5", "2026-12-01T21:43:06Z"),
    ("2025-11", "cb40213cb6b294650099bf6a6ccd656d9139c374796c903302d17359accc2e60", "2026-12-01T21:43:16Z"),
    ("2025-12", "6f696155e0b2ab4b2d608fe403e1bdc88a8a2c0d08812de325dd97ddedc6013a", "2026-12-01T21:43:28Z"),
]]

SOURCES: list[dict] = [
    # --- già usate dal run 0.4 (copie in lavoro/) ---------------------------------------------------------------
    {"id": "anac_l190", "name": "ANAC, registro delle comunicazioni art. 1 c.32 L. 190/2012 (anni 2015-2023)",
     "url": "https://dati.anticorruzione.it/rest/legge190/ricerca", "retrieved": "2026-11-03",
     "path": "lavoro/beta/enti.csv.gz",
     "used_for": "host e percorso del file L.190 dichiarato dalla stazione appaltante (url_l190), denominazione"},
    {"id": "ausa", "name": "ANAC, Anagrafe unica delle stazioni appaltanti (AUSA)",
     "url": "https://dati.anticorruzione.it/opendata/dataset/stazioni-appaltanti", "retrieved": "2026-11-03",
     "path": "lavoro/ausa/stazioni-appaltanti_csv.csv",
     "used_for": "comune ISTAT, provincia, indirizzo, stato e natura giuridica della stazione appaltante"},
    {"id": "ipa_enti", "name": "IndicePA, dataset «enti» (11/11/2026, quello del run)",
     "url": "https://indicepa.gov.it/ipa-dati/dataset/enti", "retrieved": "2026-11-11",
     "path": "lavoro/ipa/enti-2026-11-11.csv",
     "used_for": "enti IPA di appartenenza, successori e controllo «CF non in IPA»"},
    {"id": "ipa_sfe", "name": "IndicePA, dataset «Unità organizzative che ricevono fatture elettroniche» (SFE)",
     "url": IPA_DUMP + "57bd2be0-4d3d-41cd-bdb8-2f0a60d6f490?bom=False", "retrieved": "2026-12-01",
     "path": "lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv",
     "used_for": "precedenza di SFE (nessun CF delle regole è in SFE); UO della stessa forza allo stesso indirizzo"},
    {"id": "mef_2023", "name": "MEF, Dipartimento del Tesoro, censimento delle partecipazioni pubbliche 2023",
     "url": "https://www.dt.mef.gov.it/it/attivita_istituzionali/partecipazioni_pubbliche/", "retrieved": "2026-11-11",
     "path": "lavoro/mef/dati_partecipazioni_anno_2023.csv",
     "used_for": "forma giuridica, strumenti quotati, quote e controllo dichiarato, stato (liquidazione)"},
    {"id": "expand_db", "name": "indicepa-expand, database dei fatti (copia congelata del 1/12/2026)",
     "url": "", "retrieved": "2026-12-01", "path": "lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite",
     "used_for": "ultimo anno L.190, sito e host PVL dichiarati, stato AUSA"},
    {"id": "base_run", "name": "Run pubblicato indicepa-expand-extension-2026-11 (metodo 0.4, congelato)",
     "url": "https://github.com/mxmap-it/transparency-monitor/tree/main/data/runs/indicepa-expand-extension-2026-11",
     "retrieved": "2026-12-01", "path": "data/runs/indicepa-expand-extension-2026-11/manifest.json",
     "used_for": "universo delle regole (6.932 organizzazioni) e motivo di partenza"},
    {"id": "office_overrides", "name": "Eccezioni riviste a mano (articolazioni ed enti autonomi)",
     "url": "https://github.com/mxmap-it/transparency-monitor/blob/main/visibilita_pa/registry/office_overrides.csv",
     "retrieved": "", "path": "visibilita_pa/registry/office_overrides.csv",
     "used_for": "righe già riviste (precedenza), teste degli enti autonomi (corpi e forze armate)"},
    # --- IndicePA, scaricate il 1/12/2026 ------------------------------------------------------------------------
    {"id": "ipa_enti_20261201", "name": "IndicePA, dataset «enti» (1/12/2026)",
     "url": IPA_DUMP + "d09adf99-dc10-4349-8c53-27b1e5aa97b6?bom=False", "retrieved": "2026-12-01T21:45:05Z",
     "path": f"{INPUTS_REL}/ipa/enti-2026-12-01.csv",
     "used_for": "enti IPA attuali: scuole (Codice_MIUR, PEC, sito), camere di commercio, successori"},
    {"id": "ipa_pec_history", "name": "IndicePA, «Storico delle pec cessate degli enti»",
     "url": IPA_DUMP + "0e5b5f77-9d77-4a1c-92ae-86b4dc92e298?bom=False", "retrieved": "2026-12-01T21:40:42Z",
     "path": f"{INPUTS_REL}/ipa/pec-ente-storico.csv",
     "used_for": "CF già iscritti in IPA con un codice oggi cancellato (data di cessazione)"},
    {"id": "ipa_domicile_history", "name": "IndicePA, «Domicili digitali cessati»",
     "url": IPA_DUMP + "59dcf093-4751-4d01-8e33-27049967e21c?bom=False", "retrieved": "2026-12-01T21:40:55Z",
     "path": f"{INPUTS_REL}/ipa/domicili-digitali-cessati.csv",
     "used_for": "come sopra (storico dei domicili digitali)"},
    {"id": "ipa_aoo_ceased", "name": "IndicePA, «Aree organizzative omogenee cessate» (contiene nomi: mai pubblicato)",
     "url": IPA_DUMP + "0986cb3b-72d5-4630-92b5-74c225c32ed7?bom=False", "retrieved": "2026-12-01T21:40:49Z",
     "path": f"{INPUTS_REL}/ipa/aoo-cessate.csv",
     "used_for": "codici IPA cessati delle scuole (solo codici e denominazioni degli enti)"},
    {"id": "ipa_ou_interior", "name": "IndicePA, «Unità organizzative» di XZR4RNHR e m_it (campi ridotti)",
     "url": "https://indicepa.gov.it/ipa-dati/api/3/action/datastore_search?resource_id=b0aa1f6c-f135-4c8a-b416-"
            "396fed4e1a5d&limit=32000&filters=%7B%22Codice_IPA%22%3A%5B%22XZR4RNHR%22%2C%22m_it%22%5D%7D",
     "retrieved": "2026-12-01T21:40:49Z", "path": f"{INPUTS_REL}/ipa/ou-interno.json",
     "used_for": "UO della Polizia di Stato e dei Vigili del fuoco dello stesso tipo e luogo (corroborazione)"},
    {"id": "ipa_ou_20261201", "name": "IndicePA, «Unità organizzative» (1/12/2026, campi ridotti, senza responsabili)",
     "url": IPA_DUMP + "b0aa1f6c-f135-4c8a-b416-396fed4e1a5d?bom=False&fields=Codice_IPA,Denominazione_ente,"
            "Codice_fiscale_ente,Codice_uni_uo,Codice_uni_aoo,Codice_uni_uo_padre,Descrizione_uo,Data_istituzione,"
            "Codice_comune_ISTAT,Codice_catastale_comune", "retrieved": "2026-12-01T21:42:56Z",
     "path": f"{INPUTS_REL}/ipa/ou-reduced.csv",
     "used_for": "UO omologa nello stesso comune (uffici statali), albero UO (istituti MiC autonomi)"},
    {"id": "ipa_categories", "name": "IndicePA, «Categorie degli enti»",
     "url": IPA_DUMP + "84ebb2e7-0e61-427b-a1dd-ab8bb2a84f07?bom=False", "retrieved": "2026-12-01",
     "path": f"{INPUTS_REL}/ipa/categorie-enti.csv", "used_for": "codici di categoria (C14 ordini, L33 scuole, L35 CCIAA)"},
    # --- MIM -----------------------------------------------------------------------------------------------------
    {"id": "mim_school_registry", "name": "MIM, anagrafe delle scuole statali e delle province autonome, a.s. 2015/16-2026/27",
     "url": MIM_CAT + "SCUANAGRAFESTAT<anno>.csv, SCUANAAUTSTAT<anno>.csv (un file per anno, elenco in «files»)",
     "retrieved": "2026-12-01", "path": f"{INPUTS_REL}/mim/", "glob": "SCUANA*.csv", "files": MIM_FILES,
     "used_for": "codici meccanografici, plessi, sedi di omnicomprensivi, scuole annesse ai convitti, siti delle scuole"},
    # --- ANAC CIG ------------------------------------------------------------------------------------------------
    {"id": "anac_cig_2024_2025", "name": "ANAC, dataset «cig-2024» e «cig-2025» (24 file mensili)",
     "url": "https://dati.anticorruzione.it/opendata/dataset/cig-2024 ; https://dati.anticorruzione.it/opendata/dataset/cig-2025",
     "retrieved": "2026-12-01", "path": f"{INPUTS_REL}/anac-cig/", "glob": "cig_csv_*.zip", "files": CIG_FILES,
     "used_for": "attività dopo la cancellazione da IPA o dopo la soppressione (stazione appaltante o delegante)"},
    # --- ISTAT ---------------------------------------------------------------------------------------------------
    {"id": "istat_municipalities", "name": "ISTAT, Elenco dei comuni italiani",
     "url": "https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.csv",
     "retrieved": "2026-12-01T21:45:00Z", "path": f"{INPUTS_REL}/istat/Elenco-comuni-italiani.csv",
     "used_for": "comuni attivi (codice ISTAT, provincia)"},
    {"id": "istat_suppressed", "name": "ISTAT, Elenco dei comuni soppressi",
     "url": "https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-soppressi.zip",
     "retrieved": "2026-12-01T21:44:30Z", "path": f"{INPUTS_REL}/istat/Elenco-comuni-soppressi.zip",
     "used_for": "comuni estinti per fusione o incorporazione e comune di destinazione"},
    {"id": "istat_variations", "name": "ISTAT, Variazioni amministrative e territoriali dal 1991",
     "url": "https://www.istat.it/storage/codici-unita-amministrative/Variazioni-amministrative-e-territoriali-dal-1991.zip",
     "retrieved": "2026-12-01T21:44:30Z", "path": f"{INPUTS_REL}/istat/Variazioni-amministrative-e-territoriali-dal-1991.zip",
     "used_for": "provvedimento (legge regionale) della fusione, per riga"},
    {"id": "istat_s13_2026", "name": "ISTAT, elenco delle amministrazioni pubbliche (S13) 2026, GU 30/9/2026",
     "url": "https://www.istat.it/wp-content/uploads/2026/09/ISTAT_lista_AAPP_30settembre2026_def.pdf",
     "retrieved": "2026-12-01", "path": f"{INPUTS_REL}/istat/ISTAT_lista_AAPP_30settembre2026_def.pdf",
     "used_for": "enti di diritto privato nell'elenco S13 (restano inclusi)"},
    {"id": "istat_s13_2026_text", "name": "ISTAT, elenco S13 2026: testo estratto dal PDF (numeri di riga citati in "
                                         "registry/pruning/istat_s13_matches.csv)",
     "url": "pdftotext -layout ISTAT_lista_AAPP_30settembre2026_def.pdf s13-2026.txt (poppler 24.02.0; stessi byte "
            "rifacendolo)", "retrieved": "2026-12-01", "path": f"{INPUTS_REL}/istat/s13-2026.txt",
     "used_for": "riga dell'elenco S13 per ogni ente tenuto incluso (tabella istat_s13_matches.csv)"},
    {"id": "istat_s13_2026_note", "name": "ISTAT, nota esplicativa all'elenco S13 2026",
     "url": "https://www.istat.it/wp-content/uploads/2026/09/Nota-esplicativa-2026.pdf", "retrieved": "2026-12-01",
     "path": f"{INPUTS_REL}/istat/Nota-esplicativa-2026.pdf",
     "used_for": "criteri dell'elenco S13 (lettura della verifica della famiglia non PA)"},
    # --- norme (Normattiva, Gazzetta Ufficiale) ------------------------------------------------------------------
    {"id": "dpr_208_2001", "name": "d.P.R. 208/2001 (testo dell'art. 31 L. 121/1981: articolazioni della Polizia di Stato)",
     "url": NORMATTIVA + "urn:nir:presidente.repubblica:decreto:2001-03-22;208", "retrieved": "2026-12-01T22:44Z",
     "path": f"{INPUTS_REL}/laws/dpr-208-2001.html", "used_for": "base: questure, reparti e uffici della PS"},
    {"id": "dlgs_139_2006", "name": "d.lgs. 139/2006, art. 1 (Corpo nazionale dei vigili del fuoco)",
     "url": NORMATTIVA + "urn:nir:stato:decreto.legislativo:2006-03-08;139", "retrieved": "2026-12-01T22:44Z",
     "path": f"{INPUTS_REL}/laws/dlgs-139-2006.html", "used_for": "base: comandi provinciali del Corpo"},
    {"id": "gu_2018_057", "name": "GU SG n. 57 del 9/3/2018: DM MISE 16/2/2018 (camere di commercio, all. A e B)",
     "url": "https://www.gazzettaufficiale.it/eli/gu/2018/03/09/57/sg/pdf", "retrieved": "2026-12-01T21:44:38Z",
     "path": f"{INPUTS_REL}/laws/gu-sg-2018-057.pdf", "used_for": "camere di commercio accorpate e successore"},
    {"id": "gu_2017_219", "name": "GU SG n. 219 del 19/9/2017: DM MISE 8/8/2017 (premesse con i decreti istitutivi)",
     "url": "https://www.gazzettaufficiale.it/eli/gu/2017/09/19/219/sg/pdf", "retrieved": "2026-12-01T21:45:26Z",
     "path": f"{INPUTS_REL}/laws/gu-sg-2017-219.pdf", "used_for": "camere già accorpate (all. A)"},
    {"id": "dlgs_219_2016", "name": "d.lgs. 219/2016 (riordino delle camere di commercio)",
     "url": NORMATTIVA + "urn:nir:stato:decreto.legislativo:2016-11-25;219", "retrieved": "2026-12-01T21:51:30Z",
     "path": f"{INPUTS_REL}/laws/normattiva-dlgs-2016-219.html", "used_for": "base: accorpamento delle camere"},
    {"id": "gu_2016_203", "name": "GU SG n. 203 del 31/8/2016: d.lgs. 169/2016 (Autorità di sistema portuale, all. A)",
     "url": "https://www.gazzettaufficiale.it/eli/gu/2016/08/31/203/sg/pdf", "retrieved": "2026-12-01T21:50:54Z",
     "path": f"{INPUTS_REL}/laws/gu-sg-2016-203.pdf", "used_for": "porti → AdSP"},
    {"id": "gu_2017_027", "name": "GU SG n. 27 del 2/2/2017: DM Ambiente 294/2016 (Autorità di bacino distrettuali)",
     "url": "https://www.gazzettaufficiale.it/eli/gu/2017/02/02/27/sg/pdf", "retrieved": "2026-12-01T21:51:18Z",
     "path": f"{INPUTS_REL}/laws/gu-sg-2017-027.pdf", "used_for": "autorità di bacino soppresse e subentro"},
    {"id": "dl_109_2018_art12", "name": "DL 109/2018, art. 12 (ANSFISA subentra all'ANSF, soppressa)",
     "url": NORMATTIVA + "urn:nir:stato:decreto.legge:2018-09-28;109~art12", "retrieved": "2026-12-01T22:35:39Z",
     "path": f"{INPUTS_REL}/laws/normattiva-decreto.legge-2018-09-28-109-art12.html", "used_for": "ANSF → ANSFISA"},
    {"id": "dl_24_2022_art2", "name": "DL 24/2022, art. 2 c.2 (Unità campagna vaccinale soppressa, subentra il Ministero della salute)",
     "url": NORMATTIVA + "urn:nir:stato:decreto.legge:2022-03-24;24~art2", "retrieved": "2026-12-01T22:35:56Z",
     "path": f"{INPUTS_REL}/laws/normattiva-decreto.legge-2022-03-24-24-art2.html", "used_for": "Unità → m_sa"},
    {"id": "l_56_2014", "name": "L. 56/2014 (città metropolitane, province)",
     "url": NORMATTIVA + "urn:nir:stato:legge:2014-04-07;56", "retrieved": "2026-12-01T21:54:02Z",
     "path": f"{INPUTS_REL}/laws/normattiva-l-2014-56.html", "used_for": "Provincia di Milano → Città metropolitana"},
    {"id": "l_81_2014", "name": "L. 81/2014 (chiusura degli ospedali psichiatrici giudiziari)",
     "url": NORMATTIVA + "urn:nir:stato:legge:2014-05-30;81", "retrieved": "2026-12-01T21:54:05Z",
     "path": f"{INPUTS_REL}/laws/normattiva-l-2014-81.html", "used_for": "OPG chiusi (uffici del DAP)"},
    {"id": "gu_3s_2016_025", "name": "GU 3a serie speciale n. 25 del 18/6/2016 (L.R. Toscana 84/2015, riordino sanitario)",
     "url": "https://www.gazzettaufficiale.it/eli/gu/2016/06/18/25/s3/pdf", "retrieved": "2026-12-01T21:51:23Z",
     "path": f"{INPUTS_REL}/laws/gu-3s-2016-06-18-n25.pdf", "used_for": "USL toscane → 3 aziende USL"},
    {"id": "dlgs_33_2013_art2bis", "name": "d.lgs. 33/2013, art. 2-bis (testo vigente)",
     "url": NORMATTIVA + "urn:nir:stato:decreto.legislativo:2013-03-14;33~art2bis", "retrieved": "2026-12-01",
     "path": f"{INPUTS_REL}/laws/normattiva-dlgs-2013-33-art2bis.html", "used_for": "società quotate, enti di diritto privato"},
    {"id": "cad_art2", "name": "d.lgs. 82/2005 (CAD), art. 2 (testo vigente)",
     "url": NORMATTIVA + "urn:nir:stato:decreto.legislativo:2005-03-07;82~art2", "retrieved": "2026-12-01",
     "path": f"{INPUTS_REL}/laws/normattiva-dlgs-2005-82-art2.html", "used_for": "base IPA: lett. c solo società"},
    {"id": "tusp_art2", "name": "d.lgs. 175/2016 (TUSP), art. 2 (definizione di società quotata)",
     "url": NORMATTIVA + "urn:nir:stato:decreto.legislativo:2016-08-19;175~art2", "retrieved": "2026-12-01",
     "path": f"{INPUTS_REL}/laws/normattiva-dlgs-2016-175-art2.html", "used_for": "quotate: strumenti al 31/12/2015"},
    {"id": "tusp_art1", "name": "d.lgs. 175/2016 (TUSP), art. 1 (c.5: quotate e loro controllate)",
     "url": NORMATTIVA + "urn:nir:stato:decreto.legislativo:2016-08-19;175~art1", "retrieved": "2026-12-01",
     "path": f"{INPUTS_REL}/laws/normattiva-dlgs-2016-175-art1.html",
     "used_for": "regola respinta «controllate da quotate» (R01 non PA): il CAD lett. c esclude solo le quotate"},
    {"id": "l_121_1981", "name": "L. 121/1981 (ordinamento dell'amministrazione della pubblica sicurezza)",
     "url": NORMATTIVA + "urn:nir:stato:legge:1981-04-01;121", "retrieved": "2026-12-01T22:44Z",
     "path": f"{INPUTS_REL}/laws/legge-121-1981.html", "used_for": "base: articolazione della Polizia di Stato (art. 31)"},
    {"id": "dm_55_2013_art1", "name": "DM MEF 3/4/2013 n. 55, art. 1 (fatturazione elettronica: ambito)",
     "url": NORMATTIVA + "urn:nir:ministero.economia.e.finanze:decreto:2013-04-03;55~art1", "retrieved": "2026-12-01",
     "path": f"{INPUTS_REL}/laws/normattiva-dm-mef-2013-55-art1.html",
     "used_for": "base di SFE: amministrazioni dell'art. 1 c.209 L. 244/2007"},
    {"id": "dm_55_2013_art3", "name": "DM MEF 3/4/2013 n. 55, art. 3 (uffici di fatturazione elettronica in IPA)",
     "url": NORMATTIVA + "urn:nir:ministero.economia.e.finanze:decreto:2013-04-03;55~art3", "retrieved": "2026-12-01",
     "path": f"{INPUTS_REL}/laws/normattiva-dm-mef-2013-55-art3.html",
     "used_for": "base di SFE: gli uffici che ricevono fatture sono unità organizzative dell'ente in IPA"},
    {"id": "gu_2018_057_dm", "name": "GU SG n. 57 del 9/3/2018, pagina del DM MISE 16/2/2018 (camere di commercio)",
     "url": "https://www.gazzettaufficiale.it/eli/id/2018/03/09/18A01664/sg", "retrieved": "2026-12-01T21:51:19Z",
     "path": f"{INPUTS_REL}/laws/gu-2018-03-09-dm-mise-16-02-2018-cciaa.html",
     "used_for": "camere di commercio accorpate (testo del decreto; allegati nel PDF gu_2018_057)"},
    {"id": "l_2022_197", "name": "L. 197/2022, art. 1 c.557-558 (dimensionamento della rete scolastica)",
     "url": NORMATTIVA + "urn:nir:stato:legge:2022-12-29;197", "retrieved": "2026-12-01T21:54:09Z",
     "path": f"{INPUTS_REL}/laws/normattiva-l-2022-197.html",
     "used_for": "base: scuole accorpate dal dimensionamento dall'a.s. 2024/25 (registry/pruning/laws.csv)"},
    {"id": "dlgs_169_2016", "name": "d.lgs. 169/2016 (Autorità di sistema portuale)",
     "url": NORMATTIVA + "urn:nir:stato:decreto.legislativo:2016-08-04;169", "retrieved": "2026-12-01T21:59:40Z",
     "path": f"{INPUTS_REL}/laws/normattiva-dlgs-2016-169.html", "used_for": "base: porti → AdSP (testo; allegato A nel PDF gu_2016_203)"},
    {"id": "dpcm_57_2024", "name": "DPCM 15 marzo 2024, n. 57, art. 24 (uffici del Ministero della cultura dotati di "
                                   "autonomia speciale)",
     "url": NORMATTIVA + "urn:nir:presidente.consiglio.ministri:decreto:2024-03-15;57~art24",
     "retrieved": "2026-12-01T23:54:14Z", "path": f"{INPUTS_REL}/laws/normattiva-dpcm-2024-57-art24.html",
     "used_for": "enti autonomi del Ministero della cultura (base nelle eccezioni e negli uffici MiC delle regole)"},
    # --- 0.5.2: casi particolari (enti autonomi per legge, uffici scolastici regionali) ----------------------------
    {"id": "dlgs_300_1999_art75", "name": "d.lgs. 300/1999, art. 75 (uffici scolastici regionali «autonomi centri di "
                                          "responsabilità amministrativa»)",
     "url": NORMATTIVA + "urn:nir:stato:decreto.legislativo:1999-07-30;300~art75",
     "retrieved": "2026-12-02T12:31:50Z", "path": f"{INPUTS_R2_REL}/laws/normattiva-dlgs-1999-300-art75.html",
     "used_for": "un ente autonomo per ufficio scolastico regionale; ambiti territoriali come sue articolazioni"},
    {"id": "l_222_1985_art55", "name": "L. 222/1985, art. 55 (Fondo edifici di culto: patrimonio unico)",
     "url": NORMATTIVA + "urn:nir:stato:legge:1985-05-20;222~art55",
     "retrieved": "2026-12-02T12:31:56Z", "path": f"{INPUTS_R2_REL}/laws/normattiva-l-1985-222-art55.html",
     "used_for": "Fondo edifici di culto: istituzione"},
    {"id": "l_222_1985_art56", "name": "L. 222/1985, art. 56 (Fondo edifici di culto: personalità giuridica)",
     "url": NORMATTIVA + "urn:nir:stato:legge:1985-05-20;222~art56",
     "retrieved": "2026-12-02T12:32:06Z", "path": f"{INPUTS_R2_REL}/laws/normattiva-l-1985-222-art56.html",
     "used_for": "Fondo edifici di culto: ente autonomo (personalità giuridica), non articolazione del Ministero"},
    {"id": "dpr_244_2010", "name": "d.P.R. 244/2010, art. 1 (Fondo di assistenza per il personale della Polizia di "
                                   "Stato: personalità giuridica di diritto pubblico)",
     "url": NORMATTIVA + "urn:nir:presidente.repubblica:decreto:2010-10-29;244",
     "retrieved": "2026-12-02T12:32:50Z", "path": f"{INPUTS_R2_REL}/laws/normattiva-dpr-2010-244.html",
     "used_for": "Fondo di assistenza per il personale della Polizia di Stato: ente autonomo, non articolazione"},
    # --- IndicePA: letti dai verificatori, non dalle regole -------------------------------------------------------
    {"id": "ipa_aoo_20261201", "name": "IndicePA, «Aree organizzative omogenee» (1/12/2026, campi ridotti)",
     "url": IPA_DUMP + "cdaded04-f84e-4193-a720-47d6d5f422aa?bom=False&fields=Codice_IPA,Denominazione_ente,"
            "Codice_fiscale_ente,Codice_uni_aoo,Denominazione_aoo,Data_istituzione,Codice_comune_ISTAT,"
            "Codice_catastale_comune,Mail1", "retrieved": "2026-12-01T21:46:28Z",
     "path": f"{INPUTS_REL}/ipa/aoo-reduced.csv",
     "used_for": "verifica indipendente degli uffici statali (AOO omologhe); non letto dalle regole"},
]
BY_ID = {s["id"]: s for s in SOURCES}
if len(BY_ID) != len(SOURCES):
    raise ValueError("fonti con lo stesso id in sources.py")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def base_of(s: dict, data_root: Path = ROOT) -> Path:
    """Copia locale (file o cartella): sotto `data_root` quelle in lavoro/, sotto ROOT quelle del repository."""
    return (data_root if s["path"].startswith("lavoro/") else ROOT) / s["path"]


def files_of(s: dict, data_root: Path = ROOT) -> list[Path]:
    """File locali della fonte, nell'ordine dell'elenco (per nome). Per le fonti con più file: errore se un file
    dell'elenco manca o se nella cartella c'è un file in più che il glob della fonte prenderebbe."""
    p = base_of(s, data_root)
    if not s.get("files"):
        return [p] if p.exists() else []
    want = [p / f["name"] for f in s["files"]]
    missing = [x.name for x in want if not x.exists()]
    extra = sorted({x.name for x in p.glob(s["glob"])} - {x.name for x in want}) if p.is_dir() else []
    if missing or extra:
        raise FileNotFoundError(f"{s['id']}: file mancanti {missing}, file in più {extra} in {p}")
    return want


def files_digest(files: list[dict]) -> str:
    """Digest dell'elenco «sha256  nome» ordinato per nome (una riga per file, senza a capo finale)."""
    lines = [f"{f['sha256']}  {f['name']}" for f in sorted(files, key=lambda f: f["name"])]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def verify(data_root: Path = ROOT, ids: list[str] | None = None) -> None:
    """Controlla che i file delle fonti con elenco esplicito ci siano tutti, senza file in più, con lo sha256 atteso."""
    bad = []
    for s in SOURCES:
        if not s.get("files") or (ids is not None and s["id"] not in ids):
            continue
        for path, f in zip(files_of(s, data_root), s["files"]):
            if sha256_file(path) != f["sha256"]:
                bad.append(f"{s['id']}/{f['name']}")
    if bad:
        raise ValueError(f"sha256 diverso dall'elenco di sources.py: {bad}")


def with_sha(data_root: Path = ROOT, ids: list[str] | None = None) -> list[dict]:
    """Fonti con sha256 della copia locale; per le fonti con più file il digest dell'elenco e l'elenco stesso
    (nome, URL, data, sha256), dopo il controllo dei file."""
    out = []
    for s in SOURCES:
        if ids is not None and s["id"] not in ids:
            continue
        d = {k: v for k, v in s.items() if k not in ("glob", "files")}
        if s.get("files"):
            d["files"] = [dict(f) for f in sorted(s["files"], key=lambda f: f["name"])]
            # cartella assente (fonte non copiata, come un file singolo mancante): sha256 vuoto; cartella presente:
            # tutti i file dell'elenco e nessuno in più, con lo sha256 atteso, altrimenti errore
            if base_of(s, data_root).is_dir():
                verify(data_root, [s["id"]])
                d["sha256"] = files_digest(s["files"])
            else:
                d["sha256"] = ""
        else:
            fs = files_of(s, data_root)
            d["sha256"] = sha256_file(fs[0]) if fs else ""
        out.append(d)
    return out


def inputs_docs(data_root: Path = ROOT) -> dict[str, str]:
    """Testo di SHA256SUMS (tutti i file della cartella degli ingressi congelati) e di SOURCES.md (fonti di questo
    modulo). Errore se un file della cartella non è registrato in nessuna fonte."""
    rows = with_sha(data_root)
    sums_by_dir = {}
    for rel in (INPUTS_REL, INPUTS_R2_REL):
        inp = data_root / rel
        known = set()
        for s in SOURCES:
            if not s["path"].startswith(rel + "/"):
                continue
            if s.get("files"):
                known |= {(base_of(s, data_root) / f["name"]).resolve() for f in s["files"]}
            else:
                known.add(base_of(s, data_root).resolve())
        files = sorted(x for x in inp.rglob("*") if x.is_file() and x.name not in ("SHA256SUMS", "SOURCES.md"))
        unknown = [str(x.relative_to(inp)) for x in files if x.resolve() not in known]
        if unknown:
            raise ValueError(f"file congelati senza fonte registrata: {unknown}")
        sums_by_dir[rel] = "".join(f"{sha256_file(x)}  ./{x.relative_to(inp).as_posix()}\n" for x in files)
    md = ["# Fonti congelate per indicepa-expand-extension-0.5.2", "",
          "Copie di sola lettura delle fonti ufficiali usate dalle regole di sfoltimento "
          "(`tools/indicepa_expand/pruning/`). Elenco per file con sha256: `SHA256SUMS`. Per le fonti con più file lo "
          "sha256 è il digest dell'elenco «sha256  nome» ordinato per nome; i file sono elencati sotto la tabella. "
          "Le fonti aggiunte dalla 0.5.2 stanno in `lavoro/release/2026-12/inputs-r2/` (SHA256SUMS proprio).",
          "Generato da `tools/indicepa_expand/pruning/sources.py` (`python -m pruning.sources --write`, da "
          "`tools/indicepa_expand/`).", "",
          "| id | fonte | URL | scaricata | copia | sha256 | uso |", "|---|---|---|---|---|---|---|"]
    for d in rows:
        n = f" ({len(d['files'])} file)" if d.get("files") else ""
        md.append(f"| `{d['id']}` | {d['name']} | {d['url'] or '—'} | {d['retrieved'] or '—'} | `{d['path']}`{n} | "
                  f"`{d['sha256'] or '—'}` | {d['used_for']} |")
    for d in rows:
        if d.get("files"):
            md += ["", f"## `{d['id']}`: file", "", "| file | URL | scaricato | sha256 |", "|---|---|---|---|"]
            md += [f"| `{f['name']}` | {f['url']} | {f['retrieved']} | `{f['sha256']}` |" for f in d["files"]]
    # 0.5.2: SOURCES.md completo nella cartella nuova; quello della cartella 0.5.1 resta com'era (riproduzione del run
    # 0.5.1 da un clone al suo commit)
    return {f"{INPUTS_REL}/SHA256SUMS": sums_by_dir[INPUTS_REL], f"{INPUTS_R2_REL}/SHA256SUMS": sums_by_dir[INPUTS_R2_REL],
            f"{INPUTS_R2_REL}/SOURCES.md": "\n".join(md) + "\n"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="SHA256SUMS e SOURCES.md degli ingressi congelati")
    ap.add_argument("--data-root", default=str(ROOT), help="cartella che contiene lavoro/")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.data_root)
    docs = inputs_docs(root)
    if a.check:
        bad = [k for k, t in docs.items() if not (root / k).exists() or (root / k).read_text(encoding="utf-8") != t]
        print("SHA256SUMS e SOURCES.md coerenti con sources.py" if not bad else f"diversi: {', '.join(bad)}")
        return 1 if bad else 0
    for k, t in docs.items():
        (root / k).write_text(t, encoding="utf-8")
    print(f"scritti {', '.join(docs)} in {root}")
    return 0


if __name__ == "__main__":
    if __package__ in (None, ""):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.exit(main())
