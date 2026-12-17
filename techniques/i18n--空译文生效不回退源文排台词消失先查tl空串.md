# 空译文生效且不回退源文，排「台词消失」先查 tl 空串

## 适用场景

排查「切到某语言后某句台词直接消失/空白」；启用空壳语言（tl 目录在、译文没填）前评估后果；用 `translate --empty` 批量产待译脚手架时预知实机表现。

## 做法

- 引擎行为：台词块运行时按 (id, 当前语言) 命中即执行译文块，**空串照显空串，不回退源文**；只有 key 不存在才回退执行原文块 [SDK:renpy/translation/__init__.py:547-551]（a1-findings.md §5）。空壳语言一启用就是全篇无台词。
- 排查顺序：先看 `tl/<lang>/` 对应块译文是否 `""`（或 `e ""`），再查字体/渲染。观测点：say 执行后 `_last_say_what` 记录翻译后文本 [SDK:renpy/ast.py:1017]——空译文时它是 `''`，字体问题时内容在、字形缺，一测即分。
- `--empty` 产出的就是 `e ""` 空壳：实机该语台词全消失是预期行为，填一句亮一句。
- 兜底口径：`translate --count` 只统计「(id,lang) 块不存在」的缺失 [SDK:renpy/translation/generation.py:460-466]，已存在但填了空串的块不计缺失——空串漏翻要另扫 `e ""`，不能靠 --count。

## 出处

- A5 S3b 沙盒实测（2026-09-09）：探针块 tl/english a5_empty_probe_277a7d9a 译文填 `""`，跑 `python.exe renpy.py . test a5`（testcase a5_empty_fallback）——say 执行后台词内容为空串。实测原文如下（逐字抄自 A5 判据草稿 `a5-verdicts-draft.md` §1 裁定总表 #6 行的「坐实」与「证据」两栏）：

  ```text
  a5-probe-log.txt:518 `A6EMPTY\|lang='english'\|last_say_what=''`
  ```

  ⚠ 草稿里的 `a5-probe-log.txt:518` 行号现已失效（该日志被后续跑批复写，见台账），读数本身以草稿摘录为准。
- 机制源码：[SDK:renpy/translation/__init__.py:547-567]（仅 key 不存在才回退）、[SDK:renpy/ast.py:1017]（观测点定义），经 a1-findings.md §5 逐行核对。

## 验证状态


## 反例

- 别把空译文消失当字体 tofu 去换字体——判据看 `_last_say_what`：空译文是内容真空（`''`），字体问题是内容在、字形缺。
- 别反向利用「留空自动显示原文」：8.5.3 不回退；想让某句显示原文得让该块 key 不存在（删译文块），填 `""` 无效。
- 别拿 `translate --count` 全绿当「译文完整」证据：空串块不计缺失，典型假绿灯。

## 升级条件

跨版本（7.3.5/8.0.3/8.1.3）实测一致后可收掉 ❓ 边界；与「空壳语言白屏」排查、`--empty` 脚手架流程合并进 renpy-vn-translation 的验收闸门节（补一条 `e ""` 空串扫描）。
