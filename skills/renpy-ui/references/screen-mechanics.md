# Screen 机制（引擎源码实现层 · Ren'Py 8.6.2 一手）

> 定位：讲 **screen 在引擎里怎么被预测/缓存/更新/求值** 的机制层，回答"改了什么、什么时候重建、什么时候只更新、变量谁看得见、为什么不刷新"。通用语法速查见同目录 `screen-language.md`，动作/取值见 `actions-values.md`，本文件不重复官方文档句。
> 事实源：`<RenPySDK>\renpy\sl2\slast.py`（2821 行）、`<RenPySDK>\renpy\display\screen.py`（1714 行），交叉 `sl2/sldisplayables.py`、`sl2/slparser.py`、`display/core.py`、`display/behavior.py`、`exports/displayexports.py`、`common/00action_data.rpy`、`doc/changelog.html`。
> 制式：锚 `[SDK:相对路径:行号]`（相对 SDK 根 `<RenPySDK>`，即 `renpy/display/screen.py`）；`[DOC:页名]`。标注 ✅ 源码亲读 / ⚠️ 源码可推但未实机跑 / ❓ 未证实。
> **纪律**：并行期禁碰引擎，本文件所有"会导致界面刷新/不刷新"的因果句均为源码推断（⚠️），未跑实机；逐条待主代理收口串行验证。

## 0 phase 与生命周期（先建坐标系）

- screen 有 5 个生命周期相位：`PREDICT=0`（显示前预测）、`SHOW=1`（首次显示）、`UPDATE=2`（第二次及以后显示）、`HIDE=3`（hide 之后）、`OLD=4`（转场旧侧）。 ｜ `[SDK:renpy/display/screen.py:308-312]` ｜ 读任何 screen 行为先问"此刻在哪个 phase" ｜ ✅
- 新建 `ScreenDisplayable` 起始 phase=`PREDICT`（`__init__`）；`update()` 收尾时若为 `SHOW` 就翻成 `UPDATE`——即"第一次真正更新算 SHOW，之后都算 UPDATE"。 ｜ `[SDK:renpy/display/screen.py:482]`、`[SDK:renpy/display/screen.py:764-765]` ｜ phase 决定是否走 reuse/transfer 分支 ｜ ✅
- HIDE/OLD 相位下 `update()` 直接短路返回旧 widgets，不重算屏体。 ｜ `[SDK:renpy/display/screen.py:655-659]` ｜ hide 动画期间屏不是"活的"，别指望这期间变量生效 ｜ ✅
- `phase_name[]` 与 `get_phase_name()` 是给 profile_screen 调试用的可读名。 ｜ `[SDK:renpy/display/screen.py:314-320]`、`[SDK:renpy/display/screen.py:835-836]` ｜ 排障时可打印它确认相位 ｜ ✅

## 1 重建 vs 只更新 / 缓存 / `unique` / `variant`（必答 1）

- "重新 show 同名屏"到底重建还是复用，全看 `show_screen` 这一段：取同 tag+layer 的 `old_d`，**若 `old_d` 存在且其 `cache` 非空**→新对象 `d.cache=old_d.cache`、`d.phase=UPDATE`、`miss_cache=cache_get(...)`；**否则**→`d.cache=cache_get(...)`、`d.phase=SHOW`。
  -  ｜ `[SDK:renpy/display/screen.py:1399-1407]` ｜ 同 tag 反复 show 且旧缓存还在＝走 UPDATE 复用；换 tag/首次/缓存空＝SHOW 重建 ｜ ✅
- 注意：两个分支**都 new 了一个 `ScreenDisplayable`**，"重建 vs 复用"不在这一层，而在下一层——看新对象是否拿到了旧 `cache`（节点→显示对象缓存），拿到就复用显示对象、拿不到就整树重造。 ｜ `[SDK:renpy/display/screen.py:1394]`、`[SDK:renpy/display/screen.py:426]` ｜ 别把"show 一次"误解成"必然全量重建" ｜ ✅
- 每个 `SLDisplayable` 节点按 `self.serial`（构造期自增的全局序号）在 `cache` 里存自己的 `SLCache`；`update()` 时先 `context.old_cache.get(serial)` 取旧。 ｜ `[SDK:renpy/sl2/slast.py:224-229]`、`[SDK:renpy/sl2/slast.py:897-902]` ｜ 节点身份＝serial，serial 变（重编译）＝缓存认不出 ｜ ✅
- 节点级复用硬判据 `can_reuse`：旧对象存在 **且** `positional==cache.positional` **且** `keywords==cache.keywords` **且** `style_prefix` 同 **且** `context.same_version`。四条全中才复用旧显示对象，否则 `self.displayable(*positional, **keywords)` 重建。 ｜ `[SDK:renpy/sl2/slast.py:1030-1036]`、
  - `[SDK:renpy/sl2/slast.py:1089]` ｜ 屏"卡不卡"取决于这行——参数每帧都算出不同值＝每交互重建 ｜ ✅
