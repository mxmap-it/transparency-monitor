"""indicepa-expand: static dashboard (stdlib only) over expand.sqlite.
Usage: python tools/indicepa_expand/build_dashboard.py [--db PATH] [--out DIR]
Output: build/indicepa-expand/index.html
"""
from __future__ import annotations

import argparse
import html
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "indicepa_expand"))
from build_public_page import category_label  # noqa: E402
FIELDS = ["name", "website", "at_url", "pvl_host", "address", "pec", "email",
          "mail_system", "obligation_class"]
LABEL = {"name": "nome", "website": "sito web", "at_url": "sezione AT", "pvl_host": "host PVL",
         "address": "indirizzo", "pec": "PEC", "email": "email",
         "mail_system": "sistema di posta", "obligation_class": "classe di obbligo"}
# campi del registro che possono contenere dati di persone (nome di una ditta, indirizzo, caselle di posta)
HIDDEN_LOG_FIELDS = {"name", "address", "pec", "email"}
PERSONAL_CF = re.compile(r"[A-Z]{6}[0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{3}[A-Z]", re.I)
CF_COLOR = {"confirmed": "var(--ok)", "measured": "var(--accent)",
            "candidate": "var(--warn)", "unknown": "var(--muted)"}

CSS = """
:root{--bg:#fafaf8;--fg:#1a1a1a;--muted:#5b5b56;--card:#fff;--line:#e3e2dd;
--accent:#1a5fb4;--ok:#1a7a3c;--warn:#b26a00;--bad:#b3261e;--chip:#eef1f6}
@media (prefers-color-scheme: dark){:root{--bg:#161614;--fg:#ececea;--muted:#a6a69e;
--card:#201f1d;--line:#3a3934;--accent:#7cb2ec;--ok:#59c27c;--warn:#e2a14a;--bad:#ef7b74;--chip:#2a2e36}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1080px;margin:0 auto;padding:16px 16px 48px}
h1{font-size:24px;margin:10px 0 4px}h2{font-size:18px;margin:26px 0 8px}
.muted{color:var(--muted)}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:16px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.card .n{font-size:24px;font-weight:700}.card .l{color:var(--muted);font-size:12.5px}
table{border-collapse:collapse;width:100%;margin:8px 0;background:var(--card);font-size:13.5px}
th,td{border:1px solid var(--line);padding:5px 8px;text-align:left}th{background:var(--chip)}
td.num,th.num{text-align:right}
.bar{display:flex;height:13px;border-radius:7px;overflow:hidden;border:1px solid var(--line);background:var(--chip)}
.bar div{height:100%}
.tw{max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch;margin:8px 0}.tw>table{margin:0}
code{overflow-wrap:anywhere}td.num,th.num{white-space:nowrap}a{color:var(--accent)}
footer{margin-top:36px;color:var(--muted);font-size:12.5px;border-top:1px solid var(--line);padding-top:10px}
"""


def esc(s):
    return html.escape(str(s or ""))


def fmt(n) -> str:
    return f"{n or 0:,}".replace(",", ".")


# classi della riconciliazione IPA (codici di lavoro/indicepa-expand/expand.sqlite, etichette italiane)
STATUS_LABEL = {"not_in_ipa_known": "assente da IndicePA (riconciliazione dell'11/11 sul codice fiscale)",
                "in_ipa": "già in IndicePA (esce dall'elenco)"}
EMPTY = "non indicata nella fonte"


