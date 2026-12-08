# 字体覆盖必须用 translate style 块，gui 变量法在 8.5.3 实测不生效

## 适用场景

多语言工程给目标语言换字体（韩/泰等默认西文字体零覆盖、上屏成片方块）时，写 `tl/<lang>/` 字体覆盖文件的方案选型；接手旧工程时判断既有的「translate python 改 gui.*_font」写法是否真的在起作用。

## 做法

正解（乙派，translate style 块）：

```renpy
translate ko_KR style default:
    font "SourceHanSans-VF.otf"

translate ko_KR style say_label:
    font "SourceHanSans-VF.otf"
```

- 按需逐样式枚举覆盖（某在制项目 覆盖了 default/gui_text/say_label/input/button_text/label_text/prompt_text/choice_button_text/hyperlink_text 九个）。
- 断行语言 `gui.language` 的设置仍走 `translate <lang> python:` 块赋值，与 style 块并存，两手都要（JP korean_fonts.rpy:35-36 同文件并用）。
- 错误形态（甲派，gui 变量法）：`define gui.xxx_font = "a.ttf"` + `translate <lang> python: gui.xxx_font = "b.ttf"`——gui 变量确实会变，但 style 属性 init 期求值固化，不随变量重求值。
- 文件落 `tl/<lang>/`（语言目录机制 [SDK:renpy/translation/__init__.py:105-111]，a1-findings.md §3）。

## 出处

- A5 S8 沙盒实测：探针 sandbox/renpy-lab/game/a5_fonts.rpy 甲乙两派各一组（字体只用引擎内置 DejaVuSans，零外部文件），判据为打印 style 对象实际取值；testcase a5_font_override 随 `test a5` 跑出。两行判据日志实测原文如下（逐字抄自 A5 判据草稿 `a5-verdicts-draft.md` §4-S8「实测回答」三项）：

  ```text
  - **实测回答（2026-09-09 21:53 test a5 顺带跑出）：甲派（gui 变量法）实际不生效；乙派（translate style 块）生效。** S8 两行日志（a5-probe-log.txt:521/526）：
    - `S8|lang=None|gui='DejaVuSans.ttf'|styleA='DejaVuSans.ttf'|styleB='DejaVuSans.ttf'`（基线三者一致）
    - `S8|lang='english'|gui='DejaVuSans-Bold.ttf'|styleA='DejaVuSans.ttf'|styleB='DejaVuSans-Bold.ttf'`
  ```

  ⚠ 草稿里的 `:521/:526` 行号现已失效（`a5-probe-log.txt` 被后续跑批复写，见台账），读数本身以草稿摘录为准。
- 某在制项目 game/tl/ko_KR/korean_fonts.rpy:1-4 注释互证（「只改 gui.* 变量无效……必须用官方按语言翻译样式写法」），:6-31 即乙派落地实例。
- 甲派写法形态来源：某在制项目 tl/ko_KR|th_TH/style_fonts.rpy:4-10（`translate <lang> python: gui.*_font=...`，见 projects-findings.md §一6）；机制侧（切语言时 clean_store 回滚 gui + 重放 defaults + 重跑 tl python 块）见 a4-findings.md §1 [SDK:renpy/translation/__init__.py:786-808]。

## 验证状态

✅ 一手实测（Ren'Py 8.5.3.26051504，Windows，2026-09-09）：english 行 gui 变量已变 Bold、styleA 仍 Sans、styleB 变 Bold。SB 项目正文即甲派写法，其实机效果未跑过——按本卡应视为无效写法对待。

## 反例

- 甲派实测数据即反例：`S8|lang='english'|gui='DejaVuSans-Bold.ttf'|styleA='DejaVuSans.ttf'|styleB='DejaVuSans-Bold.ttf'`——变量变了、样式没跟上；且基线行三值一致，肉眼截图极易误判两派都行。
- 不要把「gui 变量法无效」泛化到一切 gui 设置：gui.language 这类非样式属性仍走 translate python 块。
- 不要用截图当判据：style 对象取值打印才是硬证据。

## 升级条件

与 a4-findings 的字体诊断决策树（tofu 分层排查）是同一主题的选型面与排查面；攒齐「覆盖选型（本卡）+ 缺字诊断决策树 + thaic90 病历」三张后，合并成「多语言字体」节并入 renpy-vn-translation 与 renpy-ui。
