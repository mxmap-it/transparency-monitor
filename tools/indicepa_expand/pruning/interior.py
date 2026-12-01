"""Famiglia «interno»: uffici della Polizia di Stato e del Corpo nazionale dei vigili del fuoco con CF proprio.

Prova primaria (per CF): l'host del file L.190 dichiarato dalla stazione appaltante nel registro ANAC (art. 1 c.32
L. 190/2012). In IndicePA `poliziadistato.it` è il sito di XZR4RNHR (Polizia di Stato) e il dominio delle caselle di
1.008 sue UO; `vigilfuoco.it` è il dominio delle caselle di 232 UO m_it del Dipartimento dei vigili del fuoco.
Il tipo di ufficio viene dalla denominazione ANAC/AUSA (regex sotto); la UO IPA dello stesso tipo e luogo è una
corroborazione per riga, non un criterio. Precedenze: nessun CF che è ente IPA, che è in SFE o che ha già una riga
`aggregate` nelle eccezioni riviste.

- `police_l190_host` (ex R-INT-01): → office_of_ipa_entity, padre XZR4RNHR (L. 121/1981 art. 31, d.P.R. 208/2001);
- `fire_brigade_l190_host` (ex R-INT-02): → office_of_autonomous_entity, padre il Corpo nazionale dei vigili del
  fuoco (80219290584, ente autonomo deciso da Fabio; d.lgs. 139/2006 art. 1 c.1). Esclusi i corpi provinciali e
  volontari di Trento, Bolzano e Aosta.
Proposta della famiglia e verifica: scratchpad ipaexp05/interno e interno-verify (1/12/2026), correzioni applicate:
nomi leggibili per le righe senza nome, «celere» = «mobile» per la UO, due UO deboli tolte, note su Ferrara e Rimini.
"""
from __future__ import annotations

import re

from .common import Ctx, Decision, OFFICE_REASONS, host_of, norm, scrub

POLICE = ("XZR4RNHR", "80202230589", "Ministero dell'Interno - Dipartimento della Pubblica Sicurezza - Polizia di Stato")
VVF = ("", "80219290584",
       "Dipartimento dei Vigili del fuoco, del soccorso pubblico e della difesa civile - Corpo nazionale dei vigili del fuoco")
VVF_GROUP = "Corpo nazionale dei vigili del fuoco"
DOMAINS = {"poliziadistato.it": "police", "interno.it": "interior", "interno.gov.it": "interior", "vigilfuoco.it": "vvf",
           "prefettura.it": "interior"}
DOMAIN_PROOF = {
    "poliziadistato.it": "IndicePA: sito istituzionale di XZR4RNHR (www.poliziadistato.it); caselle PEC sul dominio "
                         "pecps.poliziadistato.it per 1.008 UO XZR4RNHR",
    "interno.it": "IndicePA: caselle sul dominio interno.it delle UO m_it e XZR4RNHR (servizio opendataavcp.interno.it "
                  "del Ministero)",
    "vigilfuoco.it": "IndicePA: caselle sul dominio cert.vigilfuoco.it di 232 UO m_it (202 con descrizione «Dipartimento "
                     "dei Vigili del Fuoco - …»)",
}
EXCLUDE = re.compile(r"polizia\s+(locale|municipale|provinciale|penitenziaria|idraulica|mortuaria|rurale)|"
                     r"vigili\s+urbani|volontar|federazione\s+dei\s+corpi|unione\s+(dei\s+)?corpi|consorzio|"
                     r"farmaci|istituto\s+(comprensivo|professionale|tecnico)|i\.?p\.?s\.?(s|i)|liceo|"
                     r"aeronautica|esercito|marina\s+militare|carabinieri|guardia\s+di\s+finanza", re.I)
