# Ren'Py 深度自定义能力地图（AI 可读知识文档）

- **文档目的**：供 AI 助手与开发者查阅"Ren'Py 能被深度定制的所有层"，按层给出可直接使用的 API 名与参考文档位置。
- **适用版本**：Ren'Py 8.x（Python 3）。本机技能的语法考证锚定 8.6.2（历史实测/复核标注保留当时版本，如 8.5.3）。
- **事实来源（本地文档集）**：`<RenPySDK>\doc`（2026-12 当前副本 **117 个 HTML**，页眉为 `8.6.2 Documentation`；含 8.x 特性：GLTFModel / Text Shaders / Audio Filters / 3D Stage。2026-09 首次核验时为 113 页、页眉 7.5.3–8.5.3 不一，属历史读数）。
- **交叉验证**：2026-09-08 由独立子代理对照本地文档集逐条核验，见文末"验证记录"。
- **配套技能**：`renpy-ui`（界面）、`renpy-script`（小说→脚本）、`renpy-assets`（资源整理）。

## 0. 给 AI 的使用规则

1. 本文所有 API 名均为精确名称。**锚点制式**：`[SDK:相对 <RenPySDK> 的路径:行号]` 指引擎源码与 `common/` 公共脚本，行号必给到；`[DOC:页名.html]` 指本地文档集页面（不带行号——文档行号不可复现，故一律只给页名）；同一能力多锚点用顿号并列。
2. 写代码前必须先读对应"参考"列指出的页面；本机文档为权威事实源。标 ⚠️ 者为「源码确有但官方文档零命中」或「官方自标 undocumented / obsolete / removed」，此类**只给 SDK 锚点**，不得当作有文档依据的推荐做法。
3. 分层从浅到深排列：能用具浅层方案解决的不上深层。
4. **正文各层是索引级**（关键 API 名 + 指针）；104 条能力的逐条明细（能力名 + 精确 API + 亲验锚点 + 一句用途）在文末**附录 A–G**，勘误、不存在名黑名单与存疑清单在**附录 H**。

## 1. 分层总览

| 层 | 能力 | 核心 API / 入口 | 参考 | 已有技能 |
|---|---|---|---|---|
| L1 | 界面与观感 | `gui.*` 变量、`style`、`screen`、Action/Value、`layout` 布局工厂与主题工厂、`BubbleCharacter`、`size_group` | screens.html, style.html, screen_actions.html, skins.html, bubble.html | renpy-ui |
| L2 | 演出与素材呈现 | ATL、layeredimage、3D Stage、Live2D、Drag&Drop、`move_transitions` 工厂、`Swing`、`atl_warper`、`SplineMotion`、`Revolve`、`When` 家族、`Movie` 遮罩 | atl.html, layeredimage.html, 3dstage.html, live2d.html, drag_drop.html, transforms.html, movie.html | renpy-script(基础) |
| L3 | 语法扩展 | `renpy.register_statement`、`config.custom_text_tags`、Ruby 振假名、`notl_file` | cds.html, custom_text_tags.html, text.html, translation.html | — |
| L4 | 显示对象与渲染 | `renpy.Displayable`、`renpy.register_shader`（引擎自带 13 个）、颜色/变换矩阵工厂、TextShader、`Flatten`/`AlphaMask`/`MatchTimes`、`im` 全家桶 | cdd.html, model.html, textshaders.html, shader_parts.html, matrixcolor.html | — |
| L5 | 引擎钩子 | `config.*_callbacks`、`config.keymap`、Character callback、lifecycle 钩子总表、开发者工具与控制台、热重载 API | config.html, keymap.html, character_callbacks.html, modes.html, lifecycle.html, developer_tools.html | — |
| L6 | 存档/音频/发布/平台 | rollback API、`register_channel`、`build.classify`/`package(dlc=)`、翻译 JSON 往返、`renpy.fetch`、`JSONDB`、存档云同步 | save_load_rollback.html, audio.html, build.html, cli.html, fetch.html | renpy-assets(打包) |
| L7 | 性能与工程诊断 | `config` 性能旋钮全集、profiling 链（`PPP`/`profile_screen`/F3–F8）、内存审计、`register_command` 与 24 个 CLI 子命令、testcase 截图回归 | cli.html, screen_optimization.html, other.html, testcases.html | — |

## 2. L1 界面与观感（renpy-ui 已覆盖）

- 三级定制路线：改"值"用 `define gui.*` 变量（gui.html）→ 改观感换 `game/gui/` 图片与 style（style.html）→ 改"结构"重写 screen（screens.html）。
- **所有特殊 screen 均可整屏重写**：say / input / choice / main_menu / game_menu / navigation / preferences / confirm / nvl 等（screen_special.html）。必需 id：say 界面 `id "what"` 强制（`who`、`window` 为惯例命名）、input 界面 `id "input"` 强制。
- 自定义 Action：继承 `Action` 实现 `__call__`、`get_sensitive`、`get_selected`；数据绑定用 `BarValue` / `FieldValue` / `ScreenVariableValue` / `VariableValue`（screen_actions.html）。
- 进阶：`gui.rebuild()` 重建 GUI、`gui.preference()` 自定义 GUI 偏好项（gui_advanced.html）；语音气泡 bubble.html；侧边立绘 side_image.html。
- 可插拔的布局与主题两层：`layout` 布局工厂（经典↔分组菜单↔滚动存档↔imagemap 图钮皮肤）、主题工厂 + **11 套**官方皮肤、`BubbleCharacter` 气泡对话整套、`size_group` 跨 box 等宽、BarValue 五个新值类、逐角色音量 `SetCharacterVolume`、阅读障碍字体与 `emoji_font`。
- 逐条明细见**附录 A（17 条）**。

## 3. L2 演出与素材呈现

- **ATL / Transform / 自定义转场**：atl.html、transforms.html、transitions.html；Python 侧定义见 trans_trans_python.html。
- **layeredimage**：分层立绘语句 + `LayeredImage` / `LayeredImageProxy`，属性式组合（layeredimage.html）。
- **3D Stage**：`camera` 语句分层运镜、`TransformMatrix` 及其子类自定义矩阵、depth/景深（3dstage.html）。
- **Live2D Cubism**：`Live2D()` displayable 挂官方模型，支持动作淡入与别名（live2d.html）。
- **拖拽**：`Drag` / `DragGroup` 类，可做换装/卡牌/物品栏（drag_drop.html）。
- 其他：`Movie()` 视频精灵（movie.html）、`Sprite` / `SpriteManager` 批量粒子（sprites.html）。
- 转场与动画的机制层（而非只背名字）：`move_transitions` 工厂、`Swing` 3D 翻面、`SubTransition` 区域转场、`MultipleTransition`、`ImageDissolve`/`AlphaDissolve` 遮罩溶解；ATL 侧有 `atl_warper`（内置 **33** 个 warper）、`warp`/`warper_expr`、`SplineMotion` 曲线走位、`Revolve`/`Revolver`；另有 9 个冷门 transform property（`maxsize`/`additive`/`blur`/`nearest`/极坐标/`xpan`/`fps`/`show_cancels_hide`/`point_to`）。
- 逐条明细见**附录 B（31 条）**。
- 本层跨引附录 D 的 E27 主条：`get_showing_tags()` / `get_attributes()` / `set_tag_attributes()` / `show_layer_at()` / `get_image_bounds()` 等。

## 4. L3 语法扩展——发明自己的 Ren'Py 语句

- **Creator-Defined Statements（CDS）**（cds.html）：在 `python early` 块（文件名前缀如 `01xxx.rpy` 保证先加载）里注册：

  ```renpy
  python early:
      def parse_weather(l):
          w = l.simple_expression()
          l.expect_eol()
          return w
      def exec_weather(o):
          renpy.show("bg " + o)
      renpy.register_statement("weather", parse=parse_weather, execute=exec_weather)
  ```

  完整签名（8.5.3 文档逐名核验时为 22 个参数；8.6.2 源码为 23 个，新增第 23 个 `strict_expression=False`，见 [SDK:renpy/statements.py:37-61]）：`renpy.register_statement(name, parse, lint, execute, predict, next, scry, block=False|"script"|"atl"|..., init, translatable, execute_init, init_priority, label, warp, translation_strings, force_begin_rollback, post_execute, post_label, predict_all, predict_next, execute_default, reachable, strict_expression=False)`。
  Lexer 方法：`match / keyword / name / word / image_name_component / string / integer / float / label_name / simple_expression / delimited_python / arguments / eol / expect_eol / expect_block / subblock_lexer / checkpoint / revert / catch_error / error / require`；`renpy_statement()` / `renpy_block()` 可把控制流交回引擎。
- **自定义文本标签**：`config.custom_text_tags`（包裹型）与 `config.self_closing_custom_text_tags`（自闭合型），注册 `{tag}...{/tag}` 函数（custom_text_tags.html）。注意：标签函数可能在预测阶段随时被调用，**不得有副作用、不得依赖游戏状态**。
- `register_statement("")` 可替换 say 语句；Ren'Py 8.5 **在线**文档对该用法附有警示，本地文档集未收录该警示——用前自行评估。
- 逐条明细见**附录 C（5 条）**：官方内置名总表（撞名自检）、Ruby 振假名全套、转义与 `!i`、`config.custom_text_tags`、`renpy.notl_file()`。

## 5. L4 显示对象与渲染——视觉最深一层

- **Creator-Defined Displayables（CDD）**（cdd.html）：继承 `renpy.Displayable`，实现：
  - `render(width, height, st, at)` → 返回 `renpy.Render`；`Render.canvas()` 得到 Canvas 对象，可在 pygame Surface 上自绘（弧/椭圆未实现；Canvas 有 `get_surface()`）。
  - `event(event, x, y, st)` 处理输入；`per_interact()` 每次交互刷新重绘；`visit()` 收集子 displayable。
  - 用途：粒子、小游戏、复杂 widget。
- **Model-Based Rendering（gl2）**（model.html）：`renpy.register_shader` 注册 GLSL shader part（分 **vertex / fragment 两类**，含 uniform/attribute/model 声明；Blend Functions 混合模式有 normal/add/multiply/min/max）；内置 `Model()` / `GLTFModel` displayable；Transform 与模型渲染的交互、Matrix Uniform 均可定制。
- **Text Shaders**（textshaders.html）：`renpy.register_textshader` 对逐字形（glyph）做 shader 特效；`{shader=...}` 标签 / `text_shader` 属性使用。
- **图层**：`config.layers` 列表可增删排序；`renpy.add_layer()` 动态加层（config.html "Layers" 节）。
- 颜色/矩阵：`renpy.color.Color`（color_class.html）、`Matrix`/matrixcolor（matrix.html, matrixcolor.html）。
- 零 GLSL 的调色与姿态：颜色矩阵工厂 **10 个**、变换矩阵工厂 **4 个**；引擎自带 **13 个** 已注册 shader（常用可直接点名的见附录 D）；`Flatten` / `AlphaMask` / `AdjustTimes`·`MatchTimes` 对时；`im` 全家桶可当 displayable 用。
- 逐条明细见**附录 D（14 条 + E27 主条）**。

## 6. L5 引擎钩子——不改源码插手全流程（除 mode_callbacks 在 modes.html 外，均在 config.html 核实）

| 钩子 | 触发时机 |
|---|---|
| `config.start_callbacks` | 游戏启动（game 起始） |
| `config.interact_callbacks` | 每次交互开始/重启 |
| `config.label_callbacks` | 到达任意 label（参数：label；第二参数为 True 表示经 jump/call/进入新 context 到达，False 为其他情况） |
| `config.periodic_callbacks` | 约 20Hz 周期回调 |
| `config.python_callbacks` | 每次 init 外 Python 块执行 |
| `config.context_callbacks` | 进入新 context（开局/菜单/replay） |
| `config.after_default_callbacks` | default 语句处理后（补数据/迁移用） |
| `config.mode_callbacks` | 进入模式（start/game/menu 等，modes.html） |
| `config.python_exit_callbacks` | 引擎退出前 |

- 文本过滤：`config.say_menu_text_filters`（对话/菜单文本全局过滤链）。
- 报错接管：`config.exception_handler`（自定义崩溃 UI）。
- 角色事件：`Character(callback=...)` / `config.character_callback`——逐字符回调，做打字音效/逐字演出（character_callbacks.html）。
- 按键：`config.keymap` 重映射事件名 ↔ keysym（keymap.html）。
- 交互循环底层：`ui.interact()`（namespaces.html）；statement equivalents（`renpy.show/hide/scene/jump/call/pause` 与 `renpy.with_statement()`，statement_equivalents.html）；`renpy.transition()` 见 other.html。
- 除回调链之外，官方还自带一整套**开发期插手能力**：手柄生态（含校准 UI 与 202.8KB 设备库）、开发者工具 15 项、控制台 `watch` 族、热重载三 API、lifecycle 钩子总表。
- 逐条明细见**附录 E（5 条）**。

## 7. L6 存档 / 音频 / 发布 / 平台

