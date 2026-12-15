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
    r = section("trasparenza.example.it", ROBOTS_BLOCKED, residential={"access_scope": "datacenter_blocked"})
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
    ex = Counter({"c1bis_candidate": 1, "c1_exempt_interpretation": 1, "c1_candidate": 1})
    p, t = mr.pvl_block(l0, Counter({"ko_confirmed": 2, "datacenter_blocked": 1, "ok": 3}), ex)
    assert p["generic"] is None and p["unreachable"] == 2 and p["datacenter_blocked"] == 1
    # D2: dei 3 C1-bis/C1 letti contano solo i 2 candidati; mai i bloccati ai datacenter
    assert (p["c1bis_missing"], p["c1_missing"], p["c1bis_candidate"], p["c1_candidate"]) == (2, 1, 1, 1)
    assert build.pvl_viol(p) == 1 + 1 + 2
    assert t == {"confirmed": 2, "measured": 2, "candidate": 0, "unknown": 0}
    assert sum(t.values()) == build.pvl_viol(p)
    # senza lo stato per CIG nessun C1-bis/C1 è una violazione
    p0, t0 = mr.pvl_block(l0, Counter({"ko_confirmed": 2}))
    assert build.pvl_viol(p0) == 2 and t0["measured"] == 0


def test_double_statistic_split():
    # confidence-0.2: «confermato» = confirmed; «non conformità candidata» = measured + candidate; unknown mai
    t = {"confirmed": 3, "measured": 4, "candidate": 5, "unknown": 6}
    assert mr.confidence.split(t) == {"confirmed": 3, "candidate": 9}
    assert [mr.confidence.public_figure(lv) for lv in mr.confidence.LEVELS] == ["confirmed", "candidate", "candidate", ""]


def test_malformed_link_type_and_precedence():
    # D4: tipo dal testo del link; host interno (IP privato, .lan) > refuso/.gov.it scaduto > malformato
    links = {"M1": "htps://gare.x.it/1", "M2": "http://192.168.0.198/gara", "M3": "https://www.x,it/3",
             "M4": "https://gare.x.it/4", "M5": "https://gare.x.it/a b"}
    rows = [("E1", c, u) for c, u in links.items()]
    typed = {("E1", "M3"): "invalid_link_legacy_govit"}
    reclass = {url_id(links["M4"])}  # indirizzi incollati nel percorso con errore HTTP (riclassificazione)
    cases = []
    by_ent, _ = mr.pvl_link_counts(rows, {}, {}, {"E1"}, typed, reclass, cases)
    assert by_ent["E1"] == Counter({"invalid_link_malformed": 2, "invalid_link_internal_host": 1,
                                    "invalid_link_legacy_govit": 1, "not_sampled": 1})  # spazi nel percorso: no
    got = {c["cig"]: (c["code"], c["detail"]) for c in cases}
    assert got == {"M1": ("link_malformed", "scheme_invalid"), "M2": ("link_internal_host", "host_missing"),
                   "M3": ("link_legacy_govit", "host_invalid_chars"), "M4": ("link_malformed", "concatenated")}
    p, t = mr.pvl_block({"cigs": "5", "ok_has_link": "5"}, by_ent["E1"])
    assert p["link_malformed"] == 2 and t["confirmed"] == 4  # confidence-0.3: confermati


def test_pvl_candidate_and_one_day_ko_are_not_confirmed_violations():
    # R1.4: KO dal server non ancora riprovato da casa = candidato; KO di un solo giorno = nessuna violazione
    p, t = mr.pvl_block({"cigs": "9", "ok_has_link": "9"},
                        Counter({"ko_confirmed": 1, "ko_confirmed_residential_pending": 2, "ko_pending": 4,
                                 "unknown": 1, "ok": 1}))
    assert (p["unreachable"], p["unreachable_candidate"], p["unreachable_pending"]) == (1, 2, 4)
    assert t == {"confirmed": 1, "measured": 0, "candidate": 2, "unknown": 0}
    assert sum(t.values()) == build.pvl_viol(p) == 3


def _level1(tmp_path, rows):
    f = tmp_path / "l1.csv"
    _write_csv(f, ["url_id", "host", "outcome", "characteristic", "confirmation"], rows)
    return f


def test_ko_confirmed_only_after_home_countercheck(tmp_path):
    rows = [["u1", "dead.it", "timeout", "C3", "confirmed (3 days)"],     # host campionato, tutto KO da casa
            ["u2", "mixed.it", "timeout", "C3", "confirmed (3 days)"],    # host con un URL passato da casa
            ["u3", "never.it", "timeout", "C3", "confirmed (3 days)"],    # host mai provato
            ["u4", "never.it", "http_not_found", "C3", "confirmed (3 days)"],  # KO HTTP: candidato fino a casa (D15)
            ["u5", "never.it", "timeout", "C3", "confirmed (3 days)"]]    # provato lui stesso: KO da casa
    res = ({"x1": "blocked_everywhere", "x2": "blocked_everywhere", "x3": "datacenter_blocked",
            "u5": "blocked_everywhere"},
           {"dead.it": Counter({"blocked_everywhere": 2}),
            "mixed.it": Counter({"blocked_everywhere": 1, "datacenter_blocked": 1})}, {})
    states, _, cov = mr.load_level1(_level1(tmp_path, rows), res)
    assert states == {"u1": "ko_confirmed", "u2": "ko_confirmed_residential_pending",
                      "u3": "ko_confirmed_residential_pending", "u4": "ko_confirmed_residential_pending",
                      "u5": "ko_confirmed"}
    assert cov == Counter({"host_sampled": 1, "pending": 3, "pending_http": 1})


