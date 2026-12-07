"""Cruscotto del progetto (hub): stato, lavori, gate aperti, dashboard e storia.

Genera pagine statiche in `build/`, servite da Caddy (vedi `docs/WEB.md`). Dal 1/12/2026 sera tutto il cruscotto è
pubblico, senza password (decisione di Fabio, decisions/publication-2026-12-01.md; prima solo /public/, decisione
del 18/11): quello che finisce in `build/` deve poter essere letto da chiunque.
  build/index.html    hub: dashboard, lavori in corso, gate ⛔, ultimi commit
  build/state.html    STATE.md (e gli altri documenti resi qui sotto)
  build/roadmap.html  ROADMAP.md
  build/public/       indice di tutte le dashboard; link simbolici verso le build (site-real, pvl-level1,
                      residential, foia, site, exemptions…), pagina pubblica di indicepa-expand, rapporti statici

Regole per ciò che si pubblica (core/privacy.py):
  - l'uscita del tunnel residenziale non si scrive mai (è la connessione di casa di una persona): la card del tunnel
    dice solo se l'uscita è residenziale; gli IPv4 pubblici nei documenti resi e nelle code dei log diventano
    «[IP omesso]», tranne quello del server;
  - da /opt/residenziale/casa si copiano solo gli script del tunnel (niente copie .bak).

Solo stdlib, sola lettura dei dati. Uso: .venv/bin/python tools/build_hub.py
"""
from __future__ import annotations

import html
import json
import os
import re
import sqlite3
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core.privacy import SERVER_IPS, mask_ipv4  # noqa: E402
from visibilita_pa.dashboards.build import inline, md_min  # noqa: E402

OUT = ROOT / "build"

