---
name: renpy-renforge
description: "用 RenForge MCP 驱动运行中的 Ren'Py 游戏，读出 sprite/控件的 bounds、z-order、对齐、间距、重叠与 WCAG 对比度数值，用于实机布局量测与运行态调试。写回仅限 source-safe 目标，不得操作知识仓库。"
---

# renpy-renforge — RenForge MCP：运行时回读与验证

静态工程审计走 `renpy-deep-scan`，译文文本巡检走 `vn-localization-audit`。

> RenForge（`alex-jordan547/renforge-mcp`，MIT，alpha 活跃开发）是 Ren'Py 的 MCP server + CLI + web dashboard，把运行中的游戏读成可机读的结构与数值，而非靠肉眼估布局。写回只对 source-safe 目标生效。

## 何时使用

- 要验证立绘/背景/控件的实际渲染位置与尺寸（bounds、z-order、重叠、容纳、对齐间距）而非看图猜
- 要量化 UI 可访问性（WCAG 对比度数值）
- 要用 AI 驱动/调试运行中的游戏（自动推进、点选项、读写 store 变量、截帧给模型看）
- autopilot 跑分支覆盖、查孤儿/缺失资产、生成 tl、跑构建

**不要用于**：静态脚本 lint / 语法体检（走 renpy-script、renpy-ui 的静态检查脚本，不需起游戏）；译文文本审计（走 vn-localization-audit）。

## 前置与配置

- 依赖：Python 3.11+ 与 `uv`（或 `pipx`）。**不需要预装 Ren'Py**——RenForge 自动复用机器上找到的 SDK，或首次启动自动下载（缓存在 `~/.cache/renforge/sdks`）。
- MCP server 命令对所有客户端一致：`uvx renforge@latest serve`。写进客户端的 mcp 配置（如 `.cursor/mcp.json`、`claude_desktop_config.json`、`cline_mcp_settings.json`）：

```json
{
  "mcpServers": {
    "renforge": {
      "command": "uvx",
      "args": ["renforge@latest", "serve"]
    }
  }
}
```

- 每个工具都吃 `project_path` 参数，agent 每次调用传游戏工程路径即可，配置里**无需**替换路径。
- 持久安装：`pipx install "renforge[ui]"`（全量 = MCP+CLI+dashboard）或 `pipx install renforge`（瘦身 = 仅 MCP+CLI）；升级 `pipx upgrade renforge`。用 `uvx …@latest` 则每次启动自动取最新，无需升级。
- **改完 mcp 配置要重启会话才加载**：MCP server 在会话启动时发现，运行中改配置对当前会话不生效。
- 验证接通：让 agent「Inspect my Ren'Py project at <路径>」，应触发 `renforge_inspect_project` 返回工程 JSON 摘要（labels/scripts/assets）。
- ⚠️ 开发者变体（从源码克隆跑）是 `uv run --directory <clone> renforge serve`；日常用上面的 `uvx renforge@latest serve` 即可，无需克隆。

## 核心工作流：拿数值验证，不看图猜

Agent 侧标准回路（官方 README 给的顺序）：

```
renforge_info（读 live_editor 能力） → renforge_launch（启动，默认注入 Live Editor）
→ 轮询 renforge_launch_status → renforge_screenshot / renforge_scene_tree（读帧）
→ 受守卫的 renforge_click_at / renforge_click_element → 复验 → renforge_stop
```

- **`renforge_scene_tree`**：把整帧读成**逻辑坐标的结构化节点**——每个 sprite/控件/文本块的 bounds、z-order、颜色、样式，附 ASCII wireframe 与**结构 diff**。pixel-perfect，不需视觉模型。
- **`renforge_measure`**：把「好看/对齐」变成**数字**——对齐、间距、重叠、容纳(fit)、WCAG 对比度，agent 可直接据此判断与行动。
- **验证立绘/布局/UI 时优先用这两个拿 bounds 与指标数值**，而不是只 `renforge_screenshot` 让模型看图猜位置。

## 工具目录（一览）

| 工具 | 作用 |
|---|---|
| `renforge_inspect_project` | 工程结构摘要（labels/scripts/assets + lint 解析），JSON |
| `renforge_info` | 读能力信息（如 live_editor 可编辑/锁定状态） |
| `renforge_launch` / `renforge_launch_status` / `renforge_stop` | 启动（注入 in-game bridge + Live Editor）/ 轮询状态 / 干净停止 |
| `renforge_scene_tree` | 结构化读帧：sprite/控件/文本 bounds·z-order·颜色·样式 + ASCII wireframe + 结构 diff |
| `renforge_measure` | 对齐/间距/重叠/容纳/WCAG 对比度数值 |
| `renforge_screenshot` | 截帧给模型看 |
| `renforge_click_at` / `renforge_click_element` | 受守卫点击（坐标 / 元素） |
| 运行时控制 | 推进对白、列/选选项、eval 表达式、读写 store 变量、发文本/键/滚动输入、轮询推送事件 |
| autopilot | 自动通读 Ren'Py menu 分支（含自定义名/单项菜单），报 label 覆盖与崩溃；不探索无 menu item 的 `call_screen` 交互 |
| 资产 / 翻译 | 孤儿/缺失 图片+音频审计、列语言、翻译统计、生成/更新 `game/tl/<lang>/`、导出对白 |
| 构建 / 文档 | 打包桌面 + web 构建、检索/阅读 Ren'Py 离线文档 |

Web dashboard（`renforge ui`，默认 `127.0.0.1:8765`）：live story map、activity log、autopilot coverage、lint view、game-state 控制，已含简体中文。

## Live Editor（source-safe 写回）

0.7 的头牌：在运行中的游戏里选控件、检视、预览布局改动，**仅当目标 source-safe 时才 Save 回 .rpy**；锁定/不支持的目标保持可检视并给出人类可读原因，**不被静默强改**。这个机制正好对应本仓写回纪律：任何工具对 .rpy 的修改必须锚点定位、锁点局部 diff、代码已变行跳过并报告。

## 两条纪律

1. **只指向游戏工程**：RenForge 的 `project_path` 必须是 Ren'Py 游戏目录，不得把它指向知识库、技能目录或其他非工程位置，写回与截图基线也不得落进这些地方。
2. **存档安全**：Ren'Py 存档与 persistent 用 **Python pickle**，加载不可信存档等于执行任意代码（[DOC:security.html]）。autopilot 或自动读档必须在受控目录里跑，禁止把来源不明的存档喂给引擎。

## CLI

```bash
renforge --version
renforge inspect <project>                 # 轻量工程摘要（JSON）
renforge serve [--project .]               # 启动 MCP server（stdio 传输）
renforge ui [--project <p>] [--port 8765]  # 启动 web dashboard
```

## 出处

- 仓库：https://github.com/alex-jordan547/renforge-mcp （MIT，alpha，API 可能变）——配置命令、工具名与 Live Editor source-safe 语义核自其 README。本仓 D 路生态调研横评 5 家 Ren'Py MCP server，RenForge 判为「运行时回读层」首选（source-safe 写回 + scene_tree/measure 数字化正好治「布局错 / 参数幻觉 / 改了没验证」三顽症）；AGPL 的同类只允许以独立进程形式使用，不得拆入本仓 MIT/闭源技能。
- 存档 pickle 安全事实：[DOC:security.html]。
