# define 与对象字段修改都不进存档，只有 default 与顶层赋值进

## 适用场景

在 Ren'Py 里声明任何**会变的游戏状态**：好感度、金钱、flag 集合、背包、日程、图鉴解锁进度、章节进度。

这是 VN 项目的**头号 bug 源**，症状是"玩到第三章发现好感度没生效"——不崩，只是静默丢数据。

## 做法

官方文档的示例（一字不改）：

```renpy
define a = 1            # 不保存
define o = object()     # 不保存
default c = 17          # 保存
label start:
    $ b = 1             # 保存
    $ o.value = 42      # 不保存！！
```

官方原话：**"only b and c will be saved"**。

三条硬规则：
1. **`define` 声明的变量不参与变更跟踪** → `a` 不存。官方对 define 的完整定性（`[DOC:python.html]`）：define 变量 "treated as constant, **are not saved or loaded**, and **should not be changed**"——不保存、**不加载**、也不该改；引擎不强制拦截，但改了 "will produce **undefined behavior**"（下面反例第一条的定性依据）
2. **改对象的字段不会把「变量名」加进存档跟踪集（roots）** → `define o = object()` 后 `$ o.value = 42`，`o` 的名字从没进 roots，真读档（新进程）回落 define 初值、改动全丢。**这是最阴的一种**：用 `define` 建一个 dict/list/对象，游戏里改内容，读档后丢失。（精确边界见「验证状态」C5 定案：`default` 容器因名字恒在 roots，原地改反而会被存——所以纪律是“会变的量一律 default”）
3. 官方原话：**"It is highly recommended to default every variable in your game that is susceptible to change."**

**适用面边界（2026-09-23 并入本批 tid 25245 一路，防本卡被读宽）**：本卡拦的是**定义期建出来的常量对象**（`define` 与 `init python` 里的赋值）上的原地改。**运行时才造出来的实例与容器不在拦阻范围内**：在 `label` 里给一个顶层名字赋值 `某类()` 造出的对象、以及 `default` 建的字典/列表/集合，名字都会被"顶层赋值"与 `default` 本身带进 roots ⇒ 对它们**原地改字段、原地改容器内容都进存档，也会被回滚撤销**。8.5.3 在这一步还替你做掉两件事：store 代码里没写基类的类会被自动补上可回滚基类（`[SDK:renpy/python.py]` 的 `visit_ClassDef`），字面量写出的 dict/list/set 会被重写成可回退容器（同文件的 `visit_Dict`/`visit_List`/`visit_Set`，四类可回退容器在 `[SDK:renpy/revertable.py]`，store 里的 `object` 本身就是那个可回滚基类，`[SDK:renpy/minstore.py]`）。⇒ **别把本卡读成"对象字段一律不能进档"**：能不能进档只取决于**名字在不在 roots**，不取决于"改的是字段还是整体重赋值"。上面第 1、2 条与「验证状态」的 C5 定案说的都是 define/init 那一侧；正面写出同一事实的姊妹配方见 `minigame--任务系统三层对象-目标计数加阶段链加改写分支指针-别把flag散进剧本.md` 与 `gui--可堆叠背包与商店把玩法编成-item-的-act-字段.md`。

**团队规范**（写进 `01state.rpy` 头部）：

```renpy
# 一切会变的量一律 default，集中在本文件，附注释说明用途与影响章节
default flags = set()
default affinity = {}
default inventory = []

# define 只用于真常量：Character、config、图鉴/成就定义
define e = Character(_("Eileen"))
define config.version = "1.0.0"
```

**复合状态修改时整体重新赋值最稳**（对 define 容器是必需救法；对 default 容器虽非严格必需——名字恒在 roots、原地改也会被存——但整体重赋值无歧义、不依赖 Revertable 细微差别，一律推荐）：

```renpy
# 错（读档后改动全丢）
$ affinity["alice"] = 5
$ flags.add("met_alice")

# 对
$ affinity = dict(affinity, alice=affinity.get("alice", 0) + 5)
$ flags = flags | {"met_alice"}
```

