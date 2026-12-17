# 05 — gm_* 采样管线与 arrange 全曲编排

---

## 1. 无头验证环境（写 Strudel 代码前必做）

【出处：前身册·05 册(arrange 编排) §§〇「无头验证环境」】

在 Node 里真实运行 Strudel 核心，逐事件检查时序，不靠猜：

```powershell
# 一次性搭建（workspace/strudel-themes/verify/）
npm init -y; npm pkg set type="module"
npm install @strudel/core@1.2.6 @strudel/mini@1.2.6 @strudel/transpiler@1.2.6 @strudel/tonal@1.2.6 @kabelsalat/web
# 关键 patch：core 的 dist 顶部 import 了 SalatRepl（浏览器专用），Node 下要替换掉
$p = "node_modules\@strudel\core\dist\index.mjs"
$c = Get-Content $p -Raw
$c2 = $c -replace 'import\s*\{\s*SalatRepl as Ge\s*\}\s*from\s*"@kabelsalat/web";?', 'const Ge = class {};'
Set-Content $p $c2 -NoNewline
# setcpm 只在浏览器端存在，Node 验证时不要 import 它
```

验证脚本模板：`note(...).queryArc(0, N)` 拿事件列表，检查 `e.whole.begin/end`（是 Fraction，用 `Number()` 转）、`e.value.note`、`e.value.s`。

### 1.1 验证真实交付文件（含 REPL 语法糖）的正确姿势
用官方 `@strudel/transpiler` 做与 REPL 相同的转译，再 vm 求值：
```js
import { transpiler } from '@strudel/transpiler';
const { output } = await transpiler(src);  // output 是 "return ..." 字符串
// ⚠️ 关键陷阱：transpiler 生成 m(str, sourceOffset)，
// 若注入裸 mini 会把源码偏移当成第二个音（出现 612/4099 等幽灵音）！
const m = (str, _loc) => mini(str);  // 必须忽略第二参数
const ctx = vm.createContext({ ...core, m, setcpm: () => {} });
const whole = vm.runInContext(`(() => { ${output} })()`, ctx);
```
注意：`@strudel/transpiler` 的 `evaluate()` 在 Node 下不可用（依赖浏览器全局），只能自己走 transpiler+vm。

### 1.2 共享验证库 lib.mjs（2026-08 重构，v7/v8/melodies/taste 已全部迁移）
- `verify/lib.mjs` 导出：`loadEvents(file,total)`（transpiler+vm 同构加载）、`b/en`（begin/end）、`toMidi/pcsOf/setEq/seq`（音高工具）、`makeChecker()`（统一 ✅/❌ 输出+计数）、`segOf(events)`（段落筛选）、`checkStructure(events,total,check,{label,banned})`（无重复触发/无溢出/gm_* 音色+可选禁用音色）
- **新曲子验证器写法**：`import { loadEvents, b, makeChecker, checkStructure, segOf } from './lib.mjs'` + 参数表 + 特殊断言，通用逻辑不再手写
- 重复检测 key 含 gain/pan（允许"和弦根音+低音同度"设计性同音）；气质类约束（禁用音色、DNA 保真）留在各验证器特殊断言里，不进通用库（v7 用 violin、melodies 禁 violin——特殊到曲子级别）

### 1.3 交付前必跑的验证清单（verify_delivery.mjs（资产根曲级验证器，未泛化——泛化前用曲级 verify_*.mjs 样板，见 07 册） 模板）
1. 加倍检测：同一 `whole|part|note|s` 完全重复的事件 = 0
2. 溢出检测：所有 `e.whole.end <= 总cycles`
3. 旋律音序逐一比对、时值逐一比对
4. 八度叠层：`.add(note(12))` 后首音 MIDI = 原值+12
5. 和弦同时性：同一 begin 时刻的音数 = 和弦音数
6. 段落密度曲线：高潮 > 主题 > 序奏 > 尾声
7. 段落顺序：各音色首次出现的 cycle 符合编排

## 2. 无头验证器踩坑与模式（某项目完全版 v5 实战总结）

【出处：04 册(Strudel 语法)\references\headless-verification-pitfalls.md（配套 册 05-arrange-orchestration.md 的无头验证环境 verify/）】

### 2.1 value.note 双重表示（最常见假失败来源）
`queryArc` 事件的 `value.note`：
- 未做音高运算 → **音名字符串**（"d3"、"f#4"）
- 经过 `.add(note(...))` 等运算 → **MIDI 数字**（81）

验证器里 `Number("d3")` = NaN，导致和弦/音高比对全线假失败。必须统一转换：
```js
const SEMI = { c:0, d:2, e:4, f:5, g:7, a:9, b:11 };
const toMidi = (v) => {
  if (typeof v === 'number') return v;
  const m = String(v).match(/^([a-gA-G])([b#]*)(-?\d+)$/);
  if (!m) return NaN;
  let pc = SEMI[m[1].toLowerCase()];
  for (const c of m[2]) pc += c === '#' ? 1 : -1;
  return (Number(m[3]) + 1) * 12 + pc;
};
```

### 2.2 周期铁律的截断形态
声部周期与 arrange 段落长度不整除时：
- 周期 **小于** 段落长 → 循环重复（正常）
- 周期 **大于** 段落长 → **后半被截断**（不是加倍浑浊）

实例：`<d2 ~ ~ ~ b1 ~ ~ ~ g2 ~ ~ ~ a1 ~ a1 a1>` 是 16 槽平铺尖括号（周期 16），放进 `[8, ...]` 段落只有前 8 槽响，后半节奏型直接消失。修法：改成 4 槽分组 `<[d2 ~ ~ ~] [b1 ~ ~ ~] [g2 ~ ~ ~] [a1 ~ a1 a1]>`（周期 8）。

**打击乐/低音节奏型一律写 4 槽分组形式，不写平铺。**

> 【裁决→ 13 册】此处"周期 > 段落长 → 后半被截断（不是加倍浑浊）"与 §4「声部周期对齐铁律」实例"周期 12 塞进 8-cycle 段落 → 事件重叠加倍"表述相反。两边照抄（另见 E1 §17 第 7 条）。

### 2.3 每份交付配专属验证器
通用 7 项（加倍/溢出/旋律/八度/和弦同时性/音色/段落顺序）之外，按曲式扩展检查项：

| 手法 | 检查项示例（某项目完全版） |
|---|---|
| 全音转调 | 终章 `.add(note(2))` 后钢琴首音 MIDI=71（b4）、末音=64（e4 解决） |
| 属引信 | 转调段末小节和弦音高集合 = [47,51,54]（B 大三） |
| 崩落段 | 独奏乐器音数精确（5 音长叹息）；密度 < 高潮/2.5 |
| 加冕段 | 管钟 8 次全在主和弦族音；末和弦音高集合比对 |
| 尾声 | 末拍彩蛋音的位置 + MIDI 值；渐弱（`saw.range(高,低)`）首 gain > 末 gain |
| 密度曲线 | dawn < expo < climax；build > varia；outro < dawn |

验证器模板：`workspace/strudel-themes/verify/verify_full.mjs`（23 项全绿，exit code 0 才算交付）。

### 2.4 期望值写错 vs 曲子真问题
验证失败时先区分：
1. **验证器期望写错**（如把 5 音叹息写成期望 7、首次出现 cycle 数错）→ 改验证器
2. **曲子真问题**（心跳节奏型被截断只剩 2 下）→ 改曲子

判据：用 debug 脚本打印实际事件结构（`queryArc` + JSON.stringify value）对照乐谱意图，不凭猜改期望值。

### 2.5 密度/稀疏断言的计数口径（2026-08 next 系列首轮返工教训）
写"每段事件数 / 密度顶点 / 稀疏段"断言前先定口径，别拍脑袋：
1. **和弦在事件层炸开**：`<[c2,g2] ...>` 一个和弦 = 2 个事件。段落密度计数含伴奏和弦时会远超旋律面——"密度顶点在哪段"的期望要按实测计数定段号，不能按"哪段旋律最密"猜（首轮两处断言因此失败）。
2. **稀疏/留白断言只圈旋律族音色**：黑暗垫/震音垫每小节一个双音和弦就能让总事件数翻倍——"迷路段极稀疏"这类叙事断言要 `seg(a, z, '旋律音色')` 只数旋律声部，否则垫层把稀疏段撑爆。
3. 期望值先跑一遍实际计数、确认口径后再写死；口径问题和"期望值写错"并列，都是验证器自身返工项，不是曲子错。

### 2.6 设计意图断言 ≠ 朴素"无 X"断言（2026-08 j- 系列 frostD 事故）
写调式/叙事指纹断言时，先把**设计意图精确化**再写断言，否则断言会和自己的作曲打架：
实例：新芽曲冻土段设计是"冬本体无春，春只从远处圆号传来"。初版断言写"0-8 段无 D 音级"——但圆号呼唤里故意带了 d3（设计内的"远处春讯"），断言当场红。修法：断言改为精确表达设计——"D 事件恰好 1 个，且来自 gm_french_horn:d3"。
规则：**断言要断"设计允许什么"，不是断"设计里没有某个音"**。写断言前先问：这个音/音色/事件是意外泄漏，还是设计内元素？设计内元素要写进断言的正向条件里。

