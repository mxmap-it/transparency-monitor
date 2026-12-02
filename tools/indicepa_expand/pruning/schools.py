"""Famiglia «scuole e Ministero dell'istruzione»: scuole statali cessate o accorpate, scuole già in IPA con un altro
CF, scuole annesse ai convitti, uffici scolastici, enti regionali per il diritto allo studio accorpati.

Premessa misurata: il 97,4% degli istituti MIM 2026/27 è un ente IPA (98,6% contando le sedi di omnicomprensivo e le
scuole annesse ai convitti), quindi un CF di scuola statale assente da IPA non è il CF di un'istituzione attuale.
Prove, in ordine (la prima che c'è decide la regola):
- `school_ipa_history` (R01): il CF compare negli storici IPA come scuola statale (codice istsc_<meccanografico> o
  categoria «Istituti di Istruzione Statale») con un codice oggi cancellato;
- `school_mim_website` (R02): il sito del file L.190 è il sito di una scuola nell'anagrafe MIM (o di un ente IPA
  L33 con un altro CF);
- `school_mim_name` (R03): abbinamento nome+comune all'anagrafe MIM (tabella da rivedere, livello candidato);
- `school_type_only` (R04): solo la tipologia di scuola statale nel nome (livello candidato).
Successore: i plessi dell'ultimo anno in cui il codice esisteva vengono ritrovati negli anni dopo (codice scuola o
comune+indirizzo) e votati; l'istituto 2026/27 si risolve in IPA (Codice_MIUR, PEC, codici dei plessi, sede
dell'omnicomprensivo, convitto della scuola annessa, sito). Esiti:
- codice cessato e successore in IPA → `merged_into_ipa_entity`; senza successore → `ceased`;
- stesso codice ancora attivo e risolto in IPA con un altro CF → `already_in_ipa` (stessa scuola, CF superato);
- componente di un omnicomprensivo → `merged_into_ipa_entity` con la sede;
- scuola annessa a un convitto (`school_annexed_to_boarding`) → articolazione del convitto (office_of_ipa_entity);
- codice attivo e non risolto in IPA → nessun cambio, segnalazione `school_active_not_in_ipa`.
Il successore è incerto (segnalazione `successor_uncertain`) se il voto dei plessi è sotto il 50%, se passa per più
anni di fusioni, se viene dal sito o se il tipo di scuola non è compatibile. Inoltre:
- `school_office_mim` (R05): uffici periferici del MIM (ex provveditorati, USP, ambiti territoriali, CSA) → m_pi; con
  la sezione AT sul dominio di un ufficio già autonomo → articolazione di quell'ufficio; con la sezione AT su un
  dominio proprio trovata dalla mappa AT → ente autonomo (regola 0.3 punto 3); gli altri restano come sono;
- `student_aid_merged` (R06): enti per il diritto allo studio accorpati nell'unico ente regionale in IPA (L15).
Proposta e verifica: scratchpad ipaexp05/scuole e verify-scuole (1/12/2026); correzioni applicate come sopra, più il
gruppo delle province sarde con il codice 119, host MIM normalizzati, candidati per nome deduplicati per linea di
successione, refusi frequenti nelle denominazioni.
"""
from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from functools import cached_property

from .common import Ctx, Decision, OFFICE_REASONS, host_of, norm, scrub

LATEST = "202627"
SKIP = set(OFFICE_REASONS) | {"already_in_ipa"}
B, E = r"(?<![A-Z0-9])", r"(?![A-Z0-9])"
STATE_SCHOOL = re.compile("|".join([
    r"(COMPRENSIVO|COMPENSIVO|CONPRENSIVO|COMPRESIVO|COMPRESSIVO|COMPRNSIVO|COMRENSIVO|OMNICOMPRENSIVO|"
    r"PLURICOMPRENSIVO|COMPRES\.VO)",
    B + r"IST(ITUTO|\.|ITUT|TUTO|IT\.|\.TO)?\s*(AUTON(OMO|\.)?\s*)?(STAT(ALE|\.)?\s*)?(DI\s+)?(SCUOLA\s+)?COMP(R)?(\.|\s)",
    B + r"ISTIT\.?\s*COMPR",
    B + r"I\.?\s?C\.?\s?S?\.?" + E + r"(?!\s*S\.?\s*R\.?\s*L)", B + r"I\.\s?OC\." + E, B + r"ICS" + E,
    r"CIRCOLO\s+DID", r"CIRC\.?\s*DID", r"DIREZ(IONE|\.)?\s*DID", B + r"DIR(\.|EZ\.|\.NE)?\s*DID", B + r"C\.\s?D\." + E,
    r"CIRCOLO\s+(STATALE\s+)?DI\s", B + r"\d+\s*.?\s*CIRCOLO" + E, B + r"[IVX]+\s*.?\s*CIRCOLO" + E,
    r"(PRIMO|SECONDO|TERZO|QUARTO|QUINTO)\s+CIRCOLO", r"DIDATTICO\s+[A-Z]",
    r"SCUOLA\s+(MEDIA|MADIA|SECONDARIA|STATALE|TECNICA\s+STATALE)", r"SCUOL[AE]\s+(ELEMENTAR[EI]|PRIMARIA)\s+STATAL",
    r"SCUOLE\s+STATALI", B + r"SC\.?\s*(MEDIA|SEC)", B + r"S\.\s?M\.\s?S\." + E, B + r"SMS" + E,
    r"LICEO", r"LICEI", B + r"LIC\.", r"GINNASIO", B + r"LS\s",
    B + r"IST(ITUTO|\.|ITUT|TUTO|\.TO)?\s*(STAT(ALE|\.)?\s*)?(TECNICO|TECN?\.|TEC\.|TENCICO|TECNCO|TECNOLOGICO)",
    B + r"IST(ITUTO|\.|\.TO)?\s*(STAT(ALE|\.)?\s*)?(PROFESS?(IONALE|\.|\.LE|\.\s?LE)?|PROF\.?\s?(LE|\.)|PROF\s)",
    # 0.5.1 (verifica dei dati): abbreviazioni «ISTIT.TEC», «ISTIT. PROFESS.», «IPSSS», «S.S.S.», «SCUOLA SEC.»
    B + r"ISTIT\.?\s*(TEC|PROF)", B + r"IPSS+" + E, B + r"S\.\s?S\.\s?S\.", r"SCUOLA\s+SEC\.",
    B + r"(IST(ITUTO|\.)?|STITUTO)\s*(STAT(ALE|\.)?\s*)?MAGISTRALE", B + r"IST(ITUTO|\.)?\s*(STAT(ALE|\.)?\s*)?D.?\s*ARTE",
    r"ISTITUTO\s+SUPERIORE\s+(STATALE|DI\s+ISTRUZIONE|D.ISTRUZIONE|[\"'])", r"ISTITUTO\s+SUPERIORE\s+[A-Z]",
    B + r"IST(ITUTO|\.)?\s*SUP(\.|ERIORE)", r"ISTITUTO\s+STATALE\s+SUPERIORE", r"ISTITUTO\s+SECONDARIO",
    r"ISTITUTO\s+(STATALE\s+)?COMMERCIALE", r"ISTITUTO\s+T\.\s?C\.\s?G",
    B + r"IST(ITUTO|\.|ITUTI|TUTO|IT\.)?\s*(STAT(ALE|\.)?\s*)?(DI\s+|D.\s*)?ISTR(UZIONE|UZ|\.)",
    r"ISTRUZIONE\s+(SECONDARIA|SUPERIORE)", r"ISTITUTO\s+(STATALE\s+)?DI\s+ISTR",
    r"ISTITUTO\s+DI\s+(PRIMO|SECONDO|1|2|I|II)\s",
    B + r"I\.\s?I\.\s?S\.\s?S?\.?" + E, B + r"I\.\s?S\.\s?I\.\s?S\.\s?S?\.?" + E, B + r"I\.\s?S\.\s?S\." + E,
    B + r"IISS?" + E, B + r"ISISS?" + E, B + r"I\.\s?S\." + E,
    B + r"I\.\s?T\.\s?[CIGASETN]\." + E, B + r"I\.\s?T\.\s?[CI]\.\s?[SG]\.?" + E, B + r"I\.\s?T\.\s?S\." + E,
    B + r"ITI?S" + E, B + r"ITCG?S?" + E, B + r"ITG" + E, B + r"ITAS" + E, B + r"ITET" + E,
    B + r"I\.\s?P\.\s?S\.", B + r"I\.\s?P\.\s?A\.\s?A\.", B + r"I\.P\." + E, B + r"IPSIA" + E, B + r"IPSSAR?" + E,
    B + r"IPSAR" + E, B + r"IPSEOA" + E, B + r"IPSCT" + E, B + r"IPSSCT?" + E, B + r"IPAA" + E, B + r"IPSAA" + E,
    r"CPIA", B + r"C\.\s?P\.\s?I\.\s?A", r"CENTRO\s+PROVINCIALE\s+(PER\s+L.)?ISTRUZIONE", r"CENTRO\s+TERRITORIALE\s+PERMANENTE",
    r"CONVITTO\s+(NAZ|STATALE)", r"CONV\.\s*NAZ", r"EDUCANDATO", r"POLO\s+SCOLASTICO", r"POLO\s+TECNICO",
    r"POLO\s+LICEALE", r"POLO\s+(DI\s+)?ISTRUZIONE", r"POLO\s+ARTISTICO",
    r"ISTITUZIONE\s+SCOLASTICA", r"SCHULSPRENGEL", r"OBERSCHULE", r"MITTELSCHULE", r"GRUNDSCHUL", r"FACHOBERSCHULE",
    r"BERUFSSCHULE", r"SCUOLA\s+PROFESSIONALE\s+PROVINCIALE",
]))
NOT_STATE = re.compile(
    r"ANTINCENDI|TRASPORTI\s+TERRESTRI|I\.?P\.?A\.?B|RIPOSO|RICOVERO|OSPEDAL|PARITARI|PARROCCH|SALESIAN[OI]|SUORE|"
    r"CONGREGAZ|DIOCES|FONDAZIONE|S\.?\s?R\.?\s?L\.?(?![A-Z])|S\.?\s?P\.?\s?A\.?(?![A-Z])|S\.?C\.?P\.?A|SCARL(?![A-Z])|"
    r"S\.C\.A\.R\.L|COOPERATIV|SOC\.\s?COOP|ONLUS|ASSOCIAZIONE|CASA\s+CIRCONDARIALE|PENITENZIAR|CARCER|POLIZIA|"
    r"CARABINIERI|ESERCITO|AERONAUTICA|GUARDIA\s+DI\s+FINANZA|COMANDO|REPARTO|BRIGATA|UNIVERSIT|POLITECNICO|ACCADEMIA|"
    r"CONSERVATORIO\s+(DI\s+MUSICA|STATALE)|ISTITUTO\s+TECNICO\s+SUPERIORE|(?<![A-Z])ITS(?![A-Z])|"
    r"I\.T\.S\.\s(?!COMMERCIALE|INDUSTRIALE|PER\s+GEOMETRI|STATALE)|"
    r"FORMAZIONE\s+PROFESSIONALE|ENTE\s+SCUOLA|SCUOLA\s+EDILE|CASSA\s+EDILE|ZOOPROFILATTIC|CONSORZIO|COMUNE\s+DI|"
    r"PROVINCIA\s+(DI|AUTONOMA)|REGIONE\s|(?<![A-Z])AZIENDA(?![A-Z])|INSEDIAMENTI", re.I)