补充：
- `default` 支持命名 store：`default schedule.day = 0`（store 不存在会自动建）
- **禁止在 `init python` 里创建可变全局容器**
- 避免"未保存变量与已保存变量引用同一对象"（存读档断别名）
- 玩家在调整类界面存档要保留改动，用 `renpy.retain_after_load()`
- 可 pickle 约束：Render / Iterator / Generator / Coroutines / File-like / Network sockets / 内函数与 lambda 都不能进存档

## 出处

- `[DOC:save_load_rollback.html]` + `[DOC:python.html]`：上述示例与 "only b and c will be saved" 原话
- `（未公开的内部台账）` §6.1（该报告标注为官方文档原文示例）
- `（未公开的内部台账）` 规范二：define/default/`$` 三件套
- `docs/facts/minigame-capability-facts.md` F-30.4、P-02：不可 pickle 清单
- 既有踩坑记录（记忆）：「Ren'Py 中 nvl.rpy 被清空导致 GUI 参数失效」「拍板词形只记台账未入术语库致三重保护缺口」等同类"静默失效"事故
- 沙盒可跑样例：`sandbox/renpy-lab/game/c_probe.rpy` 的 `label c_state_demo`
- 可回滚基类与容器重写（「做法」适用面边界那一段的一手依据，2026-09-23 并入）：`[SDK:renpy/minstore.py]`（store 的 `object` 即可回滚对象基类）、`[SDK:renpy/python.py]`（`visit_ClassDef` 给无基类的类补基类；`visit_Dict`/`visit_List`/`visit_Set` 把字面量改写成可回退容器）、`[SDK:renpy/revertable.py]`（四类可回退容器与 `revertable_sorted`）。本批逐条在本机 8.5.3 源码读到，属**源码级一手**
- 三处社区同族实现（2026-09-23 并入，全部只是"读码 + 与本卡机制对表"，**没有一条跑过引擎**）：lemmasoft Cookbook tid 25245「Quest Log」（触发「做法」的适用面边界那一段，本卡被读成"对象字段一律不能进档"就是它点出的风险）；tid 46143「Event Handler with Lexer based controls」+ 附件 `01event_handler.rpy`（"只治一半"样本——本批在本机该附件副本上核到四处特征：对象建在 `init -2 python:` 里、写属性钩子把时钟那个量改写成 store 顶层名字、推进处显式打 checkpoint、而事件次数与上次触发时刻是塞在对象自带字典里原地追加的）；tid 25460「Alternate Menu (using Python/Class code)」+ 附件 `menuclass.rpy`、`conditions.rpy`（类属性那一条——本批核到类建在 `init python:` 里、屏动作处那个写字段的动作第一参传的是**类**、两份附件的同一基类定义行旁各留了一条同样的保留语气注释）。三例帖面均无授权声明 → 版权保留、只拆方法，代码与注释一行不搬

## 验证状态

✅ 官方文档原文示例（一手）。`default`/`define`/`$` 的保存语义是官方明文，非推断。

✅ **C5 争议已源码级定案（2026-09-11 主代理仲裁，五处 SDK 亲读；行号按 8.6.2 复核）＋端到端实测坐实（2026-09-15 S 路，两次独立引擎进程，7/7 格与源码级预测一致、污染检查 `mutate_runs=0`）**：跨读档持久化取决于「变量名在不在 roots（=ever_been_changed）」——`default` 变量被 `ast.py:2653` 显式加进 ever_been_changed、恒在 roots，其当前值（含容器原地改）被 pickle → 读档恢复；`define` 变量不加（`ast.py:2542-2572`）、不在 roots → 真读档（新进程）回落 define 初值 → 原地改丢失。存档 = `dump((roots, log))`（`loadsave.py:256,263`），get_roots 只收 ever_been_changed（`rollback.py:664-684`）。详 `sandbox/renpy-lab/game/m_c5_arb.rpy` header 与 team-C `engine-behavior-verdicts.md §5`；端到端七格读数、对象 id 层与 save 对象图摘录见 `（未公开的内部台账）` 的 ❓1 节（该节含复算步骤）。**测量时机坑**：判「名字有没有进 `ever_been_changed` / roots」必须在**过了一个交互检查点之后**读；改动语句刚执行完立刻读会假阴性（S 路 v1 因此只读到两个 `default`，差点误判成「define 重赋值不进 roots」）。

