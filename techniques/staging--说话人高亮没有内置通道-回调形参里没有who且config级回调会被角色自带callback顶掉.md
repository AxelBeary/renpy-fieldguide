# 说话人高亮没有一键压暗通道：`config.speaking_attribute` 只给说话人加属性，回调形参里也没有 `who`

## 适用场景

台词出现时把**当前说话角色**保持原亮度、其余立绘压暗（或加描边、抬 z 序）；以及任何"我在 screen / 回调里想知道现在谁在说话"的需求——口型、气泡定位、配音切换同理。

B 站教程把这写成"简单几步"，但它给的抓手名（`_current_character`、`renpy.get_image`）在本版**根本不存在**，照抄会在开发期静默拿到 `None`，成品上表现为"高亮恒不生效"。

## 做法

**① 先接受一个事实：引擎没有"一键压暗其余"的聚焦能力面。** 8.6.2 四通道（`.py` / `common`+`gui`+`launcher` 的 `.rpy`·`.rpym` / 117 页文档 / 换大小写复扫，阳性对照 `character_callback` 同批命中）判语：`dim`／`highlight` 无公开口、`_current_character` 0 命中；`speaking` 族里与本主题直接相关的是 `config.speaking_attribute`（给当前说话角色的图像自动加一个 attribute，[SDK:renpy/config.py:766]、[SDK:renpy/character.py:1335-1338]、[DOC:config.html]），它**不压暗其他立绘**。官方最接近的东西语义还相反——侧影 `renpy.get_side_image` 是"给说话人**加**一个显示"，不是"压暗其余"。读数：`dim` 边界 0/0/0/0、`_current_character` 0/0/0/0；`highlight`/`speaking` 的命中均为注释/参数/散文，不是标识符。

**② 抓手一：回调里没有 `who`，只有 `what`。** 本仓沙盒把回调收到的实参原样打印出来：

```
BL|all_cb_kw|(['args_len','interact','please_ignore_unknown_keyword_arguments','seen_keys','type','what'], 1, ('begin',))
```

剔除探针自己塞进去的两项（`args_len`／`seen_keys` 是我加的），**引擎给的是 `type`／`what`／`interact`／`please_ignore_unknown_keyword_arguments`，位置参数是事件名字符串**（`('begin',)`）。⇒ 想要"谁"，两条正路：

- **`renpy.last_say()`** [SDK:renpy/exports/sayexports.py:324] → `.who`（惰性走 `eval_who` [SDK:renpy/ast.py:606]，写点在 [SDK:renpy/ast.py:1016]），`.image_tag` 才是"该亮谁"的 key；
- **`cb_` 前缀参数**：`Character(..., cb_xxx=…)` 会进 `self.cb_args` 并并入回调 kwargs（本仓实测那条 `please_ignore_unknown_keyword_arguments` 就是这条通道的存在证据）。

⚠️ `last_say()` 官方自带警告："short term"，**⛔ 进存档、⛔ 参与回滚判据**。

**③ 抓手二：屏上立绘 tag 一次拿全。** `renpy.get_showing_tags(layer, sort=True)` [SDK:renpy/exports/displayexports.py:207] → 实测返回 **set**（本沙盒 `{'lab_bg_dark','lab_title'}`）。对比 `renpy.showing(name, layer)` [SDK:renpy/display/image.py:874]：**tag 不在屏上时返回 `None`，不是 `False`**——实测 `showing_absent|None` 且 `showing_absent_is_false|False` ⇒ 写 `if renpy.showing(x) is False` 永远不成立，这是静默失效的经典形。

**④ 回调注册的三条相互不合的规则**（全部本仓实测坐实，一条 say 触发 6 个事件）：

| 注册处 | 实测行为 |
|---|---|
| `Character(..., callback=f)` | 该行 6 次调用 |
| `config.character_callback = g` | **角色自带 callback 时 g 一次都不跑**（0 次）；角色没带 callback 时才跑（+6）——源码裁决点是 `if renpy.config.character_callback:` 只在 callback 为空时生效 [SDK:renpy/character.py:648-649]。⇒ 它是**兜底**，不是"全局钩子" |
| `config.all_character_callbacks.append(h)` | **前置拼接** [SDK:renpy/character.py:656]，且**引擎不去重**：同一函数注册两次 ⇒ 12 次（6×2） |

⇒ 想两头都吃到就走 `all_character_callbacks`；并且清理时**⛔ 假设那张表只有你写的条目**——本探针按名字剔完自己三条后表里还剩 1 条（`callbacks_cleaned|(1, None)`），说明运行期有别处往里追加。

