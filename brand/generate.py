#!/usr/bin/env python3
"""Kit di identità di Transparency Monitor (Fabio, 14/12/2026): una sola grafica per sito, bot e gruppo Telegram,
GitHub e social.

Legge `brand/identity.json` (nome, claim, colori, indirizzo) e scrive le sorgenti SVG in `brand/` e i PNG in
`brand/png/`. Copia poi nel sito (`visibilita_pa/dashboards/assets/`) le immagini che servono alle pagine e
all'anteprima Open Graph. Il marchio è quello del sito (lente su un grafico con la spunta della verifica).

I PNG si disegnano con Chromium headless (Playwright del progetto) e con il font Titillium Web incorporato
(`brand/fonts`, SIL OFL 1.1). Quando l'indirizzo cambia basta rilanciare lo script: l'indirizzo scritto nelle
immagini viene da `identity.json` (`domain`, altrimenti `base_url`).

Uso:  .venv/bin/python brand/generate.py
"""
from __future__ import annotations

import base64
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PNG = HERE / "png"
SITE_ASSETS = ROOT / "visibilita_pa" / "dashboards" / "assets"
ID = json.loads((HERE / "identity.json").read_text(encoding="utf-8"))
C = ID["colors"]
NAME, TAGLINE, CLAIM = ID["name"], ID["tagline"], ID["claim"]
URL = (ID.get("domain") or ID["base_url"]).removeprefix("https://").removeprefix("http://").rstrip("/")
SHORT_URL = URL.split("/")[0]
FONT = "'Titillium Web', 'DejaVu Sans', sans-serif"

# marchio su 64×64 (stesso disegno di logo-mark.svg), senza sfondo: colore del tratto e della spunta a parametro
MARK = """<g>
  <circle cx="28" cy="28" r="15.5" fill="none" stroke="{ink}" stroke-width="4.5"/>
  <path d="M39.5 39.5 L51 51" stroke="{ink}" stroke-width="6" stroke-linecap="round"/>
  <rect x="20.5" y="27" width="4" height="9" rx="1.2" fill="{ink}"/>
  <rect x="26.5" y="22" width="4" height="14" rx="1.2" fill="{ink}"/>
  <rect x="32.5" y="18.5" width="4" height="17.5" rx="1.2" fill="{ink}" opacity=".9"/>
  <circle cx="51" cy="13" r="6.5" fill="{green}" stroke="{ring}" stroke-width="2"/>
  <path d="M48 13.2 l2.1 2.1 l4-4.3" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
</g>"""


def mark(x: float, y: float, size: float, ink: str = "#fff", ring: str | None = None) -> str:
    return (f'<g transform="translate({x} {y}) scale({size / 64:.4f})">'
            + MARK.format(ink=ink, green=C["green"], ring=ring or C["blue"]) + "</g>")


def svg(w: int, h: int, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}">{body}</svg>')


def background(w: int, h: int) -> str:
    """Fondo blu con una griglia leggera di barre: il dato misurato, senza simboli istituzionali."""
    bars = "".join(f'<rect x="{w - 40 - 34 * i}" y="{h - 30 - hh}" width="20" height="{hh}" rx="4" fill="#fff" '
                   f'opacity=".07"/>' for i, hh in enumerate((h * .55, h * .38, h * .7, h * .3, h * .5, h * .22)))
    return (f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C["blue"]}"/>'
            f'<stop offset="1" stop-color="{C["blue_dark"]}"/></linearGradient></defs>'
            f'<rect width="{w}" height="{h}" fill="url(#g)"/>{bars}')


def text(x, y, s, size, weight=400, fill="#fff", anchor="start", opacity=1.0) -> str:
    from html import escape
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
            f'opacity="{opacity}">{escape(s)}</text>')


