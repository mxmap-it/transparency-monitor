"""Misura dell'accesso civico: pipeline foia-pipeline (`fetch.PIPELINE`) sulle regole di `rules.py`.

docs/FOIA-PILOT.md; METODO «Accesso civico: pipeline». Isolata: non tocca i numeri del Monitor né le uscite di PVL
e AT; niente si pubblica.

    .venv/bin/python -m visibilita_pa.products.foia.crawl universe --run-id ID [--perimeter build/real/run.json]
                                                                   [--entities-from FILE.json]
    .venv/bin/python -m visibilita_pa.products.foia.crawl run --run-id ID [--workers 8] [--limit N]
    .venv/bin/python -m visibilita_pa.products.foia.crawl replay --run ID [--out-run ID2] [--flow pilot|pipeline]
                                                                [--rules-ref GITREF]
    .venv/bin/python -m visibilita_pa.products.foia.crawl status --run ID
    .venv/bin/python -m visibilita_pa.products.foia.crawl sample [--n 200] [--seed foia-2026-12]
    .venv/bin/python -m visibilita_pa.products.foia.export --run ID [--validate] [--previous ID]

**Giri.** Ogni giro ha un `run_id` e una cartella `lavoro/foia/runs/<run_id>/`: `manifest.json` (ingressi con sha256,
versioni, contatori), `entities.json` (universo congelato da `universe`), `foia.sqlite` (un esito per ente,
ripartibile), `finished` a fine giro. La data di misura è quella reale della visita (nessuna data fissa).

**Per ogni ente:**
1. partenza dalla sezione AT: ricetta validata dell'imbuto (`recipes.at_url` di discovery.sqlite, aperto in sola
   lettura), poi la sezione trovata dalla home, poi quella dai link PVL; la provenienza va in `start_source`;
2. link «Accesso civico» (testo o URL); se manca, la radice della sezione AT e poi «Altri contenuti»;
3. pagina dell'accesso civico e sotto-pagine semplice, generalizzato e documentale (secondo livello), con la
   provenienza di ogni campo (`field_sources`);
4. registro degli accessi: pagina, file più recente fra quelli elencati, data dell'ultima voce letta dal file;
5. moduli scaricati e archiviati (sha256, formato, tipo);
6. instradamento consigliato (`routing.py`).

**Esiti ed errori.** Un'eccezione del codice non è un esito: la riga resta `status=error` e si riprova alla
ripresa. Un errore tecnico (rete, 5xx, 403/429, limiti di ENT-R12, pagina non archiviata nel replay) lungo la
navigazione rende l'ente `foia_not_decidable` (`not_decidable_reason`), mai «non trovato» o «registro assente».
Vale anche per le sotto-pagine (foia-pipeline-0.2): se una sotto-pagina che poteva dare l'ufficio (generalizzato,
semplice, altra pagina d'accesso) non si legge per un errore tecnico, «non trovato» e «candidato» diventano «non
decidibile» (`technical_error:subpage:<tipo>`); un registro «fermo» letto dal solo testo della pagina, con il file
più recente non scaricato, diventa «data non leggibile».

**Riproducibilità.** I manifest di universo, giro e replay registrano il commit del codice e i file modificati
della pipeline (`code`); il replay registra anche il commit delle regole usate (`rules_commit`).

**Ritmo e limiti.** `checks.curl` (UA del progetto, AIA) e `Pacer` (≥ 5 s per IP, condiviso fra processi quando
`core/pacing.py` lo è); al massimo 30 pagine, 10 documenti e 20 MB per ente; stop di 7 giorni per host su 403,
429 o CAPTCHA (`fetch.py`). Nessuna comunicazione a nessuno.

`DB` e `WORK` (letti da `dashboards/foia.py`) restano quelli del pilota foia-pilot-0.1.
"""
from __future__ import annotations

import argparse
import copy
import csv
import fcntl
import hashlib
import importlib.util
import inspect
import io
import json
import random
import re
import sqlite3
import subprocess
import sys
import threading
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core.common import UA_BOT  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.core.probes import checks  # noqa: E402
from visibilita_pa.products.foia import fetch as F, routing  # noqa: E402
from visibilita_pa.products.foia import rules as R  # noqa: E402

WORK = ROOT / "lavoro" / "foia"
DB = WORK / "foia-pilot-2026-12.sqlite"  # giro del pilota foia-pilot-0.1 (letto da dashboards/foia.py)
SAMPLE = WORK / "pilot-sample-2026-12.json"
RUNS = WORK / "runs"
RUN_JSON = ROOT / "build" / "real" / "run.json"
DISCOVERY = ROOT / "lavoro" / "at-discovery" / "discovery.sqlite"
MAX_FILE = F.MAX_BYTES
FLOW = F.PIPELINE  # foia-pipeline-0.2
PILOT_FLOW = "foia-pilot-0.1"  # flusso del pilota del 1/12, solo per il replay di confronto
FOIA_ERROR = "foia_error"  # stato di una riga, mai un esito
MAX_ATTEMPTS = 3
# secondo livello: sotto-pagine da aprire (tipi di rules.KIND_RX), in quest'ordine, al massimo MAX_SUBPAGES
FOLLOW_KINDS = ("generalized", "simple", "other_access", "documentary", "review")
MAX_SUBPAGES = 5
# l'ufficio e i suoi recapiti vengono da una sola pagina; l'accesso documentale e il riesame non dicono nulla
# dell'ufficio per l'accesso civico
OFFICE_FROM = ("generalized", "simple", "other_access")
OFFICE_GROUP = ("office_name", "office_type", "contact_block", "pec", "email")
SINGLE_FIELDS = ("has_substitute", "substitute", "rpct", "register_url", "register_how", "online_channel_url")
# voci di `facts["fields"]` (confidenza per campo, rules.field_confidence) che seguono la pagina da cui viene il campo
OFFICE_FIELD_KEYS = ("office_name", "office_type", "office_pec", "office_email", "office_phone")
SINGLE_FIELD_KEYS = {"substitute": ("substitute_role", "substitute_contact"), "rpct": ("rpct_role", "rpct_contact"),
                     "register_url": ("register_url",), "online_channel_url": ("online_channel",)}
# file del codice di cui il manifest registra lo stato git (riproducibilità di giri e replay)
CODE_PATHS = ("visibilita_pa/products/foia", "schemas/civic_access", "schemas/civic_access_aco")


def now() -> str:
    return F.iso(F.utcnow())


def latest(pattern: str) -> Path | None:
    found = sorted((ROOT / "lavoro").glob(pattern))
    return found[-1] if found else None


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, timeout=60)


def code_state() -> dict:
    """Commit del codice (HEAD) e file modificati o nuovi della pipeline (`git status --porcelain` di CODE_PATHS),
    per i manifest di universo, giro e replay. Senza git: `commit` vuoto ed `error`."""
    try:
        head = _git("rev-parse", "HEAD")
        st = _git("status", "--porcelain", "--", *CODE_PATHS)
    except (OSError, subprocess.SubprocessError) as exc:
        return {"commit": "", "dirty": [], "clean": False, "error": str(exc)[:200]}
    if head.returncode or st.returncode:
        return {"commit": "", "dirty": [], "clean": False, "error": (head.stderr or st.stderr).strip()[:200]}
    dirty = [x for x in st.stdout.splitlines() if x.strip()]
    return {"commit": head.stdout.strip(), "dirty": dirty, "clean": not dirty}


