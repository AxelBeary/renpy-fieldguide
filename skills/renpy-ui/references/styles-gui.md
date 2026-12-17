# Style 与 gui.rpy 速查（考证自 Ren'Py 8.6.2 官方文档 style.html / style_properties.html / gui.html）

## style 语句

```renpy
style my_text is text:      # is：设定/替换父样式
    size 40
    font "gentium.ttf"

style big_red color "#f00"  # 单行形式

style label_text:
    variant "touch"         # 变体子句：不匹配则整块跳过
    take big_red            # 清自身属性并复制 big_red 的（不改父）
```

- style 语句总在 init 期运行；同名可多次定义，按 init 顺序叠加。
- 其他子句：`clear`（清此前赋值，继承仍生效）、`properties <dict>`；索引样式 `style.button["Foo"].background = "#f00"`；改后 `style.rebuild()`。
- 父样式默认规则：取名字第一个下划线之后的部分（`my_button` 继承 `button`），否则继承 `default`；`style_prefix` 影响该选择。

## 状态前缀与搜索顺序

五种状态：`insensitive / idle / hover / selected_idle / selected_hover`（+ `selected_insensitive`）。无前缀属性覆盖全部状态（设 `background` 即同时设 idle_background 与 hover_background 等）。

每状态按下列顺序取第一个有值的：

- idle：`idle_`, ``
- hover：`hover_`, ``
- insensitive：`insensitive_`, ``, `idle_`
- selected_idle：`selected_idle_`, `idle_`, `selected_`, ``
- selected_hover：`selected_hover_`, `hover_`, `selected_`, ``
- selected_insensitive：`selected_insensitive_`, `hover_`, `selected_`, ``, `selected_idle_`, `idle_`

`idle_background "#000"` 这类写法即利用前缀只改单状态。

## 最常用 style 属性（名称照抄文档）

布局/位置：`xalign yalign align`（同时设 pos+anchor；0.0 左/上、0.5 中、1.0 右/下）、`pos xpos ypos anchor xanchor yanchor`、`offset xoffset yoffset`、`xsize ysize`（同时设 min/max）、`xmaximum ymaximum`、`xfill yfill`、`spacing`（box/grid 成员间距）、`left_margin xmargin right_margin top_margin bottom_margin`、
`left_padding xpadding right_padding top_padding bottom_padding`、`area`。

外观：`background`（常配 `Frame("img.png", 边距...)`；None 不绘制）、`font`、`size`、`color`、`bold italic underline`、`outlines`（`[(size, color, xoffset, yoffset), ...]`；size 0 + 偏移 = 阴影）、`textalign`（**注意拼写**，不是 text_align；行内富余空间分布）、`line_spacing`（行下）、`line_leading`（行上）、`justify`、`min_width`、
`layout`（"tex"/"subtitle"/"greedy"/"nobreak"）、`slow_cps`（True 时用玩家"文本速度"偏好）、`rest_indent first_indent`、`hover_sound activate_sound`、`focus_mask`。

调试：游戏内 Shift+I 检查任意组件实际样式。

## gui.rpy 常用变量（gui.html）

```renpy
define gui.text_color = "#402000"          # 对话文本
define gui.accent_color = '#000060'        # 强调色（标题/选中）
define gui.idle_color = '#606060'
define gui.hover_color = '#3284d6'
define gui.selected_color = '#555555'
define gui.insensitive_color = '#8888887f'
define gui.interface_text_color = '#404040'
define gui.text_font = "ArchitectsDaughter.ttf"    # 对话字体（文件放 game 目录；文档示例值）
define gui.text_size = 33
define gui.name_text_size = 45
define gui.interface_text_font = "DejaVuSans.ttf"
define gui.interface_text_size = 36
define gui.system_font = "DejaVuSans.ttf"  # 异常信息/无障碍菜单
define gui.glyph_font = "DejaVuSans.ttf"
define gui.button_width = None
define gui.button_height = 64
define gui.button_borders = Borders(10, 10, 10, 10)
define gui.textbox_height = 278
define gui.textbox_yalign = 1.0
define gui.dialogue_xpos = 402
define gui.dialogue_width = 1116
define gui.file_slot_cols = 3
define gui.file_slot_rows = 2
```

