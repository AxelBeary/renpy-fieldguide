# 按钮没有"按下瞬间"外观态，而 `activate_` 前缀是死的；按下反馈只有音效有官方挂载点

## 适用场景

- 想做"手指按下去那一刻按钮换个样子、松手再换回来"的视觉反馈，
  在 screen 里写了 `activate_background` 或 `pressed_background`，**结果毫无反应、也不报错**。
- 做**移动端 / 触屏**界面：桌面端还能靠 `hover_` 勉强充当"将要操作"的反馈，
  触屏没有悬停这一态，按下瞬间完全没有任何视觉回应，手感很差。
- 读到社区帖子说"引擎缺 pressed 态，只能自己造"，想确认这话在当前版本还成不成立。

不适用：想要的是"按下时响一声"——**那个官方真有接口**，见下面"做法"第 4 条。

## 做法

**结论先行**：8.5.3 的按钮样式状态族里，**既没有 `pressed_`，`activate_` 也是个死前缀**。

引擎在运行时**真正会设上去**的前缀，只有这几个（逐个读到设置点）：
`idle_`、`hover_`、`insensitive_`，以及带 `selected_` 前缀叠加的那几族。

而 `activate_` 这个字符串**没有任何运行时设置点**（8.6.2：只出现在 SL2 解析器清单、`ImageButton` 的 `activate_=` 参数与样式默认表键）——在 SL2 解析器的
"语法上允许的前缀清单"里（`slparser.py`）。也就是说：
**`activate_background "x.png"` 能被解析、能通过 lint、不报任何错，但引擎永远不会切到这个前缀**，
所以那张图永远不显示。`ImageButton` 的 `state_children` 字典里确实备了一个 `activate_` 键（[SDK:renpy/display/behavior.py:1355]），
可没有任何一条代码路径会去取它。

所以正确的做法是这四条，按代价排：

1. **桌面端凑合**：把 `hover_` 当"即将操作"态用。触屏上没有悬停，这条在移动端等于没有。
2. **先分清你要的是"长按"还是"按住期间的外观"——这两个完全不是一回事**：
   - 要**长按触发另一个动作**：✅ **引擎原生就有**，用 `alternate` 参数。
     它在**桌面端 = 右键点击，在移动端 = 按住不动超时后触发**，跨端统一，
     还会在移动端自动震动一下（`renpy.exports.vibrate`）。
     可调三个旋钮：`config.longpress_duration`（默认 0.5 秒）、
     `config.longpress_radius`（默认 15 像素，超过就取消判定）、`config.longpress_vibrate`（默认 0.1 秒）。
     ⇒ **社区那份"自己写长按按钮 CDM"的配方（tid 1540）在 8.5.3 上大半已不必要**。
   - 要**按住期间外观持续变化、松手就恢复**：❌ **官方真的没有**。
     `Button.__init__` 的全部事件位只有 `clicked` / `hovered` / `unhovered` / `alternate` / `action` / `selected`
     这几个，**没有 `pressed` 参数**，也没有"按下未抬起"的回调位。
     这一条只能走路 3 或路 4。
3. **退而求其次：用屏变量自己拼**。在 `hovered` 里把一个屏变量置真、
   `unhovered` 与 `clicked` 里置假，外观按这个变量选图。
   ⚠️ 注意这不等于"按下态"：`hovered` 在桌面端是鼠标悬停就触发（还没按），
   在触屏上是摸上去才触发，**两平台语义不同**。改状态必须走动作（Action），
   **不能写在屏的 Python 块里**（屏会被预测执行多次，写屏里会跑重，见 `skills/renpy-ui` 既有铁律）。
4. **真要逐帧按住反馈就上 CDM**：继承按钮类自己实现，能同时拿到按下时长与按下期外观
   （tid 1540 的完整配方）。注意其作者自报约束：**按钮内只能放一个可视组件**，
   且遍历子件时必须回传"我的孩子"。
5. **音效维度别自己造**：`style.activate_sound` **是真的、引擎会播**——
   键盘激活、按钮点击、Input、Bar 激活四处都会调它。
   ⇒ 想要"按下去有反馈"，**声音这一路官方已经给了**，缺的只是外观那一路。

**一条容易混淆的线索**：`pressed_` 这个前缀在引擎里**确实存在**，但只用在
**鼠标指针图的命名**上（按住左键时去找 `pressed_default` 之类的指针图，取不到再退回普通指针）。
**它和按钮样式毫无关系**。社区与本仓早期资料里"pressed"一词的争执，多半来自把这两件事混为一谈。

## 出处

- `[SDK:renpy/sl2/slparser.py]` — 合法样式前缀清单，`"activate_"` 与 `idle_`/`hover_`/
  `insensitive_`/`selected_*` 并列（8.6.2 复核：另有 `styledata/stylesets.py:671,710` 的样式默认表键；但仍无运行时设置点）
- `[SDK:renpy/display/behavior.py]` — `Button` 只设 `self.role + "idle_"` 与
  `self.role + "insensitive_"`；`ImageButton.state_children` 备好八个键但 `activate_` 无人取；
  `Bar` 在 `bar_activate` 事件里设的是 **`hover_`** 前缀（不是 `activate_`）
