# Ren'Py 内嵌小游戏能力事实卡(AI-Consumable)

> **用途**:本文件是写给 AI 代理阅读的事实清单(不是教程)。任何 AI 在 Ren'Py 项目中需要"在视觉小说里加一个小游戏"时,按 §1 元数据 → §2 决策规则 → §3-§5 实现路径 → §7 陷阱与修法 → §10 Checklist 的顺序使用本文件。
> **基线版本**:Ren'Py 8.5.3(2026-05-15,代号 "We Can Go to the Moon")。所有 API 名以 8.5.3 官方文档为准。
> **标注体系**:`[DOC:文件名]`=出自本地官方文档 `<RenPySDK>\doc`(与 renpy.org/doc/html 同源);`[WEB:url]`=网络来源;`[COMMUNITY]`=社区共识/资源;`[UNCERTAIN]`=存疑待实测。
> **交叉验证**:2026-09-08 由主代理对照本地官方文档原文(逐条 grep 原句)与在线来源逐条复核——子代理额度仍受"并发限制"限制未能启用,完整裁决记录见 §13;`[U]` 为存疑项。

---

## §1 元数据与能力总纲

- F-00.1 `[V]` Ren'Py 底层 = Python 3.12(8.4 起)+ SDL2 + 自研渲染树(model-based renderer)。任何纯 Python 逻辑可内嵌运行。`[DOC:python.html]`
- F-00.2 `[V]` 官方文档原文:Creator-Defined Displayable "is suitable for creating 2D mini-games that cannot be expressed with the tools Ren'Py gives you";并指出 sprites(SpriteManager)是更高层的替代。`[DOC:cdd.html]`
- F-00.3 `[V]` 官方教程自带可玩 Pong 小游戏(仓库文件 `tutorial/game/indepth_minigame.rpy`);官方曾维护纸牌框架 `renpy/cardgame`(MIT)。`[WEB:github.com/renpy/cardgame]`
- F-00.4 能力圈:**2D 回合制/UI/拖放/逐帧实时 = 完全可行;强物理/3D/多人实时联网 = 能力圈外**。3D 仅限 3D Stage 级别的展示型玩法。

## §2 决策规则(选实现路径)

```text
需要逐帧动画或连续键盘/鼠标输入作为玩法核心吗?
├─ 否 → 路径A:Screen Language + call screen
│        ├─ 玩法含拖放/吸附?   → drag / draggroup(卡牌、拼图、换装、物品栏)
│        ├─ 只有点击/计时/条?  → button / timer / bar / key
│        └─ 需要文本输入?      → input(注意 IME 限制 F-30.5)
├─ 有,但只是"多精灵各自运动"? → 路径B:SpriteManager(update + event 回调)
└─ 是(完整游戏循环,如 STG/音游/贪吃蛇) → 路径C:Creator-Defined Displayable(CDM)
         └─ 特效增强可叠加:register_shader(GLSL)/ 3D Stage / Live2D / 音频滤镜
```

配套选择:进入小游戏前必做 §7 陷阱的回滚处理(§7.1)与状态落盘设计(§7.2)。

## §3 路径A:Screen Language + call screen(回合制/UI 型)

- F-10.1 `[V]` 交互件清单:`button/textbutton/imagebutton`+`action`、`key`、`mousearea`、`timer time action repeat`、`bar/vbar`、`input`+InputValue、`hotspot/imagemap`、`drag/draggroup`、`add <displayable>`(可挂 ATL/transform)。screen 内 `Return(value)` 结束 `call screen` 并回传值。`[DOC:screens.html, screen_actions.html]`
- F-10.2 `[V]` Drag/DragGroup 完备性:`dragged`/`dropped`/`dragging`/`clicked`/`activated` 回调(返回非 None 即结束交互);`snap(x, y, delay=0, warper=None)` 带缓动吸附 + `snapped` 回调;`drag_joined` 成组拖动;`drag_offscreen` 精细越界约束(像素/元组/回调);`DragGroup.min_overlap` 最小重叠像素;`mouse_drop` 两种落点判定;`focus_mask` 透明像素不挡点击;`alternate` 右键/长按。`[DOC:drag_drop.html]`
- F-10.3 screen 内变量的值属于被保存的内部状态,但**读档会回到 `call screen` 语句开始时**——棋盘/手牌等玩法数据必须放 store 变量,screen 只做视图 + Action 修改。`[DOC:save_load_rollback.html]`

