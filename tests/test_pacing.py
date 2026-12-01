"""Test senza rete di core/pacing.py (R0.2) e della regola «ricerca solo su pagina accettata» (R0.1)."""
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.core.pacing import Pacer  # noqa: E402

IPS = {"a.example": "192.0.2.10", "b.example": "192.0.2.10", "c.example": "192.0.2.99",
       "v6a.example": "2001:db8:0:1::1", "v6b.example": "2001:db8:0:1::2", "v6c.example": "2001:db8:0:2::1"}


def resolver(host):
    try:
        return IPS[host]
    except KeyError:
        raise OSError("NXDOMAIN") from None


def test_due_host_stesso_ip_sono_serializzati():
    p = Pacer(interval=0.25, resolver=resolver)
    tempi = []

    def uno(host):
        with p(host):
            tempi.append(time.monotonic())

    t = [threading.Thread(target=uno, args=(h,)) for h in ("a.example", "b.example")]
    for x in t:
        x.start()
    for x in t:
        x.join()
    assert len(tempi) == 2 and abs(tempi[1] - tempi[0]) >= 0.25


def test_ip_diversi_non_si_aspettano():
    p = Pacer(interval=0.5, resolver=resolver)
    t0 = time.monotonic()
    with p("a.example"):
        pass
    with p("c.example"):
        pass
    assert time.monotonic() - t0 < 0.4


def test_chiavi():
    p = Pacer(interval=0, resolver=resolver)
    assert p.key_for("a.example") == p.key_for("b.example") == "192.0.2.10"
    assert p.key_for("c.example") == "192.0.2.99"
    # IPv6: stesso /64 -> stessa chiave; /64 diverso -> chiave diversa
    assert p.key_for("v6a.example") == p.key_for("v6b.example")
    assert p.key_for("v6a.example") != p.key_for("v6c.example")
    # DNS che non risolve -> ripiego sul nome host
    assert p.key_for("inesistente.example") == "host:inesistente.example"


def test_backoff():
    p = Pacer(interval=0.05, resolver=resolver)
    with p("a.example"):
        pass
    p.backoff("b.example", 0.4)  # stesso IP di a.example
    t0 = time.monotonic()
    with p("a.example"):
        pass
    assert time.monotonic() - t0 >= 0.35


# --- R0.1: la ricerca interna conta solo se valutata su una pagina accettata ------------------------

def _riga(identita):
    from visibilita_pa.products.at import run as giro
    return giro.riga({"cf": "x", "m": {"identita": identita}, "k": {"esito": "accessibile"}})


def test_ricerca_ignorata_su_pagina_respinta():
    r = _riga({"playwright": {"status": 403, "ricerca": {"campi_visibili": ["#q"]}}})
    assert r["ricerca"] == ""


def test_ricerca_classificata_su_pagina_accettata():
    r = _riga({"playwright": {"status": 200, "ricerca": {"campi_visibili": ["#q"]}}})
    assert r["ricerca"] == "campo visibile"
    r = _riga({"playwright": {"status": 200, "ricerca": {"campi_visibili": [], "pulsanti": []}},
               "chrome-uc": {"status": 403, "ricerca": {"campi_visibili": ["#q"]}}})
    assert r["ricerca"] == "assente"  # il chrome-uc respinto non conta, conta il playwright accettato


# --- W1-0: ritmo condiviso fra processi (ops-pace-0.1) -------------------------------------------------------

import json  # noqa: E402
import os  # noqa: E402
import sqlite3  # noqa: E402
import subprocess  # noqa: E402

import pytest  # noqa: E402

from visibilita_pa.core import pacing  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _isolated_db(tmp_path, monkeypatch):
    """Ogni test usa un DB di pacing suo: mai lavoro/pacing/pacing.sqlite."""
    monkeypatch.setenv(pacing.ENV_DB, str(tmp_path / "pacing.sqlite"))
    monkeypatch.delenv(pacing.ENV_BUDGET, raising=False)


