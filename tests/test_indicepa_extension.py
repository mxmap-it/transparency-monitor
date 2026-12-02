"""indicepa-expand: estensione di IndicePA (tools/indicepa_expand/export_extension.py) e pagina pubblica, su un
database sintetico. Le cartelle di prova stanno sotto lavoro/ (regola del server: niente /tmp)."""
import csv
import json
import re
import shutil
import sqlite3
import sys
import uuid
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "indicepa_expand"))
import build_public_page as page  # noqa: E402
import export_extension as ext  # noqa: E402

TS = "2026-11-20T10:00:00Z"
ENTITIES = [  # cf, nome, categoria, regione
    ("00000000001", "ACQUE SPA", "SOCIETA' PER AZIONI", "Lombardia"),
    ("00000000002", "COMUNE DI PROVA", "AMMINISTRAZIONI PUBBLICHE", "Lazio"),
    ("00000000003", "ATER PROVA", "ENTI PUBBLICI ECONOMICI", "Abruzzo"),
    ("00000000004", "BORSA SPA", "SOCIETA' PER AZIONI", "Lombardia"),
    ("00000000005", "MINORANZA SRL", "SOCIETA' A RESPONSABILITA' LIMITATA", "Veneto"),
    ("00000000006", "CIRCOLO PRIVATO", "ASSOCIAZIONI RICONOSCIUTE", "Veneto"),
    ("00000000007", "ENTE IGNOTO", "", "Molise"),
    ("00000000008", "ENTE CESSATO", "ENTI PUBBLICI NON ECONOMICI", "Puglia"),
    ("00000000009", "GIA IN IPA", "ENTI PUBBLICI NON ECONOMICI", "Puglia"),
    ("RSSMRA80A01H501U", "MARIO ROSSI", "", "Lazio"),
    ("00000000010", "DITTA INDIVIDUALE", "IMPRESE INDIVIDUALI COMMERCIALI", "Lazio"),
    ("00000000011", "PARCO REGIONALE", "ENTI PUBBLICI NON ECONOMICI", "Lazio"),
    ("80007120399", "15 STORMO", "AMMINISTRAZIONI PUBBLICHE", "Emilia-Romagna"),      # articolazione (SFE)
    ("80019570722", "QUESTURA DI BARI", "AMMINISTRAZIONI PUBBLICHE", "Puglia"),       # articolazione (eccezione)
]
FACTS = [  # cf, field, value, source, confidence
    ("00000000001", "obligation_class", "controllo_pubblico", "mef_census_2023", "confirmed"),
    ("00000000001", "mef_stato", "In liquidazione volontaria o scioglimento", "mef_census_2023", "measured"),
    ("00000000001", "control_check", "confirmed societa_trasparente @https://acque.example", "site_crawl", "measured"),
    ("00000000001", "website", "https://acque.example", "anac_l190_host", "measured"),
    ("00000000001", "address", "VIA ROMA 1, 20100, MILANO (MILANO)", "ausa", "measured"),
    ("00000000004", "obligation_class", "quotata", "mef_census_2023", "measured"),
    ("00000000005", "obligation_class", "partecipata_minoritaria", "mef_census_2023", "measured"),
    ("00000000008", "ausa_stato", "CESSATO", "ausa", "measured"),
    ("00000000009", "reconcile_class", "in_ipa", "ipa_reconcile", "measured"),
    ("00000000011", "obligation_class", "partecipata_minoritaria", "mef_census_2023", "measured"),
    ("80007120399", "ausa_stato", "CESSATO", "ausa", "measured"),                      # l'articolazione prevale
    ("00000000002", "website", "https://prova.example/contatti?mail=uffici@prova.example", "anac_l190_host",
     "candidate"),
    ("00000000002", "at_url", "https://prova.example/trasparenza", "beta_probe", "candidate"),
]


