"""Registro delle versioni di metodo (W1-14; gap OPS-12 e PUBLIC-17 del piano docs/MEASUREMENT-GOAL-2026-12.md).

Una sola tabella (`COMPONENTS`) dice, per ogni componente di misura o di classificazione:
- la famiglia delle sue versioni nel Registro delle revisioni di METODO.md (es. `at-map` per `at-map-0.3`);
- dove il codice dichiara la versione (`locators`, letti con `ast` senza importare i moduli: nessun effetto collaterale,
  nessuna dipendenza pesante);
- la sezione di METODO.md che la descrive;
- se la versione entra nel `method_version` del Monitor (`monitor`).

**Versione corrente** di una famiglia = la più alta registrata in METODO.md (regola in testa a METODO: ogni
cambiamento arriva con una riga nel registro). Le costanti del codice devono coincidere con essa: lo verifica
`tests/test_versions.py` nelle due direzioni (codice → METODO: ogni versione dichiarata nel codice è registrata;
METODO → codice: il codice dichiara l'ultima versione registrata). Le differenze già note stanno in `KNOWN`, con il
pacchetto che le chiude; nei test diventano xfail (non stretti: un pacchetto parallelo che le corregge non rompe la
suite, e `report()` segnala la voce da togliere).

**method_version di un run** (invariance-0.2, correzione della verifica di W1-14). La versione corrente serve al codice
e ai run nuovi, non ai dati già misurati. Un run del Monitor dichiara:
- per i dati misurati (`MEASURED`: mappa AT, PVL livelli 0 e 1, controprova, imbuto) la versione scritta dai suoi
  ingressi (summary e manifest dei run di misura), anche se il registro è andato avanti;
- per le regole applicate al build (uffici, link scritti male, TLS, albo, stato «confermato da casa») la versione
  registrata alla data del build, che è quella del codice che lo costruisce.
Lo calcola `run_method_version()`. `monitor_method_version()` (tutte correnti) vale solo per il dummy e per un run i cui
ingressi sono misurati col codice di oggi: un run con dati di novembre non si etichetta con versioni che non li hanno
prodotti (correzione del critico §5 C).

Esclusioni dichiarate (`excluded`): componenti fermi per decisione di Fabio (RUP: nessuna comunicazione, 1/12/2026).
Non sono «mancanti»: il registro li elenca a parte.

Uso:
    from visibilita_pa.core import versions
    versions.current("at-map")             # 'at-map-0.3'
    versions.monitor_method_version()      # versioni correnti dei componenti del Monitor (dummy, run nuovi)
    versions.run_method_version(["pvl-L1-0.2", "at-map-0.2"], as_of="2026-12-01")  # run con dati già misurati
    versions.report()                      # righe per componente, con stato ok / known / drift / excluded
CLI: `python -m visibilita_pa.core.versions [--json]`.
"""
from __future__ import annotations

import ast
import json
import re
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
METODO = ROOT / "METODO.md"
CORE = "core"  # famiglia delle versioni senza prefisso (1.0.0 … 1.3.0): titolo di METODO.md
SEPARATOR = " · "  # separatore delle versioni nel method_version del Monitor (run.json)


@dataclass(frozen=True)
class Component:
    key: str                          # famiglia (codice inglese, uguale al prefisso delle versioni)
    label: str                        # etichetta italiana
    locators: tuple[str, ...] = ()    # "percorso::NOME" | "percorso::dict:chiave" | "percorso::json:chiave"
    section: str = ""                 # frammento del titolo della sezione di METODO.md
    monitor: bool = False             # entra nel method_version del Monitor
    excluded: str = ""                # esclusione dichiarata (motivo): mai «mancante»
    note: str = ""


