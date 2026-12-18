# 官方开发日志（patreon.renpy.org）作者一手设计意图

> L-PATREON-FORUM 2026-10-10 批产出。事实源＝仓库外工作区自家材料 `notes/d-c5/` 已抓回的 patreon.renpy.org 官方开发日志正文（每份正文头记 `STATUS=200 BYTES=…` 即本机一手存证，无需再外呼）。**摘要可、全文不搬**（版权口径同 `调研报告/35`）。
>
> 定位：只收"**能解释引擎为什么这么表现**"的一手设计意图，并逐条与本仓既有实测卡 / SDK 源码对照——能互相印证标 🔁，口径不同的如实并列不选边。功能清单式复述（官方 doc 本就有的）不进本卡。
>
> 效力标注（契约 §四.2）：`✅一手`＝作者原话本机存证可回读；`⚠️`＝作者一手但本批未实机跑（并行期禁引擎）；`🔁`＝两路独立实证（作者一手 ＋ 本仓实测/SDK）。

---

## 一、两种运行模式与"每帧 16.6ms 预算"——贵在哪，作者说清楚了

**作者一手说法** `[WEB:https://patreon.renpy.org/framerate-stability.html]` ✅一手：

- Ren'Py 有**两种运行模式**：屏幕在快速变化时按显示器帧率刷新（通常 60 Hz）；屏幕不快速变化时**降到约 4.5 Hz**，以省电、不狂转风扇。
- 帧率 glitch＝Ren'Py 没能在 60 Hz 档的 **16.6 ms** 内画完一帧。60 Hz 档每次点击/推进语句要做完：求值脚本语句 → 更新即将显示的 screen → 把文字渲染上传 GPU → **从磁盘加载图像并上传 GPU** → 画这一帧。
- 作者明确："其中最慢的任务是**加载图像**，因为其余都用 CPU/GPU/RAM，比硬盘快得多"。对策是**图像预测（prediction）＋预加载进 image cache**——预测命中时，加载发生在用户点击之前，显示近乎瞬时。

**与本仓对照**：

- 🔁 印证 `techniques/minigame--实时玩法必须主动续帧-renpy-默认有变化才重绘.md` 的"Ren'Py 默认有变化才重绘是省电优化"——两处独立说明同一降帧行为（作者＝4.5 Hz 省电档；本仓实测＝idle 时不主动 redraw 画面停住）。
- ⚖️ **口径并列，不选边**：`techniques/perf--帧率价目表-贵的是每帧重算不是效果本身.md` 的结论是"**贵的是每帧重算**（CPU/GPU 每帧计算），口诀'能烘成静态图就别每帧算'"。作者此篇的头号元凶是**未预测图像的磁盘加载**（可被 prediction 消除），与"每帧重算"是**两个不同维度**（磁盘 I/O 抖动 vs 渲染计算量）。两说都对，各自治不同的病：价目表治"静止也掉帧＝计算重"，本条治"只在换图那一帧卡＝没预测到"。**升级条件**：真机复测能区分"预测失败型 glitch"与"每帧重算型掉帧"的帧曲线后合并表述（并行期未跑 → ❓）。

---

## 二、渲染换代的核心动机：把"量尺寸"和"画"拆成两趟

**作者一手说法** `[WEB:https://patreon.renpy.org/dev-2025-03.html]`（"Under the Hood: Rendering"）✅一手：

- Ren'Py 到处在**走树（walk tree）**：脚本→AST；screen 运行→生成一棵 Displayable 树；与 images/ATL/Live2D/LayeredImages 生成的树合并成一棵大 displayable 树。
- **2004 年的老设计**：拿到这棵树后直接走一遍，每个 displayable 要么自己画、要么把信息传给会画的。问题：`hbox` 要"先问第一个子节点画自己并返回尺寸，再用该尺寸布局第二个……"**画与量尺寸在同一次 pass 里做**，作者原话"This was complicated and limiting"。
- 这正是渲染管线重构（GL2）要解决的根因：把**测量/布局**与**渲染**分道。

**与本仓对照**：

