"""PVL home check (decision of Fabio 1/12/2026, review R1.4): «confirmed» only after the counter-check from home."""
import ast
from collections import Counter
from pathlib import Path

from visibilita_pa.products.pvl import home_check as hc

ROOT = Path(__file__).resolve().parents[1]


def test_eligible_outcomes_match_the_countercheck():
    tree = ast.parse((ROOT / "tools" / "residential" / "countercheck.py").read_text(encoding="utf-8"))
    pvl = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
               and any(getattr(t, "id", "") == "PVL_OUTCOMES" for t in n.targets))
    assert set(ast.literal_eval(pvl)) == hc.RESIDENTIAL_ELIGIBLE


def test_final_state():
    f = hc.final_state
    # network KO on 3 days, not tried from home: candidate, never confirmed
    assert f("timeout", "C3", "confirmed", "h", None, None) == "ko_confirmed_residential_pending"
    # the URL itself KO from home
    assert f("timeout", "C3", "confirmed", "h", "blocked_everywhere", Counter(blocked_everywhere=1)) == "ko_confirmed"
    # the host sample all KO from home
    assert f("dns_error", "C3", "confirmed", "h", None, Counter(blocked_everywhere=2)) == "ko_confirmed"
    # one URL of the host passed from home: the others are queued, still candidates
    assert f("timeout", "C3", "confirmed", "h", None,
             Counter(blocked_everywhere=1, datacenter_blocked=1)) == "ko_confirmed_residential_pending"
    assert f("timeout", "C3", "confirmed", "h", "datacenter_blocked", None) == "datacenter_blocked"
    assert f("timeout", "C3", "confirmed", "h", "recovered", None) == "ok"
    # TLS: outside the counter-check by method (same certificate from every IP); incomplete chain is reachable
    assert f("tls_invalid", "C3", "confirmed", "h", None, None) == "ko_confirmed"
    assert f("tls_invalid", "C3", "confirmed", "h", None, None, "True", {"h"}) == "ok_tls_incomplete_chain"
    # one day only: not a violation
    assert f("timeout", "C3", "pending", "h", None, None) == "ko_pending"


def test_http_outcomes_confirmed_only_from_home():
    # D15, proposta A (Fabio 2/12): nessuna eccezione per gli esiti HTTP «indipendenti dall'origine»
    f = hc.final_state
    for o, ch in (("http_not_found", "C3"), ("http_4xx", "C3"), ("login_required", "C2"), ("soft_404", "C3"),
                  ("redirect_loop", "C3")):
        assert f(o, ch, "", "h", None, None) == "ko_confirmed_residential_pending", o
        assert f(o, ch, "not_reproduced", "h", None, None) == "ko_confirmed_residential_pending", o
        assert f(o, ch, "", "h", "blocked_everywhere", None) == "ko_confirmed", o
        assert f(o, ch, "", "h", "datacenter_blocked", None) == "datacenter_blocked", o
        assert f(o, ch, "", "h", "recovered", None) == "ok", o
    # il campione dell'host nella lista pvl-level1-http vale per l'host; quello delle fonti interne no
    assert f("http_not_found", "C3", "", "h", None, None, http_host_verdicts=Counter(blocked_everywhere=2)) == \
        "ko_confirmed"
    assert f("http_not_found", "C3", "", "h", None, Counter(blocked_everywhere=2)) == "ko_confirmed_residential_pending"
    assert f("http_not_found", "C3", "", "h", None, None,
             http_host_verdicts=Counter(blocked_everywhere=1, datacenter_blocked=1)) == "ko_confirmed_residential_pending"


def test_access_answers_need_the_url_itself_from_home():
    f = hc.final_state
    assert f("waf_blocked", "C3", "", "h", None, None) == "ko_pending"            # mai provato: non una violazione
    assert f("waf_blocked", "C3", "", "h", None, Counter(blocked_everywhere=2)) == "ko_pending"  # niente inferenza
    assert f("waf_blocked", "C3", "", "h", "blocked_everywhere", None) == "ko_confirmed"
    assert f("http_4xx", "C3", "", "h", None, None, status="403") == "ko_pending"   # 401/403/429: accesso
    assert f("http_4xx", "C3", "", "h", None, None, status="410") == "ko_confirmed_residential_pending"


def test_http_list_verdicts_are_a_separate_sample_group(tmp_path):
    import sqlite3
    db = tmp_path / "r.sqlite"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE results(source TEXT, item_id TEXT, host TEXT, verdict TEXT, ts TEXT, method_version TEXT)")
    c.executemany("INSERT INTO results VALUES (?,?,?,?,?,?)",
                  [("pvl-level1", "a", "x.it", "blocked_everywhere", "t", "m"),
                   ("pvl-level1-http-2026-12", "b", "x.it", "datacenter_blocked", "t", "m"),
                   ("cross-pvl", "c", "x.it", "recovered", "t", "m")])
    c.commit()
    c.close()
    by_url, by_host, _ = hc.load_residential(db)
    assert by_url == {"a": "blocked_everywhere", "b": "datacenter_blocked"}
    assert by_host["x.it"] == Counter(blocked_everywhere=1)
    assert by_host[(hc.GROUP_HTTP, "x.it")] == Counter(datacenter_blocked=1)
