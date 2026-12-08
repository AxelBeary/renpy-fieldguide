# SpriteManager 被 screen 复制时会丢掉全部 children，置 `_duplicatable=False` 才保得住粒子

## 适用场景

用官方 `SpriteManager`（引擎自带的批量小图/粒子管理者）做弹幕、粒子、接东西玩法，
并且**把它放进 `screen` 里用 `add` 显示**时。典型症状：代码照官方文档写的、
`create()` 也调用成功了、粒子坐标也设了，但**屏幕上什么都不出现**；
而同一个管理器对象用 `show expression` 在 label 里显示却是正常的。

不适用：不经 screen 的用法（`show expression` / 作为 ATL 里的 image），
以及自己继承 SpriteManager 的类——那条路同样会踩到，见"反例"。

## 做法

根因是**引擎的显示对象复制机制**：屏幕渲染过程会复制显示对象，
而 `SpriteManager._duplicate()` 造出来的是一个**全新的、不带 `children` 的管理器**
（源码只把 `update` / `event` / `predict` 这几个回调传过去，**不复制子件列表**）。
于是 `add` 进 screen 的那一份拿到的是空壳，什么都不画。

修法只有一条：**定义出管理器之后，立刻把它标成不可复制**。

```renpy
init python:
    sm = SpriteManager(update=my_update)
    sm._duplicatable = False      # 关键：阻止 screen 渲染时把它复制成空壳
```

`_duplicatable` 是引擎显示对象基类上的开关，**默认 True**（即"可以被复制"）。
置 False 后引擎不再复制它，children 得以存活。

配套的三条正确写法（本批实测把社区与内部资料里的常见错写法一并纠正）：

| 要做的事 | 正确写法 | 会踩的错写法 |
|---|---|---|
| 加一个粒子 | `spr = sm.create(SomeDisplayable)` | ~~`sm.add(...)`~~（**SpriteManager 没有 `add()`**，实测 `hasattr` 为 False） |
| 设粒子位置 | `spr.x = 640` / `spr.y = 360` / `spr.zorder = 1` | ~~`spr.xpos` / `spr.ypos` / `spr.xanchor`~~（**Python 不报错**，静默造出无用属性，粒子留在左上角） |
| 读粒子的图像 | `spr.cache.child` | ~~`spr.child`~~（**类属性，恒为 None**，据此判"粒子没加上"是误判） |

另外注意有**两个不同层面的 `_duplicatable`**，别混：

- **管理器自己**的 `_duplicatable`：默认 True → 会被复制 → 就是本卡的坑。
- **子件**的 `_duplicatable`：`Sprite.set_child()` 里判它，为真才 `_duplicate()` 复制一份子件。
  官方 `Solid` 之类实测默认为 **False**。
  所以"置 False"这个动作在两个对象上语义完全不同，**本卡要改的是管理器那一个**。

## 出处

- `[SDK:renpy/display/particle.py]` — `SpriteManager._duplicate()` 的构造参数只传回调不传 children；
  `SpriteManager.render()` 遍历 `self.children`；`Sprite.set_child()` 里
  `if d._duplicatable: sc.child_copy = d._duplicate(None)` 这条分支
- `[SDK:renpy/display/particle.py]` — `Sprite` 类文档字符串列明字段为 `x` / `y` / `zorder` / `events`，
  且 `child = None` 是**类属性**
- 社区一手经验：renpy.cn 掘金批 tid 1848（被诅咒的章鱼，2026-08-10），
  帖内引官方 Issue **#6767**（该 issue 的修复里程碑写在 8.5.1，**未回 GitHub 逐验关闭理由**）
- 本批实例级实测：`hasattr(sm,"add")=False`、`hasattr(sm,"create")=True`、
  `sm._duplicatable` 存在且默认 `True`、`Solid._duplicatable` 读出 `False`、
  `spr.cache.child` 才是真子件（8.5.3.26051504 / Windows / 2026-09-28）

## 验证状态

⚠️ **混合可信度，按条分标，不要整卡当已证**：

- ✅ **一手（源码级）**：`_duplicate()` 不复制 children、`create` 非 `add`、
  `x/y/zorder` 字段、`spr.child` 恒为 None、`_duplicatable` 默认值——
  全部在 8.5.3 源码与实例内省上读到，可回读复算。
- ❓ **未实机复现**：「`add` 进 screen 后屏幕上没有粒子」这个**现象本身本批没测成**。
  探针三轮均未拿到可信画面证据（测试模式下连续 `renpy.screenshot` 会取到旧帧，
  且 `Render` 没有 `get_pixbuf()` 可做像素哈希）。
  ⇒ **机制是源码证实的，症状是帖主报的。** 落使用前请先做一次最小复现。
- ❓ **官方是否已修**：Issue #6767 的里程碑写在 8.5.1，本机 8.5.3 **理论上已修**，
  但"已关闭"分不清是"已修"还是"作废不修"（评论区与关闭理由未取到）。
  若在 8.5.3 上实测粒子正常显示，**本卡降级为历史坑，不要继续照它改代码**。

## 反例

1. **`show expression sm as xxx` 这条路不需要这个开关**——官方文档样例正是这么写且正常，
   原因就是不经过 screen 的复制路径。给这条路也加 `_duplicatable = False` 是无用动作。
2. **别为了"统一"把所有 displayable 都置 `_duplicatable = False`**。
   引擎的复制机制是为屏幕预测与多实例复用服务的，关掉它会改变对象在预测期的身份，
   本批未测其代价；只在该关的关（会被复制而丢状态的那个）才是安全边界。
3. **自己 `class MyGame(SpriteManager)` 的子类不会自动免疫**——
   `_duplicate()` 是继承来的，子类若不覆写它，复制出来的仍然是空壳。
   要么在实例上置 False，要么自己写一个连 children 一起带的 `_duplicate()`。
4. **不要把这条和"同 tag 再 show 不重置 transform"混为一谈**——那条是 show 语句的属性合并行为，
   与本卡的"复制丢子件"是两条独立机制，症状都像"东西没出来"但根因不同。

## 升级条件

- 若官方在某个版本让 `SpriteManager._duplicate()` 连 `children` 一起复制，
  **本卡作废**；升级判据 = 读该版 `particle.py` 的 `_duplicate()` 是否传 children。
- 若官方把 `add()` 作为 `create()` 的别名补回来，本卡表格第三行作废。
- 攒够同主题卡（SpriteManager 用法 + 续帧 + CDM 存档约束）后，
  与 `minigame--实时玩法必须主动续帧-renpy-默认有变化才重绘.md`、
  `minigame--CDM的self上存Render会在存档与回滚序列化时必炸.md`、
  `engine--renpy-SpriteManager不在renpy命名空间用真身全路径或store裸名.md`
  合并成一张"粒子与小游戏的显示对象约束"卡或并入 `skills/renpy-extend` 的 CDM 段。
