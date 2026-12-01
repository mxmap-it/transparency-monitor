"""indicepa-expand: estensione di IndicePA (tools/indicepa_expand/export_extension.py) e pagina pubblica, su un
database sintetico. Le cartelle di prova stanno sotto lavoro/ (regola del server: niente /tmp)."""
import csv
import json
import re
import shutil
import sqlite3
import sys
import uuid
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


def test_classificazione(work):
    d, db, at = work
    m = ext.export(db, at, d / "run", d / "offices.csv")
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
    # persone fisiche: né CF personale né impresa individuale nei file
    assert "RSSMRA80A01H501U" not in r and "00000000010" not in r
    s = m["summary"]
    # articolazioni di enti già in IPA: fuori, con l'ente; prima di «cessato» e della categoria di PA
    o = r["80007120399"]
    assert (o["included"], o["reason"], o["confidence"]) == ("false", "office_of_ipa_entity", "measured")
    assert (o["parent_ipa_code"], o["parent_cf"], o["parent_name"], o["office_match"]) == \
        ("m_d", "80234710582", "Ministero della Difesa", "ipa_sfe")
    assert (r["80019570722"]["reason"], r["80019570722"]["confidence"]) == ("office_of_ipa_entity", "candidate")
    assert r["00000000002"]["parent_name"] == "" and r["00000000002"]["office_match"] == ""
    assert s["natural_persons_excluded"] == 2 and s["entities_in_db"] == len(ENTITIES)
    assert s["included"] == 4 and s["not_included"] == 8
    assert s["not_included_by_reason"]["office_of_ipa_entity"] == 2
    assert s["not_included_by_reason"]["office_of_autonomous_entity"] == 1
    assert s["offices_by_parent"] == {"Ministero della Difesa": 1, "Parco": 1, "Polizia di Stato": 1}
    assert m["method_version"] == "indicepa-expand-extension-0.4"
    assert (r["00000000006"]["reason"], r["00000000006"]["parent_name"]) == ("office_of_autonomous_entity", "Parco")
    p = r["00000000011"]
    assert (p["included"], p["reason"], p["autonomy"], p["parent_name"], p["autonomy_basis"]) == \
        ("true", "public_administration_category", "autonomous", "Regione X", "sito e sezione AT propri")
    assert o["autonomy"] == "office" and o["autonomy_basis"] == ""
    assert s["autonomous_by_reason"] == {"public_administration_category": 1} and s["autonomous_included"] == 1
    assert s["included_by_reason"]["public_control_mef"] == 1


def test_niente_dati_personali(work):
    d, db, at = work
    ext.export(db, at, d / "run", d / "offices.csv")
    for name in ("extension.csv", "not-included.csv", "extension.json", "README.md", "manifest.json"):
        t = (d / "run" / name).read_text(encoding="utf-8")
        assert "MARIO ROSSI" not in t and "RSSMRA80A01H501U" not in t, name
        assert not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[a-z]{2,}", t), name   # email nel sito
    assert "redacted-email" in (d / "run" / "extension.csv").read_text(encoding="utf-8")


def test_export_riproducibile(work):
    d, db, at = work
    a = ext.export(db, at, d / "a", d / "offices.csv")
    b = ext.export(db, at, d / "b", d / "offices.csv")
    for name in ("extension.csv", "not-included.csv", "extension.json", "README.md"):
        assert a["files"][name]["sha256"] == b["files"][name]["sha256"], name
        assert (d / "a" / name).read_bytes() == (d / "b" / name).read_bytes()
    assert a["run_id"] == ext.RUN_ID and a["method_version"] == ext.METHOD_VERSION
    assert a["generation"]["command"] == ext.COMMAND
    assert [i["sha256"] for i in a["generation"]["inputs"]] == [ext.sha256_file(db), ext.sha256_file(at),
                                                                ext.sha256_file(d / "offices.csv")]
    assert [(i["role"], i["file"]) for i in a["generation"]["inputs"]] == \
        [("expand_db", "expand.sqlite"), ("at_map", "at.sqlite"), ("office_map", "offices.csv")]
    # fonti e provenienza di ogni colonna (richiesta di Fabio del 1/12)
    assert {s["id"] for s in a["sources"]} >= {"anac_l190", "ipa_enti", "ipa_sfe", "ausa", "mef_2023",
                                               "mim_anagrafe", "dpcm_57_2024", "office_overrides", "office_map",
                                               "legacy_govit"}
    assert set(a["column_provenance"]) == set(ext.COLUMNS)
    assert all(set(v["sources"]) <= {s["id"] for s in ext.SOURCES} for v in a["column_provenance"].values())
    readme = (d / "a" / "README.md").read_text(encoding="utf-8")
    assert "## Fonti" in readme and "## Provenienza delle colonne" in readme and "--data-root" in readme
    assert a["generated"] == TS                                     # dai dati, non dall'ora dell'esecuzione


def test_pagina_pubblica(work):
    d, db, at = work
    ext.export(db, at, d / "run", d / "offices.csv")
    out = d / "public" / "indicepa-expand"
    out.parent.mkdir(parents=True)
    out.symlink_to(d)                                               # com'era prima: link alla dashboard interna
    p = page.build(d / "run", out)
    assert not out.is_symlink()
    t = p.read_text(encoding="utf-8")
    m = json.loads((out / "data" / "manifest.json").read_text(encoding="utf-8"))
    for name in ("extension.csv", "not-included.csv", "extension.json"):
        assert (out / "data" / name).exists()
        assert m["files"][name]["sha256"] in t                      # sha256 mostrato sulla pagina
    assert ext.COMMAND in t and "github.com/mxmap-it/transparency-monitor" in t
    assert 'id="fonti"' in t and "#come-riprodurre" in t and "Dipartimento del Tesoro" in t
    assert "Vista interna" not in t
    assert "Controllo pubblico (censimento MEF 2023)" in t and "confermato" in t
    assert "Articolazione di un ente già in IPA" in t and "fatture elettroniche" in t
    assert "indicepa.gov.it/ipa-dati/dataset/unita-organizzative-che-ricevono-fatture-elettroniche" in t
    pj = json.loads((out / "data" / "page.json").read_text(encoding="utf-8"))
    assert len(pj["rows"]) == len(ENTITIES) - 2
    cats = {r[pj["cols"].index("cf")]: r[pj["cols"].index("category")] for r in pj["rows"]}
    assert cats["00000000002"] == "Amministrazione pubblica" and cats["00000000007"] == "Non indicata"
    assert t.count("</script>") == 2                                # le etichette incorporate non chiudono lo script


def test_etichette_categorie():
    assert page.category_label("SOCIETA' COOPERATIVE E CONSORZI") == "Società cooperative e consorzi"
    assert page.category_label("ENTI PUBBLICI NON ECONOMICI") == "Ente pubblico non economico"


def test_identificatori_in_inglese():
    for k in [*ext.INCLUDED_REASONS, *ext.EXCLUDED_REASONS, *ext.COLUMNS, *page.PAGE_COLS, *ext.LABELS,
              *ext.IPA_BASIS, *ext.OFFICE_CONFIDENCE, *ext.LABELS["office_match"], *ext.LABELS["autonomy"]]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k
    assert set(ext.LABELS["reason"]) == set(ext.INCLUDED_REASONS + ext.EXCLUDED_REASONS)
    assert set(page.REASON_TEXT) == set(ext.LABELS["reason"])
