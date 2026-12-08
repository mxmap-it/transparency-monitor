"""Controllo di coerenza dei numeri fra run.json, cubo delle esenzioni, manifest, documenti, hub e pagine (W1-14,
gap PUBLIC-23 del piano docs/MEASUREMENT-GOAL-2026-12.md). Legge soltanto: non modifica builder, dati o pagine.

Per ogni affermazione numerica o di stato (una pagina dice «X», la fonte dice «Y») produce un esito:
- `ok`        i due valori coincidono;
- `known`     discrepanza già nota, con il pacchetto che la chiude (`KNOWN`);
- `new`       discrepanza non nota: va capita;
- `resolved`  una voce di `KNOWN` ormai coerente, oppure che nessun controllo emette più: va tolta da `KNOWN` (o il
              controllo va aggiornato);
- `excluded`  promessa esclusa per decisione dichiarata (RUP, stato delle notifiche, rendiconto ANAC: nessuna
              comunicazione per decisione di Fabio del 1/12/2026): mai «mancante»;
- `skipped`   un ingresso manca (per esempio nella CI, dove `build/` e `lavoro/` non ci sono) o non è leggibile da
              questo utente (DB dei lavori: si leggono come il loro proprietario, mxmap.it).

Un'affermazione attesa che non si trova più in una pagina che c'è (la dicitura è cambiata) è sempre `new`
(«affermazione non trovata»), anche se la sua voce è in `KNOWN`: una discrepanza nota non sparisce in silenzio
(invariance-0.2, correzione della verifica di W1-14). I DB si aprono solo in lettura (`mode=ro`), anche dentro i
moduli importati (countercheck.items()).

Aree: run.json (somme interne, note, versioni), esenzioni (cubo, famiglie, livello 0, Monitor), manifest dei run
pubblicati (sha256, metodo registrato, commit, LATEST), FINALIZATION, hub, pagine pubbliche, Monitor interno
(build/site-real), promesse di SPECIFICA §2 con le esclusioni dichiarate, registro delle versioni.

Uso (i DB in WAL si leggono come mxmap.it):
    sudo -u mxmap.it -H bash -lc 'cd /home/mxmap.it/visibilita-pa && .venv/bin/python tools/check_coherence.py --report'
    .venv/bin/python tools/check_coherence.py --json            # esiti per la macchina
    .venv/bin/python tools/check_coherence.py --fast            # senza le letture pesanti (level1.csv, controprova)
Codici d'uscita: 0 tutto coerente (o solo `known` con --allow-known); 1 solo discrepanze note; 2 almeno una nuova.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import importlib.util
import json
import os
import pwd
import re
import sqlite3
import subprocess
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

# Discrepanze note: id → (pacchetto che le chiude, nota). Gli id sono stabili (area.oggetto).
KNOWN: dict[str, tuple[str, str]] = {
    "run.method_version": ("W2-6/W2-7", "method_version scritto a mano in make_real_data, non composto con "
                                        "versions.run_method_version() dagli ingressi del run e dalle regole del "
                                        "build"),
    "run.source_countercheck_rows": ("W2-7", "run.json è una fotografia del 1/12 22:10Z: la controprova avanza ogni "
                                             "notte, il run si rigenera con W2-7"),
    "exemptions.monitor_counts_raw": ("W2-1 (D2)", "il Monitor somma C1-bis e C1 grezzi nei totali, le Esenzioni "
                                                   "contano le sole non conformità candidate (PVL-02, PUBLIC-01)"),
    "exemptions_page.run_published": ("W2-5/W2-7", "exemptions.html rimanda a runs/pvl-exemptions-2026-11 «destinato» "
                                                   "al repo dati, che non c'è ancora in data/runs (PVL-09)"),
    "manifest.2026-11-pilot.code_repo": ("W1-11", "il manifest del pilota cita il vecchio nome del repo; il commit "
                                                  "è quello di pubblicazione, non di esecuzione (PUBLIC-10)"),
    "finalization.countercheck_urls": ("W2-6", "FINALIZATION dice 55.500 URL; il denominatore è countercheck.items(), "
                                               "cresciuto con le fonti nuove di W1-1 e W1-3 (un solo denominatore)"),
    "finalization.level1_states": ("W2-6", "FINALIZATION è una fotografia: la controprova avanza e il 1/12 alle "
                                           "22:50Z W1-1 ha rimesso in coda 711 righe del periodo conteso (ca39f08)"),
    "finalization.level1_states_confirmed": ("W2-6", "come finalization.level1_states: confermati e candidati da casa "
                                                     "cambiano con la controprova"),
    "finalization.countercheck_eta": ("W2-6", "FINALIZATION stima la fase 1 in «1,5–2 giorni» (AT-19)"),
    "finalization.at_map_entities": ("W2-6", "FINALIZATION dice 11.341 enti con sezione AT: dati del 24/11"),
    "finalization.indicepa_expand_entities": ("W2-6", "FINALIZATION dice 6.933 enti, il run pubblicato ne ha 6.932 "
                                                      "(trovata da W1-14)"),
    "hub.countercheck_denominator": ("W2-6", "l'hub dice 38.297 candidati (numero scritto nel builder), il "
                                             "denominatore è countercheck.items()"),
    "hub.countercheck_tested": ("W2-6", "l'hub è una fotografia oraria: gli URL provati da casa crescono durante la "
                                        "notte"),
    "hub.cross_pvl_status": ("W2-6", "l'hub dice cross-pvl «fermo» con il .finished presente"),
    "hub.tunnel_ps1": ("W1-1", "l'hub dà attivo il vecchio tools/residential/tunnel.ps1 (OPS-25, verifica del 2/12)"),
    "hub.gate_r1_4": ("W1-15/W2-6", "l'hub elenca R1.4 fra i gate aperti, ma la revisione è approvata (AT-19)"),
    "public.dummy_method_version": ("W1-13", "il dummy pubblico dichiara il metodo 1.2.1"),
    "public.dummy_rup_pec": ("W2-5", "il dummy pubblico ha la pagina RUP, l'Approfondimento e la card PEC "
                                     "(PUBLIC-12)"),
    "public.summary_2026_11_07_superseded": ("W1-15", "la sintesi del 7/11 non ha il riquadro «superata» "
                                                      "(PUBLIC-16, D10)"),
    "promise.violation_entities": ("W2-1/W2-2", "pagine di violazione con i soli «primi 20» enti, non l'elenco "
                                                "completo scaricabile (SPECIFICA §2.5)"),
    "promise.at_map_page": ("W2-5", "pagina «Mappa AT» non ancora costruita (AT-11, FINALIZATION §3)"),
    "promise.monthly_trend": ("W2-9/W3-1", "un solo mese: il trend mensile parte dal secondo run"),
}

# Promesse escluse per decisione dichiarata: non sono mancanti.
EXCLUSIONS: dict[str, tuple[str, str]] = {
    "promise.rup_page": ("Pagina RUP: nessuna comunicazione per decisione di Fabio; METODO-RUP.md «prototipo da fare»; "
                         "pagina non pubblica finché Fabio non decide (SPECIFICA §2.3, ANALISI A4)",
                         "STATE.md 1/12 sera; decisions/legacy-govit-2026-12-01.md «Comunicazioni sospese»"),
    "promise.notification_status": ("Stato delle notifiche nella scheda ente: comunicazioni sospese, nessuna PEC",
                                    "STATE.md 1/12 sera; METODO.md legacy-govit «Comunicazioni sospese»"),
    "promise.anac_report": ("Rendiconto ANAC per ciclo (SPECIFICA §1/§6, ROADMAP R6.4): nessuna comunicazione a terzi",
                            "AGENTS.md; decisions/publication-2026-11-18.md; STATE.md 1/12 sera"),
}


@dataclass
class Finding:
    id: str
    area: str
    status: str
    claim: str = ""
    expected: str = ""
    found: str = ""
    source: str = ""
    owner: str = ""
    note: str = ""


# --- utilità -------------------------------------------------------------------------------------

def num(s) -> int | None:
    """Numero scritto all'italiana («1.234.567», «55.500») o intero; None se non è un numero."""
    if s is None:
        return None
    if isinstance(s, int):
        return s
    t = str(s).strip().replace(".", "").replace(" ", "").replace(" ", "")
    return int(t) if t.isdigit() else None


