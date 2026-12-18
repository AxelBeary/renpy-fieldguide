# 超采样转场是误读：`00sshtransition` 实为 scene/show/hide 自动转场，靠一枚三态旗标收组

> L-RPYC 队 2026-10-10 产出。事实源＝官方 8.5.3 `renpy/common/00sshtransition.rpyc`（无 `.rpy`）经 unrpyc 还原（77 行）与 SDK 随附 `00sshtransition_ren.py`（明文 76 行）逐行对账；本卡行号两侧同值。并行期未跑引擎，行为类结论标 ⚠️/❓。

## 适用场景
- 想「连续 `scene`/`show`/`hide` 之后自动来一次转场」，不愿逐句手写 `with`。
- 排查「给了 show 组却没转场」「转场落在了意料之外的语句上」「同一段落里转场时有时无」。
- 不适用：**真正的超采样**（按 drawable 分辨率排字/贴图）与转场无关，见 `techniques/staging--文字着色器可抄例-十个内置textshader的glsl骨架与u双下划线命名空间.md` 做法 3 与 `techniques/asset--目录级过采样是8.3.0引入而按缩放自动挑档是8.4.0才加的.md`；不适用「把所有跳变点钉成同一个 Dissolve」的配方（`techniques/staging--统一转场配方-全部跳变点钉同一dissolve.md`，本卡补的是它的**机关**与它那条"和 testcase 相克"的成因）。

