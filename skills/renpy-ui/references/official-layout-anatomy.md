# 官方系统屏实现层解剖（_layout 四轨 · _compat · 模板 screens.rpy · imagemap）

> 定位：只写**实现层**——引擎 `common/00layout.rpy`、`common/_layout/*.rpym`、`common/_compat/*.rpym`、官方模板工程 `gui/game/screens.rpy|gui.rpy|options.rpy|guisupport.rpy`、`display/imagemap.py`；回答"默认界面由谁装配、改主题覆盖到哪层、哪些名字引擎写死"。
> 分工（防双写）：屏名与参数清单归 `special-screens.md`；`gui.*` 变量表与状态前缀搜索序归 `styles-gui.md`；`use` 断链、variant 空覆盖、input 必留 id 归同题技巧卡（见 §12 交叉引用）。本文一律引用不复述。
> 文档对照（本文件只补实现层，公众用法一律回官方页读、不复述）：图片槽与 `gui.*` 总表 [DOC:gui.html]；variant/rebuild 与自定义偏好 [DOC:gui_advanced.html]；屏语言与菜单屏装配 [DOC:screens.html]；say/input/notify 的 id 合同 [DOC:screen_special.html]；旧皮肤（theme 件时代，对应本文 §8 的 `include_old_themes`）[DOC:skins.html]；
`config.all_preferences` 注册表（§8 末条旧键表）[DOC:preferences.html]；yesno 进出场转场（§9）[DOC:trans_trans_python.html]。
> 标注：✅一手（本轮直读源码原文）｜⚠️推算未实机｜❓未证实。并行期禁跑引擎，故全文静态取证；凡"实际渲染/实际抛错"的表现一律 ⚠️。
> 绑定 SDK 8.6.2，行号为该版本真实行号。

## 1 调度器：`layout` 单例与六个布局槽

- ✅ 装配中枢是 `layout`（同 `_layout`）空对象，`Layout.__call__` 把被装饰函数按名字挂到自己身上 [SDK:common/00layout.rpy:36-45] → 施工：`layout.classic_main_menu()` 是引擎内部命名空间，工程可直接调；它是"注册"不是"渲染"。
- ✅ 布局槽只有六个：main_menu、load_save、navigation、yesno_prompt、preferences、joystick_preferences；
  - 每个 `_layout` 件开头用 `layout.provides('<槽>')` 占位 [SDK:common/_layout/classic_main_menu.rpym:24][SDK:common/_layout/imagemap_navigation.rpym:24][SDK:common/_layout/one_column_preferences.rpym:24][SDK:common/_layout/screen_yesno_prompt.rpym:24] → 施工：判断"在用哪一轨"＝看六槽各被哪个件占，而不是看有没有 screens.rpy。
- ✅ 同槽重复登记即 `raise Exception("%s has already been provided by another layout function.")` [SDK:common/00layout.rpy:97-103] → 施工：换轨必须抢在 `layout.defaults()` 之前；"加了 theme 就崩"多为此条（⚠️ 未实机复现）。
- ✅ `defaults()` 默认表整张是 classic_*，只有 `renpy.has_screen(...)` 命中才升级 screen_*：main_menu←`has_screen("main_menu")`、load_save←`has_screen("load") and has_screen("save")`、yesno_prompt←`config.confirm_screen and has_screen("confirm")` 或 `has_screen("yesno_prompt")`、
  - preferences←`has_screen("preferences")`、joystick_preferences←`has_screen("joystick_preferences")` [SDK:common/00layout.rpy:109-144] → 施工：**同名屏存在与否是 classic↔screen 的唯一判据**；只留 `screen load` 删掉 `screen save` 会让 load_save 槽整体退回 classic 轨。
- ✅ yesno 的选路判据在装配期与运行期各写一遍：`config.confirm_screen and has_screen('confirm')`→`"confirm"`，elif `has_screen("yesno_prompt")`→用它，
  - else `invoke_in_new_context(layout.invoke_yesno_prompt)` [SDK:common/00layout.rpy:488-495][SDK:common/_layout/screen_yesno_prompt.rpym:28-31] → 施工：`confirm` 优先于 `yesno_prompt`，两张都定义时后者是死代码。
- ✅ `layout.defaults()` 全 SDK 只有 5 个调用点：`gui.init()` 与 4 处主题工厂 [SDK:common/00gui.rpy:58][SDK:common/00themes.rpy:342][SDK:common/00themes.rpy:431][SDK:common/00themes.rpy:676][SDK:common/00themes.rpy:1159] → 施工：既不调 `gui.init()` 也不调 `theme.*()` 的工程，六槽无人注册，
  - 引擎不兜底主菜单——`label _main_menu_screen` 四条查找全 miss 后直接 `return` [SDK:common/00start.rpy:331-351]。
- ✅ navigation 槽**没有** screen_* 升级版：`_layout` 实测 23 件 .rpym（classic_*7、grouped_*2、imagemap_*6、one_column/two_column、screen_*5、scrolling_load_save）不含 `screen_navigation.rpym` [SDK:common/00layout.rpy:115-122] → 施工：screen 轨下 `layout.navigation` 仍是 classic_navigation 注入的 Python 函数，
  - 与模板 `screen navigation` 同名不同空间、互不覆盖 [SDK:common/_layout/classic_navigation.rpym:39-71][SDK:gui/game/screens.rpy:289]；删模板 `screen navigation` 不报错，只是主菜单与菜单导航双双空掉。
- ✅ `config.main_menu` / `config.game_menu` 是 classic/grouped/imagemap 共用数据表，注释原文 "obsoleted by screens, but used by layout code"；元组 3/4/5 项混用，`enabled`、`shown` 是**字符串表达式**靠 `eval()` 判 [SDK:common/00layout.rpy:55-70] → 施工：动这两张表只影响旧三轨；screen 轨改按钮要改 `screen navigation`；
  - 表内 Help 项还挂 `config.help` 表达式（`config.help` 默认 None [SDK:common/00keymap.rpy:260-264]）。

## 2 四套布局轨的分工

- ✅ classic 轨＝纯 `ui.*` 指令式：`ui.window(style='mm_root')`、`ui.frame`、`ui.vbox`、`layout.button(...)`、`ui.interact(mouse="mainmenu")`，
  - 并 `ui.keymap(game_menu=ui.returns(None))` 吃掉右键 [SDK:common/_layout/classic_main_menu.rpym:39-76] → 施工：样式靠件里现场 `Style(style.menu_frame)` 造出的 `mm_button`/`gm_nav_button`/`prefs_*`；迁到 screen 轨这些 style 名整体作废。
