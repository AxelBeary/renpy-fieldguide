# 看过判据：renpy.seen_translation/mark_translation_seen 是 8.4 新 API、官方参考页缺锚，`_seen_translates` 默认不并集

## 适用场景

- 想知道"**玩家到底读过哪些台词/译文**"——用来做**翻译完成度巡检**（量化"这局玩家真看过多少条译文"）或"未读跳过"这类演出判断。
- 做**回想房 / gallery / 章节回顾**时，除按 label、image 判"看过"，还想按**译文条目（tlid）**粒度解锁。
- 排查"`renpy.seen_translation(x)` 一直返回 False，但我明明标过 `mark_translation_seen(x)`"——多半是 `config.hash_seen` 让存的键与查的键不是同一形态。
- 不适用：store 变量进不进存档（归 `techniques/save--define-与对象字段修改都不进存档只有-default-与顶层赋值进.md`）；label/image 级"看过"虽同族，本卡只补 tlid 这条**新且无人写**的腿。

## 做法

"看过"在引擎里是一族 persistent 集合/字典，各有专函数；**tlid 这一条是 8.4.0 才新增的**，且名字虽真、官方 API 参考页却没给锚点（见验证状态）。

1. **三个函数（一手签名，都在 `persistentexports`）**：
   - `renpy.seen_translation(tlid) -> bool`：**同时查**原串 `tlid` 与 `renpy.astsupport.hash64(tlid)` 是否在 `persistent._seen_translates`——任一命中即 True。
   - `renpy.mark_translation_seen(tlid)`：按 `config.hash_seen`（**默认 True**）决定往集合里塞 `hash64(tlid)` 还是原串。
   - `renpy.mark_translation_unseen(tlid)`：hashed 与原串**都** `discard`（清得比写得更宽，防止形态漂移残留）。
   - 后端 `persistent._seen_translates` 是个 **`set`**（不是 dict），随 persistent 跨存档持久。
2. **`config.hash_seen` 决定键形态**：默认 True ⇒ 落盘的是 64 位哈希、不是明文 tlid。`seen_translation` 因两条都查所以自洽；但**外部工具若直接读 `persistent._seen_translates` 想要人类可读 tlid 清单，会看到一串哈希**——想要原串把 `config.hash_seen` 设 False（用 `define`），代价是存档里留下可读原文。
3. **🔴 `_seen_translates` 不在引擎预注册的并集清单里**：`persistent.py` 只给 `_seen_ever / _seen_images / _seen_audio / _chosen` 预注册了 `dictset_merge`（并集：`current.update(old); current.update(new); return current`）。**`_seen_translates` 没进这四条**，它落 `default_merge`（`return new`＝取时间戳较新那份的整个集合、**覆盖而非并集**）。⇒ 跨设备/U 盘同步两份 persistent 时，"看过台词"**可能整份被较新的盖掉、丢并集**。要合集须自行：`init python: renpy.register_persistent('_seen_translates', lambda old,new,current: current | old | new)`（集合并）。
4. **同族"看过"判据一次配齐**（粒度不同、别混用）：
   - label 级：`seen_label` / `mark_label_seen` / `mark_label_unseen` → `_seen_ever`。
   - image 级：`seen_image(name)` → `_seen_images`；audio：`seen_audio(fn)` → `_seen_audio`。
   - 当前这句：`is_seen(ever=True)`（走 `context().seen_current`，**非 persistent**，只反映本轮/ever 上下文判定）。
   - replay 闸：`is_seen_allowed()`（`_in_replay` 且 `config.no_replay_seen` 为真时 False，抑制 replay 期间记看过）。
5. **翻译完成度巡检用法**（⚠️ 机制一手、口径未实测）：`len(persistent._seen_translates)` 对某语言**全部 tlid 集合**求覆盖比＝"玩家读过的译文占比"。tlid 全集需从字符串/翻译数据抽取（本队未接、未跑），故这条列为**升级项**而非现成配方。回想房按 tlid 解锁则直接用 `seen_translation(tlid)`。

## 出处

- `[SDK:renpy/exports/persistentexports.py:156-174]`（`seen_translation`：查原串+`hash64`）、`:177-192`（`mark_translation_seen`：按 `config.hash_seen` 择 hashed/原串）、`:195-208`（`mark_translation_unseen`：两形态都 discard）、`:30,48,64`（`seen_label`/`mark_label_seen`/`mark_label_unseen`）、`:76,113`（`seen_audio`/`seen_image`）、`:211-218`（`save_persistent`）、`:221-232`（`is_seen`）、`:235-242`（`is_seen_allowed`）。
- `[SDK:renpy/persistent.py:54-55]`（`_seen_translates: set`）、`:349-350`（`default_merge`＝`return new`）、`:353-356`（`dictset_merge`＝并集）、`:359-362`（预注册四条并集清单，**不含 `_seen_translates`**）。
- `[SDK:renpy/config.py:1574]`（`hash_seen = True`）。
- `[DOC:changelog.html]`（8.4.0 段以 `<code>` 纯文本记 `seen_translation()/mark_translation_seen()/mark_translation_unseen()` 为 "new"，xref 未解析成链接）。
- 收敛总表见 `docs/facts/persistence-api-facts.md` §五、§5.4（名字四通道自证）。

