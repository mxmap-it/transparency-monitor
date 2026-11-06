"""Estrazione del RUP dal testo degli atti (prototipo, fonte (b) di PIANO.md §RUP).

Fonti del testo:
  * testi già estratti da analisi-spesa-ict (`dati/atti/atti*.jsonl` + `dati/atti/testi/<sha256>.txt`);
  * PDF scaricati dal link PVL `documenti_di_gara_link` (solo link diretti a .pdf), uno per CIG,
    ≥ 5 s fra richieste allo stesso host, niente CAPTCHA/login; blob content-addressed in `lavoro/rup-extraction/blobs/`.

Passi: regex (alta/media confidenza) → LLM via `claude -p` solo per gli incerti → aggregati.
I nomi completi restano in `lavoro/` (non pubblico); in `esiti/` solo aggregati.

Perimetro (Fabio, 6/11/2026): il RUP serve SOLO per i CIG da notificare. `notify-list` genera, a ogni ciclo di
notifica, l'elenco dei CIG con violazione (livello 0: C1_no_link, C1bis_no_pvl_notice; livello 1: KO confermati)
da allegare all'accesso civico ANAC; `report` misura la copertura su quel sottoinsieme.

CLI:
  python -m visibilita_pa.products.pvl.rup notify-list --cycle 2026-11 [--level1-db F]
  python -m visibilita_pa.products.pvl.rup sample  --link-csv F --n 450
  python -m visibilita_pa.products.pvl.rup fetch
  python -m visibilita_pa.products.pvl.rup extract --atti-dir D [--llm-max 150]
  python -m visibilita_pa.products.pvl.rup report
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import subprocess
import time
import urllib.parse
from collections import Counter
from pathlib import Path

WORK = Path("lavoro/rup-extraction")
OUT = Path("esiti/rup-extraction")
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36 "
      "(+https://github.com/mxmap-it/monitoraggio-pvl-e-amministrazione-trasparente)")
EXTRACTOR_VERSION = "rup-regex-0.1"

# Etichetta del ruolo: R.U.P., RUP, Responsabile Unico del Progetto/Procedimento, Responsabile del procedimento.
LABEL = re.compile(
    r"(?:\bR\.\s?U\.\s?P\.?|\bRUP\b|Responsabile\s+[Uu]nico\s+del(?:l[ao'])?\s*(?:Progetto|Procedimento)"
    r"|Responsabile\s+del\s+[Pp]rocedimento)",
    re.IGNORECASE,
)
TITLE = r"(?:(?:dott|dr|ing|arch|geom|avv|prof|rag|sig|p\.?\s?i|ins)\.?(?:ssa|ra)?\.?\s+)"
CONNECT = re.compile(
    r"^[\s\-–:,.()\"'«»]*(?:(?:\(?R\.?U\.?P\.?\)?|ai\s+sensi[^,:;]{0,60}|individuat[oa]|nominat[oa]|designat[oa]|"
    r"è|e'|il|la|nella\s+persona\s+del(?:la)?|in\s+persona\s+del(?:la)?|per\s+la\s+presente\s+procedura|"
    r"della\s+(?:presente\s+)?procedura|del\s+presente\s+(?:appalto|affidamento)|incaricat[oa]|quale|"
    r"[:\-–,])\s*){0,6}",
    re.IGNORECASE,
)
NAME_TOKEN = r"(?:[A-ZÀ-Ý][a-zà-ÿ']+|[A-ZÀ-Ý]{2,}|[A-Z]\.)"
NAME = re.compile(rf"^\s*{TITLE}?\s*({NAME_TOKEN}(?:[ \t]+(?:de|di|del|della|De|Di|Del|Della|DE|DI|D')?[ \t]*{NAME_TOKEN}){{1,3}})")
STOP = {
    "Responsabile", "Unico", "Progetto", "Procedimento", "Comune", "Ufficio", "Servizio", "Settore", "Area",
    "Direttore", "Dirigente", "Codice", "Decreto", "Legislativo", "Art", "Ente", "Stazione", "Appaltante", "Il",
    "La", "Lo", "Della", "Del", "Determina", "Determinazione", "Funzionario", "Istruttore", "Ai", "Sensi", "Per",
    "Gara", "Lotto", "Cig", "CIG", "RUP", "Dott", "Ing", "Sig", "Che", "In", "Data", "Firma", "Firmato",
    "Digitalmente", "Allegato", "Oggetto", "Provincia", "Regione", "Azienda", "Sanitaria", "Locale", "Università",
    "Amministrazione", "Pubblica", "Repubblica", "Italiana", "Generale", "Tecnico", "Amministrativo", "Nominato",
    "Pec", "Email", "Tel", "Telefono", "Via", "Piazza", "Signor", "Signora", "Lavori", "Servizi", "Forniture", "Pubblici", "Gare", "Contratti", "Dottor", "Dottoressa", "Geometra",
}


def _canon(tok: str) -> str:
    return tok.strip(".'").capitalize()


def find_candidates(text: str) -> list[dict]:
    """Restituisce i candidati (nome, citazione, offset, confidenza) trovati dopo un'etichetta RUP."""
    out = []
    for m in LABEL.finditer(text):
        tail = text[m.end(): m.end() + 220]
        c = CONNECT.match(tail)
        rest = tail[c.end():] if c else tail
        n = NAME.match(rest)
        quote = text[max(0, m.start() - 40): m.end() + 160].replace("\n", " ")
        if not n:
            out.append({"name": None, "quote": quote, "offset": m.start(), "confidence": "none"})
            continue
        toks = [t for t in re.split(r"\s+", n.group(1)) if t]
        good = [t for t in toks if _canon(t) not in STOP and len(t.strip(".")) > 1]
        if len(good) < 2:
            out.append({"name": None, "quote": quote, "offset": m.start(), "confidence": "none"})
            continue
        dist = (c.end() if c else 0) + n.start(1)
        titled = re.match(rf"\s*{TITLE}", rest, re.IGNORECASE) is not None
        conf = "high" if (titled or dist <= 25) else "medium"
        out.append({"name": " ".join(_canon(t) for t in good), "quote": quote, "offset": m.start(),
                    "confidence": conf})
    return out


