# 描边 shader 当 hover/选中态：整表参数映射 uniform，同 shader 补间 u_width 即"呼吸"

> L-SHADER-A 蒸馏（2026-10-10 批）。方法来自 MIT 仓 **RenpyRemix/outline-shader**（© 2021 Remix，MIT，可吸纳方法·须自写实现·留出处）；引擎侧注册口已一手核 SDK。
> 与总纲卡 `techniques/staging--shader三问与混合模式类型铁律.md`（时间/边缘/能力三问）配套：本卡是"边缘三件套"在描边上的落地样本，不重复其结论。

## 适用场景
立绘/图标/卡牌要"悬停外发光、选中描边、呼吸高亮"，又不想为每个状态画一整张 hover 图。描边纯靠 alpha 阈值算出来，换颜色/宽度只改参数。

## 做法
**一个 shader + 一张全参数 transform**，参数即 ATL 属性（凡 `u_` 开头且非 `u_renpy` 的 uniform 自动成为 transform 属性，[DOC:transform_properties.html]）：

1. 注册走 `renpy.register_shader`（[SDK:renpy/gl2/gl2shadercache.py:363]），名字别用 `renpy.` 或 `_` 前缀——那是引擎保留段，撞名即串味（[SDK:renpy/gl2/gl2shadercache.py:371]）。自定义前缀如 `myg.outline`。
2. 大段 GLSL 帮助函数（求"最近不透明像素距离"的双层循环、smoothstep 台阶 alpha）放 `fragment_functions=` 槽（[SDK:renpy/gl2/gl2shadercache.py:424]），主逻辑放 `fragment_300=`。`vertex_300=` 留空——**描边是逐片元邻域采样，不改顶点位移，故不需顶点代码**。
3. 调用面（自写最小形态，参数含义照原仓口径）：

```
transform outline(width=8, threshold=0.9, color="#fff", mesh_pad=True):
    mesh True                                  # 边缘扩样要给网格，配合 mesh_pad 垫边防裁
    mesh_pad ((int(width),)*4 if mesh_pad else False)
    shader "myg.outline"
    u_width float(width)
    u_threshold float(threshold)
    u_color Color(color).rgba                  # Color→vec4 uniform 的固定喂法
    u_mesh_pad 1.0 if mesh_pad else 0.0
```

`show x at outline()` 即描边；hover 只在**同一 shader 上换一组参数**，别换 screen 结构。
4. "呼吸"＝对 `u_width`（及台阶比例）在**同一 shader** 上做 ATL 补间（`linear … u_width …` 再 `repeat`）——宽度即动画量，比逐帧贴图省到底。

## 出处
上游：RenpyRemix/outline-shader（© 2021 Remix，MIT）。引擎注册契约一手核 [SDK:renpy/gl2/gl2shadercache.py:363,371,424,484,494]；`mesh`/`mesh_pad`/`u_*` 属性化 [DOC:model.html]、[DOC:transform_properties.html]。

## 验证状态
⚠️ **未实机跑**（并行期禁启引擎）：注册口/保留段/`fragment_functions` 槽＝✅一手读 SDK；`mesh`+`mesh_pad` 组合＝⚠️一手读上游 transform（原仓顶注要求 `config.gl2 = True`）；观感与帧耗＝❓未证实。shader 名正则 `^[\w\.]+$`（非法字符编译期 raise，[SDK:renpy/gl2/gl2shadercache.py:494]）＝✅。

## 反例
- 拿 jpg 背景（无 alpha 通道）做描边 → 阈值基于 alpha，**整图描不出**（静默：描边区恒空）。
- 只 `mesh True` 不给 `mesh_pad` → 外沿描边被原图边界裁掉（总纲卡"边缘从哪来"的具体症状）。
- 每状态新建一个 shader 名 → 撞 uniform 名串味；正解是参数化一套 shader。
- 把补间写在换 screen 结构上 → 每次交互重建 displayable，丢重绘连续性。

## 升级条件
立 `renpy-stage`/shader 模块后并入；上游 `renpy.register_shader` 形参或 `u_` 属性化规则变动即重验；须补 Web/gl2 降级实测（原仓顶注即要求开 `config.gl2`，Web 端能否渲染 ❓）。
