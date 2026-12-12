// The browser's bill engine. A port of Nepaleansambidhan/Lang/Bill.lean, Test.lean and Lint.lean, on UTF-8 bytes, with the same rules and the same messages.
// Pure functions, no DOM, no network. Usable in the browser and in Node. tools/agree_bills.py puts the same bills to Lean and to this file and compares everything.
// What it cannot do: it does not run the Lean kernel. Lean proves each accepted clause fits; here the clause is checked by the same rules in code.
// Adapted in spirit from Leanvidhan (Kuber Mehta, Apache 2.0).

export const EDITION = 20810500;

const enc = new TextEncoder();
const decStrict = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });
const bytes = (s) => enc.encode(s);
/** Lean's `String.fromUTF8?` then `getD ""`. */
const str = (b) => { try { return decStrict.decode(b); } catch { return ''; } };
const at = (b, i) => (i >= 0 && i < b.length ? b[i] : 0);

// ---- Text rules (Kernel/History.lean: Text.graphemeBoundary) ----
const utf8Boundary = (b, i) => i <= b.length && (i === b.length || !(at(b, i) >= 128 && at(b, i) <= 191));
function combiningAt(b, i) {
  const [b0, b1, b2] = [at(b, i), at(b, i + 1), at(b, i + 2)];
  return (b0 === 0xE0 && b1 === 0xA4 && (b2 <= 0x83 || (b2 >= 0xBA && b2 <= 0xBC) || b2 >= 0xBE)) ||
         (b0 === 0xE0 && b1 === 0xA5 && (b2 <= 0x8F || (b2 >= 0x91 && b2 <= 0x97) || b2 === 0xA2 || b2 === 0xA3)) ||
         (b0 === 0xE2 && b1 === 0x80 && (b2 === 0x8C || b2 === 0x8D));
}
const threeBefore = (b, i, x, y, z) => i >= 3 && at(b, i - 3) === x && at(b, i - 2) === y && at(b, i - 1) === z;
export const graphemeBoundary = (b, i) => utf8Boundary(b, i) && !combiningAt(b, i) && !threeBefore(b, i, 0xE0, 0xA5, 0x8D) && !threeBefore(b, i, 0xE2, 0x80, 0x8D);

/** Positions of `q` in `h` from byte `lo` on (overlaps allowed), as `occurrences` in Bill.lean. */
function occurrences(h, q, lo) {
  const out = [];
  if (q.length === 0) return out;
  const last = h.length + 1 - q.length; // Nat subtraction in Lean: a loop that does not run when q is longer than h
  for (let i = lo; i < last; i++) {
    if (h[i] !== q[0]) continue;
    let ok = true;
    for (let j = 1; j < q.length; j++) if (h[i + j] !== q[j]) { ok = false; break; }
    if (ok) out.push(i);
  }
  return out;
}
const slice = (b, i, j) => b.subarray(Math.min(i, b.length), Math.min(j, b.length));
const bytesBetween = (b, i, j) => str(slice(b, i, j));

/** The stretch of `h` that shares the longest opening with `q`: what the drafter probably meant. */
function nearest(h, q) {
  let bestK = 0, bestI = 0;
  for (let i = 0; i < h.length; i++) {
    let k = 0;
    while (k < q.length && i + k < h.length && h[i + k] === q[k]) k++;
    if (k > bestK) { bestK = k; bestI = i; }
  }
  return bytesBetween(h, bestI, Math.min(h.length, bestI + bestK + 50));
}

const concat = (...parts) => { const n = parts.reduce((s, p) => s + p.length, 0), o = new Uint8Array(n); let k = 0; for (const p of parts) { o.set(p, k); k += p.length; } return o; };

// ---- Names ----
/** `a273` is `art:273`, `s6` is `sch:6`, `preamble` is the preamble. */
export function unitOf(k) {
  if (k === 'preamble') return 'preamble';
  if (k.startsWith('s')) return 'sch:' + k.slice(1);
  return 'art:' + k.slice(1);
}
/** The Lean constant for a unit id. */
export function identOf(id) {
  if (id === 'preamble') return 'preamble';
  return (id.startsWith('art:') ? 'a' : 's') + id.slice(4);
}
const NEW_NAME = /^[as][0-9]+[A-Za-z]*$/;

// ---- Reading a bill ----
class Syntax extends Error {}

