"""Costruisce il run VERO delle dashboard (ROADMAP R1.4, decisione di Fabio del 24/11: Transparency Monitor
sui dati veri di novembre 2026). Stessa forma di build/dummy/run.json (tools/make_dummy_data.py), più i campi
che i dati veri richiedono (fonti, stati non misurati, controprova residenziale). Output: build/real/run.json,
da passare a `python -m visibilita_pa.dashboards.build build/real/run.json build/site-real`.

Regole (decisione 24/11 e AGENTS.md):
- universo = perimetro IPA (`perimeter == in`); ciò che non è misurato resta `not_measured`/ignoto, mai violazione;
- stati giuridici (C1-bis, C1, esenzioni) etichettati «proposto» fino alla validazione legale R2.5;
- un link PVL è KO solo con `confirmation` = confirmed (regola dei 3 giorni); `datacenter_blocked` della
  controprova residenziale è uno stato a parte (raggiungibile da casa, bloccato ai client dei datacenter);
- revisione R1.4 (approvata da Fabio il 1/12): un KO di rete entra in C2/C3 solo dopo che la controprova da casa
  lo ha visto KO anche da casa; prima è «candidato» (`unreachable_candidate`); un KO di un solo giorno non è una
  violazione e non entra nei conteggi delle violazioni;
- mappa AT: pagine di errore e URL di motori di ricerca non sono sezioni AT; l'albo pretorio resta visibile ma non
  conta per lo stato dell'ente (`products/at/rules.py`, decisions/albo-pretorio-2026-12-01.md); la rimisura
  registrata in `lavoro/at-map/changes-2026-12.jsonl` (se presente) dà lo stato corrente e i cambiamenti;
- articolazioni (decisione di Fabio 1/12, decisions/office-aggregation-2026-12-01.md): i CF di uffici di un ente
  IPA (reparti, comandi, questure… mappa `registry/ipa_offices.py`, fonte SFE di IndicePA più eccezioni riviste a
  mano) non sono enti a sé: CIG e statistiche PVL si sommano all'ente di appartenenza, con il dettaglio per
  articolazione nella sua scheda; le loro sezioni AT si attaccano all'ente come risorse e contano solo se stanno
  sul dominio del suo sito istituzionale (la sezione AT dell'ente conta una volta);
- enti autonomi (office-aggregation-0.2, decisione di Fabio 1/12): un ufficio con sito e sezione AT propri, o
  autonomo per legge, non si aggrega: tiene CIG e AT suoi e compare nella scheda dell'ente come «ente autonomo
  collegato» (non contato);
- misure AT aggiunte (`lavoro/at-map/additions-2026-12.jsonl`, tools/at/additions.py): sezioni misurate in run
  separati (es. Ministero della Difesa, 1/12) che si aggiungono alla mappa e ai cambiamenti senza toccare il DB
  della rimisura in corso;
- domini .gov.it scaduti (decisione 1/12): un sito IPA .gov.it che non risolve è «sito dichiarato in IPA scaduto,
  sostituito da X» (X confermato sulla pagina, usato per la piattaforma) o «sito non trovato», mai violazione;
- link PVL scritti male (legacy-govit-0.2, decisione di Fabio 1/12 sera): un CIG il cui link ai documenti di gara
  punta a un host interno, a un refuso di un host vivo o a un .gov.it scaduto È una violazione con tipo proprio
  (`invalid_link_internal_host`, `invalid_link_host_typo`, `invalid_link_legacy_govit`), mai un semplice
  «irraggiungibile»: il tipo prevale sullo stato del livello 1, livello `measured`;
- enti autonomi non presenti in IndicePA (office-aggregation-0.4, decisione di Fabio 1/12): entrano nel perimetro
  del Monitor con pagina propria (CIG, violazioni e AT, con le loro articolazioni), etichetta «ente autonomo non
  presente in IndicePA» e un riquadro che spiega perché (`autonomy_info`);
- imbuto di scoperta AT dalla home (at-discovery-0.1, decisione di Fabio 1/12, decisions/at-discovery-funnel-2026-12-01.md): gli esiti
  per ente (`lavoro/at-discovery/*-outcomes.jsonl`) vanno in `at.discovery` (livello e metodo che hanno trovato la
  sezione, o «non raggiungibile dalla home» dopo tutti i livelli: un dato, non una violazione) e i conteggi per
  livello in `at_discovery`; le sezioni trovate entrano come misure aggiunte (additions) con `discovery`;
- catena TLS incompleta (decisione 1/12, decisions/tls-incomplete-chain-2026-12-01.md): un URL `tls_invalid` del
  livello 1 su un host la cui catena si completa via AIA (`lavoro/tls-diagnosis-*.csv`, tools/tls_recheck.py) e il
  cui contenuto si leggeva (`tls_content_readable`) è raggiungibile, con l'avviso tecnico `tls_incomplete_chain`:
  non è una violazione. Inferenza per host, senza rileggere gli URL;
- doppia statistica (confidence-0.2, decisione di Fabio su D1 e D2 del 2/12): ogni numero di testa AT e PVL ha due
  cifre, «confermato» (livello `confirmed`) e «non conformità candidata» (violazioni misurate o candidate, non ancora
  confermate), mai sommate; `headline` in run.json, `confirmed`/`candidate` per classe;
- C1-bis e C1 (D2): nei conteggi delle violazioni entrano solo i CIG `candidate_non_compliance` dello stato per CIG
  delle esenzioni (`esiti/pvl-exemptions/<data>/cig_status.parquet`); esenti per interpretazione, non decidibili e
  difetto di sistema sono righe informative (`c1_info`), mai violazioni; senza il file nessun C1-bis/C1 è contato;
- link scritti male (D4, pvl-L1-0.4): `invalid_link_malformed` con `malformed_kind`, dal testo del link
  (`dedup.malformed`) o dalla riclassificazione del livello 1 (indirizzi incollati con errore HTTP); precedenza
  `invalid_link_internal_host` (anche IP non pubblici, `.local`, `.lan`) > refuso e .gov.it scaduto > malformato;
- esiti HTTP «indipendenti dall'origine» (D15, pvl-home-check-0.2): confermati solo da casa, prima candidati;
- nessun dato personale: nessun RUP, nessun nome di persona.
Fonti aperte in sola lettura (SQLite con `mode=ro`: alcuni file sono scritti da lavori in corso).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core import confidence, versions  # noqa: E402
from visibilita_pa.products.at import indexability as ix  # noqa: E402
from visibilita_pa.products.at import rules  # noqa: E402
from visibilita_pa.products.pvl import home_check  # noqa: E402
from visibilita_pa.products.pvl.dedup import INVALID, malformed, normalise, url_id  # noqa: E402
from visibilita_pa.registry import legacy_govit as lg  # noqa: E402
from visibilita_pa.registry import ipa_offices  # noqa: E402

L = ROOT / "lavoro"
DEFAULTS = {
    "perimeter": L / "at-map" / "ipa-reconcile-2026-11-11" / "perimeter.csv",
    "perimeter_summary": L / "at-map" / "ipa-reconcile-2026-11-11" / "summary.json",
    "ipa": L / "ipa" / "enti-2026-11-11.csv",
    "beta": L / "beta" / "enti.csv.gz",
    "at_map": L / "at-map" / "cross-pvl-2026-11.sqlite",
    "level0_entities": L / "pvl-level0" / "by_entity.csv",
    "level0_summary": L / "pvl-level0" / "summary.json",
    "level0_parquet": L / "pvl-level0" / "cig_level0.parquet",
    "level1": L / "pvl-level1" / "2026-12-pvl" / "level1.csv",
    "level1_summary": L / "pvl-level1" / "2026-12-pvl" / "summary.json",
    "link_cig": Path("/home/mxmap.it/analisi-spesa-ict/lavoro/pvl/link_cig.csv"),
    "residential": L / "residential" / "countercheck-2026-12.sqlite",
    "at_changes": L / "at-map" / "changes-2026-12.jsonl",
    "office_map": L / "ipa" / "office-map-2026-12-01.csv",  # tools/build_office_map.py; se manca, nessuna aggregazione
    "at_additions": L / "at-map" / "additions-2026-12.jsonl",  # tools/at/additions.py; può mancare
    # domini .gov.it scaduti (tools/legacy_govit.py, decisione 1/12): lato IPA e lato PVL; possono mancare
    "legacy_govit": L / "ipa" / "legacy-govit-2026-12-01.csv",
    "sfe": L / "ipa" / "sfe-2026-12-01" / "unita-organizzative-sfe.csv",  # comune ISTAT degli enti autonomi
    # enti fuori IndicePA tenuti alla trasparenza (indicepa-expand, `included=true`): nel perimetro come gruppo a
    # parte (Fabio, 7/12/2026); se manca il file, nessuno
    "expand_extension": ROOT / "data" / "runs" / "indicepa-expand-extension-2026-12r1" / "extension.csv",
    "tls_diagnosis": L / "tls-diagnosis-2026-12-01.csv",  # tools/tls_recheck.py; può mancare
    # host TLS «non verificabili» per curl che Chrome vero apre senza avvisi (tls-aia-0.2, 8/12): come la catena
    # incompleta, avviso tecnico e non violazione; può mancare
    "tls_chrome": L / "tls-chrome" / "pvl-2026-12-08.jsonl",
    "pvl_link_defects": L / "pvl-govit" / "link-defects-2026-12-02-r2.csv",  # legacy-govit-0.4.1 (verificato)
    # riclassificazione del livello 1 con le regole pvl-L1-0.4 (link scritti male, D4); può mancare: il giro
    # 2026-12-pvl è già misurato con pvl-L1-0.4 e non ne ha bisogno
    "level1_reclass": L / "pvl-level1" / "2026-12-pvl" / "level1-reclass.csv",
    # stato per CIG delle esenzioni (W1-4, D2): solo le `candidate_non_compliance` sono violazioni; può mancare
    "exemptions": ROOT / "esiti" / "pvl-exemptions" / "2026-12-01" / "cig_status.parquet",
    # accesso civico (R7): manifest degli export dei giri FOIA del perimetro (giro IndicePA + enti fuori IndicePA);
    # i mancanti si saltano, senza nessuno run.json non ha il blocco `foia`
    "foia_manifests": [L / "foia" / "runs" / r / "export" / "export-manifest.json"
                       for r in ("foia-2026-12", "foia-expand-2026-12")],
    # imbuto di scoperta AT dalla home (products/at/discovery.py export): esiti per ente; la cartella può mancare
    "at_discovery": L / "at-discovery",
    # T-002: siti trovati dagli ingressi alternativi (tabella alt_entries); se manca, nessuna nota
    "alt_entries_db": L / "at-discovery" / "discovery.sqlite",
    # ricontrollo confermabile della mappa (at-map-0.4): conferme per sezione (W2-2, AT-03); possono mancare
    "at_recheck": [L / "at-map" / "recheck-2026-12.sqlite", L / "at-map" / "recheck-2026-12h.sqlite"],
}

# --- AT: stato per ente ----------------------------------------------------------------------------
# codici inglesi; le etichette italiane stanno in dashboards/build.py (STATUS_LABEL)
AT_NOT_MEASURED = "at_not_measured"
WAF_VERDICTS = {"blocked_waf_ua", "blocked_waf_ip", "blocked_challenge", "login_required", "rate_limited"}
ROBOTS_VERDICTS = {"blocked_robots_home", "blocked_robots_section", "blocked_noindex"}
# gravità crescente: lo stato dell'ente è quello della sua sezione viva peggiore (regola di Fabio 6/11)
AT_RANK = {"at_compliant": 0, "at_tls_invalid": 1, "at_unstructured": 2, "at_not_indexable": 3,
           "at_datacenter_blocked": 4, "at_browser_only": 5}
# pagina «Amministrazione/Società trasparente» collegata dalla home ma senza le sotto-sezioni obbligatorie (all. A
# d.lgs. 33/2013): stato a sé (decisione di Fabio, 8/12/2026); viene dall'imbuto di conferma (at-confirm)
UNSTRUCTURED_VIA = "unstructured_page"


def section_state(r: dict) -> tuple[str, str, dict]:
    """(status, outcome, signals) di una sezione AT viva della mappa at-map-0.2."""
    verdicts = r.get("indexability") or {}
    blocked = ix.engines_blocked(verdicts)
    res = r.get("residential") or {}
    ev = r.get("evidence") or {}
    if res.get("access_scope") == "datacenter_blocked":
        # prova da casa dell'imbuto (L5, Chrome) senza la controprova completa: candidata (at-browser-0.2)
        inferred = {"inferred": True} if res.get("proof") == "l5_discovery" else {}
        return ("at_datacenter_blocked", "datacenter_blocked",
                {"active_block": ev.get("active_block") or "blocked_waf_ip", "access_scope": "datacenter_blocked",
                 **inferred})
    worst = next((verdicts[i] for i in blocked), "indexable")
    waf = next((verdicts[i] for i in blocked if verdicts[i] in WAF_VERDICTS), "")
    if waf:
        return "at_browser_only", waf, {"active_block": waf}
    tls = {"tls_defect": ev["tls_defect"]} if ev.get("tls_defect") else {}
    if r.get("discovered_via") == UNSTRUCTURED_VIA or r.get("structure") == "unstructured":
        # la struttura manca: lo stato è questo anche se robots o noindex bloccano (i motori bloccati restano segnali)
        return "at_unstructured", "unstructured", {"outcome": "accessible", **tls,
                                                   **({"engines_blocked": blocked} if blocked else {})}
    if blocked:
        return "at_not_indexable", worst, {"outcome": "accessible", **tls}
    if tls:
        # sezione presente, letta oltre un certificato TLS non valido (at-tls-0.1, decisione di Fabio 7/12/2026):
        # il difetto si segnala come stato a sé; robots e noindex sono comunque misurati
        return "at_tls_invalid", ev["tls_defect"], {"outcome": "accessible", **tls}
    return "at_compliant", "indexable", {"outcome": "accessible"}


def registrable(host: str) -> str:
    """Dominio del gestore: ultime 2 etichette, 3 se la penultima è una sigla (gov.it, edu.it, prov. «rc.it»)."""
    parts = (host or "").lower().strip(".").split(".")
    if len(parts) >= 3 and (len(parts[-2]) <= 3 or parts[-2] in ("gov", "edu", "comune")):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def provider(section_host: str, ipa_site: str) -> str:
    """Hoster della sezione AT: «own_site» se sta sul dominio del sito istituzionale IPA."""
    h = (section_host or "").lower()
    site = (ipa_site or "").lower().split("://")[-1].split("/")[0].removeprefix("www.")
    if site and (h == site or h.endswith("." + site) or registrable(h) == registrable(site)):
        return "own_site"
    return registrable(h)


# esito della rimisura (record `after` dei cambiamenti) -> stato della sezione
OUTCOME_STATUS = {"indexable": "at_compliant", "datacenter_blocked": "at_datacenter_blocked",
                  **{v: "at_not_indexable" for v in ROBOTS_VERDICTS}, **{v: "at_browser_only" for v in WAF_VERDICTS}}


def change_state(state: dict | None) -> tuple[str, str, dict] | None:
    """(status, outcome, signals) da uno stato `before`/`after` dei cambiamenti; None se non riconducibile a
    una sezione viva (in quel caso resta la misura della mappa)."""
    if not state:
        return None
    out = state.get("outcome") or ""
    st = state.get("status") if state.get("status") in AT_RANK else OUTCOME_STATUS.get(out)
    if not st:
        return None
    if st == "at_datacenter_blocked":
        return st, out or "datacenter_blocked", {"active_block": "blocked_waf_ip", "access_scope": "datacenter_blocked",
                                                 **({"inferred": True} if state.get("inferred") else {})}
    if st == "at_browser_only":
        return st, out, {"active_block": out}
    return st, out or ("indexable" if st == "at_compliant" else ""), {"outcome": "accessible"}


def load_changes(path: Path) -> list[dict]:
    """Record della rimisura AT (una riga JSON per sezione). Il file può mancare o essere a metà (lo scrive un
    lavoro in corso): righe illeggibili o senza ente/URL si saltano; per la stessa sezione vale l'ultima."""
    if not path or not path.exists():
        return []
    last: dict[tuple[str, str], dict] = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            try:
                rec = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(rec, dict) or not rec.get("entity_id") or not (rec.get("url") or rec.get("host")):
                continue
            key = (rec["entity_id"], rec.get("url") or rec.get("host"))
            if key not in last or (rec.get("detected") or "") >= (last[key].get("detected") or ""):
                last[key] = rec
    return list(last.values())


