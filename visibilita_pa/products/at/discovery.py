"""Imbuto di scoperta della sezione «Amministrazione trasparente» dalla home (METODO «at-discovery-0.1»).

Decisione di Fabio del 1/12/2026 (decisions/at-discovery-funnel-2026-12-01.md, METODO «at-discovery»): un ente
è «AT non raggiungibile dalla home» solo dopo che TUTTI i livelli sono falliti; ogni tentativo è registrato (livello,
versione del metodo, uscita, ora, esito, prove) e la ricetta che ha funzionato si conserva per ente.

Livelli, dal più semplice al più costoso:

    L0  statico          curl della home (UA dichiarato), link per testo, href, title, aria-label, alt e nome file
    L1  statico + sapere URL nell'HTML della home fuori dai link (script, data-*, onclick), indirizzi delle piattaforme
                         AT note, sitemap, percorsi noti sull'host della home
    L2  browser headless Chromium di Playwright, DOM dopo JavaScript e rete quieta, shadow DOM e iframe same-origin
    L3  interazione      L2 + banner dei cookie accettato, menu aperti, scorrimento fino al piè di pagina, iframe di
                         altra origine, CLIC sul candidato (gestori JS, window.open, redirect)
    L4  Chrome stealth   Google Chrome vero (canale `chrome`, con finestra sotto Xvfb), profilo desktop it-IT,
                         Europe/Rome, patch anti-rilevamento (playwright-stealth 2.0.3), mouse e pause umane
    L5  residenziale     L4 dalla linea di casa (SOCKS 127.0.0.1:1080), solo di notte, max 3 connessioni

Un candidato vale solo se la pagina d'arrivo è davvero l'indice di una sezione AT (validate_landing). Le prove dei
livelli col browser (PNG, DOM, sha256) vanno in lavoro/at-discovery/evidence/, fuori dal repository pubblico.

Limiti invariati: niente CAPTCHA (si registra `captcha_challenge`), niente login, nessun modulo inviato salvo i
pulsanti dei banner dei cookie (quindi niente ricerca interna), mai il Chrome condiviso della porta 9223, ritmo
≥ 5 s per IP (core/pacing.py). L'indicizzabilità (robots/noindex, art. 9) resta misurata a parte da map.py.

    python -m visibilita_pa.products.at.discovery sample  --out F.json [--n 150 --controls 30 --seed 20261201]
    python -m visibilita_pa.products.at.discovery targets --out F.json   # run completo: non misurati + senza link home
    python -m visibilita_pa.products.at.discovery run     --run R --entities F.json [--levels L0-L4] [--parallel 6]
    python -m visibilita_pa.products.at.discovery residential --run R|R1,R2|all [--parallel 3]  # 00:00-07:00 Europe/Rome
                                                         (di solito con scripts/at_discovery_l5.sh)
    python -m visibilita_pa.products.at.discovery replay  --run R --entities F.json      # ricette prima, poi imbuto
    python -m visibilita_pa.products.at.discovery export  --run R
    python -m visibilita_pa.products.at.discovery report  --run R
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import random
import re
import sqlite3
import subprocess
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from visibilita_pa.core import netguard  # noqa: E402
from visibilita_pa.core.common import ROOT, UA_BOT, now_utc  # noqa: E402
from visibilita_pa.core.pacing import Pacer  # noqa: E402
from visibilita_pa.core.probes import locate  # noqa: E402

METHOD = "at-discovery-0.2"
LEVELS = ("L0", "L1", "L2", "L3", "L4", "L5")
LEVEL_METHOD = {  # versione del metodo di ogni livello: viaggia in ogni tentativo (0.2: revisione dopo il pilota)
    "L0": "L0-static-0.3.1", "L1": "L1-knowledge-0.3.1", "L2": "L2-headless-0.3.1",
    "L3": "L3-interaction-0.3.1", "L4": "L4-stealth-chrome-0.3.1", "L5": "L5-residential-0.3.1",
}
STEALTH_VERSION = "playwright-stealth==2.0.3"
WORK = Path(os.environ.get("AT_DISCOVERY_WORK", ROOT / "lavoro" / "at-discovery"))
EGRESS_DATACENTER, EGRESS_RESIDENTIAL = "datacenter", "residential"
SOCKS = "socks5://127.0.0.1:1080"
NIGHT_WINDOW = (0, 7)  # ore Europe/Rome in cui L5 può lavorare in blocco
PAGE_TIMEOUT_MS = 45000

# --- esiti -----------------------------------------------------------------------------------------
# esito di un tentativo (attempts.outcome)
ATTEMPT_OUTCOMES = ("found", "found_not_linked", "candidate_rejected", "not_found", "home_unreachable",
                    "captcha_challenge", "skipped", "error")
# esito dell'ente dopo l'imbuto (entity_status.outcome); etichette italiane in LABELS
ENTITY_OUTCOMES = ("found_from_home", "found_not_linked", "not_found_from_home", "home_unreachable",
                   "captcha_challenge", "no_home_url")
LABELS = {
    "found_from_home": "trovata dalla home",
    "found_not_linked": "sezione esistente ma non raggiunta dalla home",
    "not_found_from_home": "AT non raggiungibile dalla home (tutti i livelli falliti)",
    "home_unreachable": "home irraggiungibile a ogni livello",
    "captcha_challenge": "fermati da un CAPTCHA (non si risolve)",
    "no_home_url": "nessun sito istituzionale",
    "L0": "L0 statico", "L1": "L1 statico con conoscenza", "L2": "L2 browser headless",
    "L3": "L3 interazione da utente", "L4": "L4 Chrome desktop stealth", "L5": "L5 residenziale",
}
LINK_KIND_LABEL = {
    "text": "link testuale", "attribute": "link con il nome solo in title/aria-label", "image": "immagine con testo alternativo",
    "image_filename": "immagine senza testo alternativo (link non accessibile)", "href": "riconosciuto dall'indirizzo",
    "js": "elemento con gestore JavaScript", "iframe": "link dentro un iframe", "shadow_dom": "link nello shadow DOM",
    "menu": "link in un menu da aprire", "footer": "link nel piè di pagina", "script_url": "indirizzo in uno script",
    "platform_url": "indirizzo di una piattaforma AT nota", "known_path": "percorso noto (non collegato dalla home)",
    "sitemap": "sitemap (non collegata dalla home)",
}
# tipo del link che ha funzionato (recipes.link_kind)
LINK_KINDS = ("text", "attribute", "image", "image_filename", "href", "js", "iframe", "shadow_dom", "menu",
              "footer", "script_url", "platform_url", "known_path", "sitemap")

# --- conoscenza (L1) ----------------------------------------------------------------------------------
# percorsi noti, in ordine di diffusione (pilota A5 e giro cross-pvl di novembre); uno per richiesta
KNOWN_PATHS = (
    "/amministrazione-trasparente/", "/trasparenza/", "/amministrazione-trasparente.html",
    "/amministrazionetrasparente/", "/it/amministrazione-trasparente/", "/zf/index.php/trasparenza/index/index",
    "/societa-trasparente/", "/index.php/amministrazione-trasparente", "/L190/",
)
# indirizzi delle piattaforme AT dei fornitori (nell'HTML della home, anche senza testo «trasparente»)
RX_PLATFORM_URL = re.compile(
    r"https?://[^\s\"'<>()]*(?:trasparenza-pa\.net|portaletrasparenza\.net|"
    r"halleyweb\.com/[^\s\"'<>]*trasparenza|/zf/index\.php/trasparenza|"
    r"gazzettaamministrativa\.it/[^\s\"'<>]*trasparente|amministrazionetrasparente\.[a-z]+|"
    r"traspare\.com|\.etrasparenza\.it|soluzionipa\.it/[^\s\"'<>]*trasparen|"
    r"maggiolicloud\.it/[^\s\"'<>]*trasparen|trasparenza-valutazione-merito\.it|"
    r"urbi\.it/urbi/progs/urp/[^\s\"'<>]*|spaggiari\.eu/[^\s\"'<>]*trasparen|portaleargo\.it|axioscloud\.it|"
    r"madisoft\.it/[^\s\"'<>]*|trasparenzascuole\.it|sogiscuola\.com/[^\s\"'<>]*trasparen|"
    r"(?:transparenz|trasparenza)\.gvcc\.net|registroarchimede\.it/[^\s\"'<>]*trasparenza|/L190/?)[^\s\"'<>()]*", re.I)
RX_ANY_URL = re.compile(r"""(?:href|src|data-href|data-url|url|link|path)["']?\s*[=:]\s*["']([^"'<>\s]+)["']|"""
                        r"""location(?:\.href)?\s*=\s*["']([^"'<>\s]+)["']|window\.open\(\s*["']([^"'<>\s]+)["']""",
                        re.I)
RX_AT_HREF = re.compile(r"amministrazion[ei][-_ %20]*trasparent|societ[aà][-_ %20]*trasparent|/trasparenza\b|"
                        r"trasparenza-pa\.net|portaletrasparenza|/zf/index\.php/trasparenza|/L190/|"
                        r"transparente[-_ ]?verwaltung|/transparenz\b|transparenz\.gvcc\.net", re.I)
RX_SITEMAP_LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>", re.I)
# link in tedesco (Alto Adige: «Transparente Verwaltung», «Transparenz»). locate.link_score resta solo italiano
# perché lo usano anche at-map e measure: il tedesco vale solo nell'imbuto (at-discovery-0.2)
RX_LINK_DE_STRONG = re.compile(r"transparente\s+(verwaltung|gesellschaft)", re.I)
RX_LINK_DE = re.compile(r"^\s*transparenz\s*$", re.I)
# regola larga (T-005, 8/12/2026, dall'imbuto di conferma D7): abbreviazioni negli indirizzi e nei nomi delle immagini
# («amm-trasp», «banner_trasp.png»), anticorruzione, il decreto. Punteggio basso: si prova dopo i link chiari, e vale
# solo se la pagina passa la validazione
RX_LINK_BROAD = re.compile(r"trasp|transp|anticorr|33[_/\-. ]?2013|d\.?\s*lgs\.?\s*33\b", re.I)

# --- validazione della pagina d'arrivo ------------------------------------------------------------
# sotto-sezioni di primo livello (d.lgs. 33/2013 all. A; del. ANAC 1310/2016): il loro elenco è la firma della sezione.
# Ogni voce ha anche la forma tedesca della Provincia di Bolzano (piattaforma GVCC). Le lettere accentate ammettono
# il carattere sostitutivo U+FFFD: curl decodifica in UTF-8 anche le pagine windows-1252/latin-1
_A = "[aà�]"   # à, o il suo resto dopo una decodifica sbagliata
_U = r"\S{1,2}"     # vocale con dieresi (ö, oe, U+FFFD, Ã¶)
SUBSECTIONS = (
    ("disposizioni_generali", r"disposizioni\s+generali|allgemeine\s+bestimmungen"),
    ("organizzazione", r"\borganizzazione\b|\borganisation\b"),
    ("consulenti", r"consulenti\s+e\s+collaboratori|berater\S*\s+und\s+mitarbeiter"),
    ("personale", r"\bpersonale\b|\bpersonal\b"),
    ("bandi_concorso", r"bandi\s+di\s+concorso|\bwettbewerbe\b"), ("performance", r"\bperformance\b"),
    ("enti_controllati", rf"enti\s+controllati|kontrollierte\s+k{_U}rperschaften"),
    ("attivita_procedimenti", rf"attivit{_A}\s+e\s+procedimenti|t{_U}tigkeiten\s+und\s+verfahren"),
    ("provvedimenti", rf"\bprovvedimenti\b|\bma{_U}nahmen\b"),
    ("controlli_imprese", r"controlli\s+sulle\s+imprese|kontrolle\s+der\s+wirtschaftlichen"),
    ("bandi_gara", r"bandi\s+di\s+gara\s+e\s+contratti|ausschreibungen\s+und\s+vertr"),
    ("sovvenzioni", rf"sovvenzioni,?\s+contributi|zusch{_U}sse,?\s+beitr"),
    ("bilanci", r"\bbilanci\b|\bhaushalt\b"),
    ("beni_immobili", r"beni\s+immobili\s+e\s+gestione|immobilien\s+und\s+verm"),
    ("controlli_rilievi", r"controlli\s+e\s+rilievi|kontrollen\s+und\s+erhebungen"),
    ("servizi_erogati", r"servizi\s+erogati|erbrachte\s+dienstleistungen"),
    ("pagamenti", r"pagamenti\s+dell|zahlungen\s+der\s+verwaltung"),
    ("opere_pubbliche", rf"opere\s+pubbliche|{_U}ffentliche\s+arbeiten"),
    ("pianificazione", r"pianificazione\s+e\s+governo\s+del\s+territorio|planung\s+und\s+raumordnung"),
    ("informazioni_ambientali", r"informazioni\s+ambientali|umweltinformationen"),
    ("strutture_sanitarie", r"strutture\s+sanitarie\s+private|private\s+gesundheitseinrichtungen"),
    ("interventi_straordinari", rf"interventi\s+straordinari|au{_U}erordentliche\s+ma"),
    ("altri_contenuti", r"altri\s+contenuti|sonstige\s+inhalte"),
)
# parole generiche che compaiono anche nelle home (menu): non bastano da sole
GENERIC_SUBSECTIONS = {"organizzazione", "personale", "performance", "provvedimenti", "bilanci"}
RX_AT_HEADING = re.compile(rf"(amministrazione|societ{_A}|ente|azienda)\s+trasparente|\btrasparenza\b|"
                           r"transparente\s+(verwaltung|gesellschaft)", re.I)
# «trasparenza» nel nome del piano anticorruzione o del suo responsabile non fa di una pagina l'indice della sezione
# (pilota: la pagina del PTPCT 2020-2022 di una ASL validata come sezione)
RX_HEADING_NOT_AT = re.compile(r"corruzione\s+e\s+(della\s+|per\s+la\s+)?trasparenza|"
                               r"programma\s+triennale\s+(per\s+la\s+)?(trasparenza|integrit)|"
                               r"trasparenza\s+e\s+(l'|dell'|per\s+l')?integrit", re.I)
RX_PLATFORM_HOST = re.compile(r"(^|\.)(trasparenza-pa\.net|portaletrasparenza\.net|halleyweb\.com|traspare\.com|"
                              r"etrasparenza\.it|gazzettaamministrativa\.it|amministrazionetrasparente\.[a-z]+|"
                              r"trasparenza-valutazione-merito\.it|spaggiari\.eu|portaleargo\.it|axioscloud\.it|madisoft\.it|"
                              r"trasparenzascuole\.it|soluzionipa\.it|maggiolicloud\.it|sogiscuola\.com|gvcc\.net|"
                              r"asmenet\.it|robyone\.net|registroarchimede\.it|"
                              # T-005 (8/12/2026): piattaforme che ospitano le sezioni di più enti, trovate dall'imbuto di
                              # conferma con la sezione completa ma scartata dalla prova del titolare
                              r"urbi\.it|pa33\.it|enti33\.it|onlinepa\.info|harnekinfo\.it|tisviluppo\.net|comuneweb\.it|"
                              r"aprilascuola\.provincia\.tn\.it)$", re.I)
# parole dei nomi degli enti che non distinguono un ente da un altro (controllo del titolare, owner_evidence)
NAME_STOPWORDS = set("""
comune comuni provincia regione unione consorzio consorzi azienda aziende agenzia istituto istituti ordine ordini
collegio collegi camera federazione italiana italiano italiani nazionale nazionali regionale regionali provinciale
provinciali comprensivo comprensiva statale statali superiore secondaria primaria scuola scuole liceo licei
istruzione direzione didattica circolo centro centrale servizi servizio sociale sociali pubblica pubblico pubblici
pubbliche persona persone della delle dello degli dell sulla sulle nella nelle tecnico tecnica professionale
amministrazione amministrativo autorita ente enti fondazione associazione societa gestione territoriale ambito
universita dipartimento ufficio sanitaria sanitario locale locali montana comunita mandamento opera santa santo
generale speciale separata separato area metropolitana citta paese stato""".split())

