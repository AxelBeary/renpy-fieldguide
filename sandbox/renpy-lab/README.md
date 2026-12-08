# sandbox/renpy-lab/ — 引擎实测沙盒工程

一个**最小可跑**的 Ren'Py 工程，唯一用途是给三队做引擎行为实测。不是游戏，不发布，不追求可玩性。

## 为什么需要它

前一批的研究全程"禁跑引擎"，结果留下大量 ❓：A 路 8 项未证实、C 路 9 项未证实、"8.5.2 ATL infinite-loop 规避在 8.5.3 是否仍必要"悬留至今。

本批已解禁实测（用户 2026-09-09 拍板）。**实测只在沙盒跑，不碰任何真实项目**——用户的 `某在制项目`、`某在制项目`、`某在制项目` 一律不动。

## 当前状态：lint 已通过

```
Ren'Py 8.5.3.26051504 lint report, generated at: Wed Sep  9 13:30:02 2026
It is advised to set config.check_conflicting_properties to True.

Statistics:
The game contains 16 dialogue blocks, containing 57 words and 414 characters,
for an average of 3.6 words and 26 characters per block.
The game contains 3 menus, 5 images, and 0 screens.
```

退出码 0，判定 `pass`。（lint 那条建议已采纳，`00shared.rpy` 里加了 `define config.check_conflicting_properties = True`。）

## 怎么跑

**用封装好的脚本**，别直接敲 `renpy.exe`：

```powershell
pwsh -File scripts\lint-lab.ps1                # 清缓存 + lint + 防空绿灯判定
pwsh -File scripts\lint-lab.ps1 -ErrorCode     # 加官方 CI 退出码
```

⚠️ **`renpy.exe <工程> lint` 是错的**：实测返回退出码 3、stdout 零行，而且**它其实是把游戏启动了**（会在工程下创建 `game\saves\persistent`）。正确入口是 SDK 内置 Python 跑 `renpy.py`。详见 [`../../techniques/engine--renpy-exe-不吃-lint-参数必须用内置-python-跑-renpy-py.md`](../../techniques/engine--renpy-exe-不吃-lint-参数必须用内置-python-跑-renpy-py.md)。

其他子命令同理：

```powershell
& "<RenPySDK>\lib\py3-windows-x86_64\python.exe" "<RenPySDK>\renpy.py" <本工程绝对路径> <command>
```

`<command>` 可以是 `lint` / `compile` / `translate <lang>` / `dialogue <lang> --strings` / `test <suite>`。

## 文件区间（按队划分，杜绝命名空间撞车）

| 文件 | 归属 | 内容 |
|---|---|---|
| `game/00shared.rpy` | **只有主代理能改** | `config.*`、`define` 的角色、`default` 的状态、占位 image |
| `game/01main.rpy` | 主代理 | `label start` 与三队实验的跳转枢纽 |
| `game/a*.rpy` | **A 队** | 翻译与本地化探针 |
| `game/b*.rpy` | **B 队** | 小游戏三路径、界面兼容、性能、存档兼容 |
| `game/c*.rpy` | **C 队** | 演出引擎行为实证、状态治理 |
| `game/testcases*.rpy` | **C 队** | 官方自动化测试样板 |

**`label` 与 `screen` 名必须带队前缀**（`a_` / `b_` / `c_`）。label 是全局命名空间，不加前缀必撞车。

## 三条硬纪律

1. **素材一律 `Solid()` / `Text()` 现场生成**，不引入任何外部图片、音频、字体。绕开字体授权核实，也让仓库保持纯文本
   ```renpy
   image lab_bg_dark = Solid("#101820")
   image lab_title = Text("renpy-lab", size=48, color="#e8e8e8")
   ```
2. **跑 lint 前必须清 `game/cache/` 与全部 `*.rpyc`**。`lint-lab.ps1` 自动做。空输出不等于通过
3. **多队同跑会互抢引擎缓存**得出不可信结果。各队跑前自己清缓存，并在队台账记时间点

## 已埋的靶子

`game/c_probe.rpy` 里有 `label c_deliberately_unreachable`——**故意没有任何入边**。

用途：C 队的静态调用图工具自测时，"含已知不可达 label 的工程必须报出来，否则是假绿灯"。官方 lint 不查可达性，所以 lint 不会报它，这正是需要自建工具的理由。

## 入库范围

只有 `game/*.rpy` 入库。`.gitignore` 已排除：

- `sandbox/*/renpy/`、`sandbox/*/lib/`、`sandbox/*/gui/`、`sandbox/*/*.exe`、`sandbox/*/*.py`、`sandbox/*/*.sh`（SDK 那半边，用 `<SDK>` 的即可，不复制）
- `**/game/cache/`、`**/game/saves/`、`*.rpyc`、`*.rpymc`、`log.txt`、`errors.txt`、`traceback.txt`（运行时生成物）

所以**克隆本仓库后沙盒不能直接跑**——需要用 `<SDK>` 的 SDK 指向它，或用 Ren'Py 启动器"新建工程"后把 `game/*.rpy` 覆盖进去。这是刻意的：引擎本体 340 MB 不该进仓库。
