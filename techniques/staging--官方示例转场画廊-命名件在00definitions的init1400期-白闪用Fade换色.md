# 官方示例转场画廊——命名件实例化在 00definitions 的 init -1400，白闪是 Fade(color) 不是 MultipleFlash

<!-- 主题词：staging -->

## 适用场景

想知道 `dissolve` / `fade` / `wipeleft` / `vpunch` / `blinds` 这些**能被脚本直接写名字的转场从哪来、什么时候可用、参数到底什么语义**时；或想照官方示例亲手写的转场用法取样时。

与两张既有卡的边界（正交，勿混）：
- `staging--统一转场配方-全部跳变点钉同一dissolve.md`——管"**在哪些跳变点、用哪个命名件**"（`config.*_transition` 全局 16 钩子）。本卡管"**这些命名件本身怎么被实例化、参数含义、有哪些语义坑**"。
- `staging--ATL零时长repeat触发内建防护-有时长repeat安全.md`——管"**无限 `repeat`**（零时长）触发引擎防护"。本卡 `vpunch/hpunch` 那条是"**有界 repeat 的 `delay` 须为周期整数倍**"，另一类护栏。
- 转场**构造类的完整参数表**（CropMove 14 mode、move_transitions 工厂签名、Swing 全参）已在 `renpy-script/references/staging-syntax.md` 与 `docs/facts/deep-customization-map.md` 双写——本卡**不重述类参表**，只补官方示例侧的"命名/时机/语义/取舍"。

## 做法（一手读 indepth_transitions.rpy + 00definitions.rpy）

**事实源**：`<RenPySDK>\tutorial\game\indepth_transitions.rpy`（548 行，转场画廊各课）与 `<RenPySDK>\renpy\common\00definitions.rpy`（451 行，命名实例真身）。

1. **所有能被裸写的转场名，集中在一个 `init -1400:` 块里 `define`**：00definitions 第 [323] 行的 `init -1400:` 内一次性 `define fade/dissolve/pixellate/wiperight…/pushright…/vpunch/blinds/squares` 等（[327–368]）。
   - `-1400` **早于绝大多数 init**（含 `init python`、多数 `init 0`），所以 gui.rpy 与你的脚本在任何常规时机都能引用这些名字。你想自加一个全局命名转场、并希望"别处 init 里就能用"，就把 `define` 放进 `init -1400:`。[SDK:renpy/common/00definitions.rpy:323]
   - `move` / `ease` 全家（`moveinleft…moveoutbottom`）不是逐个 `define`，而是工厂 `define.move_transitions("move", 0.5)` 一次生成（[315,320-321]）——自定一批同族位移转场用这个工厂，别手写十几个。[SDK:renpy/common/00definitions.rpy:315]

2. **白闪/闪光灯 ＝ `Fade` 换色，不是什么"MultipleFlash"**：官方示例 `flashbulb = Fade(0.2, 0.0, 0.8, color='#fff')`（[SDK:tutorial/game/indepth_transitions.rpy:8]）——三段是 `(out, hold, in)`，`hold=0.0`＋白 `color` 即"闪白"。⚠️ **`MultipleFlash` 在引擎与示例全树（.py/.rpy/doc，大小写不敏感）零命中，判为不存在；8.6.2 四通道复核 `MultipleFlash`/`MultipleJump` 仍 0/0/0/0（阳性对照 `CropMove` 21/15/26、`start_predict` 8/1/14）**（见"反例"）。`MultipleJump` 之类仍不存在；要多段组合的官方口径是 `Fade(color=)`、叠多次 `with`，或用真实存在的 `MultipleTransition([...])`（[SDK:renpy/display/transition.py:102]，store 别名 [SDK:renpy/defaultstore.py:217]，[DOC:transitions.html]）。

3. **`Pixellate(time, steps)` 两参**：`pixellate = Pixellate(1.0, 5)`（[SDK:renpy/common/00definitions.rpy:329]）——第一参时长、第二参像素块粒度（越大越马赛克）。示例另给 `Dissolve(1.0)` 慢溶解（[SDK:tutorial/game/indepth_transitions.rpy:5]）。

