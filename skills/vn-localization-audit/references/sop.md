# 巡检 SOP 细则全文 + 接线新语言五处点位

> `SKILL.md`「巡检 SOP」节的库房：门牌该节只留节标题路由与每步一句判据，六步勾选清单原文在 `sop-checklist.md`，本文件存第 1–6 步全文细则（含两套机械扫描命令与豁免参数）和接线新语言的点位长条。**内容自 SKILL.md 原样迁入，逐字未改。**

- **触发条件**：真正执行某一巡检步骤、要抄机械扫描命令、某步判据不满足要排查，或项目要新接一门语言（五处点位缺一不可）时才读本文件；日常派工只读 SKILL.md 的六步清单即可。
- **适用范围**：Ren'Py 视觉小说项目的多语本地化巡检编排，跨项目通用；机械层覆盖面口径（mech_scan 只 S3/S4、mech_lang 补 S1/S2）绑定本技能 `scripts/` 现行实现，其他项目的脚本不作此假设。不含任何语言专属知识（语言级判断在 `vn-review-*` 子代理身份里）。
- **失效条件**：`scripts/mech_scan.py`、`scripts/mech_lang.py` 的参数或覆盖面一旦改动，本文件的命令示例与槽位口径须同步回写；接线点位第 ② 条绑定 Ren'Py 8.5 SDK 的 `launcher/game/tl/` 布局（已实证 8.5 SDK 不含 `renpy/common/tl/`），SDK 主版本升级后须重新取证。｜ **复核到期**：180 天，或脚本参数变更、SDK 换主版本时立即复核。

<!-- 改前 SKILL.md L32-32 原样切片，未作任何改写 -->
**接线新语言的五处点位（2026-09-05 de/ja/zh_TW 实证，缺一不可）**：①`translate <语言码> --empty` 生成空模板（必带 `--empty`，不带会把原文回填进译文位）；②SDK `launcher/game/tl/<官方语言名>/` 的官方翻译按 `old` 精确匹配灌入引擎界面词（Ren'Py 8.5 SDK 已不含 `renpy/common/tl/`，launcher 才有）；③偏好菜单语言选择器 vbox 加 textbutton；④项目自有的语言分支字典（如日期格式）加条目；
⑤标点登记表 `punct_registry.json` 加该语条目（`punct_native.py --registry` 未登记会 WARN 并拒绝落盘）。字体先做码点级覆盖实测再定，不要凭印象。

<!-- 改前 SKILL.md L47-83 原样切片，未作任何改写 -->
**第 1 步**：读项目入口文档（AGENTS.md 等），从入口文档中定位各语言的拍板台账与已修复记录出处（一律当场重读，不凭会话记忆；具体路径由各项目入口文档登记，本技能不硬编码项目专属路径）。已拍板、已修复项记下，巡检中不得重复上报；**用户判定为"有意为之"而保留的项同样视为已拍板，其保留理由应已在台账/白名单中登记**。

**第 2 步**：机械层用本技能自带脚本 `scripts/mech_scan.py`（只读，四档检查）：

```powershell
python <技能目录>/scripts/mech_scan.py <项目tl目录> --exempt-string 简体中文 --out <报告路径>
```

- A 未翻译（new 为空、new 与 old 相同且含汉字）、B 中文残留、C 括号配对（占位符/样式标签）、D 解析异常（引号/转义/三引号未闭合）
- 语言菜单里故意保留的"简体中文"用 `--exempt-string` 豁免；将来日语等合法用汉字的目标语言用 `--exempt-cjk` 按目录豁免；脚本报出的疑似豁免项先交用户拍板再加入豁免

机械结果单独列为"机械硬伤"档，派工时附给子代理，避免重复劳动。

**第 2 步补（必做，2026-09-05 登记）**：`mech_scan.py` 只覆盖 strings 块的 old/new（下称 S3/S4），**对话译文行（S1）与说话人名槽（S2）完全不在其覆盖面内**。必须再跑一次本技能随件 `scripts/mech_lang.py`（单次批量入口、只读、跨项目通用）补齐四槽位：

```powershell
# 先自检：任何机械扫描报「零命中」之前必须先证明它能命中
python <技能目录>/scripts/mech_lang.py --selftest
# 再实战：一次调用出全部数据表（可直接贴进派工附页）
python <技能目录>/scripts/mech_lang.py --tl <项目>/game/tl --checks slots,terms,fingerprint,structure `
    --terms-from-whitelist <项目>/tools/out/whitelist.json `
    --fingerprints <指纹词表.json> --codepoints U+FF1F,U+FF01,U+00A0,U+202F `
    --exempt-string 简体中文 --out <数据表路径> --json <机读输出>
