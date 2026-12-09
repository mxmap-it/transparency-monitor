"""Da dove vengono gli enti del Monitor: imbuto grafico e testo della pagina Enti (Fabio, 9/12/2026).

IndicePA → registro ANAC delle stazioni appaltanti → imbuto di riduzione di indicepa-expand per chi non è in
IndicePA → soggetti che sottostanno alla normativa sulla trasparenza (art. 2-bis d.lgs. 33/2013) e soggetti che non
vi sottostanno o i cui obblighi sono di un altro ente. Numeri da `run["perimeter_funnel"]` (make_real_data).
Stessa grafica dei diagrammi delle violazioni (SVG autonomo, fondo chiaro, riusabile nelle slide).
"""
from __future__ import annotations

from html import escape

from visibilita_pa.dashboards.violation_diagrams import ACCENT, FONT, INK, KO, LINE, MUTED, OK, _text

GREY = "#8a99a8"
REASON_LABEL = {
    "office_of_ipa_entity": "articolazioni di un ente IndicePA (obblighi dell'ente)",
    "office_of_autonomous_entity": "articolazioni di un ente autonomo (obblighi dell'ente)",
    "already_in_ipa": "già in IndicePA con un altro codice",
    "merged_into_ipa_entity": "soppresse o accorpate: il successore è in IndicePA",
    "ceased": "cessate",
    "listed_company": "società quotate (escluse dall'art. 2-bis c.2 lett. b)",
    "minority_stake": "partecipazione pubblica di minoranza (al più art. 2-bis c.3)",
    "private_law_body": "enti di diritto privato non societari senza i requisiti",
    "no_public_control_evidence": "diritto privato, nessuna prova di controllo pubblico",
    "undetermined_category": "natura giuridica non determinabile",
    "public_control_mef": "società in controllo pubblico (art. 2-bis c.2 lett. b)",
    "public_administration_category": "amministrazioni pubbliche (art. 2-bis c.1)",
    "public_economic_entity_category": "enti pubblici economici (art. 2-bis c.2 lett. a)",
}
# tipologie IndicePA → regime proposto dell'art. 2-bis (proposta, da validare: R2.5)
IPA_TYPE_REGIME = {
    "Pubbliche Amministrazioni": "art. 2-bis c.1: obblighi pieni",
    "Enti Nazionali di Previdenza ed Assistenza Sociale in Conto Economico Consolidato": "art. 2-bis c.1: obblighi pieni",
    "Societa' in Conto Economico Consolidato": "art. 2-bis c.2: in quanto compatibili",
    "Gestori di Pubblici Servizi": "art. 2-bis c.2 o c.3: da verificare caso per caso",
    "Stazioni Appaltanti": "art. 2-bis c.2 o c.3: da verificare caso per caso",
}
GONE = ("office_of_ipa_entity", "office_of_autonomous_entity", "already_in_ipa", "merged_into_ipa_entity", "ceased")


def _n(x) -> str:
    return f"{int(x or 0):,}".replace(",", ".")


def svg(f: dict) -> str:
    """Imbuto orizzontale: ogni riga una barra proporzionale (scala comune), rientrata per livello."""
    ipa, anac, exp, mon = f["ipa"], f["anac"], f["expand"], f["monitor"]
    nib = exp["not_included_by_reason"]
    gone = sum(nib.get(k, 0) for k in GONE)
    to_classify = (exp["organisations"] or 0) - gone
    excluded = to_classify - (exp["included"] or 0)
    rows = [  # (rientro, etichetta, valore, colore, nota)
        (0, "IndicePA: enti", ipa["entities"], ACCENT, f"dump del {ipa['date']}"),
        (1, "… nel perimetro", ipa["in_perimeter"], ACCENT, "anche in liquidazione o senza sito"),
        (0, "Registro ANAC: CF delle stazioni appaltanti", anac["cfs"], ACCENT, "L. 190/2012 art. 1 c.32, 2015-2023"),
        (1, "… non in IndicePA", anac["not_in_ipa"], GREY, "gli altri sono già enti IndicePA"),
        (2, "organizzazioni esaminate da indicepa-expand", exp["organisations"], GREY, "fonti a date diverse"),
        (3, "− articolazioni, accorpate, cessate, già in IPA", gone, GREY, "obblighi di un altro ente o soggetto estinto"),
        (3, "= da classificare", to_classify, GREY, "natura giuridica e controllo pubblico"),
        (4, "non sottostanno (o non determinabili)", excluded, KO, "quotate, privati senza controllo, ignote"),
        (4, "sottostanno: incluse", exp["included"], OK, "art. 2-bis c.1, c.2 lett. a e b"),
        (0, "Enti nel Monitor", mon["entities"], OK,
         f"{_n(mon['ipa'])} IndicePA + {_n(mon['expand'])} incluse + {_n(mon['autonomous'])} enti autonomi"),
    ]
    W, top, rh, x0, bar_max = 760, 14, 40, 20, 360
    mx = max(r[2] or 0 for r in rows) or 1
    parts = []
    for i, (lvl, label, val, col, note) in enumerate(rows):
        y = top + i * rh
        x = x0 + lvl * 18
        w = max(3, (val or 0) / mx * bar_max)
        parts.append(_text(x, y + 13, [label], 13, INK, "600", "start"))
        parts.append(f'<rect x="{x}" y="{y + 19}" width="{w:.0f}" height="12" rx="3" fill="{col}"/>')
        parts.append(_text(x + w + 8, y + 30, [_n(val)], 13, INK, "700", "start"))
        parts.append(_text(W - 20, y + 30, [note], 11, MUTED, "400", "end"))
    h = top + len(rows) * rh + 6
    parts.insert(0, f'<line x1="{x0}" y1="{top + 9 * rh - 4}" x2="{W - 20}" y2="{top + 9 * rh - 4}" stroke="{LINE}"/>')
    desc = "; ".join(f"{label}: {_n(val)}" for _, label, val, _, _ in rows)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="100%" role="img" '
            f'aria-labelledby="perim-t perim-d" font-family="{FONT}" style="max-width:{W}px;background:#fff">'
            f'<title id="perim-t">Da dove vengono gli enti del Monitor</title><desc id="perim-d">{escape(desc)}</desc>'
            f'<rect width="{W}" height="{h}" fill="#fff"/>{"".join(parts)}</svg>')