- ✅ grouped 轨＝classic 加分组：仍 `layout.provides('main_menu')`，注册函数收 `per_group=2, equal_size=True`，
  - 等宽靠 `style.mm_button.size_group = "main_menu"` / `style.gm_nav_button.size_group = "navigation"` [SDK:common/00layout.rpy:349-363][SDK:common/_layout/grouped_main_menu.rpym:22-57] → 施工：与 classic 抢同槽只能二选一；`per_group` 写进 `config.main_menu_per_group`，是调用期参数不是 style。
- ✅ imagemap 轨＝ground/idle/selected 三图＋矩形热区，注册函数把图与热区当参数收：`layout.imagemap_main_menu(ground, selected, hotspots, idle=None, variant=None)` 落进 `config.main_menu_ground[variant]` 等以 variant 为键的 dict [SDK:common/00layout.rpy:369-401] → 施工：参数即配置；dict 兜底键是 `None`（缺 `None` 键会 KeyError，见 §9）。
- ✅ screen 轨的件极薄（12–38 行）只提供 label 转发壳与一个函数槽：`label main_menu_screen` 从 `renpy.session.pop("_main_menu_screen", "main_menu")` 取屏名再 `show_screen + ui.interact()`；
  - `label load_screen`/`save_screen`/`preferences_screen`＝`show_screen('load'/'save'/'preferences') + ui.interact() + jump _noisy_return`；
  - `screen_yesno_prompt` 把 `yesno_prompt()` 挂到 `layout.yesno_prompt` [SDK:common/_layout/screen_main_menu.rpym:22-37][SDK:common/_layout/screen_load_save.rpym:22-36][SDK:common/_layout/screen_preferences.rpym:22-31][SDK:common/_layout/screen_yesno_prompt.rpym:22-39] → 施工：screen 轨的实现真在你的
  -  screens.rpy 里；`ui.interact()` 在壳里意味着菜单屏跑独立 interact 循环。
- ✅ session 三键 `_main_menu_screen{,_args,_kwargs}` 的唯一写入者是热重载路径 [SDK:renpy/exports/restartexports.py:86-104] → 施工：正常启动 session 为空、走默认 `"main_menu"`；别把这当"可配置主菜单入口"的机制（⚠️ 热重载表现未实机）。
- ✅ one_column_preferences / two_column_preferences / scrolling_load_save 不在 `defaults()` 任何分支里，属必须显式调用的第三类轨 [SDK:common/00layout.rpy:340-367] → 施工：老工程常见 `layout.two_column_preferences()`，时机须早于 `gui.init()`/`theme.*()`；one/two_column 件内部还有 `jump preferences_screen` 自环，别当屏覆盖。

## 3 init 层序（本轮一手）

- ✅ 裸 `screen` 语句被解析器包成 `ast.Init(loc, [node], -500 + l.init_offset)` [SDK:renpy/parser.py:1223-1226]；裸 `style` 是 `0 + init_offset` [SDK:renpy/parser.py:1447-1448]；裸 `image` 是 `+500 + init_offset` [SDK:renpy/parser.py:926-927]；
  - `l.init_offset` 由文件头 `init offset = N` 赋值 [SDK:renpy/parser.py:1133-1142] → 施工：四档数（-500/0/+500 加文件偏移）足以判定任何"屏/样式在 `gui.init` 前还是后生效"，不必猜。
- ✅ 链：`ast.Screen.execute()` → `screen.define((filename, linenumber))` → `renpy.display.screen.define_screen(...)` [SDK:renpy/ast.py:2678-2683][SDK:renpy/sl2/slast.py:2579-2587]；注册表 `screens[(name, variant)]` 双索引 [SDK:renpy/display/screen.py:248-253][SDK:renpy/display/screen.py:875-879]；
  - `has_screen(name)` 把名字按空格切 tuple [SDK:renpy/display/screen.py:1291-1300] → 施工：同 variant 才谈覆盖；带 tag 的名字要用完整形式判存在。
- ✅ 模板真实层序（数值均本轮直读）：`init -1400` 装 layout 对象 [SDK:common/00layout.rpy:36-45] → `init -1150` 装 gui 命名空间 [SDK:common/00gui.rpy:26] → screens.rpy 的屏落 **-501**（`init offset = -1`）[SDK:gui/game/screens.rpy:1] → gui.rpy 的 `init python: gui.init(1280, 720)` 在 **-2**
  -  [SDK:gui/game/gui.rpy:7][SDK:gui/game/gui.rpy:11-12] → screens.rpy 的 style 段在 **-1** → 普通 `init` 在 0 → `init 1400` 主题收尾 [SDK:common/00themes.rpy:1245-1249] → 结论：`gui.init()` 里 `layout.defaults()` 的 `has_screen("main_menu")` **能**看到模板屏（-501 早于 -2）✅静态推算 ⚠️未实机打印。
- ✅ 由上式反推的失效条件：把 `screen main_menu` 写进 `init offset = 600` 的文件（屏落 +100，晚于 gui.init 的 -2），装配期 `has_screen` 为假 → main_menu 槽被 classic_* 占掉；此后你的屏照样能 `show`，但主菜单入口走的是 classic 的 `label main_menu_screen`，
  - 外观退回旧式框 [SDK:common/00layout.rpy:124-125][SDK:common/_layout/classic_main_menu.rpym:39] ⚠️推算未实机 → 施工：`init offset` 是布局轨选择器的一部分，改文件头偏移等于改轨，别只当"排序"用。
- ✅ 写在 `init:` 块内的 `screen` 不再被二次包装（判据 `if not l.init`）[SDK:renpy/parser.py:1225-1226] → 施工：`init 1000: screen foo()` 的注册时机＝该 init 的时机，会晚于 `gui.init()`；这是同一个坑的第二种踩法。
- ✅ `config.window` 的语句名判据表本身随版本变：现值 `window_auto_show = ["say","say-nvl","menu-with-caption","nvl-menu","nvl-menu-with-caption"]`、`window_auto_hide = ["scene","call screen","menu","say-centered","say-bubble"]` [SDK:common/000window.rpy:29-44]，
  - `script_version <= (7,1,0)` 被回退成只剩 `["say"]` / `["scene","call screen"]` [SDK:common/00compat.rpy:217-220] → 施工：见 §6 的 statement_name 接线；模板 `options.rpy` 里那个 `define config.window = "auto"` 是这套的开关 [SDK:gui/game/options.rpy:102-118]。

