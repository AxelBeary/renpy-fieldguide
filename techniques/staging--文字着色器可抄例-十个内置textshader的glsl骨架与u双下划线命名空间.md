# 文字着色器可抄例：十个内置 textshader 的 GLSL 骨架、`u__` 命名空间与三条硬前置

> L-RPYC 队 2026-10-10 产出。事实源＝官方 8.5.3 `renpy/common/00textshader.rpyc`（无 `.rpy`）经 unrpyc 还原，与随附 `00textshader_ren.py` 明文逐行对齐（本卡行号两侧同值）。补 `skills/renpy-extend/references/displayable-and-render.md` §3「注册入口已一手、无可抄例子」的空缺。并行期未跑引擎，行为类结论标 ⚠️/❓。

> **8.6.2 复核（2026-12）**：8.6.2 给 shader 引入 GLSL 方言（`glsl=300` 新方言 / `glsl=100` 旧方言）。`renpy.register_textshader` 的 kwargs 白名单新增 `glsl`，文档明写 "New text shaders should pass ``glsl=300`` and be written in GLSL ES 3.00" [SDK:renpy/text/shader.py:450-453,460]；内置十件全部已改 `glsl=300` + `in`/`out` + `fragment_color` [SDK:renpy/common/00textshader_ren.py:41-55]。`gl_FragColor`/`attribute`/`varying` 仅属 `glsl=100` 旧方言；未声明方言的部件按 `config.glsl_version`（新游戏 300，兼容 8.5 及更早为 100）处理，引擎在 100/300 间按需互译 [SDK:renpy/config.py:1199]、[SDK:renpy/gl2/gl2shadercache.py:375-390]。本卡第 1 条代码示例已换成 8.6.2 的 300 写法；旧写法要显式 `glsl=100` 或按 300 改写。

## 适用场景
- 要让**逐字形**出场/抖动/融化/被贴图染色，而不是给整个 say 窗套 shader（后者走 `renpy-ui`/`staging--shader三问…`）。
- 自己 `renpy.register_textshader` 造特效，需要知道能声明哪些变量、能拿哪些引擎给的 uniform/attribute、参数怎么从字符串传进来。
- 排查「加了 `{shader=...}` 直接抛异常」「shader 效果在高分屏上位移只有预期的 1/N」。
- 不适用：普通 shader/shader part 的 ATL 插值与混合模式（见 `techniques/staging--shader三问与混合模式类型铁律.md`）；只是想用官方十个内置效果（[DOC:textshaders.html] 已列名，本卡的增量是骨架 + 三条前置 + 单位换算）。

## 做法
1. **十个内置件与骨架形状**（`init -1500 python in textshader:` 一件接一件注册）[SDK:renpy/common/00textshader_ren.py:41,63,100,123,156,193,246,266,302,332]：`typewriter` `dissolve` `slowalpha` `flip` `zoom` `jitter` `offset` `wave` `texture` `linetexture`。可抄的最小骨架只有三段（其余件都换这三段）：
   ```
   renpy.register_textshader("typewriter", glsl=300, include_default=False,
       variables=""" uniform float u_text_slow_time;
                     in float a_text_min_time;
                     out float v_text_min_time; """,
       vertex_200=""" v_text_min_time = a_text_min_time; """,
       fragment_350=""" fragment_color *= step(v_text_min_time, u_text_slow_time); """, doc="""...""")
   ```
   骨架＝`variables`（声明 uniform + `in`/`out`；旧方言 `attribute`/`varying`）+ `vertex_<优先级>`（搬每字形属性或改 `gl_Position`）+ `fragment_<优先级>`（改 `fragment_color`；旧方言 `gl_FragColor`，引擎两向互译）。优先级数字决定与其他 shader part 的拼接次序（官方口径：「以 `vertex_`/`fragment_` 开头、以整数优先级结尾」[SDK:renpy/gl2/gl2shadercache.py:448-449]）：改顶点用 10–40（`texture` 用 `vertex_10`、`flip` 用 `vertex_20`、`zoom` 用 `vertex_25`、`wave` 用 `vertex_40`），慢速出场类用 `vertex_200` + `fragment_350`，`slowalpha` 用 `fragment_325`/`fragment_375` **夹住**主着色结果（先存 `l__color`，后面 `mix` 回来）[SDK:renpy/common/00textshader_ren.py:100-120]。
