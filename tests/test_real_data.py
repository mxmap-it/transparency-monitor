"""tools/make_real_data.py + dashboards/build.py sui dati veri (R1.4): input sintetici piccoli."""
import csv
import gzip
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import make_real_data as mr  # noqa: E402

from visibilita_pa.dashboards import build  # noqa: E402
from visibilita_pa.products.pvl.dedup import url_id  # noqa: E402

ALL_INDEXABLE = {i: "indexable" for i in ("tutti (*)", "Googlebot", "Bingbot")}
ROBOTS_BLOCKED = {i: "blocked_robots_section" for i in ("tutti (*)", "Googlebot", "Bingbot")}


def section(host, ixv, **extra):
    return {"resource_id": host, "kind": "at_section", "host": host, "url": f"https://{host}/at",
            "discovered_via": "pvl_link", "accessibility": "ok_reachable", "indexability": ixv,
            "evidence": {"origin_id": "server", "ts": "2026-11-18T10:00:00Z"}, **extra}


# --- unità ------------------------------------------------------------------------------------------

def test_not_measured_is_unknown_never_violation():
    at = mr.at_entity(None, "www.comune.x.it")
    assert at["status"] == "at_not_measured"
    assert mr.confidence.level(at["signals"]) == "unknown"
    assert not build.at_bad({"at": {"status": at["status"]}})


def test_worst_live_section_decides_and_levels_are_derived():
    doc = {"updated": "2026-11-18T10:00:00Z",
           "resources": [section("www.comune.x.it", ALL_INDEXABLE), section("trasparenza-pa.net", ROBOTS_BLOCKED)]}
    at = mr.at_entity(doc, "www.comune.x.it")
    assert at["status"] == "at_not_indexable" and at["platform"] == "trasparenza-pa.net"
    assert mr.confidence.level(at["signals"]) == "measured"  # un solo passaggio dal server
    assert [r["relation"] for r in at["resources"]] == ["own_site", "trasparenza-pa.net"]
    assert build.at_bad({"at": {"status": at["status"]}})


def test_datacenter_blocked_section_is_distinct_and_confirmed():
    r = section("albo.example.it", ROBOTS_BLOCKED, residential={"access_scope": "datacenter_blocked"})
    r["evidence"]["active_block"] = "blocked_waf_ip"
    at = mr.at_entity({"resources": [r]}, "www.comune.y.it")
    assert at["status"] == "at_datacenter_blocked"
    assert mr.confidence.level(at["signals"]) == "confirmed"


def test_waf_ip_without_countercheck_is_candidate():
    v = {i: "blocked_waf_ip" for i in ("tutti (*)", "Googlebot", "Bingbot")}
    at = mr.at_entity({"resources": [section("www.z.it", v)]}, "www.z.it")
    assert at["status"] == "at_browser_only"
    assert mr.confidence.level(at["signals"]) == "candidate"


@pytest.mark.parametrize("args,expected", [
    (("timeout", "C3", "confirmed (3 days)", ""), "ko_confirmed"),
    (("timeout", "C3", "confirmed (3 days)", "datacenter_blocked"), "datacenter_blocked"),
    (("timeout", "C3", "confirmed (3 days)", "recovered"), "ok"),
    (("timeout", "C3", "confirmed (3 days)", "blocked_everywhere"), "ko_confirmed"),
    (("http_not_found", "C3", "", ""), "ko_pending"),          # solo `confirmed` vale come KO
    (("http_4xx", "C3", "not_reproduced", ""), "ok"),
    (("network_disagreement", "", "confirmed (3 days)", ""), "unknown"),
    (("ok_reachable", "", "", ""), "ok"),
])
def test_url_state(args, expected):
    assert mr.url_state(*args) == expected


