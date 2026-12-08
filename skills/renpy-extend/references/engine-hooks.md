# L5 引擎钩子——不改源码插手全流程

> 触发条件：要在引擎的启动/交互/回调各阶段挂自己的代码，或要用开发期工具（控制台、检视器、热重载、手柄校准）时才读这份。
> 适用范围：Ren'Py 8.x（Python 3），除 mode_callbacks 在 modes.html 外，回调链均在 config.html 核实。
> 失效条件：`config.*_callbacks` 语义或开发者工具屏名变动即复核；SDK 版本绑定 / 180 天。

标注：`[SDK:路径:行号]` / `[DOC:页名.html]`（不带行号）/ ✅一手核实 / ⚠️源码有文档无 / ❓未跑实测。回调名均在 [SDK:renpy/config.py] 逐个 grep 核实存在 ✅。

## 1. 生命周期回调总表（lifecycle 钩子）

`config` 上的回调列表，append 一个函数即挂上（函数签名各不同，见 [DOC:config.html] 与 [DOC:lifecycle.html]）：

| 钩子 | 触发时机 | SDK 定义 |
|---|---|---|
| `config.start_callbacks` | 游戏启动（game 起始） | [SDK:renpy/config.py:1409] |
| `config.interact_callbacks` | 每次交互开始/重启 | [SDK:renpy/config.py:206] |
| `config.label_callbacks` | 到达任意 label | [SDK:renpy/config.py:376] |
| `config.periodic_callbacks` | 约 20Hz 周期回调 | [SDK:renpy/config.py:301] |
| `config.python_callbacks` | 每次 init 外 Python 块执行 | [SDK:renpy/config.py:510] |
| `config.context_callbacks` | 进入新 context（开局/菜单/replay） | [SDK:renpy/config.py:1604] |
| `config.after_default_callbacks` | default 语句处理后（补数据/迁移） | [SDK:renpy/config.py:1377] |
| `config.mode_callbacks` | 进入模式（start/game/menu，见 modes.html） | [SDK:renpy/config.py:424] |
| `config.python_exit_callbacks` | 引擎退出前 | [SDK:renpy/config.py:1484] |

- `config.label_callbacks` 签名 `(labelname, last_abnormal)`：**True = jump/call/新 context 进入；False = 上一 label 顺序落穿**。做运行时分支埋点（补静态调用图查不到的「玩家实际走到哪」）。✅ 沙盒实测三形态（`techniques/qa--label_callbacks做运行时分支埋点-abnormal区分落穿与跳入.md`，一手实测；触发点 [SDK:renpy/ast.py:1151]，官方测试框架自用 [SDK:renpy/test/testexecution.py:130]）。
- **硬约束**：回调内禁交互、禁抛异常；注册判重防 append 重复；menu 选择本身不置 abnormal。

## 2. 文本过滤与报错接管

- `config.say_menu_text_filters` [SDK:renpy/config.py:359]——对话/菜单文本全局过滤链（脱敏、术语替换的统一入口）。
- `config.exception_handler` [SDK:renpy/config.py:1060]——自定义崩溃 UI（[DOC:config.html]）。

## 3. 角色逐字回调（打字音效/逐字演出）

`Character(callback=...)` 与全局 `config.character_callback` [SDK:renpy/config.py:319]——逐字符回调，做打字音效、逐字显现（[DOC:character_callbacks.html]）。

## 4. 按键重映射

`config.keymap` [SDK:renpy/config.py:86] 重映射「事件名 ↔ keysym」（[DOC:keymap.html]）；改 `config.default_keymap`/`config.keymap` 在 init 期。自定义按键触发 screen 动作用 `key "K_RETURN"`（按键名是位置参数）。

## 5. 手柄生态

`config.pad_bindings` 全映射表 [SDK:renpy/config.py:656]；`GamepadExists(developer=True)`:254、`GamepadCalibrate()`:271、`calibrate(index=None)`:120（[SDK:renpy/common/00gamepad.rpy] 逐名核实 ✅），配 `common/gamecontrollerdb.txt` 设备库。手柄可访问性的官方底座（含校准 UI）。

## 6. 开发者工具（15 项入口，⚠️ 多数屏名 113 页文档零命中，只给源码锚点）

入口集中在 [SDK:renpy/common/_developer/developer.rpym]（文件在位 ✅），检视器在 [SDK:renpy/common/_developer/inspector.rpym]；文档面 [DOC:developer_tools.html]。体检最可直接复用的两块屏：
- `_missing_images`（缺图清单屏）——当体检工具用。
- `_image_attributes`（layeredimage 属性浏览器）。
- 其余：Interactive Director(D)、Reload(Shift+R)、Console(Shift+O)、Variable Viewer、Persistent Viewer、Image Location Picker、Filename List、Image Load Log(F4)、Show Translation Info、Speech Bubble Editor(Shift+B)、Show Filename and Line、Displayable Inspector。
- ⚠️ 这些屏幕的**显示名**多数字文档零命中，引用时以源码锚点为准；具体条目行号未逐行回原文钉死 ❓（地图旧标行号未复核，用前先 grep 该屏名）。

## 7. 控制台 `watch` 族

`Shift+O` 开控制台；内建命令 `watch <表达式>` / `unwatchall` / `stack` / `long` / `short` / `reload` / `save` / `load` / `jump`，配 `renpy.watch()`。`watch` 一个表达式常驻屏幕（比 print 适合调演出时序）。
引擎侧 `TracedExpressionsList` [SDK:renpy/common/00console.rpy:352]、`watch` 处理 [SDK:renpy/common/00console.rpy:882]（一手定位 ✅）（[DOC:developer_tools.html]）。

## 8. 热重载三 API

`renpy.get_autoreload()` / `renpy.set_autoreload()` / `renpy.reload_script`（Shift+R），导出 [SDK:renpy/exports/__init__.py:525-528]，键位 [SDK:renpy/common/00keymap.rpy]（一手核实 ✅）——AI 改完 rpy 后不重启即可见，配「生成-校验」闭环提速（[DOC:developer_tools.html]）。

## 9. 交互循环底层与语句等价物

`ui.interact()`（[DOC:namespaces.html]，⚠️ **不存在 `renpy.interact`**，见 SKILL《查错》）；statement equivalents `renpy.show/hide/scene/jump/call/pause` 与 `renpy.with_statement()`（[DOC:statement_equivalents.html]）；`renpy.transition()`（[DOC:other.html]）。
