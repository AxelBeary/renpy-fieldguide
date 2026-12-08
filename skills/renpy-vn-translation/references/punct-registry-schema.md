# `punct_registry.json` 字段字典（懒加载一页）

> 什么时候读它：新项目要建标点登记表、要改某门语言的拍板形（省略号／引号对／破折号／制式空格）、
> 或读取侧报 `[NOT LOCKED]` / `WARN …（未锁定）` / `punct_native` 报 `[!] 登记表 …` / `WARN … 拒绝落盘` 时。日常施工不必常驻。
> 唯一事实源位置：`<项目>/AGENTS/docs/punct_registry.json`（`audit_all.py` 按 `<项目>/AGENTS/docs/` 自动探针，
> `punct_native.py` 靠 `--registry` 传路径，技能目录里**不放**任何项目的值）。

## 1. 谁消费这份表

| 消费者 | 吃哪个键 | 用途 |
|---|---|---|
| `scripts/punct_native.py --registry` | 逐语 `ellipsis`（只这一槽） | 译文层省略号归一的目标形；**登记形覆盖内置 `PROFILES`** 并打印是否覆盖。槽未拍板（`null`／缺槽／整语无档）→ 打 `WARN … 未在项目登记（未锁定）… 不回退内置 PROFILES 默认形` + 附确切 `decide` 补键命令 + 拒绝落盘、退出码非 0 |
| `scripts/punct_registry_init.py` | 全部六槽（生成＋就地追加＋校验） | 空模板生成（`init`）、拍板注入（`init --decide` 建表时 / `decide` 子命令往已有表**就地追加**）、结构校验（`check`）、两向自检（`selftest`）。**槽位主权方**：`SLOT_KINDS`／`SLOT_PATHS`／`NBSP_POLICIES` 定义在本脚本，读取侧按同一批键名取值；模板对**所有槽零预填**（键在、值 `null`），`decide` 只把用户显式点名的那一槽写成实形 |
| `vn-localization-audit/scripts/wiring_check.py`（M20） | 全部六槽 + `basis` / `status` | 接线核查：无消费者的字段会报 `UNWIRED`，这是**有意的留痕**，不是缺陷。它只认 `data = json.load(f)` 这条直接赋值链上的**字符串常量键**读取——写成 `json.load(f) or {}`（BoolOp）或只遍历 `sorted(data.items())` 都会断链，于是字段明明被读了仍判 `UNWIRED`（这就是"字段无处可查"的机器可读形态，读取侧已按此写法固定） |
| `scripts/verify_gate.py` / `audit_all.py` | 文件在场性 | 缺文件 → `wiring_check` 记 `SKIP`（有 reason，计入 skip_count，绝不静默当通过） |
| `vn-termdb/scripts/punct_guard.py --registry`（2026-10-05 起；`--lang-map` 另注桥表） | 逐语 `ellipsis`／`apostrophe`／`nbsp` ＋ 制式三键 `quotes`／`dashes`／`spacing` ＋ `basis` ＋ `status` | 作为 **CANONICAL 覆盖层**注入：键**必须同时带 `basis` 与 `status:"decided"`** 才被采纳，否则打 `[REGISTRY][SKIP]` 不注入、该语仍算未校验（rc=4）；非法定形／未知子槽／未知类／空串 → `[REGISTRY]` **整轮拒绝** rc=3；`null`／空数组／整键缺席 → **未拍板**：不拒、不报错，打 `[NOT LOCKED]` + 每语一条合并 `decide` 命令，**绝不拿内置 `CANONICAL` 的默认形当锁定形去比对**（内置形属伪锁定源）；已拍板的槽严格比登记形（`quote_not_in_registered_form`／`dash_not_in_registered_set`／`spacing_before_high_punct_*`／`nbsp_policy_violation`，全部 report-only，`fix` 模式不自动改）；只拍部分类时该语仍报 `PARTIAL CLASSES missing=…`——**补键不等于补完**；`--require-locked` 可把制式槽未拍板的语向也算进 rc=4 严格档；**`th` 的 `ellipsis` 一格已不在内置 `CANONICAL` 里**（官方 ราชบัณฑิตยสถาน พิมพ์ครั้งที่ ๗ หน้า ๒๘-๓๐ 要三个 `U+002E`，旧内置 `\u2026` 与规范反向 → FIX-1 摘格），泰文省略号只能由本表拍板；`fix` 模式的**改写目标形只认登记形**，未登记即 `[NOT DECIDED]` rc=6 且一字节不写；本脚本的 import 期 `canonical_integrity_guard()` 与本表主权方 `SLOT_KINDS`/`SLOT_PATHS`/`NBSP_POLICIES` 逐字对账，内置表若冒出本 schema 没有的语项／类名即装载即红。另注：`apostrophe`／`nbsp` 是 `punct_guard` 键位却**不在六槽里**（`decide` 写不了，只能手写进 JSON），补救命令按通道分开给 |
| `vn-localization-audit/scripts/punct_normalize.py --registry`（写入侧，2026-10-06 起） | `--mode quotes` 吃 `quotes.outer`；`--mode ellipsis` 吃 `ellipsis` | 批量写（`--apply`）要求**那个具体槽位**已拍板：实形才写，`null`／空数组／缺槽／整语无档／`status` 非 `decided` 一律拒绝落盘 + 给补键命令 + 退出码非 0；命令行 `--open/--close` **无内置默认值**，给了就必须与登记形一致（不一致＝拿未拍板形夹带改写，拒写）；空串值 → rc=2；未拍板时 `--mode quotes` 降级为只统计（报可配对行数，不拿任何默认形改写） |