def resolve_ref(ref: str) -> str:
    """Commit (40 cifre) di un riferimento git; "" se non si risolve."""
    try:
        p = _git("rev-parse", "--verify", f"{ref}^{{commit}}")
    except (OSError, subprocess.SubprocessError):
        return ""
    return p.stdout.strip() if p.returncode == 0 else ""


# --- partenza dalla sezione AT ----------------------------------------------------------------------------

def _live_resources(x: dict) -> list[dict]:
    return [r for r in (x.get("at") or {}).get("resources") or []
            if not r.get("rule") and r.get("office_scope") != "elsewhere" and r.get("url")]


def at_start(x: dict) -> str:
    """Partenza del pilota foia-pilot-0.1 (primo URL in ordine alfabetico): resta solo per `sample`."""
    res = _live_resources(x)
    res.sort(key=lambda r: (r.get("relation") != "own_site", r.get("url", "")))
    return res[0]["url"] if res else ""


def _depth(url: str) -> tuple:
    segs = [s for s in (urlsplit(url).path or "").split("/") if s]
    i = next((k for k, s in enumerate(segs) if "trasparen" in s.lower()), None)
    return (i is None, len(segs) - (i or 0), url)


def start_for(x: dict, recipe: dict | None = None) -> tuple[str, str]:
    """(URL, provenienza) della partenza (FOIA-02): ricetta validata dell'imbuto, poi sezione dalla home, poi
    sezione dai link PVL (la più vicina alla radice «trasparenza», sul sito dell'ente se c'è), poi le altre vie."""
    if recipe and recipe.get("at_url"):
        return recipe["at_url"], f"recipe:{recipe.get('level', '')}/{recipe.get('link_kind', '')}"
    res = _live_resources(x)
    for via in ("home_link", "pvl_link"):
        cand = [r for r in res if r.get("discovered_via") == via]
        if cand:
            cand.sort(key=lambda r: (r.get("relation") != "own_site", _depth(r["url"])))
            return cand[0]["url"], via
    if res:
        res.sort(key=lambda r: (r.get("relation") != "own_site", _depth(r["url"])))
        return res[0]["url"], res[0].get("discovered_via") or "at_map"
    return "", ""


def recipes_index(path: Path = DISCOVERY) -> dict[str, dict]:
    """Ricetta valida migliore per ente (stesso ordine di `discovery.best_recipe`), da discovery.sqlite in sola
    lettura (da aprire come mxmap.it: è in WAL)."""
    if not Path(path).exists():
        return {}
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=60)
    try:
        rows = c.execute("SELECT entity_id, at_url, level, link_kind, home_reachable, fail_count, method_version"
                         " FROM recipes WHERE validated = 1 ORDER BY entity_id, home_reachable DESC, fail_count ASC,"
                         " level ASC").fetchall()
    finally:
        c.close()
    out: dict[str, dict] = {}
    for eid, url, level, kind, home, fails, mv in rows:
        out.setdefault(eid, {"at_url": url, "level": level, "link_kind": kind, "home_reachable": bool(home),
                             "method_version": mv})
    return out


# --- IPA ---------------------------------------------------------------------------------------------------

def ipa_index(path: Path) -> dict[str, dict]:
    """CF → {ipa_code, pec (prima PEC fra Mail1..5), pecs}."""
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            pecs = [r.get(f"Mail{i}", "").strip() for i in range(1, 6)
                    if (r.get(f"Tipo_Mail{i}") or "").lower() == "pec" and r.get(f"Mail{i}")]
            out[r["Codice_fiscale_ente"].strip()] = {"ipa_code": r.get("Codice_IPA", ""), "pec": pecs[0] if pecs else "",
                                                     "pecs": pecs}
    return out


def sfe_units(path: Path | None, cfs: set[str]) -> dict[str, list[dict]]:
    """CF dell'ente → unità organizzative del dataset SFE con le loro PEC (ENT-R34)."""
    out: dict[str, list[dict]] = defaultdict(list)
    if not path or not Path(path).exists():
        return out
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            cf = (r.get("Codice_fiscale_ente") or "").strip()
            if cf not in cfs:
                continue
            pecs = [r.get(f"Mail{i}", "").strip() for i in range(1, 4)
                    if (r.get(f"Tipo_Mail{i}") or "").lower() == "pec" and r.get(f"Mail{i}")]
            if pecs:
                out[cf].append({"code": r.get("Codice_uni_uo", ""), "name": r.get("Descrizione_uo", ""), "pecs": pecs})
    return out


def ipa_pec(path: Path | None = None) -> dict[str, str]:
    p = path or latest("ipa/enti-*.csv")
    return {cf: v["pec"] for cf, v in ipa_index(p).items()} if p else {}


# --- campione del pilota -----------------------------------------------------------------------------------

STRATA = [  # (nome, filtro, quanti)
    ("comune_large", lambda x: x["category"].startswith("Comuni") and x["pvl"]["cigs"] >= 300, 20),
    ("comune_medium", lambda x: x["category"].startswith("Comuni") and 60 <= x["pvl"]["cigs"] < 300, 20),
    ("comune_small", lambda x: x["category"].startswith("Comuni") and x["pvl"]["cigs"] < 60, 20),
    ("regione", lambda x: x["category"].startswith("Regioni"), 12),
    ("ministero", lambda x: x["category"].startswith("Presidenza del Consiglio"), 12),
    ("asl", lambda x: "Sanitari" in x["category"] or "Ospedalier" in x["category"], 15),
    ("universita", lambda x: x["category"].startswith("Universit"), 12),
    ("scuola", lambda x: x["category"].startswith("Istituti di Istruzione"), 20),
    ("autonomous", lambda x: bool(x.get("autonomous")), 20),
    ("platform_trasparenza_pa_net", lambda x: x["platform"] == "trasparenza-pa.net", 15),
    ("platform_halley", lambda x: "halley" in x["platform"], 12),
    ("other", lambda x: True, 12),
    ("no_at_section", None, 10),  # enti senza sezione AT viva: esercitano foia_not_decidable
]


def cmd_sample(a) -> int:
    run = json.loads(Path(a.perimeter).read_text(encoding="utf-8"))
    ents = list(run["entities"])
    rng = random.Random(a.seed)
    chosen, used = [], set()
    for name, flt, n in STRATA:
        if flt is None:
            pool = [x for x in ents if not at_start(x) and x["entity_id"] not in used]
        else:
            pool = [x for x in ents if at_start(x) and flt(x) and x["entity_id"] not in used]
        pool.sort(key=lambda x: x["entity_id"])
        for x in rng.sample(pool, min(n, len(pool))):
            used.add(x["entity_id"])
            chosen.append({"entity_id": x["entity_id"], "name": x["name"], "category": x["category"],
                           "region": x["region"], "platform": x["platform"], "stratum": name,
                           "autonomous": bool(x.get("autonomous")), "at_status": x["at"]["status"],
                           "start_url": at_start(x)})
    out = Path(a.out) if a.out else SAMPLE
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(chosen, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(chosen)} enti -> {out}; per strato {dict(Counter(c['stratum'] for c in chosen))}")
    return 0


