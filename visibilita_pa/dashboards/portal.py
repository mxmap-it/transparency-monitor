"""Portale di Transparency Monitor con Bootstrap Italia (Fabio, 7/12/2026).

Cornice comune delle pagine (header, menu, footer di Bootstrap Italia 2.18.3, logo del progetto) e pagine del portale:
documentazione dei metodi, lavori in corso quasi in tempo reale, roadmap e attività da avviare, segnalazioni (le
interfacce finali della verifica partecipata), comunità. Le pagine dei dati restano in `build.py`.

Bootstrap Italia è copiato nel sito (`bi/`) da `lavoro/vendor/bi-2.18.3/` (tarball npm, sha256 in
`tools/vendor_bootstrap_italia.sh`): le icone SVG non si caricano da un altro dominio. Il sito è di un progetto civico
indipendente: l'header lo dice in chiaro, perché la grafica è quella dei siti della PA.
"""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BI_VERSION = "2.18.3"
BI_DIST = ROOT / "lavoro" / "vendor" / f"bi-{BI_VERSION}" / "package" / "dist"
ASSETS = Path(__file__).resolve().parent / "assets"
IDENTITY = json.loads((ROOT / "brand" / "identity.json").read_text(encoding="utf-8"))  # fonte unica (Fabio 14/12)
REPO = IDENTITY["repo"]
SITE_URL = ("https://" + IDENTITY["domain"].strip("/") + "/") if IDENTITY.get("domain") else IDENTITY["base_url"]
BOT_URL = f"https://t.me/{IDENTITY['telegram_bot']}"
STATUS_JSON = ROOT / "build" / "public" / "status" / "status.json"
TELEGRAM = IDENTITY["telegram_group_url"]  # gruppo Telegram della comunità (Fabio, 7/12 e 14/12/2026)
ISSUES = f"{REPO}/issues"

# menu principale: (voce, link) oppure (voce, [(voce, link), ...]) per un menu a tendina
def nav_items(run: dict) -> list:
    data = [("Enti", "enti/index.html"), ("Violazioni", "violazioni.html"), ("Pubblicità a valore legale", "pvl.html"),
            ("Piattaforme", "piattaforme.html"),
            ("Cambiamenti", "cambiamenti.html"), ("Articoli", "articoli.html"), ("Come verificare", "verifica.html")]
    if run.get("rup", True):
        data.append(("RUP", "rup.html"))
    data.insert(5, ("Approfondimento sulla confidenza", "approfondimento.html"))
    return [("Panoramica", "index.html"), ("Dati", data), ("Statistiche", "statistiche.html"),
            ("Segnalazioni", "segnalazioni.html"), ("Lavori in corso", "lavori.html"), ("Come funziona", "come-funziona.html"),
            ("Roadmap", "roadmap.html"), ("Documentazione", "documentazione/index.html"), ("Comunità", "comunita.html")]


def e(x) -> str:
    return html.escape(str(x if x is not None else ""))


def icon(name: str, up: str, cls: str = "icon") -> str:
    return f'<svg class="{cls}" aria-hidden="true"><use href="{up}bi/svg/sprites.svg#{name}"></use></svg>'


def _nav(run: dict, rel: str, up: str) -> str:
    out = []
    for i, (label, target) in enumerate(nav_items(run)):
        if isinstance(target, list):
            act = any(rel == t for _, t in target)
            links = "".join(f'<li><a class="dropdown-item list-item{" active" if rel == t else ""}" href="{up}{t}">'
                            f'<span>{e(lab)}</span></a></li>' for lab, t in target)
            out.append(f'<li class="nav-item dropdown"><a class="nav-link dropdown-toggle{" active" if act else ""}" '
                       f'href="#" role="button" data-bs-toggle="dropdown" aria-expanded="false" id="dd{i}">'
                       f'<span>{e(label)}</span>{icon("it-expand", up, "icon icon-xs")}</a>'
                       f'<div class="dropdown-menu" aria-labelledby="dd{i}"><div class="link-list-wrapper">'
                       f'<ul class="link-list">{links}</ul></div></div></li>')
        else:
            act = rel == target or (target.endswith("/index.html") and rel.startswith(target.rsplit("/", 1)[0] + "/"))
            cur = ' aria-current="page"' if act else ""
            out.append(f'<li class="nav-item"><a class="nav-link{" active" if act else ""}" href="{up}{target}"{cur}>'
                       f'<span>{e(label)}</span></a></li>')
    return "".join(out)


def header(run: dict, rel: str, up: str) -> str:
    return f"""<header class="it-header-wrapper" data-bs-target="#header-nav-wrapper">
<div class="it-header-slim-wrapper"><div class="container"><div class="row"><div class="col-12">
<div class="it-header-slim-wrapper-content">
<span class="navbar-brand tm-slim">Progetto civico indipendente<span class="d-none d-md-inline"> · non è un sito della pubblica amministrazione</span></span>
<div class="it-header-slim-right-zone"><div class="d-flex align-items-center" style="gap:1rem">
<a class="text-white text-decoration-none d-inline-flex align-items-center" href="{TELEGRAM}" target="_blank" rel="noopener"
 title="Gruppo Telegram">{icon("it-telegram", up, "icon icon-sm icon-white me-1")}<span class="d-none d-sm-inline">Telegram</span></a>
<a class="text-white text-decoration-none d-inline-flex align-items-center" href="{REPO}" target="_blank" rel="noopener"
 title="Repository GitHub">{icon("it-github", up, "icon icon-sm icon-white me-1")}<span class="d-none d-sm-inline">GitHub</span></a>
</div></div>
</div></div></div></div></div>
<div class="it-nav-wrapper">
<div class="it-header-center-wrapper"><div class="container"><div class="row"><div class="col-12">
<div class="it-header-center-content-wrapper">
<div class="it-brand-wrapper"><a href="{up}index.html">
<img class="icon tm-logo" src="{up}logo-mark-white.svg" alt="" width="48" height="48">
<div class="it-brand-text"><div class="it-brand-title">Transparency Monitor</div>
<div class="it-brand-tagline d-none d-md-block">Osservatorio civico su trasparenza e pubblicità degli enti pubblici</div>
</div></a></div>
<div class="it-right-zone"><a class="btn btn-outline-light btn-sm d-none d-md-inline-block" href="{TELEGRAM}"
 target="_blank" rel="noopener">Partecipa su Telegram</a></div>
</div></div></div></div></div>
<div class="it-header-navbar-wrapper" id="header-nav-wrapper"><div class="container"><div class="row"><div class="col-12">
<nav class="navbar navbar-expand-lg has-megamenu" aria-label="Navigazione principale">
<button class="custom-navbar-toggler" type="button" aria-controls="nav0" aria-expanded="false"
 aria-label="Mostra o nascondi la navigazione" data-bs-target="#nav0" data-bs-toggle="navbarcollapsible">
{icon("it-burger", up)}</button>
<div class="navbar-collapsable" id="nav0" style="display:none">
<div class="overlay" style="display:none"></div>
<div class="close-div"><button class="btn close-menu" type="button"><span class="visually-hidden">Nascondi la
navigazione</span>{icon("it-close-big", up)}</button></div>
<div class="menu-wrapper"><a href="{up}index.html" aria-hidden="true" tabindex="-1" class="logo-hamburger">
<img src="{up}logo-mark.svg" alt="" width="40" height="40"><span class="ms-2 fw-semibold">Transparency Monitor</span></a>
<ul class="navbar-nav">{_nav(run, rel, up)}</ul></div>
</div></nav></div></div></div></div>
</div></header>"""


def footer(run: dict, up: str, run_line: str) -> str:
    cols = [("Dati", [("Panoramica", "index.html"), ("Enti", "enti/index.html"), ("Violazioni", "violazioni.html"),
                      ("Statistiche avanzate", "statistiche.html"), ("Open data", f"{REPO}/tree/main/data")]),
            ("Metodo", [("Come funziona", "come-funziona.html"), ("Documentazione", "documentazione/index.html"), ("Metodo di misura", "documentazione/metodo.html"),
                        ("Come verificare", "verifica.html"), ("Percorsi probatori", "documentazione/percorsi-probatori.html")]),
            ("Progetto", [("Lavori in corso", "lavori.html"), ("Roadmap", "roadmap.html"),
                          ("Segnalazioni agli enti", "segnalazioni.html"), ("Comunità", "comunita.html")])]
    html_cols = ""
    for title, links in cols:
        li = "".join(f'<li><a href="{h if h.startswith("http") else up + h}">{e(t)}</a></li>' for t, h in links)
        html_cols += (f'<div class="col-lg-4 col-md-4 pb-2"><h4 class="text-uppercase">{e(title)}</h4>'
                      f'<div class="link-list-wrapper"><ul class="footer-list clearfix">{li}</ul></div></div>')
    return f"""<footer class="it-footer"><div class="it-footer-main"><div class="container">
<section><div class="row clearfix"><div class="col-sm-12"><div class="it-brand-wrapper"><a href="{up}index.html">
<img class="icon tm-logo" src="{up}logo-mark-white.svg" alt="" width="48" height="48">
<div class="it-brand-text"><h2 class="no_toc">Transparency Monitor</h2>
<h3 class="no_toc d-none d-md-block">Misure ripetibili, prove archiviate, dati aperti</h3></div></a></div></div></div></section>
<section class="py-4 border-white border-top"><div class="row">{html_cols}</div></section>
<section class="pb-2"><h4>Seguici su</h4><ul class="list-inline text-left social">
<li class="list-inline-item"><a class="p-2 text-white" href="{TELEGRAM}" target="_blank" rel="noopener">{icon("it-telegram", up, "icon icon-sm icon-white align-top")}<span class="visually-hidden">Telegram</span></a></li>
<li class="list-inline-item"><a class="p-2 text-white" href="{REPO}" target="_blank" rel="noopener">{icon("it-github", up, "icon icon-sm icon-white align-top")}<span class="visually-hidden">GitHub</span></a></li></ul></section>
<section class="pb-4"><p class="tm-run-white">{run_line}</p></section>
</div></div>
<div class="it-footer-small-prints clearfix"><div class="container"><h3 class="visually-hidden">Note</h3>
<ul class="it-footer-small-prints-list list-inline mb-0 d-flex flex-column flex-md-row">
<li class="list-inline-item">Dati CC BY 4.0</li>
<li class="list-inline-item"><a href="{up}brand.html">Logo e brand kit</a></li>
<li class="list-inline-item"><a href="{REPO}" rel="noopener">Codice sorgente</a></li>
<li class="list-inline-item">Grafica: <a href="https://italia.github.io/bootstrap-italia/" rel="noopener">Bootstrap
Italia</a> di Developers Italia</li>
<li class="list-inline-item">Progetto indipendente: nessun legame con ANAC o con gli enti misurati</li>
</ul></div></div></footer>"""


