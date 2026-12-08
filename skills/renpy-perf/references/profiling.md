# Profiling 链——帧级打点与热键诊断

触发条件：定位"哪一帧慢、哪个函数耗时、哪张 screen 在重算"。
适用范围：Ren'Py 8.x，`config.developer=True` 开发模式。
失效条件：正式发布包须关闭 developer ｜ 复核到期：SDK 版本绑定。

---

## 一、PPP() 嵌入式打点

`PPP(event, *args)` 已被注入 Python builtins，任何 .rpy/.py 中可直接调用，无需 import。

```renpy
# 在 .rpy 的 python 块中
$ PPP("my_event_start", detail="some_info")
```

工作机制：
- `config.profile` 开启时，每次调用把事件写入 FPL（Frame Performance Log）
- FPL 结构：`(timestamp, depth, event, args)` `[SDK:renpy/performance.py:54]`
- `analyze()` 函数输出 4 层深度微秒表到 stdout + log `[SDK:renpy/performance.py:71]`
- 深度固定为 3（源码 `level = 3`，:63）`[SDK:renpy/performance.py:63]` ✅一手

触发 analyze：F8 键或代码中 `renpy.game.interface.profile_once()`。

---

## 二、F3/F4/F7/F8 四个官方热键

注册在 `00keymap.rpy` 的 `config.keymap` 中：`[SDK:renpy/common/00keymap.rpy:155-158]` ✅一手

| 键 | 事件名 | 功能 | 处理函数 |
|---|---|---|---|
| F3 | `performance` | 打开 `_performance` HUD 屏 | 直接 show screen |
| F4 | `image_load_log` | 打开图像加载日志屏 | `_image_load_log`:524 |
| F7 | `memory_profile` | 执行内存差分析 | `_memory_profile`:395 → `renpy.memory.diff_memory()`:401 |
| F8 | `profile_once` | 执行单帧剖析 | `_profile_once`:387 → `interface.profile_once` |

前置：`config.developer` 为 True，否则键位不注册。

---

## 三、`_performance` 实时 HUD

`[SDK:renpy/common/00performance.rpy]` ✅一手

- 经 `config.per_frame_screens.append("_performance")`:91 常驻（但实际 show 需按 F3）
- 可拖动窗口显示：FPS / 当前帧 ms / 最大 ms / 当前 render 名
- 含 `powersave` / `performance` 切换按钮（控制帧率上限）
- 另有 `renpy.get_renderer_info()`:1041 获取渲染器名称等信息 `[SDK:renpy/exports/displayexports.py:1041]`

用途：演出压测时不用自己写 screen，直接 F3 开官方 HUD。

---

## 四、`renpy.profile_screen()` — 逐 screen 剖析

```python
renpy.profile_screen(name, predict, show, update, request, time, debug, const)
```

输出 `profile_screen.txt`。`[DOC:screen_optimization.html]`、`[SDK:renpy/display/screen.py:41,145,672]` ✅一手

引擎侧类：
- `ScreenProfile(renpy.object.Object)`:41 — 记录单 screen 的时间数据
- `ScreenCache`:145 — 与 profile 联动的缓存统计
- `interface.profile_once` 联动:672 — F8 触发全量 profile

用法：把要诊断的 screen 名加入 `config.profile_screens`，引擎自动收集并写文件。

定位问题："哪张界面每帧在重算"——官方给文件级报告，不是猜。

---

## 五、`config.profile` 开关与 FPL 生命周期

```renpy
define config.profile = True  # 或用 --profile-display CLI 旗标
```

⚠️ 开启后每帧写 FPL 有磁盘 I/O 开销。诊断完必须设回 False。

`[SDK:renpy/config.py:90]` ✅一手