# --- accesso alla rete (compatibilità con la firma del pilota) ---------------------------------------------

def get(pacer: Pacer, url: str) -> dict:
    with pacer(R.host(url)):
        return checks.curl(url, UA_BOT)


def ok(r: dict) -> bool:
    return bool(r.get("status")) and 200 <= r["status"] < 400 and bool(r.get("_html"))


def technical(r: dict) -> bool:
    """Errore tecnico (non un fatto della pagina): rete, 5xx, 403/429, limiti, blocco, pagina non archiviata."""
    s = r.get("status")
    return bool(r.get("skipped")) or not s or s >= 500 or s in F.BLOCK_STATUS


# pagina d'errore della piattaforma servita con 200 dopo un rinvio (es. trasparenza-pa.net/error.html, Argo): come in
# products/at/rules.py ERROR_PAGE, revisione R1.4
ERROR_PAGE_PATH = re.compile(r"/(?:error|errore|404)\.html?$", re.I)


def error_page(r: dict, url: str = "") -> bool:
    """Vero se la risposta, pur con 2xx/3xx, è la pagina d'errore della piattaforma (URL finale …/error.html): per
    la misura vale come errore tecnico, non come pagina letta (foia-pipeline-0.3)."""
    try:
        path = urlsplit(r.get("finale") or url or "").path
    except ValueError:
        return False
    return bool(ERROR_PAGE_PATH.search(path or ""))


def _access_link_kw(rules) -> dict:
    """`knowledge=False` se le regole lo accettano (dalla foia-0.2.1): la regola di conoscenza si chiama a parte,
    solo alla fine; le regole più vecchie (replay con --rules-ref) si chiamano come allora."""
    try:
        params = inspect.signature(rules.find_access_link).parameters
    except (TypeError, ValueError):
        return {}
    return {"knowledge": False} if "knowledge" in params and hasattr(rules, "knowledge_url") else {}


def fetch_file(pacer: Pacer, url: str) -> tuple[bytes, str]:
    """Scarica un file (registro, modulo) con verifica dello status e archiviazione (`fetch.curl_file`)."""
    if pacer is not None:
        with pacer(R.host(url)):
            d = F.curl_file(url, UA_BOT, MAX_FILE)
    else:
        d = F.curl_file(url, UA_BOT, MAX_FILE)
    return d["_data"], F.header(d, "content-type")


class _CompatFetcher:
    """Vecchia firma `measure(e, pacer)`: pagine con `get()` e file con `fetch_file()` di questo modulo (così i
    test possono sostituirle); niente download dei moduli."""
    mode = "compat"
    downloads_files = False

    def __init__(self, pacer):
        self.pacer = pacer

    def page(self, url, visit, role):
        d = get(self.pacer, url)
        visit.steps.append(F.step_record(role, "page", url, d, now()))
        return d

    def file(self, url, visit, role):
        data, ct = fetch_file(self.pacer, url)
        d = {"url": url, "status": 200 if data else None, "_data": data, "intest": {"content-type": ct},
             "sha256_corpo": hashlib.sha256(data).hexdigest() if data else "", "byte": len(data)}
        visit.steps.append(F.step_record(role, "file", url, d, now()))
        return d


# --- testo dei file ----------------------------------------------------------------------------------------