- `same_version`：屏每次 prepare 会 `self.version += 1`，更新时比对 `old_cache["version"]==self.version`，版本不符（改过 .rpy、热重载）则该屏缓存整体作废、全部重建。 ｜ `[SDK:renpy/sl2/slast.py:2742]`、`[SDK:renpy/sl2/slast.py:2646-2648]` ｜ 开发期改代码后第一次显示必然全重建，属正常 ｜ ✅
- `copy_on_change`：转场时把缓存里的显示对象标成"参数/子件一变就复制重建"（`_hide`/`_in_current_store` 里 `ast.copy_on_change(self.cache.get(0,{}))`）。 ｜ `[SDK:renpy/display/screen.py:579-580]`、`[SDK:renpy/sl2/slast.py:1384-1388]` ｜ 带转场的屏复用更保守，代价更高 ｜ ✅
- **预测缓存 `predict_cache`**（`ScreenCache`/`cache_get`/`cache_put`）：map 从 screen→list，容量 `config.screen_cache_size`；取缓存时**先按 args/kwargs 全等命中复用，全等不中就 `pop(0)` 复用最旧那份**（用它的显示对象做热身，不保证参数一致）。 ｜ `[SDK:renpy/display/screen.py:142-193]` ｜ 预加载只是"提前造好对象"，别当语义保证 ｜ ✅
- `variant` 作用链：`Screen.__init__` 把 `screens[(name,variant)]` 与 `screens_by_name[name][variant]` 都登记；显示/预测/show 时一律 `get_screen_variant(name[0])` 按 `config.variants` **顺序取第一个命中变体**，找不到用默认 `None` 变体。 ｜ `[SDK:renpy/display/screen.py:248-253]`、
  - `[SDK:renpy/display/screen.py:885-901]` ｜ "同一屏名手机/桌面两套"靠 variant，选择权在 config.variants 排序 ｜ ✅
- 顶层屏变体排序还做拓扑：`sort_screens()` 按 `use` 依赖关系排 `analyze/prepare` 顺序，避免被用的屏没先 prepare；`use` 成环会在 developer 下抛异常。 ｜ `[SDK:renpy/display/screen.py:937-999]`、`[SDK:renpy/display/screen.py:1068-1071]` ｜ 循环 use 是硬错，不是警告 ｜ ✅
- `unique` 真相：运行时靠 `Displayable._unique()` 把对象置 `_duplicatable=False`（"全树只有一个引用"）；`add`/`image` 的 `sl2add` 若来的是可复制对象，**先 `_duplicate(None)` 再 `_unique()`**，防同一个共享图像对象被两处引用互相踩状态/transform/focus。 ｜ `[SDK:renpy/display/displayable.py:305-314]`、`[SDK:renpy/sl2/sldisplayables.py:462-464]`、
  - `[SDK:renpy/sl2/slast.py:1090]` ｜ 往多处 `add` 同一 image 名不会互相污染，原因在此 ｜ ✅
- ⚠️ 节点类 `SLDisplayable.unique` 字段（parser 传进来的 `unique=`）在 8.6.2 的 `execute` 里**未被读取**（全 `renpy/*.py` 扫过，仅定义与无条件 `d._unique()`）——改注册时的 `unique=True/False` 当前不产生行为差。 ｜ `[SDK:renpy/sl2/slast.py:695]`、`[SDK:renpy/sl2/slast.py:771]`、`[SDK:renpy/sl2/slast.py:793]`、
  - `[SDK:renpy/sl2/slparser.py:718]` ｜ 别指望用 `unique=` 调复用；实机确认前按"无作用"处理 ｜ ⚠️

