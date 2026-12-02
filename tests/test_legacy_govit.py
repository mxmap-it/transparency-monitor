"""Domini .gov.it scaduti e host interni (visibilita_pa/registry/legacy_govit.py, tools/legacy_govit.py):
decisione di Fabio del 1/12/2026. Nessuna rete: DNS e pagine sono finti."""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import legacy_govit as tool  # noqa: E402

from visibilita_pa.products.at import rules  # noqa: E402
from visibilita_pa.registry import ipa_offices  # noqa: E402
from visibilita_pa.registry import legacy_govit as lg  # noqa: E402


def test_internal_host_only_below_registered_domain():
    assert lg.internal_host("redazione-sito.int.guardiacostiera.gov.it")
    assert lg.internal_host("sitointernet-val.int.guardiacostiera.gov.it")
    assert lg.internal_host("redazione-comuni.regione.fvg.it")
    assert not lg.internal_host("www.asst-val.it") and not lg.internal_host("asst-val.it")
    assert not lg.internal_host("www.guardiacostiera.gov.it")
    # redazione, CMS e intranet (1/12): sotto il dominio registrato
    for h in ("editingei.difesa.it", "editingmm.difesa.it", "cms-prod.difesa.it", "portei-cms-prod.difesa.it",
              "intranet.esercito.difesa.it"):
        assert lg.internal_host(h), h
    for h in ("www.difesa.it", "editing.it", "www.editingsrl.it", "intranet.it", "www.cmsprodotti.it"):
        assert not lg.internal_host(h), h


def test_dead_domain_needs_both_www_variants_dead():
    alive = {"www.guardiacostiera.gov.it": True}
    assert not lg.dead_domain("guardiacostiera.gov.it", alive)      # refuso: la variante www esiste
    assert lg.dead_domain("www.icfoo.gov.it", {})
    assert not lg.dead_domain("www.icfoo.edu.it", {})               # solo .gov.it


def test_candidates_and_confirmation():
    assert lg.candidates("www.icfoo.gov.it", school=True) == ["icfoo.edu.it", "icfoo.it"]
    assert lg.candidates("www.comune.bar.gov.it", school=False) == ["comune.bar.it", "comune.bar.edu.it"]
    assert lg.school_code("istsc_rmic81200x") == "RMIC81200X"
    assert lg.confirm("… C.F. 97000000001 …", "97000000001", "x") == "cf"
    assert lg.confirm("codice meccanografico rmic81200x", "97000000001", "x", "istsc_rmic81200x") == "school_code"
    assert lg.confirm("Benvenuti all'Istituto Comprensivo Via Roma!", "97000000001", "ISTITUTO COMPRENSIVO VIA ROMA") == "name"
    assert lg.confirm("pagina di un altro ente", "97000000001", "IC Foo", "istsc_rmic81200x") == ""


def test_internal_host_is_not_an_at_section():
    assert rules.resource_rule("https://redazione-sito.int.guardiacostiera.gov.it/trasparenza") == "internal_host"
    assert "internal_host" in rules.NOT_A_SECTION
    assert rules.resource_rule("https://www.guardiacostiera.gov.it/portale/amministrazione-trasparente") is None


def test_targets_and_drafts_disabled(capsys):
    ipa = {"80234710582": {"ipa_code": "m_d", "name": "Ministero della Difesa", "category": "C1", "site": "", "pec": ""}}
    links = {"80007120399": ipa_offices.OfficeLink("80007120399", "15 Stormo", "", "97981460583",
                                                   "Aeronautica Militare", "override", "reparto"),
             "97981460583": ipa_offices.OfficeLink("97981460583", "Aeronautica Militare", "m_d", "80234710582",
                                                   "Ministero della Difesa", "override", "x", "autonomous",
                                                   "Aeronautica Militare", "sito e AT propri")}
    assert tool.target_of("80007120399", ipa, links) == ("97981460583", "parent_of_office")
    assert tool.target_of("97981460583", ipa, links) == ("97981460583", "autonomous")
    assert tool.head_of("80007120399", links) == "97981460583" and tool.head_of("97981460583", links) == "97981460583"
    # comunicazioni sospese (Fabio, 1/12 sera): il comando non genera nulla
    assert tool.main(["drafts"]) == 2
    assert "comunicazioni sospese" in capsys.readouterr().err