def changes_by_entity(records: list[dict]) -> dict[str, dict]:
    """{entity_id: {url: record}}: i record si abbinano alle sezioni della mappa per URL."""
    out: dict[str, dict] = defaultdict(dict)
    for rec in records:
        if rec.get("url"):
            out[rec["entity_id"]][rec["url"]] = rec
    return out


def change_direction(before: str, after: str) -> str:
    if before not in AT_RANK or after not in AT_RANK or before == after:
        return "changed"
    return "improved" if AT_RANK[after] < AT_RANK[before] else "worsened"


# --- articolazioni di enti IPA (decisione 1/12/2026) ------------------------------------------------------
OFFICE_PARENT_SITE = "parent_site"  # sezione dell'articolazione sul dominio del sito dell'ente: conta per l'ente
OFFICE_ELSEWHERE = "elsewhere"      # su un altro dominio: si mostra nella scheda dell'ente, non decide lo stato


def merge_office_maps(maps: dict, office_parent: dict[str, str], ipa_sites: dict[str, str]) -> dict:
    """Mappe AT con le risorse delle articolazioni attaccate all'ente di appartenenza.

    Una sezione già nella mappa dell'ente (stesso URL) conta una volta; le altre risorse portano `office_cf` e
    `office_scope`. Le mappe delle articolazioni restano fuori: non sono enti. Le mappe originali non cambiano."""
    out = dict(maps)
    by_parent: dict[str, list[str]] = defaultdict(list)
    for office, parent in office_parent.items():
        if office in maps:
            by_parent[parent].append(office)
    for parent, offices in by_parent.items():
        doc = dict(maps.get(parent) or {"entity_id": parent, "updated": "", "resources": []})
        res = list(doc.get("resources") or [])
        seen = {r.get("url", "") for r in res}
        for office in sorted(offices):
            odoc = maps[office]
            doc["updated"] = max(doc.get("updated") or "", odoc.get("updated") or "")
            for r in odoc.get("resources") or []:
                if r.get("url", "") in seen:
                    continue
                seen.add(r.get("url", ""))
                scope = OFFICE_PARENT_SITE if provider(r.get("host", ""), ipa_sites.get(parent, "")) == "own_site" \
                    else OFFICE_ELSEWHERE
                res.append({**r, "office_cf": office, "office_scope": scope})
        doc["resources"] = res
        out[parent] = doc
    return out


def load_additions(path: Path) -> list[dict]:
    """Misure AT aggiunte (una riga JSON per sezione, con la risorsa in `resource`); il file può mancare."""
    out = []
    if not path or not Path(path).exists():
        return out
    with open(path, encoding="utf-8") as f:
        for ln in f:
            try:
                rec = json.loads(ln)
            except ValueError:
                continue
            if isinstance(rec, dict) and rec.get("entity_id") and (rec.get("resource") or {}).get("url"):
                out.append(rec)
    return out


def load_discovery(directory: Path) -> dict[str, dict]:
    """Esiti dell'imbuto di scoperta AT (`<run>-outcomes.jsonl` di discovery.py export): per ente vale il record
    più recente; la cartella e i file possono mancare."""
    out: dict[str, dict] = {}
    if not directory or not Path(directory).is_dir():
        return out
    for path in sorted(Path(directory).glob("*-outcomes.jsonl")):
        with open(path, encoding="utf-8") as f:
            for ln in f:
                try:
                    rec = json.loads(ln)
                except ValueError:
                    continue
                eid = rec.get("entity_id")
                if eid and (rec.get("updated") or "") >= (out.get(eid, {}).get("updated") or ""):
                    out[eid] = rec
    return out


DISCOVERY_KEYS = ("outcome", "level", "method_version", "link_kind", "egress", "levels_tried", "l5_pending", "run")


def discovery_block(discovery: dict[str, dict], ents: list[dict]) -> dict:
    """Conteggi per il cruscotto: enti per esito dell'imbuto e per primo livello che ha trovato la sezione."""
    recs = [x["at"]["discovery"] for x in ents if x["at"].get("discovery")]
    return {"method_version": next((r.get("method_version", "").split("/")[0] for r in recs if r.get("method_version")),
                                   "at-discovery-0.1"),
            "entities": len(recs), "outcomes": dict(Counter(r["outcome"] for r in recs)),
            "found_at_level": dict(sorted(Counter(r["level"] for r in recs if r["outcome"] == "found_from_home").items())),
            "not_linked_at_level": dict(sorted(Counter(r["level"] for r in recs
                                                       if r["outcome"] == "found_not_linked").items())),
            "l5_pending": sum(1 for r in recs if r.get("l5_pending")),
            "runs": sorted({r.get("run", "") for r in recs})} if recs else {}


def apply_additions(maps: dict, additions: list[dict]) -> dict:
    """Mappe con le sezioni aggiunte (stesso URL = una sola risorsa); le mappe originali non cambiano."""
    out = dict(maps)
    for rec in additions:
        eid, r = rec["entity_id"], rec["resource"]
        doc = dict(out.get(eid) or {"entity_id": eid, "updated": "", "resources": []})
        if r["url"] not in {x.get("url") for x in doc.get("resources") or []}:
            doc["resources"] = list(doc.get("resources") or []) + [r]
        doc["updated"] = max(doc.get("updated") or "", rec.get("detected") or "")
        out[eid] = doc
    return out


def merge_office_changes(changes: dict[str, dict], office_parent: dict[str, str]) -> dict[str, dict]:
    """Record di rimisura delle articolazioni spostati sull'ente (per URL; vince quello dell'ente)."""
    out = {k: dict(v) for k, v in changes.items()}
    for office, parent in office_parent.items():
        for url, rec in (changes.get(office) or {}).items():
            out.setdefault(parent, {}).setdefault(url, rec)
    return out


def recheck_state(conf: dict | None) -> tuple[str, str, dict] | None:
    """(status, outcome, signals) di una sezione dal ricontrollo confermabile (at-map-0.4, W2-2/AT-03), solo se la
    sezione è **confermata** (`confirmed`: ≥ 60 min per robots, noindex e WAF; 3 giorni UTC per la rete). Gli stati
    `server_confirmed` (serve la controprova da casa), `measured` e `ko_provisional` non cambiano la misura."""
    if not conf or conf.get("section_confirmation") != "confirmed":
        return None
    st, out = conf.get("section_status") or "", conf.get("section_outcome") or ""
    if st not in AT_RANK and st != "at_not_live":
        return None
    sig = {"outcome": "accessible", "confirmation": "confirmed", "ko_days": int(conf.get("ko_days") or 0),
           "recheck_measures": int(conf.get("measures") or 0), "recheck_since": (conf.get("since") or "")[:10]}
    if st == "at_datacenter_blocked":
        sig.update(active_block="blocked_waf_ip", access_scope="datacenter_blocked")
    elif st == "at_browser_only":
        sig.update(active_block=out)
    return st, out or ("indexable" if st == "at_compliant" else ""), sig


def load_recheck(paths) -> dict[str, dict]:
    """{entity_id: {url: conferma}} dai DB del ricontrollo (`lavoro/at-map/recheck-<run>.sqlite`, tabella
    `confirmations`); a parità di URL vale l'aggiornamento più recente. I DB possono mancare."""
    out: dict[str, dict] = defaultdict(dict)
    for p in paths or []:
        if not p or not Path(p).exists():
            continue
        c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
        cols = ("entity_id", "url", "updated", "confirmation", "section_confirmation", "section_status",
                "section_outcome", "since", "ko_days", "measures")
        for row in c.execute(f"SELECT {', '.join(cols)} FROM confirmations"):
            d = dict(zip(cols, row))
            prev = out[d["entity_id"]].get(d["url"])
            if not prev or (d["updated"] or "") >= (prev["updated"] or ""):
                out[d["entity_id"]][d["url"]] = d
        c.close()
    return out


