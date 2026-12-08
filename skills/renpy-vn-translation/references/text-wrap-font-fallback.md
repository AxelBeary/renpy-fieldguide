# 文本折行内核与字体回退（Ren'Py 引擎机制层）

> 事实源：`<SDK>`（已安装 SDK 树，只读）＋ 上游 master 的 `renpy/text/textsupport.pyx`、`renpy/text/texwrap.pyx`（MIT，只引方法，未搬运）。
> 标注口径：✅＝静态一手（源码/生成数据可复算）｜⚠️＝机制推断、未跑｜❓＝未证实｜🔧＝作者建议｜🔁＝两路独立实证。
> 并行期禁令（契约 §三.1）下没有启动引擎、没跑 lint：本文**不含任何"实测生效"**，运行时外观一律 ❓/⚠️，交主代理收口串行实机。
> 形态：一行一条、不折行、多锚点顿号并列。

---

## 0. 分工（先划边界，防双写）

- 本文件只补**机制层**：折行两级管线、禁则数据源与判据、字体三级解析、系统字体回退算法、emoji 切段、字距与连字的真实作用面。
- 字体**覆盖率**（某串译文的码点是否全在 cmap 里）与"Ren'Py 没有自动缺字回退 → 缺字渲染成方块"的实测结论已在 skills/renpy-vn-translation/scripts/font_coverage.py（445 行，U+FF1F/Sarabun 案例 🔁），本文第 8–11 节只解释**为什么没有回退**，不复述该脚本用法。
- `style.font` 在 `translate python` 块里的生效姿势已定论于 techniques/i18n--字体覆盖必须用translate-style块gui变量法在8.5.3实测不生效.md（✅ 实机）；本文第 8 节补它背后的机制，并标出该卡第 20 行"断行语言仍走 translate python 块"与我核到的链路冲突 ⚠️（见第 15 节）。
- `renpy/text/font.py` 已有 12 处锚（skills/renpy-extend/references/displayable-and-render.md:65-66 占了 load_face:636-640、HBFace/FTFace:671/673、FontGroup:825 与 `@index` 语义；docs/facts/deep-customization-map.md:241 已把 FontGroup 写成"跨字体回退链"）——本文只做交叉对照与订正，不重写渲染管线。
- 不答 `font_kerning`/`font_features` 的文档复述（第 12 节改答"在渲染层真实作用面"）；不答 `config.glossary_text_tags`（该名不存在，第 13 节）。

---

## 1. 折行是两级管线：`style.language` 决定"哪些缝隙可断"，`style.layout` 决定"挑哪几条缝断"

