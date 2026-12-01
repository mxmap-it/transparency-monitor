"""Export dell'accesso civico (visibilita_pa/products/foia/export.py): schema interno civic_access/1.0, contratto
esterno ACO civic_access_aco/1.0, moduli, cambiamenti, Frictionless."""
import json
import re
import types
from pathlib import Path

import pytest

from visibilita_pa.core import contracts
from visibilita_pa.products.foia import crawl as C, export as X, routing as RT, rules as R

SCHEMAS = Path(contracts.SCHEMAS_DIR)


def result(eid="00000000001", outcome="foia_compliant", access="https://e.it/at/accesso-civico", **kw):
    r = {"entity_id": eid, "name": f"Ente {eid}", "category": "Comuni", "region": "Lazio", "autonomous": False,
         "start_url": "https://e.it/at/", "start_source": "recipe:L0/text", "ipa_pec": "ente@pec.e.it",
         "ipa": RT.ipa_context("c_x", "ente@pec.e.it", ["ente@pec.e.it"]), "run_id": "foia-t", "outcome": outcome,
         "missing_elements": [], "access_url": access, "facts": {
             "office_name": "Ufficio Accesso civico", "office_type": "dedicated", "pec": ["ente@pec.e.it"],
             "email": [], "rpct": {"role": "Segretario generale", "contact": "rpct@pec.e.it"},
             "substitute": {"role": "Segretario generale", "contact": ""}, "has_substitute": True,
             "fields": {"office_name": {"confidence": 0.9}}},
         "register_url": access + "/registro", "register_last": "2026-10-01", "register_format": "xlsx",
         "register_source": "file", "register_state": "foia_register_present",
         "forms": [{"url": "https://e.it/m.pdf", "kind": "generalized", "sha256": "ab" * 32, "format": "pdf",
                    "bytes": 10, "found_on_url": access}],
         "evidence_url": access, "evidence_sha256": "cd" * 32, "evidence_trace_sha256": "ef" * 32,
         "measured": "2026-12-02T10:00:00Z", "method_version": "foia-0.2", "pipeline_version": C.FLOW,
         "signals": [], "field_sources": {}}
    r["routing"] = RT.route(r["facts"], r["ipa"])
    r.update(kw)
    return r


def test_internal_and_aco_records_validate():
    recs = [X.record(result()), X.record(result("00000000002", "foia_office_missing_candidate", facts={},
                                                  register_url="", register_state="foia_register_missing",
                                                  forms=[], routing=None)),
            X.record(result("00000000003", "foia_not_decidable", access="", facts={}, register_url="",
                            register_state="", forms=[], routing=None))]
    X.mark_shared(recs)
    assert X.validate(recs, *X.SCHEMA) == []
    aco = [X.aco_record(x) for x in recs]
    assert X.validate(aco, *X.ACO_SCHEMA) == []
    a = aco[0]
    assert (a["ufficio_tipo"], a["instradamento_consigliato"], a["esito_obbligo_ufficio"], a["esito_registro"]) == \
        ("dedicato", "ufficio_dedicato", "conforme", "presente")
    assert a["modulo_generalizzato_sha256"] == "ab" * 32 and a["rpct_recapito"] == "rpct@pec.e.it"
    assert "visitata il 2026-12-02" in a["instradamento_motivazione"] and a["confidenza"] is None
    assert a["schema_versione"] == "1.0.0" and a["metodo_versione"] == f"foia-0.2+{C.FLOW}"
    # «violazione» solo dopo la validazione sul gold set
    assert aco[1]["esito_obbligo_ufficio"] == "non_verificabile" and aco[1]["esito_registro"] == "assente"
    assert X.aco_record(recs[1], violation_validated=True)["esito_obbligo_ufficio"] == "violazione"
    assert aco[2]["esito_registro"] == "non_verificabile" and recs[2]["register_outcome"] == "not_verifiable"


def test_pilot_results_export_too():
    old = {"entity_id": "00000000009", "name": "Ente pilota", "outcome": "foia_office_missing", "access_url": "https://p.it/ac",
           "facts": {"office_name": "", "pec": [], "email": ["info@p.it"]}, "register_url": "",
           "register_state": "foia_register_missing", "ipa_pec": "p@pec.p.it", "measured": "2026-12-01T14:20:50Z",
           "method_version": "foia-pilot-0.1", "evidence_url": "https://p.it/ac", "evidence_sha256": "aa" * 32}
    x = X.record(old)
    assert x["pipeline_version"] == C.PILOT_FLOW and x["routing_rule"] == "ipa_pec"
    assert X.validate([x], *X.SCHEMA) == [] and X.validate([X.aco_record(x)], *X.ACO_SCHEMA) == []


def test_validation_catches_bad_rows():
    x = X.record(result())
    bad = {**x, "obligation_outcome": "omessa", "measured_on": "02/12/2026", "extra": 1,
           "confidence": {"office": 1.5, "routing": None}}
    errs = " ".join(X.validate([bad], *X.SCHEMA))
    for frag in ("obligation_outcome", "measured_on", "extra: campo non dichiarato", "confidence.office"):
        assert frag in errs