function tokenize(src) {
  const toks = []; let i = 0, line = 1;
  const idRe = /[\p{L}_][\p{L}\p{N}_'!?]*(?:\.[\p{L}_][\p{L}\p{N}_'!?]*)*/uy;
  const err = (m) => { throw new Syntax(`line ${line}: ${m}`); };
  while (i < src.length) {
    const c = src[i];
    if (c === '\n') { line++; i++; continue; }
    if (/\s/u.test(c)) { i++; continue; }
    if (src.startsWith('--', i)) { while (i < src.length && src[i] !== '\n') i++; continue; }
    if (src.startsWith('/-', i)) {
      let depth = 1; i += 2;
      while (i < src.length && depth > 0) {
        if (src.startsWith('/-', i)) { depth++; i += 2; } else if (src.startsWith('-/', i)) { depth--; i += 2; } else { if (src[i] === '\n') line++; i++; }
      }
      if (depth > 0) err('a comment is not closed');
      continue;
    }
    if (c === '"') {
      let s = ''; const startLine = line; i++;
      for (;;) {
        if (i >= src.length) throw new Syntax(`line ${startLine}: a quotation is not closed`);
        const d = src[i];
        if (d === '"') { i++; break; }
        if (d === '\\') {
          const e = src[i + 1]; i += 2;
          if (e === 'n') s += '\n'; else if (e === 't') s += '\t'; else if (e === 'r') s += '\r';
          else if (e === '\\' || e === '"' || e === "'") s += e;
          else if (e === 'x' && /^[0-9a-fA-F]{2}$/.test(src.slice(i, i + 2))) { s += String.fromCharCode(parseInt(src.slice(i, i + 2), 16)); i += 2; }
          else if (e === 'u' && /^[0-9a-fA-F]{4}$/.test(src.slice(i, i + 4))) { s += String.fromCharCode(parseInt(src.slice(i, i + 4), 16)); i += 4; }
          else if (e === '\n') { line++; while (i < src.length && /[ \t]/.test(src[i])) i++; }
          else err(`the escape \\${e ?? ''} is not understood`);
        } else { if (d === '\n') line++; s += d; i++; }
      }
      toks.push({ k: 'str', v: s, line });
      continue;
    }
    if (c >= '0' && c <= '9') { let j = i; while (j < src.length && src[j] >= '0' && src[j] <= '9') j++; toks.push({ k: 'num', v: src.slice(i, j), line }); i = j; continue; }
    if (c === '#') { let j = i + 1; while (j < src.length && /[A-Za-z]/.test(src[j])) j++; toks.push({ k: 'cmd', v: src.slice(i, j), line }); i = j; continue; }
    idRe.lastIndex = i;
    const m = idRe.exec(src);
    if (m) { toks.push({ k: 'id', v: m[0], line }); i += m[0].length; continue; }
    err(`the character “${c}” is not part of a bill`);
  }
  return toks;
}

/** Read the text of a bill. Returns {name, title, day, clauses} or throws Syntax. */
export function parseBill(src) {
  const toks = tokenize(src); let p = 0;
  const peek = () => toks[p];
  const fail = (m) => { const t = toks[p] ?? toks[toks.length - 1]; throw new Syntax(`line ${t ? t.line : 1}: ${m}`); };
  const word = (w) => { const t = peek(); if (!t || t.k !== 'id' || t.v !== w) fail(`expected “${w}”` + (t ? `, found “${t.v}”` : ', found the end')); p++; };
  const isWord = (w) => { const t = peek(); return !!t && t.k === 'id' && t.v === w; };
  const take = (k, what) => { const t = peek(); if (!t || t.k !== k) fail(`expected ${what}` + (t ? `, found “${t.v}”` : ', found the end')); p++; return t.v; };
  word('bill');
  const name = take('id', 'a name for the bill');
  const title = take('str', 'the title of the bill in quotation marks');
  word('at');
  const day = Number(take('num', 'the day, as digits, for example 20820101'));
  word('where');
  const clauses = [];
  while (isWord('clause')) {
    p++;
    const sec = take('str', 'the clause label in quotation marks');
    let step;
    if (isWord('strike')) { p++; step = { op: 'strike-article', a: take('id', 'an article name') }; }
    else if (isWord('create')) { p++; const a = take('id', 'a name for the new article'); const t = take('str', 'the title'); const y = take('str', 'the text'); step = { op: 'create', a, t, y }; }
    else {
      word('in'); const a = take('id', 'an article name');
      if (isWord('add')) { p++; step = { op: 'add', a, y: take('str', 'the words to add') }; }
      else if (isWord('substitute')) { p++; step = { op: 'substitute', a, y: take('str', 'the new text') }; }
      else {
        let w = null; if (isWord('within')) { p++; w = take('str', 'words in quotation marks'); }
        if (isWord('replace')) { p++; const x = take('str', 'the words to replace'); word('with'); step = { op: 'replace', a, w, x, y: take('str', 'the new words') }; }
        else if (isWord('after')) { p++; const x = take('str', 'the words to come after'); word('insert'); step = { op: 'after', a, w, x, y: take('str', 'the words to insert') }; }
        else if (isWord('strike')) { p++; step = { op: 'strike', a, w, x: take('str', 'the words to strike') }; }
        else fail('expected replace, after, strike, add or substitute');
      }
    }
    clauses.push({ sec, step });
  }
  if (clauses.length === 0) fail('a bill needs at least one clause');
  const commands = [];
  while (peek() && peek().k === 'cmd' && (peek().v === '#test' || peek().v === '#lint')) { const cmd = peek().v; p++; commands.push({ cmd, of: take('id', 'the name of the bill') }); }
  if (peek()) fail(`unexpected “${peek().v}”`);
  return { name, title, day, clauses, commands };
}

