# 焦点归属、键盘/手柄导航、滚动与触摸（Ren'Py 8.6.2 引擎源码复核）

> 事实源：`renpy/display/focus.py`(1034 行)、`renpy/test/testkey.py`(360 行)、`testmouse.py`(116 行)、`testfocus.py`(236 行)、`testsettings.py`、`renpy/display/viewport.py`(777 行)、`controller.py`(307 行)、`joystick.py`(59 行)、`gesture.py`(141 行)、`renpy/display/behavior.py`(3238 行,只取焦点相关)、
`renpy/display/displayable.py`、`screen.py`、`layout.py`、`core.py`、`renpy/common/00keymap.rpy`。交叉 `[DOC:keymap.html]、[DOC:gesture.html]、[DOC:mouse.html]、[DOC:testcases.html]`。
> 制式：一行一条、不折行、多锚点顿号并列。每条 "机制 → 锚 → 施工含义"。 ✅ 一手读源码 / ⚠️ 存疑 / ❓ 未证实（并行期一律不跑引擎） / 🔧 作者建议。
> 分工：布局解剖与 `_layout/*.rpym` 归 L-LAYOUT；本文只管焦点与输入。

---

## § 0. 版本与实机边界（开工先看）

- 本文所有 SDK 锚均来自本机 `<SDK>\renpy` 8.6.2 源码树（2026-12-18 重锚）；引行号前先用 `[SDK:文件:行]` 复核本机版。
- 并行期禁止跑引擎，本文所有"实机手感"条目一律 ❓/⚠️，不得写成"实测生效"。 🔧 → 收口阶段主代理串行实机复测。
- `render.pyx` 编译模块（`Render.add_focus`、`Render.focus_at_point`、`Render.subsurface(focus=True)`、`Render.NO_MOUSE_FOCUS`）在 SDK 树里 **只有 .so/.pyd**，Python 通道零命中；`renpy/display/render.py` **不存在**（负证据按铁律走散文，不占 `[SDK:]` 标签——带标签会被闸门当存在性断言）。
  -  ⚠️[UNCERTAIN] → 涉及 C 层语义（如 NO_MOUSE_FOCUS 具体如何屏蔽命中）只按调用点用法推，勿按 C 内部推。

---

## § 1. 焦点是怎么被分配的：三段流水线（`before_interact` → `take_focuses` → `change_focus`）

- 每次交互开始前，`renpy.game.context().interface.roots` 里每张根屏调 `root.find_focusable(callback, None)`，把可聚焦件收集为 `(f, n, screen, modal_generation)` 四元组表 `fwn`。 ✅[SDK:renpy/display/focus.py:433-442]、[SDK:renpy/display/displayable.py:358-370] → 焦点候选池由"树遍历顺序 + 当前 modal_generation"两轴决定，不是 z-order、不是像素坐标。
- `find_focusable` 默认实现：`focus_name = self.focus_name or focus_name`，若 `self.focusable` 真则回调 `(self, focus_name)`；若 `self.focusable is None` 则不回调也不阻塞；若为假则回调 `(None, focus_name)` 占位（保序）。 ✅[SDK:renpy/display/displayable.py:358-370] → 想让一个件"占位但不进候选"用 `focusable=None`，想彻底跳过整棵子树用自定义 `find_focusable`。
- 同 `(name)` 的多个候选会按遍历顺序发一个 `serial`，组合成 `f.full_focus_name = (n, serial)`，作为跨帧焦点续接的身份。 ✅[SDK:renpy/display/focus.py:446-465] → "焦点跳到哪"续接靠 `focus=` 参数（写入 `self.focus_name`）+ 屏内出现顺序，同名的第 N 个就是 serial=N；改屏结构（增删/换序）会静默改焦点落点。
- 渲染阶段每帧调 `take_focuses()`，把 C 层渲染收集的 `Focus(widget, arg, x, y, w, h, screen)` 列表拉到 `focus.focus_list`；`x is None` 视为"无坐标焦点"，其中最后一个成为 `global_focus`（背景/兜底件），并顺手回收 `grab`（若 grab 已不在本轮焦点列表则清零）。 ✅[SDK:renpy/display/focus.py:233-378] → 交互期改屏触发重渲才会刷新候选，只改 store 变量不改渲染=不改焦点候选池。
- 事件流三段：`mouse_handler(ev,x,y)`（先按坐标改焦） → `root_widget.event(ev,x,y,0)`（广播给树） → `key_handler(ev)`（兜底：若前面没消费且是 focus_* 键则做导航）。 ✅[SDK:renpy/display/core.py:3610-3618] → 任何一个环节返回非 None 或抛 IgnoreEvent 都会吃掉后续，"键被谁吃了"按这个顺序排。
- 焦点身份迁移：`before_interact` 里 `current = replaced_by.get(id(current), current)`；即使 widget 对象实例被 `replaces=` 换新，只要 `full_focus_name` 命中候选表就仍算同一个焦点。 ✅[SDK:renpy/display/focus.py:497-539] → 用 `replaces=` 复用件（如 InputValue 变化时重建 Input）不会掉焦点；重命名 `focus=` 或改序会掉焦。
- 无焦点时的兜底：若 `should_max_default` 且 `max_default > 0` 且当前无焦点且（`start_interact` 或 `max_default_focus_name` 变了） → 焦点落到 `default` 值最大的那个候选。 ✅[SDK:renpy/display/focus.py:548-556] → "自动聚焦第一个"其实是"自动聚焦 default 最大者"，`default_focus=True` 只是给该件设一个 default 值，多件比较取最大。
- `should_max_default = input_event_time > mouse_event_time + 0.1`：只有"上一次输入(键盘/手柄)事件比鼠标事件晚 0.1 秒以上"才跑 default 逻辑，防"鼠标扫过又跳回默认件"。 ✅[SDK:renpy/display/focus.py:491] → 触屏项目要尤其小心：鼠标事件与触摸事件谁先谁后决定自动聚焦是否触发。
- `default` 属性由 Displayable 构造器参数 `focus`/`default`/`default_focus` 设置（`self.default = default or default_focus`）；`before_interact` 收集 `defaults` 列表并排序取末尾。 ⚠️[SDK:renpy/display/displayable.py:241-242]、
  - [SDK:renpy/display/focus.py:467-488]（`f.default` 数值语义本机版有） → 多件同 default 数值时按遍历顺序取最后一个（`defaults.sort(key=operator.itemgetter(0))` 是稳定排序），改顺序即可改自动落焦对象。
