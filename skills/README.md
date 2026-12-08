# skills/ — 技能库

本目录是 17 个 Ren'Py 视觉小说开发技能的**源**：每个技能一个目录，含 `SKILL.md`（书架）与 `references/`（库房），部分带 `scripts/`（自带只读工具）。

## 怎么用

把仓库里的 `skills/<名>/`（或整个 `skills/`）复制到你所用助手环境的技能根目录，例如 `~/.agents/skills/`。宿主重新扫描技能清单后即可触发。

技能里的脚本默认**只报告、不改文件**；带 `-Apply` / `--apply` 之类显式开关才会落盘。

## 改动纪律

改任何技能前先读 [../docs/CONVENTIONS.md](../docs/CONVENTIONS.md) 第一、四、七节：

1. 一次只改一个技能，改完当场回读关键段落；
2. `SKILL.md` 是书架（触发时整份读入），长内容下沉到 `references/`；
3. `references/` 里的每条结论都要能指到 `[SDK:路径:行号]` 或 `[DOC:页]` 锚点，锚点由 `scripts/check_anchor_refs.py` 机械核验；
4. 跨技能共享的纪律块（如 `writeback-discipline.md`）必须在两个技能目录下**逐字相同**，改一份就当场同步另一份。

## 当前 17 个技能

| 技能 | 职责 | 自带工具 |
|---|---|---|
| `renpy-ui` | screen / GUI / 样式开发，含精确语法速查与 screen/label 边界约束 | `scripts\renpy_check.py` 静态检查 |
| `renpy-script` | 小说/剧本 → Ren'Py 游戏脚本，含五步流水线与演出配方 | `scripts\asset_audit.py` 引用对账 |
| `renpy-assets` | 素材导入归位、命名体检、`assets_map.md` 契约表 + `assets.rpy` 声明 | `scripts\renpy_assets.py`（scan/map/decl） |
| `renpy-deep-scan` | 只读深度连锁扫描：脚本错误、跳转断裂、变量与 flag、资源引用缺失、演出与剧情矛盾，出分级报告 | — |
| `renpy-extend` | 引擎扩展三层：L3 语法扩展（CDS/`register_sl_statement`/`custom_text_tags`）、L4 显示对象与渲染（CDD/shader 注册/颜色·变换矩阵/im/字体/离屏渲染）、L5 引擎钩子（生命周期回调/keymap/角色回调/开发者工具/热重载），含防臆造 API 名黑名单 | — |
| `renpy-perf` | 性能与工程诊断：帧率卡顿定位、profiling 链、内存审计、screen 优化、config 旋钮、CLI 诊断链、视觉回归与体检指标出数 | — |
| `renpy-vn-translation` | 翻译 Ren'Py 的 tl 文件（任意语向），含术语表先行、本地化优先、占位符保护、完整性校验 | — |
| `vn-termdb` | 术语库管理：单一 YAML 事实源 + 白名单生成 + 防回退扫描 + 术语校验 | `scripts\termdb_init.py`、`gen_whitelist.py`、`punct_guard.py` |
| `vn-localization-audit` | 本地化深度审计编排：机械预扫 + 术语白名单防回退 + 按语言派工给 vn-review-* + 汇总分级报告 | `scripts\mech_scan.py`、`consistency_check.py` |
| `vn-source-polish` | 精修中文原文剧本，默认只出建议报告不改原文 | — |
| `vn-en-deep-localize` | 英文译文深度本地化复检，以用户亲译译本为 Voice Bible 基准 | — |
| `vn-external-report-review` | 对第三方译文审校报告做三道闸裁决 | — |
| `renpy-renforge` | RenForge MCP 运行时回读与验证：`scene_tree` 拿 bounds·z-order、`measure` 拿对齐/间距/WCAG 数值、`screenshot`、Live Editor source-safe 写回、autopilot、资产审计 | —（外部 MCP：`uvx renforge@latest serve`） |
| `vn-novel-to-renpy` | 某在制项目项目专属脚本化：融合原则、systems 抽象接口（show_char/cover_bg/fit_char/set_emote）、三档立绘、章节映射与降级 | — |
| `renpy-music` | 原创音乐制作：Strudel 打样 → MIDI → WAV 母带 → 无头验证 → 接入游戏 | `scripts\strudel__*`、`aimusic__*` 等 16 支 |
| `renpy-visual-scan` | 无头批量截图 + 母语席判读渲染缺陷 | —（7 份 references） |
| `safe-identifier-rename` | 跨文件批量改标识符的安全流水线 | `scripts\rename_by_map.py`、`verify_by_map.py`、`selftest.py` |
