"""visibilita_pa/registry/ipa_offices.py e tools/build_office_map.py su ingressi sintetici (decisione di Fabio del
1/12/2026: le articolazioni con CF proprio si aggregano all'ente IPA di appartenenza)."""
import csv
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_office_map as bom  # noqa: E402

from visibilita_pa.registry import ipa_offices as io  # noqa: E402

SFE_COLS = ["_id", "Codice_IPA", "Denominazione_ente", "Codice_fiscale_ente", "Nome_Categoria", "Codice_uni_uo",
            "Descrizione_uo", "Mail1", "Codice_fiscale_sfe"]
SFE = [
    ["1", "m_d", "Ministero della Difesa", "80234710582", "Ministeri", "ZZ0002", "15 Stormo", "x@difesa.it",
     "80007120399"],
    ["2", "m_d", "Ministero della Difesa", "80234710582", "Ministeri", "ZZ0001", "15 Stormo - ufficio B", "",
     "80007120399"],                                                   # stessa CF, altra UO: vale la prima per codice
    ["3", "m_d", "Ministero della Difesa", "80234710582", "Ministeri", "ZZ0003", "Gabinetto", "", "80234710582"],
    ["4", "cc", "Arma dei Carabinieri", "80236190585", "Forze di polizia", "CC0001", "Legione Allievi", "",
     "80233350588"],
    ["5", "a", "Ente A", "00000000001", "Comuni", "A00001", "Ufficio", "", "00000000077"],
    ["6", "b", "Ente B", "00000000002", "Comuni", "B00001", "Ufficio", "", "00000000077"],   # ambiguo
    ["7", "c_x", "Comune X", "00000000003", "Comuni", "X00001", "Istituzione", "", "00000000004"],  # è un ente IPA
]
IPA = [("80234710582", "m_d", "Ministero della Difesa"), ("80236190585", "cc", "Arma dei Carabinieri"),
       ("00000000001", "a", "Ente A"), ("00000000002", "b", "Ente B"), ("00000000003", "c_x", "Comune X"),
       ("00000000004", "c_y", "Comune Y"), ("80202230589", "XZR4RNHR", "Polizia di Stato")]
OVR = [  # office_cf, office_name, action, autonomy, group, parent_ipa_code, parent_cf, parent_name, reason, basis, source
    ["80019570722", "QUESTURA DI BARI", "aggregate", "office", "", "XZR4RNHR", "80202230589", "Polizia di Stato",
     "Questura", "", ""],
    ["80007120399", "15 STORMO", "aggregate", "office", "", "cc", "80236190585", "Arma dei Carabinieri",
     "SFE prevale", "", ""],
    ["11345641002", "DIFESA SERVIZI SPA", "separate", "", "", "", "", "", "società distinta", "", ""],
    ["80000000001", "UFFICIO", "aggregate", "office", "", "m_d", "99999999999", "Ministero della Difesa",
     "CF ente sbagliato", "", ""],
    # l'autonomia prevale su SFE (decisione 1/12): la Legione Allievi resta ente a sé, collegata all'Arma
    ["80233350588", "LEGIONE ALLIEVI", "separate", "autonomous", "Scuole", "", "", "", "prova",
     "sito e sezione AT propri", "at_map: https://legione.example/at"],
]


def _csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return path


@pytest.fixture
def inputs(tmp_path):
    sfe = _csv(tmp_path / "sfe.csv", SFE_COLS, SFE)
    ipa = _csv(tmp_path / "enti.csv", ["Codice_IPA", "Denominazione_ente", "Codice_fiscale_ente",
                                       "Nome_responsabile"], [[c, n, cf, "Mariolino"] for cf, c, n in IPA])
    ovr = _csv(tmp_path / "overrides.csv", io.OVERRIDE_COLUMNS, OVR)
    return tmp_path, sfe, ipa, ovr


