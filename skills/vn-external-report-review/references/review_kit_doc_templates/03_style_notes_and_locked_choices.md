# Style notes and locked choices — Spanish and French

Companion to the side-by-side CSV. Sections 5 and 6 are the ones that will save you
time: they cover what looks wrong but is on purpose.

## 1. Two facts that change how the text reads

**The characters are anthropomorphic animals.** This is a "furry" setting, and it is
unremarkable in-world: nobody comments on it. Species words — snow leopard, pug,
golden retriever, fishing cat, hyena, tabby cat — are literal descriptions of who is
in the room, never insults or metaphors. Xiaoye is an actual cat and behaves like one.

**It is a game, not a novel.** Text arrives in a box on screen, one utterance per
click. Expect fragments, bare ellipses, a single word as an entire line, and lines
that stop mid-sentence because the next click continues them. A block boundary is not
a sentence boundary, and nothing is "unfinished".

## 2. The brief the translators worked to

Three tiers, decided item by item, and the tier is not negotiable:

1. **Plot anchors** — personal names, place names, the exam, market vocabulary — are
   transliterated and left foreign, with no gloss and no explanation: *Lu Zhiyuan*,
   *Pingshui*, *gaokao*, *chenxu*. The reader is meant not quite to know what
   *chenxu* is the first time it appears.
2. **Decorative culture** — proverbs, dish names, weights, trade speech — is replaced
   by the functional equivalent in the target culture where one exists.
3. **Puns, jokes and memes** are always rewritten as native target-language jokes.
   Never a literal rendering plus a footnote. This is why the Spanish cold joke in
   section 6 is about Rio de Janeiro and the French one about Mont Blanc, while the
   Chinese original is about Mount Fuji.

The scale we work to is "would a native speaker have written this line this way", not
"is this an accurate rendering of the Chinese". A fluent, faithful line that carries
the smell of machine translation counts as a failure here.

## 3. Who speaks

| Name on screen | Who | Note |
|---|---|---|
| Lu Zhiyuan (also Xiao Lu, 陆同学 → "Lu") | 18, protagonist and first-person narrator | self-deprecating, a little bookish, teases and gets teased |
| Lin Chaosheng (also Chaosheng, Xiao Lin) | 18, best friend, born a few months earlier in the year | easy, warm, the one who cooks |
| Lin Bangguo — shown as "Chaosheng's father" and, in flashbacks to his own scenes, by name | the father; the family works in the fish trade | blunt, commercial, laughs loudly |
| Qiu Ping | 18, classmate | extremely terse, deadpan, a gamer; his jokes are delivered flat |
| Sun Sitong (also Xiao Sun; the uncle calls him Tongtong) | 21, the elder of the group | chatterbox, enthusiastic, the reader of the group |
| Xia Yunshu (also Xiao Xia) | 18, an old schoolmate of Lu's | bright, teases back |
| Xiaoye | the cat | |
| Wang Shuhuan | Lu's maternal uncle | |
| unnamed slots: hawker, stall-keeper, server, and one question mark | | the question mark is a device, not a gap — item 6.9 |

## 4. Language variants

- **Spanish is peninsular (Spain)**: *vosotros* forms, Peninsular vocabulary
  (*carlino*, *tortitas de carne*), no Latin American substitutions.
- **French is metropolitan French**, at the register of ordinary written spoken
  French.
- **The narrative baseline in French is the passé composé**, deliberately. The story is
  told as lived present, with no retrospective frame anywhere in the source, so a
  passé simple narrative would misstate the aspect rather than elevate the style.
  Dialogue tenses are not governed by this.

## 5. Typography