## 2. 键与字段

| 键 | 类型 | 必填 | 语义 |
|---|---|---|---|
| `_comment` | str | 建议 | 契约说明。`_` 前缀键被 `punct_native.load_registry` 整条跳过，工具不会当它是语言 |
| `_usage` | str | 建议 | 生成/注入/复检三条命令的现跑写法 |
| `_pending` | str[] | 是 | **待拍板语言的 tl 目录名数组**（人读；工具不据此改任何行为） |
| `<tl 目录名>` | obj | 拍板后 | 键名必须**逐字等于** `game/tl/<目录名>`（如 `zh_TW`、`es_ES`、`pt_BR`）：`punct_native` 用它直接拼路径，写成短码或连字符形（`zhtw`/`zh-TW`）会拼不出目录 |
| ├ `ellipsis` | str | 可选（未拍板写 `null`） | 该语省略号锁定形。取值只允许由 `--decide <语>.ellipsis=U+XXXX[.n]`（或 `\uXXXX`）显式注入（`chr(int(hex,16))` 构造，可带重复次数：`U+2026.2` ＝ 双字符形） |
| ├ `quotes` | obj | 可选（2026-10-06 新增） | `{"outer": [开, 闭], "inner": [开, 闭]}`：每一枚是**两个单码点字符**的数组；`outer`／`inner` 各自独立拍板，没拍板的那一枚写 `null`（不是省略键、不是空数组之外的任何东西） |
| ├ `dashes` | arr | 可选（2026-10-06 新增） | **允许形集合**而非单一锁定形：如 `["\u2014", "\u2015"]`；比对时只点名集合外的长破折号／连接号（`U+2013/2014/2015/2212`），**半角 `-`（U+002D）刻意不在探针面内**——它无处不在，纳入只会造反向假红。空数组＝未拍板 |
| ├ `spacing` | obj | 可选（2026-10-06 新增） | `{"before_high_punct": 形或字符串 "none", "nbsp_policy": 枚举}`。前者是高标点（`!?;:%·…`）前的制式空格形，字面量 `"none"` ＝ **拍板了"不留空"**（与 `null` 未拍板正好相反）；后者只接受 `keep_nbsp｜keep_narrow_nbsp｜keep_plain_space｜as_is`（`as_is` ＝ 拍板"不干预"，同样是已拍板） |
| ├ `basis` | str | 有槽被拍板时必填 | 拍板出处（glossary 条目号/会议记录/风格档节名）。**没有出处的拍板不算拍板**：`punct_guard` 侧 `[REGISTRY]` 拒，`punct_native` 侧只打提示不登记 |
| └ `status` | str | 可选 | `decided` / `proposed-pending-user`。**现有按语消费者**（旧述"无按语消费者"已作废）：`punct_guard` 只把 `status:"decided"` 的条目摄取进覆盖层；`punct_normalize --apply` 遇非 `decided` 直接判未锁定（形再实也不写） |

### 2.1 制式键位逐字定义（2026-10-06 新增，可选；不填就是未拍板）

一枚完全拍板过的条目长这样（`check` 要它纯 ASCII，所以引号/破折号/空格一律转义写）：

