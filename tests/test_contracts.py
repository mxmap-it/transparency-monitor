"""Test dei contratti dati (R0.6): gli schemi si caricano, il validatore funziona, gli artefatti reali validano."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.core import contracts  # noqa: E402
from visibilita_pa.products.at import outcome as esito  # noqa: E402

FIX = Path(__file__).parent / "fixture"

MANIFEST_OK = {"schema": "transparency-monitor.run-manifest/0.1", "run_id": "2026-11-pilot",
               "generated": "2026-11-04T18:41:52Z", "method_version": "1.2.0",
               "code": {"repo": "x", "commit": "abc1234"}, "entities": 223,
               "files": {"entities.csv": {"sha256": "0" * 64, "bytes": 1}},
               "immutable": True, "license": "CC BY 4.0"}


# schemi dei rilasci pubblici: `<versione>.json` con $id a URL completo, già citato nei rilasci (non si rinominano)
RELEASE_SCHEMAS = {"indicepa_enriched"}


def test_tutti_gli_schemi_si_caricano():
    # ogni versione di ogni schema (schemas/<nome>/<versione>.schema.json) si carica e dichiara il suo $id
    for d in sorted((Path(__file__).resolve().parents[1] / "schemas").iterdir()):
        if d.name in RELEASE_SCHEMAS:
            continue
        versions = [p.name[: -len(".schema.json")] for p in d.glob("*.schema.json")]
        assert versions, d
        for v in versions:
            assert contracts.load(d.name, v).get("$id") == f"{d.name}/{v}"


def test_schemi_dei_rilasci_si_caricano():
    # schemas/<nome>/<versione semver>.json: JSON valido, $id = URL pubblico del file, version = nome del file
    import json
    for name in sorted(RELEASE_SCHEMAS):
        d = Path(__file__).resolve().parents[1] / "schemas" / name
        files = sorted(d.glob("*.json"))
        assert files, d
        for f in files:
            body = json.loads(f.read_text(encoding="utf-8"))
            assert body["$id"] == f"https://github.com/mxmap-it/transparency-monitor/schemas/{name}/{f.name}", f
            assert body["version"] == f.stem, f


def test_run_manifest_valido_e_invalido():
    contracts.validate(MANIFEST_OK, "run_manifest")
    rotto = dict(MANIFEST_OK, immutable=False)
    del rotto["method_version"]
    try:
        contracts.validate(rotto, "run_manifest")
        raise AssertionError("doveva fallire")
    except ValueError as e:
        assert "method_version" in str(e) and "immutable" in str(e)


def test_esiti_reali_validano_outcome():
    for f in sorted((FIX / "misure").glob("*.json")):
        k = esito.classifica(json.loads(f.read_text(encoding="utf-8")))
        contracts.validate(k, "outcome")


def test_riepilogo_pilota_valida_run_export():
    r = {"schema": "visibilita-pa.at.riepilogo/1", "run": "2026-11-pilota", "metodo": "1.2.0",
         "generato": "2026-11-04T18:41:52Z", "enti": 223, "esiti": {"accessibile": 78}}
    contracts.validate(r, "run_export")


def test_at_map_valida():
    contracts.validate({"entity_id": "00000000000", "resources": [
        {"resource_id": "r1", "kind": "at_section", "host": "trasparenza.comune.x.it",
         "relation": "third_party", "discovered_via": "home_link"}]}, "at_map")
    try:
        contracts.validate({"entity_id": "x", "resources": [{"resource_id": "r", "kind": "boh", "host": "h"}]}, "at_map")
        raise AssertionError("doveva fallire")
    except ValueError as e:
        assert "kind" in str(e)
