"""Registro delle versioni (visibilita_pa/core/versions.py, W1-14): codice e METODO.md nelle due direzioni.

- codice → METODO: ogni versione dichiarata nel codice (costanti e method_version scritti nei builder) ha una riga nel
  Registro delle revisioni;
- METODO → codice: ogni componente dichiara nel codice l'ultima versione registrata; ogni famiglia registrata ha un
  componente; i titoli delle sezioni citano la versione corrente.
Le differenze già note (`versions.KNOWN`, con il pacchetto che le chiude) sono xfail non stretti: quando un pacchetto le
corregge diventano XPASS e la voce va tolta da KNOWN (`python -m visibilita_pa.core.versions` la segnala come
`resolved`)."""
import re

import pytest

from visibilita_pa.core import versions as v

FINDINGS = v.check()


def _params(kinds):
    seen, out = set(), []
    for f in FINDINGS:
        if f.kind not in kinds or f.id in seen:
            continue
        seen.add(f.id)
        marks = [pytest.mark.xfail(reason=f"{v.KNOWN[f.id][0]}: {v.KNOWN[f.id][1]}", strict=False)] if f.id in v.KNOWN else []
        out.append(pytest.param(f.id, id=f.id, marks=marks))
    return out


def _bad(fid):
    return [f for f in FINDINGS if f.id == fid and f.status not in ("ok", "resolved", "excluded")]


@pytest.mark.parametrize("fid", _params({"unregistered"}))
def test_code_versions_are_registered(fid):
    bad = _bad(fid)
    assert not bad, f"{bad[0].found} non ha una riga nel Registro delle revisioni di METODO.md ({bad[0].extra})"


@pytest.mark.parametrize("fid", _params({"code"}))
def test_code_declares_current_version(fid):
    bad = _bad(fid)
    assert not bad, f"il codice dichiara {bad[0].found}, METODO.md è a {bad[0].expected} ({bad[0].extra})"


@pytest.mark.parametrize("fid", _params({"no_constant"}))
def test_component_has_code_constant(fid):
    assert not _bad(fid), "la versione non viaggia negli esiti: nessuna costante nel codice"


@pytest.mark.parametrize("fid", _params({"heading"}))
def test_metodo_headings_cite_current_version(fid):
    bad = _bad(fid)
    assert not bad, f"titolo «{bad[0].extra.get('heading')}»: {bad[0].found} invece di {bad[0].expected}"


@pytest.mark.parametrize("fid", _params({"monitor"}))
def test_monitor_method_version_from_registry(fid):
    bad = _bad(fid)
    assert not bad, f"method_version scritto a mano: «{bad[0].found}» invece di «{bad[0].expected}»"


@pytest.mark.parametrize("fid", _params({"fallback"}))
def test_published_runs_do_not_fall_back_to_metodo_title(fid):
    bad = _bad(fid)
    assert not bad, (f"{v.PUBLISH_SCRIPT}: senza «metodo» nel summary il manifest prende la versione del titolo di "
                     "METODO.md (AT 1.x)")


def test_every_registered_family_has_a_component():
    assert not [f.found for f in FINDINGS if f.kind == "family"]


def test_exclusions_are_declared_not_missing():
    ex = [f for f in FINDINGS if f.kind == "excluded"]
    assert {f.component for f in ex} == {"rup-regex"}
    assert all(f.status == "excluded" and "nessuna comunicazione" in f.note for f in ex)


def test_monitor_method_version_lists_monitor_components():
    mv = v.monitor_method_version()
    fams = [v.family_of(p) for p in v.parts(mv)]
    assert fams == [c.key for c in v.monitor_components() if v.current(c.key)]
    assert {"at-map", "pvl-L1", "albo", "pvl-home-check"} <= set(fams)


