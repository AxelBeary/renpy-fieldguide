# 04 — Strudel 语法 / mini-notation / 已验证陷阱清单

---

## 1. Cardinal Rule（铁律）

【出处：前身册·04 册(Strudel 语法) §§Cardinal Rule】

**NEVER write Strudel code from memory without verifying against official docs first.** The API has non-obvious naming conventions and the project iterates fast. One wrong function name (e.g. `.hp()` instead of `.hpf()`) throws an exception that kills the ENTIRE `stack()` — the user hears silence or garbage, not a helpful error.

Verification procedure: see `references/api-pitfalls-and-docs.md` for doc-fetching commands.

## 2. Key API Surface（已验证）

【出处：前身册·04 册(Strudel 语法) §§Key API Surface (verified)】

- **Sound sources**: `s("sawtooth")`, `s("triangle")`, `s("sine")`, `s("square")`, `s("supersaw")`, `s("white")`, `s("pink")`, `s("brown")`
- **Notes**: `note("c4 e4 g4")`, `note("60 64 67")` (MIDI), `freq("220 330 440")`
- **Samples**: `s("bd sd hh")`, `.bank("RolandTR909")`
- **Filters**: `.lpf(freq)`, `.hpf(freq)`, `.bpf(freq)`, `.lpq(val)`, `.hpq(val)`, `.bpq(val)`
- **Envelope**: `.attack(s)`, `.decay(s)`, `.sustain(level)`, `.release(s)`
- **Spatial**: `.room(amount)`, `.roomsize(n)`, `.delay(amount)`, `.delaytime(s)`, `.delayfeedback(amount)`
- **Dynamics**: `.gain(val)`, `.velocity(val)`, `.compressor(threshold)`
- ⚠️ **saw / isaw 的 range 方向（2026-08 实测，别凭记忆）**：`saw.range(a,b)` 从第一参 a 走到第二参 b；`isaw.range(a,b)` 反向，从 b 走到 a。渐弱用 `saw.range(高,低)`（或 `isaw.range(低,高)`）；渐强用 `saw.range(低,高)`。之前笔记记「isaw 用于尾声渐弱 swell」是**错的**——`isaw.range(0.5,0.26)` 实测输出 0.26→0.5 渐强，被验证器 dump gain 序列抓出。
验证器断言动态弧线时，只测旋律层（gain 高于伴奏层的事件），否则固定 gain 的左手伴奏会稀释 LFO 信号导致假失败。
- **Time**: `.slow(n)`, `.fast(n)`, `.legato(n)`, `.euclid(p,s)`, `.rev()`, `.palindrome()`
- **Tonal**: `.scale("D major")`, `.transpose(semitones)`, `.chord("C^7")`, `.voicing()`；八度移动用 `.add(note(12))`/`.add(note(-12))`（两方向 2026-08 实测精确；❌ 裸 `.add(12)` 对 note 无效静默返回原值）
  - 【裁决→ 13 册 A3（已裁）】`.transpose(n)` 依赖 `@strudel/tonal`：REPL/引入 tonal 后可用，纯 core 无头路径报 not a function；保守统一写 `.add(note(±12))`。
- **Structure**: `stack(a, b, c)`, `.layer(fn)`, `.superimpose(fn)`
- **Tempo**: `setcpm(n)` — cycles per minute
- **Wavetable**: `.s("wt_flute")` with `samples('bubo:waveforms')`
- **ZZFX**: `.s("z_sawtooth")` with zzfx params (`.curve()`, `.slide()`, `.zcrush()`, etc.)

## 3. mini-notation 符号语义（已验证）

【出处：前身册·05 册(arrange 编排) §§〇.5「mini-notation 符号语义（验证过）」】

| 写法 | 含义 |
|---|---|
| `[c,e,g]` 逗号 | **同时发声**（和弦） |
| `[c e g]` 空格 | 依次发声（琶音/音组） |
| `<a b c d>` 尖括号 | 每 cycle 步进一个槽位 |
| `<[c d e] [f g a]>` | 槽位内是音组：cycle0 快速弹 c,d,e；cycle1 弹 f,g,a |
| `~` | 休止 |
| `x*4` | 重复 4 次；`x/2` | slow(2) |
| `x@3` | 占 3 份时值（长音） |
| `_` | 延长前一个音（见规则 35） |

## 4. 效果器正确函数名表

【出处：前身册·05 册(arrange 编排) §§一「效果器（正确函数名！）」】

| 功能 | 正确 | 错误（不存在） |
|---|---|---|
| 低通滤波 | `.lpf(freq)` | |
| 高通滤波 | **`.hpf(freq)`**（`.hp()` 是别名，新版可用） | |
| 带通滤波 | `.bpf(freq)` | |
| 混响 | `.room(amount)` `.roomsize(n)` | |
| 延迟 | `.delay(amount)` `.delaytime(n)` | |
| 颤音 | `.vib(amount)` | |
| 震音 | `.tremolo(amount)` | |
| 增益 | `.gain(n)` | |
| 连奏 | `.legato(n)` | |

## 5. 信号链顺序（不可更改）

【出处：前身册·05 册(arrange 编排) §§一「信号链顺序（不可更改）」；04 册(Strudel 语法)\references\api-pitfalls-and-docs.md §Signal Chain Order (from effects.mdx)】

midi-film-score 版：
gain → lpf → hpf → bpf → vowel → coarse → crush → shape → distort → tremolo → compressor → pan → phaser → postgain → [dry + delay + room]
**同一效果器只能出现一次**，多次调用后者覆盖前者。

api-pitfalls-and-docs.md 版（from effects.mdx，Effects are applied in this fixed order regardless of chain order）：
1. Phase vocoder (`stretch`)
2. Gain (+ ADSR)
3. `lpf` → `hpf` → `bandpass` → `vowel`
4. `coarse` → `crush` → `shape` → `distort`
5. `tremolo` → `compressor` → `pan` → `phaser` → `postgain`
6. Split to: dry / delay / room (per orbit)
7. `duck` affects orbit volume
8. Orbit → mixer

## 6. Verified API Pitfalls 表

【出处：前身册·04 册(Strudel 语法) §§Verified API Pitfalls（confirmed from official docs, Codeberg `uzu/strudel`, `website/src/pages/learn/`）】

| Wrong (from memory) | Correct (from docs) | Notes |
|---|---|---|
| ~~`.hp(freq)`~~ | `.hpf(freq)`（`.hp()` 也可用） | High-pass filter。**2026-08-23 探针裁决（probe_hp.mjs）：`.hp()` 是 core 里真实存在的 `.hpf()` 别名**（落值 `hcutoff=500`，`.lp()`/`.bp()` 同理有效），早期"不存在会崩"的笔记是版本差异/误判。稳妥起见仍推荐写全称 `.hpf()`，但 `.hp()` 不再是禁用项。 |
| `.scale("d:major")` | `.scale("D major")` | Capital root + space. Colon format appears once in docs but space format is standard. |
| `n("4 7 9").scale(...)` | `note("a4 d5 f#5")` | Direct note names skip scale parsing entirely. Safer. |
| `.cutoff(freq)` | `.lpf(freq)` or `.cutoff(freq)` | Both exist but `lpf`/`hpf`/`bpf` are the documented filter names. `cutoff` also works as alias. |
| `note("<x ~ x ~ x x ~ x>").s("gm_woodblock")` | `note("<d5 ~ d5 ~ d5 d5 ~ d5>").s("gm_woodblock")` | **`x` 不是音名**（c d e f g a b 之外），mini 原样传字符串给采样器 → 定不了音高 → 整声部静音但事件照常存在，验证器只查"事件存在"会漏检。打击采样用真实音名触发（2026-08 实测，v8 已验证写法）。验证器要加 note 合法性检查（正则 `^([a-gA-G][#b]?-?\d+\|\d+)$`） |
| ~~Wrapping all in `stack()`~~ | 顶层多个表达式必须各自 `$:` 前缀 | 无 `$:` 时只有最后一个响。`stack()` 用于声部内分组。（与早期笔记矛盾，此为实测结论） |
| 弦乐垫用 `.clip(1)` 对齐小节 | `.release(0.4~0.5)` | **clip = 事件末尾硬切采样**（superdough/sampler.mjs 源码实证；未设 release 时默认淡出 0.01s ≈ 瞬断）。用户直接听出"弦乐演奏一半被掐掉"。release 单位是**秒**：时值满后 n 秒淡出，尾音搭进下一和弦无缝衔接。收尾和弦用 release(1~1.5)。另注意：core 把 `legato(n)` 翻译成 clip=n（无头实测），对采样音色 legato 同样是"延长后硬切" |

Full pitfall list with doc evidence: `references/api-pitfalls-and-docs.md`

## 7. 完整陷阱清单（api-pitfalls-and-docs.md）

【出处：04 册(Strudel 语法)\references\api-pitfalls-and-docs.md】

### 7.0 Why This Exists（根因案例）

