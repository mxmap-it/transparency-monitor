"""PVL livello 2 (pvl-L2-0.2, W1-6): regole deterministiche di C5 e C6, campione, revisione a mano, WARC."""
from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

import pytest

from visibilita_pa.core import warc
from visibilita_pa.products.pvl import level2 as l2

FIX = Path(__file__).parent / "fixture" / "pvl_level2"


def feats(html="", url="https://gare.example.it/procedura/123", final="", cigs=("B0A0C0F94B",), family=(),
          objects=("Fornitura di carta per gli uffici comunali anno 2025",), ct="text/html", doc_text="",
          outcome="page_ok"):
    f = l2.page_features(html, url, final or url, list(cigs), set(family), list(objects), ct, doc_text)
    f["page_outcome"] = outcome
    return f


def test_identifiers_in_english():
    keys = [*l2.C5_OUTCOMES, *l2.C6_OUTCOMES, *l2.STRATA, *l2.PAGE_OUTCOMES, *l2.EXPORT_FIELDS,
            *l2.REVIEW_LABELS["c5"], *l2.REVIEW_LABELS["c6"]]
    for k in keys:
        assert re.fullmatch(r"[a-z0-9_]+", k), k
    f = feats("<p>x</p>")
    for k in f:
        assert re.fullmatch(r"[a-z0-9_]+", k), k


def test_visible_text_drops_scripts_head_and_options():
    html = ("<html><head><title>T</title><script>var B0A0C0F94B=1</script></head><body><select><option>B1111111AA"
            "</option></select><p>CIG&nbsp;B0A0C0F94B</p><!-- B2222222BB --></body></html>")
    t = l2.visible_text(html)
    assert t == "CIG B0A0C0F94B"


def test_object_match_levels():
    page = l2.content_words("Oggetto: FORNITURA DI CARTA per gli uffici comunali – anno 2025. Scadenza 3/3")
    assert l2.object_match("Fornitura di carta per gli uffici comunali anno 2025", page, set(page.split())) == "exact"
    page3 = l2.content_words("DECISIONE DI CONTRATTARE PER LA FORNITURA ANNUALE DI PRODOTTI QIAGEN NELL'AMBITO")
    assert l2.object_match("FORNITURA ANNUALE PRODOTTI QIAGEN", page3, set(page3.split())) == "exact"
    long = "Servizio di manutenzione ordinaria e straordinaria degli impianti di illuminazione pubblica del territorio"
    page2 = l2.content_words("Bando: servizio di manutenzione ordinaria e straordinaria degli impianti di illuminazione - lotto 1")
    assert l2.object_match(long, page2, set(page2.split())) == "prefix"
    assert l2.object_match("Lavori", page, set(page.split())) == ""  # troppo corto per dire qualcosa


def test_home_url():
    assert l2.is_home_url("https://www.comune.esempio.it/")
    assert l2.is_home_url("https://www.comune.esempio.it/index.php")
    assert l2.is_home_url("https://www.comune.esempio.it/?lang=it")
    assert not l2.is_home_url("https://www.comune.esempio.it/?id=12")
    assert not l2.is_home_url("https://www.comune.esempio.it/bandi-di-gara")


def test_document_links_exclude_manuals_and_put_key_acts_first():
    html = ('<a href="/manuale-operatore.pdf">Manuale operatore economico</a>'
            '<a href="/allegati/capitolato_tecnico.pdf">Capitolato tecnico</a>'
            '<a href="/x/download.php?id=7">Scarica determina a contrarre</a>'
            '<a href="/x/elenco.pdf">Elenco prezzi</a>'
            '<a href="/privacy.pdf">Informativa privacy</a><a href="/logo.png">logo</a>')
    d = l2.document_links(html, "https://gare.example.it/procedura/123")
    assert [x["url"].rsplit("/", 1)[1] for x in d] == ["capitolato_tecnico.pdf", "download.php?id=7", "elenco.pdf"]
    assert d[0]["key_act"] and d[1]["key_act"] and not d[2]["key_act"]
    # a file-only endpoint is a document whatever the anchor text (Maggioli downloadDocumentoPubblico)
    m = l2.document_links('<a href="/PortaleAppalti/do/FrontEnd/DocDig/downloadDocumentoPubblico.action?codice=G1&id=5">'
                          '253_2025_decisione a contrarre</a>', "https://x.it/PortaleAppalti/it/ppgare_detail.wp")
    assert len(m) == 1 and m[0]["key_act"]


