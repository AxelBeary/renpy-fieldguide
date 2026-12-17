# L4 显示对象与渲染——视觉最深一层

> 触发条件：要自己写 Displayable、注册/复用 shader、做矩阵调色·变换、图像预处理变体、位图字体、离屏渲染出图时才读这份。
> 适用范围：Ren'Py 8.x（Python 3），锚定 8.6.2 SDK；gl2 model-based rendering 与 shader 分片为 8.x 特性。
> 失效条件：`_shaders.rpym` shader 清单或 register_* 接口变动即复核；SDK 版本绑定 / 180 天。

标注：`[SDK:路径:行号]` / `[DOC:页名.html]`（不带行号）/ ✅一手核实 / ⚠️源码有文档无 / ❓未跑实测。下列名字均经本机 8.6.2 SDK 逐条 grep 回原文核实（存证见台账）。

## 1. Creator-Defined Displayables（CDD）

继承 `renpy.Displayable`（基类 [SDK:renpy/display/displayable.py:130]，导出 [SDK:renpy/exports/displayexports.py:1061]），实现（[DOC:cdd.html]）：
- `render(width, height, st, at)` → 返回 `renpy.Render`；`Render.canvas()` 得 Canvas，在 pygame Surface 上自绘（弧/椭圆未实现；Canvas 有 `get_surface()`）。
- `event(event, x, y, st)` 处理输入；`per_interact()` 每次交互刷新；`visit()` 收集子 displayable 供预测。
- 用途：粒子、小游戏、复杂 widget。
- **self 卫生**：`self` 上禁存 `Render`（存档/回滚 `Can't pickle a Render.`）；Solid/Text 等成员在 `__init__` 建一次、`render()` 只引用；实时玩法必须 `renpy.redraw(self, 0)` 续帧。✅（配方来源：`techniques/minigame--CDM的self上存Render会在存档与回滚序列化时必炸.md` 与 `techniques/minigame--实时玩法必须主动续帧-renpy-默认有变化才重绘.md`，一手 lint 复现）。
- `SpriteManager`/`Sprite` **不是 `renpy.` 模块属性**，init 期用全路径 `renpy.display.particle.SpriteManager`（类本体 [SDK:renpy/display/particle.py:182]），运行期可用裸名。老资料「SpriteManager 在 minigame.py」已作废（`minigame.py` 已退化为抛异常的桩）。✅（`techniques/engine--renpy-SpriteManager不在renpy命名空间用真身全路径或store裸名.md`）。

## 2. Shader（gl2 model-based rendering）

`renpy.register_shader(name, **kwargs)` 定义 [SDK:renpy/gl2/gl2shadercache.py:363]（一手定位，注：地图旧标 :72 为缓存拼接处，8.6.2 注册入口实为 :363）。
GLSL 分 vertex / fragment 两类分片，uniform/attribute/model 声明与 Blend Functions（normal/add/multiply/min/max）见 [DOC:model.html]、[DOC:shader_parts.html]。内置 `Model()` / `GLTFModel` displayable。

8.6.0 起 `register_shader` 还收 `glsl=100|300` 与 `default_*` 关键字；新项目默认 `config.glsl_version = 300`（≤8.5 兼容工程为 100）；内置新增 `renpy.red_to_alpha`（白底 alpha 取自红通道），见 [DOC:shader_parts.html]、[DOC:changelog.html]。

**引擎自带 13 个 shader**（全部以字符串形式集中在 [SDK:renpy/common/_shaders.rpym]，逐名核实 ✅，全 SDK 无 `.glsl`/`.vert`/`.frag` 文件，也无 `common/_shader/` 目录）：

| shader 名 | 行 | 名 | 行 |
|---|---|---|---|
| `renpy.geometry` | :24 | `renpy.alpha` | :197 |
| `renpy.movie_yuv` | :35 | `renpy.ftl` | :204 |
| `renpy.texture` | :54 | `renpy.alpha_mask` | :216 |
| `renpy.blur` | :65 | `renpy.mask` | :230 |
| `renpy.solid` | :141 | `renpy.red_to_alpha` | :192 |
| `renpy.dissolve` | :147 | | |
| `renpy.imagedissolve` | :163 | | |
| `renpy.matrixcolor` | :186 | | |

