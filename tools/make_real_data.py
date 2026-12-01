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
- imbuto di scoperta AT dalla home (at-discovery-0.1, decisione di Fabio 1/12, docs/AT-DISCOVERY-FUNNEL.md): gli esiti
  per ente (`lavoro/at-discovery/*-outcomes.jsonl`) vanno in `at.discovery` (livello e metodo che hanno trovato la
  sezione, o «non raggiungibile dalla home» dopo tutti i livelli: un dato, non una violazione) e i conteggi per
  livello in `at_discovery`; le sezioni trovate entrano come misure aggiunte (additions) con `discovery`;
- catena TLS incompleta (decisione 1/12, decisions/tls-incomplete-chain-2026-12-01.md): un URL `tls_invalid` del
  livello 1 su un host la cui catena si completa via AIA (`lavoro/tls-diagnosis-*.csv`, tools/tls_recheck.py) e il
  cui contenuto si leggeva (`tls_content_readable`) è raggiungibile, con l'avviso tecnico `tls_incomplete_chain`:
  non è una violazione. Inferenza per host, senza rileggere gli URL;
- nessun dato personale: nessun RUP, nessun nome di persona.
Fonti aperte in sola lettura (SQLite con `mode=ro`: alcuni file sono scritti da lavori in corso).
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core import confidence  # noqa: E402
from visibilita_pa.products.at import indexability as ix  # noqa: E402
from visibilita_pa.products.at import rules  # noqa: E402
from visibilita_pa.products.pvl.dedup import INVALID, normalise, url_id  # noqa: E402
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
    "level1": L / "pvl-level1" / "2026-11-pvl" / "level1.csv",
    "level1_summary": L / "pvl-level1" / "2026-11-pvl" / "summary.json",
    "link_cig": Path("/home/mxmap.it/analisi-spesa-ict/lavoro/pvl/link_cig.csv"),
    "residential": L / "residential" / "countercheck-2026-11.sqlite",
    "at_changes": L / "at-map" / "changes-2026-12.jsonl",
    "office_map": L / "ipa" / "office-map-2026-12-01.csv",  # tools/build_office_map.py; se manca, nessuna aggregazione
    "at_additions": L / "at-map" / "additions-2026-12.jsonl",  # tools/at/additions.py; può mancare
    # domini .gov.it scaduti (tools/legacy_govit.py, decisione 1/12): lato IPA e lato PVL; possono mancare
    "legacy_govit": L / "ipa" / "legacy-govit-2026-12-01.csv",
    "sfe": L / "ipa" / "sfe-2026-12-01" / "unita-organizzative-sfe.csv",  # comune ISTAT degli enti autonomi
    "tls_diagnosis": L / "tls-diagnosis-2026-12-01.csv",  # tools/tls_recheck.py; può mancare
    "pvl_link_defects": L / "pvl-govit" / "link-defects-2026-12-01.csv",
    # imbuto di scoperta AT dalla home (products/at/discovery.py export): esiti per ente; la cartella può mancare
    "at_discovery": L / "at-discovery",
}

# --- AT: stato per ente ----------------------------------------------------------------------------
# codici inglesi; le etichette italiane stanno in dashboards/build.py (STATUS_LABEL)
AT_NOT_MEASURED = "at_not_measured"
WAF_VERDICTS = {"blocked_waf_ua", "blocked_waf_ip", "blocked_challenge", "login_required", "rate_limited"}
ROBOTS_VERDICTS = {"blocked_robots_home", "blocked_robots_section", "blocked_noindex"}
# gravità crescente: lo stato dell'ente è quello della sua sezione viva peggiore (regola di Fabio 6/11)
AT_RANK = {"at_compliant": 0, "at_not_indexable": 1, "at_datacenter_blocked": 2, "at_browser_only": 3}


