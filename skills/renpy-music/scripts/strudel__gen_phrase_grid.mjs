// strudel__gen_phrase_grid.mjs — 从（拍点, 音名, 时值）设计表生成 mini-notation + legato 串，
// 并对照无头引擎逐事件验证。杜绝手敲槽位网格（手敲 16 槽网格+legato 串
// 在 2026-08-24 hum-2 会话连错两次，生成器一次过）。
//
// 用法（从 verify/ 目录，依赖同级 lib.mjs）：
//   1. 复制本文件，填 design 对象：每个乐句 = [[句内拍点, 音名, 时值(拍)], ...]
//   2. node strudel__gen_phrase_grid.mjs
//   3. 输出：每句的 mini 串 + legato 串（原样贴进谱子）+ 逐音对照表（全 ✅ 才能用）
//
// 网格约定：每乐句 8 拍 = 16 个八分音符槽（1 槽 = 0.5 拍），.slow(2) → 16 槽 = 2 cycles。
// 长音写法：音占 1 槽 + 该槽 legato = 时值/槽长；其余槽填 ~。
// ❌ 禁用 `!n` 延长（实测 = 重复触发）；`~!n` 延长休止可用但本生成器不需要它。
//
// 验证口径：起拍（拍）+ 音名 + 真实时值（事件边界 × clip），与验证器同口径。
import { loadEvents, b, en } from './lib.mjs';
import { writeFileSync, unlinkSync } from 'fs';

// ── 在这里填设计（示例 = hum-2 句1：叹息→上行，弱起 A B 接顶点）──
const design = {
  ph1: [
    [0.0, 'e4', 1.0], [1.0, 'd4', 0.5], [1.5, 'c4', 2.5],
    [4.0, 'd4', 0.5], [4.5, 'e4', 0.5], [5.0, 'f4', 1.0], [6.0, 'g4', 1.0],
    [7.0, 'a4', 0.5], [7.5, 'b4', 0.5],
  ],
};

const SLOTS = 16;          // 每句槽数（8 拍 × 2 八分/拍）
const SLOT_BEATS = 0.5;    // 每槽拍数
const TMP = './probe_tmp_gen.strudel.js';

function build(phrase) {
  const notes = new Array(SLOTS).fill('~');
  const legs = new Array(SLOTS).fill(1);
  for (const [beat, name, dur] of phrase) {
    const slot = Math.round(beat / SLOT_BEATS);
    if (notes[slot] !== '~') throw new Error(`槽 ${slot} 冲突: ${notes[slot]} vs ${name}`);
    if (beat + dur > SLOTS * SLOT_BEATS + 0.001) throw new Error(`${name}@拍${beat} 越过句尾(${beat + dur})`);
    notes[slot] = name;
    legs[slot] = Math.round(dur / SLOT_BEATS);
  }
  return { mini: notes.join(' '), legato: legs.join(' ') };
}

let allOk = true;
const out = {};
for (const [k, phrase] of Object.entries(design)) {
  const { mini, legato } = build(phrase);
  out[k] = { mini, legato };
  writeFileSync(TMP, `note("${mini}").legato("${legato}").slow(2)\n`);
  const evs = (await loadEvents(TMP, 2)).sort((x, y) => b(x) - b(y));
  console.log(`\n── ${k}: ${evs.length} 事件 (期望 ${phrase.length})`);
  console.log(`   mini:   ${mini}`);
  console.log(`   legato: ${legato}`);
  if (evs.length !== phrase.length) allOk = false;
  phrase.forEach(([beat, name, dur], i) => {
    const e = evs[i];
    if (!e) { console.log(`  ❌ 缺 ${name}`); allOk = false; return; }
    const gs = b(e) * 4, gm = e.value.note, gd = (en(e) - b(e)) * 4 * Number(e.value.clip ?? 1);
    const good = Math.abs(gs - beat) < 0.01 && gm === name && Math.abs(gd - dur) < 0.02;
    if (!good) allOk = false;
    console.log(`  ${good ? '✅' : '❌'} ${name} 拍${gs} 长${dur} | 实得 ${gm} 拍${gs} 长${gd.toFixed(2)}`);
  });
}
unlinkSync(TMP);
console.log(`\n${allOk ? '🎉 全部乐句骨架验证通过，素材可贴进总谱' : '💥 有偏差——改设计表后重跑'}`);
console.log('\n=== 复制用的素材 ===');
for (const [k, v] of Object.entries(out)) console.log(`${k}N = "${v.mini}"\n${k}L = "${v.legato}"\n`);
process.exit(allOk ? 0 : 1);