4. **ImageDissolve 用一张控制图决定溶解次序，`reverse=True` 让 in/out 共用同一图**：
   - `circleirisout = ImageDissolve("imagedissolve circleiris.png", 1.0, 8)`；`circleirisin = 同图 + reverse=True`（[SDK:tutorial/game/indepth_transitions.rpy:13-16]）。官方点破：**白先 dissolve 进，`reverse` 则黑先进**，故 in/out 可用**同一张图**（[255-260]）。
   - 第三参是**灰度延迟步数**：`teleport = ImageDissolve("...teleport.png", 1.0, 0)` 里 `0`＝不设延迟梯度、整幅同时（[25]）；`dream` 用 `64`、`blinds/squares` 用 `8`/`256`（[SDK:renpy/common/00definitions.rpy:367-368]）。
   - **关键语义坑：dissolve 只作用于"这一帧发生变化"的区域**（[SDK:tutorial/game/indepth_transitions.rpy:272-277]）——所以 `teleport` 能只把效果打在刚 `show` 的单个角色上，背景纹丝不动。想全屏生效必须整层 `scene`/换背景，别指望局部 `show` 触发全屏 ImageDissolve。

5. **AlphaDissolve 的控制件通常是一段 ATL transform，且可带 `delay=`**：官方 `alpha_example = AlphaDissolve("alpha_control", delay=3.5)`，控制图 `alpha_control` 是一整个带 `parallel`/`zoom`/`xpos` 运动的 ATL 图像（聚光灯扫过）（[SDK:tutorial/game/indepth_transitions.rpy:31-51]）。语义：旧画面填控制件的**透明区**、新画面填**不透明区**（[525]）——用一段动画当"遮罩剧本"拼复杂转场。

6. **有界 repeat 抖动件的 `delay` 须为周期整数倍**：`vpunch = Move((0,10),(0,-10),.10, bounce=True, repeat=True, delay=.275)`，00definitions 注释原文"**The delay needs to be an integer multiple of the period**"（[SDK:renpy/common/00definitions.rpy:362-364]）——周期 `.10`×若干，`delay=.275` 收在这段里。这是"抖动类转场"的通用约束，与 ATL 无限 repeat 防护不是一回事。

## 出处

- 命名实例块：[SDK:renpy/common/00definitions.rpy:323]（`init -1400:`）；fade[327] dissolve[328] pixellate[329] CropMove 系[332-348] PushMove 系[351-354] zoom 系[356-359] vpunch/hpunch[362-364] blinds/squares[367-368] move_transitions 工厂[315,320]。
- 示例用法：flashbulb[SDK:tutorial/game/indepth_transitions.rpy:8]、circleiris in/out[13-16]、teleport delay-0[25]、AlphaDissolve+ATL control[31-51]、"reverse 共用图"[255-260]、"dissolve 只作用变化区"[272-277]。

## 验证状态

⚠️/❓ 全部为**静态读官方源码与示例原文**所得，并行期禁跑引擎，**未做运行时对拍**（转场观感、`delay` 整数倍的实际收束、ImageDissolve 局部生效边界都需真机确认）。类构造与 `init -1400` 时机为源码直读 ✅；`MultipleFlash` 不存在为四通道零命中 ✅（8.6.2 复核仍 0/0/0/0；阳性对照：同通道 `CropMove`/`start_predict` 大量命中）。

## 反例

- ❌ 写 `with MultipleFlash(...)`：引擎无此类名（全树零命中），照抄即 `NameError`。闪白请用 `Fade(0.2, 0.0, 0.8, color='#fff')`。
- ❌ 给单个 `show eileen` 配全屏 `ImageDissolve` 却期待背景也溶解——dissolve 只作用变化区，背景没变就不受影响。要连背景一起溶解得 `scene ...`。
- ❌ 用 `zoomin`/`zoomout`/`zoominout` 当现代方案：00definitions 注释自陈"**Legacy - nowadays, these are probably best done with ATL**"（[SDK:renpy/common/00definitions.rpy:356]）——它们内部走 `OldMoveTransition`，官方推荐改用 ATL 缩放。
- ❌ 把本卡当"转场类参数手册"用——那在 `staging-syntax.md`/`deep-customization-map.md`；也 ❌ 与 `staging--统一转场配方`（config 钩子选件）混淆。

## 升级条件

- 若真机验证"有界 repeat 的 `delay` 非周期整数倍会怎样""ImageDissolve 局部生效的确切触发条件"，把 ❓ 升 ✅ 并补数值。
- 若官方示例改版或 `00definitions.rpy` 把命名件迁移出 `init -1400`，本卡第 1 条时机结论需复核。