def at_entity(doc: dict | None, ipa_site: str, changes: dict | None = None, recheck: dict | None = None) -> dict:
    """Blocco `at` + segnali di confidenza + piattaforma di un ente, dalla sua mappa (o None se non misurato).

    changes: {url: record} della rimisura (map.py remeasure). Lo stato `after` è quello corrente (la rimisura
    aggiorna anche la mappa salvata: qui vale anche se il file arriva prima della mappa); `original_status` è lo
    stato dell'ente con gli stati `before`, cioè alla misura di novembre.
    Le risorse di un'articolazione fuori dal dominio dell'ente (`office_scope = elsewhere`, merge_office_maps)
    restano nella scheda ma non decidono lo stato."""
    changes = changes or {}
    recheck = recheck or {}
    aside = {r.get("url", "") for r in (doc or {}).get("resources", []) if r.get("office_scope") == OFFICE_ELSEWHERE}
    # regola per URL con i titoli registrati della risorsa (rules.rule_of: albo riconosciuto anche dal titolo)
    rule_at = {r.get("url", ""): rules.rule_of(r) for r in (doc or {}).get("resources", [])
               if r.get("kind") == "at_section"}
    rule = lambda url: rule_at[url] if url in rule_at else rules.resource_rule(url)  # noqa: E731
    counts = lambda url: rule(url) is None and url not in aside  # noqa: E731
    if not doc:
        return {"status": AT_NOT_MEASURED, "outcome": "not_measured", "platform": "not_measured",
                "signals": {"outcome": "not_decidable", "reason": "at_map_not_run"}, "resources": [],
                "verdict": "", "measured_on": "", "original_status": AT_NOT_MEASURED, "changes": []}
    # pagine di errore e URL di motori di ricerca non sono sezioni AT: escono dalla mappa
    kept = [r for r in doc.get("resources", []) if rule(r.get("url", "")) not in rules.NOT_A_SECTION]
    live = [r for r in kept if r.get("kind") == "at_section" and (r.get("accessibility") or "") == "ok_reachable"]
    rows = []  # (stato corrente, risorsa, record di rimisura)
    for r in live:
        rec = changes.get(r.get("url", ""))
        rc = recheck_state(recheck.get(r.get("url", "")))
        if rc and rc[0] == "at_not_live":
            continue  # confermata non più viva dal ricontrollo (3 giorni): non decide lo stato
        rows.append((rc or change_state((rec or {}).get("after")) or section_state(r), r, rec))
    resources = []
    for (st, out, _), r, rec in rows:
        after = (rec or {}).get("after") or {}
        resources.append({"resource_id": r.get("resource_id", ""), "kind": r.get("kind", ""),
                          "host": r.get("host", ""), "url": r.get("url", ""),
                          "relation": provider(r.get("host", ""), ipa_site),
                          "discovered_via": r.get("discovered_via", ""), "outcome": out, "status": st,
                          "rule": rule(r.get("url", "")) or "",
                          "engines_blocked": [] if st == "at_compliant" else
                          ix.engines_blocked(r.get("indexability") or {}),
                          "page_sha256": r.get("page_sha256", ""),
                          "robots_sha256": after.get("robots_sha256") or r.get("robots_section_sha256", ""),
                          "measured_on": (after.get("measured_on") or r.get("last_seen") or
                                          (r.get("evidence") or {}).get("ts") or "")[:10],
                          "remeasured": bool(rec or r.get("remeasured")),
                          **({"confirmation": "confirmed"} if recheck_state(recheck.get(r.get("url", ""))) else {}),
                          "office_cf": r.get("office_cf", ""), "office_scope": r.get("office_scope", ""),
                          "tls_incomplete_chain": bool((r.get("evidence") or {}).get("tls_incomplete_chain")),
                          **({"discovery": {k: (r.get("discovery") or {}).get(k, "") for k in
                                            ("level", "method_version", "link_kind", "egress")}}
                             if r.get("discovery") else {})})
    # cambiamenti dell'ente: tutte le sezioni rimisurate che contano o sono albo (anche se ora non sono più vive)
    recs = [rec for url, rec in changes.items() if rule(url) not in rules.NOT_A_SECTION]
    # stato alla misura di novembre: sezioni vive con il loro stato `before`, più quelle che non lo sono più
    before = {url: change_state(rec.get("before")) for url, rec in changes.items() if counts(url)}
    original = [before.get(r.get("url", "")) or section_state(r) for r in live if counts(r.get("url", ""))]
    original += [st for url, st in before.items() if st and url not in {r.get("url") for r in live}]
    original_status = max((t[0] for t in original), key=AT_RANK.get) if original else AT_NOT_MEASURED
    # l'albo pretorio resta nella scheda ma non decide lo stato dell'ente (decisione di Fabio 1/12)
    counting = [t for t in rows if counts(t[1].get("url", ""))]
    measured_on = max([(doc.get("updated") or "")[:10]] + [x["measured_on"] for x in resources if x["remeasured"]])
    if not counting:  # nessuna sezione viva che conti: la mappa da sola non decide
        return {"status": AT_NOT_MEASURED, "outcome": "not_decidable", "platform": "not_measured",
                "signals": {"outcome": "not_decidable"}, "resources": resources,
                "verdict": "no_live_section", "measured_on": measured_on,
                "original_status": original_status, "changes": recs}
    (status, outcome, signals), worst, _ = max(counting, key=lambda t: AT_RANK[t[0][0]])
    verdict = ix.entity_verdict([r for r in kept if counts(r.get("url", ""))])["verdict"]
    if any(t[2] for t in counting):  # lo stato corrente viene dalla rimisura
        verdict = "compliant_art9" if status == "at_compliant" else "violation_art9"
    return {"status": status, "outcome": outcome, "signals": signals, "resources": resources,
            "platform": provider(worst.get("host", ""), ipa_site), "verdict": verdict,
            "measured_on": measured_on, "original_status": original_status, "changes": recs}


# --- PVL livello 1: stato per URL ------------------------------------------------------------------
# priorità per CIG con più link: vince lo stato peggiore
URL_STATES = ("ko_confirmed", "datacenter_blocked", "ko_pending", "unknown", "ok_tls_incomplete_chain", "ok",
              "not_sampled")
# regola «confermato da casa» per URL (decisione di Fabio 1/12, revisione R1.4): products/pvl/home_check.py, la
# stessa della dashboard interna PVL livello 1
HOME_PASSED, RESIDENTIAL_ELIGIBLE = home_check.HOME_PASSED, home_check.RESIDENTIAL_ELIGIBLE
url_state = home_check.url_state
load_residential = home_check.load_residential
load_tls_incomplete = home_check.load_tls_incomplete
TLS_CHROME_SUBTYPES = ("tls_unverifiable_chain", "tls_untrusted_root", "tls_handshake_failed")


def load_tls_browser_ok(diagnosis: Path, chrome: Path) -> set[str]:
    """tls-aia-0.2: host che curl non verifica (catena non verificabile, radice non attendibile, handshake) ma che
    Chrome vero apre senza errori (un URL per host, `tools/at/tls_sections.chrome_check`). Inferenza per host,
    come per la catena incompleta (decisione del 1/12; «decide il browser», 7/12)."""
    if not diagnosis or not chrome or not Path(diagnosis).exists() or not Path(chrome).exists():
        return set()
    sub = {r["host"]: r["subtype"] for r in csv.DictReader(open(diagnosis, encoding="utf-8"))}
    ok = set()
    for ln in open(chrome, encoding="utf-8"):
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        if d.get("host") and not d.get("error") and (d.get("status") or 0) < 400 and \
                sub.get(d["host"]) in TLS_CHROME_SUBTYPES:
            ok.add(d["host"])
    return ok


def load_level1(path: Path, residential: dict, tls_incomplete: set | None = None,
                outcomes: dict | None = None) -> tuple[dict, dict, Counter]:
    """({url_id: state}, {url_id: host}, Counter of KO-confirmed eligible URLs by residential coverage).
    outcomes: se dato, si riempie con {url_id: esito del livello 1} degli URL non raggiungibili (elenco dei casi).

    Revisione R1.4 (Fabio, 1/12): un KO di rete resta `ko_confirmed` solo se la controprova lo ha visto KO anche
    da casa: l'URL stesso, oppure il campione del suo host è tutto KO da casa (se almeno un URL del campione passa,
    la controprova riprova tutti gli URL dell'host e gli altri sono ancora in coda)."""
    import duckdb
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='2GB'")
    with open(path, encoding="utf-8") as f:
        header = f.readline()
    cols = header.strip().split(",")
    readable_col = "coalesce(tls_content_readable, '')" if "tls_content_readable" in cols else "''"
    status_col = "coalesce(status, '')" if "status" in cols else "''"
    rows = d.execute(f"""SELECT url_id, host, outcome, coalesce(characteristic, ''), coalesce(confirmation, ''),
        {readable_col}, {status_col} FROM read_csv('{path}', header=true, all_varchar=true)""").fetchall()
    by_url, by_host_res, _ = residential
    tls_incomplete = tls_incomplete or set()
    states, hosts, coverage = {}, {}, Counter()
    for uid, host, outcome, ch, cf, readable, status in rows:
        uv = by_url.get(uid)
        st = home_check.final_state(outcome, ch, cf, host, uv, by_host_res.get(host), readable, tls_incomplete,
                                    status, by_host_res.get((home_check.GROUP_HTTP, host)))
        if st == "ok_tls_incomplete_chain":
            # catena incompleta completata via AIA, contenuto già letto senza verifica: raggiungibile (avviso tecnico)
            coverage["tls_incomplete_chain_freed"] += 1
            coverage["tls_incomplete_chain_freed_confirmed"] += cf.startswith("confirmed")
        elif st == "ko_confirmed_residential_pending":
            coverage["pending"] += 1
            coverage["pending_http"] += home_check.kind_of(outcome, status) == "http"
        elif st == "ko_confirmed" and outcome in RESIDENTIAL_ELIGIBLE and uv is None:
            coverage["host_sampled"] += 1   # campione dell'host tutto KO da casa
        states[uid], hosts[uid] = st, host
        if outcomes is not None and outcome != "ok_reachable":
            outcomes[uid] = outcome
    return states, hosts, coverage


def cig_links(link_cig: Path, level0_parquet: Path) -> list[tuple[str, str, str]]:
    """[(entity_id, cig, link)] dei CIG `ok_has_link` (stessa regola del campione L1: primo link dell'avviso)."""
    import duckdb
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='3GB'")
    return d.execute(f"""SELECT DISTINCT o.entity_id, p.cig, trim(split_part(p.documenti_di_gara_link, ' | ', 1))
        FROM read_csv('{link_cig}', header=true, all_varchar=true) p
        JOIN (SELECT cig, entity_id FROM read_parquet('{level0_parquet}') WHERE outcome = 'ok_has_link') o USING (cig)
        WHERE coalesce(p.documenti_di_gara_link, '') <> ''""").fetchall()


# tipi dei link scritti male in ordine di precedenza (D4, Fabio 2/12: vince il più specifico, che dice all'ente la
# causa e la correzione): host interno > refuso dell'host e .gov.it scaduto > link malformato
LINK_TYPES = lg.LINK_TYPE_ORDER  # internal_host, host_typo, legacy_govit, malformed
MALFORMED = lg.LINK_MALFORMED


def internal_by_syntax(link: str) -> bool:
    """Link `host_missing` che porta alla rete interna dell'ente (IP non pubblico, `.local`, `.lan`): per la
    precedenza di D4 è `invalid_link_internal_host`."""
    import ipaddress
    import re
    rest = re.sub(r"^[A-Za-z][A-Za-z0-9+.\-]*:", "", (link or "").strip()).lstrip("/\\")
    host = re.split(r"[/\\?#]", rest)[0].rsplit("@", 1)[-1].lower().strip(".")
    host = host.strip("[]") if host.startswith("[") else host.split(":")[0]
    if host.endswith((".local", ".lan")) or host == "localhost":
        return True
    try:
        return not ipaddress.ip_address(host).is_global
    except ValueError:
        return False


def malformed_type(link: str, uid: str, reclass: set) -> str:
    """Tipo del link scritto male dal suo testo (pvl-L1-0.4, `dedup.malformed`) o dalla riclassificazione del
    livello 1 (indirizzi incollati con un errore HTTP); "" se il link è scritto bene."""
    kind, hard = malformed(link)
    if hard:
        return lg.LINK_INTERNAL if kind == "host_missing" and internal_by_syntax(link) else MALFORMED
    return MALFORMED if uid and uid in reclass else ""


