"""Ingressi comuni delle regole di sfoltimento: solo lettura, solo copie congelate (vedi sources.py).

`Ctx(data_root)` carica ogni ingresso una volta sola, quando serve. `data_root` è la cartella che contiene `lavoro/`
(di default la radice del repository): così le regole si rifanno da un clone pulito con le copie delle fonti.
"""
from __future__ import annotations

import csv
import gzip
import json
import re
import sqlite3
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from urllib.parse import urlsplit

from . import sources as src

ROOT = src.ROOT
BASE_RUN = ROOT / "data" / "runs" / "indicepa-expand-extension-2026-11"
OFFICE_REASONS = ("office_of_ipa_entity", "office_of_autonomous_entity")
csv.field_size_limit(1 << 28)


@dataclass
class Decision:
    """Una riga decisa da una regola. `kind`: `office` (riga di office_rules.csv), `status` (motivo in
    entity_status.csv) o `flag` (segnalazione che non cambia il motivo)."""
    cf: str
    rule_id: str
    kind: str
    reason: str = ""                 # motivo nuovo (vuoto per i flag)
    parent_ipa_code: str = ""
    parent_cf: str = ""
    parent_name: str = ""
    confidence: str = "candidate"
    evidence: str = ""
    flag: str = ""                   # codice della segnalazione (kind = flag), o segnalazione aggiunta alla riga
    office_name: str = ""            # office: denominazione leggibile dell'articolazione
    group: str = ""                  # office: corpo o forza (ente autonomo di appartenenza)
    basis: str = ""                  # office: base giuridica
    extra: dict = field(default_factory=dict)


def norm(s: str) -> str:
    """Maiuscole ASCII senza accenti, spazi compressi."""
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().upper()


def host_of(url: str) -> str:
    u = (url or "").strip()
    if not u:
        return ""
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", u):
        u = "http://" + u
    try:
        return (urlsplit(u).hostname or "").lower()
    except ValueError:
        return ""


def path_of(url: str) -> str:
    u = (url or "").strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", u):
        u = "http://" + u
    try:
        return urlsplit(u).path
    except ValueError:
        return ""


def scrub(text: str) -> str:
    """Niente indirizzi di posta nell'evidenza: «x@dominio» diventa «casella su dominio»."""
    return re.sub(r"[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+\.[A-Za-z]{2,})", r"casella su \1", text or "")


def read_csv(p: Path, delimiter: str = ",") -> list[dict]:
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=delimiter))