## 2 `use` 与 `add` 传参语义 / 嵌套 screen 变量可见性（必答 2）

- `use` 传参的**分水岭是目标屏有没有 parameters**：目标 `screen foo(a,b):` **有参数**→子屏 scope 只放 `parameters.apply(args,kwargs)` 的结果（**不含调用方其它变量**）；目标 `screen foo:` **无参数**→子屏 scope = `context.scope`（继承调用方全部变量）再 `update(kwargs)`。 ｜ `[SDK:renpy/sl2/slast.py:2153-2164]` ｜ "带参数就断链、不带参数就继承"，这是变量可见性第一原则 ｜ ✅
- 同一规则对**老式（非 SL2）目标屏**由运行时 `renpy.display.screen.use_screen` 兑现：`if screen.parameters: scope={_kwargs,_args}` 否则 `scope=_scope.copy(); scope.update(kwargs)`。 ｜ `[SDK:renpy/display/screen.py:1545-1554]` ｜ use 无论新老屏，语义一致 ｜ ✅
- 遮蔽优先级（无参数继承路径）：先 `scope.update(context.scope)` 铺调用方变量，再 `scope.update(kwargs)` 用本次传入覆盖——**kwargs 盖 context.scope**；随后 `scope["_scope"]=scope` 建立自引用（给 `_scope` 特判用）。 ｜ `[SDK:renpy/sl2/slast.py:2163-2166]` ｜ 同名时"就近参数赢过外层变量" ｜ ✅
- 预测期（`not ctx.updating`，即 PREDICT）会先 `scope.clear()` 再填——所以预测不继承上一交互的 scope 残值，避免脏读。 ｜ `[SDK:renpy/sl2/slast.py:2148-2150]` ｜ 预测看到的值可能与真显示不同 ｜ ✅
- `use` 是**内联**：不新建 `ScreenDisplayable`，子屏节点直接并进当前屏的 cache/update 走一遍；只有 target 非 SL2（如 Python 函数注册的屏）才 `execute_use_screen` 绕道运行时函数。 ｜ `[SDK:renpy/sl2/slast.py:2106-2108]`、`[SDK:renpy/sl2/slast.py:2086-2104]` ｜ use 的子屏共享父屏的重建代价与 phase ｜ ✅
- `use ... id "x"`：用 `use_cache`（键 `(target,id)`）跨更新稳定复用子屏显示对象与 transform 状态；`use_index` 给每个 use 调用点发一个唯一 name，区分同屏被 use 多次。 ｜ `[SDK:renpy/sl2/slast.py:2119-2124]`、`[SDK:renpy/sl2/slast.py:2069-2072]` ｜ 想让某子屏"换参数也别丢状态"→给它加 id ｜ ✅
- `add`/`image` 语义完全不同：它不建立嵌套 scope，而是**在当前 scope 里 eval 表达式 `im`** 造一个显示对象塞进树；`sl2add` 收到 `scope=True` 传的 `_scope`，若 `im` 是 callable 就以 scope 调用它。传参＝你自己写 `add Foo(a,b)` 的构造实参，与屏参数系统无关。 ｜ `[SDK:renpy/sl2/sldisplayables.py:456-482]`、`[SDK:renpy/sl2/slast.py:1079-1080]` ｜ 想"嵌一个屏并隔离变量"用 `use`；
  - 想"塞一个图/显示对象"用 `add` ｜ ✅
- transclusion（`use foo:` 带块）与 `SLTransclude`：块体在父 scope 执行、经 `ctx.transclude` 注入子屏的 `transclude` 位；父 context 用 weakref 记住，子屏里 `transclude` 处回父 scope 取变量。 ｜ `[SDK:renpy/sl2/slast.py:2173]`、`[SDK:renpy/sl2/slast.py:2225-2270]` ｜ 块里能用父屏变量，不受子屏 parameter 断链影响 ｜ ✅

## 3 "改了变量界面为什么不刷新" 根因链（必答 3）

