# 打字机只有三件套入口：`slow_cps` 走玩家偏好、`text_cps` 出厂 0 即瞬显，而回滚与快进直接把 slow 关掉

## 适用场景

台词逐字出现（打字机效果）、控制文字速度、或排查"我设了打字速度但游戏根本没打字"。

B 站教程（黑凤梨A4 BV1aQ4y1p7Wg「【Renpy教程】打字效果」）这类题材最常见的自造法是 `s[:i]` 切片逐帧喂——**引擎本来就有通道，而且自造切片会撞上中文与组合字形**。

## 做法

### ① 入口只有三处，先认清"默认是瞬显"

| 入口 | 出厂值（本仓实测／现读） | 语义 |
|---|---|---|
| `Character(..., slow=True)` | [SDK:renpy/defaultstore.py:398-399] `slow=True, slow_abortable=True` | 对白默认**允许** slow |
| 样式 `slow_cps` | [SDK:renpy/common/00style.rpy:165] `slow_cps None` | `None`＝不打字；`True`＝**跟随玩家偏好**；数值＝直接按字/秒 |
| `preferences.text_cps` | [SDK:renpy/preferences.py:112] `Preference("text_cps", 0, (int, float))`，实测现值 `BL|pref_text_cps|0` | **0 ＝无限快**（官方口径 "0 is infinite"） |

⇒ 三条拼起来才是真相：**出厂允许 slow，但玩家速度是 0 ⇒ 一个字也不打**。"打字效果不生效"的第一顺位排查项不是样式，是 `preferences.text_cps`。

`slow_cps` 写 `True` 与写数字语义完全不同，源码点是 [SDK:renpy/text/text.py:334-335]：

```
if style.slow_cps is True:
    self.cps = renpy.game.preferences.text_cps
```

随后 [SDK:renpy/text/text.py:337] `self.cps = self.cps * style.slow_cps_multiplier`（默认 1.0 [SDK:renpy/common/00style.rpy:166]）。⇒ `slow_cps True` 在偏好为 0 时**等于没设**。

行内还有标签入口 `{cps=20}`／`{cps=*2}`（文档 `text.html` 有实例）。

### ② 想让玩家能打断，必须显式开 `slow_abortable`

样式侧出厂 `slow_abortable False` [SDK:renpy/common/00style.rpy:167]；登记进全局待打断表 `slow_text = []` [SDK:renpy/text/text.py:2120] 的**只有开了这位的 Text**（[SDK:renpy/text/text.py:2444] `slow_text.append(self)`），而"点一下把所有在打字的都停下"的循环在 [SDK:renpy/text/text.py:2716]。

⇒ 默认只有 say 文本可打断（`Character` 出厂带 `slow_abortable=True`）；history、nvl 自绘、自定义文本框里的 Text **打断不了**，除非你自己开这位。

### ③ 揭示单位是"已整形 glyph"，不是字符——这是自造切片的分水岭

引擎把时间戳发给字形：`textsupport.assign_times(gt, self.cps, glyphs)` [SDK:renpy/text/text.py:454]，渲染时逐 glyph 判 `if g.time == -1: continue` 一类 [SDK:renpy/text/text.py:1841]。

⇒ 组合字形（ZWJ emoji、连字、ruby）天然是**一个 glyph 一起出**，⛔ 被切开；而 `s[:i]` 逐字切片会切坏它们，也会与中文断词打架（口径同 [techniques/i18n--emoji是唯一自动字形回退用font标签包段会关掉.md]、[techniques/i18n--中文禁则默认已生效language只选断点表layout才选挑缝法.md]、[techniques/staging--动效标签把每字母换成Displayable-父样式不继承须自带textbutton不随悬停刷新.md]）。

节奏是每帧：无 textshader 时 `self.redraw_when_slow = 0.0` [SDK:renpy/text/text.py:1128] ⇒ 下一帧即重绘。**性能口径别记错**：文本在 layout 期就烘好、尺寸不变不重排，每帧成本是"扫一遍 glyph＋若干次 blit"，属 O(n)（分母与"贵的是每帧重算不是效果本身"同一条腿，见 [techniques/perf--帧率价目表-贵的是每帧重算不是效果本身.md]）。

### ④ 回滚、快进、旁白不配音，都会把 slow 直接关掉

同一个 `display_say` 裁决点三条分支（本批逐条现读）：

- 刚回滚／滚前进后 → `all_at_once = True` [SDK:renpy/character.py:668] ⇒ **slow 不重放**（滚回去看到的是整句，这是设计）
- 快进态且已读过 → 同一路 [SDK:renpy/character.py:668]
- `not interact` 或 self-voicing → 同一路 [SDK:renpy/character.py:685]

⇒ "打字机效果在回滚后消失"⛔ 是 bug；要做"每次都要打字"的演出得避开回滚路径。另一条副作用：`all_at_once` 会把 `{p}`/`{w}` 的多段暂停压成一段。