## 4 改一个主题要覆盖到哪几层（可核对层序）

- L1 图片：`game/gui/**.png` 与 `game/gui/phone/**.png`；开发态 `gui._gui_images()` 把目录自动注册成 image [SDK:common/00gui.rpy:469][SDK:gui/game/guisupport.rpy:6-30] → 施工：非 developer 打包态不会自动注册，靠 `Image("gui/...")` 显式路径；
  - 换图先确认 `gui.scale` 与 launcher 侧生成器（新建工程时 `generate_gui(p)` 会重写 `gui/` 图与 `gui.rpy` 数值段）[SDK:launcher/game/gui7/__init__.py:67] 是否覆盖了你的手工图 ⚠️ 未实机。
- L2 `gui.*` 变量：模板 `define gui.*` 段，全部数值走 `gui.scale()`（该函数在未生成时是 `def scale(n): return int(n)`）[SDK:gui/game/guisupport.rpy:1-4][SDK:gui/game/gui.rpy:15] → 施工：变量表本体见 `styles-gui.md`；`config.check_conflicting_properties = True` 由模板打开，style 同名属性写两次会报错 [SDK:gui/game/gui.rpy:15]。
- L3 style 段：模板每个可换皮元素都写成 `style X: properties gui.button_properties("X")` / `gui.text_properties("X", accent=True)` [SDK:gui/game/screens.rpy:28-40][SDK:gui/game/screens.rpy:215-230][SDK:gui/game/screens.rpy:273-277] → 施工：接线链见 `styles-gui.md`；在 L3 硬写 `color` 会切断 L2 变量（该文件已记此病）。
- L4 屏结构：screens.rpy 的 `screen` 段（含 `tag menu`、`use`、`transclude`）[SDK:gui/game/screens.rpy:351-375][SDK:gui/game/screens.rpy:416-484] → 施工：改结构属这层，改颜色属 L2/L3；只做 L2 就宣布"换主题完成"必留官方残留。
- L5 布局轨与 label 壳：六槽各由谁占、`_game_menu_screen` 指向 [SDK:common/00layout.rpy:109-150] → 施工：主题若声称"完全自绘菜单"，要检查是否 `use game_menu`/`use navigation` 仍被引用，否则导航整块消失（详见 §7 交叉引用）。
- L6 引擎开关：`config.has_sound/has_music/has_voice`、`config.confirm_screen`、`config.help_screen`、`config.overlay_screens`、`config.replay_scope` [SDK:gui/game/options.rpy:51-53][SDK:common/00layout.rpy:33-34][SDK:common/00keymap.rpy:262][SDK:gui/game/screens.rpy:261-263] → 施工：L6 决定屏"出不出现"，
  - L1–L4 只决定长相；体检主题时按 L1→L6 逐层核对最省往返。
- ✅ 干净判据一句话：L1–L3 齐＝外观干净；再加 L4 齐＝结构干净；再加 L5/L6 齐＝行为干净。⚠️ 本条是上述六层的归纳口径，非源码原文。

## 5 `gui.` ↔ style ↔ 图片 的三段接线

- ✅ `gui.init(width, height, fov=75)` 设 `config.screen_width/height`、`config.perspective`，
  - 然后 `layout.defaults()` → `renpy.call_in_new_context("_style_reset")` → `config.defer_styles = True` → `build.include_old_themes = False` → `persistent._gui_preference{,_default}` 初始化 [SDK:common/00gui.rpy:50-79] → 施工：一次调用同时干"定分辨率＋选布局轨＋复位样式＋关旧主题＋开 gui 偏好存储"五件事，跳过它任何一件都可能漏。
- ✅ `gui.button_properties(kind)` / `gui.text_properties(kind=None, accent=False)` 把 `gui.<kind>_*` 变量组装成 style 属性 dict [SDK:common/00gui.rpy:259][SDK:common/00gui.rpy:339] → 施工：这是 L2→L3 的唯一通道；自己写 `style X:` 不用 properties 就等于离线接线。
- ✅ 文件名里的 `[prefix_]` 生效链：字符串含 `[` 且 `config.dynamic_images` 为真时走 `DynamicImage` [SDK:renpy/easy.py:56-71][SDK:renpy/easy.py:100-118]；`DynamicImage.__init__` 见 `[prefix_` 置 `_duplicatable` [SDK:renpy/display/image.py:610-623]；`find_target()` 用 `self.style.prefix` 当展开值
  -  [SDK:renpy/display/image.py:666-694] → 施工：`Frame("gui/scrollbar/horizontal_[prefix_]bar.png", ...)` 依赖屏里 `style_prefix "scrollbar"`；写自定义屏漏了 `style_prefix` 不报错，只是找不到的图退化成未加前缀的名字 ⚠️。
- ✅ style 前缀的运行期来源是 `set_style_prefix`，Button/Bar/Input 各自按角色传 `idle_`/`hover_`/`selected_`/`insensitive_` [SDK:renpy/display/displayable.py:377-397][SDK:renpy/display/behavior.py:1171-1185][SDK:renpy/display/behavior.py:2501-2504] → 施工：与 `styles-gui.md` 的"状态前缀搜索顺序"是同一条链的两端（那里是查表序，这里是写入者）。
- ✅ variant 三通路中"改 gui 变量"那条靠 `@gui.variant` 装饰器登记并在当前 variant 命中时立即执行；重放由 `_apply_rebuild()` 里 `renpy.ast.redefine(["store.gui"])` + 逐个重跑 variant 函数 [SDK:common/00gui.rpy:84-141][SDK:common/00gui.rpy:119-120] → 施工：配方与坑归技巧卡 `gui--样式在init期求值一次改变量不生效-正解是gui.variant加rebuild或preference.md`；
  - 本文只补一句：`redefine` 会把 gui store 回到 define 值，故运行期裸改 `gui.x = ...` 会被 rebuild 冲掉。

## 6 `config.window_…` 与 `_layout` 的真正接口是 statement_name