def decide(text: str) -> dict:
    """Esito per documento: nome più frequente fra i candidati, confidenza combinata."""
    cands = find_candidates(text)
    named = [c for c in cands if c["name"]]
    if not cands:
        return {"status": "no_label", "candidates": 0}
    if not named:
        return {"status": "uncertain", "candidates": len(cands), "quote": cands[0]["quote"]}
    cnt = Counter(c["name"] for c in named)
    best, k = cnt.most_common(1)[0]
    first = next(c for c in named if c["name"] == best)
    high = any(c["confidence"] == "high" for c in named if c["name"] == best)
    conflict = len(cnt) > 1 and cnt.most_common(2)[1][1] == k
    conf = "high" if high and not conflict else ("medium" if not conflict else "uncertain")
    return {"status": "found" if conf != "uncertain" else "uncertain", "name": best, "confidence": conf,
            "quote": first["quote"], "offset": first["offset"], "candidates": len(cands), "distinct_names": len(cnt)}


def page_of(text: str, offset: int) -> int:
    return text.count("\f", 0, offset) + 1


def public_name(name: str) -> str:
    """Nome + iniziale del cognome (regola README per le pagine pubbliche)."""
    parts = name.split()
    return f"{parts[0]} {parts[-1][0]}." if len(parts) > 1 else parts[0]


# ---------------------------------------------------------------- campione e scaricamento

