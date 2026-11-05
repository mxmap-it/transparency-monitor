#!/usr/bin/env python3
"""Giro 1.2.0 del monitor «Amministrazione trasparente»: ripartibile, idempotente, stato su disco (SQLite).

    python -m visibilita_pa.products.at.run fonti                       # registro ANAC L.190 + IndicePA -> enti
    python -m visibilita_pa.products.at.run misura   --run R [--elenco F.json] [--paralleli 12] [--uc]
    python -m visibilita_pa.products.at.run conferma --run R [--distanza 60]   # giro 2 sui non accessibili, >= 60 min dopo
    python -m visibilita_pa.products.at.run recheck --run R   # una volta al giorno: esiti di rete, KO dopo 3 giorni
    python -m visibilita_pa.products.at.run esporta  --run R            # pubblica/giri/R/ (CSV + JSON + riepilogo)
    python -m visibilita_pa.products.at.run stato    --run R            # avanzamento (per il sorvegliante)

Scheduling: gli enti si raggruppano per **indirizzo IP** dell'host (non per nome): un filo per IP, quindi una richiesta
alla volta per server anche quando un hosting serve centinaia di siti (causa dei 509 della beta), e >= 5 s per host.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.core.common import WORK_DIR, ROOT, now_utc, connect_db, json_dump  # noqa: E402
from visibilita_pa.core import confirmation as conf  # noqa: E402
from visibilita_pa.products.at import outcome as esito12  # noqa: E402

PUBLIC_DIR = Path(os.environ.get("VISIBILITA_PUBBLICA", ROOT / "pubblica"))
TETTO = int(os.environ.get("VISIBILITA_TETTO", "900"))
DA_CONFERMARE = ("bloccato da WAF/anti-bot", "accesso negato a tutti i client", "irraggiungibile", "limite di traffico", "tls invalido")
# esiti di rete: KO solo dopo >= 3 giorni diversi (METODO.md, regola dei 3 giorni, 1.3.0). Il blocco silenzioso per IP
# («TCP accettato, nessuna risposta HTTP») è già classificato «irraggiungibile»
NETWORK_OUTCOMES = ("irraggiungibile", "tls invalido")


def is_network_outcome(esito: str) -> bool:
    return esito in NETWORK_OUTCOMES


def db():
    c = connect_db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS misure(run TEXT, cf TEXT, giro INTEGER, ts TEXT, esito TEXT, dati TEXT, PRIMARY KEY(run, cf, giro));
    """)
    return c


def enti_del_giro(c, elenco: str) -> list[dict]:
    if elenco:
        return json.loads(Path(elenco).read_text(encoding="utf-8"))
    c.row_factory = __import__("sqlite3").Row
    out = []
    for r in c.execute("SELECT cf, sito_ipa, url_l190, at_url, at_provenienza FROM enti"):
        sito = (r["sito_ipa"] or "").strip()
        if sito and "://" not in sito:
            sito = "https://" + sito
        out.append({"cf": r["cf"], "sito_ipa": sito, "url_l190": r["url_l190"] or "",
                    "at_url_anac": r["at_url"] if (r["at_provenienza"] or "").startswith("anac") else ""})
    c.row_factory = None
    return out


def ip_di(e: dict, pacer: Pacer) -> str:
    """Chiave di raggruppamento del lavoro: stessa chiave del pacing (IP, o host se il DNS non risolve)."""
    u = e.get("at_url_anac") or e.get("sito_ipa") or e.get("url_l190") or ""
    h = (urlsplit(u).hostname or "").lower()
    return pacer.key_for(h) if h else "?"


