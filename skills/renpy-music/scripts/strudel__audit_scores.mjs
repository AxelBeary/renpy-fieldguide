// strudel__audit_scores.mjs — 全库谱面音乐性体检（旋律声部量化）
// 用法：复制到 `<资产根>`\verify\ 下运行 `node strudel__audit_scores.mjs`（依赖 @strudel + lib.mjs）
// 对每份谱子无头加载，按音色分声部，量化旋律性指标，输出 TSV 分诊表
// 判据（探针实测校准，非猜）：
//   旋律声部 = 单音顶层线：音域5-30半音、密度0.8-6音/小节、级进率≥30%、有长音或气口
//   琶音墙 = ≥7音/小节 且 几乎无长音
//   和声垫 = 同begin≥3音堆叠占多数
// ⚠️ 已知盲区：打击乐旋律（木鱼）/低音承载主题（contrabass）会被标"旋律"但非真顶层线，看 detail 列
import { readFileSync, readdirSync } from 'fs';
import { loadEvents } from './lib.mjs';

const SCORES = '../scores';

function parseMeta(src) {
  const cpm = (src.match(/setcpm\(\s*([\d.]+)/) || [])[1];
  const arr = src.match(/arrange\(([\s\S]*)\)\s*$/);
  const total = arr
    ? [...arr[1].matchAll(/\[\s*(\d+)\s*,/g)].reduce((a, m) => a + Number(m[1]), 0)
    : null;
  return { cpm: cpm ? Number(cpm) : null, total };
}

const SEMI = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 };
const toMidi = (v) => {
  if (typeof v === 'number') return v;
  const mm = String(v).match(/^([a-gA-G])([#bs]?)(-?\d+)$/);
  if (!mm) return NaN;
  let pc = SEMI[mm[1].toLowerCase()];
  for (const c of mm[2]) pc += (c === '#' || c === 's') ? 1 : -1;
  return (Number(mm[3]) + 1) * 12 + pc;
};

function analyzeVoice(evts, total) {
  const slots = new Map();
  let chordStacks = 0;
  for (const e of evts) {
    const bg = Number(e.whole.begin);
    const m = toMidi(e.value.note);
    if (Number.isNaN(m)) continue;
    const key = bg.toFixed(4);
    if (!slots.has(key)) slots.set(key, { begin: bg, notes: [], durs: [] });
    slots.get(key).notes.push(m);
    slots.get(key).durs.push(Number(e.whole.end) - bg);
  }
  const ss = [...slots.values()].sort((a, z) => a.begin - z.begin);
  if (ss.length < 3) return null;
  for (const s of ss) if (s.notes.length >= 3) chordStacks++;
  const chordRatio = chordStacks / ss.length;
  const tops = ss.map(s => Math.max(...s.notes));
  const range = Math.max(...tops) - Math.min(...tops);
  let step = 0, rep = 0, ivs = 0;
  for (let i = 1; i < tops.length; i++) {
    const iv = Math.abs(tops[i] - tops[i - 1]);
    ivs++;
    if (iv === 0) rep++;
    else if (iv <= 2) step++;
  }
  const stepPct = ivs ? (step + rep) / ivs : 0;
  const slotDurs = ss.map(s => Math.max(...s.durs));
  const avgDur = slotDurs.reduce((a, x) => a + x, 0) / slotDurs.length;
  const longPct = slotDurs.filter(d => d >= 0.45).length / slotDurs.length;
  let maxGap = 0;
  for (let i = 1; i < ss.length; i++) maxGap = Math.max(maxGap, ss[i].begin - ss[i - 1].begin);
  const npc = ss.length / total;
  return {
    n: ss.length, range, npc: +npc.toFixed(2),
    stepPct: +stepPct.toFixed(2),
    avgDur: +avgDur.toFixed(2), longPct: +longPct.toFixed(2),
    maxGap: +maxGap.toFixed(2), chordRatio: +chordRatio.toFixed(2),
  };
}

function classify(v) {
  if (!v) return '-';
  if (v.chordRatio >= 0.5) return 'pad';
  if (v.npc >= 7 && v.longPct <= 0.05) return 'arp';
  if (v.n >= 8 && v.range >= 5 && v.range <= 30 && v.npc >= 0.8 && v.npc <= 6
      && v.stepPct >= 0.30 && (v.longPct >= 0.12 || v.maxGap >= 0.75)) return 'MELODY';
  if (v.n >= 8 && v.range >= 5 && v.stepPct >= 0.30) return 'mel-ish';
  return 'other';
}

const files = readdirSync(SCORES).filter(f => f.endsWith('.strudel.js')).sort();
let violations = 0;
console.log(['file', 'cpm', 'cycles', 'dur_s', 'events', 'melodyVoices', 'melodyDetail', 'arpVoices', 'padVoices', 'maxGapAll', 'status'].join('\t'));
for (const f of files) {
  const path = `${SCORES}/${f}`;
  try {
    const src = readFileSync(path, 'utf8');
    const { cpm, total } = parseMeta(src);
    const T = total ?? 16;
    const events = await loadEvents(path, T);
    const byS = new Map();
    for (const e of events) {
      const s = String(e.value.s || 'unscored');
      if (!byS.has(s)) byS.set(s, []);
      byS.get(s).push(e);
    }
    const voices = [...byS.entries()].map(([s, ev]) => [s, analyzeVoice(ev, T)]);
    const mel = voices.filter(([, v]) => classify(v) === 'MELODY');
    const melish = voices.filter(([, v]) => classify(v) === 'mel-ish');
    const arp = voices.filter(([, v]) => classify(v) === 'arp');
    const pad = voices.filter(([, v]) => classify(v) === 'pad');
    const onsets = events.map(e => Number(e.whole.begin)).sort((a, z) => a - z);
    let maxGapAll = 0;
    for (let i = 1; i < onsets.length; i++) maxGapAll = Math.max(maxGapAll, onsets[i] - onsets[i - 1]);
    const dur = cpm ? Math.round(T / cpm * 60) : '?';
    const status = mel.length ? 'HAS_MELODY' : (melish.length ? 'MEL_WEAK' : 'NO_MELODY');
    const detail = mel.map(([s, v]) => `${s.replace('gm_', '')}(域${v.range},级${v.stepPct},长${v.longPct},气${v.maxGap})`).join('; ');
    console.log([f.replace('.strudel.js', ''), cpm ?? '?', T, dur, events.length,
      mel.length, detail || (melish.map(([s]) => s.replace('gm_', '')).join(',') + '(mel-ish)'),
      arp.length, pad.length, maxGapAll.toFixed(2), status].join('\t'));
  } catch (ex) {
    violations++;
    console.log([f.replace('.strudel.js', ''), '?', '?', '?', 0, 0, '', 0, 0, 0, `LOAD_ERR:${String(ex.message).slice(0, 60)}`].join('\t'));
  }
}
// 判决尾（样板 gen_phrase_grid.mjs:68）：0 谱或任一加载失败 → 非 0 退出，不静默假绿
if (files.length === 0 || violations > 0) {
  console.error(`\n违例：${files.length === 0 ? '0 谱可分析' : violations + ' 谱加载失败'} → 退出码 1`);
  process.exit(1);
}
process.exit(0);
