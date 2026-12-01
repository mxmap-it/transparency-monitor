"""Domini .gov.it scaduti e host interni: lato IPA, lato PVL e bozze di segnalazione (decisione di Fabio, 1/12/2026).

    .venv/bin/python tools/legacy_govit.py ipa     # siti IPA .gov.it che non risolvono, sostituti confermati
    .venv/bin/python tools/legacy_govit.py pvl     # link PVL a .gov.it morti o a host interni, per CIG
    .venv/bin/python tools/legacy_govit.py pvl-successors  # sito sostitutivo dei .gov.it morti della PVL
    .venv/bin/python tools/legacy_govit.py ipa-successors  # sostituti da fonti ufficiali (MIM, avvisi ANAC)
    .venv/bin/python tools/legacy_govit.py drafts  # DISATTIVATO: comunicazioni sospese
    .venv/bin/python tools/legacy_govit.py at-entities  # elenco per map.py build sui siti sostitutivi

Uscite (in lavoro/, fuori dal repo pubblico):
  lavoro/ipa/legacy-govit-2026-12-01.csv (+ .json)          lato IPA, un ente per riga
  lavoro/pvl-govit/link-defects-2026-12-01.csv (+ hosts, .json)  lato PVL, un (CF, CIG, link) per riga

Regole del metodo: visibilita_pa/registry/legacy_govit.py e METODO.md «Domini .gov.it scaduti». Rete: una
risoluzione DNS per host; per i candidati sostitutivi una pagina per host (≥5 s tra richieste allo stesso host),
UA del progetto, nessun login. Comunicazioni sospese: decisione dopo i risultati aggregati.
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
# `defect` (storico) e `violation_type` (stabile, per notifiche ed esposti) hanno lo stesso codice
DEFECT_COLUMNS = ["cf", "cig", "notice_id", "published", "field", "link", "host", "defect", "violation_type",
                  "correct_host"]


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
            r = requests.get(f"{scheme}://{host}/", headers={"User-Agent": UA_BOT}, timeout=25, allow_redirects=True)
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


def cmd_ipa(a) -> int:
    ipa = read_ipa(a.ipa)
    rows = []
    for cf, e in ipa.items():
        h = lg.host_of(e["site"])
        if lg.is_govit(h) and e["category"] not in lg.CENTRAL_CATEGORIES:
            rows.append((cf, e, h))
    alive = lg.resolve_many({v for _, _, h in rows for v in lg.variants(h)})
    dead = [(cf, e, h) for cf, e, h in rows if lg.dead_domain(h, alive)]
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
            st, s = lg.STATUS_RESOLVES, {"successor": "", "evidence": "", "checked_url": ""}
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
    summ = {"day": DAY, "ipa_dump": {"path": str(a.ipa.relative_to(ROOT)), "sha256": sha256_file(a.ipa)},
            "central_categories": sorted(lg.CENTRAL_CATEGORIES), "declared_govit_non_central": len(out),
            "by_status": dict(Counter(r["status"] for r in out)),
            "dead_by_category": dict(Counter(r["category"] for r in out if r["status"] != lg.STATUS_RESOLVES)),
            "replaced_by_evidence": dict(Counter(r["evidence"] for r in out if r["status"] == lg.STATUS_REPLACED)),
            "output": {"path": str(a.out.relative_to(ROOT)), "sha256": sha256_file(a.out)}}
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


def cmd_pvl(a) -> int:
    import duckdb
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
    pairs = d.execute("""SELECT DISTINCT cf, host FROM x WHERE host LIKE '%gov.it' OR host LIKE '%.int.%'
        OR host LIKE '%-val.%' OR host LIKE 'redazione-%' OR host LIKE '%.redazione-%' OR host LIKE '%,%'
        OR host LIKE 'ww.%' OR host LIKE 'wwww.%' OR host LIKE 'www-%' OR host LIKE '%editing%'
        OR host LIKE '%cms-prod%' OR host LIKE '%intranet.%'""").fetchall()
    pairs = [(cf, h) for cf, h in pairs if h]
    govit = {h for _, h in pairs if lg.is_govit(h)}
    alive = lg.resolve_many({v for h in govit for v in lg.variants(h)} | set(typos.values()))
    fam_hosts: dict[str, set] = defaultdict(set)  # host usati dallo stesso ente aggregato
    for cf, h in pairs:
        fam_hosts[head_of(cf, links)].add(h)
    for cf, e in ipa.items():
        if e["site"]:
            fam_hosts[cf].add(lg.host_of(e["site"]))
    typed = {}
    for cf, h in pairs:
        kind, fix = lg.classify_link_host(h, alive, fam_hosts[head_of(cf, links)], typos)
        if kind:
            typed[(cf, h)] = (kind, fix)
    d.execute("CREATE TEMP TABLE bad(cf VARCHAR, host VARCHAR, defect VARCHAR, correct_host VARCHAR)")
    d.executemany("INSERT INTO bad VALUES (?, ?, ?, ?)", [(cf, h, k, f) for (cf, h), (k, f) in typed.items()])
    rows = d.execute("""SELECT DISTINCT x.cf, x.cig, x.notice_id, x.published, x.field, x.link, x.host, bad.defect,
                               bad.defect, bad.correct_host
        FROM x JOIN bad USING (cf, host) ORDER BY 1, 2, 3, 5""").fetchall()
    PVL_DIR.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(DEFECT_COLUMNS)
        w.writerows(rows)
    per_host = defaultdict(lambda: {"cigs": set(), "cfs": set(), "defect": "", "fix": ""})
    for cf, cig, _, _, field, _, h, k, _, fix in rows:
        ph = per_host[h]
        ph["cigs"].add(cig)
        ph["cfs"].add(cf)
        ph["defect"], ph["fix"] = k, fix
    with open(HOSTS_OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["host", "violation_type", "correct_host", "resolves", "cigs", "cfs"])
        for h in sorted(per_host):
            ph = per_host[h]
            w.writerow([h, ph["defect"], ph["fix"], int(bool(alive.get(h))), len(ph["cigs"]), len(ph["cfs"])])
    doc = [r for r in rows if r[4] == "documenti_di_gara_link"]
    plain = sorted(h for h in govit if not alive.get(h) and not any(k[1] == h for k in typed))
    summ = {"day": DAY, "method": "legacy-govit-0.2",
            "link_cig": {"path": str(a.link_cig), "sha256": sha256_file(a.link_cig)},
            "typos": {"path": str(lg.TYPOS.relative_to(ROOT)), "sha256": sha256_file(lg.TYPOS), "rows": len(typos)},
            "hosts_govit": len(govit),
            "hosts_by_type": dict(Counter(ph["defect"] for ph in per_host.values())),
            "cigs_by_type": {k: len({r[1] for r in rows if r[7] == k}) for k in lg.LINK_DEFECTS},
            "cigs_by_type_documents_link": {k: len({r[1] for r in doc if r[7] == k}) for k in lg.LINK_DEFECTS},
            "cfs_by_type": {k: len({r[0] for r in rows if r[7] == k}) for k in lg.LINK_DEFECTS},
            "govit_not_resolving_untyped": plain,
            "output": {"path": str(a.out.relative_to(ROOT)), "sha256": sha256_file(a.out), "rows": len(rows)}}
    a.out.with_suffix(".json").write_text(json.dumps(summ, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summ.items() if k != "link_cig"}, ensure_ascii=False, indent=1))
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
    ap.add_argument("--defects", type=Path, default=PVL_OUT)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "ipa":
        a.out = a.out or IPA_OUT
        return cmd_ipa(a)
    if a.cmd == "pvl":
        a.out = a.out or PVL_OUT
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
