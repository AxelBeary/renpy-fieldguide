---
name: renpy-perf
description: "诊断 Ren'Py 卡顿、掉帧、内存增长与 screen 性能；用于 profiling、性能调参、CLI 诊断、截图回归及工程指标出数。可实施优化，探针仅写私有副本，量化结论须实测；脚本错误与剧情矛盾走 renpy-deep-scan，界面开发走 renpy-ui。"
---

# renpy-perf — Ren'Py 性能与工程诊断

界面开发走 `renpy-ui`，剧本演出走 `renpy-script`，素材归位走 `renpy-assets`；screen 性能优化仍在本技能范围。

> 语法基于 Ren'Py 8.5.3 SDK 源码与 113 页官方文档考证。目标版本锚定 **Ren'Py 8.x**。

## 何时使用

项目卡顿、掉帧、内存膨胀、需要 profiling 定位瓶颈、screen/HUD 优化、config 调参适配低配、CLI 诊断链搭建、视觉回归截图基线、性能体检指标出数。

与 `renpy-deep-scan` 的划界：deep-scan 管"找错误与剧情矛盾"（脚本断裂/资源缺失/逻辑冲突），本技能管"找慢、找卡、量性能、给工程体检指标"（profiling/内存/帧率/优化/CLI 诊断）。

## 诊断流程（按症状路由，命中才翻库房）

| 症状/动作 | 翻哪份 |
|---|---|
| 要调性能参数、低配/Web 适配、改 config 旋钮 | [references/perf-knobs.md](references/perf-knobs.md) |
| 定位哪帧慢、哪个函数耗时、profile 出报告 | [references/profiling.md](references/profiling.md) |
| GUI/HUD 每帧在重算、screen 缓存不命中 | [references/screen-optimization.md](references/screen-optimization.md) |
| 越长越卡、存档膨胀、内存归因 | [references/memory-audit.md](references/memory-audit.md) |
| CI 诊断、自建子命令、lint/test 旗标组合、CLI 全链 | [references/cli-toolkit.md](references/cli-toolkit.md) |
| 视觉回归基线、GL 能力探测、工程 API、Director | [references/diagnostics.md](references/diagnostics.md) |
| 要工程体检指标的定义与假绿防线（对白占比、覆盖率、体积、重复、未引用） | [references/health-metrics.md](references/health-metrics.md) |

## 核心禁令

1. **量化断言无实测一律标 ❓**——不得写"改 X 可提速 Y%"作为结论，除非同条件跑过两次以上且有存证。
2. **`renpy.cache_pin()` / `cache_unpin()` 已移除勿用**——docstring 原文 "Cache pinning has been removed."，不得当现行能力推荐。
3. **lint 空输出不等于通过**——跑前必须清 `game/cache` 与全部 `*.rpyc`；首行须有 `Ren'Py <ver> lint report` 才算真报告。
4. **`--profile-display` 会设 `config.profile=True` 每帧写 FPL**——诊断后必须关，否则本身拖慢。
5. **F3/F4/F7/F8 热键仅 `config.developer` 为真时可用**——不得在正式发布配置中保留。
6. **文档锚点不带行号**；判"某名字不存在"必须四通道 + 阳性对照。
7. **项目级引擎校验（lint/translate/test）绝不进并行区**——会删全部 .rpyc 与 cache，只由主代理收口跑。
8. **探针读数只写私有副本 `saves/`**，不得写任何 tracked 文件。

## 既有工具资产（不重造，直接调用）

| 工具 | 用途 | 位置 |
|---|---|---|
| `renpy_check.py` | screen/label 边界/缩进/Py2 静态检查 | `skills/renpy-ui/scripts/` |
| `asset_audit.py` | 图片/音频资源引用对账 | `skills/renpy-script/scripts/` |
| `reachability_graph.py` | label 可达性调用图（lint 盲区补刀） | `tools/reachability/` |

本技能暂不带新自研工具；后续新增走两级火箭（inbox tmp → 主代理判定 → tools/）。

## 已知 ❓ 清单（不得当结论）

- config 旋钮对帧率的具体影响百分比：❓（帧率价目表技巧卡原文写"绝对数值不可横向引用"）
- `--debug-image-cache` 对启动时间的额外开销：❓
- `profile_screen` 报告在 Web 端可用性：❓
- mipmap 在移动端 vs 桌面的帧率差异：❓
- 各优化手段的实际加速比：❓（无同条件复测存证）
- 多渲染实例（`DynamicDisplayable`／多 `Movie`／头像独立上下文）是否需要统一帧驱动，帧率旋钮读数是否失真：❓（形态取证见 `techniques/staging--立绘多技术栈按需加载与统一帧.md`，我方侧未实测）
- 低画质档同时降滤镜分辨率与粒子密度这一策略在 Ren'Py 侧的等价手段与代价：❓（同上卡，未实测）

## 存档隔离的真实判据

- `--savedir` **不是**"传了就隔离"。桌面平台有无条件追加的**第二条写入通道**：
  保存位置管理器依次登记：①`config.savedir`（`--savedir` 覆盖的是它，[SDK:main.py:429-433]）；
  ②**`<gamedir>/saves`（桌面无条件追加，[SDK:savelocation.py:697-703]）**；③`config.extra_savedirs`。
  另外 MultiPersistent 另有落点（Windows：`~/RenPy/Persistent` 与 `%APPDATA%/RenPy/persistent`，出口只有环境变量 `RENPY_MULTIPERSISTENT`，[SDK:persistent.py:594-607]）。

⇒ 隔离验证的判据从"我传了 --savedir"改成"跑完去这几处路径都回读确认"：
  ①运行前登记本次私有副本及专属存档允许写入路径；对原项目、共享持久化目录和其他保存落点记录文件清单与内容哈希；
  ②运行后逐处回读；允许路径外有新增、修改或删除即判"未隔离"，不得写"已隔离"；本次专属存档内的正常写入不判越界；
  ✅ 本机 8.5.3 实跑坐实（2026-10-02）：`--savedir` 指到与 gamedir 完全不同的盘址跑两遍，
    `<savedir>/persistent` 与 `<gamedir>/saves/persistent` **各 1009 B 同时被写**，
    而 `~/RenPy`、`%APPDATA%/RenPy` 零命中 ⇒ 第二条写入通道成立，不是源码推论。
  ③多会话并行测试／性能取样前**必须**先跑这一条自证，否则两个会话互踩持久化数据，结论不可信。
