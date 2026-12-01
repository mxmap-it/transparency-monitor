"""Famiglia «non PA»: società quotate per strumenti diversi dalle azioni, enti di diritto privato non societari, ordini
professionali; segnalazioni da rivedere.

- `listed_instruments` (R02): MEF 2023 «Emittente Strumenti Quotati» = SI e nessuna «controllata da una quotata» →
  società quotata (TUSP art. 2 c.1 lett. p) → `listed_company`, livello candidato (il MEF non dà la data di
  emissione). Restano incluse e segnalate (`listed_public_service_review`) le quotate che gestiscono servizi pubblici
  affidati dalle PA secondo il MEF (CAD art. 2 c.2 lett. b): SEA, AGSM AIM, TEA, Dolomiti Energia Holding.
- `private_law_body_mef` (R03): fondazioni e associazioni incluse solo per il test di controllo societario del MEF:
  il CAD art. 2 c.2 lett. c riguarda solo le società → `private_law_body` (non incluse in IPA; restano nel perimetro
  AT del Monitor, la regola vale solo per questo export). Restano incluse e segnalate
  (`private_body_public_service_review`) quelle che gestiscono servizi alla persona (CAD lett. b).
- Enti nell'elenco ISTAT S13 2026 (tabella rivista `istat_s13_matches.csv`): restano sempre inclusi.
- Ordini professionali: `professional_order_merged` (R05, collegi IPASVI confluiti nell'OPI interprovinciale
  Firenze Pistoia), `professional_order_in_ipa` (R08, federazione già in IPA con un altro CF),
  `professional_order_include` (R09, ordine di Parma assente da IPA: da includere).
- segnalazione `minority_control_review`: controllo dichiarato da una minoranza delle PA socie con quota pubblica
  diretta al massimo del 50% (verifica a mano: socio privato di maggioranza?).
La regola R01 (controllate da quotate) è respinta dal verificatore e non si applica.
"""
from __future__ import annotations

import re
from collections import defaultdict

from .common import Ctx, Decision, ROOT, read_csv

REG = ROOT / "visibilita_pa" / "registry" / "pruning"
NOCTRL = ("", "nessuno", "nessun controllo")
LISTED_REVIEW = {"00826040156": "gestore aeroportuale (servizio pubblico: CAD art. 2 c.2 lett. b)",
                 "00215120239": "servizi affidati dalle PA secondo il MEF (rifiuti)",
                 "01838280202": "servizi affidati dalle PA secondo il MEF (rifiuti e gas)",
                 "01614640223": "servizi affidati dalle PA secondo il MEF"}
PRIVATE_REVIEW = {"98133500177": "assistenza residenziale", "01209290293": "assistenza residenziale",
                  "05250240289": "servizi agli anziani", "00565610128": "istruzione (scuole dell'infanzia)",
                  "02046660359": "assistenza sociale", "94613920159": "assistenza sanitaria"}
ORDERS_MERGED = {
    "80013000478": ("ciifp", "AUSA: Collegio provinciale IPASVI di Pistoia; in IPA ciifp (CF 94270640488) «Ordine delle "
                             "professioni infermieristiche interprovinciale Firenze Pistoia», categoria C14, registrato "
                             "in AUSA dal 9/10/2017 (accorpamento del 2017; poi L. 3/2018 art. 4, collegi → ordini)"),
    "80022510483": ("ciifp", "AUSA: Collegio IPASVI della provincia di Firenze; in IPA ciifp (CF 94270640488), "
                             "categoria C14, registrato in AUSA dal 9/10/2017 (accorpamento del 2017)"),
}
ORDERS_IN_IPA = {"06764380728": ("frdodafp", "stessa denominazione in IPA: frdodafp (CF 93069740723), categoria C14, "
                                             "sede a Bari; il CF ANAC ha il formato di una partita IVA")}
ORDERS_INCLUDE = {"80013510344": "denominazione «Ordine dei dottori agronomi e dei dottori forestali»: ente pubblico "
                                 "non economico (art. 2-bis c.2 lett. a d.lgs. 33/2013), IPA categoria C14; codice "
                                 "ufficio del CF = 034 (Parma); in IPA ci sono gli ordini di Piacenza, Reggio Emilia, "
                                 "Modena, Bologna, Ferrara, Ravenna e Forlì-Cesena-Rimini, non quello di Parma"}


def _num(s: str) -> float:
    try:
        return float((s or "").replace(",", "."))
    except ValueError:
        return 0.0