COMPANY_CAT = re.compile(r"SOCIETA'|S\.P\.A|S\.R\.L|COOPERATIV|FONDAZION|DITTE", re.I)
DSU = re.compile(r"DIRITTO\s+ALLO\s+STUDIO|(?<![A-Z])(ERSU|ERSUM|ADISU|A\.DI\.S\.U|E\.DI\.S\.U|EDISU|ERDIS|ERDISU|ARDSU|"
                 r"ARDIS|DSU|ESU|ESU\.|LAZIODISCO|DISCO|ER\.GO|ARSSU|A\.R\.S\.S\.U)(?![A-Z])|SERVIZI\s+SCOLASTICI\s+"
                 r"UNIVERSITARI|OPERA\s+UNIVERSITARIA", re.I)
USR = re.compile(
    r"PROVV[IE]DI?TORATO\s+(AGLI\s+)?STUDI|PROVVIDORATO\s+(AGLI\s+)?STUDI|UFF(ICIO|\.)?\s*SCOL(ASTICO|\.)?|"
    r"PROVV(\.|EDITORATO)\s*(AGLI\s+)?STUDI|AMBITO\s*TERRIT(?:ORIALE|\.\s?LE|\.)?(?![A-Z])"
    r"(?!\s*(?:OTTIMALE|SOCIALE|INTEGRATO))(?!.*CACCIA)|"
    r"(?<![A-Z])A\.\s?T\.\s|CENTRO\s+SERVIZI\s+AMM(INISTRATIVI|\.VI|\.)?\s*(PER\s+LA\s+PROVINCIA\s+)?(DI\s+)?"
    r"(?!.*(AZIENDA|CAMERA))|C\.\s?SERV\.\s?AM|(?<![A-Z])C\.?\s?S\.?\s?A\.?\s+(DI\s+)?[A-Z]|(?<![A-Z])U\.\s?S\.\s?R\.|"
    r"(?<![A-Z])USR(?![A-Z])|(?<![A-Z])U\.\s?S\.\s?P\.|(?<![A-Z])USP(?![A-Z])|(?<![A-Z])M\.?\s?I\.?\s?U\.?\s?R\.?(?![A-Z])|"
    r"(?<![A-Z])MIUR(?![A-Z])|(?<![A-Z])M\.\s?P\.\s?I\.|(?<![A-Z])MIN(\.|ISTERO)\s*(DELLA\s+)?(PUBB?L?\.?(ICA)?\s+)?"
    r"(DELL.)?ISTR|DIREZIONE\s+(GENERALE\s+)?(SCOLASTICA\s+)?REGIONALE\s+(PER\s+)?(L.)?(ISTRUZ|IL\s+PIEMONTE|LA\s+TOSCANA|"
    r"LA\s+LOMBARDIA)|DIREZ\.\s?GEN\.\s?REG\.|D\.G\.R\.\s?PIEMONTE|RICEZIONEFATTURE|SOVRINTENDENZA\s+SCOLASTICA|"
    r"INTENDENZA\s+SCOLASTICA", re.I)
USR_NOT = re.compile(r"CACCIA|COMUNE|COMUNALE|AMMINISTRAZIONE\s+PROVINCIALE|CAMERA|AZIENDA|PENITENZIAR|DIFESA|ESERCITO|"
                     r"AERONAUTICA|POLIZIA|GUARDIA|PROTEZIONE\s+CIVILE|TAR\b|GIUSTIZIA|LICEO|ISTITUTO\s+TECNICO|"
                     r"DIREZIONE\s+DIDATTICA|CIRCOLO|BIBLIOTECA|DEMANIAL|AREA\s+VASTA|S\.P\.A|SPA\b|SRL|CONSORZIO|"
                     r"ENTE\s+PER", re.I)
