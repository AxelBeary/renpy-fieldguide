# 12 — 脚本与模板清单（usage/依赖/缺陷登记）

> 血统：整合自本技能前身（Hermes music profile 同主题技能，2026-08~09 实测积累）；

字节数来源：`Get-ChildItem -Recurse -Force` 实测（2026-09-21），非文档转述。

## 1. 清单总表（实测口径）

| 路径 | 字节数 | 类型 | 联网 | 需外部工具 | 需第三方库 |
|---|---|---|---|---|---|
| `本技能合并前身(程序化生成)\scripts\programmatic__midi_to_notetable.py` | 3140 | scripts（工具） | ❌ 否 | ❌ 否（纯 Python 读文件） | `mido` |
| `本技能合并前身(程序化生成)\scripts\programmatic__probe_register_floor.py` | 4929 | scripts（探针） | ❌ 否（但音源需事先下载） | ✅ 需要 FluidSynth 可执行文件 + .sf2 | `mido`、`numpy`（+ 标准库 `subprocess`/`wave`/`argparse`/`pathlib`） |
| `本技能合并前身(程序化生成)\templates\programmatic__midi_theme_generator.py` | 6418 | templates（模板） | ❌ 否 | ❌ 否（只产 .mid；出声另跑 FluidSynth 命令） | `mido`、`random`（标准库） |
| `本技能合并前身(算法音乐与MIDI)\templates\algorithmic__generate_theme_midi.py` | 4620 | templates（模板） | ❌ 否 | ❌ 否（同上） | `mido`（声明 `mido 1.3.3 + Python 3.13`） |
| `renpy-music\scripts\strudel__gate_score.mjs` | 10674 | scripts（**闸门**，2026-10-17 自产） | ❌ 否 | ❌ 否（但需资产根 `verify/node_modules` 的 `@strudel/*`） | Node 内置（`fs`/`path`/`url`）+ 资产根 `verify/lib.mjs` |
| `renpy-music\scripts\strudel__gate_score_selftest.mjs` | 3403 | scripts（**闸门对照**，2026-10-17 自产） | ❌ 否 | ❌ 否（同上） | Node 内置（`child_process`） |
| `renpy-music\scripts\strudel__safe_whitelist.mjs` | 4213 | scripts（**白名单生成**，2026-10-17 自产） | ❌ 否 | ❌ 否（纯文本解析） | Node 内置 |

**口径核对（重要，与任务描述不一致）**：任务书称 PMG 有 "scripts/ 3 个 .py + templates/ 1 个 .py"。
磁盘实测：PMG `scripts/` 下**只有 2 个 .py**（`programmatic__midi_to_notetable.py`、`programmatic__probe_register_floor.py`），`templates/` 1 个（`programmatic__midi_theme_generator.py`）；AMM 无 `scripts/` 目录，仅 `templates/algorithmic__generate_theme_midi.py`。两技能合计 .py = **4 个**。
`-Force` 复查无隐藏文件，无 `__pycache__`、无 `.pyi`/其他扩展。字节实测合计 19107 bytes（4 个 .py）。
【裁决→ 13 册】登记: C-C01】"scripts/ 3 个 .py" 的说法无磁盘依据，可能来自旧版技能或把 `templates/` 计入；新技能写清单时以磁盘 4 个为准，并请主代理确认任务书出处。

---

## 2. `scripts/programmatic__midi_to_notetable.py`（PMG）

- **完整路径**：`本技能合并前身(程序化生成)\scripts\programmatic__midi_to_notetable.py`
- **字节数**：3140 · **行数**：81 · **首行**：`#!/usr/bin/env python3`
- **用途（一句话）**：把任意 .mid 倒成人类可读的音符表（start/dur/pitch/velocity/track）+  tempo/拍号/program 信息，`--parsons` 时额外输出旋律轮廓码供 melody-ID 检索。
- **docstring 原文（逐字）**：

```
"""Dump a MIDI file into a readable note table (+ optional Parsons contour code).

Usage:
    python programmatic__midi_to_notetable.py <file.mid> [--parsons]

Output: tempo, time signature, program changes, then one line per note:
    start(beats)  dur(beats)  name  velocity  track
With --parsons, also prints the Parsons contour string (u/d/r, first note
omitted) for melody-identification searches (e.g. Musipedia melody-contour).

Requires: pip install mido
"""
```

- **CLI 调用方式**
  - 通用：`python programmatic__midi_to_notetable.py <file.mid> [--parsons]`
  - 技能内的规范调用（PMG `SKILL.md` §7 步骤 1 原样）：`scripts/programmatic__midi_to_notetable.py <file.mid> --parsons`
  - argparse 实参：位置参数 `mid`（`help='path to .mid/.midi file'`）；开关 `--parsons`（`action='store_true'`，`help='also print Parsons contour code (u/d/r)'`）；`ArgumentParser(description=__doc__)`
