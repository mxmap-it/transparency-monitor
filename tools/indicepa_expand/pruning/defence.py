"""Famiglia «difesa»: reparti di Esercito, Marina e Aeronautica, uffici interforze del Ministero della Difesa, comandi
dei Carabinieri, reparti della Guardia di Finanza, uffici della Guardia costiera, stabilimenti dell'AID.

Prova primaria (per CF): host e percorso del file L.190 dichiarato nel registro ANAC (art. 1 c.32 L. 190/2012):
`esercito.difesa.it`, `marina.difesa.it`, `aeronautica.difesa.it`, `www.difesa.it` (tranne /aid/), `carabinieri.it`,
`gdf.gov.it`, `guardiacostiera.(gov.)it`. Un nome ANAC vuoto o che contraddice l'host (società, condominio) non si
aggrega mai: il CF è probabilmente di un altro soggetto. Corroborazione registrata (non criterio): UO SFE allo stesso
indirizzo AUSA e UO SFE più simile per nome.

Regole (verdetti dei verificatori del 1/12/2026, scratchpad ipaexp05/difesa-verify, con le correzioni):
- `armed_forces_l190_host` (R01) reparto di una forza armata → office_of_autonomous_entity, padre la forza;
- `defence_joint_l190` (R02) ufficio interforze o centrale (SMD, Segredifesa, contingenti all'estero) → m_d;
- `carabinieri_l190_host` (R03) → cc; `finance_guard_l190_host` (R04) → gdf;
- `coast_guard_l190_host` (R05) → Comando generale del Corpo delle capitanerie (ente autonomo);
- `armed_forces_unit_at_ministry` (R06) reparto di una forza che SFE dà al Ministero → la forza;
- `defence_industries_site` (R08) stesso sito, in AUSA, di una UO SFE dell'Agenzia Industrie Difesa → AID.
"""
from __future__ import annotations

import re
from collections import defaultdict

from .common import Ctx, Decision, OFFICE_REASONS, host_of, norm, path_of, scrub

ESERCITO = ("97175430582", "Esercito Italiano (Stato Maggiore dell'Esercito - Ufficio Generale del Centro di "
                           "Responsabilità Amministrativa)", "Esercito Italiano")
MARINA = ("97447760584", "Marina Militare (Ufficio Generale del Centro di Responsabilità Amministrativa - MARIUGCRA)",
          "Marina Militare")
AERONAUTICA = ("97981460583", "Aeronautica Militare (Ufficio Generale del Centro di Responsabilità Amministrativa)",
               "Aeronautica Militare")
GUARDIACOSTIERA = ("80417530583", "Comando generale del Corpo delle capitanerie di porto - Guardia costiera",
                   "Corpo delle capitanerie di porto - Guardia costiera")
AID = ("97254170588", "Agenzia Industrie Difesa", "Agenzia Industrie Difesa")
HEADS = {ESERCITO[0], MARINA[0], AERONAUTICA[0], GUARDIACOSTIERA[0], AID[0]}
FORCE_HOSTS = [(re.compile(r"(^|\.)esercito\.difesa\.it$"), ESERCITO),
               (re.compile(r"(^|\.)marina\.difesa\.it$"), MARINA),
               (re.compile(r"(^|\.)aeronautica\.difesa\.it$"), AERONAUTICA)]
HOST_ALIASES = {"www.eserctio.difesa.it": "www.esercito.difesa.it", "hwww.esercito.difesa.it": "www.esercito.difesa.it"}
MD_HOST = re.compile(r"^(www\.)?difesa\.it$")
AID_PATH = re.compile(r"/aid/", re.I)
CC_HOST = re.compile(r"(^|\.)carabinieri\.it$")
GDF_HOST = re.compile(r"(^|\.)gdf\.(gov\.)?it$")
GC_HOST = re.compile(r"(^|\.)guardiacostiera\.(gov\.)?it$")
INTERFORZE = re.compile(r"(INTERFORZE|\bFF\.?\s?AA\b|FORZE ARMATE|SEGREDIFESA|\bSGD\b|UFFICIO TECNICO TERRITORIALE|"
                        r"DIREZIONE (NAZIONALE |GENERALE )?DEGLI ARMAMENTI|CENTRO AMMINISTRATIVO D.?INTENDENZA|"
                        r"DISTACCAMENTO AMMINISTRATIVO|ITALFOR|CONTINGENTE|TASK (FORCE|GROUP)|QUARTIER GENERALE ITALIANO|"
                        r"STATO MAGGIORE (DELLA )?DIFESA|\bSMD\b|AMMINISTRAZIONI SPECIALI|C4 DIFESA|"
                        r"CENTRO ALTI STUDI|OPERAZIONI IN RETE)", re.I)