COMPONENTS: tuple[Component, ...] = (
    Component(CORE, "Metodo AT 1.x (sonde, esito, regola dei 3 giorni)",
              ("visibilita_pa/products/at/outcome.py::VERSIONE", "visibilita_pa/core/probes/checks.py::VERSIONE"),
              section="Metodo — versione"),
    Component("at-map", "Mappa AT e indicizzabilità delle sezioni",
              ("visibilita_pa/products/at/map.py::METHOD", "visibilita_pa/products/at/indexability.py::METHOD"),
              section="Metodo AT — mappa e indicizzabilità", monitor=True),
    Component("pvl", "PVL livello 0 (avvisi e link nel mirror ANAC)",
              ("visibilita_pa/products/pvl/level0.py::METHOD",), section="Metodo PVL — livello 0", monitor=True),
    Component("exemptions", "Esenzioni PVL (famiglie E1-E15)",
              ("visibilita_pa/products/pvl/exemptions.py::METHOD",
               "visibilita_pa/products/pvl/exemptions.py::EXEMPTIONS_METHOD"),
              note="la costante METHOD è composta: pvl-0.1+exemptions-0.1"),
    Component("pvl-L1", "PVL livello 1 (raggiungibilità C2-C4)", ("visibilita_pa/products/pvl/level1.py::METHOD",),
              section="Metodo PVL — livello 1, raggiungibilità", monitor=True),
    Component("pvl-L2", "PVL livello 2 (C5 link all'atto, C6 documenti presenti; solo campione)",
              ("visibilita_pa/products/pvl/level2.py::METHOD",), section="Metodo PVL — livello 2"),
    Component("pvl-L3", "PVL livello 3 (indicatore C8: robots.txt, meta robots, X-Robots-Tag; solo campione)",
              ("visibilita_pa/products/pvl/level3.py::METHOD",), section="Metodo PVL — livello 3"),
    Component("residential-countercheck", "Controprova residenziale",
              ("tools/residential/countercheck.py::METHOD",), section="Controprova residenziale", monitor=True),
    Component("office-aggregation", "Articolazioni di enti IPA (aggregazione al padre)",
              section="Articolazioni di enti IPA", monitor=True),
    Component("legacy-govit", "Domini .gov.it scaduti, link scritti male, host interni",
              ("tools/legacy_govit.py::dict:method",), section="Domini .gov.it scaduti", monitor=True),
    Component("tls-aia", "Catena TLS incompleta (AIA)", section="Catena TLS incompleta", monitor=True),
    Component("at-discovery", "Imbuto di scoperta AT dalla home", ("visibilita_pa/products/at/discovery.py::METHOD",),
              section="Scoperta della sezione AT dalla home", monitor=True),
    Component("at-tls", "Sezioni AT con certificato TLS non valido (lette oltre il certificato)",
              ("tools/at/tls_sections.py::METHOD",), section="Sezioni AT con certificato TLS non valido", monitor=True),
    Component("at-browser", "Sezioni respinte ai client automatici ma aperte da Chrome (prova dell'imbuto)",
              ("tools/at/browser_sections.py::METHOD",), section="Sezioni respinte a ogni client automatico",
              monitor=True),
    Component("at-confirm", "Imbuto di conferma dei negativi AT (D7)", ("tools/at/confirm_negatives.py::METHOD",),
              section="Imbuto di conferma dei negativi AT"),
    Component("llm-site", "Sito istituzionale chiesto alle LLM per gli enti senza sito in IndicePA",
              ("tools/llm_countersearch/run.py::SITE_METHOD",), section="Sito istituzionale chiesto alle LLM"),
    Component("albo", "Albo pretorio (perimetro del verdetto AT)",
              ("visibilita_pa/products/at/rules.py::ALBO_RULE_VERSION",), monitor=True),
    Component("pvl-home-check", "Stato «confermato da casa» degli URL PVL",
              ("visibilita_pa/products/pvl/home_check.py::METHOD",), monitor=True),
    Component("confidence", "Scala di confidenza e doppia statistica (decisions/confidence-0.1.md; D1 e D2 del 2/12)",
              ("visibilita_pa/core/confidence.py::VERSION",), section="Scala di confidenza e doppia statistica",
              note="approvata da Fabio con D1 (2/12); la versione viaggia in run.json come confidence_version"),
    Component("foia", "Accesso civico (dalla foia-0.2; il pilota era foia-pilot-0.1)",
              ("visibilita_pa/products/foia/rules.py::METHOD",), section="Accesso civico"),
    Component("foia-pipeline", "Accesso civico: pipeline, replay, instradamento ed export",
              ("visibilita_pa/products/foia/fetch.py::PIPELINE",), section="Accesso civico: pipeline"),
    Component("ops-pace", "Ritmo per IP e slot del tunnel condivisi fra processi",
              ("visibilita_pa/core/pacing.py::PACING_VERSION", "visibilita_pa/core/tunnel.py::TUNNEL_VERSION",
               "tools/ops/blacklist_check.py::METHOD"), section="Ritmo e tunnel condivisi"),
    Component("evidence-index", "Indice delle prove dell'archivio (sha256 del corpo → traccia, URL, run)",
              ("visibilita_pa/core/evidence.py::INDEX_VERSION",), section="Indice delle prove"),
    Component("indicepa-expand-extension", "Estensione di IndicePA",
              ("tools/indicepa_expand/export_extension.py::METHOD_VERSION",), section="Estensione di IndicePA"),
    Component("indicepa-enriched", "IndicePA arricchito (rilascio mensile, issue #4)",
              ("tools/indicepa_enriched/build.py::METHOD",), section="IndicePA arricchito"),
    Component("invariance", "Fixture d'invarianza sui dati reali", ("tests/fixture/invariance/manifest.json::json:version",),
              section="Invarianza, coerenza e registro delle versioni"),
    Component("rup-regex", "Estrazione del RUP (METODO-RUP.md)", ("visibilita_pa/products/pvl/rup.py::EXTRACTOR_VERSION",),
              excluded="RUP fuori misura: nessuna comunicazione per decisione di Fabio (1/12/2026); METODO-RUP.md "
                       "«prototipo da fare»"),
)
BY_KEY = {c.key: c for c in COMPONENTS}

