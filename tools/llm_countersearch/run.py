"""Contro-ricerca con le LLM sui negativi AT e accesso civico (ticket docs/tickets/T-001-llm-countersearch.md).

Metodo llm-countersearch-0.1. Le LLM sono solo una pista: conta la verifica del nostro software sull'URL proposto.

    # come ubuntu (CDP del Chrome condiviso riservato a ubuntu e browser)
    cd /home/mxmap.it/visibilita-pa
    .venv/bin/python tools/llm_countersearch/run.py sample --run pilot-2026-12 --seed T-001-pilot --at 20 --foia 20
    .venv/bin/python tools/llm_countersearch/run.py ask    --run pilot-2026-12 --llms chatgpt,gemini,claude,mistral
    .venv/bin/python tools/llm_countersearch/run.py verify --run pilot-2026-12
    .venv/bin/python tools/llm_countersearch/run.py report --run pilot-2026-12

`ask` riprende da dove si era fermato; una domanda ogni `--gap` secondi (rotazione fra le LLM), si ferma da sola su
un login, un CAPTCHA o un limite della LLM (quella LLM salta il resto della sessione).
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from visibilita_pa.core import netguard  # noqa: E402

METHOD = "llm-countersearch-0.1"
SITE_METHOD = "llm-site-0.1"  # METODO «Sito istituzionale chiesto alle LLM»
WORK = ROOT / "lavoro" / "llm-countersearch"
DISCOVERY_DB = ROOT / "lavoro" / "at-discovery" / "discovery.sqlite"
FOIA_DB = ROOT / "lavoro" / "foia" / "runs" / "foia-2026-12" / "foia.sqlite"
AT_NEG = ("not_found_from_home", "found_not_linked", "captcha_challenge", "home_unreachable")
FOIA_NEG = ("foia_not_found", "foia_office_missing_candidate")
URL_RX = re.compile(r"https?://[^\s\"'<>()\[\]{}]+")

PROMPTS = {
    "at": ("Cerco l'indirizzo web esatto della sezione «Amministrazione trasparente» (d.lgs. 33/2013) di questo ente "
           "pubblico italiano: {name} (codice fiscale {cf}, sito istituzionale {home}). "
           "Rispondi solo con un JSON: {{\"at_url\": \"...\" oppure null, \"fonte\": \"come l'hai trovato\"}}. "
           "Se non lo trovi con certezza metti null: non inventare indirizzi."),
    "foia": ("Cerco la pagina web dell'accesso civico (d.lgs. 33/2013, art. 5) di questo ente pubblico italiano: "
             "{name} (codice fiscale {cf}, sito istituzionale {home}), cioè la pagina che indica a quale ufficio "
             "presentare la richiesta, con modalità e recapiti (email o PEC). "
             "Rispondi solo con un JSON: {{\"foia_url\": \"...\" oppure null, \"ufficio\": \"...\" oppure null, "
             "\"recapiti\": [\"...\"], \"fonte\": \"come l'hai trovato\"}}. "
             "Se non la trovi con certezza metti null: non inventare indirizzi."),
    # enti senza sito in IndicePA (Fabio, 7/12/2026: «725 senza sito chiedilo alle LLM nei browser»)
    "site": ("Cerco il sito web istituzionale ufficiale di questo ente pubblico italiano, che in IndicePA non ha un "
             "sito indicato: {name} (codice fiscale {cf}, {where}). Mi serve anche, se esiste, l'indirizzo esatto "
             "della sua sezione «Amministrazione trasparente» (d.lgs. 33/2013). "
             "Rispondi solo con un JSON: {{\"sito\": \"...\" oppure null, \"at_url\": \"...\" oppure null, "
             "\"fonte\": \"come l'hai trovato\"}}. Se non lo trovi con certezza metti null: non inventare indirizzi."),
}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect(run: str) -> sqlite3.Connection:
    d = WORK / run
    d.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(d / "countersearch.sqlite", timeout=60)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS cases(case_id TEXT PRIMARY KEY, pillar TEXT, entity_id TEXT, name TEXT, home_url TEXT,
        our_outcome TEXT, our_run TEXT, category TEXT, region TEXT, prompt TEXT, added TEXT);
    CREATE TABLE IF NOT EXISTS answers(case_id TEXT, llm TEXT, ts TEXT, ok INTEGER, answer TEXT, error TEXT,
        page_url TEXT, seconds REAL, urls TEXT, proposed_url TEXT, method TEXT, PRIMARY KEY(case_id, llm));
    CREATE TABLE IF NOT EXISTS threads(llm TEXT, pillar TEXT, url TEXT, updated TEXT, PRIMARY KEY(llm, pillar));
    CREATE TABLE IF NOT EXISTS checks(case_id TEXT, url TEXT, ts TEXT, verdict TEXT, detail TEXT,
        PRIMARY KEY(case_id, url));
    """)
    return c