- `modal_generation`：每次 `mark_modal()` 自增；只有 `gen == modal_generation` 的候选才进 default 判定与 current 查找——即"最后一次 modal 标记之后的候选才活着"。 ✅[SDK:renpy/display/focus.py:401-415, 470-472, 532-534] → `dismiss`/`modal=True` 屏一出现就把之前所有屏上的可聚焦件踢出焦点候选池，不是"遮挡"、是"生成代淘汰"。

---

## § 2. `focus_name`、`focus_mask`、`cache_fraction` 与键盘焦点门

- `focus_name`：Displayable 构造器形参 `focus=`，赋给 `self.focus_name`；`find_focusable` 用它作 `(name, serial)` 中的 name，也是"焦点续接"的稳定身份。 ⚠️[SDK:renpy/display/displayable.py:241]、
  - [SDK:renpy/display/displayable.py:358-359]（`self.focus_name or focus_name` 表示继承父级名） → 给同一层里"同一角色但会重建的件"（如搜索列表里第 N 项 Input）显式 `focus="..."` 才能防抖，否则默认继承上层屏的 focus_name 会啃在一起。
- `full_focus_name`：`before_interact` 生成的 `(name, serial)` 元组，是**当前帧**焦点身份。 ✅[SDK:renpy/display/focus.py:459]、[SDK:renpy/display/displayable.py:155] → 想在自定义件里手动做续接，读这个字段而不是读 `focus_name`。
- `focus_mask`：style 属性，`None | True | displayable | callable`；`Button.render` 里若 `self.clicked is not None` 才走 add_focus，把 mask 传给 C 层 `Render.add_focus(self, None, fx, fy, fw, fh, fmx, fmy, mask)`，用于**像素级命中**判定（透明像素不算命中）。 ✅[SDK:renpy/display/behavior.py:1099-1108]、
  - [SDK:renpy/styledata/styleutil.py:43]（`expand_focus_mask`）、[SDK:renpy/ui.py:921, 1349-1353]、[SDK:renpy/sl2/sldisplayables.py:508]、[DOC:style_properties.html] → 不规则热区按钮（圆形/异形）用 `focus_mask=True` 按自身 alpha 判定；自定义 mask displayable 走渲染读像素；mask 是 callable 时传 `(x, y, transclude)` 判 (bool)。
- `focus_rect`：style 属性，`Button.render` 用它覆盖默认的 `(left_margin, top_margin, w-right_margin, h-bottom_margin)` 命中矩形。 ✅[SDK:renpy/display/behavior.py:1090-1097] → 视觉留白大但热区要收小时用 `focus_rect`，比 mask 便宜。
- `cache_fraction`：❌ 本机 SDK **不存在该名字**——四通道（`.py` / `common+gui+launcher` 的 `.rpy/.rpym/.pxi` / 117 页 `doc/*.html` / 大小写不敏感复核）零命中；同批的阳性对照 `config.keymap`、`keyboard_focus`、`focus_mask` 均有命中，通道灵敏度已证明。 ⚠️[UNCERTAIN] → 任务单该名字应视为**臆造/过时**；
  - 若日后官方引入，需另立新节；仓库长期资产里不得沿用该名。
- `config.keyboard`：❌ 本机 SDK **不存在该 config**——同四通道零命中；阳性对照 `config.keymap` 与 `config.modal`（`.py=8`）通道正常。 ⚠️[UNCERTAIN] → 施工时"接键盘事件"用 `config.keymap` 里的键位名（`dismiss`、`focus_left` 等）+ `renpy.display.behavior.map_event`，不要写 `config.keyboard`（会 AttributeError）。
- `keyboard_focus`（style prop）：`focus_extreme`/`focus_nearest`/`focus_ordered` 在挑候选时都判 `if not f.widget.style.keyboard_focus: continue`；`Viewport.__init__` 用 `properties.setdefault("keyboard_focus", arrowkeys)` 把 arrowkeys 与 keyboard_focus 联动。
  -  ✅[SDK:renpy/display/focus.py:719, 824, 864, 925]、[SDK:renpy/display/viewport.py:96] → 鼠标可点但**方向键到不了**的件（如装饰性 hover 面板）用 `keyboard_focus False`；反之想让键盘能过 viewport 用 `arrowkeys=True` 或显式 `keyboard_focus True`。
- `keyboard_focus_insets`（style prop）：`Focus.inset_rect()` 用它把命中矩形内缩，用于滚动条把手等要"看着在小一点的地方才收键"的场景。 ✅[SDK:renpy/display/focus.py:137-160] → 想让键盘导航忽略视觉外圈 padding 就设 insets，比改布局 margin 安全。

---

## § 3. 键盘导航：几何最近邻 + `focus_ordered` 兜底（Tab 不是导航键）

- 默认 `config.keymap` 的 `focus_left/right/up/down` = `['anyrepeat_K_LEFT', 'anyrepeat_K_RIGHT', 'anyrepeat_K_UP', 'anyrepeat_K_DOWN']`（含小键盘 KP_LEFT/RIGHT/UP/DOWN）。 ✅[SDK:renpy/common/00keymap.rpy:75-78]、[DOC:keymap.html] → **Tab 不在焦点导航键位表里**，
  - Tab 默认是 `toggle_skip = ['K_TAB']`（[SDK:renpy/common/00keymap.rpy:119] 对应[DOC:keymap.html]），别按 Web 习惯以为 Tab=切焦点。