def section_state(r: dict) -> tuple[str, str, dict]:
    """(status, outcome, signals) di una sezione AT viva della mappa at-map-0.2."""
    verdicts = r.get("indexability") or {}
    blocked = ix.engines_blocked(verdicts)
    res = r.get("residential") or {}
    ev = r.get("evidence") or {}
    if res.get("access_scope") == "datacenter_blocked":
        return ("at_datacenter_blocked", "datacenter_blocked",
                {"active_block": ev.get("active_block") or "blocked_waf_ip", "access_scope": "datacenter_blocked"})
    worst = next((verdicts[i] for i in blocked), "indexable")
    waf = next((verdicts[i] for i in blocked if verdicts[i] in WAF_VERDICTS), "")
    if waf:
        return "at_browser_only", waf, {"active_block": waf}
    if blocked:
        return "at_not_indexable", worst, {"outcome": "accessible"}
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
        return st, out or "datacenter_blocked", {"active_block": "blocked_waf_ip", "access_scope": "datacenter_blocked"}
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


def at_entity(doc: dict | None, ipa_site: str, changes: dict | None = None) -> dict:
    """Blocco `at` + segnali di confidenza + piattaforma di un ente, dalla sua mappa (o None se non misurato).

    changes: {url: record} della rimisura (map.py remeasure). Lo stato `after` è quello corrente (la rimisura
    aggiorna anche la mappa salvata: qui vale anche se il file arriva prima della mappa); `original_status` è lo
    stato dell'ente con gli stati `before`, cioè alla misura di novembre.
    Le risorse di un'articolazione fuori dal dominio dell'ente (`office_scope = elsewhere`, merge_office_maps)
    restano nella scheda ma non decidono lo stato."""
    changes = changes or {}
    aside = {r.get("url", "") for r in (doc or {}).get("resources", []) if r.get("office_scope") == OFFICE_ELSEWHERE}
    counts = lambda url: rules.resource_rule(url) is None and url not in aside  # noqa: E731
    if not doc:
        return {"status": AT_NOT_MEASURED, "outcome": "not_measured", "platform": "not_measured",
                "signals": {"outcome": "not_decidable", "reason": "at_map_not_run"}, "resources": [],
                "verdict": "", "measured_on": "", "original_status": AT_NOT_MEASURED, "changes": []}
    # pagine di errore e URL di motori di ricerca non sono sezioni AT: escono dalla mappa
    kept = [r for r in doc.get("resources", []) if rules.resource_rule(r.get("url", "")) not in rules.NOT_A_SECTION]
    live = [r for r in kept if r.get("kind") == "at_section" and (r.get("accessibility") or "") == "ok_reachable"]
    rows = []  # (stato corrente, risorsa, record di rimisura)
    for r in live:
        rec = changes.get(r.get("url", ""))
        rows.append((change_state((rec or {}).get("after")) or section_state(r), r, rec))
    resources = []
    for (st, out, _), r, rec in rows:
        after = (rec or {}).get("after") or {}
        resources.append({"resource_id": r.get("resource_id", ""), "kind": r.get("kind", ""),
                          "host": r.get("host", ""), "url": r.get("url", ""),
                          "relation": provider(r.get("host", ""), ipa_site),
                          "discovered_via": r.get("discovered_via", ""), "outcome": out, "status": st,
                          "rule": rules.resource_rule(r.get("url", "")) or "",
                          "engines_blocked": [] if st == "at_compliant" else
                          ix.engines_blocked(r.get("indexability") or {}),
                          "page_sha256": r.get("page_sha256", ""),
                          "robots_sha256": after.get("robots_sha256") or r.get("robots_section_sha256", ""),
                          "measured_on": (after.get("measured_on") or r.get("last_seen") or
                                          (r.get("evidence") or {}).get("ts") or "")[:10],
                          "remeasured": bool(rec or r.get("remeasured")),
                          "office_cf": r.get("office_cf", ""), "office_scope": r.get("office_scope", ""),
                          "tls_incomplete_chain": bool((r.get("evidence") or {}).get("tls_incomplete_chain")),
                          **({"discovery": {k: (r.get("discovery") or {}).get(k, "") for k in
                                            ("level", "method_version", "link_kind", "egress")}}
                             if r.get("discovery") else {})})
    # cambiamenti dell'ente: tutte le sezioni rimisurate che contano o sono albo (anche se ora non sono più vive)
    recs = [rec for url, rec in changes.items() if rules.resource_rule(url) not in rules.NOT_A_SECTION]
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
# verdetti della controprova che dicono «KO anche da casa» per l'host campionato (METODO, controprova residenziale)
HOME_PASSED = {"datacenter_blocked", "recovered"}
# esiti che la controprova residenziale prende in carico (tools/residential/countercheck.py)
RESIDENTIAL_ELIGIBLE = {"http_5xx", "connection_closed", "connect_error", "network_other", "rate_limited",
                        "network_disagreement", "dns_error", "timeout"}


