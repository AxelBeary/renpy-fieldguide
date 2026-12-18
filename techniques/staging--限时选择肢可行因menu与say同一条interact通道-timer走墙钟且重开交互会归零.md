# 限时选择肢可行，因为 `menu` 与 `say` 走同一条 interact 通道：`timer` 走墙钟，而重开交互会把它归零

## 适用场景

要"选项摆出来 N 秒不选就自动跳走 / 自动选默认项"：限时回答、恐怖桥段里不给玩家思考、比赛式问答、防止挂机卡在菜单上。

也适用于反向判断：**别人给你 `timer` 写倒计时却"点了菜单就不走"，那多半是他把 timer 挂在了随交互生灭的 transient 屏上，不是引擎不支持。**

## 做法

**命门先说结论：菜单挡不住计时器。** `menu` 不是"停下来等输入"的黑盒，它本身就是一次普通交互，屏层照旧每帧渲染、照收 `TIMEEVENT`：

- `menu` 语句 → `renpy.exports.menu()` [SDK:renpy/exports/menuexports.py:43] → 走 choice screen → `renpy.ui.interact()` [SDK:renpy/ui.py:262] → `renpy.game.interface.interact()` [SDK:renpy/display/core.py:2330]
- `timer` 是 `Null` 显示对象的一个子类 [SDK:renpy/display/behavior.py:2835]，`render()` 里把到期时刻写成 `self.state.next_event = st + self.delay` [SDK:renpy/display/behavior.py:2882]
- 到期判定挂在 `interface.timeout()` [SDK:renpy/display/core.py:3721] 上，`event_time` 每帧由 `get_time()` 刷新 [SDK:renpy/display/core.py:3590]，到点用 `pygame.time.set_timer(TIMEEVENT, …)` 投递 [SDK:renpy/display/core.py:3287]
- `modal` 屏也不拦：`config.modal_blocks_timer = False` 是出厂值 [SDK:renpy/config.py:1337]

**计时基准是墙钟，不是帧**——掉帧不影响准点，这点和"必须主动续帧"的实时玩法 [techniques/minigame--实时玩法必须主动续帧-renpy-默认有变化才重绘.md] 不是一回事，别混。

**结算的正解是"结束交互"，不是"再开一层交互"**：Action 返回非 `None` 即结束当前交互 [SDK:renpy/display/core.py:3687]（选项自己就是这么落的：`ChoiceReturn.__call__` 只 `return self.value` [SDK:renpy/ui.py:724]）。超时想跳走只有两条干净路：

1. `renpy.jump(label)` [SDK:renpy/exports/statementexports.py:256] 抛 `JumpException`，由语句循环接住并置 `abnormal = True` [SDK:renpy/execution.py:737]；
2. 要跳出**当前这个上下文**（比如菜单是在 `call screen` 里起的）用 `renpy.jump_out_of_context(label)` [SDK:renpy/exports/contextexports.py:55]，抛点在 `:73`；它额外做一件 `jump` 不做的事——`contexts[-2].force_checkpoint = True` [SDK:renpy/game.py:288]，即**强制留一个回滚检查点**。这条差别要记：它影响玩家事后能不能退回菜单前。

**引擎自带半件，但只能随机**：`config.auto_choice_delay` [SDK:renpy/config.py:243] 出厂 `None`，非空时菜单里插一条 `renpy.ui.pausebehavior(auto_choice_delay, random.choice(...))` [SDK:renpy/exports/menuexports.py:314]。它跑的是同一条 `TIMEEVENT` 通道，但**只会随机挑一项**，做不到"超时走指定默认项"——要指定项必须自建。官方另有一句"released game 应保持 None"，即它本就不是给成品游戏用的。

**状态位写 `default`**：说话人/超时这类要参与回滚与存档的状态，写 `default` 声明；`define` 的常量表不进变更跟踪（见 [techniques/save--define-与对象字段修改都不进存档只有-default-与顶层赋值进.md]）。

## 出处

