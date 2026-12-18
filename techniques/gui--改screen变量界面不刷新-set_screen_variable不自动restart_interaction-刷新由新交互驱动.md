# 改 screen 变量界面不刷新——刷新由"新交互"驱动，set_screen_variable 不自动 restart

> 主题词：gui ｜ 特征词：screen 变量刷新 / 不重绘 / restart_interaction ｜ 队：L-SLMECH ｜ 引擎：Ren'Py 8.5.3 一手源码
> 机制层全文（update 幂等闸、per_interact 链、if/showif 求值时机、GLOBAL_CONST 折叠）见 `skills/renpy-ui/references/screen-mechanics.md` §3/§4/§6；本卡只留一条可抄处置与其坑。

## 适用场景

- 用 `renpy.set_screen_variable("x", v)`（8.2+ 引入）或直接 `$ x = ...` 改了变量，界面纹丝不动，"为什么不刷新"。
- 在屏内/屏外想可靠地改一个 screen 变量并让画面立刻跟上。

## 做法

- **首选：用带刷新的动作**——`SetScreenVariable`/`SetVariable`/`SetField`/`SetDict` 等 accessor 的 `__call__` 写完 scope 后**立刻 `renpy.restart_interaction()`**（"谁写谁刷"）。屏内改屏变量优先走动作，别自己配 restart。
- **次选：裸 API 就要补一刀**——`renpy.set_screen_variable(name, value, *, screen=None, layer=None)` 只 `s.scope[name]=value`，docstring 明说"will not immediately update…call renpy.restart_interaction()"。用完**必须**自己调 `renpy.restart_interaction()`。
- **要能被可靠改到的变量应是 `default` 建的**：非 `default`、被静态分析判成 GLOBAL_CONST 的变量，其表达式在 prepare 期折成定值，运行期改 scope 里的同名变量不被下游读回。
- 记住 `screen`/`layer` 是关键字专用参数：`set_screen_variable("x", v, screen="myscreen")`，别把屏名塞进第二位。

## 出处

- 动作自带刷：`[SDK:renpy/common/00action_data.rpy:129-136]`（`ScreenVariable.__call__`：`cs.scope[self.name]=self.value_to_set(); renpy.restart_interaction()`）。
- set 不刷 + 只写 scope + default 建议：`[SDK:renpy/display/screen.py:1252-1288]`（docstring 1234-1236 与末句 1265）。
- restart 语义（置 `interface.restart_interaction=True`、仅交互内有效）：`[SDK:renpy/exports/displayexports.py:751-767]`。
- 机制全文：`skills/renpy-ui/references/screen-mechanics.md` §3/§4。

## 验证状态

- ⚠️ 源码亲读（docstring 与调用体逐行核对），**并行期未实机跑端到端**；"set 后不 restart 界面不动 / restart 后翻画面"的实际现象待主代理串行验证。
- ❗ `renpy.sustain` 是臆造名、引擎无此 API（负证据四通道＋阳性对照见 screen-mechanics.md §6）——别拿它当"续帧刷新"的腿。8.6.2 四通道复核 `renpy.sustain` 仍 0/0/0/0。

## 反例

- 坑：`renpy.set_screen_variable("hp", 3)` 后不 restart → 值进了 scope，但没新交互触发 update，`if`/`for` 里的 hp 显示不变。
- 坑：在 `init python`、剧本顶层、屏外 label 里裸调 `get/set_screen_variable`（`screen=None`）→ 无 current screen，抛 `ValueError("There is no current screen.")`；它只在"正在更新某屏"或"该屏内运行的 action"里拿得到 current screen。
- 坑：`get_screen_variable` 拿还没被 `default`/参数建立的变量 → `NameError`（get 要求变量已存在，set 才允许新建）。

## 升级条件

- 若主代理实机跑通"set 不 restart 不刷 / restart 后刷"的闭环，改判 ✅ 并把截图/读数控件补进验证状态。
- 与既有卡分工（勿双写）：`techniques/minigame--二次进入小游戏必须显式复位-default只在新游戏开局生效一次.md`（default 不重置口径）、`techniques/gui--打字即过滤搜索-...md`（继承 InputValue 每键重算）、`techniques/gui--样式在init期求值一次改变量不生效-...md`（样式 init 期一次）；本卡只管"screen 变量→画面刷新"的 API/动作级处置。
