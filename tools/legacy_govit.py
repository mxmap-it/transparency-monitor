"""Domini .gov.it scaduti e host interni: lato IPA, lato PVL e bozze di segnalazione (decisione di Fabio, 1/12/2026).

    .venv/bin/python tools/legacy_govit.py ipa     # siti IPA .gov.it che non risolvono, sostituti confermati
    .venv/bin/python tools/legacy_govit.py pvl [--day 2026-12-02]  # link PVL scritti male, per CIG (DNS dal server)
    .venv/bin/python tools/legacy_govit.py pvl-successors  # sito sostitutivo dei .gov.it morti della PVL
    .venv/bin/python tools/legacy_govit.py ipa-successors  # sostituti da fonti ufficiali (MIM, avvisi ANAC)
    .venv/bin/python tools/legacy_govit.py drafts  # DISATTIVATO: comunicazioni sospese
    .venv/bin/python tools/legacy_govit.py at-entities  # elenco per map.py build sui siti sostitutivi

Uscite (in lavoro/, fuori dal repo pubblico):
  lavoro/ipa/legacy-govit-2026-12-01.csv (+ .json)          lato IPA, un ente per riga
  lavoro/pvl-govit/link-defects-<giorno>.csv (+ hosts, dns, .json)  lato PVL, un (CF, CIG, link) per riga; ogni
                                                                giorno un file nuovo: un file che esiste non si
                                                                riscrive (salvo --force), un secondo calcolo nello
                                                                stesso giorno va con --out (es. `-r2`)
  Va lanciato come mxmap.it (legge la controprova, un DB SQLite in WAL, solo come il suo proprietario):
    sudo -u mxmap.it -H bash -lc 'cd /home/mxmap.it/visibilita-pa && nice -n 10 .venv/bin/python tools/legacy_govit.py pvl'

Regole del metodo: visibilita_pa/registry/legacy_govit.py e METODO.md «Domini .gov.it scaduti» (lg.METHOD). Rete:
`pvl` fa solo risoluzioni DNS dal resolver del server (una per host, con al più 2 ripetizioni degli errori temporanei)
e la controprova dei «non risolve» con un resolver pubblico, nessuna richiesta HTTP; legge in sola lettura gli esiti
del livello 1 e della controprova da casa (basi `server_ok` e `home_ok` dell'host corretto, legacy-govit-0.4.1); per
i candidati sostitutivi (`ipa`, `*-successors`) una pagina per host (≥5 s tra richieste allo stesso host), UA del
progetto, nessun login. Comunicazioni sospese: decisione dopo i risultati aggregati.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core import netguard  # noqa: E402
from visibilita_pa.core.common import UA_BOT  # noqa: E402
from visibilita_pa.registry import ipa_offices  # noqa: E402
from visibilita_pa.registry import legacy_govit as lg  # noqa: E402

L = ROOT / "lavoro"
DAY = "2026-12-01"
IPA_DUMP = L / "ipa" / "enti-2026-11-11.csv"
IPA_OUT = L / "ipa" / f"legacy-govit-{DAY}.csv"
LINK_CIG = Path("/home/mxmap.it/analisi-spesa-ict/lavoro/pvl/link_cig.csv")
LEVEL0 = L / "pvl-level0" / "by_entity.csv"
PVL_DIR = L / "pvl-govit"
PVL_OUT = PVL_DIR / f"link-defects-{DAY}.csv"
HOSTS_OUT = PVL_DIR / f"link-hosts-{DAY}.csv"
SUCC_OUT = PVL_DIR / f"successors-{DAY}.csv"
OFFICE_MAP = L / "ipa" / "office-map-2026-12-01.csv"
PACE = 5.5

IPA_COLUMNS = ["cf", "ipa_code", "name", "category", "declared_site", "declared_host", "status", "successor",
               "evidence", "checked_url", "note", "successor_source"]
MIM = L / "mim" / "SCUANAGRAFESTAT20252620250901.csv"
LEVEL1 = L / "pvl-level1" / "2026-11-pvl" / "level1.csv"  # esiti del livello 1: base `server_ok` (0.4.1)
COUNTERCHECK = L / "residential" / "countercheck-2026-11.sqlite"  # controprova da casa: base `home_ok` (0.4.1)
# `defect` (storico) e `violation_type` (stabile, per notifiche ed esposti) hanno lo stesso codice. Dalla 0.4 ogni riga
# porta la prova: ente aggregato del legame, stato DNS dell'host scritto e dell'host corretto, origine del legame.
# Dalla 0.4.1 anche `alive_basis`: perché l'host corretto di un refuso è «vivo dell'ente» (lg.ALIVE_BASES).
DEFECT_COLUMNS = ["cf", "cig", "notice_id", "published", "field", "link", "host", "defect", "violation_type",
                  "correct_host", "entity_cf", "host_dns", "host_dns_public", "correct_host_dns", "evidence", "method",
                  "alive_basis"]
HOST_COLUMNS = ["host", "violation_type", "correct_host", "resolves", "cigs", "cfs", "host_dns", "host_dns_public",
                "correct_host_dns", "evidence", "l1_host_outcomes", "l1_correct_host_ok", "alive_basis",
                "home_host_ok", "home_correct_host_ok", "host_dns_previous"]
DNS_COLUMNS = ["host", "dns_server", "dns_public"]  # ogni nome interrogato: risposta del server e del resolver pubblico
UNTYPED_COLUMNS = ["host", "correct_host", "reason", "cigs", "cfs", "urls"]  # refusi per `www.` scartati dalla 0.4.1
UNTYPED_WAS_REACHABLE = "was_reachable"  # l'host scritto aveva link ok: ha smesso di risolvere (host dismesso), non refuso
UNTYPED_NO_BASIS = "no_alive_basis"      # host corretto né in IPA né con link ok dal server o da casa


def _rel(p: Path) -> str:
    p = Path(p)
    return str(p.relative_to(ROOT)) if p.is_absolute() and p.is_relative_to(ROOT) else str(p)


def _input(p: Path | None) -> dict | None:
    """Percorso e sha256 di un ingresso; None se manca (es. livello 1 o mappa degli uffici assenti)."""
    return {"path": _rel(p), "sha256": sha256_file(Path(p))} if p and Path(p).exists() else None


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def read_ipa(path: Path = IPA_DUMP) -> dict[str, dict]:
    """CF -> campi utili dell'ente IPA, PEC compresa (casella istituzionale dell'ente, pubblica); niente nomi."""
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            pec = next((r.get(f"Mail{i}", "") for i in range(1, 6)
                        if (r.get(f"Tipo_Mail{i}") or "").lower() == "pec" and r.get(f"Mail{i}")), "")
            out[r["Codice_fiscale_ente"].strip()] = {
                "ipa_code": r["Codice_IPA"].strip(), "name": r["Denominazione_ente"].strip(),
                "category": r["Codice_Categoria"].strip(), "site": (r.get("Sito_istituzionale") or "").strip(),
                "pec": pec.strip()}
    return out


_last: dict[str, float] = {}


def fetch_home(host: str) -> tuple[str, str]:
    """(URL letto, testo) della home di un host; una sola pagina, https e poi http."""
    for scheme in ("https", "http"):
        wait = _last.get(host, 0) + PACE - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.monotonic()
        try:
            r = netguard.sessione().get(f"{scheme}://{host}/", headers={"User-Agent": UA_BOT}, timeout=25, allow_redirects=True)
            if r.status_code < 400 and r.text:
                return r.url, r.text[:2_000_000]
        except requests.RequestException:
            continue
    return "", ""


def find_successor(host: str, cf: str, name: str, ipa_code: str, school: bool, alive: dict) -> dict:
    """Primo candidato che risolve e la cui pagina prova di essere dell'ente."""
    tried = []
    for cand in lg.candidates(host, school):
        for h in (cand, "www." + cand):
            if not alive.get(h):
                continue
            url, text = fetch_home(h)
            ev = lg.confirm(text, cf, name, ipa_code) if text else ""
            tried.append(h)
            if ev:
                return {"successor": h, "evidence": ev, "checked_url": url, "tried": tried}
            break  # stesso sito con e senza www: una pagina basta
    return {"successor": "", "evidence": "", "checked_url": "", "tried": tried}


