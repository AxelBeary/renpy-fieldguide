# ATL 零时长 repeat 触发内建防护，有时长 repeat 安全

## 适用场景

写待机动画（呼吸、悬浮、震动、跳动）用 ATL `repeat` 无限循环时——判断"会不会卡死、会不会崩"；以及在测试网里造"必须失败"的阳性对照用例时。

## 做法

循环块内**每条 clip 都要有时长**：

```renpy
# 正确：有时长循环，安全
transform breathe:
    alpha 1.0
    linear 1.6 alpha 0.92
    linear 1.6 alpha 1.0
    repeat

# 错误：零时长 + repeat，渲染帧崩
transform bad_loop:
    linear 0.0 xalign 0.5
    repeat
```

原理：`repeat` 无限重启时，引擎在渲染帧检测"一个周期零推进"，判定真死循环并抛 `Exception: ATL appears to be in an infinite loop.`（[SDK:renpy/atl.py:1098]），崩栈直接定位到 ATL 源码行。只要块内有时长（`linear 0.05 xoffset 8` 这类），循环正常运转。

另一个关键事实：**有时长的 ATL 无限循环只作用于显示层，不阻塞脚本语句推进**——`breathe` 挂在立绘上，后面的 say/pause 照常走，待机动画与剧情推进互不干扰。

## 出处

- [SDK:renpy/atl.py:1098]（内建防护抛出点）
- 沙盒实测 C1-c 原文如下（逐字抄自 C1 六项实证记录 `c1-verdicts-raw.md` C1-c 段 L31-L32 / L34 / L36：阴性三形态正常推进 + 阳性零时长触发异常）：

  ```text
    - 形态1（repeat + xoffset 震动）、形态2（breathe：repeat + yalign/alpha）、形态3（Transform(function=) 规避版）三形态各 show + pause 0.2s，全部正常推进无异常。
    - 裁定：**有时长的 ATL 无限循环只作用于显示层，不阻塞脚本语句推进**，可安全用于待机动画。
    - `linear 0.0 xalign 0.5 + repeat`（零时长无限重启）→ 渲染帧触发引擎内建防护：
    - 测试网捕获该异常，用例 c_positive_atl_zero_repeat FAIL，traceback 完整指向 ATL 源位置（c1_positive_tmp.rpy:21）。
  ```
- [沙盒实测:（内部取证记录，未随库公开）:49-148]（完整崩栈 + "Executing ATL code at" 源定位）

## 验证状态

✅ 沙盒实测（2026-09-09，Ren'Py 8.5.3.26051504）：阴性轮三形态（repeat+震动 / breathe 双轴 parallel / Transform function 规避版）各 show + pause 全部正常推进；阳性轮 `linear 0.0 xalign 0.5 + repeat` 触发 atl.py:993 异常、被测试网捕获（用例预期 FAIL 如期发生——测试网有效性得证）。用例 c1_atl_loop PASS。已收进 renpy-script/references/staging-syntax.md §7。

## 反例

- `linear 0.0 xalign 0.5` + `repeat` 直接崩，且是**渲染帧崩**不是脚本行崩——崩栈指向 ATL 源，别去查脚本逻辑、别怀疑 say 语句
- 别把"无限循环"一律当危险品禁掉：有时长 repeat 是待机动画的正解，禁了它呼吸/悬浮演出就没了
- 阳性用例（预期 FAIL）在测试网里 FAIL 是**好事**——那是测试网能抓真问题的证明；看到红了先分辨是不是阳性对照轮
- `repeat` 须为块内最后一条（staging-syntax §7 既有条目），写进块中间是另一类错误
- 想做"抖一下就停"用有限次 clip（如 quake 的四段 xoffset）或 `repeat 3` 限次，别用零时长循环再靠引擎防护兜底

## 升级条件

引擎升级后若 atl.py 防护行为变化（阈值、报错文本、行号），更新本卡；再攒 1-2 张 ATL 陷阱卡（如 function() 回调驱动、choice 权重循环）后与 staging-syntax §7 合并成"ATL 陷阱清单"。
