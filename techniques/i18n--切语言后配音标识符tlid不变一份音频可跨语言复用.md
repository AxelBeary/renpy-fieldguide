# 切语言后配音标识符 tlid 不变，一份音频可跨语言复用

## 适用场景

用 config.auto_voice / voice_filename_format 给台词挂配音的工程；规划多语言配音资产时判断要不要按语言各备一套音频文件；排查「切语言后配音不响」。

## 做法

- 音频文件按 tlid 命名**一份**即可全语言通用：tlid 由台词块生成期从源码内容算出（`<label>_<8位md5>` 或无 label 纯 digest），输入不含语言信息，切语言只换译文块内容、id 不动。
- auto_voice 契约 [SDK:renpy/common/00voice.rpy:364-367]：值为 str 时按 `.format(id=tlid)` 解析出路径；为 Python callable 时收 tlid 作唯一参数，返回可播 loadable 才发声。
- 探针手法：callable 里把收到的 tlid 写日志，分别在语言 None 与目标语言下跑同一条 say，对比两行日志即可验证。

## 出处

- A3 探针实测（沙盒，2026-09-09）：两行日志 tlid 完全一致 → 同一音频文件可跨语言复用。实测原文如下（逐字抄自 A5 判据草稿 `a5-verdicts-draft.md` §2 单列节「结果」三项）：

  ```text
  - 结果（2026-09-09 21:53 test a5 实测）：**切语言后 tlid 不变 ✅**（两行日志对比）：
    - `a5-probe-log.txt:510` `A3VOICE|lang=None|tlid='a5_voice_probe_1003efbd'`
    - `a5-probe-log.txt:514` `A3VOICE|lang='english'|tlid='a5_voice_probe_1003efbd'`
  ```

  ⚠ 草稿里的 `:510/:514` 行号现已失效（`a5-probe-log.txt` 被后续跑批复写，见台账），读数本身以草稿摘录为准。
- 旁证：S5 对照态跑出的 `A3VOICE|lang='english'|tlid='a5_rtl_show_312bb57c'` 与 S2 `translate english` 生成的块名（a5-verdicts-draft.md §2 旁证注记）跨次运行一致。
- tlid 生成规则 [SDK:renpy/translation/__init__.py:317-321、343-356]（a1-findings.md §1 逐行核对）：digest 只由块内 Say 的 get_code() 决定。

## 验证状态

✅ 一手实测（Ren'Py 8.5.3.26051504，Windows，2026-09-09，auto_voice callable 探针两语言对比 + 跨次运行旁证）。

## 反例

- 最大的坑是想当然以为要按语言各备一份音频（按 lang 分目录、文件名带语言后缀）——白备，tlid 跨语言相同，一份就够。
- 给 say 加显式 id 子句可人工固定块 id（md5 退居 alternate [SDK:renpy/translation/__init__.py:360-372]），但 id 本身仍跨语言不变——显式 id 的用途是人工稳定块名、防脚本重排漂移，不是用来分语言的。
- 排「没声音」别先怀疑 tlid 变了：callable 返回 None 或路径不命中 loadable 同样静默无声（探针正是靠返回 None 实现零音频落地），先用日志确认实际收到的 tlid。

## 升级条件

实战项目（SB/JP）均未启用 auto_voice/voice 链路（projects-findings.md §一4/§二4）；等有项目真启用配音并跨语言复算一致后，与 dialogue.tab 链路知识合并成「配音本地化」节并入 renpy-vn-translation。