- `key_handler(ev)`：先判 `renpy.game.preferences.self_voicing`——若开启自播报，`focus_right`/`focus_down` 一律走 `focus_ordered(+1)`、`focus_left`/`focus_up` 走 `focus_ordered(-1)`（顺序遍历，不看坐标）；否则走 `focus_nearest(...)` 按方向做几何最近邻。 ✅[SDK:renpy/display/focus.py:953-1034] → 无障碍/朗读模式下方向键语义从"上下左右"退化为"下一个/上一个"，非朗读模式才是二维导航。
- `focus_nearest` 的几何判据（以 focus_right 为例）：`condition = lambda old,new: old[0]+old[2] <= new[0]`（新件左边界必须≥旧件右边界，即"严格在右"），距离用 `verti_line_dist` 计两竖边线段距离、`xfudge=1、yfudge=config.focus_crossrange_penalty`。 ✅[SDK:renpy/display/focus.py:964-980]、[SDK:renpy/display/focus.py:773-782] → 目标件即使像素距离更近，
  - 只要几何上"不完全在右/在下"就选不上（例如跨列错位布局）；用 `config.focus_crossrange_penalty` 调跨列容忍度。
- `focus_extreme(multipliers)`：无当前焦点或当前件无坐标（`from_focus.x is None`）时的兜底，`score = x*xmul + y*ymul + w*wmul + h*hmul` 取最大者。 ✅[SDK:renpy/display/focus.py:714-732, 843-845] → 方向键的"边缘件"参数（focus_right 传 xmul=-1 → 挑最左的；focus_left 传 xmul=1、wmul=1 → 挑最右+宽的）决定初始落焦与出界回退，不是"选最近的边缘件"。
- `focus_ordered(delta)`：按 `focus_list` 中"有坐标、`arg is None`、`style.keyboard_focus` 真"的子列表顺序 ±1 移动；当前焦点不在候选（如刚切屏）时 `delta>0` 用 `candidates[delta-1]`、`delta<0` 用 `candidates[delta]`。 ✅[SDK:renpy/display/focus.py:900-950] → 顺序就是 `find_focusable` 的 DFS 顺序，等价于"屏里声明顺序"；这就是本仓"Tab 序"的**唯一**载体，
  - 但只在 self_voicing 下方向键会走到它。
- 无焦点且 `focus_list` 为空或所有件都无坐标时，`focus_extreme` 拿不到 → 直接 return，键被吞。 ✅[SDK:renpy/display/focus.py:810-830] → "按方向键完全没反应"的第一现场：候选池是空的（屏还没渲染完/所有件 `keyboard_focus False`/都在 modal 之外）。
- 焦点变化的副作用：`change_focus(newfocus, default=False)` 会先 `current.unfocus(default)` 再 `widget.focus(default)`，其中 `focus_type = pending_focus_type`——`mouse_handler` 把 pending 设为 `"mouse"`、`focus_nearest`/`focus_ordered` 把 pending 设为 `"keyboard"`。
  -  ✅[SDK:renpy/display/focus.py:184-191, 588-633, 670-707, 799-803, 900-902] → style 里 hover/idle/insensitive 前缀由 unfocus/focus 触发 `set_style_prefix`，鼠标改焦与键盘改焦在 `focus_type` 上留痕，可用来做"只有键盘焦点才画外框"的自定义样式判据。
- `check_keyboard_focus()`：每次导航前先测当前件是否 `style.keyboard_focus`，为假则 `change_focus(None)` 清空；否则焦点会挂在一个键盘到不了的件上出不去。 ✅[SDK:renpy/display/focus.py:735-745] → 用 `keyboard_focus False` 屏蔽的件被鼠标扫过聚焦后，再按方向键不会产生"跳不过去"的死锁。
- `force_focus(d, arg=None)` 与 `set_grab(widget)`：viewport 拖拽起手用 `force_focus(self)` + `set_grab(self)` 立刻把焦点钉住并取消手势。 ✅[SDK:renpy/display/focus.py:647-667]、[SDK:renpy/display/viewport.py:356-357] → 自定义可拖拽件想"抓住"焦点必须走这条；只 `change_focus` 会被下一次 `mouse_handler` 覆盖。
- `set_grab` 会调 `renpy.exports.cancel_gesture()`，防拖拽与手势识别同时生效。 ✅[SDK:renpy/display/focus.py:327-331] → 触屏项目给按钮加长按拖拽时，若不想触发 `config.gestures` 里配的滑动导航，靠 grab 生效即可。
- `grab` 存活跨帧：`take_focuses` 里若 grab 不在本轮 focus_list 中则清零；否则保留。 ✅[SDK:renpy/display/focus.py:358-366] → 拖拽过程中改屏结构（如重建 viewport）会意外释放 grab，导致拖到一半弹回。

---

## § 4. `modal` / `dismiss` / `config.keymap` 与焦点的接线

- `dismiss` screen 语句编译为 `DismissBehavior(action, modal=True, keysym="dismiss")`：`focusable=True`、`render` 时 `add_focus(self, None, None,None,None,None)`（无坐标）、并把 `rv.modal = "default"`；`event` 只有 `self.is_focused() and map_event(ev, keysym)` 才跑 action，
  - 其他鼠标事件走 `check_modal` → `IgnoreLayers()`。 ✅[SDK:renpy/display/behavior.py:853-905] → dismiss 语句本质是"一个无坐标焦点件 + 一个模态门"：焦点不到它身上，`dismiss` 键（Enter/Space/mouseup_1）不会 dismiss；同时它把鼠标点击吃到底层之外。