def cmd_sample(a):
    import csv
    WORK.mkdir(parents=True, exist_ok=True)
    rows = {}
    with open(a.link_csv, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            u = (r.get("documenti_di_gara_link") or "").strip()
            if u.lower().endswith(".pdf") and r["cig"] not in rows:
                rows[r["cig"]] = {"cig": r["cig"], "cf_sa": r.get("cf_sa"), "url": u}
    rnd = random.Random(20261106)
    # al massimo 3 CIG per host, per non pesare su poche piattaforme
    allr = list(rows.values())
    rnd.shuffle(allr)
    per_host, pick = Counter(), []
    for r in allr:
        h = urllib.parse.urlsplit(r["url"]).hostname or ""
        if per_host[h] < 3:
            per_host[h] += 1
            pick.append(r)
        if len(pick) >= a.n:
            break
    with open(WORK / "sample.jsonl", "w", encoding="utf-8") as f:
        for r in pick:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"campione: {len(pick)} CIG su {len(rows)} con link PDF diretto, {len(per_host)} host")


def cmd_fetch(a):
    import requests
    blobs = WORK / "blobs"
    blobs.mkdir(parents=True, exist_ok=True)
    done = set()
    log = WORK / "fetch.jsonl"
    if log.exists():
        done = {json.loads(l)["cig"] for l in log.open(encoding="utf-8")}
    last: dict[str, float] = {}
    s = requests.Session()
    s.headers["User-Agent"] = UA
    with log.open("a", encoding="utf-8") as lf:
        for line in (WORK / "sample.jsonl").open(encoding="utf-8"):
            r = json.loads(line)
            if r["cig"] in done:
                continue
            h = urllib.parse.urlsplit(r["url"]).hostname or ""
            wait = 5.5 - (time.time() - last.get(h, 0))
            if wait > 0:
                time.sleep(wait)
            rec = {"cig": r["cig"], "url": r["url"], "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            try:
                resp = s.get(r["url"], timeout=40, allow_redirects=True)
                body = resp.content[: 40 * 1024 * 1024]
                rec |= {"http": resp.status_code, "mime": resp.headers.get("content-type", ""), "bytes": len(body)}
                if resp.status_code == 200 and body[:5] == b"%PDF-":
                    sha = hashlib.sha256(body).hexdigest()
                    p = blobs / f"{sha}.pdf"
                    if not p.exists():
                        p.write_bytes(body)
                    rec["sha256"] = sha
                else:
                    rec["error"] = "not_pdf"
            except Exception as e:  # noqa: BLE001 - registriamo e andiamo avanti
                rec["error"] = type(e).__name__
            last[h] = time.time()
            lf.write(json.dumps(rec, ensure_ascii=False) + "\n")
            lf.flush()


def pdf_text(p: Path) -> str:
    t = p.with_suffix(".txt")
    if not t.exists():
        subprocess.run(["pdftotext", "-layout", "-l", "40", str(p), str(t)], check=False, timeout=120,
                       capture_output=True)
    return t.read_text(encoding="utf-8", errors="replace") if t.exists() else ""


# ---------------------------------------------------------------- estrazione

def iter_documents(atti_dir: Path | None):
    """(cig, sha256, url, text, origine) per tutti i documenti disponibili."""
    if atti_dir:
        for fn in ("atti.jsonl", "atti-server.jsonl"):
            p = atti_dir / fn
            if not p.exists():
                continue
            for l in p.open(encoding="utf-8"):
                d = json.loads(l)
                sha = d.get("sha256")
                t = atti_dir / "testi" / f"{sha}.txt"
                if sha and t.exists():
                    yield d["cig"], sha, d.get("url"), t.read_text(encoding="utf-8", errors="replace"), "atti-spesaict"
    log = WORK / "fetch.jsonl"
    if log.exists():
        for l in log.open(encoding="utf-8"):
            d = json.loads(l)
            if d.get("sha256"):
                yield d["cig"], d["sha256"], d["url"], pdf_text(WORK / "blobs" / f"{d['sha256']}.pdf"), "pvl-pdf"


LLM_PROMPT = (
    "Dal brano di un atto di gara italiano estrai il nominativo del RUP (Responsabile Unico del Progetto o del "
    "Procedimento). Rispondi SOLO con JSON {\"name\": \"Nome Cognome\" oppure null, \"quote\": \"frase esatta\"}. "
    "Se il nominativo non è scritto nel brano, name=null. Non inventare.\n\nBRANO:\n"
)


def llm_extract(snippet: str) -> dict | None:
    try:
        r = subprocess.run(["claude", "-p", "--model", "haiku", LLM_PROMPT + snippet[:3000]],
                           capture_output=True, text=True, timeout=180)
        m = re.search(r"\{.*\}", r.stdout, re.S)
        return json.loads(m.group(0)) if m else None
    except Exception:  # noqa: BLE001
        return None


def cmd_extract(a):
    atti = Path(a.atti_dir) if a.atti_dir else None
    res_path = WORK / "results.jsonl"
    prev = {}
    if res_path.exists():
        for l in res_path.open(encoding="utf-8"):
            d = json.loads(l)
            prev[(d["cig"], d["sha256"])] = d
    llm_used = sum(1 for d in prev.values() if d.get("llm"))
    out = []
    for cig, sha, url, text, origin in iter_documents(atti):
        key = (cig, sha)
        if key in prev:
            out.append(prev[key])
            continue
        d = decide(text)
        rec = {"cig": cig, "sha256": sha, "url": url, "origin": origin, "extractor": EXTRACTOR_VERSION,
               "chars": len(text), **d}
        if "offset" in d:
            rec["page"] = page_of(text, d["offset"])
        if d["status"] == "uncertain" and llm_used < a.llm_max:
            idx = d.get("offset") or (LABEL.search(text).start() if LABEL.search(text) else 0)
            j = llm_extract(text[max(0, idx - 300): idx + 1500])
            llm_used += 1
            rec["llm"] = {"model": "claude haiku (CLI, abbonamento)", "answer": j}
            if j and j.get("name") and j.get("quote") and j["quote"][:40] in text.replace("\n", " "):
                rec |= {"status": "found", "name": j["name"].strip(), "confidence": "llm",
                        "quote": j["quote"][:300]}
        out.append(rec)
    with open(res_path, "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"documenti: {len(out)}, chiamate LLM: {llm_used}")


NOTIFY_OUTCOMES = ("C1_no_link", "C1bis_no_pvl_notice")
LEVEL1_KO = ("http_not_found", "soft_404", "login_required", "dns_error", "tls_invalid", "empty_page", "http_4xx")


def cmd_notify_list(a):
    """Elenco dei CIG da notificare per il ciclo (si rigenera a ogni ciclo). Contiene solo CIG e codici."""
    import duckdb
    c = duckdb.connect()
    c.execute("SET memory_limit='2GB'; SET threads=2")
    q = (f"select cig, entity_id, outcome as reason from '{a.level0}' "
         f"where outcome in {NOTIFY_OUTCOMES} order by entity_id, cig")
    rows = c.execute(q).fetchall()
    if a.level1_db and Path(a.level1_db).exists():
        import sqlite3
        s = sqlite3.connect(a.level1_db)
        # solo i KO confermati (3 giorni diversi, METODO 1.3.0) entrano; qui: tutti i tentativi KO e nessun OK
        ko = s.execute(
            "select u.url_id, u.url from urls u join measures m using(url_id) group by u.url_id "
            f"having sum(m.outcome in {LEVEL1_KO}) >= 3 and sum(m.outcome='ok_reachable') = 0").fetchall()
        print(f"livello 1: {len(ko)} URL KO confermati (mappatura URL->CIG via pvl-dedup)")
    WORK.mkdir(parents=True, exist_ok=True)
    out = WORK / f"notify-cigs-{a.cycle}.csv"
    with open(out, "w", encoding="utf-8") as f:
        f.write("cig,entity_id,reason\n")
        for r in rows:
            f.write(",".join(x or "" for x in r) + "\n")
    print(f"{out}: {len(rows)} CIG")


def cmd_report(a):
    rows = [json.loads(l) for l in (WORK / "results.jsonl").open(encoding="utf-8")]
    fetch = [json.loads(l) for l in (WORK / "fetch.jsonl").open(encoding="utf-8")] if (WORK / "fetch.jsonl").exists() else []
    rank = {"high": 4, "medium": 3, "llm": 2, "uncertain": 1, None: 0}
    by_cig: dict[str, dict] = {}
    for r in rows:
        if r.get("chars", 0) < 200:
            r = {**r, "status": "no_text"}
        cur = by_cig.get(r["cig"])
        if cur is None or rank.get(r.get("confidence") if r["status"] == "found" else None, 0) > \
                rank.get(cur.get("confidence") if cur["status"] == "found" else None, 0):
            by_cig[r["cig"]] = r
    st = Counter((r["status"], r.get("confidence") if r["status"] == "found" else None) for r in by_cig.values())
    by_origin = Counter((r["origin"], r["status"]) for r in by_cig.values())
    rep = {
        "extractor": EXTRACTOR_VERSION,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "cig_with_documents": len(by_cig),
        "documents": len(rows),
        "found": {k[1]: v for k, v in st.items() if k[0] == "found"},
        "found_total": sum(v for k, v in st.items() if k[0] == "found"),
        "uncertain": st.get(("uncertain", None), 0),
        "no_label": st.get(("no_label", None), 0),
        "no_text": st.get(("no_text", None), 0),
        "by_origin": {f"{o}:{s}": v for (o, s), v in sorted(by_origin.items())},
        "fetch": {"attempted": len(fetch), "pdf_ok": sum(1 for f in fetch if f.get("sha256")),
                  "errors": dict(Counter(f.get("error") for f in fetch if f.get("error")))},
        "llm_calls": sum(1 for r in rows if r.get("llm")),
        "llm_resolved": sum(1 for r in rows if r.get("confidence") == "llm"),
    }
    if a.notify_list:
        import csv
        notify = {r["cig"]: r["reason"] for r in csv.DictReader(open(a.notify_list, encoding="utf-8"))}
        sub = [r for c, r in by_cig.items() if c in notify]
        sc = Counter(r["status"] if r["status"] != "found" else "found_" + str(r.get("confidence")) for r in sub)
        rep["notify_subset"] = {"list": Path(a.notify_list).name, "cigs_to_notify": len(notify),
                                "with_documents": len(sub), "by_status": dict(sc),
                                "by_reason": dict(Counter(notify[r["cig"]] for r in sub)),
                                "found_total": sum(v for k, v in sc.items() if k.startswith("found")),
                                "coverage_pct_of_with_documents": round(100 * sum(
                                    v for k, v in sc.items() if k.startswith("found")) / max(1, len(sub)), 1)}
    rep["coverage_pct"] = round(100 * rep["found_total"] / max(1, rep["cig_with_documents"]), 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "coverage.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    # elenco NON pubblico (resta in lavoro/): CIG, nome, confidenza, evidenza
    with open(WORK / "rup-by-cig.jsonl", "w", encoding="utf-8") as f:
        for r in by_cig.values():
            f.write(json.dumps({k: r.get(k) for k in ("cig", "status", "name", "confidence", "page", "quote",
                                                      "sha256", "url", "origin")}, ensure_ascii=False) + "\n")
    print(json.dumps(rep, ensure_ascii=False, indent=1))


def main(argv=None):
    p = argparse.ArgumentParser(prog="rup")
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("sample"); s.add_argument("--link-csv", required=True); s.add_argument("--n", type=int, default=450)
    sp.add_parser("fetch")
    e = sp.add_parser("extract"); e.add_argument("--atti-dir"); e.add_argument("--llm-max", type=int, default=150)
    r = sp.add_parser("report"); r.add_argument("--notify-list")
    nl = sp.add_parser("notify-list"); nl.add_argument("--cycle", required=True)
    nl.add_argument("--level0", default="lavoro/pvl-level0/cig_level0.parquet"); nl.add_argument("--level1-db")
    a = p.parse_args(argv)
    {"notify-list": cmd_notify_list, "sample": cmd_sample, "fetch": cmd_fetch, "extract": cmd_extract, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
