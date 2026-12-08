# AGENTS.md — AI 助手与子代理使用指引

> 本文件写给 AI 编码助手与子代理：怎么在这个仓库里正确干活。人类读者请看 [README.md](README.md)。
> 认路查 [docs/INDEX.md](docs/INDEX.md)，动手查 [docs/WORKFLOWS.md](docs/WORKFLOWS.md)，沉淀规范查 [docs/CONVENTIONS.md](docs/CONVENTIONS.md)。

## 关键事实（先读这个，别跳过）

1. **本仓库不是游戏项目**，是 Ren'Py 引擎机制与工程实践的知识库。职责是产出可复核的知识资产，不是跑起来一个游戏。
2. **仓库只收文本**：文档、脚本、技能说明、沙盒配置。图片、音频、字体、视频、`.rpa` 封包、`.rpyc` 缓存、压缩包、可执行体一律不入库，`.gitignore` 已显式排除。
3. **版权零搬运是硬红线**：讨论第三方作品只提炼方法与机制，代码 / 美术 / 音频 / 字体 / 译文正文一律不复制进本仓库或任何长期产物；正文单次引用他人文本 ≤ 15 行，且必须服务于说明某个方法。
4. **GPL 代码一行不进仓库**：只在 `tools/manifest.json` 里登记名称、上游地址与许可证，需要的人自行从其官方仓库获取。
5. **不猜结论**：任何「某版本/某工程用了 X 手法」的判断必须给出可核对的文件路径与语法特征。查不到就写「未证实」，不要写成定论。
6. **不写本机绝对路径与身份信息**：文档里的路径一律用占位符（`<SDK>`、`<仓库根>`、`<用户目录>`、`<工程目录>`）。本仓库面向公开分发，写死的本机路径对读者无意义，且会泄露环境细节。
7. **判版本不能只看一个信号源**：git tag、源码里的版本串、运行时自报三者可能互不一致，至少对齐两个再下结论。

## 目录职责与写入权限

| 路径 | 说明 |
|---|---|
| `techniques/` | 技巧卡，一文件一条。格式见 [docs/CONVENTIONS.md](docs/CONVENTIONS.md) 第二节 |
| `docs/facts/` | 事实卡：AI 可直接消费的结论表，逐条带锚点 |
| `docs/official-extracts/` | 官方文档主题摘录（MIT，归属见该目录 README） |
| `docs/INDEX.md`、`docs/CONVENTIONS.md`、`README.md`、`AGENTS.md` | 共享台账，改动前先读全文，避免与既有纪律冲突 |
| `skills/<name>/` | 技能包：`SKILL.md` + `references/` + 可选 `scripts/` |
| `tools/<name>/` | 自研只读工具；`tools/vendor/` 是保留原许可证的第三方工具本体；台账见 `tools/manifest.json` |
| `scripts/` | 仓库级运维脚本 |
| `sandbox/renpy-lab/` | 可跑的最小 Ren'Py 工程，用来实测引擎行为 |

**严禁把一次性产物落进仓库**：脚本中间产物、解包输出、备份件、临时日志一律放仓库外的工作目录；确需留档的短证据直抄进正文（单处 ≤ 15 行）。

## 产出格式契约

### 脚本（工具）

- 结果 JSON 走 **stdout**，过程日志走 **stderr**。解析时只读 stdout
- 所有结果 JSON 顶层有 `"ok": true/false`；参数错误也向 stdout 输出 `{"ok": false, "error": "..."}`，退出码 1
- **默认只报告、不改文件**。要改文件的动作必须有显式开关（如 `-Apply`），且默认 dry-run
- 退出码可用于 CI 门禁
- **防假绿灯**：传入路径不存在必须报错退出，不许静默返回「0 个问题」

### 技巧卡

放 `techniques/<主题>--<一句话>.md`，固定六段：适用场景 / 做法 / 出处 / 验证状态 / 反例 / 升级条件。

### 证据标注（全仓统一）

`[DOC:页名]` 官方文档 / `[SDK:路径:行号]` 引擎源码 / `[WEB:url]` 网络 / `[COMMUNITY]` 社区共识 / `[UNCERTAIN]` 存疑待实测

叠加四级：✅ 一手实测 / ⚠️ 存疑 / ❓ 未证实 / 🔧 作者建议。补充符号 **🔁**＝两条互不知情的通路各自撞到同一结论（只表示「被重复撞到」，不替代来源分级）。

**两条硬制式纪律：**

