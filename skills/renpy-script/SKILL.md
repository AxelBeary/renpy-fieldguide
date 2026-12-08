---
name: renpy-script
description: "编写或改编 Ren'Py 剧情脚本；用于小说转视觉小说、script.rpy、对话树、分支、背景、立绘、音效和转场演出。可生成或修改脚本，变更既有文本或跳转前须确认影响面；素材归位走 renpy-assets，界面走 renpy-ui，只读体检走 renpy-deep-scan。"
---

# renpy-script — 小说文本 → Ren'Py 游戏脚本

> 语法基于 Ren'Py 8.5 官方文档考证。目标版本锚定 **Ren'Py 8.x（Python 3）**。资源命名/整理配合 [renpy-assets](../renpy-assets/SKILL.md) 技能使用。

## 何时使用

把小说、剧本、大纲、分镜表等文本改编为可运行的 Ren'Py 脚本；或为已有脚本补写音效、图片引用与演出效果。

## 标准流水线（按序执行）

### 第 1 步：解析输入文本

1. 读入小说文本，提取结构：**章节 → 场景（时间/地点变化）→ 对话/旁白/动作描写**。
2. 建立**资产清单**：每个场景需要 1 张背景图；每个出场角色需要立绘 + 常用表情；从文本的拟声/氛围词（"门砰地关上""雨下了一夜"）推导音效/BGM 需求。写入 `assets_map.md`（格式见第 3 步）。
3. 缺失的资产**不要编造文件名**——在 assets_map.md 里标注 `MISSING`，用占位图先行（在独立 placeholders.rpy 里 `image black_p = Solid("#000")` 后 `scene black_p`，`Solid` 是 displayable 不是图像名，scene 直接跟它会解析错误），保持脚本可运行。assets_map.md 约定放在项目根目录（game/ 的旁边）。

### 第 2 步：设计结构

- **人物**：每个说话角色一条 `define`（含 `who_color` 区分、有立绘的加 `image=`）。旁白用无名 Character（Ren'Py 默认 narrator）。
- **分支**：小说的抉择点转成 `menu`；无分支的小说在关键处也可加"继续/回看"式轻交互。每个 `jump` 目标必须有对应 `label`；每个 `label` 块以 `return` 或 `jump` 结尾。
- **标签命名**：`label ch01_sc02_dock`（章-场-地点 kebab/snake 一致），跳转目标先在草稿中列全再写正文。

### 第 3 步：生成 assets_map.md（资产契约）

> 契约表模板（`assets_map.md` backgrounds/sprites/audio 三张子表 + 引用名小写/单资源一行）与 `image 名 = "路径"` 声明示例见 [references/staging-syntax.md](references/staging-syntax.md) §13（新建 assets_map.md 或多词图像名报 `is not an image` → 必读）。

命名硬规则（考证自官方文档，违者脚本跑不起来）：
1. **音频引用名必须能作 Python 变量名**（小写+下划线）：`theme_school` ✓、`theme school` ✗。`game/audio/` 下文件名合法即自动定义（子目录名不并入：`audio/sfx/door_slam.wav` → `door_slam`）；否则写 `define audio.名 = "路径"`。
2. **多词图像引用名（`bg dock night`、`eileen happy`）不会从文件自动生成**——自动定义只取文件名小写。必须在声明文件（约定 `game/assets.rpy`，由 [renpy-assets](../renpy-assets/SKILL.md) 技能生成）里显式声明：


3. 引用名全部小写；每个资源一行，`MISSING` 表示文件还没有，先用占位保持可运行。

### 第 4 步：写脚本（演出语法）

写每类演出前查阅 [references/staging-syntax.md](references/staging-syntax.md)（show/scene/音频/文本节奏/ATL 的考证速查）和 [references/effects-recipes.md](references/effects-recipes.md)（常见演出效果配方）。核心句型：

> 进阶演出按**动作触发**翻库房 `references/staging-syntax.md`：做分层立绘/换装差分前 → §9 layeredimage；做镜头推拉/景深/3D 展示台前 → §10 3D Stage；挂 Live2D 模型前 → §11（务必先 `renpy.has_live2d()` 判断再写）；做拖拽换装/卡牌/物品栏前 → §12 Drag；遮罩溶解/活转场/翻牌转场 → §4；自定义 warper/曲线走位/序列帧/粒子/动态背景(Movie) → §7。

```renpy
label ch01_sc02_dock:
    scene bg dock night with dissolve          # 场景切换
    play music theme_dock fadeout 1.0          # BGM（audio/ 自动命名）
    play sound sfx_wave volume 0.6             # 环境音效
    "码头的风比想象中冷。"                      # 旁白（无名字）
    e happy "你来啦。"                          # 立绘属性切换表情
    show eileen happy with moveinright          # 首次入场用 show + 转场
    pause 0.5
    e "{w=0.6}……{fast}我们走吧。"              # 文本节奏
    jump ch01_sc03_warehouse
```

改编守则：
1. **一场景一 scene**；地点/时间变化必须换背景，不加无来源的演出。
2. 对话尽量保留原小说对白；叙述性段落拆成 1-3 行的旁白，用 `{w}`/`{p}` 控制阅读节奏而非机械平均。
3. 音效只在文本中有依据处使用；BGM 按场景情绪分段，用 `if_changed` 避免重复重启。
4. 立绘位置三分法：`at left / center / right`，双人对话说话者居中或换位，`hide` 离场角色。
5. 内心独白可用 `{i}` 斜体或 `centered`；激烈演出（震动/闪白）每场景最多 1-2 次，克制使用。

### 第 4½ 步：毛坯草稿输入模式（真实项目最常见形态）

