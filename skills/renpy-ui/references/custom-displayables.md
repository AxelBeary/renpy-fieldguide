# 自定义 Displayable（CDM）与实时渲染速查（来源：B 队沙盒实测 + 闭源包方法级拆读）

> 证据标注沿用全仓约定：✅一手实测 / 🔧作者建议 / ❓待验证。`[SDK:…]` 给出 `<RenPySDK>\renpy\` 源码行号。
> 实测引擎：Ren'Py 8.5.3.26051504（lint 零错 + init 自测断言双层，见 （内部取证记录，未随库公开） / （内部取证记录，未随库公开））。

## 类引用真身：SpriteManager / Sprite / Model（✅ lint 启动即炸抓出）

init python 里写 `class X(renpy.SpriteManager)` 直接炸：

```
AttributeError: module 'renpy.exports' has no attribute 'SpriteManager'
```

- `SpriteManager`/`Sprite` **不是 `renpy.` 模块属性**，真身在 `renpy.display.particle`（类本体 [SDK:display/particle.py:182] `class SpriteManager(Displayable)`）；store 裸名绑定在 [SDK:renpy/defaultstore.py:179-180]。
- **正确写法**：init python 阶段用全路径 `renpy.display.particle.SpriteManager`；脚本运行期可用裸名 `SpriteManager`。
- `Model` 同理是 store 裸名（[SDK:renpy/defaultstore.py:186] `Model = renpy.display.model.Model`），init 阶段写全路径 `renpy.display.model.Model`。
- ⚠️ 老资料纠错：`<RenPySDK>\renpy\display\minigame.py` 已退化为 28 行桩（[SDK:display/minigame.py:26-27] `def Minigame(...): raise Exception("Minigame is no longer implemented.")`）——凡说"SpriteManager 在 minigame.py"的说法一律过时。

## CDM 游戏循环最小骨架（✅ bb/bc 样例 lint + init 自测通过）

```renpy
init python:
    class MyCatch(renpy.display.particle.SpriteManager):
        def __init__(self, **kwargs):
            super(MyCatch, self).__init__(update=self.my_update, event=self.my_event, **kwargs)
            # 纯 displayable 成员（Solid/Text 等）在 __init__ 建一次，render 里只引用
        def my_update(self, st):
            ...                          # 按逻辑移动 Sprite
            return 0.016                 # 距下次调用的秒数（官方 400 粒子示例同款语义）
        def render(self, width, height, st, at):
            ...                          # 需要自驱动重绘的 Displayable 在 render 末尾续帧
            return render
        def event(self, ev, x, y, st):
            ...                          # 收 MOUSEMOTION/KEYDOWN；结束条件满足时 renpy.timeout(0)
        def visit(self):
            return [ ... ]               # 子 displayable 列表，供预测加载
```

- `renpy.redraw(self, 0)` 续帧：不调用则引擎只在有变化时重绘，动画定格（[SDK:exports/displayexports.py:1018]）。
- `renpy.timeout(0)`：让 event 立即被触发一次（Pong 官方模式，[SDK:exports/displayexports.py:890]），"条件满足即结束"的收尾通道——在 event 里处理返回值。
- 非法输入就地吞掉：`raise renpy.IgnoreEvent()`（[SDK:display/core.py:177] `class IgnoreEvent(Exception)`）。
- 不走 `call screen` 的入口要自己接 roll-forward 三段式：`renpy.roll_forward_info()`（[SDK:exports/rollbackexports.py:29]）→ `ui.interact(roll_forward=…)` → `renpy.checkpoint(值)`（[SDK:exports/rollbackexports.py:103]）。
- 进小游戏前 `renpy.free_memory()` 杀纹理/字体缓存（[SDK:exports/displayexports.py:826-837]）。

## self 卫生禁令清单（✅ 一手炸法，bd 实验 1 四轮 lint 均复现）

| 禁止 | 一手报错原文 | 说明 |
|---|---|---|
| `pickle.dumps(renpy.Render(8, 8))` | `Exception: Can't pickle a Render.` | 裸 `Exception`（Ren'Py 主动 raise，非 TypeError），文案以句号结尾。存档 pickle 与 rollback log 序列化都会踩这条拒绝 |
| `render()` 里 `self.r = r`（把 Render 存上 self） | 同上（经存档/回滚触发） | self 上只存纯数据；要复用就下一帧重新 `renpy.render()` |
| Sprite 句柄进存档 | 句柄不可 pickle | `__getstate__` 只存纯数据（分数/坐标/纯 displayable），`__setstate__` 丢句柄重建（init 自测已验证 pickle 往返成功） |
| init/无渲染上下文阶段调 `Render(32, 32).canvas()` | `AttributeError: 'NoneType' object has no attribute 'mutated_surface'` | canvas() 依赖活动渲染器；canvas 能力探测要放进 `render()` 上下文里跑 |

⚠️ `renpy.display.render` 源码不在 8.5 发行树 `<RenPySDK>\renpy`（8.5 发行树中为生成代码），以上报错给不出行号，证据以一手实测报错原文为准。

## Model/shader 挂接（范式 B，✅ init 探针；渲染帧与 event 委托 ❓ 真机）

```renpy
self.model = Model()
self.model.shader("shader名")
self.model.uniform("u_distortion", 0.08)
self.model.texture(self.child)      # 把 child 纹理喂给 shader
```

render() 内：`child_render = renpy.render(self.model, w, h, st, at)` → `rv = renpy.Render(w, h)` → `self.model.place(rv, …)` → `renpy.redraw(self, 0)`。event() 里先做 `x - self.offset[0]` / `y - self.offset[1]` 坐标修正再委托 child——嵌套 displayable 的输入修正范式。来源：CSE shader/glitch.rpy:120-208（方法级复现，24 号报告 §2.2）。
要挂进 screen 语言写 `glitch: density 0.5`，用 `renpy.register_sl_displayable("名", 类, "", 位置).add_property("属性名")`（同报告 §2.2，✅ 源码核对、未经沙盒复现）。

## 官方 CDD 两条纪律（🔧 作者建议，[DOC:cdd]，无运行时强制）

1. **不修改 `renpy.render()` 返回的 Render**——要合成画面就 blit 到自己新建的 `renpy.Render` 上，别改子 Render。
2. **不每帧新建大对象**——Solid/Text 等 displayable 成员在 `__init__` 建一次，render() 里只 `renpy.render()` 引用它们（bb/bc 样例按此写，自测 + lint 通过）。

## 性能配方（✅ 调用面实测；带 ❓ 的行为面待对拍）

| API | 用途 | 状态 |
|---|---|---|
| `renpy.redraw(self, 0)` | 续帧驱动（见上） | ✅ 生命期 render 调用次数可数值观测 |
| `renpy.free_memory()` | 大场景/小游戏切换前杀纹理与字体缓存 | ✅ |
| `renpy.maximum_framerate(t)` | t 秒内强制满帧（拖动/连续输入场景） | ✅ 调用正常；❓ 满帧行为需对拍帧率数字 |
| `renpy.get_refresh_rate()` | 刷新率基准（帧数对照用） | ✅ |
| `renpy.start_predict_screen()` | 预测加载 screen | ✅ |
