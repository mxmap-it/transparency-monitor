"""IndicePA arricchito (tools/indicepa_enriched): identificatori in inglese, normalizzazioni, ordine delle versioni."""
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(f"enriched_{name}", ROOT / "tools" / "indicepa_enriched" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


b = _load("build")
c = _load("check_consumers")


def test_identificatori_in_inglese():
    for k in [f for f, _, _ in b.FIELDS] + b.CONFLICT_FIELDS + list(b.RECOMMENDATION_METRIC):
        assert re.fullmatch(r"[a-z0-9_]+", k), k


def test_normalizzazioni():
    assert b.host("https://www.Comune.Example.it:443/a/b?x") == "comune.example.it"
    assert b.host("null") == ""
    assert b.at_norm("http://www.x.it/Amministrazione-Trasparente/") == "x.it/amministrazione-trasparente"
    assert b.art2bis_norm("d.lgs. 33/2013 art. 2-bis c.2 lett. b (società in controllo pubblico)") == "c2b"
    assert b.art2bis_norm("art. 2-bis c. 3, secondo periodo") == "c3"
    assert b.art2bis_norm("d.lgs. 33/2013 art. 2-bis c.2 lett. b: le società quotate sono escluse") == "excluded_listed"
    assert b.art2bis_norm("non determinabile con le fonti attuali") == ""
    assert [b.conf_level(x) for x in ("confirmed", "measured", "candidate", "A", "B", "C")] == \
        ["V", "R", "candidato", "V", "R", "candidato"]


def test_scelta_e_conflitti():
    vals = [("e", "website", "a.it", "mxmap.it", "s1", "", "d", "V", ""),
            ("e", "website", "b.it", "transparency-monitor", "s2", "", "d", "candidato", "")]
    assert b.choose(vals, "website")[2] == "b.it"          # sito: prima il progetto canonico
    assert b.choose(vals, "region")[2] == "a.it"           # altri campi: prima il livello
    assert b.norm_for_conflict("at_art9_class", "other") == ""


def test_ordine_dei_run():
    names = ["indicepa-expand-extension-2026-12r1", "indicepa-expand-extension-2026-11",
             "indicepa-expand-extension-2026-12r2", "indicepa-expand-extension-2026-12"]
    assert max(names, key=c.run_key) == "indicepa-expand-extension-2026-12r2"
    assert c.run_key("2026-12") < c.run_key("2027-01")
