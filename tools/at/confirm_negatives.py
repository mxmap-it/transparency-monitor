"""Imbuto di conferma dei negativi AT «non trovata dalla home» (D7, decisione di Fabio del 7/12/2026; ROADMAP R14.3;
METODO at-confirm-0.1).

> D7 è una violazione, ma [...] imbuto con ricontrollo di tutti i menu, tutti link, fatto in JavaScript, e ultima
> istanza uno screenshot della pagina completa con analisi del testo visibile per vedere se abbiamo avuto problemi nel
> rilevamento, e anche in quel caso dovremo aprire un bug per migliorare il software.

Per ogni ente con esito `not_found_from_home` e ancora senza misura AT, dalla stessa home da cui l'imbuto è partito:
1. **tutti i menu**: browser (Chromium di Playwright, come L3), consenso dei cookie, clic su **ogni** interruttore di
   menu visibile (non solo i primi), passaggio del mouse su **ogni** voce di primo livello, scorrimento fino in fondo;
2. **tutti i link**: si estraggono tutti gli elementi cliccabili (anche quelli creati da JavaScript, nascosti, nello
   shadow DOM e negli iframe dello stesso sito) e si tengono quelli il cui testo, attributo, indirizzo o nome di
   immagine richiama la trasparenza con una regola **più larga** di quella dell'imbuto (`RX_BROAD`); ognuno (al più
   `MAX_FOLLOW`) si apre e si valida con `validate_landing`, prova del titolare compresa;
3. **ultima istanza**: screenshot della pagina intera (archiviato), testo visibile (`innerText`) e OCR dello
   screenshot (tesseract, italiano) alla ricerca di «trasparen…».

Esiti per ente:
- `found_section`: la sezione c'era → **bug del software** (l'imbuto non l'ha vista): ticket;
- `text_hit`: la parola c'è nel testo visibile o nell'OCR ma nessun link valido → revisione a mano, possibile bug;
- (0.1.1, 8/12) la pagina di un candidato si rilegge fino a 3 volte a 4 s di distanza (elenchi caricati dopo, es.
  «Caricamento...»); `--redo-outcomes text_hit --redo-out F` rifà i casi già fatti con la versione corrente;
- (0.1.2) per ogni pagina provata si registrano intestazione AT, numero di sottosezioni, prova del titolare e titolo:
  servono allo stato «sezione presente senza struttura» (decisione di Fabio, 8/12);
- `confirmed_negative`: nulla → il negativo è confermato (resta la soglia di persistenza di D7);
- `home_unreachable`, `captcha`, `error`;
- (0.1.5) `home_unreachable` anche per una home con status ≥ 400 o senza risposta, ma solo al posto del negativo
  confermato: l'esplorazione si fa comunque (challenge risolte) e può dare `found_section`; `home_empty` per una home senza
  link; `text_hit` anche per un candidato con «trasparen/transparen» in testo, attributi o indirizzo;
  `candidate_unreachable` se un candidato è finito in errore o con status ≥ 400; `check_incomplete` se screenshot o
  OCR non sono riusciti. Un errore su una voce di menu non salta le altre. La ripresa rifà gli `error`
  (al più 3 tentativi, `resume.load_done`).

    .venv/bin/python tools/at/confirm_negatives.py --out lavoro/at-confirm/confirm-2026-12.jsonl [--parallel 3]
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sqlite3
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core.common import now_utc, store_blob  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.products.at import discovery as D  # noqa: E402

METHOD = "at-confirm-0.1.5"
L = ROOT / "lavoro"
# più larga della regola dell'imbuto (`trasparen|transparen`): abbreviazioni nei nomi di file e negli indirizzi,
# anticorruzione, il decreto
RX_BROAD = re.compile(r"trasp|transp|anticorr|33[_/\-. ]?2013|d\.?\s*lgs\.?\s*33\b", re.I)
RX_TEXT = re.compile(r"trasparen|transparen", re.I)
MAX_FOLLOW = 8
MAX_TOGGLES = 20
MAX_HOVER = 40
SETTLE_READS = 3

JS_ALL_LINKS = r"""
() => {
  const out = [];
  const seen = new Set();
  const push = (el, shadow) => {
    const href = el.getAttribute('href') || el.getAttribute('data-href') || el.getAttribute('data-url') || '';
    let abs = ''; try { abs = href ? new URL(href, document.baseURI).href : ''; } catch (e) {}
    const img = el.querySelector ? el.querySelector('img') : null;
    const rec = {tag: el.tagName.toLowerCase(), href, abs, text: (el.innerText || '').trim().slice(0, 200),
      attr: [el.getAttribute('title'), el.getAttribute('aria-label'), img && img.getAttribute('alt'),
             img && img.getAttribute('title')].filter(Boolean).join(' | ').slice(0, 200),
      img_src: img ? (img.getAttribute('src') || '') : '', onclick: (el.getAttribute('onclick') || '').slice(0, 200),
      shadow};
    const k = rec.abs + '|' + rec.text + '|' + rec.img_src;
    if (!seen.has(k)) { seen.add(k); out.push(rec); }
  };
  const walk = (root, shadow) => {
    root.querySelectorAll('a, area, [onclick], [role=link], [role=menuitem], [data-href], [data-url], button, option')
      .forEach(el => push(el, shadow));
    root.querySelectorAll('*').forEach(el => { if (el.shadowRoot) walk(el.shadowRoot, true); });
  };
  walk(document, false);
  return out;
}
"""


def targets(run_json: Path, disc_db: Path) -> list[dict]:
    run = json.load(open(run_json, encoding="utf-8"))
    c = sqlite3.connect(f"file:{disc_db}?mode=ro", uri=True)
    out = []
    for e in run["entities"]:
        d = (e.get("at") or {}).get("discovery") or {}
        if e["at"]["status"] != "at_not_measured" or d.get("outcome") != "not_found_from_home":
            continue
        home = ""
        if d.get("run") == "alt-2026-12":
            row = c.execute("SELECT candidate FROM alt_entries WHERE run='alt-2026-12' AND entity_id=? AND "
                            "outcome='not_found_from_home' ORDER BY ts DESC LIMIT 1", (e["entity_id"],)).fetchone()
            home = row[0] if row else ""
        else:
            row = c.execute("SELECT data FROM entities WHERE run=? AND entity_id=?",
                            (d.get("run"), e["entity_id"])).fetchone()
            home = json.loads(row[0]).get("home_url", "") if row else ""
        if home:
            out.append({"entity_id": e["entity_id"], "name": e.get("name", ""), "home_url": home,
                        "source_run": d.get("run", "")})
    c.close()
    return out


def candidates(links: list[dict]) -> list[dict]:
    """Link che richiamano la trasparenza con la regola larga; prima quelli con «trasparen» nel testo."""
    hits = []
    for l in links:
        blob = " ".join(str(l.get(k) or "") for k in ("text", "attr", "abs", "img_src", "onclick"))
        if RX_BROAD.search(blob) and (l.get("abs") or "").startswith("http"):
            hits.append(l)
    hits.sort(key=lambda l: (not RX_TEXT.search((l.get("text") or "") + (l.get("attr") or "")), len(l.get("abs"))))
    uniq, seen = [], set()
    for l in hits:
        k = l["abs"].split("#")[0]
        if k not in seen:
            seen.add(k)
            uniq.append(l)
    return uniq[:MAX_FOLLOW]


NAME_STOP = {"comune", "di", "del", "della", "dei", "delle", "e", "per", "la", "il", "lo", "gli", "le", "societa",
             "società", "spa", "s.p.a.", "srl", "s.r.l.", "azienda", "consorzio", "ente", "istituto", "provincia",
             "regione", "unione", "comuni", "servizi", "pubblici", "pubblico", "in", "con", "a", "al"}


def names_entity(html: str, name: str) -> bool:
    """La pagina nomina l'ente? Almeno metà delle parole distintive del nome (≥ 4 lettere, non generiche) nel testo.
    Serve sulle piattaforme AT note, dove `validate_landing` non chiede la prova del titolare: 8/12, sette enti con il
    sito del fornitore come home finivano sulla pagina dimostrativa della piattaforma (`patrasparente.it/demo.php`)."""
    low = (name or "").lower()
    words = {w for w in re.findall(r"[a-zàèéìòù]{4,}", low) if w not in NAME_STOP}
    if not words:  # nomi brevi o sigle («MTF SRL», «U.C.I.T. S.R.L.»): la sigla senza punti, se di almeno 3 lettere
        words = {w for w in (re.sub(r"[.\s]", "", x) for x in re.findall(r"(?:[a-z]\.){2,}|[a-z]{3,}", low))
                 if len(w) >= 3 and w not in NAME_STOP and w not in ("srl", "spa", "scrl", "sas", "snc")}
    if not words:
        return True
    txt = D.page_text(html or "").lower()
    return sum(1 for w in words if w in txt) * 2 >= len(words)


RX_WORD = re.compile(r"\w*(?:trasparen|transparen)\w*", re.I)


def text_hits(txt: str) -> list[str]:
    """Parole «trasparen…»/«transparen…» del testo (0.1.5: anche «Transparente Verwaltung» nel testo visibile)."""
    return sorted({m.group(0).lower() for m in RX_WORD.finditer(txt or "")})[:10]


def ocr_hits(png: bytes) -> tuple[str, list[str]]:
    """(stato, parole) dell'OCR: stato `ok` solo se tesseract è partito ed è uscito con codice 0 (0.1.5)."""
    try:
        p = subprocess.run(["tesseract", "stdin", "stdout", "-l", "ita+eng"], input=png, capture_output=True,
                           timeout=120)
    except Exception:  # noqa: BLE001
        return "error", []
    if p.returncode != 0:
        return "error", []
    return "ok", text_hits(p.stdout.decode("utf-8", "replace"))