def agg(rows: list[dict]) -> dict:
    per_pa = defaultdict(float)
    for r in rows:
        per_pa[r["Amministrazione Codice Fiscale"]] = max(per_pa[r["Amministrazione Codice Fiscale"]],
                                                          _num(r["Quota partecipazione diretta (%)"]))
    ctrl = {r["Amministrazione Codice Fiscale"] for r in rows if r["Tipo controllo"].strip().lower() not in NOCTRL}
    none = {r["Amministrazione Codice Fiscale"] for r in rows
            if r["Tipo controllo"].strip().lower() in ("nessuno", "nessun controllo")}
    return {
        "forma": sorted({r["Partecipata Forma Giuridica"] for r in rows})[0],
        "quot_strum": any(r["Emittente Strumenti Quotati"] == "SI" for r in rows),
        "ctrl_quotata": any(r.get("Società controllata da una quotata") == "SI"
                            or r.get("Società controllata da una quotata dichiarata") == "SI" for r in rows),
        "raw_sum": sum(_num(r["Quota partecipazione diretta (%)"]) for r in rows),
        "n_pa": len(per_pa), "n_ctrl_pa": len(ctrl), "n_none_pa": len(none),
        "gal": any(r.get("GAL") == "SI" for r in rows),
        "ctrl_types": sorted({r["Tipo controllo"].strip() for r in rows if r["Tipo controllo"].strip().lower() not in NOCTRL}),
    }


def mef_ev(d: dict) -> str:
    return (f"MEF 2023 forma «{d['forma']}»; quota pubblica diretta {d['raw_sum']:.2f}%; PA rispondenti {d['n_pa']}; "
            f"PA con controllo dichiarato {d['n_ctrl_pa']}; PA «nessun controllo» {d['n_none_pa']}")


def run(ctx: Ctx) -> list[Decision]:
    s13 = {r["cf"]: r for r in read_csv(REG / "istat_s13_matches.csv")}
    out = []
    for cf, r in ctx.run.items():
        if cf in ORDERS_MERGED:
            code, ev = ORDERS_MERGED[cf]
            out.append(Decision(cf, "professional_order_merged", "status", "merged_into_ipa_entity",
                                *ctx.ipa_entity(code), confidence="measured", evidence=ev))
            continue
        if cf in ORDERS_IN_IPA:
            code, ev = ORDERS_IN_IPA[cf]
            out.append(Decision(cf, "professional_order_in_ipa", "status", "already_in_ipa", *ctx.ipa_entity(code),
                                confidence="measured", evidence=f"oggi {r['reason']}; {ev}"))
            continue
        if cf in ORDERS_INCLUDE:
            out.append(Decision(cf, "professional_order_include", "status", "public_administration_category",
                                confidence="candidate", evidence=f"oggi {r['reason']}; {ORDERS_INCLUDE[cf]}"))
            continue
        if r["reason"] != "public_control_mef" or cf in s13:
            continue
        d = agg(ctx.mef.get(cf, []))
        if d["quot_strum"] and not d["ctrl_quotata"]:
            ev = f"MEF 2023: Emittente Strumenti Quotati = SI, Emittente Azioni Quotate = NO; {mef_ev(d)}; data di " \
                 f"emissione non disponibile nel MEF (TUSP art. 2 c.1 lett. p: strumenti emessi al 31/12/2015)"
            if cf in LISTED_REVIEW:
                out.append(Decision(cf, "listed_instruments", "flag", flag="listed_public_service_review",
                                    confidence="candidate", evidence=ev + f"; resta: {LISTED_REVIEW[cf]}"))
            else:
                out.append(Decision(cf, "listed_instruments", "status", "listed_company", confidence="candidate",
                                    evidence=ev))
            continue
        forma, cat = d["forma"], r["category_source"]
        private = (forma in ("Fondazione", "Associazione") or (not forma.startswith("Società")
                                                               and re.match(r"^(FONDAZIONI|ASSOCIAZIONI)", cat))) \
            and "AZIENDA SPECIALE" not in r["name"].upper()
        if private:
            ev = (f"ANAC/AUSA categoria {cat or '-'}; {mef_ev(d)}; tipi di controllo: "
                  f"{'; '.join(d['ctrl_types'])[:120] or '-'}; non nell'elenco ISTAT S13 2026")
            if cf in PRIVATE_REVIEW:
                out.append(Decision(cf, "private_law_body_mef", "flag", flag="private_body_public_service_review",
                                    confidence="candidate", evidence=ev + f"; resta: gestisce servizi "
                                    f"({PRIVATE_REVIEW[cf]}), possibile base CAD art. 2 c.2 lett. b"))
            else:
                out.append(Decision(cf, "private_law_body_mef", "status", "private_law_body", confidence="candidate",
                                    evidence=ev))
            continue
        if forma in ("Ente pubblico", "Azienda speciale", "Consorzio", "Istituzione") or (
                forma == "Altra forma giuridica NON SOCIETARIA" and re.search(r"AZIENDA|CONSORZI|CONSORTIUM|ISTITUTO",
                                                                             r["name"].upper())):
            continue   # enti pubblici, aziende speciali, consorzi: restano (R06), nessuna revisione del controllo
        if not d["ctrl_quotata"] and ((d["raw_sum"] <= 50 and d["n_ctrl_pa"] >= 1 and d["n_none_pa"] > d["n_ctrl_pa"])
                                      or (0 < d["raw_sum"] <= 50 and d["n_ctrl_pa"] == 1 and d["n_pa"] == 1)):
            out.append(Decision(cf, "minority_control_review", "flag", flag="minority_control_review",
                                confidence="candidate", evidence=mef_ev(d) + ("; GAL" if d["gal"] else "") +
                                "; controllo dichiarato da una minoranza delle PA o da una sola PA di minoranza: "
                                "verifica a mano del socio privato di maggioranza"))
    return out
