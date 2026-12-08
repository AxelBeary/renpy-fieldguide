# 8.5 内置 screenshot 测试语句自带基线回归，但参考图缺失即静默通过

## 适用场景

Ren'Py **8.5 及以后**、在 `testcase` 块里做画面防回归：UI 改版后想自动发现"哪儿悄悄变了"、多语言布局想钉住基线、CI 里要一道视觉闸门。

**不适用**：8.4 及更早版本（没有内置 `screenshot` 测试语句，只能 `renpy.screenshot()` 加人工判读）；也不适用于普通 label 脚本——它是**测试语句**，只在 testcase 块内有效。要自定义绝对落盘路径时同样不适用（它不吃绝对路径）。

## 做法

在 testcase 里直接写：

```
screenshot "主菜单"
```

引擎会自动完成整套基线机制：

- 落盘到 `<工程basedir>/tests/screenshots/主菜单.png`（目录默认值见 `[SDK:renpy/test/testsettings.py:68]`）
- 找参考图：先找同名，再 glob `主菜单@*.png`（版本修订号变体）
- 比对：尺寸不符 → 报错；位深不符 → 报错；像素差超阈值 → 存 `.new.png` 与 `.diff.png` 并**让测试失败**
- 阈值 `max_pixel_difference` **默认 0**，即任何像素差异都算失败；传 0–1 之间的小数会被换算成"占总像素的比例"
- 阈值内通过时，会**顺手删掉**遗留的 `.new.png` / `.diff.png`
- `--overwrite-screenshots` = 重建基线模式

**用它必须做的一件事**：把基线图存在**副本外的稳定目录**，每轮部署时复制进副本。否则基线随一次性副本一起销毁，见下方反例第一条。

## 出处

`[SDK:renpy/test/testparser.py:544]`（`@test_statement("screenshot")`）、`[SDK:renpy/test/testast.py:1471]`（`class Screenshot`）、同文件 1491–1494（路径强制拼接）、1518–1534（参考图查找与缺失分支）、1546–1570（像素差比对与阈值换算）、1584–1595（`get_reference_image_path`）、`[SDK:renpy/test/testsettings.py:65/68]`（`overwrite_screenshots` / `screenshot_directory`）。2026-09-22 在 8.5.3.26051504 逐行亲读。

## 验证状态

✅ 一手（源码级，8.5.3.26051504 / Windows / 2026-09-22）：路径拼接、参考图查找三分支、阈值默认值与小数换算、失败时抛 `RenpyTestScreenshotError`、通过时清理 `.new`/`.diff`，均逐行亲读坐实。

❓ 未实机跑通：本条全部结论来自源码阅读，**没有**在沙盒里真跑一次 testcase 截图与 diff。首次落地时**必须**做一次阳性自证（见反例末条），不得以源码读过当作通路已验证。

## 反例

- **参考图不存在时是静默通过，不是失败**：走 `ref_img_path is None` 分支，只存图、直接 `next_node`，测试报 PASSED。⇒ 一次性副本工作流下基线随副本销毁，每轮都变成"首次建基线"，**diff 永不触发，防回归形同不存在，而报告全是绿灯**。这是本条最贵的坑。
- **`--overwrite-screenshots` 留在 CI 里**：它先删参考图再走缺失分支，等于把所有视觉回归永久关掉，且同样全绿。
- **同名参考图有多个 `@修订号` 变体**：`get_reference_image_path` 直接 `RuntimeError: Multiple reference images found`。按版本积累基线时必须清理旧修订号。
- **传绝对路径无效**：源码先 `replace("\\","/")` 再 `lstrip("/")`，然后 join basedir ⇒ 绝对路径被削成相对，图落到 `tests/screenshots/` 下而不是你指定的地方。
- **阈值默认 0 意味着极严**：抗锯齿、字体渲染的亚像素差异、动画中间帧都会判失败。实战要么给一个小数比例阈值，要么先把动画与转场钉成瞬时完成再截。
- **它不解决"拍到的是不是目标页"**：基线比对只保证"和上次一样"，页面飘走时两次都飘到同一处照样通过。内容语义仍需按帧号与图像回读验收。

## 升级条件

已升级进 `skills/renpy-visual-scan/references/harness-template.md` 第一、二节（版本能力探针与基线陷阱）与 `references/navigation-mode.md` 第三节。若将来实测跑通并补齐阳性自证证据，应把本卡的 ❓ 升为 ✅，并把阈值取值经验（各分辨率与字体下的实测安全阈值）补进 `renpy-perf` 的视觉回归截图基线节——两个技能共用同一套基线语义，届时考虑抽成共享库房而不是各写一份。