def test_subpage_link_same_procedure_only():
    html = ('<a href="/documentazione">Documentazione</a>'
            '<a href="/procedura/123/documenti">Documenti di gara</a>')
    assert l2.subpage_link(html, "https://gare.example.it/procedura/123") == \
        "https://gare.example.it/procedura/123/documenti"
    assert l2.subpage_link('<a href="/documentazione">Documentazione</a>', "https://gare.example.it/procedura/123") == ""


def test_subpage_link_prefers_the_tender_documents_tab():
    base = "https://x.maggiolicloud.it/PortaleAppalti/it/ppgare_detail.wp?codice=G01676"
    html = ('<a href="ppgare_detail.wp?actionPath=/viewAttiDocumenti.action&codice=G01676">Altri atti e documenti</a>'
            '<a href="ppgare_detail.wp?actionPath=/viewDocumenti.action&codice=G01676">Documentazione di gara</a>'
            '<a href="ppgare_avvisi_atti_doc_gen.wp">Atti e documenti di carattere generale riferiti a tutte le '
            'procedure</a>')
    assert "viewDocumenti.action" in l2.subpage_link(html, base)


def test_c5_procedure_not_available():
    html = "<p>" + "menu " * 100 + "</p><p>Avvisi: Appalto in fase di definizione o non pubblicato</p>"
    assert l2.classify_c5(feats(html)) == ("not_decidable", "procedure_not_available")


def test_title_and_h1_ignore_conditional_comments():
    html = ("<html><head><title>Dettaglio procedura</title></head><body><!--[if lte IE 8]><h1>Attenzione!</h1>"
            "<![endif]--><h1>Gara 12</h1></body></html>")
    f = feats(html)
    assert f["h1"] == "Gara 12"


def test_c5_cig_on_page_is_specific_even_with_a_few_foreign_cigs():
    html = "<h1>Procedura</h1><p>CIG B0A0C0F94B</p><p>Altri: B1111111AA B2222222BB</p>"
    f = feats(html)
    assert f["cigs_found"] == ["B0A0C0F94B"] and f["foreign_cigs"] == 2
    assert l2.classify_c5(f) == ("specific", "cig_on_page")


def test_c5_lots_of_the_same_procedure_are_not_foreign():
    lots = [f"B00000{i:04X}" for i in range(12)]
    html = "<p>" + " ".join(lots) + "</p>"
    f = feats(html, cigs=(lots[0],), family=lots[1:])
    assert f["foreign_cigs"] == 0
    assert l2.classify_c5(f)[0] == "specific"


def test_c5_list_without_our_procedure_is_generic():
    html = "<table>" + "".join(f"<tr><td>B00000{i:04X}</td><td>Gara {i}</td></tr>" for i in range(5)) + "</table>"
    assert l2.classify_c5(feats(html)) == ("generic", "list_of_other_procedures")


def test_c5_list_with_our_procedure():
    html = "<p>B0A0C0F94B</p>" + "".join(f"<p>B00000{i:04X}</p>" for i in range(12))
    assert l2.classify_c5(feats(html)) == ("not_decidable", "list_with_procedure")
    assert l2.classify_c5(feats(html), n_procedures=5) == ("generic", "list_with_procedure")


