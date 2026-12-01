"""Fonti delle regole di sfoltimento (metodo indicepa-expand-extension-0.5).

Ogni fonte ha un URL ufficiale, la data di download o di lettura e la copia locale congelata. Le copie nuove stanno in
`lavoro/release/2026-12/inputs/` (SHA256SUMS accanto); lo sha256 si calcola dalla copia a ogni esecuzione, così il
registro non può divergere dai file. Una fonte può avere più file (anagrafi MIM di più anni, file mensili dei CIG):
allora `sha256` è il digest dell'elenco «sha256  nome» dei file, ordinato per nome, e i file sono in `files`.
Fonti ammesse (indicazione di Fabio): IndicePA, MIM, ANAC, MEF, ISTAT, Gazzetta Ufficiale, Normattiva.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
INPUTS_REL = "lavoro/release/2026-12/inputs"

IPA_DUMP = "https://indicepa.gov.it/ipa-dati/datastore/dump/"
MIM_CAT = "https://dati.istruzione.it/opendata/opendata/catalogo/elements1/"
NORMATTIVA = "https://www.normattiva.it/uri-res/N2Ls?"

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
    {"id": "ipa_ou", "name": "IndicePA, «Unità organizzative» (campi ridotti, senza responsabili)",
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
     "url": MIM_CAT + "SCUANAGRAFESTAT<anno>.csv, SCUANAAUTSTAT<anno>.csv", "retrieved": "2026-12-01T21:43Z",
     "path": f"{INPUTS_REL}/mim/", "glob": "SCUANA*.csv",
     "extra": ["lavoro/mim/SCUANAGRAFESTAT20252620250901.csv"],
     "used_for": "codici meccanografici, plessi, sedi di omnicomprensivi, scuole annesse ai convitti, siti delle scuole"},
    # --- ANAC CIG ------------------------------------------------------------------------------------------------
    {"id": "anac_cig_2024_2025", "name": "ANAC, dataset «cig-2024» e «cig-2025» (24 file mensili)",
     "url": "https://dati.anticorruzione.it/opendata/dataset/cig-2024 ; https://dati.anticorruzione.it/opendata/dataset/cig-2025",
     "retrieved": "2026-12-01T21:40Z", "path": f"{INPUTS_REL}/anac-cig/", "glob": "cig_csv_*.zip",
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
]
BY_ID = {s["id"]: s for s in SOURCES}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def files_of(s: dict, data_root: Path = ROOT) -> list[Path]:
    """File locali della fonte (sotto `data_root` quelli in lavoro/, sotto ROOT quelli del repository)."""
    base = data_root if s["path"].startswith("lavoro/") else ROOT
    p = base / s["path"]
    if s.get("glob"):
        out = sorted(p.glob(s["glob"]))
        out += [data_root / x for x in s.get("extra", [])]
        return [x for x in out if x.exists()]
    return [p] if p.exists() else []


def with_sha(data_root: Path = ROOT, ids: list[str] | None = None) -> list[dict]:
    """Fonti con sha256 (digest dell'elenco per le fonti con più file)."""
    out = []
    for s in SOURCES:
        if ids is not None and s["id"] not in ids:
            continue
        fs = files_of(s, data_root)
        d = {k: v for k, v in s.items() if k not in ("glob", "extra")}
        if s.get("glob"):
            lines = [f"{sha256_file(f)}  {f.name}" for f in fs]
            d["files"] = len(lines)
            d["sha256"] = hashlib.sha256("\n".join(lines).encode()).hexdigest() if lines else ""
        else:
            d["sha256"] = sha256_file(fs[0]) if fs else ""
        out.append(d)
    return out