# stato del link di un CIG -> chiave PVL della violazione (elenco dei casi)
STATE_KEY = {"ko_confirmed": "unreachable", "ko_confirmed_residential_pending": "unreachable_candidate",
             "invalid_link_internal_host": "link_internal_host", "invalid_link_host_typo": "link_host_typo",
             "invalid_link_legacy_govit": "link_legacy_govit", "invalid_link_malformed": "link_malformed"}


def load_reclass(path: Path) -> set[str]:
    """url_id con tipo `invalid_link_malformed` nella riclassificazione pvl-L1-0.4 del livello 1 (può mancare)."""
    if not path or not Path(path).exists():
        return set()
    with open(path, encoding="utf-8", newline="") as f:
        return {r["url_id"] for r in csv.DictReader(f) if r.get("violation_type") == MALFORMED}


def pvl_link_counts(rows, states: dict, hosts: dict, entities: set,
                    typed: dict | None = None, reclass: set | None = None,
                    cases: list | None = None, outcomes: dict | None = None) -> tuple[dict, dict]:
    """Per ente: {state: CIG}. Per host: {state: CIG} (articoli). Un CIG con più link prende lo stato peggiore.
    typed: {(CF, CIG): tipo} dei link scritti male (legacy-govit); reclass: url_id malformati della riclassificazione
    del livello 1. Il tipo prevale su ogni stato del livello 1; fra i tipi vale la precedenza di D4.
    cases: se data, riceve un caso per CIG con violazione (case_rows), per l'elenco verificabile per ente."""
    typed, reclass = typed or {}, reclass or set()
    order = {s: i for i, s in enumerate(LINK_TYPES + ("ko_confirmed", "ko_confirmed_residential_pending")
                                        + URL_STATES[1:])}
    ids: dict[str, str] = {}
    kinds: dict[str, str] = {}
    per_cig: dict[tuple[str, str], tuple[str, str]] = {}
    for eid, cig, link in rows:
        if eid not in entities:
            continue
        if link not in ids:
            n = normalise(link)
            ids[link] = url_id(link) if n and not n.startswith(INVALID) else ""
            kinds[link] = malformed_type(link, ids[link], reclass)
        uid = ids[link]
        types = [x for x in (typed.get((eid, cig)), kinds[link]) if x]
        st = min(types, key=LINK_TYPES.index) if types else (states.get(uid, "not_sampled") if uid else "not_sampled")
        cur = per_cig.get((eid, cig))
        if cur is None or order[st] < order[cur[0]]:
            per_cig[(eid, cig)] = (st, hosts.get(uid, ""), link, uid)
    if cases is not None:
        outcomes = outcomes or {}
        for (eid, cig), (st, host, link, uid) in sorted(per_cig.items()):
            key = STATE_KEY.get(st)
            if key:
                detail = ((malformed(link)[0] or ("concatenated" if st == MALFORMED else "")) if st in LINK_TYPES
                          else outcomes.get(uid, ""))
                cases.append({"office_cf": eid, "cig": cig, "code": key, "detail": detail, "link": link})
    by_entity: dict[str, Counter] = defaultdict(Counter)
    by_host: dict[str, Counter] = defaultdict(Counter)
    for (eid, _), (st, host, _l, _u) in per_cig.items():
        by_entity[eid][st] += 1
        if host:
            by_host[host][st] += 1
    return by_entity, by_host


# record rappresentativi per la scala di confidenza: il livello resta derivato da confidence.level
# Solo le chiavi che sono violazioni: la somma del tally è pvl_viol(p) (riquadro, ciambella e tabella coincidono).
# Un KO di un solo giorno (`unreachable_pending`) e un esito discorde (`link_unknown`) non sono violazioni.
PVL_RECORDS = {
    # C1-bis e C1: solo le non conformità candidate dello stato per CIG (D2); una lettura dello snapshot: misurato
    "c1bis_candidate": {"outcome": "notice_absent_in_mirror"},
    "c1_candidate": {"outcome": "link_absent_in_mirror"},
    # 3 giorni dal server e KO anche da casa: confermato
    "unreachable": {"outcome": "unreachable", "ko_days": 3},
    # 3 giorni dal server, controprova da casa in corso: una sola origine, candidato
    "unreachable_candidate": {"outcome": "unreachable", "ko_days": 3, "countercheck_pending": True},
    # link scritti male (legacy-govit-0.2): host interno, refuso, .gov.it scaduto; dato deterministico, misurato
    "link_internal_host": {"outcome": "invalid_link_host"},
    "link_host_typo": {"outcome": "invalid_link_host"},
    "link_legacy_govit": {"outcome": "invalid_link_host"},
    "link_malformed": {"outcome": "invalid_link_syntax"},          # dal testo del link (D4): misurato
}
# stati informativi di C1-bis e C1 nello stato per CIG (D2): non sono violazioni
C1_INFO = ("exempt_interpretation", "not_decidable", "system_defect")
C1_CANDIDATE = "candidate_non_compliance"


def exemption_cases(path: Path) -> list[dict]:
    """Casi C1-bis e C1 `candidate_non_compliance` dello stato per CIG (D2), per l'elenco verificabile per ente."""
    if not path or not Path(path).exists():
        return []
    import duckdb
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='2GB'")
    return [{"office_cf": cf, "cig": cig, "code": "c1bis_candidate" if o == "C1bis_no_pvl_notice" else "c1_candidate",
             "detail": fam or "", "link": ""}
            for cf, cig, o, fam in d.execute(f"""SELECT entity_cf, cig, outcome, family FROM read_parquet('{path}')
                WHERE status = '{C1_CANDIDATE}' ORDER BY entity_cf, cig""").fetchall()]


CASE_FIELDS = ["entity_id", "office_cf", "cig", "figure", "code", "violation_type", "detail", "link"]


def write_cases(path: Path, cases: list[dict], office_parent: dict[str, str], inside: set[str]) -> int:
    """Elenco dei CIG con violazione (doppia statistica, confidence-0.2): uno per riga, con la cifra pubblica
    («confirmed» o «candidate»), il codice della classe, il tipo, il dettaglio (esito del livello 1, sottotipo del
    link o famiglia delle esenzioni) e il link. Dati di fonte pubblica (mirror ANAC), nessun dato personale. Il sito
    lo divide per ente (`enti/<cf>-cig.csv`)."""
    import gzip
    n = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CASE_FIELDS)
        w.writeheader()
        for c in sorted(cases, key=lambda c: (office_parent.get(c["office_cf"], c["office_cf"]), c["code"], c["cig"])):
            eid = office_parent.get(c["office_cf"], c["office_cf"])
            if eid not in inside:
                continue
            fig = confidence.public_figure(confidence.level(PVL_RECORDS[c["code"]]))
            w.writerow({**c, "entity_id": eid, "office_cf": "" if c["office_cf"] == eid else c["office_cf"],
                        "figure": fig, "violation_type": VIOLATION_TYPE.get(c["code"], c["code"])})
            n += 1
    tmp.replace(path)
    return n


def load_exemptions(path: Path, office_parent: dict[str, str] | None = None) -> dict[str, Counter] | None:
    """{ente: Counter} dallo stato per CIG delle esenzioni (W1-4): chiavi `c1bis_candidate`, `c1_candidate` e
    `c1_<stato informativo>` (C1-bis e C1 insieme). Le articolazioni vanno all'ente di appartenenza. None se il file
    manca: allora nessun C1-bis/C1 è contato come violazione (D2)."""
    if not path or not Path(path).exists():
        return None
    import duckdb
    office_parent = office_parent or {}
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='2GB'")
    out: dict[str, Counter] = defaultdict(Counter)
    for cf, outcome, status, n in d.execute(f"""SELECT entity_cf, outcome, status, count(*)
            FROM read_parquet('{path}') GROUP BY ALL""").fetchall():
        eid = office_parent.get(cf, cf)
        if status == C1_CANDIDATE:
            out[eid]["c1bis_candidate" if outcome == "C1bis_no_pvl_notice" else "c1_candidate"] += n
        else:
            out[eid][f"c1_{status}"] += n
    return out


def pvl_block(l0: dict | None, links: Counter, ex: Counter | None = None) -> tuple[dict, dict]:
    """(blocco `pvl`, tally di confidenza delle violazioni PVL) di un ente. ex: stato per CIG di C1-bis e C1
    (load_exemptions); senza, C1-bis e C1 restano letture dello snapshot e nessuno è una violazione (D2)."""
    g = lambda k: int((l0 or {}).get(k) or 0)  # noqa: E731
    ex = ex or Counter()
    p = {"cigs": g("cigs"), "c1bis_missing": g("C1bis_no_pvl_notice"), "c1_missing": g("C1_no_link"),
         "c1bis_candidate": ex.get("c1bis_candidate", 0), "c1_candidate": ex.get("c1_candidate", 0),
         **{f"c1_{s}": ex.get(f"c1_{s}", 0) for s in C1_INFO},
         "unreachable": links.get("ko_confirmed", 0),
         "unreachable_candidate": links.get("ko_confirmed_residential_pending", 0),
         "unreachable_pending": links.get("ko_pending", 0),
         "datacenter_blocked": links.get("datacenter_blocked", 0),
         "link_unknown": links.get("unknown", 0), "link_not_sampled": links.get("not_sampled", 0),
         "link_internal_host": links.get("invalid_link_internal_host", 0),
         "link_host_typo": links.get("invalid_link_host_typo", 0),
         "link_legacy_govit": links.get("invalid_link_legacy_govit", 0),
         "link_malformed": links.get(MALFORMED, 0),
         "generic": None,  # C5: regola statica approvata (D5), fuori dalle pagine sotto la soglia di precisione
         "ok": links.get("ok", 0) + links.get("ok_tls_incomplete_chain", 0), "has_link": g("ok_has_link"),
         "tls_incomplete_chain": links.get("ok_tls_incomplete_chain", 0),  # avviso tecnico, non violazione
         "to_verify_under_5k": g("to_verify_direct_award_under_5k"),
         "not_applicable": g("not_applicable_schema_without_link"),
         "not_decidable": g("not_decidable_framework_adhesion") + g("not_decidable_non_pcp_series") +
         g("not_decidable_too_recent"),
         "measured": l0 is not None}
    tally = {lv: 0 for lv in confidence.LEVELS}
    for k, rec in PVL_RECORDS.items():
        tally[confidence.level(rec)] += p[k]
    return p, tally


# --- articolazioni: PVL ------------------------------------------------------------------------------
LEVEL0_COUNTED = ("cigs", "ok_has_link", "C1bis_no_pvl_notice", "C1_no_link", "not_applicable_schema_without_link",
                  "to_verify_direct_award_under_5k", "not_decidable_framework_adhesion",
                  "not_decidable_non_pcp_series", "not_decidable_too_recent", "excluded_cancelled")


def aggregate_level0(level0: dict, office_parent: dict[str, str]) -> dict:
    """Righe PVL L0 per ente con i CIG delle articolazioni sommati all'ente; le articolazioni escono."""
    out = dict(level0)
    for office, parent in sorted(office_parent.items()):
        row = level0.get(office)
        if not row:
            continue
        base = dict(out.get(parent) or {"entity_id": parent})
        for k in LEVEL0_COUNTED:
            base[k] = str(int(base.get(k) or 0) + int(row.get(k) or 0))
        out[parent] = base
    for office in office_parent:
        out.pop(office, None)
    return out


def aggregate_links(link_counts: dict, office_parent: dict[str, str]) -> dict:
    """Stati dei link PVL per ente con quelli delle articolazioni sommati all'ente."""
    out = {k: Counter(v) for k, v in link_counts.items() if k not in office_parent}
    for office, parent in office_parent.items():
        if office in link_counts:
            out.setdefault(parent, Counter()).update(link_counts[office])
    return out