def test_no_person_name_columns_and_declared_exception():
    for name in ("civic_access", "civic_access_aco"):
        sc = json.loads((SCHEMAS / name / "1.0.schema.json").read_text(encoding="utf-8"))
        assert not [k for k in sc["properties"] if k.endswith("_nome") and k != "ufficio_nome" or k.endswith("_name")
                    and k not in ("name", "office_name")]
    internal = json.loads((SCHEMAS / "civic_access" / "1.0.schema.json").read_text(encoding="utf-8"))
    assert all(re.fullmatch(r"[a-z0-9_]+", k) for k in internal["properties"])  # schema interno in inglese
    aco = json.loads((SCHEMAS / "civic_access_aco" / "1.0.schema.json").read_text(encoding="utf-8"))
    assert "Eccezione dichiarata" in aco["description"]


def test_enum_maps_cover_the_internal_enums():
    internal = json.loads((SCHEMAS / "civic_access" / "1.0.schema.json").read_text(encoding="utf-8"))["properties"]
    assert set(X.ACO_OFFICE_TYPE) == set(internal["office_type"]["enum"]) == set(RT.OFFICE_TYPES)
    assert set(X.ACO_ROUTING) == set(internal["routing_rule"]["enum"]) == set(RT.RULES)
    assert set(X.ACO_REGISTER) == set(internal["register_outcome"]["enum"])
    assert set(X.ROUTING_LABELS) == set(RT.RULES)
    assert X.ACO_OFFICE_TYPE == getattr(R, "OFFICE_TYPE_EXPORT", X.ACO_OFFICE_TYPE)  # stessa mappa delle regole


def test_shared_pages_and_changes():
    a = X.record(result("1"))
    b = X.record(result("2"))
    c = X.record(result("3", access="https://altro.it/ac"))
    X.mark_shared([a, b, c])
    assert a["shared_page"] and b["shared_with"] == 1 and "shared_page" in a["signals"] and not c["shared_page"]
    b2 = {**b, "office_pec": "nuova@pec.e.it", "routing_contact": "nuova@pec.e.it"}
    ch = X.changes([a, b], [b2, c], "foia-1", "foia-2")
    got = {(x["entity_id"], x["field"]) for x in ch}
    assert got == {("2", "office_pec"), ("2", "routing_contact"), ("3", "entity"), ("1", "entity")}


def test_static_datapackage_matches_schema():
    static = json.loads((SCHEMAS / "civic_access" / "datapackage.json").read_text(encoding="utf-8"))
    assert static == X.datapackage()
    static_aco = json.loads((SCHEMAS / "civic_access_aco" / "datapackage.json").read_text(encoding="utf-8"))
    assert static_aco == X.datapackage(aco=True)


def test_build_and_write_from_a_run(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(C, "WORK", tmp_path)
    for run, office in (("foia-a", "ente@pec.e.it"), ("foia-b", "nuova@pec.e.it")):
        c = C.connect(C.run_dir(run) / "foia.sqlite")
        r = result()
        r["facts"]["pec"] = [office]
        r["routing"] = RT.route(r["facts"], r["ipa"])
        c.execute("INSERT INTO results(entity_id, ts, data, status, attempts) VALUES (?,?,?,?,1)",
                  (r["entity_id"], r["measured"], json.dumps(r), "ok"))
        c.execute("INSERT INTO results(entity_id, ts, data, status, attempts) VALUES ('x','', '{}', 'error', 1)")
        c.commit()
    (C.run_dir("foia-b") / "entities.json").write_text(json.dumps([{"entity_id": e} for e in ("00000000001", "x", "y")]))
    monkeypatch.setattr(C, "latest", lambda pattern: None)
    b = X.build("foia-b", previous="foia-a")
    assert b["errors"] == [] and len(b["records"]) == 1  # le righe in errore non entrano
    # la PEC nuova non è in IPA: l'instradamento scende alla PEC IPA (ENT-R34), recapito invariato
    assert {x["field"] for x in b["changes"]} == {"office_pec", "routing_rule"}
    out = X.write("foia-b", b)
    man = json.loads((out / "export-manifest.json").read_text())
    assert man["published"] is False and man["validation_errors"] == 0
    # le righe in errore non si esportano, ma si contano: 3 enti nell'universo, 1 esportato, 1 in errore, 1 senza riga
    assert (man["entities_in_universe"], man["exported"], man["error_rows"], man["entities_without_row"]) == (3, 1, 1, 1)
    leggimi = (out / "aco" / "LEGGIMI.md").read_text()
    assert "aco/LEGGIMI.md" in man["files"] and "foia-b" in leggimi and "non_verificabile" in leggimi
    assert "righe in errore non esportate: 1" in leggimi
    for f in ("civic_access.json", "civic_access.csv", "forms.csv", "changes.csv", "datapackage.json",
              "aco/enti.json", "aco/enti.csv", "aco/moduli.csv", "aco/cambiamenti.csv", "aco/schema.json"):
        assert f in man["files"], f
    assert (out / "aco" / "cambiamenti.csv").read_text().startswith("cf,campo,valore_precedente")
    assert "ufficio_pec" in (out / "aco" / "cambiamenti.csv").read_text()
