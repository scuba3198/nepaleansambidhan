// The page. Everything shown is built with createElement and text nodes: no innerHTML, no eval, no inline handlers, so nothing a reader types
// (a bill, a search, the address) can become markup. tools/test_site.mjs checks that with hostile input. No network call except the site's own files.
import { newLaw, checkBill, unitOf, identOf, EDITION } from './engine.js';

const NDIG = '०१२३४५६७८९';
const nd = (n) => String(n).replace(/[0-9]/g, (d) => NDIG[d]);
const enc = new TextEncoder(), dec = new TextDecoder();
const SAFE_HREF = /^(?:#\/[A-Za-z0-9:._\-\/?=%]*|review\/[A-Za-z0-9._\-\/]+|https:\/\/[^\s"'<>]+)$/;
const SAFE_ATTR = /^(?:class|id|lang|href|type|role|rows|for|name|placeholder|tabindex|rel|open|aria-[a-z]+|spellcheck|autocomplete|autocapitalize|autocorrect|enterkeyhint|inputmode|dir)$/;

/** The only way elements are made. Tag and attribute names are the page's own; every string a reader supplies goes in as a text node. */
export function makeH(doc) {
  return function h(tag, attrs, ...kids) {
    const e = doc.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === 'href') { if (!SAFE_HREF.test(v)) throw new Error('unsafe address'); e.setAttribute('href', v); }
      else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
      else if (k === 'value') e.value = v;
      else if (SAFE_ATTR.test(k)) e.setAttribute(k, v === true ? '' : String(v));
      else throw new Error('unknown attribute ' + k);
    }
    for (const c of kids.flat(Infinity)) {
      if (c === null || c === undefined || c === false) continue;
      e.append(typeof c === 'object' ? c : doc.createTextNode(String(c)));
    }
    return e;
  };
}

const EXAMPLES = [
  ['Fifteen days instead of one month (breaks one test)', 'bill BillA "संविधान (तेस्रो संशोधन) विधेयक, २०८२ (नमूना)" at 20820101 where\n  clause "२" in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"'],
  ['Touches an open finding (Article 297)', 'bill BillB "संविधान (चौथो संशोधन) विधेयक, २०८२ (नमूना)" at 20820101 where\n  clause "२" in a297 replace "अर्का" with "अर्को"'],
  ['Removes the right to life from the Article 273(10) list', 'bill BillC "संविधान (पाँचौँ संशोधन) विधेयक, २०८२ (नमूना: परीक्षा तोड्ने)" at 20820101 where\n  clause "२" in a273 replace "तर धारा १६, धारा १७ को उपधारा (२) को खण्ड (ग) र (घ), " with "तर "'],
  ['Creates an article, adds to it, strikes words', 'bill BillD "संविधान (छैटौँ संशोधन) विधेयक, २०८२ (नमूना)" at 20820101 where\n  clause "१" create a273A "थप व्यवस्था" "(१) यो एउटा नमूना धारा हो ।"\n  clause "२" in a273A add " (२) यो दोस्रो उपधारा हो ।"\n  clause "३" in a273 strike "तर धारा १६, "'],
  ['Refused: words that are not there', 'bill BillE "wrong words" at 20820101 where\n  clause "७" in a273 replace "एक महीनाभित्री" with "पन्ध्र दिनभित्र"'],
];
const STAGE = { amd1: 'First amendment (2072-11-16)', amd2: 'Second amendment (2077-03-04)', print1: 'Printing difference (first copy)', print2: 'Printing difference (second copy)', print3: 'Printing difference (2081 text)' };
const bsDay = (d) => `${String(d).slice(0, 4)}-${String(d).slice(4, 6)}-${String(d).slice(6)} BS`;

