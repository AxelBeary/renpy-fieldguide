# techniques/ — 技巧卡

一文件一条可复用知识点。这里是**技能的原料**：攒够一批同主题、有内在流程关系的技巧卡，就该合并成技能。

完整规范见 [../docs/CONVENTIONS.md](../docs/CONVENTIONS.md) 第一、二节。

## 什么该进这里，什么不该

| 该进 | 不该进 |
|---|---|
| 单条可复用知识点 | 需要多步流程与判断的 → 升级成技能 |
| 带出处的引擎行为（"scene 会清空 master 层"） | 无出处的经验之谈 |
| 踩过的坑 + 修法 | 一次性的施工记录，不进本库 |
| 某条 API 的隐藏约束 | 完整的操作手册 → 进 `docs/WORKFLOWS.md` |

**空壳判据同样适用于技巧卡**：如果一条"技巧"只是复述官方文档的一句话、没有任何实测或坑，它没有沉淀价值——官方文档已经在 `docs/official-extracts/` 里了。

## 文件名

`<主题>--<一句话结论>.md`，用 `--` 分隔便于 glob。

**施工期队前缀已于 2026-09-14「techniques 整理批」清零**：`a--` / `b--` / `c--` / `d--` 四种前缀全部去掉，长期资产里不留派工脚手架标记。

**后续派工如需再带前缀，主代理收口清单里必须显式列「去前缀」一步**——2026-09-09 建库批的三次收口（`4be91bd` / `42b6ff8` / `779d216`）都漏了这步，导致 18 张卡的临时标记在长期资产里存了五天。

旧名 → 新名的逐条对照与引用改写清单不在本库发布范围内。

主题词表（可扩展，但先复用已有的）：

| 主题 | 覆盖 |
|---|---|
| `engine` | 引擎行为、CLI、编译、lint |
| `staging` | 演出：show / scene / ATL / 转场 / 图层 |
| `gui` | screen / style / gui 变量 / variant |
| `minigame` | 小游戏三路径、回滚税、续帧 |
| `save` | 存档语义、回滚、版本迁移 |
| `i18n` | 翻译、tl、字符串、RTL、字体覆盖 |
| `audio` | 通道、自动配音、音频格式、官方音频接口的能力边界 |
| `asset` | 命名规则、自动定义、契约表 |
| `perf` | 预测加载、缓存、内存 |
| `qa` | lint 盲区、可达性、测试、门禁 |
| `workflow` | 派工、收口、多会话、台账 |
| `tooling` | 工具链、取证方法、外部资料核对 |

## 格式（六段，一段都不能少）

```markdown
# <一句话结论，就是文件名后半段>

## 适用场景
什么情况下会用到这条。写清边界，不写"通用"。

## 做法
具体怎么做。能给命令给命令，能给代码给代码。

## 出处
`[DOC:页名]` / `[SDK:路径:行号]` / `[WEB:url]` / `[COMMUNITY]` / 本项目某次施工的实测记录。

## 验证状态
✅一手实测 / ⚠️存疑 / ❓未证实。附实测条件（引擎版本、平台、日期）。

## 反例
什么情况下**不**适用，或者照做会翻车的情形。没有反例就说明还没真正理解这条。

## 升级条件
满足什么条件时，这条应该被合并进某个技能、或与其他技巧卡合并成技能。
```

**为什么"反例"不能省**：只写正面做法的技巧卡，读者会在不适用场景里硬套。反例是理解的证明。

**为什么"验证状态"不能省**：本仓的红线是「未跑通实测的结论一律标 ❓，不得写成结论」。技巧卡是别人会直接照做的东西，标错可信度比不写更糟。

## 当前卡片

**2026-11-06 B站教程蒸馏批新增 12 张**（3D Stage/camera、气泡对话框、多人同时对话、对话历史、语音标签、Replay、Gallery、鼠标光标、tooltip/NearRect/dismiss、`renpy.input` 参数面、`config.periodic_callbacks`、`renpy.vibrate` 平台边界），全库盘点到 **145 张**。这 12 张的验证状态统一是「文档一手＋源码一手＋静态 lint 通过，未实机」，落卡前须补沙盒实测；下方长表是 2026-09-28 的历史快照，未逐行补入这 12 张，新增清单如下：

| 文件 | 主题 |
|---|---|
| `staging--3d-stage的camera语句不是show-layer的别名-不被scene清除且透视与深度排序要成对开.md` | staging |
| `gui--气泡对话框是官方kind-bubble且shift-b编辑器把网格区域写进bubble-json.md` | gui |
| `staging--多人同时对话用multiple-n本质是say屏被显示n次不是一张新屏.md` | staging |
| `gui--对话历史默认不记录-history-length必须设值且_history_list才是数据源.md` | gui |
| `audio--voice-tag给角色级静音与音量-voice-sustain让语音跨交互续播.md` | audio |
| `staging--回想用replay-endreplay把label当回放-结束后回到调用点不是新存档.md` | staging |
| `gui--gallery的unlock条件底层就是seen-image-要按进度解锁用condition不是unlock.md` | gui |
| `gui--config-mouse有十个状态键与pressed回退链-mousedisplayable才画得动atl光标.md` | gui |
| `gui--tooltip属性加gettooltip与nearrect是官方弹提示三件套-dismiss管点框外关闭.md` | gui |
| `gui--密码锁与名字输入只需renpy-input的mask-allow-exclude-length四参数.md` | gui |
| `engine--config-periodic-callbacks是约20hz钩子但不会自动重绘-实时玩法仍要renpy-redraw.md` | engine |
| `engine--renpy-vibrate只支持android-手柄震动不是内置能力且桌面调用静默无效.md` | engine |

**2026-09-25 时为 66 张**（2026-09-14 整理批从 9 张补到全量；2026-09-16 补 S 路 rpytest 实测 2 张；2026-09-22 补视觉巡检批 4 张，并补齐上轮漏索引的 4 张（asset×2 / qa×1 / tooling×1）——索引表曾声称 32 张而实物 36 张，本批修正；验证状态逐张从卡内 `## 验证状态` 节实抄，非凭猜）。**2026-09-23 收口**：lemmasoft/itch 蒸馏批开出 31 张、又因**出处被子代理编造**撤下 3 张（隔离在仓库外工作区、未删，故不占入库数），已入库卡数从 32 张升到 63 张。逐张裁决与补取记录见 `（未公开的内部台账）` §十四 与 `（内部取证记录，未随库公开）`。**2026-09-25 收口**：`engine--视觉巡检…`、`engine--renpy-screenshot…`、`qa--8.5内置screenshot…` 三张（2026-09-22 视觉巡检批遗留未入库项）经主代理逐锚复验后入库，全仓 **66 张全部入库**，与上表 66 行一一对齐；同批 `skills/renpy-visual-scan/` 镜像与 `AGENTS.md` 分域选引擎口径一并入库。三张卡里带 `[SDK:路径:行号]` 锚点的共 9 处（`engine--renpy-screenshot…` 5 处、`qa--8.5内置screenshot…` 4 处），已在 8.5.3 源码逐个复算命中（截图三层调用链、`--savedir` 覆盖通路、testcase `screenshot` 语句的路径拼接与参考图三分支）；`engine--视觉巡检…` 0 个源码锚，它走的是实机单实证。**2026-09-27 新增 1 张 workflow 卡**（运行时技能目录残留三类分诊与回收，一手实产于当日镜像对账批），总数 66→67。**2026-09-28 renpy.cn 掘金批收口新增 10 张**（engine 2 / audio 1 / asset 2 / gui 2 / staging 1 / i18n 1 / save 1），总数 67→77。该批从 1665 条登记项与 46 个候选卡位收敛到 15 条真金，**其中 20+ 候选因过时、重复或接口名不存在被判不入库**。本批推翻了若干既有认知，**列入长期资产的四条硬纠正**（不得按旧写法施工）：① `config.context_menu` 在 8.5.3 已不存在（禁交互配方需改走 `config.game_menu_action` + `_game_menu_screen`）；② Live2D 旧帖称「只支持 4.2 以下」方向已反，本机源码要求 Cubism 5.3+；③ `SpriteManager` 无 `add()` 也无 `update()` 方法，建子件是 `create()`；④ 按钮样式族确无 `pressed` 态，**而 `activate_` 也不是答案**——它全引擎仅在 `slparser.py` 的合法前缀清单里出现一次，**运行时无任何设置点**，属"名字合法、永不生效"的死前缀（本条曾于 2026-09-28 上午被误写成"官方对应能力是 activate 态"，当日经全引擎字面量普查后自纠）。另：本批发现 `docs/official-extracts/` **缺 displayables 与 audio 两页**，已有两条判断因此误判；**该两页已于同日补抽入库**（displayables 610 行 / audio 625 行，页头三行与既有摘录逐字同构，回读行数已自证）。按主题分组：

