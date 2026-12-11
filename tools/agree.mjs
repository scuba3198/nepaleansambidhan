// The browser engine: replay data/edits.json in JavaScript, with the edit rules of Nepaleansambidhan/Kernel/History.lean, on UTF-8 bytes.
// Then check the three implementations agree: for every unit, JavaScript's replay, Python's replay (tools/replay.py, run by this script)
// and the `today` text written into the Lean files (which the Lean kernel proves is the replay of the base text) are the same bytes.
//   node tools/agree.mjs      exit 1 on any disagreement
import { readFileSync, readdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';

const NOTE = / ?(?:पहिलो|दोस्रो) संशोधनद्वारा (?:संशोधित|थप|खारेज)(?: ।)?/gu;
const read = (p) => JSON.parse(readFileSync(p, 'utf8'));
const enc = (s) => Buffer.from(s, 'utf8');

export function units(key) {
  const d = read(`data/texts/${key}.canon.json`), u = {};
  const add = (id, t) => { u[id] = t.replace(NOTE, ''); };
  add('preamble', d.preamble);
  for (const [n, a] of Object.entries(d.articles)) add(`art:${n}`, (a.heading + ' ' + a.text).trim());
  for (const s of d.schedules) add(`sch:${s.number}`, (s.title + ' ' + s.text).trim());
  return u;
}

const at = (b, i) => (i >= 0 && i < b.length ? b[i] : 0);
const utf8Boundary = (b, i) => i <= b.length && (i === b.length || !(at(b, i) >= 128 && at(b, i) <= 191));
function combiningAt(b, i) {
  const [b0, b1, b2] = [at(b, i), at(b, i + 1), at(b, i + 2)];
  return (b0 === 0xE0 && b1 === 0xA4 && (b2 <= 0x83 || (b2 >= 0xBA && b2 <= 0xBC) || b2 >= 0xBE)) ||
         (b0 === 0xE0 && b1 === 0xA5 && (b2 <= 0x8F || (b2 >= 0x91 && b2 <= 0x97) || b2 === 0xA2 || b2 === 0xA3)) ||
         (b0 === 0xE2 && b1 === 0x80 && (b2 === 0x8C || b2 === 0x8D));
}
const threeBefore = (b, i, x, y, z) => i >= 3 && at(b, i - 3) === x && at(b, i - 2) === y && at(b, i - 1) === z;
const grapheme = (b, i) => utf8Boundary(b, i) && !combiningAt(b, i) && !threeBefore(b, i, 0xE0, 0xA5, 0x8D) && !threeBefore(b, i, 0xE2, 0x80, 0x8D);
export class EditRejected extends Error {}
export function splice(t, i, old, nw) {
  if (i + old.length > t.length || !t.subarray(i, i + old.length).equals(old)) throw new EditRejected(`the old words are not at byte ${i}`);
  if (!(grapheme(t, i) && grapheme(t, i + old.length) && grapheme(nw, 0) && grapheme(nw, nw.length))) throw new EditRejected(`the cut at byte ${i} is not clean`);
  return Buffer.concat([t.subarray(0, i), nw, t.subarray(i + old.length)]);
}

export function replayAll(doc, base) {
  const out = {};
  for (const [uid, v] of Object.entries(doc.units)) {
    let t = enc(base[uid]), last = 0;
    for (const e of v.edits) {
      if (e.day < last) throw new EditRejected(`${uid}: edit dated ${e.day} after ${last}`);
      last = e.day; t = splice(t, e.pos, enc(e.old), enc(e.new));
    }
    out[uid] = t;
  }
  return out;
}

// the `today` text of every unit as written in the Lean files
function leanToday() {
  const out = {}, dir = 'Nepaleansambidhan/Const/';
  for (const f of readdirSync(dir)) {
    const src = readFileSync(dir + f, 'utf8');
    for (const m of src.matchAll(/\n {2}id := "([^"]+)"[\s\S]*?\n {2}today := some law!"((?:[^"\\]|\\.)*)"/gu)) {
      out[m[1]] = m[2].replace(/\\(.)/gu, (_, c) => ({ n: '\n', r: '\r', t: '\t' }[c] ?? c));
    }
  }
  return out;
}

if (process.argv[1] && process.argv[1].endsWith('agree.mjs')) {
  const doc = read('data/edits.json'), base = units('base'), now = units('ne-2081');
  const js = replayAll(doc, base), lean = leanToday();
  const sha = (b) => createHash('sha256').update(b).digest('hex');
  const py = JSON.parse(execFileSync('python', ['tools/replay.py', '--hashes'], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } }));
  let bad = 0, n = 0;
  for (const uid of Object.keys(doc.units)) {
    n++;
    const a = sha(js[uid]), b = py[uid], c = sha(enc(lean[uid] ?? '')), d = sha(enc(now[uid]));
    if (!(a === b && b === c && c === d && a === doc.units[uid].today)) { bad++; console.log('DISAGREE', uid, a.slice(0, 8), b?.slice(0, 8), c.slice(0, 8), d.slice(0, 8)); }
  }
  console.log(bad ? `${bad} of ${n} units disagree` : `JavaScript, Python and the Lean files agree on all ${n} units`);
  process.exit(bad ? 1 : 0);
}
