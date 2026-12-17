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
