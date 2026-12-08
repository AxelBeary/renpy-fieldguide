# 工具用法：命令与参数配方

触发条件：要建库骨架、跑结构自检、按编号/词形检索术语、生成白名单与错字报警、跑防回退扫描，或做易变码点扫描/修复时，来这份查完整命令行与参数。
适用范围：本技能 scripts/ 下 termdb_init.py、gen_whitelist.py、punct_guard.py 三个脚本；`--db` 传术语库路径（可传目录），`--scan` 传译文目录，`--langs` 限定语言码，`--out-dir` 传生成物落点（项目本地；真写盘必填，指技能目录即 `[POLLUTION]` rc=3，漏传即 `[MISSING]` rc=3）。`gen_whitelist.py --selftest` 与 `termdb_init.py selftest` 是这两脚本的反证夹具。punct_guard 的 safewrite 写盘护栏与姊妹技能 renpy-vn-translation 的 apply.py 同一口径。
失效条件：三脚本 CLI 参数改名或语义变更、safewrite 备份/审计默认路径或覆盖变量（RVT_BACKUP_DIR/RVT_AUDIT_FILE）调整时本配方失效 ｜ 复核到期：绑 SDK 8.5.3 ｜ 180 天

```bash
# 建库骨架（幂等，不覆盖既有库）
python scripts/termdb_init.py init path/to/termdb.yaml

# 结构自检：字段级校验 + 重复 id + 多变体缺 scope + 同语同形跨条目冲突
python scripts/termdb_init.py check path/to/termdb.yaml

# 自检器自身的坏样本（缺字段/重复 id/非法 type|status/多变体缺 scope/同形跨条目/
# 空词形/bad_form 是合法词形子串 都必须报错，另含合规库与豁免登记两向不误伤）
python scripts/termdb_init.py selftest

# 检索：按编号/中文/任意语言词形模糊查（输出人话摘要）
python scripts/termdb_init.py find path/to/termdb.yaml 冈格尔

# 生成白名单与错字报警（默认收录库内出现的全部语言，可用 --langs 限定）
# 注意：真写盘必须 --out-dir 指项目本地；指技能目录（全机共享）即 [POLLUTION] rc=3
python scripts/gen_whitelist.py --db path/to/termdb.yaml \
    --out-dir <项目>/AGENTS/scripts/renpy-translation/tools/out

# 生成 + 防回退扫描
python scripts/gen_whitelist.py --db path/to/termdb.yaml \
    --out-dir <项目>/AGENTS/scripts/renpy-translation/tools/out --scan path/to/game/tl

# 只读档（别名 --scan-only）：只做名单统计与命中报告，零写盘，可安全并发跑
python scripts/gen_whitelist.py --db path/to/termdb.yaml --dry --scan path/to/game/tl

# 易变码点扫描（默认 scan 只报告，绝不写盘）：查术语库登记词形的码点是否符合各语 canonical
python scripts/punct_guard.py scan --db path/to/termdb.yaml --langs fr,ko

# 码点修复（先干跑看 diff，加 --apply 才写）：写盘一律走共用 safewrite 护栏——
# 写前备份 keep-N + 原子写 + 回读比对 + 失配自动回滚 + append-only 审计行；BOM/CRLF 保真。
# 备份/审计默认落 <工程根>/AGENTS/artifacts/_safewrite_backup/ 与 _safewrite_audit.jsonl
# （与 apply.py 同一口径；绝不落 game/ 与工程根），可用 --backup/--audit 或环境变量
# RVT_BACKUP_DIR/RVT_AUDIT_FILE 覆盖；--keep N 调保留份数、--no-tmp 走直写退路、
# --safewrite-dir 指定 safewrite.py 所在目录（默认从姊妹技能 renpy-vn-translation 自动定位）。
python scripts/punct_guard.py fix --db path/to/termdb.yaml --langs fr --apply

# 零命中前必先自证能命中（内置坏样本，不依赖任何项目文件）
python scripts/punct_guard.py --selftest
```
## 退出码分流、项目侧注入与同盘纪律（2026-10-06 现读源码复核；G6/G4/G2/G8 落地）

### 1. 本技能三支脚本的 rc（**数字跨脚本不统一，分流读标签**）