- `find_focusable` 在 `DismissBehavior` 里若 `self.modal and not callable(self.modal)` 就 `renpy.display.focus.mark_modal()`，让 modal_generation 自增，把之前所有候选提代。 ✅[SDK:renpy/display/behavior.py:878-882] → dismiss 出现即"清空旧焦点候选"，配合 §1 的 `gen != modal_generation` 过滤，实现"新弹窗里选 default 最大者"。
- 屏级 `modal`：`ScreenDisplayable.find_focusable` 也调 `mark_modal()`，条件是 `self.modal and not callable(self.modal) and not hiding`（OLD/HIDE 阶段不算）。 ✅[SDK:renpy/display/screen.py:524-536] → show 一个 `modal True` 屏后立刻 hide，hide 阶段不再算模态、旧焦点可回填；这是"弹窗消失焦点自动回原处"的机制根因。
- `Window.style.modal`：`Window.event` 收到鼠标事件时先 `check_modal(self.style.modal, ev, x, y, w, h)`，真则 `raise IgnoreLayers()`；`check_modal` 里 TIMEEVENT 且有 `ev.modal` 视为已模态返回 False 不重复；`callable(modal)` 时按用户函数判定，非 callable 时按 `default_modal_function`（矩形内即 True）。
  -  ✅[SDK:renpy/display/layout.py:595-626, 1509-1519] → 只遮挡鼠标点击、不改焦点候选池的"局部模态"用 `style.modal`（Frame/Window），要连键盘焦点也踢出候选池的用 `dismiss` 或 screen `modal True`。
- `SayBehavior` 双档 dismiss：`dismiss=["dismiss"]` 走"必须 `self.is_focused()`"支；`dismiss_unfocused=["dismiss_unfocused"]` 走"不管焦点"支；两条都会先 `if renpy.display.focus.get_grab() is not None: continue`（拖拽期间不推进）。 ✅[SDK:renpy/display/behavior.py:686-850] → "弹窗开着时对白点一下别推进"靠 `dismiss_unfocused` 空列表实现，
  - "点立绘不推进但点背景推进"靠把立绘做成 grab 或 focus 不落在 say 上。
- `config.keymap['dismiss']` = `['K_RETURN','K_SPACE','K_KP_ENTER','K_SELECT','mouseup_1']`；`dismiss_unfocused = []`；`dismiss_hard_pause = []`。 ✅[SDK:renpy/common/00keymap.rpy:67-72]、[DOC:keymap.html] → 官方只留 dismiss 一条通路，"点任意键推进"要么复用 dismiss 要么自加键位，不要指望 config.modal 之类。
- "常驻输入框接不住键"的**机制根因**：① Input 的 `event` 门在 `if not self.editable: return None`（[SDK:renpy/display/behavior.py:1715-1720]），**不看焦点**；
  - ② `button=btn` 参数在 `Input.__init__` 里把 `self.editable = False` 并把 `button.hovered/unhovered` 各套一层 `HoveredProxy(self.enable, ...)`（[SDK:renpy/display/behavior.py:1590-1593]），`enable/disable` 就是 `update_text(content, True/False)`（[SDK:renpy/display/behavior.py:1688-1692]）；
  - ③ 触发 `Button.focus(default)` 才会 `run(self.hovered)`（[SDK:renpy/display/behavior.py:1112-1124]），而 Button.focus 由 `change_focus` 从"鼠标移到该件矩形内"或"键盘导航选中"时调用。 ✅ → 三种"接不住"都有同一底层：**没进 hovered → 没 enable → editable=False → 键被丢弃**。触屏无 hover 是最常见成因；修复要么不用 `button=`（默认 editable=True）、
  - 要么在按钮 action 里手动 `input.enable()`、要么改用 InputValue 走"控件值"通路（详见 `techniques/gui--覆盖官方input屏必须留-id-input-否则length与default静默失效-常驻输入框接管焦点靠button参数只在悬停期生效.md`）。
- `Container.event` 遍历所有 children（**倒序**、上层优先），键盘事件也照样下发；件是否响应完全靠自身判 `is_focused` 或 `editable` 或 `focusable`。 ✅[SDK:renpy/display/layout.py:260-277]、[SDK:renpy/display/layout.py:1263-1294]（MultiBox 版） → 一个未聚焦的 Input 也能吃到 KEYDOWN，别指望"焦点不在上面就不响应"；要屏蔽必须显式 `editable=False` 或 `focusable=False`。
- `Button.event` 对 KEYDOWN/KEYUP/TEXTEDITING/TEXTINPUT 有一道特殊分岔：若 `style.key_events` 假（默认），仍把事件下发给 children，但会给事件打 `_suppressed = True` 让 `Keymap`（`key` 语句）跳过。 ✅[SDK:renpy/display/behavior.py:912, 1190-1227]、[SDK:renpy/display/behavior.py:566-569] → 按钮里塞 Input 时，Input 仍能收键；
  - `key` 语句若指望在按钮聚焦时触发，需给按钮 style 加 `key_events=True`。
- `is_focused()`：先测 `renpy.display.focus.grab and grab is not self` 即返回 False（有 grab 时非 grab 件不算聚焦），再测当前焦点件是不是 self。 ⚠️[SDK:renpy/display/displayable.py:389-396]（本机版有） → 拖拽期间的按钮判 `is_focused()` 一律 False，写"按下才高亮"要用 grab 感知。

---

## § 5. 手柄导航：`controller.post_event` 与 `config.pad_bindings`

- 手柄事件翻译链：`controller.event(ev)` 接 CONTROLLERAXISMOTION/BUTTONDOWN/UP → `controller_event(control, state)` → `PadEvent.event` → `post_event("dpleft", "press", False)` → 组名 `pad_dpleft_press`（或 `repeat_pad_dpleft_press`）→ 从 `renpy.config.map_pad_event(name)` 或
  -  `renpy.config.pad_bindings[name]` 取键位名列表 → `pygame.event.post(EVENTNAME, eventnames=[...])`。 ✅[SDK:renpy/display/controller.py:94-126, 180-230]、[SDK:renpy/display/core.py:3596]（controller.event 前置处理）→ 想让手柄某键既触发 `dismiss` 又触发 `focus_down`，改 `config.pad_bindings['pad_a_press']` 列表加名即可，
  - 别自己 post。
