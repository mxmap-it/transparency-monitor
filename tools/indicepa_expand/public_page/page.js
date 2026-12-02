/* indicepa-expand, pagina pubblica: esplorazione (ricerca, filtri a faccette, grafici, elenco, scheda dell'ente).
   Inserito inline da build_public_page.py. Nessuna libreria, nessuna rete oltre a data/*.json dello stesso sito.
   I dati entrano nel DOM solo come testo (textContent), mai come HTML. */
(function () {
'use strict';
const $ = (s, el) => (el || document).querySelector(s);
const $$ = (s, el) => Array.from((el || document).querySelectorAll(s));
const NF = new Intl.NumberFormat('it-IT');
const fmt = n => NF.format(n);
const OUTCOMES = ['included', 'office', 'excluded'];           // un solo ordine ovunque: barre, legende, tabelle
const OUT_VAR = {included: '--s-included', excluded: '--s-excluded', office: '--s-office'};
const CONF_ORDER = {confirmed: 0, measured: 1, candidate: 2, unknown: 3};
const OUT_ORDER = {included: 0, office: 1, excluded: 2};
const SITE = [['verified', 'verificato'], ['candidate', 'candidato'], ['none', 'nessuno']];
const AT = [['at_map', 'da link PVL'], ['beta_probe', 'candidata'], ['none', 'nessuna']];
const AUTONOMY = [['office', 'articolazione (non è un ente a sé)'], ['autonomous', 'ente autonomo collegato a un ente'],
  ['none', 'nessuna: organizzazione a sé']];
const LIQ = [['yes', 'sì'], ['no', 'no']];
// «changed» ha più valori per riga: «out»/«in» (esito cambiato) sono anche «yes» (motivo cambiato)
const CHANGED = [['out', 'uscite dalle incluse'], ['in', 'entrate tra le incluse'], ['yes', 'motivo cambiato'],
  ['no', 'invariate'], ['new', 'nuove']];
// abbreviazioni, sul testo normalizzato: valgono sia nelle righe (si aggiunge l'espansione) sia nella ricerca (la
// parola abbreviata diventa «una qualsiasi delle espansioni», confrontata a inizio parola)
const ABBR = [[/\bi c(?: s)?\b|\bics?\b/, ['istituto comprensivo']], [/\bi i s(?: s)?\b|\biiss?\b|\bi s i s(?: s)?\b|\bisiss?\b/, ['istituto istruzione superiore']],
  [/\bvv f+\b|\bvvf+\b|\bv v f\b/, ['vigili del fuoco']], [/\bc c i a a\b|\bcciaa\b/, ['camera di commercio']],
  [/\busr\b|\bu s r\b/, ['ufficio scolastico regionale']], [/\busp\b|\bu s p\b/, ['ufficio scolastico provinciale']],
  [/\bc s a\b|\bcsa\b/, ['centro servizi amministrativi']], [/\bp s\b/, ['pubblica sicurezza', 'polizia di stato']],
  [/\bd d\b|\bdd\b|\bc d\b|\bcd\b/, ['direzione didattica', 'circolo didattico']], [/\bsms\b|\bs m s\b/, ['scuola media statale']],
  [/\bitis\b|\bi t i s\b/, ['istituto tecnico industriale']], [/\bipsia\b|\bipssar\b|\bipsseoa\b|\bipsss?\b/, ['istituto professionale']],
  [/\bist\b/, ['istituto']], [/\bcompr\b|\bcomp\b/, ['comprensivo']], [/\bmin\b/, ['ministero']],
  [/\bcomm\b/, ['commercio', 'commerciale']], [/\bprov\b|\bprov le\b/, ['provinciale', 'provincia']], [/\baut\b/, ['autonomo']],
  [/\bpolstrada\b/, ['polizia stradale']], [/\bcc\b/, ['carabinieri']]];
const orgs = n => fmt(n) + (n === 1 ? ' organizzazione' : ' organizzazioni');

let P = null, R = [], DIM = {}, details = null, detailsP = null, links = null, linksP = null, CODES = new Set();
const S = {q: '', f: {}, sort: '', page: 1, size: 50, entity: null};
let counts = {}, result = [], openNodes = new Set(['__branches']), panelOpen = false, facetFilter = {};
let tips = [], renderQueued = false, hashTimer = null, liveTimer = null, chartsTimer = null, qTimer = null;
const facetLimit = {};

function norm(s) {
  return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
}
function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  if (attrs) for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v;
    else if (k === 'style') e.setAttribute('style', v); else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) e.append(k.nodeType ? k : document.createTextNode(String(k)));
  return e;
}
function safeUrl(u) {
  try { const x = new URL(u, location.href); return (x.protocol === 'http:' || x.protocol === 'https:') ? x.href : ''; }
  catch (e) { return ''; }
}
function host(u) { try { return new URL(u).host.replace(/^www\./, ''); } catch (e) { return u; } }
function ext(u, label) {
  const h = safeUrl(u);
  return h ? el('a', {href: h, rel: 'nofollow noopener noreferrer', target: '_blank'}, label || host(u) + ' ↗') : null;
}
function lbl(dim, i) { const d = P.dims[dim][i]; return d == null ? '' : (typeof d === 'string' ? d : (d.label || d.name || d.code || '')); }
function code(dim, i) { const d = P.dims[dim][i]; return d == null ? '' : (typeof d === 'string' ? d : d.code || d.id || d.cf); }

/* --- dimensioni dei filtri -------------------------------------------------------------------------- */
function defDims() {
  const dm = P.dims;
  const idx = (arr, key) => { const m = new Map(); arr.forEach((x, i) => m.set(key(x, i), i)); return m; };
  DIM = {
    outcome: {label: 'Esito', val: r => r.outcome, codeOf: v => v, fromCode: c => OUTCOMES.includes(c) ? c : undefined,
      name: v => dm.outcome.find(o => o.code === v).short},
    reason: {label: 'Motivo', val: r => r.reason, codeOf: v => dm.reason[v].code,
      fromCode: (m => c => m.get(c))(idx(dm.reason, x => x.code)), name: v => dm.reason[v].label},
    region: {label: 'Regione', val: r => r.region, codeOf: v => v < 0 ? 'nd' : dm.region[v].code,
      fromCode: (m => c => c === 'nd' ? -1 : m.get(c))(idx(dm.region, x => x.code)),
      name: v => v < 0 ? 'senza regione' : dm.region[v].label},
    province: {label: 'Provincia', val: r => r.prov, codeOf: v => v < 0 ? 'nd' : dm.province[v].code,
      fromCode: (m => c => c === 'nd' ? -1 : m.get(c))(idx(dm.province, x => x.code)),
      name: v => v < 0 ? 'provincia non indicata' : dm.province[v].label},
    municipality: {label: 'Comune', val: r => r.mun, codeOf: v => norm(dm.municipality[v]).replace(/ /g, '-'),
      fromCode: (m => c => m.get(c))(idx(dm.municipality, x => norm(x).replace(/ /g, '-'))), name: v => dm.municipality[v]},
    category: {label: 'Categoria', val: r => r.cat, codeOf: v => dm.category[v].code,
      fromCode: (m => c => m.get(c))(idx(dm.category, x => x.code)), name: v => dm.category[v].label},
    confidence: {label: 'Livello', val: r => r.conf, codeOf: v => dm.confidence[v].code,
      fromCode: (m => c => m.get(c))(idx(dm.confidence, x => x.code)), name: v => dm.confidence[v].label},
    site: {label: 'Sito', val: r => r.site, codeOf: v => v, fromCode: c => SITE.some(x => x[0] === c) ? c : undefined,
      name: v => SITE.find(x => x[0] === v)[1]},
    at: {label: 'Sezione AT', val: r => r.atk, codeOf: v => v, fromCode: c => AT.some(x => x[0] === c) ? c : undefined,
      name: v => AT.find(x => x[0] === v)[1]},
    autonomy: {label: 'Autonomia', val: r => r.autonomy, codeOf: v => v,
      fromCode: c => AUTONOMY.some(x => x[0] === c) ? c : undefined, name: v => AUTONOMY.find(x => x[0] === v)[1]},
    liquidation: {label: 'In liquidazione', val: r => r.liqk, codeOf: v => v,
      fromCode: c => LIQ.some(x => x[0] === c) ? c : undefined, name: v => LIQ.find(x => x[0] === v)[1]},
    branch: {label: 'Ramo', val: r => r.branch, codeOf: v => v,
      fromCode: c => dm.branch.some(b => b.code === c) ? c : undefined, name: v => dm.branch.find(b => b.code === v).label},
    parent: {label: 'Ente di riferimento', val: r => r.anc, multi: true, codeOf: v => dm.parent[v].cf,
      fromCode: (m => c => m.get(c))(idx(dm.parent, x => x.cf)), name: v => dm.parent[v].name || dm.parent[v].cf},
    relation: {label: 'Legame con l\'ente di riferimento', val: r => r.rel, codeOf: v => dm.relation[v].code,
      fromCode: (m => c => m.get(c))(idx(dm.relation, x => x.code)), name: v => dm.relation[v].label},
    rule: {label: 'Regola', val: r => r.rule, codeOf: v => dm.rule[v].id,
      fromCode: (m => c => m.get(c))(idx(dm.rule, x => x.id)), name: v => dm.rule[v].label},
    flag: {label: 'Segnalazione', val: r => r.flags, multi: true, codeOf: v => dm.flag[v].code,
      fromCode: (m => c => m.get(c))(idx(dm.flag, x => x.code)), name: v => dm.flag[v].label},
    changed: {label: 'Rispetto al run 0.4', val: r => r.chg, multi: true, codeOf: v => v,
      fromCode: c => CHANGED.some(x => x[0] === c) ? c : undefined, name: v => CHANGED.find(x => x[0] === v)[1]},
  };
}
const DIM_ORDER = ['outcome', 'reason', 'region', 'province', 'municipality', 'category', 'branch', 'parent', 'relation',
  'confidence', 'site', 'at', 'autonomy', 'liquidation', 'flag', 'rule', 'changed'];