PORTAL_CSS = """
.tm-violation{border-top:1px solid #d9dadb;padding-top:14px;margin-top:22px}
.tm-diagram{margin:12px 0 16px;max-width:760px}.tm-diagram svg{display:block;width:100%;height:auto;
border:1px solid #e6e9f2;border-radius:8px}.tm-diagram figcaption{margin-top:6px}
.tm-vtoc{background:#f5f7fa;border-radius:8px;padding:14px 18px;margin:18px 0}
.tm-yes,.tm-no{border-radius:8px;padding:14px 18px;margin:10px 0;height:calc(100% - 20px)}
.tm-yes{background:#eef8f3;border-left:5px solid #008055}.tm-no{background:#fdf0f2;border-left:5px solid #cc334d}
.tm-steps li{margin-bottom:8px}
@media (max-width:640px){.tm-diagram{overflow-x:auto}.tm-diagram svg{min-width:620px}}
@media (min-width:992px){.logo-hamburger{display:none!important}
.it-header-navbar-wrapper .navbar .navbar-collapsable .navbar-nav li a.nav-link{padding:13px 14px;white-space:nowrap}}
.tm-slim{white-space:normal;font-size:.85rem}
.tm-pillars .card::after,.tm-pillars .card-bg::after,.card.card-bg::after{display:none}
.tm-pillars .card-body,.card.card-bg .card-body{padding:20px}
.tm-logo{width:48px;height:48px}.it-header-center-wrapper .it-brand-wrapper a .icon.tm-logo{width:48px;height:48px}
.tm-hero{background:linear-gradient(135deg,#0066cc 0%,#004d99 100%);color:#fff;border-radius:0 0 16px 16px;
padding:40px 0 34px;margin-bottom:28px}.tm-hero h1{color:#fff;font-size:2.4rem;font-weight:700;margin:0 0 10px}
.tm-hero p{color:#e6f0fa;font-size:1.15rem;max-width:760px}.tm-hero .btn{margin:6px 8px 0 0}
.tm-pillars .card{border-top:4px solid #0066cc}.tm-pillars .card.pvl{border-top-color:#008758}
.tm-pillars .card.foia{border-top-color:#a66300}.tm-pillars .card.wb{border-top-color:#5d7083}
.tm-kpi{font-size:2rem;font-weight:700;line-height:1.1;color:#17324d}.tm-kpi small{display:block;font-size:.85rem;
font-weight:400;color:#5d7083;margin-top:4px}
.tm-run-white{color:#c5d6e8;font-size:.9rem}.tm-run-white a{color:#fff}
.tm-doc{font-size:1.02rem;line-height:1.65}.tm-doc h1{font-size:2rem}.tm-doc h2{font-size:1.5rem;margin-top:2.2rem;
padding-top:.4rem;border-top:1px solid #e3e4e6}.tm-doc h3{font-size:1.2rem;margin-top:1.6rem}
.tm-doc table{font-size:.92rem}.tm-doc pre{background:#f5f6f7;padding:12px;border-radius:6px;font-size:.85rem}
.tm-doc code{background:#f0f6fc;border-radius:4px;padding:1px 4px;font-size:.88em}
.tm-toc{position:sticky;top:12px;max-height:calc(100vh - 24px);overflow:auto;font-size:.9rem}
.tm-toc a{display:block;padding:3px 0;color:#0066cc;text-decoration:none}.tm-toc a.l3{padding-left:14px;font-size:.85rem}
.tm-job{border-left:5px solid #5d7083}.tm-job.running{border-left-color:#0066cc}.tm-job.done{border-left-color:#008758}
.tm-job.waiting{border-left-color:#a66300}.tm-job.ready{border-left-color:#5c6f82}.tm-job.scheduled{border-left-color:#6f42c1}
.tm-job.stopped{border-left-color:#cc334d}.tm-job .last{font-family:"Roboto Mono",monospace;font-size:.8rem;color:#5d7083;
overflow-wrap:anywhere}.tm-job .why{font-size:.9rem;color:#7a4a00;margin:.25rem 0}.tm-job .meta{font-size:.82rem;color:#5d7083}
.tm-job .tags .badge{font-weight:500;margin-right:4px}
.tm-states{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin:14px 0 18px}
.tm-states button{all:unset;cursor:pointer;background:#fff;border:1px solid #e3e4e6;border-top:4px solid #5d7083;
border-radius:8px;padding:10px 12px;text-align:left}.tm-states button[aria-pressed=true]{background:#f0f6fc;
outline:2px solid #0066cc}.tm-states b{display:block;font-size:1.7rem;color:#17324d;line-height:1.1}
.tm-states span{font-size:.85rem;color:#5d7083}.tm-states .running{border-top-color:#0066cc}
.tm-states .ready{border-top-color:#5c6f82}.tm-states .waiting{border-top-color:#a66300}
.tm-states .scheduled{border-top-color:#6f42c1}.tm-states .stopped{border-top-color:#cc334d}.tm-states .done{border-top-color:#008758}
.tm-cond{display:flex;flex-wrap:wrap;gap:8px 18px;font-size:.95rem;margin-bottom:10px}.tm-cond .on{color:#008758;font-weight:600}
.tm-cond .off{color:#a66300;font-weight:600}
.tm-next{list-style:none;padding:0;margin:0;border-left:3px solid #6f42c1}.tm-next li{padding:4px 0 4px 14px;position:relative}
.tm-next li::before{content:"";position:absolute;left:-7px;top:11px;width:11px;height:11px;border-radius:50%;background:#6f42c1}
.tm-next time{font-variant-numeric:tabular-nums;font-weight:600;margin-right:8px}
.tm-flow{counter-reset:s;list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));
gap:14px}.tm-flow li{counter-increment:s;background:#f0f6fc;border-radius:10px;padding:14px 14px 14px 52px;position:relative}
.tm-flow li::before{content:counter(s);position:absolute;left:12px;top:12px;width:30px;height:30px;border-radius:50%;
background:#0066cc;color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center}
.tm-mock{border:2px dashed #a66300;border-radius:12px;padding:18px;background:#fffaf2;position:relative}
.tm-mock::before{content:"Anteprima · non attivo";position:absolute;top:-12px;right:14px;background:#a66300;color:#fff;
font-size:.75rem;font-weight:600;padding:2px 10px;border-radius:999px}
.tm-mail{font-family:"Lora",Georgia,serif;background:#fff;border:1px solid #d9dadb;border-radius:8px;padding:16px 18px}
.tm-bars{width:100%;border-collapse:separate;border-spacing:0 3px;font-size:.92rem}
.tm-bars td{border:0!important;padding:3px 8px!important;vertical-align:middle;background:transparent}
.tm-bars td.lab{width:34%;color:#17324d}.tm-bars td.val{width:15%;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.tm-bars .trk{background:#eef2f6;border-radius:4px;height:14px;position:relative;overflow:hidden}
.tm-bars .fil{height:100%;border-radius:0 4px 4px 0;background:#0066cc;min-width:2px}
.tm-bars tr:hover td{background:#f0f6fc}.tm-bars .fil.ok{background:#008758}.tm-bars .fil.warn{background:#a66300}
.tm-bars .fil.bad{background:#cc334d}.tm-bars .fil.muted{background:#8796a5}
.tm-chart{background:#fff;border:1px solid #e3e4e6;border-radius:10px;padding:16px 18px;margin-bottom:20px}
.tm-chart h3{margin-top:0}.tm-chart .src{font-size:.82rem;color:#5d7083;margin:8px 0 0}
@media (max-width:576px){.tm-bars td.lab{width:42%}}
.tm-tg-strip{background:#08c;color:#fff;border-radius:10px;padding:14px 18px}
.tm-tg-cta{background:#08c;padding:48px 0;margin:40px 0 0}.tm-tg-cta h2{font-size:1.8rem}
.tm-tg-btn{background:#fff;color:#08c}.tm-tg-btn .icon{fill:#08c}.tm-tg-btn:hover{background:#e8f6fd;color:#0077b3}
.tm-tg-fab{position:fixed;right:18px;bottom:18px;z-index:1030;display:inline-flex;align-items:center;gap:8px;
background:#08c;color:#fff;padding:10px 16px;border-radius:999px;box-shadow:0 4px 14px rgba(0,0,0,.28);
text-decoration:none;font-weight:600;font-size:.95rem}.tm-tg-fab .icon{fill:#fff}.tm-tg-fab:hover{color:#fff;background:#0077b3}
.tm-live-dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:#008758;margin-right:6px;
animation:tmpulse 2s infinite}@keyframes tmpulse{0%{opacity:1}50%{opacity:.35}100%{opacity:1}}
@media (prefers-reduced-motion:reduce){.tm-live-dot{animation:none}}
"""