- ✅ 窗口自动显隐不认屏名、认**语句名**：`_window_auto_callback(statement)` 拿 `config.window_auto_show/hide` 做**字符串列表成员判断**，并 `config.statement_callbacks.append(...)` 挂进全局回调链 [SDK:common/000window.rpy:120-137] → 施工：自定义对话屏/自定义 say 语句若不产出被识别的语句名，`window show/hide/auto` 与 CTC 都会脱钩；这是"改了 say 屏后窗口不消失"类问题的真正入口。
- ✅ 语句名由 `ast` 各节点在执行时写入：`ast.Screen.execute()` 里就有一句 `statement_name("screen")`，say/centered/nvl/bubble/menu 各自设名（`say`、`say-centered`、`say-nvl`、`say-bubble`、`menu`、`menu-with-caption`、`nvl-menu`…）[SDK:renpy/ast.py:2678-2680] → 施工：`config.window_auto_show` 里能出现的名字集合是固定的；
  - `Character(screen="my_say")` 只改屏不改名，两者别混。
- ✅ 老工程的同名表被 `script_version` 回退（见 §3 末条）[SDK:common/00compat.rpy:217-220] → 施工：取证时先读 `game/script_version.txt`，再判断哪些语句名根本不参与显隐。

## 7 官方模板 `screens.rpy` 的自用范式（权威基准）

- ✅ variant 三通路官方各用一处：变量级 `@gui.variant def touch()/def small()` 只改少数量 [SDK:gui/game/gui.rpy:421-433]；屏级是**整张屏第二份** `screen quick_menu(): variant "touch"`（少按钮版，不 `tag menu`、不复用外层）[SDK:gui/game/screens.rpy:1521-1535]；
  - style 级 `style window: variant "small"` 只换图到 `gui/phone/textbox.png` [SDK:gui/game/screens.rpy:1538-1540] → 施工：判据"只换值→style 级；换局部量→变量级；换整张结构→屏级 variant"；空覆盖与漏 variant 静默失效的坑归技巧卡 `gui--按variant空覆盖官方特殊屏-一份工程同时出手机与桌面界面.md`。
- ✅ 偏好只用**引擎 `Preference()` 动作**：`Preference("display", "window")`、`("skip","toggle")`、`("after choices","toggle")`、`("auto-forward","toggle")`、
  - `("transitions","toggle")`（配 `InvertSelected()` 包一层反选）与 `bar value Preference("text speed")` 等音量/速度条 [SDK:gui/game/screens.rpy:748-809][SDK:common/00action_other.rpy:25-31] → 施工：官方模板实测 13 处 `Preference(`（其中 5 处是 `bar value Preference(...)`）、`gui.preference` 系 0 处（重算口径见 ledger）。
- ✅ `Preference()` 是**函数不是类**：`def Preference(name, value=None, range=None)` [SDK:common/00preferences.rpy:94]，运行体先 `name = name.lower()`、`value` 为 str 时也 lower，
  - 再进一大串 `if name == _("display")` 字面分派（`get()` 返回 `SetField(_preferences, ...)` 或 None）[SDK:common/00preferences.rpy:296-308] → 施工：偏好名**大小写不敏感**，但比较基准是 `_(英文名)`，含义见 §11 坑 15；同一函数注释原文声明内部屏 "These screens are intended for internal use, 
  - and are not customizable."（指 renderer/accessibility 菜单）[SDK:common/00preferences.rpy:293] → 指望覆盖这两张内部屏生效是错的。
- ✅ 负证据（四通道实数，重算命令见 ledger）：`gui.preference`/`gui.SetPreference`/`gui.TogglePreference` 在模板工程 `<RenPySDK>\gui\**` 0 命中、`<RenPySDK>\launcher\**` 0 命中、`.py` 通道 0 命中；`renpy/common` 仅 5 命中且全在定义件自身（两条注释 186/222 与三条 `renpy.pure` 注册 252-254）；文档通道 10/13/10 命中；
  - 同批阳性对照 `button_properties` py=10/rpy=17/doc=8、
  - `text_properties` py=12/rpy=32/doc=10 [SDK:common/00gui.rpy:144][SDK:common/00gui.rpy:177][SDK:common/00gui.rpy:211][SDK:common/00gui.rpy:252-254] → 施工：三者是**与 `config.all_preferences` 完全不通的另一张表**（`persistent._gui_preference` 任意键 + `persistent._gui_preference_default` 默认值，developer
  -  下未给默认值会抛 `"Gui preference %r is not set, and does not have a default value."`）[SDK:common/00gui.rpy:171-172]；官方自己没用（模板/launcher 零调用），要用就得自己写调用点，且注释原文两次警告 "This is a very slow action, and probably not suitable for use when a button is hovered." [SDK:common/00gui.rpy:189-190]。
- ✅ 复用屏范式＝外壳屏 + `transclude`：`screen game_menu(title, scroll=None, yinitial=0.0, spacing=0)` 内部 `frame: style "game_menu_outer_frame"` → 两个子 frame（navigation / content），
  - content 里按 `scroll` 取 `viewport` / `vpgrid` / 裸 `transclude` 三选一 [SDK:gui/game/screens.rpy:416-484] → 施工：`scroll="viewport"` 与 `"vpgrid"` 决定长列表要不要 `yinitial`/`yfill`；`spacing=0` 是给 hbox 成员留的口。
- ✅ 外壳被六处复用：about/history/help/preferences 直接 `use game_menu(...)`，
  - save/load 走中间层 `use file_slots(title)` 而 `file_slots` 再 `use game_menu(title)`（不传 scroll）[SDK:gui/game/screens.rpy:554][SDK:gui/game/screens.rpy:587-605][SDK:gui/game/screens.rpy:736][SDK:gui/game/screens.rpy:899][SDK:gui/game/screens.rpy:986] → 施工："给一族屏共用骨架"的官方答案就是**可带参的 use 屏**；
  - `use` 带参时外层作用域断链的坑归技巧卡 `gui--use带参数的目标屏会断链看不到外层变量-无参数目标才继承调用方scope.md`。
- ✅ 同一组件屏被 use 两次：`screen nvl(dialogue, items=None)` 分两条分支各 `use nvl_dialogue(dialogue)` 一次；help 屏 `use keyboard_help` / `use mouse_help` / `use gamepad_help` 三块拼 [SDK:gui/game/screens.rpy:1306-1338][SDK:gui/game/screens.rpy:1002-1006] → 施工：use 是 inline 展开，
  - 屏互相成环引擎直接抛 "The following screens use each other in a loop" [SDK:renpy/display/screen.py:1070]。
- ✅ 屏内 `default` 做局部状态：`default page_name_value = FilePageNameInputValue(pattern=_("Page {}"), auto=_("Automatic saves"), quick=_("Quick saves"))` 配 `input id "page_name_input" value page_name_value` 与 `textbutton ... action page_name_value.Toggle()` [SDK:gui/game/screens.rpy:603-623] →
  -  施工：改页名输入要三处一起改（default / input value / Toggle 按钮）。