def test_error_pages_dropped_albo_shown_but_not_counted():
    albo = section("www.comune.x.it", ROBOTS_BLOCKED)
    albo["url"] = "https://www.comune.x.it/albo-pretorio/atti"
    err = section("trasparenza-pa.net", ROBOTS_BLOCKED)
    err["url"] = "https://trasparenza-pa.net/error.html"
    at = mr.at_entity({"resources": [section("www.comune.x.it", ALL_INDEXABLE), albo, err]}, "www.comune.x.it")
    assert at["status"] == "at_compliant" and at["verdict"] == "compliant_art9"
    assert [r["rule"] for r in at["resources"]] == ["", "albo_pretorio"]   # error.html fuori dalla mappa
    only_albo = mr.at_entity({"resources": [albo]}, "www.comune.x.it")
    assert only_albo["status"] == "at_not_measured" and len(only_albo["resources"]) == 1


def test_albo_on_third_party_closed_to_datacenters_never_decides():
    """Podenzana (review R1.4 §4, Fabio 1/12 evening: «Conta solo AT, albo pretorio può non essere raggiungibile»):
    the vendor's albo answers on /trasparenza/, recognised by its recorded title; the entity stays compliant."""
    albo = section("albo.studiok.it", ROBOTS_BLOCKED, residential={
        "access_scope": "datacenter_blocked", "clients": [{"titolo": "Albo Pretorio - Comune di Podenzana"}]})
    albo["url"] = "https://albo.studiok.it/podenzana/trasparenza/"
    albo["evidence"].update(active_block="blocked_waf_ip", title="Albo Pretorio - Comune di Podenzana")
    at = mr.at_entity({"resources": [section("servizionline.hypersicapp.net", ALL_INDEXABLE), albo]},
                      "www.comune.podenzana.ms.it")
    assert at["status"] == "at_compliant" and at["verdict"] == "compliant_art9"
    assert [r["rule"] for r in at["resources"]] == ["", "albo_pretorio"]
    assert at["original_status"] == "at_compliant"


CHANGE = {"entity_id": "E1", "url": "https://trasparenza-pa.net/at", "host": "trasparenza-pa.net",
          "before": {"outcome": "blocked_robots_section", "status": "at_not_indexable", "robots_sha256": "a" * 64,
                     "measured_on": "2026-11-18"},
          "after": {"outcome": "indexable", "status": "at_compliant", "robots_sha256": "b" * 64,
                    "measured_on": "2026-12-01"},
          "robots_last_modified": "Sun, 29 Nov 2026 14:29:00 GMT", "detected": "2026-12-01T10:00:00Z",
          "cause": "robots_changed"}


def test_changes_file_missing_or_partial(tmp_path):
    assert mr.load_changes(tmp_path / "missing.jsonl") == []
    f = tmp_path / "changes.jsonl"
    f.write_text(json.dumps({**CHANGE, "detected": "2026-11-30T00:00:00Z"}) + "\n" + json.dumps(CHANGE) + "\n"
                 + '{"entity_id": "E2", "url": "https://x', encoding="utf-8")  # ultima riga a metà
    recs = mr.load_changes(f)
    assert len(recs) == 1 and recs[0]["detected"] == CHANGE["detected"]


def test_after_state_is_current_and_change_is_recorded():
    doc = {"updated": "2026-11-18T10:00:00Z", "resources": [section("trasparenza-pa.net", ROBOTS_BLOCKED)]}
    at = mr.at_entity(doc, "www.comune.x.it", mr.changes_by_entity([CHANGE])["E1"])
    assert at["status"] == "at_compliant" and at["original_status"] == "at_not_indexable"
    assert at["measured_on"] == "2026-12-01" and at["resources"][0]["remeasured"]
    assert at["resources"][0]["robots_sha256"] == "b" * 64
    rows = mr.change_rows(at, "E1", "Comune X")
    assert len(rows) == 1 and rows[0]["direction"] == "improved" and rows[0]["date"] == "2026-12-01"
    # record senza `after` (rimisura non ancora fatta): resta la misura della mappa
    pending = {**CHANGE, "after": None}
    at2 = mr.at_entity(doc, "www.comune.x.it", mr.changes_by_entity([pending])["E1"])
    assert at2["status"] == "at_not_indexable" and mr.change_rows(at2, "E1", "X") == []



