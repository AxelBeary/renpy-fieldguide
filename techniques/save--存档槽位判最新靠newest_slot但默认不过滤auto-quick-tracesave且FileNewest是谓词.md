# 存档槽位屏"哪格是最新"要靠 `newest_slot()`，但它默认不过滤 `auto-`/`quick-`/`_tracesave-`，而 `FileNewest` 是谓词不是 Action

## 适用场景

在存/读档界面给最新那一格加角标或高亮；给存档改名、加删除按钮；或任何"我在剧本里/屏件里想知道最新档是哪一格"的需求。

B 站教程（黑凤梨A4 BV1mk4y1v7sU 最新存档标记／BV1fW4y1u7xA 删除存档按钮／BV19Xu76AE13 存档自定义命名）走的是老 API 名，**在本版照抄会直接 `NameError`**。

## 做法

### ① 名字先对上（本仓沙盒 `hasattr` 现读，8.5.3.26051504）

不存在：`renpy.get_saved`、`renpy.get_save_time`、`renpy.save_signature`、`SaveSlotName`、`SlotName`、`FileLatest`、`FileRollback`、`PageNameUp`。8.6.2 四通道复核：以上名字词边界仍全 0（`SlotName` 仅 `FileSlotName` 子串）。
存在：`renpy.newest_slot`、`slot_mtime`、`slot_json`、`rename_save`、`unlink_save`、`list_slots`；Action 侧 `FileAction`、`FileSave`、`FileLoad`、`FileDelete`、`FileNewest`、`FileSlotName`、`FileSaveName`、`FileTime`、`FileJson`、`FileUsedSlots`、`FileCurrentPage`、`QuickSave`、`FileTakeScreenshot`（定义集中在 [SDK:renpy/common/00action_file.rpy:187] 起那一片，逐条行号：187／196／226／236／258／279／324／334／343／439／514／560／632／747）。

存档"名字"不是 `renpy.save()` 的参数——实测签名（现读）：

```
BL|sig_save|(slotname, extra_info='', mutate_flag=False, include_screenshot=True, extra_json=None)
BL|save_kwarg_name_reject|"EXC=TypeError:save() got an unexpected keyword argument 'name'"
```

正解：第二个位置参数 `extra_info` 就是界面显示名，落盘成 `slot_json` 里的 `_save_name`，读回走 `FileSaveName` [SDK:renpy/common/00action_file.rpy:324]。**没有"改存档名"的 Action**，只有底层 `renpy.rename_save(old, new)` [SDK:renpy/loadsave.py:766]。

⚠️ 别把 `slot_json` 当"取一个字段"的函数：实测 `slot_json("3-save", "_save_name")` 抛 `TypeError: slot_json() takes 1 positional argument but 2 were given` [SDK:renpy/loadsave.py:656]。它**只收槽名、返回整份元数据 dict**；要按字段取值的是屏件侧的 `FileJson(name, key=...)`（它给的是子集，不含自定义字段）。

### ② "最新"怎么判：现成口有，但默认口径会脏

`renpy.newest_slot(regexp=None)` [SDK:renpy/loadsave.py:609] 返回 mtime 最大的槽名，空则 `None`。时间戳唯一来源是文件系统 mtime：`renpy.slot_mtime(slot)` → `get_cache(slot).get_mtime()` [SDK:renpy/loadsave.py:644]。

**本仓实测两趟（读数 1.502／1.505 那批的存档臂）给出的是与直觉相反的口径**：

```
BL|save_1 / save_2 → mtime .9501 / .9619
BL|newest_after_two|'2-save'            # 普通档之间正确
BL|save_auto / save_quick → auto-save .9745 / quick-save .9869
BL|newest_with_auto_present|'quick-save'   # ← auto-/quick- 被算进"最新"
BL|newest_negative_lookahead|'2-save'      # ← 传正则才滤得掉
BL|newest_before|'_tracesave-1'            # ← 引擎自己的 traceback 档也参与
```

⇒ **`newest_slot()` 不带过滤时把 `auto-save`／`quick-save`／`_tracesave-*` 全算进去**。存读档界面若直接拿它当"玩家最新存档"，玩家刚按过快速存档、或引擎刚写过回滚跟踪档，角标就跑到错误的格上。要限定数字槽必须自己传 `regexp`（实测 `r"^(?!auto-|quick-)\d"` 可把两条内部档滤掉）。

另两条计数级事实：`renpy.list_slots()` 在本沙盒列出 27 个槽，其中 `_tracesave-*` 10 个、`auto-1..9`、`c5-probe`、`d_a1-rt`、`m_probe_slot` ——**内部档与别的探针档一起枚举**（与 [techniques/save--list_saved_games无expired参数返回元组且把引擎内部档一起列出来.md] 同族病，`list_slots` 也吃这一条）。而 `m_bigger` 型判据"并列取谁"：源码用 `mtime >= max_mtime`（后遇到者胜出，取决于列举顺序）——本批未实测并列档 ⇒ ❓。

### ③ `FileNewest` 是谓词，⛔ 当 Action 跑

```
BL|file_newest_type|'function'
BL|file_newest_call_direct|'False'
BL|file_newest_run|"EXC=TypeError:'bool' object is not callable"
```

`FileNewest(name, page=None, slot=False)` [SDK:renpy/common/00action_file.rpy:334] **返回布尔**，用法是屏件条件 `if FileNewest(slot):`；把它塞进 `renpy.run()`／`action FileNewest(...)` 就是上面那条 `bool object is not callable`。

