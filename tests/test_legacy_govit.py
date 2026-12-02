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
                      "--level1", str(tmp_path / "none.csv"), "--countercheck", str(tmp_path / "none.sqlite"),
                      "--day", "2026-12-02", "--out", str(out)]) == 0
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
    assert rows[0]["alive_basis"] == "ipa_site" and rows[1]["alive_basis"] == ""   # www.uniy.it dichiarato in IPA
    for kind in ("link-hosts", "link-dns", "link-untyped"):
        assert (tmp_path / f"{kind}-2026-12-02.csv").exists()
    # l'elenco precedente non si riscrive, e nemmeno un elenco datato che esiste già (salvo --force)
    assert tool.main(["pvl", "--link-cig", str(link_cig), "--previous", str(prev), "--out", str(prev)]) == 2
    before = out.read_bytes()
    assert tool.main(["pvl", "--ipa", str(ipa), "--link-cig", str(link_cig), "--previous", str(prev),
                      "--day", "2026-12-02", "--out", str(out)]) == 2
    assert out.read_bytes() == before
    # il precedente di default è l'ultimo elenco prima di --out (per nome: giorno, poi -r2)
    r2 = tmp_path / "link-defects-2026-12-02-r2.csv"
    assert tool.latest_previous(r2) == out and tool.latest_previous(out) == prev
    assert tool.latest_previous(prev) is None


def test_malformed_type_mapping_is_pending():
    assert lg.LINK_MALFORMED not in lg.LINK_DEFECTS and lg.LINK_MALFORMED not in lg.PENDING_TYPES  # D4 decisa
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


def _typed(defect=lg.LINK_TYPO, fix="www.a.it", evidence="pvl_link", head="00000000001"):
    return {"defect": defect, "correct_host": fix, "entity_cf": head, "host_dns": "nodata",
            "host_dns_public": "nodata", "correct_host_dns": "ok", "evidence": evidence}


def test_alive_basis_is_the_plan_rule():
    """legacy-govit-0.4.1: l'host corretto è «vivo dell'ente» solo se dichiarato in IPA o con link ok (dal server nel
    livello 1, o da casa nella controprova); un host scritto che aveva link ok non è un refuso."""
    typed = {("00000000001", "a.it"): _typed(),                                   # nessuna base: scartato
             ("00000000001", "b.it"): _typed(fix="www.b.it"),                     # IPA
             ("00000000001", "c.it"): _typed(fix="www.c.it"),                     # ok dal server
             ("00000000001", "d.it"): _typed(fix="www.d.it"),                     # ok da casa
             ("00000000001", "e.it"): _typed(fix="www.e.it"),                     # l'host scritto funzionava
             ("00000000001", "trasparenza,x.gov.it"): _typed(fix="trasparenza.x.gov.it", evidence="typo_list"),
             ("00000000001", "f.int.x.it"): _typed(defect=lg.LINK_INTERNAL, fix="", evidence="internal_label")}
    ipa_h = {"00000000001": {"www.b.it"}}
    l1 = {"www.c.it": tool.Counter(ok_reachable=2), "e.it": tool.Counter(ok_reachable=1),
          "www.e.it": tool.Counter(ok_reachable=3), "www.a.it": tool.Counter(dns_error=1)}
    ok = tool.ok_counts_of(l1, {"www.d.it": 1, "www.a.it": 0})
    kept, dropped = tool.apply_alive_basis(typed, ipa_h, ok)
    assert {k[1]: t["alive_basis"] for k, t in kept.items()} == {
        "b.it": "ipa_site", "c.it": "server_ok", "d.it": "home_ok", "trasparenza,x.gov.it": "typo_list",
        "f.int.x.it": ""}
    assert {k[1]: t["reason"] for k, t in dropped.items()} == {"a.it": "no_alive_basis", "e.it": "was_reachable"}
    assert lg.alive_basis("www.b.it", {"www.b.it"}, {"www.b.it": {"server_ok": 1, "home_ok": 2}}) == \
        "ipa_site+server_ok+home_ok"
    for b in lg.ALIVE_BASES + (tool.UNTYPED_WAS_REACHABLE, tool.UNTYPED_NO_BASIS):
        assert re.fullmatch(r"[a-z0-9_]+", b), b


