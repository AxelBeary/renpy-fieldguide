# 统一入口 audit_all.py 全文（步序、退出码、登记册消费与闸门补强）

> `SKILL.md`「统一入口」节的库房：门牌该节只留节标题路由与何时必跑，被外迁的硬约束一行版原文在 `audit-shelf-rules.md`，本文件存默认只读口径、用法代码块、退出码、两层输出、固定步序，以及已裁登记册消费与机械闸门补强两节的全文。**内容自 SKILL.md 原样迁入，逐字未改。**

- **触发条件**：要跑一轮全量机械审计、要给派工附页出数据表、要判断某个 SKIP/WARN/ADJUDICATED 的含义、要新增或改动闸门脚本、或要给某条旧发现登记「已裁」时。
- **适用范围**：本技能 `scripts/audit_all.py` 及其调用的姊妹技能闸门（termdb / mech_scan / mech_lang / punct_guard / font_coverage / content_match / halluc_latin / script_purity / wiring_check / run_regression / verify_gate）；跨项目通用，路径全参数化或自动探测，探测不到即 SKIP 并给原因，不含项目硬编码。
- **失效条件**：参数、步序与退出码以 `audit_all.py --help` 与源码为准，本文件与实物不一致时以实物为准并回写；`halluc_latin` 的「严格限 th_TH 与 ko_KR」与「M31 不落地」为用户裁决，改判须同步本文件；已裁登记册的窄键口径随 `block_exemptions.json` 结构变化。｜ **复核到期**：脚本每次改动后立即复核，其余 180 天。

<!-- 改前 SKILL.md L164-214 原样切片，未作任何改写 -->
`scripts/audit_all.py` 把在用的机械闸门链收敛成**一条命令跑完、只产一份紧凑汇总**，专治「派工协议 v2」点名的往返成本：过去一轮全审计要分别调 7-8 个闸门脚本（每个一次 Bash 往返 + 一次输出读），现在**1 次 Bash + 1 次读 SUMMARY** 即可。它只做编排与调用，**零语言知识、零项目硬编码**（`__file__` 自定位姊妹技能工具，项目/术语库/白名单/块豁免路径全参数化或自动探测，探测不到则该步 SKIP 并给原因）。

**默认纯只读**（对齐上方「发现/执行分离 M22」与「写入权单点收敛」）：
- 只调各闸门的只读口径（termdb check / mech_scan / mech_lang / punct_guard **scan** / font_coverage / content_match / halluc_latin / wiring_check / run_regression）；
- 两个写动作默认关闭并计数 SKIP：`gen_whitelist`（重写 whitelist.json/badforms.json，落点强制项目本地 --out-dir）挂在 `--allow-write` 后；`verify_gate`（删 .rpyc、重编译进 game/、启动游戏）挂在**更强的** `--allow-game-write` 后，开启时高亮警示——**写 game\ 的步骤与写盘步骤同级门控，绝不默认跑**；
- `punct_guard` 只接 `scan` 与 `--selftest`，**从不接 `fix --apply`**（那是写盘动作，属修复批，须另挂显式写开关，命名沿用 punct_guard 的 `--backup/--audit/--keep/--no-tmp/--safewrite-dir`，不另起一套）。

用法（占位符先解析成真实路径再执行，见「注意事项」末条）：

```powershell
# 只读全闸门（挂起语言用 --skip-langs 排除）
python <技能目录>/scripts/audit_all.py --project <项目根> --skip-langs <挂起语CSV> `
    --codepoints U+FF1F,U+FF01,U+00A0,U+202F --exempt-string 简体中文 --out-dir <报告目录>
