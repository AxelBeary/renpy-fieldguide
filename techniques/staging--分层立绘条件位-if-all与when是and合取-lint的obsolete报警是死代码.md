# 分层立绘条件位：if_all/if_not 与 when 是 AND 合取、lint 的 obsolete 报警是死代码

> L-RPYC 队 2026-10-10 产出。事实源＝官方 8.5.3 SDK 里只有编译产物的 `00layeredimage.rpyc`：unrpyc 还原明文与仓库外工作区随附的 `_ren.py` 逐行对齐，下述行号两侧同值。本批按并行期纪律**未跑引擎**，行为类结论一律标 ⚠️/❓。

## 适用场景
- 写/改 `layeredimage` 块时决定「这一层什么时候露出来」：`when` 与 `if_all`/`if_any`/`if_not` 到底怎么组合、能不能引用 Python 变量。
- 排查「属性明明给了、层却不出现」或「老代码里的 `if_all` 要不要改」。
- 用 `auto` 组做「丢一张图就自动多一个属性」的免维护纸娃娃；判断 `auto` 与 `prefix`/`multiple` 能否同用。
- 不适用：属性→层的通用语法与 When 家族类名清单（已在 `skills/renpy-script/references/staging-syntax.md` §9，含 14 个类名行号）；不适用「一条恒真兜底」的条件切图（那是 `techniques/staging--条件切图的三条静默坑-顺序即优先级-默认不预取-全不中只在开发模式报错.md`）。本卡只补**条件位的判定语义与三处死代码/互斥坑**。

## 做法
1. **四个条件位是 AND 合取，不是四选一**。层判定只在 `Layer.check(attributes)` 一处：`when` 先判（不中即 False），再 `if_all` 逐个「必须在属性集里」，再 `if_any`「一个都不在才 False」，最后 `if_not`「有一个在就 False」，全过才返回 True [SDK:renpy/common/00layeredimage_ren.py:255-275]。所以官方给的等价换写成立：
   `if_any [a,b]` + `if_all [c,d]` + `if_not [e,f]` ⇔ `when ( a or b ) and c and d and not ( e or f )` [DOC:layeredimage.html]。
2. **`when` 与 `if_*` 的取址层不同**（这条决定能不能引用游戏变量）——同一处属性派发写死了两类去向 [SDK:renpy/common/00layeredimage_ren.py:839-860]：
   - `when` → **parse 期**用 `When.parse(l)` 建成布尔表达式树，叶子只能是**图像名成分（属性名）**，不吃 Python 表达式 [SDK:renpy/common/00layeredimage_ren.py:170-230]；关键字只有 `or`/`and`/`not`/括号（源码里 `|`、`&`、`!` 三种符号写法是**注释掉的**，别照抄）。
   - `if_all`/`if_any`/`if_not` → **存进 `expr_properties`**，`l.require(l.simple_expression)`，到 execute 期才 `eval` [SDK:renpy/common/00layeredimage_ren.py:843-844,905]。⇒ 它们吃任意 Python 表达式，返回值须是**属性名字符串或字符串列表**（构造函数对三个位都跑 `renpy.easy.to_list` [SDK:renpy/common/00layeredimage_ren.py:248-250]）。要「按游戏变量挑属性名」时才用它们；纯属性布尔式一律 `when`。
3. **覆盖顺序**（组属性与属性属性谁赢）：`组 properties | 属性 final_properties | {k: eval(v) for expr_properties}`，右侧覆盖左侧 [SDK:renpy/common/00layeredimage_ren.py:902-906] ⇒ **属性级的 `if_*`（expr 档）压过组级的一切**。唯一例外是 `when`：组级与属性级都有 `when` 时不是覆盖，而是 `WhenAnd` 合取 [SDK:renpy/common/00layeredimage_ren.py:896-898]。
4. **`auto` 是扫「图像名」不是扫文件**：组带 `auto` 时，先用 `format_function(what="auto group attribute", name=立绘图名, group=组名, variant=变体, attribute="")` 拼出一个**名字前缀模式**，再遍历 `renpy.list_images()`，去掉前缀后 `split()` **只取第一个词当属性名，且带剩余词的候选会被丢弃** [SDK:renpy/common/00layeredimage_ren.py:1016-1034]。⇒ 模式串即 `立绘名_组名_变体_`，`prefix` 会再插一段（`Attribute` 构造里 `attribute = prefix + "_" + attribute` [SDK:renpy/common/00layeredimage_ren.py:367-368]，命名拼装规则见 `format_function` [SDK:renpy/common/00layeredimage_ren.py:97-118]）；而 **`image_format` 对 auto 组不生效**（官方 docstring 自己注明「This is not used by auto groups, which look for images and not image files」[SDK:renpy/common/00layeredimage_ren.py:571]）——想把 auto 指到子目录，只能靠图像自动发现/`Image` 声明把名字注册进图像表，别指望 `image_format`。
5. **`auto` × `multiple` 互斥，两条不同路径拦你**：匿名 multiple 组加 `auto` → **parse 期直接 error**（`Group None cannot be multiple and auto at the same time.`，报错串里组名固定印成 `None`，别按字面去找叫 None 的组）[SDK:renpy/common/00layeredimage_ren.py:1097-1108]；具名组同时写 `auto` + `multiple` → **lint 期 error** [SDK:renpy/common/00layeredimage_ren.py:1395-1398]。合法组合只剩「具名组 + auto（不写 multiple）」。
6. `layeredimage` 是 **init 期的 block 语句**（`register_statement(..., init=True, block=True)` [SDK:renpy/common/00layeredimage_ren.py:1432-1439]），子块关键字只有 `attribute`/`group`/`if`/`always`/`pass` + 属性行 [SDK:renpy/common/00layeredimage_ren.py:1360-1386]；顶层可写的属性面由七组 frozenset/set 常量决定（`ATL_PROPERTIES`/`FIXED_PROPERTIES`/`BASE_PROPERTIES`/`LAYER_PROPERTIES`/`ATTRIBUTE_PROPERTIES`/`GROUP_BLOCK_PROPERTIES`/`GROUP_INLINE_PROPERTIES`/`CONDITION_PROPERTIES`/`ALWAYS_PROPERTIES`）[SDK:renpy/common/00layeredimage_ren.py:22-43] —— 想知道「某属性位在哪一级合法」查这几行即可，别试错。

