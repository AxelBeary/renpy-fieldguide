# 03b — 乐理深度重做方法论（六维作曲）

> 血统：整合自本技能前身（Hermes music profile 同主题技能，2026-08~09 实测积累）；

---

## B0 · 核心原则：重作曲 ≠ 加特效（六维）

> 出处：`SKILL.md`（03b 册(乐理重做)）· frontmatter + §核心原则

来源头（frontmatter description，原样）："乐理深度重做方法论：用户要求音乐'做得更好/深挖乐理'时，从和声/曲式/织体/音区/配器/乐句六维重作曲，而非叠加特效。含功能性和声骨架、规整乐句、pc-set 无头验证法。v7 实战全绿验证。"
tags：`[music, film-score, harmony, composition, music-theory, strudel]`
triggers：用户要求把曲子"做得更好"、"深挖乐理"、"深度重做"；用户批评音乐"太平"、"没有张力"、"像特效堆叠"；需要为视觉小说/游戏写主题曲或场景配乐的作曲设计。

引言（原样）：
> 来源：某在制项目主题曲 v7 实战（36/36 无头验证全绿）。
> 与 册 05（arrange 编排） 互补：那个管工具链（Strudel API/验证环境/采样），本 skill 管作曲技法。写全曲前先读本节。

**核心原则**：用户说"做得更好"时，**不是**加 jux 立体声/回声/垫层（那是特效层，治标），而是从六个维度重作曲：**和声、曲式、织体、音区、配器、乐句**。先诊断旧版弱在哪，再逐维重建。

---

## B1 · 功能性和声骨架（替代平铺三和弦）

> 出处：`SKILL.md` §1

平铺自然音三和弦（I–iii–vi–IV 循环）= 没有张力。改用功能进行：

- **主题** = 前句半终止 + 后句完全终止：`I–V⁶–vi–V | IV–I–V⁷–I`
  - 前句收 V，旋律停在属音（悬而未决的提问）；后句 V⁷→I，旋律解决到主音（回答）
  - 终止处低音与旋律**反向**（旋律下行解决时低音上行回主音）
- **发展部** = 下行五度模进（离调）：`A7–D–G–C#°–F#m–Bm–Em–A`，半终止收束；动机碎片随模进移调
- **最暗段落**用借用和弦：同主音小调 iv（D 大调里用 Gm = `[g, bb, d]`），全曲最暗色彩
- **转调必须枢纽属准备**，禁止直接整体 +2 硬切：旧调 V（=新调 IV）→ 新调 V⁷ 持续 → 点火进新调。例 D→E：`A(枢纽)→B7(新属七)持续→E`
- **圣咏/加冕段** = 主持续音 pedal + IV 变格交替（E pedal 上 E–A–E–A），不是一路三和弦

【裁决→ 13 册】B1"转调必须枢纽属准备，禁止直接整体 +2 硬切"与 E3-composition A2"和声常见错误·转调陷阱：整体升小三度'制造大时刻'只在原段建立了强调性时才有效"对"整段移调是否可用"口径不一（此处一律禁止、彼处有条件允许；+2 大二度 vs 小三度）——两边已各抄一份，合并时请裁决统一为"默认走枢纽属准备，直接整体移调仅在原段已建立强调性时可作例外"之类，勿静默择一。
【裁决→ 13 册】B1"最暗段落用同主音小调 iv（D 大调里用 Gm）"与 E3-composition A2"借用和弦·大调里的 iv（C 大调的 Fm）"是同一手法（调式互换 iv）跨两技能重复表述，示例调不同（D→Gm vs C→Fm），相互印证；合并保留一份通则 + 两个示例。

## B2 · 规整乐句（会呼吸）

> 出处：`SKILL.md` §2

主题写成问句+答句：前 4 小节上行提问（峰音后级进下行收属音），后 4 小节回答（再现动机、解决主音）。留气口（休止槽位），别把音塞满。

【裁决→ 13 册】重复登记:B2"前句收属音（半终止提问）/后句解决主音（完全终止回答）"与 E3-composition A2 终止式"半终止（→V 停）…我们的'问句收属音'就是它"、A1 问答"问句停开放音（张力），答句关上它（解决）"三处同义重复，跨两技能。合并保留一份。

## B3 · 织体按段落换（对比即叙事）

> 出处：`SKILL.md` §3