def cmd_sample(a) -> int:
    rng = random.Random(a.seed)
    c = connect(a.run)
    d = sqlite3.connect(f"file:{DISCOVERY_DB}?mode=ro", uri=True)
    rows = d.execute(
        "SELECT s.entity_id, s.outcome, e.data FROM entity_status s JOIN entities e ON e.run=s.run AND "
        f"e.entity_id=s.entity_id WHERE s.run='full-2026-12' AND s.outcome IN ({','.join('?' * len(AT_NEG))}) "
        "ORDER BY s.entity_id", AT_NEG).fetchall()
    at = rng.sample(rows, min(a.at, len(rows)))
    f = sqlite3.connect(f"file:{FOIA_DB}?mode=ro", uri=True)
    frows = [(eid, json.loads(data)) for eid, data in f.execute("SELECT entity_id, data FROM results ORDER BY entity_id")]
    frows = [(eid, x) for eid, x in frows if x.get("outcome") in FOIA_NEG]
    fo = rng.sample(frows, min(a.foia, len(frows)))
    n = 0
    for eid, outc, data in at:
        e = json.loads(data)
        home = e.get("home_url") or ""
        c.execute("INSERT OR IGNORE INTO cases VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                  (f"at:{eid}", "at", eid, e.get("name", ""), home, outc, "full-2026-12", e.get("category", ""),
                   e.get("region", ""), PROMPTS["at"].format(name=e.get("name", ""), cf=eid, home=home or "non noto"),
                   now()))
        n += 1
    for eid, x in fo:
        home = x.get("start_url") or ""
        m = re.match(r"https?://[^/]+", home)
        home = m.group(0) if m else home
        c.execute("INSERT OR IGNORE INTO cases VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                  (f"foia:{eid}", "foia", eid, x.get("name", ""), home, x.get("outcome"), "foia-2026-12",
                   x.get("category", ""), x.get("region", ""),
                   PROMPTS["foia"].format(name=x.get("name", ""), cf=eid, home=home or "non noto"), now()))
        n += 1
    c.commit()
    print(f"{now()} campione {a.run} (seme {a.seed}): {n} casi ({len(at)} AT, {len(fo)} accesso civico)")
    return 0


def cmd_sample_nosite(a) -> int:
    """Enti senza sito in IndicePA ancora senza misura AT (esito `no_home_url` dell'imbuto, Monitor `at_not_measured`):
    tutti, non un campione. Il sito che le LLM propongono diventa un ingresso alternativo dell'imbuto (`export-sites`,
    poi `discovery alt-entries --extra-candidates`, fonte `llm_site`)."""
    import csv
    run = json.load(open(a.monitor_run, encoding="utf-8"))
    ipa = {r["Codice_fiscale_ente"]: r for r in csv.DictReader(open(a.ipa, encoding="utf-8"))}
    c = connect(a.run)
    n = 0
    for e in run["entities"]:
        at = e.get("at") or {}
        if at.get("status") != "at_not_measured" or e.get("expand") or \
                (at.get("discovery") or {}).get("outcome") != "no_home_url":
            continue
        r = ipa.get(e["entity_id"], {})
        where = ", ".join(x for x in (
            e.get("category", ""), " ".join(x for x in (r.get("Indirizzo", ""), r.get("CAP", "")) if x),
            e.get("region", ""), f"codice meccanografico {r['Codice_MIUR']}" if r.get("Codice_MIUR") else "") if x)
        c.execute("INSERT OR IGNORE INTO cases VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                  (f"site:{e['entity_id']}", "site", e["entity_id"], e.get("name", ""), "", "no_home_url",
                   at["discovery"].get("run", ""), e.get("category", ""), e.get("region", ""),
                   PROMPTS["site"].format(name=e.get("name", ""), cf=e["entity_id"], where=where), now()))
        n += 1
    c.commit()
    print(f"{now()} enti senza sito {a.run}: {n} casi")
    return 0


