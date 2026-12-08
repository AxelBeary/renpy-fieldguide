# reachability_graph.py 自测记录（SELFTEST）

- 测试环境：Windows 25H2 / pwsh 8，`python` = Python 3.13.14，仅标准库。
- 测试日期：2026-09-09（2026-09-09 批 C 队 C4 腿 1）。
- 复现方式：下列每条命令均可原样在 `reachability-tool\` 目录下重跑；
  stdout 重定向存证文件保留在 `..\tmp\reach-fixtures\`（out-*.json）。
- **提升注（2026-09-11 主代理收口）**：本工具已从 `（未公开的内部台账）` 提升为 L1 自研工具，落 `tools/reachability/`；夹具移到本目录 `fixtures/`（`normal/game`、`findings/game`）。下列命令里的 `..\tmp\reach-fixtures\` 前缀在提升后对应本目录 `fixtures\`（从 `tools/reachability/` 运行）。主代理 2026-09-11 用 Python 3.13.14 复跑 1a(exit0)/1b(exit2,unreachable3,orphans2)/2(exit1 防假绿灯)/2b(exit1)/4(exit2,unreachable15,靶子 c_deliberately_unreachable FOUND) 全绿；自测3(空工程)夹具 empty/game 未随提升保留(空目录不进 git)，需要时临时 mkdir 复现。
- pwsh 注意事项：PowerShell 重定向原生程序 stdout 默认按系统码页解码会乱码，
  复现前先执行 `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8`。
  这是终端显示问题，工具 stdout 本身始终是合法 UTF-8 JSON。

退出码语义：`0` = 干净；`1` = 工具错误（含路径不存在）；`2` = 有发现。

---

## 自测 1：正常夹具（含 findings 夹具验证检出能力）

### 1a · 干净夹具（预期：退出 0，零发现）

```powershell
python reachability_graph.py ..\tmp\reach-fixtures\normal\game > ..\tmp\reach-fixtures\out-1a-normal.json; $LASTEXITCODE
# 输出：0
```

存证 `out-1a-normal.json` 要点：
- counts：files=1，labels=4，entries=1，edges=4，reachable=4，unreachable=0，全部发现类为 0。
- `next_label` 的入边恰为 1（来自 `fallthrough_demo` 的**落穿边**）——夹具特意让
  next_label 唯一入边是落穿，若工具漏加落穿边它会被误报孤儿（开发期真实抓到过）。
- 退出码 **0**，符合"全可达 → 干净"门禁语义。

### 1b · findings 夹具（预期：退出 2，全发现形态各报一项）

```powershell
python reachability_graph.py ..\tmp\reach-fixtures\findings\game > ..\tmp\reach-fixtures\out-1b-findings.json; $LASTEXITCODE
# 输出：2
```

存证 `out-1b-findings.json` 预期/实际对照（全部一致）：

| 发现形态 | 预期 | 实际 |
|---|---|---|
| 孤儿 label | `orphan_label` | ✓ script.rpy:24（无任何入边） |
| 链式不可达 | `unreachable_chain` → `unreachable_tail` | ✓ chain 报孤儿，tail 报"入边 1 条，但来源均不可达"（reason 区分生效） |
| 死分支 | menu"走进死路"→ dead_end | ✓ menu_line=11，targets=["dead_end"]，note 说明判定依据 |
| 动态跳转警告 | `jump expression ("ending_" + route)` | ✓ kind=jump_expr，script.rpy:18，附原代码 |
| testcase 入边 | `run Jump("ending_a")` 算入边 | ✓ entries 含 `ending_a (kind=testcase, testcases.rpy:7)`，ending_a 判可达 |
| caveat 提示 | 有动态跳转时提示静态口径局限 | ✓ 顶层 caveats 1 条 |

counts：labels=7，reachable=4，unreachable=3，orphans=2，dead_branches=1，dynamic_jumps=1。退出码 **2**。

---

## 自测 2：路径不存在（防假绿灯）

```powershell
python reachability_graph.py ..\tmp\reach-fixtures\does-not-exist > ..\tmp\reach-fixtures\out-2-nonexistent.json; $LASTEXITCODE
# 输出：1
python reachability_graph.py <仓库根>\sandbox\renpy-lab\gaem > ..\tmp\reach-fixtures\out-2b-typo.json; $LASTEXITCODE
# 输出：1   （sandbox 目录名打错一个字母的真实场景）
```

两份存证 stdout 均为：
```json
{"ok": false, "error": "路径不存在: <传入路径>（防假绿灯：目录打错时不得静默返回 0 个问题）"}
```
退出码 **1**。目录打错不会静默产出"0 个问题"的假绿灯报告。

---

## 自测 3：空工程（预期：ok=true，0 label，退出 0）

```powershell
python reachability_graph.py ..\tmp\reach-fixtures\empty\game > ..\tmp\reach-fixtures\out-3-empty.json; $LASTEXITCODE
# 输出：0
```

存证 `out-3-empty.json` 要点：counts 全 0（files/labels/edges 均 0），`ok: true`；
warnings 恰 1 条"未找到 label start（可达性种子仅由 testcase/config/screen 引用构成）"——
这是对空工程的如实提示而非报错。退出码 **0**。

---

## 自测 4：沙盒工程必报 `c_deliberately_unreachable`（防假绿灯靶子）

```powershell
python reachability_graph.py <仓库根>\sandbox\renpy-lab\game > ..\tmp\reach-fixtures\out-4-sandbox.json; $LASTEXITCODE
# 输出：2
```

存证 `out-4-sandbox.json` 要点（**只读分析，未改沙盒任何文件**）：

- counts：files_scanned=20（tl/ 等 68 个文件默认排除），labels=63，entries=21，
  edges=57，reachable=48，**unreachable=15**，orphans=6，dynamic_jumps=0。
- **靶子报出**：`c_deliberately_unreachable`（c_probe.rpy:354，孤儿：无任何入边且非入口）✓
- 15 个不可达的构成（与人工抽查核验一致，见下节）：
  - a5 系列 5 个：a5_h.who、a5_dup、a5_dup2、a5_tlid（以上孤儿）+ a5_tlid_after（链式）
  - b2v 系列 9 个：b2v_menu（孤儿）+ 8 个 b2v_demo_*（链式）
  - c 系列 1 个：c_deliberately_unreachable（靶子）
- 退出码 **2**。

---

## sanity：官方 tutorial 工程（已知入口形态最刁钻的真实工程）

```powershell
python reachability_graph.py <RenPySDK>\tutorial\game > ..\tmp\reach-fixtures\out-sanity-tutorial.json; $LASTEXITCODE
# 输出：2
```

存证 `out-sanity-tutorial.json` 要点：
- counts：files_scanned=24（排除 212 个，主要是 tl/），labels=68，entries=27，
  reachable=**66**，unreachable=2，dynamic_jumps=1（script.rpy 的 `call expression tutorial.label`）。
- 入口识别亮点：tutorial 用 `Tutorial("label名", ...)` 数据驱动注册入口，工具的
  `assumed_entry`（调用形态行字面量命中已知 label 名）识别出全部此类入口。
- 仅剩 2 个不可达：`a_label`（indepth_text.rpy:20）、`warp_screen_displayables`
  （tutorial_screens.rpy:485）。grep 核实两者入口均为台词内 `{a=jump:label}` 文本
  超链接——README"已知局限 #2"声明在案的形态，属预期误报，需人工核对。

---

## 自测过程中发现并修复的问题（真实抓 bug 记录）

1. **顶层 label 落穿边未实现**（自测 1a 抓出）：初版 next_label 被误报孤儿。修复：
   按文件序对相邻顶层 label 做落穿连边，且用 `seq_alive` 分支感知判定块尾是否真有活流。
2. **`jump expression (括号形式)` 漏识别**（自测 1b 抓出）：初版 dynamic_jumps=0。
   修复：跳转语句目标组改为可选，无静态目标即归入动态跳转记录。
3. **testcase 文件名前缀冲突**（自测 4 抓出）：A 队 testcase 文件按命名规范叫
   `a*_test.rpy` 而非 `testcases*.rpy`，其 `run Jump` 未被识别导致误报。修复：
   判定改为"文件名 testcases\* **或** 文件顶层含 testcase 块"（内容判定更本质）。
4. **夹具自身 bug**：findings 夹具 orphan_label 忘写 return，落穿给 unreachable_chain
   加了入边；修复夹具（补 return）后 orphans 恢复预期 2 个。
5. **tutorial 适配**：sanity 初跑 65/68 不可达，根因是 `Tutorial("label",...)`
   数据驱动入口不覆盖；pass C 扩展通用字符串引用扫描（assumed_entry）后 66/68 可达。

---

## 人工抽查核验（5 个判定，超出任务要求的 2-3 个）

对沙盒 out-4-sandbox.json 的不可达结论逐个用 grep 只读核验（全目录含 tl/）：

1. **c_deliberately_unreachable**：全目录 grep 仅命中定义处与注释行，零引用 → 判定正确（靶子确认）。
2. **a5_h.who**（点号 label）：工具正确解析该非标形态；grep 全目录零引用（仅定义）→ 判定正确。
3. **a5_dup / a5_dup2**：仅命中定义处与 tl/ 译文块（`translate xxx` 块不是 label 引用）；
   tl/ 默认排除后零污染 → 判定正确。
4. **a5_tlid → a5_tlid_after**：源码确为 a5_tlid 内 jump 到 a5_tlid_after，二者均无外部
   入边，工具报"孤儿 + 链式"与源码完全一致 → 判定正确。
5. **b2v_menu 及 8 个 b2v_demo_***：B 队源码注释明写这类 demo 靠开发控制台
   （shift+O 手输 `jump b2v_menu`）直达，静态口径下如实报出属预期（README 局限 #3），
   可通过补 testcase 引用消除 → 判定正确。
