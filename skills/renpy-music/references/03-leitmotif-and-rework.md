# 03 — Leitmotif 主题系统与游戏音频设计

---

## 1. Leitmotif / 主题系统设计法（两技能版本并录）

### 1.1 旧模板B `SKILL.md` §5「Leitmotif / Theme Variation System」（全节原样）

> When the user wants "a theme that reappears in different scenes":

1. Define the **motif DNA**: a short intervallic contour (e.g., "ascending 4th + stepwise descent")
2. Keep the DNA constant across variations; change:
   - Key/mode (major→minor, dorian, phrygian)
   - Tempo (slow=sad, fast=tense)
   - Instrumentation (piano=intimate, strings=epic, music-box=childhood)
   - Rhythm density (sparse=lonely, dense=urgent)
   - Register (high=fragile, low=ominous)
3. Generate each variation as a separate MIDI file
4. In-game: assign to Ren'Py audio channels with crossfade transitions

### 1.2 旧模板A `SKILL.md` §4「Leitmotif System for Games」（全节原样，编号 0/1/2/3/4/4b/5 保持源编号）

> When composing theme music for a narrative game:

**0. Calibrate emotional register from the source BEFORE composing.**（全文见本文件 §2）

**1. Define the DNA**: A short melodic contour (⚠️ **经验带 3-5 notes**；13 册 F1：非学术区间，学术用法 Caplin 的 motif 指 1–3 音小组) that is
   recognizable in any key, tempo, or instrumentation.
   Example: "ascending 4th + stepwise descent" (A→D→F#→E→D)

**2. Write the primary statement**: Full 8-bar phrase in the home key,
   with harmony, bass, and texture. This is the "title theme."

**3. Create variations by changing ONE axis at a time**:
   - Key/mode: major → relative minor (sad), phrygian (tense)
   - Tempo: 76 → 60 (intimate) or 108 (urgent)
   - Instrumentation: triangle → sine (fragile), → square (aggressive)
   - Density: full ensemble → solo + reverb (lonely)
   - Rhythm: straight → degraded/fragmented (memory breaking apart)

**4. Keep the contour constant**: The intervallic shape must survive
   all transformations. If the DNA is "up 4th, down stepwise," every
   variation must preserve that gesture even if the actual pitches change.

**4b. Dual-character variation — same DNA, opposite temperament.**
   A validated theme can anchor BOTH the heavy and the light side of a
   story by keeping the exact note sequence (and breath placement!) while
   inverting everything else at once:
   - Harmony: keep purely major (I/IV/V, NO borrowed iv/minor color) vs
     the cinematic version's borrowed chords
   - Instrumentation: folk band (banjo, ocarina, fiddle, clarinet, woodblock,
     guitars) instead of orchestra; no brass/timpani/choir/bells
   - Rhythm: bouncy walking feel; a recurring playful percussion motif
     (e.g. "rooster" woodblock pattern) as the section's identity
   - Structure: a day's arc (morning → banter → lazy noon → market → dusk)
     instead of a dramatic arc
   Verify with a headless checker that asserts BOTH directions: DNA note
   sequence intact per section AND negative constraints (banned heavy
   instruments absent, no minor-borrow chords anywhere). This is the test
   that distinguishes "same theme, lighter clothes" from "different song."

**5. Integration**: In Ren'Py, use separate audio channels + crossfade
   for scene transitions between theme variants.（另见本文件 §4）

### 1.3 主题材料实例（两模板共用同一条旋律，原样抄出）

旧模板B `templates/programmatic__midi_theme_generator.py` 与 旧模板A `templates/algorithmic__generate_theme_midi.py` 使用**完全相同**的旋律字符串：

```python
MELODY = "a4 d5 f#5 e5 d5 ~ b4 ~ g4 a4 b4 d5 f#5 e5 f#4 d4".split()          # 旧模板B
melody_notes = "a4 d5 f#5 e5 d5 ~ b4 ~ g4 a4 b4 d5 f#5 e5 f#4 d4".split()    # 旧模板A
```

两模板共用的和声/低音/琶音材料亦同源：

```python
PROG = [["d3","a3","f#4","d5"], ["b2","f#3","d4","b4"], ["g2","d3","b3","g4"], ["a2","e3","c#4","a4"]]   # 旧模板B
chords = [["d4","f#4","a4"], ["b3","d4","f#4"], ["g3","b3","d4"], ["a3","c#4","e4"]]                      # 旧模板A
BASS / bass_notes = ["d2","b1","g2","a2"]
ARP / arp_notes = ["d4","f#4","a4","d5","a4","f#4"]
```

旧模板B独有、可作主题变奏"速度/表情骨架"参考的常量（原样）：
`random.seed(42)  # reproducible; change seed for variation`、`TPB = 480`、
`MEL_CONTOUR = [1.0, 0.92, 1.08, 1.0, 0.9, 0, 0.82, 0, 0.85, 0.92, 1.0, 1.1, 1.14, 1.02, 0.85, 0.72]`、
`tempo_events = [(0, 76), (176, 72), (182, 64), (186, 56), (190, 48)]`（渐慢段）、
`for t in (piano, strings, bass, celesta): t.cc(176, 7, 90); t.cc(182, 7, 65); t.cc(186, 7, 40); t.cc(190, 7, 20)`（渐弱段）。
旧模板A独有：`BPM = 76`、`MELODY_BEATS = 2  # half notes`、`CHORD_BEATS = 8  # 2 bars each`、`BASS_BEATS = 8`、`TOTAL_BEATS = 32  # 8 bars × 4 beats`、旋律轨 `program=11`（Vibraphone）、和声轨 `program=48`、低音轨 `program=32`、琶音轨 `program=9`。

【裁决→ 13 册】登记: C-B09】同一"主题"在两个模板里配器不同：旧模板B旋律走 `program=0`（Piano，channel 0），旧模板A旋律走 `program=11`（Vibraphone）；旧模板B 用 `celesta program=8` 做琶音，旧模板A 用 `program=9` Glockenspiel 做琶音。与 E2-midi-fluidsynth-render 的 C-A12（music-box 归属 8 还是 9）同源。

### 1.4 DNA 定义与变奏轴的差异（两版并陈）

| 维度 | 旧模板B §5 | 旧模板A §4 |
|---|---|---|
| DNA 措辞 | "a short intervallic contour" | "A short melodic contour (3-5 notes) that is recognizable in any key, tempo, or instrumentation" |
| DNA 例 | "ascending 4th + stepwise descent"（无具体音高） | 同句 + 具体音高 `(A→D→F#→E→D)` |
| 是否有"主陈述"步骤 | 无 | 有（步骤 2：Full 8-bar phrase in the home key, with harmony, bass, and texture = "title theme"） |
| 变奏纪律 | "Keep the DNA constant across variations; change: …"（未说一次改几个轴） | "Create variations by changing **ONE axis at a time**" |
| 变奏轴清单 | Key/mode（major→minor, dorian, phrygian）、Tempo（slow=sad, fast=tense）、Instrumentation（piano=intimate, strings=epic, music-box=childhood）、Rhythm density（sparse=lonely, dense=urgent）、Register（high=fragile, low=ominous） | Key/mode（major→relative minor, phrygian）、Tempo（76→60 intimate / 108 urgent）、Instrumentation（triangle→sine fragile / →square aggressive）、Density（full ensemble→solo + reverb lonely）、Rhythm（straight→degraded/fragmented memory breaking apart） |
| register 轴 | 有（Register high/low） | 无该轴 |
| 双性格变奏 | 无 | 有（步骤 4b，全文见 §1.2） |
| 产出物 | "Generate each variation as a separate MIDI file" | 未规定产出粒度 |
| 情感寄存器前置步骤 | 无 | 有（步骤 0，见 §2） |
| 乐理重构保护条款 | 无（但有"同 DNA 保护规则"跨引，见 §5 步骤 6） | 有（⚠️ 条款，见 §3.1） |

【裁决→ 13 册】登记: C-B01】DNA 是否给音符个数上限：旧模板A 明写 "3-5 notes"，旧模板B 无数字。
【裁决→ 13 册】登记: C-B02】变奏轴清单不同：旧模板B 有 Register 轴、用自然语言映射情绪（slow=sad…）、模式含 dorian；旧模板A 无 Register 轴、给具体 BPM 数字（76→60/108）、模式用 relative minor + phrygian，且把音色写成合成器波形（triangle/sine/square）而非乐器名。
【裁决→ 13 册】登记: C-B03】"一次只改一个轴"（旧模板A 步骤 3）与"一次反转其余一切"（旧模板A 步骤 4b dual-character）在同一条技能内并存，旧模板B 则不设"一个轴"限制。
【裁决→ 13 册】登记: C-B04】Instrumentation 轴的语义层：旧模板B 用真实乐器（piano/strings/music-box），旧模板A 用 Strudel 波形（triangle/sine/square）——与"Strudel 只是速写板、生产走 MIDI/SoundFont"的定位混用。

---

## 2. 情感寄存器校准教训（旧模板A `SKILL.md` §4 步骤 0，全文原样）

> 0. **Calibrate emotional register from the source BEFORE composing.**
>    (2026-08 user correction: a whole suite came out "too dark/emo" for a
>    pastoral light-hearted novel.) Sample-read several chapters of the actual
>    script/text — not just the synopsis — and identify the DOMINANT daily tone
>    (here: self-deprecating light comedy + rural warmth). Heavy cinematic arcs
>    (collapse sections, borrowed iv, modulation climaxes) belong to climaxes/
>    endings/title screen, NOT to everyday scenes. If the work's main register
>    is light, the default deliverable must be light; weight the dark variants
>    as secondary scene music. State the register you're targeting before you
>    write, so the user can veto early.

项目特定称呼照抄：本条内出现的作品口径为 "a pastoral light-hearted novel"、日常基调为 "self-deprecating light comedy + rural warmth"；旧模板A `workspace-asset-cleanup.md` 与 `SKILL.md` §4b.2 中出现的候选名 `d-xinya / e-chuangwai / f-motianlun`、`example-project-theme-v7` 属项目私有命名（"某项目"系），合并新技能时保留原样不泛化。
（旧模板B 侧对应物：无步骤 0；旧模板B 仅在 §5 直接进 DNA 定义，情感口径散落在外部工艺提取 Huron ITPRA 条，见 §6.2。）

---

## 3. 乐理重构条款与 degradeBy 和声空洞陷阱（旧模板A `SKILL.md` §4 两条 ⚠️，全文原样）

### 3.1 ⚠️ Theory restructuring must never overwrite ear-validated feel

> (2026-08 lesson, user caught both failures by ear:)
>
> - When doing a "deep theory rework" (functional harmony, cadences, counterpoint),
>   melody DNA already validated by the user's ear is INVARIANT. Specifically:
>   which note is followed by a breath/rest (`~`), the sigh of a long note,
>   the climb shape of a modulation bridge. Filling a breath gap with a note
>   to satisfy a textbook cadence made the theme WORSE; freezing a climbing
>   progression into a static dominant-pedal lost all forward motion.
> - Rule: restructure harmony AROUND the validated melody — never edit the
>   melody's note sequence or breath placement to fit the theory.
> - If the user says "this part sounds worse than before": diff the sections,
>   restore the v5/v-1 DNA for the named section, keep upgrades elsewhere.
>   Do not defend the theory.

不变量清单（从原文逐条拆出，合并时勿丢）：① 哪个音后面跟呼吸/休止 `~`；② 长音的"叹息"；③ 转调桥段的爬升形状。反例两次：为满足教科书终止式补音 → 主题变差；把爬升进行冻成静态属持续音 → 前进动力全失。版本号称呼 `v5/v-1` 照抄。

### 3.2 ⚠️ degradeBy on chord material = harmonic holes

> `degradeBy(x)` on a chord progression (`<[triad]×8>`) drops ENTIRE chord
> attack moments — whole bars go silent, user hears "notes that should be
> there aren't." degradeBy is only safe on monophonic melodic fragments.
> For "misty/sparse" feel use low gain + lpf instead. When a user reports
> "some notes didn't play": per-segment per-instrument event-count diff
> against the previous version first — count events, don't guess.

### 3.3 与 E2-midi-fluidsynth-render 的关联事实（不裁决，两边抄）

- 旧模板A `SKILL.md` §1 Other Rules 把 `.degradeBy(0.3)` 列为通用手段："randomly removes 30% of events (organic feel)"；旧模板B `SKILL.md` 快查代码亦含 `.degradeBy(0.4)  // randomly drop 40% of events`；旧模板B `strudel-api-verified.md` 把 `.degradeBy(p)` 归入 "Randomness / Variation"。
→ 【裁决→ 13 册】登记: C-A17 / C-B05】与 §3.2 的"只对单声旋律安全"限制并存。
- 旧模板A §4 步骤 3 的 Rhythm 轴 "straight → degraded/fragmented (memory breaking apart)" 在**和声性材料**上落地时与 §3.2 直接冲突（同技能内部）。
- 配器命名核验（旧模板A `strudel-pitfalls.md`，主题变奏换配器时用 `gm_*` 名的前置条件，原样）：
  > **gm_* sample-name verification**: before writing instrumentation with `gm_*` names, fetch `https://codeberg.org/uzu/strudel/raw/branch/main/packages/soundfonts/gm.mjs` and exact-match each candidate name. The `dev` branch path 404s — use `main`. Never write instrument names from memory (e.g. `gm_shaker` and `gm_tambourine` do NOT exist; `gm_woodblock` does).
- 变奏换到低音区时的音域约束：见 E2-midi-fluidsynth-render §9（旧模板B `references/soundfont-register-floors.md`，`gm_cello` 可用 `d4–g5`、`c3–e4` 为 puff/dead 区等实测表）。

---

## 4. 游戏音频接入（含 Ren'Py 部分）—— 源中出现的全部相关断言，逐条带出处

**事实声明（提取员注）**：两技能中的"游戏音频接入/Ren'Py 部分"内容总量极少，全部如下，无更多细节可提；具体 Ren'Py 语法（`ren_.py` 通道配置、`play music`/`queue music`、`renpy.restart()`、`channels` 注册等）在两技能中**均无记载**，合并新技能时不得凭空补写。

1. 旧模板A frontmatter：`tags: [strudel, live-coding, midi, fluidsynth, soundfont, game-audio, renpy, tidalcycles]`（`renpy` 仅作为 tag 出现）
   出处：`本技能合并前身(算法音乐与MIDI)\SKILL.md` frontmatter
2. 旧模板A `When to Use` 第 1 条：`- User wants music/sound for a game project (Ren'Py, Unity, etc.)`
   出处：`本技能合并前身(算法音乐与MIDI)\SKILL.md` §When to Use
3. 旧模板A §4 步骤 5（原文标题 `**Integration**`）：`In Ren'Py, use separate audio channels + crossfade for scene transitions between theme variants.`
   出处：`本技能合并前身(算法音乐与MIDI)\SKILL.md` §4
4. 旧模板B §5 第 4 条：`4. In-game: assign to Ren'Py audio channels with crossfade transitions`
   出处：`本技能合并前身(程序化生成)\SKILL.md` §5
5. 旧模板A `description`：`... and game audio integration.`；`triggers` 含 `game soundtrack`、`leitmotif / theme music`；旧模板B `triggers` 含 `game soundtrack`、`leitmotif / theme variation`
6. 旧模板A §5 理想管线：`Strudel (sketch) → MIDI (export) → DAW/Suno (production) → game engine (integrate)`（"integrate"环节无具体引擎写法）
   出处：`本技能合并前身(算法音乐与MIDI)\SKILL.md` §5
7. 旧模板B §4 交付物纪律（与游戏侧交接有关，原样）：`The MIDI file is the portable artifact — it works at any level above. Always deliver the .mid alongside the .wav so the user can upgrade rendering later.`
   出处：`本技能合并前身(程序化生成)\SKILL.md` §4
8. 游戏/流媒体采样率约束（旧模板A 母带化条内，原样）：`# ⚠️ loudnorm outputs 192kHz by default — resample for game/streaming:` + `ffmpeg -y -i master.wav -ar 44100 final.wav`
   出处：`本技能合并前身(算法音乐与MIDI)\SKILL.md` §3
9. 主题变奏在 Ren'Py 侧的通道粒度与 旧模板B 的差异：旧模板B 只说 "assign to Ren'Py audio channels"，旧模板A 说 "use **separate** audio channels + crossfade for **scene transitions between theme variants**"。→ 【裁决→ 13 册】登记: C-B06】两说为重复+详略不同，无实质矛盾，但字面不同，按要求两边都抄，不合并成一句。

（另有项目侧领地信息可作背景：旧模板A §4b.2 记录 `tools/ fluidsynth + GM.sf2 + mcp/`，说明该工作区曾挂 MCP 目录；`workspace-asset-cleanup.md` 记 `verify/` 含 node_modules、重装 `@strudel/core` 后需"重打 SalatRepl patch" —— 属接入/验证环境事实，全文已录于 E2-midi-fluidsynth-render §11。）

---

## 5. 外部旋律接收与原创性核查（旧模板B `SKILL.md` §7 全节 + `references/melody-intake-and-originality.md` 全文）

### 5.1 旧模板B `SKILL.md` §7「External Melody Intake (user-hummed / found MIDI)」（全节原样）

> Task class: user hands over a melody ("I hummed this", "found this MIDI") and
> asks (a) do you know it / is there an original source? (b) turn it into a song.
> **Do NOT start arranging before steps 1–5 are done.**

1. **Parse** — `scripts/programmatic__midi_to_notetable.py <file.mid> --parsons` → readable
   note table (start/dur/pitch/velocity), tempo, program, Parsons contour code.
   Never guess from filename/file size.
2. **Render & listen** — quick FluidSynth preview WAV; describe the SOUND first
   (arch shape / sigh / climb), then the structure.
3. **Prior-art search in the workspace** before claiming novelty: search_files
   for note-sequence fragments (e.g. `e4 d4 c4`) across scores/ and archive/;
   report honestly when nothing matches.
4. **Originality check** (is it someone else's tune?):
   - Parsons code → Musipedia melody-contour search. Musipedia sits behind
     Cloudflare; automated browsing often cannot pass the challenge → fallback:
     hand the user the contour string to paste into their own browser search.
   - Fingerprint heuristics suggesting USER-ORIGINAL: idiosyncratic closing leap
     after stepwise motion, asymmetric phrase length, contour matching no
     standard pop/folk shape, file metadata predating any known collection.
   - Hedge honestly: "not found" ≠ "definitely original". State confidence and
     leave the manual-check path open for the user.
5. **Faithful transcription before arranging** — save a verbatim transcription
   (`scores/hum-*.strudel.js` pattern), keep the MIDI file as the authoritative
   master; long notes approximated with repeated tokens in mini-notation
   (retrigger caveat — arrangement must use MIDI durations later). Index it in
   the project README with status "unarranged".
6. **Arrangement pitch** — identify the single most valuable interval ("the
   heartbeat") and declare it untouchable; offer 2–3 routes (faithful-minimal /
   expand-to-full-theme / re-skin-for-contrast) and let the user pick. Never
   rewrite the user's phrase — upgrade AROUND it only (same DNA-protection rule
   as for ear-verified melodies).

> Details + worked example: `references/melody-intake-and-originality.md`

### 5.2 旧模板B `references/melody-intake-and-originality.md` 全文

标题行：`# External Melody Intake & Originality Check`
> Detail file for SKILL.md §7. Battle-tested 2026-08 on a user-hummed MIDI
> (desktop `2.mid` → `<资产根>\scores\hum-2.strudel.js`, C major, 27 notes).

**1. Note-table parsing (what scripts/programmatic__midi_to_notetable.py does)**
- Track 0 is usually tempo/time-sig meta; notes live in later tracks — parse ALL tracks.
- Tempo: collect `set_tempo` (assume 500000 µs = 120 bpm if none present).
- Note pairing: note_on(vel>0) opens a voice; note_off OR note_on(vel==0) closes it.
  **Re-attack guard**: if a note_on arrives for a pitch already in `active`, close the
  old instance first — otherwise back-to-back same-pitch notes silently merge and the
  count is wrong (hum-2's final repeated c4 would have been lost).
- Beat position = cumulative ticks / ticks_per_beat.
- Also print `program_change` — reveals intended instrument (program 0 = piano).

**2. Parsons contour code (melody-identification search)**
Map pitch sequence to direction letters, first note omitted:
`u`=up, `d`=down, `r`=same pitch.

Worked example — hum-2 (27 notes → 26 letters):
`dduuuuuuuddduuuddduuddr`
(trailing `r` for the final repeated tonic may be dropped — same-pitch repeats carry
little search weight; the user-facing string was the 25-letter version.)

Search target: **Musipedia** (musipedia.org, melody-contour / Parsons search).
⚠️ The site is Cloudflare-protected: headless/automated browsers get stuck on the
challenge page even after clicking the "I'm human" checkbox. Durable fallback (do not
burn turns retrying): give the user the contour string and let them paste it into
their own browser. Musipedia's Parsons search tolerates approximate pitch memory —
ideal for hummed input.

**3. Originality fingerprint heuristics (from hum-2 case)**
Signals suggesting the melody is a spontaneous user original, not a recalled song:
- **Idiosyncratic closing gesture**: after long stepwise descent, an unexpected upward
  leap (hum-2: g4→c5 fourth) followed by a drop to the low tonic. Pop/folk standards
  normally close by step or third.
- **Asymmetric phrase length**: 22.5 beats — not on a 16/32 grid.
- **Extra tail section** beyond the expected cadence point.
- **File metadata predates any project/collection** it could have come from.

Honest framing: these RAISE confidence, they don't PROVE originality. Say "I couldn't
match it" not "it's definitely yours", and leave the manual Musipedia check open.

**4. Faithful transcription rules (Strudel)**
- One slot per eighth note (finer if the source has it); long notes → repeat the pitch
  token. Caveat: sample/synth re-articulates on each token — acceptable for an archive
  sketch, but the arrangement must take exact durations from the MIDI master (or use
  sustained instruments / legato).
- Gaps → `~`.
- Header comment must record: provenance, date, tempo, slot count, and which file is
  the authoritative master.
- Derive `setcpm()` so one cycle = one phrase: 45 eighth-note slots @120 bpm = 11.25 s
  → `setcpm(60 / 11.25)`.
- Register in project README with status "unarranged" + master file pointer.

**5. Arrangement routes to offer (after transcription is saved)**
1. **Faithful minimal** — solo piano, same key, slightly slower; validate the melody
   stands alone. Recommend this first.
2. **Expand to full theme** — original phrase becomes the opening sentence; add an
   answer phrase + climax around it. DNA rule: the user's notes stay verbatim.
3. **Re-skin for contrast** — same melody at half speed (cello, melancholic) / faster
   (guitar strum, upbeat) to survey its character range.

> Name the single most valuable interval "the heartbeat" and declare it untouchable
> before pitching routes.

【裁决→ 13 册】登记: C-B07】同一 §7 内容在两处（SKILL.md 与 reference）重复且详略不同：SKILL 版步骤 5 写 "`scores/hum-*.strudel.js` pattern"、步骤 6 写 "2–3 routes"；reference 版给出实例数字（27 notes、26 letters、45 slots、11.25 s、22.5 beats、g4→c5）、并给 routes 的三条具体内容与"Recommend this first"排序建议。两边均抄，合并时以谁为准未定。
【重复→待裁决 C-B08】"DNA/用户音符不可动"条款三处同源：① 旧模板A §4 ⚠️ theory-restructuring（旋律音符序列与呼吸不可动）；② 旧模板B §7 步骤 6（"Never rewrite the user's phrase — upgrade AROUND it only (same DNA-protection rule as for ear-verified melodies)"）；③ 旧模板B reference §5 route 2（"DNA rule: the user's notes stay verbatim"）。
措辞各异，合并时需统一为一条还是保留三处由主代理定。

---

## 6. 外部作曲技能调研与工艺提取（旧模板B `SKILL.md` §6 指针 + `references/external-composition-skills.md` 全文）

### 6.1 旧模板B `SKILL.md` §6「External Composition-Skill Survey (2026-08)」（原样）

> Published agent skills that teach AI composition exist — the best match (toaster-strudel,
> same Strudel stack) plus theory-doc sources and adopt/steal/skip verdicts are banked in
> `references/external-composition-skills.md`. Read it before running any new survey or
> when asked "is there a skill for X" about composition craft.

### 6.2 旧模板B `references/external-composition-skills.md` 全文

标题：`# External AI-Composition Skills Survey (2026-08-23)`

> Question: are there published agent skills that teach AI how to compose? Yes — surveyed
> via GitHub search API (queries: "claude skill music composition", "music composition
> agent skill", "suno prompt skill", "awesome claude skills") + in-memory keyword search
> of the full 前身宿主 hub index (90,605 entries). Evaluation method: file tree via
> GitHub Trees API + reading actual SKILL.md bodies, never README claims.

**Verdicts**（全表原样）

| Candidate | What it is | Verdict |
|---|---|---|
| **vanities/toaster-strudel** | Strudel live-coding composition workspace; 24 music skills (compose/harmony/melody/emotion/arrangement/groove/mixing/sound-design/transitions + turn-the-crank quality gate) + 21 unrelated Blender-video skills; GPL-3.0; ships `.hermes` dir = author runs 前身宿主 | ⭐ **Best match found, same stack.** Absorb knowledge into our own skills; don't bulk-install (Blender noise + electronic/ambient orientation) |
| tubone24/midi-agent-skill (27⭐) | midiutil-based MIDI generation + **7 music-theory reference docs** (~31KB: chord-progressions, counterpoint, orchestration, modes-scales, rhythm-patterns, voice-leading, music-theory) | Steal the THEORY DOCS (user is learning theory); skip the pipeline (we have strudel_to_midi.py + render_track.py) |
| happysasha18/track-coach | Measurement-first compositional coach, librosa + Demucs, reports measured facts only | Steal the METHOD ("measured → what it typically means → creative call stays yours"); runs macOS-only, won't run here |
| bitwize-music-studio/claude-ai-music-skills (439⭐, most active) | 53-skill Suno album production pipeline | Wrong direction (cloud generation, not craft) |
| 前身宿主 official hub | 884 "music" hits in 90k index | ~all cloud-API wrappers (Suno/ElevenLabs/MiniMax generation). No craft content. |
| sirruf/music-gen-skill, NuNaught/suno-songwriting-skill, frankxai/agentic-music-producer-os, BugCreator404/music-mentor | MIDI-dup / Suno-lyrics / Telegram+Suno / music-education | Skip (duplicates our pipeline or wrong direction; music-mentor overlaps our own teaching approach) |

**High-value craft extracted from toaster-strudel（read bodies — genuinely good）**（全条原样）

- **strudel-emotion**: Huron's ITPRA expectation theory as emotion engine — violated
  expectation = chills/dopamine (Salimpoor 2011, McGill), but you can ONLY violate an
  expectation you first established. Build the pattern, then break it once.
- **strudel-melody**: motif = ⚠️ **经验带 3–6 notes**（13 册 F1）; stamp it identically TWICE before
  varying (A-A-B, not A-B-C-D); the peak note is the emotional apex — use it ONCE or it
  devalues; stepwise motion is glue, leaps (≥4th) are punctuation; one motif across many
  timbres > three different melodies.
- **strudel-harmony**: pick mode BEFORE notes; Dorian vs natural minor test = does the
  minor progression have a major IV? (the ♮6 is "soulful vs bleak"); i–♭VI–♭III–♭VII
  aeolian loop never resolves (bass descends by 3rds); Andalusian cadence i–♭VII–♭VI–V
  with major V borrowed from harmonic minor.
- **strudel-arrangement**: sketch the energy curve BEFORE writing sections; first big
  climax at 50–65% of track length; the peak only feels like a peak if something was
  genuinely quiet first (mix intros/breakdowns down hard).
- **strudel-groove**: swing numbers — 50% straight, 66% triplet, 54–62% house sweet
  spot; swing hats/snare only, keep kick+bass on-grid (swung kick in 4/4 = drunk);
  velocity asymmetry is the single biggest anti-robot lever; slightly late = relaxed.
- **turn-the-crank**: "the hook is the song — if it isn't catchy a cappella it won't be
  catchy produced"; quality-gate + shipping-discipline reference files (same philosophy
  as our verify-before-deliver discipline).

> ⚠️ Orientation caveat: toaster-strudel is electronic/ambient-flavored (Bonobo as the
> worked example artist). Craft principles generalize; genre tables (drop/breakdown forms,
> house swing numbers) need re-probing for our rural/orchestral direction before reuse.

**Integration status**（原样，中英混排照抄）

- 2026-08-23: survey complete. **用户已拍板"吸纳"，本会话已完成**（2026-08-23 下午）：
  - 三个新技能已立：`01 册(情感引擎)`（期待理论）、`02 册(作曲工艺)`（旋律/和声/接缝/织体/律动工艺，**全部技法经三轮无头探针验证并标 ✅⚠️❌**）、`10 册(乐理入门)`（六阶梯乐理教学，基于理论文档）
  - 参考资产落盘：`<资产根>/reference/toaster-strudel/`（23 个技能原文，已删 style-bonobo/turn-the-crank 两个曲风污染源）、`<资产根>/reference/midi-theory/`（7 份理论文档）
  - 探针证据：`verify\probe_toaster*.mjs`。关键发现：`.off()`/`chord().voicing()` 可用；`.arp()`/`.voicing("参数")`/`.add(12)` 是错的；`Fmaj7/Gsus4` 等 9 种和弦名在 voicing 里静默失败（⚠️ 2026-12-08 更正：**swingBy 已按 13 册 A5 改判 ❌**，事件被复制不偏移，不再列为可用）
  - 用户原话约束："保证不会出现吸纳后变成他的曲风/被他的内容干扰"——防干扰声明写进了 `02 册(作曲工艺)` 的 SKILL.md「与本仓库惯例的关系（防干扰声明）」一节
  - 后续如被问"有没有教 AI 作曲的技能"：直接指向上述产出，不重跑调研

（注：该段带出的项目特定称呼照抄，不改写：`01 册(情感引擎)`、`02 册(作曲工艺)`、`10 册(乐理入门)`、`style-bonobo`、`turn-the-crank`、`verify\probe_toaster*.mjs`、`strudel_to_midi.py`、`render_track.py`、`<资产根>/reference/...`。）

### 6.3 与 Leitmotif 相关的工艺条（从 §6.2 抽出，避免合并时漏掉与主题变奏的冲突）

- motif 长度：**3–6 notes**（⚠️ 经验带，13 册 F1；toaster-strudel/strudel-melody）
  【裁决→ 13 册 F1（已裁）】3–5 / 3–6 两种口径**都属经验带、非学术区间**，按 F1 统一降级；「三种口径并存」的旧登记作废。
- "one motif across many timbres > three different melodies" —— 与 Leitmotif"同一 DNA 换配器"完全同向（重复断言，未裁决）。
- "stamp it identically TWICE before varying (A-A-B, not A-B-C-D)" —— 与 Leitmotif 变奏纪律互补。
- "the peak note is the emotional apex — use it ONCE or it devalues" —— 与 旧模板B §7 "heartbeat 不可动"同类条款（重复，未裁决）。
- "velocity asymmetry is the single biggest anti-robot lever" / "slightly late = relaxed" —— 与 旧模板B humanization 表（`lag = 0.02 + random.uniform(-0.006, 0.010)`、velocity contour）同向；数值见 E2-midi-fluidsynth-render §5.2。

---

## 7. 【裁决→ 13 册】汇总（本文件条目）

| 编号 | 冲突/重复主题 | 一边 | 另一边 | 出处 |
|---|---|---|---|---|
| C-B01 | motif/DNA 音符个数 | 旧模板A "3-5 notes" | toaster-strudel 工艺 "3–6 notes sweet spot"；旧模板B 无数字 | 旧模板A §4 / 旧模板B ref external / 旧模板B §5 —— **已由 13 册 F1 统一降级（经验带，非学术区间）** |
| C-B02 | 变奏轴清单 | 旧模板B：含 Register 轴、dorian、情绪词映射 | 旧模板A：无 Register 轴、给 76→60/108 具体 BPM、relative minor+phrygian、波形名 | 旧模板B §5 / 旧模板A §4 |
| C-B03 | 每次改几个轴 | 旧模板A 步骤 3 "ONE axis at a time" | 旧模板A 步骤 4b "inverting everything else at once"；旧模板B 无限制 | 旧模板A §4（同技能内）/ 旧模板B §5 |
| C-B04 | 配器语义层 | 旧模板B：真实乐器名（piano/strings/music-box） | 旧模板A：Strudel 波形名（triangle/sine/square） | 旧模板B §5 / 旧模板A §4 |
| C-B05 | degradeBy 通用性 | 旧模板A §1 列 `degradeBy(0.3)` 为常规手段、旧模板B 快查含 `degradeBy(0.4)` | 旧模板A §4 ⚠️ 只对单声旋律安全，和声上出空洞 | 两 SKILL |
| C-B06 | Ren'Py 接入表述 | 旧模板B "assign to Ren'Py audio channels with crossfade transitions" | 旧模板A "In Ren'Py, use separate audio channels + crossfade for scene transitions between theme variants" | 旧模板B §5 / 旧模板A §4 |
| C-B07 | intake 流程详略与数字 | 旧模板B SKILL §7（步骤级、"2–3 routes"） | 旧模板B reference（实例数字：27 notes/26 letters/45 slots/11.25 s/22.5 beats/g4→c5，三条 routes 及"Recommend this first"） | 旧模板B 两文件 |
| C-B08 | "用户音符/DNA 不可动"条款重复 | 旧模板A §4 ⚠️ theory-restructuring | 旧模板B §7 步骤 6 + 旧模板B reference §5 route 2 | 三处重复，未裁决 |
| C-B09 | 同一主题的默认配器 | 旧模板B：旋律 program 0（Piano）、琶音 program 8（Celesta） | 旧模板A：旋律 program 11（Vibraphone）、琶音 program 9（Glockenspiel） | 两模板 |
| C-B10 | 主题前置步骤 | 旧模板A 有步骤 0（情感寄存器校准）与步骤 2（主陈述） | 旧模板B §5 直接从 DNA 起步，无前置校准 | 两 SKILL |
| C-B11 | 变奏产出物粒度 | 旧模板B "each variation as a separate MIDI file" | 旧模板A 未规定（只讲轴变换与验证器） | 旧模板B §5 / 旧模板A §4 |
| C-B12 | 双性格变奏的负向约束是否通用 | 旧模板A 4b：禁 brass/timpani/choir/bells、禁 borrowed iv/minor color | 旧模板A §4 步骤 3 与 旧模板B §5 的重/戏剧变奏恰恰要用这些（collapse、borrowed iv、modulation climaxes，见步骤 0 表述） | 旧模板A §4 内部 |

（跨文件重复编号 C-A17 与 C-B05 为同一条事实的两面，合并时按编号去重。）