### 2.7 音序+时值联合断言模板（checkSeq，2026-08 j- 系列）
旋律保真不能只查音序，时值落点同样要锁（同一串音符差半拍就是另一句）：
```js
function checkSeq(check, segRange, evs, label, expectNotes, expectBegins) {
  const sorted = evs.sort((x, y) => b(x) - b(y));
  const notes = sorted.map(e => String(e.value.note)).join(' ');
  check(`${label} 音序 (${sorted.length}/${expectNotes.length})`, notes === expectNotes.join(' '), `实际: ${notes}`);
  if (expectBegins) {
    const begins = sorted.map(e => b(e) - segRange[0]);  // 相对段首
    const ok = begins.length === expectBegins.length && begins.every((v, i) => Math.abs(v - expectBegins[i]) < 0.02);
    check(`${label} 时值/落点`, ok, `实际: ${begins.map(v => v.toFixed(2)).join(',')}`);
  }
}
```
期望值来源铁律：**先跑 debug 脚本实测打印，把打印值原样复制进验证器**。绝不手算、绝不凭乐谱注释推断。

### 2.8 段落 × 音色细分 dump（debug 脚本标配，2026-08 加）
分段计数只告诉你"每段有事件"，不告诉你"哪个音色在哪段多了/少了"。debug 脚本里加一段：
```js
start = 0;
for (let si = 0; si < t.segs.length; si++) {
  const segEv = ev.filter(e => b(e) >= start && b(e) < start + t.segs[si]);
  const byS = {};
  for (const e of segEv) byS[e.value.s] = (byS[e.value.s] || 0) + 1;
  console.log(`  seg${si}[${start}-${start + t.segs[si]}]: ${Object.entries(byS).map(([s, n]) => `${s.replace('gm_', '')}:${n}`).join(' ')}`);
  start += t.segs[si];
}
```
用途：一眼看出"某音色在本段消失"（声部折叠）或"事件翻倍"（周期不整除），比总数对比定位快一个量级。

## 3. 调试脚本（verify/ 目录下运行，依赖同级 lib.mjs）

### 3.1 strudel__debug_dups.mjs — Strudel 乐谱重复触发定位器
【出处：04 册(Strudel 语法)\scripts\strudel__debug_dups.mjs（newtheme 会话实战工具，复用 3 次）】

用法：`node <本脚本路径> ../scores/xxx.strudel.js <totalCycles> [音色] [from] [to]`（从 verify/ 目录运行，依赖同级 lib.mjs 的 loadEvents/b/en）

输出 1（总是）：所有"完全相同 key"（begin|end|note|s|pan|gain）的事件，按音色分组 + 样本。
根因解读表（2026-08 实测）：
- 重复 begin 集中在段落起点（整数）= 素材周期不整除段长，或 arrange 段内误用 note("[ch]/N")。slash-slow 在 arrange 段内不改变触发周期，每 cycle 重新触发 → 改写成 note("<[ch]!N>")（尖括号+!重复）。低音根音同理：note("g1/8") → note("<g1!8>")。
- 重复 begin 散布在小数位置 = token 数 × slow 系数非整数 cycle（如 17 token slow(8)=8.5），音符跨整数边界被切成两半 → 补 ~ 让 token 数×slow=整数。
- 完全相同事件（begin+end+note 全同）成对出现在小数位置 = 槽时值不整除 1 cycle（如 9 槽 slow(8)：周期 8 整除段长但槽时值 8/9 跨界；独立 queryArc 探针不复现，只在 arrange/stack 内出现，2026-08 next 死结实测）→ 槽位数改成 slow 系数的倍数。

输出 2（给音色参数时）：该音色在 [from,to) 的精确时序，用于核对期望音序断言。

⚠️ 探针方法论教训：手动探 mini 语义必须走 transpiler+m()（与 lib.mjs loadEvents 同路径）。裸 vm.runInContext('note("c/8")') 不经过 mini 解析，返回字面字符串 "c/8"，结论全错。

核心实现（去重 key 与 dump 逻辑）：
```js
import { loadEvents, b, en } from './lib.mjs';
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
```

### 3.2 strudel__gen_phrase_grid.mjs — 乐句网格生成器
【出处：04 册(Strudel 语法)\scripts\strudel__gen_phrase_grid.mjs（杜绝手敲槽位网格，2026-08-24 hum-2 会话手敲连错两次，生成器一次过）】

用法（从 verify/ 目录，依赖同级 lib.mjs）：① 复制本文件，填 design 对象：每个乐句 = `[[句内拍点, 音名, 时值(拍)], ...]`；② `node strudel__gen_phrase_grid.mjs`；③ 输出：每句的 mini 串 + legato 串（原样贴进谱子）+ 逐音对照表（全 ✅ 才能用）。

网格约定：每乐句 8 拍 = 16 个八分音符槽（1 槽 = 0.5 拍），`.slow(2)` → 16 槽 = 2 cycles。
长音写法：音占 1 槽 + 该槽 legato = 时值/槽长；其余槽填 `~`。
❌ 禁用 `!n` 延长（实测 = 重复触发）；`~!n` 延长休止可用但本生成器不需要它。
验证口径：起拍（拍）+ 音名 + 真实时值（事件边界 × clip），与验证器同口径。

核心实现：
```js
const SLOTS = 16;          // 每句槽数（8 拍 × 2 八分/拍）
const SLOT_BEATS = 0.5;    // 每槽拍数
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
// 逐句：writeFileSync(TMP, `note("${mini}").legato("${legato}").slow(2)`); loadEvents(TMP,2) 后
// 对每个 (beat,name,dur) 断言 gs=b(e)*4、gm=e.value.note、gd=(en(e)-b(e))*4*clip，误差 <0.01/0.02
```
设计表示例（hum-2 句1：叹息→上行，弱起 A B 接顶点）：
`ph1: [[0.0,'e4',1.0],[1.0,'d4',0.5],[1.5,'c4',2.5],[4.0,'d4',0.5],[4.5,'e4',0.5],[5.0,'f4',1.0],[6.0,'g4',1.0],[7.0,'a4',0.5],[7.5,'b4',0.5]]`

## 4. arrange / seqPLoop 语义（已逐事件验证；mini-notation 符号表见 E1 §3）

【出处：前身册·05 册(arrange 编排) §§〇.5「arrange / seqPLoop / mini-notation 语义」】

### 4.1 arrange 的真实行为
- `arrange([N, pat])` = 把 pat **循环播放**填满 N 个 cycle。pat 自己的周期决定循环几次
- pat 周期 = 尖括号槽位数 × slow 系数。**周期必须整除段落长度**，否则**后半被截断**（13 册 A7；旧文「事件在段落内重叠」作废）
- 例：`note("a b c d").slow(2)` 周期 8，放进 `[8, ...]` 播一遍；放进 `[4, ...]` 只播前半

### 4.2 声部周期对齐铁律（v2 浑浊的根因 + 2026-08-05 长音叠加事故）
stack 里**每个声部的周期必须能整除 arrange 段落长度**。6 槽位琶音（周期 12）塞进 8-cycle 段落 → **后半截断**（13 册 A7 裁决：不是重叠加倍）。修法：把琶音改成 8 槽位（周期 8）或用 slow 调整。
**更隐蔽的形态（候选 C outro 事故）**：stack 周期 = 各声部周期的 LCM，任一成员周期 ≠ 段落长就出事。实例：flute 10 槽 `.slow(12)`=周期 120 + 长和弦周期 12 → stack 周期 120，arrange 在 12-cycle 段里循环 10 次，和弦重复 36 个事件。
**arrange 段内写长音垫层的安全模板（debug_pad3.mjs 验证）**：所有声部槽位数 × slow 系数 = 段落长，长和弦用 `<[ch] ~ ~ ...>`（槽位补满段落长）+ `.legato(段落长)`——legato/clip 是控制值不改变 queryArc 的 whole.end，但 MIDI 管线按 `(end-begin)×clip` 计算真实时长，验证器断言必须用 MIDI 时值口径。

> 【裁决→ 13 册 A7（已裁）】**周期 12 > 段 8 → 后半被截断**，不是重叠加倍；本小节旧文「事件重叠加倍」作废。

### 4.3 其他已验证函数
- `clip(n)` / `legato(n)`：是**控制值**（value.clip/value.legato），由 sampler/synth 在发声时解释，不改变 queryArc 看到的时值
- `seqPLoop([start, end, pat], ...)`：段落可重叠（arrange 不行），适合跨段落的长音 pad。⚠️ **三元组签名**：漏了 pat 会 Division by Zero；⚠️ **单段会无限循环溢出**，必须用封闭区间或多段（v6.1 实测 `[0,24,D垫] + [80,104,E垫]` 零溢出零泄漏）；与 arrange 共存：`arrange(...).stack(seqPLoop(...))`
- `jux(fn)`：复制一份应用 fn，原样放左（pan=0）、变换后放右（pan=1）
- `sine.slow(4).range(0.1, 0.9)`：LFO 驱动 gain/pan/cutoff，每事件采样一次
- `iter(n)` / `palindrome()` / `sometimesBy(x, fn)` 可用；`degradeBy(x)` **只用于单音旋律碎片**（和弦/进行层禁用，13 册 A11）；`inside(n, fn)` 可用，但 **`inside(n, rev)` ❌**（幽灵事件，13 册 A6）
  - 【裁决→ 13 册 A6/A11（已裁）】`inside(n, rev)` ❌；`degradeBy` 和弦/进行层禁用、单音旋律可用。上句已按裁决限定语境。

