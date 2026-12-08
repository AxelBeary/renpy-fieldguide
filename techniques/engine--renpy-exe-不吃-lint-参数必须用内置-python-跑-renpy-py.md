# renpy.exe 不吃 lint 参数，必须用 SDK 内置 Python 跑 renpy.py

## 适用场景

在 Windows 上对任意 Ren'Py 工程执行官方 `lint`（或 `compile` / `translate` / `dialogue` / `test` 等命令行子命令），且需要**捕获输出**做判断时。

不适用于：直接用启动器图形界面点 "Check Project (Lint)"——那条路走的是启动器内部调用，不涉及本条。

## 做法

**错误做法**（会静默失败）：

```powershell
<RenPySDK>\renpy.exe <工程目录> lint
```

**正确做法**：

```powershell
& "<RenPySDK>\lib\py3-windows-x86_64\python.exe" "<RenPySDK>\renpy.py" <工程目录> lint
```

要作 CI 门禁就加官方参数：

```powershell
& "<SDK>\lib\py3-windows-x86_64\python.exe" "<SDK>\renpy.py" <工程目录> lint --error-code
```

内置解释器路径按平台不同：`lib\py3-windows-x86_64\python.exe` / `lib\py3-linux-x86_64\python3` / `lib\py3-mac-x86_64\python3`。写脚本时逐个候选试，别硬编码一个。

发行包（不是 SDK）同理：发布版打包后的 exe 不接受 lint 参数，必须用发行包内置解释器以 `python.exe <游戏名>.py <base> lint` 的形式执行。

本仓已把这套封装成 `scripts\lint-lab.ps1`，直接用即可。

## 出处

- ✅ 本项目 2026-09-09 沙盒实测：`<仓库根>\sandbox\renpy-lab`
  - `renpy.exe <proj> lint` → **退出码 3，stdout 捕获到 0 行**，且**在工程下创建了 `game\saves\persistent`**（证明它其实是把游戏启动了，根本没在 lint）
  - `python.exe renpy.py <proj> lint` → 退出码 0，14 行真实报告，首行 `Ren'Py 8.5.3.26051504 lint report, generated at: ...`
- 既有踩坑记录（记忆）：「Ren'Py 发布包执行官方 lint 的正确命令形式」——发布版 exe 不接受 lint 参数，必须用内置 Python 解释器
- `[DOC:cli.html]`：官方命令行接口以 `renpy.py <base> <command>` 形式描述，`lint --error-code` 明文 "useful for CI systems to detect when lint fails"

## 机制叙述修正（2026-10-02 本机复测）

标题那句「不吃 lint 参数」是**当时那次观测的结论，机制上并不准确**，本轮隔离变量复测后修正如下
（操作口径不变：**要判读输出就用内置解释器**）：

| 调用形态 | `renpy.exe <工程> lint` | 内置解释器 `python.exe renpy.py <工程> lint` |
|---|---|---|
| `2>&1 \| Out-String`（管道） | **拿到 804 B 真报告**（本会话实测） | 804 B ✓ |
| `1> 文件`（PowerShell 自带文件重定向） | **0 字节，且 `$LASTEXITCODE` 取不到** | 804 B ✓ |
| `Start-Process -RedirectStandardOutput` | 804 B ✓、rc=0 | — |
| 顶层 shell 直接 `&` 调用（宿主沙箱内） | 「程序拒绝访问」，压根没起进程 | 可跑 |

⇒ 结论改为三条：**① `renpy.exe` 确实接受 `lint` 子命令并会真跑**（同一条命令在两种捕获形态下分别
拿到 0 与 804 字节，可见"没在 lint"的说法不成立）；**② 它的 stdout 捕获与调用形态相关**，
最常见的脚本写法 `1> 文件` 恰好是拿不到的那一种 ⇒ 拿它的零输出去判"lint 通过"＝静默假绿放行，
这才是本卡真正要防的事故；**③ 因此自动化/闸门一律走内置解释器**，它的三种形态都稳。
另：`[DOC:cli.html]` 官方示例本身写的 Windows 形态就是 `.\lib\py3-windows-x86_64\python.exe renpy.py <basedir> lint`
——官方文档给的入口就是内置解释器，与本卡口径一致。

## 验证状态

✅ 一手实测。Ren'Py SDK 8.5.3.26051504，Windows，2026-09-09。

根因判定：`renpy.exe` 是 **GUI 子系统**可执行文件，其 stdout 不挂到父进程控制台，所以管道捕获不到；同时它对无法识别的调用方式的兜底行为是**启动游戏**而非报错。⚠️ "GUI 子系统"这一根因是推断（未用 `dumpbin /headers` 核实 PE subsystem 字段），但"捕获不到输出且会启动游戏"这两个现象是实测的。

## 反例

- **不要**因为 `renpy.exe` 返回了非零退出码就以为"lint 报错了"。实测那次退出码 3 配合零输出，真实情况是游戏被启动了，lint 一行都没跑
- **不要**看到零输出就写"lint 通过"。空输出 ≠ 通过，见姊妹卡 `engine--lint-跑前必须清缓存且空输出不等于通过.md`
- **macOS / Linux 上本条不适用**：那些平台的 `renpy.sh` 是 shell 脚本，stdout 正常挂载。本条是 Windows 专属
- **不要用 `python.exe` 去跑 `renpy.exe`**（把它当参数传）——`renpy.exe` 不是脚本

## 升级条件

已与 `engine--lint-跑前必须清缓存且空输出不等于通过.md` 共同构成"正确执行官方 lint"的完整流程（选对入口 + 清缓存 + 防空绿灯 + CI 退出码）。

**若再攒到 `compile` / `translate` / `dialogue` / `test` 各子命令的实测细节与坑，应合并成 `renpy-cli` 技能**，或并入 `renpy-deep-scan` 的引擎知识库——按 CONVENTIONS 第一节「空壳判据」，单纯的命令清单不值得建技能，必须带上坑与判断。