@pytest.fixture
def work():
    d = ROOT / "lavoro" / "pytest-extension" / uuid.uuid4().hex[:8]
    d.mkdir(parents=True)
    db = d / "expand.sqlite"
    con = sqlite3.connect(db)
    con.executescript("""
        CREATE TABLE entities(cf TEXT PRIMARY KEY, name TEXT, category TEXT, region TEXT, status TEXT,
                              first_seen TEXT, last_seen TEXT);
        CREATE TABLE facts(cf TEXT, field TEXT, value TEXT, source TEXT, confidence TEXT, first_seen TEXT,
                           last_seen TEXT, PRIMARY KEY (cf, field, value, source));
        CREATE TABLE log(ts TEXT, cf TEXT, field TEXT, value TEXT, source TEXT, action TEXT);""")
    con.executemany("INSERT INTO entities VALUES (?,?,?,?,'not_in_ipa_known',?,?)",
                    [e + (TS, TS) for e in ENTITIES])
    con.executemany("INSERT INTO facts VALUES (?,?,?,?,?,?,?)", [f + (TS, TS) for f in FACTS])
    con.commit()
    con.close()
    at = d / "at.sqlite"
    con = sqlite3.connect(at)
    con.execute("CREATE TABLE maps(entity_id TEXT PRIMARY KEY, ts TEXT, data TEXT)")
    res = [{"kind": "at_section", "url": "https://trasparenza.example/error.html", "role": "primary"},
           {"kind": "at_section", "url": "https://acque.example/societa-trasparente", "role": "secondary",
            "accessibility": "ok_reachable"}]
    con.execute("INSERT INTO maps VALUES ('00000000001', ?, ?)", (TS, json.dumps({"resources": res})))
    con.commit()
    con.close()
    from visibilita_pa.registry import ipa_offices
    with open(d / "offices.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(ipa_offices.COLUMNS)
        w.writerow(["80007120399", "15 Stormo", "m_d", "80234710582", "Ministero della Difesa", "ipa_sfe", "SFE X"])
        w.writerow(["80019570722", "QUESTURA DI BARI", "XZR4RNHR", "80202230589", "Polizia di Stato", "override",
                    "Questura", "office", "", ""])
        # unità di un ente autonomo (0.4): esce con office_of_autonomous_entity
        w.writerow(["00000000006", "Circolo", "", "00000000011", "Parco", "override", "unità", "office", "Parco", ""])
        # ente autonomo collegato (0.3): resta classificato come ogni altro ente
        w.writerow(["00000000011", "Parco", "r_x", "80000000000", "Regione X", "override", "at_map: https://p.example/at",
                    "autonomous", "", "sito e sezione AT propri"])
    yield d, db, at
    shutil.rmtree(d, ignore_errors=True)
    try:
        d.parent.rmdir()
    except OSError:
        pass


def rows_by_cf(out: Path) -> dict:
    rows = {}
    for name in ("extension.csv", "not-included.csv"):
        with open(out / name, newline="", encoding="utf-8") as f:
            rows.update({r["cf"]: r for r in csv.DictReader(f)})
    return rows


def export(d, db, at, out="run", status=None, baseline=None):
    # data_root = cartella di prova: niente sha256 delle copie in lavoro/ (veloce, fonti senza sha nel manifest)
    return ext.export(db, at, d / out, d / "offices.csv", data_root=d, status_path=status, baseline=baseline)


def test_classificazione(work):
    d, db, at = work
    m = export(d, db, at)
    r = rows_by_cf(d / "run")
    assert (r["00000000001"]["included"], r["00000000001"]["reason"], r["00000000001"]["confidence"]) == \
        ("true", "public_control_mef", "confirmed")
    assert r["00000000001"]["in_liquidation"] == "true"
    assert "lett. c" in r["00000000001"]["ipa_basis"]                       # società a controllo pubblico
    assert r["00000000001"]["municipality"] == "Milano"
    # la pagina di errore non è una sezione AT (rules.py): resta quella valida
    assert r["00000000001"]["at_section_url"] == "https://acque.example/societa-trasparente"
    assert r["00000000001"]["at_section_source"] == "at_map"
    assert (r["00000000002"]["reason"], r["00000000002"]["confidence"]) == ("public_administration_category",
                                                                            "candidate")
    assert r["00000000002"]["at_section_source"] == "beta_probe"
    assert r["00000000003"]["reason"] == "public_economic_entity_category"
    assert r["00000000003"]["ipa_basis"] == "da verificare"
    assert (r["00000000004"]["included"], r["00000000004"]["reason"]) == ("false", "listed_company")
    assert r["00000000005"]["reason"] == "minority_stake"
    assert r["00000000006"]["reason"] == "office_of_autonomous_entity"
    assert r["00000000007"]["reason"] == "undetermined_category"
    assert r["00000000008"]["reason"] == "ceased"
    assert r["00000000009"]["reason"] == "already_in_ipa"
    # amministrazione pubblica per categoria anche se il MEF la vede come partecipata di minoranza
    assert (r["00000000011"]["included"], r["00000000011"]["reason"]) == ("true", "public_administration_category")
    # 0.5.2: persone fisiche e imprese individuali tra le non incluse, con i dati originali e il loro motivo
    assert (r["RSSMRA80A01H501U"]["included"], r["RSSMRA80A01H501U"]["reason"], r["RSSMRA80A01H501U"]["name"]) == \
        ("false", "natural_person", "MARIO ROSSI")
    di = r["00000000010"]
    assert (di["included"], di["reason"], di["category_source"], di["rule_id"]) == \
        ("false", "individual_enterprise", "IMPRESE INDIVIDUALI COMMERCIALI", "individual_enterprise_source")
    s = m["summary"]
    # articolazioni di enti già in IPA: fuori, con l'ente; prima di «cessato» e della categoria di PA
    o = r["80007120399"]
    assert (o["included"], o["reason"], o["confidence"]) == ("false", "office_of_ipa_entity", "measured")
    assert (o["parent_ipa_code"], o["parent_cf"], o["parent_name"], o["office_match"]) == \
        ("m_d", "80234710582", "Ministero della Difesa", "ipa_sfe")
    assert (r["80019570722"]["reason"], r["80019570722"]["confidence"]) == ("office_of_ipa_entity", "candidate")
    assert r["00000000002"]["parent_name"] == "" and r["00000000002"]["office_match"] == ""
    assert s["not_organisations"] == {"natural_person": 1, "individual_enterprise": 1}
    assert s["entities_in_db"] == len(ENTITIES) and s["rows"] == len(ENTITIES)
    assert s["organisations"] == len(ENTITIES) - 2
    assert s["included"] == 4 and s["not_included"] == 10
    assert s["not_included_by_reason"]["office_of_ipa_entity"] == 2
    assert s["not_included_by_reason"]["office_of_autonomous_entity"] == 1
    assert s["offices_by_parent"] == {"Ministero della Difesa": 1, "Parco": 1, "Polizia di Stato": 1}
    assert m["method_version"] == "indicepa-expand-extension-0.5.2"
    # regola e legame con l'ente (0.5)
    assert (o["rule_id"], o["parent_relation"]) == ("office_ipa_sfe", "office_of")
    assert r["80019570722"]["rule_id"] == "office_override"
    assert (r["00000000006"]["rule_id"], r["00000000006"]["parent_relation"]) == ("office_autonomous_override", "unit_of")
    assert r["00000000011"]["parent_relation"] == "linked_to"
    assert r["00000000001"]["rule_id"] == "mef_public_control" and r["00000000008"]["rule_id"] == "ceased_ausa_mef"
    assert r["00000000009"]["rule_id"] == "ipa_reconcile" and r["00000000007"]["rule_id"] == "fallback_undetermined"
    assert {x["id"] for x in m["rules"]} == {r_["rule_id"] for r_ in r.values()}
    assert all(x["sources"] for x in m["rules"])
    assert (r["00000000006"]["reason"], r["00000000006"]["parent_name"]) == ("office_of_autonomous_entity", "Parco")
    p = r["00000000011"]
    assert (p["included"], p["reason"], p["autonomy"], p["parent_name"], p["autonomy_basis"]) == \
        ("true", "public_administration_category", "autonomous", "Regione X", "sito e sezione AT propri")
    assert o["autonomy"] == "office" and o["autonomy_basis"] == ""
    assert s["autonomous_by_reason"] == {"public_administration_category": 1} and s["autonomous_included"] == 1
    assert s["included_by_reason"]["public_control_mef"] == 1


def test_dati_delle_fonti_originali(work):
    """0.5.2 (Fabio, 2/12/2026): i dati delle fonti pubbliche si pubblicano come sono, nessuna riga tolta."""
    d, db, at = work
    export(d, db, at)
    for name in ("not-included.csv", "extension.json"):
        t = (d / "run" / name).read_text(encoding="utf-8")
        assert "MARIO ROSSI" in t and "RSSMRA80A01H501U" in t and "DITTA INDIVIDUALE" in t, name
    t = (d / "run" / "extension.csv").read_text(encoding="utf-8")
    assert "https://prova.example/contatti?mail=uffici@prova.example" in t     # sito come nella fonte
    assert "redacted" not in t


def test_export_riproducibile(work):
    d, db, at = work
    st = status_table(d)
    a = export(d, db, at, "a", st)
    b = export(d, db, at, "b", st)
    for name in ("extension.csv", "not-included.csv", "extension.json", "README.md", ext.CHANGES_FILE):
        assert a["files"][name]["sha256"] == b["files"][name]["sha256"], name
        assert (d / "a" / name).read_bytes() == (d / "b" / name).read_bytes()
    assert a["run_id"] == ext.RUN_ID and a["method_version"] == ext.METHOD_VERSION
    assert a["generation"]["command"] == ext.COMMAND
    assert [i["sha256"] for i in a["generation"]["inputs"]] == [ext.sha256_file(db), ext.sha256_file(at),
                                                                ext.sha256_file(d / "offices.csv"), ext.sha256_file(st)]
    assert [(i["role"], i["file"]) for i in a["generation"]["inputs"]] == \
        [("expand_db", "expand.sqlite"), ("at_map", "at.sqlite"), ("office_map", "offices.csv"),
         ("entity_status", "status.csv")]
    # sha256 della mappa degli uffici e dello stato dal file passato all'export (0.5.1, verifica della riproduzione)
    srcs = {s["id"]: s for s in a["sources"]}
    assert srcs["office_map"]["sha256"] == ext.sha256_file(d / "offices.csv")
    assert srcs["entity_status"]["sha256"] == ext.sha256_file(st)
    assert srcs["ipa_ou_20261201"]["path"].endswith("ou-reduced.csv")        # la fonte delle regole sugli uffici statali
    assert srcs["ipa_ou"]["path"].endswith("ou-ministries.json")
    assert srcs["mim_school_registry"]["files"]                                # fonti con più file: elenco nel manifest
    # fonti e provenienza di ogni colonna (richiesta di Fabio del 1/12)
    assert {s["id"] for s in a["sources"]} >= {"anac_l190", "ipa_enti", "ipa_sfe", "ausa", "mef_2023",
                                               "ipa_ou_20261201", "dpcm_57_2024", "office_overrides", "office_map",
                                               "legacy_govit", "office_rules", "entity_status", "mim_school_registry",
                                               "ipa_pec_history", "anac_cig_2024_2025", "istat_suppressed"}
    assert set(a["column_provenance"]) == set(ext.COLUMNS)
    assert all(set(v["sources"]) <= {s["id"] for s in a["sources"]} for v in a["column_provenance"].values())
    assert a["status"] == "published" and a["baseline_run_id"] == ext.BASELINE_RUN_ID
    readme = (d / "a" / "README.md").read_text(encoding="utf-8")
    assert "## Fonti" in readme and "## Provenienza delle colonne" in readme and "--data-root" in readme
    assert a["generated"] == TS                                     # dai dati, non dall'ora dell'esecuzione


def status_table(d: Path) -> Path:
    """Tabella delle regole sintetica (formato di visibilita_pa/registry/entity_status.csv)."""
    p = d / "status.csv"
    rows = [  # cf, rule_id, reason, flags, parent_ipa_code, parent_cf, parent_name, relation, confidence, evidence
        ["00000000002", "municipality_merged", "merged_into_ipa_entity", "", "c_x", "00000000099", "Comune Nuovo",
         "successor", "measured", "ISTAT: soppresso"],
        ["00000000003", "health_reform", "ceased", "", "", "", "", "", "candidate", "legge regionale"],
        ["00000000001", "", "", "liquidation_no_cig", "", "", "", "", "", "nessun CIG"],
        ["00000000007", "professional_order_include", "public_administration_category", "", "", "", "", "",
         "candidate", "ordine professionale"],
        ["80007120399", "school_ipa_history", "ceased", "", "", "", "", "", "measured", "non vale: è un'articolazione"],
    ]
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cf", "name", "rule_id", "reason", "flags", "parent_ipa_code", "parent_cf", "parent_name",
                    "parent_relation", "confidence", "evidence"])
        for x in rows:
            w.writerow([x[0], ""] + x[1:])
    return p