## 出处
- 一手：官方 8.5.3 `renpy/common/00layeredimage.rpyc`（无 `.rpy`）经 `tools/vendor/unrpyc/unrpyc.py` 还原，与同目录 `00layeredimage_ren.py`（明文，1517 行）逐行对齐，行号一致；本卡只总结判据与方法，还原明文不进仓库。
- 官方文档口径：[DOC:layeredimage.html]（"These statements are deprecated, but ... These still work, but when is preferred." + 上面的换写等价式）。
- 仓库既有同题：`skills/renpy-script/references/staging-syntax.md` §9（类名/行号清单，不含判定语义）、`techniques/staging--条件切图的三条静默坑…`（其反例节已注明 LayeredImage 内部依赖条件切图）。

## 验证状态
- ✅ 一手读码（本机 8.5.3）：四条件位 AND 合取的判定顺序、`when` 走 parse 期建表达式树且叶仅属性名、`if_*` 走 execute 期 eval、覆盖合并顺序、`when` 组属级 `WhenAnd` 合取、auto 扫 `renpy.list_images()` 且只取首词、auto×multiple 两处拦截、`image_format` 不参与 auto。
- 🔁 两路独立实证：unrpyc 还原明文与 SDK 随附 `_ren.py` 明文互为独立通道，逐行对账一致（行号相同、差异仅为 unrpyc 丢注释与许可头）。
- ⚠️ 存疑（未实测）：上述判定顺序在真实渲染里的表现、`if_all` 传非列表返回值的报错形态。
- ❓ 未证实：并行期禁跑引擎，本卡**没有任何一条实跑读数**；「`when` 不吃 Python 表达式」是源码层定案，但写错时的具体 lexer 报错文本未取。

## 反例
- **别把「lint 不报」当「没用废弃位」**：`lint_layeredimage` 里那三条 `if_any/if_all/if_not is obsolete, use "when" instead` 被包在 **`if False:` 死代码块**里，整段永不执行（同块还注释列出了「obsolete but work」清单：`if_*`、被引号包的 `prefix`/`variant`、具名 multiple 组）[SDK:renpy/common/00layeredimage_ren.py:1400-1430]。⇒ 老工程里的 `if_all` 迁移**不会有任何报警牵引**，要清理只能自己扫；新写用 `when`。
- 别用 `when` 表达「按好感度/开关变量决定露哪层」：`when` 只认属性名。要么把变量翻译成属性（`show eileen happy` 时给够属性），要么退回 `if_all <Python 表达式>`（execute 期求值，代价是每次构造都 eval 一次且绕过 parse 期检查）。
- 别给 auto 组配 `image_format` 想「自动去 sprites/eileen/ 找图」（第 4 条），也别指望 auto 能吃多词图像名（首词之后还有词的直接跳过，表现是「图在盘上、属性却不出现」）。
- 别把匿名组的 auto/multiple 报错按字面找「叫 None 的组」（第 5 条）。
- 本卡自身反例：若只读官方文档而不读实现，会以为 `if_all` 是「属性名字面量列表」，从而把 `if_all conf.get("outfit")` 这类写法当非法——实际它是 expr 档，合法且延迟求值。

## 升级条件
- 主代理收口串行实机：一份夹具同时写 `when` + `if_all` + `if_not` 三层条件、一条 auto 组、一条具名 multiple+auto 组，取 lexer/runtime 真实报错文本，把 ⚠️/❓ 升 ✅ 并把报错串补进 `skills/renpy-script/references/staging-syntax.md` §9。
- 把「`if_all`/`if_any`/`if_not` 出现即提示迁移 `when`」做成自建静态检查（官方 lint 那条是死代码，指望不上），并入 `skills/renpy-deep-scan` 的只读扫描面。
- 若官方某版把 `|`/`&`/`!` 三写法从注释转为实装（`WhenOr/WhenAnd/WhenNot.parse` 内），第 2 条口径需即时订正。