def ipa_dns(hosts) -> tuple[dict[str, str], dict[str, str]]:
    """(stati DNS del server confermati, stati del resolver pubblico) per i siti .gov.it dichiarati in IPA e la loro
    variante `www.`: il «non risolve» della 0.4 (risposta definitiva, riprova degli errori temporanei, controprova
    pubblica di entrambe le varianti), come per il lato PVL (legacy-govit-0.4.1)."""
    statuses = lg.dns_many({v for h in hosts for v in lg.variants(h)})
    maybe = {v for h in hosts if all(statuses.get(x) in lg.DNS_DEAD for x in lg.variants(h)) for v in lg.variants(h)}
    public = lg.dns_many(maybe, workers=4, status=lg.dns_status_public) if maybe else {}
    return lg.confirm_dead(statuses, public), public


def cmd_ipa(a) -> int:
    """Lato IPA. Dalla 0.4.1 un sito è scaduto solo con una risposta DNS definitiva per entrambe le varianti, dal
    server e dal resolver pubblico; senza risposta definitiva è `dns_unknown` (nessun difetto, non si cercano
    sostituti). L'elenco del 1/12 (legacy-govit-2026-12-01.csv) è della 0.1: ogni errore valeva «non risolve»."""
    ipa = read_ipa(a.ipa)
    rows = []
    for cf, e in ipa.items():
        h = lg.host_of(e["site"])
        if lg.is_govit(h) and e["category"] not in lg.CENTRAL_CATEGORIES:
            rows.append((cf, e, h))
    statuses, public = ipa_dns({h for _, _, h in rows})
    alive = lg.alive_from_dns(statuses)
    dead = [(cf, e, h) for cf, e, h in rows if lg.dead_domain_confirmed(h, alive)]
    unknown = {h for _, _, h in rows if not any(alive.get(v) for v in lg.variants(h))
               and not lg.dead_domain_confirmed(h, alive)}
    cands = {c for _, e, h in dead for x in lg.candidates(h, e["category"] == lg.SCHOOL_CATEGORY)
             for c in (x, "www." + x)}
    alive.update(lg.resolve_many(cands))

    def work(t):
        cf, e, h = t
        return cf, find_successor(h, cf, e["name"], e["ipa_code"], e["category"] == lg.SCHOOL_CATEGORY, alive)
    with ThreadPoolExecutor(max_workers=4) as ex:  # host diversi: il ritmo è per host
        found = dict(ex.map(work, dead))
    out = []
    for cf, e, h in sorted(rows, key=lambda t: t[0]):
        if (cf, e, h) not in dead:
            st = lg.STATUS_DNS_UNKNOWN if h in unknown else lg.STATUS_RESOLVES
            s = {"successor": "", "evidence": "", "checked_url": ""}
        else:
            s = found[cf]
            st = lg.STATUS_REPLACED if s["successor"] else lg.STATUS_NOT_FOUND
        out.append({"cf": cf, "ipa_code": e["ipa_code"], "name": e["name"], "category": e["category"],
                    "declared_site": e["site"], "declared_host": h, "status": st, "successor": s["successor"],
                    "evidence": s["evidence"], "checked_url": s["checked_url"],
                    "note": lg.LABELS[st].format(successor=s["successor"]) if st in lg.LABELS else "",
                    "successor_source": "domain_pattern" if s["successor"] else ""})
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, IPA_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    summ = {"day": DAY, "method": lg.METHOD, "ipa_dump": _input(a.ipa),
            "central_categories": sorted(lg.CENTRAL_CATEGORIES), "declared_govit_non_central": len(out),
            "by_status": dict(Counter(r["status"] for r in out)),
            "dns": {"by_status": dict(Counter(statuses.values())), "public_by_status": dict(Counter(public.values()))},
            "dead_by_category": dict(Counter(r["category"] for r in out
                                             if r["status"] in (lg.STATUS_REPLACED, lg.STATUS_NOT_FOUND))),
            "replaced_by_evidence": dict(Counter(r["evidence"] for r in out if r["status"] == lg.STATUS_REPLACED)),
            "output": {"path": _rel(a.out), "sha256": sha256_file(a.out)}}
    a.out.with_suffix(".json").write_text(json.dumps(summ, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summ, ensure_ascii=False, indent=1))
    return 0


