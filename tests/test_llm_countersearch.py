"""Contro-ricerca con le LLM: estrazione delle risposte e candidati esterni dell'imbuto (enti senza sito, 7/12/2026)."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "llm_countersearch"))

import run as cs  # noqa: E402

from visibilita_pa.products.at import discovery as D  # noqa: E402


def test_parse_site_prefers_section_then_site():
    a = '{"sito": "www.comune.x.it", "at_url": null, "fonte": "web"}'
    assert cs.parse(a, "site")[1] == "https://www.comune.x.it"
    b = '{"sito": "https://www.x.it", "at_url": "https://x.it/amministrazione-trasparente", "fonte": "y"}'
    assert cs.parse(b, "site")[1] == "https://x.it/amministrazione-trasparente"
    assert cs.parse('{"sito": null, "at_url": null}', "site")[1] == ""


def test_parse_at_unchanged():
    assert cs.parse('{"at_url": "\nsabbioneta.e-pal.it/L190"}', "at")[1] == "https://sabbioneta.e-pal.it/L190"


def test_export_sites_roots_and_dedup(tmp_path, monkeypatch):
    monkeypatch.setattr(cs, "WORK", tmp_path)
    c = cs.connect("t")
    c.execute("INSERT INTO cases VALUES ('site:1','site','1','Ente','','no_home_url','r','','','p','')")
    for llm, ans in (("chatgpt", '{"sito": "https://www.ente.it/home", "at_url": "https://www.ente.it/at"}'),
                     ("qwen", '{"sito": "ente.it", "at_url": null}')):
        c.execute("INSERT INTO answers VALUES ('site:1',?,?,1,?,'','',0,'[]','',?)", (llm, llm, ans, cs.METHOD))
    c.commit()
    out = tmp_path / "c.csv"
    cs.main(["export-sites", "--run", "t", "--out", str(out)])
    rows = list(csv.DictReader(open(out)))
    assert [r["url"] for r in rows] == ["https://www.ente.it/", "https://ente.it/"]
    assert {r["source"] for r in rows} == {"llm_site"}
    extra = D._extra_candidates(out)
    assert [x["url"] for x in extra["1"]] == ["https://www.ente.it/", "https://ente.it/"]


def test_extra_candidates_only_known_sources(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("entity_id,url,source,detail\n1,https://a.it/,llm_site,chatgpt:sito\n"
                 "1,https://b.it/,whatever,\n2,http://c.it/,llm_site,\n")
    assert json.dumps(D._extra_candidates(p)) == json.dumps(
        {"1": [{"url": "https://a.it/", "source": "llm_site", "detail": "chatgpt:sito"}]})


def test_browser_sections_matching_proof():
    sys.path.insert(0, str(ROOT / "tools" / "at"))
    import browser_sections as B
    proofs = [{"at_url": "https://x.it/at", "final_url": "https://x.it/at/", "ts": "1"},
              {"at_url": "https://y.it/z", "final_url": "", "ts": "2"}]
    assert B.matching_proof("https://x.it/at", proofs)["ts"] == "1"
    assert B.matching_proof("https://other.it/", proofs) is None


def test_confirm_candidates_broad_rule():
    sys.path.insert(0, str(ROOT / "tools" / "at"))
    import confirm_negatives as C
    links = [{"abs": "https://x.it/amm-trasp/", "text": "", "attr": "", "img_src": ""},
             {"abs": "https://x.it/news", "text": "Notizie", "attr": "", "img_src": ""},
             {"abs": "https://x.it/a", "text": "", "attr": "", "img_src": "/img/banner_trasp.png"},
             {"abs": "https://x.it/b", "text": "Amministrazione Trasparente", "attr": "", "img_src": ""},
             {"abs": "javascript:void(0)", "text": "Trasparenza", "attr": "", "img_src": ""}]
    got = [c["abs"] for c in C.candidates(links)]
    assert got[0] == "https://x.it/b" and set(got) == {"https://x.it/b", "https://x.it/amm-trasp/", "https://x.it/a"}


def test_confirm_names_entity():
    sys.path.insert(0, str(ROOT / "tools" / "at"))
    import confirm_negatives as C
    assert C.names_entity("<p>Amministrazione trasparente - Multiservizi Pagani</p>", "PAGANI SERVIZI S.R.L.")
    assert not C.names_entity("<p>Demo della piattaforma PA Trasparente</p>", "UNIDRA UNIONE AZIENDE IDRICHE")


def test_confirm_names_entity_acronyms():
    sys.path.insert(0, str(ROOT / "tools" / "at"))
    import confirm_negatives as C
    assert not C.names_entity("<p>Demo della piattaforma</p>", "U.C.I.T. S.R.L.")
    assert C.names_entity("<p>UCIT - Amministrazione trasparente</p>", "U.C.I.T. S.R.L.")
    assert not C.names_entity("<p>Demo</p>", "MTF SRL")


def test_rank_links_broad_rule():
    links = [{"href": "/amm-trasp/", "abs": "https://x.it/amm-trasp/", "text": "", "attr": "", "img_src": ""},
             {"href": "/news", "abs": "https://x.it/news", "text": "Notizie", "attr": "", "img_src": ""},
             {"href": "/at", "abs": "https://x.it/at", "text": "Amministrazione trasparente", "attr": "", "img_src": ""}]
    r = D.rank_links(links)
    assert [t[2]["abs"] for t in r] == ["https://x.it/at", "https://x.it/amm-trasp/"]
    assert r[1][1] == "regola larga (T-005)"


def test_validate_landing_hash_route_is_not_home():
    html = ("<title>Amministrazione trasparente</title><h1>Amministrazione trasparente</h1>"
            "<p>Disposizioni generali Organizzazione Consulenti e collaboratori Personale Bandi di concorso "
            "Performance Enti controllati</p>")
    v = D.validate_landing(html, "https://x.it/web/site#!amministrazione-trasparente", "https://x.it/web/site#!home")
    assert v["valid"] and not v["is_home"]
    assert not D.validate_landing(html, "https://x.it/web/site#!home", "https://x.it/web/site")["valid"]


def test_validate_landing_platform_home_is_section():
    html = ("<title>Amministrazione Trasparente - Istituto X</title><h1>Amministrazione Trasparente</h1>"
            "<p>Disposizioni generali Organizzazione Personale Bandi di gara e contratti</p>")
    u = "https://trasparenza-pa.net/?codcli=SC1"
    assert D.validate_landing(html, u, u)["valid"]
    assert not D.validate_landing(html, "https://trasparenza-pa.net/", "https://trasparenza-pa.net/")["valid"]


def test_homecc_records_only_confirmed(tmp_path):
    import sqlite3
    sys.path.insert(0, str(ROOT / "tools" / "at"))
    import browser_sections as B
    db = sqlite3.connect(tmp_path / "m.sqlite")
    db.execute("CREATE TABLE maps (entity_id, ts, data)")
    res = {"kind": "at_section", "url": "https://x.it/at", "accessibility": "timeout", "host": "x.it",
           "indexability": {}, "evidence": {}}
    db.execute("INSERT INTO maps VALUES ('1','t',?)", (json.dumps({"resources": [res]}),))
    db.execute("INSERT INTO maps VALUES ('2','t',?)", (json.dumps({"resources": [{**res, "url": "https://y.it/at"}]}),))
    db.commit()
    t = tmp_path / "t.jsonl"
    t.write_text('{"entity_id": "1", "url": "https://x.it/at", "map": "m"}\n'
                 '{"entity_id": "2", "url": "https://y.it/at", "map": "m"}\n')
    cc = {"https://x.it/at": {"access_scope": "datacenter_blocked", "accepted_by": "bot", "ts": "z"},
          "https://y.it/at": {"access_scope": "blocked_everywhere", "accepted_by": ""}}
    recs = B.homecc_addition_records(t, cc, tmp_path)
    assert [r["entity_id"] for r in recs] == ["1"]
    assert recs[0]["after"]["status"] == "at_datacenter_blocked" and "inferred" not in recs[0]["after"]


def test_cleanup_retry_once_on_transient_error(monkeypatch):
    from tools.llm_countersearch import browser_llm as B
    calls = iter(["error: Error", "deleted"])
    monkeypatch.setattr(B, "cleanup", lambda page, llm: next(calls))

    class P:
        def wait_for_timeout(self, ms):
            pass
    assert B.cleanup_retry(P(), "claude") == "deleted"
    monkeypatch.setattr(B, "cleanup", lambda page, llm: "not_ours_x")
    assert B.cleanup_retry(P(), "claude") == "not_ours_x"
