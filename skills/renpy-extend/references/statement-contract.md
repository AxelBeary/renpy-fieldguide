# L3 语句契约一手核——`renpy.register_statement` / parameter / 命名空间 / 局部标签

> 触发条件：要**自己造一条 Ren'Py 脚本语句**（不是 screen 语言、不是 displayable），需要参数逐键语义、登记时机、命名空间与标签规则的一手判据时才读。
> 版本锚：本机 SDK 读到的源码树是 **main 8.7.0 / fix 8.6.2**（`[SDK:renpy/versions.py:54-56]`），文档集 117 页。
> 与 `references/statement-extension.md` 互补：那份是 L3 表面速查（含文本标签/Ruby/转义），**本份是 `register_statement` 的逐键契约 + 地基机制**，两者不重复。
> 标注（图例，非真锚点）：源码锚写作 SDK 前缀 + renpy 相对路径 + 冒号行号；文档锚写作 DOC 前缀 + 页名.html（不带行号）。等级：✅一手 / ⚠️源码有文档无或口径存疑 / ❓未实机跑（并行期禁跑引擎）/ 🔧作者建议。

---

## 1. `renpy.register_statement` 完整参数契约

**真身**：`renpy.register_statement` 就是 `renpy.statements.register` 的导出别名 `[SDK:renpy/exports/__init__.py:250-252]`；`renpy.register_sl_statement` 则是 `renpy.sl2.slparser.CustomParser` `[SDK:renpy/exports/__init__.py:246]`。
官方自己造语句时**直接调** `renpy.statements.register('nvl clear', ...)` `[SDK:renpy/common/00nvl_mode.rpy:644]`、`register('voice', ..., translatable=True)` `[SDK:renpy/common/00voice.rpy:645-652]`。

**登记机制**（`register` 本体 `[SDK:renpy/statements.py:37-365]`）：
- 全局两张表：`registry = {}`（tuple 前缀 → 方法字典）`[SDK:renpy/statements.py:32]` 和 `parsers = renpy.parser.ParseTrie()` `[SDK:renpy/statements.py:34]`。
- `name = tuple(name.split())` `[SDK:renpy/statements.py:255]`：空格分隔的词变成**前缀元组**，插进 `renpy.parser.statements` 这棵与内置语句共用的前缀字典树 `[SDK:renpy/statements.py:358]`、`[SDK:renpy/parser.py:527-562]`。树的最深匹配叶决定用哪个 parse 函数，匹配不到就落 `default`——即 say 语句。
- 空串 name → `tuple()` → 占 `default` 叶，**整条替换 say**（见下方 warning）。

### 1.1 `block` 的真实语义边界（最易写错）

合法值只有七个，其它值**直接抛异常**（不是静默降级）：
`[SDK:renpy/statements.py:282-283]` `if block not in [True, False, "script", "script-possible", "atl", "atl-possible", "possible"]: raise Exception(...)`。

| 值 | 语义 | parse_user_statement 里的动作 `[SDK:renpy/statements.py:301-318]` |
|---|---|---|
| `False`（默认） | 不期望块 | `l.expect_noblock(...)`，写块就报错 |
| `True` | 必须有块 | `l.expect_block(...)`，块内容由你的 `parse` 自己读 `l.subblock_lexer()` |
| `"possible"` | 可有可无 | 什么都不做（不预解析） |
| `"script"` | 块按 **Ren'Py 脚本**解析 | `renpy.parser.parse_block(l.subblock_lexer())` 存进 `rv.code_block` |
| `"script-possible"` | 有块当 script，无块当 False | 仅 `l.subblock` 非空时 parse_block |
| `"atl"` | 块按 **ATL** 解析 | `renpy.atl.parse_atl(...)` 存 `rv.atl`，执行时以 `atl=` 关键字传给 `execute` |
| `"atl-possible"` | 有块当 atl，无块当 False | 条件同上 |

⚠️ **纠正旧卡**：`statement-extension.md` 把合法值写成 `False|"script"|"atl"|"block"`，其中 **`"block"` 不是合法值**（会 raise）；漏了 `"possible"`/`"script-possible"`/`"atl-possible"`。正确六态见上。请主代理订正（见 ledger）。

### 1.2 必填 / 可缺 / 缺了会怎样

