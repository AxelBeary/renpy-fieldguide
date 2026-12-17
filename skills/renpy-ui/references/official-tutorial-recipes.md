# 官方示例工程一手配方（style 与 screen displayable 两条 UI 主线）

> 触发：要照抄"官方亲手怎么写"的 style 组合 / 内置 screen displayable 用法 / 唯一那个 CDD 的排布时读这份。
> 事实源：本机 SDK `<RenPySDK>\tutorial\game\`（只读）。锚点制式：示例代码与引擎源码用 SDK 制式逐行锚（文件段形如 `tutorial/game/<课名>.rpy` 或 `renpy/<路径>.py`），例：`[SDK:<文件>:<行>]`；官方文档用 DOC 制式，例：`[DOC:页.html]`。本文行内所有此类锚都已按此制式实例化为**真实可翻**的具体文件行号。
> **本文件与兄弟参考的分工**：属性目录/语法目录在 `styles-gui.md`（最常用属性表）、`screen-language.md`（组件语法表）；CDD 契约与 self 卫生在 `custom-displayables.md` 与 `renpy-extend/references/displayable-and-render.md` §1。本文件**只补"文档不给、只有官方示例代码里才见得到的写法组合"**，逐条挂示例行号，不复述属性表。
> 标注：✅一手（读示例原文/SDK 源码）/ ⚠️存疑 / ❓未实机（并行期禁跑引擎，行为类一律不写"实测生效"）。

## 0. 先读：官方对这份示例的定性（决定采不采的总闸）

`script.rpy` 第 1–8 行官方自陈：tutorial 工程"**本体是 fairly bad example of Ren'Py programming style**——里面演示的例子是好例子，但为了便于展示，外壳做了一些 non-standard high-level things；想要规范范本请去看 The Question"。[SDK:tutorial/game/script.rpy:1-8] ✅

⇒ 采法总则：**只采 `example:` 块里那段可抄代码本身**，不采外壳机制（`example` 自定义语句、`Section`/`Tutorial` 数据驱动菜单、`call expression`、`reset_example()`、move_before/move_after 自动走位）。外壳是教学脚手架，进不了产品配方（见 §6 裁决）。

## 1. style 主线：文档不讲、示例里才见的写法组合

`indepth_style.rpy` 全 1095 行是官方 style 属性"活教材"。下面每条是**组合/动机/搭配约束**，`styles-gui.md` 的属性目录里没有对应说明。

### 1.1 以 `style "empty"` 起底重建一个 textbutton
```renpy
textbutton _("Button 2"):
    style "empty"          # 不是继承覆盖，是从零重建按钮本体样式
    text_style "empty"     # 内文也同时起底
    xminimum 240
    ypadding 2
    background RoundRect("#003c78")
    hover_background RoundRect("#0050a0")
    text_color "#c8ffff"
    text_xalign 0.5
```
[SDK:tutorial/game/indepth_style.rpy:22-35] ✅ 要点：把按钮**和内文一起**置 `empty` 才干净；再手挑属性重搭，`RoundRect` 直接当 background 免贴图。这是"完全替换 GUI 默认外观"的最短路径，比建一堆 `is` 子样式轻。

### 1.2 `text_` 前缀穿透内部 text，且 `text_style` 可整块换内文样式
- `text_color` / `text_hover_color` 作用到 textbutton 内部那块 text：[SDK:tutorial/game/indepth_style.rpy:126-128] ✅
- `text_xalign 0.5` 只管内文在按钮里的对齐，与按钮自身 `xalign` 分离：[SDK:tutorial/game/indepth_style.rpy:33] ✅
- `text_style "example_button_text"` 整块指定内文样式名：[SDK:tutorial/game/indepth_style.rpy:564] ✅

### 1.3 `is default` 逃逸本项目 GUI 继承，取纯净基线
```renpy
style example_button is default:
    idle_background Frame("idle_background.png", 10, 10, tile=True)
