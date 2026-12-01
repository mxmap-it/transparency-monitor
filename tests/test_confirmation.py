"""Test senza rete della regola dei 3 giorni (METODO.md, 1.3.0): core/confirmation e finale/recheck del giro AT."""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.core import confirmation as conf  # noqa: E402

RETE = ("irraggiungibile", "tls invalido")


def net(e):
    return e in RETE


def test_un_giorno_solo_e_provvisorio():
    s = [("2026-11-05T08:00:00Z", "irraggiungibile"), ("2026-11-05T09:30:00Z", "irraggiungibile")]
    r = conf.three_day(s, net)
    assert r["status"] == conf.PROVISIONAL and r["ko_days"] == ["2026-11-05"] and r["days_needed"] == 2


def test_tre_giorni_diversi_confermano():
    s = [("2026-11-05T08:00:00Z", "irraggiungibile"), ("2026-11-06T08:00:00Z", "tls invalido"),
         ("2026-11-08T08:00:00Z", "irraggiungibile")]
    r = conf.three_day(s, net)
    assert r["status"] == conf.CONFIRMED and r["outcome"] == "irraggiungibile" and len(r["ko_days"]) == 3


def test_un_giorno_positivo_chiude_come_non_riprodotto():
    s = [("2026-11-05T08:00:00Z", "irraggiungibile"), ("2026-11-06T08:00:00Z", "accessibile"),
         ("2026-11-07T08:00:00Z", "irraggiungibile")]
    r = conf.three_day(s, net)
    assert r["status"] == conf.NOT_REPRODUCED and r["outcome"] == "accessibile"


def test_misura_di_oggi_una_sola_volta():
    s = [("2026-11-05T08:00:00Z", "irraggiungibile")]
    assert conf.needs_measure_today(s, net, "2026-11-06")
    assert not conf.needs_measure_today(s, net, "2026-11-05")
    s3 = s + [("2026-11-06T08:00:00Z", "irraggiungibile"), ("2026-11-07T08:00:00Z", "irraggiungibile")]
    assert not conf.needs_measure_today(s3, net, "2026-11-08")  # già confermato


def _db(rows):
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE misure(run TEXT, cf TEXT, giro INTEGER, ts TEXT, esito TEXT, dati TEXT, PRIMARY KEY(run, cf, giro))")
    for cf, giro, ts in rows:
        # misura «nessun URL»: la classificazione dà un esito deterministico senza rete; il ramo di rete si forza sotto
        c.execute("INSERT INTO misure VALUES('R',?,?,?,?,?)", (cf, giro, ts, "", json.dumps({"cf": cf, "ts": ts})))
    return c


def test_finale_usa_la_regola_dei_3_giorni(monkeypatch):
    from visibilita_pa.products.at import run
    esiti = {("A", 1): "irraggiungibile", ("A", 2): "irraggiungibile", ("A", 3): "irraggiungibile",
             ("B", 1): "irraggiungibile", ("B", 2): "irraggiungibile",
             ("C", 1): "tls invalido", ("C", 2): "accessibile",
             ("D", 1): "bloccato da WAF/anti-bot", ("D", 2): "bloccato da WAF/anti-bot"}
    c = _db([("A", 1, "2026-11-05T08:00:00Z"), ("A", 2, "2026-11-06T08:00:00Z"), ("A", 3, "2026-11-07T08:00:00Z"),
             ("B", 1, "2026-11-05T08:00:00Z"), ("B", 2, "2026-11-05T10:00:00Z"),
             ("C", 1, "2026-11-05T08:00:00Z"), ("C", 2, "2026-11-06T08:00:00Z"),
             ("D", 1, "2026-11-05T08:00:00Z"), ("D", 2, "2026-11-05T10:00:00Z")])

    def fake_classify(m):
        return {"esito": esiti[(m["cf"], m["_giro"])]}


    def fake_series(c_, run_):
        out = {}
        for cf, giro, ts, dati in c_.execute("SELECT cf, giro, ts, dati FROM misure WHERE run=? ORDER BY cf, giro", (run_,)):
            m = json.loads(dati) | {"_giro": giro}
            out.setdefault(cf, []).append((giro, ts, m, fake_classify(m)))
        return out

    monkeypatch.setattr(run, "measure_series", fake_series)
    f = run.finale(c, "R")
    assert f["A"]["conferma"] == "confermato (3 giorni)" and f["A"]["ko_days"] == "2026-11-05,2026-11-06,2026-11-07"
    assert f["B"]["conferma"] == "ko_provisional (1/3 giorni)"           # due giri nello stesso giorno: un giorno solo
    assert f["C"]["conferma"].startswith("non riprodotto") and f["C"]["k"]["esito"] == "accessibile"
    assert f["D"]["conferma"] == "confermato" and "ko_days" not in f["D"]  # WAF: resta la conferma a 60 min


def test_confirm_series_page_outcomes_need_60_minutes():
    """at-map-0.4 (W1-2): robots, noindex, WAF e indicizzabile confermati da due misure concordi a ≥ 60 min."""
    s = [("2026-12-02T08:00:00Z", "noindex"), ("2026-12-02T08:30:00Z", "noindex")]
    assert conf.confirm_series(s, net)["status"] == conf.MEASURED
    s.append(("2026-12-02T09:00:00Z", "noindex"))
    r = conf.confirm_series(s, net)
    assert r["status"] == conf.CONFIRMED and r["since"] == "2026-12-02T08:00:00Z" and r["agreeing"] == 3
    r = conf.confirm_series(s + [("2026-12-03T09:00:00Z", "indexable")], net)
    assert r["status"] == conf.MEASURED and r["changed"] and r["outcome"] == "indexable"
    assert conf.confirm_series([("2026-12-02T08:00:00Z", "indexable")], net)["status"] == conf.MEASURED


def test_confirm_series_network_outcomes_need_three_days():
    s = [("2026-12-02T08:00:00Z", "indexable"), ("2026-12-02T09:00:00Z", "irraggiungibile"),
         ("2026-12-03T09:00:00Z", "tls invalido")]
    r = conf.confirm_series(s, net)
    assert r["status"] == conf.PROVISIONAL and r["ko_days"] == ["2026-12-02", "2026-12-03"] and r["days_needed"] == 1
    r = conf.confirm_series(s + [("2026-12-04T23:59:00Z", "irraggiungibile")], net)
    assert r["status"] == conf.CONFIRMED and r["outcome"] == "irraggiungibile" and len(r["ko_days"]) == 3
    # un giorno buono in mezzo azzera la coda: si ricomincia a contare
    r = conf.confirm_series(s + [("2026-12-04T08:00:00Z", "indexable"), ("2026-12-05T08:00:00Z", "irraggiungibile")], net)
    assert r["status"] == conf.PROVISIONAL and r["ko_days"] == ["2026-12-05"]
    assert conf.seconds_between("2026-12-02T08:00:00Z", "2026-12-02T09:00:00Z") == 3600