# Componenti del Monitor misurati da un run proprio: in un run del Monitor vale la versione scritta dai loro ingressi
# (summary o manifest), non quella corrente. Gli altri componenti `monitor` sono regole applicate al build da
# make_real_data (aggregazione degli uffici, link scritti male, catena TLS, albo, stato «confermato da casa»).
MEASURED = frozenset({"at-map", "pvl", "pvl-L1", "residential-countercheck", "at-discovery"})

# Famiglie che compaiono in METODO.md senza un componente di codice, con il motivo (non sono «mancanti»).
DOCUMENT_ONLY = {
    "probe": "PROBING-METHOD.md probe-0.1: bozza, non in vigore",
    "foia-pilot": "pilota dell'accesso civico (foia-pilot-0.1, 200 enti): la famiglia prosegue come `foia`",
}

# Righe del registro che non sono versioni (regole e revisioni di pagina): si accettano così come sono.
NON_VERSION_ROWS = {
    "pvl-L1-campione": "regola di campionamento per modello (5/11/2026)",
    "dashboard R1.4": "revisione R1.4 delle dashboard (1/12/2026)",
}

# Differenze note fra codice, METODO e uscite (id → (pacchetto che le chiude, nota)). Id:
#   code:<famiglia>:<locator>          la costante del codice non è la versione corrente
#   unregistered:<versione>            versione usata nel codice o in un'uscita ma assente dal registro
#   no_constant:<famiglia>             il codice non dichiara la versione (non viaggia negli esiti)
#   heading:<famiglia>                 il titolo della sezione di METODO cita una versione vecchia
#   monitor:<file>                     method_version scritto a mano, non letto da questo registro
#   fallback:<file>                    method_version di un run pubblicato preso dal titolo di METODO.md
KNOWN: dict[str, tuple[str, str]] = {
    "code:core:visibilita_pa/core/probes/checks.py::VERSIONE":
        ("W2-6", "le sonde dichiarano 1.2.1 (measure.py la scrive in ogni misura); la 1.3.0 ha cambiato solo la "
                 "conferma: va scritto in METODO o allineato"),
    "code:at-map:visibilita_pa/products/at/indexability.py::METHOD":
        ("W2-2", "indexability.py dichiara at-map-0.2, map.py la versione corrente"),
    "no_constant:office-aggregation":
        ("W2-6", "nessuna costante nel codice (registry/ipa_offices.py, tools/build_office_map.py)"),
    "no_constant:tls-aia":
        ("W2-6", "nessuna costante nel codice (core/tls_aia.py)"),
    "heading:at-map": ("W2-6", "il titolo della sezione principale cita at-map-0.2 (le sottosezioni nuove citano la "
                               "versione corrente)"),
    "monitor:tools/make_dummy_data.py":
        ("W1-13", "il dummy dichiara il metodo 1.2.1"),
    "fallback:scripts/publish_run.sh":
        ("W1-11", "se il summary non dice «metodo», publish_run.sh scrive nel manifest la versione del titolo di "
                  "METODO.md (famiglia core, AT 1.x): sbagliata per ogni run che non è AT 1.x (PUBLIC-17)"),
}

