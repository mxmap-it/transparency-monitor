"""indicepa-expand: pagina pubblica «Enti che dovrebbero stare in IndicePA» (metodo indicepa-expand-extension-0.5.2).

Legge il run pubblicato (data/runs/<run_id>/, scritto da export_extension.py; se manca, quello in lavoro/ o lo
genera) e il run di confronto (data/runs/indicepa-expand-extension-2026-11, metodo 0.4), e scrive:
  build/public/indicepa-expand/index.html        pagina statica: testata, KPI, imbuto, esplorazione (ricerca,
                                                 faccette, grafici, elenco, scheda), cambiamenti, regole e fonti,
                                                 metodo, norme, dati e riproduzione; numeri citabili già nell'HTML
  build/public/indicepa-expand/data/page.json    righe compatte a dizionari (schema indicepa-expand.page/3)
  build/public/indicepa-expand/data/links.json   sito, sezione AT e codice AUSA per riga, nell'ordine di page.json
                                                 (caricato subito dopo il primo disegno: page.json resta sotto i
                                                 350 KB compressi della specifica)
  build/public/indicepa-expand/data/details.json evidenza per riga (caricata solo all'apertura di una scheda)
  build/public/indicepa-expand/data/<file del run> copia dei file scaricabili
Specifica: scratchpad «ipaexp05/design.md» del 1/12/2026, riassunta in METODO.md. CSS e JS sono in public_page/,
inseriti inline (nessuna libreria, nessuna CDN); la Content-Security-Policy ha l'hash dello script.

    .venv/bin/python tools/indicepa_expand/build_public_page.py [--run DIR] [--baseline DIR] [--out DIR]
Chiamato anche da tools/build_hub.py (build_public). Deterministico: stesso run, stessi byte.
"""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import html
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "indicepa_expand"))
import export_extension as ext  # noqa: E402
from pruning import rules as pruning_rules  # noqa: E402

HERE = Path(__file__).resolve().parent / "public_page"
DEFAULT_OUT = ROOT / "build" / "public" / "indicepa-expand"
DEFAULT_RUN = ROOT / "data" / "runs" / ext.RUN_ID
DEFAULT_BASELINE = ext.DEFAULT_BASELINE
REPO_URL = ext.DATA_REPO
GITHUB_DOC = f"{REPO_URL}/blob/main/data/indicepa-expand.md"
RUN_FILES = ["extension.csv", "not-included.csv", "extension.json", ext.CHANGES_FILE, ext.CORRECTIONS_FILE,
             "manifest.json", "README.md"]
DOWNLOADS = [("extension.csv", "CSV — da iscrivere in IndicePA"), ("not-included.csv", "CSV — non incluse, con il motivo"),
             (ext.CHANGES_FILE, "CSV — cambiamenti rispetto al run 0.4"),
             (ext.CORRECTIONS_FILE, f"CSV — cambiamenti rispetto al run {ext.CORRECTED_METHOD}"), ("extension.json", "JSON — tutte le righe"),
             ("manifest.json", "Manifest (sha256, regole, fonti)"), ("README.md", "README del run")]
PAGE_SCHEMA = "indicepa-expand.page/3"

CATEGORY_LABELS = {  # categoria grezza (anagrafe tributaria) -> testo leggibile
    "ENTI PUBBLICI NON ECONOMICI": "Ente pubblico non economico",
    "AMMINISTRAZIONI PUBBLICHE": "Amministrazione pubblica",
    "ENTI PUBBLICI ECONOMICI": "Ente pubblico economico",
    "SOCIETA' A RESPONSABILITA' LIMITATA": "Società a responsabilità limitata",
    "SOCIETA' PER AZIONI": "Società per azioni",
    "ALTRI ENTI ED ISTITUTI CON PERSONALITA' GIURIDICA": "Altro ente o istituto con personalità giuridica",
    "ORGANIZZAZIONI SENZA PERSONALITA', ESCLUSE LE COMUNIONI": "Organizzazione senza personalità giuridica",
    "ASSOCIAZIONI NON RICONOSCIUTE E COMITATI": "Associazione non riconosciuta o comitato",
    "ASSOCIAZIONI RICONOSCIUTE": "Associazione riconosciuta",
    "CONSORZI CON PERSONALITA' GIURIDICA": "Consorzio con personalità giuridica",
    "CONSORZI SENZA PERSONALITA' GIURIDICA": "Consorzio senza personalità giuridica",
    "FONDAZIONI": "Fondazione",
    "NATURA GIURIDICA SCONOSCIUTA": "Natura giuridica sconosciuta",
    "NON CLASSIFICATO": "Non classificato",
    "AZIENDE REGIONALI, PROVINCIALI, COMUNALI E LORO CONSORZI": "Azienda regionale, provinciale o comunale",
    "CONSORZI AI SENSI DELLA L.142/90": "Consorzio tra enti locali (L. 142/1990)",
    "ENTI OSPEDALIERI": "Ente ospedaliero",
    "COMUNE": "Comune",
    "UNIONE DI COMUNI": "Unione di comuni",
    "ISTITUTO E SCUOLA PUBBLICA DI OGNI ORDINE E GRADO": "Istituto o scuola pubblica",
    "SOCIETA' PER AZIONI,AZIENDE SPECIALI E CONSORZI DI CUI AGLI ARTT.31,113,114,115 E 116 DEL D.LGS 18 AGOSTO "
    "2000, N.267 (TESTO UNICO DELLE LEGGI SULL'ORDINAMENTO DEGLI ENTI LOCALI)":
        "S.p.A., azienda speciale o consorzio del TUEL (d.lgs. 267/2000)",
}
OUTCOMES = [("included", "Da iscrivere in IndicePA", "Incluse"),
            ("office", "Articolazione di un ente (ricondotta all'ente di appartenenza)", "Articolazioni"),
            ("excluded", "Altra non inclusa, con il motivo", "Altre non incluse")]
LEGEND = {"included": "Da iscrivere", "office": "Articolazioni", "excluded": "Altre non incluse"}
REGION_TILES = [  # (valore nel run, codice, sigla, colonna, riga): mappa a caselle 5×8
    ("Valle d'Aosta", "valle-d-aosta", "VDA", 1, 0), ("Lombardia", "lombardia", "LOM", 2, 0),
    ("Trentino-Alto Adige", "trentino-alto-adige", "TAA", 3, 0), ("Piemonte", "piemonte", "PIE", 1, 1),
    ("Emilia-Romagna", "emilia-romagna", "EMR", 2, 1), ("Veneto", "veneto", "VEN", 3, 1),
    ("Friuli-Venezia Giulia", "friuli-venezia-giulia", "FVG", 4, 1), ("Liguria", "liguria", "LIG", 1, 2),
    ("Toscana", "toscana", "TOS", 2, 2), ("Marche", "marche", "MAR", 3, 2), ("Umbria", "umbria", "UMB", 2, 3),
    ("Abruzzo", "abruzzo", "ABR", 3, 3), ("Sardegna", "sardegna", "SAR", 0, 4), ("Lazio", "lazio", "LAZ", 2, 4),
    ("Molise", "molise", "MOL", 3, 4), ("Puglia", "puglia", "PUG", 4, 4), ("Campania", "campania", "CAM", 3, 5),
    ("Basilicata", "basilicata", "BAS", 4, 5), ("Calabria", "calabria", "CAL", 4, 6), ("Sicilia", "sicilia", "SIC", 3, 7),
]
BRANCHES = [("justice", "Giustizia"), ("interior", "Interno, Polizia di Stato, Vigili del fuoco"),
            ("defence", "Difesa e Carabinieri"), ("culture", "Cultura"), ("education", "Istruzione e scuole"),
            ("transport", "Infrastrutture, trasporti, Guardia costiera"),
            ("economy", "Economia e finanze, Guardia di Finanza"), ("health", "Salute e aziende sanitarie"),
            ("agriculture", "Agricoltura"), ("labour_environment", "Lavoro e ambiente"),
            ("presidency", "Presidenza del Consiglio, Avvocatura dello Stato"),
            ("local", "Regioni, comuni, camere di commercio"), ("other", "Altri enti")]
BRANCH_BY_CODE = {"m_dg": "justice", "cds": "justice", "m_it": "interior", "XZR4RNHR": "interior", "m_d": "defence",
                  "cc": "defence", "m_bac": "culture", "m_pi": "education", "cnstc": "education", "m_inf": "transport",
                  "m_ef": "economy", "gdf": "economy", "m_sa": "health", "m_paf": "agriculture", "PCM": "presidency",
                  "avvst": "presidency", "inlavoro": "labour_environment", "m_amte": "labour_environment",
                  "m_lps": "labour_environment"}