## 验证状态

- ✅ 一手（源码级，8.5.3）：三函数体内 `hash64`/原串双查、`config.hash_seen` 择形态、`_seen_translates` 为 set 且**未进 `dictset_merge` 预注册四条**、同族 `seen_label/seen_image/seen_audio/is_seen/is_seen_allowed` 后端集合——逐处读到。
- ✅ 一手（源码声明）：三函数 docstring 带 `:doc: translation`，即官方**意图**把它们放进 translation 参考页。
- 🔴 **名字口径四通道自证**（因官方参考页缺锚，先自证再落笔，遵契约 §四.3）：
  1. `.py` 通道——命中（`persistentexports.py`，名实依据）。
  2. 8.6.2 的 117 页文档通道——grep `id="renpy.seen_translation"` **＝ 0 命中**（`translation.html` 亦 0；同批阳性对照 `id="renpy.seen_image"`、`id="renpy.mark_image_seen"` 各 1 页命中）⇒ 声明了 `:doc: translation` 却没渲染成 API 参考锚，属**官方文档渲染缺口**（缺口本身是可读数）。
  3. changelog 通道——命中，8.4.0 段以无 `href` 的 `<code>` 记录，与"参考页缺锚"互证。
  4. 大小写不敏感复核——仓库长期资产对三名为 **0 命中**（详见事实卡 §七）。
  - **阳性对照**（证文档通道有灵敏度、0 是真缺锚不是通道坏）：同口径 grep `id="renpy.slot_json"` / `id="renpy.save"` 在 `save_load_rollback.html` **命中**。
- ⚠️ 未实测：`_seen_translates` 走 `default_merge` 导致跨设备"看过台词"丢并集的实际后果（机制一手、端到端未跑）；`hash_seen=True` 时外部读集合见到哈希串的具体形态；翻译完成度覆盖比算法（需 tlid 全集，本队未接）。并行期禁跑引擎，待主代理收口坐实。

## 反例

- **以为 `_seen_translates` 和 `_seen_ever` 一样自动跨设备并集**：没有。后者在预注册四条里、前者不在；多副本同步时"看过台词"会被较新整份覆盖。要合集自行 `register_persistent('_seen_translates', 并集函数)`。
- **直接读 `persistent._seen_translates` 当可读 tlid 清单**：`hash_seen` 默认 True，里面是 `hash64` 值、不是原文；要原文得 `define config.hash_seen = False`（并知悉落盘留明文）。
- **`mark_translation_seen` 后又想按原串精确查集合成员**：写进去的是 hashed，`in _seen_translates` 直接查原串会 False——用 `seen_translation(tlid)`（它两形态都查）而非手写 `in`。
- **把 `is_seen()` 当 persistent 查询**：它走 `context().seen_current`，是"当前这句在本轮/ever 是否已现"的上下文判定，不是查 `_seen_translates`；两者语义不同层。
- **拿 `seen_label`/`seen_image` 冒充 `seen_translation`**：label/image 与 tlid 三种粒度互不等价，回想房按哪种解锁就用对应函数，别串。
- **以为 `:doc: translation` 有参考页链接就当文档齐全**：实测该页无这三函数锚点，别引用不存在的锚；以源码 `persistentexports.py` 为准。
- **在 replay 里乱记看过**：`config.no_replay_seen` 为真时 `is_seen_allowed()` 返回 False，应据此跳过标记，否则回想数据被 replay 污染（本条机制一手、抑制效果未实测）。

## 升级条件

- 沙盒跑两设备各持不同 `_seen_translates` 的 persistent → merge，实测"取新值 vs 并集"差异，坐实"`_seen_translates` 不在预注册四条→丢并集"，把 ⚠️ 升 ✅。
- 接上 tlid 全集抽取（从 `tl/` 翻译数据或字符串表），把"翻译完成度覆盖比"做成可复用巡检配方并实测出数。
- 若官方把这三函数补进 translation 参考页锚点（判据：该版文档出现 `id="renpy.seen_translation"`），本卡"文档渲染缺口"一条随之作废。
- 若官方把 `_seen_translates` 加入 `dictset_merge` 预注册清单（判据：读该版 `persistent.py` 的 `register_persistent('_seen_*', dictset_merge)` 四条是否变五条），"并集需自行注册"作废。
