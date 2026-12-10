# 新项目上手：八步命令序列与退出码分流（首次施工专用）

> **什么时候读它**：第一次接触本工具链、给项目新增一门语言、或「这条命令的脚本到底在哪个技能目录」没底时。日常施工不必常驻。
> **适用范围**：任何含 `game/tl/<语言码>/` 结构的 Ren'Py 项目；与目标语言无关。命令均为 Windows PowerShell（`pwsh`）形态，本工具链唯一平台是 Windows。
> **失效条件**：命令形态与退出码随脚本演进变化——**最终以 `python <脚本> --help` 与脚本内文档字符串为准**。本文件按 2026-10-06 现读源码核对（含 `punct_guard --registry/--lang-map`、`audit_all --out-dir` 必填与 `lang_coverage` 恒定步）。｜ **复核到期**：90 天（全链里最容易被脚本改动波及的一份）。
> **本文件绝不写**：任何项目的字体名、任何码点拍板形、任何缺字结论。制式类（标点剂量／字体／称呼与敬语口径）一律：**未在项目登记表锁定即落「挂起·缺项目口径」**——不引用他项目口径，也不把本文件当拍板依据。
> **与 `HANDBOOK.md` §1 的分工**：§1 那 8 步是**翻译施工**序列（摸底→术语→产模板→派工→审校）；本文件 8 步是**事实源与闸门从零建起来**的上手序列。两者互补，别当成同一张表。

## 0. 照抄前先解三个占位符

```
$SK = (Join-Path $HOME '.agents\skills')      # 技能库根：别的机器换成自己的用户目录
$P  = 'E:\Path\To\Project'                 # 你当次开工的项目根
$G  = Join-Path $P 'game'
```

期望：**三条都不报错**，且 `Test-Path "$SK\vn-termdb\scripts\gen_whitelist.py"` 为 `True`。
⚠ 各脚本自己打印的 `next:` 建议里带**字面** `<SK>`（例如 `python <SK>/vn-termdb/scripts/termdb_init.py init ...`），那是占位符不是路径——**照抄前先手工替换成 `$SK` 的实际值**，否则会先吃一个 "文件不存在"，而它跟项目缺陷毫无关系。
⚠ 别用 `cd /d`（那是 cmd 的语法，PowerShell 会报"找不到接受自变量的位置参数"）。

**自取通道（用户 2026-10-09 口径：开工的项目内子代理自己来取模板，不必等主代理转交）**：`$SK` 可用文件名检索现场查出——`Get-ChildItem $HOME -Recurse -Filter punct_registry_init.py` 取实路径；**权威技能根只认 `~\.agents\skills`**，检索命中退役根或零命中都停手上报，别拿退役根里的旧件起表。
`$P` 同样可以不写进附页：`--tl` 指到 `<项目>\game\tl` 时 `init --recommended` 会自己反推项目根，零解或多解它自己停手（源码 `resolve_project`；FA-1/FA-4 实测：可达的只有零解、停手 rc=1（`SystemExit(字符串)` 出的是 1 不是 2），多解分支当前不可达，禁止猜项目根那句只挂在它上面，别当现行原话抄）；自取只覆盖路径与命令面，**拍板形仍须 `--basis` 逐字出处**，无出处即维持 null。

## 1. 脚本正身分属三个技能目录（找不到正身时先看这张表）

| 正身所在 | 脚本 | 这一支管什么 | 本文件哪一步用 |
|---|---|---|---|
| `renpy-vn-translation\scripts\` | `punct_registry_init.py` | 标点登记表：建表 / 逐语拍板 / 复检 / 自检 | 步 3、步 4 |
| 同上 | `punct_native.py` | **译文层**省略号按语归一（唯一能改 `game/tl` 正文的标点工具） | 步 5 |
| 同上 | `verify.py`／`verify_gate.py` | 双通道未译判据／四步验收闸门（清缓存＋lint＋块数） | 步 8 之后的终检 |
| 同上 | `font_coverage.py` | 用字 × 渲染字体交叉**告警**（默认不是闸门） | 步 1 附检 |
| 同上 | `safewrite.py`／`tl_tools.py`／`extract.py`／`apply.py` | 写入面护栏／安全编辑零件库／外包工作表进出 | 任何写盘 |
| `vn-termdb\scripts\` | `termdb_init.py` | 术语库建骨架／结构自检／按词检索 | 步 2 |
| 同上 | `gen_whitelist.py` | 白名单与错形名单派生 ＋ **防回退扫描** | 步 6 |
| 同上 | `punct_guard.py` | **术语库登记层**易变码点扫描与修复 | 步 7 |
| 同上 | `lang_map.json` | 语言码桥表（项目侧用 `--lang-map` 注入覆盖） | 步 6、步 7 |
| `vn-localization-audit\scripts\` | `audit_all.py` | 14 步机械闸门链总入口（只产 SUMMARY） | 步 8 |
| 同上 | `mech_scan.py`／`mech_lang.py`／`content_match.py`／`halluc_latin.py`／`wiring_check.py`／`consistency_check.py`／`punct_normalize.py` | 机械预扫／术语与指纹／块级对账／幻觉拉丁／接线核查／档案一致性／引号对与沉默行节拍 | 由 `audit_all` 编排，也可单跑 |

**认不到正身时的自查命令**（比翻文档快，且能暴露"你在看镜像不是正身"）：

```
Get-ChildItem -Path $SK -Recurse -Filter 'punct_guard.py' | Select-Object -ExpandProperty FullName
```

⚠ 三个 `punct_*` **分属三个技能、动三张不同的面**，别当同一个工具：`punct_native` 改**译文正文**的省略号形；`punct_guard` 查改**术语库里登记的词形**的易变码点；`punct_normalize` 做**译文的引号对批替与沉默行节拍映射**。混用的后果是"你以为只动了登记表，实际整篇定稿句被归了一遍"。

## 2. 八步可照抄命令序列（每步：命令 → 期望 rc → 绿了什么 → 没绿会怎样）

### 步 0 · 确认三个技能都在场（G1 的落地动作）

```
Test-Path "$SK\renpy-vn-translation\scripts\punct_native.py","$SK\vn-termdb\scripts\termdb_init.py","$SK\vn-localization-audit\scripts\audit_all.py"
```

- **期望**：三个 `True`。
- **绿了什么**：`$SK` 解对了、三技能家族装全了。
- **没绿会怎样**：有 `False` ＝ `$SK` 写错或技能没装全。**禁止再往下跑**——后面每一步的路径都从这里派生，硬跑只会得到一串"文件不存在"，与项目质量无关。

### 步 1 · cwd 切到与项目同盘，再跑一次自证

```
Set-Location (Split-Path $P -Qualifier); Set-Location $P
python "$SK\vn-termdb\scripts\termdb_init.py" selftest; $LASTEXITCODE
python "$SK\renpy-vn-translation\scripts\font_coverage.py" $G; $LASTEXITCODE
```

- **期望 rc**：`selftest` 0；`font_coverage` **0 或 1**——缺 `gui.*_font` 设置等「护栏无法给出可信判定」时返回 **rc=1（BLOCKED）**，这是护栏拒判、不是脚本坏了（「告警模式不拦发布」只指不改判发布产物，**不代表 rc 恒 0**）。注意口径差：同一 `font_coverage` 在步 8 `audit_all` 链内会被记为 `PASS`＋`blocked_langs`（PASS-with-note），**单跑以 rc 为准**，链跑以 SUMMARY 行为准。
- **绿了什么**：解释器与依赖能 import（PyYAML／fontTools），自证能力在。
- **没绿会怎样**：`ModuleNotFoundError: yaml` → 术语防回退闸门**整体静默不可用**而你以为它跑了（见 `HANDBOOK.md` §0.1）；`selftest` rc=1 → 别往下跑，先修依赖。
- **为什么强调同盘**：多个脚本会打印相对 cwd 的路径，Windows 上跨盘 `os.path.relpath` 直接 `ValueError`。旧版 `gen_whitelist` 正是崩在**写盘之后**、不留任何 `[PARTIAL]` 痕迹，且崩溃与"扫出命中"同为 rc=1，新人无法分流（现版已把命中路径改为**相对 `--scan` 根**并新增 rc=4，见 §3）。同盘纪律**照旧保留**——打印相对路径的脚本不止一个。

### 步 2 · 术语库建骨架并自检

```
python "$SK\vn-termdb\scripts\termdb_init.py" init "$P\AGENTS\renpy-translation\termdb.yaml"; $LASTEXITCODE
python "$SK\vn-termdb\scripts\termdb_init.py" check "$P\AGENTS\renpy-translation"; $LASTEXITCODE
```

- **骨架只能生成，不能手写（R5，2026-10-08 实测坐实）**：`termdb.yaml` 一律由 `termdb_init.py init` 产出，**不得手写**。
  手写必踩的七类结构事故 `check` 逐条点名（`文件#序号(id) 病因`）：`type` 不在 `TYPES`／`status` 不在 `STATUSES`／`forms.en` 写成字符串而非列表／`forms.en` 有空词形／缺必填字段 `id`／`id` 重复／同语同形跨条目。
  实测一份手写 6 条样例库 → **rc=1「自检失败：11 错误 / 0 警告」**，并且会把步 8 整链带崩（现场见步 8）。合法取值现查 `termdb_init.py` 顶部的 `TYPES`／`STATUSES`，**别照本文件抄形**。