- 只有 `name` 位置必填；其余全是关键字、默认 `None`。**缺方法不报错、是功能静默缺席**：调用侧统一走 `registry[name].get(method)`，取不到返回 `None` `[SDK:renpy/statements.py:389-401]`，ast 侧 `call()` 拿到 `None` 就跳过该阶段 `[SDK:renpy/ast.py:2259-2266]`。
- `parse` 是唯一"事实上必填"的键：没有它 `parse_user_statement` 里 `parsed = name, parse(l)` 会 `TypeError`。
- 不写 `execute` → 语句能解析、能过 lint，但**执行时啥也不做**（空壳，和 SKILL.md 硬约束#2 同类坑）。
- 8.6.2 新增尾参 `strict_expression=False`：为真时 parse 期从 lexer 取的 Python 表达式在加载时做语法检查；为假时只在求值时报错（lexer 的 `rest(strict=)`/`expr=` 可逐次覆盖）；见 [SDK:renpy/statements.py:60]、[DOC:cds.html]。
- `label` 函数存在时**自动** `force_begin_rollback = True` `[SDK:renpy/statements.py:257-258]`（可被 jump/call 的语句必须打断快进）。

### 1.3 各钩子在运行期由谁回调（`ast.UserStatement`）

| 参数 | 何时被引擎调 | 锚 |
|---|---|---|
| `parse(l)` | 解析期；收 Lexer，返回的对象原样喂给其它所有钩子 | `[SDK:renpy/statements.py:323]` |
| `execute(o)` | 执行期；`atl` 块以 `atl=ATLTransform` 关键字追加 | `[SDK:renpy/ast.py:2298-2312]` |
| `execute_init(o)` | init 期，priority 0 | `[SDK:renpy/ast.py:2268-2274]` |
| `execute_default(o)` | 与 default 语句同批跑：init 后开局前、读档后、回滚后、lint 前 | `[SDK:renpy/ast.py:2272,2314-2316]` |
| `next(o[, first_block_label])` | 决定控制流：返回 label 串/进块/None 顺延 | `[SDK:renpy/ast.py:2353-2362]` |
| `label()` | 解析期算语句名，返回串即可被 jump/call | `[SDK:renpy/ast.py:2213]` |
| `predict(o)`/`predict_all`/`predict_next` | 预测期返回 displayable / 后继 | `[SDK:renpy/ast.py:2318-2342]` |
| `reachable(o,is_reach,name,next,block0)` | lint 可达性自定义，返回集合 | `[SDK:renpy/ast.py:2379-2411]` |
| `post_execute`/`post_label` | 追加一条 `PostUserStatement` 节点在其后执行 | `[SDK:renpy/statements.py:346-348]`、`[SDK:renpy/ast.py:2455-2474]` |
| `warp()` | 快进期是否执行本语句 | `[SDK:renpy/ast.py:2373-2377]` |
| `lint(o)` | lint 期，调 `renpy.error` 报告 | `[SDK:renpy/statements.py:96-98]` |
| `translation_strings()` | 上报可翻字符串（`(行号,串)` 或串） | `[SDK:renpy/ast.py:2442-2452]` |

### 1.4 `init` / `init_priority` / `post_execute` 的硬语义

- `init=True`：语句不在 init 块里时**自动包一层 `ast.Init`** `[SDK:renpy/statements.py:350-354]`。⚠️ 与 `execute_init` 互斥——包进 init 会让 `execute_init` 和 `execute` 同时刻跑（docstring 明警 `[SDK:renpy/statements.py:146-148]`）。
- `init_priority`：可为 int，也可为"收 parse 对象返回 int"的函数 `[SDK:renpy/statements.py:157-161]`；最终 init 值 = `priority + l.init_offset` `[SDK:renpy/ast.py:2275-2296]`。⚠️ 版本兼容点：`UserStatement.init_priority` 节点字段是 **8.4 之前**存的旧形态，新实例应保持 `None`，
  - 8.4+ 改从 registry 取 `[SDK:renpy/ast.py:2191-2196]`——拆老 rpyc 时会看见节点上的 `init_priority`。
- `post_execute`/`post_label`：一旦提供，**改的是 .rpyc 内容本身**（多插一个节点），官方 docstring 明说需 **Force Compile** 才生效 `[SDK:renpy/statements.py:172-175]`。❓ 未实机验证强制重编行为（并行期禁跑 lint/compile）。

### 1.5 `translatable` 的真/假口径（源码内注释是过时的）

