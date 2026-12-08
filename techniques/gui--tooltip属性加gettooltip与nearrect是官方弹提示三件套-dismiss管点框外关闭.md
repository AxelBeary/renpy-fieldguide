# tooltip 属性 + GetTooltip + NearRect 是官方弹提示三件套，dismiss 管点框外关闭

## 适用场景

- 按钮/图标的悬停提示，要跟着焦点走、能自动翻到上方/下方。
- 下拉菜单、pulldown、弹出式提示，需要"点外面就关"。
- 不想自己写"全屏透明按钮 + 坐标计算"的弹层。

不适用：触屏/手柄为主的交互——tooltip 依赖悬停焦点，触摸端没有 hover；改用点按展开。

## 做法

1. **给控件挂 tooltip**：

   ```renpy
   textbutton "North":
       action Return("n")
       tooltip "To meet a polar bear."
   ```

   `tooltip` 属性在任意 displayable 上可用；获得焦点时值可被 `GetTooltip()` 读到。

2. **屏里读当前 tooltip**：

   ```renpy
   $ tip = GetTooltip()
   if tip:
       text "[tip]"
   ```

   `GetTooltip()` 返回当前焦点 displayable 的 tooltip 值，没有则 None。

3. **弹出式提示用 `NearRect`**：

   ```renpy
   $ tip = GetTooltip()
   if tip:
       nearrect:
           focus "tooltip"
           prefer_top True
           frame:
               text "[tip]"
   ```

   - `focus "tooltip"` 是特殊焦点名，指向"最后设置 tooltip 的那个焦点"的位置；
   - `prefer_top True` 优先放在上方，放不下自动翻到下方；
   - `nearrect` 必须是屏里**最后显示**的东西（官方示例强调这一点）。

4. **点框外关闭用 `dismiss`**：

   ```renpy
   screen popup():
       frame:
           align (0.5, 0.5)
           text "Popup"
       dismiss:
           action Hide("popup")
   ```

   `dismiss` 在没有其他 displayable 获得焦点时获得焦点，被激活时跑 action；典型用法是垫在模态框后面，点外面关闭。

5. **版本**：`dismiss` 与 `NearRect` 是 Ren'Py 8.0 新增（变更日志「Dismiss, Nearrect, and Focus Rectangles」）；8.0+ 可直接用。

## 出处

- `[DOC:screens.html]` — `tooltip` 属性、`dismiss` 语句、`NearRect` 的说明。
- `[DOC:screen_actions.html]` — Tooltips 一节：`GetTooltip()`、`NearRect(focus="tooltip")`、`prefer_top`。
- `[SDK:renpy/common/00action_other.rpy:369]` — `class Tooltip(object)`。
- `[DOC:changelog.html]` — 「Dismiss, Nearrect, and Focus Rectangles」挂在 8.0.0。
- B站线索（只当选题）：黑凤梨「RenPy 8 新功能展示｜更简单的工具提示和下拉菜单」`BV1Z84y1z7q4`。

## 验证状态

- ✅ **文档一手**：`tooltip` / `GetTooltip` / `NearRect` / `dismiss` 的语义与示例逐字读自 8.5.3 文档。
- ✅ **源码一手**：`Tooltip` 类在 `00action_other.rpy`。
- ✅ **静态 lint**：探针里 `tooltip` 属性 + `GetTooltip()` + `nearrect` + `dismiss` 屏，8.5.3 lint 通过。
- ⚠️ **未实机**：没有悬停验证 tooltip 跟随、没有验证 NearRect 的上下翻转、没有验证 dismiss 与 modal 的交互。

## 反例

- **tooltip 值不支持相等比较**：官方明确警告"Objects passed to tooltip must support equality. If equality is not supported, an infinite loop may occur."——别传自定义对象，传字符串/元组。
- **NearRect 不是屏里最后一个**：它靠"最后焦点"定位，后面再显示别的焦点会抢走位置；官方示例把它放最后。
- **把 `dismiss` 当模态**：`dismiss` 是"无其他焦点时才获得焦点"，不是 modal；要拦截所有输入用 `modal True` 的 frame。
- **tooltip 在触摸端当主交互**：没有 hover，提示不会出现；移动端另做点按说明。
- **`GetTooltip()` 在屏外调用**：它读的是当前焦点链；在没有交互/没有焦点时返回 None，不是"上一次的提示"。
- **`NearRect` 的 `focus` 写成具体控件名**：特殊名是 `"tooltip"`，不是任意焦点名；写错会定位不到。
- **忘记 `prefer_top`**：默认方向可能朝下，靠近屏幕底部时会被裁；显式 `prefer_top True` 让它在放不下时翻转。

## 升级条件

- 在沙盒里做一个四向按钮 + 一个下拉菜单，验证 tooltip 跟随、NearRect 上下翻转、dismiss 点外关闭后，本卡并入 `skills/renpy-ui` 的 references，新增「提示与弹层」一节。
- 若项目要做"富文本/带图 tooltip"，另起一张卡，说明它超出字符串 tooltip、要自定义 NearRect 内容。