## 5. 某作品方法论：gm_* 采样 + 全曲作曲（让 Strudel 真正好听的完整打法）

【出处：前身册·05 册(arrange 编排) §§〇.6「某作品方法论」。来源：用户提供的交響詩《緋櫻》某作品 完全版（13段·104小节·3'28"），全部手法已在无头环境逐事件验证（verify/check_sakura_tech.mjs）】

### A. 音色层：`s("gm_*")` 真实 SoundFont 采样（最关键）
- Strudel 内置 `packages/soundfonts/gm.mjs` 映射，`s("gm_piano")` 等加载真实 GM 采样，**不是合成波形**。这是某作品比合成器版好听一个量级的根本原因。
- ⚠️ 懒加载：首次播放边加载边响，**第二遍才完整**。提示用户"先按 play 静待 3-5 秒"。
- 权威查名：REPL 右侧 sounds 标签，或 grep `gm.mjs`。**别凭记忆写音色名**。
- 已验证存在的 gm_* 名（节选，某作品用到的全在此列或 gm.mjs）：
  ```
  gm_piano   钢琴（⚠️ 不是 gm_acoustic_grand_piano——那是 GM 规范程序名，gm.mjs 里不存在，写它=整条钢琴声部静默。2026-08-24 双曲事故实测）
  gm_string_ensemble_1 / _2            弦乐群(1亮2暗)
  gm_violin / gm_viola / gm_cello / gm_contrabass   弦乐声部
  gm_tremolo_strings / gm_pizzicato_strings         震音/拨奏弦乐
  gm_french_horn / gm_trumpet / gm_trombone / gm_brass_section  铜管
  gm_flute / gm_oboe / gm_clarinet     木管
  gm_orchestral_harp / gm_koto         竖琴/日本筝
  gm_shakuhachi                        尺八
  gm_choir_aahs                        人声合唱
  gm_taiko_drum / gm_timpani           太鼓/定音鼓
  gm_tubular_bells / gm_glockenspiel   管钟/钟琴
  ```
- 打击仍走采样：`s("bd ~ ~ ~")` `s("hh*8")` `s("<~ ~ ~ sd*8 sd*16>")` 用默认鼓组。

### B. 作曲层：8 小节"问答"乐段 + 8 和弦叙事进行
- 主题写成**完整 8 小节乐句**：前 4 小节"问句"（上行提问），后 4 小节"答句"（导音回答），不是 4 和弦循环。
- 和声骨架用 **i–VI–III–VII–i–VI–iv–V**（8 和弦），比 I-vi-IV-V 循环更有叙事推力：
  ```js
  const chA = `<[d3,f3,a3] [d3,f3,bb3] [c3,f3,a3] [c3,e3,g3]
                [d3,f3,a3] [d3,f3,bb3] [d3,g3,bb3] [cs3,e3,a3]>`;  // D小调
  const bsA = `<d2 bb1 f1 c2 d2 bb1 g1 a1>`;
  ```
- 写**对位副旋律**作独立声部（counter），与主题错位，丰富织体。

### C. 配器层：交响乐团座位声像（`.pan()` 固定值）
- 按真实乐团座位摆声像，避免全挤正中：
  ```
  小提琴 0.30 / 中提琴 0.55 / 大提琴 0.66 / 低音提琴 0.62
  圆号 0.38 / 小号 0.60 / 竖琴 0.25 / 筝 0.72
  ```
- 也可用 `pan(sine.slow(7).range(0.35,0.65))` 让某声部缓慢左右漂移。

### D. 动态层：LFO 真渐强，不是死音量（已验证）
- `saw` 默认周期=1 cycle；**必须 `.slow(段落cycle数)`** 才能横跨整段做 crescendo：
  ```js
  note(chA).s("gm_tremolo_strings").gain(saw.range(0.28, 0.5).slow(8))  // 8小节内渐强
  ```
- 验证：`note("<d4 e4 f4 g4>*8").gain(saw.range(0.2,0.8))` → 每事件采样 saw 得 0.20→0.73 单调爬升。
- 不同段落设不同 base gain，拼出 p→mp→mf→f 的动态曲线。
- `saw`/`isaw` 的 range 方向：`saw.range(低,高)` 渐强、`saw.range(高,低)` 渐弱；**`isaw` 方向相反**——`isaw.range(低,高)` 是渐强。**渐弱用 `saw.range(高,低)`**（04 册 E1 §2 实测；旧笔记「isaw 用于尾声渐弱」作废）。
  - 【已裁】以 04 册 E1 §2 实测为准：isaw 方向相反，**渐弱用 `saw.range(高,低)`**；本处旧写法作废。

### E. 结构层：13 段叙事弧 + 三个高级曲式手法
- `setcpm(30)` → 1 cycle = 1 小节 = 2 秒（♩=120）。每段 `[8, pat]` = 8 小节。
- **① 崩落段（必杀）**：全奏 Tutti 之后必须留真空，只留尺八悲鸣+低音太鼓心跳，是全曲最动人的十几秒，也让之后的终章音量感翻倍。
- **② 全音转调（+2，泽野弘之式升 key）**：转调段末小节落到新调的属和弦做引信，终章整体 `.add(note(UP))` 抬全音。已验证 `add(note(2))` 精确移调（a4→b4 等）。
- **③ 皮卡迪第三升级成整段加冕**：不是最后一个和弦变大调，而是写一整段大调圣咏（如 E–B/D#–C#m–A–E–A–B–E），管钟每小节加冕一次。
- 段落模板：序奏→微光→呈示→变奏→推进→高潮Ⅰ→**崩落**→间奏→追忆→转调→终章→加冕→曙光。

### F. 色彩层：和风三宝
- **尺八**用 **D 平调子五声（d e f a bb）** 写旋律，别随手取音。
- **筝（Koto）**接管推进段/终章的琶音织体。
- **太鼓**用 `x ~ x ~ x x ~ x`（ドン・ドン・ドコ・ドン）阵型：
  ```js
  note(bsA).struct("x ~ x ~ x x ~ x").s("gm_taiko_drum")
  ```

### G. 关键技法速查（全部已验证）
| 技法 | 写法 | 验证结果 |
|---|---|---|
| 节奏蒙版 | `.struct("x ~ x ~ x x ~ x")` | 每 cycle 触发蒙版中 5 个 x，事件时长=1/8 拍 ✅ |
| 随机稀疏 | `.degradeBy(0.62)` | 按比例丢事件，做"若隐若现" ✅ |
| 全音转调 | `.add(note(2))` | 精确 +2 半音 ✅ |
| 高八度 | `.add(note(12))` | ✅ |
| 大厅空间 | `.room(0.95).size(0.9)` | **size 是 roomsize 的别名**（value.roomsize=0.9）✅ |
| 多行 mini | 反引号包裹 | transpiler 转成 m() ✅ |
| 渐强 LFO | `.gain(saw.range(a,b).slow(段落长))` | ✅ |
| 回声 | `.delay(0.35).delaytime(0.375).delayfeedback(0.35)` | 尺八/尾声用 ✅ |
| 软起音 | `.attack(0.8).release(1.2)` | 弦乐薄雾用 ✅ |
| 低通塑形 | `.lpf(900)` | 序奏压暗 ✅ |

### H. 某作品全曲骨架（可直接套用的最小模板）
```js
setcpm(30);
const UP = 2;
// 素材：主题/对位/琶音/低音 各写成 <[组]×8> 的 8 槽尖括号（周期=8，整除段落长）
const prologue = stack(note(chA).s("gm_string_ensemble_2").clip(1).attack(0.8).gain(0.16).lpf(900).room(0.92), ...);
// ...每段一个 stack
arrange([8,prologue],[8,dawn],[8,expo],[8,varia],[8,build],[8,climax1],
        [8,collapse],[8,bridge],[8,memory],[8,preFinale],[8,finale],[8,coronation],[8,outro]);
```
- 所有尖括号素材保持 **8 槽位**（周期 8），整除 `[8,...]` → 不会事件加倍。
- 交付前跑 verify_delivery.mjs（资产根曲级验证器，未泛化——泛化前用曲级 verify_*.mjs 样板，见 07 册） 全套检查。

## 6. MCP 辅助工具（2026-08-12 装好，会话重启后生效）

【出处：前身册·05 册(arrange 编排) §§〇.9「MCP 辅助工具」。两个 MCP 已配置进 前身宿主（config.yaml mcp_servers，工具前缀 mcp_audio_analyzer_* / mcp_live_coding_music_*）】