- ✅ 层级与模态的官方取值：`quick_menu` 与 `notify`、`skip_indicator` 用 `zorder 100`，`confirm` 用 `modal True` + `zorder 200`，
  - `history` 屏写 `predict False` [SDK:gui/game/screens.rpy:1267-1269][SDK:gui/game/screens.rpy:1148-1153][SDK:gui/game/screens.rpy:1211-1213][SDK:gui/game/screens.rpy:897] → 施工：自己加弹层要照抄这套量级，否则弹层被 quick_menu 压住 ⚠️。
- ✅ 键盘兜底两处 `key "game_menu"`：`game_menu` 屏内 `if main_menu: key "game_menu" action ShowMenu("main_menu")`；`confirm` 屏内 `key "game_menu" action no_action`（吃掉 Esc 以免对话框关不掉）[SDK:gui/game/screens.rpy:484][SDK:gui/game/screens.rpy:1178] → 施工：覆盖 confirm 屏漏掉这行＝"确认框能按 Esc 关掉、退出确认被误触发"类缺陷的根因 ⚠️。
- ✅ 名字框暴露给 Character 的官方一行：`init python: config.character_id_prefixes.append('namebox')` [SDK:gui/game/screens.rpy:119-121] → 施工：自定义 namebox 的 id 不叫 `namebox` 时，`Character(namebox_style=...)` 类参数静默无效 ⚠️。
- ✅ 屏名开关用同名 `default`：`default quick_menu = True` 且屏内 `if quick_menu:` [SDK:gui/game/screens.rpy:263] → 施工：玩家可关的常驻层，官方范式是"overlay_screens 里注册＋屏体自己用同名变量门控"，不是"从 overlay_screens 摘掉"。

## 8 `_compat/`：版本迁移取证

- ✅ `_compat` 实为 **6 件**（gamemenu / library / mainmenu / preferences / styles / themes），与 `layout.compat()` 里 6 次 `renpy.load_module` 一一对应 [SDK:common/00layout.rpy:299-306] → 施工：派工单口径的"4 件"少算了 styles 与 themes，已在 ledger 记口径差。
- ✅ 唯一触发条件：`config.script_version <= (6, 5, 0)` 时调 `layout.compat()`；compat 先 `layout.provides('compat')` 占位，
  - 使 `defaults()` 首行 `if 'compat' in layout.provided: return` 整体失效 [SDK:common/00compat.rpy:358-359][SDK:common/00layout.rpy:111-113] → 施工：判"老工程用哪套"的公式＝读 `game/script_version.txt`：≤6.5 旧 compat；6.6–7.1 无 screens.rpy 则 classic/grouped/imagemap；有同名屏则 screen 轨。
- ✅ `script_version.txt` 由 `python early` 读出并 `ast.literal_eval`，早到能决定 `config.developer`/`config.safe_text`；6.99.12.4 没写该文件时回退解析随包 `renpy/__init__.py` [SDK:common/00compat.rpy:369-373][SDK:common/00compat.rpy:395-406]；
  - 设值即触发 `_set_script_version(version)` 的逐级兼容开关 [SDK:common/00compat.rpy:36-38] → 施工：取证先读这两处（txt 与随包 __init__.py），别只看 `config.name` 猜年代。
- ✅ compat 的识别签名（一条 grep 就能定性）：`_game_menu_screen = "_save_screen"` [SDK:common/_compat/gamemenu.rpym:76]；旧 label 全集 `_library_main_menu`、`_prefs_screen`、`_joystick_screen`、`_load_screen`、`_save_screen`、
  - `_compat_confirm_quit` [SDK:common/_compat/mainmenu.rpym:42][SDK:common/_compat/preferences.rpym:608-614][SDK:common/_compat/gamemenu.rpym:467-492]；
  - 构造助手 `_button_factory(...)` 与旧方法名 `render_preference(self)` [SDK:common/_compat/library.rpym:36][SDK:common/_compat/preferences.rpym:139] → 施工：工程里出现任一 `_` 前缀旧 label 名＝compat 轨；`_library_main_menu` 至今仍是引擎主菜单查找的第四档（兼容名）[SDK:common/00start.rpy:348-349]。
- ✅ compat 自带改名表：`config.old_names['Quit'] = 'Quit Game'`、`config.old_names['Skip'] = 'TAB and CTRL Skip'`、`config.old_names['Keep Skipping'] = 'Continue Skipping'`，
  - 并把旧名塞回 `config.all_preferences` [SDK:common/_compat/mainmenu.rpym:24][SDK:common/_compat/preferences.rpym:520-530] → 施工：老工程翻译文件里"偏好项不翻/丢失"先查 `config.old_names` 覆盖，而不是改 `_()`。
- ✅ compat 期的 `config.help_screen = None` 与 `config.confirm_screen = False`（`version <= (6,99,8)`）[SDK:common/00compat.rpy:264-266] → 施工：这类工程里 help 屏与 confirm 屏**根本不会被装配**，覆盖它们自然无效，别误判成"我的覆盖没生效"。
- ✅ compat 期的另一层：`version <= (6,9,1)` 时 `store.library = store.config`，`config.image_buttons`/`image_labels` 旧接口住在 `_compat/library` [SDK:common/_compat/library.rpym:26]；
  - `init 1400` 用 `if not "compat" in _layout.provided:` 决定是否把 `config.image_buttons` 当主题图灌进样式 [SDK:common/00themes.rpy:1245-1249] → 施工：老工程的主题冲突（按钮图被引擎二次改写）源于这条 1400 档；顺带：`build.include_old_themes = False` 由 `gui.init()` 关 [SDK:common/00gui.rpy:72-73]。
- ✅ classic 轨偏好项以**未翻译英文名**为键自注册进 `config.all_preferences`（`_Preference(u'Display', 'fullscreen', [...])` 之类，`config.all_preferences[name] = self`），
  - 渲染用 `prefs_map.iteritems()` 与 `ui.interact(mouse="gamemenu")` [SDK:common/_layout/classic_preferences_common.rpym:53-80][SDK:common/_layout/classic_preferences_common.rpym:115][SDK:common/_layout/classic_preferences_common.rpym:342-366] → 施工：老工程"某偏好项凭空消失"先确认注册键的英文名没被 `_()` 包住改成译名。