序奏=分解和弦+属持续音 | 呈示=主调全奏+对位 | 变奏=**卡农** | 发展=模进+震音 | 崩落=单声悲鸣 | 终章=主持续音全奏。发展部撤掉全奏段的主力音色（如撤竖琴让弦乐主导）制造音色对比。

## B4 · 配器惯例

> 出处：`SKILL.md` §4

- 定音鼓古典惯例：**只调主属二音**（D 段只打 d/a，转 E 段改 e/b），不给其他和弦根音
- 持续音用圆号贯穿整段（如 `note("<e2!8>")`）

【裁决→ 13 册】B4 `note("<e2!8>")` 用 `!` 保持音记长音，与 E3-composition A1 长音记法表"❌ `!` 保持音 = 重复触发不是长音"、SOUL 核心纪律 2026-08-24 探针更正"`<[ch]!N>` 每 cycle 重触发"直接矛盾：本处把 `!8` 当"贯穿整段的持续圆号"正例使用，另两处判 `!` 为重复触发（❌/需更正）。两边都抄，请裁决 `!N` 到底是持续长音还是每周期重触发（涉 Strudel 版本差异可能）。

## B5 · 和声的无头验证（pitch-class set 法）

> 出处：`SKILL.md` §5

```js
const pcsOf = (ev) => [...new Set(ev.map(e => toMidi(e.value.note) % 12))].sort((a,b)=>a-b);
// chordAt(segStart, sound, slot) = 该段该音色在 segStart+slot 时刻的事件
```

常用 pc-set（C=0）：`D大三=[2,6,9]` `A大三=[1,4,9]` `Bm=[2,6,11]` `G大三=[2,7,11]` `A7=[1,4,7,9]` `Gm=[2,7,10]` `B7=[3,6,9,11]` `B大三=[3,6,11]` `E大三=[4,8,11]`

验证清单：前句末音=属音、全曲末音=主音、低音线音序、每个和弦槽位 pc-set、卡农偏移、pedal 音持续次数、借用和弦 pc-set、枢纽转调三级和弦。

⚠️ **教训：和声检查失败先怀疑期望值算错**。v7 首跑 12 个和声项全红，dump 后发现音乐全对、期望 pc-set 全是手算错的（把 A 大三写成 `[4,9,11]`）。先 dump 实际事件再改期望，别急着改曲子。

【裁决→ 13 册】重复登记:B5 pc-set 用法与 E3-composition A6"呼应（应答声部）…验证器断言音名要先 toMidi 统一"同源（都用 `toMidi` 归一）；B5"和声检查失败先怀疑期望值算错"与 SOUL 核心纪律"验证器的期望值也不许猜…凭猜的期望值全是噪音"同义，跨文件相互印证，合并保留一份。

## B6 · 卡农的正确写法（Strudel 载体）

> 出处：`SKILL.md` §6

- ❌ `mel.late(1)` 不是"晚 1 小节进入"——late 是**相位偏移**，周期回绕，听感错乱（实测）
- ✅ 显式写晚进入声部：主题前 2 槽位写休止（`"~ ~ a4 d5 ..."`），作为独立声部 stack

【裁决→ 13 册】B6"❌ `mel.late(1)`…late 是相位偏移，周期回绕，听感错乱（实测）"分级为 ❌；E3-composition A6"微时值偏移 `.late(n)`/`.early(n)` = ✅⚠️ 短偏移可用；⚠️ 卡农禁用（周期回绕）"分级为 ✅⚠️。二者实质一致（卡农里禁用 late、短偏移才可用），但同一 API 的字面分级符号不同（❌ vs ✅⚠️）——两边都抄，合并统一为"一般短偏移 ✅⚠️ / 卡农晚进入 ❌（改用休止槽位显式写声部）"。

## B7 · 诚实边界

> 出处：`SKILL.md` §7

gm_* 是 SoundFont 采样：揉弦/呼吸/力度微变化是死的，再好的乐理也补不回真人表现力。若需正式配乐，方向是把和声/结构导出 MIDI 给真音源（Kontakt 管弦库）/DAW，而不是在采样玩具里继续堆。向用户明说这个上限。