def test_section_no_longer_live_after_remeasure():
    # la rimisura ha già aggiornato la mappa: la sezione ora atterra su error.html (at_not_live)
    gone = section("trasparenza-pa.net", ROBOTS_BLOCKED, accessibility="not_at_section")
    rec = {**CHANGE, "after": {"outcome": "not_at_section", "status": "at_not_live", "robots_sha256": "",
                               "measured_on": "2026-12-01T07:00:00Z"}}
    doc = {"resources": [section("www.comune.x.it", ALL_INDEXABLE), gone]}
    at = mr.at_entity(doc, "www.comune.x.it", mr.changes_by_entity([rec])["E1"])
    assert at["status"] == "at_compliant" and at["original_status"] == "at_not_indexable"
    rows = mr.change_rows(at, "E1", "X")
    assert [(r["before_status"], r["after_status"], r["direction"]) for r in rows] == [
        ("at_not_indexable", "at_not_live", "changed")]
    assert "at_not_live" in build.STATUS_LABEL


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
    albo = section("www.comune.beta.it", ROBOTS_BLOCKED)
    albo["url"] = "https://www.comune.beta.it/albo-pretorio"
    err = section("trasparenza-pa.net", ROBOTS_BLOCKED)
    err["url"] = "https://trasparenza-pa.net/error.html"
    for eid, res in (("00000000001", [section("www.trasparenza-pa.net", ROBOTS_BLOCKED)]),
                     ("00000000002", [section("www.comune.beta.it", ALL_INDEXABLE), albo, err]),
                     ("00000000009", [section("x.it", ROBOTS_BLOCKED)])):
        m.execute("INSERT INTO maps VALUES (?,?,?)", (eid, "2026-11-18T10:00:00Z",
                                                     json.dumps({"entity_id": eid, "updated": "2026-11-18T10:00:00Z",
                                                                 "resources": res})))
    m.commit()
    m.close()
    _write_csv(s / "by_entity.csv", ["entity_id", "cigs", "ok_has_link", "C1bis_no_pvl_notice", "C1_no_link"],
               [["00000000001", "5", "3", "1", "1"], ["00000000003", "2", "2", "0", "0"]])
    (s / "level0.json").write_text(json.dumps({"method_version": "pvl-0.1", "generated": "2026-11-05T16:28:29Z",
                                               "totals": {"C1bis_no_pvl_notice": 3, "C1_no_link": 2}}))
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
    # stato per CIG delle esenzioni (D2): il C1-bis di Alfa è candidato, il C1 esente per interpretazione
    d.execute("CREATE TABLE ex(cig VARCHAR, entity_cf VARCHAR, outcome VARCHAR, family VARCHAR, status VARCHAR)")
    d.executemany("INSERT INTO ex VALUES (?,?,?,?,?)",
                  [("C9A", "00000000001", "C1bis_no_pvl_notice", "B6_procedure_with_notice", "candidate_non_compliance"),
                   ("C9B", "00000000001", "C1_no_link", "B1_framework_call_off", "exempt_interpretation")])
    d.execute(f"COPY ex TO '{s / 'cig_status.parquet'}' (FORMAT parquet)")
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
            "--residential", s / "res.sqlite", "--at-changes", s / "none.jsonl", "--office-map", s / "none.csv",
            "--at-additions", s / "none-additions.jsonl", "--foia-manifests", s / "none-foia.json",
            "--legacy-govit", s / "none-legacy.csv", "--pvl-link-defects", s / "none-defects.csv",
            "--tls-diagnosis", s / "none-tls.csv", "--level1-reclass", s / "none-reclass.csv",
            "--exemptions", s / "cig_status.parquet", "--expand-extension", s / "none-expand.csv",
            "--alt-entries-db", s / "none-alt.sqlite",
            "--out", tmp_path / "real" / "run.json"]
    assert mr.main([str(a) for a in args]) == 0
    (tmp_path / "args.json").write_text(json.dumps([str(a) for a in args]))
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
    # B4 KO dal server per 3 giorni, host mai provato da casa: candidato, non confermato (R1.4); B5 non campionato
    assert g["pvl"]["unreachable"] == 0 and g["pvl"]["unreachable_candidate"] == 1
    assert g["confidence"]["pvl"] == {"confirmed": 0, "measured": 0, "candidate": 1, "unknown": 0}
    # l'albo chiuso ai motori resta nella scheda ma l'ente è in regola; error.html esce dalla mappa
    assert b["at"]["status"] == "at_compliant" and [r["rule"] for r in b["at"]["resources"]] == ["", "albo_pretorio"]
    assert g["pvl"]["link_not_sampled"] == 1 and g["page"] is True
    assert b["pvl"]["measured"] is False and b["page"] is True  # pagina per la misura AT
    assert "rup" not in a and run["rup"] is False and not run["dummy"]
    assert [s["run_id"] for s in run["sources"]][1:] == ["cross-pvl-2026-11", "pvl-level0", "", "countercheck-2026-11",
                                                         "src"]  # + stato per CIG delle esenzioni
    # doppia statistica (confidence-0.2) e riga informativa di C1-bis e C1 (D2)
    assert run["headline"]["at"] == {"confirmed": 0, "candidate": 1, "not_decidable": 0, "unit": "enti"}
    assert run["headline"]["pvl"] == {"confirmed": 1, "candidate": 2, "unit": "CIG"}
    assert run["c1_info"] == {"available": True, "raw": 2, "candidate": 1, "exempt_interpretation": 1,
                              "not_decidable": 0, "system_defect": 0}
    assert run["confidence_version"] == "confidence-0.3" and "pvl-home-check-0.2" in run["method_version"]


def tmp_path_of(run):
    return run["_tmp"]


def test_pvl_totals_agree(sources):
    # R1.4 §3: riquadro, ciambella per livello e tabella per classe danno lo stesso totale
    run, tmp = sources
    run["_tmp"] = tmp
    tile = sum(build.pvl_viol(x["pvl"]) for x in run["entities"])
    donut = sum(build.cf_pvl_tally(run["entities"]).values())
    classes = sum(v["count"] or 0 for v in run["violations"].values() if v["product"] == "pvl")
    assert tile == donut == classes == 1 + 1 + 1  # C1-bis candidato (D2), B2 confermato, B4 candidato
    figs = sum(v.get("confirmed") or 0 for v in run["violations"].values() if v["product"] == "pvl"), \
        sum(v.get("candidate") or 0 for v in run["violations"].values() if v["product"] == "pvl")
    assert figs == (run["headline"]["pvl"]["confirmed"], run["headline"]["pvl"]["candidate"]) == (1, 2)
    # elenco dei casi: un CIG per riga, stessa somma
    import gzip
    with gzip.open(tmp_path_of(run) / "real" / "cases.csv.gz", "rt", encoding="utf-8") as f:
        cases = list(csv.DictReader(f))
    assert run["cases"] == len(cases) == 3
    assert {(c["cig"], c["figure"], c["violation_type"]) for c in cases} == {
        ("C9A", "candidate", "pvl_notice_missing"), ("B2", "confirmed", "link_unreachable"),
        ("B4", "candidate", "link_unreachable")}


def test_perimeter_note(sources):
    run, _ = sources
    assert run["notes"][0].startswith("Perimetro: i 1 CIG C1-bis e i 1 CIG C1")
    assert "differenza di 3 CIG" in run["notes"][0]


