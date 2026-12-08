# renpy.screenshot 的相对路径落在进程工作目录，必须给绝对路径

## 适用场景

一切用 `renpy.screenshot()` 取实机画面的场合：多语言视觉巡检批量截图、演出验收、UI 溢出取证、自动化测试留证。尤其在**隔离副本 + 多进程并行**的工作流下必踩——每个进程的 CWD 可能不同，图会散落到互不相干的地方。

不适用于：testcase 块内的**内置** `screenshot` 语句（那条走另一套落盘语义，见姊妹卡 `qa--8.5内置screenshot测试语句自带基线回归但参考图缺失即静默通过.md`）；也不适用于离线取帧（见 `tooling--离线取帧法render_to_file做演出验收.md`）。

## 做法

用 `renpy.config.gamedir` 拼绝对路径，**不要**传裸文件名或相对路径：

```renpy
init python:
    import os
    _SHOT_DIR = os.path.join(renpy.config.gamedir, "saves")

label _snap:
    $ os.makedirs(_SHOT_DIR, exist_ok=True)
    $ renpy.screenshot(os.path.join(_SHOT_DIR, "shot_A01.png"))
```

配套两条纪律：

1. **返回值不可当成功判据**。`True` 只表示 pygame 存盘没抛异常，不表示当时屏上是你要的那一页。必须回读图像内容验收。
2. **每张图落盘后自证**：`Test-Path` 加 `(Get-Item).Length > 0`，张数还要与 manifest 声明的帧数对齐。

想改落盘点时**禁止**在 init 里赋值 `config.savedir`（会导致启动后一秒内退出且无 traceback），改用 `--savedir` CLI 参数：`[SDK:renpy/main.py:432]` 证实它是官方覆盖通路。

## 出处

调用链三层源码亲读（8.5.3.26051504 / 2026-09-22）：

- `[SDK:renpy/exports/displayexports.py:620]` `def screenshot(filename)` → 直接转调 `renpy.game.interface.save_screenshot(filename)`
- `[SDK:renpy/display/core.py:1392]` `save_screenshot` → `image_save_unscaled(window, filename)`（1404 行），外面套 `try / except Exception: return False`
- `[SDK:renpy/display/scale.py:76]` `image_save_unscaled` → `pygame.image.save(surf, filename)`

**全链没有任何一处把 filename 与 basedir / gamedir / savedir 拼接** ⇒ 相对路径由 pygame 按进程 CWD 解析。

## 验证状态

✅ 一手（源码级，8.5.3.26051504 / Windows / 2026-09-22）：三层调用链逐行亲读，确认无路径拼接、确认异常被吞只返回 False。

🔁 双实证（现象级）：两个互不相干的项目各自撞到「截图不在 saves/ 也不在 AppData、找不到」，都靠改绝对路径解决。

⚠️ `pygame.image.save` 对相对路径的具体解析基准（严格 CWD 还是另有平台差异）未单独探针，属源码推理 + 双项目现象印证。

## 反例

- **返回 True 就宣布拍到目标页** → 实测出现过日志全 True、但某帧实际拍的是设置页或标题历史页。原因是截图动作与导航动作之间没有内容校验，页面已经飘走了。
- **靠 `config.savedir` 改落点** → 游戏秒退且无 traceback（该 config 被引擎内部流程多次引用/覆盖）。
- **`config.screenshot_crop` 非空时会先缩放再裁剪**（`[SDK:renpy/display/core.py:1399]`）：拿到的不是原始窗口像素。做像素级基线比对前必须确认它是空的，否则尺寸与内容都会与预期不符。
- **`config.debug` 为真时异常不再被吞而会直接 raise**：本地开发看着「截图失败会报错」，发布态却静默返回 False。两态行为不一致，不要把开发态的报错习惯当成保障。
- 传绝对路径给 testcase 内置 `screenshot` 语句**无效**：它先 `lstrip("/")` 再拼 basedir，绝对路径会被削成相对。

## 升级条件

已升级进 `skills/renpy-visual-scan/references/harness-template.md` 第三节与 `references/deploy-parallel.md` 第五节，并登记进本仓 `AGENTS.md`「已知的引擎坑」。单卡继续保留：`renpy-perf` 的视觉回归截图基线与 `tooling` 的演出验收都会用到同一条落盘语义，并进单个技能会让另一侧失去检索入口。