UNI = re.compile(r"(?<![A-Z])UNIVERSIT(A|À|\?|')|POLITECNICO|ATENEO|SCUOLA\s+NORMALE|SCUOLA\s+SUPERIORE\s+(SANT|MERIDIONALE)|"
                 r"(?<![A-Z])SISSA(?![A-Z])|SCUOLA\s+IMT|GRAN\s+SASSO\s+SCIENCE", re.I)
AFAM = re.compile(r"ACCADEMIA\s+(DI\s+|DELLE\s+)?(BELLE\s+ARTI|NAZIONALE\s+DI\s+(DANZA|ARTE\s+DRAMMATICA))|CONSERVATORIO\s+"
                  r"(DI\s+MUSICA|STATALE)|ISTITUTO\s+SUPERIORE\s+(DI\s+STUDI\s+MUSICALI|PER\s+LE\s+INDUSTRIE\s+ARTISTICHE)|"
                  r"(?<![A-Z])ISIA(?![A-Z])|ISTITUTO\s+MUSICALE\s+PAREGGIATO|(?<![A-Z])ISSM(?![A-Z])", re.I)
MECC = re.compile(r"\b([A-Z]{2}(?:IC|IS|PS|MM|PC|EE|VC|PM|TD|TF|RH|RI|SD|SL|RC|TA|TE|RA|TL|TN|RF|VE|TH|RS|PQ|TB|CT|SS|"
                  r"AA|PL|RR|RE|SE|PE|TP|IP|RN|PA|VB)[0-9A-Z]{6})\b", re.I)
# province ISTAT nate da scorpori e riordini sardi: compatibili tra loro (verificatore: aggiunto il codice 119)
GEO_GROUPS = [{"015", "108"}, {"071", "072", "110"}, {"044", "109"},
              {"090", "091", "092", "095", "104", "105", "106", "107", "111", "112", "113", "114", "115", "116", "117",
               "118", "119"}, {"096", "097", "098", "103"}, {"013", "097"}, {"018", "093"}]
DSU_REGIONS = {"063": "Campania", "064": "Campania", "065": "Campania", "061": "Campania", "062": "Campania",
               "041": "Marche", "042": "Marche", "043": "Marche", "044": "Marche", "109": "Marche",
               "010": "Liguria", "008": "Liguria", "009": "Liguria", "011": "Liguria"}
USR_PLATFORMS = re.compile(r"(^|\.)(trasparenza-pa\.net|mim\.gov\.it|miur\.gov\.it|istruzione\.it|"
                           r"pubblica\.istruzione\.it|portaleamministrazionetrasparente\.it)$")
STOP = set("ISTITUTO ISTITUTI COMPRENSIVO COMPRENSIVA STATALE STATALI SCUOLA SCUOLE MEDIA MEDIE ELEMENTARE ELEMENTARI "
           "MATERNA MATERNE INFANZIA PRIMARIA SECONDARIA PRIMO SECONDO GRADO DIREZIONE DIDATTICA DIDATTICO CIRCOLO LICEO "
           "LICEI SCIENTIFICO CLASSICO GINNASIO LINGUISTICO ARTISTICO TECNICO TECNICA TECNOLOGICO PROFESSIONALE "
           "COMMERCIALE INDUSTRIALE AGRARIO GEOMETRI PER DEI DEL DELLA DELLE DEGLI DI DA IN E ED AL ALLA LO LA IL LE GLI "
           "SUPERIORE ISTRUZIONE SECONDARIO STATO OMNICOMPRENSIVO AUTONOMO SEZ SEZIONE ANNESSA ANNESSO VIA PIAZZA SERVIZI "
           "ALBERGHIERI RISTORAZIONE ARTIGIANATO INDUSTRIA MAGISTRALE ARTE CONVITTO NAZIONALE POLO SEDE IST COMP COMPR SC "
           "DIR DID STAT PROF IC CD IIS ISIS ITC ITIS ITG IPSIA IPSSAR ITCG IISS SMS CPIA SAN SANTA SANTO S".split())
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11,
         "XII": 12, "XIII": 13, "XIV": 14, "XV": 15, "XVI": 16, "XVII": 17, "XVIII": 18, "XIX": 19, "XX": 20,
         "PRIMO": 1, "SECONDO": 2, "TERZO": 3, "QUARTO": 4, "QUINTO": 5, "SESTO": 6, "SETTIMO": 7, "OTTAVO": 8,
         "NONO": 9, "DECIMO": 10}
ALL_SECONDARY = {"IS", "PS", "PC", "PM", "SL", "SD", "TD", "TF", "TA", "TL", "TN", "TB", "TE", "TH", "TP", "RI", "RH",
                 "RC", "RA", "RF", "RS", "PQ", "VC", "VE", "RR", "RE", "SS", "PL", "TT"}
DIRECT_METHODS = {"ipa_codice_miur", "ipa_pec_meccanografico", "ipa_codice_miur_plesso", "ipa_pec_plesso"}


def mim_host(u: str) -> str:
    """Host del sito MIM normalizzato: niente caratteri non stampabili in testa (verificatore), schema, www."""
    u = re.sub(r"[^\x21-\x7e]", "", (u or "")).strip().lower()
    if not u or u.startswith("nondisp"):
        return ""
    u = re.sub(r"^[a-z]+:?/*", "", u) if re.match(r"^[a-z]+:?//", u) else u
    u = u.split("/")[0].split("?")[0].split("#")[0].strip(". ")
    return re.sub(r"^www\d?\.", "", u)


def norm_addr(a: str) -> str:
    a = re.sub(r"[^A-Z0-9 ]", " ", (a or "").upper())
    a = re.sub(r"\b(VIA|V|VIALE|VLE|V LE|PIAZZA|P ZZA|PZA|P ZA|PZZA|CORSO|C SO|LARGO|LGO|CONTRADA|C DA|CDA|LOCALITA|LOC|"
               r"FRAZIONE|FRAZ|STRADA|STR|PIAZZALE|P LE|PLE|VICOLO|VIC|SNC|S N C|SN|N|NR|NUM|CIVICO)\b", " ", a)
    return re.sub(r"\s+", " ", a).strip()


def name_type(n: str) -> set[str]:
    n = n.upper()
    if re.search(r"OMNICOMPR|OMNI\s*COMPR|I\.\s?OC\.|PLURICOMPR", n):
        return {"IC", "IS"}
    if re.search(r"COMPR|COMPENSIVO|CONPRENSIVO|COMPRESIVO|COMPRESSIVO|COMRENSIVO|" + B + r"I\.?\s?C\.?\s?S?\.?" + E
                 + "|" + B + "ICS" + E + "|SCHULSPRENGEL", n):
        return {"IC"}
    if re.search(r"CIRCOLO|DIDATTICO|DIREZ(IONE|\.)?\s*DID|DIR(\.|\.NE)?\s*DID|" + B + r"C\.\s?D\." + E
                 + "|ELEMENTAR|PRIMARIA|GRUNDSCHUL", n):
        return {"EE"}
    if re.search(r"CPIA|C\.\s?P\.\s?I\.\s?A|CENTRO\s+PROVINCIALE|TERRITORIALE\s+PERMANENTE", n):
        return {"MM", "CT"}
    if re.search(r"SCUOLA\s+(MEDIA|MADIA)|SC\.?\s*MEDIA|SECONDARIA\s+(DI\s+)?(I|1|PRIMO)\s|SECONDARIA\s+(STATALE\s+)?DI\s+"
                 r"(I|1|PRIMO)|SECONDARIO\s+DI\s+(I|1|PRIMO)|SEC\.?\s*(DI\s+)?(I|1)\s|" + B + r"S\.?\s?M\.?\s?S\.?" + E
                 + "|MITTELSCHULE", n):
        return {"MM"}
    if re.search(r"CONVITTO|EDUCANDATO", n):
        return {"VC", "VE"}
    return set(ALL_SECONDARY)