# --- PVL ---------------------------------------------------------------------------------------------------

HOST_SQL = r"lower(regexp_extract(trim({c}), '^(?:[a-zA-Z][a-zA-Z0-9+.-]*://)?(?:[^@/]*@)?([^/:?#\s]+)', 1))"


def head_of(cf: str, links: dict) -> str:
    """Ente aggregato di un CF: l'ente di appartenenza per un'articolazione (anche di un ente autonomo), altrimenti
    il CF stesso."""
    lk = links.get(cf)
    return lk.parent_cf if lk and lk.autonomy == ipa_offices.AUTONOMY_OFFICE and lk.parent_cf else cf


def entity_hosts(pairs, ipa: dict, links: dict) -> tuple[dict[str, set], dict[str, set]]:
    """(host usati nei link PVL, host dei siti dichiarati in IPA) per ente aggregato (head_of)."""
    pvl: dict[str, set] = defaultdict(set)
    ipa_h: dict[str, set] = defaultdict(set)
    for cf, h in pairs:
        pvl[head_of(cf, links)].add(h)
    for cf, e in ipa.items():
        h = lg.host_of(e.get("site") or "")
        if h:
            ipa_h[head_of(cf, links)].add(h)
    return pvl, ipa_h


def dns_targets(pairs, links: dict, fam: dict[str, set], typos: dict[str, str]) -> set[str]:
    """Host da interrogare nel DNS: gli host corretti dell'elenco dei refusi; ogni host `.gov.it` con la sua variante
    `www.`; ogni altro host con la sua variante quando la variante è un host dello stesso ente (regola (a) dei refusi
    su tutti i domini, legacy-govit-0.4). Gli altri host non servono: senza variante dell'ente non possono essere
    refusi."""
    out = set(typos.values())
    for cf, h in pairs:
        v = lg.variants(h)
        if lg.is_govit(h) or v[1] in fam.get(head_of(cf, links), ()):
            out.update(v)
    return out


def classify_pairs(pairs, links: dict, pvl_hosts: dict[str, set], ipa_hosts: dict[str, set],
                   typos: dict[str, str], statuses: dict[str, str],
                   public: dict[str, str] | None = None) -> dict[tuple[str, str], dict]:
    """{(CF, host): tipo, host corretto e prova} delle coppie con un link scritto male. statuses: {host: stato DNS dal
    resolver del server} (lg.dns_many); public: {host: stato DNS dal resolver pubblico} per i «non risolve» da
    confermare (lg.confirm_dead). Un host senza stato, con stato non definitivo o non confermato non prova nulla."""
    public = public or {}
    statuses = lg.confirm_dead(statuses, public)
    alive = lg.alive_from_dns(statuses)
    out = {}
    for cf, h in pairs:
        head = head_of(cf, links)
        pvl, ipa_h = pvl_hosts.get(head, set()), ipa_hosts.get(head, set())
        kind, fix = lg.classify_link_host(h, alive, pvl | ipa_h, typos)
        if not kind:
            continue
        if kind == lg.LINK_INTERNAL:
            ev = "internal_label"
        elif kind == lg.LINK_LEGACY:
            ev = "dns_both_variants"
        elif typos.get(h) == fix:
            ev = lg.EVIDENCE_TYPO_LIST
        else:
            ev = "+".join(e for e, s in ((lg.EVIDENCE_IPA, ipa_h), (lg.EVIDENCE_PVL, pvl)) if fix in s)
        out[(cf, h)] = {"defect": kind, "correct_host": fix, "entity_cf": head, "host_dns": statuses.get(h, ""),
                        "host_dns_public": public.get(h, ""),
                        "correct_host_dns": statuses.get(fix, "") if fix else "", "evidence": ev}
    return out


def public_targets(typed: dict[tuple[str, str], dict]) -> set[str]:
    """Host da chiedere al resolver pubblico: gli host dei refusi per `www.` e dei domini scaduti (per questi anche la
    variante), cioè ogni tipo che si regge su un «non risolve». Host interni ed elenco esplicito non ne dipendono."""
    out = set()
    for (_, h), t in typed.items():
        if t["defect"] == lg.LINK_LEGACY:
            out.update(lg.variants(h))
        elif t["defect"] == lg.LINK_TYPO and t["evidence"] != lg.EVIDENCE_TYPO_LIST:
            out.add(h)
    return out


def level1_hosts(path: Path, hosts: set[str]) -> dict[str, Counter]:
    """{host: Counter(esito)} del livello 1 per gli host dati: gli URL `ok_reachable` sull'host corretto sono la base
    `server_ok` di «vivo dell'ente», quelli sull'host scritto dicono che l'host funzionava (legacy-govit-0.4.1).
    {} se il file manca."""
    import duckdb
    if not path or not Path(path).exists() or not hosts:
        return {}
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='2GB'")
    d.execute("CREATE TEMP TABLE h(host VARCHAR)")
    d.executemany("INSERT INTO h VALUES (?)", [(x,) for x in sorted(hosts)])
    out: dict[str, Counter] = defaultdict(Counter)
    for host, outcome, n in d.execute(f"""SELECT l.host, l.outcome, count(*) FROM
            read_csv('{path}', header=true, all_varchar=true) l JOIN h USING (host) GROUP BY 1, 2""").fetchall():
        out[host][outcome] = n
    return out