def file_text(data: bytes, fmt: str, rules=R) -> str:
    """Testo di un registro per cercare le date: PDF (pdftotext), xlsx/ods (XML del foglio, date seriali Excel),
    csv/html (testo)."""
    if not data:
        return ""
    if fmt == "pdf":
        try:
            p = subprocess.run(["pdftotext", "-layout", "-", "-"], input=data, capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            return ""
        return p.stdout.decode("utf-8", "replace")
    if fmt in ("xlsx", "xls", "ods"):
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile:
            return ""
        parts = []
        for n in z.namelist():
            if re.search(r"(sheet\d*\.xml|sharedStrings\.xml|content\.xml)$", n):
                x = z.read(n).decode("utf-8", "replace")
                parts.append(rules.text_of(x))
                # date seriali Excel (giorni dal 1899-12-30) nelle celle numeriche
                for v in re.findall(r"<v>(4[0-9]{4})(?:\.\d+)?</v>", x):
                    parts.append(date.fromordinal(date(1899, 12, 30).toordinal() + int(v)).isoformat())
                parts += re.findall(r'office:date-value="(\d{4}-\d{2}-\d{2})', x)
        return " ".join(parts)
    return rules.text_of(data.decode("utf-8", "replace")) if fmt in ("html", "csv") else ""


# --- scelta dei file e delle sotto-pagine (le regole d'estrazione stanno in rules.py) -----------------------

def register_files(html: str, base: str, rules=R) -> list[tuple[str, str]]:
    """[(testo, URL)] dei file elencati nella pagina del registro (candidati fra cui scegliere)."""
    out = []
    for t, u in rules.links(html, base):
        if rules.FILE_EXT.search(u) and (rules.REGISTER_HREF.search(u) or rules.REGISTER_TEXT.search(t)
                                         or re.search(r"registr|accessi", f"{t} {unquote(u)}", re.I)):
            out.append((t, u))
    return out


def pick_register_file(files: list[tuple[str, str]], rules=R) -> str:
    """File del registro più recente secondo le regole (`rules.pick_register_file`, FOIA-08); con le regole del
    pilota, il primo della pagina come allora."""
    if not files:
        return ""
    fn = getattr(rules, "pick_register_file", None)
    return fn(files) if fn else files[0][1]


def entry_date(text: str, today: date, rules=R) -> str:
    """Data dell'ultima voce: `rules.latest_entry_date` (senza le date di servizio della pagina) se c'è."""
    return getattr(rules, "latest_entry_date", rules.latest_date)(text, today)


def subpage_links(facts: dict) -> list[tuple[str, str]]:
    """[(tipo, URL)] delle sotto-pagine da aprire, da `facts["subpage_links"]` (contratto con rules.py: lista di
    {kind, url} oppure dizionario tipo→URL). Le regole del pilota non le danno: niente secondo livello."""
    raw = facts.get("subpage_links") or []
    items = raw.items() if isinstance(raw, dict) else (
        ((x.get("kind"), x.get("url")) if isinstance(x, dict) else tuple(x)) for x in raw)
    out = []
    for k, u in items:
        if k in FOLLOW_KINDS and u and all(u != v for _, v in out):
            out.append((k, u))
    out.sort(key=lambda kv: FOLLOW_KINDS.index(kv[0]))
    return out[:MAX_SUBPAGES]


def merge_facts(facts: dict, access: dict, subpages: list[dict]) -> tuple[dict, dict]:
    """Fatti della pagina dell'accesso civico completati con le sotto-pagine (secondo livello), con la provenienza
    per campo. L'ufficio si prende col suo blocco di recapiti da una sola pagina, nell'ordine accesso civico,
    generalizzato, semplice, altra pagina d'accesso: la prima che dà ufficio e recapito, altrimenti la prima che dà
    l'ufficio (foia-pipeline-0.2; nella 0.1 la pagina dell'accesso civico vinceva anche senza recapiti). Gli altri
    campi uno per uno; i moduli si uniscono. La confidenza per campo (`fields`) segue la pagina da cui viene il
    campo."""
    merged = dict(facts)
    fields = dict(facts.get("fields") or {}) if "fields" in facts else None
    here = {"page": "access", "url": access["url"], "sha256": access["sha256"]}
    src = {k: here for k in (*OFFICE_GROUP, *SINGLE_FIELDS) if facts.get(k)}

    def take_fields(sp: dict, keys) -> None:
        if fields is None:
            return
        theirs = sp["facts"].get("fields") or {}
        for fk in keys:
            fields.pop(fk, None)
            if fk in theirs:
                fields[fk] = {**theirs[fk], "page": f"subpage:{sp['kind']}"}
    cands = [{"kind": "access", "facts": facts}] + [s for kind in OFFICE_FROM for s in subpages if s["kind"] == kind]
    with_office = [s for s in cands if s["facts"].get("office_name")]
    pick = next((s for s in with_office if has_contacts(s["facts"])), with_office[0] if with_office else None)
    if pick is not None and pick["kind"] != "access":
        there = {"page": f"subpage:{pick['kind']}", "url": pick["url"], "sha256": pick["sha256"]}
        for k in OFFICE_GROUP:
            if k in pick["facts"]:
                merged[k] = pick["facts"][k]
                src[k] = there
            else:  # il gruppo dell'ufficio viene da una pagina sola
                merged.pop(k, None)
                src.pop(k, None)
        take_fields(pick, OFFICE_FIELD_KEYS)
    for k in SINGLE_FIELDS:
        if merged.get(k):
            continue
        sp = next((s for s in subpages if s["facts"].get(k)), None)
        if sp:
            merged[k] = sp["facts"][k]
            src[k] = {"page": f"subpage:{sp['kind']}", "url": sp["url"], "sha256": sp["sha256"]}
            take_fields(sp, SINGLE_FIELD_KEYS.get(k, ()))
    forms = list(facts.get("forms") or [])
    for sp in subpages:
        for fm in sp["facts"].get("forms") or []:
            if all(fm.get("url") != x.get("url") for x in forms):
                kind = fm.get("kind") if fm.get("kind") not in (None, "", "unknown") else sp["kind"]
                forms.append({**fm, "kind": kind, "found_on_url": sp["url"]})
                fk = f"form_{kind}"
                if fields is not None and fk not in fields and fk in (sp["facts"].get("fields") or {}):
                    fields[fk] = {**sp["facts"]["fields"][fk], "page": f"subpage:{sp['kind']}"}
    if forms:
        merged["forms"] = forms
        merged["has_form"] = True
    if fields is not None:
        merged["fields"] = fields
    return merged, src


def has_contacts(facts: dict) -> bool:
    """Recapito dell'ufficio come lo conta `rules.outcome_detail`: nel blocco dell'ufficio (foia-0.2) o, per i fatti
    del pilota, PEC o email della pagina."""
    if "contact_block" in facts:
        cb = facts.get("contact_block") or {}
        return bool(cb.get("pec") or cb.get("email") or cb.get("personal"))
    return bool(facts.get("pec") or facts.get("email"))


# --- misura di un ente -------------------------------------------------------------------------------------

def _register_pilot(out, facts, ra, page, fetcher, visit, today, rules):
    """Registro come nel pilota foia-pilot-0.1 (solo per il replay di confronto)."""
    if facts["register_url"]:
        fmt = rules.file_format(facts["register_url"])
        if fmt == "html":
            rr = page(facts["register_url"], "register")
            if ok(rr):
                txt = rules.text_of(rr["_html"])
                files = [u for _, u in rules.links(rr["_html"], rr.get("finale") or "") if rules.FILE_EXT.search(u)
                         and rules.REGISTER_HREF.search(u)]
                last = rules.latest_date(txt, today)
                if not last and files:
                    d = fetcher.file(files[0], visit, "register_file")
                    fmt = rules.file_format(files[0], F.header(d, "content-type"))
                    last = rules.latest_date(file_text(d.get("_data") or b"", fmt, rules), today)
                out.update(register_url=facts["register_url"], register_format=fmt, register_last=last)
        else:
            d = fetcher.file(facts["register_url"], visit, "register_file")
            data = d.get("_data") or b""
            fmt = rules.file_format(facts["register_url"], F.header(d, "content-type"))
            out.update(register_url=facts["register_url"], register_format=fmt,
                       register_last=rules.latest_date(file_text(data, fmt, rules), today),
                       register_sha256=hashlib.sha256(data).hexdigest() if data else "")
    elif facts.get("register_inline"):
        out.update(register_url=out["access_url"], register_format="html",
                   register_last=rules.latest_date(rules.text_of(ra["_html"]).split("egistro", 1)[-1], today))


def _register(out, facts, pages_seen, page, fetcher, visit, today, rules):
    """Registro (FOIA-08, FOIA-M3): link dalla pagina dell'accesso civico o, se manca, dall'indice AT e da «Altri
    contenuti»; nella pagina del registro, il file più recente; la data dell'ultima voce letta dal file, poi dal
    testo. Un errore tecnico lascia il registro «presente, data non leggibile» con `register_error`, mai «assente»."""
    reg, how = facts.get("register_url") or "", facts.get("register_how") or ""
    if not reg and hasattr(rules, "register_candidates"):
        for role, html, base in pages_seen:
            cands = rules.register_candidates(html, base)
            if cands:
                reg, how = cands[0]["url"], f"{role}/{cands[0]['how']}"
                break
    if reg:
        out.update(register_url=reg, register_how=how)
        if rules.file_format(reg) == "html":
            rr = page(reg, "register")
            if not ok(rr):
                out.update(register_error=rr.get("skipped") or rr.get("errore") or f"http_{rr.get('status')}",
                           register_format="html")
                return
            base = rr.get("finale") or reg
            last = entry_date(rules.text_of(rr["_html"]), today, rules)
            files = register_files(rr["_html"], base, rules)
            out.update(register_format="html", register_last=last, register_source="page_text" if last else "",
                       register_files=[u for _, u in files][:50])
            reg = pick_register_file(files, rules)
            if not reg:
                return
        d = fetcher.file(reg, visit, "register_file")
        data = d.get("_data") or b""
        fmt = rules.file_format(reg, F.header(d, "content-type"))
        flast = entry_date(file_text(data, fmt, rules), today, rules) if data else ""
        out.update(register_file_url=reg, register_file_sha256=d.get("sha256_corpo", "") if data else "",
                   register_format=fmt)
        if not data:
            out["register_error"] = d.get("skipped") or d.get("errore") or f"http_{d.get('status')}"
        if flast:
            out.update(register_last=flast, register_source="file")
    elif facts.get("register_inline"):
        _, ra_html, _ = pages_seen[0]
        last = entry_date(rules.text_of(ra_html).split("egistro", 1)[-1], today, rules)
        out.update(register_url=out["access_url"], register_format="html", register_last=last,
                   register_source="page_text" if last else "")


def _forms(out, facts, fetcher, visit, rules):
    """Moduli (FOIA-13): i link a file si scaricano e si archiviano (sha256, formato, tipo); i link a pagine web non
    si scaricano. Il canale online è quello indicato dalle regole."""
    if facts.get("online_channel_url"):
        out["online_channel_url"] = facts["online_channel_url"]
    cands = list(facts.get("forms") or [])
    if not cands and facts.get("form_url"):  # regole del pilota: un solo link
        cands = [{"url": facts["form_url"], "kind": "unknown"}]
    for fm in cands[:F.MAX_DOCS]:
        u = fm.get("url", "")
        if not u:
            continue
        rec = {"url": u, "kind": fm.get("kind") or "unknown", "found_on_url": fm.get("found_on_url") or out["access_url"],
               "sha256": "", "format": fm.get("format") or rules.file_format(u), "bytes": 0, "error": ""}
        if not rules.FILE_EXT.search(u):
            rec["error"] = "not_a_file"
        elif fetcher.downloads_files:
            d = fetcher.file(u, visit, "form")
            data = d.get("_data") or b""
            rec.update(sha256=d.get("sha256_corpo", "") if data else "", bytes=len(data),
                       format=rules.file_format(u, F.header(d, "content-type")), trace_sha256=d.get("traccia_sha256", ""),
                       error="" if data else (d.get("skipped") or d.get("errore") or f"http_{d.get('status')}"))
        out["forms"].append(rec)


def measure(e: dict, fetcher=None, *, rules=None, flow: str = FLOW, started: datetime | None = None,
            run_id: str = "", calibration: dict | None = None) -> dict:
    """Misura un ente. `fetcher`: `fetch.LiveFetcher`, `fetch.ReplayFetcher` o, per compatibilità, un `Pacer`
    (o None) che usa `get()`/`fetch_file()`. `flow`: `FLOW` oppure `PILOT_FLOW` (replay del pilota)."""
    rules = rules or R
    if fetcher is None or not hasattr(fetcher, "page"):
        fetcher = _CompatFetcher(fetcher)
    started = started or F.utcnow()
    today = started.date()
    legacy = flow == PILOT_FLOW
    visit = F.Visit(e["entity_id"], started, run_id, recorded=copy.deepcopy(e.get("_recorded")))
    out = {**{k: v for k, v in e.items() if not k.startswith("_")}, "method_version": rules.METHOD,
           "pipeline_version": flow, "run_id": run_id, "measured": F.iso(started), "steps": visit.steps,
           "signals": visit.signals, "access_url": "", "access_how": "", "facts": {}, "field_sources": {},
           "subpages": [], "forms": [], "register_url": "", "register_format": "", "register_last": "",
           "evidence_url": "", "evidence_sha256": "", "evidence_trace_sha256": "", "evidence_date": ""}

    def page(url, role):
        d = fetcher.page(url, visit, role)
        if d.get("tls_incomplete_chain"):
            visit.signal("tls_incomplete_chain")
        return d

    start = e.get("start_url")
    at_ok, tech, seen, sub_tech = False, [], [], []
    # foia-pipeline-0.3: la regola di conoscenza (trasparenza-pa.net) solo dopo partenza, radice e «Altri contenuti»,
    # così la provenienza registrata è il link scritto quando c'è; la pagina d'errore della piattaforma (error.html)
    # sulla partenza, sulla radice o su «Altri contenuti» è un errore tecnico. Il flusso del pilota resta com'era.
    kw = {} if legacy else _access_link_kw(rules)
    errpage = (lambda rr, u: False) if legacy else error_page
    if start:
        r = page(start, "at_start")
        at_ok = ok(r) and not errpage(r, start)
        html, base = r.get("_html") or "", r.get("finale") or start
        if not at_ok:
            if ok(r):  # 2xx/3xx sulla pagina d'errore della piattaforma
                visit.signal("platform_error_page")
                out["not_decidable_reason"] = "at_error_page"
            else:
                out["not_decidable_reason"] = r.get("skipped") or ("at_unreachable" if technical(r) else
                                                                   f"at_http_{r.get('status')}")
        else:
            seen.append(("at_start", html, base))
            out.update(evidence_url=base, evidence_sha256=r.get("sha256_corpo", ""),
                       evidence_trace_sha256=r.get("traccia_sha256", ""), evidence_date=today.isoformat())
            acc, how = rules.find_access_link(html, base, **kw)
            root = rules.at_root(base) if not acc else ""
            if root:  # partenza da una pagina interna della sezione: si prova la radice della sezione AT
                rr0 = page(root, "at_root")
                if ok(rr0) and not errpage(rr0, root):
                    html, base = rr0["_html"], rr0.get("finale") or root
                    seen.append(("at_root", html, base))
                    acc, how = rules.find_access_link(html, base, **kw)
                    how = f"at_root/{how}" if acc else ""
                elif technical(rr0) or errpage(rr0, root):
                    tech.append("at_root")
                    if ok(rr0):
                        visit.signal("platform_error_page")
            if not acc:
                other = rules.find_other_contents_link(html, base)
                if other:
                    r2 = page(other, "other_contents")
                    if ok(r2) and not errpage(r2, other):
                        seen.append(("other_contents", r2["_html"], r2.get("finale") or other))
                        acc, how = rules.find_access_link(r2["_html"], r2.get("finale") or other, **kw)
                        how = f"altri_contenuti/{how}" if acc else ""
                    elif technical(r2) or errpage(r2, other):
                        tech.append("other_contents")
                        if ok(r2):
                            visit.signal("platform_error_page")
            if not acc and kw:  # regola di conoscenza della piattaforma, solo alla fine
                for _, _, b in seen:
                    k = rules.knowledge_url(b, "access")
                    if k and k.split("#")[0].rstrip("/") != b.split("#")[0].rstrip("/"):
                        acc, how = k, "knowledge_rule"
                        break
            if acc:
                ra = page(acc, "access")
                if ok(ra):
                    final = ra.get("finale") or acc
                    facts = rules.page_facts(ra["_html"], final)
                    out.update(access_url=final, access_how=how, facts=facts, evidence_url=final,
                               evidence_sha256=ra.get("sha256_corpo", ""),
                               evidence_trace_sha256=ra.get("traccia_sha256", ""),
                               access_last_modified=F.header(ra, "last-modified"))
                    if legacy:
                        _register_pilot(out, facts, ra, page, fetcher, visit, today, rules)
                    else:
                        for kind, u in subpage_links(facts):
                            rs = page(u, f"subpage:{kind}")
                            sp = {"kind": kind, "url": rs.get("finale") or u, "sha256": rs.get("sha256_corpo", ""),
                                  "trace_sha256": rs.get("traccia_sha256", ""), "facts": {}}
                            if ok(rs):
                                sp["facts"] = rules.page_facts(rs["_html"], sp["url"])
                            else:
                                st = rs.get("status")
                                sp.update(sha256="", technical=technical(rs),
                                          error=rs.get("skipped") or (f"http_{st}" if st else
                                                                      rs.get("errore") or "no_response"))
                                if sp["technical"]:  # FOIA-M3 anche al secondo livello
                                    visit.signal("subpage_error")
                                    if kind in OFFICE_FROM:
                                        sub_tech.append(kind)
                            out["subpages"].append(sp)
                        if out["subpages"]:
                            visit.signal("subpages_followed")
                        good = [s for s in out["subpages"] if s.get("sha256")]
                        merged, src = merge_facts(facts, {"url": final, "sha256": ra.get("sha256_corpo", "")}, good)
                        out.update(facts=merged, field_sources=src)
                        _register(out, merged, [("access", ra["_html"], final)] + seen[::-1], page, fetcher, visit,
                                  today, rules)
                        _forms(out, merged, fetcher, visit, rules)
                else:
                    out["access_link"] = acc
                    out["access_link_how"] = how  # provenienza del link anche quando la pagina non si legge
                    if technical(ra):
                        tech.append("access")
                    acc = ""
            out["access_found"] = bool(out["access_url"])
    else:
        out["not_decidable_reason"] = "no_at_section"
    if hasattr(rules, "outcome_detail") and not legacy:
        det = rules.outcome_detail(at_ok, bool(out["access_url"]), out["facts"])
        res, missing, out["outcome_reason"] = det["outcome"], det["missing"], det.get("reason", "")
    else:
        res, missing = rules.outcome(at_ok, bool(out["access_url"]), out["facts"])
    if not legacy:
        # FOIA-M3: un errore tecnico non è «non trovato» né «ufficio mancante». Al secondo livello conta una
        # sotto-pagina che poteva dare ufficio e recapito (OFFICE_FROM, merge_facts): con «non trovato» o «candidato»
        # quella pagina, se letta, poteva cambiare l'esito; con «conforme» no.
        sub = [f"subpage:{k}" for k in sub_tech]
        cand = getattr(rules, "OFFICE_MISSING_CANDIDATE", None)
        why = (tech + sub) if res == rules.NOT_FOUND else sub if res == cand else []
        if why:
            out["outcome_without_errors"] = res
            res, out["not_decidable_reason"] = rules.NOT_DECIDABLE, "technical_error:" + ",".join(why)
    out.update(outcome=res, missing_elements=missing,
               register_state=rules.register_state(bool(out["register_url"]), out["register_last"], today)
               if out["access_url"] else "")
    if (not legacy and out["register_state"] == getattr(rules, "REGISTER_STALE", None) and out.get("register_error")
            and out.get("register_source") == "page_text"):
        # «fermo» letto dal solo testo della pagina, con il file più recente non scaricato: non verificato
        out["register_state"] = rules.REGISTER_UNDATED
        visit.signal("register_stale_not_verified")
    f = out["facts"]
    if f.get("pec") or f.get("email"):  # recapito trovato (campo del pilota, letto dalla pagina interna)
        out.update(contact=(f.get("pec") or f.get("email"))[0], contact_source="at_access_page")
    else:
        out.update(contact=e.get("ipa_pec", ""), contact_source="ipa_pec" if e.get("ipa_pec") else "")
    ipa = e.get("ipa") or routing.ipa_context(pec=e.get("ipa_pec", ""))
    out["routing"] = routing.route(f, ipa, calibration)
    return out


# --- giri --------------------------------------------------------------------------------------------------

def run_dir(run_id: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}", run_id or ""):
        raise SystemExit(f"run_id non valido: {run_id!r}")
    return RUNS / run_id


def run_db_path(run_id: str) -> Path:
    """Base dati di un giro; per il pilota del 1/12 è `DB` (formato 0.1)."""
    legacy = WORK / f"{run_id}.sqlite"
    p = run_dir(run_id) / "foia.sqlite"
    return legacy if not p.exists() and legacy.exists() else p


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path, timeout=60, check_same_thread=False)
    c.execute("CREATE TABLE IF NOT EXISTS results(entity_id TEXT PRIMARY KEY, ts TEXT, data TEXT)")
    cols = {r[1] for r in c.execute("PRAGMA table_info(results)")}
    if "status" not in cols:
        c.execute("ALTER TABLE results ADD COLUMN status TEXT DEFAULT 'ok'")
    if "attempts" not in cols:
        c.execute("ALTER TABLE results ADD COLUMN attempts INTEGER DEFAULT 1")
    c.commit()
    return c