def test_sfe_offices_and_ambiguity(inputs):
    _, sfe, _, _ = inputs
    links, ambiguous = io.read_sfe(sfe)
    assert set(links) == {"80007120399", "80233350588", "00000000004"}     # l'ente stesso (80234710582) no
    lk = links["80007120399"]
    assert (lk.parent_ipa_code, lk.parent_cf, lk.match, lk.source) == ("m_d", "80234710582", "ipa_sfe", "SFE ZZ0001")
    assert links["80233350588"].parent_ipa_code == "cc"
    assert ambiguous == {"00000000077": {"a", "b"}}


def test_build_rules(inputs):
    _, sfe, ipa, ovr = inputs
    links, rep = io.build(io.read_sfe(sfe)[0], io.read_overrides(ovr), io.read_ipa_entities(ipa))
    assert set(links) == {"80007120399", "80233350588", "80019570722"}
    assert links["80007120399"].parent_ipa_code == "m_d"                    # SFE vince sull'eccezione
    a = links["80233350588"]
    assert (a.autonomy, a.parent_ipa_code, a.parent_cf, a.group, a.basis) == \
        ("autonomous", "cc", "80236190585", "Scuole", "sito e sezione AT propri")
    assert rep["autonomous_overruling_sfe"] == ["80233350588"] and rep["offices"] == 2
    assert rep["override_shadowed_by_sfe"] == ["80007120399"]
    q = links["80019570722"]
    assert (q.match, q.parent_cf, q.parent_name, q.source) == ("override", "80202230589", "Polizia di Stato",
                                                               "Questura")
    assert rep["skipped_ipa_entity"] == ["00000000004"]                     # un ente IPA non è mai un ufficio
    assert rep["override_separate"] == ["11345641002"] and "11345641002" not in links
    assert rep["override_parent_mismatch"] == ["80000000001"]


def test_units_roll_up_into_autonomous_corps(inputs):
    _, sfe, ipa, _ = inputs
    ovr = [  # corpo autonomo collegato all'Arma; un'unità SFE dell'Arma passa al corpo, non all'Arma
        {"office_cf": "90000000001", "office_name": "Corpo X", "action": "separate", "autonomy": "autonomous",
         "group": "Corpo X", "parent_ipa_code": "cc", "parent_cf": "80236190585", "parent_name": "Arma",
         "reason": "r", "basis": "sito e AT propri", "source": "at_map: u"},
        {"office_cf": "80233350588", "office_name": "Legione", "action": "aggregate", "autonomy": "office",
         "group": "Corpo X", "parent_ipa_code": "", "parent_cf": "90000000001", "parent_name": "Corpo X",
         "reason": "unità del corpo", "basis": "", "source": ""}]
    links, rep = io.build(io.read_sfe(sfe)[0], ovr, io.read_ipa_entities(ipa))
    u = links["80233350588"]
    assert (u.autonomy, u.parent_ipa_code, u.parent_cf, u.parent_name) == ("office", "", "90000000001", "Corpo X")
    assert rep["autonomous_members"] == ["80233350588"]
    assert io.members_of(links) == {"90000000001": ["80233350588"]}
    assert io.parents_in(links, {"80236190585"}) == {}               # non si somma all'Arma
    assert [lk.office_cf for lk in io.autonomous_by_parent(links, {"80236190585"})["80236190585"]] == ["90000000001"]


def test_overrides_need_reason_and_parent(tmp_path):
    def bad(row, msg):
        p = _csv(tmp_path / "o.csv", io.OVERRIDE_COLUMNS, [row])
        with pytest.raises(ValueError, match=msg):
            io.read_overrides(p)
    bad(["1", "X", "aggregate", "office", "", "m_d", "80234710582", "M", "", "", ""], "motivo")
    bad(["1", "X", "aggregate", "office", "", "", "", "", "perché", "", ""], "appartenenza")
    bad(["1", "X", "merge", "", "", "", "", "", "perché", "", ""], "azione")
    bad(["1", "X", "separate", "autonomous", "", "", "", "", "perché", "", "at_map: x"], "base o la fonte")
    bad(["1", "X", "aggregate", "autonomous", "", "", "", "", "perché", "norma", "x"], "action=separate")
    bad(["1", "X", "separate", "maybe", "", "", "", "", "perché", "", ""], "autonomia sconosciuta")


