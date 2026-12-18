# 右键进游戏菜单只有两个旋钮：`_game_menu_screen` 与 `config.game_menu_action`；旧写的 `config.context_menu` 在 8.5.3 已不存在

## 适用场景

- 想**关掉/接管右键（或 Escape）唤起的菜单**：过场动画、演出段、QTE、
  或者"不允许玩家在剧情中途溜去存档"。
- 抄了一份老配方写 `config.context_menu = None`，**发现完全没作用、也不报错**。
- 想给右键菜单换成自定义界面，或换成"直接暂停游戏"之类的别的动作。
- 排查"我这游戏右键怎么没菜单"——**答案可能就是你没设这两个旋钮**。

不适用：**本卡只覆盖"游戏菜单入口"这一半**。
"禁点击推进""禁跳过""禁快捷键"是另外几套机制，本卡**不含**、
也**不支持**"设了这两个就等于彻底禁交互"这个推论（见"反例"第 5 条）。

## 做法

### 1. 先认清为什么老配方失效

`config.context_menu` 这个配置项在 8.5.3 **已经不存在**——
在引擎源码（`.py`）、公共脚本（`.rpy`）、官方文档三处**均零命中**。
所以写它不会报错（Ren'Py 的 config 对象允许挂任意属性），但**没有任何代码读它**，
是纯粹的静默无效。

⇒ 凡是 7.x 时代、或转述 7.x 的"禁右键菜单"配方，只要出现 `config.context_menu`，
在 8.5.3 上都必须改写。

### 2. 现在的分叉点只有两个

引擎收到"进游戏菜单"这个请求后，走的是这一条链（逐行读到）：

```
_invoke_game_menu():
    若已在菜单里  → 主菜单中则什么都不做；否则 jump _noisy_return（即退出菜单）
    若不在菜单里  → 若 config.game_menu_action 非 None：执行它
                    否则：call_in_new_context('_game_menu')
                            ↓
label _game_menu(*args, _game_menu_screen=_game_menu_screen, **kwargs):
    if not _game_menu_screen: return          ← 第一行就是这个闸门
    ... 否则 show 那个屏 / jump 那个 label
```

所以两个旋钮的语义是：

| 旋钮 | 默认值 | 作用 |
|---|---|---|
| `config.game_menu_action` | `None` | **非 None 时整个接管**：右键执行这个动作，不再走默认菜单流程 |
| `_game_menu_screen` | `None` | 默认流程要打开的屏名或 label 名；**为 None 就直接 return，等于没有菜单** |

**要"关掉右键菜单"**：确保 `_game_menu_screen` 保持 `None` 且 `config.game_menu_action` 保持 `None`。
**要"换成自己的界面"**：`_game_menu_screen = "我的屏名"`。
**要"右键改做别的事"**：`config.game_menu_action = <某个动作>`（它优先级更高，会跳过整个默认流程）。

⚠️ 注意默认值就是 `None`——**官方 GUI 模板里也没有设 `_game_menu_screen`**。
所以"右键没菜单"在裸工程里是**默认行为**，不是配错了。要让右键开存档页，
你得自己显式设这个变量（或设 `config.game_menu_action`）。

### 3. 两个会把你的设置搞回去的地方（这是真正的坑）

**坑 A：`layout.defaults()` 会在特定条件下回填。**

`00layout.rpy` 里 `@layout def defaults()` 的末尾有一段：
若 `_game_menu_screen is None`，且工程里**存在** `save_screen` 这个 label，就把它设成 `"save_screen"`；
否则若存在 `preferences_screen` label，就设成它。

⇒ 判据是**"有没有这两个旧式 label"**，不是"有没有叫 `save` 的屏"。
所以：老工程（带 `label save_screen` / `label preferences_screen`）里你设的 `None` **会被填回去**；
现代 GUI 模板工程（屏名是 `save` / `preferences`，没有那两个 label）则不会触发回填。
另外该函数开头有 `if 'compat' in layout.provided: return`——**兼容模式下整段不执行**。

**坑 B：splashscreen 期间它会被临时置空再还原。**

`00start.rpy` 在进 `_start` 时先把 `_game_menu_screen` 存进 `_old_game_menu_screen`、
置为 `None`，跑完 splashscreen 之后**再还原**。

⇒ 如果你在 splashscreen 相关的 label 里改了 `_game_menu_screen`，**会被这次还原覆盖掉**。
要持久生效，改的时机应在 splashscreen 之后（或改 `config.game_menu_action`，它不受这次存取影响）。

### 4. 还有一条相关的：replay 作用域

`config.replay_scope` 默认是 `{"_game_menu_screen": "preferences", ...}`
——**进"回看片段"时会把这个变量设成 `preferences`**。
⇒ 若你在回看功能里禁了菜单，记得这里也有一份默认值要一起考虑。

## 出处

- `[SDK:renpy/common/00gamemenu.rpy]` — `config.game_menu_action = None` 与
  `_game_menu_screen = None` 的默认值及注释（"What we do on a game menu invocation" /
  "The screen that we go to when entering the game menu"）；
  `_invoke_game_menu()` 的完整分叉；`label _game_menu` 首行
  `if not _game_menu_screen: return` 及其后 show 屏 / jump label 两条分支
- `[SDK:renpy/common/00layout.rpy]` — `@layout def defaults()` 末尾对
  `save_screen` / `preferences_screen` 两个 label 的探测回填，
  以及开头 `if 'compat' in layout.provided: return`