# 只跑指定步 / 排除指定步
python <技能目录>/scripts/audit_all.py --project <项目根> --only termdb_check,mech_scan
# 自检：证明各步在坏样本上真能报错（零命中前必跑，样本落 --selftest-dir，绝不进 game\）
python <技能目录>/scripts/audit_all.py --selftest
```

**退出码**：0＝全 PASS/合法 SKIP 且 preflight 自检通过；1＝有 FAIL；2＝配置错误（项目/tl 找不到、无语言、必需路径探测不到）；3＝**preflight 自检失败**（某闸门证明不了自己能命中，其「零命中」结论不可信，先修闸门再信任何 clean 结果）。

**两层输出**：`SUMMARY.txt`（纯 ASCII、几十行、每步 PASS/FAIL/SKIP + 关键计数 + 原因 + 覆盖语言，代理只读这一个）＋ 每步一份 detail 原始输出落盘（代理不读）；另有 `SUMMARY.json` 机读版供交叉核对。**汇总不嵌大段原文**，要看点位再翻对应 detail。

**步序固定**（脏数据上得出的结论不可信，故按依赖排）：preflight 自检 → termdb 数据层 → gen_whitelist（写门控）→ mech_scan（S3/S4）→ mech_lang（S1-S4）→ punct_guard scan → script_purity（X4 区块白名单，报告级 WARN）→ font_coverage → content_match → halluc_latin（M23 咨询级）→ wiring_check（M20 咨询级）→ run_regression →
verify_gate（game 写门控）。单步 FAIL 默认不吞后续（跑完再汇总），`--fail-fast` 反之。
mech_scan 与 mech_lang 有 S3/S4 重叠但按上方文档要求**合跑**，计数分列、绝不合并去重。

### 已裁登记册消费 + 质量增强（2026-09-08 施工批 G 加法增补，跨项目通用）

> 只补 audit_all 用法，不改上方批 3 纪律段与任何闸门脚本。治理痛点：既有已裁事项（如片尾制作名单/致谢块的中英文署名专名与 `{font}` 标签、引擎自带开发词条的箭头缺字形）此前没有任何自动豁免机制，每轮巡检都重新报 FAIL 形成噪音（噪音＝每轮都要花往返重新确认「这是旧账」）。**不跳过整个 about/文件**（粗口径、覆盖不全、且有「整体跳过某文件导致真违规永久漏检」的踩坑先例），改为**窄键已裁登记**。

- **已裁登记册（窄键、自失效）**：登记册默认取 `block_exemptions.json` 的 sibling `adjudicated` 对象（`--adjudicated <file>` 可覆盖为独立文件）。键必须窄——`mech_scan`＝语言＋文件＋`translate` 块 id＋精确串；`font_coverage`＝语言＋文件＋码点。**严禁按整屏/整文件粗口径登记。**每条必带 `reason`／`ruled_at`／`source`／`invalidate_when`。
消费者就是 audit_all.py 本身（命中记 **ADJUDICATED**、计数、⛔ 不计入 FAIL、⛔ 不驱动 exit 1）——绝不允许造出第二个「定义了却没人接线」的半接线事实源。
- **窄键真自失效（本方案灵魂）**：键内嵌块内容（精确串/码点），块一旦改动键即失配 → 该项自动重新以 FAIL 冒出，天然治「豁免只进不出」，省掉人工定期回抽的往返（规范出处见 `vn-termdb` 技能「豁免出口纪律」节）。**登记册不存在/读不到时按 0 条已裁处理、如实报，不崩溃**（跨项目健壮性）。
- **底层闸门保持诚实**：`mech_scan`／`font_coverage` 等照扫照报全部发现，**叠加只在入口层做**，检测覆盖面一点不减；单跑某闸门看到的仍是原始真相。汇总里 `A_untranslated`/`B_cjk_residue`/`total_missing_glyphs` 等原始计数照常给，另叠加 `adjudicated=N` 与 `new=M`。
- **font_coverage 降为 warning 级**（对齐 2026-09-03「字体覆盖做成告警、不做硬闸门」拍板）：数字照报、明细照落、计数照给，但状态记 **WARN**、⛔ 不计失败、⛔ 不驱动退出码；仅工具/配置真错（rc=2）与双路互证 DIFF 才判 FAIL。⚠ 不得因此少扫任何一项、丢明细，或把其他步骤的 FAIL 一并降级。
- **内置双路互证**：关键数字（mech 发现总数、缺字形数、块对账数、已裁计数）由**两条独立方法**各算一次（如汇总行 vs 逐条枚举、文本计数 vs `--json` 计数、发现→登记 vs 登记→发现），汇总标 `MATCH`/`DIFF`；**出现 DIFF 即判该步不可信并按 FAIL 处理**，绝不静默取其一。
- **与上次运行的差异对比**：默认读 `--out-dir` 内既有 `SUMMARY.json`（或 `--baseline <file>`）做基线，输出「新增/消失/数值变化」或「NO CHANGE」，让代理一次调用就看出回归；首次运行无基线时如实标注。
- **覆盖面自证**：汇总给 `coverage` 行——本次实扫多少文件/多少行/多少语言、跳过事件数与逐条 SKIP 原因，杜绝「全绿因为没扫到」。
- **明细全量落盘保留**，汇总只压代理需读的体积；新增开关 `--adjudicated`／`--baseline` 均默认走自动探测，不写死任何项目路径。
- **halluc_latin 接入同一登记册（2026-09-08 施工批 J 加法增补，跨项目通用）**：M23 幻觉拉丁串闸门此前设计上**不消费**已裁登记册，导致制作名单块里中文人名的拼音音译（如 th_TH `screens.rpy` 的 Dang／Guang／Xiaogou／Lang／Ciqiong／Dakui／Qushu）、ko_KR 同块 UI 键名 `Space`、ko_KR `common.rpy` 引擎许可证声明缩写 `LGPL` 等**良性候选每轮以 WARN 复现**（正是批 G 治理的噪音形态：每轮都要花往返重新确认「这是旧账」）。
裁决＝接上**既有窄键口径、复用同一个 `load_adjudicated` 加载器与同一份 `block_exemptions.json` 的 `adjudicated` 对象**（⛔ 不新写加载器、⛔ 不建第二份登记册），新增类别 `halluc_latin`，键＝语言＋文件基名＋`translate` 块 id＋`token`（token 承担「精确串」角色，块一改即失配自失效）。
**底层 `halluc_latin.py` 保持诚实**：照扫照报全部原始候选、detail/JSON 明细逐条保留、判据与检测面一点不改也不收窄；**叠加只在入口层做**——命中登记册的候选记 **ADJUDICATED** 并计数、⛔ 不计失败、⛔ 不驱动退出码、不再以 WARN 噪音复现。🔴 **绝不自动豁免未登记项**：新出现的候选照常报 WARN（待人工确认），闸门「从不自动豁免」的设计完整保留。
汇总 `adjudicated=N` 行的 `entries` 增列 `halluc=K`，`new=M` 含未登记候选；双路互证相应新增 `halluc_latin.adjudicated`（发现→登记 vs 登记→发现）一项，DIFF 即判该步不可信并按 FAIL 处理。

### 机械闸门补强（2026-09-08 施工批 H 增补，跨项目通用）

> 只加只读闸门与计数，不改任何事实源数据、不改上方批 F/G 纪律。所有新闸门一律「先自证能命中（`--selftest`）再采信其零命中」，且默认纯只读、只报不改。

- **mech_scan 增两档**：`F 重复old`＝同一语言内 old 行跨文件重复登记（M4b，预防性——同语内重复登记会让引擎抛 already exists、启动即崩）；`G 插值保真`＝old/new 对与对话块源注释的**插值 token 多重集不相等**（M19，自研，⛔ 未抄任何 AGPL 原文）。G 判据是多重集相等（**允许译文调整插值顺序**），🔴 **绝不把「译文以插值占位开头」当异常**（那是假阳性发生器，`game/tl` 有大量合法形态正是如此）。两档均**只报不改**，缺样本时 F/G=0 属预防性正常。
- **halluc_latin（M23，咨询级）**：幻觉拉丁串检测，🔴 **严格限 th_TH 与 ko_KR**，判据**不以某文字系统为中心**（不用「有没有 CJK」这类思路，MTool 同族病灶已实证会误杀非 CJK 语种）；剥 `{font=}`/插值标签后再比源宇宙＋白名单，产出标「待人工确认」。命中记 **WARN**（咨询级），⛔ 从不自动豁免——命中若落在已裁块内属**用户裁决事项**。
- **wiring_check（M20，咨询级）**：对账事实源里「定义了但无消费者」的字段（半接线登记册），⚠️ **只报不删、不自动改字段**。接线判定**必须**逐字段按"有无真实消费者读取"（同文件内从 JSON 登记册数据流可达的下标／`.get` 读取才算，别处的同名字典键不算）；表里声明了却读不到的 consumer **必须**打 `[MISSING CONSUMER]` 并 rc=2，audit_all 据此判 **FAIL**（不再静默剔除后假绿）。字段命中记 **WARN**，接线或删字段是用户裁决。
- **consistency（档案接线级）**：`scripts/consistency_check.py` 校验每席的指针集（common／族核心／圈层语域／本语标点模板）并核对 shared 正文锚；旧内嵌布局才逐字比对公共块；
  langs **必须**从 `<项目>/game/tl/*` 实目录推导（缺该目录即 `[FATAL]` 拒绝，不给 `--project/--tl` 时才用硬编码 fallback 且**必须**打 `[FALLBACK]` 点名）；agents 目录**必须**按档案实际所在位置解析，全部落空就打印尝试过的每一条路径并非 0，**绝不**拿不存在的路径当默认值。
- **content_match [疑似注释行污染] 档（2026-09-29 转正）**：对未配对块引文与漏译原文做字符级近邻（相似度>=0.8、长度差<=8，码点严格不归一）判定，命中计入 `contam` 并驱动 FAIL，同时消除配对的假漏译/幽灵块；0 条也打印（永不静默）。⚠ 亲译本导演节拍（块级拆合挪）与三引号多段拼接形样本**不归本档**（相似度不达标），其所在的 [幽灵块] 属项目基线正常量，逐条申报前先对照项目台账。
- **content_match 目录形态自动探测（M27）**：不再硬编码 `scripts/` 子目录；按 nested→flat→递归 walk 探测章节文件，探测不到就 **SKIP 并计数给原因**（`cm_skip_events`），🔴 不得静默整块漏检。
- **M10 保护行清单接线**：`AGENTS/docs/renpy_protected_lines.json` 收敛散在六处的「哪些行不该动」口径（含 voice/play/queue/stop 与 style/transform 参数行）；**真消费者＝`mech_lang.py --protected-lines`**（构建跳过判定＋按类型计数被跳过的保护行）。🔴 清单与消费者**同批落地**，缺文件时回退内置 NON_SAY（跨项目复用），绝不造半接线事实源。
- **M11 跳过必计数 / M26 注释噪声比**：领地内脚本的静默 `continue` 全部补计数与原因（mech_lang `skips`、content_match `SKIP`、font_coverage `[SKIP-M11]`），汇总可见。M26 噪声比是**信息项非闸门**（量化「被跳过的非渲染行里有多少非 ASCII」＝若继承不跳过习惯会产生的假缺字噪声），⚠️ 治的是「静默跳过导致永久漏检」不是删注释；**基线容忍注释行增加**（M4a 丙路给 `custom_strings.rpy` 补护栏注释只让计数上升，绝不判 FAIL/WARN）。
- **M31（偶数成对裸引号）先量后判→只登记不落地**：活动六语实测偶数成对候选＝0、奇数＝0；纯计数无法区分合法嵌套引号与语义错位，落地闸门只会造误报源，故**不落地**（宁可不做）。


### script_purity 步（2026-10-16 技能施工批新增，X4 区块白名单）

- **判据**：剥离 `{tag}`／`[slot]`／登记专名（`--terms`，吃 whitelist.json 或纯文本词表）后逐字符查 Unicode 区块，不在该语 allowed 清单＝违规；白名单配置在 `scripts/blocks_config.json`（现 24 语，与身份库阵容一致；真新增语言时才加 `languages` 条目并逐语核对 allowed 区块，不是机械复制）。
- **报告级硬口径**：违规一律记 **WARN**（⛔ 不计失败、⛔ 不驱动退出码、⛔ 不许自动改写）；任何语不许静默跳过——白名单外的语向照入报告（`configured=false`，计数不清零）。
- **金丝雀自证**：每轮先跑 `script_purity.py --selftest`（canary.py inject/verify/strip 三函数）：夹具暗埋 2 条已知泄漏行，扫描必须全抓，抓不到判本轮作废（步记 **FAIL**）；出报告前金丝雀内容剥离。本批只在 script_purity 上自证，扩展到全部步骤属后续登记。
- **E3 教训入档**：泄漏的异文字母在真实字体里**正常显示**（不是方块），危害模式＝"整段俄文混过去不被人眼察觉"，故此步是唯一确定性铁栅栏，禁止因"看着没红"而省略。


## 追加：`--out-dir` 必填、`lang_coverage` 恒定步、`consistency` 步的修法、`<SK>` 占位（2026-10-06 现读源码；G3/G5/G8/C4 落地）

### D1 `--out-dir` 现在是**必填**（旧口径作废）

- 缺参数 → 打 `[MISSING]` 并 **rc=2**；指进技能目录（全机共享）→ 打 `[POLLUTION]` 并 **rc=2**；**两条都在建目录之前拦住，本轮零写盘**。
- ⚠ 旧版"不给就静默写 `<cwd>/_audit_out`、rc 不变、无落点校验"的说法**作废**——那条路径还会把上一轮的 `SUMMARY.json` 当基线自我参照。
- `--out-dir` 一律指到**项目内**，例：`<项目>/AGENTS/artifacts/audit`。审计产物落技能目录＝跨项目污染，与 `gen_whitelist` 的 `[POLLUTION]` 同一红线。
- 退出码：`0` 已执行步全 PASS 或合法 SKIP ＋ pre-flight selftest OK｜`1` 至少一步 FAIL｜`2` 用法/配置错（项目或 tl 目录不在、无语种、上面两条 `--out-dir` 情形）｜`3` pre-flight selftest 失败＝**闸门自证不了能命中，本轮所有"零命中"都不可信**，先修闸门再谈结论。

### D2 `lang_coverage` 是恒定步，`--only` 摘不掉

`UNBYPASSABLE = ("lang_coverage",)`。`--only` 只收窄报告、不摘闸门：被 `--only` 排除时它仍照跑并打印"runs anyway: it is an UNBYPASSABLE gate"。要有意排除只有一条路——`--skip lang_coverage`，那会在 SUMMARY 留下一行诚实的 `SKIP`＋reason（**这条 SKIP 必须在项目台账登记理由**，否则下一轮没人知道为什么覆盖判定没跑）。
`gen_whitelist` 以 `[MISSING]`/`[POLLUTION]` 口径拒绝（rc=3）或崩溃（rc=4）时，这一步都记 **FAIL**，**不许读成通过**。
新增一门语言时，恒定步**不能替代**独立单跑 `gen_whitelist --scan`（裁决行里没有逐语命中清单，且默认 `--allow-write` 关着 → `mech_lang` 吃的是上一轮名单）；理由与命令见 `renpy-vn-translation/references/first-run.md` §4。

### D3 `consistency` 步 FAIL 的修法（三类发现，都不是"跳过它"）

五类发现逐字：`DRIFT`（旧内嵌布局下公共块漂移）／`MISSING FILE`（缺两席档案之一）／`MISSING POINTER`（档案缺 shared／标点模板指针，或 shared 正文锚被删、标点模板实体缺失）／`MIXED`（同族指针档与内嵌档并存）／`NO PROFILE`（项目 `game/tl` 有该语、身份库没有对应席）。rc：`0` 全绿｜`1` 有漂移/缺失/比对不成立/路径不可用｜`2` 用法错。

1. **先核 agents 目录解析到哪了**。未给 `--agents` 时按候选顺序探测“真正放着**整份** `vn-review-*.md` 的那一个”，全部落空 → `[FATAL]` 逐条打印尝试过的路径并 rc=1（**不会**静默改用不存在的默认目录）。
   2026-10-21 起候选首位＝可移植整夹 `~/.agents/agent-profile/translate/identities/review`；其余兜底为 `<技能库根>/../agents` → `~/.agents/agents`（已归档）；旧宿主目录 `~/.qoder-cn/agents` 已从候选移除（宿主退役，只剩存根）。⚠️ 注册根现在只放**薄指针存根**（正文不在此），`has_profiles()` 会读文件头识别存根标记并跳过它——所以“目录里有 `vn-review-*.md`”不再等于“有档案”。
2. **显式注入**：`--agents <放着 vn-review-*.md 的目录>`（或整链 `audit_all.py ... --agents <目录>`）。
3. **`NO PROFILE`／`MISSING FILE` 的修法＝补档案**：为该语补 `<PROFILE_ROOT>/identities/review/vn-review-<短码>.md` ＋ `<PROFILE_ROOT>/identities/translate/vn-translate-<短码>.md`，身份档只留指针；公共块正文在 `shared/`（旧内嵌布局才有 `DRIFT`）。
   **档案正身的唯一权威现在＝可移植整夹** `~/.agents/agent-profile/translate/identities/{review,translate}/`（仓库镜像 `agents/agent-profile/translate/`）；公共块在同夹 `shared/`。旧 `agents/_shared/` 与扁平 `agents/vn-*.md` 已退役。施工会话**不得**直接改仓库镜像，也不得往注册根塞整份正文（那里只放存根）。
4. **`--skip consistency` 的代价**：跳过＝这一轮没有任何东西保证子代理档案与事实源同步（档案是派工提示词的来源，漂移会直接进译文口径）。只有在"本轮不动档案、且已登记挂起理由"时才允许跳，并**必须在项目台账留一行**（谁、何时、为什么）。
5. `langs` 口径：给了 `--project`/`--tl` 就从 `game/tl/*` 实目录推导（`tl` 不在或为空 → `[FATAL]` rc=1，**绝不**静默改用硬编码表）；两者都没给才用 `FALLBACK_LANGS` 并打印 `[FALLBACK]` 点名——**看到 `[FALLBACK]` 就说明这次没按项目实语种核**。

### D4 SUMMARY 的 `next:` 行带字面 `<SK>`，照抄前必须替换

`SUMMARY.txt`/`detail_*.txt` 里的建议命令写成 `python <SK>/vn-termdb/scripts/termdb_init.py init …` 这类**占位符**形态（技能库为可移植故意不写盘符）。照抄前先按 `renpy-vn-translation/references/first-run.md` §0 把 `<SK>` 换成实际技能库根，否则会先吃一个与项目质量无关的"文件不存在"。
同一份 SUMMARY 里还有几行**必须读成"没跑成"而不是"跑绿"**：`whitelist=no[MISSING]`（项目本地缺名单，探针**绝不**回退技能目录里的旧名单——那是他项目残留）；`SKIP` 行（写动作默认关：`gen_whitelist` 挂 `--allow-write`、`verify_gate` 挂更强的 `--allow-game-write`）；`coverage` 行（实扫文件/行/语言数，用来堵"全绿因为没扫到"）。

