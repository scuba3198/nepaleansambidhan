// Checks on the built site (_site/, from tools/build_site.py). No browser needed.
//  1. Escaping: the page is rendered against a stand-in DOM that refuses innerHTML, with hostile input in the bill box, the search box and the address.
//     Everything a reader types must come out as text, every tag and attribute must be one the page itself uses, and every link must be a safe address.
//  2. Static rules: no innerHTML/eval/inline script or handler/external fetch in the sources, a Content-Security-Policy that forbids all of them, no absolute links but the credits.
//  3. Weight: the first load and the whole text stay inside the budget (gzip, as GitHub Pages sends them).
//  4. Every relative link in the built pages points at a file that exists.
//   node tools/test_site.mjs      exit 1 on any failure
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const DIR = '_site';
let bad = 0;
const ok = (c, m) => { if (!c) { bad++; console.log('FAIL  ' + m); } else console.log('ok    ' + m); };
const read = (f) => readFileSync(path.join(DIR, f), 'utf8');

// ---- 1. a stand-in DOM ----
const TAGS = new Set(['a', 'b', 'button', 'canvas', 'code', 'del', 'details', 'div', 'h1', 'h2', 'h3', 'h', 'figcaption', 'figure', 'h4', 'header', 'i', 'ins', 'input', 'label', 'li', 'main', 'mark', 'nav', 'option', 'p', 'pre', 'section', 'time', 'ol', 'select', 'span', 'summary', 'table', 'tbody', 'td', 'textarea', 'th', 'thead', 'tr', 'ul']);
class Txt { constructor(d) { this.nodeType = 3; this.data = d; } }
class El {
  constructor(tag) { this.nodeType = 1; this.tagName = tag; this.attrs = {}; this.childNodes = []; this.listeners = {}; this.value = ''; }
  append(...k) { for (const c of k) { if (typeof c === 'string') throw new Error('a bare string was appended: it must be a text node'); this.childNodes.push(c); } }
  replaceChildren(...k) { this.childNodes = []; this.append(...k); }
  setAttribute(k, v) { this.attrs[k] = v; }
  getAttribute(k) { return this.attrs[k] ?? null; }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener(t, f) { (this.listeners[t] ??= []).push(f); }
  focus() {}
  get open() { return 'open' in this.attrs; }
  set innerHTML(_) { throw new Error('innerHTML was used'); }
  set outerHTML(_) { throw new Error('outerHTML was used'); }
  insertAdjacentHTML() { throw new Error('insertAdjacentHTML was used'); }
  get textContent() { return this.childNodes.map((c) => (c.nodeType === 3 ? c.data : c.textContent)).join(''); }
}
const doc = { title: '', createElement: (t) => new El(t), createTextNode: (d) => new Txt(d), querySelectorAll: () => [] };
const fire = async (el, type, ev = {}) => { for (const f of el.listeners[type] || []) await f({ preventDefault() {}, ...ev }); await new Promise((r) => setTimeout(r, 30)); };
const walk = (el, f) => { f(el); for (const c of el.childNodes || []) if (c.nodeType === 1) walk(c, f); };
const find = (el, tag) => { let r = null; walk(el, (e) => { if (!r && e.tagName === tag) r = e; }); return r; };

globalThis.__NO_AUTOSTART__ = true;
const { createApp } = await import(pathToFileURL(path.resolve('site/app.js')).href);
const main = new El('main');
const files = { 'index.json': read('index.json'), 'text.json': read('text.json'), 'history.json': read('history.json'), 'map.json': read('map.json') };
let fetches = [];
const app = createApp(doc, { main, fetch: async (u) => { fetches.push(u); if (!(u in files)) return { ok: false, status: 404 }; return { ok: true, status: 200, json: async () => JSON.parse(files[u]) }; }, afterShow: () => {} });

