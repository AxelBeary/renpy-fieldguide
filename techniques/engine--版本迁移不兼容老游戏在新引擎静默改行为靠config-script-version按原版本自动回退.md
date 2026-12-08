# 版本迁移不兼容：老游戏在新引擎的静默行为漂移，靠 `config.script_version` 按原版本自动回退

> 官方 `incompatible.html`（台账命中 22 处却零沉淀的一页）蒸成"老引擎写法在新引擎会静默改行为/报错"的可核对清单。服务于**编译产物静态取证**：老工程（7.3.5 产物）跑在新 SDK（8.5.2）上，行为对不上时先查这张，别当成自己分析做坏了。
> **并行期未跑引擎**（§三.1），故所有"跑起来会怎样"一律标 ⚠️/❓；机制与回退开关本身是源码级一手（✅），落在源码读到的那档。

## 适用场景

- 静态取证时，老工程（≤7.x 产物）在新引擎里跑，画面、文本插值、图像查找、音频音量与原版不一致，但**不报错**——第一反应应是"行为漂移"，不是"我分析错了"。
- 要判断"这份包到底是按哪一档语义在跑"——`config.script_version` 决定了大批 compat 开关。
- 要给老包写 shim（把某条新语义钉回旧行为），需要**精确的回退 define 名**。
- 不适用：Python 2→3 语法层的老写法回退（那是编译期自动改写，见 `techniques/engine--Py2老语法在8.x由编译期回退自动改写-排除老件要看语义病不是语法.md`——本卡只管**语义/行为层**，两卡正交，不重复其结论）；界面重生成类变化（走官方 `Incompatible GUI Changes`，仅 GUI 重生成时生效）。

## 做法

### ① 先认清总阀门：`config.script_version` 会**自动**成批翻回旧语义

`incompatible.html` 开篇原话：设置 `config.script_version` 会让其中**许多**变更被回退，代价是失去新功能。这不是"手动一个个 define"，引擎在 `00compat.rpy` 里就是这么实现的（✅ 源码级）：

- `_set_script_version(version)`（`[SDK:renpy/common/00compat.rpy:36]`）按版本阈值成批赋值，例如 `version <= (8,4,99)` → `config.images_directory="images"`、`config.maximum_embiggens=False`、`store.pygame_sdl2=renpy.pygame`；`<= (8,3,99)` → `config.old_show_expression=True`、`config.cds_label_callbacks=False`、`config.zoom_zaxis=False`……
- **引擎自动探测老包原版本**，不需要你设：`config.script_version` 默认 `None`（按当前版本），随后 `[SDK:renpy/common/00compat.rpy:354-385]` 尝试读 `script_version.txt`（注意它就是用 `renpy.open_file("script_version.txt","utf-8")` 读的，见 `techniques/engine--文件访问读侧族…` 卡）；读不到再退回从**游戏自带的** `renpy/__init__.py` 里 grep `version_tuple = (...)` 反推版本（`00compat.rpy:394-408`）。
- 关键取证推论 ⚠️：
  - **老包自带旧引擎目录**跑在新 SDK 旁 → `config.script_version` 被自动钉成旧版本 → 大批 compat 自动回退，行为接近原版。
  - 把老包的 `game/` 剥出来塞进裸新 SDK（无 `script_version.txt`、无自带 `renpy/`）跑 → `config.script_version=None` → **新语义全量生效** → 静默漂移最集中的情形。
- 副作用一条：`if config.script_version: config.developer = False`（`[SDK:renpy/common/00library.rpy:355]`），且 `config.early_developer = not script_version`（`00compat.rpy:361`）。⇒ 被识别为"老包"时开发模式被关，某些 dev 期日志/工具默认不开（与包安全执行面卡 `config.developer` 一节同源，见 `techniques/tooling--包安全执行面风险…`）。

### ② 静默改行为族（不报错、只变结果——取证最危险的一档）

| 现象（老写法在新引擎） | 回退 define | 锚点 |
|---|---|---|
| 字符串插值里 `[player[money]]` 语义从 `player['money']` 变 `player[money]`（取键方式） | `config.interpolate_exprs = False`（过渡可设 `"fallback"`） | [DOC:incompatible.html] |
| 名字以 `__` 开头的标识符**在字符串里也被 mangle**（`[1 + __foo]` 被改写） | 在 `01nomunge.rpy` 里 `config.munge_in_strings = False` | [DOC:incompatible.html] |
| 图像查找改为**按用途**不按目录：`renpy.loadable("dlc.jpg")` 不再去 `game/images/` 找 | `config.search_prefixes += ["images/"]`（或直接带目录参数） | [DOC:incompatible.html] |
| `config.images_directory` 被 `config.image_directories`（列表）取代 | 迁移成列表；`<=8.4.99` 自动回退 | [DOC:incompatible.html] |
| 7.4.5 起**默认开模型渲染器**（旧 Py2/gl 老件可能整个不跑） | `config.gl2 = False` | [DOC:incompatible.html] |
| 若干内置 store 变**常量**（`audio/build/achievement/layeredimage/updater` 等），init 期外改其变量静默失败 | `define audio._constant = False`（逐 store） | [DOC:incompatible.html] |
| `show expression "x"` 的 tag 从"表达式本身"变"自动生成唯一 tag" | `config.old_show_expression = True` | [DOC:incompatible.html] |
| `zoom` 开始同时作用于 z 轴 | `config.zoom_zaxis = False` | [DOC:incompatible.html] |
| `xmaximum/ymaximum` 现在允许撑破容器给到更大尺寸 | `config.maximum_embiggens = False` | [DOC:incompatible.html] |
| `box_reverse` 空间供给顺序/换行方向变（RTL 排版） | `config.simple_box_reverse = True`（8.3 另 `config.box_reverse_align`） | [DOC:incompatible.html] |
| 不同尺寸 dissolve 结果尺寸取"最大"而非"最小" | `config.dissolve_shrinks = True` | [DOC:incompatible.html] |
| 混合 position 类型：`renpy.get_placement()` 可能返回新 `position()` 类型 | `config.mixed_position = False` | [DOC:incompatible.html] |
| 音量格式改 dB（0.0=-40dB），旧的按 `volume**2` | `config.quadratic_volumes = True` | [DOC:incompatible.html] |
| 音频停止默认带 0.016s 淡出防爆音；淡入淡出改对数 | `config.fadeout_audio=0.0` / `config.linear_fades=True` | [DOC:incompatible.html] |

