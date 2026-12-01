"""indicepa-expand: export riproducibile dell'«estensione di IndicePA» (metodo indicepa-expand-extension-0.4).

Per ogni organizzazione di expand.sqlite (enti stazioni appaltanti in ANAC ma assenti da IndicePA) decide se,
secondo il criterio di METODO.md («Estensione di IndicePA»), dovrebbe stare in IndicePA e perché, oppure perché
no. Le persone fisiche non entrano nei file (solo il conteggio). Basi normative: diagnosi/indicepa-expand/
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
Dati personali (1/12/2026 sera, pubblicazione senza password, decisions/publication-2026-12-01.md): oltre all'elenco
rivisto a mano (WITHHELD_NAMES), la denominazione di un'organizzazione che non è di categoria pubblica si toglie
quando è quella di una società di persone (s.n.c., s.a.s., s.d.f., «& C.»), di un'impresa di famiglia («e figli»,
«F.lli») o di un condominio (`core/privacy.py`): la riga resta con il codice fiscale. Se il sito o la sezione AT
ripetono il nome tolto nell'indirizzo (es. il cognome nel dominio), si tolgono anche loro. Classificazione invariata.

    .venv/bin/python tools/indicepa_expand/export_extension.py [--db PATH] [--at-db PATH] [--office-map PATH] [--out DIR]

Scrive in `lavoro/release/2026-11/runs/indicepa-expand-extension-2026-11/`:
  extension.csv       enti inclusi (dovrebbero stare in IndicePA)
  not-included.csv    organizzazioni non incluse, con il motivo
  extension.json      entrambi gli elenchi, conteggi, basi normative, etichette italiane dei codici
  README.md           descrizione per il repo dati
  manifest.json       run-manifest/0.1 + sha256 dei file e degli ingressi + comando di generazione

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
from visibilita_pa.core import privacy  # noqa: E402
from visibilita_pa.products.at.rules import ALBO, resource_rule  # noqa: E402
from visibilita_pa.registry import ipa_offices  # noqa: E402

_spec = importlib.util.spec_from_file_location("export_runs", ROOT / "tools" / "release" / "export_runs.py")
_er = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_er)
Redactor, is_personal_cf, CODE_REPO = _er.Redactor, _er.is_personal_cf, _er.CODE_REPO

METHOD_VERSION = "indicepa-expand-extension-0.4"
RUN_ID = "indicepa-expand-extension-2026-11"
COMMAND = ".venv/bin/python tools/indicepa_expand/export_extension.py"
DATA_REPO = "https://github.com/mxmap-it/transparency-monitor"
# ingressi congelati (copie di sola lettura del 1/12/2026): la mappa AT viva cambia con la rimisura
INPUTS = ROOT / "lavoro" / "release" / "2026-11" / "inputs"
DEFAULT_DB = INPUTS / "expand-2026-12-01.sqlite"
DEFAULT_AT_DB = INPUTS / "cross-pvl-2026-11.snapshot-2026-12-01.sqlite"
DEFAULT_OFFICE_MAP = ROOT / "lavoro" / "ipa" / "office-map-2026-12-01.csv"
DEFAULT_OUT = ROOT / "lavoro" / "release" / "2026-11" / "runs" / RUN_ID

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
# persone fisiche: CF di 16 caratteri, oppure natura «imprese individuali» (partita IVA di 11 cifre di una persona)
INDIVIDUAL = re.compile(r"IMPRES\w*\s+INDIVIDUAL", re.I)
# denominazioni controllate a mano che potrebbero essere un nome di persona: la riga resta, il nome no; le altre
# le trova la regola di core/privacy.py (società di persone, imprese di famiglia, condomini) fuori dalle categorie
# pubbliche: lì «F.lli» è una scuola intitolata e «SNC» un indirizzo senza numero civico
WITHHELD_NAMES = {"01467250245"}  # solo un cognome, categoria vuota, sito di un comune (revisione del 1/12/2026)

INCLUDED_REASONS = ("public_control_mef", "public_administration_category", "public_economic_entity_category")
EXCLUDED_REASONS = ("office_of_ipa_entity", "office_of_autonomous_entity", "listed_company", "minority_stake", "no_public_control_evidence", "undetermined_category",
                    "ceased", "already_in_ipa")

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
    "ceased": "",
    "already_in_ipa": "",
    "office_of_ipa_entity": "obblighi in capo all'ente di appartenenza, già in IndicePA",
    "office_of_autonomous_entity": "obblighi in capo all'ente autonomo di appartenenza (corpo o forza armata)",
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
        "ceased": "Cessato",
        "already_in_ipa": "Già in IndicePA",
        "office_of_ipa_entity": "Articolazione di un ente già in IPA",
        "office_of_autonomous_entity": "Articolazione di un ente autonomo (corpo o forza armata)",
    },
    "office_match": {"ipa_sfe": "dataset SFE di IndicePA", "override": "eccezione rivista a mano"},
    "autonomy": {"office": "articolazione di un ente IPA", "autonomous": "ente autonomo collegato a un ente IPA"},
    "confidence": {"confirmed": "confermato", "measured": "misurato", "candidate": "candidato",
                   "unknown": "ignoto"},
    "at_source": {"at_map": "mappa AT (link PVL)", "beta_probe": "sonda della beta"},
}

SITE_CHECK_SOURCES = ("confirm_crawl_residential2", "confirm_crawl_residential", "confirm_crawl")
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
    {"id": "dpcm_57_2024", "name": "DPCM 15 marzo 2024, n. 57, art. 24 (istituti MiC dotati di autonomia speciale)",
     "url": "https://www.normattiva.it/uri-res/N2Ls?urn:nir:presidente.consiglio.ministri:decreto:2024-03-15;57",
     "downloaded": "2026-12-01 (letto)", "path": "",
     "used_for": "enti autonomi del Ministero della cultura (base nelle eccezioni)"},
    {"id": "office_overrides", "name": "Eccezioni riviste a mano (articolazioni, enti autonomi, reparti)",
     "url": "https://github.com/mxmap-it/transparency-monitor/blob/main/visibilita_pa/registry/office_overrides.csv",
     "downloaded": "", "path": "visibilita_pa/registry/office_overrides.csv",
     "used_for": "articolazioni non in SFE, enti autonomi (con base e fonte per riga), reparti di corpi e forze"},
    {"id": "office_map", "name": "Mappa articolazione → ente (tools/build_office_map.py da ipa_sfe, ipa_enti, "
                                 "office_overrides)", "url": "", "downloaded": "2026-12-01",
     "path": "lavoro/ipa/office-map-2026-12-01.csv",
     "used_for": "motivi office_of_ipa_entity e office_of_autonomous_entity, colonne parent_*, autonomy"},
    {"id": "mim_anagrafe", "name": "MIM, anagrafe delle scuole statali a.s. 2025/26",
     "url": "https://dati.istruzione.it/opendata/opendata/catalogo/elements1/SCUANAGRAFESTAT20252620250901.csv",
     "downloaded": "2026-12-01", "path": "lavoro/mim/SCUANAGRAFESTAT20252620250901.csv",
     "used_for": "non usato da questo export (sostituti dei siti .gov.it scaduti nel Monitor)"},
    {"id": "legacy_govit", "name": "Siti IPA .gov.it scaduti e loro sostituti (tools/legacy_govit.py)",
     "url": "", "downloaded": "2026-12-01", "path": "lavoro/ipa/legacy-govit-2026-12-01.csv",
     "used_for": "non usato da questo export (Monitor)"},
]
# colonna -> (fonti, come si ricava)
COLUMN_PROVENANCE = {
    "cf": (["anac_l190"], "codice fiscale della stazione appaltante"),
    "name": (["anac_l190", "ausa"], "denominazione ANAC L.190, altrimenti AUSA; tolta se può essere un nome di persona "
                                    "(elenco rivisto a mano; società di persone, imprese di famiglia e condomini "
                                    "fuori dalle categorie pubbliche)"),
    "category_source": (["anac_l190", "ausa"], "categoria giuridica del registro ANAC; se vuota, natura AUSA"),
    "region": (["anac_l190"], "regione del registro ANAC"),
    "municipality": (["ausa"], "comune dall'indirizzo AUSA"),
    "province": (["ausa"], "provincia dall'indirizzo AUSA"),
    "included": (["expand_db", "office_map"], "esito del criterio (METODO, «Estensione di IndicePA»)"),
    "reason": (["ipa_enti", "ausa", "mef_2023", "anac_l190", "office_map"], "primo motivo del criterio che vale"),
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
}


def sources_with_sha(data_root: Path = ROOT) -> list[dict]:
    """Fonti con sha256 della copia locale: i file in `lavoro/` (fuori da git) si cercano sotto `data_root`, quelli
    del repository sotto ROOT."""
    out = []
    for s in SOURCES:
        p = ((data_root if s["path"].startswith("lavoro/") else ROOT) / s["path"]) if s["path"] else None
        out.append({**s, "sha256": sha256_file(p) if p and p.exists() else ""})
    return out
ADDR_RE = re.compile(r",\s*(\d{5}),\s*(.+?)\s*\(([^()]*)\)\s*$")

COLUMNS = ["cf", "name", "category_source", "region", "municipality", "province", "included", "reason",
           "other_reasons", "confidence", "transparency_basis", "ipa_basis", "legal_status", "in_liquidation",
           "mef_public_share", "mef_control_type", "control_check", "website", "website_confidence",
           "website_check", "at_section_url", "at_section_source", "at_section_confidence", "ausa_code",
           "parent_ipa_code", "parent_cf", "parent_name", "office_match", "autonomy", "autonomy_basis"]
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


def classify(category: str, f: dict, reconcile: str,
             office: ipa_offices.OfficeLink | None = None) -> tuple[bool, str, list[str], str]:
    """(incluso, motivo principale, altri motivi, confidenza) per un'organizzazione. Un'articolazione di un ente
    già in IPA esce prima di ogni altra regola (0.2)."""
    if office:
        reason = "office_of_ipa_entity" if office.parent_ipa_code else "office_of_autonomous_entity"
        return False, reason, [], OFFICE_CONFIDENCE[office.match]
    obl = f.get("obligation_class") or []
    obl_value, obl_conf = (obl[0][0], obl[0][2]) if obl else ("", "")
    ausa_stato = first(f, "ausa_stato")
    mef_stato = first(f, "mef_stato")
    if reconcile == "in_ipa":
        return False, "already_in_ipa", [], "measured"
    if ausa_stato == "CESSATO" or "essat" in mef_stato:
        return False, "ceased", [], "measured"
    reasons = []
    if obl_value == "controllo_pubblico":
        reasons.append(("public_control_mef", obl_conf))
    if category in PA_CATEGORIES:
        reasons.append(("public_administration_category", "candidate"))
    if category in EPE_CATEGORIES:
        reasons.append(("public_economic_entity_category", "candidate"))
    if reasons:
        reasons.sort(key=lambda r: CONF_RANK.get(r[1], 9))
        return True, reasons[0][0], [r[0] for r in reasons[1:]], reasons[0][1]
    if obl_value == "quotata":
        return False, "listed_company", [], obl_conf
    if obl_value == "partecipata_minoritaria":
        return False, "minority_stake", [], obl_conf
    if category and TUEL_MARK not in category and PRIVATE_LAW.match(category):
        return False, "no_public_control_evidence", [], "unknown"
    return False, "undetermined_category", [], "unknown"


def ipa_basis(reason: str, category: str) -> str:
    if reason == "public_administration_category":
        return IPA_BASIS["public_administration_category"]
    if reason == "public_control_mef":
        return IPA_BASIS["public_control_company" if COMPANY.match(category) else "to_verify"]
    if reason == "public_economic_entity_category":
        return IPA_BASIS["to_verify"]
    return ""


def build_rows(db: Path, at_db: Path | None, office_map: Path | None = None) -> tuple[list[dict], dict]:
    con = ro(db)
    facts = load_facts(con)
    ents = con.execute("SELECT cf, name, category, region FROM entities ORDER BY cf").fetchall()
    gen = con.execute("SELECT max(ts) FROM (SELECT max(last_seen) ts FROM facts UNION ALL "
                      "SELECT max(ts) FROM log)").fetchone()[0]
    con.close()
    at = at_sections(at_db, {e[0] for e in ents})
    offices = ipa_offices.load_map(office_map)
    rows, skipped = [], Counter()
    for cf, name, category, region in ents:
        f = facts.get(cf, {})
        category = (category or "").strip() or first(f, "ausa_natura").strip()
        if is_personal_cf(cf) or INDIVIDUAL.search(category):
            skipped["natural_person"] += 1
            continue
        name = withheld = name or first(f, "name")
        if cf in WITHHELD_NAMES or privacy.withheld_name_reason(
                name, public_body=category.upper() in PA_CATEGORIES | EPE_CATEGORIES):
            name, skipped["name_withheld"] = "", skipped["name_withheld"] + 1
        else:
            withheld = ""
        reconcile = first(f, "reconcile_class")
        link = offices.get(cf)
        office = link if link and link.autonomy == ipa_offices.AUTONOMY_OFFICE else None
        included, reason, others, conf = classify(category, f, reconcile, office)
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
        # denominazione tolta: via anche il sito o la sezione AT il cui indirizzo ne ripete il nome
        if withheld and privacy.mentions_name(site, withheld):
            site, site_conf, check = "", "", ""
        if withheld and privacy.mentions_name(at_url, withheld):
            at_url, at_src, at_conf = "", "", ""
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
            "parent_ipa_code": link.parent_ipa_code if link else "", "parent_cf": link.parent_cf if link else "",
            "parent_name": link.parent_name if link else "", "office_match": office.match if office else "",
            "autonomy": link.autonomy if link else "",
            "autonomy_basis": link.basis if link and link.autonomy == ipa_offices.AUTONOMY_AUTONOMOUS else "",
        })
    meta = {"generated": gen, "entities_in_db": len(ents), "skipped": dict(skipped)}
    return rows, meta


# --- scrittura ------------------------------------------------------------------------------------------------

def _cell(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    return "" if v is None else str(v)


def write_csv(p: Path, rows: list[dict], red: Redactor):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow([red.text(_cell(r[c])) for c in COLUMNS])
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
        "organisations": len(rows),
        "included": sum(inc.values()),
        "not_included": sum(exc.values()),
        "natural_persons_excluded": meta["skipped"].get("natural_person", 0),
        "names_withheld": meta["skipped"].get("name_withheld", 0),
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
    }


def readme(m: dict) -> str:
    s = m["summary"]
    f = m["files"]
    lines = [
        "# indicepa-expand — enti che dovrebbero stare in IndicePA (novembre 2026)", "",
        "Organizzazioni che risultano stazioni appaltanti nel registro ANAC (L. 190/2012) ma non sono in "
        "IndicePA, e che secondo il criterio del metodo `" + METHOD_VERSION + "` dovrebbero esserci, con il "
        "motivo. Le organizzazioni non incluse sono in `not-included.csv`, ciascuna con il suo motivo. "
        "Le persone fisiche sono escluse. Le articolazioni di enti già in IndicePA (reparti, comandi, "
        "questure, uffici giudiziari… con codice fiscale proprio) non sono enti a sé: sono tra le non incluse "
        "con il motivo `office_of_ipa_entity` e l'ente di appartenenza.", "",
        f"- **run_id**: `{m['run_id']}`",
        f"- **Metodo**: `{m['method_version']}` (METODO.md del repo del codice, sezione «Estensione di "
        f"IndicePA»; commit `{m['code']['commit']}`)",
        f"- **Dati aggiornati al**: {m['generated']}",
        "- **Licenza**: CC BY 4.0 — citare «Transparency Monitor»",
        "- **Stato giuridico**: classificazione **proposta**, in attesa della validazione giuridica (R2.5); "
        "non è un accertamento.", "",
        "## Conteggi", "",
        f"- codici fiscali in indicepa-expand: {s['entities_in_db']}; organizzazioni esaminate: "
        f"{s['organisations']} (persone fisiche escluse: {s['natural_persons_excluded']})",
        f"- **incluse: {s['included']}**"]
    lines += [f"  - `{k}`: {v}" for k, v in s["included_by_reason"].items()]
    lines += [f"- non incluse: {s['not_included']}"]
    lines += [f"  - `{k}`: {v}" for k, v in s["not_included_by_reason"].items()]
    lines += ["", "## File", "", "| file | righe | sha256 |", "|---|---:|---|"]
    for name, e in f.items():
        lines.append(f"| `{name}` | {e.get('rows', '')} | `{e['sha256']}` |")
    lines += ["", "## Colonne principali", "",
              "- `included`: `true` se l'ente dovrebbe stare in IndicePA",
              "- `reason`: motivo principale (" + ", ".join(f"`{k}`" for k in INCLUDED_REASONS + EXCLUDED_REASONS)
              + "); `other_reasons`: altri motivi di inclusione",
              "- `confidence`: `confirmed` (confermato) | `measured` (misurato) | `candidate` (candidato) | "
              "`unknown` (ignoto)",
              "- `transparency_basis`, `ipa_basis`: riferimenti normativi; «da verificare» dove il metodo non li "
              "documenta",
              "- `category_source`: categoria giuridica come nel registro ANAC (ripiego: natura AUSA)",
              "- `website`, `website_confidence`, `website_check`: sito ricostruito e verifica del crawl",
              "- `at_section_url`, `at_section_source`: sezione «Amministrazione trasparente» (`at_map` = trovata "
              "dai link PVL; `beta_probe` = candidata della beta)",
              "- `parent_ipa_code`, `parent_cf`, `parent_name`, `office_match`: per le articolazioni, l'ente IPA di "
              "appartenenza e la fonte dell'abbinamento (`ipa_sfe` = dataset SFE di IndicePA, livello `measured`; "
              "`override` = eccezione rivista a mano, livello `candidate`)",
              "- `autonomy`: `office` (articolazione: motivo `office_of_ipa_entity`) o `autonomous` (ente autonomo "
              "collegato all'ente IPA delle colonne `parent_*`: classificato come ogni altro ente); "
              "`autonomy_basis`: base dell'autonomia (norma o sezione AT propria)",
              "", "Etichette italiane dei codici: chiave `labels` di `extension.json`.", "",
              "## Fonti", "",
              "| fonte | URL | scaricata o letta | copia locale | sha256 | uso |", "|---|---|---|---|---|---|"]
    lines += [f"| {s['name']} | {s['url'] or '—'} | {s['downloaded'] or '—'} | `{s['path']}` | "
              f"`{s['sha256'] or '—'}` | {s['used_for']} |".replace("| `` |", "| — |") for s in m["sources"]]
    lines += ["", "La riga «Eccezioni riviste a mano» è nel repository del codice al commit indicato sopra.", "",
              "## Provenienza delle colonne", "", "| colonna | fonti | come si ricava |", "|---|---|---|"]
    lines += [f"| `{c}` | {', '.join(f'`{x}`' for x in src) or '—'} | {how} |"
              for c, (src, how) in COLUMN_PROVENANCE.items()]
    lines += ["",
              "## Versioni del metodo", "",
              "- `indicepa-expand-extension-0.4` (1/12/2026 sera, decisione di Fabio): un ente autonomo per corpo "
              "(Guardia costiera, Vigili del fuoco) ed Esercito, Marina e Aeronautica autonomi dal Ministero della "
              "Difesa; le loro unità escono con il motivo `office_of_autonomous_entity`; altri uffici con sito e "
              "sezione AT propri diventano enti autonomi.",
              "- `indicepa-expand-extension-0.3` (1/12/2026, decisione di Fabio): l'autonomia prevale su SFE/IPA. "
              "Un ufficio con sito e sezione «Amministrazione trasparente» propri, o autonomo per legge (musei e "
              "istituti del Ministero della cultura dotati di autonomia speciale, Agenzia Industrie Difesa, Guardia "
              "costiera, Vigili del fuoco, commissari straordinari con sito proprio…), è un ente a sé: torna alla "
              "classificazione normale, con l'ente collegato e la base (colonne `autonomy`, `autonomy_basis`).",
              "- `indicepa-expand-extension-0.2` (1/12/2026, decisione di Fabio): nuovo motivo di esclusione "
              "`office_of_ipa_entity` («articolazione di un ente già in IPA»), prima di ogni altro motivo, con "
              "l'ente di appartenenza (colonne `parent_*`, `office_match`). Fonte: dataset IndicePA "
              "«Unità organizzative che ricevono fatture elettroniche» (SFE: codice fiscale dell'ufficio e "
              "ente IPA di cui fa parte), più poche eccezioni riviste a mano per i CF che SFE non conosce. "
              "Gli altri criteri non cambiano.",
              "- `indicepa-expand-extension-0.1` (1/12/2026): prima versione.", "",
              "## Come rigenerare", "",
              "Da un checkout pulito del repo del codice (`" + CODE_REPO + "`) al commit indicato sopra, con le "
              "copie locali delle fonti (sha256 nella tabella «Fonti»; `DATA` = cartella che contiene `lavoro/`):", "",
              "```",
              "git checkout " + m["code"]["commit"],
              ".venv/bin/python tools/build_office_map.py --sfe $DATA/lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv "
              "--ipa $DATA/lavoro/ipa/enti-2026-11-11.csv --perimeter $DATA/lavoro/at-map/ipa-reconcile-2026-11-11/perimeter.csv "
              "--level0-entities $DATA/lavoro/pvl-level0/by_entity.csv --out OUT/office-map-2026-12-01.csv",
              ".venv/bin/python tools/indicepa_expand/export_extension.py --data-root $DATA "
              "--db $DATA/lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite "
              "--at-db $DATA/lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite "
              "--office-map OUT/office-map-2026-12-01.csv --out OUT/run",
              "sha256sum OUT/run/*", "```", "",
              "Gli sha256 attesi sono quelli della tabella «File» e di `manifest.json`: i file non contengono la data "
              "di esecuzione né percorsi locali, quindi coincidono byte per byte. La prova è registrata in "
              "`data/indicepa-expand.md` («Come riprodurre»).", ""]
    return "\n".join(lines)


def export(db: Path = DEFAULT_DB, at_db: Path | None = DEFAULT_AT_DB, out: Path = DEFAULT_OUT,
           office_map: Path | None = DEFAULT_OFFICE_MAP, data_root: Path = ROOT) -> dict:
    rows, meta = build_rows(db, at_db, office_map)
    out.mkdir(parents=True, exist_ok=True)
    red = Redactor()
    inc = [r for r in rows if r["included"]]
    exc = [r for r in rows if not r["included"]]
    write_csv(out / "extension.csv", inc, red)
    write_csv(out / "not-included.csv", exc, red)
    s = summary(rows, meta)
    body = {"run_id": RUN_ID, "method_version": METHOD_VERSION, "generated": meta["generated"],
            "summary": s, "labels": LABELS, "transparency_basis": TRANSPARENCY_BASIS, "ipa_basis": IPA_BASIS,
            "columns": COLUMNS,
            "included": [{c: red.obj(r[c]) for c in COLUMNS} for r in inc],
            "not_included": [{c: red.obj(r[c]) for c in COLUMNS} for r in exc]}
    (out / "extension.json").write_text(json.dumps(body, ensure_ascii=False, separators=(",", ":")) + "\n",
                                        encoding="utf-8")
    files = {"extension.csv": {"rows": len(inc)}, "not-included.csv": {"rows": len(exc)},
             "extension.json": {"rows": len(rows)}}
    for name, e in files.items():
        p = out / name
        e.update(sha256=sha256_file(p), bytes=p.stat().st_size)
    # ruolo e nome del file, non il percorso: il manifest non dipende da dove si trova il checkout
    inputs = [{"role": role, "file": Path(f).name, "sha256": sha256_file(Path(f))}
              for role, f in (("expand_db", db), ("at_map", at_db), ("office_map", office_map))
              if f and Path(f).exists()]
    m = {"schema": "transparency-monitor.run-manifest/0.1", "run_id": RUN_ID, "generated": meta["generated"],
         "method_version": METHOD_VERSION,
         "code": {"repo": CODE_REPO, "commit": git("rev-parse", "--short", "HEAD") or "unknown",
                  "note": "tools/indicepa_expand/export_extension.py"},
         "entities": len(rows), "files": files, "immutable": True, "license": "CC BY 4.0",
         "generation": {"command": COMMAND, "inputs": inputs,
                        "deterministic": "con gli stessi ingressi gli sha256 dei file non cambiano"},
         "summary": s,
         "sources": sources_with_sha(data_root),
         "column_provenance": {c: {"sources": src, "derivation": how} for c, (src, how) in COLUMN_PROVENANCE.items()},
         "personal_data": {"natural_persons_excluded": s["natural_persons_excluded"],
                           "redactions": red.take(),
                           "policy": "solo organizzazioni; nessuna PEC, email o nome di persona; codici fiscali "
                                     "di persone fisiche esclusi"},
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
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--data-root", default=str(ROOT), help="cartella che contiene lavoro/ (per lo sha256 delle fonti)")
    a = ap.parse_args(argv)
    m = export(Path(a.db), Path(a.at_db) if a.at_db else None, Path(a.out),
               Path(a.office_map) if a.office_map else None, Path(a.data_root))
    s = m["summary"]
    print(f"{RUN_ID}: {s['organisations']} organizzazioni, incluse {s['included']} {s['included_by_reason']}, "
          f"non incluse {s['not_included']} {s['not_included_by_reason']}")
    for name, e in m["files"].items():
        print(f"  {name}  {e['sha256']}  {e['bytes']} byte")
    return 0


if __name__ == "__main__":
    sys.exit(main())