✅ **“整体重新赋值”修法实证支持**：team-C 象限4b（default dict 整体重赋→RESTORED）+ 象限4a（define 标量被 $ 重赋→进 roots）均实测坐实。

⚠️ **一处精化（勿被同进程实测误导）**：Ren'Py 把 dict/list/set 字面量与 object() 都编译成 Revertable 容器（`minstore.py:39-56`+`python.py:670-700`），原地改会记进 `log.mutated`（回滚腿，`revertable.py:71-82`）。因此**同进程** `renpy.load` 会让 define 容器显示“改还在”——那是 **`renpy.load` 把执行点回退到检查点、改动语句在新上下文里被整段重放**的结果（成因 2026-09-15 由 S 路 v1 实验订正；旧表述写作“内存单例从未重置的假象”），不是存档恢复（team-C 甲方象限3 即此，与 S 路 v1 同构）。真读档（新进程）define 容器仍回落初值。**配套判据**：任何“存→读”探针的读数必须自带一个“改动块执行了几次”的计数器，且 load 之后必须为 0，否则分不清“恢复”与“重放”。

✅ **端到端已实测（2026-09-15 S 路，原 ❓ 撤除）**：跑通新进程 `save → quit → relaunch → load`（同 harness 的 `test` 在本宿主 6 次运行里 2 次自退 4 次挂起，须自行杀进程）。分格裁定：**`$` 顶层重赋值的 define 变量真的入档并恢复**（名字进 roots → 进 save 对象图 → 新进程读回后连对象 `id()` 都换了）；**define 容器原地改字段、改对象属性不入档**（新进程回落 init 值、对象 `id()` 未变），官方示例 `$ o.value = 42  # 不保存！！` 与 "only b and c will be saved" 至此有一手运行证据。附带：`define d = {}` 在 8.5.3 编译成 `RevertableDict`、`define o = object()` 编译成 `RevertableObject`。口径范围未变——本条只把「推论级」升到「端到端实测」，官方对 define 的定性（不保存、不加载、不该改，改了是 undefined behavior）仍是第一纪律。

⚠️ **2026-09-23 并入的「适用面边界」段与三条社区样本的定级**：边界段引的两件引擎铺垫（无基类的类被自动补上可回滚基类、字面量被重写成可回退容器）是**源码级一手**，本批在本机 8.5.3 逐处读到（锚见「出处」）；但"运行时在 label 里造的实例、`default` 容器原地改字段照样进档"这半句**本卡没做单独端到端复测**——C5 那轮的七格覆盖的是 define 侧与 default 侧，没测"label 内现造实例改字段"这一格，故边界段整体定 ⚠️（机制一手、缺该象限实测）。三条社区样本（"只治一半"、类属性/把写字段的动作目标传成类）一律 ⚠️ 机制推演，本批零引擎运行。**升 ✅ 的探针口径现成**：照本条上面那段 ⚠️ 的制式（计数器 + load 之后必须为 0），补两格跑新进程 save → quit → relaunch → load 即可——一格"label 内现造实例改字段"、一格"状态写在类属性上"。

## 反例

