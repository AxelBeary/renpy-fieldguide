# 给整层套后处理：detached_layers + Layer() 把图层变成可显示对象，采样必须用 v_tex_coord

## 适用场景

- 要给**整个画面**（或一整层）套 CRT / 复古 / 全屏模糊 / 调色一类的后处理，
  而不是给每个立绘、每个背景单独套。
- 要做"画中画"：把一个图层的内容当图片嵌进另一个位置（电视屏幕、监控画面、手机屏、镜子）。
- 从别处（Shadertoy / GLSL 教程 / 其他引擎）抄来一段片元着色器接到 Ren'Py 上，
  **结果画面上下颠倒**，或**立绘四周发黑一圈**。

不适用：只给单个 displayable 加 shader（那不需要层，直接 Transform + shader 就行）；
也不适用透明视频遮罩（那是另一套，只认红通道，见 `staging--Movie的分段靠文件名from指示符…`）。

## 做法

### 一、把一层变成"可以当图片用的东西"

```renpy
define config.detached_layers += [ "crt" ]        # 声明一个游离层
image crt_view = Layer("crt")                      # 该层内容 → 一个可显示对象
```

`config.detached_layers` 的官方语义有两点必须知道：**它不会被 `scene` 语句自动清掉**
（"do not get automatically added to scenes"），并且**永远按 sticky 处理**。
这正是"后处理层"需要的性质——切背景时它不会跟着被清。

要边框/裁切就照官方示例用 `Window` 包一层：

```renpy
image tv = Window(Layer("crt"), background='#000', padding=(10, 10), style="default")
```

### 二、文档明写的三条边界（帖主没讲，比技法更容易坑人）

1. **层内容不参与转场**。官方原话：层显示件"always display their current state"，
   所以**除非转场是打在被显示的那一层上**，否则层里的东西不会跟着 `with dissolve` 之类过渡。
   想要转场就得 `show layer crt with ...`，别打在 `image` 上。
2. **不能把层显示在它自己身上**（官方明说 not supported）。
   即 `Layer("crt")` 这个件不能 show 到 `crt` 层里，会不支持。
3. **`clipping=False` 会被 `config.layer_clipping` 覆盖**。
   该参数控制"内容越界是裁掉还是溢出"，但只要 `config.layer_clipping` 里有这一层的条目，
   参数就被忽略、按那条配置裁。裁切行为对不上时先查这个表。

### 三、shader 侧的两个"静默翻车"

**坑 A：采样坐标变量名必须是 `v_tex_coord`，否则画面上下颠倒。**

Ren'Py 的 gl2 给每个 shader 预置的标准三件套是
`uniform sampler2D tex0` + `attribute vec2 a_tex_coord` + `varying vec2 v_tex_coord`。（8.6.2 默认方言 `glsl=300` 写作 `in vec2 a_tex_coord` / `out vec2 v_tex_coord`，旧写法 `attribute`/`varying` 仍被引擎自动翻译；变量名不变 [SDK:renpy/gl2/gl2shadercache.py:402-417]）
从别处抄来的 GLSL 常用自己的名字或沿用旧式 `gl_TexCoord`，
**接上之后坐标语义与引擎的纹理朝向不一致 ⇒ 上下颠倒**，而且不报错。

若确实需要翻转，**不用自己写**——引擎自带一个现成的 ShaderPart 专干这事：

```renpy
# 引擎内置（定义在 renpy/gl2/live2d.py，名字带 live2d 但功能是通用的）
# "live2d.flip_texture" 的内容就是：v_tex_coord.y = 1.0 - v_tex_coord.y;
```

把它作为 vertex 阶段的 part 叠上去即可。**这是个名字会误导人的官方件**：
按 `live2d.*` 前缀猜，谁都以为只有做 Live2D 才用得上。

**坑 B：采样要取满四通道，片元末尾要乘 alpha。**

社区实测记录（tid 1470）：把采样变量写成三通道（`vec3`）会丢掉 alpha，
表现是**立绘四周发黑一圈**；正解是补回第四条。
这与引擎自己的写法一致——内置 Live2D 着色器的片元就是
`fragment_color = texture(tex0, v_tex_coord) * mask` 这种"整体乘透明度"的形状（8.6.2 的 `glsl=300` 写法；8.5.3 旧方言写作 `gl_FragColor = color * mask.a`）[SDK:renpy/gl2/live2d.py:173-174]。
⇒ 自写片元着色器时，**末尾必须显式乘 alpha**，引擎不会替你乘。

（预乘 alpha 这件事官方另有专章讲颜色矩阵，不属本卡范围，见 `docs/official-extracts/` 的 matrixcolor 页。）

### 四、接回本卡开头的"整屏后处理"

把游戏内容 show 进游离层 → 用 `Layer()` 取出来 → 挂上带 shader 的 transform → 显示到主层。
注意本仓既有铁律：**shader 的时间要由 ATL 喂进 uniform，别裸用引擎时间**，
否则暂停/回滚/读档会错乱（见 `staging--shader三问与混合模式类型铁律.md` 第 1 问）。

