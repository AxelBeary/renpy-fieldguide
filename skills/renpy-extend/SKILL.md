---
name: renpy-extend
description: "为 Ren'Py 编写引擎扩展；用于新增语句、文本标签、自定义显示对象、shader 或生命周期钩子。只在现成功能不足时写扩展，SDK 只读。现成演出走 renpy-script，界面走 renpy-ui，性能诊断与调参走 renpy-perf。"
---

# renpy-extend — Ren'Py 引擎扩展（L3 语法 / L4 渲染 / L5 钩子）

素材归位走 `renpy-assets`；只读工程体检走 `renpy-deep-scan`；性能诊断走 `renpy-perf`。

> 语法基于 Ren'Py 8.5 官方文档 + 本机 SDK 源码考证。目标版本锚定 **Ren'Py 8.x（Python 3）**，SDK 在 `<SDK>`（只读）。
> 本技能只管「引擎没现成能力、要自己造」的三层；能用浅层现成能力解决的，一律回到对应技能，别下深层。

## 何时使用

官方没有你要的功能、必须自己写代码扩引擎时：造一条自己的 Ren'Py 语句、注册自定义文本标签/shader/显示对象、或插手引擎的启动/交互/回调全流程做埋点与开发工具。改界面外观是 renpy-ui，改剧本演出是 renpy-script，都不是本技能。

## 先判落哪层（按序，不要跳过）

| 你要做的事 | 层 | 读哪份库房 |
|---|---|---|
| 造 `weather sunny` 这类自己的语句 / 加 `{shake}` 文本标签 / 给 screen 语言加自定义语句 | L3 | [references/statement-extension.md](references/statement-extension.md) |
| 自己写一个 Displayable / 注册 shader / 用颜色·变换矩阵 / im 图像变换 / 位图字体 / 离屏渲染 | L4 | [references/displayable-and-render.md](references/displayable-and-render.md) |
| 挂引擎生命周期回调 / 重映射按键 / 逐字符角色回调 / 用开发者工具与控制台 watch / 热重载 | L5 | [references/engine-hooks.md](references/engine-hooks.md) |
| 造语句的完整参数契约（`block` 七值全集）／命名空间与前缀／8.5 局部标签 | L3 深 | [references/statement-contract.md](references/statement-contract.md) |
| 拿不准、或要查「某个名字是不是我编的」 | — | 先过本文件《查错》节 + [references/engine-hooks.md](references/engine-hooks.md) 末节 |

判据：**能用具浅层不上深层**。shader 能点名引擎自带 11 个解决的，别自己写 GLSL；颜色效果能用 `matrixcolor` 工厂的，别上 shader。

## 开发流程

1. **确认现成能力不够**：先 grep `<RenPySDK>\doc` 与 `docs/official-extracts/`，确认官方没有；有才自己造。
2. **读对应层的库房文件**，照里面的骨架写注册代码；注册语句必须放 `python early`（文件名前缀 `01xxx.rpy` 保证先加载）。
3. **每个名字回 SDK 核**：写任何 `renpy.*` / `config.*` / 类名前，先 `grep <RenPySDK>\renpy`（源码）+ `<RenPySDK>\doc`（113 页），搜不到就当不存在（见《查错》）。
4. **静态检查 + 官方 lint**：用 renpy-ui 的 `scripts/renpy_check.py` 起手，再 `<RenPySDK>\renpy.py <工程> lint --error-code`（**跑前先清 `game/cache` 与 `*.rpyc`，空输出不等于通过**）。本技能不自带脚本。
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

## 查错：臆造名黑名单（写扩展前必查，本机 8.5.3 四通道+阳性对照复核实 ✅）

这些名字「看着像真的」但引擎**没有**，是 LLM 造引擎扩展时最高发的幻觉。判「不存在」的制式：`.py`/`.rpy`/113页文档/大小写不敏感复核 四通道全 0 + 同批带已知存在名字作阳性对照；`.rpyc`/`.so`/`.dll` 不得用于证否。

| 别写（不存在） | 写真身 | 锚点 |
|---|---|---|
| `Flash(...)` displayable | 转场 `Fade(.1,0,.5,color="#fff")`（小写 `flash` 是 define，大写 `Flash` 类无） | [SDK:renpy/display/transition.py:224] |
| `Pixelate` | `Pixellate` | [SDK:renpy/display/transition.py:251]、[DOC:transitions.html] |
| `MotionBlur` | `blur` transform property + `renpy.blur` shader | [SDK:renpy/common/_shaders.rpym:46] |
| `ThinkingBubble` | `BubbleCharacter` | [SDK:renpy/common/00speechbubble.rpy:118] |
| `ImageGrid`、`Matrix4` | `Matrix`（收 4/9/16 数）；`Matrix4` 仅命中 `glUniformMatrix4fv` GL 串 | [DOC:matrix.html] |
| `config.layout` | store 级单例 `layout`（`config.layout.xxx` 直接报错） | [SDK:renpy/common/00layout.rpy:41] |
| `config.replaced_text_tags` | 只有 `custom_text_tags` + `self_closing_custom_text_tags` | [SDK:renpy/config.py:623,626] |
| `config.text_surrogate_escapes` | 8.5.3 无，仅 Python 层 `surrogateescape` | — |
| `renpy.interact` | `ui.interact()` | [DOC:namespaces.html] |
| `hide_layer_at` | 只有 `show_layer_at`；复位用 `show layer master at` | [SDK:renpy/exports/displayexports.py:800] |
| `config.save_name_callback` | `config.save_json_callbacks`（列表） | [SDK:renpy/config.py:532] |

⚠️ **勿误删「文档无但源码有」的名字**（不是臆造，可用、只是未文档化）：`config.overlay_functions`（源码在位且引擎自用）、`platform_tts`。完整黑名单与检索陷阱见 `techniques/qa--臆造API名黑名单-写config或renpy前先在SDK-grep.md`。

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
