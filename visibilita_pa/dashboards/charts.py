"""Componenti grafici del Monitor (T-011, Fabio 15/12/2026: «grafiche belle e coerenti con il design kit»).

Un solo vocabolario visivo per home, statistiche e pagine di pilastro, costruito sui token di Bootstrap Italia
(stessi colori, raggi, tipografia del kit). Regole (metodo dataviz):
- i grafici sono HTML semantico (tabelle ed elenchi con i numeri scritti): si leggono senza colore, da lettore di
  schermo e da stampa; il colore aggiunge, non sostituisce;
- «confermato» e «non conformità candidata» sono due barre separate sulla stessa scala, mai impilate né sommate
  (confidence-0.2): blu pieno per il confermato, azzurro tratteggiato per il candidato (coppia verificata con
  validate_palette: ΔE CVD 20,3; l'azzurro sotto 3:1 sul bianco ha sempre il numero scritto accanto);
- gli stati (in regola, non in regola, non misurata) usano i colori di stato del kit, sempre con etichetta;
- passando sopra una barra o mettendoci il fuoco compare il dettaglio (`title` e `:focus-within`).
"""
from __future__ import annotations

from html import escape

# token di Bootstrap Italia 2 (primary, success, warning, neutral) e i due toni della doppia statistica
TOKENS = {
    "primary": "#0066CC", "primary_dark": "#004D99", "ink": "#17324D", "muted": "#5D7083", "line": "#D9DADB",
    "track": "#EEF2F6", "ok": "#008055", "warn": "#A66300", "neutral": "#8796A5",
    "confirmed": "#0066CC", "candidate": "#6FA8E0",
}

