#!/usr/bin/env python3
"""Anteprima social del Monitor con i dati veri del giro (T-012, regola di Fabio del 15/12/2026 per tutti i
progetti: anteprima bella, evocativa, con dati reali, nella lingua di chi condivide; 1200×630, sotto 300 KB).

Legge `run.json` (cifre di testa: perimetro, AT e PVL con le due cifre) e disegna la scheda con la stessa grafica
del kit (`brand/generate.py`: sfondo, marchio, Titillium Web incorporato), con Chromium headless.

Uso:  .venv/bin/python tools/og_card.py --data build/real/run.json --out build/site-real/og-image.png
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "brand"))
import generate as G  # noqa: E402

W, H = 1200, 630
MAX_BYTES = 300_000
MONTHS = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre",
          "ottobre", "novembre", "dicembre")


def num(n) -> str:
    return f"{int(n or 0):,}".replace(",", ".")


def figures(run: dict) -> dict:
    """Le cifre della scheda, solo da run.json (mai scritte a mano)."""
    head = run.get("headline") or {}
    at, pvl = head.get("at") or {}, head.get("pvl") or {}
    gen = (run.get("generated") or "")[:10]
    y, m, d = (gen.split("-") + ["", "", ""])[:3]
    when = f"{int(d)} {MONTHS[int(m) - 1]} {y}" if y and m and d else gen
    mon = (run.get("months") or [""])[-1]
    giro = (f"giro di {MONTHS[int(mon[5:7]) - 1]} {mon[:4]}" if len(mon) == 7 else f"giro {run.get('run_id', '')}")
    return {"entities": len(run.get("entities") or []), "at_conf": at.get("confirmed"), "at_cand": at.get("candidate"),
            "pvl_conf": pvl.get("confirmed"), "pvl_cand": pvl.get("candidate"), "when": when, "giro": giro}


def card_svg(f: dict) -> str:
    t = G.text
    body = G.background(W, H)
    body += (f'<rect x="64" y="56" width="72" height="72" rx="16" fill="#fff" opacity=".12"/>' + G.mark(64, 56, 72))
    body += t(152, 88, G.NAME, 30, 700) + t(152, 118, "Osservatorio civico sulla trasparenza degli enti pubblici",
                                            19, 400, opacity=.85)
    body += t(64, 222, f"Misuriamo la trasparenza di {num(f['entities'])} enti pubblici", 46, 700)

    def block(x, title, conf, cand, unit):
        out = f'<rect x="{x}" y="270" width="520" height="220" rx="18" fill="#fff" opacity=".10"/>'
        out += t(x + 28, 312, title, 22, 600, opacity=.95)
        out += t(x + 28, 380, num(conf), 58, 700) + t(x + 28, 410, "confermati", 18, 400, opacity=.85)
        cx = x + 28 + max(170, 34 * len(num(conf)))
        out += t(cx, 380, num(cand), 58, 700, fill="#9FD0FF") + t(cx, 410, "non conformità candidate", 18, 400,
                                                                  opacity=.85)
        out += t(x + 28, 462, unit, 18, 400, opacity=.8)
        return out
    body += block(64, "Amministrazione trasparente", f["at_conf"], f["at_cand"], "enti con la sezione non in regola")
    body += block(616, "Pubblicità legale dei contratti", f["pvl_conf"], f["pvl_cand"],
                  "CIG con una violazione PVL (stati proposti)")
    body += t(64, 566, f"Dati aperti e prove archiviate · {f['giro']} · aggiornato al {f['when']}", 19, 400,
              opacity=.85)
    body += t(W - 64, 566, G.SHORT_URL, 19, 600, fill=G.C["green"], anchor="end")
    return G.svg(W, H, body)


def render(svg: str, out: Path) -> int:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.set_content(f"<html><head><style>{G.font_css()}html,body{{margin:0}}</style></head><body>{svg}</body></html>")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(300)
        data = pg.locator("svg").first.screenshot(animations="disabled")
        b.close()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return len(data)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=ROOT / "build" / "real" / "run.json")
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "site-real" / "og-image.png")
    a = ap.parse_args(argv)
    run = json.loads(a.data.read_text(encoding="utf-8"))
    n = render(card_svg(figures(run)), a.out)
    print(f"anteprima social: {a.out} ({n // 1024} KB)")
    if n > MAX_BYTES:
        print(f"ATTENZIONE: {n} byte, oltre il limite di {MAX_BYTES}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
