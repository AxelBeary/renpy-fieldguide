# 快进在入口就把 `trans` 归零：`force` 与 `always` 翻不动它，而 `test` 通道量不出转场耗时

## 适用场景

"这段演出必须看完"（转场＋震屏＋黑幕）却被玩家连点或开快进整段吃掉；或反过来，要判断某个转场在快进态下到底跑不跑。

## 做法

### ① 两条入口都在函数开头归零，顺序在 `force` 之前

`with` 语句的 Python 侧 [SDK:renpy/exports/statementexports.py:210]：

```
if renpy.config.skipping:
    trans = None
if not (renpy.game.preferences.transitions or always):
    trans = None
```

函数侧 `renpy.transition(trans, layer=None, always=False, force=False, priority=0)` [SDK:renpy/exports/displayexports.py:687]（8.5.3 实测签名 `BL|transition_sig|'(trans, layer=None, always=False, force=False)'`；8.6.2 复核新增 `priority=0`）同样在 [SDK:renpy/exports/displayexports.py:715] 有 `if renpy.config.skipping: trans = None`，**然后才** `set_transition(trans, layer, force=force, priority=priority)`。

⇒ 判语：**快进是"入口归零"，不是"跑得快一点"**。`always` 只覆盖 `preferences.transitions` 那一维，`force` 是交给 `set_transition` 的另一件事——**两者都排在 skipping 判断之后**，所以⛔ 把 `force=True`/`always=True` 当"必须播完"的解药。（这是最容易误用的一条：两个参数在文档里都存在、都"看起来像"强制位。）

渲染侧还有一道：`suppress_transition = renpy.config.skipping or renpy.game.less_updates` [SDK:renpy/display/core.py:2622]，而 `less_updates` 出厂 `False` [SDK:renpy/game.py:87]。

### ② `config.skipping` 的真实取值面（本仓实测出厂值）

```
BL|cfg_skipping|None            BL|cfg_allow_skipping|True
BL|cfg_skip_delay|5             BL|cfg_fast_skipping|False
BL|cfg_skip_during_text|False   BL|pref_skip_unseen|False
BL|pref_transitions|2           （preferences.py:126-128 注释：2 = All transitions）
```

⇒ **老教程里的 `config.skip_after`、`config.enter_skipping_transition` 在本版根本不存在**，而且它们⛔ 是"静默死键"——写与读都当场抛 `Exception: config.X is not a known configuration variable.`（本仓实测四条：`allow_slow_text`／`skip_after`／`enter_skipping_transition`／`save_suffix`，见 [techniques/workflow--外部教程配方名不可照抄-未知config名写了当场抛而未知gui名静默收下没人读.md]）。8.6.2 四通道复核：这四个 config 名仍全 0（117 页文档），保留 8.5.3 实测的"当场抛"语义。

### ③ "连点吃转场"是另一条链，别和快进混

`config.dismiss_blocking_transitions = True` 出厂（实测）[SDK:renpy/config.py:1182]，配 `_dismiss_pause`（实测出厂 `True`）。快进态下**首个 dismiss 只关快进不翻页**（既有口径），而转场期间的点击映射在 `"dismiss"` 与 `"dismiss_hard_pause"` 之间切换。

`renpy.pause(hard=True)` 救不了任何事：`pause(delay=None, music=None, with_none=None, hard=False, predict=False, …)` [SDK:renpy/exports/statementexports.py:99]，快进下 `if renpy.config.skipping == "fast": return False` [SDK:renpy/exports/statementexports.py:148]，docstring 自己写「tl;dr - Don't use renpy.pause with hard=True」[SDK:renpy/exports/statementexports.py:141]。**本仓实测坐实返回值**：

```
BL|armA_skipping_now|'fast'      BL|armA_pause_hard_return|False
```