```
[SDK:tutorial/game/indepth_style.rpy:585-587] ✅ 官方原话（第 593 行）："它从 **default** 继承，而不是从**本游戏 GUI 里被定制过的 button**继承"。⇒ 想摆脱 gui.rpy 预设、拿到引擎最原始外观再自己搭，显式写 `is default`（`styles-gui.md` 只给了 `is` 的语法，没给这个"逃逸 GUI"的动机）。

### 1.4 逐层特化的 style 家族链（示例把同一 button 叠了 8 层）
`example_button → oddly_padded_button → padded_button → margin_button → sized_button → xfill_button → foreground_button → beep_button → focus_mask_button`，每层只加一两个属性：[SDK:tutorial/game/indepth_style.rpy:604-673] ✅
- 四向 padding 全写：`left/right/top/bottom_padding` [604-608]；简写 `xpadding/ypadding` [616-617]
- `ymargin`/`margin` 系是**背景外**空间，padding 是**背景内**：[SDK:tutorial/game/indepth_style.rpy:624-629] ✅
- `size_group "example"` 让同组按钮尺寸一致：[SDK:tutorial/game/indepth_style.rpy:634] ✅
- `foreground` + `selected_foreground` 两张图做勾选/高光装饰：[SDK:tutorial/game/indepth_style.rpy:652-653] ✅
- `hover_sound`/`activate_sound` 是 button 专属：[SDK:tutorial/game/indepth_style.rpy:663-664] ✅
- `focus_mask True` 只对非透明区响应聚焦：[SDK:tutorial/game/indepth_style.rpy:673] ✅

### 1.5 五种状态前缀的一屏实战
```renpy
style styled_button_text:
    idle_color "#c0c0c0"
    hover_color "#ffffff"
    insensitive_color "#303030"
    selected_idle_color "#e0e080"
    selected_hover_color "#ffffc0"
```
配 frame 的 `style_prefix "styled"`，让 `styled` 前缀整族生效：[SDK:tutorial/game/indepth_style.rpy:207-219] ✅（`styles-gui.md` §状态搜索顺序给了优先级表；这里给的是"用 style_prefix 把五色一次性挂上去"的落法）。

### 1.6 多行文本右对齐要 textalign 与 xalign **同设**
```renpy
style right_text:
    textalign 1.0
    yalign 1.0
```
[SDK:tutorial/game/indepth_style.rpy:449-455] ✅ 官方点破（第 445 行）：textalign 只管**显示框内**多行分布，不改 displayable 自身位置，"常要把 textalign 和 xalign 设成同一个值"。居中版同理 `textalign 0.5`：[SDK:tutorial/game/indepth_style.rpy:439]

### 1.7 outlines 阴影配方 + 把 text 当图塞进 fixed 做大标题
```renpy
text "Ren'Py":
    font "DejaVuSans.ttf"
    size 80
    outlines [ (2, "#333", 0, 0) ]
```
[SDK:tutorial/game/indepth_style.rpy:945-950] ✅ 元组语义 `(宽, 色, x偏, y偏)`；偏移非零即阴影。文本 style 演示：`outlines [ (1, "#408040", 0, 0) ]` [SDK:tutorial/game/indepth_style.rpy:420]

### 1.8 layout 换行算法与 subtitle 三件套
- `layout "nobreak"` 整段不折行：[SDK:tutorial/game/indepth_style.rpy:501] ✅
- `layout "subtitle"` 要配 `xalign 0.5` + `textalign 0.5` 才出居中字幕效果：[SDK:tutorial/game/indepth_style.rpy:509-513] ✅

### 1.9 adjust_spacing——只在玩家缩放窗口才显形的旋钮
```renpy
style adjust_true_text:
    adjust_spacing True   # 相对间距，缩放窗口字会挪位