// ---- Open findings, followed through the clauses (Fz in Bill.lean) ----
/** One group of open findings. */
function cut(zs, i, o, n) {
  const hit = zs.filter((z) => i <= z.hi && z.lo <= i + o);
  const moved = zs.map((z) => {
    if (i + o <= z.lo) return { ...z, lo: z.lo + n - o, hi: z.hi + n - o };
    if (z.hi <= i) return z;
    const lo = Math.min(z.lo, i);
    return { ...z, lo, hi: Math.max(z.hi >= i + o ? z.hi + n - o : i + n, lo) };
  });
  return [moved, hit];
}
const warning = (sec, z) =>
  `clause ${sec}: this touches open finding ${z.ids} in ${z.unit}. ${z.why} ` +
  'The bill applies to the 2081 Law Commission wording. The two printings differ here and nothing says which is right, so this is a question, not a proved error. ' +
  'See docs/review-2081-vs-ministry.html and data/findings.json.';

class BillError extends Error { constructor(msg) { super(msg); } }

/**
 * The law a bill is written against.
 *   data.text    {unit id: text of the 2081 Law Commission edition}
 *   data.order   unit ids in the order of `allUnits`
 *   data.groups  open findings by group: [{group, ids, unit, why, lo, hi}]
 *   data.tests   [{name, doc, unit, quote}]
 */
export function newLaw(data) {
  const known = new Map(); // Lean constant name -> unit id
  for (const id of data.order) known.set(identOf(id), id);
  const enc_ = new Map();
  for (const id of data.order) enc_.set(id, bytes(data.text[id]));
  return { data, known, enc: enc_ };
}