- **输入**：单个 `.mid`/`.midi` 文件路径（多轨任意）。
- **输出**：stdout 文本，顺序为：
  1. `tempo={bpm:.1f} bpm  ticks/beat={tpq}  tracks={N}`
  2. 逐轨：`track {i} name: {msg.name}` / `track {i} program: {program} (ch {channel})` / `track {i} time sig: {numerator}/{denominator}`
  3. 空行 + `{N} notes:`，再逐音 `  start={st:8.2f}  dur={dur:6.2f}  {name:4s}  v{vel}  trk{ti}`（按事件元组排序）
  4. 带 `--parsons` 时：空行 + `Parsons contour (first note omitted; u=up d=down r=same):` + 轮廓串 + `(paste into Musipedia melody-contour search)`
  - **不落盘任何文件**（只读工具）。
- **依赖库**：`mido`（`pip install mido`）、标准库 `argparse`。
- **联网/外部工具**：❌ 均不需要（Musipedia 检索是**给人工**的下游动作，脚本本身不发起网络请求）。
- **关键实现细节（照抄，合并时勿丢）**
  - `TPB` 不设常量，直接用文件的 `m.ticks_per_beat`。
  - `NAMES = ['c', 'c#', 'd', 'd#', 'e', 'f', 'f#', 'g', 'g#', 'a', 'a#', 'b']`；`note_name(p) = NAMES[p % 12] + str(p // 12 - 1)`（**升号拼写**，不输出降号名）。
  - 默认 tempo：`tempo = 500000  # default 120 bpm if no set_tempo present`，遍历所有 tracks 收集 `set_tempo`（后出现的覆盖前者，非"取第一个"）。
  - 音符配对：`note_on and velocity > 0` 开声；`note_off` 或 `note_on with velocity == 0` 关声。
  - **re-attack 护栏**（原注释）：`if msg.note in active:  # re-attack: close previous instance first` —— 否则连续同音会静默合并、计数出错。
  - 事件排序 `events.sort()`，元素为 `(start_beats, dur_beats, pitch, velocity, track_index)`。
  - Parsons：以 `events[0][2]` 为起点，逐音比前值输出 `u`/`d`/`r`（**首音省略**；等音高输出 `r`）。
- **已知使用实例（PMG reference 记录，原样）**：hum-2 案例 "27 notes → 26 letters"，轮廓串 `dduuuuuuuddduuuddduuddr`；"hum-2's final repeated c4 would have been lost"（若无 re-attack 护栏）。

---

## 3. `scripts/programmatic__probe_register_floor.py`（PMG）

- **完整路径**：`本技能合并前身(程序化生成)\scripts\programmatic__probe_register_floor.py`
- **字节数**：4929 · **行数**：111 · **无 shebang**
- **用途（一句话）**：一次一乐器地渲染半音阶并经 FluidSynth 出声，逐音算基波能量比，量出 SoundFont 各乐器的"干净低音边界"（低于它就是 puff/fart 失真）。
- **docstring 原文（逐字）**：

```
"""Register-floor probe: find each instrument's clean low-register boundary in a SoundFont.

Renders a chromatic scale (default C1..C3) ONE INSTRUMENT AT A TIME (multi-instrument
renders cross-contaminate and are uninterpretable), then computes per note:
  fundamental_ratio = energy(f0 +/- 8%) / energy(20Hz..1kHz)
Stretched-sample distortion (sample below its lowest real sample, pitch-shifted down)
kills the fundamental -> the attack degrades into a dull "puff/fart" thump.
  ratio < 0.10  = fundamental missing -> unusable ("puff" zone)
  ratio < 0.20  = weak fundamental    -> suspect
  ratio >= 0.20 -> clean enough for basslines

Usage:
  python programmatic__probe_register_floor.py --fluid tools/fluidsynth/bin/fluidsynth.exe \
      --sf2 tools/GM.sf2 [--lo 24] [--hi 48]
      [--inst cello:42:8 pizzicato:45:9 contrabass:43:10 acoustic_bass:32:11 string_ensemble_2:49:6]

Each inst spec = name:program:channel. Outputs a per-pitch table and the clean floor.
Requires: mido, numpy. ~1-2 min for 5 instruments (one render per instrument).
"""
```

- **CLI 调用方式（原样）**

