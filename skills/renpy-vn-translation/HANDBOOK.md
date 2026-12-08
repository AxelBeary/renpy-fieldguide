# Ren'Py 视觉小说本地化工作手册（跨项目通用）

> **定位分工**：本手册回答"我现在该跑什么命令、按什么顺序、看什么数字"；
> 各技能 `SKILL.md` 回答"为什么这么做、纪律的来历"。两者配套读，本手册不重复原理。
> **适用**：任何含 `game/tl/<语言码>/` 结构的 Ren'Py 项目。
> **可靠性**：所有命令与判定阈值均在《海风友别》七语项目（en/es/fr/ko/pt/ru/th，1403 对话块）实跑验证，2026-09-03。2026-09-05 同项目新增 de_DE/ja_JP/zh_TW 三语**接线**已实跑验证（各 1403 块、lint 零 Exception），但三语剧情翻译施工尚未开始，翻译阶段的阈值仍只有七语实证。
> **路径占位（本手册全文不写绝对路径，防换机失效）**：`<SK>` ＝技能库根 `~/.agents/skills`（Windows 即 `C:\Users\<你的用户名>\.agents\skills`）；`<AG>` ＝**身份正文目录**：可移植整夹 `~/.agents/agent-profile/translate/identities/{translate,review}`（2026-10-21 起唯一权威；旧 `~/.qoder-cn/agents` 只放薄指针存根、`~/.agents/agents` 已归档）。
> `<PROJ>` ＝项目根（你当次开工的仓）；`<GAME>` ＝`<PROJ>\game`。
> **可移植约定**（维护本技能族时必须遵守）：①技能内脚本互相引用一律用 `os.path.dirname(os.path.abspath(__file__))` 相对定位，不写盘符；②跨技能引用用 `../<技能名>/scripts/`（以技能库根为共同父目录）；③**项目数据（台账/登记表/豁免表/译文）一律参数传入，绝不硬编码在技能里**；④**运行时产物一律写项目本地**（技能目录全机共享，写进去就是跨项目污染——`gen_whitelist.py` 现强制 `--out-dir`）；⑤文档里举例用 `<项目根>`/`<盘>` 占位符。
换宿主只需拷贝整个技能库根目录（及子代理班子目录）即可全量迁移。

---

## 场景导航（先认清你属于哪一种）

| 场景 | 你的处境 | 去 |
|---|---|---|
| **A 新项目从零翻译** | 拿到一个只有原文的 Ren'Py 游戏，要翻成 N 种语言 | 第 1 节（8 步） |
| **B 已有译文要体检/核对** | 别人（或过去的你）已经翻好了，你要确认质量、找问题 | 第 2 节 |
| **C 收到外部/第三方审校报告** | 有人发来一份"我发现 N 个问题"的清单 | 第 3 节（三道闸，**不要直接照着改**） |
| **D 上游发来修订版原文** | 作者改了原文，你要把改动叠加进来并同步译文 | 第 4 节 |
| **E 交付前终检** | 要打包发布了，最后过一遍 | 第 5 节（七道门禁） |
| **F 多会话/多人并行施工** | 想开几个会话同时干 | 第 8 节（契约与禁令） |

---

## 0. 开工前置（所有场景都要先做）

### 0.1 环境自检

```
python -c "import fontTools; print('fontTools', fontTools.version)"   # 字体覆盖核查必需
python -c "import yaml; print('PyYAML', yaml.__version__)"            # 术语库闸门必需
```

⚠ **PyYAML 缺失会让术语防回退闸门整体静默不可用**（`ModuleNotFoundError`），而你以为它跑了。开工前必须确认。
⚠ **引擎操作一律用 Ren'Py SDK，不用游戏发行包内置引擎**（版本可能不同，产物会有差异）。SDK 调用形如 `<SDK>\lib\py3-windows-x86_64\python.exe <SDK>\renpy.py <PROJ> lint`——**要捕获输出必须走内置解释器**：`<SDK>\renpy.exe` 是 GUI 子系统，子命令 stdout 抓不到、退出码不反映结果，还会把游戏真启动（一手实测卡 `engine--renpy-exe-不吃-lint-参数必须用内置-python-跑-renpy-py.md`）；图形界面点 Check Project 不受此限。
发行包引擎仅在 SDK 不可用时兜底。

### 0.2 项目事实源七件套（缺一不可；权威位：`termdb.yaml` 及 `termdb-*.yaml` 分片＝`<项目>/AGENTS/renpy-translation/`，`punct_registry.json`／`renpy_protected_lines.json`／`block_exemptions.json`＝`<项目>/AGENTS/docs/`；工具侧两处都探测，另一处若已存在则沿用，不要复制成两份）

> 全库唯一的开工清单落点：`vn-localization-audit` 的 SOP 只指回本节，不复制正文（以免漂移）。

