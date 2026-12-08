# 运行时 add_layer 是重启炸弹，层增删必须 init 期

## 适用场景

需要自定义图层时（回忆层、滤镜层、字幕层插在 master 与 screens 之间等）——决定"在哪声明层"之前必读。运行期任何时候都不许增删层。

## 做法

层增删只许在 init 期，两种姿势都实测安全：

```renpy
init 999 python:
    # 姿势一：直接改 config.layers（按层序插值）
    config.layers.remove("transient")
    config.layers.insert(config.layers.index("screens"), "fx_above")
    config.layers.append("transient")
    # 姿势二：API 声明
    renpy.add_layer("fx_above", below="screens")
```

init 期声明后新层立即可用：`show note onlayer fx_above` 正常显示、新层进 menu_clear_layers 清理名单。**游戏开跑后（任何 label 内、回调内、screen 内）禁止调用 `renpy.add_layer` / 禁止改 `config.layers`。**

## 出处

- 沙盒实测 C1-f 原文如下（逐字抄自 C1 六项实证记录 `c1-verdicts-raw.md` C1-f 段 L63-L65 + L67-L68；init 声明段与运行时段之间原件另有一行指向前轮崩栈存证的叙述，未一并摘入）：

  ```text
  - init 阶段声明实测（log:187-188）：
    - `config.layers=['master', 'c_layer_above', 'transient', 'screens', 'overlay']`，c_layer_above idx=1 且在 menu_clear_layers 中
    - `show lab_note onlayer c_layer_above` 正常显示（该层 tags=['lab_note']）
    - `renpy.add_layer("c_layer_runtime", below="screens")` API 调用本身返回 True，config.layers 也含新层；
    - 但**当前 context 的 scene_lists.layers 未同步**：当次交互即触发 core.py:1682 compute_scene `root.layers[layer] = rv[layer]` KeyError（实测崩轮）；另一变体在 full_restart 后 core.py:2416 转场 KeyError。
  ```
- 机制推定：`renpy.add_layer` 只更新 `config.layers`，当前 context 的 scene_lists 不同步——两者不一致即炸

## 验证状态

✅ init 声明安全段：沙盒实测（2026-09-09，Ren'Py 8.5.3.26051504，用例 c1_layers_config PASS）。
✅ 运行时禁用段：沙盒实测两形态均炸（API 返回 True 但当次交互即 KeyError；重启后转场处再 KeyError）。
⚠️ 整条按"禁运行时动态层"纪律执行：底层同步时机（scene_lists 何时从 config.layers 重建）未逐行核实——这也是"重启也救不回"仍以 ⚠️ 姿态呈现的原因。任务书口径：本条进技能必须写明禁运行时 add_layer。已收进 renpy-script/references/staging-syntax.md §1。

## 反例

- **最大陷阱：假成功**。`renpy.add_layer()` 返回 True、`config.layers` 确实更新了——表面一切正常，炸点在之后任意一次 `compute_scene`，报错行还不指向你 add_layer 的那一行，排查极易走偏
- 别以为"重启就好"：实测 full_restart 后转场处再 KeyError——"重启炸弹"由此得名
- `show layer`（整层挂 transform）与 `add_layer`（增删层）是两回事：前者运行时随便用（见 staging-syntax §1），后者只在 init 期
- 写探针时警惕"实测即自毁"：本批探针真的调过它导致测试套件自崩，后改为落盘结论、不再实际调用——给危险 API 做探针要先想清楚崩了带崩谁

## 升级条件

源码级核实 config.layers 与 scene_lists 的同步时机（谁在何时重建 root.layers）后，"重启也救不回"可升 ✅；若后续 Ren'Py 版本修复同步问题，本卡改口为"低版本禁用"。