```
python programmatic__probe_register_floor.py --fluid tools/fluidsynth/bin/fluidsynth.exe \
    --sf2 tools/GM.sf2 [--lo 24] [--hi 48]
    [--inst cello:42:8 pizzicato:45:9 contrabass:43:10 acoustic_bass:32:11 string_ensemble_2:49:6]
```

  - argparse 参数全表：`--fluid`（required=True）、`--sf2`（required=True）、`--tmpdir`（default `'.'`）、`--lo`（`type=int`，default `24`）、`--hi`（`type=int`，default `48`）、`--inst`（`nargs='*'`，default = `DEFAULT_INSTS`）
  - `--inst` 规格格式：`name:program:channel`（脚本 `name, prog, ch = spec.split(':')`）
  - 默认乐器集（原样）：`cello:42:8`、`pizzicato:45:9`、`contrabass:43:10`、`acoustic_bass:32:11`、`string_ensemble_2:49:6`
- **输入**：FluidSynth 可执行文件路径 + 一个 `.sf2` 音源路径；探测范围 MIDI 音号 `--lo`/`--hi`（默认 24–48 = C1..C3）；乐器规格列表；`--tmpdir` 工作目录（`tmp.mkdir(parents=True, exist_ok=True)`）。
- **输出**：中间产物落盘 `<tmpdir>/probe_{name}.mid` 与 `<tmpdir>/probe_{name}.wav`；stdout 每乐器一张表：
  - 表头 `--- {name} ---`，列名行 `  MIDI  name  f0(Hz)   RMS   fund_ratio`
  - 逐音行 `  {p:4d} {NOTE_NAMES:>4s} {f0:6.1f} {rms:.3f}   {fr:.2f}{flag}`
  - flag 取值（原样）：` SILENT`（`rms < 0.004`）、` PUFF-ZONE (fundamental missing)`（`fr < 0.10`）、` weak`（`fr < 0.20`）
  - 结论行 `  => clean floor: {音名 | "above range!" | "NONE in range"}`（第一个 `rms>=0.004 且 fr>=0.20` 的音号）
- **依赖库**：`mido`（`from mido import Message, MetaMessage, MidiFile, MidiTrack`）、`numpy`、标准库 `argparse`/`subprocess`/`pathlib`/`wave`。
- **联网/外部工具**：脚本本身不联网；**必须外部工具 FluidSynth**（`subprocess.run([...], capture_output=True, check=True)`）与本地 `.sf2`（该 .sf2 需事先按 E2-a §7.1 的 curl 下载，属联网前置条件，但不在脚本内）。
- **硬编码参数（照抄）**：`TPB = 480`；`set_tempo tempo=500000  # 120 bpm -> 1 note = 0.5 s`；`velocity=90`；每音 `note_off` 时距 `TPB * 2`；尾 `end_of_track time=TPB`；渲染命令 `[fluid, '-ni', '-g', '2.2', sf2, mid, '-F', wav, '-r', '44100']`（注意：**无 `--reverb --chorus`**，`-g 2.2`）；读 WAV 用 `np.int16 → float32/32768`，
立体声 `reshape(-1,2).mean(axis=1)` 折单声道；`note_dur = 0.5`；分析窗 `data[int((i*note_dur + 0.03)*sr) : int(((i+1)*note_dur - 0.02)*sr)]`；
窗长不足 `if len(seg) < 512: break`；`f0 = 440 * 2 ** ((p - 69) / 12)`；谱用 `np.abs(np.fft.rfft(seg * np.hanning(len(seg))))`；`total = spec[(freqs>=20)&(freqs<=1000)].sum() + 1e-9`；`fund = spec[np.abs(freqs-f0) < f0*0.08].sum()`。
- **`NOTE_NAMES` 覆盖范围**：仅 24–48（C1..C3）有名字典，超出范围打印 `?`（`--hi` 调大不会报错但音名缺失）——合并新技能时应记为已知局限。
- **技能内状态标注（PMG `references/soundfont-register-floors.md`，原样带出）**
  - `Ready-made script: scripts/programmatic__probe_register_floor.py (one render per instrument, prints per-pitch table + clean floor).`
  - 分级标注：`## Per-instrument register probe (method ✅, floors ⚠️)`；`⚠️ Clean-floor table — guidance pending re-measurement.`（"确认用的那次探针跑被打断、没打印出来，故数值只作起始假设，先重跑脚本再信"）
  - 与 §3 算法并列的另一套"可靠探针模式"要求：ONE track 合并全部事件、按绝对 tick 严格排序、`≥0.35s` 间隔、`0.5s` 窗起于音符内 `0.12–0.15s`、阈值 `~0.4% RMS`；参考实现 ``<资产根>`\workspace-temp\probe_range3..6.py`。
    【裁决→ 13 册】登记: C-C05 / 同 E2-a C-A16】文档要求"ONE track 合并"，脚本实现是"每乐器一次 render"；两者不能同时成立，合并新技能时择一或说明适用条件，本提取不裁决。