def load_results(run_id: str, include_errors: bool = False) -> list[dict]:
    p = run_db_path(run_id)
    if not p.exists():
        raise SystemExit(f"giro {run_id} senza base dati ({p})")
    c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    cols = {r[1] for r in c.execute("PRAGMA table_info(results)")}
    q = "SELECT data FROM results" + ("" if include_errors or "status" not in cols else " WHERE status = 'ok'")
    rows = [json.loads(d) for (d,) in c.execute(q + " ORDER BY entity_id")]
    c.close()
    return rows


def row_status(run_id: str) -> dict[str, int]:
    """Righe del giro per stato (`ok`, `error`): l'export dichiara quelle in errore, che non esporta."""
    p = run_db_path(run_id)
    if not p.exists():
        return {}
    c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    try:
        cols = {r[1] for r in c.execute("PRAGMA table_info(results)")}
        q = "SELECT status, COUNT(*) FROM results GROUP BY status" if "status" in cols else \
            "SELECT 'ok', COUNT(*) FROM results"
        return {s or "ok": n for s, n in c.execute(q)}
    finally:
        c.close()


def results() -> list[dict]:
    return load_results(DB.stem)


def read_manifest(run_id: str) -> dict:
    p = run_dir(run_id) / "manifest.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"run_id": run_id}