def test_c5_login_challenge_search_and_file_sharing():
    f = feats("<html><head><title>Accesso all'account</title></head><body><form><input type=password></form></body>"
              "</html>", final="https://login.microsoftonline.com/x/oauth2/authorize?client_id=1")
    assert l2.classify_c5(f) == ("not_decidable", "login_required")
    f = feats("<title>Verifica di sicurezza</title><p>Verifichiamo che non sei un bot</p>")
    assert l2.classify_c5(f) == ("not_decidable", "bot_challenge")
    body = "<p>" + "risultato " * 100 + "</p>"
    assert l2.classify_c5(feats(body, url="https://www.bing.com/search?q=appalti")) == \
        ("generic", "search_engine_results")
    assert l2.classify_c5(feats(body, url="https://www.bing.com/ck/a?p=1")) == ("not_decidable", "search_engine_redirect")
    f = feats("<title>documenti - Google Drive</title>" + body, url="https://drive.google.com/drive/folders/abc")
    assert l2.classify_c5(f, n_procedures=5) == ("not_decidable", "file_sharing_folder")


def test_c5_platform_home_by_file_or_title():
    body = "<p>" + "menu " * 100 + "</p>"
    assert l2.classify_c5(feats(body, url="https://x.it/PortaleAppalti/it/homepage.wp?actionPath=/x")) == \
        ("generic", "home_page")
    f = feats("<html><head><title>Portale gare d'appalto|Home</title></head><body>" + body + "</body></html>",
              url="https://x.it/PortaleAppalti/it/ppgare_bandi_lista.wp")
    assert l2.classify_c5(f) == ("generic", "home_page")
    f = feats("<html><head><title>Portale gare d'appalto|Dettaglio procedura</title></head><body>" + body +
              "</body></html>")
    assert not f["home"] and not f["section_title"]


def test_c5_register_of_acts():
    items = "".join(f'<a href="download.asp?ente=x&idfile={i}">det tecnico n. {270 + i}-2025 pdf</a>' for i in range(7))
    f = feats("<p>DETERMINA A CONTRARRE ... CIG B0A0C0F94B</p>" + items)
    assert f["act_list"] and l2.classify_c5(f) == ("generic", "list_of_acts")
    page = ('<p>CIG B0A0C0F94B</p><a href="/d/disciplinare.pdf">Disciplinare</a><a href="/d/capitolato.pdf">Capitolato</a>'
            '<a href="/d/dgue.pdf">DGUE</a><a href="/d/det.pdf">Determina n. 12</a><a href="/d/verb.pdf">Verbale n. 1</a>')
    assert not feats(page)["act_list"]


def test_c5_home_page():
    f = feats("<p>" + "Benvenuti nel sito del comune. " * 40 + "</p>", url="https://www.comune.esempio.it/")
    assert l2.classify_c5(f) == ("generic", "home_page")
    f = feats("<p>Avviso: B0A0C0F94B</p>", url="https://www.comune.esempio.it/")
    assert l2.classify_c5(f) == ("not_decidable", "home_mentions_procedure")


def test_c5_section_title_and_shared_link():
    body = "<p>" + "Testo della sezione. " * 40 + "</p>"
    f = feats(f"<html><head><title>Bandi di gara e contratti - Comune</title></head><body>{body}</body></html>")
    assert l2.classify_c5(f) == ("generic", "section_page")
    f = feats(f"<html><head><title>Pagina</title></head><body>{body}</body></html>")
    assert l2.classify_c5(f, n_procedures=3) == ("generic", "shared_link_without_procedure")
    assert l2.classify_c5(f, n_procedures=2) == ("not_decidable", "no_procedure_match")


def test_c5_js_shell_and_page_errors_are_not_decided():
    f = feats('<html><body><div id="root"></div><script src="/app.js"></script></body></html>')
    assert l2.classify_c5(f) == ("not_decidable", "js_rendered")
    assert l2.classify_c5(feats("<p>x</p>", outcome="page_error")) == ("not_decidable", "page_page_error")