- 签名行内注释写 `translatable=False, # Not used.` `[SDK:renpy/statements.py:47]`，**但**同一函数体 `rv.translatable = translatable` `[SDK:renpy/statements.py:330]`，且翻译分组真的读它：`elif i.translatable: group.append(i)` `[SDK:renpy/translation/__init__.py:454]`。✅ 一手结论：**`translatable` 有效**，行内注释是陈旧残留，别信注释信代码。
- 语义：把单行语句并入其后 say 的翻译块；**只能对单行语句设 True**（有块的不行），`voice`/`nvl clear` 就是这么用的 `[SDK:renpy/statements.py:150-155]`、`[SDK:renpy/common/00voice.rpy:651]`。

### 1.6 三个"根本不存在"的键（防幻觉，负证据）

任务点名的 `early_blocks` / `post_indent` / `lexer_kwargs`：
- `.py` 通道：全 `<RenPySDK>\renpy` 搜 `early_blocks|post_indent|lexer_kwargs` **0 命中**；`register` 签名里也无 `[SDK:renpy/statements.py:37-59]`。
- `.rpy` 通道：`register_sl_statement` 在 `00iconbutton.rpy:23` 有真实调用（阳性对照，证明通道有灵敏度）；`CustomParser.__init__(self, name, children="many", screen=None)` 只有这三参 `[SDK:renpy/sl2/slparser.py:1167]`，同样无上述三名。
- 结论：这三个名字**在 `register_statement` 和 `register_sl_statement` 都不存在**，臆造名，别写。✅（`early_block` 唯一近似命中是内部函数 `run_early_blocks` `[SDK:renpy/translation/__init__.py:737]`，与参数无关）。

---

## 2. `parameter.py` 地基 + Lexer 词法能力复用

**定位纠正**：`parameter.py` **不是**词法解析器，是**运行期参数数据模型**；把源码文本解析成参数的是 `parser.py` 的 `parse_parameters`/`parse_arguments`。两者配对构成"造语句的参数地基"。

### 2.1 `parameter.py` 提供什么

- `Parameter` 五种 kind：`POSITIONAL_ONLY / POSITIONAL_OR_KEYWORD / VAR_POSITIONAL / KEYWORD_ONLY / VAR_KEYWORD` `[SDK:renpy/parameter.py:44]`。
- **默认值是"可在调用时求值的字符串"**：`Parameter.default` 存源码串，`default_value()` 才 `renpy.python.py_eval` `[SDK:renpy/parameter.py:30-36,57-58]`。这就是 label/screen/transform 默认参数"每次调用重算"的根因（`[DOC:label.html]` 的 PEP570 两例外之一）。`ValuedParameter` 才是"已求值的经典 Python 默认值" `[SDK:renpy/parameter.py:90-106]`。
- `Signature.apply(args, kwargs, ...)`：把实参配对到形参的绑定算法（仿 `inspect.Signature._bind`，但直接返回 scope 字典、惰性套默认）`[SDK:renpy/parameter.py:247-402]`。非 developer 模式强制 `ignore_errors=True`——**缺参在 release 下静默，不抛**`[SDK:renpy/parameter.py:259-260]`。
- `ArgumentInfo`：调用点参数表（`(keyword, expression)` 列表 + `starred_indexes`/`doublestarred_indexes` 记录 `*`/`**` 拆包位）`[SDK:renpy/parameter.py:471-526]`；`evaluate(scope)` 出 `(args, kwargs)`。CDS 里 `l.arguments()` 返回的就是它。
- `apply_arguments(parameters, args, kwargs, ...)` 模块级入口，`screenlang`/`ast` 复用 `[SDK:renpy/parameter.py:458-468]`。

### 2.2 词法侧（`parser.py` / `lexer.py`）——CDS 怎么复用

