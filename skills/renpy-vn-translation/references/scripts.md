# 配套脚本与模板 · 全参数表 + 写入面护栏详规 + translate id 算法

> `SKILL.md`「配套脚本与模板」节的库房：书架只留每条脚本的一行命令形态，本文件存参数全表、M6/M7 详规与 id 算法全文。**内容自 SKILL.md 原样迁入，逐字未改。**

- **触发条件**：要调用或修改本技能随件脚本、要给派工单写具体命令、要算 translate id、要执行任何落盘写回动作时。只想知道"用哪条命令"看 SKILL.md 即可，参数细节才来这一份。
- **适用范围**：本技能 `scripts/` 下的自研脚本与两份提示词模板；M6/M7 写入面口径适用于一切落盘工具（纪律表述见同目录 `writeback-discipline.md` 第七节）。
- **失效条件**：脚本参数以脚本自身 `--help` 与源码为准，本文件与实物不一致时以实物为准并回写；translate id 算法绑 Ren'Py 8.x 的「label + md5 前 8 位 + `_N` 后缀」实现，引擎改算法即整节失效（须重读 `renpy/translation/__init__.py`）。｜ **复核到期**：id 算法与打包 lint 口径随 Ren'Py 主版本升级复核；其余按 180 天。

<!-- 改前 SKILL.md L125-138 原样切片，未作任何改写 -->
- `scripts/extract.py <tl文件> <工作表.json>`：抽取 blocks/strings 条目（含 id、说话人、原文、现有译文，**以及块内全部译文行 `code_lines`**）；stdout 出 `{"ok": true, "blocks": N, "strings": N, "unparsed_block_lines": N}` 的 JSON 摘要，解析不上的块头行同时走 stderr 响亮报出并原样写进工作表；带 `--selftest`（含**阳性对照**：夹具合计必须真解析出块与 strings，否则「0 块」不可信）；
路径不存在/缺参数 → 退出码 2 ＋ stdout `{"ok": false}`。**仅外包/外部协作场景使用，日常直接改 tl 流程不用。**
- `scripts/apply.py <tl文件> <译文.json> [--dry] [--backup DIR] [--audit FILE] [--keep N] [--no-tmp]`：按 id/序号灌回译文；多行条目行数不符、未知 id 会报错拒写；除译文行外逐字节不变。**落盘一律走 `safewrite.safe_write`（备份＋原子写＋回读比对＋失败回滚＋审计行），BOM/CRLF 参数化保真。仅外包场景使用。**
- `scripts/safewrite.py`：写入面护栏三件套（M6），做成**可独立调用的函数＋CLI**，供 apply.py 与任何批量改写译文/符号的脚本复用同一口径。
函数 `safe_write(target, data, backup_dir=, audit_path=, keep=5, no_tmp=False, meta=)`、`encode_norm(text, bom, crlf)`、`backup_file`、`atomic_write`、`readback_verify`、`append_audit`；CLI `python safewrite.py <target> <datafile> [--backup DIR] [--audit FILE] [--keep N] [--no-tmp]` 与 `--selftest`。仅依赖标准库。