def esegui(c, run: str, enti: list[dict], giro: int, paralleli: int, uc: bool, completa: bool = False):
    from visibilita_pa.products.at import measure as misura
    fatti = {cf for (cf,) in c.execute("SELECT cf FROM misure WHERE run=? AND giro=?", (run, giro))}
    da_fare = [e for e in enti if e["cf"] not in fatti]
    ritmo = Pacer()
    gruppi = defaultdict(list)
    with ThreadPoolExecutor(32) as ex:
        for e, ip in zip(da_fare, ex.map(lambda e: ip_di(e, ritmo), da_fare)):
            gruppi[ip].append(e)
    print(f"{now_utc()} run={run} giro={giro} enti={len(enti)} fatti={len(fatti)} da fare={len(da_fare)} IP={len(gruppi)}", flush=True)
    lk, cont = threading.Lock(), [0]
    t0 = time.monotonic()
    in_corso: dict[int, tuple[str, float]] = {}

    def sorvegliante():
        # un ente fermo oltre TETTO secondi (browser bloccato): si registra come errore dello strumento e il processo
        # esce con codice 3; il sorvegliante di cron lo rilancia e quell'ente non si ripete (idempotenza)
        while True:
            time.sleep(30)
            for cf, ti in list(in_corso.values()):
                if time.monotonic() - ti > TETTO:
                    with lk:
                        c.execute("INSERT OR REPLACE INTO misure VALUES(?,?,?,?,?,?)", (run, cf, giro, now_utc(), "errore dello strumento",
                                  json_dump({"cf": cf, "ts": now_utc(), "errore_strumento": f"fermo oltre {TETTO} s"})))
                        c.commit()
                    print(f"{now_utc()} ente {cf} fermo oltre {TETTO} s: registrato, uscita per riavvio", flush=True)
                    os._exit(3)

    threading.Thread(target=sorvegliante, daemon=True).start()

    def lavora(gr):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            for e in gr:
                in_corso[threading.get_ident()] = (e["cf"], time.monotonic())
                try:
                    m = misura.misura_ente(e, ritmo, pw=pw, uc=uc, completa=completa)
                except Exception as ex:  # noqa: BLE001
                    m = {"cf": e["cf"], "ts": now_utc(), "errore_strumento": f"{type(ex).__name__}: {ex}"[:1000]}
                m["giro"] = giro
                k = esito12.classifica(m) if "errore_strumento" not in m else {"esito": "errore dello strumento"}
                with lk:
                    c.execute("INSERT OR REPLACE INTO misure VALUES(?,?,?,?,?,?)", (run, e["cf"], giro, m["ts"], k["esito"], json_dump(m)))
                    c.commit()
                    cont[0] += 1
                    if cont[0] % 25 == 0 or cont[0] == len(da_fare):
                        v = cont[0] / max(1, time.monotonic() - t0)
                        print(f"{now_utc()} {cont[0]}/{len(da_fare)} ({v * 3600:.0f}/h)", flush=True)
                in_corso.pop(threading.get_ident(), None)

    with ThreadPoolExecutor(paralleli) as ex:
        list(ex.map(lavora, sorted(gruppi.values(), key=len, reverse=True)))


def cmd_misura(a):
    c = db()
    esegui(c, a.run, enti_del_giro(c, a.elenco), 1, a.paralleli, a.uc, a.completa)