### 6.1 audio_analyzer（"让 AI 听见音乐"，JuzzyDee/audio-analyzer-rs v1.0.0）
- 位置：`workspace\strudel-themes\tools\mcp\`（Windows 预编译 mcp-server.exe + cli.exe，无需 Rust）
- 6 工具：audio_info / spectral_features / harmonic_analysis / rhythm_analysis / full_analysis / compare
- **实测验证过准**（v8 乡村版 68s）：D major 置信 0.900（源码确实是 D 大调）、60.1 BPM（setcpm(60)）、LUFS -15.3 / TP -1.5（母带目标 -16/-1.5 吻合）、分析 200ms 内完成
- cli.exe 用法：`cli.exe <文件路径>`（**不吃 --help**，参数就是文件）；`cli.exe compare a.wav b.wav` A/B 对比
- 用途：交付 WAV 后自动查调性/速度/段落能量曲线/响度，配合 render_track.py 健康检查；用户耳朵仍是唯一裁判
- 调性检测置信度会受弱和声织体影响（置信 <0.6 时只当参考，不当断言）

### 6.2 live_coding_music（驱动 strudel.cc 浏览器，williamzujkowski v4.0.0）
- npm 全局装 + `npx playwright install chromium`；26 工具（init/edit_pattern/playback/compose/export_midi/import_midi/query_pattern_events/validate_pattern_local/analyze/audio_capture/session 等）
- 价值点：**实时试听自动化**（不用手动粘贴 strudel.cc）+ query_pattern_events（浏览器版无头验证）+ audio_capture（录 strudel 输出）
- ⚠️ 环境坑：Chromium 装在 profile cache（PLAYWRIGHT_BROWSERS_PATH 被 前身宿主 设置），前身宿主 启动 MCP 子进程会过滤环境变量——config 里必须显式 `env: PLAYWRIGHT_BROWSERS_PATH=...\profiles\music\cache\ms-playwright`，否则找不到浏览器
- 默认 headless: false（会弹 Chromium 窗口，用户能看见 strudel.cc）；无 config.json 时用内置默认
- 无需 API key（Gemini 的 ai_assist 是可选项）
- 依赖：Node 22+（本机 v24 ✅）、网络访问 strudel.cc、扬声器

### 6.3 配置备忘
- 前身宿主 CLI：不在本机 PATH（桌面版安装路径属旧机器环境，本机委派调用见 agent-delegation 技能）
- `hermes mcp add NAME --command ... --args ... --env KEY=VAL`——⚠️ 交互式问"Enable all N tools?"，用 `"Y" | cmd /c '...'` 喂答案；cmd /c 里路径引号要包好
- `hermes mcp test NAME` 验证连接；MCP 改动需**新会话**才生效（无热加载）
- agent 的 patch/write_file 改 config.yaml 会被安全保护拒绝——用 hermes.cmd 或手动编辑
- stdio 测试脚本坑：Windows 下 selectors 不支持管道（WinError 10093），用 threading+queue 读 stdout

## 7. MIDI 生成管线（Python mido + FluidSynth）

【出处：前身册·05 册(arrange 编排) §§二「MIDI 生成管线」】

### 7.1 环境（Windows）
```powershell
pip install mido
# FluidSynth: 从 GitHub releases 下载 win10-x64.zip
# https://github.com/FluidSynth/fluidsynth/releases
# SoundFont: MuseScore General (215MB, 质量好)
# https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2
```

### 7.2 渲染命令
```powershell
cmd.exe /c "fluidsynth.exe -ni --reverb --chorus -g 3.5 GM.sf2 input.mid -F output.wav -r 44100"
```
- `-g 3.5`：增益倍数（默认太轻，3-4 倍合适）
- `--reverb --chorus`：开启混响和合唱（否则完全干声，很难听）
- `-ni`：非交互模式
- ⚠️ PowerShell 里路径有空格时必须用 `cmd.exe /c` 包裹，不能用 `&` 调用（会被误判为后台符号）

### 7.3 MIDI 多轨结构
```python
from mido import MidiFile, MidiTrack, Message, MetaMessage
mid = MidiFile(ticks_per_beat=480)
# Track 0: 元信息（速度、拍号）
# Track 1+: 每个乐器一轨，各自 channel
```

### 7.4 GM 音色推荐（比 Strudel 合成波形好一个量级）
| Program | 名称 | 用途 |
|---|---|---|
| 0 | Acoustic Grand Piano | 主旋律 |
| 8 | Celesta | 琶音/音乐盒 |
| 9 | Glockenspiel | 高光闪烁 |
| 11 | Vibraphone | 梦幻旋律（备选） |
| 32 | Acoustic Bass | 低音 |
| 48 | String Ensemble 1 | 和弦垫 |
| 60 | French Horn | 长音垫底/推进 |
| 68 | Oboe | 对位旋律 |

### 7.5 表现力处理（让 MIDI 不像打字机）
1. **力度轮廓**：不要恒定 velocity，按乐句画曲线（起→承→高点→收）
2. **微时值偏移（humanize）**：每个音加 `lag = 0.02 + random.uniform(-0.008, 0.012)` 拍
3. **延音踏板**：钢琴每 4 拍换一次（CC64: 0→127），随和声更换
4. **弦乐表情**：CC11 起伏（弱起 72 → 推 90 → 峰值 96 → 收 84）
5. **音符错位进入**：和弦内各音加 `j * 0.04` 拍延迟，避免块状齐奏
6. **渐慢（ritardando）**：在 Meta 轨插入多个 `set_tempo` 事件
7. **渐弱**：CC7 从 100 → 70 → 40 → 20
8. **随机种子**：`random.seed(42)` 保证可复现

### 7.6 曲目结构模板（电影配乐式）
```
独奏引子(2-4)  → 单乐器预览动机，建立私密感
Intro(4-8)    → 薄，1-2个乐器，建立调性
Theme A(8)    → 主旋律完整陈述，全奏进入
Bridge(4)     → 对位乐器（双簧管），主奏退后
Theme B(8)    → 变奏（高八度/换调式/加密节奏/换琶音乐器）
Development(8)→ 和声节奏加快(每4拍一换)，tremolo，定音鼓滚奏推高潮
Interlude(4)  → 音乐盒间奏：高八度钟琴独奏动机，极轻，回忆闪回
Climax(8)     → 吊镲crash+定音鼓重击开场，旋律八度叠层，全奏最强
Recapitulation(8)→ 主题温暖回归，对位乐器齐奏
Outro(4-6)    → 渐慢渐弱，独白收束，低音主音长音
```

### 7.7 高级表现力（v4 验证）
1. **立体声声像**：每轨 build 时写入 CC10（钢琴58/钟琴86/双簧管78/圆号50/竖琴44/定音鼓70），避免全挤正中
2. **大厅混响**：`-o synth.reverb.room-size=0.85 -o synth.reverb.damp=0.25 -o synth.reverb.width=0.9 -o synth.reverb.level=0.6`（默认是小房间，配不上电影感）
3. **高潮铺垫**：定音鼓滚奏（16分音符渐强 vel 28→80，program 47 放独立 channel）+ 吊镲（channel 9 note 49）
4. **溢出校验器**（必加！）：每个 play_* 函数开头 `assert start + len(prog)*chord_beats <= section_end`，结束时打印每轨 max_end_beat。v3 的弦乐溢出到结尾就是没校验导致的，v4 校验器当场抓出两个同类 bug
5. **和声节奏即推进力**：发展部把和弦从每8拍一换改为每4拍一换，紧张感自然上升
6. 所有 play_* 函数参数化 chord_beats/step_beats，不要硬编码 8

## 8. MIDI 真人演奏感（humanize + vcurve + 力度抬升管线）

【出处：04 册(Strudel 语法)\references\midi-humanize-realism.md。2026-08-13 desk-ember（纯钢琴独奏）实战，用户明确要「真人演奏的那种成品感」——死量化的 MIDI 有打字机感】

### 8.1 render_track.py / strudel_to_midi.py 已内置可复现参数
不用再手写 lag/随机偏移。三个参数（默认全关，向后兼容，不影响其他曲子）：

| 参数 | 范围 | 作用 |
|---|---|---|
| `--humanize` | 0~1 | 微时值抖动 ±12ms + 力度抖动 ±8%（⚠️ 经验带；13 册 F4：**关键在结构不在幅度**，随机抖动有文献反证，默认 <10ms 起试） |
| `--vcurve` | 0~1 | 力度曲线指数：1.0=线性(=gain*127)，<1 扩展弱音动态 |
| `--seed` | int | 固定随机种子，渲染可复现 |

**纯钢琴独奏**可试：`--humanize 0.8 --vcurve 0.75 --seed 42`（desk-ember **单曲**实测动态范围 28.8dB，鲜活不贴脸）。⚠️ 管弦/场景曲默认 **0.3**（见 8.5/8.6）；**无普适甜点**。

### 8.2 实现要点（strudel_to_midi.py 里）
- 抖动只对 note_on 生效，note_off 跟随 `start + dt + dur`（保持时值不变，别把音长也抖了）
- `tick_per_ms = (cpm/60) * tpc / 1000`（tpc = 480*4 = 1920 ticks/cycle）
- 时间抖动：`rng.uniform(-1,1) * humanize * 12 * tick_per_ms`
- 力度抖动：`vel * rng.uniform(1-0.08*h, 1+0.08*h)`
- vcurve：`vel = 127 * (gain ** vcurve)`，vcurve=0.75 让 gain 0.11 的弱音从 vel≈14 提到 ≈24，不再「贴地无声」

### 8.3 验证
- humanize 改的是 MIDI 层，不影响 Strudel 无头验证器（验证器查 queryArc 事件，不含 humanize）
- 成品渲染后用 audio_analyzer full_analysis 验：动态范围 > 20dB（证明强弱弧线真做出来了）+ 调性置信 > 0.6 + 峰值不削波
- desk-ember 实测：A minor 置信 0.865、动态范围 28.8dB、真峰 -1.5dBTP、峰值 -2.59dBFS（全中）

### 8.4 坑
- humanize≈1.0 会像弹不稳（抖动太大）；0.8 只是**单曲实测**的甜点，非普适（13 册 F4）
- 如果 render_track.py 是旧版没有这三个参数，用 `--humanize` 会报 argparse error → 确认 pipeline/render_track.py 与 strudel_to_midi.py 都已更新

### 8.5 力度抬升参数（2026-08 全库"简陋感"取证新增）
根因：gain×127 线性映射让大量曲子落进 SoundFont 极弱采样层（velocity 13–25 = 发闷/发虚/无泛音 = 听着像 demo）。详见 `07 册(交付验证)` §1.10。

| 参数 | 作用 |
|---|---|
| `--velmode piecewise` | vel ≤40 → ×2，41–70 → ×1.35，>70 原样保留（保住"噗"声/钟琴一击等 SFX 爆点不削波） |
| `--velmult N` / `--veladd N` | 整体乘法/加法抬升（全曲力度均匀、无爆点时用） |
| `--fsgain N` | FluidSynth 主增益，默认 2.2；力度抬升后用 1.8 防爆 |

应用顺序：vcurve → velmult/veladd → piecewise → humanize。

**⚠️ loudnorm 遮蔽**：母带把一切归一到 -16 LUFS，新旧成品对比 LUFS 会假阴性"没差别"。验证抬升效果必须看**母带前原始波形**（fluidsynth -F raw.wav 不走 loudnorm）：peak / avg RMS / 最响段与最静段动态比。真实差异在 SF2 触发哪一层力度采样。

**A/B 对比配方**（给用户一耳朵验收，别只交参数表）：
```
ffmpeg -y -i old.wav -t 40 -af "afade=t=out:st=38:d=2" a.wav
ffmpeg -y -i new.wav -t 40 -af "afade=t=out:st=38:d=2" b.wav
ffmpeg -y -f lavfi -i anullsrc=r=44100:cl=stereo -t 1.5 gap.wav
ffmpeg -y -i a.wav -i gap.wav -i b.wav -filter_complex "[0:a][1:a][2:a]concat=n=3:v=0:a=1[out]" -map "[out]" AB.wav
```
推荐默认（管弦/场景曲力度塌陷时）：`--velmode piecewise --humanize 0.3 --fsgain 1.8`（2026-08 全库 57 首重渲染实测：峰值全部 ≤84% 无削波、平均能量 +183%、动态比基本保留）。用户耳朵已验收的曲目整批跳过。

### 8.6 两个防吃音开关（2026-11-16 新增；裁决＝13 册 B9／B10）

| 参数 | 作用 |
|---|---|
| `--autochan` | 同曲两件乐器落在同一 MIDI 通道时，把事件少的那件挪到本曲空闲通道（ch0 钢琴、ch9 鼓不动） |
| `--safeoff` | 同通道同音高：前一音收尾不许晚于后一音起音（否则后一音被掐掉）；不移动任何起音 |

两个都默认关，不加时输出与旧版逐字节相同。`aimusic__render_track.py` 透传给 `aimusic__strudel_to_midi.py`，并回显 `autochan:`／`safeoff:` 行。
健康区谱面的推荐整包：`--velmode linear --humanize 0.3 --fsgain 1.8 --autochan --safeoff`。渲染后查 MIDI：一通道一音色、同音重叠＝0。

## 9. MIDI 渲染管线的 release 支持（WAV 与试听一致的必要条件）

【出处：04 册(Strudel 语法)\references\clip-release-engine-behavior.md §四（clip/legato/release 引擎语义见 E1 §9）】

strudel.cc 试听修好了，渲染管线不改的话 WAV 里还是硬切——两边必须同步：

1. **export_events.mjs**：事件 JSON 增加 `release` 字段（`e.value.release !== undefined ? Number(...) : null`）
2. **strudel_to_midi.py**：音符时值 += release 秒（按 cpm 换算 ticks），让 SF2 的 release 包络在 note-off 后接管淡出：
   ```python
   dur = int(round((e["end"] - e["begin"]) * tpc * ext))
   if e.get("release"):
       dur += int(round(e["release"] * (args.cpm / 60) * tpc))
   ```
   - 换算：1 cycle = 60/cpm 秒 = tpc ticks → release 秒 × (cpm/60) × tpc
   - 这是近似：真 release 是恒定音量起点开始淡出，MIDI 侧是"延长 + SF2 包络"。对 gm_* 弦乐群足够好，用户耳朵验收
   - ⚠️ 注意 FluidSynth 尾部静音会因此变长，render_track 的裁剪余量要相应加大

## 10. 音源/乐器升级决策框架（合唱实例）

【出处：04 册(Strudel 语法)\references\soundfont-choir-upgrade.md。来源：2026-08 用户问"跳出 Strudel 能不能做出更好的曲子 / 更多乐器"，及"免费人声合唱选哪个音源"。全部经本次会话实测或实地核查】

### 10.1 诊断口诀：瓶颈在音箱，不在笔
```
写谱的笔(Strudel / 纯Python)  →  同一台音箱(GM.sf2)
        ↑ 换这支笔乐器不会变多          ↑ 乐器上限在这里
