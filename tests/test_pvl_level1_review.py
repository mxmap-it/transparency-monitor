"""Test senza rete della revisione del livello 1 PVL (pvl-L1-0.4, W1-3): riclassificazione offline, lista della
seconda misura, confronto e lista per la controprova da casa."""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.products.pvl import level1 as l1  # noqa: E402
from visibilita_pa.products.pvl import level1_review as rv  # noqa: E402
from visibilita_pa.products.pvl.dedup import url_id  # noqa: E402


def row(url, outcome, confirmation="", status="", host=None, detail=""):
    from urllib.parse import urlsplit
    try:
        h = urlsplit(url).hostname or ""
    except ValueError:
        h = ""
    return {"url_id": url_id(url), "url": url, "host": host if host is not None else h, "origin_id": "server",
            "outcome": outcome, "characteristic": l1.OUTCOMES.get(outcome, ""), "confirmation": confirmation,
            "status": status, "detail": detail, "ts": "2026-11-06T10:00:00Z"}


def write_run(work: Path, run: str, rows):
    (work / run).mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with (work / run / "level1.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


ROWS = [
    row("htps://www.aslto4.piemonte.it/", "tool_error", detail="curl rc=1: Protocol"),
    row("http://www.comune di x.it/", "tool_error", detail="curl rc=3"),
    row("https://acquisirete/", "dns_error", "confirmed (3 days)"),
    row("https://a.example.it/garehttps://a.example.it/gare", "http_not_found", status="404"),
    row("https://a.example.it/x/garehttps://a.example.it/y", "ok_reachable", status="200"),
    row("https://a.example.it/codice/STS 002", "tool_error", detail="curl rc=3: Malformed input"),
    row("https://b.example.it/nd", "network_disagreement", "confirmed (3 days)"),
    row("https://b.example.it/nd-home", "network_disagreement", "confirmed (3 days)"),
    row("https://tls.example.it/a", "tls_invalid", "confirmed (3 days)"),
    row("https://tls-bad.example.it/a", "tls_invalid", "confirmed (3 days)"),
    row("https://www.esercito.difesa.it/a", "timeout", "confirmed (3 days)"),
    row("https://www.esercito.difesa.it/b", "timeout", "confirmed (3 days)"),
    row("https://www.marina.difesa.it/a", "timeout", "confirmed (3 days)"),
    row("https://c.example.it/404", "http_not_found", status="404"),
    row("https://c.example.it/login", "login_required", status="401"),
    row("https://c.example.it/403", "http_4xx", status="403"),
    row("https://c.example.it/400", "http_4xx", status="400"),
    row("https://c.example.it/nr", "http_4xx", "not_reproduced (timeout -> http_4xx)", status="400"),
    row("https://c.example.it/ok", "ok_reachable", status="200"),
]


def test_reclass_rules():
    by_url = {r["url"]: rv.reclass_row(r) for r in ROWS}
    x = by_url["htps://www.aslto4.piemonte.it/"]
    assert (x["outcome"], x["characteristic"], x["malformed_kind"], x["violation_type"], x["rule"]) == (
        "invalid_url", "C2", "scheme_invalid", "invalid_link_malformed", "malformed")
    assert by_url["http://www.comune di x.it/"]["malformed_kind"] == "host_invalid_chars"
    assert by_url["https://acquisirete/"]["outcome"] == "invalid_url"                      # era dns_error
    assert by_url["https://a.example.it/garehttps://a.example.it/gare"]["rule"] == "concatenated_http_error"
    assert by_url["https://a.example.it/x/garehttps://a.example.it/y"] is None             # risponde: resta ok
    t = by_url["https://a.example.it/codice/STS 002"]
    assert (t["outcome"], t["remeasure"], t["fetch_url"]) == ("tool_error", "1", "https://a.example.it/codice/STS%20002")
    assert by_url["https://c.example.it/404"] is None and by_url["https://c.example.it/ok"] is None


def test_cmd_reclass_summary(tmp_path, monkeypatch):
    monkeypatch.setattr(l1, "WORK", tmp_path)
    write_run(tmp_path, "r", ROWS)
    assert rv.main(["reclass", "--run", "r"]) == 0
    s = json.loads((tmp_path / "r" / "level1-reclass.summary.json").read_text(encoding="utf-8"))
    assert s["invalid_url"] == {"before": 0, "after": 4, "added": 4}
    assert s["tool_error"] == {"before": 3, "after_before_remeasure": 1}
    assert s["by_rule"] == {"malformed": 3, "concatenated_http_error": 1, "tool_error_remeasure": 1}
    assert s["concatenated_kept_with_signal"] == {"ok_reachable": 1}
    assert sum(1 for _ in csv.DictReader((tmp_path / "r" / "level1-reclass.csv").open(encoding="utf-8"))) == 5
    assert s["input"]["rows"] == len(ROWS) and len(s["input"]["sha256"]) == 64


def test_select_reasons(tmp_path, monkeypatch):
    monkeypatch.setattr(l1, "WORK", tmp_path)
    write_run(tmp_path, "r", ROWS)
    verdicts = {url_id("https://b.example.it/nd-home"): "blocked_everywhere"}
    items = rv.select("r", verdicts, {"tls.example.it"}, difesa_n=2, seed="s")
    got = {it["url"]: it["reason"] for it in items}
    assert got["https://a.example.it/codice/STS 002"] == "tool_error_remeasure"
    assert got["https://b.example.it/nd"] == "ooni_disagreement" and "https://b.example.it/nd-home" not in got
    assert got["https://tls.example.it/a"] == "tls_host_now_ok" and "https://tls-bad.example.it/a" not in got
    assert sum(1 for r in got.values() if r == "difesa_sample") == 2
    assert {u for u, r in got.items() if r == "difesa_sample"} & {"https://www.marina.difesa.it/a"}  # a turno per host
    assert got["https://c.example.it/404"] == got["https://c.example.it/login"] == "http_second_pass"
    assert got["https://c.example.it/400"] == "http_second_pass" and "https://c.example.it/403" not in got
    assert got["https://c.example.it/nr"] == "http_not_reproduced"
    assert not {"htps://www.aslto4.piemonte.it/", "https://acquisirete/", "https://c.example.it/ok"} & set(got)
    assert [it["reason"] for it in items] == sorted((it["reason"] for it in items), key=rv.REASONS.index)
    assert items == rv.select("r", verdicts, {"tls.example.it"}, difesa_n=2, seed="s")  # ripetibile


def test_http_source_and_compare(tmp_path, monkeypatch):
    monkeypatch.setattr(l1, "WORK", tmp_path)
    rows = ROWS + [row("https://c.example.it/login200", "login_required", status="200")]
    write_run(tmp_path, "r", rows)
    items, kept, stats = rv.http_source("r")
    urls = {i["url"] for i in items}
    assert urls == {"https://c.example.it/404", "https://c.example.it/login", "https://c.example.it/400",
                    "https://c.example.it/nr"}
    assert [i["url"] for i in kept] == ["https://c.example.it/login200"]   # servito: fuori dalla fonte
    assert stats["malformed"] == 1 and {i["source"] for i in items} == {"pvl-level1-http"}
    # seconda misura: il 404 è tornato raggiungibile, il login no
    rv._write_csv(tmp_path / "s.input.csv", rv.INPUT_FIELDS, rv.select("r", {}, set(), 0, "s"))
    l1._load_input(l1.db("s"), str(tmp_path / "s.input.csv"))          # i motivi stanno nel DB del run
    second = [row("https://c.example.it/404", "ok_reachable", status="200"),
              row("https://c.example.it/login", "login_required", status="401")]
    write_run(tmp_path, "s", second)
    items, kept, stats = rv.http_source("r", "s")
    assert "https://c.example.it/404" not in {i["url"] for i in items} and stats["ok_on_second_pass"] == 1
    assert rv.main(["compare", "--run", "r", "--with", "s"]) == 0
    s = json.loads((tmp_path / "s" / "second-pass.summary.json").read_text(encoding="utf-8"))
    hp = s["by_reason"]["http_second_pass"]
    assert hp["urls"] == 4 and hp["measured"] == 2 and hp["same"] == 1 and hp["changed"] == 1
    assert s["transitions"] == {"http_not_found->ok_reachable": 1}
    out = tmp_path / "sources" / "pvl-level1-http-2026-12.csv"
    assert rv.main(["http-source", "--run", "r", "--with", "s", "--out", str(out)]) == 0
    meta = json.loads((out.with_name("pvl-level1-http-2026-12.meta.json")).read_text(encoding="utf-8"))
    assert meta["urls"] == 3 and meta["source"] == "pvl-level1-http-2026-12" and meta["served_kept_apart"]["urls"] == 1
    got = list(csv.DictReader(out.open(encoding="utf-8")))
    assert {r["source"] for r in got} == {"pvl-level1-http-2026-12"}                # il nome della fonte è il file
    assert got[0].keys() >= {"source", "item_id", "url", "host", "server_outcome"}  # colonne lette da countercheck
    assert (tmp_path / "r" / "pvl-level1-http-2026-12-served.csv").exists()
    assert [p.name for p in out.parent.glob("*.csv")] == [out.name]                # una sola fonte nella cartella


def test_network_source_lists_confirmed_network_outcomes_outside_sources(tmp_path, monkeypatch):
    monkeypatch.setattr(l1, "WORK", tmp_path)
    write_run(tmp_path, "r", ROWS)
    second = [row("https://www.esercito.difesa.it/a", "timeout", "confirmed (3 days)"),
              row("https://www.esercito.difesa.it/b", "timeout", ""),                       # non ancora 3 giorni
              row("https://b.example.it/nd", "network_disagreement", "confirmed (3 days)"),
              row("https://b.example.it/nd-home", "network_disagreement", "confirmed (3 days)"),
              row("https://tls.example.it/a", "tls_invalid", "confirmed (3 days)"),         # eccezione TLS
              row("https://c.example.it/404", "http_not_found", status="404")]
    write_run(tmp_path, "s", second)
    verdicts = {url_id("https://b.example.it/nd-home"): "blocked_everywhere"}
    items, stats = rv.network_source("r", "s", verdicts, "pvl-level1-network-s")
    assert [i["url"] for i in items] == ["https://b.example.it/nd", "https://www.esercito.difesa.it/a"]
    assert stats == {"listed": 2, "not_confirmed": 1, "home_verdict": 1}
    assert items[1]["first_confirmation"] == "confirmed (3 days)" and items[1]["server_outcome"] == "timeout"
    assert rv.main(["network-source", "--run", "r", "--with", "s", "--countercheck", str(tmp_path / "no.sqlite")]) == 0
    out = tmp_path / "s" / "pvl-level1-network-s.csv"                      # default: fuori da sources/
    assert len(list(csv.DictReader(out.open(encoding="utf-8")))) == 3
    assert json.loads(out.with_name("pvl-level1-network-s.meta.json").read_text(encoding="utf-8"))["urls"] == 3


def test_review_identifiers_in_english():
    import re
    src = Path(rv.__file__).read_text(encoding="utf-8")
    names = set(re.findall(r"^def (\w+)", src, re.M)) | set(re.findall(r"^([A-Z_]+) =", src, re.M))
    italian = {"esito", "giro", "riga", "righe", "motivo", "lista", "controprova", "conferma", "misura"}
    assert not {n for n in names if any(w in n.lower() for w in italian)}, names
