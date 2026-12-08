# 投影星空 starfield 是纯 Python 不是 shader：预生成 Transform 表 + delta-time + 两级剔除 + `NoRollback`

> L-SHADER-A 蒸馏（2026-10-10 批）。方法来自 MIT 仓 **jsfehler/renpy-projection-starfield**（© 2016 Joshua Fehler，MIT，可吸纳方法·须自写实现·留出处）。
> ⚠️ 定性：本仓**没有 GLSL、不调 `register_shader`**——星空是 CPU 逐帧把一张小圆点图 `place()` 成有透视的星隧。别当 shader 写，也别挂进 shader 表。

## 适用场景
主菜单/太空/回忆场景要的"背景活着"：一颗点图扔成有纵深、朝观众飞出的星隧/飞尘，暂停、掉帧、切后台回来都不跳。零 shader、零 gl2 依赖，比 shader 版更兼容。

## 做法
一个 `class Starfield(renpy.Displayable, NoRollback)`，四条骨架（自写最小形态）：

1. **构造期一次性预生成深度表**，运行时只换索引绝不新建对象：
```
self.transforms = [Transform(child=img, zoom=f, alpha=f)
                   for f in ((1 - d/depth) * 2 for d in 由depth递减的等差列)]
```
2. **透视投影**：`factor = perspective / z`；`x = int(star.x*factor)+origin_x`（`origin = config.screen_*  *0.5`）。
3. **按 delta-time 位移**（掉帧不失真）：`delta = st - self.oldst; self.oldst = st`，每帧 `star.z -= abs(delta*speed)`；`z<=0` 即 `_reset_star` 随机重投到最远层。
4. **两级剔除**：`alpha<=0` 直接 `continue`；坐标不在 `0..w / 0..h` 内不 `place`。落幅用 `render.place(transform, x, y)`（只登记位置、不拷像素，比 blit 省）。
5. `visit()` 返回 `self.transforms` ⇒ 引擎能预解码/释放那张点图；`render()` 末尾 `renpy.redraw(self, 0)`（满帧重绘）。
6. ** spawn 范围 `range(-25,25)` 必须 `remove(0)`**：z 或比例近 0 时透视除法炸、正中生成也丑。
7. 混入 `NoRollback`：粒子位置不进回滚缓冲——既省内存，又避免"回滚时星星倒着飞"穿帮。

## 出处
上游：jsfehler/renpy-projection-starfield（© 2016 Joshua Fehler，MIT）。件：`renpy.Displayable`、`renpy.python.NoRollback`、`Render.place`、`renpy.redraw`、`renpy.easy_displayable`（store 别名，[SDK:renpy/exports/displayexports.py:858]）。上游用文件名 `*_ren.py` + 首行文档串 `"""renpy init python:"""` 让引擎把它当 init python 载入（`ren_py_to_rpy`，[SDK:renpy/lexer.py:1728]）——所以裸 `renpy`/`config`/`Transform`/`NoRollback` 无需 import 即可用。

## 验证状态
⚠️ **未实机跑**：Displayable/NoRollback/place/visit 语义＝✅一手读上游+SDK；`_ren.py` 自动载入机制＝✅一手读 SDK（8.5.3）。**该文件载入约定所需最低版本＝❓未证实**（`_ren.py` 为 8.x 特性，具体引入版本未核）；星空技术本体（Displayable+place）7.x 应可用＝⚠️推断。帧耗/Web 表现＝❓未证实。

## 反例
- 每帧在 `render()` 里新建 `Transform(...)` → GC 压力+掉帧；正解预生成表、只换索引（作者注释专为此写）。
- 用固定步长（每帧 `z-=speed`）而非 `delta=st-oldst` → 掉帧时快慢不一、切后台回来瞬移。
- 忘 `remove(0)` → 近 0 深度除法产生极端坐标/闪点。
- 不混 `NoRollback` → 回滚缓冲被粒子灌满，且回滚时"星星倒飞"。
- 把它当 shader 挂 `register_shader` → 根本没有 GLSL 可挂（定性错误）。

## 升级条件
与"节流六法""回滚三写法"两类 CDD 工程纪律合并进 `renpy-stage` 的性能章；颗数应做成可一键降档参数并补低端/Web 实测；若确认 `_ren.py` 载入的最低版本，回填"验证状态"版本项。
