# 多人同时对话用 multiple=N：本质是 say 屏被显示 N 次，不是一张新屏

## 适用场景

- 两个/多个角色**同屏同时说话**、群聊/叠句/合唱式演出。
- 想让多句台词各自有独立的 say 窗样式（不同位置、不同底色），而不是排成一列。
- 需要在 history/回看里仍按多块记录。

不适用：需要每句独立等待玩家点击、或要在句中使用 `{p}` / `{w}` / `extend` 的场景——这些在多块模式下有限制（见反例）。

## 做法

1. **在连续 N 行 say 的同一行末尾加 `(multiple=N)`**：

   ```renpy
   e "第一块。" (multiple=2)
   l "第二块。" (multiple=2)
   ```

   `N` 是这次要合并显示的块数；两行都写 `2` 才是同一组。

2. **理解实现**：引擎把 **say 屏显示 N 次**，每次用不同的 style。style 名会按块号系统性重命名，形如：

   ```text
   block1_multiple2_say_window
   block2_multiple2_say_window
   ```

   公式是 `block<n>_multiple<m>_<stylename>`，`n` 从 1 开始。要在 GUI 里给多块分别改样式，就按这个命名去覆写。

3. **给每块不同外观**：在 `screens.rpy` / 样式表里定义 `block1_multiple2_say_window`、`block2_multiple2_say_window` 等；或者在 say 屏里按 `block` 参数分支（具体可用的屏参数以当前版本 say 屏实现为准，本批未逐项核）。

4. **`multiple` 是 say 语句的参数**，不是新语句；解析在 `renpy/ast.py` 的 say 节点上（`multiple: int | None`）。

## 出处

- `[DOC:multiple.html]` — 语法、实现方式、style 命名、限制清单。
- `[SDK:renpy/ast.py:227]` — `multiple: int | None` 字段。
- `[SDK:renpy/ast.py:1042]` — 从 arguments 求值 `multiple`。
- B站线索（只当选题）：アキナ「多对话框和文本效果演示」`BV1CaC1BgEpX`。

## 验证状态

- ✅ **文档一手**：语法、实现、style 命名、三条限制逐字读自 8.5.3 `doc/multiple.html`。
- ✅ **源码一手**：`ast.py` 的 `multiple` 字段与求值点在位。
- ✅ **静态 lint**：探针里两行 `(multiple=2)`，8.5.3 lint 通过。
- ⚠️ **未实机**：没有起游戏看两块的实际排版、没有验证 history 里记成 1 条还是 N 条、没有验 style 覆写是否真的命中。

## 反例

- **`{p}` / `{w}` 失效**：官方明说多块模式下"让文本暂停"的标签不会正常工作——因为每张屏只显示一次，而这类标签需要屏被多次显示。要停顿就别用 multiple。
- **auto-forward 只对最后一块生效**：最后一块比前面短时会提前自动前进。
- **`extend` 只作用于最后一块**：不要拿它接前一块的句子。
- **N 行必须连续**：中间插了普通 say 或 menu，组就断了。
- **不要把它当"并排布局"**：它是同一个 say 屏的多次显示，位置由各块 style 决定；想左右分栏/气泡式并排，用 `screen` 自己排更直接。
- **别按 block 号写死样式名**：`block1_multiple2_say_window` 只在 `N=2` 时成立；同一工程里还有 `N=3` 时样式名不同，要按公式生成或分别定义。

## 升级条件

- 在沙盒里实跑一组 2 块/3 块对话，截图确认排版，并验证 history 记录粒度后，本卡并入 `skills/renpy-script` 的 references，新增「特殊对话：multiple / bubble / NVL」一节。
- 若项目需要"多角色同时在场的复杂对话 UI"，另起一张卡，说明它超出 multiple 的能力、应走自定义 say 屏。
