# 官方 lint 不查 label 可达性，必须自建调用图或 testcase 全跑

## 适用场景

需要保证"所有结局都可达、没有死分支、没有孤儿 label"的场合：多结局 VN 的发布前 QA、长篇分支剧情的回归、接手别人工程后的结构体检。

**不适用于**：只想查语法错误、坏引用、未定义变量——那些 lint 确实查。

## 做法

lint 能查的与不能查的，先分清：

| lint **查** | lint **不查** |
|---|---|
| 死代码（未使用的 image 定义等） | **label 可达性 / 不可达分支** |
| 坏引用（引用了不存在的 image / label） | **音频文件是否存在** |
| 未定义变量 | 剧情逻辑矛盾 |

所以分支 QA 必须自己上，两条腿：

**腿 1 · 静态调用图**（查"结构上有没有死角"）
- 起点：`skills/renpy-ui/scripts/renpy_check.py` 已有**跨文件 jump/call 目标存在性检查**（`jump missing_target` → ERROR；`_` 前缀内部 label → 降级 WARN）。把它扩展成图即可
- 要覆盖的边：`jump` / `call` / `menu` 选项 / `return` / **label 落穿**（一个 label 结束直接流进下一个）/ `on` 语句 / `config.after_load_callbacks` 等间接入口
- 输出：不可达 label、死分支（menu 选项指向的 label 无出路）、孤儿 label、入口清单（`start`、`config.*` 引用的、Gallery/Replay 引用的）
- 解析陷阱（既有实现已踩过）：`label` 定义正则要求带冒号以排除按钮的 `label "..."` 属性；需预扫描收集 Character 定义，防止把 screens 里的 `keysym "…"` / `label "…"` 误报为台词；读文件用 `utf-8-sig` 兼容 BOM

**腿 2 · testcase 全跑**（查"实际跑起来能不能到"）
- `testcases.rpy` 里每条结局线一个 `testcase`，CI 全跑
- 官方语法：`testsuite` / `testcase` / `run Jump("lbl")` / `run Start()` / `advance until screen "choice"` / `advance until "某句台词"` / `click id "xxx" until not screen "yyy"` / `parameter language = [...]`
- 用 `renpy.is_in_test()` 在测试期跳过长演出、联网、等待，否则 CI 时间爆炸

**腿 3（可选）· 结局回收展示**：`persistent` 记录 + `Gallery`。官方已实现 `Gallery` / `MusicRoom` / `Replay` / History 回看，**别自己造**。

本仓沙盒里放了一个靶子供腿 1 自测：`sandbox/renpy-lab/game/c_probe.rpy` 的 `label c_deliberately_unreachable`（故意无任何入边，工具必须报出它，否则是假绿灯）。

## 出处

- ✅ `（未公开的内部台账）` §4.3、§6.2：作者自述「**我全文核实过，lint 不检查 label 可达性**（无 unreachable / dead code 类检查）」，核实方式是对 `<RenPySDK>\doc` 的 **8.5.3 的 113 页官方文档全文检索**
- `[DOC:testcases.html]` + `[SDK:<RenPySDK>\tutorial\game\testcases.rpy]`：官方测试框架实存，含 `parameter language = ["french", None]` 参数化多语言回归
- `[DOC:developer_tools.html]` 官方原话：**"using Lint is not a substitute for thorough testing"**
- `[DOC:rooms.html]`：Gallery / MusicRoom
- ✅ 本批 2026-09-09 沙盒实测旁证：`lint` 报告输出 `The game contains 3 menus, 5 images, and 0 screens`，**通篇没有任何可达性相关条目**，而工程里确实存在一个故意不可达的 label

## 验证状态

✅ 一手核实（113 页文档全库 grep）+ 本批沙盒旁证。Ren'Py 8.5.3。

⚠️ 边界：核实对象是 **8.5.3 的文档集**。更早版本是否同样不查，未逐版核实（但既有报告称"全库 grep 无 unreachable 类检查"，可合理推定长期如此）。

## 反例

- **不要**因为"lint 全绿"就宣布分支没问题。lint 全绿 + 有个结局永远走不到，这两件事完全可以同时成立
- **不要**只做腿 1 不做腿 2。静态图查不出"运行时条件永远为假导致的不可达"（例如某 flag 在任何路径上都设不上）；testcase 也查不出"结构上存在但没人跑过的死角"。两条腿互补
- **不要**用 `assert` 塞进生产脚本来做可达性检查——那是测试期手段，会污染存档与回滚
- **不要**指望 lint 查音频文件存在性。它不查，需要 `asset_audit.py` 兜底
- 静态图工具若**不解析 `testcases.rpy` 里的 `run Jump(...)`**，会把只被 testcase 引用的 label 误报为不可达。这是个真实的口径问题，实现时必须显式决定：testcase 入口算不算入边

## 升级条件

腿 1 的工具做出来、腿 2 的 testcase 样板跑通、并攒到"静态图 vs testcase 的口径差异怎么处理"的判断之后，**这三样合并进 `renpy-deep-scan` 技能**（它已经是"只读深度连锁扫描"的定位，可达性分析天然属于它）。

不建议单独建"分支可达性技能"——单个分析维度撑不起一个技能，会变成空壳。
