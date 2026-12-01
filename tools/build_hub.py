"""Cruscotto interno del progetto (hub): stato, lavori, gate aperti, dashboard e storia.

Genera pagine statiche in `build/` (servite da Caddy con password, vedi `docs/WEB.md`):
  build/index.html    hub: dashboard, lavori in corso, gate ⛔, artifact, ultimi commit
  build/state.html    STATE.md
  build/roadmap.html  ROADMAP.md
  build/public/       pagine pubbliche senza password (decisions/publication-2026-11-18.md)

Solo stdlib, sola lettura dei dati. Uso: .venv/bin/python tools/build_hub.py
"""
from __future__ import annotations

import html
import json
import re
import sqlite3
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visibilita_pa.dashboards.build import inline, md_min  # noqa: E402

OUT = ROOT / "build"

# (path relativo a build/, titolo, descrizione)
DASHBOARDS = [
    ("review-r1-4.html", "Revisione R1.4 delle dashboard (1/12)",
     "Verifica visiva con il Chrome del server: trasparenza-pa.net ha corretto il robots il 29/11, KO non controprovati, totali, telefono"),
    ("finalization.html", "Chiusura del ciclo di novembre",
     "Ritest dall'IP di casa, dataset pronti per il repo dati, dashboard da pubblicare, decisioni di Fabio"),
    ("site-real/index.html", "Transparency Monitor — dati veri (revisione)",
     "Prima versione sui run reali di novembre, interna per la revisione R1.4 con Fabio"),
    ("site/index.html", "Transparency Monitor (dummy)",
     "Dashboard pubbliche con dati finti, in attesa della revisione R1.4 ⛔"),
    ("pvl-level1/index.html", "PVL livello 1 — risultati",
     "Giro 2026-11-pvl: esiti, KO su 3 giorni e controprova da casa (confermati, candidati), host peggiori (uso interno)"),
    ("residential/index.html", "Controprova residenziale",
     "KO dal server riprovati dall'IP di casa: blocchi del datacenter vs siti KO per tutti (uso interno)"),
    ("residential-setup.html", "Tunnel residenziale: installazione",
     "Come installare il tunnel comune del server su un PC di casa (script in public/setup/casa/)"),
    ("indicepa-expand/index.html", "indicepa-expand (interna)",
     "Enti fuori IPA: perimetro, controllo pubblico, siti confermati, coda di discovery"),
    ("public/indicepa-expand/index.html", "Enti che dovrebbero stare in IndicePA (pubblica)",
     "Pagina pubblica: obiettivo, metodo, norme, elenco ricercabile, CSV/JSON con sha256"),
    ("exemptions.html", "Esenzioni PVL",
     "Analisi E1-E15 sui CIG: esenti, non decidibili, non conformità candidate"),
    ("exemptions-2.html", "Esenzioni PVL (v2)", "Seconda versione della dashboard esenzioni"),
    ("foia/index.html", "Accesso civico (sperimentale)",
     "Pilota su ~200 enti: ufficio per l'accesso civico (obbligo) e registro degli accessi (soft law); solo interna"),
]


ERROR_RE = re.compile(r"^Traceback|^\w+(Error|Exception):")


def e(x) -> str:
    return html.escape(str(x))


def ago(ts: float) -> str:
    d = datetime.now(timezone.utc).timestamp() - ts
    if d < 3600:
        return f"{int(d // 60)} min fa"
    if d < 86400:
        return f"{int(d // 3600)} h fa"
    return f"{int(d // 86400)} g fa"


def stamp(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%d/%m %H:%M UTC")


def running(pattern: str) -> bool:
    r = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True)
    return bool(r.stdout.strip())


def tail(path: Path, n: int = 4) -> list[str]:
    try:
        return path.read_text(errors="replace").splitlines()[-n:]
    except OSError:
        return []


def sqlite_count(path: Path, table: str):
    try:
        c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        return c.execute(f"select count(*) from {table}").fetchone()[0]
    except sqlite3.Error:
        return None


def tunnel() -> dict:
    """Tunnel residenziale (SOCKS 127.0.0.1:1080 aperto dal PC di casa): IP d'uscita se risponde."""
    r = subprocess.run(["curl", "-s", "-m", "15", "--socks5-hostname", "127.0.0.1:1080", "https://ifconfig.me"],
                       capture_output=True, text=True)
    ip = r.stdout.strip() if r.returncode == 0 else ""
    return dict(name="Tunnel residenziale (PC di casa)", state="running" if ip else "error",
                detail=f"uscita da {ip}" if ip else "non risponde: PC spento/in sospensione o tunnel.ps1 fermo",
                log="tools/residential/tunnel.ps1", ts=0, lines=[])


