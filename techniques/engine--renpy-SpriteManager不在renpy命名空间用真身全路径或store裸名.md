# engine--renpy-SpriteManager不在renpy命名空间用真身全路径或store裸名.md

## 适用场景

在 `init python` 里写 SpriteManager 小游戏（接东西/粒子/弹幕）继承 SpriteManager 类，或给别的代码写"怎么引用 SpriteManager"的示例时。

## 做法

- 类继承写真身全路径：`class MyGame(renpy.display.particle.SpriteManager):`（init 阶段可用）
- 脚本层用 store 裸名 `SpriteManager` / `Sprite`（引擎经 defaultstore 绑定进 store）
- **不要写 `renpy.SpriteManager`**——`renpy` 模块上没有这个属性，init 阶段直接炸 `AttributeError: module 'renpy.exports' has no attribute 'SpriteManager'`（8.6.2 四通道复核 `renpy.SpriteManager` 仍 0/0/0/0）
- 构造传回调：`renpy.display.particle.SpriteManager(update=self.update_fn, event=self.event_fn)`；`update` 返回"距下次调用的秒数"
  （2026-09-28 掘金批实例内省复证：`hasattr(sm,"update")` 为 **False**——`update` 只是构造参数，**不是方法**，
  写 `sm.update(st)` 会 `AttributeError`；建子件的方法叫 **`create()`**，`sm.add(...)` 同样不存在；8.6.2 四通道复核 `SpriteManager.add`/`SpriteManager.update` 仍 0/0/0/0，类在 [SDK:renpy/display/particle.py:182]、`create` 在 :279）

⚠️ **本卡只管"怎么引用与构造"。若是"粒子/小图放进 screen 就不显示"，看姊妹卡**
`engine--SpriteManager进screen会被复制丢children-置_duplicatable-False才保得住粒子.md`
（含 `x`/`y`/`zorder` 位置字段、`spr.cache.child` 才是真子件、以及 screen 复制机制）。

## 出处

- [SDK:defaultstore.py:180-181] `Sprite = renpy.display.particle.Sprite` 等 store 绑定
- 类本体 [SDK:display/particle.py:182]
- 反例锚点：[SDK:display/minigame.py:26-27] —— minigame.py 已废成 28 行抛异常桩（`Minigame is no longer implemented.`），任何引用"minigame.py 的 SpriteManager"的旧资料都过时了

## 验证状态

✅ 一手实测：沙盒 `bb_sprite_catch.rpy` 第一版写 `renpy.SpriteManager` lint 启动即炸，改全路径后零错误零警告（（内部取证记录，未随库公开）*.txt 四轮留档）。

## 反例

`class BCatchGame(renpy.SpriteManager):` —— 乍看和 `renpy.Render`、`renpy.Displayable` 同构，直觉全错：Render/Displayable 挂在 renpy 命名空间上，SpriteManager 没有。这类"同构直觉"必须逐个验证，不能类推。

## 升级条件

引擎未来版本若把 SpriteManager 提升进 exports 或恢复 minigame.py 实现，此卡作废；升级判据 = `renpy.SpriteManager` 不再抛 AttributeError。