### ⑤ 玩家侧设置与"首次才生效"的坑

UI 走 `Preference("text speed", …)`，官方在同一个文件里给了三档语义：`Preference("text speed", 0)`＝**文字即时出现**、`Preference("text speed", 142)`＝142 字/秒，而**不带值**的 `Preference("text speed")` 默认 200 cps（[SDK:renpy/common/00preferences.rpy:124-125] 与 `:269`／`:283`）。⇒ 做设置界面时，滑条的"最大档"⛔ 等于"最快"，别照别的游戏抄手感。

想让游戏**默认带打字速度**，有两个地方且语义不同：`default preferences.text_cps = 40` 与 `config.default_text_cps`（[SDK:renpy/common/00defaults.rpy:30] 出厂 `None`）——后者**只在 `persistent._set_preferences` 为假（首次运行）时才写进偏好**（[SDK:renpy/common/00defaults.rpy:83-84]）⇒ 老玩家升上来不会被你改速度，这是有意的。

## 出处

- ✅ 一手读 SDK：上列锚点行号已按 8.6.2 复核（行为读数原核于 Ren'Py 8.5.3.26051504；注意 `text` 模块已迁到 `renpy/text/text.py`，`renpy/display/text.py` 不存在）
- ✅ 本仓实测：[sandbox/renpy-lab/game/bl_probe.rpy](../sandbox/renpy-lab/game/bl_probe.rpy) 的 `bl_static` 臂——`pref_text_cps|0`；以及 `config.allow_slow_text` **写入当场抛**（`Exception: config.allow_slow_text is not a known configuration variable.`）
- `[DOC:text.html]`（`{cps=…}` 标签与实例）、`[DOC:preferences.html]`、`[DOC:style.html]`；`grep -n allow_slow_text renpy/config.py` **0 命中**
- ⚠️ 选题触发（⛔ 当证据）：B 站黑凤梨A4 BV1aQ4y1p7Wg
- 相邻不重复：整句淡入/滑入属 textshader 族（`typewriter`/`dissolve`/`slowalpha`），已覆盖在 [techniques/staging--文字着色器可抄例-十个内置textshader的glsl骨架与u双下划线命名空间.md]，本卡不复述；`{p}`/`{w}` 与点击继续提示见 [techniques/gui--点击继续8.5是CTC不叫more-出厂默认None且页断与延时停吃的是ctc_pause.md]

## 验证状态

✅ 一手（源码直读＋出厂值实测）为 ①④⑤ 的数值与分支。**运行时"逐字真的出现／打断真的生效"未实测**（本批探针未做取帧臂）：② 的登记表与 ③ 的 glyph 级揭示是读源码＋官方 docstring 得出，标 ⚠️；"0 是无限快"是 `[DOC:preferences.html]` 原文口径 ＋ 实测默认值 0 的合取。

- ❓ `slow_abortable` 在 history／NVL 自绘文本上确实打断不了——未实测。
- ❓ 每帧 glyph 扫描的实际帧耗时数——未量（要接 `renpy-perf` 的口径）。

## 反例

- ⛔ **`define config.allow_slow_text = False`**：本版**无此键**，而且它⛔ 是"静默死键"——写上去当场抛（实测）。老配方里这条会直接炸起游。禁打字只有一正解：`Character(..., slow=False)` 或 `style … slow_cps None`。同理 `config.slow_text_during`、样式 `slow_x_faster`／`slow_y_faster`／`slow_left_right`／`slow_at_page_break` 一并查无。8.6.2 四通道复核：上述名字仍全 0/0/0/0（117 页文档）。
- ⛔ **`slow_cps True` 当"设成慢速"**：它是"跟随偏好"，偏好为 0 时＝瞬显（①）。
- ⛔ **`s[:i]` 切片自造打字机**：切坏组合字形与中文断词，还要自己处理 `{p}`/`{w}` 段与 `{_start}` 已读段——引擎那侧已读部分⛔ 占打字时间。
- ⛔ **给每个字配音效**：引擎**没有逐字回调挂载点**（节奏在 `textsupport` 与 GPU uniform 里，Python 层拿不到"每出一字"事件）⇒ 只能 `redraw`／`slow_done` 两端口近似。照教程 `renpy.sound.play` 挂到每字是错形。
- ⛔ **拿"滚回去还在打字"当验收**：回滚后 `all_at_once`（④），必然瞬显。
- ⛔ **用 `config.default_text_cps` 给老玩家统一改速度**：只在首次运行生效（⑤）。

## 升级条件

- 补一条实测（0／40 两档 × `slow_abortable` 真假 × 回滚后，取帧或帧耗时读数）⇒ ②③ 升 ✅，本卡可进 `renpy-ui`/`renpy-script` 的"文本演出"节。
- 若 `textshader` 的 `typewriter` 与本通道实测有可见差异（如 GPU 路的揭示边界）⇒ 另开一卡对照，别并进本卡。