- ✅ 兼容方法名的由来：store 里的 dict/list 字面量在编译期被换成 magic constructor（`WrapNode`，注释原文 "Code that replaces literals will calls to magic constructors"），dict 变 `RevertableDict`，
  - 而 `iteritems`/`has_key` 只在 `RevertableDict` 上存在 [SDK:renpy/python.py:364][SDK:renpy/python.py:462][SDK:renpy/revertable.py:251-273] → 施工：classic 件里的 `.iteritems()` 能跑是**因为这个改写**；把同样写法搬进普通 `.py` 模块（无改写）就是 AttributeError ⚠️ 未实机。

## 9 四族屏的屏名与槽位约定（引擎硬编码清单）

- ✅ 主菜单族入口链：`_start` → `call_in_new_context("_main_menu")` → `jump expression _main_menu_screen` → 引擎 label `_main_menu_screen` 四档查找：`label before_main_menu`（先 call）→ `label main_menu`（注释原文 "Let the user completely override the main menu"）→ `label main_menu_screen`（"New name"）→ `label
  -  _library_main_menu`（兼容名）[SDK:common/00start.rpy:298-351] → 施工：**label 优先于屏**；覆盖主菜单止于 `screen main_menu`，同时存在遗留 `label main_menu:` 时你的屏被静默忽略（另见 §11）。
- ✅ 菜单→主菜单的回跳也是硬编码 label：`label _return` 在 `if main_menu:` 时 `jump _main_menu_screen`，否则配 `config.exit_transition` 直接 return [SDK:common/00gamemenu.rpy:224-232] → 施工：改名引擎 label 会断链；主菜单退出转场走 `config.game_main_transition`。
- ✅ 游戏菜单族三段分发：`label _game_menu(*args, _game_menu_screen=_game_menu_screen, **kwargs)` 依次——① `renpy.has_label("game_menu")` 则无条件 `jump expression "game_menu"` ② `renpy.has_screen(_game_menu_screen)` 则 `show_screen(..., _transient=True) + ui.interact()` ③ 否则 `jump expression
  -  _game_menu_screen` [SDK:common/00gamemenu.rpy:166-182] → 施工：工程里只要定义了 `label game_menu:`，**一切 ShowMenu 的屏名参数全部被作废**；这是"ShowMenu 换页无效"的第一嫌疑人。
- ✅ `_game_menu_screen` 的存亡链：默认 None [SDK:common/00gamemenu.rpy:75-78] → compat 期被写成 `"_save_screen"` → 否则由 `defaults()` 兜底取 `has_label("save_screen")` 再 `has_label("preferences_screen")` [SDK:common/00layout.rpy:146-150] → 主菜单期间被临时置 None 再还原 [SDK:common/00start.rpy:253-266] → 施工：主菜单里点无参
  -  `ShowMenu()` 不响应是设计；旧路径还多一档 `label _game_menu_save` 专查 `has_label("_save_screen")` [SDK:common/00gamemenu.rpy:184-188]。
- ✅ `ShowMenu` 的名字补后缀规则：`screen = self.screen or store._game_menu_screen`；若既无同名屏又无同名 label 则重试 `screen + "_screen"`；两者都无才抛 "%r is not a screen or a label."；
  - 在菜单内与菜单外走两条不同分支（屏→`show_screen(..., _transient=True) + restart_interaction`；label→清 `"screens"` 层上方后 `jump`）[SDK:common/00action_menu.rpy:83-120] → 施工：自定义菜单屏叫 `stats` 就能 `ShowMenu("stats")`；敏感开关另看 `config.show_menu_enable[screen]` 表达式 [SDK:common/00action_menu.rpy:130-137]。
- ✅ 存读档族：屏名 `save`/`load` 硬编码于 `defaults()` 判据；壳 label 名 `save_screen`/`load_screen` 同时存在（两套名字都要给才算干净覆盖）[SDK:common/00layout.rpy:127-128][SDK:common/_layout/screen_load_save.rpym:26-36]；格位屏 `file_slots` **只是模板内部约定**，引擎不认 [SDK:gui/game/screens.rpy:601]；
  - 键位 `save_delete`/`save_page_prev`/`save_page_next` 由模板屏自己接 action [SDK:gui/game/screens.rpy:651][SDK:gui/game/screens.rpy:666-679]；quick 页名在 `init 1050` 追进 `config.file_page_names` [SDK:common/00action_file.rpy:986-989] → 施工：覆盖存读档要同时核对三个快捷键接线与页名输入，漏一个就是"能存不能删"类缺陷。
- ✅ 偏好族：屏名 `preferences`/`joystick_preferences` 硬编码于 `defaults()` 判据 [SDK:common/00layout.rpy:136-140]，
  - 壳 label 是 `preferences_screen`/`joystick_preferences_screen` [SDK:common/_layout/screen_preferences.rpym:26][SDK:common/_layout/screen_joystick_preferences.rpym:26] → 施工：手写 joystick 屏而没手写的工程，手柄改键窗口会退回 classic（两套长相）。
- ✅ yesno 族三档屏名：8.6.0 起先判 `_screen` 参数，再 `confirm` → `yesno_prompt` → classic 函数；参数合同固定为 `message=`、`yes_action=Return(True)`、`no_action=Return(False)`，
  - 且用 `try/finally: renpy.hide_screen(screen)` 收尾 [SDK:common/_layout/screen_yesno_prompt.rpym:26-39][SDK:common/00layout.rpy:488-495] → 施工：自定义 confirm 屏的形参名必须是 `message/yes_action/no_action` 三个（改名即报参数错）；
  - 进出场转场靠 `config.enter_yesno_transition` / `exit_yesno_transition` [SDK:common/00layout.rpy:461-477]。
- ✅ 其余硬编码屏名开关：`config.help_screen = "help"` [SDK:common/00keymap.rpy:260-264]；`config.confirm_screen = True` [SDK:common/00layout.rpy:33-34]；`config.overlay_screens` 默认空、`show_overlay_screens()` 每次 interact 按表补显示 [SDK:renpy/config.py:716-717][SDK:renpy/display/screen.py:1671-1693]，
  - 可被 `store._overlay_screens`（None/True/False）临时全局压住 [SDK:renpy/defaultstore.py:457-458] → 施工：截图/测试里 quick_menu 突然不见，先查 `_overlay_screens` 而不是查屏；8.6.2 构建树中已无旧 `_predict_screens`（移除版本 changelog 未点名；异步预测重构见 [DOC:changelog.html]）。