def telegram_cta(up: str) -> str:
    """Invito in evidenza a unirsi al gruppo Telegram (stesso modello di osservatorio.mxmap.it)."""
    return (f'<section class="tm-tg-cta"><div class="container"><div class="row justify-content-center text-center">'
            f'<div class="col-lg-8 text-white">{icon("it-telegram", up, "icon icon-xl icon-white mb-2")}'
            f'<h2 class="text-white mb-2">Partecipa e contribuisci: unisciti su Telegram</h2>'
            f'<p class="mb-4 fs-5">Il gruppo Telegram è prima di tutto un invito a <strong>partecipare e contribuire</strong>:'
            f' segnala un ente misurato male, proponi un miglioramento del metodo, discuti i risultati con la comunità. '
            f'Riceverai anche gli aggiornamenti su misure, dati e articoli.</p>'
            f'<a href="{TELEGRAM}" target="_blank" rel="noopener" class="btn btn-lg fw-bold tm-tg-btn">'
            f'{icon("it-telegram", up, "icon icon-sm me-1")} Unisciti e contribuisci</a>'
            f'<p class="mt-3 mb-0"><a class="text-white" href="{ISSUES}" target="_blank" rel="noopener">oppure apri una '
            f'segnalazione su GitHub</a></p></div></div></div></section>')


def telegram_fab(up: str) -> str:
    return (f'<a class="tm-tg-fab" href="{TELEGRAM}" target="_blank" rel="noopener" aria-label="Unisciti al gruppo '
            f'Telegram di Transparency Monitor">{icon("it-telegram", up, "icon icon-sm")}'
            f'<span class="d-none d-sm-inline">Unisciti su Telegram</span></a>')


def beta_note(up: str) -> str:
    return (f' Aiutaci a completare la <a href="{up}roadmap.html">roadmap</a>: <a href="{ISSUES}" target="_blank" '
            f'rel="noopener">collabora su GitHub Issues</a> e <a href="{TELEGRAM}" target="_blank" rel="noopener">'
            f'unisciti al gruppo Telegram</a>.')


TG_DESCRIPTION = (
    "Transparency Monitor misura in automatico la trasparenza di oltre 23.000 enti pubblici italiani: "
    "Amministrazione trasparente, pubblicità dei contratti (PVL), accesso civico e whistleblowing. Qui si "
    "segnalano errori, si propongono miglioramenti e si discutono i dati. Progetto civico, codice e dati aperti.")


def json_ld(up: str) -> str:
    d = {"@context": "https://schema.org", "@type": "Organization", "name": "Transparency Monitor",
         "description": "Osservatorio civico su trasparenza e pubblicità degli enti pubblici italiani",
         "logo": "logo-512.png", "sameAs": [REPO, TELEGRAM]}
    return f'<script type="application/ld+json">{json.dumps(d, ensure_ascii=False)}</script>'


def build_brand(run: dict, dest: Path, page) -> None:
    files = [("logo-mark.svg", "Marchio, SVG (sfondo trasparente)"), ("logo-mark-white.svg", "Marchio chiaro per fondi "
             "scuri, SVG"), ("logo-512.png", "Marchio, PNG 512×512"), ("logo-192.png", "Marchio, PNG 192×192"),
             ("logo-telegram-640.png", "Avatar quadrato a tutto campo, PNG 640×640 (Telegram, social)"),
             ("logo-avatar.svg", "Avatar quadrato, SVG")]
    cards = "".join(f'<div class="col-6 col-md-4 mb-3"><div class="card card-bg h-100"><div class="card-body text-center">'
                    f'<img src="{f}" alt="" width="120" height="120" style="background:{"#0066cc" if "white" in f else "#f5f6f7"};'
                    f'border-radius:12px;padding:8px"><p class="small mt-2 mb-1">{e(d)}</p>'
                    f'<a href="{f}" download>Scarica</a></div></div></div>' for f, d in files)
    kit = [("avatar-bot.png", "Avatar del bot Telegram, 640×640"), ("avatar-group.png", "Avatar del gruppo, 640×640"),
           ("telegram-bot-description.png", "Immagine della descrizione del bot, 640×360"),
           ("preview-github.png", "Anteprima social di GitHub, 1280×640"), ("preview-social.png", "Anteprima Open Graph, 1200×630"),
           ("cover-x-mastodon.png", "Copertina X e Mastodon, 1500×500"), ("cover-linkedin.png", "Copertina LinkedIn, 1584×396"),
           ("cover-telegram-post.png", "Immagine per i post, 1280×720")]
    kit_html = "".join(f'<div class="col-12 col-md-6 col-lg-4 mb-3"><div class="card card-bg h-100"><div class="card-body">'
                       f'<img src="brand/{f}" alt="{e(d)}" style="width:100%;height:auto;border-radius:8px">'
                       f'<p class="small mt-2 mb-1">{e(d)}</p><a href="brand/{f}" download>Scarica PNG</a> · '
                       f'<a href="brand/{f.replace(".png", ".svg")}" download>SVG</a></div></div></div>' for f, d in kit)
    b = ('<h1>Logo e brand kit</h1><p class="lead">Il marchio di Transparency Monitor: una lente che osserva un grafico, '
         'con la spunta della verifica. Blu <code>#0066CC</code> (Bootstrap Italia), verde <code>#00CF86</code>, '
         'caratteri Titillium Web.</p>' + f'<div class="row">{cards}</div>' +
         '<h2>Uso</h2><ul><li>Il marchio si usa per parlare del progetto e dei suoi dati, citando «Transparency '
         'Monitor».</li><li>Non va usato in modo da far credere che un ente pubblico o ANAC siano autori o promotori '
         'del progetto.</li></ul>'
         '<h2>Kit per i social e Telegram</h2><p>Stessa grafica per sito, bot, gruppo, GitHub e social; si rigenera da '
         '<code>brand/generate.py</code> (fonte: <code>brand/identity.json</code>).</p>' + f'<div class="row">{kit_html}</div>')
    page(dest, "brand.html", "Logo e brand kit", b, run, description="Logo e brand kit di Transparency Monitor.")


def head_assets(up: str) -> str:
    return (f'<link rel="stylesheet" href="{up}bi/css/bootstrap-italia.min.css">'
            f'<link rel="icon" href="{up}logo-mark.svg" type="image/svg+xml">')


def foot_assets(up: str) -> str:
    return (f'<script>window.__PUBLIC_PATH__="{up}bi/fonts"</script>'
            f'<script src="{up}bi/js/bootstrap-italia.bundle.min.js"></script>'
            '<script>window.bootstrap&&bootstrap.loadFonts&&bootstrap.loadFonts()</script>')


def copy_assets(dest: Path) -> None:
    """Bootstrap Italia (css, js, font, icone) e logo nel sito."""
    for f in [*ASSETS.glob("*.svg"), *ASSETS.glob("*.png")]:
        shutil.copyfile(f, dest / f.name)
    kit = ROOT / "brand"  # kit di identità (brand/generate.py): scaricabile dalla pagina Logo e brand kit
    (dest / "brand").mkdir(exist_ok=True)
    for f in [*kit.glob("*.svg"), *(kit / "png").glob("*.png")]:
        shutil.copyfile(f, dest / "brand" / f.name)
    if not BI_DIST.exists():  # nei test e in CI: pagine senza stile, nessun errore
        print(f"attenzione: manca {BI_DIST} (tools/vendor_bootstrap_italia.sh): sito senza Bootstrap Italia")
        return
    bi = dest / "bi"
    for sub in ("css", "js", "fonts", "svg"):
        tgt = bi / sub
        if tgt.exists():
            shutil.rmtree(tgt)
        shutil.copytree(BI_DIST / sub, tgt, ignore=shutil.ignore_patterns("*.map"))


# --- documentazione ------------------------------------------------------------------------------------------------

DOCS = [  # (slug, titolo, file, descrizione)
    ("metodo", "Metodo di misura", "METODO.md",
     "Come si misura ogni pilastro, versione per versione: regole, soglie, limiti dichiarati, registro delle revisioni."),
    ("specifica", "Specifica del progetto", "SPECIFICA.md",
     "Che cosa pubblica il Monitor, per chi e con quali garanzie: pagine, dati, confidenza, articoli."),
    ("percorsi-probatori", "Percorsi probatori", "docs/PERCORSI-PROBATORI.md",
     "Dagli imbuti di misura alle prove: tentativi, archivi, quando un esito è «confermato»."),
    ("open-data", "Open data: formato e import", "data/README.md",
     "Struttura dei run pubblicati, manifest, file divisi in parti e come importarli."),
    ("norme-pvl", "Norme: pubblicità a valore legale", "normativa/PVL.md",
     "Gli obblighi PVL letti dalle fonti archiviate, con il livello di certezza di ogni lettura."),
    ("esenzioni-pvl", "Norme: esenzioni PVL", "normativa/ESENZIONI-PVL.md",
     "Le famiglie di CIG esenti o non decidibili e la base normativa di ciascuna."),
    ("norme-accesso-civico", "Norme: accesso civico", "normativa/FOIA-ACCESSO-CIVICO.md",
     "Ufficio, recapiti, potere sostitutivo e registro degli accessi: che cosa chiede la legge."),
    ("whistleblowing", "Whistleblowing: definizioni", "docs/WHISTLEBLOWING-DEFINIZIONI.md",
     "Il quarto pilastro: definizioni e misure previste per i canali di segnalazione."),
    ("t-001", "Ticket T-001: contro-ricerca con le LLM", "docs/tickets/T-001-llm-countersearch.md",
     "Quando il software non trova una sezione, più assistenti AI la cercano: ogni caso trovato è un bug."),
    ("t-002", "Ticket T-002: ingressi alternativi", "docs/tickets/T-002-alternative-entry-points.md",
     "Il sito indicato in IndicePA è sbagliato o vecchio: come il software trova l'ingresso giusto."),
    ("t-003", "Ticket T-003: piattaforme esterne", "docs/tickets/T-003-external-platforms.md",
     "Sezioni ospitate da fornitori terzi: come riconoscerle."),
]


