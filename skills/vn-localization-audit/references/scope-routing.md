# 分工与语言路由（vn-localization-audit 库房）

触发条件：开工确定本技能管什么、某语言派哪一席时读。
适用范围：Ren'Py 视觉小说本地化审计；身份库根缺省 `~/.agents/agent-profile/translate`。
失效条件：身份库布局或席位名单变更时重核。｜复核到期：180 天或身份库扩语时。

## 一、分工表

| 你要做的事 | 归谁（正档） |
|---|---|
| 译文巡检／多语质检／本地化深度审计 | **本技能**（编排层；语言级判断派 `vn-review-*`，本技能不含语言知识） |
| 翻译域特有判据：书写系统画像、繁中保守口径、占位符保护、Voice Bible、只抓「翻了但不够本地化」 | **本技能** `references/llm-audit-layer.md`（只留域特有那半） |
| **拿外部模型批量挑毛病的通用做法**：判据三态、快照口径、「发布的数＝产出条目数」 | `fetch-analyze-data/references/validity.md` |
| 外部模型**通道**怎么调／断供了怎么办／熔断 | `rtoc-channel`（已归档；正档 `~/.agents/skills-retired/rtoc-channel/references/facts.md` §13） |
| 自检／闸门／判据**怎么验**（挑刺席、变异点、正控、沙箱依赖） | `agent-delegation/references/verifier-engineering.md` |
| 术语拍板与白名单 | `vn-termdb` |
| 逐句翻译本身 | `renpy-vn-translation` |

⇒ 通用那半不在本技能里（上表三行就是它们的正档）。⛔ 往本技能里另抄一份通用纪律＝制造第二正档＝必然漂移。

## 二、语言路由

| 语言 | 子代理 | 立场 |
|---|---|---|
| en_US | vn-review-en | 用户亲译已发布：尊重既有风格，硬伤照报 |
| ru_RU | vn-review-ru | 他人译本：铁面挑错 |
| th_TH / fr_FR / es_ES | vn-review-th / fr / es | 在维护返修批：对照各语风格档案、术语锚卡、voice-bible |
| ko_KR / pt_BR | vn-review-ko / pt | 对照风格档案与锚卡 |
| de_DE / ja_JP | vn-review-de / ja | 按各语专项要求质检；ja 另有主字体缺字禁用码点约束（见项目 punct_registry.json） |
| zh_TW | vn-review-zhtw | 当独立译本重译（非简转繁工序）；底线是简繁转换与台式用词准确性，转换错误判硬伤不判风格；不得以偏离简中字面为由报缺陷 |

- 上表只列已有项目口径的语种；其余在册语种（`pl`／`uk`／`tr`／`cs`／`hu`／`fil`／`ptpt`／`nl`／`sv`／`fi` 等）一律按 `<PROFILE_ROOT>/shared/00-start-here.md` §6 取席，立场默认"铁面挑错"，项目有风格档案则以其为准。
- 扩展新语言（2026-10-21 改址后为**六处点位：5 项目侧＋1 身份库**）：
  - 身份库两席＋本语标点模板：按 `<PROFILE_ROOT>/templates/new-language-checklist.md` 五步。
  - 项目术语库加该语词条 → 本表加一行。
  - 短码登记桥表 `../vn-termdb/scripts/lang_map.json`（`--emit-lang-map` 派生项目副本，`--lang-map` 注入覆盖）。
  - 桥表五处入口：`gen_whitelist`／`punct_guard`／`mech_lang`／`audit_all`／`punct_registry_init`。
  - 新增语言必单跑 `gen_whitelist --scan`，细则见 `sop.md`。
- 开工前置**必须**先核项目事实源七件套在场（清单、生成方式与缺失后果见 `renpy-vn-translation/HANDBOOK.md` §0.2，标点字段字典见 `renpy-vn-translation/references/punct-registry-schema.md`；本技能只给指针，不复制正文以免漂移）；缺件造成的 SKIP／误 FAIL 一律先补件再跑闸门，**不得**拿「闸门 SKIP」当通过。
- 接线新语言**必须**五处点位齐全、缺一不可（`consistency_check.py` 校验每席指针集＋shared 正文锚；旧内嵌布局才逐字比对）（含 `--empty` 与标点登记表登记），全文见 `sop.md`。