def jobs() -> list[dict]:
    """Lavori lunghi noti: stato dedotto da log, processi e basi dati."""
    out = [tunnel()]
    s = ROOT / "lavoro/pvl-level1/2026-11-pvl/summary.json"
    if s.exists():
        d = json.loads(s.read_text())
        conf = d.get("confirmation", {})
        out.append(dict(name="PVL livello 1 — run 2026-11-pvl", state="done",
                        # «confermato» solo dopo la controprova da casa (Fabio 1/12, R1.4): qui il KO è dal server
                        detail=f"{d['rows']:,} misure; KO su 3 giorni dal server {conf.get('confirmed', 0):,} "
                               f"(da controprovare da casa: dashboard PVL livello 1), "
                               f"non riprodotti {conf.get('not_reproduced', 0):,}".replace(",", "."),
                        log="lavoro/pvl-level1/2026-11-pvl/summary.json", ts=s.stat().st_mtime, lines=[]))
    log = ROOT / "log/at-map-cross-pvl.log"
    dbp = ROOT / "lavoro/at-map/cross-pvl-2026-11.sqlite"
    n, pairs = sqlite_count(dbp, "maps"), sqlite_count(dbp, "pairs_done")
    lines = tail(log, 3)
    alive = running("map.py.*cross-pvl|products.at.map cross-pvl")
    state = "running" if alive else ("error" if any(ERROR_RE.search(x) for x in lines) else "stopped")
    out.append(dict(name="cross-pvl — run cross-pvl-2026-11", state=state,
                    detail=(f"{n:,} enti con sezioni AT da link PVL; {pairs or 0:,} / 20.635 coppie esaminate "
                            "dal riavvio del 18/11").replace(",", ".") if n is not None else "",
                    log="log/at-map-cross-pvl.log", ts=log.stat().st_mtime if log.exists() else 0,
                    lines=lines))
    p = ROOT / "log/residential-countercheck.log"
    lines = tail(p, 3)
    st = "running" if running("countercheck.py run") else (
        "done" if (ROOT / "lavoro/residential/countercheck-2026-11.finished").exists() else
        ("error" if any(ERROR_RE.search(x) for x in lines) else "stopped"))
    out.append(dict(name="Controprova residenziale (cross-pvl + PVL L1)", state=st,
                    detail=(f"{sqlite_count(ROOT / 'lavoro/residential/countercheck-2026-11.sqlite', 'results') or 0:,} "
                            "URL provati da casa su 38.297 candidati (campione di 2 per host, tutti se passano)")
                    .replace(",", "."), log="log/residential-countercheck.log",
                    ts=p.stat().st_mtime if p.exists() else 0, lines=lines))
    for name, rel, pat in [
        ("indicepa-expand — crawl di conferma siti", "log/indicepa-expand-confirm.log", "confirm_sites.py"),
        ("indicepa-expand — validazione controllo pubblico", "log/indicepa-expand-control.log", "validate_control.py"),
    ]:
        p = ROOT / rel
        lines = tail(p, 2)
        st = "running" if running(pat) else ("error" if any(ERROR_RE.search(x) for x in lines) else "stopped")
        out.append(dict(name=name, state=st, detail=lines[-1] if lines else "", log=rel,
                        ts=p.stat().st_mtime if p.exists() else 0, lines=[]))
    return out


def gates() -> list[str]:
    """Righe della ROADMAP con ⛔ (decisioni o revisioni attese da Fabio)."""
    rows = []
    for ln in (ROOT / "ROADMAP.md").read_text().splitlines():
        if "⛔" in ln and ln.startswith("|"):
            cells = [c.strip() for c in ln.strip("|").split("|")]
            rows.append(f"<b>{inline(cells[0])}</b> {inline(cells[1])} — {inline(cells[2])}")
    return rows


def git_log(n: int = 25) -> list[tuple[str, str, str]]:
    r = subprocess.run(["git", "-C", str(ROOT), "log", f"-{n}", "--format=%h\t%cs\t%s"],
                       capture_output=True, text=True)
    return [tuple(x.split("\t", 2)) for x in r.stdout.splitlines()]