- **期望 rc**：两条都 `0`。
- **首跑正常输出长这样（实跑原文，逐字比对）**：`init` → `已建库骨架：<P>\AGENTS\renpy-translation\termdb.yaml`（rc=0）；空骨架 `check <目录>` → `自检通过：0 条，语言 （0 警告）`（rc=0）；录入合法条目后 → `自检通过：2 条，语言 en（0 警告）`（rc=0）。
  ⚠ **"0 条"也是 rc=0**：骨架合规但一条术语没有，别把它读成"术语已就绪"；反过来 rc=0 也不担保链内其它步会绿（见步 8 的单文件档口径差）。
- **绿了什么**：`termdb.yaml` 的**权威位**（`<P>\AGENTS\renpy-translation\`）建好了，结构合规。
- **没绿会怎样**：`check` rc=1 ＝ 结构违规（`selftest` 已证明它报得出错）；**注意 `init` 撞已存在只打印"已存在，不覆盖"并回 rc=0**，与步 3 的 rc=3 不一样——这是"别拿 rc 跨脚本分流"（§3 读法纪律 2）的第一个实证。
- **反例**：把 `termdb.yaml` 放到别处 → `audit_all` 的 `termdb_check` 会打 `termdb WRONG PLACE … nearest hit=…` 并给回一条带 `<SK>` 的 `next:`；换项目一律显式 `--termdb`。

### 步 3 · 标点登记表建**空模板**

```
python "$SK\renpy-vn-translation\scripts\punct_registry_init.py" init --tl "$P\game\tl" --out "$P\AGENTS\docs\punct_registry.json"; $LASTEXITCODE
```

- **期望 rc**：`0`。
- **绿了什么**：`game/tl` 下**每一语都进了 `_pending`**；表里除 `_comment/_usage/_pending` 外**没有任何字形**（生成器把"不许预填默认形"钉成了可执行不变量）。
- **没绿会怎样**：`0` 之外——`1`＝`[!] tl 目录不存在`／`没有语言目录，无语种可登记`（项目还没产 tl，回去做 `HANDBOOK.md` §1 第 4 步）；`2`＝参数非法（忘给 `--out`/`--tl`）；**`3`＝`--out` 目标已存在，幂等拒绝覆盖**，要改请在原表上逐条 `decide`，或先由人移走旧表。

### 步 3b · 可选：从**推荐模板**起表（带字体门禁，新项目想快走这一条）

已定稿的项目照步 3→步 4 逐语拍板；**新项目**可拿技能随件的推荐模板当起手式（用户 2026-10-06：『可供新项目拿走的表放在 skill 旁边』『显示不出就维持未拍板』）：

```
python "$SK\renpy-vn-translation\scripts\punct_registry_init.py" init --recommended --tl "$P\game\tl" --out "$P\AGENTS\docs\punct_registry.json"; $LASTEXITCODE
```

- **期望 rc**：`0`＝至少采纳一格；**`5`＋`[NOT ADOPTED]`＝零采纳（表已建、形未定）**（2026-10-09 认证整改：过去这里也回 `0`，上层会读成「表已就绪」，而全链没有任何机读闸在数那三个数）。它只收录已核 `DECIDED` 格，且**逐格过当前项目字体 cmap 实测**：显示得出的格→写形 + `status:decided`（basis 逐字带『推荐模板＋权威引文＋字体实测证据』）；显示不出的格→降 `null`（basis 附缺位码点/字体名）。字体不支持的形**绝不写入**。
  ⚠ **`rc=0` 不等于「表已就绪」**：模板对该项目可能**一字不采**（无字体→fail-closed 全不采纳；模板对某些语本就全 `null`），此时 **回 `5` 并打 `[NOT ADOPTED]`**（不是失败，是机读点名），
真实进度看输出的`通过 N 格→decided、显示不出降未拍板 M 格；待拍板 K 语`——**N=0 就是全部槽仍要回步 4 逐条 `decide`**。
- **绿了什么**：起表即完成『采纳＝项目拍板＋字体实测』两件事，未拍板槽仍照 `[NOT LOCKED]` 交步 4 逐条 `decide`。幂等：重跑不覆盖已非空槽、不改判已拍板形，无事可作即 `[ALREADY]` 非 0。
- **没绿会怎样**：`1`＝模板里出现越权形（非 null 却不在 `_decided_keys` 白名单）／缺 basis／form 形状不符 → 当场拒收不落半成品；`1`＝项目根零解（`--project` 未给且 `--tl` 反推不出含 `game/` 的祖先；2026-10-09 FA-1 实测纠正旧写 `2`）；`3`＝`[POLLUTION]` `--out` 落点指进技能目录树（同日起有守卫，目标不创建）、或 `fontTools` 不可用（未取字体实证不假装采纳）；`5`＝`[NOT ADOPTED]` 零采纳，回步 4 逐槽 `decide` 或补项目字体。机制、
  null 语义与采纳流程全量见 `punct-registry-schema.md` §7。

### 步 4 · 逐语拍板并复检

```
python "$SK\renpy-vn-translation\scripts\punct_registry_init.py" decide --registry "$P\AGENTS\docs\punct_registry.json" --tl "$P\game\tl" --decide <语>=U+XXXX[.n] --basis '<拍板出处>'; $LASTEXITCODE
# ⚠ 上式 `U+XXXX[.n]` 只适用**单码点槽**（ellipsis／dashes／before_high_punct 取码点时）。
#   pair 槽（quotes.outer/inner）要给成对两形 `\u00ab,\u00bb`；enum 槽（spacing.nbsp_policy）
#   要给枚举词 `keep_nbsp|keep_narrow_nbsp|keep_plain_space|as_is`；before_high_punct 也可取字面量 `none`。
#   逐槽权威形态见 `punct-registry-schema.md` §2.1。照抄 `U+XXXX[.n]` 去补 pair/enum 槽会 rc=1（报错文字会点出该槽真实形态，据此改即可）。
python "$SK\renpy-vn-translation\scripts\punct_registry_init.py" check --registry "$P\AGENTS\docs\punct_registry.json" --tl "$P\game\tl"; $LASTEXITCODE
```

- **期望 rc**：`decide` 首次 `0`；**同形重跑 `3` 并打 `[ALREADY] … 早已是该形：本次一字节未改，故退出码非 0`**（幂等但**故意不报 0**——报 0 会让上层以为「刚刚拍板了一枚新形」，那是假绿；与 `punct-registry-schema.md` L147 对齐）；`check` `0`。
- **绿了什么**：该语的锁定形**来自码点显式注入**（`chr(int(hex,16))` 构造、`ensure_ascii=True` 落盘、写完回读验纯 ASCII 与码点相等），且带 `basis` 出处。
- **没绿会怎样**：`1`＝写法或前提不合法（`--decide` 打成**字形字面量**而不是 `U+XXXX[.n]`、有 `--decide` 却漏 `--basis`（FA-1 实测走 argparse，rc=2 不在 1 这一档）、`--decide` 的语言不在 `game/tl` 实目录）；`2`＝`[MISSING]` 表不在（`decide` 只往已有表追加，建表用 `init`）；`3`＝`[CONFLICT]` 同语改判不同形，**文件一字节不动**，改判必须由人先移走该键。
- ⚠ **本文件不给任何码点值**。`<语>` 与 `U+XXXX[.n]` 必须来自**你项目的拍板材料**（glossary 条目号／风格档节名／会议记录）。没锁定就别登记——**让该语整键缺席是响亮失败，猜一个形是静默污染**。
- ⚠ 登记了 `ellipsis` **不等于**该语在 `punct_guard` 侧已校验完备，见 §3.2 的 `PARTIAL CLASSES`。

### 步 5 · 译文层标点归一：先 `--dry` 定数，再**去掉 `--dry`** 落盘（本脚本**没有 `--apply`**）

```
python "$SK\renpy-vn-translation\scripts\punct_native.py" --tl "$P\game\tl" --lang <语> --registry "$P\AGENTS\docs\punct_registry.json" --dry; $LASTEXITCODE
# 只有 dry 的输出与你的预期逐数对上，才允许**把 --dry 这一段删掉**重跑同一条命令来落盘。
# ⚠ 别加 --apply：punct_native 的 usage 里没有这个开关（只有 --tl/--lang/--dry/--protect/--protect-anchor/--registry），加了直接 `error: unrecognized arguments: --apply` → rc=2。
```

- **期望 rc**：已登记语 `0`；**未登记语 → `WARN … 省略号形未在项目登记，拒绝落盘` 且退出码非 0（即使没加 `--dry` 也不写盘）**；登记值写成 `null` → **rc=1**（未拍板档，同 WARN）；登记值写成**空串** → **rc=2**（数据事故档，会另给整段英文说明）；登记表文件不存在 → `rc=2`；未知开关（`--apply`）→ `rc=2`。
- **绿了什么**：`--dry` 打印的每一处改写你都能解释，且**沉默行没被压**（长沉默的递进节拍归 `punct_normalize`，这条保护不可移除）。
- **没绿会怎样**：rc=2＝登记表文件不存在／登记值是**空串或 null**（`EMPTY ellipsis`；空串会把全篇省略号**整段删掉**且不报错，它不表示"禁用"）。三种情况都**不许**改用"不带 `--registry` 跑一遍"绕过去——那正是回到"内置默认档案改写 420 行定稿句"的老事故（`HANDBOOK.md` §7 第 2 条）。
- **落盘前必读 §5**：`punct_native` 的写路径**不走 safewrite**，无备份／无原子替换／无回读／无审计行。

### 步 6 · 白名单派生 ＋ 防回退扫描（新增语言必须单跑，见 §4）

```
python "$SK\vn-termdb\scripts\gen_whitelist.py" --db "$P\AGENTS\renpy-translation" --out-dir "$P\AGENTS\scripts\renpy-translation\tools\out" --scan "$P\game\tl" --dry; $LASTEXITCODE
```

- **期望 rc**：`0`＝名单产出完整、`--scan` **真跑完**且零命中、`game/tl` 各语目录全部被桥表覆盖。
- **绿了什么**：术语库里的锁定形在译文里**没有被回退**，且机械层的词形来源（whitelist.json）能建起来。
- **没绿会怎样**：`1`＝**真跑完了**且有错字命中（内容问题，产物完整，去逐条看命中清单）；`3`＝用法/覆盖问题（**仅真写盘档**：`[MISSING]` 没给 `--out-dir`、`[POLLUTION]` `--out-dir` 指进技能目录；两档通用：`NOT COVERED` 有 tl 语向不在桥表）；`4`＝`[CRASH]` ＋ `[PARTIAL]`，并在 `--out-dir` 落 `PARTIAL.json` 标记（下一轮跑完整自删），**崩溃与命中从此分流**。
- **机读分流（K4，2026-10-07）**：每轮 stdout 末尾**恰好一行** `EXIT_REASON=<TOKEN>[+…]`；缺参＝`MISSING_ARG`（`--out-dir`）／`DB_ARG_MISSING`（`--db`），输入不在或不可读＝`DB_MISSING`／`DB_FORMAT`／`LANG_MAP_MISSING`／`SCAN_DIR_MISSING`，内容命中＝`SCAN_HITS`，覆盖缺口＝`NOT_COVERED`，用法＝`USAGE_ERROR`，崩溃＝`CRASH`，全绿＝`OK`。
  **分流只看这一行，不看 rc**：`MISSING_ARG` 与 `SCAN_HITS` 在 rc 上曾同码（都算 1），标签上永远不同名；逐条语义与新人下一步见 §3.4。
- `--dry`（别名 `--scan-only`）零写盘、**连输出目录都不建，因此 `--dry` 档可以不给 `--out-dir`**：此时缺参**不阻断**，rc 仍只由内容决定（`0`＝扫完零命中／`1`＝有真命中），但会打两行标签 `[MISSING] 未指定 --out-dir（本轮 --dry 全程零写盘，所以只点名、不阻断）。` 与 `[DRY] 本档 rc 与缺参无关…`，**照 `EXIT_REASON=` 与方括号标签分流、别照 rc 分流**（§3.4）。去掉 `--dry` 真写盘时缺 `--out-dir` 才是 rc=3。
要去喂 `mech_lang` 才去掉 `--dry` 出真写盘版（`audit_all` 默认 `--allow-write` 关着，它不会替你把名单写盘，见 §4 B 条）。
- **`--dry` 档结尾必须额外看到这一行（R5，2026-10-08 实测）**：`NOTICE: 本轮为 --dry，零写盘，产物未生成`——它排在 `EXIT_REASON=` **之前**，即整轮**倒数第二行**。
  为什么补这行：`--dry` 缺 `--out-dir` 时 rc **照旧是 0**（只读档不占 rc 是**设计**，`audit_all.lang_coverage` 正靠这条契约调用它，改成非 0 会打断既有调用），可对新人来说 rc=0 长得和"产物已生成"一模一样，等于"绿了但其实什么都没落地"。
  所以 rc 一个都不改，只让工具把话说破：**看到 `NOTICE:` 就该明白本轮 `whitelist.json`／`badforms.json` 没落盘**。实测四档：`--dry` 缺/给 `--out-dir`、`--dry` 不给 `--scan` 三档都 notice=1 且 rc=0；真写盘档 notice=0（不会误报"零写盘"）。

### 步 7 · 术语库登记层易变码点扫描

```
python "$SK\vn-termdb\scripts\punct_guard.py" scan --db "$P\AGENTS\renpy-translation\termdb.yaml" --langs all --layer termdb --registry "$P\AGENTS\docs\punct_registry.json"; $LASTEXITCODE
```

- **期望 rc（R5 口径修订，2026-10-08 实测；旧句"rc=0＝全部真校验过"是假安心，已废）**：`0` **只表示本轮零 mismatch**，**不表示**该语向的制式已拍板锁定。
  锁定状态看 `[NOT LOCKED] N 个语向的制式键位/码点类未拍板…` 行，零 mismatch 看 `## Result: ZERO MISMATCHES` 行，**两者不互相蕴含**。
  实测同轮两行齐出：`punct_guard scan --langs en --layer termdb --registry <表>` → **rc=0**、`issues_total: 0`、`## Result: ZERO MISMATCHES`，
  同时打出 `[NOT LOCKED] 1 个语向的制式键位/码点类未拍板（未拍板 ≠ 禁用；本轮未回退内置 PROFILES/CANONICAL 的默认形去猜）：`。
  唯一成立的单向蕴含是反方向：**rc=4（PARTIAL）时绝不打印 `ZERO MISMATCHES`**（病因与补救见 §3.2）；但 rc=0 + `[NOT LOCKED]` 完全合法——别把"未拍板"读成"已校验通过"，也别因为看到 `[NOT LOCKED]` 就判扫描失败。
