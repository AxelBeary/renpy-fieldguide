# 实时玩法必须主动续帧，Ren'Py 默认有变化才重绘

## 适用场景

**判据（2026-09-11 由 D 路沙盒实测收窄）：谁自己画，谁负责续帧。**

- **需要自己续帧**：你自己写 Creator-Defined Displayable（UDD/CDM）在 `render()` 里画——STG/弹幕、音游、贪吃蛇、canvas 涂鸦、自绘倒计时条等逐帧实时玩法；不主动 `renpy.redraw(self, 延迟)` 画面就停住。
- **不需要自己续帧**：用引擎自带的 `Particles` / `SpriteManager` / `SnowBlossom`——重绘节奏由它们自己的 `update` 返回值决定（`renpy/display/particle.py` 无固定帧率常量）；ATL 动画、转场同理，引擎自驱。

**不适用于**：普通视觉小说演出（引擎自驱）。旧口径「实时玩法必须主动续帧」过宽——用引擎粒子时也去 `redraw` 是白烧帧率。参见 `techniques/perf--帧率价目表-贵的是每帧重算不是效果本身.md`。

## 做法

Ren'Py 的默认渲染策略是**"有变化才重绘"**——这是省电优化，对 VN 完全正确，对实时玩法是致命的：你不主动请求下一帧，画面就停住。

四种续帧手段，按场景选：

| 手段 | 用在哪 | 说明 |
|---|---|---|
| `renpy.redraw(self, 0)` | CDM 的 `render()` 内 | 请求下一帧。参数是延迟秒数，0 = 尽快 |
| `SpriteManager(update=fn)` 的返回值 | 路径 B | `update` 每帧回调，**返回"距下次调用的秒数"**（官方 400 粒子示例返回 `0.01`） |
| ATL `function` 语句里那个函数的返回值 | 曲线/物理等"Python 每帧直写 transform 属性"的运动 | **同一条语义**：返回值被引擎当作"距下次更新的等待秒数"往上传，返回 `0` = 该函数保持存活并逐帧被调，返回 `None` = 本条 function 语句结束、ATL 链继续往下走（`[SDK:renpy/atl.py]`，2026-09-22 由 lemmasoft tid 53397 一路核到）。⚠️ **一条同源但更阴的**：不阻塞时引擎第一次调它是**把 `st` 传成 `0`**（源码是 `st if block else 0`），只有当它返回非 `None` 才转成阻塞态、并**用真实 `st` 再调一次**——⇒ "依赖 `st` 的回调在不阻塞那一趟里永远看到 0"，这不是猜测而是该函数执行体的三段控制流（`[SDK:renpy/atl.py]`）✅ 源码级 |
| `renpy.maximum_framerate(t)` | 进入实时段前 | 强制最高帧率 t 秒，传 `None` 取消 |

> 注：**8.0.0 / 7.5.0 起**该旋钮默认 False（`[SDK:renpy/config.py:886]`；官方把它列为不兼容变更，见 `[DOC:incompatible.html]` 的 8.0.0 / 7.5.0 节，原文只有一句"ATL 里的 function 语句只在会被执行多次时才阻塞追赶"，并给出改回旧行为的 `define config.atl_function_always_blocks = True`）。**"靠返回值自己续帧"这半条现已源码定案**（上表第三行那三段控制流就是它的实现）；**仍未实测的只剩一件**：这套阻塞/重调与 `at` 时基、与转场中动画的相互作用（未跑引擎，⚠️）。

配套三条：
- **时钟只能用 `st`（显示时基）/ `at`（动画时基）**，单位秒，是唯一可靠时钟。不要用 `time.time()` 或自己数帧
- **`renpy.timeout(sec)`** 可制造定时事件
- 进实时段前调 **`renpy.free_memory()`**（官方文档原文注明对 minigame 有用）
- `renpy.get_refresh_rate()` 读刷新率，用于对齐帧率上限

性能侧配套（同一批坑）：
- 不要每帧新建大对象
- **不要修改 `renpy.render()` 返回的 Render**（会被缓存）
- 大量同图 sprite 走 `SpriteManager`（官方："displays them at the fastest speed possible"）
- `visit()` 返回子 displayable 列表以获得预测加载；或 `renpy.start_predict_screen()`
- `config.image_cache_size` 调大
- 逐像素运算用 shader（GPU）而非 Python 循环

## 出处

- `[DOC:other.html]`：`renpy.maximum_framerate(t)` 原文 "Forces Ren'Py to draw the screen at the maximum framerate for t seconds"；`renpy.free_memory()` 原文 "Useful before running a renpygame-based minigame"
- `[DOC:cdd.html]`：`render(width, height, st, at)` 契约、`renpy.redraw(self, 0)` 游戏循环、`st`/`at` 时基
- `[DOC:sprites.html]`：`SpriteManager(update=fn, event=fn, predict=fn)`，update 返回秒数，400 粒子示例返回 `0.01`
- `[DOC:screen_optimization.html]`：预测加载与缓存
- `docs/facts/minigame-capability-facts.md` F-40.4、P-03、§7.3（该事实卡 §13 交叉验证记录 Claim-09 / Claim-15 均已 CONFIRMED）
- `[COMMUNITY]` 论坛 t=49840：数百 sprite 弹幕级场景可 60fps
- lemmasoft Cookbook tid 26103「Projection Starfield」+ 附件 `ProjectionStarfield.rpy`（帖面自报 Ren'Py 7.0.0；同名两份，一份实现 `visit()`、另一份把预建的 Transform 表存 `self` 上但没有 `visit()`）——反例段那条"每帧固定增量＝速度正比刷新率"的活体样本出处。本批在本机这两份附件副本上读到：`render()` 循环体内做 Z 深度的固定减量、函数末尾紧接 `renpy.redraw(self, 0)`，两份都是这个形状；`st` 只在把子对象渲染那一句里被原样转发出去，**没有任何一处拿 `st` 当自走时钟**；授权按台账档为"帖面零声明 → 版权保留、只拆方法"。