- **存档与回滚**（save_load_rollback.html）：`renpy.checkpoint()` / `renpy.block_rollback()` / `renpy.suspend_rollback()` / `renpy.roll_forward_info()` / `renpy.in_rollback()` / `renpy.can_rollback()`；`NoRollback` 类与 `renpy.retain_after_load()`（读档后保留运行态）；`config.save_json_callbacks` 往存档 JSON 写自定义元数据（配合 `renpy.slot_json()` 读）。
- **跨周目数据**：`persistent` 变量与 `MultiPersistent`（persistent.html）。
- **音频**：`renpy.music.register_channel()` 自建通道 + mixer；`renpy.music.set_audio_filter()` 音频滤镜链；`set_pan` / `set_queue_empty_callback` / `set_volume`（audio.html）。
- **打包**（build.html，写在 options.rpy 的 `init python:`）：`build.classify(path, "all"|"windows"|...|None)` 精细收录、`build.archive()` 分卷、`build.package()` 自定义包。
- **平台/生态**：Web 导出（web.html）、HTTPS Updater 自更新（updater.html）、IAP（iap.html）、Achievement（achievement.html）、Android/iOS/ChromeOS 打包配置、splashscreen/presplash 定制（splashscreen_presplash.html）、自机语音 Self-Voicing 定制（self_voicing.html）、翻译框架 translate 语句与字符串翻译（translation.html、translating_renpy.html）。
- 发布与本地化的工程面（本轮新补）：翻译工程 JSON 往返（`extract_strings` ⇄ `merge_strings`）、`update --simulate` 热更验证、`web_build`/`distribute`/`update_old_game`、`build.package(dlc=)` 补丁与 DLC、内置存档云同步、`JSONDB`、`renpy.fetch` 首包瘦身、launcher 即可编程工具链、以及 Web 端输入的官方缓解路径 `WebInput`。（性能与工程诊断已独立成 **L7**，见 §8。）
- 逐条明细见**附录 F（12 条）**。

## 8. L7 性能与工程诊断——把"卡"和"膨胀"变成可定位的量

- **性能旋钮**：`config.image_cache_size_mb` / `max_texture_size` / `mipmap` 族 / `predict_*` 族 / `per_frame_screens` 等 23 项——明细见附录 G。
- **profiling 链**：`PPP()` 嵌入打点（已注入 builtins）、`renpy.profile_screen()`、`config.profile`、内置 `_performance` HUD、F3/F4/F7/F8 四热键——明细见附录 G。
- **内存审计**：`renpy.profile_memory()` / `diff_memory()` / `profile_rollback()` 三件套与 GC 循环引用定位——明细见附录 G。
- **CLI 与旗标**：`renpy.arguments.register_command` 自建子命令、官方 24 个子命令全集、`--trace 1|2` / `--warp` / `--json-dump`、lint 三新旗标、test 旗标——明细见附录 G。
- **视觉回归与诊断面板**：testcase `screenshot` + `--overwrite_screenshots` 基线、GL 能力探测、报错定位覆盖、`get_all_labels()`/`scry()` 等工程 API——明细见附录 G。
- ⚠️ **例外**：`renpy.cache_pin()` / `cache_unpin()` 名称仍在源码中但**官方已移除该能力**，已按拍板口径保留在附录 G 占位并写成“已移除勿用”的负面条目（详见附录 H）。
- 上述五组合计 19 条，逐条明细见**附录 G**。

## 9. 现有技能覆盖矩阵与缺口

| 层 | 覆盖状态 |
|---|---|
| L1 | renpy-ui 完整覆盖（screen 语法速查 + 静态检查脚本） |
| L2 | renpy-script 覆盖 show/scene/音频/ATL 基础演出配方；**layeredimage / 3D Stage / Live2D / Drag 的语法层已由 `staging-syntax.md` §9–§12 四节建档**（2026-10-10 复核订正：旧行"未覆盖"作废，属假缺口）；仍缺的是判定语义与实机配方——分层立绘条件位已落卡，Live2D/3D 实机表现仍 ❓ |
| L3–L5 | **已由 `renpy-extend` 承接**（2026-09-15 批立项，素材取自附录 C 5 条 + 附录 D 14 条+E27 + 附录 E 5 条，含附录 H.1a 臆造名黑名单） |
| L6 | **2026-10-10 状态更新**：存档控制与音频滤镜已得承接（`docs/facts/persistence-api-facts.md` + 4 张 `audio--` 滤镜卡 + `docs/facts/updater-distribution-facts.md`）。**用户 2026-10-16 拍板：发布／打包子域（build／protective／平台导出）整块挂起**——不排期、不施工、不巡检、不派工、不在任何汇报里出现；`skills/renpy-assets/references/release.md` 库房级现状即现行答案。本行是该禁令的唯一登记处（另＋记忆），将来除用户重新放行外不得再把它当缺口呈报 |
| L7 | **已由 `renpy-perf` 承接**（2026-09-15 批立项，素材取自附录 G 19 条；与 `renpy-deep-scan` 的划界：那边管找错与剧情矛盾，这边管找慢、量性能、出指标） |

扩展建议：若项目需要剧情 DSL（L3）、shader 演出（L4）或成品级系统界面（L1+L5），按本机 SKILL.md 规格沉淀新技能，参考文档直接指向 `<RenPySDK>\doc` 对应页。

## 10. 验证记录

> **章节号变更声明（2026-09-12）**：本轮新增 §8「L7 性能与工程诊断」层，故原 §8（覆盖矩阵）→ **§9**、原 §9（验证记录）→ **§10**。历史文件（`（未公开的内部台账）|C-*.md`、`（未公开的内部台账）|C/*`、`交接记录/*`、沙盒 `c_probe.rpy`）中指向旧 §8/§9 的引用按本声明对读，不回改历史记录；§2–§7 与 §0/§1 号未变。

- 方法：所有 API 名与配置变量名先经去标签正则对照 `<RenPySDK>\doc`（113 个 HTML）核验；再由独立子代理逐条交叉复核全部论断（2026-09-08，含 register_statement 全部 22 个参数名、21 个 Lexer 方法名、44 个引用页面存在性、关键 Warning 原文）。子代理指出的 2 处硬伤（`renpy.interact` 应为 `ui.interact`、页面数 113 非 118）与 6 处表述瑕疵（Canvas 写法、say 界面 id 强制范围、say 替换警示出处、shader part 分类、label_callbacks 第二参数语义、mode_callbacks 出处）**均已修正入文**。
- 已知边界：~~`config.overlay_functions` 在本地文档集中不存在（勿使用）~~（**2026-09-14 按附录 H.1b 订正**：文档 0 命中但源码在位且引擎自用，可用、只是未文档化）；Dialogue History 机制在 history.html，新版 `screen history()` 示例代码在 changelog.html；`quick_menu` / `file_slots` 两个 screen 名在本地文档集无记载，故未列入 L1 清单（8.6.2 文档 117 页仍 0 命中；二者定义在 `gui/game/screens.rpy:238/601`，属 GUI 模板代码）。
- **2026-09-12 本轮增补（L1–L7 索引 + 附录 A–H 明细 104 条）**：方法不同于一开始的文档集核验——本轮以**脚本机器回读 + 逐条语义复核**双通道：只读脚本 `_map-fill-anchorcheck.ps1` 从调研报自动抽取全部锚点 token（132 个 SDK + 64 个 DOC，避免手抄错），逐个取回真实行内容 + 最近 `def`/`class` 签名 + docstring 首行；另用五轮定向探针做文档页反向索引（8.5.3 的 113 页全量去标签）、全 SDK `register_command("` 计数、负向词大小写不敏感专项复搜、关键签名逐个取 docstring。**三态裁决**：CONFIRMED / 行号偏移（改真实行号）/ 语义错或不存在（改写或退附录 H）。SDK 锚点 125 HIT / 1 MISS（确为空行）/ 5 NA（原文未给行号，已补）；DOC 锚点 60 页在位 / 4 页名不成立。**本轮不跑引擎实测**，故观感/开销/跨端限制/组合可行性一律标 ❓。详见 `（未公开的内部台账）` 与同目录存证脚本。

---

## 附录：104 条官方内置能力明细

> 一条一行，固定形态：`能力名（精确 API）—— 一句用途。[SDK:路径:行号] / [DOC:页名.html]`。同条多锚点用顿号并列，不折行（保持可 grep）。条数合计 17+31+5+14+5+12+19 = 103，加 E27（拆三处，主条在附录 D）= **104**。

- **附录 A · L1 界面与观感（17 条）**：`layout` 布局工厂、主题工厂与 11 套官方皮肤、`BubbleCharacter` 气泡对话、`size_group`、`Conditional`、`AreaPicker`、BarValue 新值类、Gallery 幻灯片、`alt`/阅读障碍字体/emoji 字体、逐角色音量、`Preference()`、官方免费素材总账。
- **附录 B · L2 演出与素材呈现（31 条）**：转场机制层（`MultipleTransition`、`move_transitions` 工厂、`SubTransition`、`MoveTransition` 分进出缓动）、ATL/warper/样条走位/动画基元、冷门 transform property 组、颜色与变换矩阵、`Particles`、`Movie` 三王牌、`Placeholder`、LayeredImage `When` 家族、`MouseDisplayable`、`Camera()`。
- **附录 C · L3 语法扩展（5 条）**：官方内置名总表（撞名自检）、Ruby 全套、转义与 `!i`、`config.custom_text_tags`、`renpy.notl_file()`。
- **附录 D · L4 显示对象与渲染（14 条 + E27 主条）**：`Matrix(l)`、颜色矩阵工厂 10 个、变换矩阵工厂 4 个、引擎自带 13 个 shader 与 TextShader、`Flatten`、`AlphaMask`、`AdjustTimes`/`MatchTimes`、`im` 全家桶、字体系统；E27 主条（另跨引附录 B 与 G）。
- **附录 E · L5 引擎钩子（5 条）**：手柄生态、开发者工具 15 项、控制台 `watch` 族、热重载三 API、lifecycle 钩子总表。
- **附录 F · L6 存档·音频·发布·平台（12 条）**：翻译工程 JSON 往返、`update --simulate`、`web_build`/`distribute`/`update_old_game`、`build.package(dlc=)`、存档云同步、`JSONDB`、8.5 本地化新开关、翻译期可编程查询、译文拆行与 `pass`、`renpy.fetch` 移动端分包、launcher 即可编程工具链、`WebInput`。
- **附录 G · L7 性能与工程诊断（19 条）**：`config` 性能旋钮全集、图像加载可视化、`PPP()`、F3/F4/F7/F8 四热键、`_performance` HUD、`profile_screen`、screen 优化六条、内存三件套、`register_command`、CLI 子命令全集、全局 flag、lint 三新旗标、test 旗标、testcase 截图回归、GL 探测、报错定位覆盖、缓存钉住（已移除）、工程/元编程 API 组、`renpy director`。
- **附录 H · 勘误、不存在的名字黑名单、存疑清单**（不计入 104 条；H.1a 名字不存在黑名单 / H.1b 文档无但源码有可用名单）。
- **附录 I · B4 核查批口径补正（2026-09-14，不计入 104 条）**：透明视频遮罩只采样红通道（一手事实）、视差正解 `camera at`、菜单整层模糊复位口径与 `hide_layer_at` 不存在负结论。

### 附录 A · L1 界面与观感（17 条）

