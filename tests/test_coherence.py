"""Controllo di coerenza dei numeri (tools/check_coherence.py, W1-14, gap PUBLIC-23) su un albero sintetico:
run.json, cubo, manifest, FINALIZATION, hub e pagine scritti qui, coerenti fra loro; poi una discrepanza per volta.
Le esclusioni dichiarate (RUP, stato delle notifiche, rendiconto ANAC: nessuna comunicazione per decisione di Fabio)
non risultano mai come mancanti. Un'affermazione la cui dicitura cambia non sparisce in silenzio: è «nuova»
(invariance-0.2, correzione della verifica di W1-14)."""
import hashlib
import json
import os
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_coherence as cc  # noqa: E402

from visibilita_pa.core import versions  # noqa: E402
from visibilita_pa.products.pvl import exemptions as ex  # noqa: E402


def _w(p: Path, text: str) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def _j(p: Path, obj) -> Path:
    return _w(p, json.dumps(obj, ensure_ascii=False))


# versioni dichiarate dagli ingressi del run sintetico (fonti di run.json): il method_version del run le usa, non le
# correnti (versions.run_method_version)
INPUTS = ["at-map-0.2", "pvl-0.1", "pvl-L1-0.2", "residential-countercheck-0.1"]
# dicitura attuale di tools/build_hub.py (e03908b, 1/12)
HUB_COUNTERCHECK = "URL provati dalla connessione residenziale"


def _entity(cf, status, **pvl):
    return {"entity_id": cf, "at": {"status": status}, "pvl": {"cigs": 100, **pvl}}