CHILD = r"""
import json, sys, time
sys.path.insert(0, sys.argv[1])
from visibilita_pa.core.pacing import Pacer
db, interval, n, t0, host = sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
p = Pacer(interval=interval, resolver=lambda h: "192.0.2.77", shared=db, job="child")
while time.time() < t0:
    time.sleep(0.005)
out = []
for _ in range(n):
    with p(host):
        s = time.time()
        time.sleep(0.05)  # la «richiesta»
        out.append((s, time.time()))
print(json.dumps({"shared": p.shared, "turns": out}))
"""


def _two_processes(tmp_path, interval, n_each):
    db = tmp_path / "shared.sqlite"
    t0 = time.time() + 1.5
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    procs = [subprocess.Popen([sys.executable, "-c", CHILD, str(ROOT), str(db), str(interval), str(n_each), str(t0),
                               host], stdout=subprocess.PIPE, text=True, env=env)
             for host in ("a.example", "b.example")]  # due nomi host, stesso IP finto
    res = [json.loads(p.communicate(timeout=60 + 3 * interval * n_each)[0]) for p in procs]
    assert all(r["shared"] for r in res)
    turns = sorted(t for r in res for t in r["turns"])
    gaps = [turns[i + 1][0] - turns[i][1] for i in range(len(turns) - 1)]
    return db, turns, gaps


def test_two_processes_same_ip_share_pace(tmp_path):
    interval = 0.3
    db, turns, gaps = _two_processes(tmp_path, interval, 5)
    assert len(turns) == 10
    assert min(gaps) >= interval  # nessuna sovrapposizione e ≥ interval fra fine e inizio, anche fra processi
    c = sqlite3.connect(db)
    assert c.execute("SELECT SUM(requests) FROM budget WHERE key = '192.0.2.77' AND job = 'child'").fetchone()[0] == 10
    assert c.execute("SELECT holder FROM pace WHERE key = '192.0.2.77'").fetchone()[0] is None


@pytest.mark.skipif(os.environ.get("VPA_SLOW_TESTS") != "1", reason="criterio di chiusura W1-0: circa 100 s, "
                    "si lancia con VPA_SLOW_TESTS=1")
def test_w1_0_closure_two_processes_20_requests_5s(tmp_path):
    db, turns, gaps = _two_processes(tmp_path, 5.0, 10)
    assert len(turns) == 20
    print(f"W1-0: 2 processi, {len(turns)} richieste, intervallo minimo misurato {min(gaps):.3f} s")
    assert min(gaps) >= 5.0


def test_instances_in_same_process_wait_for_each_other(tmp_path):
    db = tmp_path / "x.sqlite"
    p1 = Pacer(interval=0.25, resolver=resolver, shared=db)
    p2 = Pacer(interval=0.25, resolver=resolver, shared=db)
    times = []

    def one(p, host):
        with p(host):
            times.append((time.monotonic(), "in"))
            time.sleep(0.02)
            times.append((time.monotonic(), "out"))

    t = [threading.Thread(target=one, args=(p1, "a.example")), threading.Thread(target=one, args=(p2, "b.example"))]
    for x in t:
        x.start()
    for x in t:
        x.join()
    times.sort()
    assert [k for _, k in times] == ["in", "out", "in", "out"]
    assert times[2][0] - times[1][0] >= 0.24


def test_backoff_applies_to_other_processes(tmp_path):
    db = tmp_path / "x.sqlite"
    p1 = Pacer(interval=0.05, resolver=resolver, shared=db)
    p2 = Pacer(interval=0.05, resolver=resolver, shared=db)
    p1.backoff("a.example", 0.5)
    t0 = time.monotonic()
    with p2("b.example"):  # stesso IP, altra istanza
        pass
    assert time.monotonic() - t0 >= 0.45


def test_turn_of_dead_process_taken_over_at_once(tmp_path):
    db = tmp_path / "x.sqlite"
    p = Pacer(interval=0.05, resolver=resolver, shared=db)
    with p("c.example"):  # crea lo schema
        pass
    c = sqlite3.connect(db)
    c.execute("UPDATE pace SET holder = '999999999:morto', lease_until = ?, next_ts = 0", (time.time() + 60,))
    c.commit()
    t0 = time.monotonic()
    with p("c.example"):
        pass
    assert time.monotonic() - t0 < 1.0


