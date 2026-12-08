# config.periodic_callbacks 是约 20 Hz 的钩子，但不会自动重绘：实时玩法仍要 renpy.redraw

## 适用场景

- 实时倒计时、鼠标跟随、物理/粒子、轮询外部状态等"不依赖玩家点击也要动"的逻辑。
- 需要比"每次交互"更密、但不需要每帧的更新（约 20 Hz 足够）。
- 想避免在 render/CDD 的每帧路径里塞重活，把逻辑放在周期回调里。

不适用：需要严格每帧同步的动画/输入——用 CDD 的 render/event 或 `renpy.redraw`；周期回调只有约 20 Hz。

## 做法

1. **注册**：`config.periodic_callbacks` 是"无参数函数"的列表；引擎在 periodic 事件里逐个调用（`renpy/display/core.py` 的 `PERIODIC` 分支）。

   ```renpy
   init python:
       def tick():
           # 轻量逻辑：更新倒计时、采样鼠标、推进模拟
           pass

       config.periodic_callbacks.append(tick)
   ```

   也可以用单数形式 `config.periodic_callback = tick`；引擎在启动时把它并进列表。

2. **配重绘**：回调只改数据，不会让屏幕自动刷新（Ren'Py 默认"有变化才重绘"）。实时画面要同时触发 `renpy.redraw`（对具体 displayable）或让屏上的 displayable 自己续帧。

3. **成对注销**：只在需要时 append，结束时 remove；长期常驻会污染测试/别队跑批，也白耗 CPU。

   ```renpy
   def watch_start():
       if tick not in config.periodic_callbacks:
           config.periodic_callbacks.append(tick)

   def watch_stop():
       while tick in config.periodic_callbacks:
           config.periodic_callbacks.remove(tick)
   ```

4. **频率预期**：官方写的是"around 20Hz"；不要把它当 60 fps 的帧回调，也不要假设固定间隔。需要 delta-time 时自己用 `time.time()`/`renpy.display.core.get_time()` 算差值。

5. **轻量原则**：回调里只做数据更新；图像加载、文件 IO、复杂排序等重活放别处，或按帧分摊。

## 出处

- `[DOC:config.html]` — `config.periodic_callbacks`：无参数函数列表，约 20 Hz。
- `[SDK:renpy/config.py:300]` — `periodic_callback = None`。
- `[SDK:renpy/config.py:301]` — `periodic_callbacks = []`。
- `[SDK:renpy/display/core.py:725]` — 启动时把单数 `periodic_callback` 并进列表。
- `[SDK:renpy/display/core.py:3077]` — `PERIODIC` 事件里逐个调用。
- 既有卡：`minigame--实时玩法必须主动续帧-renpy-默认有变化才重绘.md`。
- B站线索（只当选题）：アキナ「伪开放世界·昼夜时间流逝与地图传送」`BV19VhWzSEYZ`；推倒魔理沙「用 renpy 做跑酷类游戏」`BV1e5KqzFEC8`。

## 验证状态

- ✅ **文档一手**：约 20 Hz、无参数函数列表逐字读自 8.5.3 `doc/config.html`。
- ✅ **源码一手**：单数并入、`PERIODIC` 调用点、列表默认值在位。
- ✅ **静态 lint**：探针里定义 `bili_tick` 与成对 start/stop，8.5.3 lint 通过；**没有常驻注册**（沙盒纪律：常驻会污染别队跑批）。
- ⚠️ **未实机**：没有测量实际回调频率、没有验证"只改数据不 redraw 时画面不动"、没有验证注销后不再被调用。

## 反例

- **只注册不 redraw**：数据变了但屏上不动——这是"实时玩法看起来卡住"的头号原因；现有卡已记"Ren'Py 默认有变化才重绘"。
- **把 20 Hz 当 60 fps**：用 delta-time 补偿，不要按固定 0.05 s 假设；掉帧时回调间隔会变。
- **在回调里做重活**：文件 IO、图像加载、复杂排序会拖慢整个交互；拆到线程/交互间隙。
- **常驻注册**：测试/跑批/别队实验都会带上你的回调；沙盒已登记这条会污染跑批。用成对 start/stop。
- **回调里改 `define` 变量**：define 不参与变更跟踪/不保存；要进档用 `default` 或顶层赋值。
- **回调里直接改对象字段**：对象字段修改不触发保存（既有卡）；整体重新赋值。
- **以为回调会在所有上下文都跑**：回放/菜单/转场期间的交互上下文不同；跨上下文状态要自己判 `_in_replay`/`renpy.in_rollback()`。

## 升级条件

- 在沙盒里做一个 10 秒倒计时，测实际回调频率、验证"不 redraw 画面不动 / redraw 后动"、注销后停，然后本卡并入 `skills/renpy-perf` 或 `skills/renpy-extend` 的 references，与「实时玩法必须主动续帧」卡合并成"实时循环三件套（周期钩子 / redraw / delta-time）"。
- 若项目要做"固定步长模拟"，另起一张卡，说明 20 Hz 不够、要走 CDD/render 的每帧路径。
