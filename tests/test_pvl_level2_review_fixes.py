"""PVL livello 2, correzioni della verifica del 30/12/2026 (versione «prossima» del metodo): un test per rilievo."""
from __future__ import annotations

import argparse
import contextlib
import csv
import json
import sys
import types

import pytest

from visibilita_pa.products.pvl import level2 as l2

URL = "https://gare.example.it/procedura/123"
CIG = "B0A0C0F94B"
OBJ = "Fornitura di carta per gli uffici comunali anno 2025"


def feats(html="", cigs=(CIG,), objects=(OBJ,), ct="text/html", doc_text=""):
    f = l2.page_features(html, URL, URL, list(cigs), set(), list(objects), ct, doc_text)
    f["page_outcome"] = "page_ok"
    return f


class FakePacer:
    def __init__(self, key="93.184.216.34"):
        self.key = key

    def key_for(self, host):
        return self.key

    def __call__(self, host):
        return contextlib.nullcontext()


# 0 -------------------------------------------------------------------------------------------------------------------
def test_numbered_attachments_are_not_a_register_of_acts():
    for word in ("Chiarimento", "Allegato"):
        html = f"<p>CIG {CIG}</p>" + "".join(f'<a href="/d/{i}.pdf">{word} n. {i}</a>' for i in range(1, 7))
        assert l2.classify_c5(feats(html), 1) == ("specific", "cig_on_page")
    reg = "".join(f'<a href="/d/{i}.pdf">Determina n. {i}</a>' for i in range(1, 7))
    assert l2.classify_c5(feats(reg), 3) == ("generic", "list_of_acts")
    # a register of determinations that carries our CIG in one item stays a register
    assert l2.classify_c5(feats(f"<p>CIG {CIG}</p>" + reg), 1) == ("generic", "list_of_acts")


def test_empty_script_shell_stays_js_rendered():
    f = feats('<html><body><div id="root"></div><script src="/app.js"></script></body></html>')
    assert l2.classify_c5(f, 3) == ("not_decidable", "js_rendered")


# 1 -------------------------------------------------------------------------------------------------------------------
def test_xhtml_with_xml_prolog_is_a_page():
    body = b'<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0//EN"><html>'
    assert l2.magic(body) == "html"
    assert not l2.is_document({"status": 200, "magic": "xml", "content_type": "text/html"})
    assert l2.is_document({"status": 200, "magic": "xml", "content_type": "application/xml"})


# 2 -------------------------------------------------------------------------------------------------------------------
def test_exclusion_of_platform_documents_uses_whole_words_and_file_name():
    for a in ('<a href="/d/1.pdf">Verbale di verifica requisiti</a>', '<a href="/catalogo/bando.pdf">Bando di gara</a>',
              '<a href="/d/2.pdf">Relazione del geologo</a>'):
        assert len(l2.document_links(a, URL)) == 1, a
    for a in ('<a href="/manuale_operatore.pdf">Istruzioni</a>', '<a href="/x/1.pdf">Manuale operatore</a>',
              '<a href="/img/logo.png">logo</a>', '<a href="/d/3.pdf">Guida alla piattaforma</a>'):
        assert l2.document_links(a, URL) == [], a


# 3 -------------------------------------------------------------------------------------------------------------------
def test_script_links_and_buttons():
    html = f"<p>CIG {CIG}</p><a href=\"JavaScript:window.open('/doc/bando.pdf')\">Bando.pdf</a>"
    assert [d["url"] for d in l2.document_links(html, URL)] == ["https://gare.example.it/doc/bando.pdf"]
    btn = f"<p>CIG {CIG}</p><button onclick=\"location.href='/doc/bando.pdf'\">Scarica bando</button>"
    assert [d["url"] for d in l2.document_links(btn, URL)] == ["https://gare.example.it/doc/bando.pdf"]
    post = f"<p>CIG {CIG}</p><a href=\"javascript:__doPostBack('l','')\">Disciplinare.pdf</a>"
    f = feats(post)
    assert f["script_doc_links"] == 1
    assert l2.classify_c6("specific", f, [], None) == ("not_decidable", "script_only_document")
    tab = f'<p>CIG {CIG}</p><a href="#documenti">Documenti</a>'
    assert l2.classify_c6("specific", feats(tab), [], None) == ("absent", "no_documents_on_page")