TYPES = [(t, fam, re.compile(rx, re.I)) for t, fam, rx in [
    ("vvf_central", "vvf", r"scuol[ae]\s+centrali\s+antincendi|istituto\s+superiore\s+antincendi|"
                           r"scuola\s+di\s+formazione\s+operativa|dip(artimento)?\.?\s*(dei\s+)?vv\.?\s?ff|"
                           r"ispettorato\s+(inter)?regionale\s+vigili|direzione\s+(inter)?regionale\s+(dei\s+)?vigili"),
    ("vvf_command", "vvf", r"vigil[ie]\s+(del\s+)?fuoco|\bvv\.?\s?ff?\b|\bv\.\s?v\.\s?f\b|\bvvf\b|vigili\s+dle\s+fuoco"),
    ("zona_tlc", "police", r"zona\s+telecomunicazioni"),
    ("questura", "police", r"\bquestura\b"),
    ("road_police", "police", r"polizia\s+stradale|pol\.?\s*strad|polstrada|\bstradale\b"),
    ("rail_police", "police", r"polizia\s+ferroviaria|polfer"),
    ("postal_police", "police", r"polizia\s+postale|polizia\s+delle\s+comunicazioni"),
    ("mobile_unit", "police", r"reparto\s+mobile|reparto\s+celere|celere\s+(gg|guardie)"),
    ("air_unit", "police", r"reparto\s+volo|gruppo\s+volo|sezione\s+elicotteri"),
    ("vehicle_center", "police", r"autocentro"),
    ("police_school", "police", r"scuola\s+(allievi\s+agenti|superiore\s+di\s+polizia|tecnica\s+di\s+polizia|"
                                r"per\s+il\s+controllo\s+del\s+territorio)|istituto\s+per\s+(ispettori|sovrintendenti)|"
                                r"centro\s+(di\s+)?addestramento.*polizia"),
    ("ps_legacy", "police", r"guardie\s+di\s+p\.?\s?s|gg\.?\s?p\.?\s?s|corpo\s+delle\s+guardie|"
                            r"commissariato\s+(di\s+)?(p\.?\s?s|pubblica\s+sicurezza)"),
    ("police_other", "police", r"polizia\s+di\s+stato|pubblica\s+sicurezza|\bdi\s+p\.\s?s\.(?!\w)"),
    ("prefecture", "prefecture", r"prefettura|\bu\.?\s?t\.?\s?g\b|ufficio\s+territoriale\s+del\s+governo|"
                                 r"commissariato\s+del\s+governo"),
]]
OU_TYPE_RX = {
    "questura": r"QUESTURA", "road_police": r"STRADALE|POLSTRADA", "rail_police": r"FERROVIARIA|POLFER",
    "postal_police": r"POSTALE|COMUNICAZIONI", "mobile_unit": r"REPARTO MOBILE|CELERE",
    "air_unit": r"REPARTO VOLO|GRUPPO VOLO|ELICOTTERI", "vehicle_center": r"AUTOCENTRO",
    "zona_tlc": r"TELECOMUNICAZIONI", "ps_legacy": r"QUESTURA", "police_other": r"QUESTURA|REPARTO",
    "vvf_command": r"VIGILI DEL FUOCO.*COMANDO PROVINCIALE|COMANDO VVF",
    "vvf_central": r"VIGILI DEL FUOCO.*(DCFORM|ISTITUTO SUPERIORE ANTINCENDI|SCUOL|DIREZIONE)",
}
VVF_NON_NATIONAL_PROV = {"TRENTO", "BOLZANO", "AOSTA", "VALLE D'AOSTA", "BOLZANO/BOZEN"}
# righe senza nome utilizzabile: tipo, prova letta a mano (file L.190, indirizzo AUSA) e nome leggibile
MANUAL = {
    "80003690924": ("mobile_unit", "XIII Reparto mobile di Cagliari",
                    "nome ANAC/AUSA fuorviante («DEMANIO DELLO STATO ROMA DIFESA»); file L.190 "
                    "«xiii-reparto-mobile_21-01-2020.xml» su www.poliziadistato.it; indirizzo AUSA «VIALE BUON CAMMINO "
                    "11, Cagliari» = UO IPA XZR4RNHR AZG0ZG «REPARTO MOBILE DI CAGLIARI», Viale Buoncammino 7/11"),
    "90035340026": ("road_police", "Sezione Polizia stradale di Biella",
                    "nome assente in ANAC e AUSA; file L.190 «piemonte_stradale_bi_31-01-2018.xml» su "
                    "www.poliziadistato.it"),
    "80006170387": ("vvf_command", "Comando provinciale VVF di Ferrara (nome dal file L.190)",
                    "nome assente in ANAC e AUSA; file L.190 «FERRARA_2015.XML» in /TRASPARENZA/ su www.vigilfuoco.it, "
                    "stesso schema dei comandi provinciali; in AUSA il Comando VVF di Ferrara ha il CF 80007160387 "
                    "(attivo): 80006170387 è probabilmente un CF scritto male nella comunicazione L.190"),
    "93034910724": ("air_unit", "9° Reparto volo della Polizia di Stato (Bari)",
                    "era una riga `separate` delle eccezioni («corpo non determinabile dal nome»): il file L.190 è su "
                    "www.poliziadistato.it (/statics/37/ba-avviso-post-infromazione-anno-2021…)"),
}
MANUAL_PLACE = {"90035340026": "BIELLA", "80003690924": "CAGLIARI"}
NO_OU = {"80214370589", "80005130549"}   # corroborazione debole (UO di un altro ufficio): non si indica
NOTES = {"91050610400": "registrazione AUSA «CESSATO» (30/03/2020): il motivo articolazione prevale su «cessato»"}
STOP = {"POLIZIA", "STATO", "SEZIONE", "COMANDO", "DELLA", "XML", "DOCS", "STRADALE", "QUESTURA", "REPARTO",
        "UFFICIO", "GUARDIE", "PROVINCIALE", "COMPARTIMENTO", "GRUPPO", "VIGILI", "FUOCO", "AVVISO"}


