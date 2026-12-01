"""Domini .gov.it scaduti e host interni: lato IPA, lato PVL e bozze di segnalazione (decisione di Fabio, 1/12/2026).

    .venv/bin/python tools/legacy_govit.py ipa     # siti IPA .gov.it che non risolvono, sostituti confermati
    .venv/bin/python tools/legacy_govit.py pvl     # link PVL a .gov.it morti o a host interni, per CIG
    .venv/bin/python tools/legacy_govit.py pvl-successors  # sito sostitutivo dei .gov.it morti della PVL
    .venv/bin/python tools/legacy_govit.py drafts  # bozze per l'RPCT (NON si inviano), solo link PVL sbagliati
    .venv/bin/python tools/legacy_govit.py at-entities  # elenco per map.py build sui siti sostitutivi

Uscite (in lavoro/, fuori dal repo pubblico):
  lavoro/ipa/legacy-govit-2026-12-01.csv (+ .json)          lato IPA, un ente per riga
  lavoro/pvl-govit/link-defects-2026-12-01.csv (+ hosts, .json)  lato PVL, un (CF, CIG, link) per riga
  lavoro/notifiche-pvl-govit-2026-12/                        bozze .txt e index.csv (contengono PEC: non pubblicare)

Regole del metodo: visibilita_pa/registry/legacy_govit.py e METODO.md «Domini .gov.it scaduti». Rete: una
risoluzione DNS per host; per i candidati sostitutivi una pagina per host (≥5 s tra richieste allo stesso host),
UA del progetto, nessun login. Le segnalazioni le prepara questo script ma non le invia nessuno: decide Fabio.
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
DRAFTS = L / "notifiche-pvl-govit-2026-12"
PACE = 5.5

IPA_COLUMNS = ["cf", "ipa_code", "name", "category", "declared_site", "declared_host", "status", "successor",
               "evidence", "checked_url", "note"]
DEFECT_COLUMNS = ["cf", "cig", "notice_id", "published", "field", "link", "host", "defect"]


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
                    "note": lg.LABELS[st].format(successor=s["successor"]) if st in lg.LABELS else ""})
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


def cmd_pvl(a) -> int:
    import duckdb
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='3GB'")
    src = f"read_csv('{a.link_cig}', header=true, all_varchar=true)"
    hosts = [h for (h,) in d.execute(f"""
        SELECT DISTINCT h FROM (SELECT {HOST_SQL.format(c='documenti_di_gara_link')} h FROM {src}
                                UNION SELECT {HOST_SQL.format(c='indirizzo_internet_sa')} FROM {src})
        WHERE h LIKE '%.gov.it' OR h LIKE '%.int.%' OR h LIKE '%-val.%' OR h LIKE 'redazione-%'
           OR h LIKE '%.redazione-%'""").fetchall() if h]
    govit = [h for h in hosts if lg.is_govit(h)]
    alive = lg.resolve_many({v for h in govit for v in lg.variants(h)})
    defect = {}
    for h in hosts:
        if lg.internal_host(h):
            defect[h] = lg.LINK_INTERNAL
        elif lg.dead_domain(h, alive):
            defect[h] = lg.LINK_LEGACY
    d.execute("CREATE TEMP TABLE bad(host VARCHAR, defect VARCHAR)")
    d.executemany("INSERT INTO bad VALUES (?, ?)", list(defect.items()))
    rows = d.execute(f"""
        WITH x AS (
          SELECT cf_sa cf, cig, id_avviso notice_id, data_pubblicazione published, 'documenti_di_gara_link' field,
                 trim(documenti_di_gara_link) link, {HOST_SQL.format(c='documenti_di_gara_link')} host FROM {src}
          UNION ALL
          SELECT cf_sa, cig, id_avviso, data_pubblicazione, 'indirizzo_internet_sa',
                 trim(indirizzo_internet_sa), {HOST_SQL.format(c='indirizzo_internet_sa')} FROM {src})
        SELECT DISTINCT x.cf, x.cig, x.notice_id, x.published, x.field, x.link, x.host, bad.defect
        FROM x JOIN bad USING (host) ORDER BY 1, 2, 3, 5""").fetchall()
    PVL_DIR.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(DEFECT_COLUMNS)
        w.writerows(rows)
    per_host = defaultdict(lambda: {"cigs": set(), "cfs": set()})
    for cf, cig, _, _, _, _, h, _ in rows:
        per_host[h]["cigs"].add(cig)
        per_host[h]["cfs"].add(cf)
    with open(HOSTS_OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["host", "defect", "resolves", "cigs", "cfs"])
        for h in sorted(defect):
            w.writerow([h, defect[h], int(bool(alive.get(h))), len(per_host[h]["cigs"]), len(per_host[h]["cfs"])])
    summ = {"day": DAY, "link_cig": {"path": str(a.link_cig), "sha256": sha256_file(a.link_cig)},
            "hosts_govit": len(govit), "hosts_govit_dead": sum(1 for h in govit if lg.dead_domain(h, alive)),
            "hosts_govit_typo_variant_alive": sum(1 for h in govit if not alive.get(h)
                                                  and not lg.dead_domain(h, alive)),
            "hosts_by_defect": dict(Counter(defect.values())),
            "cigs_by_defect": {k: len({r[1] for r in rows if r[7] == k}) for k in lg.LINK_DEFECTS},
            "cfs_by_defect": {k: len({r[0] for r in rows if r[7] == k}) for k in lg.LINK_DEFECTS},
            "output": {"path": str(a.out.relative_to(ROOT)), "sha256": sha256_file(a.out), "rows": len(rows)}}
    a.out.with_suffix(".json").write_text(json.dumps(summ, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summ, ensure_ascii=False, indent=1))
    return 0


# --- bozze di segnalazione ---------------------------------------------------------------------------------

def read_defects(path: Path = PVL_OUT) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def target_of(cf: str, ipa: dict, links: dict) -> tuple[str, str]:
    """(CF da segnalare, ruolo): l'ente stesso se è in IPA o autonomo; l'ente di appartenenza per un'articolazione
    (decisione 1/12/2026)."""
    if cf in ipa:
        return cf, "self"
    lk = links.get(cf)
    if lk and lk.autonomy == ipa_offices.AUTONOMY_OFFICE:
        return lk.parent_cf, "parent_of_office"
    if lk and lk.autonomy == ipa_offices.AUTONOMY_AUTONOMOUS:
        return cf, "autonomous"
    return cf, "self_not_in_ipa"


ROLE_TEXT = {
    "self": "",
    "parent_of_office": ("I CIG sono stati acquisiti da uffici di codesta amministrazione con codice fiscale proprio "
                         "({offices}); la segnalazione è indirizzata a codesta amministrazione, di cui gli uffici "
                         "fanno parte secondo l'Indice dei domicili digitali (IPA, unità organizzative SFE)."),
    "autonomous": ("L'ente ha sito e sezione «Amministrazione trasparente» propri ed è considerato ente autonomo, "
                   "collegato a {parent}."),
    "self_not_in_ipa": "L'ente non risulta iscritto nell'Indice dei domicili digitali (IPA).",
}
LEGAL = ("Ai sensi dell'art. 85, comma 4, del d.lgs. 31 marzo 2023, n. 36, dopo la pubblicazione nella Banca dati "
         "nazionale dei contratti pubblici le stazioni appaltanti rendono accessibili i documenti di gara attraverso "
         "il collegamento ipertestuale comunicato alla Banca dati, garantendone l'accesso e la disponibilità fino al "
         "completamento della procedura e all'esecuzione del contratto; per i contratti sotto soglia l'art. 50, "
         "commi 8 e 9, rinvia alle medesime modalità. L'art. 27, comma 3, richiede che la documentazione sia "
         "costantemente accessibile attraverso il collegamento con la Banca dati, e la delibera ANAC n. 263/2023 "
         "(art. 6.2) ribadisce la regola.")


def draft_text(t: dict) -> str:
    lines = [
        "BOZZA — NON INVIATA",
        "",
        f"A: {t['pec'] or '[PEC non presente in IPA: da reperire]'}",
        f"Oggetto: Pubblicità a valore legale — collegamenti ai documenti di gara non raggiungibili ({t['name']})",
        "",
        "Al Responsabile della prevenzione della corruzione e della trasparenza",
        f"{t['name']} (C.F. {t['cf']})",
        "",
        "Nell'ambito di un monitoraggio indipendente della pubblicità a valore legale dei contratti pubblici "
        "(Transparency Monitor), segnaliamo che per i CIG elencati sotto il collegamento ai documenti di gara "
        "comunicato alla Banca dati nazionale dei contratti pubblici (BDNCP) punta a un indirizzo che il pubblico "
        "non può raggiungere.",
    ]
    role = ROLE_TEXT[t["role"]].format(offices=", ".join(t["source_cfs"]), parent=t.get("parent_name") or "")
    if role:
        lines += ["", role]
    if t.get("pec_note"):
        lines += ["", t["pec_note"]]
    lines += ["", "Collegamenti da correggere:"]
    for h, info in sorted(t["hosts"].items()):
        why = ("il dominio non esiste più (il nome non risolve nel DNS)" if info["defect"] == lg.LINK_LEGACY
               else "è un host interno o di collaudo, non accessibile dall'esterno")
        fix = (f" Il sito attuale risulta {info['successor']}: il collegamento va sostituito con l'indirizzo "
               f"corrispondente su quel sito." if info.get("successor") else
               " Il collegamento va sostituito con l'indirizzo pubblico dei documenti di gara.")
        lines.append(f"- {h}: {why}.{fix} CIG interessati: {len(info['cigs'])}.")
    lines += ["", "Riferimenti normativi:", LEGAL, "",
              "Chiediamo di aggiornare i collegamenti nella BDNCP (tramite la piattaforma di approvvigionamento "
              "digitale utilizzata) o di rendere di nuovo accessibili i documenti agli indirizzi comunicati.",
              "", "Elenco dei CIG e degli avvisi (CIG; id avviso; data di pubblicazione; collegamento comunicato):"]
    for r in sorted(t["rows"], key=lambda r: (r["published"], r["cig"])):
        lines.append(f"- {r['cig']}; {r['notice_id']}; {(r['published'] or '')[:10]}; {r['link']}")
    lines += ["", "Distinti saluti.", "", "[firma del progetto]", ""]
    return "\n".join(lines)


def cmd_drafts(a) -> int:
    ipa = read_ipa(a.ipa)
    links = ipa_offices.load_map(OFFICE_MAP)
    succ = {}
    if SUCC_OUT.exists():
        with open(SUCC_OUT, encoding="utf-8") as f:
            succ = {(r["host"], r["cf"]): r["successor"] for r in csv.DictReader(f)}
    l0 = {}
    if LEVEL0.exists():
        with open(LEVEL0, encoding="utf-8") as f:
            l0 = {r["entity_id"]: r["entity_name"].strip() for r in csv.DictReader(f)}
    targets: dict[str, dict] = {}
    for r in read_defects(a.defects):
        if r["field"] != "documenti_di_gara_link":
            continue  # si segnala solo il collegamento ai documenti di gara (art. 85 c.4)
        tcf, role = target_of(r["cf"], ipa, links)
        e = ipa.get(tcf) or {}
        lk = links.get(r["cf"])
        pec, pec_note = e.get("pec", ""), ""
        if not pec and lk and lk.autonomy == ipa_offices.AUTONOMY_AUTONOMOUS and ipa.get(lk.parent_cf, {}).get("pec"):
            # ente autonomo fuori da IPA: si scrive alla PEC dell'ente collegato, e la bozza lo dice
            pec = ipa[lk.parent_cf]["pec"]
            pec_note = (f"La presente è inviata alla PEC di {lk.parent_name}, ente a cui l'ufficio è collegato, perché "
                        f"l'ufficio non ha un domicilio digitale proprio nell'Indice IPA; si chiede di inoltrarla al "
                        f"Responsabile competente.")
        t = targets.setdefault(tcf, {"cf": tcf, "name": e.get("name") or l0.get(tcf) or tcf, "pec": pec,
                                     "pec_note": pec_note, "role": role,
                                     "parent_name": lk.parent_name if lk else "",
                                     "source_cfs": set(), "hosts": {}, "rows": [], "cigs": set()})
        t["source_cfs"].add(r["cf"])
        h = t["hosts"].setdefault(r["host"], {"defect": r["defect"], "cigs": set(),
                                              "successor": succ.get((r["host"], tcf), "")})
        h["cigs"].add(r["cig"])
        t["cigs"].add(r["cig"])
        t["rows"].append(r)
    DRAFTS.mkdir(parents=True, exist_ok=True)
    for old in DRAFTS.glob("*.txt"):
        old.unlink()
    index = []
    for tcf, t in sorted(targets.items()):
        t["source_cfs"] = sorted(t["source_cfs"] - ({tcf} if t["role"] != "parent_of_office" else set()))
        (DRAFTS / f"{tcf}.txt").write_text(draft_text(t), encoding="utf-8")
        index.append({"cf": tcf, "entity_name": t["name"], "pec": t["pec"], "n_cig": len(t["cigs"]),
                      "wrong_hosts": ";".join(sorted(t["hosts"])),
                      "suggested_fix": ";".join(f"{h}->{i['successor']}" for h, i in sorted(t["hosts"].items())
                                                if i["successor"]),
                      "notified_as": t["role"], "source_cfs": ";".join(t["source_cfs"])})
    with open(DRAFTS / "index.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["cf", "entity_name", "pec", "n_cig", "wrong_hosts", "suggested_fix", "notified_as",
                               "source_cfs"], lineterminator="\n")
        w.writeheader()
        w.writerows(index)
    (DRAFTS / "README.txt").write_text(
        "Bozze di segnalazione all'RPCT per collegamenti PVL a domini .gov.it scaduti o a host interni.\n"
        "NON INVIATE. Generate da tools/legacy_govit.py drafts; contengono le PEC degli enti (pubbliche) ma restano\n"
        "fuori dal repository pubblico (lavoro/ è in .gitignore). L'invio lo decide Fabio.\n", encoding="utf-8")
    print(f"{len(index)} bozze in {DRAFTS}; per ruolo {dict(Counter(i['notified_as'] for i in index))}; "
          f"senza PEC {sum(1 for i in index if not i['pec'])}; CIG {sum(i['n_cig'] for i in index)}")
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
                    if r["defect"] == lg.LINK_LEGACY})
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
    ap.add_argument("cmd", choices=["ipa", "pvl", "pvl-successors", "drafts", "at-entities"])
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
    if a.cmd == "pvl-successors":
        return cmd_pvl_successors(a)
    if a.cmd == "drafts":
        return cmd_drafts(a)
    return cmd_at_entities(a)


if __name__ == "__main__":
    sys.exit(main())
