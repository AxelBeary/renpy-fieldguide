# rpytest 的 click 靠 `focus_at_point` 在候选矩形里随机试 100 次不中即抛 "Could not locate the displayable"

## 适用场景
- testcase 里 `click "文本"` / `click id "..."` **偶发失败**（同一次跑通、下一次崩），或稳定报 "Could not locate the displayable"。
- 界面刚 show 就有 click 语句，怀疑渲染还没落到 focus_list。
- 按钮 `focus_mask=True`（异形/透明像素）或塞在 viewport 里被裁剪，click 命中不到。
- 不适用：`type "..."` 与 `keysym`（走 testkey，与坐标无关）；`screenshot` 断言（另一条通路）。

## 做法
1. **认清调用链**：testcase 的 `click` → `renpy.test.testfocus.find_focus(pattern, raw)`（按 alt/TTS 文本找最短命中的 Focus）或按 `id` 直接找 → `find_position(f, position)` 出一个屏幕坐标 → `renpy.test.testmouse.click_mouse(button, x, y)` 发 MOUSEMOTION → MOUSEDOWN → MOUSEUP。
2. **坐标算法**：`f.x is None`（默认件/无坐标件）时把 f 视作整屏 `(0,0,screen_width,screen_height)`；否则用 f 的 `(x,y,w,h)`。给了 `posx/posy`：float 用 `int(pos*(w-1)) + f.x`、int 直接 `pos + f.x`；没给就在矩形内 `random.randrange(f.x, f.x+f.w)`。
3. **试错回路**：每次拿到 `(x, y)` 立刻 `renpy.display.render.focus_at_point(x, y)` 校验返回的 Focus **widget 与 arg 都等于目标**才算命中；不中就重来，最多 `_test.focus_trials` 次（默认 100，见 `testsettings.py` 的 `focus_trials: int = 100`），仍不中：若目标是 Displayable 就退回 `return f.x, f.y`（打坐标但不保证命中），否则 raise `"Could not locate the displayable."`。
4. **候选池口径不同=试不中**：`Focus.x/y/w/h` 是渲染层 add_focus 记录的**矩形**，`focus_at_point` 反查的是**像素级命中**——两条口径不一致就出现"随机 100 次都没落到同一 widget"，典型成因：① `focus_mask=True` 让透明像素不算命中（异形按钮）；② viewport 的 `subsurface(..., focus=True)` 把大半矩形裁掉（详见姊妹卡 `techniques/gui--viewport-滚动裁剪焦点-subsurface-focus-true-长列表滚出可见区即点不到也导航不到.md`）；③ Button 的 `focus_rect` 与视觉框不一致；④ 多个件在同坐标叠着（`focus_at_point` 返回上层那个，与目标件 widget 不同）。
5. **不在 focus_list 的兜底**：`focus_from_displayable(d)` 遍历 `renpy.display.render.screen_render` 树找 `d in r.render_of`，累加偏移造一个**临时** `Focus(widget=d, arg=None, x, y, w=r.width, h=r.height, screen)`；此时 `find_position` 的试错几乎必失败（arg=None 与真实 arg 不匹配），最后走 `return f.x, f.y` 兜底——**测到了坐标但没测到焦点**，click 可能什么都没打到。
6. **可动旋钮**：`renpy.test.testsettings._test.focus_trials = 300`（在 testcommon 或 testcase 前置代码里改）能治偶发失败，但**只是掩盖问题不是修问题**——真正原因多半在第 4 条。用 `-alt` 与 `focus_from_displayable` 打日志才找得到根。

## 出处
- 源码：`[SDK:renpy/test/testfocus.py:30-48]`（find_focus）、`[SDK:renpy/test/testfocus.py:108-197]`（find_position 主体 + 试错循环 + 兜底 return）、`[SDK:renpy/test/testfocus.py:200-236]`（focus_from_displayable 造临时 Focus）、`[SDK:renpy/test/testsettings.py:53]`（`focus_trials: int = 100`）、`[SDK:renpy/test/testmouse.py:46-107]`（move/press/release/click 三段）、`[SDK:renpy/display/focus.py:690]`（mouse_handler 也用 focus_at_point，同源）。
- 官方文档：`[DOC:testcases.html]`（click/type/screenshot 语法与示例，未讲 focus_trials）——本卡是补漏。
- 姊妹卡：`techniques/qa--rpytest挤不走已可编辑input焦点-多框界面只能测自动聚焦的第一个.md`（焦点/输入通路另一坑）；本卡管**坐标命中**，那张管**焦点续接**。
- 姊妹节：`skills/renpy-ui/references/focus-navigation-input.md` §8 全景。
- 版权：一手读本机 8.5 SDK 源码，无第三方搬运。

## 验证状态
- ✅ 一手（本机 8.5 SDK 源码）：find_position 完整试错循环；focus_trials 默认 100；Displayable 兜底路径 `return f.x, f.y`；raise 文案 `"Could not locate the displayable."`；click_mouse 的三段 post；focus_from_displayable 造临时 Focus 的字段。
- ❓ 未证实（并行期禁跑引擎）：4 类"坐标 vs 像素命中口径不一致"的实际抛错率、focus_trials 调到 300 的通过率变化、`show` 后立刻 `click` 是否命中未渲染完的 focus_list（时序坑，见姊妹卡 `techniques/qa--rpytest时序三坑-*`）。
- ⚠️ 存疑：`arg=None` 与真实 `arg` 不匹配是否是试错失败主因之一——`focus_at_point` 返回的 arg 语义（子部件标识）本机版无 py 源，只按调用点用法推。

## 反例
- 见 click 抛 "Could not locate the displayable" 就断言"屏里没这个件"：更可能是 focus_mask 或 viewport 裁导致候选池有矩形但像素命中不到；先用 `renpy.get_screen(...)` 与 `renpy.display.focus.focus_list` 现场打印，别删件。
- 把 `focus_trials` 无脑调到 1000 掩盖问题：随机撒点始终撒不到透明像素就是撒不到；正解是**换坐标或用 id**。
- `type "文本"` 失败找本卡的锅：type 走 testkey.queue_keysym 与坐标无关；见 focus-navigation-input.md §8 第 4 条。
- 只看 screenshot 通过就当 click 通过：click 可能落到某件矩形边缘但没触发 action（`focus_mask` 判透明），screenshot 与 click 判定不同源。

## 升级条件
- 沙盒三跑：① 异形 focus_mask=True 的按钮在 testcase 里跑 50 次，登记试错命中率；② viewport 半遮挡的按钮 click 是否稳定命中；③ `focus_trials` 100 / 300 / 1000 三档在同一界面下的通过率差异。
- 攒够 rpytest 相关多条（时序、焦点续接、坐标命中、screenshot）时，合并成一组 `qa--rpytest-*` 卡或并进某技能的"自动化测试"库房节（与姊妹卡的升级条件同步）。
- 若官方把 focus_trials 提到 config 层，本卡做法 6 改为指针。
