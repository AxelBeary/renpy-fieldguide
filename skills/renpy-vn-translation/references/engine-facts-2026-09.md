# 引擎机制与翻译管线事实（8.6.2 源码复核；8.5.3 一手实测）

> `SKILL.md` 原「2026-09-09 批增量」节的库房：A1 源码逐行 + A5 沙盒实测的引擎事实全文。**内容自 SKILL.md 原样迁入，逐字未改**；每条的失效条件在本文件内逐条标注。

- **触发条件**：排查「包了 `_()` 却没翻译」、空译文显示空白、要用 `translate` CLI 参数、auto_voice 配音跨语言复用、dialogue.tab 导出与回填、以及角色名收录口径裁决时；**统计翻译完成度、重跑 `translate` 重生成骨架、判断面文案能不能进骨架**这三类问题同样先读本文件 ⑧；**字体链、发布卫生、同名图像覆盖**读 ⑨。
- **适用范围**：源码事实与行号锚已于 2026-12-18 按 **Ren'Py 8.6.2.26112614** 重锚复核；标「8.5.3 沙盒实测 / A5」的条目仍是 8.5.3.26051504 历史实测、未在 8.6.2 重跑；跨版本未验证的一律带 ❓ 标注，不得外推；findings 原件在 `（未公开的内部台账）`。
- **失效条件**：Ren'Py 主版本升级后本文件全部结论自动降为 ⚠️存疑，须重跑 A1/A5 取证才能升回 ✅一手；带「存疑修订建议／待收口定稿」标记的条目在收口定稿后以定稿为准并回写本文件。｜ **复核到期**：绑 SDK 版本（8.6.2）——换版本立即复核，无版本绑定的按 180 天。

<!-- 改前 SKILL.md L198-231 原样切片，未作任何改写 -->
## 2026-09-09 批增量（A 队翻译机制并轨，逐条带证据）

> 来源：A1 源码级取证（8.5.3 SDK 逐行核对）+ A5 沙盒实测（Ren'Py 8.5.3.26051504 实跑）+ A2/A3 链路查证 + 实战项目勘查（某实战项目 / 某解谜项目）。只收一手实测/源码实锤；跨版本未验证的明确标注；findings 原件在 （未公开的内部台账） / a2a3 / a4 / a5-verdicts / projects-findings.md）。

### ① `_()` 可翻译字符串纪律（为什么会有「包了没翻译」）
- 生成期扫描**只认四种函数名 + 字符串字面量**：`_` / `__` / `___` / `_p`。`_(x)` 变量、字符串拼接、f-string 一律扫不到，**包了也白包**（不进 strings 表，[SDK:translation/scanstrings.py:33-41]）。
- 四种函数语义：`_`=纯标记，运行时零动作，翻译发生在显示期替换（[SDK:minstore.py:90-98]）；`__`=调用即翻译（字符串本身仍会入可翻译列表），角色名延迟翻译的实战写法 `Character(__("名字"),...)`（SB 九角色全用它）；`___`=翻译+按调用点局部变量插值；`_p`=多行段落折叠。
- 插值正确写法：键是**整串含占位符**——`"You scored [points] points!"` 的键含 `[points]`，译文原样保留占位符；动态值要翻译用转换旗标 `!t`：`"I'm feeling [mood!t]."`（mood 先经 `_()` 取译文，[SDK:substitutions.py:308-309]）。
- 同文多义必加 `{#...}` 上下文标签：生成期参与分键、显示期剥除重查（JP 实战：`_("{#musicname}拼图谜题")`）。
- **生成器收集行为随 SDK 版本变化**（SB 实战：同工程旧六语批与 8.5.3 重生成批的角色名收录差异并存，custom_strings 护栏注释为证）——每次 `translate` 生成后必须核对角色名/对话外字符串是否真收进去了，没收到就手写 custom_strings.rpy。

### ② 空译文行为（8.5.3 沙盒实测）
- 台词块与 strings 词条**空串译文都生效且不回退源文**：查找 key 存在时照显空白，key 不存在才回退原文（[SDK:translation/__init__.py:547-567]）。实测：say 块译文填 `""`，执行后台词真消失。排查「某句凭空空白」先查 tl 空串；`--empty` 空壳语言一旦被玩家启用即白屏。
- 跨版本行为 ❓ 未验证（只测了 8.5.3），本条不外推到其他引擎版本。