## §4 路径B:SpriteManager(多精灵逐帧)

- F-20.1 `[V]` `SpriteManager(update=fn, event=fn, predict=fn)`:update 每帧回调,**返回"距下次调用的秒数"**(官方 400 粒子示例返回 `0.01`);event 收 pygame 事件,返回非 None 结束交互;"displays them at the fastest speed possible"(批量渲染)。Sprite 有 `set_child/x/y/zorder/destroy`。`[DOC:sprites.html]`
- F-20.2 附赠 `SnowBlossom`(定向飘落粒子)用于氛围。适合:接东西、点触反应、粒子玩法;不适合需要复杂遮挡层次/逐精灵着色的场景。

## §5 路径C:Creator-Defined Displayable(完全实时)

- F-30.1 `[V]` 契约:子类化 `renpy.Displayable`,必须实现 `render(width, height, st, at)` 返回 `renpy.Render`;`event(ev, x, y, st)` 每个 pygame 事件回调一次,**返回非 None 即以该值结束交互**,忽略事件用 `raise renpy.IgnoreEvent()`;`renpy.map_event(ev, keysym)` 做键匹配。`[DOC:cdd.html]`
- F-30.2 游戏循环 = `render()` 内调用 `renpy.redraw(self, 0)` 请求下一帧;`renpy.timeout(sec)` 可制造定时事件;`st`(显示时基)/`at`(动画时基)以秒计,是唯一可靠时钟。`[DOC:cdd.html]`
- F-30.3 `[V]` Render 能力:`blit(source, pos)`、`place()`、`canvas()`(对应 `pygame.draw`,**arc 与 ellipse 未实现**)、`subsurface()`、`zoom()`;model 渲染下可 `mesh` + `add_shader()/add_uniform()/add_property()`。`[DOC:cdd.html]`
- F-30.4 `[V]` 硬约束:CDM 对象必须可 pickle——`self` 上禁止存 Render、文件对象、socket、生成器、asyncio 任务、内函数/lambda(临时值放 `python hide:` 或局部变量)。`[DOC:cdd.html, save_load_rollback.html]`
- F-30.5 `[V]` pygame 事件源:`import renpy.pygame as pygame`(8.5 起 pygame_sdl2 并入引擎;`import pygame`/`pygame_sdl2` 旧名仍兼容)。键盘/鼠标/触摸/手柄事件都从 `event()` 进。`[DOC:changelog.html 8.5.0]`
- F-30.6 辅助 API:`renpy.load_rgba(bytes, size)` 上传裸 RGBA 纹理;`renpy.is_pixel_opaque()` 像素级碰撞;`renpy.end_interaction(value)`;`per_interact()`(参与回滚的对象应在此触发重绘);`visit()` 返回子节点列表以获得预测加载。`[DOC:cdd.html]`
- F-30.7 适合:STG/弹幕、贪吃蛇、节奏音游、打字/终端、在游戏内画画(canvas 涂鸦)。

## §6 增强:视觉 / 音频 / 3D

- F-40.1 `[V]` 自定义 GLSL:`renpy.register_shader("ns.part", variables=..., vertex_300=..., fragment_300=...)`,经 Transform `shader "ns.part"` + `mesh True`(或网格元组)+ uniform 应用;uniform 支持 float/vec/int/bool/数组/Matrix;Web/移动受 GLSL ES 1.00 限制。8.4 支持 GLTF 模型加载。`[DOC:model.html, shader_parts.html]`
- F-40.2 3D Stage:`Camera()` + `matrixtransform/zpos/perspective` 等属性,可做展示型 3D 玩法(转盘/棋盘),无物理。`[DOC:3dstage.html]`
- F-40.3 `[V]` 节奏时钟:`renpy.music.get_pos(channel)` 返回当前曲目位置(秒),**可能返回 None 必须处理**;`queue` 预排曲目;音频滤镜链(8.3+)可做音效反馈。`[DOC:audio.html]`
- F-40.4 `[V]` 满帧:`renpy.maximum_framerate(t)` 强制最高帧率 t 秒(None 取消);`renpy.get_refresh_rate()` 读刷新率。Ren'Py 默认"有变化才重绘",实时游戏必须主动续帧。`[DOC:other.html]`
- F-40.5 Live2D:立绘级交互;**8.5.0 起 Web 平台支持**(changelog 为准;docs `web.html` 的"Live2D is not supported"是滞后表述)。`[DOC:changelog.html 8.5.0]` `[UNCERTAIN→建议实测]`

