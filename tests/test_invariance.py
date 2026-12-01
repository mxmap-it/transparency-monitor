"""Invarianza sui dati reali di novembre 2026 (W1-14, gap OPS-13; METODO «Invarianza, coerenza e registro delle
versioni»).

Gli ingressi (`tests/fixture/invariance/*.inputs.json`, `real_data/`) sono campioni reali anonimizzati estratti da
`tools/invariance/build_fixtures.py extract`; gli esiti attesi (`*.expected.json`, `real_data/expected-run.json`) sono
quelli del codice al momento del congelamento. Se un test fallisce, un cambiamento ha spostato degli esiti:
- se è un cambio di metodo DICHIARATO (riga nel Registro delle revisioni di METODO.md, stessa regola di attesi.json),
  si rigenerano gli attesi nello stesso commit:
  `.venv/bin/python tools/invariance/build_fixtures.py freeze --reason "<versione>: <motivo>" --only <parte>`;
- altrimenti è un cambio silenzioso: va corretto il codice.
`build_fixtures.py check` elenca le differenze una per una."""
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixture" / "invariance"
spec = importlib.util.spec_from_file_location("build_fixtures", ROOT / "tools" / "invariance" / "build_fixtures.py")
bf = importlib.util.module_from_spec(spec)
sys.modules["build_fixtures"] = bf
spec.loader.exec_module(bf)

HINT = ("esiti cambiati rispetto alle fixture d'invarianza: se il cambio di metodo è dichiarato in METODO.md, "
        "rigenera con `tools/invariance/build_fixtures.py freeze --reason ... --only {part}`; altrimenti è un cambio "
        "silenzioso. Prime differenze:\n")


def _load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("part", [p for p in bf.PARTS if p != "real_data"])
def test_outcomes_unchanged(part):
    d = bf.diff(part)
    assert not d, HINT.format(part=part) + "\n".join(d[:20])


def test_make_real_data_mini_input_unchanged(tmp_path, monkeypatch):
    monkeypatch.setattr(bf, "_work_root", lambda: str(tmp_path))
    d = bf.diff("real_data")
    assert not d, HINT.format(part="real_data") + "\n".join(d[:20])


def test_sample_sizes_match_the_plan():
    # piano W1-14: 200 righe L1, 100 risorse at-map, 50 righe di controprova, i 180 del pilota dell'imbuto
    assert len(_load("pvl_level1.inputs.json")) == 200
    assert sum(len(e["resources"]) for e in _load("at_map.inputs.json")) >= 100
    assert len(_load("countercheck.inputs.json")) == 50
    assert len(_load("discovery_pilot.inputs.json")) == 180
    run = _load("real_data/expected-run.json")
    assert {e["entity_id"] for e in run["entities"]} >= set(bf.REAL_DATA_ENTITIES)


def test_samples_cover_the_outcomes():
    l1 = Counter(x["final"]["outcome"] for x in _load("pvl_level1.expected.json"))
    assert {"ok_reachable", "tls_invalid", "timeout", "dns_error", "waf_blocked", "captcha", "soft_404",
            "network_disagreement", "invalid_url"} <= set(l1)
    at = _load("at_map.expected.json")
    assert {r["section_status"][0] for e in at for r in e["resources"]} >= {
        "at_compliant", "at_not_indexable", "at_datacenter_blocked", "at_browser_only", "at_not_live"}
    assert {r["rule"] for e in at for r in e["resources"]} >= {"", "albo_pretorio", "error_page"}
    cc = _load("countercheck.inputs.json")
    assert {(x["source"], x["stored"]["verdict"]) for x in cc} >= {
        ("pvl-level1", "blocked_everywhere"), ("pvl-level1", "datacenter_blocked"), ("cross-pvl", "recovered")}
    pilot = Counter(x["outcome"] for x in _load("discovery_pilot.expected.json"))
    assert pilot["found_from_home"] == 154 and sum(pilot.values()) == 180  # pilota 0.2 (correzione del critico §5 C)