def write_manifest(run_id: str, m: dict) -> None:
    p = run_dir(run_id) / "manifest.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".part")
    tmp.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def cmd_universe(a) -> int:
    """Universo congelato del giro: enti del perimetro (sha256 del run.json di partenza), partenza AT con
    provenienza, contesto IPA e unità SFE."""
    d = run_dir(a.run_id)
    if (d / "entities.json").exists() and not a.force:
        raise SystemExit(f"{d}/entities.json esiste già (--force per rifarlo prima del giro)")
    approved = getattr(a, "full_run_approved", "") or ""
    if not a.entities_from and not approved.strip():
        raise SystemExit("universo senza --entities-from = giro completo, che aspetta il via di Fabio (D8): "
                         "serve --full-run-approved <riferimento alla decisione>")
    perim = Path(a.perimeter)
    run = json.loads(perim.read_text(encoding="utf-8"))
    ents = run["entities"]
    only = None
    if a.entities_from:
        only = [x["entity_id"] if isinstance(x, dict) else x
                for x in json.loads(Path(a.entities_from).read_text(encoding="utf-8"))]
        pos = {eid: i for i, eid in enumerate(only)}
        ents = sorted((x for x in ents if x["entity_id"] in pos), key=lambda x: pos[x["entity_id"]])
    ipa_p = Path(a.ipa) if a.ipa else latest("ipa/enti-*.csv")
    sfe_p = Path(a.sfe) if a.sfe else latest("ipa/sfe-*/unita-organizzative-sfe.csv")
    ipa = ipa_index(ipa_p) if ipa_p else {}
    units = sfe_units(sfe_p, {x["entity_id"] for x in ents})
    recipes = recipes_index(Path(a.discovery)) if a.discovery else {}
    out = []
    for x in ents:
        url, src = start_for(x, recipes.get(x["entity_id"]))
        i = ipa.get(x["entity_id"], {})
        ctx = routing.ipa_context(i.get("ipa_code", ""), i.get("pec", ""), i.get("pecs", []),
                                  units.get(x["entity_id"], []))
        out.append({"entity_id": x["entity_id"], "name": x["name"], "category": x.get("category", ""),
                    "region": x.get("region", ""), "platform": x.get("platform", ""),
                    "autonomous": bool(x.get("autonomous")), "at_status": (x.get("at") or {}).get("status", ""),
                    "start_url": url, "start_source": src, "ipa_pec": i.get("pec", ""), "ipa": ctx})
    d.mkdir(parents=True, exist_ok=True)
    (d / "entities.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    m = {"run_id": a.run_id, "created": now(), "pipeline_version": FLOW, "rules_method": R.METHOD,
         "status": "draft", "published": False,
         "perimeter": {"path": str(perim.relative_to(ROOT)) if perim.is_relative_to(ROOT) else str(perim),
                       "sha256": sha256_file(perim), "run_id": run.get("run_id", ""),
                       "generated": run.get("generated", ""), "method_version": run.get("method_version", "")},
         "ipa": {"path": str(ipa_p), "sha256": sha256_file(ipa_p)} if ipa_p else {},
         "sfe": {"path": str(sfe_p), "sha256": sha256_file(sfe_p)} if sfe_p else {},
         "discovery": {"path": str(a.discovery), "recipes": len(recipes)} if a.discovery else {},
         "entities_from": ({"path": str(a.entities_from), "sha256": sha256_file(Path(a.entities_from)),
                            "requested": len(only), "found": len(out)} if only is not None else None),
         "full_run_approved": approved.strip() if not a.entities_from else "",
         "entities": len(out), "start_sources": dict(Counter((e["start_source"] or "none").split(":")[0]
                                                             for e in out)),
         "limits": {"pages": F.MAX_PAGES, "docs": F.MAX_DOCS, "bytes": F.MAX_BYTES, "block_days": F.BLOCK_DAYS},
         "code": code_state()}
    write_manifest(a.run_id, m)
    print(f"{len(out)} enti -> {d}/entities.json; partenze {m['start_sources']}")
    return 0