### ③ `translate` CLI 参数语义（A1 源码核对 + A5 实跑）
- `--empty`：台词块正文变 `e ""`、strings 的 new 变 `""`——产待译空壳（HANDBOOK 第 4 步在用）。
- `--strings-only`：跳过全部台词块，只写 strings——只刷 UI/菜单文案。
- `--common-only`：只把 common 来源字符串写进 common.rpy；**不影响台词部分**。
- `--count`：只统计不写盘。**陷阱：台词缺失计数不受 `--common-only` 影响**（该参数只过滤字符串扫描），两参数连用的台词数不是「common 台词数」。
- 优先级窗默认 (0,299]：script.rpy=5、options.rpy=10、gui.rpy=20、screens.rpy=30、其余游戏文件=100、common=50——默认窗收全部常规文案。

### ④ auto_voice 配音跨语言复用（A3 沙盒探针实测）
- 切语言后 auto_voice 收到的 `{id}` **不变**（两种语言实跑 tlid 逐字一致）——同一份音频按 tlid 命名一次即可，**无需按语言分套**；要按语言换配音才需 tl/<lang>/ 下同相对路径音频（loader 对 tl 前缀优先）。
- `{id}` 与翻译 ID 是同一个字符串：dialogue.tab 第 1 列 = tl 文件 translate 块标签 = `context().translate_identifier`。

### ⑤ dialogue.tab 与字符串的官方往返（A2 源码查证）
- dialogue.tab 是 6 列 TSV（Identifier / Character / Dialogue / Filename / Line Number / Ren'Py Script）；带语言参数导出则 Dialogue 列=译文（无翻译回退原文）、Filename/Line 指向 tl 文件；`--strings` 附加导出 `_()/__()/___()/_p()` 字符串。
- 它是**导出/报表工具，不产 tl**（引擎内无任何读 tab 代码）：**对白回填没有官方通道**，回 tl 只能人工或自研（用第 1 列 identifier 定位）；**字符串有官方往返**：`extract_strings` 导出 JSON → 原位改写 → `merge_strings` 灌回 tl。
- 对白表工具：`dialogue_tab_tool.py`（解析体检 + 回填对账，默认 dry-run、--apply 才写），**已提升进工具库** `tools/dialogue-tab/dialogue_tab_tool.py`（L1，主代理 2026-09-11 亲跑夹具全绿，见 `tools/manifest.json` 与 docs/research/32 收口注④）；当批原件留档 （未公开的内部台账） SHA256 相同）。

### ⑥ ⚠️ 存疑修订建议（不删旧结论，等收口对照后定稿）
- 旧口径「漏包角色名会整语缺失」（源自 11 号 MoonlitWorks 报告）**可能过于绝对**：8.5.3 显示期替换层会先查 strings 表（[SDK:substitutions.py:339-361]、[SDK:character.py:1468] sub() 默认 translate=True），JP 实战 16 个角色名全裸定义（`Character("冈格尔")` 无包裹）因各语 strings 表有词条而全语可译；且生成器是否自动收录角色名随 SDK 版本变化（SB 同工程两代并存）。
- **处置**：派工纪律暂不变——`__()` 包裹 + custom_strings 词条仍是保守双保险（SB 做法）；本条只登记新证据，收口时主代理与 11 号报告对照后再定稿。证据源：a1-findings、projects-findings 校验点 4。

### ⑦ L6 勘实下沉：翻译工程链补充（2026-09-16，源自能力地图附录 F，绑 8.5.3）

> 来源：L6 立项勘实批判「不单独建技能、下沉进本库房」；原正文在 `docs/facts/deep-customization-map.md` 附录 F，此处提炼成翻译技能就地可查的操作条目。全部绑 8.5.3，跨版本未验证带 ❓。