def test_regole_di_sfoltimento(work):
    d, db, at = work
    base = export(d, db, at, "base")
    m = export(d, db, at, "run", status_table(d), d / "base")
    r = rows_by_cf(d / "run")
    x = r["00000000002"]
    assert (x["included"], x["reason"], x["rule_id"], x["parent_relation"], x["parent_ipa_code"]) == \
        ("false", "merged_into_ipa_entity", "municipality_merged", "successor", "c_x")
    assert x["rule_evidence"] == "ISTAT: soppresso" and x["confidence"] == "measured"
    assert (r["00000000003"]["reason"], r["00000000003"]["confidence"]) == ("ceased", "candidate")
    assert (r["00000000007"]["included"], r["00000000007"]["reason"]) == ("true", "public_administration_category")
    # una segnalazione non cambia il motivo
    assert (r["00000000001"]["reason"], r["00000000001"]["flags"]) == ("public_control_mef", "liquidation_no_cig")
    assert r["00000000001"]["rule_evidence"].startswith("segnalazione:")
    # l'articolazione prevale sulla regola
    assert r["80007120399"]["reason"] == "office_of_ipa_entity"
    # file dei cambiamenti: motivo vecchio e nuovo per CF
    with open(d / "run" / ext.CHANGES_FILE, newline="", encoding="utf-8") as f:
        ch = {c["cf"]: c for c in csv.DictReader(f)}
    assert set(ch) == {"00000000002", "00000000003", "00000000007"}
    assert (ch["00000000002"]["from_reason"], ch["00000000002"]["to_reason"]) == ("public_administration_category",
                                                                                  "merged_into_ipa_entity")
    assert m["changes"]["changed_reason"] == 3 and m["changes"]["new"] == 0
    assert m["changes"]["included_to_not_included"] == 2 and m["changes"]["not_included_to_included"] == 1
    assert base["summary"]["by_outcome"]["included"] == 4 and m["summary"]["by_outcome"]["included"] == 3
    assert m["summary"]["flags"] == {"liquidation_no_cig": 1}
    with pytest.raises(ValueError):          # motivo sconosciuto nella tabella
        bad = d / "bad.csv"
        bad.write_text("cf,name,rule_id,reason,flags,parent_ipa_code,parent_cf,parent_name,parent_relation,confidence,"
                       "evidence\n00000000002,,x,pippo,,,,,,,\n", encoding="utf-8")
        ext.load_status(bad)