def _slugify(text: str, used: set) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "s"
    base, i = s, 2
    while s in used:
        s, i = f"{base}-{i}", i + 1
    used.add(s)
    return s


def render_md(text: str) -> tuple[str, list[tuple[int, str, str]]]:
    """Markdown → HTML con id ai titoli; restituisce anche l'indice [(livello, id, testo)]."""
    from markdown_it import MarkdownIt
    md = MarkdownIt("commonmark", {"html": False, "linkify": False}).enable("table").enable("strikethrough")
    tokens = md.parse(text)
    used: set = set()
    toc = []
    for i, t in enumerate(tokens):
        if t.type == "heading_open":
            inline = tokens[i + 1].content
            sid = _slugify(inline, used)
            t.attrSet("id", sid)
            lvl = int(t.tag[1])
            if lvl in (2, 3):
                toc.append((lvl, sid, re.sub(r"[*`_]", "", inline)))
        if t.type == "table_open":
            t.attrSet("class", "table table-sm")
    out = md.renderer.render(tokens, md.options, {})
    return out, toc


def _rewrite_links(body: str, src: str) -> str:
    """Link relativi dei file Markdown → GitHub (il sito non ha i file del repository)."""
    base = f"{REPO}/blob/main/{Path(src).parent.as_posix()}/".replace("/./", "/")

    def fix(m):
        href = m.group(1)
        if re.match(r"^(https?:|mailto:|#)", href):
            return m.group(0)
        return f'href="{base}{href}"'
    return re.sub(r'href="([^"]+)"', fix, body)


def build_docs(run: dict, dest: Path, page) -> None:
    from visibilita_pa.core import privacy
    cards = ""
    for slug, title, src, desc in DOCS:
        p = ROOT / src
        if not p.exists():
            continue
        body, toc = render_md(privacy.mask_ipv4(p.read_text(encoding="utf-8")))
        body = _rewrite_links(body, src)
        toc_html = "".join(f'<a class="l{lvl}" href="#{sid}">{e(t)}</a>' for lvl, sid, t in toc[:120])
        doc = (f'<nav aria-label="breadcrumb" class="breadcrumb-container"><ol class="breadcrumb">'
               f'<li class="breadcrumb-item"><a href="index.html">Documentazione</a><span class="separator">/</span></li>'
               f'<li class="breadcrumb-item active" aria-current="page">{e(title)}</li></ol></nav>'
               f'<div class="row"><div class="col-lg-3 d-none d-lg-block"><div class="tm-toc"><b>In questa pagina</b>'
               f'{toc_html}</div></div><div class="col-lg-9 tm-doc">'
               f'<p class="text-muted">Fonte: <a href="{REPO}/blob/main/{src}">{e(src)}</a> nel repository, '
               f'versionato con il codice.</p>{body}</div></div>')
        page(dest, f"documentazione/{slug}.html", title, doc, run, description=desc)
        cards += (f'<div class="col-12 col-md-6 col-lg-4 mb-3"><div class="card card-bg h-100 shadow-sm"><div class="card-body">'
                  f'<h3 class="card-title h5"><a href="{slug}.html">{e(title)}</a></h3>'
                  f'<p class="card-text">{e(desc)}</p></div></div></div>')
    intro = ('<h1>Documentazione</h1><p class="lead">Tutto ciò che serve per capire, ripetere e contestare una misura '
             'del Monitor: metodi, norme, formato dei dati, ticket di miglioramento. Ogni documento è la copia del '
             'file versionato nel repository: cambia solo con un commit, e ogni run cita la versione del metodo.</p>'
             '<div class="callout note"><div class="callout-title">Per un giurista</div><p>Si parte dalla '
             '<a href="metodo.html">Metodo di misura</a> e da <a href="../verifica.html">Come verificare</a>: per '
             'ogni esito dicono che cosa il software ha fatto, quale prova ha conservato e come chiunque può '
             'ripetere il controllo. Un diagramma dell\'imbuto completo è in preparazione (ROADMAP R13.6).</p></div>')
    extra = ('<h2>Decisioni e registro</h2><ul><li><a href="' + REPO + '/tree/main/decisions">Decisioni</a>: ogni '
             'scelta di metodo, con chi l\'ha presa e quando.</li><li><a href="../roadmap.html">Roadmap</a> e '
             '<a href="../lavori.html">lavori in corso</a>.</li><li><a href="../verifica.html">Come verificare</a> '
             'ogni classe di violazione.</li></ul>')
    page(dest, "documentazione/index.html", "Documentazione",
         intro + f'<div class="row mt-4">{cards}</div>' + extra, run,
         description="Metodi, norme, formato dei dati e ticket di miglioramento di Transparency Monitor.")


# --- lavori in corso ------------------------------------------------------------------------------------------------

STATE_LABEL = {"running": ("in corso", "primary"), "ready": ("pronto", "secondary"), "waiting": ("in attesa", "warning"),
               "scheduled": ("pianificato", "info"), "stopped": ("fermo", "danger"), "done": ("concluso", "success")}
PILLAR_LABEL = {"AT": "Amministrazione trasparente", "PVL": "Pubblicità a valore legale", "FOIA": "Accesso civico",
                "WB": "Whistleblowing", "trasversale": "trasversale"}

JOBS_JS = r"""
<script>
(function(){
var URL_STATUS="../status/status.json", box=document.getElementById("tm-jobs"), stamp=document.getElementById("tm-stamp");
var ST={running:["in corso","primary","Girano adesso."],ready:["pronti","secondary","Condizioni soddisfatte: il watchdog li riavvia entro 30 minuti."],
waiting:["in attesa","warning","Aspettano qualcosa: la linea di casa, la finestra notturna, un altro lavoro o un lancio a mano."],
scheduled:["pianificati","info","Cron ricorrenti: sito, stato, backup, snapshot, sorveglianza."],
stopped:["fermi","danger","Fermati a mano per un controllo."],done:["conclusi","success","Finiti, con la data di fine."]};
var ORDER=["running","ready","waiting","scheduled","stopped","done"];
var PIL={AT:"Amministrazione trasparente",PVL:"Pubblicità a valore legale",FOIA:"Accesso civico",WB:"Whistleblowing",trasversale:"trasversale"};
var KIND={scoperta:"scoperta",misura:"misura",ricontrollo:"ricontrollo",controprova:"controprova",pubblicazione:"pubblicazione",manutenzione:"manutenzione"};
var filt={state:null,pillar:"",kind:""},data=null;
function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function fmt(n){return Number(n).toLocaleString("it-IT")}
function dt(ts){return ts?new Date(ts).toLocaleString("it-IT",{weekday:"short",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}):""}
function ago(ts){if(!ts)return"";var s=(Date.now()-Date.parse(ts))/1000;var f=s<0;s=Math.abs(s);var t;
if(s<90)t="1 min";else if(s<3600)t=Math.round(s/60)+" min";else if(s<86400)t=Math.round(s/3600)+" h";else t=Math.round(s/86400)+" giorni";
return f?"tra "+t:t+" fa"}
function titleOf(id){var j=(data.jobs||[]).filter(function(x){return x.id===id})[0];return j?j.title:id}
function card(b){var l=ST[b.state]||["?","secondary"],p=b.progress,deps=(b.needs||[]).filter(function(n){return n.indexOf("after:")===0});
return '<div class="col-12 col-lg-6 mb-3"><div class="card shadow-sm h-100 tm-job '+b.state+'" id="job-'+esc(b.id)+'"><div class="card-body">'+
'<div class="d-flex justify-content-between align-items-start gap-2"><h3 class="h5 card-title mb-1">'+esc(b.title)+'</h3>'+
'<span class="badge bg-'+l[1]+'">'+l[0].replace(/i$/,"o")+'</span></div>'+
'<p class="tags mb-2"><span class="badge bg-light text-dark">'+esc(PIL[b.pillar]||b.pillar)+'</span><span class="badge bg-light text-dark">'+
esc(KIND[b.kind]||b.kind)+'</span><span class="badge bg-light text-dark">'+(b.cron?esc(b.when||("cron "+b.cron)):esc(b.trigger))+'</span></p>'+
'<p class="card-text">'+esc(b.what)+'</p>'+
(b.reasons&&b.reasons.length?'<p class="why"><b>Perché aspetta:</b> '+b.reasons.map(esc).join("; ")+'</p>':'')+
(deps.length?'<p class="meta mb-1">Parte dopo: '+deps.map(function(d){var id=d.slice(6);return '<a href="#job-'+esc(id)+'">'+esc(titleOf(id))+'</a>'}).join(", ")+'</p>':'')+
(p?'<div class="progress-bar-wrapper mb-2"><div class="progress-bar-label"><span class="visually-hidden">Avanzamento </span>'+
fmt(p.done)+(p.total?' su '+fmt(p.total)+' ('+String(p.pct).replace(".",",")+'%)':'')+'</div>'+(p.total?'<div class="progress"><div class="progress-bar" role="progressbar" style="width:'+p.pct+'%" aria-valuenow="'+p.pct+'" aria-valuemin="0" aria-valuemax="100"></div></div>':'')+'</div>':'')+
(b.next_run?'<p class="meta mb-1">Prossima esecuzione: <b>'+esc(dt(b.next_run))+'</b> ('+esc(ago(b.next_run))+')</p>':'')+
(b.finished?'<p class="meta mb-1">Concluso: <b>'+esc(dt(b.finished))+'</b> ('+esc(ago(b.finished))+')</p>':'')+
(b.then&&b.state!=="done"?'<p class="meta mb-1">Poi: '+esc(b.then)+'</p>':'')+
(b.last_line&&b.state!=="scheduled"?'<p class="last mb-0">'+esc(b.last_line)+'</p>':'')+
'<p class="meta mb-0 mt-1">'+(b.log_updated?'log aggiornato '+esc(ago(b.log_updated)):'nessun log')+
(b.workflow?' · <a href="come-funziona.html#'+esc(b.workflow)+'">come funziona</a>':'')+'</p></div></div></div>'}
function render(){var d=data,jobs=d.jobs.filter(function(j){return(!filt.pillar||j.pillar===filt.pillar)&&(!filt.kind||j.kind===filt.kind)});
var cnt={};ORDER.forEach(function(s){cnt[s]=0});jobs.forEach(function(j){cnt[j.state]++});
document.getElementById("tm-states").innerHTML=ORDER.map(function(s){return '<button type="button" class="'+s+'" data-s="'+s+'" aria-pressed="'+(filt.state===s)+'"><b>'+cnt[s]+'</b><span>'+ST[s][0]+'</span></button>'}).join("");
Array.prototype.forEach.call(document.querySelectorAll("#tm-states button"),function(bt){bt.onclick=function(){filt.state=filt.state===bt.dataset.s?null:bt.dataset.s;render()}});
box.innerHTML=ORDER.filter(function(s){return(!filt.state||filt.state===s)&&cnt[s]}).map(function(s){
return '<div class="col-12"><h2 class="h4 mt-3 mb-1">'+ST[s][0].charAt(0).toUpperCase()+ST[s][0].slice(1)+' ('+cnt[s]+')</h2><p class="small text-muted">'+ST[s][2]+'</p></div>'+
jobs.filter(function(j){return j.state===s}).map(card).join("")}).join("")||'<div class="col-12"><p>Nessun lavoro con questi filtri.</p></div>';
stamp.textContent="aggiornato "+ago(d.generated)+" ("+new Date(d.generated).toLocaleString("it-IT")+")";
document.getElementById("tm-cond").innerHTML='<span>Linea di casa: <span class="'+(d.tunnel.up?"on":"off")+'">'+(d.tunnel.up?"accesa":"spenta")+'</span></span>'+
'<span>Finestra della linea di casa: <span class="'+(d.night?"on":"off")+'">'+(d.night?"aperta":"chiusa")+'</span></span>'+
'<span>Ultimo backup: <b>'+(d.backup.last?esc(dt(d.backup.last)):"non ancora")+'</b></span>';
document.getElementById("tm-next").innerHTML=(d.upcoming||[]).map(function(u){return '<li><time datetime="'+esc(u.at)+'">'+esc(dt(u.at))+'</time><a href="#job-'+esc(u.id)+'">'+esc(u.title)+'</a></li>'}).join("")||"<li>Nulla di pianificato nelle prossime 24 ore.</li>";
var c=document.getElementById("tm-commits");if(c)c.innerHTML=d.commits.map(function(x){return '<li><code>'+esc(x.commit)+'</code> '+
esc(new Date(x.ts).toLocaleString("it-IT"))+' — '+esc(x.subject)+'</li>'}).join("")}
["pillar","kind"].forEach(function(k){var el=document.getElementById("tm-f-"+k);el.onchange=function(){filt[k]=el.value;if(data)render()}});
function load(){fetch(URL_STATUS+"?t="+Date.now(),{cache:"no-store"}).then(function(r){return r.json()}).then(function(d){data=d;render()})
.catch(function(){stamp.textContent="stato non raggiungibile: riprovo tra un minuto"})}
load();setInterval(load,60000);
})();
</script>"""


