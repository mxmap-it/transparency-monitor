#!/usr/bin/env python3
"""Diagnosi della beta 1.1.0 del monitor (#61): campione stratificato, rimisura con log completi, confronto, cause.

    diagnosi_beta.py campione --beta-dir DIR [--n 200]     # DIR: enti.csv.gz, caratteri.jsonl.gz, beta-2026-11.sqlite
    diagnosi_beta.py misura   [--paralleli 6] [--senza-uc]  # ripartibile: un JSON per ente in lavoro/diagnosi-beta/misure/
    diagnosi_beta.py confronta --beta-dir DIR               # diagnosi/confronto.csv + diagnosi/cause.json + popolazione

Tutto lo stato è su disco (lavoro/diagnosi-beta/); rilanciare riprende dagli enti mancanti.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import random
import re
import sqlite3
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))

from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.core.common import adesso  # noqa: E402
from visibilita_pa.products.at import outcome as esito12  # noqa: E402
from visibilita_pa.core.probes import locate as trova  # noqa: E402

LAV = RADICE / "lavoro" / "diagnosi-beta"
MIS = LAV / "misure"
OUT = RADICE / "diagnosi"
SEME = 20261104


def leggi_beta(d: Path) -> dict[str, dict]:
    righe = {r["cf"]: r for r in csv.DictReader(gzip.open(d / "enti.csv.gz", "rt", encoding="utf-8"))}
    for l in gzip.open(d / "caratteri.jsonl.gz", "rt", encoding="utf-8"):
        k = json.loads(l)
        if k["cf"] in righe:
            righe[k["cf"]]["_car"] = k
    c = sqlite3.connect(f"file:{d / 'beta-2026-11.sqlite'}?mode=ro", uri=True)
    for cf, det in c.execute("SELECT cf, dettaglio FROM esiti WHERE run='2026-11'"):
        if cf in righe:
            righe[cf]["_sonda"] = json.loads(det)
    for cf, at, prov in c.execute("SELECT cf, at_url, at_provenienza FROM enti"):
        if cf in righe:
            righe[cf]["_at_anac"] = at or ""
    return righe


def strato(r: dict) -> list[str]:
    s = []
    det = (r.get("_sonda") or {}).get("dettaglio_esito", "") or ""
    es1 = r.get("esito_sonda") or r["esito"]
    if "_car" in r:
        k = r["_car"]
        s.append("vie: entrambe" if k.get("via_anac") and k.get("via_home") else "vie: una mancante")
        if k.get("ricercabilita") == "ricerca assente":
            s.append("ricerca assente")
    if r.get("conferma_blocco") == "non riprodotto":
        s.append(f"non riprodotto: {es1} -> {r['esito']}")
    if es1 == "bloccato da WAF/anti-bot":
        s.append("WAF tls-bot" if "respinto (tls" in det else "WAF rete-bot" if "respinto (connessione" in det or "respinto (timeout" in det
                 else f"WAF {r['esito']}")
    if r["esito"] == "irraggiungibile" or es1 == "irraggiungibile":
        s.append("irr 509" if "HTTP 509" in det else "irr RemoteDisconnected" if "RemoteDisconnected" in det
                 else "irr DNS" if "NameResolution" in det or det.startswith("dns") else "irr HTTP 5xx" if re.search(r"HTTP 5\d\d", det)
                 else "irr connessione")
    if r["esito"] == "sezione non individuata":
        s.append("sezione non individuata")
    if r["esito"] in ("tls invalido",):
        s.append("tls invalido")
    if r["esito"] in ("accessibile", "bloccato da robots.txt", "noindex", "url non valido", "accesso negato a tutti i client"):
        s.append(f"controllo: {r['esito']}")
    return s or ["altro"]


QUOTE = {"vie: entrambe": 20, "vie: una mancante": 10, "ricerca assente": 20, "WAF tls-bot": 10, "WAF rete-bot": 8,
         "irr 509": 12, "irr RemoteDisconnected": 6, "irr DNS": 14, "irr HTTP 5xx": 6, "irr connessione": 14,
         "sezione non individuata": 25, "tls invalido": 8, "controllo: accessibile": 10, "controllo: bloccato da robots.txt": 4,
         "controllo: noindex": 3, "controllo: url non valido": 5, "controllo: accesso negato a tutti i client": 6}


def cmd_campione(a):
    beta = leggi_beta(Path(a.beta_dir))
    rnd = random.Random(SEME)
    per = defaultdict(list)
    for r in beta.values():
        for s in strato(r):
            per[s].append(r["cf"])
    # 30 WAF del controllo dei falsi positivi del 3/11 (13/30 confermati)
    fp = json.loads((Path(a.beta_dir) / "campione-fp-2026-11.json").read_text(encoding="utf-8"))
    fp_waf = [x["cf"] if isinstance(x, dict) else x for x in (fp.get("waf") if isinstance(fp, dict) else fp)][:200]
    fp_waf = [cf for cf in fp_waf if cf in beta and (beta[cf].get("esito_sonda") or beta[cf]["esito"]) == "bloccato da WAF/anti-bot"]
    scelti: dict[str, list[str]] = {}
    per_host = Counter()

    def host(cf):
        r = beta[cf]
        return (urlsplit(r.get("at_url") or r.get("sito_ipa") or "").hostname or "?").removeprefix("www.")

    def prendi(cf, s):
        if cf in scelti:
            scelti[cf].append(s)
            return True
        if per_host[host(cf)] >= 2:
            return False
        scelti[cf] = [s]
        per_host[host(cf)] += 1
        return True

    for cf in rnd.sample(fp_waf, min(18, len(fp_waf))):
        prendi(cf, "WAF controllo falsi positivi 3/11")
    nr = [s for s in per if s.startswith("non riprodotto")]
    for s in sorted(nr, key=lambda x: -len(per[x]))[:6]:
        QUOTE[s] = 6
    for s, q in QUOTE.items():
        cand = per.get(s, [])[:]
        rnd.shuffle(cand)
        n = 0
        for cf in cand:
            if n >= q:
                break
            n += prendi(cf, s)
    LAV.mkdir(parents=True, exist_ok=True)
    righe = [{"cf": cf, "strati": " | ".join(v), "denominazione": beta[cf]["denominazione"], "esito_beta": beta[cf]["esito"],
              "esito_sonda_beta": beta[cf].get("esito_sonda", ""), "host": host(cf)} for cf, v in scelti.items()]
    OUT.mkdir(exist_ok=True)
    with (OUT / "campione.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(righe[0]))
        w.writeheader()
        w.writerows(righe)
    enti = []
    for cf in scelti:
        r = beta[cf]
        sito = (r.get("sito_ipa") or "").strip()
        if sito and not re.match(r"^https?://", sito, re.I):
            sito = "https://" + sito
        enti.append({"cf": cf, "sito_ipa": sito, "url_l190": r.get("url_l190") or "",
                     "at_url_anac": r.get("_at_anac") if (r.get("at_provenienza") or "").startswith("anac") else ""})
    (LAV / "enti.json").write_text(json.dumps(enti, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(enti)} enti; strati: {Counter(s for v in scelti.values() for s in v).most_common()}")


def cmd_misura(a):
    from visibilita_pa.products.at import measure as misura
    enti = json.loads((LAV / "enti.json").read_text(encoding="utf-8"))
    MIS.mkdir(parents=True, exist_ok=True)
    fatti = {p.stem for p in MIS.glob("*.json")}
    da_fare = [e for e in enti if e["cf"] not in fatti]
    gruppi = defaultdict(list)
    for e in da_fare:
        gruppi[(urlsplit(e["at_url_anac"] or e["sito_ipa"]).hostname or "?").lower()].append(e)
    print(f"{adesso()} da misurare {len(da_fare)} su {len(enti)}, host {len(gruppi)}", flush=True)
    ritmo, lk, cont = Pacer(), threading.Lock(), [0]

    def lavora(gr):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            for e in gr:
                t0 = time.monotonic()
                try:
                    m = misura.misura_ente(e, ritmo, pw=pw, uc=not a.senza_uc, completa=True)
                except Exception as ex:  # noqa: BLE001
                    m = {"cf": e["cf"], "errore_strumento": f"{type(ex).__name__}: {ex}"[:1000], "ts": adesso()}
                m["secondi"] = round(time.monotonic() - t0, 1)
                p = MIS / f"{e['cf']}.json"
                tmp = p.with_suffix(".part")
                tmp.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
                tmp.replace(p)
                with lk:
                    cont[0] += 1
                    print(f"{adesso()} {cont[0]}/{len(da_fare)} {e['cf']} {m.get('secondi')} s", flush=True)

    with ThreadPoolExecutor(a.paralleli) as ex:
        list(ex.map(lavora, sorted(gruppi.values(), key=len, reverse=True)))
    print(f"{adesso()} fine misura", flush=True)


# --- confronto e cause ----------------------------------------------------------------------------

def causa(r: dict, m: dict, k: dict) -> list[tuple[str, str]]:
    """(problema della beta, causa) per un ente. r = riga beta, m = misura 1.2.0, k = classificazione 1.2.0."""
    out = []
    son = r.get("_sonda") or {}
    det = son.get("dettaglio_esito", "") or ""
    es1, esf, es2 = r.get("esito_sonda") or r["esito"], r["esito"], k.get("esito")
    i = m.get("identita") or {}
    home = m.get("home") or {}
    # esito
    if es1 == "bloccato da WAF/anti-bot" and "respinto (tls" in det:
        out.append(("WAF falso", "bug di codice: errore TLS del bot contato come blocco WAF"))
    elif es1 == "bloccato da WAF/anti-bot" and re.search(r"respinto \((connessione|timeout)", det):
        out.append(("WAF falso" if es2 != "bloccato da WAF/anti-bot" else "WAF", "regola troppo rigida: errore di rete del bot contato come rifiuto"))
    if es1 == "bloccato da WAF/anti-bot" and det.startswith("HTTP 403/403") and es2 != "bloccato da WAF/anti-bot":
        out.append(("WAF falso", "regola troppo rigida: 403 a entrambi i client senza firma = WAF" +
                    (f" (1.2.0: {es2})" if es2 else "")))
    if es1 == "bloccato da WAF/anti-bot" and es2 == "bloccato da WAF/anti-bot":
        mec = k.get("meccanismo", "")
        out.append(("WAF confermato", f"concorda ({mec})"))
    if "HTTP 509" in det:
        s = [x.get("status") for x in i.values() if isinstance(x, dict)]
        out.append(("irraggiungibile falso" if es2 != "irraggiungibile" else "irraggiungibile",
                    "ritmo: limite di traffico 509 del provider di hosting (per IP, non per host)" if es2 != "irraggiungibile"
                    else f"509 persistente ({s})"))
    if "RemoteDisconnected" in det:
        out.append(("irraggiungibile falso" if es2 not in ("irraggiungibile",) else "irraggiungibile",
                    "ritmo/transitorio: connessione chiusa sotto carico (24 host in parallelo)" if es2 != "irraggiungibile"
                    else f"concorda: {k.get('dettaglio', '')[:60]}"))
    if (es1 == "irraggiungibile" or esf == "irraggiungibile") and ("NameResolution" in det or det.startswith("dns")):
        dn = (m.get("rete") or {}).get("dns") or {}
        tent = [p.get("errore", "") for p in home.get("passi", [])]
        if es2 == "irraggiungibile" and "DNS" in (k.get("dettaglio") or "") or any("resolve" in t.lower() for t in tent):
            out.append(("DNS", "concorda: dominio inesistente o senza risposta"))
        else:
            out.append(("irraggiungibile falso", "DNS: errore transitorio del resolver locale (ora risolve)"))
    if (es1 == "irraggiungibile" or esf == "irraggiungibile") and re.search(r"connessione|timeout|reset", det) and "NameResolution" not in det and "RemoteDisconnected" not in det:
        passi = home.get("passi", [])
        if any(p.get("url", "").startswith("http://") for p in passi) and home.get("esito") in ("trovata", "nessun link riconoscibile"):
            out.append(("irraggiungibile falso", "schema: https imposto a un sito solo http (IndicePA senza schema)"))
        elif es2 == "irraggiungibile":
            ipv = (m.get("rete") or {}).get("tcp") or {}
            out.append(("irraggiungibile", "IPv6: solo IPv6 fallisce" if any(":" in ip and not x["ok"] for ip, x in ipv.items()) and
                        any(":" not in ip and x["ok"] for ip, x in ipv.items()) else "concorda: " + (k.get("dettaglio") or "")[:60]))
        else:
            tm = (son.get("richieste") or [{}])[-1].get("secondi") or 0
            out.append(("irraggiungibile falso", "timeout: limite della beta (10 s connessione, 25 s lettura) superato" if tm and tm >= 24
                        else "transitorio: errore di connessione non riprodotto"))
    if re.search(r"HTTP 5\d\d", det) and es1 == "irraggiungibile":
        out.append(("irraggiungibile" if es2 == "irraggiungibile" else "irraggiungibile falso",
                    "concorda: errore del server" if es2 == "irraggiungibile" else "transitorio: errore 5xx non riprodotto"))
    if esf == "tls invalido" or es1 == "tls invalido":
        t = ((m.get("rete") or {}).get("tls") or {}).get("tipo", "")
        ssl_redir = any(re.search(r"SSL|certificate|dh key", (x or {}).get("errore") or "", re.I) for x in (i.get("bot"), i.get("browser-ua")))
        out.append(("TLS", f"concorda: {t}" if t and t != "valido" else
                    "concorda: certificato non valido sull'host https raggiunto dopo il redirect (la 1.2.0 grezza lo scambiava per WAF: corretto)" if ssl_redir
                    else "TLS: non riprodotto oggi (certificato rinnovato o errore transitorio)"))
    if esf == "sezione non individuata":
        if home.get("esito") == "trovata":
            via = home.get("via", "")
            mot = (home.get("link") or {}).get("motivo", "")
            he = son.get("home_errori") or []
            cau = ("errore di rete sulla home dell'ente (carico) e ricerca ripiegata sul sito del fornitore del file L.190"
                   if he and he[0] != "home letta, nessun link" else
                   "JS: menu generato via JavaScript" if "JavaScript" in via else
                   "redirect: home con meta refresh, JavaScript o frameset" if any(p.get("rimando") for p in home.get("passi", [])) else
                   "regola troppo rigida: testo del link solo in alt/title/aria-label (banner, icona)" if "alt" in mot else
                   "regola troppo rigida: testo o indirizzo del link non previsti" if mot else "la home è il portale")
            out.append(("sezione non individuata falsa", cau))
        elif home.get("esito") == "home non leggibile":
            out.append(("sezione non individuata", f"home oggi non leggibile ({home.get('errore_home', '')[:50]})"))
        else:
            out.append(("sezione non individuata", "concorda: nessun link nemmeno nel DOM renderizzato"))
    if esf == "accessibile" and es2 == "irraggiungibile":
        out.append(("regressione", "blocco per IP del datacenter comparso dopo la beta (TCP accettato, nessuna risposta HTTP; "
                    "dal portatile risponde): hosting Boxxapps/Halley" if k.get("meccanismo") == "TCP accettato, nessuna risposta HTTP"
                    else f"sito oggi non raggiungibile ({(k.get('dettaglio') or '')[:60]})"))
    # caratterizzazione
    car = r.get("_car")
    if car:
        if not (car.get("via_anac") and car.get("via_home")):
            out.append(("vie ANAC/home", "bug di codice: denominatore con enti senza una delle due vie"))
        else:
            an = i.get("browser-ua") or i.get("playwright") or {}
            hs = m.get("home_sezione") or {}
            if not hs and m.get("at_via") == "anac" and not home.get("url"):
                hs = {}
            conf = trova.confronta_vie(an.get("finale") or "", hs.get("finale") or home.get("url", ""), an.get("titolo") or "",
                                       hs.get("titolo") or "", m.get("impronta_at", ""), hs.get("impronta", ""))
            if car.get("coincidono"):
                out.append(("vie ANAC/home", "concorda: coincidono"))
            elif conf == "non confrontabili":
                out.append(("vie ANAC/home", "non confrontabile oggi (una via non risponde)"))
            elif conf != "diverse":
                out.append(("vie ANAC/home", f"regola troppo rigida: confronto su URL non seguiti e normalizzazione esatta ({conf})"))
            else:
                out.append(("vie ANAC/home", "concorda: vie diverse"))
        if car.get("ricercabilita") == "ricerca assente":
            pagine = [i.get(x) or {} for x in ("chrome-uc", "playwright")]
            if not any(esito12._acc(pg) for pg in pagine if pg):
                out.append(("ricerca assente", "regola troppo rigida: ricerca valutata su una pagina di errore o di blocco "
                            f"({pagine[0].get('status') or pagine[1].get('status')} {(pagine[0].get('titolo') or pagine[1].get('titolo') or '')[:40]})"))
            else:
                pres = [trova.classifica_presenza_ricerca(pg.get("ricerca") or {}) for pg in pagine]
                p = next((x for x in pres if x not in ("assente", "non verificata")), pres[0])
                out.append(("ricerca assente", "regola troppo rigida: " + p if p not in ("assente", "non verificata")
                            else "concorda: nessun campo di ricerca" if p == "assente" else "non verificata"))
    # identità e UA
    bu, bb = i.get("browser-ua") or {}, i.get("browser-ua-beta") or {}
    if bu.get("status") and bb.get("status") and (bu["status"] < 400) != (bb["status"] < 400):
        out.append(("User-Agent", f"UA della beta (Chrome/140.0) {bb['status']}, UA nuovo {bu['status']}"))
    v6 = i.get("browser-ua-ipv6")
    if v6 and not v6.get("status") and bu.get("status"):
        out.append(("IPv6", "IPv6 del server senza instradamento: la via IPv6 fallisce (curl/requests ripiegano su IPv4)"))
    if not out:
        out.append(("nessuna discrepanza" if es2 == esf else "discrepanza da esaminare", f"beta {esf} / 1.2.0 {es2}"))
    return out


def cmd_confronta(a):
    beta = leggi_beta(Path(a.beta_dir))
    camp = {r["cf"]: r for r in csv.DictReader((OUT / "campione.csv").open(encoding="utf-8"))}
    righe, cause = [], Counter()
    for cf, c in camp.items():
        p = MIS / f"{cf}.json"
        if not p.exists():
            continue
        m = json.loads(p.read_text(encoding="utf-8"))
        k = esito12.classifica(m) if "errore_strumento" not in m else {"esito": "errore dello strumento"}
        r = beta[cf]
        cc = causa(r, m, k)
        for prob, cau in cc:
            cause[(prob, cau)] += 1
        i = m.get("identita") or {}
        righe.append({"cf": cf, "strati": c["strati"], "host": c["host"], "esito_sonda_beta": r.get("esito_sonda") or r["esito"],
                      "esito_beta": r["esito"], "conferma_beta": r.get("conferma_blocco", ""), "esito_1_2": k.get("esito"),
                      "dettaglio_1_2": (k.get("dettaglio") or "")[:200], "meccanismo_1_2": k.get("meccanismo", ""),
                      "via_browser_normale": k.get("via_browser_normale", ""),
                      **{f"stato_{x}": (i.get(x) or {}).get("status", "") for x in ("bot", "browser-ua", "browser-ua-beta", "playwright", "chrome-uc")},
                      "home": (m.get("home") or {}).get("esito", ""), "at_url": m.get("at_url", ""),
                      "cause": " | ".join(f"{p}: {c2}" for p, c2 in cc)})
    with (OUT / "confronto.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(righe[0]))
        w.writeheader()
        w.writerows(righe)
    # popolazione: difetti che si contano direttamente sui dati della beta (senza rimisurare)
    pop = Counter()
    for r in beta.values():
        det = ((r.get("_sonda") or {}).get("dettaglio_esito") or "")
        es1 = r.get("esito_sonda") or r["esito"]
        if r.get("conferma_blocco") == "non riprodotto":
            pop["non riprodotto: totale"] += 1
            if r["esito"] != "accessibile":
                pop[f"non riprodotto ma esito finale «{r['esito']}» (etichetta senza senso)"] += 1
        if es1 == "bloccato da WAF/anti-bot" and "respinto (tls" in det:
            pop["WAF della sonda per errore TLS del bot"] += 1
        if es1 == "bloccato da WAF/anti-bot" and re.search(r"respinto \((connessione|timeout)", det):
            pop["WAF della sonda per errore di rete del bot"] += 1
        if es1 == "bloccato da WAF/anti-bot" and det.startswith("HTTP 403/403"):
            pop["WAF della sonda per 403/403 senza firma"] += 1
        if "HTTP 509" in det:
            pop["HTTP 509 (limite di traffico) nel dettaglio"] += 1
        if "RemoteDisconnected" in det:
            pop["RemoteDisconnected nel dettaglio"] += 1
        if "sigeg.giustizia.it" in (r.get("at_url") or ""):
            pop["enti su sigeg.giustizia.it"] += 1
        if re.search(r"(connessione|dns|timeout): HTTPS?ConnectionPool", det) and not re.search(r"Errno|NameResolution|timed out|Remote|reset|refused", det):
            pop["errore di rete troncato a 200 caratteri (causa illeggibile)"] += 1
        son_ = r.get("_sonda") or {}
        if (r["esito"] == "sezione non individuata" and len(son_.get("richieste") or []) >= 2
                and (son_.get("home_errori") or ["x"])[0] != "home letta, nessun link"):
            pop["sezione non individuata: home dell'ente in errore, cercata sul sito del fornitore del file L.190"] += 1
        if not (r.get("sito_ipa") or "").strip() and not (r.get("at_provenienza") or "").startswith("anac") and r["esito"] != "accessibile":
            pop["senza sito IndicePA né URL ANAC: esito dedotto dalla radice dell'host L.190"] += 1
        if r["esito"] == "irraggiungibile" and "sigeg.giustizia.it" in (r.get("url_l190") or ""):
            pop["irraggiungibili su sigeg.giustizia.it (tribunali: host del file L.190)"] += 1
        car = r.get("_car")
        if car:
            pop["caratterizzati"] += 1
            if car.get("via_anac") and car.get("via_home"):
                pop["caratterizzati con entrambe le vie"] += 1
            if car.get("ricercabilita") == "ricerca assente":
                pop["ricerca assente"] += 1
    rip = {"generato": adesso(), "campione": len(righe),
           "cause_campione": [{"problema": p, "causa": c2, "casi": n} for (p, c2), n in cause.most_common()],
           "popolazione_beta": dict(pop.most_common()),
           "esiti_beta_vs_1_2": Counter(f"{x['esito_beta']} -> {x['esito_1_2']}" for x in righe).most_common(),
           "via_browser_normale": Counter(x["via_browser_normale"] for x in righe).most_common()}
    (OUT / "cause.json").write_text(json.dumps(rip, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(rip, ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comando", choices=["campione", "misura", "confronta", "pilota"])
    ap.add_argument("--run", default="2026-11-pilota")
    ap.add_argument("--beta-dir", default=str(RADICE / "lavoro" / "beta"))
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--paralleli", type=int, default=6)
    ap.add_argument("--senza-uc", action="store_true")
    a = ap.parse_args()
    {"campione": cmd_campione, "misura": cmd_misura, "confronta": cmd_confronta, "pilota": cmd_pilota}[a.comando](a)



def cmd_pilota(a):
    """Beta contro 1.2.0 sugli enti del pilota: matrice degli esiti e conteggi per indizio -> diagnosi/pilota.json."""
    beta = leggi_beta(Path(a.beta_dir))
    p = RADICE / "pubblica" / "giri" / a.run / "enti.csv"
    nuovi = {r["cf"]: r for r in csv.DictReader(p.open(encoding="utf-8"))}
    cf = sorted(nuovi)
    def conta(f):
        return {"beta": sum(1 for c in cf if f(beta[c]["esito"])), "1.2.0": sum(1 for c in cf if f(nuovi[c]["esito"]))}
    out = {"generato": adesso(), "run": a.run, "enti": len(cf),
           "esiti_beta": Counter(beta[c]["esito"] for c in cf).most_common(),
           "esiti_1_2": Counter(nuovi[c]["esito"] for c in cf).most_common(),
           "matrice": Counter(f"{beta[c]['esito']} -> {nuovi[c]['esito']}" for c in cf).most_common(),
           "waf": conta(lambda e: e == "bloccato da WAF/anti-bot"),
           "irraggiungibili": conta(lambda e: e == "irraggiungibile"),
           "sezione_non_individuata": conta(lambda e: e == "sezione non individuata"),
           "violazioni_art9": conta(lambda e: e in ("bloccato da WAF/anti-bot", "bloccato da robots.txt", "noindex")),
           "conferma_1_2": Counter(nuovi[c]["conferma"].split(" (")[0] for c in cf if nuovi[c]["conferma"]).most_common(),
           "conferma_beta": Counter(beta[c].get("conferma_blocco") for c in cf if beta[c].get("conferma_blocco")).most_common(),
           "meccanismi_1_2": Counter(nuovi[c]["meccanismo"] for c in cf if nuovi[c]["meccanismo"]).most_common(),
           "via_browser_normale": Counter(nuovi[c]["via_browser_normale"] for c in cf if nuovi[c]["via_browser_normale"]).most_common(),
           "ricerca_1_2": Counter(nuovi[c]["ricerca"] for c in cf if nuovi[c]["ricerca"]).most_common()}
    (OUT / "pilota.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
