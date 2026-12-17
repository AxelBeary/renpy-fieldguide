# 06 — mido 多轨 MIDI / FluidSynth 渲染 / 母带化

---

## 0. 管线总览与定位断言（两技能并录）

旧模板B `SKILL.md` 开头：

> Pipeline: **Strudel (prototype melody) → MIDI (mido) → WAV (FluidSynth + SoundFont)**
>
> Use when the user wants original music without Suno/DAW, or needs a
> melody/harmony sketch that can later be handed to a DAW or AI generator.

旧模板B frontmatter `description`（原样）："Generate music programmatically: Strudel live-coding prototypes, MIDI composition with mido, FluidSynth rendering to WAV. Covers melody/harmony design, expression/humanization, and multi-track arrangement." · `tags: [music, midi, strudel, fluidsynth, live-coding, composition, audio]` · `platforms: [linux, macos, windows]`
旧模板B `triggers`（8 条，原样）：`generate music` / `write a theme/soundtrack` / `MIDI generation` / `Strudel pattern` / `live coding music` / `render audio from MIDI` / `game soundtrack` / `leitmotif / theme variation` / `user hummed/recorded a melody — identify source & arrange`

旧模板A `SKILL.md` `Core Principle`（原样）：

> **Strudel is a sketchpad, not a production studio.** Its built-in synths
> (sine/saw/square/triangle/supersaw/noise) will always sound "electronic."
> For production-quality game audio: Strudel → confirm melody/harmony →
> export MIDI → render with SoundFont or import into DAW with orchestral VSTs.
>
> Be honest with the user about this ceiling. Don't promise "tweak params
> and it'll sound like Hans Zimmer." The value of Strudel is rapid iteration
> on pitch/rhythm/structure, not timbral quality.