- **刷新链（正向）**：一次交互开始 → `core` 对 root_widget `visit_all(per_interact)` → `ScreenDisplayable.per_interact()` 里 `redraw(self,0)`+`update()` → `update()` 调 `self.screen.function(**self.scope)` 重跑整棵 AST，`if`/`for`/表达式在**这一步**用当前 scope 重新 eval。 ｜ `[SDK:renpy/display/core.py:2935]`、
  - `[SDK:renpy/display/screen.py:512-514]`、`[SDK:renpy/display/screen.py:688-713]` ｜ "刷新"＝有人发起了一次新交互，不是变量自己会变 ｜ ✅（因果链末端运行期表现 ⚠️ 未实机跑）
- `update()` 有幂等闸 `if self in updated_screens: return`——同一次交互里一个屏只真正更新一次，多余的 per_interact/`_handles_event` 调用被吞。 ｜ `[SDK:renpy/display/screen.py:645-648]` ｜ 交互内多处触发不会重复重算 ｜ ✅
- **根因**：裸 `$ var = ...` 改一个 store 变量**不结束当前交互**，于是没有新 per_interact、没有 update、`if`/`for` 的 eval 不发生——界面看到的是上一次 update 烘进缓存的结果。 ｜ `[SDK:renpy/display/screen.py:512]`（正推）｜ 想刷就得"要么走带 restart 的动作、要么手动 restart_interaction、要么让别的事件自然起新交互" ｜ ⚠️
- `renpy.restart_interaction()`：置 `interface.restart_interaction=True`，**只在交互内（如 action 执行体）有效**；交互外调用无副作用（try/except 吞异常）。它起新交互→触发全链路 per_interact/update。 ｜ `[SDK:renpy/exports/displayexports.py:751-767]` ｜ 这是"改变量后主动叫屏重算"的标准钥匙 ｜ ✅
- 引擎动作族自带刷新：`ScreenVariable` accessor 的 `__call__` 写 `cs.scope[name]=value_to_set()` 后**立刻 `renpy.restart_interaction()`**。
  故 `SetScreenVariable`/`SetVariable`/`SetField`/`SetDict` 这类"谁写谁刷"；对照既有卡 `techniques/minigame--二次进入小游戏必须显式复位-default只在新游戏开局生效一次.md`、`techniques/gui--打字即过滤搜索-继承InputValue钩set_text做每键重算-匹配前过translate_string让搜索认译名.md`（勿双写该结论）。
  -  ｜ `[SDK:renpy/common/00action_data.rpy:129-136]` ｜ 屏内改屏变量优先用动作，别自己配 restart ｜ ✅
- `renpy.set_screen_variable()` **不刷**：docstring 明说"will not immediately update…call renpy.restart_interaction()"。它是纯写 scope，与动作版差一次 restart。 ｜ `[SDK:renpy/display/screen.py:1257-1259]` ｜ 用它就要记得补 restart ｜ ✅
- `if`/`elif`/`else` 求值时机：**非预测期** `SLIf.execute` 每条 update 用 `eval(cond, globals, scope)` 复算，只跑第一条命中的分支、其余分支显示对象根本不创建。所以 `if` 跟随变量 = 依赖上面"有人发起 update"。 ｜ `[SDK:renpy/sl2/slast.py:1459-1471]` ｜ if 分支隐藏＝真删对象（动画/输入状态会丢） ｜ ✅
- `showif` 求值时机（易误解点）：条件同样只在 update 期 `eval`，**不是每帧自动跟随**；与 `if` 的差别是**块体始终被构造**，外面包一层 `ShowIf` 显示对象，靠 `_box_skip`/`show_child` 控显隐并播 show/hide 转场事件，因此子件的 ATL/transform/输入对象得以存活。 ｜ `[SDK:renpy/sl2/slast.py:1604-1626]`、`[SDK:renpy/sl2/slast.py:1307-1317]`、
  - `[SDK:renpy/sl2/sldisplayables.py:49-105]` ｜ 要"藏起来但别丢状态"用 showif；但改变量仍要 restart 才翻条件 ｜ ✅