def _norm2(s: str) -> str:
    return norm(re.sub(r"[-_/]", " ", s or ""))


def domain_family(host: str) -> tuple[str, str]:
    for d, fam in DOMAINS.items():
        if host == d or host.endswith("." + d):
            return d, fam
    return "", ""


def name_type(names: list[str]) -> tuple[str, str]:
    """(tipo, famiglia) dal primo nome che dà un tipo; EXCLUDE vince su tutto."""
    if any(n and EXCLUDE.search(n) for n in names):
        return "excluded_name", ""
    for n in names:
        for t, fam, rx in TYPES:
            if n and rx.search(n):
                return t, fam
    return "", ""


def run(ctx: Ctx) -> list[Decision]:
    out = []
    ou = ctx.ou_interior
    for cf, r in ctx.run.items():
        if cf in (POLICE[1], VVF[1]) or r["reason"] in OFFICE_REASONS + ("already_in_ipa",):
            continue
        if cf in ctx.ipa_cf_1111 or cf in ctx.sfe_cfs or ctx.overrides.get(cf, {}).get("action") == "aggregate":
            continue
        a_rows = ctx.ausa_all.get(cf, [])
        names = list(dict.fromkeys(n for n in [r["name"]] + [x["denominazione"] for x in ctx.l190.get(cf, [])]
                                   + [x["denominazione"] for x in a_rows] if n))
        url = ctx.l190_url(cf)
        dom, dfam = domain_family(host_of(url))
        if not dfam:
            continue
        otype, nfam = name_type(names)
        manual = MANUAL.get(cf)
        if otype == "excluded_name" and not manual:
            continue   # polizia locale, volontari, scuole, Forze armate…: la lista di esclusione prevale su tutto
        if manual:
            otype, nfam = manual[0], ("vvf" if manual[0].startswith("vvf") else "police")
        au = ctx.ausa(cf)
        prov = norm(au.get("provincia_nome") or r.get("province") or "")
        if (dfam == "police" and nfam in ("police", "")) or (dfam == "interior" and nfam == "police"):
            rule, family, parent = "police_l190_host", "police", POLICE
        elif dfam == "vvf" and nfam in ("vvf", "") and prov not in VVF_NON_NATIONAL_PROV:
            rule, family, parent = "fire_brigade_l190_host", "vvf", VVF
        else:
            continue
        if not otype:   # nome senza tipo e nessuna prova letta a mano: non si decide
            continue
        token = ""
        if family == "vvf":
            m = re.search(r"/trasparenza/([A-Za-z_]+?)_\d{4}\.xml", url, re.I)
            token = norm(m.group(1).replace("_", " ")) if m else ""
        hits = [] if cf in NO_OU else _ou_hits(ctx, ou, cf, otype, family, names, url, prov, token)
        ev = [f"L.190 ({ctx.l190_year(cf) or '-'}): {url}", f"dominio {dom}: {DOMAIN_PROOF.get(dom, DOMAIN_PROOF['interno.it'])}",
              f"tipo dal nome: {otype}"]
        if token and otype == "vvf_command":
            places = {prov} | {norm(x["provincia_nome"]) for x in a_rows} | {norm(x["citta_nome"]) for x in a_rows}
            places.discard("")
            ok = ("sì (provincia AUSA)" if token in places else
                  "sì (nome)" if re.search(r"\b" + re.escape(token) + r"\b", norm(" | ".join(names))) else
                  "n/d (nessuna provincia AUSA)" if not places else "no")
            ev.append(f"file L.190 «{token}» = luogo del comando: {ok}")
        if hits:
            h = hits[0]
            ev.append(f"UO IPA {h['Codice_IPA']} {h['Codice_uni_uo']} «{h['Descrizione_uo'][:80]}»"
                      + (f" (+{len(hits) - 1} UO)" if len(hits) > 1 else ""))
        if manual:
            ev.append("rivista a mano: " + manual[2])
        if cf in NOTES:
            ev.append(NOTES[cf])
        office_name = manual[1] if manual else (r["name"] or names[0] if names else "")
        if rule == "police_l190_host":
            reason_txt = ("Questura: ufficio provinciale della Polizia di Stato (Dipartimento della pubblica sicurezza)"
                          if otype == "questura" else
                          "Ufficio periferico o reparto della Polizia di Stato (Dipartimento della pubblica sicurezza)")
            out.append(Decision(cf, rule, "office", "office_of_ipa_entity", *parent, confidence="measured",
                                evidence=scrub("; ".join(ev)), office_name=office_name, group="",
                                basis="L. 121/1981 art. 31 (testo del d.P.R. 208/2001)",
                                extra={"text": reason_txt}))
        else:
            out.append(Decision(cf, rule, "office", "office_of_autonomous_entity", *parent, confidence="measured",
                                evidence=scrub("; ".join(ev)), office_name=office_name, group=VVF_GROUP,
                                basis="d.lgs. 139/2006 art. 1 c.1",
                                extra={"text": f"articolazione del {VVF_GROUP}"}))
    return out


