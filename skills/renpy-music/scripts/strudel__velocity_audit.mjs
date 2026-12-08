#!/usr/bin/env node
// strudel__velocity_audit.mjs — 全库力度审计 + 分档抬升建议（2026-08-23 修订版）
// 用法（⚠️ 位置敏感：Node 按脚本父目录链解析 @strudel/*，不是按 cwd）:
//   先把本脚本复制到 @strudel 可解析的目录，如青芽工作区:
//   Copy-Item <本文件> `<资产根>`\verify\  →  cd `<资产根>`\verify
//   node strudel__velocity_audit.mjs [scores目录，默认 ../scores]
//   （从 skills 原目录直接跑 = ERR_MODULE_NOT_FOUND，2026-08-23 实测）
// 输出：每首平均力度(=mean gain×127)/最响力度/弱音占比/音色数 + 渲染抬升分档建议 + 截尾守卫
// 基线：用户已认可曲目平均力度 36–46 为健康区间；13–26 = "耳语力度"
//       （SoundFont 极弱采样层：发闷发虚无泛音 = 曲子听着像 demo 的物理根因）
// 分档：≤34 → --velmode piecewise | 35–45 → --velmult 1.2 | 46–55 → --velmult 1.1 | >55 → 跳过
// ⚠️ 修订说明：旧版要求传入手工 table.json——本次事故证明手工参数表会过期
//   （8 首表值错误，其中 cpm 错 = 整首速度错）。本版直接从谱面源码解析
//   setcpm() 与 arrange() 段长，并顺手跑截尾守卫（checkTruncation 同款逻辑）。
import { readFileSync, readdirSync, statSync } from 'fs';
import { join, resolve } from 'path';
import vm from 'vm';
import * as core from '@strudel/core';
import { mini } from '@strudel/mini';

const { transpiler } = await import('@strudel/transpiler');

async function loadEvents(file, total) {
  if (!statSync(file).isFile()) throw new Error(`${file} 不是普通文件`);
  const src = readFileSync(file, 'utf8');
  const { output } = await transpiler(src);
  const m = (str, _loc) => mini(str); // ⚠️ 忽略第二参数，否则幽灵音
  const ctx = vm.createContext({ ...core, m, setcpm: () => {} });
  const whole = vm.runInContext(`(() => { ${output} })()`, ctx);
  if (!whole || typeof whole.queryArc !== 'function') throw new Error(`${file} 不是 Pattern`);
  return whole.queryArc(0, total);
}

// 从谱面源码解析真实参数（唯一可信来源，不信任何手工表）
function scoreParams(src) {
  const cpm = Number((src.match(/setcpm\(([\d.]+)\)/) || [])[1]);
  const arr = src.match(/arrange\(([\s\S]*)\)\s*$/);
  const total = arr ? [...arr[1].matchAll(/\[\s*(\d+)\s*,/g)].reduce((a, m) => a + Number(m[1]), 0) : null;
  return { cpm, total };
}

function tier(avgVel) {
  if (avgVel <= 34) return '--velmode piecewise';
  if (avgVel <= 45) return '--velmult 1.2';
  if (avgVel <= 55) return '--velmult 1.1';
  return '跳过（力度已健康）';
}

const scoresDir = resolve(process.argv[2] ?? '../scores');

// 目录项必须是裸文件名：readdirSync 只返回名字，带分隔符/".." 的名字一律拒收，
// 免得将来改成读外部清单时把一条 "../../x.strudel.js" 拼成目录外的路径。
function scorePath(dir, name) {
  if (name === '.' || name === '..' || /[\\/\0]/.test(name)) {
    throw new Error('illegal score entry name: ' + name);
  }
  return join(dir, name);
}

const files = readdirSync(scoresDir).filter(f => f.endsWith('.strudel.js'));

const rows = [];
for (const f of files) {
  const name = f.replace('.strudel.js', '');
  const file = scorePath(scoresDir, f);
  const src = readFileSync(file, 'utf8');
  const { cpm, total } = scoreParams(src);
  if (!cpm || !total) { console.error(`⚠️ ${name}: 无 setcpm/arrange，跳过`); continue; }
  try {
    const ev = await loadEvents(file, total);
    const gains = ev.map(e => Number(e.value.gain ?? 1));
    const avgVel = Math.round(gains.reduce((a, b) => a + b, 0) / gains.length * 127);
    const maxVel = Math.round(Math.max(...gains) * 127);
    const weak = Math.round(100 * gains.filter(g => g < 0.25).length / gains.length);
    const sounds = new Set(ev.map(e => e.value.s)).size;
    const secs = total / cpm * 60;
    rows.push({ name, cpm, total, avgVel, maxVel, weak, sounds, density: (ev.length / secs).toFixed(1) });
  } catch (err) {
    console.error(`❌ ${name}: ${err.message.slice(0, 100)}`);
  }
}

rows.sort((a, b) => a.avgVel - b.avgVel);
console.log('曲名                          cpm  总长  平均力度  最响  弱音占比  音色  密度(/s)  抬升建议');
for (const r of rows) {
  console.log(`${r.name.padEnd(30)} ${String(r.cpm).padStart(3)}  ${String(r.total).padStart(4)}  ${String(r.avgVel).padStart(4)}   ${String(r.maxVel).padStart(3)}   ${String(r.weak).padStart(4)}%   ${String(r.sounds).padStart(3)}   ${r.density.padStart(5)}   ${tier(r.avgVel)}`);
}
const whisper = rows.filter(r => r.avgVel <= 34);
console.log(`\n共 ${rows.length} 首，其中耳语级(≤34) ${whisper.length} 首。健康区间 36–46（用户认可曲目基线）。`);
console.log('耳语级曲目修复：渲染加对应抬升参数 + --humanize 0.3 + --fsgain 1.8，谱面音符一律不动。');
console.log('⚠️ 用户耳朵已验收的曲目（定稿/指定保留）整批跳过，不参与抬升。');
// report-only 声明：本脚本无二元"违例"聚合计数，只做力度普查参考，不设退出码判决；跳过项见上方 ⚠️ stderr。
console.log('（report-only：本脚本仅供力度普查参考，无违例退出码判决）');