- **零 GLSL 拿官方效果**：Transform 里直接 `shader "renpy.blur"` / `"renpy.matrixcolor"` / `"renpy.alpha_mask"` / `"renpy.mask"`（[SDK:renpy/common/_shaders.rpym:65,186,216,230]、[DOC:transform_properties.html]）。
- `config.merge_uniforms` [SDK:renpy/config.py:1107]（另见 `_shaders.rpym:250-252` 拼接处）：把 `u_renpy_alpha`/`u_renpy_over`/`u_renpy_matrixcolor` 用 `mul` 合并以合批，解释「matrixcolor + alpha 能进同一批次」。
- **历史坑**：`00shaders.rpy` 故意留空（着色器搬去 `_shaders.rpym` 后，游戏目录残留旧 `00shaders.rpyc` 会造成莫名报错/效果全丢）[SDK:renpy/common/00shaders.rpy:22-24]——升级后异常与解包重建的第一嫌疑。
- **shader 三问与类型铁律**（时间/边缘/能力从哪来；`blend` 只吃字符串档名、`gl_blend_func` 只吃 GL 常量元组；`ShaderPart(private_uniforms=True)` 防串味但代价是不能被 ATL 插值）：配方来源 `techniques/staging--shader三问与混合模式类型铁律.md`。⚠️ `private_uniforms` 插值代价来自文档口径、Web/低配观感与开销 ❓未实测。

## 3. TextShader（逐字形着色）

`renpy.register_textshader` 定义 [SDK:renpy/text/shader.py:380]（一手定位，注：地图旧标 :121 非注册入口）；`common/00textshader_ren.py:41` 处注册内置。用 `{shader=…}` 标签 / `text_shader` 属性（[DOC:textshaders.html]）——让文字本身发光/抖动/渐变，比给整个 say 窗套 shader 精细。与 `config.custom_text_tags` 组合做口癖特效 ❓ 组合可行性未测。

## 4. 颜色矩阵工厂 10 个（零 GLSL 调色）

[SDK:renpy/common/00matrixcolor.rpy] 逐名核实 ✅：`IdentityMatrix`、`SaturationMatrix`:160、`TintMatrix`:197、`BrightnessMatrix`、`OpacityMatrix`:269、`ContrastMatrix`:290、`ColorizeMatrix`:313、`HueMatrix`:363、`InvertMatrix`:392、`SepiaMatrix`:413。
回忆杀=Sepia、中毒=Hue、闪回褪色=Saturation(0)、剪影=Colorize；用 `matrixcolor` 属性或 ATL 插值过渡（[DOC:matrixcolor.html]）。

## 5. 变换矩阵工厂 4 个 + Matrix

`TransformMatrix`:28、`OffsetMatrix`:68、`RotateMatrix`:73、`ScaleMatrix`:78（[SDK:renpy/common/00matrixtransform.rpy] 逐名核实 ✅），搭 `matrixtransform` 属性做 ATL 可插值的 3D 姿态（[DOC:3dstage.html]）。
统一类型 `Matrix`（收 4/9/16 个数）+ `.identity()/.offset()/.perspective()/.rotate()/.scale()`，可 `*` 串联（[DOC:matrix.html]、[DOC:transform_properties.html]）。⚠️ 公开名是 `Matrix`，`Matrix4` 不存在（见 SKILL《查错》）。

## 6. 遮罩与对时 displayable

- `Flatten(d, camera=None)` [SDK:renpy/display/layout.py:2306] ✅：把带 3D 变换的子树压平单层再渲染，修「3D 透视下子元素错位/穿帮」；`Swing` 与展示台官方配套（[DOC:displayables.html]、[DOC:3dstage.html]）。
- `AlphaMask` [SDK:renpy/display/layout.py:2364] + `im.AlphaMask` [SDK:renpy/display/im.py:2377] + `renpy.alpha_mask` shader：用一张图把角色/Logo 挖出来（[DOC:im.html]）。⚠️ **遮罩通道口径**：movie/`im.AlphaMask` 只采样遮罩片**红通道**（跨平台一致），纯灰度 R=G=B 时取红＝取亮度；做遮罩一律用纯灰度，别指望 alpha 通道（一手事实见能力地图附录 I.1）。
- ⚠️ `AdjustTimes`:2176 / `MatchTimes`:2226（[SDK:renpy/display/layout.py] 逐名核实 ✅）——视频/动画与音频、或多动画互相对时的官方原语；两名字 117 页文档零命中，只给 SDK 锚点。