const SAFE = /^(?:#\/[A-Za-z0-9:._\-\/?=%]*|review\/[A-Za-z0-9._\-\/]+|https:\/\/[^\s"'<>]+)$/;
function audit(label, payloads) {
  const text = main.textContent;
  let tags = 0, problem = null;
  walk(main, (e) => {
    tags++;
    if (!TAGS.has(e.tagName)) problem = `unexpected tag <${e.tagName}>`;
    for (const [k, v] of Object.entries(e.attrs)) {
      if (/^on/i.test(k) || k === 'style' || k === 'src' || k === 'srcdoc' || k === 'formaction') problem = `attribute ${k}`;
      if (k === 'href' && !SAFE.test(v)) problem = `unsafe href ${v}`;
    }
  });
  ok(!problem, `${label}: only the page's own tags and attributes (${tags} elements)${problem ? ' — ' + problem : ''}`);
  for (const p of payloads) ok(text.includes(p), `${label}: the typed text ${JSON.stringify(p.slice(0, 40))} appears as text`);
}

const XSS = ['<img src=x onerror=alert(1)>', '"><script>alert(1)</script>', "'><svg onload=alert(1)>", '<a href="javascript:alert(1)">x</a>', '</textarea><script>alert(1)</script>', '&lt;b&gt;&amp;'];
// the address
for (const x of XSS) {
  await app.route('#/u/' + encodeURIComponent(x)); audit(`address /u/${x.slice(0, 12)}`, []);
  await app.route('#/part/' + x); audit(`address /part/${x.slice(0, 12)}`, []);
  await app.route('#/' + x); audit(`address #/${x.slice(0, 12)}`, []);
}
await app.route('#/u/%E0%A4'); audit('address with broken percent-encoding', []);
// the search box
await app.route('#/search?q=' + encodeURIComponent(XSS[0]));
{ const input = find(main, 'input'); audit('search from the address', []);
  for (const x of XSS.concat(['राष्ट्रपति', 'धारा'])) { input.value = x; await fire(input, 'input'); await new Promise((r) => setTimeout(r, 200)); audit(`search ${x.slice(0, 14)}`, []); }
  // a payload that is really in the text would be shown as text: search for a word present, then confirm it is a text node inside <mark>
  input.value = 'राष्ट्रपति'; await fire(input, 'input'); await new Promise((r) => setTimeout(r, 200));
  let marks = 0; walk(main, (e) => { if (e.tagName === 'mark') marks++; }); ok(marks > 0, 'search shows the matches in <mark> text'); }
// the bill box: hostile text in the title, in the quoted words and in the new words
const bills = [
  `bill X "${XSS[0]}" at 20820101 where\n  clause "१" in a273 add "${XSS[1].replace(/"/g, '')}"`,
  `bill X "t" at 20820101 where\n  clause "${XSS[2]}" in a273 replace "${XSS[0].replace(/"/g, '')}" with "x"`,
  `bill X "t" at 20820101 where\n  clause "१" in a273 strike "एक महीनाभित्र"\n  clause "२" in a${XSS[3].length}x add "y"`,
  XSS.join('\n'), `bill ${XSS[0]}`, '"'.repeat(5), '\u0000‮ bill', 'bill X "t" at 20820101 where\n  clause "१" create a273A "' + XSS[0] + '" "' + XSS[2] + '"',
];
await app.route('#/bill');
{ const ta = find(main, 'textarea'), btn = find(main, 'button');
  for (const b of bills) { ta.value = b; await fire(btn, 'click'); audit(`bill ${JSON.stringify(b.slice(0, 30))}`, []); }
  ta.value = bills[0]; await fire(btn, 'click');
  ok(main.textContent.includes(XSS[0]), 'a hostile bill title is shown as text');
  ta.value = bills[1]; await fire(btn, 'click');
  ok(main.textContent.includes('refused') || main.textContent.includes('could not be read'), 'a hostile quotation is refused, not run'); }
ok(fetches.every((u) => /^[a-z]+\.json$/.test(u)), `the page only asks for its own data files: ${[...new Set(fetches)].join(', ')}`);
// every page of the reading view renders
let n = 0; const ix = JSON.parse(files['index.json']);
for (const id of ix.order) { await app.route('#/u/' + id); n++; if (!main.textContent.length) { ok(false, `unit ${id} is empty`); break; } }
for (const p of ix.parts) await app.route('#/part/' + p.n);
for (const r of ['#/', '#/?d=' + encodeURIComponent(XSS[0]), '#/findings', '#/sources', '#/part/schedules']) { await app.route(r); audit(r, []); }
ok(n === 318, `all ${n} units render`);

// ---- the home page drawings: what they draw is the data ----
{ const hero = await import(pathToFileURL(path.resolve('site/hero.js')).href), mp = JSON.parse(files['map.json']), M = hero.model(ix, mp), TXT = JSON.parse(files['text.json']);
  ok(M.units.length === 318 && M.units.every((u, i) => u.id === ix.order[i] && u.len === [...TXT[u.id]].length && u.len > 0), 'the drawing has one record per unit, in document order, with the length of its text');
  ok(JSON.stringify(M.units.filter((u) => u.amd).map((u) => u.id)) === JSON.stringify(mp.amd) && M.units.filter((u) => u.finds.length).length === new Set(ix.findings.map((f) => f.unit)).size && M.units.reduce((a, u) => a + u.finds.length, 0) === ix.findings.length, 'amended units and every open finding are marked on the units they belong to');
  const last = mp.days.length - 1, adopted = M.units.reduce((a, u) => a + u.runs.filter((r) => r.born === 0).reduce((b, r) => b + r.n, 0), 0);
  const C = hero.weave(M.units, 1200, 500, last), C0 = hero.weave(M.units, 1200, 500, 0);
  ok(new Set(C.map((r) => r.u.id)).size === 318, 'cloth: every unit has threads on the last day');
  ok(C.every((r) => r.x >= 0 && r.y >= 0 && r.x + r.w <= 1200.5 && r.y + r.h <= 500), 'cloth: every thread is inside the picture');
  ok(C0.every((r) => r.run.born === 0) && adopted > 0 && hero.colourOf(C0[0].run, 0, last) === 'k', 'cloth: the first day shows only the adopted text');
  ok(M.units.every((u) => u.amd === u.runs.some((r) => r.src === 1 || r.src === 2)), 'cloth: amendment threads are on the amended units and no others');
  ok(M.units.every((u) => !!u.finds.length === u.runs.some((r) => r.open)) && !C0.some((r) => hero.colourOf(r.run, 0, last) === 'e4'), 'cloth: open findings are marked on their units, and only on the last day');
  ok(hero.stopAt(mp.days, 0) === 0 && hero.stopAt(mp.days, 1) === last && mp.days.every((d, i) => hero.stopAt(mp.days, hero.along(d)) >= i), 'strip: each day is reached at its place');
  await app.route('#/'); const th = main.textContent;
  ok(th.includes('agent-read, not human-verified') && th.includes('open F01') && th.includes('amended'), 'home: the open findings still read as open and agent-read; amended units are named');
}

// ---- 2. static rules ----
const js = ['app.js', 'engine.js', 'hero.js'].map((f) => [f, read(f)]);
for (const [f, s] of js) {
  for (const bad_ of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'importScripts', 'XMLHttpRequest', 'WebSocket', 'sendBeacon', 'localStorage', 'document.cookie'])
    ok(!s.replace(/\/\/.*$/gm, '').includes(bad_), `${f} does not use ${bad_}`);
}
{ const s = read('app.js'); const calls = [...s.matchAll(/fetch\(([^)]*)\)/g)].map((m) => m[1]); ok(calls.length >= 1 && calls.every((c) => /^(?:u|name|'[a-z]+\.json')$/.test(c)), `fetch is called only with the page's own files: ${calls.join(' | ')}`); }
const html = read('index.html'), css = read('style.css');
ok(/Content-Security-Policy/.test(html) && /default-src 'none'/.test(html) && /script-src 'self'/.test(html) && !/unsafe-inline|unsafe-eval/.test(html), 'Content-Security-Policy forbids inline script, eval and any outside address');
ok(!/<script(?![^>]*\bsrc=)/i.test(html) && !/\son[a-z]+\s*=/i.test(html) && !/\sstyle\s*=/i.test(html), 'index.html has no inline script, handler or style');
ok(!/@import/.test(css) && [...css.matchAll(/url\(([^)]*)\)/g)].every((m) => /^fonts\/[A-Za-z.\-]+\.woff2$/.test(m[1])), 'style.css loads only the bundled fonts');
const urls = [...(html + css + js.map((x) => x[1]).join('\n')).matchAll(/https?:\/\/[^\s"'<>)`]+/g)].map((m) => m[0]).filter((u) => !/^https:\/\/github\.com\/(?:Kuberwastaken\/leanvidhan|scuba3198(?:\/nepaleansambidhan)?)$/.test(u));
ok(urls.length === 0, `no outside address except the credits${urls.length ? ': ' + urls.join(' ') : ''}`);

// ---- 3. weight ----
const gz = (f) => gzipSync(readFileSync(path.join(DIR, f)), { level: 9 }).length;
const home = ['index.html', 'style.css', 'app.js', 'engine.js', 'hero.js', 'index.json', 'map.json', 'fonts/NotoSansDevanagari-Regular.subset.woff2', 'fonts/NotoSansDevanagari-Bold.subset.woff2', 'fonts/anek-latin.woff2', 'fonts/tiro-latin.woff2'];
const first = home.map(gz).reduce((a, b) => a + b, 0), firstRaw = home.map((f) => statSync(path.join(DIR, f)).size).reduce((a, b) => a + b, 0);
console.log(`      first load of the home page (html, css, js, index.json, map.json, the fonts): ${first} bytes gzip, ${firstRaw} bytes raw; text.json ${gz('text.json')}; history.json ${gz('history.json')}`);
ok(first < 250 * 1024, `first load is under 250 KiB gzipped (${(first / 1024).toFixed(1)} KiB; ${(firstRaw / 1024).toFixed(1)} KiB raw, fonts are already compressed)`);
ok(gz('text.json') < 320 * 1024, `the whole text is under 320 KiB gzipped (${(gz('text.json') / 1024).toFixed(1)} KiB)`);

// ---- 4. links ----
let dead = [];
for (const f of ['index.html', ...readdirSync(path.join(DIR, 'review')).filter((x) => x.endsWith('.html')).map((x) => 'review/' + x)]) {
  const s = read(f), base = path.dirname(f);
  for (const m of s.matchAll(/(?:href|src)=["']?([^"' >]+)/g)) {
    const u = m[1]; if (/^(?:#|https?:|mailto:|data:)/.test(u)) continue;
    const p = path.join(DIR, base, decodeURIComponent(u.split('#')[0].split('?')[0]));
    if (!existsSync(p)) dead.push(`${f} -> ${u}`);
  }
}
for (const g of ix.findings) if (!existsSync(path.join(DIR, 'review', g.id + '.html'))) dead.push('review page of ' + g.id);
ok(dead.length === 0, `every relative link and every finding's review page exists${dead.length ? ': ' + dead.slice(0, 5).join('; ') : ''}`);
const unmarked = ['index.html', ...readdirSync(path.join(DIR, 'review')).filter((x) => x.endsWith('.html')).map((x) => 'review/' + x)].filter((f) => !read(f).includes('not an official text and not legal advice'));
ok(unmarked.length === 0, `the page and every review page say this is not official and not legal advice${unmarked.length ? ': missing in ' + unmarked.join(', ') : ''}`);

// ---- 5. what the pages claim ----
{ await app.route('#/'); const home = main.textContent;
  ok(home.includes('This text is unverified.') && home.includes('Lean proves only that the recorded 2072 text plus the recorded edits gives the recorded 2081 text'), 'home: says the text is unverified and what Lean proves');
  ok(![...js.map((x) => x[1]), html].some((s) => /text proved in Lean/i.test(s)), 'no page calls the text itself proved in Lean');
  const pages = readdirSync(path.join(DIR, 'review')).filter((x) => x.endsWith('.html')).map((x) => read('review/' + x));
  ok(!pages.some((s) => /\bFIXED\b/.test(s)), 'no review page marks an open finding FIXED');
  ok(pages.some((s) => s.includes('Crop re-located in round 2.')), 'review pages say the crop was re-located in round 2');
}

// ---- 6. the bill box has a size limit ----
{ await app.route('#/bill'); const ta = find(main, 'textarea'), btn = find(main, 'button');
  const head = 'bill X "t" at 20820101 where\n', clause = '  clause "१" in a273 add "क"\n';
  ta.value = head + clause.repeat(Math.ceil(2e6 / clause.length));
  const t0 = Date.now(); await fire(btn, 'click'); const ms = Date.now() - t0;
  ok(main.textContent.includes('too long to check here') && ms < 1000, `a 2 MB paste is refused at once (${ms} ms)`);
  ta.value = head + clause.repeat(Math.floor((100000 - head.length) / clause.length));
  const t1 = Date.now(); await fire(btn, 'click'); const ms1 = Date.now() - t1;
  ok(!main.textContent.includes('too long to check here') && ms1 < 5000, `a bill just under the limit is still checked (${ms1} ms)`);
}

console.log(bad ? `\n${bad} checks failed` : '\nall checks passed');
process.exit(bad ? 1 : 0);