def toks(n: str) -> set[str]:
    n = re.sub(r"[^A-Z0-9 ]", " ", (n or "").upper())
    return {t for t in n.split() if len(t) >= 3 and t not in STOP and not t.isdigit()}


TRAILING = re.compile(r"(?<![A-Z0-9'])(?<!PAOLO )(?<!PIO )(?<!LEONE )(?<!EMANUELE )(?<!UMBERTO )(?<!FEDERICO )"
                      r"(?<!CARLO )(?<!GIOVANNI )(?<!PAPA )(I|II|III|IV|V|VI|VII|VIII|IX|X|XI|XII|XIII|XIV|XV|XVI|XVII|"
                      r"XVIII|XIX|XX|\d{1,2})(?:\s*-\s*[^-]*)?\s*$")


def ordinal(n: str, trailing: bool = False):
    """Numero d'ordine del circolo o dell'istituto nel nome. Con `trailing` (nomi MIM delle direzioni didattiche,
    0.5.1) vale anche il numero in fondo al nome, anche seguito da «- intitolazione»: «NOCERA INFERIORE IV» → 4,
    «D.D. PARTINICO I - LA FATA» → 1."""
    n = (n or "").upper()
    m = re.search(r"(?<![A-Z0-9])(\d{1,2})\s*.?\s*(CIRCOLO|C\.\s?D|CD|ISTITUTO|IST|I\.?\s?C|IC|COMPRENSIVO|CIRC)", n) or \
        re.search(r"(CIRCOLO|C\.D\.|CD|IC|I\.C\.|COMPRENSIVO|N\.|NR\.?|N\s)\s*(\d{1,2})(?![0-9])", n)
    if m:
        g = [x for x in m.groups() if x and x.isdigit()]
        if g:
            return int(g[0])
    m = re.search(r"(?<![A-Z])(I|II|III|IV|V|VI|VII|VIII|IX|X|XI|XII|XIII|XIV|XV|XVI|XVII|XVIII|XIX|XX|PRIMO|SECONDO|TERZO|"
                  r"QUARTO|QUINTO|SESTO|SETTIMO|OTTAVO|NONO|DECIMO)(?![A-Z])\s*.?\s*(CIRCOLO|C\.\s?D|CD|ISTITUTO|IST|"
                  r"COMPRENSIVO|CIRC)", n)
    if m:
        return ROMAN[m.group(1)]
    m = TRAILING.search(n.strip()) if trailing else None
    if m:
        return int(m.group(1)) if m.group(1).isdigit() else ROMAN[m.group(1)]
    return None


def geo_check(a: str, b: str) -> str:
    if not a or not b:
        return "unknown"
    if a == b:
        return "same_province"
    if any(a in g and b in g for g in GEO_GROUPS):
        return "compatible_province"
    return "mismatch"


class Mim:
    """Anagrafi MIM (scuole statali e province autonome) di tutti gli anni, indicizzate."""

    def __init__(self, ctx: Ctx):
        files = ctx.files("mim_school_registry")     # elenco esplicito di sources.py (0.5.1), in ordine di nome
        self.ist: dict[tuple, dict] = {}
        self.plessi: list[tuple] = []
        for f in files:
            with open(f, encoding="utf-8", errors="replace", newline="") as fh:
                for x in csv.DictReader(fh):
                    y, ic, sc = x["ANNOSCOLASTICO"], x["CODICEISTITUTORIFERIMENTO"].upper(), x["CODICESCUOLA"].upper()
                    d = self.ist.setdefault((y, ic), {"name": x["DENOMINAZIONEISTITUTORIFERIMENTO"], "hosts": set(),
                                                       "comuni": set(), "omni": set(), "annexed": False})
                    h = mim_host(x.get("SITOWEBSCUOLA"))
                    if h:
                        d["hosts"].add(h)
                    d["comuni"].add(x["CODICECOMUNESCUOLA"])
                    omni = (x.get("INDICAZIONESEDEOMNICOMPRENSIVO") or "").upper()
                    if MECC.fullmatch(omni or "-") and omni != ic:
                        d["omni"].add(omni)
                    car = (x.get("DESCRIZIONECARATTERISTICASCUOLA") or "").upper()
                    if sc == ic:
                        d["comune_sede"] = x["CODICECOMUNESCUOLA"]
                        # 0.5.1 (verifica dei dati): anche la sede «CONVITTO NAZIONALE» di un istituto che non è
                        # il convitto (es. BNIC85800N, CEIS001003: scuole annesse con un codice proprio)
                        if "ANNESS" in car or ("CONVITTO" in car and ic[2:4] not in ("VC", "VE")):
                            d["annexed"] = True
                    elif ("ANNESSO A CONVITTO" in car or "ANN. A EDUCANDATO" in car) and ic[2:4] not in ("VC", "VE"):
                        d["annexed"] = True        # plessi «annesso a convitto» di un istituto non convitto
                    self.plessi.append((y, ic, sc, x["CODICECOMUNESCUOLA"], norm_addr(x["INDIRIZZOSCUOLA"]),
                                        x["DENOMINAZIONESCUOLA"]))
        self.years = sorted({y for y, _ in self.ist})
        self.by_ist = defaultdict(list)
        self.by_addr = defaultdict(set)
        self.by_school = defaultdict(set)
        for p in self.plessi:
            y, ic, sc, com, addr, _ = p
            self.by_ist[(y, ic)].append(p)
            if addr:
                self.by_addr[(y, com, addr)].add(ic)
            self.by_school[(y, sc)].add(ic)
        self.codes_years = defaultdict(list)
        for (y, c) in self.ist:
            self.codes_years[c].append(y)
        for c in self.codes_years:
            self.codes_years[c].sort()

    def forward(self, code: str, maxhops: int = 4) -> tuple[list[tuple], str]:
        """Segue un codice istituto fino al 2026/27: (lista di (successore, metodo, voti, plessi), stato)."""
        code = code.upper()
        ys = self.codes_years.get(code)
        if not ys:
            return [], "code_not_in_mim"
        if LATEST in ys:
            return [(code, "same_code", 1, 1)], "active"
        ylast = ys[-1]
        ps = self.by_ist[(ylast, code)]
        for y in [y for y in self.years if y > ylast]:
            votes: Counter = Counter()
            for _, _, sc, com, addr, _ in ps:
                hit = self.by_school.get((y, sc)) or (self.by_addr.get((y, com, addr)) if addr else None)
                for h in sorted(hit or ()):
                    votes[h] += 1 / len(hit)
            if votes:
                res = []
                for c, v in sorted(votes.items(), key=lambda kv: (-kv[1], kv[0])):
                    if LATEST in self.codes_years[c] or maxhops == 0:
                        res.append((c, "plessi@" + y, round(v, 2), len(ps)))
                    else:
                        fw, _ = self.forward(c, maxhops - 1)
                        for c2, m2, _, _ in fw[:1]:
                            res.append((c2, "plessi@" + y + ">" + m2, round(v, 2), len(ps)))
                return res, "ceased_in_mim_after_" + ylast
        return [], "ceased_no_successor_after_" + ylast