def test_changes_end_to_end(sources):
    run, tmp = sources
    args = json.loads((tmp / "args.json").read_text())
    ch = tmp / "src" / "changes.jsonl"
    ch.write_text(json.dumps({**CHANGE, "entity_id": "00000000001", "url": "https://www.trasparenza-pa.net/at",
                              "host": "www.trasparenza-pa.net"}) + "\n", encoding="utf-8")
    args[args.index("--at-changes") + 1] = str(ch)
    out = tmp / "real2" / "run.json"
    args[args.index("--out") + 1] = str(out)
    assert mr.main(args) == 0
    run2 = json.loads(out.read_text(encoding="utf-8"))
    a = next(x for x in run2["entities"] if x["entity_id"] == "00000000001")
    assert a["at"]["status"] == "at_compliant"
    assert a["history"] == [{"month": "2026-11-18", "at_status": "at_not_indexable", "pvl_violations": None}]
    assert [c["entity_id"] for c in run2["changes"]] == ["00000000001"]
    assert run2["changes"][0]["direction"] == "improved"
    site = tmp / "site2"
    assert build.main(["--data", str(out), "--out", str(site)]) == 0
    h = (site / "cambiamenti.html").read_text(encoding="utf-8")
    assert "migliorato" in h and "robots.txt modificato" in h and "Primo run" not in h
    assert "Cambiamenti delle sezioni" in (site / "enti" / "00000000001.html").read_text(encoding="utf-8")


def test_real_site(sources):
    run, tmp = sources
    out = tmp / "site-real"
    assert build.main(["--data", str(tmp / "real" / "run.json"), "--out", str(out)]) == 0
    pages = {p.relative_to(out).as_posix(): p.read_text(encoding="utf-8") for p in out.rglob("*.html")}
    assert "rup.html" not in pages and (out / "style.css").exists() and (out / "enti" / "index.json").exists()
    assert {"enti/00000000001.html", "enti/00000000002.html", "enti/00000000003.html"} <= set(pages)
    for name, h in pages.items():
        assert "DATI FINTI" not in h and "<b>Stati proposti.</b>" in h and "avviso-provvisorio" in h, name
        # pubblico dal 1/12/2026 sera (decisions/publication-2026-12-01.md): nessuna dicitura da pagina interna
        # la documentazione e la roadmap riportano i file del repository così come sono: il controllo vale per le
        # pagine dei dati
        for word in ("non pubblicare", "INTERNA", "vista interna", "non pubblica"):
            assert word not in h or name.startswith("documentazione/") or name == "roadmap.html", (name, word)
        assert "countercheck-2026-11" in h and "cross-pvl-2026-11" in h, name  # fonti e run in ogni pagina
        assert 'href="rup.html"' not in h and 'href="../rup.html"' not in h, name
        for person in ("Mariolino", "Rossignoli", "Ginevra", "Bianchetti", "Verdolini"):
            assert person not in h, (name, person)
    idx = pages["index.html"]
    assert "proposto" in idx and "non ancora misurata" in idx
    # D9: pagine indicizzabili, nessun meta robots noindex
    for name, h in pages.items():
        assert '<meta name="robots"' not in h, name
    # doppia statistica: 1 solo ente non in regola (la scuola non misurata non conta), misurato e non confermato
    at_card = idx.split('<article class="tm-kpi-card ">', 1)[1].split("</article>", 1)[0]  # T-011: scheda AT
    assert ('<div class="f"><b>0</b><span><i class="tm-sw-conf" aria-hidden="true"></i>confermato</span></div>'
            '<div class="f cand"><b>1</b><span><i class="tm-sw-cand" aria-hidden="true"></i>'
            '<a href="verifica.html">non conformità candidata</a>') in at_card
    assert "su 2 enti con sezione AT misurata" in at_card
    assert "Due cifre, mai sommate" in idx and "verifica.html#c2c3" in idx
    ver = pages["verifica.html"]
    for anchor in ("c1bis", "c1", "c2c3", "link-malformed", "link-internal", "link-typo", "link-govit", "at-robots",
                   "at-waf"):
        assert f'id="{anchor}"' in ver, anchor
    assert ver.count("<dt>Conferma</dt>") == ver.count("<dt>Smentisce</dt>") == ver.count("<dt>Che cosa aprire</dt>")
    # elenco dei CIG per ente, collegato dalla scheda
    assert (out / "enti" / "00000000001-cig.csv").exists() and "00000000001-cig.csv" in pages["enti/00000000001.html"]
    assert "../verifica.html" in pages["enti/00000000001.html"]
    # R1.4: un mese solo = «primo mese»; ogni tabella in un contenitore che scorre; dettagli tecnici richiudibili
    assert "primo mese" in idx and "trend 1 mese" not in idx and "Perimetro:" in idx
    assert "restano proposti" in idx and "non la qualificazione giuridica" in pages["enti/00000000001.html"]
    for name, h in pages.items():
        assert h.count("<table") == h.count('<div class="tw"><table'), name
    ent = pages["enti/00000000001.html"]
    assert "<details><summary>Dettagli tecnici del livello</summary>" in ent
    assert "albo pretorio: non decide lo stato AT" in pages["enti/00000000002.html"]
    pl = pages["piattaforme.html"]
    assert "da approfondire" not in pl and "<th>misurata</th>" in pl and "2026-11-18" in pl
    viol = pages["violazioni.html"]
    assert "controprova da casa in corso" in viol and "scala dei client" in viol and "robots.txt" in viol
    css = (out / "style.css").read_text(encoding="utf-8")
    assert ".tw{" in css and "white-space:nowrap" in css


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


# --- articolazioni di enti IPA (decisione 1/12/2026) --------------------------------------------------------

