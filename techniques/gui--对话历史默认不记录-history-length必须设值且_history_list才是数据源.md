# 对话历史默认不记录：config.history_length 必须设值，_history_list 才是数据源

## 适用场景

- 要做历史记录屏、回看已读台词、语音重播、跳到某句。
- 要在历史里显示立绘/语音按钮/说话人样式，而不是只列文本。
- 要按角色/章节过滤历史，或给历史条目加自定义字段。

不适用：只需要"最近一句"的场景（`last_say` 一类足够）；也不需要历史来替代存档。

## 做法

1. **先开记录**：

   ```renpy
   define config.history_length = 100
   ```

   **默认值是 `None` ⇒ 历史根本不记录**，`_history_list` 恒空。这是最常见的"历史屏做出来是空的"的原因。

2. **读数据源**：`_history_list` 是 `HistoryEntry` 列表；`_history` 可在运行时禁用/恢复记录（比如回想/回放时不想污染历史）。

3. **HistoryEntry 的字段**（8.5.3）：
   - `kind`：角色类型；显示中是 `"current"`，之后是 `"adv"` 或 `"nvl"`。
   - `who` / `what`：说话人名与台词。
   - `who_args` / `what_args` / `window_args` / `show_args`：原始显示时传给 who 文本、what 文本、窗口、say 屏的属性字典。
   - `image_tag`：`Character()` 的 image tag（没给就是 None）——历史里要显示"当时是哪个立绘"靠它。
   - `voice`：`_get_voice_info()` 返回的语音信息对象。
   - `rollback_identifier`：可传给 `RollbackToIdentifier()` 回滚到生成这条记录的那句；该位置已不在脚本日志里时动作会 insensitive。

4. **加自定义字段**：`config.history_callbacks` 里的回调会在每条 HistoryEntry 创建后拿到它，可往里塞项目自己的字段（章节号、译者注等）。

5. **历史屏**：官方模板工程自带 `history` 屏，读 `_history_list`；自定义时保留它依赖的字段，不要只取 `what`。

6. **回滚入口**：`RollbackToIdentifier(entry.rollback_identifier)`；`rollback_identifier` 只保证"脚本日志里还有该位置"时可回，不能当永久书签。

## 出处

- `[DOC:history.html]` — `config.history_length`、`_history`、`_history_list`、HistoryEntry 全字段、`config.history_callbacks`、`RollbackToIdentifier`。
- `[SDK:renpy/config.py:755]` — `history_length = None`。
- `[SDK:renpy/common/00library.rpy:493]` — `default _history_list = [ ]`。
- B站线索（只当选题）：黑凤梨「renpy 素材包 - 历史界面」`BV1aYyhYoEjS`；永远的空之女王「自定义历史记录界面」`BV11xDqYEETf`。

## 验证状态

- ✅ **文档一手**：默认值、字段表、回调、回滚动作逐字读自 8.5.3 `doc/history.html`。
- ✅ **源码一手**：`config.history_length = None` 与 `_history_list = [ ]` 在位。
- ✅ **静态 lint**：探针里 `config.history_length = 100`，8.5.3 lint 通过。
- ⚠️ **未实机**：没有读 `_history_list` 的实际条目，也没有验证 `voice`/`rollback_identifier` 在存档/回滚后的可用性。

## 反例

- **不设 `history_length` 就做历史屏**：永远是空的，且不报错——典型静默失败。
- **把 `rollback_identifier` 存进存档当永久书签**：脚本日志被清理或版本更新后它会失效，动作变 insensitive。
- **以为 menu 选项会进历史**：历史系统主要记 say 行；menu 选项是否进历史取决于菜单实现，别默认它一定在。
- **历史长度开太大**：每条 HistoryEntry 都带多个属性字典与语音信息，长线游戏会吃内存；按需设 100/200 这类值。
- **在回放/回想里不关 `_history`**：回想内容可能被重复记进历史；进 replay 前按需关掉。
- **自定义历史屏只读 `what`**：会丢掉 `who_args`/`what_args` 里的样式与 `image_tag`，导致"历史里的对话和当时长得不一样"。

## 升级条件

- 在沙盒里跑三句不同角色的话，读 `_history_list` 的字段、点一次 `RollbackToIdentifier`，并验证 `config.history_callbacks` 加字段后，本卡并入 `skills/renpy-ui` 的 references，新增「历史屏」一节。
- 若项目需要"跨章节/跨存档的历史归档"，另起一张卡，说明它超出 `_history_list`（只在当前上下文）的能力。
