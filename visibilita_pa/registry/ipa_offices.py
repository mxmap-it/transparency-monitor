"""Articolazioni con codice fiscale proprio di enti già in IndicePA (decisione di Fabio del 1/12/2026,
decisions/office-aggregation-2026-12-01.md).

Molte stazioni appaltanti ANAC/AUSA hanno un codice fiscale loro ma sono uffici di un ente che è già in IPA:
reparti delle Forze armate (Ministero della Difesa), comandi dei Carabinieri, Questure e reparti della Polizia di
Stato, Prefetture, comandi dei Vigili del fuoco, uffici giudiziari… Questi CF si **aggregano all'ente IPA di
appartenenza** e non sono mai enti a sé.

Fonti, in ordine:
1. **SFE di IndicePA** (dataset `unita-organizzative-che-ricevono-fatture-elettroniche`): ogni unità organizzativa
   che riceve fatture elettroniche ha il CF usato per la fatturazione (`Codice_fiscale_sfe`) e l'ente IPA di cui fa
   parte (`Codice_IPA`, `Codice_fiscale_ente`). Se `Codice_fiscale_sfe` è diverso dal CF dell'ente, il CF è
   un'articolazione di quell'ente: `match = ipa_sfe`.
2. **Eccezioni riviste a mano** (`office_overrides.csv` accanto a questo modulo), solo per CF che SFE non conosce.
   Ogni riga ha un motivo. `action = aggregate` aggrega (`match = override`); `action = separate` registra un
   candidato esaminato e respinto (resta ente a sé). Una ricerca per nome può solo proporre candidati: la scelta
   è sempre fatta a mano e scritta nel file.

Un CF che è esso stesso un ente IPA (nel dump «enti» usato per il perimetro) non si aggrega mai.

**Autonomia (0.2, decisione di Fabio del 1/12/2026).** Un ufficio con autonomia propria, cioè con un sito
istituzionale proprio e quindi una sezione AT propria, oppure che per legge dovrebbe averla, è un **ente a sé**
qualunque cosa dicano SFE o IPA. Nelle eccezioni la colonna `autonomy = autonomous` prevale anche su SFE; ogni riga
ha la base (`basis`: norma o sezione AT trovata) e la fonte (`source`). L'ente autonomo tiene CIG e AT propri, non
si aggrega e resta collegato all'ente di cui faceva parte (`autonomy = autonomous` nella mappa), che lo mostra come
«ente autonomo collegato».
**Corpi e Forze armate (0.3, decisione di Fabio del 1/12 sera).** Un ente autonomo può avere articolazioni proprie:
Guardia costiera e Vigili del fuoco sono **un** ente autonomo per corpo; Esercito, Marina e Aeronautica sono enti
autonomi separati dal Ministero della Difesa. Le loro unità sono righe `action = aggregate`, `autonomy = office` con
`parent_cf` = CF dell'ente autonomo (senza codice IPA): prevalgono su SFE e si sommano al corpo o alla forza, non al
ministero.
**Regole (indicepa-expand-extension-0.5, decisione dell'agente su delega di Fabio del 1/12/2026 sera).** Le
articolazioni decise da regole riproducibili (host del file L.190, denominazione per tipo di ufficio, anagrafe MIM…)
stanno in `office_rules.csv`, stesso formato delle eccezioni più `rule_id` e `confidence`; le scrive
`tools/indicepa_expand/pruning/run.py`. Un CF non può stare in entrambi i file (`read_overrides` di tutti e due lo
rifiuta). Decisione: `decisions/indicepa-expand-pruning-2026-12-01.md`.
Il modulo legge solo codici e denominazioni: nessun nome di persona, nessuna casella di posta.
"""
from __future__ import annotations

import csv
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

MATCH_SFE = "ipa_sfe"
MATCH_OVERRIDE = "override"
MATCHES = (MATCH_SFE, MATCH_OVERRIDE)
ACTION_AGGREGATE = "aggregate"
ACTION_SEPARATE = "separate"
ACTIONS = (ACTION_AGGREGATE, ACTION_SEPARATE)
AUTONOMY_OFFICE = "office"
AUTONOMY_AUTONOMOUS = "autonomous"
AUTONOMIES = (AUTONOMY_OFFICE, AUTONOMY_AUTONOMOUS)