def url_state(outcome: str, characteristic: str, confirmation: str, residential: str) -> str:
    """Stato di un URL PVL L1. residential: verdetto della controprova ('' se non ancora fatta)."""
    if residential == "datacenter_blocked":
        return "datacenter_blocked"
    if residential == "recovered":
        return "ok"
    conf = (confirmation or "").split(" ")[0]
    if outcome == "ok_reachable" or conf == "not_reproduced":
        return "ok"
    if characteristic in ("C2", "C3"):
        return "ko_confirmed" if conf == "confirmed" else "ko_pending"
    return "unknown"  # network_disagreement, tool_error


def load_residential(path: Path) -> tuple[dict, dict, dict]:
    """({url_id: verdict}, {host: Counter(verdict)}, meta) per le fonti PVL L1 della controprova."""
    by_url, by_host, meta = {}, defaultdict(Counter), {"rows": 0, "first_ts": "", "last_ts": "", "method": ""}
    if not path.exists():
        return by_url, by_host, meta
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    for item, host, verdict in c.execute("SELECT item_id, host, verdict FROM results "
                                         "WHERE source IN ('pvl-level1', 'pvl-level1-access')"):
        by_url[item] = verdict or ""
        by_host[host][verdict or ""] += 1
    r = c.execute("SELECT count(*), min(ts), max(ts), group_concat(DISTINCT method_version) FROM results").fetchone()
    meta = {"rows": r[0], "first_ts": r[1] or "", "last_ts": r[2] or "", "method": r[3] or ""}
    c.close()
    return by_url, by_host, meta


def load_tls_incomplete(path: Path | None) -> set[str]:
    """Host la cui catena TLS si completa via AIA (diagnosi per host, tools/tls_recheck.py)."""
    if not path or not Path(path).exists():
        return set()
    with open(path, encoding="utf-8") as f:
        return {r["host"] for r in csv.DictReader(f) if r["subtype"] == "tls_incomplete_chain"}


def load_level1(path: Path, residential: dict, tls_incomplete: set | None = None) -> tuple[dict, dict, Counter]:
    """({url_id: state}, {url_id: host}, Counter of KO-confirmed eligible URLs by residential coverage).

    Revisione R1.4 (Fabio, 1/12): un KO di rete resta `ko_confirmed` solo se la controprova lo ha visto KO anche
    da casa: l'URL stesso, oppure il campione del suo host è tutto KO da casa (se almeno un URL del campione passa,
    la controprova riprova tutti gli URL dell'host e gli altri sono ancora in coda)."""
    import duckdb
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='2GB'")
    with open(path, encoding="utf-8") as f:
        header = f.readline()
    readable_col = "coalesce(tls_content_readable, '')" if "tls_content_readable" in header else "''"
    rows = d.execute(f"""SELECT url_id, host, outcome, coalesce(characteristic, ''), coalesce(confirmation, ''),
        {readable_col} FROM read_csv('{path}', header=true, all_varchar=true)""").fetchall()
    by_url, by_host_res, _ = residential
    tls_incomplete = tls_incomplete or set()
    states, hosts, coverage = {}, {}, Counter()
    for uid, host, outcome, ch, cf, readable in rows:
        if outcome == "tls_invalid" and (host or "").lower() in tls_incomplete and readable in ("True", "true", "1"):
            # catena incompleta completata via AIA, contenuto già letto senza verifica: raggiungibile (avviso tecnico)
            states[uid], hosts[uid] = "ok_tls_incomplete_chain", host
            coverage["tls_incomplete_chain_freed"] += 1
            coverage["tls_incomplete_chain_freed_confirmed"] += cf.startswith("confirmed")
            continue
        st = url_state(outcome, ch, cf, by_url.get(uid, ""))
        if st == "ko_confirmed" and outcome in RESIDENTIAL_ELIGIBLE and uid not in by_url:
            hv = by_host_res.get(host) or {}
            if hv.get("blocked_everywhere") and not HOME_PASSED & {k for k, n in hv.items() if n}:
                coverage["host_sampled"] += 1   # campione dell'host tutto KO da casa
            else:
                st = "ko_confirmed_residential_pending"
                coverage["pending"] += 1
        states[uid], hosts[uid] = st, host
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