| 文件 | 谁消费 | 怎么生成 / 校验 | 缺了会怎样（现行代码口径） |
|---|---|---|---|
| `glossary.md` | 人＋派工提示词 | 手写；无机械校验 | 口径漂移，同一问题反复重议 |
| `termdb.yaml`（含 `termdb-*.yaml` 分片，同放 `<项目>/AGENTS/renpy-translation/`） | `termdb_init check`、`gen_whitelist --db`、`punct_guard scan --db` | `termdb_init.py init <路径>` 建骨架 → `check` 自检到 rc=0 | `<项目>/AGENTS/renpy-translation` 整个不存在 → 闸门 `SKIP`（有 reason）；**目录在而文件不在** → 旧说法（双双误判 `FAIL`、reason 写 structural errors present 而 errors=0）**已作废**：现版 `termdb_check` 点名 `not built` 并附一条 `termdb_init.py init …` 下一步命令，`punct_guard` 单跑打 `[ERROR] termdb not found` rc=1（2026-10-05/06 源码与实测复核）；换项目名一律显式 `--termdb` |
| `punct_registry.json` | `punct_native --registry`、`wiring_check`（M20） | `punct_registry_init.py init --tl <项目>/game/tl --out <项目>/AGENTS/docs/punct_registry.json`（只出空模板）→ 逐语拍板后**就地追加** `decide --registry <登记表> --tl <项目>/game/tl --decide <语>=U+XXXX[.n] --basis '<出处>'`（表不在 `[MISSING]` rc=2、改判不同形 `[CONFLICT]` rc=3 且文件不动）→ `check` 复检到 rc=0；`selftest` 自证两向都能报错 | 文件不在 → `wiring_check` `SKIP`；某语**未登记键** → `punct_native` 打 `WARN … 拒绝落盘`＋强制 dry＋rc≠0（现行保护 T1 拍板①，`punct_native --selftest` 已实测）；写成空串或 null → 校验器与 `load_registry` 一起 `exit 2`（空串会整段删掉省略号，它不表示「禁用」） |
| `block_exemptions.json`（含 `adjudicated` 键） | `content_match --exempt`、`audit_all load_adjudicated` | `{"ko_KR":["<块id>", …]}`；已拍板补句逐块登记 | `content_match` 不带豁免 → 已拍板补句报成 `overwrite=N` **FAIL**；`adjudicated` 缺 → 已裁决项每轮重复呈报 |
| `renpy_protected_lines.json` | `mech_lang --protected-lines`（M10） | 按 voice/play/… 类型登记非 say 保护行（字段口径见 `mech_lang.py` 的 NON_SAY 注释） | 缺 → 回退内置 `NON_SAY`（不报错），但项目特有的保护行会被当译文扫出假阳性 |
| `whitelist.json`／`badforms.json`（**生成物**：`gen_whitelist.py` 现跑生成、落**项目本地** `<项目>/AGENTS/scripts/renpy-translation/tools/out/`，不手写、不入库当事实源） | `mech_lang --terms-from-whitelist`、`gen_whitelist --scan` | 开工现跑 `gen_whitelist.py --db <库> --out-dir <项目>/AGENTS/scripts/renpy-translation/tools/out --scan <项目>/game/tl --dry` 起步（`--dry` 零写盘）；要喂 `mech_lang` 才去掉 `--dry` 出写盘版 | ⛔ 探针**不回退**技能目录内的名单（他项目残留，2026-10-05 已隔离）：项目本地缺该档 → `audit_all` 打 `[MISSING] whitelist.json …` 且 SUMMARY 记 `whitelist=no[MISSING]`；`gen_whitelist` 漏 `--out-dir` 即 `[MISSING]` rc=3、指向技能目录即 `[POLLUTION]` rc=3 |
| 指纹词表 `fingerprints.<语>.json` | `mech_lang --fingerprints`（`--checks` 恒含 fingerprint） | 母语子代理产出候选 → 用户拍板后登记 | 不传 → 该档恒 0 命中，与"确无命中"不可区分；"翻译腔零命中"即假绿 |

> ⚠ 语言码三套口径同日登记：`game/tl/` 目录与 `punct_registry.json` 键用 **locale 形**（`de_DE`/`zh_TW`/`es_419`），
> 术语库 `forms` 键用**短码**（`de`/`pt`/`zhtw`），子代理名用无分隔符简写（`vn-review-zhtw`）。
> 桥表＝`<SK>/vn-termdb/scripts/lang_map.json`（项目侧用各脚本 `--lang-map` 注入覆盖；2026-10-06 现读源码：`gen_whitelist`／`punct_guard`／`mech_lang`／`audit_all`／`punct_registry_init` **五个入口都有该参数**），
> 消费者 `gen_whitelist` / `punct_guard` / `mech_lang` **一律精确整名匹配**；
> "前两字符相同即认"已废除（旧口径实测：`es419` 被 `es` 引号码表吞并出假阳性，`zhtw` 反而解析不出而被记进"零不符"）。
> 新语言的机械侧点位不止路由表一行，且**现行通道是"项目侧注入"而不是"改技能源码"**：项目桥表（`--lang-map`）＋ 项目 `punct_registry.json` 经 `--registry` 注入 `punct_guard` 的 CANONICAL 覆盖层（键须同时带 `basis` 与 `status:"decided"` 才被采纳，否则打 `[REGISTRY][SKIP]`、该语仍算未校验 rc=4；只拍 `ellipsis` 一类仍报 `PARTIAL CLASSES missing=…`）＋（要标点归一时）
同一张表喂 `punct_native --registry`。
> 技能内置的 `CANONICAL`/`ACTIVE_LANGS`/`PROFILES`/`LATIN_SAFE_PREFIXES` 只是**兜底**，**不得当项目口径**；该语制式（标点剂量／字体／称呼与敬语体系）**未在项目登记表锁定即落「挂起·缺项目口径」**。五处点位与可照抄命令见 `references/first-run.md` §4。

`punct_registry.json` 格式（码点写 `\uXXXX` 转义，**不写标点字面量**）：
```json
{"es_ES": {"ellipsis": "\u2026", "basis": "glossary 拍板 N"},
 "ko_KR": {"ellipsis": "\u2026\u2026", "basis": "韩语单元是双字符"},
 "en_US": {"ellipsis": "...", "basis": "英语用 ASCII 三点"}}
```

`block_exemptions.json` 格式：
```json
{"ko_KR": ["day03_afternoon_xia_23c7de5c"], "th_TH": ["day01_xxx"]}
```

### 0.3 三条通用红线（贯穿所有场景）

1. **只动译文行**：`#` 注释行是原文键、`old "..."` 是 UI 查找键，都**不渲染给玩家**，一律不碰。碰了 `old` 行会导致翻译匹配失败。
2. **组合文字（泰文/谚文/带变音符的拉丁文）一律码点施工**：`chr(0x…)` 常量构造 + `unicodedata.name()` 官方名反查断言 + 改后回读验码点。**期望值不得取自自己的记忆**（实证：凭字形记忆推 jamo 索引把 `뭘` 算成 U+BB3E，实为 U+BB58，且 assert 的期望名同源跟着一起错，得出"零命中"假结论）。
3. **验收以主线程亲跑为准**：子代理/施工会话的自检报告只当线索，不得凭汇报交差。

---

## 1. 场景 A：新项目从零翻译（8 步）

> 本节是**叙事版**（做什么、为什么）；要把事实源与闸门从零建起来的**可照抄命令版**（含每步期望退出码与分流）在 `references/first-run.md`。两张表互补，口径冲突时以 `python <脚本> --help` 与源码文档字符串为准。