def home_ok_hosts(path: Path, hosts: set[str]) -> dict[str, int]:
    """{host: URL accettati da casa} nella controprova residenziale (`results.home_accepted = 1`), in sola lettura: base
    `home_ok` per gli host bloccati al datacenter (legacy-govit-0.4.1). La controprova è un DB SQLite in WAL: si legge
    come mxmap.it. {} se il file manca."""
    import sqlite3
    if not path or not Path(path).exists() or not hosts:
        return {}
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        c.execute("CREATE TEMP TABLE h(host TEXT PRIMARY KEY)")
        c.executemany("INSERT OR IGNORE INTO h VALUES (?)", [(x,) for x in hosts])
        return {h: n for h, n in c.execute("""SELECT lower(r.host), sum(r.home_accepted = 1) FROM results r
                   JOIN h ON h.host = lower(r.host) GROUP BY 1""").fetchall() if n}
    finally:
        c.close()


def ok_counts_of(l1: dict[str, Counter], home: dict[str, int]) -> dict[str, dict[str, int]]:
    """{host: {server_ok: URL ok_reachable nel livello 1, home_ok: URL accettati da casa}} per lg.alive_basis."""
    out: dict[str, dict[str, int]] = {}
    for h in set(l1) | set(home):
        out[h] = {lg.ALIVE_SERVER_OK: (l1.get(h) or Counter()).get("ok_reachable", 0),
                  lg.ALIVE_HOME_OK: home.get(h, 0)}
    return out


def apply_alive_basis(typed: dict[tuple[str, str], dict], ipa_hosts: dict[str, set],
                      ok_counts: dict[str, dict[str, int]]) -> tuple[dict, dict]:
    """(tipizzati, scartati) dopo la regola del piano per i refusi per `www.` (legacy-govit-0.4.1). Un refuso della
    regola (a) resta solo se l'host corretto è «vivo dell'ente» (lg.alive_basis: dichiarato in IPA dall'ente, o con
    link ok dal server o da casa) e l'host scritto non aveva link ok (lg.was_reachable: se li aveva ha smesso di
    risolvere, non è stato scritto male). I refusi dell'elenco esplicito hanno base `typo_list`; gli altri tipi
    `alive_basis` vuota. scartati: {(CF, host): tipo provvisorio + `reason` (`was_reachable`, `no_alive_basis`)}."""
    kept, dropped = {}, {}
    for k, t in typed.items():
        t = dict(t, alive_basis="")
        if t["defect"] == lg.LINK_TYPO:
            if t["evidence"] == lg.EVIDENCE_TYPO_LIST:
                t["alive_basis"] = lg.ALIVE_TYPO_LIST
            elif lg.was_reachable(k[1], ok_counts):
                dropped[k] = dict(t, reason=UNTYPED_WAS_REACHABLE)
                continue
            else:
                t["alive_basis"] = lg.alive_basis(t["correct_host"], ipa_hosts.get(t["entity_cf"], set()), ok_counts)
                if not t["alive_basis"]:
                    dropped[k] = dict(t, reason=UNTYPED_NO_BASIS)
                    continue
        kept[k] = t
    return kept, dropped


def previous_dns(path: Path | None) -> dict[str, str]:
    """{host: stato DNS del server} di un calcolo precedente: da un `link-dns-*.csv` (colonna `dns_server`) o da un
    `link-hosts-*.csv` della 0.4 (colonne `host_dns` e `correct_host_dns`). Seconda fotografia DNS, in un altro momento:
    prova in più nella colonna `host_dns_previous`. {} se il file manca o non ha le colonne."""
    if not path or not Path(path).exists():
        return {}
    out: dict[str, str] = {}
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("dns_server"):
                out[r["host"]] = r["dns_server"]
            if r.get("host_dns"):
                out[r["host"]] = r["host_dns"]
            if r.get("correct_host") and r.get("correct_host_dns"):
                out.setdefault(r["correct_host"], r["correct_host_dns"])
    return out


def latest_previous(out: Path, pattern: str = "link-defects-*.csv") -> Path | None:
    """L'ultimo elenco prima di `out` nella stessa cartella (per nome: giorno, poi `-r2`…), None se non ce n'è."""
    older = sorted((p for p in Path(out).parent.glob(pattern) if p.stem < Path(out).stem), key=lambda p: p.stem)
    return older[-1] if older else None


def _blank(rows: list[dict]) -> list[dict]:
    """None (campo vuoto letto da duckdb) → "", come nel CSV: altrimenti il confronto col file precedente vede
    differenze che non ci sono."""
    return [{k: ("" if v is None else v) for k, v in r.items()} for r in rows]


def _cigs(rows) -> int:
    """CIG distinti, senza le righe con il CIG vuoto (non sono un CIG)."""
    return len({r["cig"] for r in rows if r["cig"]})


def _url_ids(links) -> int:
    """URL distinti dopo la normalizzazione del dedup (dedup.url_id), l'unità del livello 1 e della stima del piano."""
    from visibilita_pa.products.pvl import dedup
    ids = set()
    for x in links:
        try:
            ids.add(dedup.url_id(x))
        except Exception:  # noqa: BLE001 - un link non normalizzabile conta per sé
            ids.add("raw:" + x)
    return len(ids)


