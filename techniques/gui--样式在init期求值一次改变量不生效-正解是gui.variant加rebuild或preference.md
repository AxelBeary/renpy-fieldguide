# 样式在 init 期只求值一次，运行时改变量静默不生效；官方解药是 `@gui.variant` + `gui.rebuild()` 或 `gui.preference()`

## 适用场景

- 写了 `style.button_text.size = my_size`，之后在运行时改 `my_size`，
  **界面纹丝不动，也不报错**。
- 想做"玩家可调字号 / 可调按钮高度 / 随设置变化的界面"，发现改样式源头没用。
- 切语言后界面字体、字号该变却不变，或反过来"切回来还是错的"。
- 想搞清楚为什么官方 GUI 模板里那些 `gui.text_size` 变量能被玩家设置界面改动——
  **它不是靠改变量生效的**。

不适用：改**屏变量**（`SetScreenVariable` 那族）是另一回事，那个是运行时生效的；
本卡只管 **style 属性**与 **gui 常量**。

## 做法

### 先认清为什么会"不生效"

样式定义写在 `init python:` 块里，**表达式在 init 那一刻求值一次，结果被存进样式表**。
之后你改的那个变量跟已经存进样式表的值**再无任何关联**。
⇒ 运行时改变量 = 改了一个没人再读的变量。**这不是 bug，是求值时机。**

### 三条官方通路，按代价从低到高选

**通路 A：改变量 → 改成"选哪个样式"（最轻，多数场景够用）**

不要试图改样式的属性值，而是**预先定义好几个样式**，运行时切换**用哪个样式**。
样式名可以是变量，所以这一招零成本：

```renpy
style small_btn is button: size 18
style big_btn   is button: size 28

# 运行时只换名字，不换属性
default ui_btn_style = "small_btn"
textbutton "开始" style ui_btn_style
# 想变大：$ ui_btn_style = "big_btn"   ← 这一步会立刻生效
```

**通路 B：`gui.preference()` —— 官方的"玩家可调 GUI 值"系统**

引擎自带一套存在 `persistent` 里的 GUI 偏好机制（`persistent._gui_preference`
与 `persistent._gui_preference_default`），配套 `gui.preference(name, default=...)`
读取。**默认值必须在第一次使用时给出**（官方 docstring 明写）。
要做"设置界面里拖一下就改界面尺寸"，这是正路，别自己造 persistent 字段。

**通路 C：`@gui.variant` 装饰器 + `gui.rebuild()` —— 真要重算样式时才用**

官方提供了一个专门的重建钩子：

- **`@gui.variant`** 是个装饰器，官方 docstring：
  "causes a function to be called when the gui is first initialized,
  **and again each time the gui is rebuilt**"。
  ⇒ 把"根据当前设置重算样式属性"的逻辑装进这个装饰器，它就会在每次重建时重跑。
- **`gui.rebuild()`** 触发重建。实现是
  `renpy.translation.change_language(_preferences.language, force=True, rebuild=True)`
  再 `restart_interaction()`。
  ⚠️ **官方 docstring 自己标了 "Note: This is a very slow function."**
  ⇒ **绝不能每帧调、不能在 hover/拖动回调里连调**，只能在"玩家按下确认"这种低频点上调。

重建链的内部机制（解释了为什么必须走这条路）：
`change_language` 会调 `_apply_rebuild()`，它先备份 `variant_functions` 列表，
执行 `renpy.ast.redefine(["store.gui"])`（**重新求值 gui 模块**），
再把备份的注册表恢复回去、逐条重跑匹配当前 variant 的函数。
⇒ 只有这条链才会让样式源头被重新求值；**单纯改变量绕不过它**。

### 选路口诀

| 需求 | 走哪条 |
|---|---|
| 就两三种固定外观来回切 | **A**（换样式名） |
| 玩家可调、要存盘、要默认值 | **B**（`gui.preference`） |
| 连续值驱动大量样式属性、非重建不可 | **C**，且**必须低频触发** |

## 出处

- `[SDK:renpy/common/00gui.rpy]` — `variant_functions` 注册表、
  `def variant(f, variant=None)`（`:doc: gui`，"…and again each time the gui is rebuilt"）、
  `def _apply_rebuild()`（docstring："Called by renpy.translation.change_language to rebuild
  the gui when the language changes"，内含 `renpy.ast.redefine(["store.gui"])`）、
  `def rebuild()`（`:doc: gui`，"Rebuilds the GUI. Note: This is a very slow function."）、
  `def preference(name, default=...)`（`:doc: gui_preference`，
  后端是 `persistent._gui_preference` / `_gui_preference_default`，
  "The default value must be given the first time the preference is used"）