**第 1 步 · 摸底**
```
看 <GAME> 结构：scripts/（原文）、tl/（翻译目录，可能只有 None）、gui.rpy（字体与 language）、options.rpy
python <SK>/renpy-vn-translation/scripts/font_coverage.py <GAME>
```
`font_coverage` 会自动读 `gui.rpy` 默认字体 + `tl/<lang>/style_fonts.rpy` 覆盖，推定各语**真实渲染字体**，扫译文全部非 ASCII 用字比对 cmap。新项目此时 tl 为空，主要用它确认**默认字体能否覆盖目标语言**——不能覆盖就得先换字体或建 `style_fonts.rpy`（Ren'Py **无自动缺字回退**，缺字直接显示空心方块）。

**第 2 步 · 字体与 language 通路**
- `gui.language` 取值不是"合法就行"：`thaic90` 会把泰文重编码到私有区 U+F700+，需要 C90 专用字形字体；普通泰文字体用 `unicode`。选值前读引擎源码对应分支。
- `font_coverage` 内置护栏：检测到重编码通路直接 `BLOCKED` 拒出 PASS（此时 cmap 模型整体失真）。
- 单文字分包字体（如官方版 Noto Sans Thai 只含泰文、无拉丁数字）**不能单独用于混排文本**。
- 要跨项目复用字体校验，注意 `U+202F`(NNBSP)、`U+2011`(不换行连字符)、`U+02BC`(修饰字母撇号) 这类冷僻码点很多字体缺——**改形建议前先查字体覆盖**。
- **语言级字体覆盖的正确写法**（2026-09-09 沙盒 A5 双派裁定；`gui.*_font` 变量法实测不生效，出处见 `references/engine-facts-2026-09.md` ⑨）：必须用 `translate <lang> style <样式名>: font "字体"` 块（对 default/gui_text/say_label/button_text 等逐样式覆盖）；`translate <lang> python: gui.*_font=...` 的 gui 变量法在 8.5.3 实测**不生效**（style 属性 init 期求值固化：变量确实变了、
样式没变）。旧项目用 gui 变量法建过 `style_fonts.rpy` 的，建议沙盒复核实际渲染字体。⚠ `font_coverage.py` 只读 gui.rpy define 与 style_fonts.rpy 的 gui 变量赋值推定渲染字体、**不解析 style 块**——按 style 块覆盖后告警字体与实际渲染字体会脱节，缺字结论需人工对照 style 块核。

**第 3 步 · 术语库先行**（用 `vn-termdb` 技能）
```
python <SK>/vn-termdb/scripts/termdb_init.py init      # 建 termdb.yaml 骨架
python <SK>/vn-termdb/scripts/gen_whitelist.py --db <termdb.yaml> --out-dir <项目>/AGENTS/scripts/renpy-translation/tools/out   # 派生白名单（生成物落项目本地）
```
从原文提取 `define xxx = Character("名字")` 及高频地名/文化词入库。人名转写策略、文化梗处理策略先拍板再开工。

**第 4 步 · 生成翻译模板**
```
<SDK>\lib\py3-windows-x86_64\python.exe <SDK>\renpy.py <PROJ> translate <语言码> --empty
```
⚠ 必须加 `--empty`（否则生成的是带原文填充的模板，后续难以区分"未翻译"与"故意保留"）。

**`translate` CLI 参数速查**（2026-09-09 批 A1 源码核对 + A5 沙盒实跑；SKILL.md「2026-09-09 批增量」有完整语义）：

| 参数 | 效果 | 用途 / 陷阱 |
|---|---|---|
| `--empty` | 台词块正文变 `e ""`、strings 的 new 变 `""` | 产待译空壳（本步默认加它） |
| `--strings-only` | 跳过全部台词块，只写 strings | 只刷 UI/菜单文案 |
| `--common-only` | 只写 common 来源字符串到 common.rpy | **不影响台词部分** |
| `--count` | 只统计不写盘 | **陷阱：台词计数不受 `--common-only` 影响**，连用的台词数不是「common 台词数」 |
| `--min-priority` / `--max-priority` | 优先级窗，默认 (0,299] | script=5 / options=10 / gui=20 / screens=30 / 其余=100 / common=50 |

**第 5 步 · 派工翻译**（用 `renpy-vn-translation` 技能 + `vn-translate-<语言>` 子代理）
- 每个「语言 × 章节文件」派一个子代理，**直接编辑项目内译文文件**（不走"抽表→JSON→灌回"中间格式，那条路只在人类译者协作时启用）。
- 派工提示词必带：术语表与风格规范路径、目标文件路径、原文路径、本地化三档分级、回报格式、**衔接上下文**（前一章译文结尾 20 条 + 本章开头原文，防章节间文风断层）。
- 施工纪律：整文件一次性整读；只填译文行；写入按批打包（每次工具调用 20~25 条）；每 150-200 条强制落盘 checkpoint 一次防失败归零。
- **对话之外的字符串容易整批漏**：角色名牌、章节标题、天气、"未完待续"、日期格式走 `translate strings` 机制但不在对话里，必须单独建 `custom_strings.rpy` 逐条登记。无名角色/临时说话人（"浑厚的声音""服务员"）同样要登记。

**第 6 步 · 每单元校验**
```
python <SK>/renpy-vn-translation/scripts/verify.py <tl文件>        # 未译(==原文)/空译文/占位符/裸引号，双通道
python <SK>/vn-localization-audit/scripts/mech_scan.py <GAME>\tl --langs <语言码>
python <SK>/vn-localization-audit/scripts/content_match.py --exempt <block_exemptions.json> <语言码> <GAME>
```

**第 7 步 · 母语审校**（用 `vn-localization-audit` 技能 + `vn-review-<语言>` 子代理）
按语言派工，一语一路。语言级判断**一律派子代理**，编排层不含语言知识。审校产出分级报告（硬伤/存疑/风格）交用户拍板，不擅自落地。

**第 8 步 · 交付终检** → 见第 5 节七道门禁。

---

## 2. 场景 B：已有译文体检/核对

**特定语言独有问题（方块/乱码/缺字/溢出）先按 SKILL.md 反例速查的排查顺序走**（语言维度对照→引擎设置源码→字体/渲染器，勿直接上手换字体换渲染器），再进机械层。