- `parse_parameters(l)` 按 **PEP 570** 解析 `(a, b=1, /*, c, *d, **e))`，产出 `Signature`；`/`→pos-only、`*`→kw-only、`*args`/`**kwargs`、默认值走 `l.delimited_python("),")` 存成串 `[SDK:renpy/parser.py:337-453]`。`label`/`screen`/`transform`/CDS 的参数表都由它造。
- `parse_arguments(l)` 按 **PEP 448** 解析调用点 `f(x, *a, k=v, **kw)`，产出 `ArgumentInfo` `[SDK:renpy/parser.py:456-520]`。
- **CDS 复用姿势**：`parse` 函数里直接调 `l.arguments()`（→`parse_arguments`）拿调用参数、`renpy.parser.parse_parameters(l)` 拿签名，`execute` 里用 `renpy.parameter.apply_arguments(self.parameters, args, kwargs)` 绑定——和官方 label 传参同一套，省得自己拆括号。
- **Lexer 方法清单**（`parse(l)` 可用，一手定位）：`advance` `[SDK:renpy/lexer.py:731]` · `match`/`keyword`（配对、关键字）`[SDK:renpy/lexer.py:825,850]` · `checkpoint`/`revert`（回溯）`[SDK:renpy/lexer.py:1572,1589]` · `eol`/`expect_eol` `[SDK:renpy/lexer.py:907,917]` ·
  -  `expect_block`/`expect_noblock`/`subblock_lexer` `[SDK:renpy/lexer.py:939,925,954]` · `renpy_statement`/`renpy_block`（把控制流交回引擎解析标准语句）`[SDK:renpy/lexer.py:1711,1740]` · `simple_expression`/`delimited_python`/`python_expression` `[SDK:renpy/lexer.py:1471,1392,1421]` · `require`/`rest`
  -  `[SDK:renpy/lexer.py:1622,1646]` · `catch_error`（子块内多点报错）`[SDK:renpy/lexer.py:865]` · `label_name`（见 §7）`[SDK:renpy/lexer.py:1200]`。
- 另可 `renpy.lex_string(text)` 手工造 Lexer 解析任意串 `[SDK:renpy/lexer.py:1895]`（`[DOC:cds.html]` 有例）。

### 2.3 可变参数与"配对"要点 🔧

- `Signature.apply` 里：pos-only 被当关键字传 → `_raise TypeError`；`*args` 吃掉余下位置；`**kwargs` 吃余下关键字；无 `**kwargs` 且多传关键字且非 `_ignore_extra_kwargs` → `TypeError` `[SDK:renpy/parameter.py:393-398]`。**release（非 developer）一律吞错**，所以 CDS 传参写错在正式包不报——自检必须开 developer 跑。❓ 未实机对比两种模式的报错形态。

---

## 3. `statement_equivalents`——"语句等价形式"是什么、何时写

`[DOC:statement_equivalents.html]` 一手：

- **定义**：为让 Ren'Py 能用纯 Python 写，**每条脚本语句都有一个 Python 等价函数**（或一串调用模式）。如 say 等价于 `renpy.say(who, what, *args, **kwargs)`，或直接"把 Character 对象当函数调" `e("Hello.")`。
- **代价**（页首原话）：用等价形式**通常丢掉 Lint 检查与预测优化**，"less easily checkable and possibly less fluid"，某些特性还会**失效**——例如"跳过已看过的对话"只有原生 say 有、Python 版没有（页内 Warning）。
- **proxy functions（反方向）**：你可以定义一个普通 Python 函数，**当角色用**塞进原生 say 语句 `l "..."`。约束：函数要么忽略未知 `**kwargs` 要么转交给 Character（否则将来引擎加关键字会炸）；`interact=True` **恒被传入**（除非手动 `(interact=False)`）；`e "..." (what_size=32)` 解析成 `e("...", what_size=32, interact=True)`。
- **何时写等价形式** 🔧：当你的 CDS 逻辑需要在 `$`/`python:` 块里也能调时，就该同时暴露一个纯函数等价体；但要清楚这样**绕过 lint/predict**，关键路径优先用语句形式。
- **与"替换 say"的连锁**：`register_statement("")` 占 default 叶替换 say `[SDK:renpy/statements.py:68-71]`，而等价形式**不支持 `id` 与翻译系统**，故自定义 default 语句的游戏基本用不了这两特性——这是 statements.py warning 的原委 `[SDK:renpy/statements.py:244-252]`（在线文档有该 warning；本地 8.6.2 文档集是否收录 ❓ 见 statement-extension.md 同款存疑）。

---

## 4. 命名空间与前缀——写 CDS/自定义语句必撞的规则（正面版）

`[DOC:namespaces.html]` 主要是给编辑器补全的**名词表**，实质规则散在源码与 `python early`。正面整理：

### 4.1 三条硬登记规则（一手 `cds.html`）