def compare_previous(rows: list[dict], previous: Path) -> dict:
    """Confronto con l'elenco precedente: righe, URL (grezzi e normalizzati), host e CIG che diventano refusi (per il
    link ai documenti di gara) e passaggi di tipo per (CF, CIG, campo, link). Campi vuoti e assenti sono uguali."""
    if not previous or not Path(previous).exists():
        return {}
    with open(previous, encoding="utf-8", newline="") as f:
        prev = {(r["cf"] or "", r["cig"] or "", r["field"] or "", r["link"] or ""):
                r.get("violation_type") or r["defect"] for r in csv.DictReader(f)}
    key = lambda r: (r["cf"] or "", r["cig"] or "", r["field"] or "", r["link"] or "")  # noqa: E731
    cur = {key(r): r["violation_type"] for r in rows}
    trans = Counter(f"{prev.get(k, '')}->{v}" for k, v in cur.items() if prev.get(k) != v)
    trans.update(f"{v}->" for k, v in prev.items() if k not in cur)
    new_typo = [r for r in rows if r["violation_type"] == lg.LINK_TYPO and prev.get(key(r)) != lg.LINK_TYPO]
    doc = [r for r in new_typo if r["field"] == "documenti_di_gara_link"]
    other = [r for r in new_typo if r["field"] != "documenti_di_gara_link"]
    return {"path": _rel(previous),
            "sha256": sha256_file(Path(previous)), "rows": len(prev), "transitions": dict(sorted(trans.items())),
            "new_host_typo": {"rows": len(new_typo), "documents_link": {
                "urls": len({r["link"] for r in doc}), "url_ids": _url_ids({r["link"] for r in doc}),
                "hosts": len({r["host"] for r in doc}), "cigs": _cigs(doc), "cfs": len({r["cf"] for r in doc}),
                "rows_without_cig": sum(1 for r in doc if not r["cig"]),
                "with_evidence": sum(1 for r in doc if r["evidence"] and r["correct_host_dns"] == lg.DNS_OK
                                     and r.get("alive_basis", "x") and (
                    r["evidence"] == lg.EVIDENCE_TYPO_LIST
                    or (r["host_dns"] in lg.DNS_DEAD and r["host_dns_public"] in lg.DNS_DEAD))),
                "by_evidence": dict(Counter(r["evidence"] for r in doc)),
                "by_alive_basis": dict(Counter(r.get("alive_basis", "") for r in doc)),
                "by_host_dns": dict(Counter(r["host_dns"] for r in doc))},
                "indirizzo_internet_sa": {"urls": len({r["link"] for r in other}), "cigs": _cigs(other)}}}