# File che scrivono un method_version del Monitor: (locator, modo). `inputs` = run con dati già misurati: il valore va
# calcolato con run_method_version() (un letterale è sempre una differenza, perché gli ingressi cambiano da un run
# all'altro); `current` = dummy: le versioni correnti (letterale uguale a monitor_method_version() o calcolato).
MONITOR_LITERALS = {
    "tools/make_real_data.py": ("tools/make_real_data.py::dict:method_version&confidence_version", "inputs"),
    "tools/make_dummy_data.py": ("tools/make_dummy_data.py::dict:method_version&confidence_version", "current"),
}

# Script di pubblicazione che, senza «metodo» nel summary, ripiega sulla versione del titolo di METODO.md.
PUBLISH_SCRIPT = "scripts/publish_run.sh"

RX_VERSION = re.compile(r"^(?:(?P<family>[A-Za-z][A-Za-z0-9-]*?)-)?(?P<number>\d+(?:\.\d+)*(?:-[a-z]+)?)$")
RX_HEADING_VERSION = re.compile(r"versione\s+([A-Za-z0-9][A-Za-z0-9.+-]*[A-Za-z0-9])")
RX_TABLE_HEADER = re.compile(r"^\|\s*versione\s*\|\s*data\s*\|\s*cambiamento\s*\|\s*$")


# --- parsing delle versioni -----------------------------------------------------------------------

def clean(raw: str) -> str:
    """Versione senza note fra parentesi: «at-map-0.2 (regole 1/12)» → «at-map-0.2»."""
    return re.sub(r"\s*\(.*?\)\s*$", "", (raw or "").strip()).strip()


def split_version(version: str) -> tuple[str, str] | None:
    """(famiglia, numero) di una versione semplice, None se non è una versione. «1.3.0» → («core», «1.3.0»)."""
    m = RX_VERSION.match(clean(version))
    if not m:
        return None
    return (m.group("family") or CORE), m.group("number")


def parts(value: str) -> list[str]:
    """Versioni contenute in un valore composto: «pvl-0.1+exemptions-0.1», «at-map-0.3 · pvl-0.1 · …»."""
    out = []
    for chunk in re.split(r"\s*(?:\+|·)\s*", clean(value or "")):
        chunk = clean(chunk)
        if chunk:
            out.append(chunk)
    return out


def order_key(number: str) -> tuple:
    base, _, suffix = number.partition("-")
    nums = tuple(int(x) for x in base.split("."))
    return nums + ((0,) if suffix else (1,))


def family_of(version: str) -> str:
    s = split_version(version)
    return s[0] if s else ""


# --- METODO.md --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Row:
    raw: str
    version: str
    family: str
    date: str
    change: str
    table: str  # titolo della sezione che contiene la tabella


def registry_rows(text: str) -> list[Row]:
    """Righe di tutte le tabelle «| versione | data | cambiamento |» di METODO.md."""
    rows: list[Row] = []
    heading, in_table = "", False
    for line in text.splitlines():
        if line.startswith("#"):
            heading, in_table = line.lstrip("#").strip(), False
            continue
        if RX_TABLE_HEADER.match(line):
            in_table = True
            continue
        if in_table:
            if not line.startswith("|"):
                in_table = False
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 3 or set(cells[0]) <= {"-", " ", ":"}:
                continue
            raw = cells[0]
            v = clean(raw)
            rows.append(Row(raw, v, family_of(v), cells[1], " | ".join(cells[2:]), heading))
    return rows


def headings(text: str) -> list[tuple[str, str]]:
    """(titolo, versione) delle sezioni di METODO.md che dichiarano «versione X» nel titolo."""
    out = []
    for line in text.splitlines():
        if line.startswith("#"):
            m = RX_HEADING_VERSION.search(line)
            if m:
                out.append((line.lstrip("#").strip(), m.group(1)))
    return out


