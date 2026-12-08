# docs/INDEX.md — 目录导航

> 新读者的第一站：先看这里认路。动手查 [WORKFLOWS.md](WORKFLOWS.md)，要往里写东西查 [CONVENTIONS.md](CONVENTIONS.md)。
> 仓库定位：Ren'Py 引擎机制 / 翻译机制 / 工程实践的**文本知识库**。产知识资产，不出游戏。

---

## 一、仓库根目录

| 路径 | 是什么 |
|---|---|
| `README.md` | 人类入口：这是什么、怎么用、许可怎么算 |
| `AGENTS.md` | AI 与子代理入口：关键事实、产出契约、命令速查、已知坑 |
| `NOTICE` | 第三方内容的归属与许可原文 |
| `docs/` | 全部文档资产（本目录） |
| `techniques/` | 技巧卡，一文件一条可复用知识点 |
| `skills/` | 一组 Ren'Py / 视觉小说方向的 AI 技能包 |
| `tools/` | 只读检查工具 + `vendor/`（保留原许可证的第三方工具本体） |
| `scripts/` | 仓库级运维与校验脚本 |
| `sandbox/renpy-lab/` | 可跑的最小 Ren'Py 工程，用来实测引擎行为 |

## 二、docs 内部

```text
docs/
  INDEX.md          本文件：全库导航
  WORKFLOWS.md      工作流手册：命令怎么写、产物放哪、怎么验货
  CONVENTIONS.md    沉淀规范：知识怎么组织、锚点怎么标、什么算证据
  DISCLOSURE.md     内容来源、能力边界与异议渠道（AI 辅助提炼 / 时效与完整性不保证 / 版权异议开 issue）
  facts/            事实卡：AI 可直接消费的结论表
  official-extracts/ 官方文档主题摘录（25 份，MIT，见该目录 README）
```

## 三、事实卡（`docs/facts/`）

| 文件 | 是什么 |
|---|---|
| [deep-customization-map.md](facts/deep-customization-map.md) | 深度自定义能力地图：正文 L1–L7 索引 + 附录明细（每条带 SDK / DOC 锚点），标明哪些已由哪个技能承接、哪些仍是缺口 |
| [minigame-capability-facts.md](facts/minigame-capability-facts.md) | 内嵌小游戏能力事实卡（AI-Consumable）：三路径选型决策树、陷阱与标准修法、实施前 checklist |
| [persistence-api-facts.md](facts/persistence-api-facts.md) | 存档 / persistent / 回滚 / 存档签名 API 的唯一事实源 |
| [updater-distribution-facts.md](facts/updater-distribution-facts.md) | 自更新与分发链路机制层：新旧判定、半成品落点、`progressive_download.txt` 生效门 |
| [translation-family-map.md](facts/translation-family-map.md) | 翻译家族六入口导航图：译前 / 译中 / 译后各用哪个、谁能替谁、共享纪律本体在哪 |
| [mod-loading-and-multilang-layout.md](facts/mod-loading-and-multilang-layout.md) | mod 装载四通道与多语工程布局 |
| [official-devlog-design-intent.md](facts/official-devlog-design-intent.md) | 官方开发者日志里的设计意图：帧率预算、渲染换代、翻译延迟加载 |
| [official-doc-version-gap.md](facts/official-doc-version-gap.md) | **防误判卡**：官方文档三个事实源的版本口径并不一致；摘录集只是主题子集（查不到 ≠ 官方没写） |
| [powershell-silent-failure-pitfalls.md](facts/powershell-silent-failure-pitfalls.md) | PowerShell 静默失效陷阱集：命令跑了、没报错、也没干活 |
| [git-push-credential-helper.md](facts/git-push-credential-helper.md) | 推送失败排障卡：`credential.helper` 指向未安装的组件时，报错形如「读不到用户名」而凭据其实一直在 |

## 四、技巧卡（`techniques/`）

135 张卡，按主题前缀分组，文件名格式 `<主题>--<一句话结论>.md`：

| 前缀 | 张数 | 覆盖 |
|---|---|---|
| `staging` | 28 | 演出层：立绘、转场、分层、显示对象、纸娃娃 |
| `gui` | 26 | screen language、样式、菜单、按钮、输入屏 |
| `engine` | 20 | 引擎行为与版本差异、语句注册、文件访问 |
| `i18n` | 11 | 翻译单元、`tl` 结构、译文为空与回退、翻译 ID |
| `qa` | 9 | 臆造 API 名、lint 用法、外部抓取读数 |
| `save` | 8 | 存档 / 回滚 / persistent / 版本迁移 |
| `minigame` | 8 | 内嵌小游戏：拖放、连续控制、任务系统、复位 |
| `workflow` | 7 | 发布 CI、迁移三段式、内容补丁挂载 |
| `audio` | 6 | 音频通道、自动定义、循环与格式 |
| `tooling` | 5 | 工具使用与判读（技能预算闸、itch 取料、论坛附件定年） |
| `asset` | 6 | 素材与许可证边界 |
| `perf` | 1 | 性能诊断 |

每张卡固定六段：适用场景 / 做法 / 出处 / 验证状态 / 反例 / 升级条件。卡里的结论都带 `[SDK:]` 或 `[DOC:]` 锚点，可以自己回去核。

## 五、研究纪律（七条，违反即返工）

1. **结论必须可核对**：给路径、给行号、给能复现的命令；「我记得是这样」不算证据。
2. **共享台账改动前先读全文**：`README.md`、`AGENTS.md`、`docs/` 下三份主文档属于共享文档，改它们要连带检查引用它的地方。
3. **不得复制他人内容**：代码 / 美术 / 音频 / 字体 / 译文正文一律不进仓库；引用他人文本单处 ≤ 15 行且必须服务于说明某个方法。
4. **GPL 一行不入库**：只登记名称、上游地址与许可证。
5. **写本机绝对路径无效**：文档里的路径一律用占位符，读者复现不了的具体路径没有价值。
6. **负结论要带阳性对照**：判「不存在」必须证明扫描通道有灵敏度。
7. **不确定就标不确定**：✅ / ⚠️ / ❓ / 🔧 四态标注不是装饰，是把「实测」与「推断」分开的唯一手段。

## 六、可复算性提醒

本库很多读数是**当时实跑**的结果（lint 输出行数、文件字节数、锚点命中数、技能书架体积等）。它们附带着当时的引擎版本、脚本版本与命令，读者复算时数字对不上是正常的——先对齐版本，再对比读数。

凡是写「实测」的结论，正文都带引擎版本号；没带版本号的，一律按 ⚠️ 存疑读。