def cmd_pvl(a) -> int:
    import duckdb
    if a.previous and Path(a.out).resolve() == Path(a.previous).resolve():
        print(f"{a.out} è l'elenco precedente: scegli un altro --day o --out", file=sys.stderr)
        return 2
    if Path(a.out).exists() and not a.force:
        print(f"{a.out} esiste già: un elenco datato non si riscrive (usa --out …-r2.csv, o --force)", file=sys.stderr)
        return 2
    ipa = read_ipa(a.ipa)
    links = ipa_offices.load_map(OFFICE_MAP)
    typos = lg.read_typos()
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='3GB'")
    src = f"read_csv('{a.link_cig}', header=true, all_varchar=true)"
    d.execute(f"""CREATE TEMP TABLE x AS
          SELECT cf_sa cf, cig, id_avviso notice_id, data_pubblicazione published, 'documenti_di_gara_link' field,
                 trim(documenti_di_gara_link) link, {HOST_SQL.format(c='documenti_di_gara_link')} host FROM {src}
          UNION ALL
          SELECT cf_sa, cig, id_avviso, data_pubblicazione, 'indirizzo_internet_sa',
                 trim(indirizzo_internet_sa), {HOST_SQL.format(c='indirizzo_internet_sa')} FROM {src}""")
    # tutte le coppie (ente, host): dalla 0.4 la regola dei refusi vale per ogni dominio
    pairs = [(cf, h) for cf, h in d.execute("SELECT DISTINCT cf, host FROM x").fetchall() if h and cf]
    pvl_hosts, ipa_hosts = entity_hosts(pairs, ipa, links)
    fam = {k: pvl_hosts.get(k, set()) | ipa_hosts.get(k, set()) for k in set(pvl_hosts) | set(ipa_hosts)}
    targets = dns_targets(pairs, links, fam, typos)
    checked = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    statuses = lg.dns_many(targets)
    # controprova dei «non risolve» con un resolver pubblico (seconda origine), poi classificazione definitiva
    provisional = classify_pairs(pairs, links, pvl_hosts, ipa_hosts, typos, statuses)
    public = lg.dns_many(public_targets(provisional), workers=4, status=lg.dns_status_public)
    typed0 = classify_pairs(pairs, links, pvl_hosts, ipa_hosts, typos, statuses, public)
    # «vivo dell'ente» (piano W1-5, legacy-govit-0.4.1): IPA, link ok dal server (livello 1) o da casa (controprova)
    look = {h for _, h in typed0} | {t["correct_host"] for t in typed0.values() if t["correct_host"]}
    l1 = level1_hosts(a.level1, look)
    home = home_ok_hosts(a.countercheck, look)
    ok_counts = ok_counts_of(l1, home)
    typed, dropped = apply_alive_basis(typed0, ipa_hosts, ok_counts)
    d.execute("""CREATE TEMP TABLE bad(cf VARCHAR, host VARCHAR, defect VARCHAR, correct_host VARCHAR,
                 entity_cf VARCHAR, host_dns VARCHAR, host_dns_public VARCHAR, correct_host_dns VARCHAR,
                 evidence VARCHAR, alive_basis VARCHAR)""")
    d.executemany("INSERT INTO bad VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                  [(cf, h, t["defect"], t["correct_host"], t["entity_cf"], t["host_dns"], t["host_dns_public"],
                    t["correct_host_dns"], t["evidence"], t["alive_basis"]) for (cf, h), t in typed.items()])
    rows = _blank([dict(zip(DEFECT_COLUMNS, r)) for r in d.execute("""SELECT DISTINCT x.cf, x.cig, x.notice_id,
                x.published, x.field, x.link, x.host, bad.defect, bad.defect, bad.correct_host, bad.entity_cf,
                bad.host_dns, bad.host_dns_public, bad.correct_host_dns, bad.evidence, ?, bad.alive_basis
                FROM x JOIN bad USING (cf, host) ORDER BY 1, 2, 3, 5, 6""", [lg.METHOD]).fetchall()])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, DEFECT_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    prev_dns_path = a.previous_dns
    if prev_dns_path is None and a.previous:
        prev_dns_path = Path(a.previous).with_name(Path(a.previous).name.replace("link-defects", "link-dns"))
        if not prev_dns_path.exists():
            prev_dns_path = Path(a.previous).with_name(Path(a.previous).name.replace("link-defects", "link-hosts"))
    prev_dns = previous_dns(prev_dns_path)
    per_host = defaultdict(lambda: {"cigs": set(), "cfs": set(), "defect": "", "fix": "", "evidence": set(),
                                    "basis": set()})
    for r in rows:
        ph = per_host[r["host"]]
        if r["cig"]:
            ph["cigs"].add(r["cig"])
        ph["cfs"].add(r["cf"])
        ph["defect"], ph["fix"] = r["defect"], r["correct_host"]
        ph["evidence"].add(r["evidence"])
        ph["basis"].add(r["alive_basis"])
    name = a.out.name
    hosts_out = a.out.with_name(name.replace("link-defects", "link-hosts"))
    dns_out = a.out.with_name(name.replace("link-defects", "link-dns"))
    untyped_out = a.out.with_name(name.replace("link-defects", "link-untyped"))
    l1ok = lambda h: (l1.get(h) or Counter()).get("ok_reachable", 0)  # noqa: E731
    with open(hosts_out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(HOST_COLUMNS)
        for h in sorted(per_host):
            ph = per_host[h]
            fix = ph["fix"]
            w.writerow([h, ph["defect"], fix, int(statuses.get(h) == lg.DNS_OK), len(ph["cigs"]), len(ph["cfs"]),
                        statuses.get(h, ""), public.get(h, ""), statuses.get(fix, "") if fix else "",
                        "|".join(sorted(ph["evidence"])),
                        ";".join(f"{k}:{n}" for k, n in sorted(l1.get(h, Counter()).items())),
                        l1ok(fix) if fix else "", "|".join(sorted(b for b in ph["basis"] if b)),
                        home.get(h, 0), home.get(fix, 0) if fix else "", prev_dns.get(h, "")])
    with open(dns_out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(DNS_COLUMNS)
        for h in sorted(statuses):
            w.writerow([h, statuses[h], public.get(h, "")])
    # refusi scartati dalla regola del piano: senza tipo, con il motivo (prova per chi li rivede)
    d.execute("CREATE TEMP TABLE drop_(cf VARCHAR, host VARCHAR, correct_host VARCHAR, reason VARCHAR)")
    if dropped:
        d.executemany("INSERT INTO drop_ VALUES (?, ?, ?, ?)",
                      [(cf, h, t["correct_host"], t["reason"]) for (cf, h), t in dropped.items()])
    unt = d.execute("""SELECT host, correct_host, reason, count(DISTINCT nullif(x.cig, '')), count(DISTINCT x.cf),
                count(DISTINCT x.link) FROM x JOIN drop_ USING (cf, host) WHERE x.field = 'documenti_di_gara_link'
                GROUP BY 1, 2, 3 ORDER BY 4 DESC, 1""").fetchall()
    with open(untyped_out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(UNTYPED_COLUMNS + ["l1_host_outcomes", "l1_correct_host_ok", "home_host_ok", "home_correct_host_ok"])
        for h, fix, reason, cigs, cfs, urls in unt:
            w.writerow([h, fix, reason, cigs, cfs, urls,
                        ";".join(f"{k}:{n}" for k, n in sorted(l1.get(h, Counter()).items())), l1ok(fix),
                        home.get(h, 0), home.get(fix, 0)])
    doc = [r for r in rows if r["field"] == "documenti_di_gara_link"]
    govit = {h for _, h in pairs if lg.is_govit(h)}
    plain = sorted(h for h in govit if statuses.get(h) in lg.DNS_DEAD and not any(k[1] == h for k in typed0))
    unknown = sorted(h for h in targets if statuses.get(h) in lg.DNS_UNKNOWN)
    typo_doc = [r for r in doc if r["defect"] == lg.LINK_TYPO]
    typo_hosts = {r["host"] for r in typo_doc if r["evidence"] != lg.EVIDENCE_TYPO_LIST}
    summ = {"day": a.day, "method": lg.METHOD, "dns_checked": checked,
            "inputs": {"link_cig": _input(a.link_cig), "ipa": _input(a.ipa), "office_map": _input(OFFICE_MAP),
                       "typos": dict(_input(lg.TYPOS) or {}, rows=len(typos)), "level1": _input(a.level1),
                       "countercheck": {"path": _rel(a.countercheck), "exists": Path(a.countercheck).exists(),
                                        "hosts_home_ok": len(home)} if a.countercheck else None,
                       "previous_dns": _input(prev_dns_path) if prev_dns else None},
            "pairs": len(pairs), "hosts_govit": len(govit),
            "dns": {"queried": len(statuses), "by_status": dict(Counter(statuses.values())), "unknown_hosts": unknown,
                    "public": {"resolvers": list(lg.PUBLIC_RESOLVERS), "queried": len(public),
                               "by_status": dict(Counter(public.values())),
                               "disagree": sorted(h for h, s in public.items()
                                                  if statuses.get(h) in lg.DNS_DEAD and s not in lg.DNS_DEAD)},
                    "path": _rel(dns_out)},
            "hosts_by_type": dict(Counter(ph["defect"] for ph in per_host.values())),
            "cigs_by_type": {k: _cigs([r for r in rows if r["defect"] == k]) for k in lg.LINK_DEFECTS},
            "cigs_by_type_documents_link": {k: _cigs([r for r in doc if r["defect"] == k]) for k in lg.LINK_DEFECTS},
            "urls_by_type_documents_link": {k: len({r["link"] for r in doc if r["defect"] == k})
                                            for k in lg.LINK_DEFECTS},
            "rows_without_cig": sum(1 for r in rows if not r["cig"]),
            "cfs_by_type": {k: len({r["cf"] for r in rows if r["defect"] == k}) for k in lg.LINK_DEFECTS},
            "host_typo_documents_link": {
                "by_evidence": dict(Counter(r["evidence"] for r in typo_doc)),
                "by_alive_basis": dict(Counter(r["alive_basis"] for r in typo_doc)),
                "outside_govit": {"urls": len({r["link"] for r in typo_doc if not lg.is_govit(r["host"])}),
                                  "hosts": len({r["host"] for r in typo_doc if not lg.is_govit(r["host"])}),
                                  "cigs": _cigs([r for r in typo_doc if not lg.is_govit(r["host"])])},
                "previous_dns": {"hosts": len(typo_hosts),
                                 "dead_both": sum(1 for h in typo_hosts if prev_dns.get(h) in lg.DNS_DEAD),
                                 "not_dead_before": sorted(h for h in typo_hosts if h in prev_dns
                                                           and prev_dns[h] not in lg.DNS_DEAD),
                                 "not_checked_before": sum(1 for h in typo_hosts if h not in prev_dns)} if prev_dns
                else None},
            "untyped_www_variants": {"path": _rel(untyped_out),
                                     "by_reason": {reason: {"hosts": sum(1 for u in unt if u[2] == reason),
                                                            "cigs": sum(u[3] for u in unt if u[2] == reason)}
                                                   for reason in (UNTYPED_WAS_REACHABLE, UNTYPED_NO_BASIS)}},
            "govit_not_resolving_untyped": plain,
            "previous": compare_previous(rows, a.previous),
            "output": {"path": _rel(a.out), "sha256": sha256_file(a.out), "rows": len(rows),
                       "hosts": {"path": _rel(hosts_out), "sha256": sha256_file(hosts_out)}}}
    a.out.with_suffix(".json").write_text(json.dumps(summ, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summ.items() if k not in ("inputs",)}, ensure_ascii=False, indent=1))
    return 0


# --- destinatari (riusabili per future comunicazioni) -------------------------------------------------------

def read_defects(path: Path = PVL_OUT) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def target_of(cf: str, ipa: dict, links: dict) -> tuple[str, str]:
    """(CF dell'ente a cui si riferisce un CIG, ruolo): l'ente stesso se è in IPA o autonomo; l'ente di
    appartenenza per un'articolazione (anche di un corpo o di una forza armata)."""
    if cf in ipa:
        return cf, "self"
    lk = links.get(cf)
    if lk and lk.autonomy == ipa_offices.AUTONOMY_OFFICE:
        return lk.parent_cf, "parent_of_office"
    if lk and lk.autonomy == ipa_offices.AUTONOMY_AUTONOMOUS:
        return cf, "autonomous"
    return cf, "self_not_in_ipa"


COMMUNICATIONS_SUSPENDED = ("comunicazioni sospese: decisione dopo i risultati aggregati (Fabio, 1/12/2026 sera). "
                            "Il comando `drafts` è disattivato e non genera nulla.")


def cmd_drafts(a) -> int:
    print(COMMUNICATIONS_SUSPENDED, file=sys.stderr)
    return 2


def mim_sites(path: Path = MIM) -> dict[str, list[str]]:
    """{codice meccanografico: [host del sito]} dall'anagrafe MIM delle scuole statali (SITOWEBSCUOLA); per un
    istituto valgono anche i siti dichiarati dalle sue sedi (CODICEISTITUTORIFERIMENTO), prima quello della sede
    direttiva."""
    out: dict[str, list[str]] = defaultdict(list)
    if not path.exists():
        return out
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: r.get("INDICAZIONESEDEDIRETTIVO") != "SI")
    for r in rows:
        h = lg.host_of(r.get("SITOWEBSCUOLA") or "") if "." in (r.get("SITOWEBSCUOLA") or "") else ""
        for code in (r["CODICESCUOLA"], r["CODICEISTITUTORIFERIMENTO"]):
            if h and h not in out[code.upper()]:
                out[code.upper()].append(h)
    return out


def anac_sa_hosts(link_cig: Path, cfs: set[str]) -> dict[str, list[str]]:
    """{CF: [host di indirizzo_internet_sa]} dichiarati dall'ente stesso negli avvisi ANAC, i più usati prima."""
    import duckdb
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='3GB'")
    d.execute("CREATE TEMP TABLE c(cf VARCHAR)")
    d.executemany("INSERT INTO c VALUES (?)", [(c,) for c in cfs])
    rows = d.execute(f"""SELECT cf_sa, {HOST_SQL.format(c='indirizzo_internet_sa')} h, count(*) n
        FROM read_csv('{link_cig}', header=true, all_varchar=true) JOIN c ON c.cf = cf_sa
        GROUP BY 1, 2 ORDER BY 1, 3 DESC, 2""").fetchall()
    out: dict[str, list[str]] = defaultdict(list)
    for cf, h, _ in rows:
        if h and "." in h:
            out[cf].append(h)
    return out


def cmd_ipa_successors(a) -> int:
    """Sostituti dei siti «non trovati» da fonti ufficiali (decisione di Fabio, 1/12 sera): per le scuole il sito
    dell'anagrafe MIM (SITOWEBSCUOLA per codice meccanografico), per gli altri l'`indirizzo_internet_sa` che l'ente
    dichiara negli avvisi ANAC. Ogni sito si conferma sulla pagina con la stessa regola (CF, codice meccanografico,
    denominazione), una pagina per host, ≥5 s tra richieste allo stesso host."""
    with open(IPA_OUT, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    todo = [r for r in rows if r["status"] == lg.STATUS_NOT_FOUND]
    mim = mim_sites()
    sa = anac_sa_hosts(a.link_cig, {r["cf"] for r in todo})
    cand = {}
    for r in todo:
        hs = [("mim_anagrafe", h) for h in mim.get(lg.school_code(r["ipa_code"]), [])]
        hs += [("anac_indirizzo_internet_sa", h) for h in sa.get(r["cf"], [])]
        seen, out = set(), []
        for src, h in hs:
            if h != r["declared_host"] and h.removeprefix("www.") not in seen:
                seen.add(h.removeprefix("www."))
                out.append((src, h))
        cand[r["cf"]] = out[:4]
    alive = lg.resolve_many({h for v in cand.values() for _, h in v})

    def work(r):
        for src, h in cand[r["cf"]]:
            if not alive.get(h):
                continue
            url, text = fetch_home(h)
            ev = lg.confirm(text, r["cf"], r["name"], r["ipa_code"]) if text else ""
            if ev:
                return r["cf"], {"successor": h, "evidence": ev, "checked_url": url, "successor_source": src}
        return r["cf"], None
    with ThreadPoolExecutor(max_workers=4) as ex:
        found = dict(ex.map(work, todo))
    n = Counter()
    for r in rows:
        f = found.get(r["cf"]) if r["status"] == lg.STATUS_NOT_FOUND else None
        if f:
            r.update(f, status=lg.STATUS_REPLACED,
                     note=lg.LABELS[lg.STATUS_REPLACED].format(successor=f["successor"]))
            n[f["successor_source"]] += 1
        r.setdefault("successor_source", "")
    with open(IPA_OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, IPA_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    summ = json.loads(IPA_OUT.with_suffix(".json").read_text(encoding="utf-8"))
    summ["by_status"] = dict(Counter(r["status"] for r in rows))
    summ["replaced_by_source"] = dict(Counter(r["successor_source"] for r in rows if r["status"] == lg.STATUS_REPLACED))
    summ["replaced_by_evidence"] = dict(Counter(r["evidence"] for r in rows if r["status"] == lg.STATUS_REPLACED))
    summ["official_sources"] = {"mim_anagrafe": {"path": str(MIM.relative_to(ROOT)), "sha256": sha256_file(MIM)},
                                "anac_indirizzo_internet_sa": {"path": str(a.link_cig)}}
    summ["output"] = {"path": str(IPA_OUT.relative_to(ROOT)), "sha256": sha256_file(IPA_OUT)}
    IPA_OUT.with_suffix(".json").write_text(json.dumps(summ, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{sum(n.values())} sostituti trovati su {len(todo)} siti non trovati: {dict(n)}")
    return 0


def cmd_pvl_successors(a) -> int:
    """Per ogni host .gov.it morto della PVL e ogni ente che lo usa (ente IPA, o ente di appartenenza di
    un'articolazione): sito sostitutivo confermato sulla pagina, come per il lato IPA. Prima si riusa il lato IPA
    (stesso host o stesso ente), poi si provano i candidati (una pagina per host, ≥5 s)."""
    ipa = read_ipa(a.ipa)
    links = ipa_offices.load_map(OFFICE_MAP)
    by_host, by_cf = {}, {}
    if IPA_OUT.exists():
        with open(IPA_OUT, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["successor"]:
                    for v in lg.variants(r["declared_host"]):
                        by_host[v] = r["successor"]
                    by_cf[r["cf"]] = r["successor"]
    pairs = sorted({(r["host"], target_of(r["cf"], ipa, links)[0]) for r in read_defects(a.defects)
                    if r["defect"] in (lg.LINK_LEGACY, lg.LINK_TYPO)})
    cands = {c for h, _ in pairs for x in lg.candidates(h, False) for c in (x, "www." + x)}
    alive = lg.resolve_many(cands)
    out = []
    for h, cf in pairs:
        e = ipa.get(cf) or {}
        if h in by_host:
            out.append({"host": h, "cf": cf, "successor": by_host[h], "evidence": "ipa_side", "checked_url": ""})
            continue
        s = find_successor(h, cf, e.get("name", ""), e.get("ipa_code", ""),
                           e.get("category") == lg.SCHOOL_CATEGORY, alive) if e else {"successor": ""}
        if s["successor"]:
            out.append({"host": h, "cf": cf, "successor": s["successor"], "evidence": s["evidence"],
                        "checked_url": s["checked_url"]})
        elif cf in by_cf:  # l'ente ha un sito nuovo confermato: si indica quello
            out.append({"host": h, "cf": cf, "successor": by_cf[cf], "evidence": "ipa_side_entity",
                        "checked_url": ""})
    with open(SUCC_OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["host", "cf", "successor", "evidence", "checked_url"], lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} sostituti su {len(pairs)} coppie host-ente -> {SUCC_OUT}")
    return 0


def cmd_at_entities(a) -> int:
    """Elenco per `map.py build` dei siti sostitutivi confermati (mappa AT sul sito nuovo)."""
    with open(IPA_OUT, encoding="utf-8") as f:
        ents = [{"entity_id": r["cf"], "name": r["name"], "home_url": r["checked_url"] or f"https://{r['successor']}/",
                 "l190_url": ""} for r in csv.DictReader(f) if r["status"] == lg.STATUS_REPLACED]
    out = L / "at-map" / f"legacy-govit-entities-{DAY}.json"
    out.write_text(json.dumps(ents, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(ents)} enti -> {out}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["ipa", "ipa-successors", "pvl", "pvl-successors", "drafts", "at-entities"])
    ap.add_argument("--ipa", type=Path, default=IPA_DUMP)
    ap.add_argument("--link-cig", type=Path, default=LINK_CIG)
    ap.add_argument("--defects", type=Path, default=PVL_OUT)  # pvl-successors: elenco letto
    ap.add_argument("--out", type=Path)
    ap.add_argument("--day", default=time.strftime("%Y-%m-%d"),
                    help="pvl: giorno dell'elenco (nome dei file), di default oggi (ora locale del server, come gli "
                         "elenchi del 1/12); l'ora UTC del controllo DNS sta nel .json (dns_checked)")
    ap.add_argument("--previous", type=Path, help="pvl: elenco precedente da confrontare (di default l'ultimo "
                                                    "link-defects-*.csv prima di --out)")
    ap.add_argument("--previous-dns", type=Path, help="pvl: fotografia DNS precedente (link-dns-*.csv o "
                                                        "link-hosts-*.csv della 0.4), di default quella di --previous")
    ap.add_argument("--force", action="store_true", help="pvl: riscrive un elenco datato che esiste già")
    ap.add_argument("--level1", type=Path, default=LEVEL1, help="pvl: esiti del livello 1 (base server_ok)")
    ap.add_argument("--countercheck", type=Path, default=COUNTERCHECK, help="pvl: controprova da casa (base home_ok)")
    a = ap.parse_args(argv)
    if a.cmd == "ipa":
        a.out = a.out or IPA_OUT
        return cmd_ipa(a)
    if a.cmd == "pvl":
        a.out = a.out or PVL_DIR / f"link-defects-{a.day}.csv"
        a.previous = a.previous or latest_previous(a.out)
        return cmd_pvl(a)
    if a.cmd == "ipa-successors":
        return cmd_ipa_successors(a)
    if a.cmd == "pvl-successors":
        return cmd_pvl_successors(a)
    if a.cmd == "drafts":
        return cmd_drafts(a)
    return cmd_at_entities(a)


if __name__ == "__main__":
    sys.exit(main())