- **绿了什么**：术语库登记词形里的撇号／引号／破折号／NBSP／省略号／泰语 SARA AM／谚文分解形都按该语配置逐码点核过（**绝不做 NFKC/NFC**）。
- **没绿会怎样**：`1`＝`--selftest` 有 FAIL 或一般性错误；`3`＝注入文件不存在（`[MISSING]`）或登记表数据不可信（`[REGISTRY]`：空串／null／未知类 → **整轮拒绝**）；`4`＝至少一语向**没被完整校验** → PARTIAL，此时它**绝不打印 `ZERO MISMATCHES`**。rc=4 的三种病因与补救见 §3.2。
- **桥表现在有生产者（K7，2026-10-07）**：`--lang-map "$P\AGENTS\docs\lang_map.json"` 这条路径过去「八步里没有任何一步生产它」（步 2 `termdb_init init` 只产 `termdb.yaml`），只能人手写；
  现行口径是**一条命令**：`python "$SK\vn-termdb\scripts\gen_whitelist.py" --emit-lang-map "$P\AGENTS\docs\lang_map.json"`——把技能侧 `vn-termdb\scripts\lang_map.json`（出厂事实源）**逐字节只读派生**到项目侧，形状 `{"langs": {"<短码>": "<tl 目录名>"}}`。
  三条硬规矩：① 同内容重跑 → `[ALREADY]` rc=0、一字节不改（幂等）；② 项目侧已有**不同**内容 → `[CONFLICT]` rc=3 **拒覆盖**（项目口径优先，派生不等于部署）；③ 落点指进技能目录 → `[POLLUTION]` rc=3 且目标不创建。
  `audit_all` 的 `lang_coverage` 步**只探针 `$P\AGENTS\docs\lang_map.json` 这一处**：只读档（默认）一字节都不写，只在 `detail_lang_coverage.txt` 里报出那条生产者命令；加 `--allow-write` 才自动派生，SUMMARY 记 `lang_map_state=derived-from-skill`。
  不加 `--lang-map` 就直接用技能侧桥表（那是**兜底**，不等于项目已确认口径）；写了 `--lang-map` 又指不到那个文件 → rc=3 `[MISSING]`／`EXIT_REASON=LANG_MAP_MISSING`（与项目缺陷无关，纯自造）。
  写到别处（旧文档写的 `$P\AGENTS\renpy-translation\lang_map.json`）全链认不到；照旧文档抄那个不存在的路径同样报 `LANG_MAP_MISSING`。桥表覆盖不到某个 tl 目录时另见 §4 第 2 点与 `NOT COVERED`。