- `[SDK:renpy/translation/__init__.py]` — `change_language(language, force=False, rebuild=False)`
  的 `rebuild` 参数语义，以及 `run_blocks()` 里对 `renpy.store.gui._defaults` 的备份-恢复
- 社区一手：renpy.cn 掘金批 tid 224（P1b 登记）——"每个界面下的样式只在载入时求值一次，
  运行时把变量写进样式不生效"。**观察正确，但帖内未给出官方解药；本卡补齐三条通路。**
- 查重：本仓 `techniques/` 与 `skills/renpy-ui` 此前只记了
  "样式只能在 init 期定义"这一半（见 `skills/renpy-ui/references/styles-gui.md` 一族），
  **没有一张卡给出"那运行时怎么办"**。
- ⚠️ **本卡曾差点臆造 API**：写作过程中先按记忆写了 `SetStyleProperty`，
  回全量文档与引擎源码双查**均零命中**（8.6.2 四通道复核 `SetStyleProperty`/`SetStyleKey` 仍 0/0/0/0；阳性对照 `SetScreenVariable` 0/14/20/34，旧口径 24 处），
  `SetStyleKey` 同样零命中。⇒ 运行时改样式**没有**这样一个动作，正解是上面三条。
  参见 `qa--臆造API名黑名单-写config或renpy前先在SDK-grep.md`。

## 验证状态

⚠️ **混合可信度，按条分标**：

- ✅ **一手（源码级，8.5.3.26051504 / 2026-09-28）**：
  `gui.variant` / `_apply_rebuild` / `gui.rebuild` / `gui.preference` 四个定义与其
  docstring 措辞（含 "very slow" 警告）、`redefine(["store.gui"])` 这一步，均逐行读到。
  "样式在 init 求值一次"由样式定义位于 `init python` 这一结构事实支撑。
- ❌ **`SetStyleProperty` / `SetStyleKey` 不存在**——8.6.2 四通道复核仍 0/0/0/0，带阳性对照。
- ❓ **三条通路均未实机验证**：本批没有跑过"注册 `@gui.variant` 后调 `rebuild()` 看样式变了"，
  也没有验证 `gui.preference` 的默认值时序约束。
  ⇒ 落地前请先做一次最小复现，尤其通路 C 的**耗时**要自己量一次再决定用在哪儿。
- ⚠️ **通路 A 是标准做法但本批未独立复现**——它依赖"样式名可以是变量"这一既有事实，
  本仓 `skills/renpy-ui` 已有相关记载。

## 反例

1. **不要在 `hovered` / `pressed` / 拖动回调里调 `gui.rebuild()`**。
   官方明标 very slow，这类高频入口会直接把帧率打没。
   要即时反馈就走通路 A（换样式名）或 B。
2. **不要指望 `renpy.restart_interaction()` 能重算样式**。
   它只重启交互、重跑屏，**不重新求值 init 期的样式定义**——重建样式的是
   `redefine(["store.gui"])` 那一步，由 `change_language(..., rebuild=True)` 触发。
   这是最容易误用的一条：症状是"我明明重启交互了还是没变"。
3. **不要给 `gui.preference` 在第二次调用时才传 `default`**。
   官方约束是"默认值必须在使用该偏好的第一次给出"，违反会拿不到预期默认。
4. **不要用 `@gui.variant` 装饰器去写"每次重建都读盘/建对象"的重活**。
   它会在**每次**重建时跑（包括切语言），把昂贵计算放进去等于给每次切语言加时延。
5. **不要把本卡结论推广成"运行时什么都改不了"**。
   屏变量（`SetScreenVariable` 族）、`persistent`、图像切换、条件样式选择都是运行时生效的。
   本卡只针对"init 期求值一次并固化进样式表"这一类。
6. **别自己造 `SetStyleProperty` 这类名字**。运行时改样式的官方路径是"重建"，不是"setter"——
   找不到 setter 是设计如此，不是漏了个函数。

## 升级条件

- 若官方补出真正的运行时样式属性 setter，通路 A/B/C 的取舍需重写；
  升级判据 = 在 `screen_actions` 文档里能搜到 `SetStyle` 开头的动作。
- 与 `i18n--字体覆盖必须用translate-style块gui变量法在8.5.3实测不生效.md` 是**同族**：
  那张讲"切语言时的样式覆盖该写在哪"，本卡讲"运行时改样式该怎么办"。
  两张都属"样式求值时机"一族，攒够三张（加上 `skills/renpy-ui` 的"style 只能在 init"那条）
  应合并成一张"样式求值时机与运行时改外观"卡，或升进 `skills/renpy-ui` 的样式参考页
  （**技能权威源在 `~\.agents\skills\`，须在能写该目录的会话里做**）。
- 若后续实测量化了 `gui.rebuild()` 的耗时，本卡通路 C 应补一个具体数字与"可接受的触发频率"判据。