/** Run a parsed bill. Never throws on a bad bill: returns {ok:false, error:{clause, msg}, warnings}. */
export function runBill(law, bill) {
  const warnings = [];
  const steps = []; // [clause, key, old, new]
  const warned = []; // [clause, unit, ids]
  const state = new Map(); // key -> {text: Uint8Array|null, finds: [], ops: n}
  const order = [];
  const fresh = new Map();
  const fail = (sec, msg) => { throw new BillError(sec === null ? msg : `clause ${sec}: ${msg}`); };
  try {
    if (bill.day < EDITION) throw new BillError(`a bill is written against the text of भाद्र २०८१, so its day cannot be before ${EDITION}`);
    const load = (a, sec) => {
      if (state.has(a)) return state.get(a);
      const id = law.known.get(a);
      if (!id) throw new BillError(`Unknown identifier \`${a}\``);
      const s = { text: law.enc.get(id), finds: law.data.groups.filter((g) => g.unit === unitOf(a)).map((g) => ({ ...g })), ops: 0 };
      state.set(a, s); order.push(a);
      return s;
    };
    const need = (a, s, sec) => { if (s.text === null) fail(sec, `there is no article ${a} on that day`); return s.text; };
    const locate = (a, t, w, q, sec) => {
      let lo = 0;
      if (w !== null) {
        const xs = occurrences(t, bytes(w), 0);
        if (xs.length === 0) fail(sec, `article ${a} has no such words. Nearest: “${nearest(t, bytes(w))}”`);
        if (xs.length > 1) fail(sec, `these words are in article ${a} ${xs.length} times`);
        lo = xs[0];
      }
      const xs = occurrences(t, bytes(q), lo);
      if (xs.length === 0) fail(sec, `article ${a} has no such words. Nearest: “${nearest(t, bytes(q))}”`);
      if (xs.length > 1 && w === null) fail(sec, `these words are in article ${a} ${xs.length} times. Say which with \`within\``);
      return xs[0];
    };
    const edit = (a, s, sec, i, old, nw) => {
      const t = s.text, o = bytes(old), n = bytes(nw);
      if (!(graphemeBoundary(t, i) && graphemeBoundary(t, i + o.length)))
        fail(sec, 'the quoted words begin or end inside a Devanagari letter cluster (a consonant with its vowel sign, virama or joiner). Quote whole clusters.');
      if (!(graphemeBoundary(n, 0) && graphemeBoundary(n, n.length)))
        fail(sec, 'the new words begin or end inside a Devanagari letter cluster. Start with a letter and do not end on a virama.');
      s.text = concat(slice(t, 0, i), n, slice(t, i + o.length, t.length));
      const [zs, hit] = cut(s.finds, i, o.length, n.length);
      s.finds = zs; s.ops++;
      for (const z of hit) { warnings.push({ clause: sec, unit: z.unit, ids: z.ids, msg: warning(sec, z) }); warned.push([sec, z.unit, z.ids]); }
      steps.push([sec, a, old, nw]);
    };
    for (const { sec, step } of bill.clauses) {
      const { op, a } = step;
      if (op === 'strike-article') {
        const s = load(a, sec); const t = need(a, s, sec);
        const [zs, hit] = cut(s.finds, 0, t.length, 0);
        for (const z of hit) { warnings.push({ clause: sec, unit: z.unit, ids: z.ids, msg: warning(sec, z) }); warned.push([sec, z.unit, z.ids]); }
        steps.push([sec, a, str(t), '']);
        s.text = null; s.finds = zs; s.ops++;
      } else if (op === 'create') {
        if (!NEW_NAME.test(a)) fail(sec, `the browser accepts only names like a273A or s10 for a new article, not ${a}`);
        if (law.known.has(a) || state.has(a)) fail(sec, `article ${a} already exists`);
        state.set(a, { text: bytes(step.y), finds: [], ops: 1 }); order.push(a);
        fresh.set(a, [a.slice(1), step.t]);
        steps.push([sec, a, '', step.y]);
      } else {
        const s = load(a, sec); const t = need(a, s, sec);
        if (op === 'replace') edit(a, s, sec, locate(a, t, step.w, step.x, sec), step.x, step.y);
        else if (op === 'after') edit(a, s, sec, locate(a, t, step.w, step.x, sec) + bytes(step.x).length, '', step.y);
        else if (op === 'strike') edit(a, s, sec, locate(a, t, step.w, step.x, sec), step.x, '');
        else if (op === 'add') edit(a, s, sec, t.length, '', step.y);
        else if (op === 'substitute') edit(a, s, sec, 0, str(t), step.y);
      }
    }
  } catch (e) {
    if (e instanceof BillError) return { ok: false, error: { msg: e.message }, warnings };
    throw e;
  }
  const changed = [];
  for (const k of order) {
    const s = state.get(k);
    if (s.ops === 0) continue;
    const f = fresh.get(k);
    changed.push({ key: k, id: f ? f[0] : law.known.get(k), unit: unitOf(k), fresh: !!f, title: f ? f[1] : null, text: s.text === null ? null : str(s.text) });
  }
  const res = { ok: true, name: bill.name, title: bill.title, day: bill.day, steps, warned, warnings, changed };
  res.tests = runTests(law, res, state);
  res.lint = lint(law, res);
  res.testText = formatTest(res);
  res.lintText = formatLint(res);
  return res;
}