## 出处

- `docs/official-extracts/displayables.txt`「Layer Displayables」节 —
  `class Layer(layer, *, clipping=True, **properties)`、"always display their current state"
  与不参与转场那条、"Trying to display a layer on itself is not supported"、
  `config.layer_clipping` 覆盖 `clipping` 那条、以及官方 `Window(Layer("broadcast"))` 示例
- `docs/official-extracts/config.txt` — `config.detached_layers`：
  "layers which do not get automatically added to scenes … always treated as sticky"
- `[SDK:renpy/gl2/gl2shadercache.py]` — 预置的 `tex0` / `a_tex_coord` / `v_tex_coord` 三件套声明
- `[SDK:renpy/gl2/live2d.py:220-227]` — 内置 `live2d.flip_texture` ShaderPart（`v_tex_coord.y = 1.0 - v_tex_coord.y`）；
  同文件片元写法 `fragment_color = texture(tex0, v_tex_coord) * mask`（8.6.2；旧方言 `gl_FragColor = color * mask.a`）佐证"必须自己乘 alpha" [SDK:renpy/gl2/live2d.py:173-174]
- 社区一手：renpy.cn 掘金批 tid 1470（birctreel，把 shader 套到整层的配方与两个坑）
  —— **本批亲回原帖核过标题、状态与代码要点，属实**；并 tid 1805（版主讲自写 shader 无预乘）
- 查重：本仓 `techniques/` 搜 `detached_layers` 此前只在 `config.txt` 摘录里列过名，
  **无一张卡讲怎么用**；既有 shader 卡只覆盖三问与混合模式，不含层、不含翻转、不含四通道

## 验证状态

✅ **一手（文档 + 源码级，8.5.3.26051504 / 2026-09-28）**：
`Layer()` 签名与三条边界、`detached_layers` 的 sticky/不被 scene 清、
预置 varying 名、内置 `live2d.flip_texture` 的内容、片元乘 alpha 的官方写法——均为直接读到（**8.6.2 复核**：live2d 片元已改 `fragment_color`、内置件全标 `glsl=300` [SDK:renpy/gl2/live2d.py:149-174]）。

⚠️ **两条属"社区实测 + 与源码口径一致"，本批未独立复现**：
① 采样变量名写错 ⇒ 上下颠倒（机制由"引擎标准 varying 是 `v_tex_coord`"推出，
未做写错变量的对照实验）；② 写成 `vec3` 丢 alpha ⇒ 四周发黑（引自 tid 1470 作者实测）。

❓ **未实机跑**：本卡没有真正搭出"整层套 shader"并截图验收。
落地前建议按第四节跑一次最小工程，并**先做阳性自证**：
同一份 shader 分别在"用 `v_tex_coord`"与"用自定义坐标名"两种写法下出图对比，
确认颠倒确实由这个变量名引起，再照本卡改。

## 反例

1. **不要指望 `show image crt_view with dissolve` 能给层内容加转场**。
   官方明说层内容永远显示当前状态，转场得打在**被显示的那一层**上。
   这条会让人花很久去查"转场坏了"。
2. **不要用 `Layer()` 去做"把 A 层画进 A 层"**（自嵌）。官方直接标 not supported。
3. **设了 `clipping=False` 却发现内容照样被裁** → 先查 `config.layer_clipping` 有没有这一层的条目，
   有则参数被忽略。**别去改引擎行为，改那张表。**
4. **不要为了修上下颠倒去翻转整个 transform**（`matrixtransform` 之类）。
   那会连带把位置、命中区、子件全翻掉。要翻就只翻纹理坐标，用现成的 `live2d.flip_texture`。
5. **不要因为名字带 `live2d.` 就判定"这跟我的 CRT 无关"**。它是通用的纹理翻转件。
   反过来也别假设它对所有版本的 Live2D 之外的场景都合适——本批只读到它的实现，未测其与其他 part 的叠加顺序。
6. **游离层不是免费的**。它不被 `scene` 清掉，意味着**你得自己负责它的生命周期**：
   切场景、进菜单、重开游戏时若没显式清，旧内容会留在上面。

## 升级条件

- 与 `staging--shader三问与混合模式类型铁律.md` 合并成一张"shader 落地完整清单"
  （三问是前置判断，本卡是"整层后处理"这一具体形态），或两者一并升进 `skills/renpy-extend` 的 L4 显示对象与渲染段。
- 若官方把 `live2d.flip_texture` 改名或提升为通用前缀（如 `renpy.flip_texture`），本卡第三条相应更新；
  升级判据 = 在 `renpy/gl2/` 下搜 `register_shader` 的注册名。
- 若本仓补抽 `docs/official-extracts/matrices.txt`（颜色矩阵/预乘专章），
  本卡"预乘 alpha 不属本卡范围"那句应改为直接指向该摘录页。