- `[SDK:renpy/display/displayable.py]` — 悬停走 `self.role + "hover_"`
- `[SDK:renpy/display/core.py]` — `pressed_` 前缀只用于鼠标指针名与光标缓存回退
- `[SDK:renpy/display/behavior.py]` — `style.activate_sound` 在 Keymap / 键盘动作 /
  Button 点击 / Bar 激活四处被真实播放
- `[SDK:renpy/display/behavior.py]` — `Button.__init__` 的**完整参数表**（无 `pressed`）；
  长按判定就在 `Button` 的事件处理里：鼠标按下时记 `longpress_start/x/y` 并
  `renpy.game.interface.timeout(config.longpress_duration)`，移出半径则取消；`unfocus` 负清计数
- `[SDK:renpy/config.py]` — `longpress_duration = 0.5` / `longpress_radius = 15` / `longpress_vibrate = 0.1` 三旋钮
- `[SDK:renpy/display/dragdrop.py]` — `Drag` 的 `alternate` 文档句：
  "right-clicked (on the desktop) or long-pressed without moving (on mobile)"，
  并提醒移动端可能要调大 `config.longpress_duration` 才不至于误触；触发后 `renpy.exports.vibrate(...)`
- 社区一手：renpy.cn 掘金批 tid 963（天使的遗族，断言只有 selected 族、缺 pressed 态）
  —— **本批证实该断言到 8.5.3 仍成立**，并补上"`activate_` 也是死的"这一层
- 社区一手：tid 1540（ZYKsslm 自造长按按钮 CDM）——**本批发现其大半需求已被官方 `alternate` 覆盖**
- **普查方法与阳性对照**（负证据纪律）：以带引号的字面量 `"activate_"` 全引擎普查，
  8.6.2 结果为 4 处边界命中（`slparser.py:40` 清单、`behavior.py:1355` 参数、`stylesets.py:671,710` 样式默认表键）；**同一搜法在 `behavior.py` / `dragdrop.py` / `displayable.py`
  能查到 `idle_` / `hover_` / `insensitive_` / `selected_hover_` / `selected_idle_` 的真实设置点**，
  证明该通道对这类调用点有灵敏度，故"零设置点"结论有效。

## 验证状态

✅ **一手（源码级，8.5.3.26051504 / 2026-09-28；8.6.2 复核结论不变）**：
`activate_` 无运行时设置点、`pressed_` 仅用于指针、`activate_sound` 真实被播、
`Bar` 激活走 `hover_`、`Button` 无 `pressed` 参数、长按由 `alternate` + `config.longpress_*` 实现
—— 六条均为直接读到代码，可回读复算。

❓ **未实机验证**：本卡**没有**跑过任何按钮做行为观测。所有判据都是静态的
（前缀永不被设 ⇒ 该外观永不被取；参数表里没有 ⇒ 没有那个事件位）。
落地前建议做两个最小实验：① 同一按钮分别配 `hover_` 与 `activate_` 两种背景，
看后者是否始终不出现；② 移动端配 `alternate`，验证长按确实触发。

📌 **本卡纠正了一条本仓自己写错过的结论**：2026-09-28 上午曾把这条写成
"官方对应能力是 `activate` 态"，**错**；`activate_` 是死前缀。已在 `techniques/README.md` 同步自纠。

## 反例

1. **不要写 `activate_background` / `pressed_background` 并期待生效**。
   不报错、不告警、lint 也不提——**这是典型的"静默无效"**，比报错更难查。
   本卡存在的全部理由就是省掉这个排查过程。
2. **不要把 `style.activate_sound` 也当成死的**。它是**真的**。
   把"外观没有按下态"错误推广成"按下这件事引擎完全不管"，会白写一套音效逻辑。
3. **不要用 `insensitive_` 冒充按下态**。它表示"不可用"，会同时影响焦点与可交互性
   （`Button` 在 insensitive 分支里把 `focusable` 置 False），按下一次可能把按钮点没了。
4. **不要把这条结论外推到 `Bar`/`Input`/`Viewport`**。本卡只核了按钮族；
   `Bar` 的激活路径是另一套（grab + `hover_`），`Input` 另有自己的前缀切换逻辑。
5. **桌面端别为了这个缺口就上 CDM**。有悬停时 `hover_` 已够用，
   这条坑的实际痛点在触屏——先确认你的目标平台再决定要不要自己造。

## 升级条件

- 若官方在某版真的把 `activate_` 接上（或补出 `pressed_` 按钮态），本卡作废；
  升级判据 = 在 `behavior.py` 里能搜到 `set_style_prefix` 传 `"activate_"` 的调用点。
- 若第 2 条的事件位参数名被核实清楚，本卡应把那条 ⚠️ 撤掉并给出确切写法。
- 与 `gui--长按按钮CDM与register_sl属性组`（掘金候选 #13，尚未建卡）合并成一张
  "按钮状态与自定义按钮"卡，或整体并入 `skills/renpy-ui` 的按钮/样式参考页。
  合并前先把本卡与 `skills/renpy-ui/references/screen-language.md` 里
  "8.5.3 按钮态族为 idle/hover/insensitive/selected_idle/selected_hover"那句对齐——
  **该句漏了 `insensitive` 之外的 `selected_insensitive` 与"备了但永不取"的 `activate` 两件事**，
  属不完整而非错误，补注即可，不必开新卡。