def test_recorded_outcomes_agree_with_today():
    """Gli esiti registrati al momento della misura coincidono con quelli del codice di oggi (nessuna deriva fra
    la misura di novembre e il codice): L1 per tentativo, esito dell'imbuto per ente."""
    from visibilita_pa.products.pvl import dedup
    for i, o in zip(_load("pvl_level1.inputs.json"), _load("pvl_level1.expected.json")):
        stored, today = [a["stored_outcome"] for a in i["attempts"]], [k["outcome"] for k in o["attempts"]]
        # cambio dichiarato pvl-L1-0.4 (METODO): un link scritto male è invalid_url qualunque esito avesse a novembre
        reclassified = dedup.malformed_kind(i["url"]) and set(today) == {"invalid_url"}
        assert stored == today or reclassified, i["url_id"]
    for i, o in zip(_load("discovery_pilot.inputs.json"), _load("discovery_pilot.expected.json")):
        assert i["stored"].get("outcome") == o["outcome"], i["entity_id"]
        assert bool(i["stored"].get("l5_pending")) == bool(o["l5_reason"]), i["entity_id"]


RX_IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
RX_EMAIL = re.compile(r"(.{0,16})\b[\w.+-]+@[\w-]+\.[\w.-]+")


def _texts():
    for p in sorted(FIX.rglob("*")):
        if p.is_file():
            yield p, p.read_text(encoding="utf-8")


def test_fixtures_are_anonymized():
    """Solo i campi letti dalle funzioni (liste bianche del builder): niente responsabili, recapiti, IP delle origini
    (server e casa), intestazioni, origin_id con nomi. Restano URL, host e certificati pubblicati dagli enti: un IP
    è ammesso solo dentro un link pubblicato (`http://<ip>…`), un indirizzo email solo dentro un URL o il soggetto
    di un certificato (es. il supporto di un WAF)."""
    forbidden = ("Nome_responsabile", "Cognome_responsabile", "Titolo_responsabile", "Mail1", "Telefono", "Fax",
                 "Indirizzo", "exit_ip", '"ip":', '"headers":', "probe_asn")
    texts = list(_texts())
    url_hosts = {ip for _, t in texts for u in re.findall(r"https?://[^\"\s,]*", t) for ip in RX_IP.findall(u)}
    for p, t in texts:
        for word in forbidden:
            assert word not in t, (p, word)
        assert not re.search(r'"origin_id":\s*"[^"]*/', t), p  # «residential/<nome>»: solo il tipo di origine
        for ip in set(RX_IP.findall(t)) - url_hosts:
            assert re.search(r"Chrome/" + re.escape(ip), t), (p, ip)  # «Chrome/154.0.0.0» dello User-Agent
        for m in RX_EMAIL.finditer(t):
            assert m.group(1).endswith(("=", "emailAddress = ")), (p, m.group(0))


def test_manifest_records_sources_and_history():
    m = _load("manifest.json")
    assert m["version"] == bf.VERSION and m["seed"] == bf.SEED
    assert set(m["parts"]) == set(bf.PARTS)
    assert m["history"] and all(h["reason"] for h in m["history"])


def test_article_rankings_keep_their_main_order():
    """canonical_ties riordina solo i pareggi (invariance-0.2): l'ordine principale delle classifiche resta quello di
    make_real_data (decrescente) e un cambio di ordinamento si vede."""
    for art in _load("real_data/expected-run.json")["articles"]:
        counts = [bf._counts(x) for x in art["data"]]
        assert counts == sorted(counts, reverse=True), art["slug"]
    ranking = {"articles": [{"data": [{"host": "b", "n": 1}, {"host": "a", "n": 1}, {"host": "c", "n": 2}]}]}
    assert [x["host"] for x in bf.canonical_ties(ranking)["articles"][0]["data"]] == ["a", "b", "c"]


def test_freeze_refuses_uncommitted_code(monkeypatch, capsys):
    """Gli attesi si congelano da un checkout pulito; con --allow-dirty i file non committati entrano nella storia."""
    import argparse
    monkeypatch.setattr(bf, "git_state", lambda: {"commit": "abc123", "dirty": ["visibilita_pa/x.py"]})
    computed = []
    monkeypatch.setattr(bf, "compute", lambda part: computed.append(part))
    assert bf.cmd_freeze(argparse.Namespace(only=None, reason="x", allow_dirty=False)) == 2
    assert bf.cmd_extract(argparse.Namespace(only=None, reason="x", allow_dirty=False)) == 2
    assert not computed and "visibilita_pa/x.py" in capsys.readouterr().err
    assert bf.dirty_guard(argparse.Namespace(allow_dirty=True)) == {"commit": "abc123", "dirty": ["visibilita_pa/x.py"]}