# 4 -------------------------------------------------------------------------------------------------------------------
def test_cut_answers_are_not_pages_or_documents():
    assert l2.page_outcome(200, 28, []) == "page_error"
    assert l2.page_outcome(200, 0, []) == "page_ok"
    assert l2.page_outcome(200, 63, []) == "page_ok"
    r = l2.classify_measure({"outcome": "page_ok", "page": {"status": 200, "curl_rc": 28}},
                            {"url": URL, "n_procedures": 3}, [CIG], set(), [OBJ])
    assert (r["c5"], r["c5_reason"]) == ("not_decidable", "page_page_error")
    assert not l2.is_document({"status": 200, "magic": "pdf", "curl_rc": 28})
    assert l2.classify_c5(feats("<html><body></body></html>"), 3) == ("not_decidable", "empty_page")


# 5 -------------------------------------------------------------------------------------------------------------------
def test_truncated_body_gives_no_finding_on_absence(monkeypatch):
    monkeypatch.setattr(l2, "body_from_trace", lambda sha: b"<html><body><p>Elenco delle notizie</p></body></html>")
    monkeypatch.setattr(l2, "trace_headers", lambda sha: {})
    page = {"status": 200, "curl_rc": 0, "trace_sha256": "x", "bytes": 5_000_000, "content_type": "text/html"}
    r = l2.classify_measure({"outcome": "page_ok", "page": page}, {"url": URL, "n_procedures": 3}, [CIG], set(), [OBJ])
    assert (r["c5"], r["c5_reason"]) == ("not_decidable", "body_truncated")
    assert r["features"]["body_truncated"]
    page["bytes"] = 0
    r = l2.classify_measure({"outcome": "page_ok", "page": page}, {"url": URL, "n_procedures": 3}, [CIG], set(), [OBJ])
    assert r["c5"] == "generic"


# 6 -------------------------------------------------------------------------------------------------------------------
def test_refresh_to_file_or_private_address_is_not_followed(monkeypatch):
    assert not l2.public_target(FakePacer("127.0.0.1"), "http://127.0.0.1:8080/")
    assert not l2.public_target(FakePacer(), "file:///etc/passwd")
    assert l2.public_target(FakePacer(), URL)
    assert "--proto" in l2.page_args(FakePacer(), URL)
    calls = []

    def fake_curl(url, ua, extra_args=(), solo_pubblici=False):
        calls.append(url)
        return {"status": 200, "codice_curl": 0, "byte": 100, "finale": url,
                "_html": '<meta http-equiv="refresh" content="0;url=file:///etc/passwd">'}

    monkeypatch.setattr(l2.checks, "curl", fake_curl)
    p = l2.fetch_page(URL, FakePacer(), l2.Busy())
    assert calls == [URL] and p["meta_refresh"] == []
    assert l2.fetch_page("http://127.0.0.1/", FakePacer("127.0.0.1"), l2.Busy())["error"] == "non_public_target"


# 7 -------------------------------------------------------------------------------------------------------------------
def test_meta_refresh_rules():
    assert l2.meta_refresh('<meta http-equiv="refresh" content="1800;url=/home">') == ""
    assert l2.meta_refresh('<noscript><meta http-equiv="refresh" content="0;url=/nojs"></noscript>') == ""
    assert l2.meta_refresh('<meta http-equiv="refresh" content="0; url=/x?a=1&amp;b=2">') == "/x?a=1&b=2"
    assert l2.meta_refresh('<meta http-equiv="Refresh" content="2;URL=\'/y\'">') == "/y"