```
[SDK:tutorial/game/indepth_style.rpy:482-497] ✅ 官方自陈"very subtle, only matters when a player resizes the window"——正常分辨率下看不出差别，别为它调半天。

### 1.10 竖排两法：`vertical True` 与"横图 rotate 生竖图"
- 竖排文本 style：`vertical True` + 小 size：[SDK:tutorial/game/indepth_style.rpy:528-530] ✅（"为亚洲特殊字体准备"）
- 竖 bar 素材免另绘：`image bar empty idle vertical = Transform("bar empty idle", rotate=90, rotate_pad=False)`：[SDK:tutorial/game/indepth_style.rpy:733-736] ✅ **`rotate_pad=False`** 是关键，否则旋转后留空白包围盒。

### 1.11 bar 族全套样式（`styles-gui.md` 未展开的一族）
- `left_bar/right_bar`（+ `hover_` 变体）默认**整幅渲染再按值裁切**：[SDK:tutorial/game/indepth_style.rpy:763-775] ✅ 官方原话第 775 行。
- `bar_invert True` 值改画在右侧（左右素材可能要换）：[SDK:tutorial/game/indepth_style.rpy:781-790] ✅
- `bar_resizing True` 素材被**拉伸**表示值，而非整幅裁切：[SDK:tutorial/game/indepth_style.rpy:794-804] ✅
- `thumb` + `base_bar`（=左右同一件）做滑块把手；`left_gutter`/`right_gutter` 留出两端不可拖拽的边距：[SDK:tutorial/game/indepth_style.rpy:808-825] ✅
- `bar_vertical True` 竖 bar，属性名 left/right→top/bottom：[SDK:tutorial/game/indepth_style.rpy:837-843] ✅
- `unscrollable`（滚动条完全不能动时）三档：默认显示 / `insensitive` / `hide`（隐藏但占位）：[SDK:tutorial/game/indepth_style.rpy:854-856] ✅ 官方说这条"没法在这里演示"。

### 1.12 box / grid / fixed 布局旋钮
- `first_spacing`（只加在**第一与第二子之间**，标题与正文不同间距时用）：[SDK:tutorial/game/indepth_style.rpy:992-998] ✅
- `box_reverse` 反序；`box_wrap` 换行装箱（配 spacing+xfill）：[SDK:tutorial/game/indepth_style.rpy:1003,1025] ✅
- grid 独有 `xspacing`/`yspacing`（区别于 box 的 spacing）：[SDK:tutorial/game/indepth_style.rpy:1039-1044] ✅
- fixed 的 `xfit`/`yfit`（按全部子算布局再收缩自身）与 `order_reverse`（前→后叠放）：[SDK:tutorial/game/indepth_style.rpy:1056-1070] ✅

### 1.13 alt 无障碍文本（`styles-gui.md` 未列）
```renpy
style alt_general:
    alt _("\"Orbiting Earth...\" Said by Yuri Gagarin.")
```
[SDK:tutorial/game/indepth_style.rpy:302-308] ✅ 供 self-voicing（视障朗读）用；菜单标题用 `alt ""` 静音掉纯装饰文字：[SDK:tutorial/game/script.rpy:122] ✅

### 1.14 显示物检查器
Shift+I 悬停任意 UI 看它用哪个 style，Shift+Alt+I 连图像一起看：[SDK:tutorial/game/indepth_style.rpy:1084-1090] ✅（与 `styles-gui.md` §调试同源，此处是示例出处）。

## 2. screen displayable 主线（内置件）：官方示例里的用法组合

事实源 `tutorial_screen_displayables.rpy`（898 行，讲 **screen language 内置显示件**，非 Python CDD）。组件语法查 `screen-language.md`；这里只给示例里的**组合与坑**。

### 2.1 `has` 隐式容器，省一层缩进
```renpy
frame:
    has hbox spacing 10
    text "1"; text "2"; ...
