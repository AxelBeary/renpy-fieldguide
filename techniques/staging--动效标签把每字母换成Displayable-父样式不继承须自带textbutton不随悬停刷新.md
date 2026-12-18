# 动效标签：把每个字母换成 Displayable，父样式不继承须 tag 内自带

> L-SHADER-B 蒸馏（2026-10-10 批）。上游 **SoDaRa/Kinetic-Text-Tags**（© 2020 SoDaRa，代码 MIT；**内含非 MIT 字体，见下**）。方法吸纳、实现自写、留出处。

## 适用场景
想让对白里的某些字**跳动/淡入/抖动/旋转/换字**（`{bt}..{/bt}` 之类），逐字做 ATL 级动效。基础机制"注册自定义文本标签"仓库已有深卡——见 `skills/renpy-extend/references/displayable-and-render.md` 与 `statement-extension.md`（[DOC:custom_text_tags.html]），**本卡不复述那套 `config.custom_text_tags` 注册契约，只写这类"逐字 CDD 动效标签"特有的差异与坑**。

## 做法
自写示意（不搬上游码）：一个 open/close 标签把内部文字**逐字符拆成独立 displayable**，各自 ATL：

```
"{bt}会跳的字{/bt}"      # 注册：config.custom_text_tags["bt"] = bounce_tag
                        # 自闭合：config.self_closing_custom_text_tags["para"] = paragraph_tag
```

注册口与差异（先证再写）：件用 **`config.custom_text_tags["bt"]=…`**（本机 SDK py3 / [DOC:custom_text_tags.html] 8.5.3 的 113 页命中＝✅官方）；**还用 `config.self_closing_custom_text_tags`**（py3/doc3＝✅官方，用于 `{omega}`/`{para}` 这类无闭合的标签）。派工单点名的 **`config.replaced_text_tags` 本机四通道全零（py0/rpy0/doc0，含大小写换扫描复核）⇒ ⚠️ SDK 查无此配置名（8.6.2 四通道复核仍 0/0/0/0）**，且同批阳性对照 `custom_text_tags` 4/0/5/9、`self_closing_custom_text_tags` 4/0/4/8 证明通道灵敏；不得当官方 API 写（已上报 ledger 订正）。

**动效标签区别于普通自定义标签的关键（这才是增量）**：
- 标签回调把每个字符包成一个 `renpy.Displayable` 子类（`BounceText/FadeInText/ScareText/ChaosText/RotateText/SwapText/MoveText`），内部再 `renpy.text.text.Text(单字)` 作 child ⇒ 文本**不再是"文本"而是"一串图形"**。
- 因为父 `Text` 不把这些 child 当文本元素 ⇒ **样式不自动继承**：`{b}{i}{font}{color}{size}` 等必须在标签回调里用件自带的 `DispTextStyle` **重新拼回单字串**再喂给 child（README 明写"You will have to define any style information within the text tag itself"）。

## 出处
上游 MIT 件 `kinetic_text_tags.rpy`（`DispTextStyle`、`class *Text(renpy.Displayable)`、`config.custom_text_tags[...]` 与 `self_closing_custom_text_tags[...]` 注册，逐字符 `Text(char)` 包壳）；README 四条 Base Limitations（样式不继承 / textbutton 不刷新 / history 屏不套标签 / Text 类偏重）。[WEB:https://github.com/SoDaRa/Kinetic-Text-Tags] 官方注册契约与既有深卡见上，不复述。

**素材层另裁**：仓库 `game/` 塞了演示字体——`font_licenses/LICENSE.txt` 是 **Apache-2.0**（Roboto Slab），其余 `OFL*.txt`＝**SIL OFL 1.1**（Grenze/Pacifico/Syne/Turret），另有 `FOT-PopJoyStd-B.otf`＝Paper Mario 同人字体（条款另判）。⇒ **代码 MIT ≠ 字体 MIT**：字体各有独立许可，商用/内嵌前须逐字体裁，别把代码条款套到字体上。

## 验证状态
⚠️ **未实机跑**：调用面/逐字 CDD/样式不继承/注册口/字体多许可 ＝ ✅ 一手读上游源码、README、font_licenses。`custom_text_tags`/`self_closing_custom_text_tags` 官方存在＝✅ SDK 实证；`replaced_text_tags`＝⚠️ 查无（8.6.2 四通道仍 0/0/0/0）、不作官方结论。帧价＝❓。

## 反例
- 以为 `{b}{bt}粗且跳{/bt}` 里 `{bt}` 段会自动粗体 → **不会**，样式不进 child；须件内 DispTextStyle 显式带（或直接写 `{bt}{b}…`)。
- 把动效标签挂到 **textbutton** 上 → 悬停/选中态不刷新（父不认 child）；README 建议改用 **imagebutton**。
- 期待 history 屏也带动效 → history 默认滤掉自定义标签；须把标签名追加进 `gui.history_allow_tags`。
- 一大段话全 `{bt}` 逐字包 → 每字一个 `Text` displayable，README 自承"Text class 偏臃肿、内存/性能有顾虑"，正对应 `techniques/perf--帧率价目表-贵的是每帧重算不是效果本身.md`"每帧重算＝贵"；长句滥用会掉帧。
- 把仓库里的字体当 MIT 一起搬进商用包 → 字体是 Apache/OFL/同人各自条款，越权。

## 升级条件
与 `skills/renpy-extend/references/displayable-and-render.md` 的 custom_text_tags 深卡交叉缝合（差异并入、契约不重复）；补"逐字 CDD vs 整段 shader 文本（`staging--波动shader…`/textshader）"选型判据；真机量出逐字数与帧率曲线后给档位。