# 8 -------------------------------------------------------------------------------------------------------------------
def test_declared_charset_is_used():
    obj = "Manutenzione viabilità comunale località Libertà"
    raw = f"<html><body><p>Oggetto: {obj}</p></body></html>".encode("latin-1")
    assert l2.decode_html(raw, "text/html; charset=ISO-8859-1").count("à") == 3
    assert "Libertà" in l2.decode_html(b'<meta charset="windows-1252">' + raw)
    assert "Libertà" in l2.decode_html(raw)                      # not UTF-8: cp1252
    assert l2.decode_html("città".encode() + b"\xc3") == "città"  # a sequence cut at the end
    f = feats(l2.decode_html(raw, "text/html; charset=iso-8859-1"), cigs=(), objects=(obj,))
    assert l2.classify_c5(f, 3) == ("specific", "object_on_page")


# 9 -------------------------------------------------------------------------------------------------------------------
def test_document_that_lists_other_procedures_is_a_list():
    foreign = " ".join(f"{i:06d}ABCD" for i in range(300))
    f = feats(ct="application/pdf", doc_text=f"Elenco affidamenti CIG {CIG} {foreign}")
    assert l2.classify_c5(f, 300) == ("generic", "document_list_with_procedure")
    assert l2.classify_c5(f, 1) == ("not_decidable", "document_list_with_procedure")
    f = feats(ct="application/pdf", doc_text=f"Determina CIG {CIG}")
    assert l2.classify_c5(f, 1) == ("specific", "document_with_procedure")
    f = feats(ct="application/pdf", doc_text="carta uffici comunali fornitura anno 2025 varie", cigs=())
    assert l2.classify_c5(f, 1)[0] == "not_decidable"


# 10 ------------------------------------------------------------------------------------------------------------------
def test_supplement_interrupted_leaves_nothing_written(tmp_path, monkeypatch):
    monkeypatch.setattr(l2, "WORK", tmp_path)
    c = l2.db("r")
    c.execute("INSERT INTO urls VALUES('u1','https://a.it/x','a.it','1.1.1.1','m','single',1,1,'','','')")
    c.execute("INSERT INTO measures VALUES('u1','server',1,'t','skipped_busy_ip','{}')")
    c.commit()
    (tmp_path / "r.manifest.json").write_text(json.dumps({"seed": "s", "inputs": {}}), encoding="utf-8")
    monkeypatch.setitem(sys.modules, "duckdb", types.SimpleNamespace(
        connect=lambda: types.SimpleNamespace(execute=lambda *a, **k: None)))

    def boom(a, d):
        raise RuntimeError("interrupted")

    monkeypatch.setattr(l2, "_population", boom)
    with pytest.raises(RuntimeError):
        l2.cmd_supplement(argparse.Namespace(run="r"))
    assert l2.db("r").execute("SELECT count(*) FROM sample_changes").fetchone()[0] == 0


# 11 ------------------------------------------------------------------------------------------------------------------
def test_review_keeps_labels_and_export_keeps_result_version(tmp_path, monkeypatch):
    monkeypatch.setattr(l2, "WORK", tmp_path)
    c = l2.db("r")
    c.execute("INSERT INTO urls VALUES('u1','https://a.it/x','a.it','1.1.1.1','m','single',1,1,'','','')")
    c.execute("INSERT INTO results VALUES('u1','generic','section_page','not_assessed','c5_generic',?,"
              "'pvl-L2-0.2','t')", (json.dumps({"page_outcome": "page_ok"}),))
    c.commit()
    rev = tmp_path / "r" / "review"
    rev.mkdir(parents=True)
    (rev / "review-c5-eval.csv").write_text("url_id,url,label,note\nu1,https://a.it/x,generic,\n", encoding="utf-8")
    a = argparse.Namespace(run="r", characteristic="c5", set="eval", n=100, force=False)
    with pytest.raises(SystemExit):
        l2.cmd_review(a)
    assert "generic" in (rev / "review-c5-eval.csv").read_text(encoding="utf-8")
    (tmp_path / "r.manifest.json").write_text("{}", encoding="utf-8")
    l2.cmd_export(argparse.Namespace(run="r"))
    with (tmp_path / "r" / "level2.csv").open(encoding="utf-8") as fh:
        assert [r["method_version"] for r in csv.DictReader(fh)] == ["pvl-L2-0.2"]
