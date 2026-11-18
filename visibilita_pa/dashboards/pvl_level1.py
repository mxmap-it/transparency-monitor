"""Dashboard interna dei risultati del giro PVL livello 1 (pvl-L1, C2-C4).

Legge `lavoro/pvl-level1/<run>/level1.csv` (export del run) e scrive `build/pvl-level1/index.html`.
Interna: dati reali non ancora validati (ROADMAP R2.5/R3), servita solo dal cruscotto con password.
Un esito di rete è KO solo se `confirmation` = confirmed (3 giorni diversi, METODO 1.3.0).

Uso: .venv/bin/python -m visibilita_pa.dashboards.pvl_level1 [--run 2026-11-pvl]
"""
from __future__ import annotations

import argparse
import csv
import html
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

LABELS = {
    "ok_reachable": "raggiungibile", "tls_invalid": "TLS non valido", "timeout": "timeout",
    "http_not_found": "HTTP 404", "http_4xx": "altro HTTP 4xx", "dns_error": "errore DNS",
    "login_required": "login richiesto", "network_disagreement": "rete discordante (OONI)",
    "tool_error": "errore dello strumento", "waf_blocked": "bloccato da WAF", "empty_page": "pagina vuota",
    "captcha": "CAPTCHA", "network_other": "altro errore di rete", "http_5xx": "HTTP 5xx",
    "redirect_loop": "redirect in loop", "connection_closed": "connessione chiusa",
    "connect_error": "connessione rifiutata", "soft_404": "soft 404", "rate_limited": "rate limit",
    "invalid_url": "URL non valido",
    "confirmed": "confermato (3 giorni)", "not_reproduced": "non riprodotto", "": "—",
    "unassigned": "non attribuita",
    "C2": "C2 accesso libero", "C3": "C3 raggiungibilità", "C4": "C4 stabilità",
}


def e(x) -> str:
    return html.escape(str(x))


def lab(code: str) -> str:
    return LABELS.get(code, code)


def fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.1f}%".replace(".", ",") if b else "—"


def aggregate(path: Path) -> dict:
    by_outcome, by_conf, by_char = Counter(), Counter(), Counter()
    host_ko, host_all = Counter(), Counter()
    host_outcomes: dict[str, Counter] = defaultdict(Counter)
    ko_by_char_outcome = Counter()
    n = 0
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            n += 1
            o, conf, ch, h = r["outcome"], r["confirmation"].split(" (")[0], r["characteristic"], r["host"]
            by_outcome[o] += 1
            by_conf[conf] += 1
            host_all[h] += 1
            if conf == "confirmed":
                by_char[ch] += 1
                host_ko[h] += 1
                host_outcomes[h][o] += 1
                ko_by_char_outcome[(ch, o)] += 1
    return dict(n=n, by_outcome=by_outcome, by_conf=by_conf, by_char=by_char, host_ko=host_ko,
                host_all=host_all, host_outcomes=host_outcomes, ko_by_char_outcome=ko_by_char_outcome)


def bars(rows: list[tuple[str, int]], total: int) -> str:
    """Barre orizzontali a serie unica: etichetta, barra, valore; tooltip con la quota."""
    mx = max((v for _, v in rows), default=1) or 1
    out = ["<div class='bars'>"]
    for k, v in rows:
        w = max(0.5, 100 * v / mx)
        out.append(f"<div class='row' title='{e(lab(k))}: {fmt(v)} ({pct(v, total)})'>"
                   f"<span class='k'>{e(lab(k))}</span><span class='track'><span class='bar' style='width:{w:.2f}%'>"
                   f"</span></span><span class='v'>{fmt(v)}</span></div>")
    out.append("</div>")
    return "".join(out)


CSS = """
:root{--bg:#f7f7f5;--card:#fff;--fg:#1d1d1b;--mut:#6b6b66;--line:#e3e2dd;--acc:#2456c9;--bar:#3a6fd8;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#141413;--card:#1e1e1c;--fg:#ecebe6;
--mut:#9d9c96;--line:#33322f;--acc:#7aa2ff;--bar:#6f98f0;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}main{max-width:980px;margin:0 auto;padding:16px}
a{color:var(--acc)}h1{font-size:20px;margin:12px 0 4px}h2{font-size:16px;margin:28px 0 10px}
.mut{color:var(--mut);font-size:13px}.note{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--acc);
padding:8px 12px;border-radius:6px;font-size:14px}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;margin-top:12px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.tile b{display:block;font-size:24px;font-variant-numeric:tabular-nums}
.bars{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 12px}
.row{display:grid;grid-template-columns:minmax(110px,190px) 1fr auto;gap:8px;align-items:center;padding:3px 0}
.row:hover{background:var(--bg)}.k{font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.track{height:10px}.bar{display:block;height:10px;background:var(--bar);border-radius:0 4px 4px 0}
.v{font-size:13px;font-variant-numeric:tabular-nums;text-align:right;min-width:64px}
.tw{overflow-x:auto}table{border-collapse:collapse;font-size:13px;width:100%;background:var(--card)}
td,th{border-bottom:1px solid var(--line);padding:5px 6px;text-align:left;vertical-align:top}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
"""