> **写入面护栏（M6）与 fcntl 拒收（M7）· 2026-09-07 施工批 2**
> 直改译文文件是本工具链**唯一不可逆**的一环，落盘必须走 `safewrite`：①**写前备份 keep-N**（默认 5，只删自己造的 `*.bak`）②**原子写**（临时文件＋`os.replace`，`try/finally` 必清临时文件）③**写后回读比对**（字节数/行尾/BOM/sha256+孤立 CR 归零/行尾单族同族（M8 三条绝对断言），任一不符即从备份**自动回滚**；写前还有数据卫生门，脏串直接拒写不动盘（M8））④**append-only 审计行**（时间/目标/改动条数/备份路径/校验结果/状态）。
备份与审计默认落工程根 `AGENTS/artifacts/` 下，**绝不落 `game/` 与工程根**（双禁区）；推导不出工程根则拒绝改写既有文件。
> **BOM/CRLF 保真是硬验收点**：LF 文件不得被写成 CRLF、带 BOM 文件不得丢 BOM（MTool 会静默改行尾为 CRLF，是我方明文反面纪律）。
> **临时文件取舍**：`os.replace` 要求临时文件与目标同目录，会在目标目录瞬时出现毫秒级 `.tmp` 文件（必清）。不接受时用 `--no-tmp` 退路：备份→直写→校验失败回滚（无临时文件，但失去崩溃原子性）。
> ⛔ **M7 拒收 fcntl 文件锁**：本工具链唯一平台是 Windows，`fcntl` 是 POSIX 专属，`import fcntl` 直接 ImportError；AiNiee 系实现遇 ImportError 即静默 no-op，是永远失效的装饰品、比没有更危险（给人「已加锁」错觉）。**任何脚本一律不得引入 fcntl**，写入安全由原子写＋备份＋回读回滚保证，不依赖文件锁。详见 `scripts/safewrite.py` 顶部 docstring。
- `scripts/verify.py <tl文件> [--same-script <lang,…>] [--progress] [--allow-unverified] [--selftest]`：**双通道**（say 块 ＋ strings old/new）完成度与结构校验。未译判据是「**译文逐字节==原文**，再比一次折叠空白＋NFC 归一」（`translate` 默认骨架把每槽预填成源文，只数空串恒假绿；预填被塞个空格或写成 NFD 分解形也算没翻，见 `engine-facts-2026-09.md` ⑧⑨）。
槽位单位＝**语句**（一个块可含多条语句，交错与分组两种排版都按序配对）；`pass`／`nvl clear` 这类**不含字面量的结构行不占可译槽**（记 `structural_lines`/`structural_blocks`，不得判空译文）；`voice`/`show`/`jump` 等非文案指令同样不占槽；译者在块内自加的说明行（含以引号开头那种）落 `note_lines_ignored`，不占槽也不造形变。
输出 JSON 带 `slots/translated/untranslated/empty/exempt/unverified/multiline_blocks/shape_gap_blocks/note_lines_ignored/structural_blocks/structural_lines/no_src_comment_blocks/unparsed_block_lines/coverage_gap`，**「已译 N 条」只在 `unverified`、`unparsed_block_lines` 与 `coverage_gap` 全 0 时才等于「全翻完」**。
未译/空译文/占位符不符/裸引号/未解析块头任一非 0 ⇒ `RESULT: FAIL`、退出码 1；`--progress` 只出数不拦（施工中途当进度表）；`--allow-unverified` 显式放行「判不了」的槽位（三引号改写、源注释与译文行数不等；**不放行真未译**）；`--same-script` 把同文种路（简↔繁等）降级为存疑并报 WARN；`--selftest` 内置两向夹具（能命中＋不误伤，断言数当场数出）；路径不存在退出码 2（防假绿）。
- `prompt-template.md`：通用文学翻译派工提示词模板，填占位符即用（不限 Ren'Py，小说/游戏剧情通用）。**工作表/外包场景专用；日常派工直接派 `vn-translate-*` 子代理，不用此模板。**
- 工作区 `renpy-translation/vn-translator-system-prompt.md`：网页免费 AI 用的**翻译人格**系统提示词（三档分级/节拍重写/术语纪律/输出协议）。
- 工作区 `renpy-translation/vn-polisher-system-prompt.md`：网页免费 AI 用的**母语审校官**系统提示词（深度本地化打磨专用：KEEP/POLISH/REWRITE 三级判定 + 顿点理由 + 系统性问题汇总），深度本地化优化轮配它用。


<!-- 改前 SKILL.md L139-142 原样切片，未作任何改写 -->
**translate id 生成算法（原文修订同步轮的命根子，《海风友别》实测 5/5 复现已知 id）**：id = 所在 label 名 + "_" + md5(get_code() + "\r\n") 十六进制前 8 位；get_code() = 说话人变量名 + 空格 + 转义台词（转义规则见 renpy/translation/__init__.py 的 encode_say_string：先反斜杠、再换行、再双引号，连续空格转"空格+反斜杠+空格"）。
推论两条：原文台词改了 → 旧 tl 块变孤儿，必须按新 id 重建块；台词没变但 label 改名 → 哈希不变、仅前缀变，可批量改名归位（实战一次救回 55×2 条）。lint 报告的 Orphan Translations 段是孤立条目的官方探测仪。
- **2026-09-09 批源码/沙盒精确化**（A1 逐行核对 [SDK:renpy/translation/__init__.py:317-355] + A5 沙盒实测）：①label 含点号先转下划线再拼 digest（`h.who` → `h_who_<hash>`，DDLC 式命名可按此对位搬运）；②摘要是块内**每条 Say 的 get_code() 逐条喂 md5**——相邻 say 逐句成块、不合并，voice 等非 Say 语句不进摘要；③撞车后缀 `_N` 按 **base（label+digest 组合）独立计数、存在性检查全局**：
同 label 同文第 2 条→`_1`、第 3 条→`_2`；同摘要跨 label 各自从 `_1` 起（JP 实战：`chapter0_2_442941ca_1~_4` 与 `chapter0A_4_442941ca_1~_6` 互不干扰）——旧口径「计数按 label 独立」不够精确，粒度是 label+digest；④say 可用显式 `id` 子句钉死块 id（md5 退居 alternate；monologue 模式禁用 id 子句）——想让 id 不随原文微改漂移的关键台词可加。
**打包发行版跑 lint**：系统 python 缺 pygame_sdl2 跑不了，用 `游戏.exe <basedir> lint`（basedir 必须是第一个参数，直接 `游戏.exe lint` 会把 lint 误认成目录报错）。