BRANCH_PREFIXES = [("istsc_", "education"), ("r_", "local"), ("c_", "local"), ("cciaa", "local")]
BRANCH_BY_RULE = {"school_ipa_history": "education", "school_mim_website": "education", "school_mim_name": "education",
                  "school_type_only": "education", "school_annexed_to_boarding": "education",
                  "school_office_mim": "education", "school_regional_office": "education",
                  "student_aid_merged": "education", "legal_person_by_law": "interior",
                  "municipality_merged": "local", "municipality_other_cf": "local", "local_body_suppressed": "local",
                  "chamber_of_commerce_merged": "local", "health_reform": "health", "port_authority_merged": "transport"}
FAMILIES = {"base": "Criterio di base (0.4)", "reconcile": "Riconciliazione con IndicePA", "interior": "Interno", "defence": "Difesa", "justice_other":
            "Giustizia e uffici statali", "schools": "Scuole e MIM", "ceased": "Enti cessati", "non_pa": "Enti non PA"}
SOURCE_SHORT = {"anac_l190": "ANAC L.190", "ausa": "AUSA", "ipa_enti": "IndicePA", "ipa_sfe": "IndicePA SFE",
                "mef_2023": "MEF 2023", "site_crawl": "crawl", "expand_db": "indicepa-expand", "at_map": "mappa AT",
                "office_overrides": "eccezioni", "office_map": "mappa uffici", "office_rules": "regole",
                "entity_status": "regole", "dpcm_57_2024": "DPCM 57/2024 art. 24", "ipa_ou": "IndicePA UO (ministeri)",
                "ipa_ou_20261201": "IndicePA UO 1/12", "ipa_enti_20261201": "IndicePA 1/12",
                "ipa_ou_interior": "IndicePA UO Interno", "ipa_pec_history": "IndicePA storico PEC",
                "ipa_domicile_history": "IndicePA domicili cessati", "ipa_aoo_ceased": "IndicePA AOO cessate",
                "ipa_categories": "IndicePA categorie", "mim_school_registry": "MIM anagrafi",
                "anac_cig_2024_2025": "ANAC CIG 2024-25", "base_run": "run 0.4",
                "dlgs_300_1999_art75": "d.lgs. 300/1999 art. 75", "l_222_1985_art55": "L. 222/1985 art. 55",
                "l_222_1985_art56": "L. 222/1985 art. 56", "dpr_244_2010": "d.P.R. 244/2010",
                "istat_s13_2026_text": "ISTAT S13 2026"}
CHECK_LABELS = {"confirmed": "controllo pubblico confermato sul sito", "signals": "solo segnali deboli (d.lgs. 33, L. 190)",
                "no_signals": "nessun segnale sul sito", "error": "sito non raggiungibile, anche da connessione domestica"}
CURL = {"6": "nome a dominio non risolto", "7": "connessione rifiutata", "28": "tempo scaduto", "35": "errore TLS",
        "52": "risposta vuota", "60": "certificato non valido", "92": "errore HTTP/2", "97": "errore del proxy"}

LEGAL = [  # (riferimento, che cosa dice, fonte)
    ("d.lgs. 33/2013, art. 2-bis c.1", "obblighi di trasparenza pieni per le PA dell'art. 1 c.2 d.lgs. 165/2001",
     "diagnosi/indicepa-expand/OBLIGATION-CLASS-2026-11.md §1"),
    ("d.lgs. 33/2013, art. 2-bis c.2 lett. a", "enti pubblici economici e ordini professionali: obblighi «in quanto "
     "compatibili»", "OBLIGATION-CLASS-2026-11.md §1; testo vigente congelato (Normattiva, 1/12/2026)"),
    ("d.lgs. 33/2013, art. 2-bis c.2 lett. b", "società in controllo pubblico, escluse le quotate", "testo vigente "
     "congelato (Normattiva, 1/12/2026)"),
    ("d.lgs. 33/2013, art. 2-bis c.2 lett. c", "associazioni, fondazioni ed enti privati con bilancio oltre 500.000 euro "
     "finanziati in maggioranza da PA e con organi designati da PA", "testo vigente congelato (Normattiva, 1/12/2026)"),
    ("d.lgs. 33/2013, art. 2-bis c.3", "società solo partecipate: obblighi limitati all'attività di pubblico interesse",
     "OBLIGATION-CLASS-2026-11.md §1"),
    ("d.lgs. 82/2005 (CAD), art. 6-ter e art. 2 c.2", "l'IPA censisce (a) le PA dell'art. 1 c.2 d.lgs. 165/2001; (b) i "
     "gestori di pubblici servizi; (c) le società a controllo pubblico escluse le quotate", "testo vigente congelato "
     "(Normattiva, 1/12/2026)"),
    ("d.lgs. 175/2016 (TUSP), art. 2 c.1 lett. b, m, p", "controllo, società a controllo pubblico, società quotate "
     "(anche per strumenti finanziari diversi dalle azioni emessi al 31/12/2015)", "testo vigente congelato (Normattiva)"),
    ("d.lgs. 165/2001, art. 1 c.2", "definizione delle amministrazioni pubbliche", "OBLIGATION-CLASS-2026-11.md §1"),
    ("L. 190/2012, art. 1 c.32", "obbligo delle stazioni appaltanti di pubblicare i dati dei contratti: è il titolo per "
     "cui le organizzazioni sono nel registro ANAC", "OBLIGATION-CLASS-2026-11.md §1"),
    ("L. 121/1981, art. 31 (d.P.R. 208/2001)", "questure, reparti e uffici della Polizia di Stato sono articolazioni "
     "dell'amministrazione della pubblica sicurezza", "testo congelato (Normattiva, 1/12/2026)"),
    ("d.lgs. 139/2006, art. 1", "il Corpo nazionale dei vigili del fuoco è incardinato nel Ministero dell'interno",
     "testo congelato (Normattiva, 1/12/2026)"),
    ("d.lgs. 219/2016 e DM MISE 16/2/2018", "accorpamento delle camere di commercio (allegati A e B)",
     "GU SG n. 57 del 9/3/2018, congelata"),
    ("d.lgs. 169/2016", "le autorità portuali diventano autorità di sistema portuale (allegato A)",
     "GU SG n. 203 del 31/8/2016, congelata"),
    ("DM 294/2016; DL 109/2018 art. 12; DL 24/2022 art. 2", "autorità di bacino distrettuali; ANSF → ANSFISA; Unità per "
     "la campagna vaccinale → Ministero della salute", "GU e Normattiva, congelati"),
    ("L. 196/2009 art. 1 c.3; DM 55/2013 art. 3", "elenco ISTAT delle amministrazioni pubbliche (S13); uffici di "
     "fatturazione elettronica in IPA", "ISTAT, elenco S13 2026 (GU 30/9/2026), e Normattiva, congelati"),
    ("DPCM 57/2024, art. 24", "uffici del Ministero della cultura dotati di autonomia speciale (musei, archivi, "
     "biblioteche, istituti centrali)", "testo congelato (Normattiva, 1/12/2026)"),
]
TO_VERIFY = [
    "la base normativa dell'iscrizione in IPA degli enti pubblici economici;",
    "le leggi regionali dei riordini sanitari (Lombardia, Veneto, FVG, Sardegna, Piemonte, Lazio, Liguria 2026, Marche, "
    "Calabria) e degli accorpamenti degli enti per il diritto allo studio: citate con gli estremi, testo non congelato "
    "(livello «candidato»);",
    "i decreti istitutivi delle camere di commercio del Gran Sasso, del Molise e della Maremma e Tirreno (Teramo, "
    "Isernia, Grosseto);",
    "il testo della L. 190/2014 art. 1 c.381 (INEA → CREA), non scaricabile per intero da Normattiva;",
    "le scuole riconosciute solo dal nome (regola `school_type_only`) e i successori segnalati come incerti;",
    "le reti degli uffici scolastici del MIM: un ente autonomo per USR, come per i corpi, è da decidere (oggi alcuni "
    "uffici provinciali con la sezione AT sul sito regionale restano autonomi per le eccezioni del 1/12, altri sono "
    "articolazioni dell'ufficio regionale);",
    "le confluenze dei predecessori nei musei autonomi del MiC (ex Soprintendenza speciale GNAM, Museo Pigorini, Museo "
    "d'arte orientale): senza il decreto di confluenza congelato restano al Ministero della cultura;",
    "la validazione giuridica complessiva della classificazione (R2.5).",
]


def category_label(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw:
        return "Non indicata"
    if raw in CATEGORY_LABELS:
        return CATEGORY_LABELS[raw]
    s = raw.lower().replace("amministarzione", "amministrazione")
    s = re.sub(r"([a-z])a'", r"\1à", s)
    s = re.sub(r"([a-z])e'", r"\1è", s)
    return s[:1].upper() + s[1:]


def slug(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", html.unescape(s or "").lower().replace("'", "-")).strip("-")
    return s or "nd"


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""))


