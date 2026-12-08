#!/usr/bin/env node
// strudel__safe_whitelist.mjs -- derive the SAFE sample-name whitelist for this asset root.
//
// WHY: two independent name tables exist and they disagree, which produces two different failures:
//   A) strudel.cc playable set = the key set of strudel's package/gm.mjs        (browser side)
//   B) renderable set         = PROGRAMS keys in pipeline/strudel_to_midi.py     (MIDI side)
//   * a name only in B  -> silence in the browser REPL (e.g. gm_harp in this library)
//   * a name only in A  -> MIDI render raises KeyError (e.g. gm_acoustic_piano)
// Only the INTERSECTION is safe for a score that must both play and render.
//
// Measured 2026-10-17 on `<资产根>`: A=125, B=50, intersection=49.
//
// Usage (any cwd):
//   node strudel__safe_whitelist.mjs --asset-root `<资产根>`
//   node strudel__safe_whitelist.mjs --gm <gm.mjs> --to-midi <strudel_to_midi.py> --out-json <p> --out-txt <p>
//
// Outputs a JSON ({names, neverUse_silentInRepl, neverUse_renderUnbreakable, sources}) and a text card
// meant to be pasted into a brief for an external composer.
// ASCII only.

import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'fs';
import { dirname, join } from 'path';

const argv = process.argv.slice(2);
const opt = (n, d = null) => { const i = argv.indexOf('--' + n); return i >= 0 ? argv[i + 1] : d; };

const assetRoot = opt('asset-root');
const gmPath = opt('gm') || (assetRoot ? join(assetRoot, 'verify', 'package', 'gm.mjs') : null);
const pyPath = opt('to-midi') || (assetRoot ? join(assetRoot, 'pipeline', 'strudel_to_midi.py') : null);
if (!gmPath || !pyPath) {
  console.error('need --asset-root, or both --gm and --to-midi');
  process.exit(2);
}
for (const p of [gmPath, pyPath]) if (!existsSync(p)) { console.error('missing: ' + p); process.exit(2); }

const gmSrc = readFileSync(gmPath, 'utf8');
// gm.mjs is `export default { gm_name: [ ...samples... ], ... }`; commented-out keys must NOT count.
const gmNoComments = gmSrc.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:])\/\/[^\n]*/g, '$1');
const gmKeys = new Set([...gmNoComments.matchAll(/(?:^|[\s,{])(gm_[a-z0-9_]+)\s*:/g)].map(m => m[1]));

const pySrc = readFileSync(pyPath, 'utf8');
const pyKeys = new Set([...pySrc.matchAll(/"(gm_[a-z0-9_]+)"\s*:\s*\d+/g)].map(m => m[1]));

const safe = [...gmKeys].filter(k => pyKeys.has(k)).sort();
const silentInRepl = [...pyKeys].filter(k => !gmKeys.has(k)).sort();
const renderBreak = [...gmKeys].filter(k => !pyKeys.has(k)).sort();

const payload = {
  generatedAt: new Date().toISOString(),
  sources: { browser_gm_mjs: gmPath, render_programs_py: pyPath },
  counts: { browser: gmKeys.size, render: pyKeys.size, safe: safe.length, silentInRepl: silentInRepl.length, renderBreak: renderBreak.length },
  names: safe,
  neverUse_silentInRepl: silentInRepl,
  neverUse_renderUnbreakable: renderBreak,
};

const outJson = opt('out-json') || join(assetRoot || '.', 'verify', 'safe-whitelist.json');
const outTxt = opt('out-txt') || join(assetRoot || '.', 'verify', 'safe-whitelist.txt');
for (const p of [outJson, outTxt]) mkdirSync(dirname(p), { recursive: true });
writeFileSync(outJson, JSON.stringify(payload, null, 2), 'utf8');

const card = [
  '# SAFE SAMPLE WHITELIST (machine-derived; do not hand-edit)',
  `# A = strudel.cc playable (keys of ${gmPath.split(/[\\/]/).pop()}): ${gmKeys.size} names`,
  `# B = renderable (PROGRAMS in ${pyPath.split(/[\\/]/).pop()}): ${pyKeys.size} names`,
  `# SAFE = A and B -> ${safe.length} names. Use only these in s("...").`,
  '',
  safe.join(', '),
  '',
  '# BANNED - A only (plays in the REPL, breaks the MIDI render):',
  renderBreak.join(', ') || '(none)',
  '',
  '# BANNED - B only (renders, but is SILENT in the browser REPL):',
  silentInRepl.join(', ') || '(none)',
  '',
  '# drums allowed: bd sd hh oh cb',
].join('\n');
writeFileSync(outTxt, card, 'utf8');

console.log(`browser=${gmKeys.size} render=${pyKeys.size} SAFE=${safe.length} silentInRepl=${silentInRepl.length} renderBreak=${renderBreak.length}`);
console.log(`silentInRepl (B only): ${silentInRepl.join(', ') || '(none)'}`);
console.log(`wrote ${outJson}`);
console.log(`wrote ${outTxt}`);
console.log(`SAFE: ${safe.join(', ')}`);