【裁决→ 13 册】重复登记:B7"SoundFont 采样表现力上限，导 MIDI 给真音源"与 SOUL 资产现状"质感天花板：gm_* 是 SoundFont，追求发行级 → 导 MIDI 换 BBCSO Discover（免费），曲子不用改"同义（真音源举例不同：Kontakt 管弦库 vs BBCSO Discover），合并保留一份。

## B8 · 情绪/悬疑织体技法 + 程序化配乐工程（摘要节）

> 出处：`SKILL.md` §8（本节是 B9 完整配方的摘要索引，两处内容重复，均原样带出）

分析成熟程序化配乐代码库（`levy-street/world-of-claudecraft` `music.ts`，19 首通写主题 + WebAudio 音色 + 响度管线）提取的可复用手法：

- **走调二度簇**：小二度 dyad（如 `[f#5 g5]`）极低力度当背景垫 = 最便宜的悬疑/不安，比堆低音高级
- **断句旋律**：让熟悉的旋律写到一半停住 = 悬疑感来自句法失效，与 desk-ember「僵尸手」同源
- **迟到的重音**：微时值偏移几十分之一拍 = 叙事性呼吸（比 humanize 精准）
- **主题 = 调式 + 音区 + 一句话画面**：写场景变体先定调式再定音色，lydian/phrygian/phrygian-dominant/mixolydian/aeolian 各占一位，别默认大/小调二选一
- **场景→主题映射表 + 兜底**：显式映射 + 防漏配检查（视觉小说场景→变体适用）
- **门控 RMS 响度统一**：多 BGM 响度用 400ms 窗/-15dB 门测量对齐，可移植到 render_track.py

完整配方（含合成音色去廉价感 detune/非谐波泛音/延迟颤音、门控 RMS 实现细节、19 首调式表）见 `references/procedural-score-mood-techniques.md`。⚠️ 合成音色配方仅 WebAudio 零依赖预览路径用，gm_* 采样路线用不上。

【裁决→ 13 册】重复登记:B8 六条与 B9 §1/§2/§3/§4/§5/§7 完全同源（B8 自称是 B9 摘要）。合并时二者内容重叠，保留 B9 全量、B8 降为索引，勿把同一手法落两份。

---

## B9 · 程序化配乐的情绪/悬疑织体技法（world-of-claudecraft 源码分析，全量 9 节）

> 出处：`references/procedural-score-mood-techniques.md`

来源：分析 `levy-street/world-of-claudecraft` 的 `src/game/music.ts`（174KB，19 首通写主题 + 24 个 WebAudio 音色 + 渲染/响度管线）。它证明了「写音符数据 → 离线渲染成品 → 测量响度统一」这条路可工业化——与我的 Strudel→MIDI→FluidSynth 管线同构，以下是值得偷的具体手法。

### 1. 走调二度簇（wrongness dyad）—— 最便宜的悬疑/不安
小二度音程叠在一起当背景垫，极低力度。听感是"哪里不对劲"但说不出，比堆低音/怪音高级。

```js
// haunt 主题（F# phrygian dread），bar 4-8：
pushVoicing(ev, b0, [66, 67], 4.05, 0.05, 'strings');   // 66=F#, 67=G 小二度
// 后半段升八度再来一次 [73, 74]（"the wrongness shimmer"）
```

Strudel 载体：`note("<[f#5 g5] [f#5 g5]>").s("gm_strings").gain(0.05)` 之类做持续垫。用在心事/悬疑/压抑候选，不靠怪和弦。

### 2. 断句旋律（hymn that keeps breaking off）—— 让熟悉句法失效
悬疑感不是靠怪音，是靠**让熟悉的旋律写到一半停住**。haunt 的"Mournstone 赞歌"反复断句。与 desk-ember「僵尸手」同源——用织体的**不完整**传递情绪，而非用和弦的怪。

### 3. 迟到的重音（arrives slightly late）—— 慢 aura 的微时值
rift_frost 注释原话："everything arrives slightly late, like the slow aura"。鼓点/重音故意偏移几十分之一拍。比 `humanize` 更精准：humanize 为了"像真人弹"，这个为了"像这个角色/场景的呼吸"。是**叙事性**微时值。

### 4. 主题 = 调式 + 音区 + 一句话画面（设计纪律）
每首主题声明为（调式、音区、一句话画面），例如：