```
[SDK:tutorial/game/tutorial_screen_displayables.rpy:376] ✅ frame 里 `has hbox` 建容器并把后续子都塞进去；`has side "c r b"` 三方位容器同写法：[SDK:tutorial/game/script.rpy:102] ✅

### 2.2 隐式 fixed：非布局件给了 2+ 子自动包 fixed
[SDK:tutorial/game/tutorial_screen_displayables.rpy:369] ✅ 不必显式写 `fixed:`，多子直接并列即隐式定长叠放。

### 2.3 grid 必须填满，空格用 `null`；`transpose` 先纵后横
[SDK:tutorial/game/tutorial_screen_displayables.rpy:299-321] ✅ 官方明确"grid 不满会报错"，尾格补 `null`；`transpose True` 改填充方向。

### 2.4 `add` 的五种指代
名字 `add "logo base"` [163] / 文件名 `add "images/logo base.png"` [174] / 显示件 `add Solid("#0000ff", xsize=234, ysize=360)` [183] / 带变换属性 `add "logo base" zoom 0.7 rotate 43.21` [193] / 带 `at` `add "logo base" at unrotate` [202]。[SDK:tutorial/game/tutorial_screen_displayables.rpy:163-207] ✅

### 2.5 button：hovered/unhovered 是独立动作；子件可多到需要布局
```renpy
button:
    action Notify(...)
    hovered Notify(...)
    unhovered Notify(...)
```
[SDK:tutorial/game/tutorial_screen_displayables.rpy:453-454] ✅ 按钮带多子时用 `hbox`/`bar` 当 child：[SDK:tutorial/game/tutorial_screen_displayables.rpy:468-471] ✅
- textbutton（默认 GUI 主力，管内文样式）vs imagebutton（最可控但难翻译、缩放发虚）：[SDK:tutorial/game/tutorial_screen_displayables.rpy:485,500] ✅
- **两条定制路线**：屏内内联 style 属性（`idle_background Frame("button glossy idle", 12, 12)` + `text_idle_color` 一堆）[507-520] vs 抽成命名 style（`style custom_button` + `size_group`）[543-556]——官方评论"实际项目多半走后者"。✅

### 2.6 bar 三种 value × 三种 style 的搭配
- `value StaticValue(66, 100)` 静态只读 [574]；`AnimatedValue(n,100,0.5)` 平滑动画 [596]；`ScreenVariableValue("n",100)` 玩家可调 [597-598]。
- style 选择：`"bar"`（不可调，如血条）/`"slider"`（可调偏好）/`"scrollbar"`（横向滚动条，中间 thumb 随可视区变尺寸）；竖版对应 `"vbar"/"vslider"/"vscrollbar"`。[SDK:tutorial/game/tutorial_screen_displayables.rpy:596-623] ✅
- 注意：不给 frame `xsize`，bar 会撑满所有横向空间：[SDK:tutorial/game/tutorial_screen_displayables.rpy:583] ✅

### 2.7 imagemap：`auto "%s"` 一行配五态 + hotspot/hotbar
```renpy
imagemap:
    auto "imagemap volume %s"       # 自动填 idle/hover/selected_idle/selected_hover/insensitive
    hotspot (237, 171, 126, 50) action Return(True)
    hotbar (51, 96, 498, 52) value Preference("music volume")
```
[SDK:tutorial/game/tutorial_screen_displayables.rpy:749-752] ✅ 可省 selected/insensitive 图，引擎回落 idle/hover [757]；hotspot 带 `alt "Swimming"` 供朗读：[SDK:tutorial/game/tutorial_screen_displayables.rpy:645] ✅；`hotbar` 的 value 直接接 `Preference("music volume")` 是设置页音量条的标准写法。
整幅"学校地图"用 `call screen` 承载 hotspot→`jump` 标签的模式：[SDK:tutorial/game/tutorial_screen_displayables.rpy:640-772] ✅

### 2.8 viewport：四种驱动 + 初值 + 边界
- `xysize (700,300)` 限尺寸（viewport 默认撑满屏）[793]；`draggable`/`mousewheel`/`arrowkeys` 三种手动驱动 [795-797]。
- `edgescroll (150, 500)`＝边缘宽 150、速度 500 px/s，鼠标靠边自动滚 [813]；`scrollbars "both"` + `spacing 5` 加外包滚动条 [828-829]；`xinitial 0.5`/`yinitial 1.0` 初始滚动比例 [850-851]。[SDK:tutorial/game/tutorial_screen_displayables.rpy:793-864] ✅

### 2.9 vpgrid＝viewport+grid 融合，比两者更省（不画每个子）
```renpy
vpgrid:
    cols 6
    rows 4
    child_size (1000, None)      # 只定滚动方向尺寸，另一轴 None 交给内容
    scrollbars "both"
    side_spacing 5