class Ctx:
    def __init__(self, data_root: Path = ROOT, base_run: Path = BASE_RUN):
        self.data_root = Path(data_root)
        self.base_run = Path(base_run)

    def lav(self, rel: str) -> Path:
        return self.data_root / rel

    def inp(self, rel: str) -> Path:
        return self.data_root / src.INPUTS_REL / rel

    def files(self, source_id: str) -> list[Path]:
        """File della fonte con elenco esplicito (sources.py), in ordine di nome; errore se uno manca o c'è un file
        in più."""
        return src.files_of(src.BY_ID[source_id], self.data_root)

    # --- run di partenza ------------------------------------------------------------------------------------------
    @cached_property
    def run(self) -> dict[str, dict]:
        """{cf: riga} del run 0.4 (incluse e non incluse), in ordine di CF."""
        rows = read_csv(self.base_run / "extension.csv") + read_csv(self.base_run / "not-included.csv")
        return {r["cf"]: r for r in sorted(rows, key=lambda r: r["cf"])}

    # --- ANAC -----------------------------------------------------------------------------------------------------
    @cached_property
    def l190(self) -> dict[str, list[dict]]:
        out = defaultdict(list)
        with gzip.open(self.lav("lavoro/beta/enti.csv.gz"), "rt", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                out[r["cf"]].append(r)
        return out

    def l190_url(self, cf: str) -> str:
        urls = sorted({r["url_l190"] for r in self.l190.get(cf, []) if r.get("url_l190")})
        return urls[-1] if urls else ""

    @cached_property
    def ausa_all(self) -> dict[str, list[dict]]:
        out = defaultdict(list)
        for r in read_csv(self.lav("lavoro/ausa/stazioni-appaltanti_csv.csv"), ";"):
            out[r["codice_fiscale"].strip().upper()].append(r)
        return out

    def ausa(self, cf: str) -> dict:
        """La registrazione AUSA del CF: la prima ATTIVA, altrimenti la prima."""
        rs = self.ausa_all.get(cf) or []
        return sorted(rs, key=lambda r: r.get("stato") != "ATTIVO")[0] if rs else {}

    # --- IndicePA -------------------------------------------------------------------------------------------------
    @cached_property
    def ipa_1111(self) -> list[dict]:
        return read_csv(self.lav("lavoro/ipa/enti-2026-11-11.csv"))

    @cached_property
    def ipa_1201(self) -> list[dict]:
        return read_csv(self.inp("ipa/enti-2026-12-01.csv"))

    @cached_property
    def ipa_cf_1111(self) -> dict[str, dict]:
        return {r["Codice_fiscale_ente"].strip(): r for r in self.ipa_1111 if r["Codice_fiscale_ente"].strip()}

    @cached_property
    def ipa_code_1111(self) -> dict[str, dict]:
        return {r["Codice_IPA"]: r for r in self.ipa_1111}

    @cached_property
    def ipa_cf_1201(self) -> dict[str, dict]:
        return {r["Codice_fiscale_ente"].strip(): r for r in self.ipa_1201 if r["Codice_fiscale_ente"].strip()}

    @cached_property
    def ipa_code_1201(self) -> dict[str, dict]:
        return {r["Codice_IPA"]: r for r in self.ipa_1201}

    def ipa_entity(self, code: str) -> tuple[str, str, str]:
        """(codice, CF, denominazione) dal dump del run (11/11), altrimenti da quello del 1/12."""
        r = self.ipa_code_1111.get(code) or self.ipa_code_1201.get(code)
        if not r:
            raise KeyError(f"ente IPA {code} assente dai dump")
        return code, r["Codice_fiscale_ente"].strip(), r["Denominazione_ente"].strip()

    @cached_property
    def sfe(self) -> list[dict]:
        return read_csv(self.lav("lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv"))

    @cached_property
    def sfe_cfs(self) -> dict[str, str]:
        out = {}
        for r in self.sfe:
            out.setdefault(r["Codice_fiscale_sfe"].strip(), r["Codice_IPA"])
        return out

    @cached_property
    def ou_interior(self) -> list[dict]:
        return json.load(open(self.inp("ipa/ou-interno.json"), encoding="utf-8"))["result"]["records"]

    @cached_property
    def ou(self) -> list[dict]:
        return read_csv(self.inp("ipa/ou-reduced.csv"))

    @cached_property
    def ipa_history(self) -> dict[str, list[dict]]:
        """{CF: righe} da pec-ente-storico, aoo-cessate e domicili-digitali-cessati: codice IPA, categoria, data di
        cessazione, casella (solo per ricavare il codice meccanografico delle scuole, mai scritta nelle uscite)."""
        out = defaultdict(list)
        for fn, ds in (("pec-ente-storico.csv", "pec_ente_storico"), ("aoo-cessate.csv", "aoo_cessate"),
                       ("domicili-digitali-cessati.csv", "domicili_digitali_cessati")):
            for x in read_csv(self.inp("ipa/" + fn)):
                out[x["Codice_fiscale_ente"].strip()].append({
                    "ds": ds, "code": x["Codice_IPA"], "name": x["Denominazione_ente"],
                    "cat": x.get("Nome_Categoria", ""), "end": x.get("Data_cessazione", ""),
                    "start": x.get("Data_pubblicazione", ""),
                    "mail": x.get("pec") or x.get("Domicilio_digitale") or x.get("Mail1") or ""})
        return out

    # --- registro -------------------------------------------------------------------------------------------------
    @cached_property
    def overrides(self) -> dict[str, dict]:
        return {r["office_cf"]: r for r in read_csv(ROOT / "visibilita_pa/registry/office_overrides.csv")}

    # --- fatti congelati di indicepa-expand -----------------------------------------------------------------------
    @cached_property
    def facts(self) -> dict[str, dict[str, list[tuple[str, str, str]]]]:
        con = sqlite3.connect(f"file:{self.lav('lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite')}?mode=ro",
                              uri=True)
        f: dict = defaultdict(lambda: defaultdict(list))
        for cf, fld, value, source, conf in con.execute(
                "SELECT cf, field, value, source, confidence FROM facts ORDER BY cf, field, source, value"):
            f[cf][fld].append((value or "", source, conf))
        con.close()
        return f

    def l190_year(self, cf: str) -> int:
        return max([int(v) for v, _, _ in self.facts.get(cf, {}).get("l190_year", []) if v.isdigit()] or [0])

    # --- MEF ------------------------------------------------------------------------------------------------------
    @cached_property
    def mef(self) -> dict[str, list[dict]]:
        out = defaultdict(list)
        with open(self.lav("lavoro/mef/dati_partecipazioni_anno_2023.csv"), encoding="latin-1", newline="") as f:
            for r in csv.DictReader(f, delimiter=";"):
                cf = re.sub(r"[^0-9A-Z]", "", (r.get("Partecipata Codice Fiscale") or "").upper())
                if cf:
                    out[cf].append(r)
        return out