def _tree(root: Path) -> Path:
    ents = [_entity("1", "at_compliant", c1bis_missing=10, c1_missing=2, unreachable=3, tls_incomplete_chain=4),
            _entity("2", "at_not_indexable", c1bis_missing=5, unreachable_candidate=7, link_host_typo=1),
            _entity("3", "at_not_measured", c1_missing=1, link_internal_host=2, link_legacy_govit=1)]
    viol = {"AT robots": ("at_not_indexable", "at", 1), "AT WAF": ("at_browser_only", "at", 0),
            "C1-bis": ("c1bis_missing", "pvl", 15), "C1": ("c1_missing", "pvl", 3), "C2/C3": ("unreachable", "pvl", 3),
            "cand": ("unreachable_candidate", "pvl", 7), "int": ("link_internal_host", "pvl", 2),
            "typo": ("link_host_typo", "pvl", 1), "govit": ("link_legacy_govit", "pvl", 1),
            "C5": ("generic", "pvl", None)}
    run = {"run_id": "t", "rup": False, "months": ["2026-11", "2026-12"],
           "method_version": versions.run_method_version(INPUTS)[0], "entities": ents,
           "violations": {k: {"code": c, "product": p, "count": n} for k, (c, p, n) in viol.items()},
           "notes": ["Perimetro: i 15 CIG C1-bis e i 3 CIG C1 qui contati sono del perimetro. La pagina pubblica conta "
                     "tutto il mirror ANAC (20 C1-bis e 5 C1): la differenza di 7 CIG è fuori dal perimetro.",
                     "Link PVL scritti male (violazioni con tipo proprio): 1 CIG con un refuso dell'host, 1 verso un "
                     "dominio .gov.it scaduto, 2 verso un host interno o di collaudo.",
                     "Catena TLS incompleta: 6 URL del campione PVL livello 1 (4 CIG) stanno su host…"],
           "sources": [{"name": "Mappa AT (sezioni dai link PVL)", "method": "at-map-0.2"},
                       {"name": "PVL livello 0 (avvisi e link nel mirror ANAC)", "method": "pvl-0.1"},
                       {"name": "PVL livello 1 (raggiungibilità dei link)", "method": "pvl-L1-0.2"},
                       {"name": "Controprova residenziale", "method": "residential-countercheck-0.1",
                        "detail": "IN CORSO: 9 verdetti; 1 URL KO ancora in coda"}]}
    _j(root / "build/real/run.json", run)
    _j(root / "lavoro/pvl-level0/summary.json", {"method_version": "pvl-0.1", "totals": {
        "cigs": 1000, "C1bis_no_pvl_notice": 20, "C1_no_link": 5, "not_decidable_too_recent": 30}})
    _j(root / "lavoro/pvl-level1/2026-11-pvl/summary.json", {"method_version": "pvl-L1-0.2", "urls": 500,
                                                             "confirmation": {"confirmed": 40}})
    fams = sorted(ex.FAMILIES)
    rows = [{"outcome": "C1bis_no_pvl_notice", "family": fams[0], "status": "exempt_interpretation", "cigs": 2},
            {"outcome": "C1bis_no_pvl_notice", "family": fams[1], "status": "candidate_non_compliance", "cigs": 18},
            {"outcome": "C1_no_link", "family": fams[2], "status": "candidate_non_compliance", "cigs": 5}]
    rows += [{"outcome": "C1_no_link", "family": f, "status": "not_decidable", "cigs": 0} for f in fams[3:]]
    _j(root / "build/exemptions-cube.json", {"rows": rows})
    _w(root / "build/exemptions.html", "<p>C1-bis · nessun avviso PVL (20 CIG)</p><p>repo dati, runs/run-a/</p>")
    files = {"a.csv": "x,y\n1,2\n"}
    for n, t in files.items():
        _w(root / f"data/runs/run-a/{n}", t)
    _j(root / "data/runs/run-a/manifest.json", {
        "run_id": "run-a", "published": "2026-12-01T00:00:00Z", "method_version": "pvl-0.1",
        "code": {"repo": "mxmap-it/transparency-monitor"},
        "files": {n: {"sha256": hashlib.sha256(t.encode()).hexdigest(), "bytes": len(t.encode())}
                  for n, t in files.items()}})
    _w(root / "data/LATEST", "run-a\n")
    _w(root / "docs/FINALIZATION-2026-11.md",
       "> - I 40 URL del livello 1 sono «KO su 3 giorni dal server». Dopo la controprova:\n"
       ">     4 URL confermati, 3 candidati, 2 bloccati solo ai datacenter, 1 di nuovo raggiungibili,\n"
       ">     6 con catena TLS incompleta, 24 non attribuiti.\n"
       "> - Nel Monitor i CIG C2/C3 sono 3 confermati e 7 candidati.\n"
       "| `pvl-level0-2026-11` | CIG | 1.000 CIG; C1-bis 20; C1 5; 30 troppo recenti | pronto |\n"
       "| `pvl-exemptions-2026-11` | esenzioni | 2 esenti; 23 non conformità candidate | pronto |\n"
       "| `pvl-level1-2026-11` | L1 | 500 URL; 40 KO su 3 giorni dal server | pronto |\n"
       "| `residential-countercheck-2026-11` | per ogni URL: esito dal server, esito da casa, verdetto | 50 URL | "
       "in corso | fase 1 |\n"
       "| `at-map-2026-11` | sezioni AT | 2 enti con sezione; 1 aggiunte dal cross-pvl | pronto |\n"
       "| `indicepa-expand-extension-2026-11` | enti | 7 enti; 3 in controllo pubblico | pubblicato |\n")
    _w(root / "METODO.md", "# Metodo — versione 1.3.0\n\n## Registro delle revisioni\n| versione | data | cambiamento |\n"
                           "|---|---|---|\n| 1.3.0 | 2026-11-05 | x |\n| dashboard R1.4 | 2026-12-01 | approvata da Fabio |\n")
    _w(root / "build/index.html",
       f"<div class='card'><b>Controprova</b><div>9 {HUB_COUNTERCHECK} su 50 candidati (campione)</div></div>"
       "<div class='card'><b>PVL livello 1 — run 2026-11-pvl</b><span class='st done'>concluso</span>"
       "<div>500 misure; KO su 3 giorni dal server 40 (x)</div></div>"
       "<div class='card'><b>cross-pvl — run cross-pvl-2026-11</b><span class='st done'>concluso</span></div>"
       "<h2>Gate aperti ⛔ (decisioni di Fabio)</h2><ul class='plain'><li><b>R2.5</b> giurista ⛔</li></ul>")
    _w(root / "lavoro/at-map/cross-pvl-2026-11.finished", "")
    _w(root / "build/site/index.html", "<p>DATI FINTI</p><a href='enti/1.html'>x</a>")
    _j(root / "build/dummy/run.json", {"method_version": versions.monitor_method_version()})
    _w(root / "build/public/index.html", "<link rel='icon' href='data:,'><a href='site/index.html'>Monitor</a>")
    os.symlink(root / "build/site", root / "build/public/site")
    _w(root / "build/public/monitoraggio-2026-11-07.html", "<div class='box'>Sintesi superata dal Monitor</div>")
    sr = root / "build/site-real"
    _w(sr / "index.html", "<p>3 enti nel perimetro</p><p>2 enti con sezione AT misurata</p>"
                          "<p>1 enti con sezione AT non in regola</p><p>300 CIG dal 2024</p>"
                          "<p>32 CIG con violazione PVL, tutti i livelli</p>")
    for f in ("piattaforme.html", "cambiamenti.html", "articoli.html", "metodo.html", "mappa-at.html"):
        _w(sr / f, "<p>x</p>")
    _w(sr / "violazioni.html", "<p>scarica l'elenco completo: enti-at_not_indexable.csv</p>")
    _w(sr / "enti/1.html", "<p>ente</p>")
    future = (root / "build/real/run.json").stat().st_mtime + 10
    os.utime(sr / "index.html", (future, future))
    return root


