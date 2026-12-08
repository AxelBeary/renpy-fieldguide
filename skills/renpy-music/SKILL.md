---
name: renpy-music
description: "为 Ren'Py／视觉小说创作、返工并验证原创音乐；用于主题曲、场景 BGM、无缝循环、动机变奏、哼唱转录、MIDI 渲染和音频体检。可制作并交付音乐资产，覆盖已有产物前须备份，清理归档须用户拍板；现成音频归位走 renpy-assets，剧情中播放演出走 renpy-script。"
---

# renpy-music — 游戏音乐全管线（打样→作曲→渲染→验证→接入）

工程脚本与资源引用的只读体检走 `renpy-deep-scan`；本技能保留音乐资产健康检查。

> 血统：吸纳自 Hermes `music` profile 的 10 门实测技能（2026-08~09 血泪积累），经 2026-09-21 批
> "无头探针 + 网络核证 + 实操复跑 + 本地 SDK 一手复核 + 多代理辩论"修订。**各册正文与本技能任何
> 文件冲突时，一律以 13 册裁决台账为准。**

## 何时使用

给叙事游戏做**从 0 到进档**的原创音乐：主题曲及场景变奏、章节/场景 BGM、主菜单/等待页无缝循环、
开场与完成 sting、把用户哼唱/MIDI 转录编曲、返工"不好听"的旧曲。

## 全局铁律（任何阶段生效，违背=返工）

1. **不交付未验证的码与音频。** 交付前必过无头验证器（`references/07-verification.md`）+ 成品 WAV
   健康检查（`scripts/strudel__wav_health.py`：时长/峰值/响度/静音/削波）。验证要到**能出声**层面：
   非法音名（如 `note("x")`）事件存在但采样静音，只查"事件存在"=漏检。
2. **API 不凭记忆。** Strudel 拿不准 → 抓 codeberg 文档或跑最小探针（`references/04-strudel-syntax-pitfalls.md`
   §8）；Ren'Py 音频接口只认 `references/09-RenPy-integration.md`（8.5.3 一手核证；
   `config.music_channels`/`preferences.music_volume`/`initial_volume_*` 等旧口径作废——**仅约束新代码**，
   存量工程能出声不主动重写）。
3. **验证器期望值也不许猜。** 先实测真实行为再写断言；猜的断言给假信心，比没有更糟。
4. **诚实分级：** ✅实测 / ⚠️存疑 / ❌不可用 / 🔧作者经验；能力边界按"强项/需重探针/弱"如实报。
5. **用户说"不好听"是最高优先级信号，不辩解。** 分诊：结构性→立刻修；音色性→换 gm_* 采样或 MIDI
   管线；审美性→问清感受再动。力度审计先行（05/07 册），别急着重写谱。
6. **用户耳朵验证过的旋律 DNA（气口、长音呼吸、转调爬升）重构时原样保留**，只在外围升级和声/配器。
   例外：用户明说"自由发挥"时 DNA 纪律让位。
7. **冲突断言 = 探针裁决**，裁决进 13 册台账并修正所有冲突方；并行会话改共享文件前先重读最新版。
8. **成品交付物必过健康检查**：峰值不削波、时长以实测为准（不信脚本自报公式，13 册 B7）；
   删"疑似重复"前先比 SHA256（大小相同≠内容相同）。
9. **对音色天花板诚实：** 内置波形永远"电子味"；接近管弦靠 gm_* SoundFont + MIDI 渲染管线。
10. **写入护栏四句式**（所有产出/渲染/清理动作）：写前判存在换名备份、删前比哈希且归档须用户拍板、
    改共享文件前重读、批量先 dry-run。**永不对游戏工程目录裸跑 ffmpeg -y / 解包 / 删除。**

## 资产根与环境（开工先核对）