def test_pagina_pubblica(work):
    d, db, at = work
    export(d, db, at, "base")
    export(d, db, at, "run", status_table(d), d / "base")
    out = d / "public" / "indicepa-expand"
    out.parent.mkdir(parents=True)
    out.symlink_to(d)                                               # com'era prima: link alla dashboard interna
    p = page.build(d / "run", out, d / "base")
    assert not out.is_symlink()
    t = p.read_text(encoding="utf-8")
    m = json.loads((out / "data" / "manifest.json").read_text(encoding="utf-8"))
    for name in ("extension.csv", "not-included.csv", "extension.json", ext.CHANGES_FILE):
        assert (out / "data" / name).exists()
        assert m["files"][name]["sha256"] in t                      # sha256 mostrato sulla pagina
    assert ext.COMMAND in t and "github.com/mxmap-it/transparency-monitor" in t
    assert 'id="explore"' in t and 'id="changes"' in t and 'id="rules"' in t and "#come-riprodurre" in t
    assert "Classificazione proposta, non validata giuridicamente" in t and "Dipartimento del Tesoro" in t
    assert 'data-apply="rule=municipality_merged"' in t.replace("'", '"')
    # numeri statici = manifest
    assert f">{m['summary']['organisations']}<" in t and "Da iscrivere in IndicePA" in t
    # una sola <script>, e la CSP ne porta l'hash
    js = re.search(r"<script>(.*)</script>", t, re.S).group(1)
    import base64
    import hashlib
    h = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    assert f"script-src 'sha256-{h}'" in t and t.count("</script>") == 1
    pj = json.loads((out / "data" / "page.json").read_text(encoding="utf-8"))
    assert pj["schema"] == "indicepa-expand.page/3" and len(pj["rows"]) == m["entities"] == len(ENTITIES)
    cols = pj["columns"]
    reasons = [x["code"] for x in pj["dims"]["reason"]]
    got = Counter(reasons[r_[cols.index("reason")]] for r_ in pj["rows"])
    exp = Counter({**m["summary"]["included_by_reason"], **m["summary"]["not_included_by_reason"]})
    assert +got == +exp
    cats = {r_[cols.index("cf")]: pj["dims"]["category"][r_[cols.index("cat")]]["label"] for r_ in pj["rows"]}
    assert cats["00000000002"] == "Amministrazione pubblica" and cats["00000000007"] == "Non indicata"
    prev = {r_[cols.index("cf")]: r_[cols.index("prev")] for r_ in pj["rows"]}
    assert prev["00000000002"] >= 0 and prev["00000000004"] == -1      # cambiata / invariata
    assert "@" not in (out / "data" / "page.json").read_text(encoding="utf-8")
    det = json.loads((out / "data" / "details.json").read_text(encoding="utf-8"))
    assert det["00000000002"] == "ISTAT: soppresso"
    first = (out / "data" / "page.json").read_bytes()
    page.build(d / "run", out, d / "base")
    assert (out / "data" / "page.json").read_bytes() == first and p.read_text(encoding="utf-8") == t


def test_etichette_categorie():
    assert page.category_label("SOCIETA' COOPERATIVE E CONSORZI") == "Società cooperative e consorzi"
    assert page.category_label("ENTI PUBBLICI NON ECONOMICI") == "Ente pubblico non economico"


def test_identificatori_in_inglese():
    for k in [*ext.INCLUDED_REASONS, *ext.EXCLUDED_REASONS, *ext.COLUMNS, *ext.LABELS,
              *ext.IPA_BASIS, *ext.OFFICE_CONFIDENCE, *ext.LABELS["office_match"], *ext.LABELS["autonomy"]]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k
    assert set(ext.LABELS["reason"]) == set(ext.INCLUDED_REASONS + ext.EXCLUDED_REASONS)
    assert set(ext.REASON_EXPLANATION) == set(ext.LABELS["reason"]) == set(ext.REASON_OUTCOME)
    assert set(ext.REASON_PRECEDENCE) == set(ext.REASON_OUTCOME)
    for k in [*ext.CHANGE_COLUMNS, *ext.LABELS["parent_relation"], *ext.LABELS["flags"], *ext.LABELS["rule"]]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k
