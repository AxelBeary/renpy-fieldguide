#!/usr/bin/env node
// strudel__gate_score_selftest.mjs -- controls for strudel__gate_score.mjs.
// A gate that has never been seen to fail is not a gate. This builds 7 broken variants of a known-good
// score and asserts the gate rejects every one, while accepting 3 shipped scores untouched.
//
//   node strudel__gate_score_selftest.mjs --asset-root <资产根> [--good <score>] [--good <score>...]
//
// Default positives: <asset-root>/scores/example-project-village-v8.strudel.js, example-project-credits-v1.strudel.js,
// example-project-theme-v7.strudel.js. Mutants are written under <asset-root>/workspace-temp/gate_selftest/.
// ASCII only.

import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'fs';
import { execFileSync } from 'child_process';
import { join, dirname, resolve, relative, isAbsolute, sep } from 'path';
import { fileURLToPath } from 'url';

const argv = process.argv.slice(2);
const opt = (n, d = null) => { const i = argv.indexOf('--' + n); return i >= 0 ? argv[i + 1] : d; };
const all = (n) => { const o = []; argv.forEach((a, i) => { if (a === '--' + n) o.push(argv[i + 1]); }); return o; };

const ROOT = opt('asset-root', '<资产根>');
const HERE = dirname(fileURLToPath(import.meta.url));
const GATE = join(HERE, 'strudel__gate_score.mjs');
const TMP = join(ROOT, 'workspace-temp', 'gate_selftest');
mkdirSync(TMP, { recursive: true });

// Path fence: every path this script derives on its own must stay inside a fixed base
// directory. Absolute names and '..' escapes are refused, so a caller-supplied score
// name or tag cannot redirect a write outside the base.
function inside(base, name) {
  const b = resolve(base);
  const full = resolve(b, name);
  const rel = relative(b, full);
  if (!rel || rel === '..' || rel.startsWith('..' + sep) || isAbsolute(rel)) {
    throw new Error('path escapes base ' + b + ': ' + name);
  }
  return full;
}

let goods = all('good');
if (!goods.length) {
  goods = ['example-project-village-v8.strudel.js', 'example-project-credits-v1.strudel.js', 'example-project-theme-v7.strudel.js']
    .map(f => inside(join(ROOT, 'scores'), f)).filter(existsSync);
}
if (!goods.length) { console.error('no positive-control scores found under ' + join(ROOT, 'scores')); process.exit(2); }

function gate(file, tag) {
  const rep = inside(TMP, tag + '.txt');
  try { execFileSync(process.execPath, [GATE, file, rep, '--asset-root', ROOT], { stdio: 'pipe' }); } catch { }
  const t = existsSync(rep) ? readFileSync(rep, 'utf8') : '';
  const m = t.match(/RESULT: (PASS|FAIL)/);
  const first = (t.match(/^FAIL \| (.+)$/m) || [])[1] || '';
  return { result: m ? m[1] : 'NONE', first };
}

let bad = 0;
const rows = [];
for (const f of goods) {
  const r = gate(f, 'pos-' + f.split(/[\\/]/).pop());
  const ok = r.result === 'PASS';
  if (!ok) bad++;
  rows.push(`${ok ? 'OK  ' : 'FAIL'} | positive ${f.split(/[\\/]/).pop()} -> ${r.result}${ok ? '' : ' (' + r.first + ')'}`);
}

const src = readFileSync(goods[0], 'utf8');
const muts = {
  'neg-offlist-sample': src.replace(/\n/, '\nconst _probeA = s("gm_acoustic_piano");\n'),
  'neg-silent-in-repl': src.replace(/\n/, '\nconst _probeB = s("gm_harp");\n'),
  'neg-illegal-note': src.replace(/\n/, '\nconst _probeC = note("x4");\n'),
  'neg-arrange-broken': src.replace(/\n\)\s*$/, '\n'),
  'neg-no-setcpm': src.replaceAll('setcpm(', 'setcpmm('),
  'neg-empty-file': '',
  'neg-clip-multiplier': src.replace(/\n/, '\nconst _probeD = note("c4").clip(3);\n'),
};
for (const [tag, body] of Object.entries(muts)) {
  const f = inside(TMP, tag + '.strudel.js');
  writeFileSync(f, body, 'utf8');
  const r = gate(f, tag);
  const ok = r.result === 'FAIL';
  if (!ok) bad++;
  rows.push(`${ok ? 'OK  ' : 'FAIL'} | negative ${tag} -> ${r.result}${r.first ? ' (' + r.first + ')' : ''}`);
}

console.log(rows.join('\n'));
console.log('');
console.log(bad === 0 ? 'SELFTEST: PASS (all positives accepted, all negatives caught)' : `SELFTEST: FAIL (${bad} unexpected)`);
process.exit(bad === 0 ? 0 : 1);