- **音乐资产根（本机 ``<资产根>`\`）**：`scores/` 谱 · `midi/` · `output/` 成品 · `pipeline/` 渲染链 ·
  `verify/` 无头验证（node_modules）· `tools/`（fluidsynth.exe + GM.sf2 ≈206 MiB/MIT）。
  各册与部分脚本默认参数指向此根——**换机器不是"只改一处"**：按 `references/12-script-inventory.md`
  逐件核对路径；**无资产根环境=先向用户要**（音源/引擎路径/既有曲库口径），要不到就只做打样层，
  渲染/审计段停机，不得静默降级跳验证。
- 本机已核：Python 3.13（audioop 已移除）+ mido 1.3.3 · Node 24 · ffmpeg（开工 `ffmpeg -version` 一查）。
- 曲目代号（hum-2、qingtian、title2、desk-ember、绯樱…）= 资产根 `scores/` 案例库曲名，可回查复算。

## 工作流路由（任务 → 取册）

| 阶段 | 干什么 | 读 |
|---|---|---|
| 0 定调 | 采样读剧本定**情感寄存器**，声明基调让用户可早否 | `references/01-brief-and-emotion.md` |
| 1 作曲 | 旋律/和声/织体/接缝/律动工艺 | `references/02-composition-craft.md` |
| 2 主题 | Leitmotif DNA、单轴变奏、双性格变奏 | `references/03-leitmotif-and-rework.md` |
| 2b 重做 | "做得更好"六维乐理重做 | `references/03b-harmony-recomposition.md` |
| 3 打样 | Strudel 语法/引号/周期铁律、陷阱规则 | `references/04-strudel-syntax-pitfalls.md` |
| 4 编排 | gm_* 采样、arrange 曲式、力度人性化 | `references/05-arrange-orchestration.md` |
| 5 渲染 | mido 多轨、FluidSynth、母带化、WAV→ogg | `references/06-midi-render-master.md` |
| 6 验证 | 无头验证器、审计脚本、候选迭代 | `references/07-verification.md` |
| 6b 外稿 | **收陌生谱面（人/别的模型/外包）先过单稿闸门再进渲染队列** | 07 册 §9 第 5/6 条 + `scripts/strudel__gate_score.mjs` + `strudel__safe_whitelist.mjs` |
| 7 循环 | 无缝 loop BGM、stinger、试听前置门 | `references/08-loop-stinger.md` |
| 8 接入 | 通道/淡化/循环/音量/格式选型 | `references/09-RenPy-integration.md` |
| 补课 | 乐理六阶梯（零基础向） | `references/10-theory-primer.md` |
| 查表 | 脚本 usage/缺陷登记 | `references/12-script-inventory.md` |
| 裁决 | 冲突唯一事实源（覆盖各册） | `references/13-adjudication-ledger.md` |

最短路：新场景 BGM = 0→1→3/4→5→6→8；"不好听" = 01 诊断 + 05/07 力度审计；"接入没声" = 09 §1/§6。

## 脚本与模板（scripts/ 与 templates/，前缀=来源缩写；aimusic__=资产根自产件）

- 模板：`templates/algorithmic__generate_theme_midi.py`、`templates/programmatic__midi_theme_generator.py`
  （mido 主题曲起点）· `templates/strudel__film-theme-leitmotif.js`（已验证 6 层电影主题，贴 REPL 即播）
- 审计：`scripts/strudel__audit_scores.mjs`、`strudel__audit_returns.mjs`、`strudel__velocity_audit.mjs`、
  `strudel__probe_mood_bias.mjs`、`strudel__debug_dups.mjs`、`strudel__gen_phrase_grid.mjs`（依赖随包
  `scripts/lib.mjs`；@strudel 包解析需资产根 node_modules，见 12 册）
- 渲染链：`scripts/aimusic__strudel_to_midi.py`、`aimusic__render_track.py`、`aimusic__check_wav.py`
- 体检/探针：`scripts/strudel__wav_health.py`、`programmatic__midi_to_notetable.py`、
  `programmatic__probe_register_floor.py`
- **外稿验收（2026-10-17 新增）**：`scripts/strudel__gate_score.mjs`（**单份陌生谱面 10 秒 PASS/FAIL**，需 `--asset-root`）·
  `scripts/strudel__gate_score_selftest.mjs`（3 正 + 7 负对照＝**闸门自身的证据**）·
  `scripts/strudel__safe_whitelist.mjs`（**A∩B 安全音色交集**，产出 json + 可直接下发的文本卡）。用法见 07 册 §9 第 5/6 条。

## 反幻觉红线（本批已裁，照此执行）

- **时长公理（13 册 A15）**：1 cycle = 60/cpm 秒；曲长 = cycles×60/cpm。"cpm≈BPM"口径作废；
  谱面 setcpm 与渲染 `--cpm` 必须同值，速度终裁听感+实测总时长。
- `.transpose` 需 `@strudel/tonal`（REPL 可用、裸 core 不可）→ 保守写 `.add(note(±12))`；
  `.hp()` 是别名但规范写 `.hpf()`（A2/A3）。
- **2026-11-16 三条（57 首返工实测，13 册 A17／B9／B10／D8／D9）**：① `~` 是休止不延长前音；小节内长音写 `[e5@3 d5]` 或 `[c5 _ _ d5]`，
  跨小节长音＝单槽＋`.legato(N)`。② 渲染曲 gain×127＝力度，**<0.16 听不见**；档位见 D9；**过闸 ≠ 形状合格**，还须量力度／长短音／起伏（D8）。
  ③ 渲染统一加 `--autochan --safeoff`（防音色互串、防同音被掐；默认关＝旧行为），渲染后查 MIDI 同音重叠＝0（05 册 §8.6）。
- `x!n` 三分法（A4）：平铺=短音重复、`<x!n>`=每 cycle 重触发、`~!n`=静默延长；长音用槽位+legato/release。
- **clip 守卫两版（D1）**：禁"clip>1 个数=0"一刀断言（legato 编译成 clip 会误杀）；改源码层"裸 .clip(N>1)=0"
  + 事件层"真实时值落设计区间"。
- "官方推荐 ogg / 可流式 / crossfade / audio 定义控循环"——**都不是官方事实**，正确写法在 09 册。
- SoundFont 合规：仅 MuseScore General 与 FluidR3（MIT）教取源；GeneralUser 只指作者页；
  **SGM v2.01 不教下载**（C1/C2）；第三方仓库成品 mp3 不教拉取（C3）。
- 学术口径：ITPRA 归 Huron 2006（非 Juslin）；"3-5 音动机""静默必灵""10-15ms 更自然""V→I 缝合点"
  一律 ⚠️ 经验级（F 组），不得升格为定律。

## 与其他技能的边界

现成音频导入/命名/assets_map → `renpy-assets`；`play music` 嵌演出 → `renpy-script`；音量条 UI →
`renpy-ui`；本技能只管**从 0 做出并验证可用的音乐资产**。