要高亮走官方那条已装配好的路：`FileSave`／`FileLoad` 自带选中态——`Button.per_interact` 经 `is_selected(action)` 把 role 置 `"selected_"`，于是 `style_prefix "slot"` 下会找 `slot_button_selected_*` 样式。要自己出角标就在 `button:` 那层加 `if FileNewest(...)`。

⚠️ 两条限制（本批只读到源码，未实测）：`FileSave` 的 `newest=` 形参文档写"Ignored"；选中态与确认框耦合（`confirm` 位），关掉确认框可能同时丢掉"最新"标记。

### ④ `File*` 帮助函数在屏外会静默给空值

```
BL|file_time_2|''        # 该槽确实存在（mtime 已实测），但 FileTime 回空串
BL|used_slots|[]         # FileUsedSlots() 在剧本 label 里回空表
```

它们默认按**当前屏的页变量**取槽（`page=None` → 从 `renpy.current_screen()` 拿），在存读档屏之外调用不报错、只回空。⇒ 想把存档信息用在别的界面（比如"上次玩的档"展示页），要么显式传 `page=`/`slot=`，要么改用 `renpy.slot_mtime`／`slot_json` 这条底层口。**"回空值"不是"档不存在"**，这条最容易把 QA 带偏。

### ⑤ 删除与缓存失效由引擎管

`FileDelete` [SDK:renpy/common/00action_file.rpy:514] 会先弹 `layout.yesno_screen(layout.DELETE_SAVE)` 再 `renpy.unlink_save`（`location.unlink` + `clear_slot`）；`get_sensitive=can_load` ⇒ 空槽自动灰。缓存侧 `clear_slot` 清该槽 Cache 并清 `newest_slot_cache`；**只有当该槽被 `slot_mtime`/`slot_json`/`slot_screenshot` 访问过（进 `accessed_slots`）才 `restart_interaction()`**。⇒ "删了档但界面没刷新"通常是这一条，不是 bug。

## 出处

- ✅ 本仓沙盒实测两趟：[sandbox/renpy-lab/game/bl_probe.rpy](../sandbox/renpy-lab/game/bl_probe.rpy) 的 `bl_saves` 臂（读数见上；两趟 `newest_with_auto_present` 同为 `quick-save`）。Ren'Py 8.5.3.26051504
- ✅ 一手读 SDK：上列行号本批逐条 `sed -n <行>p` 复核；`[DOC:save_load_rollback.html]`（`slot_json` 的 docstring 自陈返回 `_save_name`/`_renpy_version`/`_version`/`_game_runtime`/`_ctime` 与自定义字段）
- ⚠️ 选题触发（⛔ 当证据）：B 站黑凤梨A4 三部存档界面教程的标题；视频正文未取
- 相邻不重复：槽位元数据挂点走 [techniques/save--槽位-json-挂点-save-json-callbacks-就地改字典返回值被弃-extra-json-最后覆盖.md]（那张讲"往 json 里塞自定义字段"，本卡讲"读回与判最新"）；裸枚举含内部档的同族病走 [techniques/save--list_saved_games无expired参数返回元组且把引擎内部档一起列出来.md]

## 验证状态

✅ 一手（实测两趟＋源码直读）为 ①②④⑤ 的读数部分。以下明确未证：

- ❓ ②"并列 mtime 取后遇到者"未造并列档实测。
- ❓ ③ 选中态视觉高亮、以及 `confirm` 关掉后"最新标记丢失"——只读到源码分支，未出图。
- ❓ GUI 模板 `file_slots` 屏里"最新槽默认可见是否变化"未实测（本沙盒无 `screens.rpy`）。
- ⚠️ **本沙盒 savedir 是共享面**：`--savedir` 只管写的那一侧，工程内 `game/saves/` 仍参与启动期合并 ⇒ 私有目录里照样读到 `_tracesave-*` ×10、`auto-1..9` 与别的队探针档（`c5-probe`、`d_a1-rt`、`m_probe_slot` 都在 `list_slots` 读数里）。复跑这条判据要**写侧与读侧两处一起清**才谈"新玩家"；本批⛔ 清（删除权归用户），所以"并列 mtime 取谁"测不出来，读数里的污染档即现场证据。

## 反例

- ⛔ **`renpy.save(slot, name="...")`**：`TypeError`（实测）。名字走 `extra_info`。
- ⛔ **`renpy.slot_json(slot, "_save_name")`**：`TypeError`（实测），它单参、返回整 dict。
- ⛔ **`renpy.get_saved(...)`／`get_save_time(...)`**：不存在（实测 `hasattr` False 两趟）。
- ⛔ **`action FileNewest(...)` 或 `renpy.run(FileNewest(...))`**：`bool` 不可调用（实测）；`FileNewest` 只进条件。
- ⛔ **直接 `renpy.newest_slot()` 当"玩家最新存档"**：会被 `quick-save`/`auto-save`/`_tracesave-1` 顶掉（实测两趟）。
- ⛔ **在存读档屏之外用 `FileTime`/`FileUsedSlots` 并相信空值**：那是页变量取不到，不是没档（实测回 `''`／`[]`）。
- ⛔ **把 `renpy.get_save_data(slot)` 当"存档元数据"**：实测它的键面是整个 store（含别的队变量与本探针的 `BL_SINK`）⇒ 那是**存档里的 store 快照**，不是元数据表；要元数据用 `slot_json`。

## 升级条件

- 补齐"角标＋确认框＋改名输入框＋删除后刷新"整套槽位屏配方并出图实测 ⇒ 升进 `renpy-ui` 的一节。
- 并列 mtime 那条若被实测坐实（造两枚同秒档）⇒ 本卡加一条判据；两路独立撞到"内部档污染 newest"⇒ 标 🔁。