- 🔁 印证 L-SLMECH 路在 `screen-mechanics.md` 与 ledger 的实测结论"screen 重建代价主体在 `update()`（每交互整树重走 AST），非 `render()`（每帧复用）"——作者给的是"为什么 render 与 size 要分离"的上位设计动机，本仓给的是分离后的相位代价分布，两路咬合。
- 🔁 SDK 侧 `config.gl2 = True`（`[SDK:renpy/config.py:1067]` ✅一手源码）＝本机 8.6.2 默认已是新渲染器（8.5.3 复核时同值）；对照 `[WEB:https://patreon.renpy.org/dev-2020-05.html]` 里当年还要 "Opt in to GL2"，**印证这代渲染重构从可选→默认完成的终局**（换代时间线，非本机实测）。

---

## 三、GL 绘制与表达式求值的两个微观优化（解释"隐性成本"从何而来）

**作者一手说法** `[WEB:https://patreon.renpy.org/dev-2025-04.html]`（"Optimizations"）✅一手（描述）/ ⚠️（效果未本机测）：

- **纹理字典**：以前每一次带纹理的绘制（几乎全部）都要**新建一个 dict** 来搬纹理；优化后**只有涉及 4 个及以上纹理时才新建**（几乎不发生）。→ 隐性解释：多层纹理叠加、复杂 shader 合成有额外的字典分配成本。
- **简单表达式常量折叠**：`True/False/None`、数字、字符串、以及只含这些的元组/`tuple`，Ren'Py **只跑一次存结果、之后直接返回**，不再为这些" Many very simple expressions"**重启字节码解释器**。→ 隐性解释：脚本里海量重复的平凡表达式，引擎已在替你省；但也说明"表达式求值"本身是有成本的、才被专门优化。

**归置判断**：纯机制解释，无独立可抄配方、无坑（本批不实测），按 §一.2 不足以成技巧卡 → 留在本事实卡。若日后 profiling 量化出"多纹理 dict 分配"占比，再考虑升 `perf--` 卡。

---

## 四、大游戏启动慢：翻译脚本延迟加载（机制名已 SDK 证实、且已进共享台账）

**作者一手说法** `[WEB:https://patreon.renpy.org/dev-2023-12.html]`（"Faster Translation Loading"）✅一手：

- 多人反馈大游戏加载很慢。作者加了一个模式：**Ren'Py 推迟加载翻译文件，直到玩家选定语言**。

**本机 SDK 核实**（先证再写，契约 §九.2）：

- 开关真名 `config.defer_tl_scripts`，**默认 False** `[SDK:renpy/config.py:1495]` ✅一手源码；注释原文 "Should loading of tl scripts be deferred?"。**派工单点名的 `defer_translations` 在 8.6.2 四通道（py/rpy/doc/ci，含裸名）0 命中**（`[SDK:renpy/config.py]` 内无此名）——按 §九.2 记为"查无此名，真名是 `defer_tl_scripts`"，不硬编。
- 官方 doc 有专节 `translation.html#deferred-translation-loading`（本机 `<RenPySDK>\doc`）✅一手。

**与本仓对照**：

- 🔁 该机制**已进共享编号台账** `（未公开的内部台账）`（A4-1：`change_language` → `load_language`（defer_tl_scripts 按需加载）…）。本卡只做设计意图登记，不重复搬运；`调研报告` 只读，无需改。
- ⚠️ 属官方文档本就载明的 config 旋钮 → **不建技巧卡**（空壳红线 §一.2）；仅当"选定语言后仍卡/内存"这类实测坑被复现才成卡。

---

## 五、字体特性（font features）：8.4 新旋钮，落翻译/字体主线

**作者一手说法** `[WEB:https://patreon.renpy.org/dev-2025-05.html]`（"Font Features"）✅一手：

- 8.4 起支持 OpenType 字体特性：small caps、ligatures 等，"文字处理器里能勾选开关的，多半能用 font feature 实现"。官方特性标签表指向 Microsoft Typography（`liga` 关连字、`smcp` 开小型大写，前提是字体本身支持）。
- 两种启用法：① style property `font_features`（dict：feature→0/1）②（正文尾截断，另有一条启用路径未取全）。