- 默认 `pad_bindings`（preferences.py 里）：`pad_dpleft_press / pad_leftx_neg / pad_rightx_neg` 都映射到 `["focus_left", "bar_left", "viewport_leftarrow"]`（右/上/下同构）；`pad_a_press / pad_righttrigger_pos` 映射到 `["dismiss","button_select","bar_activate","bar_deactivate"]`。
  -  ✅[SDK:renpy/preferences.py:68-82]、[DOC:keymap.html] → 手柄 DPAD 同时喂 focus_* 和 viewport_*arrow 和 bar_*：件若既 `arrowkeys=True` 又 `keyboard_focus=True`，同一物理按键会**先被 viewport 消费**（因它 grab 优先），"按手柄方向键滑不动列表还是切焦点"的成因就在这。
- 手柄事件前置门：`post_event` 起手 `if not renpy.display.interface.keyboard_focused: return None`——窗口没键盘焦点时手柄不产生事件；`ignore` 全局位为真时也丢。 ✅[SDK:renpy/display/controller.py:104-108]
  → "从游戏切到别的窗口再切回来手柄没反应"先查 `interface.keyboard_focused`（窗口焦点事件 WINDOWFOCUSGAINED/LOST 会置位/清位，见 [SDK:renpy/display/core.py:3535-3536]、[SDK:renpy/display/core.py:3543-3544]）。
- `PadEvent.event` 每次触发都调 `renpy.display.interface.hide_mouse()`——手柄一动鼠标指针隐藏，`mouse_event_time` 不刷新，`should_max_default`（§1）易满足，default 焦点被重新采纳。 ✅[SDK:renpy/display/controller.py:195-203] → 手柄与鼠标并存的项目，切手柄的瞬间"焦点自动回默认件"就是这条串起来的。
- 重复触发：`PadEvent.repeat` 按 `renpy.config.controller_first_repeat` 起手、`renpy.config.controller_repeat` 循环，且仅在 `state in config.controller_repeat_states` 才发；发时把名字前缀加 `repeat_`。 ✅[SDK:renpy/display/controller.py:204-218] → 想让 DPAD 长按连击走焦点导航，
  - 必须把 `repeat_pad_dpleft_press` 也在 `pad_bindings` 里配上（preferences.py 默认已配）。
- 老 joystick 兼容层：`renpy/display/joystick.py` 只剩 `enabled=False` 与 `JoyBehavior` 空壳，`count()`/`get(n)` 是 pygame.joystick 的转发；实际导航全走 controller.py。 ✅[SDK:renpy/display/joystick.py:22-59] → 新代码不要引 `renpy.display.joystick`，也不要指望老式 JOYAXISMOTION 事件能自动映射到 focus_*（controller.py 的 JOY* 分支只透传或丢弃）。

---

## § 6. 触摸与手势：`GestureRecognizer` 八方向 + `config.gestures`

- 手势识别仅在 `renpy.game.interface.touch` 真（即有触屏 variant）时启用；core 事件循环每帧 `renpy.display.gesture.recognizer.event(ev, x, y)`。 ✅[SDK:renpy/display/core.py:3604-3605]、[SDK:renpy/display/gesture.py:126-141]、[DOC:gesture.html] → 桌面开发预览默认无 touch，`config.gestures` 加了也不生效；要跑手感得开 `--touch` variant 或真机。
- 识别流水线：`start(x,y)`（MOUSEDOWN）记录起点+算阈值 `min_component=screen_width*config.gesture_component_size`、`min_stroke=screen_width*config.gesture_stroke_size` → `take_point`（MOUSEMOTION 且 buttons[0]）按 atan2 折成 8 方向 `n/ne/e/se/s/sw/w/nw`，累积同方向 `stroke_length`，
  - 超阈值就 append 到 `strokes` → `finish`（MOUSEBUTTONUP 且 button==1）把 strokes 用 `_` 连成 key 交给 `config.dispatch_gesture` 或默认 `dispatch_gesture`。 ✅[SDK:renpy/display/gesture.py:46-120] → 手势 key 形如 `"n_s_w_e_w_e"`（官方样例的 progress_screen 触发串）；单字母方向就是 `n/e/s/w/ne/nw/se/sw`。
- `dispatch_gesture(g)`：查 `config.gestures.get(g)` 命中即 `renpy.exports.queue_event(event)` 并抛 `IgnoreEvent()`——手势被转成事件名重投队列，与 `config.keymap` 用同一 keysym 空间。 ✅[SDK:renpy/display/gesture.py:35-43]、[SDK:renpy/common/00keymap.rpy] → 想绑手势到已有语义（如 dismiss），
  - 在 `config.gestures` 里映射到 config.keymap 中任一名字即可；映射到不存在的名字静默无效。
- `set_grab(widget)` 起手会调 `renpy.exports.cancel_gesture()`——一旦有件抓了（拖拽开始），当帧手势识别清空起点。 ✅[SDK:renpy/display/focus.py:327-332] → 给可拖拽按钮配 `config.gestures` 时，拖动手势不会误触发滑动导航。
- 长按与滚动并行：Button.event 的 longpress 只在 `renpy.display.touch` 为真且 MOUSEBUTTONDOWN button==1 时起 `longpress_start`；移动超 `config.longpress_radius` 就取消；到 `config.longpress_duration` 触发 `self.alternate`。 ✅[SDK:renpy/display/behavior.py:1247-1264] → 触屏按钮想做"长按=右键"要给 `alternate=`；
  - 与 viewport draggable 同时装时，drag_start 会 grab viewport，Button 的 longpress 起点仍会设但移动即被半径判废，注意手感冲突。

---

## § 7. Viewport：滚动裁剪与焦点命中（长列表滚出可见区就点不到）

- Viewport.render 关键三步：以 `child_size or (width,height)` 渲染整份 child surf → 用 `subsurface((0,0,width,height), focus=True)` 裁出可见区且**焦点矩形也按这份 subsurface 裁** → 只有 `arrowkeys or draggable` 才 `rv.add_focus(self, Render.NO_MOUSE_FOCUS, 0, 0, width, height)` 给 viewport 本体注册一个"键盘能选、鼠标点不到"的焦点占位。
  -  ✅[SDK:renpy/display/viewport.py:276-298]、[SDK:renpy/display/viewport.py:610-735]（VPGrid 同构） → **这就是"滚到看不见就点不到"的机制**：`focus_at_point(x,y)` 从 C 层 subsurface 结构反查焦点矩形，被 subsurface 裁掉的子件在渲染层就没有 focus 记录，`take_focuses` 拉不上来，`mouse_handler` 与 `focus_nearest` 都找不到它。