def bar(parts, total):
    seg = "".join(f'<div style="width:{100*n/total:.2f}%;background:{c}" title="{t}: {n}"></div>'
                  for t, n, c in parts if n)
    return f'<div class="bar">{seg}</div>'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "lavoro" / "indicepa-expand" / "expand.sqlite"))
    ap.add_argument("--out", default=str(ROOT / "build" / "indicepa-expand"))
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db)
    cur = con.cursor()
    tot = cur.execute("SELECT COUNT(*) FROM entities").fetchone()[0]

    cov = {}  # field -> {conf: n entities}
    for field, conf, n in cur.execute(
            "SELECT field, confidence, COUNT(DISTINCT cf) FROM facts GROUP BY field, confidence"):
        cov.setdefault(field, {})[conf] = n
    cov_rows = []
    for f in FIELDS:
        d = cov.get(f, {})
        have = cur.execute("SELECT COUNT(DISTINCT cf) FROM facts WHERE field=?", (f,)).fetchone()[0]
        parts = [(c, d.get(c, 0), CF_COLOR[c]) for c in ("confirmed", "measured", "candidate")]
        parts.append(("mancante", tot - have, "transparent"))
        cov_rows.append(f"<tr><td>{LABEL[f]}</td><td class=num>{fmt(have)}</td>"
                        f"<td class=num>{100*have/tot:.1f}%</td><td style='min-width:220px'>{bar(parts, tot)}</td>"
                        f"<td class=num>{fmt(d.get('confirmed',0))}</td><td class=num>{fmt(d.get('measured',0))}</td>"
                        f"<td class=num>{fmt(d.get('candidate',0))}</td></tr>")

    def group_table(col):
        rows = cur.execute(
            f"SELECT COALESCE(NULLIF(e.{col},''),'{EMPTY}') g, COUNT(*) n, "
            "SUM(EXISTS(SELECT 1 FROM facts f WHERE f.cf=e.cf AND f.field='website' "
            "AND f.confidence IN ('measured','confirmed'))) conf_site "
            f"FROM entities e GROUP BY g ORDER BY n DESC LIMIT 25").fetchall()
        label = category_label if col == "category" else (lambda x: x)
        return "".join(f"<tr><td>{esc(label(g))}</td><td class=num>{fmt(n)}</td><td class=num>{fmt(cs)}</td>"
                       f"<td class=num>{100*(cs or 0)/n:.0f}%</td></tr>" for g, n, cs in rows)

    status_rows = "".join(
        f"<tr><td>{esc(STATUS_LABEL.get(s, s))}</td><td class=num>{fmt(n)}</td></tr>" for s, n in cur.execute(
            "SELECT status, COUNT(*) FROM entities GROUP BY status ORDER BY 2 DESC"))
    snaps = "".join(
        f"<tr><td>{esc(ts)}</td><td>{esc(src)}</td><td class=num>{ne}</td><td class=num>{nf}</td>"
        f"<td class=muted>{esc(note)}</td></tr>" for ts, src, ne, nf, note in
        cur.execute("SELECT * FROM snapshots ORDER BY ts DESC LIMIT 30"))
    # pagina pubblica dal 1/12/2026 sera: del registro si mostrano solo i campi senza dati personali, e mai le righe
    # di persone fisiche (codice fiscale di 16 caratteri)
    logrows = "".join(
        f"<tr><td class=muted>{esc(ts)}</td><td>{esc(cf)}</td><td>{esc(f)}</td>"
        f"<td>{'<span class=muted>valore non mostrato</span>' if f in HIDDEN_LOG_FIELDS else esc(v)[:80]}</td>"
        f"<td class=muted>{esc(src)} · {esc(act)}</td></tr>"
        for ts, cf, f, v, src, act in
        cur.execute("SELECT * FROM log ORDER BY ts DESC LIMIT 60") if not PERSONAL_CF.fullmatch(cf or ""))
    # discovery queue
    q_nosite = cur.execute(
        "SELECT COUNT(*) FROM entities e WHERE NOT EXISTS "
        "(SELECT 1 FROM facts f WHERE f.cf=e.cf AND f.field='website' "
        " AND f.confidence IN ('measured','confirmed')) "
        "AND EXISTS (SELECT 1 FROM facts c WHERE c.cf=e.cf AND c.field='site_check')"
    ).fetchone()[0]
    q_cand = cur.execute(
        "SELECT COUNT(DISTINCT cf) FROM facts WHERE field='website' AND confidence='candidate'"
    ).fetchone()[0]
    checked = cur.execute(
        "SELECT COUNT(DISTINCT cf) FROM facts WHERE field='site_check'").fetchone()[0]
    # enti con sito misurato o confermato: lo stesso conteggio della riga «sito web» della tabella sotto
    site_ok = cur.execute(
        "SELECT COUNT(DISTINCT cf) FROM facts WHERE field='website' AND confidence IN ('measured','confirmed')"
    ).fetchone()[0]
    nolog = cur.execute("SELECT COUNT(*) FROM log").fetchone()[0]

    gen = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    page = f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>indicepa-expand</title><style>{CSS}</style></head><body><main>
<h1>indicepa-expand</h1>
<p class=muted>Ricostruzione dei dati degli enti fuori IndicePA (decisione perimetro-2026-11-11 p.1).
Pagina di lavoro: la base dati della ricostruzione (solo conteggi), con le fonti e il registro delle variazioni.
Verso l'esterno contano solo i fatti <b>confermati</b>; la pagina pubblica, con metodo, norme, elenco e dati
scaricabili riproducibili, è <a href="../public/indicepa-expand/index.html">enti che dovrebbero stare in IndicePA</a>.</p>
<div class=cards>
<div class=card><div class=n>{fmt(tot)}</div><div class=l>enti fuori IPA censiti</div></div>
<div class=card><div class=n>{fmt(checked)}</div><div class=l>enti passati dal crawl di conferma del sito</div></div>
<div class=card><div class=n>{fmt(site_ok)}</div><div class=l>con sito misurato o confermato (riga «sito web» qui sotto)</div></div>
<div class=card><div class=n>{fmt(q_nosite)}</div><div class=l>con sito ancora senza riscontro: coda LLM e motori ({fmt(q_cand)} hanno un sito candidato)</div></div>
<div class=card><div class=n>{fmt(nolog)}</div><div class=l>variazioni nel registro</div></div>
</div>
<h2>Copertura per campo</h2>
<table><tr><th>campo</th><th class=num>enti con dato</th><th class=num>%</th><th>confidenza</th>
<th class=num>confermato</th><th class=num>misurato</th><th class=num>candidato</th></tr>{''.join(cov_rows)}</table>
<h2>Classe (riconciliazione IPA)</h2><table><tr><th>classe</th><th class=num>enti</th></tr>{status_rows}</table>
<h2>Per categoria</h2><table><tr><th>categoria</th><th class=num>enti</th><th class=num>sito ≥ misurato</th><th class=num>%</th></tr>{group_table('category')}</table>
<h2>Per regione</h2><table><tr><th>regione</th><th class=num>enti</th><th class=num>sito ≥ misurato</th><th class=num>%</th></tr>{group_table('region')}</table>
<h2>Snapshot</h2><table><tr><th>ts</th><th>fonte</th><th class=num>enti nuovi</th><th class=num>fatti nuovi</th><th>nota</th></tr>{snaps}</table>
<h2>Ultime variazioni</h2><table><tr><th>ts</th><th>CF</th><th>campo</th><th>valore</th><th>fonte · azione</th></tr>{logrows}</table>
<footer>generato {gen} · db {esc(Path(a.db).name)} · tools/indicepa_expand/</footer>
</main></body></html>"""
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    # sul telefono le tabelle scorrono nel loro contenitore, la pagina no (revisione R1.4 §5)
    page = page.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")
    (out / "index.html").write_text(page, encoding="utf-8")
    print(f"written {out / 'index.html'} ({tot} entities)")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
