# 中文禁则默认已生效：language 只选断点表，layout 才选挑缝法

## 适用场景

- 译文（中文/日文）出现"标点跑到行首/行尾被拆开""该行明明放得下却提前折""长词整行溢出"，要判断该动哪个旋钮。
- 有人提议"中文必须把 `gui.language` 设成 `japanese-*` 才有禁则"，需要判定真伪。
- NVL 模式或气泡框要提速/要防溢出，考虑 `greedy` / `nobreak` / `subtitle` 之间的取舍。
- 多语言项目想在入库前**不启动引擎**就预览一行会不会断错。

## 做法

- 记住两级管线是分开的两把钥匙：`style.language` 决定"哪些缝隙可断"（选哪张断点表、调哪个 annotate），`style.layout` 决定"挑哪几条缝"（tex/subtitle/greedy/nobreak），写错任一值都是 `raise`，不会静默退化 → [SDK:renpy/text/text.py:869-898]。
- 中文禁则**默认就在生效**：默认 `language "unicode"` 走的表里，`。、」】）`＝`CL`、`「【（`＝`OP`，而规则矩阵判据 `ID/CL=^`、`OP/ID=^`、`ID/EX=^` 就是"禁止在这些缝隙断"→ 不需要为了中文去设 `japanese-*`（机制与逐码点读数见库房第 2–3 节）。
- `japanese-strict/normal/loose` 实际只管日文小假名/长音/々/・ 与拉丁 `! ? % : ; £ …`（三档差异只有 64/39 个码点，中文标点区四表一致）→ 给纯中文段落换这三档，改的是日文细节，不是中文禁则。
- 想"不许断"：在词间塞 NBSP（U+00A0→`GL`，判据 `%`＝断点回退到上一个空格）；想"允许断"：塞 ZWSP（U+200B→`ZW`，`ZW/ID=_`）；想永久改某类字符：`renpy.language_tailor("、。", "ID")`（仅 BMP，越界直接 raise）。
- 想提速：写 `layout "greedy"`（`style nvl_text: layout "greedy"`），**不要**写 `language "greedy"`；`subtitle` 与 `tex` 的差别只在末行是否参与参差惩罚（居中字幕/对白框用 `subtitle`）。
- 免渲染预览（静态巡检）：`renpy.text.extras.textwrap(s, width=78)` 直接返回断行结果列表 → [SDK:renpy/text/extras.py:275]、[SDK:renpy/text/extras.py:312-314]；它硬编码用 `japanese-normal` 表，跨语言复用时必须知道这一点。

## 出处

- skills/renpy-vn-translation/references/text-wrap-font-fallback.md 第 1–6 节（本队一手蒸馏，含四张 131072 项断点表与 29×29 矩阵的解表读数）。
- [SDK:renpy/text/text.py:862-898]、[SDK:renpy/text/text.py:869-884]（language→annotate 分派）、[WEB:https://raw.githubusercontent.com/renpy/renpy/master/renpy/text/linebreak.pxi]（8.6.2 SDK 已不分发 `linebreak.pxi` 明文，CLASSES 与四张断点表见上游源）、[SDK:renpy/common/00style.rpy:140]、[SDK:renpy/common/00style.rpy:163]、[SDK:renpy/common/00compat.rpy:313-315]、[SDK:renpy/text/extras.py:275]。
- [DOC:style_properties.html]（`language`/`layout` 合法值枚举，"The three Japanese breaking modes are taken from the CSS3 text module"）、[DOC:text.html]（推荐 `japanese-normal` 起点、`renpy.language_tailor()` 配置折行）、[DOC:other.html]（`language_tailor` 的 cls ＝ UAX #14 Table 1 类别）。
- 官方**没有** "kinsoku" 这个词（8.5.3 的 113 页与 8.6.2 的 117 页 + `.py`/`.pxi` + `.rpy`/`.rpym` 四通道零命中，8.6.2 复核 `kinsoku` 仍 0/0/0/0；阳性对照：同口径命中 `{rt}`×6、`{rb}`×3）；官方口径是 "line breaking / linebreaking class" ＋ UAX #14 ＋ CSS3 三档。

## 验证状态

- ✅ 静态一手：分发链、四张表长度（841 与 4×131072）、矩阵抽样判据、四表逐码点类别差异（64/39/722，中文标点区差异 0–1）全部由脚本解出、可复算。
- ⚠️ 机制推断：改 `language` 后同一 Text 对象是否重算折行（`splits_from` 会整段跳过 annotate+layout）。
- ❓ 未实机：任何断行外观、`gui.language = greedy` 的实际崩溃、`extras.textwrap()` 的可用性（8.5.3 的 113 页与 8.6.2 的 117 页文档均零命中；但源码在位 [SDK:renpy/text/extras.py:275] `def textwrap(s, width=78, asian=False)`，别写成"不存在"）。

## 反例

- 反例 1｜"中文必须设 `japanese-*` 才有禁则"：错。中文标点在所有表里都已是 `CL/OP/QU`，默认 `unicode` 就管；换档只动日文与拉丁标点。
- 反例 2｜照官方 text.html 抄 `define gui.language = greedy`：`greedy` 只在 layout 链上，language 链无分支 → 预期 `Unknown language: greedy`（文档此处与代码冲突，已在库房第 5 节登记）。
- 反例 3｜给中文段落设 `language "western"`：`annotate_western` 只承认空格/ZWSP 作断点，中文整段没空格 → 不折行、直接横向溢出，症状看着像"字体太大"。
- 反例 4｜把"行尾多出的半个句号"当 bug 报：`CL/CP → SPLIT_IGNORE` 是悬挂标点设计，bounds 巡检要按"允许越界一个标点宽度"处理。
- 反例 5｜指望 `subtitle_width` 控字幕宽度：该属性在可核对的 Python/Cython 明文里只被设置、没有读取点，文档也未列 → 空操作。

## 升级条件

- 主代理收口实机：用同一句中文长译文在 `unicode / japanese-normal / western / anywhere` × `tex / greedy` 六种组合下截图，把"断点位置差"落成基线，把本卡的 ⚠️/❓ 升到 ✅。
- 若确认 `splits_from` 会残留旧折行 → 追加一条"改 language 后必须换交互/重建 displayable"的操作步骤，并回写库房第 1/6 节。
- 若 `extras.textwrap()` 实测可用 → 把它接进 skills/renpy-vn-translation/scripts/ 的译文巡检（预折行宽度报警），并在 SKILL.md 加一行路标（由主代理统一加）。
- 出现真实项目需求"按语言切断点表"时，补一节把 `renpy.language_tailor()` 的可用 cls 名（来自上游 `linebreak.pxi` 的 `CLASSES` 名表 / UAX #14 Table 1 → [WEB:https://raw.githubusercontent.com/renpy/renpy/master/renpy/text/linebreak.pxi]、[DOC:other.html]；8.6.2 入口别名见 [SDK:renpy/text/text.py:3193]）列成速查。