class Resolver:
    """Codice istituto MIM 2026/27 → ente IPA (enti 1/12/2026)."""

    def __init__(self, ctx: Ctx, mim: Mim):
        self.mim = mim
        self.ipa = ctx.ipa_1201
        l33 = [x for x in self.ipa if x["Codice_Categoria"] == "L33"]
        self.by_miur = {x["Codice_MIUR"].upper(): x for x in l33 if x["Codice_MIUR"]}
        self.by_mail = defaultdict(list)
        for x in l33:
            for i in range(1, 6):
                m = (x["Mail%d" % i] or "").lower()
                if "@" in m and "istruzione.it" in m:
                    self.by_mail[m.split("@")[0].upper()].append(x)
        self.by_host = defaultdict(list)
        for x in self.ipa:
            h = mim_host(x["Sito_istituzionale"])
            if h:
                self.by_host[h].append(x)

    def _direct(self, code: str):
        if code in self.by_miur:
            return self.by_miur[code], "ipa_codice_miur"
        if len(self.by_mail.get(code, [])) == 1:
            return self.by_mail[code][0], "ipa_pec_meccanografico"
        return None, ""

    def resolve(self, code: str):
        code = code.upper()
        x, m = self._direct(code)
        if x:
            return x, m
        y = self.mim.codes_years.get(code, [LATEST])[-1]
        cand = {}
        for sc in sorted({p[2] for p in self.mim.by_ist[(y, code)]}):
            if sc in self.by_miur:
                cand[self.by_miur[sc]["Codice_IPA"]] = (self.by_miur[sc], "ipa_codice_miur_plesso")
            for z in self.by_mail.get(sc, []):
                cand[z["Codice_IPA"]] = (z, "ipa_pec_plesso")
        if len(cand) == 1:
            return list(cand.values())[0]
        info = self.mim.ist.get((y, code), {})
        # verificatore R01: sede dell'omnicomprensivo (prova per codice) prima del sito
        for omni in sorted(info.get("omni", ())):
            z, _ = self._direct(omni)
            if z:
                return z, "ipa_sede_omnicomprensivo"
        # scuola annessa a un convitto: il convitto (VC/VE) dello stesso comune è l'ente IPA
        if info.get("annexed"):
            com = info.get("comune_sede")
            conv = sorted({c for (yy, c), d in self.mim.ist.items() if yy == y and c[2:4] in ("VC", "VE")
                           and com and com in d["comuni"]})
            hits = [z for z in (self._direct(c)[0] for c in conv) if z]
            if len({z["Codice_IPA"] for z in hits}) == 1:
                return hits[0], "ipa_convitto_annesso"
        hc = {}
        for h in sorted(info.get("hosts", ())):
            for z in self.by_host.get(h, []):
                if z["Codice_Categoria"] == "L33":
                    hc[z["Codice_IPA"]] = z
        if len(hc) == 1:
            return list(hc.values())[0], "ipa_sito"
        return None, ""