export function createApp(doc, env) {
  const h = makeH(doc);
  const main = env.main;
  const S = { index: null, indexP: null, text: null, textP: null, hist: null, law: null, map: null, mapP: null };
  let dir = 'a', view = 0, stopHero = () => {}; // dir: which home page prototype is shown (a or b); view: counts the pages drawn, so a late drawing can tell it is stale
  const getJson = async (name) => { const r = await env.fetch(name); if (!r.ok) throw new Error(`${name}: ${r.status}`); return r.json(); };
  const ensureIndex = () => (S.indexP ??= getJson('index.json').then((x) => (S.index = x), (e) => { S.indexP = null; throw e; }));
  const loadText = () => (S.textP ??= ensureIndex().then(() => getJson('text.json')).then((t) => { S.text = t; S.law = newLaw({ text: t, order: S.index.order, groups: S.index.groups, tests: S.index.tests }); return t; }, (e) => { S.textP = null; throw e; }));
  const ensureMap = () => (S.mapP ??= getJson('map.json').then((x) => (S.map = x), (e) => { S.mapP = null; throw e; }));
  const loadHist = () => (S.hist ? Promise.resolve(S.hist) : getJson('history.json').then((x) => (S.hist = x)));

  const label = (id) => (id === 'preamble' ? 'प्रस्तावना' : id.startsWith('art:') ? `धारा ${nd(id.slice(4))}` : `अनुसूची ${nd(id.slice(4))}`);
  const labelEn = (id) => (id === 'preamble' ? 'Preamble' : id.startsWith('art:') ? `Article ${id.slice(4)}` : `Schedule ${id.slice(4)}`);
  const link = (id) => h('a', { href: `#/u/${id}` }, labelEn(id));

  function show(title, ...kids) {
    stopHero(); view++;
    const t = h('h1', { tabindex: '-1', lang: /^[\u0900-\u097F\s]+$/.test(title) ? 'ne' : null }, title);
    main.replaceChildren(t, ...kids.flat(Infinity).filter((k) => k !== null && k !== undefined && k !== false));
    doc.title = title === 'नेपालको संविधान' ? title : `${title} · नेपालको संविधान`;
    if (env.setView) env.setView({ dir, home: title === 'नेपालको संविधान' });
    env.afterShow(t);
  }

  // ---- reading ----
  const DIRS = { a: ['नक्सा', 'Map', 'map'], b: ['जाल', 'Web', 'web'] };
  async function home(qs = '') {
    const want = new URLSearchParams(qs).get('d');
    if (want === 'a' || want === 'b') dir = want;
    let map = null; try { map = await ensureMap(); } catch { map = null; }
    const ix = S.index, byPart = new Map(), kind = DIRS[dir][2];
    for (const id of ix.order) if (id.startsWith('art:')) { const p = ix.meta[id].part; (byPart.get(p) ?? byPart.set(p, []).get(p)).push(id); }
    const nArt = ix.order.filter((id) => id.startsWith('art:')).length, nFind = ix.findings.length, fUnits = [...new Set(ix.findings.map((f) => f.unit))];
    const idsOf = (id) => ix.findings.filter((f) => f.unit === id).map((f) => f.id).join(', ');
    const lit = map ? ix.order.filter((id) => map.amd.includes(id) || fUnits.includes(id)) : [];
    const ne = (t) => h('span', { class: 'ne', lang: 'ne' }, t);
    const caption = h('p', { class: 'cap' });
    const describe = (u) => {
      if (!u) return [kind === 'map' ? 'Point at a tile, or tap it, to read what it is. A tile is as large as its text.' : 'Point at a dot, or tap it, to see the units it names and the units that name it.'];
      const m = ix.meta[u.id], out = [h('b', null, `${labelEn(u.id)} · `), ne(m.title), ` · ${u.len} characters`];
      if (u.amd) out.push(' · amended');
      else if (u.diff) out.push(' · wording differs between printings');
      if (kind === 'web') out.push(` · names ${u.cites.length}, named by ${u.citedBy.length}`);
      if (u.finds.length) out.push(' · ', h('b', null, `open finding ${u.finds.join(', ')}`), ' (agent-read, not human-verified; not a proved error)');
      out.push(' · ', h('a', { href: `#/u/${u.id}` }, `Open ${labelEn(u.id)}`));
      return out;
    };
    caption.append(...describe(null).map((x) => (typeof x === 'string' ? doc.createTextNode(x) : x)));
    const canvas = h('canvas', { class: 'viz', role: 'img', 'aria-label': map
      ? (kind === 'map' ? `Map of all ${ix.order.length} units of the Constitution: each tile is as large as its text. ${map.amd.length} units changed by an amendment are gold; ${fUnits.length} units with open findings have a red ring. The same units are listed below the map.`
        : `Web of all ${ix.order.length} units of the Constitution on a ring. ${map.refs.length} lines join a unit to a unit it names. ${map.amd.length} units changed by an amendment are gold; ${fUnits.length} units with open findings have a red ring. The same units are listed below.`) : 'Not drawn' });
    const sw = h('div', { class: 'switch', role: 'group', 'aria-label': 'Home page direction (prototype)' }, h('span', { class: 'small muted' }, 'Prototype'),
      Object.entries(DIRS).map(([k, [n, en]]) => h('a', { href: `#/?d=${k}`, 'aria-current': k === dir ? 'true' : null }, k.toUpperCase(), ' ', ne(n), ' ', en)));
    const legend = map && h('ul', { class: 'plain legend' },
      h('li', null, h('span', { class: 'sw plain' }), 'Text of the 2081 printing'),
      h('li', null, h('span', { class: 'sw diff' }), `${map.print.length} units whose wording differs between printings`),
      h('li', null, h('span', { class: 'sw amd' }), `${map.amd.length} units changed by Amendment 1 or 2`),
      h('li', null, h('span', { class: 'sw open' }), `${nFind} open findings in ${fUnits.length} units, agent-read, not human-verified`),
      kind === 'web' ? h('li', null, h('span', { class: 'sw line' }), ne('धारा N'), ` references: ${map.refs.length} lines`) : null);
    const cited = map && kind === 'web' ? [...map.refs.reduce((m, [, b, n]) => m.set(b, (m.get(b) || 0) + n), new Map())].sort((x, y) => y[1] - x[1]).slice(0, 5) : [];
    show('नेपालको संविधान',
      h('p', { class: 'lede' }, kind === 'map'
        ? ['Every unit of the 2081 text as a tile, as large as its words. ', map ? `${map.amd.length} are lit gold where an amendment changed them. ${fUnits.length} carry a red ring: ${nFind} places that are still open.` : '']
        : ['Every unit is a dot on a ring, and a line joins it to each unit it names as ', ne('धारा N'), '. ', map ? `Gold dots were changed by an amendment. Red rings are the ${nFind} open findings.` : '']),
      sw,
      map ? h('div', { class: `viz-wrap viz-${kind}` }, canvas, kind === 'web' ? h('div', { class: 'center', 'aria-hidden': 'true' }, h('span', { class: 'big ne', lang: 'ne' }, nd(nArt)), h('span', { class: 'small' }, 'articles')) : null) : null,
      map ? caption : null, legend,
      lit.length ? h('section', { class: 'litbox' }, h('h2', null, 'What is lit'),
        h('ul', { class: 'plain parts' }, lit.map((id) => h('li', null, h('a', { href: `#/u/${id}` }, h('span', { class: 'n ne', lang: 'ne' }, label(id)), ne(ix.meta[id].title),
          h('span', { class: 'small' }, map.amd.includes(id) ? h('span', { class: 'chip amd' }, 'amended') : null, fUnits.includes(id) ? [h('span', { class: 'chip' }, `open ${idsOf(id)}`), h('span', { class: 'chip' }, 'agent-read')] : null)))))) : null,
      cited.length ? h('section', null, h('h2', null, 'Most named'), h('p', { class: 'muted small' }, 'Units that other units name most often.'),
        h('ul', { class: 'plain parts' }, cited.map(([id, n]) => h('li', null, h('a', { href: `#/u/${id}` }, h('span', { class: 'n ne', lang: 'ne' }, label(id)), ne(ix.meta[id].title), h('span', { class: 'small muted' }, `named ${n} times`)))))) : null,
      h('p', { class: 'muted' }, 'Constitution of Nepal, the Law Commission’s text of भाद्र २०८१ (September 2024), with 2072 base text and two amendments replayed as exact edits.'),
      h('div', { class: 'note' }, h('b', null, 'The Nepali text is the text proved in Lean. '), 'An English reading aid beside it has not been built yet. Every difference we found between printings is shown as an ', h('a', { href: '#/findings' }, 'open finding'), ', never as a proved error.'),
      h('h2', null, 'Read the text'),
      h('ul', { class: 'plain parts' },
        h('li', null, h('a', { href: '#/u/preamble' }, h('span', { class: 'n' }, ''), h('span', { class: 'ne', lang: 'ne' }, 'प्रस्तावना'), h('span', { class: 'muted' }, 'Preamble'))),
        ix.parts.map((p) => {
          const ids = byPart.get(p.n) ?? [];
          return h('li', null, h('a', { href: `#/part/${p.n}` }, h('span', { class: 'n' }, `भाग ${nd(p.n)}`), h('span', { class: 'ne', lang: 'ne' }, p.title), h('span', { class: 'muted small' }, ids.length ? `${labelEn(ids[0])} to ${ids[ids.length - 1].slice(4)}` : '')));
        }),
        h('li', null, h('a', { href: '#/part/schedules' }, h('span', { class: 'n' }, 'अनुसूची'), h('span', { class: 'ne', lang: 'ne' }, 'अनुसूचीहरू'), h('span', { class: 'muted small' }, 'Schedules 1 to 9')))));
    if (!map) return;
    const mine = view;
    import('./hero.js').then((m) => {
      if (mine !== view) return;
      stopHero = m.mount(kind, { canvas, ix, map,
        onPick: (u) => caption.replaceChildren(...describe(u).map((x) => (typeof x === 'string' ? doc.createTextNode(x) : x))),
        onOpen: (id) => { if (env.go) env.go(`#/u/${id}`); } });
    }, () => {});
  }
  function part(n) {
    const ix = S.index, ids = ix.order.filter((id) => (n === 'schedules' ? id.startsWith('sch:') : id.startsWith('art:') && String(ix.meta[id].part) === n));
    if (!ids.length) return notFound();
    const p = ix.parts.find((x) => String(x.n) === n);
    show(n === 'schedules' ? 'अनुसूचीहरू' : `भाग ${nd(n)}: ${p.title}`,
      h('p', { class: 'crumbs' }, h('a', { href: '#/' }, 'All parts')),
      h('ul', { class: 'plain parts' }, ids.map((id) => h('li', null, h('a', { href: `#/u/${id}` }, h('span', { class: 'n ne', lang: 'ne' }, label(id)), h('span', { class: 'ne', lang: 'ne' }, ix.meta[id].title))))));
  }
  const charAt = (t, byte) => dec.decode(enc.encode(t).subarray(0, byte)).length;
  function paragraphs(t, from, marks) {
    // line breaks are for reading only: after a danda or colon, before a numbered or lettered clause. The text itself is not changed.
    const cuts = [from];
    const re = /([।:ः–—-])\s+(?=\([०-९क-ह]+\)\s)/gu;
    re.lastIndex = from;
    for (let m; (m = re.exec(t)); ) cuts.push(m.index + m[0].length);
    const ends = cuts.slice(1).map((c, i) => { let e = c; while (e > cuts[i] && /\s/.test(t[e - 1])) e--; return e; }).concat([t.length]);
    return cuts.map((s, i) => {
      const e = ends[i], kids = []; let k = s;
      for (const [lo, hi] of marks) {
        const a = Math.max(lo, s), b = Math.min(hi, e);
        if (a < b) { if (a > k) kids.push(t.slice(k, a)); kids.push(h('mark', null, t.slice(a, b))); k = b; }
      }
      if (k < e) kids.push(t.slice(k, e));
      return h('p', null, kids);
    });
  }
  async function unit(id) {
    const ix = S.index;
    if (!ix.meta[id]) return notFound();
    show(`${label(id)} · ${labelEn(id)}`, h('p', { class: 'muted' }, 'Loading the text…'));
    let t; try { t = await loadText(); } catch (e) { return failed(e); }
    const m = ix.meta[id], text = t[id];
    const fs = ix.findings.filter((f) => f.unit === id), gs = ix.groups.filter((g) => g.unit === id);
    const marks = gs.map((g) => [charAt(text, g.lo), charAt(text, g.hi)]);
    let from = m.h; while (from < text.length && /\s/.test(text[from])) from++;
    const i = ix.order.indexOf(id), prev = ix.order[i - 1], next = ix.order[i + 1];
    const hist = h('div');
    const det = h('details', { class: 'box' }, h('summary', null, 'History of this text: base 2072 to 2081'), hist);
    det.addEventListener('toggle', async () => {
      if (!det.open || hist.childNodes.length) return;
      try { const H = await loadHist(); hist.append(history(H[id] || [])); } catch (e) { hist.append(h('p', { class: 'err' }, `Could not load the history: ${e.message}`)); }
    });
    show(m.title || label(id),
      h('p', { class: 'crumbs' }, h('a', { href: '#/' }, 'All parts'), ' › ', id.startsWith('art:') ? h('a', { href: `#/part/${m.part}` }, `भाग ${nd(m.part)}`) : null, id.startsWith('art:') ? ' › ' : null, `${label(id)} · ${labelEn(id)}`),
      fs.length ? h('div', { class: 'warn' }, h('b', null, `${fs.length} open finding${fs.length > 1 ? 's' : ''} on this text. `), 'Highlighted below. These are places where the 2081 wording differs from the Ministry copy. Nothing says which is right. ', h('a', { href: '#/findings' }, 'Read the findings')) : null,
      h('div', { class: 'text ne', lang: 'ne' }, id === 'preamble' ? null : h('p', null, h('b', null, label(id))), paragraphs(text, from, marks)),
      det,
      h('div', { class: 'pager' }, prev ? h('a', { href: `#/u/${prev}` }, `‹ ${labelEn(prev)}`) : h('span'), next ? h('a', { href: `#/u/${next}` }, `${labelEn(next)} ›`) : h('span')));
  }
  function history(es) {
    if (!es.length) return h('p', null, 'No edits: the 2081 text is the text adopted in 2072.');
    return h('div', { class: 'tablewrap' }, h('table', null, h('thead', null, h('tr', null, ['Change', 'Day', 'Old', 'New'].map((x) => h('th', null, x)))),
      h('tbody', null, es.map((e) => h('tr', null, h('td', null, STAGE[e.src] || e.src, h('div', { class: 'muted small' }, e.kind)), h('td', null, bsDay(e.day)), h('td', { class: 'ne', lang: 'ne' }, e.old), h('td', { class: 'ne', lang: 'ne' }, e.new))))));
  }

  // ---- search ----
  async function search(q0) {
    const input = h('input', { type: 'search', id: 'q', placeholder: 'Search the Nepali text, for example आपतकाल', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', lang: 'ne' });
    input.value = q0;
    const out = h('div', { 'aria-live': 'polite' });
    show('Search', h('p', { class: 'muted' }, 'Exact words in the 2081 text. Nothing leaves your browser.'), h('label', { for: 'q' }, 'Words to find'), input, out);
    let t; try { t = await loadText(); } catch (e) { return failed(e); }
    let timer;
    const run = () => {
      const q = input.value.trim();
      if (!q) { out.replaceChildren(); return; }
      const hits = []; let total = 0;
      for (const id of S.index.order) {
        const text = t[id]; let at = text.indexOf(q);
        while (at >= 0) { total++; if (hits.length < 40) hits.push([id, at]); at = text.indexOf(q, at + q.length); }
      }
      out.replaceChildren(h('p', null, `${total} match${total === 1 ? '' : 'es'}${total > hits.length ? `, the first ${hits.length} shown` : ''}.`),
        h('ul', { class: 'plain' }, hits.map(([id, at]) => { const x = t[id];
          return h('li', { class: 'box' }, link(id), ' ', h('span', { class: 'ne', lang: 'ne' }, '…' + x.slice(Math.max(0, at - 40), at), h('mark', null, x.slice(at, at + q.length)), x.slice(at + q.length, at + q.length + 60) + '…')); })));
    };
    input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(run, 120); });
    run();
  }

  // ---- findings ----
  function findings() {
    const ix = S.index;
    show('Open findings',
      h('div', { class: 'note' }, `${ix.findings.length} places in ${ix.groups.length} groups where the Law Commission’s 2081 wording differs from the Ministry of Law consolidated copy in a way that could affect meaning. `,
        h('b', null, 'None is a proved error'), ' and nothing here says which printing is right. Each is open: the pages were looked at, not settled. The transcriptions on the review pages are ',
        h('b', null, 'agent-read, not human-verified'), '. A bill that touches one still compiles and carries a warning.'),
      h('p', null, h('a', { href: 'review/index.html' }, 'All Gazette comparison pages'), ' · ', h('a', { href: 'review/ministry-vs-2081.html' }, 'Ministry copy against the 2081 text, page images side by side')),
      ix.groups.map((g) => {
        const fs = ix.findings.filter((f) => f.group === g.group);
        return h('section', { class: 'box', id: g.group },
          h('h2', null, `${g.ids} in `, link(g.unit)),
          h('span', { class: 'chip' }, 'open'), h('span', { class: 'chip' }, 'agent-read, not human-verified'), h('span', { class: 'chip plain' }, 'not a proved error'),
          h('p', null, g.why),
          h('div', { class: 'tablewrap' }, h('table', null, h('thead', null, h('tr', null, ['Finding', 'Ministry copy', '2081 text', 'Page crops'].map((x) => h('th', null, x)))),
            h('tbody', null, fs.map((f) => h('tr', null, h('td', null, f.id), h('td', { class: 'ne', lang: 'ne' }, f.ministry), h('td', { class: 'ne', lang: 'ne' }, f.law_commission_2081), h('td', null, h('a', { href: `review/${f.id}.html` }, `${f.id} crops`))))))));
      }));
  }

  // ---- bills ----
  function bill() {
    const src = h('textarea', { id: 'src', rows: '10', spellcheck: 'false', autocapitalize: 'off', autocorrect: 'off', lang: 'ne', 'aria-describedby': 'syntax' });
    src.value = EXAMPLES[0][1];
    const sel = h('select', { id: 'ex', 'aria-label': 'Example bills' }, EXAMPLES.map(([n], i) => h('option', { value: String(i) }, n)));
    const out = h('div', { 'aria-live': 'polite' });
    sel.addEventListener('change', () => { src.value = EXAMPLES[Number(sel.value)]?.[1] ?? ''; run(); });
    const go = h('button', { type: 'button' }, 'Check the bill');
    async function run() {
      out.replaceChildren(h('p', { class: 'muted' }, 'Loading the text…'));
      try { await loadText(); } catch (e) { return out.replaceChildren(h('p', { class: 'err' }, `Could not load the text: ${e.message}`)); }
      out.replaceChildren(...renderResult(checkBill(S.law, src.value), src.value));
    }
    go.addEventListener('click', run);
    src.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); } });
    show('Write a bill',
      h('p', null, 'A bill is a list of clauses. Each clause is applied to the text as the clauses before it left it. The words you quote must be in the article exactly once, or the bill is refused and the error names the clause. This page runs the same rules as the Lean build; in CI the two are put to ', h('b', null, `${S.index.corpus_bills} bills`), ' and must agree on every answer. It does not run the Lean kernel, and nothing leaves your browser.'),
      h('details', { id: 'syntax' }, h('summary', null, 'The language'), h('pre', null,
        'bill NAME "title" at 20820101 where          -- the day (BS, as digits) cannot be before 20810500\n  clause "२" in a273 replace "old words" with "new words"\n  clause "३" in a273 after "words" insert "more words"\n  clause "४" in a273 strike "words"\n  clause "५" in a273 add "words at the end"\n  clause "६" in a273 substitute "the whole new text"\n  clause "७" strike a273\n  clause "८" create a273A "title" "text"\n\nadd  within "words"  after the article name to say which of two matches is meant.\nArticles are a1 to a308, Schedules s1 to s9, and preamble.')),
      h('label', { for: 'ex' }, 'Start from an example'), sel,
      h('label', { for: 'src' }, 'The bill (Ctrl+Enter to check)'), src,
      h('div', { class: 'row' }, go), out);
    run();
  }
  const lines = (s) => h('pre', null, s);
  function renderResult(r, srcText) {
    const kids = [];
    for (const w of r.warnings) kids.push(h('div', { class: 'warn' }, h('b', null, 'Open finding. '), w.msg.replace(/ See docs\/.*$/, ''), ' ', h('a', { href: '#/findings' }, 'Read the findings'), ' · ', link(w.unit)));
    if (!r.ok) {
      kids.push(h('div', { class: 'err', role: 'alert' }, h('b', null, r.syntax ? 'The bill could not be read. ' : 'The bill is refused. '), r.error.msg));
      return kids;
    }
    kids.push(h('div', { class: 'good' }, h('b', null, `${r.steps.length} clause${r.steps.length === 1 ? '' : 's'} fit the text of भाद्र २०८१.`), ' ', r.title));
    kids.push(h('h2', null, 'What the bill changes'));
    for (const c of r.changed) {
      const mine = r.steps.filter((s) => s[1] === c.key);
      kids.push(h('h3', null, c.fresh ? `New article ${c.key}` : link(c.unit), c.text === null ? ' (struck out)' : ''));
      kids.push(h('ul', null, mine.map(([sec, , o, n]) => h('li', { class: 'diff ne', lang: 'ne' }, `clause ${sec}: `, o ? h('del', null, o.length > 160 ? o.slice(0, 160) + '…' : o) : null, o && n ? ' → ' : null, n ? h('ins', null, n.length > 160 ? n.slice(0, 160) + '…' : n) : null))));
      if (c.text !== null) kids.push(h('details', null, h('summary', null, 'The article as the bill leaves it'), h('div', { class: 'text ne', lang: 'ne' }, h('p', null, c.text))));
    }
    kids.push(h('h2', null, `Tests: ${r.tests.n - r.tests.fell.length} of ${r.tests.n} still hold`));
    if (r.tests.fell.length) kids.push(h('div', { class: 'warn' }, h('b', null, 'The bill would change what these say. '), 'This is what the bill does, found without anyone looking for it, not an error in the bill.', h('ul', null, r.tests.fell.map((t) => h('li', null, h('code', null, t.name), ': ', t.doc)))));
    else kids.push(h('p', null, 'Every test still holds.'));
    kids.push(h('h2', null, 'Lint (searches of the text, candidates only)'));
    kids.push(r.lint.length ? lines(r.lintText.split('\n').slice(2).join('\n')) : h('p', null, 'Nothing found.'));
    kids.push(h('details', null, h('summary', null, 'As a Lean file, to prove it with the real kernel'),
      lines(`import Nepaleansambidhan.Lang.Lint\nimport Nepaleansambidhan.Tests.Rights\nnamespace Sambidhan\n\n${srcText}\n\n#lint ${r.name}\n#test ${r.name}\n\nend Sambidhan\n`)));
    return kids;
  }

  // ---- sources ----
  function sources() {
    const ix = S.index;
    show('Sources',
      h('div', { class: 'note' }, 'Every source file is pinned by its address and sha256 in ', h('code', null, 'data/MANIFEST.json'), '. The Ministry of Law copies are Ministry readings of the Gazette text, not Gazette scans, and are never called Gazette. The four Gazette issues are Wayback Machine copies of page scans from the Department of Printing’s site.'),
      h('div', { class: 'tablewrap' }, h('table', null, h('thead', null, h('tr', null, ['Source', 'Address', 'sha256'].map((x) => h('th', null, x)))),
        h('tbody', null, ix.sources.map((s) => h('tr', null, h('td', null, s.title || s.id, s.label ? h('div', { class: 'muted small' }, s.label) : null),
          h('td', null, s.address && /^https:\/\//.test(s.address) && SAFE_HREF.test(s.address) ? h('a', { href: s.address, rel: 'noopener noreferrer' }, s.address.length > 60 ? s.address.slice(0, 57) + '…' : s.address) : (s.address || '')), h('td', null, h('code', null, s.sha256 || ''))))))),
      h('h2', null, 'Credit'),
      h('p', null, 'The proof kernel, the bill language and this site’s engine come from ', h('a', { href: 'https://github.com/Kuberwastaken/leanvidhan', rel: 'noopener noreferrer' }, 'Leanvidhan'), ' by Kuber Mehta, Apache 2.0, adapted for Nepal.'),
      h('h2', null, 'Not done yet'),
      h('ul', null, h('li', null, 'The English text beside the Nepali.'), h('li', null, 'A bundled Devanagari font: the page uses the fonts of your device.'), h('li', null, 'Typed rules and proved faults (a later phase).')));
  }

  function failed(e) { show('Could not load', h('p', { class: 'err', role: 'alert' }, `The page could not load its data: ${e.message}. Reload the page while you are online.`)); }
  function notFound() { show('Not found', h('p', null, 'There is no such page. ', h('a', { href: '#/' }, 'Go to the contents'))); }

  /** Route a location hash. The hash is reader input: it is only ever compared with known values or shown as text. */
  async function route(hash) {
    if (hash === '#main') return; // the skip link: stay on the page
    const first = hash.replace(/^#\/?/, '').split(/[/?]/)[0], cur = '#/' + (first === 'u' || first === 'part' ? '' : first);
    for (const a of doc.querySelectorAll('nav a')) { if (a.getAttribute('href') === cur) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); }
    if (/^#\/?(\?.*)?$/.test(hash)) ensureMap().catch(() => {}); // the home page draws from it; ask for it with the index, not after
    try { await ensureIndex(); } catch (e) { return failed(e); }
    const [path, qs = ''] = hash.replace(/^#\/?/, '').split('?'), seg = path.split('/');
    let arg = ''; try { arg = decodeURIComponent(seg.slice(1).join('/')); } catch { arg = ''; }
    switch (seg[0]) {
      case '': return home(qs);
      case 'part': return part(arg);
      case 'u': return unit(arg);
      case 'search': { let q = ''; try { q = new URLSearchParams(qs).get('q') || ''; } catch { q = ''; } return search(q); }
      case 'bill': return bill();
      case 'findings': return findings();
      case 'sources': return sources();
      default: return notFound();
    }
  }
  return { route, S, h, renderResult, loadText, loadHist };
}

if (typeof document !== 'undefined' && !globalThis.__NO_AUTOSTART__) {
  const app = createApp(document, {
    main: document.getElementById('main'),
    fetch: (u) => fetch(u),
    afterShow: (t) => { t.focus({ preventScroll: true }); },
    setView: ({ dir, home }) => { const r = document.documentElement; r.setAttribute('data-dir', dir); r.setAttribute('data-page', home ? 'home' : 'page'); },
    go: (hash) => { location.hash = hash; },
  });
  const go = () => app.route(location.hash);
  addEventListener('hashchange', () => { go(); scrollTo(0, 0); });
  go();
  // fetch the whole text once the page has drawn, so everything works with the network off afterwards
  (self.requestIdleCallback || ((f) => setTimeout(f, 800)))(() => app.loadText().then(() => app.loadHist()).catch(() => {}));
}
export { EDITION, unitOf, identOf };