@pytest.mark.parametrize("raw,expected", [
    ("at-map-0.3", ("at-map", "0.3")), ("pvl-L1-0.3", ("pvl-L1", "0.3")), ("1.3.0", ("core", "1.3.0")),
    ("1.1.0-beta", ("core", "1.1.0-beta")), ("albo-1", ("albo", "1")), ("at-map-0.2 (regole 1/12)", ("at-map", "0.2")),
    ("indicepa-expand-extension-0.4", ("indicepa-expand-extension", "0.4")), ("pvl-L1-campione", None),
    ("dashboard R1.4", None)])
def test_split_version(raw, expected):
    assert v.split_version(raw) == expected


def test_parts_and_order():
    assert v.parts("pvl-0.1+exemptions-0.1") == ["pvl-0.1", "exemptions-0.1"]
    assert v.parts("at-map-0.3 · albo-1") == ["at-map-0.3", "albo-1"]
    assert v.parts("confidence-0.1 (proposta)") == ["confidence-0.1"]
    assert v.order_key("1.1.0-beta") < v.order_key("1.1.0") < v.order_key("1.2.0") < v.order_key("1.10.0")


def test_registry_parser_on_synthetic_metodo(tmp_path):
    md = tmp_path / "METODO.md"
    md.write_text("# Metodo — versione 2.0.0 (x)\n\n## Mappa, versione at-map-0.4 (y)\n\n## Registro delle revisioni\n"
                  "| versione | data | cambiamento |\n|---|---|---|\n| at-map-0.4 | 2026-12-02 | a |\n"
                  "| at-map-0.10 | 2026-12-03 | b |\n| 2.0.0 | 2026-12-02 | c |\n| pvl-L1-campione | 2026-11-05 | d |\n\n"
                  "testo\n", encoding="utf-8")
    assert v.title_version(md.read_text(encoding="utf-8")) == "2.0.0"
    assert v.current("at-map", md) == "at-map-0.10" and v.current("core", md) == "2.0.0"
    assert v.headings(md.read_text(encoding="utf-8"))[1] == ("Mappa, versione at-map-0.4 (y)", "at-map-0.4")
    assert {r.raw for r in v.registry_rows(md.read_text(encoding="utf-8"))} >= {"pvl-L1-campione"}


def test_read_locator_forms(tmp_path):
    (tmp_path / "m.py").write_text('"""at-map-9.9 nel docstring non conta"""\nMETHOD = "x-0.1"\nOTHER = f"{METHOD}"\n'
                                   'D = {"method_version": "a-1", "confidence_version": "c-1"}\n'
                                   'E = {"method_version": compute()}\n', encoding="utf-8")
    (tmp_path / "m.json").write_text('{"version": "invariance-0.1"}', encoding="utf-8")
    assert v.read_locator("m.py::METHOD", tmp_path) == ["x-0.1"]
    assert v.read_locator("m.py::OTHER", tmp_path) == [v.DYNAMIC]
    assert v.read_locator("m.py::MISSING", tmp_path) == []
    assert v.read_locator("m.py::dict:method_version", tmp_path) == ["a-1", v.DYNAMIC]
    assert v.read_locator("m.py::dict:method_version&confidence_version", tmp_path) == ["a-1"]
    assert v.read_locator("m.json::json:version", tmp_path) == ["invariance-0.1"]
    assert v.read_locator("missing.py::X", tmp_path) == []


def test_title_version_is_what_publish_run_reads():
    # scripts/publish_run.sh legge la versione dal titolo di METODO.md: deve essere la corrente della famiglia core
    assert v.title_version(v.metodo_text()) == v.current(v.CORE)


def test_identifiers_in_english():
    for c in v.COMPONENTS:
        assert re.fullmatch(r"[A-Za-z0-9-]+", c.key), c.key
    for k in v.KNOWN:
        assert re.fullmatch(r"[a-z_]+:[A-Za-z0-9_./:&-]+", k), k