def _save(c: sqlite3.Connection, lock: threading.Lock, eid: str, res: dict, status: str) -> None:
    with lock:
        prev = c.execute("SELECT attempts FROM results WHERE entity_id = ?", (eid,)).fetchone()
        c.execute("INSERT OR REPLACE INTO results(entity_id, ts, data, status, attempts) VALUES (?,?,?,?,?)",
                  (eid, res.get("measured") or now(), json.dumps(res, ensure_ascii=False), status,
                   (prev[0] or 0) + 1 if prev else 1))
        c.commit()


def cmd_run(a) -> int:
    """Giro dal server (ripartibile): misura gli enti senza esito e riprova quelli in errore (fino a 3 volte)."""
    d = run_dir(a.run_id)
    if not (d / "entities.json").exists():
        raise SystemExit(f"manca {d}/entities.json: prima `universe --run-id {a.run_id}`")
    lockf = open(d / "run.lock", "w")
    try:
        fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit(f"giro {a.run_id} già in corso")
    ents = json.loads((d / "entities.json").read_text(encoding="utf-8"))
    c = connect(d / "foia.sqlite")
    state = {eid: (st, n) for eid, st, n in c.execute("SELECT entity_id, status, attempts FROM results")}
    todo = [e for e in ents if e["entity_id"] not in state
            or (state[e["entity_id"]][0] != "ok" and (state[e["entity_id"]][1] or 0) < MAX_ATTEMPTS)]
    if a.limit:
        todo = todo[:a.limit]
    m = read_manifest(a.run_id)
    m.setdefault("runs", []).append({"started": now(), "todo": len(todo), "workers": a.workers,
                                     "pipeline_version": FLOW, "rules_method": R.METHOD, "code": code_state()})
    write_manifest(a.run_id, m)
    print(f"{now()} foia run {a.run_id}: {len(todo)} da misurare ({len(state)} con una riga)", flush=True)
    fetcher = F.LiveFetcher(Pacer(job="foia"), F.HostBlocks(), a.run_id, block_signal=getattr(R, "host_block_signal", None))
    groups: dict[str, list] = defaultdict(list)
    for e in todo:
        groups[R.host(e.get("start_url")) or e["entity_id"]].append(e)
    lock, n = threading.Lock(), [0]

    def work(es):
        for e in es:
            try:
                res, st = measure(e, fetcher, run_id=a.run_id), "ok"
            except Exception as exc:  # noqa: BLE001 - errore del codice: riga in errore, mai un esito
                res, st = {"entity_id": e["entity_id"], "status": FOIA_ERROR, "measured": now(), "run_id": a.run_id,
                           "error": f"{type(exc).__name__}: {exc}"[:500], "pipeline_version": FLOW}, "error"
            _save(c, lock, e["entity_id"], res, st)
            with lock:
                n[0] += 1
                if n[0] % 20 == 0:
                    print(f"{now()} {n[0]}/{len(todo)}", flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        list(ex.map(work, groups.values()))
    st = dict(Counter(s for (s,) in c.execute("SELECT status FROM results")))
    done = len(ents) == sum(st.values()) and not st.get("error")
    m = read_manifest(a.run_id)
    m["runs"][-1].update(ended=now(), status_counts=st)
    if done:
        m["finished"] = now()
        (d / "finished").write_text(m["finished"] + "\n", encoding="utf-8")
    write_manifest(a.run_id, m)
    print(f"{now()} fatto: {st}{' (giro completo)' if done else ''}", flush=True)
    lockf.close()
    return 0


def load_rules(ref: str):
    """Modulo delle regole com'era in un commit git (per il replay «con le regole vecchie»)."""
    src = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:visibilita_pa/products/foia/rules.py"],
                         capture_output=True, text=True, check=True).stdout
    spec = importlib.util.spec_from_loader(f"foia_rules_{re.sub(r'[^A-Za-z0-9]', '_', ref)}", loader=None)
    mod = importlib.util.module_from_spec(spec)
    exec(compile(src, f"rules.py@{ref}", "exec"), mod.__dict__)  # noqa: S102 - codice del repo stesso
    return mod