- `fix` 模式默认 dry-run，须 `--apply` 才写；它的写盘**委托 safewrite**（备份 keep-N＋原子替换＋回读比对＋不匹配自动回滚＋追加审计行）——与步 5 的 `punct_native` 形成鲜明对照，见 §5。

### 步 8 · 机械闸门链总入口

```
python "$SK\vn-localization-audit\scripts\audit_all.py" --project "$P" --out-dir "$P\AGENTS\artifacts\audit"; $LASTEXITCODE
```

- **期望 rc**：`0`＝已执行的步全 PASS 或合法 SKIP，且 pre-flight selftest OK。⚠ 这条担保**只在跑了 `preflight` 的那一轮成立**：`--only mech_scan` 这类收窄会把 pre-flight 一起摘掉，SUMMARY 顶部会打 `selftest : mech_lang=N/A punct_guard=N/A  (zero-hit NOT-proven)`，此时 `rc=0` **不含任何「闸门能命中」的自证**，不得当成「全链绿」（要自证就单跑 `audit_all.py --selftest`）。
- **最小项目首跑该看到什么（R5，2026-10-08 实测）**：首跑典型形态（R8 2026-10-08 实测沙箱假项目 en/it 双语、空骨架）是 `TOTAL : steps=14 PASS=9 FAIL=1 SKIP=4`、末行 `EXIT_REASON=STEP_FAIL`（rc=1）。**这是正常起点，不是项目坏了**，三档分开判（R8 前同一份空骨架会再多拖 `termdb_check`/`lang_coverage`/`punct_guard` 三条红到 `FAIL=4`，现读侧已三态统一、同向转绿，见第 3 档）：
  - **默认就该 SKIP（4 步，非缺陷；R8 2026-10-08 实测补 `content_match`）**：`gen_whitelist`（写盘默认关，要 `--allow-write`）／`content_match`（块级对账缺主稿／review 对照，最小项目没铺对照面即 SKIP）／`halluc_latin`（没选 `th_TH`/`ko_KR`）／`verify_gate`（删 `.rpyc` 重编译并启动游戏，要 `--allow-game-write`）。
**一行判据**：这四条 SKIP 全是写盘门禁／fixture 铺料噪声，照 reason 决定要不要放行即可，**不是译文事故**；首跑唯一可能升级为"真问题"的只有 `2 termdb_check`——而 R8 已把"合法空骨架"从真问题里摘掉，剩下只有结构事故（见第 3 档）。
  - **fixture 噪声（改档案，不改译文）**：`11 consistency FAIL drift_or_missing=N`。整夹指针模式下，最小假项目缺两席身份时是**每语 2 条 `[MISSING FILE]`**（`vn-review-*`＋`vn-translate-*`）；身份在但读序缺指针时是 `[MISSING POINTER] <档> :: <缺的 shared/标点路径>`。
    `detail_consistency.txt` 逐行是 `[MISSING FILE] vn-review-<语>.md`／`[MISSING POINTER] <档> :: shared/<块>` 这类**档案缺档或缺指针**——
    最小假项目没写 `vn-review-*`／`vn-translate-*` 母语与译者档案必然满屏 `[MISSING]`（CE-6 当年见到的 12 是同一公式：4 块 × 3 语向）。
    真问题是 `[MIXED]`（同族指针档与内嵌档并存）与 `NO PROFILE`（项目有该语、身份库没有这一席）；`[DRIFT]` 只在旧内嵌布局出现。**别把这些当译文事故去改译文**。
  - **真问题（R8 2026-10-08 已消大半）**：过去空骨架（`termdb_init init` 产物、注释-only → `yaml.safe_load`＝None）会踩**校验器安慰**——
    `check <目录>` 报"0 条"绿、链内单文件档却判"顶层应为条目列表"红，rc=3 的 `DB_FORMAT` 连号把 `3 lang_coverage`（`EXIT_REASON=MISSING_ARG+DB_FORMAT`）
    与 `7 punct_guard`（旧报 `[ERROR] termdb format error: top level should be a list`）一起拖红（旧 `FAIL=4` 的来源）。
    **R8 把 `termdb_init`/`punct_guard`/`gen_whitelist` 三支读侧 `resolve_db` 统一成三态**：`list`＝正常／`None`＝合法空骨架 0 条→**处处绿**／`dict` 等映射＝结构事故→`check` 与 `punct_guard`/`gen_whitelist` **同向**点名报错。
    实测同一份骨架：`check <目录>`、步 7 `punct_guard scan`（换 `--langs` 同 rc）、步 8 链内 `termdb_check` **三者同向转绿**，首跑典型降到 `steps=14 PASS=9 FAIL=1 SKIP=4`，唯一红项只剩 `consistency` 档案缺档/缺指针（fixture 噪声，见第 2 档）。
    **还剩下的真问题**＝手写库带结构事故（`type`/`status` 越界、`forms` 形不对、`id` 缺/重）或**顶层写成映射**——这类 `termdb_init check` 与 `punct_guard` 现给同向红（不再一绿一红），reason 点名"顶层应为条目列表（读到 dict…）"，回 `termdb_init selftest` 七类事故逐条修，别改译文。**尺子**：合法空骨架→全链该绿；判红即读侧回归，跑 `punct_guard --selftest` 的 `xconsist_*` 两条一致断言自检。
