# 水平视差"档位"：HParallax 把每层速度做成"每秒滚过自身宽百分比"

> L-SHADER-B 蒸馏（2026-10-10 批）。上游 **Foxcapades/renpy-horizontal-parallax**（© 2023 Elizabeth Paige Harper，MIT；已复核 license 首段＝MIT）。方法吸纳、实现自写、留出处。

## 适用场景
要一张"多层背景各自以不同速度横向流动、无缝平铺、可当普通 image 用"的滚动视差（横版场景、行进感、菜单动态背景）。核心价值是把**近/远景速度差做成一个 0.0–1.0 的"档位"数字**（＝该层每秒滚过自身宽度的百分比），不用自己写时基累加与 x 轴平铺。

## 做法
件提供两个调用面（同一实现）：`h_parallax` 自定义语句块，或 `image x = HParallax(...)` 类构造。自写最小形态：

```
## 路 A · 语句块（远层慢、近层快；顺序＝从底到顶）
h_parallax sky_drift:
    "images/bg/far.png"   0.01   # 远：每秒滚过 1% 宽
    "images/bg/fore.png"  0.06   # 近：每秒滚过 6% 宽
    direction "left"             # 只认 "left"/"right"
    render_delay 0.02            # 默认 0.01；调大更省但更跳

label start:
    scene sky_drift              # 之后当一张普通静图用

## 路 B · 类构造（可叠加任意 Transform 关键字，但 crop 例外）
image sea = HParallax(("bg/a.png", 0.01), ("bg/b.png", 0.05),
                      matrixcolor=TintMatrix((1,1,1,0.9)))
```

**它走引擎哪个口**：`HParallax` 是**继承 `Transform` 的 CDD（自绘 displayable）**，不是 ATL、也不是新增显示层。核心是 `render()` 里逐层 `layer.update(at)`（用 ATL 时基 `at` 累加位移）→ 把该层图样在 x 轴**重复平铺**填满 width → 末尾 `renpy.redraw(self, render_delay)` 自订重绘节拍。自定义语句块经 `renpy.register_statement(block=True)` 注册，`execute_init` 里调 `renpy.image(name, HParallax(...))`——即"声明期登记成一张 image"，与总纲语句扩展契约同源（见 `skills/renpy-extend/references/statement-extension.md`，本卡不复述）。

**官方 ATL 能不能替（取舍判据）**：单层无尽横滚官方 ATL 就够——`Viewport`（本机 SDK 实证 [DOC:screen_python.html]）＋对内部图做 `xpos/线性补间`＋`im.Tile` 平铺。但"多层、每层不同速度、自动 x 轴无缝平铺、免接缝"用纯 ATL 要自己堆 N 个 Viewport＋并行补间＋Tile＋时间累加，冗长易错。⇒ 件的真实增量＝**速度档位化 + 自动平铺 + 接缝处理**；只需单层平移就别引第三方件。

## 出处
上游 MIT 件源码 `parallax_ren.py`（render/redraw/平铺逻辑）与 `cds.rpy`（`register_statement`）；README 声明"仅兼容 **Ren'Py 8.1+**"、`render_delay` 默认 0.01、`direction`/`height`/`width` 默认值、"extends Transform…specifying `crop` will raise an Exception"。[WEB:https://github.com/Foxcapades/renpy-horizontal-parallax] 官方原生对照：`Viewport` [DOC:screen_python.html]、`im.Tile`/`im.Crop` [DOC:im.html]。帧价对照 `techniques/perf--帧率价目表-贵的是每帧重算不是效果本身.md`（其"视差多层＝中等，近/远景各约 −12%"）。

## 验证状态
⚠️ **未实机跑**（并行期禁启引擎）：调用面/参数/继承 Transform/禁 crop/render_delay/版本 8.1+ ＝ ✅ 一手读上游源码与 README；"at 累加＋x 轴平铺"＝ ✅ 读件源码；官方 ATL 替代可行性＝ 🔧 作者建议（据官方 `Viewport`/`im.Tile` 存在推得）。**实际帧率数字＝❓ 未本机实测**（不给假数）。

## 反例
- 传 `crop=` → 件内部就用 crop 做裁剪边界，重复给**抛异常**；要裁剪尺寸请用 `width/height` 参数。
- 速度写成 `5` 或 `-1` → 越界 0.0–1.0 **抛异常**；它是"每秒滚宽百分比"不是像素/秒。
- 上层用不透明 JPG 铺满 → 盖死下层，视差看不出；**除最底层外都该带透明（PNG）**。
- `direction` 传 `0`/`"L"` 等非 `"left"/"right"` 字符串 → 抛异常。
- 把 render_delay 设 0（想"越平滑越好"）→ 每帧 `renpy.redraw(self,0)`＝满帧重铺所有层，是价目表里"每帧重算"的贵法；视差是"中等"档不是免费。
- 源图尺寸与 width/height（默认 `config.screen_*`）不一致 → 平铺接缝错位。

## 升级条件
真机复测出各 render_delay/层数曲线后，把"中等档"补成本件专属帧价；若件对 `crop`/速度边界有改动即重验；与 L-SHADER-A 星空卡、`staging--条件切图…` 合并成"背景动效选型与代价"总卡时统一收口。
