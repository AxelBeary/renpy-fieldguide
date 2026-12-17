# persistent 迁移正解：config.persistent_callback 读 _version 首迁，load 早于 init python，只能 define 或 python early

## 适用场景

- 游戏出新版后，玩家**老的 persistent 数据**（成就集合、图鉴解锁、设置字段）需要改结构：字段改名、拆分子字段、把散标志并成 dict、补一个以前没有的字段初值。
- 要判断"这份 persistent 数据源自哪个版本、上次迁到哪了"。
- 跨设备（U 盘/云）两份 persistent 需要**并集合并**（如"看过的结局"合集），而不是"取较新那份把旧的盖掉"。
- 不适用：store 变量进不进存档（那是 `techniques/save--define-与对象字段修改都不进存档只有-default-与顶层赋值进.md`）；存档槽本身的读写（归 `docs/facts/persistence-api-facts.md` §二）。

## 做法

把两件事分清，它们不是一个机制：

1. **结构迁移 = `config.persistent_callback`**（8.4 新增）
   - persistent 从磁盘 load 后，引擎在其 `Persistent._update()` 末尾调一次该回调（若非 None），传入 persistent 对象本体；回调**就地改**它。
   - 回调里读 `data._version` 判来源版本 → 做迁移 → 把 `data._version = config.version` 写回，避免重复迁。**`_version` 读到 `None` ＝ 这份数据早于 8.4**（新造的 persistent 一出生 `_version` 就等于 `config.version`）。
   - 🔴 载体硬约束：`config.persistent_callback` **只能用 `define` 或写在 `python early` 块**里。因为 **persistent 的加载与 `_update()`（含回调）发生在常规 `init python` 之前**，写在 `init python` 里＝这次首加载还没设上回调，迁移静默不执行。
   - 回调只能引用 `python early` 阶段通常可见的东西（别在里面调只有 init 后才有的 store 函数）。

2. **跨源合并 = `renpy.register_persistent(field, func)`**
   - 治的是"同一字段两份值怎么合"，不是结构迁移。默认合并是"取时间戳较新那份的值"（`default_merge`）。
   - 要做并集（结局集、看过集）就注册合并函数 `func(old, new, current)`，返回新值；官方样例：`init python:` 里 `renpy.register_persistent('endings', merge_endings)`，`merge_endings` 用 `current.update(old); current.update(new); return current`。
   - 引擎已给 `_seen_ever/_seen_images/_seen_audio/_chosen` 预注册并集合并；**注意 `_seen_translates`（"看过台词"）不在这四条预注册里**，它默认走"取新值"——要并集须自行注册。
   - merge 只在"检测到磁盘上有比本机更新的 persistent 副本"时触发（跨设备/云同步场景），不是每次改 persistent 都走。

3. **落盘**：写完 persistent 字段后想立刻固化，调 `renpy.save_persistent()`（等价 `persistent.update(True)`）；否则它随退出或下一次非自动存档落盘。

最小骨架（示意，非照抄官方）：
```renpy
# 迁移：必须 define / python early
init -1000 python early:        # 早于常规 init，确保首 load 前回调已就位
    def migrate_persistent(data):
        if data._version is None:
            # 老数据：把散标志并成 dict 等
            ...
        data._version = config.version

define config.persistent_callback = migrate_persistent

# 合并：init python 即可
init python:
    if persistent.endings is None:
        persistent.endings = set()
    def merge_endings(old, new, current):
        current.update(old); current.update(new); return current
    renpy.register_persistent('endings', merge_endings)
```

## 出处

- `[SDK:renpy/persistent.py:145-146]`（`_update()` 末尾 `cb(self)`）、`:58,100`（新建/清时 `_version=config.version`）、`:317`（`register_persistent`）、`:349-362`（`default_merge`/`dictset_merge` 与四条预注册）、`:365`（`merge` 按时间戳选新旧）、`:441-479`（`update()` 遍历磁盘副本 merge）、`:104`（`_update` 定义）。
- `[DOC:persistent.html]`（"persistent data is loaded before `init python` blocks are run"；merge 段"taking the value of the field that was updated more recently"；`register_persistent('endings', merge_endings)` 官方样例）。
- `[DOC:config.html]`（`config.persistent_callback` 原文："must be set with either the define statement, or inside a `python early` block"；"A value of None implies that the data predates this feature being added in Ren'Py 8.4"；`migrate_persistent` 骨架样例）。
- `[DOC:changelog.html]`（8.4.0 段：persistent_callback + `_version` 同批引入，用于迁移 persistent）。
- `[SDK:renpy/exports/persistentexports.py:218]`（`save_persistent()`＝`persistent.update(True)`）。
- 收敛总表见 `docs/facts/persistence-api-facts.md` §一、§六（S3 静默坑）。

## 验证状态

- ✅ 一手（源码级，8.5.3）：回调在 `_update()` 被调、`_version` 赋值时机、`register_persistent` 三参签名与四条预注册、merge 按 `_changed` 时间戳择新旧——逐处在本机源码读到。
- ✅ 一手（官方文档明文）：persistent_callback 的 define/python-early 载体约束、`_version is None` 语义、endings 并集样例——均为官方原文，非推断。
- ⚠️ 未实测：把回调误写进 `init python` 导致"首迁静默不跑"的端到端表现（机制一手，缺复测）；`_seen_translates` 走 default_merge 导致跨设备"看过台词"丢并集的实际后果（推演级）。实机验证待主代理收口串行跑。

## 反例

- **用 `register_persistent` 去做字段改名/结构迁移**：它只在合并两份持久副本时触发，且拿不到"版本"概念；迁移结构要靠 persistent_callback。混用＝平时根本不触发、迁移不执行。
- **`define config.persistent_callback` 写成 `default`**：config.* 必须 define（同 define 卡纪律）；且 default 在 init 阶段跑，晚于 persistent load，等于没设。
- **回调里 `return` 一个新对象**：引擎是就地用 `cb(self)`，返回值被弃；迁移必须**改 in place**。
- **回调里不写回 `data._version`**：下次加载又判成老数据，重复迁移（若迁移非幂等会累积破坏）。
- **迁移里引用只有 init 后才存在的 store 类/函数**：`python early` 阶段看不到，加载期报错或静默。
- **把 `_seen_translates` 当成引擎已帮你做并集**：它没进预注册四条，默认取新值；要跨设备合集须自行 `renpy.register_persistent('_seen_translates', ...)`。

## 升级条件

- 沙盒跑一遍"老 persistent（手工造 `_version=None` 的档）→ define 回调 → 新进程加载"，坐实迁移触发且幂等，把 ⚠️ 升 ✅。
- 补一格"回调误写 init python → 首 load 是否真的不跑迁移"的对照实验，定 S3 静默坑为实测级。
- 若官方把 `_seen_translates` 加入预注册并集清单，本卡"并集需自行注册"一条作废（判据：读该版 `persistent.py` 的 `register_persistent('_seen_*', dictset_merge)` 清单）。