- ⚠️ `BubbleCharacter(ADVCharacter)`:118 整套气泡对话（+ `bubble_default_properties`:151、`expand_area`:185、`CycleBubbleProperty`:263、`ToggleClearRetain`:301、`SetWindowArea`:320、`GetCurrentDialogue`:346）+ **`Shift+B` 可视化气泡编辑器** —— 台词直接以气泡贴在立绘旁（漫画式演出），社区当**付费插件**卖的东西其实是引擎自带，且官方自带拖拽调框工具。[SDK:renpy/common/00speechbubble.rpy:118,151,185,263,301,320,346]、[SDK:renpy/common/_developer/developer.rpym:78]、[DOC:bubble.html]（⚠️ 文档页含“hit shift+B to display the speech bubble editor”，但**不含类名 `BubbleCharacter`**）
- `SideImage(prefix_tag=None)`:89 + `HasSideImage()`:106 —— 按说话人自动切对话窗口背景/边框；`prefix_tag`（8.x）让同一家族多套 side image 可共存。[SDK:renpy/common/00sideimage.rpy:50,89,106]、[DOC:side_image.html]
- 官方 GUI 布局可插拔层：`layout` 单例（`class Layout()`:36、`layout = _layout = Layout()`:41）+ `@layout`/`provides(kind)`:98 + `defaults`:109 / `button`:159 / `label`:207 / `list`:227 / `classic_main_menu`:312 / `classic_load_save`:320 / `classic_yesno_prompt`:324 / `two_column_preferences`:341 / `one_column_preferences`:345 / `grouped_main_menu`:349 / `scrolling_load_save`:366 / `imagemap_main_menu`:371 / `imagemap_navigation`:380 / `imagemap_preferences`:393 / `imagemap_yesno_prompt`:406 / `imagemap_load_save`:417 / `yesno_screen`:480 —— 不改一个 screen 定义就能整体换 GUI 范式（经典↔分组主菜单↔滚动存档↔imagemap 图钮皮肤）。⚠️ **入口名是 store 级 `layout`，不存在 `config.layout`**（见附录 H）。[SDK:renpy/common/00layout.rpy:36,41,98,109,159,207,227,312,320,324,341,345,349,366,371,380,393,406,417,480]
- 官方主题工厂：`RoundRect(color, small=False)`:35、`OneOrTwoColor(image, color)`:95、`roundrect_based_theme(name, file_prefix, Box=None, frame_png=None)`:101、`ancient()`:429、outline 家族 :531-662、`image_buttons(d)`:716、`image_labels(d)`:732、A White Tulip 家族 :751-1123；配 **11 套**官方皮肤目录（`_theme_amie2`/`austen`/`awt`/`bordered`/`crayon`/`diamond`/`glow`/`marker`/`regal`/`threeD`/`tv`）+ 素材 `_roundrect`（14 文件）/`_outline`（3）—— 一行 `define gui.theme` 之外的真相：官方自带完整皮肤体系与“用圆角矩形贴图造主题”的工厂，换皮/白标可零美术起步。[SDK:renpy/common/00themes.rpy:35,95,101,429,531,716,732,751,1123]、[DOC:skins.html]
- `size_group="名"` style property（引擎侧 `class SizeGroup`:1307 无构造参数，由 `self.style.size_group` 驱动：:1364,1369,1392）—— 跨不同 box 的子元素强制同尺寸（主菜单两列按钮、存档页多个 hbox 等宽等高）的官方解，比手写 `xsize` 稳。⚠️ **不是 `SizeGroup(distribution=None, …)` 那种构造调用**（见附录 H）。[SDK:renpy/display/layout.py:1307,1364,1369,1392]、[DOC:style_properties.html]、[DOC:std-style-property-index.html]、[DOC:screen_special.html]
- `Conditional(condition, true, false)` displayable —— screen 里不写 `if`/`python` 也能分支（可预测、可缓存，性能优于 `if`）。[SDK:renpy/display/behavior.py:2791]、[DOC:conditional.html]
- `AreaPicker` displayable（引擎侧 `class AreaPicker(Container)`:3031，官方在 screens.html 文档化为 `areapicker`）+ 配套的 **Image Location Picker** 开发者工具 —— 拖框选区域直接拿到坐标/尺寸（做点击区域配置、气泡锚点、热区编辑），官方自己用它调 bubble。[SDK:renpy/display/behavior.py:3031]、[SDK:renpy/common/_developer/developer.rpym:54,395,407,425]、[DOC:screens.html]
- Value 家族里的五个新值类：`MixerValue`:446 / `_CharacterVolumeValue`:532 / `XScrollValue`:544 / `YScrollValue`:568 / `AudioPositionValue`:632 —— `bar`/`vbar` 一行接视口滚动与混音器；**逐角色音量滑条官方已有值类**（配合 F8）。[SDK:renpy/common/00barvalues.rpy:446,532,544,568,632]、[DOC:screen_actions.html]
- `Gallery` 内置幻灯片自动播放与任意条件解锁 —— 官方自带“图鉴自动翻页播放”，CG 回放体验直接上一档。⚠️ 源码实现类是名称改写的内部类（`_Gallery…`），**不作为可引用公开名**；`gallery` 也无对应文档页（见附录 H）。[SDK:renpy/common/00gallery.rpy:30,143]、[DOC:displayables.html]
- `alt` 语句（`alt(what, interact=True, **kwargs)`）—— 给 displayable 提供 self-voicing 替代文本，立绘/背景/按钮对读屏用户可读；`interact=True` 在交互瞬间朗读。[SDK:renpy/common/00accessibility.rpy:46,60]、[DOC:self_voicing.html]
- 阅读障碍友好字体机制 `config.font_transforms`（config.py:1023）+ 官方钩子 `_font_transform(font, base_font, charset)`:78、`opendyslexic(f)`:107、`dejavusans(f)`:118，随包字体 `common/_OpenDyslexic3-Regular.woff2`（实测 51,500 B；8.5.3 时随包 `common/_OpenDyslexic3-Regular.ttf` 232.3KB，`config.renamed_files` 把 .ttf 名映射到 .woff2 [SDK:renpy/config.py:1756]）—— 一行注册即让全局字体可按玩家偏好替换（官方在无障碍菜单里就有开关）。[SDK:renpy/common/00accessibility.rpy:78,107,114,118]、[SDK:renpy/config.py:1023]、[DOC:config.html]、[DOC:gui_advanced.html]
- 内置彩色 emoji 字体与两个样式属性 `emoji_font` / `prefer_emoji`（8.x 新）—— 台词/UI 里 emoji 直接彩色显示、可强制走 emoji 呈现（现代社交感文案的官方通道，**免自带字体**：8.6.2 引擎随包 `TwemojiCOLRv0.woff2`（实测 580,072 B；8.5.3 时随包 `TwemojiCOLRv0.ttf` 1484.5KB，经 `config.renamed_files` 把 .ttf 名映射到 .woff2 [SDK:renpy/config.py:1755]））。⚠️ 8.6.2 文档 117 页复核：`Twemoji` 仅见 license.html 的许可条，文档只写两个样式属性；同批阳性对照 `emoji_font` 命中 5 页。[SDK:renpy/common/00style.rpy:174]、[DOC:style_properties.html]、[DOC:std-style-property-index.html]、[DOC:changelog.html]
- 逐角色配音音量：`SetCharacterVolume(voice_tag, volume=None)`:182 / `GetCharacterVolume`:203 / `SetVoiceMute`:154 / `PlayCharacterVoice`:215 / `VoiceInfo`:329 + 官方值类 `_CharacterVolumeValue`:532 —— “某角色声音太响/太小”的官方解（社区常以为是 bug），无障碍菜单可加逐角色滑条。[SDK:renpy/common/00voice.rpy:154,182,203,215,329,429,557]、[SDK:renpy/common/00barvalues.rpy:532]、[DOC:voice.html]
- `renpy gui_images`（从 `gui.rpy` 变量重生成整套 GUI 图片）+ launcher 侧 `generate_gui`（GUI 工厂）—— 换皮工作流闭环：改参数→一键重生成按钮/框体贴图，不用手 P；社区几乎只用 launcher 图形界面。[SDK:renpy/common/00gui.rpy:648]、[SDK:launcher/game/gui7/__init__.py:188]、[DOC:cli.html]
- 官方“皮肤/skins”体系与整页文档 —— 与 `renpy-ui` 的“主题定制”直接对标，官方已有分层：theme → layout → styles。[DOC:skins.html]、[SDK:renpy/common/00themes.rpy]
- 官方内置“免费可复用素材”总账：`blindstile.png`、`squarestile.png`、`_transparent_tile.png`（配 `config.transparent_tile`:320）+ `_roundrect`(14) / `_outline`(3) / `_placeholder`(2) / `_theme_*`(11 套) —— 这些是**引擎许可下可直接用**的 UI/特效贴图（免版权风险起步素材）。[SDK:renpy/common/00library.rpy:320]、[SDK:renpy/common/_developer/developer.rpym:634,635]
- `Preference(name, value=None, range=None)` 总入口（00preferences.rpy:94）—— 一行造开关/滑条，零成本扩展设置页；含 `Preference("font kerning")`、`Preference("self voicing")` 等新名。⚠️ `value` 与 `range` **都是可选参数**（不是必传）。[SDK:renpy/common/00preferences.rpy:94,736]、[DOC:preferences.html]

### 附录 B · L2 演出与素材呈现（31 条）

- `MultipleTransition(list, time_warp=None, **properties)` —— 把若干子转场按 False=旧场景 / True=新场景 / 数字=秒 串成一条（奇数列表），可做“切场景时插一帧自家 logo”（官方源码内即有该示例）。[SDK:renpy/display/transition.py:102-206]、[DOC:transitions.html]
- `Fade(out, hold, in_, old_widget=, new_widget=, widget=, color=, **alpha)` —— Fade 不只是黑场：`old_widget`/`new_widget` 能在转场期间用**界面件**替换新旧场景（做“过场时把 HUD 一起淡掉/淡进”）。[SDK:renpy/display/transition.py:212-264]、[DOC:transitions.html]
- `Dissolve` 的隐藏参数与三个引擎开关 `config.dissolve_shrinks` / `config.dissolve_force_alpha` / `config.mipmap_dissolves` —— 强制纯 alpha 混合（避免 WebGL/移动端变暗）、允许溶解期间缩小贴图省显存、溶解走 mipmap（远景溶解不糊）。[SDK:renpy/display/transition.py:339-432]、[SDK:renpy/config.py:1165]
- `ImageDissolve(image, time, ramplen=8, ramptype="normal", reverse=, alpha=, time_warp=, mipmap=)` —— 用灰度/彩色图当遮罩做**任意形状**溶解（iris、雨刷、碎片、渐变擦除）；GL 端把红通道当 alpha。[SDK:renpy/display/transition.py:435-556]、[DOC:transitions.html]
- `AlphaDissolve(old, new, time, control=, reverse=, mipmap=)` —— `control` 可以是**动起来的 ATL displayable** → “扫描线走过的溶解”这类活转场。[SDK:renpy/display/transition.py:651-757]、[DOC:transitions.html]
- `CropMove` 的 14 种内置 mode + `startcrop`/`startpos`/`endcrop`/`endpos`/`topnew` —— wipe/slide/slideaway 四向与 irisin/irisout 全是这一个类；再传自定义 crop 就是任意矩形推拉转场。[SDK:renpy/display/transition.py:759-948]、[DOC:transitions.html]
- `define.move_transitions(prefix, delay, time_warp=, in_time_warp=, out_time_warp=, old=, layers=, **kwargs)` —— 官方生成 9 个方向转场的工厂**对外开放**：`define move_transitions("glide", 0.8, my_warper)` 立刻得到 `glideinright/left/top/bottom/center` + `glideout*` 全套。⚠️ 注意第二参是 `delay` 且缓动分 in/out（旧版工厂仅在 `00compat.rpy:301-308` 的 `if version <= (6, 13, 12)` 兼容块内重绑定）。[SDK:renpy/common/00definitions.rpy:112,315,320,321]、[SDK:renpy/common/00compat.rpy:301-308]、[DOC:transitions.html]
- `transform Swing(delay=1.0, vertical=False, reverse=False, background=, flatten=True, new_widget=, old_widget=)` —— 3D 翻面（“翻牌”）转场，**零 GLSL 零插件**，社区普遍以为要第三方；靠 `perspective True` + `RotateMatrix` + `Transform(child, mesh=flatten)` 实现。⚠️ 低配/移动 GL 上的表现未实测。[SDK:renpy/common/00definitions.rpy:370-399]
- `blinds` / `squares` 的真身 = `ImageDissolve(Tile("blindstile.png"), 1.0, 8)` 与 `…(Tile("squarestile.png"), 1.0, 256)` —— 自定义“条纹/格子”遮罩只需换图 + `Tile()`；同时证明 `im.Tile` 在转场里的用法（两张贴图官方自带）。[SDK:renpy/common/00definitions.rpy:367,368]
- `vpunch` / `hpunch` 其实是 `Move((0,10),(0,-10),.10, bounce=True, repeat=True, delay=.275)` —— 震屏不必是转场：同样的 bounce/repeat/delay 可搬到 ATL 或 `Move` 单对象上（只抖立绘不抖背景）。[SDK:renpy/common/00definitions.rpy:363,364]
- `zoomin` / `zoomout` / `zoominout` 官方自标 **Legacy**（注释原文“nowadays best done with ATL”）—— 官方口径：新项目别再写 zoom 转场，改 ATL `zoom`/`size` + warper。[SDK:renpy/common/00definitions.rpy:356]
- ⚠️ `SubTransition(rect, trans, old_widget=, new_widget=, **properties)` —— 把转场只应用到屏幕的**一个矩形区域**（首参是 `rect`，**不是 layer**）；docstring 原文“Applies a transition to a subset of the screen. Not documented.”，且 `defaultstore.py:220` 确认它是公开名。[SDK:renpy/display/transition.py:1160]、[SDK:renpy/defaultstore.py:220]
- `MoveInterpolate` / `RevolveInOut` / `MoveIn` / `MoveOut` / `MoveFactory` / 新式 `MoveTransition(enter=, leave=, time_warp=, enter_time_warp=, leave_time_warp=, layers=)` —— 转场层的**进与出可用不同缓动**；`MoveInterpolate` 让两个位置间插值而非瞬移；`RevolveInOut` 带旋转进出。[SDK:renpy/display/movetransition.py:60,78,88,98,123,127,351,457]、[DOC:trans_trans_python.html]
- `renpy.atl_warper` 装饰器 + 内置 warper 全量 **33 个**（000atl.rpy 的 31 个 `@renpy.atl_warper def` + atl.py 的 `pause`/`instant`）—— `@renpy.atl_warper def heartbeat(t): …` 之后 ATL/转场里就能写 `heartbeat 0.6 xalign 0.5`；角色呼吸、心悸、醉步这类非标准曲线不必自写 function。[SDK:renpy/common/000atl.rpy:40-223]、[SDK:renpy/atl.py:51,54,64,72]
- ATL `warp <python函数> <时长> …` 子句与 **`warper_expr=`** 传参 —— 把 warper 当变量注入 ATL 块，写“参数化 ATL”（同一套动作模板换不同曲线复用）。[DOC:transforms.html]
- `SplineMotion(points, time, child=None, anchors=(0.5,0.5), repeat, bounce, anim_timebase, style, time_warp, **properties)` + `_SplineInterpolator`（直线/二次/三次贝塞尔）—— 用**关键点列表**让立绘/道具沿曲线走位（抛物线跳、弧线滑入），支持锚点与 bounce。⚠️ 8.6.2 文档 117 页复核：仅 reserved.html 名称索引里有该名，无专页（已入官方 `common/`，社区贡献者 Aenakume）。[SDK:renpy/common/00splines.rpy:5-127]、[DOC:reserved.html]
- `class Interpolate(object)` + `__init__(self, start, end)`（由 `Motion` 包装，另经 `motion.py:781` 别名到 `renpy.display.layout.Interpolate`）—— ATL 之外的轻量补间原语，对任意数值属性做插值。⚠️ **不是 `(begin, end, time, child, round)` 那套签名**，见附录 H。[SDK:renpy/display/motion.py:207,216,276,332,781]
- `Revolver`（绕锚点旋转动画）与其**公开包装函数 `Revolve(start, end, time, child, around=(0.5,0.5), cor=(0.5,0.5), pos=None, **properties)`** + `Zoom`/`FactorZoom`/`SizeZoom`/`RotoZoom` —— 转盘/旋转门/缩放推镜可直接 `add Revolver(…)`，不必手写 ATL；`SizeZoom` 与 `FactorZoom` 区分按尺寸/按因子。⚠️ 原调研曾误判 `Revolve`“已不是公开名”——实测 `motion.py:406` 有函数且 `defaultstore.py:196` 明确绑定为公开名。[SDK:renpy/display/motion.py:344,406,438,584,600,615,634]、[SDK:renpy/defaultstore.py:196]