LINK_TYPES = ("invalid_link_internal_host", "invalid_link_host_typo", "invalid_link_legacy_govit")


def pvl_link_counts(rows, states: dict, hosts: dict, entities: set,
                    typed: dict | None = None) -> tuple[dict, dict]:
    """Per ente: {state: CIG}. Per host: {state: CIG} (articoli). Un CIG con più link prende lo stato peggiore.
    typed: {(CF, CIG): tipo} dei link scritti male (legacy-govit-0.2): il tipo prevale su ogni stato del livello 1."""
    typed = typed or {}
    order = {s: i for i, s in enumerate(LINK_TYPES + ("ko_confirmed", "ko_confirmed_residential_pending")
                                        + URL_STATES[1:])}
    ids: dict[str, str] = {}
    per_cig: dict[tuple[str, str], tuple[str, str]] = {}
    for eid, cig, link in rows:
        if eid not in entities:
            continue
        if link not in ids:
            n = normalise(link)
            ids[link] = url_id(link) if n and not n.startswith(INVALID) else ""
        uid = ids[link]
        st = typed.get((eid, cig)) or (states.get(uid, "not_sampled") if uid else "not_sampled")
        cur = per_cig.get((eid, cig))
        if cur is None or order[st] < order[cur[0]]:
            per_cig[(eid, cig)] = (st, hosts.get(uid, ""))
    by_entity: dict[str, Counter] = defaultdict(Counter)
    by_host: dict[str, Counter] = defaultdict(Counter)
    for (eid, _), (st, host) in per_cig.items():
        by_entity[eid][st] += 1
        if host:
            by_host[host][st] += 1
    return by_entity, by_host


# record rappresentativi per la scala di confidenza: il livello resta derivato da confidence.level
# Solo le chiavi che sono violazioni: la somma del tally è pvl_viol(p) (riquadro, ciambella e tabella coincidono).
# Un KO di un solo giorno (`unreachable_pending`) e un esito discorde (`link_unknown`) non sono violazioni.
PVL_RECORDS = {
    "c1bis_missing": {"outcome": "notice_absent_in_mirror"},      # una lettura dello snapshot: misurato
    "c1_missing": {"outcome": "link_absent_in_mirror"},
    # 3 giorni dal server e KO anche da casa: confermato
    "unreachable": {"outcome": "unreachable", "ko_days": 3},
    # 3 giorni dal server, controprova da casa in corso: una sola origine, candidato
    "unreachable_candidate": {"outcome": "unreachable", "ko_days": 3, "countercheck_pending": True},
    # link scritti male (legacy-govit-0.2): host interno, refuso, .gov.it scaduto; dato deterministico, misurato
    "link_internal_host": {"outcome": "invalid_link_host"},
    "link_host_typo": {"outcome": "invalid_link_host"},
    "link_legacy_govit": {"outcome": "invalid_link_host"},
}


def pvl_block(l0: dict | None, links: Counter) -> tuple[dict, dict]:
    """(blocco `pvl`, tally di confidenza delle violazioni PVL) di un ente."""
    g = lambda k: int((l0 or {}).get(k) or 0)  # noqa: E731
    p = {"cigs": g("cigs"), "c1bis_missing": g("C1bis_no_pvl_notice"), "c1_missing": g("C1_no_link"),
         "unreachable": links.get("ko_confirmed", 0),
         "unreachable_candidate": links.get("ko_confirmed_residential_pending", 0),
         "unreachable_pending": links.get("ko_pending", 0),
         "datacenter_blocked": links.get("datacenter_blocked", 0),
         "link_unknown": links.get("unknown", 0), "link_not_sampled": links.get("not_sampled", 0),
         "link_internal_host": links.get("invalid_link_internal_host", 0),
         "link_host_typo": links.get("invalid_link_host_typo", 0),
         "link_legacy_govit": links.get("invalid_link_legacy_govit", 0),
         "generic": None,  # C5 non ancora misurato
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
                    and rules.resource_rule(r.get("url", "")) is None]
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