/* --- dati ------------------------------------------------------------------------------------------- */
function expand(t) {           // testo normalizzato + espansioni delle abbreviazioni che contiene
  const extra = [];
  for (const [re, alts] of ABBR) if (re.test(t)) extra.push(...alts);
  return ' ' + t + ' ' + extra.join(' ') + ' ';
}
function searchText(r) {
  const dm = P.dims, pn = r.parent >= 0 ? dm.parent[r.parent] : null;
  return expand(norm([r.name, r.alias, r.cf, r.mun >= 0 ? dm.municipality[r.mun] : '', r.prov >= 0 ? dm.province[r.prov].label : '',
    r.region >= 0 ? dm.region[r.region].label : '', dm.category[r.cat] ? dm.category[r.cat].label : '',
    pn ? pn.name : '', pn ? pn.cf : '', r.ausa || '', r.web ? host(r.web) : ''].join(' ')));
}
function decode() {
  const c = {}; P.columns.forEach((k, i) => c[k] = i);
  const dm = P.dims, par = dm.parent;
  CODES = new Set(par.map(p => (p.ipa || '').toLowerCase()).filter(Boolean));
  R = P.rows.map((x, i) => {
    const g = k => x[c[k]];
    const reason = g('reason');
    const r = {i, cf: g('cf'), name: g('name'), alias: g('alias'), reason, outcome: dm.reason[reason].outcome,
      other: g('other'), rule: g('rule'), conf: g('conf'), cat: g('cat'), region: g('region'), prov: g('prov'),
      mun: g('mun'), legal: g('legal'), liq: g('liq'), share: g('share'), mefctl: g('mefctl'), ctrl: g('ctrl'),
      hasweb: g('hasweb'), web: '', webconf: g('webconf'), webchk: g('webchk'), at: '', atsrc: g('atsrc'), atconf: g('atconf'),
      ausa: '', parent: g('parent'), rel: g('rel'), match: g('match'), auto: g('auto'),
      autobasis: g('autobasis'), ipabasis: g('ipabasis'), flags: g('flags'), prev: g('prev')};
    const wc = r.webconf >= 0 ? dm.website_confidence[r.webconf] : '';
    r.site = (wc === 'measured' || wc === 'confirmed') ? 'verified' : (r.hasweb ? 'candidate' : 'none');
    const as = r.atsrc >= 0 ? dm.at_source[r.atsrc].code : '';
    r.atk = as === 'at_map' ? 'at_map' : (as === 'beta_probe' ? 'beta_probe' : 'none');
    r.autonomy = r.auto >= 0 ? dm.autonomy[r.auto].code : 'none';
    r.liqk = r.liq ? 'yes' : 'no';
    r.changed = r.prev === -1 ? 'no' : (r.prev === -2 ? 'new' : 'yes');
    // esito nel run 0.4: dal motivo di allora (prev ≥ 0) o, se il motivo è lo stesso, dall'esito di oggi
    const was = r.prev >= 0 ? dm.reason[r.prev].outcome === 'included' : (r.prev === -1 ? r.outcome === 'included' : null);
    r.chg = r.changed !== 'yes' ? [r.changed] : (was && r.outcome !== 'included' ? ['yes', 'out']
      : (was === false && r.outcome === 'included' ? ['yes', 'in'] : ['yes']));
    r.anc = [];
    for (let p = r.parent, guard = 0; p >= 0 && guard < 8; p = par[p].up, guard++) r.anc.push(p);
    r._codes = new Set(r.anc.map(p => (par[p].ipa || '').toLowerCase()).filter(Boolean));
    r.branch = r.parent >= 0 ? par[r.parent].branch : null;
    r._n = norm(r.name + ' ' + (r.alias || ''));
    r._ns = expand(r._n);
    r._s = searchText(r);
    return r;
  });
}
function applyLinks(d) {       // sito, sezione AT e codice AUSA (links.json, stesso ordine delle righe)
  if (!d || !Array.isArray(d.rows) || d.rows.length !== R.length) return false;
  d.rows.forEach((l, i) => {
    const r = R[i]; r.web = l[0] || ''; r.ausa = l[2] || '';
    const m = /^(https?:\/\/[^/?#]+)/.exec(r.web);
    r.at = l[1] && l[1][0] === '~' ? (m ? m[1] + l[1].slice(1) : '') : (l[1] || '');
    r._s = searchText(r);
  });
  return true;
}
function loadLinks() {
  if (!linksP) linksP = fetch('data/links.json').then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(d => { links = applyLinks(d); return links; }).catch(() => { links = false; return false; });
  return linksP;
}

/* --- motore: un passaggio, conteggi disgiuntivi ----------------------------------------------------- */
function terms(q) {
  // parole cercate a inizio parola; un codice IPA esatto vale come codice dell'ente di riferimento; un'abbreviazione
  // nota vale come «una qualsiasi delle sue espansioni»
  const out = [], rest = [];
  for (const raw of String(q || '').trim().split(/\s+/).filter(Boolean)) {
    const low = raw.toLowerCase();
    if (CODES.has(low)) out.push({code: low, n: norm(low)}); else rest.push(raw);
  }
  let nq = ' ' + norm(rest.join(' ')) + ' ';
  for (const [re, alts] of ABBR) {
    nq = nq.replace(new RegExp(re.source, 'g'), () => { out.push({alts: alts.map(a => a.split(' '))}); return ' '; });
  }
  for (const w of nq.split(' ').filter(Boolean)) out.push({word: w});
  return out;
}
function hit(text, t, r) {
  if (t.word) return text.includes(' ' + t.word);
  if (t.code) return (r && r._codes.has(t.code)) || text.includes(' ' + t.n + ' ');
  return t.alts.some(ws => ws.every(w => text.includes(' ' + w)));
}
function matches(r, ts) { for (const t of ts) if (!hit(r._s, t, r)) return false; return true; }
function tokens() {            // parole da evidenziare nei nomi
  const out = [];
  for (const t of terms(S.q)) { if (t.word) out.push(t.word); else if (t.alts) for (const ws of t.alts) out.push(...ws); }
  return out;
}
function passes(d, r) {
  const sel = S.f[d]; const v = DIM[d].val(r);
  if (DIM[d].multi) { for (const x of v) if (sel.has(x)) return true; return false; }
  return sel.has(v);
}
function addCount(d, r) {
  const m = counts[d], oi = OUTCOMES.indexOf(r.outcome); let v = DIM[d].val(r);
  if (v == null) return;
  for (const x of (DIM[d].multi ? v : [v])) {
    let a = m.get(x); if (!a) { a = [0, 0, 0]; m.set(x, a); } a[oi]++;
  }
}
function compute() {
  const ts = terms(S.q);
  const active = DIM_ORDER.filter(d => S.f[d] && S.f[d].size);
  counts = {}; for (const d of DIM_ORDER) counts[d] = new Map();
  result = [];
  for (const r of R) {
    if (ts.length && !matches(r, ts)) continue;
    let fails = 0, fd = null;
    for (const d of active) { if (!passes(d, r)) { fails++; fd = d; if (fails > 1) break; } }
    if (fails === 0) { result.push(r); for (const d of DIM_ORDER) addCount(d, r); }
    else if (fails === 1) addCount(fd, r);
  }
}
const tot = a => a ? a[0] + a[1] + a[2] : 0;

/* --- stato nell'URL --------------------------------------------------------------------------------- */
function stateToHash() {
  const p = new URLSearchParams();
  if (S.q) p.set('q', S.q);
  for (const d of DIM_ORDER) if (S.f[d] && S.f[d].size) p.set(d, [...S.f[d]].map(v => DIM[d].codeOf(v)).join(','));
  if (S.sort) p.set('sort', S.sort);
  if (S.page > 1) p.set('page', S.page);
  if (S.size !== 50) p.set('size', S.size);
  if (S.entity) p.set('entity', S.entity);
  return p.toString();
}
function hashToState(h) {
  h = (h || '').replace(/^#/, '');
  if (!h.includes('=')) return 0;
  const p = new URLSearchParams(h); let dropped = 0;
  S.q = p.get('q') || ''; S.f = {}; S.sort = p.get('sort') || ''; S.page = Math.max(1, +p.get('page') || 1);
  S.size = [25, 50, 100, 200].includes(+p.get('size')) ? +p.get('size') : 50;
  for (const d of DIM_ORDER) {
    if (!p.has(d)) continue;
    const set = new Set();
    for (const c of p.get(d).split(',')) { const v = DIM[d].fromCode(c); if (v === undefined) dropped++; else set.add(v); }
    if (set.size) S.f[d] = set;
  }
  const e = p.get('entity');
  S.entity = e && R.some(r => r.cf === e) ? e : null;
  return dropped;
}
function viewUrl() {           // link alla vista: sempre dallo stato (filtri, ricerca, scheda aperta)
  const h = stateToHash();
  return location.origin + location.pathname + location.search + (h ? '#' + h : '');
}
function writeHash(push) {
  clearTimeout(hashTimer);
  const go = () => {
    const h = stateToHash(); const url = location.pathname + location.search + (h ? '#' + h : '');
    if (push) history.pushState(null, '', url); else history.replaceState(null, '', url);
  };
  if (push) go(); else hashTimer = setTimeout(go, 300);
}

/* --- rendering ---------------------------------------------------------------------------------------- */
function queue() { if (!renderQueued) { renderQueued = true; requestAnimationFrame(() => { renderQueued = false; render(); }); } }
function setFilter(d, v, on) {
  const s = S.f[d] || (S.f[d] = new Set());
  if (on === undefined) on = !s.has(v);
  if (on) s.add(v); else s.delete(v);
  if (!s.size) delete S.f[d];
  S.page = 1; writeHash(); queue();
}
function stack(a, max, cls) {
  const t = el('span', {class: cls || 'track', 'aria-hidden': 'true'});
  const total = tot(a); if (!total || !max) return t;
  const full = Math.max(0.004, total / max) * 100;
  OUTCOMES.forEach((o, k) => {
    if (!a[k]) return;
    t.append(el('span', {style: `width:${(a[k] / total * full).toFixed(3)}%;background:var(${OUT_VAR[o]})`}));
  });
  return t;
}
function tipFor(title, a) {
  tips.push({title, parts: OUTCOMES.map((o, k) => [P.dims.outcome.find(x => x.code === o).legend, a ? a[k] : 0, OUT_VAR[o]]), total: tot(a)});
  return String(tips.length - 1);
}
function ariaLabel(name, a, pressed) {
  return `${name}: ${orgs(tot(a))}, ${fmt(a ? a[0] : 0)} da iscrivere, ${fmt(a ? a[1] : 0)} articolazioni, ${fmt(a ? a[2] : 0)} altre` + (pressed ? ', selezionata' : '');
}
function miniLegend() {        // legenda dei tre esiti dentro ogni grafico a barre impilate
  return el('p', {class: 'mini-legend', 'aria-hidden': 'true'}, OUTCOMES.map(o =>
    el('span', null, el('i', {style: `background:var(${OUT_VAR[o]})`}), P.dims.outcome.find(x => x.code === o).legend)));
}
function barRow(d, v, name, a, max, sub) {
  const sel = S.f[d], pressed = !!(sel && sel.has(v)), dim = sel && sel.size && !pressed;
  const b = el('button', {type: 'button', class: 'bar-row' + (dim ? ' dim' : ''), 'aria-pressed': pressed ? 'true' : 'false',
    'aria-label': ariaLabel(name, a, pressed), 'data-tt': tipFor(name, a), onclick: () => setFilter(d, v)},
    el('span', {class: 'top'}, el('span', null, (pressed ? '✓ ' : '') + name), el('span', {class: 'tot'}, fmt(tot(a)))),
    sub ? el('span', {class: 'sub'}, sub) : null, stack(a, max));
  return el('li', null, b);
}
function barList(d, entries, limit, opts) {
  opts = opts || {};
  const ul = el('ul', {class: 'bar-list'});
  const max = Math.max(1, ...entries.map(e => tot(e.a)));
  const key = 'more:' + (opts.key || d);
  const show = openNodes.has(key) ? entries : entries.slice(0, limit);
  for (const e of show) ul.append(barRow(d, e.v, e.name, e.a, max, e.sub));
  const frag = document.createDocumentFragment(); frag.append(ul);
  if (entries.length > limit) frag.append(el('button', {type: 'button', class: 'linkbtn more-row', onclick: () => { openNodes.has(key) ? openNodes.delete(key) : openNodes.add(key); queue(); }},
    openNodes.has(key) ? 'Mostra meno' : `Altre ${entries.length - limit} voci ▸`));
  return frag;
}
function twin(caption, head, rows) {
  const t = el('table', {class: 'plain'}, el('caption', null, caption));
  t.append(el('thead', null, el('tr', null, head.map((h, i) => el('th', {scope: 'col', class: i ? 'num' : null}, h)))));
  const tb = el('tbody');
  for (const r of rows) tb.append(el('tr', null, r.map((x, i) => i ? el('td', {class: 'num'}, typeof x === 'number' ? fmt(x) : x) : el('th', {scope: 'row'}, x))));
  t.append(tb); return t;
}
function entriesOf(d, filterFn) {
  const out = [];
  for (const [v, a] of counts[d]) if (!filterFn || filterFn(v)) out.push({v, a, name: DIM[d].name(v)});
  // valori scelti ma a zero: restano visibili
  if (S.f[d]) for (const v of S.f[d]) if (!counts[d].has(v) && (!filterFn || filterFn(v))) out.push({v, a: [0, 0, 0], name: DIM[d].name(v)});
  return out.sort((x, y) => tot(y.a) - tot(x.a) || String(x.name).localeCompare(String(y.name), 'it'));
}
function chartCard(id, title, body, tableFn, caption, noLegend) {
  const fig = el('figure', {class: 'chart', id: 'c-' + id});
  const tb = el('button', {type: 'button', class: 'btn small', 'aria-expanded': openNodes.has('tbl:' + id) ? 'true' : 'false',
    onclick: () => { openNodes.has('tbl:' + id) ? openNodes.delete('tbl:' + id) : openNodes.add('tbl:' + id); queue(); }}, 'Tabella');
  fig.append(el('header', null, el('h3', null, title), tableFn ? tb : null));
  if (caption) fig.append(el('figcaption', null, caption));
  if (!noLegend) fig.append(miniLegend());
  fig.append(body);
  if (tableFn && openNodes.has('tbl:' + id)) fig.append(twinBox(tableFn(), title + ' (tabella)'));
  return fig;
}
function twinBox(table, label) {   // tabella che può scorrere: raggiungibile da tastiera, con un nome
  return el('div', {class: 'twin', tabindex: '0', role: 'region', 'aria-label': label}, table);
}
function outRow(e) { return [e.name, tot(e.a), e.a[0], e.a[1], e.a[2]]; }
const TW_HEAD = ['valore', 'totale', 'da iscrivere', 'articolazioni', 'altre'];

function renderCharts() {
  tips = [];
  const box = $('#charts'); box.textContent = '';
  // motivi, per esito
  {
    const body = document.createDocumentFragment();
    const all = entriesOf('reason');
    const max = Math.max(1, ...all.map(e => tot(e.a)));
    for (const o of ['included', 'office', 'excluded']) {
      const es = all.filter(e => P.dims.reason[e.v].outcome === o);
      if (!es.length) continue;
      body.append(el('div', {class: 'bar-group'}, P.dims.outcome.find(x => x.code === o).label));
      const ul = el('ul', {class: 'bar-list'});
      for (const e of es) ul.append(barRow('reason', e.v, e.name, e.a, max, P.dims.reason[e.v].transparency_basis));
      body.append(ul);
    }
    const top = all[0];
    box.append(chartCard('reason', 'Perché (motivo)', body, () => twin('Organizzazioni per motivo', TW_HEAD, all.map(outRow)),
      top ? `Il motivo più frequente nella selezione è «${top.name}», ${fmt(tot(top.a))}.` : ''));
  }
  // regioni: mappa a caselle + lista
  {
    const es = entriesOf('region');
    const body = el('div', {class: 'map-wrap'});
    const vals = es.filter(e => e.v >= 0 && tot(e.a) > 0).map(e => tot(e.a)).sort((a, b) => a - b);
    const q = k => vals.length ? vals[Math.min(vals.length - 1, Math.floor(vals.length * k / 5))] : 0;
    const cuts = [q(1), q(2), q(3), q(4)];
    const cls = n => n <= 0 ? 0 : 1 + cuts.filter(c => n > c).length;
    const tiles = el('div', {class: 'tiles', role: 'group', 'aria-label': 'Mappa delle regioni'});
    const byV = new Map(es.map(e => [e.v, e]));
    const cells = P.dims.region.map((g, i) => ({v: i, g})).concat([{v: -1, g: {tile: 'n.d.', x: 0, y: 7, label: 'senza regione'}}]);
    cells.sort((a, b) => a.g.y - b.g.y || a.g.x - b.g.x);
    const sel = S.f.region;
    for (const c of cells) {
      const e = byV.get(c.v) || {a: [0, 0, 0]}; const n = tot(e.a); const k = c.v < 0 ? 0 : cls(n);
      const pressed = !!(sel && sel.has(c.v));
      const dim = sel && sel.size && !pressed;
      // attenuata: il colore della casella si schiarisce, il testo resta pieno (contrasto ≥ 4,5:1)
      const st = `grid-column:${c.g.x + 1};grid-row:${c.g.y + 1};` + (k ? (dim
        ? `background:color-mix(in srgb, var(--seq-${k}) 28%, var(--card));color:var(--fg);border-color:var(--line)`
        : `background:var(--seq-${k});color:var(--seq-ink-${k});border-color:transparent`) : '');
      tiles.append(el('button', {type: 'button', class: 'tile' + (c.v < 0 ? ' nd' : '') + (dim ? ' dim' : ''),
        style: st, 'aria-pressed': pressed ? 'true' : 'false', 'aria-label': ariaLabel(c.g.label, e.a, pressed),
        'data-tt': tipFor(c.g.label, e.a), onclick: () => setFilter('region', c.v)},
      el('span', {class: 't'}, c.g.tile), el('span', {class: 'v'}, fmt(n))));
    }
    const left = el('div', null, tiles);
    const scale = el('div', {class: 'scale'}, 'Colore più intenso = più organizzazioni nella selezione:');
    const lo = [1].concat(cuts.map(c => c + 1)), hi = cuts.concat([vals[vals.length - 1] || 0]);
    for (let k = 1; k <= 5; k++) if (vals.length && lo[k - 1] <= hi[k - 1]) scale.append(el('span', null, el('span', {class: 'k', style: `background:var(--seq-${k})`}), `${fmt(lo[k - 1])}–${fmt(hi[k - 1])}`));
    left.append(scale);
    const list = el('details', {open: matchMedia('(min-width:761px)').matches ? true : null}, el('summary', null, 'Elenco delle regioni'),
      barList('region', es, 21));
    body.append(left, el('div', null, list));
    const top = es.find(e => e.v >= 0);
    box.append(chartCard('region', 'Dove (regione)', body, () => twin('Organizzazioni per regione', TW_HEAD, es.map(outRow)),
      top ? `La regione con più organizzazioni nella selezione è ${top.name}, ${fmt(tot(top.a))}.` : ''));
  }
  // province (solo con una regione scelta)
  {
    let body;
    const reg = S.f.region && S.f.region.size === 1 ? [...S.f.region][0] : null;
    if (reg === null || reg < 0) body = el('p', {class: 'placeholder'}, 'Scegli una regione (sulla mappa o nei filtri) per vedere le province.');
    else {
      const es = entriesOf('province', v => v < 0 || P.dims.province[v].region === reg);
      body = barList('province', es, 12);
    }
    box.append(chartCard('province', 'Province', body, reg !== null && reg >= 0 ? () => twin('Organizzazioni per provincia', TW_HEAD,
      entriesOf('province', v => v < 0 || P.dims.province[v].region === reg).map(outRow)) : null));
  }
  // categoria
  {
    const es = entriesOf('category');
    box.append(chartCard('category', 'Categoria giuridica (ANAC)', barList('category', es, 10),
      () => twin('Organizzazioni per categoria', TW_HEAD, es.map(e => [P.dims.category[e.v].raw || e.name, tot(e.a), e.a[0], e.a[1], e.a[2]]))));
  }
  // ente di riferimento per ramo (albero)
  box.append(renderTree());
  // regole
  {
    const es = entriesOf('rule');
    box.append(chartCard('rule', 'Regola che decide il motivo', barList('rule', es.map(e => Object.assign(e, {sub: P.dims.family.find(f => f.code === P.dims.rule[e.v].family).label})), 12),
      () => twin('Organizzazioni per regola', TW_HEAD, es.map(outRow)), 'Ogni regola ha la sua fonte: tabella «Regole applicate e fonti».'));
  }
  // prove e segnalazioni
  {
    const body = el('div', {class: 'minis'});
    const mini = (title, d, order) => {
      const es = entriesOf(d).sort((a, b) => order(a.v) - order(b.v));
      return el('div', null, el('h4', null, title), barList(d, es, 8, {key: 'mini:' + d}));
    };
    body.append(mini('Livello della prova', 'confidence', v => CONF_ORDER[P.dims.confidence[v].code] ?? 9),
      mini('Sito', 'site', v => SITE.findIndex(x => x[0] === v)),
      mini('Sezione AT', 'at', v => AT.findIndex(x => x[0] === v)),
      mini('Autonomia (mappa degli uffici)', 'autonomy', v => AUTONOMY.findIndex(x => x[0] === v)),
      mini('In liquidazione o procedura concorsuale', 'liquidation', v => LIQ.findIndex(x => x[0] === v)),
      mini('Segnalazioni da verificare', 'flag', v => v),
      mini('Rispetto al run 0.4', 'changed', v => CHANGED.findIndex(x => x[0] === v)));
    box.append(chartCard('evidence', 'Prove, segnalazioni e cambiamenti', body, null,
      'Le segnalazioni non cambiano il motivo: indicano righe da verificare a mano.'));
    box.lastChild.classList.add('wide');
  }
}
function renderTree() {
  const pd = P.dims.parent;
  const pc = counts.parent, bc = counts.branch;
  const body = el('ul', {class: 'bar-list'});
  const bmax = Math.max(1, ...[...bc.values()].map(tot));
  const branches = P.dims.branch.map(b => ({b, a: bc.get(b.code) || [0, 0, 0]})).filter(x => tot(x.a) || (S.f.branch && S.f.branch.has(x.b.code)))
    .sort((x, y) => tot(y.a) - tot(x.a));
  if (!openNodes.has('__init_tree')) { branches.slice(0, 3).forEach(x => openNodes.add('b:' + x.b.code)); openNodes.add('__init_tree'); }
  const visible = ids => ids.filter(p => tot(pc.get(p)) || (S.f.parent && S.f.parent.has(p)));
  // un nodo si apre solo se ha figli nella selezione; i figli si costruiscono solo per i nodi aperti
  const node = (key, row, name, kidIds, kidsFn) => {
    const has = kidIds.length > 0, open = has && openNodes.has(key);
    const li = el('li', null);
    const tog = el('button', {type: 'button', class: 'tog', 'aria-expanded': has ? (open ? 'true' : 'false') : null, disabled: !has,
      'aria-label': has ? `${open ? 'Chiudi' : 'Apri'} «${name}»` : `«${name}»: nessun ente sotto, nella selezione`,
      onclick: () => { open ? openNodes.delete(key) : openNodes.add(key); queue(); }}, open ? '▾' : '▸');
    li.append(el('div', {class: 'tree-row'}, tog, row.firstChild));
    if (open) li.append(kidsFn(kidIds));
    return li;
  };
  const parentList = (ids, key) => {
    const ul = el('ul', {class: 'tree-kids'});
    const es = ids.map(p => ({p, a: pc.get(p) || [0, 0, 0]})).sort((x, y) => tot(y.a) - tot(x.a));
    const max = Math.max(1, ...es.map(x => tot(x.a)));
    const lim = openNodes.has('more:' + key) ? es.length : 12;
    for (const x of es.slice(0, lim)) {
      const p = pd[x.p];
      const sub = [p.ipa ? 'IPA ' + p.ipa : 'CF ' + p.cf, p.note].filter(Boolean).join(' · ');
      const row = barRow('parent', x.p, p.name || p.cf, x.a, max, sub);
      ul.append(node('p:' + x.p, row, p.name || p.cf, visible(p.kids || []), k => parentList(k, 'p' + x.p)));
    }
    if (es.length > lim || lim > 12) ul.append(el('li', null, el('button', {type: 'button', class: 'linkbtn more-row', onclick: () => {
      openNodes.has('more:' + key) ? openNodes.delete('more:' + key) : openNodes.add('more:' + key); queue(); }},
    lim > 12 ? 'Mostra meno' : `Altri ${es.length - lim} enti ▸`)));
    return ul;
  };
  for (const x of branches) {
    const row = barRow('branch', x.b.code, x.b.label, x.a, bmax, null);
    body.append(node('b:' + x.b.code, row, x.b.label, visible(P.dims.branch_roots[x.b.code] || []), k => parentList(k, 'b' + x.b.code)));
  }
  const without = result.filter(r => r.parent < 0).length;
  const frag = document.createDocumentFragment();
  frag.append(body, el('p', {class: 'notice'}, `${orgs(without)} della selezione senza ente di riferimento. I rami servono solo a navigare: non cambiano nessun esito.`));
  return chartCard('parent', 'Di chi sono (ente di riferimento, per ramo)', frag, () => twin('Organizzazioni per ramo', TW_HEAD,
    branches.map(x => [x.b.label, tot(x.a), x.a[0], x.a[1], x.a[2]])),
  'Articolazioni, enti autonomi collegati e organizzazioni soppresse con il loro successore, sotto l\'ente di riferimento.');
}

function renderSummary() {
  const a = [0, 0, 0]; for (const r of result) a[OUTCOMES.indexOf(r.outcome)]++;
  const lg = $('#legend'); lg.textContent = '';
  for (const o of OUTCOMES) {
    const k = OUTCOMES.indexOf(o), lab = P.dims.outcome.find(x => x.code === o).legend;
    lg.append(el('button', {type: 'button', onclick: () => { S.f.outcome = new Set([o]); S.page = 1; writeHash(); queue(); }},
      el('span', {class: 'legend-dot', style: `background:var(${OUT_VAR[o]})`}), lab, el('span', {class: 'n'}, fmt(a[k]))));
  }
  const thin = $('#thin'); thin.textContent = '';
  const total = tot(a);
  OUTCOMES.forEach((o, k) => { if (a[k]) thin.append(el('span', {style: `width:${(a[k] / total * 100).toFixed(3)}%;background:var(${OUT_VAR[o]})`})); });
  // fascia di approfondimento
  const band = $('#band'); band.textContent = '';
  const ps = S.f.parent && S.f.parent.size === 1 ? [...S.f.parent][0] : null;
  if (ps !== null) {
    const p = P.dims.parent[ps];
    const rules = new Map(); for (const r of result) if (r.anc.includes(ps)) rules.set(r.rule, (rules.get(r.rule) || 0) + 1);
    band.append(el('b', null, p.name || p.cf), ` · ${p.ipa ? 'IPA ' + p.ipa + ' · ' : ''}CF ${p.cf} — ${orgs(result.length)} collegat${result.length === 1 ? 'a' : 'e'}; regole: `,
      [...rules].sort((x, y) => y[1] - x[1]).slice(0, 4).map(([k, n]) => `${P.dims.rule[k].label} ${fmt(n)}`).join(', '));
    if (p.row >= 0) band.append(' · ', el('button', {type: 'button', class: 'linkbtn', onclick: () => openEntity(R[p.row].cf, true)}, 'Apri la scheda dell\'ente'));
  } else if (S.f.region && S.f.region.size === 1) {
    const v = [...S.f.region][0];
    band.append(el('b', null, DIM.region.name(v)), ` — ${orgs(result.length)} nella selezione.`);
  }
}
function renderBar() {
  const oc = counts.outcome;
  for (const b of $$('#outcome-seg button')) {
    const o = b.dataset.o; const on = o === 'all' ? !(S.f.outcome && S.f.outcome.size) : !!(S.f.outcome && S.f.outcome.has(o));
    b.setAttribute('aria-checked', on ? 'true' : 'false');
    b.tabIndex = on ? 0 : -1;               // gruppo di scelta: un solo punto di tabulazione, frecce per muoversi
    const n = o === 'all' ? [...oc.values()].reduce((s, a) => s + tot(a), 0) : tot(oc.get(o));
    $('.c', b).textContent = fmt(n);
  }
  $('#count').textContent = orgs(result.length);
  clearTimeout(liveTimer);
  liveTimer = setTimeout(() => { $('#live').textContent = $('#count').textContent; }, 400);
  const nf = DIM_ORDER.reduce((s, d) => s + (S.f[d] ? S.f[d].size : 0), 0) - (S.f.outcome ? S.f.outcome.size : 0);
  $('#facet-btn').textContent = nf ? `Filtri (${nf})` : 'Filtri';
  // chip
  const chips = $('#chips'); chips.textContent = '';
  const all = [];
  for (const d of DIM_ORDER) if (S.f[d]) for (const v of S.f[d]) all.push([d, v]);
  if (S.q) chips.append(el('span', {class: 'chip'}, `Testo: «${S.q}»`, el('button', {type: 'button', 'aria-label': 'Togli la ricerca', onclick: () => { S.q = ''; $('#q').value = ''; S.page = 1; writeHash(); queue(); }}, '✕')));
  const narrow = matchMedia('(max-width:760px)').matches && all.length > 4 && !openNodes.has('chips');
  if (narrow) chips.append(el('span', {class: 'chip'}, `${all.length} filtri attivi`), el('button', {type: 'button', class: 'linkbtn', onclick: () => { openNodes.add('chips'); queue(); }}, 'Mostra'));
  else for (const [d, v] of all) {
    const nm = `${DIM[d].label}: ${DIM[d].name(v)}`;
    chips.append(el('span', {class: 'chip'}, nm, el('button', {type: 'button', 'aria-label': 'Togli il filtro ' + nm, onclick: () => setFilter(d, v, false)}, '✕')));
  }
  if (all.length || S.q) chips.append(el('button', {type: 'button', class: 'linkbtn', onclick: resetAll}, 'Azzera tutto'));
}
function resetAll() { S.q = ''; S.f = {}; S.page = 1; $('#q').value = ''; writeHash(); queue(); }

/* --- pannello delle faccette ------------------------------------------------------------------------ */
const FACETS = [['reason', 'Motivo'], ['region', 'Regione'], ['province', 'Provincia'], ['branch', 'Ramo'],
  ['parent', 'Ente di riferimento'], ['relation', 'Legame con l\'ente di riferimento'], ['category', 'Categoria giuridica (ANAC)'],
  ['confidence', 'Livello della prova'], ['site', 'Sito'], ['at', 'Sezione AT'], ['autonomy', 'Autonomia (mappa degli uffici)'],
  ['liquidation', 'In liquidazione o procedura concorsuale'], ['flag', 'Segnalazioni'], ['changed', 'Rispetto al run 0.4'],
  ['rule', 'Regola']];
const FACET_ALL = {reason: () => P.dims.reason.map((x, i) => i).filter(i => P.dims.reason[i].current),
  // regioni in ordine alfabetico, «senza regione» in fondo, tutte visibili
  region: () => P.dims.region.map((x, i) => i).sort((a, b) => cmpS(P.dims.region[a].label, P.dims.region[b].label)).concat([-1]),
  branch: () => P.dims.branch.map(b => b.code),
  relation: () => P.dims.relation.map((x, i) => i), confidence: () => P.dims.confidence.map((x, i) => i),
  site: () => SITE.map(x => x[0]), at: () => AT.map(x => x[0]), autonomy: () => AUTONOMY.map(x => x[0]),
  liquidation: () => LIQ.map(x => x[0]), flag: () => P.dims.flag.map((x, i) => i), changed: () => CHANGED.map(x => x[0]),
  rule: () => P.dims.rule.map((x, i) => i)};
function renderPanel() {
  const pn = $('#facet-panel'); if (!panelOpen) return;
  const ae = document.activeElement, keepFocus = ae && ae.dataset && ae.dataset.ff, keepKey = ae && ae.dataset && ae.dataset.k;
  pn.textContent = '';
  pn.append(el('div', {class: 'facet-top'}, el('h3', {id: 'facet-title', tabindex: '-1'}, 'Filtri'),
    el('button', {type: 'button', class: 'btn small', onclick: () => togglePanel(false)}, 'Chiudi')));
  for (const [d, title] of FACETS) {
    const fs = el('fieldset', null, el('legend', null, title));
    let vals;
    if (FACET_ALL[d]) vals = FACET_ALL[d]();
    else vals = [...new Set([...counts[d].keys(), ...(S.f[d] || [])])];
    if (d === 'province' && S.f.region && S.f.region.size) vals = vals.filter(v => v < 0 || S.f.region.has(P.dims.province[v].region) || (S.f.province && S.f.province.has(v)));
    let es = vals.map(v => ({v, a: counts[d].get(v) || [0, 0, 0], name: DIM[d].name(v)}));
    const ff = facetFilter[d] || '';
    const long = ['province', 'parent', 'category', 'rule'].includes(d);
    if (long) fs.append(el('input', {type: 'search', placeholder: 'filtra…', value: ff, 'data-ff': d, 'aria-label': 'Filtra ' + title,
      oninput: e => { facetFilter[d] = e.target.value; facetLimit[d] = 0; renderPanel(); }}));
    if (ff) { const n = norm(ff); es = es.filter(e => (' ' + norm(e.name)).includes(' ' + n)); }
    if (d === 'reason') {
      for (const o of OUTCOMES) {
        fs.append(el('div', {class: 'fs-sub'}, P.dims.outcome.find(x => x.code === o).short));
        for (const e of es.filter(e => P.dims.reason[e.v].outcome === o)) fs.append(checkRow(d, e));
      }
    } else {
      if (!FACET_ALL[d] || d === 'rule') es.sort((x, y) => tot(y.a) - tot(x.a) || String(x.name).localeCompare(String(y.name), 'it'));
      // voci visibili: le prime (12, 25 per gli enti, tutte le regioni), poi «Mostra altre» a blocchi di 300
      const base = d === 'region' ? es.length : (d === 'parent' ? 25 : 12);
      const lim = base + (facetLimit[d] || 0);
      for (const e of es.slice(0, lim)) fs.append(checkRow(d, e));
      if (es.length > lim) {
        const more = Math.min(300, es.length - lim);
        fs.append(el('button', {type: 'button', class: 'linkbtn fs-more', onclick: () => { facetLimit[d] = (facetLimit[d] || 0) + 300; renderPanel(); }},
          `Mostra altre ${fmt(more)} (${fmt(lim)} di ${fmt(es.length)})`));
      } else if (facetLimit[d]) fs.append(el('button', {type: 'button', class: 'linkbtn fs-more', onclick: () => { facetLimit[d] = 0; renderPanel(); }}, 'Mostra meno'));
    }
    pn.append(fs);
  }
  pn.append(el('div', {class: 'facet-close'}, el('button', {type: 'button', class: 'btn', onclick: resetAll}, 'Azzera'),
    el('button', {type: 'button', class: 'btn', onclick: () => togglePanel(false)}, `Mostra ${orgs(result.length)}`)));
  if (keepFocus) { const i = pn.querySelector(`input[data-ff="${keepFocus}"]`); if (i) { i.focus(); i.setSelectionRange(i.value.length, i.value.length); } }
  else if (keepKey) { const i = Array.from(pn.querySelectorAll('input[data-k]')).find(x => x.dataset.k === keepKey); if (i) i.focus(); }
}
function checkRow(d, e) {
  const sel = S.f[d], on = !!(sel && sel.has(e.v)), n = tot(e.a);
  return el('label', {class: n ? null : 'zero'}, el('input', {type: 'checkbox', checked: on, disabled: !n && !on, 'data-k': d + ':' + e.v,
    onchange: ev => setFilter(d, e.v, ev.target.checked)}), el('span', null, e.name), el('span', {class: 'n'}, fmt(n)));
}
let inerted = [];
function trapOutside(node, on) {
  // pannello a tutto schermo sul telefono: il resto della pagina non riceve focus né lettura (inert)
  for (const x of inerted) x.inert = false;
  inerted = [];
  if (!on) return;
  for (let n = node; n && n !== document.body; n = n.parentElement) {
    for (const sib of n.parentElement.children) if (sib !== n && !sib.inert && sib.tagName !== 'SCRIPT') { sib.inert = true; inerted.push(sib); }
  }
}
function togglePanel(on) {
  panelOpen = on === undefined ? !panelOpen : on;
  const pn = document.getElementById('facet-panel');
  pn.hidden = !panelOpen; document.getElementById('facet-btn').setAttribute('aria-expanded', panelOpen ? 'true' : 'false');
  const narrow = matchMedia('(max-width:760px)').matches;
  if (panelOpen) {
    renderPanel();
    pn.setAttribute('role', narrow ? 'dialog' : 'region'); pn.setAttribute('aria-labelledby', 'facet-title');
    if (narrow) pn.setAttribute('aria-modal', 'true'); else pn.removeAttribute('aria-modal');
    trapOutside(pn, narrow);
    document.getElementById('facet-title').focus();
  } else { trapOutside(pn, false); document.getElementById('facet-btn').focus(); }
}

/* --- elenco ------------------------------------------------------------------------------------------- */
function score(r, ts, q) {
  if (q && r.cf === q.trim().toUpperCase()) return 100;
  const n = r._n; const qq = norm(q);
  if (qq && n.startsWith(qq)) return 80;
  if (ts.every(t => hit(r._ns, t, null))) return 60;
  const p = r.parent >= 0 ? ' ' + norm(P.dims.parent[r.parent].name) + ' ' : '';
  if (p && ts.every(t => hit(p, t, null))) return 40;
  if (ts.some(t => t.code) && ts.every(t => !t.code || r._codes.has(t.code))) return 30;
  return 20;
}
const SORTS = {
  relevance: null,
  outcome: (a, b) => OUT_ORDER[a.outcome] - OUT_ORDER[b.outcome] || cmpName(a, b),
  name: (a, b) => cmpName(a, b),
  territory: (a, b) => (a.region >= 0 ? 0 : 1) - (b.region >= 0 ? 0 : 1) || cmpS(a.region >= 0 ? P.dims.region[a.region].label : '', b.region >= 0 ? P.dims.region[b.region].label : '') ||
    (a.mun >= 0 ? 0 : 1) - (b.mun >= 0 ? 0 : 1) || cmpS(a.mun >= 0 ? P.dims.municipality[a.mun] : '', b.mun >= 0 ? P.dims.municipality[b.mun] : ''),
  reason: (a, b) => cmpS(P.dims.reason[a.reason].label, P.dims.reason[b.reason].label),
  confidence: (a, b) => (CONF_ORDER[P.dims.confidence[a.conf].code] ?? 9) - (CONF_ORDER[P.dims.confidence[b.conf].code] ?? 9),
  category: (a, b) => cmpS(P.dims.category[a.cat].label, P.dims.category[b.cat].label),
  parent: (a, b) => (a.parent >= 0 ? 0 : 1) - (b.parent >= 0 ? 0 : 1) || cmpS(a.parent >= 0 ? P.dims.parent[a.parent].name : '', b.parent >= 0 ? P.dims.parent[b.parent].name : ''),
  cf: () => 0,
  changed: (a, b) => (a.changed === 'yes' ? 0 : 1) - (b.changed === 'yes' ? 0 : 1),
};
function cmpS(a, b) { return String(a || '').localeCompare(String(b || ''), 'it'); }
function cmpName(a, b) { return (a.name ? 0 : 1) - (b.name ? 0 : 1) || cmpS(a._n, b._n); }
function sorted() {
  const q = S.q.trim(); const ts = terms(q);
  let key = S.sort || (q ? 'relevance' : 'outcome'); let dir = 1;
  if (key.startsWith('-')) { dir = -1; key = key.slice(1); }
  const arr = result.slice();
  if (key === 'relevance') { const sc = new Map(arr.map(r => [r, score(r, ts, q)])); arr.sort((a, b) => sc.get(b) - sc.get(a) || cmpName(a, b) || cmpS(a.cf, b.cf)); }
  else { const f = SORTS[key] || SORTS.outcome; arr.sort((a, b) => dir * f(a, b) || cmpS(a.cf, b.cf)); }
  return arr;
}
function outcomeChip(r) {
  const o = P.dims.outcome.find(x => x.code === r.outcome);
  return el('span', {class: 'oc ' + r.outcome}, el('i'), o.short);
}
// livello della prova: etichetta neutra con un indicatore a tre tacche (nessun colore che si confonda con gli esiti)
const LEVEL = {confirmed: 3, measured: 2, candidate: 1, unknown: 0};
function badge(i) {
  const c = P.dims.confidence[i]; if (!c) return null;
  const n = LEVEL[c.code] ?? 0;
  return el('span', {class: 'badge lv' + n}, el('span', {class: 'meter', 'aria-hidden': 'true'}, el('i'), el('i'), el('i')), c.label);
}
function whyBlock(r) {
  const p = r.parent >= 0 ? P.dims.parent[r.parent] : null; const rel = r.rel >= 0 ? P.dims.relation[r.rel] : null;
  return el('div', {class: 'why'}, P.dims.reason[r.reason].label,
    p ? el('small', null, (rel ? rel.label + ': ' : '') + (p.name || p.cf)) : null,
    r.flags.length ? el('div', null, r.flags.map(f => el('span', {class: 'flagb'}, P.dims.flag[f].label))) : null);
}
function siteBlock(r) {
  const out = el('div', {class: 'links'});
  const siteLab = r.site === 'verified' ? 'sito verificato' : 'sito candidato';
  const atLab = r.atk === 'at_map' ? 'sezione AT da link PVL' : 'sezione AT candidata';
  if (r.web) out.append(ext(r.web, 'sito ↗'), el('span', {class: 'src'}, siteLab));
  else if (r.hasweb) out.append(el('span', {class: 'src'}, siteLab + (links === null ? ' (collegamento in caricamento)' : '')));
  if (r.at) out.append(ext(r.at, 'AT ↗'), el('span', {class: 'src'}, atLab));
  else if (r.atk !== 'none') out.append(el('span', {class: 'src'}, atLab + (links === null ? ' (collegamento in caricamento)' : '')));
  if (!r.hasweb && r.atk === 'none') out.append(el('span', {class: 'muted'}, '—'));
  return out;
}
function entLink(r) {
  const a = el('a', {href: '#entity=' + r.cf, class: 'ent-name', onclick: e => { e.preventDefault(); openEntity(r.cf, true); }});
  if (r.name) { a.append(...highlight(r.name)); } else a.append(el('span', {class: 'muted'}, 'denominazione non disponibile'));
  return a;
}
function highlight(text) {
  const toks = tokens(); if (!toks.length) return [document.createTextNode(text)];
  // posizione delle parole cercate nel testo normalizzato carattere per carattere (stessa lunghezza dopo NFD senza
  // segni); si evidenzia solo a inizio parola, come cerca il motore
  const base = text.normalize('NFD').replace(/[̀-ͯ]/g, '');
  if (base.length !== text.length) return [document.createTextNode(text)];
  const low = base.toLowerCase(); const mark = new Array(text.length).fill(false);
  const start = k => k === 0 || !/[a-z0-9]/.test(low[k - 1]);
  for (const t of toks) { let i = low.indexOf(t); while (i >= 0) { if (start(i)) for (let k = i; k < i + t.length; k++) mark[k] = true; i = low.indexOf(t, i + 1); } }
  const out = []; let i = 0;
  while (i < text.length) { let j = i; while (j < text.length && mark[j] === mark[i]) j++; out.push(mark[i] ? el('mark', null, text.slice(i, j)) : document.createTextNode(text.slice(i, j))); i = j; }
  return out;
}
function terr(r) {
  return [r.mun >= 0 ? P.dims.municipality[r.mun] : '', r.prov >= 0 && (r.mun < 0 || P.dims.province[r.prov].label !== P.dims.municipality[r.mun]) ? '(' + P.dims.province[r.prov].label + ')' : '',
    r.region >= 0 ? '· ' + P.dims.region[r.region].label : ''].filter(Boolean).join(' ');
}
function changeChip(r) {
  if (r.changed === 'no') return null;
  const t = r.changed === 'new' ? 'nuova' : (r.chg.includes('out') ? 'uscita dalle incluse' : (r.chg.includes('in') ? 'entrata tra le incluse' : 'cambiata'));
  const prev = r.prev >= 0 ? P.dims.reason[r.prev] : null;
  return el('span', {class: 'chg', title: prev ? `run 0.4: ${prev.label} (${prev.outcome === 'included' ? 'inclusa' : 'non inclusa'})` : 'assente nel run 0.4'}, t);
}
function renderList() {
  const box = $('#results'); box.textContent = '';
  const arr = sorted(); const pages = Math.max(1, Math.ceil(arr.length / S.size));
  if (S.page > pages) S.page = pages;
  const slice = arr.slice((S.page - 1) * S.size, S.page * S.size);
  $('#res-title').textContent = `Elenco · ${orgs(arr.length)}`;
  if (!arr.length) {
    box.append(el('div', {class: 'empty'}, el('p', null, 'Nessuna organizzazione con questi filtri.'),
      el('button', {type: 'button', class: 'btn', onclick: resetAll}, 'Azzera tutto')));
    $('#pager').textContent = ''; return;
  }
  const wide = matchMedia('(min-width:761px)').matches;
  const key = (S.sort || (S.q ? 'relevance' : 'outcome'));
  if (wide) {
    const t = el('table', {id: 'rows'}, el('caption', null, `Pagina ${S.page} di ${pages}, ordinate per ${$('#sort option[value="' + key.replace('-', '') + '"]') ? $('#sort option[value="' + key.replace('-', '') + '"]').textContent.toLowerCase() : key}`));
    const cols = [['name', 'Ente', '27%'], ['reason', 'Esito e motivo', '27%'], ['category', 'Categoria', '14%'], ['confidence', 'Livello', '11%'], [null, 'Sito · AT', '13%'], ['changed', 'Δ', '8%']];
    t.append(el('colgroup', null, cols.map(c => el('col', {style: 'width:' + c[2]}))));
    const tr = el('tr');
    for (const [k, h] of cols) {
      const cur = key.replace('-', '') === k; const dir = key.startsWith('-') ? 'descending' : 'ascending';
      tr.append(el('th', {scope: 'col', 'aria-sort': k ? (cur ? dir : 'none') : null}, k ? el('button', {type: 'button', onclick: () => { S.sort = cur && !key.startsWith('-') ? '-' + k : k; S.page = 1; writeHash(); queue(); }}, h) : h));
    }
    t.append(el('thead', null, tr));
    const tb = el('tbody');
    for (const r of slice) {
      tb.append(el('tr', null,
        el('td', null, entLink(r), el('div', {class: 'ent-sub'}, el('span', {class: 'cf'}, r.cf), ' ', terr(r))),
        el('td', null, outcomeChip(r), whyBlock(r)),
        el('td', {title: P.dims.category[r.cat].raw || ''}, P.dims.category[r.cat].label),
        el('td', null, badge(r.conf)), el('td', null, siteBlock(r)), el('td', null, changeChip(r))));
    }
    t.append(tb); box.append(t);
  } else {
    const ol = el('ol', {class: 'cards'});
    for (const r of slice) ol.append(el('li', null, el('article', null, entLink(r),
      el('div', {class: 'ent-sub'}, el('span', {class: 'cf'}, r.cf), ' ', terr(r)),
      el('div', {class: 'row2'}, outcomeChip(r), ' ', badge(r.conf), ' ', changeChip(r)), whyBlock(r),
      el('div', {class: 'row2'}, P.dims.category[r.cat].label), siteBlock(r))));
    box.append(ol);
  }
  const pg = $('#pager'); pg.textContent = '';
  const go = p => { S.page = Math.min(pages, Math.max(1, p)); writeHash(); queue(); $('#results-head').scrollIntoView(); };
  pg.append(el('button', {type: 'button', class: 'btn', disabled: S.page <= 1, onclick: () => go(S.page - 1)}, '‹ Precedente'),
    el('span', null, `Pagina ${S.page} di ${pages}`),
    el('button', {type: 'button', class: 'btn', disabled: S.page >= pages, onclick: () => go(S.page + 1)}, 'Successiva ›'),
    el('label', {class: 'small muted'}, 'Vai a ', el('input', {type: 'number', min: 1, max: pages, value: S.page, onchange: e => go(+e.target.value)})));
}

// disegno in due tempi: subito conteggi, elenco e filtri; i grafici dopo (la digitazione resta fluida sul telefono)
function render() {
  compute();
  renderBar(); renderSummary(); renderList(); renderPanel();
  if ($('#q') !== document.activeElement) $('#q').value = S.q;
  clearTimeout(chartsTimer);
  chartsTimer = setTimeout(renderCharts, 0);
}

/* --- ricerca con suggerimenti (combobox ARIA 1.2) ---------------------------------------------------- */
let sugItems = [], sugActive = -1;
function buildSuggest() {
  const q = $('#q').value.trim(); const ul = $('#suggest');
  ul.textContent = ''; sugItems = []; sugActive = -1;
  if (q.length < 2) { ul.hidden = true; $('#q').setAttribute('aria-expanded', 'false'); return; }
  // `result` è già filtrato dalla stessa ricerca (stesse regole: inizio parola, abbreviazioni, codici IPA)
  const ts = terms(q);
  const rows = result.slice(0, 4000).map(r => [score(r, ts, q), r]).sort((a, b) => b[0] - a[0] || cmpName(a[1], b[1]))
    .slice(0, 4).map(x => x[1]);
  const facets = [];
  const nq = norm(q), low = q.toLowerCase();
  const starts = name => (' ' + norm(name)).includes(' ' + nq);
  const tryDim = (d, list) => { for (const [v, name, sub] of list) if (starts(name)) facets.push({d, v, name, sub, n: tot(counts[d].get(v))}); };
  // enti di riferimento: per nome, oppure per codice IPA esatto (si mostra il nome dell'ente, il codice accanto)
  const pd = P.dims.parent;
  tryDim('parent', pd.map((p, i) => [i, p.name || p.cf, p.ipa ? 'IPA ' + p.ipa : 'CF ' + p.cf]));
  pd.forEach((p, i) => { if (p.ipa && p.ipa.toLowerCase() === low) facets.push({d: 'parent', v: i, name: p.name || p.cf, sub: 'IPA ' + p.ipa, n: tot(counts.parent.get(i)), exact: true}); });
  tryDim('branch', P.dims.branch.map(b => [b.code, b.label]));
  tryDim('region', P.dims.region.map((g, i) => [i, g.label]));
  tryDim('province', P.dims.province.map((g, i) => [i, g.label]));
  tryDim('municipality', P.dims.municipality.map((g, i) => [i, g]));
  tryDim('category', P.dims.category.map((g, i) => [i, g.label]));
  tryDim('rule', P.dims.rule.map((g, i) => [i, g.label]));
  const fs = facets.filter((x, i, a) => a.findIndex(y => y.d === x.d && y.v === x.v) === i)
    .sort((a, b) => (b.exact ? 1 : 0) - (a.exact ? 1 : 0) || b.n - a.n).slice(0, 4);
  if (rows.length) { ul.append(el('li', {class: 'grp', role: 'presentation'}, 'Apri la scheda')); }
  for (const r of rows) {
    const id = 'sg' + sugItems.length; sugItems.push({kind: 'row', r});
    ul.append(el('li', {id, role: 'option', 'aria-selected': 'false', onmousedown: e => { e.preventDefault(); chooseSug(sugItems.findIndex(s => s.r === r)); }},
      el('span', null, r.name || r.cf, el('span', {class: 'code'}, ' ' + r.cf)), outcomeChip(r)));
  }
  if (fs.length) ul.append(el('li', {class: 'grp', role: 'presentation'}, 'Filtra per'));
  for (const f of fs) {
    const id = 'sg' + sugItems.length; const k = sugItems.length; sugItems.push({kind: 'facet', f});
    ul.append(el('li', {id, role: 'option', 'aria-selected': 'false', onmousedown: e => { e.preventDefault(); chooseSug(k); }},
      el('span', null, `${DIM[f.d].label}: `, el('b', null, f.name), f.sub ? el('span', {class: 'code'}, ' ' + f.sub) : null),
      el('span', {class: 'n'}, fmt(f.n))));
  }
  const has = sugItems.length > 0;
  ul.hidden = !has; $('#q').setAttribute('aria-expanded', has ? 'true' : 'false');
}
function moveSug(k) {
  const opts = $$('#suggest li[role=option]'); if (!opts.length) return;
  sugActive = (k + opts.length) % opts.length;
  opts.forEach((o, i) => o.setAttribute('aria-selected', i === sugActive ? 'true' : 'false'));
  $('#q').setAttribute('aria-activedescendant', opts[sugActive].id);
  opts[sugActive].scrollIntoView({block: 'nearest'});
}
function closeSug() { $('#suggest').hidden = true; $('#q').setAttribute('aria-expanded', 'false'); $('#q').removeAttribute('aria-activedescendant'); }
function chooseSug(k) {
  const s = sugItems[k]; closeSug(); if (!s) return;
  if (s.kind === 'row') openEntity(s.r.cf, true);
  else { S.q = ''; $('#q').value = ''; setFilter(s.f.d, s.f.v, true); }
}

/* --- scheda dell'ente ------------------------------------------------------------------------------- */
let lastFocus = null;
function loadDetails() {
  if (!detailsP) detailsP = fetch('data/details.json').then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(d => { details = d; return d; }).catch(() => { details = {}; return details; });
  return detailsP;
}
function prov(col) {
  const p = P.provenance[col]; if (!p) return null;
  const names = p.sources.map(id => (P.dims.source.find(s => s.id === id) || {short: id}).short || id).join(', ');
  return names ? el('span', {class: 'prov', title: p.derivation}, names) : null;
}
function kv(pairs) {
  const dl = el('dl', {class: 'kv'});
  for (const [k, v, col] of pairs) { if (v == null || v === '' || (Array.isArray(v) && !v.length)) continue; dl.append(el('dt', null, k), el('dd', null, v, col ? prov(col) : null)); }
  return dl;
}
function fbtn(text, d, v) {
  return el('button', {type: 'button', class: 'fbtn', title: 'Filtra l\'elenco per ' + text, onclick: () => {
    closeEntity(); S.f = {}; S.q = ''; setFilter(d, v, true); $('#results-head').scrollIntoView(); }}, text);
}
function openEntity(cf, push) {
  const r = R.find(x => x.cf === cf); if (!r) return;
  S.entity = cf; if (push) writeHash(true);
  const dlg = $('#entity-dialog'); const body = $('.dlg-body', dlg);
  if (!dlg.open) lastFocus = document.activeElement;
  $('#dlg-title').textContent = r.name || 'Denominazione non disponibile';
  body.textContent = '';
  const dm = P.dims, rs = dm.reason[r.reason], rule = dm.rule[r.rule];
  const copyBtn = el('button', {type: 'button', class: 'btn small', onclick: e => { navigator.clipboard && navigator.clipboard.writeText(r.cf).then(() => { e.target.textContent = 'copiato'; }); }}, 'copia');
  body.append(el('section', null, el('p', null, el('span', {class: 'cf'}, 'CF ' + r.cf), ' ', copyBtn, ' ', outcomeChip(r), ' ', badge(r.conf), ' ', changeChip(r)),
    el('p', {class: 'small muted'}, P.run.legal_note)));
  const ev = el('div', {class: 'ev'}, 'caricamento dell\'evidenza…');
  const others = (r.other || []).map(i => dm.reason[i].label).join(', ');
  const ruleSrc = el('ul', {class: 'small'});
  for (const si of rule.sources) {
    const s = dm.source[si];
    ruleSrc.append(el('li', null, s.name, ' ', s.url && safeUrl(s.url) ? ext(s.url, '↗') : null, s.downloaded ? ` · ${s.downloaded}` : '',
      s.sha256 ? el('span', {class: 'sha', title: s.sha256}, ` · sha256 ${s.sha256.slice(0, 12)}…`) : null));
  }
  const sec2 = el('section', null, el('h3', null, 'Esito e motivo'),
    el('p', null, el('b', null, rs.label)), el('p', {class: 'small'}, rs.explanation),
    kv([['Base per la trasparenza', rs.transparency_basis], ['Base per l\'iscrizione in IPA', r.ipabasis >= 0 ? dm.ipa_basis[r.ipabasis] : (r.outcome === 'included' ? 'da verificare' : '')],
      ['Altri motivi che valgono', others], ['Regola', el('span', null, rule.label + ' ', el('span', {class: 'code'}, rule.id))]]),
    el('p', {class: 'small'}, rule.text), el('p', {class: 'small muted'}, 'Fonti della regola:'), ruleSrc,
    rule.decision ? el('p', {class: 'small'}, ext(P.links.repo + '/blob/main/' + rule.decision, 'Decisione ↗')) : null,
    el('p', {class: 'small muted'}, 'Prova per riga:'), ev);
  if (r.changed !== 'no') {
    const prev = r.prev >= 0 ? dm.reason[r.prev] : null;
    sec2.append(el('p', {class: 'small'}, prev ? `Nel run 0.4 (metodo 0.4): ${prev.label} — ${prev.outcome === 'included' ? 'inclusa' : 'non inclusa'}.` : 'Assente nel run 0.4.'));
  }
  body.append(sec2);
  if (r.parent >= 0) {
    const p = dm.parent[r.parent];
    body.append(el('section', null, el('h3', null, 'Ente di riferimento'),
      kv([['Ente', p.name || p.cf, 'parent_name'], ['Codice IPA', p.ipa], ['Codice fiscale', p.cf],
        ['Legame', r.rel >= 0 ? dm.relation[r.rel].label : '', 'parent_relation'],
        ['Come è stato riconosciuto', r.match >= 0 ? dm.office_match[r.match].label : '', 'office_match'],
        ['Autonomia', r.auto >= 0 ? dm.autonomy[r.auto].label : '', 'autonomy'],
        ['Base dell\'autonomia', r.autobasis >= 0 ? dm.autonomy_basis[r.autobasis] : '', 'autonomy_basis']]),
      el('p', null, el('button', {type: 'button', class: 'btn small', onclick: () => { closeEntity(); S.f = {}; S.q = ''; setFilter('parent', r.parent, true); $('#explore').scrollIntoView(); }}, 'Tutte le organizzazioni di questo ente'), ' ',
        p.row >= 0 ? el('button', {type: 'button', class: 'btn small', onclick: () => openEntity(R[p.row].cf, true)}, 'Apri la scheda dell\'ente') : null)));
  }
  body.append(el('section', null, el('h3', null, 'Anagrafica'),
    kv([['Categoria', el('span', null, fbtn(dm.category[r.cat].label, 'category', r.cat), el('span', {class: 'small muted'}, ' ' + (dm.category[r.cat].raw || ''))), 'category_source'],
      ['Stato giuridico', r.legal >= 0 ? dm.legal_status[r.legal] : '', 'legal_status'],
      ['In liquidazione o procedura concorsuale', r.liq ? 'sì' : '', 'in_liquidation'],
      ['Codice AUSA', r.ausa, 'ausa_code'],
      ['Regione', r.region >= 0 ? fbtn(dm.region[r.region].label, 'region', r.region) : '', 'region'],
      ['Provincia', r.prov >= 0 ? fbtn(dm.province[r.prov].label, 'province', r.prov) : '', 'province'],
      ['Comune', r.mun >= 0 ? fbtn(dm.municipality[r.mun], 'municipality', r.mun) : '', 'municipality'],
      ['Segnalazioni', r.flags.length ? r.flags.map(f => dm.flag[f].label).join('; ') : '', 'flags']])));
  if (r.share != null || r.mefctl >= 0 || r.ctrl >= 0) body.append(el('section', null, el('h3', null, 'Controllo pubblico (censimento MEF 2023)'),
    kv([['Quota pubblica diretta', r.share != null ? fmt(r.share) + '%' : '', 'mef_public_share'],
      ['Tipo di controllo dichiarato', r.mefctl >= 0 ? dm.mef_control_type[r.mefctl] : '', 'mef_control_type'],
      ['Verifica sul sito', r.ctrl >= 0 ? dm.control_check[r.ctrl].label : '', 'control_check']])));
  body.append(el('section', null, el('h3', null, 'Sito e Amministrazione trasparente'),
    kv([['Sito', r.web ? el('span', null, ext(r.web), ' ', r.webconf >= 0 ? badge(dm.confidence.findIndex(c => c.code === dm.website_confidence[r.webconf])) : null) : '', 'website'],
      ['Verifica del sito', r.webchk >= 0 ? dm.website_check[r.webchk].label : '', 'website_check'],
      ['Sezione AT', r.at ? ext(r.at) : '', 'at_section_url'],
      ['Fonte della sezione', r.atsrc >= 0 ? dm.at_source[r.atsrc].label : '', 'at_section_source']]),
    el('p', {class: 'small muted'}, 'Sito e sezione AT mancanti non vogliono dire che non esistano: le nostre fonti non li hanno trovati.')));
  const provT = el('table', {class: 'plain'}, el('thead', null, el('tr', null, el('th', null, 'campo'), el('th', null, 'fonti'), el('th', null, 'come si ricava'))));
  const ptb = el('tbody');
  for (const [c, p] of Object.entries(P.provenance)) ptb.append(el('tr', null, el('td', {class: 'code'}, c), el('td', null, p.sources.join(', ')), el('td', null, p.derivation)));
  provT.append(ptb);
  body.append(el('section', null, el('details', null, el('summary', null, 'Provenienza dei campi'), provT)));
  const same = r.parent >= 0 ? R.filter(x => x.parent === r.parent && x !== r).slice(0, 5) : R.filter(x => x.mun === r.mun && x.mun >= 0 && x !== r).slice(0, 5);
  body.append(el('section', null, el('h3', null, 'Altro'),
    el('p', null, el('button', {type: 'button', class: 'btn small', onclick: e => { navigator.clipboard && navigator.clipboard.writeText(viewUrl()).then(() => { e.target.textContent = 'link copiato'; }); }}, 'Copia il link a questa scheda'), ' ',
      el('button', {type: 'button', class: 'btn small', onclick: () => download(`${r.cf}.json`, JSON.stringify(rowObject(r), null, 1), 'application/json')}, 'Scarica la riga (JSON)')),
    same.length ? el('p', {class: 'small muted'}, r.parent >= 0 ? 'Altre organizzazioni dello stesso ente:' : 'Altre organizzazioni dello stesso comune:') : null,
    same.length ? el('ul', {class: 'small'}, same.map(x => el('li', null, el('a', {href: '#entity=' + x.cf, onclick: e => { e.preventDefault(); openEntity(x.cf, true); }}, x.name || x.cf)))) : null));
  loadDetails().then(d => { ev.textContent = (d && d[r.cf]) || 'nessuna evidenza oltre al motivo (regola di base del metodo)'; });
  if (!dlg.open) { dlg.showModal(); document.body.style.overflow = 'hidden'; }
  $('#dlg-title').focus();
}
function closeEntity() {
  const dlg = $('#entity-dialog'); if (dlg.open) dlg.close();
}
function onDialogClose() {
  document.body.style.overflow = '';
  if (S.entity) { S.entity = null; writeHash(); }
  if (lastFocus && lastFocus.focus) lastFocus.focus();
}

/* --- scaricabili -------------------------------------------------------------------------------------- */
function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], {type}));
  const a = el('a', {href: url, download: name}); document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