def test_c5_document_url():
    f = feats("", ct="application/pdf", doc_text="Determina a contrarre CIG B0A0C0F94B")
    assert f["doc_url"] and l2.classify_c5(f) == ("specific", "document_with_procedure")
    f = feats("", ct="application/pdf", doc_text="")
    assert l2.classify_c5(f) == ("not_decidable", "document_without_match")


def test_c6_rules():
    f = feats("<p>CIG B0A0C0F94B</p>" + "<p>testo</p>" * 50)
    ok = {"status": 200, "magic": "pdf"}
    assert l2.classify_c6("specific", f, [ok], None) == ("present", "document_downloaded")
    assert l2.classify_c6("generic", f, [ok], None) == ("not_assessed", "c5_generic")
    login = {"status": 200, "magic": "html", "failure": "html_instead_of_document"}
    assert l2.classify_c6("specific", f, [login], None) == \
        ("not_decidable", "documents_not_downloaded:html_instead_of_document")
    assert l2.classify_c6("specific", f, [], None) == ("absent", "no_documents_on_page")
    g = feats('<p>CIG B0A0C0F94B</p><a href="/procedura/123/pubblicazioni">Pubblicazioni</a>' + "<p>testo</p>" * 50)
    assert g["subpage_candidate"] and l2.classify_c6("specific", g, [], None) == ("not_decidable", "subpage_not_fetched")
    assert l2.classify_c6("specific", f, [], {"outcome": "page_ok", "doc_links": 0}) == \
        ("absent", "no_documents_on_page_or_subpage")
    assert l2.classify_c6("specific", f, [], {"outcome": "page_error"}) == ("not_decidable", "subpage_page_error")
    big = {"status": 200, "magic": "", "too_large": True, "content_type": "application/pdf"}
    assert l2.is_document(big)


def test_pinned_resolve_only_for_ipv4():
    class P:
        def key_for(self, h):
            return {"a.it": "192.0.2.7", "b.it": "2001:db8::/64"}.get(h, "host:" + h)
    assert l2.pinned(P(), "https://a.it/x") == ("--resolve", "a.it:80:192.0.2.7", "--resolve", "a.it:443:192.0.2.7")
    assert l2.pinned(P(), "https://a.it:8443/x") == ("--resolve", "a.it:8443:192.0.2.7")
    assert l2.pinned(P(), "https://b.it/") == () and l2.pinned(P(), "https://c.it/") == ()


def test_magic():
    assert l2.magic(b"%PDF-1.7") == "pdf"
    assert l2.magic(b"PK\x03\x04rest") == "zip"
    assert l2.magic(b"\x30\x82\x10\x00") == "p7m"
    assert l2.magic(b"  <!DOCTYPE html><html>") == "html"


def test_wilson():
    lo, hi = l2.wilson(95, 100)
    assert 0.88 < lo < 0.90 and 0.97 < hi < 0.99
    assert l2.wilson(0, 0) == (0.0, 1.0)


def test_strata():
    assert l2.stratum_of({"url": "https://x.it/a.pdf", "content_type": "application/pdf"}) == "document"
    assert l2.stratum_of({"url": "https://x.it/", "content_type": "text/html"}) == "home"
    assert l2.stratum_of({"url": "https://x.it/a", "signals": "redirect_to_home;redirects:1"}) == "home"
    assert l2.stratum_of({"url": "https://x.it/a", "n_procedures": 12}) == "shared_10"
    assert l2.stratum_of({"url": "https://x.it/a", "n_procedures": 2}) == "shared_2"
    assert l2.stratum_of({"url": "https://x.it/a", "n_procedures": 1, "model_urls": 25}) == "template"
    assert l2.stratum_of({"url": "https://x.it/a", "n_procedures": 1, "model_urls": 1}) == "single"


