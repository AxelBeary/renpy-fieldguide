# engine--register_statement 的 block 七值与登记时机-python-early-跨文件不可自用

> 口径注：卡名里的"block六态"是旧计数错，正解为**七个合法值**（`[SDK:renpy/statements.py:282]` 白名单原文，2026-10-10 一手回读＋实机双证）。卡名沿用旧名没有改名，是为了不拆已建立的引用链；改名动作归后续人工触发。

## 适用场景
要自己造一条 Ren'Py 脚本语句（`renpy.register_statement`，即 `statements.register`），纠结 `block` 该填什么、注册代码该放哪个块、为什么语句"能解析却 unknown statement / 什么都不做"。screen 语言的 `register_sl_statement` 另见 `gui--register_sl_statement的执行体是同名screen语法糖.md`。

## 做法
1. **`block` 只有七个合法值**（2026-10-10 一手回读 `[SDK:renpy/statements.py:282]` 白名单原文校正；旧稿与卡名写"六态"是计数错）：`False`（默认，不期望块）/`True`（必须有块，内容由 `parse` 自己读 `l.subblock_lexer()`）/`"possible"`/`"script"`（块按 Ren'Py 脚本解析）/`"script-possible"`/`"atl"`（块按 ATL，执行时以 `atl=` 关键字传）/`"atl-possible"`。**填别的值直接 raise**，不是静默降级。
2. **注册必须在 `python early:` 块里**（普通 `init python` 太晚，脚本编译期就要读前缀字典树）。文件名用 `01xxx.rpy` 前缀保证先加载。
3. **不能在定义它的同一个文件里使用这条语句**——该文件早于注册点已解析完，trie 里没这名字就当 say 处理 → `unknown statement`。
4. 缺钩子＝功能静默缺席（调用侧 `registry[name].get(method)` 取不到返回 None 就跳过）：只写 `parse` 不写 `execute` → 能过 lint 但执行时空壳。`parse` 才是事实必填。
5. `init=True` 与 `execute_init` 二选一（包 init 块会让两者同刻跑）；给了 `label` 函数会自动置 `force_begin_rollback=True`；给了 `post_execute`/`post_label` 改的是 .rpyc 内容，需 Force Compile。

## 出处
- `[SDK:renpy/statements.py:282-283]`（block 白名单校验 raise）、`[SDK:renpy/statements.py:37-61]`（签名 23 参：8.6.2 新增 `strict_expression=False`；8.5.3 为 22 参）、`[SDK:renpy/statements.py:301-318,346-354]`（block 分支/init 包裹/post 节点）、`[SDK:renpy/exports/__init__.py:250-252]`（别名真身）、`[SDK:renpy/parser.py:1087-1106]`（EarlyPython）、`[SDK:renpy/common/00voice.rpy:602,645-652]`（官方 `python early hide:` 注册 voice）。`[DOC:cds.html]` Usage 三条硬规则。
- 深契约（逐钩子回调点、负证据三名不存在）见 `skills/renpy-extend/references/statement-contract.md` §1。

## 验证状态
⚠️ 一手读源码 + 官方文档，✅ 机制核实；✅ **`block` 非法值报形已实机**（2026-10-10 沙盒探针 P1：`Exception: Unknown "block" argument value: block`，发生在 `python early` 注册期）；❓ 仍未实机："跨文件不可自用"的报错形态与 `unknown statement` 现象（并行期推断，收口未补测）。"跨文件不可自用"来自 `[DOC:cds.html]` 原文与解析顺序推断，未实测报错形态。**8.6.2 复核**：`register` 签名 23 参（新增 `strict_expression=False` [SDK:renpy/statements.py:60]），默认 False 保持旧行为；传 True 时 parse 从 lexer 取的 Python 表达式会在加载期查语法（[SDK:renpy/statements.py:236-242]、[SDK:renpy/statements.py:322]），官方 `voice` 现传 `strict_expression=True`。

## 反例
- `block="block"` ❌——旧库房卡 `statement-extension.md` 把合法值误写成含 `"block"`，真实无此值，填了必 raise（**2026-10-10 沙盒实跑已确认：`Exception: Unknown "block" argument value: block`**，主代理探针 P1；旧库房卡已同步订正为七值全集）。
- `renpy.register_statement("weather", parse=...)` 只给 parse ❌——能过 lint，跑起来啥也不显示（漏 execute）。
- 把 `register_statement` 写进 `init python:` 或写在用这条语句的同一文件 ❌——`unknown statement`。

## 升级条件
若 `register` 参数表/`block` 白名单在 `statements.py:282` 变动，或 `python early` 不再是编译期唯一入口，即复核本卡；SDK 版本绑定 / 180 天。