- `[SDK:renpy/common/00start.rpy]` — `_old_game_menu_screen` 的存-置空-还原三步
- `[SDK:renpy/config.py]` — `replay_scope = {"_game_menu_screen": "preferences"}`
- `[SDK:renpy/common/00action_menu.rpy]` — `ShowMenu` 的 `_args` 默认取
  `store._game_menu_screen`，且屏名/label 名都找不到时会试加 `_screen` 后缀
- `[SDK:renpy/ui.py]` — `gamemenus()` 以 `_game_menu_screen=args[0]` 传参
- **`config.context_menu` 不存在的查证**：`.py` + `.rpy` + `doc/` 三通道零命中（8.6.2 四通道复核仍 0/0/0/0；现行旋钮 `config.game_menu_action` 为 0/3/4）
  （按本仓负证据纪律跑齐三通道；参见 `qa--官方-lint-不查-label-可达性…` 与
  `qa--臆造API名黑名单…` 两张卡的四通道口径）
- 社区一手：renpy.cn 掘金批 tid 1236（P1b 登记，原帖属 7.x 时代）——
  其配方第一条腿正是 `config.context_menu`。**本批证实该腿在 8.5.3 已死，并给出替代旋钮。**
- 查重：本仓 `techniques/` 与 `docs/official-extracts/` 此前**无一张卡**说明游戏菜单的入口分叉；
  `config.game_menu_action` 在摘录里只列过名。

## 验证状态

✅ **一手（源码级，8.5.3.26051504 / 2026-09-28）**：
两个旋钮的默认值与语义、`_invoke_game_menu` 分叉、`_game_menu` 首行闸门、
`layout.defaults()` 的回填条件、splashscreen 的存-还原、`replay_scope` 的默认值——
全部逐行读到，可回读复算。`config.context_menu` 不存在为三通道查证，8.6.2 四通道复核仍 0。

❓ **未实机验证**：本批**没有**跑起来观测"设 `_game_menu_screen = None` 后右键确实无反应"、
或"在带 `save_screen` label 的工程里设 None 会被回填"。
判据全部来自静态读码，逻辑闭合但缺运行时反证。
⇒ 落地前请在**你自己的工程**里验一次，尤其要确认该工程是否存在那两个旧式 label。

⚠️ **本卡刻意不给"彻底禁交互"的完整配方**。
禁点击推进、禁跳过、禁快捷键是另外几套机制，本批**未逐一查证其 8.5.3 现状**，
不写进本卡。旧配方里那个"文档查不到的私有变量"路线另有一说，
**不要与本卡混用**（见反例第 6 条）。

## 反例

1. **不要写 `config.context_menu`**。它在 8.5.3 不存在，**不报错也不生效**。
   这是本卡存在的首要理由。
2. **不要以为"设了 `_game_menu_screen = None` 就永远没菜单"**。
   工程里若存在 `save_screen` / `preferences_screen` 这两个旧式 label，
   `layout.defaults()` 会把它填回去。**先确认工程有没有这两个 label 再下结论。**
3. **不要在 splashscreen 阶段的 label 里设它**。`00start.rpy` 会存旧值、置 None、
   跑完再还原——你的设置会被还原冲掉。要持久就在 splashscreen 之后设，或改用
   `config.game_menu_action`。
4. **不要指望 `config.game_menu_action` 会替你开新上下文**。
   官方口径明写 "This does not automatically start a new context - it's up to the action to do that."
   ⇒ 填一个裸 `ShowMenu("save")` 与填 `ShowMenu("save")` 的包装效果不同，
   要菜单语义就得自己用带新上下文的形式。
5. **不要把本卡当成"禁交互全家桶"**。右键菜单只是四个入口之一：
   点击推进、跳过（skipping）、快捷键（keymap）各自另有机制，本卡未覆盖。
   只关菜单**不等于**玩家不能存档——他还能用键盘。
6. **不要把本卡与 tid 1236 那条"私有变量"路线混着抄**。那条配方第一条腿已死、
   第二条腿（隐藏窗口那个私有开关）本批另核过仍在，但**整条配方未按 8.5.3 重做验证**，
   在重做完成前不得当成品使用。
7. **`ShowMenu` 不带参数时依赖 `_game_menu_screen`**。你若把它设成 None，
   界面上任何"裸 `ShowMenu()`"按钮会走进"屏名与 label 名都找不到 → 加 `_screen` 后缀再找 →
   仍找不到则 raise" 的路径，**症状是点按钮直接报错而不是没反应**。
   禁菜单的同时要检查有没有这种裸调用。

## 升级条件

- 若官方重新引入一个总开关式的"禁用游戏菜单"配置，本卡第 2 节可简化；
  升级判据 = `config.py` 里出现语义直接的禁菜单项。
- 待有人把"禁点击 / 禁跳过 / 禁快捷键"三套机制按 8.5.3 逐条查证后，
  本卡应与那三条**合并成一张"过场期间锁住玩家输入"卡**，
  并整体升进 `skills/renpy-script` 的演出章节
  （**技能权威源在 `~\.agents\skills\`，须在能写该目录的会话里做**）。
- 若实机验证补上了"回填/还原"两个坑的复现条件，本卡的 ❓ 应升为 ✅ 并附复现步骤。