- **F1 补 · `--rot13` 验证翻译链路是否真生效**：`translate <lang> --rot13` 生成 ROT13 乱码译文——跑一遍若界面真变乱码，证明“原文→tl→显示期替换”整条链路通；不变则链路某处断（常是 `_()` 没包或 tl 没加载），比逐句核对快。（extract_strings/merge_strings 的 JSON 往返见本文件 ⑤。）[DOC:cli.html]
- **F7 · 8.5 本地化新开关（i18n 排版）**：RTL 默认启用（不再需 `config.rtl`）；`config.rtl="wrtl"`（弱 RTL：修阿语混排标点与纯 RTL 行）；`preferences.font_kerning` + `Preference("font kerning")` 把字距开关交给玩家（进无障碍菜单，中文排版也受益）；HarfBuzz 阿拉伯字形。⚠ 文档出处是 **changelog.html**（不是 preferences.html——该页对 kerning/wrtl 零命中，2026-09-16 核实订正）。
[DOC:changelog.html]、[DOC:text.html]
- **F8 · 翻译期可编程查询（省自研定位）**：`renpy.known_languages()`、`renpy.get_translation_info()`、`renpy.get_translation_identifier()`、`_`/`__`、`Language()`、`renpy.change_language()`；可翻译对象覆盖 dialogue/字符串/图片与文件（variant 图片）/样式。`get_translation_info()` 程序化回答“这条字符串来自哪个文件哪一行、属于哪个 label”——**tl 审计脚本可省掉自研定位**。
[DOC:translation.html]、[SDK:renpy/exports/__init__.py]
- **F9 · ❓ 译文块两个冷门操作（未钉死形态、挂账）**：在译文里把一句拆成多行、用 `pass` 删除原文行（让某条原文在某语言里彻底不出现）——源语一行、目标语要两段时的官方做法。⚠ 本轮只核到“页归属”，未能钉到可复现的语句形态，用前须实测。[DOC:translation.html]

### ⑧ 2026-10-02 回馈批：翻译骨架两种形态与「完成度」判据（一手 SDK 核对）

> 来源：《某在制项目》14 语骨架审计回馈（2026-10-01/02 两轮交叉辩论轮）＋本会话逐条回 SDK 源码核对。
> 落地件：`scripts/verify.py` v2（双通道＋逐字节==原文判据＋`--selftest`）、`vn-localization-audit/scripts/mech_scan.py` A 档扩面、回归样本见 `vn-localization-audit/tests/`（样本条数由跑批自己打印，不写进本文档）。
> 回馈里的实测数字（45,234 槽、434 文件全 PASS、316/89 条 old）是**该项目该时点**的观察值，只作背景不当阈值。全部绑 8.5.3，换版本需复测。

- **骨架默认是「预填」不是空白**：`translate <lang>` 不带 `--empty` 时 filter 就是 `null_filter`（[SDK:translation/generation.py:565]），say 通道写 `"    " + n.get_code(filter)`（[SDK:translation/generation.py:212]）、strings 通道把 filter 后的原文直接写进 `new`（[SDK:translation/generation.py:279-284]）——**每个槽位都被原样抄上源文**。
只有 `--empty` 才产空串骨架（`empty_filter`）。⇒ **完成度判据只能是「该槽译文是否仍等于源文」，不能是「是否为空」**。与 ② 不冲突：② 讲显示期查找（空串照显空白、不回退），本条讲生成期骨架形态。
- **官方 `translate <lang> --count` 也不是完成度判据**：`count_missing` 数的是「该 identifier 不在 `language_translates` 里」与「该 old 不在 `stl.translations` 里」（[SDK:translation/generation.py:451-489]），而 `add_string_translation → STL.add` 对 `new == old` 照收不误、无同文检查（[SDK:translation/__init__.py:534-545]）。
⇒ 预填骨架一旦生成，`--count` 永远报 0 缺失。要数「未译」只能自己按逐字节相等判，且必须同批报出豁免与缺口（`verify.py` 的 `exempt` / `coverage_gap` / `shape_gap_blocks`）——**「已译 N 条」只在缺口为 0 时才等于「全翻完」**。
- **同文不等于未译，三条机械豁免**：剥掉 `{…}`/`[…]` 后为空（纯演出标记）、整条不含字母（纯标点数字）、只含拉丁文种字母（码点 < U+0370；希腊及以东文种算另一档）。第三种无法区分「故意保留 SAVE」与「还没翻」，一律落豁免并显式计数，不静默计入「已译」。简↔繁、日↔汉等同文种路的判据**未定案**（回馈清单自己列为待验项）——`verify.py --same-script <lang>` 只把该类降级为存疑并报 WARN，不在文档里写死结论。
- **重跑 `translate` 是追加，不抹已填译文**（更正旧告诫的方向）：`write_translates` 对 `(identifier, language)` 已存在的块直接 `continue`（[SDK:translation/generation.py:179-186]），strings 侧对 `s.text in stl.translations` 的条目同样跳过（[SDK:translation/generation.py:257-260]），文件以 `"a"` 模式打开（[SDK:translation/generation.py:90-102]）。
⇒ 正规流程可以放心重生成；代价是**新增未译槽**，重生成后必须重跑未译统计。
- **提取器只认字面量（决定一条文案能不能被译）**：`STRING_RE` 要求 `_`/`__`/`___`/`_p` 后紧跟括号内的**字符串字面量**（可多段相邻字面量，`eval` 拼接）（[SDK:translation/scanstrings.py:33-41]、[SDK:translation/scanstrings.py:126-139]）。实测形态清单：`define x = _("文本")` 收／`_(some_dict.get(key))`（实参不是字面量）不收／裸字典字面量 `"文本"`（未包 `_()`）不收／字典值里包 `_("文本")` 收。
⇒ 界面文案「骨架里没有」多半是**没包 `_()`**，不是引擎不支持；正解按优先级：① 写成 `_("字面量")`；② `config.translate_additional_strings_callbacks` 回调把运行期字符串喂进扫描（[SDK:config.py:1567-1568]、[SDK:translation/scanstrings.py:183-188]）；③ 语句自带通道：菜单 caption 由 `Menu.get_translation_strings` 自动收录（[SDK:ast.py:1941-1947]），
自定义语句可实现 `get_translation_strings`（[SDK:ast.py:2442-2448]）；④ 兜底才手写 custom_strings.rpy（⑥ 既有纪律）。
- **一个 translate 块可含多条语句，按块判完成度会假绿**：`create_translate` 收到的 block 就是语句列表（[SDK:translation/__init__.py:337-388]），生成时先写完全部 `# 源注释`、再写全部译文行（[SDK:translation/generation.py:208-212]）⇒ 槽位单位必须是**语句**（1:1 配对），块级只判首句会把「首句已译、次句仍预填」整块放行（`extract.py` 因此新增 `code_lines` 字段供逐语句对账）。