def test_office_resources_attach_to_parent_and_count_only_on_its_domain():
    parent = {"updated": "2026-11-18T10:00:00Z", "resources": [section("www.difesa.it", ALL_INDEXABLE)]}
    same = section("www.difesa.it", ROBOTS_BLOCKED)                  # stessa sezione dell'ente: conta una volta
    sub = section("esercito.difesa.it", ROBOTS_BLOCKED)              # sottodominio dell'ente: conta
    other = section("www.trasparenza-pa.net", ROBOTS_BLOCKED)        # altrove: si mostra, non conta
    maps = {"P": parent, "O1": {"updated": "2026-11-19T10:00:00Z", "resources": [same, other]},
            "O2": {"updated": "2026-11-17T10:00:00Z", "resources": [sub]}, "X": {"resources": []}}
    merged = mr.merge_office_maps(maps, {"O1": "P", "O2": "P"}, {"P": "www.difesa.it"})
    assert maps["P"]["resources"] == parent["resources"] and len(merged["P"]["resources"]) == 3
    assert merged["P"]["updated"] == "2026-11-19T10:00:00Z"
    scopes = {r["host"]: (r.get("office_cf"), r.get("office_scope")) for r in merged["P"]["resources"]}
    assert scopes == {"www.difesa.it": (None, None), "esercito.difesa.it": ("O2", "parent_site"),
                      "www.trasparenza-pa.net": ("O1", "elsewhere")}
    at = mr.at_entity(merged["P"], "www.difesa.it")
    assert at["status"] == "at_not_indexable" and at["platform"] == "own_site"   # decide il sottodominio
    only_elsewhere = mr.merge_office_maps({"O1": {"resources": [other]}}, {"O1": "Q"}, {"Q": "www.q.it"})
    at = mr.at_entity(only_elsewhere["Q"], "www.q.it")
    assert at["status"] == "at_not_measured" and [r["office_scope"] for r in at["resources"]] == ["elsewhere"]


def test_level0_and_links_aggregate_to_parent():
    l0 = {"P": {"entity_id": "P", "cigs": "5", "C1bis_no_pvl_notice": "1"},
          "O": {"entity_id": "O", "cigs": "3", "C1bis_no_pvl_notice": "2", "C1_no_link": "1"},
          "Z": {"entity_id": "Z", "cigs": "7"}}
    agg = mr.aggregate_level0(l0, {"O": "P", "Z": "Q"})
    assert set(agg) == {"P", "Q"} and l0["P"]["cigs"] == "5"
    assert (agg["P"]["cigs"], agg["P"]["C1bis_no_pvl_notice"], agg["P"]["C1_no_link"]) == ("8", "3", "1")
    assert agg["Q"]["cigs"] == "7"                                      # l'ente senza CIG propri ne riceve
    links = mr.aggregate_links({"P": Counter(ok=1), "O": Counter(ko_confirmed=2)}, {"O": "P"})
    assert links == {"P": Counter(ok=1, ko_confirmed=2)}


@pytest.fixture
def with_offices(sources):
    run, tmp = sources
    args = json.loads((tmp / "args.json").read_text())
    s = tmp / "src"
    # 00000000019: ufficio dell'ente 00000000001 (in perimetro); 00000000029: ufficio di un ente fuori perimetro
    _write_csv(s / "offices.csv", mr.ipa_offices.COLUMNS,
               [["00000000019", "Ufficio Alfa", "c_alfa", "00000000001", "Comune di Alfa", "ipa_sfe", "SFE ABC123",
                 "office", "", ""],
                ["00000000029", "Ufficio Omega", "c_omega", "00000000099", "Omega", "ipa_sfe", "SFE XYZ999",
                 "office", "", ""],
                # ente autonomo collegato ad Alfa: non si somma, compare nella scheda
                ["00000000039", "Museo Alfa", "c_alfa", "00000000001", "Comune di Alfa", "override",
                 "at_map: https://museo.example/at", "autonomous", "Rete musei", "sito e sezione AT propri"]])
    with open(s / "by_entity.csv", "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["00000000019", "4", "0", "2", "1"], ["00000000029", "9", "0", "9", "0"],
                                 ["00000000039", "7", "0", "7", "0"]])
    m = sqlite3.connect(s / "map.sqlite")
    m.execute("INSERT INTO maps VALUES (?,?,?)", ("00000000019", "2026-11-18T10:00:00Z", json.dumps(
        {"entity_id": "00000000019", "updated": "2026-11-18T10:00:00Z",
         "resources": [section("altro.example.it", ROBOTS_BLOCKED)]})))
    m.commit()
    m.close()
    args[args.index("--office-map") + 1] = str(s / "offices.csv")
    out = tmp / "real-offices" / "run.json"
    args[args.index("--out") + 1] = str(out)
    assert mr.main(args) == 0
    return run, json.loads(out.read_text(encoding="utf-8")), tmp