# --- home che non è la home dell'ente -------------------------------------------------------------
# pagine predefinite dei server, domini in vendita o parcheggiati (pilota: un dominio segnaposto «nomedominio.com» e
# la pagina di prova di AlmaLinux come sito istituzionale nell'IPA): la home dell'ente non si raggiunge all'indirizzo
# dichiarato. Si cercano solo nelle pagine piccole.
RX_PLACEHOLDER = re.compile(
    r"test page for the (apache|http server|nginx)|apache2 (ubuntu|debian) default page|welcome to nginx!|"
    r"iis windows server|this domain (may be|is) for sale|this domain (has been|is) (registered|parked)|"
    r"domain (name )?(is )?parked|parked (free|domain)|questo dominio (è|e') (stato registrato|in vendita)|"
    r"dominio in vendita|plesk.{0,30}default page|default web site page|future home of something quite cool|"
    r"(this )?account (has been )?suspended", re.I)

# --- CAPTCHA e challenge -------------------------------------------------------------------------
RX_CAPTCHA = re.compile(r"g-recaptcha|recaptcha/api|hcaptcha\.com|h-captcha|challenges\.cloudflare\.com/turnstile|"
                        r"cf-turnstile|captcha-delivery\.com|geo\.captcha|arkoselabs|funcaptcha|bitninja|anti-robot validation|"
                        r"verifica di essere umano|cap-widget|altcha|frc-captcha|friendlycaptcha", re.I)
# muro con CAPTCHA dichiarato nel titolo o in testa alla pagina, anche se la pagina è lunga (BitNinja elenca 30 lingue)
RX_CAPTCHA_WALL = re.compile(r"anti-robot validation|risolvere il captcha|solve (the|this) captcha|complete the captcha|"
                             r"verifica di essere umano|verify (that )?you are (a )?human|are you a robot|"
                             r"human verification", re.I)
RX_JS_CHALLENGE = re.compile(r"just a moment|un momento|checking your browser|attention required|cf-chl-|"
                             r"verifica (di sicurezza|che tu sia)|ddos-guard|sucuri website firewall", re.I)
# accesso di un candidato che dice «bloccato dal datacenter», non «assente» (coda L5)
BLOCKED_ACCESS = ("waf_blocked", "timeout", "connect_error", "connection_closed", "http_5xx", "captcha",
                  "rate_limited")

# --- banner dei cookie (L3+): solo pulsanti di consenso, mai altri moduli -----------------------
CMP_SELECTORS = (
    "#onetrust-accept-btn-handler",                                         # OneTrust
    "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll",               # Cookiebot
    "#CybotCookiebotDialogBodyButtonAccept",
    ".iubenda-cs-accept-btn",                                               # iubenda
    "#didomi-notice-agree-button",                                          # Didomi
    ".cky-btn-accept", "#cookie_action_close_header", "#wt-cli-accept-all-btn",  # CookieYes / Cookie Law Info
    ".cmplz-btn.cmplz-accept", ".cmplz-accept",                            # Complianz
    ".cookiebar-confirm", "[data-accept='cookiebar']",                     # Bootstrap Italia (Designers Italia)
    ".cm-btn-accept-all", ".cm-btn-success",                               # Klaro
    "#tarteaucitronPersonalize2", ".osano-cm-accept-all",                  # tarteaucitron, Osano
    "[data-testid='uc-accept-all-button']",                                # Usercentrics
    "#c-p-bn", ".cm__btn[data-role='all']",                                # CookieConsent (orestbida)
    ".qc-cmp2-summary-buttons button[mode='primary']",                     # Quantcast
)
RX_CONSENT_TEXT = re.compile(r"^\s*(accetta(\s+(tutti|tutto|i cookie|e chiudi))?|accetto|acconsento|consenti"
                             r"(\s+tutti)?|ok|ok,?\s*ho capito|ho capito|va bene|chiudi e accetta|accept(\s+all)?|"
                             r"agree|i agree|allow all)\s*[.!]?\s*$", re.I)
JS_CONSENT_CANDIDATES = r"""
() => {
  const rx = /cookie|consent|gdpr|cmp|privacy|banner|cookiebar|informativa/i;
  const out = [];
  const els = document.querySelectorAll('button, a, [role=button], input[type=button], input[type=submit]');
  let n = 0;
  for (const el of els) {
    const box = el.closest('[role=dialog], [aria-modal=true], [id*=cookie i], [class*=cookie i], [id*=consent i], ' +
                           '[class*=consent i], [id*=gdpr i], [class*=gdpr i], [id*=banner i], [class*=banner i], ' +
                           '[id*=privacy i], [class*=privacy i]');
    if (!box) continue;
    const ctx = (box.id || '') + ' ' + (box.className && box.className.baseVal === undefined ? box.className : '') +
                ' ' + (box.innerText || '').slice(0, 400);
    if (!rx.test(ctx)) continue;
    const r = el.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0)) continue;
    const t = (el.innerText || el.value || el.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim();
    if (t.length > 40) continue;
    const idx = 'c' + (n++);
    el.setAttribute('data-vpa-consent', idx);
    out.push({idx, text: t});
  }
  return out;
}
"""
MENU_SELECTORS = ("button.navbar-toggler", "button[aria-controls][aria-expanded='false']",
                  "[aria-label*='menu' i][aria-expanded='false']", ".hamburger", ".menu-toggle", "[class*='burger' i]",
                  "button[data-bs-toggle='collapse']", "[data-toggle='collapse']", "#menu-toggle", ".mobile-menu-toggle")

# estrazione dei link dal DOM reso: anche shadow DOM, pulsanti e gestori JS; marca ogni candidato con data-vpa-idx
JS_EXTRACT = r"""
(args) => {
  const out = [];
  const isVis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && s.opacity !== '0'; };
  const imgInfo = el => { const im = el.querySelector('img, svg, [role=img]'); if (!im) return ['', '', false];
    return [[im.getAttribute('alt'), im.getAttribute('title'), im.getAttribute('aria-label')].filter(Boolean).join(' '),
            (im.getAttribute('src') || '').split('/').pop().split('?')[0].replace(/\.[a-z0-9]+$/i, '').replace(/[-_]/g, ' '),
            true]; };
  const known = args.known || [];
  let n = 0;
  const seen = new Set();
  const push = (el, inShadow, jsOnly) => {
    if (seen.has(el)) return; seen.add(el);
    const text = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 200);
    const [ialt, isrc, hasImg] = imgInfo(el);
    const attr = [el.getAttribute('title'), el.getAttribute('aria-label'), el.getAttribute('alt'), ialt]
                 .filter(Boolean).join(' ');
    const tag = el.tagName.toLowerCase();
    const href = (tag === 'a' || tag === 'area') ? (el.getAttribute('href') || '') :
                 (el.getAttribute('data-href') || el.getAttribute('data-url') || '');
    const abs = (tag === 'a' || tag === 'area') ? (el.href || '') : '';
    const onclick = (el.getAttribute('onclick') || '').slice(0, 300);
    const blob = text + ' ' + attr + ' ' + href + ' ' + isrc + ' ' + onclick;
    const knownHit = abs && known.some(k => abs.indexOf(k) >= 0);
    if (!/trasp|transp|anticorr|33[_\/\-. ]?2013/i.test(blob) && !knownHit) return;
    const idx = args.prefix + (n++);
    el.setAttribute('data-vpa-idx', idx);
    out.push({idx, tag, href, abs, text, attr, img_src: isrc, has_img: hasImg, onclick, js_only: jsOnly,
              target: el.getAttribute('target') || '', visible: isVis(el), in_shadow: inShadow, known_hit: knownHit,
              in_footer: !!el.closest('footer, [class*=footer i], [id*=footer i]'),
              in_nav: !!el.closest('nav, header, [class*=menu i], [id*=menu i]')});
  };
  const walk = (root, inShadow) => {
    root.querySelectorAll('a[href], area[href], [onclick], [role=link], [role=menuitem], [data-href], [data-url], button')
        .forEach(el => push(el, inShadow, false));
    if (args.jsClickables) {
      root.querySelectorAll('div, span, li, p, h2, h3, h4, img, td').forEach(el => {
        const t = (el.innerText || el.getAttribute('alt') || '').trim();
        if (t.length > 0 && t.length < 60 && /trasparen|transparen/i.test(t) && getComputedStyle(el).cursor === 'pointer'
            && !el.closest('a[href]')) push(el, inShadow, true);
      });
    }
    root.querySelectorAll('*').forEach(el => { if (el.shadowRoot) walk(el.shadowRoot, true); });
  };
  walk(document, false);
  return out;
}
"""
JS_CSS_PATH = r"""
(el) => { const p = []; let e = el;
  while (e && e.nodeType === 1 && p.length < 8) {
    let s = e.tagName.toLowerCase();
    if (e.id) { p.unshift(s + '#' + CSS.escape(e.id)); break; }
    const sib = e.parentNode ? [...e.parentNode.children].filter(x => x.tagName === e.tagName) : [];
    if (sib.length > 1) s += ':nth-of-type(' + (sib.indexOf(e) + 1) + ')';
    p.unshift(s); e = e.parentElement; }
  return p.join(' > '); }
"""


# --- funzioni pure ---------------------------------------------------------------------------------

def _host(u: str) -> str:
    try:
        return (urlsplit(u or "").hostname or "").lower()
    except ValueError:
        return ""


def page_text(html: str) -> str:
    t = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", html or "", flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", unescape(t))


def _page_key(u: str) -> str:
    """URL normalizzato per «è la home?»: come `locate.norm_url`, ma tiene le rotte delle pagine a una via
    (`#!amministrazione-trasparente`, `#/trasparenza`), che sono pagine diverse dalla home (T-005). Pura."""
    frag = urlsplit((u or "").strip()).fragment
    route = frag if frag[:1] in ("!", "/") and frag.strip("!/").lower() not in ("", "home", "index") else ""
    return locate.norm_url(u) + ("#" + route.lower() if route else "")


def _platform_entity_page(u: str) -> bool:
    """La pagina della piattaforma è quella di un ente (ha un percorso o una query), non la radice del fornitore."""
    p = urlsplit((u or "").strip())
    return bool(p.path.strip("/") or p.query)


def validate_landing(html: str, url: str, home_url: str = "", entity: dict | None = None,
                     home_final: str = "") -> dict:
    """La pagina d'arrivo è l'indice di una sezione AT? Firma: titolo o intestazione con «Amministrazione
    trasparente» (o simili, anche in tedesco) più le sotto-sezioni di primo livello dell'all. A del d.lgs. 33/2013. Pura.

    Valida se: (a) intestazione AT e ≥ 3 sotto-sezioni; oppure (b) ≥ 5 sotto-sezioni non generiche; oppure
    (c) host di una piattaforma AT nota e ≥ 2 sotto-sezioni. Mai la home stessa (stesso URL normalizzato; dalla
    0.3.1 le rotte «#!…» e «#/…» delle pagine a una via sono pagine distinte, e la home che è già la pagina dell'ente
    su una piattaforma AT nota, con intestazione AT, vale come sezione: T-005).
    Con `entity` (0.2): se la pagina sta su un altro sito che non è una piattaforma AT nota serve la prova che è
    dell'ente (owner_evidence), altrimenti è la sezione di un altro ente (pilota: una federazione che rimanda al CONI)."""
    title = (re.search(r"<title[^>]*>(.*?)</title>", html or "", re.I | re.S) or [None, ""])[1]
    heads = " ".join(re.findall(r"<h[1-2][^>]*>(.*?)</h[1-2]>", html or "", re.I | re.S)[:6])
    crumbs = " ".join(re.findall(r"<[^>]+(?:breadcrumb)[^>]*>(.*?)</(?:ol|ul|nav|div)>", html or "", re.I | re.S)[:2])
    head_txt = RX_HEADING_NOT_AT.sub(" ", page_text(title + " " + heads + " " + crumbs))
    heading = bool(RX_AT_HEADING.search(head_txt))
    body = page_text(html)
    found = [k for k, rx in SUBSECTIONS if re.search(rx, body, re.I)]
    specific = [k for k in found if k not in GENERIC_SUBSECTIONS]
    platform = bool(RX_PLATFORM_HOST.search(_host(url)))
    is_home = bool(home_url) and _page_key(url) == _page_key(home_url)
    if is_home and platform and heading and _platform_entity_page(url):
        is_home = False  # T-005 (0.3.1): la «home» di IndicePA è già la sezione dell'ente sulla piattaforma AT
    reasons = []
    if heading and len(found) >= 3:
        reasons.append("heading_and_subsections")
    if len(specific) >= 5:
        reasons.append("subsections")
    if platform and len(found) >= 2:
        reasons.append("platform_page")
    owner = owner_evidence(body, url, (home_url, home_final), entity) if entity is not None else "not_checked"
    valid = bool(reasons) and not is_home and bool(owner)
    return {"valid": valid, "reasons": reasons, "heading": heading, "title": page_text(title)[:160],
            "subsections": found, "n_subsections": len(found), "platform_host": platform, "is_home": is_home,
            "owner": owner}


def registrable_domain(host: str) -> str:
    """Dominio registrabile approssimato: due etichette, tre sotto i domini di secondo livello italiani (sigla di
    provincia, gov.it, edu.it) e i più comuni esteri (co.uk, com.br…). Pura."""
    labels = [x for x in (host or "").lower().rstrip(".").split(".") if x]
    if labels[:1] == ["www"]:
        labels = labels[1:]
    if len(labels) >= 3 and ((labels[-1] == "it" and (len(labels[-2]) == 2 or labels[-2] in ("gov", "edu")))
                             or labels[-2] in ("co", "com", "org", "net", "gov", "edu", "ac")):
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def name_tokens(name: str) -> list[str]:
    """Parole distintive del nome dell'ente (≥ 5 lettere, non generiche), senza accenti. Pura."""
    import unicodedata
    n = unicodedata.normalize("NFKD", (name or "").lower())
    n = "".join(ch for ch in n if not unicodedata.combining(ch))
    return [w for w in dict.fromkeys(re.findall(r"[a-z]{5,}", n)) if w not in NAME_STOPWORDS]


def owner_evidence(text: str, url: str, homes: tuple, entity: dict | None) -> str:
    """Perché la pagina d'arrivo è dell'ente: 'same_site' (stesso dominio registrabile della home o della home dopo i
    rimandi), 'platform' (piattaforma AT nota), 'cf' (codice fiscale nella pagina), 'name:<parola>' (parola distintiva
    del nome nel testo o nell'host), 'name_not_distinctive' (il nome non ha parole distintive: non si può controllare);
    '' se la pagina sta su un altro sito senza alcuna prova. Pura."""
    host = _host(url)
    if any(h and registrable_domain(_host(h)) == registrable_domain(host) for h in homes):
        return "same_site"
    if RX_PLATFORM_HOST.search(host):
        return "platform"
    e = entity or {}
    low = (text or "").lower()
    cf = re.sub(r"\D", "", e.get("entity_id") or "")
    if len(cf) == 11 and cf in re.sub(r"[\s.]", "", low):
        return "cf"
    toks = name_tokens(e.get("name", ""))
    if not toks:
        return "name_not_distinctive"
    import unicodedata
    plain = "".join(ch for ch in unicodedata.normalize("NFKD", low) if not unicodedata.combining(ch))
    for w in toks:
        if re.search(rf"\b{w}\b", plain) or w in host:
            return f"name:{w}"
    return ""


def home_condition(html: str, title: str = "") -> str:
    """'placeholder_page' (pagina predefinita del server, dominio in vendita o parcheggiato), 'empty_page' (nessun
    testo, link, script o frame: errore applicativo come «Errore connessione all'ente») oppure ''. Pura."""
    text = page_text(html)
    if len(text) < 3000 and RX_PLACEHOLDER.search((title or "") + " " + text[:2000]):
        return "placeholder_page"
    if len(text.strip()) < 120 and not re.search(r"<(a\s[^>]*href|script|i?frame)\b", html or "", re.I):
        return "empty_page"
    return ""


