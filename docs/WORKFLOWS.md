# docs/WORKFLOWS.md — 工作流手册

> 动手前看这里：命令怎么写、产物放哪、怎么验货。
> 要往仓库里沉淀东西，查 [CONVENTIONS.md](CONVENTIONS.md)；认路查 [INDEX.md](INDEX.md)。

---

## 一、环境准备

### 1.1 需要什么

| 组件 | 说明 |
|---|---|
| Ren'Py SDK | 本库的结论主要在 **8.x** 上实测（历史实测以 8.5.3 / 8.5.2 居多；2026-12 已对 docs/ 锚点按 8.6.2 全量复核）。SDK 自带 `doc/`（官方文档全量副本）与 `renpy/`（引擎源码），本库的 `[SDK:]` / `[DOC:]` 锚点就是照着这两处标的 |
| Python 3 | 跑 `tools/` 与 `scripts/` 下的脚本。只依赖标准库 |
| PowerShell 7（`pwsh`） | 跑 `scripts/*.ps1`。部分脚本用到了 PowerShell 7 的语法 |

SDK 目录记为 `<SDK>`，本仓库根记为 `<仓库根>`。下文命令里的这两个占位符替换成你本机的实际路径。

### 1.2 第三方工具

`tools/vendor/` 下是**工具本体**，随仓库分发并保留原许可证（列出见 [NOTICE](../NOTICE)）。GPL 许可的工具**不入库**，只在 `tools/manifest.json` 登记名称、上游地址与许可证——需要时自行从其官方仓库获取。

## 二、跑 lint 的正确姿势

lint 是本库用得最多的验证手段，也是最容易出「静默假绿」的地方。三条坑按顺序检查：

### 2.1 用内置解释器，不要直接调 exe

`renpy.exe` 是 GUI 子系统程序：直接 `renpy.exe <工程> lint` 常常**返回非零退出码但 stdout 一行都抓不到**。正确姿势是用 SDK 内置的 Python 解释器跑 `renpy.py`：

```text
<SDK>\lib\py3-*\python.exe  <SDK>\renpy.py  <工程目录>  lint  --error-code
```

### 2.2 先清缓存

lint 有编译缓存短路风险：`game/cache/`、`*.rpyc`、`*.rpymc` 存在时可能直接读旧编译产物。**跑之前先清**：

```powershell
Remove-Item <工程>\game\cache -Recurse -Force -EA 0
Get-ChildItem <工程> -Recurse -Include *.rpyc,*.rpymc | Remove-Item -Force
```

### 2.3 别用 PowerShell 的 `1>` 接输出

用 `1>` 重定向 `renpy.exe` 会得到 **0 字节**且取不到退出码，看起来就像「lint 通过」——这是最典型的静默假绿。要抓输出用 `Start-Process -RedirectStandardOutput`，或者直接用仓库封装好的脚本：

```powershell
pwsh -NoProfile -File <仓库根>\scripts\lint-lab.ps1
pwsh -NoProfile -File <仓库根>\scripts\lint-lab.ps1 -ErrorCode   # CI 用法
```

`lint-lab.ps1` 已封装「清缓存 → 内置解释器调用 → 空输出告警 → 错误特征扫描 → verdict 四态判定」，结果 JSON 走 stdout。

### 2.4 lint 查不到什么

| 查不到 | 用什么补 |
|---|---|
| label 可达性（死分支、孤儿 label） | `tools/reachability/reachability_graph.py` 自建静态调用图，或 testcase 全跑 |
| 函数级音频引用（`renpy.music.play("x.ogg")`）与动态拼接文件名 | 自建资源清单核对 |
| 臆造的 API 名 | `tools/fabricated-names/` |

## 三、翻译工作流

### 3.1 生成 / 更新翻译模板

```powershell
<SDK>\renpy.exe <工程目录> translate <lang>              # 生成或补齐 tl/<lang>/
<SDK>\renpy.exe <工程目录> translate <lang> --count      # 只报缺失，不写文件
<SDK>\renpy.exe <工程目录> translate <lang> --empty      # 只生成空翻译骨架
<SDK>\renpy.exe <工程目录> translate <lang> --strings-only   # 只处理 strings
<SDK>\renpy.exe <工程目录> translate <lang> --common-only    # 只处理 common
```