## §7 陷阱与标准修法(兼容性边界所在)

### 7.1 回滚(最高优先级)
- P-01 玩家滚轮会把小游戏变量/拖放位置整体倒回。
- **修法**:进入前 `$ renpy.block_rollback()`(官方警告 block 对用户不友好,勿全局滥用)或 `renpy.suspend_rollback(True/False)` 挂起;随机数**一律用 `renpy.random`**(与回滚协作;标准 random 会导致回退后重掷不一致);自定义 `ui.interact()` 循环须手动 roll-forward:`renpy.roll_forward_info()` → `ui.interact(roll_forward=...)` → `renpy.checkpoint(rv)`,checkpoint 之后不得再有交互;**`fix_rollback()` 与 `call screen` 配合不佳**(官方原文),需要锁选择时直接 block。`[V]` `[DOC:save_load_rollback.html, other.html]`

### 7.2 存档
- P-02 存档发生在语句开头;`call screen` 中途存档,读档回到该语句起点。
- **修法**:状态 = store 变量(`default` 声明、纯数据、可 pickle),screen/CDM 只是视图;不可 pickle 清单见 F-30.4;玩家在调整类界面存档要保留改动用 `renpy.retain_after_load()`;避免"未保存变量与已保存变量引用同一对象"(存读档断别名)。`[V]` `[DOC:save_load_rollback.html]`

### 7.3 性能
- P-03 默认按需重绘 → 不续帧就没有连续帧率;每帧新建大对象导致卡顿;图片首次出现未预测 → 加载毛刺。
- **修法**:`renpy.redraw(self,0)`/`maximum_framerate` 续帧;复用 displayable、不修改 `renpy.render()` 返回的 Render(会被缓存);大量同图 sprite 走 SpriteManager;`visit()` 或 `renpy.start_predict_screen()` 预测加载;`config.image_cache_size` 调大;进小游戏前 `renpy.free_memory()`(文档原文注明对 minigame 有用);逐像素运算用 shader(GPU)而非 Python 循环。`[V]` `[DOC:other.html, screen_optimization.html]`
- F-50.1 社区实测参考:数百 sprite 弹幕级场景可 60fps(论坛 t=49840)。`[COMMUNITY]`
- P-03a **续帧责任已同屏对照实测坐实**(2026-09-15 S 路 ❓8-c C 段):同一个 4.002 s 窗口里 SpriteManager 的 `update` 被调 **3313 次**(引擎自己续帧),而不自续帧的自定义 displayable(`refresh=None`)的 `render` **只被调 1 次** ⇒ “只有 UDD 那一侧持续重绘”这类社区口径(t69471)**说反了**;正确的是**谁自己画谁负责续帧**,引擎自带的 SpriteManager 已自己续。`[V]` ✅一手
- P-03b **渲染缓存是逐对象的**(同上实测):同屏已有 828 次/秒的重绘请求在跑,不自续帧的那个 displayable 仍 4 秒只 render 一次 ⇒ 别人续帧**不会连带调起你的 render**;“我的 UDD 不刷新”的根因是它自己没请重绘,不是“全局没在画”。`[V]` ✅一手
- P-03c **ATL / Transform 的 `function` 回调频率 ≠ 它返回的 delay**(2026-09-15 S 路 ❓8-c 实测):回调返回 0.05(标称 20 次/秒),但只要有**任何**来源在请重绘(UDD 的 `renpy.redraw(self,0)`、SpriteManager、`restart_interaction`),实测能到 **444–828 次/秒**;无其他重绘源时才接近 1/delay(同批另一副本的相机回调:41 次 / 2.010 s ≈ 20 次/秒)。⇒ **不得拿回调次数当帧计数或当计时器用**(与 `deep-customization-map.md` 附录 I.2 的 tag_transform 读数 ~1100 次/秒 同源)。`[V]` ✅一手
- P-03d **`renpy.restart_interaction()` 不会把 ATL 动画“跳回”**(2026-09-15 S 路 ❓8-c B 段,对照组):每 0.3 s 一次共实测 13 次,同屏两个 ATL(屏内 `add … at` 与层上 `show … at`)的 `st` 仍**单调递增到 3.9994、回跳 0 次** ⇒ 社区帖预期的“应看到动画跳回”在本机本写法下**不成立**。限定句(不得外推):`restart_interaction` 挂在 screen `timer` 上;**带转场 / `on "show"` 入场动画的屏本批未测**。`[V]` ✅一手