def iframe_candidates(html: str, base: str, limit: int = 2) -> list[str]:
    """iframe di una pagina d'arrivo che possono contenere la sezione (indirizzo con «trasparen» o host di una
    piattaforma AT nota): la sezione incorporata da un'altra origine (pilota: CPIA con la piattaforma Sogi). Pura."""
    out: list[str] = []
    for src in re.findall(r"<i?frame\b[^>]*\ssrc\s*=\s*[\"']([^\"']+)[\"']", html or "", re.I):
        u = urljoin(base, unescape(src))
        if u.startswith("http") and u not in out and (re.search(r"trasparen|transparen", u, re.I)
                                                     or RX_PLATFORM_HOST.search(_host(u))):
            out.append(u)
    return out[:limit]


def captcha_kind(html: str, title: str = "", frame_urls: tuple = ()) -> str:
    """'captcha' (interattivo: non si risolve), 'js_challenge' (non interattivo: si aspetta), '' altrimenti."""
    blob = (html or "")[:400_000] + " " + " ".join(frame_urls)
    head = (title or "") + " " + page_text(html)[:3000]
    if RX_CAPTCHA_WALL.search(head) and (RX_CAPTCHA.search(blob) or re.search(r"captcha", head, re.I)):
        return "captcha"  # muro dichiarato (BitNinja «Visitor anti-robot validation»), anche in una pagina lunga
    if RX_CAPTCHA.search(blob):
        # un widget reCAPTCHA in un modulo di contatto non è un muro: lo è solo se la pagina è quasi vuota
        if len(page_text(html)) < 1500 or RX_JS_CHALLENGE.search(title or ""):
            return "captcha"
    if RX_JS_CHALLENGE.search(title or "") or (len(page_text(html)) < 600 and RX_JS_CHALLENGE.search(html or "")):
        return "js_challenge"
    return ""


def classify_link(link: dict, reason: str, frame_cross_origin: bool = False, menu_opened: bool = False) -> str:
    """Tipo del link che porta alla sezione (recipes.link_kind)."""
    if frame_cross_origin or link.get("in_frame"):
        return "iframe"
    if link.get("in_shadow"):
        return "shadow_dom"
    if link.get("js_only") or (not link.get("abs") and (link.get("onclick") or link.get("tag") in ("button", "div", "span", "li"))):
        return "js"
    if (link.get("href") or "").strip().lower().startswith(("javascript:", "#")) and link.get("onclick"):
        return "js"
    if reason == locate.IMG_ONLY:
        return "image_filename"
    if link.get("has_img") and not (link.get("text") or "").strip():
        # link con sola immagine: «image» se l'immagine ha un testo alternativo, altrimenti decide il nome del file
        # o l'indirizzo e il link non è accessibile (difformità at_link_image_only)
        return "image" if (link.get("attr") or "").strip() else "image_filename"
    if menu_opened and not link.get("visible_before", True):
        return "menu"
    if reason.startswith("alt/title"):
        return "attribute"
    if reason == "indirizzo del link":
        return "href"
    return "text"


def link_score_de(text: str, attr: str, href: str = "") -> tuple[int, str] | None:
    """Punteggio dei link in tedesco (Alto Adige), stessa scala di locate.link_score. Pura."""
    t, at = unescape(text or ""), unescape(attr or "")
    if RX_LINK_DE_STRONG.search(t):
        return 100, "testo del link (tedesco)"
    if RX_LINK_DE_STRONG.search(at):
        return 90, "alt/title/aria-label del link (tedesco)"
    if re.search(r"transparente[-_ ]?verwaltung|transparenz\.gvcc\.net", href or "", re.I):
        return 80, "indirizzo del link"
    if RX_LINK_DE.match(t) or RX_LINK_DE.match(at):
        return 70, "testo «Transparenz»"
    return None


def rank_links(links: list[dict], known: tuple = ()) -> list[tuple[int, str, dict]]:
    """Candidati ordinati per punteggio (locate.link_score), con i link verso un URL già noto (L1) in testa
    se non hanno testo. Esclude mailto/tel/file e i link che puntano a privacy e cookie."""
    out = []
    for i, l in enumerate(links):
        href = l.get("href") or ""
        if href and locate.RX_ESCLUSI.search(href) and not href.lower().startswith("javascript:"):
            continue
        sc = locate.link_score(l.get("text", ""), l.get("attr", ""), l.get("img_src", ""),
                               l.get("abs") or href)
        if sc is None:
            sc = link_score_de(l.get("text", ""), l.get("attr", ""), l.get("abs") or href)
        if sc is None and l.get("known_hit"):
            sc = (75, "indirizzo già noto (L1)")
        if sc is None and RX_LINK_BROAD.search(" ".join(str(l.get(k) or "") for k in ("text", "attr", "img_src",
                                                                                      "abs", "onclick")) + " " + href):
            sc = (40, "regola larga (T-005)")
        if sc is None:
            continue
        pts = sc[0] + (5 if l.get("visible") else 0) + (3 if l.get("in_footer") or l.get("in_nav") else 0)
        out.append((pts, sc[1], l))
    out.sort(key=lambda t: (-t[0], links.index(t[2])))
    return out


def urls_in_html(html: str, base: str) -> list[str]:
    """URL presenti nell'HTML della home fuori dai normali <a> (script, JSON, data-*, onclick, window.open)."""
    out: list[str] = []
    for m in RX_ANY_URL.finditer(html or ""):
        u = next(g for g in m.groups() if g)
        if u.startswith(("mailto:", "tel:", "data:", "javascript:")):
            continue
        out.append(urljoin(base, unescape(u.replace("\\/", "/"))))
    out += [m.group(0) for m in RX_PLATFORM_URL.finditer(html or "") if m.group(0).startswith("http")]
    seen, res = set(), []
    for u in out:
        if u.startswith("http") and u not in seen:
            seen.add(u)
            res.append(u)
    return res


def knowledge_candidates(html: str, base: str) -> list[tuple[str, str]]:
    """(url, link_kind) dalle URL dell'HTML della home: piattaforme AT note prima, poi percorsi con «trasparen»."""
    plat, gen = [], []
    for u in urls_in_html(html, base):
        if locate.RX_ESCLUSI.search(u):
            continue
        if RX_PLATFORM_URL.search(u):
            plat.append((u, "platform_url"))
        elif RX_AT_HREF.search(u):
            gen.append((u, "script_url"))
    return plat + gen


def sitemap_candidates(xml: str) -> tuple[list[str], list[str]]:
    """(URL AT, sitemap figlie) da un file sitemap (anche indice)."""
    locs = RX_SITEMAP_LOC.findall(xml or "")
    at = [u for u in locs if RX_AT_HREF.search(u) or re.search(r"trasparen", u, re.I)]
    at.sort(key=lambda u: (len(urlsplit(u).path), u))
    children = [u for u in locs if u.lower().endswith((".xml", ".xml.gz")) and "sitemap" in u.lower()] \
        if "<sitemapindex" in (xml or "").lower() else []
    return at, children


def robots_sitemaps(robots_txt: str) -> list[str]:
    return re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots_txt or "")


def entity_outcome(attempts: list[dict]) -> dict:
    """Esito dell'ente dall'insieme dei suoi tentativi (pura). Vince il primo livello che ha trovato dalla home;
    poi la sezione esistente ma non collegata; «non raggiungibile dalla home» solo se la home si è aperta a qualche
    livello e tutti i livelli previsti sono stati provati."""
    latest: dict[str, dict] = {}
    for a in sorted(attempts, key=lambda a: a.get("ts", "")):
        latest[a["level"]] = a  # vale l'ultimo tentativo di ogni livello (la storia resta in attempts)
    attempts = list(latest.values())
    by_level = sorted(attempts, key=lambda a: LEVELS.index(a["level"]))
    found = [a for a in by_level if a["outcome"] == "found"]
    tried = sorted({a["level"] for a in attempts if a["outcome"] != "skipped"}, key=LEVELS.index)
    if found:
        a = found[0]
        return {"outcome": "found_from_home", "level": a["level"], "at_url": a.get("at_url", ""),
                "link_kind": a.get("link_kind", ""), "method_version": a.get("method_version", ""),
                "egress": a.get("egress", ""), "levels_tried": tried}
    if attempts and all(a["outcome"] == "skipped" and (a.get("detail") or {}).get("reason") == "no_home_url"
                        for a in attempts):
        return {"outcome": "no_home_url", "level": "", "at_url": "", "link_kind": "", "levels_tried": []}
    nl = [a for a in by_level if a["outcome"] == "found_not_linked"]
    if nl:
        a = nl[0]
        return {"outcome": "found_not_linked", "level": a["level"], "at_url": a.get("at_url", ""),
                "link_kind": a.get("link_kind", ""), "method_version": a.get("method_version", ""),
                "egress": a.get("egress", ""), "levels_tried": tried}
    # L1 non apre la home (lavora sull'HTML di L0, su robots, sitemap e percorsi noti): il suo «non trovato» non dice
    # che la home si è aperta (0.2; pilota: home «Errore connessione all'ente» contata come aperta)
    opened = [a for a in attempts if a["level"] != "L1" and a["outcome"] in ("not_found", "candidate_rejected")]
    if opened:
        return {"outcome": "not_found_from_home", "level": "", "at_url": "", "link_kind": "", "levels_tried": tried}
    if any(a["outcome"] == "captcha_challenge" for a in attempts):
        return {"outcome": "captcha_challenge", "level": "", "at_url": "", "link_kind": "", "levels_tried": tried}
    return {"outcome": "home_unreachable", "level": "", "at_url": "", "link_kind": "", "levels_tried": tried}


def l5_reason(o: dict, attempts: list[dict]) -> str:
    """Motivo per mettere l'ente in coda L5 (residenziale), '' se non serve (0.2). Solo gli enti che il datacenter
    non raggiunge: home irraggiungibile (salvo la pagina segnaposto, uguale da ogni rete), CAPTCHA, oppure un link AT
    forte della home il cui indirizzo respinge il datacenter (WAF, timeout, 5xx). Pura."""
    latest: dict[str, dict] = {}
    for a in sorted(attempts, key=lambda a: a.get("ts", "")):
        latest[a["level"]] = a
    l0 = (latest.get("L0") or {}).get("detail") or {}
    if o["outcome"] == "captcha_challenge":
        return "captcha_challenge"
    if o["outcome"] == "home_unreachable":
        acc = l0.get("home_access") or "browser_only"
        return "" if acc in L5_EXCLUDED_ACCESS else f"home_unreachable:{acc}"
    if o["outcome"] in ("not_found_from_home", "found_not_linked"):
        for c in l0.get("candidates") or []:
            if (c.get("score") or 0) >= 95 and c.get("access") in BLOCKED_ACCESS:
                return f"candidate_blocked:{c['access']}"
    return ""


# home che nessuna rete cambia: pagina segnaposto e accesso con credenziali (401/407)
L5_EXCLUDED_ACCESS = ("placeholder_page", "login_required")
L5_PRIORITY = "CASE WHEN reason LIKE '%dns_error' THEN 2 WHEN reason LIKE 'candidate_blocked%' THEN 1 ELSE 0 END"


def parse_levels(spec: str) -> list[str]:
    """«L0-L4» o «L0,L2,L3» -> lista ordinata."""
    spec = spec.upper().replace(" ", "")
    if "-" in spec and "," not in spec:
        a, b = spec.split("-")
        return list(LEVELS[LEVELS.index(a):LEVELS.index(b) + 1])
    return sorted({x for x in spec.split(",") if x}, key=LEVELS.index)


def in_night_window(now: datetime | None = None) -> bool:
    """Finestra della linea di casa. Con l'ora reale decide core/tunnel.py (estensioni decise da Fabio comprese)."""
    if now is None:
        from visibilita_pa.core import tunnel
        return tunnel.in_night_window()
    from zoneinfo import ZoneInfo
    now = now.astimezone(ZoneInfo("Europe/Rome"))
    return NIGHT_WINDOW[0] <= now.hour < NIGHT_WINDOW[1]


# --- stato: tentativi, ricette, esiti ----------------------------------------------------------------

def db(path: Path | None = None) -> sqlite3.Connection:
    path = path or WORK / "discovery.sqlite"
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path, timeout=120, check_same_thread=False)
    c.execute("PRAGMA journal_mode=WAL")  # il run dal datacenter e L5 di notte scrivono nello stesso file
    c.executescript("""
      CREATE TABLE IF NOT EXISTS entities(run TEXT, entity_id TEXT, stratum TEXT, data TEXT,
                                          PRIMARY KEY(run, entity_id));
      CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY AUTOINCREMENT, run TEXT, entity_id TEXT, url TEXT,
        level TEXT, method_version TEXT, egress TEXT, ts TEXT, seconds REAL, outcome TEXT, at_url TEXT,
        link_kind TEXT, click_path TEXT, final_url TEXT, dom_sha256 TEXT, screenshot TEXT, screenshot_sha256 TEXT,
        dom_path TEXT, detail TEXT);
      CREATE INDEX IF NOT EXISTS attempts_entity ON attempts(run, entity_id);
      CREATE TABLE IF NOT EXISTS recipes(entity_id TEXT, at_url TEXT, level TEXT, start_url TEXT, click_path TEXT,
        selector TEXT, link_kind TEXT, home_reachable INTEGER, validated INTEGER, first_ok TEXT, last_ok TEXT,
        last_fail TEXT, fail_count INTEGER DEFAULT 0, method_version TEXT, egress TEXT,
        PRIMARY KEY(entity_id, at_url));
      CREATE TABLE IF NOT EXISTS entity_status(run TEXT, entity_id TEXT, outcome TEXT, level TEXT, at_url TEXT,
        link_kind TEXT, levels_tried TEXT, l5_pending INTEGER, updated TEXT, PRIMARY KEY(run, entity_id));
      CREATE TABLE IF NOT EXISTS queue(run TEXT, entity_id TEXT, level TEXT, reason TEXT, queued TEXT, done TEXT,
        PRIMARY KEY(run, entity_id, level));
      CREATE TABLE IF NOT EXISTS alt_entries(run TEXT, entity_id TEXT, source_run TEXT, source_outcome TEXT,
        candidate TEXT, source TEXT, detail TEXT, resolves INTEGER, outcome TEXT, level TEXT, at_url TEXT, ts TEXT,
        method_version TEXT, PRIMARY KEY(run, entity_id, candidate));
    """)
    return c