NAME_CONTRADICTS = re.compile(r"(S\.?\s?P\.?\s?A\.?$|S\.?\s?R\.?\s?L\.?$|\bCONDOMINIO\b|SOCIETA')", re.I)
STOP = set("DI DEL DELLA DELLE DEI DEGLI E ED IL LA LE LO GLI A AL ALLA IN PER CON DA SU UFFICIO SERVIZIO AMMINISTRATIVO "
           "AMMINISTRAZIONE AMMINISTRATIVA SEZIONE MINISTERO DIFESA CONT ORD COMANDO SERV AMM VO UF CDO SZ".split())
STREET_STOP = set("VIA VIALE V LE PIAZZA P ZZA PIAZZALE CORSO C SO LARGO LOC LOCALITA STRADA SS SNC N CIVICO DI DEL DELLA "
                  "DEI DEGLI DELLE E SN SC KM VICOLO CONTRADA DA FRAZIONE FRAZ".split())
NOTES = {  # correzioni dei verificatori (1/12/2026)
    "80006900395": "forza dall'host L.190; appartenenza da confermare (poligono forse interforze)",
    "94064440582": "forza dall'host L.190; appartenenza da confermare (scuola forse interforze)",
    "02851230587": "host www.eserctio.difesa.it (refuso per www.esercito.difesa.it)",
    "93165730230": "la prova è il percorso SMD del dataset L.190 (CF dell'ufficio di Verona); la UO SFE «Quartier "
                   "Generale Italiano JFC Naples» è un'altra unità",
    "80101690610": "articolazione attribuita all'AID per indirizzo (stesso sito dello Stabilimento militare pirotecnico "
                   "di Capua, unico occupante in SFE) e tipo di unità; host L.190 dell'Esercito generico; padre da "
                   "confermare (AID oppure Esercito)",
}
NO_SFE_ANALOGY = {"93165730230"}


def _toks(s: str) -> set[str]:
    return {t for t in re.sub(r"[^A-Z0-9]+", " ", norm(s)).split() if t not in STOP and len(t) > 1}


def _street(s: str) -> str:
    return " ".join(t for t in re.sub(r"[^A-Z0-9]+", " ", norm(s)).split() if t not in STREET_STOP and not t.isdigit())


def _host(u: str) -> str:
    h = host_of(u)
    return HOST_ALIASES.get(h, h)


