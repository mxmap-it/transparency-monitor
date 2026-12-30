"""PVL livello 2, seguito della rilettura delle correzioni del 30/12/2026 (versione «prossima» del metodo)."""
from __future__ import annotations

from visibilita_pa.products.pvl import level2 as l2

URL = "https://gare.example.it/procedura/123"
CIG = "B0A0C0F94B"
OBJ = "Fornitura di carta per gli uffici comunali anno 2025"


def feats(html):
    f = l2.page_features(html, URL, URL, [CIG], set(), [OBJ], "text/html", "")
    f["page_outcome"] = "page_ok"
    return f


def test_anchor_inside_a_button_is_still_a_link():
    html = '<button class="btn"><a href="/allegati/bando.pdf">Scarica</a></button>'
    assert [d["url"] for d in l2.document_links(html, URL)] == ["https://gare.example.it/allegati/bando.pdf"]
    # a button with onclick around an anchor: both read, in page order
    html = ("<button onclick=\"location.href='/doc/a.pdf'\">Scarica bando</button>"
            '<p><a href="/doc/b.pdf">Disciplinare</a></p>')
    assert [u for _, u in l2.links(html, URL)] == ["https://gare.example.it/doc/a.pdf",
                                                   "https://gare.example.it/doc/b.pdf"]


def test_tab_and_print_commands_are_not_script_documents():
    for ctl in ("<a href=\"#\" onclick=\"showTab('doc')\">Documenti</a>",
                '<button onclick="window.print()">Stampa documento</button>',
                "<a href=\"javascript:toggle('allegati')\">Allegati</a>"):
        f = feats(f"<p>CIG {CIG}</p>{ctl}")
        assert f["script_doc_links"] == 0, ctl
        assert l2.classify_c6("specific", f, [], None) == ("absent", "no_documents_on_page")


def test_privacy_and_cookie_links_are_excluded_even_with_an_act_word():
    for a in ('<a href="/d/1.pdf">Avviso cookie</a>', '<a href="/d/2.pdf">Informativa privacy avviso</a>',
              '<a href="/d/3.pdf">Istruzioni per la compilazione dell\'avviso</a>'):
        assert l2.document_links(a, URL) == [], a
    assert len(l2.document_links('<a href="/d/4.pdf">Verbale di verifica requisiti</a>', URL)) == 1


def test_register_of_determinations_with_lots_stays_a_register():
    reg = "".join(f'<a href="/d/{i}.pdf">Determina n. {i} – aggiudicazione lotto {i}</a>' for i in range(1, 7))
    assert l2.classify_c5(feats(reg), 3) == ("generic", "list_of_acts")
    assert not l2.numbered_act("Chiarimento n. 3")
    assert l2.numbered_act("Determina n. 12 – verbale di gara")


def test_supplement_round_survives_exclusion_of_its_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(l2, "WORK", tmp_path)
    c = l2.db("r")
    c.execute("CREATE TABLE IF NOT EXISTS supplement_rounds(round INTEGER PRIMARY KEY, ts TEXT)")
    c.execute("INSERT INTO supplement_rounds VALUES(1,'t')")
    # every URL added in round 1 was later excluded: no «added_supplement_1» row is left
    c.execute("INSERT INTO sample_changes VALUES('u1','excluded_busy','t')")
    c.commit()
    manifest = {"supplements": [{"round": 1, "ledger": True}, {"round": 2, "ledger": True}]}
    assert l2.committed_supplement_rounds(c, manifest) == 1       # round 2 was never committed
    assert l2.committed_supplement_rounds(c, {"supplements": [{"round": 3}]}) == 3   # older code: committed first


def test_truncated_evidence_does_not_fail_verify_warc(tmp_path, monkeypatch):
    import argparse
    import json
    monkeypatch.setattr(l2, "WORK", tmp_path)
    c = l2.db("r")
    c.execute("INSERT INTO urls VALUES('u1','https://a.it/x','a.it','1.1.1.1','m','single',1,1,'','','')")
    c.execute("INSERT INTO results VALUES('u1','specific','document_with_procedure','present','link_is_document',"
              "'{}','pvl-L2-0.3','t')")
    c.execute("INSERT INTO measures VALUES('u1','server',1,'t','page_ok',?)",
              (json.dumps({"page": {"trace_sha256": "x", "bytes": 9_000_000}}),))
    c.commit()
    (tmp_path / "r").mkdir()
    monkeypatch.setattr(l2, "body_from_trace", lambda sha: b"%PDF-1.4 part")
    monkeypatch.setattr(l2, "warc_check", lambda rec, sha, wd: "ok")
    assert l2.cmd_verify_warc(argparse.Namespace(run="r")) == 0
    rep = json.loads((tmp_path / "r" / "warc-check.json").read_text(encoding="utf-8"))
    assert rep["evidence"] == {"truncated": 1}