class Store:
    """Accesso serializzato al DB da più thread."""

    def __init__(self, path: Path | None = None):
        self.c = db(path)
        self.lk = threading.Lock()

    def attempt(self, run: str, a: dict) -> None:
        with self.lk:
            self.c.execute(
                "INSERT INTO attempts(run, entity_id, url, level, method_version, egress, ts, seconds, outcome, at_url,"
                " link_kind, click_path, final_url, dom_sha256, screenshot, screenshot_sha256, dom_path, detail)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (run, a["entity_id"], a.get("url", ""), a["level"], a["method_version"], a["egress"], a["ts"],
                 a.get("seconds"), a["outcome"], a.get("at_url", ""), a.get("link_kind", ""),
                 json.dumps(a.get("click_path") or [], ensure_ascii=False), a.get("final_url", ""),
                 a.get("dom_sha256", ""), a.get("screenshot", ""), a.get("screenshot_sha256", ""),
                 a.get("dom_path", ""), json.dumps(a.get("detail") or {}, ensure_ascii=False)))
            if a["outcome"] in ("found", "found_not_linked"):
                self._recipe(a)
            self.c.commit()

    def _recipe(self, a: dict) -> None:
        """Una ricetta per (ente, URL della sezione): vince quella dalla home, poi quella al livello più basso."""
        hr = int(a["outcome"] == "found")
        old = self.c.execute("SELECT home_reachable, level, first_ok FROM recipes WHERE entity_id = ? AND at_url = ?",
                             (a["entity_id"], a["at_url"])).fetchone()
        if old and (-old[0], old[1]) < (-hr, a["level"]):
            self.c.execute("UPDATE recipes SET last_ok = ?, fail_count = 0 WHERE entity_id = ? AND at_url = ?",
                           (a["ts"], a["entity_id"], a["at_url"]))
            return
        self.c.execute("INSERT OR REPLACE INTO recipes(entity_id, at_url, level, start_url, click_path, selector,"
                       " link_kind, home_reachable, validated, first_ok, last_ok, last_fail, fail_count, method_version,"
                       " egress) VALUES(?,?,?,?,?,?,?,?,1,?,?,NULL,0,?,?)",
                       (a["entity_id"], a["at_url"], a["level"], a.get("url", ""),
                        json.dumps(a.get("click_path") or [], ensure_ascii=False), a.get("selector", ""),
                        a.get("link_kind", ""), hr, old[2] if old else a["ts"], a["ts"], a["method_version"],
                        a["egress"]))

    def recipe_failed(self, entity_id: str, at_url: str) -> None:
        with self.lk:
            self.c.execute("UPDATE recipes SET last_fail = ?, fail_count = fail_count + 1 WHERE entity_id = ? AND"
                           " at_url = ?", (now_utc(), entity_id, at_url))
            self.c.commit()

    def status(self, run: str, entity_id: str, o: dict, l5_pending: bool) -> None:
        with self.lk:
            self.c.execute("INSERT OR REPLACE INTO entity_status VALUES(?,?,?,?,?,?,?,?,?)",
                           (run, entity_id, o["outcome"], o.get("level", ""), o.get("at_url", ""),
                            o.get("link_kind", ""), ",".join(o.get("levels_tried") or []), int(l5_pending), now_utc()))
            self.c.commit()

    def enqueue(self, run: str, entity_id: str, level: str, reason: str) -> None:
        with self.lk:
            self.c.execute("INSERT INTO queue VALUES(?,?,?,?,?,NULL) ON CONFLICT(run, entity_id, level) DO UPDATE"
                           " SET reason = excluded.reason WHERE done IS NULL", (run, entity_id, level, reason, now_utc()))
            self.c.commit()

    def dequeue(self, run: str, entity_id: str, level: str) -> None:
        with self.lk:
            self.c.execute("DELETE FROM queue WHERE run = ? AND entity_id = ? AND level = ? AND done IS NULL",
                           (run, entity_id, level))
            self.c.commit()

    def tunnel_lost(self, run: str, entity_id: str, ts: str) -> None:
        """Il tentativo L5 è caduto col tunnel: resta registrato, ma come `error` (non è un KO visto da casa)."""
        with self.lk:
            self.c.execute("UPDATE attempts SET outcome = 'error', detail = json_set(COALESCE(detail, '{}'),"
                           " '$.tunnel_lost', 1) WHERE run = ? AND entity_id = ? AND level = 'L5' AND ts = ?",
                           (run, entity_id, ts))
            self.c.commit()

    def attempts_of(self, run: str, entity_id: str) -> list[dict]:
        with self.lk:
            rows = self.c.execute("SELECT level, outcome, at_url, link_kind, method_version, egress, ts, detail"
                                  " FROM attempts WHERE run = ? AND entity_id = ?", (run, entity_id)).fetchall()
        return [{"level": r[0], "outcome": r[1], "at_url": r[2], "link_kind": r[3], "method_version": r[4],
                 "egress": r[5], "ts": r[6], "detail": json.loads(r[7] or "{}")} for r in rows]

    def best_recipe(self, entity_id: str) -> dict | None:
        """La ricetta valida più economica: prima quelle dalla home, poi per livello."""
        with self.lk:
            r = self.c.execute("SELECT at_url, level, start_url, click_path, selector, link_kind, home_reachable"
                               " FROM recipes WHERE entity_id = ? AND validated = 1 ORDER BY home_reachable DESC,"
                               " fail_count ASC, level ASC LIMIT 1", (entity_id,)).fetchone()
        if not r:
            return None
        return {"at_url": r[0], "level": r[1], "start_url": r[2], "click_path": json.loads(r[3] or "[]"),
                "selector": r[4], "link_kind": r[5], "home_reachable": bool(r[6])}


# --- prove ------------------------------------------------------------------------------------------

def evidence_dir(run: str, entity_id: str) -> Path:
    d = WORK / "evidence" / run / re.sub(r"[^A-Za-z0-9_.-]", "_", entity_id)
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_evidence(run: str, entity_id: str, level: str, html: str, png: bytes | None) -> dict:
    """DOM (gzip) e screenshot PNG della pagina d'arrivo, con sha256; percorsi relativi a WORK."""
    d = evidence_dir(run, entity_id)
    stamp = re.sub(r"[-:]", "", now_utc()).rstrip("Z")
    raw = (html or "").encode("utf-8", "replace")
    dom_sha = hashlib.sha256(raw).hexdigest()
    dom_p = d / f"{level}-{stamp}-{dom_sha[:12]}.html.gz"
    dom_p.write_bytes(gzip.compress(raw, mtime=0))
    out = {"dom_sha256": dom_sha, "dom_path": str(dom_p.relative_to(WORK))}
    if png:
        png_p = d / f"{level}-{stamp}.png"
        png_p.write_bytes(png)
        out |= {"screenshot": str(png_p.relative_to(WORK)), "screenshot_sha256": hashlib.sha256(png).hexdigest()}
    return out


# --- L0 / L1: statico ----------------------------------------------------------------------------

def _curl(url: str, pacer: Pacer, verify: bool = True) -> dict:
    """curl della pagina; handshake con chiave DH corta (Chrome lo accetta, OpenSSL 3 no) ripreso con SECLEVEL=0 e
    registrato (`weak_handshake`): T-004 e imbuto di conferma D7 (8/12/2026), come `map.fetch_page`."""
    from visibilita_pa.core.probes import checks
    from visibilita_pa.products.at.map import WEAK_TLS_ARGS, WEAK_TLS_ERRORS
    with pacer(_host(url)):
        r = checks.curl(url, UA_BOT, verifica=verify)
        err = (r.get("errore") or "").lower()
        if r.get("codice_curl") == 35 and any(e in err for e in WEAK_TLS_ERRORS):
            r2 = checks.curl(url, UA_BOT, verifica=verify, extra_args=WEAK_TLS_ARGS)
            if r2.get("status"):
                r2["weak_handshake"] = (r.get("errore") or "")[:160]
                return r2
        return r


def _static_ok(r: dict) -> bool:
    return bool(r.get("status")) and 200 <= r["status"] < 400 and not r.get("firme")


def _static_access(r: dict) -> str:
    from visibilita_pa.products.at.map import access_outcome
    return access_outcome(r)


def _validate_static(url: str, pacer: Pacer, home_url: str, hop: bool = True, verify: bool = True,
                     entity: dict | None = None, home_orig: str = "") -> tuple[dict, dict]:
    """Scarica e valida la pagina d'arrivo. Se è una pagina intermedia «Amministrazione trasparente» (intestazione AT
    ma senza l'elenco delle sotto-sezioni: tipico dei siti delle scuole che rimandano alla piattaforma esterna) si
    segue UN altro link AT da quella pagina (secondo salto, registrato in v["hop_from"]). Se la pagina incorpora la
    sezione in un iframe (piattaforma esterna) si valida l'iframe e la sezione resta la pagina che lo contiene
    (v["iframe_src"], 0.2)."""
    r = _curl(url, pacer)
    tls_bypass = ""
    if not verify and _static_access(r) == "tls_invalid":
        tls_bypass = r.get("tls_subtype") or "tls_invalid"
        r = _curl(url, pacer, verify=False)
    if not _static_ok(r):
        return r, {"valid": False, "reasons": [], "access": _static_access(r)}
    if tls_bypass:
        r["tls_bypass"] = tls_bypass
    final = r.get("finale") or url
    html = r.get("_html") or ""
    v = validate_landing(html, final, home_url, entity, home_orig)
    if v["valid"]:
        return r, v
    if not v["is_home"]:
        for src in iframe_candidates(html, final):
            fr = _curl(src, pacer, verify=verify)
            if _static_ok(fr):
                vf = validate_landing(fr.get("_html") or "", fr.get("finale") or src, home_url, entity, home_orig)
                if vf["valid"]:
                    return fr | {"finale": final}, vf | {"iframe_src": fr.get("finale") or src}
    if not hop or not v["heading"]:
        return r, v
    for nxt in second_hop_candidates(html, final, home_url):
        r2, v2 = _validate_static(nxt, pacer, home_url, hop=False, verify=verify, entity=entity, home_orig=home_orig)
        if v2["valid"]:
            return r2, v2 | {"hop_from": final}
    return r, v


def second_hop_candidates(html: str, base: str, home_url: str, limit: int = 2) -> list[str]:
    """Link AT di una pagina intermedia, diversi dalla pagina stessa e dalla home (puro)."""
    p = locate.analizza(html)
    b = urljoin(base, p.base) if p.base else base
    links = [{"href": l["href"], "abs": urljoin(b, l["href"]) if l["href"] else "", "text": l["testo"],
              "attr": l["attr"], "img_src": l["attr_img_src"], "visible": True} for l in p.link]
    return links_to_hop(links, base, home_url, limit)


def links_to_hop(links: list[dict], base: str, home_url: str, limit: int = 2) -> list[str]:
    here, home = locate.norm_url(base), locate.norm_url(home_url)
    out: list[str] = []
    for _, reason, l in rank_links(links):
        u = (l.get("abs") or "").split("#")[0]
        if not u.startswith("http") or locate.norm_url(u) in (here, home) or u in out:
            continue
        if reason == "testo che contiene «trasparen»" and not RX_PLATFORM_URL.search(u):
            continue  # «trasparenza» generica in una pagina interna: troppo debole per un secondo salto
        out.append(u)
        if len(out) >= limit:
            break
    return out


class Ctx:
    """Contesto di un ente nell'imbuto: home statica già scaricata, URL noti da L1, uscita."""

    def __init__(self, run: str, e: dict, pacer: Pacer, store: Store, egress: str = EGRESS_DATACENTER):
        self.run, self.e, self.pacer, self.store, self.egress = run, e, pacer, store, egress
        self.home_url = e.get("home_url") or ""
        self.home_static: dict | None = None
        self.tls_bypass = False
        self.static_tried: dict[str, str] = {}  # URL normalizzato -> accesso, candidati già scaricati con curl in L0
        self.blocked_hosts: set[str] = set()    # host che hanno respinto curl (WAF, CAPTCHA, 429) in questo ente
        self.known_urls: list[str] = []   # sezioni esistenti trovate in L1 (per riconoscerle poi dalla home)
        self.hint: dict | None = None      # ricetta da rigiocare (replay)


def _attempt(ctx: Ctx, level: str, t0: float, outcome: str, **kw) -> dict:
    a = {"entity_id": ctx.e["entity_id"], "url": kw.pop("url", ctx.home_url), "level": level,
         "method_version": f"{METHOD}/{LEVEL_METHOD[level]}", "egress": ctx.egress, "ts": now_utc(),
         "seconds": round(time.monotonic() - t0, 1), "outcome": outcome, **kw}
    ctx.store.attempt(ctx.run, a)
    return a


def level0(ctx: Ctx) -> dict:
    t0 = time.monotonic()
    r = _curl(ctx.home_url, ctx.pacer)
    tls_bypass = ""
    if _static_access(r) == "tls_invalid":
        # come il browser: si legge oltre il certificato non valido e lo si registra (METODO 1.2.1)
        tls_bypass = r.get("tls_subtype") or "tls_invalid"
        r = _curl(ctx.home_url, ctx.pacer, verify=False)
    ctx.tls_bypass = bool(tls_bypass)
    tgt = locate.rimando(r.get("_html") or "", r.get("finale") or ctx.home_url) if _static_ok(r) else ""
    hops = []
    if tgt and _host(tgt):
        hops.append(tgt)
        r = _curl(tgt, ctx.pacer, verify=not tls_bypass)
    ctx.home_static = r
    acc = _static_access(r)
    base = r.get("finale") or ctx.home_url
    detail = {"home_access": acc, "home_status": r.get("status"), "home_final": base, "redirect_hops": hops,
              "home_sha256": r.get("sha256_corpo") or "", **({"tls_bypass": tls_bypass} if tls_bypass else {})}
    if not _static_ok(r):
        return _attempt(ctx, "L0", t0, "home_unreachable", detail=detail, final_url=base)
    html = r.get("_html") or ""
    cond = home_condition(html, r.get("titolo") or "")
    if cond:
        # pagina segnaposto o vuota: la home dell'ente non si raggiunge all'indirizzo dichiarato (0.2)
        ev = save_evidence(ctx.run, ctx.e["entity_id"], "L0", html, None)
        return _attempt(ctx, "L0", t0, "home_unreachable", detail=detail | {"home_access": cond, "http_access": acc},
                        final_url=base, **ev)
    p = locate.analizza(html)
    b = urljoin(base, p.base) if p.base else base
    links = [{"href": l["href"], "abs": urljoin(b, l["href"]) if l["href"] else "", "text": l["testo"],
              "attr": l["attr"], "img_src": l["attr_img_src"], "has_img": bool(l["attr_img_src"]), "visible": True}
             for l in p.link]
    ranked, seen = [], set()
    for t in rank_links(links):  # un candidato per indirizzo: lo stesso link nel menu e nel piè di pagina si prova una volta
        u = t[2]["abs"] or ""
        if u.startswith("http") and locate.norm_url(u) not in seen:
            seen.add(locate.norm_url(u))
            ranked.append(t)
    tried = []
    for pts, reason, l in ranked[:3]:
        if _host(l["abs"]) in ctx.blocked_hosts:
            # stesso client, stesso host, pochi secondi dopo un rifiuto del WAF: non si riprova (meno carico sugli
            # host delle piattaforme condivise, 0.2); si riprova col browser ai livelli successivi
            tried.append({"url": l["abs"], "reason": reason, "score": pts, "valid": False, "subsections": None,
                          "access": "skipped_host_refused"})
            continue
        rr, v = _validate_static(l["abs"], ctx.pacer, base, verify=False, entity=ctx.e,
                                 home_orig=ctx.home_url)
        ctx.static_tried[locate.norm_url(l["abs"])] = v.get("access", "")
        if v.get("access") in ("waf_blocked", "captcha", "rate_limited"):
            ctx.blocked_hosts.add(_host(l["abs"]))
        tried.append({"url": l["abs"], "reason": reason, "score": pts, "valid": v["valid"],
                      "subsections": v.get("n_subsections"), "access": v.get("access", ""),
                      **({"owner": "missing"} if v.get("reasons") and not v.get("owner") else {}),
                      **({"iframe_src": v["iframe_src"]} if v.get("iframe_src") else {}),
                      **({"tls_bypass": rr["tls_bypass"]} if rr.get("tls_bypass") else {}),
                      **({"weak_handshake": True} if rr.get("weak_handshake") else {})})
        if v["valid"]:
            ev = save_evidence(ctx.run, ctx.e["entity_id"], "L0", rr.get("_html") or "", None)
            return _attempt(ctx, "L0", t0, "found", at_url=rr.get("finale") or l["abs"],
                            link_kind=classify_link(l, reason), final_url=rr.get("finale") or l["abs"],
                            click_path=[{"action": "goto", "url": base},
                                        {"action": "follow", "href": l["abs"], "text": l["text"][:120],
                                         "reason": reason}] +
                                       ([{"action": "follow", "href": rr.get("finale") or "", "hop_from": v["hop_from"]}]
                                        if v.get("hop_from") else []) +
                                       ([{"action": "read_iframe", "src": v["iframe_src"]}] if v.get("iframe_src") else []),
                            selector=f"a[href='{l['href']}']", detail=detail | {"candidates": tried,
                                                                                "validation": v}, **ev)
    return _attempt(ctx, "L0", t0, "candidate_rejected" if tried else "not_found",
                    detail=detail | {"candidates": tried}, final_url=base)