OVERRIDES = Path(__file__).with_name("office_overrides.csv")
RULES = Path(__file__).with_name("office_rules.csv")
OVERRIDE_COLUMNS = ["office_cf", "office_name", "action", "autonomy", "group", "parent_ipa_code", "parent_cf",
                    "parent_name", "reason", "basis", "source"]
RULE_COLUMNS = OVERRIDE_COLUMNS + ["rule_id", "confidence"]
COLUMNS = ["office_cf", "office_name", "parent_ipa_code", "parent_cf", "parent_name", "match", "source", "autonomy",
           "group", "basis", "rule_id", "confidence"]


@dataclass(frozen=True)
class OfficeLink:
    office_cf: str
    office_name: str      # descrizione della UO in SFE, o denominazione ANAC per le eccezioni
    parent_ipa_code: str
    parent_cf: str
    parent_name: str
    match: str            # ipa_sfe | override
    source: str           # «SFE <Codice_uni_uo>», il motivo dell'eccezione o le prove dell'autonomia
    autonomy: str = AUTONOMY_OFFICE   # office: si aggrega; autonomous: ente a sé collegato all'ente
    group: str = ""       # per gli autonomi: corpo o rete di cui fanno parte (es. Guardia costiera)
    basis: str = ""       # per gli autonomi: base dell'autonomia (norma o sezione AT propria)
    rule_id: str = ""     # regola di office_rules.csv che ha deciso la riga (vuoto: SFE o eccezione rivista)
    confidence: str = ""  # livello dato dalla regola (vuoto: dal tipo di abbinamento)

    def row(self) -> dict:
        return asdict(self)


def _cf(v) -> str:
    return (v or "").strip().upper()