| 脚本 | 0 | 1 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| `termdb_init.py` | 通过（**`init` 撞已存在只打印"已存在，不覆盖"，也是 0**） | `check` 有结构问题／`find` 未命中／`术语库不存在` | — | — | — | — |
| `gen_whitelist.py` | 名单产出完整 ＋ `--scan` **真跑完**零命中 ＋ `game/tl` 各语目录全被桥表覆盖 | `--scan` **真跑完且有错字命中**（内容问题，产物完整） | `[MISSING]` 无 `--out-dir`／`[POLLUTION]` `--out-dir` 指进技能目录／`NOT COVERED` 有 tl 语向不在桥表 | `[CRASH]`＋`[PARTIAL]`：中途异常中止，打印"已完成／未完成清单"，并在 `--out-dir` 落 `PARTIAL.json`（下一轮跑完整自删） | — | — |
| `punct_guard.py` | 所选语向**全部真校验过**（仍可能列出 mismatch；mismatch 从不影响 scan 的 0） | `--selftest` 有 FAIL／一般性错误（含 `[ERROR] termdb not found`） | `[MISSING]` 注入文件不存在／`[REGISTRY]` 登记表空串·null·未知类 → **整轮拒绝** | 至少一语向**没被完整校验** → PARTIAL，此时**绝不打印 `ZERO MISMATCHES`** | 仅在显式 `--fail-on-issue` 且 `issues_total>0` 时才 5（§2b） | `fix` 模式写入侧缺项目拍板 → `[NOT DECIDED]`，**一字节不写**（§2b） |

**读法纪律**：`gen_whitelist` 的 1 与 4 曾被合成一个 1（崩溃冒充"命中"，且崩在写盘之后不留痕），现已严格分开；看到 4 **不得**引用本轮任何"零命中/全绿"结论，也不得把可能只生成了一半的 `whitelist.json` 喂给 `mech_lang`。

### 2. `punct_guard` rc=4 的三种病因与补救（**全在项目侧补表，不再要求改技能源码**）

| stdout 标签 | 含义 | 补救 |
|---|---|---|
| `NO LANG_MAP` ＋ `[BRIDGE]` | 该语言码不在桥表，路由都没解析出来 | 项目侧还没有桥表就先跑**生产者** `gen_whitelist.py --emit-lang-map <项目>/AGENTS/docs/lang_map.json`（见本节末「桥表的生产者」段），再 `--lang-map` 注入那份；或改用桥表认识的码 |
| `NO CANONICAL`（常与 `[REGISTRY][SKIP]` 同现） | 内置 `CANONICAL` **故意短**（`it`/`es_419` 之类压根不在里面）；或项目登记表该语键**没带 `basis`／`status` 不是 `decided`**，因而没被采纳 | 项目 `punct_registry.json` 给该语补齐拍板键（`basis` ＋ `status:"decided"`），`--registry` 注入 |
| `PARTIAL CLASSES` ＋ `missing=<类名>` | 该语只拍板了**部分**码点类（例如只有 `ellipsis`），合并出的配置仍缺类 | 把缺的那一类也拍板进表。**这是"只拍一类不许当整语已校验"的诚实约束，不是 bug** |

**补救命令的形态**（旧版这里给的是"原样复跑 `scan --db X --langs all --layer termdb`"，而 `all` 自己就把没配置的语拉进来 → **自引用循环**，复跑仍 rc=4；那条走不通的路已作废）：

```
python scripts/punct_guard.py scan --db <项目>/AGENTS/renpy-translation/termdb.yaml --langs all --layer termdb --registry <项目>/AGENTS/docs/punct_registry.json --lang-map <项目>/AGENTS/docs/lang_map.json
```

`--lang-map` 现况（2026-10-06 现读源码）：`gen_whitelist`／`punct_guard`／`mech_lang`／`audit_all`／`punct_registry_init` **五个入口都有**，一律**精确整名匹配**（"前两字符相同即认"已废除）。内置 `CANONICAL`/`ACTIVE_LANGS`/`PROFILES` 只是兜底，**不得当项目口径**；该语制式**未在项目登记表锁定即落「挂起·缺项目口径」**。

**桥表的生产者（K7，2026-10-07 实跑 `--help` 与现读源码核对）**：技能侧 `scripts/lang_map.json` 是**只读源**（出厂口径），派生只往外拷、不许写回它——落点指进技能目录即 `[POLLUTION]` rc=3 且目标不创建。
项目侧 `<项目>/AGENTS/docs/lang_map.json` 由生产者逐字节派生：`python scripts/gen_whitelist.py --emit-lang-map <项目>/AGENTS/docs/lang_map.json`（单跑不读 `--db`／`--lang-map`／`--scan`，跑完即退；该参数已进 `gen_whitelist.py --help`）。
落点四种状态各怎么读：`[DERIVED]` rc=0＝本轮派生落地；`[ALREADY]` rc=0＝项目侧已与技能侧一致、一字节未改（同内容复跑，幂等）；`[CONFLICT]` rc=3＝项目侧已存在且**内容不同**，派生**绝不覆盖**（项目口径优先：要么承认它确有自定义口径、不再派生，要么人工核对后删掉该文件复跑同一条命令）；`[POLLUTION]` rc=3＝落点指进技能目录，拒绝写入。
总链路：`audit_all` 的恒定步 `lang_coverage` 只在**给了 `--allow-write` 且项目侧尚无该文件**时自动跑上面那条派生；只读档一个字节不写，只把同一条命令原样报进报告（`--lang-map`／`--allow-write` 帮助行见 `audit_all.py --help`）。

