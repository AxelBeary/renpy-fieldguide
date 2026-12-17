# emoji 是引擎唯一的自动字形回退，`{font=}` 包段会把它关掉

## 适用场景

- 译文里出现 `©®™❤⚠✅` 或 emoji/国旗/键帽，表现成"这一小截颜色/粗细/字号不对""基线跳了""行宽突然变胖"。
- 多语言溢出巡检要判断"一个 emoji 算几个字宽""缺字形是吞掉还是画方块"。
- 想用 `{font=}` 包住原文/译文做混排对照，结果 emoji 反而变味了。
- 想彻底关掉 emoji 换字体（或换掉 Twemoji），需要知道代价与许可。

## 做法

- 认清事实：Ren'Py 的**码点级自动换字体只有 emoji 这一条**（另两条是"逗号名→系统文件名后缀匹配"和"FontGroup 手工区间表"，都不是按缺字触发）→ 缺字形的常规字符不会去找别的字体，直接吃 `.notdef` ⚠️（仓库既有实测 🔁：skills/renpy-vn-translation/scripts/font_coverage.py 头注结论）。
- 触发算法（`create_text_segments`）✅：`required_level = UNQUALIFIED if style.prefer_emoji else UNQUALIFIED + 1`，沿 trie 做**最长贪心匹配**（无回溯），判据 `d[""] >= required_level`，命中就新建 `TextSegment` 并 `nts.font = style.emoji_font` → [SDK:renpy/text/text.py:1219-1282]。
- 等级表实测读数 ✅（`renpy/text/emoji_trie.py`：顶层 1438 根、节点等级直方图 `{0:912, 1:243, 2:9, 3:1029, 4:3944}`、长度>1 的序列 2643 条、最长 10 个码点）：`© U+00A9 / ® U+00AE / ™ U+2122 / ❤ U+2764` **都是 level 1** ⇒ 默认 `prefer_emoji True` 下**这四个也会被切走字体**；`✅ U+2705 / 🈵 U+1F235` 是 level 4；`〓 U+3013 / → U+2192` 不在 trie 根（不切）。
- 关掉/换掉的两个开关：`style … prefer_emoji False`（只切 level≥2，`©®™❤` 回到游戏字体）或 `emoji_font None`（整条自动回退短路）→ [SDK:renpy/common/00style.rpy:174]、[SDK:renpy/common/00style.rpy:175]。
- ⚠️ 最容易踩的一条：**`{font=…}` 会把 emoji 回退整段关掉**——短路条件 `if not ts.default_font or (style.emoji_font is None)`，而 `default_font=False` 的唯一入口就是 `{font}` 标签 → [SDK:renpy/text/text.py:1225]、[SDK:renpy/text/text.py:1491-1496]；官方对 `emoji_font` 的描述"With … no font text tag is in use"与此一致（两路独立 🔁）[DOC:style_properties.html]。
- 副作用要一起记账：每次切 emoji 都新建段 → **段边界处的连字与 pair 字距不会形成**、`{feature:}`/`{axis:}` 逐段生效、`shaper "freetype"` 时 `font_features` 还被整个丢弃（`FTFont(...)` 不收 features）→ [SDK:renpy/text/text.py:1260-1280]、[SDK:renpy/text/font.py:752-757]。
- 巡检口径 🔧：emoji/键帽/国旗是"整块单元"（最长 10 码点、按一段算宽），译文里 level≥1 符号会让一行凭空多一个字体段与一次 shaping 重启；溢出判定按"整块宽度 + 可能不同的基线"来看，别按码点数估。
- 许可记账 ✅：默认 `emoji_font "TwemojiCOLRv0.ttf"` 仍写在 00style.rpy:174 [SDK:renpy/common/00style.rpy:174]，8.6.2 实际随 SDK 的是 `renpy/common/TwemojiCOLRv0.woff2`，由 `config.renamed_files` 把 `.ttf` 名映射过去 [SDK:renpy/config.py:1755]；许可文本 8.6.2 起并入 SDK 根 `LICENSE.txt`（jdecked/twemoji + Emoji-COLRv0；**代码 MIT、图形 CC-BY 4.0**）→ 分发时对 emoji 图形有署名义务；换自有 emoji 字体是许可与字形一致性的双赢 [SDK:LICENSE.txt:246-250]、[DOC:license.html]。