def level1(ctx: Ctx) -> dict:
    t0 = time.monotonic()
    r = ctx.home_static or {}
    if not _static_ok(r):
        return _attempt(ctx, "L1", t0, "skipped", detail={"reason": "home_not_static_reachable"})
    base = r.get("finale") or ctx.home_url
    html = r.get("_html") or ""
    tried = []

    def check(url: str, kind: str, home_reachable: bool) -> dict | None:
        if any(locate.norm_url(url) == locate.norm_url(t["url"]) for t in tried):
            return None
        prev = ctx.static_tried.get(locate.norm_url(url))
        if prev is not None or _host(url) in ctx.blocked_hosts:
            # già scaricato con lo stesso client in L0 (stesso esito), o host che ha appena respinto curl (0.2)
            tried.append({"url": url, "kind": kind, "valid": False, "subsections": None,
                          "access": "already_tried_L0" if prev is not None else "skipped_host_refused"})
            return None
        rr, v = _validate_static(url, ctx.pacer, base, verify=False, entity=ctx.e,
                                 home_orig=ctx.home_url)
        tried.append({"url": url, "kind": kind, "valid": v["valid"], "subsections": v.get("n_subsections"),
                      "access": v.get("access", ""),
                      **({"owner": "missing"} if v.get("reasons") and not v.get("owner") else {}),
                      **({"tls_bypass": rr["tls_bypass"]} if rr.get("tls_bypass") else {}),
                      **({"weak_handshake": True} if rr.get("weak_handshake") else {})})
        if not v["valid"]:
            return None
        final = rr.get("finale") or url
        ev = save_evidence(ctx.run, ctx.e["entity_id"], "L1", rr.get("_html") or "", None)
        ctx.known_urls.append(final)
        return _attempt(ctx, "L1", t0, "found" if home_reachable else "found_not_linked", at_url=final,
                        link_kind=kind, final_url=final,
                        click_path=[{"action": "goto", "url": base}, {"action": "follow", "href": url, "kind": kind}]
                        if home_reachable else [{"action": "goto", "url": url, "kind": kind}],
                        detail={"candidates": tried, "validation": v}, **ev)

    # 1. URL nell'HTML della home fuori dai link: piattaforme note e percorsi AT (raggiungibili dalla home)
    for url, kind in knowledge_candidates(html, base)[:4]:
        a = check(url, kind, True)
        if a:
            return a
    # 2. sitemap (robots.txt «Sitemap:» o /sitemap.xml): la sezione esiste, il collegamento dalla home è da provare
    host = urlsplit(base).netloc  # con la porta, se c'è
    scheme = urlsplit(base).scheme or "https"
    rob = _curl(f"{scheme}://{host}/robots.txt", ctx.pacer)
    maps = robots_sitemaps(rob.get("_html") or "") if rob.get("status") == 200 else []
    maps = maps[:2] or [f"{scheme}://{host}/sitemap.xml"]
    at_urls: list[str] = []
    for sm in maps:
        sr = _curl(sm, ctx.pacer)
        if sr.get("status") != 200:
            continue
        found, children = sitemap_candidates(sr.get("_html") or "")
        at_urls += found
        for ch in children[:2]:
            if at_urls:
                break
            cr = _curl(ch, ctx.pacer)
            if cr.get("status") == 200:
                at_urls += sitemap_candidates(cr.get("_html") or "")[0]
        if at_urls:
            break
    for url in at_urls[:2]:
        a = check(url, "sitemap", False)
        if a:
            return a
    # 3. percorsi noti sull'host della home
    for path in KNOWN_PATHS:
        a = check(f"{scheme}://{host}{path}", "known_path", False)
        if a:
            return a
    return _attempt(ctx, "L1", t0, "candidate_rejected" if any(t.get("subsections") for t in tried) else "not_found",
                    detail={"candidates": tried, "sitemaps": maps}, final_url=base)


# --- L2-L5: browser --------------------------------------------------------------------------------

_XVFB: dict = {}
_XVFB_LK = threading.Lock()


