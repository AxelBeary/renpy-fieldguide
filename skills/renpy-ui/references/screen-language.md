# Screen Language 速查（考证自 Ren'Py 8.6.2 官方文档 screens.html）

## screen 语句骨架

```renpy
screen center_text(s, size=42):   # 参数可带默认值；无参也建议写空括号 ()
    tag example                    # 名字而非表达式；同 tag 的 screen 互相替换
    zorder 1                       # 默认 0，越大越靠近用户
    modal False                    # True 时屏蔽下层交互
    text s size size
```

screen 级属性全表：`modal`、`sensitive`（表达式，每交互至少求值一次）、`tag`、`zorder`、`variant`（字符串或列表）、`style_prefix`（None 表示清除前缀）、`layer`（默认挂 `screens` 层；层序由 `config.layers` 控制，默认 `['master','transient','screens','overlay',...]`）、`roll_forward`。

## 允许 / 禁止的语句（高频报错点）

**允许**：UI 组件 `bar button dismiss fixed frame grid hbox imagebutton input key label mousearea nearrect null side text textbutton timer transform vbar vbox viewport vpgrid window add`；imagemap 族 `imagemap hotspot hotbar`；进阶 `areapicker drag draggroup`；容器简化 `has`（仅 button/frame/window 内）；
控制语句 `default`、`for`（**无 else**；支持 continue/break 与 `index` 子句）、`if/elif/else`、`on "show"/"hide"/"replace"/"replaced"`、`use`、`transclude`、`showif/elif/else`；Python：`$` 与 `python:`（在 screen 作用域运行）。

**禁止**：一切脚本语句——say（`角色 "文本"`）、`jump`、`call`、`show`、`scene`、`hide`、`play`、`queue`、`stop`、`menu`、`pause`、`while`。

**警告**：
- "Screens must not cause side effects that are visible from outside the screen."——screen 可能被多次运行（含预测期），副作用放 Action。
- "Using Python generators in screens may cause unpredictable results."

## 常用组件（属性名照抄文档）

| 组件 | 位置参数 | 关键属性 | 子元素 |
|---|---|---|---|
| `text` | 文本 | 通用/位置/文本样式属性 | 无 |
| `button` | — | `action, alternate, hovered, unhovered, selected, sensitive, keysym` | 1 个（多个自动包进 fixed） |
| `textbutton` | 标签文本 | 同 button + `text_style` 与所有 `text_` 前缀属性 | 无 |
| `imagebutton` | — | `auto, idle, hover, insensitive, selected_idle, selected_hover` + action 等 | 无 |
| `frame` | — | Window 样式属性 | 1 个（多个自动 fixed） |
| `vbox`/`hbox` | — | `spacing` 等 | 多个 |
| `grid` | **cols, rows** | `transpose, right_to_left, bottom_to_top` | 不得多于 cols×rows 个（不足自动补 null） |
| `viewport` | — | `child_size, draggable, mousewheel, edgescroll, xadjustment, yadjustment, xinitial, yinitial, scrollbars, arrowkeys, pagekeys` | 1 个 |
| `bar` | — | `value, range, adjustment, changed`（value 与 adjustment 必给其一） | 无 |
| `input` | — | `value, default, length, pixel_width, allow, exclude, copypaste, prefix, suffix, changed, mask, caret_blink, multiline, action, arrowkeys` | 无 |
| `key` | keysym | `action`（必填）、`capture` | 无 |
| `timer` | **秒数** | `action`（必填）、`repeat, modal` | 无 |
| `mousearea` | — | `hovered, unhovered, focus_mask`；尺寸用 `area` 样式属性 | 无 |
| `add` | displayable | 变换属性 + `at` | 无 |
| `side` | 位置串（'c t b l r' 空格分隔） | `spacing` | 子数须等于位置数 |

通用属性（几乎所有组件）：`at, default_focus, extra_alt, focus, group_alt, id, prefer_screen_to_id, style, style_prefix, style_suffix, style_group, tooltip, arguments, properties` 及 `as` 子句。

实测禁坑（沙盒 lint 抓出）：`drag`/`draggroup` 的位置属性**不认 `x`/`y` 简写**，必须 `xpos`/`ypos`（或 `pos`）——写 `x` lint 报 `'x' is not a keyword argument or valid child of the drag statement`（✅ 实测）。

## use / transclude / 挂载差异

```renpy
screen use_examples():
    use screen_name(arg1, key=value) id "some_id" as varname
    use expression some_expr pass (arg1)   # 表达式形式必须用 pass 分隔
```

- 无参数定义的 screen 被 use 时可读写当前 screen 的作用域。
- `id` 用于共享 tag 的 screen 替换时转移状态；`id`/`as` 写在参数表之后。
- `transclude`：被 use 的 screen 中的占位，替换为 use 语句块内的内容：

```renpy
screen movable_frame(pos):
    drag:
        pos pos
        frame:
            transclude

screen test():
    use movable_frame((0, 0)):
        text "You can drag me."
```

三种显示方式：

```renpy
show screen clock_screen(hour=11, minute=30)  # 持续显示直到 hide screen；子句 as/onlayer/zorder/with/nopredict
hide screen clock_screen with dissolve        # 找不到时静默无效
call screen my_imagemap                       # 显示并等交互，自动隐藏；Return() 值进 _return；_with_none=False 关隐式 with None
```

- `show screen` / `call screen` 可加 `nopredict` 阻止预测。
- 变体：按 `config.variants` 顺序取第一个存在的变体（同一名 screen 可定义多个 variant 块，**命中与定义顺序无关**，只看 `config.variants` 列表顺序——[SDK:display/screen.py:885-901] `get_screen_variant` 按 candidates 顺序遍历取首个命中，✅ 实测：定义在前不占优）；想在 PC 上开发触屏版可 init python 里 `config.variants.insert(0, "touch")` 或启动器设 `RENPY_VARIANT=touch`；
可用环境变量 `RENPY_VARIANT` 模拟。自动变体含 `steam_deck, steam_big_picture, large, medium, small, tablet, phone, touch, tv, firetv, chromeos, android, ios, mobile, pc, web` 及 `None`。

## 常用 renpy.* 界面相关函数

- `renpy.show_screen(name, *args, **kwargs)` / `renpy.hide_screen(name, layer=None)`
- `renpy.get_screen(name)` → screen 或 None
- `renpy.notify(message)` → 触发 notify screen
- `renpy.current_screen()` → 当前正在显示的 screen（取变量用 `renpy.get_screen(...).scope` 或 screen 变量约定）