def test_turn_of_live_process_waited_until_lease_end(tmp_path):
    db = tmp_path / "x.sqlite"
    p = Pacer(interval=0.05, resolver=resolver, shared=db)
    with p("c.example"):
        pass
    c = sqlite3.connect(db)
    c.execute("UPDATE pace SET holder = ?, lease_until = ?, next_ts = 0", (f"{os.getpid()}:altro", time.time() + 0.6))
    c.commit()
    t0 = time.monotonic()
    with p("c.example"):
        pass
    assert time.monotonic() - t0 >= 0.5


def test_memory_fallback_when_db_cannot_open(tmp_path, capsys):
    (tmp_path / "file").write_text("non una cartella")
    p = Pacer(interval=0.2, resolver=resolver, shared=tmp_path / "file" / "pacing.sqlite")
    t0 = time.monotonic()
    with p("a.example"):
        pass
    with p("b.example"):  # stesso IP: il ritmo in memoria resta
        pass
    assert time.monotonic() - t0 >= 0.2
    assert p.shared is False and p.shared_error
    assert "ritmo solo nel processo" in capsys.readouterr().err


def test_budget_per_key_and_day_recorded(tmp_path):
    db = tmp_path / "x.sqlite"
    p1 = Pacer(interval=0.01, resolver=resolver, shared=db, daily_budget=3, job="first")
    p2 = Pacer(interval=0.01, resolver=resolver, shared=db, daily_budget=3, job="second")
    for _ in range(3):
        with p1("a.example"):
            pass
    with pytest.raises(pacing.BudgetExhausted):
        with p1("a.example"):
            pass
    with pytest.raises(pacing.BudgetExhausted):  # il tetto è per chiave: vale per tutti i lavori
        with p2("b.example"):
            pass
    with p2("c.example"):  # altro IP, altro budget
        pass
    c = sqlite3.connect(db)
    rows = {(k, j): (n, r, cap) for k, j, n, r, cap in c.execute("SELECT key, job, requests, refused, cap FROM budget")}
    assert rows[("192.0.2.10", "first")] == (3, 1, 3)
    assert rows[("192.0.2.10", "second")] == (0, 1, 3)
    assert rows[("192.0.2.99", "second")] == (1, 0, 3)
    assert c.execute("SELECT COUNT(*) FROM pace WHERE holder IS NOT NULL").fetchone()[0] == 0
    st = pacing.status(db)
    assert st["requests_by_job"] == {"first": 3, "second": 1}


def test_budget_without_cap_only_counts(tmp_path, monkeypatch):
    db = tmp_path / "x.sqlite"
    p = Pacer(interval=0.01, resolver=resolver, shared=db, job="counter")
    for _ in range(5):
        with p("a.example"):
            pass
    assert sqlite3.connect(db).execute("SELECT requests, cap FROM budget").fetchall() == [(5, None)]
    monkeypatch.setenv(pacing.ENV_BUDGET, "2")
    pm = Pacer(interval=0.01, resolver=resolver, shared=False)  # tetto dalla variabile, anche in memoria
    for _ in range(2):
        with pm("c.example"):
            pass
    with pytest.raises(pacing.BudgetExhausted):
        with pm("c.example"):
            pass


def test_default_shared_db_and_off(tmp_path, monkeypatch):
    assert Pacer(interval=1, resolver=resolver).db_path == tmp_path / "pacing.sqlite"
    assert Pacer(interval=0, resolver=resolver).db_path is None  # niente da distanziare
    assert Pacer(interval=1, resolver=resolver, shared=False).db_path is None
    monkeypatch.setenv(pacing.ENV_DB, "off")
    assert Pacer(interval=1, resolver=resolver).db_path is None
    monkeypatch.delenv(pacing.ENV_DB)
    assert pacing.default_db_path() is None  # dentro pytest il DB vero non si tocca
    monkeypatch.delenv("PYTEST_CURRENT_TEST")
    assert pacing.default_db_path() == ROOT / "lavoro" / "pacing" / "pacing.sqlite"


