# Viewport 滚动裁剪焦点：`subsurface(focus=True)` 让滚出可见区的子件既点不到也导航不到

## 适用场景
- 长列表（存档、图鉴、商店、成就墙）用 `viewport` / `vpgrid` 承载按钮，出现"滚到底才能点到最后一项"或"方向键走到列表中段就跳出去"。
- 无障碍/手柄项目想让焦点自动滚到可见（业界叫 scroll-follow-focus）——先要明白**官方默认没做**。
- 想做"半隐藏"或"部分被裁"的按钮还能保持可点——本卡给反向判据。
- 不适用：`Fixed` / `Window` 等非滚动容器（无 subsurface 裁剪）；单纯 z-order 遮挡（走 modal 通路，见 focus-navigation-input.md §4）。

## 做法
1. **认清裁剪点**：`Viewport.render` 三步——① 按 `child_size or (width,height)` 渲染整份 child 到 `surf`；② `rv.blit(surf, (cxo, cyo))` 按 adjustment 偏移贴上去；③ **`rv.subsurface((0,0,width,height), focus=True)`** 把渲染矩形与**焦点矩形一起**裁到 viewport 自身尺寸。子件的 focus 记录只有落在这块可见矩形内的才被上层 `take_focuses()` 拉得起来。
2. **认清候选池**：`renpy.display.focus.focus_list` 每帧由 `take_focuses()` 从渲染层收集，`focus_at_point(x,y)` 也从渲染层反查——两者都吃这份 subsurface 裁剪后的结果。滚出可见区的按钮**根本不在候选池里**，`focus_nearest`/`focus_ordered` 找不到，鼠标 `focus_at_point` 也返回不到。
3. **viewport 自身的键盘占位**：`arrowkeys or draggable` 时 viewport 会给本体 `rv.add_focus(self, Render.NO_MOUSE_FOCUS, 0, 0, width, height)`——一个"键盘能选、鼠标点不到"的占位焦点，让"到底了方向键切焦、没到底方向键滚 viewport"能自然让路（`event` 到边界时 `return None` 放行而不是 raise IgnoreEvent）。
4. **想让焦点跟着滚**（scroll-follow-focus）：**没有官方开关**。三条自实现路径——① `yadjustment.change(...)` 手工把目标件 `y` 算进可见范围（要拿到该件 `renpy.get_screen(...)` 的绝对坐标，或用 `renpy.display.focus.focus_coordinates()` 读焦点矩形；边界钳到 `[0, yadjustment.range]`）；② 把长列表切成"分页 vpgrid"（每页正好一屏），翻页而不是滚动，`find_focusable` 只收当前页；③ 用 `bar` + `yadjustment` 显式控件，焦点走 bar 不走列表。
5. **想让"半出界"的按钮仍可点**：把外层 viewport 的 `mousewheel`/`draggable` 关掉，改用 `Fixed` + 手动 `subsurface` 或不裁；一旦经 `Viewport` 就必然被 `focus=True` 的 subsurface 一起裁。
6. **抓 grab 期间的可见性**：`Viewport.event` 起手 `xoffset=None, yoffset=None`，`grab is not None` 期间 `mouse_handler` 直接 return——**拖到一半时焦点不会跟着鼠标乱跳**；若拖拽中途重建 viewport，`take_focuses` 里 grab 找不到就清零、焦点会跳到 default 最大者。

## 出处
- 源码：`[SDK:renpy/display/viewport.py:276-298]`（render 三步与 NO_MOUSE_FOCUS 占位）、`[SDK:renpy/display/viewport.py:610-735]`（VPGrid 同构）、`[SDK:renpy/display/viewport.py:75, 153]`（`focusable = draggable or arrowkeys`）、`[SDK:renpy/display/viewport.py:320-595]`（event 全流程，含 grab 与边界让路）、`[SDK:renpy/display/viewport.py:187-192]`（`set_style_prefix` 直接 return 不传染子件）、`[SDK:renpy/display/focus.py:344-378]`（take_focuses 从渲染层收候选）、`[SDK:renpy/display/focus.py:690, 799-895]`（focus_at_point / focus_nearest 消费 focus_list）。
- 官方文档：`[DOC:screen_special.html]`（viewport/vpgrid）、`[DOC:conditional.html]` 附近（bar + adjustment）——官方文档只讲用法，**未点出"裁剪同时裁焦点"**，本卡是补漏。
- 姊妹节：`skills/renpy-ui/references/focus-navigation-input.md` §7 全景。
- 版权：全部一手读本机 8.5 SDK 源码，无第三方搬运。

## 验证状态
- ✅ 一手（本机 8.5 SDK 源码）：`subsurface(..., focus=True)` 调用点在 viewport.py:293 与 viewport.py:730（VPGrid.render 同文件）；`focusable = draggable or arrowkeys`；`arrowkeys` 到边界 `return None`；`Render.NO_MOUSE_FOCUS` 作为 `arg` 传给 add_focus；`take_focuses` 消费渲染层焦点记录；`set_style_prefix` 空实现。
- ❓ 未证实（并行期禁跑引擎）：滚到某位置后按方向键的实际是否跳过不可见项、`focus_at_point` 在被裁区域返回 None 的实测手感、scroll-follow-focus 三条自实现路径的沙盒通过率。
- ⚠️ 存疑：`Render.NO_MOUSE_FOCUS` 具体值语义（C 编译件，本机 SDK 无 py 源），只按调用点用法推。

## 反例
- 把 vpgrid 里最后一项按钮"看不到=不存在"当 bug 报给 L-LAYOUT：那本队管不着，是引擎级焦点裁剪。修法在**这条卡做法 4**（自建 scroll-follow-focus）。
- 给"看不见但仍在树里"的按钮 `renpy.set_focus(...)` 或 `override`：`change_focus` 只吃当前 focus_list 里的项，不在的项会静默失败或走 `focus_extreme` 兜底。
- 只关掉 `draggable` 就以为按钮可点：只要走 viewport 就仍被 subsurface 裁，`draggable` 只影响 grab 与事件让路。
- 想靠"扩大 viewport 尺寸把整列表装下"绕开：会破视觉设计；正解是分页或自建 scroll-follow-focus。

## 升级条件
- 沙盒三跑：① 长列表在 viewport 里，`yadjustment.change` 手动滚到某项前后各截 `renpy.display.focus.focus_list` 的 widget 集合，验证"不可见即不在池"；② 三条 scroll-follow-focus 自实现路径在桌面 + 手柄 + 触屏三端的手感；③ 拖拽中途重建 viewport 释放 grab 的实际跳焦位置。
- 若官方后续把 scroll-follow-focus 做成开关（如 `config.viewport_follow_focus`），本卡做法 4 改为指针。
- 与 L-LAYOUT 队 `_layout` 里 navigation 件的布局解剖对接后，把做法 4 的路径 ①（手工 `yadjustment.change`）细化成可抄配方。
