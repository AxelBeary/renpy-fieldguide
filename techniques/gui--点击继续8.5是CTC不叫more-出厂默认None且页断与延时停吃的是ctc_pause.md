# "点击继续"在 8.5 是 CTC 不叫 more：出厂默认 `None`（根本没提示），而 `{p}`/`{w}` 吃的是 `ctc_pause`

## 适用场景

给台词加"点击继续"光标／气泡／动画提示；或排查"我按教程设了提示符，画面什么都没多出来"。

**B 站那套「改 `gui.more_text` 换图」的配方在本版是双重失效**：变量名已不存在，而且出厂状态本来就没有提示符。

## 做法

### ① 名字与出厂值

- `gui.more_text` 在 GUI 模板 `gui.rpy`／`screens.rpy` 里 **0 命中**（8.6.2 四通道复核 0/0/0/0）；8.5.3 的 113 页与 8.6.2 的 117 页文档里 `more_text` 都只作为**示例 label 名**出现（`text.html` 那句 `{a=jump:more_text}`）⇒ 它是旧名，不是"没人写的变量"。
- 现名是 **CTC**（Click To Continue），出厂默认在 [SDK:renpy/defaultstore.py:401-404]：

  ```
  ctc=None,
  ctc_pause=None,
  ctc_timedpause=None,
  ctc_position="nestled",
  ```

⇒ **默认角色根本不显示"点击继续"**。"没提示"不是 bug，是出厂行为；教程里"游戏原本有个小箭头我们把它换掉"的前提在新版不成立。

### ② 三个槽不是同一个东西——这是最容易配错的一处

选型在 [SDK:renpy/character.py:740-747]：末段用 `ctc`（`ctc_kind="last"`），**中段带延时用 `ctc_timedpause or ctc_pause`**（`"timedpause"`，`:744`），中段无延时用 `ctc_pause`（`"pause"`，`:747`）。而文本里的标签决定哪一段是"中段"：`{p}`／`{w}` 会切出一个停顿段，`{fast}` 抑制，`{nw}` 不切段。

⇒ 常见错配：只设了 `ctc=`，然后在台词里用 `{p}`/`{w}`，期待行中出现光标——那一拍读的是 `ctc_pause`，你根本没给。**页断/多段停要单独给 `ctc_pause`（带秒数的再给 `ctc_timedpause`）。**

NVL 另有独立旋钮：`config.nvl_page_ctc = None` [SDK:renpy/common/00nvl_mode.rpy:83]，且只有 `page` 为真（`nvl clear` 翻页）时才用 [SDK:renpy/common/00nvl_mode.rpy:401] ⇒ NVL 页尾提示**不跟行内 `{p}` 挂钩**。

### ③ ⛔ 把字符串当文字传

`ctc` 走 `renpy.easy.displayable()` [SDK:renpy/easy.py:100]（`displayable_or_none` 在 `:56`）：**字符串先查 image 前缀**，无点号 → `ImageReference`。⇒ `ctc="▼"` 不是"显示▼"，而是"去找一个名叫 `▼` 的图"。要文字必须 `ctc=Text("▼")`。

### ④ 想让提示会动，正解是给 displayable，别指望字符串

四条落地路径的分支点在 [SDK:renpy/character.py:530-548]：`"screen-variable"`／存在 `screen ctc`／`"fixed"` → `_ctc`（常驻层屏 [SDK:renpy/common/00library.rpy:470]），否则 nestled 系列包进 `CTCPauseHolder`（[SDK:renpy/character.py:210]，`CTCPauseHolder(self.ctc._duplicate(args))` `:239/:871`）。

两条由此而来的硬行为：

- **屏外式（fixed/screen）只在 `slow_done()` 里 show，并 `restart_interaction()`** ⇒ 逐字打字期间看不到屏外光标是设计，不是坏；
- 这几条 show 一律带 `_transient=True`（[SDK:renpy/character.py:544]、`549`）⇒ **任何抢占 interaction 的界面（菜单、弹窗）会把提示一起清掉**。

`CTCPauseHolder.visit()` 返回子件 ⇒ nestled 式里的 ATL 会被驱动；官方配方就是把 `ctc` 给一个带 transform 的 displayable，并提示"延迟几秒再动，给预测留时间"。另可注意 `CaretBlink` [SDK:renpy/display/behavior.py:1449] 存在但文档未载 ⇒ ⚠️ 用前先实测。