def test_choose_is_deterministic_and_respects_busy_ips_and_cap():
    rows = [{"url_id": f"{i:064x}", "host": f"h{i % 7}.it", "stratum": "single"} for i in range(200)]
    key = lambda h: "10.0.0." + h[1]  # noqa: E731
    busy = l2.Busy({"10.0.0.3"}, {"h5.it"})
    a = l2.choose([dict(r) for r in rows], "seed", {"single": 20}, key, busy=busy, ip_cap=5)
    b = l2.choose([dict(r) for r in rows], "seed", {"single": 20}, key, busy=busy, ip_cap=5)
    assert [r["url_id"] for r in a] == [r["url_id"] for r in b]
    assert len(a) == 20 and all(r["ip_key"] not in ("10.0.0.3", "10.0.0.5") for r in a)
    assert max(sum(1 for r in a if r["ip_key"] == k) for k in {r["ip_key"] for r in a}) <= 5
    # IP già pieni nel campione (integrazione): non si superano
    c = l2.choose([dict(r) for r in rows], "seed", {"single": 20}, key, busy=busy, ip_cap=5,
                  per_ip={"10.0.0.0": 5, "10.0.0.1": 5})
    assert len(c) == 15 and not {r["ip_key"] for r in c} & {"10.0.0.0", "10.0.0.1"}
    assert busy.hit(key, "H5.it") and busy.hit(key, "h3.it") and not busy.hit(key, "h2.it")


def test_choose_skips_unresolved_hosts():
    rows = [{"url_id": f"{i:064x}", "host": f"h{i}.it", "stratum": "single"} for i in range(10)]
    got = l2.choose(rows, "s", {"single": 10}, lambda h: "host:" + h if h == "h1.it" else "10.0.1." + h[1:-3],
                    busy=l2.Busy(), ip_cap=5)
    assert len(got) == 9 and "h1.it" not in {r["host"] for r in got}


def test_review_draw_and_evaluate():
    results = [(f"u{i}", "generic") for i in range(50)] + [(f"s{i}", "specific") for i in range(200)] + \
              [(f"n{i}", "not_decidable") for i in range(100)]
    drawn = l2.review_draw(results, l2.REVIEW_PLAN["c5"], "seed", exclude={"u1"}, n=100)
    assert len(drawn) == 100 and "u1" not in {u for u, _ in drawn}
    assert l2.review_draw(results, l2.REVIEW_PLAN["c5"], "seed", set(), 100) == \
        l2.review_draw(results, l2.REVIEW_PLAN["c5"], "seed", set(), 100)
    pred = dict(drawn)
    labels = {}
    for u, p in drawn:
        labels[u] = {"generic": "generic", "specific": "specific", "not_decidable": "specific"}[p]
    wrong = [u for u, p in drawn if p == "generic"][:3]
    for u in wrong:
        labels[u] = "specific"
    ev = l2.evaluate(pred, labels, {"generic": 50, "specific": 200, "not_decidable": 100}, "generic", "specific")
    g = ev["by_predicted"]["generic"]
    assert g["n"] == 35 and g["correct"] == 32 and g["precision"] == round(32 / 35, 4)
    assert ev["by_predicted"]["specific"]["precision"] == 1.0
    assert ev["recall_estimate"]["generic"]["recall"] == 1.0
    assert ev["recall_estimate"]["specific"]["recall"] < 1.0  # i non decisi sono «specific» a mano