```json
{
  "_comment": "null ＝ 未拍板（不是禁用）；要拍板请走 punct_registry_init.py decide",
  "fr_FR": {
    "ellipsis": "\u2026",
    "quotes": {"outer": ["\u00ab", "\u00bb"], "inner": ["\u2018", "\u2019"]},
    "dashes": ["\u2014"],
    "spacing": {"before_high_punct": "\u00a0", "nbsp_policy": "keep_nbsp"},
    "basis": "glossary 拍板 41（法式间距与引号对）",
    "status": "decided"
  }
}
```

逐槽拍板命令（`decide` 子命令，**就地只改点名的那一槽**，其余槽保持 `null`）：

```
python punct_registry_init.py decide --registry <登记表> --tl <项目>/game/tl \
    --decide 'fr_FR.quotes.outer=\u00ab,\u00bb' --basis 'glossary 拍板 41'
python punct_registry_init.py decide --registry <登记表> --tl <项目>/game/tl \
    --decide 'fr_FR.dashes=\u2014' --basis 'glossary 拍板 41'
python punct_registry_init.py decide --registry <登记表> --tl <项目>/game/tl \
    --decide 'fr_FR.spacing.nbsp_policy=keep_nbsp' --basis 'glossary 拍板 41'
python punct_registry_init.py decide --registry <登记表> --tl <项目>/game/tl \
    --decide 'fr_FR.spacing.before_high_punct=\u00a0' --basis 'glossary 拍板 41'   # 拍板"不留空"则写 =none
```

读取侧行为契约（这三句对引号/破折号/空格**现在真的可执行**了——旧 schema 只有 `ellipsis` 一枚键位，
所以"去查登记表"对那三类无处可查）：

- 已拍板 → 严格按登记形比对／改写；未拍板 → 报"未锁定" + 点名该补哪一键 + 给出上面那条确切命令；
- 未拍板时**不得**回退技能内置 `PROFILES`／`CANONICAL` 的默认形（那是伪锁定源），也不得反过来把"未拍板"读成"该语禁用"；
- 任何一槽拿到**逐字空串** `""` → 数据事故，装载即拒（rc=2／rc=3），不允许它走到改写那一步。
  但**空白字符不是空串**：`U+00A0`／`U+202F`／`U+2009` 正是 `spacing.before_high_punct` 最常见的合法拍板形
  （法语在高标点 `;` `!` `?` 前强制不换行空格）——三家判据一律逐字比 `== ""`，**绝不得用 `.strip()` 判空**。

## 3. 三条硬规则（违反即报错，不是风格建议）

1. **码点一律 `\uXXXX` 转义，文件必须纯 ASCII。** 例：`"ellipsis": "\u2026"`、`"\u2026\u2026"`、`"..."`（ASCII 三点原样写）。
   校验器 `punct_registry_init.py check` 见到任何非 ASCII 字节即 `rc=1`。理由：字面量形在等宽终端／diff／复制粘贴里
   与 `\u00b7`、`\u2027`、全角点等近形字**肉眼不可辨**，一旦抄进别处就是不可追的码点事故。
2. **槽位三态（旧的"禁用一门语言 ＝ 整键缺席"说法已作废，它就是把"未拍板"读成"禁用"的那句话）。**
   - **实形**＝已锁定：读取侧严格按它比对，写入侧才允许落盘。
   - **`null`／空数组／`{}`／该槽缺席／整语键缺席**＝**未拍板（未锁定）**：读取侧打 `[NOT LOCKED]`（或
     `WARN … 未在项目登记（未锁定）`）并给出确切 `decide` 补键命令，写入侧拒绝落盘、退出码非 0（fail-closed）；
     **不得回退内置 `PROFILES`／`CANONICAL` 的默认形去猜**（伪锁定源，档案已明令排除）。同一份判定在三家逐字同构：
     `punct_registry_init.slot_undecided()` / `punct_guard.ingest_registry_slot()` / `punct_normalize.slot_state()`。
   - **`""` 空串不属三态**，是**数据事故**（归一正则会把全篇该标点整段**删掉**，不报错、不留痕；2026-10-05 实测）：
     装载即点名拒收（`punct_normalize` rc=2／`punct_guard` `[REGISTRY]` rc=3／`punct_registry_init` `check`、`decide` 前置校验 rc=1）。要待拍板请写 `null`，不是写空串。
     ⚠ 判据是**逐字空串**，不是"去空后为空"：`spacing.before_high_punct` 的合法形常常就是一个空格类字符
     （法语 `U+00A0`／`U+202F`）。旧版 `validate()` 拿 `not v.strip()` 判空，把法语必需的不换行空格误判成"空串"，
     于是 `decide` 在进 `[CONFLICT]` 判定之前就 rc=1 拒整张表——那等于这一槽**永远拍不了板**（2026-10-06 变异反证实跑仍现场）。
   - `null` 不得崩（早先版本会走到 `re.sub(ELL+"+", None, ln)` → `TypeError`，已修并由 `null` 不崩的回归断言兜住）。
   - **“这一语不参与本轮施工”由 `--lang`／`--langs` 的选择表达**，不由登记表里的缺席表达；登记表里的缺席只有一种含义：没拍板。