def test_offices_counted_in_parent_not_as_entities(with_offices):
    before, run, _ = with_offices
    ents = {x["entity_id"]: x for x in run["entities"]}
    # nessuna articolazione come ente; l'ente autonomo non in IPA entra nel perimetro (decisione 1/12)
    assert set(ents) == {"00000000001", "00000000002", "00000000003", "00000000039"}
    m = ents["00000000039"]
    assert m["autonomous"]["not_in_ipa"] and m["autonomous"]["linked_to"] == "Comune di Alfa"
    assert m["category"] == mr.AUTONOMOUS_CATEGORY and m["pvl"]["cigs"] == 7
    assert run["autonomy_info"]["entities"] == 1
    a, a0 = ents["00000000001"], next(x for x in before["entities"] if x["entity_id"] == "00000000001")
    assert a["pvl"]["cigs"] == a0["pvl"]["cigs"] + 4
    assert a["pvl"]["c1bis_missing"] == a0["pvl"]["c1bis_missing"] + 2
    assert [(o["entity_id"], o["cigs"], o["match"], o["at_sections"]) for o in a["offices"]] == \
        [("00000000019", 4, "ipa_sfe", 1)]
    # la sezione dell'ufficio sta su un altro dominio: nella scheda, ma lo stato resta quello dell'ente
    assert a["at"]["status"] == a0["at"]["status"]
    assert [r["office_scope"] for r in a["at"]["resources"] if r["office_cf"]] == ["elsewhere"]
    # l'ufficio di un ente fuori perimetro non entra
    assert "00000000029" not in json.dumps(run["entities"])
    assert run["notes"][1].startswith("Articolazioni: 1 codici fiscali") and "1 uffici con sito" in run["notes"][1]
    assert [(o["entity_id"], o["cigs"], o["group"], o["in_perimeter"]) for o in a["linked_autonomous"]] == \
        [("00000000039", 7, "Rete musei", True)]
    # il totale fuori perimetro scende dei CIG ricondotti all'ente
    # scende di 3 (articolazione) + 7 (ente autonomo entrato nel perimetro); i totali del fixture sono sintetici
    assert "differenza di 3 CIG" in before["notes"][0] and "differenza di -7 CIG" in run["notes"][0]


def test_offices_on_entity_page_and_search(with_offices):
    _, run, tmp = with_offices
    out = tmp / "site-offices"
    assert build.main(["--data", str(tmp / "real-offices" / "run.json"), "--out", str(out)]) == 0
    h = (out / "enti" / "00000000001.html").read_text(encoding="utf-8")
    assert "Articolazioni con codice fiscale proprio (1)" in h and "00000000019" in h and "SFE di IndicePA" in h
    assert "articolazione 00000000019, non conta" in h
    assert "Enti autonomi collegati (1)" in h and 'href="00000000039.html"' in h
    m = (out / "enti" / "00000000039.html").read_text(encoding="utf-8")
    assert "ente autonomo non presente in IndicePA" in m and 'data-autonomy-info' in m
    assert 'role="dialog"' in m and 'aria-modal="true"' in m and "Escape" in m and "Perché conta" in m
    idx = (out / "index.html").read_text(encoding="utf-8")
    assert "enti autonomi non presenti in IndicePA" in idx and 'id="autonomy-info"' in idx
    assert 'id="autonomy-info"' in (out / "metodo.html").read_text(encoding="utf-8")
    assert 'id="autonomy-info"' not in (out / "enti" / "00000000002.html").read_text(encoding="utf-8")
    assert not (out / "enti" / "00000000019.html").exists()
    idx = json.loads((out / "enti" / "index.json").read_text(encoding="utf-8"))
    row = next(r for r in idx if r[0] == "00000000019")
    assert row[5] == "00000000001" and "articolazione di Comune di Alfa" in row[1]


def test_at_additions_attach_and_record_change(sources):
    run, tmp = sources
    args = json.loads((tmp / "args.json").read_text())
    s = tmp / "src"
    r = section("www.comune.gamma.it", ALL_INDEXABLE)
    rec = {"entity_id": "00000000003", "url": r["url"], "host": r["host"], "label": "prova-2026-12-01",
           "detected": "2026-12-01T09:47:03Z", "cause": "sezione misurata in un run separato",
           "before": {"status": "at_not_measured"},
           "after": {"status": "at_compliant", "outcome": "indexable", "measured_on": "2026-12-01T09:47:03Z"},
           "resource": r}
    (s / "additions.jsonl").write_text(json.dumps(rec) + "\n", encoding="utf-8")
    args[args.index("--at-additions") + 1] = str(s / "additions.jsonl")
    out = tmp / "real-add" / "run.json"
    args[args.index("--out") + 1] = str(out)
    assert mr.main(args) == 0
    run2 = json.loads(out.read_text(encoding="utf-8"))
    g = next(x for x in run2["entities"] if x["entity_id"] == "00000000003")
    assert g["at"]["status"] == "at_compliant" and [x["url"] for x in g["at"]["resources"]] == [r["url"]]
    assert [(c["entity_id"], c["before_status"], c["after_status"]) for c in run2["changes"]] == \
        [("00000000003", "at_not_measured", "at_compliant")]
    assert any(src["name"] == "Misure AT aggiunte" for src in run2["sources"])


