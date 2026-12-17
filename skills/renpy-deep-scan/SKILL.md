---
name: renpy-deep-scan
description: "只读审计 Ren'Py 工程：脚本错误、label 可达性、变量链、资源引用、演出残留与剧情矛盾，出高/中/低分级中文报告。全程不改文件（lint 重写 log.txt），默认排除 game/tl。"
---

# Ren'Py 视觉小说深度连锁扫描

对 Ren'Py 项目做只读审计，产出高／中／低分级中文问题报告。**本技能只扫描、不修改任何文件**；修复由用户另行拍板。

## 扫描范围与红线

- **只以游戏原始文本与脚本为准**：默认忽略 `game/tl/` 下所有翻译文件，不把译文差异当问题。除非用户明确要求检查译文。
- 全程只读。唯一例外：跑 lint 会重写 `log.txt`（正常现象）。
- 若项目根目录有"遗留问题清单"类文档，先读它，避免重复上报已知/已修问题，并对其中"未解决项"逐条验证是否仍存在。
- **与翻译技能的分工**：tl 译文质量与修订同步归 `renpy-vn-translation`，全语言译文巡检归 `vn-localization-audit`，原文文笔精修归 `vn-source-polish`。本技能只管引擎/代码/资源/演出层，默认不碰翻译层。



## 扫描流程（逐项打勾）

```
扫描进度:
- [ ] 步骤1: 错误线索文件
- [ ] 步骤2: 核心脚本通读
- [ ] 步骤3: 资源引用自动核对
- [ ] 步骤4: 实跑官方 lint
- [ ] 步骤5: 跳转与变量链核对
- [ ] 步骤6: 剧情逻辑连锁分析
- [ ] 步骤7: 存疑演出看图验证
- [ ] 步骤8: 输出分级报告
- [ ] 步骤9: 演出残留六查
- [ ] 步骤10: 引用稳定性核对
```

### 步骤1 错误线索文件
读 `errors.txt`、`traceback.txt`、`log.txt`（含历史 lint 报告）。注意甄别**历史遗留**：报错指向的文件若已不存在（如临时探针脚本），说明是遗留记录而非当前问题，报告中建议删除这两个文件。

### 步骤2 核心脚本通读
通读：入口 `script.rpy`、各章节剧本（如 `scripts/dayXX.rpy`）、`options.rpy`、`screens.rpy`、`gui.rpy`、`transforms.rpy`、音频定义文件（常见名 musicroom.rpy/audio.rpy）、NVL 配置。通读时随手记录可疑点，留到后面验证。

### 步骤3 资源引用自动核对
运行本技能自带脚本（执行，不是阅读）：
```bash
python scripts/check_resources.py <项目根>/game
```
自动核对音频定义/引用、图片/CG 文件存在性、layeredimage 未知属性、hide 错名 tag。脚本是启发式的，误报需人工复核。

### 步骤4 实跑官方 lint
**打包发行版的 exe 不接受 lint 参数**（会报 `Base directory 'lint' does not exist`）。正确姿势是用发行包自带 Python：
```bash
<项目根>/lib/py3-windows-x86_64/python.exe <项目根>/<游戏名>.py <项目根>/game lint
```
（Linux/Mac 对应 `lib/py3-linux-x86_64`；若本机装了 Ren'Py SDK，直接 `renpy.exe game lint` 亦可。）lint 报告同时写入 `log.txt`。

### 步骤5 跳转与变量链核对
**label 可达性先跑静态调用图工具自动建图**（官方 lint 不查 label 级可达性，静态图与 testcase 全跑互补不可互替）：

```bash
python <<仓库根>>/tools/reachability/reachability_graph.py <项目根>/game
# 本机位置：<仓库根>\tools\reachability\（单文件、仅标准库、只读分析、不跑引擎；换机器先确认该路径）
```

- 退出码：`0` 全可达；`2` 有发现（不可达 label / 孤儿 label / menu 选项死分支）；`1` 工具错误（含路径不存在——目录打错不会静默报 0 问题）。结果 JSON 走 stdout，`--with-edges` 附全边。
- **局限（诚实口径）**：`jump expression` / `call expression` / `Jump(变量)` 等动态跳转**只警告不解析**，有则 unreachable 结论偏保守（可能高估，JSON 顶层 `caveats` 会提示）；台词内 `{a=jump:label}` 文本超链接入口会误报不可达，需人工核对；与"testcase 全跑"（腿 2）互补不可互替。

工具跑完后人工复核：
- 工具报出的每个不可达 label：先查 JSON 的 reason（孤儿 vs 链式不可达）与 dynamic_jumps，再 grep 确认是否有工具覆盖不了的入口形态（超链接、控制台直达、数据驱动注册）。
- `call` 的 label 内是否有 `return`。
- **缩进陷阱**：`return`/语句若顶格写在 label 块外，靠"执行流穿透"可能碰巧行为正确但结构脆弱。Grep 工具的显示可能吞掉行首缩进——**关键缩进必须用 Read 工具或按字节读文件验证**，不要只看 Grep 输出。
- menu 分支设置的 flag 是否有 `default` 声明、后续是否正确消费。
- `persistent`、存档相关变量是否只读不写坏。

### 步骤6 剧情逻辑连锁分析
跨文件串联检查：
- 时间线：日期字幕、"明天/后天"、约定时间 vs 实际发生时间；
- 人物口径：年龄、生日、辈分、称呼前后一致；
- 承诺/选择回响：选项里的约定在后续分支是否有回应（含违背约定却无人点破的情况）；
- 信息源闭环：角色怎么知道某事（电话坏了却消息灵通之类）；
- 场景连贯：旁白说的地点/时间 vs 当前背景（scene/show bg）是否匹配；
- 资源口径：物品/船只/道具的描述前后是否冲突。
确定的记"问题"，推不出唯一结论的记"疑似"并给出验证方式。

### 步骤7 存疑演出看图验证
对"背景与剧情不符"类疑点，直接用 Read 工具读取背景原图（支持 jpg/png/webp）确认画面内容（如"旁白说沙发，图里有没有沙发"），把"疑似"升级为"确认"或撤销。

### 步骤8 输出分级报告
按 `references/report-template.md` 的模板出中文报告；不翻译原文。不能确定的问题一律标"疑似"并写明验证方式；已在遗留清单里的问题只做"仍存在/已修复"核对，不重复展开；结尾给出修复优先级建议。

## 防误判知识（按需读，命中才展开）

- 判 layeredimage 未知属性、`hide` 空操作、`show bg`、任意说话人、音频变量等"是否真错"时 → `references/engine-facts.md`。
- 遇 .rpyc 编译残留、旧存档读入报错、发布前 `add_from`/`old-game` 兼容 → `references/compile-archive.md`。
- 演出残留六查（幕／相机／音乐／粒子／循环视频／浮动文字 起而未止） → 读 [references/residue-lint.md](references/residue-lint.md)。
- 引用稳定性（立绘属性、角色名、变量名、label 名走纯字符串直引，改名即断链） → 读 [references/reference-stability.md](references/reference-stability.md)。
