# engine--局部标签-global-local全限定名与可达性图对相对点号式的盲区

## 适用场景
用 8.5.0+ 的 Local Labels（给任意全局标签挂子标签、跨文件拆分章节体），或用仓库那台 `tools/reachability/reachability_graph.py` 做 label 可达性审计时发现局部标签"不见了/被判动态"。

## 做法
1. **引擎把局部标签归一成全限定名 `global.local`**：`Lexer.label_name()` 遇 `.x` 用当前 `self.global_label` 补成 `global.x`，AST 节点存的就是全名；`label_statement` 解析时 `set_global_label` 记住全局段，于是同体内 `jump .x` 能解析。声明三写法：全局体内 `label .x:` / 别处 `label global.x:`（不声明 global 本体）/ 引用 `jump .x`（同体）或 `jump global.x`（跨体）。控制台拒绝未限定 `.x`。
2. **给可达性工具写标签时用全限定式**，别用相对点号式。因为工具的 `RE_LABEL`/`RE_JUMP_CALL` 都要求名首字符是字母/下划线：
   - `label .x:`（相对式声明）→ 不匹配 → **节点根本不进图**。
   - `jump .x`（相对式跳转）→ target=None → 走"动态/表达式"分支，记进 dynamics **不建边**。
   - `label g.x:` / `jump g.x`（全名式）→ 正常入图、正常建边。
3. 引擎侧两种写法等价，差异纯在工具的文本级解析——所以"可达性图算错"只发生在相对点号式那批标签上。

## 出处
- `[SDK:renpy/lexer.py:1176-1219]`（`set_global_label`/`label_name` 拼 `global.local`）、`[SDK:renpy/parser.py:1107-1110,686,740,753,761]`（label/menu/jump/call 走 label_name）、`[SDK:renpy/common/00console.rpy:990]`（拒绝未限定局部标签）、`[DOC:label.html]`、`[DOC:changelog.html]` 8.5.0 "Local Labels"（放宽为可跨文件挂任意全局标签）。
- 工具正则 `[reachability_graph.py:45-46,56-57,181-182]`。机制详解见 `skills/renpy-extend/references/statement-contract.md` §7。

## 验证状态
✅ 引擎实现一手读源码；⚠️ 可达性工具盲区是读正则得出，本队**未跑该工具**（`config.cds_label_callbacks` 老工程关旗标同 §版本兼容）。`[DOC:changelog.html]` 命中 8.5.0 已一手核。

## 反例
- 章节 `chapter_1.part_2:` 用全名式（跨文件，changelog 例）→ 可达性图正常；但把它改写成在 `chapter_1:` 体内 `label .part_2:` + `jump .part_2` → 工具看不到 part_2，还可能把邻近误报不可达。
- 指望工具像引擎一样自动补 `.x`→`global.x` ❌——它没有全局标签上下文。

## 升级条件
若 `reachability_graph.py` 的标签/跳转正则改为兼容首字符 `.` 并维护全局标签上下文，则本条盲区解除、可写相对式；或 `label_name`/`set_global_label` 归一逻辑变动时复核。绑定 SDK 版本 / 180 天。