2. **引擎喂给每字形的量（可直接用的名字）**：uniform 侧 `u_text_slow_time`、`u_text_slow_duration`（＝1/cps，未开慢速时为 0）[SDK:renpy/text/text.py:3012-3017]，`u_text_main`（1.0 主字身 / 0.0 描边与 offset，贴图类件必须 `if (u_text_main == 1.0)` 才不动描边）与 `u_text_to_drawable`/`u_text_to_virtual`/`u_text_outline`/`u_text_offset`/`u_text_depth` [SDK:renpy/text/text.py:2071-2077]；attribute 侧（8.6.2 `glsl=300` 下声明为 `in`/`out`，名字不变）从内置件实际用到的名字取：`a_text_index`（字形序号）、`a_text_min_time`、`a_text_time`、`a_text_center`（字形中心，`flip`/`zoom` 用它做轴心）。⚠️ 这四个 attribute 的**绑定处不在 SDK 随附的 .py/.pyx/.pxi/.c 明文里**（全树检索仅出现在 `00textshader_ren.py` 的 GLSL 串中），名单可用但源头在编译好的扩展里。
3. **单位换算坑（真正的"超采样"在这里，不在转场件里）**：文本可按 drawable 分辨率排字，此时 `oversample = renpy.display.draw.draw_per_virt`，且 `u_text_to_drawable = oversample`、`u_text_to_virtual = 1/oversample` [SDK:renpy/text/text.py:714-733,2076-2077]，开关是 `config.use_drawable_resolution` 与 `config.drawable_resolution_text`（默认皆真，可被环境变量 `RENPY_*` 关掉）[SDK:renpy/config.py:664,667]。⇒ **位移/抖动幅度一律乘 `u_text_to_drawable`**（内置 `jitter`/`offset`/`wave` 三件都这么写：`l__jitter = u__jitter * u_text_to_drawable`），**贴图坐标一律乘 `u_text_to_virtual`**（`texture`/`linetexture` 的 `v__coord`）。漏乘＝高 DPI/缩放下位移量随倍率漂。
4. **参数面与命名空间**：`register_textshader(name, shaders=(), extra_slow_time, extra_slow_duration, redraw, redraw_when_slow, include_default=True, adjust_function, doc, **kwargs)` [SDK:renpy/text/shader.py:380]。kwargs 按前缀分流：`variables`/`glsl`/`fragment_*`/`vertex_*` 转给 `renpy.register_shader("textshader."+name, private_uniforms=True, ...)`（`private_uniforms` 默认 False，这里写死 True [SDK:renpy/gl2/gl2shadercache.py:490]），`u_*` 当 uniform，**其它前缀直接 TypeError** [SDK:renpy/text/shader.py:456-476]。**8.6.2 复核**：`glsl` 也是白名单成员（`glsl=100/300`）[SDK:renpy/text/shader.py:450-453,460]；内置十件已传 `glsl=300`。用户参数写成 `u__xxx`（双下划线），引擎把它展开成 `u_textshader_<名字>_xxx` [SDK:renpy/text/shader.py:289-290,481-482] ⇒ **两个 textshader 用 `|` 组合时同名参数天然不打架**，这也是文档要求「most uniforms should begin with `u__`」的原因 [SDK:renpy/text/shader.py:445-448]。
5. **慢速节奏的两个旋钮**：`extra_slow_time`/`extra_slow_duration`（给该件追加慢时），以及 `adjust_function`——`dissolve`/`flip`/`zoom` 三件都用同一个 `adjust_duration(ts, u__duration, **kw)` 把用户的 `u__duration`（"同时正在变化的字符数"）写进 `ts.extra_slow_duration`，于是 `u__duration=0` 表示逐字瞬变、`10.0` 表示约十个字符同时在化 [SDK:renpy/common/00textshader_ren.py:34-38,88,145,178]。持续动画（`jitter`/`wave`）靠 `redraw=0.0` 要求每帧重绘 [SDK:renpy/common/00textshader_ren.py:224,287]。
6. **接入面**（四层，从粗到细）：`define config.default_textshader = "typewriter"`（全局 opt-in，默认 None [SDK:renpy/config.py:1532]，`init 1500` 时才 `style.default.setdefault(textshader=...)` [SDK:renpy/common/00textshader_ren.py:377-378]）→ 样式属性 `textshader` → `Character(what_textshader=…)` → 行内 `{shader=名:参数}` 标签（[DOC:textshaders.html]）。参数字符串支持 `name:arg1,arg2` 位置式（按注册顺序映射 uniform）、`name:uxx=值` 具名式、`a|b` 组合、`-part` 从部件表里**移除**某件 [SDK:renpy/text/shader.py:266-302,318-325,400-403]。另有一处易忽略的扩展口：`config.textshader_callbacks` 把名字映射成**返回名字的函数**，查找时先过它 [SDK:renpy/config.py:1529]、[SDK:renpy/text/shader.py:353-360] ⇒ 可按平台/设置动态改指某件。