**先跑机械层（快、确定性、不判断语言）**：
```
python <SK>/vn-localization-audit/scripts/mech_scan.py <GAME>\tl --out <报告路径>
python <SK>/renpy-vn-translation/scripts/font_coverage.py <GAME>
python <SK>/vn-localization-audit/scripts/content_match.py <语言码> <GAME>          # 逐语
python <SK>/vn-termdb/scripts/gen_whitelist.py --db <termdb.yaml> --out-dir <项目>/AGENTS/scripts/renpy-translation/tools/out --scan <GAME>\tl  # 术语防回退
```

**四个工具各管什么、各自的盲区**（别误信名义覆盖）：

| 工具 | 管什么 | **已知盲区** |
|---|---|---|
| `mech_scan` | 未翻译(new 空/new==old 含汉字)、中文残留、括号配对、三引号未闭合 | 对话块只查插值保真（G 档），**对话译文文本缺陷（残留/引号/空译文）不在其判据内**；源注释行被改坏不归它（`content_match` [疑似注释行污染] 档）；NBSP/ZWSP/NNBSP/泰文本族标点 `ๆ ฯ ๚ ๛` 不在判据内 |
| `verify` | 空译文、`{}`/`[]` 占位符一致、未转义引号 | 引号检测是"剔转义后数奇偶"，**偶数个成对裸引号放过去**（靠 lint 兜底）；把 `pass` 块判为空译文 FAIL |
| `content_match` | 漏译、幽灵块、块多于原文、空块、**增写**、**[疑似注释行污染]**（源注释行被改坏的字符级近邻识别） | 需 `--exempt` 排除已拍板补句；`dup` 只登记不算缺陷；污染档只抓字符级近形，亲译本导演节拍/三引号多段拼接不在其内；strings `old` 行污染静态不可比（属运行级盲区） |
| `font_coverage` | 各语用字 × 真实渲染字体 cmap | 不解析 `renpy.config.font_name_map` 别名；插值 `[var]` 运行时值只列变量名；不覆盖 screen 内 `text` 语句自带 font 属性 |

**再跑母语层**：派 `vn-review-<语言>` 子代理逐语审。机械层零问题**不等于**译文没问题（语域、搭配、翻译腔、幻觉加译都只有母语判读能抓）。

**核对既有译文时的三条注意**：
1. 先查项目台账，**撞已拍板项默认拒收**（否则会把用户亲自定的设计当缺陷报上去）。
2. 现译一律**实读现行文件**，不用旧报告/旧清单的快照（文件可能已被后续批次改过）。
3. 统计数字要分清口径：**字符总数 ≠ 处数 ≠ 段数**（实证：把"215 个 U+2026 字符"当成"215 处单写"，得出完全错误的结论）。

---

## 3. 场景 C：收到外部/第三方审校报告（用 `vn-external-report-review` 技能）

**铁律**：外部报告约 1/3 不实或过时，**不可照单全收**；但通常含真硬伤，**也不可照单拒收**。

**三道闸**：

| 闸 | 谁做 | 做什么 |
|---|---|---|
| **闸一 台账预核** | 主代理自己做，不派工 | 提取全部指控关键词，脚本化扫现行译文定位（**报告行号多不可信**）；逐条对照 glossary 拍板记录、termdb 锁定形与 bad_forms、机关定案、前轮裁决结论。撞台账项→候选拒收；已修过→过时未动；其余→进闸二 |
| **闸二 母语仲裁** | 派 `vn-review-<语言>` 子代理，一语一路 | 派工提示词必带：报告原文路径、领地文件、闸一产出的台账事实清单、前轮裁决摘要、裁决纪律。要求逐条输出采纳/拒收/维持原判，并**裁定报告的语言学断言真伪与建议句健康度** |
| **闸三 AI 味复检与收口** | 主代理把关 | **诊断正确 ≠ 建议句可用**：全部采纳候选句要过母语 AI 味/翻译腔复检（对称排比、模板连接词、形容词堆叠、地域口径混用、变位/搭配错误、无病降级替换）。存疑项呈用户拍板；放行后精确匹配替换；落地后跑闸门；台账登记决策编号 |

**实测参考**（两份真实报告的可信度差异）：
- 一份治理审计报告：P0 四条**全部属实、行号与码点精确可复现**，还主动更正了自己方一条旧说法 → 可信度高
- 一份工作流建议书：真 bug 找对了但**漏报 4 处**；重复率三项数字全错；假阳性数字不可复现；夸大了已有工具的能力 → 方向可靠、数字约三分之一不准

**反模式（都踩过）**：拿报告当指令直接改文件；原样采用报告建议句（曾带变位错、地域口径混用、物种张冠李戴）；信报告"严重问题"定性不查台账（曾把拍板机关判成"机翻幻觉"）；只验诊断不验建议句；**引用分语言/分批次产物只信文件名不核正文**（曾发生文件名挂甲语、正文实为乙语，致该语整层漏过质检）。

---

## 4. 场景 D：上游发来修订版原文

1. **新旧原文全文 diff**，改动分类（错字/措辞/内容/结构/标签改名）。
2. 逐条评估译文影响：多数错字修复对译文零影响；内容改动需重翻；**1 拆 N 需新增条目**。
   ⚠ **语义可疑专名岔路**：diff 命中项若**库内无词条且语义不可考**（用可观察信号判、不靠“看着生僻”主观：①专名/物产/物种词被替换；②名称上增删表加工/制备状态的词素——各源语形态不同、非穷举；③同一指称两处呈两形），标 `pending`、列入送撰写方/作者确认清单、**暂停该词条多语同步重翻**（冻结面窄到该词条、非整批），确认前不得据字面重翻——字面会诱导各语各自合理猜测、随合并批扩散。
“暂停”即 `pending` 态、不另起状态；确认后多形按 `forms`+`scope` 实况登记（见 vn-termdb）、不固定“两形”；无确认通道或长期无回音→挂 `pending` 成批呈用户、不得自行定型。
3. 按 id 算法算新 id：`label + "_" + md5(get_code() + "\r\n")[:8]`，旧块原位换新块。
   ⚠ `get_code()` 的转义（`encode_say_string`）极易实现偏差，**落地前必须回读断言**。
4. **标签改名会导致整段孤立块**（前缀变了），批量改前缀归位。
5. **不整包覆盖**：上游包通常不含你方移植的本地化内容（语言菜单、日期分支等），必须叠加。
6. 复检盯 lint 的 `Orphan Translations` 段 + 跑 `content_match`（幽灵块/漏译）。
7. ⚠ 合并后**原文行号会漂移**，tl 里的锚点注释（`# game/scripts/xxx.rpy:N`）集体过时 → **行号对账法失效，改用基于引文注释的块级对账**（`content_match` 就是这个思路）。

