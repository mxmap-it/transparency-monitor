"""Robustezza dei comandi di products/at/map.py (#6), senza rete: ripresa degli enti in errore, URL malformati, prove della
rimisura, intestazioni con qualsiasi grafia, file dei cambi di una rimisura che passa di mese."""
import contextlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.products.at import map as atmap  # noqa: E402

MALFORMED = "https://[www.x.it/amministrazione-trasparente"
ROBOTS_OPEN = "User-agent: *\nDisallow:\n"


class FakePacer:
    def __call__(self, host):
        return contextlib.nullcontext()

    def key_for(self, host):
        return host


@pytest.fixture
def work(monkeypatch, tmp_path):
    monkeypatch.setattr(atmap, "WORK", tmp_path)
    monkeypatch.setattr(atmap, "Pacer", FakePacer)
    monkeypatch.setattr(atmap, "store_blob", lambda b: "b" * 64)
    return tmp_path


def fake_curl(headers=None):
    def curl(url, ua, **kw):
        if url.endswith("/robots.txt"):
            return {"status": 200, "codice_curl": 0, "_html": ROBOTS_OPEN, "intest": headers or {}, "traccia_sha256": "r"}
        return {"status": 200, "codice_curl": 0, "finale": url, "titolo": "Amministrazione trasparente", "firme": [],
                "noindex": [], "sha256_corpo": "p1", "traccia_sha256": "new-trace", "intest": {}}
    return curl


def section(url, **kw):
    return {"resource_id": "r", "kind": "at_section", "host": atmap._host(url), "url": url, "discovered_via": "pvl_link",
            "accessibility": "ok_reachable", "indexability": {"Googlebot": "indexable"}, "robots_section_sha256": "old",
            "evidence": {"ts": "2026-11-18T10:00:00Z"}} | kw


def test_build_retries_entities_that_ended_in_error(work, monkeypatch, capsys):
    entities = work / "e.json"
    entities.write_text(json.dumps([{"entity_id": x, "home_url": f"https://{x}.it"} for x in ("ok", "ko", "pvl")]))
    broken, calls = {"ko", "pvl"}, []

    def map_entity(e, *a, **kw):
        calls.append(e["entity_id"])
        if e["entity_id"] in broken:
            raise RuntimeError("errore passeggero")
        return {"entity_id": e["entity_id"], "updated": "t", "resources": [], "method_version": atmap.METHOD}
    monkeypatch.setattr(atmap, "map_entity", map_entity)
    args = ["build", "--run", "r", "--entities", str(entities), "--parallel", "1"]
    assert atmap.main(args) == 0 and sorted(calls) == ["ko", "ok", "pvl"]
    # cross-pvl ha aggiunto una sezione alla mappa in errore: non si butta
    c = atmap.db("r")
    m = json.loads(c.execute("SELECT data FROM maps WHERE entity_id='pvl'").fetchone()[0])
    c.execute("UPDATE maps SET data=? WHERE entity_id='pvl'", (json.dumps(m | {"resources": [section("https://p.it/at")]}),))
    c.commit()
    capsys.readouterr()
    assert atmap.main(["status", "--run", "r"]) == 0
    assert json.loads(capsys.readouterr().out) == {"entities": 3, "mapped": 3, "errors": 1}
    broken.clear()
    calls.clear()
    assert atmap.main(args) == 0 and calls == ["ko"]
    assert "error" not in json.loads(c.execute("SELECT data FROM maps WHERE entity_id='ko'").fetchone()[0])
    calls.clear()
    assert atmap.main(args) == 0 and calls == []


def test_build_does_not_stop_on_malformed_home_url(work, monkeypatch):
    entities = work / "e.json"
    entities.write_text(json.dumps([{"entity_id": "bad", "home_url": MALFORMED}, {"entity_id": "ok", "home_url": "https://a.it"}]))
    calls = []
    monkeypatch.setattr(atmap, "map_entity", lambda e, *a, **kw: calls.append(e["entity_id"]) or
                        {"entity_id": e["entity_id"], "updated": "t", "resources": []})
    assert atmap.main(["build", "--run", "r", "--entities", str(entities), "--parallel", "1"]) == 0
    assert sorted(calls) == ["bad", "ok"]


