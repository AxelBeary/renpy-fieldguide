# gui--register_sl_statement的执行体是同名screen语法糖.md

## 适用场景

用 `renpy.register_sl_statement("名", children=N)` 给 screen language 加自定义语句（如虚拟键盘、专用容器），或扫描/审计工程时判断"注册的自定义语句到底执行什么"。

## 做法

- 两个文件配套：`python early` 块内 `renpy.register_sl_statement("b2v_vk", children=0)` 注册（必须放文件首位），再写一个**同名 screen** 提供执行内容
- screen 里裸写 `b2v_vk` 一行即可调用，参数按同名 screen 的参数走
- 配套 `renpy.register_sl_displayable("名", 类, "", 位置).add_property(...)` 可给 displayable 版加属性
- 审计侧：grep 到 `register_sl_statement("X"` 就必须能找到 `screen X`——找不到即断链（给 deep-scan 的识别特征）

## 出处

- 机制一手确认：[SDK:sl2/slparser.py:1043-1130] `CustomParser.parse` 把语句编译为 `SLCustomUse(screen=缺省同名)`——注册名即同名 screen 的语法糖 use
- 沙盒复现：`sandbox/renpy-lab/game/b2v_early_sl.rpy` + `b2v_recipes.rpy`

## 验证状态

✅ 一手：init 断言（注册进 SL 命名空间）+ lint 解析自定义语句零报错 + 源码行号亲验。若未注册就裸写语句，screen 编译必报 unknown statement——正反两面都有据。

## 反例

只写 `renpy.register_sl_statement("vk", children=0)` 不写同名 screen——注册成功但语句是空壳，游戏里什么也不渲染且不报错；以及把注册写进普通 `init python` 而不是 `python early`——screen 编译期找不到语句直接报 unknown statement。两个坑都不在官方 FAQ 里，都踩过才知道。

## 升级条件

SDK sl2/slparser.py 若改掉 SLCustomUse 的缺省同名行为，此卡作废；升级判据 = 该行号段语义变化。