def test_warc_roundtrip(tmp_path):
    w = warc.WarcWriter(tmp_path / "x.warc.gz", {"software": "test", "run": "r"})
    ref = w.resource("https://gare.example.it/doc.pdf", b"%PDF-1.4 test", "application/pdf", ip="192.0.2.1")
    meta = w.metadata("https://gare.example.it/doc.pdf", {"status": 200}, refers_to=ref["record_id"])
    recs = list(warc.iter_records(tmp_path / "x.warc.gz"))
    assert [r[0]["WARC-Type"] for r in recs] == ["warcinfo", "resource", "metadata"]
    fields, block = warc.read_record(tmp_path / "x.warc.gz", ref["offset"], ref["length"])
    assert block == b"%PDF-1.4 test" and fields["WARC-Block-Digest"] == warc.digest(block)
    assert fields["WARC-Warcinfo-ID"] == recs[0][0]["WARC-Record-ID"]
    fields, block = warc.read_record(tmp_path / "x.warc.gz", meta["offset"], meta["length"])
    assert json.loads(block) == {"status": 200} and fields["WARC-Refers-To"] == ref["record_id"]
    # ripresa: un writer nuovo sullo stesso file non riscrive warcinfo
    w2 = warc.WarcWriter(tmp_path / "x.warc.gz", {"software": "test"})
    w2.resource("https://gare.example.it/b", b"<html></html>", "text/html")
    assert [r[0]["WARC-Type"] for r in warc.iter_records(tmp_path / "x.warc.gz")].count("warcinfo") == 1
    with gzip.open(tmp_path / "x.warc.gz", "rb") as fh:
        assert fh.read().startswith(b"WARC/1.1\r\n")


def test_warc_streaming_from_file(tmp_path):
    """W1-6 dopo l'OOM del 2/12: un documento va nel WARC dal file su disco, a pezzi, con lo stesso digest e lo
    stesso blocco di un record scritto dalla memoria; la lettura (`iter_records`) è in streaming."""
    src = tmp_path / "doc.part"
    data = b"%PDF-1.7\n" + bytes(range(256)) * 9000  # > 2 pezzi da 1 MB
    src.write_bytes(data)
    w = warc.WarcWriter(tmp_path / "s.warc.gz", {"software": "test"})
    ref = w.resource_file("https://gare.example.it/a.pdf", src, "application/pdf", ip="192.0.2.1")
    mem = w.resource("https://gare.example.it/a.pdf", data, "application/pdf")
    f1, b1 = warc.read_record(tmp_path / "s.warc.gz", ref["offset"], ref["length"])
    f2, b2 = warc.read_record(tmp_path / "s.warc.gz", mem["offset"], mem["length"])
    assert b1 == b2 == data and f1["WARC-Block-Digest"] == f2["WARC-Block-Digest"] == warc.digest(data)
    assert f1["Content-Length"] == str(len(data)) and f1["WARC-IP-Address"] == "192.0.2.1"
    assert [r[0]["WARC-Type"] for r in warc.iter_records(tmp_path / "s.warc.gz")] == ["warcinfo", "resource", "resource"]


def test_script_links_of_maggioli_are_documents():
    """pvl-L2-0.2 (verifica a mano del 2/12, C6 «absent» al 66%): Maggioli PortaleAppalti scrive i documenti firmati
    come href="#" con onclick="onDownloadSignedDoc('…downloadDocumentoPubblico.action&amp;id=…')"."""
    html = ("""<ul><li><a href="#" onclick="onDownloadSignedDoc('https://gare.example.it/PortaleAppalti/it/"""
            """ppgare_detail.wp?actionPath=/ExtStr2/do/FrontEnd/DocDig/downloadDocumentoPubblico.action&amp;"""
            """currentFrame=7&amp;id=17021&amp;idprg=');" title="Info firma digitale" class='bkg p7m'>"""
            """ CAPITOLATO SPECIALE APPALTO </a></li>"""
            """<li><a href="#" onclick="toggle('menu')">Menu</a></li><a href="mailto:x@example.it">m</a></ul>""")
    ds = l2.document_links(html, "https://gare.example.it/PortaleAppalti/it/ppgare_detail.wp")
    assert len(ds) == 1 and ds[0]["text"] == "CAPITOLATO SPECIALE APPALTO"
    assert ds[0]["url"].endswith("downloadDocumentoPubblico.action&currentFrame=7&id=17021&idprg=")
    assert [t for t, _ in l2.links(html, "https://gare.example.it/")] == ["CAPITOLATO SPECIALE APPALTO"]