- Viewport 的 focus 参与顺序：`self.focusable = draggable or arrowkeys`（`after_upgrade` 里 `focusable = self.draggable` 是老版本兼容）；即 viewport 只有可拖或可键滚时**才**进焦点候选池。 ✅[SDK:renpy/display/viewport.py:75, 153] → 纯展示性 vpgrid 不加 draggable/arrowkeys，就不会有"焦点卡在 viewport 本身、进不到里面按钮"的现象。
- `Viewport.set_style_prefix` 直接 `return`——**viewport 聚焦时不改子件 style**，防止子按钮被误染 hover_。 ✅[SDK:renpy/display/viewport.py:187-192] → 想让 viewport 聚焦时子列表整体加边框，只能自己在 viewport 外一层 Window 做，别指望 `viewport_hover_` 前缀。
- 拖拽与焦点：`event` 起手先 `xoffset=None, yoffset=None`（放弃初始偏移，一切由 adjustment 说话）；只有"鼠标 down 在内部 + 有 range" + `math.hypot(dx,dy) >= config.viewport_drag_radius` + 未被别的可拖件抢走 时才 `force_focus(self) + set_grab(self)`。 ✅[SDK:renpy/display/viewport.py:349-365] → 阈值半径内鼠标动=不算拖，防误触；
  - 同时 `grab is not None` 期间所有 `mouse_handler` 直接 return，`change_focus` 也 return（focus.py:595-596, 680-681）——**这就是拖列表期间焦点不会跟着鼠标乱跳的根因**。
- 边界回弹与惯性：`viewport_drag_end` 释放 grab，按 `config.viewport_inertia_amplitude` 与 `config.viewport_inertia_time_constant` 起惯性；或按 `xadjustment.force_step == "release"` 走"吸附到 step"的路径。 ✅[SDK:renpy/display/viewport.py:391-429] → 做"整屏翻页式"列表把 `force_step="release"` 打开，惯性 amplitude 关；做惯性滚动相反。
- 键滚：`arrowkeys=True` 时 viewport 在 event 里额外吃 `viewport_leftarrow/rightarrow/uparrow/downarrow`（对应 `config.keymap` 里同名键位 + 手柄 DPAD 也映射到它们，§5）；到边界时 `return None`（放行）而不是 `raise IgnoreEvent`——焦点导航就有机会接管。 ✅[SDK:renpy/display/viewport.py:482-521] → **这是"到底了方向键切焦点、没到底方向键滚 viewport"的实现原理**：viewport 主动让路。
- `mousewheel` 值语义：`"change"` 或 `"horizontal-change"` 时到边界放行、其他情况吞；`True`/`"horizontal"` 时始终吞（`raise IgnoreEvent`）。 ✅[SDK:renpy/display/viewport.py:448-480] → 外层还想吃滚轮（如页面级滚动）用 `change` 变体；不想外层看到就用非 change 变体。
- edgescroll：`edgescroll=(size, speed[, function])`；`event` 里 MOUSEMOTION/DOWN/UP 且 inside 才算 `edge_xspeed/edge_yspeed`；`update_offsets` 里按 `duration * edge_speed` 累加 adjustment。 ✅[SDK:renpy/display/viewport.py:35-40, 166-181, 253-258, 538-569] → 长列表用 edgescroll 时要保证每帧有 MOUSEMOTION，鼠标静止即停；
  - 焦点导航与 edgescroll 无耦合（导航靠 §1 候选池）。
- ⚠️[UNCERTAIN] `Render.NO_MOUSE_FOCUS` 具体值：源码里只见调用侧 `[SDK:renpy/display/viewport.py:296, 733]`，`Render` 类是 C 编译件，本机 SDK 无 py 源可读——按名字与用法推：**鼠标事件不把它算作命中目标**（否则 mouse_handler 会一直落在 viewport 自己身上）。施工上把它当"给键盘导航看的占位"用即可。

---

## § 8. rpytest 的点击定位与"挤不走已可编辑 input 焦点"的机制根因

- testcase 的 `click "文本"` 与 `click id "..."` 都走 `renpy.test.testfocus.find_focus(pattern, raw)` 或按 id 找 `Focus` 对象，再交给 `find_position(f, position)` 出一个屏幕坐标；最后由 `testmouse.click_mouse(button, x, y)` 发 MOUSEMOTION→BUTTONDOWN→BUTTONUP 三段事件。 ✅[SDK:renpy/test/testfocus.py:30-48, 115-197]、
  - [SDK:renpy/test/testmouse.py:87-94] → testcase 点击不是"打到焦点件身上"、是"打到坐标"，坐标算错=点到隔壁。
- 目标坐标算法：`f.x is None`（默认件/无坐标件）时把 f 视作整屏矩形；否则用 f 的 (x,y,w,h)；`posx/posy` 给了就按 `relative_to_absolute(posx, f.w) + f.x`（float 用 `int(posx*(w-1))`，int 直接用），没给就在 f 的矩形内 `random.randrange`；每次得到 (x,y) 后立刻用 `renpy.display.render.focus_at_point(x, y)` 校验拿回来的 focus 是不是**同一 widget 且同一 arg**，
  - 命中才 return；否则重试 `renpy.test.testsettings._test.focus_trials` 次（默认 100，见 `renpy/test/testsettings.py:53`）。 ✅[SDK:renpy/test/testfocus.py:108-197]、
  - [SDK:renpy/test/testsettings.py:53] → "rpytest 点不中"的机制是"在候选矩形里随机 100 次都命中不到同一 focus"——多半因 focus 矩形与 focus_at_point 的返回值口径不同（比如 focus_mask 只算非透明像素，或 subsurface 裁掉了大半），不是"引擎没画"。