## 出处

- skills/renpy-vn-translation/references/text-wrap-font-fallback.md 第 10 节（ trie 规模、等级采样、阈值与短路条件均由只读探针解出，可复算）。
- [SDK:renpy/text/emoji_trie.py:1-35]、[SDK:renpy/text/text.py:1219-1282]、[SDK:renpy/text/text.py:275]、[SDK:renpy/text/text.py:291]、[SDK:renpy/text/text.py:1491-1496]、[SDK:renpy/common/00style.rpy:174-176]、[SDK:renpy/text/font.py:752-757]。
- [DOC:style_properties.html]（`emoji_font`/`prefer_emoji` 两条原文口径）。
- 交叉：skills/renpy-vn-translation/scripts/font_coverage.py（🔁 缺字＝方块、不会自动换字体）；techniques/i18n--系统字体回退按文件名后缀匹配且枚举序压过逗号顺序.md（另两条非自动回退路线）。

## 验证状态

- ✅ 静态一手：trie 规模与逐码点等级、阈值算式、短路条件、`default_font` 的两处赋值、emoji 字体路径与许可文本。
- ⚠️ 机制推断：最长贪心无回溯带来的"整串按非 emoji 放过"、段边界导致连字/字距丢失。
- ❓ 未实机：`©®™❤` 在 TwemojiCOLRv0 里到底画成 emoji 还是 `.notdef`、emoji 的实际宽度与基线偏移、`prefer_emoji False` 的视觉差、`shaper "freetype"` 下 features 失效的表现（`hbfont/ftfont` 编译进 `librenpython.dll`，本机无 `.pyx` 可核）。

## 反例

- 反例 1｜"© 是我的版权符，凭什么被换成彩色图标"：默认配置下 level-1 就会被切走，根因是 `prefer_emoji True`，不是样式被覆盖也不是字体文件坏了。
- 反例 2｜用 `{font=NotoSansSC-Regular.ttf}` 包住整句中文以求"字体统一"，结果句中 emoji 全部消失/变方块：`{font}` 段关掉了 emoji 回退 ✅，缺字形就落到该字体自己的 cmap 上。
- 反例 3｜"引擎会像浏览器那样逐字回退字体"：不会；除 emoji 外没有任何逐码点自动回退，要么 FontGroup 手工登记，要么 tofu。
- 反例 4｜把 `emoji_font` 设成 None 来"关掉 emoji"：连带关掉全部自动 emoji 处理（包括真正需要 emoji 字体的场景），且 lint 对 `emoji_font is None` 直接豁免、不再验文件 ✅ [SDK:renpy/lint.py:721]；正解优先 `prefer_emoji False`。
- 反例 5｜只换 `emoji_font` 文件名不查许可：Twemoji 图形是 CC-BY 4.0，署名义务随分发走，别只在 LICENSE 里写 MIT。

## 升级条件

- 主代理实机截一张 `©®™❤⚠✅🈵` 多语言对照图，把"level-1 是否真被切、切后外观"从 ❓ 升到 ✅；若发现 `©` 在 Twemoji 里缺字面，直接补一条"必坑"到本卡反例。
- 若项目确实需要"逐码点自动回退"（如繁简混排 + 生僻字），把 FontGroup 区间表做成脚本化生成器（从 cmap 反推区间），并在 skills/renpy-vn-translation/scripts/ 落一件工具，本卡改指向那件工具。
- 若上游给常规文本加了码点级回退（或 `textsupport` 暴露相关开关），本卡的"emoji 是唯一自动回退"结论作废，须整节重写并订正库房第 10 节。
