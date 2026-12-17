---
name: vn-novel-to-renpy
description: "按《某在制项目》项目约定把原稿脚本化为 Ren'Py 章节脚本：新章节、续写、旧 Demo 与最新原稿融合。文本照最新精修原稿、演出继承旧脚本，删改旧内容先确认；只管项目映射与骨架，通用语法与演出走 renpy-script。"
---

# vn-novel-to-renpy — 某在制项目脚本化技能

> 项目特定脚本化规则（2026-09-18/19 第一批：序章 + 系统骨架落地后固化）。
> 通用 Ren'Py 能力不重复：语法/ATL/演出配方 → `renpy-script`；资源声明/索引 → `renpy-assets`；界面 → `renpy-ui`。
> LLM 漫谈、比喻、来源考证与通用戒律一律不写进本技能；只留本项目的映射与验收口径。

## 核心原则（踩坑固化，务必遵守）

1. **融合原则**：旧 rpy 脚本里的演出（如序章职场 PUA 闪回、居中彩色唠叨渐进放大）是**用户的设计**，不是 AI 臆造。删旧脚本任何内容前先当用户设计确认。正确融合＝**文本归最新精修原稿、演出归旧脚本**。
2. **文本一字不改**：原稿（桌面 `素材\你才叫大果园.txt`）是唯一事实源。脚本台词照抄原稿：去【说话人】改 `Character`、去外层引号；旁白用无名 `"..."`。
3. **label / 文件命名**：`ch_prologue` / `ch_01`…`ch_20` / `z_after_01/02`（设计方案 §4.1）；文件名英文语义名（`ch_prologue.rpy`），消除打包非 ASCII 警告。
4. **call 必须补 from**：所有 `call` 带 `from _call_xxx`（存档 ID 稳定）。
5. **章节卡**：每章开头 `call sys_chapter_card(num, title, sub) from _call_card_NN`。
6. **二周目画外音**：原稿 `//` 行 → `if persistent.ngplus_voice:` + `ng "..."`；字符串保持字面量（供翻译提取，勿用函数拼接）。
7. **资源降级**：缺失素材用 `cover_bg`/`fit_char` 顶替或注释降级，待补记 `<项目>/tools/assets/PENDING.md`；**引用名一旦进脚本不改**（只改右值路径）。

## 骨架约定（已落地，新章节直接用）

| 用途 | 调用 |
|---|---|
| 系统脚本 | `game/systems/{ngplus,season,minigame,bgfit,emote,sprite}.rpy` |
| 立绘显示 | `$ show_char(tag, outfit=, emotion=, pos=)`（抽象接口，屏蔽粒度/底层实现） |
| 收起立绘 | `$ hide_char(tag)` |
| 背景 | `image bg sN = cover_bg("bg/sN_xxx.jpg")`（4:3 铺满裁上下） |
| 立绘适配 | `fit_char`（脚不出镜、大半身）；**站位 transform 不写 yalign 1.0** |
| 情绪兜底 | `$ set_emote(tag, emote)`（左下角神态板，所有档位统一） |
| 说话人 | `characters.rpy`：`qh/hy/hyba/ws…` + `qh_inner`(独白) + `ng`(画外音) |
| 剧情分叉 | `persistent.choices[...]` + `jump ending_*`（§6 状态机） |
| 小游戏 | `call minigame_run(id) from _call_mg_x` → 读 `mg_result`（难度三档/跳过已内置） |
| 块式契约（新章节骨架参照） | 章→片段→块；块是**有序数组＝执行序**；最小恒定契约 `{type,props}`，`id`／`content` 可选（模板工程 388 块实测三形态并存：三键 212／四键 172／两键 4）；跳转**只引片段 id**（我方对应物＝`label` 名），**永不引行号／下标** |
| 块三态与三张记账表 | 三态＝正常执行／立即执行／可跳过；分支选择、条件结果、玩家输入各存一张按 id 记账的表（"跳过已读"与回看稳定性的根）。🔧作者建议＋待拍板：新章节改用**语义键**（如 `persistent.choices["ch05_bridge"]`），**存量不迁移**——迁移会动存档结构，须另批拍板 |

## 每章脚本化流程

1. 读原稿该章 ＋ 旧 rpy（如有）→ 识别用户演出设计（勿删）
2. 场景切分：【切换场景，X编号】→ `scene bg sN`（编号对照 `assets_map.md`）
3. 文本映射：旁白 `"..."` / 对话 `qh "..."` / 独白 `qh_inner` / 画外音 `ng`
4. 演出标注：继承旧 rpy 演出 ＋ 设计方案 §3（站位/进出场/表情演出/神态板）
5. 资源映射：bg sN / cg / `show_char` / 音效（缺失降级）
6. 收尾：`$ unlock_menu_cg("ch_NN")`；lint 由收口会话跑

