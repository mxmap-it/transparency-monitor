"""Misura sperimentale dell'accesso civico (foia-pilot-0.1, docs/FOIA-PILOT.md). Isolata: non tocca i numeri del
Monitor né le uscite di PVL e AT.

    .venv/bin/python -m visibilita_pa.products.foia.crawl sample [--n 200] [--seed foia-2026-12]
    .venv/bin/python -m visibilita_pa.products.foia.crawl run [--workers 8]
    .venv/bin/python -m visibilita_pa.products.foia.crawl export

Per ogni ente del campione, dalla sua sezione AT viva (mappa AT + misure aggiunte, enti aggregati come nel Monitor):
1. pagina della sezione AT; link «Accesso civico» (testo o URL); se manca, la sottosezione «Altri contenuti» e lì;
2. pagina dell'accesso civico: ufficio, PEC/email funzionali, modulo, potere sostitutivo, link al registro;
3. registro degli accessi: formato e data dell'ultima voce leggibile (HTML, PDF, xlsx, ods, csv).
Ritmo e regole della mappa AT: `checks.curl` (UA del progetto, completamento AIA della catena TLS), `Pacer` (≥5 s per
host). Stato in `lavoro/foia/foia-pilot-2026-12.sqlite` (ripartibile). Nessuna comunicazione a nessuno.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import random
import re
import sqlite3
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core.common import UA_BOT  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.core.probes import checks  # noqa: E402
from visibilita_pa.products.foia import rules as R  # noqa: E402

WORK = ROOT / "lavoro" / "foia"
DB = WORK / "foia-pilot-2026-12.sqlite"
SAMPLE = WORK / "pilot-sample-2026-12.json"
RUN_JSON = ROOT / "build" / "real" / "run.json"
IPA = ROOT / "lavoro" / "ipa" / "enti-2026-11-11.csv"
MAX_FILE = 15_000_000
TODAY = date(2026, 12, 1)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --- campione ------------------------------------------------------------------------------------------------

STRATA = [  # (nome, filtro, quanti)
    ("comune_large", lambda x: x["category"].startswith("Comuni") and x["pvl"]["cigs"] >= 300, 20),
    ("comune_medium", lambda x: x["category"].startswith("Comuni") and 60 <= x["pvl"]["cigs"] < 300, 20),
    ("comune_small", lambda x: x["category"].startswith("Comuni") and x["pvl"]["cigs"] < 60, 20),
    ("regione", lambda x: x["category"].startswith("Regioni"), 12),
    ("ministero", lambda x: x["category"].startswith("Presidenza del Consiglio"), 12),
    ("asl", lambda x: "Sanitari" in x["category"] or "Ospedalier" in x["category"], 15),
    ("universita", lambda x: x["category"].startswith("Universit"), 12),
    ("scuola", lambda x: x["category"].startswith("Istituti di Istruzione"), 20),
    ("autonomous", lambda x: bool(x.get("autonomous")), 20),
    ("platform_trasparenza_pa_net", lambda x: x["platform"] == "trasparenza-pa.net", 15),
    ("platform_halley", lambda x: "halley" in x["platform"], 12),
    ("other", lambda x: True, 12),
    ("no_at_section", None, 10),  # enti senza sezione AT viva: esercitano foia_not_decidable
]


def at_start(x: dict) -> str:
    """Sezione AT viva di partenza: quella che conta, sul sito dell'ente se c'è."""
    res = [r for r in x["at"].get("resources") or [] if not r.get("rule") and r.get("office_scope") != "elsewhere"]
    res.sort(key=lambda r: (r.get("relation") != "own_site", r.get("url", "")))
    return res[0]["url"] if res else ""


def ipa_pec() -> dict[str, str]:
    out = {}
    with open(IPA, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            out[r["Codice_fiscale_ente"].strip()] = next(
                (r.get(f"Mail{i}", "") for i in range(1, 6) if (r.get(f"Tipo_Mail{i}") or "").lower() == "pec"
                 and r.get(f"Mail{i}")), "")
    return out


def cmd_sample(a) -> int:
    run = json.loads(RUN_JSON.read_text(encoding="utf-8"))
    ents = [x for x in run["entities"]]
    rng = random.Random(a.seed)
    chosen, used = [], set()
    for name, flt, n in STRATA:
        if flt is None:
            pool = [x for x in ents if not at_start(x) and x["entity_id"] not in used]
        else:
            pool = [x for x in ents if at_start(x) and flt(x) and x["entity_id"] not in used]
        pool.sort(key=lambda x: x["entity_id"])
        for x in rng.sample(pool, min(n, len(pool))):
            used.add(x["entity_id"])
            chosen.append({"entity_id": x["entity_id"], "name": x["name"], "category": x["category"],
                           "region": x["region"], "platform": x["platform"], "stratum": name,
                           "autonomous": bool(x.get("autonomous")), "at_status": x["at"]["status"],
                           "start_url": at_start(x)})
    WORK.mkdir(parents=True, exist_ok=True)
    SAMPLE.write_text(json.dumps(chosen, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(chosen)} enti -> {SAMPLE}; per strato {dict(Counter(c['stratum'] for c in chosen))}")
    return 0


# --- misura --------------------------------------------------------------------------------------------------

def get(pacer: Pacer, url: str) -> dict:
    with pacer(R.host(url)):
        return checks.curl(url, UA_BOT)


def ok(r: dict) -> bool:
    return bool(r.get("status")) and 200 <= r["status"] < 400 and bool(r.get("_html"))


def fetch_file(pacer: Pacer, url: str) -> tuple[bytes, str]:
    """Scarica un file (registro) con verifica TLS su radici di sistema + intermedi AIA; (byte, content-type)."""
    from visibilita_pa.core import tls_aia
    with pacer(R.host(url)):
        try:
            p = subprocess.run(["curl", "-sS", "-L", "--max-redirs", "8", "-m", "90", "--max-filesize", str(MAX_FILE),
                                "--cacert", str(tls_aia.bundle()), "-A", UA_BOT, "-D", "-", "-o", "-", url],
                               capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            return b"", ""
    out = p.stdout
    ct = ""
    while out.startswith(b"HTTP/"):
        block, _, out = out.partition(b"\r\n\r\n")
        m = re.search(rb"(?im)^content-type:\s*([^\r\n]+)", block)
        ct = m.group(1).decode("latin-1") if m else ct
    return (out if p.returncode == 0 else b""), ct


def file_text(data: bytes, fmt: str) -> str:
    """Testo di un registro per cercare le date: PDF (pdftotext), xlsx/ods (XML del foglio, date seriali Excel),
    csv/html (testo)."""
    if not data:
        return ""
    if fmt == "pdf":
        p = subprocess.run(["pdftotext", "-layout", "-", "-"], input=data, capture_output=True, timeout=60)
        return p.stdout.decode("utf-8", "replace")
    if fmt in ("xlsx", "xls", "ods"):
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile:
            return ""
        parts = []
        for n in z.namelist():
            if re.search(r"(sheet\d*\.xml|sharedStrings\.xml|content\.xml)$", n):
                x = z.read(n).decode("utf-8", "replace")
                parts.append(R.text_of(x))
                # date seriali Excel (giorni dal 1899-12-30) nelle celle numeriche
                for v in re.findall(r"<v>(4[0-9]{4})(?:\.\d+)?</v>", x):
                    parts.append(date.fromordinal(date(1899, 12, 30).toordinal() + int(v)).isoformat())
                parts += re.findall(r'office:date-value="(\d{4}-\d{2}-\d{2})', x)
        return " ".join(parts)
    return R.text_of(data.decode("utf-8", "replace")) if fmt in ("html", "csv") else ""


def measure(e: dict, pacer: Pacer) -> dict:
    out = {**e, "method_version": R.METHOD, "measured": now(), "steps": [], "access_url": "", "access_how": "",
           "facts": {}, "register_url": "", "register_format": "", "register_last": "", "evidence_url": "",
           "evidence_sha256": "", "evidence_date": ""}
    start = e.get("start_url")
    at_ok = False
    if start:
        r = get(pacer, start)
        out["steps"].append({"url": start, "status": r.get("status"), "tls_incomplete_chain": r.get("tls_incomplete_chain", False)})
        at_ok = ok(r)
        page, base = (r.get("_html") or "", r.get("finale") or start)
        if at_ok:
            out.update(evidence_url=base, evidence_sha256=r.get("sha256_corpo", ""), evidence_date=out["measured"][:10])
            acc, how = R.find_access_link(page, base)
            root = R.at_root(base) if not acc else ""
            if root:  # partenza da una pagina interna della sezione: si prova la radice della sezione AT
                rr0 = get(pacer, root)
                out["steps"].append({"url": root, "status": rr0.get("status")})
                if ok(rr0):
                    page, base = rr0["_html"], rr0.get("finale") or root
                    acc, how = R.find_access_link(page, base)
                    how = f"at_root/{how}" if acc else ""
            if not acc:
                other = R.find_other_contents_link(page, base)
                if other:
                    r2 = get(pacer, other)
                    out["steps"].append({"url": other, "status": r2.get("status")})
                    if ok(r2):
                        acc, how = R.find_access_link(r2["_html"], r2.get("finale") or other)
                        how = f"altri_contenuti/{how}" if acc else ""
            if acc:
                ra = get(pacer, acc)
                out["steps"].append({"url": acc, "status": ra.get("status")})
                if ok(ra):
                    facts = R.page_facts(ra["_html"], ra.get("finale") or acc)
                    out.update(access_url=ra.get("finale") or acc, access_how=how, facts=facts,
                               evidence_url=ra.get("finale") or acc, evidence_sha256=ra.get("sha256_corpo", ""))
                    if facts["register_url"]:
                        fmt = R.file_format(facts["register_url"])
                        if fmt == "html":
                            rr = get(pacer, facts["register_url"])
                            out["steps"].append({"url": facts["register_url"], "status": rr.get("status")})
                            if ok(rr):
                                txt = R.text_of(rr["_html"])
                                inner, _ = R.find_register_link(rr["_html"], rr.get("finale") or facts["register_url"])
                                files = [u for _, u in R.links(rr["_html"], rr.get("finale") or "") if R.FILE_EXT.search(u)
                                         and R.REGISTER_HREF.search(u)]
                                last = R.latest_date(txt, TODAY)
                                if not last and files:  # pagina che elenca i file del registro: il più recente
                                    data, ct = fetch_file(pacer, files[0])
                                    fmt = R.file_format(files[0], ct)
                                    last = R.latest_date(file_text(data, fmt), TODAY)
                                out.update(register_url=facts["register_url"], register_format=fmt, register_last=last)
                        else:
                            data, ct = fetch_file(pacer, facts["register_url"])
                            fmt = R.file_format(facts["register_url"], ct)
                            out.update(register_url=facts["register_url"], register_format=fmt,
                                       register_last=R.latest_date(file_text(data, fmt), TODAY),
                                       register_sha256=hashlib.sha256(data).hexdigest() if data else "")
                    elif facts.get("register_inline"):
                        out.update(register_url=out["access_url"], register_format="html",
                                   register_last=R.latest_date(R.text_of(ra["_html"]).split("egistro", 1)[-1], TODAY))
                else:
                    acc = ""
            out["access_found"] = bool(out["access_url"])
    res, missing = R.outcome(at_ok, bool(out["access_url"]), out["facts"])
    out.update(outcome=res, missing_elements=missing,
               register_state=R.register_state(bool(out["register_url"]), out["register_last"], TODAY)
               if out["access_url"] else "")
    f = out["facts"]
    if f.get("pec") or f.get("email"):
        out.update(contact=(f.get("pec") or f.get("email"))[0], contact_source="at_access_page")
    else:
        out.update(contact=e.get("ipa_pec", ""), contact_source="ipa_pec" if e.get("ipa_pec") else "")
    return out


def db() -> sqlite3.Connection:
    WORK.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, check_same_thread=False)
    c.execute("CREATE TABLE IF NOT EXISTS results(entity_id TEXT PRIMARY KEY, ts TEXT, data TEXT)")
    return c


def cmd_run(a) -> int:
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    pecs = ipa_pec()
    c = db()
    done = {r[0] for r in c.execute("SELECT entity_id FROM results")}
    todo = [{**e, "ipa_pec": pecs.get(e["entity_id"], "")} for e in sample if e["entity_id"] not in done]
    print(f"{now()} foia run: {len(todo)} da misurare ({len(done)} già fatti)", flush=True)
    pacer = Pacer()
    groups: dict[str, list] = defaultdict(list)
    for e in todo:
        groups[R.host(e.get("start_url")) or e["entity_id"]].append(e)
    import threading
    lock = threading.Lock()
    n = [0]

    def work(es):
        for e in es:
            try:
                res = measure(e, pacer)
            except Exception as exc:  # noqa: BLE001 - un ente che fallisce non ferma il pilota
                res = {**e, "outcome": R.NOT_DECIDABLE, "error": f"{type(exc).__name__}: {exc}"[:300],
                       "measured": now(), "method_version": R.METHOD}
            with lock:
                c.execute("INSERT OR REPLACE INTO results VALUES (?,?,?)",
                          (e["entity_id"], res["measured"], json.dumps(res, ensure_ascii=False)))
                c.commit()
                n[0] += 1
                if n[0] % 20 == 0:
                    print(f"{now()} {n[0]}/{len(todo)}", flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        list(ex.map(work, groups.values()))
    print(f"{now()} fatto", flush=True)
    return 0


def results() -> list[dict]:
    return [json.loads(d) for (d,) in db().execute("SELECT data FROM results ORDER BY entity_id")]


ROUTING_COLUMNS = ["entity_id", "name", "ipa_code", "office_name", "contact", "contact_source", "outcome",
                   "evidence_url", "evidence_sha256", "evidence_date", "method_version"]


def cmd_export(a) -> int:
    """Instradamento per accessociviconline (NON pubblicato): ente, CF, codice IPA, contatto e sua fonte, prova."""
    codes = {}
    with open(IPA, encoding="utf-8-sig", newline="") as f:
        codes = {r["Codice_fiscale_ente"].strip(): r["Codice_IPA"] for r in csv.DictReader(f)}
    rows = []
    for r in results():
        rows.append({"entity_id": r["entity_id"], "name": r["name"], "ipa_code": codes.get(r["entity_id"], ""),
                     "office_name": (r.get("facts") or {}).get("office_name", ""), "contact": r.get("contact", ""),
                     "contact_source": r.get("contact_source", ""), "outcome": r.get("outcome", ""),
                     "evidence_url": r.get("evidence_url", ""), "evidence_sha256": r.get("evidence_sha256", ""),
                     "evidence_date": r.get("evidence_date", ""), "method_version": r.get("method_version", "")})
    out = WORK / "routing-pilot-2026-12.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ROUTING_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    out.with_suffix(".json").write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(rows)} righe -> {out} (+ .json); per fonte del contatto {dict(Counter(r['contact_source'] for r in rows))}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["sample", "run", "export"])
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seed", default="foia-2026-12")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    return {"sample": cmd_sample, "run": cmd_run, "export": cmd_export}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