def test_map_roundtrip_and_parents_in(inputs, tmp_path):
    _, sfe, ipa, ovr = inputs
    links, _ = io.build(io.read_sfe(sfe)[0], io.read_overrides(ovr), io.read_ipa_entities(ipa))
    io.write_map(tmp_path / "map.csv", links)
    assert io.load_map(tmp_path / "map.csv") == links
    assert io.load_map(tmp_path / "missing.csv") == {}
    assert io.parents_in(links, {"80234710582", "80236190585"}) == {"80007120399": "80234710582"}
    assert [lk.office_cf for lk in io.autonomous_by_parent(links, {"80236190585"})["80236190585"]] == ["80233350588"]
    assert "80233350588" not in io.offices_only(links)


def test_builder_report_and_no_personal_data(inputs):
    tmp, sfe, ipa, ovr = inputs
    per = _csv(tmp / "perimeter.csv", ["cf", "perimeter"],
               [["80234710582", "in"], ["80236190585", "in"], ["80007120399", "out"], ["80019570722", "out"],
                ["55555555555", "out"]])
    l0 = _csv(tmp / "l0.csv", ["entity_id", "entity_name", "cigs", "C1bis_no_pvl_notice", "C1_no_link"],
              [["80007120399", "15 STORMO", "10", "2", "1"], ["80019570722", "QUESTURA", "3", "0", "0"],
               ["55555555555", "SRL", "4", "1", "0"], ["80233350588", "LEGIONE", "6", "1", "0"]])
    out = tmp / "office-map.csv"
    assert bom.main(["--sfe", str(sfe), "--ipa", str(ipa), "--overrides", str(ovr), "--perimeter", str(per),
                     "--level0-entities", str(l0), "--out", str(out)]) == 0
    s = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    c = s["coverage"]["perimeter_out"]
    assert (c["cfs"], c["cigs"]) == (3, 17)
    assert c["by_match"]["ipa_sfe"]["cigs"] == 10 and c["by_match"]["override"]["cigs"] == 3
    assert c["by_match"]["unresolved"] == {"cfs": 1, "cigs": 4, "C1bis_no_pvl_notice": 1, "C1_no_link": 0}
    assert [p["parent_ipa_code"] for p in c["by_parent"]] == ["m_d", "XZR4RNHR"]
    assert s["coverage"]["level0_not_in_perimeter"]["cigs"] == 23             # anche i CF assenti dal perimetro
    assert s["output"]["sha256"] == bom.sha256_file(out)
    for f in (out, out.with_suffix(".json")):
        t = f.read_text(encoding="utf-8")
        assert "Mariolino" not in t and "@" not in t, f


def test_identifiers_in_english():
    for k in [*io.COLUMNS, *io.OVERRIDE_COLUMNS, *io.MATCHES, *io.ACTIONS, *io.AUTONOMIES]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k


def test_shipped_overrides_are_valid():
    rows = io.read_overrides(io.OVERRIDES)
    assert rows and len({r["office_cf"] for r in rows}) == len(rows)
    for r in rows:
        assert re.fullmatch(r"\d{11}", r["office_cf"]), r
        if r["action"] == "aggregate" or r["autonomy"] == "autonomous":
            assert re.fullmatch(r"\d{11}", r["parent_cf"]), r
        if r["autonomy"] == "autonomous":
            assert r["parent_ipa_code"], r
        if r["autonomy"] == "autonomous":
            assert r["basis"] and r["source"], r
