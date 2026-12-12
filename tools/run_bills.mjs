// Put bills to the browser engine. Input: JSON file [{name, src}]. Output (stdout): JSON, one result per bill, in the shape tools/agree_bills.py compares.
//   node tools/run_bills.mjs cases.json [dir with index.json and text.json, default _site]
import { readFileSync } from 'node:fs';
import { newLaw, checkBill } from '../site/engine.js';

const [, , casesPath, dir = '_site'] = process.argv;
const index = JSON.parse(readFileSync(`${dir}/index.json`, 'utf8'));
const text = JSON.parse(readFileSync(`${dir}/text.json`, 'utf8'));
const law = newLaw({ text, order: index.order, groups: index.groups, tests: index.tests });
const out = JSON.parse(readFileSync(casesPath, 'utf8')).map((c) => {
  const r = checkBill(law, c.src);
  if (!r.ok) return { ok: false, error: r.error.msg, warnings: r.warnings.map((w) => w.msg) };
  return { ok: true, warnings: r.warnings.map((w) => w.msg), lint: r.lintText, test: r.testText, changed: r.changed.map((x) => [x.id, x.text]) };
});
process.stdout.write(JSON.stringify(out));