`[DOC:cds.html]` Usage 节原文三条约束，逐条对源码：
1. **CDS 必须定义在 `python early` 块里**——`python` 语句的 `early` 关键字 → `ast.EarlyPython`，在**解析期**执行 `[SDK:renpy/parser.py:1087-1106]`。普通 `init python` 太晚（脚本编译期就要读 trie），官方 `voice` 即 `python early hide:` `[SDK:renpy/common/00voice.rpy:602]`。
2. **不能在定义它的那个文件里使用它**——因为该文件早于登记点已被解析，trie 里还没有这个名字 → 当 say 处理 → `unknown statement`。实践：登记放 `01xxx.rpy`（文件名前缀保证先加载），使用放别的文件。🔧
3. 与 `game/libs/`、`game/mods/` 的加载顺序细节见 `cds.html`（mods 可覆盖）。

### 4.2 `store` 与 init-namespace

- 默认脚本命名空间是 **`store`**；`$`/`python`/`define`/`default` 写进 `store`，`python in store.<名字>` 改写目标命名空间 `[SDK:renpy/parser.py:1093-1094]`（`store = "store." + dotted_name`）。
- **带冒号的命名空间＝init 期命名空间**，开局后不得改：`config:` / `build:` / `define:` / `director:` / `gui:` / `bubble:` `[DOC:namespaces.html]`。不带冒号的是运行期可读写的：`renpy`/`ui`/`im`/`style`/`preferences`/`persistent`…
- `gui:` 特殊：受 `gui` 命名空间影响的 `define` 语句在**翻译切换时会重跑** `[DOC:namespaces.html]`。
- `ui`/`im` 两个命名空间**多数已废弃**（页内原话），只 `ui.adjustment`/`ui.interact`/`ui.callsinnewcontext`/`ui.invokesinnewcontext` 尚存——别在 CDS 里靠 `ui.*` 画图。

### 4.3 `renpy.importer` 的导入改写（CDS 附带模块怎么被 import）

`[SDK:renpy/importer.py:142-361]`：
- `RenpyImporter` 是插到 `sys.meta_path[0]` 的 meta-path finder/loader `[SDK:renpy/importer.py:358]`，让 `import` 能从 Ren'Py 的搜索路径（游戏目录、档案、tl 感知）取**纯 Python 模块**。
- 无 `__init__.py` 的目录 → **namespace package**（`is_namespace`）`[SDK:renpy/importer.py:206-207]`。
- **`_ren.py` 被排除**出模块缓存：`if not fn.endswith("_ren.py")` `[SDK:renpy/importer.py:221]`——那是"用 Python 写 .rpy 风格"的预处理件，importer 视其产物为 `.py`。
- `renpy.add_python_directory(path)` 在 `import` **之前**把相对游戏目录的路径加进搜索前缀 `[SDK:renpy/importer.py:341-352]`——CDS 想把 helper 类放独立包时用它。

### 4.4 命名空间 × 标签前缀

`label_name` 产出的 `global.local` 是**标签命名空间**（不是 store），与 Python 命名空间正交，详见 §7。`jump`/`call` 里的 `.local` 靠 `l.global_label` 补全 `[SDK:renpy/lexer.py:1191-1233]`。

---

## 5. `versions.py` 与版本兼容旋钮——真相与拆包取证意义

**任务前提纠正**：`renpy.versions.py` **不管**读 .rpy 的版本兼容，它是**引擎自身的构建身份**：`Version("main", (8, 7, 0), "TBD")`、`Version("fix", (8, 6, 2), "Real Artists Ship")` 写进 `branch_to_version`，靠 git 分支生成 `vc_version.py` `[SDK:renpy/versions.py:22-269]`。

- **没有 `config.pyToml`**：`.py` 全库 + config.py 两通道 **0 命中**（阳性对照用 `register_sl_statement` 存在，见 §1.6）→ 臆造名，别写。✅
- **真正的兼容旋钮是 `config.script_version`（tuple）+ `script_version.txt`**：00compat 从 `script_version.txt` 读入 `config.script_version`（还有更早的 `config.early_script_version`）`[SDK:renpy/common/00compat.rpy:366-399]`，
  - 然后 `compat(x,y,z)=config.script_version<=(x,y,z)` 逐条翻几十面旗帜 `[SDK:renpy/common/00compat.rpy:433-434]`。老工程若自带 `renpy/__init__.py` 里 `version_tuple=(6,99,12,4,...)`，被强制识别为 6.99 老工程 `[SDK:renpy/common/00compat.rpy:415-416]`。
  - `config.script_version` 存在时还会关 developer `[SDK:renpy/common/00library.rpy:337-338]`。