def test_fallback_recorded_when_db_returns(tmp_path, monkeypatch):
    """ops-pace-0.2: un ripiego in memoria si registra nella tabella `fallback` quando il DB torna; `status` lo mostra
    con i file del DB (proprietario e modo)."""
    db = tmp_path / "x.sqlite"
    p = Pacer(interval=0.01, resolver=resolver, shared=db, job="fallback-test")
    with p("c.example"):  # crea il DB
        pass
    real_conn = pacing._conn

    def broken(path):
        raise sqlite3.OperationalError("disk I/O error")
    monkeypatch.setattr(pacing, "_conn", broken)
    for _ in range(2):
        with p("a.example"):
            pass
    assert not p.shared and p._fallback["turns"] == 2
    monkeypatch.setattr(pacing, "_conn", real_conn)
    p._shared_off_until = 0.0  # i 10 minuti sono passati
    with p("a.example"):
        pass
    assert p._fallback is None
    st = pacing.status(db)
    assert [(f["job"], f["turns"], f["error"]) for f in st["fallbacks"]] == [
        ("fallback-test", 2, "OperationalError: disk I/O error")]
    assert st["files"]["x.sqlite"]["mode"] == oct(db.stat().st_mode & 0o777)


def test_fallback_not_recorded_without_db(tmp_path):
    p = Pacer(interval=0.01, resolver=resolver, shared=tmp_path / "missing" / "x.sqlite")
    p._fallback = {"started": time.time(), "turns": 1, "error": "x"}
    p._record_fallback()  # all'uscita: nessun DB nuovo creato solo per registrare il ripiego
    assert not (tmp_path / "missing").exists() and p._fallback is not None


def test_default_job_label(monkeypatch):
    cases = {("/r/tools/norms/archive_norm.py", "dlgs36-art111.html"): "archive_norm",
             ("/r/tools/residential/countercheck.py", "run", "--night"): "countercheck run",
             ("/r/visibilita_pa/products/at/discovery.py", "run", "--run", "full-2026-12"): "discovery run",
             ("/r/visibilita_pa/core/__main__.py", "status"): "core status",
             ("/r/tools/x.py", "https://a.example/b"): "x",
             ("/r/tools/x.py", "--flag"): "x"}
    for argv, want in cases.items():
        monkeypatch.setattr(sys, "argv", list(argv))
        assert pacing._default_job() == want, argv


def test_new_identifiers_in_english():
    import re
    src = (ROOT / "visibilita_pa/core/pacing.py").read_text() + (ROOT / "visibilita_pa/core/tunnel.py").read_text() \
        + (ROOT / "tools/ops/blacklist_check.py").read_text()
    names = set(re.findall(r"^(?:def|class)\s+(\w+)|^([A-Z_]{3,})\s*=", src, re.M))
    names = {a or b for a, b in names}
    # test e helper di W1-0 (questa parte del file e tests/test_tunnel.py): i nomi R0.2 più in alto sono ereditati
    tests = Path(__file__).read_text().split("# --- W1-0:", 1)[1] + (ROOT / "tests/test_tunnel.py").read_text()
    names |= set(re.findall(r"^\s*def\s+(\w+)", tests, re.M))
    # parole italiane, confrontate con le parti del nome separate da «_» (non come sottostringhe)
    italian = {"ritmo", "turno", "attesa", "giorno", "chiave", "lavoro", "esito", "campione", "finestra", "casa",
               "isolato", "isolata", "due", "tre", "uno", "processo", "processi", "chiusura", "quarto", "rifiutato",
               "morto", "vivo", "ripiego", "verdetti", "allarme", "controlli", "scritto", "pagine", "priorita", "somma",
               "contano", "deterministico", "senza", "istanze", "tempi", "conta", "richieste", "stesso", "nello",
               "gli", "il", "la", "si", "solo", "nel", "dal", "che", "quando"}
    found = {n for n in names if italian & set(n.lower().strip("_").split("_"))}
    assert not found, sorted(found)