def test_classify_link_host_types():
    alive = {"www.guardiacostiera.gov.it": True, "guardiacostiera.gov.it": False, "trasparenza.mit.gov.it": True,
             "www.inps.gov.it": False, "inps.gov.it": True, "www.icfoo.gov.it": False, "icfoo.gov.it": False}
    typos = {"traparenza.mit.gov.it": "trasparenza.mit.gov.it"}
    fam = {"www.guardiacostiera.gov.it"}
    assert lg.classify_link_host("redazione-sito.int.guardiacostiera.gov.it", alive, fam, typos) == \
        (lg.LINK_INTERNAL, "")
    assert lg.classify_link_host("guardiacostiera.gov.it", alive, fam, typos) == \
        (lg.LINK_TYPO, "www.guardiacostiera.gov.it")                     # solo www di differenza, host dell'ente
    assert lg.classify_link_host("traparenza.mit.gov.it", alive, set(), typos) == \
        (lg.LINK_TYPO, "trasparenza.mit.gov.it")                         # elenco esplicito
    assert lg.classify_link_host("www.inps.gov.it", alive, set(), typos) == ("", "")   # variante viva ma non dell'ente
    assert lg.classify_link_host("www.icfoo.gov.it", alive, set(), typos) == (lg.LINK_LEGACY, "")
    assert lg.classify_link_host("www.guardiacostiera.gov.it", alive, fam, typos) == ("", "")


def test_shipped_typo_list():
    typos = lg.read_typos()
    assert len(typos) >= 20 and all(v and v != k for k, v in typos.items())


def test_identifiers_in_english():
    for k in [*lg.LINK_DEFECTS, *lg.STATUSES, lg.DEFECT_IPA, *tool.IPA_COLUMNS, *tool.DEFECT_COLUMNS]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k


# --- legacy-govit-0.4 (W1-5): refusi «senza www» su tutti i domini, stato DNS, prova per riga -----------------------

def test_www_typo_rule_applies_to_all_domains():
    alive = {"unina.it": False, "www.unina.it": True, "www.foo.it": False, "foo.it": True,
             "bar.it": False, "www.bar.it": False}
    assert lg.classify_link_host("unina.it", alive, {"www.unina.it"}, {}) == (lg.LINK_TYPO, "www.unina.it")
    assert lg.classify_link_host("www.foo.it", alive, {"foo.it"}, {}) == (lg.LINK_TYPO, "foo.it")
    assert lg.classify_link_host("unina.it", alive, set(), {}) == ("", "")       # la variante non è dell'ente
    assert lg.classify_link_host("bar.it", alive, {"www.bar.it"}, {}) == ("", "")  # nessuna variante viva
    assert lg.classify_link_host("www.unina.it", alive, {"unina.it"}, {}) == ("", "")  # risolve
    assert lg.classify_link_host("nonchiesto.it", alive, {"www.nonchiesto.it"}, {}) == ("", "")  # mai interrogato
    # doppio www: la variante è l'host senza il primo www.
    assert lg.classify_link_host("www.www.acquistinretepa.it", {"www.www.acquistinretepa.it": False,
                                                                "www.acquistinretepa.it": True},
                                 {"www.acquistinretepa.it"}, {}) == (lg.LINK_TYPO, "www.acquistinretepa.it")


def test_legacy_govit_needs_definitive_answers_for_both_variants():
    assert lg.classify_link_host("www.icbar.gov.it", {"www.icbar.gov.it": False}, set(), {}) == ("", "")
    assert lg.classify_link_host("www.icbar.gov.it", {"www.icbar.gov.it": False, "icbar.gov.it": False},
                                 set(), {}) == (lg.LINK_LEGACY, "")
    assert lg.classify_link_host("www.bar.it", {"www.bar.it": False, "bar.it": False}, set(), {}) == ("", "")


def _raiser(code):
    def f(host, port):
        raise lg.socket.gaierror(code, "x")
    return f


def test_dns_status_codes():
    sk = lg.socket
    assert lg.dns_status("a.it", resolver=lambda h, p: [("x",)]) == lg.DNS_OK
    assert lg.dns_status("a.it", resolver=_raiser(sk.EAI_NONAME)) == lg.DNS_NXDOMAIN
    assert lg.dns_status("a.it", resolver=_raiser(sk.EAI_NODATA)) == lg.DNS_NODATA
    assert lg.dns_status("a.it", resolver=_raiser(sk.EAI_AGAIN)) == lg.DNS_TEMPORARY
    assert lg.dns_status("a.it", resolver=_raiser(sk.EAI_FAIL)) == lg.DNS_SERVFAIL

    def bad_name(h, p):
        raise UnicodeError("label too long")
    assert lg.dns_status("a" * 70 + ".it", resolver=bad_name) == lg.DNS_NXDOMAIN
    assert set(lg.DNS_DEAD) == {lg.DNS_NXDOMAIN, lg.DNS_NODATA}


