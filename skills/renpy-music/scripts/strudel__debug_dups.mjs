// strudel__debug_dups.mjs — Strudel 乐谱重复触发定位器（newtheme 会话实战工具，复用 3 次）
// 从 verify/ 目录运行（依赖同级 lib.mjs 的 loadEvents/b/en）:
//   node <本脚本路径> ../scores/xxx.strudel.js <totalCycles> [音色] [from] [to]
//
// 输出 1（总是）：所有"完全相同 key"（begin|end|note|s|pan|gain）的事件，按音色分组 + 样本。
//   根因解读表（2026-08 实测）：
//   - 重复 begin 集中在段落起点（整数）= 素材周期不整除段长，或 arrange 段内误用 note("[ch]/N")。
//     slash-slow 在 arrange 段内不改变触发周期，每 cycle 重新触发 → 改写成 note("<[ch]!N>")（尖括号+!重复）。
//     低音根音同理：note("g1/8") → note("<g1!8>")。
//   - 重复 begin 散布在小数位置 = token 数 × slow 系数非整数 cycle（如 17 token slow(8)=8.5），
//     音符跨整数边界被切成两半 → 补 ~ 让 token 数×slow=整数。
//   - 完全相同事件（begin+end+note 全同）成对出现在小数位置 = 槽时值不整除 1 cycle
//     （如 9 槽 slow(8)：周期 8 整除段长但槽时值 8/9 跨界；独立 queryArc 探针不复现，
//     只在 arrange/stack 内出现，2026-08 next 死结实测）→ 槽位数改成 slow 系数的倍数。
// 输出 2（给音色参数时）：该音色在 [from,to) 的精确时序，用于核对期望音序断言。
//
// ⚠️ 探针方法论教训：手动探 mini 语义必须走 transpiler+m()（与 lib.mjs loadEvents 同路径）。
//    裸 vm.runInContext('note("c/8")') 不经过 mini 解析，返回字面字符串 "c/8"，结论全错。
import { loadEvents, b, en } from './lib.mjs';

const file = process.argv[2];
const total = Number(process.argv[3]);
const sound = process.argv[4];
const from = Number(process.argv[5] ?? 0);
const to = Number(process.argv[6] ?? total);
if (!file || !total) {
  console.log('用法: node strudel__debug_dups.mjs <scores/x.strudel.js> <totalCycles> [音色] [from] [to]');
  process.exit(1);
}

const raw = await loadEvents(file, total);
const ev = raw.filter(e => e.value.s && e.value.note !== undefined);

const seen = new Map(); let dups = 0; const dupBySound = {}; const samples = [];
for (const e of ev) {
  const k = `${b(e)}|${en(e)}|${JSON.stringify(e.value.note)}|${e.value.s}|${e.value.pan ?? 0.5}|${Number(e.value.gain ?? 1).toFixed(2)}`;
  if (seen.has(k)) {
    dups++;
    dupBySound[e.value.s] = (dupBySound[e.value.s] || 0) + 1;
    if (samples.length < 10) samples.push(`  begin=${b(e)} end=${en(e)} note=${JSON.stringify(e.value.note)} s=${e.value.s} gain=${e.value.gain}`);
  }
  seen.set(k, e);
}
console.log(`总事件 ${ev.length}, 重复 ${dups}`);
if (dups) {
  console.log('按音色:', dupBySound);
  console.log('样本:');
  samples.forEach(s => console.log(s));
}

if (sound) {
  const list = ev.filter(e => e.value.s === sound && b(e) >= from && b(e) < to).sort((x, y) => b(x) - b(y));
  console.log(`\n${sound} in [${from},${to}): ${list.length} 事件`);
  for (const e of list) {
    console.log(`  [${b(e).toFixed(3)}, ${en(e).toFixed(3)}) ${e.value.note} gain=${e.value.gain} clip=${e.value.clip} rel=${e.value.release}`);
  }
}
// 判决尾（样板 gen_phrase_grid.mjs:68）：避免"没看却报重复 0"的假绿
if (ev.length === 0) {
  console.error('⚠️ 无法判定：解析到 0 个带音色的音符事件（谱子可能未写 .s()，本工具失明），退出码 2');
  process.exit(2);
}
if (dups > 0) process.exit(1);
process.exit(0);