通用模式：`gui.<kind>_text_font/size/color`（kind：interface、name、dialogue、notify、label、prompt、button 类别）。

### insensitive 色的接线链（做灰按钮/灰选项必知）

`gui.<kind>_text_insensitive_color` 不是直接生效的变量：它经 `renpy/common/00gui.rpy` 的
`text_properties`（遍历样式前缀 `insensitive_` 等）→ `button_text_properties` → 模板里
`style <kind>_button_text: properties gui.button_text_properties("<kind>")` 接进 style。
因此：① 若项目在 screens.rpy 里**硬覆盖**了该 style 的 color（不走 properties），改变量无效；
② 组件要变灰的前提是它真的 insensitive（`sensitive False` 或 action=None），仅改色不等于不可点。

## 多语言字体（标准做法）

gui 命名空间在 init 后保存，`translate <lang> python:` 块晚于此运行，故可覆盖：

```renpy
translate schinese python:
    gui.text_font = "SourceHanSansCN-Regular.otf"
    gui.interface_text_font = "SourceHanSansCN-Regular.otf"
```

字体打包成集合（.ttc 等）时选面写作 `N@文件名`（0-based，数字在前、紧接 @、再接文件名，如 `1@fonts/x.ttc`）；一手解析、ValueError 时点与失效条件见 `renpy-extend/references/displayable-and-render.md` 第 8 节 字体系统深度·字体集合选面条。

注意 gui.rpy 内变量互相赋值时（如 `gui.name_text_size = gui.text_size + 12`），两个变量都要改。

## 路线判据（重复 SKILL.md 结论）

- 改"值"（颜色/字体/字号/间距/图片替换）→ gui.rpy 变量 + game/gui/ 图片
- 改"结构"（布局/新组件/新界面）→ screens.rpy + style；高级重写前先 `gui.init()` 重置样式

## 字体链三条硬约束（2026-10-02 回馈批，源码逐字核到，绑 8.6.2）

多语言项目**不要指望一支字体通吃**（回馈方语料实测 943 个字体无一能覆盖 15 语母语自称；本仓未复现该语料，但方法可复用：先拿 `font_coverage.py` 逐语出数再决定）。上 `FontGroup` 字体链时三条硬约束：

1. **链里只能写路径，写别名直接抛异常**：`add()` 开头即 `if font in renpy.config.font_name_map: raise Exception("FontGroup do not accept font aliases.")`（[SDK:text/font.py:877-878]）。旁证：lint 对链里的字体也只当**文件路径**去 `fonts/` 目录查（[SDK:lint.py:718-724]）。
2. **必须给默认字体，否则未映射字符是崩溃不是豆腐块**：`segment()` 在字符未映射且无默认时 `raise Exception("Character U+XXXX not found in FontGroup")`（[SDK:text/font.py:976-982]）——表现是**游戏挂死**，不是显示缺字，别按"缺字形告警"去排查。
3. **窄文种区间在前、全段兜底在后**：`add()` 用 `if i not in self.map`，官方注释"first call takes precedence"（[SDK:text/font.py:870-871]、[SDK:text/font.py:903-905]）⇒ 顺序写反会被宽区间抢掉窄文种，静默用错字体。

❓ **悬案（不得当配方）**：`gui.*_font` 变量法 vs `translate <lang> style` 块谁生效——机制层可见语言切换时引擎先把 `gui.*` 重置回 `gui._defaults`、再 `_apply_rebuild()`、**然后才**跑各语言的 python/style 块（[SDK:translation/__init__.py:787-809]），即变量写入发生在 rebuild 之后；定案需实机回读样式属性或截图判读（`renpy-visual-scan`／`renpy-renforge`）。
现状口径仍是"语言相关字体覆盖用 `translate <lang> style` 块"。