---

## 4. `templates/programmatic__midi_theme_generator.py`（PMG）

- **完整路径**：`本技能合并前身(程序化生成)\templates\programmatic__midi_theme_generator.py`
- **字节数**：6418 · **行数**：149
- **用途（一句话）**：电影配乐式多轨 MIDI 生成模板——绝对拍位收集事件、排序转 delta，含力度轮廓/微时值滞后/CC64 延音踏板/CC11 弦乐起伏/CC7 渐弱/渐慢拍点，直接跑出一条 `theme.mid`。
- **头注原文（逐字）**：

```
"""
MIDI Theme Generator Template — 本技能合并前身(程序化生成) skill
Working implementation: multi-track, humanized, structured film-score form.
Modify MELODY / PROG / structure sections for your project.
"""
```

- **CLI 调用方式**：**无 argparse**，属"改常量后直接跑"的模板。调用即 `python templates\programmatic__midi_theme_generator.py`（工作目录任意，输出落在当前目录）。
- **输入**：无文件输入；输入全部是脚本内常量区块：
  - `# ═══ MUSIC MATERIAL (customize these) ═══`：`MELODY`（16 token，含 2 个 `~`）、`MEL_CONTOUR`（16 个力度倍率，`~` 位为 `0`）、`PROG`（4 和弦 ×4 音，`d3 a3 f#4 d5` 等）、`BASS = ["d2","b1","g2","a2"]`、`ARP`（6 音循环）
  - `# ═══ TRACKS ═══`：`piano TB('Piano', program=0, channel=0)`、`strings TB('Strings', program=48, channel=1)`、`bass TB('Bass', program=32, channel=2)`、`celesta TB('Celesta', program=8, channel=3)`
  - `# ═══ ASSEMBLY (customize structure) ═══`：Intro `play_chords(0, PROG[:2], swell=False, vel_range=(38,44))` + `play_arp(8, 24, step=1.0, vel_base=28)`；
Theme `play_melody(32, oct=0, vel_base=78)` + `play_chords(32, PROG, swell=True)` + `play_bass(32, BASS)` + `play_arp(32, 32, step=1.0, vel_base=34)`；Outro CC7 `176/182/186/190 → 90/65/40/20`
  - `# ═══ TEMPO TRACK ═══`：`tempo_events = [(0, 76), (176, 72), (182, 64), (186, 56), (190, 48)]`，`end_of_track time=bt(196) - last_tick`
- **输出**：`mid.save("theme.mid")` + `print(f"Saved theme.mid | tracks={len(mid.tracks)} | length={mid.length:.0f}s")`（5 轨：meta + 4 乐器）。**不自动渲染 WAV**，出声需另跑 E2-a §7.2 的 FluidSynth 命令。
- **依赖库**：`mido`（`import mido` + `from mido import MidiFile, MidiTrack, Message, MetaMessage`）、`random`（标准库）；`random.seed(42)`（注：`# reproducible; change seed for variation`）。
- **联网/外部工具**：❌ 不需要（要听声才需 FluidSynth + .sf2，属流程外一步）。
- **核心类 `TB`（TrackBuilder）行为（照抄）**
  - `add(beat, msg, key=0)` → `self.events.append((bt(beat), key, msg))`；`bt(beats) = int(beats * TPB)`，`TPB = 480`
  - `note(beat, dur, pitch, vel, lag=0.0)`：`pitch is None` 直接 return（`~`/`-` 静默跳过）；`v = max(1, min(127, int(vel)))`；note_on 打 `key=0`、note_off 打在 `t + dur` 且 `key=2`
  - `cc(beat, control, value)`：`max(0, min(127, int(value)))`，`key=1`
  - `build()`：先 `track_name`、再 `program_change`（`program is not None` 时）、然后 `self.events.sort(key=lambda e: (e[0], e[1]))` → 逐条 `msg.copy(time=tick - last)` → `end_of_track time=0`
  - 排序键即 PMG `SKILL.md` §2 所述 `(tick, priority)`：note_on=0、CC=1、note_off=2