### ⑨ 2026-10-02 本机引擎级实测复核（一手实跑）

> 工程：本机临时微工程（两句台词 ＋ 两个同名 image 声明；结论不依赖工程路径，脚本与存证
> 属一次性施工产物，按本仓纪律不落长期资产）。
> 引擎子命令一律用 SDK 内置解释器 `<RenPySDK>\lib\py3-windows-x86_64\python.exe <RenPySDK>\renpy.py <工程> <命令>`。
> ⚠ 2026-10-02 实机裁决把机制叙述修正过一次：**`renpy.exe` 其实吃 `lint` 子命令**，
> 坑在**输出捕获形态**——同一条命令用 PowerShell 的 `1> 文件` 重定向拿到 **0 字节**（退出码也取不到），
> 用 `2>&1 | Out-String` 或 `Start-Process -RedirectStandardOutput` 都能拿到 804 B 真报告；
> 内置解释器三种形态都稳 ⇒ 需要判读输出时固定走内置解释器，
> 别把 `renpy.exe` 的零输出读成「lint 通过」（技巧卡
> `engine--renpy-exe-不吃-lint-参数必须用内置-python-跑-renpy-py.md` 已同步修正标题叙述）。

- **⑧ 的预填结论本机复核成立**：`translate xx_XX` 生成的骨架 2/2 个 say 槽都是「译文行逐字节等于源注释」，**空串 0 条** ⇒ 旧「数空条」判据在本机同样恒假绿。✅ 一手实跑
- **官方 `--count` 不能当完成度判据，本机实测坐实**：同一状态下 `translate xx_XX --count` 输出
  `xx_XX: 0 missing dialogue translations, 0 missing string translations.`——报告零缺失，而骨架 100% 是源文副本。
  ⇒ 完成度只能自己按逐字节相等数（⑧ 的源码推导得到实跑印证）。✅ 一手实跑
- **重跑 `translate` 是追加，本机实测坐实**：把一句人工填成真译文后重跑 `translate xx_XX` ⇒ **已填译文仍在**；
  再往原文新增一句后重跑 ⇒ 旧译文仍在 **且新句进了骨架** ⇒ 正规重生成可放心用，代价是新增未译槽、必须重跑未译统计。
  ⚠ 回馈原文称需更正一条旧告诫（别重生成会覆盖译文）——**本仓技能文档查无此告诫**，那是回馈方项目侧的历史口径，不套用到本仓；本仓口径始终是「可以重生成，代价是新增未译槽」。✅ 一手实跑
