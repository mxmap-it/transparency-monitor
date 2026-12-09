"""Controprova dalla linea di casa delle sezioni «bloccate ai datacenter» con la sola prova L5 (at-browser-0.2).

Per ogni sezione delle misure aggiunte con label `at-l5home-2026-12` (candidate, `inferred`) si rifà la scala dei
client dalla linea di casa con `map.residential_countercheck`: stessa funzione della mappa, quindi solo con uno slot
di `core/tunnel.py` (finestra 00-07 Europe/Rome, connessioni e tetto comune della notte, D8 g1). Fuori finestra o
senza slot il processo aspetta e riprova ogni 10 minuti; non tocca il tunnel di giorno.

Uscita: una riga JSON per URL in `--out` (risultato della controprova). `browser_sections.py --l5-map ... --countercheck
<out>` la usa: `access_scope = datacenter_blocked` dalla controprova → sezione confermata; altrimenti resta candidata.

    .venv/bin/python tools/at/l5_countercheck.py --out lavoro/at-map/l5home-countercheck-2026-12.jsonl

Con `--targets` (JSONL con `url`) la stessa controprova vale per altre liste: 9/12, linea di casa H24 (Fabio), le
sezioni degli enti AT non misurati che dal server danno KO (WAF, timeout, connessione chiusa) nella mappa.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from visibilita_pa.core import tunnel  # noqa: E402
from visibilita_pa.core.common import now_utc  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.products.at import map as M  # noqa: E402

LABEL = "at-l5home-2026-12"
ADDITIONS = ROOT / "lavoro" / "at-map" / "additions-2026-12.jsonl"


def urls(additions: Path, label: str = LABEL) -> list[str]:
    out = []
    for ln in open(additions, encoding="utf-8"):
        r = json.loads(ln)
        if r.get("label") == label and r["url"] not in out:
            out.append(r["url"])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--additions", type=Path, default=ADDITIONS)
    ap.add_argument("--targets", type=Path, help="JSONL con `url` al posto delle additions L5")
    a = ap.parse_args(argv)
    if a.targets:
        todo = list(dict.fromkeys(json.loads(x)["url"] for x in open(a.targets, encoding="utf-8") if x.strip()))
    else:
        todo = urls(a.additions)
    done = set()
    if a.out.exists():
        done = {json.loads(x)["url"] for x in open(a.out, encoding="utf-8") if x.strip()}
    todo = [u for u in todo if u not in done]
    print(f"{now_utc()} l5-countercheck: {len(todo)} URL (già fatti {len(done)})", flush=True)
    pacer = Pacer(job="at-l5-countercheck")
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        while todo:
            if not tunnel.in_night_window():
                time.sleep(600)
                continue
            url = todo[0]
            try:
                res = M.residential_countercheck(url, pacer, pw)
            except Exception as exc:  # noqa: BLE001
                res = {"error": f"{type(exc).__name__}: {exc}"[:200]}
            if res is None:  # niente slot, tunnel giù o tetto della notte: si riprova più tardi
                time.sleep(300)
                continue
            todo.pop(0)
            with open(a.out, "a", encoding="utf-8") as f:
                f.write(json.dumps({"url": url, "ts": now_utc(), "result": res}, ensure_ascii=False) + "\n")
            print(f"{now_utc()} {url[:90]} {res.get('access_scope', res.get('error', ''))}", flush=True)
    finally:
        pw.stop()
    (a.out.with_suffix(".finished")).write_text(now_utc() + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