| 文件 | 主题 | 验证状态 |
|---|---|---|
| `engine--renpy-exe-不吃-lint-参数必须用内置-python-跑-renpy-py.md` | engine | ✅ 一手实测（现象：捕获不到输出且会启动游戏）；⚠️ 「GUI 子系统」根因为推断 |
| `engine--lint-跑前必须清缓存且空输出不等于通过.md` | engine | ✅ 一手实测 + 既有踩坑双重印证（8.5.3.26051504 / Windows） |
| `engine--lint只查语句级音频-函数级与动态拼接名不查.md` | engine | ✅ 一手实测（2026-09-10，三档写法同文件一次 lint 只报两条） |
| `engine--renpy-SpriteManager不在renpy命名空间用真身全路径或store裸名.md` | engine | ✅ 一手实测（沙盒第一版写错即炸、改全路径后 lint 零错零告） |
| `engine--右键进游戏菜单只有_game_menu_screen与config_game_menu_action两个旋钮-旧context_menu已不存在.md` | engine | ✅ 一手（源码级：两旋钮默认值与语义、`_invoke_game_menu` 分叉、`_game_menu` 首行闸门、`layout.defaults()` 回填条件、splashscreen 存-还原、`replay_scope`；`config.context_menu` 不存在为三通道查证）；❓ 未实机验证；⚠️ 本卡**刻意不含**"彻底禁交互"全配方 |
| `engine--SpriteManager进screen会被复制丢children-置_duplicatable-False才保得住粒子.md` | engine | ⚠️ 混合：机制与 API 面 ✅ 一手（源码级 + 实例内省，8.5.3）；❓「进 screen 不显示」现象本身**未实机复现**（探针因测试模式取旧帧而失败）；❓ 官方 #6767 是否已修未验 |
| `engine--renpy-screenshot相对路径落进程工作目录必须给绝对路径.md` | engine | ✅ 一手（源码级，8.5.3 三层调用链逐行亲读）＋🔁 双实证（两项目各自撞到）；⚠️ pygame 对相对路径的解析基准未单独探针 |
| `engine--视觉巡检必须用项目配套引擎新sdk跑老游戏会layout冲突挂死.md` | engine | 📋 单实证（8.4.1 游戏 vs 8.5.3 SDK，三症状实机复现，换引擎后九语 135 张跑通）；⚠️ `_layout` 冲突属症状级归因，未逐行坐实 |
| `engine--init-offset-与四类语句的默认-init-优先级-常量表要压到负优先级才能跨文件引用.md` | engine | init offset 与四类语句的默认 init 优先级：常量表要压到负优先级才能跨文件引用 |
| `engine--Py2老语法在8.x由编译期回退自动改写-排除老件要看语义病不是语法.md` | engine | Py2 老语法在 8.x 由编译期回退自动改写，排除老附件要看语义病不是语法 ｜ ✅ 一手（源码级，三条锚全部复现）。 |
| `engine--rpy顶层不是python-三引号块注释不可用-play的文件名是被eval的表达式-报错形态会误导.md` | engine | rpy 顶层不是 Python：三引号块注释不可用；play 的文件名是被求值的表达式——两枚报错形态都会把人引向错方向 ｜ - ✅ 一手（本机 8.5.3 源码级）：音频语句文件槽位在解析期按单一表达式取、运行期在  |
| `engine--成就走官方achievement接口-自建层只补顺序与元数据与浏览屏.md` | engine | 成就走官方 achievement 接口：引擎只管"有没有解锁"与两处持久集合，顺序-元数据-浏览屏-解锁通知四件必须自建 ｜ - ✅ 一手（本机 8.5.3 源码级）：上述"五件事"与"五条边界"全部逐条读到实现（持久 |
| `engine--运行期可写目录只有存档目录那一族-引擎自己用写读删三步探可写性-写工程目录在打包与移动平台没有保证.md` | engine | 运行期可写目录只有存档目录那一族：引擎自己用"写-读-删"三步探可写性，写工程目录在打包与移动平台没有保证 ｜ - ✅ 一手（本机 8.5.3 源码级）：存档目录的四平台求解与候选顺序；引擎自带的"写-读 |
| `staging--统一转场配方-全部跳变点钉同一dissolve.md` | staging | ✅ 沙盒实测（16 个配置点快照全 Partial，用例 c2 PASS） |
| `staging--运行时add_layer是重启炸弹-层增删必须init期.md` | staging | ✅ 两段均沙盒实测（init 安全 / 运行时两形态均炸）；⚠️ 底层同步时机未逐行核实 |
| `staging--ATL零时长repeat触发内建防护-有时长repeat安全.md` | staging | ✅ 沙盒实测阴阳性两轮（阳性如期触发 `atl.py:993` 异常） |
| `staging--shader三问与混合模式类型铁律.md` | staging | ✅ 官方文档 + 实测双证；⚠️ `private_uniforms` 插值代价为文档口径未逐项实测 |
| `staging--整层后处理靠detached_layers加Layer件-采样必须用v_tex_coord.md` | staging | ✅ 一手（文档 + 源码：`Layer()` 签名与三条边界、`detached_layers` 不被 scene 清且恒 sticky、预置 varying 名、内置 `live2d.flip_texture` 内容）；⚠️ 颠倒与四通道两坑属社区实测+源码口径一致，未独立复现；❓ 未实机搭出整层后处理 |
| `staging--say的角色位接受任意可调用对象-能整行吞台词但被吞的行照进翻译模板.md` | staging | say 的角色位接受任意可调用对象：能整行吞台词，代价是被吞的行照进翻译模板 |
| `staging--条件切图的三条静默坑-顺序即优先级-默认不预取-全不中只在开发模式报错.md` | staging | 条件切图的三条静默坑：顺序即优先级、默认不预取、全不中只在开发模式报错 |
| `staging--美术随状态字典自动换皮-把ConditionSwitch注册成image且必留恒真兜底.md` | staging | 美术随状态字典自动换皮：把 ConditionSwitch 注册成 image，且必须留一条恒真兜底 |
| `staging--Movie的分段靠文件名from指示符-帧由音频通道供给-通道名由Movie自注册.md` | staging | Movie 的分段靠文件名里的 from 指示符：画面帧由音频通道供给，所以换段就是换起点；通道名由 Movie 自注册、拼错不报错 ｜ - ✅ 一手（本机 8.5.3 源码级）：指示符分发六个关键字及其行为；非尖括号串早退；取纹 |
| `gui--drag语句不认xy简写必须xposypos.md` | gui | ✅ 一手实测（改简写→全名后 lint 零错零告，拖放演示可跑完） |
| `gui--register_sl_statement的执行体是同名screen语法糖.md` | gui | ✅ 一手（init 断言 + lint 解析零报错 + 源码行号亲验），正反两面有据 |
| `gui--动画开关三件套-一个persistent开关全局关停动效.md` | gui | ✅ 8.5.3 沙盒实测（lint exit=0、testcase 全绿、关/开两态各跑） |
| `gui--两级指令菜单把条目做成数据-三态进度用-config-文本片段模板驱动.md` | gui | 两级指令菜单：条目做成数据、三态进度用「模块配置文件的成对文本片段」模板驱动（标题里的 config ≠ `renpy.config`） |
| `gui--内置choice屏是菜单外观与行为的唯一挂载点-换皮与灰显锁定与动态条数都在这一处做.md` | gui | choice 屏是菜单外观与行为的默认挂载点：换皮、灰显锁定、动态条数都在这一处做（文件名沿用旧名，"唯一"已在正文更正为"工程模板屏 + 默认挂载点"） |
| `gui--可堆叠背包与商店把玩法编成-item-的-act-字段.md` | gui | 可堆叠背包与商店：把玩法编成物品对象的 act 字段 |
| `gui--打字即过滤搜索-继承InputValue钩set_text做每键重算-匹配前过translate_string让搜索认译名.md` | gui | ⚠️ 存疑（未跑引擎）；引擎侧三条锚一手（`InputValue` 基类与 `set_text` 的"未实现"契约、三个官方子类的覆写与末尾重启交互、成员使能/失能动作、`translate_string`），写法侧一手（tid 67992 附件正文 214 行逐行读，行号可回读）；**零拖放**——本卡不含拖放通路 |
| `gui--按variant空覆盖官方特殊屏-一份工程同时出手机与桌面界面.md` | gui | 按 variant 空覆盖官方特殊屏：一份工程同时出手机与桌面界面 |
| `gui--nvl屏存在即接管对话渲染-what_id透传与d-current门控.md` | gui | nvl 屏存在即接管对话渲染：what_id 透传与 d.current 门控 ｜ - ✅ 一手（本机 8.5.3 源码）：接管判据是"有没有名为 `nvl` 的屏"；菜单侧先 |
| `gui--覆盖官方input屏必须留-id-input-否则length与default静默失效-常驻输入框接管焦点靠button参数只在悬停期生效.md` | gui | 覆盖官方 input 屏必须留 id "input"：否则 length 与 default 静默失效；常驻输入框的焦点接管靠 button 参数、只在悬停期生效 ｜ - ✅ 一手（本机 8.5.3 源码）：默认屏名是 `input`； |
| `gui--让画面描述对明眼玩家也可见-官方alt短路在函数体内故须自建condition-Character.md` | gui | 让画面描述对明眼玩家也可见：官方通路的短路判据在函数体内，换"说话人钩子"救不了——四条通路的分工 ｜ - ✅ 一手（本机 8.5.3 源码级）：短路判据位于函数体内；描述文字角色钩子默认为空、为 |
| `gui--按钮没有按下态而activate_前缀是死的-按下反馈只有音效有官方挂载点.md` | gui | ✅ 一手（源码级六条：`activate_` 全引擎仅出现在合法前缀清单、无运行时设置点；`pressed_` 只用于鼠标指针；`activate_sound` 四处真被播；`Bar` 激活走 `hover_`；`Button` 无 `pressed` 参数；长按走 `alternate` + `config.longpress_*`）；❓ 未实机跑行为；📌 含对本仓一处错判的自纠 |
| `gui--样式在init期求值一次改变量不生效-正解是gui.variant加rebuild或preference.md` | gui | ✅ 一手（源码级：`gui.variant` 装饰器、`_apply_rebuild` 含 `redefine(["store.gui"])`、`gui.rebuild()` 及其 "very slow" 警告、`gui.preference` 的 persistent 后端）；❌ 双通道证伪 `SetStyleProperty`/`SetStyleKey` 不存在（阳性对照 `SetScreenVariable` 命中 24 处）；❓ 三条通路均未实机验证 |
| `minigame--实时玩法必须主动续帧-renpy-默认有变化才重绘.md` | minigame | ✅ 官方文档原文核实；⚠️ 本仓未实测帧率数字，60fps 那条仅 `[COMMUNITY]` |
| `minigame--CDM的self上存Render会在存档与回滚序列化时必炸.md` | minigame | ✅ init 级 pickle 一手实测；⚠️ 交互内 `renpy.save` 全链路 traceback 待人工跑 |
| `minigame--二次进入小游戏必须显式复位-default只在新游戏开局生效一次.md` | minigame | 二次进入小游戏必须显式复位：default 只在新游戏开局生效一次 |
| `minigame--任务系统三层对象-目标计数加阶段链加改写分支指针-别把flag散进剧本.md` | minigame | 任务系统三层对象：目标计数 + 阶段链 + 改写分支指针，别把 flag 散进剧本 |
| `minigame--点击式导航把房间图写成数据表-懒登记加屏当视图-门控进表不进代码.md` | minigame | 点击式导航把房间图写成数据表：懒登记 + 屏当视图，门控条件进表不进代码 |
| `minigame--网格战术玩法的几何与算法层-一次仿射投影加一张邻接图跑三种查询.md` | minigame | 网格战术玩法的几何与算法层：一次仿射投影 + 一张邻接图跑三种查询 |
| `minigame--拖放玩法收口三件套-dragged返回非None才结束交互-snap给回弹终点-落位后draggable-False钉死.md` | minigame | 拖放玩法的收口三件套：回调返回非空才结束交互并回传值，snap 只给视觉终点，落位后用"不可再拖"钉死 ｜ - ✅ 一手（本机 8.5.3 源码级）：做法第 1、2、3、4、7、8、9 条全部读自官方 |
| `minigame--连续控制型CDM玩法四条硬约束-鼠标像素即输入轴要写死设计分辨率-render内禁阻塞与传送光标.md` | minigame | 连续控制型 CDM 玩法四条硬约束：鼠标像素就是输入轴（换算含设计分辨率魔数）、render 内禁阻塞与传送光标、推进与判定只能写在 render 里 ｜ - ✅ 一手（附件行级）：四条硬约束各自的现场（除以写死小数并夹到量程、每帧函数 |
| `save--define-与对象字段修改都不进存档只有-default-与顶层赋值进.md` | save | ✅ 官方文档原文示例 + C5 争议源码级定案（五处 SDK 亲读 + 两象限实测） |
| `save--内容补丁装没装用文件是否参与编译表达-init三档建位覆盖对账-build-archive-classify出独立封包.md` | save | 内容补丁装没装，用"文件是否参与编译"来表达：init 三档建位-覆盖-对账 + build.archive/classify 出独立封包 ｜ - ✅ 一手（附件写法级）：三档位（建位 / 覆盖 / 对账）、首次遇到标记、同名图像按启用 |
| `save--list_saved_games无expired参数返回元组且把引擎内部档一起列出来.md` | save | ✅ 一手（源码签名 + 实例实测四条：无 `expired` 参数、返回元组需取 `s[0]`、`_tracesave-*` 与 `_reload*` 会一并被列出、`newest_slot` 不回避 `_reload` 前缀）；⚠️ 内部档条数与触发条件未追；❓ `_reload` 档能否 `load` 未测 |
| `i18n--可翻译字符串必须用-_-包裹漏包角色名会整语缺失.md` | i18n | ✅ 两层机制 SDK 源码级坐实（2026-09-11 精化）+ 两项目实战印证 |
| `i18n--翻译ID撞车后缀_N按base独立计数而非按label.md` | i18n | ✅ 源码级逐行核对 + 沙盒实测 + 实战样本 10+ 处 |
| `i18n--空译文生效不回退源文排台词消失先查tl空串.md` | i18n | ✅ 一手实测（8.5.3）；❓ 跨版本一致性未测，旧引擎套用前须复测 |
| `i18n--切语言后配音标识符tlid不变一份音频可跨语言复用.md` | i18n | ✅ 一手实测（8.5.3，auto_voice callable 探针两语言对比） |
| `i18n--生成期扫描只认字面量包裹变量拼接fstring一律白包.md` | i18n | ✅ 源码级逐行核对；本条「白包即词条缺失」未单独探针，实战碎片佐证机制 |
| `i18n--字体覆盖必须用translate-style块gui变量法在8.5.3实测不生效.md` | i18n | ✅ 一手实测（8.5.3，styleA 仍 Sans / styleB 变 Bold）；实战项目写法未实机跑过 |
| `i18n--renpy_language环境变量是原生语言注入通路优先级高于config与偏好.md` | i18n | ✅ 一手（源码级，8.5.3 优先级链与四处调用点亲读）；⚠️ 实机切语本机未跑通（沙箱拦 GUI 进程），落地须回读截图自证 |
| `i18n--say_menu_text_filter永远跑在翻译之前且在每个选项上各跑一次.md` | i18n | ✅ 一手（四处调用点源码 + 探针日志实采：在翻译前、单复数并存串联、旁白→提示→每选项各一次）；❓ 旧版（8.3.7/7.5.0）行为未证实——社区帖相反说法就来自旧版 |
| `asset--音频自动定义只有六格式-m4a-与-aac-不在其中.md` | asset | ✅ 源码级一手（8.5.3 初核 `00audio.rpy:41`；8.6.2 复核 `00audio.rpy:47`）；⚠️ 本仓建库时未再次独立开该文件核行 |
| `asset--动图GIF官方只承诺静图支持-动效要走ATL序列帧或movie-sprite.md` | asset | ⚠️ 文档一手（逐字读自本机 8.5.3 副本）+ 源码旁证；❓ 未实机加载多帧 GIF 复现；**不可证否**「引擎完全没有动图能力」 |
| `asset--目录级过采样是8.3.0引入而按缩放自动挑档是8.4.0才加的.md` | asset | ✅ 一手（文档级：两种写法、过采样语义、按倍率选档、**两条能力各自的引入版本 8.3.0 与 8.4.0 分属两个 changelog 段**）；❓ 未实机建 `@2` 目录验证（沙盒禁外部图像素材）；📌 含一条搜法教训：HTML 里 `@` 转义为 `&#64;`，直接搜 `@2` 会假阴性 |
| `audio--MusicRoom没有unlock判据是整机听过-提前解锁只能在add期钉死.md` | audio | ✅ 一手（源码级，8.5.3：无 unlock / 两条判据 / persistent 语义 / 剥 `<...>` 标记均逐行读到，并与 Gallery 直接对比）；❓ 未实机跑「播一次即出现在列表」 |
| `asset--传染性开源许可证只读思路须自写-逐行对照改名不算重写.md` | asset | ✅ 判据已脚本化并跑过两个数据集（443 / 518 条，改判前后读数可对账）；🔧 卡内「重写」的操作性定义属作者建议，无沙盒级验证配方 |
| `asset--itch的License字段分列代码与素材且素材缺省即版权保留.md` | asset | ✅ 一手核实（2026-09-21，两批独立取证相隔 11 天、结论方向一致） |
| `perf--帧率价目表-贵的是每帧重算不是效果本身.md` | perf | ✅ 8.5.3 沙盒实测（gl2、桌面端）；⚠️ 绝对数值不可横向引用，Web/移动端未测 |
| `qa--官方-lint-不查-label-可达性必须自建调用图或-testcase-全跑.md` | qa | ✅ 一手核实（113 页文档全库 grep）；⚠️ 边界是 8.5.3 文档集 |
| `qa--label_callbacks做运行时分支埋点-abnormal区分落穿与跳入.md` | qa | ✅ 沙盒实测（8.5.3，jump/call 为 True、顺序落穿为 False，用例全 PASS） |
| `qa--臆造API名黑名单-写config或renpy前先在SDK-grep.md` | qa | ✅ 逐个 8.5.3 SDK grep 核实（含反证）+ B4 并入 4 名经四通道复核；❓「某名字从未存在」不可证 |
| `qa--rpytest时序三坑-testcase级pause才真等advance-until命中后其后语句不执行.md` | qa | ✅ 一手实测（8.5.3.26051504 / Windows / 2026-09-15，三条时序行为均实跑复现） |
| `qa--rpytest挤不走已可编辑input焦点-多框界面只能测自动聚焦的第一个.md` | qa | ✅ 一手实测（8.5.3.26051504 / Windows / 2026-09-15，多框挤不走焦点反复复现） |
| `qa--单趟外部抓取的字段缺失否定读数不能当证据.md` | qa | ✅ 一手实测（2026-09-21 itch 商品页 + WebFetch，429/403 与相反读数可重现；2026-09-22 lemmasoft 655 帖逐帖复核出约半数子串假阳性） |
| `qa--8.5内置screenshot测试语句自带基线回归但参考图缺失即静默通过.md` | qa | ✅ 一手（源码级，8.5.3 路径拼接/三分支查找/阈值换算逐行亲读）；❓ 未实机跑通 testcase 截图与 diff，落地须先做阳性自证 |
| `qa--游戏内嵌开发期面板三件事-收台词级反馈-置调试开关-拖参数看中间值.md` | qa | 游戏内嵌开发期面板三件事：收台词级反馈、置调试开关、拖参数看中间值 |
| `tooling--无头edge与cdp长驻实例绕过cloudflare取料.md` | tooling | ✅ 一手实测（2026-09-10，Edge 152，同 URL 三通道对照可重现） |
| `tooling--powershell变量名大小写不敏感-循环变量会静默覆盖同名根路径变量.md` | tooling | ✅ 一手实测（踩坑式，2026-09-10，15 个包被搬进字面量目录） |
| `tooling--离线取帧法render_to_file做演出验收.md` | tooling | ✅ 8.5.3 沙盒实测跑通（离线取帧 + 逐像素断言） |
| `tooling--itch商品页只能同源批量取料且列表页并发过4就429.md` | tooling | ✅ 一手实测（2026-09-21 / Windows / 浏览器连接器 + 页内 fetch，429 与 403 均可重现） |
| `tooling--匿名论坛附件靠config-save-directory的unix时间戳定年-辅判据排除假通道.md` | tooling | 匿名论坛附件靠存档目录名尾部那串 Unix 秒定年：一条主通道两条副通道，外加一份"不许当判据"的假通道清单 ｜ - ✅ 一手（源码级）：主通道机制全链（白名单过滤 → 简名与 Unix 秒拼接 → 作为字 |
| `workflow--迁移类操作必须三段式禁止一条命令连做复制和删除.md` | workflow | ✅ 一手实证（246 条目零失败）+ 既有事故记录 |
| `workflow--运行时技能目录残留三类分诊再回收-bak快照须先整包存证哈希核验后才删.md` | workflow | ✅ 一手（2026-09-27，差分→分诊→存证→哈希核验→删除→复核全链走通）；🔧 「预防」条属作者建议 |
| `asset--序列帧切格拼Animation帧表-官方无im.ImageGrid本机四通道查无且须等大等停顿.md` | asset | 序列帧：spritesheet 靠"均匀切格拼成 Animation 帧表"，官方并无 `im.ImageGrid` ｜ ⚠️ **未实机跑**：调用面/参数/内部拼 `Animation(crop)` 帧表/8.3+/等尺寸/等停顿 ＝ ✅ 一手读上游源码与 README。`im.ImageGrid`/`im.SpriteSheet` 本机四通道零命中 ＝ ✅ 读数属实；8.6.2 官方 SDK/117 页文档四通道 0 + 阳性对照；官方 zip im.py 2428 行/1762 非空行核实；据此对 8.6.2 存在性可下结论，历史/在线最新仍限定。帧率代价＝❓ 未实测。 |
| `audio--web音频滤镜走WebAudio图与滤镜源码在位性四通道.md` | audio | web 音频滤镜走 WebAudio 节点图；`renpy.audio.filter` 源码在位性一手定案 = 不在 `.py`、走编译通道，非缺件 ｜  ✅ **一手（源码级）**：四通道定案全套读数、`__init__.py` TYPE_CHECKING 声明、`renpy/__init__.py:551` 无条件启动导入、三处调用点、`webaudio.py` 代理装饰器与滤镜装载/序列化/释放、`_audio_filter.js` 9 个构造器清单、`get_pos` 桌面/web |
| `audio--官方滤镜做不到的边界自定义禁令与播放速率混音治理.md` | audio | 官方音频滤镜的边界：写死"不许自定义滤镜类"、无播放速率/变调/混音总线治理——这三类需求官方 API 结构性做不到，只能走思路侧的预渲染/自研载体 ｜  ✅ **一手（源码/文档级）**： - 自定义禁令原文（文档写死）； - Filter Reuse 状态保持、Silence Padding 自动 2s（文档写死）； - mixer 三级静态相乘、无动态处理面（`audio.py:500` + 两路负扫描 0 命中）； - 16 类里无速率/变调/归一语义（清单否证 + 参数面负扫描） |
| `audio--音量条混音Action族00action_audio与三级音量链机制.md` | audio | 音量条/混音的官方 Action 族在 00action_audio.rpy：SetMixer 落 `_preferences`，音量是三级相乘，dB 换算靠 volume_db_range=40 ｜  ✅ **一手（源码级）**：8 个 Action/函数名与各自落点（`_preferences` vs `renpy.music.*`）、restart_interaction 收尾、Play 的 .1s periodic、三级音量相乘、mute 走 `stop_on_mute`、`volume_db_range=40` 的 dB 线性 |
| `audio--音频滤镜16类与set_audio_filter挂载链换滤交叉淡入语义.md` | audio | 音频滤镜到底 16 类（不是 15）；挂在 renpy.music.set_audio_filter，换滤靠 Crossfade 的 duration 防爆音 ｜  ✅ **一手（源码级）**：16 类计数（rg 定义锚去重）、逐类参数、两层挂载链行号、Crossfade 恒构造与 primary 旗、duration 默认 0.016、after_rollback 抬 replace、sound 无 set_audio_filter、mixer 三级音量——全部在 8.5.3 本地 `<SDK>\ren |
| `engine--register_statement的block六态与登记时机-python-early-跨文件不可自用.md` | engine | engine--register_statement 的 block 七值与登记时机-python-early-跨文件不可自用 ｜ ⚠️ 一手读源码 + 官方文档，✅ 机制核实；✅ **`block` 非法值报形已实机**（2026-10-10 沙盒探针 P1：`Exception: Unknown "block" argument value: block`，发生在 `python early` 注册期）；❓ 仍未实机："跨文件不可自用"的报错形态与 `unknow |
| `engine--局部标签-global-local全限定名与可达性图对相对点号式的盲区.md` | engine | engine--局部标签-global-local全限定名与可达性图对相对点号式的盲区 ｜ ✅ 引擎实现一手读源码；⚠️ 可达性工具盲区是读正则得出，本队**未跑该工具**（`config.cds_label_callbacks` 老工程关旗标同 §版本兼容）。`[DOC:changelog.html]` 命中 8.5.0 已一手核。 |
| `engine--文件访问读侧族list-files枚举穿归档且跳saves-open-file按encoding切文本二进制.md` | engine | 文件访问读侧族：`renpy.list_files` 枚举穿归档且跳过 `saves/`、`open_file` 按 encoding 切文本/二进制、`image_size` 不吃缓存 ｜  - ✅ 一手（源码/文档）：以上四条 API 的签名、返回类型分支、`saves/` 跳过、排序确定性、`image_size` 不走缓存、`notl_file` 未文档——均源码读到。 - ⚠️ 存疑（未实机）：`open_file` 在"归档内大文件 + 指定 encoding"下的实际内存/句柄行为、`loadable(tl=)` |
| `engine--版本迁移不兼容老游戏在新引擎静默改行为靠config-script-version按原版本自动回退.md` | engine | 版本迁移不兼容：老游戏在新引擎的静默行为漂移，靠 `config.script_version` 按原版本自动回退 ｜  - ✅ 一手（源码/文档）：`config.script_version` 默认 `None`、自动读 `script_version.txt` 或反推自带 `renpy/__init__.py` 版本、按阈值成批置 compat define、`script_version` 非空则关 `config.developer`——均在 ` |
| `engine--造语句必撞的命名空间正面规则-python-early与store与init命名空间.md` | engine | engine--造语句必撞的命名空间正面规则-python-early与store与init命名空间 ｜ ✅ 一手读源码 + 官方页；❓ 未实机跑（"init 命名空间开局后改会炸"是文档约定 + SKILL.md 硬约束#3 的同类，未在此复测）。 |
| `gui--use带参数的目标屏会断链看不到外层变量-无参数目标才继承调用方scope.md` | gui | use 带参数的目标屏会断链、看不到外层变量 ｜  - ⚠️ 源码亲读（分支条件与 scope 装配逻辑逐行核对），**并行期未实机跑端到端**；"读不到外层变量时的具体表现（静默取默认值 vs NameError）"待主代理串行验证。 |
| `gui--viewport-滚动裁剪焦点-subsurface-focus-true-长列表滚出可见区即点不到也导航不到.md` | gui | Viewport 滚动裁剪焦点：`subsurface(focus=True)` 让滚出可见区的子件既点不到也导航不到 ｜ - ✅ 一手（本机 8.5 SDK 源码）：`subsurface(..., focus=True)` 调用点在 viewport.py:293 与 viewport.py:730；`focusable = draggable or arrowkeys`；`arrowkeys` 到边界 `return None`；`Render.NO_MOU |
| `gui--描边outline-shader当选中态-整表参数映射uniform同shader补间u_width即呼吸.md` | gui | 描边 shader 当 hover/选中态：整表参数映射 uniform，同 shader 补间 u_width 即"呼吸" ｜ ⚠️ **未实机跑**（并行期禁启引擎）：注册口/保留段/`fragment_functions` 槽＝✅一手读 SDK；`mesh`+`mesh_pad` 组合＝⚠️一手读上游 transform（原仓顶注要求 `config.gl2 = True`）；观感与帧耗＝❓未证实。shader 名正则 `^[\w\.]+$`（非法字符编译期  |
| `gui--改screen变量界面不刷新-set_screen_variable不自动restart_interaction-刷新由新交互驱动.md` | gui | 改 screen 变量界面不刷新——刷新由"新交互"驱动，set_screen_variable 不自动 restart ｜  - ⚠️ 源码亲读（docstring 与调用体逐行核对），**并行期未实机跑端到端**；"set 后不 restart 界面不动 / restart 后翻画面"的实际现象待主代理串行验证。 - ❗ `renpy.sustain` 是臆造名、引擎无此 API（负证据四通道＋阳性对照见 screen-mechanics.md §6）——别 |
| `gui--焦点方向键是几何最近邻不是tab序-tab默认是toggle_skip.md` | gui | 焦点方向键是几何最近邻不是 Tab 序；Tab 默认是 toggle_skip，Web 惯性搬过来必踩 ｜ - ✅ 一手（本机 8.5 SDK 源码）：Tab 默认不在 focus_* 键位中，`toggle_skip = ['K_TAB']`；focus_left/right/up/down 绑方向键与小键盘方向；focus_nearest/focus_ordered/focus_extreme 三函数与 self_voicing 分岔；ke |
| `gui--血条补间animated-value三件套-按变化量算时长加warper查表加到值停表-ExtraAnimatedValue非官方.md` | gui | 血条补间 animated-value 三件套：按变化量算时长 + warper 查表 + 到值停表（`ExtraAnimatedValue` 是第三方件、非官方） ｜ ⚠️ **未实机跑**：`AnimatedValue` 官方存在与签名＝✅一手读 SDK；`ExtraAnimatedValue` 非官方＝✅四通道负证＋阳性对照；`periodic` 返 None 停表 / `adjustment.change`／warper 查表＝✅一手读上游+官方基类。**"实例须建在使用它的 screen 内"＝ |
| `i18n--emoji是唯一自动字形回退用font标签包段会关掉.md` | i18n | emoji 是引擎唯一的自动字形回退，`{font=}` 包段会把它关掉 ｜  - ✅ 静态一手：trie 规模与逐码点等级、阈值算式、短路条件、`default_font` 的两处赋值、emoji 字体路径与许可文本。 - ⚠️ 机制推断：最长贪心无回溯带来的"整串按非 emoji 放过"、段边界导致连字/字距丢失。 - ❓ 未实机：`©®™❤` 在 TwemojiCOLRv0 里到底画成 emoji 还是 `. |
| `i18n--中文禁则默认已生效language只选断点表layout才选挑缝法.md` | i18n | 中文禁则默认已生效：language 只选断点表，layout 才选挑缝法 ｜  - ✅ 静态一手：分发链、四张表长度（841 与 4×131072）、矩阵抽样判据、四表逐码点类别差异（64/39/722，中文标点区差异 0–1）全部由脚本解出、可复算。 - ⚠️ 机制推断：改 `language` 后同一 Text 对象是否重算折行（`splits_from` 会整段跳过 annotate+layout）。 - ❓ |
| `i18n--系统字体回退按文件名后缀匹配且枚举序压过逗号顺序.md` | i18n | 系统字体回退按文件名后缀匹配，且枚举序压过逗号顺序 ｜  - ✅ 静态一手（8.5.3 初核）：`load_face` 的三态分支、`endswith` 判据、循环嵌套顺序、HKLM-only、XP 文件名表、`Sysfonts[None]=None` 缓存缺口，全部逐行读到；`rg 'sysfont'` 全 SDK 15 处读齐（只有 `font.py` 回退分支在用）。**8.6.2 复核**：`sysfont.py` 已不随 SDK 分发，`load_face()` 只查 `game/fonts/`、取不到即抛，`allow_sysfonts` 仅剩定义。 - ⚠️ 机制推断：具体机器上哪张文件 |
| `qa--rpytest-click-靠-focus_at_point-在候选矩形里随机试-focus_trials-100-次不中即抛.md` | qa | rpytest 的 click 靠 `focus_at_point` 在候选矩形里随机试 100 次不中即抛 "Could not locate the displayable" ｜ - ✅ 一手（本机 8.5 SDK 源码）：find_position 完整试错循环；focus_trials 默认 100；Displayable 兜底路径 `return f.x, f.y`；raise 文案 `"Could not locate the displayable."`；click_mouse 的三段 post；focu |
| `save--persistent-迁移正解-config-persistent-callback-读-_version-首迁-load-早于-init-只能-define-或-python-early.md` | save | persistent 迁移正解：config.persistent_callback 读 _version 首迁，load 早于 init python，只能 define 或 python early ｜  - ✅ 一手（源码级，8.5.3）：回调在 `_update()` 被调、`_version` 赋值时机、`register_persistent` 三参签名与四条预注册、merge 按 `_changed` 时间戳择新旧——逐处在本机源码读到。 - ✅ 一手（官方文档明文）：persistent_callback 的 define/p |
| `save--存档签名-savetoken-本机自生成-ecdsa-密钥-异机档弹警告-外发须-config-save-token-keys-预信任.md` | save | 存档签名 savetoken：本机自生成 ECDSA 密钥签 log 字节，异机档判未知签名弹警告，外发存档须 config.save_token_keys 预信任公钥 ｜  - ✅ 一手（源码级，8.5.3）：签 log 件、密钥本机自生成、check_load 四级短路、get_save_token_keys、save_token_keys 只收公钥否则抛错——逐处读到。 - ✅ 一手（官方文档明文）：save_token_keys 用途与 define/python-early 载体约束、"作者分发不报 |
| `save--槽位-json-挂点-save-json-callbacks-就地改字典返回值被弃-extra-json-最后覆盖.md` | save | 槽位 JSON 挂点：save_json_callbacks 就地改字典、返回值被弃、extra_json 最后覆盖，读回走 slot_json/FileJson ｜  - ✅ 一手（源码级，8.5.3）：5 默认键、回调遍历不接返回值、extra_json 最后 update、slot_json/FileJson 读回路径、FileSaveName 只封装 _save_name——逐处读到。 - ✅ 一手（官方文档明文）：回调就地改、`_` 键勿动、JSON 兼容类型、读回语义。 - ⚠️ 未实测：a |
| `save--看过判据-seen-translation-8-4-新-api-官方参考页缺锚-seen-translates-默认不并集.md` | save | 看过判据：renpy.seen_translation/mark_translation_seen 是 8.4 新 API、官方参考页缺锚，`_seen_translates` 默认不并集 ｜  - ✅ 一手（源码级，8.5.3）：三函数体内 `hash64`/原串双查、`config.hash_seen` 择形态、`_seen_translates` 为 set 且**未进 `dictset_merge` 预注册四条**、同族 `seen_label/seen_image/seen_audio/is_seen/is_seen_ |
| `staging--jsondb是开发期注解库不是玩家存档-写值过developer门但删除与或赋值和嵌套改都绕门.md` | staging | JSONDB：官方"开发期注解库"而不是玩家存档——写值过 developer 门，删除/`|=`/嵌套改三条都绕门 ｜ - ✅ 一手读码：两级结构与只读第一级、tlid 作键、`changed`/`dirty` 分工与载入打标记、`at_exit` 落盘、gamedir 写/覆盖层读、init 期构造守卫、四条绕门路径（删除、`|=`、嵌套改）、BubbleCharacter 惰性开库与 `_open_db=False`、开发态编辑器三 Action 与屏 |
| `staging--分层立绘条件位-if-all与when是and合取-lint的obsolete报警是死代码.md` | staging | 分层立绘条件位：if_all/if_not 与 when 是 AND 合取、lint 的 obsolete 报警是死代码 ｜ - ✅ 一手读码（本机 8.5.3）：四条件位 AND 合取的判定顺序、`when` 走 parse 期建表达式树且叶仅属性名、`if_*` 走 execute 期 eval、覆盖合并顺序、`when` 组属级 `WhenAnd` 合取、auto 扫 `renpy.list_images()` 且只取首词、auto×multiple 两处 |
| `staging--动态精灵是LayeredImage代码生成器-目录自动归类加说话回调驱动嘴眼素材CC-NC-SA.md` | staging | 动态精灵是 `LayeredImage` 的代码生成器：目录自动归类 + 说话回调驱动嘴/眼 ｜ ⚠️ **未实机跑**：调用面/编译成 LayeredImage/ATL+DynamicDisplayable+Character callback 机制/`text_cps` 前置/素材 CC-NC-SA ＝ ✅ 一手读上游源码、example 与 images/LICENSE。`LayeredImage`/`Attribute`/`D |
| `staging--动效标签把每字母换成Displayable-父样式不继承须自带textbutton不随悬停刷新.md` | staging | 动效标签：把每个字母换成 Displayable，父样式不继承须 tag 内自带 ｜ ⚠️ **未实机跑**：调用面/逐字 CDD/样式不继承/注册口/字体多许可 ＝ ✅ 一手读上游源码、README、font_licenses。`custom_text_tags`/`self_closing_custom_text_tags` 官方存在＝✅ SDK 实证；`replaced_text_tags`＝⚠️ 本机查无、不作官方 |
| `staging--官方示例转场画廊-命名件在00definitions的init1400期-白闪用Fade换色.md` | staging | 官方示例转场画廊——命名件实例化在 00definitions 的 init -1400，白闪是 Fade(color) 不是 MultipleFlash ｜  ⚠️/❓ 全部为**静态读官方源码与示例原文**所得，并行期禁跑引擎，**未做运行时对拍**（转场观感、`delay` 整数倍的实际收束、ImageDissolve 局部生效边界都需真机确认）。类构造与 `init -1400` 时机为源码直读 ✅；`MultipleFlash` 不存在为四通道零命中 ✅（阳性对照：同通道 `CropM |
| `staging--投影星空starfield纯Python非shader-预生成Transform表加delta-time加NoRollback.md` | staging | 投影星空 starfield 是纯 Python 不是 shader：预生成 Transform 表 + delta-time + 两级剔除 + `NoRollback` ｜ ⚠️ **未实机跑**：Displayable/NoRollback/place/visit 语义＝✅一手读上游+SDK；`_ren.py` 自动载入机制＝✅一手读 SDK（8.5.3）。**该文件载入约定所需最低版本＝❓未证实**（`_ren.py` 为 8.x 特性，具体引入版本未核）；星空技术本体（Displayable+place |
| `staging--文字着色器可抄例-十个内置textshader的glsl骨架与u双下划线命名空间.md` | staging | 文字着色器可抄例：十个内置 textshader 的 GLSL 骨架、`u__` 命名空间与三条硬前置 ｜ - ✅ 一手读码：十个件的注册点与骨架、kwargs 前缀分流、`private_uniforms=True` 写死、`u__`→`u_textshader_` 展开、`adjust_duration` 机制、`redraw=0.0`、参数串四种写法、三条 Text 侧异常、`oversample` 的两个 config 门。 - ⚠️  |
| `staging--权重遮罩influence-map定局部效果-bitsawer旧GL2-ctypes自研栈8x已判死路只留方法论.md` | staging | 权重遮罩 influence-map 决定"效果作用于哪里·多强"：bitsawer 旧 GL2/ctypes 自研栈 8.x 已判死路，只留方法论 ｜ ⚠️ **未实机跑**：旧栈判死路＝✅一手读码（`gpu/shaderprogram.py` 裸 GL 调用 + `__init__.py:isSupported` 要求 `renpy.config.gl_enable` 且 renderer=="gl"）；influence-map 语义/素材纪律＝✅一手读原仓 `script.rpy` |
| `staging--水平视差档位-HParallax把每层速度做成每秒滚宽百分比并继承Transform禁crop仅8.1.md` | staging | 水平视差"档位"：HParallax 把每层速度做成"每秒滚过自身宽百分比" ｜ ⚠️ **未实机跑**（并行期禁启引擎）：调用面/参数/继承 Transform/禁 crop/render_delay/版本 8.1+ ＝ ✅ 一手读上游源码与 README；"at 累加＋x 轴平铺"＝ ✅ 读件源码；官方 ATL 替代可行性＝ 🔧 作者建议（据官方 `Viewport`/`im.Tile` 存在推得）。**实际帧率数 |
| `staging--波动shader走mesh顶点位移与ATL-function喂at时基-时间不随重show归零但function霸占控制权须parallel.md` | staging | 波动 shader 走 mesh 顶点位移 + ATL `function` 喂 `at` 时基：时间不随重 show 归零，但 `function` 霸占控制权须 parallel ｜ ⚠️ **未实机跑**：注册口/`register_shader` 语法＝✅一手读 SDK [SDK:renpy/gl2/gl2shadercache.py:363]；件用 `mesh`+顶点位移/喂 `at`/`gl_texture_wrap`/`function` 不交权须 parallel＝✅一手读上游源码与 README；`at`  |
| `staging--波动wave的shader集合-一套注册口两条挂载路CDD与ATL-时间喂st会重show归零.md` | staging | 波动 wave 的 shader 集合：一套注册口两条挂载路（CDD / ATL），时间喂 `st` 会随重 show 归零 ｜ ⚠️ **未实机跑**：注册口/`variables` 语法＝✅一手读 SDK；"UV 位移不需 mesh"＝⚠️据 shader 只做片元采样推断（原仓两条 transform 均未开 `mesh`）；`st` 归零行为＝✅引擎时基定义（`st`=screen-local show time，重 show 归零）。帧耗/Web 表现＝❓ |
| `staging--超采样转场是误读-ssh件实为scene-show-hide自动转场的三态旗标.md` | staging | 超采样转场是误读：`00sshtransition` 实为 scene/show/hide 自动转场，靠一枚三态旗标收组 ｜ - ✅ 一手读码：唯一旋钮与两张名单、三态旗标与"一组一次"、三道静默闸、init -1200/-1150 决定的回调先后、None 态由窗口写入且不复位、注入继承 `with_statement` 的 skip/偏好/init 三条规则、语句名在 execute 开头广播（附各语句行号）。 - 🔁 两路独立实证：unrpyc 还原件 ↔ |
| `workflow--renpy发行CI的四类静默假绿源与逐项闸门.md` | workflow | Ren'Py 发行 CI 的四类静默假绿源与逐项闸门 ｜  ⚠️ **全部为静态读数**，本并行期禁启引擎（契约 §三.1），未跑任何构建或上传步。 已核实的是"源码里这些分支/旗标/字符串确实存在"（一手回读，含行号），以及"三方仓里确实这样写"（直接读到）。 未证实的：各闸门在真实 runner 上的退码行为、`${filename##*-}` 在具体版本串下的实际剥名结果、 `failur |
| `workflow--取证renpy更新源的六问不启引擎也能判.md` | workflow | 取证 Ren'Py 更新源（或别人发行物）的六问：不启引擎也能判 ｜  ⚠️ **全程静态取证**：本并行期禁启引擎（契约 §三.1），六问都没有实机正向复现。 已核实的是"这些字段/分支/字符串在源码与官方页里确实存在且行号可翻"； **未证实**的是各失败路径的真实用户可见表现（例如"非 206 静默回退"是从代码分支读出，未抓包验证）。 🔁 两路互证的两条：`public_key.pem` 放进 ba |
| `workflow--无服务器发可选内容补丁的素材脚本双轨挂载法.md` | workflow | 无服务器发可选内容补丁：素材轨热挂载 + 脚本轨重启的双轨手法 ｜  ⚠️ **全部为静态读数**（契约 §三.1 禁启引擎）：未挂载过任何补丁、未跑过 `index_files()` 重扫、未验过 iOS/Android 真机。 ✅ 已一手核实的是引擎侧点位存在且行号可翻（上表全部）； ✅ 三方仓里这套双轨**确实被使用**（读到调用点：极早 init 挂载、菜单重扫 Action、启动期 `resta |
| `workflow--交付恢复基线三件互不相干缺一不可.md` | workflow | 交付恢复基线三件互不相干缺一不可：硬链增量备份、可恢复快照、版本控制 ｜ ⚠️ 他厂侧 ✅ 直读（引文即证据）；我方侧 ❓ 三条通路（硬链降级／快照回退／构建产物恢复）未实机复现——“三件互不相干”属方法论级判据，不是可复制配方 |

| `staging--限时选择肢可行因menu与say同一条interact通道-timer走墙钟且重开交互会归零.md` | staging | 限时选择肢成立：`menu` 与 `say` 同一条 interact，`timer` 走墙钟不靠帧 ｜ ✅ 一手读 SDK＋本仓沙盒实测两趟（菜单挡交互期间 timer 1.5 s 准点触发，实测 1.502／1.505 s）；⚠️ 回滚重放腿与 ❓ 快进腿未实测；文档 `[DOC:screens.html]` 对"menu 期 timer 生效"零提及 |
| `staging--说话人高亮没有内置通道-回调形参里没有who且config级回调会被角色自带callback顶掉.md` | staging | 说话人高亮无一键压暗通道（`config.speaking_attribute` 只给说话人加属性）：回调 kwargs 里没有 `who`，正解是 `last_say().image_tag` 或 `cb_` 前缀 ｜ ✅ 一手＋本仓实测（计次类判据带"重复注册⇒翻倍"非零对照；`showing` 不在屏回 `None` 非 `False`；`say_layer='screens'`）；❓ 实际压暗出图未做 |
| `staging--快进在入口把trans归零-force与always翻不动它而test通道量不出转场耗时.md` | staging | 快进在入口把 `trans` 归零：`force`／`always` 都排在 skipping 判断之后 ｜ ✅ 一手读 SDK＋实测 `pause(hard=True)` 在 fast 回 `False`；❓ **"转场被跳"运行时未证**（test 通道两臂耗时恒 0，仪器错）；❓ 一条 `set_transition(None, force=True)` 现象与源码分支冲突未查明 |
| `staging--打字机三件套入口-slow_cps走偏好而text_cps默认0是瞬显-回滚与快进直接关slow.md` | staging | 打字机只有三件套入口：`slow_cps`／`preferences.text_cps`（出厂 0＝瞬显）／`Character(slow=)` ｜ ✅ 一手＋实测默认值与"`config.allow_slow_text` 写了当场抛"；⚠️ glyph 级揭示与打断登记表为读码；❓ 0/40 两档取帧实测未做 |
| `save--存档槽位判最新靠newest_slot但默认不过滤auto-quick-tracesave且FileNewest是谓词.md` | save | 判"最新存档"用 `newest_slot()`，但它默认把 `auto-`/`quick-`/`_tracesave-` 一起算；`FileNewest` 是谓词非 Action ｜ ✅ 本仓实测两趟＋一手读码；⚠️ 选中态视觉与并列 mtime 取谁 ❓ 未测；沙盒 savedir 为共享面（读侧污染已交底） |
| `gui--点击继续8.5是CTC不叫more-出厂默认None且页断与延时停吃的是ctc_pause.md` | gui | "点击继续"8.5 改名 CTC 且出厂 `None`（本来就没提示）；`{p}`/`{w}` 吃 `ctc_pause` ｜ ✅ 一手读码＋模板/文档命中数＋`config.keymap` 现值实测；❓ 六段标签×三槽的运行时对应未取到（该探针臂跑批中崩，已登记） |
| `workflow--外部教程配方名不可照抄-未知config名写了当场抛而未知gui名静默收下没人读.md` | workflow | 外部配方名失效有三张脸：未知 `config.*` 当场抛、未知 `gui.*` 静默没人读、名在而义变 ｜ ✅ 本仓实测（4 条 config 死键全炸＋`gui.more_text` 写了不抛）＋名册点验；❓ lint 相与"哪个版本移除"未测；含"席位结论落地前必复算"两条被推翻实例 |

**主题覆盖核对**（与上方词表对齐；**2026-10-11 由脚本按磁盘实数重算**；**2026-10-23 B 站选题回炉批新增 7 张**（staging +4 / save +1 / gui +1 / workflow +1），下方数字为该日 `ls` 实数）：asset 6 / audio 5 / engine 20 / gui 21 / i18n 12 / minigame 8 / perf 1 / qa 9 / save 8 / staging 28 / tooling 8 / workflow 7 = **133**；判据：`ls techniques/*.md | grep -v README | wc -l` 实数得 133，分主题按 `--` 前段 `uniq -c` 出上表，与索引表行数逐一对齐。