- CDS 相关的兼容旗标：老工程 `config.cds_label_callbacks = False` `[SDK:renpy/common/00compat.rpy:69]`——即老版本 CDS 不触发 label 回调（见 §7）。

**对老工程 / 拆包取证的意义** 🔧：
1. 拆出来的 `.rpyc` 是 pickle，对象靠 `renpy.object.Object` 的**版本化反序列化**迁移：`__getstate__` 塞 `__version__`，`__setstate__` 发现版本不符就调 `after_upgrade(version)` 补字段 `[SDK:renpy/object.py:38-92]`（`ScreenLangScreen`、`ArgumentInfo` 都实装了 `after_upgrade` `[SDK:renpy/parameter.py:476-489]`）。→ 反编译老 rpyc 时，
**类上挂的 `__version__` 决定你看到的字段形态**（如 8.4 前的 `UserStatement.init_priority` 在节点上，§1.4）。
2. `nosave` 列出的字段**不进存档** `[SDK:renpy/object.py:46-60]`——取证时"某字段在 rpyc 里没有"可能是被 `nosave` 剔除，而非版本差异。
3. 判定"这包是老引擎产物"：看 `script_version.txt` 是否存在、`vc_version.py` 的 branch/version/name，而不是找 `config.pyToml`。

---

## 6. `debug.py` / `easy.py` / `curry.py` / `object.py` / `importer.py` 各管什么 + 值得登记的官方开发期入口

| 文件 | 管什么 | 值得登记的"官方自用/开发期"入口 | 锚 |
|---|---|---|---|
| `easy.py` | "让用户省事"的强转与工具 | ✅ `renpy.displayable`（串→displayable，CDS 参数强转靠它）、`renpy.split_properties`（按前缀拆属性字典，做带属性 CDS 好用）、`easy.run_callbacks`（label 回调执行器，ast 调它）、`easy.predict`、`to_list/to_tuple`、`timed`（开发计时） | `[SDK:renpy/easy.py:100,230,302,216,224]`、`[SDK:renpy/ast.py:2306,2323]` |
| `curry.py` | 可 pickle、可比较、可哈希的函数偏应用 | `Partial`（继承 `functools.partial` 加 `__eq__`/`__hash__`）、`Curry`（遗留）、`renpy.curry`/`partial`。CDS 若把回调塞进 revertable/screen focus 结构，需要它们的 eq/hash 去重 | `[SDK:renpy/curry.py:30,72,109,123]` |
| `object.py` | 引擎自序列化基类 | `Object.__getstate__/__setstate__`+`after_upgrade`（§5 版本迁移）、`Sentinel`（按名互斥、可 pickle 的哨兵） | `[SDK:renpy/object.py:33,107]` |
| `importer.py` | 让 `import` 走 Ren'Py 搜索路径 | `renpy.add_python_directory`（已文档化，§4.3）；`_ren.py`/namespace-package 处理 | `[SDK:renpy/importer.py:341]` |
| `debug.py` | 开发期诊断，普通运行不启用 | ⚠️ **没有稳定 API 面**：只有一个由环境变量 `RENPY_DEBUG_MAIN_THREAD_OPEN` 门控的 `builtins.open` 猴补丁，打印主线程 open 调用栈，诊断"init/主线程里乱开文件" | `[SDK:renpy/debug.py:43-74]` |

结论：`debug.py` 对本仓"开发期入口"清单**几乎无贡献**（就是个诊断 env hook，不是官方推荐 API），别把它登记成能力；其余四个各有一两个真身值得（`easy` 最强，`curry`/`object` 偏机制，`importer` 有 `add_python_directory` 文档入口）。🔧

---

## 7. 8.5.0 Local Labels——一手实现、约束、与可达性工具的关系

### 7.1 是什么（changelog 8.5.0）

`[DOC:changelog.html]` 8.5.0 "Local Labels" 节：局部标签被**放宽到可与任意全局标签配对**，且**可跨文件**——`chapter_1_part_1.rpy` 里 `label chapter_1:` + `label chapter_1.part_1:`，`chapter_1_part_2.rpy` 里 `label chapter_1.part_2:`。`jump`/`call` 表达式也能取 `.local` 形式的名字。