## 7. `im` 图像变换全家桶（可当 displayable 用）

[SDK:renpy/display/im.py] 逐名核实 ✅：`im.Data`:983（base64 内联）、`im.Map`:1664 / `im.Twocolor`:1704 / `im.Recolor`:1745（配色变体：同立绘换阵营色/夜装）、`im.Blur`:1784、`im.MatrixColor`:1831 + `im.matrix`:1898、`im.Tile`:2322、`im.AlphaMask`:2377。
⚠️ `LiveComposite` **不是独立能力**，`layout.py:335` 原文 `LiveComposite = Composite`（[DOC:im.html]、[DOC:changelog6.html]）。

## 8. 字体系统深度

[SDK:renpy/text/font.py] 逐名核实 ✅：`SFont`:167、`MudgeFont`:248、`BMFont`:349（.fnt 位图字体）、`ScaledImageFont`:411、`FontGroup`:823（跨字体回退链）+ `config.font_replacement_map`（假粗体自动换真粗体字族）。多语言字符集兜底、像素风数字用位图字体（[DOC:text.html]、[DOC:config.html]）。
- **字体集合选面（TrueType/OpenType collections）**：字体名可带 `N@` 索引前缀取第 N 个 face（数字在前、紧接 @、再接文件名，0-based，缺省 0），如 `"1@fancy.ttc"`。解析在 load_face [SDK:renpy/text/font.py:641-645]：'index = 0' 为缺省，仅当名字含 @ 才切；'split("@", 1)' 只切第一个 @（文件名里可再含 @）。index 喂 `HBFace`/`FTFace`（:655/:657）。
索引前缀不是数字（含 'abc@' 或名字带 @ 却无数字前缀）则 'int()' 在 try **之外**抛 ValueError（**不会被吞成 fallback 字体**），时点是**首次布局/渲染该文本**；列进 `config.preload_fonts` 的才提前到界面启动 load_fonts()（[SDK:renpy/display/core.py:1014]）。
找不到文件是另一条路径：8.6.2 已无 except IOError 转系统字体分支，`load_face` 只有 `loader.load`，返回 None 直接 raise "Could not find font"（[SDK:renpy/text/font.py:649]、[SDK:renpy/text/font.py:651-652]；报错名含 `N@` 索引前缀）。
[DOC:text.html]（"0-based font index"）；机制不吃扩展名，官方只举 .ttc，.otc 属同类推定；索引越界行为在编译扩展内、未实测（诚实标 ❓）。锚 8.6.2，失效条件：该解析改动或换渲染后端，随主版本复核。

## 9. 显示态/纹理类稀有公开 API 组（E27 主条）

全在 [SDK:renpy/exports/displayexports.py]，逐名核实 ✅：
- `get_texture_size()`:1382（贴图是否超限，对应 `config.max_texture_size`；⚠️文档零命中）、`get_image_bounds()`:1011 + `is_pixel_opaque()`:1049（特效对齐人物/像素级碰撞）。
- `render_to_surface()`:1500 / `render_to_file()`:1551 / `screenshot_to_bytes()`:660（离屏渲染出图：图鉴缩略图、动态 CG、视觉回归基线）。离线取帧验收见 `techniques/tooling--离线取帧法render_to_file做演出验收.md`。
- `get_zorder_list()`:1393 + `change_zorder()`:1403（运行时改层内顺序，不用重 show）。
- 图片态查询组（跨引 L2 演出）：`get_showing_tags()`:207、`get_attributes()`:232、`set_tag_attributes()`:352、`show_layer_at()`:828、`count_displayables_in_layer()`:34。⚠️ **无 `hide_layer_at`**（见 SKILL《查错》），复位用 `show layer master at`。

## 10. 图层增删（跨 L5）

`config.layers` 列表可增删排序；`renpy.add_layer(layer, above=, below=, menu_clear=)` 定义 [SDK:renpy/exports/displayexports.py:1246]。**只能在 init 期**（硬约束，运行时调＝重启炸弹，一手实测见 `techniques/staging--运行时add_layer是重启炸弹-层增删必须init期.md`）。`show layer`（整层挂 transform）与 `add_layer`（增删层）是两回事，前者运行时随便用。