---

## 5. 场景 E：交付前终检 —— 七道门禁（全绿才算交工）

| # | 门禁 | 命令 | 通过标准 |
|---|---|---|---|
| 1 | 完整性校验 | `verify.py <每个 tl 文件>` | 每文件 `RESULT: PASS`（**未译（译文逐字节==原文）= 0**、空译文 0、占位符 0 不符、裸引号 0；strings 通道一并计数；`unverified`（判不了的槽位）与 `coverage_gap` 必须为 0，非 0 时须显式 `--allow-unverified` 并在台账登记理由） |
| 2 | 机械预扫 | `mech_scan.py <GAME>\tl` | 只剩已登记的豁免项（如致谢页有意不译的中文名） |
| 3 | 块级对账 | `content_match.py --exempt <json> <语言码> <GAME>`（逐语） | 漏译 0、幽灵块 0、空块 0、增写 0、[疑似注释行污染] 0（豁免块显示 `[豁免]`；已知基线性幽灵块需项目台账登记后方可释手） |
| 4 | 术语防回退 | `gen_whitelist.py --db <termdb.yaml> --out-dir <项目>/AGENTS/scripts/renpy-translation/tools/out --scan <GAME>\tl` | 已拍板错字**零命中** |
| 5 | **字体覆盖** | `font_coverage.py <GAME> [--skip-common]` | 各语**零玩家可见缺字**（命中在 `common.rpy` 的引擎开发词条可豁免，脚本会自动加注） |
| 6 | 官方 lint | `<SDK>\lib\py3-windows-x86_64\python.exe <SDK>\renpy.py <PROJ> lint` | **退出码 0**，各语 dialogue blocks 数与基线一致（有补句的语言会多，须已登记豁免） |
| 7 | 验收闸门 | `verify_gate.py --project <PROJ> [--exempt-blocks <语言码>]` | 四步全过：独立逐行解析 + 清缓存真重编译 + 孤儿 rpyc 探测 + lint 空输出判失败 + 各语块数核对 |

**单独跑 lint 的三大盲区**（实战事故：67 处未转义引号单靠 lint 全漏检，用户实机启动才炸）：
① 编译缓存未清时 lint 读旧 `.rpyc` 漏检；② **空输出 ≠ 零错误**，是缓存短路没真解析；③ 不核对译文块数，缺块/多块不报。
→ 只能跑 lint 时，先手动清 `tl/*.rpyc` 与 `game/cache`。

**改过任何闸门脚本，必须再跑一道**：
```
cd <SK>/vn-localization-audit/tests
python make_fixtures.py --clean
python run_regression.py            # 退出码 0 = 全部坏样本仍被逮住、干净样本不误伤（条数由跑批打印）
```

---

## 6. 工具速查表