⇒ 想让某段不被跳，唯一可行的杠杆是**进入前临时置 `config.skipping = None`**（引擎自己就这么干：`menuexports.py` 的选项断快进、`00gamemenu.rpy`、`00action_menu.rpy` 里的 `_return_skipping` 一族），用完必须恢复，否则玩家侧 Tab 状态与 `_skipping` 门控错位。

## 出处

- ✅ 一手读 SDK：上列锚点行号已按 8.6.2 复核（行为读数原核于 Ren'Py 8.5.3.26051504）
- ✅ 本仓沙盒实测：[sandbox/renpy-lab/game/bl_probe.rpy](../sandbox/renpy-lab/game/bl_probe.rpy) 的 `bl_skip` 臂——config/prefs 出厂值现读、`renpy.pause(hard=True)` 在 fast 下回 `False`、`renpy.transition` 签名
- ❓ **耗时判据本批不成立**：同一臂里 fast 与正常两组的 `with Dissolve(3.0)` 耗时读数是 `0.001` 与 `0.004` 秒（正常组也几乎为 0）⇒ 该通道**测不出转场有没有播**。候选成因两条并列、未择一：测试框架在转场超过 `_test.transition_timeout`（默认 5.0，[SDK:renpy/test/testsettings.py:80]）时自行 `less_updates = True` 并记 `"skipped_transition"` [SDK:renpy/test/testast.py:834-836]；以及 `with` 的等待被该通道的交互推进吃掉。本批已把 `_test.transition_timeout` 抬到 9.0 仍为 0，两成因都未排除。
- ❓ 同臂另一读数与源码分支冲突：fast 态下 `renpy.transition(Dissolve(3.0), always=True, force=True)` 之后 `renpy.get_transition()` 回的是 Dissolve（`BL|armC_queued_read|<partial ... Dissolve'> (3.0,)`），而 `displayexports.py:715` 的分支应已把 `trans` 置 `None` ⇒ 疑似 `set_transition(None, ..., force=True)` 不清队列。**未查明，⛔ 当配方**，只登记现象。
- ⚠️ 选题触发（⛔ 当证据）：B 站黑凤梨A4 BV1PG4y1L7zL「[RenPy] 禁止玩家跳过转场的方法」

## 验证状态

① ② ③ 的源码分支与出厂值为 ✅一手；③ 里 `pause(hard=True)` 返回 `False` 为 ✅实测。

**"快进会把转场整段跳过"这句在运行时⛔ 标已证**——本批的量法是错的仪器（test 通道耗时）。要坐实请换通道：无头 `render_to_file` 取帧（[techniques/tooling--离线取帧法render_to_file做演出验收.md]）或 `renpy.get_transition()` 入队读数，别拿 test 通道的墙钟差。

## 反例

- ⛔ **`with dissolve, force=True` / `renpy.transition(t, force=True)` 当"不许跳"**：`force` 排在 skipping 之后（①），文档写了它但作用面是另一件事。
- ⛔ **`always=True` 当"不许跳"**：它只豁免 `preferences.transitions`（玩家关了转场这一维）。
- ⛔ **`renpy.pause(hard=True)` 保时长**：fast 下直接 `return False`（实测），docstring 自己劝退。
- ⛔ **`config.skip_after = 5`／`config.enter_skipping_transition`**：本版无此键，写了**当场抛**（实测），别按"死键"理解成"写了没用"。
- ⛔ **拿 `test` 通道的耗时当转场证据**：见 ❓ 条，本批两臂恒 0 ms。
- ⛔ **拿 `renpy.block_rollback()` 当禁跳杠杆**：它不碰 `config.skipping`、不抑制转场，只影响回滚链；`purge=True` 还会 `del self.log[:]` 清空整链（真·退不出去）。

## 升级条件

- 用正确仪器（离线取帧或 `get_transition` 对照）把①的运行时那一格补成 ✅ ⇒ 本卡可升进 `renpy-script` 的"演出保护"一节。
- ❓ 那条 `set_transition(None, force=True)` 现象若查明 ⇒ 单开一张"转场队列的清空语义"卡；查明前⛔ 进任何配方。