| 主题 | 一句话画面 | 调式 |
|---|---|---|
| dusk | 精灵树下的赞歌 | F lydian |
| ember | 蛇笛 + 火山口号角 | E phrygian dominant |
| haunt | 半音爬行 + 断句赞歌 | F# phrygian |
| garden | 走调的宫廷小步舞 | A major（中段 F# minor） |
| night | 星座钟 + 大调月泉抬升 | B aeolian |
| jungle | 三手打击乐 + 鸟鸣装饰 | G mixolydian |

**调式多样性是场景区分度的大杀器**：lydian / phrygian / phrygian-dominant / mixolydian / aeolian 各占一位，比"都写成大调/小调"更能让场景各自立住。写场景变体时先定调式再定音色，别默认大调/小调二选一。

#### 4.5 分层力度（每层显式力度，音色各司其职）
claudecraft 每层音色都带显式力度，让垫层几乎听不见、旋律浮出来：pad 0.09（只给厚度）< bass 0.28 < 旋律 flute 0.34，打击 0.07~0.17 点缀。对应我们 gm_* 的 `.gain()` 分层。**写变体先定"谁是主角（gain 最高）、谁是底色（压到 0.1 上下几乎听不见）"**——所有声部一样响 = 浑浊、分不出主次。这比"整体调音量"更根本：它是配器层面的"谁在说话"。

（仅浏览器试听语境；渲染曲 gain <0.16 听不见，见 13 册 D9）

### 5. 场景→主题映射表 + 兜底逻辑（防漏配）
```ts
const BIOME_MUSIC: Record<BiomeId, MusicZone> = {
  vale: 'vale', marsh: 'marsh', /* ... */ beach: 'jungle', desert: 'ember',
};
// 没专门配乐的场景，就近借最像的那首
```
TypeScript 编译器强制"每新增 biome 必须有对应主题，否则类型报错" + 兜底就近借用。**视觉小说同样适用**：把「场景→变体」映射显式写出来并验证，防止新增场景漏配。我的 `qingya-village-v8`（日常主 BGM）+ 主题曲只在片头/高潮/终章，已是这个思路，差的是把映射表显式化 + 防漏配检查。

### 6. 合成音色去廉价感配方（⚠️ 仅 WebAudio 路径，采样路线用不上）
它让纯合成音色不像廉价玩具，全部有规律：
- **失谐叠奏**：弦乐 `[-6,+5]` 两个 detune 锯齿波，铜管 `[-8,0,+7]` 三个——模拟真实乐团齐奏厚度
- **拉伸非谐波泛音列**：钢琴用 `[1, 1.0005, 2.003, 3.006, 4.012...]` 而非整数倍——真实钢琴弦的轻微不和谐，单音有"丝光"而非正弦波
- **延迟颤音**：颤音 LFO 延迟 0.3s 才渐入——像真人音发出后才揉弦
- **琴槌噪音**：钢琴音头叠两段噪声（低音毛毡闷响 + 高音亮度瞬态）
- **低音补体**：铜管/双簧管下垫低八度三角波——窄共振峰削掉身体后补回

**诚实边界**：我走 gm_* SoundFont 采样路线，采样已解决廉价感，这些配方**用不上**。只留作"零依赖 WebAudio 预览页"的参考。用户明确排斥电子乐听感，别拿合成波形当交付。

### 7. 门控 RMS 响度统一（可移植到 render_track.py）
它每首主题一个 `THEME_TRIM` 响度系数，**全是测量出来的，不是猜的**：
1. 所有主题用 trim=1 渲染成 WAV
2. `music_gated_rms.mjs` 算门控 RMS：400ms 窗口、-15dB 门限（掐掉静音段/弱段，防止 dropout bar 拉低均值）
3. 每首 trim = 参考曲 RMS / 实测 RMS

渲染后还跑 ffmpeg `loudnorm=I=-16:TP=-1.5:LRA=11`——与我的母带参数完全一致。

**教训**：我现在的 health check 是"每首单独查削波/能量弧"，但**多首 BGM 之间响度是否统一**没有数值化对照。可给 `render_track.py` 加一步：输出每个变体的门控 RMS + trim 系数，让整部视觉小说 BGM 响度对齐。门控 RMS 核心（400ms 窗 / -15dB 门 / 掐弱窗）约 20 行，直接可写 Python 版。