**⑤ 状态位必须 `default`，并且回滚期读数不可信。** 回滚跟踪是**字典级 diff**：`StoreDict.begin()` 存快照、`get_changes()` 把 begin→complete 之间变值的名字写进 entry 的 `stores` 并打 `ever_been_changed` ⇒ 回调里对 store 顶层名字赋值，与 `$` 同一条腿，会被回滚复位 ⇒ 写 `default`（进 roots＝进存档＋进回滚），`define` 只放常量（口径同 [techniques/save--define-与对象字段修改都不进存档只有-default-与顶层赋值进.md]）。
回滚渲染期要短路：`renpy.in_rollback()`（`log.in_rollback() or game.after_rollback`），因为引擎在回滚期刻意降级为 `style["rollback"]` 而避开活计算 [SDK:renpy/character.py:668]（同一处还给 `skipping`／`not interact`／`self_voicing` 各开了一条 `all_at_once = True`，见 `:668`／`:685`）⇒ 抓 `last_say()`／`get_screen()` 的读数在回滚期不可信。

**⑥ 压暗落在哪一层，有两个静默陷阱**（值均本仓实测）：`config.say_layer == "screens"` ⇒ **对话框不吃 master 层的变换**，所以"整层压暗"只暗立绘与背景，不暗文本；而 `config.scene_clears_layer_at_list == True` ⇒ **下一个 `scene` 会把层 transform 清掉**（口径同 AGENTS.md 已登记的"`scene` 会清空 master 层"）。要"只压立绘不压背景"必须把立绘放自造层——且**层增删只能在 init 期**（见 [techniques/staging--运行时add_layer是重启炸弹-层增删必须init期.md]）。

## 出处

- ✅ 一手读 SDK：上列行号，本批逐条现读复核（Ren'Py 8.5.3.26051504）
- ✅ 本仓沙盒实测：探针 [sandbox/renpy-lab/game/bl_probe.rpy](../sandbox/renpy-lab/game/bl_probe.rpy) 的 `bl_speaker` 臂，用例在 [sandbox/renpy-lab/game/bl_testcases.rpy](../sandbox/renpy-lab/game/bl_testcases.rpy)；读数含"回调 kwargs 键面／三处注册的计次／`showing` 返回 `None`／`get_showing_tags` 返回 set／`say_layer` 与 `scene_clears_layer_at_list` 现值"
- ⚠️ 选题触发（⛔ 当证据）：B 站 BV1og4y1T7nS 的分 P「说话人高亮的超级简单教程」
- 相邻不重复：差分与条件位走 [techniques/staging--分层立绘条件位-if-all与when是and合取-lint的obsolete报警是死代码.md]，嘴眼驱动走 [techniques/staging--动态精灵是LayeredImage代码生成器-目录自动归类加说话回调驱动嘴眼素材CC-NC-SA.md]，选中态描边走 [techniques/gui--描边outline-shader当选中态-整表参数映射uniform同shader补间u_width即呼吸.md]

## 验证状态

✅ 一手（源码＋本仓 8.5.3 实测一趟，计次类判据自带"重复注册⇒翻倍"的非零对照）。未实测项：

- ❓ 实际压暗效果帧（`show layer <自造层> at Transform(alpha=…)` 的连带动作与手机变体）——本批只测了 config 现值与层 transform 的清理规则，未出图。
- ⚠️ `DynamicCharacter` 在预测期把 `who` 写成 `"<Dynamic>"` [SDK:renpy/character.py:1651] 的**预测期副作用**（`_side_image_attributes` 被改后 finally 还原）未实测。

## 反例

- ⛔ **`_current_character`**：本仓与 8.6.2 四通道均 0 命中；写了就是 `NameError` 或拿到 `None`。
- ⛔ **`renpy.get_image(name)`**：不存在（同上；8.6.2 边界仍 0，子串命中均为 `get_image_bounds`/`get_image_load_log`；阳性对照 `get_screen`／`image_exists` 命中）。要判"在不在屏上"用 `get_showing_tags`／`showing`，要判"定义过没有"才用 `image_exists`——后者**不等于在屏上**。
- ⛔ **`if renpy.showing(tag) is False`**：`showing` 不在屏时给 `None`（实测），这条恒假。
- ⛔ **把 `config.character_callback` 当全局钩子**：角色一旦自带 `callback` 就整条失效（实测 0 次）。要全局就 `config.all_character_callbacks`。
- ⛔ **回调里裸写 `speaker = x`**：那是函数局部变量，screen 读不到；要写 store 顶层（`store.speaker = x`）并保证它是 `default` 声明过的名字。
- ⛔ **不判 `interact` 就记账**：`empty_window`／NVL／自配音会以 `interact=False` 触发回调（源码在 `:685` 那条分支给它开了 `all_at_once`），回调里必须先 `if not kwargs["interact"]: return`，否则同一条台词计多次。
- ⛔ **拿"开发者模式开着"推"缺图必崩"**（本仓既有结论）：这里的相关点是——高亮判据取不到值时引擎**不报错**，只是不亮，所以"画面没反应"⛔ 等于"没生效的写法"，要靠读数不靠肉眼。

## 升级条件

- 补上"自造立绘层＋说话人压暗＋回滚短路"三段合一的可复用配方（含出图验收），并实测 `DynamicCharacter` 预测期那条 ⇒ 升进 `renpy-script`（演出）或 `renpy-ui` 的一节。
- 出现第二条独立通路撞到"回调无 who ⇒ 必须 `last_say()`"⇒ 标 🔁。
