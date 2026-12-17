# 特殊 Screen 速查（考证自 Ren'Py 8.6.2 官方文档 screen_special.html / gui.html）

## 清单

| screen | 参数/变量 | 要点 |
|---|---|---|
| `say` | `who`, `what` | ADV 对话。必需 id：`"who"`、`"what"`、`"window"`；`"what"` 缺失则自动前进/CTC 失效 |
| `choice` | `items` 列表 | menu 选项。每项字段：`caption`、`action`（纯标题项为 None）、`chosen`（任一周目选过）、`args`、`kwargs`。menu 实参透传 |
| `input` | `prompt` | renpy.input()。必需 id `"input"` |
| `nvl` | `dialogue`（NVL Entry 列表）、`items` | NVL 对话。当前行 what 须有 id `"what"`。Entry 字段：`current/who/what/who_id/what_id/window_id/..._args/multiple` |
| `nvl_choice` | 同 nvl | 存在时优先于 nvl 显示 NVL 选择 |
| `notify` | `message` | renpy.notify() 通知 |
| `skip_indicator` | — | 跳过进行中 |
| `ctc` | `arg`（+`ctc_kind/ctc_last/ctc_pause/ctc_timedpause`） | 等待点击提示 |
| `main_menu` | — | "the first screen shown when the game begins"；惯用 `tag menu` |
| `navigation` | — | 非引擎特殊，是 save/load/preferences 共用导航的模板约定 |
| `save` / `load` | — | 存/读档界面 |
| `preferences` | — | 偏好设置（用 Preference() 等） |
| `confirm` | `message`, `yes_action`, `no_action` | renpy.confirm()/Confirm() 的确认框 |
| `game_menu` | — | ShowMenu 进入（默认 save），作为 save/load/preferences 的框架 |

注意：现行 screen_special.html 未单列 `file_slots` 与 `history`——`file_slots` 是模板 screens.rpy 内部实现约定；`history` 只有 `gui.history_*` 变量。

## say 界面最小模板

```renpy
screen say(who, what):
    window id "window":
        has vbox
        if who is not None:
            text who id "who"
        text what id "what"
```

## choice 界面最小模板

```renpy
screen choice(items):
    style_prefix "choice"
    vbox:
        for i in items:
            textbutton i.caption action i.action
```

## 占位/禁用选项（灰色不可选）配方（8.6.2 源码核实）

menu 里的**裸字符串行**（无冒号、无 block）是 caption：运行时该项 `action=None`。
而 `textbutton` 的 action 为 None 时，`per_interact` 走 `clicked=None` 分支 → **自动套用 insensitive 样式前缀且不可聚焦**——
即 caption 天然就是“灰且点不动”的占位选项，**无需**再加 `sensitive False`：

```renpy
menu:
    '放任不管':
        jump route_a
    '答应了比尔的事情要做到（暂未开放）'    # caption：灰显、点不动，等正文到位再改成带冒号的真选项
```

`screen choice` 里如需对**有真 Action 的项**强制置灰，才用 `sensitive <条件>`（False 时走
`gui.<kind>_text_insensitive_color`）。

⚠️ **禁坑**：不要靠全局 `config.menu_include_disabled = True` 实现灰选项——它会把“if 条件不成立”的
菜单项从**隐藏**变成**灰显**；若工程里有线索收集类“选过就隐藏”的菜单（`'xxx' if not flag:`），
一开就会把已收集的线索变成灰条目挂在那。

## ctc 界面骨架

```renpy
screen ctc(arg):
    add "gui/ctc.png" xalign 0.98 yalign 0.98
```

## notify 界面骨架

```renpy
screen notify(message):
    zorder 100
    text message at notify_appear xalign 0.5 yalign 0.015
    timer 3.25 action Hide('notify')
```

## character 命名 store（避免与变量同名冲突）

say 时会先搜索 `character` store，可避免角色名与游戏变量撞名：

```renpy
define character.e = Character("Eileen")
default e = 0
label start:
    $ e = 100
    e "当前能量是 [e]。"      # 用的是变量 e=100，不是角色
```

## 内置特殊角色

`adv`、`nvl`、`narrator`（旁白默认）、`name_only`、`centered`、`vcentered`、`extend`（接上一角色继续说，内部拼 `{fast}` 保持文本已显状态）。