CSS = """
.tm-sec{margin:2.5rem 0 1rem}.tm-sec>h2{margin-bottom:.25rem}.tm-sec>.tm-lead{color:#5d7083;max-width:60rem;margin-bottom:1rem}
.tm-more{display:inline-flex;align-items:center;gap:.25rem;font-weight:600;text-decoration:none}
.tm-more::after{content:"→";transition:transform .15s}.tm-more:hover::after{transform:translateX(3px)}
.tm-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:1rem;margin:1rem 0}
.tm-kpi-card{background:#fff;border:1px solid #d9dadb;border-radius:8px;padding:1.1rem 1.2rem;display:flex;flex-direction:column;gap:.35rem;border-top:4px solid #0066cc}
.tm-kpi-card.pvl{border-top-color:#004d99}.tm-kpi-card.foia{border-top-color:#a66300}.tm-kpi-card.wb{border-top-color:#5d7083}
.tm-kpi-card h2,.tm-kpi-card h3{font-size:1rem;margin:0;color:#17324d}.tm-kpi-card .q{font-size:.9rem;color:#5d7083;margin:0}
.tm-kpi-card .tm-more{margin-top:auto;font-size:.9rem}
.tm-figs{display:flex;flex-wrap:wrap;gap:.25rem 1.25rem;align-items:baseline;margin:.25rem 0}
.tm-figs .f b{display:block;font-size:1.75rem;line-height:1.1;color:#17324d;font-variant-numeric:tabular-nums}
.tm-figs .f span{font-size:.8rem;color:#5d7083}.tm-figs .f.cand b{color:#004d99}
.tm-figs .f span i{display:inline-block;width:.7rem;height:.7rem;border-radius:2px;margin-right:.3rem;vertical-align:-1px}
.tm-sw-conf{background:#0066cc}.tm-sw-cand{background:repeating-linear-gradient(135deg,#6fa8e0 0 3px,#a9cbee 3px 5px)}
.tm-denom{font-size:.8rem;color:#5d7083;margin:0}
.tm-split{display:flex;height:2.25rem;border-radius:6px;overflow:hidden;gap:2px;background:#fff;margin:.75rem 0 .5rem}
.tm-split>div{display:flex;align-items:center;justify-content:center;color:#fff;font-weight:600;font-size:.85rem;min-width:2px;white-space:nowrap;overflow:hidden}
.tm-split .ok{background:#008055}.tm-split .warn{background:#a66300}.tm-split .muted{background:#8796a5}
.tm-split>div:hover{filter:brightness(1.1)}
.tm-legend{display:flex;flex-wrap:wrap;gap:.35rem 1.25rem;font-size:.9rem;color:#17324d;margin:.25rem 0 0;padding:0;list-style:none}
.tm-legend i{display:inline-block;width:.8rem;height:.8rem;border-radius:2px;margin-right:.4rem;vertical-align:-1px}
.tm-legend .ok{background:#008055}.tm-legend .warn{background:#a66300}.tm-legend .muted{background:#8796a5}
.tm-legend b{font-variant-numeric:tabular-nums}
.tm-pairs{width:100%;border-collapse:separate;border-spacing:0;font-size:.92rem}
.tm-pairs caption{caption-side:top;text-align:left;color:#5d7083;font-size:.85rem;padding:0 0 .5rem}
.tm-pairs th,.tm-pairs td{border:0!important;background:transparent;padding:.45rem .5rem!important;vertical-align:middle}
.tm-pairs thead th{font-size:.8rem;color:#5d7083;font-weight:600;border-bottom:1px solid #d9dadb!important}
.tm-pairs tbody tr{border-bottom:1px solid #eef2f6}.tm-pairs tbody tr:hover,.tm-pairs tbody tr:focus-within{background:#f0f6fc}
.tm-pairs td.lab{width:38%;color:#17324d}.tm-pairs td.lab small{display:block;color:#5d7083}
.tm-pairs .rows{display:flex;flex-direction:column;gap:3px}
.tm-pairs .r{display:flex;align-items:center;gap:.5rem}.tm-pairs .trk{flex:1;height:10px;border-radius:0 4px 4px 0;background:#eef2f6}
.tm-pairs .fil{height:100%;border-radius:0 4px 4px 0;min-width:2px}.tm-pairs .fil.conf{background:#0066cc}
.tm-pairs .fil.cand{background:repeating-linear-gradient(135deg,#6fa8e0 0 3px,#a9cbee 3px 5px)}
.tm-pairs .v{width:7.5rem;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;font-size:.85rem}
.tm-pairs .v.zero{color:#8796a5}
.tm-rank{list-style:none;margin:0;padding:0;font-size:.92rem}
.tm-rank li{display:grid;grid-template-columns:minmax(7rem,38%) 1fr 4.5rem;gap:.5rem;align-items:center;padding:.3rem .25rem;border-radius:4px}
.tm-rank li:hover{background:#f0f6fc}.tm-rank .trk{height:10px;background:#eef2f6;border-radius:0 4px 4px 0}
.tm-rank .fil{height:100%;background:#0066cc;border-radius:0 4px 4px 0;min-width:2px}
.tm-rank .v{text-align:right;font-variant-numeric:tabular-nums}
.tm-panel{background:#fff;border:1px solid #d9dadb;border-radius:8px;padding:1.1rem 1.2rem;height:100%}
.tm-panel h3{font-size:1.05rem;margin:0 0 .25rem}.tm-panel .q{font-size:.85rem;color:#5d7083;margin:0 0 .75rem}
.tm-toc{display:flex;flex-wrap:wrap;gap:.5rem;margin:1rem 0 0;padding:0;list-style:none}
.tm-toc a{display:inline-block;padding:.35rem .8rem;border:1px solid #0066cc;border-radius:999px;font-size:.9rem;font-weight:600;text-decoration:none}
.tm-toc a:hover,.tm-toc a:focus{background:#0066cc;color:#fff}
.tm-panel .src{font-size:.82rem;color:#5d7083;margin:.75rem 0 0}
.tm-grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,30rem),1fr));gap:1rem}
.tm-deep{margin:2.5rem 0 1rem}.tm-deep details{border:1px solid #d9dadb;border-radius:8px;margin:.5rem 0;background:#fff}
.tm-deep summary{cursor:pointer;padding:.85rem 1.1rem;font-weight:600;color:#0066cc;list-style:none;display:flex;justify-content:space-between}
.tm-deep summary::after{content:"+";font-weight:700}.tm-deep details[open] summary::after{content:"−"}
.tm-deep summary:focus-visible{outline:2px solid #0066cc;outline-offset:2px}
.tm-deep .body{padding:0 1.1rem 1rem}
@media (max-width:576px){.tm-pairs td.lab{width:auto;display:block}.tm-pairs tr{display:block;padding:.35rem 0}
.tm-pairs td{display:block}.tm-pairs thead{display:none}.tm-figs .f b{font-size:1.5rem}
.tm-rank li{grid-template-columns:1fr 3.5rem}.tm-rank .trk{grid-column:1/3;grid-row:2}}
.it-footer-small-prints-list li,.it-footer-small-prints-list li a{color:#fff!important}
@media print{.tm-split>div,.tm-pairs .fil,.tm-rank .fil{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
@media (forced-colors:active){.tm-pairs .fil,.tm-rank .fil,.tm-split>div{forced-color-adjust:none;border:1px solid CanvasText}}
"""


