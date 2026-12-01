"""Individuazione della sezione «Amministrazione trasparente» e della ricerca interna (metodo 1.2.0).

Correzioni rispetto alla 1.1.0-beta (DIAGNOSI-BETA.md):
- il link può avere il testo solo in `alt`/`title` di un'immagine, in `title` o `aria-label` (banner e icone);
- la home può essere un rimando (meta refresh, `location.href=` in JavaScript, frameset): si segue;
- `<base href>` cambia la base dei link relativi;
- la ricerca interna può essere nascosta dietro un pulsante (Bootstrap Italia, modali) o essere una pagina a sé.
Funzioni pure, senza rete: si provano sulle fixture in `tests/fixture/`.
"""
from __future__ import annotations

import re
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

RX_TESTO_AT = re.compile(r"(amministrazione|societ[aà]|ente|azienda|agenzia|camera|ordine|istituto|consorzio|fondazione|"
                         r"universit[aà]|comune|provincia|regione|unione)?\s*trasparent[ei]|\btrasparenza\b", re.I)
RX_TESTO_AT_FORTE = re.compile(r"(amministrazione|societ[aà]|ente|azienda|agenzia|camera|ordine|istituto|consorzio|"
                               r"fondazione|universit[aà]|comune|provincia|regione|unione)\s+trasparent[ei]", re.I)
RX_HREF_AT = re.compile(r"(amministrazion[ei]|societa|ente|azienda)[-_ %20]*trasparent[ei]|trasparenza|/trasparente|"
                        r"portaletrasparenza|trasparenza-valutazione-merito|trasparenza-pa\.net|/L190/|/at/?$", re.I)
RX_ESCLUSI = re.compile(r"^(mailto|tel|javascript|data):|\.(jpe?g|png|gif|svg|css|js)(\?|$)", re.I)


class _Analizzatore(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.link: list[dict] = []
        self.base = ""
        self.frame: list[str] = []
        self.refresh = ""
        self._a: dict | None = None

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "base" and a.get("href") and not self.base:
            self.base = a["href"].strip()
        elif tag in ("frame", "iframe") and a.get("src"):
            self.frame.append(a["src"].strip())
        elif tag == "meta" and a.get("http-equiv", "").lower() == "refresh":
            m = re.search(r"url\s*=\s*['\"]?([^'\";]+)", a.get("content", ""), re.I)
            if m:
                self.refresh = m.group(1).strip()
        elif tag in ("a", "area"):
            if self._a is not None and tag == "a":
                self._chiudi()
            self._a = {"href": a.get("href", "").strip(), "testo": [],
                       "attr": " ".join(a.get(k, "") for k in ("title", "aria-label", "alt")),
                       "attr_img_src": ""}
            if tag == "area":
                self._a["testo"].append(a.get("alt", ""))
                self._chiudi()
        elif tag in ("img", "svg", "span", "i") and self._a is not None:
            self._a["attr"] += " " + " ".join(a.get(k, "") for k in ("alt", "title", "aria-label"))
            if tag == "img" and a.get("src"):
                # ancora con sola immagine: il nome del file è spesso l'unico indizio; si tiene SEPARATO
                # dagli attributi accessibili (alt/title/aria), perché se decide solo lui il link non è
                # accessibile (difformità da notificare, decisione di Fabio 6/11 sera)
                self._a["attr_img_src"] += " " + re.sub(r"[-_]", " ", a["src"].rsplit("/", 1)[-1].rsplit(".", 1)[0])

    def handle_data(self, d):
        if self._a is not None:
            self._a["testo"].append(d)

    def handle_endtag(self, tag):
        if tag == "a" and self._a is not None:
            self._chiudi()

    def _chiudi(self):
        a = self._a
        self._a = None
        if a is None:
            return
        self.link.append({"href": a["href"], "testo": re.sub(r"\s+", " ", " ".join(a["testo"])).strip(),
                          "attr": re.sub(r"\s+", " ", a["attr"]).strip(),
                          "attr_img_src": re.sub(r"\s+", " ", a.get("attr_img_src", "")).strip()})


def analizza(html: str) -> _Analizzatore:
    p = _Analizzatore()
    try:
        p.feed(html or "")
        p.close()
    except Exception:  # noqa: BLE001  (HTML malformato: si tiene ciò che è stato letto)
        pass
    if p._a is not None:
        p._chiudi()
    return p


RX_JS_REDIRECT = re.compile(r"(?:window\.|document\.|top\.)?location(?:\.href)?\s*=\s*['\"]([^'\"]+)['\"]|"
                            r"location\.(?:replace|assign)\(\s*['\"]([^'\"]+)['\"]", re.I)


def rimando(html: str, base: str) -> str:
    """URL a cui una home «vuota» rimanda (meta refresh, JS, frameset). Solo pagine piccole: in una home vera
    un `location.href=` è quasi sempre un gestore di eventi, non un rimando."""
    if not html:
        return ""
    p = analizza(html)
    if p.refresh:
        return urljoin(base, p.refresh)
    piccola = len(re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S | re.I)) < 4000
    if piccola:
        m = RX_JS_REDIRECT.search(html)
        if m:
            return urljoin(base, m.group(1) or m.group(2))
        if p.frame and len(p.link) < 3:
            return urljoin(base, max(p.frame, key=len))
    return ""