def banner(w: int, h: int, mark_size: float, title: float, sub: float, url: bool = True, lines=None) -> str:
    """Marchio a sinistra, nome e claim a destra: copertine, anteprime, immagine del bot."""
    pad = h * .14
    mx, my = pad, (h - mark_size) / 2
    tx = mx + mark_size + h * .08
    body = background(w, h) + f'<rect x="{mx}" y="{my}" width="{mark_size}" height="{mark_size}" rx="{mark_size * .22}" ' \
        f'fill="#fff" opacity=".12"/>' + mark(mx, my, mark_size)
    lines = lines if lines is not None else [TAGLINE, CLAIM]
    ty = h / 2 - (title * .15 if lines else -title * .35)
    body += text(tx, ty, NAME, title, 700)
    for i, ln in enumerate(lines):
        body += text(tx, ty + title * .55 + sub * 1.35 * (i + .6), ln, sub, 400, opacity=.92 if i == 0 else .8)
    if url:
        body += text(w - pad * .6, h - pad * .45, SHORT_URL, sub * .8, 600, fill=C["green"], anchor="end")
    return svg(w, h, body)


def avatar(size: int = 640, group: bool = False) -> str:
    """Avatar quadrato a tutto campo (Telegram lo ritaglia a cerchio): bot blu pieno, gruppo con anello verde."""
    s = size * .62
    body = f'<rect width="{size}" height="{size}" fill="{C["blue"]}"/>'
    if group:
        body += (f'<circle cx="{size / 2}" cy="{size / 2}" r="{size * .44}" fill="none" stroke="{C["green"]}" '
                 f'stroke-width="{size * .035}"/>')
    body += mark((size - s) / 2, (size - s) / 2 + size * .01, s)
    return svg(size, size, body)


FILES = {
    "avatar-bot.svg": (avatar(640), 640, 640),
    "avatar-group.svg": (avatar(640, group=True), 640, 640),
    # immagine della descrizione del bot (BotFather /setdescriptionpic: 640×360)
    "telegram-bot-description.svg": (banner(640, 360, 120, 40, 17, lines=["Il bot del progetto", "Novità, lavori in corso, dati"]), 640, 360),
    "preview-github.svg": (banner(1280, 640, 220, 78, 32), 1280, 640),
    "preview-social.svg": (banner(1200, 630, 210, 74, 30), 1200, 630),
    "cover-x-mastodon.svg": (banner(1500, 500, 170, 68, 28), 1500, 500),
    "cover-linkedin.svg": (banner(1584, 396, 150, 60, 24), 1584, 396),
    "cover-telegram-post.svg": (banner(1280, 720, 220, 80, 33), 1280, 720),
}


def font_css() -> str:
    out = []
    for w, f in ((400, "regular"), (600, "600"), (700, "700")):
        b64 = base64.b64encode((HERE / "fonts" / f"titillium-web-v10-latin-ext_latin-{f}.ttf").read_bytes()).decode()
        out.append(f"@font-face{{font-family:'Titillium Web';font-weight:{w};src:url(data:font/ttf;base64,{b64})}}")
    return "".join(out)


def render() -> None:
    from playwright.sync_api import sync_playwright
    PNG.mkdir(exist_ok=True)
    css = font_css()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, (src, w, h) in FILES.items():
            (HERE / name).write_text(src + "\n", encoding="utf-8")
            pg = b.new_page(viewport={"width": w, "height": h})
            pg.set_content(f"<html><head><style>{css}html,body{{margin:0}}</style></head><body>{src}</body></html>")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(300)
            (PNG / name.replace(".svg", ".png")).write_bytes(pg.locator("svg").first.screenshot(animations="disabled"))
            pg.close()
        b.close()


def main() -> int:
    render()
    SITE_ASSETS.mkdir(parents=True, exist_ok=True)
    for src, dst in (("preview-social.png", "og-image.png"), ("avatar-group.png", "logo-telegram-group-640.png"),
                     ("avatar-bot.png", "logo-telegram-640.png")):
        shutil.copyfile(PNG / src, SITE_ASSETS / dst)
    print(f"kit in {HERE.relative_to(ROOT)}: {len(FILES)} SVG e PNG; indirizzo nelle immagini: {SHORT_URL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