| 工具 | 位置（相对 `<SK>`） | 用途 | 关键参数 |
|---|---|---|---|
| `extract.py` | renpy-vn-translation/scripts | tl 文件 → 工作表 JSON | `<tl文件> <out.json>` |
| `apply.py` | 同上 | 工作表 JSON 回填 tl | — |
| `verify.py` | 同上 | 双通道未译（==原文，含折叠空白与 NFC 归一）/空译文/占位符/裸引号／结构行不占槽/未解析块头 | `<tl文件>`，可带 `--same-script` `--progress` `--selftest` |
| `verify_gate.py` | 同上 | 四步验收闸门 | `--project --renpy --langs --exempt-blocks` |
| `punct_native.py` | 同上 | 标点本族归一（省略号等） | **`--registry` 必带**、`--dry`、`--protect`（**禁用 `--protect-anchor`**）、`--selftest` |
| `font_coverage.py` | 同上 | 字体覆盖告警 | `--lang --strict --skip-common --json` |
| `tl_tools.py` | 同上 | 安全编辑零件库（按块取行/唯一性断言/占位符校验/码点工具），带 `_selftest` | 作为库 import |
| `mech_scan.py` | vn-localization-audit/scripts | 机械预扫 A–G 七档（A 未译/B 中文残留/C 括号/D 解析/E 读取/F 重复 old/G 插值） | `--langs --out --exempt-cjk --exempt-string` |
| `content_match.py` | 同上 | 块级对账 + 增写检测 | `--exempt`、`--scripts-dir`（章节自动发现） |
| `punct_normalize.py` | 同上 | 引号对批替 / 沉默行节拍映射 | `--mode quotes\|ellipsis`、`--apply` |
| `consistency_check.py` | vn-localization-audit/scripts | 身份接线闸门：缺档 MISSING FILE／缺指针 MISSING POINTER／混用 MIXED／项目有语无身份 NO PROFILE（仅旧内嵌布局才有 DRIFT） | `--project <项目根>`（langs 从 `game/tl/*` 实目录推导，缺该目录即 `[FATAL]` 拒绝，不静默用硬编码 fallback）；也是 `audit_all.py` 的 `consistency` 步 |
| `termdb_init.py` | vn-termdb/scripts | 术语库建库/自检 | `init` / `check` / `find` / `selftest` |
| `gen_whitelist.py` | 同上 | 白名单派生 + 防回退扫描 | `--db --out-dir [--scan] [--dry] [--lang-map] [--selftest]`（退出码 0/1/3/**4**，4＝`[CRASH]`＋`PARTIAL.json`，与"扫出命中"的 1 严格分开） |
| `punct_guard.py` | vn-termdb/scripts | 术语库登记层易变码点扫描/修复 | `scan`/`fix [--apply]`、`--langs`、`--layer termdb`、**`--registry`／`--lang-map` 项目侧注入**、`--selftest`；退出码 0/1/3/4，4＝至少一语向未完整校验（三种病因见 `references/first-run.md` §3.2） |
| `punct_registry_init.py` | renpy-vn-translation/scripts | 标点登记表建表/逐语拍板/复检 | `init --tl --out`、`decide --registry --tl --decide <语>=U+XXXX[.n] --basis`（就地追加、同形幂等 `[SKIP]`、改判 `[CONFLICT]` 且文件不动）、`check`、`selftest` |
| `audit_all.py` | vn-localization-audit/scripts | 机械闸门链总入口（14 步，只产 SUMMARY） | `--project`、**`--out-dir` 必填**（缺＝`[MISSING]`、指进技能目录＝`[POLLUTION]`，都 rc=2）、`--only`/`--skip`、`--skip-langs`、`--allow-write`、`--lang-map`、`--selftest` |
| `merge_paiban_md.py` | vn-external-report-review/scripts | 多语拍板材料拼装 | — |
| `gen_chushai_wordlist.py` | 同上 | 外部初筛锁定词表生成（吃 whitelist.json） | — |
| `tests/` | vn-localization-audit/tests | **坏样本回归集**（条数由跑批打印，不写进文档） | `make_fixtures.py --clean` → `run_regression.py` |

**标点工具的分工**（易混，而且**分属三个技能目录**）：省略号按语归一（改**译文正文**）→ `renpy-vn-translation/scripts/punct_native.py`；术语库登记层易变码点扫描与修复（查改 **termdb.yaml 里的登记词形**）→ `vn-termdb/scripts/punct_guard.py`；引号对批替与沉默行节拍映射（改**译文**的另一类动作）→ `vn-localization-audit/scripts/punct_normalize.py`；
把拍板形写进登记表 → `renpy-vn-translation/scripts/punct_registry_init.py`。
⚠ **本表"位置"列就是脚本正身的地图**：工具链的脚本分属 `renpy-vn-translation`／`vn-termdb`／`vn-localization-audit` 三个技能目录，按单目录找会找不到；认不到正身就跑 `Get-ChildItem -Path <SK> -Recurse -Filter <脚本名>.py`。
⚠ **新项目从零上手的可照抄八步命令序列**（每步：命令 → 期望退出码 → 这一步绿了什么 → 没绿会怎样），连同退出码分流表、新增语言必单跑 `gen_whitelist --scan` 的理由、以及 `punct_native --apply` 的落盘护栏，全在 `references/first-run.md`。
⚠ `wiring_check` 判字段接线**必须**逐字段查"有没有真实消费者读它"（只认同文件里从 JSON 登记册数据流可达的下标／`.get` 读取），别的工具里同名字典键（如 `punct_guard` 的 termdb `status`）不算；表里声明了却读不到的 consumer **必须**打 `[MISSING CONSUMER]` 并非 0 退出，不得静默剔除。
⚠ `punct_native` 会把**任意长度**的省略号连写压成一个目标形，所以它**必须跳过沉默行**（长沉默的递进节拍属 `punct_normalize` 管），这个保护不可移除。

---

## 7. 血泪纪律（每条背后都有事故）

1. **`--protect-anchor` 禁用**：纯子串匹配，行内含零宽空格 U+200B 或组合字符位序不同即**静默不命中且不报错**——你以为保护了定稿句，实际被改了。定稿句保护一律走 `--protect`（块 id，块不存在会报错）。
2. **`punct_native` 必须带 `--registry`**：它的内置档案是跨项目通用默认值，不感知你的拍板台账，且是无条件双向改写。实证：某项目四语档案与拍板形冲突，`--dry` 一跑就是 420 行定稿句被改回已废止形态。
3. **台账与文件必须同步**：台账记的定稿句与文件实况不一致时，下轮巡检会**反向改回旧形**（实证：补句改定后台账仍记旧句，旧句含残字与虚构情节）。改完必须回读实证逐字一致。
4. **拍板词形必须入术语库，不能只记台账**：只记台账会让防回退扫描、巡检白名单、外部初筛锁定词表**三重保护同时漏掉**该词形，缺口要数天后才暴露。批收尾必做"入库缺口对账"。
5. **呈报疑点前先查台账**：撞已拍板项默认拒收。实证：主代理自查发现"某语块数多 1"就报成"译者凭空增写"，实际是用户逐字拍板的专属补句。
6. **组合文字码点三纪律**：`chr(0x…)` 常量构造、`unicodedata.name()` 官方名反查断言、期望值不得取自记忆。脚本与提示词内**不写组合文字字面量**（会经编辑器/工具链变形）。
7. **NFC/NFD 陷阱**：预组合形与分解形渲染完全相同而字符串比较失败。做残留比对或术语核对前先 `unicodedata.normalize` 归一。注意**泰语 NFC/NFD 是 no-op**，正规化救不了泰语声调符位序错误，泰语必须走显式 `ord`-hex 逐字符比对。
8. **机械指纹不是万能的**：实证两条失效——"孤立单音节+句末标点"当谚文残字指纹在韩语接近 100% 假阳性（单音节独立成句是常态）；`mech_scan` 只扫 strings 块，对话译文的中文残留它不管。
9. **质检工具自身会假绿**：多组输出的工具（按天/按语言/按文件）绝不能用子串包含判"干净"，必须正则确认不存在任何非零项。坏样本的"全绿"断言必须配干净 fixture。
10. **跨语言拍板落地须逐语核对**：实证曾漏掉一个语言（沉默行归一只做了俄法葡、漏了西语），漏语不自愈。
11. **形近码点陷阱不止组合文字，共三类**（2026-09-05 三语批全部踩中）：①谚文终声（물 U+BB3C／뭘 U+BB58／묾 U+BB3E）；②简繁异形与异体字（陆 U+9646／陸 U+9678、黑 U+9ED1／黒 U+9ED2、報 U+5831／报 U+62A5）；③**标点横线五码点 U+2012/U+2013/U+2014/U+2015/U+FF0D 肉眼完全无法分辨**（实证：日语路把 U+2014 打成 U+2015 而不自知、连踩两轮，其中一轮是在**撰写“禁止依赖字面量”这条规则的文档里**把示例打错）；同类还有省略号 U+2026 vs U+2025、
角引号 U+300C vs U+FF62。**纪律：编辑工具参数里绝对禁止手敲 `\uXXXX` 转义写 CJK与变音符，一律直接写字面量；而肉眼难辨的标点反过来必须用 `chr(0x…)` 构造**——两者不矛盾：转义错在“凭记忆推码点”，字面量错在“肉眼分不清”。单批实证手敲转义打错 9 次（扫→扇、蚓→螬、栞→栃、檯→檳、纔→縔、够→夛、輕→轻、老→者、辨→辦）。
12. **收口自查用机械筛不靠肉眼**：把改动段落里所有汉字提取出来，用 `ch.encode('gb2312')` 是否成功筛出非常用简体字，逐个核——繁体举例、日文举例、字形口径条目属合理，出现在简体说明语句里且语义不通的即错字。实证：单批用此法从 139 种非常用字里确认零残留（而肉眼过 diff 漏了 9 处）。
13. **验证脚本落地前先对改前备份空跑一次**（2026-09-05 日语路提出，实证有效）：改前状态下每个判据都应有明确预期值（新形=0、旧形=1）；空跑就冒出一堆莫名 FAIL 说明判据错了，**此时修判据远比改完再修便宜**。实证：该路验证脚本跑了 5 次，前 3 次的 3 个 FAIL 里**2 个是脚本自身判据 bug 不是产物缺陷**（汉字闸门判定域误写为“全文件”把源文注释行的简体字算进去、收窄后又被文件末尾 strings 块的 `old` 行污染、破折号判据写成“必须为 0”而项目口径是 U+2014 二连合法）。
**若 bug 只让一项从 PASS 变 FAIL 而数字不荒谬，就会误判成产物缺陷去改译文，那是真返工。**
14. **码点闸必须覆盖代理文档与台账，不只覆盖 rpy**：文档类产物同样会打错形近码点，且会被其他代理整段抄进译文（防扩散）。配套约定：**台账引用错字与错码点一律写码点记法**（写 `U+5831` 而不写那个字）——台账必须描述错字否则踩坑记录没价值，但一描述就把错字打进产物进而触发自己的闸，这是结构性矛盾，码点记法是唯一解。
15. **给中日混排文档做简繁黑名单，必须按“日语是否用该形”过滤**：直接拿简繁对照表用会产生海量假阳性——实证第一版 55 字跑出 23 条 WARN 全是假阳，因为把日汉同形字（語・貴・開・進・認・論・議・標・準・則・項 等，在日语文本里完全正常）也塞了进去；清理到只留“繁体且日语不用该形”的 31 字后 WARN 归零。同理：**简繁同形字绝不得入“命中即硬伤”清单**（两路各自独立踩过同一个坑）。
16. **`punct_native --apply` 的落盘不走 safewrite**（2026-10-06 现读源码：其写路径 `tl_tools.write_tl` 是裸 `open(path,"w",newline="")`）：**无备份、无原子替换、无写后回读比对、无失败回滚、无审计行**——而同一轮里 `punct_guard fix --apply` 是明确委托 safewrite 的。也就是说"改术语库词形有护栏、改译文正文没有"。后果：改错了没有任何东西替你兜住。
纪律＝三段式（①动手前把每个待改 `.rpy` 整份复制进**项目内**留档位 ②`--dry` 把预期文件数与行数**落成数字** ③`--apply` 后立刻回读验码点并与数字核对、旧形做**区分大小写**归零回扫，不符就回滚并登记分叉），全文见 `references/first-run.md` §5。这是工具能力缺口，**不是"可以不备份"的许可证**。

---

## 8. 并行施工契约：领地切分、验证互斥与收口

> **本契约不设并发路数上限，也不要在这里找上限。** 历史上本节曾写「最多切 2 路」，那是一次真实的**验证互斥**事故（两会话同跑官方 lint 互抢 `game/cache` 与 `.rpyc`，得出不可信结果甚至误判零错误）被错记成了**调度环节的上限**，二者无关。任何写进文档的路数数字（2、10、20、"翻倍放开"……）都会被后来的会话当成铁律照抄，反而卡住施工：**派几路由本批的实际可切分文件数和你的审查带宽当场决定，不落数字。**

派工前先认清的三件事，件件有实证依据：

1. **领地按文件划，不按语言划。** Ren'Py 逐 `.rpy` 文件独立解析，不同文件之间零冲突，故同一语言可多路并行。唯一硬冲突面：
   - **同一 `.rpy` 文件绝不许两路同写** —— 编辑工具是整行替换，并发写会静默互相覆盖吞内容。
   - **同一文件的 old/new 配对与块结构不许跨路拆分** —— 一块拆两路，收口时对不上。
   
   切法：列出 `game/tl/<各语>/**/*.rpy`，按「语言 × 文件」一文件一主发牌。界面/`common` 与章节文件返修口径不同，别混派同一路。
   
   同语言拆多路唯一的质量风险不是技术而是**风格漂移**（两路各改半本，措辞/标点剂量/语气可能不一致）：故拆分只用于**已拍板、口径写死**的机械批（转义、标点归一、术语统一）；**开放式翻译与文风返修仍按语言整路派**。
2. **引擎类校验绝不进并行区**（这才是当年那条事故的真正教训）：

   | 动作 | 能否在子代理内并发跑 | 原因 |
   |---|---|---|
   | 读术语库/锚卡/原文/白名单 | ✅ 随意 | 共享只读安全，单写者规则只管写 |
   | 改自己领地内的 `.rpy` 译文行 | ✅ | 文件级零重叠 |
   | 纯 Python 结构校验（`verify.py`、码点/缩进/指纹自检） | ✅ | 只读解析，不启引擎、不写缓存 |
   | **`verify_gate.py`** | ❌ **绝对禁** | 第 2 步删全部 `.rpyc`＋`game/cache`，第 3 步**试启动整个游戏**，第 4 步全项目 lint——项目级全局动作 |
   | **官方 lint / 启动游戏 / compile** | ❌ **绝对禁** | 同上，互抢缓存出假绿 |
   | 台账、`termdb.yaml`、任务书 | ❌ 只读 | 各写自己的分片，收口合并 |

   闸门四步里只有第 1 步（纯 Python 独立逐行解析）可并发，且能用 `--langs <语>` 限定范围；`--selftest` 也不碰项目、不启引擎，可随意跑。**真闸门只在收口跑一次，不靠"错开时间"绕。**
3. **你的审查带宽是实践中的真瓶颈。** 派得多改得多，但每批都要过人话改动摘要；批大到看不完时，快就变成了假象。

### 8.1 调用方法（怎么派、派什么、怎么收）

**主代理四步，顺序不可颠倒：**

1. **钉契约**：跨路共享的东西（术语定稿、标点剂量、占位符口径、领地表）先写成一份**只读事实源文件**，让每个子代理自读，不在对话里口头交代——并行会话之间无法互传对话内容。
2. **发牌**：一文件一主，禁区内嵌。派工提示词五段式，缺一段就是在让子代理替你猜：
   - 目标文件绝对路径 + 只准改哪些行（译文行；注释/`#` 原文行/结构/占位符不碰）
   - 事实源路径（术语库、锚卡、台账、本批任务书）
   - **引擎类禁令原文**（禁跑 `verify_gate.py`／禁 lint/启动引擎／禁改台账与任务书）
   - 脚本预算（见 §9，三脚本制）与落盘节奏（每 150-200 条强制 checkpoint，与单次调用 20~25 条是两件事）
   - 交回格式：改了哪几处、改前改后、依据哪条拍板；遇"特定语言独有问题"必须附跨语言对照实测结果（无头切语言/截图自采），采不到就附申采清单交收口向人类补采，不得从环境项猜起