Session 2026-08-03: wrote a full 6-layer film theme from memory. User reported "根本跑不起来，
只有吵闹的动次打次". Root cause（2026-08 旧版本）: `.hp(9000)` does not exist (correct: `.hpf(9000)`). The exception killed the entire `stack()`, leaving only the drum layer audible. Secondary issue: `.scale("d:major")` format is non-standard.

**Lesson: one wrong function name in Strudel doesn't degrade gracefully — it nukes everything.**

> 【裁决→ 13 册 A2（已裁）】`.hp()` 在 core 1.2.6 下是 `.hpf()` 的别名、**可用**；本节旧「不存在会崩」属版本差异误判。规范写法仍统一用 `.hpf()`。

### 7.1 Fatal（throws exception, kills entire stack）

| Wrong | Correct | Evidence |
|---|---|---|
| `.hp(freq)` | `.hpf(freq)` | effects.mdx: "A highpass filter (`hpf`)" — no `hp` anywhere |
| `.lp(freq)` | `.lpf(freq)` | effects.mdx: "A lowpass filter (`lpf`)" |
| `.bp(freq)` | `.bpf(freq)` | effects.mdx: "A bandpass filter (`bandpass`)" — also `.bpf()` |
| `.distort()` after `.lpf()` then `.lpf()` again | One `.lpf()` only | effects.mdx: "all of these are single use effects, meaning that multiple occurrences of them in a pattern will simply override the values" |

### 7.2 Silent wrong output（no error, but sounds wrong）

| Wrong | Correct | Evidence |
|---|---|---|
| `.scale("d:major")` | `.scale("D major")` | tonal.mdx examples: `scale('C minor')`, `scale("F1:minor")`. Capital root + space is standard. Colon format exists for octave-qualified roots but is easy to get wrong. |
| `n("4 7 9").scale("D major")` | `note("a4 d5 f#5")` | notes.mdx: `note("a3 c#4 e4 a4")` is the primary documented approach. `n()` + `.scale()` adds a parsing layer that can silently produce wrong octaves. |
| `.room(0.5).roomsize(10)` on same orbit as another pattern with different roomsize | Use `.orbit(2)` to separate | effects.mdx: "There is only one delay and reverb per orbit... if you attempt to change the parameters on two patterns pointing to the same orbit, it can lead to unpredictable results" |
| `s("supersaw").lpf(sine.range(100,5000).slow(2))` | Add `.seg(16)` before `.lpf()` | effects.mdx: "Will not produce a continually LFO'd low-pass filter due to the tri only being sampled every time the note hits... You can fake it by introducing more sound-generating events, e.g.: `.seg(16)`" |

### 7.3 Style/structure（works but suboptimal）

| Pattern | Better | Why |
|---|---|---|
| Wrapping everything in one `stack()` | Multiple top-level expressions | ⚠️ **不自动叠加**（13 册 A1）：REPL 只播最后一个表达式；每层各自 `$:` 前缀，或包进 `stack()`。 |
| `setcpm()` omitted | Always first line | Without it, default tempo may not match intent. |
| Single quotes for mini-notation | Double quotes | code.mdx: "double quoted strings and backtick strings are turned into mini calls (single quoted strings are left as is)" |

> 【裁决→ 13 册 A1（已裁）】**顶层多表达式不自动叠加**，只有最后一个发声；旧「REPL auto-stacks」笔记作废。

## 8. 文档获取流程（Doc-Fetching Procedure, Windows/PowerShell）

【出处：04 册(Strudel 语法)\references\api-pitfalls-and-docs.md §Doc-Fetching Procedure】

strudel.cc is a JS SPA — curl gets empty HTML. GitHub repo (`tidalcycles/strudel`) redirects to Codeberg.

### Repo location
- **Codeberg**: `https://codeberg.org/uzu/strudel`
- GitHub README says: "Development has moved to https://codeberg.org/uzu/strudel"

### Doc structure in repo
```
website/src/pages/learn/     ← Main tutorial pages (.mdx)
  getting-started.mdx
  notes.mdx                  ← note(), freq(), MIDI numbers
  sounds.mdx                 ← s() for samples and synths
  synths.mdx                 ← waveforms, noise, partials, FM, wavetable, ZZFX
  effects.mdx                ← ALL effects: filters, ADSR, delay, room, phaser, etc.
  tonal.mdx                  ← scale(), transpose(), chord(), voicing()
  time-modifiers.mdx         ← slow, fast, euclid, legato, rev, palindrome
  mini-notation.mdx          ← full mini-notation syntax
  code.mdx                   ← JS syntax, chaining, strings, comments
  samples.mdx                ← sample loading, banks
  random-modifiers.mdx       ← degradeBy, sometimesBy, etc.
  signals.mdx                ← sine, tri, perlin for LFOs
  lfo.mdx                    ← LFO patterns

website/src/pages/recipes/   ← Practical recipes
  arpeggios.mdx
  rhythms.mdx
  microrhythms.mdx

docs/technical-manual/       ← Architecture (self-described as "out of date")
```

### Fetch commands (PowerShell)
```powershell
# List directory contents via Codeberg API
curl.exe -sL -H "User-Agent: Mozilla/5.0" "https://codeberg.org/api/v1/repos/uzu/strudel/contents/website/src/pages/learn" | python -c "import sys,json; data=json.loads(sys.stdin.buffer.read().decode('utf-8-sig')); [print(x['name'],x['type']) for x in data]"

# Fetch a doc page (raw markdown)
curl.exe -sL -H "User-Agent: Mozilla/5.0" "https://codeberg.org/uzu/strudel/raw/branch/main/website/src/pages/learn/effects.mdx"

# Fetch examples directory listing
curl.exe -sL -H "User-Agent: Mozilla/5.0" "https://codeberg.org/api/v1/repos/uzu/strudel/contents/examples" | python -c "import sys,json; data=json.loads(sys.stdin.buffer.read().decode('utf-8-sig')); [print(x['name'],x['type']) for x in data]"
```

**Note**: Codeberg API returns UTF-8 BOM. Always decode with `utf-8-sig` in Python.

### What to verify before writing code
1. Every chained function name → check `effects.mdx` (filters, envelope, spatial, dynamics)
2. Synth source names → check `synths.mdx`
3. Scale/chord syntax → check `tonal.mdx`
4. Mini-notation operators → check `mini-notation.mdx`
5. Time modifiers → check `time-modifiers.mdx`

## 9. clip / legato / release 引擎级行为（源码实证）

【出处：04 册(Strudel 语法)\references\clip-release-engine-behavior.md；场景：某品牌项目 开箱循环 BGM，用户报"弦乐演奏一半突然掐掉"。结论：不是引擎限制，是 `.clip(1)` 用在延续性乐器上。所有证据来自 `npm pack superdough` 解出的引擎源码 + 无头探针实测。§四 MIDI 渲染管线 release 支持归属 E2】

### 9.1 引擎源码证据

**sampler.mjs（采样触发）**
```js
let {
  ...
  clip = undefined, // if set, samples will be cut off when the hap ends
  ...
} = value;
```
- clip 的设计目的就是"事件一结束就掐停采样"。
- 未设 clip/loop/release 时：`duration = sliceDuration`（播满采样切片）。
- ADSR 默认值（helpers.mjs `getADSRValues`）：全部未设时 release 默认 **0.01s**——所以 clip 触发时若没有 release，等于 10ms 内硬切，听感瞬断。

**superdough.mjs（总控）**
```js
const end = t + hapDuration;          // 事件结束时刻（秒）
const fullRelease = Math.max(release, FXrelease ?? 0);
const endWithRelease = end + fullRelease;  // ← release 单位是秒，加在事件时值之后
```
- `.release(n)` = 音符按完整时值演奏，之后 **n 秒**淡出。不是 cycle 单位。
- 尾音可以搭进下一个事件 → 延续性声部无缝衔接的正确工具。

**core 侧（无头实测 debug_clip_legato.mjs）**
- `.legato(n)` 在 @strudel/core 里被翻译成 **clip=n**（事件上只见 `clip: 1.5`，无 legato 字段）。所以对采样音色，legato(1.5) = "延长到 1.5 倍时值然后硬切"——仍是切，只是切得晚。
- clip/legato/release 都不改变 queryArc 的 whole.begin/end（控制值），只出现在 value 里。

### 9.2 听感对应

| 控制值 | 弦乐垫上的听感 |
|---|---|
| `.clip(1)`（每小节一个和弦） | 每个和弦在小节线被硬切——"演奏一半突然掐掉"（用户原话） |
| `.legato(1.2)` 采样 | 稍长的延续，仍然硬切（本质是 clip） |
| `.release(0.4~0.5)` | 和弦奏满一小节，半拍内淡出，尾音搭进下一和弦，无缝 |
| 收尾和弦 `.release(1~1.5)` | 余韵散开，自然收束 |

拨奏/打击等短音采样本身无延续，不需要 release；别给它们加（会糊）。