- 分发中枢只有一处：[SDK:renpy/text/text.py:862-891] —— 先按 `language` 调 `textsupport.annotate_*` 打标，再 `layout = style.layout` 调 `texwrap.linebreak_tex`/`textsupport.linebreak_greedy`/`linebreak_nobreak`。
- 两条链都是 `elif` 穷举 + `else: raise Exception("Unknown language: {0}")`、`raise Exception("Unknown layout: {0}")` [SDK:renpy/text/text.py:876-877]、[SDK:renpy/text/text.py:890-891] ✅ —— 写错值不是静默退化，是**渲染期崩**。
- 默认值：`language "unicode"`、`layout "tex"`、`subtitle_width 0.9`、`kerning 0.0`、`shaper "harfbuzz"` [SDK:renpy/common/00style.rpy:140]、[SDK:renpy/common/00style.rpy:163]、[SDK:renpy/common/00style.rpy:149]、[SDK:renpy/common/00style.rpy:176] ✅。
- 打标阶段（annotate）产出的是每个 glyph 的 `split` 标记：`SPLIT_NONE / SPLIT_BEFORE / SPLIT_INSTEAD / SPLIT_IGNORE` 四态；挑缝阶段只读这些标记 ✅ [WEB:https://raw.githubusercontent.com/renpy/renpy/master/renpy/text/textsupport.pyx]。
- 断行发生在**段落级**（`par_glyphs` = 一个段落的全部 glyph，跨 TextSegment），所以 `{size}`/`{color}`/`{font=}` 切段不影响断行判定，但会影响字距与连字（第 12 节）✅ [SDK:renpy/text/text.py:840-856]。
- `splits_from`（同一 Text 对象复用旧 splits）会整段跳过 annotate+layout 分支 [SDK:renpy/text/text.py:855-858] ⚠️ —— 改 width/改语言后若命中复用路径，旧断行可能残留（❓ 未实机；🔧 巡检时改完 `gui.language` 要换交互重渲染再看）。
- RTL 文本先 `reverse()` 再按 LTR 算法断行 [SDK:renpy/text/text.py:842-848] ✅ —— 阿/希伯来译文的断行是在**反序字形序列**上做的。

---

## 2. 禁则（kinsoku）的数据源：不是"一份标点名单"，是"四张码点→类别表 + 一张 29×29 规则矩阵"

- 数据块本体：[SDK:renpy/text/linebreak.pxi]，109 行、2,099,989 字节，第 1 行原文 `# This is generated code. Do not edit.` ✅（生成件，SDK 内不含生成器）。
- 49 个 `cdef char BC_*` 类别常量（`BC_OP = 0` … `BC_XX = 48`）[SDK:renpy/text/linebreak.pxi:3-51] ✅，配一张名表 `CLASSES = {"OP": 0, "CL": 1, "CP": 2, "QU": 3, ...}` [SDK:renpy/text/linebreak.pxi:52-102] ✅ —— 名表就是 `renpy.language_tailor()` 接受的类名口径。
- 四张类别表各 **131072 项**：`break_western`、`break_cjk_strict`、`break_cjk_normal`、`break_cjk_loose` [SDK:renpy/text/linebreak.pxi:106-109] ✅，配 `DEF BREAK_CHARACTER_COUNT = 131072` [SDK:renpy/text/linebreak.pxi:105] ✅（BMP + 平面 16/17，即 U+0000–U+1FFFF）。
- 规则矩阵：`cdef char *break_rules = "^^^…"`，解出 **841 字符 = 29×29** ✅，行 stride 就是常量 `BC_PITCH == 29`；取法 `bc = break_rules[old_type * BC_PITCH + new_type]` [WEB:https://raw.githubusercontent.com/renpy/renpy/master/renpy/text/textsupport.pyx] ✅。
- 矩阵图例（源码注释原文）：`^ Prohibited break`、`% Indirect break`、`@ Prohibited break (combining mark)`、`# Indirect break (combining mark)`、`_ Direct break` ✅。
- 判据落地（`annotate_unicode` 主循环）✅ [WEB:https://raw.githubusercontent.com/renpy/renpy/master/renpy/text/textsupport.pyx]：
  - `%`（间接断行）→ 把断点挪到**上一个空格**处（`glyphs[space_pos].split = SPLIT_INSTEAD`），当前缝 `SPLIT_NONE`。
  - `_`（直接断行）→ 有 pending 空格就挪去空格，否则当前缝 `SPLIT_BEFORE`。
  - `^`/`@`/其它 → 当前缝 `SPLIT_NONE`（禁断）。
  - `new_type == BC_CL or BC_CP` → **先于矩阵**置 `SPLIT_IGNORE`（见第 4 节悬挂标点）。
  - `BC_SP`、`BC_CM`、`BC_CB` 三类都在矩阵前早退（空格记录 `space_pos`、 combining mark 永不断）✅。
  - 连字符特例：`old_hyphen` 且矩阵判禁断时仍补 `SPLIT_BEFORE`，唯一豁免是 `HY` 紧跟 `NU`（数字）✅ —— 这就是"英文 `co-operate` 能在连字符后断、`12-34` 不断"的来处。
- 表选择与码点降级（`annotate_unicode(list glyphs, bint no_ideographs, int cjk)`）✅：`cjk==0→break_western / 1→loose / 2→normal / 3→strict`；`c < 131072` 查表，`elif c < 0xE0000 → BC_ID`，`elif c < 0xF0000 → BC_CM`，`else → BC_XX` —— **U+20000 以上一律当 ideograph（可任意断）**，第四/第五汉字的禁则与词界保护全部失效 ⚠️（数据可核对，渲染表现 ❓）。
- 归一步骤：`if (new_type >= BC_PITCH and new_type != BC_SP and new_type != BC_CB): new_type = BC_AL` —— 49 类里 29 以后的 ICU 扩展类（`PITCH/AI/BK/CB/CR/LF/NL/SA/SG/HH/AK/AP/AS/VI/VF/EB/EM/XX` 等）在进矩阵前**塌成 AL** ✅，所以矩阵只需 29×29。
- 手工改写入口：`break_tailor[BREAK_CHARACTER_COUNT]` 数组 + `language_tailor(chars, cls)`（`CLASSES.get(cls, BC_XX)`；`ord(c) >= 131072` 直接 `raise "Character U+… is out of range for language_tailor."`）✅ [SDK:renpy/text/text.py:3109] 是 `renpy.language_tailor` 的导出别名。

---

## 3. 探针读数（静态、可复算；判"中文禁则到底默认有没有生效"）

- 读数口径：解 `linebreak.pxi` 的四张表逐码点比对类别；脚本与研究件在**仓库外工作区**，本文只落结论数字（不落路径，见契约 §三.7）。
- 表长度实测：`break_rules=841`、其余四张各 `131072` ✅。
- 关键采样（western / cjk_strict / cjk_normal / cjk_loose 四列）✅：
  - U+4E00 一：`ID / ID / ID / ID` —— 汉字在所有表里都是 ID（任意字前后可断）。
  - U+3001 、 U+3002 。 U+FF0E ． U+FF09 ） U+FF5D］ U+300D」 U+3011】：四表**全为 `CL`** —— 闭标点。
  - U+300C「 U+3010【：四表**全为 `OP`** —— 开标点。
  - U+3001–U+303F、U+FF00–U+FFEF、U+3040–U+309F、U+AC00–U+D7AF 内 `western != normal` 的差异数分别为 **1 / 0 / 0 / 0** ✅。
  - 全表差异总量：`strict≠normal` **64** 个码点、`normal≠loose` **39** 个、`western≠normal` **722** 个 ✅。
  - `strict≠normal` 样本全是日文件：U+30FB・`NS→ID`(loose 侧)、U+30FC ー、U+3005々、U+3041ァ 系列小假名（`NS→ID`）、U+2010/U+2013 `HH→ID`。
  - `normal≠loose` 样本全是拉丁/半角标点：U+0021!、U+0024$、U+0025%、U+003A:、U+003B;、U+003F?、U+00A2¢、U+00A3£、U+00A5¥、U+00B0°、U+2025‥、U+2026…（一律 `EX/PR/PO/IS/IN → ID`）。
  - 引号与连字符四表一致：U+2018/U+201C/U+0027/U+0022 = `QU`，U+002D = `HY`。
  - 空白与不可分件：U+0020 `SP`、U+00A0 `GL`、U+200B `ZW`、U+2028 `BK`、U+3000 `BA`（四表同）✅。
- 矩阵抽样判据（841 串按下标解出）✅：`ID/ID=_`、`ID/CL=^`、`OP/ID=^`、`ID/EX=^`、`AL/AL=%`、`ZW/ID=_`、`ID/ZW=^`、`GL/ID=%`、`ID/QU=%`、`QU/ID=%`、`ID/NU=_`、`NU/ID=_`、`HY/NU=%`、`ID/SY=^`、`AL/CL=^`、`BA/ID=_`、`CP/ID=_`、`IN/ID=_`；`GL` 整行 ` %^^%%%^^^%%%%%%%%%%%^#^%%%%%% `（几乎全 `%`）。
- **机制级正解（本队主结论）**：`language "unicode"`（默认）走的 `break_western` 表里，中文句号/顿号/引号/括号**已经**被标成 `CL/OP/QU`，配上 `ID/CL=^`、`OP/ID=^`、`ID/EX=^` 三条矩阵判据 → **中文的禁则断行默认就是生效的** ✅；把 `gui.language` 换成 `japanese-*` 只会额外管日文小假名/长音/々/〜 与拉丁 `! ? % : ; £ …`，**不会"开启"中文禁则** ✅。
- 中文与日文唯一实质差别在 `no_ideographs` 参数（`korean-with-spaces` 才传 True，把 H2/H3/ID/JL/JV/JT 塌成 AL）✅ —— 韩文带空格排版时反而**失去**逐字断行。

---

## 4. `layout` 四值与 Knuth-Plass 打分（挑缝阶段真正改变的东西）

- `tex`（默认）→ `linebreak_tex(par_glyphs, width - first_indent, width - rest_indent, False)` ✅ [SDK:renpy/text/text.py:882-883]。
- `subtitle` **与未文档化别名 `tex-subtitle`** → 同一函数、末参 `True` ✅ [SDK:renpy/text/text.py:884-885]。
- `greedy` → `linebreak_greedy(par_glyphs, first_width, rest_width)` ✅ [SDK:renpy/text/text.py:886-887]。
- `nobreak` → `linebreak_nobreak(par_glyphs)`（全部 `SPLIT_NONE`）✅ [SDK:renpy/text/text.py:888-889]。
- 官方对四值的口径（原文摘）：`tex` 最小化除末行外各行长度差、`subtitle` 让**所有**行（含末行）尽量等长、`greedy` "词放到第一个放得下的行"、`nobreak` 不折行 [DOC:style_properties.html] ✅；`language`/`layout` 的合法值枚举也在同一页 ✅；日文三档官方明说"taken from the CSS3 text module" [DOC:style_properties.html] ✅。
- Knuth-Plass 实测语义（上游 texwrap.pyx 全读，未搬运）✅ [WEB:https://raw.githubusercontent.com/renpy/renpy/master/renpy/text/texwrap.pyx]：
  - 每"词"= 相邻 split 点之间的 glyph 串；CJK 因 `ID/ID=_` 而**每字成一词**，所以 DP 规模大、`greedy` 才有意义 🔧。
  - 打分：`score = scores[i] + 100000`；行超宽时 `if i < j-1: break`（放弃），**只有单"词"独占一行才** `score += 100000.0*(width - line_width)` —— 即**放不下的长词直接溢出右边界，不拆、不缩、不报**（译文溢出巡检的头号机制因）✅。
  - 行未超宽时：`elif subtitle or j != len_words: score += (line_width - width)**2` —— 差别只在**末行**是否参与参差惩罚：`subtitle` 会把末行也拉等长（居中字幕、`style centered_text`/NVL/对白框用它）✅ [SDK:renpy/common/00style.rpy:328]、[SDK:gui/game/screens.rpy:710]、[SDK:gui/game/screens.rpy:1196]、[SDK:gui/game/screens.rpy:1470]。
  - **全文件没有任何连字符断词/词典/hyphenation** ✅ —— 俄/德长复合词、超长英文术语只能整词溢出或人工塞软断点。
- 悬挂标点机制：`make_word_list` 把 `SPLIT_IGNORE` 的宽度累到 `ignored` 并**并入下一个词**的 `end_x`，且 `g.ruby == RUBY_TOP/RUBY_ALT` 的 glyph 直接 `continue` 不入词表 ✅ [WEB:https://raw.githubusercontent.com/renpy/renpy/master/renpy/text/texwrap.pyx] —— 两件事同时成立：**闭标点允许越右边界悬挂**，
  - 且 **ruby（`{rt}`/`{rb}` 注音）完全不参与断行计算**（注音占位不影响折行，但也不被保护）。
- `subtitle_width` 这个 style 属性在 00style.rpy:164、_errorhandling.rpym:91 被**设置**，但全 SDK 的 `.py/.rpy/.rpym/.pxi` 与上游 `textsupport.pyx`/`texwrap.pyx` 里**找不到读取点**，113 页文档零命中 ✅（否证四通道跑齐）→ 判"当前版本疑为遗留/未接线"⚠️，别指望改它能控制字幕宽度 ❓。

---

## 5. `style.language` 取值全表（代码链 × 文档枚举 对撞）

- `unicode`（默认）→ `annotate_unicode(glyphs, False, 0)` ⇒ 用 **break_western** 表 ✅ [SDK:renpy/text/text.py:862-863]。
- `eastasian` → 与 `unicode`/`thaic90` **同一分支**（同 break_western）✅ [SDK:renpy/text/text.py:862-863]，但**官方枚举里没有它**（113 页 `eastasian` 命中位置不在 language 列表）⚠️ → 写了能用、文档查不到、行为＝默认 ✅。
- `thaic90` → 同 break_western 表，另有 glyph 合成路线 [SDK:renpy/text/extras.py:314] ✅；文档一句"Line breaking uses the unicode algorithm" [DOC:style_properties.html] ✅。
- `korean-with-spaces` → `annotate_unicode(glyphs, True, 0)`（`no_ideographs=True`，韩文音节塌成 AL）✅ [SDK:renpy/text/text.py:864-865]，文档解释"防止相邻韩文之间断行" [DOC:style_properties.html] ✅。
- `western` → `annotate_western(par_glyphs)`：**只在空格/零宽空格断**，其余全 `SPLIT_NONE` ✅ [SDK:renpy/text/text.py:866-867][WEB:https://raw.githubusercontent.com/renpy/renpy/master/renpy/text/textsupport.pyx] —— 中文误设 `western` = 整段无空格就不折行、直接横向溢出（真实坑，见第 14 节）。
- `japanese-loose/normal/strict` → `annotate_unicode(..., False, 1/2/3)` ✅ [SDK:renpy/text/text.py:868-873]，官方描述三档各放开什么（小假名、长音、迭代号、不可分字符、居中标点、前缀标点）[DOC:style_properties.html] ✅，推荐起点 `japanese-normal` [DOC:text.html] ✅。
- `anywhere` → `annotate_anywhere`（每缝都 `SPLIT_BEFORE`）✅ [SDK:renpy/text/text.py:874-875] —— 竖排/极窄气泡可用，代价是禁则全废。
- 九值之外的字符串一律 `raise "Unknown language"` ✅ [SDK:renpy/text/text.py:876-877]。
- **文档与代码冲突（本队抓到的一条）**：官方 text.html 教 `define gui.language = greedy` 来"启用更快但不准的折行" [DOC:text.html] ⚠️，但 `greedy` 只在 **layout** 链上存在、language 链没有该分支 ✅ [SDK:renpy/text/text.py:886-887]，而模板把 `gui.language` 只喂给 `language`（`style default: language gui.language`）✅ [SDK:gui/game/screens.rpy:14]、
  - [SDK:gui/game/gui.rpy:414] → 照抄该文档行**预期**崩在 `Unknown language: greedy` ❓（未实机）。`greedy` 作为默认只由 6.12.2 兼容路径自动设：`style.default.language = "western"` + `style.default.layout = "greedy"` ✅ [SDK:renpy/common/00compat.rpy:298-300]。
- 🔧 结论姿势：折行相关要动的旋钮是**两个独立属性**——`language`（选表/选 annotate 函数）与 `layout`（选挑缝法），文档把它们混在 `gui.language` 一个变量上讲，是 i18n 现场最常见的误用源 🔧。

---

## 6. 译文"断错"的可枚举来源（按机制分类，逐条给锚）

- ① 长词整行溢出（俄/德/土、无空格黏连的 URL/ID）：tex 打分只对"单词独占一行"放行并累加超宽罚 → 不拆字、不缩字、静默出界 ✅ [WEB:https://raw.githubusercontent.com/renpy/renpy/master/renpy/text/texwrap.pyx]。
- ② 无连字符断词：`texwrap.pyx` 无 hyphenation 词表 ✅ → 英文译文长复合词不会自动 `hy-phen` 拆，需要 `{nb}`？——**没有这个标签**（第 13 节），只能手塞 U+200B ✅。
- ③ 悬挂标点被当成溢出报警：`CL/CP → SPLIT_IGNORE` 是设计行为，右边界多出 1 个标点宽度 ✅ → 巡检 bounds 时"最后一行右边多了半个句号"**不是 bug** ✅ [WEB:https://raw.githubusercontent.com/renpy/renpy/master/renpy/text/texwrap.pyx]。
- ④ 生僻汉字/扩展 B 区（U+20000+）被判 `BC_ID`（可任意断）且不查表 ✅ → 人名用字、古字会**在字间随便断**，也享受不到任何禁则 ⚠️（数据侧可核，外观 ❓）。
- ⑤ 中文里插拉丁标点/符号混排时禁则漏管：`! ? % : ;` 在 `western` 表是 `EX/PR/PO/IS`、在 `loose` 表塌成 `ID`；同一段落在 `unicode` 与 `japanese-loose` 下断点集合**不同** ✅ → 换 `language` 值等于换断点集合，跨语言复用同一套 `gui.text_xxx` 宽度必然错位 ✅。
- ⑥ ruby 不参与断行计算：`RUBY_TOP/RUBY_ALT` 被 `make_word_list` 跳过 ✅ → 日文注音译文里，被注的汉字**不能当断点**，且注音宽度不占行预算，视觉上"看起来该行放不下" ⚠️。
- ⑦ 复用旧 splits：`splits_from` 命中时整段跳过折行 ✅ [SDK:renpy/text/text.py:855-858] ⚠️ —— 动态改 `language`/宽度后同一 displayable 的折行可能不重算（❓ 未实机）。
- ⑧ RTL：反序后按 LTR 断行 ✅ [SDK:renpy/text/text.py:842-848]，方向中性标点靠 `style.reading_order` 干预 [SDK:renpy/text/text.py:827]、[SDK:renpy/common/00style.rpy:177] ✅。
- ⑨ 竖排：`vertical` 时换 `place_vertical` 路线（`horiz`/`alt` 标签嵌横排）[DOC:text.html] ✅，但折行仍来自同一 annotate 结果 ⚠️（未逐行核 `place_vertical`，❓）。
- 可控手段只有三类（正解）✅：NBSP（U+00A0→`GL`，矩阵 `%`＝只在上一个空格处断）｜ZWSP（U+200B→`ZW`，`ZW/ID=_` 造断点、`ID/ZW=^` 防反向）｜`renpy.language_tailor(chars, cls)` 直接把某码点改类（官方推荐"进一步配置折行算法"就指它 [DOC:text.html][DOC:other.html]）🔧。
- 免渲染预览断行的现成入口：`renpy.text.extras.textwrap(s, width=78, asian=False)` —— 造假宽度后 `annotate_unicode(glyphs, False, 2)` + `linebreak_tex(...)` + `linebreak_list(glyphs)` ✅ [SDK:renpy/text/extras.py:272]、[SDK:renpy/text/extras.py:309-311]；**它硬编码 `cjk=2`（japanese-normal 表）**，
  - 与项目实际 `language` 不一致时预览结论会失真 ⚠️，且该名在 113 页文档零命中（未文档化）✅ ❓。

---

## 7. 字体解析三态：打包内 → 系统搜索 → 直接崩

- 入口链：`get_font()` 先做 `config.font_replacement_map` 替换，再查 image font/缓存，最后 `load_face(fn, shaper)` ✅ [SDK:renpy/text/font.py:693-704]、[SDK:renpy/text/font.py:750]。
- 第一态（正常）：`renpy.loader.load(fn, directory="fonts")` —— 只认 `game/fonts/` 里的**文件名**（含 arch pic 归档）✅ [SDK:renpy/text/font.py:644-645]。
- 第二态（系统搜索）：仅当 `if (not config.developer) or config.allow_sysfonts:` ✅ [SDK:renpy/text/font.py:646-647] —— 即**开发态默认压根不搜系统字体**（`config.allow_sysfonts = False` ✅ [SDK:renpy/config.py:827]），玩家跑的打包版才会搜。
- 第三态（失败）：两态都拿不到 → `raise Exception("Could not find font {0!r}.")` ✅ [SDK:renpy/text/font.py:667-668] —— **没有"再试下一张字体"的链，也没有静默降级**。
- `@` 前缀选 face：`if "@" in fn: index, fn = fn.split("@", 1); index = int(index)` ✅ [SDK:renpy/text/font.py:638-640]，官方口径 `0@font.ttc`/`1@font.ttc` [DOC:style_properties.html] ✅；注意**index 属于文件名的一部分**，别名表/`fonts/` 目录查找都在剥离 index 之后做 ✅。
- 三个"看起来像回退其实不是"的东西 ✅：
  - `config.font_name_map`＝**别名**（名字→文件名，lint 也照它解析 [SDK:renpy/lint.py:717]），且 `FontGroup.add()` 明确拒绝别名（`raise "FontGroup do not accept font aliases."` ✅ [SDK:renpy/text/font.py:879-880]）。
  - `config.font_replacement_map`＝**按 (font, bold, italics) 三元组的静态替换**（例：`("DejaVuSans.ttf", True, False) → ("DejaVuSans-Bold.ttf", False, False)` ✅ [SDK:renpy/common/00library.rpy:341]），用于"字体没有真 bold 就换成另一张 face"，与码点无关。
  - `config.font_transforms`＝**无障碍字形替换 callable**（`opendyslexic`/`dejavusans` ✅ [SDK:renpy/common/00accessibility.rpy:114]、[SDK:renpy/common/00accessibility.rpy:124]；配置 [SDK:renpy/config.py:1006]），与回退无关（见下）。

---

## 8. `font_transforms` 的真实行为（第 3 问必答项）

- 作用点只有一个：`TextSegment.subsegment()` 里 `tf = self.font` → 若 `preferences.font_transform` 非 None 且 `config.font_transforms` 里有该 callable，则 `tf = font_func(tf)` ✅ [SDK:renpy/text/text.py:459-465]。
- 语义＝**整段换字体名**（把这一段的 font 字符串交给函数改写，返回不同字符串就新建一个 TextSegment）✅ [SDK:renpy/text/text.py:467-473]；它**逐 TextSegment 执行**，不是逐码点、不是逐语言。
- 顺序：它跑在 `FontGroup.segment()` 之前（同一个函数里先 transform 再判 `isinstance(tf, FontGroup)`）✅ → 若 transform 把 FontGroup 换成字符串，**FontGroup 的逐码点回退会被整段丢掉** ⚠️（代码可核；表现 ❓）🔧 玩家开了"字体变换"无障碍项时，任何 FontGroup 配方都要重测。
- 用户可见开关：`Preference("font transform", "opendyslexic"|"dejavusans"|None)` ✅ [SDK:renpy/common/00preferences.rpy:219-223]，写 `preferences.font_transform` 并触发 `_DisplayReset()` ✅ [SDK:renpy/common/00preferences.rpy:509]；preferences 字段 [SDK:renpy/preferences.py:190] ✅。
- 与既有卡的关系（补机制、不重复结论）：`translate python` 块给 `style.font` 赋值之所以生效，是因为它在 `change_language()` 的 `style.restore(rebuild=False)` + `run_blocks()` + `renpy.style.rebuild()` 序列之后被重新执行 ✅ [SDK:renpy/translation/__init__.py:771]、[SDK:renpy/translation/__init__.py:845-854]；
  - `gui.xxx_font` 变量法不生效的结论以那张卡的 ✅ 实机为准（本文不复验）。
- ⚠️ 冲突登记：那张卡第 20 行说"断行语言 `gui.language` 仍走 `translate python` 块"，但 `language` 与 `font` 同为 init 期求值的样式属性、挂在同一处 `style default:` ✅ [SDK:gui/game/screens.rpy:12-14] —— 机制上两者应走同一条生效路径，**该句需主代理实机收口**（否则读者会以为折语言能靠 translate 块改断行）⚠️。

---

## 9. 系统字体发现与匹配算法（`sysfont.py`，Windows 实测口径）

- 谁在用：全 SDK 只有 `font.py` 的回退分支引用 `pygame.sysfont`（`initsysfonts()` + `Sysfonts.values()`）✅ [SDK:renpy/text/font.py:651-653]；`SysFont()/match_font()` 那些 pygame 接口在 Ren'Py 里没有调用者 ✅ [SDK:renpy/pygame/sysfont.py:552]、[SDK:renpy/pygame/sysfont.py:635]（`rg 'sysfont'` 全仓 15 处读齐）。
- 发现清单只有三个来源 ✅ [SDK:renpy/pygame/sysfont.py:197-306]：
  - `%WINDIR%\Fonts\*.tt?` 的 glob，但**只有命中硬编码 XP 时代"文件名→族名"表** `_XP_default_font_files` 的文件才被收录 ✅ [SDK:renpy/pygame/sysfont.py:54-196]、[SDK:renpy/pygame/sysfont.py:227-234] —— 表外的新文件（含 `.otf`）从目录这条路**一条都进不来**。
  - 注册表三个键 `SOFTWARE\Microsoft\Windows\CurrentVersion\Fonts`、`...\Windows NT\CurrentVersion\Fonts`、`...Windows[NT]...`，**只读 `HKEY_LOCAL_MACHINE`** ✅ [SDK:renpy/pygame/sysfont.py:243-251] → **按用户安装（HKCU）的字体引擎看不见** ✅（现代 Win10/11 "右键→为所有用户安装"才可见）。
  - 注册表项还要求值以 `.ttf/.ttc/.otf` 结尾且带路径拼接 ✅ [SDK:renpy/pygame/sysfont.py:277-280]。
- 匹配算法（关键、反直觉）✅ [SDK:renpy/text/font.py:649-665]：
  - `fonts = [i.strip().lower() for i in fn.split(",")]` —— 逗号只在回退分支里被拆开；**主分支 `renpy.loader.load` 拿的是整串**。
  - 三层循环顺序是 `Sysfonts.values()` → `dict.items()` → 用户逗号项，判据 `if ffn.lower().endswith(i)` —— 即**按字体文件名（路径尾巴）做后缀匹配**。
  - 由此三条铁律 ✅：① 匹配的是**文件名**，不是族名/PostScript 名（写 `"MS Gothic"` 匹配不到 `msgothic.ttc`，因为路径不以 `ms gothic` 结尾）；② **遍历序压过用户顺序**——命中的第一张由 `Sysfonts` 枚举顺序（glob + 注册表顺序）决定，逗号列表**不构成优先级**；③ 一张命中即 `open()` 跳出，后面的候选全被忽略。
  - 附带：每次 `load_face` 走到回退都会重跑 `initsysfonts()`（函数本身无记忆化，只有"扫到空集合"时塞 `Sysfonts[None]=None` 防止重试）✅ [SDK:renpy/pygame/sysfont.py:520-534] —— 每张缺失字体都付一次"glob + 注册表全遍历"⚠️（未计时）。
- 文档侧现状：官方 113 页**没有**任何"系统字体回退/已安装字体/逗号列表"的记载（`comma-separated`、`system font`、`second font`、`installed font`、`allow_sysfonts` 五组关键词全零命中，阳性对照＝同口径能命中 `doc\text.html` 的 `{rt}`×6/`{rb}`×3）✅ → 这套行为只能靠读代码得出，属真实机制空白 ✅。
- 🔧 落地姿势（唯一可靠结论）：i18n 项目要**自带全部 CJK 字体文件**进 `game/fonts/`，别指望 `font "A.ttf,B.ttf"` 或玩家机器上的字体；需要逐码点分派时只有 `FontGroup` 一条路（手工码点区间表，first-wins，无默认字体则 `raise "Character U+… not found in FontGroup"`）✅ [SDK:renpy/text/font.py:905-914]、[SDK:renpy/text/font.py:955-984]。
- lint 只查文件存在、不查字形覆盖：`check_style()` 对所有以 `font` 结尾的属性走 `check_file(..., directory="fonts")`（`emoji_font` 为 None 时豁免）✅ [SDK:renpy/lint.py:706-719] —— "lint 干净"与"译文不缺字"是两件事 ✅。

---

## 10. emoji / 码点覆盖：引擎里**唯一**的自动字形回退

- 数据件：`renpy/text/emoji_trie.py`（310 行、37 KB），头部原文"This file is generated by module/emoji/make_emoji_trie.py"✅ [SDK:renpy/text/emoji_trie.py:1-18] —— SDK 里**没有**那个生成器，改不了表只能替换 `emoji_font`。
- 语义：字典 trie，`''` 键给"等级"；五常量 `NOT_EMOJI=0 / UNQUALIFIED=1 / COMPONENT=2 / MINIMALLY_QUALIFIED=3 / QUALIFIED=4` ✅ [SDK:renpy/text/emoji_trie.py:21-35]。
- 规模实测 ✅：顶层根节点 **1438** 个码点、根 `''` = 0；节点等级直方图 `{0: 912, 1: 243, 2: 9, 3: 1029, 4: 3944}`；长度 >1 的终结序列 **2643** 条、最长 **10** 个码点（键帽类如 `U+0023 U+FE0F U+20E3` level 4）；区域指示符 ✅、`U+FE0F` 单独**不是**根。
- 切段算法（`create_text_segments`）✅ [SDK:renpy/text/text.py:1209-1272]：
  - 短路条件：`if not ts.default_font or (style.emoji_font is None): return ts.subsegment(text)` —— 官方同句口径"This is automatically used when … no font text tag is in use" [DOC:style_properties.html] ✅ **两路一致 🔁**。
  - 阈值：`required_level = UNQUALIFIED if style.prefer_emoji else UNQUALIFIED + 1`，判据 `is_emoji = d[""] >= required_level` ✅ —— 默认 `prefer_emoji True` [SDK:renpy/common/00style.rpy:175] ⇒ **level ≥1 全被切成 emoji 字体**；关掉则只切 ≥2。
  - 实测采样 ✅：`© U+00A9`、`® U+00AE`、`™ U+2122`、`❤ U+2764` **都是 level 1** → 默认配置下这四个**会被切走字体**（走 Twemoji）；`✅ U+2705`、`🈵 U+1F235` 是 level 4；`〓 U+3013`、`→ U+2192` 不在 trie 根（不切）。
  - 匹配是**最长贪心、无回溯**：一旦整条最长路径的终点等级不够，就把这一整串当非 emoji 放过，不重试更短前缀 ✅ [SDK:renpy/text/text.py:1238-1242] ⚠️。
  - 每次切 emoji 都新建 `TextSegment` 且 `nts.font = style.emoji_font` ✅ [SDK:renpy/text/text.py:1254]、[SDK:renpy/text/text.py:1266] → 段边界一多，字距/连字/ruby 的 shaping 边界就断（第 12 节）。
- `default_font` 只有两处赋值 ✅：初值 `True` [SDK:renpy/text/text.py:290]、拷贝时随段 [SDK:renpy/text/text.py:274]；置 `False` 的**唯一入口是 `{font=...}` 文本标签** [SDK:renpy/text/text.py:1479-1484]，且 `take_style()` 不重置它 ⚠️ → **在 `{font=}` 段内的 emoji 不再走 emoji 字体**，缺字形就回到"该字体自己有没有"的老问题 ✅。
- 用哪张字面：`style.emoji_font = "TwemojiCOLRv0.ttf"`（随引擎附带）✅ [SDK:renpy/common/00style.rpy:174]，出处/许可见 `renpy/common/TwemojiCOLRv0.txt`（jdecked/twemoji + Emoji-COLRv0；**代码 MIT、图形 CC-BY 4.0**）✅ [SDK:renpy/common/TwemojiCOLRv0.txt] → 分发游戏时对 emoji **图形**有署名义务 🔧（版权口径，不问不答容易漏）。
- 缺字形是吞掉还是方块：`hbfont/ftfont` 编译进 `librenpython.dll`，本机无 `.pyx` 可核；渲染层对 cmap 缺码点的行为是 FreeType/HarfBuzz 的 `.notdef`（方块）而非丢字 ⚠️，仓库侧已有实测支撑"缺字=方块、不会自动换字体"🔁（font_coverage.py）；若 `emoji_font` 恰好也缺该码点（例如 level-1 的 `©`）→ 理论上直接吃 `.notdef` ❓（未实机，🔧 收口时值得截一张 `©®™❤` 的图定案）。
- 🔧 对多语言溢出巡检的直接用法：emoji/键帽/国旗是**最长 10 码点**的整块单元，宽度按一段算；译文里出现 level≥1 的符号（`©❤⚠` 等）会让一行凭空多出一个字体段与一次 shaping 重启，bounds 宽度与基线都可能跳 ⚠️。

---

## 11. `{glossary}` 与 `{nb}` 到底存不存在（负证据四通道 + 阳性对照）

- 判据口径：`.py/.pxi`、`common+gui+launcher` 的 `.rpy/.rpym`、113 页 `.html`、换大小写/换正则再核一次；`.rpyc/.dll/.so` 不用于证否。
- 通道 1（源码分发链，最强）：`text.py` 的内置标签链里 `"rt"`(1530)、`"art"`(1539)、`"rb"`(1548)、`"noalt"`(1574)、`"plain"`(1468)、`"cps"` 各**恰好一个** `elif` 分支，`"nb"`/`"glossary"` **零个** ✅ [SDK:renpy/text/text.py:1530-1574]；`rg '"nb"|"glossary"'` 扫全 `renpy/**/*.py|*.pxi` → **0 命中** ✅。
- 通道 2（.rpy/.rpym 用法）：`\{(glossary|nb|rb|rt)\}` 在 `renpy/common`+`gui`+`launcher` → **0 命中**，连阳性对照 `{rt}/{rb}` 也 0 ⇒ **该通道对文本标签不敏感，本次不作为否证依据**（诚实登记）⚠️。
- 通道 3（113 页文档）：`\{(glossary|nb|rb|rt)\}` 全库 → 只有 `doc\text.html` 的 **`{rt}`×6、`{rb}`×3** ✅，`{nb}`/`{glossary}` **0** ✅（阳性对照证明通道有灵敏度）。
- 通道 4（换口径复核）：`glossary` 去大小写、去花括号扫全树 → 非文档文件 **0 命中**（`renpy/`、`gui/`、`launcher/` 三树各 0）✅；文档侧命中全在 Sphinx 产物（`_static/*.css`、`style_properties.html` 的 `dl.glossary` 样式）⇒ **不是文本标签** ✅。
- 未知标签行为（决定"混进译文会怎样"）：`if renpy.config.safe_text or self.safe:` 原样显示，否则 `raise Exception("Unknown text tag %r")` ✅ [SDK:renpy/text/text.py:1625-1629]，`config.safe_text = False` 是默认 ✅ [SDK:renpy/config.py:1641]。
- ⚠️ 抓到一条注释失实：`config.py` 里 `safe_text` 的注释写"If True, invalid text is displayed. If False, it's ignored."，但 `False` 分支实际是 **raise**（不是忽略）✅ [SDK:renpy/config.py:1641] + [SDK:renpy/text/text.py:1625-1629]。
- 结论 ✅：`{glossary}`、`{nb}` 在本 SDK/官方文档中**不存在**（`{nb}` 常被当作"不换行标签"传抄，真名不存在）；要做"黏在一起不许断"用 **NBSP / `language_tailor` / `config.custom_text_tags`+`self_closing_custom_text_tags` 自建标签** ✅ [SDK:renpy/config.py:623]、[SDK:renpy/config.py:626]，要做术语解释用普通 `{size}`/`{color}` 或自建标签 🔧。
- 与批次内 V-NAMES 的关系：契约 §六 把 `{glossary}` 列为 V-NAMES 复核项（只报不改）—— 本队四通道结论可直接并入它的台账 ✅，两边口径一致、不算双写。

---

## 12. 字距与连字在渲染层的真实作用面（不复述 `font_kerning`/`font_features` 文档）

- `style.kerning` 与玩家滑条是**同一个出口**：`kerning = self.kerning + self.size / 30 * preferences.font_kerning` → `textsupport.kerning(rv, kerning)` ✅ [SDK:renpy/text/text.py:389]、[SDK:renpy/text/text.py:392]。
- `textsupport.kerning()` 的实现是 `for g in glyphs: g.advance += amount` ✅ —— 它是**逐字 advance 等量加（tracking）**，不是 pair kerning；`amount` 可为负（文档"can be negative to remove space between characters"与代码一致 ✅），且**折行用的就是改后的 advance** → 调字距会同时改断行结果 ✅（同一 glyph 序列先 kern 后 annotate/layout）。
- 滑条范围 `-2.0..2.0`，且动作带 `_DisplayReset()`（改一次就重置显示对象）✅ [SDK:renpy/common/00preferences.rpy:614]、[SDK:renpy/common/00preferences.rpy:616]，字段默认 0.0 ✅ [SDK:renpy/preferences.py:232]、[SDK:renpy/preferences.py:290]；`size/30` 的折算意味着**字号越大滑条影响越大** ✅ → 大字库/NVL 场景最容易被拉爆行。
- 引擎**不读字体自带的 kern 表**这一说没有依据可核（在编译层）⚠️ ❓；可核的是：默认 `style.default` 没设 `font_features`（＝跟随 shaper 默认），只有 `style input` 显式关掉连字 ✅ [SDK:renpy/common/00style.rpy:310-313]。
- `font_features` 只在 **harfbuzz 通路**被传下去：`HBFont(face, …, instance, axis, features)` vs `FTFont(face, …, hinting)` ✅ [SDK:renpy/text/font.py:752-759] —— `shaper "freetype"`（文档合法值 ✅ [DOC:style_properties.html]）时 **`features`/`instance`/`axis` 被静默丢弃** ✅ → 变量字体与 OpenType 特性在 Py2/Ren'Py7 路线上不存在
  -  ⚠️（代码可核；效果 ❓）。
- 逐段特性入口：`{feature:xxx}`/`{axis:xxx}` 标签在段上改 `ts.features`/`ts.instance` ✅ [SDK:renpy/text/text.py:1609-1620]；`get_font` 把 `features` 转成 `tuple(sorted(...))` 进缓存 key ✅ [SDK:renpy/text/font.py:720-737]。
- **连字/字距会被"切段"打断**（i18n 最实用的负面结论）✅：字体段来源有三——`{font=}` 标签、`FontGroup.segment()` 逐码点分派、emoji 切段 [SDK:renpy/text/text.py:449-480]、[SDK:renpy/text/text.py:1250-1270]；每次切段都新建 TextSegment 并各自 `get_font` → **跨段边的连字（fi/fl、日文假名连写替代）与 pair 字距不会形成**，`{font=}` 包住的原文/译文混排尤其明显 ⚠️（外观 ❓）。
- 🔧 排错顺序建议：译文里"字距看起来忽大忽小/某段字体不像隔壁"时，先怀疑**切段**（emoji level≥1、FontGroup、`{font=}`、`{rb}/{rt}` ruby 段），再怀疑字体本身 ✅。
- `adjust_spacing`（默认 True，`style input` 关）与 `splits_from` 相互作用，是"同一句话两行字距不同"的另一处来源 ✅ [SDK:renpy/text/text.py:957-968]、[SDK:renpy/common/00style.rpy:173]、[SDK:renpy/common/00style.rpy:312] ⚠️。

---

## 13. 静默坑清单（译文看着正常，断行/回退在别的语言炸）

- 坑 1｜`gui.language` 被当成"字体/语言总开关"：它只影响**断点集合**，换语言不会自动换字体 ✅；反之，`translate python` 里改字体也不会自动改断行 ⚠️（第 8 节冲突项待实机）。
- 坑 2｜照抄官方 `define gui.language = greedy` → 语言链无该分支、`layout` 才有 ✅ [SDK:renpy/text/text.py:876-877]、[SDK:renpy/text/text.py:886-887]，预期崩 ❓；NVL 想提速应写 `style.nvl_text: layout "greedy"` 或 `language "anywhere"`（后者废掉禁则）🔧。
- 坑 3｜中文译文里混半角 `! ? : ; %`：`japanese-loose` 会把这些塌成 `ID`（放开断点），同一份文本在 `unicode` 下不放 → **只在日文分支炸** ✅（第 3 节读数）。
- 坑 4｜`©®™❤⚠` 这类 level-1 符号默认**被静默切到 Twemoji**（`prefer_emoji=True`）✅ → 视觉上是"这半个字符颜色/粗细不对"，根因不是 CSS/样式，是 emoji 切段；且被 `{font=}` 包住后行为又变回去 ✅（第 10 节）🔧 想关掉就 `style … prefer_emoji False` 或把 `emoji_font None`。
- 坑 5｜开发态与打包态**字体解析路径不同**（`config.developer` 分支）✅ [SDK:renpy/text/font.py:646-647] —— "我机器上跑得好"的字体配方，到玩家机器（打包）可能命中另一张同名后缀文件；反过来开发态直接 raise ❓。
- 坑 6｜逗号"回退列表"给人虚假安全感：只在回退分支生效、按**文件名后缀**匹配、且**枚举序压过你写的顺序** ✅ [SDK:renpy/text/font.py:649-665]（第 9 节）。
- 坑 7｜按用户安装的字体（HKCU）引擎看不见 ✅ [SDK:renpy/pygame/sysfont.py:243-251] —— 客服"我电脑有微软雅黑为什么还是方块"的机制答案。
- 坑 8｜`subtitle_width` 设了没人读 ✅（第 4 节）—— 想控字幕宽度要用 `layout "subtitle"` + 容器宽度，改这个属性是空操作 ❓。
- 坑 9｜扩展汉字（U+20000+）不查禁则表、当 ID 任意断 ✅（第 2 节）—— 人名/古字在日文分支与中文分支表现不一致。
- 坑 10｜ruby 不参与折行计算（`RUBY_TOP/RUBY_ALT` 被跳过）✅ —— 日文注音行"看起来该断的地方不断、右边还溢出"。
- 坑 11｜`{nb}`/`{glossary}` 是社区口口相传的**虚构标签**：`safe_text=False`（默认）下混进译文 = 运行时 raise；打包前把 `safe_text` 打开会变成"花括号原样印在屏幕上" ✅（第 11 节）🔧 译文入库前扫一遍非白名单标签比事后修便宜。
- 坑 12｜无障碍"字体变换"会覆盖 `FontGroup`/`{font=}` 段的字体（transform 先于 FontGroup 判断）✅ [SDK:renpy/text/text.py:459-475] ⚠️ —— 开了该偏好的玩家看到完全不同的字形来源。
- 坑 13｜lint 干净 ≠ 不缺字：lint 只验字体**文件**存在 ✅ [SDK:renpy/lint.py:706-719]，字形覆盖只有 font_coverage.py 那类静态 cmap 工具能管 🔁。
- 坑 14｜emoji 字体是 **CC-BY 4.0 图形 + MIT 代码** ✅ [SDK:renpy/common/TwemojiCOLRv0.txt] —— 换 `emoji_font` 为别的 emoji 字体是许可上的正解之一 🔧，别直接分发 Twemoji 图形而不署名。

---

## 14. 与仓库既有资产的关系（订正建议，落 ledger「请主代理合入」）

- docs/facts/deep-customization-map.md:241 把 FontGroup 称作"跨字体回退链"——⚠️ 措辞会让人以为"配了就有链"，实际是**手工码点区间表 + 无默认字体直接 raise** ✅ [SDK:renpy/text/font.py:955-984]，建议主代理补半句"逐码点手工登记、不是自动回退"。
- skills/renpy-vn-translation/scripts/font_coverage.py 的头注结论（无自动缺字回退 → tofu）与本文件第 7–10 节**互证**（🔁）：机制补充＝"回退只存在于 ①逗号名→系统文件名后缀匹配 ②FontGroup ③emoji_font 三处，都不是按缺字触发"。
- techniques/i18n--字体覆盖必须用translate-style块gui变量法在8.5.3实测不生效.md：保留其 ✅ 实机结论；仅其第 20 行 `gui.language` 那句与本文件第 5/8 节机制冲突 ⚠️ → 建议收口实机二验（`language "western"` 的中文长段是否整行溢出，最容易判）。
- skills/renpy-extend/references/displayable-and-render.md 的 font.py 锚（`load_face:636-640`、`HBFace/FTFace:671/673`）与本文件一致，无冲突 ✅；该文件未涉及 `features` 在 ftfont 通路被丢 ✅（本文件第 12 节补上）。
- `gui.system_font` 只在官方 gui.html 里定义、并在 launcher 与 doc/translation.html 被推荐，
  - **SDK 自带的 `<RenPySDK>\gui\game\gui.rpy` 模板里没有 `define gui.system_font`** ✅（`rg system_font` 在 gui/renpy 两树 0 命中，只有 `launcher/game/gui7.rpy:22、65-66、199、210、230、450-452` 与 [DOC:gui.html]、[DOC:translation.html]）→ 照文档抄 `gui.system_font` 到新项目会拿到 undefined ⚠️（`_errorhandling` 路径尤其 ❓）。

---

## 15. 未证实与待实机（诚实清单，全部 ❓/⚠️，交主代理串行验证）

- ❓ 所有渲染外观：`.notdef` 方块长什么样、Twemoji 是否含 `©®™` 字面、emoji 切段的基线/字号偏差、字距负值压死相邻字 —— 全部只读到代码，没跑。
- ❓ `shaper "freetype"` 下 `font_features`/变量字体静默失效的实际后果 ✅（代码事实）+ ⚠️（后果表现）。
- ❓ `splits_from` 复用路径会不会让改语言后的旧折行残留（第 1/6 节）。
- ❓ 文档教的 `define gui.language = greedy` 是否真的立刻 raise（第 5 节）。
- ❓ `subtitle_width` 是否被本机看不见的 C 层消费（第 4 节：Python+Cython 明文里都没有读取点）。
- ❓ 系统字体回退的实际命中（本机 HKLM/glob 扫描结果没打印、也没有打包态运行）；`initsysfonts()` 每次重扫的性能代价 ⚠️ 未计时。
- ⚠️ 上游 `.pyx` 与本机 8.5.3 的 `librenpython.dll` 是否同版本（本机不含 `.pyx/.pyd`，无法对齐；引用的 `annotate_unicode`/`knuth_plass` 语义按 master 读，与本机 `.pxi` 数据结构一致但版本差未核 ❓）。
- ❓ `extras.textwrap()` 是否为可用公开 API（代码在、文档零命中），🔧 用前先在测试工程里确认 `renpy.text.extras` 的 import 路径。
- ❓ U+2060 WORD JOINER、U+202F NARROW NBSP、U+FF1F、U+2019 四个码点的四表类别（早先探针在该处解析失败，未取数）。

---

## 16. 速查（把上面压成可抄的几行）

- 想让中文禁则更强／更松：改 `style.layout`（`tex|subtitle|greedy|nobreak`）与 `style.language`（`unicode|japanese-*|anywhere|western|korean-with-spaces|eastasian|thaic90`），**别**去找 "kinsoku" 开关 ✅。
- 想让某两个词不许断：NBSP；想允许一个词中间断：U+200B；要永久改某类字符：`renpy.language_tailor("、。", "ID")`（BMP 内，越界 raise）✅。
- 想防译文溢出：先按"长词整行溢出＝设计行为"理解，再上 `layout "greedy"`（NVL 提速）／手塞 U+200B／`language "anywhere"`（禁则全废）🔧。
- 想保证 CJK 不缺字：`game/fonts/` 自带字体 + `font_coverage.py` 静态核 cmap；只有跨脚本混排才上 `FontGroup`，且**必须**给 default 字体（否则 raise）✅。
- 想让 `©®™❤` 不换字体：`prefer_emoji False` 或 `emoji_font None`（后者连 emoji 一起失去）✅；想反过来强制整段不切：`{font=…}` 包住（代价：该段 emoji 也不切）✅。