### 3.2 导出对白表

```powershell
<SDK>\renpy.exe <工程目录> dialogue <lang> --strings
```

产出 `dialogue.tab`，逐行是 `identifier / 原文 / 译文`。用 `tools/dialogue-tab/dialogue_tab_tool.py` 做体检（表结构、健康度、重复 identifier）与回填对账（默认 dry-run，`--apply` 才写盘且写前做 SHA256 备份校验）。

### 3.3 多语言运行时测试

语言注入走引擎原生环境变量 `RENPY_LANGUAGE`——它的优先级高于 `config.language` 与游戏内偏好，且带 `force=True`。不要自己写配置文件再调 `renpy.change_language()`。

## 四、工具怎么用

`tools/` 下每个工具都遵循同一套输出契约（见 [CONVENTIONS.md](CONVENTIONS.md) 第五节）：**结果 JSON 走 stdout、过程日志走 stderr、`ok` 字段在顶层、路径不存在直接报错而不是静默返回「0 个问题」**。

| 工具 | 干什么 | 典型调用 |
|---|---|---|
| `tools/reachability/reachability_graph.py` | 静态调用图 / label 可达性：报不可达与孤儿 label、死分支、入口清单、动态跳转警告 | `python tools/reachability/reachability_graph.py <工程目录>` |
| `tools/fabricated-names/` | 臆造 API 名黑名单：写 `config.*` / `renpy.*` / `gui.*` 前先在这里比对 | 见该目录 README |
| `tools/dialogue-tab/dialogue_tab_tool.py` | `dialogue.tab` 解析体检与回填对账 | `python tools/dialogue-tab/dialogue_tab_tool.py parse --tab <path>` |
| `tools/vendor/unrpyc/unrpyc.py` | 反编译自有工程的 `.rpyc` | `python tools/vendor/unrpyc/unrpyc.py -c <含 .rpyc 的目录>` |

⚠️ `unrpyc` 的 CLI **没有 `-o` 参数**，输出落在输入文件同目录；`-c` 是 `--clobber`（覆盖已存在的产物）。

## 五、证据怎么收集

### 5.1 三条通道，按优先级

1. **官方 SDK 源码** → `[SDK:路径:行号]`。结论落到具体文件的具体行，别人能自己打开核对。
2. **官方文档** → `[DOC:页名]`。**只用页名不用行号**：官方 HTML 的句子会跨 `<code>` / `<a>` 标签换行，逐行扫描必然得到假阴性。
3. **公开开源项目** → `[WEB:url]`。每条都要读它仓库里的 LICENSE **原文**，不要凭 README 或页面侧栏判断许可。

### 5.2 负结论怎么下

判「某名字不存在」需要：跑齐 `.py` / `.rpy` / 文档三条通道 → 换一种扫描方式（如大小写不敏感）复核 → 同一批扫描里带一个**已知存在**的名字做阳性对照。没有灵敏度证明的「扫不到」不算证据。

`.rpyc` / `.so` / `.dll` 这类二进制通道不能用来证否（阳性对照已证明它们没有灵敏度）；`.py` 单通道也不能证不存在。

### 5.3 读数要带版本

凡是写「实测」的地方都要带引擎版本与命令。同一个 API 在 7.x 与 8.x 上行为不同是常态，不带版本的读数过一段时间就不可复算。

## 六、红线

- **不碰他人作品的内容**：只读、只提炼方法。代码 / 美术 / 音频 / 字体 / 译文正文一律不进仓库，正文引用单处 ≤ 15 行。
- **不提供拆包 / 反编译的工作流**：`.rpa` 解包、`.rpyc` 反编译只用于**自有工程**的调试与学习。
- **不引入 GPL 代码**：只登记，不复制。
- **不写本机绝对路径、账号、密钥、内网地址**：路径一律占位符。
- **不把一次性产物放进仓库**：中间输出放仓库外，确需留档的短证据直抄进正文。
