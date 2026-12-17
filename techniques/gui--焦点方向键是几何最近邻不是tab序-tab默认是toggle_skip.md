# 焦点方向键是几何最近邻不是 Tab 序；Tab 默认是 toggle_skip，Web 惯性搬过来必踩

## 适用场景
- 桌面/手柄项目要做"键盘可达"的界面（设置面板、存档屏、商店列表），或已有界面"按 Tab 无反应按方向键乱跳"要弄清成因。
- 无障碍（self-voicing 打开）场景要预判"方向键语义会退化为上/下一个"，与桌面导航不是同一手感。
- 不适用：只用鼠标点击的界面；只用 `renpy.input()` 打字（那走 §4 那条 editable 门，与方向键导航无关，见 `skills/renpy-ui/references/focus-navigation-input.md`）。

## 做法
1. **认清默认键位**：`config.keymap` 里 `focus_left/right/up/down` = `['anyrepeat_K_LEFT/RIGHT/UP/DOWN', 'anyrepeat_KP_*']`（**没有 Tab**）；Tab 绑的是 `toggle_skip = ['K_TAB']`（切快进）。想让 Tab 切焦点自己 `config.keymap['focus_right'].append('K_TAB')`。
2. **认清导航算法**：非 self_voicing 下 `key_handler` 走 `focus_nearest(...)` 按几何线段距离挑候选，判据是"严格在右/左/上/下"（例 `old[0]+old[2] <= new[0]`），距离带 `focus_crossrange_penalty` 权重；self_voicing 打开时走 `focus_ordered(±1)` 按 `find_focusable` DFS 顺序 ±1。
3. **候选池三筛**：`focus_list` 里能进方向键判定的必须同时满足 ① `f.x is not None`（有渲染坐标）、② `f.arg is None`（不是子部件，focus_ordered 才收）、③ `f.widget.style.keyboard_focus` 真（`Viewport` 的 `NO_MOUSE_FOCUS` 焦点占位走 arg=特殊值，只在 focus_nearest 里当候选，focus_ordered 会跳过）。
4. **无焦点兜底**：`focus_extreme(xmul,ymul,wmul,hmul)` 按加权极值挑初始焦点（focus_right 传 `xmul=-1` 挑最左、focus_left 传 `xmul=1,wmul=1` 挑最右+宽的、focus_up 传 `ymul=1,hmul=1` 挑最下+高的、focus_down 传 `ymul=-1` 挑最上）——这就是"第一次按方向键落到哪"的判据。
5. **让某件键盘不可达**：给它 `style keyboard_focus False`（如装饰性 hover 面板），`focus_extreme/nearest/ordered` 都会 continue 跳过；`check_keyboard_focus()` 保证焦点不会卡在这种件上出不去。
6. **跨列错位布局调通**：`config.focus_crossrange_penalty`（本机实跑默认 **1024**，2026-10-10 沙盒探针 P3 读数；旧稿写"约 10"属凭记忆错数）控制"跨列容忍度"——越大越不肯横跳远列；VPGrid/多列商店通常 3~6 手感更好。 ⚠️ 具体数值未实机调，凭"distance² 里乘这个 fudge"推。

## 出处
- 源码：`[SDK:renpy/common/00keymap.rpy:75-78, 119]`（focus_* 键位 + Tab=toggle_skip）、`[SDK:renpy/display/focus.py:714-732]`（focus_extreme）、`[SDK:renpy/display/focus.py:799-895]`（focus_nearest）、`[SDK:renpy/display/focus.py:900-950]`（focus_ordered）、`[SDK:renpy/display/focus.py:953-1034]`（key_handler self_voicing 分岔）、`[SDK:renpy/display/focus.py:735-745]`（check_keyboard_focus）、`[SDK:renpy/display/viewport.py:96, 153, 296]`（Viewport 的 keyboard_focus 联动与 NO_MOUSE_FOCUS 占位）。
- 官方文档：`[DOC:keymap.html]`（config.keymap 全表）、`[DOC:style_properties.html]`（keyboard_focus）。
- 姊妹节：`skills/renpy-ui/references/focus-navigation-input.md` §3 与 §10 有全景。
- 版权声明：本卡内容全部一手读自本机 8.5 SDK 源码，无第三方搬运。

## 验证状态
- ✅ 一手（本机 8.5 SDK 源码）：Tab 默认不在 focus_* 键位中，`toggle_skip = ['K_TAB']`；focus_left/right/up/down 绑方向键与小键盘方向；focus_nearest/focus_ordered/focus_extreme 三函数与 self_voicing 分岔；keyboard_focus 与 arg 过滤三筛。
- ❓ 未证实（并行期禁跑引擎）：跨列错位布局实际手感、focus_crossrange_penalty 具体数值调参、无障碍模式下手柄 DPAD 顺序导航与鼠标扫过同时并存时的取舍。
- ⚠️ 存疑：`Viewport.NO_MOUSE_FOCUS` 具体值语义（C 编译件），只按调用点用法推。

## 反例
- 拿 Web/Windows 控件的"Tab 切焦点"惯性直接搬 Ren'Py：按 Tab 只会开快进，用户以为"界面卡住"。修法：显式改 `config.keymap`。
- 用 `focusable=False` 屏蔽键盘导航：`focusable` 只影响候选池，KEYDOWN 事件仍会经 `Container.event` 下发到件；要屏蔽键盘导航必须 `style keyboard_focus False`（不影响鼠标命中）。
- 把 vpgrid 长列表指望"方向键能穿过到不可见项"：见同批卡 `techniques/gui--viewport-滚动裁剪焦点-subsurface-focus-true-长列表滚出可见区即点不到也导航不到.md`。
- self_voicing 打开后按"上下左右"的直觉做教学：实际语义退化为"上一件/下一件"，左右键与上下键等价。

## 升级条件
- 沙盒三跑：① 桌面用键盘走完存档屏 + 设置屏 + 商店屏，登记 focus_extreme 兜底实际落点；② self_voicing 打开时同一界面走一遍，对比 focus_ordered 序；③ `config.focus_crossrange_penalty` 三档（3/10/30）在 VPGrid 双列布局上按方向键的落点差异。
- 若官方后续把 Tab 加进 focus_* 默认键位（历史上有讨论），本卡第 1 条改为"看版"。
- 攒够"键盘导航 + 触摸焦点 + 手柄映射"多条时，与 `skills/renpy-ui/references/focus-navigation-input.md` §3/§5/§6 合并成一组。