IMG_ONLY = "nome del file immagine (link non accessibile)"


def link_score(text: str, attr: str, img_src: str = "", href: str = "") -> tuple[int, str] | None:
    """Punteggio e motivo di un link candidato alla sezione AT (testo, alt/title/aria-label, nome del file
    immagine, indirizzo); None se il link non è un candidato. Funzione pura, usata anche dall'imbuto di scoperta
    (products/at/discovery.py) sui link estratti dal DOM renderizzato."""
    t, at, h = unescape(text or ""), unescape(attr or ""), href or ""
    if RX_TESTO_AT_FORTE.search(t):
        return 100, "testo del link"
    if RX_TESTO_AT_FORTE.search(at):
        return 90, "alt/title/aria-label del link"
    if RX_HREF_AT.search(h) and re.search(r"trasparen", h, re.I):
        return 80, "indirizzo del link"
    if re.fullmatch(r"\s*trasparenza\s*", t, re.I) or re.fullmatch(r"\s*trasparenza\s*", at, re.I):
        return 70, "testo «Trasparenza»"
    if RX_TESTO_AT.search(t + " " + at) and not re.search(r"privacy|cookie|accessibilit", t + at, re.I):
        return 50, "testo che contiene «trasparen»"
    if RX_TESTO_AT_FORTE.search(unescape(img_src or "")) or re.fullmatch(r"\s*trasparenza\s*", img_src or "", re.I):
        # decide solo il nome file dell'immagine: link trovato MA non accessibile (difformità)
        return 60, IMG_ONLY
    return None


def link_at(html: str, base: str) -> dict:
    """Miglior candidato per il link alla sezione AT, con il motivo. {} se nessuno."""
    p = analizza(html)
    b = urljoin(base, p.base) if p.base else base
    cand = []
    for i, l in enumerate(p.link):
        h = l["href"]
        if not h or h.startswith("#") or RX_ESCLUSI.search(h):
            continue
        t = unescape(l["testo"])
        at = unescape(l["attr"])
        sc = link_score(l["testo"], l["attr"], l.get("attr_img_src", ""), h)
        if sc is None:
            continue
        punti, motivo = sc
        u = urljoin(b, h)
        if not u.startswith("http"):
            continue
        cand.append((-punti, i, {"url": u, "motivo": motivo, "testo": (t or at)[:120],
                                 "etichetta": t[:120], "accessibile": motivo != IMG_ONLY}))
    return sorted(cand)[0][2] if cand else {}


# --- ricerca interna: si valuta sul DOM renderizzato dal browser (JS in pagina) -------------------

