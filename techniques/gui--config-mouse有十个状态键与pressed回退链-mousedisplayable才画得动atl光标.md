# config.mouse 有十个状态键与 pressed_ 回退链，MouseDisplayable 才画得动 ATL 光标

## 适用场景

- 自定义鼠标指针：默认、悬停按钮、按下、菜单、过场、输入等不同状态用不同图。
- 要做"点击继续"的手型/闪光光标，或按钮悬停时换成特殊指针。
- 硬件光标不够用（要 ATL 动画、粒子、shader 光标），需要 displayable 光标。

不适用：触屏/手柄为主的平台——光标系统对触摸无意义，别在这上面花时间。

## 做法

### 甲：硬件光标（`config.mouse`）

1. `config.mouse` 是"光标名 → 帧列表"的字典，每帧是 `(图片文件, x, y)`：

   ```renpy
   define config.mouse = {}
   define config.mouse["default"] = [("gui/arrow.png", 0, 0)]
   define config.mouse["button"] = [("gui/arrow_button.png", 0, 0)]
   define config.mouse["pressed_button"] = [("gui/arrow_button_pressed.png", 0, 0)]
   ```

2. **十个状态键**：`default`、`say`、`with`、`menu`、`prompt`、`imagemap`、`button`、`pause`、`mainmenu`、`gamemenu`。每个都可加 `pressed_` 前缀（如 `pressed_button`）；没有具体 pressed 时回退 `pressed_default`，再回退非按下同名，最后 `default`。

3. **多帧按 20 fps 播放**；只有图像或偏移变化时才换帧。

4. **硬件光标尺寸有限**：32×32 有保证，64×64 多数平台可用；再大就要用 displayable 光标。

### 乙：Displayable 光标（`config.mouse_displayable`）

5. `config.mouse_displayable = MouseDisplayable("gui/arrow.png", 0, 0).add("spin", "mouse spin", 9.9, 9.9)`。
   - `MouseDisplayable(cursor, x=0, y=0)`：`cursor` 是任意 displayable；`None` 表示用系统光标；`x,y` 是热点。
   - `.add(name, cursor, x, y)`：再注册一个命名光标，供 `mouse` 属性/状态切换。
   - `cursor` 可以是 ATL 动画（旋转、缩放、闪烁），这是硬件光标做不到的。

### 丙：按控件/界面切光标

6. button/bar 等控件有 `mouse` 属性，值就是 `config.mouse`/`MouseDisplayable` 里的名字：

   ```renpy
   textbutton "开始" action Start() mouse "button"
   ```

7. **选择优先级**（`renpy/display/core.py:1771` 的 `get_mouse_names`）：
   **当前焦点 displayable 的 mouse → interface 级 mouse → `store.default_mouse` → `"default"`**；鼠标按下时对每个候选名先试 `pressed_<name>`。

8. `config.mouse_focus_clickthrough` 控制"点击让窗口获得焦点的那一下是否也传给游戏"；桌面端窗口失焦后第一次点击是否生效与它有关。

## 出处

- `[DOC:mouse.html]` — 两套光标系统、十个状态、`pressed_`、20 fps、硬件尺寸、`MouseDisplayable`、`config.mouse_displayable`。
- `[SDK:renpy/display/core.py:1771]` — `get_mouse_names()` 的优先级与 `pressed_` 展开。
- `[SDK:renpy/display/core.py:1798]` — `get_mouse_name()` 的 pressed 回退（`pressed_default` → 非按下同名 → `default`）。
- `[SDK:renpy/sl2/slproperties.py:172]` — button 的 `mouse` 属性。
- `[SDK:renpy/sl2/slproperties.py:208]` — bar 的 `mouse` 属性。
- `[DOC:config.html]` — `config.mouse_focus_clickthrough`。
- B站线索（只当选题）：林彼丢「定制鼠标光标的悬浮、按下和特殊效果」`BV1VV4y1G7TX`；黑凤梨「在不同界面定义不同的鼠标图案」`BV1Uz421r7Gv`、「点击继续光标的制作」`BV1ru4y1Z7LY`。

## 验证状态

- ✅ **文档一手**：两套系统、十态、`pressed_`、20 fps、硬件尺寸、`MouseDisplayable` API 逐字读自 8.5.3 `doc/mouse.html`。
- ✅ **源码一手**：`get_mouse_names` / `get_mouse_name` 的优先级与回退链、button/bar 的 `mouse` 属性在位。
- ✅ **静态 lint**：探针文件通过 8.5.3 lint（未实际加载光标图）。
- ⚠️ **未实机**：没有真正加载光标图验证 20 fps、没有验证 `pressed_` 回退、没有验证 `MouseDisplayable` 的热点与延迟。

## 反例

- **只写 `pressed_button` 不写 `button`**：按下时能用，松开后没有 `button` 就回退 `default`，悬停态丢失。
- **以为 `pressed_` 一定存在**：没有 `pressed_<name>` 时先找 `pressed_default`，再找非按下同名；都没有才 `default`。
- **硬件光标用大图**：超过 64×64 在部分平台会缩/糊/不显示；大光标走 `MouseDisplayable`。
- **Displayable 光标开三缓冲**：官方提示可能有延迟；对节奏敏感的点击反馈先用硬件光标。
- **多帧硬件光标想"精确逐帧"**：固定 20 fps，不能自定义每帧时长；要精确节奏用 ATL displayable。
- **在不同屏幕里改 `config.mouse`**：它是启动期建的缓存（`cursor_cache`），运行中改字典不一定生效；按状态名/控件 `mouse` 切，不要热改配置。
- **触屏端依赖光标状态**：触摸没有 hover，`say`/`button` 光标不会按预期出现。

## 升级条件

- 在沙盒里放三张光标图，验证"默认/按钮悬停/按下/菜单/过场"五态与 `pressed_` 回退，再做一个 ATL 旋转光标对比延迟后，本卡并入 `skills/renpy-ui` 的 references，新增「鼠标光标」一节。
- 若项目要做"跟随鼠标的粒子/拖尾"，另起一张卡，说明它超出光标系统、要用 `renpy.get_mouse_pos()` + CDD/overlay。