- **不要**把 `define` 当"常量优化"用于任何会变的量。它不是优化：define 的名字压根没进 roots，所以**不保存也不加载**（官方明写，`[DOC:python.html]`），并且改动被官方定性为 **undefined behavior**——即使看起来能工作，也是错写法，不得当配方
- **不要**用 `define cfg = {}` 然后 `$ cfg["x"] = 1`。这是本条要防的最阴写法，看起来完全合理，读档后静默归零
- **不要**把 Character 对象改成 `default`。Character 是真常量，`define` 才对；`default` 会让它进存档、增大体积且无意义
- **反过来的坑**：`config.*` 必须用 `define`（如 `define config.version`、`define config.steam_appid`），用 `default` 是错的
- **不要**拿“同进程 load 后改动还在”当“define 原地改能入档”的证据。team-C `engine-behavior-verdicts.md` §4 象限3 那条“define dict 字段改进档”是**重放污染的假读数**：2026-09-15 S 路的引擎自落 save 对象图里 `s01_def_dict` 零命中，新进程 load 后该对象 `id()` 未变 ⇒ 值根本没进档（成因见「验证状态」⚠️ 段）。
- **别把这条当成"所有 `$` 都安全"**。`$` 只对**顶层名字赋值**触发跟踪（把名字加进 roots）；`$ obj.attr = x`、`$ lst[0] = x`、`$ d["k"] = v` 这类**原地改不加名字进 roots**——对 `define` 容器就意味着真读档丢失。（注：`default` 容器名字本就恒在 roots，其原地改的当前状态会被存；但别依赖这条细微差别，会变的量一律 default + 整体重赋值最稳）
- **社区同族实现的"只治一半"样本**（2026-09-23 并入 tid 46143 一路；⚠️ 机制推演，本批未实测）。一份日程/事件调度实现里同时存在两套状态，两套命运不同：游戏时钟那个量被类的写属性钩子特判劫持成"写 store 的顶层名字"、推进处再显式打一次 checkpoint ⇒ 这一半按本卡第 2 条的救法是通的（顶层名字被赋值进 roots）；而每个事件"触发过几次""上次何时触发"却是塞在对象自带的那张字典里原地追加的 ⇒ 那一半没治，名字从没进 roots。**后果读法：真读档（新进程）后时钟留得住、事件次数回落到初始值，声明"最多触发三次"的事件又变成满次数**——而示例工程每走一步就地推时钟、demo 只跑一局，把这个洞盖住了。**"只治一半"比抽象论述更有说服力**：同一个对象里两套状态，恰好是本卡第 2 条与上一条"别把这条当成所有 `$` 都安全"的合订本。⚠️ 该回落是按本卡机制推出来的，未跑引擎；原件系 2015 年前后老件、另有与本条无关的硬伤，不得当配方照抄。
- **别把状态写在类对象上**（2026-09-23 并入 tid 25460 一路；⚠️ 机制推演，本批未实测）。那份社区菜单实现把类建在 `init python:` 里，状态直接以**类属性**的形式挂在类上，屏动作里还把 `SetField` 的**目标位传成类本身**去改这个类属性。这条通路上**没有任何 store 顶层名字被赋值** ⇒ 名字进不了 roots ⇒ 按「验证状态」的 C5 定案它**不进存档**；回滚那一腿同样可疑：可回退跟踪是挂在可回退容器与实例上的，**类对象本身不是实例**。同一位作者在类定义那一行旁边留了一条**自带保留语气**的注释（读来是"类这东西居然也能跟回滚一起用"的惊讶口吻），等于自认这条路当年并未被确证。定性：⚠️ 机制推演、未实测；要落地这条象限，探针必须自带"改动块执行了几次"的计数器并遵守本卡 ⚠️ 段那条制式。**能确定的只有一件事**：类属性这条路上没有任何机制替你把关，与本卡"会变的量一律 default"正好相反。

## 升级条件

本条 + 存档兼容五纪律（`old-game/` 归档、Add From To Calls、`after_load_callbacks` 迁移链、`config.version`、缩略图尺寸勿改）+ 存档五连（checkpoint / retain_after_load / backup 补发 / observing 旗 / 版本迁移链）已有内在流程关系。

**B 队 B1-4 把这三块在沙盒实测跑通后，应合并成 `renpy-save-compat` 技能**——发布前存档兼容检查是有明确多步流程、明确坑、明确判断的场景，够格建技能。目前先以技巧卡形态存在。

按 CONVENTIONS 第一节「空壳判据」：不要现在建，等真实踩坑经验到位再建（前例：`renpy-release-build` 技能就是明确决定"待项目临近发布时再建"）。