- 显示对象不在 focus_list 时：`focus_from_displayable(d)` 遍历 `renpy.display.render.screen_render` 树找 `d in r.render_of`，用累加偏移造一个临时 `Focus(widget=d, arg=None, x, y, w=r.width, h=r.height, screen)` 返回；此时坐标不保证 focus_at_point 认，find_position 会退回 `return f.x, f.y`。
  -  ✅[SDK:renpy/test/testfocus.py:200-236] → 未参与渲染树或零尺寸件用 click 会"打到某个 (x,y) 什么也没发生"；测前先确认件在 focus_list（用 `renpy.get_screen` + inspect）。
- `type "文本"` 走 testkey：`queue_keysym(node, name)` 三分支——① `name in config.keymap` → `renpy.exports.queue_event(name)`（当作键位名重投，与键盘导航同一 keysym 空间）；② `"pad_" in name` → `controller.post_event(control, state, repeat)`（手柄事件）；③ 其他走 `down(node, name) + up(node, name)`（KEYDOWN+KEYUP）。
  - 8.6.2 的 down 不再分 `pygame.key.text_input` 两支：直接 `pygame.event.post(KEYDOWN, unicode=u or "", key=code, scancode=code, mod=mods, repeat=False, test=True)`，`up` 同样发 `test=True` 事件。
    ✅[SDK:renpy/test/testkey.py:260-333] → testcase 打字母是“往 pygame 队列塞带 test 标记的 KEYDOWN/KEYUP”，Input 是否响应只看 §4 那条 `editable` 门，跟焦点没关系。
- "挤不走已可编辑 input 焦点"的成因链：① 界面弹出 → `before_interact` 按 §1 挑 default 最大者（通常是第一个 Input，因为 `input` style 无 keyboard_focus=False 覆盖，且屏里第一个候选）→ set_focused。② 第 2 个 Input 的 `focus=` 未设或 `full_focus_name` 与第 1 个撞名，`before_interact` 里 `find_focusable` 按遍历顺序发 serial=1，
  - 两者 `(name, serial)` 若同名则第 2 个 serial=2，`current.full_focus_name` 已定为 `(name, 1)`——第 2 次渲染同名字段仍映射到 serial=1 上（`replaced_by[id(f)]=f` 只更新对象不换名）。
  -  ✅[SDK:renpy/display/focus.py:446-465] ③ testcase `click id "..."` 打到第 2 个 Input 的中心坐标 → `mouse_handler` 走 `focus_at_point(x,y)` → 返回第 2 个 Input 的 focus 对象 → `change_focus(new_focus)`；但**Input 无 override `focus`/`unfocus`**（继承 `Text` → `Displayable.focus` 只做 `set_style_prefix(hover_)`），
  - 既不触发任何 `enable`、也不改 `editable`；④ 事件回到 root_widget.event 广播 KEYDOWN，第 1 个 Input `editable=True` 与第 2 个 `editable=True` **都收**——但 `Container.event` 倒序上层优先，谁在树里更靠后（后 add）谁先吃到。第 1 个 Input 若在树里更靠后 → 它先吃 → 打字全进第 1 个框。 ✅[SDK:renpy/display/layout.py:260-277]、
  - [SDK:renpy/display/behavior.py:1715-1720] → 修法两条：① 给第 2 个 Input 显式 `focus="slot2"` 并给第 1 个 Input 加 `unfocus` 时把 editable 关掉（走 InputValue）；② 测第 2 个框用 API 级 `VariableInputValue.set_text()` 绕过事件树（既有卡 `techniques/qa--rpytest挤不走已可编辑input焦点-多框界面只能测自动聚焦的第一个.md` 就是这条）。
- `move_mouse` 只有当新旧 mouse_pos 不同时才 post MOUSEMOTION；`press_mouse/release_mouse` 直接 post DOWN/UP（button 1/2/3），滚轮用 button 4/5 循环 post DOWN+UP。 ✅[SDK:renpy/test/testmouse.py:46-107] → testcase 里"鼠标扫过某件应该 hover"靠 `move_mouse` 触发，但若同一 pos 已在则不发——用 `pause 0.01` 或先挪开再挪回强制 hover 事件。
- `mouse_pos` 全局覆盖：`renpy.test.testmouse.get_mouse_pos(x, y)` 在 core.py:3156 被调，测试模式下所有鼠标事件的 (x,y) 都用 `mouse_pos` 替代真实值。 ✅[SDK:renpy/test/testmouse.py:24-39]、[SDK:renpy/display/core.py:3580] → 测试结束后必须 `reset()` 清 mouse_pos，否则后续手动跑真实鼠标也失灵。

---

## § 9. `_layout` 导航件与本文焦点侧的边界（与 L-LAYOUT 互补）

- `_layout/*.rpym`（navigation 件、nvl、choice、input 屏等）归 L-LAYOUT；本文只声明**焦点侧**的接线点：件是否进候选池 = `focusable` 属性；件能否被方向键选中 = `style.keyboard_focus`；件的 default = `default`/`default_focus` 参数；件的身份 = `focus_name`。 ✅ → 布局改 z-order/margin 不改焦点候选，改顺序与 default 才改。
- `imagemap_common.rpym / imagemap_navigation.rpym` 里 `focus_mask=True` 是**图像 alpha 通道决定命中**的写法。 ✅[SDK:renpy/common/_layout/imagemap_common.rpym:105]、[SDK:renpy/common/_layout/imagemap_navigation.rpym:98] → 与 §2 focus_mask 条一致，不规则热区靠像素不靠矩形。
- `00themes.rpy:728` 与 `00compat.rpy:160` 里 `s.focus_mask = True` 是主题/兼容层给 drag 与某些件加的像素命中开关。 ✅ → 自定义 theme 时若不想 drag 件透明像素也能点，照这两行加 `focus_mask = True`。

---

## § 10. 静默坑清单（写法看着对但焦点行为不符预期）