function rowObject(r) {
  const dm = P.dims; const p = r.parent >= 0 ? dm.parent[r.parent] : null; const rs = dm.reason[r.reason];
  return {cf: r.cf, name: r.name, category_source: dm.category[r.cat].raw || '', region: r.region >= 0 ? dm.region[r.region].label : '',
    municipality: r.mun >= 0 ? dm.municipality[r.mun] : '', province: r.prov >= 0 ? dm.province[r.prov].label : '',
    included: r.outcome === 'included', reason: rs.code, other_reasons: (r.other || []).map(i => dm.reason[i].code).join(';'),
    confidence: dm.confidence[r.conf].code, transparency_basis: rs.transparency_basis, ipa_basis: r.ipabasis >= 0 ? dm.ipa_basis[r.ipabasis] : '',
    legal_status: r.legal >= 0 ? dm.legal_status[r.legal] : '', in_liquidation: !!r.liq, mef_public_share: r.share == null ? '' : String(r.share),
    mef_control_type: r.mefctl >= 0 ? dm.mef_control_type[r.mefctl] : '', control_check: r.ctrl >= 0 ? dm.control_check[r.ctrl].code : '',
    website: r.web, website_confidence: r.webconf >= 0 ? dm.website_confidence[r.webconf] : '', website_check: r.webchk >= 0 ? dm.website_check[r.webchk].code : '',
    at_section_url: r.at, at_section_source: r.atsrc >= 0 ? dm.at_source[r.atsrc].code : '', at_section_confidence: r.atconf >= 0 ? dm.confidence[r.atconf].code : '',
    ausa_code: r.ausa, parent_ipa_code: p ? p.ipa : '', parent_cf: p ? p.cf : '', parent_name: p ? p.name : '',
    office_match: r.match >= 0 ? dm.office_match[r.match].code : '', autonomy: r.auto >= 0 ? dm.autonomy[r.auto].code : '',
    autonomy_basis: r.autobasis >= 0 ? dm.autonomy_basis[r.autobasis] : '', rule_id: dm.rule[r.rule].id,
    rule_evidence: details ? details[r.cf] || '' : '', parent_relation: r.rel >= 0 ? dm.relation[r.rel].code : '',
    flags: r.flags.map(f => dm.flag[f].code).join(';')};
}
function csvCell(v) { v = v === true ? 'true' : v === false ? 'false' : String(v == null ? '' : v); return /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }
function downloadView(kind) {
  loadDetails().then(() => {
    const rows = sorted().map(rowObject); const name = `${P.run.run_id}-vista.${kind}`;
    if (kind === 'json') download(name, JSON.stringify(rows, null, 1), 'application/json');
    else download(name, [P.run.csv_columns.join(','), ...rows.map(o => P.run.csv_columns.map(c => csvCell(o[c])).join(','))].join('\n') + '\n', 'text/csv');
  });
}
function verify(btn) {
  const out = btn.nextElementSibling; out.textContent = 'verifica in corso…';
  if (!(window.crypto && crypto.subtle)) { out.textContent = 'il browser non permette la verifica (serve HTTPS)'; return; }
  fetch('data/' + btn.dataset.verify).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
    .then(b => crypto.subtle.digest('SHA-256', b)).then(h => {
      const hex = Array.from(new Uint8Array(h)).map(x => x.toString(16).padStart(2, '0')).join('');
      out.textContent = hex === btn.dataset.sha ? '✓ corrisponde al manifest' : '✗ non corrisponde (' + hex.slice(0, 12) + '…)';
    }).catch(e => { out.textContent = 'verifica non riuscita: ' + e.message; });
}