```
[SDK:tutorial/game/tutorial_screen_displayables.rpy:867-892] ✅ cols/rows 只写一个则引擎按子数推算；`child_size (1000, None)` 是纵向滚动的关键。

## 3. 官方唯一的 Python CDD：只讲"怎么排"，契约不重述

⚠️ **整个 tutorial 工程只有一个自定义显示件**：`indepth_minigame.rpy` 的 `PongDisplayable(renpy.Displayable)`。[SDK:tutorial/game/indepth_minigame.rpy:5] ✅ 它**不**是 `tutorial_screen_displayables.rpy`（那文件全是内置 screen 件）。

**与 `renpy-extend/references/displayable-and-render.md` §1 / `custom-displayables.md` 的分工**：
- 那边＝**契约层**：基类位置、要 override 的方法清单（render/event/per_interact/visit）、self 卫生（禁存 Render、`Can't pickle a Render.`）、`renpy.redraw(self,0)` 续帧、`renpy.timeout(0)`（已点名"Pong 官方模式"）、`IgnoreEvent`、SpriteManager 全路径、`start_predict_screen`。
- 本节＝**官方自己的排布顺序**（那边没有逐行示例），且**诚实标注它没 override 什么**。

官方 Pong 类的排布次序（读原文）：
1. `__init__` 里 `renpy.Displayable.__init__(self)` + 全部状态字段 + 把 Solid 成员**建一次**（paddle/ball）：[SDK:tutorial/game/indepth_minigame.rpy:9-48] ✅
2. `visit()` 返回 `[self.paddle, self.ball]`——**预测与 GC 就靠这一个方法**报备子件：[SDK:tutorial/game/indepth_minigame.rpy:50-51] ✅
3. `render(width,height,st,at)`：`r = renpy.Render(w,h)` → `dtime = st - self.oldst` 算时间差（帧率无关移动）→ `renpy.render(child,...)` 渲染子件拿 Render → `r.blit(pi,(x,y))` 贴 → 定胜负时 `renpy.timeout(0)` 唤醒 event → 末尾 `renpy.redraw(self,0)` 自续帧 → `return r`：[SDK:tutorial/game/indepth_minigame.rpy:55-163] ✅
4. `event(ev,x,y,st)`：`import pygame` → 判 `ev.type==pygame.MOUSEBUTTONDOWN` → `renpy.restart_interaction()` 刷屏 → 有胜者 `return winner`，否则 `raise renpy.IgnoreEvent()` 吞事件防误推进对话：[SDK:tutorial/game/indepth_minigame.rpy:166-188] ✅
5. screen 粘合：`default pong = PongDisplayable()` + `add pong`，静态 UI（背景/比分/提示）留在 screen，`if pong.stuck` 读 CDD 内部状态切提示：[SDK:tutorial/game/indepth_minigame.rpy:192-214] ✅