```
- **乐器数量由渲染端音源决定，与写谱框架无关。** 跳出 Strudel 换纯 Python/mido，最后仍喂同一个 FluidSynth + GM.sf2，乐器一个不会多。
- **编曲逻辑在我脑子里**，换框架不会更聪明。Strudel 记谱的天花板（连续速度曲线/渐慢渐快、逐音 CC 表情、rubato 散板、微分音）用**纯 mido MIDI 支线**解决，是给特定段落开逃生门，不是拆掉整个 Strudel 体系（无头验证/耳朵验收管线是质量地板）。
- Suno 类一键生成：不适合本项目（非用户旋律、对不上场景时间轴、不能逐段改）。
- 结论模板：用户问"跳出框架是否更好"→ 答"乐器更多=换音源（不用离开 Strudel）；编曲方式更多=mido 支线（保留 Strudel 体系）"。

### 10.2 升级路径四档（性价比排序）
1. **换更好的 SoundFont（SF2/SF3）**：零改动，render_track.py 里 `sf2 = ROOT/"tools"/"GM.sf2"` 换路径即可。钢琴推荐 Salamander 系，全能型 GeneralUser GS / Arachno。
2. **VST 采样库 + pedalboard 无头宿主**：BBCSO Discover（管弦天花板）、Decent Sampler（社区采样库）。pedalboard 已装好（`pip install pedalboard`，本次 0.9.24 成功）。VST 渲染支线未搭（下次需要时搭：pedalboard 加载 .vst3 + 喂 MIDI 渲染 WAV）。
3. ❌ 弃 Strudel 全手写 mido = 负提升。
4. ❌ Suno/AI 生成 = 不适合。

### 10.3 合唱音色专题（免费天花板）
| 档位 | 音源 | 真实度 | 可直接渲染？ |
|---|---|---|---|
| 地板 | GM.sf2 patch 52 (Choir Aahs) / 53 (Voice Oohs) | ★ 电子味 | ✅ 已验证，基线 WAV 在 output/choir-test-gm.wav |
| 免费 SF2 | GeneralUser GS / Arachno | ★★ 更润有人声肉感 | ✅ 零安装，换文件即可 A/B |
| 免费采样库 | Decent Sampler（免费 VST3 插件）+ Pianobook 社区合唱库 | ★★★★ 真实采样 | ⚠️ 需 pedalboard 支线 + 用户自己去 Pianobook 注册下载（要邮箱，代劳不了） |
| ❌ | BBCSO Discover | — 无合唱声部 | 别为合唱装它 |

- **免费合唱天花板 = Decent Sampler 档**。"唱片级真人合唱团"（EastWest Symphonic Choirs 类）是付费领域。预期管理：免费合唱能营造氛围托底情感，凑近听仍有采样感。
- 核查状态（2026-08）：GeneralUser GS 官网 200 可达；Pianobook 首页 200；LABS/Spitfire 站点此主机 SSL 探测失败（网络问题，非站点死亡，下次重试）。

### 10.4 合唱 audition 配方（已验证跑通）
脚本：`<资产根>\pipeline\make_choir_test.py`（mido 生成，112 事件）：
- 双通道：ch0=program 52 (Aahs) 主织体，ch1=program 53 (Oohs) bar3 起高八度加入
- 和声进行 C→Am→F→G→C，力度 72 渐强到 118，末和弦延长 6 拍
- **关键写法**：note_on/off 事件按 `(tick, is_on)` 排序，同 tick 先 off 后 on，连奏不打架
- 渲染：`fluidsynth.exe -ni --reverb --chorus -g 2.2 ...`（与 render_track.py 同参数）→ loudnorm -16 LUFS → audio_analyzer 健康检查（时长/峰值/调性/静音）
- 基线实测：37.7s、峰值 -4.6dB、调性 C 大调识别正确

### 10.5 本次会话踩坑
- **PowerShell terminal 安全护栏误判 `&`**：命令里含 `&`（PS 调用运算符）会被判为"shell 后台化"而拒绝。规避：直接以完整路径调用 exe（`E:\...\fluidsynth.exe -ni ...`），不用 `& exe`。
- **推荐音源前先探测官网可达性**（Invoke-WebRequest -Method Head），别凭记忆报下载路径；探测失败标注"网络问题待重试"，不写死"站点已死"。
- **先渲染"地板"再谈升级**：用户问音源选型时，先用现有音源渲染一段目标音色（如合唱）当 A 边基线，用户耳朵有参照再决定爬哪档梯子。

## 11. 本地/离线运行选项（不开 strudel.cc，2026-08 核实）

【出处：前身册·04 册(Strudel 语法) §§本地/离线运行 + references\local-offline-options.md。用户问"能不能在 VS Code 里直接跑 Strudel、不用开 strudel.cc"时的答案】

### 11.1 结论速览
| 方案 | 状态 | 说明 |
|---|---|---|
| VS Code 扩展 `cmillsdev.strudelvs` | ✅ 实锤可用 | 唯一验证过"不开网页能出声"的方案，内嵌 @strudel/webaudio |
| 官方本地部署 `pnpm dev` | ⚠️ 可行但绕路 | 还是浏览器窗口（localhost），只是不联网 |
| render_track.py 渲染 WAV | ✅ 已有 | 听成品/交付验证用，VS Code 双击播放 |
| live_coding_music MCP | ✅ 已有 | 自动弹 Chromium 驱动 strudel.cc，本质仍开浏览器 |

### 11.2 VS Code 扩展 strudelvs（推荐）
- 市场全名：`cmillsdev.strudelvs`，v2.1.0，2026-04-12 仍更新，5470 安装，评分 5.0
- 安装：`code --install-extension cmillsdev.strudelvs`
- 用法：`.strudel.js` / `.strudel` 文件；`Ctrl+Enter` 播整个文件 / `Ctrl+Shift+Enter` 播选中片段 / `Ctrl+.` 停止；Command Palette 有 "Strudel: ..." 系列命令
- 内部实现（拆包核实）：内嵌 `@strudel/webaudio` 音频引擎；首次连接自动预加载 Dirt-Samples / Tidal Drum Machines / Piano / EmuSP12 / VCSL / Mridangam / 全部默认 synth 和 soundfonts（含 gm_*），支持离线
- 语法兼容：支持 `$:` 前缀 + 现代 Strudel transpiler
- 配置项：`strudel.consoleLogLevel`、`strudel.liveHighlight.enabled`、`strudel.openPanelOnPlay` 等
- ⚠️ 待实测：扩展打包的 Strudel 版本（1.2.x 系）与无头验证用的 @strudel/core@1.2.6 行为可能不一致——装上后先用现役曲（如 example-project-village-v8.strudel.js）A/B 对照听感再信任
- ✅ **后缀铁律（2026-08-12 落地）**：扩展只识别 `.str` `.str.js` `.sdt` `.strudel` `.strudel.js`，**不识别 `.js`**。某项目 scores/ 下全部 22 首乐谱已从 `*.js` 改名 `*.strudel.js`，渲染/验证命令一律传新后缀

### 11.3 市场其他 Strudel 扩展（2026-08 查询）
- `roipoussiere.tidal-strudel`：v0.2.1，6750 安装，评分 2.3（备选，评分差）
- `DanielGilbert.strudel-vscode`：v0.0.1，0 安装（别用）
- `mateuszluczak.Strudel`：v0.7.4，2017 年最后更新，只有 snippets
- `deep2universe.strudel-box`：v0.3.0，895 安装（未深查）

### 11.4 官方仓库位置（重要，别找错）
- **开发已迁到 codeberg：`codeberg.org/uzu/strudel`**（GitHub `tidalcycles/strudel` 只留搬迁公告 README）
- README 明确要求"请不要 fork 回 GitHub"
- 本地运行：Node 18+ → `pnpm i` → `pnpm dev`
- npm 包生态（可嵌入自有项目，AGPL v3）：`@strudel/core`（Tidal 移植）、`@strudel/mini`、`@strudel/tonal`、`@strudel/webaudio`、`@strudel/soundfonts`、`@strudel/transpiler`、`@strudel/web`（浏览器一键 bundle）、`@strudel/repl`（Web Component）、`@strudel/sampler`（本地磁盘采样服务器）、`@strudel/codemirror`、`@strudel/midi`、`@strudel/osc`、
`@strudel/hydra`、`@strudel/xen`、`@strudel/mondo`、`@strudel/csound`、`@strudel/serial`、`@strudel/draw`
- 许可注意：AGPL v3，闭源项目嵌入需谨慎（给用户提一句即可）

### 11.5 市场扩展核查方法（避免凭描述推荐）
1. **Marketplace 查询 API（curl 可用，无需浏览器）**
```powershell
curl.exe -s "https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery" `
  -H "Content-Type: application/json" `
  -H "Accept: application/json;api-version=7.1-preview.1" `
  -d '{"filters":[{"criteria":[{"filterType":10,"value":"strudel"}],"pageNumber":1,"pageSize":10,"sortBy":0,"sortOrder":0}],"flags":914}'
```
- `filterType:10` = 按名称/描述搜；`flags:914` = 基础信息+统计；`flags:950` = 额外带版本号/更新时间/安装数/评分
- 评分在 `statistics` 里 `averagerating`，安装数 `install`
2. **vsix 拆包验证（关键：vspackage 端点是 gzip 包裹的 zip！）**
下载：`https://marketplace.visualstudio.com/_apis/public/gallery/publishers/<publisher>/vsextensions/<ext>/<version>/vspackage`
⚠️ 返回的**不是 zip**，是 gzip 流（魔数 `1f8b`），直接 zipfile 打开报 BadZipFile。先解 gzip 再解 zip：
```python
import gzip, zipfile, io
data = open('ext.vsix','rb').read()
assert data[:2] == b'\x1f\x8b'          # gzip 魔数
inner = gzip.decompress(data)
z = zipfile.ZipFile(io.BytesIO(inner))
print(z.read('extension/package.json').decode())
```
核查重点：`extension/package.json` 的 `devDependencies` 是否含 `@strudel/webaudio`/`@strudel/core`——描述说 "play" 不一定真出声，看打包依赖才实锤。扩展的 GitHub 仓库名靠猜容易 404，直接从 marketplace 元数据 repository 字段拿最稳。