def e(x) -> str:
    return escape("" if x is None else str(x), quote=True)


def num(v) -> str:
    return f"{v:,}".replace(",", ".") if isinstance(v, int) else ("—" if v is None else e(v))


def pct(n: int, tot: int) -> str:
    return (f"{100 * n / tot:.1f}%".replace(".", ",")) if tot else "—"


def figs(conf, cand, verify_href: str = "") -> str:
    """Le due cifre affiancate, mai sommate, ciascuna con il suo campione di colore (conf None: solo il candidato,
    per le misure sperimentali che non confermano)."""
    cand_l = f'<a href="{e(verify_href)}">non conformità candidata</a>' if verify_href else "non conformità candidata"
    conf_html = ("" if conf is None else
                 f'<div class="f"><b>{num(conf)}</b><span><i class="tm-sw-conf" aria-hidden="true"></i>confermato</span></div>')
    return ('<div class="tm-figs">' + conf_html +
            f'<div class="f cand"><b>{num(cand)}</b><span><i class="tm-sw-cand" aria-hidden="true"></i>{cand_l}</span></div>'
            '</div>')


def kpi_card(cls: str, title: str, question: str, inner: str, denom: str, href: str, more: str, level: int = 3) -> str:
    return (f'<article class="tm-kpi-card {e(cls)}"><h{level} class="h6">{e(title)}</h{level}>'
            f'<p class="q">{e(question)}</p>{inner}'
            + (f'<p class="tm-denom">{denom}</p>' if denom else "")
            + f'<a class="tm-more" href="{e(href)}">{e(more)}</a></article>')


def split_bar(parts: list[tuple[str, str, int]], label: str) -> str:
    """Barra al 100% con 2px di stacco fra i segmenti; etichetta dentro solo se c'è spazio, legenda sempre."""
    tot = sum(n for _, _, n in parts) or 1
    segs = "".join(
        f'<div class="{e(c)}" style="flex:{n} 1 0" title="{e(t)}: {num(n)} ({pct(n, tot)})">'
        + (pct(n, tot) if n / tot >= .08 else "") + "</div>" for t, c, n in parts if n)
    legend = "".join(f'<li><i class="{e(c)}" aria-hidden="true"></i>{e(t)} <b>{num(n)}</b> '
                     f'<span class="text-muted">({pct(n, tot)})</span></li>' for t, c, n in parts)
    return (f'<div class="tm-split" role="img" aria-label="{e(label)}">{segs}</div>'
            f'<ul class="tm-legend">{legend}</ul>')