- ✅ 必需 id 槽位（引擎靠 id 找组件）：say 屏的 `"window"`/`"namebox"`/`"who"`/`"what"` [SDK:gui/game/screens.rpy:98-121]、input 屏的 `"input"`、notify/ctc 等见 `special-screens.md` → 施工：本文件只补一句机制原因：id 是引擎与屏的契约，不是样式钩子；input 那条的完整坑归技巧卡 `gui--覆盖官方input屏必须留-id-input-否则length与default静默失效-常驻输入框接管焦点靠button参数只在悬停期生效.md`。

## 10 imagemap 轨与 screen 轨的差异与代价

- ✅ 每次渲染都按整屏重画子件再 `subsurface`：`ImageMapCrop.render()` 固定用 `config.screen_width/height` 渲染 child 后裁 `self.rect` [SDK:renpy/display/imagemap.py:37-74] → 施工：一个热区＝一张整屏图的裁剪；N 个热区＝同一张 ground 被裁 N 次，分辨率越高代价越大（量级未实机测量 ❓）。
- ✅ 旧的多帧缓存机制已死：`class ImageMapCache` 的 `__init__(self, enable)` 第一行就 `enable = False`，注释说"previously would cache ... That's not necessary anymore" [SDK:renpy/display/imagemap.py:87-100] → 施工：网上"imagemap 靠缓存行快"的老说法在当前版本无据；别拿它当性能手段。
- ✅ 命中是逐像素：热区按钮用 `LiveCrop(...)` 做 idle/over 图并强制 `focus_mask=True` [SDK:common/_layout/imagemap_common.rpym:78-110] → 施工：透明像素不可点；图一换（尺寸/透明区变化）热区就局部失效，而矩形坐标不会报警告。
- ✅ 热区靠名字对齐：`_ImageMapper.__init__` 把 `(x1,y1,x2,y2,name)` 建成 `self.hotspots[name]`，`button(name, ...)` 开头 `if name not in self.hotspots: return None` [SDK:common/_layout/imagemap_common.rpym:45-88] → 施工：name 是 `config.main_menu`/`config.game_menu` 里的**未译英文名**（源码注释原文），改文案或改名＝静默丢按钮（见 §11）。
- ✅ variant 取图的隐性要求：`maybe_variant(a)` 在 dict 时先试 `a[variant]` 再回退 `a[None]`，非 dict 那么直接用 [SDK:common/_layout/imagemap_common.rpym:26-44]；入口件把 `_main_menu_variant` 当参数传入 [SDK:common/_layout/imagemap_main_menu.rpym:47][SDK:common/_layout/imagemap_main_menu.rpym:60-69] → 施工：dict 里没 `None` 键时，
  - 未命中 variant 直接 KeyError，故做多分辨率热区必须留 `None` 项。
- ✅ imagemap 只管菜单族、不管对话族：件集为 main_menu/navigation/preferences/load_save/yesno_prompt ＋common，**无 imagemap_joystick_preferences** [SDK:common/00layout.rpy:369-401] → 施工：imagemap 工程的手柄改键与 say/choice/input 必然还是通用轨；说"整游标 imagemap"不成立。
- ✅ imagemap 仍依赖 classic/grouped 的 navigation 函数：`navigation=True` 时先扫 `config.game_menu`，若 hotspot 里没有任何菜单项名才调 `layout.navigation(screen)` [SDK:common/_layout/imagemap_common.rpym:51-76] → 施工：所调用的 imagemap 轨必须同时保证 navigation 槽有人（classic 或 grouped），否则菜单内页没导航。
- ✅ 代价总结（现代工程几乎不用）：整屏重渲＋逐像素命中＋坐标手工量＋改名即断＋混轨依赖＋无 overlay/预测友好件＋无手机 variant 自动适配 → 对比 screen 轨的"声明式 + style_prefix + variant + 预测 + 无障碍读文本"；本文的一手证据是前两条与热区名字机制 [SDK:renpy/display/imagemap.py:37-74][SDK:renpy/display/imagemap.py:87-100][SDK:common/_layout/imagemap_common.rpym:78-110]；
  - "无障碍不可读"与"性能差多少"未实测 ❓。
- ⚠️ 未实机项：以上代价均为源码结构推，未跑帧计时与内存对比；量性能请走 `renpy-perf`（屏幕重绘与 profiling 链）而不是照搬本节结论。

## 11 静默坑清单（覆盖官方屏时漏了就无声失效）

- ✅ 坑 1（同名 label 接管道）：工程里残留 `label main_menu:` 或 `label game_menu:` 时，引擎查找优先级直接让它们先命中，屏定义不会报错也不会被用 [SDK:common/00start.rpy:340-345][SDK:common/00gamemenu.rpy:174-175] → 体检：grep `^label (main_menu|game_menu|before_main_menu)\b`，三个名字只要不是故意劫持就必须为空。
- ✅ 坑 2（屏存否＝选轨）：`defaults()` 只在 `has_screen` 命中时升级，覆盖的屏必须成组：main_menu 单张；load_save 要 `load` **＋** `save` 两张齐 [SDK:common/00layout.rpy:124-134] → 体检：改主题后逐槽确认，半套覆盖会得到"一半新一半旧"的菜单。
- ✅ 坑 3（init offset 把屏推后）：屏语句的注册时刻是 `-500 + init offset`，文件头 `init offset` 超 500 就会晚于 `gui.init()`，`has_screen` 看不到（见 §3）[SDK:renpy/parser.py:1223-1226] → 体检：算数即可；同一坑的第二踩法是把 `screen` 写在普通 `init: N` 块里 [SDK:renpy/parser.py:1225-1226] ⚠️。
- ✅ 坑 4（confirm 与 yesno_prompt 互斥）：`confirm` 屏存在且 `config.confirm_screen` 为真时 `yesno_prompt` 屏永不命中；反向同理（老工程 `confirm_screen=False` 时 confirm 屏完全不参与）[SDK:common/_layout/screen_yesno_prompt.rpym:28-31][SDK:common/00compat.rpy:264-266] → 体检：先定屏名再写样式，别两张都维护。
- ✅ 坑 5（kwarg 名与位置参不能改）：yesno 系用 `message=`/`yes_action=`/`no_action=` 固定 kwarg；`game_menu(title, scroll=None, yinitial=0.0, spacing=0)` 四个形参名与顺序是模板内 6 处 `use` 依赖的约定 [SDK:common/_layout/screen_yesno_prompt.rpym:34][SDK:gui/game/screens.rpy:416] → 体检：改签名后必须全局 grep `use game_menu(`。
- ✅ 坑 6（`tag menu` 漏写）：官方六张全屏菜单屏都带 `tag menu` 以保证互斥替换 [SDK:gui/game/screens.rpy:354][SDK:gui/game/screens.rpy:549][SDK:gui/game/screens.rpy:589][SDK:gui/game/screens.rpy:894][SDK:gui/game/screens.rpy:982]；新增的同族屏不带，就会与主菜单叠在一起 ⚠️未实机 → 体检：全屏菜单屏逐张核 `tag menu`。
- ✅ 坑 7（`use navigation` 与外壳屏名字是模板约定）：main_menu 与 game_menu 各自 `use navigation`，删了模板 `screen navigation` 不报错只是没导航；
  - 而 classic 轨的 `layout.navigation` 仍存在 [SDK:gui/game/screens.rpy:364][SDK:gui/game/screens.rpy:474][SDK:common/_layout/classic_navigation.rpym:39-71] → 体检：grep `use navigation` 与 `screen navigation` 必须成对。