def test_legacy_govit_site_note_and_link_defects(sources):
    run, tmp = sources
    args = json.loads((tmp / "args.json").read_text())
    s = tmp / "src"
    _write_csv(s / "legacy.csv", ["cf", "ipa_code", "name", "category", "declared_site", "declared_host", "status",
                                  "successor", "evidence", "checked_url", "note"],
               [["00000000003", "istsc_naic00000x", "Scuola Gamma", "L33", "www.gamma.gov.it", "www.gamma.gov.it",
                 "replaced", "www.gamma.edu.it", "school_code", "https://www.gamma.edu.it/",
                 "sito dichiarato in IPA scaduto, sostituito da www.gamma.edu.it"],
                ["00000000002", "c_beta", "Comune di Beta", "L6", "www.beta.gov.it", "www.beta.gov.it", "not_found",
                 "", "", "", "sito dichiarato in IPA scaduto, sito non trovato"]])
    _write_csv(s / "defects.csv", ["cf", "cig", "notice_id", "published", "field", "link", "host", "defect"],
               [["00000000001", "B1", "A1", "2025-01-01", "documenti_di_gara_link", "https://x.gov.it/1", "x.gov.it",
                 "invalid_link_legacy_govit"],
                ["00000000001", "B2", "A2", "2025-01-02", "documenti_di_gara_link",
                 "https://redazione-sito.int.y.gov.it/2", "redazione-sito.int.y.gov.it", "invalid_link_internal_host"],
                ["00000000001", "B3", "A3", "2025-01-03", "indirizzo_internet_sa", "https://x.gov.it", "x.gov.it",
                 "invalid_link_legacy_govit"]])
    args[args.index("--legacy-govit") + 1] = str(s / "legacy.csv")
    args[args.index("--pvl-link-defects") + 1] = str(s / "defects.csv")
    out = tmp / "real-govit" / "run.json"
    args[args.index("--out") + 1] = str(out)
    assert mr.main(args) == 0
    run2 = json.loads(out.read_text(encoding="utf-8"))
    ents = {x["entity_id"]: x for x in run2["entities"]}
    a = ents["00000000001"]
    # link scritti male = violazioni con tipo proprio (Fabio 1/12 sera), solo il link ai documenti di gara; il tipo
    # prevale sullo stato del livello 1 (B1 era «bloccato ai datacenter», B2 «irraggiungibile»)
    assert (a["pvl"]["link_legacy_govit"], a["pvl"]["link_internal_host"]) == (1, 1)
    before = next(x for x in run["entities"] if x["entity_id"] == "00000000001")
    assert a["pvl"]["unreachable"] == 0 and a["pvl"]["datacenter_blocked"] == 0
    assert build.pvl_viol(a["pvl"]) == build.pvl_viol(before["pvl"]) + 1
    v = {x["violation_type"]: x["count"] for x in run2["violations"].values() if x.get("violation_type")}
    assert v["invalid_link_legacy_govit"] == 1 and v["invalid_link_internal_host"] == 1
    assert v["invalid_link_host_typo"] == 0
    assert a["confidence"]["pvl"]["confirmed"] >= 2  # confidence-0.3
    assert ents["00000000003"]["site_note"].endswith("sostituito da www.gamma.edu.it")
    assert ents["00000000002"]["site_note"].endswith("sito non trovato")
    assert any(n.startswith("Domini .gov.it scaduti: 2 enti") for n in run2["notes"])
    tile = sum(build.pvl_viol(x["pvl"]) for x in run2["entities"])
    assert tile == sum(build.cf_pvl_tally(run2["entities"]).values()) == \
        sum(v["count"] or 0 for v in run2["violations"].values() if v["product"] == "pvl")
    site = tmp / "site-govit"
    assert build.main(["--data", str(out), "--out", str(site)]) == 0
    h = (site / "enti" / "00000000001.html").read_text(encoding="utf-8")
    assert "dominio .gov.it scaduto (violazione)" in h
    viol = (site / "violazioni.html").read_text(encoding="utf-8")
    assert "link PVL a un dominio .gov.it scaduto" in viol and "refuso dell" in viol
    assert "dominio .gov.it scaduto" not in (site / "enti" / "00000000003.html").read_text(encoding="utf-8")
    assert "Sito IPA: sito dichiarato in IPA scaduto" in (site / "enti" / "00000000003.html").read_text(encoding="utf-8")


def test_tls_incomplete_chain_is_reachable_not_violation(sources):
    run, tmp = sources
    args = json.loads((tmp / "args.json").read_text())
    s = tmp / "src"
    with open(s / "level1.csv", "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([url_id("https://gare.gamma.it/5"), "gare.gamma.it", "tls_invalid", "C3",
                                "confirmed (3 days)"])
    # senza diagnosi: C3 confermato (tls_invalid non dipende dall'origine)
    out = tmp / "real-tls0" / "run.json"
    args[args.index("--out") + 1] = str(out)
    assert mr.main(args) == 0
    g0 = next(x for x in json.loads(out.read_text())["entities"] if x["entity_id"] == "00000000003")
    assert g0["pvl"]["unreachable"] == 1 and g0["pvl"]["tls_incomplete_chain"] == 0
    # con la diagnosi per host «catena incompleta» e contenuto leggibile: raggiungibile con avviso tecnico
    rows = list(csv.reader(open(s / "level1.csv", encoding="utf-8")))
    rows[0].append("tls_content_readable")
    for r in rows[1:]:
        r.append("True" if r[2] == "tls_invalid" else "")
    _write_csv(s / "level1.csv", rows[0], rows[1:])
    _write_csv(s / "tls.csv", ["host", "subtype"], [["gare.gamma.it", "tls_incomplete_chain"]])
    args += ["--tls-diagnosis", str(s / "tls.csv")]
    out = tmp / "real-tls1" / "run.json"
    args[args.index("--out") + 1] = str(out)
    assert mr.main(args) == 0
    run1 = json.loads(out.read_text())
    g = next(x for x in run1["entities"] if x["entity_id"] == "00000000003")
    assert g["pvl"]["unreachable"] == 0 and g["pvl"]["tls_incomplete_chain"] == 1
    assert build.pvl_viol(g["pvl"]) == build.pvl_viol(g0["pvl"]) - 1
    assert any(n.startswith("Catena TLS incompleta: 1 URL") for n in run1["notes"])


def test_expand_entities_enter_perimeter_as_separate_group(tmp_path):
    """Fabio 7/12/2026: i 967 enti fuori IndicePA inclusi da indicepa-expand entrano nel perimetro, gruppo a parte."""
    p = tmp_path / "extension.csv"
    p.write_text("cf,name,region,included,reason,transparency_basis,category_source,confidence,website,"
                 "website_confidence\n"
                 "11111111111,ALER X,Lombardia,true,public_economic_entity_category,art. 2-bis,ENTI,candidate,"
                 "http://aler.x.it,candidate\n"
                 "22222222222,SRL Y,Lazio,false,not_controlled,,,,,\n"
                 "33333333333,GIÀ IN IPA,Lazio,true,public_control_mef,,,,,\n", encoding="utf-8")
    rows = mr.expand_perimeter(p, {"33333333333"})
    assert [r["cf"] for r in rows] == ["11111111111"]
    assert rows[0]["ipa_site"] == "http://aler.x.it" and rows[0]["region_name"] == "Lombardia"
    assert rows[0]["expand"]["reason"] == "public_economic_entity_category"
    assert mr.expand_perimeter(tmp_path / "missing.csv", set()) == []