（表内 ⚠️：回退开关名与阈值是源码/文档一手；"这个老包确实出现该漂移"须按包实测，未逐包验。）

### ③ 报错/硬失败族（新引擎直接不让过）

- 空的 ATL 块（`show x:` 后无内容）现报"block required"——无 compat，须改文本。[DOC:incompatible.html]
- 显式 `translate None start_abcd:` 若不翻译内容现报错 → `config.check_translate_none = False`，或改用 `"…" id start_abcd`。[DOC:incompatible.html]
- screen 里 `python` 块后跟非常量关键字实参报错 → `config.keyword_after_python = True`（须放 `01compat.rpy`）。[DOC:incompatible.html]
- 8.0.2 起 Py3 代码曾被强制 `from __future__ import annotations`，8.2.0 回滚 → 想继续用需在文件顶写 `rpy python annotations`。[DOC:incompatible.html]（此条与 Py2-回退卡同域，只登记名，不复述其结论）

### ④ 判据速用

1. 先看包里有没有 `game/script_version.txt`、有没有自带 `renpy/`——**有**＝大概率被自动钉旧、行为近原版；**没有**且被剥到新 SDK＝新语义全生效，先按 ② 表逐条比对症状。
2. 要钉回某条，用表里的**具名** compat define（比整体设 `config.script_version` 更可控，且能留在新引擎拿新功能）。
3. 别只读顶层文件就判"跑对了"：漂移多是**不报错的视觉/音量/查找差异**。

## 出处

- [DOC:incompatible.html]（本页逐版本清单原文，本卡按"静默/报错"两类归并，取对拆包取证有意义的条目）。
- ✅ 一手（本机 8.5.3 源码级）：`config.script_version` 的自动回退机制与阈值实现 `[SDK:renpy/common/00compat.rpy:36]`（`_set_script_version`）、`[SDK:renpy/common/00compat.rpy:354-408]`（`script_version.txt` / 自带 `renpy/__init__.py` 双探测路径）、`config.early_developer = not script_version` `[SDK:renpy/common/00compat.rpy:361]`、`if config.script_version: config.developer = False` `[SDK:renpy/common/00library.rpy:355]`。
- 交叉指针：`techniques/engine--Py2老语法在8.x由编译期回退自动改写…`（语法层，与本卡语义层正交）、`techniques/tooling--包安全执行面风险…`（`config.developer` 与老包 dev 门）、`techniques/engine--文件访问读侧族…`（`script_version.txt` 就是用 `open_file` 读的）。

## 验证状态

- ✅ 一手（源码/文档）：`config.script_version` 默认 `None`、自动读 `script_version.txt` 或反推自带 `renpy/__init__.py` 版本、按阈值成批置 compat define、`script_version` 非空则关 `config.developer`——均在 `00compat.rpy` / `00library.rpy` 直接读到行。
- ⚠️ 存疑（未实机）：某一具体老包在新 SDK 下**实际**出现②表哪几条漂移、失败形态如何——本批禁跑引擎，未逐包验。表内"回退开关名"可信，"该包确实有此症状"须实测。
- ❓ 未证实：`config.script_version` 自动探测在"游戏自带 renpy 目录结构与预期不同"的畸形包里的鲁棒性。

## 反例

- **把行为漂移当成自己分析做坏了**，回头重做一遍——差异来源多半是新引擎默认语义，与分析过程无关。
- **整体设 `config.script_version` 图省事**：会连带关掉 `config.developer` 且锁死一批新功能；能用②表的**具名** compat 就只用具名。
- **只看 lint/报错**判"这版没变行为"：②族全是**不报错**的静默差异（音量、图像查找、插值取键）。
- **拿顶层有没有 `renpy/` 目录就判版本**：探测真身是 `script_version.txt` 或自带 `renpy/__init__.py` 里的 `version_tuple`；剥包时把 `renpy/` 拆掉，脚本版本探测会退回 `None`＝新语义，这是取证里最容易踩的"我以为在跑旧语义其实在跑新的"。
- 什么时候别用这张卡：纯 Python 2/3 语法老写法问题（走 Py2-回退卡）；GUI 重生成类差异（走官方 Incompatible GUI Changes）。

## 升级条件

- 沙盒各造一份 7.3.5 与 8.5.2 的最小夹具，串行（§三.1 由主代理收口时）跑②表每条，登记**确切触发条件与失败形态**，把 ⚠️ 升 ✅。
- 补一条静态检项到 `scripts/`：扫描包内是否存在 `game/script_version.txt` 或自带 `renpy/__init__.py`，据以在取证台账首行标注"该包将被钉到哪个 script_version"。
- 若某 compat define 名在本仓被反复引用，考虑并入 `docs/facts/` 做唯一事实源（届时本卡降为指针）。