- **登记表就绪度恒定出数（2026-10-09 加）**：第 7 步 `punct_guard` 的 SUMMARY 行带三个机读字段 `registry_langs`／`registry_undecided`／`require_locked`。判据是**直接查登记表本体**（六槽 `ellipsis`／`quotes.outer`／`quotes.inner`／`dashes`／`spacing.before_high_punct`／`spacing.nbsp_policy` 逐项判 `null`/缺席/空串；语向＝表内键 ∪ `game/tl` 实目录）
  ，**不转抄工具自报**——实测只拍一枚 ellipsis 时 `punct_guard` 不打 `[NOT LOCKED]`，转抄会把 5 枚未拍板读成 0。
- **绿了什么**：14 步链（`preflight → termdb_check → lang_coverage → gen_whitelist → mech_scan → mech_lang → punct_guard → font_coverage → content_match → halluc_latin → consistency → wiring_check → run_regression → verify_gate`）跑完，产出 `SUMMARY.txt`/`SUMMARY.json`，各步全文落 `detail_*.txt`。
- **没绿会怎样**：`2`＝用法/配置错——含 `--out-dir` **缺失**（`[MISSING]`）与**指进技能目录**（`[POLLUTION]`），两条都在建目录之前拦住、本轮零写盘；`1`＝至少一步 FAIL（真发现或闸门报错，去读 SUMMARY 里那一行的 reason 与对应 `detail_*.txt`）；`3`＝preflight selftest 失败＝**闸门自证不了能命中，它本轮所有"零命中"都不可信**，先修闸门再谈结论。
- 要让"制式未拍板"变成硬闸门：同一条命令尾加 `--require-locked`——`registry_undecided>0` 时第 7 步直接 FAIL 并点名缺哪几枚槽（夹具实测：1 语向 5 枚未拍板，`punct_guard` PASS→FAIL、`TOTAL` 的 FAIL 2→3）。**默认不加＝只出数不新增红**（未拍板是常态、不是事故，且不许被读成"已校验通过"）。就绪度计算**前置**在步内所有出口之前，所以**空术语库那档也照样出三字段**（早先版本写在短路 return 之后，加旗会静默失效）；
  反向实测：六槽全拍板再加旗，红不来自就绪度（reason 不含未拍板点名）。
- 只想收窄报告：`--only a,b`；**要摘掉某一步只有 `--skip <step>` 一条路**，那会留下一行诚实的 `SKIP`＋reason（`lang_coverage` 属 `UNBYPASSABLE`，`--only` 摘不掉它，见 §4）。

## 3. 退出码分流表（照此判"下一步动哪里"，别照它判"项目干不干净"）

| 脚本 | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| `gen_whitelist.py` | 名单完整＋`--scan` 零命中＋tl 语向全被桥表覆盖＝`OK` | `--scan` 真跑完**且有错字命中**＝`SCAN_HITS`；`--dry` 档缺 `--out-dir` 也落这里（不占 rc） | 未知开关＝argparse 用法错＝`USAGE_ERROR` | 八种病因**照 §3.4 token 分流**，不再含糊共用 3 | `[CRASH]`＋`[PARTIAL]`＋`PARTIAL.json`＝`CRASH` |
| `punct_guard.py` | 本轮**零 mismatch**（与"制式是否锁定"无关，锁定看 `[NOT LOCKED]` 行；见步 7） | selftest FAIL／一般错误 | （不用 2） | `[MISSING]` 注入文件不在／`[REGISTRY]` 空串·null·未知类整轮拒绝（与 §步 7 正文一致） | 至少一语向未完整校验 → PARTIAL |
| `punct_registry_init.py` | 通过（首次 `decide`；`check` 合规） | 校验/自检失败；`--decide` 字面量形；缺 `--basis`；语不在 tl | 参数非法；`decide` 表不在 `[MISSING]` | `init --out` 已存在／`decide` 撞已拍板形 `[CONFLICT]`／**`decide` 同形幂等 `[ALREADY]`（非 0）** | （不用 4） | `5`＝`[NOT ADOPTED]` 推荐模板**零采纳**（rc=0 不等于就绪，故此处故意不报 0） |
| `termdb_init.py` | 通过（**`init` 撞已存在也是 0**） | `check` 有结构问题／`find` 未命中／库不存在 | （不用 2） | — | — |
| `punct_native.py` | `--dry`/落盘真跑完且该语已登记 | 未登记语 `WARN`＋拒绝落盘（**非 0**）；**登记值为 `null`（未拍板）也在这一档** | 登记表不存在／登记值**空串**（`EMPTY ellipsis`＝数据事故，空串会整段删掉省略号）；未知开关 `--apply` 属 argparse 用法错，同样 2 | — | — |
| `audit_all.py` | 已执行步全 PASS 或合法 SKIP | 至少一步 FAIL | 用法/配置错——**同一个 2 有六种病因，照 §3.5 的 token 分流**（项目/`game`/tl 不在、无语种、`--out-dir` 缺失或落技能目录） | preflight selftest 失败 | — |
| `content_match.py` | 正常完成（**SKIP 不驱动非 0**） | selftest 有 FAIL | 配置/目录错（豁免清单缺失、原文目录不存在、无原文 `.rpy`、译文语向目录不存在） | — | — |
| `mech_scan.py` | 正常完成（**有无发现都回 0**） | — | tl 目录不存在 | — | — |
| `mech_lang.py`／`halluc_latin.py`／`wiring_check.py` | 正常完成／selftest 全过 | selftest FAIL（零命中不可信） | 用法/配置错 | — | — |
| `font_coverage.py` | 缺字**告警模式恒 0** | 仅 `--strict` 且有缺字 | — | — | — |

**三条读法纪律**
1. **rc 只回答"这一轮跑成了没有"**，不回答"项目干净不干净"：`mech_scan` 有发现也回 0，判级是 `audit_all` 的事。
2. **数字跨脚本不统一，别拿 rc 分流**：同一个"目标已存在"，`termdb_init` 回 0、`punct_registry_init` 回 3；同一个"用法错"，`gen_whitelist` 回 3、`audit_all` 回 2。**要分流就读 stdout 的方括号标签＋`EXIT_REASON=` 行**（§3.4）——`[MISSING]`／`[POLLUTION]`／`[CONFLICT]`／`[CRASH]`／`[PARTIAL]`／`[SKIP]`／`[REGISTRY]`／`[BRIDGE]`／`NOT COVERED`，标签才是各脚本共同的口径。
3. **`4` 只在 `gen_whitelist`／`punct_guard` 有含义（没跑完）**；遇到 `4` 一律不得引用本轮任何"零命中/全绿"结论。
4. 本表未列的脚本（`verify.py`／`verify_gate.py`／`consistency_check.py`／`punct_normalize.py`／`safewrite.py`）**退出码一律现读 `--help` 与源码文档字符串**，本文件不猜。

### 3.1 `gen_whitelist` 的 `4`：`PARTIAL.json` 说明了什么

`4` ＝工具**中途异常中止**：它会打印"已完成／未完成清单"，并在 `--out-dir` 落一个 `PARTIAL.json` 标记（下一轮跑完整后自删）。看到 `4` 的正确动作是**读崩溃回显定位是哪一个语言目录/哪一个分片崩的**，不是把 `whitelist.json` 当成可用的名单重跑 `mech_lang`——名单可能只生成了一半。

### 3.2 `punct_guard` 的 `4`：三种病因、各自的项目侧补救（**都不需要改技能源码**）