def _status() -> dict:
    try:
        return json.loads(STATUS_JSON.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def build_jobs(run: dict, dest: Path, page) -> None:
    pil = "".join(f'<option value="{k}">{e(v)}</option>' for k, v in PILLAR_LABEL.items())
    kinds = ("scoperta", "misura", "ricontrollo", "controprova", "pubblicazione", "manutenzione")
    kin = "".join(f'<option value="{k}">{k}</option>' for k in kinds)
    b = ('<h1>Lavori in corso</h1><p class="lead">Ogni lavoro del Monitor, dalla prima misura ai ricontrolli, alle '
         'controprove e alla pubblicazione: che cosa gira adesso, che cosa aspetta e perché, che cosa parte e quando, '
         'che cosa è finito. La pagina rilegge lo stato ogni minuto; il server lo aggiorna ogni 5 minuti dal registro '
         '<code>pipeline/jobs.json</code>.</p>'
         '<p><span class="tm-live-dot" aria-hidden="true"></span><span id="tm-stamp">caricamento…</span></p>'
         '<div class="tm-cond" id="tm-cond"></div>'
         '<div class="tm-states" id="tm-states" aria-label="Filtra per stato"></div>'
         '<div class="row g-2 mb-2"><div class="col-sm-6 col-lg-4"><label class="small" for="tm-f-pillar">Pilastro</label>'
         f'<select class="form-select form-select-sm" id="tm-f-pillar"><option value="">tutti</option>{pil}</select></div>'
         '<div class="col-sm-6 col-lg-4"><label class="small" for="tm-f-kind">Tipo di lavoro</label>'
         f'<select class="form-select form-select-sm" id="tm-f-kind"><option value="">tutti</option>{kin}</select></div></div>'
         '<div class="row"><div class="col-lg-8"><div class="row" id="tm-jobs"><div class="col-12"><p>Caricamento dello '
         'stato…</p></div></div></div><div class="col-lg-4"><div class="card card-bg mb-3"><div class="card-body">'
         '<h2 class="h5">Prossime 24 ore</h2><ul class="tm-next" id="tm-next"></ul></div></div>'
         '<div class="card card-bg mb-3"><div class="card-body"><h2 class="h5">Come leggere gli stati</h2><p class="small mb-1">'
         '<b>In corso</b>: il processo gira. <b>Pronto</b>: nulla lo blocca, il watchdog (ogni 30 minuti) lo riavvia. '
         '<b>In attesa</b>: aspetta la linea di casa (l\'indirizzo IP non si pubblica mai), la finestra notturna, la fine '
         'di un altro lavoro o un lancio a mano. <b>Pianificato</b>: cron ricorrente. <b>Fermo</b>: bloccato a mano per un '
         'controllo. <b>Concluso</b>: finito, con la data.</p><p class="small mb-0">Come si incastrano i lavori: '
         '<a href="come-funziona.html">come funziona il Monitor</a>.</p></div></div></div></div>'
         '<h2>Ultime modifiche al codice</h2><ul id="tm-commits" class="small"></ul>'
         '<p>Che cosa viene dopo: <a href="roadmap.html">roadmap e attività da avviare</a>.</p>' + JOBS_JS)
    page(dest, "lavori.html", "Lavori in corso", b, run,
         description="Stato live dei lavori di Transparency Monitor: in corso, pronti, in attesa (e perché), "
                     "pianificati, conclusi.")


# --- roadmap --------------------------------------------------------------------------------------------------------

def _inline_md(s: str) -> str:
    s = e(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def build_roadmap(run: dict, dest: Path, page) -> None:
    from visibilita_pa.core import privacy
    st = _status()
    todo, gates = st.get("todo", []), st.get("gates", [])

    def table(items, caption):
        if not items:
            return "<p>Nessuna voce.</p>"
        rows = "".join(f'<tr><td><b>{e(x["id"])}</b></td><td>{_inline_md(x["task"])}</td>'
                       f'<td>{_inline_md(x["status"])}</td><td>{_inline_md(x["depends"])}</td></tr>' for x in items)
        return (f'<table class="table table-sm"><caption>{e(caption)}</caption>'
                f'<thead><tr><th>#</th><th style="min-width:280px">attività</th><th>stato</th><th>dipende da</th></tr>'
                f'</thead><tbody>{rows}</tbody></table>')
    body, toc = render_md(privacy.mask_ipv4((ROOT / "ROADMAP.md").read_text(encoding="utf-8")))
    body = _rewrite_links(body, "ROADMAP.md")
    # T-011: la pagina ha già il suo h1, i titoli di ROADMAP.md scendono di un livello
    body = re.sub(r"<(/?)h([1-5])\b", lambda m: f"<{m.group(1)}h{int(m.group(2)) + 1}", body)
    b = ('<h1>Roadmap</h1><p class="lead">Dove sta andando il progetto: le attività ancora da avviare, le decisioni '
         'che le sbloccano e la roadmap completa. La pagina si rigenera ogni ora dal file versionato.</p>'
         '<h2>Da avviare</h2>' + table(todo, f"{len(todo)} attività non ancora avviate")
         + '<h2>In attesa di una decisione</h2>' + table(gates, f"{len(gates)} voci con una decisione attesa")
         + '<p>Che cosa gira adesso: <a href="lavori.html">lavori in corso</a>.</p>'
         '<h2>La roadmap completa</h2><div class="tm-doc">' + body + "</div>")
    page(dest, "roadmap.html", "Roadmap", b, run,
         description="Roadmap di Transparency Monitor: attività da avviare, decisioni attese, piano completo.")


# --- segnalazioni (verifica partecipata) ----------------------------------------------------------------------------

FOIA_RUNS = ("foia-2026-12", "foia-expand-2026-12")  # giro completo IndicePA + enti fuori IndicePA (7/12)


def _foia_outcomes(run: dict | None = None) -> dict:
    """Esiti dell'accesso civico sommati sui giri del perimetro (ogni ente sta in un solo giro): dal blocco `foia` di
    run.json (R7), altrimenti, per i run senza blocco, dai manifest dei giri in lavoro/."""
    if run and (run.get("foia") or {}).get("outcomes") is not None:
        return dict(run["foia"]["outcomes"])
    from collections import Counter
    tot: Counter = Counter()
    for run in FOIA_RUNS:
        p = ROOT / "lavoro/foia/runs" / run / "export/export-manifest.json"
        try:
            tot.update(json.loads(p.read_text(encoding="utf-8")).get("obligation_outcomes", {}))
        except (OSError, ValueError):
            continue
    return dict(tot)


def num(v) -> str:
    return f"{v:,}".replace(",", ".") if isinstance(v, int) else e(v)


def build_reports(run: dict, dest: Path, page) -> None:
    disc = run.get("at_discovery", {}).get("outcomes", {})
    head = run.get("headline", {})
    foia = _foia_outcomes(run)
    tiles = [("Amministrazione trasparente", disc.get("not_found_from_home"), "enti in cui il software non ha trovato "
              "la sezione dalla home", "AT"),
             ("Accesso civico", foia.get("foia_not_found"), "enti in cui non è stata trovata la pagina dell'accesso "
              "civico", "FOIA"),
             ("Accesso civico", foia.get("foia_office_missing_candidate"), "enti con la pagina ma senza ufficio o "
              "recapiti indicati (candidati)", "FOIA"),
             ("Pubblicità a valore legale", (head.get("pvl") or {}).get("confirmed"), "CIG con una violazione PVL "
              "confermata", "PVL")]
    t_html = "".join(f'<div class="col-6 col-lg-3 mb-3"><div class="card card-bg h-100"><div class="card-body">'
                     f'<p class="small text-uppercase text-muted mb-1">{e(t)}</p><div class="tm-kpi">{num(n) if n is not None else "—"}'
                     f'<small>{e(d)}</small></div></div></div></div>' for t, n, d, _ in tiles)
    b = f"""<h1>Segnalazioni agli enti</h1>
<p class="lead">Prima di dire che un ente non è in regola, glielo chiediamo. Un «non trovato» è prima di tutto un
possibile errore del nostro software: l'ente può indicarci dove sta la sezione, e la sua risposta migliora il software
per tutti.</p>
<div class="callout warning"><div class="callout-title">Stato</div><p><b>Nessuna comunicazione è ancora partita.</b>
Questa pagina mostra le interfacce finali della verifica partecipata. Gli invii partiranno solo dopo l'approvazione
dei testi, del mittente e della data di avvio, una campagna alla volta.</p></div>
<h2>Che cosa resta da chiarire con gli enti</h2><div class="row">{t_html}</div>
<p class="small text-muted">Numeri provvisori dell'ultimo giro. Prima di ogni invio i casi passano dalla caccia ai
difetti del software (per firma tecnica) e da un campione verificato a mano.</p>
<h2>Come funziona</h2>
<ol class="tm-flow">
<li><b>Misura automatica.</b> Il software cerca la sezione dalla home dell'ente, come farebbe un cittadino.</li>
<li><b>Doppio controllo.</b> Menu e link riletti in JavaScript, screenshot della pagina, controprova da una linea di casa.</li>
<li><b>Messaggio informativo.</b> Al protocollo dell'ente, all'attenzione del RPCT: un tono cortese, con il link alla
pagina dell'ente.</li>
<li><b>Risposta dell'ente.</b> Indica l'indirizzo giusto dal modulo web o rispondendo all'email.</li>
<li><b>Verifica del software.</b> L'indirizzo indicato viene misurato; se c'era, il caso diventa un bug da correggere.</li>
<li><b>Esito.</b> Solo dopo questo scambio una non conformità può dirsi validata.</li>
</ol>
<h2>L'anteprima del messaggio</h2>
<div class="tm-mock mb-4"><div class="tm-mail">
<p class="small text-muted mb-2">Oggetto: Transparency Monitor — verifica della sezione «Amministrazione trasparente»</p>
<p>Alla cortese attenzione del Responsabile della prevenzione della corruzione e della trasparenza,</p>
<p>Transparency Monitor è un osservatorio civico che misura, con un software automatico e dati aperti, se le sezioni
di trasparenza degli enti pubblici sono raggiungibili da un cittadino.</p>
<p>Nella nostra ultima misura <b>non siamo riusciti a trovare</b> la sezione «Amministrazione trasparente» partendo
dalla home del vostro sito. È molto probabile che il limite sia nostro, non vostro: per questo vi chiediamo di
indicarci l'indirizzo corretto. Il nostro software lo verificherà e, se il problema era nostro, lo correggeremo.</p>
<p>Potete rispondere a questa email o usare il modulo nella pagina del vostro ente:<br>
<a href="#">transparency-monitor…/enti/…</a></p>
<p>Vi ringraziamo per la collaborazione. Se volete seguire il progetto o darci suggerimenti, trovate la comunità
nella pagina «Comunità» del sito.</p></div></div>
<h2>L'anteprima del modulo nella pagina dell'ente</h2>
<div class="tm-mock mb-4"><form onsubmit="return false" aria-label="Anteprima del modulo, non attivo">
<p class="mb-3">Una campagna alla volta: questa chiede solo la sezione «Amministrazione trasparente».</p>
<div class="form-group"><label for="mock-url" class="active">Indirizzo della sezione «Amministrazione trasparente»</label>
<input type="url" class="form-control" id="mock-url" placeholder="https://www.comune.example.it/amministrazione-trasparente" disabled></div>
<div class="form-group"><label for="mock-role" class="active">Chi risponde (ruolo, non il nome)</label>
<input type="text" class="form-control" id="mock-role" placeholder="Ufficio del RPCT" disabled></div>
<div class="form-group"><label for="mock-note" class="active">Note (facoltative)</label>
<textarea class="form-control" id="mock-note" rows="2" disabled></textarea></div>
<button class="btn btn-primary" type="submit" disabled>Invia per la verifica</button>
<p class="small text-muted mt-2 mb-0">Il software apre l'indirizzo indicato e controlla che sia davvero la sezione.
Nessun dato personale è richiesto.</p></form></div>
<p>Il metodo completo è nella <a href="documentazione/index.html">documentazione</a>; le scelte sono in
<a href="roadmap.html">roadmap</a> (R13, verifica partecipata).</p>"""
    page(dest, "segnalazioni.html", "Segnalazioni agli enti", b, run,
         description="La verifica partecipata di Transparency Monitor: prima di contestare, chiediamo agli enti.")


# --- comunità -------------------------------------------------------------------------------------------------------

def build_community(run: dict, dest: Path, page) -> None:
    tg = (f'<a class="btn btn-primary" href="{e(TELEGRAM)}" target="_blank" rel="noopener">Entra nel gruppo Telegram</a>' if TELEGRAM
          else '<span class="badge bg-warning text-dark">in apertura</span> <span class="text-muted">il canale '
               'Telegram del progetto sta per essere creato: il link comparirà qui.</span>')
    cards = [("Gruppo Telegram", "Gli sviluppi del progetto, discussioni sui risultati, domande sul metodo. Aperto a "
              "cittadini, giornalisti, RPCT ed enti pubblici.", tg),
             ("Segnala un errore", "Un ente risulta senza sezione ma la sezione c'è? È un nostro bug: segnalacelo "
              "con l'indirizzo giusto.", f'<a class="btn btn-outline-primary" href="{REPO}/issues/new" '
              'rel="noopener">Apri una segnalazione</a>'),
             ("Contribuisci al codice", "Il software è aperto: misure, regole e pagine stanno in un solo repository, "
              "con i test.", f'<a class="btn btn-outline-primary" href="{REPO}" rel="noopener">Vai al repository</a>'),
             ("Riusa i dati", "Ogni run è pubblicato in CC BY 4.0 con manifest e sha256: rifai i conti, incrocia, "
              "pubblica.", f'<a class="btn btn-outline-primary" href="{REPO}/tree/main/data" rel="noopener">Open data</a>'),
             ("Sei un giurista?", "Ci servono risposte su alcuni punti di diritto: accordi quadro, convenzioni, "
              "potere sostitutivo.", '<a class="btn btn-outline-primary" href="../esenzioni-pvl-domande.html">Le '
              'domande aperte</a>'),
             ("Sei un ente pubblico?", "Vuoi capire un esito, metterti in regola o chiedere un chiarimento? Scrivici nel "
              "gruppo: rispondiamo noi e gli enti che hanno già risolto. Se la tua sezione non risulta trovata, indicaci "
              "dove sta: il software la verificherà.",
              (f'<a class="btn btn-outline-primary" href="{e(TELEGRAM)}" target="_blank" rel="noopener">Chiedi nel gruppo</a> '
               '<a class="btn btn-link" href="segnalazioni.html">Come funziona</a>')),
             ("Aiuta altri enti", "Hai già messo in regola la tua sezione o i link della PVL? Racconta come: è la via più "
              "rapida per gli enti che hanno lo stesso gestore o lo stesso problema.",
              f'<a class="btn btn-outline-primary" href="{e(TELEGRAM)}" target="_blank" rel="noopener">Entra nel gruppo</a>'),
             ("Il bot del progetto", "Novità, lavori in corso, il sito e la scheda del tuo ente con un comando: /start.",
              f'<a class="btn btn-outline-primary" href="{e(BOT_URL)}" target="_blank" rel="noopener">@{e(IDENTITY["telegram_bot"])}</a>')]
    c = "".join(f'<div class="col-12 col-md-6 col-lg-4 mb-3"><div class="card card-bg h-100 shadow-sm"><div class="card-body">'
                f'<h2 class="h5 card-title">{e(t)}</h2><p class="card-text">{e(d)}</p>{a}</div></div></div>'
                for t, d, a in cards)
    b = ('<h1>Comunità</h1><p class="lead">Transparency Monitor è un progetto civico aperto: chiunque può controllare '
         'i numeri, segnalare un errore, proporre un miglioramento.</p>'
         f'<div class="row mt-3">{c}</div>'
         '<h2>Regole della comunità</h2><ul><li>Si discute di enti e di dati, non di persone: niente nomi di '
         'dipendenti pubblici.</li><li>Ogni affermazione porta la sua fonte o la sua misura.</li><li>Un errore del '
         'Monitor si segnala e si corregge in pubblico, con una nuova versione del metodo.</li></ul>')
    page(dest, "comunita.html", "Comunità", b, run,
         description="Partecipa a Transparency Monitor: canale della comunità, segnalazioni, codice e dati aperti.")


# --- panoramica ----------------------------------------------------------------------------------------------------

def home_hero(run: dict) -> tuple[str, str]:
    """(fascia a tutta larghezza, schede dei quattro pilastri)."""
    head = run.get("headline", {})
    disc = run.get("at_discovery", {})
    foia = _foia_outcomes(run)
    at_found = (disc.get("outcomes") or {}).get("found_from_home")
    pillars = [("", "Amministrazione trasparente", "La sezione c'è, si raggiunge dalla home, è leggibile da cittadini, "
                "motori di ricerca e assistenti AI?", f'{num(at_found)} enti con la sezione trovata dalla home'
                if at_found else "", "enti/index.html"),
               ("pvl", "Pubblicità a valore legale", "Ogni contratto ha il suo avviso nella piattaforma ANAC, con un link "
                "ai documenti che funziona davvero?", f'{num((head.get("pvl") or {}).get("confirmed"))} CIG con violazione '
                "confermata" if head.get("pvl") else "", "pvl.html"),
               ("foia", "Accesso civico", "L'ente dice a chi chiedere i documenti, con quali recapiti, e tiene il "
                "registro degli accessi?", f'{num(foia.get("foia_compliant"))} enti con pagina completa'
                if foia else "", "../foia/index.html"),
               ("wb", "Whistleblowing", "Il canale per segnalare illeciti è raggiungibile e protegge chi segnala?",
                "in preparazione", "documentazione/whistleblowing.html")]
    cards = "".join(f'<div class="col-12 col-md-6 col-lg-3 mb-3"><div class="card shadow-sm h-100 {cls}"><div class="card-body">'
                    f'<h2 class="h5 card-title"><a href="{h}">{e(t)}</a></h2><p class="card-text">{e(q)}</p>'
                    f'<p class="small fw-semibold mb-0">{e(n)}</p></div></div></div>'
                    for cls, t, q, n, h in pillars)
    n_ents = num(len(run.get("entities", [])))
    return (f'<div class="tm-hero"><div class="container"><h1>Misuriamo la trasparenza di {n_ents} enti pubblici</h1>'
            f'<p>Un software verifica in automatico, ogni mese, gli obblighi di trasparenza: Amministrazione trasparente e pubblicità legale dei contratti, accesso civico in sperimentazione, whistleblowing in preparazione. Ogni misura è '
            f'ripetibile, ogni prova è archiviata, ogni dato è aperto. Prima di contestare, chiediamo all\'ente.</p>'
            f'<a class="btn btn-light" href="enti/index.html">Cerca un ente</a>'
            f'<a class="btn btn-outline-light" href="documentazione/index.html">Come misuriamo</a>'
            f'<a class="btn btn-outline-light" href="lavori.html">Lavori in corso</a></div></div>',
            f'<h2 class="visually-hidden">I quattro pilastri</h2><div class="row tm-pillars">{cards}</div>'
            f'<div class="tm-tg-strip d-flex flex-wrap align-items-center justify-content-between gap-3 my-3">'
            f'<div><b>Vuoi collaborare?</b> Segnala un errore, proponi un miglioramento, discuti i dati con la comunità.'
            f'</div><div class="d-flex flex-wrap gap-2"><a class="btn btn-sm fw-bold tm-tg-btn" href="{TELEGRAM}" '
            f'target="_blank" rel="noopener">Unisciti su Telegram</a><a class="btn btn-sm btn-outline-light" '
            f'href="{ISSUES}" target="_blank" rel="noopener">GitHub Issues</a></div></div>')


def _bars(rows, fmt_val=None, cls_of=None, max_v=None) -> str:
    """Barre orizzontali in una tabella: etichetta, barra, valore. È insieme grafico e tabella (accessibile, leggibile
    senza colore); il dettaglio va nel title della riga (tooltip al passaggio)."""
    if not rows:
        return '<p class="text-muted">Nessun dato.</p>'
    m = max_v or max(v for _, v, _ in rows) or 1
    out = ['<table class="tm-bars">']
    for lab, v, tip in rows:
        w = max(0.0, min(100.0, 100 * v / m))
        cls = cls_of(lab) if cls_of else ""
        out.append(f'<tr title="{e(tip)}"><td class="lab">{e(lab)}</td><td><div class="trk"><div class="fil {cls}" '
                   f'style="width:{w:.1f}%"></div></div></td><td class="val">{fmt_val(v) if fmt_val else num(v)}</td></tr>')
    return "".join(out) + "</table>"


def _pct(v: float) -> str:
    return f"{v:.1f}%".replace(".", ",")


def build_stats(run: dict, dest: Path, page) -> None:
    """Statistiche avanzate: esiti per pilastro, confronti per regione e categoria, imbuto di scoperta, gestori."""
    from collections import Counter, defaultdict
    from visibilita_pa.dashboards import build as B
    ents = run.get("entities", [])
    if not ents:
        return
    measured = [x for x in ents if x["at"]["status"] not in ("at_not_measured",)]
    st = Counter(x["at"]["status"] for x in ents)
    status_rows = [(B.lab(k), n, f"{num(n)} enti, {_pct(100 * n / len(ents))} del perimetro") for k, n in st.most_common()]
    lab2cls = {B.lab(k): B.STATUS_CLS.get(k, "") for k in st}

    def by(key, min_n=1):
        g = defaultdict(list)
        for x in ents:
            g[x[key]].append(x)
        rows = []
        for k, xs in g.items():
            m = [x for x in xs if x["at"]["status"] != "at_not_measured"]
            if len(m) < min_n:
                continue
            bad = sum(1 for x in m if B.at_bad(x))
            afig = Counter(B.at_fig(x) for x in m)
            # T-008 R13: denominatore = CIG con un link campionato (seguito al livello 1), non tutti i CIG
            cig = sum(max(0, (x["pvl"].get("has_link") or 0) - (x["pvl"].get("link_not_sampled") or 0)) for x in xs)
            conf = sum(B.pvl_figs(x)["confirmed"] for x in xs)
            rows.append({"k": k, "n": len(xs), "m": len(m), "bad": bad, "pct_bad": 100 * bad / len(m),
                         "pct_conf": 100 * afig.get("confirmed", 0) / len(m),
                         "pct_cand": 100 * afig.get("candidate", 0) / len(m),
                         "conf": afig.get("confirmed", 0), "cand": afig.get("candidate", 0),
                         "cov": 100 * len(m) / len(xs), "cig": cig, "per1000": 1000 * conf / cig if cig else 0.0})
        return rows
    reg = [r for r in by("region") if r["k"] != "regione ignota"]
    cat = by("category", min_n=20)

    def chart(title, body, note=""):
        return (f'<div class="tm-chart"><h3 class="h5">{e(title)}</h3>{body}'
                f'{f"<p class=src>{note}</p>" if note else ""}</div>')

    reg_bad = _bars([(r["k"], r["pct_bad"], f'{num(r["bad"])} su {num(r["m"])} enti misurati') for r in
                     sorted(reg, key=lambda r: -r["pct_bad"])], _pct, max_v=max([r["pct_bad"] for r in reg], default=0) or 1)
    reg_cov = _bars([(r["k"], r["cov"], f'{num(r["m"])} enti misurati su {num(r["n"])}') for r in
                     sorted(reg, key=lambda r: r["cov"])], _pct, max_v=100)
    reg_pvl = _bars([(r["k"], r["per1000"], f'{num(r["cig"])} CIG con link campionato') for r in
                     sorted(reg, key=lambda r: -r["per1000"])], lambda v: f"{v:.1f}".replace(".", ","))
    cat_bad = _bars([(r["k"], r["pct_bad"], f'{num(r["bad"])} su {num(r["m"])} enti misurati') for r in
                     sorted(cat, key=lambda r: -r["pct_bad"])[:20]], _pct, max_v=max([r["pct_bad"] for r in cat], default=0) or 1)
    disc = run.get("at_discovery") or {}
    lv = disc.get("found_at_level") or {}
    from visibilita_pa.products.at.discovery import LABELS as lv_names  # stesse etichette della home (T-008 R22)
    funnel = _bars([(lv_names.get(k, k), v, f"sezioni trovate al livello {k}") for k, v in sorted(lv.items())])
    outc = disc.get("outcomes") or {}
    o_names = {"found_from_home": "trovata dalla home", "found_not_linked": "trovata ma non collegata dalla home",
               "not_found_from_home": "non trovata dalla home", "home_unreachable": "home irraggiungibile",
               "no_home_url": "nessun sito in IndicePA", "captcha_challenge": "CAPTCHA o challenge"}
    o_cls = {"trovata dalla home": "ok", "trovata ma non collegata dalla home": "warn", "non trovata dalla home": "bad",
             "home irraggiungibile": "muted", "nessun sito in IndicePA": "muted", "CAPTCHA o challenge": "muted"}
    outcomes = _bars([(o_names.get(k, k), v, f"{num(v)} enti") for k, v in sorted(outc.items(), key=lambda kv: -kv[1])],
                     cls_of=lambda l: o_cls.get(l, ""))
    foia = _foia_outcomes(run)
    f_names = {"foia_compliant": "pagina completa", "foia_office_missing_candidate": "ufficio o recapiti mancanti (candidato)",
               "foia_not_found": "pagina non trovata", "foia_not_decidable": "non decidibile"}
    f_cls = {"pagina completa": "ok", "ufficio o recapiti mancanti (candidato)": "warn", "pagina non trovata": "bad",
             "non decidibile": "muted"}
    foia_html = _bars([(f_names.get(k, k), v, f"{num(v)} enti") for k, v in sorted(foia.items(), key=lambda kv: -kv[1])],
                      cls_of=lambda l: f_cls.get(l, ""))
    plats = sorted(((k, v) for k, v in (run.get("platforms") or {}).items()
                    if k not in ("own_site", "other_third_party", "not_measured")), key=lambda kv: -kv[1]["blocked"])[:15]
    plat_html = _bars([(k, v["blocked"], f'{num(v["blocked"])} enti non in regola su {num(v["entities"])} serviti')
                       for k, v in plats], cls_of=lambda l: "warn")
    from visibilita_pa.dashboards import charts as CH
    atf, pvf = B.at_figs(ents), B.confidence.split(B.cf_pvl_tally(ents))
    cig_all = sum(x["pvl"]["cigs"] for x in ents)
    cards = [
        CH.kpi_card("", "Perimetro e copertura", "Quanti enti misuriamo, e di quanti abbiamo misurato la sezione AT?",
                    f'<div class="tm-figs"><div class="f"><b>{num(len(ents))}</b><span>enti nel perimetro</span></div>'
                    f'<div class="f"><b>{_pct(100 * len(measured) / len(ents))}</b><span>con sezione AT '
                    f'misurata</span></div></div>', f"{num(len(measured))} enti con sezione AT misurata",
                    "#territorio", "Copertura per regione"),
        CH.kpi_card("", "Amministrazione trasparente", "Enti con la sezione non in regola.",
                    CH.figs(atf["confirmed"], atf["candidate"], "verifica.html"),
                    f"su {num(len(measured))} enti con sezione AT misurata", "#at", "Esiti e imbuto"),
        CH.kpi_card("pvl", "Pubblicità legale dei contratti", "CIG con una violazione PVL (stati proposti).",
                    CH.figs(pvf["confirmed"], pvf["candidate"], "verifica.html"),
                    f"su {num(cig_all)} CIG dal 2024", "#pvl", "Violazioni per tipo"),
    ]
    reg_pairs = CH.pair_bars(
        [{"label": r["k"], "sub": f'{num(r["m"])} enti misurati su {num(r["n"])}', "confirmed": r["pct_conf"],
          "candidate": r["pct_cand"], "confirmed_tip": f'{r["k"]}: {num(r["conf"])} confermati su {num(r["m"])} misurati',
          "candidate_tip": f'{r["k"]}: {num(r["cand"])} candidati su {num(r["m"])} misurati'}
         for r in sorted(reg, key=lambda r: -r["pct_bad"])],
        "Quota di enti misurati con la sezione AT non in regola", "% degli enti misurati", fmt=_pct,
        head="regione")
    cat_pairs = CH.pair_bars(
        [{"label": r["k"], "sub": f'{num(r["m"])} enti misurati', "confirmed": r["pct_conf"],
          "candidate": r["pct_cand"]} for r in sorted(cat, key=lambda r: -r["pct_bad"])[:20]],
        "Quota di enti misurati con la sezione AT non in regola, le 20 categorie più alte", "% degli enti misurati",
        fmt=_pct, head="categoria")
    b = ('<h1>Statistiche</h1><p class="lead">Gli stessi dati del Monitor letti per pilastro, per territorio, per tipo '
         'di ente e per gestore. Ogni grafico è anche una tabella con i numeri scritti: si legge senza colori; '
         'passando sopra una riga compare il dettaglio.</p>'
         + CH.toc([("sintesi", "Sintesi"), ("at", "Amministrazione trasparente"), ("pvl", "PVL"),
                   ("territorio", "Per regione"), ("categorie", "Per tipo di ente"), ("gestori", "Gestori"),
                   ("accesso-civico", "Accesso civico")])
         + CH.section("sintesi", "Sintesi", "", f'<div class="tm-kpis">{"".join(cards)}</div>')
         + CH.section("at", "Amministrazione trasparente", "Come stanno le sezioni e dove l'imbuto di scoperta le "
                      "trova.", '<div class="tm-grid2">'
                      + CH.panel("Esito per ente", "In che stato è la sezione AT di ogni ente del perimetro?",
                                 _bars(status_rows, cls_of=lambda l: lab2cls.get(l, "")),
                                 "Tutto il perimetro. «Non ancora misurata» non è una violazione.")
                      + CH.panel("Dove si trova la sezione", "L'imbuto di scoperta parte dalla home: che cosa trova?",
                                 outcomes, f"Giro {e(', '.join(disc.get('runs', [])))}, {num(disc.get('entities'))} "
                                 f"enti, metodo {e(disc.get('method_version', ''))}.")
                      + CH.panel("A quale livello dell'imbuto", "Quanto è difficile, per un programma, trovare la "
                                 "sezione?", funnel, "Più alto il livello, più il sito rende difficile trovarla.")
                      + "</div>" + '<div class="mt-3">'
                      + CH.panel("Violazioni AT per tipo", "Quali problemi hanno le sezioni non in regola?",
                                 CH.pair_bars(B.violation_rows(run, "at"), "Enti per tipo", "enti"))
                      + "</div>")
         + CH.section("pvl", "Pubblicità legale dei contratti (PVL)", "CIG per tipo di violazione, stati proposti.",
                      CH.panel("Violazioni PVL per tipo", "Che cosa non va negli avvisi e nei link?",
                               CH.pair_bars(B.violation_rows(run, "pvl"), "CIG per tipo", "CIG"))
                      + '<div class="tm-grid2 mt-3">'
                      + CH.panel("Violazioni PVL confermate ogni 1.000 CIG, per regione", "Dove sono più frequenti, "
                                 "a parità di contratti?", reg_pvl,
                                 "Violazioni confermate divise per i CIG il cui link è stato seguito al livello 1.")
                      + "</div>", ("pvl.html", "Come funziona la catena PVL"))
         + CH.section("territorio", "Per regione", "La quota di enti non in regola e quanto è completa la misura.",
                      '<div class="tm-grid2">'
                      + CH.panel("Sezione AT non in regola, per regione", "Su cento enti misurati, quanti non sono in "
                                 "regola? Confermati e candidati in due barre.", reg_pairs)
                      + CH.panel("Copertura della misura AT, per regione", "Su cento enti, di quanti abbiamo misurato "
                                 "la sezione?", reg_cov, "Enti con sezione misurata sul totale.")
                      + "</div>")
         + CH.section("categorie", "Per tipo di ente", "Solo categorie con almeno 20 enti misurati.",
                      CH.panel("Sezione AT non in regola, per categoria", "", cat_pairs))
         + CH.section("gestori", "Gestori delle piattaforme AT", "Una correzione del gestore sistema tutti i suoi "
                      "enti in un colpo solo.", CH.panel("Gestori con più enti non in regola", "", plat_html),
                      ("piattaforme.html", "Tutti i gestori"))
         + CH.section("accesso-civico", "Accesso civico", "Misura sperimentale: esiti candidati, non validati.",
                      CH.panel("Esito del giro completo", "La pagina dell'accesso civico c'è, e dice a chi chiedere?",
                               foia_html))
         + CH.deep([("Il dettaglio della confidenza", '<p>Il dettaglio della confidenza (confermato, misurato, '
                     'candidato, ignoto) è nell\'<a href="approfondimento.html">approfondimento</a>; i dati grezzi '
                     f'negli <a href="{REPO}/tree/main/data">open data</a>.</p>')]))
    page(dest, "statistiche.html", "Statistiche avanzate", b, run,
         description="Statistiche di Transparency Monitor per pilastro, regione, categoria di ente e gestore.")


# --- come funziona -------------------------------------------------------------------------------------------------

def build_howto(run: dict, dest: Path, page) -> None:
    """I workflow visuali (T-008): un diagramma per flusso e, sotto, i lavori del registro che lo eseguono."""
    from visibilita_pa.dashboards import workflow_diagrams as WD
    WD.write_files(Path(dest) / "diagrammi")
    try:
        jobs = json.loads((ROOT / "pipeline" / "jobs.json").read_text(encoding="utf-8"))["jobs"]
    except (OSError, ValueError):
        jobs = []
    toc = "".join(f'<li><a href="#{fid}">{e(f["title"])}</a></li>' for fid, f in WD.FLOWS.items())
    b = ('<h1>Come funziona il Monitor</h1><p class="lead">I flussi di misura disegnati passo per passo: da dove parte '
         'ogni richiesta (server, linea di casa, browser reale, LLM) e quali esiti escono a ogni passo. Ogni lavoro '
         'della pagina <a href="lavori.html">Lavori in corso</a> rimanda al suo flusso.</p>'
         f'<nav aria-label="Flussi"><ul>{toc}</ul></nav>')
    for fid, f in WD.FLOWS.items():
        js = [j for j in jobs if j.get("workflow") == fid]
        li = "".join(f'<li><a href="lavori.html#job-{e(j["id"])}">{e(j["title"])}</a> <span class="small muted">'
                     f'({e(j["kind"])})</span></li>' for j in js)
        b += (f'<h2 class="mt-4">{e(f["title"])}</h2>' + WD.figure(fid)
              + (f'<details><summary>I lavori di questo flusso ({len(js)})</summary><ul class="small">{li}</ul></details>'
                 if js else ""))
    b += ('<p class="mt-4">Il metodo completo, con le soglie e le versioni: <a href="documentazione/metodo.html">'
          'metodo di misura</a>. Le classi di violazione hanno ciascuna il proprio diagramma nella pagina '
          '<a href="violazioni.html">Violazioni</a>.</p>')
    page(dest, "come-funziona.html", "Come funziona", b, run,
         description="I flussi di misura di Transparency Monitor in diagrammi: AT, PVL, accesso civico, pubblicazione.")


PORTAL_BUILDERS = (build_stats, build_docs, build_jobs, build_howto, build_roadmap, build_reports, build_community, build_brand)


def rebuild(site: Path, run_json: Path) -> int:
    """Rigenera solo le pagine del portale (documentazione, roadmap, lavori, segnalazioni, comunità) di un sito già
    costruito: le chiama l'hub ogni ora, così documenti e roadmap seguono i commit senza rifare le 22.000 pagine."""
    from visibilita_pa.dashboards import build
    run = json.loads(run_json.read_text(encoding="utf-8"))
    for f in PORTAL_BUILDERS:
        f(run, site, build.page)
    return len(PORTAL_BUILDERS)