### 2b. `punct_guard` rc=5 与 rc=6（2026-10-06 FIX-1 新增 6；旧文档只记到 4）

| rc | 标签 | 含义 | 处置 |
|---|---|---|---|
| 5 | `--fail-on-issue` | 显式开关把"与登记形不符"从纯报告升成闸门；不加开关时 mismatch 从不影响 scan 的 0 | 按 mismatch 清单改稿，或复核登记形本身拍错了没 |
| 6 | `[NOT DECIDED]` | `fix` 模式（`--apply` 与 dry-run **同样**）里某个"语向 × 可写类"（`apostrophe`／`ellipsis`）的**自动改写目标形没有项目拍板依据**——内置 `CANONICAL` 默认形**不算**拍板依据 | 整轮**拒绝写盘**（一字节不动，且**不打印"干净"**），按通道给补救 ↓ |

**补救分两条通道**（现读主权方 `SLOT_KINDS`/`SLOT_PATHS` 与 `punct-registry-schema.md` 对账得出，不是分类癖）：
`ellipsis` 是主权六槽之一（`kind=form`），`punct_registry_init.py decide --decide '<语>.ellipsis=U+XXXX[.n]' --basis '<出处>'` 可直接执行；
`apostrophe`／`nbsp` 是 `punct_guard` 的键位却**不在六槽里**，主权方 `if slot not in SLOT_KINDS` 直接拒——`decide` 写不了它们，
只能**手写** `"apostrophe": "\uXXXX"` 进该语条目（照样要带 `basis` ＋ `status:"decided"`）。工具把跑不通的命令抄给用户就是假绿，
所以这两种补救的文本形态**必须不一样**。

**为什么要有 6**（泰文省略号事故，台账 `FIX-1-泰文省略号内置反向缺陷.md`）：旧版内置 `CANONICAL["th"]["ellipsis"]`
写的是 `\u2026`，而官方（ราชบัณฑิตยสถาน《หลักเกณฑ์การใช้เครื่องหมายวรรคตอน》 พิมพ์ครั้งที่ ๗，หน้า ๒๘-๓๐）
要的是**三个 `U+002E`** —— 谁跑 `--fix --apply` 就把全篇合法形改成非法形，**归一方向与规范相反**。现版：
① 那一格从内置表**摘除**（"摘格不摘条"，泰文 SARA AM 等其余检测照常活着）；② 判据改为**目标形驱动、双向对称**
（登记三点→抓 `\u2026`，登记 `\u2026`→抓三点，方向永远跟着登记表走）；③ 写入侧 rc=6 闸门；④ import 期
`canonical_integrity_guard()` 把内置表钉死（表内自洽 ＋ 与主权方三张表逐字对账 ＋ 禁格清单），改坏即装载即红。
`[FILL]` 打印的**形状模板示例值也已全部换成 `\uXXXX` 占位**——带真字形的模板本身就是第二个伪拍板源。

### 3. 同盘 cwd 纪律（跑本技能任何脚本前）

```
Set-Location (Split-Path <项目根> -Qualifier); Set-Location <项目根>
```

Windows 上跨盘 `os.path.relpath` 直接 `ValueError`。旧版 `gen_whitelist` 正是这样崩在**写盘之后**、不留任何 `[PARTIAL]` 痕迹，且崩溃与"扫出命中"同为 rc=1——那是新人最先踩的坑。现版已把命中行路径改为**相对 `--scan` 根**（报告头打印扫描根绝对路径）并新增 rc=4，但**打印相对路径的脚本不止一个**，同盘纪律照旧保留。
（PowerShell 里别用 `cd /d`——那是 cmd 语法，会报"找不到接受自变量的位置参数"。）

### 4. 新增一门语言：`gen_whitelist --scan` **必须独立单跑**

`audit_all.py` 已把覆盖判定接进恒定步 `lang_coverage`（内部就是 `gen_whitelist --dry --scan`，属 `UNBYPASSABLE`，`--only` 摘不掉，只能 `--skip` 且留一行诚实 SKIP＋reason）。**但独立单跑仍不可省**：①恒定步只给"覆盖/不覆盖"的裁决行，不给逐语命中清单；②`audit_all` 默认 `--allow-write` 关着，`mech_lang` 吃的是**上一轮**的 `whitelist.json`，新语言的词形这轮不生效；③单跑 rc=3 的 `NOT COVERED` 会点名是哪个 tl 目录不在桥表里，排障半径小一个数量级。命令形态与五处点位清单见 `../renpy-vn-translation/references/first-run.md` §4。

