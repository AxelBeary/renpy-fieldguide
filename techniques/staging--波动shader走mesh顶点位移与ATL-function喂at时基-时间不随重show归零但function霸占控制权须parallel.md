# 波动 shader 走 mesh 顶点位移 + ATL `function` 喂 `at` 时基：时间不随重 show 归零，但 `function` 霸占控制权须 parallel

> 口径注：**卡名里的"走 mesh 顶点位移"是本卡首轮的误读**，正解见 §做法第 1 条（位移在片元 `fragment_300` 改 UV，`mesh=True` 只为取顶点属性）。卡名不改是为了不拆引用链，改名归后续人工。上游 **SoDaRa/RenpyWaveShader**（© 2022 SoDaRa，MIT；已复核 license 首段＝MIT）。方法吸纳、实现自写、留出处。**与 L-SHADER-A 的 `techniques/staging--波动wave的shader集合-…md`（valery 上游、纯片元 UV 位移、不开 mesh）是不同上游、不同实现，勿混**。

## 适用场景
对一张图/一段文字做**水波/热浪/融变(melt)/重影(double)** 这类扭曲动效，且要**时间轴连续**（换幕/回滚后不跳回起点）。它是 L-SHADER-A 那张卡记的主坑（"时间喂 `st` 重 show 归零"）的一个正面解法样本：**改用 ATL 时基 `at` 喂 uniform**。

## 做法
自写示意（不搬上游码）——用 ATL `function` 语句把 shader 参数一次装好并持续喂时间：

```
show image logo:
    parallel:                       # ① 波动：function 永不交权，必须单独并行块
        function WaveShader(period=…, amp=…, speed=…, dir=…)
    parallel:                       # ② 你自己的其它 ATL 照常跑
        linear 3 xoffset 100
```

或把 shader 当文本标签套（件附 `wavey_tag.rpy`，**依赖 Kinetic-Text-Tags 的 `kinetic_text_tags.rpy`**，见 `staging--动效标签…` 卡）。

**走引擎哪个口（全部官方件）**：① `renpy.register_shader("watt.wave", variables=…, vertex=…, fragment=…)`——本机 SDK 实证 [`renpy/gl2/gl2shadercache.py:363` def register_shader；doc 5 页命中＝✅一手]；② 靠 **ATL `function` 语句**驱动；③ 一个 `WaveShader.__call__(trans, st, at)` 在首帧设 `trans.shader='watt.wave'` + **`trans.mesh=True`** + 逐个 `trans.u_*=…`，每帧返回 `advance_shader_time` 续订重绘。⇒ 注册口与总纲 `staging--shader三问与混合模式类型铁律.md` 一致，不重复其结论。

**与 valery 卡的三条正交差异（增量所在）**：
1. **位移在片元改采样坐标、不在顶点**（本卡首轮误读为"顶点位移"，2026-10-10 复核上游 `wave_shader.rpy` 一手纠正：件只给了 `vertex_200="v_coords=a_tex_coord;"` 取顶点属性，sin 位移全部写在 `fragment_300` 里改 UV）：件仍写 `trans.mesh = True`，但那是为了拿 `a_tex_coord` 顶点属性，不是为了让顶点位移。隔壁 valery 上游那条也是片元里挪采样点、明言"不需 mesh"。
2. **时间源＝`at`（动画时基）而非 `st`**：件注释直言"u_time 帧率不够稳"故弃内置 u_time，`trans.u_shader_time = at`。`at` 跨重 show 连续 ⇒ 规避 L-SHADER-A 卡的 `st` 归零跳变坑。
3. **`gl_texture_wrap`** 控边缘采样（防波到边界露黑/接缝），可选。

## 出处
上游 MIT 件 `wave_shader.rpy`：`renpy.register_shader("watt.wave", …)` 的 uniform 集（u_shader_time/period/amp/speed/direction/damp/double/melt/model_size）、`__call__` 首帧置 `shader/mesh/u_*`、`advance_shader_time(trans,st,at): trans.u_shader_time=at`、"uses a time fed from ATL instead of u_time"、"function 永不把控制权交回下面 ATL ⇒ 用 parallel 块"、`wavey_tag` 依赖 kinetic_text_tags。[WEB:https://github.com/SoDaRa/RenpyWaveShader] 官方口 [SDK:renpy/gl2/gl2shadercache.py:363]、[DOC:shader_parts.html]、[DOC:atl.html]（`function` 语句）、`gl_texture_wrap`(py1/doc1＝✅)。姊妹卡：`staging--波动wave的shader集合…`（valery）、`staging--shader三问与混合模式类型铁律`。

## 验证状态
⚠️ **未实机跑**：注册口/`register_shader` 语法＝✅一手读 SDK [SDK:renpy/gl2/gl2shadercache.py:363]；件用 `mesh`+顶点位移/喂 `at`/`gl_texture_wrap`/`function` 不交权须 parallel＝✅一手读上游源码与 README；`at` 时基连续性（`at`＝displayable 自身动画时基，不随重 show 归零）＝✅引擎时基定义。帧价/Web(gl2 兼容)表现＝❓未实测。上游 credits 自述演示图含 Minotaur Hotel sprite、Earthbound 背景"copyrighted to Nintendo"——仅演示、别连图搬。

## 反例
- 把 `function WaveShader()` 和别的 ATL 写**同一顺序块** → `function` 永不返回 None 交权，下面的 ATL 不执行；必须拆 `parallel`（README 主提示）。
- 时间喂 `st` 却想跨幕连续 → 归零跳变（这正是本件用 `at` 的理由；见 valery 卡同坑）。
- 照"开 mesh 才有位移"的旧结论去排查 → 真因往往是 uniform 没每帧更新或时基断了；上游的 sin 位移在片元，默认网格也能动（本卡首轮就把它当成顶点位移，已纠）。
- 以为开了这 shader 就不用管帧预算 → 每帧重算片元采样偏移＝`perf--帧率价目表…`"每帧重算＝贵"档；大面积高频波动最吃帧，静止时该撤 shader/停 redraw。
- 拿上游 credits 里的 Nintendo/Minotaur 演示图当 MIT 素材用 → 那是作者自认"别起诉"的第三方图，非 MIT。

## 升级条件
与 valery 卡合并成"位移 shader 家族：顶点(mesh) vs 片元(UV)"双路线对照；真机补 gl2/Web 与低端 GPU 帧价；若 `register_shader`/`at` 时基语义变动即重验；`wavey_tag` 文本标签路线并入 `staging--动效标签…` 卡统一裁。