### ⑤ "点哪里都翻页"不是默认

dismiss 判定在 [SDK:renpy/display/behavior.py:777-825]：`dismiss` 需要焦点，`dismiss_unfocused` 才免聚焦。实测 `config.keymap` 现值：

```
BL|cfg_keymap_dismiss|(['K_RETURN','K_SPACE','K_KP_ENTER','K_SELECT','mouseup_1'], [], [])
```

第二项就是 `dismiss_unfocused` ——**默认空表**。⇒ "点天任意处都能翻页"只有你自己往 `dismiss_unfocused` 里加绑定后才成立。同一读数还显示 `dismiss_hard_pause` 默认空 ⇒ 转场期间"点不掉"要靠 `_dismiss_pause`（实测出厂 `True`）。

## 出处

- ✅ 本仓沙盒实测：[sandbox/renpy-lab/game/bl_probe.rpy](../sandbox/renpy-lab/game/bl_probe.rpy) 的 `bl_static` 臂给 `config.keymap` 三张表与 `_dismiss_pause`/`_skipping` 现值；`gui.more_text` 写入**不抛但没人读**（读数 `deadkey_more_text_write|None`）
- ✅ 一手读 SDK：上列行号本批逐条 `sed -n <行>p` 复核（Ren'Py 8.5.3.26051504）
- `[DOC:dialogue.html]`、`[DOC:screen_special.html]`、`[DOC:nvl_mode.html]`、`[DOC:bubble.html]`、`[DOC:gui.html]` 五页含 CTC 族（`grep -rl "ctc_position\|ctc_pause"` 实得 8 页命中，`more_text` 不在其中）
- ⚠️ 选题触发（⛔ 当证据）：B 站黑凤梨A4 BV1ru4y1Z7LY「点击继续（Click To Continue）光标的制作方法教程」
- 相邻不重复：逐字与 `{w}` 的时序走 [techniques/staging--打字机三件套入口-slow_cps走偏好而text_cps默认0是瞬显-回滚与快进直接关slow.md]；标签切段与跳过同批卡

## 验证状态

✅ 一手（源码＋模板命中数＋实测出厂值）为 ①②③⑤。**④ 与"哪个标签出哪个槽"的运行时对应未取到实测**：本批为该臂写了 `{p}`/`{w}`/`{w 0.4}`/`{fast}`/`{nw}` 六段采样（用 `renpy.display.tts.root._tts_all()` 抓屏上文本），跑批死在其中一段 say 上（traceback 落在 `character.py:1565 do_display`），心跳只到 `ctc_step_fast` ⇒ 该臂**未跑通**，②④ 的判据目前只有源码支撑。标 ❓ 待复测。

## 反例

- ⛔ **`define gui.more_text = ...`**：不报错、不生效（实测 `setattr(gui,...)` 回 `None` 且模板与文档都无此名）——最阴的一种失效，比 `config.*` 的当场抛难查得多。
- ⛔ **`ctc="▼"` 当文字**：进的是图片名分支（`easy.displayable` 先查 image），画面拿不到东西且⛔ 崩（缺图按本仓既有结论是替换成可见错误文本，不是抛）。
- ⛔ **只设 `ctc=` 就期待 `{p}` 处有提示**：那一拍读 `ctc_pause`。
- ⛔ **在 NVL 模式里靠 Character 的 `ctc` 做页尾提示**：NVL 页尾吃 `config.nvl_page_ctc`（默认 `None`），且只跟 `nvl clear` 挂钩。
- ⛔ **把屏外式提示当常驻**：`_transient=True`，被任何抢占交互的界面清走；且它在 `slow_done` 之后才出现。
- ⛔ **用 `test` 通道的耗时去验提示/转场类时序**：本批同趟里转场耗时读数恒 0（见同批转场卡），该通道的推进与 `less_updates` 会自己吃掉等待。

## 升级条件

- 六段标签 × 三槽的**运行时对应表**测出后（需先修 `bl_ctc` 臂那个崩点）⇒ 本卡 ②④ 升 ✅ 并可整节升进 `renpy-ui` 的"对话界面换皮"。
- 若 `CaretBlink` 实测可用 ⇒ 加一条"官方有闪烁光标件但文档未载"的判据。