def n_it(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def signed(n: int) -> str:
    return ("+" if n > 0 else "−" if n < 0 else "±") + n_it(abs(n))


def read_rows(d: Path) -> list[dict]:
    out = []
    for name in ("extension.csv", "not-included.csv"):
        with open(d / name, encoding="utf-8", newline="") as f:
            out += list(csv.DictReader(f))
    return sorted(out, key=lambda r: r["cf"])


class Dict:
    """Dizionario per prima apparizione: valore → indice."""

    def __init__(self):
        self.items: list = []
        self.idx: dict = {}

    def add(self, key, item=None) -> int:
        if key in (None, ""):
            return -1
        if key not in self.idx:
            self.idx[key] = len(self.items)
            self.items.append(key if item is None else item)
        return self.idx[key]


# --- page.json ------------------------------------------------------------------------------------------------

def build_page_data(m: dict, body: dict, rows: list[dict], base: dict[str, dict], base_m: dict | None) -> tuple[dict, dict]:
    reasons = {r["code"]: dict(r, current=True) for r in body["reasons"]}
    for b in base.values():   # motivi che esistono solo nel run di confronto
        reasons.setdefault(b["reason"], {"code": b["reason"], "outcome": "included" if b["included"] == "true" else
                                         "excluded", "precedence": 99, "label": b["reason"], "explanation": "",
                                         "transparency_basis": "", "current": False})
    reason_list = sorted(reasons.values(), key=lambda r: (not r["current"], r["precedence"], r["code"]))
    reason_idx = {r["code"]: i for i, r in enumerate(reason_list)}
    src_list = []
    for s in m["sources"]:
        src_list.append({"id": s["id"], "name": s["name"], "short": SOURCE_SHORT.get(s["id"], s["id"]),
                         "url": s.get("url", ""), "downloaded": s.get("downloaded", ""), "sha256": s.get("sha256", "")})
    src_idx = {s["id"]: i for i, s in enumerate(src_list)}
    rule_list = []
    for r in m["rules"]:
        rule_list.append({"id": r["id"], "label": r["label"], "text": r["text"], "family": r["family"],
                          "rows": r["rows"], "decision": r["decision"], "proposal": r.get("proposal", ""),
                          "verdict": r.get("verdict", ""), "sources": [src_idx[s["id"]] for s in r["sources"]
                                                                       if s["id"] in src_idx]})
    rule_idx = {r["id"]: i for i, r in enumerate(rule_list)}
    conf = [{"code": k, "label": v} for k, v in ext.LABELS["confidence"].items()]
    conf_idx = {c["code"]: i for i, c in enumerate(conf)}
    tiles = {t[0]: t for t in REGION_TILES}
    unknown = {r["region"] for r in rows if r["region"] and r["region"] not in tiles}
    if unknown:
        raise ValueError(f"regioni senza casella nella mappa: {sorted(unknown)}")
    region_list = [{"code": t[1], "label": t[0], "tile": t[2], "x": t[3], "y": t[4]} for t in REGION_TILES]
    region_idx = {t[0]: i for i, t in enumerate(REGION_TILES)}
    prov_region = defaultdict(Counter)
    for r in rows:
        if r["province"] and r["region"]:
            prov_region[r["province"]][region_idx[r["region"]]] += 1
    provinces = Dict()
    cats, legal, mefctl, autobasis, ipab, muni = Dict(), Dict(), Dict(), Dict(), Dict(), Dict()
    wconf, wcheck = Dict(), Dict()
    flags_d = [{"code": k, "label": v} for k, v in ext.LABELS["flags"].items()]
    flag_idx = {f["code"]: i for i, f in enumerate(flags_d)}
    relation = [{"code": k, "label": v} for k, v in ext.LABELS["parent_relation"].items()]
    rel_idx = {x["code"]: i for i, x in enumerate(relation)}
    office_match = [{"code": k, "label": v} for k, v in ext.LABELS["office_match"].items()]
    om_idx = {x["code"]: i for i, x in enumerate(office_match)}
    autonomy = [{"code": k, "label": v} for k, v in ext.LABELS["autonomy"].items()]
    au_idx = {x["code"]: i for i, x in enumerate(autonomy)}
    at_src = [{"code": k, "label": v} for k, v in ext.LABELS["at_source"].items()]
    at_idx = {x["code"]: i for i, x in enumerate(at_src)}
    control = [{"code": k, "label": v} for k, v in CHECK_LABELS.items()]
    ctrl_idx = {x["code"]: i for i, x in enumerate(control)}
    # enti di riferimento: nodo per CF; «up» = ente di riferimento della riga dell'ente stesso (ente autonomo)
    by_cf = {r["cf"]: i for i, r in enumerate(rows)}
    parents = Dict()
    for r in rows:
        if r["parent_cf"]:
            parents.add(r["parent_cf"], {"cf": r["parent_cf"], "ipa": r["parent_ipa_code"], "name": r["parent_name"]})
    for p in parents.items:
        row = by_cf.get(p["cf"], -1)
        p["row"] = row
        up_cf = rows[row]["parent_cf"] if row >= 0 else ""
        p["up"] = parents.idx.get(up_cf, -1) if up_cf and up_cf != p["cf"] else -1
    # ramo: codice IPA, prefisso, eredità dall'ente sopra, regola delle righe collegate, altro
    rule_votes = defaultdict(Counter)
    for r in rows:
        if r["parent_cf"]:
            rule_votes[parents.idx[r["parent_cf"]]][BRANCH_BY_RULE.get(r["rule_id"], "")] += 1

    def branch_of(i: int, depth: int = 0) -> str:
        p = parents.items[i]
        if p["ipa"] in BRANCH_BY_CODE:
            return BRANCH_BY_CODE[p["ipa"]]
        for pre, b in BRANCH_PREFIXES:
            if p["ipa"].startswith(pre):
                return b
        if p["up"] >= 0 and depth < 6:
            return branch_of(p["up"], depth + 1)
        votes = [(n, b) for b, n in rule_votes[i].items() if b]
        return max(votes)[1] if votes else "other"

    roots = defaultdict(list)
    kids = defaultdict(list)
    for i, p in enumerate(parents.items):
        p["branch"] = branch_of(i)
        if p["up"] >= 0:
            kids[p["up"]].append(i)
        else:
            roots[p["branch"]].append(i)
    note_counts = defaultdict(Counter)
    for r in rows:
        if r["parent_cf"]:
            k = ("SFE" if r["rule_id"] == "office_ipa_sfe" else "eccezioni" if r["rule_id"].startswith("office_")
                 else "regole")
            note_counts[parents.idx[r["parent_cf"]]][k] += 1
    for i, p in enumerate(parents.items):
        p["kids"] = sorted(kids.get(i, []))
        nc = note_counts[i]
        p["note"] = " · ".join(f"{k} {n_it(nc[k])}" for k in ("SFE", "regole", "eccezioni") if nc.get(k)) if len(nc) > 1 \
            else ""
    # sito, sezione AT e codice AUSA stanno in links.json (stesso ordine delle righe), caricato dopo il primo disegno
    cols = ["cf", "name", "alias", "reason", "other", "rule", "conf", "cat", "region", "prov", "mun", "legal", "liq",
            "share", "mefctl", "ctrl", "hasweb", "webconf", "webchk", "atsrc", "atconf", "parent", "rel",
            "match", "auto", "autobasis", "ipabasis", "flags", "prev"]
    aliases = _aliases()
    out_rows, details, links = [], {}, []
    for r in rows:
        cat = cats.add(r["category_source"] or "", {"code": slug(category_label(r["category_source"])),
                                                    "raw": r["category_source"], "label": category_label(r["category_source"])})
        if cat < 0:
            cat = cats.add("__none__", {"code": "non-indicata", "raw": "", "label": "Non indicata"})
        reg = region_idx.get(r["region"], -1)
        prov = -1
        if r["province"]:
            pr = prov_region.get(r["province"])
            prov = provinces.add(r["province"], {"code": slug(r["province"]), "label": r["province"],
                                                 "region": pr.most_common(1)[0][0] if pr else -1})
        share = r["mef_public_share"] or None      # testo come in extension.csv (es. «100.0»)
        chk = r["website_check"]
        wc = -1
        if chk:
            m_ = re.match(r"error curl_rc(\d+)", chk)
            wl = {"match_cf": "codice fiscale trovato nel sito", "match_name": "denominazione trovata nel sito",
                  "no_match": "sito raggiunto, nessuna corrispondenza"}.get(chk) or (
                f"sito non raggiungibile ({CURL.get(m_.group(1), 'errore di rete')}, codice curl {m_.group(1)})"
                if m_ else chk)
            wc = wcheck.add(chk, {"code": chk, "label": wl})
        b = base.get(r["cf"])
        prev = -2 if b is None else (-1 if b["reason"] == r["reason"] else reason_idx[b["reason"]])
        out_rows.append([
            r["cf"], r["name"], aliases.get(r["cf"], ""), reason_idx[r["reason"]],
            [reason_idx[x] for x in r["other_reasons"].split(";") if x], rule_idx[r["rule_id"]],
            conf_idx.get(r["confidence"], conf_idx["unknown"]), cat, reg, prov, muni.add(r["municipality"]),
            legal.add(r["legal_status"]), 1 if r["in_liquidation"] == "true" else 0, share,
            mefctl.add(r["mef_control_type"]), ctrl_idx.get(r["control_check"], -1), 1 if r["website"] else 0,
            wconf.add(r["website_confidence"]), wc, at_idx.get(r["at_section_source"], -1),
            conf_idx.get(r["at_section_confidence"], -1),
            parents.idx.get(r["parent_cf"], -1) if r["parent_cf"] else -1, rel_idx.get(r["parent_relation"], -1),
            om_idx.get(r["office_match"], -1), au_idx.get(r["autonomy"], -1), autobasis.add(r["autonomy_basis"]),
            ipab.add(r["ipa_basis"]), [flag_idx[f] for f in r["flags"].split(";") if f], prev])
        links.append([r["website"], _rel_url(r["website"], r["at_section_url"]), r["ausa_code"]])
        if r["rule_evidence"]:
            details[r["cf"]] = r["rule_evidence"]
    branch_roots = {b: sorted(v) for b, v in sorted(roots.items())}
    page = {
        "schema": PAGE_SCHEMA,
        "run": {"run_id": m["run_id"], "method_version": m["method_version"], "generated": m["generated"],
                "status": m.get("status", "published"), "license": m["license"], "legal_note": m["legal_note"],
                "files": {k: v for k, v in m["files"].items()}, "csv_columns": body["columns"]},
        "baseline": {"run_id": base_m["run_id"] if base_m else "", "method_version": base_m["method_version"] if base_m
                     else "", "generated": base_m["generated"] if base_m else "",
                     "same_as_run": bool(base_m) and base_m["run_id"] == m["run_id"]},
        "links": {"repo": REPO_URL, "doc": GITHUB_DOC},
        "dims": {
            "outcome": [{"code": c, "label": lab, "short": sh, "legend": LEGEND[c]} for c, lab, sh in OUTCOMES],
            "reason": reason_list, "rule": rule_list, "source": src_list, "confidence": conf,
            "family": [{"code": k, "label": v} for k, v in FAMILIES.items()],
            "category": cats.items, "region": region_list, "province": provinces.items, "municipality": muni.items,
            "parent": parents.items, "branch": [{"code": c, "label": lab} for c, lab in BRANCHES],
            "branch_roots": branch_roots, "flag": flags_d, "relation": relation, "office_match": office_match,
            "autonomy": autonomy, "at_source": at_src, "control_check": control, "legal_status": legal.items,
            "mef_control_type": mefctl.items, "website_confidence": wconf.items, "website_check": wcheck.items,
            "autonomy_basis": autobasis.items, "ipa_basis": ipab.items},
        "provenance": m["column_provenance"],
        "columns": cols, "rows": out_rows}
    return page, details, {"schema": PAGE_SCHEMA, "columns": ["web", "at", "ausa"],
                           "note": "at che inizia con «~» = stesso schema e host di web", "rows": links}


def _rel_url(web: str, at: str) -> str:
    """Sezione AT accorciata: «~/percorso» se ha lo stesso schema e host del sito (la pagina la ricompone)."""
    m = re.match(r"^(https?://[^/?#]+)", web or "")
    if at and m and at.startswith(m.group(1)) and at[len(m.group(1)):len(m.group(1)) + 1] in ("/", "?", "#", ""):
        return "~" + at[len(m.group(1)):]
    return at or ""


def _aliases() -> dict[str, str]:
    """Nome leggibile delle articolazioni senza denominazione utile (office_rules.csv, colonna office_name)."""
    p = ROOT / "visibilita_pa" / "registry" / "office_rules.csv"
    out = {}
    if p.exists():
        with open(p, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                out[r["office_cf"]] = r["office_name"]
    return out


# --- HTML statico --------------------------------------------------------------------------------------------------

def outcome_counts(rows: list[dict]) -> Counter:
    return Counter(ext.REASON_OUTCOME.get(r["reason"], "included" if r["included"] == "true" else "excluded")
                   for r in rows)


def orgs(n: int) -> str:
    """«1 organizzazione», «2 organizzazioni» (numero con il punto delle migliaia)."""
    return f"{n_it(n)} organizzazion{'e' if n == 1 else 'i'}"


def not_org_note(s: dict) -> str:
    """Righe che non sono organizzazioni (0.5.2): elencate tra le non incluse, fuori dal conteggio."""
    no = s.get("not_organisations", {})
    n = sum(no.values())
    if not n:
        return "nessuna persona fisica o impresa individuale"
    parts = [f"{n_it(v)} {lab}" for k, v in no.items() if v
             for lab in [{"natural_person": "persone fisiche" if v != 1 else "persona fisica",
                          "individual_enterprise": "imprese individuali" if v != 1 else "impresa individuale"}[k]]]
    return f"in più {', '.join(parts)}, tra le non incluse"


def kpis(s: dict, oc: Counter, boc: Counter | None, m: dict, coc: Counter | None = None) -> str:
    n_par = len({r for r in s.get("offices_by_parent", {})})

    def d(k):
        out = f"{signed(oc[k] - boc[k])} rispetto al run 0.4" if boc else ""
        if coc and oc[k] != coc[k]:
            out += f" · {signed(oc[k] - coc[k])} rispetto al run {ext.CORRECTED_METHOD}"
        return f"<div class='d'>{out}</div>" if out else ""
    return f"""<div class="kpis">
<a class="kpi" href="#explore" data-apply=""><div class="l">organizzazioni fuori IndicePA</div><div class="v">{n_it(s['organisations'])}</div><div class="d">{not_org_note(s)}</div></a>
<a class="kpi hero" href="#explore" data-apply="outcome=included"><div class="l"><span class="sw" style="background:var(--s-included)"></span>da iscrivere in IndicePA</div><div class="v">{n_it(oc['included'])}</div>{d('included')}</a>
<a class="kpi" href="#explore" data-apply="outcome=office"><div class="l"><span class="sw" style="background:var(--s-office)"></span>articolazioni ricondotte a un ente</div><div class="v">{n_it(oc['office'])}</div><div class="d">di {n_it(n_par)} enti</div>{d('office')}</a>
<a class="kpi" href="#explore" data-apply="outcome=excluded"><div class="l"><span class="sw" style="background:var(--s-excluded)"></span>altre non incluse</div><div class="v">{n_it(oc['excluded'])}</div>{d('excluded')}</a>
<a class="kpi" href="#explore" data-apply="outcome=included&amp;at=at_map"><div class="l">incluse con sezione AT trovata</div><div class="v">{n_it(s['included_with_at_section'])}</div><div class="d">dai link della PVL</div></a>
</div>"""


def funnel(rows: list[dict], reasons: list[dict]) -> str:
    """Imbuto come elenco ordinato di link (ruolo di link e di voce di elenco entrambi conservati)."""
    total = len(rows)
    by = Counter(r["reason"] for r in rows)
    lab = {r["code"]: r["label"] for r in reasons}
    steps = [r for r in reasons if r["precedence"] <= 5]

    def li(cls, apply, label, num, bars, title=""):
        t = f" title='{title}'" if title else ""
        return (f"<li class='{cls}'><a href='#explore' data-apply='{apply}'{t}><span class='lab'>{label}</span>"
                f"<span class='num'>{num}</span><span class='track' aria-hidden='true'>{bars}</span></a></li>")
    out = ["<ol class='funnel'>",
           li("step total", "", "Fuori IndicePA", n_it(total), "<span class='ctx' style='width:100%'></span>")]
    left = total
    for r in steps:
        n = by.get(r["code"], 0)
        if not n:
            continue
        rest = left - n
        var = "--s-office" if r["outcome"] == "office" else "--s-excluded"
        out.append(li("step", f"reason={r['code']}", f"− {esc(r['label'])}", f"−{n_it(n)}",
                      f"<span class='ctx' style='width:{rest / total * 100:.3f}%'></span>"
                      f"<span style='width:{n / total * 100:.3f}%;background:var({var})'></span>",
                      f"{n / total * 100:.1f}% del totale"))
        left = rest
    inc = sum(n for k, n in by.items() if ext.REASON_OUTCOME[k] == "included")
    exc = left - inc
    inc_codes = [r["code"] for r in reasons if r["outcome"] == "included"]
    exc_codes = [r["code"] for r in reasons if r["outcome"] == "excluded" and r["precedence"] > 5]
    out.append(li("step total", "reason=" + ",".join(inc_codes + exc_codes), "= Da classificare", n_it(left),
                  f"<span class='ctx' style='width:{left / total * 100:.3f}%'></span>"))
    out.append(li("step result", "outcome=included", "Da iscrivere in IndicePA", n_it(inc),
                  f"<span style='width:{inc / total * 100:.3f}%;background:var(--s-included)'></span>"))
    out.append("<li class='sub'>" + " · ".join(f"{esc(lab[c])} {n_it(by.get(c, 0))}" for c in inc_codes if by.get(c))
               + "</li>")
    out.append(li("step result", "reason=" + ",".join(exc_codes), "Non incluse dopo la classificazione", n_it(exc),
                  f"<span style='width:{exc / total * 100:.3f}%;background:var(--s-excluded)'></span>"))
    out.append("<li class='sub'>" + " · ".join(f"{esc(lab[c])} {n_it(by.get(c, 0))}" for c in exc_codes if by.get(c))
               + "</li></ol>")
    return "\n".join(out)


def twin_wrap(table: str, label: str) -> str:
    """Tabella che può scorrere in orizzontale: raggiungibile da tastiera, con un nome."""
    return f"<div class='twin' tabindex='0' role='region' aria-label='{esc(label)}'>{table}</div>"


def dumbbell(oc: Counter, boc: Counter, m: dict) -> str:
    """Prima e dopo per esito: punto colorato = questo run, con il valore e la differenza; punto grigio = run 0.4,
    con il suo valore. Etichette sopra (questo run) e sotto (run 0.4) la linea, tenute dentro il riquadro."""
    w, x0, x1, top, step = 760, 200, 720, 44, 52
    h = top + step * len(OUTCOMES) - 6
    mx = max(max(oc.values()), max(boc.values()), 1)
    sc = lambda v: x0 + (x1 - x0) * v / mx  # noqa: E731

    def anchor(x):  # etichetta dentro il riquadro: inizio, centro o fine secondo la posizione
        return ("start", x - 6) if x < x0 + 60 else ("end", x + 6) if x > w - 90 else ("middle", x)
    svg = [f"<svg class='dumbbell' viewBox='0 0 {w} {h}' role='img' aria-labelledby='db-t db-d'>"
           f"<title id='db-t'>Organizzazioni per esito, run 0.4 e questo run</title><desc id='db-d'>"
           + "; ".join(f"{lab.split(' (')[0]}: {n_it(oc[c])} in questo run, {n_it(boc[c])} nel run 0.4"
                       for c, lab, _ in OUTCOMES) + "</desc>",
           f"<g class='lg'><circle cx='{x0 + 6}' cy='12' r='6' class='now'/><text x='{x0 + 18}' y='16'>questo run "
           f"({esc(m['method_version'].rsplit('-', 1)[-1])}): valore e differenza</text>"
           f"<circle cx='{x0 + 300}' cy='12' r='6' class='old'/><text x='{x0 + 312}' y='16'>run 0.4</text></g>"]
    for k, (code, lab, _) in enumerate(OUTCOMES):
        y = top + k * step
        a, b = boc[code], oc[code]
        var = {"included": "--s-included", "office": "--s-office", "excluded": "--s-excluded"}[code]
        svg.append(f"<text x='0' y='{y + 5}' class='rl'>{esc(lab.split(' (')[0])}</text>")
        svg.append(f"<line x1='{sc(a):.1f}' x2='{sc(b):.1f}' y1='{y}' y2='{y}' class='link'/>")
        svg.append(f"<circle cx='{sc(a):.1f}' cy='{y}' r='6' class='old'/>")
        svg.append(f"<circle cx='{sc(b):.1f}' cy='{y}' r='7' fill='var({var})' class='now'/>")
        an, xb = anchor(sc(b))
        svg.append(f"<text x='{xb:.1f}' y='{y - 12}' text-anchor='{an}' class='v'>{n_it(b)} ({signed(b - a)})</text>")
        an, xa = anchor(sc(a))
        svg.append(f"<text x='{xa:.1f}' y='{y + 22}' text-anchor='{an}' class='mut'>run 0.4: {n_it(a)}</text>")
    svg.append("</svg>")
    return "".join(svg)


def changes_section(m: dict, rows: list[dict], base_rows: dict, oc: Counter, boc: Counter | None,
                    page: dict, coc: Counter | None = None) -> str:
    if not boc:
        return "<p>Questo è il run di riferimento: nessun confronto.</p>"
    ch = m["changes"]
    rlab = {r["id"]: r for r in m["rules"]}
    reason_lab = {r["code"]: r["label"] for r in page["dims"]["reason"]}
    reason_out = {r["code"]: r["outcome"] for r in page["dims"]["reason"]}
    twin = ("<table class='plain'><caption>Prima e dopo, per esito</caption><thead><tr><th scope='col'>esito</th>"
            "<th class='num' scope='col'>run 0.4</th><th class='num' scope='col'>questo run</th><th class='num' "
            "scope='col'>differenza</th></tr></thead><tbody>" + "".join(
                f"<tr><th scope='row'>{esc(lab)}</th><td class='num'>{n_it(boc[c])}</td><td class='num'>{n_it(oc[c])}</td>"
                f"<td class='num'>{signed(oc[c] - boc[c])}</td></tr>" for c, lab, _ in OUTCOMES) + "</tbody></table>")
    # spostamenti per regola
    pairs = defaultdict(Counter)
    for r in rows:
        b = base_rows.get(r["cf"])
        if b and (b["reason"] != r["reason"] or b["included"] != r["included"]):
            pairs[r["rule_id"]][(b["reason"], r["reason"])] += 1
    order = sorted(pairs, key=lambda k: (-sum(pairs[k].values()), k))
    items = []
    for rid in order:
        rr = rlab.get(rid, {"label": rid, "text": "", "sources": []})
        n = sum(pairs[rid].values())
        mx2 = max(pairs[rid].values())
        lis = "".join(
            f"<li><span>{esc(reason_lab.get(a, a))} → <b>{esc(reason_lab.get(b, b))}</b></span><span class='num'>{n_it(c)}</span>"
            f"<span class='bar' style='width:{c / mx2 * 100:.2f}%;background:var(--s-{reason_out.get(b, 'excluded')})'></span></li>"
            for (a, b), c in sorted(pairs[rid].items(), key=lambda kv: (-kv[1], kv[0])))
        see = "Vedi l'organizzazione" if n == 1 else f"Vedi le {n_it(n)} organizzazioni"
        items.append(f"<li><b>{esc(rr['label'])}</b> <span class='code'>{esc(rid)}</span> · {orgs(n)}"
                     f" · <a class='small' href='#rule-{esc(rid)}'>regola e fonti</a>"
                     f"<ul class='pairs'>{lis}</ul><a href='#explore' class='btn small' data-apply='changed=yes&amp;rule={esc(rid)}'>"
                     f"{see}</a></li>")
    # uscite dalle incluse, per ramo dell'ente di riferimento (il link applica «uscite dalle incluse» e il ramo)
    pmap = {p["cf"]: p for p in page["dims"]["parent"]}
    br, no_parent = Counter(), 0
    for r in rows:
        b = base_rows.get(r["cf"])
        if b and b["included"] == "true" and r["included"] == "false":
            if r["parent_cf"] in pmap:
                br[pmap[r["parent_cf"]]["branch"]] += 1
            else:
                no_parent += 1
    blab = dict(BRANCHES)
    branch_rows = "".join(f"<li><a href='#explore' data-apply='changed=out&amp;branch={b}'>{esc(blab[b])}</a> "
                          f"<span class='num'>{n_it(n)}</span></li>" for b, n in br.most_common())
    if no_parent:
        branch_rows += (f"<li>senza ente di riferimento (cessate, quotate, di diritto privato…) "
                        f"<span class='num'>{n_it(no_parent)}</span></li>")
    fx = m.get("corrections")
    corr = ""
    if fx:
        corr = f"""<h3 id="corrections">Cosa cambia rispetto al run {esc(ext.CORRECTED_METHOD)} ({esc(m['corrects_run_id'])})</h3>
<p>Questo run sostituisce il run {esc(ext.CORRECTED_METHOD)}, che resta pubblicato e immutabile.
{orgs(fx['changed_rows'])} cambiano motivo o ente di riferimento; {orgs(fx['included_to_not_included'])}
esc{'e' if fx['included_to_not_included'] == 1 else 'ono'} dalle incluse e {orgs(fx['not_included_to_included'])}
entr{'a' if fx['not_included_to_included'] == 1 else 'ano'}. Le ragioni: un solo ente autonomo per ufficio scolastico
regionale, con gli ambiti territoriali come sue articolazioni; Fondo edifici di culto e Fondo di assistenza per il
personale della Polizia di Stato enti autonomi per legge; nessuna riga tolta o mascherata (persone fisiche e imprese
individuali tra le non incluse, con il loro motivo). Elenco per CF, con l'ente di riferimento prima e dopo:
<a href="data/{esc(ext.CORRECTIONS_FILE)}" download>{esc(ext.CORRECTIONS_FILE)}</a> (sha256
<span class="sha">{esc(m['files'][ext.CORRECTIONS_FILE]['sha256'])}</span>).</p>"""
    return f"""<p>Dal run {esc(m['baseline_run_id'])} (metodo 0.4, pubblicato e congelato il 1/12/2026) a questo run
(metodo {esc(m['method_version'])}): <b>{orgs(ch['changed_reason'])}</b> hanno cambiato motivo,
<b>{n_it(ch['changed_outcome'])}</b> hanno cambiato esito (da incluse a non incluse {n_it(ch['included_to_not_included'])},
da non incluse a incluse {n_it(ch['not_included_to_included'])}). CF nuovi: {n_it(ch['new'])}; non più presenti:
{n_it(ch['removed'])}.</p>
<figure class="chart"><header><h3>Prima e dopo, per esito</h3></header>{dumbbell(oc, boc, m)}
<div class="db-table">{twin_wrap(twin, 'Prima e dopo, per esito (tabella)')}</div>
<details class="db-details"><summary class="small">Tabella</summary>{twin_wrap(twin, 'Prima e dopo, per esito (tabella)')}</details></figure>
{corr}
<h3 style="margin-top:18px">Spostamenti per regola</h3>
<ul class="moves">{''.join(items)}</ul>
<h3>Uscite dalle incluse, per ramo dell'ente di riferimento</h3>
<ul class="small">{branch_rows or '<li>nessuna</li>'}</ul>
<p class="small">Elenco per CF: <a href="data/{esc(ext.CHANGES_FILE)}" download>{esc(ext.CHANGES_FILE)}</a> (sha256
<span class="sha">{esc(m['files'][ext.CHANGES_FILE]['sha256'])}</span>). Il run 0.4 resta pubblicato e immutabile:
<a href="{REPO_URL}/tree/main/data/runs/{esc(m['baseline_run_id'])}">data/runs/{esc(m['baseline_run_id'])}</a>.</p>"""


def rules_section(m: dict) -> str:
    rows = []
    for r in m["rules"]:
        srcs = "".join(
            f"<li><a href='#src-{esc(x['id'])}'>{esc(SOURCE_SHORT.get(x['id'], x['name'][:60]))}</a>"
            f" <span class='small muted'>{esc((x.get('downloaded') or '')[:10])}</span>"
            f"{' <span class=sha title=' + chr(39) + esc(x['sha256']) + chr(39) + '>' + esc(x['sha256'][:12]) + '…</span>' if x.get('sha256') else ''}"
            f"</li>" for x in r["sources"])
        dec = (f"<a href='{REPO_URL}/blob/main/{esc(r['decision'])}'>{esc(r['decision'].split('/')[-1])}</a>"
               if r.get("decision") else "—")
        verdict = f"<div class='small muted'>proposta {esc(r['proposal'])}, verifica: {esc(r['verdict'])}</div>" \
            if r.get("proposal") else ""
        rows.append(f"<tr id='rule-{esc(r['id'])}'><td data-l='regola'><b>{esc(r['label'])}</b><div class='code'>{esc(r['id'])}</div>"
                    f"<div class='small muted'>{esc(FAMILIES.get(r['family'], r['family']))}</div></td>"
                    f"<td data-l='che cosa fa' class='small'>{esc(r['text'])}{verdict}</td>"
                    f"<td data-l='fonti'><ul class='small' style='margin:0;padding-left:16px'>{srcs}</ul></td>"
                    f"<td data-l='decisione' class='small'>{dec}</td>"
                    f"<td data-l='organizzazioni' class='num'><a href='#explore' data-apply='rule={esc(r['id'])}'>"
                    f"{n_it(r['rows'])}</a></td></tr>")
    return ("<table class='plain stack'><thead><tr><th>regola</th><th>che cosa fa</th><th>fonti (data, sha256 della "
            "copia congelata; URL nella tabella delle fonti)</th><th>decisione</th><th class='num'>organizzazioni</th>"
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def data_section(m: dict) -> str:
    cards = []
    for f, t in DOWNLOADS:
        e = m["files"].get(f)
        if not e:
            continue
        rows = f" · {n_it(e['rows'])} righe" if "rows" in e else ""
        cards.append(f"<div class='card'><a class='dlb' href='data/{esc(f)}' download>{esc(t)}</a>"
                     f"<div class='small muted' style='margin-top:6px'>{esc(f)} · {n_it(e['bytes'])} byte{rows}</div>"
                     f"<div class='sha'>sha256 {esc(e['sha256'])}</div>"
                     f"<button type='button' class='linkbtn' data-verify='{esc(f)}' data-sha='{esc(e['sha256'])}'>"
                     f"Verifica sha256 nel browser</button><span class='small' aria-live='polite'></span></div>")
    mf = "manifest.json"
    cards.append(f"<div class='card'><a class='dlb' href='data/{mf}' download>Manifest (sha256, regole, fonti)</a>"
                 f"<div class='small muted' style='margin-top:6px'>porta gli sha256 di tutti gli altri file</div></div>")
    inputs = "".join(f"<li><code>{esc(i['file'])}</code> ({esc(i['role'])}) <span class='sha'>sha256 {esc(i['sha256'])}</span></li>"
                     for i in m["generation"]["inputs"])
    srcs = "".join(
        f"<tr id='src-{esc(s['id'])}'><td data-l='fonte'><b>{esc(s['name'])}</b> <span class='code'>{esc(s['id'])}</span>"
        f"{'<br><a href=' + chr(39) + esc(s['url']) + chr(39) + ' rel=' + chr(39) + 'nofollow noopener' + chr(39) + '>' + esc(s['url'][:90]) + '</a>' if s.get('url', '').startswith('http') else ''}</td>"
        f"<td data-l='data'>{esc(s.get('downloaded') or '—')}</td><td data-l='uso' class='small'>{esc(s.get('used_for', ''))}"
        f"<div class='sha'>{('sha256 ' + esc(s['sha256'])) if s.get('sha256') else ''}</div>{_files_list(s)}</td></tr>"
        for s in m["sources"])
    cite = (f"Transparency Monitor, indicepa-expand, run {m['run_id']}, metodo {m['method_version']}, "
            f"https://visibilita.51-158-36-151.sslip.io/public/indicepa-expand/, licenza CC BY 4.0")
    return f"""<div class="dl">{''.join(cards)}</div>
<h3>Vista corrente</h3>
<p class="fb-row"><button type="button" class="btn" id="copy-view">Copia il link a questa vista</button>
<label class="small muted">Scarica la vista <select id="dl-view" aria-label="Scarica la vista"><option value="">scegli…</option>
<option value="csv">CSV (colonne di extension.csv)</option><option value="json">JSON</option></select></label></p>
<p class="small muted">File derivato dalla pagina; per citare usa i file del run con sha256.</p>
<h3>Citazione</h3><p><span id="cite">{esc(cite)}</span> <button type="button" class="linkbtn" data-copy="{esc(cite)}">copia</button></p>
<h3>Riproduzione</h3>
<p>Istruzioni e prova byte per byte: <a href="{GITHUB_DOC}#come-riprodurre">data/indicepa-expand.md#come-riprodurre</a>.
Comando di generazione:</p><pre>{esc(m['generation']['command'])}</pre>
<p class="small">Codice: <code>{esc(m['code']['repo'])}</code>, commit <code>{esc(m['code']['commit'])}</code>
({esc(m['code'].get('note', ''))}); metodo in <code>METODO.md</code>, sezione «Estensione di IndicePA». Ingressi:</p>
<ul class="small">{inputs}</ul>
<details class="blk" open><summary>Fonti ({len(m['sources'])})</summary>
<p class="small muted">Ogni colonna dei file ha la sua fonte: tabella «Provenienza delle colonne» nel README del run e
chiave <code>column_provenance</code> del manifest.</p>
<table class="plain stack"><thead><tr><th>fonte</th><th>scaricata o letta</th><th>uso e sha256 della copia</th></tr></thead>
<tbody>{srcs}</tbody></table></details>"""


def _files_list(s: dict) -> str:
    """Elenco dei file di una fonte con più file (nome, data, sha256): lo sha256 della fonte è il digest di questo
    elenco, ordinato per nome."""
    if not s.get("files"):
        return ""
    lis = "".join(f"<li><a href='{esc(f['url'])}' rel='nofollow noopener'>{esc(f['name'])}</a> "
                  f"<span class='muted'>{esc(f['retrieved'])}</span> <span class='sha'>{esc(f['sha256'])}</span></li>"
                  for f in s["files"])
    return (f"<details><summary>{len(s['files'])} file; lo sha256 della fonte è quello dell'elenco «sha256  nome» "
            f"ordinato per nome</summary><ul class='small'>{lis}</ul></details>")


def method_section(m: dict, s: dict) -> str:
    conf = s["included_by_confidence"]
    legal_rows = "".join(f"<tr><td data-l='riferimento'><b>{esc(a)}</b></td><td data-l='che cosa dice'>{esc(b)}</td>"
                         f"<td class='small' data-l='fonte'>{esc(c)}</td></tr>" for a, b, c in LEGAL)
    return f"""<details class="blk"><summary>Fonti (9)</summary><ol>
<li><b>Registro ANAC delle comunicazioni L. 190/2012</b> (anni 2015-2023): codice fiscale, denominazione, categoria
giuridica, regione, indirizzo del file L.190 dichiarato dalla stazione appaltante.</li>
<li><b>IndicePA</b>: dataset «enti» dell'11/11/2026 (riconciliazione) e del 1/12/2026; «Unità organizzative che
ricevono fatture elettroniche» (SFE); «Unità organizzative»; storici delle PEC e dei domicili digitali cessati.</li>
<li><b>AUSA</b>, anagrafe unica delle stazioni appaltanti: indirizzo, comune ISTAT, stato attivo o cessato.</li>
<li><b>Censimento MEF delle partecipazioni pubbliche 2023</b>: controllo dichiarato, quote, forma giuridica, strumenti
quotati, stato.</li>
<li><b>MIM, anagrafe delle scuole statali</b> degli anni scolastici 2015/16-2026/27: codici meccanografici, plessi,
sedi di omnicomprensivo, scuole annesse ai convitti, siti delle scuole.</li>
<li><b>ISTAT</b>: comuni attivi e soppressi, variazioni amministrative dal 1991, elenco S13 delle amministrazioni
pubbliche 2026.</li>
<li><b>ANAC, dataset dei CIG 2024 e 2025</b>: attività dopo la cancellazione o la soppressione.</li>
<li><b>Gazzetta Ufficiale e Normattiva</b>: testi delle norme citate dalle regole, congelati con sha256.</li>
<li><b>Crawl dei siti e mappa AT</b> (novembre 2026): conferma del sito, seconda validazione del controllo pubblico,
sezione «Amministrazione trasparente» dai link della PVL.</li></ol></details>
<details class="blk" open><summary>Passi del metodo (7)</summary><ol>
<li>Riconciliazione con IndicePA sul codice fiscale: restano le organizzazioni assenti; persone fisiche e imprese
individuali restano nell'elenco tra le non incluse, con il loro motivo (dalla 0.5.2).</li>
<li><b>Articolazioni</b> (dalla 0.2): un CF che è un ufficio di un ente già in IPA (SFE, eccezioni riviste a mano,
regole della 0.5) non è un ente a sé; le unità di un ente autonomo (corpi, forze armate, istituti MiC con autonomia
speciale) sono articolazioni di quell'ente (0.4). L'autonomia prevale: un ufficio con sito e sezione AT propri è un
ente a sé (0.3). Dalla 0.5.2 un solo ente autonomo per ufficio scolastico regionale (gli ambiti territoriali sono sue
articolazioni) e gli enti con personalità giuridica per legge che SFE mette sotto un ministero (Fondo edifici di culto,
Fondo di assistenza per il personale della Polizia di Stato) sono enti a sé.</li>
<li><b>Sfoltimento per regole</b> (0.5): per famiglia (Interno, Difesa, Giustizia e uffici statali, scuole e MIM,
enti cessati, enti non PA) regole riproducibili con la fonte decidono articolazioni, successori in IPA, cessazioni,
CF già in IPA con un altro identificativo, quotate per strumenti finanziari, enti di diritto privato. Ogni riga ha la
regola e la prova.</li>
<li>Abbinamento con AUSA: registrazione «cessata» → cessato.</li>
<li>Classe di obbligo dal censimento MEF (quotata, controllo pubblico, minoranza) e seconda validazione sul sito.</li>
<li>Inclusione: controllo pubblico MEF; categoria di amministrazione pubblica; ente pubblico economico.</li>
<li>Sito e sezione AT per ogni organizzazione; segnalazioni che non cambiano il motivo (da verificare).</li></ol></details>
<details class="blk"><summary>Livelli di confidenza</summary>
<table class="plain"><thead><tr><th>livello</th><th>significato</th><th class="num">incluse</th></tr></thead><tbody>
<tr><td><span class="badge c-confirmed">confermato</span></td><td>due fonti indipendenti concordano (MEF e sito)</td><td class="num">{n_it(conf['confirmed'])}</td></tr>
<tr><td><span class="badge c-measured">misurato</span></td><td>una fonte ufficiale o un dato deterministico (MEF, SFE, host del file L.190, storico IPA, anagrafe MIM)</td><td class="num">{n_it(conf['measured'])}</td></tr>
<tr><td><span class="badge c-candidate">candidato</span></td><td>inferenza (categoria, denominazione, tabella rivista senza testo di legge congelato)</td><td class="num">{n_it(conf['candidate'])}</td></tr>
<tr><td><span class="badge c-unknown">ignoto</span></td><td>le fonti non permettono di decidere (solo tra le non incluse)</td><td class="num">{n_it(conf['unknown'])}</td></tr>
</tbody></table></details>
<details class="blk"><summary>Limiti (6)</summary><ul>
<li>Il censimento MEF è una fotografia al 2023, autodichiarata dalle PA socie.</li>
<li>La categoria giuridica viene dall'anagrafe tributaria e coincide solo in larga parte con le PA dell'art. 1 c.2
d.lgs. 165/2001: quei casi sono «candidati».</li>
<li>Le regole per host del file L.190 usano l'ultimo URL dichiarato: un CF riassegnato nel tempo può avere un nome e un
URL di anni diversi (non osservato).</li>
<li>Le scuole riconosciute solo dal nome e i successori votati sui plessi possono sbagliare il successore; l'esclusione
resta (il CF non è quello di una scuola attuale). Le righe incerte sono segnalate.</li>
<li>Lo storico IPA parte dal 2019-2023: le cancellazioni più vecchie non ci sono.</li>
<li>Sito e sezione AT mancanti non vogliono dire che non esistano: le nostre fonti non li hanno trovati.</li></ul></details>
<h2 id="law">Riferimenti normativi</h2>
<p class="small muted">Il testo è la nostra sintesi, non una citazione; la colonna «fonte» dice dove si legge.</p>
<table class="plain stack"><thead><tr><th>riferimento</th><th>che cosa dice</th><th>fonte</th></tr></thead><tbody>{legal_rows}</tbody></table>
<h3>Da verificare</h3><ul>{''.join(f'<li>{esc(t)}</li>' for t in TO_VERIFY)}</ul>"""


def page_html(m: dict, body: dict, rows: list[dict], base_rows: dict, base_m: dict | None, page: dict,
              css: str, js: str, fix_rows: dict | None = None) -> str:
    s = m["summary"]
    oc = outcome_counts(rows)
    boc = outcome_counts(list(base_rows.values())) if base_rows else None
    coc = outcome_counts(list(fix_rows.values())) if fix_rows else None
    script_hash = base64.b64encode(hashlib.sha256(js.encode("utf-8")).digest()).decode()
    csp = (f"default-src 'self'; script-src 'sha256-{script_hash}'; style-src 'unsafe-inline'; img-src 'self' data:; "
           f"connect-src 'self'; base-uri 'none'; form-action 'none'")
    seg = "".join(f"<button type='button' role='radio' data-o='{c}' aria-checked='false' disabled>{lab}<span class='c'>"
                  f"</span></button>" for c, lab in (("all", "Tutte"), ("included", "Incluse"), ("office", "Articolazioni"),
                                                    ("excluded", "Altre")))
    sorts = [("outcome", "Esito, poi nome"), ("relevance", "Pertinenza"), ("name", "Nome"), ("territory", "Territorio"),
             ("reason", "Motivo"), ("confidence", "Livello, dal più solido"), ("category", "Categoria"),
             ("parent", "Ente di riferimento"), ("cf", "Codice fiscale"), ("changed", "Cambiate prima")]
    sort_opts = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in sorts)
    gen = (m.get("generated") or "")[:10]
    corr_note = (f" Sostituisce il run <code>{esc(m['corrects_run_id'])}</code> (metodo {esc(ext.CORRECTED_METHOD)}): "
                 f"<a href='#corrections'>che cosa cambia</a>." if m.get("corrects_run_id") else "")
    return f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<title>Enti fuori IndicePA</title>
<meta name="description" content="Stazioni appaltanti assenti da IndicePA: chi dovrebbe esserci, chi è un ufficio di un ente, chi è cessato o accorpato. Ricerca, grafici, regole con le fonti, dati scaricabili.">
<link rel="icon" href="data:,">
<style>{css}</style></head><body>
<a class="skip" href="#results-head">Salta all'elenco</a>
<header><div class="wrap">
<p class="small muted"><a href="../index.html">visibilita-pa</a> · indicepa-expand</p>
<h1>Enti che dovrebbero stare in IndicePA</h1>
<p>Stazioni appaltanti del registro ANAC assenti da IndicePA: chi dovrebbe esserci, chi è un ufficio di un ente già
iscritto (ricondotto all'ente di appartenenza), chi è cessato, accorpato o già in IndicePA con un altro codice, e
perché. Cerca, filtra e apri la scheda di ogni organizzazione.</p>
<div class="status-note" role="note"><b>Classificazione proposta, non validata giuridicamente.</b> Non accerta
violazioni; il livello di ogni riga dice quanto è solida la prova. Run <code>{esc(m['run_id'])}</code> · metodo
<code>{esc(m['method_version'])}</code> · dati al {esc(gen)} · licenza CC BY 4.0.{corr_note}
<details><summary>Come leggere questa pagina</summary><ul class="small">
<li><span class="legend-dot" style="background:var(--s-included)"></span><b>Da iscrivere in IndicePA</b>: secondo il
metodo l'organizzazione dovrebbe essere iscritta, con il motivo.</li>
<li><span class="legend-dot" style="background:var(--s-office)"></span><b>Articolazione</b>: ufficio con codice fiscale
proprio di un ente già in IndicePA o di un ente autonomo; gli obblighi sono dell'ente.</li>
<li><span class="legend-dot" style="background:var(--s-excluded)"></span><b>Altra non inclusa</b>: cessata, accorpata
(il successore è in IndicePA), già in IndicePA, quotata, di diritto privato o non determinabile.</li></ul></details></div>
<nav class="toc" aria-label="Indice"><a href="#explore">Esplora</a><a href="#changes">Cosa è cambiato</a>
{f'<a href="#corrections">Rispetto al run {esc(ext.CORRECTED_METHOD)}</a>' if m.get('corrections') else ''}<a href="#rules">Regole e fonti</a><a href="#method">Metodo</a><a href="#law">Norme</a><a href="#data">Dati</a></nav>
</div></header>
<main>
<h2 id="summary-h">In sintesi</h2>
{kpis(s, oc, boc, m, coc)}
<h3>Dall'elenco ANAC all'elenco proposto</h3>
{funnel(rows, page['dims']['reason'][:len(body['reasons'])])}
<p class="small muted">Nessuna riga è tolta o mascherata: i dati delle fonti pubbliche (codice fiscale, denominazione,
categoria, sito, sezione AT) sono pubblicati come sono. Persone fisiche e imprese individuali non sono amministrazioni:
stanno tra le non incluse con il loro motivo e fuori dal conteggio delle organizzazioni
({esc(not_org_note(s))}).</p>

<section id="explore" aria-labelledby="explore-h">
<h2 id="explore-h">Esplora</h2>
<div id="filter-bar" role="search">
<div class="fb-row">
<div class="search"><input id="q" type="search" role="combobox" aria-autocomplete="list" aria-expanded="false"
aria-controls="suggest" aria-label="Cerca per nome, codice fiscale, comune, ente di riferimento, codice IPA" placeholder="Cerca: nome, CF, comune, ente, codice IPA…" autocomplete="off" disabled>
<ul id="suggest" role="listbox" aria-label="Suggerimenti" hidden></ul></div>
<button type="button" class="btn" id="facet-btn" aria-expanded="false" aria-controls="facet-panel" disabled>Filtri</button>
<span class="count" id="count"></span><a href="#results-head" class="small">Elenco ↓</a>
</div>
<div id="facet-panel" hidden></div>
</div>
<div class="fb-row" style="margin-top:8px"><div class="seg" id="outcome-seg" role="radiogroup" aria-label="Esito">{seg}</div></div>
<div id="chips"></div>
<p id="notice" class="notice" aria-live="polite"></p>
<div id="explore-loading" class="loading">caricamento dell'elenco…</div>
<noscript><p>L'esplorazione richiede JavaScript; i numeri sopra e i file in fondo sono completi.</p></noscript>
<div id="explore-body" hidden>
<div class="summary"><div class="legend" id="legend"></div><div class="thin" id="thin" aria-hidden="true"></div></div>
<div class="band" id="band"></div>
<div class="charts" id="charts"></div>
<div class="results-head" id="results-head"><h3 id="res-title">Elenco</h3>
<label>Ordina <select id="sort"><option value="">predefinito</option>{sort_opts}</select></label>
<label>Per pagina <select id="size"><option>25</option><option selected>50</option><option>100</option><option>200</option></select></label>
<a href="#data" class="small">Scarica la vista ↓</a></div>
<div id="results"></div>
<nav class="pager" id="pager" aria-label="Pagine"></nav>
</div>
<div id="live" class="skip" aria-live="polite"></div>
</section>

<section id="changes" aria-labelledby="changes-h"><h2 id="changes-h">Cosa è cambiato rispetto al run 0.4</h2>
{changes_section(m, rows, base_rows, oc, boc, page, coc)}</section>

<section id="rules" aria-labelledby="rules-h"><h2 id="rules-h">Regole applicate e fonti</h2>
<p>Ogni organizzazione ha la regola che ha deciso il motivo; ogni regola cita le fonti ufficiali (URL, data di
scarico, sha256 della copia congelata) e la decisione. Fonti ammesse: IndicePA, MIM, ANAC, MEF, ISTAT, Gazzetta
Ufficiale e Normattiva; le tabelle riviste a mano (eccezioni, leggi regionali) hanno la fonte per riga nel
repository.</p>
{rules_section(m)}</section>

<section id="method" aria-labelledby="method-h"><h2 id="method-h">Metodo</h2>
{method_section(m, s)}</section>

<section id="data" aria-labelledby="data-h"><h2 id="data-h">Dati e riproduzione</h2>
{data_section(m)}</section>
<footer><span>visibilita-pa · indicepa-expand · run {esc(m['run_id'])} · metodo {esc(m['method_version'])} · CC BY 4.0 ·
nessuna PEC, email o nome di persona nei dati</span>
<label class="theme small">Tema <select id="theme"><option value="auto">automatico</option><option value="light">chiaro</option><option value="dark">scuro</option></select></label></footer>
</main>
<dialog id="entity-dialog" aria-labelledby="dlg-title"><div class="dlg-head"><h2 id="dlg-title" tabindex="-1"></h2>
<button type="button" class="dlg-close" aria-label="Chiudi la scheda">✕</button></div><div class="dlg-body"></div></dialog>
<div id="tooltip" role="tooltip" hidden></div>
<script>{js}</script>
</body></html>
"""


def _dump(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def build(run_dir: Path | None = None, out: Path = DEFAULT_OUT, baseline: Path | None = DEFAULT_BASELINE) -> Path:
    if run_dir is None:
        run_dir = DEFAULT_RUN if (DEFAULT_RUN / "manifest.json").exists() else ext.DEFAULT_OUT
    run_dir = Path(run_dir)
    if not (run_dir / "manifest.json").exists():
        ext.export(out=run_dir)
    m = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    body = json.loads((run_dir / "extension.json").read_text(encoding="utf-8"))
    rows = read_rows(run_dir)
    base_rows, base_m = {}, None
    if baseline and (Path(baseline) / "manifest.json").exists() and Path(baseline).resolve() != run_dir.resolve():
        base_m = json.loads((Path(baseline) / "manifest.json").read_text(encoding="utf-8"))
        base_rows = {r["cf"]: r for r in read_rows(Path(baseline))}
    fix_rows = {}
    fix_dir = ROOT / "data" / "runs" / m["corrects_run_id"] if m.get("corrects_run_id") else None
    if fix_dir and (fix_dir / "manifest.json").exists():
        fix_rows = {r["cf"]: r for r in read_rows(fix_dir)}
    page, details, links = build_page_data(m, body, rows, base_rows, base_m)
    if out.is_symlink():  # fino al 1/12 era un link alla dashboard interna
        out.unlink()
    data = out / "data"
    data.mkdir(parents=True, exist_ok=True)
    for name in RUN_FILES:
        if (run_dir / name).exists():
            shutil.copyfile(run_dir / name, data / name)
    (data / "page.json").write_text(_dump(page) + "\n", encoding="utf-8")
    (data / "details.json").write_text(_dump(details) + "\n", encoding="utf-8")
    (data / "links.json").write_text(_dump(links) + "\n", encoding="utf-8")
    css = (HERE / "page.css").read_text(encoding="utf-8")
    js = (HERE / "page.js").read_text(encoding="utf-8")
    if "</script" in js.lower():
        raise ValueError("page.js contiene «</script»")
    p = out / "index.html"
    p.write_text(page_html(m, body, rows, base_rows, base_m, page, css, js, fix_rows), encoding="utf-8")
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", default="", help="cartella del run (predefinita: data/runs/<run_id>)")
    ap.add_argument("--baseline", default=str(DEFAULT_BASELINE))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    a = ap.parse_args(argv)
    p = build(Path(a.run) if a.run else None, Path(a.out), Path(a.baseline) if a.baseline else None)
    print(f"scritta {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