def test_info_page_is_followed_one_hop(tmp_path, monkeypatch):
    """pvl-L2-0.2: Maggioli risponde al link del documento firmato con la pagina «Info firma digitale», che porta il
    file (.pdf.p7m e .pdf). Un salto verso il primo link a documento; il record HTML resta con `followed`."""
    info = ("""<html><body><a href="https://gare.example.it/PortaleAppalti/do/FrontEnd/FirmaDigitale/"""
            """downloadDocumentoPubblico.action?id=7826&amp;pos=0">det_00577.pdf.p7m</a></body></html>""")
    calls = []

    def fake(url, pacer, busy, spool):
        calls.append(url)
        spool.parent.mkdir(parents=True, exist_ok=True)
        if "FirmaDigitale" in url:
            spool.write_bytes(b"\x30\x82signed")
            return {"url": url, "final_url": url, "status": 200, "magic": "p7m", "sha256": "s", "content_type": ""}, spool
        spool.write_bytes(info.encode())
        return {"url": url, "final_url": url, "status": 200, "magic": "html", "content_type": "text/html",
                "failure": "html_instead_of_document"}, spool

    monkeypatch.setattr(l2, "fetch_document", fake)
    monkeypatch.setattr(l2, "WORK", tmp_path)
    m = l2.Measurer.__new__(l2.Measurer)
    m.run, m.busy = "r", l2.Busy()
    m.writer = warc.WarcWriter(tmp_path / "r.warc.gz", {"software": "test"})
    page = ("""<a href="#" onclick="onDownloadSignedDoc('https://gare.example.it/PortaleAppalti/it/ppgare_detail.wp?"""
            """actionPath=/ExtStr2/do/FrontEnd/DocDig/downloadDocumentoPubblico.action&amp;id=7826');">Determina</a>""")
    cands, docs, sub = m.documents("https://gare.example.it/p", page, "https://gare.example.it/p", None)
    assert len(calls) == 2 and "FirmaDigitale" in calls[1]
    assert docs[0]["followed"] is True and docs[1]["via"] == calls[0] and l2.is_document(docs[1])
    assert l2.classify_c6("specific", {"doc_url": False, "doc_links": 1, "js_shell": False, "login_form": False},
                          docs, None) == ("present", "document_downloaded")
    assert not list((tmp_path / "r" / "spool").glob("*"))  # spool removed


def test_warc_check_reads_back_the_evidence(tmp_path):
    w = warc.WarcWriter(tmp_path / "w" / "e.warc.gz", {"software": "test"})
    ref = w.resource("https://gare.example.it/a.pdf", b"%PDF-1.4 atto", "application/pdf")
    sha = __import__("hashlib").sha256(b"%PDF-1.4 atto").hexdigest()
    assert l2.warc_check(ref, sha, tmp_path / "w") == "ok"
    assert l2.warc_check(ref, "0" * 64, tmp_path / "w") == "digest_mismatch"
    assert l2.warc_check({}, sha, tmp_path / "w") == "missing"
    assert l2.warc_check(ref | {"length": ref["length"] - 5}, sha, tmp_path / "w") == "unreadable"


def test_page_args_cap_the_body():
    """Una pagina che è in realtà uno scaricamento senza fine (zip di una cartella Nextcloud) si ferma a
    MAX_PAGE_BYTES: curl rc 63 invece di riempire la memoria per tutto il timeout."""
    class P:
        def key_for(self, host):
            return "192.0.2.7"
    args = l2.page_args(P(), "https://gare.example.it/x")
    assert args[-2:] == ("--max-filesize", str(l2.MAX_PAGE_BYTES))
    assert "--resolve" in args