// ---- Tests (Lang/Test.lean) ----
function contains(h, q) { return occurrences(h, q, 0).length > 0; }
function runTests(law, res, state) {
  const fell = [];
  for (const t of law.data.tests) {
    const s = state.get(identOf(t.unit));
    const text = s && s.ops > 0 ? s.text : law.enc.get(t.unit);
    if (!(text !== null && contains(text, bytes(t.quote)))) fell.push(t);
  }
  return { n: law.data.tests.length, fell };
}
export function formatTest(r) {
  const lines = r.tests.fell.map((t) => `  ✗ ${t.name}: ${t.doc}`);
  const open = r.warned.map(([c, u, i]) => `  ⚠ clause ${c} touches open finding ${i} in ${u} (a question, not a proved error)`);
  return `${r.title}\n${r.tests.n} tests, ${r.tests.n - r.tests.fell.length} still hold, ${r.tests.fell.length} would no longer:` +
    (lines.length === 0 ? ' none' : '\n' + lines.join('\n')) +
    (open.length === 0 ? '\nopen findings touched: none' : '\nopen findings touched:\n' + open.join('\n'));
}

// ---- Lint (Lang/Lint.lean) ----
const devDigit = (c) => (c >= '०' && c <= '९' ? c.codePointAt(0) - '०'.codePointAt(0) : c >= '0' && c <= '9' ? c.codePointAt(0) - 48 : null);
export function citedArticles(s) {
  const out = [];
  for (const piece of s.split('धारा ').slice(1)) {
    let n = 0, any = false;
    for (const c of piece) { const d = devDigit(c); if (d === null) break; n = n * 10 + d; any = true; }
    if (any) out.push(n);
  }
  return out;
}
const artNumber = (id) => (id.startsWith('art:') && /^[0-9]+$/.test(id.slice(4)) ? Number(id.slice(4)) : null);
function lint(law, res) {
  const old = law.data.order.map((id) => [id, law.data.text[id]]);
  const nw = res.changed.map((c) => [c.fresh ? c.id : c.id, c.text]);
  const code = old.filter((x) => !nw.some((y) => y[0] === x[0])).concat(nw);
  const alive = (n) => code.some((x) => artNumber(x[0]) === n && x[1] !== null);
  const before = (n) => old.some((x) => artNumber(x[0]) === n && x[1] !== null);
  const out = [];
  const push = (f) => { if (!out.some((g) => g.kind === f.kind && g.a === f.a && g.b === f.b && g.c === f.c)) out.push(f); };
  for (const [c, k, o, w] of res.steps)
    for (const n of citedArticles(w))
      if (!(alive(n) || citedArticles(o).includes(n))) push({ kind: 'dangling', a: `clause ${c} (${unitOf(k)})`, b: `धारा ${n}` });
  for (const [id, t] of code)
    if (t !== null) for (const n of citedArticles(t)) if (before(n) && !alive(n)) push({ kind: 'cited', a: id, b: `धारा ${n}` });
  for (const [c, u, i] of res.warned) push({ kind: 'open', a: c, b: u, c: i });
  return out;
}
export function lintLine(f) {
  if (f.kind === 'dangling') return `dangling      the new words in ${f.a} cite ${f.b}, which will not be there`;
  if (f.kind === 'cited') return `still cited    ${f.a} cites ${f.b}, which the bill strikes`;
  return `open finding  clause ${f.a} touches ${f.c} in ${f.b}: a question, not a proved error`;
}
export function formatLint(r) {
  return `${r.title}\n${r.steps.length} clauses fit the text. ${r.lint.length} findings` + (r.lint.length === 0 ? '' : '\n' + r.lint.map((f) => '  ' + lintLine(f)).join('\n'));
}

// Which names `#lint` and `#test` accept, as Lang/Lint.lean and Lang/Test.lean have it: the bill is Sambidhan.<name>,
// #lint takes any ending of that, and #test also takes a longer name that ends in it.
function names(command, bill) {
  const full = `.Sambidhan.${bill}`, of = `.${command.of}`;
  return full.endsWith(of) || (command.cmd === '#test' && of.endsWith(full));
}

/** Read and run a bill from its text. */
export function checkBill(law, src) {
  let bill;
  try { bill = parseBill(src); } catch (e) { if (e instanceof Syntax) return { ok: false, syntax: true, error: { msg: e.message }, warnings: [] }; throw e; }
  const r = runBill(law, bill);
  const wrong = r.ok && bill.commands.find((c) => !names(c, bill.name));
  return wrong ? { ok: false, error: { msg: `no bill called ${wrong.of}` }, warnings: r.warnings } : r;
}
