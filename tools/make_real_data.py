"""Costruisce il run VERO delle dashboard (ROADMAP R1.4, decisione di Fabio del 24/11: Transparency Monitor
sui dati veri di novembre 2026). Stessa forma di build/dummy/run.json (tools/make_dummy_data.py), più i campi
che i dati veri richiedono (fonti, stati non misurati, controprova residenziale). Output: build/real/run.json,
da passare a `python -m visibilita_pa.dashboards.build build/real/run.json build/site-real`.

Regole (decisione 24/11 e AGENTS.md):
- universo = perimetro IPA (`perimeter == in`); ciò che non è misurato resta `not_measured`/ignoto, mai violazione;
- stati giuridici (C1-bis, C1, esenzioni) etichettati «proposto» fino alla validazione legale R2.5;
- un link PVL è KO solo con `confirmation` = confirmed (regola dei 3 giorni); `datacenter_blocked` della
  controprova residenziale è uno stato a parte (raggiungibile da casa, bloccato ai client dei datacenter);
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
from visibilita_pa.products.pvl.dedup import INVALID, normalise, url_id  # noqa: E402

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


def at_entity(doc: dict | None, ipa_site: str) -> dict:
    """Blocco `at` + segnali di confidenza + piattaforma di un ente, dalla sua mappa (o None se non misurato)."""
    if not doc:
        return {"status": AT_NOT_MEASURED, "outcome": "not_measured", "platform": "not_measured",
                "signals": {"outcome": "not_decidable", "reason": "at_map_not_run"}, "resources": [],
                "verdict": "", "measured_on": ""}
    live = [r for r in doc.get("resources", []) if r.get("kind") == "at_section"
            and (r.get("accessibility") or "") == "ok_reachable"]
    if not live:  # nessuna sezione viva: la mappa da sola non decide
        return {"status": AT_NOT_MEASURED, "outcome": "not_decidable", "platform": "not_measured",
                "signals": {"outcome": "not_decidable"}, "resources": [], "verdict": "no_live_section",
                "measured_on": (doc.get("updated") or "")[:10]}
    states = [(section_state(r), r) for r in live]
    (status, outcome, signals), worst = max(states, key=lambda t: AT_RANK[t[0][0]])
    resources = []
    for (st, out, _), r in states:
        resources.append({"resource_id": r.get("resource_id", ""), "kind": r.get("kind", ""),
                          "host": r.get("host", ""), "url": r.get("url", ""),
                          "relation": provider(r.get("host", ""), ipa_site),
                          "discovered_via": r.get("discovered_via", ""), "outcome": out, "status": st,
                          "engines_blocked": ix.engines_blocked(r.get("indexability") or {}),
                          "page_sha256": r.get("page_sha256", ""),
                          "robots_sha256": r.get("robots_section_sha256", ""),
                          "measured_on": (r.get("last_seen") or (r.get("evidence") or {}).get("ts") or "")[:10]})
    return {"status": status, "outcome": outcome, "signals": signals, "resources": resources,
            "platform": provider(worst.get("host", ""), ipa_site),
            "verdict": ix.entity_verdict(doc.get("resources", []))["verdict"],
            "measured_on": (doc.get("updated") or "")[:10]}


# --- PVL livello 1: stato per URL ------------------------------------------------------------------
# priorità per CIG con più link: vince lo stato peggiore
URL_STATES = ("ko_confirmed", "datacenter_blocked", "ko_pending", "unknown", "ok", "not_sampled")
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


def load_level1(path: Path, residential: dict) -> tuple[dict, dict, Counter]:
    """({url_id: state}, {url_id: host}, Counter of KO-confirmed eligible URLs by residential coverage)."""
    import duckdb
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='2GB'")
    rows = d.execute(f"""SELECT url_id, host, outcome, coalesce(characteristic, ''), coalesce(confirmation, '')
        FROM read_csv('{path}', header=true, all_varchar=true)""").fetchall()
    by_url, by_host_res, _ = residential
    states, hosts, coverage = {}, {}, Counter()
    for uid, host, outcome, ch, cf in rows:
        st = url_state(outcome, ch, cf, by_url.get(uid, ""))
        if st == "ko_confirmed" and outcome in RESIDENTIAL_ELIGIBLE and uid not in by_url:
            # non provato da casa: l'host è stato campionato (nessun URL passato) o è ancora in coda
            st = "ko_confirmed" if by_host_res.get(host) else "ko_confirmed_residential_pending"
            coverage["host_sampled" if by_host_res.get(host) else "pending"] += 1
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


def pvl_link_counts(rows, states: dict, hosts: dict, entities: set) -> tuple[dict, dict]:
    """Per ente: {state: CIG}. Per host: {state: CIG} (articoli). Un CIG con più link prende lo stato peggiore."""
    order = {s: i for i, s in enumerate(("ko_confirmed", "ko_confirmed_residential_pending") + URL_STATES[1:])}
    ids: dict[str, str] = {}
    per_cig: dict[tuple[str, str], tuple[str, str]] = {}
    for eid, cig, link in rows:
        if eid not in entities:
            continue
        if link not in ids:
            n = normalise(link)
            ids[link] = url_id(link) if n and not n.startswith(INVALID) else ""
        uid = ids[link]
        st = states.get(uid, "not_sampled") if uid else "not_sampled"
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
PVL_RECORDS = {
    "c1bis_missing": {"outcome": "notice_absent_in_mirror"},      # una lettura dello snapshot: misurato
    "c1_missing": {"outcome": "link_absent_in_mirror"},
    "unreachable": {"outcome": "unreachable", "ko_days": 3},       # regola dei 3 giorni soddisfatta
    "unreachable_pending": {"outcome": "unreachable", "ko_days": 1},
    "link_unknown": {"outcome": "network_disagreement"},
}


def pvl_block(l0: dict | None, links: Counter) -> tuple[dict, dict]:
    """(blocco `pvl`, tally di confidenza delle violazioni PVL) di un ente."""
    g = lambda k: int((l0 or {}).get(k) or 0)  # noqa: E731
    p = {"cigs": g("cigs"), "c1bis_missing": g("C1bis_no_pvl_notice"), "c1_missing": g("C1_no_link"),
         "unreachable": links.get("ko_confirmed", 0) + links.get("ko_confirmed_residential_pending", 0),
         "unreachable_residential_pending": links.get("ko_confirmed_residential_pending", 0),
         "unreachable_pending": links.get("ko_pending", 0),
         "datacenter_blocked": links.get("datacenter_blocked", 0),
         "link_unknown": links.get("unknown", 0), "link_not_sampled": links.get("not_sampled", 0),
         "generic": None,  # C5 non ancora misurato
         "ok": links.get("ok", 0), "has_link": g("ok_has_link"),
         "to_verify_under_5k": g("to_verify_direct_award_under_5k"),
         "not_applicable": g("not_applicable_schema_without_link"),
         "not_decidable": g("not_decidable_framework_adhesion") + g("not_decidable_non_pcp_series") +
         g("not_decidable_too_recent"),
         "measured": l0 is not None}
    tally = {lv: 0 for lv in confidence.LEVELS}
    for k, rec in PVL_RECORDS.items():
        tally[confidence.level(rec)] += p[k]
    return p, tally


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


AT_CLASSES = [  # (status, classe, norma)
    ("at_not_indexable", "sezione AT non indicizzabile (robots/noindex)", "art. 9 c.1 d.lgs. 33/2013"),
    ("at_browser_only", "sezione AT respinta ai client automatici (WAF/challenge)", "art. 9 c.1 d.lgs. 33/2013"),
    ("at_datacenter_blocked", "sezione AT bloccata solo ai client dei datacenter (controprova residenziale)",
     "art. 9 c.1 d.lgs. 33/2013"),
]
PVL_CLASSES = [  # (chiave pvl, classe, norma)
    ("c1bis_missing", "avviso PVL assente (C1-bis, proposto)", "del. ANAC 529/2025"),
    ("c1_missing", "link PVL mancante (C1, proposto)", "art. 88 c.1; del. 263 art. 6.2"),
    ("unreachable", "link PVL irraggiungibile, confermato su 3 giorni (C2/C3)", "art. 27 c.3; art. 85 c.4"),
    ("generic", "link PVL generico, non all'atto (C5)", "del. 529/2025"),
]


def build_run(paths: dict, perimeter: list[dict], ipa: dict, cat_labels: dict, maps: dict,
              level0: dict, link_counts: dict, link_hosts: dict, meta: dict) -> dict:
    ents = []
    for row in perimeter:
        cf = row["cf"]
        rec = ipa.get(cf) or {}
        at = at_entity(maps.get(cf), row.get("ipa_site") or rec.get("Sito_istituzionale", ""))
        p, ptally = pvl_block(level0.get(cf), link_counts.get(cf, Counter()))
        has_page = at["status"] != AT_NOT_MEASURED or p["cigs"] > 0
        cat = rec.get("Codice_Categoria", "")
        ents.append({
            "entity_id": cf, "name": row.get("name") or rec.get("Denominazione_ente", "") or cf,
            "category": cat_labels.get(cat) or (f"categoria IPA {cat}" if cat else "categoria ignota"),
            "region": region_of(rec.get("Codice_comune_ISTAT", "")) or "regione ignota",
            "platform": at["platform"], "page": has_page,
            "confidence": {"at": confidence.level(at["signals"]), "at_signals": at["signals"], "pvl": ptally},
            "at": {"outcome": at["outcome"], "status": at["status"], "resources": at["resources"],
                   "verdict": at["verdict"], "measured_on": at["measured_on"],
                   "search": "non misurata", "paths_agree": "non misurate"},
            "pvl": p, "history": [], "notices": []})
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
        viol[cls] = {"norm": norm, "product": "at", "count": len(grp), "unit": "enti", "trend": [len(grp)],
                     "top": [{"entity_id": x["entity_id"], "name": x["name"], "n": x["pvl"]["cigs"]}
                             for x in sorted(grp, key=lambda x: (-x["pvl"]["cigs"], x["name"]))[:20]]}
    viol["sezione AT irraggiungibile, assente o introvabile dalla home"] = {
        "norm": "artt. 6-9 d.lgs. 33/2013", "product": "at", "count": None, "unit": "enti", "trend": [],
        "note": "non misurata: la mappa di novembre parte dai link PVL e registra solo sezioni vive (giro AT completo R4.5 da fare)"}
    for key, cls, norm in PVL_CLASSES:
        if key == "generic":
            viol[cls] = {"norm": norm, "product": "pvl", "count": None, "unit": "CIG", "trend": [],
                         "note": "non ancora misurato (livello 2 PVL)"}
            continue
        n = sum(x["pvl"][key] for x in ents)
        viol[cls] = {"norm": norm, "product": "pvl", "count": n, "unit": "CIG", "trend": [n],
                     "top": [{"entity_id": x["entity_id"], "name": x["name"], "n": x["pvl"][key]}
                             for x in sorted(ents, key=lambda x: -x["pvl"][key])[:20] if x["pvl"][key]]}
    # articoli generati dai dati
    ko_hosts = sorted(((h, c.get("ko_confirmed", 0) + c.get("ko_confirmed_residential_pending", 0))
                       for h, c in link_hosts.items()), key=lambda t: -t[1])
    dc_hosts = sorted(((h, c.get("datacenter_blocked", 0)) for h, c in link_hosts.items()), key=lambda t: -t[1])
    arts = []
    if ko_hosts and ko_hosts[0][1]:
        arts.append({"slug": "hoster-pvl-irraggiungibili",
                     "title": "Gli host PVL con più CIG dal link irraggiungibile (confermato su 3 giorni)",
                     "lead": "Host dei documenti di gara con più CIG il cui link è risultato irraggiungibile in 3 giorni "
                             "diversi (campione PVL livello 1 di novembre). Dove il gestore è uno, la correzione è una.",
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
            "method_version": "at-map-0.2 · pvl-0.1 · pvl-L1-0.2 · residential-countercheck-0.1",
            "confidence_version": "confidence-0.1 (proposta)",
            "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "entities": ents, "platforms": plats, "violations": viol, "changes": [], "articles": arts,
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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "real" / "run.json")
    for k, v in DEFAULTS.items():
        ap.add_argument("--" + k.replace("_", "-"), type=Path, default=v, dest=k)
    a = ap.parse_args(argv)
    paths = {k: getattr(a, k) for k in DEFAULTS}
    perimeter = load_perimeter(paths["perimeter"])
    ipa = load_ipa(paths["ipa"])
    cats = category_labels(paths["beta"], ipa)
    maps, maps_meta = load_maps(paths["at_map"])
    with open(paths["level0_entities"], encoding="utf-8") as f:
        level0 = {r["entity_id"]: r for r in csv.DictReader(f)}
    res = load_residential(paths["residential"])
    states, hosts, coverage = load_level1(paths["level1"], res)
    rows = cig_links(paths["link_cig"], paths["level0_parquet"])
    link_counts, link_hosts = pvl_link_counts(rows, states, hosts, {r["cf"] for r in perimeter})
    meta = sources_meta(paths, maps_meta, res[2], coverage)
    out_of_perimeter = len(set(maps) - {r["cf"] for r in perimeter})
    meta["notes"] = [f"{out_of_perimeter} enti con mappa AT fuori dal perimetro IPA (indicepa-expand) non sono inclusi."]
    run = build_run(paths, perimeter, ipa, cats, maps, level0, link_counts, link_hosts, meta)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(run, ensure_ascii=False), encoding="utf-8")
    st = Counter(x["at"]["status"] for x in run["entities"])
    print(f"scritto {a.out}: {len(run['entities'])} enti; AT {dict(st)}; "
          f"pagine ente {sum(x['page'] for x in run['entities'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