def test_cross_pvl_records_malformed_url_and_goes_on(work, monkeypatch):
    assert atmap.pair_url_problem(MALFORMED) == "invalid_url_host"
    c = atmap.db("r")
    # l'ente ha già risorse, una con un indirizzo malformato della fonte
    c.execute("INSERT INTO maps VALUES('e1','',?)", (json.dumps({"entity_id": "e1", "resources": [
        {"kind": "institutional_site", "url": "https://[www.x.it"}]}),))
    c.commit()
    pairs = work / "pairs.csv"
    pairs.write_text(f"entity_id,url\ne1,{MALFORMED}\ne1,https://a.it/amministrazione-trasparente\n")
    monkeypatch.setattr(atmap.checks, "curl", fake_curl())
    assert atmap.main(["cross-pvl", "--run", "r", "--pairs", str(pairs)]) == 0
    assert dict(c.execute("SELECT url, outcome FROM pairs_done")) == {
        MALFORMED: "invalid_url_host", "https://a.it/amministrazione-trasparente": "at_section_added"}


def test_remeasure_replaces_the_proofs_of_the_previous_measure(work, monkeypatch):
    url = "https://a.it/at"
    old_robots = {"section": {"state": "robots_unreachable", "trace_sha256": "old-robots"}}
    m = {"entity_id": "e1", "resources": [section(url, trace_sha256="old-trace", robots=old_robots)]}
    monkeypatch.setattr(atmap.checks, "curl", fake_curl())
    atmap.apply_remeasure(m, url, atmap.remeasure_url(url, FakePacer(), {}), "t")
    r = m["resources"][0]
    assert r["trace_sha256"] == "new-trace" and "robots" not in r
    assert r["history"][0]["trace_sha256"] == "old-trace" and r["history"][0]["robots"] == old_robots


@pytest.mark.parametrize("name", ["Last-Modified", "last-modified"])
def test_robots_last_modified_whatever_the_header_case(work, monkeypatch, name):
    when = "Sun, 29 Nov 2026 14:29:00 GMT"
    monkeypatch.setattr(atmap.checks, "curl", fake_curl({name: when}))
    assert atmap.fetch_robots_full(FakePacer(), "a.it", {})["last_modified"] == when
    assert atmap.fetch_robots_meta(FakePacer(), "a.it", {})[2] == when


def test_remeasure_resumed_next_month_keeps_its_changes_file(work, monkeypatch):
    c = atmap.db("r")
    c.execute("INSERT INTO maps VALUES('e1','',?)", (json.dumps({"entity_id": "e1", "resources": [section("https://a.it/at")]}),))
    line = json.dumps({"entity_id": "e1", "label": "t", "url": "https://a.it/old"})
    c.execute("INSERT INTO remeasure_changes VALUES('t','e1','https://a.it/old',?)", (line,))
    c.commit()
    other = json.dumps({"entity_id": "e9", "label": "another"})
    december = work / "changes-2026-12.jsonl"
    december.write_text(other + "\n" + line + "\n")
    monkeypatch.setattr(atmap, "default_changes_path", lambda now=None: work / "changes-2027-01.jsonl")
    monkeypatch.setattr(atmap.checks, "curl", fake_curl())
    assert atmap.main(["remeasure", "--run", "r", "--host-re", r"^a\.it$", "--label", "t"]) == 0
    assert december.read_text().splitlines()[:2] == [other, line]
    assert sorted(p.name for p in work.glob("changes-*")) == ["changes-2026-12.jsonl"]
    assert atmap.changes_path_for("new-label").name == "changes-2027-01.jsonl"