class Schools:
    def __init__(self, ctx: Ctx):
        self.ctx = ctx

    @cached_property
    def mim(self) -> Mim:
        return Mim(self.ctx)

    @cached_property
    def res(self) -> Resolver:
        return Resolver(self.ctx, self.mim)

    def run(self) -> list[Decision]:
        ctx, mim = self.ctx, self.mim
        rows, facts, hist = ctx.run, ctx.facts, ctx.ipa_history
        fam: dict[str, set] = {}
        H = {cf for cf in rows if any(("Istruzione Statale" in a["cat"]) or a["code"].startswith("istsc_")
                                     for a in hist.get(cf, []))}
        self._indexes(rows, facts)
        for cf, r in rows.items():
            n, cat = (r["name"] or "").upper(), r["category_source"] or ""
            t = set()
            if USR.search(n) and not USR_NOT.search(n):
                t.add("usr")
            elif DSU.search(n):
                t.add("dsu")
            elif UNI.search(n):
                t.add("uni")
            elif AFAM.search(n):
                t.add("afam")
            if not t and not NOT_STATE.search(n) and not COMPANY_CAT.search(cat):
                if STATE_SCHOOL.search(n):
                    t.add("school")
                elif self.site_codes(cf)[0] or self.site_codes(cf)[1]:
                    t |= {"school", "site"}    # 0.5.1: il sito è quello di una scuola MIM o di un ente IPA L33
            if cf in H:
                t |= {"school", "ipa_hist"}
            if t:
                fam[cf] = t
        out: list[Decision] = []
        for cf in sorted(fam):
            if rows[cf]["reason"] in SKIP:
                continue
            if "school" in fam[cf]:
                d = self.decide_school(cf)
                if d:
                    out.append(d)
        out += self.usr_offices(fam)
        out += self.dsu(fam)
        return out

    # --- indici per sito e per comune ------------------------------------------------------------------------------
    def _indexes(self, rows, facts):
        mim = self.mim
        self.host_codes = defaultdict(set)
        host_year = defaultdict(set)
        for (y, c), d in mim.ist.items():
            for h in d["hosts"]:
                self.host_codes[h].add(c)
                host_year[(y, h)].add(c)
        shared = {h for (y, h), cs in host_year.items() if len(cs) > 1}
        hc: Counter = Counter()
        for cf in rows:
            for h in self.site_hosts(cf):
                hc[h] += 1
        platform = {h for h, n in hc.items() if n >= 3} | {h for h in self.host_codes if "." not in h or " " in h} | {
            "istruzione.it", "edu.it", "gov.it", "google.com", "sites.google.com", "digilander.libero.it",
            "xoomer.virgilio.it", "web.tiscali.it", "share.dschola.it", "share.dischola.it", "ospitiweb.indire.it",
            "cercalatuascuola.istruzione.it", "comprensivo.edu.it", "istitutocomprensivo.edu.it",
            "istitutocomprensivo.it", "istitutocomprensivo.gov.it", "istruzione.edu.it"}
        self.shared = shared | platform
        self.label_codes = defaultdict(set)
        label_year = defaultdict(set)
        for (y, c), d in mim.ist.items():
            for h in d["hosts"]:
                lab = self.label(h)
                if lab:
                    self.label_codes[lab].add(c)
                    label_year[(y, lab)].add(c)
        self.label_shared = {lab for (y, lab), cs in label_year.items() if len(cs) > 1}
        lc: Counter = Counter()
        for cf in rows:
            for h in self.site_hosts(cf):
                lc[self.label(h)] += 1
        self.label_shared |= {lab for lab, n in lc.items() if n >= 3}
        self.com_ist = defaultdict(set)
        for (y, ic, sc, com, addr, name) in mim.plessi:
            self.com_ist[com].add(ic)
        self.istat2cat = {}
        for rs in (self.ctx.ipa_1111, self.ctx.ipa_1201):
            for x in rs:
                if x["Codice_comune_ISTAT"] and x["Codice_catastale_comune"]:
                    self.istat2cat[x["Codice_comune_ISTAT"]] = x["Codice_catastale_comune"].upper()

    def site_hosts(self, cf: str) -> set[str]:
        f = self.ctx.facts.get(cf, {})
        hs = {mim_host(v) for v, _, _ in f.get("website", [])} | {mim_host(v) for v, _, _ in f.get("pvl_host", [])}
        hs.discard("")
        return hs

    def site_codes(self, cf: str) -> tuple[set[str], list[str]]:
        """(codici MIM, codici IPA L33 di un altro CF) il cui sito coincide con un sito del CF: host uguale o etichetta
        uguale, escluse le piattaforme e i siti condivisi da più scuole."""
        dcodes, ipa_host = set(), set()
        for h in sorted(self.site_hosts(cf)):
            if h in self.shared:
                continue
            dcodes |= self.host_codes.get(h, set())
            lab = self.label(h)
            if lab and lab in self.label_codes and lab not in self.label_shared:
                dcodes |= self.label_codes[lab]
            for x in self.res.by_host.get(h, []):
                if x["Codice_Categoria"] == "L33" and x["Codice_fiscale_ente"] != cf:
                    ipa_host.add(x["Codice_IPA"])
        return dcodes, sorted(ipa_host)

    def label(self, h: str) -> str:
        if h in getattr(self, "shared", set()) or h.count(".") < 1:
            return ""
        lab = re.sub(r"\.(edu\.it|gov\.it|it|eu|org|net|com|info|biz)$", "", h)
        return "" if "." in lab or len(lab) < 6 else lab

    def name_match(self, cf: str) -> tuple[list[dict], str]:
        mim, ctx = self.mim, self.ctx
        a = ctx.ausa(cf)
        if not a:
            return [], "no_ausa"
        cat = self.istat2cat.get(a["citta_codice"])
        if not cat:
            return [], "no_comune"
        name = ctx.run[cf]["name"] or a["denominazione"]
        want, nt, no = name_type(name), toks(name), ordinal(name)
        aaddr = norm_addr(a["indirizzo_odonimo"])
        cands = []
        for c in sorted(self.com_ist.get(cat, ())):
            if c[2:4] not in want:
                continue
            ys = mim.codes_years[c]
            names = sorted({mim.ist[(y, c)]["name"] for y in ys})
            mt = set().union(*[toks(x) for x in names])
            mo = {ordinal(x, trailing=c[2:4] == "EE") for x in names} - {None}
            addr_hit = bool(aaddr) and any(aaddr == p[4] for y in ys for p in mim.by_ist[(y, c)] if p[2] == c)
            score = len(nt & mt) * 2 + (2 if (no and no in mo) else 0) + (-3 if (no and mo and no not in mo) else 0) \
                + (3 if addr_hit else 0)
            cands.append({"code": c, "score": score, "tokens": sorted(nt & mt), "addr_hit": addr_hit,
                          "years": ys[0] + "-" + ys[-1], "mim_name": names[-1]})
        cands.sort(key=lambda x: (-x["score"], -int(x["years"][-6:]), x["code"]))
        seen, ded = set(), []
        for x in cands:
            if x["code"][2:] in seen:
                continue
            seen.add(x["code"][2:])
            ded.append(x)
        return ded, "ok"

    # --- scuole ---------------------------------------------------------------------------------------------------
    def succ_of(self, codes) -> list[dict]:
        det = []
        for c in sorted(codes):
            fw, st = self.mim.forward(c)
            if st == "active":
                x, m = self.res.resolve(c)
                det.append({"code": c, "status": "active", "succ": c, "method": "same_code", "share": 1.0, "votes": "",
                            "ipa": x, "ipa_method": m})
            elif fw:
                top = fw[0]
                x, m = self.res.resolve(top[0])
                det.append({"code": c, "status": "ceased_after_" + self.mim.codes_years[c][-1], "succ": top[0],
                            "method": top[1], "share": top[2] / max(top[3], 1), "votes": f"{top[2]}/{top[3]}",
                            "ipa": x, "ipa_method": m})
            else:
                det.append({"code": c, "status": "not_in_mim" if st == "code_not_in_mim" else st, "succ": "",
                            "method": "", "share": 0, "votes": "", "ipa": None, "ipa_method": ""})
        return det

    def decide_school(self, cf: str) -> Decision | None:
        ctx, r = self.ctx, self.ctx.run[cf]
        hist = ctx.ipa_history.get(cf, [])
        own, hcodes, hrec = set(), set(), []
        for h in hist:
            if h["code"].startswith("istsc_"):
                own.add(h["code"][6:].upper())
            m = MECC.search((h["mail"] or "").upper().split("@")[0]) if h["mail"] else None
            if m and "ISTRUZIONE.IT" in h["mail"].upper():
                hcodes.add(m.group(1).upper())
            hrec.append((h["ds"], h["code"], h["end"][:10]))
        hcodes |= own
        if not own:
            own = set(hcodes)
        hs = self.site_hosts(cf)
        dcodes, ipa_host = self.site_codes(cf)
        nm: list = []
        if hrec:
            rule, codes = "school_ipa_history", set(hcodes) or set(dcodes)
            own = own or set(dcodes)
        elif dcodes or ipa_host:
            rule, codes, own = "school_mim_website", set(dcodes), set(dcodes)
        else:
            nm, _ = self.name_match(cf)
            if nm and nm[0]["score"] >= 2 and (len(nm) == 1 or nm[0]["score"] > nm[1]["score"]):
                rule, codes = "school_mim_name", {nm[0]["code"]}
                own = set(codes)
            else:
                rule, codes = "school_type_only", set()
        det = self.succ_of(codes)
        aprov = (ctx.ausa(cf).get("citta_codice") or "")[:3]
        best, geo, flags = None, "", []
        if rule == "school_mim_website" and ipa_host:
            # 0.5.1 (verifica dei dati): tra i codici MIM del sito vale prima quello il cui ente IPA ha lo stesso sito
            det = sorted(det, key=lambda x: not (x["ipa"] and x["ipa"]["Codice_IPA"] in ipa_host))
        for x in det:
            if x["ipa"] and x["ipa"]["Codice_fiscale_ente"] != cf:
                g = geo_check(aprov, x["ipa"].get("Codice_comune_ISTAT", "")[:3])
                if g == "mismatch":
                    x["geo"] = "mismatch"
                    continue
                best, geo = x, g
                break
        if not best and ipa_host:
            for code in ipa_host:
                xi = ctx.ipa_code_1201[code]
                g = geo_check(aprov, xi.get("Codice_comune_ISTAT", "")[:3])
                if g != "mismatch":
                    best = {"code": "", "status": "", "succ": "", "method": "ipa_sito_uguale", "share": 0, "votes": "",
                            "ipa": xi, "ipa_method": "ipa_sito"}
                    geo = g
                    break
        # R04 (verificatore): candidati per nome deduplicati per linea di successione; padre se è uno solo
        if rule == "school_type_only":
            nm, _ = self.name_match(cf)
            ents = {}
            for c in [x["code"] for x in nm[:5] if x["score"] >= 2]:
                for x in self.succ_of({c}):
                    if x["ipa"] and x["ipa"]["Codice_fiscale_ente"] != cf:
                        ents.setdefault(x["ipa"]["Codice_IPA"], x)
            if len(ents) == 1:
                best = list(ents.values())[0]
                geo = geo_check(aprov, best["ipa"].get("Codice_comune_ISTAT", "")[:3])
                if geo == "mismatch":
                    best = None
                else:
                    flags.append("successor_uncertain")
        # R02 (verificatore): successore dal sito con tipo incompatibile o senza plessi nel comune AUSA → nome+comune
        if rule == "school_mim_website" and best and best.get("succ"):
            want = name_type(r["name"] or "")
            cat = self.istat2cat.get(ctx.ausa(cf).get("citta_codice", ""))
            in_com = cat and cat in self.mim.ist.get((LATEST, best["succ"]), {}).get("comuni", set())
            if best["succ"][2:4] not in want or not in_com:
                nm2, _ = self.name_match(cf)
                strong = nm2 and nm2[0]["score"] >= 4 and (len(nm2) == 1 or nm2[0]["score"] - nm2[1]["score"] >= 2)
                alt = self.succ_of({nm2[0]["code"]}) if strong else []
                if alt and alt[0]["ipa"] and alt[0]["ipa"]["Codice_fiscale_ente"] != cf:
                    best = alt[0]
                    geo = geo_check(aprov, best["ipa"].get("Codice_comune_ISTAT", "")[:3])
                    flags.append("successor_by_name_in_comune")
                else:
                    flags.append("successor_uncertain")
        parent = best["ipa"] if best and best.get("ipa") else None
        active = any(x["status"] == "active" for x in det)
        if parent and (best.get("share", 1) < 0.5 or ">" in best.get("method", "") or best["ipa_method"] == "ipa_sito"):
            flags.append("successor_uncertain")
        if any(x["status"] == "active" and not x["ipa"] for x in det) and not parent:
            flags.append("school_active_not_in_ipa")
        # esito
        conf = {"school_ipa_history": "measured", "school_mim_website": "measured"}.get(rule, "candidate")
        if rule == "school_mim_website" and geo not in ("same_province", "compatible_province"):
            conf = "candidate"
        ev = self.evidence(cf, rule, hrec, hs, dcodes, ipa_host, nm, det, best, geo)
        if parent:
            pcode, pcf, pname = parent["Codice_IPA"], parent["Codice_fiscale_ente"], parent["Denominazione_ente"]
            same_code_active = best["status"] == "active" and best["code"] in own
            if best["ipa_method"] == "ipa_convitto_annesso" and same_code_active:
                return Decision(cf, "school_annexed_to_boarding", "office", "office_of_ipa_entity", pcode, pcf, pname,
                                confidence="measured", evidence=ev, office_name=r["name"],
                                extra={"text": "Scuola annessa a un convitto nazionale (articolazione del convitto)",
                                       "flags": flags})
            if same_code_active and best["ipa_method"] in DIRECT_METHODS | {"ipa_sito"} and rule != "school_mim_website":
                reason = "already_in_ipa"
            else:
                reason = "merged_into_ipa_entity"
            return Decision(cf, rule, "status", reason, pcode, pcf, pname, confidence=conf, evidence=ev,
                            flag=";".join(sorted(set(flags))))
        if "school_active_not_in_ipa" in flags:
            return Decision(cf, rule, "flag", flag="school_active_not_in_ipa", confidence="candidate", evidence=ev)
        if rule == "school_ipa_history" and not det:
            reason = "ceased"            # cancellata da IPA, nessun codice MIM: cessazione dichiarata da IPA
        elif any(x["status"].startswith("ceased") or x["status"] == "not_in_mim" for x in det) or rule == "school_type_only":
            reason = "ceased"
        else:
            return None
        return Decision(cf, rule, "status", reason, confidence=conf if rule != "school_type_only" else "candidate",
                        evidence=ev, flag=";".join(sorted(set(flags))))

    def evidence(self, cf, rule, hrec, hs, dcodes, ipa_host, nm, det, best, geo) -> str:
        p = []
        if hrec:
            p.append("IPA storico: " + "; ".join(f"{a}:{b}:{c}" for a, b, c in sorted(set(hrec))[:3]))
        if dcodes or ipa_host:
            p.append("sito " + " ".join(sorted(hs)[:3]) + " → MIM " + (" ".join(sorted(dcodes)[:5]) or "-")
                     + (" / IPA stesso sito " + " ".join(ipa_host[:3]) if ipa_host else ""))
        if nm and rule in ("school_mim_name", "school_type_only"):
            p.append("nome+comune MIM: " + "; ".join(f"{x['code']} «{x['mim_name']}» {x['years']} punteggio {x['score']}"
                                                      for x in nm[:3]))
        if det:
            p.append("MIM " + " ".join(f"{x['code']} [{x['status']}]" for x in det))
        if best and best.get("succ"):
            p.append(f"successore MIM {best['succ']} ({best['method']}{' ' + best['votes'] if best['votes'] else ''})")
        if best and best.get("ipa"):
            x = best["ipa"]
            p.append(f"IPA {x['Codice_IPA']} CF {x['Codice_fiscale_ente']} via {best['ipa_method']} geo {geo}")
        p.append(f"ultimo anno L.190: {self.ctx.l190_year(cf) or '-'}")
        return scrub(" | ".join(p))

    # --- uffici scolastici e diritto allo studio ------------------------------------------------------------------
    def usr_offices(self, fam) -> list[Decision]:
        """Uffici scolastici periferici (R05). Ordine delle prove (0.5.1, verifica dei dati: niente più «CF più basso»
        tra gli uffici autonomi sullo stesso dominio):
        1. sezione AT su un dominio proprio (non piattaforma, non dominio di un ufficio autonomo): trovata dalla mappa
           AT → ente autonomo (regola 0.3 punto 3); altrimenti nessun cambio, segnalata;
        2. SFE: la UO «Ambito Territoriale di <provincia>» fattura con il CF di un ufficio autonomo → sua
           articolazione; con il CF di un'altra UO del MIM → articolazione del Ministero (m_pi);
        3. nessuna sezione AT, o sezione su una piattaforma o sul sito del Ministero → m_pi;
        4. sezione AT sul dominio di uffici autonomi → l'ufficio con la sezione AT identica, altrimenti l'ufficio
           scolastico regionale della stessa regione (SFE «RicezioneFatture…-<regione>»), altrimenti l'unico ufficio
           autonomo di quel dominio; se nessuno dei tre decide, nessun cambio, segnalata."""
        ctx = self.ctx
        mpi = ctx.ipa_entity("m_pi")
        auto = {cf: o for cf, o in ctx.overrides.items() if o.get("autonomy") == "autonomous"
                and o.get("parent_cf") == mpi[1]}
        head_at, head_dom = {}, defaultdict(set)
        for cf, o in sorted(auto.items()):
            at = re.search(r"https?://\S+", o.get("source", ""))
            url = at.group(0) if at else ctx.run.get(cf, {}).get("at_section_url", "")
            head_at[cf] = _url_key(url)
            if _reg_domain(host_of(url)):
                head_dom[_reg_domain(host_of(url))].add(cf)
        # SFE: CF di fatturazione delle UO del MIM (ambiti territoriali e uffici regionali)
        sfe_ambito, head_region = defaultdict(set), {}
        for x in ctx.sfe:
            if x["Codice_IPA"] != "m_pi":
                continue
            d, bcf = x["Descrizione_uo"].strip(), x["Codice_fiscale_sfe"].strip()
            m = re.match(r"(?i)ambito\s+territoriale\s+(?:di\s+)?(.+)$", d)
            if m:
                for place in re.split(r"(?i)\s+ed?\s+(?:di\s+)?", m.group(1)):
                    sfe_ambito[_place(place)].add((bcf, d))
            m = re.match(r"(?i)RicezioneFattureContabilita\w*-(.+)$", d)
            if m and bcf in auto:
                head_region[bcf] = _place(m.group(1))
        out = []
        for cf in sorted(fam):
            if "usr" not in fam[cf]:
                continue
            r = ctx.run[cf]
            if r["reason"] in SKIP or cf in auto:
                continue
            at_url, at_src = r.get("at_section_url", ""), r.get("at_section_source", "")
            h = host_of(at_url)
            dom = _reg_domain(h)
            base_ev = (f"denominazione di ufficio periferico del Ministero dell'istruzione (USR, ambito territoriale, "
                       f"ex provveditorato, CSA); CF assente da IPA e da SFE; ultimo anno L.190: "
                       f"{ctx.l190_year(cf) or '-'}")
            platform = not h or USR_PLATFORMS.search(h)
            # 1. dominio proprio
            if not platform and dom not in head_dom:
                if at_src == "at_map":
                    ev = base_ev + f"; sezione AT propria trovata dalla mappa AT: {at_url}"
                    out.append(Decision(cf, "school_office_mim", "office", "", *mpi, confidence="measured", evidence=ev,
                                        office_name=r["name"], basis="Ufficio con sito e sezione «Amministrazione "
                                        "trasparente» propri (trovata dalla mappa AT): regola 0.3 punto 3 della "
                                        "decisione office-aggregation-2026-12-01", extra={"autonomous": True,
                                                                                         "source": f"at_map: {at_url}"}))
                else:
                    out.append(Decision(cf, "school_office_mim", "flag", flag="own_domain_at_unverified",
                                        confidence="candidate", evidence=base_ev + f"; sezione AT candidata {at_url} "
                                        f"su dominio proprio, non confermata dalla mappa AT: resta com'è"))
                continue
            # 2. SFE: ambito territoriale della provincia dell'ufficio
            prov = _place(r.get("province", ""))
            where = set(prov.split()) if prov else set(_place(r["name"]).split())
            hits = {bd for place, bds in sfe_ambito.items() if place and set(place.split()) <= where for bd in bds}
            if len({b for b, _ in hits}) == 1:
                bcf, desc = sorted(hits)[0]
                sev = (f"; SFE: la UO «{desc}» del Ministero dell'istruzione fattura con il CF {bcf}"
                       + (f"; sezione AT {at_url}" if at_url else ""))
                if bcf in auto:
                    out.append(self._usr_member(cf, r, bcf, auto, base_ev + sev + f", ufficio autonomo", "measured"))
                else:
                    out.append(Decision(cf, "school_office_mim", "office", "office_of_ipa_entity", *mpi,
                                        confidence="measured", evidence=base_ev + sev + ", articolazione del Ministero",
                                        office_name=r["name"],
                                        extra={"text": "Ufficio periferico del Ministero dell'istruzione e del merito"}))
                continue
            # 3. nessuna sezione AT propria
            if platform:
                ev = base_ev + (f"; sezione AT su piattaforma o sito del ministero ({h})" if h else "; nessuna sezione AT")
                out.append(Decision(cf, "school_office_mim", "office", "office_of_ipa_entity", *mpi,
                                    confidence="candidate", evidence=ev, office_name=r["name"],
                                    extra={"text": "Ufficio periferico del Ministero dell'istruzione e del merito"}))
                continue
            # 4. dominio di uffici autonomi
            cands = sorted(head_dom[dom] - {cf})
            same = [x for x in cands if head_at.get(x) and head_at[x] == _url_key(at_url)]
            regional = [x for x in cands if head_region.get(x) and head_region[x] == _place(r.get("region", ""))]
            if len(same) == 1:
                head, why = same[0], "sezione AT identica a quella dell'ufficio autonomo"
            elif len(regional) == 1:
                head, why = regional[0], (f"ufficio scolastico regionale della stessa regione (SFE: «RicezioneFatture"
                                          f"…-{head_region[regional[0]]}»)")
            elif len(cands) == 1:
                head, why = cands[0], "unico ufficio autonomo con la sezione AT su quel dominio"
            else:
                out.append(Decision(cf, "school_office_mim", "flag", flag="own_domain_at_unverified",
                                    confidence="candidate", evidence=base_ev + f"; sezione AT {at_url} sul dominio {dom} "
                                    f"di più uffici autonomi ({' '.join(cands)}), nessuna prova che scelga: resta com'è"))
                continue
            ev = base_ev + f"; sezione AT {at_url} sul dominio {dom}: {why}"
            out.append(self._usr_member(cf, r, head, auto, ev, "candidate"))
        return out

    def _usr_member(self, cf: str, r: dict, head: str, auto: dict, ev: str, conf: str) -> Decision:
        hname = auto[head].get("office_name") or self.ctx.run.get(head, {}).get("name", "")
        return Decision(cf, "school_office_mim", "office", "office_of_autonomous_entity", "", head, hname,
                        confidence=conf, evidence=ev + f" {head} «{hname}»", office_name=r["name"], group="",
                        extra={"text": f"articolazione dell'ufficio scolastico autonomo «{hname}»"})

    def dsu(self, fam) -> list[Decision]:
        ctx = self.ctx
        l15 = [x for x in ctx.ipa_1201 if x["Codice_Categoria"] == "L15"
               and re.search(r"DIRITTO\s+ALLO\s+STUDIO|ERDIS|ALISEO|ADISU|A\.DI\.S\.U", x["Denominazione_ente"], re.I)]
        out = []
        for cf in sorted(fam):
            if "dsu" not in fam[cf] or ctx.run[cf]["reason"] in SKIP:
                continue
            reg = DSU_REGIONS.get((ctx.ausa(cf).get("citta_codice") or "")[:3], "")
            cand = [x for x in l15 if DSU_REGIONS.get(x["Codice_comune_ISTAT"][:3]) == reg] if reg else []
            if len(cand) != 1:
                continue   # verificatore: si esclude solo se il successore esiste ed è unico
            p = cand[0]
            ev = (f"CF assente da IPA e dallo storico IPA; ultimo anno L.190 {ctx.l190_year(cf) or '-'}; unico ente IPA "
                  f"di categoria L15 per il diritto allo studio nella regione {reg}: {p['Codice_IPA']} "
                  f"«{p['Denominazione_ente']}» CF {p['Codice_fiscale_ente']}; legge regionale di accorpamento non "
                  f"congelata (livello candidato)")
            out.append(Decision(cf, "student_aid_merged", "status", "merged_into_ipa_entity", p["Codice_IPA"],
                                p["Codice_fiscale_ente"], p["Denominazione_ente"], confidence="candidate", evidence=ev))
        return out


def _url_key(u: str) -> str:
    """URL confrontabile: senza schema, «www.» e barra finale, minuscolo."""
    u = re.sub(r"^[a-z]+://", "", (u or "").strip().lower())
    return re.sub(r"^www\d?\.", "", u).rstrip("/")


def _place(s: str) -> str:
    """Nome di luogo confrontabile (maiuscole ASCII, apostrofi e trattini come spazi, senza «di», «e», «della»)."""
    t = re.sub(r"[^A-Z0-9 ]", " ", norm(s))
    return " ".join(w for w in t.split() if w not in ("DI", "E", "ED", "DELLA", "DEL", "PER", "LA", "L"))


def _reg_domain(h: str) -> str:
    """Dominio registrato (ultime due etichette; tre per gov.it ed edu.it)."""
    parts = [p for p in (h or "").lower().split(".") if p]
    if len(parts) >= 3 and ".".join(parts[-2:]) in ("gov.it", "edu.it"):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def run(ctx: Ctx) -> list[Decision]:
    return Schools(ctx).run()