def title_version(text: str) -> str:
    """Versione nel titolo di METODO.md (la legge anche scripts/publish_run.sh)."""
    first = text.splitlines()[0] if text else ""
    m = re.search(r"versione (\d+\.\d+\.\d+)", first)
    return m.group(1) if m else ""


@lru_cache(maxsize=4)
def _metodo(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def metodo_text(path: Path | None = None) -> str:
    return _metodo(str(path or METODO))


def registered(path: Path | None = None) -> dict[str, list[Row]]:
    """{famiglia: righe} del registro (righe che non sono versioni escluse)."""
    out: dict[str, list[Row]] = {}
    for r in registry_rows(metodo_text(path)):
        if r.family:
            out.setdefault(r.family, []).append(r)
    return out


def registered_versions(path: Path | None = None) -> set[str]:
    return {r.version for rows in registered(path).values() for r in rows}


def current(key: str, path: Path | None = None, as_of: str | None = None) -> str:
    """Versione corrente della famiglia `key`: la più alta registrata in METODO.md ('' se non registrata). Con `as_of`
    (AAAA-MM-GG) la più alta registrata entro quella data: la versione in vigore quando un run è stato costruito."""
    rows = [r for r in registered(path).get(key) or [] if not as_of or r.date <= as_of]
    if not rows:
        return ""
    best = max(rows, key=lambda r: order_key(split_version(r.version)[1]))
    return best.version


def monitor_components() -> list[Component]:
    return [c for c in COMPONENTS if c.monitor]


def monitor_method_version(path: Path | None = None) -> str:
    """Versioni CORRENTI dei componenti `monitor`, nell'ordine della tabella: method_version del dummy e di un run i
    cui ingressi sono tutti misurati col codice di oggi. Per un run con dati già misurati: run_method_version().
    Un componente senza riga nel registro resta fuori (e `report()` lo segnala)."""
    return SEPARATOR.join(v for v in (current(c.key, path) for c in monitor_components()) if v)


def run_method_version(inputs=(), as_of: str | None = None, path: Path | None = None) -> tuple[str, list[str]]:
    """method_version di un run del Monitor e problemi trovati.

    `inputs`: le versioni dichiarate dagli ingressi del run (summary e manifest dei run di misura, anche composte:
    «pvl-0.1+exemptions-0.1»). Per ogni componente `monitor`, nell'ordine della tabella:
    - dato misurato (`MEASURED`): la versione del suo ingresso; se nessun ingresso la dichiara il run non usa quel dato
      e il componente resta fuori;
    - regola applicata al build: la versione registrata entro `as_of` (data del build, AAAA-MM-GG; None = oggi).
    Problemi: una versione senza riga nel registro, un componente con ingressi di versioni diverse, una regola del
    build senza versione registrata a quella data. Le versioni degli ingressi fuori dal Monitor (es. exemptions) si
    controllano ma non entrano nel valore."""
    reg = registered_versions(path)
    keys = {c.key for c in monitor_components()}
    declared: dict[str, str] = {}
    problems: list[str] = []
    for raw in inputs:
        for p in parts(raw or ""):
            fam = family_of(p)
            if not fam:
                problems.append(f"«{p}» non è una versione")
                continue
            if p not in reg:
                problems.append(f"{p}: nessuna riga nel registro di METODO.md")
            if fam not in keys:
                continue
            if declared.setdefault(fam, p) != p:
                problems.append(f"{fam}: ingressi con versioni diverse ({declared[fam]}, {p})")
    out = []
    for c in monitor_components():
        if c.key in declared:
            out.append(declared[c.key])
        elif c.key not in MEASURED:
            v = current(c.key, path, as_of)
            if v:
                out.append(v)
            else:
                problems.append(f"{c.key}: nessuna versione registrata entro {as_of or 'oggi'}")
    return SEPARATOR.join(out), problems


# --- costanti del codice ------------------------------------------------------------------------------

DYNAMIC = "<dynamic>"  # valore calcolato (es. letto da questo registro): non è un letterale da confrontare


def _docstring_nodes(tree: ast.AST) -> set[int]:
    ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant):
                ids.add(id(body[0].value))
    return ids