**✅ 已落地（2026-08-13）**：``<资产根>`\pipeline\gated_rms.py`（stdlib-only，与 check_wav.py 同风格，`python pipeline/gated_rms.py` 扫 output/*.wav，参考=qingya-village-v8）。实测 19 首成品响度 **±1.4 dB** 对齐、无 >3dB 离群——证明 loudnorm -16 LUFS 管线已把多 BGM 拉齐，此前只是缺横向对照。场景→BGM 映射表也落了地：``<资产根>`\scene-bgm-map.md`（兜底规则+缺口清单+候选重叠）。

### 8. 管线范式确认
它最初运行时实时合成（省下载），后来太费 CPU 改成离线渲染 MP3 再流播 + 2.2s 交叉淡化。印证了我的方向：**先渲染成品再放**正确，实时合成只适合草稿。

### 9. 偷谱子工作流（✅ 2026-08-13 实战跑通）
想"看见"开源游戏仓库里的程序化配乐音符（它们没有 .mid，谱子=TS 代码里的 NoteEvent），整套流程：
1. **只读代码不拉音频**：谱面数据在 `src/game/music.ts` 的 NoteEvent 里，读源码即可分析；仓库里的成品 mp3 属他人音频资产（逐件授权常未登记，**不教下载归档**，13 册 C3）。分析时注意"stand-in 替身"：`music_tracks.ts` 会写 `dusk: '/audio/music/marsh.mp3'` 这种借别的区的，真正独立主题少于表面对象数。
2. **dump 音符数据**：写 `dump_themes.ts` 调 `buildMusicThemes(false)`（false 跳过编辑器覆盖，拿纯 compose 数据），`npx esbuild --bundle --platform=node --format=esm` 打包后 `node` 跑，输出 `{bpm,bars,events:[{beat,midi,dur,vel,inst}]}` JSON。
关键：`buildMusicThemes`/compose 函数是纯函数，依赖的 audio_unlock/music_mix_policy 等全是轻量纯模块，esbuild bundle 干净；不用装全仓依赖。
3. **转 MIDI**：mido 把 NoteEvent → 每 inst 一轨（inst→GM program 近似映射），打击乐（frameDrum/warDrum/woodBlock/shaker/cymSwell 无音高）合到 channel 9 固定 GM note。验证：抽查某轨首音 vs 源码 compose 函数的首音。
4. **钢琴卷帘可视化**：生成 self-contained HTML（themes.json 内嵌 + canvas 画，横=拍/纵=音高/色=乐器/亮度=力度），用户双击浏览器即看，零门槛。**坑：大段 JS 嵌 f-string 的 `{{}}` 转义极脆，改用 `.replace('__PLACEHOLDER__')` 占位符**。

产物归档 ``<资产根>`\reference\claudecraft\`：midi(31)、viewer.html、themes.json(11772 音符)、music.ts。克隆的仓库（1.7GB）dump 完即删（删前向用户确认），只留分析产物。

【裁决→ 13 册】重复登记:B9 §1"走调二度簇（小二度 dyad）"与 E3-composition A1"蓝调音（大和弦上的 ♭3/♭5/♭7）"均涉及不协和音程注入情绪，但机制不同（小二度背景垫 vs 大和弦上的蓝调音），非同一断言，并列保留勿混。B9 §1 "MIDI 数字 66/67" 与 A6"失谐双声 ⚠️ MIDI 渲染会取整成同音——只在网页试听路径用"口径相关：B9 是渲染前用整数 MIDI 音高（无冲突），A6 是 .07 微分音才会被取整。
B9 §6/§B8"合成音色仅 WebAudio 预览，gm_* 采样路线用不上；用户明确排斥电子乐听感"与 E3-composition A0 防干扰、SOUL Defaults"管弦/电影感直接用 gm_* 采样不用合成波形"三处一致（相互印证），合并保留一份。

---

## B10 · 给用户讲乐理 + claudecraft 试听素材获取（2026-08-13）

> 出处：`references/music-teaching-and-listening.md`

### 一、给用户讲乐理（用户在主动学习，别甩术语）
用户（用户本人）是视觉小说作者、不会传统编程，2026-08 起主动学乐理，明说"听不懂你说的术语"。他听不懂是我们的责任不是他的。沟通法：
- **先人话后术语**：每个术语先给"听起来像什么"的类比，再给术语名。**天气类比最贴他**（大调=晴天、小调=阴天、lydian=梦幻天气、mixolydian=乡村傍晚、phrygian=暗异域）；果园/做饭类比也有效（他有果园背景）。
- **用他自己的作品当教材**：讲调式就放 village-v8（D大调·晴）vs yedeng（a小调·阴）——比任何教科书有效；用 audio_analyzer 的 harmonic_analysis 实测调性当"参考答案"（返回 Estimated Key + 置信度，可直接引）。
- **术语速查卡已存 ``<资产根>`\music-basics.md`**：三张皮（旋律=横/和声=竖/节奏力度=何时响+多响）+ 12 术语人话表 + 3 个听音练习 + 自学入口（musictheory.net / teoria.com，均免费）。讲新术语时顺手补进这个文件。
- **用户能做的听音练习**：①分辨大小调（先放晴曲再放阴曲感受亮暗）②数织体层数 ③不看屏猜情绪最高点再对照能量弧。

### 二、试听素材合规注记（原下载教学段已删，13 册 C3）
该仓 remastered mp3 虽在仓内，但媒体资产逐件授权未登记——"未登记≠免费"，本技能不教下载；学作曲请走上节代码路径（dump 音符→转 MIDI→卷帘可视化，那才是可读写的"谱"）。
分析发现保留：dusk/ember/haunt 与 8 个 rift_* 无独立 remaster（游戏内借 marsh/peaks/dungeon 当替身）；audio_analyzer 实测调性：town_eastbrook D 大调、town_fenbridge G、town_highwatch A、vale a 小、marsh e 小、peaks D 大；dungeon/combat 置信度 0.38–0.61 = **故意无调**（半音簇/全音阶制造悬疑，机器测不准本身即是特征）。

【裁决→ 13 册】重复登记:B10 天气类比"大调=晴天、小调=阴天、lydian=梦幻天气、mixolydian=乡村傍晚、phrygian=暗异域"与 E3-composition A2 调式表性格列（Lydian 亮+漂浮/科幻感、Mixolydian 民谣/摇滚、Phrygian 暗+异域）语义一致但用词分叉（"梦幻天气/乡村傍晚"人话 vs "亮+漂浮/接地气"术语），属同一调式色彩的两种表述。合并时：面向用户的沟通类比（B10）与作曲技法的调式表（A2）建议分层保留（一为人话讲解、一为技术定义），标注"同一调式、两套读者"，勿择一。
B10"village-v8（D大调·晴）vs yedeng（a小调·阴）"与 E3-composition 无冲突，与 SOUL 资产现状 `qingya-village-v8`=乡村日常版主 BGM 一致。

---

## 附：跨文件（本提取 ↔ E3-composition / SOUL）冲突与重复登记

| 断言 | 位置 A | 位置 B | 类型 |
|---|---|---|---|
| 转调：整体移调是否可用 | film §1 禁止硬切（B1） | craft A2 小三度有条件有效 | 口径矛盾，见【裁决→ 13 册】 |
| `.late()` 卡农分级 | film §6 ❌（B6） | craft A6 ✅⚠️ | 字面分级不一，实质相容 |
| `!N` 保持音 | film §4 当正例（B4） | craft A1 ❌ 重复触发 / SOUL 探针更正 | 直接矛盾 |
| 半终止问句/完全终止答句 | film §2（B2） | craft A1/A2 问答+终止式 | 同义重复 |
| 同主音小调 iv 借和弦 | film §1 Gm（B1） | craft A2 Fm | 同法异例，相互印证 |
| pc-set/期望值不猜 | film §5（B5） | SOUL 核心纪律 | 相互印证 |
| SoundFont 上限→导 MIDI 真音源 | film §7 Kontakt（B7） | SOUL 资产现状 BBCSO | 同义异例，重复 |
| 分层力度/五区"垫层几乎听不见" | craft A4 | film procedural §4.5（B9） | 同原则异述，重复 |
| 合成音色仅 WebAudio/排斥电子乐 | film §6+§8（B8/B9） | craft A0 防干扰 + SOUL Defaults | 一致，相互印证 |
| 走调二度簇 vs 蓝调音 | film §1（B9） | craft A1 蓝调音 | 不同机制，并列保留 |
| 调式色彩（天气类比 vs 术语表） | film B10 | craft A2 | 同调式两套读者，分层保留 |