旧模板A frontmatter `description`（原样）："Strudel live coding, MIDI generation (mido), SoundFont rendering (FluidSynth), and game audio integration." · `tags: [strudel, live-coding, midi, fluidsynth, soundfont, game-audio, renpy, tidalcycles]` · `platforms: [linux, macos, windows]`
旧模板A `triggers`（原样）：`strudel code` / `live coding music` / `generate MIDI` / `render audio from MIDI` / `game soundtrack` / `leitmotif / theme music` / `SoundFont rendering` / `algorithmic composition`
旧模板A `When to Use`（5 条，原样）：User wants music/sound for a game project (Ren'Py, Unity, etc.) / User asks for Strudel / Tidal Cycles / live coding patterns / User needs MIDI files generated programmatically / User wants to render MIDI to WAV/MP3 without a DAW / User asks about leitmotif systems / theme variation for narrative media

旧模板A `SKILL.md` 结尾 `The ideal pipeline for game music`（原样）：
`Strudel (sketch) → MIDI (export) → DAW/Suno (production) → game engine (integrate)`

【冲突待裁决 C-A11】生产路径口径：旧模板B 说本技能用于"**without Suno/DAW**"、生产级走 `DAW + Spitfire LABS / CSS / BBC SO`；旧模板A 的理想管线把 **Suno** 列为生产环节之一（`DAW/Suno (production)`），并在定位表里给 Suno 一行。

---

## 1. Strudel 原型期：定位、已踩陷阱表、快查、何时停用

### 1.1 旧模板B `SKILL.md` §1 定位断言（原样）

> Strudel is a **loop-based pattern language** — ideal for quickly auditioning
> melodies, rhythms, and timbral combinations. NOT a composition tool: no linear
> narrative structure, no real instruments, synth-waveform ceiling.

### 1.2 旧模板B `SKILL.md` §1「Critical Pitfalls (learned through failure)」全表（6 行，原样，含 2026-08 更正痕迹）

| Pitfall | Wrong | Right |
|---|---|---|
| **arrange() part-splitting → MIDI double-triggers** (discovered 2026-08, fin series) | Melody with 18 tokens `.slow(16)` in a `[16,...]` segment → event `whole=[1.78,2.67)` crosses the cycle-2 boundary → engine splits it into one part per cycle. Browser playback is harmless (one trigger per `whole.begin`), but **event export → MIDI writes each part as a separate identical note → FluidSynth fires the same note 2+ times** (louder, percussive). Trigger conditions: slots not aligned to the cycle grid (token count ≠ integer multiple of slow factor) combined with control params like `.s()`. | **Token count must be an integer multiple of the slow factor** (each slot = 1 or 1/k cycle, e.g. 16 tokens `.slow(16)` or 8 tokens `.slow(4)`). Sustained notes = whole-slot event + `.legato(k)` (never `.slow(bignumber)` to stretch). Fast figurations on period-1 sequences stay inside a cycle (also safe). **Verifier check**: group events by `(whole.begin, whole.end, note, s)` — any group with >1 part = MIDI-unsafe. |
| Multiple patterns don't auto-stack | Two bare expressions → only last plays | Prefix each with `$:` |
| High-pass filter name | `.hp(9000)` — old versions: crashed stack | **Corrected 2026-08**: `.hp()` exists as alias of `.hpf()` (verified in core); `.hpf()` always safe |
| Scale format fragility | `.scale("d:major")` — inconsistent parsing | Use direct note names: `note("a4 d5 f#5")` |
| Note + scale indirection | `n("4 7 9").scale("D major")` — extra parse layer, easy to get wrong | `note("a4 d5 f#5 e5")` — what you see is what you hear |
| String quoting | Single quotes `'C minor'` = plain string, NOT mini-notation | Double quotes `"C minor"` or backticks for multi-line |

### 1.3 旧模板B `SKILL.md`「Strudel Quick Reference」代码块（原样，含行内注释）

```js
setcpm(76)  // tempo: cycles per minute

$: note("a4 d5 f#5 e5 d5 ~ b4 ~")  // $: = register pattern
  .s("triangle")       // waveform: sine/sawtooth/square/triangle/supersaw
  .legato(1.6)         // note overlap
  .lpf(2800)           // low-pass filter cutoff (Hz)
  .hpf(200)            // high-pass filter (NOT .hp!)
  .room(0.55)          // reverb send amount
  .roomsize(8)         // reverb space size
  .delay(0.35)         // delay send
  .delaytime(0.375)    // delay time (beats)
  .gain(0.6)           // volume
  .slow(8)             // stretch over 8 cycles
  .vib(0.12)           // vibrato
  .tremolo(0.15)       // amplitude LFO
  .someCyclesBy(0.3, x => x.add(12))  // 30% of cycles: +1 octave
  .degradeBy(0.4)      // randomly drop 40% of events（⚠️ 只用于单音旋律；和弦/进行层禁用，13 册 A11）
```

【冲突待裁决 C-A01】`.hp()` 存在性，同技能内三处 + 另一技能两处，共 5 种口径：
- 旧模板B `SKILL.md` 陷阱表：`**Corrected 2026-08**: .hp() exists as alias of .hpf() (verified in core); .hpf() always safe`
- 旧模板B `SKILL.md` 快查代码注释：`.hpf(200)  // high-pass filter (NOT .hp!)`
- 旧模板B `SKILL.md` 末尾 Pitfalls Summary：`Strudel .hp(): corrected 2026-08 — exists in core as an alias of .hpf(); the older "crashes the audio graph" report was version-dependent. When in doubt use .hpf() (always safe). Do NOT treat .hp() as a forbidden call.`
- 旧模板B `references/strudel-api-verified.md`：`.hpf(freq)` — high-pass cutoff (**NOT `.hp()`** — does not exist, crashes)
- 旧模板A `SKILL.md` §1：`.hp()` — historical trap: did NOT exist in older versions; in current Strudel (verified 2026-08) `.hp` IS registered as an alias of `.hpf()`. Prefer the canonical `.hpf()` anyway — it works on every version.
- 旧模板A `references/strudel-pitfalls.md`：`.hp(9000)` does NOT exist. The correct name is `.hpf(9000)`（并列入 "NOT: .lp(), .hp(), .bp(), .cutoff()"）

### 1.4 旧模板B `SKILL.md`「When to Stop Using Strudel」（原样，含 3 条 + ⚠️ 长条款）

- User says "sounds like electronic music" → they want real instruments → move to MIDI pipeline
- User wants >30 seconds of linear structure → Strudel loops; use MIDI for narrative form
- User wants orchestral/band timbres → SoundFont or DAW, not synth waveforms
- ⚠️ **"Should I quit Strudel for better sound / more instruments?" — don't
  reflexively agree (user question pattern, 2026-08).** Instrument availability is
  determined by the RENDER-side sound source, not the authoring framework. Swapping
  frameworks gains zero instruments if the MIDI still renders through the same SF2.
  Honest diagnosis: (1) bottleneck = sound source tier → upgrade the SF2/VST (see
  tier list above), keep Strudel + its verification pipeline; (2) real framework
  ceiling = per-note expression (continuous tempo curves, CC11 swells, fermatas,
  rubato) → open a raw-mido escape hatch for those specific passages, not a
  wholesale abandonment. A verified delivery pipeline (headless event checks) is a
  quality floor — trading it away for zero instrument gain is a net loss.

---

## 2. Strudel API — 官方文档已验证全清单（旧模板B `references/strudel-api-verified.md` 全文）

标题行原文：`# Strudel API — Verified from Official Docs (codeberg.org/uzu/strudel)`
`Checked: 2026-08. Source: website/src/pages/learn/*.mdx in the repo.`

### Core Syntax Rules

- **Double-quoted strings** → parsed as mini-notation: `s("bd sd")`, `note("c4 e4 g4")`
- **Backtick strings** → multi-line mini-notation
- **Single-quoted strings** → plain JS string, NOT mini-notation (e.g., `'C minor'` as arg to `.scale()`)
- **Pseudo note variables** (`c4`, `bb2`) are auto-converted to strings by the transpiler
- Multiple top-level expressions: only the LAST one plays unless prefixed with `$:`
- `$:` registers a pattern to the scheduler (equivalent to assigning to `$` in older versions)

### Verified Functions (from docs examples)

**Sound sources**
- `s("bd sd")` — sample trigger
- `s("sawtooth square triangle sine")` — basic waveforms
- `s("white pink brown")` — noise types
- `s("supersaw")` — detuned saw stack (confirmed in effects doc example)
- `s("wt_flute")` — wavetable (AKWF set, 1000+ waveforms)
- `s("crackle")` — noise crackles
- `note("a3 c#4 e4")` — pitch by name (default synth = triangle if no .s())
- `note("57 61 64")` — MIDI numbers
- `freq("220 275 330")` — Hz

**Filters**
- `.lpf(freq)` — low-pass cutoff
- `.hpf(freq)` — high-pass cutoff (**NOT `.hp()`** — does not exist, crashes)
- `.bpf(freq)` — band-pass
- `.lpq(v)` / `.hpq(v)` / `.bpq(v)` — resonance
- `.cutoff(v)` — alias for lpf in some examples
- `.ftype('24db')` — filter slope

**Envelope**
- `.attack(s)` `.decay(s)` `.sustain(v)` `.release(s)` `.adsr("a d s r")`
- `.penv(v)` — pitch envelope depth; `.patt` `.pdec` `.prelease` `.pcurve` `.panchor`
- Filter envelopes: `.lpa` `.lpd` `.lps` `.lpr` `.lpenv` (same for hp/bp)

**Time**
- `.slow(n)` = mini `/n` — stretch
- `.fast(n)` = mini `*n` — compress
- `.euclid(3,8)` = mini `x(3,8)`
- `.rev()` `.palindrome()` `.iter(n)` `.ply(n)` `.segment(n)` `.linger(n)`
- `.legato(v)` / `.clip(v)` — note length multiplier
- `.swing(n)` `.swingBy(n, division)`
- `.cpm(v)` — per-pattern tempo
- `.compress(a,b)` `.zoom(a,b)`

**Effects (signal chain order matters)**
- `.gain(v)` `.velocity(v)` `.compressor(t)` `.postgain(v)`
- `.room(v)` — reverb send; `.roomsize(v)` `.roomfade` `.roomlp` `.roomdim`
- `.delay(v)` `.delaytime(v)` `.delayfeedback(v)`
- `.pan(v)` `.jux(fn)` `.juxBy(n, fn)`
- `.tremolo(v)` `.vib(v)` `.vibmod(v)`
- `.phaser(v)` `.phaserdepth` `.phasercenter` `.phasersweep`
- `.coarse(v)` `.crush(v)` `.distort(v)` `.shape(v)`
- `.orbit(n)` — separate FX bus (default 1; use different orbits to avoid reverb conflicts)
- `.duckorbit` `.duckattack` `.duckdepth`

**Tonal**
- `.scale('C minor')` — tonaljs scale (space-separated: root + mode name)
- `.transpose(n)` — semitones; also interval strings `"4P"`
- `.scaleTranspose(steps)` — move within scale
- `.chord("C^7").dict('ireal').voicing()` — jazz voicings
- `.voicings('lefthand')` — piano left-hand voicings
- `.rootNotes(octave)` — chord roots

**Samples**
- `.bank('RolandTR909')` — drum sample bank
- `samples({bd: [...], sd: [...]}, 'github:tidalcycles/dirt-samples')` — custom sample maps
- `.speed(v)` — sample playback speed

**Randomness / Variation**
- `.degradeBy(p)` — drop p fraction randomly（⚠️ 13 册 A11：和弦/进行层禁用，会挖和声空洞；只用于单音旋律碎片）
- `.sometimesBy(p, fn)` — apply fn with probability p
- `.someCyclesBy(p, fn)` — apply fn to p fraction of cycles
- `.often(fn)` `.rarely(fn)` `.sometimes(fn)` `.almostAlways(fn)` `.almostNever(fn)`
- `irand(n)` `rand` `perlin.range(a,b)` — pattern generators

**Structure**
- `stack(a, b, c)` — layer patterns simultaneously
- `.layer(fn1, fn2, ...)` — apply multiple transforms to same pattern
- `.off(1/8, fn)` — offset copy (echo)
- `.superimpose(fn)` — add transformed copy on top
- `.struct("pattern")` — gate by rhythm
- `register('name', fn)` — custom named transform
- `setcpm(n)` — global tempo (cycles per minute)

**Visualization**
- `._scope()` — oscilloscope
- `.punchcard` — (MiniRepl prop, not a method)

## 3. Mini-Notation Quick Reference（同上文件，全表原样）

| Syntax | Meaning |
|---|---|
| `"a b c"` | sequence in 1 cycle |
| `"[a b c]/2"` | over 2 cycles (= `.slow(2)`) |
| `"a*2"` | twice as fast (= `.fast(2)`) |
| `"<a b c>"` | one per cycle (angle = slow-append) |
| `"[a b] [c d]"` | group: 2 events per beat |
| `"~"` | rest |
| `"a!"` | hold (extend duration) |
| `"a(3,8)"` | euclidean: 3 hits in 8 steps |
| `"a.b"` | dot: extends by half |
| `"<a b>*8"` | angle + multiply |

### Tempo Guide（同上文件，原样）

- `setcpm(120)` ≈ 120 BPM quarter notes (1 cycle = 1 bar in 4/4)
- Ambient: 60-80 | House/Techno: 120-130 | Jungle/DnB: 160-174
- Film score ballad: 66-80

（重复断言，未裁决：旧模板A `SKILL.md` 给 `setcpm(N)`…`76 cpm ≈ 76 BPM in 4/4`；旧模板B 快查用 `setcpm(76)` 作电影配乐模板速度；旧模板A `strudel-pitfalls.md` §7 给换算算例。见 C-A19。）

---

## 4. Strudel REPL 会话踩坑全集（旧模板A `references/strudel-pitfalls.md` 全文）

标题行原文：`# Strudel REPL Pitfalls (discovered in session, 2026-08)`

### Fatal Errors (cause total silence or noise)

**1. Missing `$:` prefix** — Multiple top-level expressions do NOT auto-stack. Only the last one plays.
```js
// ❌ Only last voice audible
note("c4 e4 g4").s("triangle")
note("c3").s("sawtooth")

// ✅ All voices play
$: note("c4 e4 g4").s("triangle")
$: note("c3").s("sawtooth")
```
The REPL evaluates all expressions but only schedules the final one. `$:` registers each pattern with the scheduler explicitly.

**2. Non-existent function names kill the entire stack** — `.hp(9000)` does NOT exist. The correct name is `.hpf(9000)`. When a function doesn't exist, it throws a TypeError that propagates up through `stack()` and kills ALL voices, not just the one with the error. User hears: silence, or only whatever the browser's fallback produces.
Verified correct filter names: `.lpf()`, `.hpf()`, `.bpf()`
NOT: `.lp()`, `.hp()`, `.bp()`, `.cutoff()` (cutoff works but is an alias)
（→ 见 C-A01）

**3. Scale string format** — `.scale("d:major")` — colon format exists but is fragile. `.scale("D major")` — space format is the documented standard. `.scale("C minor")`, `.scale("F1:minor")` — both seen in docs. Safest: avoid scale() entirely for fixed melodies. Use `note("a4 d5 f#5")`.
When scale() fails silently, `n("4 7 9")` outputs raw MIDI numbers (4, 7, 9 = ~20-30Hz sub-bass rumble) instead of musical pitches. User hears: "only drums, everything else is noise."

### Non-Fatal but Confusing

**4. `.slow(N)` vs `.fast(N)` semantics**
- `.slow(8)` = pattern plays over 8 cycles (stretched)
- `.fast(2)` = pattern plays twice per cycle (compressed)
- Mini-notation equivalents: `"x/8"` = slow(8), `"x*2"` = fast(2)

⚠️ **slow() period vs arrange segment length**: a 16-slot melody with `.slow(4)` has period 4, so inside an 8-cycle segment it loops TWICE (28 events where 14 were intended). Before placing any `slow(N)` pattern in an `arrange` segment, compute period = slots × slow factor and confirm it divides the segment length — or deliberately choose the remainder (e.g. slow(16) in an 8-cycle segment plays exactly the first 8 slots once, a useful "plays the question and stops to nap" effect). Same family of bug as the arrange-period rule; the event-count check in the verifier is what catches it (v8: 28 events flagged → slow(4) was wrong, slow(16) intended).
（与 旧模板B 的 arrange() 双触发条同族，两边均抄：旧模板B §1.2 第一行。）

**5. Orbit sharing** — All patterns default to orbit 1. If two patterns set different `.room()` or `.roomsize()` on the same orbit, the last one wins for ALL voices on that orbit. Fix: assign different `.orbit(N)` to voices that need different reverb settings.

**6. Continuous vs event-sampled parameters** — LFO patterns like `sine.range(100, 5000)` are only sampled when a note event fires. A pad with one event per cycle gets ONE filter value per cycle, not smooth modulation. Fix: `.seg(16)` to create 16 sub-events per cycle, giving the LFO more sample points.

**7. `setcpm()` placement** — Must be called before patterns. It sets the global clock speed. 76 cpm = 76 cycles per minute. In 4/4 with `.slow(8)`, one full 8-bar phrase takes 8 cycles = ~6.3 seconds at 76 cpm.

### Documentation Access（原样）

The project migrated from GitHub (tidalcycles/strudel) to Codeberg (uzu/strudel). GitHub README just says "moved." All docs are at:
- `https://codeberg.org/uzu/strudel/raw/branch/main/website/src/pages/learn/<topic>.mdx`
- Key topics: getting-started, sounds, synths, effects, notes, tonal, time-modifiers, mini-notation, code

The technical manual (`docs/technical-manual/index.md`) self-describes as "out of date." Prefer the website learn pages as source of truth.

strudel.cc returns 403 to curl without proper headers. Use Codeberg raw URLs instead.

**gm_* sample-name verification**: before writing instrumentation with `gm_*` names, fetch `https://codeberg.org/uzu/strudel/raw/branch/main/packages/soundfonts/gm.mjs` and exact-match each candidate name. The `dev` branch path 404s — use `main`. Never write instrument names from memory (e.g. `gm_shaker` and `gm_tambourine` do NOT exist; `gm_woodblock` does).

### 旧模板A `SKILL.md` §1「The Big Three」+ Other Rules（原样补充，含 `.late()` 陷阱）

1. **`$:` prefix is mandatory for multi-voice.** Without it, only the LAST top-level expression plays. Every voice layer needs `$:` at line start.（代码块同 §4 第 1 条，注释为 `// ❌ Only the last one plays` / `// ✅ Both play simultaneously`）
2. **Function names must be exact.** A wrong function name throws an exception that kills the ENTIRE stack, not just that voice. Common traps:
   - `.hp()` — historical trap（见 C-A01）
   - `.lp()` → `.lpf()` (lowpass filter)
   - `.cutoff()` works but `.lpf()` is the canonical name in docs
   - ⚠️ Headless testing: bare `note("c4 d4")` in Node does NOT parse mini-notation ("cannot parse as numeral") — use `note(mini("c4 d4"))` from `@strudel/mini`.
   - ⚠️ `.late(n)` semantics depend on chain position: at the END of the chain (`.s().gain().room().late(0.25)`) = pure time shift; at the START = original + delayed overlay (events double). For echoes use explicit `stack()` of multiple lines with chain-end `.late()`.
3. **Prefer explicit note names over scale-dependent patterns.** `note("a4 d5 f#5")` is unambiguous. `n("4 7 9").scale("d:major")` depends on scale parsing working correctly — if the scale string format is wrong, you get raw MIDI numbers (20Hz rumble) instead of music. Use scale-based patterns only when you need transposition/modulation.

Other Rules（旧模板A `SKILL.md`，原样）：
- `setcpm(N)` sets tempo (cycles per minute). 76 cpm ≈ 76 BPM in 4/4.
- Double quotes `"..."` = mini-notation (parsed as pattern). Single quotes `'...'` = plain string (NOT parsed). Backticks = multiline.
- `.slow(N)` stretches over N cycles. `.fast(N)` compresses.
- `.legato(N)` extends note duration by factor N (>1 = overlapping).
- `.room(amount)` = reverb send. `.roomsize(N)` = reverb space size.
- `.delay(amount)` + `.delaytime(seconds)` for echo.
- `.bank("RolandTR909")` for drum samples (bd, sd, hh, cp, etc.)
- `.degradeBy(0.3)` randomly removes 30% of events (organic feel)（⚠️ 13 册 A11：和弦/进行层禁用，只用于单音旋律碎片）。
- `.someCyclesBy(prob, fn)` applies fn to some cycles (evolution).
- `.sometimesBy(prob, fn)` applies fn to some events within a cycle.

Documentation Source（旧模板A `SKILL.md`，原样）：Official docs live at `codeberg.org/uzu/strudel` (migrated from GitHub). Website pages: `website/src/pages/learn/*.mdx` Key pages: synths.mdx, effects.mdx, notes.mdx, tonal.mdx, time-modifiers.mdx, mini-notation.mdx Raw access: `https://codeberg.org/uzu/strudel/raw/branch/main/website/src/pages/learn/<page>.mdx`
> When unsure about API, FETCH THE DOCS. Don't guess from memory. The project iterates fast and function signatures change.

---

## 5. mido 多轨 MIDI 生成

### 5.1 旧模板B `SKILL.md` §2「Setup」+「Architecture Pattern: TrackBuilder」（原样）

```powershell
pip install mido
```

> Use a helper class that collects events with absolute beat positions,
> then converts to delta-time MIDI tracks. See `templates/programmatic__midi_theme_generator.py`
> for the full working implementation.

Key design decisions:
- **Absolute beat positioning** → sort at build time → convert to deltas
- **Event ordering key**: (tick, priority) where note_on=0, CC=1, note_off=2
  This prevents CCs from landing after their note or note_off before note_on
- **Separate channels per instrument** (0-15), one track per instrument

### 5.2 旧模板B `SKILL.md` §2「Expression / Humanization (what makes it "not a typewriter")」全表（原样）

| Technique | Implementation | Effect |
|---|---|---|
| Sustain pedal | CC64 on/off at harmony changes | Piano notes ring and connect |
| Velocity contour | Array of multipliers per phrase position (start→peak→end) | Musical phrasing, not flat |
| Timing humanize | `lag = 0.02 + random.uniform(-0.006, 0.010)` per note | Slight "behind the beat" feel |
| String expression | CC11 swells (72→90→96→84 per chord) | Breathing, not static pad |
| Volume fade | CC7 gradual decrease in outro | Natural diminuendo |
| Ritardando | `set_tempo` events with decreasing BPM | Slowing down at the end |
| Staggered entry | Chord notes offset by 0.03-0.05 beats each | Avoids "block" sound |

### 5.3 旧模板A `SKILL.md` §2「Multi-track structure」+「Key patterns」（原样）

```
pip install mido
```

- Track 0: Meta (tempo, time signature, end_of_track)
- Track 1+: One per voice (melody, chords, bass, arp)
- Each track: MetaMessage('track_name') → Message('program_change') → note events
- （模板注）`See templates/algorithmic__generate_theme_midi.py for a complete working example.` / 头注：`Proven working with mido 1.3.3 + Python 3.13.`

```python
import mido
from mido import MidiFile, MidiTrack, Message, MetaMessage

mid = MidiFile(ticks_per_beat=480)
TEMPO = mido.bpm2tempo(76)

# Note name → MIDI number
def note_to_midi(name):  # "f#4" → 66
    notes = {'c':0,'d':2,'e':4,'f':5,'g':7,'a':9,'b':11}
    sharp = '#' in name
    base = name[0]
    octave = int(name[-1])
    return notes[base] + (1 if sharp else 0) + (octave + 1) * 12
```

【冲突待裁决 C-A13】三套音名→MIDI 实现互不兼容（详见 E2-script-inventory §6.1）：旧模板A `SKILL.md` 的 `note_to_midi` 只识别 `#`、八度取 `name[-1]`；旧模板B `n2m` 支持 `#`/`b` 并带 `rest[1:].lstrip('-').isdigit()` 护栏、可处理 `'~'`/`'-'`；旧模板A `note_name_to_midi` 用 `'b' in name and name[0] != 'b'` 判降号、八度取 `name[2:]`/`name[1:]`。三份代码谁为准未定。

### 5.4 旧模板B `SKILL.md` §2「Structure Template (film-score form)」（原样）

```
Intro (4-8 bars)    — sparse, establish key/mood
Theme A (8 bars)    — full melody statement
Bridge (4 bars)     — contrast: different instrument, thinner texture
Theme B (8 bars)    — variation: octave shift, denser accompaniment
Development (8 bars)— harmonic exploration, tension, tremolo
Climax (8 bars)     — full forces, melody doubled at octave
Outro (4 bars)      — ritardando + diminuendo, solo instrument farewell
```

### 5.5 旧模板B `SKILL.md` §7 步骤 1 的 MIDI 解析 CLI（原样，脚本全量事实见 E2-script-inventory）

> 1. **Parse** — `scripts/programmatic__midi_to_notetable.py <file.mid> --parsons` → readable
>    note table (start/dur/pitch/velocity), tempo, program, Parsons contour code.
>    Never guess from filename/file size.

---

## 6. GM 音色程序号表（全表并录，两技能各一张，逐行保留）

### 6.1 旧模板B `SKILL.md` §2「GM Program Numbers (useful subset)」

| # | Instrument | Use for |
|---|---|---|
| 0 | Acoustic Grand Piano | Melody, arpeggios |
| 8 | Celesta | Music-box / sparkle arpeggios |
| 9 | Glockenspiel | Light metallic accents |
| 11 | Vibraphone | Dreamy melody (but can sound cheap) |
| 32 | Acoustic Bass | Bass line |
| 48 | String Ensemble 1 | Pad / harmony |
| 60 | French Horn | Warm sustained pad |
| 68 | Oboe | Countermelody / pastoral |

### 6.2 旧模板A `SKILL.md` §2「GM Program numbers for common game-music voices」

| Program | Name | Use |
|---------|------|-----|
| 0 | Acoustic Grand Piano | Melody, chords |
| 9 | Glockenspiel | Music box, sparkle |
| 11 | Vibraphone | Celesta-like melody |
| 14 | Tubular Bells | Coronation / bell accents |
| 32 | Acoustic Bass | Bass line |
| 40 | Violin | Solo melodic fragments |
| 42 | Cello | Warm mid-low melody |
| 43 | Contrabass | Deep bass foundation |
| 44 | Tremolo Strings | Tension build |
| 45 | Pizzicato Strings | Light variation texture |
| 46 | Orchestral Harp | Arpeggios |
| 47 | Timpani | Percussive punctuation (keep to tonic/dominant pitches — classical convention) |
| 48 | String Ensemble 1 | Pad, sustained chords |
| 49 | String Ensemble 2 | Darker pads (intros) |
| 52 | Choir Aahs | Sacred/coronation pads |
| 56 | Trumpet | Climax octave doubling |
| 60 | French Horn | Pedal tones, heroic statements |
| 68 | Oboe | Lament / counter-melody |
| 73 | Flute | Airy melody |
| 80 | Square Lead | Retro/chiptune |
| 24/25 | Acoustic Guitar nylon/steel | Village/folk strum & arpeggio |
| 70/71 | Bassoon / Clarinet | Comedic bass walk / folk lead |
| 12 | Marimba | Lazy afternoon color |
| 79 | Ocarina | Pastoral, dozing melody |
| 105/110 | Banjo / Fiddle | Rural banter, market bustle |
| 115 | Woodblock | Playful "rooster/door" punctuation |

表下原样注记：

> (Rows 14–68 verified in a 16-track orchestral render; folk rows 12–115 verified
> in a rural daily-life render, both 2026-08. Non-overlapping
> instrument pairs may share one channel with mid-track `program_change` — e.g.
> glockenspiel↔tubular bells — to stay within 16 channels.)

【冲突待裁决 C-A12】music-box/sparkle 音色归属：旧模板B 把 `8 Celesta` 标为 "Music-box / sparkle arpeggios"、`9 Glockenspiel` 标为 "Light metallic accents"；旧模板A 表无 program 8，把 `9 Glockenspiel` 标为 "Music box, sparkle"、`11 Vibraphone` 标为 "Celesta-like melody"。同一音色用途挂到不同程序号。

（重复断言，未裁决：program 0/32/48/60/68 两表均有，用途措辞不同 —— 旧模板B "Melody, arpeggios"/"Bass line"/"Pad / harmony"/"Warm sustained pad"/"Countermelody / pastoral" vs 旧模板A "Melody, chords"/"Bass line"/"Pad, sustained chords"/"Pedal tones, heroic statements"/"Lament / counter-melody"。）
（旧模板A 独有且 旧模板B 无对应：program 14/40/42/43/44/45/46/47/49/52/56/73/80/24/25/70/71/12/79/105/110/115，以及 Timpani 的"只用主属音"古典惯例约束、非同域乐器对可共用一个 channel 的中轨 `program_change` 技巧。）

---

## 7. FluidSynth 渲染

### 7.1 Setup（两个版本并录，命令原样）

旧模板B `SKILL.md` §3「Setup (Windows）」：

```powershell
# Download FluidSynth binary from GitHub releases
# https://github.com/FluidSynth/fluidsynth/releases
# Extract to tools/fluidsynth/bin/fluidsynth.exe

# Download SoundFont (MuseScore General, 215MB, good quality)
curl.exe -sL -o "GM.sf2" "https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2" -H "User-Agent: Mozilla/5.0"
```

旧模板A `SKILL.md` §3「Setup (Windows)」：

```powershell
# Download FluidSynth binary from GitHub releases
curl.exe -sL -o fluidsynth.zip "https://github.com/FluidSynth/fluidsynth/releases/download/v2.4.3/fluidsynth-2.4.3-win10-x64.zip"
Expand-Archive fluidsynth.zip -DestinationPath fluidsynth

# Download SoundFont (MuseScore General — 215MB, high quality)
curl.exe -sL -o GM.sf2 "https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2"
```

【冲突待裁决 C-A09】FluidSynth 二进制获取：旧模板B 只给 releases 页面 URL + "Extract to tools/fluidsynth/bin/fluidsynth.exe"；旧模板A 给固定版本直链 `v2.4.3/fluidsynth-2.4.3-win10-x64.zip` + `Expand-Archive ... -DestinationPath fluidsynth`。
【冲突待裁决 C-A10】下载 SoundFont 是否必须带 `-H "User-Agent: Mozilla/5.0"`：旧模板B 带，旧模板A 不带。两处 URL 相同。

### 7.2 Render Command 与 flags（两版并录）

旧模板B `SKILL.md` §3「Render Command」：

```powershell
cmd.exe /c "fluidsynth.exe -ni --reverb --chorus -g 3.5 GM.sf2 input.mid -F output.wav -r 44100"
```

| Flag | Purpose |
|---|---|
| `-ni` | No interactive mode, render and exit |
| `--reverb --chorus` | Enable built-in FX (critical — without these it's bone dry) |
| `-g 3.5` | Gain multiplier (default is VERY quiet; 3-4x is typical) |
| `-r 44100` | Sample rate |

> **PowerShell pitfall**: Don't use `& "path\fluidsynth.exe"` — the `&` gets
> misinterpreted. Use `cmd.exe /c "..."` wrapper instead.

旧模板A `SKILL.md` §3「Render」：

```powershell
& fluidsynth\bin\fluidsynth.exe -ni GM.sf2 input.mid -F output.wav -r 44100
```

> Flags: `-n` = no audio device (file only), `-i` = no interactive shell.

【冲突待裁决 C-A03】调用方式直接矛盾：旧模板B 明令"不要用 `& "path\fluidsynth.exe"`，改用 `cmd.exe /c "..."` 包裹"；旧模板A 的渲染命令正是 `& fluidsynth\bin\fluidsynth.exe ...`。
【冲突待裁决 C-A04】`--reverb --chorus`：旧模板B 标为 "critical — without these it's bone dry"，旧模板A 渲染命令完全没有这两个参数。
（另：`-n`/`-i` 语义解释不一致 —— 旧模板B 把 `-ni` 整体解释为 "No interactive mode, render and exit"，旧模板A 拆成 `-n` = no audio device、`-i` = no interactive shell。）

### 7.3 增益与削波（两条互相覆盖的断言）

- 旧模板B `SKILL.md` Pitfalls Summary：`FluidSynth default gain is nearly inaudible → always use -g 3.0 or higher`
- 旧模板A `SKILL.md` §3「Pitfall: `-g` gain and clipping」：

```
### Pitfall: `-g` gain and clipping
`-g 3.5` (old guidance) clips full-orchestra tutti passages to 100%.
Use `-g 2.0-2.5` and let loudnorm handle final loudness.
```

【裁决→ 13 册 B1】`-g` 取值：默认 2.0–2.5 保守带；"3.5 必削波"为厚织体经验值非定律（本批实测轻织体 -g 3.5 峰值 0.943 未削波），一律以 wav_health 终检为准。（原始登记：旧模板B `3.5`/typical 3-4x vs 旧模板A `2.0-2.5`；probe_register_floor 硬编码 `-g 2.2` 落 旧模板A 带内，见 §9.5。）

### 7.4 SoundFont 质量层级（两套表并录，数字原样）

旧模板B `SKILL.md`「SoundFont Tier List (free, verified 2026-08)」：

| SF2 | Source | Notes |
|---|---|---|
| MuseScore General (205MB) | osuosl.org (above) | Baseline; choir patch 52/53 sounds synth-organ-like |
| FluidR3_GM (141MB) | Debian repo deb (deb.debian.org/debian/pool/main/f/fluid-soundfont/), unpack with Python ar+tarfile | Slightly below MuseScore General in user A/B |
| GeneralUser GS (30.8MB) | **作者官方页 schristiancollins.com/generaluser**（不给第三方 raw 直链，13 册 C2） | Smallest, weakest of the three |
| SGM-V2.01 | （存在性事实记录；**授权一手出处查无，本技能不教下载/分发**，见 13 册 C1） | ⚠️ 主观听感：前身笔记评其合唱/管弦采样**较强**（非客观分级；13 册 B8）；分卷/多 sf2 同载机制注记保留 |

旧模板A `SKILL.md`「SoundFont quality tiers」：

- **MuseScore General** (215MB) — best free option（**指 MIT 授权下的首选**；听感维度见 §7.4，⚠️ 13 册 B8）, multi-layer samples
- **FluidR3_GM** (148MB) — classic, slightly older samples
- **GeneralUser GS** (30MB) — lightweight, decent for prototyping
- **TinyGM** (<5MB) — emergency only, sounds like 1998

**MIT 再分发署名义务（保留声明）**：MuseScore General © Frank Wen / MuseScore；FluidR3_GM © Michael Cowgill；GeneralUser GS © S. Christian Collins（freeware 非 MIT，条款以作者页为准）。本仓不携带任何 .sf2 实体，只教取源与校验。

【裁决见册末→ 13 册】以下 C-A05…C-A08 为原始登记文本（保留作裁决依据）：体积 205/215/141/148 系 MiB/MB 与四舍五入混用，唯一事实源见 13 册 B5（GM.sf2 = 215,614,036 B ≈ 206 MiB）；"最佳免费"按 13 册 B8（MuseScore General 首选，SGM 评价降 ⚠️）。
【冲突待裁决 C-A05】MuseScore General 体积：旧模板B tier 表 205MB / 旧模板B Setup 注释 215MB / 旧模板A Setup 注释 215MB / 旧模板A tiers 215MB；另 旧模板B `references/soundfont-register-floors.md` 的可用音域表标注为 MuseScore General 实测，旧模板A `workspace-asset-cleanup.md` 记"真音源只有 tools/GM.sf2（205MB）"。
【冲突待裁决 C-A06】FluidR3_GM 体积 141MB（旧模板B）vs 148MB（旧模板A）。
【冲突待裁决 C-A07】GeneralUser GS 体积 30.8MB（旧模板B）vs 30MB（旧模板A）。
【冲突待裁决 C-A08】"最佳免费 SoundFont"结论：旧模板A 判 MuseScore General = "best free option"；旧模板B 判 SGM-V2.01 = "**Strongest free SF2 candidate**"、把 MuseScore General 降为 "Baseline"，并记 FluidR3_GM "Slightly below MuseScore General in user A/B"、GeneralUser GS "Smallest, weakest of the three"。TinyGM 一档仅 旧模板A 有，旧模板B 未提。
SGM-V2.01 三卷分包 / 多 sf2 同载 / `tar.exe -xzf` / Debian deb 用 Python `ar+tarfile` 解包等事实仅 旧模板B 有。

### 7.5 下载源陷阱（两版并录）

旧模板B `SKILL.md` §3：

> **SoundFont download pitfall**: Many URLs (google-code-archive, keymusician S3,
> GitHub musescore releases) return tiny error pages (300-800 bytes) instead of
> the actual file. Always verify file size > 10MB. The osuosl.org mirror works.

旧模板A `SKILL.md` §3「Pitfall: SoundFont download sources」：

> Many URLs return error pages (a few hundred bytes) instead of the actual file.
> ALWAYS verify file size after download. A real GM SoundFont is >20MB.
> Working source (verified 2026): `https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2`

【冲突待裁决 C-A14】下载后体积阈值：旧模板B "> 10MB" vs 旧模板A ">20MB"（真 GM 音源判据）。
（旧模板B 独有的具体坏源名单：google-code-archive、keymusician S3、GitHub musescore releases；并指出 osuosl.org 是 **mirror**。）

### 7.6 0 字节 SoundFont → 静默 WAV（旧模板A `SKILL.md`，原样全文）

> ### Pitfall: 0-byte SoundFont → silent WAV with exit code 0
> FluidSynth does NOT fail loudly on a corrupt/empty .sf2 — it renders a
> full-length WAV of pure silence and returns 0. Diagnosis when a render
> sounds dead:
> 1. Check every .sf2 file size (`Get-ChildItem *.sf2` — anything <1MB is suspect)
> 2. Render a one-note test MIDI (middle C, program 0, 1 bar) against the same
>    .sf2 + flags — if silent, the font/environment is broken; if it sounds,
>    the problem is in your MIDI structure
> 3. Do NOT debug your MIDI first — isolate the environment first

（与 §7.5 的阈值并列时注意：此处"<1MB is suspect"是第三档判据。）

### 7.7 母带化 loudnorm 与 WAV 健康检查（旧模板A `SKILL.md`「Mastering step (required for production WAV)」原样全文）

> FluidSynth output peaks easily clip on full-ensemble passages. Do NOT fix
> by lowering `-g` globally (crushes quiet-section dynamics). Instead:

```powershell
# EBU R128 loudness normalize: peaks capped, loudness unified
# ⚠️ 写入护栏（13 册 D 组前置纪律）：先判输出文件是否已存在，存在则换名或备份；
#    禁用裸 -y 直接写 master/final 等通用名到任何"非自己新建的输出目录"；cwd 必须是资产根 output/ 类目录。
ffmpeg -y -i raw.wav -af "loudnorm=I=-16:TP=-1.5:LRA=11" master.wav
# ⚠️ loudnorm 内部升采样 192kHz（官方文档 dynamic 模式原句，✅）— 交付前重采样：
ffmpeg -y -i master.wav -ar 44100 final.wav
```

**成品 → 游戏内格式转码（✅ 2026-09-21 本批实测命令，补原断链）**：

```powershell
# 桌面发布工程惯例选 ogg（非官方推荐口径，选型依据见 09 册 §1）；输出前同样先判存在：
ffmpeg -hide_banner -i final.wav -c:a libvorbis -q:a 6 "$(曲名).ogg"
# 需要体积更小/新设备： -c:a libopus -b:a 192k "$(曲名).opus"
# 验收：转码后时长与 final.wav 一致（渲染尾差异按 13 册 B7 以实测为准），再入 game/audio/ 走 renpy-assets 归位
```

> Health-check the result: peak <90%, RMS 10-15%, per-10s energy curve should
> match the narrative arc (intro low → climax peak → collapse trough → outro fade).
> Python 3.13+ removed `audioop` — parse 16-bit PCM with
> `struct.unpack(f"<{len(data)//2}h", data)` instead.

旧模板B 侧对应事实（`SKILL.md` Whisper-velocity 条内，原样）：`The mastering loudnorm step **hides this** (it pulls average loudness back up), so the real energy deficit is only visible on the **pre-master raw FluidSynth WAV**` … `After the fix, re-check raw-wave peak/energy, not just post-master LUFS.`；
旧模板B「Soundfont A/B Evaluation Method」第 3 步：`loudnorm both to -16 LUFS / TP=-1.5`（与 旧模板A 的 `I=-16:TP=-1.5:LRA=11` 数值一致，未冲突）。

### 7.8 Soundfont A/B 评估方法（旧模板B `SKILL.md`，原样全文，"battle-tested 2026-08"）

> When the user asks "is X better" about any sound source, don't answer from
> memory — render the evidence:
>
> 1. Fixed test MIDI (same score for both candidates — e.g. a choir test:
>    dual-channel Aahs/Oohs, C–Am–F–G crescendo, slow tempo)
> 2. Render each candidate with **identical FluidSynth params** (same reverb
>    room-size/damp/width/level, same gain) → only the soundfont differs
> 3. loudnorm both to -16 LUFS / TP=-1.5
> 4. `audio_analyzer compare` for objective deltas — what to look for:
>    upper-mid (2–4kHz) reduction = less harshness; stereo width up = more
>    space; low-band energy up = more body; LRA up = more dynamics
> 5. Deliver BOTH wavs with timestamped listening cues ("at 0:16 notice...")
> 6. User's ears decide — never pre-judge the verdict, even with prior A/B
>    history on other candidates

### 7.9 合唱音源阶梯与 pedalboard（旧模板B `SKILL.md`，原样全文）

> **Choir specifically** — free-source ladder (2026-08, verified):
> GM.sf2 patch 52/53 (synth-organ floor) → GeneralUser GS（作者页取，13 册 C2）
> → **Decent Sampler (free plugin) + Pianobook community libraries** (free absolute
> ceiling: real samples with breath/velocity layers; user must register with own
> email to download libs, agent cannot do it). Note: BBCSO Discover has **no choir
> section** — don't install it for choir. Set expectations: free choir can carry
> atmosphere/emotion but close listening reveals sample looping.

> **pedalboard** (`pip install pedalboard`) = Python VST host, headless. Enables a
> future render branch for VST instruments (Decent Sampler VST3, LABS, BBCSO) fed
> MIDI directly from Python — no DAW needed. Installed state may vary per machine;
> re-install if missing.

（来自外部技能调研文件、与渲染分支有关的一句原样带出：`Steal the METHOD ("measured → what it typically means → creative call stays yours"); runs macOS-only, won't run here` —— 详见 E2-leitmotif §5。）

---

## 8. 质量天花板 / 诚实定位（两表并录）

旧模板B `SKILL.md` §4「Quality Ceiling (Honest Assessment)」：

| Level | Tool | Quality |
|---|---|---|
| Prototype | Strudel synth waveforms | "Electronic demo" — useful for melody/rhythm validation only |
| Demo | FluidSynth + MuseScore General SF2 | "Sounds like a real piece" but sampled, no articulation nuance |
| Production | DAW + Spitfire LABS / CSS / BBC SO | Film-score quality (free tier: LABS Soft Piano + Strings) |
| Professional | Real recording / NotePerformer / Dorico | Indistinguishable from human performance |

> The MIDI file is the portable artifact — it works at any level above.
> Always deliver the .mid alongside the .wav so the user can upgrade rendering later.

旧模板A `SKILL.md` §5「Honest Positioning (tell the user)」：

| Tool | Good for | NOT good for |
|------|----------|--------------|
| Strudel | Melody/rhythm prototyping, live performance, pattern exploration | Production audio, orchestral timbres, linear song structure |
| mido + FluidSynth | Quick MIDI→audio rendering, automated pipelines | Expressive performance (no human dynamics) |
| Suno | Full production tracks with vocals, genre-accurate sound | Precise melodic control, leitmotif consistency across tracks |
| DAW + VST | Final production quality, expressive control | Speed of iteration, requires setup |

（重复断言，未裁决：旧模板B"Prototype/Demo/Production/Professional"四级 vs 旧模板A"按工具列优缺点"的二维表；两者对 Strudel 上限与 FluidSynth 表现力的判断一致，但 旧模板B 有"free tier: LABS Soft Piano + Strings"与 NotePerformer/Dorico 顶层，旧模板A 有 Suno 行且把 DAW+VST 列为最终质量。）

---

## 9. 低音寄存器空洞与探针方法（旧模板B `references/soundfont-register-floors.md` 全文）

标题原文：`# SoundFont Register Floors (low-register "puff/fart" distortion)`

### 9.1 「Probe method: multi-track probes are UNRELIABLE（✅ verified 2026-08, cun series）」原样

> A register probe that gives each instrument its **own MIDI track** and relies on
> FluidSynth to merge them produces a **program_change timing race**: the same note
> can read "dead" in one run and "alive" in the next (nylon/harp/piano holes appeared
> and vanished across two runs in the cun-chenshi/duian session). Contradictory probe
> results = probe bug, not soundfont behavior.

> **Reliable pattern (use this):** ONE track, ALL events (program_change + note_on/off)
> sorted by absolute tick in strict time order, no overlap; each instrument's
> program_change placed immediately before its first note; ≥0.35s gap between notes.
> Measure RMS in a 0.5s window starting 0.12–0.15s into each note (skips attack/release
> edges); threshold ~0.4% RMS = audible. Working scripts: `<资产根>\workspace-temp\probe_range3..6.py`.

### 9.2 Verified-usable register table（MuseScore General, reliable method, 2026-08）全表原样

| Instrument | Verified usable | Notes |
|---|---|---|
| gm_viola | c4–g5 (g3,a3 also ok) | solid through melody register |
| gm_cello | d4–g5 | c3–e4 = puff/dead zone |
| gm_acoustic_guitar_nylon | a2–b3, e4, g3/g4, f2–f4 | a3–d3 thin but ok; avoid sustained low drones |
| gm_orchestral_harp | a2–a5 | c6/e6 weak/dead — keep water arpeggios ≤ a5 |
| gm_piano | d3–d6 | full range solid |
| gm_koto | d2, c3–g3, c4–g4, a4, c5–f5 | d3/a3 thin spots exist but usable |
| gm_kalimba | d5–g6 | perfect for distant wind-chime |
| gm_tubular_bells | c4–a5 | earlier "holes at e4/f4/a4/c5" were buggy-probe artifacts; reliable probe says ok |
| gm_glockenspiel | a5–g6 | g5 "dead" was a buggy-probe artifact; reliable probe: a5+ solid |
| gm_pizzicato_strings | d3–c4, a4–e5 | d3 ok in reliable probe |
| gm_string_ensemble_2 | d3–f4 (pad register) | solid |

> Re-measure before using notes outside these ranges.

### 9.3 「The failure class」原样

> Writing basslines **below a SoundFont patch's lowest real sample** makes FluidSynth
> pitch-shift the lowest available sample downward. The stretched sample loses its
> fundamental; each attack collapses into a dull, airy **"puff"/"fart" thump** instead
> of a pitched bass note. On an eighth-note bassline this reads as a rhythmic
> "puff-puff-puff-puff" threaded through the whole track — and because the symptom is
> timbral, the listener often blames whatever instrument they *associate* with that
> sound (e.g. a previously banned bassoon) even when that instrument is provably absent.

> Grading key: ✅ verified this session · ⚠️ asserted but needs re-measurement · method ✅.

### 9.4 「Diagnosis recipe (verified ✅, 2026-08-23)」原样

1. **Confirm the blamed instrument is actually absent** — run the track's validator
   (banned-instrument check). Do not argue "impossible"; confirm, then keep digging.
2. **Score forensics BEFORE audio forensics** — grep every score for low bass note
   names and diff complained-tracks vs clean-tracks:
   ```
   regex: \b([a-g][#b]?1)\b        # finds C1..B1 bass notes
   ```
   In the 2026-08-23 case the 5 complained tracks all had basslines at **c#1–g1**
   played by `gm_cello` / `gm_pizzicato_strings`; the two clean control tracks used
   only **g1/a1** and mostly pizzicato. That single diff localized the cause — no
   spectrogram needed.
3. **Why energy scans miss it** — the puff sits in the same band as a normal bass
   note, so broadband low-frequency burst scanners (`scan_low_bursts`-style) report
   nothing. The tell is the *missing fundamental*, not excess energy.
4. **Confirm with a per-instrument register probe** (below), then fix.

### 9.5 「Per-instrument register probe (method ✅, floors ⚠e)」原样

> Render a chromatic scale **one instrument at a time** (multi-instrument renders
> cross-contaminate and are uninterpretable — the first combined 5-instrument probe in
> this session was unusable). Per note compute
> `fundamental_ratio = energy(f0±8%) / energy(20Hz..1kHz)`:
> `<0.10` = fundamental gone = puff zone · `<0.20` = weak · `≥0.20` = usable.

> Ready-made script: `scripts/programmatic__probe_register_floor.py` (one render per instrument,
> prints per-pitch table + clean floor).

**⚠️ Clean-floor table — guidance pending re-measurement.** The confirmatory probe run
that would have produced these exact numbers was interrupted before printing, so treat
the values as a starting hypothesis, re-run the script, and only then trust them:

| Instrument | Asserted clean floor | Status |
|---|---|---|
| gm_cello | ~A1 (55 Hz); below = puff | ⚠️ re-measure |
| gm_pizzicato_strings | ~A1; below = puff | ⚠️ re-measure |
| gm_acoustic_bass | ~E1 (41 Hz) | ⚠️ re-measure |
| gm_contrabass | ~D1–E1 usable but has holes | ⚠️ re-measure |
| gm_string_ensemble_2 | (pad; probe range) | ⚠️ re-measure |

脚本侧的同一算法（`programmatic__probe_register_floor.py` docstring，原样）：`ratio < 0.10 = fundamental missing -> unusable ("puff" zone)`、`ratio < 0.20 = weak fundamental -> suspect`、`ratio >= 0.20 -> clean enough for basslines`；静音判据 `rms < 0.004` → `SILENT`；渲染参数硬编码 `-ni -g 2.2 <sf2> <mid> -F <wav> -r 44100`；
默认探测范围 `--lo 24 --hi 48`（C1..C3）；默认乐器 `cello:42:8 pizzicato:45:9 contrabass:43:10 acoustic_bass:32:11 string_ensemble_2:49:6`。
【同技能内的口径差】§9.1「reliable pattern」要求"ONE track、≥0.35s gap、0.5s 窗、0.12–0.15s 起、~0.4% RMS"，而 `programmatic__probe_register_floor.py` 实现为"one render per instrument"、每音 0.5s、窗取 `[i*0.5+0.03, (i+1)*0.5-0.02]`、阈值 `rms < 0.004`（0.4%）——两者数值一致但轨道策略不同（脚本按乐器分次渲染，不合并多轨）。不裁决，两边抄。

### 9.6 Fix pattern（✅）与 Prevention 原样

- Move the bassline UP into the instrument's clean register, or swap to an instrument
  with a lower clean floor (e.g. `gm_acoustic_bass`).
- Touch ONLY the bass register — melody/harmony/texture stay as written.
- Re-render and have the user re-listen.

> ## Prevention
> - Default rule: do not write cello/pizzicato bass below ~A1 without probing first.
> - Optionally add a validator "bass-register audit": for each instrument assert
>   min(note) >= that instrument's known clean floor.

---

## 10. 其余已记录陷阱（全部原样带出）

### 10.1 旧模板B `SKILL.md`「Pitfalls Summary」前两条长条款（全文）

- **"Whisper-velocity syndrome": linear gain→velocity mapping makes everything sound unfinished** (diagnosed 2026-08-23 across a 50+ track library). Typical Strudel `.gain()` values (0.15–0.35) map to MIDI velocity 19–45, which selects the *weakest, muffliest sample layers* of a SoundFont — tracks sound like "unfinished demos" even when the writing is good. The mastering `loudnorm` step **hides this** (it pulls average loudness back up), so the real energy deficit is only visible on the **pre-master raw FluidSynth WAV**. Diagnosis recipe: compute avg velocity per track across the library; user-approved tracks averaged 36–46 while "thin" ones sat at 13–26. Fix without touching a single note: **piecewise velocity lift** (≤40 ×2.0, 41–70 ×1.35, >70 untouched — protects deliberate SFX/impact peaks from clipping) + lower synth gain to compensate + `--humanize` timing/velocity jitter (stability 0.00–0.07 = machine-precise also contributes to "demo feel"). After the fix, re-check raw-wave peak/energy, not just post-master LUFS.
- **Truncation blind spot in verifiers/render params**: `queryArc(0, total)` only returns events inside [0,total), so a verifier CANNOT detect content that continues past `total` — a stale `--cycles` silently chops the tail. ⚠️ Do NOT detect truncation by querying `total+extra` and counting events with begin ≥ total: arrange() loops infinitely, so out-of-range events are ALWAYS loop repeats — that check false-positives on every track (tried and disproved 2026-08-23). Also disproved the same session: fixed-window signature comparison (phase-shifted alternating basslines misfire) and full-field signature comparison (time-varying `saw.range`/`isaw` controls take absolute-time values, so loop segments always differ). **The ONLY reliable check: assert passed total ≡ sum of arrange() segment lengths parsed from the score source.** Likewise never trust a hand-maintained cpm/cycles table: **parse setcpm() and arrange() segment lengths from the score source itself** (one library had 8 stale entries, several with wrong cpm = wrong tempo entirely). Working implementation: `checkTruncation(srcPath, total, check)` in the project's `verify/lib.mjs`.
- **Low basslines below the patch's clean register = rhythmic "puff/fart" distortion** — stretched samples lose their fundamental, so each attack becomes a dull thump that follows the bassline's rhythm through the whole track. Don't write cello/pizz bass below ~A1 without probing first. Diagnose by score forensics (grep `\b([a-g][#b]?1)\b`, diff complained vs clean tracks) + a per-instrument chromatic probe (`scripts/programmatic__probe_register_floor.py`). Full recipe + measured-floor table (⚠️ re-measure before trusting): `references/soundfont-register-floors.md`
- FluidSynth default gain is nearly inaudible → always use `-g 3.0` or higher
- Without `--reverb --chorus`, output is completely dry and "typewriter-like"
- MIDI velocity 85 constant = robotic → use contour arrays + random jitter
- No sustain pedal on piano = staccato mess → CC64 at every harmony change
- `end_of_track` must be AFTER the last note's full duration + decay time
- Don't call the same section-building function twice on the same beat range (doubles events, causes CC conflicts)
- Strudel `.hp()`: corrected 2026-08 — exists in core as an alias of `.hpf()`; the older "crashes the audio graph" report was version-dependent. When in doubt use `.hpf()` (always safe). Do NOT treat `.hp()` as a forbidden call.

（交叉事实核对：旧模板A `algorithmic__generate_theme_midi.py` 的旋律轨正是硬编码 `velocity=85` 常量，与 旧模板B"MIDI velocity 85 constant = robotic"直接对撞 —— 见 C-A15。）

### 10.2 旧模板A `SKILL.md` §2「Pitfall: mido message times must be int」原样

> `Message(..., time=float)` raises "message time must be int in MIDI file"
> on save. Always `int(round(cycles * ticks_per_cycle))` before creating messages.

### 10.3 旧模板A `SKILL.md` §2 程序号表下的通道约束（原样，见 §6.2 注记）

`Non-overlapping instrument pairs may share one channel with mid-track program_change — e.g. glockenspiel↔tubular bells — to stay within 16 channels.`
`Timpani: keep to tonic/dominant pitches — classical convention`

### 10.4 Parsons/解析侧的一条完整性事实（旧模板B `references/melody-intake-and-originality.md` §1，与 MIDI 解析有关，原样）

- Track 0 is usually tempo/time-sig meta; notes live in later tracks — parse ALL tracks.
- Tempo: collect `set_tempo` (assume 500000 µs = 120 bpm if none present).
- Note pairing: note_on(vel>0) opens a voice; note_off OR note_on(vel==0) closes it.
  **Re-attack guard**: if a note_on arrives for a pitch already in `active`, close the
  old instance first — otherwise back-to-back same-pitch notes silently merge and the
  count is wrong (hum-2's final repeated c4 would have been lost).
- Beat position = cumulative ticks / ticks_per_beat.
- Also print `program_change` — reveals intended instrument (program 0 = piano).

（同族断言亦见 旧模板B `SKILL.md` §7 步骤 1；脚本实现细节见 E2-script-inventory §2。）

---

## 11. 工作区资产位置与渲染产物清理（旧模板A 侧，两处来源全文）

### 11.1 旧模板A `SKILL.md` §4b.2「工作区资产位置与清理（2026-08 迁移后现状）」原样

- 资产根：`<资产根>\`（原 `（旧机器工作区，现=资产根）strudel-themes` 只剩 tools/；README.md = 索引）
  - `scores/` 乐谱源码（4 定稿 + 6 主旋律候选 A–F + piano 候选）· `output/` 成品 WAV · `midi/` 成品 MIDI
  - `pipeline/` render_track.py + strudel_to_midi.py + check_wav.py + 4 诊断脚本（detect_clicks/locate_transients/spectrum_compare/spikiness）
  - `verify/` 无头验证（npm run test）· `tools/` fluidsynth + GM.sf2 + mcp/ · `archive/` 历史版本（处理前需用户确认）· `workspace-temp/` 中间产物
- **删"疑似重复"前先比哈希**：文件大小相同 ≠ 内容相同（archive/example-project-theme-v7-final.wav 与 output/example-project-theme-v7.wav 同 28.76MB，SHA256 完全不同 = 独立版本，差点误删）。用 `Get-FileHash` 比对后再删
- **垃圾特征速认**：`_b64_*.txt` = base64 传输碎片（`Ly8g` 开头即 `//` 注释，源文件在 scores/ 即可删，无需解码）；几字节的 .sf2 = 下载失败残留（真音源只有 tools/GM.sf2 205MB）；tools/ 里安装包 .zip = 解压完即可删
- **渲染失误特征**：WAV 大小远超正常成品（v7 正常 28MB，v7-master 125MB → 废文件）
- **workspace-temp 清理**：音频/事件 json/听诊源码可删，诊断 .py 挪 pipeline/ 保留
- **archive/ 处理前必须用户拍板**；用户回"删废文件"= 只删明确标注的废件，历史版本不碰
- ⚠️ **README 索引会滞后**：scores/ 有 A–F 六个候选，README 只列 A/B/C——清理后提醒用户同步
- 完整分类清单与命令见 `references/workspace-asset-cleanup.md`

### 11.2 旧模板A `references/workspace-asset-cleanup.md` 全文

标题：`# 音乐工作区资产清理流程（2026-08 实战）`

触发：用户说"工作区清理 / 老资产拉过来了 / 有用的留下没用的删了"。
目标：分类 → 删垃圾 → 保留交付物 → 争议项用户拍板。

**分类清单（<资产根> 2026-08 实测）**

| 目录/文件 | 判定 | 处置 |
|---|---|---|
| `scores/*.js` | 乐谱源码（4 定稿 + 6 候选 A–F + piano） | 全留 |
| `output/*.wav` | 成品/候选音频 | 留成品与候选；听诊实验 wav 删 |
| `midi/*.mid` | 成品 MIDI | 同上 |
| `pipeline/*.py` | 管线脚本 | 全留 |
| `verify/` | 验证器 + node_modules | 全留（node_modules 可再生，但留着省得重装 @strudel/core 后重打 SalatRepl patch） |
| `tools/` | fluidsynth + GM.sf2 + mcp/ | 全留；安装包 .zip 删 |
| `archive/` | 历史版本 | JS/脚本留；历史 WAV 用户拍板 |
| `workspace-temp/` | 中间产物 | 音频/json/听诊源码删；诊断 .py 挪 pipeline/ |
| 根目录 `_b64_*.txt` | 传输碎片 | 确认源文件在 scores/ 后删 |

**垃圾特征速认**
- `_b64_*.txt`：base64 编码的源码副本（4KB/8KB 分片）。`Ly8g` 开头 = `//` 注释。
  解码报错（非标准 base64）也正常——不看内容，确认同名源文件在 scores/ 即可删。
  2026-08 实例：碎片内容 = example-project-theme-v7.js 的编码副本，正本 12KB 完好。
- 几字节的 .sf2：下载失败残留，不是音源备份（archive 里曾有三个 9B~813B 的空壳）。
  真音源只有 tools/GM.sf2（205MB）。
- tools/ 里的安装包 .zip：解压完成即可删（fluidsynth.zip 6.6MB）。

**删"疑似重复"前必须比哈希**
同大小 ≠ 同文件。2026-08 实例：archive/example-project-theme-v7-final.wav 与
output/example-project-theme-v7.wav 都是 28.76MB，SHA256 完全不同（AFEB691C… vs A3A203F9…）
——是独立渲染版本，差点当重复删掉。

```powershell
(Get-FileHash a.wav -Algorithm SHA256).Hash -eq (Get-FileHash b.wav -Algorithm SHA256).Hash
```

渲染失误特征：文件大小远超正常成品（v7 正常 28MB，v7-master 125MB → 废，已删）。

**用户拍板模式**
- archive/ 历史 WAV 一律先列清单给用户，带建议但不擅动（README 铁律：处理前需用户确认）。
- 用户回"删废文件" = 只删我明确标注的废件，历史版本不碰（v2/v3/v4 保留，仅删 v7-master）。

**⚠️ README 索引会滞后**
2026-08 发现：scores/ 有 A–F 六个主旋律候选（d-xinya / e-chuangwai / f-motianlun 后补），
README 只列 A/B/C。清理完提醒用户同步索引，或直接顺手更新。

**传输/迁移场景注意**
- 迁移后 D 盘原目录可能只剩 tools/——对比两侧顶层结构确认"拉过来了"的范围。
- 清点用 PowerShell：`Get-ChildItem -Directory | ForEach-Object { 文件数+总大小 }`，
  一眼看出哪个目录异常（如 verify/ 971 文件 = node_modules 混入）。

---

## 12. 【冲突已按裁决表处理→见册末】汇总（本文件条目）

| 编号 | 冲突/重复主题 | 甲说 | 乙说 | 出处 |
|---|---|---|---|---|
| C-A01 | `.hp()` 是否存在 | 已验证为 `.hpf()` 别名（2026-08 更正） | 不存在、会崩；同文件快查注释又写 "NOT .hp!" | 旧模板B SKILL ×3 / 旧模板B strudel-api-verified / 旧模板A SKILL / 旧模板A strudel-pitfalls |
| C-A02 | FluidSynth `-g` 取值 | `-g 3.5`，typical 3-4x，下限 3.0 | `-g 3.5` 会削波，用 2.0-2.5 | 旧模板B SKILL §3+Pitfalls / 旧模板A SKILL §3 |
| C-A03 | PowerShell 调用方式 | 禁用 `& "path\fluidsynth.exe"`，须 `cmd.exe /c` | 渲染命令就是 `& fluidsynth\bin\fluidsynth.exe` | 旧模板B SKILL §3 / 旧模板A SKILL §3 |
| C-A04 | `--reverb --chorus` | critical，缺则全干 | 渲染命令未含此二参 | 旧模板B SKILL §3 / 旧模板A SKILL §3 |
| C-A05 | MuseScore General 体积 | 205MB（tier 表 / 工作区真音源） | 215MB（两份 SKILL 注释） | 旧模板B / 旧模板A |
| C-A06 | FluidR3_GM 体积 | 141MB（+Debian deb 取法） | 148MB | 旧模板B / 旧模板A |
| C-A07 | GeneralUser GS 体积 | 30.8MB | 30MB | 旧模板B / 旧模板A |
| C-A08 | 最佳免费 SoundFont | SGM-V2.01 **较强（主观听感）**、MSG 仅 baseline、无 TinyGM 档 | MSG "best free option"、另有 TinyGM 应急档 | 旧模板B / 旧模板A |
| C-A09 | FluidSynth 下载 | 只给 releases 页 URL + 目标路径 | 给 v2.4.3 win10-x64 直链 + Expand-Archive | 旧模板B / 旧模板A |
| C-A10 | curl 是否带 UA | 带 `-H "User-Agent: Mozilla/5.0"` | 不带 | 旧模板B / 旧模板A |
| C-A11 | 生产环节口径 | "without Suno/DAW"，Production=DAW+LABS/CSS/BBC SO，顶层 NotePerformer/Dorico | 理想管线含 `DAW/Suno (production)`，定位表有 Suno 行 | 旧模板B SKILL 开头+§4 / 旧模板A SKILL §5 |
| C-A12 | music-box/sparkle 挂哪个程序号 | 8=Celesta(music-box)，9=Glockenspiel(metallic accents) | 表无 8；9=Glockenspiel(music box)，11=Celesta-like | 旧模板B §2 / 旧模板A §2 |
| C-A13 | 音名→MIDI 实现 | `n2m`（支持 #/b、`~`/`-`、isdigit 护栏） | `note_to_midi`（只认 #，八度取末字符）／`note_name_to_midi`（'b' in name 判降号） | 旧模板B / 旧模板A SKILL + 旧模板A |
| C-A14 | 下载体积合格线 | >10MB（另处 <1MB suspect 见 旧模板A） | >20MB | 旧模板B §3 / 旧模板A §3 |
| C-A15 | velocity=85 常量 | 陷阱："MIDI velocity 85 常量=机器人" | 模板旋律轨正用 `velocity=85` | 旧模板B Pitfalls / 旧模板A `algorithmic__generate_theme_midi.py` |
| C-A16 | 探针轨道策略 | 必须 ONE track 合并全部事件（多轨探针不可信） | 脚本按乐器分次渲染（每乐器一次 render） | 旧模板B soundfont-register-floors §Probe / 旧模板B `programmatic__probe_register_floor.py` |
| C-A17 | 和声/织体变奏是否可用 degradeBy | `degradeBy(0.4)` 作有机感/碎片感手段 | `degradeBy` 用于和声=和声空洞，只对单声旋律安全 | 旧模板A SKILL §1 Other Rules + §4 步骤3 "straight → degraded" / 旧模板A SKILL §4 ⚠️ degradeBy 条 |
| C-A18 | `setcpm` 换算口径 | `setcpm(120) ≈ 120 BPM`，1 cycle = 1 bar(4/4)；Film score ballad 66-80 | `76 cpm ≈ 76 BPM in 4/4`；模板取 76 | 旧模板B strudel-api-verified Tempo Guide / 旧模板A SKILL+模板 |
| C-A19 | GM 表用途措辞与覆盖范围 | 8 行 subset | 26 行、含民谣/打击乐色组，多出"16 通道内共用 channel"技巧 | 旧模板B §2 / 旧模板A §2（重复断言，未裁决） |

（注：C-A17、C-A19 亦在 03-leitmotif-and-rework.md 中带出，合并时按编号去重，不重复计数。）
