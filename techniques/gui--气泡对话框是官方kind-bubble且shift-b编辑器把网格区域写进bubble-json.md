# 气泡对话框是官方 kind=bubble：Shift+B 编辑器把每个角色的网格区域写进 bubble.json

## 适用场景

- 想要漫画式气泡/短信气泡，而不是底部通栏对话框；气泡尾要指向说话角色。
- 不想自己写"跟随立绘位置/自动避让/多角色同屏"的定位系统。
- 需要让美术/策划自己在游戏里拖位置，而不是改代码里的坐标。

不适用：需要像素级自由定位、复杂跟随动画、气泡与 UI 强耦合的场景——官方编辑器按**网格**定位，精度与自由度都有上限。

## 做法

1. **定义气泡角色**：`define e = Character(None, image="eileen", kind=bubble)`。
   - `image` 是**必需的 image tag**，气泡尾靠它找说话人；名字可以省略（`None`），因为尾指向已经说明了是谁。
   - 同一个 tag 的角色共享一组气泡属性。

2. **正常写 say 语句**：`e "台词"`。引擎会走气泡屏，不再走普通 say 窗。

3. **位置用 Shift+B 编辑器调**：游戏内按 Shift+B（`bubble_editor` 键位含 `shift_K_b` 与 `alt_K_b`）打开气泡编辑器；每个有气泡的角色有两个按钮：
   - **area**：在网格上拖出气泡可占的区域；
   - **properties**：在预设属性组之间切换（默认气泡的这组属性控制**气泡尾的位置**）。

4. **位置与属性持久化在 `game/bubble.json`**：`bubble.db_filename` 默认 `"bubble.json"`，是**开发期编辑器数据库**，不是玩家存档。改完后随工程走，打包会带上。

5. **代码侧可调**：
   - `bubble.default_area = (15, 1, 8, 5)`：没指定区域时的默认网格 `(x, y, w, h)`；
   - `bubble.expand_area`：按 tag 控制扩展方向；
   - `bubble.properties`：按属性组名映射到具体属性字典，最终传给 `bubble` 屏；
   - `bubble.tag_properties`：按 image tag 存属性；
   - `bubble.current_dialogue`：当前正在显示的气泡对话列表。
   - 属性里以 `window_` 开头的会去掉前缀，传给 bubble 屏里 `id "window"` 的那个 displayable。

6. **与窗口自动隐藏的关系**：`config.window_auto_hide` 默认已含 `say-bubble`，所以气泡对话不会像普通 say 那样把底部窗口一起带出来。

## 出处

- `[DOC:bubble.html]` — 角色定义、Shift+B 编辑器、`bubble.json`、`bubble.properties`、`default_area`、`expand_area`。
- `[SDK:renpy/common/00speechbubble.rpy:24]` — `bubble.tag_properties`。
- `[SDK:renpy/common/00speechbubble.rpy:28]` — `bubble.current_dialogue`。
- `[SDK:renpy/common/00speechbubble.rpy:42]` — `bubble.db_filename = "bubble.json"`。
- `[SDK:renpy/common/00keymap.rpy:56]` — `bubble_editor` 键位。
- `[SDK:renpy/common/000window.rpy:35]` — `config.window_auto_hide` 含 `"say-bubble"`。
- B站线索（只当选题）：推倒魔理沙「适合 Renpy 体质的气泡对话框」`BV17tyGYEE44`。

## 验证状态

- ✅ **文档一手**：角色定义、编辑器、`bubble.json`、属性组逐字读自 8.5.3 `doc/bubble.html`。
- ✅ **源码一手**：`tag_properties` / `current_dialogue` / `db_filename` / 键位 / `window_auto_hide` 均在位。
- ✅ **静态 lint**：探针里 `Character(None, image="bili_bubble_bg", kind=bubble)` + 一句气泡 say，8.5.3 lint 通过。
- ⚠️ **未实机**：没有按 Shift+B 实际拖过区域，也没验证 `bubble.json` 在打包/多语言切换后的行为。

## 反例

- **忘了给 `image` tag**：`kind=bubble` 但角色没有 image，气泡尾找不到说话人；官方文档把 `image` 写成必需项，不是可选项。
- **以为 `bubble.json` 是玩家数据**：它是开发期编辑器数据库；玩家侧解锁/偏好不要写这里，写 `persistent` 或普通存档。
- **把气泡当像素级定位**：编辑器是**网格**（`default_area` 是网格元组），不是任意像素；要求像素级时另写屏，不要硬改 `bubble.json` 手填小数。
- **多角色同屏气泡重叠**：官方解决的是"每个角色一块区域 + 尾指向"，不是自动避让；角色多时仍要人工在编辑器里分区。
- **翻译/换字体后不重调**：气泡区域是按文本排版估的，换成更长语种或更大字号会溢出；切语言后要重新过一遍编辑器。
- **和普通 say 窗混用时**：同一角色不要一会儿 `kind=bubble` 一会儿普通 Character；两种渲染路径的窗口自动隐藏行为不同。

## 升级条件

- 在沙盒里真的拖一次 Shift+B、打包后回读 `bubble.json`、再做一次中/英切换截图，确认气泡不溢出后，本卡并入 `skills/renpy-ui` 的 references，新增「特殊对话渲染：bubble / NVL / multiple」一节。
- 若项目需要"气泡跟随立绘移动"或"多气泡自动避让"，另起一张卡，明确它超出官方编辑器能力、需要自建屏。