3. **绝不预填任何逐语默认字形（新键位同样零预填）。** 没被 `--decide` 点名的项目，模板顶层只允许出现
   `_comment/_usage/_pending`；一旦有语被拍板，它的骨架是
   `{"ellipsis": null, "quotes": {"outer": null, "inner": null}, "dashes": null, "spacing": {"before_high_punct": null, "nbsp_policy": null}, "basis": null, "status": "decided"}`
   ——**键全在、值全 `null`**，`_comment` 里写明"null＝未拍板，不是禁用"。预填检测器 `prefilled_unrequested_slots()`
   把这条钉成可执行不变量：任何不在本次显式拍板集合里却带实形的槽 → 点名报错（模板预填＝替用户拍板）。
   另有源码级硬断言 `assert chr(0x2026) not in open(__file__).read()`（`punct_registry_init.no_preset_glyph()`，`main()` 起手即跑，`selftest` 再跑一遍）；
   `punct_normalize.py` 自己的 `selftest` 再补一条：源码里不得出现任何内置引号字形，且 `--open/--close` 必须 `default=None`。
   来历（历史事件，非现状数字）：2026-09-03 之前，某项目 es/pt/th/ko 四语的内置默认档案与该项目拍板形冲突，
   `--lang all --dry` 实测改写 **420 行**定稿句（es 148／pt 150／th 105／ko 17）；根因就是"档案里带了默认形"。
   现行保护：未登记即拒落盘（`punct_native` T1 拍板①，2026-09-03），登记形与内置不一致时以登记为准并打印覆盖行。

## 4. 语种探测口径（不许另造一套）

`sorted(d for d in os.listdir(tl) if os.path.isdir(...) and d not in ("None","cache") and not d.startswith((".","_")))`
——与 `audit_all.py` 的语言探针**逐字同源**；`punct_native.py` 的 `--lang all` 是**交集**口径：迭代集＝（内置 `PROFILES` ∪ 本表顶层键）∩ 上面这个枚举的结果，故「内置有档案但项目无目录」的语向只打 `[跳过]`，「项目有目录但无覆盖」的打 `WARN --lang all 未覆盖` 并非 0（真值口径由 punct_native selftest 的 `lang_all_enumeration_is_profiles_union_registry_intersect_tl` 钉住）。
未拍板者不给键，于是"新建项目第一步"必然是响亮失败而不是静默通过。

## 5. 与语言码桥表 `lang_map.json` 的关系

- 本表的**语言键只用 locale 形**（＝`tl/` 目录名）。术语库 `termdb.yaml` 的 `forms` 键只用短码（`de`/`pt`/`zhtw`），
  两者之间由 `~/.agents/skills/vn-termdb/scripts/lang_map.json`（技能侧＝出厂事实源）显式桥接；
  项目侧副本**有生产者（K7，2026-10-07）**：`gen_whitelist.py --emit-lang-map <项目>/AGENTS/docs/lang_map.json` 逐字节只读派生，再用 `--lang-map` 注入覆盖（旧口径"项目侧由人手写"已作废；同内容重跑 `[ALREADY]`、已有不同内容 `[CONFLICT]` 拒覆盖）。