def test_dns_many_retries_only_unknown_and_alive_skips_them():
    calls = {}

    def status(h):
        calls[h] = calls.get(h, 0) + 1
        if h == "flaky.it":
            return lg.DNS_TEMPORARY if calls[h] == 1 else lg.DNS_OK
        return {"dead.it": lg.DNS_NXDOMAIN, "down.it": lg.DNS_SERVFAIL}.get(h, lg.DNS_OK)
    st = lg.dns_many(["ok.it", "dead.it", "flaky.it", "down.it"], workers=2, retries=2, pause=0, status=status)
    assert st == {"ok.it": "ok", "dead.it": "nxdomain", "flaky.it": "ok", "down.it": "servfail"}
    assert calls == {"ok.it": 1, "dead.it": 1, "flaky.it": 2, "down.it": 3}
    assert lg.alive_from_dns(st) == {"ok.it": True, "dead.it": False, "flaky.it": True}


def test_typo_list_hosts_with_commas_are_quoted(tmp_path):
    typos = lg.read_typos()
    assert typos["trasparenza,cultura.gov.it"] == "trasparenza.cultura.gov.it"
    assert typos["prefettura,interno.gov.it"] == "prefettura.interno.gov.it"
    assert "trasparenza" not in typos and "prefettura" not in typos
    bad = tmp_path / "typos.csv"
    bad.write_text("typo_host,correct_host,reason\nfoo,bar.gov.it,foo.bar.gov.it,virgola\n", encoding="utf-8")
    try:
        lg.read_typos(bad)
    except ValueError as e:
        assert "virgolette" in str(e)
    else:
        raise AssertionError("una riga con campi in più deve essere un errore")


def _links():
    return {"80000000001": ipa_offices.OfficeLink("80000000001", "Ufficio X", "", "00000000001", "Università Y",
                                                  "sfe", "")}


def test_dns_targets_and_classify_pairs_with_evidence():
    links = _links()
    pairs = [("00000000001", "www.uniy.it"), ("80000000001", "uniy.it"),            # ufficio aggregato: refuso
             ("00000000002", "comune.z.it"), ("00000000002", "altro.it"),           # IPA: www.comune.z.it
             ("00000000003", "guardiacostiera.gov.it"), ("00000000003", "www.guardiacostiera.gov.it"),
             ("00000000004", "traparenza.mit.gov.it"), ("00000000005", "redazione-sito.int.foo.gov.it"),
             ("00000000006", "www.icfoo.gov.it"), ("00000000007", "solo.it")]
    ipa = {"00000000002": {"site": "https://www.comune.z.it/"}}
    typos = {"traparenza.mit.gov.it": "trasparenza.mit.gov.it"}
    pvl, ipa_h = tool.entity_hosts(pairs, ipa, links)
    assert pvl["00000000001"] == {"www.uniy.it", "uniy.it"} and ipa_h["00000000002"] == {"www.comune.z.it"}
    fam = {k: pvl.get(k, set()) | ipa_h.get(k, set()) for k in set(pvl) | set(ipa_h)}
    targets = tool.dns_targets(pairs, links, fam, typos)
    assert {"uniy.it", "www.uniy.it", "comune.z.it", "www.comune.z.it", "trasparenza.mit.gov.it",
            "www.icfoo.gov.it", "icfoo.gov.it"} <= targets
    assert not {"altro.it", "www.altro.it", "solo.it", "www.solo.it"} & targets   # nessuna variante dell'ente
    st = {"uniy.it": "nodata", "www.uniy.it": "ok", "comune.z.it": "nxdomain", "www.comune.z.it": "ok",
          "guardiacostiera.gov.it": "nxdomain", "www.guardiacostiera.gov.it": "ok",
          "trasparenza.mit.gov.it": "ok", "traparenza.mit.gov.it": "nxdomain", "www.traparenza.mit.gov.it": "nxdomain",
          "www.icfoo.gov.it": "nxdomain", "icfoo.gov.it": "nxdomain",
          "redazione-sito.int.foo.gov.it": "nxdomain", "www.redazione-sito.int.foo.gov.it": "nxdomain"}
    typed = tool.classify_pairs(pairs, links, pvl, ipa_h, typos, st)
    t = typed[("80000000001", "uniy.it")]
    assert (t["defect"], t["correct_host"], t["entity_cf"], t["evidence"], t["host_dns"], t["correct_host_dns"]) == \
        (lg.LINK_TYPO, "www.uniy.it", "00000000001", "pvl_link", "nodata", "ok")
    assert typed[("00000000002", "comune.z.it")]["evidence"] == "ipa_site"
    assert typed[("00000000003", "guardiacostiera.gov.it")]["evidence"] == "pvl_link"
    assert typed[("00000000004", "traparenza.mit.gov.it")]["evidence"] == "typo_list"
    assert typed[("00000000005", "redazione-sito.int.foo.gov.it")]["defect"] == lg.LINK_INTERNAL
    assert typed[("00000000006", "www.icfoo.gov.it")]["evidence"] == "dns_both_variants"
    assert set(typed) == {("80000000001", "uniy.it"), ("00000000002", "comune.z.it"),
                          ("00000000003", "guardiacostiera.gov.it"), ("00000000004", "traparenza.mit.gov.it"),
                          ("00000000005", "redazione-sito.int.foo.gov.it"), ("00000000006", "www.icfoo.gov.it")}
    # errore DNS temporaneo: nessun tipo, nessuna prova
    st2 = dict(st, **{"uniy.it": "temporary"})
    assert ("80000000001", "uniy.it") not in tool.classify_pairs(pairs, links, pvl, ipa_h, typos, st2)


