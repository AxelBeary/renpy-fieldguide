# harness 模板与版本能力探针（构造态）

触发条件：要写/改巡检探针（harness）、要决定走构造态还是导航态、截图不落盘或落错位置、游戏秒退无 traceback、语言没切过去
适用范围：Ren'Py 7.x–8.5.x｜Windows-only（并行发射与存档隔离部分）｜构造态模式；导航态另见 `navigation-mode.md`
失效条件：引擎把 `renpy.screenshot` 改为走 savedir、或 `RENPY_LANGUAGE` 通路被移除、或 testcase 框架开放给普通脚本 ｜ 复核到期：SDK 版本绑定（本份锚 8.6.2）

---

## 一、开工第一件事：版本能力探针

不要凭记忆决定用哪条截图通路。先在**目标项目配套的那一版引擎**上确认三件事：

| 要确认的 | 怎么确认 | 决定什么 |
|---|---|---|
| 引擎版本 | 跑一次 `<引擎> <工程> --version`，或读工程内 `renpy/__init__.py` 的 version 元组 | 8.5+ 才有内置基线回归 |
| testcase DSL 支持面 | 读该引擎的 `renpy/test/testparser.py`，看有哪些 `@test_statement(...)` | 导航态能写什么语句 |
| 是否有内置 screenshot 语句 | 同上，搜 `@test_statement("screenshot")` | 有 → 导航态可白送基线 diff |

**8.6.2 源码复核（实测记录 8.5.3）**（一手，`[SDK:renpy/test/testparser.py:585]`、`[SDK:renpy/test/testast.py:1754]`、`[SDK:renpy/test/testsettings.py:74]`）：

- 内置 `screenshot` 是**测试语句**，只能在 `testcase` 块里用，**不能**在普通 label 里用 ⇒ 想要基线回归就必须走导航态
- 它自带完整基线机制：参考图比对、自动产出 `.new.png` 与 `.diff.png`、可设像素差异阈值、可 crop 局部、支持按版本修订号命名基线（`名字@修订号.png`）
- `--overwrite-screenshots` = 重建基线模式，**开了就不做比对**
- 落盘路径被强制拼成 `<工程basedir>/tests/screenshots/<名字>.png`，**不吃绝对路径**（源码里先 `lstrip("/")` 再 join basedir）
- 参考图不存在时**只存图、不比对**、直接通过 ⇒ 见下方「基线陷阱」

## 二、基线陷阱（本份最重要的一条）

一次性副本工作流与基线回归天然冲突：

- 基线图的查找路径在**副本的工程目录内**（`tests/screenshots/`）
- 副本用完即删 ⇒ 基线跟着一起没了 ⇒ 每轮都是"首次建基线"，`ref_img_path is None` 直接存图通过，**diff 永不触发，防回归形同不存在**

正确做法：基线图存**副本外的稳定目录**（项目内一个受版本控制的 `tests/screenshots/`，或项目外的基线库），每轮部署时**复制进副本**再跑。收工时把新基线**回读出来**与旧基线比对，确认变更是有意的才更新。

**不得**把基线图当"跑一次就自动生效"——必须自证 diff 真的会触发：故意改一处 UI 再跑一轮，看到 `.diff.png` 产出才算基线通路活着（防假绿灯，与"零命中前先 selftest"同理）。

## 三、构造态 harness 骨架

三个部件，缺一不可：

### 1) 文件名必须排在项目脚本之后

引擎按路径字母序处理文件，重复 label 是**最后定义者赢**。harness 要覆盖项目的 `label start`，文件名必须排在项目所有脚本之后 ⇒ 用 `zzz_` 前缀（`z` > `s`，压过 `scripts/`）。

同时需要打开重复 label 许可，否则引擎直接报重复定义：

```renpy
init python:
    config.allow_duplicate_labels = True
```

⚠️ 覆盖 `label start` 前**必须**先读原 start，把它设置的、后续代码依赖的变量补上。实证翻车：原 start 用 `renpy.input()` 给 `name` 赋值，角色定义是 `Character("[name]")`，跳过那步就 `NameError: name 'name' is not defined`。

### 2) 语言注入走引擎原生通路

**必须**用环境变量 `RENPY_LANGUAGE`，不要自己写配置文件再调 `renpy.change_language()`。

一手依据 `[SDK:renpy/common/00start.rpy:88]`：

```python
language = os.environ.get("RENPY_LANGUAGE") or config.language or _preferences.language
renpy.change_language(language, force=True)
```

- 优先级：环境变量 **>** `config.language` **>** 游戏内语言偏好，且是 `force=True` 强制切换
- 定义在 `init -1600 python`，**调用点在 `label _start` 进主菜单前**（另在 load / after_warp / replay 后各调一次，`[SDK:renpy/common/00start.rpy:123/157/189/221]`）
- 因为用的是 `change_language`，`translate python:` 里的字体覆写会一并生效 ⇒ 不需要点任何翻译后的按钮

