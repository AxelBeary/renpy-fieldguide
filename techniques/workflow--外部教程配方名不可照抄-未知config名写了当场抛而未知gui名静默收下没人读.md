# 外部教程的配方名不可照抄：未知 `config.*` 写了当场抛，未知 `gui.*` 静默收下且没人读

## 适用场景

把外部材料（B 站/论坛教程、老工程、别的引擎版本写的文档）里的配方搬进 8.5.3 工程之前；以及"我照教程写了这行，不报错也不起作用"这类静默失效的归因。

**本仓本批就是被这个驱动的**：两位 B 站 Ren'Py UP 主（黑凤梨A4 120 部、アキナ・ランドール 85 部）的教程配方里，一批 API 名在 8.5.3 已经改名或消失。

## 做法

把"名字失效"分成**三种脸**，它们要分别测、后果完全不同：

### 脸一：响亮失败——未知 `config` 键，写与读都当场抛

`renpy.config` 的 `__setattr__`/`__getattr__` 带白名单校验。本仓沙盒实测（运行期 `setattr`）：

```
BL|deadkey_allow_slow_text_write|'EXC=Exception:config.allow_slow_text is not a known configuration variable.'
BL|deadkey_skip_after_write|'EXC=Exception:config.skip_after is not a known configuration variable.'
BL|deadkey_enter_skipping_transition_write|'EXC=Exception:config.enter_skipping_transition is not a known configuration variable.'
BL|deadkey_save_suffix_write|'EXC=Exception:config.save_suffix is not a known configuration variable.'
```

四条老配方键（`allow_slow_text`／`skip_after`／`enter_skipping_transition`／`save_suffix`）**全部炸**（8.6.2 四通道复核：四个名字仍 0/0/0/0），读也一样炸（`cfg_skip_after_read`、`cfg_enter_skipping_transition` 两条读数同上形制）。

⇒ 结论口径：**这些不是"静默死键"**。老配方里 `config.skip_after = 5` 这类行在新版是**起游就挂**的硬失败，不是"写了没用"。老工程升版报 `is not a known configuration variable` 就是这一族。

### 脸二：静默收下——未知 `gui` 键写了不抛，且真没人读

同一条探针里 `setattr(gui, "more_text", "x")` 读数回 `None`（**不抛**）——`gui` 是普通模块，没有 config 那层校验。而 `more_text` 这个"老 CTC 提示符变量"在本版：

- GUI 模板 `<RenPySDK>\gui\game\gui.rpy`、`screens.rpy` 里 **0 命中**
- 8.5.3 的 113 页与 8.6.2 的 117 页文档里 `more_text` 都只作为**示例 label 名**出现（`text.html` 里那句 `{a=jump:more_text}`），不是变量
- 出厂默认值在 [SDK:renpy/defaultstore.py:401-404]：`ctc=None, ctc_pause=None, ctc_timedpause=None, ctc_position="nestled"`

⇒ `define gui.more_text = "▼"` 会**安静地写进一个没人读的变量**，画面毫无变化、零报错。这类是三脸里最难查的，必须靠"名实双向核对"而不是靠跑起来看。

### 脸三：名字还在，语义变了

同一批实测到的例子：`FileSave` 与 `FileLoad` 都有 `newest=` 形参、`renpy.transition()` 有 `force=`／`always=`——**存在 ≠ 生效**（细节见对应卡）。⇒ 判"某参数还能不能用"要看源码里的使用点，⛔ 看它出现在签名里。

### 三步核对流程（本批用的就是这套）

1. **沙盒现读**：`hasattr(renpy, name)` / `hasattr(store, name)`，一趟出全表（本批一次点验 16 个 exports 名＋21 个 Action 名）；顺带 `inspect.signature()` 把真实形参抄下来，别照教程写。
2. **SDK 四通道**：`.py` / `common`+`gui`+`launcher` 的 `.rpy`·`.rpym` / 8.5.3 的 113 页与 8.6.2 的 117 页文档 / 大小写与拼写变体复扫，**同批带一枚已知存在的名字作阳性对照**（本批用 `FileAction`、`character_callback`、`get_screen`）。
3. **文档页名核对**：名字在不在文档里、文档说它作用在哪一层。文档缺页 ⛔ 等于"不存在"（8.6.2 复核：`modal_blocks_timer` 仍只源码有，py2/rpy3/doc0；`config.auto_choice_delay` 已进 `doc/config.html`，py2/doc3）。

实测到的两族名清单（8.5.3，`hasattr` 现读）：