AUTONOMOUS_CATEGORY = "Enti autonomi non presenti in IndicePA"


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
     "art. 9 c.1 d.lgs. 33/2013"),
]
AT_MISSING = "at_missing"  # sezione irraggiungibile, assente o introvabile: non misurata
PVL_CLASSES = [  # (chiave pvl, classe, norma)
    ("c1bis_missing", "avviso PVL assente (C1-bis, proposto)", "del. ANAC 529/2025"),
    ("c1_missing", "link PVL mancante (C1, proposto)", "art. 88 c.1; del. 263 art. 6.2"),
    ("unreachable", "link PVL irraggiungibile, confermato su 3 giorni e da casa (C2/C3)", "art. 27 c.3; art. 85 c.4"),
    ("unreachable_candidate", "link PVL KO dal server, controprova da casa in corso (C2/C3, candidato)",
     "art. 27 c.3; art. 85 c.4"),
    ("generic", "link PVL generico, non all'atto (C5)", "del. 529/2025"),
    ("link_internal_host", "link PVL a un host interno o di collaudo", "art. 85 c.4; art. 27 c.3"),
    ("link_host_typo", "link PVL con l'indirizzo scritto male (refuso dell'host)", "art. 85 c.4; art. 27 c.3"),
    ("link_legacy_govit", "link PVL a un dominio .gov.it scaduto", "art. 85 c.4; art. 27 c.3"),
]
# codice stabile del tipo di violazione (notifiche, esposti, export)
VIOLATION_TYPE = {"link_internal_host": "invalid_link_internal_host", "link_host_typo": "invalid_link_host_typo",
                  "link_legacy_govit": "invalid_link_legacy_govit"}