⚠️ 生效时机是"进主菜单前"而非 init 期。**后果**：init 期读语言来决定字体/配置的分支不会自动跟着环境变量走，那类覆写**必须**写在 `translate <lang> python:` 块里才可靠。

兜底：确实需要"同一份副本连跑多语"（省磁盘）时，才退回文件配置 + `renpy.change_language()`；常态一语一副本就用环境变量。

### 3) 截图必须给绝对路径

`renpy.screenshot(相对路径)` 落在**进程工作目录**，不是 savedir、不是 gamedir。两个项目独立实测撞同一个坑。

```renpy
init python:
    import os
    _SHOT_DIR = os.path.join(renpy.config.gamedir, "saves")

label _vsnap:
    $ os.makedirs(_SHOT_DIR, exist_ok=True)
    $ renpy.screenshot(os.path.join(_SHOT_DIR, "scan_" + _LANG + "_A01_main_menu.png"))
```

**禁止**动 `config.savedir` 来改落盘点：在 init 里赋值会导致游戏启动后一秒内退出、无 traceback（`config.savedir` 被引擎内部流程多次引用/覆盖）。存档隔离**必须**用 `--savedir` CLI 参数，一手依据 `[SDK:renpy/main.py:431]`：`if renpy.game.args.savedir: renpy.config.savedir = args.savedir`。

### 4) 收尾：先写哨兵，再强制退出

```renpy
    $ _write_manifest()      # 语言、总帧数、时间戳、逐帧文件名与实际字节数
    $ import sys; sys.exit(0)
```

- `sys.exit(0)` 是**必须**的：开发者模式下退出会弹确认框，不强制退就挂在那儿
- 哨兵/manifest **必须**在退出前写完，且内容含**逐帧实际字节数**——编排方靠它判完成，不能靠进程退出

### 5) 采集有效性断言（编排侧每轮必做）

同一滚动序列的相邻帧（如长屏页面拉到的 V1/V2）**必须比对**：先比字节数（初筛），相等再核整帧 sha256（决定判据）——sha256 相同才判 `滚动未生效`、该帧采集无效；字节数同而 sha256 不同视为有效新帧：重采通过后才能进判读，重复帧不得当独立证据送母语子代理（实证事故 2026-09-21：15 张里相邻帧 02=03、06=07 逐像素相同，7 张没拍到目标，整套多语言截图作废重拍；而截图返回值四连 True——True 只代表存盘成功，不代表滚动真的动了）。

- 滚动手段**优先显式视口 API**（直接设 viewport 的 xalign/yalign 或等效偏移），拖拽定位不可靠（见 `navigation-mode.md` 第二节「四大固有税」第 4) 条）；用了 drag 也必须配本断言兜底
- manifest 的逐帧字节数就是本断言的数据来源——第 4) 节与本节缺一不可
- 断言触发的重采属**同一步采集内的微重试**（只重截图，不含判读与修复），每个滚动序列连续微重试**至多 2 次**，仍相同即登记「滚动采集失败」缺口；它不消耗收口复拍的整轮额度（见 SKILL.md 收敛护栏），微重试后仍要修画面的才进复拍轮，不另开重拍循环

## 四、构造态固有税（诚实登记，不硬刚）

| 限制 | 现象 | 处置 |
|---|---|---|
| `modal True` 屏幕 | show 之后脚本卡死，点按钮无反应（动作被 modal 截获） | **禁止**在自动化里 show；改用非 modal 的仿制 frame 截图，或登记为采集缺口 |
| screen 参数类型 | 内置 choice 屏要对象属性（`i.caption`）不是字典（`i["caption"]`），喂 dict 报 `AttributeError: 'RevertableDict' object has no attribute 'caption'` | 读该 screen 源码确认签名，用 `types.SimpleNamespace` 造对象 |
| 覆盖 screen 的副作用 | 覆盖的 `main_menu` 里带 `timer ... action Start()`，游戏内被 show_screen 重触发 → `JumpOutException` | timer 与键绑定**必须**加上下文条件保护（如 `if main_menu:`） |
| 不存在的 config 变量 | 写 `config.main_menu_screen` 之类凭记忆瞎编的名字 → `Exception: ... is not a known configuration variable` | 改配置前**必须** grep SDK 源码确认变量存在 |
| 构造态 ≠ 真实流程 | 有些缺陷只有真跳转/真存档才现形 | 交给导航态补，或登记为缺口 |

## 五、老引擎（8.4 及更早）注意

- **没有**内置 `screenshot` 测试语句 ⇒ 没有基线回归，只能用 `renpy.screenshot(绝对路径)` + 人工/子代理判读
- init python 里写**该版本不存在的 config 项会当场炸掉整个探针文件**（实证：8.4.1 无 `config.pause_on_unfocus`）。且部分副本可能因缓存侥幸未炸 ⇒ 症状诡异地不一致，极易误判成"某语言特有问题"
- 两代 testcase DSL 语法不同，详见 `navigation-mode.md`
