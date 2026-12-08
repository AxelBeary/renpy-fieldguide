# 翻译 ID 撞车后缀 _N 按 base 独立计数，而非按 label

## 适用场景

读/写 tl 文件做译文对位搬运时解释块名里的 `_1`/`_2` 后缀；手写 tl 块命名；脚本重排/合并后译文块对不上号时排查归属；写翻译批量工具的 ID 映射逻辑。

## 做法

- 块 id 公式：label 非空 → `label.replace(".", "_") + "_" + digest`；无 label → 纯 digest。digest = 块内每个 Say 节点 `get_code() + "\r\n"` 逐条 md5 取 hex 前 8 位 [SDK:renpy/translation/__init__.py:317-321、343-356]。
- 撞车消解（unique_identifier [:317-335]）：从空后缀起 `while id_exists(base+suffix): i += 1; suffix = "_" + str(i)`，每次调用 i 从 0 重来——**N 按 base（label+digest 组合）独立计数**；id_exists 的存在性检查是全局的（本次已分配集合 + 全局已登记 default_translates + 显式 id 集，[:308-315]）。
- 推论：同 label 同句第 2 条 → `_1`、第 3 条 → `_2`；同 label 不同句各自独立计数；**异 label 同句 base 不同，根本不撞**，各自从无后缀起。
- 判断两块会不会撞要看 Say.get_code() 是否逐字相同——它含说话人、say 属性、@临时属性、显式 id、with/参数，不是纯台词文本 [SDK:renpy/ast.py:913-947]。

## 出处

- 源码：[SDK:renpy/translation/__init__.py:317-335、343-356、308-315]（a1-findings.md §1/§2 逐行核对）。
- A5 S2 沙盒实测（8.5.3，`translate english` 产物块名实录，a5-verdicts-draft.md §1 #4）：同 label 同句两块得 `a5_dup_cf15d514` / `a5_dup_cf15d514_1`；异 label 同句得 `a5_dup2_cf15d514`——digest 与 label 名无关。
- 实战样本（只给路径行号）：某在制项目 tl/en_US/chapter0.rpy:380/410/416/419（`chapter0_2_442941ca_1` 至 `_4`）与 chapter0A.rpy:313/316/412/439/460/519（`chapter0A_4_442941ca_1` 至 `_6`）——同一摘要 442941ca 挂两个不同 label、计数各自从 `_1` 独立起（projects-findings.md §二2）。

## 验证状态

✅ 源码级逐行核对 + ✅ 沙盒实测（Ren'Py 8.5.3.26051504，2026-09-09）+ ✅ 实战样本 10+ 处。

## 反例

- 反向误判也别犯：同 digest 跨 label 不是撞车（a5_dup 与 a5_dup2 的 digest 同为 cf15d514 但 label 不同，base 不同，两块都无后缀）。
- 只比台词文本猜 digest 必错：文本相同、说话人或属性不同，digest 就不同，不会撞。

## 升级条件

并入 renpy-vn-translation 的「tl 结构与译文对位搬运」节；将来做译文搬运/对位工具时，本条即其 ID 映射逻辑的规范来源。