def read_ipa_entities(path: Path) -> dict[str, tuple[str, str]]:
    """{CF dell'ente: (Codice_IPA, Denominazione_ente)} dal dump IPA «enti» (le altre colonne si ignorano)."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {_cf(r["Codice_fiscale_ente"]): (r["Codice_IPA"].strip(), r["Denominazione_ente"].strip())
                for r in csv.DictReader(f) if _cf(r.get("Codice_fiscale_ente"))}


def read_sfe(path: Path) -> tuple[dict[str, OfficeLink], dict[str, set[str]]]:
    """({CF articolazione: OfficeLink}, {CF ambiguo: codici IPA}) dal dataset SFE (CSV del datastore CKAN).

    Le righe con `Codice_fiscale_sfe` uguale al CF dell'ente sono l'ente stesso e si saltano. Un CF che SFE
    attribuisce a più enti IPA è ambiguo e non si aggrega. Tra più UO dello stesso ente vale la prima per
    `Codice_uni_uo` (ordine stabile)."""
    by_cf: dict[str, list[dict]] = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            office, parent = _cf(r.get("Codice_fiscale_sfe")), _cf(r.get("Codice_fiscale_ente"))
            if not office or not parent or office == parent:
                continue
            by_cf.setdefault(office, []).append(r)
    links, ambiguous = {}, {}
    for office, rows in by_cf.items():
        parents = {r["Codice_IPA"].strip() for r in rows}
        if len(parents) > 1:
            ambiguous[office] = parents
            continue
        r = min(rows, key=lambda r: r.get("Codice_uni_uo") or "")
        links[office] = OfficeLink(office, (r.get("Descrizione_uo") or "").strip(), r["Codice_IPA"].strip(),
                                   _cf(r["Codice_fiscale_ente"]), (r.get("Denominazione_ente") or "").strip(),
                                   MATCH_SFE, f"SFE {(r.get('Codice_uni_uo') or '').strip()}")
    return links, ambiguous


def read_overrides(path: Path = OVERRIDES, *more: Path) -> list[dict]:
    """Righe delle eccezioni (e, se dati, di altri file nello stesso formato, es. office_rules.csv). Un CF compare
    una volta sola in tutti i file."""
    rows = []
    for p in (path, *more):
        if p and Path(p).exists():
            with open(p, encoding="utf-8", newline="") as f:
                rows += list(csv.DictReader(f))
    seen = Counter(_cf(r.get("office_cf")) for r in rows)
    dup = sorted(cf for cf, n in seen.items() if n > 1)
    if dup:
        raise ValueError(f"CF in più righe delle eccezioni o delle regole: {' '.join(dup)}")
    for r in rows:
        if (r.get("autonomy") or "") not in ("",) + AUTONOMIES:
            raise ValueError(f"{path}: autonomia sconosciuta {r.get('autonomy')!r} per {r.get('office_cf')}")
        if r.get("autonomy") == AUTONOMY_AUTONOMOUS:
            if r.get("action") != ACTION_SEPARATE:
                raise ValueError(f"{path}: un ente autonomo ha action=separate ({r.get('office_cf')})")
            if not ((r.get("basis") or "").strip() and (r.get("source") or "").strip()):
                raise ValueError(f"{path}: manca la base o la fonte dell'autonomia per {r.get('office_cf')}")
        if r.get("action") not in ACTIONS:
            raise ValueError(f"{path}: azione sconosciuta {r.get('action')!r} per {r.get('office_cf')}")
        if not (r.get("reason") or "").strip():
            raise ValueError(f"{path}: manca il motivo per {r.get('office_cf')}")
        if r["action"] == ACTION_AGGREGATE and not r.get("parent_cf"):
            raise ValueError(f"{path}: manca l'ente di appartenenza per {r.get('office_cf')}")
    return rows


def _source(r: dict) -> str:
    """Fonte di una riga `aggregate` nella mappa: il motivo dell'eccezione; per le righe delle regole, motivo e prova
    per riga (la colonna `source` di office_rules.csv)."""
    reason = (r.get("reason") or "").strip()
    if (r.get("rule_id") or "").strip() and (r.get("source") or "").strip():
        return f"{reason} — {r['source'].strip()}"
    return reason


def build(sfe: dict[str, OfficeLink], overrides: list[dict],
          ipa_entities: dict[str, tuple[str, str]]) -> tuple[dict[str, OfficeLink], dict]:
    """(mappa {CF: OfficeLink}, resoconto). L'autonomia (`autonomy = autonomous`) prevale su tutto; poi SFE vince
    sulle eccezioni; nessun ente IPA aggregato. Gli autonomi restano nella mappa con `autonomy = autonomous`."""
    links: dict[str, OfficeLink] = {}
    rep = {"sfe_offices": len(sfe), "skipped_ipa_entity": [], "override_shadowed_by_sfe": [],
           "override_aggregate": 0, "override_separate": [], "override_parent_mismatch": [],
           "autonomous": [], "autonomous_overruling_sfe": []}
    by_code = {code: (cf, name) for cf, (code, name) in ipa_entities.items()}
    autonomous = {_cf(r["office_cf"]): r for r in overrides if r.get("autonomy") == AUTONOMY_AUTONOMOUS}
    for cf, r in sorted(autonomous.items()):
        if cf in ipa_entities:
            rep["skipped_ipa_entity"].append(cf)  # già ente IPA a sé: niente da fare
            continue
        s = sfe.get(cf)
        code = (r.get("parent_ipa_code") or "").strip() or (s.parent_ipa_code if s else "")
        pcf, pname = by_code.get(code, ("", ""))
        links[cf] = OfficeLink(cf, (r.get("office_name") or (s.office_name if s else "")).strip(), code, pcf, pname,
                               MATCH_OVERRIDE, r["source"].strip(), AUTONOMY_AUTONOMOUS, (r.get("group") or "").strip(),
                               r["basis"].strip(), (r.get("rule_id") or "").strip(), (r.get("confidence") or "").strip())
        rep["autonomous"].append(cf)
        if s:
            rep["autonomous_overruling_sfe"].append(cf)
    # articolazioni di un ente autonomo (corpo, forza armata): prevalgono su SFE (0.3)
    members = {_cf(r["office_cf"]): r for r in overrides if r.get("action") == ACTION_AGGREGATE
               and _cf(r.get("parent_cf")) in autonomous}
    rep["autonomous_members"] = []
    for cf, r in sorted(members.items()):
        if cf in ipa_entities or cf in autonomous:
            rep["skipped_ipa_entity"].append(cf)
            continue
        head = links.get(_cf(r["parent_cf"]))
        links[cf] = OfficeLink(cf, (r.get("office_name") or (sfe[cf].office_name if cf in sfe else "")).strip(), "",
                               _cf(r["parent_cf"]), head.office_name if head else (r.get("parent_name") or "").strip(),
                               MATCH_OVERRIDE, _source(r), AUTONOMY_OFFICE,
                               (r.get("group") or "").strip(), "", (r.get("rule_id") or "").strip(),
                               (r.get("confidence") or "").strip())
        rep["autonomous_members"].append(cf)
    for cf, link in sfe.items():
        if cf in autonomous or cf in members:
            continue
        if cf in ipa_entities:
            rep["skipped_ipa_entity"].append(cf)
            continue
        links[cf] = link
    for r in overrides:
        cf = _cf(r["office_cf"])
        if cf in autonomous or cf in members:
            continue
        if cf in sfe:
            rep["override_shadowed_by_sfe"].append(cf)
            continue
        if cf in ipa_entities:
            rep["skipped_ipa_entity"].append(cf)
            continue
        if r["action"] == ACTION_SEPARATE:
            rep["override_separate"].append(cf)
            continue
        code = r["parent_ipa_code"].strip()
        if by_code.get(code, ("",))[0] != _cf(r["parent_cf"]):
            rep["override_parent_mismatch"].append(cf)  # ente non in IPA o CF diverso: non si aggrega
            continue
        links[cf] = OfficeLink(cf, (r.get("office_name") or "").strip(), code, _cf(r["parent_cf"]),
                               by_code[code][1], MATCH_OVERRIDE, _source(r),
                               rule_id=(r.get("rule_id") or "").strip(), confidence=(r.get("confidence") or "").strip())
        rep["override_aggregate"] += 1
    rep["offices"] = sum(1 for lk in links.values() if lk.autonomy == AUTONOMY_OFFICE)
    return links, rep


def write_map(path: Path, links: dict[str, OfficeLink]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        w.writeheader()
        for cf in sorted(links):
            w.writerow(links[cf].row())


def load_map(path: Path | None) -> dict[str, OfficeLink]:
    """La mappa scritta da tools/build_office_map.py; vuota se il file manca (nessuna aggregazione)."""
    if not path or not Path(path).exists():
        return {}
    with open(path, encoding="utf-8", newline="") as f:
        return {r["office_cf"]: OfficeLink(**{k: r.get(k) or (AUTONOMY_OFFICE if k == "autonomy" else "")
                                              for k in COLUMNS}) for r in csv.DictReader(f)}


def parents_in(links: dict[str, OfficeLink], entities: set[str]) -> dict[str, str]:
    """{CF articolazione: CF dell'ente} limitato agli enti di `entities` (es. il perimetro del Monitor); gli enti
    autonomi non si aggregano."""
    return {cf: lk.parent_cf for cf, lk in links.items()
            if lk.autonomy == AUTONOMY_OFFICE and lk.parent_cf in entities and cf not in entities}


def members_of(links: dict[str, OfficeLink]) -> dict[str, list[str]]:
    """{CF ente autonomo: [CF delle sue articolazioni]} (corpi, forze armate)."""
    auto = {cf for cf, lk in links.items() if lk.autonomy == AUTONOMY_AUTONOMOUS}
    out: dict[str, list[str]] = {}
    for cf, lk in sorted(links.items()):
        if lk.autonomy == AUTONOMY_OFFICE and lk.parent_cf in auto:
            out.setdefault(lk.parent_cf, []).append(cf)
    return out


def offices_only(links: dict[str, OfficeLink]) -> dict[str, OfficeLink]:
    return {cf: lk for cf, lk in links.items() if lk.autonomy == AUTONOMY_OFFICE}


def autonomous_by_parent(links: dict[str, OfficeLink], entities: set[str]) -> dict[str, list[OfficeLink]]:
    """{CF dell'ente: [enti autonomi collegati]} per gli enti di `entities`."""
    out: dict[str, list[OfficeLink]] = {}
    for cf, lk in sorted(links.items()):
        if lk.autonomy == AUTONOMY_AUTONOMOUS and lk.parent_cf in entities:
            out.setdefault(lk.parent_cf, []).append(lk)
    return out