def test_cmd_pvl_end_to_end_without_network(tmp_path, monkeypatch):
    link_cig = tmp_path / "link_cig.csv"
    with open(link_cig, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cig", "id_avviso", "data_pubblicazione", "cf_sa", "documenti_di_gara_link", "indirizzo_internet_sa"])
        w.writerow(["A1", "n1", "2025-01-01", "00000000001", "https://www.uniy.it/gare/1", "www.uniy.it"])
        w.writerow(["A2", "n2", "2025-01-02", "00000000001", "https://uniy.it/gare/2", "www.uniy.it"])
        w.writerow(["A3", "n3", "2025-01-03", "00000000006", "http://www.icfoo.gov.it/bandi", ""])
    ipa = tmp_path / "ipa.csv"
    ipa.write_text("Codice_fiscale_ente,Codice_IPA,Denominazione_ente,Codice_Categoria,Sito_istituzionale\n"
                   "00000000001,uniy,Università Y,L17,www.uniy.it\n", encoding="utf-8")
    prev = tmp_path / "link-defects-2026-12-01.csv"
    prev.write_text(",".join(tool.DEFECT_COLUMNS[:10]) + "\n"
                    "00000000006,A3,n3,2025-01-03,documenti_di_gara_link,http://www.icfoo.gov.it/bandi,"
                    "www.icfoo.gov.it,invalid_link_legacy_govit,invalid_link_legacy_govit,\n", encoding="utf-8")
    st = {"uniy.it": "nodata", "www.uniy.it": "ok", "www.icfoo.gov.it": "nxdomain", "icfoo.gov.it": "nxdomain"}
    monkeypatch.setattr(tool, "OFFICE_MAP", tmp_path / "missing.csv")
    monkeypatch.setattr(tool, "ROOT", tmp_path)
    monkeypatch.setattr(lg, "dns_many", lambda hosts, **k: {h: st.get(h, "ok") for h in hosts})
    out = tmp_path / "link-defects-2026-12-02.csv"
    assert tool.main(["pvl", "--ipa", str(ipa), "--link-cig", str(link_cig), "--previous", str(prev),
                      "--level1", str(tmp_path / "none.csv"), "--day", "2026-12-02", "--out", str(out)]) == 0
    rows = list(csv.DictReader(open(out, encoding="utf-8")))
    assert [(r["cig"], r["violation_type"], r["correct_host"], r["evidence"], r["method"]) for r in rows] == [
        ("A2", lg.LINK_TYPO, "www.uniy.it", "ipa_site+pvl_link", lg.METHOD),
        ("A3", lg.LINK_LEGACY, "", "dns_both_variants", lg.METHOD)]
    summ = __import__("json").loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert summ["method"] == lg.METHOD and summ["day"] == "2026-12-02"
    new = summ["previous"]["new_host_typo"]["documents_link"]
    assert (new["urls"], new["hosts"], new["cigs"], new["with_evidence"]) == (1, 1, 1, 1)
    assert summ["previous"]["transitions"] == {"->invalid_link_host_typo": 1}
    assert summ["host_typo_documents_link"]["outside_govit"] == {"urls": 1, "hosts": 1, "cigs": 1}
    assert (tmp_path / "link-hosts-2026-12-02.csv").exists()
    # l'elenco precedente non si riscrive
    assert tool.main(["pvl", "--link-cig", str(link_cig), "--previous", str(prev), "--out", str(prev)]) == 2


def test_malformed_type_mapping_is_pending():
    assert lg.LINK_MALFORMED not in lg.LINK_DEFECTS and lg.PENDING_TYPES[lg.LINK_MALFORMED] == "D4"
    assert lg.link_violation_type(lg.LINK_TYPO, "invalid_url") == lg.LINK_TYPO   # il tipo dell'host prevale
    assert lg.link_violation_type("", "invalid_url") == lg.LINK_MALFORMED
    assert lg.link_violation_type("", "", not_normalisable=True) == lg.LINK_MALFORMED
    assert lg.link_violation_type("", "dns_error") == ""
    assert lg.LINK_TYPE_ORDER[-1] == lg.LINK_MALFORMED


def test_method_constant_is_the_registered_version():
    from visibilita_pa.core import versions
    assert versions.current("legacy-govit") == lg.METHOD
    assert re.fullmatch(r"[a-z0-9_]+", lg.LINK_MALFORMED)
    for k in tool.HOST_COLUMNS + [lg.EVIDENCE_IPA, lg.EVIDENCE_PVL, lg.EVIDENCE_TYPO_LIST, *lg.DNS_DEAD,
                                  *lg.DNS_UNKNOWN]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k


def test_public_resolver_must_confirm_dead_answers():
    links = {}
    pairs = [("00000000001", "uniy.it"), ("00000000001", "www.uniy.it"), ("00000000006", "www.icfoo.gov.it")]
    pvl, ipa_h = tool.entity_hosts(pairs, {}, links)
    st = {"uniy.it": "nodata", "www.uniy.it": "ok", "www.icfoo.gov.it": "nxdomain", "icfoo.gov.it": "nxdomain"}
    prov = tool.classify_pairs(pairs, links, pvl, ipa_h, {}, st)
    assert tool.public_targets(prov) == {"uniy.it", "www.icfoo.gov.it", "icfoo.gov.it"}
    ok = tool.classify_pairs(pairs, links, pvl, ipa_h, {}, st, {"uniy.it": "nodata", "www.icfoo.gov.it": "nxdomain",
                                                                "icfoo.gov.it": "nxdomain"})
    assert ok[("00000000001", "uniy.it")]["host_dns_public"] == "nodata" and len(ok) == 2
    # il resolver pubblico risolve (o non risponde): nessun tipo
    no = tool.classify_pairs(pairs, links, pvl, ipa_h, {}, st, {"uniy.it": "ok", "www.icfoo.gov.it": "nxdomain",
                                                                "icfoo.gov.it": "temporary"})
    assert no == {}
    assert lg.confirm_dead({"a.it": "nxdomain", "b.it": "ok"}, {"a.it": "ok", "b.it": "nxdomain"}) == \
        {"a.it": lg.DNS_DISAGREE, "b.it": "ok"}


class _Ans:
    def __init__(self, rrset):
        self.rrset = rrset


class _FakeResolver:
    def __init__(self, answers):
        self.answers = answers

    def resolve(self, host, rdtype, raise_on_no_answer=True):
        a = self.answers.get((host, rdtype))
        if isinstance(a, Exception):
            raise a
        return _Ans(a)


def test_dns_status_public_codes():
    import dns.exception
    import dns.resolver
    r = _FakeResolver({("a.it", "A"): ["1.2.3.4"], ("b.it", "A"): dns.resolver.NXDOMAIN(),
                       ("d.it", "A"): dns.exception.Timeout(), ("e.it", "A"): dns.resolver.NoNameservers()})
    assert lg.dns_status_public("a.it", resolver=r) == lg.DNS_OK
    assert lg.dns_status_public("b.it", resolver=r) == lg.DNS_NXDOMAIN
    assert lg.dns_status_public("c.it", resolver=r) == lg.DNS_NODATA          # nessun A né AAAA
    assert lg.dns_status_public("d.it", resolver=r) == lg.DNS_TEMPORARY
    assert lg.dns_status_public("e.it", resolver=r) == lg.DNS_SERVFAIL
    assert lg.dns_status_public("c.it", resolver=_FakeResolver({("c.it", "AAAA"): ["::1"]})) == lg.DNS_OK
