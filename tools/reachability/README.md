# reachability_graph.py —— Ren'Py 静态调用图 / label 可达性分析工具

官方 **lint 不检查 label 可达性**（2026-09-09 批已对 113 页官方文档全库 grep 核实，
见 `techniques/qa--官方-lint-不查-label-可达性...md`）。本工具补这个盲区：
对工程 `game/` 目录做**只读**静态分析，建 label 调用图，报出不可达 label、
孤儿 label、死分支、入口清单与各类警告。结果 JSON 走 stdout，可直接进 CI 门禁。

- 语言：Python 3 单文件，仅标准库。
- 许可证：MIT（本仓库 tools 收编时可按仓库规范登记）。
- 安全性：默认只报告，**绝不修改任何被分析文件**；不跑引擎。

## 用法

```
python reachability_graph.py <game目录|工程根|.rpy文件> [选项]
```

目标可以传 `game/` 目录、工程根（自动解析其下 `game/`）或单个 `.rpy` 文件。

| 选项 | 说明 |
|---|---|
| `--exclude <段名>` | 追加排除目录（按相对路径任一段匹配，可多次） |
| `--include-tl` | 不排除 `tl/` 翻译目录（**默认排除**） |
| `--with-edges` | JSON 附带全部边（默认只带节点与发现项） |
| `--no-fail` | 有发现也退出 0 |
| `--version` | 版本 |

### 输出契约

- **结果 JSON 走 stdout，过程日志走 stderr**（stderr 不混入 JSON）。
- 顶层必有 `"ok": true/false`；参数错误、**路径不存在**输出
  `{"ok": false, "error": "..."}` 且退出码 1（防假绿灯：目录打错不会静默返回 0 问题）。
- 退出码：`0` = 干净（全可达且无死分支）；`2` = 有发现（存在不可达 label 或死分支）；
  `1` = 工具自身错误。`--no-fail` 时有发现也退 0。

### JSON 关键字段

`counts`（各计数）、`entries`（入口清单：label/kind/出处，kind 含 `start`、
`testcase`、`config_reference`、`assumed_entry`、`screen_action`、`replay`、
`renpy_api`）、`unreachable`（不可达 label，附 reason 区分孤儿与链式不可达）、
`orphans`（无任何入边且非入口）、`dead_branches`（menu 选项 jump 指向无出路
label）、`dynamic_jumps`（jump/call expression 等动态跳转警告）、
`unresolved_references`（动态目标引用，如 `Jump(变量)`）、`warnings`（解析警告，
带 文件:行号）、`labels`（全节点：入边数/可达性/是否入口）。

## 解析覆盖

**节点**：`label 名:` / `label 名(参数):`（label 名支持点号，如 `a5_h.who`）；
`label` 定义正则带冒号，排除按钮的 `label "..."` 属性；读文件 `utf-8-sig` 兼容 BOM。

**边**：
- `jump` / `call` 静态目标（`call ... from _x` 的 from 子句不影响）；
  `call screen xxx` 正确排除（那是调 screen 不是调 label）
- `jump expression` / `call expression` / 裸 `jump (表达式)` → 记动态警告，不产生静态边
- menu 选项体内的 jump/call（选项带 `if` 条件也覆盖）
- **label 落穿**（一个 label 顺序流入下一个）：带分支感知——用 `seq_alive`
  递归判定块尾是否真的有活流（`menu` 所有选项都 jump 走则不落穿、`if/else`
  全分支终断则不落穿、`return`/`jump` 终断），宁漏报不可达、不误报
- `$ renpy.jump("x")` / `renpy.call("x")` 等 Python 侧跳转（label 块内算出边）

**入口种子**（可达性起点）：
- `label start`（存在时）
- **testcase 引用**：文件名 `testcases*.rpy`，或任何顶层含 `testsuite`/`testcase`
  块的文件（队伍前缀命名规则下 testcase 文件不一定叫 testcases*.rpy），其中的
  `run Jump("x")` 算入边（qa 卡口径：否则只被 testcase 引用的 label 误报不可达）
- `config.*` 行中精确命中已知 label 名的字面量（`config_reference`）
- 其他调用形态行（`$` / `define` / `default` / `标识符(...)`）中精确命中已知
  label 名的字面量 → **假定入口**（`assumed_entry`）。官方 tutorial 的
  `Tutorial("label名", ...)` 数据驱动入口就是这样识别的
- screen 内 `Jump("x")` / `Replay("x")` action（用户可点击进入）
- 非 label 上下文的 `renpy.call_in_new_context("x")` 等

## 已知局限（诚实声明）

1. **动态跳转目标不可静态解析**：`jump expression`、`call expression`、
   `renpy.jump(变量)`、`Jump(变量)` 只警告不解析。有动态跳转时 JSON 顶层
   `caveats` 会提示：unreachable 结论仅基于静态边，**可能高估不可达数量**。
2. **文本标签跳转不解析**：台词里的 `{a=jump:label}` 超链接（官方 tutorial 的
   `a_label`、`warp_screen_displayables` 就是这种入口）会被误报为不可达，需人工核对。
3. **开发控制台直达入口**：`shift+O` 手输 `jump xxx` 的调试 label（沙盒 b2v_menu
   即此形态）静态上无入边，会被如实报出；属预期，可加 testcase 引用消除。
4. **数据驱动入口靠启发式**：`assumed_entry` 只识别"字面量精确命中已知 label 名"
   的调用行；把 label 名拼进变量再跳转的写法识别不了（归入动态跳转警告）。
5. **行级启发式解析**：跨行字符串续行、罕见语法可能解析偏差；`python:` 块内的
   `renpy.jump` 因可能在 if 分支内，保守视为不终断顺序流。
6. **落穿判定保守**：`while`/`for` 循环体一律视为可落出；嵌套 label 块尾后语句
   的精细可达性不深究（宁漏报不误报）。
7. `tl/` 默认排除：译文文件不参与建图（其 `translate xxx_hash:` 块不是 label 定义，
   但排除可避免无关解析噪音）。

## 与 testcase（腿 2）的分工

静态图查"结构上有没有死角"（快、全覆盖、但有动态盲区）；
testcase 全跑查"实际跑起来能不能到"（真、但只能覆盖写出来的用例）。互补，不可互替。