def pair_bars(rows: list[dict], caption: str, unit: str, fmt=None, max_v: float | None = None,
              head: str = "tipo") -> str:
    """Una riga per classe: barra del confermato e barra del candidato, stessa scala per tutta la tabella.
    rows: {label, sub, href, confirmed, candidate, verify}."""
    if not rows:
        return ""
    m = max_v or max(max(r.get("confirmed") or 0, r.get("candidate") or 0) for r in rows) or 1
    fmt = fmt or num
    out = [f'<table class="tm-pairs"><caption>{e(caption)}<span class="tm-legend mt-1"><span><i class="tm-sw-conf">'
           f'</i>confermato</span><span><i class="tm-sw-cand"></i>non conformità candidata</span></span></caption>'
           f'<thead><tr><th scope="col">{e(head)}</th><th scope="col">{e(unit)}: confermati e candidati</th></tr></thead>'
           '<tbody>']
    for r in rows:
        bars = []
        for key, cls, word in (("confirmed", "conf", "confermato"), ("candidate", "cand", "candidata")):
            v = r.get(key) or 0
            w = 100 * v / m
            vtxt = f'{fmt(v)} <span class="visually-hidden">{e(unit)} {word}</span>'
            if key == "candidate" and v and r.get("verify"):
                vtxt = f'<a href="{e(r["verify"])}" title="come verificarla">{vtxt}</a>'
            tip = r.get(f"{key}_tip") or f"{word}: {fmt(v)} {unit}"
            bars.append(f'<div class="r" title="{e(tip)}"><div class="trk">'
                        f'<div class="fil {cls}" style="width:{w:.1f}%"></div></div>'
                        f'<span class="v{" zero" if not v else ""}">{vtxt}</span></div>')
        lab = f'<a href="{e(r["href"])}">{e(r["label"])}</a>' if r.get("href") else e(r["label"])
        sub = f'<small>{e(r["sub"])}</small>' if r.get("sub") else ""
        out.append(f'<tr><td class="lab">{lab}{sub}</td><td><div class="rows">{"".join(bars)}</div></td></tr>')
    return "".join(out) + "</tbody></table>"


def rank_bars(rows: list[tuple[str, float, str, str]], label: str) -> str:
    """Classifica orizzontale a un solo colore: (etichetta, valore, testo del valore, dettaglio)."""
    if not rows:
        return ""
    m = max(v for _, v, _, _ in rows) or 1
    items = "".join(f'<li title="{e(tip)}"><span>{e(lab)}</span><div class="trk"><div class="fil" '
                    f'style="width:{100 * v / m:.1f}%"></div></div><span class="v">{e(txt)}</span></li>'
                    for lab, v, txt, tip in rows)
    return f'<ol class="tm-rank" aria-label="{e(label)}">{items}</ol>'


def section(sid: str, title: str, lead: str, inner: str, more: tuple[str, str] | None = None) -> str:
    link = f'<p class="mt-2 mb-0"><a class="tm-more" href="{e(more[0])}">{e(more[1])}</a></p>' if more else ""
    return (f'<section class="tm-sec" id="{e(sid)}" aria-labelledby="{e(sid)}-h"><h2 id="{e(sid)}-h">{e(title)}</h2>'
            + (f'<p class="tm-lead">{lead}</p>' if lead else "") + inner + link + "</section>")


def deep(items: list[tuple[str, str]], title: str = "Approfondire") -> str:
    """Livello di dettaglio: pannelli richiudibili (details/summary, nativi e accessibili da tastiera)."""
    body = "".join(f'<details><summary>{e(t)}</summary><div class="body">{b}</div></details>' for t, b in items if b)
    return (f'<section class="tm-deep" aria-labelledby="tm-deep-h"><h2 id="tm-deep-h">{e(title)}</h2>{body}</section>'
            if body else "")


def panel(title: str, question: str, inner: str, note: str = "") -> str:
    """Riquadro di un grafico: titolo, la domanda a cui risponde, il grafico, la fonte o la regola di lettura."""
    return (f'<div class="tm-panel"><h3>{e(title)}</h3>' + (f'<p class="q">{e(question)}</p>' if question else "")
            + inner + (f'<p class="src">{note}</p>' if note else "") + "</div>")


def toc(items: list[tuple[str, str]]) -> str:
    """Indice della pagina in pillole (salti alle sezioni)."""
    return ('<nav aria-label="In questa pagina"><ul class="tm-toc">'
            + "".join(f'<li><a href="#{e(a)}">{e(t)}</a></li>' for a, t in items) + "</ul></nav>")