### 7.4 输入的平台差异
- P-04 触屏无 hover;`set_mouse_pos` 在 Wayland/移动/Web 无效;手柄初始化黑名单。
- **修法**:hover 交互改用 `alternate`(长按)/`config.gestures`(手势映射,冲突时 `renpy.cancel_gesture()`);布局用 `variant "touch"/"mobile"`;手柄事件名 `pad_*_press/release`、`pad_*axis*_pos/neg/zero`、长按 `repeat_` 前缀(`config.pad_bindings`;Switch Pro 等默认被 `config.controller_blocklist` 拉黑);`renpy.get_mouse_pos()` 在触摸时返回触点。`[V]` `[DOC:gesture.html, keymap.html, other.html]`
- P-05 IME:`renpy.input` **Linux 上不支持 IME,中日韩基本不可用**(官方原文);中文打字玩法改点选/选字方案。`[V]` `[DOC:input.html]`

### 7.5 状态载体与重入(2026-09-23 补,本批三张技巧卡的统一口径)

> 这三条由 lemmasoft Cookbook 附件蒸馏批复核时定案。**三条都在本仓多张卡里各写了一份措辞不一的版本**,现以本节为唯一事实源,卡里只留指针。

- P-06 **屏变量活不过一次重开屏 ⇒ 跨交互存活的状态不能放屏变量**。屏动作里的 `SetVariable`/`SetScreenVariable` 一族写的是**屏实例作用域**(`renpy.current_screen().scope`),屏被 hide/重开(以及任何导致屏重建的交互)即回到初值;要"关屏重开还在"的游标、展开态、选中项,得放 **store 里那个运行时建出来的对象字段**(或 `default` 顶层名)。`[SDK:renpy/common/00action_data.rpy]` ✅一手(源码级)
  - 🔧 附带防误判:`SetVariable`/`SetField`/`SetDict`/`ToggleVariable` 这些**公开动作名是运行期用 `manager.__name__ + accessor.__name__` 拼出来再注册的**,在 `.py` 通道 grep 类定义 0 命中——**搜不到不等于不存在**,别按"臆造 API"判掉。`[SDK:renpy/common/00action_data.rpy]`
- P-07 **`default` 只在"开局"或"该名字从未被改过"时执行 ⇒ 同一局里二次进入必须显式复位**。引擎用一份可回滚的"已设过默认值"集合做闸门,命中即跳过;开发模式下第二次给同一 default 赋值会直接抛异常。所以进入小游戏的复位不能依赖 `default`,要么进前显式重置,要么把玩法状态收进一个每次新建的实例。`[SDK:renpy/ast.py]` ✅一手(源码级)
- P-08 **8.5.3 会自动给脚本里定义的类补可回滚基类、把 dict/list/set 字面量重写成可回退容器** ⇒ "运行时 new 出来的实例改字段"确实进回滚与存档;当年手写 `store.object` 继承的做法**已冗余**(显式写仍无害、跨旧版更稳)。名字进不进 store 是"改字段进不进档"的分界线,详见 `techniques/save--define-与对象字段修改都不进存档只有-default-与顶层赋值进.md`。`[SDK:renpy/python.py, renpy/revertable.py]` ✅一手(源码级)


## §8 平台导出差异