@pytest.fixture
def ctx(tmp_path):
    c = cc.Ctx(_tree(tmp_path))
    c.countercheck_items_total = lambda: 50
    c.countercheck_rows = lambda: 9
    c.level1_states_confirmed = lambda: Counter({"ko_confirmed": 4, "ko_confirmed_residential_pending": 3,
                                                 "datacenter_blocked": 2, "ok": 1, "ok_tls_incomplete_chain": 6,
                                                 "unknown": 20, "ko_pending": 4})
    c.at_map_counts = lambda: None
    return c


def _by_id(findings):
    return {f.id: f for f in findings}


NON_VERSION = [fn for fn in cc.CHECKS if fn is not cc.check_versions]


def test_coherent_tree_has_no_discrepancy(ctx):
    fs = [f for fn in NON_VERSION for f in fn(ctx)]
    bad = [(f.id, f.expected, f.found) for f in fs if f.status in ("new", "known")]
    assert not bad
    ids = _by_id(fs)
    assert ids["run.violation_sum.c1bis_missing"].status == "ok"
    assert ids["finalization.level1_states"].status == "resolved"  # in KNOWN (fotografia): qui coerente
    assert ids["hub.countercheck_denominator"].status == "resolved"  # voce di KNOWN coerente: va tolta
    assert ids["run.method_version"].status == "resolved"
    assert ids["manifest.run-a.files"].status == "ok"
    assert not [f for f in fs if f.found == cc.MISSING]