METODO_DATED = ("# Metodo — versione 1.3.0\n\n## Mappa AT, versione at-map-0.2 (x)\n\n### Ricontrollo, versione at-map-0.3\n\n"
                "## Registro delle revisioni\n| versione | data | cambiamento |\n|---|---|---|\n"
                "| 1.3.0 | 2026-11-05 | a |\n| at-map-0.2 | 2026-11-06 | b |\n| at-map-0.3 | 2026-12-02 | c |\n"
                "| pvl-L1-0.2 | 2026-11-06 | d |\n| pvl-L1-0.3 | 2026-12-01 | e |\n"
                "| office-aggregation-0.3 | 2026-11-20 | f |\n| office-aggregation-0.4 | 2026-12-02 | g |\n"
                "| albo-1 | 2026-12-01 | h |\n")


def test_run_method_version_keeps_input_versions(tmp_path):
    """Un run con dati già misurati dichiara le versioni dei suoi ingressi (non le correnti) e, per le regole del
    build, quelle registrate alla data del build (correzione della verifica di W1-14; critico §5 C)."""
    md = tmp_path / "METODO.md"
    md.write_text(METODO_DATED, encoding="utf-8")
    assert v.current("at-map", md) == "at-map-0.3" and v.current("at-map", md, as_of="2026-12-01") == "at-map-0.2"
    mv, problems = v.run_method_version(["at-map-0.2", "pvl-L1-0.2+exemptions-9.9", ""], as_of="2026-12-01", path=md)
    parts = v.parts(mv)
    assert "at-map-0.2" in parts and "pvl-L1-0.2" in parts           # dati misurati: versione dell'ingresso
    assert "office-aggregation-0.3" in parts and "albo-1" in parts   # regole del build: in vigore al 1/12
    assert not any(p.startswith("at-discovery") for p in parts)      # dato non usato dal run: fuori
    assert [p for p in problems if "exemptions-9.9" in p]            # versione senza riga nel registro
    order = [c.key for c in v.monitor_components()]
    fams = [v.family_of(p) for p in parts]
    assert set(fams) <= set(order) and fams == sorted(fams, key=order.index)  # ordine della tabella
    _, problems = v.run_method_version(["pvl-L1-0.2", "pvl-L1-0.3"], path=md)
    assert [p for p in problems if "versioni diverse" in p]
    # il dummy e i run nuovi: versioni correnti
    assert "at-map-0.3" in v.parts(v.monitor_method_version(md))


def test_resolved_only_when_every_occurrence_is_aligned(tmp_path, monkeypatch):
    """Due titoli della stessa famiglia, uno aggiornato e uno no: la voce di KNOWN resta nota, non «risolta»."""
    md = tmp_path / "METODO.md"
    md.write_text(METODO_DATED, encoding="utf-8")
    monkeypatch.setitem(v.KNOWN, "heading:at-map", ("W0-0", "titolo vecchio"))
    rows = [f for f in v.check(tmp_path, md) if f.id == "heading:at-map"]
    assert {f.status for f in rows} == {"known", "ok"}


def test_publish_fallback_detection(tmp_path):
    s = tmp_path / v.PUBLISH_SCRIPT
    s.parent.mkdir(parents=True)
    assert v.publish_fallback(tmp_path) is None
    s.write_text('M=$(head -1 METODO.md)\nm={"method_version":summary.get("metodo",metodo)}\n', encoding="utf-8")
    assert v.publish_fallback(tmp_path) is True
    s.write_text('m={"method_version":summary["method_version"]}\n', encoding="utf-8")
    assert v.publish_fallback(tmp_path) is False


def test_known_entry_with_computed_value_is_resolved(tmp_path, monkeypatch):
    """Una voce nota su una costante che il codice ora calcola (letta dal registro) risulta risolta, non «ok» muta."""
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools/legacy_govit.py").write_text('S = {"method": versions.current("legacy-govit")}\n', encoding="utf-8")
    md = tmp_path / "METODO.md"
    md.write_text(METODO_DATED, encoding="utf-8")
    fid = "code:legacy-govit:tools/legacy_govit.py::dict:method"
    monkeypatch.setitem(v.KNOWN, fid, ("W0-0", "letterale vecchio"))
    assert [f.status for f in v.check(tmp_path, md) if f.id == fid] == ["resolved"]