**本机 SDK 核实**：

- `font_features` 真实存在 ✅一手源码两通道：`[SDK:renpy/common/00style.rpy:313]`（默认 `{ "liga": False, "clig": False }`）与 `[SDK:renpy/sl2/slproperties.py:85]`（注册为合法 style 属性）；渲染期在 `renpy/text/` 的文字渲染器里读取该 style 属性。（注：锚点校验器把仓库外的开放源码镜像也列入解析根，`text.py` 名会撞两处，故此处不用它作锚。）注意 SDK 默认已把 `liga/clig` 关掉——这与"连字渲染怪"类问题直接相关。

**与本仓对照**：

- 翻译/字体主线已有 `techniques/i18n--字体覆盖必须用translate-style块…`、`i18n--emoji是唯一自动字形回退…` 等卡，但均未提 `font_features`。SDK 默认关 `liga` 是**可读出的既成事实**（✅一手源码），但"关连字对某语种的实际渲染差异"本批无实测 → 归本事实卡 + 队列（见 ledger），暂不成卡（无坑/无实测＝空壳）。

---

## 六、"interaction" 到底发生了什么：execution ↔ interaction 两相切换（作者首次成文）

**作者一手说法** `[WEB:https://patreon.renpy.org/interaction.html]` ✅一手：

- Ren'Py 有一个**主线程**负责 execution 与 interaction，另有后台线程预载图像、解码音频/视频、后台存盘。
- 跑游戏＝主线程在**两相之间来回切**：**execution 相**一条条跑语句，每条自行决定是否发起 interaction，在发起前**屏幕不变**（若 execution 相太久，Ren'Py 就跳帧）；一旦发起 interaction，主线程转为**决定画什么→画→处理输入→必要时重画**，直到某输入或计时器结束本次 interaction，可返回一个值给发起它的语句，然后回到 execution 相。
- 有些语句几乎总会触发 interaction。

**与本仓对照**：

- 🔁 这是本仓多张卡反复引用的 "interaction/新交互驱动" 概念的**上位一手定义**：印证 `techniques/gui--改screen变量界面不刷新-set_screen_variable不自动restart_interaction-刷新由新交互驱动.md`（"刷新由新交互驱动"＝作者说的 interaction 相才重画）、`techniques/minigame--任务系统三层对象…`（屏动作执行体结尾调 `restart_interaction`）。作者一篇把"为什么裸赋值不刷新、为什么要 restart_interaction"讲透。
- 队列：论坛需求面里 `restart-interaction-redraw` 关键词命中最多真问题（见 ledger），本条给"官方答案"的上位解释落点。

---

## 七、回滚与 Python 清理的顺序：藏了约 20 年的 bug（#6778）——设计归属说明

**作者一手说法** `[WEB:https://patreon.renpy.org/dev-2025-12.html]` ✅一手：

- 表象：speech bubbles 首显与回滚后出现在不同位置。根因：8.5.0 以前 **rollback 在 Ren'Py 深处发生，然后 unwind 调用栈跳到回滚目标**——问题在于**所有 cleanup 代码照跑，即使与新位置无关**（say statement 内部就这么用）。作者猜测此 bug 自 2004 年就在。
- 修法：**先 unwind 栈，再 rollback**，代价数天，"一整族 bug 就此消失"。

**归属与边界**：

- rollback / 存读档机制属 **L-PERSIST 领地**（`docs/facts/persistence-api-facts.md` + `techniques/save--*`）。本卡**只登记作者一手设计意图**，不写 save/rollback 技巧卡，避免与他队双写（契约 §三.3、§一.3 落点优先）。请主代理决定是否把"先 unwind 再 rollback"的顺序事实并入 L-PERSIST 的事实卡（见 ledger「请主代理合入」）。⚠️ 8.5.3 之前版本行为，本批未跨版本实测。

---

## 八、虚拟/物理/可绘制三种尺寸：坐标系与鼠标为什么这么算

**作者一手说法** `[WEB:https://patreon.renpy.org/dev-2020-04.html]`（"OpenGL Rewrite and Drawable Resolution Text Rendering"）✅一手：