**诚实结论（关于 focus 与 predict）**：
- 官方这个 CDD **没有 override `focus`/`predict`/`get_transform`/`set_metadata`**。它把预测完全交给继承来的 `visit()`；因无 focusable 子件，也**不含任何显式聚焦处理**。[SDK:tutorial/game/indepth_minigame.rpy:50-51] ✅
- ⇒ "官方自己怎么排 focus/预测"这个问题，在本示例工程里**没有正面答案**：screen displayable 的 focus 由引擎按状态前缀（idle/hover/insensitive）自动管（`focus-navigation-input.md` 独占，勿在此展开），CDD 的预测只有 `visit()` 这一处。❓ 未见官方示例演示自定义 focus/predict 钩子。

## 4. 教学顺序：官方认为哪些坑要先教（反哺技能禁令口径）

⚠️ 派工单点名的 `<RenPySDK>\tutorial\game\common.rpy`（"1,464 行"）**本机不存在**：Glob `**/common.rpy` 仅在 JIGSAW_PUZZLES 的 `game/tl/*/common.rpy`（翻译产物）命中，tutorial/game 目录零命中。转场文件头注释"defined in common/definitions.rpy"指的是**引擎** `renpy/common/00definitions.rpy`，不是示例工程文件。⇒ 教学顺序证据改从权威源 `script.rpy` 的课程菜单取。✅

官方把课程登记为数据（`script.rpy` 第 56–92 行的 `Section`/`Tutorial`），这就是**官方权威的教学次序**：
- Quickstart 段（先教）：玩家体验→新建→写对话→加图→摆位→**转场**→音乐音效→**选项与 Python**→输入插值→视频→NVL→工具/导演→打包。[SDK:tutorial/game/script.rpy:58-70] ✅
- In Depth 段（后教）：文本标签→Character→简单显示件→转场画廊→位置属性→ATL→transform 属性→GUI 定制→**样式**→**screen 基础**→**screen displayables**→**Minigames and CDDs**→翻译。[SDK:tutorial/game/script.rpy:74-92] ✅

从中可反哺技能禁令的"官方认为最该先避的坑"：
1. **选项/交互用菜单+变量，别一上来写 Python 副作用**——Quickstart 里"Choices and Python"排在很前，而 In Depth 强调"screen 里的 Python 不许有副作用"（该铁律由 renpy-script/renpy-ui 侧维护，此处只记次序出处）。
2. **样式在 GUI 之后教**：官方先让你改 gui.rpy 变量，再让你碰 style 语句——即"能改旋钮就别写 style"的口径（对应 `styles-gui.md` 路线判据）。
3. **CDD/小游戏放最后一课**，且官方反复加"进阶、要懂 Python、不是每个 VN 玩家擅长街机"的护栏——**默认不推荐**（`renpy-script`/`renpy-perf` 应据此把 CDD 列为重手段）。

## 5. 预取/预测（可达性）——示例零使用，引擎名先证后写

任务点名的四个名字，逐一处理（四通道：`<RenPySDK>\renpy` 全树 grep + `<RenPySDK>\doc` 117 页 + 大小写不敏感复扫，阳性对照 `start_predict`/`CropMove` 均命中）：

| 名字 | 示例里用到吗 | 引擎里有吗 | 出处与机制 |
|---|---|---|---|
| `renpy.start_predict` | **否**（tutorial/game grep 零命中） | ✅ 有 | [SDK:renpy/exports/predictexports.py:63]。让指定显示件在**每次交互**期间被预加载，直到 `renpy.stop_predict` [100]。字符串含 `*` 走通配；**含 `.` 匹配文件名，否则匹配 image 名**。等预测完成用 `renpy.pause(..., predict=True)`。[DOC:displaying_images.html] ✅ |
| `renpy.start_predict_screen` | 否 | ✅ 有 | [SDK:renpy/exports/predictexports.py:120]，配套 `stop_predict_screen` [137]。预渲染某 screen（带参数）。已收录在 `custom-displayables.md` 性能表。[DOC:screen_python.html] ✅ |
| `predict_all` | 否 | ✅ 有，但**是注册参数不是脚本关键字** | [SDK:renpy/statements.py:56] `register_statement(..., predict_all=True)` 控制该语句预测时是否遍历**全部**显示件；另有 `config.conditionswitch_predict_all`（默认 False）[SDK:renpy/config.py:965] 管 ConditionSwitch。❓ 脚本里裸写 `predict_all` 的用法未在任何示例出现，勿当语句子句。 |
| `config.predict_prefers` | 否 | ❌ **不存在** | 全 `<RenPySDK>` 大小写不敏感零命中；doc 通道零命中（阳性对照 start_predict 大量命中）。判为**臆造名**，见 §6 上报。 |
| `will_start_predict` | 否 | ❌ **不存在** | 同上四通道零命中。CDD 侧真实的预测报备钩子是 `visit()`（[SDK:tutorial/game/indepth_minigame.rpy:50]），内部还有 `im` 的私有 `start_prediction`（[SDK:renpy/display/im.py:508]，小写、内部）。`will_start_predict` 非公开名。 |