1. **文档锚点不带行号**：只写 `[DOC:页名]`。官方 HTML 的句子会跨标签换行，行号不可复现，逐行扫描只会得到假阴性。行号只属于 `[SDK:路径:行号]`。
2. **负证据必须多通道 + 阳性对照**：判「某名字不存在」要跑齐 `.py` / `.rpy` / 文档三条通道，并换一种扫描方式复核；同一批扫描里必须带一个**已知存在**的名字证明通道有灵敏度。没有灵敏度证明的「扫不到」不算证据。

## 命令速查

| 目的 | 命令 |
|---|---|
| 沙盒 lint（已封装清缓存前置） | `pwsh -NoProfile -File scripts\lint-lab.ps1`（结果 JSON 走 stdout，含 verdict 与错误特征扫描；带 CI 退出码加 `-ErrorCode`） |
| 手动跑 lint（先清缓存） | `<SDK>\lib\py3-*\python.exe <SDK>\renpy.py <工程目录> lint --error-code` |
| 生成翻译模板 | `<SDK>\renpy.exe <工程目录> translate <lang>`（`--count` 只报缺失不写文件） |
| 导出对白表 | `<SDK>\renpy.exe <工程目录> dialogue <lang> --strings` |
| 跑自动化测试 | `<SDK>\renpy.exe <工程目录> test <suite>` |
| 反编译自有 .rpyc | `python tools\vendor\unrpyc\unrpyc.py -c <含 .rpyc 的目录>` |
| 锚点可核对性检查 | `pwsh -NoProfile -File scripts\check_anchor_refs.ps1` |
| 环境体检 | `pwsh -NoProfile -File scripts\check-env.ps1` |

## 查事实的优先级

1. 先 grep `docs/official-extracts/`（25 份官方文档主题摘录，命中再回原文）
2. 再查官方文档全量副本与引擎源码（SDK 的 `doc/` 与 `renpy/` 目录）
3. 再查本仓库 `docs/facts/` 与 `techniques/`
4. 以上都查无结果才上网，且优先官方站点（renpy.org 文档、官方 GitHub 仓库）

调研第三方工具时**能查到官方仓库就先查官方仓库**（README / 文档 / 源码是一手证据），不要只靠静态分析就把结论定成「证据不足」。

## 已知的引擎坑（写代码前先扫一眼）

- `scene` 会清空 master 层——切背景后立绘全消失，这是「出场遗漏」的最大根因
- 同 tag 再 `show` 只换属性，**不重置 transform / 位置**
- lint **不检查 label 可达性**。死分支与不可达结局只能靠 testcase 全跑通或自建静态调用图（`tools/reachability/`）
- lint 有编译缓存短路风险——跑前必须清 `game/cache` 与 `*.rpyc`，**空输出不等于通过**
- lint **只查语句级音频**：`play music "x.ogg"` 与 `define audio.x = "x.ogg"` 指向缺失文件会被报 `is not loadable`；但函数级 `renpy.music.play(...)` 与动态拼接的文件名**不查**
- `define` 声明的变量不参与存档变更跟踪；改对象字段不触发保存（官方原话 "only b and c will be saved"），且官方定性为「不保存、不加载、也不该改」
- `renpy.input` 在 Linux 上不支持 IME，中日韩基本不可用
- `renpy.music.get_pos()` 可能返回 `None`，必须处理
- Ren'Py 默认「有变化才重绘」，实时小游戏必须主动续帧（`renpy.redraw(self, 0)`）
- `renpy.screenshot(相对路径)` 落在**进程工作目录**，不是 savedir 也不是 gamedir——必须用 `renpy.config.gamedir` 拼绝对路径。返回 True 只表示存盘成功，不表示屏上是目标页
- 多语言运行时测试的语言注入走引擎原生环境变量 `RENPY_LANGUAGE`（优先级高于 `config.language` 与游戏内偏好）
- 要覆盖 `default` 声明的值必须在 `label` 里设，执行序是 `python early` → `init` → `default` → `label`；在 init 里设会被 default 静默盖掉

## 提交纪律

- 一个主题一次提交，提交说明写清「改了什么、为什么」。不要把互不相关的改动混在一次提交里。
- 提交前跑一次 `scripts\pre-push-gates.ps1`（沙盒 lint + 锚点可核对性），两闸全绿再推。
- 新增第三方内容前先读它仓库里的 LICENSE **原文**，不要凭 README 或页面侧栏判断许可。许可不明的一律不引入。