CSS = """
:root{--bg:#f7f7f5;--card:#fff;--fg:#1d1d1b;--mut:#6b6b66;--line:#e3e2dd;--acc:#2456c9;
--ok:#1f7a4d;--run:#2456c9;--err:#b42318;--stop:#8a6d00;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#141413;--card:#1e1e1c;--fg:#ecebe6;
--mut:#9d9c96;--line:#33322f;--acc:#7aa2ff;--ok:#5cc28f;--run:#7aa2ff;--err:#ff7b6b;--stop:#e0b84a;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
main{max-width:980px;margin:0 auto;padding:16px}a{color:var(--acc)}
header{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:baseline;padding:16px 0 8px}
header h1{font-size:20px;margin:0}header nav a{margin-right:12px}
h2{font-size:16px;margin:28px 0 10px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;min-width:0}
.card b{display:block}.mut{color:var(--mut);font-size:13px}
.st{display:inline-block;font-size:12px;font-weight:600;padding:1px 8px;border-radius:99px;border:1px solid}
.st.done{color:var(--ok)}.st.running{color:var(--run)}.st.error{color:var(--err)}.st.stopped{color:var(--stop)}
pre{white-space:pre-wrap;word-break:break-all;font-size:12px;background:var(--bg);padding:8px;border-radius:6px;margin:6px 0 0}
ul.plain{list-style:none;padding:0;margin:0}ul.plain li{padding:8px 0;border-bottom:1px solid var(--line)}
code{font-size:.9em;background:var(--bg);padding:0 3px;border-radius:3px;word-break:break-word}
table{border-collapse:collapse;display:block;overflow-x:auto;font-size:13px}
td,th{border:1px solid var(--line);padding:4px 6px;vertical-align:top}
.log td:first-child{font-family:ui-monospace,monospace;color:var(--mut)}
.doc p,.doc li{max-width:75ch}.doc{overflow-wrap:anywhere}
"""

STATE_LABEL = {"done": "concluso", "running": "attivo", "error": "fermo con errore", "stopped": "fermo"}


def shell(title: str, body: str) -> str:
    gen = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    return f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{e(title)}</title><style>{CSS}</style></head><body><main>