对 `renpy-perf` 可用的机制口径（本文件不深入，仅锚点）：预测＝引擎在交互"空闲"时预解图像/纹理，避免下次 show 卡；`cache_pin`/`cache_unpin` **已废弃**（[SDK:renpy/exports/predictexports.py:30,36] `:undocumented: Cache pinning has been removed`），别再用它做"钉住缓存"配方。

## 6. 诚实裁决：示例里的"教学玩具"，不采

**判据**（§一.2 空壳 + 官方 §0 自陈 bad style）：以下属"为展示而存在的玩具/脚手架"，**不进配方**。

1. **`example` / `show example` / `hide example` 语句与代码高亮框**——`01example.rpy` 自定义语句系统（注册新语句、`#begin/#end` 注释采集、剪贴板复制、语法着色），是**教学演示专用**脚手架。产品里除非真要做"游戏内代码展示器"，不照搬；通用扩展语法请看 `renpy-extend`。[SDK:tutorial/game/script.rpy:3-4] ✅ 定性出处。
2. **`Section`/`Tutorial` 数据驱动菜单 + `call expression` + `reset_example()` + move_before/after 自动走位**——教程导航外壳，与视觉小说产品无关：[SDK:tutorial/game/script.rpy:18-93,160-193] ✅
3. **`strickethrough`/`antialias False`/`pixellate`/`squares` 官方自称"unlikely you'd want / not appropriate / 不知道为什么会有人用"**：
   - strikethrough：[SDK:tutorial/game/indepth_style.rpy:524] ✅ 官方原话"unlikely you'd want to use this one"。
   - pixellate：[SDK:tutorial/game/indepth_transitions.rpy:131] ✅ "probably not appropriate for most games"。
   - squares 转场：[SDK:tutorial/game/indepth_transitions.rpy:203] ✅ "I'm not sure why anyone would want to use it, but it was used in some translated games"。
   ⇒ 采录但标"低优先/装饰性"，不当常规配方推。
4. **Pong 小游戏本体**：官方定位为"complex, assumes you understand Python well"，且反复劝退（"not every VN player wants to be good at arcade games" / "the further afield you get, the more you'll fight Ren'Py"）：[SDK:tutorial/game/indepth_minigame.rpy:268-278] ✅ CDD 的**排布**可学（§3），**街机玩法**不作 VN 默认推荐。
5. **臆造名上报（交 V-NAMES）**：`config.predict_prefers`、`will_start_predict`、`MultipleFlash`（见转场卡）三个名字在示例与引擎均不存在，任何资产若把它们当官方 API 写了即需订正；本仓现状 grep 三者在长期资产零出现，暂无需改，登记防未来幻觉。

---
绑定 8.6.2 SDK；失效条件：官方示例工程改版或 style/viewport 子句变动即复核。交叉：`styles-gui.md`（属性目录）、`screen-language.md`（组件语法）、`custom-displayables.md`（CDD 契约+self 卫生，与 extend `displayable-and-render.md` §1 同源，勿三写）、`official-layout-anatomy.md`（他队，布局解剖）。