| 病因标签 | 含义 | 补救（项目侧） |
|---|---|---|
| `NO LANG_MAP` ＋ `[BRIDGE]` | 该语言码不在桥表里，路由都没解析出来 | `gen_whitelist.py --emit-lang-map` 从技能侧派生（K7），再把该码写进这张表并用 `--lang-map` 注入；或改用桥表认识的码 |
| `NO CANONICAL` | 内置 `CANONICAL` **故意短**（该语压根不在里面）；若 `[REGISTRY][SKIP]` 同现，说明项目登记表里该语键**没有 `basis` 或 `status` 不是 `decided`**，因此没被注入 | 项目 `punct_registry.json` 给该语补齐拍板键（含 `basis`＋`status:"decided"`）后用 `--registry` 注入 |
| `PARTIAL CLASSES` ＋ `missing=<类名>` | 该语只拍板了**部分**码点类（例如只有 `ellipsis`），合并出的配置仍缺类 | 把缺的那一类也拍板进表。**这是"只拍一类不许当整语已校验"的诚实约束，不是 bug**，别指望补齐 ellipsis 就转绿 |

**沿革（看到旧文档/旧报告时别照抄）**：旧版 rc=4 给出的补救命令是原样复跑 `scan --db X --langs all --layer termdb`，而 `all` 本身就把没配置的语拉进来 → **自引用循环**，原样复跑仍 rc=4，等于脚本给了一条走不通的路。现行通道是上面三个注入参数（`--registry`／`--lang-map`），**项目侧补表即可闭环**。

### 3.3 `punct_guard` 的 `5`／`6` 与 `BUILTIN_TARGET_FORBIDDEN`（2026-10-07 补：此前文档零记载）

| rc | 只在什么时候出现 | 该补什么（全在项目侧） |
|---|---|---|
| `5` | **只有显式加 `--fail-on-issue` 才有**：所选语向已完整校验、六槽已拍板，但内容里有形与登记形不符（`issues_total>0`）。默认口径是"mismatch 只点名不改 rc"（旧家规），所以不加开关时 rc 仍是 `0` | 读 `ISSUE: <类名> … found=… expected=U+…` 逐条回登记表判两件事：登记形本身要不要改判（人工移键后再 `decide`），还是词形/译文真回退了（改数据）。**`4` 压在 `5` 上**：只要还有语向未完整校验，加不加开关都还是 rc=4 |
| `6` | `fix --apply` 专属（源码里叫 `RC_FIX_UNDECIDED`）：自动改写的**目标形**没有项目拍板依据——内置 `CANONICAL` 默认形**不算**拍板。整轮**零写盘**，前面那些候选行只是现场 | 按 `[NOT DECIDED]` 点名的 `lang × class` 逐条 `punct_registry_init.py decide … --basis '<出处>'` 拍板，再复跑同一条 `fix`。不带 `--registry` 一样 rc=6，这是设计，不是缺参 |
| `4` | PARTIAL：至少一语向未被完整校验（三种病因见 §3.2） | 见 §3.2 表 |

**`BUILTIN_TARGET_FORBIDDEN` 是什么**：`punct_guard` 内置 `CANONICAL` 里**有些格是被人为挖空的**——目前 `th` 的 `ellipsis` 不在内置表里，因为"泰文省略号取 `U+2026` 还是三个点"属**项目口径**，技能无权代拍。模块加载时 `canonical_integrity_guard()` 做三层对账：①内置表自洽；②与主权方对账（AST 直读 `punct_registry_init.py` 的 `SLOT_KINDS`／`SLOT_PATHS`／`NBSP_POLICIES`，
两边定义漂移就报错）；③**禁格逐格钉死**——谁把 `th.ellipsis` 加回内置表（无论加回 `U+2026` 还是 `...`）、或禁令指向一个表里根本没有的格、或禁的类名不在合法类全集里，**import 期直接 `ValueError`，工具当场起不来**。

- 因此看到 `[NOT VALIDATED] th … PARTIAL CLASSES … classes ellipsis absent` 是**设计而非回归**；唯一补法是项目侧 `decide th_TH.ellipsis=<形> --basis '<皇家学会或项目风格档出处>'`，**不是**去技能源码里补一格。
- **读侧同一条红线（2026-10-07 补）**：项目登记表把某**配置依赖类**显式写成 `null` 时，该类的内置兜底形当轮**不当标尺**——不再打印 `expected=U+<内置形>`，改为在 `[NOT LOCKED] <语> 制式键位/码点类未拍板 … 缺槽=<类名>` 里点名（`ellipsis` 现在会被点名）。"整键缺席"的语向仍按内置兜底比对：那是未拍板的另一种写法，但判据没变、且必须点名，**不许拿内置形冒充项目期望值**。
- 想自证这两条不是空转：`python "$SK\vn-termdb\scripts\punct_guard.py" --selftest` 里的 `u3_fail_on_issue_turns_named_mismatch_into_rc5`（含零登记形假对照）、`fix1_unregistered_fix_refuses_to_write_rc6`、`fix1_guard_red_when_th_cell_is_readded`、`b6_explicit_null_ellipsis_suppresses_the_builtin_ruler`（含整键缺席与已拍板两条反向对照）。


### 3.4 `gen_whitelist` 的 `EXIT_REASON=` token 表（K4，2026-10-07：**分流看这张表，不看 rc**）

每轮 stdout **末尾恰好一行** `EXIT_REASON=<TOKEN>[+TOKEN…]`（纯 ASCII，可机读）。rc 只回答"这一轮跑成了没有"，token 才回答"为什么"：

| token | 病因 | rc | 新人下一步 |
|---|---|---|---|
| `OK` | 全绿：名单完整、`--scan` 跑完零命中、tl 语向全被桥表覆盖 | `0` | 继续 |
| `SCAN_HITS` | **内容命中**：`bad_forms` 在译文里打到了 | `1` | 逐条看命中清单改译文／词形，别动建表流程 |
| `MISSING_ARG` | 缺 `--out-dir`：`--dry` 档只**附带登记**（rc 仍由内容定），真写盘档才 rc=3 | `0`／`3` | 补 `--out-dir <项目>\AGENTS\scripts\renpy-translation\tools\out` |
| `DB_ARG_MISSING` | 没给 `--db`（K4 前它混在 argparse 的 2 里） | `3` | 照步 2 建库后回填 |
| `DB_MISSING`／`DB_FORMAT` | 库文件不在／**顶层不是列表**（结构事故） | `3` | `DB_FORMAT` 不许读成"库空所以零命中"——它以前正是这样蒙过覆盖判定 |
| `LANG_MAP_MISSING`／`SCAN_DIR_MISSING` | `--lang-map` 指不到文件／`--scan` 目录不存在 | `3` | 桥表用 `--emit-lang-map` 派生（见步 7）；`--scan` 指向真实 `game\tl` |
| `NOT_COVERED` | 有 tl 语向不在桥表里（**整个目录被跳过，它报的"零命中"不可信**） | `3` | 见 §3.2 与 §4 点位 2 |
| `POLLUTION` | 落点指进技能目录（全机共享） | `3` | 改指项目侧 |
| `USAGE_ERROR` | 未知开关（argparse） | `2` | 照 `--help` 修命令行 |
| `CRASH` | 未预期异常，同轮落 `PARTIAL.json` | `4` | 读本轮回显定位崩在哪一步；**本轮所有"零命中"作废** |
| `EMIT_DERIVED`／`EMIT_ALREADY`／`EMIT_CONFLICT`／`EMIT_BUILTIN_FALLBACK` | `--emit-lang-map` 的四种结局：派生落地／已一致不动／**拒覆盖**／出厂件残缺改用内置兜底 | `0`／`0`／`3`／`0` | 见步 7 与 §7 表 |
| `UNMAPPED_RC<n>` | 有条真错误路径没被点名（fail-closed 自证，正常不该看见） | 原码 | 这是**工具欠账**，报维护者，不许读成"通过" |

`rc=3` 的八种病因**共用一个码却各有各的 token**——selftest 的 `K4k` 把"同 rc 必不同 token"钉成断言，
有人把出口退化成含糊口号就红。消费侧 `audit_all.lang_coverage` 按 `GW_KNOWN_REASONS`／`GW_PASS_REASONS`
fail-closed：**那一行缺失、多于一条、或含未登记 token 一律 FAIL**（改前"库顶层非列表"的一轮 rc=1 被判 PASS，
正是这条标签闸补掉的假绿）。