- ⚠️ `Filmstrip(image, framesize, gridsize, delay, frames=None, loop=True, **properties)` —— 用**一张大图**当序列帧动画（角色眨眼/火焰/水波，美术只给一张 sprite sheet 即可）。8.6.2 文档 117 页复核零命中。[SDK:renpy/display/anim.py:595]
- `Blink(on=, set=, off=, rise=)` 四段闪烁 —— 比 `blink` style 属性更可控（不同亮/灭时长、可加淡入段），做霓虹灯/警示/老式终端光标。[SDK:renpy/display/anim.py:465-518]、[DOC:style_properties.html]
- `Animation(*args)` / `SMAnimation` / `TransitionAnimation` —— displayable 列表 → 时间线动画，后者在帧间插子转场：“若干静态图 + 帧间用 dissolve” 一行搞定，是 `animation` 语句的底层。[SDK:renpy/display/anim.py:128,347,358]
- 官方成品演出配方 `transform screamer(child, screamee, wait_time=2, flash_time=.1)` —— 官方自己写的“隐藏对象突然放大贴上屏幕 + 白闪”配方，含参数与用法，可直接用。[DOC:transforms.html]
- 冷门但官方的 transform property 组：`maxsize`（加载即降采样，**省内存头号开关**）、`additive`（叠加/自发光）、`blur`（mipmap LOD 高斯模糊）、`nearest`（关线性过滤，像素风）、`radius`/`angle`/`around`（**极坐标**环绕，不用算三角）、`xpan`（视差平移）、`fps`（逐 displayable 帧率节流）、`show_cancels_hide`、`point_to`。[DOC:std-transform-property-index.html]、[DOC:transform_properties.html]（⚠️ `blur` 的实际观感与开销未实测）
- ⚠️ `Particles(...)` 通用粒子 displayable + 三种分布函数 `linear`:41 / `gaussian`:46 / `arcsine`:54 + `SpriteCache`:69 —— 一行出雨/雪/火星/灰尘（比 `SpriteManager` 更高层，无需自己写 update 回调）。注意两点：官方 docstring 自标“using the **old API**”；且类继承 `NoRollback`，回滚语义要自己处理。[SDK:renpy/display/particle.py:420,41,46,54,69]、[DOC:sprites.html]
- `Movie` 的三张王牌：`side_mask`/`mask`/`mask_channel` 遮罩合成（人像抠在视频上）、`config.single_movie_channel`:677 / `config.auto_movie_channel`:679 多路同时播、**2x 超采样自动找 `xxx_2x` 文件**（`find_oversampled_filename`:310）；另有 `start_image`/`image`/`play_callback`/`channel="movie"` —— 动态背景的官方正解，高低配自动选源。[SDK:renpy/display/video.py:388-391,310,341,572,623,677,679]、[SDK:renpy/common/00mixers.rpy:56]、[DOC:movie.html]（⚠️ 多路视频在 Web 端的限制未实测）
- `Movie` 的 **`group=`**（与 `renpy.music` 通道组联动，一起暂停/停止）+ `movie_stop`/`movie_start`/`movie_start_fullscreen` + `config.main_menu_stop_channels` —— 回主菜单是否停 MV 音轨可控；全屏 MV 一条 API。[SDK:renpy/display/video.py:50,61,85]、[SDK:renpy/common/00start.rpy:76]
- ⚠️ `Placeholder(base=None, full=False, flip=None, text=None)` + `guess_base`:92（按 image tag 猜性别并缓存到 `persistent._placeholder_gender`:109）—— 素材没到位也能跑完整演出：缺图自动换成带名字的灰模，且**仅 `config.developer` 生效**（:106），不会污染正式版；素材在 `common/_placeholder/boy.png`、`girl.png`。[SDK:renpy/common/00placeholder.rpy:24,37,92,106,109]、[DOC:changelog.html]、[DOC:displayables.html]
- ⚠️ `config.automatic_images` + `automatic_images_strip` / `automatic_images_minimum_components=2` —— 扫 `game/` 下 .png/.jpg 按 `' '`/`'/'`/`'_'` 拆名自动 `renpy.image()`，零成本“图片命名即定义”。**但需知道三件事**：① 它住在 `00obsolete.rpy`，该文件 L22 官方自述“defines variables and functions that are **obsolete** in modern version of Ren'Py”；② 默认值 `None`（关闭）；③ 8.6.2 文档 117 页复核零命中 → **可用但不是官方推荐的现行做法**。[SDK:renpy/common/00obsolete.rpy:22,66,69,72,77,120,121]
- LayeredImage 的属性布尔表达式：`When`:140 / `WhenOr`:159 / `WhenAnd`:177 / `WhenNot`:195 / `WhenAttribute`:212 + `Layer`:232 / `Attribute`:309 / `Condition`:395 / `ConditionGroup`:482 / `Always`:518 / `LayeredImage`:562 / `LayeredImageProxy`:1534 + `image_format` 模板化命名（`format_function`:50）+ 官方 lint 集成（`lint_layeredimage`:1482）—— `When(WhenNot("angry"), WhenOr("smile","blush"))` 这种组合条件决定“何时露哪层”，正是 L2 layeredimage 空缺的官方答案。⚠️ **`When` 家族四个名字 8.6.2 文档 117 页复核零命中**（只有 `image_format` 在 layeredimage.html 有据）；`When` 本身是英文常用词，裸词命中不可作判据。[SDK:renpy/common/00layeredimage_ren.py:50,140,159,177,195,212,232,309,395,482,518,562,1482,1534]、[DOC:layeredimage.html]
- `MouseDisplayable` —— 把当前鼠标指针/其周围画面作为一个 displayable，用于检视器、录屏、“把手也画进画面”的 meta 演出；官方还允许 cursor 为 `None`。[SDK:renpy/common/00mousedisplayable.rpy:24]、[DOC:mouse.html]
- `Camera()` displayable（可作为 `show`/`add` 对象的 3D 镜头）+ `renpy.set_physical_size()` —— 角色展示台/转盘/相机抖动的官方三件套（`camera:` 语句已常见，`Camera()` 作为对象则少人知）。[SDK:renpy/display/transform.py:35]、[SDK:renpy/exports/displayexports.py:1133]、[DOC:3dstage.html]、[DOC:other.html]

> **跨引（E27 拆三处之一，不占条数）**：本层常用到但主条在附录 D 的有 `get_showing_tags()`:207、`get_attributes()`:232、`set_tag_attributes()`:352、`show_layer_at()`:828、`count_displayables_in_layer()`:34、`placement()`:959；锚点统一见附录 D 的 E27 主条。

### 附录 C · L3 语法扩展（5 条）

- 官方内置名总表（`00library.rpy` 内转场/transform/displayable 混编清单）—— `define` 前对照它做撞名自检（自定义名吃掉内建名时 lint 未必报），也是「内置转场到底有哪些」的权威可抄清单。[SDK:renpy/common/00library.rpy:350-419]
- Ruby 振假名全套（`{rt}`/`{rb}` + `ruby_style` / `ruby_line_leading` / `line_overlap_split`）—— 日文注音与中文生僻字注释的官方通道；`【` 必须写成 `【【`，且 history 窗口要一并设。[DOC:text.html]、[DOC:style_properties.html]、[DOC:std-style-property-index.html]
- 文本转义与节奏冷门点（`{{`→`{`、`【`→`【【`、`{w}`/`{w=1.0}`/`{p}`/`{nw}`/`{fast}`/`{done}`/`{clear}`，及 screen 串里的 `!i` 转换旗标——跳过一次插值解释）—— 不写对就会静默丢字或报错。[DOC:text.html]、[DOC:screen_optimization.html]
- 自定义文本标签（`config.custom_text_tags` 包裹型 / `config.self_closing_custom_text_tags` 自闭合型）—— 造自家 `{shake}`/`{whisper}` 而不靠正则 hack；可配 self-voicing 读法；标签函数可能在预测阶段被随时调用，不得有副作用。[DOC:custom_text_tags.html]、[SDK:renpy/config.py:643]、[SDK:renpy/text/extras.py:87]（⚠️ d-a4 同时列出的 `config.replaced_text_tags` 在 8.5.3 **不存在**，见附录 H）
- ⚠️ `renpy.notl_file(fn)` —— 把指定文件的字符串从翻译流水线上豁免，防内部代号/日志串/水印被顺手翻掉。docstring 原文自标 `:undocumented:`，8.6.2 文档 117 页复核零命中，**只能给源码锚点**。[SDK:renpy/exports/loaderexports.py:128]、[SDK:renpy/exports/__init__.py:475]

### 附录 D · L4 显示对象与渲染（14 条 + E27 主条）