def render(run: str, a: dict, summary: dict) -> str:
    n, conf = a["n"], a["by_conf"]
    ok = a["by_outcome"].get("ok_reachable", 0)
    ko = conf.get("confirmed", 0)
    tiles = [("URL misurati", fmt(n), "dedup da PVL, dal server"),
             ("raggiungibili", fmt(ok), pct(ok, n)),
             ("KO confermati", fmt(ko), f"{pct(ko, n)} · 3 giorni diversi"),
             ("non riprodotti", fmt(conf.get("not_reproduced", 0)), "KO del primo giorno poi rientrati"),
             ("host con KO", fmt(len(a["host_ko"])), f"su {fmt(len(a['host_all']))} host")]
    t = "".join(f"<div class='tile'><span class='mut'>{e(k)}</span><b>{v}</b><span class='mut'>{e(s)}</span></div>"
                for k, v, s in tiles)
    outcomes = sorted(((k, v) for k, v in a["by_outcome"].items() if k != "ok_reachable"), key=lambda x: -x[1])
    co = sorted(a["ko_by_char_outcome"].items(), key=lambda x: -x[1])
    co_rows = "".join(f"<tr><td>{e(lab(c or 'unassigned'))}</td><td>{e(lab(o))}</td><td class='n'>{fmt(v)}</td></tr>"
                      for (c, o), v in co)
    hosts = a["host_ko"].most_common(40)
    h_rows = "".join(
        f"<tr><td>{e(h)}</td><td class='n'>{fmt(v)}</td><td class='n'>{fmt(a['host_all'][h])}</td>"
        f"<td class='n'>{pct(v, a['host_all'][h])}</td><td>{e(', '.join(f'{lab(o)} {fmt(c)}' for o, c in a['host_outcomes'][h].most_common(2)))}</td></tr>"
        for h, v in hosts)
    gen = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    return f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>PVL livello 1</title><style>{CSS}</style></head><body><main>
<p class="mut"><a href="../index.html">← hub</a></p>
<h1>PVL livello 1 — run {e(run)}</h1>
<p class="mut">metodo {e(summary.get('method_version', ''))} · export {e(summary.get('generated', ''))} · pagina generata {gen}</p>
<div class="note">Dati reali, <b>uso interno</b>: stati proposti, non validati (ROADMAP R2.5). Un esito di rete conta come KO
solo se confermato in 3 giorni diversi (METODO 1.3.0). Misure dalla sola origine server: i blocchi datacenter
non sono ancora separati dalla controprova residenziale.</div>
<div class="tiles">{t}</div>
<h2>Esiti diversi da «raggiungibile» (tutti, confermati e no)</h2>{bars(outcomes, n)}
<h2>KO confermati per caratteristica</h2>{bars(sorted(((k or 'unassigned'), v) for k, v in a['by_char'].items()), ko)}
<p class="mut">«non attribuita»: KO confermati senza caratteristica (es. rete discordante secondo OONI), da attribuire.</p>
<h2>KO confermati: caratteristica × esito</h2>
<div class="tw"><table><tr><th>caratteristica</th><th>esito</th><th class="n">URL</th></tr>{co_rows}</table></div>
<h2>I 40 host con più KO confermati</h2>
<div class="tw"><table><tr><th>host</th><th class="n">KO</th><th class="n">URL</th><th class="n">quota</th><th>esiti principali</th></tr>{h_rows}</table></div>
</main></body></html>"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", default="2026-11-pvl")
    ap.add_argument("--out", default=str(ROOT / "build" / "pvl-level1" / "index.html"))
    a = ap.parse_args(argv)
    src = ROOT / "lavoro" / "pvl-level1" / a.run
    summary = json.loads((src / "summary.json").read_text())
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(a.run, aggregate(src / "level1.csv"), summary), encoding="utf-8")
    print(f"scritto {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
