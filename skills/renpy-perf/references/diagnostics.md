# 视觉回归、GL 探测、工程 API 与 Director

触发条件：要做截图回归基线、排查"某些机器进安全模式"、用工程 API 建诊断工具、用 Director 录制演出。
适用范围：Ren'Py 8.x（8.5.3 源码锚定）。
失效条件：testcase 框架或 GL 探测逻辑大改时 ｜ 复核到期：SDK 版本绑定。

---

## 一、Testcase 视觉回归

`[DOC:testcases.html]`、`[SDK:renpy/test/testast.py]` ✅一手

### 截图基线

```renpy
# testcases.rpy
testcase "visual_regression":
    run Jump("ch1_start")
    advance
    screenshot  # 与 game/screenshot/ 下的基线比对
```

- `--overwrite_screenshots`：首次生成基线（覆盖旧图）
- 后续不带此旗标跑 → 截图不一致即 FAIL
- AST 节点 `Screenshot`:1471

### AST 动作节点全集

| 节点 | 行号 | 作用 |
|---|---|---|
| `Screenshot` | :1471 | 截图比对 |
| `Scroll` | :861 | 模拟滚动 |
| `Drag` | :886 | 模拟拖拽 |
| `Type` | :933 | 模拟键入文本 |
| `Keysym` | :958 | 模拟按键 |
| `Eval` | :1045 | 断言 Python 表达式 |
| `RepeatCounter` | :1056 | 重复计数 |
| `Assert` | :1413 | 条件断言 |

`[SDK:renpy/test/testast.py]` ✅一手

覆盖小游戏交互测试：`type`/`scroll`/`drag` 节点模拟玩家操作。

### CI 推荐串联

```
1. 清缓存 (game/cache + *.rpyc)
2. renpy <工程> lint --error-code
3. renpy <工程> test all --report-detailed
4. python renpy_check.py game/
5. python asset_audit.py game/
```

---

## 二、启动期 GL 能力/性能探测

`[SDK:renpy/common/00gltest.rpy:263,284]`、`[DOC:config.html]`、`[DOC:display_problems.html]` ✅一手

- `__gl_test()`:263 — 检测 GL 驱动兼容性（黑名单机制）
- `_gl_performance_test()`:284 — 跑 benchmark 决定是否进安全模式

作用：解释"为什么某些机器进安全模式/某些特效被禁用"。`config.gl_test*` 家族变量可定制。

排查路径：
1. 启动日志里看 `ATTEMPTING GL_2_0` 或 `GL 2.0 NOT AVAILABLE`
2. 查 `config.gl_test_image` 指向的测试图是否存在
3. 用户 `--safe-mode` 强制跳过 GL 测试验证

---

## 三、`renpy.cache_pin()` / `cache_unpin()` — 已移除勿用

`[SDK:renpy/exports/predictexports.py:30,36]` ✅一手

函数名**仍在源码中**，但 docstring 原文：
> "Cache pinning has been removed."

- `cache_pin(*args)`:30 — 空函数体
- `cache_unpin(*args)`:36 — 空函数体

**禁止**在任何报告中将其当"图像缓存钉住"的现行可用能力推荐。调研报曾误列此条。

同文件 `expand_predict()`:42 与 `start_predict_screen()`:120 本身**仍可用**。

---

## 四、工程/元编程 API 组

`[SDK:renpy/exports/]` 各文件、`[DOC:label.html]` ✅一手

| API | 位置 | 作用 |
|---|---|---|
| `renpy.load_string(s, filename="<string>")` | `scriptexports.py:117` | 运行时编译一段 rpy 字符串（热补丁/DLC 注入） |
| `renpy.get_all_labels()` | `scriptexports.py:46` | 官方 label 清单（自建调用图顶点源） |
| `renpy.scry()` | `contextexports.py:132` | 读某语句会引用哪些变量 |
| `renpy.get_line_log()` | `contextexports.py:316` | 获取执行行日志 |
| `renpy.is_in_test()` | `contextexports.py:432` | 判断当前是否在 test 模式 |
| `renpy.notl_file()` | `loaderexports.py:123` | 豁免文件不翻译 |
| `renpy.list_files()` | `loaderexports.py:133` | 列游戏目录文件 |
| `renpy.checkpoint()` | `rollbackexports.py:103` | 手动设回滚检查点 |
| `renpy.count_newly_seen_dialogue_blocks()` | `sayexports.py:251` | 新对话块计数 |

⚠️ `load_string` **无 `name`/`priority` 参数**（8.5.3 签名核实）。

---

## 五、`renpy director`（Interactive Director）

`[SDK:renpy/common/00director.rpy:340]`、`[DOC:director.html]`、`[DOC:cli.html]` ✅一手

运行期点界面件 → 自动把对应 `show`/`screen` 语句写回脚本。

启动：`<RenPySDK>\renpy.exe <工程> director`，或游戏内按 D 键。

用途：演出迭代的"可视化录制器"，把 ATL/screen 手工试出来的结果直接落成代码。

---

## 六、`renpy.filename_line_override`

`[DOC:developer_tools.html]`、`[DOC:genindex.html]` ⚠️存疑

Context manager：临时改报错定位（让报错指向源模板文件而非生成文件）。

适用场景：大量生成 rpy 的工作流中，报错默认指向生成文件行号不可读，用此 API 映射回源模板。

❓ 具体签名与用法本轮未跑到引擎实测（源码位置已确认、使用示例未复现）。