- 统一矩阵类型 `Matrix`（收 4/9/16 个数）+ `.identity()`/`.offset(x,y,z)`/`.perspective(w,h,n,p,f)`/`.rotate(x,y,z)`/`.scale(x,y,z)`，可 `*` 串联 —— 3D 变换与调色共用一套 API，组合旋转+透视做展示台/卡片。[DOC:matrix.html]、[DOC:transform_properties.html]
- 颜色矩阵工厂 10 个（`IdentityMatrix`/`SaturationMatrix`/`TintMatrix`/`BrightnessMatrix`/`OpacityMatrix`/`ContrastMatrix`/`ColorizeMatrix`/`HueMatrix`/`InvertMatrix`/`SepiaMatrix`）—— 回忆杀=Sepia、中毒=Hue、闪回褪色=Saturation(0)、剪影=Colorize，全部不用 GLSL，可用 `matrixcolor` 属性或 ATL 插值过渡。[SDK:renpy/common/00matrixcolor.rpy:144,160,197,248,269,290,313,363,392,413]、[DOC:matrixcolor.html]
- 变换矩阵工厂 4 个（`TransformMatrix`/`OffsetMatrix`/`RotateMatrix`/`ScaleMatrix`）—— 搭 `matrixtransform` 属性做 ATL 可插值的平滑 3D 姿态变化。[SDK:renpy/common/00matrixtransform.rpy:28,68,73,78]、[DOC:3dstage.html]
- 引擎内置 shader 全集 **13 个**（`renpy.geometry`:24、`renpy.movie_yuv`:35、`renpy.texture`:54、`renpy.blur`:65、`renpy.solid`:141、`renpy.dissolve`:147、`renpy.imagedissolve`:163、`renpy.matrixcolor`:186、`renpy.red_to_alpha`:192、`renpy.alpha`:197、`renpy.ftl`:204、`renpy.alpha_mask`:216、`renpy.mask`:230）—— 内置 GLSL **以字符串形式**集中注册在此一个文件（全 SDK 无 `.glsl` 文件也无 `common/_shader/` 目录），8.6.2 较 8.5.3 新增 `renpy.movie_yuv` 与 `renpy.red_to_alpha` 两个注册项，自定义 shader 可复用其 uniform 前缀而不冲突。[SDK:renpy/common/_shaders.rpym:24-230]
- 零代码拿到官方效果：Transform 里直接 `shader "renpy.blur"` / `"renpy.matrixcolor"` / `"renpy.alpha_mask"` / `"renpy.mask"` —— 不加一行 GLSL 就能拿到模糊/调色/遮罩，Web 端已被官方走过。[SDK:renpy/common/_shaders.rpym:65,186,216,230]、[DOC:transform_properties.html]
- `config.merge_uniforms` —— 把 `u_renpy_alpha`/`u_renpy_over`/`u_renpy_matrixcolor` 用 `mul` 合并以合批，减少 shader 变体与 draw call；也解释了「为什么 matrixcolor + alpha 能进同一批次」。[SDK:renpy/common/_shaders.rpym:247-252]
- `00shaders.rpy` 故意留空的历史坑 —— 着色器搬去 `_shaders.rpym` 后，游戏目录残留旧 `00shaders.rpyc` 会造成“莫名报错/效果全丢”；排查升级后异常与做解包→重建（unrpyc 路线）时的第一嫌疑。[SDK:renpy/common/00shaders.rpy:22-24]、[SDK:renpy/common/_shaders.rpym]
- 着色器编译缓存与分片 —— `gl2shadercache.py` 按优先级拼接多个 vertex/fragment 分片；写跨端（PC/Web/移动）shader 的正确姿势是同一次 register 调用里给多版本分片。[SDK:renpy/gl2/gl2shadercache.py:478]、[DOC:shader_parts.html]（⚠️ 分片优先级详见附录 H：源码只用 `vertex_0`/`vertex_100`/`vertex_200` 三档，无 `vertex_400`；文档以「Vertex shader (priority N)」表述）
- TextShader 逐字形着色（`renpy.register_textshader` + `{shader=…}` 标签 / `text_shader` 属性）—— 让**文字本身**发光/抖动/渐变/被雨打湿，比给整个 say 窗口套 shader 精细。[SDK:renpy/common/00textshader_ren.py:34]、[SDK:renpy/text/shader.py:121]、[DOC:textshaders.html]
- `Flatten(d, camera=None)` —— 把带 3D 变换的子树压平成单层再渲染，修「3D 透视下子元素错位/穿帮」；`Swing` 与展示台的官方配套。[SDK:renpy/display/layout.py:2306]、[DOC:displayables.html]、[DOC:3dstage.html]
- `AlphaMask` displayable + `im.AlphaMask` + `renpy.alpha_mask` shader —— 用一张图把角色/Logo“挖”出来（遮罩渐显、心形框住人物）。[SDK:renpy/display/layout.py:2364]、[SDK:renpy/display/im.py:2377]、[SDK:renpy/common/_shaders.rpym:216]、[DOC:displayables.html]、[DOC:im.html]
- ⚠️ `AdjustTimes` / `MatchTimes` displayable —— 官方给的「视频/动画与音频、或多个动画互相对时」原语（`MatchTimes` 让两个独立动画的 `at` 时基同步），做 MV / 动态背景多轨必用；同类工具名另见 `IgnoresEvents`:1850、`NearRect`:2502、`Layer`:2700。**两名字 8.6.2 文档 117 页复核零命中**。[SDK:renpy/display/layout.py:2176,2226,1850,2502,2700]
- `im` 图像变换全家桶（可当 displayable 用而非只能预处理）：`im.Data`:983（base64 内联图，小图免落地）、`im.Map`:1664 / `im.Twocolor`:1704 / `im.Recolor`:1745（**配色变体**：同一立绘换阵营色/夜装）、`im.Blur`:1784、`im.MatrixColor`:1831 + `im.matrix`:1898、`im.Tile`:2322、`im.AlphaMask`:2377、`UnoptimizedTexture`:1073、`ZipFileImage`:1015、`Composite`:1304、`Cache`:77。⚠️ **`LiveComposite` 不是独立能力**，`layout.py:335` 原文就是 `LiveComposite = Composite`（官方更新日志亦写“LiveComposite is now Composite()”）。[SDK:renpy/display/im.py:77,983,1015,1073,1304,1664,1704,1745,1784,1831,1898,2322,2377]、[SDK:renpy/display/layout.py:335]、[DOC:im.html]、[DOC:changelog6.html]
- 字体系统深度：`SFont`:167 / `MudgeFont`:248 / **`BMFont`:349（.fnt 位图字体）** / `ScaledImageFont`:411 / **`FontGroup`:823（**逐码点手工区间表、first-wins、无默认字体则 raise，不是"自动跨字体回退"**——2026-10-10 一手订正，见 `renpy/text/font.py:953-982`；自动字形回退只有 emoji 一条路）** + `config.font_replacement_map`（假粗体自动换真粗体字族）—— 多语言字符集兜底、像素风数字用位图字体、粗体不再被拉伸。[SDK:renpy/text/font.py:167,248,349,411,823]、[SDK:renpy/common/00library.rpy:323]、[DOC:text.html]、[DOC:config.html]
- 显示态/纹理类稀有公开 API 组（**本条为主条**，跨引见附录 B 与 G）：`renpy.get_texture_size()`:1382（贴图是否超限，直接对应 `config.max_texture_size`）、`get_image_bounds()`:1011 + `is_pixel_opaque()`:1049（**特效对齐人物/像素级碰撞**）、`render_to_surface()`:1500 / `render_to_file()`:1551 / `screenshot_to_bytes()`:660（**离屏渲染出图**：图鉴缩略图、动态 CG、视觉回归基线）、`get_zorder_list()`:1393 + `change_zorder()`:1403（运行时改层内顺序，不用重 show）、`copy_images()`:74（批量重命名/别名图片）、`free_memory()`:854、`flush_cache_file()`:873、`get_adjustment()`:1363、`maximum_framerate()`:1308、`get_mouse_names()`:1447。⚠️ 其中 `get_texture_size` 文档零命中。[SDK:renpy/exports/displayexports.py:74,660,854,873,1011,1049,1069,1133,1308,1363,1382,1393,1403,1447,1500,1551]、[DOC:screenshot.html]、[DOC:other.html]

### 附录 E · L5 引擎钩子（5 条）

- 手柄生态：`config.pad_bindings` 全映射表（00keymap.rpy:165-217）、`GamepadExists(developer=True)`:275、**`GamepadCalibrate()`**:292、`calibrate(index=None)`:141，配 `common/gamecontrollerdb.txt`（实测 **202.8KB** 设备库）—— 手柄可访问性的官方底座（含校准 UI 与设备 DB，不是“只支持几个键”）。[SDK:renpy/common/00keymap.rpy:165,217]、[SDK:renpy/common/00gamepad.rpy:141,275,292]、[SDK:renpy/config.py:673]、[DOC:screen_actions.html]
- ⚠️ 官方开发者工具 15 项入口：Interactive Director(D)、Reload(Shift+R)、Console(Shift+O)、Variable Viewer、Persistent Viewer、Image Location Picker、Filename List、Image Load Log(F4)、**Image Attributes**（layeredimage 属性浏览器）、Show Translation Info、**Speech Bubble Editor(Shift+B)**、Show Filename and Line，对应屏幕 `_missing_images`:302、`_image_attributes`:98、`_variable_viewer`:174、`_persistent_viewer`:269、`_image_location_picker`:395/425、`_filename_list`:501、`_image_load_log`:524、`_translation_identifier`:585、`_filename_and_line`:589，另有 inspector.rpym 的 `_inspector`:27（Displayable Inspector）与 `_style_inspector`:110 —— **`_missing_images`（缺图清单屏）与 `_image_attributes`（layeredimage 属性浏览）可直接当体检工具用**。[SDK:renpy/common/_developer/developer.rpym:27,44-85,98,174,216,269,302,395,425,501,524,585,589]、[SDK:renpy/common/_developer/inspector.rpym:27,39,110]、[DOC:developer_tools.html]（⚠️ 8.6.2 文档 117 页复核：Variable Viewer / Persistent Viewer / Image Location Picker / Filename List 仍零命中；其余显示名散见 changelog/translation 等页，不构成稳定 API 名，工具入口仍以源码锚点为准）
- 控制台内建命令：`watch <表达式>` / `unwatch` / `unwatchall` / `stack` / `long` / `short` / `reload` / `save` / `load` / `jump` + `renpy.watch()`；引擎侧 `PrettyRepr`:143（含 `repr_Matrix`:301）、`TracedExpressionsList`:352（NoRollback）、`BoundedList`:355、`ConsoleHistoryEntry`:377 —— **`watch` 一个表达式常驻屏幕**（比 print 适合调演出时序），`long`/`short` 切日志详细度。[SDK:renpy/common/00keymap.rpy:142,148]、[SDK:renpy/common/00console.rpy:143,301,352,355,377]、[DOC:developer_tools.html]
- 官方脚本热重载三 API：`renpy.get_autoreload()` / `renpy.set_autoreload()` / `renpy.reload_script`（Shift+R）—— AI 改完 rpy 后不重启即可见，配合“生成-校验”闭环提速。[DOC:developer_tools.html]、[SDK:renpy/common/00keymap.rpy:134-148]
- 官方生命周期钩子总表：`lifecycle.html` 将 `config.start_callbacks` 等各阶段回调集中索引（另有 character callbacks / statement callbacks 的文档化位置）—— 做埋点/AB/自适应时的官方挂点清单。[DOC:lifecycle.html]、[DOC:character_callbacks.html]、[DOC:config.html]

### 附录 F · L6 存档·音频·发布·平台（12 条）

- 翻译工程往返：`renpy extract_strings` → JSON；`renpy merge_strings`（`--merge/--force/--reverse/--replace`）写回；`translate` 的 `--rot13`/`--piglatin`/`--empty`/`--min-priority`/`--max-priority`/`--strings-only`/`--common-only`/`--no-todo`；`dialogue` 的 `--text/--strings/--notags/--escape` —— **JSON 中转 = 把 Ren'Py 字符串接进任何外部翻译流水线/表格/AI**；`--rot13` 用来验证翻译链路是否真生效。[SDK:renpy/translation/extract.py:79]、[SDK:renpy/translation/merge.py:89]、[SDK:renpy/translation/generation.py:585]、[DOC:cli.html]
- `update` 子命令与 `--simulate` 取值 `available`/`not_available`/`error` —— 官方 HTTPS 热更/自动更新管线：不发新版也能推补丁（含签名/HTTPS 校验），社区版游戏的日常运维手段；`--simulate` 可在不发布的情况下演练升级路径。[SDK:renpy/common/00updater.rpy:1233]、[DOC:cli.html]、[DOC:updater.html]（⚠️ `updater.json` 细节本轮未核到）
- `web_build`（**`--launch` 自带本地 webserver**）、`distribute --package/--no-archive/--packagedest/--macapp`、`update_old_game`（自动把旧版 `game/` 挪成 `old-game/` 并拷 `.rpyc`）—— Web 预览、按平台分包、**老玩家存档兼容升级**三件事都有官方命令。[SDK:launcher/game/web.rpy:649]、[SDK:launcher/game/distribute.rpy:1853,1900]、[DOC:cli.html]
- `build.package(name, format, file_lists, description=None, update=True, dlc=False, hidden=False, update_only=False)` —— 同一工程产出“本体 + 后续追加包”；`update_only=True` 就是补丁包，`dlc=True` 是 DLC 包（同文件另有站点 `make_file_lists`:33、`classify`:237、`archive`:270、`dump`:541 等）。[SDK:renpy/common/00build.rpy:335]、[DOC:build.html]
- 内置存档云同步：`UploadSync` / `DownloadSync` / `get_sync_id` / `hash_game` / `upload_content` —— 官方自带“跨设备存档同步”客户端实现（做同类功能可直接抄，含哈希与冲突口径）。[SDK:renpy/common/00sync.rpy:46-307]、[DOC:screen_actions.html]
- **`JSONDB(filename, default=None)`** 官方 JSON 数据库：`save()`:210、`dialogue()` 迭代器:258 —— 存档外持久化小数据（图鉴/统计/回访）的官方封装，带对话迭代读取，胜过手写 json。⚠️ 源码 :46 原文表明 **只能在 `config.developer` 为真时修改**，正式服写入会抛异常。[SDK:renpy/common/00db_ren.py:46,100,210,258]、[DOC:python.html]
- 8.5 本地化新开关：RTL 默认启用（不再需要 `config.rtl`）、**`config.rtl="wrtl"`**（弱 RTL：标点与纯 RTL 行）、`preferences.font_kerning` + `Preference("font kerning")`（进无障碍菜单）、HarfBuzz 阿拉伯字形 —— 一行 `Preference("font kerning", …)` 就把字距开关交给玩家（中文排版也受益）；`wrtl` 修阿语混排标点。[DOC:changelog.html]、[DOC:text.html]
- 翻译期可编程查询：`renpy.known_languages()`、`renpy.get_translation_info()`、`renpy.get_translation_identifier()`、`_`/`__`、`Language()`、`renpy.change_language()`；可翻译对象覆盖 dialogue/字符串/**图片与文件（variant 图片）**/**样式** —— `get_translation_info()` 程序化回答“这条字符串来自哪个文件哪一行、属于哪个 label”，**tl 审计脚本可省掉自研定位**。[DOC:translation.html]、[SDK:renpy/exports/__init__.py]
- ❓ 译文块里的两个冷门操作：**在译文里把一句拆成多行**、用 **`pass` 删除原文行**（让某条原文在某语言里彻底不出现）—— 源语一行、目标语要两段时的官方做法。[DOC:translation.html]（⚠️ 本轮只核到“页归属”，未能钉到可复现的语句形态，见附录 H）
- `renpy.fetch()` + 移动端大包下载器（HTTP/HTTPS、JSON 解析、进度回调、断点续传；文档有独立章节“Downloader for Large Games on Mobile”）—— 首包瘦身（把 CG/视频放到 CDN 边玩边下）是**官方手段而非第三方库**。[DOC:fetch.html]
- launcher 本身就是**可编程工具链**（不只是启动器）：CI 里可 `renpy set_project` + `renpy lint` + `renpy test` 串成流水线（另有 `set_projects_directory`:1100 / `get_projects_directory`:1111 / `set_project`:1132）。[SDK:launcher/game/project.rpy:1100,1111,1132]、[DOC:cli.html]、[DOC:launcher.html]、[DOC:distributor.html]
- ⚠️ `WebInput`（Web 平台专用输入件）与 `Input`/`renpy.input` 的 IME 差异 —— 台账里“Linux/Web 上中日韩输入不可用”死结的**官方缓解路径**（Web 走 WebInput）。⚠️ d-a4 给的行号 `behavior.py:1494` 实为 `class Input`，WebInput 真身在 **:3174**；且 8.6.2 文档 117 页复核零命中（见附录 H）。[SDK:renpy/display/behavior.py:1494,3174]、[DOC:input.html]

