---
name: renpy-extend
description: "Ren'Py 引擎扩展开发：自定义语句与文本标签、自写 Displayable、shader、生命周期回调。官方或现有能力够用时不要写扩展，引擎 SDK 只读。演出走 renpy-script，界面走 renpy-ui，性能调参走 renpy-perf。"
---

# renpy-extend — Ren'Py 引擎扩展（L3 语法 / L4 渲染 / L5 钩子）

> 语法依据 Ren'Py 8.x（Python 3）官方文档与本机 SDK 源码（`<RenPySDK>`，只读）。
> 本技能只管「引擎没现成能力、要自己造」的三层；能用浅层现成能力解决的，回到对应技能。

## 何时使用

官方没有你要的功能、必须自己写代码扩引擎时：造一条自己的 Ren'Py 语句、注册自定义文本标签/shader/显示对象、或插手引擎的启动/交互/回调全流程做埋点与开发工具。改界面外观是 renpy-ui，改剧本演出是 renpy-script，都不是本技能。

## 先判落哪层（按序，不要跳过）

| 你要做的事 | 层 | 读哪份库房 |
|---|---|---|
| 造 `weather sunny` 这类自己的语句 / 加 `{shake}` 文本标签 / 给 screen 语言加自定义语句 | L3 | [references/statement-extension.md](references/statement-extension.md) |
| 自己写一个 Displayable / 注册 shader / 用颜色·变换矩阵 / im 图像变换 / 位图字体 / 离屏渲染 | L4 | [references/displayable-and-render.md](references/displayable-and-render.md) |
| 挂引擎生命周期回调 / 重映射按键 / 逐字符角色回调 / 用开发者工具与控制台 watch / 热重载 | L5 | [references/engine-hooks.md](references/engine-hooks.md) |
| 造语句的完整参数契约（`block` 七值全集）／命名空间与前缀／8.5 局部标签 | L3 深 | [references/statement-contract.md](references/statement-contract.md) |
| 拿不准、或要查「某个名字是不是我编的」 | — | 先过本文件《查错》节 |

判据：**浅层够用就不下深层**。引擎自带的 13 个 shader 能解决的别自己写 GLSL；颜色效果能用 `matrixcolor` 工厂的别上 shader。

## 开发流程

1. **确认现成能力不够**：先 grep 本机 SDK 文档 `<RenPySDK>\doc` 与源码，确认官方没有，有才自己造。
2. **读对应层的库房文件**，照里面的骨架写注册代码；注册语句必须放 `python early`（文件名前缀 `01xxx.rpy` 保证先加载）。
3. **每个名字回 SDK 核**：写任何 `renpy.*` / `config.*` / 类名前，先 grep `<RenPySDK>\renpy`（源码）与 `<RenPySDK>\doc`（文档），搜不到就当不存在（见《查错》）。
4. **静态检查 + 官方 lint**：先用 renpy-ui 的 `scripts/renpy_check.py`，再 `<RenPySDK>\renpy.py <工程> lint --error-code`（跑前先清 `game/cache` 与 `*.rpyc`，空输出不等于通过）。本技能不自带脚本。
5. **交付报告**：注明造了什么（statement/displayable/shader/hook）、锚点、lint 结果、遗留 ❓。

## 硬约束（违反必炸或静默出错）

