# 闸门回归测试（档一：静态闸门坏样本集）

建成：2026-09-03（用户拍板"做档一"）。
起因：外部研究建议书指出全部工作流资产里 **0 个测试样本**，而各闸门的边界逻辑全是真实事故堆出来的——改一处就可能崩一片，且没人会发现。

## 这是什么

一套"已知含各类陷阱的坏 tl 样本"+ 一个跑批器。每次改动闸门脚本 / 技能纪律 / 子代理定义后跑一遍，确认**每个已知陷阱仍被逮住**，同时确认**干净样本仍不被误伤**。

只覆盖**静态闸门**（纯文本扫描，秒级跑完，不启动引擎）。引擎级闸门（`verify_gate.py` 的清缓存真重编译、孤儿 rpyc 探测、lint 空输出判失败）不在本套范围内，理由见文末「档二为什么不做」。

## 怎么跑

```
python make_fixtures.py --clean     # 生成/重建样本（产物完全由 cases.py 决定）
python make_fixtures.py --fonts-only # 只补齐缺失的合成字体（不重建其他样本文件）
python run_regression.py            # 跑批断言，退出码 0=全符合预期，1=有闸门退化，2=未跑成
python run_regression.py --case F3  # 只跑某一组
python run_regression.py --verbose  # FAIL 时打印完整闸门输出
```

`make_fixtures.py` 可重复执行，`fixtures/` 内文件一律**不要手工编辑**（下次重建就没了）；要改样本改 `cases.py`。

### 干净克隆后缺字体怎么办（自动补齐，不把二进制入库）

合成字体 `.ttf` 是二进制，`.gitignore` 已排除，**不入 git**。从干净克隆直接跑 `python run_regression.py` 时，跑批器会先检查所选样本缺哪些 `.ttf`，用 `make_fixtures.build_font`（fontTools）现造补齐，再照常跑闸门；样本目录本身没生成时仍然只报 SKIP，不会凭空造样本。

- 只需要补齐字体：`python make_fixtures.py --fonts-only`。
- 本机没装 fontTools：`run_regression.py` 与 `make_fixtures.py` 会明确报「缺少 fontTools，无法生成 N 个合成字体」并以**退出码 2** 结束（未跑成，区别于闸门退化 FAIL 的退出码 1）；先 `pip install fonttools` 再跑。
- 生成的字体只含 `cases.py` 指定的码点（空轮廓最小 TTF，约 2–3 KB/个），不引入真实字体或私有名称。

## 三个文件的职责

| 文件 | 职责 |
|---|---|
| `cases.py` | **单一事实源**：样本内容 + 目标闸门 + 期望结果 + 陷阱来源。生成器和跑批器都只读它，杜绝"样本与期望漂移" |
| `make_fixtures.py` | 按 cases.py 生成 `fixtures/`，含用 fontTools 现造的最小合成字体（数 KB/个）；`--fonts-only` 只补缺失字体 |
| `run_regression.py` | 先补齐缺失的合成字体，再按 cases.py 调闸门并断言；跨技能定位脚本（`../../renpy-vn-translation/scripts/` 与 `../scripts/`） |

样本自带合成字体（`.ttf` 不入库，缺了自动现造），不依赖任何项目的真实字体，整套目录可原样拷到别的机器/项目复用。

## 样本清单

> **本文件一律不写用例总数与每组条数**——这类数字必然过期（同一份文档里的用例数出现过 39→44→55 三次漂移）。跑批时 `run_regression.py` 会打印本轮实际样本数，那才是分母；要核对覆盖面议直接读 `cases.py`（单一事实源）。

### A. 字体覆盖闸门 `font_coverage.py`

| ID | 埋的陷阱 | 来源 |
|---|---|---|
| F1_fullwidth_punct | 全角问号 U+FF1F 在无该字形的字体里 → 空心方块 | **真实事故**：泰语版已发行，神秘角色名牌三章 7 行显示方块（2026-09-03 修复） |
| F2_thaic90_guard | `language=thaic90` 重编码通路 → 护栏必须 BLOCKED 拒判 | **真实教训**：泰文方块案四轮试错；引擎 `text/extras.py` 会重编码到私有区 U+F700+ |
| F3_inline_font_no_falsepos | 内联 `{font=}` 段必须按段内字体检，否则假阳性一片 | **真实边界**：本项目制作名单中文名靠内联标签走中文字体；不解析会误报 ko 13 / th 48 |
| F4_nonrendered_excluded | `#` 注释行与 `old` 行不渲染，不许计入 | **真实边界**：外部报告的假阳性数字就栽在这个口径上 |
| F5_font_file_missing | 字体文件缺失必须 BLOCKED，不许静默 PASS | 工程边界：漏打包/改名时"0 缺字"是假绿 |
| F6_style_fonts_override | 语言级 `style_fonts.rpy` 覆盖后必须按覆盖字体判 | 真实结构：本项目 ko/th 就是这种 |

