# Ren'Py 扩展层：改哪类名字会打断哪类既有数据

> **触发条件**：改名对象是 Ren'Py 工程的 label／image 引用名／screen／style／Character 变量／persistent 键／`tl` 译文块，或涉及 `.rpyc`、存档、译文对齐时，动手前必读。
> **适用范围**：Ren'Py 8.x，锚定本机 SDK 8.5.3（`<RenPySDK>\renpy`，实测 `version 8.5.3.26051504`）；下述每条都有源码位置，非道听途说。**行号仅对本版本有效**，换版本请按函数名定位（`get_translatable_strings`／`create_translate`／`add_from`／`clean_script_files` 这些名字比行号稳）。
> **失效条件**：翻译块 id 机制、`add_from` 命名规则或 `old-game` 约定任一变更即失效｜**复核到期**：绑 SDK 大版本，升级 Ren'Py 时复测。

## 一、四类名字的四类代价

| 改什么 | 打断什么 | 源码依据 |
|---|---|---|
| `label` 名 | 该 label 下 `tl` 译文块失配（**例外**：块里写了显式 `id` 子句的，id 不受 label 名影响，`translation/__init__.py:360-372`）；旧存档的返回点按名查找失败 | `translation/__init__.py:317-321`（id＝label 名＋digest）、`:181/:215`（查表只用 id＋语言）；`execution.py:156-161/784-818` |
| say 的说话人显示名／台词文本／`with`／属性 | 进 digest 的是这些**字面**（`ast.py:913-947`；Character 走 `__str__` 出的显示名，`character.py:1391`）⇒ digest 变即失配。**例外**：写了显式 `id` 子句的块（`translation/__init__.py:360-372`）；只改 Python 变量名而显示名不变，不破对齐 |
| `.rpy` 文件名或所在目录 | 译文**不**失配（匹配不看路径）；但未命名语句的**合成节点名含文件名**，`merge_names` 只从**同名** `.rpyc` 继承 ⇒ 存档位置全量重算、旧档悬空，`old-game/` 查找同时失效 | `translation/__init__.py:181/:215`；`script.py:536-554`（`version=int(time.time()*100)`）、`:556-572`、`:842-852` |
| `image` 引用名 | 不进译文 digest；但**旧存档里存的图名读不出**，且 `has_image()` 判定会跟着变（见下） | `display/image.py:277-289`；`lint.py:338-355` |
| `persistent.<键>` | 键名就是旧档字段名 ⇒ 老玩家状态直接丢 | 引擎按属性名序列化（本项目实证：`persistent.intro_seen` 沿用不改名） |

## 二、三条容易搞错的引擎行为

1. **`_call_xxx` 不随行号漂移**。`add_from.py:48-69` 生成的是 `_call_{被调 label 名}`（点换下划线，冲突才加 `_1`），不含随机数、不随编译或行号变化——"中间插一行会让全体 `_call_` 改名"是**误传**。要说清前提：这个确定性只在**同一 label 集与同一加载顺序**下成立，被调 label 改名或被删会让 `_1` 后缀在其它 call 上重排（`add_from.py:63`）。但存档确实按名字保存返回点，所以**改了被调 label 名**才会让旧档找不到返回标签（`execution.py:784-818`：找不到时按 `config.developer` 与 `config.return_not_found_label` 决定是抛 `Could not find return label` 还是丢栈帧，`execution.py:804-813`、`config.py:1063`）。
2. **`has_image()` 会把"图没入库"判成"图在"**。`display/image.py:277-289`：按**空白**拆名＋逐级前缀回退（`("bg","s16")` 退到 `("bg",)` 也算命中），而且它只看 `images` 注册表、不验磁盘上有没有这个文件（名字是 `renpy.register_image` 在声明时注册进去的，`display/image.py:251-257`）⇒ 声明写好了但 jpg 缺失，`has_image` 仍返回 True。缺文件要另看 lint 的 `uses file '%s', which is not loadable`（`lint.py:338-355`）。这就是"类型＋空格＋编号"双段引用名的真实风险，也是把它归一化成单段下划线名的理由。
3. **孤儿 `.rpyc` 平时不会被清**。`script.py:342-359` 只在 `command == "compile"` 且未带 `--keep-orphan-rpyc` 时把孤儿改名为 `.bak`（`:173`）；普通 `run` 会把孤儿一起加载，重名 label 在生产模式**静默后加载者胜**（`:731`、`:1269-1271` 的 `report_duplicate_labels` 在非开发模式直接 return）。源码注释原话就点名"usually happens on script rename"。

## 三、另两条相关机制

- **存档名首字符**。`Continue()` 默认 `regexp=r"[^_]"`（`common/00action_menu.rpy:162`），配合 `re.match` 只锚开头（`loadsave.py:533`）⇒ 只有**首字符**是 `_` 的档不被认作可继续档，中间含下划线不受影响。
- **文件名字符序影响加载优先级**。`script.py:424-427` 是 `priority *= 2` / `if fn >= "A": priority += 1`，`fn` 为去扩展名的相对路径 ⇒ 数字开头（字符码小于 `A`）的文件落在更低档＝更早加载。**不是**"跳过整目录"（该说法已证伪：`script.py:367-387` 那段跳过逻辑只管 `defer_tl_scripts` 下按 `tl/<语言>` 目录跳过，不作用于 game 脚本）。改名的首字符会连带改变 init 顺序与"重名 label 谁胜"。顺带证伪本项目一条笔记：`agents/teams/S/notes/S2-chapters.md:462` 说"下划线开头会被提前"——`_`（0x5F）大于 `A`，实际落在**更晚**档。
- **`tl/` 下一级目录名会被当成语言**。`translation/__init__.py:107-111` 只看 `parts[0]=="tl"` 与深度 ≥3，不看扩展名 ⇒ `tl/renpy-translation/glossary.md` 会注册出一门假"语言"，消费方包括语言按钮可点性与自动选语言（`common/00action_other.rpy:431`、`common/00defaults.rpy:151-159`）。

## 四、施工纪律（本项目多会话协作口径，别处可类比）

1. **红线先判**：`AGENTS.md` §4.3"引用名一旦进过脚本就不许改"。改名要用户**当轮明示**，并交代代价＝改名前存的档读不出对应资源；开发期档可弃是前提，发布前走 `old-game/` 机制。
2. **顺序钉死**：先改名（动内容）、后挪目录（动路径）。映射表按现路径核对，挪完整表作废要重发；两批不许合进同一次引擎校验，否则出问题无法归因。
3. **只碰 token**：等号右边的路径字符串、原稿 `【…】` 标记里的字，一个字符都不许动；用逐行不变量自证（本项目红线实例：含「【切换场景」的行改前改后都必须是 32）。
4. **不代跑引擎级校验**：lint／编译／起游戏／`gui_images` 会删全部 `.rpyc` 与 `game/cache`，是项目级互斥动作，须持令牌；施工方只跑自己的静态对账，并把"需要跑什么、判据是什么"写进交回件。改名后 `.rpyc` 变陈旧是**预期状态**，不是缺陷。
5. **登记别搞错方向**：声明了但零引用 ⇒ `ok（闲置）`／`ok（预留）`；引用了但文件不在磁盘 ⇒ 才是 `MISSING`。
6. **新名形态**：一律单段下划线、语义英文、非 ASCII 禁止；新名按"将来要放的那张图／那个东西"命名，不按当前顶替物命名，否则换图即违约。