- **`n2m()` 音名解析（照抄要点）**：`name.strip().lower()`；`'~'`/`'-'` → `None`；`#` 前缀判升号；降号判定 `rest.startswith('b') and len(rest) > 1 and rest[1:].lstrip('-').isdigit()`（避免把 `bb2` 之外的 `b` 误判）；映射表 `{'c':0,'d':2,'e':4,'f':5,'g':7,'a':9,'b':11}`，结果 `+ acc + (int(rest) + 1) * 12`。
- **表情/人味化的具体数值（与 PMG `SKILL.md` §2 humanization 表对应，代码侧实测值）**
  - `play_melody(start, oct=0, vel_base=78, track=piano)`：每音 `beat = start + i * 2`、时长 `1.95`、`vel = int(vel_base * MEL_CONTOUR[i]) + random.randint(-3, 3)`、`lag = 0.02 + random.uniform(-0.006, 0.010)`；`if i % 2 == 0:` 交替上/松踏板 `cc(beat + 0.01, 64, 0)` + `cc(beat + 0.06, 64, 127)`
  - `play_chords(start, prog, swell=True, vel_range=(46, 54))`：每和弦 8 拍、`strings.note(beat + j * 0.04, 7.9, ...)`（错开 0.04 拍）、力度 `random.randint(*vel_range) + random.randint(-2, 2)`；swell 时 CC11 四次 `beat/3/6/7.5 → 72/90/96/84`
  - `play_bass(start, roots, vel=58)`：8 拍一音、时长 `7.9`、`vel + random.randint(-3, 3)`
  - `play_arp(start, n_beats, step=1.0, vel_base=36)`：`wave = 0.85 + 0.3 * ((idx % 6) / 5)` 做拱形力度、时长 `step * 0.7`、`lag=random.uniform(-0.004, 0.006)`
- **注意事项（源码内隐含，合并时保留）**：`meta` 轨单独构造、不走 `TB`；`time_signature` 只在 meta 轨下一次（4/4）；PMG Pitfalls 的 `end_of_track 必须在最后一音全长+衰减之后`、`不要在同一拍区间重复调用同一 section 函数` 与本模板结构直接相关。

---

## 5. `templates/algorithmic__generate_theme_midi.py`（AMM）

- **完整路径**：`本技能合并前身(算法音乐与MIDI)\templates\algorithmic__generate_theme_midi.py`
- **字节数**：4620 · **行数**：129
- **用途（一句话）**：不经封装类、直接手搓 5 轨 delta-time MIDI 的最小可用主题模板（旋律/和弦/低音/琶音 + Meta 拍速），用来演示 mido 多轨骨架。
- **头注原文（逐字）**：

```
"""
Multi-track MIDI theme generator template.
Proven working with mido 1.3.3 + Python 3.13.
Modify the note lists and program numbers for your project.
"""
```

- **CLI 调用方式**：**无 argparse**；`python templates\algorithmic__generate_theme_midi.py`（无参数）。改的是 `# ═══ DEFINE YOUR COMPOSITION HERE ═══` 区块内的列表与常量。
- **输入（脚本内常量，原样）**：`BPM = 76`、`TICKS_PER_BEAT = 480`、`TEMPO = mido.bpm2tempo(BPM)`；`melody_notes`（16 token 含 `~`，注释 `# Melody: list of note names, each lasting MELODY_BEATS`）、`MELODY_BEATS = 2  # half notes`；`chords`（4 个三和弦，`CHORD_BEATS = 8  # 2 bars each`）；`bass_notes`（`BASS_BEATS = 8`）；
`arp_notes`（6 音，注释 `# Arpeggio: cycling pattern, one note per beat`）；`TOTAL_BEATS = 32  # 8 bars × 4 beats`
- **输出**：`mid.save("theme.mid")`（`output = "theme.mid"`）+ `print(f"Saved: {output} ({len(mid.tracks)} tracks, ~{TOTAL_BEATS * 60 / BPM:.1f}s)")`。5 轨：Meta、Melody(`program=11`)、Strings(`program=48`)、Bass(`program=32`)、Arpeggio(`program=9`)。**不渲染 WAV**。
- **依赖库**：仅 `mido`（`import mido` + `from mido import MidiFile, MidiTrack, Message, MetaMessage`）。
- **联网/外部工具**：❌ 不需要（听声同样要另跑 FluidSynth 命令，属流程外）。
- **结构要点（照抄）**
  - Track 0 Meta：`track_name 'Meta'` → `set_tempo TEMPO` → `time_signature 4/4` → `end_of_track time=beats_to_ticks(TOTAL_BEATS)`
  - `beats_to_ticks(beats) = int(beats * TICKS_PER_BEAT)`
  - 旋律轨休止的写法：`mel.append(Message('note_on', note=0, velocity=0, time=beats_to_ticks(MELODY_BEATS)))`（用 note=0 的空 note_on 占一拍位前进时间）
  - 和弦轨：先逐音 `note_on(velocity=50, time=0)`，然后 `note_off` 挂第一个音并携带 `CHORD_BEATS` 时间，其余音 `note_off(time=0)` 跟随（即整条轨的 delta 时间只由第一个 note_off 推进）
  - 低音轨：`velocity=70`，每音 `note_on` + `note_off(BASS_BEATS)`
  - 琶音轨：`while beat_count < TOTAL_BEATS`，`velocity=40`、时长 `beats_to_ticks(0.75)`、再以 `Message('note_on', note=0, velocity=0, time=beats_to_ticks(0.25))` 补足 1 拍步长