### B. 完整性校验 `verify.py`

| ID | 埋的陷阱 | 来源 |
|---|---|---|
| V1_empty_translation | 空译文 | 真实事故：空≠未翻译，引擎注册成空白字符串不回退原文 |
| V2_placeholder_mismatch | `{p}` 占位符数量不符 | 真实事故：断行/等待时序错乱 |
| V3_unescaped_quote | **奇数个**裸引号 | 真实事故（2026-08-25，67 处）：单跑 lint 全漏检，用户实机启动才炸 |
| V4_clean | 干净样本（含已转义引号、三引号多行诗句） | 防过度报警 |
| V5_pass_block | `pass` 静默块 | 真实边界（2026-08-24 修复）：早期解析器会崩。本项目 pass 块为 0，跨项目会遇到 |
| V6_prefill_say | **译文逐字节==原文（预填骨架）** | 2026-10-02 回馈 P0-1：`translate` 默认把每槽预填成源文，旧判据只认空串 ⇒ 实测 45,234 槽全预填、434 次调用全 PASS（假绿复现件） |
| V7_second_stmt_prefill | 一个块内两条语句、次句仍预填 | 回馈 P1-4：`create_translate` 的 block 是语句列表，旧版按块只判首句 ⇒ 整块被放行 |
| V8_prefill_strings | 只含 strings 块的文件（`common.rpy`） | 回馈 P0-2：旧版 `if e['kind'] != 'block': continue` 把界面词整条通道丢在射程外（实测 de_DE/common.rpy 报 0 blocks/PASS，实有 316 条 old） |
| V10_trailing_note_shape | 块内**尾随注释**顶掉语句配对 → 次句预填被吞、分母被缩成 1（**2026-10-02 反方格1 证伪件**，旧版实跑报 PASS） |
| V11_missing_line_unverified | 源注释两句只给一行译文（真形变）→ 必须记 `unverified` 并 FAIL；不得靠缩分母把 `coverage_gap` 装成 0 |
| V9_latin_same_exempt | 拉丁同文与纯标记同文必须落豁免、不判未译 | 防过度报警；同时钉死「豁免必须显式计数」——否则「未译 0」会被读成「全翻完」 |
| V15_strings_tail_quote | **strings 通道尾注含引号 ⇒ 真未译报 PASS**（反方格3 硬伤件） | 一条判据只修 say 不修 strings 等于没修；mech_scan 对同一份判对 ⇒ 收口必须两把都跑 |
| V16_extend_line_no_falsepos | `extend` 行使译文行多于源注释 ⇒ 不得误报形变 | 反方格3 假阳件；只有源侧多出的才记 unverified |
| V17_context_tag_not_placeholder | `{#语境标签}` 两侧不一致不得算占位符病 | 反方格3 假阳件（引擎查串前就剥除该标签） |

### C. 机械预扫 `mech_scan.py`

| ID | 埋的陷阱 |
|---|---|
| M1_new_empty | A 项：`new ""` 空译文 |
| M2_new_equals_old_cjk | A 项：new 与 old 相同且含汉字（整批漏翻指纹） |
| M7_dialogue_prefill | A 项·对话通道：对话译文行 == 源注释（2026-10-02 回馈 P0-1，旧版对话行只做插值检查） |
| M8_prefill_noncjk | A 项·判据覆盖面：非拉丁非汉字源语（西里尔 тест，码点构造）预填——旧判据「含汉字」会漏 |
| M9_dialogue_prefill_multi | A 项·多语句块：首句预填、次句真译，必须按语句 1:1 配对逮到（**2026-10-02 反方格1 证伪件**：源文装单变量 ⇒ 后一条覆盖前一条 ⇒ 整块漏判） |
| M3_cjk_residue | B 项：译文残留中文（英文版曾漏翻 3 处内联说话人标签） |
| M4_bracket_unbalanced | C 项：`{ }` 不配对 |
| M5_triple_unclosed | D 项：三引号未闭合（本项目 day03 诗句用三引号） |
| M6_clean | 干净样本必须 0 问题；其中 `(Start, Start)` 拉丁同文对同时是「同文不得误报」的防过度报警件 |

### D. 内容级块对账 `content_match.py`