Inside the translated text (straight ASCII quotes that delimit a line in the `.rpy`
files are Ren'Py syntax, not typography — ignore those):

| | Spanish | French |
|---|---|---|
| quotation marks | « … », nested " … " | « … », with a non-breaking space inside both guillemets and before `: ; ! ?` |
| apostrophe | not used | ’ (U+2019) only; a straight ' is an error |
| ellipsis | … (U+2026), single character | … (U+2026), single character |
| inverted marks | ¿ and ¡ are required | n/a |
| book and fictional titles | italics via `{i}…{/i}` | italics via `{i}…{/i}` |

Quotes, ellipsis, apostrophe and the French spacing are enforced by script, so a
deviation is a real defect and worth reporting with its block ID.

What is actually present in these files, counted by code point rather than by eye,
is in `04_punctuation_measured.md`.

## 6. Locked on purpose — please do not propose an alternative

1. **Pinyin transliteration of names** in every language, with no gloss and no
   explanation of meaning. 陆志远 is *Lu Zhiyuan*. Nicknames keep the pinyin *Xiao*:
   *Xiao Lu*, *Xiao Xia*, *Xiao Sun*.
2. **gaokao** stays *gaokao* (Spanish *el gaokao*, French *le gaokao*) — tier-1
   anchor; a gloss would be a lecture inside a line of dialogue.
3. **chenxu** (a dialect word for market day) stays transliterated, and the characters
   gloss it in dialogue a moment later. That dialogue is the mechanism:
   `day02_morning_breakfast_a1af8820` (Spanish *en el chenxu*, French *un jour de
   chenxu*).
4. **Money is not converted.** Ten yuan stays *diez yuanes* / *dix yuan*. Prices in
   this town are a fact about the world, and a euro figure would be false.
5. **Weights are converted.** 四斤 is *dos kilos* / *deux kilos*. Currency and weight
   are treated differently on purpose: a weight is a fixed ratio, an exchange rate is
   not. The hawker's cry `day02_morning_market_b4e16716` reads "¡Peritas de montaña!
   ¡Dos kilos por diez yuanes!" for exactly that reason.
6. **Book, game and fictional titles were localised, not translated** — see
   `02_terminology_ES_FR.csv`. The French title of the joke-book in the appendix is a
   brand joke (Carambar) standing in for a Chinese one.
7. **The set pieces are pastiches and are supposed to sound ridiculous.** All of these
   are settled translations; the block IDs are so you can find them.
   - Cold-joke chain, evening of day 3: Mount Fuji → Spanish *Frío de Janeiro*
     (`day03_evening_lu_113d59dc`, `_672cce11`, `_2fdb638e`) / French *le mont Blanc*
     between *mont Rouge* and *mont Noir*. Hardest word to write → *Murciélago* (five
     vowels) / *canari* (the `i` between `c` and `a`): `day03_evening_lu_18c4723c`.
     Which animal speaks every language best → Spanish *oso hormiguero* (longest
     tongue) / French *méduse* (mother tongue — the pun works in French as it does in
     Chinese): `day03_evening_lu_0a455857`, straight-man reply `_59d0ac77`. The
     earthworm joke: `day03_evening_lu_c58a61cf`. "Why I only play on hard mode":
     `day03_evening_lu_ee945223` + `_43b0447a` — Spanish keeps the pun on *difícil*;
     French has no equivalent, so it substitutes a character joke instead.
   - The emperor-and-consort bit, `day01_afternoon_school_d563e989` and `_d9ab0d00`:
     a teenager hamming it up in period style while hot and dizzy. Spanish uses
     Golden Age court register, French uses *Sire / concubine*. The absurdity is the
     point. Note that the male protagonist takes feminine forms here (Spanish
     *vuestra humilde sierva*, French *votre humble concubine*) because the role he
     is playing is the concubine's; that is the joke, not an agreement error.
8. **The name slip in `day01_afternoon_school_08baaa48`** ("Xiao Yunshu… no, Xiao
   Xia") is the protagonist calling an old classmate by the wrong surname after a nap
   in the heat. The narration and her reply both point at it. Please do not
   normalise it.
9. **A question mark as a name** (five places, full-width ？) is the author hiding an
   identity for one beat before revealing it. It is a name slot, not a sentence: no
   inverted ¿ in Spanish, no added space in French, and its odd look is the effect
   wanted.
10. **Proverbs were replaced by target-culture equivalents**, e.g. 靠山吃山 → Spanish
    *quien vive junto al mar, come del mar* / French *chacun vit de ce qu'il a sous la
    main* (`day01_evening_dinner_8e069cbc`); "no feast lasts forever" → *todo lo bueno
    se acaba* / *toute fête a une fin* (`day03_evening_lu_59591668`).
11. **Spanish and French are two independent translations of one Chinese text.** They
    will not agree with each other and were never made to. Please judge each against
    the Chinese, not against the other language.

## 7. Markup inside the text

- `{p}` — an in-game page or message break. Used in a poem (whose lines carry no
  speaker name) and in a two-beat text message: `0312.{p} No, falla.`
- `{i} … {/i}` — italics, reserved in this project for titles of books and of
  fiction-within-the-fiction.
- Square-bracket variables do not occur in this part of the text.

## 8. Things we have not settled, where your judgement is worth more than ours

- Whether the cold-joke rewrites are actually funny in each language, or merely
  correct.
- Whether the tú/usted and tu/vous distribution reads right, chapter by chapter,
  including where it changes.
- Whether the hawker's cry in the day 2 market reads as a real street cry in Spanish
  and in French, or as translated street noise.
- Anything that has slipped into Latin American usage without our noticing.
- Whether the character voices stay distinguishable when you read a chapter
  straight through in one language.