- Ren'Py 用**三种窗口尺寸**：**virtual size**（`gui.init()` 里定的、游戏"意欲"渲染的尺寸，如 1280×720，开发者打交道的基本都是它）；**physical size**（窗口在屏幕上的实际像素，如最大化 1920×1080，随窗口变而 virtual 不变）。
- virtual 坐标 = 鼠标**物理像素坐标** × (virtual 宽 / physical 宽)。之所以要两套，是因为鼠标只能落在物理像素上，而 Ren'Py 只报 virtual 相对坐标——需一个换算桥接。"drawable-resolution text rendering" 是让文字按可绘制像素密度渲染以保清晰。

**与本仓对照**：

- 🔁 印证界面/布局主线对"坐标一律 virtual、鼠标需换算"的处理；本仓 `skills/renpy-ui/references/official-layout-anatomy.md` 的坐标/variant 段与此同源。⚠️ 具体 DPI 换算路径本批未本机实测（并行期禁引擎），属官方 doc 已载概念 → 不建技巧卡，落本事实卡备查。

---

## 九、交叉印证与冲突一览（速查表）

| # | 设计意图（作者一手页） | 本仓/SDK 独立实证 | 关系 | 标注 |
|---|---|---|---|---|
| 一 | 60/4.5Hz 两模式；最慢=未预测图像磁盘加载（framerate-stability） | minigame 续帧卡（降帧省电）；perf 价目表（每帧重算贵） | 🔁 印证省电；⚖️ 与价目表"每帧重算"并列两维度 | ✅一手 / ❓（维度合并需真机） |
| 二 | size 与 draw 分两趟（dev-2025-03） | `config.gl2=True`[SDK:config.py:1067]；L-SLMECH update/render 分离 | 🔁 上位动机 vs 相位代价 | ✅一手 |
| 三 | 纹理字典≥4 才建；简单表达式常量折叠（dev-2025-04） | 无本机实测 | 记机制，效果待测 | ⚠️ |
| 四 | 翻译延迟加载（dev-2023-12） | `config.defer_tl_scripts=False`[SDK:config.py:1495]；`调研报告/32` 已用 | 🔁 且已进共享台账 | ✅一手 |
| 五 | font_features（dev-2025-05） | [SDK:renpy/common/00style.rpy:313][SDK:renpy/sl2/slproperties.py:85]；SDK 默认关 liga/clig | 真名证实；效果未测 | ✅一手/⚠️ |
| 六 | interaction=execution↔interaction 两相（interaction.html） | gui 改 screen 变量卡"刷新由新交互驱动" | 🔁 一手上位定义 | ✅一手 |
| 七 | rollback 先 unwind 再 rollback（dev-2025-12） | 属 L-PERSIST 领地，本卡不写 save 卡 | 仅登记意图 | ✅一手/⚠️跨版本 |
| 八 | virtual/physical/drawable 三尺寸（dev-2020-04） | 官方 doc + renpy-ui layout 同源 | 🔁 概念印证 | ✅一手/⚠️未实测 |

---

## 十、诚实边界（本卡未证与不建卡判据）

- **未实测**：并行期禁引擎（契约 §三.1），本卡所有"行为/性能"表述均为**作者一手文档级**，凡涉运行时效果一律 ⚠️/❓，不写"实测生效"。
- **不建技巧卡的判据（§一.2 空壳红线）**：defer_tl_scripts、font_features、config.gl2、virtual/physical size、render_to_file 等本质是**官方 doc/SDK 本就载明的旋钮与 API**，本批无新增实测坑 → 只做设计意图登记，强行成卡即空壳。其中 `render_to_file` 早已被 `techniques/tooling--离线取帧法render_to_file做演出验收.md` 承载（本批核到，印证"已升卡"）。
- **领地克制**：rollback/save（L-PERSIST）、statement（L-STATEMENT）、screen 相位（L-SLMECH）的落地卡归各队，本卡仅引用作者一手，不越界写。
- **摘要非全文**：正文头 `[CODEBLOCK]` 处被抓取截断，本卡只述作者结论，未（也不）补全其代码块。