- `ShowIf` 里子件是 `Transform` 时：条件转假后 `show_child = condition or not child.hide_response`——即**继续渲染到 hide 响应放完**才真消失（播完退场）。 ｜ `[SDK:renpy/sl2/sldisplayables.py:84-87]` ｜ showif 退场动画可见、if 退场是硬切，机理在此 ｜ ✅
- `predict_all` 真相：**screen language 没有 `predict_all` 语句**。它是 `ConditionSwitch`/`DynamicDisplayable`/ast 语句节点的**预取参数**（默认取 `config.conditionswitch_predict_all=False`）。屏的预取靠 `SLIf.execute_predicting`：预测期把 if 的**所有分支都跑一遍**去预加载图像，更新/显示期才只跑命中分支。 ｜ `[SDK:renpy/sl2/slast.py:1473-1515]`、
  - `[SDK:renpy/display/layout.py:1723-1731]`、`[SDK:renpy/config.py:965]` ｜ "分支里图像没预热"是预测问题不是刷新问题 ｜ ✅
- ❗ `renpy.sustain` **不存在**（见 §6 负证据条）。"刷当前屏 / 让 while 循环继续吐帧"没有叫 sustain 的 API；分工只有 `restart_interaction`、`end_interaction`、动作族自带 restart，或走 `minigame--实时玩法必须主动续帧…` 那张卡说的主动 redraw。 ｜ 负证据 `[DOC:other.html]`、
  - `[SDK:renpy/exports/displayexports.py:751]`（阳性对照 restart_interaction 在）｜ 见到 `renpy.sustain` 一律视为臆造名 ｜ ✅

## 4 `renpy.get_screen_variable` / `set_screen_variable`（必答 4，8.2 引入）

- 引入版本：changelog 的 `8.2.0 / 7.7.0` 段落首次出现 "new renpy.get_screen_variable and renpy.set_screen_variable"。 ｜ `[DOC:changelog.html]` ｜ 低于 8.2 工程无此 API，用前先确认引擎版本 ｜ ✅
- 真实签名（docstring `:args:` 声明 `screen/layer` 为关键字专用；Python 形参虽位置可传，但应按关键字调）：`get_screen_variable(name, *, screen=None, layer=None)`、`set_screen_variable(name, value, *, screen=None, layer=None)`。 ｜ `[SDK:renpy/display/screen.py:1216-1219]`、
  - `[SDK:renpy/display/screen.py:1252-1255]` ｜ 别写成 `get_screen_variable("x","myscreen")`（第二参是 screen 名不是值）｜ ✅
- 拿到的时机（两者共用）：`screen=None` 时走 `current_screen()`——只在**正在更新某屏**或**在该屏内运行的 action** 里 `_current_screen` 才非 None（push/pop 栈维护）；给定 `screen` 名时走 `get_screen(screen,layer)`（先按 tag 再按 name 找**正在显示的**屏）。 ｜ `[SDK:renpy/display/screen.py:1236-1244]`、`[SDK:renpy/display/screen.py:1564-1578]`、
  - `[SDK:renpy/display/screen.py:861-870]` ｜ 在 `init python`、剧本顶层、屏外 label 里裸调＝拿不到 current screen ｜ ✅
- get 的三种失败形态：①无 current screen→`ValueError("There is no current screen.")`；②screen 给定但未显示→`ValueError("Screen %s is not showing.")`；③变量不在 scope→`NameError("…does not have a variable named…")`（**get 要求变量已存在**）。 ｜ `[SDK:renpy/display/screen.py:1239]`、`[SDK:renpy/display/screen.py:1244]`、
  - `[SDK:renpy/display/screen.py:1246-1247]` ｜ 可能拿到的是屏里 default/参数/局部 python 建的变量 ｜ ✅
- set 的失败形态与差异：①②同 get；但 **set 不校验变量存在**，直接 `s.scope[name]=value`（可新建变量）；且 **set 不触发刷新**（见上）。 ｜ `[SDK:renpy/display/screen.py:1284-1288]`、`[SDK:renpy/display/screen.py:1257-1259]` ｜ 用 set 后必须自己 `restart_interaction()`，否则白写 ｜ ✅
- set 的适用限制（docstring 明确）：应对**用 `default` 语句建的变量**用，因为"optimization may prevent changes to other variables from being visible"——被静态分析判为 GLOBAL_CONST 的变量，其表达式在 prepare 期就折成定值（`positional_values`/`keyword_values`），运行期改 scope 里的同名变量不被下游读回。 ｜ `[SDK:renpy/display/screen.py:1261-1264]`、
  - `[SDK:renpy/sl2/slast.py:452-460]`、`[SDK:renpy/sl2/slast.py:847-856]` ｜ 拿 set 改一个"看起来是普通局部量"的东西多半无效 ｜ ✅
