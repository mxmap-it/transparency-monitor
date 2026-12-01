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
Il modulo legge solo codici e denominazioni: nessun nome di persona, nessuna casella di posta.
"""
from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path

MATCH_SFE = "ipa_sfe"
MATCH_OVERRIDE = "override"
MATCHES = (MATCH_SFE, MATCH_OVERRIDE)
ACTION_AGGREGATE = "aggregate"
ACTION_SEPARATE = "separate"
ACTIONS = (ACTION_AGGREGATE, ACTION_SEPARATE)

OVERRIDES = Path(__file__).with_name("office_overrides.csv")
OVERRIDE_COLUMNS = ["office_cf", "office_name", "action", "parent_ipa_code", "parent_cf", "parent_name", "reason"]
COLUMNS = ["office_cf", "office_name", "parent_ipa_code", "parent_cf", "parent_name", "match", "source"]


@dataclass(frozen=True)
class OfficeLink:
    office_cf: str
    office_name: str      # descrizione della UO in SFE, o denominazione ANAC per le eccezioni
    parent_ipa_code: str
    parent_cf: str
    parent_name: str
    match: str            # ipa_sfe | override
    source: str           # «SFE <Codice_uni_uo>» oppure il motivo dell'eccezione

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


def read_overrides(path: Path = OVERRIDES) -> list[dict]:
    if not path or not Path(path).exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if r.get("action") not in ACTIONS:
            raise ValueError(f"{path}: azione sconosciuta {r.get('action')!r} per {r.get('office_cf')}")
        if not (r.get("reason") or "").strip():
            raise ValueError(f"{path}: manca il motivo per {r.get('office_cf')}")
        if r["action"] == ACTION_AGGREGATE and not (r.get("parent_ipa_code") and r.get("parent_cf")):
            raise ValueError(f"{path}: manca l'ente di appartenenza per {r.get('office_cf')}")
    return rows


def build(sfe: dict[str, OfficeLink], overrides: list[dict],
          ipa_entities: dict[str, tuple[str, str]]) -> tuple[dict[str, OfficeLink], dict]:
    """(mappa {CF articolazione: OfficeLink}, resoconto). SFE vince sulle eccezioni; nessun ente IPA aggregato."""
    links: dict[str, OfficeLink] = {}
    rep = {"sfe_offices": len(sfe), "skipped_ipa_entity": [], "override_shadowed_by_sfe": [],
           "override_aggregate": 0, "override_separate": [], "override_parent_mismatch": []}
    for cf, link in sfe.items():
        if cf in ipa_entities:
            rep["skipped_ipa_entity"].append(cf)
            continue
        links[cf] = link
    by_code = {code: (cf, name) for cf, (code, name) in ipa_entities.items()}
    for r in overrides:
        cf = _cf(r["office_cf"])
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
                               by_code[code][1], MATCH_OVERRIDE, r["reason"].strip())
        rep["override_aggregate"] += 1
    rep["offices"] = len(links)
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
        return {r["office_cf"]: OfficeLink(**{k: r[k] for k in COLUMNS}) for r in csv.DictReader(f)}


def parents_in(links: dict[str, OfficeLink], entities: set[str]) -> dict[str, str]:
    """{CF articolazione: CF dell'ente} limitato agli enti di `entities` (es. il perimetro del Monitor)."""
    return {cf: lk.parent_cf for cf, lk in links.items() if lk.parent_cf in entities and cf not in entities}