**何时读它**：作者给的不是干净小说而是毛坯草稿（批注塞引号内／裸选项清单行／占位符／指令批注）时，**必须**先整篇读 [references/draft-input.md](references/draft-input.md)——逐条处置规则、反蒸发三保险、校验六项、菜单块缩进纪律都在那里。

硬红线（留在门面不下沉）：作者自问/待办类批注**不得删**，一律原样转成 `# 待确认：` 注释留档；新增行**必须**能溯源到原文。

**第 4¾ 步：表格／批量入料模式**（与上面的毛坯草稿并列的第二种入料形态）——四条硬红线，任一没做到即判红：三列映射**不得**取自同一列／角色名列留空＝该行按旁白处理／未匹配的角色名与表情**原样保留不猜**（禁止自动并到近似项）／落地前**必须**先输出"将生成 N 个块"并等确认。
**何时读它**：入料是"角色名／表情／台词"三列表格（Excel、Word、纯文本都只抽文本，整条通道可完全不依赖 AI 走完）时，整篇读 [references/table-input.md](references/table-input.md)——手工映射与 AI 自动指派的分工、同一角色连续多行合并为连续对白、空行跳过、列映射复核、与 renpy-assets 素材对账的衔接点都在那里。
### 演出密度标尺（防过也防欠）

- 只写"克制使用"会守没密度：实测过"草稿没标注就不加"的纪律使演出密度只有同工程已发布章节的 1/4，被打回。
- 客观标尺：每百句台词的 show / 带表情 show / 运镜 条数，对照**同工程已发布章节**定区间；过欠都报。
- 冷区定点投放：扫"连续≥6 句台词无任何演出"的区间，按情绪节拍补；6–11 句的留白短冷区不硬塞。
- 补演出前先建**立绘属性白名单校验**（show 的属性逐个对照 layeredimage 定义），别等官方 lint 的 `is not an image` 兜底（太晚）。

### 占位三策略（缺素材时选一种并记录待替换行号）

1. `Solid` 黑屏占位：适合"完全没素材且不想误导观感"；注意 `Solid` 是 displayable，`scene` 直接跟它会解析错，需先 `image x = Solid(...)`。
2. 就近现有素材顶位 + `# 未实现：` 标注：观感接近成品，适合"有近似素材"。
3. 纯留档不硬凑：站姿立绘摆不出的姿势（睡倒/被背着）不要硬放站姿，只留 `# 未实现：` 等补图。

### 改既有脚本的影响面（不是全新改编时必读）

改 label 名 / jump 目标会破坏旧存档与 `call ... from _call_xxx` 回溯；改台词文本会使 tl/ 译文失配（静默回退源文）。
动前先列影响面交用户确认；只加演出/指令不改文本时，译文不受影响。

### 第 5 步：验证（必须做）

```bash
# 静态检查（label/screen 边界、跳转、缩进、Py2 残留）
python <本技能目录>/../renpy-ui/scripts/renpy_check.py <game目录> --json
# 交叉核对：脚本里引用的每个 bg/立绘/音频名都能在 assets_map.md 找到且状态为 ok
# （用本技能脚本自动核对）
python <本技能目录>/scripts/asset_audit.py <game目录> <assets_map.md>
```

有 Ren'Py SDK 再跑官方 lint：`<SDK>/renpy.py <项目> lint --error-code --all-problems`（能查出缺失图像/**字体**文件、**语句级**不可达语句（return/jump 之后的死语句）；**不查音频文件**，音频靠上面的 asset_audit 兜底）。报告缺失资产清单交用户补资源或确认用占位符。
注意：lint 有编译缓存短路风险——跑前先清 `game/cache` 与 `*.rpyc`，空输出不等于通过。

⚠️ **lint 不查 label 级可达性**（官方理由：arbitrary expression can renpy.call or renpy.jump；lint.py:952-955 显式把所有 label 视为可达；能查的只是语句级 Unreachable，见 [SDK:renpy/lint.py:1029]）。“所有结局可达、无死分支”用静态调用图工具补：

```bash
python <批次产物>/reachability_graph.py <game目录>
# 现居 （未公开的内部台账）（待提升进 tools/，路径以收口为准）
# 退出码：0=全可达；2=有发现（不可达 label/孤儿/死分支）；1=工具错误（含路径不存在，不静默报 0 问题）
```

局限：`jump expression`、`Jump(变量)` 等动态跳转只警告不解析，有则 unreachable 结论偏保守（JSON 顶层 caveats 会提示）。需要"实际跑得到"的回归时用官方测试框架 testcase 全跑（样板：`sandbox/renpy-lab/game/testcases.rpy`——`testsuite` / `testcase` / `advance until screen "choice"` / `click "选项" raw` 模式，20 用例全绿实测）。静态图与 testcase 互补不可互替。

**第 6 步：交付形态**（同一份剧本文本可出三形态）——落笔前**必须**过两道闸：选定"包含哪些指令类型"＋先预览；三形态＝标准 `.rpy` 脚本／Markdown／Word（带章节层级与对白排版）。**边界写死**：这是剧本文本导出，不是可运行工程导出，素材／界面／脚本逻辑不随附；导出文本不保留工具专有语法，需人工适配。
**何时读它**：要把剧本交给不看代码的人验收，或要定 Markdown／Word 的标题层级与说话人·旁白标注规则时，读 [references/delivery-formats.md](references/delivery-formats.md)。
- 演出注释**不得**写素材绝对路径/原稿行号/内部链接/真名实姓——注释不进 `.rpyc` 但 `.rpy` 随包就是明文，全文见 `references/comment-hygiene.md`