# (path relativo a build/, titolo, descrizione). exemptions-2.html (v2 del 5/11, senza generatore, con l'avviso
# «Uso interno») e i resti della revisione R1.4 di build/real/ sono in lavoro/web-archive-2026-12-01/, fuori dal sito
DASHBOARDS = [
    ("site-real/index.html", "Transparency Monitor — dati veri",
     "Run reali di novembre 2026, pubblico dal 1/12 sera (anche in public/site-real/); stati proposti, non validati (R2.5)"),
    ("pvl-level1/index.html", "PVL livello 1 — risultati",
     "Giro 2026-11-pvl: esiti, KO su 3 giorni e controprova residenziale (confermati, candidati), host peggiori"),
    ("residential/index.html", "Controprova residenziale",
     "KO dal server riprovati da una connessione residenziale: blocchi del datacenter vs siti KO per tutti"),
    ("foia/index.html", "Accesso civico (sperimentale)",
     "Pilota su ~200 enti: ufficio per l'accesso civico (obbligo) e registro degli accessi (soft law); esiti non validati"),
    ("public/presentazione/index.html", "Presentazione del progetto (16 slide, anche PDF)",
     "Deck per presentare il Monitor; si rigenera con tools/build_presentation.py (numeri datati, PDF incluso)"),
    ("public/indicepa-expand/index.html", "Enti che dovrebbero stare in IndicePA",
     "Obiettivo, metodo, norme, elenco ricercabile, CSV/JSON con sha256"),
    ("public/indicepa-arricchito/index.html", "IndicePA arricchito (rilascio mensile)",
     "Unione dei dati per ente dei progetti oltre IndicePA: ponte CF-codice IPA, conflitti, discrepanze, download"),
    ("indicepa-expand/index.html", "indicepa-expand — base dati",
     "Enti fuori IPA: perimetro, controllo pubblico, siti confermati, coda di discovery"),
    ("exemptions.html", "Esenzioni PVL",
     "Analisi E1-E15 sui CIG: esenti, non decidibili, non conformità candidate"),
    ("site/index.html", "Transparency Monitor — disegno R1.4 con dati finti",
     "Il disegno delle dashboard con nomi e numeri inventati (anche in public/site/, link già condivisi)"),
    ("review-r1-4.html", "Revisione R1.4 delle dashboard (1/12)",
     "Verifica visiva con il Chrome del server: trasparenza-pa.net ha corretto il robots il 29/11, KO non controprovati, totali, telefono"),
    ("finalization.html", "Chiusura del ciclo di novembre",
     "Ritest residenziale, dataset pronti per il repo dati, dashboard da pubblicare, decisioni di Fabio"),
    ("residential-setup.html", "Tunnel residenziale: installazione",
     "Come installare il tunnel comune del server su un PC (script in public/setup/casa/)"),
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
    """Tunnel residenziale (SOCKS locale aperto da un PC di casa): se risponde e se esce da un IP diverso da quello
    del server. L'IP d'uscita non si scrive mai: l'hub è pubblico (decisions/publication-2026-12-01.md)."""
    r = subprocess.run(["curl", "-s", "-m", "15", "--socks5-hostname", "127.0.0.1:1080", "https://ifconfig.me"],
                       capture_output=True, text=True)
    ip = r.stdout.strip() if r.returncode == 0 else ""
    detail = ("uscita residenziale attiva" if ip and ip not in SERVER_IPS else
              "risponde, ma esce dall'IP del server" if ip else
              "non risponde: PC spento/in sospensione o tunnel.ps1 fermo")
    return dict(name="Tunnel residenziale", state="running" if ip else "error", detail=detail,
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
                            "URL provati dalla connessione residenziale su 38.297 candidati (campione di 2 per host, "
                            "tutti se passano)")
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
    # le code dei log escono sull'hub pubblico: nessun IPv4 pubblico (es. «exit ip» della controprova)
    for j in out:
        j["detail"], j["lines"] = mask_ipv4(j["detail"]), [mask_ipv4(x) for x in j["lines"]]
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

TUNNEL_SCRIPT_SUFFIXES = {".ps1", ".cmd"}  # script del tunnel copiati in public/setup/casa/

STATE_LABEL = {"done": "concluso", "running": "attivo", "error": "fermo con errore", "stopped": "fermo"}


def shell(title: str, body: str) -> str:
    gen = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    return f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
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
    b.append("</ul><h2>Indice pubblico</h2><p><a href='public/index.html'>public/</a>"
             " — tutte le dashboard, con il Transparency Monitor sui dati veri come prima voce. Dal 1/12/2026 sera "
             "tutto il cruscotto è senza password (decisions/publication-2026-12-01.md).</p>"
             "<h2>Ultimi commit</h2><table class='log'>")
    b += [f"<tr><td>{e(h)}</td><td>{e(d)}</td><td>{e(s)}</td></tr>" for h, d, s in git_log()]
    b.append("</table>")
    return shell("visibilita-pa — hub", "".join(b))


# /public/: link simbolici verso le build, più un indice (decisioni di Fabio del 18/11 e del 1/12/2026 sera).
# - site resta il disegno R1.4 con dati finti: i link a /public/site/ condivisi dal 18/11 non si rompono
#   (rup.html e le schede finte esistono solo lì); il Monitor sui dati veri è /public/site-real/;
# - presentazione è una cartella vera, scritta da tools/build_presentation.py (lanciato a mano: HTML e PDF insieme,
#   con i numeri del momento datati), non dall'hub, così deck e PDF restano uguali fra loro;
# - pvl-level1, residential, foia: dal 1/12 sera pubblici (i loro «← hub» portano a questo indice);
# - exemptions-cube.*: cubo aggregato scaricabile dalla pagina pubblica (scritto da dashboards/exemptions.py);
# - indicepa-expand è una cartella vera, non un link: pagina pubblica sua (tools/indicepa_expand/build_public_page.py,
#   con i file scaricabili del run riproducibile); la base dati di lavoro è /indicepa-expand/.
# Hub, STATE e ROADMAP stanno fuori da /public/ (i loro link relativi puntano alla radice): l'indice li collega con
# «../», che funziona perché anche la radice è senza password.
PUBLIC_LINKS = ["site", "site-real", "pvl-level1", "residential", "foia", "exemptions.html", "exemptions-cube.csv",
                "exemptions-cube.json"]
PUBLIC_INDEX = """<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:,">
<title>Transparency Monitor — dashboard</title><style>
:root{--bg:#f7f7f5;--card:#fff;--fg:#1d1d1b;--mut:#6b6b66;--line:#e3e2dd;--acc:#2456c9;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#141413;--card:#1e1e1c;--fg:#ecebe6;--mut:#9d9c96;--line:#33322f;--acc:#7aa2ff;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif}
main{max-width:760px;margin:0 auto;padding:16px}a{color:var(--acc);overflow-wrap:anywhere}
h2{font-size:15px;margin:26px 0 6px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut)}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:10px 0}
.card b{display:block}.mut{color:var(--mut);font-size:13px}</style></head><body><main>
<h1>Transparency Monitor — osservatorio PVL e Amministrazione trasparente</h1>
<p class="mut">Progetto visibilita-pa, lavori in corso. Stati e conteggi sono <b>proposti, non validati</b>: metodo e
norme sono in revisione e la validazione giuridica (R2.5) non è ancora fatta. Ciò che non è misurato è ignoto, mai una
violazione.</p>
<h2>Dati veri</h2>
<div class="card"><b><a href="site-real/index.html">Transparency Monitor — dati di novembre 2026</a></b>Sezioni
«Amministrazione trasparente» e Pubblicità a valore legale (PVL) degli enti del perimetro IndicePA: panoramica, schede
per ente, piattaforme, violazioni proposte, cambiamenti, metodo.</div>
<div class="card"><b><a href="pvl-level1/index.html">PVL livello 1 — raggiungibilità dei link</a></b>Giro
2026-11-pvl: link ai documenti di gara pubblicati in PVL, KO su 3 giorni dal server e controprova residenziale.</div>
<div class="card"><b><a href="residential/index.html">Controprova residenziale</a></b>URL KO dal server riprovati da
una connessione residenziale: blocchi riservati ai datacenter e siti irraggiungibili per tutti.</div>
<div class="card"><b><a href="foia/index.html">Accesso civico (sperimentale)</a></b>Pilota su 200 enti: ufficio per
l'accesso civico e registro degli accessi. Misura sperimentale, esiti non validati e fuori dal Monitor.</div>
<div class="card"><b><a href="indicepa-expand/index.html">Enti che dovrebbero stare in IndicePA</a></b>Stazioni
appaltanti assenti da IndicePA con obblighi di trasparenza: metodo, norme, elenco ricercabile e dati scaricabili.</div>
<div class="card"><b><a href="indicepa-arricchito/index.html">IndicePA arricchito — rilascio mensile</a></b>Ciò che
i progetti sanno sugli enti oltre IndicePA, con provenienza per valore: ponte CF ↔ codice IPA, conflitti fra progetti,
discrepanze con IndicePA, indicatori; CSV, Parquet, JSON (CC BY-SA 4.0).</div>
<div class="card"><b><a href="../indicepa-expand/index.html">indicepa-expand — base dati</a></b>La base dati della
ricostruzione degli enti fuori IndicePA: copertura per campo, fonti e registro delle variazioni.</div>
<div class="card"><b><a href="esenzioni-pvl-domande.html">Accordi quadro e convenzioni: le domande aperte</a></b>
Articolo (7/12): quando un contratto attuativo deve avere il suo avviso con link? I numeri, che cosa dice la legge e
le nove domande a cui serve una risposta giuridica.</div>
<div class="card"><b><a href="exemptions.html">Esenzioni PVL</a></b>CIG dal 2024 senza avviso o senza link: famiglie e
stato di esenzione proposto.</div>
<h2>Metodo e disegno</h2>
<div class="card"><b><a href="presentazione/index.html">Presentazione del progetto</a></b>Il Monitor in 16 slide:
problema, perimetro, imbuto, rigore delle conferme, risultati datati, prove, ciclo continuo, accesso civico e
whistleblowing, roadmap. Frecce o swipe per scorrere; anche in <a href="presentazione/presentazione.pdf">PDF</a>.</div>
<div class="card"><b><a href="percorsi/index.html">Percorsi probatori</a></b>Come si arriva a dire «non in regola»:
imbuti AT e PVL con i numeri veri, matrice degli stati (percorso, tentativi, prove, conferma), KPI, valore peritale
delle prove, andamento nel tempo; accesso civico e whistleblowing nello stesso quadro.</div>
<div class="card"><b><a href="monitoraggio-2026-11-07.html">Monitoraggio PVL e AT (sintesi 7/11)</a></b>Sintesi di
metodo: tunnel residenziale, difformità registrate, prova su quattro livelli. Datata 7/11.</div>
<div class="card"><b><a href="site/index.html">Transparency Monitor — disegno R1.4 con dati finti</a></b>Il disegno
delle dashboard con nomi e numeri inventati, rimasto per i link già condivisi.</div>
<h2>Stato dei lavori</h2>
<div class="card"><b><a href="../index.html">Hub del progetto</a></b>Lavori in corso, gate aperti, tutte le dashboard,
ultimi commit.</div>
<div class="card"><b><a href="../state.html">STATE</a></b> · <a href="../roadmap.html">ROADMAP</a> ·
<a href="../review-r1-4.html">revisione R1.4</a> · <a href="../finalization.html">chiusura del ciclo di novembre</a></div>
<p class="mut">Codice e dati: <a href="https://github.com/mxmap-it/transparency-monitor">github.com/mxmap-it/transparency-monitor</a>
(dati CC BY 4.0).</p>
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
    try:  # pagina pubblica dell'IndicePA arricchito (issue #4): un errore qui non deve fermare l'hub
        import importlib.util  # stesso nome di modulo di indicepa_expand: si carica dal percorso
        spec = importlib.util.spec_from_file_location(
            "enriched_public_page", ROOT / "tools" / "indicepa_enriched" / "build_public_page.py")
        enriched_page = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(enriched_page)
        enriched_page.build(out=pub / "indicepa-arricchito")
    except Exception as exc:  # noqa: BLE001
        print(f"indicepa-arricchito pubblica non rigenerata: {type(exc).__name__}: {exc}", file=sys.stderr)
    try:  # percorsi probatori (docs/PERCORSI-PROBATORI.md): imbuti e KPI dai DB dei lavori, in sola lettura
        import importlib.util
        spec = importlib.util.spec_from_file_location("paths_page", ROOT / "tools" / "build_paths_page.py")
        paths_page = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(paths_page)
        paths_page.build(out=pub / "percorsi")
    except Exception as exc:  # noqa: BLE001
        print(f"percorsi probatori non rigenerata: {type(exc).__name__}: {exc}", file=sys.stderr)
    # rapporti statici versionati (ex artifact claude.ai): docs/web/*.html
    for f in sorted((ROOT / "docs" / "web").glob("*.html")):
        (pub / f.name).write_bytes(f.read_bytes())


PROVISIONAL_ID = "avviso-provvisorio"
PROVISIONAL_HTML = (f'<div id="{PROVISIONAL_ID}" style="margin:0;padding:10px 16px;background:#fff4d6;color:#4a3500;'
                    'border-bottom:2px solid #e0a800;font:14px/1.45 system-ui,sans-serif">⚠ <b>Lavori in corso.</b> '
                    'Le analisi sono ancora in corso e cambiano in modo significativo: <b>tutti i dati di questa '
                    'pagina sono assolutamente provvisori</b>. Un ente segnato qui non è ancora accertato come non '
                    'conforme.</div>')
# il Monitor (site-real) e il disegno con dati finti (site) hanno l'avviso dal loro generatore; setup e slide no
PROVISIONAL_SKIP = {"site", "site-real", "setup", "presentazione"}
SUPERSEDED_HTML = ('<div style="margin:0;padding:10px 16px;background:#fde2e1;color:#5c0b07;border-bottom:2px solid '
                   '#c62828;font:14px/1.45 system-ui,sans-serif">⛔ <b>Sintesi superata.</b> Questa sintesi del 7/11/2026 '
                   'resta pubblicata per trasparenza, ma i suoi numeri sono stati superati dai giri di dicembre (per '
                   'esempio i «confermati» C2/C3 precedono la decisione del 1/12). I dati correnti sono nel '
                   '<a href="site-real/">Monitor</a>.</div>')


def add_provisional_notice(pub: Path) -> int:
    """Avviso «dati assolutamente provvisori» subito dopo <body> in ogni pagina pubblica che non l'ha già
    (Fabio, D10, 7/12/2026: tutto resta pubblicato, con l'avviso). Idempotente: si riconosce dall'id."""
    n = 0
    for root, dirs, files in os.walk(pub, followlinks=True):  # pvl-level1, foia, residential sono link
        if Path(root) == pub:
            dirs[:] = [d for d in dirs if d not in PROVISIONAL_SKIP]
        for name in files:
            if name.endswith(".html"):
                n += _add_notice(Path(root) / name)
    return n


def _add_notice(f: Path) -> int:
    try:
        html = f.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return 0
    if PROVISIONAL_ID in html:
        return 0
    notice = PROVISIONAL_HTML
    if f.name.startswith("monitoraggio-2026-11-07"):
        notice = SUPERSEDED_HTML + notice
    m = re.search(r"<body[^>]*>", html, re.I)
    html = html[:m.end()] + notice + html[m.end():] if m else notice + html
    f.write_text(html, encoding="utf-8")
    return 1


def main() -> int:
    OUT.mkdir(exist_ok=True)
    (OUT / "index.html").write_text(build_index(), encoding="utf-8")
    for src, dest in [("STATE.md", "state.html"), ("ROADMAP.md", "roadmap.html"),
                      ("docs/RESIDENTIAL-SETUP.md", "residential-setup.html"),
                      ("docs/FINALIZATION-2026-11.md", "finalization.html"),
                      ("docs/REVIEW-R1.4-2026-12.md", "review-r1-4.html")]:
        body = f"<div class='doc'>{md_min(mask_ipv4((ROOT / src).read_text()))}</div>"
        (OUT / dest).write_text(shell(f"visibilita-pa — {src}", body), encoding="utf-8")
    # tunnel scripts to download on a new home PC: public (Fabio 24/11, the password did not work from
    # PowerShell); they hold no secret, the server only accepts SSH keys authorized one by one
    # since 24/11 the shared service of the server (/opt/residenziale, user `residenziale`) is the only
    # tunnel: two tunnels on the same port 1080 were fighting each other
    # solo gli script, mai le copie di riserva (*.bak*) che restano nella cartella di origine
    casa = OUT / "public" / "setup" / "casa"
    casa.mkdir(parents=True, exist_ok=True)
    for src in Path("/opt/residenziale/casa").glob("*"):
        if src.suffix in TUNNEL_SCRIPT_SUFFIXES and src.is_file():
            shutil.copyfile(src, casa / src.name)
    for stale in casa.glob("*"):
        if stale.suffix not in TUNNEL_SCRIPT_SUFFIXES:
            stale.unlink()
    for old in (OUT / "setup", OUT / "public" / "setup"):
        for name in ("tunnel.ps1", "install-tunnel.ps1"):
            (old / name).unlink(missing_ok=True)
    build_public()
    try:  # pilota accesso civico (sperimentale, pubblico dal 1/12 sera); un errore non ferma l'hub
        from visibilita_pa.dashboards import foia
        foia.build()
    except Exception as exc:  # noqa: BLE001
        print(f"accesso civico (sperimentale) non rigenerata: {type(exc).__name__}: {exc}", file=sys.stderr)
    try:  # pagine del portale del Monitor (documentazione, roadmap…): seguono i commit, ogni ora
        from visibilita_pa.dashboards import portal
        if (OUT / "site-real" / "bi").exists():
            portal.rebuild(OUT / "site-real", OUT / "real" / "run.json")
    except Exception as exc:  # noqa: BLE001
        print(f"pagine del portale non rigenerate: {type(exc).__name__}: {exc}", file=sys.stderr)
    add_provisional_notice(OUT / "public")  # per ultimo: dopo ogni pagina rigenerata
    print(f"hub scritto in {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