/* --- tooltip ------------------------------------------------------------------------------------------ */
function tipShow(t, x, y) {
  const tt = $('#tooltip'); const spec = tips[+t.dataset.tt]; if (!spec) return;
  tt.textContent = '';
  tt.append(el('div', null, el('b', null, orgs(spec.total))), el('div', {class: 'muted'}, spec.title));
  for (const [l, n, v] of spec.parts) tt.append(el('div', {class: 'r'}, el('i', {style: `background:var(${v})`}), `${l} ${fmt(n)}` + (spec.total ? ` (${Math.round(n / spec.total * 100)}%)` : '')));
  tt.hidden = false;
  const w = tt.offsetWidth, h = tt.offsetHeight;
  tt.style.left = Math.max(8, Math.min(innerWidth - w - 8, x + 14)) + 'px';
  tt.style.top = Math.max(8, Math.min(innerHeight - h - 8, y + 14)) + 'px';
}
function tipHide() { $('#tooltip').hidden = true; }

/* --- avvio -------------------------------------------------------------------------------------------- */
function applyLink(spec) {
  const p = new URLSearchParams(spec); S.q = ''; S.f = {}; S.page = 1; $('#q').value = '';
  for (const [d, v] of p) if (DIM[d]) for (const c of v.split(',')) { const x = DIM[d].fromCode(c); if (x !== undefined) (S.f[d] || (S.f[d] = new Set())).add(x); }
  writeHash(); queue(); $('#explore').scrollIntoView();
}
function wire() {
  const q = $('#q');
  // attesa di 150 ms tra un tasto e l'altro prima del ricalcolo; poi elenco e conteggi subito, grafici dopo
  q.addEventListener('input', () => {
    clearTimeout(qTimer);
    qTimer = setTimeout(() => { S.q = q.value; S.page = 1; writeHash(); render(); buildSuggest(); }, 150);
  });
  q.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown') { e.preventDefault(); moveSug(sugActive + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); moveSug(sugActive - 1); }
    else if (e.key === 'Escape') closeSug();
    else if (e.key === 'Enter') {
      if (sugActive >= 0) { e.preventDefault(); const opt = $$('#suggest li[role=option]')[sugActive]; chooseSug(+opt.id.slice(2)); }
      else {
        if (S.q !== q.value) { clearTimeout(qTimer); S.q = q.value; S.page = 1; writeHash(); render(); }
        const v = q.value.trim().toUpperCase(); const hit = R.find(r => r.cf === v); closeSug(); if (hit) openEntity(hit.cf, true);
      }
    }
  });
  q.addEventListener('blur', () => setTimeout(closeSug, 150));
  // sul telefono la ricerca sale in cima allo schermo: i suggerimenti restano visibili sotto
  q.addEventListener('focus', () => { if (matchMedia('(max-width:760px)').matches) { const t = $('#filter-bar').getBoundingClientRect().top; if (t > 1) scrollTo({top: scrollY + t}); } });
  for (const b of $$('#outcome-seg button')) b.addEventListener('click', () => {
    const o = b.dataset.o; if (o === 'all') delete S.f.outcome; else S.f.outcome = new Set([o]); S.page = 1; writeHash(); queue(); });
  $('#outcome-seg').addEventListener('keydown', e => {      // gruppo radio: frecce per scegliere, Home e Fine
    const bs = $$('#outcome-seg button'); const k = bs.indexOf(document.activeElement); if (k < 0) return;
    const to = {ArrowRight: k + 1, ArrowDown: k + 1, ArrowLeft: k - 1, ArrowUp: k - 1, Home: 0, End: bs.length - 1}[e.key];
    if (to === undefined) return;
    e.preventDefault(); const b = bs[(to + bs.length) % bs.length]; b.focus(); b.click();
  });
  $('#facet-btn').addEventListener('click', () => togglePanel());
  $('#sort').addEventListener('change', e => { S.sort = e.target.value; S.page = 1; writeHash(); queue(); });
  $('#size').addEventListener('change', e => { S.size = +e.target.value; S.page = 1; writeHash(); queue(); });
  $('#dl-view').addEventListener('change', e => { if (e.target.value) downloadView(e.target.value); e.target.value = ''; });
  for (const a of $$('[data-apply]')) a.addEventListener('click', e => { e.preventDefault(); applyLink(a.dataset.apply); });
  for (const b of $$('[data-verify]')) b.addEventListener('click', () => verify(b));
  $('#copy-view').addEventListener('click', e => { navigator.clipboard && navigator.clipboard.writeText(viewUrl()).then(() => { e.target.textContent = 'link copiato'; }); });
  // ancore interne (indice, «Elenco ↓», «Salta all'elenco», regole, fonti): si scorre alla sezione senza toccare
  // l'hash, che porta lo stato della vista (filtri e ricerca restano nel link)
  document.addEventListener('click', e => {
    const a = e.target.closest && e.target.closest('a[href^="#"]');
    if (!a || a.hasAttribute('data-apply') || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey) return;
    const id = decodeURIComponent(a.getAttribute('href').slice(1)); if (!id || id.includes('=')) return;
    const t = document.getElementById(id); if (!t) return;
    e.preventDefault();
    const d = t.closest('details'); if (d && !d.open) d.open = true;
    t.scrollIntoView({block: 'start'});
    if (!t.hasAttribute('tabindex') && !/^(A|BUTTON|INPUT|SELECT|TEXTAREA)$/.test(t.tagName)) t.setAttribute('tabindex', '-1');
    t.focus({preventScroll: true});
  });
  for (const b of $$('[data-copy]')) b.addEventListener('click', () => { navigator.clipboard && navigator.clipboard.writeText(b.dataset.copy).then(() => { b.textContent = 'copiato'; }); });
  const dlg = $('#entity-dialog'); dlg.addEventListener('close', onDialogClose);
  $('.dlg-close').addEventListener('click', closeEntity);
  window.addEventListener('popstate', () => { const prevE = S.entity; hashToState(location.hash); if (S.entity) openEntity(S.entity, false); else if (prevE) closeEntity(); queue(); });
  document.addEventListener('pointerover', e => { const t = e.target.closest && e.target.closest('[data-tt]'); if (t && e.pointerType !== 'touch') tipShow(t, e.clientX, e.clientY); });
  document.addEventListener('pointermove', e => { const t = e.target.closest && e.target.closest('[data-tt]'); if (t && e.pointerType !== 'touch') tipShow(t, e.clientX, e.clientY); else tipHide(); });
  document.addEventListener('focusin', e => { const t = e.target.closest && e.target.closest('[data-tt]'); if (t && t.matches(':focus-visible')) { const b = t.getBoundingClientRect(); tipShow(t, b.left, b.bottom); } else tipHide(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') { tipHide(); if (panelOpen) togglePanel(false); } });
  let wasWide = matchMedia('(min-width:761px)').matches;
  matchMedia('(min-width:761px)').addEventListener('change', e => { if (e.matches !== wasWide) { wasWide = e.matches; queue(); } });
  const th = $('#theme');
  try { const t = localStorage.getItem('iex-theme'); if (t) { th.value = t; if (t !== 'auto') document.documentElement.dataset.theme = t; } } catch (e) { /* niente */ }
  th.addEventListener('change', () => { const t = th.value; if (t === 'auto') delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = t; try { localStorage.setItem('iex-theme', t); } catch (e) { /* niente */ } });
}
function start() {
  fetch('data/page.json').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(d => {
    P = d; defDims(); decode();
    const dropped = hashToState(location.hash);
    $('#explore-loading').hidden = true; $('#explore-body').hidden = false;
    for (const x of $$('#filter-bar [disabled], #outcome-seg [disabled]')) x.disabled = false;
    if (dropped) $('#notice').textContent = `${dropped} filtr${dropped === 1 ? 'o' : 'i'} del link non esist${dropped === 1 ? 'e' : 'ono'} più in questo run.`;
    wire(); render();
    if (S.entity) openEntity(S.entity, false);
  }).catch(e => { $('#explore-loading').textContent = `Elenco non disponibile (${e.message}). I dati sono scaricabili più in basso, nella sezione «Dati e riproduzione».`; });
}
start();
})();