## 出处
- 一手：unrpyc 还原 `00textshader.rpyc`（5,428 B → 342 行明文）与 SDK 随附 `00textshader_ren.py`（9,846 B）对账，代码行全等、差异仅为还原件丢掉注释与许可头；引擎侧事实读自本机 `renpy/text/text.py`、`renpy/text/shader.py`、`renpy/config.py`。还原明文留仓库外工作区，不进仓库。
- 官方文档：[DOC:textshaders.html]、[DOC:shader_parts.html]（内置件展开后的合成 GLSL 与变量名对照）。
- 仓库既有同题：`skills/renpy-extend/references/displayable-and-render.md` §3（只有注册入口）、`docs/facts/deep-customization-map.md` §TextShader 行（口径正确、无配方）。

## 验证状态
- ✅ 一手读码（8.5.3 原读；8.6.2 复核 `glsl=300` 方言、`fragment_color` 与 `in`/`out`）：十个件的注册点与骨架、kwargs 前缀分流、`private_uniforms=True` 写死、`u__`→`u_textshader_` 展开、`adjust_duration` 机制、`redraw=0.0`、参数串四种写法、三条 Text 侧异常、`oversample` 的两个 config 门。
- ⚠️ 存疑（未实测）：四个每字形 attribute（`a_text_time`/`a_text_center`/`a_text_min_time`/`a_text_index`）的声明与文档可见（声明见 [SDK:renpy/common/00textshader_ren.py:47]、[:72]、[:132]、[:203]，使用点如 [:51]；[DOC:shader_parts.html]），但把顶点缓冲写入它们的 Python/Cython 绑定源在 `.py` 明文中未定位（疑在编译扩展内）——不是「SDK 明文查无这四个名字」；`{shader=}` 与 `config.custom_text_tags` 组合做口癖特效——**本批仍未测**，旧库房该行仍留 ❓。
- ❓ 未证实：并行期禁跑引擎，本卡无实跑读数；高 DPI 下漏乘 `u_text_to_drawable` 的位移偏差比例只到机制层。

## 反例
- **三条 Text 侧硬异常，最常见的踩法是"只写标签不 opt-in"**：段上原本没有 shader 时使用 `{shader=...}` 直接 `raise Exception("The shader tag was given, but text shaders are not in use. Consider adding \"define config.default_textshader = 'typewriter'\"...")` [SDK:renpy/text/text.py:1594-1600]；样式给了 `textshader` 而该段此前无 shader 同样 raise [SDK:renpy/text/text.py:345-349]；反过来「已应用再想关掉」也不行——`Textshaders cannot be removed once applied` [SDK:renpy/text/text.py:353-357]。⇒ 要么全局/样式层先开，要么别用行内标签；想做"某些角色才有特效"就在样式层开、用件参数调强弱，而不是逐行开关。
- 别把自定义件的 uniform 写成 `u_xxx`（单下划线）：那会落进共享命名空间，与 `u_text_*` 及其他件相碰；`register_textshader` 只把 `u__` 前缀做名字空间化 [SDK:renpy/text/shader.py:286-290]。
- 别以为 `include_default=True`（默认值）免费：它会把 `config.default_textshader` 组合进来；`typewriter`/`dissolve`/`flip`/`zoom` 四件都显式写了 `include_default=False`，只留 `slowalpha`/`jitter`/`offset`/`wave`/`texture`/`linetexture` 走默认。写自己的"慢速出场"件时照这个取舍，否则双重乘 alpha。
- 别把描边/阴影也拿去乘贴图：不加 `if (u_text_main == 1.0)` 守卫，`texture`/`linetexture` 会把 outline 与 offset 层一起染色（官方两件都带这条守卫 [SDK:renpy/common/00textshader_ren.py:317,351]）。
- 什么时候别用本卡：整窗/整图后处理（走 `Shader` + `detached_layers`，见 `techniques/staging--整层后处理靠detached_layers加Layer件-采样必须用v_tex_coord.md`）。

## 升级条件
- 主代理收口实机跑一条最小链：`define config.default_textshader = "typewriter"` + `{shader=dissolve:u__duration=4}` + 自定义一件 `register_textshader`，取渲染截图后把本卡从「读码 ✅」升「实测 ✅」，并把 `{shader=}` × `custom_text_tags` 的 ❓ 定案。
- 补一条"每字形 attribute 来源"取证：从 `renpy/text/text.py` 的顶点缓冲构造处（或 `_renpy` 扩展符号表）确认 `a_text_min_time`/`a_text_index` 的写入点，把 ⚠️ 升 ✅ 并写进 `skills/renpy-extend/references/displayable-and-render.md` §3。
- 若能确认可用 attribute 名单比本卡四个更全，把名单补进 §3 库房（本卡不重复列全表）。