def cmd_sample_negatives(a) -> int:
    """Tutti i negativi AT ancora aperti (14/12, giro completo di T-001 dopo T-002): enti con un esito negativo
    dell'imbuto in un run qualsiasi e mai `found_from_home` in nessun run; escluse le prove e i casi già chiesti nei
    run indicati (`--skip-runs`). Dati dell'ente dall'ultimo run che lo ha misurato (sito alternativo compreso)."""
    d = sqlite3.connect(f"file:{DISCOVERY_DB}?mode=ro", uri=True)
    q = ("SELECT s.entity_id, s.outcome, s.run, e.data FROM entity_status s JOIN entities e ON e.run=s.run AND "
         "e.entity_id=s.entity_id WHERE s.run NOT LIKE '%test%' AND s.run NOT LIKE '%regress%' "
         "ORDER BY s.entity_id, s.rowid")
    last: dict[str, tuple] = {}
    found: set[str] = set()
    for eid, outc, run, data in d.execute(q):
        if outc == "found_from_home":
            found.add(eid)
        elif outc in AT_NEG:
            last[eid] = (outc, run, json.loads(data))
    skip: set[str] = set()
    for r in filter(None, a.skip_runs.split(",")):
        p = WORK / r / "countersearch.sqlite"
        if p.exists():
            skip |= {x for (x,) in sqlite3.connect(f"file:{p}?mode=ro", uri=True).execute(
                "SELECT entity_id FROM cases WHERE pillar='at'")}
    c = connect(a.run)
    n = 0
    for eid, (outc, run, e) in sorted(last.items()):
        if eid in found or eid in skip:
            continue
        home = e.get("home_url") or ""
        c.execute("INSERT OR IGNORE INTO cases VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                  (f"at:{eid}", "at", eid, e.get("name", ""), home, outc, run, e.get("category", ""),
                   e.get("region", ""), PROMPTS["at"].format(name=e.get("name", ""), cf=eid, home=home or "non noto"),
                   now()))
        n += 1
    c.commit()
    print(f"{now()} negativi AT aperti {a.run}: {n} casi ({len(found & set(last))} poi trovati esclusi, "
          f"{len(skip & set(last))} già chiesti esclusi)")
    return 0


def cmd_export_sites(a) -> int:
    """Candidati per `discovery alt-entries --extra-candidates`: per ogni ente, i siti (e le sezioni) proposti dalle
    LLM, nell'ordine delle risposte. Solo una pista: vale la validazione dell'imbuto, prova del titolare compresa."""
    import csv
    c = connect(a.run)
    rows = c.execute("SELECT c.entity_id, a.llm, a.answer FROM answers a JOIN cases c ON c.case_id=a.case_id "
                     "WHERE c.pillar='site' AND a.ok=1 ORDER BY c.entity_id, a.ts").fetchall()
    out, seen = [], set()
    for eid, llm, ans in rows:
        for key in ("sito", "at_url"):
            # la home dell'host proposto: l'imbuto parte sempre da una home (la sezione proposta la verifica `verify`)
            m = re.match(r"https?://([^/?#]+)", json_value(ans, key))
            u = f"https://{m.group(1).lower()}/" if m else ""
            if u and (eid, u) not in seen:
                seen.add((eid, u))
                out.append({"entity_id": eid, "url": u, "source": "llm_site", "detail": f"{llm}:{key}"})
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["entity_id", "url", "source", "detail"])
        w.writeheader()
        w.writerows(out)
    print(f"{now()} {len(out)} candidati per {len({r['entity_id'] for r in out})} enti -> {a.out}")
    return 0


def parse(answer: str, pillar: str) -> tuple[list[str], str]:
    urls = []
    for u in URL_RX.findall(answer or ""):
        u = u.rstrip(".,;:»")
        if not any(x in u for x in ("chatgpt.com", "openai.com", "google.com/search", "gemini.google", "claude.ai",
                                    "mistral.ai", "grok.com", "x.ai", "qwen.ai", "kimi.ai", "z.ai")):
            urls.append(u)
    keys = {"at": ("at_url",), "foia": ("foia_url",), "site": ("at_url", "sito")}[pillar]
    proposed = ""
    for key in keys:  # «site»: la sezione se c'è, altrimenti il sito
        proposed = json_value(answer, key)
        if proposed:
            break
    return list(dict.fromkeys(urls)), proposed