### 附录 G · L7 性能与工程诊断（19 条）

- `config` 性能旋钮全集（23 项）：`profile`:90、`image_cache_size`:97、**`image_cache_size_mb=400`**:100、`predict_statements=32`:115、`debug_image_cache`:119（读环境变量 `RENPY_DEBUG_IMAGE_CACHE`）、`predict_callbacks`:452、**`expensive_predict_callbacks`:455**、`predict_screens`:458、**`profile_screens`:841**、`profile_time=1/50`:922、**`profile_to_event="flip"`**:925、`conditionswitch_predict_all`:965、`profile_init`:1097、`max_mipmap_level`:1113、**`max_texture_size=(4096,4096)`**:1120、**`mipmap=True`:1162**、`mipmap_dissolves`:1165、`mipmap_movies`:1168、`mipmap_text`:1171、`debug_prediction`:1280、`per_frame_screens`:916、`line_log`:699、`autosave_frequency`:340（env 可调）—— 一张官方性能旋钮总表，直接决定低配适配、Web 适配与内存策略。[SDK:renpy/config.py:90,97,100,115,119,340,452,455,458,699,841,916,922,925,965,1097,1113,1120,1162,1165,1168,1171,1280]、[DOC:config.html]
- 图像加载链路可视化：`--debug-image-cache` → 生成 `image_cache.txt`；运行期 `renpy.get_image_load_log()`:1169；F4 打开 **Image Load Log** 屏（`_image_load_log`:524）—— 定位“首次出现立绘卡顿”的官方手段：谁在什么时候被加载/被谁预测、是否被逐出缓存。[SDK:renpy/arguments.py:217-231]、[SDK:renpy/common/00keymap.rpy:157]、[SDK:renpy/common/_developer/developer.rpym:60,63,524]、[SDK:renpy/exports/displayexports.py:1169]、[DOC:other.html]
- `PPP(event, *args)` 已被注入 **builtins** → 任何 .rpy/.py 里可直接调无需 import；`config.profile` 开启时把每帧事件写 FPL，`analyze()`:71 输出 4 层深度微秒表到 stdout+log —— 回答“是否存在 profiler”：**有官方帧级 FPL + 嵌入式打点函数**。[SDK:renpy/performance.py:57,68,71]、[SDK:renpy/config.py:90]
- **F3/F4/F7/F8 四个官方内建性能热键**：F3 `performance`、F4 `image_load_log`、F8 `profile_once`、F7 `memory_profile`（处理函数 `_profile_once`:415、`_memory_profile`:423 → `renpy.memory.diff_memory()`:429；注册 L453-454）—— 无需任何配置就能在开发期一键看帧性能/图像日志/内存差/单次剖析。[SDK:renpy/common/00keymap.rpy:156,157,158,159,415,423,429,481]
- 内置 `_performance` 屏幕：可拖动的 FPS/当前帧 ms/最大 ms/render 名读数窗 + `powersave`/`performance` 切换按钮，经 `config.per_frame_screens.append("_performance")`:91 常驻；另有 `renpy.get_renderer_info()`:1069 —— 官方自带的实时帧率 HUD，演出压测时不用自己写 screen。[SDK:renpy/common/00performance.rpy:91]、[SDK:renpy/exports/displayexports.py:1069]
- `renpy.profile_screen(name, predict, show, update, request, time, debug, const)` → 输出 `profile_screen.txt`；引擎侧 `ScreenProfile`:41 / `ScreenCache`:145 与 `interface.profile_once` 联动:672 —— 逐个 screen 定位“哪张界面每帧在重算”（官方给的是文件级报告，不是猜）。[SDK:renpy/display/screen.py:41,145,672]、[DOC:screen_optimization.html]
- screen 优化六条（官方原文级）：`screen test(a, b):` **带参数列表**比 `add` 传参更省、`renpy.start_predict_screen`/`stop_predict_screen`、自定义 Action 必须写 `__eq__` 才能命中缓存、`renpy.const()`/`not_const()`/`pure()`、`define` 即 const、`text "[t]"` 才 const、`_()` 是 pure、**`!i` 转换旗标**、Const Names 与数百条 Pure Names 白名单 —— GUI/HUD 卡顿的官方判据。引擎侧真实符号：`pure_functions`:42、`constants`:178、`const`:187、`not_const`:205、`pure`:223。[DOC:screen_optimization.html]、[SDK:renpy/pyanalysis.py:42,178,187,205,223]、[SDK:renpy/exports/__init__.py:226-229]
- 内存审计三件套：`renpy.memory.profile_memory(fraction=1.0, minimum=0, skip_constants=False)`:315（写 `memory.txt`，按 store 名/模块归类字节）、`diff_memory(update=True, skip_constants=False)`:374（与上次之差）、`profile_rollback()`:429（**回滚内存归因**，逐 store 变量）；另 `print_garbage`:61、`cycle_finder`:90（GC 循环引用）、`walk_memory`:214、`find_parents`:499 —— “越长越卡/存档越来越大”的官方定位手段。[SDK:renpy/memory.py:61,90,214,315,374,429,499]、[SDK:renpy/exports/__init__.py:212-216]、[DOC:other.html]
- `renpy.arguments.register_command(name, function, uses_display=False)`：给**项目自己**注册 CLI 子命令 —— 把散落的 python 体检脚本变成 `renpy <我的子命令>`（CI 里一条命令跑完）。[SDK:renpy/arguments.py:281]、[DOC:cli.html]
- 官方 CLI 子命令全集 **24 个**（全 SDK 扫 `register_command("` 实测：24 站点 / 24 唯一名）：核心五 `run`:327/`lint`:328/`compile`:329/`rmpersistent`:330/`quit`:331；引擎侧 `director`、`gui_images`、`update`、`test`（uses_display=True）、`dialogue`、`extract_strings`、`translate`、`merge_strings`、`add_from`；launcher 侧 `generate_gui`、`android_build`、`distribute`、`update_old_game`、`ios_create`、`ios_populate`、`set_projects_directory`、`get_projects_directory`、`set_project`、`web_build` —— 其中 `director`/`gui_images`/`web_build`/`generate_gui`/`update_old_game`/`ios_*`/`set_project` 基本没人用。[SDK:renpy/arguments.py:327-331]、[DOC:cli.html]
- 全局 flag：`--savedir`、**`--trace 1`（按调用）/`2`（按行）**、`--compile`、`--compile-python`、`--keep-orphan-rpyc`、`--errors-in-editor`、`--safe-mode`、**`--warp <file:line>`**、`--json-dump`/`--json-dump-memory`/`--json-dump-time`；运行 flag **`--profile-display`⇒`config.profile=True`**、**`--debug-image-cache`** —— `--trace 2` 是官方“脚本执行逐行跟 trace”（排“到底哪句没跑到”比断点省事）；`--warp` 秒进到某行做长镜头调试（配 `label after_warp` 补装变量）。[SDK:renpy/arguments.py:104-182,217-231]、[DOC:cli.html]、[DOC:developer_tools.html]
- lint 的 3 个旗标：`--by-character`（逐角色 block/word/char 统计）、`--check-unclosed-tags`、`--all-problems`；以及输出重定向到 `<filename>` 的用法 —— **逐角色台词量统计是官方功能**（写稿配平/配音工时直接用）；未闭合文本标签检查正是“lint 空输出不等于通过”的补刀。[DOC:cli.html]
- `test` 子命令旗标全集：`--enable_all`、`--overwrite_screenshots`、`--hide-header`、`--hide-execution` 取 `no`/`hooks`/`testcases`/`all`、`--hide-summary`、`--report-detailed`、`--report-skipped` —— CI 里控制测试报告粒度 / 首次生成截图基线。[DOC:cli.html]、[SDK:renpy/test/testsettings.py:28]
- testcase 的视觉回归：`screenshot` 语句（AST 节点 `Screenshot`）+ `--overwrite_screenshots` 生成基线；AST 节点全集另含 `Scroll`:913、`Drag`:950、`Type`:1006、`Keysym`:1034、`Eval`:1144、`RepeatCounter`:1155、`Assert`:1695 —— 官方“UI 改没改样”自动回归，`type`/`scroll`/`drag` 节点覆盖小游戏交互。[SDK:renpy/test/testast.py:913,950,1006,1034,1144,1155,1695,1754]、[DOC:testcases.html]
- 启动期能力/性能探测：`__gl_test()`:263、`_gl_performance_test()`:284（驱动黑名单、安全模式、`config.gl_test*` 家族）—— 解释“为什么某些机器进安全模式/某些特效被禁用”，定制时能提前避让。[SDK:renpy/common/00gltest.rpy:263,284]、[DOC:config.html]、[DOC:display_problems.html]
- `renpy.filename_line_override`（context manager，临时改报错定位）—— 生成式工作流（大量生成 rpy）里让报错指向源模板/允许作者直达生成文件。[DOC:developer_tools.html]、[DOC:genindex.html]（❓ d-a4 同条提到的 `project.json` 的 `renpy_launcher` 键本轮未核到页/行，见附录 H）
- ❌ **`renpy.cache_pin()`:30 / `cache_unpin()`:36 已从 8.5.3 移除，勿用** —— 函数名仍在，但 docstring 原文为“Cache pinning has been removed.”；调研报把“把关键立绘/CG 钉在图像缓存里不被逐出”当现行可用能力，属**已失效能力当推荐**（完整说明见附录 H）。同文件的 `expand_predict()`:42 与 `start_predict_screen()`:120 本身可用。[SDK:renpy/exports/predictexports.py:30,36,42,120]
- 工程/元编程 API 组：`renpy.load_string(s, filename="<string>")`:142（运行时编译一段 rpy 字符串，官方热补丁/DLC 代码注入通道）、`renpy.get_all_labels()`:48（**官方 label 清单**，可作自建调用图的顶点源）、`renpy.scry()`:142（读某语句会读哪些变量）、`get_line_log()`:326、`is_in_test()`:443、`notl_file()`:128、`list_files()`:138、`checkpoint(data=None, keep_rollback=None, hard=True)`:103、`count_newly_seen_dialogue_blocks()`:260、`seen_image`:113/`mark_image_seen`:129/`save_persistent`:211、`notify`:28、`vibrate`:59、`variant`:36。⚠️ `load_string` **无 `name`/`priority` 参数**。[SDK:renpy/exports/scriptexports.py:48,142]、[SDK:renpy/exports/contextexports.py:142,326,443]、[SDK:renpy/exports/loaderexports.py:128,138]、[SDK:renpy/exports/rollbackexports.py:103]、[SDK:renpy/exports/sayexports.py:260]、[SDK:renpy/exports/persistentexports.py:113,129,211]、[SDK:renpy/exports/actionexports.py:28]、[SDK:renpy/exports/platformexports.py:36,59]、[DOC:label.html]
- `renpy director`（Interactive Director）子命令：运行期点界面件→自动把对应 `show`/`screen` 语句写回脚本 —— 演出迭代的“可视化录制器”，把 ATL/screen 手工试出来的结果直接落成代码，AI 与人类作者都能省一大段往返。[SDK:renpy/common/00director.rpy:340]、[DOC:director.html]、[DOC:cli.html]