3. **并行跑**：主代理不插手单路内部施工，只做阻塞性问题的裁决。
4. **收口**：**单一会话**按文件清点越界写入 → 合并各 ledger 分片 → **亲跑一次全量 `verify_gate.py`** → 出改动摘要交用户。

**禁令必须写原文，不能只说「小心点」**：实证格式约束都会有漂移（同轮并行压测里有若干路没照「只回一行」执行，自己加了引号），语言类禁令不写死就会被踩。

**收口绝不采信子代理自检报告**：它们说「已过」不算过，只当线索。主代理必须以自己的引擎级校验结果为准向用户交差（实证：收口靠亲验查出施工会话都没发现的工具假绿缺陷）。

### 8.2 分工表与四条绝对禁令

| | 会话 A：工具层 | 会话 B：译文层 |
|---|---|---|
| 领地 | 技能库、tests、项目 docs 下的 json | `game\tl\<领地文件>` |
| 禁区 | 全部译文、台账三文件 | 技能库、tests、台账三文件、引擎校验 |
| 验收 | 只跑静态测试（不碰引擎） | 只跑静态测试；**lint/闸门留给收口** |
| 台账 | 写自己的 `_ledger_A.md` | 写自己的 `_ledger_B.md` |

1. **台账三文件（glossary / 存档点 / termdb）任何会话都不得直接改** —— 各写自己的 ledger，收口一次性合并。历史事故：双会话同时追加存档点，后写的读到旧版本 → 互相覆盖。
2. **引擎类校验（lint / `verify_gate.py` / 启动游戏）任何施工路都不许跑**，一律留给收口跑一次。
3. **同一 `.rpy` 文件不得两路同写**（语言可拆多路，但仅限已拍板口径写死的机械批）。
4. **共同事实源文件（如批次任务书）任何施工会话都不得修改** —— 发现规格有误先写进自己的 ledger，交收口统一改。

