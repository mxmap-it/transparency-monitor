"""Misura della mappa AT (#6), senza rete: vie dell'imbuto e dell'L.190, catena robots con link su un altro host,
query string nei percorsi, BOM del robots.txt, rimisura di una sezione vista bloccata ai datacenter, doppioni di
cross-pvl e intestazioni di measure.py con qualsiasi grafia."""
import contextlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.products.at import indexability as ix  # noqa: E402
from visibilita_pa.products.at import map as atmap  # noqa: E402
from visibilita_pa.products.at import measure  # noqa: E402
from visibilita_pa.products.at import recheck  # noqa: E402


class FakePacer:
    def __call__(self, host):
        return contextlib.nullcontext()

    def key_for(self, host):
        return host


def page(final, **kw):
    return {"status": 200, "codice_curl": 0, "finale": final, "titolo": "Amministrazione trasparente", "firme": [],
            "noindex": [], "sha256_corpo": "p", "traccia_sha256": "t", "intest": {}, "_html": ""} | kw


@pytest.fixture
def env(monkeypatch, tmp_path):
    """robots[host] = testo; redirects[url] = URL finale; link = link AT della home ({} = nessuno)."""
    st = {"robots": {}, "redirects": {}, "link": {}}
    monkeypatch.setattr(atmap, "WORK", tmp_path)
    monkeypatch.setattr(atmap, "Pacer", FakePacer)
    monkeypatch.setattr(atmap, "store_blob", lambda b: "b" * 64)
    monkeypatch.setattr(atmap, "ensure_trace", lambda r, u: "t")
    monkeypatch.setattr(atmap.checks, "curl", lambda url, ua, **kw: page(url))
    monkeypatch.setattr(atmap, "fetch_page", lambda url, *a, **kw: page(st["redirects"].get(url, url)))
    monkeypatch.setattr(atmap.locate, "rimando", lambda *a, **kw: "")
    monkeypatch.setattr(atmap.locate, "link_at", lambda *a, **kw: dict(st["link"]))

    def robots(pacer, host, cache, *a, **kw):
        t = st["robots"].get(host)
        return {"host": host, "text": t, "sha256": "s" if t else "", "status": 200 if t else 404, "error": "",
                "content_type": "text/plain", "state": "ok" if t else "absent", "trace_sha256": "r",
                "last_modified": "", "final_url": "", "ts": "t"}
    monkeypatch.setattr(atmap, "fetch_robots_full", robots)
    return st


def sections(m):
    return [r for r in m["resources"] if r["kind"] == "at_section"]


def link(url):
    return {"url": url, "etichetta": "Amministrazione trasparente", "accessibile": True}


def test_known_path_from_discovery_is_measured_as_known_url(env):
    e = {"entity_id": "e1", "home_url": "https://x.it/", "l190_url": "",
         "discovered": [{"url": "https://x.it/at", "via": "known_path", "discovery": {"level": "L2"}}]}
    m = atmap.map_entity(e, FakePacer(), {})
    assert [r["discovered_via"] for r in sections(m)] == ["known_url"]
    assert "section_not_linked_from_home" in m["anomalies"]


def test_known_path_on_another_host_stays_secondary(env):
    env["redirects"]["https://x.it/at"] = "https://y.it/at"
    e = {"entity_id": "e1", "home_url": "https://x.it/", "discovered": [{"url": "https://x.it/at", "via": "known_path"}]}
    m = atmap.map_entity(e, FakePacer(), {})
    assert [ix.role(r) for r in sections(m)] == ["secondary"]


@pytest.mark.parametrize("l190", ["https://x.it/at", "https://x.it/old-at"])
def test_l190_equal_to_the_home_link_is_not_stale(env, l190):
    env["link"] = link("https://x.it/at")
    env["redirects"]["https://x.it/old-at"] = "https://x.it/at"  # stesso URL finale del link
    m = atmap.map_entity({"entity_id": "e1", "home_url": "https://x.it/", "l190_url": l190}, FakePacer(), {})
    [s] = sections(m)
    assert s["discovered_via"] == "home_link" and s["also_via"] == ["anac_l190"]
    assert "anac_l190_stale" not in m["anomalies"] and "anac_l190_stale" not in m["publication_defects"]


def test_l190_dead_is_still_stale(env):
    assert ix.anomalies("https://x.it/l190", [
        {"kind": "at_section", "discovered_via": "home_link", "accessibility": "ok_reachable"},
        {"kind": "at_section", "discovered_via": "anac_l190", "accessibility": "dns_error"}]) == ["anac_l190_stale"]


def test_link_to_another_host_is_not_judged_with_the_home_robots(env):
    env["link"] = link("https://portale.y.it/at-portal/ente")
    env["robots"]["x.it"] = "User-agent: *\nDisallow: /at-portal\n"
    m = atmap.map_entity({"entity_id": "e1", "home_url": "https://x.it/"}, FakePacer(), {})
    [s] = sections(m)
    assert s["indexability"]["Googlebot"] == "indexable" and m["entity_verdict"]["verdict"] == "compliant_art9"


def test_link_on_the_home_host_still_uses_its_path(env):
    env["link"] = link("https://x.it/at-portal/ente")
    env["redirects"]["https://x.it/at-portal/ente"] = "https://y.it/at"
    env["robots"]["x.it"] = "User-agent: *\nDisallow: /at-portal\n"
    m = atmap.map_entity({"entity_id": "e1", "home_url": "https://x.it/"}, FakePacer(), {})
    assert sections(m)[0]["indexability"]["Googlebot"] == "blocked_robots_home"