def run(ctx: Ctx) -> list[Decision]:
    sfe_rows = [r for r in ctx.sfe if r["Codice_IPA"] in ("m_d", "cc", "gdf", "m_inf")]
    sfe_by_addr = defaultdict(list)
    for x in sfe_rows:
        sfe_by_addr[(x["Codice_comune_ISTAT"], _street(x["Indirizzo"]))].append(x)
    ipa = {"m_d": ctx.ipa_entity("m_d"), "cc": ctx.ipa_entity("cc"), "gdf": ctx.ipa_entity("gdf")}

    def sfe_match(name: str, cf: str, codes: tuple) -> tuple[float, dict | None]:
        com = ctx.ausa(cf).get("citta_codice", "")
        tn = _toks(name)
        best = (0.0, None)
        for r in sfe_rows:
            if r["Codice_IPA"] not in codes:
                continue
            to = _toks(r["Descrizione_uo"])
            if not tn or not to:
                continue
            j = len(tn & to) / len(tn | to) + (0.25 if com and r["Codice_comune_ISTAT"] == com else 0)
            if j > best[0]:
                best = (j, r)
        return best

    out = []
    for cf, r in ctx.run.items():
        urls = sorted({b["url_l190"] for b in ctx.l190.get(cf, []) if b.get("url_l190")})
        name = r["name"] or ""
        if cf in HEADS or r["autonomy"] == "autonomous" or cf in ctx.ipa_cf_1111 or not urls:
            continue
        cand = None
        for u in urls:
            h, path = _host(u), path_of(u)
            for rx, head in FORCE_HOSTS:
                if rx.search(h):
                    cand = ("force", head, u)
            if MD_HOST.search(h):
                # verificatore: qualunque percorso di www.difesa.it è del Ministero, tranne /aid/ (ente autonomo)
                cand = ("aid", AID, u) if AID_PATH.search(path) else ("md", None, u)
            if CC_HOST.search(h):
                cand = ("cc", None, u)
            if GDF_HOST.search(h):
                cand = ("gdf", None, u)
            if GC_HOST.search(h):
                cand = ("gc", GUARDIACOSTIERA, u)
        if not cand:
            continue
        kind, head, url = cand
        is_office = r["reason"] in OFFICE_REASONS
        a = ctx.ausa(cf)
        addr = sfe_by_addr.get((a.get("citta_codice", ""), _street(a.get("indirizzo_odonimo", ""))), []) \
            if a and _street(a.get("indirizzo_odonimo", "")) else []
        addr_aid = [x for x in addr if x["Codice_fiscale_sfe"].strip() == AID[0]]
        if not name.strip() or NAME_CONTRADICTS.search(name):
            continue   # R07: CF probabilmente di un altro soggetto, non si aggrega (resta com'è)
        rule = None
        if is_office:
            if kind == "force" and r["reason"] == "office_of_ipa_entity" and r["parent_ipa_code"] == "m_d" \
                    and not INTERFORZE.search(name):
                rule, reason, parent = "armed_forces_unit_at_ministry", "office_of_autonomous_entity", head
        elif addr_aid:
            rule, reason, parent = "defence_industries_site", "office_of_autonomous_entity", AID
        elif kind == "force" and INTERFORZE.search(name):
            rule, reason, parent = "defence_joint_l190", "office_of_ipa_entity", None
        elif kind == "force":
            rule, reason, parent = "armed_forces_l190_host", "office_of_autonomous_entity", head
        elif kind == "md":
            rule, reason, parent = "defence_joint_l190", "office_of_ipa_entity", None
        elif kind == "cc":
            rule, reason, parent = "carabinieri_l190_host", "office_of_ipa_entity", None
        elif kind == "gdf":
            rule, reason, parent = "finance_guard_l190_host", "office_of_ipa_entity", None
        elif kind == "gc":
            rule, reason, parent = "coast_guard_l190_host", "office_of_autonomous_entity", head
        if not rule:
            continue
        codes = {"force": ("m_d",), "md": ("m_d",), "cc": ("cc",), "gdf": ("gdf",), "gc": ("m_inf",),
                 "aid": ("m_d",)}[kind]
        ev = [f"ANAC L.190 url_l190={url} (host {_host(url)})"]
        hosts = sorted({_host(u) for u in urls})
        if len(hosts) > 1:
            ev.append("altri host L.190: " + " ".join(h for h in hosts if h != _host(url)))
        if addr:
            ev.append("AUSA stesso comune ISTAT e via di UO SFE: " + "; ".join(
                f"{x['Codice_IPA']} {x['Codice_uni_uo']} {x['Descrizione_uo'].strip()} (CF SFE {x['Codice_fiscale_sfe']})"
                for x in addr[:3]))
        if cf not in NO_SFE_ANALOGY:
            sc, sr = sfe_match(name, cf, codes)
            if sr is not None and sc >= 0.5:
                ev.append(f"UO SFE più simile per nome: {sr['Codice_IPA']} {sr['Codice_uni_uo']} "
                          f"{sr['Descrizione_uo'].strip()} (punteggio {sc:.2f})")
        if cf in NOTES:
            ev.append(NOTES[cf])
        if parent is None:
            code = {"cc": "cc", "gdf": "gdf"}.get(kind, "m_d")
            pcode, pcf, pname = ipa[code]
            group, text = "", {"m_d": "Ufficio interforze o centrale del Ministero della Difesa",
                               "cc": "Comando dell'Arma dei Carabinieri",
                               "gdf": "Reparto della Guardia di Finanza"}[code]
        else:
            pcode, pcf, pname = "", parent[0], parent[1]
            group, text = parent[2], f"articolazione di {parent[2]}"
        conf = "candidate" if cf in ("80101690610", "80006900395", "94064440582") else "measured"
        out.append(Decision(cf, rule, "office", reason, pcode, pcf, pname, confidence=conf,
                            evidence=scrub(" | ".join(ev)), office_name=name, group=group,
                            basis="",
                            extra={"text": text}))
    return out