def cmd_conferma(a):
    """Giro 2: si rimisura ogni ente non accessibile al giro 1 almeno --distanza minuti dopo. Esce con 4 se deve aspettare."""
    import calendar
    c = db()
    enti = {e["cf"]: e for e in enti_del_giro(c, a.elenco)}
    g2 = {cf for (cf,) in c.execute("SELECT cf FROM misure WHERE run=? AND giro=2", (a.run,))}
    pronti, attesa = [], 0
    for cf, ts, es in c.execute("SELECT cf, ts, esito FROM misure WHERE run=? AND giro=1", (a.run,)):
        if es not in DA_CONFERMARE or cf in g2 or cf not in enti:
            continue
        if time.time() - calendar.timegm(time.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")) < a.distanza * 60:
            attesa += 1
            continue
        pronti.append(enti[cf])
    print(f"{now_utc()} conferma run={a.run}: pronti {len(pronti)}, in attesa della distanza {attesa}", flush=True)
    if pronti:
        esegui(c, a.run, pronti, 2, a.paralleli, True)
    return 4 if attesa else 0


def measure_series(c, run: str) -> dict[str, list[tuple[int, str, dict, dict]]]:
    """Tutte le misure di un run per ente, in ordine di giro: [(giro, ts, misura, classificazione)]."""
    out: dict[str, list] = defaultdict(list)
    for cf, giro, ts, dati in c.execute("SELECT cf, giro, ts, dati FROM misure WHERE run=? ORDER BY giro", (run,)):
        m = json.loads(dati)
        k = esito12.classifica(m) if "errore_strumento" not in m else {"esito": "errore dello strumento"}
        out[cf].append((giro, ts, m, k))
    return out


def finale(c, run: str) -> dict[str, dict]:
    """Esito finale per ente.
    - esiti di rete al giro 1 (irraggiungibile, tls invalido): regola dei 3 giorni su tutti i giri (core/confirmation);
      finché non è confermato l'ente è «ko_provisional» con i giorni già misurati;
    - altri esiti da confermare (WAF, accesso negato, limite di traffico): giro 2 a >= 60 min, come nella 1.2.0."""
    out: dict[str, dict] = {}
    for cf, s in measure_series(c, run).items():
        if s[0][0] != 1:
            continue
        _, _, m1, k1 = s[0]
        prima = k1["esito"]
        f = {"cf": cf, "esito_giro1": prima, "k": k1, "m": m1, "conferma": ""}
        if len(s) > 1:
            f["esito_giro2"] = s[1][3]["esito"]
        if is_network_outcome(prima):
            r = conf.three_day([(ts, k["esito"]) for _, ts, _, k in s], is_network_outcome)
            ultimo = next(x for x in reversed(s) if x[3]["esito"] == r["outcome"])
            f |= {"k": ultimo[3], "m": ultimo[2], "ko_days": ",".join(r["ko_days"])}
            if r["status"] == conf.NOT_REPRODUCED:
                f["conferma"] = f"non riprodotto ({prima} -> {r['outcome']})"
            elif r["status"] == conf.CONFIRMED:
                f["conferma"] = f"confermato ({len(r['ko_days'])} giorni)"
            else:
                f["conferma"] = f"{conf.PROVISIONAL} ({len(r['ko_days'])}/{conf.MIN_DAYS} giorni)"
        elif len(s) > 1:
            _, _, m2, k2 = s[1]
            f |= {"k": k2, "m": m2,
                  "conferma": "confermato" if k2["esito"] == prima else f"non riprodotto ({prima} -> {k2['esito']})"}
        out[cf] = f
    return out


def cmd_recheck(a):
    """Rimisura giornaliera della regola dei 3 giorni: ogni ente con esito di rete ancora provvisorio e non misurato oggi
    (giorno UTC) viene rimisurato a un nuovo giro. Da cron una volta al giorno; idempotente nello stesso giorno.
    Esce con 4 se restano casi provvisori (serviranno altri giorni), 0 quando sono tutti chiusi."""
    c = db()
    enti = {e["cf"]: e for e in enti_del_giro(c, a.elenco)}
    oggi = conf.day_of(now_utc())
    per_giro: dict[int, list[dict]] = defaultdict(list)
    provvisori = 0
    for cf, s in measure_series(c, a.run).items():
        if s[0][0] != 1 or not is_network_outcome(s[0][3]["esito"]) or cf not in enti:
            continue
        sr = [(ts, k["esito"]) for _, ts, _, k in s]
        if conf.three_day(sr, is_network_outcome)["status"] != conf.PROVISIONAL:
            continue
        provvisori += 1
        if conf.needs_measure_today(sr, is_network_outcome, oggi):
            per_giro[max(g for g, *_ in s) + 1].append(enti[cf])
    print(f"{now_utc()} recheck run={a.run}: provvisori {provvisori}, da misurare oggi "
          f"{sum(len(v) for v in per_giro.values())}", flush=True)
    for giro, gr in sorted(per_giro.items()):
        esegui(c, a.run, gr, giro, a.paralleli, True)
    resto = sum(1 for s in measure_series(c, a.run).values() if s[0][0] == 1 and is_network_outcome(s[0][3]["esito"])
                and conf.three_day([(ts, k["esito"]) for _, ts, _, k in s], is_network_outcome)["status"] == conf.PROVISIONAL)
    return 4 if resto else 0


CAMPI = ["cf", "esito", "dettaglio", "meccanismo", "segnali", "via_browser_normale", "conferma", "ko_days", "esito_giro1", "esito_giro2",
         "at_url", "at_via", "home", "home_via", "dns", "tls", "robots_stato", "robots_blocchi", "stato_bot", "stato_browser_ua",
         "stato_playwright", "stato_chrome_uc", "ricerca", "traccia_bot", "traccia_browser_ua", "ts", "versione"]


def riga(f: dict) -> dict:
    from visibilita_pa.core.probes import locate as trova
    from visibilita_pa.core.probes import checks as v
    m, k = f["m"], f["k"]
    i = m.get("identita") or {}
    rete = m.get("rete") or {}
    # la ricerca interna conta solo se valutata su una pagina ACCETTATA (non su pagine di errore o di blocco)
    ric = next(((i.get(c) or {}).get("ricerca") for c in ("chrome-uc", "playwright")
                if v.accettato(i.get(c) or {}) and (i.get(c) or {}).get("ricerca") is not None), None)
    return {"cf": f["cf"], "esito": k.get("esito"), "dettaglio": k.get("dettaglio", ""), "meccanismo": k.get("meccanismo", ""),
            "segnali": ";".join(k.get("segnali", [])), "via_browser_normale": k.get("via_browser_normale", ""),
            "conferma": f.get("conferma", ""), "ko_days": f.get("ko_days", ""), "esito_giro1": f.get("esito_giro1", ""), "esito_giro2": f.get("esito_giro2", ""),
            "at_url": m.get("at_url", ""), "at_via": m.get("at_via", ""), "home": (m.get("home") or {}).get("esito", ""),
            "home_via": (m.get("home") or {}).get("via", ""), "dns": (rete.get("dns") or {}).get("esito", ""),
            "tls": (rete.get("tls") or {}).get("tipo", ""), "robots_stato": (m.get("robots") or {}).get("stato", ""),
            "robots_blocchi": "; ".join(f"{b['agente']} {b['percorso']} <- {b['regola']}" for b in (m.get("robots") or {}).get("blocchi", [])[:4]),
            "stato_bot": (i.get("bot") or {}).get("status", ""), "stato_browser_ua": (i.get("browser-ua") or {}).get("status", ""),
            "stato_playwright": (i.get("playwright") or {}).get("status", ""), "stato_chrome_uc": (i.get("chrome-uc") or {}).get("status", ""),
            "ricerca": trova.classifica_presenza_ricerca(ric) if ric is not None else "",
            "traccia_bot": (i.get("bot") or {}).get("traccia_sha256", ""), "traccia_browser_ua": (i.get("browser-ua") or {}).get("traccia_sha256", ""),
            "ts": m.get("ts", ""), "versione": k.get("versione", "")}


def cmd_esporta(a):
    import csv
    c = db()
    fin = finale(c, a.run)
    righe = [riga(f) for f in fin.values()]
    dest = PUBLIC_DIR / "giri" / a.run
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "enti.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPI)
        w.writeheader()
        w.writerows(sorted(righe, key=lambda r: r["cf"]))
    riep = {"schema": "visibilita-pa.at.riepilogo/1", "run": a.run, "metodo": esito12.VERSIONE, "generato": now_utc(), "enti": len(righe),
            "esiti": dict(Counter(r["esito"] for r in righe).most_common()),
            "conferma": dict(Counter(r["conferma"].split(" (")[0] for r in righe if r["conferma"]).most_common()),
            "via_browser_normale": dict(Counter(r["via_browser_normale"] for r in righe if r["via_browser_normale"]).most_common()),
            "meccanismi": dict(Counter(r["meccanismo"] for r in righe if r["meccanismo"]).most_common())}
    (dest / "riepilogo.json").write_text(json.dumps(riep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(riep, ensure_ascii=False, indent=1))


def cmd_stato(a):
    c = db()
    n = dict(c.execute("SELECT giro, count(*) FROM misure WHERE run=? GROUP BY giro", (a.run,)).fetchall())
    print(json.dumps({"run": a.run, "misure_per_giro": n}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comando", choices=["fonti", "misura", "conferma", "recheck", "esporta", "stato"])
    ap.add_argument("--run", default=time.strftime("%Y-%m"))
    ap.add_argument("--elenco", default="")
    ap.add_argument("--paralleli", type=int, default=12)
    ap.add_argument("--distanza", type=int, default=60)
    ap.add_argument("--uc", action="store_true", help="via «browser normale» (Chrome reale + undetected-chromedriver) dove il resto è respinto")
    ap.add_argument("--completa", action="store_true", help="tutte le identità e i browser su ogni ente (diagnosi)")
    a = ap.parse_args()
    if a.comando == "fonti":
        from visibilita_pa.registry import sources_it as fonti
        return fonti.costruisci()
    return {"misura": cmd_misura, "conferma": cmd_conferma, "recheck": cmd_recheck, "esporta": cmd_esporta, "stato": cmd_stato}[a.comando](a) or 0


if __name__ == "__main__":
    sys.exit(main())