JS_RICERCA = r"""
() => {
  const rx = /cerca|search|ricerc|query|keyword|parol[ae] chiave|^q$|^s$|^k$/i;
  const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
                     return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const desc = e => [e.name, e.id, e.placeholder, e.getAttribute('aria-label'), e.title, e.className].join(' ');
  const campi = [...document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=password])')]
      .filter(e => e.type === 'search' || rx.test(desc(e)) || (e.form && /search|cerca|ricerc/i.test(e.form.action || '')));
  const moduli = [...document.querySelectorAll('form')].filter(f => /search|cerca|ricerc/i.test((f.action||'') + ' ' + f.id + ' ' + f.className + ' ' + (f.getAttribute('role')||'')));
  const pulsanti = [...document.querySelectorAll('button, a, [role=button]')].filter(e =>
      /^\s*(cerca|ricerca|search)\b/i.test((e.innerText||'').trim()) ||
      /^\s*(cerca|ricerca|search|apri la ricerca|open search)/i.test(e.getAttribute('aria-label')||'') ||
      /^\s*(cerca|ricerca|search)/i.test(e.title||'') || /(^|\s|-)search(-|\s|$)|cerca/i.test(e.getAttribute('data-bs-target')||e.getAttribute('data-target')||''));
  const pagine = [...document.querySelectorAll('a[href]')].filter(a => /\/(search|cerca|ricerca)([/?#.]|$)|[?&](s|q|search|cerca)=/i.test(a.getAttribute('href')));
  return {campi_visibili: campi.filter(vis).length, campi_nascosti: campi.filter(e => !vis(e)).length,
          moduli: moduli.length, pulsanti: pulsanti.length, pagine_ricerca: pagine.slice(0,3).map(a => a.href),
          esempio: campi.slice(0,2).map(e => desc(e).slice(0,120))};
}
"""


def classifica_presenza_ricerca(r: dict) -> str:
    """Esito della sola presenza (non della funzionalità): campo visibile / dietro un pulsante / pagina di ricerca / assente."""
    if not r:
        return "non verificata"
    if r.get("campi_visibili"):
        return "campo visibile"
    if r.get("campi_nascosti") or r.get("moduli") or r.get("pulsanti"):
        return "campo dietro un pulsante o un menu"
    if r.get("pagine_ricerca"):
        return "pagina di ricerca collegata"
    return "assente"


def norm_url(u: str) -> str:
    """Forma canonica per il confronto delle vie: senza schema, senza www, senza / finale né file indice."""
    p = urlsplit((u or "").strip())
    path = re.sub(r"/(index|default|home)\.(php|html?|aspx?|jsp)$", "", p.path.rstrip("/"), flags=re.I).rstrip("/").lower()
    return p.netloc.lower().removeprefix("www.").split(":")[0] + path + (("?" + p.query) if p.query else "")


def confronta_vie(anac_finale: str, home_finale: str, titolo_anac: str = "", titolo_home: str = "",
                  impronta_anac: str = "", impronta_home: str = "") -> str:
    """Le due vie (URL ANAC e navigazione dalla home) portano alla stessa sezione? Si confrontano gli URL FINALI
    (dopo i redirect), poi l'impronta del contenuto. 'coincidono' / 'stessa sezione (indirizzi diversi)' /
    'una contiene l'altra' / 'diverse' / 'non confrontabili'."""
    if not anac_finale or not home_finale:
        return "non confrontabili"
    a, h = norm_url(anac_finale), norm_url(home_finale)
    if a == h:
        return "coincidono"
    if impronta_anac and impronta_anac == impronta_home:
        return "stessa sezione (indirizzi diversi)"
    if titolo_anac and titolo_anac.strip().lower() == titolo_home.strip().lower() and len(titolo_anac.strip()) > 8:
        return "stessa sezione (indirizzi diversi)"
    if a.split("/")[0] == h.split("/")[0] and (a.startswith(h) or h.startswith(a)):
        return "una contiene l'altra"
    return "diverse"