@pytest.mark.parametrize("mutate,fid,status", [
    (lambda r: _w(r / "build/index.html", (r / "build/index.html").read_text().replace("su 50 candidati",
                                                                                        "su 38.297 candidati")),
     "hub.countercheck_denominator", "known"),
    (lambda r: _w(r / "build/site-real/index.html", "<p>33 CIG con violazione PVL</p>"),
     "monitor.index.pvl_violations", "new"),
    (lambda r: _w(r / "data/runs/run-a/a.csv", "riscritto\n"), "manifest.run-a.files", "new"),
    (lambda r: _w(r / "docs/FINALIZATION-2026-11.md", (r / "docs/FINALIZATION-2026-11.md").read_text()
                  .replace("3 confermati e 7 candidati", "3 confermati e 8 candidati")),
     "finalization.c2c3_cigs", "new"),
    (lambda r: _w(r / "data/LATEST", "run-b\n"), "manifest.latest", "new"),
    (lambda r: _w(r / "build/exemptions.html", "<p>C1-bis · nessun avviso PVL (21 CIG)</p>"),
     "exemptions_page.c1bis", "new"),
    (lambda r: _w(r / "build/public/monitoraggio-2026-11-07.html", "<p>sintesi</p>"),
     "public.summary_2026_11_07_superseded", "known"),
    # dicitura cambiata: l'affermazione non si trova più → nuova, anche se la voce è in KNOWN
    (lambda r: _w(r / "build/index.html", (r / "build/index.html").read_text().replace(HUB_COUNTERCHECK,
                                                                                        "URL controllati altrove")),
     "hub.countercheck_denominator", "new"),
    (lambda r: _w(r / "build/index.html", (r / "build/index.html").read_text().replace(HUB_COUNTERCHECK,
                                                                                        "URL controllati altrove")),
     "hub.countercheck_tested", "new"),
    (lambda r: _w(r / "docs/FINALIZATION-2026-11.md", (r / "docs/FINALIZATION-2026-11.md").read_text()
                  .replace("i CIG C2/C3 sono", "i CIG C2 e C3 risultano")),
     "finalization.c2c3_cigs", "new"),
    (lambda r: _w(r / "build/site-real/index.html", "<p>3 enti in tutto</p>"), "monitor.index.perimeter_entities",
     "new"),
    (lambda r: _w(r / "build/exemptions.html", "<p>C1-bis · nessun avviso PVL (20 CIG)</p>"),
     "exemptions_page.run_published", "new"),
])
def test_discrepancy_is_reported(ctx, mutate, fid, status):
    mutate(ctx.root)
    ctx._c.clear()
    fs = _by_id(f for fn in NON_VERSION for f in fn(ctx))
    assert fs[fid].status == status, fs[fid]
    assert cc.exit_code(list(fs.values())) == (2 if status == "new" else 1)
    assert cc.exit_code(list(fs.values()), allow_known=True) == (2 if status == "new" else 0)


def test_run_internal_sums(ctx):
    run = json.loads((ctx.root / "build/real/run.json").read_text())
    run["violations"]["C2/C3"]["count"] = 4
    _j(ctx.root / "build/real/run.json", run)
    ctx._c.clear()
    fs = _by_id(cc.check_run(ctx))
    assert fs["run.violation_sum.unreachable"].status == "new"
    assert fs["run.violation_sum.unreachable"].found == "3"


def test_declared_exclusions_are_never_missing(tmp_path):
    """RUP, stato delle notifiche e rendiconto ANAC: esclusi per decisione, anche senza nessuna pagina."""
    for root in (_tree(tmp_path / "a"), tmp_path / "empty"):
        root.mkdir(exist_ok=True)
        fs = cc.check_promises(cc.Ctx(root))
        ex_ = {f.id: f for f in fs if f.id in cc.EXCLUSIONS}
        assert set(ex_) == {"promise.rup_page", "promise.notification_status", "promise.anac_report"}
        assert all(f.status == "excluded" and "mancante" not in f.found for f in ex_.values())
        assert not [f for f in fs if f.status in ("new", "known") and
                    re.search(r"rup|notific|rendiconto|anac", f.id + f.claim, re.I)]


def test_missing_inputs_are_skipped_not_failed(tmp_path):
    fs = cc.run_checks(cc.Ctx(tmp_path, fast=True))
    assert {f.status for f in fs} <= {"skipped", "excluded", "ok", "known", "resolved"}
    assert not [f for f in fs if f.status == "new"]
    assert cc.exit_code(fs, allow_known=True) == 0