def test_home_ok_hosts_reads_the_countercheck(tmp_path):
    import sqlite3
    db = tmp_path / "cc.sqlite"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE results(source TEXT, item_id TEXT, url TEXT, host TEXT, home_accepted INTEGER)")
    c.executemany("INSERT INTO results VALUES (?, ?, ?, ?, ?)", [
        ("pvl-level1", "1", "https://www.A.it/x", "WWW.A.IT", 1), ("pvl-level1", "2", "https://www.a.it/y",
                                                                     "www.a.it", 0),
        ("pvl-level1", "3", "https://www.b.it/", "www.b.it", 0), ("pvl-level1", "4", "https://z.it/", "z.it", 1)])
    c.commit()
    c.close()
    assert tool.home_ok_hosts(db, {"www.a.it", "www.b.it"}) == {"www.a.it": 1}
    assert tool.home_ok_hosts(tmp_path / "none.sqlite", {"www.a.it"}) == {}


def test_compare_previous_blank_equals_missing_and_cig_counts_skip_blanks(tmp_path):
    prev = tmp_path / "p.csv"
    prev.write_text(",".join(tool.DEFECT_COLUMNS[:10]) + "\n"
                    "00000000001,,n,2025,documenti_di_gara_link,https://x.int.y.it/a,x.int.y.it,"
                    "invalid_link_internal_host,invalid_link_internal_host,\n", encoding="utf-8")
    base = dict(notice_id="n", published="2025", field="documenti_di_gara_link", correct_host="", entity_cf="",
                host_dns="", host_dns_public="", correct_host_dns="", evidence="", method=lg.METHOD, alive_basis="")
    rows = tool._blank([dict(base, cf="00000000001", cig=None, link="https://x.int.y.it/a", host="x.int.y.it",
                             defect=lg.LINK_INTERNAL, violation_type=lg.LINK_INTERNAL)])
    cmp = tool.compare_previous(rows, prev)
    assert cmp["transitions"] == {}
    assert tool._cigs(rows) == 0 and tool._cigs([{"cig": "A"}, {"cig": ""}, {"cig": "A"}]) == 1


def test_previous_dns_reads_both_formats(tmp_path):
    h = tmp_path / "link-hosts-x.csv"
    h.write_text("host,correct_host,host_dns,correct_host_dns\na.it,www.a.it,nodata,ok\n", encoding="utf-8")
    d = tmp_path / "link-dns-x.csv"
    d.write_text("host,dns_server,dns_public\nb.it,nxdomain,nxdomain\n", encoding="utf-8")
    assert tool.previous_dns(h) == {"a.it": "nodata", "www.a.it": "ok"}
    assert tool.previous_dns(d) == {"b.it": "nxdomain"}
    assert tool.previous_dns(tmp_path / "none.csv") == {}


def test_ipa_side_uses_definitive_answers(monkeypatch):
    """legacy-govit-0.4.1: il lato IPA usa il «non risolve» della 0.4; un errore non definitivo non è «scaduto»."""
    server = {"ic1.gov.it": "nxdomain", "www.ic1.gov.it": "nxdomain", "ic2.gov.it": "temporary",
              "www.ic2.gov.it": "nxdomain", "ic3.gov.it": "nxdomain", "www.ic3.gov.it": "nodata"}
    public = {"ic1.gov.it": "nxdomain", "www.ic1.gov.it": "nxdomain", "ic3.gov.it": "ok", "www.ic3.gov.it": "nodata"}
    asked = []

    def fake(hosts, status=None, **k):
        hosts = set(hosts)
        asked.append(hosts)
        return {h: (public if status is lg.dns_status_public else server)[h] for h in hosts}
    monkeypatch.setattr(lg, "dns_many", fake)
    st, pub = tool.ipa_dns({"ic1.gov.it", "ic2.gov.it", "ic3.gov.it"})
    alive = lg.alive_from_dns(st)
    assert lg.dead_domain_confirmed("ic1.gov.it", alive)
    assert not lg.dead_domain_confirmed("ic2.gov.it", alive) and lg.dead_domain("ic2.gov.it", alive)  # 0.1 sì, 0.4 no
    assert not lg.dead_domain_confirmed("ic3.gov.it", alive)          # il resolver pubblico risolve: disagree
    assert "ic2.gov.it" not in asked[1]                               # un errore non va al resolver pubblico