def test_query_string_counts_for_robots_rules(env):
    env["link"] = link("https://x.it/index.php?id=1")
    env["robots"]["x.it"] = "User-agent: *\nDisallow: /*?\n"
    m = atmap.map_entity({"entity_id": "e1", "home_url": "https://x.it/"}, FakePacer(), {})
    assert sections(m)[0]["indexability"]["Googlebot"] == "blocked_robots_section"
    open_q = "User-agent: *\nDisallow: /\nAllow: /*?codcli=\n"
    assert recheck.section_verdicts(open_q, "https://x.it/p?codcli=1", [], "", "ok_reachable")["Googlebot"] == "indexable"
    assert recheck.section_verdicts("User-agent: *\nDisallow: /*?\n", "https://x.it/p?id=1", [], "",
                                    "ok_reachable")["Googlebot"] == "blocked_robots_section"


def test_robots_with_bom_is_read():
    assert ix.robots_denies("﻿User-agent: *\r\nDisallow: /", "/at", "Googlebot") is True


def test_remeasure_ends_the_datacenter_block_when_the_server_passes(env, monkeypatch):
    url = "https://a.it/at"
    r = {"resource_id": "r", "kind": "at_section", "host": "a.it", "url": url, "discovered_via": "pvl_link",
         "accessibility": "ok_reachable", "indexability": {"Googlebot": "blocked_waf_ip"}, "clients": ["bot"],
         "accepted_by": "browser", "residential": {"access_scope": "datacenter_blocked"}, "evidence": {"ts": "t0"}}
    m = {"entity_id": "e1", "resources": [r]}
    assert atmap.section_status(r)[0] == "at_datacenter_blocked"
    monkeypatch.setattr(atmap.checks, "curl", lambda u, ua, **kw: page(u, intest={"Content-Type": "text/plain"}))
    out = atmap.apply_remeasure(m, url, atmap.remeasure_url(url, FakePacer(), {}), "t")
    assert atmap.section_status(r) == ("at_compliant", "indexable")
    assert [x["after"]["status"] for x in out] == ["at_compliant"]
    assert "residential" not in r and r["history"][0]["residential"] == {"access_scope": "datacenter_blocked"}


def test_remeasure_still_blocked_keeps_the_home_proof(env, monkeypatch):
    url = "https://a.it/at"
    r = {"kind": "at_section", "url": url, "discovered_via": "pvl_link", "accessibility": "ok_reachable",
         "residential": {"access_scope": "datacenter_blocked"}}
    monkeypatch.setattr(atmap, "fetch_page", lambda u, *a, **kw: {"status": None, "codice_curl": 28, "errore": "timeout"})
    atmap.apply_remeasure({"entity_id": "e1", "resources": [r]}, url, atmap.remeasure_url(url, FakePacer(), {}), "t")
    assert r["residential"] == {"access_scope": "datacenter_blocked"}


def test_cross_pvl_skips_links_landing_on_the_same_section_and_keeps_l190_anomaly(env, tmp_path):
    c = atmap.db("r")
    c.execute("INSERT INTO entities VALUES('e1',?)", (json.dumps({"entity_id": "e1", "l190_url": "https://x.it/l190"}),))
    c.execute("INSERT INTO maps VALUES('e1','',?)", (json.dumps({"entity_id": "e1", "resources": [
        {"kind": "at_section", "url": "https://x.it/l190", "discovered_via": "anac_l190", "accessibility": "dns_error"}],
        "anomalies": ["anac_l190_stale"]}),))
    c.commit()
    for i in (1, 2):
        env["redirects"][f"https://x.it/trasparenza/doc?id={i}"] = "https://x.it/trasparenza"
    pairs = tmp_path / "pairs.csv"
    pairs.write_text("entity_id,url\ne1,https://x.it/trasparenza/doc?id=1\ne1,https://x.it/trasparenza/doc?id=2\n")
    assert not atmap.main(["cross-pvl", "--run", "r", "--pairs", str(pairs)])
    assert sorted(o for (o,) in c.execute("SELECT outcome FROM pairs_done")) == ["at_section_added", "duplicate"]
    m = json.loads(c.execute("SELECT data FROM maps WHERE entity_id='e1'").fetchone()[0])
    assert [r["url"] for r in sections(m)] == ["https://x.it/l190", "https://x.it/trasparenza"]
    assert "anac_l190_stale" in m["anomalies"]


@pytest.mark.parametrize("name", ["Content-Type", "content-type"])
def test_measure_reads_content_type_whatever_the_case(monkeypatch, name):
    monkeypatch.setattr(measure.v, "dns_completo", lambda h: {"sistema": {"a": ["192.0.2.1"], "aaaa": []}})
    monkeypatch.setattr(measure.v, "tcp", lambda ind, porta: {})
    monkeypatch.setattr(measure.v, "tls_completo", lambda h: {"tipo": "valido"})
    monkeypatch.setattr(measure.v, "curl", lambda *a, **kw: {"status": 200, "_html": "<html></html>",
                                                             "intest": {name: "text/html; charset=utf-8"}})
    measure._CACHE_HOST.clear()
    d = measure.rete_host(lambda h: contextlib.nullcontext(), f"https://{name.lower()}.example.it/at")
    assert d["robots"]["stato"].startswith("non valido")