- **`punct_guard` 打的 `[NOT LOCKED]` 补键命令，目标键一律取登记表自己的键名**（`_registry_key_for(lang)`，命中不了才退回短码）。
  2026-10-06 变异反证实跑抓到旧写法直接拿 termdb 短码 `fr` 生成命令，而表键实为 `fr_FR`：照提示执行会给一个
  没人读的 `fr` 条目拍板并 rc=0——"按档案去查表、按提示去补键"反而做错事的假绿。selftest 的
  `u3_not_locked_command_targets_the_registry_own_key` 钉住这条（要求模板里的键以 `fr_FR.` 起、decide 后
  `fr_FR.quotes.outer` 落地且顶层不得出现裸 `fr`）。
- 做**码点/词形比对的**三个机械消费点（`gen_whitelist.LANG_DIR`、`punct_guard` 的语言码判定、`mech_lang.load_terms`）**一律精确整名匹配**；`--lang-map` 注入口现读源码共**五处**（另加 `audit_all`、`punct_registry_init`）；
  旧的"前两字符／`startswith` 相同即认"已废除——实测它会让 `es419` 被 `es` 的引号码表吞并（假阳性），
  而 `zhtw` 反而解析不出 `zh_TW` 配置（静默跳过，被记成"零不符"）。
- `punct_guard.CANONICAL` 是**术语库登记层**（撇号/引号/破折号/NBSP）的事实源，键形混用（`en`/`pt_BR`/`zh_TW`）；
  它与本表（译文层省略号）互不覆盖：想拍板"葡文引号用 ``\u201c\u201d``"已可由项目侧 `--registry`／`--lang-map` 注入覆盖层（2026-10-05 起；内置 CANONICAL 是**故意短的兜底表**，`it`/`es_419` 之类压根不在里面），"必须改技能源码"这条**作废**。
  本表自 2026-10-06 起承载**六槽**（`ellipsis`／`quotes.outer`／`quotes.inner`／`dashes`／`spacing.before_high_punct`／`spacing.nbsp_policy`），
  引号／破折号／制式空格这三类从"无处可查"变成"有键可查"——但新三类**只由登记表驱动**比对（内置 `CANONICAL` 属伪锁定源，不得当基准），
  未拍板就打 `[NOT LOCKED]`。缺类该语仍保持 rc=4（`PARTIAL CLASSES missing=…`），**补键不等于补完**。
  另：`scan` 的默认口径是"mismatch 只点名不改 rc"（旧家规，不许默认破）；要把点名升成闸门就显式加
  `--fail-on-issue` → 只要 `issues_total>0` 就 **rc=5**（语向已完整校验、槽已拍板，仅形不符）。
  两点别误读：①`audit_all.py` 的 punct_guard 步骤**不传这个开关也已经拦形不符**（它在 rc=0 后仍 parse `issues_total`，
  `PASS if issues == 0 else FAIL`），所以本开关是给**单跑这道门**的用者补的；②`audit_all` 的 rc 分流只认 `4`/`3`/`!=0`，
  rc=5 会落进兜底分支被写成"mid-construction observation? re-run to confirm"（flaky 语义、理由错配），
  **不要把本开关接进聚合层**，除非同时给 rc=5 开专属分流。
- `status` 之类的字段若没有真消费者，由 `wiring_check`（M20）报 `UNWIRED` 点名，**不要**为让它闭嘴而删登记位，也不要误读成已接线。

## 6. 命令与退出码

```
python <技能>/renpy-vn-translation/scripts/punct_registry_init.py init  --tl <项目>/game/tl --out <项目>/AGENTS/docs/punct_registry.json [--decide <语>[.<槽>]=U+XXXX[.n] --basis '<出处>'] [--termdb <termdb.yaml>]
python <技能>/renpy-vn-translation/scripts/punct_registry_init.py decide --registry <登记表> --tl <项目>/game/tl --decide <语>[.<槽>]=U+XXXX[.n] --basis '<出处>'   # 就地追加
python <技能>/renpy-vn-translation/scripts/punct_registry_init.py check --registry <登记表> --tl <项目>/game/tl
python <技能>/renpy-vn-translation/scripts/punct_registry_init.py selftest
```

`<槽>` 可取 `ellipsis`（省略即 `ellipsis`，向后兼容旧命令）／`quotes.outer`／`quotes.inner`／`dashes`／
`spacing.before_high_punct`／`spacing.nbsp_policy`；`pair` 形用逗号分隔两枚码点（`\u00ab,\u00bb`），
枚举词直接写词（`keep_nbsp`）或 `none`（`before_high_punct` 的"拍板不留空"）。