def test_fetch_document_spools_to_disk(tmp_path, monkeypatch):
    """Il corpo del documento lo scrive curl su file (-o), mai in memoria; sha256, magic e byte si leggono dal file."""
    import contextlib
    import subprocess as sp
    body = b"%PDF-1.4 " + b"x" * 3_000_000

    def fake_run(args, capture_output, timeout):
        out = Path(args[args.index("-o") + 1])
        out.write_bytes(body)
        trace = "< HTTP/1.1 200 OK\r\n< Content-Type: application/pdf\r\n<\r\n"
        return sp.CompletedProcess(args, 0, json.dumps({"http_code": 200, "url_effective": args[-1]}).encode(),
                                   trace.encode())

    class P:
        def key_for(self, host):
            return "host:" + host

        def __call__(self, host):
            return contextlib.nullcontext()

    monkeypatch.setattr(l2.subprocess, "run", fake_run)
    monkeypatch.setattr(l2, "store_blob", lambda b: "t" * 64)
    rec, path = l2.fetch_document("https://gare.example.it/a.pdf", P(), l2.Busy(), tmp_path / "sp" / "1.part")
    assert path == tmp_path / "sp" / "1.part" and path.read_bytes() == body
    assert rec["bytes"] == len(body) and rec["magic"] == "pdf" and "failure" not in rec
    assert rec["sha256"] == __import__("hashlib").sha256(body).hexdigest()
    assert l2.is_document(rec)


@pytest.mark.parametrize("name", sorted(p.name for p in FIX.glob("*.json")) if FIX.exists() else [])
def test_real_pages(name):
    """Pagine reali archiviate dal campione 2026-12-sample (corpo ridotto, CIG e oggetti dal mirror): l'esito atteso
    è quello della verifica a mano."""
    case = json.loads((FIX / name).read_text(encoding="utf-8"))
    html = (FIX / case["html"]).read_text(encoding="utf-8") if case.get("html") else ""
    f = l2.page_features(html, case["url"], case["final_url"], case["cigs"], set(case.get("family", [])),
                         case.get("objects", []), case.get("content_type", "text/html"), "")
    f["page_outcome"] = "page_ok"
    c5, _ = l2.classify_c5(f, case.get("n_procedures", 1))
    assert c5 == case["expected_c5"], (name, f)
    if "expected_c6" in case:
        assert l2.classify_c6(c5, f, case.get("docs", []), case.get("subpage"))[0] == case["expected_c6"]


def test_static_c5_anac_generic_dashboard():
    # D5 (a), pvl-L2-0.3: link di procedure diverse alla dashboard generica ANAC = C5 generico, senza leggere la pagina
    dash = "https://dati.anticorruzione.it/superset/dashboard/appalti/"
    assert l2.static_c5(dash, 5) and l2.static_c5(dash.rstrip("/"), 2)
    assert not l2.static_c5(dash, 1)                                        # una sola procedura: decidono le regole
    assert not l2.static_c5(dash + "?native_filters_key=abc", 5)            # filtro salvato: non è la dashboard nuda
    assert l2.static_c5("https://dati.anticorruzione.it/superset/dashboard/dettaglio_cig/?cig=CODICECIG", 3)
    assert l2.static_c5("https://dati.anticorruzione.it/superset/dashboard/dettaglio_cig/?cig=", 3)
    assert not l2.static_c5("https://dati.anticorruzione.it/superset/dashboard/dettaglio_cig/?cig=B0CB5FE924", 3)
    assert not l2.static_c5("https://www.comune.x.it/superset/dashboard/appalti/", 9)
    assert l2.classify_c5({"page_outcome": "page_error"}, 4, dash) == ("generic", "anac_generic_dashboard")
    assert l2.classify_c5({"page_outcome": "page_error"}, 4) == ("not_decidable", "page_page_error")


def test_publication_threshold():
    # D5 (c): nessun C5/C6 in pubblico sotto il 95% su un campione umano di almeno 200 casi
    assert l2.publishable(0.95, 200) and not l2.publishable(0.98, 100) and not l2.publishable(0.94, 400)