## 验证状态

✅ 官方文档原文核实（事实卡 §13 记录 Claim-09、Claim-15 由主代理逐条 grep `<RenPySDK>\doc` 8.5.3 原文确认）。

⚠️ 本仓建库批**未在沙盒里实测帧率数字**。60fps 那条是 `[COMMUNITY]` 级（论坛帖存在但未逐帖全文核）。B 队任务书 B1-1 已含"路径 C 完整游戏循环"的沙盒实测，届时可补上本地帧率数据。

⚠️ 反例段"每帧固定增量 ⇒ 速度正比刷新率"一条（2026-09-23 并入 tid 26103 调研）：**样本本身是附件一手**（减量与续帧在同一函数体内相邻，可复算），"2.4 倍"是 144/60 的算术推论，**本批未跑引擎、未在两台不同刷新率的机器上对照**。要升 ✅ 一手，需在沙盒同一工程跑同一段动画两次：一次用 `renpy.maximum_framerate()` 钉住、一次不钉，**在 `render()` 里自带一个帧计数器 + 累计 `st` 增量**去比"位移 / 秒"（不引入任何新 API，计数器就是被测对象本身）。⚠️ **这里曾写过一个不存在的旋钮 `config.frames_per_second`**（2026-09-23 剔除，本机 `renpy/config.py` 查无此名；8.6.2 四通道复核仍 0/0/0/0）——相近的真名是 `config.framerate`（定义是裸名 `framerate = 100` [SDK:renpy/config.py:259]，官方注释原文是 "The framerate limit, in frames per second"），但**本批复算只有 [SDK:renpy/display/swdraw.py:794] 一处读它**——它不是"显示器刷新率"的读数，也不是能钉住刷新率的开关，拿它做 60/144 Hz 对照实验本身就是错的 ⇒ **别再引入第二个旋钮**，本卡已有的 `renpy.maximum_framerate()` 就够。

## 反例

- **不要**给普通 VN 演出加 `maximum_framerate`。它会拉满 GPU/CPU 占用、笔记本发热掉电，而 VN 演出根本不需要
- **不要**用 `renpy.pause()` 循环模拟游戏循环。`pause` 是交互级阻塞，会破坏回滚与跳过
- **不要**在 `render()` 外调 `renpy.redraw(self, 0)` 做"每帧心跳"——正确的循环点是 `render()` 内
- **不要**用 `time.time()` 计时。回滚/读档后它与 `st` 会脱节，玩法状态与画面不一致
- **别忘了 `renpy.redraw` 的第二个参数是延迟秒数**，写成 `renpy.redraw(self)` 少传参数会报错
- **CDM 里不要在 `self` 上存 Render**（不可 pickle，存档会炸）。这是续帧写法最常连带踩的坑
- **"每帧固定增量 + 主动续帧"＝动画速度正比显示器刷新率**（2026-09-23 并入本批 lemmasoft tid 26103 一路的活体样本）。那份 3D 投影星场 CDD 在 `render()` 的循环里对每颗星做**每帧一次的固定减量**（主副本第 58 行把 Z 深度减去一个写死的常数 `-= 0.19`；同名 alt 副本改成了构造参数——第 24 行形参 `speed=0.19`、第 30 行存进 `self.speed`、第 59 与 84 行用 `-= self.speed`，**默认值仍是同一个 0.19**，所以两份都还是"按帧推进"，只是可不可调的差别）再 `renpy.redraw(self, 0)` 续帧 ⇒ 推进量按**帧**计而不是按**秒**计：60 Hz 与 144 Hz 上同一份代码的动画速度差 = 144/60 = **2.4 倍**（纯算术，本批未做双刷新率实测）。病因不是帧率高低而是**时基选错**：`render(width, height, st, at)` 本来就把秒级时基送到参数里，正解是"位移 = 速度 × `st` 的增量"（见本卡做法配套第一条：时钟只能用 `st`/`at`）。**别把 `renpy.get_refresh_rate()` 拿来当修好**——那只能量出刷新率、把常量凑准，换台机器照样错；数帧与固定减量在掉帧时也会失真。

## 升级条件

本条 + 回滚税（`block_rollback` / `renpy.random` / `checkpoint`）+ 可 pickle 约束 + 平台差异（Web 无线程、GLSL ES 1.00 上限）已构成完整知识网，且 `docs/facts/minigame-capability-facts.md` 已是成体系的事实卡。

**B 队 B1-1 的三路径沙盒样例跑通后，应把事实卡 + 样例 + 本条合并成 `renpy-minigame` 技能**（或并入 `renpy-ui`，取决于样例的界面耦合度）。届时才具备"多步流程 + 坑 + 判断"三件套：选型决策树（流程）、回滚税与 pickle 约束（坑）、值不值得做四条筛（判断）。

现在先不建——按 CONVENTIONS 第一节，事实卡已经承担了知识载体的角色，再建一个只有指针的技能是空壳。