- **注释不进编译产物，本机实测坐实**：`compile` 后 `script.rpyc` 字节里查不到源件中的标记串（同串在 `script.rpy` 中存在）
  ⇒ 「编译产物里没有」**不等于**「玩家拿到的东西里没有」；发布卫生必须另查**包内有没有 .rpy 源件**（回馈 P0-6，落点 `ship-gate`）。
  ✅ 一手实跑（rpyc 那一半）／❓ 未本机复现（「未声明 .rpa 时 .rpy 与 .rpyc 双份都进包」属回馈方实测值）
- **官方 lint 不报同名 image 声明**：两个文件各声明一次 `image dup test`（内容不同），`lint` 零报警、零提及；源码层
  `register_image()` 就是 `images[name] = d` 直接盖、无任何重复检查（[SDK:display/image.py:242-257]）
  ⇒ **旧镜像目录没清会静默盖掉新件，全部静态闸门看不见**（回馈 P0-8）。**但「谁生效」的方向与回馈原文相反**：
  dict 直接赋值 ⇒ **init 执行序里最后一条声明生效**（同 priority 内按文件名字序），不是「字典序第一个」。
  ✅ lint 不报为实跑／❓ 谁胜出未实机钉死（定案须回读 `renpy.get_registered_image()`），**不得当配方照抄**。
- **字体链三条硬约束（源码逐字核到，回馈 P0-5 属实）**：
  ① `FontGroup.add()` 开头即 `if font in renpy.config.font_name_map: raise Exception("FontGroup do not accept font aliases.")`
  ⇒ **链里只能写路径、写别名直接抛异常**（[SDK:text/font.py:877-878]）；
  ② `segment()` 在字符未映射且无默认字体时 `raise Exception("Character U+XXXX not found in FontGroup")`
  ⇒ **不给默认字体是崩溃，不是豆腐块**（[SDK:text/font.py:976-982]）；
  ③ `add()` 用 `if i not in self.map` 且官方注释「first call takes precedence」（[SDK:text/font.py:870-871]、[SDK:text/font.py:903-905]）
  ⇒ **先声明者赢 ⇒ 窄文种区间必须在前、全段兜底在后**。✅ 一手源码
  同口径旁证：lint 对链里的字体只当**文件路径**去 `fonts/` 目录查（[SDK:lint.py:718-724]）。
  「单字体通吃多语已被判死」属回馈方语料实测（943 字体／15 语），本仓未复现该语料 ⇒ 记为 **⚠️ 存疑·他项目实测**，
  可复用的只有方法：拿 `font_coverage.py` 逐语出数，再决定要不要上字体链。
- **`gui.*_font` 变量法 vs `translate <lang> style` 块：结论本仓已一手实测裁定，机理叙述另附**。
  ✅ 操作口径（2026-09-09 沙盒 A5 双派对照，见 `references/workflow-steps.md` ⑥）：`translate <lang> python:` 里改 `gui.*_font` 确实执行、变量也确实变了，但样式属性在 init 期已求值固化⇒ 渲染仍旧字体；同款对照 `translate <lang> style <样式>: font ...` 生效 ⇒ 语言级字体覆盖只能用后者。回馈把它列为「源码层看似通、待实机定案」属未做该实测的推断，**不改变本仓结论**。
  机理层补充（源码可读，尚不实机推广）：语言切换时引擎先把 `gui.*` 重置回
  `gui._defaults`、再 `_apply_rebuild()`，**然后才**跑各语言的 python／style 块（[SDK:translation/__init__.py:787-809]）
  ——即变量写入发生在 rebuild 之后，差的正是「还要不要再重建一次样式」。
  ⇒ 用法边界：本仓结论绑 8.5.3 实测；换版本或换样式家族复用前，先用 `renpy-visual-scan` 截图或运行期回读样式属性复验一次（这一步尚未做，标 ❓）。

### ⑩ 2026-12-18 升级 8.6.2 复核注
- 8.6.0/8.6.2 与翻译相关的新增：scry 计入翻译；`extend` 让 `renpy.last_say()` 返回扩展后的整段文本；`{w}` 之后与 `extend` 里的超链接只能在显示后点击；新增 `!f` 插值旗标（走 `config.say_menu_text_filter`）与 `config.use_menu_text_filter`；测试文本选择器现在匹配界面译文，或 `raw` 原文。[DOC:changelog.html]
- 行号锚已重锚，源码事实按 8.6.2 复核；`references/text-wrap-font-fallback.md` 的系统字体/逗号回退结论已按 8.6.2 重写（8.6.2 起该回退不存在）。