## 立绘系统（三档粒度 + 抽象接口 + 打标接入）

> 详设见项目 `<项目>/docs/sprite_system.md`；骨架已落地 `game/systems/sprite.rpy`（`show_char` + `SPRITE_CONFIG`）。

**双层 + 三档**：大立绘层（LayeredImage）＋ 神态板层（左下角 `set_emote`，所有角色统一兜底）。大立绘分三档粒度，都是标准 `layeredimage`，只是启用的 group 数不同：

| 档位 | 分层内容 | 适合 | 表情能力 |
|---|---|---|---|
| 剪影级 `silhouette` | 1 张整图（表情/服装画死），零分层 | 龙套/远景/路人 | 无，全靠神态板 |
| 多层级 `layered` | `base`+`body`(服装)+极少量表情 | 次要配角 | 换装 + 有限表情 + 神态板 |
| 精细级 `fine` | `base`+`body`+五官(`eyes`/`brows`/`mouth`)+兽人部位(`ears`/`muzzle`/`tail`/`arms`)+`extra` | 主角团 | 全表情自由组合 + 神态板 |

**抽象接口（方案 A，剧本与底层解耦）**：剧本永远只写 `$ show_char("qh", outfit="workwear", emotion="smile", pos="left")`，`show_char` 内查 `SPRITE_CONFIG`（每角色 `{tier, impl, pos, image}`）后按档位拼 attribute 路由。角色升档只改配置表，**剧本零改动**；情绪统一走 `set_emote`（所有档位兜底）。

**Live2D 预留分支**：`SPRITE_CONFIG` 的 `impl` 可为 `"live2d"`，`show_char` 内留占位分支（当前 `pass`/TODO，用户 2026-09-18 拍板暂不启用、估计无预算）；未来有预算填 `Live2D(...)` 显示逻辑即可，**剧本不改**。写 Live2D 前务必先 `renpy.has_live2d()` 判断（详见 `renpy-script` staging-syntax §11）。

**打标产出接入流程**（切片入库后）：
1. 切片英译 + 入库 `images/ch/<tag>/`：`base.png` / `body_<英>.png` / `eyes_`/`brows_`/`mouth_`/`ears_`/`muzzle_`/`tail_`/`arms_<英>.png` / `blush.png`/`sweat.png`(extra 叠加) / `_dim.png`(非说话压暗罩) / `_empty.png`(1×1 透明占位)。
2. 写 `game/layeredimages.rpy`：每角色按档位启用 group（剪影只 `base`；多层 `base`+`body`(+`speaking`)；精细按需全启用）。
3. 更新 `sprite.rpy` 的 `SPRITE_CONFIG`：`tier` 升级、`image` 换成 layeredimage 名（=角色 tag）、填 `EMOTION_ATTRS`（情绪→五官 attribute 映射，仅精细级用）。
4. `characters.rpy` 角色绑 `image=<tag>`：触发 `config.speaking_attribute="speaking"` 的说话态明暗（说话亮、不说话压暗 `_dim.png`）——**没绑 `image=` 则该 config 完全不生效**（骨架期角色多未绑，明暗暂不起作用，属已知）。
5. 站位见 `transforms.rpy` 的 `POS_MAP`（`show_char` 的 `pos` 查它）；垂直定位交给 `fit_char`，站位 transform 不写 `yalign 1.0`。

**sprite sheet 定论**：立绘组件用独立 PNG + LayeredImage（离散状态组合，改一层只重出一张）；动态效果优先 ATL Transform（呼吸/眨眼）；真·动态立绘直接上 Live2D。**不做 sprite sheet**（官方文档未收录，但 8.6.2 源码 [SDK:renpy/display/anim.py:595] 仍有 `Filmstrip`；本项目仍不采用。`Crop`+`Animation` 只值得用于连续帧动画）。

## 已知坑（落地设计方案代码前必读）

- 设计方案样例代码**未实测**：ATL `easeinout` 无效（用 `ease`）、screen 无参也要 `screen name():`。（注：原提案另称「插值负值必须加括号」，经 8.5.3 独立实测**证伪**——裸 `yoffset -12` 与 `(-12)` 均通过 lint，纯字面量负数不需括号；仅复杂表达式才建议加括号。）
- 读图尺寸**必须文件头解析**（PNG 24 字节 IHDR / JPEG 前 256KB 扫 SOF）；`pygame.image.load` 完整解码大图会拖慢 autoreload；`im.Image(path).get_size()` 不存在（AttributeError）。通用配方可直接抄 `renpy-script` effects-recipes 配方 14（本项目 `systems/bgfit.rpy` 即其落地版）。
- 三至五章说话人归位 + 296 行无引号对白补引号：脚本化该章时一并做（用户拍板）。