> **跨引（E27 拆三处之三，不占条数）**：本层用到但主条在附录 D 的有 `get_texture_size()`:1382（对应 `config.max_texture_size`）、`free_memory()`:854、`set_physical_size()`:1133、`render_to_file()`:1551 / `screenshot_to_bytes()`:660（截图回归基线出图）；锚点统一见附录 D 的 E27 主条。

### 附录 H · 勘误、不存在的名字黑名单、存疑清单（不计入 104 条）

#### H.1a 不存在的名字黑名单（8.5.3 首次复核：源码与 113 页文档均零命中；8.6.2 按 py 172 / rpy 136 / doc 117 四通道重扫仍成立，阳性对照全过；制式见 CONVENTIONS §7-4）

- `Flash` displayable —— 不存在；“闪光”是 Fade 的官方写法示例（Fade docstring 的 `transition.py:240`；可在自己的游戏里 `define flash = Fade(0.1, 0.0, 0.5, color="#fff")`），tutorial 的 `flashbulb` 也是示例工程内定义；SDK 运行时/公共脚本没有名为 `flash` 的内置转场，更无大写 `Flash` 类。
- `Pixelate` —— 不存在，实名 **`Pixellate`**（`transition.py:267`，文档 transitions.html L89）。
- `MotionBlur` —— 不存在；模糊靠 `blur` transform property + `renpy.blur` shader。
- `ThinkingBubble` —— 不存在；气泡对话的官方实现是 `BubbleCharacter`。
- `ImageGrid`（含 `im.ImageGrid`）/ `im.SpriteSheet` —— 不存在（8.6.2 四通道三名字均 0/0/0/0）。
- `Matrix4` —— 不存在为公开名（全 SDK 仅命中 `glUniformMatrix4fv` 这一 GL 函数名字符串）；矩阵类型实名 `Matrix`（收 4/9/16 个数）。
- `config.text_surrogate_escapes` —— 8.6.2 四通道 0 命中（py/rpy/doc/ci，裸名亦 0）；只有 Python 层的 `surrogateescape` 编解码用法。若后续版本引入需回填。
- `config.replaced_text_tags` —— **本轮新发现**：调研报列出此名，但源码与 8.5.3 文档 113 页均 0 命中→ 8.5.3 不存在（8.6.2 四通道 py/rpy/doc/ci、裸名亦 0，仍 0 命中）；自定义标签只靠 `config.custom_text_tags` + `config.self_closing_custom_text_tags`（后者实测在 `config.py:643`）。
- `common/_shader/*.glsl` 目录与任何 `.glsl`/`.vert`/`.frag` 文件 —— Ren'Py 引擎/公共脚本/工具目录经文件系统通道直查不存在，也无 `common/_shader/` 目录；完整 SDK 的 `<RenPySDK>\rapt\` 全树确有 2 个 `.frag` + 2 个 `.vert`（android-35/36 各 1+1）（Android/SDL 平台资源，不算 Ren'Py shader）；内置 GLSL 以字符串形式全部在 `_shaders.rpym`。
- `common/_sprites.rpy` —— 不存在（8.6.2 文件系统通道直查仍无此文件）；Sprite/SpriteManager 实现在 `renpy/display/particle.py`，文档页是 `sprites.html`。
- `renpy.interact` —— 不存在（8.6.2 四通道 0 命中），实名 `ui.interact()`。
- `config.save_name_callback` —— 不存在（含剥前缀的 `save_name_callback`，py/rpy/doc 三作 0）；真身是 `config.save_json_callbacks`（列表）。[SDK:renpy/config.py:549]（B4 核查批 2026-09-14 并入）
- `FileExists`（screen 函数/文件动作语义） —— 不存在；8.6.2 四通道：py 0 / rpy 0 / doc 仅 `[DOC:reserved.html]` 的 Python 内置异常 `FileExistsError` 1 处 / ci 同，勿混；存档判空用 `FileLoadable`/`FileUsedSlots` + `renpy.can_load`；官方两份索引页的 `File*` 家族 21 个成员无此名。[DOC:py-function-class-index.html]、[DOC:genindex.html]（B4 批并入）
- `FileSlotInfo` —— 不存在（8.6.2 四通道 0/0/0/0）；真身是 `FileJson(name, key=None, empty=…, missing=…)` [SDK:renpy/common/00action_file.rpy:279] + `renpy.slot_json()` [SDK:renpy/loadsave.py:656] + `renpy.get_save_data()` [SDK:renpy/loadsave.py:737]。（B4 批并入）
- `renpy.atl.compile` —— **模块级**不存在；模块级只有 `compile_all()` [SDK:renpy/atl.py:305]，`compile` 只作为 ATL 类方法存在（[SDK:renpy/atl.py:650] 等 13 处）；裸子串搜 `renpy.atl.compile` 会得 3 处 `compile_all`/`compile_queue` 假阳性。[SDK:renpy/atl.py:682] 是 `self.atl.compile(...)` 方法调用，勿误读为模块函数。（B4 批并入）

> 详表与检索陷阱见 `techniques/qa--臆造API名黑名单-写config或renpy前先在SDK-grep.md`，本处不重复列表。

#### H.1b 文档无但源码有（**可用**，勿当臆造名误删；与 H.1a 严格分开）

- `config.overlay_functions` —— 8.6.2 文档 117 页复核 0 命中，但源码定义在 [SDK:renpy/config.py:83]（默认 `[]`），引擎自身就在用（[SDK:renpy/common/00library.rpy:273] 追加 `_skip_indicator`）；同族另有 `window_overlay_functions`（[SDK:renpy/config.py:397]）。**机制可用、只是未文档化**——原 §10「已知边界」句与旧 H.1 黑名单段里的「勿使用」判词均据此于 2026-09-14 订正。
- `platform_tts` —— `renpy/display/tts.py` 定义仍在 / 8.6.2 文档 117 页复核 0 命中（源码有、文档无，不是臆造名；d-b9 无障碍笔记用词，B4 核查批复核确认）。

#### H.2 本轮对该调研报的 11 处语义纠正（均为入文时已改的口径）

- **`renpy.cache_pin()` / `cache_unpin()` 已被官方移除**（最重大）：函数名仍在 `predictexports.py:30/36`，但 docstring 原文为“Cache pinning has been removed.”——调研报将其作为可用的图像缓存钉住手段推荐，会直接误导施工。按拍板口径，附录 G 保留其槽位并写成负面条目，本处为完整说明。
- **不存在 `config.layout`**：布局可插拔层的实名是 store 级单例 `layout`（`00layout.rpy:41`，`class Layout()`:36）；写 `config.layout.xxx` 会报错。但调研报列的 17 个布局方法名与行号全部正确。
- **`SizeGroup` 不接构造参数**：`class SizeGroup(renpy.object.Object)` 的 `__init__(self)` 无参；公开用法是 style property `size_group="名"`，不是 `SizeGroup(distribution=None, …)`。
- **`Interpolate` 签名不符**：8.5.3 实名是 `class Interpolate(object)` + `__init__(self, start, end)`，无 `time`/`child`/`round` 参数。
- **`move_transitions` 第二参是 `delay` 不是 `duration`**，且缓动分 `time_warp`/`in_time_warp`/`out_time_warp`，不是 `*time_warps` 可变参；旧版工厂 `old_move_transitions` 的重绑定只在 `00compat.rpy:301-308` 的 `if version <= (6, 13, 12)` 兼容块内发生，新工程走新版。
- **`WebInput` 行号错位**：调研报给 `behavior.py:1494,3174`，但 :1494 实为 `class Input`，`class WebInput` 真身在 :3174；且 `WebInput` 在 8.6.2 文档 117 页零命中，其 `[DOC:input.html]` 锚点不成立。
- **杜撰页名 `memory.html`**：8.6.2 文档 117 页仍无此页，内存三函数的真实文档页是 **other.html**。
- **杜撰页名 `gallery（displayables/screens）`**：无 `gallery.html`；且 Gallery 幻灯片/条件解锁的实现类是名称改写的内部类（源码写 `__Gallery…`，外部引用名为 `_Gallery…`），**不作为可引用公开名**。
- **`vertex_400` 与 `fragment_0` 无据**：源码只用 `vertex_0`:28 / `vertex_100`:31 / `vertex_200`:42；shader_parts.html 以「Vertex shader (priority N)」（0/10/20/25/30/35/40/100/200）描述分片优先级，无 `vertex_400` 一说。
- **`config.automatic_images` 属官方 obsolete 区**：它住在 `00obsolete.rpy`，该文件 L22 官方自述“defines variables and functions that are **obsolete** in modern version of Ren'Py”，默认值 `None`（关闭），8.6.2 文档 117 页零命中 → 机制可用但不得当推荐做法。
- **`Revolve` 其实存在**（纠正调研报的 Z4 误判）：`motion.py:406 def Revolve(start, end, time, child, around=(0.5,0.5), cor=(0.5,0.5), pos=None, **properties)` 且 `defaultstore.py:196 Revolve = renpy.curry.curry(renpy.display.motion.Revolve)`——它是公开可用的内置转位动画，已收进附录 B 的 B5 条（不占额外条数）。
- **官方自标未文档化/旧 API 的三处**：`SubTransition` docstring 含 “Not documented.”；`notl_file` docstring 为 `:undocumented:`；`Particles` docstring 自标 “using the old API.”（且继承 `NoRollback`）。
- **另有 25 个能力名在 8.5.3 的 113 页文档零命中**（源码有、文档无；8.6.2 文档 117 页复核 24 个仍零命中、`Twemoji` 仅新增 license.html 许可条，均非 API 文档条目），已全部改为**只给 SDK 锚点并标 ⚠️**：`BubbleCharacter`、`GetCurrentDialogue`、`When`/`WhenOr`/`WhenAnd`/`WhenNot`/`WhenAttribute`、`Variable Viewer`、`Persistent Viewer`、`Image Location Picker`、`missing_images`、`OneOrTwoColor`、`roundrect_based_theme`、`get_texture_size`、`automatic_images`、`Filmstrip`、`Revolver`、`WebInput`、`SizeGroup`、`AdjustTimes`、`MatchTimes`、`MoveInterpolate`、`Twemoji`、`notl_file`、`transparent_tile`、`im.Map`。另：`set_physical_size` 实在 other.html 而非 3dstage.html；`config.gl_test*` 实在 config.html（作 `config.gl_test_image`）而非 display_problems.html；`get_all_labels` 实在 label.html / screen_optimization.html 而非 cds.html；`set_project` 实在 cli.html 而非 launcher.html。

#### H.3 存疑清单（❓ 建单时本轮未跑引擎实测，观感/开销/跨端/组合可行性均未证）

> **状态更新（2026-09-15 S 路沙盒实测批）**：下列 10 条中 #3 观感、#8、#9 三条已就地更新；其余 7 条经该批逐条裁定仍为 ⛔（缺素材 / 需 Web 环境 / 需实机 / 需手写 GLSL）或移交，**仍挂账**。逐条读数与复算步骤见 `（未公开的内部台账）` 的「地图附录 H.3 待实测清单逐条处置」节。

- Live2D 在 8.5.3 的具体可用面（rig/motion/blendshape 参数表）——本轮只到 `class Live2D` 与文件存在，未逐项读参数。[SDK:renpy/gl2/live2d.py]
- GLTF / PBR 能力面（8.4+）——仅确认 `model.html`（含 `GLTFModel`）与 `renpy/display/model.py` 在位，未展开。
- `renpy.blur` shader 与 `blur` property 的实际观感与开销——**观感已 ✅一手实测（2026-09-15 S 路 ❓8-a）**：`blur 26` 挂在 master 层变换上能让大平块边缘明显发虚带光晕而同屏 screens 层仍锐利（PNG 存证人眼可核）；但**量化盲区**：大平块的像素包围盒是 blur 的弱指标（26 的模糊只让 476 变到 472，在量化误差内）——要量 blur 得用细密图案靶标或边缘梯度。**开销仍未量**（需计时对照）。
- `Movie` 多路同时播（`config.auto_movie_channel`）在 Web 端的限制——文档读到位，Web 限制需查 web.html 或实测。
- `Swing` 在低配/移动 GL 上的表现——源码取证完成，`mesh`/`perspective` 路径需实机验证。
- `TextShader` 与 `config.custom_text_tags` 组合用于角色口癖特效——两个入口都有证据，组合可行性未测。
- 译文块内拆行与 `pass` 删原文行的具体写法（F7）——只核到页归属（translation.html），未钉到可复现语句形态。
- `project.json` 的 `renpy_launcher` 键（E25）——**✅静态核实（2026-09-15 S 路）**：键确实存在，[SDK:renpy/launcher/game/project.rpy:110,112,181]（`data['renpy_launcher']` 与 `get_renpy_launcher()`），launcher 的 [SDK:renpy/launcher/game/front_page.rpy:176-190] 用其 `open_directory`/`edit_file` 子键；文档侧在 [DOC:developer_tools.html]（两通道 + 阳性对照：`project.json` 在文档集 2 命中）。
- `updater.json` 的具体制作细节（E16）——`update --simulate` 已核到命令与旗标；该文件名已从“updater.html 零命中”升级为**全本地语料四通道零命中**（2026-09-15 S 路读数；8.6.2 复核 py 172 / rpy 136 / doc 117 / ci 仍 0；文件系统通道直查全 SDK 无此文件）：`.py`（renpy+launcher）0 / `.rpy`（common+gui+launcher）0 / 8.5.3 文档 113 页 0，含大小写不敏感复核；阳性对照：文档里 `UPDATER` 不敏感 **299** 命中 ⇒ 通道有灵敏度）。制作细节在本地**无一手依据**，需上游 / 网络（已移交 N 路）。
- 以官方免费素材起步的**许可边界**：`_roundrect`/`_outline`/`_theme_*`/`blindstile.png` 等受 Ren'Py 自身许可覆盖，但本项目“版权零搬运”红线更严——**只登记名字与路径，一律不往仓库或沙盒复制任何图片本体**。