def test_cli_json(tmp_path, capsys, monkeypatch):
    root = _tree(tmp_path)
    monkeypatch.setattr(cc.Ctx, "countercheck_items_total", lambda self: 50)
    monkeypatch.setattr(cc.Ctx, "countercheck_rows", lambda self: 9)
    rc = cc.main(["--root", str(root), "--json", "--fast", "--allow-known"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0 and {"id", "area", "status", "expected", "found", "owner"} <= set(out[0])
    assert cc.main(["--root", str(root), "--fast", "--allow-known"]) == 0
    assert "Controllo di coerenza" in capsys.readouterr().out


@pytest.mark.parametrize("s,n", [("1.234.567", 1234567), ("55.500", 55500), ("7", 7), (12, 12), ("x", None),
                                 (None, None)])
def test_number_parsing(s, n):
    assert cc.num(s) == n


def test_identifiers_in_english():
    for k in [*cc.KNOWN, *cc.EXCLUSIONS]:
        assert re.fullmatch(r"[a-z0-9_]+(\.[A-Za-z0-9_-]+)+", k), k
    for f in cc.CHECKS:
        assert re.fullmatch(r"check_[a-z_]+", f.__name__)


def test_known_entry_not_emitted_is_reported(ctx, monkeypatch):
    """Una voce di KNOWN che nessun controllo emette più (dicitura o controllo cambiati) è segnalata, non persa."""
    monkeypatch.setitem(cc.KNOWN, "hub.vanished_claim", ("W9-9", "affermazione che il controllo non cerca più"))
    fs = _by_id(cc.run_checks(ctx))
    assert fs["hub.vanished_claim"].status == "resolved" and "non vista" in fs["hub.vanished_claim"].claim
    assert fs["hub.vanished_claim"].owner == "W9-9"


def test_absent_area_skips_its_known_entries(tmp_path):
    """Senza l'ingresso principale (es. l'hub nella CI) le voci di KNOWN dell'area sono saltate, non «risolte»."""
    fs = cc.run_checks(cc.Ctx(tmp_path, fast=True))
    ids = _by_id(fs)
    assert {f for f in cc.KNOWN} <= set(ids)
    assert all(ids[f].status == "skipped" for f in cc.KNOWN), [(f, ids[f].status) for f in cc.KNOWN
                                                                if ids[f].status != "skipped"]


def test_run_method_version_uses_input_versions(ctx):
    """Un run con ingressi di novembre dichiara le loro versioni, non le correnti del registro (correzione del critico
    §5 C): etichettarlo con monitor_method_version() è una discrepanza."""
    run = json.loads((ctx.root / "build/real/run.json").read_text())
    run["method_version"] = versions.monitor_method_version()
    _j(ctx.root / "build/real/run.json", run)
    ctx._c.clear()
    f = _by_id(cc.check_run(ctx))["run.method_version"]
    assert f.status == "known" and "pvl-L1-0.2" in f.expected
    if versions.current("pvl-L1") != "pvl-L1-0.2":
        assert f"-{versions.current('pvl-L1')}" in f.note and "+pvl-L1-0.2" in f.note


def _sqlite(path: Path, rows: int) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE results(x)")
    c.executemany("INSERT INTO results VALUES (?)", [(i,) for i in range(rows)])
    c.commit()
    c.close()
    return path


def test_databases_are_read_only_and_by_their_owner(tmp_path, monkeypatch):
    root = _tree(tmp_path)
    db = _sqlite(root / "lavoro/residential/countercheck-2026-11.sqlite", 9)
    c = cc.Ctx(root)
    assert c.countercheck_rows() == 9 and not c.foreign_db
    # un altro utente: la lettura si salta e il rapporto lo dice
    monkeypatch.setattr(cc.os, "geteuid", lambda: db.stat().st_uid + 1)
    c = cc.Ctx(root, fast=True)
    assert c.countercheck_rows() is None
    assert list(c.foreign_db) == ["lavoro/residential/countercheck-2026-11.sqlite"]
    fs = _by_id(cc.run_checks(c))
    assert fs["env.db_owner"].status == "skipped" and "mxmap.it" in fs["env.db_owner"].note
    assert "DB dei lavori non letti" in cc.report(list(fs.values()))
    # moduli importati: ogni connect apre il file in sola lettura
    ro = cc.ReadOnlySqlite().connect(db)
    assert ro.execute("SELECT count(*) FROM results").fetchone()[0] == 9
    with pytest.raises(sqlite3.OperationalError):
        ro.execute("INSERT INTO results VALUES (1)")
    ro.close()
    assert cc.ReadOnlySqlite().Row is sqlite3.Row