def json_value(answer: str, key: str) -> str:
    """Valore URL di una chiave del JSON della risposta. Le interfacce spezzano il valore con a capo e a volte
    tolgono lo schema (Grok: "\nsabbioneta.e-pal.it/L190")."""
    m = re.search(r'["“”]%s["“”]\s*:\s*["“”]([^"“”]+)["“”]' % key, answer or "")
    if not m:
        return ""
    v = re.sub(r"\s+", "", m.group(1)).rstrip(".,;")
    if v and v.lower() not in ("null", "none") and not v.startswith("http") and re.match(r"[\w.-]+\.[a-z]{2,}(/|$)", v):
        v = "https://" + v
    return v if v.startswith("http") else ""


def cmd_reparse(a) -> int:
    """Rifà l'estrazione degli URL dalle risposte salvate (dopo una correzione di `parse`)."""
    c = connect(a.run)
    n = 0
    for cid, llm, ans, pillar in c.execute("SELECT a.case_id, a.llm, a.answer, c.pillar FROM answers a JOIN cases c "
                                           "ON c.case_id=a.case_id").fetchall():
        urls, proposed = parse(ans, pillar)
        c.execute("UPDATE answers SET urls=?, proposed_url=? WHERE case_id=? AND llm=?",
                  (json.dumps(urls), proposed, cid, llm))
        n += 1
    c.commit()
    print(f"{now()} riletti {n} risposte")
    return 0


def cmd_ask(a) -> int:
    from playwright.sync_api import sync_playwright

    from browser_llm import CDP, KEEP_THREAD, ask
    c = connect(a.run)
    llms = a.llms.split(",")
    done = {(cid, llm) for cid, llm in c.execute("SELECT case_id, llm FROM answers WHERE ok=1 OR error NOT LIKE '%Error%'")}
    cases = c.execute("SELECT case_id, pillar, prompt FROM cases ORDER BY case_id").fetchall()
    if a.pillar:
        cases = [x for x in cases if x[1] == a.pillar]
    if a.one_per_case:
        # una sola LLM per caso, a rotazione (seconda passata: `--retry-missing` sui casi senza proposta)
        answered = {cid for cid, in c.execute("SELECT case_id FROM answers WHERE proposed_url != ''")}
        asked = {}
        for cid, llm in c.execute("SELECT case_id, llm FROM answers"):
            asked.setdefault(cid, set()).add(llm)
        todo = []
        for i, (cid, p, pr) in enumerate(cases):
            if a.retry_missing:
                if cid in answered:
                    continue
                free = [x for x in llms if x not in asked.get(cid, set())]
                if free:
                    todo.append((cid, p, pr, free[i % len(free)]))
            elif cid not in asked:
                todo.append((cid, p, pr, llms[i % len(llms)]))
    else:
        todo = [(cid, p, pr, llm) for cid, p, pr in cases for llm in llms if (cid, llm) not in done]
    blocked: set[str] = set()
    print(f"{now()} ask {a.run}: {len(todo)} domande da fare su {llms}, una ogni {a.gap} s", flush=True)
    with sync_playwright() as pw:
        br = pw.chromium.connect_over_cdp(CDP)
        ctx = br.contexts[0]
        n = 0
        # rotazione: una LLM diversa a ogni domanda, così ognuna riceve una domanda ogni len(llms)*gap secondi
        todo.sort(key=lambda t: (t[0], llms.index(t[3])))
        by_llm = {llm: [t for t in todo if t[3] == llm] for llm in llms}
        while any(by_llm.values()):
            for llm in llms:
                if not by_llm[llm] or llm in blocked:
                    by_llm[llm] = [] if llm in blocked else by_llm[llm]
                    continue
                cid, pillar, prompt, _ = by_llm[llm].pop(0)
                thread = ""
                if llm in KEEP_THREAD:
                    row = c.execute("SELECT url FROM threads WHERE llm=? AND pillar=?", (llm, pillar)).fetchone()
                    thread = row[0] if row else ""
                    prompt = ("Nuova domanda, indipendente dalle precedenti di questa conversazione (altro ente): "
                              + prompt) if thread else prompt
                r = ask(ctx, llm, prompt, start_url=thread)
                if llm in KEEP_THREAD and r.get("url"):
                    c.execute("INSERT OR REPLACE INTO threads VALUES (?,?,?,?)", (llm, pillar, r["url"].split("?")[0], now()))
                urls, proposed = parse(r["answer"], pillar)
                c.execute("INSERT OR REPLACE INTO answers VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                          (cid, llm, now(), int(r["ok"]), r["answer"], r["error"], r["url"], r["seconds"],
                           json.dumps(urls), proposed, METHOD))
                c.commit()
                n += 1
                print(f"{now()} {n}/{len(todo)} {llm} {cid} ok={int(r['ok'])} pulizia={r.get('cleanup')} proposto={proposed or '-'} "
                      f"{r['error'][:80]}",
                      flush=True)
                if r.get("cleanup") not in ("deleted", "temporary", "not_ours", "kept_thread", "absent"):
                    blocked.add(llm)  # una chat che non si riesce a cancellare: quella LLM si ferma
                    print(f"{now()} {llm} fermata: pulizia {r.get('cleanup')}", flush=True)
                if r["error"] and not r["error"].startswith(("TimeoutError", "Error")):
                    blocked.add(llm)
                    print(f"{now()} {llm} fermata per la sessione: {r['error'][:80]}", flush=True)
                if a.limit and n >= a.limit:
                    return 0
                time.sleep(a.gap)
    return 0