def test_site_fixes_note_on_entity(tmp_path):
    """T-002: il sito alternativo da cui l'imbuto ha trovato la sezione diventa una nota della scheda (non violazione)."""
    db = tmp_path / "d.sqlite"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE alt_entries(run TEXT, entity_id TEXT, source_run TEXT, source_outcome TEXT, candidate TEXT,"
              " source TEXT, detail TEXT, resolves INTEGER, outcome TEXT, level TEXT, at_url TEXT, ts TEXT,"
              " method_version TEXT)")
    c.execute("INSERT INTO alt_entries VALUES('alt','1','full','home_unreachable','https://x.it/','mail_domain','',1,"
              "'found_from_home','L0','https://x.it/at','2026-12-07T10:00:00Z','at-entry-0.1')")
    c.execute("INSERT INTO alt_entries VALUES('alt','2','full','home_unreachable','https://y.it/','ipa_stem','',1,"
              "'home_unreachable','','','2026-12-07T10:00:00Z','at-entry-0.1')")
    c.commit()
    c.close()
    fixes = mr.load_site_fixes(db)
    assert set(fixes) == {"1"}
    run = {"entities": [{"entity_id": "1", "site_note": ""}, {"entity_id": "2", "site_note": ""}]}
    assert mr.apply_site_fixes(run, fixes, {"1": "https://x.srl"}) == 1
    assert "https://x.it/" in run["entities"][0]["site_note"] and "x.srl" in run["entities"][0]["site_note"]
    assert run["entities"][0]["ipa_site_fix"]["source"] == "mail_domain" and not run["entities"][1]["site_note"]


def test_recheck_state_only_confirmed():
    assert mr.recheck_state(None) is None
    assert mr.recheck_state({"section_confirmation": "server_confirmed", "section_status": "at_not_live"}) is None
    assert mr.recheck_state({"section_confirmation": "measured", "section_status": "at_compliant"}) is None
    st, out, sig = mr.recheck_state({"section_confirmation": "confirmed", "section_status": "at_not_indexable",
                                     "section_outcome": "blocked_robots_section", "ko_days": "0", "measures": "3"})
    assert (st, out, sig["confirmation"]) == ("at_not_indexable", "blocked_robots_section", "confirmed")
    from visibilita_pa.core import confidence
    assert confidence.level(sig) == "confirmed"
    assert mr.recheck_state({"section_confirmation": "confirmed", "section_status": "at_not_live"})[0] == "at_not_live"


def test_tls_browser_ok_hosts(tmp_path):
    diag = tmp_path / "d.csv"
    diag.write_text("host,subtype\na.it,tls_unverifiable_chain\nb.it,tls_hostname_mismatch\nc.it,tls_unverifiable_chain\n")
    ch = tmp_path / "c.jsonl"
    ch.write_text('{"host": "a.it", "error": "", "status": 200}\n{"host": "b.it", "error": "", "status": 200}\n'
                  '{"host": "c.it", "error": "net::ERR_CERT_AUTHORITY_INVALID", "status": null}\n')
    assert mr.load_tls_browser_ok(diag, ch) == {"a.it"}
    assert mr.load_tls_browser_ok(diag, tmp_path / "missing.jsonl") == set()


def test_section_state_unstructured():
    r = {"discovered_via": "unstructured_page", "indexability": {"Googlebot": "indexable"}, "evidence": {}}
    assert mr.section_state(r)[0] == "at_unstructured"
    r2 = {"discovered_via": "home_link", "indexability": {"Googlebot": "indexable"}, "evidence": {}}
    assert mr.section_state(r2)[0] == "at_compliant"


def test_section_state_l5_proof_is_candidate():
    from visibilita_pa.core import confidence
    r = {"indexability": {}, "evidence": {}, "residential": {"access_scope": "datacenter_blocked", "proof": "l5_discovery"}}
    st, _, sig = mr.section_state(r)
    assert st == "at_datacenter_blocked" and confidence.level(sig) == "candidate"
    r["residential"].pop("proof")
    assert confidence.level(mr.section_state(r)[2]) == "confirmed"


def test_change_state_keeps_inferred():
    from visibilita_pa.core import confidence
    st = mr.change_state({"status": "at_datacenter_blocked", "outcome": "datacenter_blocked", "inferred": True})
    assert confidence.level(st[2]) == "candidate"
    assert confidence.level(mr.change_state({"status": "at_datacenter_blocked"})[2]) == "confirmed"


def test_foia_block_sums_runs_and_keeps_one_status(tmp_path):
    """R7: l'accesso civico entra in run.json con giri, date e un solo stato («sperimentale»)."""
    import json as _json
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(_json.dumps({"run_id": "foia-x", "created": "2026-12-05T06:51:27Z", "schema": "civic_access/1.0",
                              "entities": 3, "violation_validated": False,
                              "obligation_outcomes": {"foia_not_found": 1, "foia_compliant": 2}}))
    b.write_text(_json.dumps({"run_id": "foia-y", "created": "2026-12-07T14:29:15Z", "schema": "civic_access/1.0",
                              "entities": 1, "obligation_outcomes": {"foia_not_found": 1}}))
    blk = mr.foia_block([a, b, tmp_path / "missing.json"])
    assert blk["status"] == "experimental" and blk["violation_validated"] is False
    assert [r["run_id"] for r in blk["runs"]] == ["foia-x", "foia-y"]
    assert blk["outcomes"] == {"foia_not_found": 2, "foia_compliant": 2}
    assert mr.foia_block([tmp_path / "missing.json"]) is None