`0` 通过｜`1` 校验或自检失败｜`2` 参数/文件非法：argparse 层缺参，以及 `decide` 指到不存在的表（`[MISSING]`）。⚠ 旧文档把"`--decide` 写成字形字面量"与"缺 `--basis`"列在 2 下，**实为 `SystemExit(str)` → rc=1**｜`3` **三类互不相干的含义**：`init --out` 目标已存在（幂等拒绝覆盖）、`decide` 撞已拍板且形不同（`[CONFLICT]`，**文件一字节不动**，改判必须由人先移走该键）、`decide` 同形重跑（`[ALREADY]`，
**也不给 0**：报 0 会让上层以为"刚拍了一枚新形"，那是假绿；幂等重跑的理由就是"无事可作"）。
⚠ 同族里 `termdb_init.py init` 撞已存在回 **rc=0**、本脚本回 **rc=3**；同一个"用法错"，`gen_whitelist` 回 3、`audit_all` 回 2——**别拿 rc 数字跨脚本分流，读 stdout 的方括号标签**（`[MISSING]`/`[POLLUTION]`/`[CONFLICT]`/`[CRASH]`/`[PARTIAL]`/`[SKIP]`/`[REGISTRY]`/`[BRIDGE]`/`[NOT LOCKED]`/`NOT COVERED`）。完整分流表见 `first-run.md` §3。
生成后必须现跑一次消费端反证（三个消费点各自都要证）：`punct_native.py --tl <tl> --lang <任一探测到的语> --dry --registry <模板>` → **必须 WARN（未锁定）且退出码非 0**；
`punct_guard.py scan --db <termdb> --registry <模板>` → **必须打 `[NOT LOCKED]` + 该补哪一键的确切 `decide` 命令，且不得出现 `[REGISTRY]`/rc=3**（零预填模板是可查的，不是非法的）；
`punct_normalize.py --tl <tl> --lang <语> --mode quotes --registry <模板> --apply` → **必须拒落盘 + 非 0，且不拿任何内置默认引号形改写一行**。

## 7. 推荐模板与采纳流程（`punct-registry-recommended.json`）

用户 2026-10-06 口径：『已定稿的不管，新项目可以参考我们的推荐模板』『可供新项目拿走的表放在 skill 旁边』。本节把那张可带走的表与它的采纳动作钉成成文流程。

- **谁维护、放哪里**：推荐模板本体随 **vn-termdb 技能**分发，落 `~/.agents/skills/vn-termdb/references/punct-registry-recommended.json`（仓库 `skills/` 侧同内容镜像）。它不是任何项目的登记表，也不被读取侧直接消费——它只是 `init --recommended` 的**起表来源**。内容的唯一事实源是 NORM-1 规范决策表（逐格 URL＋逐字引文在其 §4/§8）；模板每格的 `basis{org,url,quote}` 逐字誊自那里，**不得自行发挥**。
- **收录边界（`_decided_keys` 授权白名单）**：模板只收录 NORM-1 判为 `DECIDED` 的格；`AMBIGUOUS` 与 `FONT-CONDITIONAL` 一律留 `null`。
模板顶层 `_decided_keys` 列出这些被授权非 null 的 `lang.slot` 键；`init --recommended` 起手即硬校验：**任何非 null 格只要键不在白名单、或缺 `basis{org,url,quote}` 任一、或 `form` 形状不符 `SLOT_KINDS` → 立即拒收、退出码非 0、不落任何半成品**（这是模板侧的越权防线，防止有人把惯例形"顺手填上"）。
- **`null` 语义（照 §3 三态）**：某格为 `null` ＝ 该制式形未拍板／本模板无可采纳推荐形，**不是禁用**；读取侧照旧 `[NOT LOCKED]` fail-closed，绝不回退内置 `PROFILES`/`CANONICAL`。
- **`status` 语义**：模板格恒为 `recommended`（推荐起点，≠ 已拍板）；`recommended` 只有在被某项目采纳且过字体实测后，才在**该项目的登记表**里升成 §2 的 `decided`。项目登记表里绝不出现 `recommended`。
- **字体门禁（用户选『显示不出就维持未拍板』，已焊进代码）**：`init --recommended` 会定位**目标项目**当前渲染字体（读 `<项目>/game/gui.rpy`/`options.rpy` 与 `game/tl/<语>/*.rpy` 里的字体声明 → `fontTools` 逐支取 `cmap`），对模板每个候选格判：该形**每一枚码点在所有已发现字体 cmap 里都在位**才采纳；只要任一支字体缺任一模 → **该格降 `null`（维持未拍板），并在 `basis` 附字体证据（缺位码点/字体名）**。
采纳的格，`basis` 逐字带『推荐模板＋该格权威引文＋字体实测证据（字体名/码点/在位）』。项目根禁写死：`--project <项目根>` 或从 `--tl` 反推含 `game/` 的祖先，**多解/零解一律停手非 0**；`fontTools` 缺失时 `--recommended` 停手（未取字体实证不得断言某形一定可显，也不假装采纳）。
- **幂等**：`--recommended` 对已存在的表走 `decide` 式就地合并——**不覆盖已非空槽、不改判已拍板形、null 不覆盖实形**；无事可作即 `[ALREADY]` 非 0、文件一字节不动（重跑两次 sha256 一致）。

