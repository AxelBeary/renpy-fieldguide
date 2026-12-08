# Gallery 的 unlock 条件底层就是 seen_image：要按进度解锁用 condition 而不是 unlock

## 适用场景

- 做 CG 鉴赏/画廊/extra：一个按钮挂一张或多张图，按剧情进度解锁。
- 想要"按钮级"与"图片级"两层条件（整组解锁 vs 单张解锁）。
- 想要画廊自带导航、幻灯片、进出转场。

不适用：只想按"这张图显示过没有"自动解锁——`renpy.seen_image()` 更轻；Gallery 的 `unlock` 条件底层也走它，只是多了按钮/图片/条件三层结构。

## 做法

1. **建 Gallery 实例**（通常 init python）：

   ```renpy
   init python:
       g = Gallery()
       g.button("cg01")
       g.image("cg01_a")
       g.image("cg01_b")
       g.condition("persistent.cg01_unlocked")
   ```

2. **API 语义**（8.5.3 源码逐个核过）：
   - `g.button(name)`：建一个按钮组；
   - `g.image(*displayables)`：给当前按钮挂图（一张或多张）；
   - `g.unlock(*images)`：加一条**条件**——"这些图都已被玩家看过"；底层是对每个名字调 `renpy.seen_image()`。它**不是**"手动解锁/标记已解锁"。
   - `g.condition(expression)`：加一条自定义条件，表达式为真才解锁；要按剧情变量/ persistent 解锁就走这条。
   - `g.allprior()`：当前图必须在同按钮的前一张已解锁后才解锁。
   - `g.unlock_image(*images)`：等价于 `image` + `unlock`，即"挂上这张图，并加一条'看过即解锁'的条件"。
   - `g.Action(name)`：返回显示该按钮图片的动作；
   - `g.make_button(name, unlocked, locked=None, ...)`：生成按钮 displayable。

3. **解锁判定**：一张图解锁 = 它的所有 condition 满足；一个按钮解锁 = 它的所有 condition 满足 **且** 至少一张挂图已解锁。

4. **"看过即解锁"用 `unlock_image`**：它挂图并加 seen 条件。要"按剧情进度/持久变量解锁"，用 `condition("persistent.xxx")` 或 `condition("store.chapter >= 3")`，不要试图用 `unlock` 手动标记。

5. **与 `renpy.seen_image` 的关系**：`unlock` 条件底层就是 `renpy.seen_image(name)`；`seen_image` 只按"该图被 show/scene/renpy.show 显示过"判。Gallery 比它多的是按钮/图片/`condition`/`allprior` 三层结构，不是另一套独立的解锁账本。

6. **画廊外观**：`Gallery` 自带 `enter_transition` / `intra_transition` / `exit_transition` / `transition`、`navigation`、`slideshow_delay`、`locked_button`、`hover_border`、`idle_border`、`span_buttons`、`unlocked_advance`；单图显示屏默认 `image_screen = "_gallery"`，可覆写。

## 出处

- `[DOC:rooms.html]` — Image Gallery 一节：Gallery 结构、按钮/图片/条件、`unlock_image`、`make_button`、导航与转场。
- `[SDK:renpy/common/00gallery.rpy:172]` — `class Gallery(object)`。
- `[SDK:renpy/common/00gallery.rpy:290]` — `button`。
- `[SDK:renpy/common/00gallery.rpy:307]` — `image`。
- `[SDK:renpy/common/00gallery.rpy:347]` — `unlock`：docstring 明写是"a condition ... satisfied when all the named images have been seen"。
- `[SDK:renpy/common/00gallery.rpy:358]` — `condition`。
- `[SDK:renpy/common/00gallery.rpy:383]` — `unlock_image`。
- `[SDK:renpy/common/00gallery.rpy:416]` — `make_button`。
- `[SDK:renpy/common/00gallery.rpy:38]` — `__GalleryUnlockCondition.check` 逐图调 `renpy.seen_image`。
- `[SDK:renpy/exports/persistentexports.py:113]` — `renpy.seen_image`。
- B站线索（只当选题）：黑凤梨「画廊程序教程」`BV1v32vYLE76`；胡萝卜航空「画廊/CG 鉴赏系统」`BV1q9nEzDEYV`；アキナ「4 分钟新手画廊」`BV1cwydBvEbV`。

## 验证状态

- ✅ **文档一手**：Gallery 结构、条件语义、`unlock_image`、`make_button`、导航/转场逐字读自 8.5.3 `doc/rooms.html`。
- ✅ **源码一手**：`Gallery` 类与各方法行号在位；`__GalleryUnlockCondition` 确认 `unlock` 底层是 `renpy.seen_image`。
- ✅ **静态 lint**：探针里 `Gallery()` + `button` + `image` + `unlock_image`，8.5.3 lint 通过。
- ⚠️ **未实机**：没有打开画廊验证解锁/锁定外观、没有验证多图按钮的翻页、没有验证 `condition` 表达式在存档/读档后的求值。

## 反例

- **把 `unlock` 当"手动解锁"**：它加的是"这些图都已被看过"的条件，不是标记已解锁；要按自己的进度变量解锁用 `condition`。
- **只用 `image` 不用 `unlock`/`unlock_image`/`condition`**：图挂上了但没有任何解锁条件，永远锁着；`image` 只负责挂图。
- **`unlock_image` 当"无条件解锁"**：它的语义是"看过才解锁"；开发者手动控制走 `condition`。
- **condition 写成 Python 表达式但引用了未定义变量**：lint 不一定抓，运行到画廊时才会炸；条件里的 persistent 字段要先 `default`。
- **在画廊里直接 show 原图**：会绕过 Gallery 的转场/导航/锁定逻辑；用 `g.Action` / `make_button`。
- **以为 `unlocked_advance` 是"自动解锁"**：它是"只翻已解锁的图"，不是解锁开关。
- **多语言/多分辨率下按钮写死像素**：`make_button` 的 border/尺寸要跟 GUI 变量走，否则换分辨率会错位。

## 升级条件

- 在沙盒里做 2 个按钮 × 每按钮 2 张图，验证"seen 条件 / condition 进度解锁 / allprior / 锁定外观 / 幻灯片"五件事后，本卡并入 `skills/renpy-ui` 的 references，新增「鉴赏三件套」一节。
- 若项目要从零自建画廊屏，另起一张卡，说明它与 Gallery 的取舍（自由度 vs 现成导航/转场）。
