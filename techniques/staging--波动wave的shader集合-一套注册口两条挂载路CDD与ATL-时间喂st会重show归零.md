# 波动 wave 的 shader 集合：一套注册口两条挂载路（CDD / ATL），时间喂 `st` 会随重 show 归零

> L-SHADER-A 蒸馏（2026-10-10 批）。方法来自 MIT 仓 **valery-iwanofu/renpy-shader-collection**（© 2022 valery-iwanofu，MIT，可吸纳方法·须自写实现·留出处）。
> 与总纲卡 `techniques/staging--shader三问与混合模式类型铁律.md` 配套：本卡给"时间从哪来"的可控/不可控对照样本；不重复三问结论。

## 适用场景
水面/热浪/摆动这类**逐片元 UV 位移**效果（顶点不动、只在片元里挪采样点）。要一处注册、多处复用，且能在"自绘 displayable"和"纯 ATL transform"两种写法间选。

## 做法
**注册一次（`renpy.register_shader`，[SDK:renpy/gl2/gl2shadercache.py:363]），两条挂载路共享同一 shader 名**：

- 注册形态：`variables=` 声明 `uniform sampler2D tex0;` + 效果参数（`u_wave_size`/`u_amplitude`/`u_custom_time` 各一行 `uniform <类型> <名>;`）；`vertex_300=` 只透传 `v_tex_coord=v_tex_coord`/`v_position=a_position.xy`；位移算式全在 `fragment_300=`（`texture2D(tex0, uv + sin(u_custom_time + v_position.y/u_wave_size)/u_amplitude * 中心衰减)`）。**8.6.2 复核**：默认 `config.glsl_version=300`，上述带 `a_position`/`texture2D` 的旧写法需显式 `glsl=100` 或按 300 改写（`in`/`out`/`texture()`），引擎可两向互译 [SDK:renpy/gl2/gl2shadercache.py:374-390]。顶点不改 ⇒ **这类 UV 位移不需 `mesh`**（与描边扩边不同）。
- **路 A · 纯 ATL**（最像 Ren'Py，无需 Python）：
```
transform water(wave_size=150.0, amplitude=30.0):
    shader "myg.waves"
    u_wave_size wave_size
    u_amplitude amplitude
```
- **路 B · CDD 自绘**（要按对象状态算参数、要多变体时更可控）：子类化 `Container`，`render()` 里先渲子对象再 `rv.add_shader('myg.waves')` + 逐个 `rv.add_uniform('u_wave_size', …)`，末尾 `renpy.redraw(self, 0)`。基类只留 `_get_amplitude()` 等钩子 ⇒ 一个 shader 派生水波/热浪/旗动多变体。
- **时间从哪来（关键取舍）**：路 B 用 `add_uniform('u_custom_time', st)`；⚠️ `st` 在每次重新 show 时**归零** ⇒ 换幕/回滚后波动跳回起点。要连续/可暂停就用动画时基 `at` 或 ATL 补间喂 `u_custom_time`（见总纲卡"时间从哪来"）。上游那条"用一条超长 `linear` 推时间"的写法是其作者自认的反面（靠荒谬大数撑时间轴），不要照抄。

## 出处
上游：valery-iwanofu/renpy-shader-collection（© 2022 valery-iwanofu，MIT）。注册契约与 `variables` 逐行格式 [SDK:renpy/gl2/gl2shadercache.py:363,398,596]；`add_shader`/`add_uniform`/`renpy.easy.displayable` 为 CDD 常规件 [DOC:screen_python.html]、[SDK:renpy/exports/displayexports.py:886]；shader part 槽位 [DOC:shader_parts.html]。

## 验证状态
⚠️ **未实机跑**：注册口/`variables` 语法＝✅一手读 SDK；"UV 位移不需 mesh"＝⚠️据 shader 只做片元采样推断（原仓两条 transform 均未开 `mesh`）；`st` 归零行为＝✅引擎时基定义（`st`=screen-local show time，重 show 归零）。帧耗/Web 表现＝❓未证实。

## 反例
- 时间喂 `st` 却期望"跨幕连续" → 每次 show 跳回 0（本卡主坑）。
- 给纯片元 UV 位移强开 `mesh (64,36)` → 顶点暴涨但位移精度并不来自顶点，白吃开销。
- 多变体各注册一套近似 shader → 应一套 shader + 覆写钩子；复制注册=维护地狱。
- `add_uniform` 每帧全量提交且参数很多 → 比 ATL 属性式贵；静止时须撤 `shader`/停 redraw。

## 升级条件
立 shader 模块后与描边卡合并为"位移 shader 家族"；须补 Web/gl2 与低端 GPU 实测；`register_shader` 槽位优先级或 `add_uniform` 语义变动即重验。