```
python <技能>/renpy-vn-translation/scripts/punct_registry_init.py init \
    --tl <项目>/game/tl --out <项目>/AGENTS/docs/punct_registry.json \
    --recommended [--project <项目根>] [--template <推荐模板路径>]
```

采纳后仍照 §6 末跑三个消费点反证；`--recommended` 之后若某语仍有槽未锁定（字体不支持或本未拍板），照 `[NOT LOCKED]` 逐条 `decide` 补键，**不得**因有推荐模板就跳过字体实测。


> **2026-10-09 补（与 first-run 同步）**：`init --recommended` 新增 **rc=5＝`[NOT ADOPTED]` 零采纳**（采纳 0 格，含无字体与模板对该语全 null）——**rc=0 不等于制式已就绪**，就绪只认 `[OK] --recommended 起表` 行三数。本节 5/6 号语义属 `punct_guard`，与本条同号不同义，别串用。

## 8. `punct_guard` 侧的 rc=5/6 与内置表防线（2026-10-07 补，此前只在源码与 `--help` 里）

本表三态（实形／`null`·缺席＝未拍板／空串＝数据事故）在**读写两侧**各自对应一个专属退出码，
文档旧版只写了 `punct_registry_init` 的 0/1/2/3，新人撞到 5/6 会完全无从分流：

- **读侧 rc=5**：只在 `punct_guard scan … --fail-on-issue` 时出现——语向已完整校验、六槽已拍板，
  但内容里有形与登记形不符（`issues_total>0`）。默认口径"点名不改 rc"（旧家规）下不加开关仍是 0；
  `4`（PARTIAL）压在 `5` 上。`audit_all` 的 punct_guard 步骤**不传该开关也已拦形不符**，
  别把它接进聚合层（`audit_all` 只认 4/3/!=0，rc=5 会掉进兜底的 flaky 分支）。
- **写侧 rc=6**：`punct_guard fix --apply` 专属（`RC_FIX_UNDECIDED`）——自动改写的**目标形**缺项目拍板依据，
  内置 `CANONICAL` 默认形**不算**拍板；整轮零写盘，候选行只是现场。补法＝按 `[NOT DECIDED]` 点名的
  `lang × class` 逐条 `decide`（带 `--basis`）后复跑，同一条命令即可变绿。
- **内置表自限 `BUILTIN_TARGET_FORBIDDEN`**：`th` 的 `ellipsis` 已从内置 `CANONICAL` **挖空**（技能无权代项目拍板）。
  import 期 `canonical_integrity_guard()` 三层对账（表自洽／AST 读主权方 `SLOT_KINDS`·`SLOT_PATHS`·`NBSP_POLICIES`／
  禁格逐格钉死）：把那格加回去——**无论加回 `U+2026` 还是 `...`——模块加载即 `ValueError`**；禁令指向不存在的格
  或非法类名同样拦下。所以 `th` 落 `PARTIAL CLASSES missing=ellipsis` 是设计，不是回归。
- **读侧标尺（同日补）**：本表把某配置依赖类**显式**写成 `null` 时，该类内置兜底形当轮**不当标尺**，
  也不得再打印 `expected=U+<内置形>`；改为 `[NOT LOCKED] … 缺槽=<类名>` 点名（含 `ellipsis`）。
  整键缺席仍走内置兜底（判据不变、但必须点名），"过度抑制"会被 selftest 的
  `b6_neg_control_absent_key_still_borrows_builtin_ruler` 当场打红。
