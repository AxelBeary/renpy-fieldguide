// strudel__probe_mood_bias.mjs — 全库情绪偏差普查：验证"都慢慢的丧丧的"
// 从谱面注释提取调式（大调/小调），从 setcpm 提取速度
// 用法：复制到工作区（如 `<资产根>`/verify/）跑 `node strudel__probe_mood_bias.mjs`
//   —— 依赖相对路径 ../scores，无 @strudel 依赖（纯文件扫描）
// 输出：小调起/大调起/未标注计数、≤32cpm 慢速占比、每首 cpm×调性表
// 判读：用户抱怨"慢丧"时拿硬数据回应；注意慢速偏差可能比小调偏差更深
// （2026-08-24 实测 69 首：小调起仅 17 首，但 61% ≤32cpm——大调曲也一样慢）
import { readFileSync, readdirSync } from 'fs';
const files = readdirSync('../scores').filter(f => f.endsWith('.strudel.js')).sort();
let major = 0, minor = 0, unknown = 0;
const rows = [];
for (const f of files) {
  const src = readFileSync(`../scores/${f}`, 'utf8');
  const head = src.slice(0, 1500);
  const cpm = (src.match(/setcpm\(\s*([\d.]+)/) || [])[1];
  const isMinor = /小调/.test(head);
  const isMajor = /大调/.test(head);
  // 注释里常同时出现"转大调"，以首个出现的调性描述为准
  const m1 = head.search(/小调/), m2 = head.search(/大调/);
  let mood;
  if (m1 === -1 && m2 === -1) { mood = '?'; unknown++; }
  else if (m1 !== -1 && (m2 === -1 || m1 < m2)) { mood = 'minor'; minor++; }
  else { mood = 'major'; major++; }
  rows.push([f.replace('.strudel.js', ''), cpm ?? '?', mood]);
}
console.log(`总计 ${files.length} 首 | 小调起 ${minor} | 大调起 ${major} | 未标注 ${unknown}`);
const slow = rows.filter(r => r[1] !== '?' && Number(r[1]) <= 32).length;
console.log(`速度 ≤32cpm（慢速）: ${slow} / ${files.length}`);
console.log('\nfile\tcpm\tmood');
rows.forEach(r => console.log(r.join('\t')));
