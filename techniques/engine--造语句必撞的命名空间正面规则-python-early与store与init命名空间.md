# engine--造语句必撞的命名空间正面规则-python-early与store与init命名空间

## 适用场景
写 `renpy.register_statement` / CDS / 自定义文本标签，搞不清注册代码放哪个块、helper 模块怎么被 `import`、`config:`/`gui:`/`store` 这些命名空间什么时候能改；或想给语句配一份能被 `$`/`python:` 调的 Python 等价体。

## 做法
1. **登记＝编译期，必须 `python early:`**：`python` 语句的 `early` 关键字走 `ast.EarlyPython`（解析期执行）；普通 `init python` 太晚。官方 `voice` 就是 `python early hide:`。`hide` 让块内变量不外泄。
2. **脚本命名空间默认 `store`**；`$`/`python`/`define` 写进 `store`，`python in store.<名>` 改写目标命名空间（`store = "store." + dotted_name`）。CDS 的 `execute` 就跑在 store 语境里。
3. **带冒号的命名空间＝init 期，开局后不得改**：`config:`/`build:`/`define:`/`director:`/`gui:`/`bubble:`。运行期可读写的：`renpy`/`ui`/`im`/`style`/`preferences`/`persistent`。`ui`/`im` 多数已废弃，别在 CDS 里靠它们画图。`gui:` 相关 define 在翻译切换时会重跑。
4. **helper 模块被 import**：`RenpyImporter` 插在 `sys.meta_path[0]`，让 `import` 走 Ren'Py 搜索路径；无 `__init__.py` 的目录当 namespace package；`_ren.py` 被排除（预处理件）；要把自定义包加进来用 `renpy.add_python_directory(path)`，且必须在 `import` 之前调。
5. **等价形式有代价**：给 CDS 配纯函数等价体时清楚——用等价形式会**丢 lint 检查与预测优化**、部分特性失效（如"跳过已看过"只有原生 say 有）；proxy functions 是把普通函数当角色用的反方向，`interact=True` 恒被传入、务必 `**kwargs` 转发或忽略。

## 出处
- `[SDK:renpy/parser.py:1083-1102]`（early/hide/in store→EarlyPython）、`[SDK:renpy/common/00voice.rpy:602]`（`python early hide:`）、`[SDK:renpy/importer.py:142-360,220,340-351]`（meta-path importer / `_ren.py` 排除 / `add_python_directory`）。`[DOC:namespaces.html]`（init 命名空间冒号约定、ui/im 废弃）、`[DOC:statement_equivalents.html]`（等价代价、proxy functions、`interact=True`）。
- 逐键/正面版全表见 `skills/renpy-extend/references/statement-contract.md` §3–§4。

## 验证状态
✅ 一手读源码 + 官方页；❓ 未实机跑（"init 命名空间开局后改会炸"是文档约定 + SKILL.md 硬约束#3 的同类，未在此复测）。

## 反例
- `init python: renpy.register_statement(...)` ❌——晚于编译期，用该语句处报 `unknown statement`。
- 开局后 `python:` 里改 `config.xxx` / `gui.xxx` ❌——init 期命名空间，应放 `init python`/`define`。
- 把 say 的关键路径全用 `$renpy.say(...)` 等价体写 ❌——丢 lint/预测/跳过已看，等于自废检查。

## 升级条件
`python early` 语义（`parser.py:1083`）、`importer` 的 `_ren.py`/`add_python_directory`、或 `namespaces.html` 冒号约定变动即复核；SDK 版本绑定 / 180 天。
