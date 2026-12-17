# CLI 工具链与诊断旗标

触发条件：要在 CI 里跑诊断、自建子命令、组合 lint/test 旗标、用全局 flag 排查。
适用范围：Ren'Py 8.x CLI（`<RenPySDK>\renpy.exe <工程> <子命令> [旗标]`）。
失效条件：CLI 接口变动（历史上 8.x 稳定） ｜ 复核到期：SDK 版本绑定。

---

## 一、`register_command` 自建子命令

```python
# 在 .rpy 的 python early 块或 .py 中
renpy.arguments.register_command("mycheck", my_check_function, uses_display=False)
```

- `name`: 子命令名 → 调用时 `renpy <工程> mycheck`
- `function`: 接收参数列表的 callable
- `uses_display=False`: 无头运行（适合 CI），True 需窗口环境

`[SDK:renpy/arguments.py:281]`、`[DOC:cli.html]` ✅一手

把散落的 Python 体检脚本变成 `renpy <我的子命令>`，CI 里一条命令跑完。

---

## 二、官方 CLI 子命令全集（24 个）

全 SDK 扫 `register_command("` 实测得 24 个唯一名。`[SDK:renpy/arguments.py]`、`[DOC:cli.html]` ✅一手

### 核心五（arguments.py:329-333）
| 命令 | 作用 |
|---|---|
| `run` | 运行游戏（uses_display=True） |
| `lint` | 静态分析 |
| `compile` | 预编译 .rpy → .rpyc |
| `rmpersistent` | 删 persistent 文件 |
| `quit` | 退出 launcher |

### 引擎侧
| 命令 | 作用 | 备注 |
|---|---|---|
| `director` | Interactive Director | 可视化录制演出 |
| `gui_images` | 从 gui.rpy 重生成图片 | |
| `update` | 自更新 | 配合 updater.html |
| `test` | 跑测试套件 | uses_display=True |
| `dialogue` | 导出对白表 | |
| `extract_strings` | 导出字符串到 JSON | |
| `translate` | 生成/更新 tl | |
| `merge_strings` | JSON 写回 | |
| `add_from` | 加 from 子句（存档兼容） | |

### Launcher 侧
| 命令 | 作用 |
|---|---|
| `generate_gui` | GUI 工厂生成 |
| `android_build` | Android 打包 |
| `distribute` | 发布打包 |
| `update_old_game` | 旧版存档兼容 |
| `ios_create` / `ios_populate` | iOS 工程 |
| `set_projects_directory` / `get_projects_directory` / `set_project` | 项目管理 |
| `web_build` | Web 导出（--launch 自带本地 server） |

---

## 三、全局诊断旗标

`[SDK:renpy/arguments.py:104-182,217-231]`、`[DOC:cli.html]`、`[DOC:developer_tools.html]` ✅一手

| 旗标 | 作用 | 典型场景 |
|---|---|---|
| `--savedir <path>` | 指定存档目录 | CI 隔离/多版本并跑 |
| `--trace 1` | 按调用 trace | 定位哪个函数没进 |
| `--trace 2` | 按行 trace | 逐行追踪执行路径（"到底哪句没跑到"比断点省事） |
| `--compile` | 启动时预编译 | 检查编译兼容性 |
| `--compile-python` | 编译 Python 模块 | |
| `--keep-orphan-rpyc` | 保留孤立 .rpyc | 存档兼容调试 |
| `--errors-in-editor` | 报错时打开编辑器 | 开发期快速定位 |
| `--safe-mode` | 安全模式启动（关 GL） | 驱动不兼容排查 |
| `--warp <file:line>` | 秒进到某行 | 长镜头调试（配 `label after_warp` 补装变量） |
| `--json-dump` | 输出 JSON 诊断 | |
| `--json-dump-memory` | JSON 内存 | |
| `--json-dump-time` | JSON 时间 | |
| `--profile-display` | ⇒ `config.profile=True` | ⚠️ 诊断后必须关 |
| `--debug-image-cache` | 生成 image_cache.txt | 图像加载卡顿定位 |

---

## 四、lint 旗标

`[DOC:cli.html]` ✅一手

| 旗标 | 作用 |
|---|---|
| `--error-code` | lint 报错时返回非零退出码（CI 门禁） |
| `--all-problems` | 输出所有级别问题（默认只报重要） |
| `--by-character` | 逐角色 block/word/char 统计（台词量配平） |
| `--check-unclosed-tags` | 检查未闭合文本标签（lint 空输出的补刀） |

⚠️ lint 跑前必须清缓存（见 SKILL.md 禁令 3）。

---

## 五、test 旗标

`[DOC:cli.html]`、`[SDK:renpy/test/testsettings.py:28]` ✅一手

| 旗标 | 作用 |
|---|---|
| `--enable-all` | 启用全部测试用例（8.6.2 用连字符） |
| `--overwrite-screenshots` | 生成/覆盖截图基线（8.6.2 用连字符） |
| `--list` | 只列出匹配的用例/套件，不跑 |
| `--persist` / `--nopersist` | 测完保持运行 / 退出（默认退出） |
| `--hide-header` | 隐藏报告头部 |
| `--hide-execution` | 取值 no/hooks/testcases/all |
| `--hide-summary` | 隐藏摘要 |
| `--report-detailed` | 详细报告 |
| `--report-skipped` | 包含跳过的用例 |

CI 用法：首次 `--overwrite-screenshots` 生成基线，后续不带此旗标跑回归；8.6.2 起 `test` 测完默认自动退出、失败退出码 1（`--persist` 可留）。

---

## 六、`--warp` 详细用法

```bash
<RenPySDK>\renpy.exe <工程> --warp script.rpy:42
```

效果：引擎跳过启动直接到 `script.rpy` 第 42 行。

⚠️ 此时游戏状态未初始化，需配合：
```renpy
label after_warp:
    # 手动补装必要变量
    $ player_name = "Tester"
    show screen debug_hud
    ...
```

用途：长镜头调试（反复看同一段演出不用从头跑）。

---

## 七、`--trace` 口径

- `--trace 1`：只 trace 函数调用（进入/退出），输出较精简
- `--trace 2`：逐 Python 行 trace，输出量大但精确定位执行路径

区别与 `config.line_log`：trace 是 CLI 级一次性，line_log 是 config 持久设定。