| ID | 埋的陷阱 | 来源 |
|---|---|---|
| C1_missing_translation | 漏译（原文有句、无块承载） | |
| C2_ghost_block | 幽灵块（块内引文原文已不存在） | 真实事故：0.2.3 合并时标签改名产生 55 个孤立块 |
| C3_empty_block | 空块 | |
| C4_clean | 干净样本，五项全 0 | |
| C5_exempted_overwrite | 增写结构但块 id 已登记 `exempt.json` → 报 [豁免] 不报 [增写] | T4 拍板①：台账豁免机制验证（ko 专属补句，走 `--exempt`） |
| C6_triple_quoted_source | 原文三引号跨行 → 单行正则提取不到 | 真实盲区（2026-09-03 收口修）：七语各 1 个假 [幽灵块]，当时误定性为孤儿块 |
| C7_contaminated_source_comment | 源注释行被改坏一字 → [疑似注释行污染] 命中且假漏译被消除 | 2026-09-29 交叉辩论批 |

### E. 已知闸门空白 GAP 🕳

GAP 样本断言的是**「当前所有静态闸门都抓不到这个陷阱」**。它们不是待办清单，是**口子登记簿**：哪天有闸门开始能抓了，样本会 FAIL 并提示把 `gate='GAP'` 改成那个脚本名、补上 expect，自动完成转正。现行 GAP 件与已转正件以 `cases.py` 里 `gate='GAP'` 为准（G1 已转正 content_match、G2 已转正 mech_lang，见上表 D 与下例）。

| ID | 口子 | 事实 |
|---|---|---|
| G3_paired_bare_quotes | **偶数个**成对嵌套裸引号 | 本轮跑批挖出：`verify.py` 的引号检测是"剔掉转义后数奇偶"，一对裸引号剩偶数个就被放过去，但这种行 Ren'Py 实际会解析错。分工事实：**官方 lint 与 `verify_gate` 第四步能抓，`verify.py` 单跑抓不到**——这正是"验收不得只跑 lint、也不得只跑 verify"那条纪律的实证依据 |
| G4_nfd_decomposed_hangul | **NFD 分解形谚文**（初声 jamo U+1100 系 + 中声 U+1161 系 + 终声 U+11A8 系）视觉与 NFC 预组合形一致，但术语库/白名单存的是预组合形 | **T3 拍板②：不改闸门，靠本样本登记口子**。术语防回退闸门 `gen_whitelist.py` 精确字面匹配会因编码形态不一致给出假阴性。本项目当前无暴露面（实测韩语 3244 行全为预组合音节、零 NFD、零兼容 jamo），将来接他人译的组合文字批量时必须升级为改闸门。硬纪律：谚文/泰文等组合文字样本一律码点构造 + `unicodedata.normalize` 生成 + `unicodedata.name()` 官方名反查断言，脚本内不写谚文字面量，期望值不得取自记忆（2026-09-03 曾把 `뭘` 算成 U+BB3E，实为 U+BB58） |

## 跑批时实测到的覆盖面事实（重要，别误信闸门名义覆盖）

1. **`mech_scan.py` 的通道分工（2026-10-02 更新）**：strings 的 old/new 行走 A-G 全套；**对话行只做「预填未译」（A）与「插值保真」（G）两项**，对话行的汉字/全角标点残留仍不在它范围内（归 `mech_lang.py` 与母语复检）。所以“对话译文里的中文残留”类样本（M3/M4）仍必须用 strings 结构才测得到，而预填类样本（M7）可以直接用对话结构。**对话块内源注释与译文行按队列 1:1 配对**（M9 是这条的看护件）：一个 translate 块可含多条语句，把源文装进单个变量会错配并整块漏判。
2. **`content_match.py` 硬编码 `day01/day02/day03` 与 `scripts/` 目录结构**，跨项目复用时需要改名适配。
3. **`verify.py` 把 `pass` 块与取不到源文的块走块级退回路径并计入 `shape_gap_blocks`**（防御性设计，仍判 FAIL）；跨项目遇到真 pass 块需人工豁免。
4. **`font_coverage.py` 的已知局限**：不解析 `renpy.config.font_name_map` 字体别名；插值 `[var]` 的运行时值只列变量名交人工确认；不覆盖 screen 内 `text` 语句自带的 font 属性。
5. **`call_verify` 现在递归扫 `tl/<lang>/**/*.rpy`**（2026-10-02 修）：旧写法只 glob `scripts/*.rpy`，而界面词住在 `common.rpy`/`screens.rpy`——测试矩阵自己就把 strings 通道丢在射程外，“verify 对 strings 零覆盖”这个假绿在本套回归里根本测不到（V8 就是为钉这个口子而建）。
6. **分态守恒由 `verify.py` 自己断言**：输出里的 `coverage_gap` 必须为 0，且 `exempt` 各档与 `shape_gap_blocks`/`multiline_blocks`/`unverified`/`no_src_comment_blocks` 必须一起读——“已译 N 条”只在缺口为 0 时才等于“全翻完”。