def html(f: dict, e=escape) -> str:
    ipa, anac, exp, mon = f["ipa"], f["anac"], f["expand"], f["monitor"]
    nib, ibr = exp["not_included_by_reason"], exp["included_by_reason"]
    li = lambda d, keys: "".join(f"<li>{e(REASON_LABEL.get(k, k))}: <b>{_n(d.get(k))}</b></li>"  # noqa: E731
                                 for k in keys if d.get(k))
    types = "".join(f"<tr><td>{e(t)}</td><td class=num>{_n(n)}</td><td>{e(IPA_TYPE_REGIME.get(t, 'da verificare'))}</td></tr>"
                    for t, n in ipa["by_type"].items())
    other_auto = mon["autonomous"] - mon.get("autonomous_from_expand", 0)
    return f"""<h2 id="perimetro">Da dove vengono gli enti</h2>
<p>Il Monitor non sceglie gli enti a mano: parte da due elenchi pubblici e li riduce con regole scritte e ripetibili
a chi è tenuto alla normativa sulla trasparenza (art. 2-bis d.lgs. 33/2013). Ogni esclusione ha il suo motivo.</p>
<figure class="tm-diagram">{svg(f)}<figcaption class="small muted"><a href="../diagrammi/perimetro.svg" download>Scarica
l'imbuto (SVG, per slide e documenti)</a></figcaption></figure>
<ol class="tm-steps">
<li><b>IndicePA.</b> L'indice delle pubbliche amministrazioni (dump del {e(ipa['date'])}): {_n(ipa['entities'])} enti.
Nel perimetro ne entrano {_n(ipa['in_perimeter'])}, compresi {_n(ipa['in_liquidation'])} in liquidazione (gli obblighi
restano) e {_n(ipa['without_site'])} senza sito in IndicePA (il sito si cerca: un sito assente non è una violazione).</li>
<li><b>Tutte le stazioni appaltanti ANAC.</b> Dal registro ANAC delle comunicazioni dell'art. 1 c.32 L. 190/2012
(2015-2023) si prendono tutti i codici fiscali: {_n(anac['cfs'])}. {_n(anac['in_ipa'])} sono già enti di IndicePA;
{_n(anac['not_in_ipa'])} non lo sono, e sono i candidati a mancare dall'indice (indicepa-expand ne esamina
{_n(exp['organisations'])}: le fonti hanno date diverse e il conteggio differisce di poche unità).</li>
<li><b>Imbuto di riduzione</b> (<a href="../../indicepa-expand/index.html">indicepa-expand</a>, run
<code>{e(exp['run_id'])}</code>, metodo {e(exp['method'])}). Delle {_n(exp['organisations'])} organizzazioni fuori
IndicePA escono prima quelle i cui obblighi sono di un altro ente o che non esistono più:<ul>{li(nib, GONE)}</ul>
Le altre si classificano per natura giuridica e controllo pubblico.</li>
</ol>
<div class="row"><div class="col-md-6"><div class="tm-yes"><h3 class="h5">Sottostanno alla normativa</h3>
<ul><li>enti IndicePA nel perimetro: <b>{_n(mon['ipa'])}</b> (regime per tipologia nella tabella sotto)</li>
{li(ibr, ("public_administration_category", "public_economic_entity_category", "public_control_mef"))}
<li>enti autonomi non in IndicePA (uffici con autonomia per legge, istituti e aziende speciali):
<b>{_n(other_auto)}</b> in più rispetto a indicepa-expand</li></ul>
<p class="small mb-0">Nel Monitor: {_n(mon['entities'])} enti = {_n(mon['ipa'])} IndicePA + {_n(mon['expand'])} incluse
da indicepa-expand + {_n(mon['autonomous'])} enti autonomi ({_n(mon.get('autonomous_from_expand', 0))} dei quali
incluse da indicepa-expand).</p></div></div>
<div class="col-md-6"><div class="tm-no"><h3 class="h5">Non sottostanno, o non si può dire</h3>
<ul>{li(nib, ("listed_company", "minority_stake", "private_law_body", "no_public_control_evidence",
             "undetermined_category"))}</ul>
<p class="small mb-0">Restano fuori dalle misure ma sono pubblicate con il motivo nell'elenco di indicepa-expand: con
una prova nuova (per esempio del controllo pubblico) possono entrare in un giro successivo.</p></div></div></div>
<h3 class="h5 mt-3">Tipologie IndicePA nel perimetro e regime proposto</h3>
<table><tr><th>tipologia IndicePA</th><th class=num>enti</th><th>regime dell'art. 2-bis (proposto)</th></tr>{types}</table>
<p class="small muted">Il regime per tipologia è una proposta da validare (R2.5): per gestori di pubblici servizi e
stazioni appaltanti gli obblighi dipendono dal controllo pubblico e dall'attività di pubblico interesse e vanno
verificati ente per ente. Il Monitor li misura tutti allo stesso modo.</p>"""
