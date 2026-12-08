# 回想用 Replay/EndReplay 把 label 当回放：结束后回到调用点，不是新存档

## 适用场景

- 做"回想/extra/名场面回放"：玩家点一条已看过的剧情，重播那段 label，结束后回到菜单或原界面。
- 想做"鉴赏序列"：一段 label 里有多个 scene/show/台词，整段回放。
- 想给回放加独立转场、独立游戏菜单行为（右键弹偏好而不是存档）。

不适用：要"从某句继续玩"（那是读档/回滚，不是 replay）；要"重新走分支"（那是新游戏或跳转）。

## 做法

1. **把要回放的段落写成一个 label**，正常写 scene/show/say；需要收尾时调 `renpy.end_replay()`（或 `EndReplay()` 动作）。

2. **从任意屏启动**：

   ```renpy
   textbutton "那段回忆" action Replay("memory_label")
   ```

   `Replay(label, scope={}, locked=None)`：
   - `scope`：进入回放时设置的变量字典；
   - `locked=True` 动作不可用；`False` 正常；`None`（默认）在"该 label 从未在任何周目看过"时自动不可用。

3. **结束后自动回到调用点**：官方原话是 control returns to the point where the replay was invoked；调用点可以在主菜单/游戏菜单/任意屏。

4. **判断当前是否在回放**：store 变量 `_in_replay` 是"进入回放时被 call 的 label 名"，不在回放时为 `None`。用它来禁用存档/成就/持久写入等副作用。

5. **独立转场**：`config.enter_replay_transition` / `config.exit_replay_transition`。

6. **回放上下文的作用域**：`config.replay_scope` 会给回放加入清理后的 store 变量；默认把 `_game_menu_screen` 设成偏好屏，所以回放中右键默认弹偏好，而不是存档/读档。

7. **Python 侧**：`renpy.call_replay(label, scope={})` 直接 call 一段回放；`renpy.end_replay()` 立即结束（不在回放里则什么都不做）。`EndReplay(confirm=True)` 会先问玩家确认。

8. **另一种序列回放**：`Start()` 也能放序列，但只能在主菜单或主菜单显示的屏里用；`Replay` 可以从任意屏发起。两者差别在"调用点"。

## 出处

- `[DOC:rooms.html]` — Replay 一节：`Replay` / `EndReplay` / `renpy.call_replay` / `renpy.end_replay` / `_in_replay` / `config.enter_replay_transition` / `config.exit_replay_transition` / `config.replay_scope`。
- `[SDK:renpy/common/00action_other.rpy:441]` — `class Replay(Action, DictEquality)`。
- `[SDK:renpy/common/00action_other.rpy:482]` — `class EndReplay(Action, DictEquality)`。
- B站线索（只当选题）：アキナ「回想功能、回想界面、定义列表数据和循环遍历」`BV16DKq6sErv`。

## 验证状态

- ✅ **文档一手**：动作签名、`_in_replay`、转场、`config.replay_scope`、与 `Start()` 的差别逐字读自 8.5.3 `doc/rooms.html`。
- ✅ **源码一手**：`Replay` / `EndReplay` 类在位。
- ✅ **静态 lint**：探针文件通过 8.5.3 lint（未直接实例化 Replay 动作，只核语法环境）。
- ⚠️ **未实机**：没有启动回放验证"结束后回到调用点"、没有验证回放中的存档/右键菜单行为、没有验证 `locked=None` 的"未看过"判定。

## 反例

- **以为 Replay 会新建存档/改周目状态**：它是回放，不是新游戏；但回放里的 `persistent` 写入、成就解锁、`$` 赋值仍会真实发生，必须自己用 `_in_replay` 挡住。
- **在回放里让玩家存档**：回放上下文不是正常游戏上下文；默认 `_game_menu_screen` 已被改成偏好屏，不要硬改回去。
- **`locked=None` 被当成"永远可点"**：它的语义是"该 label 没在任何周目看过就不可用"；要永远可点就显式 `locked=False`。
- **把 `Start()` 当 Replay 用**：`Start()` 只能在主菜单/主菜单屏，游戏内屏里点了不会按预期工作。
- **回放段落里带 menu 分支**：回放会真的走菜单；如果不想让玩家改状态，回放段落要写成线性、无副作用。
- **忘了 `EndReplay()`**：回放会一直走到 label 自然结束；在需要提前收尾的分支里要显式结束。

## 升级条件

- 在沙盒里做一个两段式回想：正常游戏 → 菜单点 Replay → 播完回到菜单；再验证 `_in_replay` 挡住持久写入后，本卡并入 `skills/renpy-script` 的 references，新增「回想/鉴赏三件套（Gallery / MusicRoom / Replay）」一节。
- 若项目要做"回想里也能选择分支"，另起一张卡，说明它已超出 Replay 的"线性回放"定位。