### 7.2 实现（`lexer.py` + `parser.py`，一手）

- 全限定名格式 **`global.local`**：`Lexer.label_name()` 解析标签名，若以 `.` 开头（相对式 `.local`）→ 用当前 `self.global_label` 补成 `global.local`；若是 `name.rest`→同样拼 `global.local`；否则就一个 `global` `[SDK:renpy/lexer.py:1200-1233]`。返回的即 AST 节点名——**存的时候已是全限定**。
- `set_global_label(label)`：解析 `label` 语句时把 `global_label` 设成点号前那段；对 `.local`（首字符是点）不覆盖 `[SDK:renpy/lexer.py:1191-1198]`。`label_statement` 先 `label_name()` 再 `set_global_label(name)`，于是**同一全局标签体内**后续 `jump .x` 能解析成 `body.x` `[SDK:renpy/parser.py:1111-1114]`。
  - `menu`/`jump`/`call` 也各自 `label_name()`/带 `global_label` `[SDK:renpy/parser.py:690,744,757,765]`。
- 声明三写法（`[DOC:label.html]` 一手）：① 全局体内 `label .local:`；② 别处用全名 `label global.local:`（这**不**声明 global 本体）；③ 引用：同体内 `jump .local` 相对，或跨体 `jump global.local` 全名。控制台**不接受未限定的局部标签** `[SDK:renpy/common/00console.rpy:990]`。
- 与 label 回调：CDS 的 label 回调在 `execute` 里由 `config.cds_label_callbacks` 门控 `[SDK:renpy/ast.py:2305-2307]`，老工程关旗标则不触发（§5）。

### 7.3 与仓库可达性图的关系 ⚠️（会不会算错——会，且只错在相对点号式）

读 `tools/reachability/reachability_graph.py` 的正则（本队**未跑该工具**，纯读源码，⚠️）：
- `RE_LABEL = ^label\s+([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)*)...` `[reachability_graph.py:45-46]`：**名首字符必须是字母/下划线**。
  - `label chapter_1.part_1:`（全限定式）→ 正常入 `self.labels["chapter_1.part_1"]` ✅。
  - `label .local:`（相对式）→ 首字符是 `.`，**不匹配** → 这条局部标签声明**根本不进图**，节点直接丢。
- `RE_JUMP_CALL = ^(jump|call)\s+(...)?([A-Za-z_][A-Za-z0-9_.]*)?` `[reachability_graph.py:56-57]`，target 组同样要求首字符 alnum：
  - `jump .another_local`（相对式）→ target=None → 走 `[reachability_graph.py:181-182]` 判为 `jump_expr`/动态，记进 dynamics 而**不建边**。
  - `jump global.local`（全名式）→ 正常建边到 `labels["global.local"]` ✅。

**后果**：用**相对点号式**写的局部标签（`label .x:` 与 `jump .x`）会被该工具当作不存在/动态跳转——局部标签节点缺失、其 in_edges/fallthrough 统计失真，相邻语句可能被**误判不可达或漏报**。全限定式（`label g.x:`/`jump g.x`）不受影响。引擎侧两者等价（都归一到 `g.x`），差异纯在工具的文本级解析。✅机制 / ⚠️算错结论未实机复算。

🔧 建议（写 ledger 请主代理定夺，本队不改工具）：让 `RE_LABEL`/`RE_JUMP_CALL` 兼容首字符为 `.`，并像引擎那样维护"当前全局标签"上下文把 `.x` 补成 `global.x`；或在卡/文档里明确"给可达性工具看的工程，局部标签一律写全限定式"。

---

## 附：一次读全 `register_statement` 的锚点导航

真身别名 `exports/__init__.py:250-252` → 机制与签名 `statements.py:37` → block 校验 `statements.py:282` → parse_user_statement 全流程 `statements.py:286` → 运行期回调 `ast.py:2180`（UserStatement）/`2455`（PostUserStatement）→ 参数模型 `parameter.py:30/122/471` → 词法 `parser.py:337/456` + `lexer.py` → 登记时机
 `parser.py:1087-1106`（EarlyPython）+ `[DOC:cds.html]` → 标签前缀 `lexer.py:1191-1233` → 版本兼容 `object.py:33` + `00compat.rpy:366`。
