#!/usr/bin/env node
// strudel__gate_score.mjs -- L1 static gate for ONE Strudel score (no render, no audio).
// Built to accept work from an external composer / another model / a pasted snippet: it answers
// "can this score be trusted to play and render at all?" before anyone spends a render cycle on it.
//
//   node strudel__gate_score.mjs <score.strudel.js> <report.txt> [--asset-root <资产根>] [--whitelist <json>]
//
// Exit 0 = PASS, 1 = FAIL. The report ends with "RESULT: PASS" or "RESULT: FAIL".
//
// What it checks (each one is a failure mode actually observed in this library):
//   * file shape / setcpm appears exactly once OUTSIDE comments / arrange is the final expression
//   * arrange segment lengths sum to a sane cycle total
//   * every s("...") name is on the derived safe whitelist (plays AND renders) or is a drum
//   * every note() token is a legal pitch or drum (an illegal token silences the whole line)
//   * banned constructs: .transpose() / n("...") / .scale() / bare .clip(N>1) / raw oscillators / .hp()
//   * raw-file corruption markers: literal backslash-u escapes, private-use-area characters
//   * headless load via the asset root's verify/lib.mjs: events must be NON-ZERO, none outside [0,total],
//     no duplicate triggers, every runtime sample resolved, gain layering sane, mean dynamic above the
//     whisper floor (threshold calibrated against the shipped library, not guessed).
//
// Requires: the asset root's verify/node_modules (@strudel/*) because lib.mjs imports them; that is why
// the gate lives here but loads lib.mjs from the asset root. ASCII only.

import { readFileSync, writeFileSync, existsSync, mkdirSync, statSync } from 'fs';
import { dirname, join } from 'path';
import { pathToFileURL } from 'url';

const argv = process.argv.slice(2);
const opt = (n, d = null) => { const i = argv.indexOf('--' + n); return i >= 0 ? argv[i + 1] : d; };
const file = argv[0];
const report = argv[1] || (file ? file + '.gate.txt' : null);
if (!file || !report) { console.error('usage: node strudel__gate_score.mjs <score.strudel.js> <report.txt> [--asset-root <dir>] [--whitelist <json>]'); process.exit(2); }

const ROOT = opt('asset-root', process.env.AIMUSIC_ROOT || '<资产根>');
const WL_PATH = opt('whitelist', [join(ROOT, 'verify', 'safe-whitelist.json'), join(ROOT, 'verify', 'brain-whitelist.json')].find(p => existsSync(p)) || join(ROOT, 'verify', 'safe-whitelist.json'));
const LIB_PATH = join(ROOT, 'verify', 'lib.mjs');

const L = [];
let pass = true;
const chk = (ok, label, detail = '') => { L.push(`${ok ? 'OK  ' : 'FAIL'} | ${label}${detail ? ' | ' + detail : ''}`); if (!ok) pass = false; };
const info = (label, detail = '') => L.push(`INFO | ${label}${detail ? ' | ' + detail : ''}`);