- 以为"Tab 切焦点"：默认 Tab=`toggle_skip`，`focus_ordered` 只在 self_voicing 下才走方向键；想让 Tab 切焦点要在 `config.keymap['focus_right']` 里追加 `'K_TAB'`。 ✅[SDK:renpy/common/00keymap.rpy:75-78, 400] → 从 Web 惯性搬过来的第一坑。
- 给 Input 加了 `focusable=False`：`focusable` 只影响候选池（进不进 focus_list），不影响 `Container.event` 下发；KEYDOWN 仍到 Input，`editable=True` 就吃。 ✅[SDK:renpy/display/displayable.py:358-364]、[SDK:renpy/display/layout.py:260-277] → 屏蔽 Input 响应必须 `editable=False`（或 `renpy.config.disable_input=True` 整条关）。
- 用 `hide` 一个 `modal True` 屏后期望焦点"回原位"：`ScreenDisplayable.find_focusable` 在 hiding 阶段 `not hiding` 判据生效，本帧不再 mark_modal，`modal_generation` 归 0，前一代候选全部回来；但 `current.full_focus_name` 若已被新屏占掉，`before_interact` 匹配失败 → current=None → 落 default 最大者。 ✅[SDK:renpy/display/screen.py:524-536]、
  - [SDK:renpy/display/focus.py:528-542] → 想精确回填要在 hide 前 `renpy.set_focus(...)` 或用 `focus=` 让新旧屏共用一个 name。
- viewport 用 `draggable=True` 但没 `arrowkeys=True`：`focusable = draggable or arrowkeys` 真、候选池里有它，但 `key_handler` 走 `focus_nearest` 时 `f.arg is None` 判据下 viewport 那个 NO_MOUSE_FOCUS 会被 focus_ordered 过滤（`arg is not None` 跳），只在 focus_nearest 里当候选，导航语义奇怪。 ✅[SDK:renpy/display/viewport.py:153]、
  - [SDK:renpy/display/focus.py:922-923] → 想纯键盘滚 viewport 只写 `arrowkeys=True` 或 `mousewheel=True`；两者并存时给内层按钮 `keyboard_focus=True` 让方向键优先切焦、边界让位再滚（见 §7）。
- viewport 里放"很多 button"想靠方向键导航到不可见项：`focus_list` 只含 subsurface 可见部分；不可见项不在候选，`focus_nearest` 找不到；`focus_ordered` 也走不到——只能先滚到可见才聚焦。 ✅[SDK:renpy/display/viewport.py:293] → 无障碍长列表要"焦点自动跟随滚到可见"须自建：在 `focus_ordered` 前用 `yadjustment.change` 手动滚到位。 ⚠️ 官方 `_layout` 里是否已有此机制未逐件核对，归 L-LAYOUT 补。
- `set_grab(self)` 后忘了在 `viewport_drag_end` 或类似事件里 `set_grab(None)`：`change_focus` 起手 `if grab: return` 直接屏蔽一切导航。 ✅[SDK:renpy/display/focus.py:595-596, 680-681] → 自定义可拖拽件必须成对写 grab/release；抓 grab 未放=焦点冻死。
- `renpy.input()` 的屏里给 input 加了 `id` 但改了屏名：屏通路的投递目标标识是屏名 `input`（详见既有卡 [SDK:renpy/exports/inputexports.py]），改屏名整包参数落空、`length/default/mask/multiline` 静默失效。 ✅ → 参见 `techniques/gui--覆盖官方input屏必须留-id-input-否则length与default静默失效-常驻输入框接管焦点靠button参数只在悬停期生效.md`。
- 自定义 `find_focusable` 忘记调 `super().find_focusable(callback, focus_name)`：整棵子树不进候选池，鼠标点得进但键盘到不了、`before_interact` 里 current 也找不到匹配。 ✅[SDK:renpy/display/displayable.py:358-370] → 参考 DismissBehavior 与 ScreenDisplayable 的写法：只加 `mark_modal()` 分支，转发子树照旧。
- `renpy.display.focus.override` 只在**下一帧 before_interact** 消费一次然后清零；不要指望"设 override 立刻改焦点"。 ✅[SDK:renpy/display/focus.py:200, 509-516] → 想立刻改焦点用 `renpy.set_focus(d)` 或 `focus.force_focus(d)`；override 是给"交互重启后应用一次"的语义。 ⚠️[UNCERTAIN] `renpy.set_focus` 具体 API 名本机版是否如此未正面核对，
  - 施工前用 `renpy.exports` 通道现查（本队领地外，不代查）。
- `capture_focus("tooltip")` 是 tooltip 自动捕获专用 name；自定义 name 不会被 save 保存（源码注释"Captured focuses are not saved when the game is saved"）。 ✅[SDK:renpy/display/focus.py:39-63] → 做"跨存档记住焦点位置"要另建 store 变量，别抱 focus_storage。

---

## § 11. 术语与相关卡索引

- 现象卡：`techniques/gui--覆盖官方input屏必须留-id-input-否则length与default静默失效-常驻输入框接管焦点靠button参数只在悬停期生效.md`（本库 §4 补其机制）。
- 现象卡：`techniques/qa--rpytest挤不走已可编辑input焦点-多框界面只能测自动聚焦的第一个.md`（本库 §8 补其成因）。
- 姊妹节：`skills/renpy-ui/references/screen-language.md`、`styles-gui.md`（style 属性与 `keyboard_focus` 归属）。
- 官方文档：`[DOC:keymap.html]`（config.keymap 全表与 dismiss/focus_*/input_*）、`[DOC:gesture.html]`（config.gestures 与识别阈值）、`[DOC:mouse.html]`（鼠标光标与 MouseDisplayable，非焦点）、`[DOC:testcases.html]`（testcase 语法，click/type/screenshot）。

---

**交回声明**：本文所有源码锚均按本机 8.5 SDK 行号，并行期未启引擎，行为级结论一律 ⚠️/❓；`cache_fraction` 与 `config.keyboard` 两个任务单指定的名字本机四通道零命中，已按 §0/§2 诚实标注臆造/过时；`Render.NO_MOUSE_FOCUS` 与 `focus_at_point` 内部属 C 层，只按调用点用法推。