### 3.5 `audit_all` 的 `EXIT_REASON=` token 表（K4-R5，2026-10-08：**同码 rc 各有各的 token**）

`audit_all` 过去三种不同病因（未知开关／项目根不存在／登记表被污染）**都是 rc=2**，新人无法分流。现补机读通道：每轮 stdout **末尾恰好一行** `EXIT_REASON=<TOKEN>[+附加…]`（纯 ASCII，可机读），**rc 一个数字都没改**（0/1/2/3 含义照 §3 表）——标签是**附加通道**，所以它不可能把真错误挤成静默。
token 全集与源码注释里的 `AA_TOKENS: BEGIN/END` 块**双向对账**（`--selftest` 断言）；那一行缺失／多于一条／含未登记 token，一律判**工具自身缺陷**并强制非 0：

| token | 病因 | rc | 新人下一步 |
|---|---|---|---|
| `OK` | 已执行步全 PASS 或合法 SKIP，pre-flight 也自证过 | `0` | 继续 |
| `STEP_FAIL` | 至少一步 FAIL（真发现或闸门报错） | `1` | 读 SUMMARY 那一行 reason＋对应 `detail_*.txt` |
| `PREFLIGHT_FAIL` | 闸门自证不过 → 本轮所有"零命中"不可信 | `3` | 先修闸门再谈结论 |
| `SELFTEST_PASS`／`SELFTEST_FAIL` | `--selftest` 断言全过／有不过 | `0`／`1` | 见步 8 的 `--selftest` 口径 |
| `HELP_ONLY` | `--help` 只读咨询，压根没跑审计 | `0` | 别把"没跑"读成"跑绿" |
| `USAGE_ERROR` | argparse 用法错（未知开关／缺必需参数）；点名不上的配置病因也归它 | `2` | 照 `--help` 修命令行 |
| `OUTDIR_MISSING`／`OUTDIR_POLLUTION` | 没给 `--out-dir`／落点指进技能目录树（都在建目录之前拦住，本轮零写盘） | `2` | 补参数／把 `--out-dir` 改指项目侧 |
| `PROJECT_MISSING`／`GAMEDIR_MISSING`／`TLDIR_MISSING`／`LANGS_NONE` | **同一个 rc=2 的四种不同病因**：项目根不在／`game/` 不在／`game/tl` 不在／没有语向被选中（`--langs` 打空或被 `--skip-langs` 全摘） | `2` | 逐级往下补：先确认 `$P` 拼对 → 再看 `game\tl` → 再看 `--langs`/`--skip-langs` |
| `REGISTRY_BAD` | **只做附加信号**：免死金牌登记表读不了／指进技能树 → 本轮按 0 条采纳运行（**不参与 rc**，主病因写在前面，如 `STEP_FAIL+REGISTRY_BAD`） | 不参与 | 照 `[REGISTRY]` 行修 `--adjudicated` 落点 |
| `CRASH` | 未捕获异常（rc 与改动前一致，标签只多不减） | `1` | 读 traceback；本轮结论作废 |
| `UNMAPPED_RC<n>` | rc 落进没人命名的空档＝本入口自身缺陷 | 原码 | 工具欠账，报维护者，**不许读成"通过"** |

实测分流（假对照已进 `--selftest`：注入两种不同病因必须给出两个不同 token）：
`--no-such-flag`→`USAGE_ERROR`、缺 `--out-dir`→`OUTDIR_MISSING`、`--project` 指不存在的根→`PROJECT_MISSING`、`--langs` 打空→`LANGS_NONE`、`--out-dir` 指进技能树→`OUTDIR_POLLUTION`（**五者 rc 全是 2，一个没动**）；
登记表被污染→`STEP_FAIL+REGISTRY_BAD`；正常一轮有红步→`STEP_FAIL`；`--selftest` 全过→`SELFTEST_PASS`。

## 4. 新增一门语言：`audit_all` 已接入覆盖判定，但**独立单跑仍不可省**

**两件事都要做。**

**A. `audit_all` 侧（恒定步）**：`lang_coverage` 是 `STEP_ORDER` 里的常设步，内部就用 `gen_whitelist --dry --scan` 做覆盖判定；它属于 `UNBYPASSABLE = ("lang_coverage",)`——`--only` **摘不掉**它（会打印"runs anyway: it is an UNBYPASSABLE gate"），要排除只有一条路：显式 `--skip lang_coverage`，
而那会留下一行诚实的 `SKIP`＋reason。`gen_whitelist` 以 rc=3 拒绝（八种病因照 §3.4 的 `EXIT_REASON=` 分流）或崩溃（rc=4）时，这一步都记 **FAIL**，**不许读成通过**；
**K4 起标签本身也是判据**：那一行缺失／多于一条／含未登记 token 一律 FAIL（fail-closed，`GW_KNOWN_REASONS`）；`--dry` 档缺 `--out-dir`（`MISSING_ARG`）属通过档允许的附带信号，不算病因。

**B. 独立单跑步 6，三条理由**：
1. `lang_coverage` 只给"覆盖／不覆盖"的**裁决行**，不给你逐语命中清单；单跑 `--scan` 才有"哪个文件的哪个词形回退成了哪个旧形"的一手证据。
2. 只有单跑（去掉 `--dry`）才真写盘出 `whitelist.json`／`badforms.json`；`audit_all` 默认 `--allow-write` 关着，它的 `gen_whitelist` 步直接 SKIP，**`mech_lang` 吃的是上一轮的名单**——新语言的词形这一轮根本不生效。
3. 单跑 rc=3 的 `NOT COVERED` 会**点名是哪个 tl 目录不在桥表里**；在 `audit_all` 里它被压成一行 FAIL 的 reason，排障半径大一个数量级。

**新增语言要动的六处点位（5 项目侧＋1 身份库；不靠改技能源码）**

| # | 点位 | 口径 |
|---|---|---|
| 1 | `game/tl/<locale 形>/` 目录本身 | 引擎 `translate <语言码> --empty` 产出；**它是语种探测的事实源**——`punct_registry_init` 与 `audit_all` 的枚举与之逐字同源；**`punct_native --lang all` 另用交集口径（见表下注 ①）** |
| 2 | 项目语言桥表（覆盖 `vn-termdb\scripts\lang_map.json`） | 用 `--lang-map` 注入 `gen_whitelist`／`punct_guard`／`mech_lang`／`audit_all` |
| 3 | 项目术语库该语词条（`termdb.yaml`／`termdb-*.yaml` 的 `forms`） | 用**短码**；改完必须重跑步 6 派生名单 |
| 4 | 项目 `punct_registry.json` 该语键（`--registry` 注入 `punct_native` 与 `punct_guard`） | 未拍板 → **整键缺席**，别填默认形；缺席是响亮失败 |
| 5 | 身份库两席 `<PROFILE_ROOT>/identities/review/vn-review-<短码>.md` ＋ `<PROFILE_ROOT>/identities/translate/vn-translate-<短码>.md`（`PROFILE_ROOT` 缺省 `~/.agents/agent-profile/translate`） | `consistency_check` 的 `MISSING FILE`／`MISSING POINTER`／`NO PROFILE` 查这两处；正文只写这一处，⛔ 往已退役的旧宿主目录补正文 |

| 6 | 身份库本语标点模板＋矩阵＋存档 | 在 `<PROFILE_ROOT>` 按 `templates/new-language-checklist.md` 五步做；`tools/install_seats.py --dest <注册根> --apply` 刷注册存根；`tools/gate_profile.py` 验齐 | 缺 → `consistency` 报 `MISSING FILE`／`MISSING POINTER`，且席位没有本语判据 |

> ① `punct_native --lang all` 是**交集**口径：迭代集＝（内置 `PROFILES` ∪ `--registry` 顶层键）**∩** `game/tl` 实目录，故「内置有档案、项目无该目录」打 `[跳过]` 行，「项目有目录、无档案也无登记」打 `WARN --lang all 未覆盖` 并非 0；**别把 `[跳过]` 那几行读成「项目里有这些语」**。