def change_rows(at: dict, cf: str, name: str) -> list[dict]:
    """Cambiamenti di un ente (record di rimisura con stato prima/dopo diverso), con codici inglesi.
    Stati: quelli di map.section_status (anche `at_not_live`, sezione che non risponde più come sezione viva)."""
    out = []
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
                    "rule": rules.resource_rule(rec.get("url", "")) or "",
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
              legacy_sites: dict | None = None, discovery: dict | None = None) -> dict:
    """offices: {CF ente: [articolazioni]} (office_breakdown); maps, level0, link_counts e changes arrivano già
    aggregati all'ente."""
    ents, all_changes = [], []
    changes, offices, linked = changes or {}, offices or {}, linked or {}
    legacy_sites, discovery = legacy_sites or {}, discovery or {}
    for row in perimeter:
        cf = row["cf"]
        rec = ipa.get(cf) or {}
        old = legacy_sites.get(cf)
        site = (old or {}).get("successor") or ("" if old else row.get("ipa_site") or rec.get("Sito_istituzionale", ""))
        at = at_entity(maps.get(cf), site, changes.get(cf))
        p, ptally = pvl_block(level0.get(cf), link_counts.get(cf, Counter()))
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
            "category": AUTONOMOUS_CATEGORY if auto else
            (cat_labels.get(cat) or (f"categoria IPA {cat}" if cat else "categoria ignota")),
            "region": region_of(rec.get("Codice_comune_ISTAT", "") or row.get("istat", "")) or "regione ignota",
            "autonomous": auto,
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
        v["fixable_note"] = (f"una correzione del gestore sistemerebbe {v['blocked']} enti in un colpo solo"
                             if k not in ("own_site", "other_third_party") and v["blocked"] else "")
    # classi di violazione (un solo mese: la serie parte da qui)
    viol = {}
    for st, cls, norm in AT_CLASSES:
        grp = [x for x in ents if x["at"]["status"] == st]
        viol[cls] = {"code": st, "norm": norm, "product": "at", "count": len(grp), "unit": "enti", "trend": [len(grp)],
                     "top": [{"entity_id": x["entity_id"], "name": x["name"], "n": x["pvl"]["cigs"]}
                             for x in sorted(grp, key=lambda x: (-x["pvl"]["cigs"], x["name"]))[:20]]}
    viol["sezione AT irraggiungibile, assente o introvabile dalla home"] = {
        "code": AT_MISSING, "norm": "artt. 6-9 d.lgs. 33/2013", "product": "at", "count": None, "unit": "enti", "trend": [],
        "note": "non misurata: la mappa di novembre parte dai link PVL e registra solo sezioni vive (giro AT completo R4.5 da fare)"}
    for key, cls, norm in PVL_CLASSES:
        if key == "generic":
            viol[cls] = {"code": key, "norm": norm, "product": "pvl", "count": None, "unit": "CIG", "trend": [],
                         "note": "non ancora misurato (livello 2 PVL)"}
            continue
        n = sum(x["pvl"][key] for x in ents)
        viol[cls] = {"code": key, "violation_type": VIOLATION_TYPE.get(key, key), "norm": norm, "product": "pvl",
                     "count": n, "unit": "CIG", "trend": [n],
                     "top": [{"entity_id": x["entity_id"], "name": x["name"], "n": x["pvl"][key]}
                             for x in sorted(ents, key=lambda x: -x["pvl"][key])[:20] if x["pvl"][key]]}
    # articoli generati dai dati
    ko_hosts = sorted(((h, c.get("ko_confirmed", 0)) for h, c in link_hosts.items()), key=lambda t: -t[1])
    dc_hosts = sorted(((h, c.get("datacenter_blocked", 0)) for h, c in link_hosts.items()), key=lambda t: -t[1])
    arts = []
    if ko_hosts and ko_hosts[0][1]:
        arts.append({"slug": "hoster-pvl-irraggiungibili",
                     "title": "Gli host PVL con più CIG dal link irraggiungibile (confermato su 3 giorni)",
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
    return {"run_id": "2026-11-review", "dummy": False, "review": True, "css_file": True,
            "entity_index": "by_region", "rup": False,
            "method_version": "at-map-0.2 · pvl-0.1 · pvl-L1-0.2 · residential-countercheck-0.1 · office-aggregation-0.4 · legacy-govit-0.3 · tls-aia-0.1 · at-discovery-0.1",
            "confidence_version": "confidence-0.1 (proposta)",
            "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "entities": ents, "platforms": plats, "violations": viol,
            "changes": sorted(all_changes, key=lambda c: (c["date"], c["name"])), "articles": arts,
            "at_discovery": discovery_block(discovery, ents),
            "months": ["2026-11"], "sources": meta["sources"], "notes": meta.get("notes", [])}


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
        {"name": "Controprova residenziale", "run_id": "countercheck-2026-11", "method": res_meta.get("method", ""),
         "date": f"{res_meta.get('first_ts', '')[:10]} → {res_meta.get('last_ts', '')[:10]}", "path": rel(paths["residential"]),
         "detail": f"IN CORSO: {res_meta.get('rows', 0)} verdetti; {coverage.get('pending', 0)} URL KO ancora in coda"},
    ]
    return {"sources": src}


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
    lg_, ty_, it_ = (sum(x["pvl"].get(k, 0) for x in ents)
                     for k in ("link_legacy_govit", "link_host_typo", "link_internal_host"))
    if not (rep or nf or lg_ or ty_ or it_):
        return ""
    return (f"Domini .gov.it scaduti: {fmt(rep + nf)} enti dichiarano in IPA un sito .gov.it che non esiste più "
            f"({fmt(rep)} con il sito nuovo trovato e confermato, {fmt(nf)} senza: «sito non trovato», mai una "
            f"violazione). Link PVL scritti male (violazioni con tipo proprio): {fmt(ty_)} CIG con un refuso "
            f"dell'host, {fmt(lg_)} verso un dominio .gov.it scaduto, {fmt(it_)} verso un host interno o di "
            f"collaudo.")


def perimeter_note(ents: list[dict], level0_summary: dict) -> str:
    """Riga sotto i riquadri: i C1-bis/C1 del Monitor sono quelli del perimetro IPA, la pagina pubblica delle
    esenzioni conta tutta ANAC (revisione R1.4 §3)."""
    tot = level0_summary.get("totals") or {}
    if not tot.get("C1bis_no_pvl_notice"):
        return ""
    c1bis, c1 = (sum(x["pvl"][k] for x in ents) for k in ("c1bis_missing", "c1_missing"))
    a_c1bis, a_c1 = int(tot["C1bis_no_pvl_notice"]), int(tot.get("C1_no_link") or 0)
    diff = a_c1bis + a_c1 - c1bis - c1
    return (f"Perimetro: i {fmt(c1bis)} CIG C1-bis e i {fmt(c1)} CIG C1 qui contati sono delle stazioni appaltanti "
            f"del perimetro (enti IPA ed enti autonomi non presenti in IndicePA). La pagina pubblica delle Esenzioni PVL conta tutto il mirror ANAC "
            f"({fmt(a_c1bis)} C1-bis e {fmt(a_c1)} C1): la differenza di {fmt(diff)} CIG è di stazioni appaltanti "
            f"fuori dal perimetro. Le articolazioni sono già contate nel loro ente.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "real" / "run.json")
    for k, v in DEFAULTS.items():
        ap.add_argument("--" + k.replace("_", "-"), type=Path, default=v, dest=k)
    a = ap.parse_args(argv)
    paths = {k: getattr(a, k) for k in DEFAULTS}
    perimeter = load_perimeter(paths["perimeter"])
    inside_ipa = {r["cf"] for r in perimeter}
    office_links = ipa_offices.load_map(paths["office_map"])
    # enti autonomi non in IPA: dentro il perimetro del Monitor (decisione 1/12)
    auto_rows = autonomous_perimeter(office_links, inside_ipa, sfe_istat(paths["sfe"], set(office_links)))
    perimeter = perimeter + auto_rows
    inside = inside_ipa | {r["cf"] for r in auto_rows}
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
    states, hosts, coverage = load_level1(paths["level1"], res, load_tls_incomplete(paths["tls_diagnosis"]))
    rows = cig_links(paths["link_cig"], paths["level0_parquet"])
    link_counts, link_hosts = pvl_link_counts(rows, states, hosts, inside | set(office_parent),
                                              load_link_types(paths["pvl_link_defects"]))
    offices = office_breakdown(office_parent, office_links, level0, link_counts, maps)
    linked = autonomous_breakdown(ipa_offices.autonomous_by_parent(office_links, inside), level0, maps, inside,
                                  ipa_offices.members_of(office_links))
    legacy_sites = load_legacy_sites(paths["legacy_govit"])
    ipa_sites = {r["cf"]: r.get("ipa_site") or (ipa.get(r["cf"]) or {}).get("Sito_istituzionale", "")
                 for r in perimeter}
    meta = sources_meta(paths, maps_meta, res[2], coverage)
    out_of_perimeter = len(set(maps) - inside - set(office_parent))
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
                    linked, legacy_sites, load_discovery(paths["at_discovery"]))
    note = legacy_note(run["entities"])
    if note:
        run["notes"].append(note)
    if coverage.get("tls_incomplete_chain_freed"):
        n_cig = sum(x["pvl"].get("tls_incomplete_chain", 0) for x in run["entities"])
        run["notes"].append(
            f"Catena TLS incompleta: {fmt(coverage['tls_incomplete_chain_freed'])} URL del campione PVL livello 1 "
            f"({fmt(n_cig)} CIG) stanno su host che non inviano il certificato intermedio; browser e motori di "
            f"ricerca completano la catena (AIA) e il contenuto si legge: sono raggiungibili, con un avviso tecnico, "
            f"non violazioni.")
        meta_src = {"name": "Diagnosi TLS per host (catena incompleta via AIA)", "run_id": paths["tls_diagnosis"].stem,
                    "date": "2026-12-01", "path": str(paths["tls_diagnosis"]).replace(str(ROOT) + "/", ""),
                    "detail": f"{len(load_tls_incomplete(paths['tls_diagnosis']))} host con catena incompleta"}
        run["sources"].append(meta_src)
    if auto_rows:
        run["autonomy_info"] = autonomy_info(auto_rows, office_links)
        run["autonomy_info"]["cigs"] = sum(x["pvl"]["cigs"] for x in run["entities"] if x.get("autonomous"))
    note = perimeter_note(run["entities"], _read_json(paths["level0_summary"]))
    if note:
        run["notes"].insert(0, note)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(run, ensure_ascii=False), encoding="utf-8")
    st = Counter(x["at"]["status"] for x in run["entities"])
    print(f"scritto {a.out}: {len(run['entities'])} enti; AT {dict(st)}; "
          f"pagine ente {sum(x['page'] for x in run['entities'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
