"""Famiglia «cessati»: enti soppressi, fusi o accorpati, con la prova d'archivio o di legge; comuni già in IPA con un
altro CF; segnalazione delle società in liquidazione senza attività.

- `municipality_merged` (R02): «Comune di X» con CF assente da IPA e X nell'elenco ISTAT dei comuni soppressi
  (fusione o incorporazione, non scorporo); successore = comune di destinazione ISTAT, risolto in IPA per codice
  ISTAT; provvedimento dalla tabella ISTAT delle variazioni. Più la tabella rivista `municipality_aliases.csv` (nomi
  troncati in ANAC, fusioni del 2026 non ancora nei file ISTAT).
- `ipa_cancelled_body` (R03): ente di diritto pubblico cancellato da IPA (storico delle PEC e dei domicili digitali)
  senza alcun CIG 2024-2025 dopo la cancellazione; non per le categorie IPA di soggetti privati (stazioni
  appaltanti, gestori di pubblici servizi, società): lì la cancellazione non prova la cessazione. Successore solo per
  continuità della PEC (indirizzo del vecchio ente oggi su un solo ente IPA).
- `health_reform` (R05) e `local_body_suppressed` (R06): tabelle riviste per CF con legge, decorrenza e successore
  (`visibilita_pa/registry/pruning/health_reforms.csv`, `local_bodies.csv`, leggi in `laws.csv`).
- `municipality_other_cf` (R08): «Comune di X» attivo, già in IPA con lo stesso codice ISTAT ma un altro CF.
- segnalazione `liquidation_no_cig` (R10): società che il MEF 2023 dà in liquidazione, in procedura concorsuale o
  inattive, senza CIG 2024-2025: restano incluse.
Le camere di commercio (R04) e le autorità portuali (R09) sono in justice_other.py (stessi CF e successori), le
scuole (R01) in schools.py; i «dormienti» (R07) sono respinti dal verificatore e non si applicano.
Correzioni dei verificatori (1/12/2026, verify-cessati): AC Asti e ASBUC Acquavella in revisione, IPAB con nota
«forse trasformata», tre aziende sanitarie aggiunte, conteggi CIG per codice distinto.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
import zipfile
from collections import defaultdict

from .common import Ctx, Decision, ROOT, read_csv

REG = ROOT / "visibilita_pa" / "registry" / "pruning"
CIG_CHECK_LAST_CESS = "2025-09-30"   # la prova «nessun CIG dopo» vale se restano almeno 3 mesi di dati
NON_PA_IPA_CATEGORIES = {"Stazioni Appaltanti", "Gestori di Pubblici Servizi", "Societa' in Conto Economico Consolidato",
                         "Stazioni Appaltanti Gestori di Pubblici Servizi"}
SCHOOL_CAT = "Istituti di Istruzione Statale di Ogni Ordine e Grado"
COMUNI_CAT = "Comuni e loro Consorzi e Associazioni"
REVIEW_R03 = {"00086810058": "comunicazione L.190 per il 2023, dopo la cancellazione da IPA (2022)",
              "84003460650": "amministrazione separata di usi civici: dominio collettivo di diritto privato "
                             "(L. 168/2017), la cancellazione non prova la cessazione"}
IPAB = {"00394940043", "82000910040", "00434410270", "02233740238"}
LIQUIDATION = ("In liquidazione volontaria o scioglimento", "Soggetta a procedure concorsuali", "Inattiva")


def _norm_com(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().upper()
    s = re.sub(r"^\s*(AMMINISTRAZIONE COMUNALE|COMUNE)\s+(DI|DE|D'|DEL|DELLA|DELLE|DEI)?\s*", "", s.strip())
    s = re.sub(r"\(.*?\)", " ", s).replace("'", " ")
    return re.sub(r"[^A-Z0-9]+", " ", s).strip()


def _zip_csv(path, suffix: str) -> list[dict]:
    with zipfile.ZipFile(path) as z:
        name = next(n for n in sorted(z.namelist()) if n.endswith(suffix))
        return list(csv.DictReader(io.StringIO(z.read(name).decode("latin1")), delimiter=";"))


def cig_index(ctx: Ctx, cfs: set[str]) -> dict[str, dict[str, str]]:
    """{cf: {cig: data di pubblicazione}} dai 24 file CIG 2024-2025: il CF come stazione appaltante o delegante."""
    out: dict[str, dict[str, str]] = defaultdict(dict)
    for z in sorted(ctx.inp("anac-cig").glob("cig_csv_*.zip")):
        with zipfile.ZipFile(z) as zz, zz.open(sorted(zz.namelist())[0]) as fh:
            rd = csv.reader(io.TextIOWrapper(fh, encoding="utf-8", errors="replace"), delimiter=";")
            h = next(rd)
            i_cig, i_d, i_sa, i_del = (h.index("cig"), h.index("data_pubblicazione"),
                                       h.index("cf_amministrazione_appaltante"), h.index("CF_SA_DELEGANTE"))
            for row in rd:
                if len(row) <= max(i_cig, i_d, i_sa, i_del):
                    continue
                for c in (row[i_sa], row[i_del]):
                    c = c.strip().upper()
                    if c in cfs:
                        cig, d = row[i_cig], row[i_d][:10]
                        prev = out[c].get(cig)
                        out[c][cig] = d if prev is None or d < prev else prev
    return out


class Ceased:
    def __init__(self, ctx: Ctx):
        self.ctx = ctx
        self.ipa = ctx.ipa_1111
        self.cig = cig_index(ctx, set(ctx.run))

    def n_cig(self, cf: str, after: str = "") -> int:
        return sum(1 for d in self.cig.get(cf, {}).values() if d > after)

    def act(self, cf: str) -> str:
        c = self.cig.get(cf, {})
        last = max(c.values()) if c else ""
        return f"ultimo anno L.190 {self.ctx.l190_year(cf) or '-'}; CIG 2024-2025: {len(c)}" + (f" (ultimo {last})" if last else "")

    def run(self) -> list[Decision]:
        out = []
        out += self.municipalities()
        out += self.ipa_cancelled()
        out += self.reviewed("health_reform", "health_reforms.csv")
        out += self.reviewed("local_body_suppressed", "local_bodies.csv")
        out += self.liquidation()
        return out

    # --- comuni --------------------------------------------------------------------------------------------------
    def municipalities(self) -> list[Decision]:
        ctx = self.ctx
        sop = [r for r in _zip_csv(ctx.inp("istat/Elenco-comuni-soppressi.zip"), "Elenco comuni soppressi.csv")
               if r.get("Comune soppresso per scorporo") != "1" and r.get("Codice Comune")]
        var = _zip_csv(ctx.inp("istat/Variazioni-amministrative-e-territoriali-dal-1991.zip"), "dal_01011991.csv")
        with open(ctx.inp("istat/Elenco-comuni-italiani.csv"), encoding="latin1", newline="") as f:
            cur = list(csv.reader(f, delimiter=";"))[1:]
        sigla_to_uts = {r[14]: r[11] for r in cur}
        ipa_by_istat = {}
        for x in self.ipa:
            if x["Codice_Categoria"] == "L6":
                ipa_by_istat.setdefault(x["Codice_comune_ISTAT"], x)
        law_by_code = {}
        var_es = [v for v in var if v["Tipo variazione"].strip() in ("ES", "AQES")]
        for v in var_es:
            law_by_code.setdefault(v["Codice Comune formato alfanumerico"], v["Provvedimento e Documento"])
        sop_by = defaultdict(list)
        for i, r in enumerate(sop):
            d = r["Data evento"].split("/")
            r["_date"] = (d[2], d[1], d[0], i) if len(d) == 3 else ("9999", "", "", i)
            sop_by[_norm_com(r["Denominazione Comune"])].append(r)
        cur_by = defaultdict(list)
        for r in cur:
            cur_by[_norm_com(r[6])].append(r)
            if _norm_com(r[5]) != _norm_com(r[6]):
                cur_by[_norm_com(r[5])].append(r)

        def fw(x):
            x = _norm_com(x)
            return x.split()[0] if x else ""

        def prov_ok(prov, sigla):
            uts = sigla_to_uts.get(sigla, "")
            return (not prov) or (not uts) or fw(prov) == fw(uts)

        out = []
        aliases = {r["cf"]: r for r in read_csv(REG / "municipality_aliases.csv")}
        for cf, r in ctx.run.items():
            if r["included"] != "true" or not re.match(r"^\s*(COMUNE|AMMINISTRAZIONE COMUNALE)\s", r["name"], re.I):
                continue
            if cf in aliases:
                a = aliases[cf]
                pcode, pcf, pname = ctx.ipa_entity(a["successor_ipa_code"])
                out.append(Decision(cf, "municipality_merged", "status", "merged_into_ipa_entity", pcode, pcf, pname,
                                    confidence="candidate", evidence=f"{a['evidence']}; {self.act(cf)} (tabella rivista)"))
                continue
            k = _norm_com(r["name"])
            prov = (r["province"] or "").upper()
            sp = sop_by.get(k, [])
            if sp:
                if prov and len(sp) > 1:
                    sp2 = [s for s in sp if prov_ok(prov, s["Sigla Automobilistica"])]
                    sp = sp2 or sp
                sp = sorted(sp, key=lambda s: s["_date"])
                last = sp[-1]
                succ = list(dict.fromkeys(s["Codice del Comune associato alla variazione"] for s in sp))
                ip = [ipa_by_istat.get(s) for s in succ]
                ip = [x for x in ip if x]
                if len(ip) != 1:
                    continue
                x = ip[0]
                law = law_by_code.get(last["Codice Comune"], "")
                ev = (f"ISTAT, comuni soppressi: {last['Denominazione Comune']} ({last['Sigla Automobilistica']}) cod. "
                      f"{last['Codice Comune']} soppresso il {last['Data evento']} → "
                      f"{last['Denominazione Comune associato alla variazione']} cod. "
                      f"{last['Codice del Comune associato alla variazione']}; provvedimento: {law or 'n.d.'}; "
                      f"successore IPA {x['Codice_IPA']} CF {x['Codice_fiscale_ente']}; {self.act(cf)}")
                if not prov_ok(prov, last["Sigla Automobilistica"]):
                    ev += f"; provincia AUSA {prov} diversa dalla sigla ISTAT (province riordinate)"
                if cur_by.get(k):
                    ev += "; esiste un comune attivo omonimo: provincia AUSA verificata"
                out.append(Decision(cf, "municipality_merged", "status", "merged_into_ipa_entity", x["Codice_IPA"],
                                    x["Codice_fiscale_ente"], x["Denominazione_ente"], confidence="measured", evidence=ev))
                continue
            if any(_norm_com(v["Denominazione Comune"]) == k for v in var_es):
                continue
            act = cur_by.get(k, [])
            if prov and len(act) > 1:
                a2 = [a for a in act if a[11].upper() == prov]
                act = a2 or act
            if not act:
                continue
            a = act[0]
            x = ipa_by_istat.get(a[4])
            if not x or x["Codice_fiscale_ente"] == cf:
                continue
            ev = (f"ISTAT comune attivo {a[6]} cod. {a[4]}; in IPA {x['Codice_IPA']} con CF {x['Codice_fiscale_ente']} "
                  f"(diverso dal CF ANAC {cf}); {self.act(cf)}")
            out.append(Decision(cf, "municipality_other_cf", "status", "already_in_ipa", x["Codice_IPA"],
                                x["Codice_fiscale_ente"], x["Denominazione_ente"], confidence="measured", evidence=ev))
        return out

    # --- enti cancellati da IPA ---------------------------------------------------------------------------------
    def ipa_cancelled(self) -> list[Decision]:
        ctx = self.ctx
        codes_now = {x["Codice_IPA"] for x in self.ipa}
        hist = defaultdict(list)
        for cf, hs in ctx.ipa_history.items():
            for h in hs:
                if h["ds"] in ("pec_ente_storico", "domicili_digitali_cessati") and h["code"] not in codes_now:
                    hist[cf].append(h)
        mails = defaultdict(set)
        for x in self.ipa:
            for i in range(1, 6):
                m = (x[f"Mail{i}"] or "").strip().lower()
                if m:
                    mails[m].add(x["Codice_IPA"])
        out = []
        for cf, r in ctx.run.items():
            hs = hist.get(cf)
            if r["included"] != "true" or not hs:
                continue
            first = hs[0]
            if first["cat"] == SCHOOL_CAT:
                continue
            codes = ";".join(sorted({h["code"] for h in hs}))
            last = max(h["end"] for h in hs)[:10]
            pc = self.n_cig(cf, last)
            succ = sorted({c for h in hs for c in mails.get((h["mail"] or "").strip().lower(), ()) if
                           len(mails[(h["mail"] or "").strip().lower()]) == 1})
            ev = (f"IndicePA: codice {codes} («{first['cat']}») cancellato, ultima cessazione {last}; {self.act(cf)}; "
                  f"CIG dopo la cancellazione: {pc}")
            if first["cat"] in NON_PA_IPA_CATEGORIES or pc > 0 or last > CIG_CHECK_LAST_CESS or cf in REVIEW_R03 or (
                    first["cat"] == COMUNI_CAT and r["name"].upper().startswith("COMUNE")):
                continue   # resta com'è: la segnalazione removed_from_ipa (justice_other) dice la cancellazione
            flag = ""
            if cf in IPAB:
                ev += "; IPAB: forse trasformata in persona giuridica di diritto privato senza cambiare CF"
                flag = "ipab_possibly_privatised"
            if len(succ) == 1:
                pcode, pcf, pname = ctx.ipa_entity(succ[0])
                out.append(Decision(cf, "ipa_cancelled_body", "status", "merged_into_ipa_entity", pcode, pcf, pname,
                                    confidence="measured", evidence=ev + f"; la PEC del vecchio ente è oggi di {pcode}",
                                    flag=flag))
            else:
                out.append(Decision(cf, "ipa_cancelled_body", "status", "ceased", confidence="measured", evidence=ev,
                                    flag=flag))
        return out

    # --- tabelle riviste per legge ---------------------------------------------------------------------------------
    def reviewed(self, rule: str, fname: str) -> list[Decision]:
        ctx = self.ctx
        laws = {r["law_id"]: r for r in read_csv(REG / "laws.csv")}
        out = []
        for t in read_csv(REG / fname):
            cf = t["cf"]
            if cf not in ctx.run:
                continue
            if ctx.run[cf]["name"] and ctx.run[cf]["name"] != t["name_expected"]:
                raise ValueError(f"{fname}: denominazione diversa per {cf}")
            lw = laws[t["law_id"]]
            eff = t["effective_date"]
            after = eff if len(eff) == 10 else f"{eff}-12-31"
            ev = (f"{lw['citation']}; decorrenza {eff}; CIG dopo la decorrenza: {self.n_cig(cf, after)}; {self.act(cf)}"
                  + (f"; {t['successor_note']}" if t["successor_note"] else ""))
            conf = "measured" if lw["text_checked"] == "yes" else "candidate"
            if t["successor_ipa_code"]:
                pcode, pcf, pname = ctx.ipa_entity(t["successor_ipa_code"])
                out.append(Decision(cf, rule, "status", "merged_into_ipa_entity", pcode, pcf, pname, confidence=conf,
                                    evidence=ev + f"; successore in IPA {pcode}"))
            else:
                out.append(Decision(cf, rule, "status", "ceased", confidence=conf, evidence=ev))
        return out

    def liquidation(self) -> list[Decision]:
        out = []
        for cf, r in self.ctx.run.items():
            if r["included"] == "true" and r["legal_status"] in LIQUIDATION and not self.cig.get(cf):
                out.append(Decision(cf, "liquidation_no_cig", "flag", flag="liquidation_no_cig", confidence="measured",
                                    evidence=f"stato MEF 2023: {r['legal_status']}; nessun CIG 2024-2025 (stazione "
                                             f"appaltante o delegante); ultimo anno L.190 {self.ctx.l190_year(cf) or '-'}"))
        return out


def run(ctx: Ctx) -> list[Decision]:
    return Ceased(ctx).run()