### 9.3 无头探针模板（verify/debug_clip_legato.mjs）
```js
import * as core from '@strudel/core';
import { mini } from '@strudel/mini';
const { note } = core;

function probe(label, pat) {
  const evs = pat.queryArc(0, 2);
  console.log(`── ${label} ──`);
  evs.slice(0, 2).forEach(e => console.log(
    `  whole[${Number(e.whole.begin)}-${Number(e.whole.end)}]`,
    `legato=${e.value.legato} clip=${e.value.clip} release=${e.value.release}`));
}
probe('裸音', note(mini('c4 e4')).s('gm_piano'));
probe('legato(1.5)', note(mini('c4 e4')).legato(1.5).s('gm_piano'));  // → 只见 clip=1.5
probe('release(0.5)', note(mini('c4 e4')).release(0.5).s('gm_piano')); // → release=0.5 独立字段
```

### 9.4 验证器断言建议
- 弦乐垫声部断言 `value.release ∈ [0.3, 0.6]` 且 `value.clip == null`（防回归）
- 一次性收尾和弦断言 release ≥ 1
- 拨奏声部断言无 release（保持干净短音）

### 9.5 ⚠️ clip>1 是时值乘数，不是秒数（2026-08-24 锯木头事故，实测）
**踩坑现场**：qingtian-v2 怀旧段写 `.clip(6)` 想表达"长音 6 秒"，实际引擎行为 = 事件时值 ×6：
- 4 个音全部拉长 6 倍，b4 拖了 **27.7 秒**（1:24–1:54），四个长音叠一起 = 用户报"几个弦乐一起拉还拉很久，轰耳朵"
- 渲染管线 `strudel_to_midi.py:211` 同样 `ext = e["legato"] or e["clip"] or 1.0`，WAV 与试听一致地炸

**铁律**：
- `.clip(N)` 里 N>1 = 拉长音符（倍数），**永远不是秒数**。想要"音拉长再自然收尾"用 `.release(秒)`
- 想要长音用素材本身的时值（`<a ~ ~ ~>` 尖括号周期记法），别用 clip 放大
- 交付验证器守卫（13 册 D1 修订版）：源码层"持续音色上裸 `.clip(N>1)` 出现数=0"；事件层"每事件真实时值
  =槽长×clip 落在设计表区间"——**禁写一刀断言 `clip>1 个数=0`**（legato 编译成 clip，会误杀规则 16 的合法修法）

**同类坑（同一事故）**：弦乐群和声垫写成 `<[和弦1] [和弦2] [和弦3] [和弦4]>.slow(4)` = 第一个和弦独占整段嗡鸣（尖括号每元素占一周期 × slow(4)），**不是一小节一换和弦**。正确：平铺 4 个和弦 token + `.slow(4)`（每和弦 4 token 中的 1 个……不，平铺 N 个 token + slow(N) = 每 token 占 1 cycle）。用无头探针核对和弦更换时刻再交付。

### 9.6 官方音色名核对配方（附带发现）
`gm_string_ensemble`（无后缀）**不存在**——写错会静默无声，且"全部 gm_* 前缀"验证抓不出来：
```powershell
npm pack @strudel/soundfonts@1.2.6; tar -xzf strudel-soundfonts-1.2.6.tgz
# grep package/gm.mjs 核对准确名字（codeberg API / unpkg raw 路径均 404，npm pack 最稳）
```

## 10. 工作流陷阱规则（04 册(Strudel 语法) SKILL.md Workflow 规则 5–32，语法/mini-notation/周期/触发类）

【出处：前身册·04 册(Strudel 语法) §§Workflow。规则 1–4 见 §10.0；分级标记原样保留】

