# shader 三问与混合模式类型铁律

> 2026-09-09 批 D 路产出（官方文档一手 + 沙盒实测 + 从 MIT 仓重写），主代理收口落地。

## 适用场景
要给演出加 shader（描边、波动、CRT、法线打光、PC-98 量化之类），或注册自定义混合模式。

## 做法
写/接任何 shader 前先答**三问**：
1. **时间从哪来**：优先让 ATL 把时间喂给 uniform（`at` 值），**不要裸用引擎时间**；这样 shader 才能被暂停、回滚、读档正确控制
2. **边缘从哪来**：`mesh True`（或 `(nx, ny)`）+ `mesh_pad` + 纹理 wrap 三件套一起给，否则必现边缘撕裂
3. **能力从哪来**：先探测渲染能力再决定走 shader 还是 fallback（Web/老显卡/软件渲染）

配套两条铁律：
- `blend="档名"` 只吃字符串档位名（normal/add/multiply/min/max），`gl_blend_func=(六元组)` 只吃 GL 常量元组——**类型不能混**，写错不报错但效果全错
- `ShaderPart(private_uniforms=True)` 能防 uniform 串味，**代价是该 part 不能被 ATL 插值**

## 出处
官方文档 `shader_parts`（含 vertex/fragment 优先级槽位表）、`model.html`、`textshaders.html`；`（未公开的内部台账）`（槽位表与 uniform 全集）、`lanes/d-s1`（混合模式类型铁律实测）、`lanes/d-c4`（shader 三问从三个 MIT 仓提炼、已重写）。

## 验证状态
✅ 槽位表与类型铁律官方文档 + 实测双证；⚠️ `private_uniforms` 的插值代价来自文档口径、未逐项实测。适用 Ren'Py 8.x gl2（model-based rendering）。

## 反例
- 直接抄社区 shader 仓的 uniform 名 → 撞名串味（多 part 共用同名 uniform 会互相覆盖）
- 在 shader 里读引擎时间做动画 → 回滚/读档后时间轴错乱、暂停时还在动
- 只给 `mesh True` 不给 `mesh_pad` → 边缘采样越界

## 升级条件
本仓立 `renpy-stage` 技能后，此卡升为该技能的 shader 模块并补 Web 端实测；引擎改 shader part 优先级槽位或 uniform 命名规则时重验。