def test_pvl_link_counts_worst_state_per_cig_and_perimeter():
    a, b = "https://gare.x.it/1", "https://gare.x.it/2"
    states = {url_id(a): "ko_confirmed", url_id(b): "ok"}
    hosts = {url_id(a): "gare.x.it", url_id(b): "gare.x.it"}
    rows = [("E1", "C1", a), ("E1", "C1", b), ("E1", "C2", b), ("E1", "C3", "https://altro.it/x"),
            ("OUT", "C9", a)]
    by_ent, by_host = mr.pvl_link_counts(rows, states, hosts, {"E1"})
    assert by_ent["E1"] == Counter({"ko_confirmed": 1, "ok": 1, "not_sampled": 1})
    assert "OUT" not in by_ent
    assert by_host["gare.x.it"]["ko_confirmed"] == 1


def test_pvl_block_generic_unmeasured_and_tally():
    l0 = {"cigs": "10", "C1bis_no_pvl_notice": "2", "C1_no_link": "1", "ok_has_link": "6"}
    p, t = mr.pvl_block(l0, Counter({"ko_confirmed": 2, "datacenter_blocked": 1, "ok": 3}))
    assert p["generic"] is None and p["unreachable"] == 2 and p["datacenter_blocked"] == 1
    assert build.pvl_viol(p) == 2 + 1 + 2  # C1-bis + C1 + KO confermati; mai i bloccati ai datacenter
    assert t == {"confirmed": 2, "measured": 3, "candidate": 0, "unknown": 0}


def test_provider():
    assert mr.provider("trasparenza.comune.x.it", "www.comune.x.it") == "own_site"
    assert mr.provider("www.trasparenza-pa.net", "www.comune.x.it") == "trasparenza-pa.net"
    assert mr.provider("x.halleyweb.com", "") == "halleyweb.com"


def test_region_new_sardinian_provinces():
    assert mr.region_of("115045") == "Sardegna"
    assert mr.region_of("058091") == "Lazio"


# --- dal capo alla coda -----------------------------------------------------------------------------

def _write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