1. ⛔ **注册类代码必须进 `python early`（`init python` 不够）**：`register_statement` / `register_sl_statement` / `config.custom_text_tags` 都在 screen/脚本编译期被读，晚一步就 `unknown statement`。
2. ⛔ **只注册不写执行体 = 空壳**：`register_sl_statement("X")` 必须配一个**同名 screen** 提供内容，否则注册成功但什么都不渲染且不报错。
3. ⛔ **`add_layer` / 改 `config.layers` 只能在 init 期**：游戏开跑后任何时刻调它，当次交互或转场处必 `KeyError`，`full_restart` 也救不回（一手实测）。
4. ⛔ **Displayable 的 `self` 上禁止存 `Render` 对象**：`render()` 里 `self.r = r` 会在存档/回滚序列化时 `Can't pickle a Render.`；`__getstate__` 只存纯数据。
5. ⛔ **实时自绘的 Displayable 必须主动续帧**：`render()` 末尾 `renpy.redraw(self, 0)`，否则引擎「有变化才重绘」，动画定格。
6. ⛔ **回调内禁止交互、禁止抛异常**：`config.*_callbacks` / Character callback 里 `renpy.pause` 或 `raise` 会把主流程带崩。
7. ⛔ **回调注册要防重复**：init 会多轮执行（读档、回滚），凡往 `config` 的回调列表 append 前先判重——例：`if fn not in config.start_callbacks: config.start_callbacks.append(fn)`（其余 `config.*_callbacks` 列表同理）[DOC:config.html]。
8. ⛔ **自定义文本标签函数不得有副作用、不得依赖游戏状态**：标签函数可能在预测阶段被随时调用。
9. ⛔ **shader 时间只能由 ATL 喂 uniform（`at` 值），禁止裸用引擎时间**：否则回滚/读档后时间轴错乱、暂停时仍在动。
10. ⛔ **`blend="档名"` 只吃字符串档位名，`gl_blend_func=(六元组)` 只吃 GL 常量**——类型不能混，写错不报错但效果全错。
11. ⛔ **不修改 `renpy.render()` 返回的子 Render**；要合成画面就 blit 到自己新建的 `renpy.Render`。
12. ⛔ **不臆造 API 名**：`config` / `renpy` 的每个名字必须能指到 `[SDK:路径:行号]` 或 `[DOC:页名]`，否则进《查错》黑名单处理。

## 查错：臆造名黑名单（写扩展前必查，8.6.2 四通道 + 阳性对照核实）

这些名字看着像真的但引擎没有，是写扩展时最高发的幻觉。判「不存在」的做法：`.py` / `.rpy` / 文档 / 大小写不敏感复核四通道全 0，且同批带一个已知存在的名字作阳性对照；`.rpyc` / `.so` / `.dll` 不得用于证否。

| 别写（不存在） | 写真身 | 锚点 |
|---|---|---|
| `Flash(...)` displayable | 转场 `Fade(.1,0,.5,color="#fff")`（小写 `flash` 是 define，大写 `Flash` 类无） | [SDK:renpy/display/transition.py:240] |
| `Pixelate` | `Pixellate` | [SDK:renpy/display/transition.py:267]、[DOC:transitions.html] |
| `MotionBlur` | `blur` transform property + `renpy.blur` shader | [SDK:renpy/common/_shaders.rpym:65] |
| `ThinkingBubble` | `BubbleCharacter` | [SDK:renpy/common/00speechbubble.rpy:118] |
| `ImageGrid`、`Matrix4` | `Matrix`（收 4/9/16 数）；`Matrix4` 仅命中 `glUniformMatrix4fv` GL 串 | [DOC:matrix.html] |
| `config.layout` | store 级单例 `layout`（`config.layout.xxx` 直接报错） | [SDK:renpy/common/00layout.rpy:41] |
| `config.replaced_text_tags` | 只有 `custom_text_tags` + `self_closing_custom_text_tags` | [SDK:renpy/config.py:640,643] |
| `config.text_surrogate_escapes` | 8.6.2 无，仅 Python 层 `surrogateescape` | — |
| `renpy.interact` | `ui.interact()` | [DOC:namespaces.html] |
| `hide_layer_at` | 只有 `show_layer_at`；复位用 `show layer master at` | [SDK:renpy/exports/displayexports.py:828] |
| `config.save_name_callback` | `config.save_json_callbacks`（列表） | [SDK:renpy/config.py:549] |

⚠️ **勿误删「文档无但源码有」的名字**（不是臆造，可用、只是未文档化）：`config.overlay_functions`（源码在位且引擎自用）、`platform_tts`。

## 一句话最小示例（自定义语句注册骨架）

```renpy
# 01weather.rpy —— 文件名前缀保证 python early 先加载
python early:
    def parse_weather(l):
        w = l.simple_expression()
        l.expect_eol()
        return w
    def exec_weather(o):
        renpy.show("bg " + o)
    renpy.register_statement("weather", parse=parse_weather, execute=exec_weather)

label start:
    weather "cloudy"     # 之后就能用自定义语句
```

`register_statement` 完整 22 参与 Lexer 方法表、CDD `render/event/visit` 签名、shader 注册与分片、钩子总表见各层库房。
