"""Instradamento delle richieste di accesso civico (foia-pipeline-0.1, METODO «Accesso civico: pipeline»).

Funzioni pure, senza rete, testate a tabella (tests/test_foia_routing.py). Recepiscono le regole G2-G5 e ENT-R34
della specifica di accessociviconline (docs/spec/06-mappatura-enti.md § 4) e la catena del piano FOIA:
ufficio dedicato > ufficio indicato > URP > PEC IPA.

- **Tipo d'ufficio** (`office_type`): quello delle regole (`facts["office_type"]`, `rules.office_type`):
  `dedicated`, `urp`, `protocol`, `rpct`, `other`, `not_indicated`.
- **Catena dell'accesso generalizzato:**
  1. `dedicated_office`: ufficio dedicato con PEC indicata in AT (G2);
  2. `indicated_office`: altro ufficio indicato in AT con PEC (G3);
  3. `urp`: PEC dell'URP indicato in AT o di un'unità organizzativa IPA che si chiama URP (G4);
  4. `ipa_pec`: domicilio digitale principale in IPA (G5);
  5. `not_routable`: nessuna fonte (per esempio enti autonomi fuori IPA senza PEC accettabile).
- **ENT-R34.** Una PEC trovata in AT si accetta se coincide con una PEC IPA dell'ente o di una sua unità
  organizzativa (dataset SFE). Altrimenti serve una confidenza tarata ≥ 0,7 sul gold set; senza taratura il
  candidato resta come alternativa con `needs_review` e la catena prosegue.
- **AOO (G4b).** Non ancora: il dataset delle AOO non è in locale (limite dichiarato).
- **Accesso semplice.** Recapito del RPCT dalla pagina se c'è, altrimenti la PEC IPA «alla c.a. del RPCT».

Nessun nome di persona: solo ruoli e caselle funzionali.
"""
from __future__ import annotations

from visibilita_pa.products.foia import rules as R

OFFICE_TYPES = R.OFFICE_TYPES if hasattr(R, "OFFICE_TYPES") else (
    "dedicated", "urp", "protocol", "rpct", "other", "not_indicated")
RULES = ("dedicated_office", "indicated_office", "urp", "ipa_pec", "not_routable")
CONFIDENCE_MIN = getattr(R, "ROUTING_MIN_CONFIDENCE", 0.7)  # ENT-R52 di accessociviconline


def office_type(name: str, mailbox: str = "") -> str:
    """Tipo d'ufficio dalle regole d'estrazione (`rules.office_type`), per i fatti che non lo portano già."""
    return R.office_type(name, mailbox)


def norm(addr: str) -> str:
    return (addr or "").strip().strip(".").lower()


def ipa_context(ipa_code: str = "", pec: str = "", pecs=(), units=()) -> dict:
    """Contesto IPA dell'ente: domicilio digitale principale, tutte le PEC dell'ente, unità organizzative
    [{"code", "name", "pecs"}] dal dataset SFE."""
    return {"ipa_code": ipa_code, "pec": norm(pec), "pecs": sorted({norm(p) for p in (*pecs, pec) if p}),
            "units": [{"code": u.get("code", ""), "name": u.get("name", ""),
                       "pecs": sorted({norm(p) for p in u.get("pecs") or [] if p})} for u in units]}


def ipa_match(pec: str, ipa: dict) -> str:
    """"entity" o "unit" se la PEC è una PEC IPA dell'ente o di una sua unità (ENT-R34), altrimenti ""."""
    p = norm(pec)
    if not p or not ipa:
        return ""
    if p in (ipa.get("pecs") or []) or p == ipa.get("pec"):
        return "entity"
    if any(p in u.get("pecs", []) for u in ipa.get("units") or []):
        return "unit"
    return ""


def _confidence(rule: str, calibration: dict | None):
    v = (calibration or {}).get(rule)
    return float(v) if isinstance(v, (int, float)) else None


def route(facts: dict | None, ipa: dict | None, calibration: dict | None = None) -> dict:
    """Instradamento consigliato per l'accesso generalizzato (e semplice) di un ente.

    `facts`: fatti della pagina dell'accesso civico (rules.page_facts, eventualmente uniti alle sotto-pagine);
    `ipa`: `ipa_context(...)`; `calibration`: precisione tarata sul gold set per regola (0-1), facoltativa."""
    f, ipa = facts or {}, ipa or {}
    otype = (f.get("office_type") if f.get("office_name") else "") or office_type(f.get("office_name", ""))
    at_pecs = [norm(p) for p in f.get("pec") or [] if p]
    cands = []
    if at_pecs and otype == "dedicated":
        cands.append(("dedicated_office", at_pecs[0], "at_access_page"))
    elif at_pecs and otype in ("other", "protocol", "rpct"):
        cands.append(("indicated_office", at_pecs[0], "at_access_page"))
    elif at_pecs and otype == "urp":
        cands.append(("urp", at_pecs[0], "at_access_page"))
    for u in ipa.get("units") or []:
        if office_type(u.get("name", "")) == "urp" and u.get("pecs"):
            cands.append(("urp", u["pecs"][0], "ipa_unit"))
            break
    tried, chosen = [], None
    for rule, pec, source in cands:
        match = ipa_match(pec, ipa) if source == "at_access_page" else "unit"
        conf = _confidence(rule, calibration)
        accepted = bool(match) or (conf is not None and conf >= CONFIDENCE_MIN)
        tried.append({"rule": rule, "contact": pec, "source": source, "ipa_match": match, "confidence": conf,
                      "accepted": accepted})
        if accepted and chosen is None:
            chosen = tried[-1]
    if chosen is None and ipa.get("pec"):
        chosen = {"rule": "ipa_pec", "contact": ipa["pec"], "source": "ipa_pec", "ipa_match": "entity",
                  "confidence": None, "accepted": True}
    if chosen is None:
        chosen = {"rule": "not_routable", "contact": "", "source": "", "ipa_match": "", "confidence": None,
                  "accepted": False}
    rpct = norm((f.get("rpct") or {}).get("contact", ""))
    simple = ({"rule": "rpct_contact", "contact": rpct} if rpct else
              {"rule": "ipa_pec_rpct", "contact": ipa.get("pec", "")} if ipa.get("pec") else
              {"rule": "not_routable", "contact": ""})
    return {"office_type": otype, "rule": chosen["rule"], "contact": chosen["contact"],
            "contact_source": chosen["source"], "ipa_match": chosen["ipa_match"],
            "confidence": chosen["confidence"],
            "needs_review": any(not c["accepted"] for c in tried),
            "candidates": [c for c in tried if c is not chosen], "simple_access": simple}