def _ou_hits(ctx: Ctx, ou: list[dict], cf: str, otype: str, family: str, names: list[str], url: str, prov: str,
             token: str) -> list[dict]:
    a_rows = ctx.ausa_all.get(cf, [])
    au = ctx.ausa(cf)
    com = (au.get("citta_codice") or "").strip()
    if otype == "vvf_central":   # uffici centrali della formazione (DCFORM): stessa denominazione in IPA
        allnames = _norm2(" | ".join(names))
        key = next((k for k in ("ISTITUTO SUPERIORE ANTINCENDI", "SCUOLA DI FORMAZIONE OPERATIVA",
                                "SCUOLE CENTRALI ANTINCENDI") if k in allnames), "")
        addr = _norm2(next((a["indirizzo_odonimo"] for a in a_rows), ""))
        hits = [o for o in ou if o["Codice_IPA"] == "m_it" and key and key in _norm2(o["Descrizione_uo"])]
        if not hits and key == "SCUOLE CENTRALI ANTINCENDI" and addr:
            hits = [o for o in ou if o["Codice_IPA"] == "m_it" and "DCFORM" in _norm2(o["Descrizione_uo"])
                    and "CAPANNELLE" in _norm2(o.get("Indirizzo") or "") and "CAPANNELLE" in addr]
        return sorted(hits, key=lambda o: o["Codice_uni_uo"])
    if otype not in OU_TYPE_RX:
        return []
    codes = {"police": ("XZR4RNHR",), "vvf": ("m_it",)}[family]
    places = {_norm2(prov), _norm2(token), MANUAL_PLACE.get(cf, "")}
    for a in a_rows:
        places |= {_norm2(a["provincia_nome"]), _norm2(a["citta_nome"])}
    for n in names + [url]:
        for m in re.finditer(r"(?:QUESTURA|STRADALE|POLFER|FERROVIARIA|SEZIONE DI|VOLO|CELERE|MOBILE)\s+"
                             r"(?:DI\s+|DEL\s+|DELLA\s+|GG\.?\s?P\.?\s?S\.?\s+)?([A-Z']{4,}(?:\s+[A-Z']{4,})?)", _norm2(n)):
            places.add(m.group(1))
            places.add(m.group(1).split()[0])
    places = {p for p in places if len(p) >= 4 and p.split()[0] not in STOP}
    hits = []
    for o in ou:
        if o["Codice_IPA"] not in codes:
            continue
        d = _norm2(o["Descrizione_uo"])
        if not re.search(OU_TYPE_RX[otype], d):
            continue
        same_prov = bool(com) and (o.get("Codice_comune_ISTAT") or "")[:3] == com[:3]
        same_name = any(re.search(r"\b" + re.escape(p) + r"\b", d) for p in places)
        if same_prov or same_name:
            hits.append(o)
    hits.sort(key=lambda o: (not re.search(r"CONTABIL", _norm2(o["Descrizione_uo"])), o["Codice_uni_uo"]))
    return hits