def ensure_display() -> str:
    """DISPLAY per il Chrome con finestra (L4/L5): quello dell'ambiente (xvfb-run) o un Xvfb nostro."""
    if os.environ.get("DISPLAY"):
        return os.environ["DISPLAY"]
    with _XVFB_LK:
        # un Xvfb morto (ucciso, crash) lascia in cache un DISPLAY senza server: Chrome con finestra fallisce
        # con «launched a headed browser without having a XServer running» (test intermittente, 15/12/2026)
        if "proc" in _XVFB and _XVFB["proc"].poll() is not None:
            _XVFB.clear()
        if "display" not in _XVFB:
            r, w = os.pipe()
            p = subprocess.Popen(["Xvfb", "-displayfd", str(w), "-screen", "0", "1920x1080x24", "-nolisten", "tcp"],
                                 pass_fds=(w,), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.close(w)
            num = os.read(r, 16).decode().strip()
            os.close(r)
            sock = Path(f"/tmp/.X11-unix/X{num}")
            for _ in range(50):  # il socket del server prima di passarlo a Chrome (al più 5 s)
                if sock.exists() or p.poll() is not None:
                    break
                time.sleep(0.1)
            _XVFB.update(display=f":{num}", proc=p)
            import atexit
            atexit.register(p.terminate)
        return _XVFB["display"]


EVAL_TIMEOUT_MS = 20000


def eval_bounded(fr, js: str, arg, timeout_ms: int = EVAL_TIMEOUT_MS):
    """`evaluate` con un limite di tempo. `Frame.evaluate` di playwright non ne ha: su un frame che non crea mai il
    contesto JavaScript resta fermo per sempre (blocchi dell'imbuto del 2/12 e 3/12, tutti in `extract`).
    `wait_for_function` ha il timeout; la funzione deve restituire un valore vero (un array lo è, anche vuoto) e così
    gira una volta sola."""
    h = fr.wait_for_function(js, arg=arg, timeout=timeout_ms, polling=250)
    try:
        return h.json_value()
    finally:
        try:
            h.dispose()
        except Exception:  # noqa: BLE001
            pass


BROWSER_DEADLINE_S = 1800  # oltre il tentativo più lungo misurato (1.705 s, full-2026-12 al 4/12)


def _kill_tagged(tag: str) -> int:
    """SIGKILL ai processi il cui cmdline contiene `tag` (i Chrome di un solo tentativo). Quanti ne ha colpiti."""
    import signal
    hit = 0
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            if tag.encode() in (d / "cmdline").read_bytes():
                os.kill(int(d.name), signal.SIGKILL)
                hit += 1
        except (OSError, ProcessLookupError):
            continue
    return hit


class Browser:
    """Un browser pulito per un tentativo (profilo temporaneo: nuovo contesto ogni volta, nessun dato condiviso).
    Limite di tempo per tentativo (4/12): molte chiamate di playwright non hanno timeout (`evaluate`, `mouse.wheel`…) e
    una pagina che blocca il renderer le ferma per sempre. Dopo BROWSER_DEADLINE_S un timer uccide i processi Chrome
    del tentativo (riconosciuti da un argomento `--vpa-tag` unico); la chiamata ferma fallisce e il tentativo si chiude
    con un errore registrato invece di bloccare il lavoratore."""

    def __init__(self, pw, level: str, rng: random.Random, ignore_https: bool = False):
        import uuid
        self.level, self.rng = level, rng
        self.tag = f"--vpa-tag={uuid.uuid4().hex}"
        self.killed = False
        self.human = level in ("L4", "L5")
        proxy = {"server": SOCKS} if level == "L5" else None
        if level in ("L2", "L3"):
            kw0 = {"proxy": proxy} if proxy else {}
            self.br = pw.chromium.launch(headless=True, args=[self.tag], **kw0)
            self.ctx = self.br.new_context(locale="it-IT", ignore_https_errors=ignore_https,
                                           viewport={"width": 1366, "height": 768})
            self.client = f"playwright-chromium/{self.br.version} headless"
        else:
            args = ["--window-size=1366,768", "--lang=it-IT", "--disable-blink-features=AutomationControlled",
                    "--no-first-run", "--no-default-browser-check", self.tag]
            if level == "L5":
                args.append("--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1")
            env = {**os.environ, "DISPLAY": ensure_display(), "TZ": "Europe/Rome", "LANG": "it_IT.UTF-8"}
            kw = {"proxy": proxy} if proxy else {}
            self.br = pw.chromium.launch(channel="chrome", headless=False, args=args, env=env,
                                         ignore_default_args=["--enable-automation"], **kw)
            self.ctx = self.br.new_context(locale="it-IT", timezone_id="Europe/Rome", ignore_https_errors=ignore_https,
                                           viewport={"width": 1366, "height": 768}, screen={"width": 1366, "height": 768},
                                           extra_http_headers={"Accept-Language": "it-IT,it;q=0.9,en;q=0.8"})
            from playwright_stealth import Stealth
            Stealth(navigator_languages_override=("it-IT", "it"), navigator_platform_override="Linux x86_64",
                    webgl_vendor_override="Intel Inc.", webgl_renderer_override="Intel Iris OpenGL Engine"
                    ).apply_stealth_sync(self.ctx)
            self.client = f"google-chrome/{self.br.version} headed+xvfb, {STEALTH_VERSION}"
        self.ctx.set_default_timeout(PAGE_TIMEOUT_MS)
        self._timer = threading.Timer(BROWSER_DEADLINE_S, self._deadline)
        self._timer.daemon = True
        self._timer.start()
        self.page = self.ctx.new_page()

    def _deadline(self):
        self.killed = True
        n = _kill_tagged(self.tag)
        print(f"{now_utc()} tentativo {self.level} oltre {BROWSER_DEADLINE_S} s: chiusi {n} processi del browser",
              file=sys.stderr, flush=True)

    def close(self):
        self._timer.cancel()
        try:
            try:
                self.ctx.close()
            finally:
                self.br.close()
        except Exception:  # noqa: BLE001
            if not self.killed:
                raise

    def pause(self, lo: float = 0.3, hi: float = 1.2):
        if self.human:
            self.page.wait_for_timeout(int(self.rng.uniform(lo, hi) * 1000))

    def goto(self, url: str, pacer: Pacer):
        with pacer(_host(url)):
            resp = self.page.goto(url, wait_until="domcontentloaded", timeout=PAGE_TIMEOUT_MS)
        try:
            self.page.wait_for_load_state("networkidle", timeout=12000)
        except Exception:  # noqa: BLE001  (siti con richieste continue: si va avanti dopo 12 s)
            pass
        netguard.verifica_pagina(self.page)
        return resp

    def settle_challenge(self) -> str:
        """Aspetta una challenge JS non interattiva (fino a ~15 s); 'captcha' se resta un muro interattivo."""
        for _ in range(4):
            kind = captcha_kind(self.safe_content(), self.page.title() or "", tuple(f.url for f in self.page.frames))
            if kind != "js_challenge":
                return kind
            self.page.wait_for_timeout(4000)
        return captcha_kind(self.safe_content(), self.page.title() or "", tuple(f.url for f in self.page.frames)) \
            or ""

    def safe_content(self) -> str:
        for _ in range(3):
            try:
                return "" if netguard.url_interno(self.page.url) else self.page.content()
            except Exception:  # noqa: BLE001  (navigazione in corso)
                self.page.wait_for_timeout(1000)
        return ""

    def human_move(self, loc):
        if not self.human:
            return
        try:
            bb = loc.bounding_box()
            if bb:
                self.page.mouse.move(bb["x"] + bb["width"] * self.rng.uniform(0.3, 0.7),
                                     bb["y"] + bb["height"] * self.rng.uniform(0.3, 0.7),
                                     steps=self.rng.randint(12, 30))
                self.pause(0.2, 0.6)
        except Exception:  # noqa: BLE001
            pass

    def scroll_to_bottom(self):
        for _ in range(15):
            if self.human:
                self.page.mouse.wheel(0, self.rng.randint(350, 750))
                self.pause(0.25, 0.7)
            else:
                self.page.evaluate("window.scrollBy(0, Math.max(600, window.innerHeight))")
                self.page.wait_for_timeout(250)
            at_end = self.page.evaluate("(window.innerHeight + window.scrollY) >= document.body.scrollHeight - 4")
            if at_end:
                break
        self.page.wait_for_timeout(800)

    def accept_consent(self) -> dict:
        """Clic sul solo pulsante di consenso del banner dei cookie (CMP note, poi testo «Accetta»/«OK»)."""
        for sel in CMP_SELECTORS:
            try:
                loc = self.page.locator(sel)
                if loc.count() and loc.first.is_visible():
                    self.human_move(loc.first)
                    loc.first.click(timeout=4000)
                    self.page.wait_for_timeout(1000)
                    return {"action": "consent", "selector": sel}
            except Exception:  # noqa: BLE001
                continue
        try:
            cands = eval_bounded(self.page.main_frame, JS_CONSENT_CANDIDATES, None)
        except Exception:  # noqa: BLE001
            cands = []
        for c in cands:
            if RX_CONSENT_TEXT.match(c["text"] or ""):
                sel = f"[data-vpa-consent='{c['idx']}']"
                try:
                    loc = self.page.locator(sel).first
                    self.human_move(loc)
                    loc.click(timeout=4000)
                    self.page.wait_for_timeout(1000)
                    return {"action": "consent", "text": c["text"]}
                except Exception:  # noqa: BLE001
                    continue
        return {}

    def open_menus(self) -> list[dict]:
        steps = []
        for sel in MENU_SELECTORS:
            try:
                loc = self.page.locator(sel)
                n = min(loc.count(), 2)
                for i in range(n):
                    el = loc.nth(i)
                    if el.is_visible():
                        self.human_move(el)
                        el.click(timeout=3000)
                        self.page.wait_for_timeout(600)
                        steps.append({"action": "open_menu", "selector": sel, "nth": i})
            except Exception:  # noqa: BLE001
                continue
            if len(steps) >= 3:
                break
        try:  # menu a tendina e mega menu: passaggio del mouse sulle voci di primo livello
            items = self.page.locator("nav li:has(ul) > a, nav li:has(ul) > button, [role=menubar] > li > a")
            for i in range(min(items.count(), 8)):
                el = items.nth(i)
                if el.is_visible():
                    el.hover(timeout=2000)
                    self.page.wait_for_timeout(300)
            if items.count():
                steps.append({"action": "hover_menus", "n": min(items.count(), 8)})
        except Exception:  # noqa: BLE001
            pass
        return steps

    def extract(self, cross_origin: bool, js_clickables: bool, known: list[str]) -> list[dict]:
        """Link candidati da tutti i frame ammessi; ogni link porta il frame (indice) per il clic."""
        main_origin = "{0.scheme}://{0.netloc}".format(urlsplit(self.page.url))
        links = []
        for fi, fr in enumerate(self.page.frames):
            fo = "{0.scheme}://{0.netloc}".format(urlsplit(fr.url or ""))
            same = fi == 0 or fo == main_origin
            if not same and not cross_origin:
                continue
            try:
                got = eval_bounded(fr, JS_EXTRACT, {"prefix": f"f{fi}x", "jsClickables": js_clickables,
                                                    "known": [urlsplit(k).netloc + urlsplit(k).path.rstrip("/")
                                                              for k in known]})
            except Exception:  # noqa: BLE001  (frame staccato o vuoto)
                continue
            for l in got:
                l.update(frame=fi, in_frame=fi > 0, frame_cross_origin=not same, frame_url=fr.url[:300])
            links += got
        return links


def _browser_level(ctx: Ctx, level: str, pw) -> dict:
    """L2 (rendering), L3 (interazione), L4/L5 (Chrome stealth, interazione da utente)."""
    t0 = time.monotonic()
    interact = level in ("L3", "L4", "L5")
    rng = random.Random(f"{ctx.e['entity_id']}|{level}|{now_utc()[:10]}")
    detail: dict = {"client": ""}
    steps: list[dict] = [{"action": "goto", "url": ctx.home_url}]
    try:
        b = Browser(pw, level, rng)
    except Exception as exc:  # noqa: BLE001
        return _attempt(ctx, level, t0, "error", detail={"error": f"launch: {type(exc).__name__}: {exc}"[:300]})
    detail["client"] = b.client
    try:
        try:
            resp = b.goto(ctx.home_url, ctx.pacer)
        except Exception as exc:  # noqa: BLE001
            if "ERR_CERT" not in str(exc):
                return _attempt(ctx, level, t0, "home_unreachable",
                                detail=detail | {"error": f"{type(exc).__name__}: {exc}"[:300]})
            # certificato non valido: l'utente vede un avviso e può proseguire; si legge oltre il certificato e lo si
            # registra (stessa regola della home con TLS non valido, METODO 1.2.1)
            detail["tls_bypass"] = str(exc).split("net::", 1)[-1].split(" ", 1)[0][:60]
            b.close()
            try:
                b = Browser(pw, level, rng, ignore_https=True)
                resp = b.goto(ctx.home_url, ctx.pacer)
            except Exception as exc2:  # noqa: BLE001
                return _attempt(ctx, level, t0, "home_unreachable",
                                detail=detail | {"error": f"{type(exc2).__name__}: {exc2}"[:300]})
        home_final = b.page.url
        status = resp.status if resp else None
        detail |= {"home_status": status, "home_final": home_final, "home_title": (b.page.title() or "")[:160]}
        ck = b.settle_challenge()
        if ck == "captcha":
            ev = save_evidence(ctx.run, ctx.e["entity_id"], level, b.safe_content(), b.page.screenshot())
            return _attempt(ctx, level, t0, "captcha_challenge", detail=detail, final_url=b.page.url, **ev)
        if status and status >= 400 and len(page_text(b.safe_content())) < 800:
            ev = save_evidence(ctx.run, ctx.e["entity_id"], level, b.safe_content(), b.page.screenshot())
            return _attempt(ctx, level, t0, "home_unreachable", detail=detail | {"challenge": ck}, final_url=home_final,
                            **ev)
        home_html = b.safe_content()
        detail["home_dom_sha256"] = hashlib.sha256(home_html.encode("utf-8", "replace")).hexdigest()
        detail["trasparen_occurrences"] = len(re.findall(r"trasparen|transparen", home_html, re.I))
        cond = home_condition(home_html, b.page.title() or "")
        if cond:  # pagina segnaposto o vuota anche dopo JavaScript (0.2)
            ev = save_evidence(ctx.run, ctx.e["entity_id"], level, home_html, b.page.screenshot())
            return _attempt(ctx, level, t0, "home_unreachable", detail=detail | {"home_access": cond},
                            final_url=home_final, **ev)
        visible_before: set[str] = set()
        if interact:
            pre = b.extract(cross_origin=True, js_clickables=True, known=ctx.known_urls)
            visible_before = {l["text"] + "|" + l["abs"] for l in pre if l.get("visible")}
            c = b.accept_consent()
            if c:
                steps.append(c)
            b.scroll_to_bottom()
            steps.append({"action": "scroll_to_footer"})
            steps += b.open_menus()
        links = b.extract(cross_origin=interact, js_clickables=interact, known=ctx.known_urls)
        for l in links:
            l["visible_before"] = (l["text"] + "|" + l["abs"]) in visible_before if interact else True
        ranked, seen = [], set()
        for t in rank_links(links):  # lo stesso indirizzo (menu, piè di pagina, banner) si prova una volta (0.2)
            u = (t[2].get("abs") or "").split("#")[0]
            key = locate.norm_url(u) if u.startswith("http") and not t[2].get("js_only") and \
                u != home_final.split("#")[0] else f"js:{t[2]['idx']}"
            if key not in seen:
                seen.add(key)
                ranked.append(t)
        detail["links_seen"] = len(links)
        tried = []
        for pts, reason, l in ranked[:4]:
            try:  # selettore CSS del candidato, prima di lasciare la pagina (per la ricetta)
                sel = b.page.frames[l["frame"]].locator(f"[data-vpa-idx='{l['idx']}']").first.evaluate(
                    JS_CSS_PATH, timeout=3000)
                sel = (f"frame[{l['frame']}] >> " if l["frame"] else "") + sel
            except Exception:  # noqa: BLE001
                sel = ""
            res = _follow(b, ctx, level, l, interact, home_final)
            tried.append({"text": l["text"][:80], "href": l["abs"][:300], "reason": reason, "score": pts,
                          "valid": res["valid"], "landing": res.get("url", "")[:300],
                          "subsections": res.get("n_subsections"), "how": res.get("how", ""),
                          "error": res.get("error", ""),
                          **({"owner": "missing"} if (res.get("validation") or {}).get("reasons")
                             and not (res.get("validation") or {}).get("owner") else {})})
            if res["valid"]:
                kind = classify_link(l, reason, l.get("frame_cross_origin", False), interact)
                if l.get("in_footer") and kind == "text":
                    kind = "footer"
                ev = save_evidence(ctx.run, ctx.e["entity_id"], level, res["html"], res.get("png"))
                path = steps + [{"action": res.get("how", "goto"), "text": l["text"][:120], "href": l["abs"][:500],
                                 "frame": l["frame"], "reason": reason}]
                if res["validation"].get("hop_from"):
                    path.append({"action": "follow", "href": res["url"][:500], "hop_from": res["validation"]["hop_from"]})
                return _attempt(ctx, level, t0, "found", at_url=res["url"], link_kind=kind, final_url=res["url"],
                                click_path=path, selector=sel,
                                detail=detail | {"candidates": tried, "validation": res["validation"]}, **ev)
            if res.get("restore"):
                try:
                    b.goto(ctx.home_url, ctx.pacer)
                    if interact:
                        b.scroll_to_bottom()
                        b.open_menus()
                    b.extract(cross_origin=interact, js_clickables=interact, known=ctx.known_urls)
                except Exception:  # noqa: BLE001
                    break
        try:
            png = b.page.screenshot()
        except Exception:  # noqa: BLE001
            png = None
        ev = save_evidence(ctx.run, ctx.e["entity_id"], level, home_html, png)
        # la home ha risposto con un errore (WAF, 403…) e una pagina breve: non si è aperta davvero. Una home completa
        # servita con un codice d'errore (pilota: un 401 con tutto il sito) si è aperta (0.2)
        error_page = (status or 0) >= 400 and len(page_text(home_html)) < 2500
        outcome = "home_unreachable" if error_page else ("candidate_rejected" if tried else "not_found")
        return _attempt(ctx, level, t0, outcome, final_url=home_final,
                        click_path=steps, detail=detail | {"candidates": tried, "challenge": ck}, **ev)
    except Exception as exc:  # noqa: BLE001
        extra = {"browser_deadline_s": BROWSER_DEADLINE_S} if b.killed else {}
        return _attempt(ctx, level, t0, "error", detail=detail | extra | {"error": f"{type(exc).__name__}: {exc}"[:300]})
    finally:
        try:
            b.close()
        except Exception:  # noqa: BLE001
            pass


def _follow(b: Browser, ctx: Ctx, level: str, l: dict, interact: bool, home_final: str) -> dict:
    """Va al candidato: L2 apre l'href; L3+ CLICCA come un utente (anche gestori JS, window.open, redirect).
    Restituisce la validazione della pagina d'arrivo con DOM e screenshot."""
    page = b.page
    out = {"valid": False}
    href = l.get("abs") or ""
    js_like = not href.startswith("http") or l.get("js_only") or href.split("#")[0] == page.url.split("#")[0]
    if not interact:
        if js_like:
            return out | {"error": "js_only_link_needs_L3"}
        try:
            b.goto(href, ctx.pacer)
        except Exception as exc:  # noqa: BLE001
            return out | {"error": f"{type(exc).__name__}: {exc}"[:200], "restore": True}
        target, how = page, "goto"
    else:
        fr = page.frames[l["frame"]] if l["frame"] < len(page.frames) else page.main_frame
        loc = fr.locator(f"[data-vpa-idx='{l['idx']}']").first
        n_pages = len(b.ctx.pages)
        try:
            loc.scroll_into_view_if_needed(timeout=3000)
            b.human_move(loc)
            with ctx.pacer(_host(href) or _host(page.url)):
                loc.click(timeout=6000, force=not loc.is_visible())
        except Exception as exc:  # noqa: BLE001
            if href.startswith("http") and not js_like:
                try:  # il clic non riesce (elemento coperto): si apre l'href, registrato come tale
                    b.goto(href, ctx.pacer)
                    target, how = page, "goto_after_click_failed"
                except Exception as exc2:  # noqa: BLE001
                    return out | {"error": f"{type(exc2).__name__}: {exc2}"[:200], "restore": True}
            else:
                return out | {"error": f"click: {type(exc).__name__}: {exc}"[:200]}
        else:
            how = "click"
            page.wait_for_timeout(2500)
            target = b.ctx.pages[-1] if len(b.ctx.pages) > n_pages else page
            if target is not page:
                how = "click_popup"
            try:
                target.wait_for_load_state("domcontentloaded", timeout=20000)
                target.wait_for_load_state("networkidle", timeout=10000)
            except Exception:  # noqa: BLE001
                pass
    if netguard.url_interno(target.url):  # il clic porta a un indirizzo interno: nulla si legge né si fotografa
        if target is not page:
            target.close()
        return out | {"error": netguard.NON_PUBLIC, "restore": True}
    html = ""
    for _ in range(3):
        try:
            html = target.content()
            break
        except Exception:  # noqa: BLE001
            target.wait_for_timeout(1000)
    url = target.url
    v = validate_landing(html, url, home_final, ctx.e, ctx.home_url)
    if not v["valid"] and not v["is_home"]:
        # sezione incorporata in un iframe di una piattaforma esterna: vale il contenuto dell'iframe (0.2)
        for fr in target.frames[1:]:
            if not (re.search(r"trasparen|transparen", fr.url or "", re.I) or RX_PLATFORM_HOST.search(_host(fr.url))) \
                    or netguard.url_interno(fr.url):
                continue
            try:
                fh = fr.content()
            except Exception:  # noqa: BLE001
                continue
            vf = validate_landing(fh, fr.url, home_final, ctx.e, ctx.home_url)
            if vf["valid"]:
                html, v, how = fh, vf | {"iframe_src": fr.url[:500]}, how + "+iframe"
                break
    if not v["valid"] and v["heading"]:
        # pagina intermedia: un secondo salto verso il link AT più forte della pagina (piattaforme esterne)
        try:
            hop_links = eval_bounded(target.main_frame, JS_EXTRACT, {"prefix": "h", "jsClickables": False, "known": []})
        except Exception:  # noqa: BLE001
            hop_links = []
        for nxt in links_to_hop(hop_links, url, home_final):
            try:
                with ctx.pacer(_host(nxt)):
                    target.goto(nxt, wait_until="domcontentloaded", timeout=PAGE_TIMEOUT_MS)
                try:
                    target.wait_for_load_state("networkidle", timeout=10000)
                except Exception:  # noqa: BLE001
                    pass
                netguard.verifica_pagina(target)
                h2 = target.content()
            except Exception:  # noqa: BLE001
                continue
            v2 = validate_landing(h2, target.url, home_final, ctx.e, ctx.home_url)
            if v2["valid"]:
                html, v, how = h2, v2 | {"hop_from": url}, how + "+hop"
                url = target.url
                break
    png = None
    try:
        png = None if netguard.url_interno(target.url) else target.screenshot()
    except Exception:  # noqa: BLE001
        pass
    restore = True
    if target is not page:
        try:
            target.close()
        except Exception:  # noqa: BLE001
            pass
        restore = page.url.split("#")[0] != home_final.split("#")[0]
    return {"valid": v["valid"], "validation": v, "url": url, "html": html, "png": png, "how": how,
            "n_subsections": v["n_subsections"], "restore": restore and not v["valid"]}


# --- imbuto -----------------------------------------------------------------------------------------

def run_level(ctx: Ctx, level: str, pw_get) -> dict:
    if level == "L0":
        return level0(ctx)
    if level == "L1":
        return level1(ctx)
    pw = pw_get()
    if pw is None:
        return _attempt(ctx, level, time.monotonic(), "error", detail={"error": "playwright unavailable"})
    return _browser_level(ctx, level, pw)


def funnel(ctx: Ctx, levels: list[str], pw_get) -> list[dict]:
    """Dal livello più semplice al più costoso; ci si ferma al primo livello che trova la sezione DALLA HOME.
    Con una ricetta (ctx.hint) si rigioca prima il suo livello; se fallisce si riparte dall'imbuto completo."""
    e = ctx.e
    if not ctx.home_url:
        return [_attempt(ctx, lv, time.monotonic(), "skipped", detail={"reason": "no_home_url"}) for lv in levels[:1]]
    out: list[dict] = []
    if ctx.hint and ctx.hint["level"] in levels and ctx.hint["home_reachable"]:
        lv = ctx.hint["level"]
        if lv == "L1" and ctx.home_static is None:
            out.append(level0(ctx))
            if out[-1]["outcome"] == "found":
                return out
        a = run_level(ctx, lv, pw_get)
        out.append(a)
        if a["outcome"] == "found":
            return out
        ctx.store.recipe_failed(e["entity_id"], ctx.hint["at_url"])
    dead = ""  # dopo L0: dominio che non risolve o pagina segnaposto, uguali a ogni livello dal datacenter
    for lv in levels:
        if any(x["level"] == lv for x in out):
            continue
        if dead and lv in ("L1", "L2", "L3", "L4"):
            out.append(_attempt(ctx, lv, time.monotonic(), "skipped", detail={"reason": dead}))
            continue
        a = run_level(ctx, lv, pw_get)
        out.append(a)
        if lv == "L0" and (a.get("detail") or {}).get("home_access") in ("dns_error", "placeholder_page"):
            dead = a["detail"]["home_access"]
        if a["outcome"] == "found":
            break
    return out


def finish_entity(ctx: Ctx, levels: list[str], residential_planned: bool) -> dict:
    atts = ctx.store.attempts_of(ctx.run, ctx.e["entity_id"])
    o = entity_outcome(atts)
    reason = l5_reason(o, atts) if residential_planned and "L5" not in o["levels_tried"] else ""
    pending = bool(reason)
    if pending:
        ctx.store.enqueue(ctx.run, ctx.e["entity_id"], "L5", reason)
    elif residential_planned:
        ctx.store.dequeue(ctx.run, ctx.e["entity_id"], "L5")  # risolto da un passaggio successivo dal datacenter
    ctx.store.status(ctx.run, ctx.e["entity_id"], o, pending)
    return o


def _pw_factory(tl: threading.local):
    def get():
        if not hasattr(tl, "pw"):
            try:
                from playwright.sync_api import sync_playwright
                tl.pw = sync_playwright().start()
            except Exception as exc:  # noqa: BLE001
                print(f"{now_utc()} playwright unavailable: {exc}", flush=True)
                tl.pw = None
        return tl.pw
    return get


def _run_entities(run: str, ents: list[dict], levels: list[str], parallel: int, egress: str,
                  replay: bool = False, residential_planned: bool = True) -> None:
    store, pacer = Store(), Pacer()
    tl = threading.local()
    groups: dict[str, list] = defaultdict(list)
    hosts = sorted({_host(e.get("home_url") or "") for e in ents})
    with ThreadPoolExecutor(32) as ex:  # DNS in parallelo: 20.000 host uno alla volta richiedono ore
        keys = dict(zip(hosts, ex.map(pacer.key_for, hosts)))
    for e in ents:
        groups[keys[_host(e.get("home_url") or "")]].append(e)
    print(f"{now_utc()} discovery run={run} levels={','.join(levels)} egress={egress} entities={len(ents)} "
          f"ip_groups={len(groups)} parallel={parallel}", flush=True)
    done = [0]
    lk = threading.Lock()

    def work(group):
        get = _pw_factory(tl)
        for e in group:
            ctx = Ctx(run, e, pacer, store, egress)
            if replay:
                ctx.hint = store.best_recipe(e["entity_id"])
            try:
                funnel(ctx, levels, get)
                o = finish_entity(ctx, levels, residential_planned)
            except Exception as exc:  # noqa: BLE001
                _attempt(ctx, levels[0], time.monotonic(), "error", detail={"error": f"{type(exc).__name__}: {exc}"[:300]})
                o = {"outcome": "error"}
            with lk:
                done[0] += 1
                print(f"{now_utc()} {done[0]}/{len(ents)} {e['entity_id']} {o['outcome']} {o.get('level', '')}",
                      flush=True)
        if getattr(tl, "pw", None):
            tl.pw.stop()
        tl.__dict__.pop("pw", None)  # il thread del pool serve altri gruppi: Playwright si riapre

    with ThreadPoolExecutor(parallel) as ex:
        list(ex.map(work, sorted(groups.values(), key=len, reverse=True)))


def _load_entities(run: str, path: str | None) -> list[dict]:
    c = db()
    if path:
        for e in json.loads(Path(path).read_text(encoding="utf-8")):
            c.execute("INSERT OR IGNORE INTO entities VALUES(?,?,?,?)",
                      (run, e["entity_id"], e.get("stratum", ""), json.dumps(e, ensure_ascii=False)))
        c.commit()
    ents = [json.loads(d) for (d,) in c.execute("SELECT data FROM entities WHERE run = ?", (run,))]
    c.close()
    return ents


def cmd_run(a):
    levels = parse_levels(a.levels)
    if "L5" in levels:
        print("L5 si esegue solo con il comando `residential` (finestra notturna, tunnel provato)", file=sys.stderr)
        return 2
    ents = _load_entities(a.run, a.entities)
    c = db()
    status = dict(c.execute("SELECT entity_id, outcome FROM entity_status WHERE run = ?", (a.run,)).fetchall())
    c.close()
    redo = set(a.redo_outcomes.split(",")) if a.redo_outcomes else set()
    only = set(a.only.split(",")) if getattr(a, "only", "") else set()
    todo = ([e for e in ents if e["entity_id"] in only] if only else
            [e for e in ents if e["entity_id"] not in status or a.redo or status[e["entity_id"]] in redo])
    if a.limit:
        todo = todo[:a.limit]
    _run_entities(a.run, todo, levels, a.parallel, EGRESS_DATACENTER, replay=a.replay)
    return 0


def tunnel_ok() -> tuple[bool, str]:
    """Prova vera del tunnel (non solo la porta aperta): IP di uscita via SOCKS con DNS remoto. Fallisce chiuso."""
    for target in ("https://api.ipify.org", "https://www.google.com/generate_204", "https://www.wikipedia.org/",
                   "https://example.com/"):  # 4/12: dal vecchio tunnel Google cade sempre
        r = subprocess.run(["curl", "-s", "-m", "25", "--proxy", "socks5h://127.0.0.1:1080", "-o", "-", "-w",
                            "\n%{http_code}", target], capture_output=True)
        if r.returncode == 0:
            body = r.stdout.decode("utf-8", "replace").rsplit("\n", 1)
            return True, body[0][:64] if target.endswith("ipify.org") else "ok"
    return False, ""


# altri lavori del progetto che usano il tunnel di casa, con le connessioni che tengono (jobs_watchdog.sh): il totale
# del progetto non supera mai 3 (/opt/residenziale/LEGGIMI.md)
TUNNEL_MAX = 3
TUNNEL_JOBS = (("countercheck.py run", 3), ("map cross-pvl-residential", 1), ("confirm_sites.py --retry-errors", 1),
               ("confirm_sites.py --recheck-home-errors", 1), ("validate_control.py --recheck-home-errors", 1))


def tunnel_connections_in_use() -> int:
    """Connessioni del tunnel tenute dagli altri lavori via casa ora attivi (processi dell'utente corrente), più gli
    slot di core/tunnel.py tenuti dai lavori che li usano (W1-0: AT-04 da casa, blacklist_check, coda di map...)."""
    used = 0
    for pattern, conns in TUNNEL_JOBS:
        r = subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", f"python.*{pattern}"], capture_output=True)
        if r.returncode == 0:
            used += conns
    return used + tunnel_slots_in_use() + tunnel_unlisted_jobs()


def tunnel_slots_in_use() -> int:
    """Slot del tunnel tenuti ora (core/tunnel.py). Se non si leggono, il tunnel si considera pieno (fail closed)."""
    try:
        from visibilita_pa.core.tunnel import slots_in_use
        return slots_in_use()
    except Exception as exc:  # noqa: BLE001
        print(f"{now_utc()} slot del tunnel illeggibili ({type(exc).__name__}: {exc}): tunnel considerato pieno",
              flush=True)
        return TUNNEL_MAX


def tunnel_unlisted_jobs() -> int:
    """Connessioni dei lavori via casa senza slot che core/tunnel.py riconosce e TUNNEL_JOBS no (W1-0, ops-pace-0.2:
    `map … --ladder` e run_cases_tunnel.py, di qualunque utente). Se non si leggono, il tunnel si considera pieno."""
    try:
        from visibilita_pa.core.tunnel import legacy_connections
        return legacy_connections(except_fragments=[p for p, _ in TUNNEL_JOBS] + ["discovery residential"])
    except Exception as exc:  # noqa: BLE001
        print(f"{now_utc()} lavori via casa illeggibili ({type(exc).__name__}: {exc}): tunnel considerato pieno",
              flush=True)
        return TUNNEL_MAX


L5_JOB = "at-discovery-l5"  # nome in core/tunnel.PRIORITY
L5_ENTITY_RESERVE = 20  # URL via casa al massimo per ente: un ente parte solo se il tetto della notte ne ha ancora tanti


class _CountingPacer:
    """Pacer dell'L5 che registra ogni richiesta via casa nel tetto della notte (ops-pace-0.4, regola g1 di D8)."""

    def __init__(self, pacer: Pacer, slot):
        self._pacer, self._slot = pacer, slot

    def __call__(self, host: str):
        self._slot.record(1)
        return self._pacer(host)

    def __getattr__(self, name):
        return getattr(self._pacer, name)


def cmd_residential(a):
    """L5 sulla coda dell'imbuto: solo nella finestra notturna, tunnel provato prima e durante.
    Dalla ops-pace-0.4 (regola g1 di D8, Fabio 2/12): uno slot di core/tunnel.py (un filo), solo dopo il `.finished`
    della controprova, entro il tetto comune di URL via casa per notte (ogni richiesta si registra; un ente parte solo
    se restano almeno L5_ENTITY_RESERVE URL)."""
    if not in_night_window() and not a.smoke:
        print(f"{now_utc()} fuori dalla finestra notturna {NIGHT_WINDOW[0]:02d}:00-{NIGHT_WINDOW[1]:02d}:00 Europe/Rome: "
              "niente L5", flush=True)
        return 3
    ok, ip = tunnel_ok()
    if not ok:
        print(f"{now_utc()} tunnel residenziale giù: L5 non parte (fail closed)", flush=True)
        return 3
    print(f"{now_utc()} tunnel ok, uscita {ip}", flush=True)
    c = db()
    runs = ([r for (r,) in c.execute("SELECT DISTINCT run FROM queue WHERE level = 'L5' AND done IS NULL")]
            if a.run == "all" else a.run.split(","))
    q = []
    for run in runs:
        ents = {e["entity_id"]: e for e in _load_entities(run, None)}
        for eid, reason in c.execute(f"SELECT entity_id, reason FROM queue WHERE run = ? AND level = 'L5' AND done IS NULL"
                                     f" ORDER BY {L5_PRIORITY}, queued", (run,)):
            if eid in ents and not any((reason or "").endswith(":" + x) for x in L5_EXCLUDED_ACCESS):
                q.append((run, ents[eid], reason))
    c.close()
    # prima i blocchi del datacenter (WAF, CAPTCHA, timeout), poi i link AT bloccati, ultimi i domini che non risolvono
    q.sort(key=lambda t: (2 if (t[2] or "").endswith("dns_error") else 1 if (t[2] or "").startswith("candidate_blocked")
                          else 0))
    todo = q[: (2 if a.smoke else (a.limit or None))]
    from visibilita_pa.core import tunnel
    slot = None
    if not a.smoke:  # la prova fuori finestra (--smoke, 2 enti) resta senza slot, come prima
        slot = tunnel.acquire_slot(L5_JOB)
        if slot is None:
            st = tunnel.status()
            why = tunnel.gate_reason(L5_JOB) or ("tunnel pieno" if st["free"] <= 0 else "slot non disponibile")
            print(f"{now_utc()} nessuno slot del tunnel per L5 ({why}; connessioni {st['connections_in_use']}, "
                  f"tetto della notte {st['night_budget']['used']}/{st['night_budget']['cap']}): niente L5", flush=True)
            return 3
    parallel = 1  # g1: uno slot per lavoro, quindi un filo (prima fino a --parallel 3)
    used = tunnel_connections_in_use()
    print(f"{now_utc()} L5 runs={','.join(runs)} in coda={len(q)} da fare={len(todo)} parallel={parallel} "
          f"slot={getattr(slot, 'index', '-')} (connessioni del progetto nel tunnel: {used})", flush=True)
    store = Store()
    pacer = _CountingPacer(Pacer(), slot) if slot is not None else Pacer()
    tl = threading.local()
    stop = threading.Event()

    def work(chunk):
        get = _pw_factory(tl)
        for run, e, reason in chunk:
            if stop.is_set() or (not a.smoke and not in_night_window()):
                stop.set()
                break
            if slot is not None:
                if slot.should_yield():
                    print(f"{now_utc()} L5 lascia lo slot (finestra chiusa, tetto della notte o lavoro più "
                          f"importante in attesa): {tunnel.night_budget()}", flush=True)
                    stop.set()
                    break
                if tunnel.night_budget()["remaining"] < L5_ENTITY_RESERVE:
                    print(f"{now_utc()} tetto della notte quasi raggiunto: L5 si ferma {tunnel.night_budget()}",
                          flush=True)
                    stop.set()
                    break
                if tunnel.connections_in_use() > TUNNEL_MAX:
                    print(f"{now_utc()} è partito un altro lavoro via casa: L5 si ferma (max {TUNNEL_MAX} connessioni)",
                          flush=True)
                    stop.set()
                    break
            elif tunnel_connections_in_use() + parallel > TUNNEL_MAX:
                print(f"{now_utc()} è partito un altro lavoro via casa: L5 si ferma (max {TUNNEL_MAX} connessioni)",
                      flush=True)
                stop.set()
                break
            ok, _ = tunnel_ok()
            if not ok:
                print(f"{now_utc()} tunnel perso: stop", flush=True)
                stop.set()
                break
            ctx = Ctx(run, e, pacer, store, EGRESS_RESIDENTIAL)
            att = run_level(ctx, "L5", get)
            if att["outcome"] in ("home_unreachable", "error") and not tunnel_ok()[0]:
                # il tunnel è caduto durante il tentativo: non è un KO da casa; l'ente resta in coda (fail closed)
                store.tunnel_lost(run, e["entity_id"], att["ts"])
                print(f"{now_utc()} tunnel perso durante {e['entity_id']}: stop", flush=True)
                stop.set()
                break
            o = finish_entity(ctx, list(LEVELS), residential_planned=False)
            with store.lk:
                store.c.execute("UPDATE queue SET done = ? WHERE run = ? AND entity_id = ? AND level = 'L5'",
                                (now_utc(), run, e["entity_id"]))
                store.c.commit()
            print(f"{now_utc()} L5 {run} {e['entity_id']} {reason} -> {o['outcome']} {o.get('level', '')}", flush=True)
        if getattr(tl, "pw", None):
            tl.pw.stop()
        tl.__dict__.pop("pw", None)  # il thread del pool serve altri gruppi: Playwright si riapre

    chunks = [todo[i::parallel] for i in range(parallel)]
    try:
        with ThreadPoolExecutor(parallel) as ex:
            list(ex.map(work, chunks))
    finally:
        if slot is not None:
            slot.release()
    # 0 solo a coda finita (un watchdog può segnare il lavoro come concluso); 4 se fermato da finestra, tunnel o altri
    # lavori via casa: si riprende la notte dopo
    return 4 if stop.is_set() or len(todo) < len(q) else 0


def cmd_recompute(a):
    """Ricalcola esito per ente e coda L5 dai tentativi già registrati, senza rete (dopo una correzione della regola
    d'esito). Non tocca le righe della coda già fatte."""
    store = Store()
    ents = _load_entities(a.run, None)
    before = dict(store.c.execute("SELECT entity_id, outcome FROM entity_status WHERE run = ?", (a.run,)).fetchall())
    changed = Counter()
    for e in ents:
        if e["entity_id"] not in before:
            continue
        ctx = Ctx(a.run, e, Pacer(), store)
        o = finish_entity(ctx, list(LEVELS[:5]), residential_planned=True)
        if o["outcome"] != before[e["entity_id"]]:
            changed[f"{before[e['entity_id']]} -> {o['outcome']}"] += 1
    print(f"{now_utc()} recompute run={a.run}: {sum(changed.values())} esiti cambiati {dict(changed)}", flush=True)
    return 0


def cmd_replay(a):
    ents = _load_entities(a.run, a.entities)
    _run_entities(a.run, ents[: a.limit or None], parse_levels(a.levels), a.parallel, EGRESS_DATACENTER, replay=True)
    return 0


# --- campione del pilota -------------------------------------------------------------------------

def monitor_entities() -> list[tuple[dict, dict]]:
    """(record per l'imbuto, entità del Monitor) per ogni ente di build/real/run.json. Home dal perimetro IPA
    riconciliato, o dal sito che sostituisce un dominio .gov.it scaduto; '' se l'ente non ha sito."""
    import csv
    run = json.loads((ROOT / "build" / "real" / "run.json").read_text(encoding="utf-8"))
    per = {}
    with open(ROOT / "lavoro" / "at-map" / "ipa-reconcile-2026-11-11" / "perimeter.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            per[r["cf"]] = r
    legacy = {}
    lp = ROOT / "lavoro" / "ipa" / "legacy-govit-2026-12-01.csv"
    if lp.exists():
        with open(lp, encoding="utf-8") as f:
            legacy = {r["cf"]: r for r in csv.DictReader(f)}
    out = []
    for x in run["entities"]:
        cf = x["entity_id"]
        old = legacy.get(cf)
        site = ((old or {}).get("successor") if old and old.get("status") == "replaced" else
                ("" if old else (per.get(cf) or {}).get("ipa_site", ""))) or ""
        if site and "://" not in site:
            site = "https://" + site
        rec = {"entity_id": cf, "name": x["name"], "home_url": site, "l190_url": "", "category": x["category"],
               "at_status": x["at"]["status"], "known_at": [r["url"] for r in x["at"]["resources"]
                                                            if r.get("status") and not r.get("rule")][:3]}
        out.append((rec, x))
    return out


def cmd_targets(a):
    """Enti del run completo (richiesta del 1/12 sera): gli AT «non misurati» del Monitor e quelli la cui sezione non
    è stata trovata dalla home (misurata solo da link PVL, ANAC o rimandi). Strati: `not_measured`, `no_home_link`.
    Anche gli enti senza sito entrano, con esito `no_home_url`."""
    out = []
    for rec, x in monitor_entities():
        vias = {r.get("discovered_via") for r in x["at"]["resources"] if r.get("kind") == "at_section"}
        if x["at"]["status"] == "at_not_measured":
            out.append(rec | {"stratum": "not_measured"})
        elif "home_link" not in vias:
            out.append(rec | {"stratum": "no_home_link"})
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{a.out}: {len(out)} enti ({dict(Counter(e['stratum'] for e in out))}; senza sito "
          f"{sum(1 for e in out if not e['home_url'])})")
    return 0


ALT_FOUND = ("found_from_home", "found_not_linked")


def _resolves(host: str, timeout: float = 5.0) -> bool:
    import socket
    socket.setdefaulttimeout(timeout)
    try:
        return bool(socket.getaddrinfo(host, 443))
    except OSError:
        return False


EXTRA_SOURCES = ("llm_site",)


def _extra_candidates(path) -> dict[str, list[dict]]:
    """Candidati esterni (CSV entity_id,url,source,detail), es. i siti proposti dalle LLM per gli enti senza sito in
    IndicePA (`tools/llm_countersearch/run.py export-sites`, Fabio 7/12/2026). Solo fonti note."""
    import csv
    out: dict[str, list[dict]] = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r.get("source") in EXTRA_SOURCES and r.get("url", "").startswith("https://"):
            out.setdefault(r["entity_id"], []).append({"url": r["url"], "source": r["source"],
                                                       "detail": r.get("detail", "")})
    return out


def cmd_alt_entries(a):
    """T-002 (METODO at-entry-0.1): per gli enti negativi di un run, l'imbuto riparte da home alternative ricavate da
    IndicePA e dalle sezioni note (`entry_points.candidates`). Un candidato alla volta, in ordine di fonte, fino al
    primo che trova la sezione; ogni prova resta in `alt_entries`. La sezione trovata così passa la stessa
    validazione dell'imbuto, prova del titolare compresa: l'esito dice che il sito di IndicePA era sbagliato."""
    import csv
    from visibilita_pa.products.at import entry_points as ep
    ipa_rows = list(csv.DictReader(open(a.ipa, encoding="utf-8")))
    ipa = {r["Codice_fiscale_ente"]: r for r in ipa_rows}
    mail_counts = ep.mail_domain_counts(ipa_rows)
    src_ents = _load_entities(a.source_run, None)
    shared = ep.shared_hosts(src_ents)
    c = db()
    status = dict(c.execute("SELECT entity_id, outcome FROM entity_status WHERE run = ?", (a.source_run,)).fetchall())
    done = {r[0] for r in c.execute("SELECT DISTINCT entity_id FROM alt_entries WHERE run = ?", (a.run,))}
    c.close()
    wanted = set(a.outcomes.split(","))
    extra = _extra_candidates(a.extra_candidates) if a.extra_candidates else {}
    only = set(a.only.split(",")) if a.only else set()
    if a.extra_only:
        only = (only & set(extra)) if only else set(extra)
    todo = []
    for e in src_ents:
        if (only and e["entity_id"] not in only) or (not only and status.get(e["entity_id"]) not in wanted):
            continue
        if e["entity_id"] in done and not a.redo:
            continue
        cands = [] if a.extra_only else ep.candidates(e, ipa.get(e["entity_id"]), mail_counts, shared)
        known = {ep.site_key(ep.host_of(x["url"])) for x in cands}
        for x in extra.get(e["entity_id"], []):  # prima le piste esterne (LLM), poi quelle ricavate da IndicePA
            if ep.site_key(ep.host_of(x["url"])) not in known:
                known.add(ep.site_key(ep.host_of(x["url"])))
                cands.insert(sum(1 for y in cands if y["source"] in EXTRA_SOURCES), x)
        if cands:
            todo.append((e, cands))
    if a.limit:
        todo = todo[:a.limit]
    levels = parse_levels(a.levels)
    print(f"{now_utc()} alt-entries run={a.run} source={a.source_run} entities={len(todo)} "
          f"candidates={sum(len(x[1]) for x in todo)} levels={','.join(levels)}", flush=True)
    store, pacer = Store(), Pacer()
    tl = threading.local()
    lk = threading.Lock()
    n = [0]
    c = db()
    for e, _ in todo:
        c.execute("INSERT OR IGNORE INTO entities VALUES(?,?,?,?)",
                  (a.run, e["entity_id"], "alt_entry", json.dumps(e, ensure_ascii=False)))
    c.commit()

    def record(e, cand, resolves, o):
        with lk:
            c.execute("INSERT OR REPLACE INTO alt_entries VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (a.run, e["entity_id"], a.source_run, status.get(e["entity_id"], ""), cand["url"],
                       cand["source"], cand["detail"], int(resolves), o.get("outcome", ""), o.get("level", ""),
                       o.get("at_url", ""), now_utc(), ep.METHOD_VERSION))
            c.commit()

    def work(item):
        e, cands = item
        get = _pw_factory(tl)
        best = {"outcome": "no_candidate_resolves"}
        for cand in cands:
            host = ep.host_of(cand["url"])
            if not _resolves(host):
                if host.startswith("www.") or not _resolves(f"www.{host}"):
                    record(e, cand, False, {"outcome": "dns_error"})
                    continue
                cand = dict(cand, url=f"https://www.{host}/")  # molti enti hanno solo il nome con www
            ctx = Ctx(a.run, dict(e, home_url=cand["url"], entry_source=cand["source"]), pacer, store)
            try:
                funnel(ctx, levels, get)
                o = finish_entity(ctx, levels, residential_planned=False)
            except Exception as exc:  # noqa: BLE001
                o = {"outcome": "error", "detail": f"{type(exc).__name__}: {exc}"[:200]}
            record(e, cand, True, o)
            best = o
            if o.get("outcome") in ALT_FOUND:
                break
        with lk:
            n[0] += 1
            print(f"{now_utc()} {n[0]}/{len(todo)} {e['entity_id']} {best.get('outcome')} {best.get('at_url', '')}",
                  flush=True)
        if getattr(tl, "pw", None):
            tl.pw.stop()
            tl.__dict__.pop("pw", None)

    with ThreadPoolExecutor(a.parallel) as ex:
        list(ex.map(work, todo))
    c.close()
    return 0


def cmd_sample(a):
    """Campione stratificato per categoria: enti senza sezione AT misurata (non misurati o senza sezione viva) e
    controlli con sezione AT viva nota. Home dal perimetro IPA riconciliato (o dal sito sostitutivo .gov.it)."""
    rng = random.Random(a.seed)
    todo, ctrl = defaultdict(list), defaultdict(list)
    for rec, x in monitor_entities():
        if not rec["home_url"]:
            continue
        (todo if x["at"]["status"] == "at_not_measured" else ctrl)[x["category"]].append(rec)
    out = _stratified(todo, a.n, rng, "not_found") + _stratified(ctrl, a.controls, rng, "control")
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{a.out}: {len(out)} enti ({Counter(e['stratum'] for e in out)})")
    return 0


def _stratified(groups: dict[str, list], n: int, rng: random.Random, stratum: str) -> list[dict]:
    """Quote proporzionali alla categoria, almeno 1 per le categorie con ≥ 1% del totale; seme fisso."""
    tot = sum(len(v) for v in groups.values())
    quotas = {}
    for k, v in groups.items():
        q = round(n * len(v) / tot)
        if q == 0 and len(v) / tot >= 0.01:
            q = 1
        quotas[k] = min(q, len(v))
    while sum(quotas.values()) > n:
        k = max(quotas, key=quotas.get)
        quotas[k] -= 1
    big = sorted(groups, key=lambda k: -len(groups[k]))
    i = 0
    while sum(quotas.values()) < n and i < 10 * len(big):
        k = big[i % len(big)]
        if quotas[k] < len(groups[k]):
            quotas[k] += 1
        i += 1
    out = []
    for k in sorted(groups):
        for e in rng.sample(sorted(groups[k], key=lambda r: r["entity_id"]), quotas[k]):
            out.append(e | {"stratum": stratum})
    return out


# --- export e resoconto ------------------------------------------------------------------------------

def cmd_export(a):
    """1) entità per una misura `map.py build` delle sezioni trovate (indicizzabilità, come ogni sezione), con il
    candidato dell'imbuto in `discovered`; 2) esiti per ente (JSONL) letti da tools/make_real_data.py."""
    c = db()
    ents = {e["entity_id"]: e for e in _load_entities(a.run, None)}
    rows = c.execute("SELECT entity_id, outcome, level, at_url, link_kind, levels_tried, l5_pending, updated"
                     " FROM entity_status WHERE run = ? ORDER BY entity_id", (a.run,)).fetchall()
    measure, outcomes = [], []
    for eid, outc, lv, at_url, kind, tried, pend, upd in rows:
        e = ents.get(eid, {})
        mv = c.execute("SELECT method_version, egress, ts, screenshot_sha256, dom_sha256 FROM attempts WHERE run = ?"
                       " AND entity_id = ? AND level = ? AND at_url = ? AND outcome IN ('found','found_not_linked')"
                       " ORDER BY ts LIMIT 1", (a.run, eid, lv, at_url)).fetchone() if at_url else None
        l0 = c.execute("SELECT detail FROM attempts WHERE run = ? AND entity_id = ? AND level = 'L0' ORDER BY ts DESC"
                       " LIMIT 1", (a.run, eid)).fetchone()
        l5 = c.execute("SELECT reason FROM queue WHERE run = ? AND entity_id = ? AND level = 'L5'", (a.run, eid)).fetchone()
        rec = {"entity_id": eid, "run": a.run, "outcome": outc, "level": lv, "at_url": at_url, "link_kind": kind,
               "levels_tried": [x for x in (tried or "").split(",") if x], "l5_pending": bool(pend),
               "method_version": (mv or [""])[0], "egress": (mv or ["", ""])[1], "found_on": (mv or ["", "", ""])[2],
               "evidence_sha256": (mv or ["", "", "", "", ""])[4], "updated": upd, "stratum": e.get("stratum", ""),
               "home_access": json.loads((l0 or ["{}"])[0] or "{}").get("home_access", ""),
               "l5_reason": (l5 or [""])[0] or ""}
        outcomes.append(rec)
        if at_url and outc in ("found_from_home", "found_not_linked"):
            measure.append({"entity_id": eid, "name": e.get("name", ""), "home_url": e.get("home_url", ""),
                            "l190_url": "", "discovered": [{"url": at_url, "via": "home_link" if outc ==
                                                            "found_from_home" else "known_path",
                                                            "discovery": {k: rec[k] for k in (
                                                                "level", "method_version", "link_kind", "egress",
                                                                "found_on", "outcome")} | {"run": a.run}}]})
    # lavoro/at-discovery/ è la cartella che tools/make_real_data.py legge per il Monitor; --out-dir per una revisione
    out_dir = Path(a.out_dir) if getattr(a, "out_dir", "") else WORK
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{a.run}-measure-entities.json").write_text(json.dumps(measure, ensure_ascii=False, indent=0),
                                                            encoding="utf-8")
    with open(out_dir / f"{a.run}-outcomes.jsonl", "w", encoding="utf-8") as f:
        for r in outcomes:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    print(f"{out_dir}/{a.run}-measure-entities.json: {len(measure)} sezioni da misurare; "
          f"{out_dir}/{a.run}-outcomes.jsonl: {len(outcomes)} esiti")
    return 0