### 附录 I · B4 核查批口径补正（2026-09-14，一手锚点已核，不计入 104 条）

> 来源：`（未公开的内部台账）` §1-C1/C2、§2 红通道、`verify/_verdict-A.md` §1/§2.4/§2.5。全部锚点经主代理 2026-09-14 回读抽查。

#### I.1 透明视频：遮罩通道口径（红通道是一手事实，movie.html 对此沉默）

- Movie 遮罩**只采样遮罩片的红通道**：桌面 [SDK:renpy/display/module.py:199-212]（`alpha_munge` docstring 原话 "This samples the red channel from src"，:208 `red = byte_offset(src)[0]`）、调用侧 [SDK:renpy/display/video.py:202-205]；Web [SDK:renpy/common/_shaders.rpym:225-227]（8.6.2 改 GLSL 300 后为 :225 `float l__mask = texture(tex1, v_tex_coord).r;`、:227 `fragment_color = vec4(texture(tex0, v_tex_coord).rgb * l__mask, l__mask);`，仍是只取红通道；挂载点 [SDK:renpy/display/video.py:255] `rv.add_shader("renpy.alpha_mask")`）⇒ **桌面与 Web 跨平台一致取红**。✅一手
- `[DOC:movie.html]` 全篇对 "red channel" **三通道判据 0 命中**（大小写敏感／不敏感／词边界），该页 mask 口径只有 "white being full opacity and black being full transparency" ⇒ **写透明视频以 `alpha_munge` 实现为准，不得照 movie.html 的黑/白口径写彩色遮罩**。缺口范围限定：指 8.5.3 时 movie.html 与两份 changelog 的沉默；8.6.2 复核 movie.html 仍 0 命中，changelog.html 新增 1 处词边界 `red channel`（讲 `renpy.red_to_alpha` shader，非 movie mask），**不是“官方文档全无此说法”**。
- 官方现成红通道句在另两页，可直接引用：`[DOC:im.html]`（"It replaces the alpha channel of `base` with the red channel of `mask`."）与 `[DOC:displayables.html]`（"…`im.AlphaMask()`, which uses the mask's red channel."）。⚠️ 实名是 **`im.AlphaMask`**，`im.alpha_mask` 不存在（py/rpy/doc 三通道 0）。
- 精确判词：**非灰度遮罩（R≠G≠B，或把数据放在 A/G/B 上的遮罩）会错；纯灰度 R=G=B 时取红＝取亮度**，movie.html 的黑/白口径在灰度情形不算错、只是不全。工程口径：做遮罩一律用**纯灰度（R=G=B）**蒙版，不要指望 alpha 通道。
- 引擎内两套 mask 通道口径勿混引：`AlphaMask()` displayable 与 `renpy.mask` shader 取 `mask.a`（[SDK:renpy/common/_shaders.rpym:230-245]）；movie mask 与 `im.AlphaMask`/`renpy.alpha_mask` shader 取 `mask.r`（[SDK:renpy/common/_shaders.rpym:216-228]）。

#### I.2 视差正解：`camera at <tf>`（订正：不是靠 config 两变量“零改动挂视差”）

- 整层视差的真机制是 **`camera at <transform>`**，camera 变换跨 `scene` 存活：[SDK:renpy/display/scenelists.py:155-157]（注释原话 "is not cleared during the scene statement"）、`clear()` 全函数 [SDK:renpy/display/scenelists.py:592-618] 从不触碰 camera_list、[SDK:renpy/ast.py:1479]（Camera.execute → `camera=True, reset=False`）；官方文档明文 [DOC:displaying_images.html]（"camera transforms last until explicitly cleared"）。✅一手（源码＋文档双承重）。**运行层已实测坐实（2026-09-15 S 路 ❓8-b A 段，计数器判据不靠眼睛）**：挂 `camera at` 与 `show layer master at` 两个 function 计数器后跑一句 `scene lab_bg_grey`——camera 侧回调从 41 涨到 **82**（继续被调、`st` 单调）、`camera_list['master']` 恒 1 个；层变换侧回调**停在 41**（`st` 冻结在 1.977）、`layer_at_list['master']` 从 1 变 **0** ⇒ t62705「7.4.6 起改用 camera」的机制理由坐实。
- `config.default_transform`（[SDK:renpy/config.py:413]）确为**属性初始化器**：只在 show/scene 时供初始属性、不进场景图（[SDK:renpy/display/scenelists.py:451] `transform_state`），不能每帧驱动。`config.tag_transform`（[SDK:renpy/config.py:729]）只对“没写 `at` 子句”的图生效（[DOC:config.html] 原话 "newly-shown without an at clause"），且**会进 at_list 生成运行中的 Transform 节点**（[SDK:renpy/exports/displayexports.py:477-480,511-518]）⇒ 旧说法“两者都不能每帧驱动”对 tag_transform **说过头**，精确措辞是“只在 show 时接入、**共享的是 `config.tag_transform[tag]` 里的模板对象，运行中的 Transform 节点每次 show 新建**，非每帧重挂”（旧说法“同 tag 共享同一实例”已于 2026-09-15 由 S 路实测订正：同 tag 换图后回调看到的 `id(trans)` 从 1 个变 **3 个**、新实例的 `st` 从 0 重算，而模板对象本身从不作为活动节点被渲染）；其 `function=` 变换是否逐帧被调 **✅已实测（2026-09-15 S 路 ❓2）**：`return 0` 时被持续调用，4.006 s 内 **4410 次**，与普通 `at` 子句挂同款回调的 4410 次**逐数相同**；`return None` 只在 show 时被调 **1 次**；带 `at` 子句展示时 tag_transform **完全被跳过**（0 次，坐实 [SDK:renpy/exports/displayexports.py:477] 的 `if not at_list` 判据与 [DOC:config.html] “newly-shown without an at clause”）。⚠️ **回调次数 ≠ 绘帧数**：实测 ~1100 次/秒，远超任何刷新率，不得拿它当帧计数用（`return 0` 意味着每秒上千次 Python 回调的开销）。每帧鼠标驱动那部分挂在 camera 上，不是这两变量。
- 社区一手样例 [WEB:t47482 第 2 页 #21 / p562946 / 2023-09-18 / Lubnevsky]：`config.default_transform`=近层、`config.tag_transform = {"bg": 远层}` 按 tag 分配静态远近档位，剧本侧只 `camera at parallax`；旧传“零改动挂视差”说法的真实载体是 `_HANDOVER-2026-09-11-d-manual-fetch.md` 结论表 #3 与 `analysis/G--cookbook重点20帖配方摘要.md` §1（非 d-a1，该文件从未写过这两变量）；其原始出处 `t67234` 正文未取回 ❓。
- **3D Stage 硬坑（症状不是“没效果”而是“画面没了”，2026-09-15 S 路 ❓8-b B 段一手实测）**：`zpos` 要生效必须 `perspective True`——有 `perspective True` 时 `zpos -400` 把 476×336 靶标线性缩到 340×240（= 0.714 倍，命中数 2640→1376≈0.714²）；**漏掉 `perspective True`（只留 `zzoom True`）时靶标整块不渲染**（稀疏与密扫均 0 命中，PNG 里只剩背景与台词框）。⇒ 社区那句“漏 perspective 时 zpos 完全无效”被 **❌证伪**：不是被忽略，是从画面上消失，比“无效”难查得多。究竟是没画还是被 master 层背景遮挡，像素上不可分（要分辨需把背景换成透明再量一次，本批未做）。
- **主菜单要视差的两条路（t60443）**：第一条 `camera screens at <tf>` **✅实测成立（2026-09-15 S 路 ❓8-b C 段）**：挂上后屏内靶标的包围盒从 x=160..476 变 **480..796**（纯位移、尺寸 w=316/h=224 不变）⇒ UI 确实被 camera 变换带动（连菜单文字与对白框一起动）。⚠️ 只量不解释：位移 +320 px 与 transform 里 `xpos 200` 的比例 1.6 与本机 log.txt 的 DPI scale 1.5 对不齐，**未查明**，不得拿这个比例当换算公式。

#### I.3 菜单整层模糊：复位口径（`hide_layer_at` 不存在）

- **引擎无 `hide_layer_at` 函数**——8.5.3 历史读数 py(165)/rpy(100)/文档 113 页均 0；8.6.2 复核：现行 renpy+launcher+gui 源码 0 命中、文档 117 页 0 命中，`layer_at` 家族无 hide 侧对偶（[SDK:renpy/exports/displayexports.py:828-851] 只有 `show_layer_at`/`layer_at_list`）；历史 changelog 亦全 0，无法判断是否曾在老版本存在 ❓（仓内三处引用已据此加注）。
- 复位口径（精确版）：`show layer master at` 一路 `reset` 默认 `None → not camera` 即 True（[SDK:renpy/exports/displayexports.py:843-844]），传空列表时另有 [SDK:renpy/display/scenelists.py:622-623] `if not at_list: reset = True` 兑底 ⇒ **不是“空列表额外触发 reset”**（两条本来就都 reset），真实差别是：空列表⇒`layer_at_list` 清空、`transform_layer` 不再建层变换（彻底摘掉）；非空 blur=0 ⇒仍留一个 blur=0 的运行中变换节点。另 [SDK:renpy/config.py:1211] `scene_clears_layer_at_list = True` ⇒ 一句 `scene` 即抹掉层变换（[SDK:renpy/display/scenelists.py:617-618]；7.4.5 老档例外 [SDK:renpy/common/00compat.rpy:184-185]）。
- 边界（源码＋素材＋文档三重承重，已从 [COMMUNITY] 升 ✅一手）：master 层糊不到 screens 层的 say 窗（[DOC:transitions.html] 对白窗 "exists entirely on the screens layer"）；game_menu 模板第一步 `add` 全屏静态底 [SDK:gui/game/screens.rpy:420-423]，官方示例工程底图 `gui/game_menu.png` 为 RGB 无 alpha 通道（Format24bppRgb，采样 alpha 恒 255）、`gui/overlay/game_menu.png` 恒 204（≈80% 不透明黑，1280×720，2026-09-14 三点采样复现）⇒ 配方要出效果必须把菜单底/overlay 一并调淡或改透明。第二来源 [WEB:t70457 #5 / p575462 / 2025-11-18 / philat] 与 [WEB:t68145 #1 / Andredron]（技巧合集 43 条编号口径、#1 第 1 条即背后模糊）。
- **配方四判据的一手实测（2026-09-15 S 路 ❓8-a，五段单 testcase 连续跑 + 每段存 PNG）**：
  1. **正向 ✅**：进菜单后 master 层整体糊（PNG 里红靶标四边发虚带光晕）；退菜单后下一次读数逐位回基线（M0 与 M2 完全相同）——精确口径：**恢复发生在下一次画帧，不是 `hide` 的瞬间**。
  2. **边界 ✅**：同屏 screens 层内容（靶标绿框、菜单文字、对白框）包围盒与锐度**完全不变**，同一帧里一糊一锐——master 层的层变换糊不到 screens 层，与 [DOC:transitions.html] 对白窗 "exists entirely on the screens layer" 一致。
  3. **背景坑 ✅**：菜单留不透明全屏背景时红/绿靶标均 **0 命中**（密扫兜底也是 0）⇒ 糊层被完全盖住，配方要出效果必须把菜单底/overlay 调透明。
  4. **反证 ✅（社区担心的“逐次变暗”不成立）**：反复进出 3 次，三次 in 读数逐位相同（2370 / 408..880 / 1175）⇒ blur 无累积。⚠️ **一条诚实限定**：out 侧只有 cycle1/cycle2 逐位回基线，**cycle3-out 读到的仍是糊值（2370）**，而同段紧随的 M4-pre-dialogue 读数已回到基线 2420——即第 3 次那一个是**尚未画帧的陈旧读数**（`show_layer_at([], …)` 不自带重绘），不是摘不干净。主代理 2026-09-15 回读原始日志时发现 S 路裁决正文将该句写成“三次 out 读数也与基线相同”，**与存证不符，已按实修正**。
  方法学记一条：**大平块的像素包围盒是 blur 的弱指标**（blur 26 只让 476→472，在量化误差内），本条主证据是 PNG 人眼复核；量化 blur 应用细密图案靶标或边缘梯度（另见附录 H.3 #3）。