@pytest.fixture
def sources(tmp_path):
    import duckdb
    s = tmp_path / "src"
    s.mkdir()
    _write_csv(s / "perimeter.csv", ["cf", "name", "cls", "perimeter", "defect", "ipa_site", "site_changed"],
               [["00000000001", "Comune di Alfa", "in_ipa", "in", "", "www.comune.alfa.it", ""],
                ["00000000002", "Comune di Beta", "in_ipa", "in", "", "www.comune.beta.it", ""],
                ["00000000003", "Scuola Gamma", "in_ipa", "in", "", "www.gamma.edu.it", ""],
                ["00000000009", "Fuori perimetro", "not_in_ipa_known", "out", "", "", ""]])
    _write_csv(s / "ipa.csv", ["Codice_fiscale_ente", "Denominazione_ente", "Codice_Categoria", "Codice_comune_ISTAT",
                               "Nome_responsabile", "Cognome_responsabile", "Sito_istituzionale"],
               [["00000000001", "Comune di Alfa", "L6", "058091", "Mariolino", "Rossignoli", "www.comune.alfa.it"],
                ["00000000002", "Comune di Beta", "L6", "015146", "Ginevra", "Bianchetti", "www.comune.beta.it"],
                ["00000000003", "Scuola Gamma", "L33", "063049", "Ugo", "Verdolini", "www.gamma.edu.it"]])
    with gzip.open(s / "beta.csv.gz", "wt", encoding="utf-8") as f:
        f.write("cf,categoria\n00000000001,Comuni e loro Consorzi e Associazioni\n")
    m = sqlite3.connect(s / "map.sqlite")
    m.execute("CREATE TABLE maps(entity_id TEXT PRIMARY KEY, ts TEXT, data TEXT)")
    for eid, res in (("00000000001", [section("www.trasparenza-pa.net", ROBOTS_BLOCKED)]),
                     ("00000000002", [section("www.comune.beta.it", ALL_INDEXABLE)]),
                     ("00000000009", [section("x.it", ROBOTS_BLOCKED)])):
        m.execute("INSERT INTO maps VALUES (?,?,?)", (eid, "2026-11-18T10:00:00Z",
                                                     json.dumps({"entity_id": eid, "updated": "2026-11-18T10:00:00Z",
                                                                 "resources": res})))
    m.commit()
    m.close()
    _write_csv(s / "by_entity.csv", ["entity_id", "cigs", "ok_has_link", "C1bis_no_pvl_notice", "C1_no_link"],
               [["00000000001", "5", "3", "1", "1"], ["00000000003", "2", "2", "0", "0"]])
    (s / "level0.json").write_text(json.dumps({"method_version": "pvl-0.1", "generated": "2026-11-05T16:28:29Z"}))
    links = {"B1": "https://gare.alfa.it/1", "B2": "https://gare.alfa.it/2", "B3": "https://albo.alfa.it/3",
             "B4": "https://gare.gamma.it/4", "B5": "https://gare.gamma.it/5"}
    _write_csv(s / "link_cig.csv", ["cig", "documenti_di_gara_link"], [[c, u] for c, u in links.items()])
    d = duckdb.connect()
    d.execute("CREATE TABLE t(cig VARCHAR, entity_id VARCHAR, outcome VARCHAR)")
    d.executemany("INSERT INTO t VALUES (?,?,?)", [("B1", "00000000001", "ok_has_link"),
                                                   ("B2", "00000000001", "ok_has_link"),
                                                   ("B3", "00000000001", "ok_has_link"),
                                                   ("B4", "00000000003", "ok_has_link"),
                                                   ("B5", "00000000003", "ok_has_link")])
    d.execute(f"COPY t TO '{s / 'level0.parquet'}' (FORMAT parquet)")
    d.close()
    _write_csv(s / "level1.csv", ["url_id", "host", "outcome", "characteristic", "confirmation"],
               [[url_id(links["B1"]), "gare.alfa.it", "timeout", "C3", "confirmed (3 days)"],
                [url_id(links["B2"]), "gare.alfa.it", "timeout", "C3", "confirmed (3 days)"],
                [url_id(links["B3"]), "albo.alfa.it", "ok_reachable", "", ""],
                [url_id(links["B4"]), "gare.gamma.it", "timeout", "C3", "confirmed (3 days)"]])
    r = sqlite3.connect(s / "res.sqlite")
    r.execute("CREATE TABLE results(source TEXT, item_id TEXT, host TEXT, verdict TEXT, ts TEXT, method_version TEXT)")
    r.executemany("INSERT INTO results VALUES (?,?,?,?,?,?)",
                  [("pvl-level1", url_id(links["B1"]), "gare.alfa.it", "datacenter_blocked", "2026-11-22T10:00:00Z",
                    "residential-countercheck-0.1"),
                   ("pvl-level1", url_id(links["B2"]), "gare.alfa.it", "blocked_everywhere", "2026-11-23T10:00:00Z",
                    "residential-countercheck-0.1")])
    r.commit()
    r.close()
    args = ["--perimeter", s / "perimeter.csv", "--perimeter-summary", s / "none.json", "--ipa", s / "ipa.csv",
            "--beta", s / "beta.csv.gz", "--at-map", s / "map.sqlite", "--level0-entities", s / "by_entity.csv",
            "--level0-summary", s / "level0.json", "--level0-parquet", s / "level0.parquet",
            "--level1", s / "level1.csv", "--level1-summary", s / "none.json", "--link-cig", s / "link_cig.csv",
            "--residential", s / "res.sqlite", "--out", tmp_path / "real" / "run.json"]
    assert mr.main([str(a) for a in args]) == 0
    return json.loads((tmp_path / "real" / "run.json").read_text(encoding="utf-8")), tmp_path