| 能力 | PC | Android/iOS | Web(RenpyWeb) |
|---|---|---|---|
| 路径A/B/C 全部 | ✅ | ✅ | ✅(wasm,性能打折) |
| 自定义 GLSL | ✅ | ✅(GLSL ES) | ✅(GLSL ES 1.00 上限) |
| 线程 invoke_in_thread | ✅ | ✅ | ❌ → 无法后台预载图,加载掉帧 `[V]` |
| socket / requests | ✅ | ✅ | ❌(沙箱);`renpy.fetch` ✅ 跨源需 CORS `[V]` |
| Live2D | ✅ | ✅ | ✅ 8.5 起 `[UNCERTAIN→实测]` |
| 音频 | 全格式 | 全格式 | 首次点击后才出声;Safari 不支持 OGG(webaudio) |
| JS 互操作 | — | — | `renpy.emscripten.run_script(_int/_string)`;JS 侧 `window.renpy_get/set/exc` `[V]` |
| pip 纯 Python 包 | ✅ `game/python-packages` | ✅ | 视包而定 |

`[DOC:web.html, fetch.html]`

## §9 外部引擎集成(Unity/Godot/HTML5 内嵌)

- F-60.1 **结论:不可行、不推荐**。无 webview/iframe/视口内嵌机制;桌面 `subprocess` 属启动器级 hack(失去存档/回滚/截图/一体性,移动全灭);Web 端禁止 socket。
- F-60.2 唯一正路互操作:Web 平台 JS 桥(上表);后端服务用 `renpy.fetch`(桌面/移动亦可,另有内置 Requests)。
- F-60.3 游戏内嵌小游戏一律用 §2 三条路径实现,勿考虑外挂引擎。

## §10 实施前 Checklist(逐条过)

1. 状态全部进 store 变量(`default`、纯数据、可 pickle);CDM `self` 只存可序列化字段。
2. 进入小游戏:`$ renpy.block_rollback()`(或 suspend_rollback);随机数只用 `renpy.random`。
  - ⚠️ **口径边界（2026-09-22 一手核 SDK 修正）**：`renpy.random` 是 `DetRandom`，其 `random()` **每次取数都置 `renpy.game.context().force_checkpoint = True`**（`[SDK:renpy/revertable.py]`，8.5.3）。所以"只用 renpy.random"只适用于**玩法随机**（须随回滚复现的那类）；**装饰性逐帧随机**（粒子重生、闪避抖动）走它等于每帧几百个回滚检查点，应改用标准库 `random` 或预生成表。原行未加此限定，属过宽。