def office_breakdown(office_parent: dict[str, str], links: dict, level0: dict, link_counts: dict,
                     maps: dict) -> dict[str, list[dict]]:
    """{CF ente: [articolazioni con dati]}: CIG e violazioni PVL di ciascuna, sezioni AT trovate (scheda dell'ente)."""
    out: dict[str, list[dict]] = defaultdict(list)
    for office, parent in office_parent.items():
        row, doc = level0.get(office), maps.get(office)
        if not row and not doc:
            continue
        p, _ = pvl_block(row, link_counts.get(office, Counter()))
        lk = links[office]
        out[parent].append({
            "entity_id": office, "name": ((row or {}).get("entity_name") or lk.office_name or office).strip(),
            "match": lk.match, "cigs": p["cigs"], "c1bis_missing": p["c1bis_missing"], "c1_missing": p["c1_missing"],
            "unreachable": p["unreachable"], "unreachable_candidate": p["unreachable_candidate"],
            "at_sections": sum(1 for r in (doc or {}).get("resources", []) if r.get("kind") == "at_section")})
    for v in out.values():
        v.sort(key=lambda o: (-o["cigs"], o["name"], o["entity_id"]))
    return out


def autonomous_breakdown(autonomous: dict, level0: dict, maps: dict, inside: set[str],
                         members: dict | None = None) -> dict[str, list[dict]]:
    """{CF ente: [enti autonomi collegati]}: mostrati nella scheda dell'ente, mai sommati (decisione 1/12). I CIG
    di un corpo o di una forza armata comprendono quelli delle sue articolazioni (`members`, 0.3)."""
    out: dict[str, list[dict]] = {}
    members = members or {}
    for parent, lks in autonomous.items():
        rows = []
        for lk in lks:
            row, doc = level0.get(lk.office_cf), maps.get(lk.office_cf)
            mem = members.get(lk.office_cf, [])
            if not row and not doc and not any(m in level0 for m in mem):
                continue
            secs = [r for c in [lk.office_cf] + mem for r in (maps.get(c) or {}).get("resources", [])
                    if r.get("kind") == "at_section" and r.get("accessibility") == "ok_reachable"
                    and rules.rule_of(r) is None]
            rows.append({"entity_id": lk.office_cf,
                         "name": ((row or {}).get("entity_name") or lk.office_name or lk.office_cf).strip(),
                         "group": lk.group, "basis": lk.basis,
                         "cigs": sum(int((level0.get(c) or {}).get("cigs") or 0) for c in [lk.office_cf] + mem),
                         "members": len(mem),
                         "in_perimeter": lk.office_cf in inside, "at_url": secs[0]["url"] if secs else ""})
        if rows:
            out[parent] = sorted(rows, key=lambda o: (o["group"], -o["cigs"], o["name"]))
    return out


def load_legacy_sites(path: Path) -> dict[str, dict]:
    """CF -> riga del lato IPA di tools/legacy_govit.py (solo siti scaduti)."""
    if not path or not Path(path).exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return {r["cf"]: r for r in csv.DictReader(f) if r["status"] in ("replaced", "not_found")}


def load_link_types(path: Path) -> dict[tuple[str, str], str]:
    """{(CF, CIG): tipo di violazione} dei link ai documenti di gara scritti male (tools/legacy_govit.py pvl).
    Per un CIG con più tipi vale il primo di LINK_TYPES."""
    out: dict[tuple[str, str], str] = {}
    if not path or not Path(path).exists():
        return out
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            vt = r.get("violation_type") or r.get("defect")
            if r["field"] == "documenti_di_gara_link" and vt in LINK_TYPES:
                k = (r["cf"], r["cig"])
                if k not in out or LINK_TYPES.index(vt) < LINK_TYPES.index(out[k]):
                    out[k] = vt
    return out


ALT_SOURCE_LABEL = {"mail_domain": "dominio delle email dell'ente in IndicePA",
                    "known_at_host": "sezione AT già nota", "l190_host": "relazione L.190 ad ANAC",
                    "ipa_stem": "nome del sito IndicePA corretto",
                    "llm_site": "sito proposto da un assistente AI e verificato dall'imbuto (llm-site-0.1)"}


def load_site_fixes(db: Path) -> dict[str, dict]:
    """T-002 (at-entry-0.1): CF -> sito alternativo da cui l'imbuto ha trovato la sezione (il primo, per run più
    recente). È un dato: il sito scritto in IndicePA è sbagliato, assente o superato."""
    if not db or not Path(db).exists():
        return {}
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        rows = c.execute("SELECT entity_id, candidate, source, at_url, run, ts FROM alt_entries "
                         "WHERE outcome IN ('found_from_home', 'found_not_linked') ORDER BY ts").fetchall()
        c.close()
    except sqlite3.Error:
        return {}
    out: dict[str, dict] = {}
    for cf, cand, src, at_url, run, ts in rows:
        out[cf] = {"site": cand, "source": src, "at_url": at_url, "run": run, "ts": ts}
    return out


def apply_site_fixes(run: dict, fixes: dict[str, dict], ipa_sites: dict[str, str]) -> int:
    """Nota «sito IndicePA errato» sulla scheda dell'ente (registro, non violazione) e campo `ipa_site_fix`."""
    n = 0
    for x in run["entities"]:
        f = fixes.get(x["entity_id"])
        if not f:
            continue
        x["ipa_site_fix"] = {"ipa_site": ipa_sites.get(x["entity_id"], ""), **f}
        if not x.get("site_note"):
            old = ipa_sites.get(x["entity_id"]) or "nessun sito"
            x["site_note"] = (f"sito in IndicePA errato, assente o superato ({old}): la sezione si trova partendo da "
                              f"{f['site']} (ricavato da: {ALT_SOURCE_LABEL.get(f['source'], f['source'])})")
        n += 1
    return n


AUTONOMOUS_CATEGORY = "Enti autonomi non presenti in IndicePA"
CASES_NAME = "cases.csv.gz"  # accanto a run.json


def source_host(source: str) -> str:
    """Host della prova dell'autonomia (`at_map: URL`, `manual_check …: URL`): il «sito» dell'ente autonomo."""
    import re
    m = re.search(r"https?://([^/\s;]+)", source or "")
    return m.group(1).lower() if m else ""


def sfe_istat(path: Path, cfs: set[str]) -> dict[str, str]:
    """CF -> comune ISTAT della prima UO SFE con quel CF (per la regione degli enti autonomi)."""
    out: dict[str, str] = {}
    if not path or not Path(path).exists():
        return out
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            cf = (r.get("Codice_fiscale_sfe") or "").strip()
            if cf in cfs and cf not in out:
                out[cf] = r.get("Codice_comune_ISTAT") or ""
    return out


def autonomous_perimeter(links: dict, inside: set[str], istat: dict[str, str]) -> list[dict]:
    """Righe di perimetro per gli enti autonomi non in IPA (decisione 1/12): entrano nel Monitor."""
    members = ipa_offices.members_of(links)
    rows = []
    for cf, lk in sorted(links.items()):
        if lk.autonomy != ipa_offices.AUTONOMY_AUTONOMOUS or cf in inside:
            continue
        rows.append({"cf": cf, "name": lk.office_name, "perimeter": "in", "cls": "autonomous_not_in_ipa",
                     "ipa_site": source_host(lk.source), "istat": istat.get(cf, ""),
                     "autonomous": {"not_in_ipa": True, "linked_to": lk.parent_name, "linked_cf": lk.parent_cf,
                                    "group": lk.group, "basis": lk.basis, "source": lk.source,
                                    "units": len(members.get(cf, []))}})
    return rows


EXPAND_CATEGORY = "Enti fuori IndicePA (indicepa-expand)"


def expand_perimeter(path: Path, inside: set[str]) -> list[dict]:
    """Righe di perimetro per gli enti fuori IndicePA che indicepa-expand ritiene tenuti alla trasparenza
    (`included=true`: controllo pubblico MEF, categoria PA, ente pubblico economico). Decisione di Fabio del
    7/12/2026: entrano nel Monitor come gruppo a parte, con il motivo dell'inclusione."""
    if not path or not Path(path).exists():
        return []
    rows = []
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("included") != "true" or r["cf"] in inside:
                continue
            rows.append({"cf": r["cf"], "name": r["name"], "perimeter": "in", "cls": "expand_not_in_ipa",
                         "ipa_site": r.get("website", ""), "region_name": r.get("region", ""),
                         "expand": {"reason": r.get("reason", ""), "basis": r.get("transparency_basis", ""),
                                    "category_source": r.get("category_source", ""),
                                    "confidence": r.get("confidence", ""), "website": r.get("website", ""),
                                    "website_confidence": r.get("website_confidence", "")}})
    return rows


def autonomy_info(rows: list[dict], links: dict) -> dict:
    """Dati del riquadro esplicativo (overlay) sugli enti autonomi non in IPA."""
    by_group = Counter(r["autonomous"]["group"] or r["autonomous"]["linked_to"] for r in rows)
    return {"entities": len(rows), "units": sum(r["autonomous"]["units"] for r in rows),
            "groups": dict(by_group.most_common(12)),
            "sfe_units": sum(1 for lk in links.values() if lk.autonomy == ipa_offices.AUTONOMY_OFFICE
                             and lk.match == ipa_offices.MATCH_SFE),
            "override_units": sum(1 for lk in links.values() if lk.autonomy == ipa_offices.AUTONOMY_OFFICE
                                  and lk.match == ipa_offices.MATCH_OVERRIDE)}


# --- run --------------------------------------------------------------------------------------------

def load_perimeter(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["perimeter"] == "in"]


def load_ipa(path: Path) -> dict[str, dict]:
    with open(path, encoding="utf-8") as f:
        return {r["Codice_fiscale_ente"]: r for r in csv.DictReader(f)}


