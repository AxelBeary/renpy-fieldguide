# 血条补间 animated-value 三件套：按变化量算时长 + warper 查表 + 到值停表（`ExtraAnimatedValue` 是第三方件、非官方）

> L-SHADER-A 蒸馏（2026-10-10 批）。方法来自 MIT 仓 **RenpyRemix/extra-animated-value**（© 2020 Remix，MIT，可吸纳方法·须自写实现·留出处）。
> ⚠️ **定性纠偏**：官方只有 `AnimatedValue`（[SDK:renpy/common/00barvalues.rpy:46]，`class AnimatedValue(BarValue, DictEquality)`）。`ExtraAnimatedValue` / `ValueImage` **不是官方 API**——全 SDK `.py`/`.rpy` 四通道零命中（已带 `AnimatedValue` 阳性对照）。8.6.2 四通道复核：`ExtraAnimatedValue`/`ValueImage` 均 0/0/0/0，阳性对照 `AnimatedValue` 0/3/10/13。当第三方件对待，别在卡里/代码里写成引擎自带。

## 适用场景
血条/进度条/HUD 数值要"掉一滴短动画、掉一半长动画"，曲线可选，动画跑完彻底停（不空转烧帧），数值文本跟着实时变，甚至按档位交叉溶解换图。全部在 `AnimatedValue` 之上补三个件。

## 做法
继承官方 `AnimatedValue`，覆写 `periodic`；三个可独立摘用的小件（自写最小形态）：

1. **按变化量算时长**：`delay = range_delay * (abs(old_value - value) / range)`——变化越大补间越久，观感提升巨大，代码三行。
2. **曲线名做成参数、运行时查表**：`fraction = renpy.atl.warpers[self.warper](base_fraction)`。⚠️ warper 名**构造期不校验**，写错是**运行期 `KeyError`**（表现为动画直接不跑）。
3. **到值即停表**：`periodic(st)` 里先 `start_time is None` 初始化基准、越界钳制；`value == old_value` 直接 `return`（＝None，引擎从此不再调它，零开销）；未追平 `return 0`。**每次都要 `self.adjustment.change(current)`**，否则 `bar`/`viewport` 不跟着走（只改自己不改 adjustment 是新手常见错）。
4. **数值文本另开 `DynamicDisplayable`**，双档节流：静止 `delay=0.1`、追值 `0.02`；格式串直接写 `"{.current_value:.0f}"`（`str.format` 的 `{.attr}` 隐式位置参数直绑实例属性，省一层闭包）。
5. **分档图**：把裸图归一化成 `(图, 阈值)` 对，按 percent 选当前档；跨档那一帧把下一档以 `Transform(img, alpha=ratio)` 叠上去＝段内交叉溶解；`visit()` 交出全部档图供预测。
6. Value 类打 `@renpy.pure`（进 Displayable Reuse 白名单）。

## 出处
上游：RenpyRemix/extra-animated-value（© 2020 Remix，MIT）。官方基类 [SDK:renpy/common/00barvalues.rpy:46]；`renpy.atl.warpers` 查表与 `periodic` 契约 [SDK:renpy/atl.py:51]（`warpers = {}`，`@atl_warper` 按函数名注册 :54-56）；`DynamicDisplayable` [SDK:renpy/display/layout.py:1527]；曲线名单 [DOC:atl.html]。

## 验证状态
⚠️ **未实机跑**：`AnimatedValue` 官方存在与签名＝✅一手读 SDK；`ExtraAnimatedValue` 非官方＝✅四通道负证＋阳性对照；`periodic` 返 None 停表 / `adjustment.change`／warper 查表＝✅一手读上游+官方基类。**"实例须建在使用它的 screen 内"＝⚠️**（上游文件头作者断言，其理据是"靠 screen 重绘替换自身"，机制未逐项实测）。

## 反例
- 把 Value 实例放进 `default`/全局复用 → 引擎跨屏复用同一实例，动画错乱（本卡头号坑）。
- 只更新 `self.current_value` 不调 `adjustment.change()` → 自定义绘制跟着走、但 `bar`/`viewport` 停在旧值。
- warper 名拼错 → 运行期 `KeyError`，动画静默不跑（构造期不报错，易漏）。
- 自定义 Value/Action 不实现 `__eq__`/不加 `@renpy.pure` → 击穿 Displayable Reuse，每帧重建。
- 写成"这是官方 `AnimatedValue` 的内置功能" → 定性错误，`ExtraAnimatedValue` 是第三方扩展。

## 升级条件
立 `renpy-stage`/UI HUD 卡后并入；"实例须建在屏内"须补机制级实测确认或降级为经验；`renpy.atl.warpers` 命名规则或 `AnimatedValue.periodic` 契约变动即重验。