### 11.6 给用户的工作流建议（2026-08 已对齐）
- 日常微调（试气口/段落/单音）：strudel.cc 实时最快，渲染一次十几秒太重
- 听成品/交付验证：`python pipeline/render_track.py ...` → 渲染 WAV → VS Code 资源管理器双击 WAV 直接播放（内置媒体预览，无需装扩展）
- 不想开网页的本地实时试听：装 strudelvs 扩展，Ctrl+Enter 即播
- ⚠️ render_track.py 的 --cpm 必须和 JS 里 setcpm() 一致、--cycles 必须等于 arrange 总长（传错 = 时长错位/内容重复，sunset 事故根因）

### 11.7 改名联动坑（2026-08-12 实战：scores/*.js → *.strudel.js）
为让 strudelvs 扩展识别而批量改名乐谱后缀时，必须四步联动，缺一步就坏：
1. 重命名 `scores/*.js` → `scores/*.strudel.js`（PowerShell `Rename-Item`）
2. **同步 verify/*.mjs 里硬编码的 `../scores/xxx.js` 路径**（9 个验证器全中招：verify_v7/v8/melodies/taste/inkglean + debug_*.mjs）——正则替换 `scores/([\w-]+)\.js` → `scores/$1.strudel.js`；lib.mjs 里注释示例不用改
3. 更新 README.md 全部 `.js` 引用（定稿表/候选表/渲染命令示例）+ 记忆里的路径
4. 跑 `npm run test` 全绿才叫完成——验证器输出里路径应为 `.strudel.js`
- `archive/` 历史版本**保持 .js 不动**（铁律：处理前需用户确认）
- 渲染命令示例（新后缀）：`python pipeline/render_track.py scores/example-project-village-v8.strudel.js --cpm 60 --cycles 64 ...`
- 验证器 test 入口（verify/package.json）不需要改——它只列 verify_*.mjs 文件名，不涉及 scores 路径

## 12. 交付前检查清单（汇总）

【出处：前身册·05 册(arrange 编排) §§1.3（§〇 交付前必跑验证清单）+ §五「验证步骤」+ §H「交付前跑 verify_delivery.mjs（资产根曲级验证器，未泛化——泛化前用曲级 verify_*.mjs 样板，见 07 册）」】

1. **无头验证器全绿**（exit code 0 才算交付）——verify_delivery.mjs（资产根曲级验证器，未泛化——泛化前用曲级 verify_*.mjs 样板，见 07 册） 七项：加倍检测=0 / 溢出（`e.whole.end <= 总cycles`）/ 旋律音序+时值逐一比对 / 八度叠层 `.add(note(12))` 首音=原值+12 / 和弦同时性（同 begin 音数=和弦音数）/ 段落密度曲线（高潮>主题>序奏>尾声）/ 段落顺序（各音色首次出现 cycle 符合编排）。
2. **防回归断言**：持续音色禁 clip>1（`events.filter(e => e.value.clip > 1).length === 0`）；弦乐垫 release∈[0.3,0.6] 且 clip==null；note 合法性正则放行；无次声波超低频(<c1 即 MIDI<24)；banned 音色清单（如 gm_bassoon）；音效单发（事件数=1）。
3. **渲染参数核对**：grep JS 里的 `setcpm()` 实际值 → `--cpm` 必须等于谱面 setcpm，`--cycles` 必须等于 arrange 总长（传错=内容重复渲染，sunset 事故）。
4. **MIDI 生成后**：`python -c "import mido; m=mido.MidiFile('x.mid'); print(len(m.tracks), m.length)"`
5. **WAV 渲染后**：检查文件大小 > 1MB（否则渲染失败）；尾部静音按"内容时长 + 6s 混响余量"用 `ffmpeg -t` 裁。
6. **audio_analyzer full_analysis**：调性置信 >0.6、速度、LUFS -16 / TP -1.5、峰值不削波、动态范围 >20dB、段落能量曲线。
7. **听感检查清单**：有空间感？力度有起伏？结尾自然衰减？没有打字机感？
8. **用户耳朵 = 唯一终审裁判**（以上皆为地板，不替代听感）。

## 13. 踩坑记录（渲染管线 / MIDI / FluidSynth / 音乐性侧）

【出处：前身册·05 册(arrange 编排) §§踩坑记录 + §〇.8 部分。Strudel 语法/mini-notation 侧陷阱见 E1】

### 13.1 Strudel（管线相关）
- ❌ **gm_bassoon 低+中低音区 = 放屁声/搞笑感**（用户 2026-08-04 听诊小样确认）：d2~d4 区间的短音是"噗噗噗/bububu"，有搞笑感不好听；次中音（a3+）往上勉强可接受。**GM 巴松管低中音区一律拉黑**，低音线一律用 gm_cello（温暖圆润、采样扎实）。v8 验证器 banned 清单已永久加入 gm_bassoon。若将来要用巴松管，仅限 a3 以上音区 + 长音，且先出小样给用户听
- ❌ **尖括号素材上再叠 slow() 会撑爆周期**：`<a b c d>` 本身周期=4（一步一 cycle），再 `.slow(8)` → 周期 32，塞进 8-cycle 段落只响第一个槽位，和声/低音大面积失踪。尖括号周期=槽位数（`!n` 重复算 n），**不要再乘 slow**；要放慢就增加槽位，或用单槽 + `.legato(N)`（⚠️ `<x!2>` 是每 cycle 重触发 2 个事件，**不是长音**，13 册 A4）
- ⚠️ **render_track 尾部静音**：FluidSynth 会把尾音衰减渲染出来，短曲（40 cycle）实测多出 ~11s 尾巴。交付前按"内容时长 + 6s 混响余量"用 `ffmpeg -t` 裁掉，或健康检查发现末段能量为 0 就裁
- ⚠️ **用户耳机低频回放能力弱（2026-08-04 hp100 实验实证）**：sub-100Hz 强短音（尤其攻击性强的簧管类）会让耳机单元过载，产生"啪啪电击声"。诊断配方：用户报毛刺 → 先跑咔哒探测器（文件内爆音）→ 再 `highpass=f=100` 渲染对比版 → 毛刺消失=低频过载，非文件损坏。**处置决策（用户拍板）**：不往成品加 highpass 滤镜（保留原始音色），靠选音回避——低音线用 gm_cello 等起音圆润的乐器，避免低音区+尖锐攻击的组合
- ❌ **render_track --cpm 传错 = 内容重复渲染事故（2026-08-04 sunset/memory）**：sunset 实际 setcpm(32)/64 cycles，误传 --cpm 60 --cycles 120 → 曲子被加速且循环 1.875 遍，两遍内容叠加产生用户听到的"破音"。**教训：渲染前必须 grep JS 里的 setcpm() 实际值**，--cycles 也要和 arrange 总长核对（每首的参数表见 strudel-themes/README.md）。破音/怪声报告先查渲染参数再查音色
- ✅ **免费音源三方听测终审（2026-08-05，用户耳朵裁决）**：MuseScore General（现役 205MB）> FluidR3_GM（141MB）> GeneralUser GS（30.8MB），同一段锯木头测试 MIDI 三音源渲染对比。**不要再提议换免费 SF2**；质感飞跃只剩 BBCSO Discover（VST 路线，需宿主，FluidSynth 管线不直接支持）。
可靠下载源备忘：FluidR3 = Debian 仓库 deb（deb.debian.org/debian/pool/main/f/fluid-soundfont/fluid-soundfont-gm_3.1-6_all.deb，Python ar+tarfile 解包）；GeneralUser GS = GitHub mrbumpy409/GeneralUser-GS **main** 分支 raw。archive.org（503）/musical-artifacts（403）均不可靠
- ❌ **锯木头（sawing wood）机制与处置**：SF2 长音靠 loop 段循环维持，免费音源拼接点粗糙 → 持续长音露出机械重复感；短音/拨奏碰不到 loop 段所以干净。用户听测裁决：拨奏 pizzicato 没问题、弦乐群 string_ensemble 可接受、独奏弦乐长音不接受。修法：日常轻快曲低音线 → gm_pizzicato_strings；慢曲垫底 → gm_string_ensemble_2（低 gain）；永远避免低域独奏 cello/violin 拉长音。
注意 .attack() 在 MIDI→FluidSynth 管线无效（SF2 包络烧死在采样里，export_events 也不导出 attack）——控制杆只有 clip（音长）和换音色
- ❌ **clip 硬切 vs release 淡出（2026-08-13 superdough 引擎源码确证；用户听出"弦乐演奏一半突然掐掉"）**：sampler.mjs 原话注释 `clip = undefined, // if set, samples will be cut off when the hap ends`；不设 release 时淡出默认仅 0.01s ≈ 硬切。**持续型音色（弦乐群/合唱/垫底）禁止裸 clip(1)**——每个事件在边界被一刀切断。
正确写法 `.release(n)`（单位秒；superdough.mjs `endWithRelease = end + release`）：时值奏满后 n 秒自然淡出，尾音搭进下一事件。垫底和弦 release≈0.4~0.5s，收尾长和弦 release(1~1.5)。clip 与 release 可组合：clip(2)+release(1)=响满 2 倍时值再淡出。⚠️ core 里 `.legato(n)` 编译成 clip=n（无头实测 legato(1.5)→事件 value.clip=1.5）——采样乐器上 legato 也只拉长后硬切，无柔尾。
⚠️ 渲染管线必须同步：export_events 导出 release 字段 + strudel_to_midi 里 `dur += release秒 × (cpm/60) × ticks_per_cycle`（SF2 release 包络接管 note-off 后淡出），否则 WAV 仍是掐断的、与网页试听不一致
- ⚠️ 已更正：`.hp()` **现在存在**，是 `.hpf()` 的别名（2026-08 无头验证确认 core 里 hp===hpf）。旧版可能不存在，新版本可直接用
- ❌ **mini 串误加尖括号 = 声部折叠成单音（2026-08 实测）**：`note("<d5 ~ f5 ~ a5 ~ ...>")` 本想写 16 槽普通串，尖括号让每 cycle 只步进一个槽位，再叠 `.slow(8)` 周期爆炸到 128，arrange [16] 段只播 0.125 遍 → 整个声部只剩第一个音（8 个相同 d5 全在段起点）。诊断特征：某音色事件数骤减、note 集合只剩 1 个音、begin 全在段起点。修法：普通旋律串不写 `<>`，只有刻意"每 cycle 一槽"的素材（和弦/低音/长音垫）才用尖括号。
验证器重复检测（key 含 gain/clip）能抓出此类折叠，交付前必跑
- ❌ **Node 下裸测试不走 transpiler**：`note("c4 d4")` 在 Node 里不会被 mini 解析（报 "cannot parse as numeral"），必须 `import { mini } from '@strudel/mini'` 后 `note(mini("c4 d4"))`；或在测试里直接调 `mini("...")`
- ❌ **`degradeBy` 用在和弦素材上会挖出和声空洞**（v6 实测，用户直接听出"该有音却没有"）：`degradeBy(0.35)` 作用在 `<[三和弦]×8>` 上，丢的是**整个和弦的触发时刻**——8 个和弦时刻被随机砍掉 5 个，整小节没有和声。修法：移除 degradeBy，薄雾/稀疏感靠低 gain + lpf 压暗实现。degradeBy 只适合用在**单旋律碎片**上，永远不要用在和弦列上。验证器要加"每时刻和弦音数完整"检查
- ❌ **`.late(n)` 链序决定语义**（v6 实测）：放在**链尾**（`.s().gain().room().late(0.25)`）= 纯平移；放在**链首**（`.late(0.25).s().gain()`）= 原音+延迟音叠加（事件翻倍！）。做回声必须链尾写法。同理 stut 会重置 gain 且产生负时间事件、superimpose 回声计数错乱——**回声的正确写法是显式 stack 多行 + 链尾 late**（v6.1 崩落段：干声0.4 + late(0.25)回声0.22 + late(0.5)回声0.12，验证 5+5+5=15）
- ⚠️ **用户报"有音没演奏出来"的排查路径**（v6 实战）：先写段落对比诊断（v5 vs v6 每段事件数，按音色拆），定位少音段落，再 dump 该段每时刻的音符分布——10 分钟定位到 degradeBy 砍和弦时刻。不要猜"是不是懒加载/混响问题"，直接数事件
- ⚠️ **arrange 的 pattern 是无限循环的**（周期=总长）：导出 MIDI/事件时 queryArc 必须传总 cycles 截断（`queryArc(0, TOTAL)`），否则导出 4 倍长度（memory 变奏曾导出 507s，应 120s）。v7 手写导出器查 0-104 碰巧没错，通用导出器必须显式传总长
- 🎵 **Leitmotif 变奏系统**（某项目实战）：主题曲 DNA 定稿后，场景音乐 = 同一 DNA 的变奏，验证器核心检查"DNA 保真"（旋律音序逐一比对）。变奏手法：慢速独白（回忆）、借用和弦 iv（失去）、收敛配器（私密时刻撤铜管/打击）、头部动机碎片再现（音乐盒闪回）。通用渲染管线：export_events.mjs（传总长）→ strudel_to_midi.py（--cpm）→ FluidSynth(GM.sf2, -g 2.2, 大厅混响) → ffmpeg loudnorm(-16 LUFS, TP=-1.5) → -ar 44100。
封装在 render_track.py
- ❌ **mini-notation 里禁用 `${}` 模板插值**（2026-08 hahaha 实测）：transpiler 只接受静态字符串字面量，`` note(`<${fn('g1')}>`) `` 直接 parse error（Expected "<","[",a letter... but "\"" found）。动态拼接的颠簸地图必须展开写成完整静态串
- ❌ **arrange 段内"单发长音 + 控制值链"会被每 cycle 重触发**（2026-08 hahaha 噗声事故，P1-P7 探针隔离确证）：`note("c6").slow(8)` 单独在 arrange 段 = 1 事件 ✅，但加任何控制值 `.clip()/.gain()/.room()` → 段长 N 个事件全叠在段首（P2/P6/P7 全 ×8）。修法：**单发音效一律用组写法** `note("<[c6 ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~] ...>")`（第一组放音、其余组 ~，周期=段长，实测 ×1）。
验证器要查"音效单发"（事件数=1）才能拦住
- ⚠️ **单音带方括号 `[c6]` 在 arrange 上下文行为不稳**：单独 `note("[c6]").slow(8)` ×1，但部分上下文 ×8；避开方括号单音写法，用裸音名或组写法
- ✅ **鼓采样（bd/sd/hh/oh/cb）已接入 MIDI 管线**（2026-08）：strudel_to_midi.py 的 DRUM_MAP→GM ch10（bd=36/sd=38/hh=42/oh=46/cb=56），鼓通道跳过 program_change 与音色切换循环。验证器需对"无 note 字段的鼓事件"单独核对（鼓采样合法性），不能只过滤 `note!==undefined`
- ✅ **gm_whistle（GM 78 真口哨）在 MuseScore General 里可用**（实测峰值 60%/RMS 21%，FluidSynth -g 2.0 出声），ch1 与 flute 族共享（同曲不得与它们同时发声）
- ✅ **12/8 / 6/8 颠簸重音挪位写法**（hahaha 系列验证）：每小节一组（12/8=12 槽、6/8=6 槽），`<[12槽组] [12槽组] ...>` 周期=组数；"颠"= 把该小节的重音槽位整体挪 1~2 格（12/8 延后颠 6→8=0.667、屁股离地颠只剩 0+0.417；6/8 提前颠 3→2=0.333、拖拍 3→4=0.667）。颤音熄火 = `<[c2*12] [c2*12] [c2*8] [c2*6]>` + `gain(isaw.range(lo,hi).slow(段长))`，密度与音量双递减

### 13.2 FluidSynth / MIDI
- ❌ 默认增益太轻 → 加 `-g 3.5`
- ❌ 不开 `--reverb --chorus` → 完全干声，像 8-bit 游戏
- ❌ SoundFont 下载源：Google Code Archive 和 keymusician S3 都返回错误页面
  - ✅ 可靠源：`https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2`
- ❌ PowerShell 里 `& "path with spaces\fluidsynth.exe"` 被误判为后台 → 用 `cmd.exe /c` 包裹
- ❌ mido 的 `note_off` 必须和 `note_on` 在同一 channel，否则音不会停
- ❌ `end_of_track` 时间必须覆盖最后一个音符的完整衰减，否则尾巴被截断

### 13.3 音乐性
- ❌ 纯机械量化 + 恒定力度 = "打字机"，再好的音色也救不回来
- ❌ I-vi-IV-V 进行太常规 → 发展部加入 iv、bVII、III 等色彩和弦
- ❌ 所有乐器同时进入同时退出 → 分层进入（intro 只有弦乐+钟琴，主题才加钢琴）

## 14. 跨曲风能力与诚实边界（新会话接手必读）

【出处：前身册·05 册(arrange 编排) §§〇.8「跨曲风能力与诚实边界」】

- **方法论曲风无关**：任何风格都走同一条路——先无头探针实测该风格惯用技法的真实行为 → 再写曲 → 验证器全绿 → 渲染。不凭记忆猜风格参数
- **强项区**（已积累验证）：电影配乐/管弦叙事曲、Leitmotif 变奏系统、和风色彩（尺八/筝/太鼓）
- **可迁移但需重新探针**：电子/氛围/极简（Strudel 的 synth/wavetable/euclid/degrade 生态）、中式民谣、游戏 chiptune。这些曲风的"好听惯例"（节奏型、音色链、混音习惯）没有现成积累，动手前必须先在 REPL/探针里验证
- **无 gm_* 采样的乐器**（二胡/古筝/人声等）：用 `samples({名字: URL})` 加载外部采样，或合成器近似——先探针再承诺效果
- **质感上限诚实声明**：gm_* 是 SoundFont 采样，慢速独奏会暴露采样机械感。追求发行级质感 → 导出 MIDI 换专业音源（BBCSO Discover 免费），曲子不用改
- ⚠️ **乐理设计不能吃掉已验证的听感**（v7 教训）：为主题凑"前句半终止收属音"的终止式设计，把 v5 里 b4 长音后的气口（~）填成 e5，用户直接听出退步；转调段改成 A→B7 静止 6 小节也不如 v5 的逐步爬升。**原则：已被用户耳朵验证过的旋律 DNA / 和声推进线，乐理重构时必须原样保留，只在它们周围升级**
- ⚠️ **jux(rev) 别用在旋律上**：两耳同时正反弹旋律会浑浊；旋律加宽用 `jux(p => p.add(note(12)))` 八度镜像（纯八度协和）。jux(rev) 适合琶音/分解和弦。jux 产生 pan=0/1 成对事件，验证器重复检测 key 必须含 pan 否则误报
- ❌ 多个顶层表达式不加 `$:` → 只有最后一个响
- ❌ `.scale("d:major")` 小写冒号格式不稳定 → 用 `"D major"` 或直接写音名
- ❌ 同一 orbit 内多个声部设不同 room 参数 → 互相覆盖，声音忽大忽小

## 15. 文件位置

【出处：前身册·05 册(arrange 编排) §§四「文件位置」】
- 工具链：`workspace\strudel-themes\tools\`（fluidsynth + GM.sf2）
- 生成脚本：`workspace\strudel-themes\generate_midi_v3.py`（最新完整版）
- Strudel 原型：`workspace\strudel-themes\01~04-*.js`
- 输出：`workspace\strudel-themes\example-project-theme-v3.mid` / `.wav`

## 16. 验证步骤

【出处：前身册·05 册(arrange 编排) §§五「验证步骤」】
1. MIDI 生成后：`python -c "import mido; m=mido.MidiFile('x.mid'); print(len(m.tracks), m.length)"`
2. WAV 渲染后：检查文件大小 > 1MB（否则渲染失败）
3. 听感检查清单：有空间感？力度有起伏？结尾自然衰减？没有打字机感？

## 17. 冲突登记（E2 侧新增，其余见 E1 §17）

- 【裁决→ 13 册】**周期 > 段落长的后果**：§2.2 / E1 §14 = "后半被截断（不是重叠）"；§4.2 = "事件重叠加倍"。（同一现象两种相反结论，两边均已在就近节抄出）**以 13 册 A7 为准：后半截断，不是重叠加倍。**
- 【裁决→ 13 册】**`isaw` 渐强/渐弱方向**：§5.D（某作品方法论）= "isaw（反向锯齿）用于尾声渐弱 swell `gain(isaw.slow(8).range(0.06,0.38))`"；E1 §2 Key API Surface 实测 = "isaw.range(0.5,0.26) 实测输出 0.26→0.5 渐强，『isaw 用于尾声渐弱』是错的"。**已裁**：以实测为准，渐弱用 `saw.range(高,低)`；§5.D 旧写法已改。
- 【裁决→ 13 册】**`x!2` / `<x!2>` 能否原地拉长**：§13.1 = "用 `<x!2>` 原地拉长"；E1 规则 13/21 = "❌ `x!n` = n 个短音重触发，非长音"。**已按 13 册 A4 裁**：`<x!n>` = 每 cycle 重触发 n 事件；§13.1 已改单槽 + `.legato(N)`。
- 【裁决→ 13 册】**`degradeBy` / `inside(n,fn)` 可用性**：§4.3 = "均可用"；§13.1 = "❌ degradeBy 用在和弦素材上挖和声空洞（禁用于和弦列）"、E1 规则 17 = "❌ inside(n,rev) 产生幽灵事件"。**已按 13 册 A6/A11 裁**：`inside(n,rev)` ❌；`degradeBy` 和弦层禁用、单音旋律可用；§4.3 已限定语境。