def category_labels(beta: Path, ipa: dict) -> dict[str, str]:
    """Codice_Categoria IPA -> nome della categoria, dal censimento beta (che ha scaricato le categorie IPA)."""
    import gzip
    out: dict[str, Counter] = defaultdict(Counter)
    if not beta.exists():
        return {}
    with gzip.open(beta, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            code = (ipa.get(r["cf"]) or {}).get("Codice_Categoria")
            if code and r.get("categoria"):
                out[code][r["categoria"]] += 1
    return {k: c.most_common(1)[0][0] for k, c in out.items()}


SARDINIA_2023 = range(112, 120)  # province sarde del riordino 2023-2025, assenti da registry/sources_it._REG


def region_of(istat: str) -> str:
    try:
        from visibilita_pa.registry.sources_it import regione_da_istat
    except Exception:  # noqa: BLE001 - modulo con dipendenze di rete: senza, la regione resta ignota
        return ""
    r = regione_da_istat(istat)
    if not r and (istat or "").strip().isdigit() and int(istat.strip().zfill(6)[-6:-3]) in SARDINIA_2023:
        return "Sardegna"
    return r


def load_maps(path: Path) -> tuple[dict, dict]:
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    maps = {eid: json.loads(d) for eid, d in c.execute("SELECT entity_id, data FROM maps")}
    r = c.execute("SELECT min(ts), max(ts) FROM maps").fetchone()
    c.close()
    return maps, {"first_ts": r[0] or "", "last_ts": r[1] or ""}


def _read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


AT_CLASSES = [  # (status, classe, norma); come si misura: dashboards/build.py HOW_MEASURED
    ("at_not_indexable", "sezione AT non indicizzabile (robots/noindex)", "art. 9 c.1 d.lgs. 33/2013"),
    ("at_browser_only", "sezione AT respinta ai client automatici (WAF/challenge)", "art. 9 c.1 d.lgs. 33/2013"),
    ("at_datacenter_blocked", "sezione AT bloccata solo ai client dei datacenter (controprova residenziale)",
     "art. 9 c.1 d.lgs. 33/2013"),    ("at_unstructured", "pagina «Amministrazione trasparente» senza la struttura obbligatoria delle sotto-sezioni",
     "art. 9 c.1 e all. A d.lgs. 33/2013"),
    ("at_tls_invalid", "sezione AT presente ma servita con un certificato TLS non valido (avviso del browser)",
     "art. 9 c.1 d.lgs. 33/2013; Raccomandazioni AgID sul TLS"),
]
AT_MISSING = "at_missing"  # sezione irraggiungibile, assente o introvabile: non misurata
PVL_CLASSES = [  # (chiave pvl, classe, norma)
    ("c1bis_candidate", "avviso PVL assente, non conformità candidata (C1-bis, proposto)", "del. ANAC 529/2025"),
    ("c1_candidate", "link PVL mancante, non conformità candidata (C1, proposto)", "art. 88 c.1; del. 263 art. 6.2"),
    ("unreachable", "link PVL irraggiungibile, confermato su 3 giorni e da casa (C2/C3)", "art. 27 c.3; art. 85 c.4"),
    ("unreachable_candidate", "link PVL KO dal server, controprova da casa in corso (C2/C3, candidato)",
     "art. 27 c.3; art. 85 c.4"),
    ("generic", "link PVL generico, non all'atto (C5)", "del. 529/2025"),
    ("link_internal_host", "link PVL a un host interno o di collaudo", "art. 85 c.4; art. 27 c.3"),
    ("link_host_typo", "link PVL con l'indirizzo scritto male (refuso dell'host)", "art. 85 c.4; art. 27 c.3"),
    ("link_legacy_govit", "link PVL a un dominio .gov.it scaduto", "art. 85 c.4; art. 27 c.3"),
    ("link_malformed", "link PVL scritto male (schema, host o indirizzi incollati)", "art. 85 c.4; art. 27 c.3"),
]
# codice stabile del tipo di violazione (notifiche, esposti, export)
VIOLATION_TYPE = {"link_internal_host": "invalid_link_internal_host", "link_host_typo": "invalid_link_host_typo",
                  "link_legacy_govit": "invalid_link_legacy_govit", "link_malformed": MALFORMED,
                  "c1bis_candidate": "pvl_notice_missing", "c1_candidate": "pvl_link_missing",
                  "unreachable": "link_unreachable", "unreachable_candidate": "link_unreachable"}


def change_rows(at: dict, cf: str, name: str) -> list[dict]:
    """Cambiamenti di un ente (record di rimisura con stato prima/dopo diverso), con codici inglesi.
    Stati: quelli di map.section_status (anche `at_not_live`, sezione che non risponde più come sezione viva)."""
    out = []
    # regola della risorsa (già calcolata in at_entity con i titoli registrati); altrimenti solo dall'URL
    rule_at = {r.get("url", ""): r.get("rule", "") for r in at.get("resources") or []}
    for rec in at.get("changes") or []:
        b, a = rec.get("before") or {}, rec.get("after") or {}
        if not a:
            continue  # rimisura non ancora fatta
        bst = b.get("status") or (change_state(b) or ("",))[0]
        ast = a.get("status") or (change_state(a) or ("",))[0]
        if (bst, b.get("outcome"), b.get("robots_sha256")) == (ast, a.get("outcome"), a.get("robots_sha256")):
            continue
        date = (rec.get("detected") or a.get("measured_on") or "")[:10]
        out.append({"month": date[:7], "date": date, "entity_id": cf, "name": name,
                    "host": rec.get("host", ""), "url": rec.get("url", ""),
                    "rule": rule_at.get(rec.get("url", "")) or rules.resource_rule(rec.get("url", "")) or "",
                    "before_status": bst, "after_status": ast,
                    "before_outcome": b.get("outcome", ""), "after_outcome": a.get("outcome", ""),
                    "before_measured_on": (b.get("measured_on") or "")[:10],
                    "after_measured_on": (a.get("measured_on") or "")[:10],
                    "robots_before": b.get("robots_sha256", ""), "robots_after": a.get("robots_sha256", ""),
                    "robots_last_modified": rec.get("robots_last_modified", ""), "cause": rec.get("cause", ""),
                    "label": rec.get("label", ""), "direction": change_direction(bst, ast)})
    return out


def build_run(paths: dict, perimeter: list[dict], ipa: dict, cat_labels: dict, maps: dict,
              level0: dict, link_counts: dict, link_hosts: dict, meta: dict,
              changes: dict | None = None, offices: dict | None = None, linked: dict | None = None,
              legacy_sites: dict | None = None, discovery: dict | None = None,
              exemptions: dict | None = None, recheck: dict | None = None) -> dict:
    """offices: {CF ente: [articolazioni]} (office_breakdown); maps, level0, link_counts, changes ed exemptions
    (load_exemptions) arrivano già aggregati all'ente."""
    ents, all_changes = [], []
    exemptions = exemptions or {}
    changes, offices, linked = changes or {}, offices or {}, linked or {}
    legacy_sites, discovery = legacy_sites or {}, discovery or {}
    for row in perimeter:
        cf = row["cf"]
        rec = ipa.get(cf) or {}
        old = legacy_sites.get(cf)
        site = (old or {}).get("successor") or ("" if old else row.get("ipa_site") or rec.get("Sito_istituzionale", ""))
        at = at_entity(maps.get(cf), site, changes.get(cf), (recheck or {}).get(cf))
        p, ptally = pvl_block(level0.get(cf), link_counts.get(cf, Counter()), exemptions.get(cf))
        has_page = at["status"] != AT_NOT_MEASURED or p["cigs"] > 0
        cat = rec.get("Codice_Categoria", "")
        name = row.get("name") or rec.get("Denominazione_ente", "") or cf
        auto = row.get("autonomous")
        ch = change_rows(at, cf, name)
        all_changes += ch
        history = []
        if ch and at["original_status"] != at["status"]:
            # stato dell'ente alla misura di novembre, prima della rimisura
            history.append({"month": min(c["before_measured_on"] or c["date"] for c in ch),
                            "at_status": at["original_status"], "pvl_violations": None})
        ents.append({
            "entity_id": cf, "name": name,
            "category": AUTONOMOUS_CATEGORY if auto else EXPAND_CATEGORY if row.get("expand") else
            (cat_labels.get(cat) or (f"categoria IPA {cat}" if cat else "categoria ignota")),
            "region": (region_of(rec.get("Codice_comune_ISTAT", "") or row.get("istat", "")) or row.get("region_name")
                       or "regione ignota"),
            "autonomous": auto, "expand": row.get("expand"),
            "platform": at["platform"], "page": has_page,
            "confidence": {"at": confidence.level(at["signals"]), "at_signals": at["signals"], "pvl": ptally},
            "at": {"outcome": at["outcome"], "status": at["status"], "resources": at["resources"],
                   "verdict": at["verdict"], "measured_on": at["measured_on"], "changes": ch,
                   "search": "non misurata", "paths_agree": "non misurate",
                   **({"discovery": {k: discovery[cf].get(k) for k in DISCOVERY_KEYS}} if cf in discovery else {})},
            "pvl": p, "history": history, "notices": [], "offices": offices.get(cf, []),
            "site_note": (old or {}).get("note", ""),
            "linked_autonomous": linked.get(cf, [])})
    # piattaforme = hoster delle sezioni AT misurate
    plats: dict[str, dict] = {}
    for x in ents:
        if x["at"]["status"] == AT_NOT_MEASURED:
            continue
        d = plats.setdefault(x["platform"], {"entities": 0, "blocked": 0})
        d["entities"] += 1
        d["blocked"] += x["at"]["status"] != "at_compliant"
    small = {k for k, v in plats.items() if v["entities"] < 10 and k != "own_site"}
    if small:
        agg = {"entities": sum(plats[k]["entities"] for k in small), "blocked": sum(plats[k]["blocked"] for k in small)}
        for k in small:
            del plats[k]
        plats["other_third_party"] = agg
        for x in ents:
            if x["platform"] in small:
                x["platform"] = "other_third_party"
    for k, v in plats.items():
        v["fixable_note"] = ((f"una correzione del gestore sistemerebbe {v['blocked']} enti in un colpo solo"
                              if v["blocked"] > 1 else "una correzione del gestore sistemerebbe 1 ente")
                             if k not in ("own_site", "other_third_party") and v["blocked"] else "")
    # classi di violazione (un solo mese: la serie parte da qui)
    viol = {}
    for st, cls, norm in AT_CLASSES:
        grp = [x for x in ents if x["at"]["status"] == st]
        figs = Counter(confidence.public_figure(x["confidence"]["at"]) for x in grp)
        viol[cls] = {"code": st, "norm": norm, "product": "at", "count": len(grp), "unit": "enti", "trend": [len(grp)],
                     "confirmed": figs.get("confirmed", 0), "candidate": figs.get("candidate", 0),
                     "top": [{"entity_id": x["entity_id"], "name": x["name"], "n": x["pvl"]["cigs"]}
                             for x in sorted(grp, key=lambda x: (-x["pvl"]["cigs"], x["name"]))[:20]]}
    viol["sezione AT irraggiungibile, assente o introvabile dalla home"] = missing_class(ents)
    for key, cls, norm in PVL_CLASSES:
        if key == "generic":
            viol[cls] = {"code": key, "norm": norm, "product": "pvl", "count": None, "unit": "CIG", "trend": [],
                         "note": "regola «C5 statica» approvata (D5): fuori dalle pagine finché un campione umano "
                                 "stratificato di almeno 200 casi non dà almeno il 95% di precisione"}
            continue
        n = sum(x["pvl"][key] for x in ents)
        fig = confidence.public_figure(confidence.level(PVL_RECORDS[key]))
        viol[cls] = {"code": key, "violation_type": VIOLATION_TYPE.get(key, key), "norm": norm, "product": "pvl",
                     "count": n, "unit": "CIG", "trend": [n],
                     "confirmed": n if fig == "confirmed" else 0, "candidate": n if fig == "candidate" else 0,
                     "top": [{"entity_id": x["entity_id"], "name": x["name"], "n": x["pvl"][key]}
                             for x in sorted(ents, key=lambda x: -x["pvl"][key])[:20] if x["pvl"][key]]}
    # articoli generati dai dati
    ko_hosts = sorted(((h, c.get("ko_confirmed", 0)) for h, c in link_hosts.items()), key=lambda t: -t[1])
    dc_hosts = sorted(((h, c.get("datacenter_blocked", 0)) for h, c in link_hosts.items()), key=lambda t: -t[1])
    arts = []
    if ko_hosts and ko_hosts[0][1]:
        arts.append({"slug": "hoster-pvl-irraggiungibili",
                     "title": "Gli host PVL con più CIG dal link irraggiungibile (confermato su 3 giorni e da casa)",
                     "lead": "Host dei documenti di gara con più CIG il cui link è risultato irraggiungibile in 3 giorni "
                             "diversi dal server e anche dalla controprova da casa (campione PVL livello 1 di novembre). "
                             "Dove il gestore è uno, la correzione è una.",
                     "data": [{"host": h, "cigs_unreachable": n} for h, n in ko_hosts[:15] if n]})
    if dc_hosts and dc_hosts[0][1]:
        arts.append({"slug": "hoster-pvl-datacenter",
                     "title": "Gli host PVL che bloccano solo i datacenter",
                     "lead": "Link raggiungibili da una connessione domestica ma respinti ai client dei datacenter "
                             "(controprova residenziale in corso): il cittadino li apre, motori e IA no.",
                     "data": [{"host": h, "cigs_datacenter_blocked": n} for h, n in dc_hosts[:15] if n]})
    at_bad = sorted(((k, v["blocked"]) for k, v in plats.items() if k not in ("own_site", "other_third_party")),
                    key=lambda t: -t[1])
    if at_bad and at_bad[0][1]:
        arts.append({"slug": "hoster-at-sbloccabili", "title": "Gli hoster AT che possono riaccendere più enti",
                     "lead": "Hoster delle sezioni «Amministrazione trasparente» con più enti non indicizzabili o "
                             "respinti ai client automatici (mappa AT di novembre, sezioni trovate dai link PVL).",
                     "data": [{"host": k, "entities_blocked": n} for k, n in at_bad[:15] if n]})
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    method_version, problems = versions.run_method_version(meta.get("input_versions") or [], as_of=generated[:10])
    month = meta.get("month") or generated[:7]
    return {"run_id": f"{month}-review", "dummy": False, "review": True, "css_file": True,
            "entity_index": "by_region", "rup": False,
            "method_version": method_version, "method_version_problems": problems,
            "confidence_version": confidence.VERSION,
            "generated": generated,
            "headline": headline(ents), "c1_info": c1_info(ents, exemptions),
            "entities": ents, "platforms": plats, "violations": viol,
            "changes": sorted(all_changes, key=lambda c: (c["date"], c["name"])), "articles": arts,
            "at_discovery": discovery_block(discovery, ents),
            "months": [month], "sources": meta["sources"], "notes": meta.get("notes", [])}


def missing_class(ents: list[dict]) -> dict:
    """R5: sezione AT non trovata dalla home (D7). Enti che l'imbuto di scoperta non ha trovato a nessun gradino e
    senza una sezione nota da altre vie (link PVL, aggiunte): candidati; diventano violazione confermata solo dopo
    l'imbuto di conferma sui negativi (ricontrollo JS di menu e link, screenshot e testo visibile; D7)."""
    grp = [x for x in ents if (x["at"].get("discovery") or {}).get("outcome") == "not_found_from_home"
           and x["at"]["status"] == "at_not_measured"]
    pending = sum(1 for x in grp if x["at"]["discovery"].get("l5_pending"))
    note = ("candidati: sezione non trovata dalla home a nessun gradino dell'imbuto e da nessun'altra via; diventa "
            "violazione solo dopo l'imbuto di conferma sui negativi (D7)")
    if pending:
        note += (f"; {fmt(pending)} enti aspettano" if pending > 1 else "; 1 ente aspetta") + " ancora il gradino L5 da casa"
    return {"code": AT_MISSING, "norm": "artt. 6-9 d.lgs. 33/2013", "product": "at", "count": len(grp), "unit": "enti",
            "trend": [len(grp)], "confirmed": 0, "candidate": len(grp), "note": note,
            "top": [{"entity_id": x["entity_id"], "name": x["name"], "n": x["pvl"]["cigs"]}
                    for x in sorted(grp, key=lambda x: (-x["pvl"]["cigs"], x["name"]))[:20]]}


def headline(ents: list[dict]) -> dict:
    """Doppia statistica dei numeri di testa (confidence-0.2): «confermato» e «non conformità candidata», mai
    sommate. AT: enti con sezione non in regola per livello dell'ente; PVL: CIG con violazione per livello."""
    at = Counter(confidence.public_figure(x["confidence"]["at"]) for x in ents
                 if x["at"]["status"] in AT_RANK and x["at"]["status"] != "at_compliant")
    pvl = confidence.split({lv: sum(x["confidence"]["pvl"].get(lv, 0) for x in ents) for lv in confidence.LEVELS})
    return {"at": {"confirmed": at.get("confirmed", 0), "candidate": at.get("candidate", 0),
                   "not_decidable": at.get("", 0), "unit": "enti"},
            "pvl": {**pvl, "unit": "CIG"}}


def c1_info(ents: list[dict], exemptions: dict | None) -> dict:
    """Riga informativa di C1-bis e C1 (D2): stati dello stato per CIG che non sono violazioni."""
    if exemptions is None:
        return {"available": False}
    return {"available": True,
            "raw": sum(x["pvl"]["c1bis_missing"] + x["pvl"]["c1_missing"] for x in ents),
            "candidate": sum(x["pvl"]["c1bis_candidate"] + x["pvl"]["c1_candidate"] for x in ents),
            **{s: sum(x["pvl"][f"c1_{s}"] for x in ents) for s in C1_INFO}}


def perimeter_funnel(paths: dict, ents: list[dict]) -> dict | None:
    """Da dove vengono gli enti del Monitor (pagina Enti, richiesta di Fabio del 9/12/2026): IndicePA, registro ANAC
    delle stazioni appaltanti, imbuto di indicepa-expand per chi non è in IndicePA, tipologie IndicePA degli enti
    misurati. Solo conteggi letti dagli ingressi; None se manca un ingresso (prove di invarianza)."""
    per = _read_json(paths["perimeter_summary"])
    exp_manifest = Path(paths["expand_extension"]).with_name("manifest.json")
    dump = Path(per.get("ipa_dump") or "")
    if not per or not exp_manifest.exists() or not dump.is_file():
        return None
    exp = json.loads(exp_manifest.read_text(encoding="utf-8"))
    ipa_ids = {x["entity_id"] for x in ents if not x.get("expand") and not x.get("autonomous")}
    types, liq = Counter(), 0
    with open(dump, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("Codice_fiscale_ente") in ipa_ids:
                types[r.get("Tipologia") or "non indicata"] += 1
                liq += r.get("Ente_in_liquidazione") == "S"
    included = set()
    with open(paths["expand_extension"], encoding="utf-8", newline="") as f:
        included = {r["cf"] for r in csv.DictReader(f) if r.get("included") == "true"}
    c = per.get("counts", {})
    sm = exp.get("summary", {})
    return {"ipa": {"date": per.get("generated", "")[:10], "entities": per.get("ipa_entities"),
                    "in_perimeter": per.get("perimeter_in"), "without_site": c.get("ipa_site_missing", 0),
                    "in_liquidation": liq, "by_type": dict(types.most_common())},
            "anac": {"cfs": per.get("input_entities"), "in_ipa": per.get("perimeter_in"),
                     "not_in_ipa": c.get("not_in_ipa_known", 0) + c.get("not_in_ipa_new", 0)},
            "expand": {"run_id": exp.get("run_id", ""), "method": exp.get("method_version", ""),
                       "organisations": sm.get("organisations"), "included": sm.get("included"),
                       "included_by_reason": sm.get("included_by_reason", {}),
                       "not_included_by_reason": sm.get("not_included_by_reason", {})},
            "monitor": {"entities": len(ents), "ipa": len(ipa_ids), "expand": sum(1 for x in ents if x.get("expand")),
                        "autonomous": sum(1 for x in ents if x.get("autonomous")),
                        "autonomous_from_expand": sum(1 for x in ents if x.get("autonomous")
                                                      and x["entity_id"] in included)}}


def sources_meta(paths: dict, maps_meta: dict, res_meta: dict, coverage: Counter) -> dict:
    per = _read_json(paths["perimeter_summary"])
    l0 = _read_json(paths["level0_summary"])
    l1 = _read_json(paths["level1_summary"])
    rel = lambda p: str(p).replace(str(ROOT) + "/", "")  # noqa: E731
    src = [
        {"name": "Perimetro (riconciliazione IndicePA)", "run_id": "ipa-reconcile-2026-11-11",
         "date": per.get("generated", "")[:10], "path": rel(paths["perimeter"]),
         "detail": f"{per.get('perimeter_in', '')} enti nel perimetro; dump IPA sha256 {per.get('ipa_dump_sha256', '')[:12]}…"},
        {"name": "Mappa AT (sezioni dai link PVL)", "run_id": "cross-pvl-2026-11", "method": "at-map-0.2",
         "date": f"{maps_meta['first_ts'][:10]} → {maps_meta['last_ts'][:10]}", "path": rel(paths["at_map"]),
         "detail": "un passaggio dal server; giro AT completo (R4.5) non ancora fatto"},
        {"name": "PVL livello 0 (avvisi e link nel mirror ANAC)", "run_id": "pvl-level0", "method": l0.get("method_version", ""),
         "date": l0.get("generated", "")[:10], "path": rel(paths["level0_entities"]),
         "detail": f"mirror aggiornato al {l0.get('mirror_snapshot_max_published', '')}"},
        {"name": "PVL livello 1 (raggiungibilità dei link)", "run_id": l1.get("run", ""), "method": l1.get("method_version", ""),
         "date": l1.get("generated", "")[:10], "path": rel(paths["level1"]),
         "detail": f"{l1.get('urls', '')} URL campionati; KO solo se confermato su 3 giorni"},
        {"name": "Controprova residenziale", "run_id": countercheck_run_id(paths["residential"], res_meta), "method": res_meta.get("method", ""),
         "date": f"{res_meta.get('first_ts', '')[:10]} → {res_meta.get('last_ts', '')[:10]}", "path": rel(paths["residential"]),
         "detail": (f"finita: {res_meta.get('rows', 0)} verdetti"
                    if Path(paths["residential"]).with_suffix(".finished").exists() else
                    f"IN CORSO: {res_meta.get('rows', 0)} verdetti")
                   + f"; {coverage.get('pending', 0)} URL KO ancora in coda"},
    ]
    # mese del giro (R6): quello del livello 1 PVL (`2026-12-pvl` → 2026-12), altrimenti quello della generazione
    month = (l1.get("run") or "")[:7]
    if not re.fullmatch(r"\d{4}-\d\d", month):
        month = (l1.get("generated") or datetime.now(timezone.utc).isoformat())[:7]
    return {"sources": src, "month": month}


FOIA_STATUS = "experimental"  # una sola etichetta per statistiche e violazioni (R7): esiti candidati, non validati


def foia_block(manifests: list) -> dict | None:
    """Esiti dell'accesso civico sommati sui giri (ogni ente sta in un solo giro), con giro, data e stato."""
    runs, tot = [], Counter()
    for p in manifests or []:
        try:
            m = json.loads(Path(p).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        tot.update(m.get("obligation_outcomes") or {})
        runs.append({"run_id": m.get("run_id", ""), "created": m.get("created", ""), "schema": m.get("schema", ""),
                     "entities": m.get("entities"), "violation_validated": bool(m.get("violation_validated"))})
    if not runs:
        return None
    return {"status": FOIA_STATUS, "violation_validated": all(r["violation_validated"] for r in runs),
            "runs": runs, "outcomes": dict(tot)}


def countercheck_run_id(path: Path, res_meta: dict) -> str:
    """Nome del giro della controprova: dal file (`countercheck-AAAA-MM.sqlite`), altrimenti dal mese del primo
    verdetto."""
    stem = Path(path).stem
    return stem if stem.startswith("countercheck-") else f"countercheck-{(res_meta.get('first_ts') or '')[:7]}"


def input_versions(meta: dict, paths: dict) -> list[str]:
    """Versioni di metodo dichiarate dagli ingressi del run (invariance-0.2): fonti misurate, riepilogo dei link
    scritti male (legacy-govit) e stato per CIG delle esenzioni. La riclassificazione pvl-L1-0.4 del livello 1 non
    è una misura: la sua versione sta nelle fonti (`detail`), non nel method_version (il livello 1 resta pvl-L1-0.2)."""
    out = [s["method"] for s in meta["sources"] if s.get("method")]
    for key, field in (("pvl_link_defects", "method"), ("exemptions", "method_version")):
        p = paths.get(key)
        side = Path(p).with_suffix(".json") if p and key == "pvl_link_defects" else \
            Path(p).with_name("summary.json") if p else None
        if p and Path(p).exists() and side and side.exists():
            v = _read_json(side).get(field)
            if v:
                out.append(v)
    return [v for v in out if v and "," not in v]


def fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def office_note(offices: dict, linked: dict | None = None) -> str:
    """Riga sotto i riquadri: quante articolazioni con CF proprio sono contate nell'ente di appartenenza."""
    with_data = [o for v in offices.values() for o in v]
    if not with_data:
        return ""
    cigs = sum(o["cigs"] for o in with_data)
    return (f"Articolazioni: {fmt(len(with_data))} codici fiscali di uffici di enti IPA (reparti, comandi, questure, "
            f"prefetture, uffici giudiziari…) sono contati nell'ente di appartenenza ({fmt(len(offices))} enti, "
            f"{fmt(cigs)} CIG), non come enti a sé; il dettaglio è nella scheda dell'ente. Fonte: dataset SFE di "
            f"IndicePA ed eccezioni riviste a mano (pagina Metodo)." +
            (f" {fmt(sum(len(v) for v in (linked or {}).values()))} uffici con sito e sezione AT propri o autonomi "
             f"per legge (musei autonomi, Guardia costiera, Vigili del fuoco…) restano enti a sé e sono solo "
             f"collegati all'ente." if linked else ""))


def legacy_note(ents: list[dict]) -> str:
    """Riga sotto i riquadri sui domini .gov.it scaduti (siti IPA e link PVL)."""
    rep = sum(1 for x in ents if x.get("site_note", "").startswith("sito dichiarato in IPA scaduto, sostituito"))
    nf = sum(1 for x in ents if x.get("site_note", "").endswith("sito non trovato"))
    lg_, ty_, it_, mf_ = (sum(x["pvl"].get(k, 0) for x in ents)
                          for k in ("link_legacy_govit", "link_host_typo", "link_internal_host", "link_malformed"))
    if not (rep or nf or lg_ or ty_ or it_ or mf_):
        return ""
    return (f"Domini .gov.it scaduti: {fmt(rep + nf)} enti dichiarano in IPA un sito .gov.it che non esiste più "
            f"({fmt(rep)} con il sito nuovo trovato e confermato, {fmt(nf)} senza: «sito non trovato», mai una "
            f"violazione). Link PVL scritti male (violazioni con tipo proprio): {fmt(ty_)} CIG con un refuso "
            f"dell'host, {fmt(lg_)} verso un dominio .gov.it scaduto, {fmt(it_)} verso un host interno o di "
            f"collaudo, {fmt(mf_)} con un link che il browser non può aprire così come è scritto.")


def perimeter_note(ents: list[dict], level0_summary: dict) -> str:
    """Riga sotto i riquadri: i C1-bis/C1 del Monitor sono quelli del perimetro IPA, la pagina pubblica delle
    esenzioni conta tutta ANAC (revisione R1.4 §3)."""
    tot = level0_summary.get("totals") or {}
    if not tot.get("C1bis_no_pvl_notice"):
        return ""
    c1bis, c1 = (sum(x["pvl"][k] for x in ents) for k in ("c1bis_missing", "c1_missing"))
    a_c1bis, a_c1 = int(tot["C1bis_no_pvl_notice"]), int(tot.get("C1_no_link") or 0)
    diff = a_c1bis + a_c1 - c1bis - c1
    who = ("enti IPA, enti autonomi non presenti in IndicePA ed enti fuori IndicePA di indicepa-expand"
           if any(x.get("expand") for x in ents) else "enti IPA ed enti autonomi non presenti in IndicePA")
    return (f"Perimetro: i {fmt(c1bis)} CIG C1-bis e i {fmt(c1)} CIG C1 letti qui sono delle stazioni appaltanti "
            f"del perimetro ({who}). La pagina pubblica delle Esenzioni PVL conta tutto il mirror ANAC "
            f"({fmt(a_c1bis)} C1-bis e {fmt(a_c1)} C1): la differenza di {fmt(diff)} CIG è di stazioni appaltanti "
            f"fuori dal perimetro. Le articolazioni sono già contate nel loro ente. Fra le violazioni entrano solo le "
            f"non conformità candidate dell'analisi delle esenzioni (decisione del 2/12/2026).")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "real" / "run.json")
    for k, v in DEFAULTS.items():
        ap.add_argument("--" + k.replace("_", "-"), type=Path, default=v, dest=k,
                        **({"nargs": "*"} if isinstance(v, list) else {}))
    a = ap.parse_args(argv)
    paths = {k: getattr(a, k) for k in DEFAULTS}
    perimeter = load_perimeter(paths["perimeter"])
    inside_ipa = {r["cf"] for r in perimeter}
    office_links = ipa_offices.load_map(paths["office_map"])
    # enti autonomi non in IPA: dentro il perimetro del Monitor (decisione 1/12)
    auto_rows = autonomous_perimeter(office_links, inside_ipa, sfe_istat(paths["sfe"], set(office_links)))
    expand_rows = expand_perimeter(paths["expand_extension"], inside_ipa | {r["cf"] for r in auto_rows})
    perimeter = perimeter + auto_rows + expand_rows
    inside = inside_ipa | {r["cf"] for r in auto_rows} | {r["cf"] for r in expand_rows}
    ipa = load_ipa(paths["ipa"])
    cats = category_labels(paths["beta"], ipa)
    maps, maps_meta = load_maps(paths["at_map"])
    additions = load_additions(paths["at_additions"])
    maps = apply_additions(maps, additions)
    with open(paths["level0_entities"], encoding="utf-8") as f:
        level0 = {r["entity_id"]: r for r in csv.DictReader(f)}
    # articolazioni di enti del perimetro: si contano nell'ente di appartenenza (decisione 1/12)
    office_parent = ipa_offices.parents_in(office_links, inside)
    res = load_residential(paths["residential"])
    l1_outcomes: dict[str, str] = {}
    tls_ok_hosts = load_tls_incomplete(paths["tls_diagnosis"]) | load_tls_browser_ok(paths["tls_diagnosis"],
                                                                                   paths["tls_chrome"])
    states, hosts, coverage = load_level1(paths["level1"], res, tls_ok_hosts,
                                          l1_outcomes)
    cases: list[dict] = []
    rows = cig_links(paths["link_cig"], paths["level0_parquet"])
    link_counts, link_hosts = pvl_link_counts(rows, states, hosts, inside | set(office_parent),
                                              load_link_types(paths["pvl_link_defects"]),
                                              load_reclass(paths["level1_reclass"]), cases, l1_outcomes)
    exemptions = load_exemptions(paths["exemptions"], office_parent)
    cases += exemption_cases(paths["exemptions"])
    offices = office_breakdown(office_parent, office_links, level0, link_counts, maps)
    linked = autonomous_breakdown(ipa_offices.autonomous_by_parent(office_links, inside), level0, maps, inside,
                                  ipa_offices.members_of(office_links))
    legacy_sites = load_legacy_sites(paths["legacy_govit"])
    ipa_sites = {r["cf"]: r.get("ipa_site") or (ipa.get(r["cf"]) or {}).get("Sito_istituzionale", "")
                 for r in perimeter}
    meta = sources_meta(paths, maps_meta, res[2], coverage)
    meta["input_versions"] = input_versions(meta, paths)
    rel = lambda q: str(q).replace(str(ROOT) + "/", "")  # noqa: E731
    if exemptions is not None:
        ex_sum = _read_json(Path(paths["exemptions"]).with_name("summary.json"))
        meta["sources"].append({"name": "Stato per CIG di C1-bis e C1 (esenzioni, proposto)",
                                "run_id": Path(paths["exemptions"]).parent.name,
                                "method": ex_sum.get("method_version", ""), "date": Path(paths["exemptions"]).parent.name,
                                "path": rel(paths["exemptions"]),
                                "detail": "solo le non conformità candidate entrano nelle violazioni (D2)"})
    if Path(paths["level1_reclass"]).exists():
        rc = _read_json(Path(paths["level1_reclass"]).with_name(Path(paths["level1_reclass"]).stem + ".summary.json"))
        meta["sources"].append({"name": "Link scritti male del livello 1 (riclassificazione senza rete)",
                                "run_id": rc.get("run", ""), "date": (rc.get("generated") or "")[:10],
                                "path": rel(paths["level1_reclass"]),
                                "detail": f"regole {rc.get('method_version', '')} sull'export di novembre"})
    out_of_perimeter = len(set(maps) - inside - set(office_parent))
    if expand_rows:
        meta["notes"] = [f"{len(expand_rows)} enti fuori IndicePA che indicepa-expand ritiene tenuti alla trasparenza "
                         "(controllo pubblico, categoria PA, enti pubblici economici) sono nel perimetro come gruppo a "
                         f"parte, «{EXPAND_CATEGORY}»."]
        if out_of_perimeter:
            meta["notes"].append(f"{out_of_perimeter} enti con mappa AT fuori dal perimetro non sono inclusi.")
    else:
        meta["notes"] = [f"{out_of_perimeter} enti con mappa AT fuori dal perimetro (indicepa-expand) non sono inclusi."]
    note = office_note(offices, linked)
    if note:
        meta["notes"].insert(0, note)
        meta["sources"].append({
            "name": "Articolazioni di enti IPA (SFE di IndicePA ed eccezioni riviste)", "run_id": paths["office_map"].stem,
            "date": "2026-12-01", "path": str(paths["office_map"]).replace(str(ROOT) + "/", ""),
            "detail": f"{len(office_parent)} CF di articolazioni ricondotti a {len(set(office_parent.values()))} enti"})
    change_recs = load_changes(paths["at_changes"])
    if additions:
        meta["sources"].append({"name": "Misure AT aggiunte", "run_id": paths["at_additions"].stem,
                                "date": max((r.get("detected") or "")[:10] for r in additions),
                                "path": str(paths["at_additions"]).replace(str(ROOT) + "/", ""),
                                "detail": f"{len(additions)} sezioni da run separati: "
                                          + ", ".join(sorted({r.get('label', '') for r in additions}))})
        change_recs = change_recs + additions
    if change_recs:
        meta["sources"].append({"name": "Rimisura AT (cambiamenti)", "run_id": paths["at_changes"].stem,
                                "date": max((r.get("detected") or "")[:10] for r in change_recs),
                                "path": str(paths["at_changes"]).replace(str(ROOT) + "/", ""),
                                "detail": f"{len(change_recs)} sezioni rimisurate"})
    run = build_run(paths, perimeter, ipa, cats, merge_office_maps(maps, office_parent, ipa_sites),
                    aggregate_level0(level0, office_parent), aggregate_links(link_counts, office_parent),
                    link_hosts, meta, merge_office_changes(changes_by_entity(change_recs), office_parent), offices,
                    linked, legacy_sites, load_discovery(paths["at_discovery"]), exemptions,
                    load_recheck(paths["at_recheck"]))
    foia = foia_block(paths["foia_manifests"])
    if foia:
        run["foia"] = foia
        run["sources"].append({"name": "Accesso civico (pagina, ufficio e recapiti)",
                               "run_id": " + ".join(r["run_id"] for r in foia["runs"]),
                               "method": ", ".join(sorted({r["schema"] for r in foia["runs"]})),
                               "date": " · ".join(r["created"][:10] for r in foia["runs"]),
                               "path": "lavoro/foia/runs",
                               "detail": f"{sum(r['entities'] or 0 for r in foia['runs'])} enti; sperimentale: "
                                         "esiti candidati, nessuna violazione validata"})
    note = legacy_note(run["entities"])
    if note:
        run["notes"].append(note)
    fixed = apply_site_fixes(run, load_site_fixes(paths["alt_entries_db"]), ipa_sites)
    if fixed:
        run["notes"].append(f"Sito IndicePA errato: per {fmt(fixed)} enti il sito scritto in IndicePA è sbagliato, "
                            "assente o superato e la sezione AT si trova partendo dal sito vero, ricavato dalle email "
                            "dell'ente, da una sezione già nota o dal nome del sito corretto (T-002). È un dato utile "
                            "anche per IndicePA; non è una violazione.")
    if coverage.get("tls_incomplete_chain_freed"):
        n_cig = sum(x["pvl"].get("tls_incomplete_chain", 0) for x in run["entities"])
        run["notes"].append(
            f"Catena TLS incompleta: {fmt(coverage['tls_incomplete_chain_freed'])} URL del campione PVL livello 1 "
            f"({fmt(n_cig)} CIG) stanno su host che non inviano il certificato intermedio; browser e motori di "
            f"ricerca completano la catena (AIA) e il contenuto si legge, oppure (dall'8/12) su host che il nostro "
            f"client non verifica ma che Chrome vero apre senza avvisi: sono raggiungibili, con un avviso tecnico, "
            f"non violazioni.")
        meta_src = {"name": "Diagnosi TLS per host (catena incompleta via AIA)", "run_id": paths["tls_diagnosis"].stem,
                    "date": "2026-12-01", "path": str(paths["tls_diagnosis"]).replace(str(ROOT) + "/", ""),
                    "detail": f"{len(load_tls_incomplete(paths['tls_diagnosis']))} host con catena incompleta"}
        run["sources"].append(meta_src)
        n_chrome = len(load_tls_browser_ok(paths["tls_diagnosis"], paths["tls_chrome"]))
        if n_chrome:
            run["sources"].append({"name": "Host TLS aperti da Chrome vero (un URL per host)",
                                   "run_id": Path(paths["tls_chrome"]).stem, "date": "2026-12-08",
                                   "path": str(paths["tls_chrome"]).replace(str(ROOT) + "/", ""),
                                   "detail": f"{n_chrome} host che curl non verifica e Chrome apre (tls-aia-0.2)"})
    if auto_rows:
        run["autonomy_info"] = autonomy_info(auto_rows, office_links)
        run["autonomy_info"]["cigs"] = sum(x["pvl"]["cigs"] for x in run["entities"] if x.get("autonomous"))
    funnel = perimeter_funnel(paths, run["entities"])
    if funnel:
        run["perimeter_funnel"] = funnel
    note = perimeter_note(run["entities"], _read_json(paths["level0_summary"]))
    if note:
        run["notes"].insert(0, note)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    run["cases_file"] = CASES_NAME
    run["cases"] = write_cases(a.out.with_name(CASES_NAME), cases, office_parent, inside)
    a.out.write_text(json.dumps(run, ensure_ascii=False), encoding="utf-8")
    st = Counter(x["at"]["status"] for x in run["entities"])
    print(f"scritto {a.out}: {len(run['entities'])} enti; AT {dict(st)}; "
          f"pagine ente {sum(x['page'] for x in run['entities'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