def fmt(n) -> str:
    if n is None:
        return ""
    return f"{n:,}".replace(",", ".") if isinstance(n, int) else str(n)


def page_text(p: Path) -> str:
    t = p.read_text(encoding="utf-8", errors="replace")
    t = re.sub(r"<(style|script)\b.*?</\1>", " ", t, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def md_text(p: Path) -> str:
    """Markdown in una riga: senza i segni delle citazioni, degli elenchi e dell'enfasi."""
    lines = [re.sub(r"^\s*>\s?", "", ln) for ln in p.read_text(encoding="utf-8").splitlines()]
    return re.sub(r"\s+", " ", re.sub(r"\*\*|`", "", "\n".join(lines)))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _import_path(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ReadOnlySqlite:
    """Sostituto del modulo sqlite3 dentro i moduli importati (countercheck.items() apre il DB di cross-pvl con un
    semplice connect): ogni file si apre in sola lettura (`mode=ro`); il resto è il modulo sqlite3."""

    def __getattr__(self, name):
        return getattr(sqlite3, name)

    @staticmethod
    def connect(database, *args, **kwargs):
        db = str(database)
        if db != ":memory:" and not db.startswith("file:"):
            database, kwargs["uri"] = f"{Path(db).resolve().as_uri()}?mode=ro", True
        return sqlite3.connect(database, *args, **kwargs)


# --- contesto -------------------------------------------------------------------------------------

class Ctx:
    """Percorsi degli ingressi (sotto `root`) e letture con cache. `fast` salta le letture pesanti."""

    def __init__(self, root: Path = ROOT, fast: bool = False, today: datetime | None = None):
        self.root, self.fast = Path(root), fast
        self.today = today or datetime.now(timezone.utc)
        r = self.root
        self.p = {
            "run": r / "build" / "real" / "run.json",
            "dummy_run": r / "build" / "dummy" / "run.json",
            "cube": r / "build" / "exemptions-cube.json",
            "exemptions_page": r / "build" / "exemptions.html",
            "level0_summary": r / "lavoro" / "pvl-level0" / "summary.json",
            "level1_summary": r / "lavoro" / "pvl-level1" / "2026-11-pvl" / "summary.json",
            "level1_csv": r / "lavoro" / "pvl-level1" / "2026-11-pvl" / "level1.csv",
            "countercheck_db": r / "lavoro" / "residential" / "countercheck-2026-11.sqlite",
            "countercheck_finished": r / "lavoro" / "residential" / "countercheck-2026-11.finished",
            "countercheck_py": r / "tools" / "residential" / "countercheck.py",
            "tls_diagnosis": r / "lavoro" / "tls-diagnosis-2026-12-01.csv",
            "at_map_db": r / "lavoro" / "at-map" / "cross-pvl-2026-11.sqlite",
            "cross_pvl_finished": r / "lavoro" / "at-map" / "cross-pvl-2026-11.finished",
            "data": r / "data",
            "finalization": r / "docs" / "FINALIZATION-2026-11.md",
            "metodo": r / "METODO.md",
            "hub": r / "build" / "index.html",
            "public": r / "build" / "public",
            "site": r / "build" / "site",
            "site_real": r / "build" / "site-real",
        }
        self._c: dict = {}
        self.foreign_db: dict[str, str] = {}  # DB non letti perché di un altro utente: percorso → proprietario

    def has(self, *keys) -> bool:
        return all(self.p[k].exists() for k in keys)

    def own_db(self, key) -> bool:
        """Un DB dei lavori (SQLite, alcuni in WAL) si legge solo come il suo proprietario (mxmap.it): da un altro
        utente la lettura si salta e il rapporto lo dice (regola del server). False anche se il file manca."""
        p = self.p[key]
        if not p.exists():
            return False
        uid = p.stat().st_uid
        if uid == os.geteuid():
            return True
        try:
            owner = pwd.getpwuid(uid).pw_name
        except KeyError:
            owner = str(uid)
        self.foreign_db[str(p.relative_to(self.root))] = owner
        return False

    def json(self, key):
        if key not in self._c:
            self._c[key] = json.loads(self.p[key].read_text(encoding="utf-8")) if self.p[key].exists() else None
        return self._c[key]

    def text(self, key, kind="page"):
        ck = f"text:{key}"
        if ck not in self._c:
            p = self.p[key]
            self._c[ck] = (page_text(p) if kind == "page" else md_text(p)) if p.exists() else None
        return self._c[ck]

    # letture pesanti, sostituibili nei test
    def countercheck_items_total(self) -> int | None:
        """Denominatore della controprova: tutti gli URL candidati (countercheck.items(), importato, non modificato)."""
        if self.fast or not self.has("countercheck_py"):
            return None
        if self.has("at_map_db") and not self.own_db("at_map_db"):
            return None
        if "cc_total" not in self._c:
            try:
                cc = _import_path("countercheck_for_coherence", self.p["countercheck_py"])
                cc.sqlite3 = ReadOnlySqlite()  # items() apre il DB di cross-pvl: qui solo in lettura
                self._c["cc_total"] = len(cc.items(warn=lambda *a, **k: None))
            except Exception:  # noqa: BLE001 - modulo in modifica o ingressi assenti: controllo saltato
                self._c["cc_total"] = None
        return self._c["cc_total"]

    def countercheck_rows(self) -> int | None:
        if not self.own_db("countercheck_db"):
            return None
        c = sqlite3.connect(f"file:{self.p['countercheck_db']}?mode=ro", uri=True)
        try:
            return c.execute("SELECT count(*) FROM results").fetchone()[0]
        finally:
            c.close()

    def level1_states_confirmed(self) -> Counter | None:
        """Stati finali (home_check, come il Monitor) degli URL L1 «KO su 3 giorni dal server» (confirmed)."""
        if self.fast or not self.has("level1_csv") or not self.own_db("countercheck_db"):
            return None
        if "l1_states" not in self._c:
            import duckdb
            import make_real_data as mr
            res = mr.load_residential(self.p["countercheck_db"])
            states, _, _ = mr.load_level1(self.p["level1_csv"], res, mr.load_tls_incomplete(self.p["tls_diagnosis"]))
            d = duckdb.connect()
            ids = [r[0] for r in d.execute(f"""SELECT url_id FROM read_csv('{self.p["level1_csv"]}', header=true,
                all_varchar=true) WHERE confirmation LIKE 'confirmed%'""").fetchall()]
            self._c["l1_states"] = Counter(states.get(u, "") for u in ids)
        return self._c["l1_states"]

    def at_map_counts(self) -> dict | None:
        if self.fast or not self.own_db("at_map_db"):
            return None
        c = sqlite3.connect(f"file:{self.p['at_map_db']}?mode=ro", uri=True)
        try:
            ents = sum(1 for (d,) in c.execute("SELECT data FROM maps")
                       if any(r.get("kind") == "at_section" for r in json.loads(d).get("resources") or []))
            added = c.execute("SELECT count(*) FROM pairs_done WHERE outcome = 'at_section_added'").fetchone()[0]
        finally:
            c.close()
        return {"entities_with_section": ents, "cross_pvl_added": added}


# --- esiti ----------------------------------------------------------------------------------------

def mk(fid: str, area: str, ok: bool | None, claim="", expected="", found="", source="", note="") -> Finding:
    owner, knote = KNOWN.get(fid, ("", ""))
    if ok is None:
        st = "skipped"
    elif ok:
        st = "resolved" if fid in KNOWN else "ok"
    else:
        st = "known" if fid in KNOWN else "new"
    return Finding(fid, area, st, claim, fmt(expected), fmt(found), source, owner, note or knote)


def claim(text: str | None, pattern: str, groups: int = 1):
    """Numeri catturati da `pattern` nel testo (None se il testo o l'affermazione mancano)."""
    if text is None:
        return None
    m = re.search(pattern, text, re.S)
    if not m:
        return None
    vals = [num(g) for g in m.groups()[:groups]]
    return vals[0] if groups == 1 else vals


MISSING = "affermazione non trovata"


def missing(fid: str, area: str, label: str, pattern: str, source: str) -> Finding:
    """La pagina c'è ma l'affermazione attesa no: la dicitura è cambiata e il controllo non vede più il numero. Sempre
    `new`, anche per una voce di KNOWN (una discrepanza nota non deve sparire in silenzio)."""
    owner = KNOWN.get(fid, ("", ""))[0]
    return Finding(fid, area, "new", label, "affermazione presente", MISSING, source, owner,
                   f"dicitura cambiata? cercata con /{pattern}/: aggiornare il controllo, o togliere la voce se la "
                   "pagina non fa più l'affermazione")


def expect(out: list, fids, area: str, text: str | None, pattern: str, groups: int = 1, label: str = "",
           source: str = ""):
    """Numeri di un'affermazione attesa in `text` (claim). Se il testo c'è e l'affermazione no, aggiunge a `out` un
    esito `new` «affermazione non trovata» per ognuno dei controlli `fids` che ne dipendono e restituisce None."""
    vals = claim(text, pattern, groups)
    if text is not None and vals is None:
        out += [missing(f, area, label, pattern, source) for f in ([fids] if isinstance(fids, str) else fids)]
    return vals


def skip_area(present_id: str, area: str, source: str, prefixes: tuple[str, ...]) -> list[Finding]:
    """Ingresso principale di un'area assente: l'area si salta, e con lei le sue voci di KNOWN (saltate, non
    risolte: senza l'ingresso non si sa)."""
    return [mk(present_id, area, None, source=source)] + [mk(f, area, None, source=source)
                                                          for f in KNOWN if f.startswith(prefixes)]


# --- run.json -------------------------------------------------------------------------------------

AT_BAD = ("at_not_indexable", "at_browser_only", "at_datacenter_blocked", "at_tls_invalid",
          "at_unstructured")
AT_MEASURED = ("at_compliant",) + AT_BAD


def pvl_total(run: dict) -> int:
    return sum(v["count"] for v in run["violations"].values() if v.get("product") == "pvl" and v.get("count"))


def check_run(ctx: Ctx) -> list[Finding]:
    run = ctx.json("run")
    src = "build/real/run.json"
    if run is None:
        return skip_area("run.present", "run", src, ("run.",))
    out = []
    ents = run["entities"]
    status = Counter(e["at"]["status"] for e in ents)
    for label, v in run["violations"].items():
        if v.get("count") is None:
            continue
        code = v["code"]
        got = status[code] if v.get("product") == "at" else sum((e["pvl"].get(code) or 0) for e in ents)
        out.append(mk(f"run.violation_sum.{code}", "run", got == v["count"], f"«{label}»: {fmt(v['count'])}",
                      v["count"], got, src, "conteggio della classe = somma sugli enti"))
    out.append(mk("run.at_status_total", "run", sum(status.values()) == len(ents),
                  "stati AT", len(ents), sum(status.values()), src))
    notes = " ".join(run.get("notes") or [])
    viol = {v["code"]: v.get("count") for v in run["violations"].values()}
    c = expect(out, ["run.note_perimeter", "run.note_perimeter_difference"], "run", notes,
               r"i ([\d.]+) CIG C1-bis e i ([\d.]+) CIG C1 qui contati", 2, "nota sul perimetro", src)
    if c:
        out.append(mk("run.note_perimeter", "run", c == [viol.get("c1bis_missing"), viol.get("c1_missing")],
                      "nota sul perimetro: C1-bis e C1", [viol.get("c1bis_missing"), viol.get("c1_missing")], c, src))
    u = expect(out, "run.note_universe", "run", notes, r"\(([\d.]+) C1-bis e ([\d.]+) C1\): la differenza di ([\d.]+) CIG",
               3, "nota: C1-bis e C1 sull'universo del mirror", src)
    l0 = ctx.json("level0_summary")
    if u:
        t = l0["totals"] if l0 else None
        exp = [t["C1bis_no_pvl_notice"], t["C1_no_link"]] if t else None
        out.append(mk("run.note_universe", "run", None if t is None else u[:2] == exp,
                      "nota: C1-bis e C1 sull'universo del mirror", exp, u[:2], "lavoro/pvl-level0/summary.json"))
        if c:
            diff = (u[0] - c[0]) + (u[1] - c[1])
            out.append(mk("run.note_perimeter_difference", "run", diff == u[2], "nota: differenza di perimetro",
                          diff, u[2], src))
    t = expect(out, "run.note_link_defects", "run", notes,
               r"([\d.]+) CIG con un refuso dell'host, ([\d.]+) verso un dominio \.gov\.it scaduto, ([\d.]+) verso "
               r"un host interno", 3, "nota: link scritti male", src)
    if t:
        exp = [viol.get("link_host_typo"), viol.get("link_legacy_govit"), viol.get("link_internal_host")]
        out.append(mk("run.note_link_defects", "run", t == exp, "nota: link scritti male", exp, t, src))
    t = expect(out, ["run.note_tls_cigs", "run.note_tls_urls"], "run", notes,
               r"Catena TLS incompleta: ([\d.]+) URL del campione PVL livello 1 \(([\d.]+) CIG\)", 2,
               "nota: catena TLS incompleta", src)
    if t:
        cigs = sum(e["pvl"].get("tls_incomplete_chain") or 0 for e in ents)
        out.append(mk("run.note_tls_cigs", "run", t[1] == cigs, "nota: CIG con catena TLS incompleta", cigs, t[1], src))
        states = ctx.level1_states_confirmed()
        allst = None if states is None else states.get("ok_tls_incomplete_chain", 0)
        out.append(mk("run.note_tls_urls", "run", None if states is None else t[0] == allst,
                      "nota: URL con catena TLS incompleta", allst, t[0], "level1.csv + home_check"))
    # versioni: dati misurati con la versione dei loro ingressi, regole del build con quella in vigore al build
    try:
        from visibilita_pa.core import versions
        got = run.get("method_version", "")
        ins = [s.get("method") or "" for s in run.get("sources") or []]
        ins.append((run.get("at_discovery") or {}).get("method_version") or "")
        as_of = (run.get("generated") or "")[:10] or None
        want, problems = versions.run_method_version(ins, as_of)
        w, g = versions.parts(want), versions.parts(got)
        delta = [f"+{p}" for p in w if p not in g] + [f"-{p}" for p in g if p not in w]
        note = "; ".join(x for x in (KNOWN.get("run.method_version", ("", ""))[1],
                                     "differenze: " + ", ".join(delta) if delta else "",
                                     "problemi: " + "; ".join(problems) if problems else "") if x)
        out.append(mk("run.method_version", "run", g == w and not problems,
                      f"method_version (ingressi del run + regole del build al {as_of or 'oggi'})", want, got, src,
                      note))
        reg = versions.registered_versions()
        for p in versions.parts(got):
            out.append(mk(f"run.method_version_registered.{p}", "run", p in reg, f"versione {p}", "riga in METODO",
                          "registrata" if p in reg else "assente", src))
    except Exception as e:  # noqa: BLE001
        out.append(mk("run.method_version", "run", None, note=f"registro non leggibile: {e}"))
    # fonti: versione dichiarata nel run = versione scritta dalla fonte
    for s in run.get("sources") or []:
        name, method = s.get("name", ""), s.get("method", "")
        if not method:
            continue
        if name.startswith("PVL livello 0"):
            out.append(mk("run.source_method.pvl_level0", "run", None if not l0 else method == l0.get("method_version"),
                          "fonte PVL livello 0", (l0 or {}).get("method_version"), method,
                          "lavoro/pvl-level0/summary.json"))
        if name.startswith("PVL livello 1"):
            l1 = ctx.json("level1_summary")
            out.append(mk("run.source_method.pvl_level1", "run", None if not l1 else method == l1.get("method_version"),
                          "fonte PVL livello 1", (l1 or {}).get("method_version"), method, "level1 summary.json"))
    res = next((s for s in run.get("sources") or [] if s.get("name") == "Controprova residenziale"), None)
    if res:
        n = expect(out, "run.source_countercheck_rows", "run", res.get("detail", ""), r"([\d.]+) verdetti", 1,
                   "verdetti della controprova nel run", src)
        rows = ctx.countercheck_rows() if n is not None else None
        if n is not None:
            out.append(mk("run.source_countercheck_rows", "run", None if rows is None else n == rows,
                          "verdetti della controprova nel run", rows, n, "countercheck-2026-11.sqlite"))
    out.append(mk("run.rup_absent", "run", run.get("rup") is False, "RUP fuori dal Monitor", False, run.get("rup"), src,
                  "esclusione dichiarata (nessuna comunicazione)"))
    return out


# --- esenzioni ------------------------------------------------------------------------------------

def check_exemptions(ctx: Ctx) -> list[Finding]:
    cube = ctx.json("cube")
    if cube is None:
        return skip_area("exemptions.cube", "exemptions", "build/exemptions-cube.json", ("exemptions.",
                                                                                         "exemptions_page."))
    out = []
    by_status, by_outcome = Counter(), Counter()
    for r in cube["rows"]:
        by_status[r["status"]] += r["cigs"]
        by_outcome[r["outcome"]] += r["cigs"]
    try:
        from visibilita_pa.products.pvl import exemptions as ex
        fams = {r["family"] for r in cube["rows"]}
        out.append(mk("exemptions.families", "exemptions", fams == set(ex.FAMILIES), "famiglie del cubo",
                      len(ex.FAMILIES), len(fams), "products/pvl/exemptions.FAMILIES",
                      "" if fams == set(ex.FAMILIES) else f"diverse: {sorted(fams ^ set(ex.FAMILIES))}"))
    except Exception as e:  # noqa: BLE001
        out.append(mk("exemptions.families", "exemptions", None, note=str(e)))
    l0 = ctx.json("level0_summary")
    if l0:
        t = l0["totals"]
        exp = [t["C1bis_no_pvl_notice"], t["C1_no_link"]]
        got = [by_outcome["C1bis_no_pvl_notice"], by_outcome["C1_no_link"]]
        out.append(mk("exemptions.cube_vs_level0", "exemptions", exp == got, "C1-bis e C1 del cubo = livello 0", exp,
                      got, "lavoro/pvl-level0/summary.json"))
    run = ctx.json("run")
    cand = by_status["candidate_non_compliance"]
    raw = None
    if run:
        viol = {v["code"]: v.get("count") or 0 for v in run["violations"].values()}
        raw = viol.get("c1bis_missing", 0) + viol.get("c1_missing", 0)
    out.append(mk("exemptions.monitor_counts_raw", "exemptions", None if raw is None else raw == 0 or raw <= cand,
                  "Monitor: C1-bis + C1 nei totali", f"≤ {fmt(cand)} non conformità candidate (universo)", raw,
                  "build/real/run.json"))
    txt = ctx.text("exemptions_page")
    page = "build/exemptions.html"
    if txt is None:
        out += [mk(f, "exemptions", None, source=page) for f in ("exemptions_page.c1bis",
                                                                 "exemptions_page.run_published")]
        return out
    n = expect(out, "exemptions_page.c1bis", "exemptions", txt, r"C1-bis · nessun avviso PVL \(([\d.]+) CIG\)", 1,
               "pagina Esenzioni: C1-bis", page)
    if n is not None:
        out.append(mk("exemptions_page.c1bis", "exemptions", n == by_outcome["C1bis_no_pvl_notice"],
                      "pagina Esenzioni: C1-bis", by_outcome["C1bis_no_pvl_notice"], n, page))
    pat = r"runs/([\w.-]+?)/?(?=[\s,;)]|$)"
    cited = sorted(set(re.findall(pat, txt)))
    if not cited:
        out.append(missing("exemptions_page.run_published", "exemptions", "run citati dalla pagina", pat, page))
    else:
        absent = [r for r in cited if not (ctx.p["data"] / "runs" / r).exists()]
        out.append(mk("exemptions_page.run_published", "exemptions", not absent, "run citati dalla pagina",
                      "presenti in data/runs", ", ".join(absent) or "presenti", page))
    return out


# --- manifest -------------------------------------------------------------------------------------

def _git_has(root: Path, commit: str) -> bool | None:
    try:
        return subprocess.run(["git", "-c", "safe.directory=*", "-C", str(root), "cat-file", "-e", f"{commit}^{{commit}}"],
                              capture_output=True).returncode == 0
    except OSError:
        return None


def check_manifests(ctx: Ctx) -> list[Finding]:
    d = ctx.p["data"] / "runs"
    if not d.exists():
        return skip_area("manifest.present", "manifest", "data/runs", ("manifest.",))
    out = []
    try:
        from visibilita_pa.core import versions
        reg = versions.registered_versions()
    except Exception:  # noqa: BLE001
        reg = None
    published = []
    for m_path in sorted(d.glob("*/manifest.json")):
        m = json.loads(m_path.read_text(encoding="utf-8"))
        run_id = m.get("run_id") or m_path.parent.name
        published.append((m.get("published") or m.get("generated") or "", run_id))
        rel = str(m_path.relative_to(ctx.root))
        bad = []
        for name, meta in (m.get("files") or {}).items():
            f = m_path.parent / name
            if not f.exists():
                bad.append(f"{name}: assente")
            elif meta.get("sha256") and sha256_file(f) != meta["sha256"]:
                bad.append(f"{name}: sha256 diverso")
            elif meta.get("bytes") is not None and f.stat().st_size != meta["bytes"]:
                bad.append(f"{name}: byte diversi")
        out.append(mk(f"manifest.{run_id}.files", "manifest", not bad, "file del run immutabile",
                      "sha256 e byte del manifest", "; ".join(bad) or "coincidono", rel))
        mv = m.get("method_version", "")
        if reg is not None and mv:
            out.append(mk(f"manifest.{run_id}.method_registered", "manifest", mv in reg, f"metodo {mv}",
                          "riga in METODO", "registrata" if mv in reg else "assente", rel))
        code = m.get("code") or {}
        if code.get("commit"):
            has = _git_has(ctx.root, code["commit"])
            out.append(mk(f"manifest.{run_id}.commit", "manifest", has, f"commit {code['commit']}", "nel repo",
                          "presente" if has else "assente", rel))
        if code.get("repo"):
            out.append(mk(f"manifest.{run_id}.code_repo", "manifest", code["repo"] == "mxmap-it/transparency-monitor",
                          "repo del codice", "mxmap-it/transparency-monitor", code["repo"], rel))
    latest = ctx.p["data"] / "LATEST"
    if latest.exists() and published:
        cur = latest.read_text(encoding="utf-8").strip()
        newest = max(published)[1]
        out.append(mk("manifest.latest", "manifest", cur == newest and (d / cur).exists(), "data/LATEST",
                      newest, cur, "data/LATEST", "LATEST deve indicare l'ultimo run pubblicato"))
    return out


# --- FINALIZATION ---------------------------------------------------------------------------------

def check_finalization(ctx: Ctx) -> list[Finding]:
    t = ctx.text("finalization", kind="md")
    src = "docs/FINALIZATION-2026-11.md"
    if t is None:
        return skip_area("finalization.present", "finalization", src, ("finalization.",))
    out = []
    A = "finalization"
    l1, l0, run = ctx.json("level1_summary"), ctx.json("level0_summary"), ctx.json("run")
    n = expect(out, "finalization.level1_ko", A, t, r"I ([\d.]+) URL del livello 1 sono «KO su 3 giorni dal server»", 1,
               "KO su 3 giorni dal server", src)
    if n is not None:
        exp = l1["confirmation"].get("confirmed") if l1 else None
        out.append(mk("finalization.level1_ko", A, None if not l1 else n == exp, "KO su 3 giorni dal server", exp, n,
                      src))
    c = expect(out, ["finalization.level1_states_confirmed", "finalization.level1_states"], A, t,
               r"([\d.]+) URL confermati, ([\d.]+) candidati, ([\d.]+) bloccati solo ai datacenter, ([\d.]+) di nuovo "
               r"raggiungibili, ([\d.]+) con catena TLS incompleta, ([\d.]+) non attribuiti", 6,
               "ripartizione dei KO", src)
    if c:
        st = ctx.level1_states_confirmed()
        exp = None if st is None else [st["ko_confirmed"], st["ko_confirmed_residential_pending"],
                                       st["datacenter_blocked"], st["ok"], st["ok_tls_incomplete_chain"],
                                       st["unknown"] + st["ko_pending"]]
        out.append(mk("finalization.level1_states_confirmed", A, None if exp is None else c[:2] == exp[:2],
                      "confermati e candidati da casa (URL)", exp and exp[:2], c[:2], "level1.csv + home_check"))
        out.append(mk("finalization.level1_states", A, None if exp is None else c == exp,
                      "ripartizione dei KO (confermati, candidati, datacenter, raggiungibili, TLS, non attribuiti)",
                      exp, c, "level1.csv + home_check"))
    c = expect(out, "finalization.c2c3_cigs", A, t, r"i CIG C2/C3 sono ([\d.]+) confermati e ([\d.]+) candidati", 2,
               "CIG C2/C3 confermati e candidati", src)
    if c:
        viol = {v["code"]: v.get("count") for v in run["violations"].values()} if run else None
        exp = [viol.get("unreachable"), viol.get("unreachable_candidate")] if viol else None
        out.append(mk("finalization.c2c3_cigs", A, None if exp is None else c == exp,
                      "CIG C2/C3 confermati e candidati", exp, c, "build/real/run.json"))
    c = expect(out, "finalization.level0", A, t, r"([\d.]+) CIG; C1-bis ([\d.]+); C1 ([\d.]+); ([\d.]+) troppo recenti",
               4, "livello 0", src)
    if c:
        tt = l0["totals"] if l0 else None
        exp = [tt["cigs"], tt["C1bis_no_pvl_notice"], tt["C1_no_link"], tt["not_decidable_too_recent"]] if tt else None
        out.append(mk("finalization.level0", A, None if exp is None else c == exp, "livello 0", exp, c,
                      "pvl-level0/summary.json"))
    cube = ctx.json("cube")
    c = expect(out, "finalization.exemptions", A, t, r"([\d.]+) esenti; ([\d.]+) non conformità candidate", 2,
               "esenti e candidate", src)
    if c:
        exp = None
        if cube:
            s = Counter()
            for r in cube["rows"]:
                s[r["status"]] += r["cigs"]
            exp = [s["exempt_verified"] + s["exempt_interpretation"], s["candidate_non_compliance"]]
        out.append(mk("finalization.exemptions", A, None if exp is None else c == exp, "esenti e candidate", exp, c,
                      "build/exemptions-cube.json"))
    c = expect(out, "finalization.level1", A, t, r"([\d.]+) URL; ([\d.]+) KO su 3 giorni dal server", 2, "livello 1",
               src)
    if c:
        exp = [l1["urls"], l1["confirmation"].get("confirmed")] if l1 else None
        out.append(mk("finalization.level1", A, None if exp is None else c == exp, "livello 1", exp, c,
                      "level1 summary.json"))
    c = expect(out, "finalization.countercheck_urls", A, t,
               r"`?residential-countercheck-2026-11`? \| per ogni URL: esito dal server, esito da casa, verdetto \| "
               r"([\d.]+) URL", 1, "URL della controprova", src)
    if c is not None:
        tot = ctx.countercheck_items_total()
        out.append(mk("finalization.countercheck_urls", A, None if tot is None else c == tot, "URL della controprova",
                      tot, c, "countercheck.items()"))
    # la stima dei tempi è la discrepanza: se la frase sparisce la voce è risolta (non un'affermazione mancante)
    if re.search(r"circa 1,5–2 giorni", t):
        fin = ctx.p["countercheck_finished"].exists()
        start = datetime(2026, 11, 24, tzinfo=timezone.utc)
        overdue = (ctx.today - start).days > 2 and not fin
        out.append(mk("finalization.countercheck_eta", A, not overdue,
                      "fase 1 «circa 1,5–2 giorni» dal 24/11", "finita entro il 26/11",
                      "finita" if fin else f"in corso dopo {(ctx.today - start).days} giorni", src))
    else:
        out.append(mk("finalization.countercheck_eta", A, True, "fase 1 «circa 1,5–2 giorni» dal 24/11",
                      "nessuna stima superata", "frase assente", src))
    c = expect(out, ["finalization.at_map_entities", "finalization.at_map_added"], A, t,
               r"([\d.]+) enti con sezione; ([\d.]+) aggiunte dal cross-pvl", 2, "mappa AT", src)
    if c:
        am = ctx.at_map_counts()
        out.append(mk("finalization.at_map_entities", A, None if am is None else c[0] == am["entities_with_section"],
                      "enti con sezione AT (mappa)", am and am["entities_with_section"], c[0],
                      "cross-pvl-2026-11.sqlite"))
        out.append(mk("finalization.at_map_added", A, None if am is None else c[1] == am["cross_pvl_added"],
                      "sezioni aggiunte dal cross-pvl", am and am["cross_pvl_added"], c[1], "cross-pvl-2026-11.sqlite"))
    c = expect(out, "finalization.indicepa_expand_entities", A, t, r"\| ([\d.]+) enti; ([\d.]+) in controllo pubblico",
               2, "enti di indicepa-expand", src)
    if c:
        m = ctx.p["data"] / "runs" / "indicepa-expand-extension-2026-11" / "manifest.json"
        ent = json.loads(m.read_text(encoding="utf-8")).get("entities") if m.exists() else None
        out.append(mk("finalization.indicepa_expand_entities", A, None if ent is None else c[0] == ent,
                      "enti di indicepa-expand", ent, c[0], "data/runs/indicepa-expand-extension-2026-11/manifest.json"))
    return out


# --- hub ------------------------------------------------------------------------------------------

def check_hub(ctx: Ctx) -> list[Finding]:
    src = "build/index.html"
    if not ctx.has("hub"):
        return skip_area("hub.present", "hub", src, ("hub.",))
    raw = ctx.p["hub"].read_text(encoding="utf-8")
    t = ctx.text("hub")
    out = []
    # dicitura di tools/build_hub.py (cambiata il 1/12 da e03908b: «da casa» → «dalla connessione residenziale»)
    c = expect(out, ["hub.countercheck_tested", "hub.countercheck_denominator"], "hub", t,
               r"([\d.]+) URL provati (?:da casa|dalla connessione residenziale) su ([\d.]+) candidati", 2,
               "controprova nell'hub", src)
    if c:
        tot = ctx.countercheck_items_total()
        out.append(mk("hub.countercheck_denominator", "hub", None if tot is None else c[1] == tot,
                      "denominatore della controprova", tot, c[1], "countercheck.items()"))
        rows = ctx.countercheck_rows()
        out.append(mk("hub.countercheck_tested", "hub", None if rows is None else c[0] == rows, "URL provati da casa",
                      rows, c[0], "countercheck-2026-11.sqlite"))
    pat = r"cross-pvl — run cross-pvl-2026-11</b><span class='st (\w+)'>"
    m = re.search(pat, raw)
    if m:
        fin = ctx.p["cross_pvl_finished"].exists()
        ok = (m.group(1) == "done") == fin
        out.append(mk("hub.cross_pvl_status", "hub", ok, "stato di cross-pvl nell'hub",
                      "concluso" if fin else "non concluso", m.group(1), src))
    else:
        out.append(missing("hub.cross_pvl_status", "hub", "stato di cross-pvl nell'hub", pat, src))
    out.append(mk("hub.tunnel_ps1", "hub", "tunnel.ps1" not in raw, "tunnel residenziale citato", "tunnel comune",
                  "tunnel.ps1" if "tunnel.ps1" in raw else "assente", src))
    l1 = ctx.json("level1_summary")
    c = expect(out, "hub.level1_card", "hub", t,
               r"PVL livello 1 — run 2026-11-pvl \S+ ([\d.]+) misure; KO su 3 giorni dal server ([\d.]+)", 2,
               "card PVL livello 1", src)
    if c:
        exp = [l1["urls"], l1["confirmation"].get("confirmed")] if l1 else None
        out.append(mk("hub.level1_card", "hub", None if exp is None else c == exp, "card PVL livello 1", exp, c,
                      "level1 summary.json"))
    pat = r"Gate aperti ⛔.*?</ul>"
    gates = re.search(pat, raw, re.S)
    if not gates:
        out.append(missing("hub.gate_r1_4", "hub", "R1.4 fra i gate aperti", pat, src))
    elif not ctx.has("metodo"):
        out.append(mk("hub.gate_r1_4", "hub", None, source="METODO.md"))
    else:
        r14_open = bool(re.search(r"<b>R1\.4</b>[^<]*⛔", gates.group(0)))
        approved = bool(re.search(r"\| dashboard R1\.4 \|[^\n]*approvata da Fabio", ctx.p["metodo"].read_text(encoding="utf-8")))
        out.append(mk("hub.gate_r1_4", "hub", not (r14_open and approved), "R1.4 fra i gate aperti",
                      "chiuso (approvata)" if approved else "aperto", "aperto" if r14_open else "chiuso", src))
    return out


# --- pagine pubbliche -----------------------------------------------------------------------------

def check_public(ctx: Ctx) -> list[Finding]:
    out = []
    idx = ctx.p["public"] / "index.html"
    if idx.exists():
        hrefs = re.findall(r"href=['\"]([^'\"#?]+)", idx.read_text(encoding="utf-8"))
        broken = [h for h in hrefs if not h.startswith(("http:", "https:", "mailto:", "data:"))
                  and not (idx.parent / h).exists()]
        out.append(mk("public.index_links", "public", not broken, "link dell'indice pubblico", "tutti risolti",
                      ", ".join(broken) or "tutti risolti", "build/public/index.html"))
    else:
        out.append(mk("public.index_links", "public", None, source="build/public/index.html"))
    site = ctx.p["site"]
    if site.exists():
        pages = sorted(site.glob("*.html"))
        nobanner = [p.name for p in pages if "DATI FINTI" not in p.read_text(encoding="utf-8")]
        out.append(mk("public.dummy_banner", "public", not nobanner, "avviso «DATI FINTI» sul dummy pubblico",
                      "su ogni pagina", ", ".join(nobanner) or "su ogni pagina", "build/site"))
        bad = [p.name for p in pages if p.name in ("rup.html", "approfondimento.html")]
        bad += [f"{p.name}: PEC" for p in pages if re.search(r"PEC preparate", p.read_text(encoding="utf-8"))]
        out.append(mk("public.dummy_rup_pec", "public", not bad, "RUP, Approfondimento e PEC nel dummy pubblico",
                      "assenti", ", ".join(bad) or "assenti", "build/site"))
    else:
        out += [mk(f, "public", None, source="build/site") for f in ("public.dummy_banner", "public.dummy_rup_pec")]
    dummy = ctx.json("dummy_run")
    if dummy:
        try:
            # il dummy è un run «nuovo»: dichiara le versioni correnti (non quelle di dati già misurati)
            from visibilita_pa.core import versions
            want = versions.monitor_method_version()
            out.append(mk("public.dummy_method_version", "public",
                          versions.parts(dummy.get("method_version", "")) == versions.parts(want),
                          "metodo dichiarato dal dummy", want, dummy.get("method_version", ""), "build/dummy/run.json"))
        except Exception as e:  # noqa: BLE001
            out.append(mk("public.dummy_method_version", "public", None, note=f"registro non leggibile: {e}"))
    else:
        out.append(mk("public.dummy_method_version", "public", None, source="build/dummy/run.json"))
    s = ctx.p["public"] / "monitoraggio-2026-11-07.html"
    if s.exists():
        sup = "superata" in page_text(s).lower()
        out.append(mk("public.summary_2026_11_07_superseded", "public", sup, "sintesi del 7/11",
                      "riquadro «superata»", "presente" if sup else "assente", str(s.relative_to(ctx.root))))
    else:
        out.append(mk("public.summary_2026_11_07_superseded", "public", None,
                      source="build/public/monitoraggio-2026-11-07.html"))
    return out


# --- Monitor interno (build/site-real) contro run.json ----------------------------------------------

def check_monitor_pages(ctx: Ctx) -> list[Finding]:
    run = ctx.json("run")
    idx = ctx.p["site_real"] / "index.html"
    if run is None or not idx.exists():
        return skip_area("monitor.present", "monitor", "build/site-real/index.html", ("monitor.",))
    t = page_text(idx)
    ents = run["entities"]
    st = Counter(e["at"]["status"] for e in ents)
    claims = {
        r"([\d.]+) enti nel perimetro": ("perimeter_entities", len(ents)),
        r"([\d.]+) enti con sezione AT misurata": ("at_measured", sum(st[s] for s in AT_MEASURED)),
        r"([\d.]+) enti con sezione AT non in regola": ("at_bad", sum(st[s] for s in AT_BAD)),
        r"([\d.]+) CIG dal 2024": ("cigs", sum(e["pvl"].get("cigs") or 0 for e in ents)),
        r"([\d.]+) CIG con violazione PVL": ("pvl_violations", pvl_total(run)),
    }
    out = []
    for pat, (k, exp) in claims.items():
        label = pat.split(") ", 1)[1]
        got = expect(out, f"monitor.index.{k}", "monitor", t, pat, 1, label, "build/site-real/index.html")
        if got is not None:
            out.append(mk(f"monitor.index.{k}", "monitor", got == exp, label, exp, got, "build/site-real/index.html"))
    fresh = idx.stat().st_mtime >= ctx.p["run"].stat().st_mtime
    out.append(mk("monitor.pages_after_run", "monitor", fresh, "pagine generate dopo run.json", "sì",
                  "sì" if fresh else "no: run.json più recente delle pagine", "build/site-real"))
    return out


# --- promesse di SPECIFICA §2 ---------------------------------------------------------------------

def check_promises(ctx: Ctx) -> list[Finding]:
    sr, run = ctx.p["site_real"], ctx.json("run")
    # le esclusioni dichiarate si riportano sempre, anche senza pagine: non sono mai «mancanti»
    out = [Finding(fid, "promise", "excluded", reason.split(":")[0], "", "", source, "", reason)
           for fid, (reason, source) in EXCLUSIONS.items()]
    if not sr.exists():
        return out + [f for f in skip_area("promise.present", "promise", "build/site-real", ("promise.",))
                      if f.id not in EXCLUSIONS]
    pages = {"overview": "index.html", "platform_page": "piattaforme.html", "violation_pages": "violazioni.html",
             "changes_page": "cambiamenti.html", "articles": "articoli.html", "method_page": "metodo.html"}
    for k, f in pages.items():
        out.append(mk(f"promise.{k}", "promise", (sr / f).exists(), f"SPECIFICA §2: {f}", "presente",
                      "presente" if (sr / f).exists() else "mancante", "build/site-real"))
    ent = sr / "enti"
    out.append(mk("promise.entity_page", "promise", ent.exists() and any(ent.iterdir()), "SPECIFICA §2.2: pagina ente",
                  "presente", "presente" if ent.exists() else "mancante", "build/site-real/enti"))
    viol = (sr / "violazioni.html")
    if viol.exists():
        full = bool(re.search(r"elenco completo|scarica (l'elenco|gli enti)|enti-[\w-]+\.csv", viol.read_text(encoding="utf-8")))
        out.append(mk("promise.violation_entities", "promise", full, "SPECIFICA §2.5: enti coinvolti, elenco completo",
                      "elenco completo scaricabile", "presente" if full else "solo i primi 20", "build/site-real"))
    else:
        out.append(mk("promise.violation_entities", "promise", None, source="build/site-real/violazioni.html"))
    atmap = any(sr.glob("mappa*.html")) or any(sr.glob("at-map*.html"))
    out.append(mk("promise.at_map_page", "promise", atmap, "Mappa AT (FINALIZATION §3)", "presente",
                  "presente" if atmap else "mancante", "build/site-real"))
    months = len(run.get("months") or []) if run else None
    out.append(mk("promise.monthly_trend", "promise", None if run is None else months >= 2,
                  "SPECIFICA §2.1: trend mensile", "≥ 2 mesi", months, "build/real/run.json"))
    return out


# --- registro delle versioni ----------------------------------------------------------------------

def check_versions(ctx: Ctx) -> list[Finding]:
    try:
        from visibilita_pa.core import versions
        rows = versions.check(ctx.root, ctx.p["metodo"]) if ctx.has("metodo") else []
    except Exception as e:  # noqa: BLE001
        return [mk("versions.registry", "versions", None, note=str(e))]
    out = []
    for f in rows:
        if f.status == "ok":
            continue
        status = {"drift": "new", "known": "known", "resolved": "resolved", "excluded": "excluded"}[f.status]
        out.append(Finding(f"versions.{f.id}", "versions", status, f.kind, f.expected, f.found,
                           "visibilita_pa/core/versions.py", f.owner, f.note))
    if not out:
        out.append(Finding("versions.registry", "versions", "ok", "registro delle versioni", "", "", "core/versions.py"))
    return out


CHECKS = (check_run, check_exemptions, check_manifests, check_finalization, check_hub, check_public,
          check_monitor_pages, check_promises, check_versions)
AREA_LABEL = {"env": "Esecuzione", "run": "run.json", "exemptions": "Esenzioni (cubo, famiglie, pagina)",
              "manifest": "Manifest dei run", "finalization": "FINALIZATION", "hub": "Hub", "public": "Pagine pubbliche",
              "monitor": "Monitor interno (site-real)", "promise": "Promesse di SPECIFICA §2", "versions": "Versioni"}
STATUS_LABEL = {"new": "NUOVA", "known": "nota", "resolved": "risolta (togliere da KNOWN)", "ok": "ok",
                "excluded": "esclusa per decisione", "skipped": "saltata (ingresso assente o di un altro utente)"}
# area di una voce di KNOWN dal prefisso del suo id, e area di ogni controllo
AREA_OF_PREFIX = {"exemptions_page": "exemptions"}
CHECK_AREA = {"check_manifests": "manifest", "check_monitor_pages": "monitor", "check_promises": "promise"}


def area_of(fid: str) -> str:
    p = fid.split(".", 1)[0]
    return AREA_OF_PREFIX.get(p, p)


def run_checks(ctx: Ctx) -> list[Finding]:
    out: list[Finding] = []
    broken = set()
    for fn in CHECKS:
        try:
            out += fn(ctx)
        except Exception as e:  # noqa: BLE001 - un controllo rotto non nasconde gli altri
            area = CHECK_AREA.get(fn.__name__, fn.__name__.replace("check_", ""))
            broken.add(area)
            out.append(Finding(f"{fn.__name__}.error", area, "new", note=f"{type(e).__name__}: {e}"))
    # voci di KNOWN che nessun controllo ha emesso: risolte o perse (dicitura, ingresso o controllo cambiati)
    seen = {f.id for f in out}
    for fid, (owner, note) in KNOWN.items():
        if fid in seen:
            continue
        area = area_of(fid)
        if area in broken:
            out.append(Finding(fid, area, "skipped", "controllo in errore", "", "", "", owner, note))
        else:
            out.append(Finding(fid, area, "resolved", "voce di KNOWN non vista (known_stale)", "", "", "", owner,
                               "nessun controllo l'ha emessa: togliere la voce, o aggiornare il controllo se la "
                               f"discrepanza c'è ancora ({note})"))
    if ctx.foreign_db:
        dbs = ", ".join(f"{p} (di {o})" for p, o in sorted(ctx.foreign_db.items()))
        out.append(Finding("env.db_owner", "env", "skipped", "letture dei DB dei lavori saltate", "proprietario del DB",
                           pwd.getpwuid(os.geteuid()).pw_name if _has_pw(os.geteuid()) else str(os.geteuid()),
                           dbs, "", "eseguire come mxmap.it: sudo -u mxmap.it -H bash -lc 'cd "
                                    "/home/mxmap.it/visibilita-pa && .venv/bin/python tools/check_coherence.py "
                                    "--report'"))
    return out


def _has_pw(uid: int) -> bool:
    try:
        pwd.getpwuid(uid)
        return True
    except KeyError:
        return False


def exit_code(findings: list[Finding], allow_known: bool = False) -> int:
    st = {f.status for f in findings}
    if "new" in st:
        return 2
    if "known" in st and not allow_known:
        return 1
    return 0


def report(findings: list[Finding], verbose: bool = False) -> str:
    lines = [f"Controllo di coerenza — {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC"]
    n = Counter(f.status for f in findings)
    lines.append("; ".join(f"{STATUS_LABEL[s]}: {n[s]}" for s in STATUS_LABEL if n[s]))
    lost = sum(1 for f in findings if f.found == MISSING)
    if lost:
        lines.append(f"ATTENZIONE: {lost} affermazioni attese non trovate (dicitura cambiata): vedi le voci NUOVA")
    if any(f.id == "env.db_owner" for f in findings):
        lines.append("ATTENZIONE: DB dei lavori non letti (utente diverso dal proprietario): vedi «Esecuzione»")
    order = {"new": 0, "resolved": 1, "known": 2, "excluded": 3, "skipped": 4, "ok": 5}
    for area, label in AREA_LABEL.items():
        rows = sorted((f for f in findings if f.area == area), key=lambda f: (order.get(f.status, 9), f.id))
        if not rows:
            continue
        lines.append(f"\n## {label}")
        for f in rows:
            if f.status == "ok" and not verbose:
                continue
            what = (f"{f.claim}: atteso {f.expected}, trovato {f.found}" if f.expected or f.found
                    else f.claim or f"ingresso: {f.source}")
            extra = f" [{f.owner}]" if f.owner else ""
            lines.append(f"- {STATUS_LABEL[f.status]}{extra} `{f.id}` — {what}" + (f" ({f.note})" if f.note else ""))
        ok = sum(1 for f in rows if f.status == "ok")
        if ok and not verbose:
            lines.append(f"- ok: {ok} controlli")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--report", action="store_true", help="rapporto leggibile (predefinito)")
    ap.add_argument("--json", action="store_true", help="esiti in JSON")
    ap.add_argument("--verbose", action="store_true", help="anche i controlli ok")
    ap.add_argument("--fast", action="store_true", help="senza level1.csv, controprova e mappa AT")
    ap.add_argument("--allow-known", action="store_true", help="le discrepanze note non danno errore")
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    findings = run_checks(Ctx(a.root, fast=a.fast))
    if a.json:
        print(json.dumps([asdict(f) for f in findings], ensure_ascii=False, indent=1))
    else:
        print(report(findings, a.verbose))
    return exit_code(findings, a.allow_known)


if __name__ == "__main__":
    sys.exit(main())