- **`note_name_to_midi()`（照抄要点，与 PMG 版不同）**：`if name == '~': return None`；`sharp = '#' in name`；`flat = 'b' in name and name[0] != 'b'`；升/降号时八度取 `int(name[2:])`，自然音取 `int(name[1:])`；返回 `midi_note + (octave + 1) * 12`。
- **技能内指针（原样）**：AMM `SKILL.md` §2 末 `See templates/algorithmic__generate_theme_midi.py for a complete working example.`；本模板无力度轮廓、无 CC、无人类化滞后 —— 与 PMG `SKILL.md` Pitfalls 的 `MIDI velocity 85 constant = robotic`、`No sustain pedal on piano = staccato mess` 两条正好构成反面样本（见 E2-a C-A15）。

---

## 6. 四脚本横向对照与合并提示（不做裁决，只列差异）

| 维度 | PMG `programmatic__midi_theme_generator.py` | AMM `algorithmic__generate_theme_midi.py` |
|---|---|---|
| 抽象方式 | `TB` 类收集绝对拍位事件 → build 时排序转 delta | 逐轨手工 `append`，delta 直接写在调用处 |
| 事件排序护栏 | 有：`(tick, priority)`，note_on=0/CC=1/note_off=2 | 无（依赖手写顺序，和弦轨的 note_off 顺序被特殊处理） |
| 表情/人味 | 有：力度轮廓数组、`random.randint` 抖动、`lag` 滞后、CC64 踏板、CC11 起伏、CC7 渐弱、`set_tempo` 渐慢 | 无：旋律 `velocity=85`、和弦 50、低音 70、琶音 40 全常量，单一 tempo |
| 休止处理 | `n2m` 返回 `None`，`note()` 里 `return` 跳过 | 用 `note_on(note=0, velocity=0, time=…)` 推进时间 |
| 降号支持 | 有，带 `isdigit()` 护栏 | 有，用 `'b' in name and name[0] != 'b'` |
| 可复现性 | `random.seed(42)` | 无随机，天然确定 |
| 声明环境 | 未声明版本 | `Proven working with mido 1.3.3 + Python 3.13.` |
| 输出文件名 | `theme.mid` | `theme.mid`（**同名**） |
| 总拍数/长度 | 196 拍（tempo 轨结束点），4 段结构 32 拍起主题 | 32 拍（`TOTAL_BEATS`），单段 |

| 维度 | PMG `programmatic__midi_to_notetable.py` | PMG `programmatic__probe_register_floor.py` |
|---|---|---|
| 是否写盘 | 否（纯 stdout） | 是（`.mid` + `.wav` 到 `--tmpdir`） |
| 是否起子进程 | 否 | 是（`subprocess.run(..., check=True)` 调 FluidSynth） |
| 第三方库 | `mido` | `mido` + `numpy` |
| 联网 | 否 | 否（音源需事先下载） |
| 运行耗时标注 | 无 | `~1-2 min for 5 instruments (one render per instrument).` |

【裁决→ 13 册】登记: C-C02】两模板功能重叠且共用同一旋律/和声/低音/琶音材料，但抽象层级与表情能力差距很大：谁是新技能的"主模板"未定（PMG 版被其 SKILL.md 称 `full working implementation`，AMM 版被其 SKILL.md 称 `complete working example`）。
【裁决→ 13 册】登记: C-C03】两模板默认输出**同名 `theme.mid`**，同目录连跑会互相覆盖；新技能若并存两模板需改输出名或加参数。
【裁决→ 13 册】登记: C-C04】`programmatic__probe_register_floor.py` 的渲染参数（`-g 2.2`、无 `--reverb --chorus`）与 PMG `SKILL.md` 推荐渲染参数（`-g 3.5 --reverb --chorus`）、AMM 推荐（`-g 2.0-2.5`、无 FX）三方各不同 —— 探针是否应刻意避开 FX/低增益以免影响基波测量，源文件未说明，不裁决。

---