7. **两把闸门的"未译"口径不完全等价（2026-10-02 反方格2 实证）**：`verify.py`（逐文件、按语句 1:1 配对、含 `unverified` 缺口）与 `mech_scan.py`（全项目、按队列配对）**任一单跑都不足以定案**——三引号折叠、尾随注释、悬空括号三处曾出现一把报一把不报。收口必须两把都跑，结论相反时以"能不能复现"为准逐条回查。
## 退化演练（本套东西真的有用吗——已实证）

2026-09-03 做过一次真实演练：临时把 `font_coverage.py` 的内联 `{font=}` 解析禁用（`if False and ...`），跑批立刻 **F3 变红**（报出 U+4E2D 等假缺字），退出码 1；恢复后复跑全部样本仍然符合预期。

2026-10-02 预填判据批另做一次**新旧双跑**（把改前的 `verify.py`/`mech_scan.py` 直接喂新样本）：V6/V7/V8 三件旧版全报 **RESULT: PASS**（假绿当场复现）、新版全 FAIL；V9 两件旧新都 PASS（不误伤）；M7（对话预填）与 M8（西里尔预填）旧版 A 档各 **0 命中**、新版各命中 1 处（行号与内容逐条可核）。新判据本身也配了反例：`verify.py --selftest` 内置「真空串必须报错」与「真译文一条都不许报」两向夹具。

2026-10-05 C 项补的**两向夹具**（不落在 cases.py，落在脚本自己的 `--selftest`）：`gen_whitelist.py --selftest` 断言"漏 `--out-dir` 必须 `[MISSING]` rc=3"与"写技能目录必须 `[POLLUTION]` rc=3"，同时反向断言"显式项目目录两条名单都落对地方"与"`--dry` 零写盘"；`audit_all.py --selftest` 另加一条：夹具项目没有白名单时 SUMMARY 必须记 `whitelist=no[MISSING]`，记不出来就 selftest 自己 FAIL（防止缺失又退回静默绿）。同日 D 项把**三个没有自检的脚本**补上反证："
         u"`punct_registry_init.py selftest` 新增就地追加 `decide` 的六向夹具（缺表 `[MISSING]` rc=2、"
         u"改判 `[CONFLICT]` rc=3 **且文件字节不变**、无 basis 拒、追加后 `punct_native` 由 WARN 转 rc=0）；"
         u"`punct_native.py --selftest` 七向（没 registry 不许写盘、登记表缺该语 WARN、空值 rc=2、表不存在 rc=2、"
         u"登记后必须**真归一**、沉默行节拍不许压、`--lang all` 未覆盖点名）；"
         u"`termdb_init.py selftest` 十二向（八类结构错误逐条点名＋合规库与 `allowed_duplicates` 豁免两向不误伤＋CLI 缺库点名＋init 幂等）。
也就是说：将来谁"顺手简化"了闸门里某段看起来多余的边界逻辑，这套东西会当场把他拦下来。

## 什么时候必须跑

- 改动任何闸门脚本（`verify.py` / `mech_scan.py` / `content_match.py` / `font_coverage.py` / `punct_*.py`）之后
- 改动 `extract.py` 的解析口径之后（它是 `verify.py` 的地基，格式约束一变全链条受影响）
- 新增语言 / 新增闸门之后（顺手把新闸门的坏样本补进 `cases.py`）
- 施工收尾想确认"工具链没被自己改坏"时

## 档二为什么不做（引擎级闸门的回归）

`verify_gate.py` 的清缓存真重编译、孤儿 rpyc 探测、lint 空输出判失败，必须**真启动引擎**才验得了。要自动化就得养一个能编译通过的迷你 Ren'Py 工程：每轮回归几十秒到几分钟；孤儿 rpyc 样本会真生成 `.rpyc`，隔离不干净就污染真工程；而且与 SDK 版本绑定（本机 SDK 8.6.2（2026-09 拍板时为 8.5.3）、发行包引擎 8.4.1），版本一升整套可能失效，长期维护成本高、收益低。

**替代方案（几乎零成本）**：纪律代替自动化——**改动 `verify_gate.py` 之后，必须在真工程上手工跑一次全闸门再交工**。覆盖率比迷你工程更真实。

**T3 拍板②补注（2026-09-03）**：Unicode 正规化（NFC/NFD）暂不进四个静态闸门，只在档一测试集补 G4 坏样本登记口子（NFD 分解形谚文陷阱）。本项目当前无暴露面（实测韩语 3244 行全为预组合音节、零 NFD、零兼容 jamo），将来接他人译的组合文字批量时升级为改闸门。
