// strudel__audit_returns.mjs — 跨段落主题回归率（完成感的核心结构指标）
// 用法：复制到 `<资产根>`\verify\ 下运行 `node strudel__audit_returns.mjs`（依赖 @strudel + lib.mjs）
// 原理：有完成感的曲子，主题会跨段落回归（原样/移调/变奏）。
// 方法：按 arrange 段长切时间轴 → 每段取旋律线（排除打击乐/低音/和弦墙）→
//       音程序列（移调不变）→ 段间归一化相似度聚类 → 回归率
// ⚠️ 已知局限（2026-08-24 实测）：厚配器曲假阴性——"每槽取最高音"会被比主题更高更密的
//    装饰层（竖琴琶音/钟琴）污染，v7 这种教科书主题循环曲会被误判 PARADE。
//    厚配器曲结果只当参考；薄配器曲判定可信。校准用例：v7 应判 JOURNEY。
//    ⚠️ 2026-09-21 实测输出 PARADE，校准失效，见 13 册 D5。
import { readFileSync, readdirSync } from 'fs';
import { loadEvents } from './lib.mjs';

const SCORES = '../scores';
const SEMI = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 };
const toMidi = (v) => {
  if (typeof v === 'number') return v;
  const mm = String(v).match(/^([a-gA-G])([#bs]?)(-?\d+)$/);
  if (!mm) return NaN;
  let pc = SEMI[mm[1].toLowerCase()];
  for (const c of mm[2]) pc += (c === '#' || c === 's') ? 1 : -1;
  return (Number(mm[3]) + 1) * 12 + pc;
};
const DRUM = /^(bd|sd|hh|oh|sh|cb|cp|mt|ht|lt|rim|clap|ride|crash|gm_taiko|gm_timpani|gm_snare|gm_woodblock|gm_tambourine)/;
function parseMeta(src) {
  const cpm = (src.match(/setcpm\(\s*([\d.]+)/) || [])[1];
  const arr = src.match(/arrange\(([\s\S]*)\)\s*$/);
  const segLens = arr ? [...arr[1].matchAll(/\[\s*(\d+)\s*,/g)].map(m => Number(m[1])) : null;
  return { cpm: cpm ? Number(cpm) : null, segLens };
}
// 段内旋律线：排除鼓/超低音/和弦堆叠，按 begin 取每槽最高音
function segLead(events, a, z) {
  const slots = new Map();
  for (const e of events) {
    const bg = Number(e.whole.begin);
    if (bg < a || bg >= z) continue;
    const s = String(e.value.s || '');
    if (DRUM.test(s) || ['bd','sd','hh','oh'].includes(s)) continue;
    const m = toMidi(e.value.note);
    if (Number.isNaN(m) || m < 45) continue;
    const key = bg.toFixed(4);
    if (!slots.has(key)) slots.set(key, []);
    slots.get(key).push(m);
  }
  const ss = [...slots.entries()].sort((x, y) => x[0] - y[0]);
  const line = ss.filter(([, ns]) => ns.length < 3).map(([, ns]) => Math.max(...ns));
  return line;
}
function ivSeq(notes) {
  const ivs = [];
  for (let i = 1; i < notes.length; i++) ivs.push(notes[i] - notes[i - 1]);
  return ivs;
}
// 段间相似度：共同音程 bigram 的重叠计数比（移调不变）
function sim(iv1, iv2) {
  if (iv1.length < 3 || iv2.length < 3) return 0;
  const grams = (ivs) => {
    const g = new Map();
    for (let i = 0; i + 1 < ivs.length; i++) {
      const k = ivs[i] + ',' + ivs[i + 1];
      g.set(k, (g.get(k) || 0) + 1);
    }
    return g;
  };
  const g1 = grams(iv1), g2 = grams(iv2);
  let inter = 0, union = 0;
  const keys = new Set([...g1.keys(), ...g2.keys()]);
  for (const k of keys) {
    const a = g1.get(k) || 0, b = g2.get(k) || 0;
    inter += Math.min(a, b);
    union += Math.max(a, b);
  }
  return union ? inter / union : 0;
}
const files = readdirSync(SCORES).filter(f => f.endsWith('.strudel.js')).sort();
let violations = 0;
console.log(['file', 'segs', 'melodicSegs', 'bestFamily', 'returnRatio', 'verdict'].join('\t'));
for (const f of files) {
  const path = `${SCORES}/${f}`;
  try {
    const src = readFileSync(path, 'utf8');
    const { segLens } = parseMeta(src);
    if (!segLens) { console.log([f.replace('.strudel.js', ''), 0, 0, 0, 0, 'NO_ARRANGE'].join('\t')); continue; }
    const T = segLens.reduce((a, x) => a + x, 0);
    const events = await loadEvents(path, T);
    const bounds = [];
    let acc = 0;
    for (const L of segLens) { bounds.push([acc, acc + L]); acc += L; }
    const segIvs = bounds.map(([a, z]) => ivSeq(segLead(events, a, z)));
    const melodic = segIvs.filter(iv => iv.length >= 3).length;
    if (melodic < 2) { console.log([f.replace('.strudel.js', ''), segLens.length, melodic, 0, 0, 'FEW_MELODIC_SEGS'].join('\t')); continue; }
    const fams = [];
    for (const iv of segIvs) {
      if (iv.length < 3) continue;
      let bestF = -1, bestS = 0.35;
      fams.forEach((fam, i) => {
        for (const ref of fam) {
          const s = sim(iv, ref);
          if (s > bestS) { bestS = s; bestF = i; }
        }
      });
      if (bestF >= 0) fams[bestF].push(iv); else fams.push([iv]);
    }
    fams.sort((a, b) => b.length - a.length);
    const bestFam = fams[0].length;
    const returnRatio = +(bestFam / melodic).toFixed(2);
    const verdict = returnRatio >= 0.6 ? 'JOURNEY' : returnRatio >= 0.4 ? 'PARTIAL' : 'PARADE';
    console.log([f.replace('.strudel.js', ''), segLens.length, melodic, bestFam, returnRatio, verdict].join('\t'));
  } catch (ex) {
    violations++;
    console.log([f.replace('.strudel.js', ''), 0, 0, 0, 0, `ERR:${String(ex.message).slice(0, 40)}`].join('\t'));
  }
}
// 判决尾（样板 gen_phrase_grid.mjs:68）：0 谱或任一加载失败 → 非 0 退出（注：校准失效另见头注释，本处不强制 JOURNEY 断言）
if (files.length === 0 || violations > 0) {
  console.error(`\n违例：${files.length === 0 ? '0 谱可分析' : violations + ' 谱加载失败'} → 退出码 1`);
  process.exit(1);
}
process.exit(0);