def exhaustive_menus(b) -> list[dict]:
    """Un errore su un elemento non salta gli altri (0.1.5): si contano i falliti nel passo."""
    steps = []
    for sel in D.MENU_SELECTORS:
        try:
            loc = b.page.locator(sel)
            count = min(loc.count(), 6)
        except Exception:  # noqa: BLE001
            continue
        for i in range(count):
            try:
                el = loc.nth(i)
                if el.is_visible():
                    el.click(timeout=2500)
                    b.page.wait_for_timeout(500)
                    steps.append({"action": "open_menu", "selector": sel, "nth": i})
            except Exception:  # noqa: BLE001
                steps.append({"action": "open_menu", "selector": sel, "nth": i, "failed": True})
            if sum(1 for s in steps if not s.get("failed")) >= MAX_TOGGLES:  # contano solo i menu aperti
                return steps
    n, failed = 0, 0
    try:
        items = b.page.locator("nav li > a, nav li > button, header li > a, [role=menubar] > li > a, "
                               "[role=menubar] [role=menuitem]")
        count = min(items.count(), MAX_HOVER)
    except Exception:  # noqa: BLE001
        count, failed = 0, 1
    for i in range(count):
        try:
            el = items.nth(i)
            if el.is_visible():
                el.hover(timeout=1500)
                b.page.wait_for_timeout(200)
                n += 1
        except Exception:  # noqa: BLE001
            failed += 1
    steps.append({"action": "hover_all", "n": n, "failed": failed})
    return steps


