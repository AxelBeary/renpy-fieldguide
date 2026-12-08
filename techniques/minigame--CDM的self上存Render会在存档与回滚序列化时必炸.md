# minigame--CDM的self上存Render会在存档与回滚序列化时必炸.md

## 适用场景

写 Creator-Defined Displayable（CDM/CDD）小游戏时审查对象状态卫生：哪些东西能放 `self` 上、哪些绝对不能。

## 做法

- `self` 上只放：纯数据（int/str/dict/list）、可 pickle 的 displayable 引用、store 对象
- **边界（2026-09-23 并入本批 tid 26103 一路）：`self` 上存"子 displayable"是合法的**——被禁的是 `Render`，不是 displayable。一份 CDD 把 `Fixed(Solid)`、`Image(...)`、甚至一整表预建好的 `Transform` 存在 `self` 上都不触发本卡的必炸。但**合法不等于无义务**：持有子 displayable 就欠一次**报出**，报出通道是重写 `visit()` 返回子对象列表。不报出的代价有两条，且是同一条通路上的两件事——引擎的"遍历整棵 widget 树"入口是 `Displayable.visit_all`，它靠 `self.visit()` 往下递归（`[SDK:renpy/display/displayable.py]`，基类 `visit()` 默认返回空列表），而 **图片预测**（`predict_one` 那一路，`[SDK:renpy/display/predict.py]`）和**每次交互一次的 `per_interact`**（`root_widget.visit_all(lambda d: d.per_interact())`，`[SDK:renpy/display/core.py]`）都是挂在 `visit_all` 上的。于是 `visit()` 缺失 ⇒ 藏在你 `self` 上的那些子对象**既不进预测集（首帧可能现加载），也收不到 `per_interact`**（子对象里靠 per-interact 复位的东西——按钮焦点态、输入框、拖拽件——不会每轮被重置）。
- 自查判据（不改结论、只改可见性）：只要 `__init__`/`start` 里往 `self` 上挂过 displayable（单个或一表），本卡就要求同时存在一个把同一批对象返回出来的 `visit()`。两份同作者的星场实现正好是正反例：v1 存一份星体并实现 `visit()` 返回它，v2 改成一表预建 `Transform` + 一张底图、却把 `visit()` 丢了（见「出处」）。
- **禁止放**：Render、文件对象、socket、生成器、asyncio 任务、内函数/lambda（官方不可 pickle 清单）
- render() 里拿到的 Render 用完即弃，要保存就 blit 到自己新建的 `renpy.Render` 上且不存引用
- Sprite 句柄不可 pickle 的标准修法：`__getstate__` 只存纯数据，`__setstate__` 丢句柄重建（沙盒 bb_sprite_catch.rpy 有可抄实现）

## 出处

- 一手炸法原文：`pickle.dumps(renpy.Render(8,8))` → `Exception: Can't pickle a Render.`（裸 Exception 非 TypeError，文案带句号；`sandbox/renpy-lab/log.txt` 留痕，四轮 lint 复现）
- 官方 CDD 文档警告 [DOC:cdd]；不可 pickle 清单见 docs/facts/minigame-capability-facts.md F-30.4
- `visit()` 的契约与遍历通路（本批新并入那条边界的一手依据）：`[SDK:renpy/display/displayable.py]`（`visit_all` 靠 `self.visit()` 递归、基类 `visit()` 返回空列表、`per_interact` 的docstring 是"Called once per widget per interaction"）、`[SDK:renpy/display/core.py]`（每轮交互对根 widget 调 `visit_all(lambda d: d.per_interact())`）、`[SDK:renpy/display/predict.py]`（预测那一路同样走 `visit_all`）、`[DOC:cdd.html]`（有子 displayable 就该重写 `visit()` 把它们返回）
- lemmasoft Cookbook tid 26103「Projection Starfield」+ 附件 `ProjectionStarfield.rpy` 的**两个版次**（帖内同名两份：v1 实现 `visit()` 返回它持有的那颗星，v2 把底图与一表预建 `Transform` 存在 `self` 上、全文没有 `visit()`）——本批在本机这两份副本上核到上述差异，构成"存子 displayable 合法、报出义务另有代价"的正反例。⚠️ 附带一条未证实：v2 的那张表由一个独立方法填充、构造函数里并**没有**调它，所以"表到底有没有被装上"取决于作者的挂载写法，附件本身没给 ⇒ 不能据此断言它实际跑起来是什么形态。授权档：帖面零声明 → 版权保留，只拆方法。

## 验证状态

✅ 一手实测（init 级 pickle 炸法稳定复现）；⚠️ 交互内 `renpy.save` 全链路 traceback 栈（哪个变量名先炸）待人工跑，实验已就绪（bd_experiments.rpy 实验 1）。

✅ **源码级（2026-09-23 并入本批 tid 26103 一路时补）**："`self` 上存子 displayable 合法、但不重写 `visit()` 就同时丢掉图片预测与 `per_interact`"——**通路已读到源码**：`Displayable.visit_all` 的递归入口就是 `self.visit()`，基类 `visit()` 返回空列表，而 `per_interact` 与 `predict_one` 两路都靠 `visit_all` 遍历整棵树（锚见「出处」）。未跑引擎的只剩**后果量级**（首帧加载抖动到底多大、哪类子对象会因 `per_interact` 缺失而残留状态），那半条维持 ⚠️。

## 反例

`def render(...): ...; self.r = r`（把 render 返回的 Render 存 self）——代码不报错、lint 不报错、玩起来也正常，**炸点在未来某次存档或回滚序列化**，是最阴的一类延迟炸弹。另 canvas() 在 init/无渲染上下文阶段也会炸（`'NoneType' object has no attribute 'mutated_surface'`），它依赖活动渲染器。

## 升级条件

引擎若给 Render 实现可靠的序列化或官方文档改口，此卡需重验；升级判据 = `pickle.dumps(renpy.Render(...))` 不再抛异常。
