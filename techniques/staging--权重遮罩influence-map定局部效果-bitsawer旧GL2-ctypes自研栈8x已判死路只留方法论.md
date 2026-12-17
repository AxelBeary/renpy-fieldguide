# 权重遮罩 influence-map 决定"效果作用于哪里·多强"：bitsawer 旧 GL2/ctypes 自研栈 8.x 已判死路，只留方法论

> L-SHADER-A 蒸馏（2026-10-10 批）。方法来自 MIT 仓 **bitsawer/renpy-shader**（© 2016 bitsawer，MIT，可吸纳方法·须自写实现·留出处）。
> ⚠️ **可用性先定性**：该仓自带 `pythonlib2.7/ctypes` + `game/shader/gpu/{framebuffer,shaderprogram,texture}.py`、`mesh.py`、`skinnedmesh.py` 的**自研 GL2 栈**，用裸 `glCreateProgram/glShaderSource/glCompileShader/glLinkProgram`（`from OpenGL import GL`）直接驱动 OpenGL，**不走 `renpy.register_shader`**——2.x/GL2 时代产物，**8.x 判死路、不可当包引入**。本卡只抢救它的 **influence map 方法论**。

## 适用场景
想让"风吹头发裙摆、局部染色/透明"只作用于立绘的特定区域，且换区域只换一张图、代码零改动。核心是一张**与主图同比例灰度/RGB 权重遮罩**。

## 做法（方法论 + 8.x 落地两条路）
**遮罩语义（照原仓教学，自述口径）**：亮度＝强度、纯黑＝不作用。原仓把三通道当三种效果开关（示例：红＝风扰动区、绿＝眼、蓝＝嘴），"越亮越强"。素材纪律两条：① **权重图不必满分辨率**（只要比例对，小图省大量运行时内存——图小=解压后驻留内存小）；② **没权重图的对象绝不挂这个 shader**（视觉等价，但白吃纹理与顶点）。

8.x 落地**一律改走官方注册口 `renpy.register_shader`**（[SDK:renpy/gl2/gl2shadercache.py:363]），两条路按效果性质选：
- **局部扭曲**（风/折射）→ 注册带第二纹理的 shader，`variables=` 里加 `uniform sampler2D tex1;`，GLSL 内 `位移 = f(时间, uv) * texture2D(tex1, uv).r`；权重图经 `Model().texture()` 绑成 `tex1`（[SDK:renpy/display/model.py:54,110]）。
- **只是局部染色/透明**（不需逐像素位移）→ **一行 GLSL 都不用写**：`AlphaMask(mask, subject)`（[SDK:renpy/display/layout.py:2364]）或 `im.AlphaMask`（[SDK:renpy/display/im.py:2377]）叠矩阵调色即可。

## 出处
上游：bitsawer/renpy-shader（© 2016 bitsawer，MIT）。8.x 正解件：`register_shader` [SDK:renpy/gl2/gl2shadercache.py:363]、`Model.texture/uniform` [SDK:renpy/display/model.py:54,110,184]、`AlphaMask` [SDK:renpy/display/layout.py:2364]、`im.AlphaMask` [SDK:renpy/display/im.py:2377]；`tex1` 绑定与 uniform 命名 [DOC:model.html]、[DOC:shader_parts.html]。

## 验证状态
⚠️ **未实机跑**：旧栈判死路＝✅一手读码（`gpu/shaderprogram.py` 裸 GL 调用 + `__init__.py:isSupported` 要求 `renpy.config.gl_enable` 且 renderer=="gl"）；influence-map 语义/素材纪律＝✅一手读原仓 `script.rpy` 教学段；AlphaMask/Model 件存在＝✅一手读 SDK。**`tex1` 具体绑定写法＝⚠️推断**（走官方 uniform 命名约定，未在本队实测）；Web/GLES 表现＝❓未证实。

## 反例
- 把该仓当包整体 import 进 8.x 工程 → 自研 ctypes GL2 栈与引擎冲突（判死路，勿试）。
- 给无遮罩的对象也挂 shader → 静默浪费显存/顶点（不报错，视觉还一样）——原仓明训。
- 权重图按主图满分辨率画 → 白白多驻留大量运行时内存（只需比例对）。
- 指望遮罩 alpha 通道做混合 → premultiplied alpha 下"半透明像素混合结果"与画图软件不一致（[DOC:model.html] 明示）；做遮罩一律用纯灰度。

## 升级条件
并入 `renpy-assets` 的"influence/权重图命名与尺寸规格"登记 + `renpy-stage` 的 shader 素材契约；须在 8.x 真机上跑通"带 tex1 的 register_shader"把 `⚠️推断` 转 `✅`；引擎改多纹理绑定或 premultiplied 口径即重验。