```

- 四个槽位：S1 对话译文行文本、S2 说话人名槽（字面引号说话人 `"???" "台词"` 的第一串）、S3 strings old、S4 strings new。**只扫 S3/S4 会漏一大半**（实证：某项目两轮机械预扫均报“零残留”，第三轮靠母语子代理人肉才抓出某语全角标点 36 处：对话行 20 + 说话人名槽 16）。
- 词表全部参数注入（`--terms` / `--terms-from-whitelist` / `--fingerprints`），**脚本内不硬编码任何项目术语与角色名**，故可跨项目复用。
- 这一步的目的是**把确定性工作从子代理手里抢回来**：子代理只做语言判断，不自己造扫描轮子（见下方派工协议 v2）。

**第 3 步**：跑项目术语白名单工具（如 termdb 配套的名单生成/防回退扫描），拿豁免名单。豁免项（剧情机关、故意演出项）绝不报为错误。

**第 4 步**：按路由表派工，一语一个子代理并行。**派工必须走下方「派工协议 v2」**（单元粒度/档案裁剪包/一次成型/分段独立文件/禁自建脚本/调用上限）。派工提示词必须包含：本地化铁律全文、该语言立场、机械扫描数据表（S1–S4 四槽位）、白名单豁免名单（全文或文件路径，机关与故意演出项的判定唯一依据）、已拍板项清单、事实源路径、禁读外部克隆的红线、**近期施工史**（目标文件近期做过机械批/修复批的，写明施工内容与已清项清单，让子代理聚焦复检不重复上报）。大任务按章/按文件拆小并行派工（稳定性与质量都更好）。

**第 5 步**：子代理报告为三段格式——六语为"硬伤 / 存疑 / 建议重译"，英文批为"硬伤 / 存疑 / 风格建议"（无建议重译档）；汇总时另加"本地化重排建议"一档。去重规则：①与台账和已拍板清单逐条去重；②机械扫描与语言报告重复命中同一条目的合并；③同一原文块跨语言重复上报时汇总呈现、分语标注；④凡见编号（F1/S1/T1 等）先核出处再引用，防台账编号与质检报告编号撞车。

**第 6 步**：拍板纪律——人话呈现；默认一次最多呈 3-4 条拍板项，每条给全背景/选项/建议；**用户主动要求全量列单（专心在线模式）时，可编号+选项一次摊开，用户按编号回复**；不确定项标"待人工复核"，不擅自定性；**用户判定为"有意为之"而保留的项，必须连同保留理由写入台账或白名单，防下轮重复上报**；修复批另起，修后必须跑项目验收闸门到通过。
## 扩展新语言六处点位（5 项目侧＋1 身份库；完整清单见 `<PROFILE_ROOT>/templates/new-language-checklist.md`）

扩展新语言：身份库两席＋本语标点模板（按 `<PROFILE_ROOT>/templates/new-language-checklist.md` 五步）→ 项目术语库加该语词条 → 本表加一行；**三步齐了不等于机械层认识这门语言**——短码还要逐处登记：桥表 `../vn-termdb/scripts/lang_map.json`（`--lang-map` 可注入项目覆盖，现读源码 `gen_whitelist`／`punct_guard`／`mech_lang`／`audit_all`／`punct_registry_init` 五处入口）、
内置 `punct_guard.CANONICAL`＋ACTIVE/SUSPENDED 与 `mech_lang.LATIN_SAFE_PREFIXES`、`punct_native.PROFILES` **都只是兜底，不得当项目口径，也不该去改技能源码**——现行通道是项目侧注入：项目 `punct_registry.json`（由 `renpy-vn-translation/scripts/punct_registry_init.py` 生成）经 `--registry` 喂 `punct_guard` 的 CANONICAL 覆盖层与 `punct_native`，
键须带 `basis` ＋ `status:"decided"` 才被采纳，只拍 `ellipsis` 一类仍报 `PARTIAL CLASSES`（该语仍 rc=4）。该语制式未在项目登记表锁定即落「挂起·缺项目口径」。分布图、八步命令与退出码分流见 `renpy-vn-translation/references/first-run.md`（新增语言必须另单跑一次 `gen_whitelist --scan`，理由在其 §4）。语言码一律**精确整名**匹配，「前两字符相同即认」已废除：认不出就点名并非 0 退出，不再静默记成「零不符」。
