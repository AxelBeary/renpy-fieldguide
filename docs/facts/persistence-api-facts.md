# 存档 / persistent / 回滚 / 存档签名 接口事实卡

> 本卡是**孤儿域收敛**：现状"存档签名、槽位 JSON、persistent 迁移、看过判据、回滚三口径"四个地方各写一片、中间层无人。
> 本卡只做**引擎接口层的一手事实源**（函数级签名 + 真实挂点 + 静默坑），原锚点为 8.5.3 SDK 亲读，属 ✅ 源码级一手；2026-12 已按 8.6.2 SDK 复核并重标锚点/行号，历史实测标注保留。
> 并行期未跑引擎：凡"运行期实际表现"一律标 ⚠️/❓，**不得当实测结论用**。实机验证由主代理收口串行执行。
> 分工边界：**"什么 store 变量进档 / 不进档"归 `techniques/save--define-与对象字段修改都不进存档只有-default-与顶层赋值进.md`**，本卡不重复它；本卡补它没覆盖的 **persistent 字段侧、签名侧、槽位 JSON 侧、看过判据侧、回滚三口径收敛侧**。

## 〇、版本口径（先钉死，防拿旧文档下结论）

- 本机 SDK `<RenPySDK>\renpy\` = **8.6.2**；文档 `<RenPySDK>\doc` = 8.6.2（**117 页**）。✅（2026-12 复核；本卡初版建立时为 8.5.3 / 113 页）
- `config.persistent_callback`、`persistent._version`、`renpy.seen_translation()/mark_translation_seen()/mark_translation_unseen()` **都是 8.4.0 新增**，非 8.5 才有。✅ `[DOC:changelog.html]`（8.4.0 段列出这三件"new"）+ `[DOC:config.html]`（persistent_callback 原文"A value of None implies that the data predates this feature being added in **Ren'Py 8.4**"）。
- 老档（8.4 前造的 persistent）`_version` 读到 `None` 是**预期值**，不是缺陷。✅

---

## 一、persistent：对象语义、merge、register_persistent、_version、persistent_callback

### 1.1 全局单例与字段读语义
- 引擎持有一个全局 persistent 对象：`renpy.game.persistent = Persistent()`，脚本侧 `persistent` 变量即它。✅ `[SDK:renpy/persistent.py:150]`
- **`Persistent.__getattr__` 对未定义字段返回 `None`，不抛异常**（`__` 双下划线名才抛 `AttributeError`）。✅ `[SDK:renpy/persistent.py:68-72]` ⇒ 见 §六静默坑 S1。
- 判"字段到底设过没有"用 `persistent._hasattr(field_name)`（能区分"显式设成 None"与"从没设过"）。✅ `[SDK:renpy/persistent.py:74]`、`[DOC:persistent.html]`
- 未设字段要非-None 默认值，官方正解是 **`default persistent.<field> = ...`**，不是靠读 None 再判。✅ `[DOC:persistent.html]`（`default persistent.main_background = "princess_not_saved"` 示例）
- 结构：内置进度字段有 `_preferences / _seen_ever / _seen_images / _chosen / _seen_audio / _seen_translates / _changed / _version`，均以 `_` 开头（保留，勿占）。✅ `[SDK:renpy/persistent.py:39-58]`

### 1.2 `merge(other)`（不是 init python 概念，是"多源合并"）
- 签名 `renpy.persistent.merge(other)`：`other` 必须是另一个 Persistent 对象，把它并进全局 persistent。✅ `[SDK:renpy/persistent.py:365]`
- 逐字段合并：比较 `persistent._changed[f]` 与 `other._changed[f]` 两个时间戳，**较新的一方当 `new`、较旧的当 `old`**，再调该字段注册的合并函数。✅ `[SDK:renpy/persistent.py:380-407]`
- **调用时机不是"init python"**，而是 `renpy.persistent.update()` 里对每个比本机 `persistent_mtime` 新的磁盘档调用 merge。✅ `[SDK:renpy/persistent.py:471-478]`
- `update()` 的触发点（一手）：① 每次**非自动**存档 `renpy.save()` 头部先 `renpy.persistent.update()`；✅ `[SDK:renpy/loadsave.py:250-251]` ② `renpy.save_persistent()`＝`renpy.persistent.update(True)`（强制落盘）；✅ `[SDK:renpy/exports/persistentexports.py:218]` ③ `check_update()` 检测到磁盘上有更新新 persistent 后 `update()+restart_interaction()`。✅ `[SDK:renpy/persistent.py:414-438]`
- 用途定性 `[DOC:persistent.html]`：合并发生在"U 盘上的 persistent 与本机 persistent 需要并"这类多副本场景；默认取"更新的那份字段值"，**这不是玩家每次改 persistent 都会走的路径**。⚠️（合并触发条件未实测）

### 1.3 `register_persistent(field, func)`（治的是 merge，不是迁移）
- 签名 `renpy.register_persistent(field, func)`：注册某字段的自定义合并函数，覆盖默认"取新值"。✅ `[SDK:renpy/persistent.py:317]`、`[DOC:persistent.html]`
- `func(old, new, current)` 三参：`old`＝旧对象该字段值、`new`＝新对象该字段值、`current`＝当前全局对象该字段值；**返回新字段值**。✅ `[SDK:renpy/persistent.py:322-343]`
- 注册表是模块级 `registry = {}`，引擎自己给 `_seen_ever/_seen_images/_seen_audio/_chosen` 预注册了 `dictset_merge`（并集：`current.update(old); current.update(new); return current`）——这就是"看过记录跨设备只增不减"的机制。✅ `[SDK:renpy/persistent.py:349-362]`
- 官方典型用法：`persistent.endings` 这类**集合并集**，用 `init python:` 里 `renpy.register_persistent('endings', merge_endings)`。✅ `[DOC:persistent.html]`
- 🔴 **口径纠偏（防读宽）**：`register_persistent` 管的是**同一字段两份值怎么合**（merge 腿）；**老存档结构迁移不归它**，归 `config.persistent_callback`（见 1.4）。两者名字像、职责不同层。
- 仓库长期资产命中：**`register_persistent` 零命中**（详见 §七负证据）。

### 1.4 `_version` 与 `config.persistent_callback`＝老 persistent 结构迁移的正解
- 新建 Persistent 时 `self._version = renpy.config.version`；`_clear()` 也会重置 `_version`。✅ `[SDK:renpy/persistent.py:58,100]`
- **每次从磁盘 load persistent（含 `init()` 与 `update()` 里的 merge 后）都会调 `Persistent._update()`，`_update()` 末尾若 `config.persistent_callback` 非 None 就 `cb(self)`**。✅ `[SDK:renpy/persistent.py:145-146]`（`_update` 定义 `:104`，`load()` 调它 `:249`）
- 迁移正解（`[DOC:config.html]` 原文）：callback 读 `data._version` 判"这数据源自哪个版本 / 上次迁到哪"，就地改 `data`，再把 `data._version = config.version` 写回；`None` 代表数据早于 8.4。
- 🔴 硬约束：`config.persistent_callback` **必须用 `define` 或写在 `python early` 块里**，因为 **persistent 在 `init python` 之前就加载**、回调也随之被调；写在 `init python` 里＝第一次加载时还没设上，迁移静默不跑。✅ `[SDK:renpy/persistent.py:254-283]`（`init()` 早于常规 init）+ `[DOC:config.html]`（"must be set with either the define statement, or inside a `python early` block"）+ `[DOC:persistent.html]`（"persistent data is loaded before `init python` blocks are run"）。⇒ 见 §六静默坑 S3。
- persistent 字段只应存 Python/Ren'Py 原生可 pickle 类型；要用自写类，类须定义在 `python early` 且**可 pickle 且实现 `__eq__`**。✅ `[DOC:persistent.html]` + `[SDK:renpy/persistent.py:170-172]`（见 §六 S2）

### 1.5 MultiPersistent（跨游戏共享，另一套东西，勿与 persistent 混）
- `MultiPersistent(name, save_on_quit=False)` **必须在 init 阶段造**（`renpy.game.context().init_phase` 判），否则抛"must be created during the init phase"。✅ `[SDK:renpy/persistent.py:643-644]`、`[DOC:persistent.html]`（"should only be called at init time, preferably using `define`"）
- 落点与本机 persistent 目录**不同**：Windows 在 `~/RenPy/Persistent` 与 `%APPDATA%/RenPy/persistent`；android/ios 因安全策略退回 `config.savedir`。✅ `[SDK:renpy/persistent.py:650-668]`
- `_MultiPersistent.save()` 写 `<file>.new` 再 rename，**不受 `config.save_persistent` 约束**（那是主 persistent 的闸门）。✅ `[SDK:renpy/persistent.py:616-635]` 对照主存 `:520`

---

## 二、save/load 接口全族 + 槽位 JSON 挂点

### 2.1 公开函数族（精确签名）
| 函数 | 签名（一手） | 关键语义 |
|---|---|---|
| `renpy.save` | `save(filename, extra_info='', *, extra_json=None)` | `extra_json` **keyword-only**；内部实现另有 `mutate_flag/include_screenshot` 但不公开。✅ `[SDK:renpy/loadsave.py:214]`、`[DOC:save_load_rollback.html]` |
| `renpy.load` | `load(filename)` | 成功则**不返回**（走 `_after_load` 解冻）。✅ `[SDK:renpy/loadsave.py:710-734]` |
| `renpy.get_save_data` | `get_save_data(filename)` | **只读不改变游戏态**，返回 default store 相对变量名→值 的 dict（剥 `store.` 前缀）。✅ `[SDK:renpy/loadsave.py:737-752]` |
| `renpy.list_saved_games` | `list_saved_games(regexp=r".", fast=False)` | 见 2.2 与既有卡。✅ `[SDK:renpy/loadsave.py:504]` |
| `renpy.list_slots` | `list_slots(regexp=None)` | 只回非空槽名列表（`regexp` 为**前缀**匹配语义）。✅ `[SDK:renpy/loadsave.py:579]` |
| `renpy.newest_slot` | `newest_slot(regexp=None)` | 最新修改的槽名或 None。✅ `[SDK:renpy/loadsave.py:609]` |
| `renpy.slot_json` | `slot_json(slotname)` | 返回该档元数据 dict（含自定义字段），空槽 None。✅ `[SDK:renpy/loadsave.py:656]` |
| `renpy.slot_mtime` / `slot_screenshot` | `(slotname)` | mtime / 截图 displayable。✅ `:644,680` |
| `renpy.can_load` | `can_load(filename, test=False)` | 槽是否存在。✅ `:693` |
| `renpy.unlink_save`/`rename_save`/`copy_save`/`cycle_saves` | 见源码 | 删/改名/复制/轮转。✅ `:755,766,780,792` |
| `renpy.take_screenshot` | `take_screenshot()` | **公开文档要求：`renpy.save()` 之前应调它**，否则截图可能是旧的。✅ `[DOC:save_load_rollback.html]`（"should be called before this function"）+ 内部 `interface.get_screenshot()` `[SDK:renpy/loadsave.py:286-289]` |

### 2.2 `list_saved_games` 元组真实形状（补正既有卡）
- `fast=False` 时每项是 **4 元组 `(slot, extra_info, screenshot_displayable, mtime)`**，非"（文件名, 信息对象）"二元组。✅ `[SDK:renpy/loadsave.py:574]`（`rv.append((s, extra_info, screenshot, mtime))`）
- `extra_info` 来源＝元数据里的 `_save_name`（即 `renpy.save` 的 `extra_info` 参），**从 JSON 读、不是从 pickle 读**。✅ `[SDK:renpy/loadsave.py:567]`
- `fast=True` 走"只列名字"分支（等价 `list_slots`），不组 4 元组。✅ `[SDK:renpy/loadsave.py:556-557]`
- 内部档（`_tracesave-*`、`_reload*`）会一起列出——**这条与既有卡同题、以既有卡为准**，本卡不重述计数纪律。
- ⚠️ 既有卡 `save--list_saved_games…` §2 写作"每一项是 (文件名, 信息对象)"与 4 元组实形不符，已登记 ledger「请主代理合入」。

### 2.3 存档 zip 的内部件（理解签名/JSON 的前置）
一个标准档是 zip，`SaveRecord.write_file` 顺序写入：`screenshot.png` / `extra_info` / `json` / `renpy_version` / `log`（真正序列化的游戏态）/ `signatures`。✅ `[SDK:renpy/loadsave.py:189-208]`
- `log` ＝ `dump((roots, renpy.game.log))` 的产物（"存什么值"的机制归 define 卡，此处只给件名）。✅ `[SDK:renpy/loadsave.py:256-263]`
- `signatures` ＝ `renpy.savetoken.sign_data(self.log)`——**签的是 `log` 的字节**（见 §三）。✅ `[SDK:renpy/loadsave.py:207]`

### 2.4 槽位 JSON 与 `config.save_json_callbacks` 的真实挂点（仓库此前无人写这层）
- 元数据 dict 在 `renpy.save()` 里先塞 5 个引擎键：`_save_name / _renpy_version(=list(version_tuple)) / _version(=config.version) / _game_runtime / _ctime`。✅ `[SDK:renpy/loadsave.py:291-297]`
- **挂点原文**：紧接着 `for i in renpy.config.save_json_callbacks: i(json)`——回调**就地改 `json` 字典、返回值被丢弃**（没有 `json = i(json)`）。✅ `[SDK:renpy/loadsave.py:299-300]`
- 之后才 `if extra_json is not None: json.update(extra_json)`，最后 `json = json_dumps(json)`。✅ `[SDK:renpy/loadsave.py:302-305]`
- ⇒ **覆盖次序（一手）**：引擎默认键 < 各 callback 写入 < `extra_json`（`extra_json` 最后 `.update`、同键名它赢）。✅
- `config.save_json_callbacks` 是**列表**（默认 `[ ... ]` 空），注册方式 `config.save_json_callbacks.append(fn)`（官方示例在 `init python:`）。✅ `[SDK:renpy/config.py:549]`、`[DOC:config.html]`
- 回调收到的 dict 里 `_` 开头的键是引擎自用、勿改；回调只能写 JSON 兼容类型（数/字符串/list/dict）。✅ `[DOC:config.html]`
- 读回：`renpy.slot_json(slot)`（含自定义字段）或屏函数 `FileJson(name, key)`（`key=None` 回整 dict；自定义字段 `FileJson` 也能读，但 `FileSaveName` 只读 `_save_name`）。✅ `[SDK:renpy/common/00action_file.rpy:313,332]`、`[DOC:config.html]`
- `slot_json` 读回的是经 `wrap_json` 包成的 `RevertableDict`。✅ `[SDK:renpy/loadsave.py:816-858]`
- ⚠️ **回调触发时机未实测**：`save_json_callbacks` 只在 `renpy.save()` 内被遍历——自动存档路径同样进 `save()`（`mutate_flag=True` 分支），理论一致，本批未跑引擎坐实。

---

## 三、savetoken.py：存档/persistent 的完整性签名（ECDSA），不是内容门禁

### 3.1 它到底管什么
- 管**"这份档的字节是不是被受信任的密钥写出来的"**，用 ECDSA（曲线 `NIST256p`）对**序列化后的 `log` 字节**签名，附在 zip 的 `signatures` 件。✅ `[SDK:renpy/savetoken.py:212]`（`create_token` 生成 `SigningKey`）、`[SDK:renpy/loadsave.py:207]`
- **签/验两套密钥**：`signing_keys`（本机私钥，落盘 `security_keys.txt`）、`verifying_keys`（公钥列表）。✅ `[SDK:renpy/savetoken.py:37-40,215-219]`
- 签名串编码：一行 `signature <verifying_key_DER_b64> <sig_b64>`。✅ `[SDK:renpy/savetoken.py:81-96]`

### 3.2 加载校验链（check_load / check_persistent）
- 读档：`renpy.load()` → `renpy.savetoken.check_load(log_data, signature)`，返回 False 直接**不加载**。✅ `[SDK:renpy/loadsave.py:718-721]`
- `check_load` 短路顺序（一手）：① `token_dir is None` → True（不校验）；② `not signing_keys` → True；③ `renpy.emscripten`（Web 沙箱）→ True；④ `verify_data(log, signatures)` 命中受信任公钥 → True；⑤ 否则弹 `gui.UNKNOWN_TOKEN` 问用户，用户放行后再问 `gui.TRUST_TOKEN` 决定是否把新公钥加进 `verifying_keys`（写回 `security_keys.txt`）。✅ `[SDK:renpy/savetoken.py:141-186]`
- persistent 校验：`check_persistent(data, signatures)`——**`should_upgrade` 为真直接放过**（旧格式档升级期不误伤），否则必须 `verify_data` 通过。✅ `[SDK:renpy/savetoken.py:188-199]`；主 persistent 写入即 `dumps + zlib.compress + sign_data(data)`。✅ `[SDK:renpy/persistent.py:531-535]`
- `should_upgrade`：`config.save_directory is None` 时置真；或本机该 `save_directory` 尚未记进 `tokens/upgraded.txt` 时置真（首次给它补签名）。✅ `[SDK:renpy/savetoken.py:290-353]`

### 3.3 关键运维口径（作者外发存档 / 换机）
- 签名密钥是**每台机器自动生成**的（`~/…/saves/<game>/tokens/security_keys.txt`，由 `path_to_saves(gamedir,"tokens")` 定）。✅ `[SDK:renpy/savetoken.py:301-313]` ⇒ **A 机造的档拿到 B 机会被判未知签名 → 弹警告**。⚠️（弹框后果未实测）
- 作者要分发"别人打开不报警"的档：控制台跑 `print(renpy.get_save_token_keys())` 取本机公钥，填进 `config.save_token_keys`（**define 或 python early 设**）预信任。✅ `[DOC:config.html]`、`[SDK:renpy/savetoken.py:318-338]`、`[SDK:renpy/config.py:1402]`
- `save_token_keys` 只收**公钥（verifying key）**；填私钥会抛"In config.save_token_keys, the signing key … but the verifying key … is required"。✅ `[SDK:renpy/savetoken.py:324-338]`
- 升级旧档：`upgrade_savefile` 往 zip 追加 `signatures`（若无），并保留 atime/mtime。✅ `[SDK:renpy/savetoken.py:221-239]`

### 3.4 与既有"内容补丁装没装"卡的关系（上下游＝不同层，正交）
- 那张卡管**打包/内容存在性**（build.archive/classify ⇒ "没装则字节不在主包"）；本层 savetoken 管**运行期每档完整性**。
- 唯一耦合点：**两张卡都在处理"跨版本/跨副本时引擎怎么认出这份东西"**。内容补丁靠"有个只在补丁里出现的名字参与编译"表达"装没装"；savetoken 靠"log 字节能否被受信任公钥验过"表达"这档可不可信"。前者判内容在不在，后者判字节真不真——**别把 savetoken 当内容门禁，也别把补丁 flag 当完整性校验**。
- ⚠️ 老档读不进的真正常见原因是**脚本结构变了导致回滚找不到停点**（`config.load_failed_label` / "Perhaps the script changed in an incompatible way?" `[SDK:renpy/rollback.py:858-860]`），**不是 savetoken 拒签**——诊断时先分层，别错怪签名。

---

## 四、回滚三口径收敛（本卡＝该域唯一事实源候选，归属建议见 ledger）

仓库现状：回滚口径散在 `docs/facts/deep-customization-map.md`、`docs/facts/minigame-capability-facts.md`、`docs/WORKFLOWS.md`、若干 `techniques/minigame--*.md`（多为只读共享台账，本批不改，归属建议进 ledger）。本节给**接口级唯一收敛**。

### 4.1 三个"看起来都像关回滚"的函数，其实是三件事（一手区分）
| 函数 | 内部动作 | 语义 | 可逆 |
|---|---|---|---|
| `renpy.block_rollback(purge=False)` | `log.block()`：`rollback_block += rollback_limit; rollback_limit = 0`，`purge=True` 再 `del log[:]` | **墙**：不许回滚到此语句之前（此后无有意义回滚点） | 否（`purge=True` 连历史一起清） |
| `renpy.suspend_rollback(flag)` | `log.suspend_checkpointing(flag)`：置 `checkpointing_suspended`、本块 checkpoint 降级为软、`not_greedy=True` | **跳过一段**：回滚会跨过被挂起的区间，直接跳到区间前 | 是（`suspend_rollback(False)` 恢复） |
| `renpy.fix_rollback()` | `log.fix_rollback()`：把 log 内所有 `rb.fixed=True` | **定妆**：可回看已做决定但改不了（回滚穿过它进入 fixed 模式） | 否 |

三源一手：`[SDK:renpy/exports/rollbackexports.py:132,144,160]`（公开壳）＋ `[SDK:renpy/rollback.py:806,796,842]`（`RollbackLog.block/suspend_checkpointing/fix_rollback` 本体）。文档：`[DOC:save_load_rollback.html]`（block 段带"Blocking rollback is user-unfriendly"警告；suspend 段"Rollback will skip sections…"）。
- ⚠️ **最易混的一条**：`block_rollback` ≠ `suspend_rollback`。前者"从此不能回越过我"，后者"这段被跳过、能恢复"；小游戏既有卡把两者并列成"或"，机制上并不等价。

### 4.2 玩法侧 config 旋钮（一手值）
- `config.rollback_enabled = True`（总开关；关则 `can_rollback()/rollback()` 直接拒）。✅ `[SDK:renpy/config.py:64]`、`[SDK:renpy/exports/rollbackexports.py:80,228]`
- `config.rollback_length = 128`（回滚 log 长度**上界**，超出从头裁）。✅ `[SDK:renpy/config.py:67]`、`[SDK:renpy/rollback.py:585]`
- `config.hard_rollback_limit = 100`（可硬回滚的 checkpoint 数上限）。✅ `[SDK:renpy/config.py:79]`、`[SDK:renpy/rollback.py:756]`
- `config.keep_rollback_data = False`（回滚中点击是否保 roll-forward 缓冲）。✅ `[SDK:renpy/config.py:71]`
- `config.auto_clear_screenshot = True`（checkpoint 时清截图缓存）。✅ `[SDK:renpy/config.py:1017]`
- `config.load_failed_label = None`（读档回滚失败时的跳转 label；未设则"Could not load…script changed"抛错）。✅ `[SDK:renpy/config.py:1053]`、`[SDK:renpy/rollback.py:848-871]`
- `config.ex_rollback_classes = []`（某类曾继承 object 现不继承、又不想回滚报错时列入豁免）。✅ `[SDK:renpy/config.py:1457]`、`[SDK:renpy/rollback.py:413-422]`
- 注意拼写：**是 `rollback_enabled`（带 d）**，不是 `rollback_enable`。✅ `[SDK:renpy/config.py:64]`
- store 侧闸门变量：`_rollback`（关回滚的 store 旗）、`_greedy_rollback`（读档回滚贪心与否）。✅ `[SDK:renpy/exports/rollbackexports.py:83,222]`、`[SDK:renpy/rollback.py:1139-1140]`

### 4.3 内存侧：`renpy.profile_rollback()`（唯一正解，与玩法侧无关）
- `renpy.profile_rollback()`：`:doc: memory`，把回滚 log 逐 store 变量的内存归因写 `memory.txt`+stdout。**它是诊断工具，不是开关**。✅ `[SDK:renpy/memory.py:429]`
- 与 `renpy.profile_memory()/diff_memory()` 同族（内存审计三件套），仓库 `docs/facts/deep-customization-map.md` 附录 G 已列名——本卡只补"它属内存侧、勿与 rollback_* 旋钮混为玩法侧"。

### 4.4 接口侧：状态查询与手动回滚
- `renpy.rollback(force=False, checkpoints=1, defer=False, greedy=True, label=None, abnormal=True, current_label=None)`（`current_label` 实现层有、`:args:` 文档未列）。✅ `[SDK:renpy/exports/rollbackexports.py:181]`、`[DOC:save_load_rollback.html]`
- `renpy.in_rollback()` / `renpy.can_rollback()` / `renpy.in_fixed_rollback()` / `renpy.roll_forward_info()` / `renpy.get_identifier_checkpoints(identifier)`。✅ `[SDK:renpy/exports/rollbackexports.py:63,73,92,29,242]`
- `renpy.checkpoint(data=None, *, hard=True)`：把当前语句设为可回滚点；**调用后本语句不得再与用户交互**（否则用户回滚不了）。✅ `[SDK:renpy/exports/rollbackexports.py:103]`、`[DOC:save_load_rollback.html]`
- `renpy.retain_after_load()`：让"当前语句到下一个 checkpoint 之间"改的数据在**读档后保留**（编辑类界面用）。✅ `[SDK:renpy/exports/rollbackexports.py:170]`、`[DOC:save_load_rollback.html]`
- 免回滚类：`NoRollback` 与省内存版 `SlottedNoRollback`（`__slots__` 场景）；实例不进回滚，经它可达的对象若无其它路径也不回滚。✅ `[SDK:renpy/rollback.py:60-85]`
- 对象字段级排除：属性上 `nosave`，回滚遍历另看 `noreach`。✅ `[SDK:renpy/rollback.py:134-137]`
- 序列化/存档用的 freeze/unfreeze：`log.freeze()`→存档；`log.unfreeze(roots,label="_after_load")`→读档（`renpy.load` 尾部即此）。✅ `[SDK:renpy/rollback.py:1058-1142]`、`[SDK:renpy/loadsave.py:734]`

---

## 五、看过判据：`seen_translation` 一族与"玩家看过哪些台词"

### 5.1 三个函数（8.4 新，一手签名）
- `renpy.seen_translation(tlid)`：`tlid` 为翻译 id 字符串；**同时查原串与 `hash64(tlid)`** 是否在 `persistent._seen_translates`。✅ `[SDK:renpy/exports/persistentexports.py:156-174]`
- `renpy.mark_translation_seen(tlid)`：按 `config.hash_seen`（默认 True）决定塞 hashed 还是原串。✅ `:177-192`、`[SDK:renpy/config.py:1574]`
- `renpy.mark_translation_unseen(tlid)`：hashed 与原串都 discard。✅ `:195-208`
- 后端是 persistent 的 `_seen_translates` **集合**。✅ `[SDK:renpy/persistent.py:54]` ⇒ 因此它跨存档持久、且受 §一 merge（并集）影响——但注意：`_seen_translates` **未在 §1.3 的 `dictset_merge` 预注册清单里**（那四条是 `_seen_ever/_seen_images/_seen_audio/_chosen`），merge 时 `_seen_translates` 走 `default_merge`（取新值、非并集）。✅ `[SDK:renpy/persistent.py:359-362]` 对比缺此项。⚠️（跨设备"看过台词"是否丢失，机制推演、未实测——若要并集须自行 `renpy.register_persistent('_seen_translates', dictset_merge)`）

### 5.2 同族"看过"判据（一次列全，防到处找）
- `renpy.seen_label(label)` / `mark_label_seen` / `mark_label_unseen` → `_seen_ever`。✅ `[SDK:renpy/exports/persistentexports.py:30,48,64]`
- `renpy.seen_image(name)` / `seen_audio(fn)` → `_seen_images` / `_seen_audio`。✅ `:113,76`
- `renpy.is_seen(ever=True)`：当前这句是否看过（走 context，非 persistent）。✅ `:221-232`
- `renpy.is_seen_allowed()`：replay 中且 `config.no_replay_seen` 为真时返回 False。✅ `:235-242`

### 5.3 用途与巡检价值
- 回想房/gallery 解锁走 `seen_label`/`seen_image`；**翻译完成度巡检**走 `_seen_translates`：`len(persistent._seen_translates)` 对某语言的 tlid 全集求覆盖比，可量化"玩家真读过多少译文"。⚠️（tlid 全集来源＝字符串抽取，本卡未接、未实测）

### 5.4 名字口径四通道自证（契约 §四.3，因官方参考页缺锚）
- `.py` 通道：**命中**（`persistentexports.py`，✅ 一手即名实依据）。
- 8.6.2 文档 117 页复核通道：**grep `id="renpy.seen_translation"` ＝ 0 命中**（`translation.html` 亦 0；同批阳性对照 `id="renpy.seen_image"` 1 页命中、`id="renpy.mark_image_seen"` 1 页命中）——**该三函数在 `:doc: translation` 源码里声明，却没渲染成 API 参考页锚点**，属**官方文档渲染缺口**。✅（缺口本身有读数）
- changelog 通道：**命中**，8.4.0 段以 `<code>` 纯文本记录三名为"new"，且 **xref 未解析成链接**（对照同段其它条目带 `href`）⇒ 与"参考页缺锚"互证。✅ `[DOC:changelog.html]`
- 大小写不敏感复核：仓库长期资产对这三名 **0 命中**（见 §七）。
- 阳性对照（证明文档通道有灵敏度）：同口径 grep `id="renpy.slot_json"` / `id="renpy.save"` 在 `save_load_rollback.html` **命中** ⇒ 通道正常，`seen_translation` 的 0 是**真缺锚、不是通道坏**。✅

---

## 六、静默坑（persistent/save 侧，与 define 卡互补、不重复）
define 卡讲"store 变量名进不进 roots"；本节讲 **persistent 字段与存档接口**上"看着生效其实没进/没读回"的坑。

- **S1 persistent 读未设字段恒为 None**：`if persistent.seen_flag:` 永不抛、永远 False，看似"没解锁"其实是从没设过。判存在用 `persistent._hasattr(...)`，给默认用 `default persistent.x = ...`。✅ `[SDK:renpy/persistent.py:68-72,74]`、`[DOC:persistent.html]`
- **S2 persistent 值不支持 `==` → 改动检测失效、静默不落盘**：`find_changes()` 用 `not (new == old)` 判脏；自写类没正确 `__eq__` 时——开发模式 `safe_deepcopy` 抛"To be persisted, %r must support equality comparison."，**非开发模式则退回原对象、该字段永远"看起来没变"→ 永不进 `_changed`→ 永不保存**。✅ `[SDK:renpy/persistent.py:170-172,210]`（发布态静默 ⚠️，机制一手、后果未实测）
- **S3 `config.persistent_callback` 写在 `init python` → 首迁静默不跑**：persistent 在 `init python` 之前 load，回调也随之调；设晚了这次加载的迁移没执行。必须 `define` 或 `python early`。✅ `[DOC:config.html]`、`[SDK:renpy/persistent.py:145-146,254]`
- **S4 `save_json_callbacks` 回调返回新 dict 被丢弃**：挂点是 `for i in callbacks: i(json)`，**只认就地改、忽略返回值**；写 `return d` 的回调＝自定义字段永远进不了槽位 JSON。✅ `[SDK:renpy/loadsave.py:299-300]`（对照正确写法：官方示例也是就地 `d["k"]=…`，无 return）
- **S5 `__` 双下划线 persistent 字段被文件名 mangle**：改名文件即断跨版本访问；且 `_clear()` 不清 `_`/`__` 前缀字段。✅ `[DOC:persistent.html]`、`[SDK:renpy/persistent.py:87-90]`
- **S6 persistent 只随"非自动存档"即时 update**：`renpy.save()` 头部才 `persistent.update()`；纯自动存档路径 `mutate_flag=True` 跳过——只靠 autosave 时 persistent 落盘会滞后。✅ `[SDK:renpy/loadsave.py:250-251]`（滞后表现 ⚠️ 未实测）
- **S7 换机/外发档被 savetoken 判未知签名弹警告**：本机自生成密钥，异机验不过；作者外发须 `config.save_token_keys` 预信任公钥（§3.3）。✅ `[SDK:renpy/savetoken.py:141-186]`（弹框后果 ⚠️ 未实测）
- **S8 `renpy.save()` 前不调 `take_screenshot()`**：截图可能取到旧画面。✅ `[DOC:save_load_rollback.html]`
- **S9 `get_save_data()` ≠ 读档**：它只返回变量快照、不改游戏态；拿它当"预览后决定载入"没问题，但它**不触发 persistent 合并**。✅ `[SDK:renpy/loadsave.py:737-752]`

---

## 七、负证据四通道读数（仓库长期资产命中情况）
对 `techniques/`、`docs/`、`skills/`、`scripts/`、`tools/`（大小写不敏感）扫描本域名字（本卡落地前读数）：

| 名字 | 仓库长期资产 | 引擎侧（真身，一手） | 结论 |
|---|---|---|---|
| `register_persistent` | **0 命中** | `persistent.py:317` + `persistent.html` | 真 API，本卡补口 |
| `save_token` / `savetoken` | **0 命中**（仅领地表/契约内出现） | `savetoken.py` 全文 | 真子系统，本卡首覆 |
| `seen_translation` / `mark_translation_seen` | **0 命中（本卡落地前）** | `persistentexports.py:156,177` + changelog 8.4.0 | 真 API，但官方参考页缺锚 |
| `persistent_callback` | **0 命中**（deep-map/WORKFLOWS 均未记） | `config.py:1577` + `persistent.py:145` | 真 config，本卡补迁移正解 |
| `suspend_rollback` | 有（minigame-capability-facts、deep-map） | `rollbackexports.py:144` | 已散写，本卡收敛（§四） |
| `save_json_callbacks` | **有**：deep-map（一行）、fabricated-names 阳性对照、research | `config.py:549` | 名已知，但**挂点/覆盖次序无人写**（本卡 §2.4） |
| 阳性对照 `list_saved_games` | **有**：既有专卡 | `loadsave.py:504` | 扫描通道有灵敏度 |

⇒ **"零命中"须精确读**：不是"这名字仓库从没出现过"（`save_json_callbacks`/`suspend_rollback` 有出现），而是**"接口层机制（签名/挂点/迁移/并集/看过判据）在仓库无专卡承载"**——这正是本队要收敛的中间层空白。