def _verify_at(url: str, home: str) -> tuple[str, dict]:
    from visibilita_pa.core.pacing import Pacer
    from visibilita_pa.products.at import discovery as D
    r, v = D._validate_static(url, Pacer(job="llm-countersearch"), home or url)
    if v.get("valid"):
        return "verified", {"final": r.get("finale") or url, "subsections": v.get("n_subsections")}
    acc = v.get("access") or ""
    if acc and acc not in ("dns", "no_address"):
        # bloccato o lento dal datacenter: si riprova da casa (tunnel residenziale), come L5
        html, final, rc = _home_fetch(url)
        if rc == 0 and html:
            vh = D.validate_landing(html, final, home or url)
            if vh.get("valid"):
                return "verified_from_home", {"final": final, "datacenter_access": acc,
                                              "subsections": vh.get("n_subsections")}
            return "rejected_from_home", {"datacenter_access": acc, "reasons": vh.get("reasons", [])[:5]}
        if rc == 6:
            return "hallucinated_or_dead", {"access": acc, "home_curl_rc": rc}
        return "unreachable", {"access": acc, "home_curl_rc": rc}
    if acc in ("dns", "no_address") or "resolve" in json.dumps(r).lower():
        return "hallucinated_or_dead", {"access": acc}
    return "rejected", {"reasons": v.get("reasons", [])[:5]}


HOME_ALLOWED = True  # --no-home: niente riprova da casa (fuori dalla finestra della linea di casa)


def _home_fetch(url: str) -> tuple[str, str, int]:
    """Pagina via il tunnel residenziale (socks5h, DNS da casa): (html, url finale, rc di curl). rc 99 = non provata."""
    import subprocess
    if not HOME_ALLOWED:
        return "", url, 99
    p = subprocess.run(["curl", *netguard.PROTO_ARGS, "-s", "-L", "-m", "45", "--socks5-hostname", "127.0.0.1:1080", "-A",
                        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36",
                        "-w", "\n%{url_effective}", url], capture_output=True)
    if p.returncode != 0:
        return "", url, p.returncode
    body, _, final = p.stdout.decode("utf-8", "replace").rpartition("\n")
    if netguard.url_interno(final.strip()):
        return "", url, 7
    return body, final.strip() or url, 0


def _verify_foia(url: str) -> tuple[str, dict]:
    import subprocess

    from visibilita_pa.products.foia import rules as R
    p = subprocess.run(["curl", *netguard.PROTO_ARGS, "-s", "-L", "-m", "40", "-A",
                        "Mozilla/5.0 (compatible; visibilita-pa)", "-w", "\n%{remote_ip}", url], capture_output=True)
    body, _, ip = p.stdout.rpartition(b"\n")
    if netguard.ip_non_pubblico(ip.decode("ascii", "replace")):
        return "rejected", {"reasons": [netguard.NON_PUBLIC]}
    via = "datacenter"
    if p.returncode != 0:
        html, url2, rc = _home_fetch(url)  # bloccato dal datacenter: si riprova da casa
        if rc != 0:
            return ("hallucinated_or_dead" if 6 in (p.returncode, rc) else "unreachable"), {
                "curl_rc": p.returncode, "home_curl_rc": rc}
        via, url = "home", url2
    else:
        html = body.decode("utf-8", "replace")
    facts = R.page_facts(html, url)
    out, missing = R.outcome(True, True, facts)
    suffix = "_from_home" if via == "home" else ""
    return ("verified" if out == R.COMPLIANT else "rejected") + suffix, {
        "outcome": out, "missing": missing, "office": facts.get("office_name", "")[:120]}