| 不存在（教程/直觉里有） | 存在（正解） |
|---|---|
| `renpy.get_saved`、`renpy.get_save_time`、`renpy.get_image`、`renpy.save_signature` | `renpy.newest_slot`、`slot_mtime`、`slot_json`、`rename_save`、`unlink_save`、`list_slots`、`last_say`、`get_showing_tags` |
| `SaveSlotName`、`SlotName`、`FileLatest`、`FileRollback`、`PageNameUp` | `FileSlotName`、`FileNewest`、`FileSaveName`、`FileTime`、`FileJson`、`FileUsedSlots` |
| `RestartInteraction`（Action）、`ToggleTextCps` | `renpy.restart_interaction()`（函数）、`preferences.text_cps` |

8.6.2 四通道复核：上表两列名字的词边界仍全 0（`SlotName` 仅 `FileSlotName` 子串；`renpy.get_image` 的子串命中均为 `get_image_bounds`/`get_image_load_log`）；`gui.more_text` 0/0/0/0，裸 `more_text` doc2 是示例 label。

## 出处

- ✅ 本仓沙盒实测：[sandbox/renpy-lab/game/bl_probe.rpy](../sandbox/renpy-lab/game/bl_probe.rpy) 的 `bl_static` 臂（死键实试＋名册点验），用例入口 [sandbox/renpy-lab/game/bl_testcases.rpy](../sandbox/renpy-lab/game/bl_testcases.rpy)；Ren'Py 8.5.3.26051504
- ✅ 一手读 SDK／模板：[SDK:renpy/defaultstore.py:401-404]、`<RenPySDK>\gui\game\gui.rpy` 与 `screens.rpy` 命中数、`[DOC:text.html]`
- ⚠️ 选题触发（⛔ 当证据）：B 站黑凤梨A4（mid 628485868）与 アキナ・ランドール（mid 16035195）的 Ren'Py 教程带。**视频正文未取**（B 站 `x/web-interface/view` 抽样 8 条 `description` 全回空、字幕接口要 wbi＋登录、评论区被风控；原帖 lemmasoft `t=49092` 停在 Cloudflare 交互质询，本仓纪律不代过）⇒ 本卡所有结论独立于视频内容得出
- 同族既有卡：[techniques/qa--臆造API名黑名单-写config或renpy前先在SDK-grep.md]（那条管"我们自己臆造"，本卡管"外部材料带来的旧名"，判据互补不重复）

## 验证状态

✅ 一手（本仓 8.5.3 沙盒一趟＋SDK 直读）。未证实项：

- ❓ **lint 相**未测：`define config.<未知名> = v` 在 init 期执行，预期同样抛（因 `define` 在 init 里跑），但本批没专门跑这一趟；不要把"lint 能抓"当已证。
- ❓ 版本边界未查：这五个键是**哪个版本**移除的（本批只证"本机这份 8.5.3 没有"，⛔ 证"曾删"）。口径同 [techniques/asset--目录级过采样是8.3.0引入而按缩放自动挑档是8.4.0才加的.md] 的版本探针做法，要升格得补版本对照。
- ❓ `gui` 族校验：只测了 `more_text` 一键不抛；未测其它 `gui.*` 未知名。

## 反例

- ⛔ **拿"写了不报错"当"这键生效"**：`gui` 族恒不报错，这一条判据对脸二完全失效。
- ⛔ **拿 `.rpyc`／`.so` 内容证否**（AGENTS.md 硬规则：阳性对照已证该通道无灵敏度）。本批 `FileSlotName` 这类名字的教训正是"只在 `.py` 里 0 命中≠不存在"——它在 `.rpy` 与文档里都有。
- ⛔ **只看名字在不在，不看使用点在不在**：`renpy.transition(force=True)` 的名字存在、文档也写了，但它救不了快进（另卡记）。
- ⛔ **拿别的版本的教程名写卡**：本批 5 条 config 死键、13 个不存在的 Action/exports 名，全部来自"看起来是官方口径"的外部材料。
- ⛔ **把外部会话/第三方报告当已核实**：本批 7 只取证席交回的表里，有 2 条被本仓实测推翻（`slot_json(name, key)` 实为 `slot_json(slotname)` 单参；`renpy.newest_slot()` 默认**不过滤** `auto-`/`quick-`/`_tracesave-`，与"用 `\d` 前缀排除"的说法相反）⇒ 席位结论落地前必须现读或实测复算。

## 升级条件

- 若"名实核对"扩成带脚本的流程（一张名册 → `hasattr` 点验 → 四通道扫 → 出「存在/不存在/存在但失效」三态表）⇒ 独立成技能，或并进 `renpy-deep-scan` 作为"外部配方移植体检"一站。
- 若补齐版本轴（哪个版本移除／改名）⇒ 本卡升 🔁 并考虑拆一张"版本迁移名实对照表"。