def read_locator(locator: str, root: Path | None = None) -> list[str]:
    """Valori dichiarati dal codice in `locator`. [] se il file o il nome mancano; DYNAMIC se il valore non è un
    letterale. Forme: «file::NOME» (assegnazione a livello di modulo), «file::dict:chiave» (valori della chiave in
    ogni dict letterale del file; «dict:chiave&altra» solo nei dict che hanno anche «altra»), «file::json:chiave»
    (chiave di primo livello di un JSON)."""
    rel, _, what = locator.partition("::")
    p = (root or ROOT) / rel
    if not p.exists():
        return []
    if what.startswith("json:"):
        try:
            v = json.loads(p.read_text(encoding="utf-8")).get(what[5:])
        except (ValueError, AttributeError):
            return []
        return [v] if isinstance(v, str) else []
    tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
    if what.startswith("dict:"):
        key, _, sibling = what[5:].partition("&")
        out = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Dict):
                keys = {k.value for k in node.keys if isinstance(k, ast.Constant)}
                if sibling and sibling not in keys:
                    continue
                for k, v in zip(node.keys, node.values):
                    if isinstance(k, ast.Constant) and k.value == key:
                        out.append(v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else DYNAMIC)
        return list(dict.fromkeys(out))
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        for t in targets:
            if isinstance(t, ast.Name) and t.id == what:
                v = node.value
                return [v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else DYNAMIC]
    return []


def code_versions(root: Path | None = None) -> dict[str, dict[str, list[str]]]:
    """{famiglia: {locator: [valori]}} per ogni componente."""
    return {c.key: {loc: read_locator(loc, root) for loc in c.locators} for c in COMPONENTS}


# --- confronto ------------------------------------------------------------------------------------

@dataclass
class Finding:
    id: str
    kind: str          # code | unregistered | no_constant | heading | monitor | excluded
    component: str
    status: str        # ok | known | drift | excluded
    found: str = ""
    expected: str = ""
    owner: str = ""
    note: str = ""
    extra: dict = field(default_factory=dict)


def _status(fid: str, ok: bool) -> tuple[str, str, str]:
    if ok:
        return ("resolved" if fid in KNOWN else "ok"), *(KNOWN.get(fid) or ("", ""))
    if fid in KNOWN:
        return "known", *KNOWN[fid]
    return "drift", "", ""