### 10.0 基础工作流规则 1–4
1. **Before writing any code**: fetch the relevant doc page(s) from Codeberg（procedure 见 §8）。At minimum, verify every chained function name against the effects/synths/tonal pages.
2. **Prefer direct note names** (`note("a4 d5 f#5")`) over `n("4 7 9").scale("D major")` — fewer parsing layers, zero ambiguity, readable.
3. **Use double quotes** for mini-notation, single quotes for plain strings (`'C minor'` as a scale name arg is fine because it's a function argument, not a pattern).
4. **Multiple top-level expressions do NOT auto-stack.** Only the LAST expression is played by the REPL. To play multiple layers simultaneously, EACH expression must be prefixed with `$:` (e.g. `$: note("c4").s("triangle")`). Alternatively, wrap everything in a single `stack()` call. Use `stack()` for sub-grouping (e.g. two drum layers sharing `.slow(2)`).（与 §7.3 "REPL auto-stacks" 冲突，见 §17）
5. **First line is always `setcpm(N)`** — no exceptions.
6. **After writing**: tell the user exactly what they'll hear (tempo, key, texture, which layer does what) so they can diagnose issues by ear.
7. **If code fails**: ask for browser console (F12) errors. Strudel exceptions name the offending function — match against docs.

### 规则 8 — ❌ `/N`（slash-slow）在 arrange 段内不改变触发周期
（2026-08 newtheme 实测，debug_slash2.mjs）：`note("[c,e,g]/8")` 直接 queryArc(0,16) 看着干净（周期 8），但塞进 arrange 段内会每 cycle 重新触发一遍，8-cycle 段产生 8 个 begin 相同的重复事件（验证器"无重复触发"当场抓出）。
**arrange 段内垫层用 `note("<[ch]!N>")`（尖括号+!重复）——⚠️ 2026-08-24 探针更正（probe_bang2 实测）**：`!N` = N 个事件、每 cycle 重触发一次（`<g2!8>`=8 事件 dur 各 1），适合脉冲式垫底；**要真正单发持续长音（踏板/定音鼓滚奏底）必须用规则 16 的 `<ch ~ ~ …>` + `.legato(N)`**（实测 1 事件、clip=N）。原文"只触发一次"的说法是错的**，禁用 `note("[ch]/N")`；低音根音 `note("g1/8")` 同理改 `note("<g1!8>")`。

### 规则 9 — ⚠️ 旋律串周期三陷阱
（2026-08 newtheme/next 实测）：(a) **裸 mini 序列（无 `.slow()` 无 `<>`）周期 = 1 cycle**——8-cycle 段落里 5 音动机会被重复 8 遍（验证器报"旋律音数 = 期望×段长"），旋律串必须显式 `.slow(N)` 或用尖括号对齐段长；(b) **token 数 × slow 系数必须是整数 cycle**（17 token `.slow(8)` = 周期 8.5 → 音符跨整数边界被切半 → 同 begin 重复）；(c) **即使周期整除段长，
每槽时值也必须整除 1 cycle**——9 槽误当 8 槽 + slow(8)：周期=8 整除段长，但槽时值 8/9 → 跨界事件在 arrange 内被重发为**完全相同的成对重复**，且**独立 queryArc 探针不复现、必须带 arrange/stack 才复现**。数 token 要数全所有 `~`（尾随 `~` 也算，见规则 12）。通用对齐：槽位数 × slow 系数 = 段落长（16 tok×slow(8)=8、32 tok×slow(16)=16），末音后补 `~`，确保每个音的 whole 不跨整数边界。

### 规则 10 — 重复触发调试工具
`scripts/strudel__debug_dups.mjs`——从 verify/ 目录跑（依赖同级 lib.mjs），dump 全 key 重复事件+指定音色精确时序。根因解读表在文件头：重复 begin 集中在段首 = 周期不整除或 arrange 段内误用 `note("[ch]/N")`；重复散布在小数位置 = token 数×slow 非整 cycle。
⚠️ 探针方法论教训：手动探语义必须走 transpiler+m()（同 loadEvents 路径）；裸 `vm.runInContext('note("c/8")')` 不经过 mini 解析，返回字面字符串，会得出错误结论（2026-08 实测踩坑）。

### 规则 11 — ❌ 卡农/错位声部不用 `.late(n)`，用显式休止序列
（2026-08 j- 系列实测）：链尾 `.late(1)/late(2)` 在 arrange 段内（主题周期=段长）会把主题**末音回绕到段首**——回绕落点与另一声部原位音重合时，`begin|note` 完全重复，验证器重复检测当场红。正确写法：每个声部写恰好等于周期槽位数的显式休止序列（16 槽主题：声部1 原位 `c4 ~ ~ ~ e4...`、声部2 `~ ~ ~ c4 ~ ~ ~ e4...` 开头、声部3 `~ ~ ~ ~ ~ ~ c4...` 开头），逐音可断言、零回绕。

### 规则 12 — ❌ 错位/平行序列必须逐行数槽，恰好等于周期槽位数
（2026-08 j- 系列 knotT1 事故）：赋格三声部里一个声部少写一个 `~`（17 槽而非 16），周期变 17 不整除 8-cycle 段 → 段内事件全部重叠翻倍。写多行平行序列时**一行一行数**，别信注释里写的数字。

### 规则 13 — ❌ 结尾长音别用 `x!2`
（2026-08 实测）：`g4!2` 按槽位**重复触发**同一音（产生两个重复事件，重复检测抓出）。拉长末音用独立声部：`note("~ ~ ~ ~ ~ ~ ~ g4").slow(8).clip(2).release(1.5)`（单事件 + clip 拉长 + release 自然淡出）。

### 规则 14 — 🥁 GM 定音鼓只调主/属二音
（2026-08 实测+古典惯例）：SF2 定音鼓采样音区不全，写满音阶阶梯（c2 d2 e2 f2...）部分音可能哑或音色突变。只用主音/属音低音区：D 调 d2/a1、C 调 c2/g1、Eb 调 eb2/bb1、G 调 g1。渐强用 `gain(saw.range(低,高).slow(段长))` 铺在交替二音上。

### 规则 15 — ❌ `note(JS变量)` 不被转译——整串变单个非法 note，整段静音
（2026-08 title2 事故，两首同时中招）：转译器只转 `note("字面量")`；`const mel = bars.join(' '); note(mel)` 里 `mel` 不经过 mini 解析，全部 56 token 变成一个音值=`"f4 g4 a4 ..."` 的非法事件（事件存在、验证器若只查事件数会放行，采样器静音）。修法：长串必须**内联字面量**；要防手数错位就用生成脚本（b7(...小节).join + 断言每条 56 token，见 verify/gen_huazhixiong.mjs 模板）。
⚠️ 同理：谱内变量名不能叫 `m`（转译器内部注入 `m()`，撞车报 Cannot access 'm' before initialization）。

### 规则 16 — ❌ 跨周期长音事件被 arrange 按 cycle 查询重复 N 次
（2026-08 title2 实测：`<[2和弦]>.slow(4)` 重复 4 次、`note("g2").slow(8)` 重复 8 次，验证器"无重复触发"抓出）：单事件时值 >1 cycle 时，arrange 在每个 cycle 都查到它。修法：**长音写成 1-cycle 槽位 + `legato(n)` 拉长发声**——`note("<[ch] ~ ~ ~ [ch2] ~ ~ ~>").legato(4)` / `note("<g2 ~ ~ ~ ~ ~ ~ ~>").legato(8)`；legato 是控制值不改 queryArc 时值，零重复。

### 规则 17 — ✅ 回文/逆行曲式的正确写法
（2026-08 title2·余生站 探针实测，A==reverse(A.rev) 精确成立）：**跨周期真逆行 = `.revv().late(段落长)`**（绕时间 0 镜像后归位，arrange 段内 16 事件零溢出）。
⚠️ `.rev()` 是**按周期内反转**——对 `.slow(8)` 的长旋律无效（反转发生在每周期内部，长音跨整周期位置不动）；❌ 和弦上别用 `.rev()`（产生负时间幽灵事件）；❌ `inside(n, rev)` 组合也产生幽灵事件（2026-08 title2 实测，回文一律用外层 `revv().late()`）；纯 JS 探针里必须 `.rev()` 带括号（`.rev` 无括号只在 REPL 转译器下可用，裸跑返回 function）。回文段装配模式：声部装配函数接 `rev` 参数，慢速旋律声部逐一 `revv().late(N)`，周期声部（拨奏/琶音）原样。
> 【裁决→ 13 册】此处「❌ `inside(n, rev)` 组合也产生幽灵事件」；而 05 册(arrange 编排)\SKILL.md §〇.5「其他已验证函数」记「`inside(n, fn)` 可用」。两边照抄。

### 规则 18 — ✅ 7/8 拍（不对称拍）配方
（2026-08 title2·画只熊 探针实测，网格零偏离）：每小节 7 个八分音符 = 0.875 cycle；**56-token 字面量 + `.slow(7)`**（每槽 0.125），`arrange([7, pat])` = 7 cycles 正好 8 小节循环一遍。❌ 别用 `cat()+fast(8/7)`（边界事件错位：2 小节实出 16 事件≠14，尾音乱序，探针实测弃用）。多行小节数组写法用生成脚本断言 token 数（手写 56 token 首版被抓出 6 处错位）。

### 规则 19 — ❌ mido 渲染管线 `--name` 只收 ASCII
（2026-08 实测）：track_name 用 latin-1 编码，中文曲名直接 `UnicodeEncodeError: 'latin-1' codec can't encode` 渲染崩溃。render_track.py 的 `--name` 一律用拼音/英文（如 `example-project Title2 Yushengzhan`），中文名只放谱子注释和 README。✅ 已在管线加固：strudel_to_midi.py 自动降级非 ASCII 曲名为 'Track' 并打印警告，不再崩溃（2026-08-23 实测）。（渲染细节归属 E2）

### 规则 20 — ❌ 和弦组 `[a,b,c]` + 标量控制修饰 = 事件翻倍（双触发）
（2026-08-23 hum-2 实测，17 轮探针定位）：`note("[c3,e3,g3] ...").slow(6)` 裸跑 9 事件正常，但加 `.s()` / `.release()` / `.gain(标量)` / `.pan()` 中任何一个**标量控制**就变 18 事件——每个音被切成两个 part 片段（`part=[0,1]`+`part=[1,2]`，whole 相同）双触发，垫底音色会变糊变厚。**唯一不翻倍的是 Pattern 型控制**（`gain(saw.range(...))`，part 保持完整 [0,2]）。
诊断特征：重复事件 `begin|note` 完全相同，段内重复检测抓出。修法：**和弦垫不用和弦组，拆成 N 条独立单音线**（单音模式无 part 切分），各自 `.slow(段长)` + Pattern 型动态，验证器断言事件数=音数。**arrange 段内变种（2026-08 you- 告白曲实测）**：`note("[和弦]").slow(3)` 裸写只触发 1 次，但**加任何一个标量控制（哪怕只加 `.gain()`）就按段长 N 逐 cycle 重触发 N 次**（[3] 段触发 3 遍，全在 begin=0 完全重叠）。
arrange 段内的持续和弦一律用**尖括号槽位** `note("<[和弦] ~ ~>")`（周期=槽数，和弦占第 1 槽，控制值随便加）或规则 16 的单槽+legato。

### 规则 21 — ❌ `!n` 是"重复 n 次"不是"延长 n 拍"
（2026-08-23 实测）：`c4!3` = 3 个独立短音事件，不是 1 个长音。写精确长音 = **单槽 + `.legato(n)`**（legato 编译成控制值 `clip=n`，事件 value.clip 可查；真实时值 = 槽长 × clip，验证器和 MIDI 管线都按此口径）。**细分（2026-08-24 探针实测）**：休止上的 `~!4` = 静默延长 4 槽（✅ 实测：后续音如期落在第 12 槽，不产生事件）；音符上的 `x!n` = n 个短音重触发各占 1 槽（❌ 非长音）。即 `!` 对休止是延长、对音符是重复。
> 【裁决→ 13 册】此处「❌ `x!n` = n 个短音重触发，非长音」；而 05 册(arrange 编排)\SKILL.md §踩坑「尖括号素材上再叠 slow()」记「要放慢就增加槽位或用 `<x!2>` 原地拉长」。两边照抄。

### 规则 22 — ✅ 从 MIDI 转录旋律进 Strudel 的可靠流程
（2026-08-23 用户哼唱 2.mid 转录实测）：手抄 48 槽旋律串必错（首版 3 处长音写丢、休止数错导致整体偏移）。流程：① mido dump 权威数据（midi/start_beat/dur_beat 表）；② Python 脚本按拍位生成槽串+legato 串（断言槽位不冲突、不越界）；③ 验证器逐音对照权威表断言音序/起始/时值三口径全等。生成脚本模板见 workspace-temp/gen_hum2_slots.py。

### 规则 23 — ⚠️ gain 值 = 未来的 MIDI velocity，写谱要有"极弱采样层陷阱"意识
（2026-08 全库取证，63 首实测）：渲染管线 gain×127 线性映射 → gain 0.1–0.2 = velocity 13–25 → SoundFont 命中极弱采样层（发闷/发虚/无泛音），整曲听感 = "简陋/像 demo"，与谱子好坏无关。健康区间（**MIDI 渲染曲口径，见 13 册 D9**）：旋律主奏 **0.42–0.58**、伴奏垫 **0.24–0.32**、**低音 0.28–0.36**、点缀 0.22–0.30、SFX 爆点 **0.55–0.75**；**浏览器试听语境**沿用旧档 0.35–0.5 / 0.2–0.3 / 0.15–0.25。
成品被嫌"简陋"时先跑力度审计（`07 册(交付验证)` §1.10 + scripts/strudel__velocity_audit.mjs），渲染端抬升即可，别急着重写谱。（渲染端参数归属 E2 midi-humanize-realism）
⚠️ **2026-10-17 更正（本册旧文把 piecewise 写成了通用默认包，实测是错的）**：`--velmode piecewise` 只对**力度塌陷**的谱（审计 avgVel ≤ 34）用；谱面本来就落在健康区（36–46）时再抬会**过亮**（实测同一份 A03：piecewise avgVel 60.6／中位 69 vs linear 39.7／中位 50）。**健康区一律 `--velmode linear`**。判据见本册规则 33。⚠️ 2026-11-16：低音档 0.15–0.25 对渲染曲作废，档位见 13 册 D9

### 规则 24 — ✅/⚠️ `fs4`/`cs3` 德式升号记法（2026-08-24 状态更新）
mini 同时接受 `fs4`/`f#4`（浏览器试听都正常）。`pipeline/strudel_to_midi.py` 的 `to_midi()` 曾只认 `#`/`b` 后缀（`fs4` → `int('s4')` ValueError，2026-08 《某项目》渲染崩溃），**现已支持 's' 后缀（实测 fs4=66 / cs3=49 ✓）**——外部曲（某作品全曲用此记法）可直接渲染不崩。自写新曲仍推荐 `f#4`/`c#3`（可读性）；验证器 note 合法性正则用 `^([a-gA-G][#bs]?-?\d+|\d+)$` 两种记法都放行。

### 规则 25 — ✅ 可歌唱长旋律配方：每音占一槽，相邻槽自动连奏
（2026-08 《某项目》主题实测）：`~` **不延长**前音时值（每槽时值独立；Tidal"休止延长前音"的直觉在这里是错的，探针实测）。慢速歌唱旋律（setcpm(24) 每槽 2.5s）把每个音写进自己的槽位 `"d4 f4 a4 a4 bb4 f4 e4 a4 ~ ..."`，相邻槽天然首尾相接、无缝无重叠。❌ 别给旋律加 `.legato(2)`：每音延长进下一音槽位，相邻二度音叠在一起打架（实测 bb4×a4 小二度重叠）。踏板式长音 = 尖括号槽位 + `.legato(N)`（规则 16）。

### 规则 26 — ❌ `/n`、`(x/n)`、嵌套组——三种"长音记法"全部不可用
（2026-08 《某项目》探针轮实测排除）：(a) `(d4/2)` 括号记法不存在 → parse error `Expected "<","["... but "(" found`；(b) `d4/2` 是"把这槽细分成两个连续 d4"（subdivision），不是一个双倍长音，与兄弟音并排时边界互相重叠（实测）；(c) 嵌套组 `[d4 ~ ~] f4 [a4 ~ ~ ~]` 时值语义不可控（每音起止位置不可预测，探针弃用）。❌ 另：`.struct()` 蒙版作用于长音踏板素材（`<d2!8>`）是 no-op（实测 8 事件原样不变）——鼓阵型一律尖括号显式写槽。
长音**跨小节**的可靠路径：规则 16 尖括号 + legato（**小节内**长音见规则 35：`@`/`_`；13 册 A17）。

### 规则 27 — ❌ 控制序列周期 ≠ 事件间距 → 阶梯效果失效
（2026-08 《某项目》合唱坑，探针实测）：4-cycle 长和弦 + `gain("<0.07 0.1 0.13 0.16>")`（周期 4）→ 和弦全在 phase 0 触发、全采样第一值 0.07，"阶梯渐强"退化成恒定音量。修法：**控制序列展开成 事件间距×个数 的完整周期**（16 槽阶梯 `<0.07 0.07 0.07 0.07 0.1 ...>`），让每个事件落点采到不同档。通用原则：尖括号控制序列的周期必须与事件 onset 间距匹配，否则所有事件采样同一相位。

### 规则 28 — ✅ "围绕用户旋律编曲"完整流程
（2026-08-24 hum-2 两版实测，用户交来自己的哼唱/桌面 MIDI 要求"改得更好听"）：铁律 = **旋律一个音不动，只升级外围**（和声/配器/曲式/速度）。步骤：① 先查 scores/ 是否已有该旋律的忠实转录（用户会重复提交同一旋律，昨天转录的今天别重转）；② mido dump 权威表 → 规则 22 槽串转录；③ 旋律定义成**共享 const**（48槽 melN + legato 值串），全曲所有段落引用同一个——逐位一致有代码保证；④ 变奏只动外围：主奏乐器轮换（钢琴→英管→弦乐齐奏）、八度 `.add(note(±12))`（两方向均实测精确）、
伴奏密度递增；⑤ 周期铁律逐项核对：旋律 48 槽×slow(6)=6 周期 → **含旋律的段落必须是 6-cycle 段**，琶音 24 音×slow(6)=6，垫层 6 槽尖括号=6；⑥ 验证器直接复用 mido dump 的 EXP_MIDI/EXP_START/EXP_DUR 三数组，每个旋律段断言"27音齐全+音序+起始+真实时值"四口径，移调段把期望数组整体 ±12 映射；⑦ **用户 MIDI 里的速度常是录音软件默认值（如 ♩=120）不是真实意图**——放慢到呼吸得开的速度（本案 120→80）并向用户说明这是"速度纠错"。渲染：--cpm 必须等于谱面 setcpm，
带力度修复参数包**仅在审计判定力度塌陷（avgVel ≤ 34）时**使用：`--velmode piecewise --humanize 0.3 --fsgain 1.8`；**健康区（36–46）用 `--velmode linear --humanize 0.3 --fsgain 1.8`**（判据见规则 33）。交付前 audio_analyzer 查峰值/调性/能量曲线。（渲染/MCP 归属 E2）

### 规则 29 — ✅ 用户报"旋律融不进节拍/怪怪的" = 自由节奏哼唱的诊疗
（2026-08-24 hum-2-orch-fit 实测，78 断言绿）：诊断签名 = 哼出来的 MIDI 乐句长短不一（实测 10.5/4.5/6/4.5 拍）、高潮落弱拍、总拍数非小节整数倍（22.5 拍）→ 伴奏按小节严格换和弦，重音永远对不上 → "各走各的"。用户常自带授权："随手哼的，节奏可能不符合现代音乐"。**修法纪律：音高一个不改**（查重坐实的原创 DNA，只动节奏）：① 重排成 N 乐句 × 8 拍（每句 2 小节 = 16 个八分槽 × `.slow(2)` = 2 cycles，整除段长）；② 长音/高潮落拍 1（强拍），结尾落主音；
③ **旋律切成按句的独立图案**（ph1~ph4 各自周期=段长）——别把整条旋律做成一个长图案塞进多个段（周期≠段长时每段重播整条）；④ 和声/拨弦/琶音全踩乐句边界；⑤ **16 槽+legato 串绝不手敲**——本会话手敲三版全错（legato 值、槽数必有一错），换生成器一次过：每句写设计表 `[拍点, 音名, 时值(拍)]` → 脚本按拍点展开成槽串+legato 串（断言槽位不冲突、不越句尾）→ 无头逐音验证起拍/时值 → 输出原样贴进谱（模板 `<资产根>/verify/gen_hum2fit.mjs`）；
⑥ 验证器期望 = 设计表的 (拍, MIDI, 时值) 逐音断言 + 全曲音高序列仍 ≡ 原始 MIDI dump（重排不改音序）。用户未授权动节奏 → 走规则 28 忠实转录路线，只改速度与配器。（生成器脚本归属 E2）

### 规则 30 — ❌ 垫层和弦禁用 `<[四个和弦]>.slow(N)` 角括号循环写法
（2026-08-24 qingtian 嗡鸣事故，probe_chordpad.mjs 复跑实锤）：`chord("<[d,f,a] [g,b,d] [a,c,e] [d,f,a]>").slow(4)` 看似"每小节换和弦"，实测 = **每个和弦占满 4 cycles（周期 16）**，4 小节段落里只有第一个和弦响满整段 → 全曲嗡同一个和弦，被厚织体盖住很难发现。
**修法：平铺方括号序列** `chord("[d,f,a] [g,b,d] [a,c,e] [d,f,a]").slow(4)`（实测 24 事件、每 1 cycle 一换、周期 4 ✓；`note(...)` 写法同样生效）。❌ 另：`<>` 序列本身周期 = 元素个数（4 元素 = 周期 4），别按"1 周期内轮播"的直觉写。

### 规则 31 — ⚠️ 休止槽单发长音 + 标量控制链 = 独立探针 1 事件（2026-08-24 实测，但仅独立验证）
`note("c2 ~ ~ ~ ~ ~").slow(6).s(...).gain(0.3).release(1.5)` 经 loadEvents 独立跑（总长 6）= 恰好 1 事件，无重触发——比 hahaha 坑（arrange 段内单发长音+控制链逐 cycle 重触发）的"组写法"修法更简单。**但只在独立 pattern 上下文验证过，未验证进 arrange 段后的行为**——用进 arrange 前必须在目标上下文跑单发断言（事件数=1）。arrange 段内长音的已验证安全路径仍是规则 16（单槽+legato）与规则 20（尖括号槽位）。

### 规则 32a — ❌ clip 的两层语义冲突：浏览器=硬切，MIDI 管线=时值乘数
（2026-08-24 qingtian"轰耳朵"事故全链实锤）：谱面 `.clip(6)` 在浏览器试听里只是"硬切采样"（事件 dur 不变，probe_clip6 实测），但 `strudel_to_midi.py` 第 211 行 `ext = legato or clip or 1.0; dur ×= ext` —— clip(6) 把 MIDI 音长 ×6（b4 被拖成 27.7 秒持续音 = 用户听到的"1:24 弦乐轰耳朵"元凶）。
渲染曲一律禁裸 `.clip(N>1)`，拉长一律 `.legato(n)` 或 `.release()`；验证器按 13 册 D1 两层守卫写（拦截误用、放行 legato）。⚠️ 规则 13 的末音 `.clip(2)` 示例是浏览器试听语境——走 MIDI 渲染同样被 ×2，渲染曲末音延长改用 `.legato(n)`。

### 规则 32b — ⚠️ 乐句"冷启动"三要素 = 听感"乱插入/粘贴感"
（2026-08-24 hum-2-orch-fit 第二轮教训）：节奏已量化后用户仍抱怨某段"像乱插入的"→ 查该乐句入口是否三件事同时发生：(a) 小节线后冷启动（前句长音被小节线掐断，新句第一拍突然起步）(b) 主奏音色在这里换 (c) 和声同时切换——三者叠加耳朵读成"粘贴了一段新的"。
修法（结构验证 78 断言 ✅；用户耳朵终审待定 ⚠️）：① **把弱起音挪到前一句尾部跨小节线衔接**（如 ...F G A B → 下一小节第一拍顶点音长停），旋律读成一条连续的线；② **第一遍全程统一主奏音色**，音色变化推迟到变奏遍（变奏才是听众期待变化的地方）；③ 还原原哼唱里的气口——下行后留原样的呼吸拍再进二爬；④ 前句尾部 `saw.range(低,高).slow(段长)` 渐强推向弱起，顶点音用 `isaw.range(低,高)` 强起后渐收（方向见 §2 Key API Surface 实测）。
**工作流信号：用户修过一轮后说"还是" = 表层修法没命中病根，重新诊断入口/接缝结构，不要继续在表层参数（配器浓淡/音量）上微调。**

### 规则 33 — ⚠️ 力度抬升参数必须按审计结果分档（`piecewise` 不是默认包）
（2026-10-17 实测更正，本册规则 23/28 旧文的口径冲突在此裁决）：`--velmode piecewise`（≤40×2 / 41–70×1.35 / >70 原样）是**给"力度塌陷"谱**打的补丁，不是通用默认。判据：**先跑力度审计，avgVel ≤ 34（耳语档）才上 piecewise**；**36–46（健康区）一律 `--velmode linear`**，否则过亮。
实测证据（同一份谱面 A03，gain 本来就在 0.15–0.5 健康区）：`piecewise` → MIDI 力度 **均值 60.6 / 中位 69 / 峰值 88**；`linear` → **均值 39.7 / 中位 50**。两版 WAV 峰值同为 84.2%（loudnorm 归一），差别在**音色层**——过抬会点亮更硬的采样层，听感发紧。velmode 以逐首审计为准，⛔ 单首外推整批（13 册 D8）

### 规则 34 — ⚠️ 谱面时长 ≠ 成品 WAV 时长（做 loop 必须扣尾巴）
（2026-10-17 两条实测）：WAV 比公理值长，差值三段——① 末音 `.release(秒)` 被渲染器按时长延长（A21 谱 `release(4)` → 约 +8.6s）；② `pipeline/strudel_to_midi.py` 固定追加 **2 cycle** 收尾；③ FluidSynth 混响尾 ≈ +3s。
实测：A21 谱 20 cycles@26cpm = 46.2s → MIDI 54.8s → **WAV 57.8s**；A03 谱 56@34 = 98.8s → **WAV 99.2s**（无长 release，几乎不差）。
⇒ **场景曲不用管；无缝 loop 的曲子末小节不写长 release，成品按契约长度硬裁后再验接缝。**

### 规则 35 — ✅ 小节内长音用 `@`／`_`；❌ 别拿 `~` 当延长（2026-11-16，裁决＝13 册 A17）
每小节一组写在尖括号里：`note("<[e5@3 d5] [c5 _ _ d5] [e5 f5 g5@2] g5>")` → 实测 e5 0.75／d5 0.25、c5 0.75／d5 0.25、g5 0.5、末小节 g5 满 1 cycle。
组数必须等于或整除所在 arrange 段长。持续类乐器（管／弦／人声）一个音要唱多久就写多久，并配 `.release(0.2)`（旋律）或 `.release(0.4)`（垫）。
病例：音符表按「每小节 4 格、休止写 `~`」机械转写 ⇒ 持续类乐器全成短点。规则 26 的「唯一可靠路径」只指**跨小节**长音。
gain 档位与「过闸 ≠ 形状合格」见 13 册 D9／D8（规则 23 的低音档 0.15–0.25、§16.1 第 5 条的 0.08–0.14 对渲染曲作废）。

## 11. 八度 / 移调 / 转调的正确写法

【出处：前身册·05 册(arrange 编排) §§〇.5「八度/移调的正确写法」】

- ❌ `.add(12)` 对 note 无效（静默返回原值 + 警告 "Can't do arithmetic on control pattern"）
- ✅ `.add(note(12))` — 加 12 个半音 = 高八度
- ⚠️ `.transpose(12)` 在 note pattern 上**依赖 `@strudel/tonal`**：REPL/引入 tonal 后可用，纯 core 无头路径报 not a function（13 册 A3）；保守统一写 `.add(note(±12))`
- 和声叠层同理：`ch.add(note(12))`
> 【裁决→ 13 册 A3（已裁）】`.transpose(n)` **条件成立**：REPL/引入 tonal 后可用，纯 core 无头路径报 not a function；保守统一写 `.add(note(±12))`。

## 12. strudel.cc REPL 面板与 I/O 能力（2026-08 实地核查）

【出处：前身册·04 册(Strudel 语法) §§strudel.cc REPL 面板与 I/O 能力；另参 05 册(arrange 编排)\SKILL.md §〇.7】

右侧面板 7 标签：`welcome` / `patterns`（片段库，可 import/export）/ `sounds` / `reference`（内置完整 API 文档，552 函数，20 分类——比外部文档站更权威，learn/* 路径部分 404）/ `export` / `console` / `settings`。

- **自定义音色**：sounds→import-sounds 拖文件夹；子文件夹名 = 音色名（`s("名字")`），同目录多采样用 `.n(0/1/2)` 索引（0 起始、字母序）。代码内也可直接 `samples({ name: 'URL' })` 或 `samples('github:org/repo')`；别名用 `soundAlias`/`aliasBank`
- **导出**：export 标签**只有 WAV**（可设起止 cycle、采样率、复音数），**没有 .mid 导出**
- **MIDI 是实时输出，不是文件转换**：`note(...).midi()` 走 WebMIDI，配 `.midiport()`/`.midichan()`/`.ccn()`/`.ccv()`/`.progNum()`/`.sysex()`；键盘输入 `const kb = await midikeys('设备名')`。要得到 .mid 文件只能接 DAW（或虚拟 MIDI 端口）录制。settings 里 Audio Engine Target 可切 `osc` 输出到外部 OSC 软件
- **值得引入作曲的未用技法**（按实用性）：`stut(n, gain, time)`/`echoWith` 回声重影 > `slice(n, pat)` 采样切片重组 > `chunk(n, fn)` 周期性反转 > `ply(n)` 事件加密
  - ⚠️ **2026-12-08 删去 `swingBy(x, n)`**：13 册 A5 裁定 swingBy 事件被**复制不偏移**（8→16），达不到「去机械感」的目的。 > `every/when/mask/within/scramble`。
⚠️ **stut(n) = n 层总数 = 原音 + (n−1) 回声**，不是"原音 + n 回声"（2026-08-24 credits 实测：`<8音>.stut(2, 0.5, 0.2)` → 16 onset = 8 原音 gain1.0 + 8 回声 gain0.5；core 源码 `_t(0, n-1)` 佐证）。回声偏移 +time、gain 按 gain^k 衰减；裸查含负 begin 预卷碎片，经 arrange + hasOnset 过滤后干净
  - 【裁决→ 13 册 A5（已裁）】`swingBy` ❌（事件被复制不偏移，8→16）；`scramble` 对 note pattern 返回 0 事件、用法存疑。旧「值得引入」清单是**实测前愿望，作废**；上句已删 `swingBy`。
- **无头验证器陷阱**：`queryArc` 事件的 `value.note` 是双重表示——未做音高运算的是音名字符串（"d3"），经 `.add(note(2))` 等运算后变 MIDI 数字。比较音值前必须统一转换（toMidi 助手在 册 05（arrange 编排） skill，见 E2），否则 `Number("d3")=NaN` 全线假失败

### 12.x 新技法速查（无头逐条验证）
【出处：前身册·05 册(arrange 编排) §§〇.7「新技法速查（verify/verify_newtech.mjs 逐条验证，15/15 绿）」】

| 技法 | 写法 | 验证过的真实行为 |
|---|---|---|
| 回声 | `.stut(3, 0.5, 0.25)` | ⚠️ **n = 总层数**：原音 + (n−1) 回声（2026-08-24 探针裁决：stut(2) 8音=16 onsets，原音 gain1.0 + 1 回声 gain0.5；core 源码 `_t(0, n-1)`），gain 按 gain^k 衰减；回声含负 begin 预卷碎片 ✅ |
| 回声+变换 | `.echoWith(2, 0.5, fn)` | ⚠️ fn 作用于**全部层含原音**（不是只变回声）✅ |
| 连击压缩 | `.ply(2)` | 每音在原窗口内压成 n 连击，事件数×n ✅ |
| 周期变换 | `.every(2, fn)` | 每 n 个循环应用一次 ✅ |
| 蒙版 | `.mask(note("x ~ x ~"))` | 只保留蒙版位置的事件 ✅ |
| 区间变换 | `.within(0.5, 0.75, fn)` | ⚠️ **3 参数**（begin,end,fn），只变区间内 ✅ |
| 欧几里得连奏 | `.euclidLegato(3,8)` | n 个首尾无缝事件 ✅ |
| 分块变换 | `.chunk(2, fn)` | 可调用、事件数守恒；排序语义复杂，保守用 ⚠️ |
| swingBy | — | ❌ 事件被复制而非偏移（8→16），不推荐 |
| scramble | — | ❌ 对 note pattern 返回 0 事件，用法存疑 |

## 13. 长代码灌入 strudel.cc 编辑器的正确姿势（2026-08 浏览器注入实战）

【出处：前身册·04 册(Strudel 语法) §§无头验证器陷阱下方长代码条目 + references\strudel-cc-browser-injection.md 全文】

### 核心教训
试听完整曲子（如 v7 主题曲 12KB 代码）时，**别用 browser_type 大段输入**。
CodeMirror 只接受开头一小段（实测 12KB 代码灌完只剩 `setcpm(38)` 和默认代码拼在一起），
其余全部丢失 → console 报 `[eval] error: Unexpected token (1:10)`。
必须走 **CodeMirror dispatch 替换整个文档** 的路径。

### 可靠路径（5 步）
1. **本地转 base64**
```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes('path\to\song.js'))
```
2. **分块存到 window（防单次调用过长/手误）** — base64 太长（12KB 文件 ≈ 16.4KB base64），单次 browser_console 传全串易被截断或复制出错。切成 4 块（每块 ~4106 字符）依次执行：
```js
window.__b0='...';  // 每块结尾验证长度，如 window.__b0.length 应为 4106
window.__b1='...';
window.__b2='...';
window.__b3='...';
```
3. **UTF-8 安全解码（关键坑！）** — 直接 `atob(full)` 返回 **Latin-1 字节串**，中文注释全部乱码（codeLen 显示为字节数 12316 而非字符数 9664）。必须：
```js
var bytes = Uint8Array.from(atob(full), function(c){ return c.charCodeAt(0); });
var code = new TextDecoder('utf-8').decode(bytes);
```
验证解码结果：`code.includes('setcpm(38)')` 且头部中文正常。
4. **注入 CodeMirror**
```js
var v = document.querySelector('.cm-content').cmView.view;
v.dispatch({changes: {from: 0, to: v.state.doc.length, insert: code}});
```
⚠️ **`.cm-content` 上的 `cmView` 是包装对象**（无 state/dispatch，只有 parent/dom/view 等属性），真正的 EditorView 在 `.cmView.view`。找不到时先 `Object.keys(cmView)` 探测。
5. **验证 + 播放**
```js
v.state.doc.toString()  // 读回编辑器内容，查长度（应为字符数）、头部中文正常、含 arrange(
```
- 点 play 按钮（快照里的 ref）
- browser_console 查 console：应出现 `[eval] code updated` + `[cyclist] start`
- 无新的 `[eval] error`
- `[webaudio] skip hap: still loading` 是 gm_* 采样懒加载正常警告

### 识别注入成功 vs 失败
| 信号 | 注入失败 | 注入成功 |
|---|---|---|
| console | `[eval] error: Unexpected token (1:10)` | `[eval] code updated` + `[cyclist] start` |
| 编辑器内容 | 只含默认代码+开头一小段 | 完整代码，中文正常 |

### 其他注意
- 编辑器快照 ref 每次导航会变（@e26 等），注入优先用 console+dispatch 不依赖 ref
- browser_type 对小段（一行）代码可用，长代码不可靠
- 本地临时文件（_b64_*.txt）用完清理

## 14. Framework Limitations（设预期，2026-08 更新）

【出处：前身册·04 册(Strudel 语法) §§Framework Limitations (set expectations early)】

> ⚠️ 2026-08 更新：下面两条"天花板"已被 gm_* SoundFont 采样 + arrange() 全曲作曲**证伪**（某作品方法论，见 册 05-arrange-orchestration.md，13 段线性叙事 + 真实管弦采样已验证）。仅当用户**只用默认合成器音色**时才适用。

- **Timbre ceiling（已过时条件）**：Built-in default sounds are synthesizer waveforms only. 但 `s("gm_piano")`/`s("gm_string_ensemble_1")` 等 gm_* 加载真实 GM SoundFont 采样，orchestral quality 可达。查名用 REPL sounds 标签或 grep gm.mjs，别凭记忆。
- **Structure（已过时条件）**：`arrange([8, patA], [8, patB], ...)` 支持真正的线性多段叙事（13 段 104 小节已验证）。约束：stack 内每个声部周期必须整除段落长度——**周期 > 段落长 = 后半被截断**（不是重叠），周期 < 段落长 = 循环重复。打击乐节奏型写成 4 槽分组 `<[x ~ ~ ~] ...>` 而非 16 槽平铺。
  - 【裁决→ 13 册 A7（已裁）】周期 12 > 段 8 → **后半被截断**（不是重叠加倍）；旧「事件重叠加倍」一说作废。
- **Right positioning**: Strudel = melody/rhythm sketchpad + live performance toy **+（加 gm_*/arrange 后）可做完整电影配乐级全曲**。交付前必须过无头验证器（Node 跑 @strudel/core + queryArc 逐事件检查）。
- **When user says "sounds like electronic music"**: 先问是不是还在用默认合成波形——换 gm_* 采样通常直接解决。

## 15. 已验证模板源码 — strudel__film-theme-leitmotif.js

【出处：04 册(Strudel 语法)\templates\strudel__film-theme-leitmotif.js（Verified working 6-layer film theme, D major, 76 cpm, leitmotif variation system）；全函数名 2026-08 对 Codeberg docs 验证】

```js
// ═══════════════════════════════════════════════════════════
// Film Theme Template — Leitmotif System (Verified Working)
// ═══════════════════════════════════════════════════════════
// Key: D major | Tempo: ~76 cpm | 8 bars
// Leitmotif: 上行四度 A4→D5 + 级进下行 F#5→E5→D5
// Usage: paste into strudel.cc REPL, Ctrl+Enter
// Each layer is prefixed with $: -- top-level expressions do not auto-stack
// (without it only the last expression sounds; 04 册 rule 4 / 13 册 A1).
// All function names verified against Codeberg docs (2026-08)
// ═══════════════════════════════════════════════════════════

setcpm(76)

// ─── Melody (triangle ≈ music box / celesta) ─────────────
// Direct note names — no scale parsing, zero ambiguity
$: note("a4 d5 f#5 e5 d5 ~ b4 ~ g4 a4 b4 d5 f#5 e5 f#4 d4")
  .s("triangle")
  .legato(1.6)
  .lpf(2800)
  .room(0.55)
  .gain(0.6)
  .slow(8)

// ─── String pad (supersaw, darkened, background) ─────────
// D → Bm → G → A (I-vi-IV-V), one chord per 2 bars
$: note("[d4 f#4 a4] [b3 d4 f#4] [g3 b3 d4] [a3 c#4 e4]")
  .s("supersaw")
  .lpf(650)
  .gain(0.16)
  .room(0.85)
  .roomsize(8)
  .slow(2)

// ─── Bass (sawtooth low-passed, foundation) ───────────────
$: note("<d2 b1 g2 a2>")
  .s("sawtooth")
  .lpf(220)
  .gain(0.3)
  .slow(2)

// ─── Arpeggio (sine + dotted delay, light dapples) ───────
$: note("<d4 f#4 a4 d5 a4 f#4>")
  .s("sine")
  .gain(0.12)
  .room(0.7)
  .delay(0.35)
  .delaytime(0.375)
  .slow(2)

// ─── Pulse (minimal, just breathing) ─────────────────────
// stack() used here intentionally: two drum layers share .slow(2)
$: stack(
  s("~ sd ~ ~")
    .bank("RolandTR909")
    .gain(0.1)
    .room(0.6),
  s("hh*4")
    .bank("RolandTR909")
    .gain(0.03)
    .hpf(9000)          // .hpf() canonical; .hp() is a registered alias in current core (see skill 13册 A2)
)
  .slow(2)

// ─── Sparkle (sparse high notes, memory fragments) ───────
$: note("~ ~ ~ d6 ~ ~ ~ e6")
  .s("sine")
  .gain(0.08)
  .room(0.9)
  .roomsize(10)
  .slow(4)

// ═══════════════════════════════════════════════════════════
// Variation quick-reference (change one line to audition)
// ═══════════════════════════════════════════════════════════
//
// [Sad / flashback] melody line →
//   .s("sine").legato(2).room(0.8).transpose(-3)
//   pad line → .lpf(400).gain(0.12)
//
// [Tense / conflict]
//   setcpm(96)
//   melody → .s("square").lpf(1500)
//   pulse gain → 0.25
//
// [Music box / childhood]
//   melody → .transpose(12).legato(0.8).room(0.4)
//   comment out pad / bass / pulse, keep melody + arp + sparkle
//
// [Finale / full ensemble]
//   setcpm(84)
//   melody append: .layer(x => x.transpose(7))
//   pad gain → 0.25
//
// ═══════════════════════════════════════════════════════════
```

> 注：模板内 `.hpf(9000) // NOT .hp() — that doesn't exist!` 与 §6/§7.0 关于 `.hp()` 是否为别名同样存在版本口径分歧（已在 §7.0、§17 标冲突）。

变奏速查（改一行试听）：
```js
// [Sad / flashback] melody line →
//   .s("sine").legato(2).room(0.8).transpose(-3)
//   pad line → .lpf(400).gain(0.12)
//
// [Tense / conflict]
//   setcpm(96)
//   melody → .s("square").lpf(1500)
//   pulse gain → 0.25
//
// [Music box / childhood]
//   melody → .transpose(12).legato(0.8).room(0.4)
//   comment out pad / bass / pulse, keep melody + arp + sparkle
//
// [Finale / full ensemble]
//   setcpm(84)
//   melody append: .layer(x => x.transpose(7))
//   pad gain → 0.25
```

## 16. 用户报障排查路径

【出处：前身册·04 册(Strudel 语法) §§用户报"声部没发声"排查路径 / §"声音被掐断" / §"破音/糊/挤/发硬"】

### 16.1 用户报"声部没发声"（2026-08，taste 四首实测）
按序排查，别急着全改代码：
1. **音色名存在性**：本地 verify 环境没有采样映射包，核对音色 → 下载 npm `@strudel/soundfonts`（`npm view @strudel/soundfonts dist.tarball` → curl → tar 解包 → 读 `package/gm.mjs`）
2. **note 合法性**：`x` 等非音名最易漏——事件照常存在、验证器只查事件存在会放行，实际静音。验证器加 note 合法性检查
3. **gm_* 懒加载**：strudel.cc 第一遍是加载采样，第二遍才完整——先让用户听第二遍再判断
4. **低频听不见**：用户耳机低频弱，g1≈49Hz / a1≈55Hz 的低音基本听不见——不是 bug，是回放设备
5. **设计性低 gain**：垫底声部 gain 0.08–0.14 几乎无声——是设计，问用户具体哪个声部再判断（仅浏览器试听语境；渲染曲 gain <0.16 听不见，见 13 册 D9）

①②是代码 bug 必须修；③④⑤是环境/设计，先解释清楚再问"具体哪个声部"。

### 16.2 用户报"声音被掐断/演奏方式异常"（2026-08，产品循环 BGM 实测）
用户一句"弦乐演奏一半突然掐掉，是引擎限制吗"——**不要猜懒加载/混响，直接读引擎源码定位责任控制值**：
1. `npm pack superdough` 拿播放引擎源码（sampler.mjs / superdough.mjs / helpers.mjs），grep 嫌疑控制值（clip/legato/release）的真实实现
2. 无头探针实测事件值（queryArc 看 value.clip/value.release 实际落值）
3. 定位后修**所有**含同一模式的文件（同类坑会遍布多首曲子）
4. 若走 MIDI 渲染管线：管线也要支持该控制值（导出字段 + MIDI 时值换算），否则 WAV 与 strudel.cc 试听不一致
5. 验证器加断言锁住修复

引擎源码要点（详见 §9）：clip = 事件末尾硬切采样；release(n) 单位秒，时值满后淡出 n 秒（superdough.mjs：`endWithRelease = end + release`）。

### 16.3 用户报"破音 / 糊 / 挤 / 发硬"（2026-08 desk-ember v6.1 实测）
用户说"耳机听破/顶/糊/挤/发硬，但商业音乐同耳机没事"——**先测 Master 是否真削波，再查 Mix，别一上来降 6dB 或加 limiter**：
1. **测 Master**：Peak/True Peak/LUFS 正常（如 -1.5 dBFS / -15 LUFS）→ 不是导出削波。降 Master 只能当测试，不是解。
2. **第一嫌疑：Room 过重 + 同音色多层叠加**。纯钢琴多声部（旋律/八度/低音/内声）若每层都 `.room(0.9)`，且同 orbit 共享一条 Room 总线，混响尾巴叠成一团糊。修法：多层同音色时 Room 降到 0.4~0.5。
3. **第二嫌疑：次声波超低频**。钢琴低音写 g0/a0/f0（20~27Hz）纯属耳机轰隆、无音高；真实钢琴左手最低 A0=27.5Hz，混音里也极少用到。修法：g0/a0/f0 上移八度 → g1/a1/f1。验证器加断言「无次声波超低频(<c1 即 MIDI<24)」。
4. **第三嫌疑：legato 尾巴堆积**。`legato(n)` 被 core 翻译成 `clip=n`（硬切），legato 1.25~1.8 让快速音尾巴叠一起发糊。修法：快段 legato 收到 1.0~1.1，长音段才 1.4~1.6。
5. **层级重排，不是整体变小**：高潮段同时有主旋律+低八度复制+低音+内声，八度层是"加强"不是"抢位"。目标层级：主旋律 > 八度 > 低音 > 内声（如 0.58 / 0.2 / 0.34 / 0.11）。"更强"=更清楚更有冲击，不是更响更厚。
6. **clip 不是限制器**：Strudel 里 clip = 事件末尾硬切采样，不产生"失真/发硬"，只让音变短。别把 clip 当防爆手段；僵尸手抽搐类短音设计（clip 0.24~0.3）是灵魂，保留。

## 17. 【裁决→ 13 册】汇总（本节只登记，两边均已在上文就近抄出）

1. **顶层多表达式是否自动叠加**：SKILL.md 规则 4 / §6 表 = "只有最后一个响，必须各自 `$:`"；api-pitfalls-and-docs.md §7.3 = "REPL auto-stacks"。**已按 13 册 A1 裁：不自动叠加，旧笔记作废**。
2. **`.hp()` 是否存在**：api-pitfalls-and-docs.md §7.0/§7.1 = "不存在，会崩，kills stack"；SKILL.md §6 表 + midi-film-score = ".hp() 是 .hpf() 别名，2026-08 无头验证 core 里 hp===hpf，新版可用"。**已按 13 册 A2 裁：可用（版本差异误判）；规范仍写 `.hpf()`**。
3. **`.transpose(n)` 能否作用于 note pattern**：SKILL.md §2 Key API Surface 列为可用 + 模板 §15 使用 `.transpose(12)/(-3)/(7)`；midi-film-score §〇.5 = "❌ .transpose(12) 在 note pattern 上不是函数"。**已按 13 册 A3 裁：依赖 @strudel/tonal，条件成立**。
4. **`x!n` / `<x!2>` 语义**：SKILL.md 规则 13/21 = "❌ 音符上 `!n` = n 个短音重触发，非长音"；midi-film-score §踩坑 = "用 `<x!2>` 原地拉长"。**已按 13 册 A4 裁：`<x!n>` = 每 cycle 重触发 n 事件，不是长音**。
5. **`swingBy` / `scramble`**：SKILL.md §12 = "值得引入作曲的未用技法"；midi-film-score §〇.7 = "❌ 不推荐 / ❌ 返回 0 事件，存疑"。**已按 13 册 A5 裁：swingBy ❌（事件被复制）；旧清单作废**。
6. **`inside(n, rev)` / `inside(n, fn)`**：SKILL.md 规则 17 = "❌ inside(n, rev) 产生幽灵事件"；midi-film-score §〇.5 = "inside(n, fn) 可用"。**已按 13 册 A6 裁：inside(n,rev) ❌；inside(n,fn) 可用**。
7. **声部周期 > 段落长的后果**：SKILL.md §14 = "后半被截断（不是重叠）"；midi-film-score §〇.5 = 实例"周期 12 塞进 8-cycle 段 → 事件重叠加倍"。**以 13 册 A7 为准：后半截断，不是重叠加倍**（§〇.5 那句是待更正的一方）。
8. **`.late(n)` 用法**：SKILL.md 规则 11 = "❌ 卡农/错位声部不用 `.late(n)`（回绕致重复）"；midi-film-score §踩坑 = "回声的正确写法是显式 stack 多行 + 链尾 `.late`"（语境：回声 vs 卡农）。
9. **mini-notation 推荐 `x*4`（§3 表）与 `note` 合法性正则含 `#bs`（规则 24）/仅 `#b`（§6 表）** 两处正则宽度不一致：`^([a-gA-G][#b]?-?\d+|\d+)$`（§6）vs `^([a-gA-G][#bs]?-?\d+|\d+)$`（规则 24）。