if (!existsSync(WL_PATH)) { console.error('missing whitelist: ' + WL_PATH + '\nrun strudel__safe_whitelist.mjs first'); process.exit(2); }
const WL = JSON.parse(readFileSync(WL_PATH, 'utf8'));
const WL_SET = new Set(WL.names || []);
const DRUMS = new Set(['bd', 'sd', 'hh', 'oh', 'cb']);
const PITCH = /^[a-gA-G](b|#){0,2}-?[0-9]$/;
const OPERATORS = new Set(['~', ',', '[', ']', '(', ')', '<', '>', '{', '}', '*', '/', ':', '.', '-', '!', '?', '@', '_', '$', '+']);
const isOperatorOnly = (t) => [...t].every(c => OPERATORS.has(c));

function stripComments(s) {
  let out = '', i = 0, inS = null, inL = false, inB = false;
  while (i < s.length) {
    const c = s[i], n = s[i + 1];
    if (inL) { if (c === '\n') { inL = false; out += c; } i++; continue; }
    if (inB) { if (c === '*' && n === '/') { inB = false; i += 2; } else { if (c === '\n') out += c; i++; } continue; }
    if (inS) { out += c; if (c === '\\') { out += n || ''; i += 2; continue; } if (c === inS) inS = null; i++; continue; }
    if (c === '/' && n === '/') { inL = true; i += 2; continue; }
    if (c === '/' && n === '*') { inB = true; i += 2; continue; }
    if (c === '"' || c === "'" || c === '`') { inS = c; out += c; i++; continue; }
    out += c; i++;
  }
  return out;
}
const tokenize = (str) => str.split(/[\s,<>\[\]{}()*!?@:.]+/).map(t => t.trim()).filter(Boolean);

const fileStat = (() => { try { return statSync(file); } catch { return null; } })();
if (!fileStat || !fileStat.isFile()) { writeFileSync(report, `missing file or not a regular file: ${file}\nRESULT: FAIL\n`); console.log('missing file: ' + file); process.exit(1); }
const raw = readFileSync(file, 'utf8');
const code = stripComments(raw);
const bytes = Buffer.byteLength(raw);

L.push('# GATE REPORT (L1 static, no render)');
L.push(`file: ${file}`);
L.push(`bytes: ${bytes} | lines: ${raw.split(/\r?\n/).length}`);
L.push(`whitelist: ${WL_PATH} (${WL_SET.size} names)`);
L.push('');

// ---- 1 shape
chk(bytes > 500, 'file non-trivial', `${bytes} bytes`);
chk(/^\s*(\/\/|setcpm)/.test(raw), 'opens with comment block or setcpm', JSON.stringify(raw.split(/\r?\n/)[0].slice(0, 40)));

// ---- 2 setcpm / arrange (comment-stripped)
const cpmAll = [...code.matchAll(/setcpm\(\s*([0-9.]+)\s*\)/g)];
chk(cpmAll.length === 1, 'setcpm() appears exactly once outside comments', `${cpmAll.length}`);
const cpm = cpmAll.length ? Number(cpmAll[0][1]) : null;
const arrEnd = raw.match(/arrange\(([\s\S]*)\)\s*;?\s*$/);
chk(!!arrEnd, 'arrange() is the final top-level expression');
let total = null;
if (arrEnd) {
  const segs = [...arrEnd[1].matchAll(/\[\s*([0-9]+)\s*,/g)].map(m => Number(m[1]));
  total = segs.reduce((a, x) => a + x, 0);
  chk(segs.length >= 2, 'arrange() has >=2 segments', `${segs.length} segments`);
  chk(segs.every(s => s > 0), 'all segment lengths > 0', segs.join('+'));
  chk(total >= 8 && total <= 400, 'cycle total in sane range', String(total));
}
const head = raw.split(/\r?\n/).slice(0, 30).join('\n');
info('header mentions cpm', /cpm/i.test(head) ? 'yes' : 'no');
info('header mentions key/mode', /调|major|minor|lydian|dorian|mixolydian|phrygian|aeolian/.test(head) ? 'yes' : 'no');
info('header mentions length', /时长|min|sec|'|"/.test(head) ? 'yes' : 'no');

// ---- 3 banned constructs
const banned = [
  [/\.transpose\(/, '.transpose() (needs @strudel/tonal; use .add(note(n)) instead)'],
  [/[^A-Za-z0-9_]n\(\s*["'`]/, 'n("...") melody notation (use note("...") instead)'],
  [/\.scale\(/, '.scale()'],
  [/\.clip\(\s*([2-9]|[1-9][0-9])\s*\)/, 'bare .clip(N>1)'],
  [/\b(sawtooth|square|triangle|supersaw)\b(?!\s*\()/, 'raw oscillator waveform name'],
  [/\.hp\(/, '.hp() (write .hpf())'],
];
for (const [re, label] of banned) chk(!re.test(code), 'not used: ' + label);

// ---- 3b raw corruption markers
chk(!/\\u[0-9a-fA-F]{4}/.test(raw), 'no literal backslash-u escape sequence in raw file');
chk(!/[\uE000-\uF8FF]/.test(raw), 'no private-use-area character in raw file');

// ---- 4 sound names
const sArgs = [...code.matchAll(/\bs\(\s*["'`]([^"'`\n]*)["'`]\s*\)/g)].map(m => m[1]);
const soundToks = [...new Set(sArgs.flatMap(tokenize))];
const badSounds = soundToks.filter(s => !WL_SET.has(s) && !DRUMS.has(s) && !/^\d+$/.test(s) && !isOperatorOnly(s));
chk(soundToks.length > 0, 's("...") present with names (non-zero control)', `${sArgs.length} calls`);
chk(badSounds.length === 0, 'every s() name is on the safe whitelist or a drum', badSounds.length ? 'off-list: ' + badSounds.join(',') : `${soundToks.length} distinct`);

// ---- 5 note tokens
const nArgs = [...code.matchAll(/note\(\s*["'`]([^"'`\n]*)["'`]\s*\)/g)].map(m => m[1]);
chk(nArgs.length > 0, 'note("...") literals present', `${nArgs.length} calls`);
const bad = new Set(); const good = new Set();
for (const ns of nArgs) {
  for (const tok of tokenize(ns)) {
    if (PITCH.test(tok) || DRUMS.has(tok) || /^\d+$/.test(tok)) { good.add(tok); continue; }
    if (isOperatorOnly(tok)) continue;
    bad.add(tok);
  }
}
chk(bad.size === 0, 'every note token is a legal pitch or drum', bad.size ? 'offenders: ' + [...bad].join(' ') : `${good.size} distinct tokens`);
const jsVarNotes = [...code.matchAll(/note\(\s*([A-Za-z_$][A-Za-z0-9_$]*)/g)].map(m => m[1]);
if (jsVarNotes.length) info('note(<variable>) calls (allowed when the variable holds a JS string pattern)', `${jsVarNotes.length}: ${[...new Set(jsVarNotes)].slice(0, 6).join(',')}`);

// ---- 6 math
if (total && cpm) {
  const secs = total * 60 / cpm;
  chk(secs > 20 && secs < 420, 'derived duration in sane range', `${secs.toFixed(1)}s (${total} cycles @ ${cpm} cpm)`);
  L.push(`INFO | score duration ${Math.floor(secs / 60)}m${String(Math.round(secs % 60)).padStart(2, '0')}s  (the rendered WAV will be LONGER: last-note release + 2-cycle end-of-track + reverb tail)`);
}

// ---- 7 headless load
if (total) {
  if (!existsSync(LIB_PATH)) {
    chk(false, 'asset-root lib.mjs found', LIB_PATH);
  } else {
    try {
      const { loadEvents, b, en } = await import(pathToFileURL(LIB_PATH).href);
      const ev = await loadEvents(file, total);
      chk(ev.length > 0, 'headless load yields events (non-zero control)', `${ev.length} events`);
      const overflow = ev.filter(e => en(e) > total + 0.01 || b(e) >= total).length;
      chk(overflow === 0, 'no events outside [0,total]', `${overflow}`);
      const seen = new Map(); let dups = 0;
      ev.forEach(e => { const k = `${b(e)}|${en(e)}|${JSON.stringify(e.value.note)}|${e.value.s}|${Number(e.value.gain ?? 1).toFixed(2)}`; if (seen.has(k)) dups++; seen.set(k, 1); });
      chk(dups === 0, 'no duplicate triggers', `${dups} dups / ${ev.length} events`);
      const evSounds = [...new Set(ev.map(e => String(e.value.s || '')))].filter(Boolean);
      const unknown = evSounds.filter(s => !WL_SET.has(s) && !DRUMS.has(s));
      chk(unknown.length === 0, 'runtime sample names all resolved', unknown.length ? unknown.join(',') : `${evSounds.length} distinct`);
      const loud = ev.filter(e => Number(e.value.gain ?? 1) > 0.6).length;
      chk(loud / ev.length < 0.5, 'gain layering sane (<=50% of events above 0.6)', `${loud}/${ev.length}`);
      // velocity := gain*127 (pipeline source), shown here as gain*64 for readability.
      // Floor 5/64 because the 74 shipped scores measure 6.75 (min) .. 35 (max) on this scale:
      // anything under it is quieter than every score the user has ever accepted.
      const vel = ev.map(e => Math.round(Number(e.value.gain ?? 1) * 64));
      const avg = vel.reduce((a, x) => a + x, 0) / vel.length;
      chk(avg >= 5, 'mean dynamic above whisper floor (>=5/64; shipped-library min 6.75)', `${avg.toFixed(1)}/64`);
    } catch (e) {
      chk(false, 'headless load did not throw', String(e.message).slice(0, 300).replace(/\n/g, ' '));
    }
  }
} else {
  chk(false, 'cycle total parseable (needed for headless load)');
}

L.push('');
L.push(`RESULT: ${pass ? 'PASS' : 'FAIL'}`);
mkdirSync(dirname(report), { recursive: true });
writeFileSync(report, L.join('\n') + '\n', 'utf8');
console.log(L.join('\n'));
process.exit(pass ? 0 : 1);