并行期间提醒用户不要手改共享台账（用户手动编辑与代理编辑叠加是第三类撞车源）。

---

## 9. 施工轮次纪律：三脚本预算制（2026-09-05 实证，治“一个文件来回写几十次”）

### 9.1 现象与根因

同一批三路并行修同一量级的活，脚本产出相差 **12 倍**：

| 路 | 脚本数 | 耗时 | 模式 |
|---|---|---|---|
| 日语（改 30 处） | **12** ＋6 份探测输出 | 38 分钟 | 边探边改：probe→fix→verify→发现新问题→probe2→fix2，且对**译文／代理文档／台账三个对象各来一轮**（ledgerprobe→ledgerfix→ledgercheck） |
| 繁中（改 6 处） | **1** | — | 一次批量应用 |
| 德语（改 32 处） | **1** | — | 一次批量应用 |

根因三个：①**探测没一次做全**就动手，改完才发现还要看别的；②**验证脚本自己判据错**（见 §7 第 13 条），把假 FAIL 当真缺陷又回头改；③**台账边做边写**，写完发现里面有错码点又回头修台账（三轮）。

### 9.2 三脚本预算制

**每个施工任务的脚本预算＝最多 3 个**，写进派工提示词：

1. **1 个探测脚本**：一次性输出**全部**需要的诊断信息（改动点当前文本与码点、周边上下文、禁用码点全扫、术语命中、结构指纹、越界基准）。**看完这个输出再动手，不许探测一点改一点。**
2. **1 个修复脚本**：把所有替换写成一个字典／列表一次跑完，**幂等**（已改过的不重复改）、自带备份、自带写后回读验码点。文档类改动用编辑工具直接做，**不写脚本**。
3. **1 个验证脚本**：一次跑完所有验证项（新形命中／旧形归零／禁用码点／标点一致性／越界／缩进／结构指纹），**落地前先对改前备份空跑一次**。

**台账最后一次性写**，写完走四步法：写完 → **自查扫描**（只读，按码点列出所有肉眼难辨标点与形近字命中行）→ 修不自洽处 → 跑闸。**自查必须跑在闸之前**：实证这么做只修 1 轮，上一轮没这道自查所以三轮返工。

实证效果：同一语言下一轮任务按本制度只用 **3 个脚本（上轮 12 个，压到 1/4），且验证覆盖面更广**（一次跑 9 大节 100 多项断言）。**省下来不是靠少做事，是靠消除“边探边改”。**

### 9.3 适用范围（超出则不适用，得写明）

- ✅ **适用**：已拍板、改动点已明确的**落地任务**（改什么全写死在指令里），探测目的只是取码点与核事实断言
- ⚠ **不适用**：**开放式审计任务**（自己发现问题）——发现问题的轮次无法预先收敛，3 个可能不够；这类任务改用“探测预算不限、但每轮探测必须输出本轮全部发现”的口径
- 派工时必须声明本任务属哪一类，代理超预算要在台账说明理由，**不得静默超**

### 9.4 其他减轮次手段

- **编辑工具的批量参数要用足**：`SearchReplace` 支持 `replacements` 数组，一次调用可改多处；绝不得一处一调用
- **整读文件不反复小窗口读**：一次读足（上千行也分大块读），禁止对同一文件反复读几十行
- **写入按批打包**：20~25 条译文一次写，严禁一条一调用；每 150-200 条强制落盘 checkpoint 一次防失败归零
- **主代理侧**：派工提示词里把事实源路径、已拍板口径、预期脚本数全部给齐，**不让子代理靠反复探测去猜契约**——探测轮次超支往往是派工信息不足的下游症状