<header><h1>visibilita-pa</h1><nav><a href="index.html">Hub</a><a href="state.html">STATE</a>
<a href="roadmap.html">ROADMAP</a></nav><span class="mut">generato {gen}</span></header>
{body}</main></body></html>"""


def build_index() -> str:
    b = ["<h2>Dashboard</h2><div class='grid'>"]
    for rel, title, desc in DASHBOARDS:
        p = OUT / rel
        if p.exists():
            b.append(f"<div class='card'><b><a href='{e(rel)}'>{e(title)}</a></b>{e(desc)}"
                     f"<div class='mut'>build {stamp(p.stat().st_mtime)}</div></div>")
    b.append("</div><h2>Lavori lunghi</h2><div class='grid'>")
    for j in jobs():
        logs = f"<pre>{e(chr(10).join(j['lines']))}</pre>" if j["state"] == "error" and j["lines"] else ""
        when = f" · {ago(j['ts'])}" if j["ts"] else ""
        b.append(f"<div class='card'><b>{e(j['name'])}</b><span class='st {j['state']}'>"
                 f"{STATE_LABEL[j['state']]}</span><div>{e(j['detail'])}</div>"
                 f"<div class='mut'><code>{e(j['log'])}</code>{when}</div>{logs}</div>")
    b.append("</div><h2>Gate aperti ⛔ (decisioni di Fabio)</h2><ul class='plain'>")
    b += [f"<li>{g}</li>" for g in gates()]
    b.append("</ul><h2>Pagine pubbliche (senza password)</h2><p><a href='public/index.html'>public/</a>"
             " — Transparency Monitor (dummy), indicepa-expand, Esenzioni PVL, sintesi del 7/11</p>"
             "<h2>Ultimi commit</h2><table class='log'>")
    b += [f"<tr><td>{e(h)}</td><td>{e(d)}</td><td>{e(s)}</td></tr>" for h, d, s in git_log()]
    b.append("</table>")
    return shell("visibilita-pa — hub", "".join(b))


# Pagine rese pubbliche per decisione di Fabio (18/11): link simbolici verso le build, più un indice.
# exemptions-cube.*: cubo aggregato scaricabile dalla pagina pubblica (scritto da dashboards/exemptions.py)
# indicepa-expand non è più un link alla dashboard interna: dal 1/12 ha una pagina pubblica sua
# (tools/indicepa_expand/build_public_page.py, con i file scaricabili del run riproducibile)
PUBLIC_LINKS = ["site", "exemptions.html", "exemptions-cube.csv", "exemptions-cube.json"]
PUBLIC_INDEX = """<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>visibilita-pa — dashboard</title><style>
:root{--bg:#f7f7f5;--card:#fff;--fg:#1d1d1b;--mut:#6b6b66;--line:#e3e2dd;--acc:#2456c9;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#141413;--card:#1e1e1c;--fg:#ecebe6;--mut:#9d9c96;--line:#33322f;--acc:#7aa2ff;color-scheme:dark}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif}main{max-width:760px;margin:0 auto;padding:16px}
a{color:var(--acc)}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:10px 0}
.card b{display:block}.mut{color:var(--mut);font-size:13px}</style></head><body><main>
<h1>visibilita-pa — osservatorio PVL e Amministrazione trasparente</h1>
<p class="mut">Lavori in corso. Stati e conteggi sono <b>proposte non validate</b>: metodo e norme in revisione (validazione giuridica non ancora fatta).</p>
<div class="card"><b><a href="site/index.html">Transparency Monitor</a></b>Disegno delle dashboard pubbliche, con <b>dati finti</b>.</div>
<div class="card"><b><a href="indicepa-expand/index.html">Enti che dovrebbero stare in IndicePA</a></b>Stazioni appaltanti assenti da IndicePA con obblighi di trasparenza: metodo, norme, elenco ricercabile e dati scaricabili.</div>
<div class="card"><b><a href="monitoraggio-2026-11-07.html">Monitoraggio PVL e AT (sintesi 7/11)</a></b>Sintesi di metodo: tunnel residenziale, difformità registrate, prova su quattro livelli. Datata 7/11.</div>
<div class="card"><b><a href="exemptions.html">Esenzioni PVL</a></b>CIG dal 2024 senza avviso o senza link: famiglie e stato di esenzione proposto.</div>
</main></body></html>
"""


def build_public() -> None:
    pub = OUT / "public"
    pub.mkdir(exist_ok=True)
    for name in PUBLIC_LINKS:
        link = pub / name
        if not link.is_symlink():
            link.symlink_to(Path("..") / name)
    (pub / "index.html").write_text(PUBLIC_INDEX, encoding="utf-8")
    try:  # pagina pubblica di indicepa-expand: un errore qui non deve fermare l'hub
        sys.path.insert(0, str(ROOT / "tools" / "indicepa_expand"))
        import build_public_page
        build_public_page.build(out=pub / "indicepa-expand")
    except Exception as exc:  # noqa: BLE001
        print(f"indicepa-expand pubblica non rigenerata: {type(exc).__name__}: {exc}", file=sys.stderr)
    # rapporti statici versionati (ex artifact claude.ai): docs/web/*.html
    for f in sorted((ROOT / "docs" / "web").glob("*.html")):
        (pub / f.name).write_bytes(f.read_bytes())


def main() -> int:
    OUT.mkdir(exist_ok=True)
    (OUT / "index.html").write_text(build_index(), encoding="utf-8")
    for src, dest in [("STATE.md", "state.html"), ("ROADMAP.md", "roadmap.html"),
                      ("docs/RESIDENTIAL-SETUP.md", "residential-setup.html"),
                      ("docs/FINALIZATION-2026-11.md", "finalization.html"),
                      ("docs/REVIEW-R1.4-2026-12.md", "review-r1-4.html")]:
        body = f"<div class='doc'>{md_min((ROOT / src).read_text())}</div>"
        (OUT / dest).write_text(shell(f"visibilita-pa — {src}", body), encoding="utf-8")
    # tunnel scripts to download on a new home PC: public (Fabio 24/11, the password did not work from
    # PowerShell); they hold no secret, the server only accepts SSH keys authorized one by one
    # since 24/11 the shared service of the server (/opt/residenziale, user `residenziale`) is the only
    # tunnel: two tunnels on the same port 1080 were fighting each other
    casa = OUT / "public" / "setup" / "casa"
    casa.mkdir(parents=True, exist_ok=True)
    for src in Path("/opt/residenziale/casa").glob("*"):
        shutil.copyfile(src, casa / src.name)
    for old in (OUT / "setup", OUT / "public" / "setup"):
        for name in ("tunnel.ps1", "install-tunnel.ps1"):
            (old / name).unlink(missing_ok=True)
    build_public()
    try:  # pilota accesso civico: solo nell'hub con password, mai in /public; un errore non ferma l'hub
        from visibilita_pa.dashboards import foia
        foia.build()
    except Exception as exc:  # noqa: BLE001
        print(f"accesso civico (sperimentale) non rigenerata: {type(exc).__name__}: {exc}", file=sys.stderr)
    print(f"hub scritto in {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
