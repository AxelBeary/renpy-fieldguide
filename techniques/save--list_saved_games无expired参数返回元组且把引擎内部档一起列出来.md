# `list_saved_games` 没有 `expired` 参数、返回元组、且会把引擎内部档一起列出来

## 适用场景

- 要自己数存档条数、判断"有没有存档"、给"继续游戏"按钮做显隐、
  或者自己列一个存档清单——总之外部代码要读存档目录的时候。
- 写了 `renpy.list_saved_games(expired=False)` 结果直接
  `TypeError: list_saved_games() got an unexpected keyword argument 'expired'`。
- 存档计数对不上、或者"新档界面"莫名多出一两个看不见的空档。

不适用：只想知道"最新的档是哪个"——那用 `renpy.newest_slot()` 更直接，见下文第 3 条。

## 做法

### 1. 签名里没有 `expired`

8.5.3 的真实签名是：

```
renpy.list_saved_games(regexp=r".", fast=False)
```

- `regexp`：**默认是 `r"."`**（匹配"名字里至少含一个字符"的档），不是"全部"。
  要确定收全，显式传 `".*"`。
- `fast=True`：走快速路径（不读完整元信息），只要名字/存在性时用它，省一次全量反序列化。
- **没有 `expired` 这个参数**。凡在文档、台账、脚本里写 `expired=` 的，都是错的。8.6.2 静态复核：签名 `loadsave.py:504` 仍 `(regexp=r".", fast=False)`，四通道 `expired` 边界 0（CI 唯一子串是 `TimeoutExpired`），原 8.5.3 的 `TypeError` 实测保留
  （本批就是照旧写法传了一次，直接被引擎拒）。

### 2. 返回的是元组列表，不是名字列表

每一项是 **4 元组** `(文件名, 信息对象, 截图件, 修改时间)`。要名字仍得取 `s[0]`（2026-10-10 沙盒实跑 P2a/P10：`[(str, str, ZipFileImage, float)]`，本机 18/20 档全同形；**旧稿记成二元组是错的**）：

```renpy
$ names = [ s[0] for s in renpy.list_saved_games(".*") ]
```

直接 `if "slot1" in renpy.list_saved_games(...)` 永远为假——你在拿字符串跟元组比。

### 3. 🔴 引擎内部档会一起被列出来

实测基线（一个只手动存过两档的干净工程）里，`list_saved_games` 返回的是：

```
_reloadvprobe, _tracesave-3, _tracesave-4, _tracesave-5, _tracesave-6, _tracesave-7, vprobe_normal
```

⇒ **`_tracesave-*` 这类引擎内部档、以及 `_reload` 前缀的档，都在返回列表里。**

后果很具体：**任何"数存档条数"或"有档就显示继续按钮"的逻辑，都会把内部档算进去**，
于是出现"明明一个新档都没有，却显示有 5 个存档"。

修法是用 `regexp` 自己钉一个只匹配玩家档的模式，例如只认纯数字槽位：

```renpy
$ player_saves = renpy.list_saved_games(r"^\d+$")
$ has_save = bool(player_saves)
```

（实战里 `renpy.newest_slot(r"\d+")` 就是这个思路——**给正则，别用默认值**。）

### 4. 顺带定锤一条社区说法：`_reload` 前缀档并不会被跳过

社区有说法称"以 `_reload` 开头的存档不可读/会被跳过"。本批实测：

- `list_saved_games` **会**把 `_reloadvprobe` 正常列出来；
- `renpy.newest_slot()` **返回的就是 `_reloadvprobe`**——它不回避这个前缀。

⇒ **"列举/取最新"这一半已被证否**。至于"能不能被 `renpy.load()` 成功读回"，
本批**未测**，不得据本卡断言。

## 出处

- `[SDK:renpy/loadsave.py]` — `def list_saved_games(regexp=r".", fast=False)` 与
  `def newest_slot(regexp=None)` 的签名及 docstring（"Returns the name of the newest save slot…
  or None if there are no (matching) saves"）
- 本批实例实测（8.5.3.26051504 / Windows / 2026-09-28）：
  ① 照旧写法传 `expired=False` → 引擎抛 `TypeError`，报错原文即本卡第 1 条依据；
  ② 取 `s[0]` 才拿到名字，证明返回元组；
  ③ 基线列表里混着 `_tracesave-3`～`_tracesave-7` 与 `_reloadvprobe`；
  ④ `newest_slot()` 前后两次都返回 `_reloadvprobe`。
- 社区一手：renpy.cn 掘金批 tid 843（天使的遗族）称"`_reload` 开头的档不可读"
  —— **本批在"列举/取最新"层面证否，"不可读"那半未测。**
- 实战旁证（非本卡依据，仅示用法）：本仓 `docs/facts` 之外的调研记录里，
  成品项目用的是 `renpy.newest_slot(r"\d+")` + `renpy.list_saved_games(fast=True)` 组合。
- 查重：本仓 `techniques/` 搜 `list_saved_games` 此前**零命中**。

## 验证状态

✅ **一手（源码级 + 实例实测，8.5.3.26051504 / 2026-09-28）**：
签名、返回形状、内部档混入、`newest_slot` 不回避 `_reload` 前缀——四条均由引擎实际报错或返回值坐实，可复算。

⚠️ **`_tracesave-*` 出现的具体条数与触发条件本批未追**。
基线里有 5 个是实测读数，但"什么操作会多出一个 trace 档"没查，
所以**别把"内部档恰好 5 个"当常量写进代码**，要靠 `regexp` 过滤，不要靠减法。

❓ **`_reload` 前缀档能否被 `renpy.load()` 读回，未测。**

## 反例

1. **不要用默认 `regexp` 做存档计数**。默认 `r"."` 会把所有带名字的档（含内部档）全收进来。
2. **不要用 `len(list_saved_games(...)) > 0` 判"玩家有没有存过档"**。
   引擎自己的 trace 档会让它恒为真。判"玩家档"必须给正则。
3. **不要 `list_saved_games(fast=True)` 之后去读信息对象的字段**。
   快速路径不读完整元信息，字段可能缺；`fast` 只配"我只要名字"的场合。
4. **不要以为 `_` 开头的档会被自动隐藏或跳过**。实测它照列照当最新。
   真要排除得自己写正则。
5. **不要用这个函数去枚举"可删除的档"然后批量删**。内部档被删可能影响引擎自身的
   回滚/追踪机制——**本批未测其后果，别赌**。清档请走官方存档界面的删除动作。
6. **别把 `newest_slot()` 的返回当"玩家最后一个手动档"**。它只是"修改时间最新的槽"，
   实测能返回 `_reloadvprobe`。

## 升级条件

- 若官方给 `list_saved_games` 补上排除内部档的参数（或把内部档挪出同一命名空间），
  本卡第 3 条的"自己写正则"可简化；升级判据 = 读该版 `loadsave.py` 的函数签名。
- 与 `save--define-与对象字段修改都不进存档只有-default-与顶层赋值进.md` 同属 save 主题，
  但机制不同（那是"什么值进档"，这是"怎么读档目录"），**不合并**。
- 若本仓为存档界面建技能（`skills/renpy-ui` 的 file slot 段），本卡第 1~3 条应作为
  该段的"读档目录注意事项"补注进去
  （**技能权威源在 `~\.agents\skills\`，须在能写该目录的会话里做**）。