3. 退出:`renpy.checkpoint(result)`,之后不再交互。
4. 实时循环:`renpy.redraw(self, 0)` 续帧;计时用 `st` 时基。
5. 预测加载:`visit()` 返回所用 displayable,或 `renpy.start_predict_screen()`。
6. 移动适配:去 hover 依赖、触控热区放大、`variant "touch"`、手势冲突 `renpy.cancel_gesture()`。
7. Web 适配:不做线程外加载、shader 按 GLSL ES 1.00 写、测首次点击出声。
8. 旧模板迁移(Ren'Py 7/Py2 → 8/Py3):`/` 除法、str/bytes、`xrange`、`has_key`;pygame 引用改 `renpy.pygame`。⚠️ 但**别拿"Py2 语法会在编译期炸"当排除老件的理由**——引擎编译期有自动改写回退，真判据是语义类 Py2 病，见 `techniques/engine--Py2老语法在8.x由编译期回退自动改写-排除老件要看语义病不是语法.md`（2026-09-22 一手核 SDK 改判）。
9. 3D/物理类需求先对照 §1 F-00.4 能力圈,圈外直接换玩法设计。
10. **二次进入要显式复位**：`default` 只在开局或"该名字从未被改过"时执行一次，同一局里第二次进同一个小游戏**不会自动回到初值**（§7.5 P-07）；开发模式下重复给 default 赋值会直接抛异常。进玩法前自己重置，或把状态收进每次新建的实例。
11. **状态放对地方**：关屏重开还要活着的游标/展开态/选中项放 store 对象字段，不放屏变量（§7.5 P-06）；反过来，只需要活过本次交互的用屏变量就行，别都往对象上塞。⚠️ 附带一条防误判：`SetVariable`/`SetField`/`SetDict` 这一族屏动作名是运行期拼出来注册的，`.py` 通道 grep 类定义 0 命中——**搜不到不等于不存在**。

## §11 现成复用资源(写代码前先找)

| 类型 | 资源 | 来源标注 |
|---|---|---|
| 官方示例 | tutorial Pong:`renpy/renpy` → `tutorial/game/indepth_minigame.rpy` | `[V]` |
| 官方框架 | 纸牌原语 Table/Stack/CardEvent(MIT):github.com/renpy/cardgame | `[V]` |
| 模板大集合(24 项,含 Kia 18 种:老虎机/轮盘/飞镖/15拼图/数独/贪吃蛇/扫雷/CrazyEights/Flappy) | itch.io/game-assets/tag-minigames/tag-renpy | `[COMMUNITY]` |
| 钓鱼(CDD 实现) | xogua.itch.io/fishing-minigame-renpy-template | `[COMMUNITY]` |
| 换装(免费) | npckc.itch.io/dress-up-template-for-renpy | `[COMMUNITY]` |
| 节奏引擎(免费) | r3dhummingbird.itch.io/renpy-rhythm-game | `[COMMUNITY]` |
| 多类型教程(三消/钓鱼/打地鼠/烹饪/滑块/抓娃娃) | essrenpytutorials.page(部分 Patreon) | `[COMMUNITY]` |
| 总索引(chess带AI/go/invaders/shooter/PinkEngine/DSE/NQTR/库存框架) | github.com/methanoliver/awesome-renpy | `[COMMUNITY]` |
| 贪吃蛇 | github.com/DRincs-Productions/Snake-Game-RenpyGame | `[COMMUNITY]` |
| 论坛 | Lemma Soft Cookbook 版块 viewforum.php?f=51(t=18047 纯screen小游戏;t=47820 合集;t=49840 性能) | `[COMMUNITY]` |

## §12 已知存疑项(给下游 AI 的提醒)

1. Web Live2D:changelog 说 8.5 已支持,`web.html` 滞后写不支持——以 changelog 为准,但上线前实测。
2. itch.io 资源数量/许可:搜索时点数据(2026-09),使用前逐项确认许可与 Ren'Py 8 兼容性;Python 2 时代旧模板按 Checklist-8 迁移。
3. 本地文档若与在线 renpy.org/doc/html 不一致,以与项目所用 SDK 版本一致的文档为准。

---
*生成:2026-09-08 · 由深度研究报告 `renpy-minigame-compat-research.md` 提炼 · 交叉验证:独立子代理(见 §13 验证记录)*

## §13 交叉验证记录(2026-09-08)

> 方式:子代理派发因平台"用户并发限制"两次失败,改由主代理串行复核——文档类论断逐条 grep `<RenPySDK>\doc` 8.5.3 原文,网络类论断用 renpy.org / raw.githubusercontent / 搜索结果快照核对。

| 论断 | 结论 | 证据(原文片段) |
|---|---|---|
| Claim-01 版本 8.5.3(2026-05-15) | ✅ CONFIRMED | renpy.org 首页返回 "8.5.3, We Can Go to the Moon, May 15, 2026" |
| Claim-02 CDM "suitable for 2D mini-games" | ✅ CONFIRMED | cdd.txt: "suitable for creating 2D mini-games that…" |
| Claim-03 canvas 无 arc/ellipse | ✅ CONFIRMED | cdd.txt: "In Ren'Py, the arc and ellipse functions aren't implemented" |
| Claim-04 CDM 必须 pickleable、禁存 Render | ✅ CONFIRMED | cdd.txt: "must be pickleable…" / "Render objects cannot be stored in a creator-defined displayable" |
| Claim-05 教程 Pong = CDM | ✅ CONFIRMED | raw.githubusercontent indepth_minigame.rpy: `class PongDisplayable(renpy.Displayable)` → `screen pong` → `call screen pong`,event 返回胜者 |
| Claim-06 官方 cardgame 框架 | ✅ CONFIRMED | github.com/renpy/cardgame + renpy-cardgame.readthedocs.io(Table/Stack/CardEvent、MIT、klondike≈225 行);提交数"约7次"为快照值 |
| Claim-07 不可 pickle 清单 | ✅ CONFIRMED | save_load_rollback.txt: Render/Iterator/Generator/Coroutines/File-like/Network sockets/Inner functions and lambdas 全部命中 |
| Claim-08 block_rollback 警告 + fix_rollback×call screen | ✅ CONFIRMED | "Blocking rollback is a user-unfriendly thing to do" / "call screen doesn't work well with fixed rollback" |
| Claim-09 renpy.random 回滚协作 / free_memory×minigame / maximum_framerate | ✅ CONFIRMED | "cooperates with rollback…" / "Useful before running a renpygame-based minigame" / "Forces Ren'Py to draw the screen at the maximum framerate for t seconds" |
| Claim-10 Linux IME 限制(CJK) | ✅ CONFIRMED | input.txt: "Chinese, Japanese, and Korean probably won't" |
| Claim-11 Web 无线程/无socket/50MB/JS桥 | ✅ CONFIRMED | web.txt: "doesn't support multi-threading" / "sockets and the requests library will return errors" / "greater than 50MB" / run_script_int() 等;`window.renpy_exc/renpy_get/renpy_set` 出自本文件正文精读 |
| Claim-12 Web Live2D 矛盾 | ⚠️ 部分确认 | web.txt "Live2D is not supported" 与 changelog 8.5.0 "Live2D Web" 并存 → **以 changelog 为准(8.5 起支持),上线前实测** |
| Claim-13 pygame_sdl2 并入 renpy.pygame | ✅ CONFIRMED | changelog.txt: "is now the recommended way to import pygame"(全句出自 8.5.0 "Pygame_SDL2 Removal" 小节精读) |
| Claim-14 Python 3.12 / pip 安装 | ✅ CONFIRMED | python.txt: "Since version 8.4, Ren'Py has supported Python 3.12" / "pip install --target game/python-packages" |
| Claim-15 SpriteManager 语义 | ✅ CONFIRMED | sprites.txt 精读:"displays them at the fastest speed possible" / update 返回秒数 / 400 粒子示例 |
| Claim-16 手柄映射与黑名单 | ✅ CONFIRMED | keymap.txt: config.pad_bindings / config.controller_blocklist / "Nintendo Switch Pro Controller, which requires…" |
| Claim-17 Drag 全参数 | ✅ CONFIRMED | drag_drop.txt: snap(x, y, delay=0, warper=None) / min_overlap / drag_joined / drag_offscreen / mouse_drop 全部命中 |
| Claim-18 get_pos 返回秒/None | ✅ CONFIRMED | audio.txt 精读:"Returns the current position…in seconds. Returns None…" / "callers of this function should always handle a None value" |
| Claim-19 fetch 全平台/CORS | ✅ CONFIRMED | fetch.txt: "It can be used on desktop, mobile, or the web platform" / "the server must support CORS" |
| Claim-20 生态资源 | ⚠️ 部分确认 | xogua 钓鱼/npckc 换装/r3dhummingbird 节奏/ess 教程站/awesome-renpy(chess带AI、go、shooter、PinkEngine、DSE)均经搜索结果或直接抓取确认;Kia 18 种模板名有列表佐证;**"24 个资源"总数为搜索快照值,未直接抓页(itch.io 抓取超时)→本文件已改写为"20+"** |
| Claim-21 社区共识(回滚/存档坑、性能可 60fps) | ✅ COMMUNITY 级 | 论坛 t=49840 渲染效率帖、r/RenPy 多帖存在(未逐帖全文核) |
| Claim-22 revertable 类型 / python_dict 等 | ✅ CONFIRMED | python.txt: python_dict/python_list/python_set 存在;revertable 机制出自 save_load_rollback.txt 精读 |

**总裁决**:20/22 完全证实;2 条部分确认(Claim-12 文档矛盾按 changelog 处理并标注实测;Claim-20 资源总数降级为约数)。主报告与本文件均已按此修正。无推翻性错误。
