# 动态精灵是 `LayeredImage` 的代码生成器：目录自动归类 + 说话回调驱动嘴/眼

> L-SHADER-B 蒸馏（2026-10-10 批）。上游 **alexkrob/dynamicsprites**（© 2020 R. Alexander Krob，代码 MIT；**素材另裁见下**）。方法吸纳、实现自写、留出处。

## 适用场景
一个角色有"底图 base × 表情/姿势 pose × 若干叠加层（眼、嘴…）"的大量 PNG 差分，想用一套"按文件夹命名自动归类、运行时自由组合表情/说话动嘴/眨眼"的管线。注意它的定位：**DSM（DynamicSpriteManager）不是新引擎件，而是官方 `LayeredImage` 的自动装配器**。

## 做法
按约定摆好目录（`<角色>/<pose>/base.png` + `<角色>/<pose>/<层名>/…`），初始化 DSM、加角色、加 emote（每个 emote 组若干 `EmoteLayer`），最后 `compile_sprites()` 一次性编译：

```
init python:
    dsm = DynamicSpriteManager('sprites')            # 递归索引该目录
    marj_sprite, mj = dsm.add_sprite('mj', 'marj', 'Marjolaine')   # 返回 Character
    dsm.compile_sprites()                              # 编译成可 show 的 image
label start:
    show marj happy                  # 像普通分层立绘一样用
    mj "嗨。"                         # 说话时嘴层自动 flap
```

**它走引擎哪个口**：`compile_sprites()` 里 `composite = LayeredImage(layer_attributes, at=Transform(zoom=…))` 再 `renpy.image(name, composite)`——**产物 100% 是官方 `LayeredImage`**（`Attribute` 逐层）。"眨眼/说话动嘴"则用**官方 ATL**（`animation.rpy` 里 `transform blinkeyes/flapmouth`：`choice:`、`block:`、`repeat`、`easein/easeout`）套 `DynamicDisplayable`，靠 `Character(callback=…)` 在 `begin/show/slow_done/end` 事件里把角色名塞进 `speaking_characters` 列表来驱动。⇒ **全是官方件拼（LayeredImage + Attribute + ATL + DynamicDisplayable + Character callback + renpy.curry），件只是"扫目录→生成装配代码"的胶水**。

**官方能不能替（取舍判据）**：`LayeredImage` 本身就是官方分层/换装答案（本机 SDK py5、[DOC:layeredimage.html]）。若差分不多，直接官方写 `image marj happy = LayeredImage(...)` / 用 `ConditionSwitch`（见 `staging--美术随状态字典自动换皮…`）即可，**不必引 DSM**。DSM 只在"素材极多、想靠目录命名免手写装配"时省事。

## 出处
上游 `dynamicsprites.rpy`（`DynamicSpriteManager.compile_sprites` 造 `LayeredImage`+`Attribute`、`renpy.list_files()` 索目录、`Character(callback=speaker(...))`）、`animation.rpy`（ATL `blinkeyes/flapmouth/bounce/alertblink` + `DynamicDisplayable` + `renpy.curry`）、`example_init.rpy`（`preferences.text_cps=40` 才让嘴/跳生效）。官方件 [DOC:layeredimage.html]、`DynamicDisplayable`(py7/doc5)、`renpy.curry`。[WEB:https://github.com/alexkrob/dynamicsprites]

**素材层另裁（硬）**：代码 MIT，但 `images/` 下美术是 **CC BY-NC-SA 4.0**（© 2020 UnfinishedCircl，见 images/LICENSE.md）——**禁止商用 + 需署名 + 相同方式共享**，与代码条款不同；拿它的图当占位素材进商业项目＝违约。逐仓条款见 ledger。

## 验证状态
⚠️ **未实机跑**：调用面/编译成 LayeredImage/ATL+DynamicDisplayable+Character callback 机制/`text_cps` 前置/素材 CC-NC-SA ＝ ✅ 一手读上游源码、example 与 images/LICENSE。`LayeredImage`/`Attribute`/`DynamicDisplayable`/`renpy.curry` 官方存在 ＝ ✅ SDK 实证。帧价＝❓（分层图渲染本身按可见层数计费，见 `perf--帧率价目表…`；说话动画每帧重算，未实测）。

## 反例
- 目录不合 `<角色>/<pose>/<层>/<文件>` 约定 → `renpy.list_files()` 归类错位、emote 组不出。
- `preferences.text_cps=0`（默认全字瞬显）→ `slow_done` 回调几乎不触发，**嘴/跳动画看着"死了"**（README/example 明写须 >0）。
- 以为它自带商用素材 → 图是 CC **BY-NC-SA**，商用/改名再分发都越权；代码 MIT 只覆盖 `.rpy/.py`。
- 想把它当"实时换装引擎"逐帧改层 → 它是**声明期 compile**（"compiled statically…keeps RAM usage low"），运行期换组合该走官方 LayeredImage 的 attribute，不是重跑 compile。
- 照抄它的 py2.7 时代痕迹（`config.reject_backslash=False`、"python 2.7 doesn't support defaults after unpacking"）到 8.x 工程 → 语义已变，按需另验。

## 升级条件
与 `staging--美术随状态字典自动换皮-ConditionSwitch…` 合并成"分层立绘装配谱系（手写 LayeredImage / ConditionSwitch / 目录生成器）"；补 `text_cps` 回调触发阈值的真机读数；若确需商用，验证把 CC-NC-SA 素材整体替换后的代码可跑性。