def summary(run: str) -> dict:
    """Numeri del pilota per livello: risolti per primi a quel livello, falliti, tempo per ente per livello."""
    c = db()
    st = c.execute("SELECT entity_id, outcome, level FROM entity_status WHERE run = ?", (run,)).fetchall()
    strata = {eid: s for eid, s in c.execute("SELECT entity_id, stratum FROM entities WHERE run = ?", (run,))}
    att = c.execute("SELECT entity_id, level, outcome, seconds FROM attempts WHERE run = ?", (run,)).fetchall()
    out: dict = {"run": run, "method_version": METHOD, "entities": len(st), "by_stratum": {}}
    for s in sorted(set(strata.values())):
        ids = {e for e, x in strata.items() if x == s}
        rows = [r for r in st if r[0] in ids]
        out["by_stratum"][s] = {"entities": len(rows), "outcomes": dict(Counter(r[1] for r in rows)),
                                "first_found_at": dict(Counter(r[2] for r in rows if r[1] == "found_from_home")),
                                "not_linked_at": dict(Counter(r[2] for r in rows if r[1] == "found_not_linked"))}
    per_level = {}
    for lv in LEVELS:
        xs = [r for r in att if r[1] == lv and r[2] != "skipped"]
        if not xs:
            continue
        secs = sorted(r[3] or 0 for r in xs)
        per_level[lv] = {"attempts": len(xs), "outcomes": dict(Counter(r[2] for r in xs)),
                         "seconds_mean": round(sum(secs) / len(secs), 1), "seconds_median": secs[len(secs) // 2],
                         "seconds_p90": secs[int(len(secs) * 0.9)]}
    out["per_level"] = per_level
    out["l5_queue"] = dict(c.execute("SELECT COALESCE(reason, ''), COUNT(*) FROM queue WHERE run = ? AND level = 'L5'"
                                     " AND done IS NULL GROUP BY 1", (run,)).fetchall())
    ha = Counter()
    for (eid,) in c.execute("SELECT entity_id FROM entity_status WHERE run = ? AND outcome = 'home_unreachable'", (run,)):
        d = c.execute("SELECT detail FROM attempts WHERE run = ? AND entity_id = ? AND level = 'L0' ORDER BY ts DESC"
                      " LIMIT 1", (run, eid)).fetchone()
        ha[json.loads((d or ["{}"])[0] or "{}").get("home_access", "")] += 1
    out["home_unreachable_by_access"] = dict(ha)
    c.close()
    return out


def cmd_report(a):
    s = summary(a.run)
    print(json.dumps(s, ensure_ascii=False, indent=1))
    (WORK / f"{a.run}-summary.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


def main(argv=None) -> int:
    # blocchi del 2/12 e 3/12 (processo vivo, nessuna rete): SIGUSR1 scrive lo stack di tutti i thread nel log,
    # il watchdog lo manda prima di fermare il gruppo
    import signal

    def _dump(signum, frame):  # stack dei greenlet di playwright: lì dentro c'è la chiamata ferma
        import gc
        import traceback
        out = [f"{now_utc()} SIGUSR1: stack dei greenlet"]
        try:
            import greenlet
            for g in [o for o in gc.get_objects() if isinstance(o, greenlet.greenlet)]:
                if g.gr_frame is not None:
                    out.append("--- greenlet\n" + "".join(traceback.format_stack(g.gr_frame)[-12:]))
        except Exception as exc:  # noqa: BLE001
            out.append(f"dump fallito: {exc!r}")
        print("\n".join(out), file=sys.stderr, flush=True)
    signal.signal(signal.SIGUSR1, _dump)
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--out", required=True)
    s.add_argument("--n", type=int, default=150)
    s.add_argument("--controls", type=int, default=30)
    s.add_argument("--seed", type=int, default=20261201)
    s.set_defaults(f=cmd_sample)
    s = sub.add_parser("targets", help="enti del run completo: AT non misurati e sezioni non trovate dalla home")
    s.add_argument("--out", required=True)
    s.set_defaults(f=cmd_targets)
    s = sub.add_parser("run")
    s.add_argument("--run", required=True)
    s.add_argument("--entities")
    s.add_argument("--levels", default="L0-L4")
    s.add_argument("--parallel", type=int, default=6)
    s.add_argument("--limit", type=int, default=0)
    s.add_argument("--redo", action="store_true")
    s.add_argument("--redo-outcomes", default="", help="rifà gli enti con questi esiti (es. home_unreachable,captcha_challenge)")
    s.add_argument("--replay", action="store_true", help="rigioca prima la ricetta registrata dell'ente")
    s.add_argument("--only", default="", help="rifà solo questi enti (codici fiscali separati da virgola)")
    s.set_defaults(f=cmd_run)
    s = sub.add_parser("alt-entries", help="T-002: l'imbuto riparte da home alternative per gli enti negativi")
    s.add_argument("--run", required=True)
    s.add_argument("--source-run", required=True)
    s.add_argument("--outcomes", default="not_found_from_home,home_unreachable,no_home_url")
    s.add_argument("--ipa", default=str(ROOT / "lavoro" / "ipa" / "enti-2026-11-11.csv"))
    s.add_argument("--levels", default="L0-L4")
    s.add_argument("--parallel", type=int, default=4)
    s.add_argument("--limit", type=int, default=0)
    s.add_argument("--only", default="")
    s.add_argument("--redo", action="store_true")
    s.add_argument("--extra-candidates", default="",
                   help="CSV entity_id,url,source,detail di piste esterne (es. siti proposti dalle LLM, fonte llm_site)")
    s.add_argument("--extra-only", action="store_true", help="solo gli enti e i candidati del CSV esterno")
    s.set_defaults(f=cmd_alt_entries)
    s = sub.add_parser("residential")
    s.add_argument("--run", required=True, help="run, più run separati da virgola, oppure «all»")
    s.add_argument("--parallel", type=int, default=1, help="ignorato dalla ops-pace-0.4: uno slot, un filo (D8 g1)")
    s.add_argument("--limit", type=int, default=0)
    s.add_argument("--smoke", action="store_true", help="2 enti fuori finestra, solo per provare il tunnel")
    s.set_defaults(f=cmd_residential)
    s = sub.add_parser("replay")
    s.add_argument("--run", required=True)
    s.add_argument("--entities")
    s.add_argument("--levels", default="L0-L4")
    s.add_argument("--parallel", type=int, default=6)
    s.add_argument("--limit", type=int, default=0)
    s.set_defaults(f=cmd_replay)
    for name, f in (("export", cmd_export), ("report", cmd_report), ("recompute", cmd_recompute)):
        s = sub.add_parser(name)
        s.add_argument("--run", required=True)
        if name == "export":
            s.add_argument("--out-dir", default="", help="cartella di uscita (predefinita lavoro/at-discovery, letta dal"
                                                         " Monitor)")
        s.set_defaults(f=f)
    a = ap.parse_args(argv)
    return a.f(a) or 0


if __name__ == "__main__":
    sys.exit(main())