- ✅ 坑 8（overlay 屏要两处都接）：只在 screens.rpy 写了 `screen quick_menu` 不会自动常驻，必须 `config.overlay_screens.append("quick_menu")` [SDK:gui/game/screens.rpy:261-263]；表本体默认为空 [SDK:renpy/config.py:716-717] → 体检：常驻层＝屏＋一行 append，缺一行就是"屏写了从不显示"。
- ✅ 坑 9（`[prefix_]` 靠 `style_prefix`）：自定义屏漏 `style_prefix "x"` 时，图名里的 `[prefix_]` 展开为空串，退化成无前后缀的另一张图，缺图不报错 [SDK:renpy/display/image.py:666-694][SDK:gui/game/screens.rpy:53-71] ⚠️未实机 → 体检：比对官方同族屏的 `style_prefix` 与图片目录文件名。
- ✅ 坑 10（imagemap 热区靠未译名）：`button()` 对查不到的 name 直接 `return None`，按钮整块消失且无异常 [SDK:common/_layout/imagemap_common.rpym:80-81] → 体检：比对 `config.main_menu` 首列与 hotspots 第五列逐字相等（含大小写与空格）。
- ✅ 坑 11（imagemap 的 `shown` 假值不 continue）：`imagemap_main_menu` 里 `if not eval(shown): ime.nothing(name)` 后**没有 `continue`**，而 `nothing()` 只从 `remaining_hotspots` 除名，
  - 代码仍往下走到 `ime.button(name, act, False)` [SDK:common/_layout/imagemap_main_menu.rpym:71-87][SDK:common/_layout/imagemap_common.rpym:141-142]；classic 同位置是 `continue` [SDK:common/_layout/classic_main_menu.rpym:61-62] → 施工：imagemap 轨"条件隐藏的菜单项仍可能可点"是官方件实现差异，不是你的图错了 ⚠️未实机。
- ✅ 坑 12（尾随 hotspot 自动成按钮）：`for i in list(ime.remaining_hotspots): ime.button(i, ui.jumpsoutofcontext(i), None)` 把**没消费掉的热区名当 label 跳转** [SDK:common/_layout/imagemap_main_menu.rpym:89-90] → 施工：热区表里多写一个不存在的名不会报警，而是生成一个跳到同名 label 的隐形按钮。
- ✅ 坑 13（菜单屏自己负责背景）：引擎不替你画背景，模板在 `game_menu` 屏里按 `if main_menu:` 选 `gui.main_menu_background` / `gui.game_menu_background` [SDK:gui/game/screens.rpy:416-484] → 体检：新菜单族屏没 `add` 背景就是黑底 ⚠️。
- ✅ 坑 14（`key "game_menu"` 两行易漏）：见 §7 末 → 体检：覆盖 confirm 屏后 grep `key "game_menu"`。
- ✅ 坑 15（引擎偏好名比较基准是 `_(英文名)`）：`Preference()` 的分派写成 `if name == _("display")` 等字面串 [SDK:common/00preferences.rpy:303]，而传入的 `name` 已被 `lower()` [SDK:common/00preferences.rpy:296]；SDK 自带 `renpy/common/tl` **不存在**（实测），故默认恒等；但工程若在 `game/tl/<lang>/common/00preferences.rpy` 里给这些串提供了译文，比较基准就变成译名，
  - 此时**继续传英文名就静默不匹配**（`get()` 落空、按钮点了没反应且不报错）⚠️ 静态推、未实机 → 体检：汉化工程发现某个偏好按钮无效，先查 `game/tl/**/common/00preferences.rpy` 有没有译 `"display"`/`"skip"` 一类短串。

## 12 未证实 / 待实机 / 口径差异

- ❓ 未实机项：本节以外任何带 ⚠️ 的条目都只到源码结构层；重点待验四条——init offset 推后的实际行为、imagemap 热区性能量级、`tag menu` 漏写的叠加表现、confirm 屏漏 `key "game_menu"` 的 Esc 行为；收口验证建议走 `renpy-visual-scan`（截图）与 `renpy-renforge`（bounds 回读）。
- ✅ 本机 launcher 侧取证：`<RenPySDK>\launcher\game\` 实测只有 `cache,fonts,gui7,images,saves,tl` 六个子目录，**无 `templates` 目录**；
  - `templates` 一词在 launcher 的 .rpy/.py 里只活在 `tl/**/launcher.rpy` 的翻译串与 `gui7/parameters.py:25` 的注释原文（"The target width used in templates."）[SDK:launcher/game/gui7/parameters.py:25] → 施工：所以官方模板屏的事实源就是 `<RenPySDK>\gui\game\` 本身；launcher 侧对 `layout.*` 的 grep 零命中属预期，不能当"launcher 不用布局系统"的结论。
- ⚠️ 口径差（已写 ledger）：派工单记 `_layout` 25 件、`_compat` 4 件；实测 `.rpym` 分别 23 件与 6 件（`grouped_main_menu.rpym`、`one_column_preferences.rpym` 无对应 `.rpymc`）。
- 🔧 建议（不强制）：主题体检固定五问——① 六槽各被哪个件占 ② `init offset` 算出的屏注册时刻 ③ 全屏菜单屏是否都 `tag menu` ④ overlay 屏是否两处齐 ⑤ 有无遗留 `label main_menu`/`label game_menu`。
- 交叉引用（均不双写）：屏名与参数清单 `special-screens.md`；gui 变量→style 链与状态前缀 `styles-gui.md`；`use` 断链/variant 空覆盖/input 必留 id/init 期求值四张同题技巧卡（§7、§11 已逐条点名）。