def cmd_replay(a) -> int:
    """Replay offline di un giro dalle pagine archiviate: stesso flusso, nessuna richiesta di rete. Scrive solo in un
    giro di replay (`kind: replay`): mai nel giro sorgente né in un giro misurato. L'instradamento (`routing.py`)
    usa le regole del codice corrente anche con `--rules-ref` (dichiarato nel report: `routing_rules`)."""
    flow = PILOT_FLOW if a.flow == "pilot" else FLOW
    out_run = a.out_run or f"{a.run}-replay-{'pilot' if flow == PILOT_FLOW else 'pipeline'}"
    d = run_dir(out_run)
    if out_run == a.run:
        raise SystemExit("--out-run coincide con --run: il replay non riscrive il giro sorgente")
    if (d / "entities.json").exists() or ((d / "manifest.json").exists()
                                          and read_manifest(out_run).get("kind") != "replay"):
        raise SystemExit(f"{d} è un giro misurato, non un replay: scegli un altro --out-run")
    src = load_results(a.run, include_errors=False)
    rules = load_rules(a.rules_ref) if a.rules_ref else R
    code = code_state()
    rules_commit = resolve_ref(a.rules_ref) if a.rules_ref else code.get("commit", "")
    rules_dirty = [] if a.rules_ref else [x for x in code.get("dirty") or [] if x.endswith("foia/rules.py")]
    legacy_src = any(not s.get("trace_sha256") for r in src for s in r.get("steps") or [])
    index = None
    if legacy_src:
        hosts = {F.host_of(s.get("url", "")) for r in src for s in r.get("steps") or []}
        hosts |= {F.host_of(r.get("start_url", "")) for r in src}
        print(f"{now()} indice URL dell'archivio per {len(hosts)} host...", flush=True)
        index = F.UrlIndex.build(hosts={h for h in hosts if h})
    ents = []
    ipa_p = Path(a.ipa) if a.ipa else latest("ipa/enti-*.csv")
    ipa = ipa_index(ipa_p) if ipa_p else {}
    if a.with_units:
        sfe_p = latest("ipa/sfe-*/unita-organizzative-sfe.csv")
        units = sfe_units(sfe_p, {r["entity_id"] for r in src})
    else:
        units = {}
    for r in src:
        i = ipa.get(r["entity_id"], {})
        base = {k: r[k] for k in ("entity_id", "name", "category", "region", "platform", "stratum", "autonomous",
                                  "at_status", "start_url", "start_source", "ipa_pec") if k in r}
        base["ipa"] = r.get("ipa") or routing.ipa_context(i.get("ipa_code", ""), r.get("ipa_pec") or i.get("pec", ""),
                                                          i.get("pecs", []), units.get(r["entity_id"], []))
        ents.append((base, r))
    c = connect(d / "foia.sqlite")
    c.execute("DELETE FROM results")
    c.commit()
    fetcher, lock = F.ReplayFetcher(index), threading.Lock()
    same = Counter()
    diffs = []
    for base, r in ents:
        e = {**base, "_recorded": r.get("steps") or []}
        try:
            res, st = measure(e, fetcher, rules=rules, flow=flow, started=F.parse_iso(r["measured"]),
                              run_id=out_run), "ok"
        except Exception as exc:  # noqa: BLE001
            res, st = {"entity_id": e["entity_id"], "status": FOIA_ERROR, "measured": r.get("measured"),
                       "error": f"{type(exc).__name__}: {exc}"[:500]}, "error"
        _save(c, lock, e["entity_id"], res, st)
        for k in ("outcome", "register_state", "access_url", "evidence_sha256"):
            if res.get(k) == r.get(k):
                same[k] += 1
        if res.get("outcome") != r.get("outcome"):
            diffs.append({"entity_id": r["entity_id"], "before": r.get("outcome"), "after": res.get("outcome"),
                          "reason": res.get("not_decidable_reason", ""), "access_url": res.get("access_url", ""),
                          "access_link": res.get("access_link", "")})
    after = [json.loads(dd) for (dd,) in c.execute("SELECT data FROM results")]
    steps = [s for x in after for s in x.get("steps") or []]
    subs = [(x["entity_id"], s) for x in after for s in x.get("subpages") or []]
    n = len(ents)
    rep = {"source_run": a.run, "replay_run": out_run, "flow": flow, "rules_ref": a.rules_ref or "working tree",
           "rules_commit": rules_commit, "rules_dirty": rules_dirty, "rules_method": rules.METHOD,
           "routing_rules": f"rules.py del codice corrente ({code.get('commit', '')[:12]}"
                            f"{', modificato' if code.get('dirty') else ''}), non --rules-ref",
           "code": code, "created": now(), "entities": n,
           "identical": {k: same[k] for k in ("outcome", "register_state", "access_url", "evidence_sha256")},
           "steps": len(steps), "steps_archived": sum(1 for s in steps if s.get("trace_sha256") or s.get("body_sha256")),
           "steps_not_archived": sum(1 for s in steps if s.get("skipped") == "not_archived"),
           "subpages": {"listed": len(subs), "read": sum(1 for _, s in subs if s.get("sha256")),
                        "not_archived": sum(1 for _, s in subs if s.get("error") == "not_archived"),
                        "technical_error": sum(1 for _, s in subs if s.get("technical")),
                        "entities_with_unread": len({e for e, s in subs if not s.get("sha256")}),
                        "not_archived_by_kind": dict(Counter(s["kind"] for _, s in subs
                                                             if s.get("error") == "not_archived"))},
           "not_decidable_reasons": dict(Counter(
               re.match(r"[^:]*(?::[^:,]*)?", x.get("not_decidable_reason") or x.get("outcome_reason") or "").group(0)
               for x in after if x.get("outcome") == R.NOT_DECIDABLE)),
           "register_states": dict(Counter(x.get("register_state") or "" for x in after)),
           "outcomes_before": dict(Counter(r.get("outcome") for _, r in ents)),
           "outcomes_after": dict(Counter(x.get("outcome") for x in after)),
           "diffs": diffs}
    (d / "replay-report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    write_manifest(out_run, {"run_id": out_run, "created": now(), "kind": "replay", "source_run": a.run,
                             "pipeline_version": flow, "rules_method": rules.METHOD, "rules_ref": rep["rules_ref"],
                             "rules_commit": rules_commit, "rules_dirty": rules_dirty,
                             "routing_rules": rep["routing_rules"], "code": code,
                             "entities": n, "status": "draft", "published": False})
    print(json.dumps({k: v for k, v in rep.items() if k != "diffs"}, ensure_ascii=False, indent=1))
    print(f"diffs di esito: {len(diffs)} (in {d}/replay-report.json)")
    return 0


def cmd_status(a) -> int:
    p = run_db_path(a.run)
    c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    cols = {r[1] for r in c.execute("PRAGMA table_info(results)")}
    rows = c.execute("SELECT " + ("status" if "status" in cols else "'ok'") + ", data FROM results").fetchall()
    st = Counter(s for s, _ in rows)
    oc = Counter(json.loads(d).get("outcome", "") for s, d in rows if s == "ok")
    m = read_manifest(a.run)
    print(json.dumps({"run_id": a.run, "entities": m.get("entities"), "rows": len(rows), "status": dict(st),
                      "outcomes": dict(oc), "finished": m.get("finished", "")}, ensure_ascii=False, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--n", type=int, default=200)
    s.add_argument("--seed", default="foia-2026-12")
    s.add_argument("--perimeter", default=str(RUN_JSON))
    s.add_argument("--out", default="")
    s = sub.add_parser("universe")
    s.add_argument("--run-id", required=True)
    s.add_argument("--perimeter", default=str(RUN_JSON))
    s.add_argument("--entities-from", default="")
    s.add_argument("--ipa", default="")
    s.add_argument("--sfe", default="")
    s.add_argument("--discovery", default=str(DISCOVERY))
    s.add_argument("--force", action="store_true")
    s.add_argument("--full-run-approved", default="",
                   help="riferimento al via di Fabio (D8): obbligatorio senza --entities-from (giro completo)")
    s = sub.add_parser("run")
    s.add_argument("--run-id", required=True)
    s.add_argument("--workers", type=int, default=8)
    s.add_argument("--limit", type=int, default=0)
    s = sub.add_parser("replay")
    s.add_argument("--run", required=True)
    s.add_argument("--out-run", default="")
    s.add_argument("--flow", choices=["pilot", "pipeline"], default="pipeline")
    s.add_argument("--rules-ref", default="")
    s.add_argument("--ipa", default="")
    s.add_argument("--with-units", action="store_true")
    s = sub.add_parser("status")
    s.add_argument("--run", required=True)
    a = ap.parse_args(argv)
    return {"sample": cmd_sample, "universe": cmd_universe, "run": cmd_run, "replay": cmd_replay,
            "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