⚠ **三套语言码口径不许混**：`game/tl` 与 `punct_registry.json` 键＝**locale 形**（`zh_TW`／`es_419`），termdb `forms`＝**短码**（`zhtw`），子代理名＝**无分隔符简写**；匹配一律**精确整名**，"前两字符相同即认"已废除（它会让 `es419` 被 `es` 的号码表吞并出假阳性，而 `zhtw` 反而解析不出配置被记成"零不符"）。
⚠ 内置的 `CANONICAL`／`ACTIVE_LANGS`／`PROFILES`／`LATIN_SAFE_PREFIXES` 只是**兜底**，不得当项目口径；该语的标点剂量／字体／称呼与敬语体系**未在项目登记表／术语库／风格档锁定 → 一律记「挂起·缺项目口径」**，并呈用户拍板，不得由技能默认值代拍。

## 5. 落盘护栏：`punct_native` **去掉 `--dry` 的那一轮**落盘**不走 safewrite**（用之前必读）

**事实**：`punct_native` 的落盘经 `tl_tools.write_tl`，其实现是裸 `open(path,"w",newline="")`——**没有备份、没有原子替换（tempfile＋`os.replace`）、没有写后回读比对、没有失败回滚、没有审计行**。同族里 `punct_guard fix --apply` 则明确委托 safewrite（keep-N 备份＋原子写＋回读比对＋不匹配自动回滚＋追加审计行）。也就是说：**同一次本地化里，改术语库词形有护栏，改译文正文没有。**

**三段式纪律（缺一段就别动手）**
1. **动手前**：把将被改写的每个 `.rpy` 整份复制进项目内留档位（如 `<P>\AGENTS\artifacts\pre-punct-native\<原相对路径>`）。副本必须落在**项目内**——技能目录全机共享，写进去就是跨项目污染。
2. **`--dry` 定数**：把预期改写的**文件数与行数**落成数字（不是"看一眼"），作为第 3 步的比对基准。
3. **落盘后（即「去掉 `--dry` 重跑」那一轮）立刻回读验码点**：对每个被改文件按 `\uXXXX` 统计目标形命中数，与第 2 步的基准核对；**对旧形做区分大小写的归零回扫**（PowerShell `Select-String` 默认大小写不敏感，会给你假归零）。不一致 → 用副本回滚，并把这个分叉登记进项目台账。

⚠ 这是**工具能力缺口**，不是"可以不备份"的许可证。补齐它属脚本侧施工（不在本文档权限内）；文档侧的职责是让你用它时不裸奔。
⚠ 顺带两条同源红线：`--protect-anchor` **禁用**（纯子串匹配，行内含零宽空格或组合字符位序不同就**静默不命中且不报错**，你以为保护了定稿句、实际被改了），定稿句保护一律走 `--protect`（块 id，块不存在会报错）；任何脚本**绝不引入 `fcntl` 文件锁**（Windows 上静默 no-op，比没有更危险）。

## 6. 六个「看起来绿其实没绿」的误读（新人最常踩）

1. **`punct_guard` 打了 `ZERO MISMATCHES` 就当全链干净**：它只覆盖 `--langs` 所选的语向，且**只要有一个语向没被完整校验就给 rc=4 PARTIAL、绝不打印这句**；反过来看到这句也要核"这次 `--langs` 到底覆盖了几语"，以及是不是只跑了 ellipsis 一类。
2. **`mech_scan` rc=0 就当作"没发现"**：它**有无发现都回 0**，发现数只在报告文本里，判级是 `audit_all` 的职责。
3. **`audit_all` 里 `gen_whitelist` 步是 SKIP 就放心**：默认 `--allow-write` 关着，SKIP 是设计；但因此 `mech_lang` 吃的是**上一轮**的 `whitelist.json`——**刚加的术语这一轮不生效**，别把 SKIP 读成"已用最新名单跑过"。
4. **`whitelist.json` 缺档时"系统总会自己找到一份"**：探针**绝不回退**技能目录内的名单（那是他项目残留，2026-10-05 已隔离）；缺档会打 `[MISSING] whitelist.json …` 且 SUMMARY 记 `whitelist=no[MISSING]`。若你看到某份"能跑通的旧名单"，那是**污染**，不是兜底。
5. **`verify.py` 报"剩余空条 0"就当作翻完**：`translate` 产的骨架把每槽**预填成源文**，空串恒为 0，这个判据本身是废的；未译一律按「译文逐字节==原文」数，且必须双通道（say ＋ strings），`unverified` 与 `coverage_gap` 缺省即 FAIL。
6. **`font_coverage` rc=0 就当作"该语不缺字"**：它默认告警模式**恒 0**、不解析 `translate <lang> style` 块覆盖、不读 `renpy.config.font_name_map` 别名——按 style 块覆盖过字体后，告警字体与实际渲染字体**会脱节**。缺字结论属**项目侧事实**（须逐项目核），本文件不代你下，也不许把它抄进别的项目。


## 7. 文档提到过的注入物/产物：谁生产、落在哪（2026-10-07 清点）

照抄文档最容易死在"这条路径谁写的"上。下表**逐个实测过生产者在不在盘上**，凡技能侧管不到的都明写由谁生产。

| 路径（项目侧） | 生产者 | 缺了会怎样 |
|---|---|---|
| `$P\AGENTS\renpy-translation\termdb.yaml` | 步 2 `termdb_init.py init` | `audit_all` 报 `db=none cause=not-built`；`gen_whitelist`/`punct_guard` 无词形可查 |
| `$P\AGENTS\docs\punct_registry.json` | 步 3（空模板）或步 3b（`--recommended`）`punct_registry_init.py init`；追加走 `decide` | `--registry` 指向不存在的表 → `punct_native`/`punct_guard` rc=2 `[MISSING]` |
| `$P\AGENTS\docs\lang_map.json` | **`gen_whitelist.py --emit-lang-map`（K7；旧口径"无生产者——人手写"作废）从技能侧逐字节派生；`audit_all --allow-write` 自动跑这一步** | 重跑同内容 → `[ALREADY]`；已有不同内容 → `[CONFLICT]` rc=3 拒覆盖；指进技能目录 → `[POLLUTION]`；不加 → 技能桥表兜底；指不到 → `LANG_MAP_MISSING`；认不到 tl 目录 → `NOT COVERED` |
| `$P\AGENTS\scripts\renpy-translation\tools\out\whitelist.json`／`badforms.json` | 步 6 **去掉 `--dry`** 的那一轮 `gen_whitelist.py`。`audit_all` 默认 `--allow-write` 关着，它的 `gen_whitelist` 步是 SKIP，**不会替你写盘** | `mech_lang` 打 `whitelist=no[MISSING]`；探针**绝不回退**技能目录里的旧名单（那是他项目残留） |
| `…tools\out\PARTIAL.json` | `gen_whitelist.py` 崩溃自证（rc=4）时落下，下一轮跑完整**自删** | 它在＝上一轮半成功，本轮"零命中"不可信 |
| `$P\AGENTS\artifacts\audit\SUMMARY.txt`／`.json`／`detail_*.txt` | 步 8 `audit_all.py --out-dir` | `--out-dir` 缺失或指进技能目录 → rc=2 `[MISSING]`/`[POLLUTION]`，零写盘 |
| `<PROFILE_ROOT>/identities/{review,translate}/vn-{review,translate}-<短码>.md` | **不在技能侧**——身份库维护、技能只核查；缺席先按 `templates/new-language-checklist.md` 补两席，再跑 `<PROFILE_ROOT>/tools/install_seats.py --dest <注册根> --apply` 刷存根 | `consistency` 步报 `MISSING FILE`／`MISSING POINTER`／`NO PROFILE` |
| `_safewrite_backup\*`／`_safewrite_audit.jsonl` | `safewrite`，**只有 `punct_guard fix --apply` 走它** | `punct_native` 落盘不产这些文件——它没有护栏，照 §5 三段式自带副本 |