- `default` 建立变量的机理：`SLDefault.execute` 是 `if variable in scope: return` 否则 `scope[var]=eval(expr)`——只在变量缺席时初始化一次；`SLDefault.analyze` 又 `mark_not_constant(variable)`，故 default 变量恒 NOT_CONST、不被折叠烘死、能被 get/set 命中并随 update 复算。
  -  ｜ `[SDK:renpy/sl2/slast.py:1929-1960]` ｜ 想被 set_screen_variable 可靠改到的变量，就该是 `default` 建的 ｜ ✅

## 5 重建代价从哪来（必答 5 · 给"每帧重算贵"这张实测卡补机制）

- 代价主体在 **update()（每交互一次）**不在 render（每帧）：`render()` 仅在 `not self.child` 时才补一次 update，否则直接渲染已有 child。所以"每帧都在重建屏"通常不成立，除非被塞进 `config.per_frame_screens`。 ｜ `[SDK:renpy/display/screen.py:782-784]`、`[SDK:renpy/display/screen.py:1700-1714]` ｜ 真正贵的是"每交互把 AST 重走一遍" ｜ ✅
- 一次 update 的成本构成：`screen.function(**scope)` → `SLScreen.__call__` 建 `SLContext`、跑 `const_ast.execute(context)`、遍历收集 `context.children` 再逐个 `renpy.ui.implicit_add`、末尾把 new_cache 回写 `current_screen.cache`。整树节点各执行一遍 `execute`。 ｜ `[SDK:renpy/display/screen.py:723]`、
  - `[SDK:renpy/sl2/slast.py:2696-2752]` ｜ 屏体越大/嵌套 use 越深，单交互越贵 ｜ ✅
- 每节点 `execute` 都要：取/建 `SLCache`、eval 位置参表达式与关键字表达式（非 const 者）、比对 `can_reuse` 五条件、命中则复用旧对象+`main._scope()`、否则 `self.displayable(...)` 新建+`_unique()`+挂子件+包 transform。重活集中在 eval 与新建两支。 ｜ `[SDK:renpy/sl2/slast.py:889-1097]` ｜ 少放每交互必变的表达式＝省 ｜ ✅
- 三条件任一不满足即触发重建（成本来源）：①参数每交互算出不同 `positional`/`keywords`；②`style_prefix`（style_group）变；③`same_version` 假（改过代码/热重载）。 §1 的 can_reuse 就是这张价目表的"贵/省开关"。 ｜ `[SDK:renpy/sl2/slast.py:1030-1036]`、`[SDK:renpy/sl2/slast.py:2742]` ｜ 定位卡顿先确认这三条谁被踩 ｜ ✅
- 省的一侧（常量折叠）：变量被分析为 GLOBAL_CONST 时，其表达式在 prepare 期直接 `py_eval_bytecode` 折成定值存 `positional_values`/`keyword_values`，运行期跳过 eval——这是引擎替你省的部分。反过来你偏要用运行期变量，就别指望这层省。 ｜ `[SDK:renpy/sl2/slast.py:452-460]`、`[SDK:renpy/sl2/slast.py:847-856]` ｜ 与"必须能被刷新"是一体两面（§4）｜ ✅
- 与既有实测卡对表（勿双写读数）：`techniques/perf--帧率价目表-贵的是每帧重算不是效果本身.md` 给的是**每帧重算**的帧率读数；本节的机制解释补一句——screen 的重算粒度是"每交互 update 整树 + 每帧只 render 复用"，所以"贵的是每帧重算"在屏上的落点是"每交互重建"或"被塞进 per_frame_screens 后每帧 update"。 ｜ `[SDK:renpy/display/screen.py:1700-1714]`、`techniques/perf--帧率价目表-贵的是每帧重算不是效果本身.md` ｜ 两卡一个给数、一个给因 ｜ ✅
- 量它的官方工具：`renpy.profile_screen`（`ScreenProfile`）可按 predict/show/update/request(F8) 分档记时、dump const 分析与复用情况，落 `profile_screen.txt`；`config.profile_screens` 名单内自动 debug。**本队未跑**，留收口实测。 ｜ `[SDK:renpy/display/screen.py:41-116]`、`[SDK:renpy/display/screen.py:661-681]`、
  - `[SDK:renpy/sl2/slast.py:2657-2675]` ｜ 要精确到"哪条语句贵"就用它，别猜 ｜ ❓（能力存在 ✅，读数未取）