def check(root: Path | None = None, metodo: Path | None = None) -> list[Finding]:
    """Tutti i confronti fra codice, METODO e method_version del Monitor. Stato `resolved` = voce di KNOWN ormai
    allineata: va tolta da KNOWN."""
    root = root or ROOT
    text = metodo_text(metodo or (root / "METODO.md"))
    reg = {}
    for r in registry_rows(text):
        if r.family:
            reg.setdefault(r.family, []).append(r)
    versions_set = {r.version for rows in reg.values() for r in rows}

    def cur(k):
        rows = reg.get(k) or []
        return max(rows, key=lambda r: order_key(split_version(r.version)[1])).version if rows else ""

    out: list[Finding] = []
    for c in COMPONENTS:
        if c.excluded:
            vals = [v for loc in c.locators for v in read_locator(loc, root)]
            out.append(Finding(f"excluded:{c.key}", "excluded", c.key, "excluded", ", ".join(vals), "", "", c.excluded))
            continue
        fid = f"no_constant:{c.key}"
        st, owner, note = _status(fid, bool(c.locators))
        out.append(Finding(fid, "no_constant", c.key, st, ", ".join(c.locators), "", owner, note))
        for loc in c.locators:
            for v in read_locator(loc, root):
                if v == DYNAMIC:  # calcolato (es. letto da questo registro): allineato per costruzione
                    fid = f"code:{c.key}:{loc}"
                    st, owner, note = _status(fid, True)
                    out.append(Finding(fid, "code", c.key, st, v, cur(c.key), owner, note))
                    continue
                for p in parts(v):
                    fam = family_of(p)
                    fid = f"unregistered:{p}"
                    st, owner, note = _status(fid, p in versions_set)
                    out.append(Finding(fid, "unregistered", c.key, st, p, "riga nel registro", owner, note,
                                       {"locator": loc}))
                    if fam == c.key:
                        fid = f"code:{c.key}:{loc}"
                        exp = cur(fam)
                        st, owner, note = _status(fid, not exp or p == exp)
                        out.append(Finding(fid, "code", c.key, st, p, exp, owner, note, {"locator": loc}))
    for heading, v in headings(text):
        fam = family_of(v)
        if not fam:
            continue
        fid = f"heading:{fam}"
        exp = cur(fam)
        st, owner, note = _status(fid, not exp or v == exp)
        out.append(Finding(fid, "heading", fam, st, v, exp, owner, note, {"heading": heading}))
    for fam in sorted(reg):
        if fam not in BY_KEY and fam not in DOCUMENT_ONLY:
            out.append(Finding(f"family:{fam}", "family", fam, "drift", cur(fam), "un componente in COMPONENTS"))
    want = [cur(c.key) for c in monitor_components() if cur(c.key)]
    for rel, (loc, mode) in MONITOR_LITERALS.items():
        for v in read_locator(loc, root):
            for p in ([] if v == DYNAMIC else parts(v)):
                fid = f"unregistered:{p}"
                st, owner, note = _status(fid, p in versions_set)
                out.append(Finding(fid, "unregistered", "monitor", st, p, "riga nel registro", owner, note,
                                   {"locator": loc}))
            fid = f"monitor:{rel}"
            if mode == "inputs":
                ok, exp = v == DYNAMIC, "calcolato con run_method_version() dagli ingressi del run"
            else:
                ok, exp = v == DYNAMIC or parts(v) == want, SEPARATOR.join(want)
            st, owner, note = _status(fid, ok)
            out.append(Finding(fid, "monitor", "monitor", st, v, exp, owner, note, {"mode": mode}))
    fb = publish_fallback(root)
    if fb is not None:
        fid = f"fallback:{PUBLISH_SCRIPT}"
        st, owner, note = _status(fid, not fb)
        out.append(Finding(fid, "fallback", "publish", st, "titolo di METODO.md" if fb else "nessun ripiego",
                           "method_version dichiarato dal run (summary o manifest)", owner, note))
    # una voce con più occorrenze (es. due titoli della stessa famiglia) è risolta solo se lo sono tutte
    still = {f.id for f in out if f.status in ("known", "drift")}
    for f in out:
        if f.status == "resolved" and f.id in still:
            f.status = "ok"
    seen = {f.id for f in out}
    for fid, (owner, note) in KNOWN.items():
        if fid not in seen and not fid.startswith("monitor:"):
            out.append(Finding(fid, "known_stale", fid.split(":")[1], "resolved", "", "", owner,
                               "voce di KNOWN che non compare più: va tolta"))
    return out


def publish_fallback(root: Path | None = None) -> bool | None:
    """True se lo script di pubblicazione legge METODO.md e usa `summary.get("metodo", <ripiego>)`: un run senza
    «metodo» nel summary riceverebbe la versione del titolo (AT 1.x). None se lo script non c'è."""
    p = (root or ROOT) / PUBLISH_SCRIPT
    if not p.exists():
        return None
    t = p.read_text(encoding="utf-8")
    return bool("METODO.md" in t and re.search(r"\.get\(\s*[\"']metodo[\"']\s*,", t))


def report(root: Path | None = None) -> list[dict]:
    return [f.__dict__ for f in check(root)]


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    rows = check()
    if "--json" in argv:
        print(json.dumps([f.__dict__ for f in rows], ensure_ascii=False, indent=1))
    else:
        order = {"drift": 0, "resolved": 1, "known": 2, "excluded": 3, "ok": 4}
        for f in sorted(rows, key=lambda f: (order.get(f.status, 9), f.component, f.id)):
            if f.status == "ok":
                continue
            print(f"{f.status:9} {f.id}: trovato «{f.found}», atteso «{f.expected}»"
                  + (f" [{f.owner}] {f.note}" if f.owner or f.note else ""))
        n = {s: sum(1 for f in rows if f.status == s) for s in order}
        print(f"monitor_method_version: {monitor_method_version()}")
        print("; ".join(f"{k} {v}" for k, v in n.items()))
    return 1 if any(f.status == "drift" for f in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