def cmd_verify(a) -> int:
    global HOME_ALLOWED
    HOME_ALLOWED = not a.no_home
    c = connect(a.run)
    rows = c.execute("SELECT a.case_id, a.proposed_url, c.pillar, c.home_url FROM answers a JOIN cases c "
                     "ON c.case_id=a.case_id WHERE a.proposed_url != ''").fetchall()
    seen = {(cid, u) for cid, u in c.execute("SELECT case_id, url FROM checks")}
    redo = {cid for cid, in c.execute("SELECT case_id FROM checks WHERE verdict='unreachable'")}
    for cid, url, pillar, home in rows:
        if (cid, url) in seen and not (a.redo_unreachable and cid in redo):
            continue
        try:
            verdict, detail = _verify_at(url, home) if pillar == "at" else _verify_foia(url)
        except Exception as exc:  # noqa: BLE001
            verdict, detail = "error", {"error": f"{type(exc).__name__}: {exc}"[:200]}
        c.execute("INSERT OR REPLACE INTO checks VALUES (?,?,?,?,?)", (cid, url, now(), verdict, json.dumps(detail)))
        c.commit()
        seen.add((cid, url))
        print(f"{now()} {cid} {verdict} {url}", flush=True)
        time.sleep(5)
    return 0


def cmd_report(a) -> int:
    c = connect(a.run)
    print("risposte per LLM (ok / con URL proposto / totale):")
    for llm, n, ok, prop in c.execute("SELECT llm, count(*), sum(ok), sum(proposed_url!='') FROM answers GROUP BY llm"):
        print(f"  {llm}: {ok} / {prop} / {n}")
    print("verifiche:")
    for p, v, n in c.execute("SELECT c.pillar, k.verdict, count(*) FROM checks k JOIN cases c ON c.case_id=k.case_id "
                             "GROUP BY 1, 2 ORDER BY 1, 3 DESC"):
        print(f"  {p} {v}: {n}")
    print("casi con almeno un URL verificato (piste per la diagnosi):")
    for cid, oo, url in c.execute("SELECT c.case_id, c.our_outcome, k.url FROM checks k JOIN cases c "
                                  "ON c.case_id=k.case_id WHERE k.verdict LIKE 'verified%' ORDER BY 1"):
        print(f"  {cid} (nostro esito {oo}): {url}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--run", required=True)
    s.add_argument("--seed", required=True)
    s.add_argument("--at", type=int, default=20)
    s.add_argument("--foia", type=int, default=20)
    s = sub.add_parser("ask")
    s.add_argument("--run", required=True)
    s.add_argument("--llms", default="chatgpt,claude,mistral")
    s.add_argument("--gap", type=int, default=90, help="secondi fra due domande (a rotazione fra le LLM)")
    s.add_argument("--limit", type=int, default=0)
    s.add_argument("--pillar", default="", help="solo i casi di questo tipo (at, foia, site)")
    s.add_argument("--one-per-case", action="store_true", help="una sola LLM per caso, a rotazione")
    s.add_argument("--retry-missing", action="store_true",
                   help="con --one-per-case: i casi senza proposta a una LLM non ancora usata")
    s = sub.add_parser("sample-nosite")
    s.add_argument("--run", required=True)
    s.add_argument("--monitor-run", type=Path, default=ROOT / "build" / "real" / "run.json")
    s.add_argument("--ipa", type=Path, default=ROOT / "lavoro" / "ipa" / "enti-2026-11-11.csv")
    s = sub.add_parser("sample-negatives")
    s.add_argument("--run", required=True)
    s.add_argument("--skip-runs", default="pilot-2026-12", help="run della contro-ricerca i cui casi AT si saltano")
    s = sub.add_parser("export-sites")
    s.add_argument("--run", required=True)
    s.add_argument("--out", type=Path, required=True)
    for name in ("verify", "report", "reparse"):
        s = sub.add_parser(name)
        s.add_argument("--run", required=True)
        if name == "verify":
            s.add_argument("--no-home", action="store_true", help="niente riprova da casa (fuori finestra)")
            s.add_argument("--redo-unreachable", action="store_true", help="riprova gli URL rimasti irraggiungibili")
    a = ap.parse_args(argv)
    return {"sample": cmd_sample, "ask": cmd_ask, "verify": cmd_verify, "report": cmd_report,
            "reparse": cmd_reparse,
            "sample-nosite": cmd_sample_nosite, "sample-negatives": cmd_sample_negatives, "export-sites": cmd_export_sites}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
