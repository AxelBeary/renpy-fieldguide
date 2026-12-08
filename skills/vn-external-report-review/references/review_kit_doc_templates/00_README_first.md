# Sea Breeze Farewell — Spanish and French review pack

Prepared {DATE} · source revision `{REV}` (game build 0.2.2). The translation
files you already have ({LANG_LIST}) come from this same revision, so
everything here lines up with them block for block.

## The work

A slice-of-life visual novel. Three summer days in a small fishing town on the
Fujian coast in southern China, beginning the afternoon of the last paper of the
gaokao — the national university entrance exam. The protagonist, an eighteen-year-old
young man, spends the holiday at the home of his best friend, whose family works in
the local fish trade. Nothing catastrophic happens. The material is conversations,
cooking, a street market, a bookshop, a cold-joke contest, a family banquet.

{NLINE} text blocks per language ({NNARR} of them narration, the rest character
lines), plus a handful of menu and on-screen strings. Utterances are short because
the text arrives in a dialogue box, one per click.

## What is in this folder

| File | What it is |
|---|---|
| `{CSV_NAME}` | The script, one row per block: scene, speaker, Chinese source, Spanish, French, block ID, and two empty columns for your notes. UTF-8, opens in Excel. |
| `{TERM_CSV_NAME}` | {NTERMS} terms with their fixed Spanish and French forms. |
| `03_style_notes_and_locked_choices.md` | The brief the translations were made to, the typography spec, and the list of things that are deliberate. **Please read this before marking anything up** — most of what would otherwise look like an error is explained there. |
| `04_punctuation_measured.md` | The punctuation actually present in each file, counted by code point by script rather than by eye. |

The CSV is a convenience copy of what is in the `.rpy` files you already have; the
block ID is the same in both. Use the **block ID** to point at a line — it is exact.
The `Source file:line` column comes from the generator's own comments and is a few
lines off in half a dozen places, so treat it as a rough location only.

## What we would most like from you

1. **Voice.** {NNAMED} named speakers, plus the cat, {NTEMP} voiceless on-screen
   names (a hawker, a stall-keeper, a server) and one voice whose name is hidden on
   purpose — each distinct in the Chinese. Does each one sound like the same person
   throughout, in each language, and does that person sound like a real Spanish /
   French speaker of that age and background?
2. **Register.** tú/usted and tu/vous distribution, how comfortably each
   translation lets a relationship move from one to the other, and the two
   parodic set-pieces (doc 03, item 7), which are meant to sound absurdly
   elevated.
3. **Translationese.** Anything that reads like a translation rather than like
   something a native speaker would have written in this situation.
4. **Jokes.** They were rewritten from scratch in each language. If a rewrite is
   merely correct and not actually funny, we would rather know.
5. **Typography.** Our spec is doc 03 section 5, and it is enforced by script, so
   a deviation is a genuine defect and cheap for us to fix.

## What is out of scope

- The Chinese source is the author's and is not open for comment here.
- Please do not edit the `.rpy` files. Report instead — we apply changes with our
  own tooling, and one wrong byte in those files stops the game from starting.
- `common.rpy` and `screens.rpy` are mostly the Ren'Py engine's stock interface
  labels; we have not asked for those to be reviewed.

## How to report

One item per line, and if possible:

- the **block ID** (or the `Source file:line` value where there is no block ID);
- which language — Spanish, French, or both;
- **hard error** (a native reader could not have written this) or **preference**
  (it is acceptable, you would have written it differently). This distinction
  matters a great deal to us;
- what is wrong, in a sentence, and your suggested wording.

Send it in whatever shape you like — notes in the CSV, a separate document, a list
in an email. The block ID is the only thing we really need in order to find the line.