## 做法
1. **先把名字更正**：件名里的 `ssh` = **s**cene/**s**how/**h**ide，还原明文里没有任何 supersample/oversample 字样 [SDK:renpy/common/00sshtransition_ren.py:22-75]；官方口径同此（[DOC:transitions.html] 该节标题 "Automatic Transitions after Scene, Show, and Hide"，8.2.0 引入 [DOC:changelog.html]）。
2. **暴露面只有一个 store 变量 + 两张可改写名单**（没有新语句、没有屏、没有 Action）：`_scene_show_hide_transition = None` [:41]、`config.scene_show_hide_statements = ["scene","show","hide"]` [:35]、`config.scene_show_hide_end_statements = ["with","window show","window hide","window auto"]` [:38]。用法就一行 `define _scene_show_hide_transition = Dissolve(0.25)` [DOC:transitions.html]、[DOC:store_variables.html]；`_scene_show_hide_transition` 在 `00library.rpy` 的"内置名"清单里被 lint 免检 [:429]，所以 lint 不会提示你它没赋值。
3. **它是一个状态机，不是"每语句各转一次"**：一条全局旗标 `_after_scene_show_hide`（初值 False [SDK:renpy/common/00sshtransition_ren.py:44]）有三态——遇 `scene`/`show`/`hide` 置 True（[:52-60]）；遇 `with`/`window *` 置 False（[:62-64]）；**遇其余任何语句**若仍为 True 就清零并注入一次 `renpy.with_statement(_scene_show_hide_transition)`（[:66-72]）。⇒ 一组只转一次，且**收组点＝组后第一条别的语句**。
4. **三道静默闸**（"我写了却没转"的成因全在这三处）：① 语句所在文件以 `renpy/common/` 开头则**不武装**（`renpy.get_filename_line()[0].startswith("renpy/common/")` [:53]）⇒ 把带 show 的公共宏放进引擎 common 里就永远不触发，放进自己 game 目录才触发；② `renpy.context()._menu` 为真不武装 [:56]（该旗标在进游戏菜单时置真 [SDK:renpy/common/00gamemenu.rpy:90]、在 `_after_load`/`_after_warp`/`_start_store` 清假 [SDK:renpy/common/00start.rpy:109,152,171]）；③ `renpy.game.after_rollback` 为真不注入 [:69] ⇒ 回滚时不会重放这记转场。
5. **与 window auto 的先后是硬编码在 init 优先级里的**：`000window.rpy` 用 `init -1200` 先注册 `_window_auto_callback` [SDK:renpy/common/000window.rpy:25,137]，本件用 `init -1150` 后注册（源码注释自陈"This should run after 00window.rpy, which might need to clear the flag"）[SDK:renpy/common/00sshtransition_ren.py:28-32]。⇒ 同一条 say 上先跑窗口逻辑；窗口 show/hide 把旗标写成 **`None`**（不是 False）[SDK:renpy/common/000window.rpy:79,115]，`if _after_scene_show_hide:` 判 None 为假 ⇒ 本轮不注入，官方示例那句"台词处因为窗口先转场所以不转"就是这么实现的 [DOC:transitions.html]。注意 None 态**不会被复位成 False**，要到下一次 scene/show/hide 才重新置 True。
6. **注入走 `renpy.with_statement`，于是继承它的全部前置与关停**：init 期调用直接 raise、`config.skipping` 时把 trans 压成 None、玩家关掉转场（`preferences.transitions`）同样压成 None [SDK:renpy/exports/statementexports.py:210,230-237,253]。而语句名是在**每条语句 execute 的开头**广播给 `config.statement_callbacks` 的 [SDK:renpy/ast.py:539-548]，`show`=1399、`scene`=1519、`hide`=1593、`with`=1633、`show layer`=1434、`label`=1177、`python`=1227、`jump`=1990、`call`=1680、`while`=2087、`if`=2147 [SDK:renpy/ast.py:1177-2147] ⇒ 转场落点永远在"下一条语句的头上"，`show e; $ x=1; "台词"` 会把这记转场吃进 `$` 那条，而不是你以为的台词条。
7. **可抄的自定义口**：两张名单是普通 Python list，运行期可增删 ⇒ 把 `"show layer"` 之类加进 `scene_show_hide_statements` 就把它变成"组内语句"；反过来，**现状**它不在任何名单里，所以按第 3 条它充当"终止符"。改名单要在 init 期做，且会同时改掉第 6 条的落点语义。⚠️ 未实测。

## 出处
- 一手：unrpyc 还原 `00sshtransition.rpyc` 与 SDK 随附明文 `00sshtransition_ren.py` 两条独立通道对账（还原件只丢注释与许可头，代码行全等）；还原明文留仓库外工作区不进仓库，本卡只总结判据。
- 官方：[DOC:transitions.html]、[DOC:store_variables.html]、[DOC:changelog.html]（8.2.0 "Scene, Show, and Hide Transition" 节）。
- 仓库既有同题：`skills/renpy-script/references/staging-syntax.md` §转场（只给了"开一次转场 + 与测试框架相克"两条，无状态机、无三道闸）、`techniques/staging--统一转场配方-全部跳变点钉同一dissolve.md` §反例（开启后 test 框架 `run Start()` 崩的当轮实测）。
- 易混名：`renpy/common/00director.rpy:343,801` 的 `get_scene_show_hide_statement`/`is_scene_show_hide_editable` 是**Director 可视化编辑 scene/show/hide 语句**的功能，与本件无关 [SDK:renpy/common/00director.rpy:343,801]。

## 验证状态
- ✅ 一手读码：唯一旋钮与两张名单、三态旗标与"一组一次"、三道静默闸、init -1200/-1150 决定的回调先后、None 态由窗口写入且不复位、注入继承 `with_statement` 的 skip/偏好/init 三条规则、语句名在 execute 开头广播（附各语句行号）。
- 🔁 两路独立实证：unrpyc 还原件 ↔ SDK 随附 `_ren.py` 明文逐行对齐。
- ⚠️ 存疑（未实测）：三态旗标在真实交互里的转场落点；改两张名单的效果；`_menu` 为真的边界（游戏菜单 vs `menu` 语句）。
- ❓ 未证实：并行期禁跑引擎，本卡零实跑读数；「开启后测试框架崩」沿用仓库既有一手，本批**未复现**，其成因链（多出的 trans_pause 交互里重入 run 节点）也未复算。

## 反例
- **别按派工字面把它当"超采样转场"去找**（第 1 条）：查无 supersample 字样（8.6.2 四通道复核 0/0/0/0），走错方向会白查一轮渲染层。
- 别指望"每条 show 各淡入一次"：只有组尾一次；要逐条转场就老实写 `with`。
- 别和 `with` 混排进同一组：`with` 属终止符，组尾自动转场直接消失——这是"转场时有时无"最常见成因（第 3 条）。
- 别把带 `show` 的公共宏指望它触发：`renpy/common/` 前缀一律不武装（第 4 条①）；自研库要落在游戏目录。
- 别把它开在跑 testcase 的工程里：仓库既有实测＝开启后官方测试框架 `run Start()` 崩溃；要启用必须先补带转场的 testcase 回归（见 `techniques/staging--统一转场配方-全部跳变点钉同一dissolve.md` §反例）。
- 别把旗标当布尔用：`_after_scene_show_hide` 有 True/False/**None** 三态，自建 statement_callback 里 `is False` 与 `not x` 判出的不是同一件事（第 5 条）。

## 升级条件
- 主代理收口串行实机：一份夹具跑「scene+show 组后接 say / 接 `with` / 接 `$` / 接 label」四种排布，取转场实际落点与帧序列，把第 3、6 条升 ✅。
- 复现并定案 test 框架崩栈链路（开/关 `_scene_show_hide_transition` 各跑一遍 testcase），把"相克"从经验警告升级为可解释约束，并回填 `skills/renpy-script/references/staging-syntax.md`。
- 取一份 statement_callback 注册顺序表（谁在 ssh 之前、谁之后），核 `_menu` 旗标的初始化路径是否会在新 context 上漏初始化（若漏，读 `renpy.context()._menu` 的报错形态要登记——该属性在 `renpy/execution.py` 未见声明，只在 `00gamemenu.rpy`/`00start.rpy` 动态赋值）。