def test_run_shape_and_counts(sources):
    run, _ = sources
    ents = {x["entity_id"]: x for x in run["entities"]}
    assert set(ents) == {"00000000001", "00000000002", "00000000003"}  # solo perimetro `in`
    a, b, g = ents["00000000001"], ents["00000000002"], ents["00000000003"]
    assert a["at"]["status"] == "at_not_indexable" and b["at"]["status"] == "at_compliant"
    assert g["at"]["status"] == "at_not_measured" and g["confidence"]["at"] == "unknown"
    assert a["region"] == "Lazio" and b["region"] == "Lombardia" and g["region"] == "Campania"
    assert a["category"] == "Comuni e loro Consorzi e Associazioni"
    # B1 bloccato solo ai datacenter, B2 KO anche da casa, B3 ok
    assert (a["pvl"]["unreachable"], a["pvl"]["datacenter_blocked"], a["pvl"]["ok"]) == (1, 1, 1)
    # B4 KO confermato, host mai provato da casa: resta KO ma segnato in attesa di controprova; B5 non campionato
    assert g["pvl"]["unreachable"] == 1 and g["pvl"]["unreachable_residential_pending"] == 1
    assert g["pvl"]["link_not_sampled"] == 1 and g["page"] is True
    assert b["pvl"]["measured"] is False and b["page"] is True  # pagina per la misura AT
    assert "rup" not in a and run["rup"] is False and not run["dummy"]
    assert [s["run_id"] for s in run["sources"]][1:] == ["cross-pvl-2026-11", "pvl-level0", "", "countercheck-2026-11"]


def test_real_site(sources):
    run, tmp = sources
    out = tmp / "site-real"
    assert build.main(["--data", str(tmp / "real" / "run.json"), "--out", str(out)]) == 0
    pages = {p.relative_to(out).as_posix(): p.read_text(encoding="utf-8") for p in out.rglob("*.html")}
    assert "rup.html" not in pages and (out / "style.css").exists() and (out / "enti" / "index.json").exists()
    assert {"enti/00000000001.html", "enti/00000000002.html", "enti/00000000003.html"} <= set(pages)
    for name, h in pages.items():
        assert "DATI FINTI" not in h and "VERSIONE INTERNA DI REVISIONE" in h, name
        assert "countercheck-2026-11" in h and "cross-pvl-2026-11" in h, name  # fonti e run in ogni pagina
        assert 'href="rup.html"' not in h and 'href="../rup.html"' not in h, name
        for person in ("Mariolino", "Rossignoli", "Ginevra", "Bianchetti", "Verdolini"):
            assert person not in h, (name, person)
    idx = pages["index.html"]
    assert "proposto" in idx and "non ancora misurata" in idx
    # 1 solo ente non in regola: lo scuola non misurata non conta
    assert '<div class="n">1</div><div class="l">enti con sezione AT non in regola (tra i misurati)</div>' in idx


def test_dummy_build_still_works(tmp_path):
    sys.path.insert(0, str(ROOT / "tools"))
    import make_dummy_data as md
    run = {"run_id": "2026-11-dummy", "dummy": True, "method_version": "1.2.1", "entities": [md.entity(i) for i in range(1, 6)],
           "platforms": {}, "violations": {}, "changes": [], "articles": [], "months": md.MONTHS}
    (tmp_path / "run.json").write_text(json.dumps(run, ensure_ascii=False), encoding="utf-8")
    assert build.main([str(tmp_path / "run.json"), str(tmp_path / "site")]) == 0
    h = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert "DATI FINTI" in h and "<style>" in h and (tmp_path / "site" / "rup.html").exists()


def test_identifiers_in_english(sources):
    # chiavi e codici nuovi in inglese (AGENTS.md); le etichette italiane stanno in dashboards/build.py
    import re
    run, _ = sources
    x = run["entities"][0]
    keys = [*run, *x, *x["at"], *x["pvl"], *x["confidence"], *mr.AT_RANK, mr.AT_NOT_MEASURED, *mr.URL_STATES]
    for k in keys:
        assert re.fullmatch(r"[a-z0-9_]+", k), k
    for code in [*mr.AT_RANK, mr.AT_NOT_MEASURED]:
        assert code in build.STATUS_LABEL and code in build.STATUS_CLS
