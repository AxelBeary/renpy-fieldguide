// verify/lib.mjs — 验证器共享库
// 各验证器（verify_v7/v8/melodies/taste）只写特殊断言，通用逻辑全部调这里
// 用法:
//   const events = await loadEvents('../scores/x.js', TOTAL);
//   const chk = makeChecker(); const { check } = chk;
//   checkStructure(events, TOTAL, check, { label, banned });
//   const seg = segOf(events);
//   ...特殊断言...
//   process.exit(chk.pass ? 0 : 1);
import { readFileSync, statSync } from 'fs';
import vm from 'vm';
import * as core from '@strudel/core';
import { mini } from '@strudel/mini';

// ── 读盘唯一入口：只认普通文件（目录/FIFO/设备名一律拒），含 NUL 的路径串直接拒 ──
export function readTextFile(p) {
  const s = String(p);
  if (s.includes('\0')) throw new Error('invalid path: embedded NUL');
  if (!statSync(s).isFile()) throw new Error(`not a regular file: ${s}`);
  return readFileSync(s, 'utf8');
}

// ── 加载：transpiler + vm 与 REPL 同构执行，queryArc 取事件 ──
export async function loadEvents(file, total) {
  const src = readTextFile(file);
  const { transpiler } = await import('@strudel/transpiler');
  const { output } = await transpiler(src);
  const m = (str, _loc) => mini(str); // ⚠️ 必须忽略第二参数 sourceOffset，否则出现幽灵音
  const ctx = vm.createContext({ ...core, m, setcpm: () => {} });
  const whole = vm.runInContext(`(() => { ${output} })()`, ctx);
  if (!whole || typeof whole.queryArc !== 'function') throw new Error(`❌ ${file} 不是 Pattern`);
  // ⚠️ onset 过滤：跨 cycle 边界的长音会产生 onset=false 的续响 part（whole 相同）。
  //    浏览器只播 onset=true；不过滤会把续响碎片当独立事件 → 验证误报重复 + MIDI 双音。
  //    （2026-08-24 credits 曲首次用跨界长音触发，探针实测确证。）
  return whole.queryArc(0, total).filter(e => e.hasOnset());
}

// ── 时间工具 ──
export const b = (e) => Number(e.whole.begin);
export const en = (e) => Number(e.whole.end);

// ── 音高工具 ──
export const SEMI = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 };
export const toMidi = (v) => {
  if (typeof v === 'number') return v;
  const mm = String(v).match(/^([a-gA-G])([b#]*)(-?\d+)$/);
  if (!mm) return NaN;
  let pc = SEMI[mm[1].toLowerCase()];
  for (const c of mm[2]) pc += c === '#' ? 1 : -1;
  return (Number(mm[3]) + 1) * 12 + pc;
};
export const pcsOf = (ev) => [...new Set(ev.map(e => toMidi(e.value.note) % 12))].sort((x, y) => x - y);
export const setEq = (a, b2) => JSON.stringify(a) === JSON.stringify(b2);
export const seq = (evs) => evs.sort((x, y) => b(x) - b(y)).map(e => e.value.note).join(' ');

// ── 检查器工厂：统一 ✅/❌ 输出格式与计数 ──
export function makeChecker() {
  let pass = true, n = 0;
  return {
    check(label, ok, detail = '') {
      n++;
      console.log(`${ok ? '✅' : '❌'} ${n}. ${label} ${detail}`);
      if (!ok) pass = false;
    },
    get pass() { return pass; },
    get n() { return n; },
  };
}

// ── 段落筛选：seg(a, z, s?) 返回 begin∈[a,z) 且（可选）音色=s 的事件 ──
export function segOf(events) {
  return (a, z, s) => events.filter(e => b(e) >= a && b(e) < z && (!s || e.value.s === s));
}

// ── 截尾检测（回归守卫）：判据 = 传入的 total 必须等于谱面 arrange() 各段长度之和。
//    传小了 → 尾巴被截掉。这是唯一可靠的判据——事件签名对比法有三个实测过的坑：
//    (1) arrange 无限循环，"查到界外有事件"≠截尾；(2) 固定窗口对比会因交替低音
//    的相位差误报；(3) saw.range/isaw 时变控制按绝对时间取值，循环段必然不同。
//    直接从源码解析段长则以上全免——这也是"参数从谱面解析、不信手工表"铁律的落地。
//    （2026-08-23：启发式连踩三坑后改用源码对比，已实测。）
export function checkTruncation(srcPath, total, check, { label = '' } = {}) {
  const p = label ? `${label} ` : '';
  const src = readTextFile(srcPath);
  const arr = src.match(/arrange\(([\s\S]*)\)\s*$/);
  const realTotal = arr
    ? [...arr[1].matchAll(/\[\s*(\d+)\s*,/g)].reduce((a, m) => a + Number(m[1]), 0)
    : null;
  if (realTotal === null) {
    check(`${p}谱面含 arrange()`, false, '(未找到 arrange，无法判截尾)');
    return;
  }
  check(`${p}total≡谱面总长(${realTotal})`, realTotal === total,
    realTotal === total ? '' : `(传入=${total} ≠ 谱面=${realTotal}，传小截尾/传大多余！)`);
}

// ── 结构完整性三件套：无重复触发 / 无溢出 / 全部 gm_* 音色（+可选禁用音色）──
// 重复 key 含 gain/pan：允许"和弦根音+低音同度"这类设计性同音，只抓真重复
export function checkStructure(events, total, check, { label = '', banned = [] } = {}) {
  const p = label ? `${label} ` : '';
  const seen = new Map(); let dups = 0;
  events.forEach(e => {
    const k = `${b(e)}|${en(e)}|${JSON.stringify(e.value.note)}|${e.value.s}|${e.value.pan ?? 0.5}|${Number(e.value.gain ?? 1).toFixed(2)}`;
    if (seen.has(k)) dups++; seen.set(k, 1);
  });
  check(`${p}无重复触发`, dups === 0, `(${events.length} 事件, ${dups} 重复)`);
  check(`${p}无溢出边界(${total})`, events.filter(e => en(e) > total + 0.01 || b(e) >= total).length === 0);
  const sounds = [...new Set(events.map(e => e.value.s).filter(Boolean).map(String))];
  check(`${p}全部音色 gm_*`, sounds.every(s => s.startsWith('gm_')), `(${sounds.length} 种)`);
  if (banned.length) {
    const found = banned.filter(s => events.some(e => e.value.s === s));
    check(`${p}无禁用音色`, found.length === 0, found.length ? `(发现: ${found.join(',')})` : '');
  }
  return sounds;
}