## 7. 技能文档中提到、但**不在本技能目录内**的脚本/工具（防遗漏登记）
### 7.1 已在本清单内的（4 个）
`scripts/programmatic__midi_to_notetable.py`、`scripts/programmatic__probe_register_floor.py`、`templates/programmatic__midi_theme_generator.py`、`templates/algorithmic__generate_theme_midi.py`。

### 7.2 AMM 记录的**工作区**管线脚本（``<资产根>`\` 项目侧，非技能资产，原样抄出）
- AMM `SKILL.md` §4b.2：`pipeline/` 含 `render_track.py + strudel_to_midi.py + check_wav.py + 4 诊断脚本（detect_clicks/locate_transients/spectrum_compare/spikiness）`
- AMM `workspace-asset-cleanup.md`：`pipeline/*.py | 管线脚本 | 全留`；`workspace-temp/` 清理时 `诊断 .py 挪 pipeline/`；`verify/` 全留（node_modules 留着"省得重装 @strudel/core 后重打 SalatRepl patch"）；`tools/` = `fluidsynth + GM.sf2 + mcp/`
- PMG `soundfont-register-floors.md`：可靠探针工作脚本 ``<资产根>`\workspace-temp\probe_range3..6.py`
- PMG `SKILL.md` Pitfalls：无头截断检查实现 `checkTruncation(srcPath, total, check)` 位于 "the project's `verify/lib.mjs`"
- PMG `SKILL.md` §7：工作区先例检索用 `search_files` 工具跨 `scores/` 与 `archive/` 搜音名片段（如 `e4 d4 c4`）
- PMG A/B 方法：客观对比调 `audio_analyzer compare`（外部工具名，未给路径）
- AMM `SKILL.md` §1：Node 侧无头测试需 `note(mini("c4 d4"))` from `@strudel/mini`
【裁决→ 13 册】登记: C-C06】任务书要求"新技能合并"，但上述脚本全部位于 ``<资产根>`\`（Hermes 音乐工作区），不在这两个技能目录中；本技能目录内**没有** `render_track.py`/`strudel_to_midi.py`/`check_wav.py`/四个诊断脚本的源码可提，合并新技能时若要引用，需另派提取任务去 ``<资产根>`\pipeline\`。

### 7.3 PMG `external-composition-skills.md` 点名的外部/自有脚本（原样）
- `skip the pipeline (we have strudel_to_midi.py + render_track.py)`
- `探针证据：verify\probe_toaster*.mjs`；`关键发现：.off()/chord().voicing()/swingBy 可用；.arp()/.voicing("参数")/.add(12) 是错的；Fmaj7/Gsus4 等 9 种和弦名在 voicing 里静默失败`
- 参考资产落盘 ``<资产根>`/reference/toaster-strudel/`（23 个技能原文，已删 `style-bonobo`/`turn-the-crank` 两个曲风污染源）、``<资产根>`/reference/midi-theory/`（7 份理论文档：chord-progressions、counterpoint、orchestration、modes-scales、rhythm-patterns、voice-leading、music-theory，约 31KB）
- 外部候选 `tubone24/midi-agent-skill` 基于 `midiutil`（本项目管线用 mido，未采纳 midiutil）

### 7.4 联网/外部工具需求汇总（新技能写"前置条件"时直接用）
| 脚本/动作 | 需要 pip 包 | 需要外部可执行 | 需要联网 |
|---|---|---|---|
| `programmatic__midi_to_notetable.py` | `mido` | — | ❌ |
| `algorithmic__generate_theme_midi.py` | `mido`（声明 1.3.3 / Python 3.13 已验证） | — | ❌ |
| `programmatic__midi_theme_generator.py` | `mido` | — | ❌ |
| `programmatic__probe_register_floor.py` | `mido`、`numpy` | FluidSynth exe + .sf2 | 仅 .sf2/fluidsynth 事先下载 |
| MIDI→WAV 渲染 | — | `fluidsynth.exe` | 首次需下 exe 与 .sf2 |
| 母带化 | — | `ffmpeg`（`loudnorm`） | ❌ |
| 音源 A/B 客观对比 | — | `audio_analyzer`（工具名照抄，路径未记） | ❌ |
| VST 渲染分支（未来） | `pedalboard`（`pip install pedalboard`） | VST3 插件（Decent Sampler / LABS / BBCSO） | 插件需用户自行注册邮箱下载（Pianobook），agent 无法代下 |

---

## 8. 本技能自产件：外稿验收三件（2026-10-17 新增）

> 由来：2026-10-17 给外部作曲通道（网页对话代理）派 57 首曲子的活，收稿时必须先判"这份谱面能不能播、能不能渲染"，
> 于是把当场写的三件收编进技能。**它们不是全库体检的替代品**（那是 §2.5 的三仪器），而是**单份来稿的准入闸门**。

### 8.1 `scripts/strudel__gate_score.mjs`（10674 B）

- **用途（一句话）**：给**一份** Strudel 谱面做无头静态体检，10 秒内出 `RESULT: PASS/FAIL` 与非零证据（事件数、时长）。
- **CLI**：`node scripts/strudel__gate_score.mjs <score.strudel.js> <report.txt> [--asset-root `<资产根>`] [--whitelist <json>]`
- **依赖**：资产根 `verify/lib.mjs`（→ 即需 `verify/node_modules` 的 `@strudel/core|mini|transpiler`）；白名单默认读 `<资产根>/verify/safe-whitelist.json`。
- **查什么**（每条都对应库里真实发生过的失败）：文件非空/形状 · `setcpm` 注释外只一次 · `arrange` 是最后顶层表达式 · 段长之和合理 · **每个 `s()` 名在安全白名单内** · 每个 `note()` token 合法（非法 token 会整条静音）· 无 `.transpose()`/`n("…")`/`.scale()`/裸 `.clip(N>1)`/裸振荡器/`.hp()`
  · 无字面 `\uXXXX` 与私用区字符 · 无头加载**事件必须非零** · 无越界 · 无重复触发 · 运行时音色全解析 · gain 分层 · **平均力度高于耳语地板（≥5/64，按 74 首现役曲实测定标：最低 6.75）**。
- **已知边界（照实说）**：① 只做 **L1 确定性**检查，**不判音乐好不好听**；② 段落素材"周期整除段长"只在事件层间接体现（靠越界/重复触发兜），**没有逐素材静态整除断言**；③ `note(<变量>)` 形式**放行**（库里 hum-2 系列就这么写，变量里是字符串图案）→ 只作 INFO 列出，不当失败；④ 混响/力度评价只到"不耳语"级别，**过亮取决于 `--velmode` 选择**（见 04 册规则 33）。
- **缺陷登记**：无（2026-10-17 首版即过对照，见 8.2）。

### 8.2 `scripts/strudel__gate_score_selftest.mjs`（3403 B）

- **用途**：**闸门自身的证据**。3 份已入库正对照必须 PASS；7 份人为坏件必须 FAIL：REPL 静音名（`gm_harp`）、只 A 侧名（`gm_acoustic_piano`）、非法 note（`x4`）、`arrange` 被破坏、`setcpm` 被改名、空文件、裸 `.clip(3)`。
- **CLI**：`node scripts/strudel__gate_score_selftest.mjs --asset-root `<资产根>` [--good <score>]...`
- **纪律**：**闸门改判据必须重跑本对照**（AGENTS「没见闸门失败过，就不是闸门」）。坏件写在 `<资产根>/workspace-temp/gate_selftest/`。

### 8.3 `scripts/strudel__safe_whitelist.mjs`（4213 B）

- **用途**：机器求**安全音色交集** A∩B。A = 浏览器可播（`verify/package/gm.mjs` 键集）；B = 可渲染（`pipeline/strudel_to_midi.py` 的 `PROGRAMS`）。**本库实测 A=125 / B=50 / 交集 49**；B 独有 1 名（`gm_harp`，浏览器静音）、A 独有 76 名（渲染 KeyError）。
- **CLI**：`node scripts/strudel__safe_whitelist.mjs --asset-root `<资产根>`` → 产出 `<资产根>/verify/safe-whitelist.json|.txt`（txt 可直接贴进给外部作曲的派工单）。
- **注意**：gm.mjs 里**被注释掉的键不计入**（`gm_acoustic_piano` 就是注释掉的旧名），解析时先剥注释。
- **项目侧现役副本**（2026-10-17 批次在用，非技能资产）：``<资产根>`\verify\gate_brain.mjs`、`verify\brain-whitelist.json`（与本技能三件同源，技能版是泛化版）。

## 9. 2026-11-16 登记：渲染器两个新开关 + 项目侧量尺

- `scripts/aimusic__strudel_to_midi.py`（19310 B）：新增两个可选开关 `--autochan`（共用通道的乐器自动分开）与 `--safeoff`（同通道同音高前一音收尾不许晚于后一音起音，防后一音被掐）；不加开关时产出与旧版逐字节相同（实证见 13 册 B9／B10）。
- `scripts/aimusic__render_track.py`（5806 B）：渲染驱动侧配套件（与项目 `pipeline\` 现役件逐行只差"用法"行的文件名）。
- 项目侧量尺 ``<资产根>`\20261116重写批次\tools\check.mjs`：**未过独立挑刺席**，读数当线索、别当终审。
