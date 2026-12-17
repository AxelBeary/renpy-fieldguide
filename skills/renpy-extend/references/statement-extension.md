# L3 语法扩展——发明自己的 Ren'Py 语句与文本标签

> 触发条件：官方没有你要的语句/标签，必须自己造时才读这份。
> 适用范围：Ren'Py 8.x（Python 3），语法锚定本机 8.6.2 SDK 与 `<RenPySDK>\doc`。
> 失效条件：`register_statement` 参数表或 Lexer 接口变动即复核；SDK 版本绑定 / 180 天。

证据标注：`[SDK:路径:行号]` 源码、`[DOC:页名.html]` 官方文档（不带行号）、✅一手核实 / ⚠️源码有文档无 / ❓未跑实测。

## 1. Creator-Defined Statements（CDS）

在 `python early` 块里 `renpy.register_statement(name, parse=, execute=, ...)` 注册一条新语句。导出面 [SDK:renpy/exports/__init__.py:251]，机制详见 [DOC:cds.html]。

完整签名（23 个参数，官方文档逐名 [DOC:cds.html] ✅）：
`renpy.register_statement(name, parse, lint, execute, predict, next, scry, block=False|True|"script"|"script-possible"|"atl"|"atl-possible"|"possible", init, translatable, execute_init, init_priority, label, warp, translation_strings, force_begin_rollback, post_execute, post_label,
 predict_all, predict_next, execute_default, reachable, strict_expression)`。

- `parse(l)` 收 Lexer，返回任意对象交给 `execute`；`execute(o)` 运行期执行；`predict` 决定预测阶段行为。
- 8.6.2 新增尾参 `strict_expression=False`：为真时 parse 期从 lexer 取的 Python 表达式在加载时做语法检查，为假时只在求值时报错（`l.rest(strict=)` / 各表达式方法的 `expr=` 可逐次覆盖）；见 [SDK:renpy/statements.py:60]、[DOC:cds.html]。
- 最小骨架见 SKILL.md《一句话最小示例》。
- ⚠️ `register_statement("")` 可整条替换 say 语句：8.5 在线文档对该用法附警示，本地文档集未收录该警示——用前自行评估（[DOC:cds.html] 未证其安全，❓）。

### Lexer 方法（`l.` 上可用，[DOC:cds.html]）

`match / keyword / name / word / image_name_component / string / integer / float / label_name / simple_expression / delimited_python / arguments / eol / expect_eol / expect_block / subblock_lexer / checkpoint / revert / catch_error / error / require`。
其中 `expect_eol` [SDK:renpy/lexer.py:917]、`simple_expression` [SDK:renpy/lexer.py:1471]（一手定位）。
`renpy_statement()` / `renpy_block()` 可把控制流交回引擎处理标准语句。

### 给 screen 语言加自定义语句

`renpy.register_sl_statement("名", children=N)`（放 `python early`、文件首位）+ **必须配一个同名 screen** 供体；执行体即该 screen 的语法糖 use。审计判据：grep 到 `register_sl_statement("X"` 必须找得到 `screen X`，找不到即断链。`renpy.register_sl_displayable("名", 类, "", 位置).add_property(...)` 给 displayable 版加属性，定义 [SDK:renpy/sl2/slparser.py:607]。
✅（配方来源：`techniques/gui--register_sl_statement的执行体是同名screen语法糖.md`，一手 lint + init 断言）。

## 2. 自定义文本标签

`config.custom_text_tags`（包裹型 `{tag}...{/tag}`）[SDK:renpy/config.py:640] 与 `config.self_closing_custom_text_tags`（自闭合型）[SDK:renpy/config.py:643]，值为 `{标签名: 函数}` 字典（[DOC:custom_text_tags.html]）。

- 用来造自家 `{shake}`/`{whisper}`，不靠正则 hack。
- **标签函数不得有副作用、不得依赖游戏状态**——可能在预测阶段被随时调用（硬约束）。
- ⚠️ `config.replaced_text_tags` **不存在**（8.6.2 四通道 0 命中），别写。

## 3. Ruby 振假名（注音）

`{rb}注音基文{/rb}{rt}假名{/rt}` 一套 + `ruby_style` / `ruby_line_leading` / `line_overlap_split`（[DOC:text.html]、[DOC:style_properties.html]、[DOC:std-style-property-index.html]）。样式基类 `style ruby_text` 定义在 [SDK:renpy/common/00style.rpy:345]（一手定位 ✅）。

- 日文注音/中文生僻字注释的官方通道；`【` 必须写成 `【【`（转义），history 窗口要一并设。

## 4. 文本转义与节奏冷门点

`{{`→`{`、`【`→`【【`；节奏标签 `{w}`/`{w=1.0}`/`{p}`/`{nw}`/`{fast}`/`{done}`/`{clear}`；screen 串里的 `!i` 转换旗标（跳过一次插值解释）。不写对会静默丢字或报错。[DOC:text.html]、[DOC:screen_optimization.html]。

## 5. 官方内置名总表（撞名自检）

`define` 前对照 [SDK:renpy/common/00library.rpy:350-419] 的内置转场/transform/displayable 混编清单做撞名自检——自定义名吃掉内建名时 lint 未必报。也是「内置转场到底有哪些」的权威可抄清单。

## 6. 翻译豁免：`renpy.notl_file(fn)`

把指定文件的字符串从翻译流水线豁免，防内部代号/日志串/水印被顺手翻掉。定义 [SDK:renpy/exports/loaderexports.py:128] ✅，导出 [SDK:renpy/exports/__init__.py]。⚠️ docstring 自标 `:undocumented:`，117 页文档零命中，**只能给源码锚点**，不得当文档背书的推荐做法。
