# 全部跳变点钉同一 Dissolve，转场手感才统一

## 适用场景

改编长篇 VN 时想要整部作品"翻页感"一致。引擎在 16 个固定跳变点（进出游戏、读档完成、回放、确认框、窗口显隐、ADV↔NVL、结局……）各自读一个 `config.*_transition` 变量，默认全是 None（硬切）。漏钉的典型症状：游戏内转场优雅，读档瞬间、确认框弹出却硬切，观感割裂。

## 做法

一处集中钉（00shared.rpy 或专用定义文件），全部同一个 Dissolve：

```renpy
# 00shared.rpy 已钉 5 处（62-66 行）：
define config.enter_transition = Dissolve(0.5)          # 进入游戏
define config.exit_transition = Dissolve(0.5)           # 退出游戏/回主菜单
define config.game_main_transition = Dissolve(0.5)      # 主菜单→游戏
define config.say_attribute_transition = Dissolve(0.5)  # say 换立绘属性
define config.intra_transition = Dissolve(0.5)          # 游戏内 context 切换
# 建议按同式补钉：end_game / after_load / end_splash /
# enter+exit_replay / window_show+window_hide / enter+exit_yesno
# adv_nvl / nvl_adv 按是否用 NVL 决定
```

16 个配置点逐一触发时机表见 [staging-syntax.md](../skills/renpy-script/references/staging-syntax.md) §4「config.* 全局转场族」。两个安心点：`say_attribute_transition` 只在立绘属性**真变化**时触发，表情连打不会闪个不停；`config.*` 必须用 `define`（存档卡口径的反例在这里反过来）。

## 出处

- `[DOC:config.html]`「Transitions」节
- 各配置点触发链：[SDK:renpy/common/00gamemenu.rpy:42,45,48,56] / [SDK:renpy/common/00start.rpy:37,41,121-122,287] / [SDK:renpy/common/000window.rpy:27-28,69,106] / [SDK:renpy/common/00nvl_mode.rpy:549,557-560] / [SDK:renpy/common/00action_other.rpy:437-438,467-473] / [SDK:renpy/common/00layout.rpy:461-462,469-470,497-498] / [SDK:renpy/character.py:1342-1359] / [SDK:renpy/config.py:398,472] / [SDK:renpy/main.py:598]
- 本仓沙盒 `sandbox/renpy-lab/game/00shared.rpy:62-66` 已钉 5 处（实存可查）

## 验证状态

✅ 沙盒实测（2026-09-09，Ren'Py 8.5.3.26051504）：16 个配置点逐一快照全部 Partial（非 None 即处于可跳变状态），可逐一由 config 覆写；用例 c2_config_snapshot PASS。证据：[沙盒实测:（内部取证记录，未随库公开）]。已收进 renpy-script/references/staging-syntax.md §4。

## 反例

- **自动转场钩子别和本卡混用**：`_scene_show_hide_transition` 设为 Dissolve(0.25) 后，官方测试框架 `run Start()` 崩溃（JumpOutException 链路），已回退 None——想启用"演出块自动转场"必须先补一轮带转场的 testcase 回归。实测原文如下（逐字抄自 C2 跳变点盘点记录 `c2-raw.md`「关键实测教训」段 L40-L42）：

  ```text
  - c2_transitions.rpy 曾把 `_scene_show_hide_transition` 设为 `Dissolve(0.25)` 实测：**开启后 test 框架 `run Start()` 崩溃**（JumpOutException 链路，证据见当轮崩栈）。
  - 已回退为 None 并保留注释模板交付（c2_transitions.rpy 内注释：开启方式一行 + 冲突警告）。
  - 推论：自动转场机制本身可用（statement_callbacks 激活），但在官方测试网下需评估兼容性；生产启用前应补一轮带转场的用例回归。
  ```
- `config.main_game_transition` 别跟 `game_main_transition` 混淆：前者是旧布局"主菜单→游戏菜单"兼容点，config.html 未收录 [SDK:renpy/common/00gamemenu.rpy:52]，可选项；扫描时把"没钉它"当问题报会闹笑话
- 别把 16 处各钉不同特效当"丰富"——一处一种特效等于 16 种翻页感，长篇会散架；真要分级，按"场景级/控件级"分两档时长，别按跳变点散配
- move/ease 系转场只能用于 `with`，放不进 config 全局转场，也不能进 ATL 或 ComposeTransition（staging-syntax §4 既有条目）

## 升级条件

攒到"分级时长配方"的实测手感数据（哪些跳变点适合 0.25s、哪些适合 1s）后，与 staging-syntax §4 的 config 转场族表合并成"转场策略"小节；自动转场钩子与测试框架冲突的根因查明后单独开卡。
