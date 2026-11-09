"""Genera un run FINTO ma realistico per disegnare e rivedere le dashboard (ROADMAP R1.1).

Le distribuzioni degli esiti vengono dal pilota 2026-11-pilota (223 enti, DIAGNOSI-BETA §Pilota),
riscalate; nomi, CIG e date sono inventati e marcati ovunque come DUMMY. Output: build/dummy/run.json.
Deterministico (seme fisso): stesso input, stesso output.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core import confidence  # noqa: E402

R = random.Random(20261105)

# quote dal pilota (223 enti, metodo 1.2.0) -> pesi
AT_OUTCOMES = [("accessibile", 78), ("irraggiungibile", 72), ("bloccato da robots.txt", 16),
               ("accesso negato a tutti i client", 14), ("url non valido", 13), ("tls invalido", 11),
               ("sezione non individuata", 10), ("noindex", 7), ("bloccato da WAF/anti-bot", 2)]
AT_STATUS = {  # stato aggregato per ente (SPECIFICA §5.4) derivato dall'esito
    "accessibile": "pienamente accessibile e indicizzabile",
    "bloccato da robots.txt": "accessibile ma non indicizzabile",
    "noindex": "accessibile ma non indicizzabile",
    "bloccato da WAF/anti-bot": "accessibile solo a browser",
    "accesso negato a tutti i client": "accessibile solo a browser",
    "irraggiungibile": "sezione assente o irraggiungibile",
    "tls invalido": "sezione assente o irraggiungibile",
    "sezione non individuata": "sezione introvabile dalla home",
    "url non valido": "sezione assente o irraggiungibile",
}
REGIONS = ["Lombardia", "Lazio", "Campania", "Sicilia", "Veneto", "Piemonte", "Puglia", "Emilia-Romagna",
           "Toscana", "Calabria", "Sardegna", "Liguria", "Marche", "Abruzzo", "Friuli-Venezia Giulia",
           "Trentino-Alto Adige", "Umbria", "Basilicata", "Molise", "Valle d'Aosta"]
CATEGORIES = ["Comune", "Istituto scolastico", "ASL/Azienda ospedaliera", "Università", "Regione",
              "Città metropolitana", "Camera di commercio", "Ente parco", "Ordine professionale", "Consorzio"]
PLATFORMS = [("Halley (zf/index.php)", 0.22), ("urbi/PAdigitale", 0.13), ("trasparenza-pa.net", 0.11),
             ("Spaggiari scuole", 0.10), ("portaleamministrazionetrasparente.it", 0.08),
             ("sito proprio (CMS vari)", 0.36)]
PVL_HOSTERS = ["appalti-platform.example (DUMMY)", "gare-telematiche.example (DUMMY)", "e-procurement.example (DUMMY)",
               "albofornitori.example (DUMMY)", "piattaforma-regionale.example (DUMMY)"]
VIOLATION_CLASSES = [  # (classe, norma breve, prodotto)
    ("link PVL mancante (C1)", "art. 88 c.1; del. 263 art. 6.2", "pvl"),
    ("link PVL irraggiungibile (C3)", "art. 27 c.3", "pvl"),
    ("link PVL generico, non all'atto (C5)", "del. 529/2025", "pvl"),
    ("documenti assenti al link (C6)", "art. 88 c.1; All. 1 del. 264", "pvl"),
    ("sezione AT non indicizzabile (robots/noindex)", "art. 9 c.1 d.lgs. 33/2013", "at"),
    ("sezione AT inaccessibile ai client automatici", "art. 9 c.1 d.lgs. 33/2013", "at"),
    ("sezione AT irraggiungibile o assente", "artt. 6-9 d.lgs. 33/2013", "at"),
    ("sezione AT introvabile dalla home", "linee guida AgID; art. 9", "at"),
]
MONTHS = ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]


def pick(pairs):
    tot = sum(w for _, w in pairs)
    x, acc = R.uniform(0, tot), 0
    for v, w in pairs:
        acc += w
        if x <= acc:
            return v
    return pairs[-1][0]


_WAF_SEEN = [0]


def at_signals(out: str) -> dict:
    """Segnali FINTI ma coerenti con l'esito, da cui confidence.level deriva il livello
    (confidence-0.1): la dashboard mostra il livello derivato, mai uno inventato a mano."""
    if out in ("irraggiungibile", "tls invalido", "url non valido"):
        return {"outcome": "unreachable" if out == "irraggiungibile" else "tls_error",
                "ko_days": R.choice([1, 1, 2, 3, 3, 4])}
    if out in ("bloccato da WAF/anti-bot", "accesso negato a tutti i client"):
        s = {"active_block": "blocked_waf_ip"}
        _WAF_SEEN[0] += 1
        if _WAF_SEEN[0] % 2:  # un blocco su due ha già il counter-check residenziale
            s["access_scope"] = "datacenter_blocked"
        return s
    if out == "sezione non individuata":
        return {"outcome": "not_found"} if R.random() < 0.5 else {"outcome": "accessible"}
    # accessibile / robots / noindex: lettura diretta; il secondo giro può essere maturato o no
    return {"outcome": "accessible",
            "confirmation": "confirmed" if R.random() < 0.7 else ""}


def pvl_by_confidence(c1: int, unreachable: int, generic: int) -> dict:
    """Ripartizione FINTA delle violazioni PVL per livello: i C5 campionati per modello sono
    inferiti (candidate), gli esiti di rete maturano con la regola dei 3 giorni."""
    t = confidence.tally(
        [{"outcome": "accessible", "confirmation": "confirmed"} for _ in range(c1)] +
        [{"outcome": "unreachable", "ko_days": R.choice([1, 2, 3, 4])} for _ in range(unreachable)] +
        [({"inferred": True} if R.random() < 0.3 else
          {"outcome": "accessible", "confirmation": R.choice(["confirmed", ""])}) for _ in range(generic)])
    return t


def entity(i: int) -> dict:
    cat = CATEGORIES[i % len(CATEGORIES)]
    name = f"{cat} di Esempio {i:02d} (DUMMY)"
    out = pick(AT_OUTCOMES)
    plat = pick(PLATFORMS)
    third = R.random() < 0.45
    res = [{"resource_id": f"r{i}a", "kind": "institutional_site", "host": f"www.esempio{i:02d}.example",
            "relation": "same_domain", "discovered_via": "manual", "outcome": "accessibile"},
           {"resource_id": f"r{i}b", "kind": "at_section",
            "host": f"trasparenza.fornitore{i % 7}.example" if third else f"www.esempio{i:02d}.example",
            "relation": "third_party" if third else "same_domain", "platform": plat,
            "discovered_via": "home_link", "outcome": out}]
    if R.random() < 0.5:
        res.append({"resource_id": f"r{i}c", "kind": "doc_host", "host": f"documenti.hoster{i % 5}.example",
                    "relation": "third_party", "discovered_via": "pvl_link",
                    "outcome": pick([("accessibile", 6), ("accesso negato a tutti i client", 2), ("irraggiungibile", 2)])})
    cigs = R.randint(0, 180) if cat != "Istituto scolastico" else R.randint(0, 25)
    c1 = round(cigs * R.uniform(0, 0.25))
    unreachable = round((cigs - c1) * R.uniform(0, 0.3))
    generic = round((cigs - c1 - unreachable) * R.uniform(0, 0.4))
    hist = []
    stato = AT_STATUS[out]
    for mth in MONTHS[:-1]:
        hist.append({"month": mth, "at_status": R.choice(list(set(AT_STATUS.values()))),
                     "pvl_violations": R.randint(0, max(1, c1 + unreachable + generic))})
    notices = []
    if stato != "pienamente accessibile e indicizzabile" and R.random() < 0.7:
        notices.append({"cycle": "2026-10", "kind": "at", "sent": "2026-10-12", "result":
                        R.choice(["nessuna risposta", "risposta interlocutoria", "corretto al ciclo successivo"])})
    if c1 + unreachable > 0 and R.random() < 0.6:
        notices.append({"cycle": "2026-10", "kind": "pvl", "sent": "2026-10-12", "result": "nessuna risposta"})
    sig = at_signals(out)
    return {"entity_id": f"9{i:010d}", "name": name, "category": cat,
            "region": REGIONS[i % len(REGIONS)], "platform": plat,
            "confidence": {"at": confidence.level(sig), "at_signals": sig,
                           "pvl": pvl_by_confidence(c1, unreachable, generic)},
            "at": {"outcome": out, "status": stato, "resources": res,
                   "search": R.choice(["campo visibile", "campo dietro un pulsante o un menu", "assente"]),
                   "paths_agree": R.choice(["coincidono", "stessa sezione", "diverse", "solo una via"])},
            "pvl": {"cigs": cigs, "c1_missing": c1, "unreachable": unreachable, "generic": generic,
                    "ok": max(0, cigs - c1 - unreachable - generic)},
            "rup": [{"display": f"Mario R. (DUMMY-{i})", "cigs": max(1, cigs // 3), "violations": R.randint(0, 5)}] if cigs else [],
            "history": hist, "notices": notices}


def main():
    ents = [entity(i) for i in range(1, 61)]
    plats = {}
    for name, _ in PLATFORMS:
        e = [x for x in ents if x["platform"] == name]
        bad = [x for x in e if x["at"]["status"] != "pienamente accessibile e indicizzabile"]
        plats[name] = {"entities": len(e), "blocked": len(bad),
                       "fixable_note": f"una correzione del gestore sbloccherebbe {len(bad)} enti in un colpo solo"}
    viol = {}
    for cls, norma, prod in VIOLATION_CLASSES:
        n = R.randint(4, 28)
        viol[cls] = {"norm": norma, "product": prod, "count": n,
                     "trend": [max(0, n + R.randint(-6, 6)) for _ in MONTHS]}
    changes = []
    for x in ents[:18]:
        changes.append({"entity_id": x["entity_id"], "name": x["name"],
                        "what": R.choice(["sezione AT tornata indicizzabile (robots corretto)",
                                          "link PVL corretti dopo la PEC di ottobre",
                                          "sezione AT migrata su dominio terzo",
                                          "nuovo blocco WAF comparso",
                                          "certificato TLS rinnovato, sezione di nuovo raggiungibile"]),
                        "direction": R.choice(["migliorato", "peggiorato"]), "month": "2026-11"})
    arts = [
        {"slug": "hoster-pvl-invalide", "title": "I 5 hoster con più link PVL invalidi (DUMMY)",
         "lead": "Cinque piattaforme concentrano la maggior parte dei link PVL irraggiungibili o generici: "
                 "correggere i modelli di URL del gestore sistemerebbe migliaia di CIG in un colpo solo.",
         "data": [{"hoster": h, "cigs_bad": R.randint(300, 4200)} for h in PVL_HOSTERS]},
        {"slug": "hoster-at-sbloccabili", "title": "Gli hoster AT che possono riaccendere più enti (DUMMY)",
         "lead": "Dove un solo fornitore ospita le sezioni di centinaia di enti, una correzione sola "
                 "(robots.txt, WAF, limiti per IP) le rimette visibili a motori, IA e client automatici insieme.",
         "data": [{"hoster": n, "entities_blocked": p["blocked"]} for n, p in plats.items()]},
    ]
    run = {"run_id": "2026-11-dummy", "dummy": True, "method_version": "1.2.1",
           "confidence_version": "confidence-0.1 (proposta)",
           "generated": "2026-11-05T23:00:00Z",
           "entities": ents, "platforms": plats, "violations": viol, "changes": changes,
           "articles": arts, "months": MONTHS}
    dest = ROOT / "build" / "dummy"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"scritto {dest / 'run.json'} ({len(ents)} enti finti)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