## 6 静默坑（必答 6 · 看起来能跑其实不生效）

- 坑·改屏变量不刷：`renpy.set_screen_variable("x",v)` 后不 `restart_interaction()`——值进了 scope，但没新交互触发 update，屏看着没动。 ｜ `[SDK:renpy/display/screen.py:1257-1259]` ｜ 要么用 `SetScreenVariable` 动作（自带刷），要么补 restart ｜ ⚠️
- 坑·改了不被读回的变量：对**非 `default` 建、被当 GLOBAL_CONST 折叠**的变量用 set / 在 python 里改，运行期界面纹丝不动（表达式早在 prepare 就烘死）。 ｜ `[SDK:renpy/display/screen.py:1261-1264]`、`[SDK:renpy/sl2/slast.py:454-455]` ｜ 要能改就先用 `default` 声明 ｜ ⚠️
- 坑·use 带参屏看不到外层变量：`screen bar(): …` 里 `use foo` 且 `foo` 定义了参数，则 foo 只能见 `_args/_kwargs`+形参，**读不到 bar 的循环变量/局部量**（静默用默认值或 NameError）。 ｜ `[SDK:renpy/sl2/slast.py:2153-2156]` ｜ 要传就显式 `use foo(cur=…)`，或让 foo 无参数以继承 scope ｜ ⚠️
- 坑·`renpy.sustain` 是臆造名：引擎无此函数（负证据见下）。写了要么 `AttributeError`，要么被同名局部遮蔽后"以为在刷其实没刷"。屏刷新没有 sustain 这条腿。 ｜ `[DOC:other.html]`（无 sustain，restart_interaction 在）｜ 见 §3 最后一条 ｜ ✅
- 负证据·`renpy.sustain` 不存在（四通道＋阳性对照）：① `.py` 通道全 `renpy/**/*.py` 仅 `say_sustain_callbacks`、`voice_sustain`、gl2/live2d `sustain=`，无 `def sustain`；② common+gui+launcher `.rpy/.rpym` 仅 `voice_sustain`/`config.default_voice_sustain`；③ doc 通道 `sustain` 命中 55 处全属 voice sustain 文档，无 `renpy.sustain`；
  - ④ 大小写不敏感复核同上；⑤ 阳性对照 `restart_interaction`(doc 26)/`end_interaction`(11)/`get_screen_variable`(12) 均在，证明通道有灵敏度。 ｜ `[SDK:renpy/preferences.py:258]`（voice_sustain 是偏好非交互 API）｜ 判定成立 ｜ ✅
- 坑·`showif` 以为每帧跟条件：条件其实只在 update 期 eval，改普通变量不 restart 一样不翻；它的价值是"隐藏时保住对象/播转场"，不是"自动轮询"。 ｜ `[SDK:renpy/sl2/slast.py:1619]` ｜ 要跟随变量：restart；要自动轮询：另起 timer/动态件 ｜ ⚠️
- 坑·`ScreenVariable` 动作在屏外跑＝静默不写：其 `__call__` 首句 `cs=renpy.current_screen()`，`if cs is None: return`——屏/屏内 action 之外调它，不报错也不生效。 ｜ `[SDK:renpy/common/00action_data.rpy:130-133]` ｜ 别在非屏上下文用屏变量动作 ｜ ✅
- 坑·`get_screen_variable` 拿未建变量＝NameError：get 要求变量已在 scope（§4），而 `default`/参数还没跑到的时机（如首帧前）拿就是错。set 反而允许新建。 ｜ `[SDK:renpy/display/screen.py:1246-1247]` ｜ get 前先确保该变量已被 default/参数建立 ｜ ✅
- 坑·`default` 不重置：`SLDefault.execute` 是 `if variable in scope: return`，同一 `ScreenDisplayable` 后续 update 不会把它改回初值——"重进即复位"要显式设（口径同 `techniques/minigame--二次进入小游戏必须显式复位-default只在新游戏开局生效一次.md`，勿双写）。 ｜ `[SDK:renpy/sl2/slast.py:1952-1960]` ｜ default 是"进作用域时的初值"不是"每帧复位" ｜ ✅
- 坑·modal/zorder/sensitive 是 eval 串不是即时值：它们在 `ScreenDisplayable.__init__` 用 `py_eval(self.screen.modal, locals=scope)` **建屏时求一次**；`find_focusable` 处才二次判 `not callable(self.modal)`。写表达式只在建屏那刻算一次。 ｜ `[SDK:renpy/display/screen.py:478-479]`、`[SDK:renpy/display/screen.py:527]` ｜ 改这些语义要靠重 show（重建）才生效 ｜ ⚠️
- 坑·节点 `unique=` 无效（本读）：注册自定义屏语句时传 `unique=True/False`，本版 execute 不读该字段（§1），改了没反应别 debug 半天。 ｜ `[SDK:renpy/sl2/slast.py:771]` ｜ 唯一性实际由 `_unique()` 决定 ｜ ⚠️