- ✅ 一手读 SDK：上列全部行号，本批逐条 `sed -n <行>p` 复核过（行号是 2026-10-23 现读，Ren'Py 8.5.3.26051504）
- ✅ 本仓沙盒实测：探针 [sandbox/renpy-lab/game/bl_probe.rpy](../sandbox/renpy-lab/game/bl_probe.rpy) 的 `bl_timer` 臂，用例 [sandbox/renpy-lab/game/bl_testcases.rpy](../sandbox/renpy-lab/game/bl_testcases.rpy)；`menu` 打开后由测试侧 `pause 3.0`（测试侧计时、不发点击）放真时间过去，`timer 1.5` 在菜单挡住交互期间准点触发并成功 `renpy.jump` 收尾——**实测间隔 1.502 s**
- ⚠️ 选题触发（⛔ 当证据）：B 站 BV183411c7ba「[Renpy教程] 带有时间限制的选项」。本卡只把它当"原来这条轴有人关心"的信号，配方与判据全部由 SDK 与沙盒重新得出
- `[DOC:screens.html]` Timer 节只列 `delay`/`action`/`repeat`/`modal` 四项，**无一句提及 menu**；`[DOC:changelog.html]` 的「Modal Screen, Pauses, and Timers」只裁了 modal 这一维（pauses 不结束交互、timers 照触发）⇒ "菜单期间 timer 生效"是**文档未载**的行为，靠源码＋实测定，别靠文档

## 验证状态

✅ 一手（源码直读＋本仓沙盒 8.5.3 实测一趟）。以下两条**未实测**，引用时要降级：

- ⚠️ 回滚腿：`TimerState` 继承 `AlwaysRollback` [SDK:renpy/display/behavior.py:2826]、实例态写回日志 [SDK:renpy/display/behavior.py:2846] ⇒ 计时态进回滚记录；非 repeat 触发后置 `next_event = None` [SDK:renpy/display/behavior.py:2861] ⇒ 滚回去**不重现**触发。而 `fixed rollback` 下交互仍会**真跑一遍**、只在末尾用 `roll_forward` 覆盖返回值 [SDK:renpy/ui.py:312] ⇒ 推断：重放里计时臂会再抛一次 `Jump`。**静态推论，未跑**。
- ❓ 快进腿：`ui.interact` 把 fast 清成 `None` [SDK:renpy/ui.py:299]，且 `choice_for_skipping()` [SDK:renpy/exports/menuexports.py:153] 会按 `skip_after_choices` 断快进 —— 快进穿过连续菜单时倒计时表现未测。

## 反例

- ⛔ **把 `RestartInteraction` 当 Action 用**：不存在（本仓四通道＋沙盒 `hasattr` 双口径 0 命中；8.6.2 四通道复核仍 0/0/0/0；只有函数 `renpy.restart_interaction()`）。更要命的是它的影响面：**任何一次重开交互都会让 `timer` 的 `st` 归零**（`st` 是"本显示对象本次 showing 的时长"）⇒ 菜单里只要触发重算（参数变、屏重建），倒计时就悄悄从头计。这是"限时选项时间不准"的头号成因，比语法错更难查。
- ⛔ **在结算里去 `Call` 一个新屏**：`interact()` 检查 `context.interacting` 后直接 raise [SDK:renpy/display/core.py:2350] ⇒ 交互里起交互硬炸。要新上下文只走 `jump_out_of_context`。
- ⛔ **把 timer 挂在随交互生灭的屏上**：交互结束会清掉 transient 层与所有 `_transient` 屏（`renpy/ui.py` 的 `interact` docstring 自陈，[SDK:renpy/ui.py:277]）⇒ 等于每次交互重头计时。计时器要挂在**常驻屏**（`show screen` 且不在菜单那次交互里 show）。
- ⛔ **拿 `config.auto_choice_delay` 实现"超时走 A 选项"**：它只随机（`random.choice`），玩家会看到"每次超时选的都不一样"。
- ⛔ **给倒计时配个模态提示框就以为能冻住时间**：`modal_blocks_timer` 出厂 False ⇒ timer 照跳。真要冻住得自己 `modal True` 并在关闭时重置计时。
- ⛔ **在 `test` 通道里用 `advance` 去"等倒计时走完"**：`advance` 是发点击，会把菜单先点掉。要放真时间用**用例级 `pause <秒>`**（测试侧计时且不发包）。这条是本批踩过的形制：第一版探针写成 `advance`，读数会变成"玩家点了所以 timer 没机会触发"，属假阴性。

## 升级条件

- 补上"超时＋进度条＋可取消＋多语言下宽度不撑破菜单"的完整屏件模板，并实测 `fixed rollback` 重放那条 ⇒ 升进 `renpy-script`（分支与演出）的一节。
- 若第二条独立通路（不同工程、不同人）撞到同一"菜单期 timer 生效"⇒ 标 🔁。