def final_outcome(rec: dict) -> str:
    """Esito di un ente arrivato in fondo all'imbuto senza sezione valida (0.1.5).

    `confirmed_negative` solo se la home ha risposto con status < 400, aveva link, nessun indizio di trasparenza c'è nel testo visibile, nell'OCR o
    nei candidati (testo, attributi, indirizzo), ogni candidato si è aperto senza errori né status ≥ 400, e
    screenshot e OCR sono riusciti."""
    cand_hit = any(RX_TEXT.search(" ".join(str(c.get(k) or "") for k in ("text", "attr", "abs")))
                   for c in rec.get("candidates") or [])
    if rec.get("visible_hits") or rec.get("ocr_hits") or cand_hit:
        return "text_hit"
    if rec.get("home_status") is None or rec["home_status"] >= 400:  # pagina di errore o di blocco, o nessuna risposta
        return "home_unreachable"
    if not rec.get("n_links"):
        return "home_empty"
    if any(t.get("error") or (t.get("status") or 0) >= 400 for t in rec.get("tried") or []):
        return "candidate_unreachable"
    if not rec.get("screenshot_sha256") or rec.get("ocr_status") != "ok":
        return "check_incomplete"
    return "confirmed_negative"


def confirm(t: dict, pw, pacer: Pacer) -> dict:
    rec = {**t, "ts": now_utc(), "method_version": METHOD}
    rng = random.Random(f"{t['entity_id']}|confirm")
    try:
        b = D.Browser(pw, "L3", rng, ignore_https=True)
    except Exception as exc:  # noqa: BLE001
        return rec | {"outcome": "error", "error": f"launch: {exc}"[:200]}
    try:
        try:
            resp = b.goto(t["home_url"], pacer)
        except Exception as exc:  # noqa: BLE001
            return rec | {"outcome": "home_unreachable", "error": str(exc).split("\n")[0][:200]}
        rec["home_status"] = resp.status if resp else None
        kind = b.settle_challenge()
        if kind == "captcha":
            return rec | {"outcome": "captcha"}
        # lo status della home (letto prima di settle_challenge) non ferma l'esplorazione: una challenge risolta o una
        # home 404 con la pagina vera possono dare `found_section`; lo status impedisce solo il negativo confermato
        b.accept_consent()
        steps = exhaustive_menus(b)
        b.scroll_to_bottom()
        links = []
        for fr in b.page.frames:
            try:
                if fr is b.page.main_frame or D._host(fr.url or "") == D._host(b.page.url):
                    links += D.eval_bounded(fr, JS_ALL_LINKS, None) if "eval_bounded" in dir(D) else fr.evaluate(JS_ALL_LINKS)
            except Exception:  # noqa: BLE001
                continue
        rec.update(steps=steps, n_links=len(links), home_final=b.page.url)
        visible = ""
        try:
            visible = b.page.evaluate("() => document.body ? document.body.innerText : ''") or ""
        except Exception:  # noqa: BLE001
            pass
        png = b""
        try:
            png = b.page.screenshot(full_page=True, timeout=30000)
        except Exception:  # noqa: BLE001
            pass
        rec["screenshot_sha256"] = store_blob(png) if png else ""
        rec["visible_hits"] = text_hits(visible)
        rec["ocr_status"], rec["ocr_hits"] = ocr_hits(png) if png else ("no_screenshot", [])
        cands = candidates(links)
        rec["candidates"] = [{k: c.get(k, "") for k in ("abs", "text", "attr", "img_src")} for c in cands]
        tried = []
        for c in cands:
            try:
                r = b.goto(c["abs"], pacer)
                # pagine che caricano l'elenco dopo (es. «Caricamento...»): fino a 3 letture a 4 s di distanza
                for k in range(SETTLE_READS):
                    html = b.safe_content()
                    v = D.validate_landing(html, b.page.url, t["home_url"], {"entity_id": t["entity_id"],
                                                                            "name": t["name"]})
                    if v.get("valid") or k == SETTLE_READS - 1:
                        break
                    b.page.wait_for_timeout(4000)
                tried.append({"url": c["abs"], "final": b.page.url, "status": r.status if r else None,
                              "valid": bool(v.get("valid")), "reasons": v.get("reasons", [])[:4],
                              "heading": bool(v.get("heading")), "n_subsections": v.get("n_subsections"),
                              "owner": v.get("owner", ""), "title": (v.get("title") or "")[:120],
                              "link_text": (c.get("text") or "")[:80]})
                if v.get("valid") and not names_entity(html, t["name"]):
                    tried[-1].update(valid=False, platform_without_entity=True)
                    continue
                if v.get("valid"):
                    rec.update(tried=tried, outcome="found_section", at_url=b.page.url,
                               link={k: c.get(k, "") for k in ("abs", "text", "attr", "img_src", "tag", "shadow")})
                    return rec
            except Exception as exc:  # noqa: BLE001
                tried.append({"url": c["abs"], "error": str(exc).split("\n")[0][:160]})
        rec["tried"] = tried
        return rec | {"outcome": final_outcome(rec)}
    except Exception as exc:  # noqa: BLE001
        return rec | {"outcome": "error", "error": f"{type(exc).__name__}: {exc}"[:200]}
    finally:
        try:
            b.close()
        except Exception:  # noqa: BLE001
            pass


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-json", type=Path, default=ROOT / "build" / "real" / "run.json")
    ap.add_argument("--discovery-db", type=Path, default=L / "at-discovery" / "discovery.sqlite")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--parallel", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--redo-outcomes", default="", help="rifà gli enti con questi esiti (virgole), nel file --redo-out")
    ap.add_argument("--redo-out", type=Path, default=None)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(ROOT / "tools" / "at"))
    import resume
    if a.redo_outcomes:
        want = set(a.redo_outcomes.split(","))
        redo = {d["entity_id"] for d in resume.read_jsonl(a.out) if d.get("outcome") in want}
        a.out = a.redo_out
        a.out.parent.mkdir(parents=True, exist_ok=True)
        ts_all = [t for t in targets(a.run_json, a.discovery_db) if t["entity_id"] in redo]
    else:
        ts_all = None
    a.out.parent.mkdir(parents=True, exist_ok=True)
    ts = ts_all if ts_all is not None else targets(a.run_json, a.discovery_db)
    done = resume.load_done(a.out, "entity_id", lambda d: d.get("outcome") != "error")
    ts = [t for t in ts if t["entity_id"] not in done][: a.limit or None]
    print(f"{now_utc()} confirm-negatives: {len(ts)} enti (già fatti {len(done)})", flush=True)
    pacer = Pacer(job="at-confirm-negatives")
    tl = threading.local()
    lk = threading.Lock()
    n = [0]

    def work(t):
        from playwright.sync_api import sync_playwright
        if not hasattr(tl, "pw"):
            tl.pw = sync_playwright().start()
        rec = confirm(t, tl.pw, pacer)
        with lk, open(a.out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n[0] += 1
            print(f"{now_utc()} {n[0]}/{len(ts)} {t['entity_id']} {rec['outcome']} {rec.get('at_url', '')} "
                  f"links={rec.get('n_links', '')} cand={len(rec.get('candidates') or [])}", flush=True)

    with ThreadPoolExecutor(a.parallel) as ex:
        list(ex.map(work, ts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