## 7 config 旋钮一览（施工时能扳的开关，均 ✅ 源码亲读）

- `config.predict_screens`：屏默认可否被预测（`Screen.__init__` 用它作 predict 默认）。 ｜ `[SDK:renpy/display/screen.py:274-278]`
- `config.screen_cache_size`：每个 screen 预测缓存条数上限（超出 `pop(0)`）。 ｜ `[SDK:renpy/display/screen.py:163]`
- `config.per_frame_screens`：名单内每帧强制 invalidate+update（帧率税源）。 ｜ `[SDK:renpy/display/screen.py:1700-1714]`
- `config.always_shown_screens` / `overlay_screens`：每交互兜底显示（`show_screen` if not showing）。 ｜ `[SDK:renpy/display/screen.py:1685-1698]`
- `config.transition_screens`：关则屏不参与转场（`_in_current_store` 直接返回 self）。 ｜ `[SDK:renpy/display/screen.py:631-632]`
- `config.screens_never_cancel_hide`：置真则 `cancel` 类不触发屏 hide。 ｜ `[SDK:renpy/display/screen.py:558-559]`
- `config.profile_screens`：名单内自动开 debug/profile（等价 F8 常驻）。 ｜ `[SDK:renpy/sl2/slast.py:2715-2716]`
- `config.variants` / `config.call_screen_roll_forward`：变体选择优先级 / call screen 是否进 roll forward。 ｜ `[SDK:renpy/display/screen.py:893-894]`、`[SDK:renpy/display/screen.py:292-295]`

## 8 交叉引用 / 未证实清单（诚实标注）

- 行为口径归位（本文件只讲机制，落点结论在别处，勿双写）：变量刷新的"谁写谁刷"→ `techniques/minigame--二次进入小游戏必须显式复位-default只在新游戏开局生效一次.md`；帧率读数→ `techniques/perf--帧率价目表-贵的是每帧重算不是效果本身.md`；样式 init 期求值一次→ `techniques/gui--样式在init期求值一次改变量不生效-正解是gui.variant加rebuild或preference.md`；
  - 屏语言语法/`use`/`add` 用法→ `skills/renpy-ui/references/screen-language.md`；续帧吐帧→ `techniques/minigame--实时玩法必须主动续帧-renpy-默认有变化才重绘.md`。 ｜ ✅
- ⚠️（源码可推、未实机跑，待主代理收口串行验）：§3 全链"改变量不刷/`restart_interaction` 触发重算/动作自带刷"的端到端表现；§4 set 后不 restart 不显、get/set 时机；§6 各坑的实际现象复现。
- ❓（未证实，需跑或读更多文件）：`renpy.profile_screen` 的实际读数（本队未跑）；`SLDisplayable.unique` 字段是否在某条我未覆盖的调用路径被间接消费（`renpy/ui.py`、`display/core.py` 未逐行读）；`showif` 子件非 Transform 时 `hide_response` 分支的退场细节（只读了 `sldisplayables.py:81-105`）。
- 事实源更正：任务给的交叉锚 `renpy/sl2/sl2.py` **本机 8.6.2 不存在**（`renpy/sl2/` 实为 `slast.py / sldisplayables.py / slparser.py / slproperties.py`）；本文件相关机制改从 `sldisplayables.py`+`slparser.py` 取证。 ｜ 见 §2、§6 ｜ ✅
