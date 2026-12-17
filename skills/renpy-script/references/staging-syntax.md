# 演出语法速查（考证自 Ren'Py 8.6.2 官方文档与 SDK）

## 0. 资源自动命名（displaying_images.html / audio.html）

**图像**（`game/images/` 递归扫描）：扩展名 `.jpg .jpeg .png .webp .avif .svg`；取文件名去扩展名、**强制小写**，子目录名**不**并入图像名。`game/images/eileen/eileen happy.png` → `eileen happy`。先定义先得；`image` 语句优先于目录自动定义。

**音频**（`game/audio/` 含子目录）：`.wav .mp2 .mp3 .ogg .opus .flac` 六格式自动进入 audio 命名空间，名为"去扩展名小写"，且**必须能作 Python 变量名**（`my song.mp3`、`8track.opus`、`this-is-a-song.ogg` 均不可）。`game/audio/Town_theme.ogg` → `play music town_theme`。不合法的名字用手动定义：`define audio.my_song = "my music.mp3"`。
（WAV 的 16 位 PCM 限制是**播放**约束；自动定义只按扩展名判定、不查位深，六格式皆可，见 renpy-assets 技能。）

### 自动命名与占位（附录 B 下沉）

- ⚠️ `config.automatic_images` + `automatic_images_strip` / `automatic_images_minimum_components=2` —— 扫 `game/` 下 .png/.jpg 按 `' '`/`'/'`/`'_'` 拆名自动 `renpy.image()`，零成本「图片命名即定义」。
**但需知道三件事**：① 它住在 `00obsolete.rpy`，该文件 L22 官方自述 defines variables and functions that are **obsolete**；② 默认值 `None`（关闭）；③ 117 页文档零命中 → 可用但**不是官方推荐的现行做法**。[SDK:renpy/common/00obsolete.rpy:22,66,69,72,77,120,121]
- ⚠️ `Placeholder(base=None, full=False, flip=None, text=None)` + `guess_base`:92（按 image tag 猜性别并缓存到 `persistent._placeholder_gender`:109）—— 素材没到位也能跑完整演出：缺图自动换成带名字的灰模，且**仅 `config.developer` 生效**（:106），不会污染正式版；素材在 `common/_placeholder/boy.png`、`girl.png`。
[SDK:renpy/common/00placeholder.rpy:24,37,92,106,109]、[DOC:changelog.html]、[DOC:displayables.html]

## 1. show / scene / hide（displaying_images.html）

```renpy
scene bg school day with dissolve    # scene 清空 master 层并显示新图；with 是显式子句
show eileen happy at left            # show 叠加；at 指定位置/transform
show eileen worried as e2 at right   # as 起别名，同图两份
show eileen happy behind e2          # 层级：在 e2 之后（更远）
show eileen happy:
    xalign 0.5 zoom 1.2              # show 内联 ATL 块
hide eileen                          # 按 tag 隐藏
```

两条高频引擎行为（补演出时必知）：
1. **scene 清空 master 层**：切背景后所有已 show 的立绘都没了，新场景里说话的角色必须重新 show（“出场”遗漏的最大根因）。
2. **同 tag 再 show 只换属性、不重置 transform/位置**：`show eileen happy at left` 之后 `show eileen sad`
   仍留在 left、保留 zoom 等 ATL 状态——表情连打不需要重复写位置；要复位需显式再给 at/ATL 或 hide 后重 show。

子句：`show 图名 [as 别名] [属性...] [behind X] [at 列表] [onlayer 层] [zorder N] [with 转场]`。子句**可按任意顺序书写**（引擎按关键字识别，示例取惯例顺序）。
图像属性机制：`show eileen happy` 中 `eileen` 是 tag，`happy` 是属性——用于 layeredimage/多图差分切换。`image` 语句定义优先于目录名。

### 图层（layer）与 show layer（8.5.3 沙盒实测）

```renpy
show lab_note onlayer c_layer_above    # onlayer 显示到指定层（层须 init 期已声明）
show layer master at c_layer_dim       # 给整层挂 transform（真实语句，非图像引用）
show layer master                      # 无 at = 清空该层 transform，可当"层效果复位"用
```

- `show layer` 是真实语句（ShowLayer → set_layer_at_list）[SDK:renpy/ast.py:1415-1442]：整层变暗/复位实测生效，C1-d 读数原文如下（逐字抄自 C1 六项实证记录 `c1-verdicts-raw.md` L44-L47）：

  ```text
  - 实测（log:182-183）：
    - `show layer master at c_layer_dim` 后：`layer_at_list[master] = (1, 'ATLTransform')`（整层变暗生效）
    - `show layer master`（无 at）后：`layer_at_list[master] = (0, 'EMPTY')`（层 transform 清空）
  - 裁定：show layer 是真实语句（ast.py:1378-1405 ShowLayer → displayexports.py show_layer_at → scenelists.py set_layer_at_list）；给整层挂 transform；**不带 at 时 reset=True 清空该层运行中转场状态——可作"层效果复位"的隐藏用法**。
  ```
- **层增删必须在 init 期**：`init python` 里改 `config.layers` 插入新层，或 `renpy.add_layer("新层", below="screens")`——init 期声明实测安全（新层可 onlayer 显示、进 menu_clear_layers）。
- **禁止运行时（游戏进行中）调用 `renpy.add_layer`**：API 返回 True、config.layers 也更新，但当前 context 的 scene_lists 不同步，当次交互即 KeyError（compute_scene），重启后转场处再炸——"重启炸弹"。C1-f 读数原文如下（逐字抄自 C1 六项实证记录 `c1-verdicts-raw.md` L67-L69）：

  ```text
    - `renpy.add_layer("c_layer_runtime", below="screens")` API 调用本身返回 True，config.layers 也含新层；
    - 但**当前 context 的 scene_lists.layers 未同步**：当次交互即触发 core.py:1682 compute_scene `root.layers[layer] = rv[layer]` KeyError（实测崩轮）；另一变体在 full_restart 后 core.py:2416 转场 KeyError。
  - 裁定：⚠️ —— **动态层只在 init 阶段声明**（config.layers 或 renpy.add_layer 于 init 999）；运行时（游戏进行中）add_layer 在 8.5.3 基本不可用，属"重启炸弹"。探针运行时段已改为落盘实测结论、不再实际调用（防测试套件自崩），用例推进正常。
  ```

## 2. play / queue / stop / voice（audio.html）

```renpy
play music theme_school fadeout 1.0 fadein 2.0   # 淡出旧的、淡入新的
play music theme_school if_changed               # 同曲播放中不重启（场景续 BGM 首选）
play sound sfx_door volume 0.5                   # 音效（一次性）
play music ["a.ogg", "b.ogg"]                    # 列表按序播放
queue music theme_night                          # 排队接播
stop music fadeout 2.0                           # 停止
```

- 通道：`music`（循环）/ `sound`（一次性）/ `voice`（语音系统管）/ `audio`（可多文件同时播，不支持 queue/stop）。play/queue 语句的参数在 audio 命名空间求值——Python 函数里要写 `"audio.x"` 或 `audio.x`。
- 文件名级角括号属性：`play music "<from 10 to 20 loop 18>track.opus"`（部分播放/循环点）、`"<volume 0.5>track.ogg"`、`"<silence 3.0>"`。

## 3. 文本节奏 tag（text.html）

```renpy
e "第一句{w}等点击{w=1.0}等一秒继续{p}分段并等点击{p=2.0}两秒后自动{nw}显示完自动继续"
e "后面这些字不显示{nw}{done}隐藏内容"
```

节奏类：`{w}`（等点击）、`{w=秒}`、`{p}`（分段等点击）、`{p=秒}`、`{nw}`（显示完自动继续）、`{fast}`（其前文字瞬间显示，配 `{nw}` 做打字机续行）、`{done}`（其后不显示且不入 history）、`{clear}`（NVL 清屏）。
格式类：`{b}{i}{u}{s}`、`{color=#f00}`、`{size=+10}`、`{cps=*2}`、`{alpha=*0.5}`、`{font=x.ttf}`、`{space=30}`、`{vspace=30}`、`{image=heart.png}`、`{k=-.5}`、`{a=jump:label}文字{/a}`。
转义：`{{` → `{`；`[[` → `[`。

## 4. 转场（transitions.html）

内置：`dissolve`（0.5s 溶解）、`fade`（黑场淡入淡出）、`pixellate`（马赛克）、`move`（位置平滑移动）、`moveinright/left/top/bottom`（移入）、`moveoutright/...`（移出）、`ease` 与 `easeinright/...`/`easeoutright/...`（余弦缓动版 move 系）、`zoomin/zoomout/zoominout`、`hpunch/vpunch`（水平/垂直震动 0.25s）、`blinds`（百叶窗 1s）、`squares`（方块）、
`wipeleft/right/up/down`（擦除）、`slideleft/...`（新场景滑入）、`slideawayleft/...`（旧场景滑走）、`pushright/...`（推镜）、`irisin/irisout`（光圈）。

参数化类：

```renpy
define slow_dissolve = Dissolve(2.0)
define flashbulb = Fade(0.1, 0.0, 0.5, color="#fff")   # 闪光灯
define blackout = Fade(0.5, 1.0, 0.5)                  # 黑场停留 1s
define wipe_down = CropMove(1.0, "wipedown")
define push_left = PushMove(1.0, "pushleft")
define iris = ImageDissolve("iris.png", 1.0)           # 灰度图控制溶解
with slow_dissolve
```

- 字典转场（分层）：`define dis = { "master" : Dissolve(1.0) }`——with 立即返回，转场与对话并行。
- move/ease 系只能用于 with，不能放 ATL 或 ComposeTransition。
- 自动转场钩子：`define _scene_show_hide_transition = Dissolve(0.25)` 可让连续 scene/show/hide（"演出块"）之后自动插**一次**转场（经 statement_callbacks 注册，非逐语句各转一次）[SDK:common/00sshtransition_ren.py:47-75]。⚠️ 8.5.3 沙盒实测：该值设为 Dissolve 后官方测试框架 `run Start()` 崩溃（JumpOutException 链路），已回退 None——生产启用前必须补一轮带转场的 testcase 回归。
实测原文如下（逐字抄自 C2 跳变点盘点记录 `c2-raw.md` L40-L42）：

  ```text
  - c2_transitions.rpy 曾把 `_scene_show_hide_transition` 设为 `Dissolve(0.25)` 实测：**开启后 test 框架 `run Start()` 崩溃**（JumpOutException 链路，证据见当轮崩栈）。
  - 已回退为 None 并保留注释模板交付（c2_transitions.rpy 内注释：开启方式一行 + 冲突警告）。
  - 推论：自动转场机制本身可用（statement_callbacks 激活），但在官方测试网下需评估兼容性；生产启用前应补一轮带转场的用例回归。
  ```

### config.* 全局转场族（16 个跳变点，逐一实测生效）

除逐条 `with` 手动转场外，引擎在 16 个固定跳变点读 config 全局转场（默认 None=直切）。改编长篇时在 00shared.rpy 一处钉死，避免各跳变点手感不一：

| 配置点 | 触发时机 |
|---|---|
| `config.enter_transition` | 进入游戏（start） |
| `config.exit_transition` | 退出游戏/回主菜单 |
| `config.game_main_transition` | 主菜单→游戏 |
| `config.say_attribute_transition` | say 换立绘属性（属性真变化才触发） |
| `config.intra_transition` | 游戏内 context 切换（call screen 等） |
| `config.end_game_transition` | 结局/return 结束回主菜单 |
| `config.after_load_transition` | 读档完成 |
| `config.end_splash_transition` | splash→主菜单 |
| `config.window_show_transition` / `config.window_hide_transition` | `window show/hide` 未显式给转场时的默认值 |
| `config.adv_nvl_transition` / `config.nvl_adv_transition` | ADV↔NVL 切换时 NVL 窗显示/隐藏 |
| `config.enter_replay_transition` / `config.exit_replay_transition` | 进入/退出回放 |
| `config.enter_yesno_transition` / `config.exit_yesno_transition` | 确认框出现/消失 |

出处 [DOC:config.html][SDK:renpy/common/00gamemenu.rpy:42,45,48,56][SDK:renpy/common/00start.rpy:37,41,125-126,291][SDK:renpy/common/000window.rpy:27-28,69,106][SDK:renpy/common/00nvl_mode.rpy:579,587-590][SDK:renpy/common/00action_other.rpy:475-476,505-511][SDK:renpy/common/00layout.rpy:461-462,469-470,499-500][SDK:renpy/character.py:1365-1385][SDK:renpy/config.py:410,486][SDK:renpy/main.py:600]。另有旧布局兼容点 `config.main_game_transition`（主菜单→游戏菜单）[SDK:renpy/common/00gamemenu.rpy:52]，⚠️ config.html 未收录，可选不钉。

**统一转场配方**（全部跳变点钉同一 Dissolve，00shared.rpy 已钉前 5 处，可直接续抄）：

```renpy
define config.enter_transition = Dissolve(0.5)          # ─┐
define config.exit_transition = Dissolve(0.5)           #  │
define config.game_main_transition = Dissolve(0.5)      #  │ 已钉（00shared.rpy:62-66）
define config.say_attribute_transition = Dissolve(0.5)  #  │
define config.intra_transition = Dissolve(0.5)          # ─┘
define config.end_game_transition = Dissolve(0.5)       # 建议增钉 ↓
define config.after_load_transition = Dissolve(0.5)
define config.end_splash_transition = Dissolve(0.5)
define config.enter_replay_transition = Dissolve(0.5)
define config.exit_replay_transition = Dissolve(0.5)
define config.window_show_transition = Dissolve(0.5)
define config.window_hide_transition = Dissolve(0.5)
define config.enter_yesno_transition = Dissolve(0.5)
define config.exit_yesno_transition = Dissolve(0.5)
# adv_nvl / nvl_adv 按是否用 NVL 决定；main_game_transition 旧布局可选
```

16 个配置点 8.5.3 沙盒逐一快照均为 Partial（非 None 即处于可跳变状态），可逐一由 config 覆写 [沙盒实测:（未公开的内部台账）]。

### with / renpy.transition() / with None 三分语义（排队/清队/立即消费）

```renpy
$ renpy.transition(Dissolve(0.5))   # 排队：设置下一次交互用的转场（之后 get_transition() 非 None）
with None                           # 清队：显式声明"这里不要转场"，清掉已排队的
with Dissolve(0.5)                  # 立即消费：当场执行转场，不排队
```

三者语义 8.5.3 实测分明，C1-e 读数原文如下（逐字抄自 C1 六项实证记录 `c1-verdicts-raw.md` L53-L57）：

```text
- 实测（log:184-186）：
  1. `renpy.transition(Dissolve, always=True)` 后 get_transition() 非 None = True → **renpy.transition 是"排队"语义**（设置下一次交互用的转场）
  2. `with None` 后 get_transition() = None → **with None 清空排队转场**（官方语义：显式声明"这里不要转场"）
  3. `with_statement(Dissolve, always=True)` 返回 True，执行后 get_transition()=None → **with 语句立即消费转场（不排队）**
- 裁定：✅ 三者语义分明：renpy.transition 排队 / with None 清队 / with 立即消费。
```

用 `renpy.transition` 排了队又反悔，记得 `with None` 清掉。

### 转场机制层（附录 B 下沉 · 13 条）

上面的参数化类只给了最常用的几个；以下是官方转场层的完整能力面（逐条带一手锚点）：

- `MultipleTransition(list, time_warp=None, **properties)` —— 把若干子转场按 False=旧场景 / True=新场景 / 数字=秒 串成一条（奇数列表），可做「切场景时插一帧自家 logo」（官方源码内即有该示例）。[SDK:renpy/display/transition.py:102-206]、[DOC:transitions.html]
- `Fade(out, hold, in_, old_widget=, new_widget=, widget=, color=, **alpha)` —— Fade 不只是黑场：`old_widget`/`new_widget` 能在转场期间用**界面件**替换新旧场景（做「过场时把 HUD 一起淡掉/淡进」）。[SDK:renpy/display/transition.py:212-264]、[DOC:transitions.html]
- `Dissolve` 的隐藏参数与三个引擎开关 `config.dissolve_shrinks` / `config.dissolve_force_alpha` / `config.mipmap_dissolves` —— 强制纯 alpha 混合（避免 WebGL/移动端变暗）、允许溶解期间缩小贴图省显存、溶解走 mipmap（远景溶解不糊）。[SDK:renpy/display/transition.py:339-432]、[SDK:renpy/config.py:1165]
- `ImageDissolve(image, time, ramplen=8, ramptype="normal", reverse=, alpha=, time_warp=, mipmap=)` —— 用灰度/彩色图当遮罩做**任意形状**溶解（iris、雨刷、碎片、渐变擦除）；GL 端把红通道当 alpha。[SDK:renpy/display/transition.py:435-556]、[DOC:transitions.html]
- `AlphaDissolve(old, new, time, control=, reverse=, mipmap=)` —— `control` 可以是**动起来的 ATL displayable** → 「扫描线走过的溶解」这类活转场。[SDK:renpy/display/transition.py:651-757]、[DOC:transitions.html]
- `CropMove` 的 14 种内置 mode + `startcrop`/`startpos`/`endcrop`/`endpos`/`topnew` —— wipe/slide/slideaway 四向与 irisin/irisout 全是这一个类；再传自定义 crop 就是任意矩形推拉转场。[SDK:renpy/display/transition.py:759-948]、[DOC:transitions.html]
- `define.move_transitions(prefix, delay, time_warp=, in_time_warp=, out_time_warp=, old=, layers=, **kwargs)` —— 官方生成 9 个方向转场的工厂**对外开放**：`define move_transitions("glide", 0.8, my_warper)` 立刻得到 `glideinright/left/top/bottom/center` + `glideout*` 全套。
⚠️ 注意第二参是 `delay` 且缓动分 in/out（旧版工厂仅在 `00compat.rpy:286-293` 的 `if version <= (6, 13, 12)` 兼容块内重绑定）。[SDK:renpy/common/00definitions.rpy:112,315,320,321]、[SDK:renpy/common/00compat.rpy:301-308]、[DOC:transitions.html]
- `transform Swing(delay=1.0, vertical=False, reverse=False, background=, flatten=True, new_widget=, old_widget=)` —— 3D 翻面（「翻牌」）转场，**零 GLSL 零插件**，社区普遍以为要第三方；靠 `perspective True` + `RotateMatrix` + `Transform(child, mesh=flatten)` 实现。⚠️ 低配/移动 GL 上的表现未实测。
[SDK:renpy/common/00definitions.rpy:370-399]（做 3D 运镜读 §10）
- `blinds` / `squares` 的真身 = `ImageDissolve(Tile("blindstile.png"), 1.0, 8)` 与 `…(Tile("squarestile.png"), 1.0, 256)` —— 自定义「条纹/格子」遮罩只需换图 + `Tile()`；同时证明 `im.Tile` 在转场里的用法（两张贴图官方自带）。[SDK:renpy/common/00definitions.rpy:367,368]
- `vpunch` / `hpunch` 其实是 `Move((0,10),(0,-10),.10, bounce=True, repeat=True, delay=.275)` —— 震屏不必是转场：同样的 bounce/repeat/delay 可搬到 ATL 或 `Move` 单对象上（只抖立绘不抖背景）。[SDK:renpy/common/00definitions.rpy:363,364]
- `zoomin` / `zoomout` / `zoominout` 官方自标 **Legacy**（注释原文 "nowadays best done with ATL"）—— 官方口径：新项目别再写 zoom 转场，改 ATL `zoom`/`size` + warper。[SDK:renpy/common/00definitions.rpy:356]
- ⚠️ `SubTransition(rect, trans, old_widget=, new_widget=, **properties)` —— 把转场只应用到屏幕的**一个矩形区域**（首参是 `rect`，**不是 layer**）；docstring 原文 "Applies a transition to a subset of the screen. Not documented."，且 `defaultstore.py:219` 确认它是公开名。
[SDK:renpy/display/transition.py:1160]、[SDK:renpy/defaultstore.py:220]
- `MoveInterpolate` / `RevolveInOut` / `MoveIn` / `MoveOut` / `MoveFactory` / 新式 `MoveTransition(enter=, leave=, time_warp=, enter_time_warp=, leave_time_warp=, layers=)` —— 转场层的**进与出可用不同缓动**；`MoveInterpolate` 让两个位置间插值而非瞬移；`RevolveInOut` 带旋转进出。
[SDK:renpy/display/movetransition.py:60,78,88,98,123,127,351,457]、[DOC:trans_trans_python.html]

## 5. Character 与对话（dialogue.html）

```renpy
define e = Character("艾琳", who_color="#c8ffc8", image="eileen")
define nvl_e = Character("艾琳", kind=nvl)
define p = Character("player_name", dynamic=True)     # 名字每行动态求值
```

常用参数：`who_color/what_color`、`who_prefix/who_suffix`、`what_prefix/what_suffix`、`image`（关联立绘 tag）、`voice_tag`、`dynamic`、`condition`、`interact`、`advance`、`callback`、`ctc/ctc_pause/ctc_timedpause/ctc_position`、`kind`（模板继承）、`screen`、`who_/what_/window_` 前缀样式（如 `window_background="frame.png"`）。

**对话行内切表情**（需 `image=` 参数）：

```renpy
e happy "开心地说。"        # 等价自动 show eileen happy
e -happy "去掉属性。"
e @ vhappy "仅本行临时表情。"
e happy @ vhappy "永久+临时组合。"
```

`extend`：接上一角色继续说（内部拼 `{fast}` 保持已显状态）：

```renpy
e "有事要告诉你。{nw}"
show eileen surprised
extend " 其实我早就知道了！"
```

## 6. menu / label / call（menus.html / label.html）

```renpy
menu ch03_choice:                      # menu 可带 label，等价前置 label
    "去哪里？"                          # caption（say 语句与菜单同显）

    "教室" if met_teacher:             # 条件选项；全不满足则跳过 menu
        jump classroom
    "操场":
        $ visited_field = True
        jump field

default menuset = set()
menu:
    set menuset                        # 只显示未选过的选项
    "去图书馆":
        pass
```

`label name(参数):` 可带参数；`call label_name` 进入，`return` 回到调用点；`call label_name from _call_x` 便于回溯存档。

`config.label_callbacks` 运行时分支埋点（回调签名 `(labelname, last_abnormal)`）——统计"玩家实际走了哪些分支"、testcase 覆盖验证的官方挂点：

```renpy
init python:
    def _branch_probe(labelname, abnormal):
        store.branch_log.append((labelname, abnormal))   # 回调内禁交互、禁抛异常
    if _branch_probe not in config.label_callbacks:      # 防重复注册
        config.label_callbacks.append(_branch_probe)
```

- `abnormal=True`：jump / call / 新 context 进入；`False`：上一 label 顺序落穿（源码定义 [SDK:renpy/execution.py:294-303]，触发点 [SDK:renpy/ast.py:1188-1189]）。
- 8.5.3 沙盒实测：jump 到达、call 到达 → True；顺序落穿 → False，两路径用例 PASS。实测原文如下（逐字抄自 C3 探针记录 `c3-raw.md` L23-L28）：

  ```text
  [C3] label_callback 到达: label=c_cb_entry      abnormal=True  (jump/call/新context)
  [C3] label_callback 到达: label=c_cb_jump_target abnormal=True  (jump/call/新context)
  [C3] label_callback 到达: label=c_cb_call_target abnormal=True  (jump/call/新context)
  [C3] label_callback 到达: label=c_cb_ft_entry   abnormal=True  (jump/call/新context)
  [C3] label_callback 到达: label=c_cb_ft_a       abnormal=True  (jump/call/新context)
  [C3] label_callback 到达: label=c_cb_ft_b       abnormal=False (顺序落穿)
  ```

  官方测试框架自身就用它记录到达过的 label [SDK:renpy/test/testexecution.py:192-193]。
- 限制：menu 选项块首句 abnormal=False（除非选项内首句是 jump）；CDS 触发受 `config.cds_label_callbacks` 开关影响（默认 True）[SDK:renpy/ast.py:2305-2307][SDK:renpy/config.py:1583]。

## 7. ATL 常用 pattern（transforms.html）

```renpy
transform slide_in(duration=0.5):      # 参数化 transform
    xalign 0.0
    easein duration xalign 0.5

transform breathe:                     # 呼吸循环
    alpha 1.0 zoom 1.0
    parallel:
        linear 1.6 yalign 0.0
        linear 1.6 yalign 0.02
        repeat
    parallel:
        linear 1.6 alpha 1.0
        linear 1.6 alpha 0.92
        repeat

transform shake:                       # 震动（配合 hpunch 思路的 AT 版）
    linear 0.05 xoffset -8
    linear 0.05 xoffset 8
    linear 0.05 xoffset -4
    linear 0.05 xoffset 0

show eileen happy at slide_in(0.8)
show logo base:                        # show 内联 ATL
    alpha 0.0
    linear 0.5 alpha 1.0
```

- warper：`linear / pause / ease / easein / easeout` + Penner 系（`easein_cubic`、`easeout_elastic`…；注意命名与 easings.net 相反：`easein_` = easeOut）。
- ⚠️ **没有 `easeinout` 这个 warper**（8.5.3 实测：`easeinout 1.0 xalign 0.5` 报 `ATL statement contains two expressions in a row`——写错的 warper 名不被当未知关键字，而是被解析成两个连续表达式）。in-out 平滑用 `ease`（余弦 in-out），或 Penner 系的 `ease_<族>`（`ease_quad`/`ease_cubic`/`ease_back`…）；有效名以 `@renpy.atl_warper` 注册表为准（全 33 个见本节末条）。
[SDK:renpy/common/000atl.rpy:40-223]、[SDK:renpy/atl.py:51]、[SDK:renpy/atl.py:2367-2371]
- 插值目标值可为**负字面量**：`ease 1.0 yoffset -12` 8.5.3 实测合法、不需括号（曾被误传「负值必须加括号」，实测裸负值与 `(-12)` 均通过 lint）；仅当值是含二元运算/属性访问的复杂表达式（如 `-(a+b)`）才建议加括号求稳。
- `pause 秒`（数字可省略 pause 关键字）、`time 秒`（同块内严格递增）、`repeat [次数]`（须为块内最后一条）、`block:`、`parallel:`（不同块操作不同属性）、`choice [权重]:`、`contains`、`on show/hide/replace/replaced:`、`function(trans, st, at)`（返回下次调用秒数或 None）。
- transform 用作 displayable：`show x at t`、`add t`、`At(d, t)`；柯里化 `define shorter = slide_in(duration=0.3)`。
- **repeat 陷阱（8.5.3 实测）**：有时长的 repeat（`breathe`/`shake`）只作用于显示层，不阻塞脚本语句推进，可放心做待机动画；**零时长 repeat 触发引擎内建防护**——`linear 0.0 xalign 0.5` + `repeat` 会在渲染帧抛 `Exception: ATL appears to be in an infinite loop.`（[SDK:renpy/atl.py:1098]，崩栈直接定位 ATL 源）
[沙盒实测:（未公开的内部台账）][沙盒实测:（未公开的内部台账）]。震动/跳动类循环保证块内每条 clip 有时长，别写 0.0。

### warper 与运动/动画/合成 displayable（附录 B 下沉 · 14 条）

ATL 之上还有一层官方运动/动画 displayable 与 warper 生成器，写「非标准曲线运动 / 循环动画 / 遮罩合成 / 动态背景」时优先用它，别手搭：

- `renpy.atl_warper` 装饰器 + 内置 warper 全量 **33 个**（000atl.rpy 的 31 个 `@renpy.atl_warper def` + atl.py 的 `pause`/`instant`）—— `@renpy.atl_warper def heartbeat(t): …` 之后 ATL/转场里就能写 `heartbeat 0.6 xalign 0.5`；角色呼吸、心悸、醉步这类非标准曲线不必自写 function。
[SDK:renpy/common/000atl.rpy:40-223]、[SDK:renpy/atl.py:51,54,64,72]
- ATL `warp <python函数> <时长> …` 子句与 **`warper_expr=`** 传参 —— 把 warper 当变量注入 ATL 块，写「参数化 ATL」（同一套动作模板换不同曲线复用）。[DOC:transforms.html]
- `SplineMotion(points, time, child=None, anchors=(0.5,0.5), repeat, bounce, anim_timebase, style, time_warp, **properties)` + `_SplineInterpolator`（直线/二次/三次贝塞尔）—— 用**关键点列表**让立绘/道具沿曲线走位（抛物线跳、弧线滑入），支持锚点与 bounce。⚠️ 117 页文档仅有名称索引，并无专页（已入官方 `common/`，社区贡献者 Aenakume）。
[SDK:renpy/common/00splines.rpy:5-127]、[DOC:reserved.html]
- `class Interpolate(object)` + `__init__(self, start, end)`（由 `Motion` 包装，另经 `motion.py:729` 别名到 `renpy.display.layout.Interpolate`）—— ATL 之外的轻量补间原语，对任意数值属性做插值。⚠️ **不是 `(begin, end, time, child, round)` 那套签名**（臆造签名会静默出错，见能力地图附录 H 黑名单）。[SDK:renpy/display/motion.py:207,216,276,332,781]
- `Revolver`（绕锚点旋转动画）与其**公开包装函数 `Revolve(start, end, time, child, around=(0.5,0.5), cor=(0.5,0.5), pos=None, **properties)`** + `Zoom`/`FactorZoom`/`SizeZoom`/`RotoZoom` —— 转盘/旋转门/缩放推镜可直接 `add Revolver(…)`，不必手写 ATL；`SizeZoom` 与 `FactorZoom` 区分按尺寸/按因子。
⚠️ 原调研曾误判 `Revolve`「已不是公开名」——实测 `motion.py:406` 有函数且 `defaultstore.py:195` 明确绑定为公开名。[SDK:renpy/display/motion.py:344,406,438,584,600,615,634]、[SDK:renpy/defaultstore.py:196]
- ⚠️ `Filmstrip(image, framesize, gridsize, delay, frames=None, loop=True, **properties)` —— 用**一张大图**当序列帧动画（角色眨眼/火焰/水波，美术只给一张 sprite sheet 即可）。117 页文档零命中。[SDK:renpy/display/anim.py:595]
- `Blink(on=, set=, off=, rise=)` 四段闪烁 —— 比 `blink` style 属性更可控（不同亮/灭时长、可加淡入段），做霓虹灯/警示/老式终端光标。[SDK:renpy/display/anim.py:465-518]、[DOC:style_properties.html]
- `Animation(*args)` / `SMAnimation` / `TransitionAnimation` —— displayable 列表 → 时间线动画，后者在帧间插子转场：「若干静态图 + 帧间用 dissolve」一行搞定，是 `animation` 语句的底层。[SDK:renpy/display/anim.py:128,347,358]
- 官方成品演出配方 `transform screamer(child, screamee, wait_time=2, flash_time=.1)` —— 官方自己写的「隐藏对象突然放大贴上屏幕 + 白闪」配方，含参数与用法，可直接用。[DOC:transforms.html]
- 冷门但官方的 transform property 组：`maxsize`（加载即降采样，**省内存头号开关**）、`additive`（叠加/自发光）、`blur`（mipmap LOD 高斯模糊）、`nearest`（关线性过滤，像素风）、`radius`/`angle`/`around`（**极坐标**环绕，不用算三角）、`xpan`（视差平移）、`fps`（逐 displayable 帧率节流）、`show_cancels_hide`、`point_to`。
[DOC:std-transform-property-index.html]、[DOC:transform_properties.html]（⚠️ `blur` 的实际观感与开销未实测）
- ⚠️ `Particles(...)` 通用粒子 displayable + 三种分布函数 `linear`:41 / `gaussian`:46 / `arcsine`:54 + `SpriteCache`:69 —— 一行出雨/雪/火星/灰尘（比 `SpriteManager` 更高层，无需自己写 update 回调）。注意两点：官方 docstring 自标 "using the **old API**"；且类继承 `NoRollback`，回滚语义要自己处理。
[SDK:renpy/display/particle.py:420,41,46,54,69]、[DOC:sprites.html]
- `Movie` 的三张王牌：`side_mask`/`mask`/`mask_channel` 遮罩合成（人像抠在视频上）、`config.single_movie_channel`（config.py:1256） / `config.auto_movie_channel`（config.py:832）多路同时播、
  **2x 超采样自动找 `xxx_2x` 文件**（`find_oversampled_filename`，video.py:310）；另有 `start_image`/`image`/`play_callback`/`channel="movie"` —— 动态背景的官方正解，高低配自动选源。
[SDK:renpy/display/video.py:388-391,310,341,572,623,677,679]、[SDK:renpy/common/00mixers.rpy:56]、[DOC:movie.html]（⚠️ 多路视频在 Web 端的限制未实测）
- `Movie` 的 **`group=`**（与 `renpy.music` 通道组联动，一起暂停/停止）+ `movie_stop`/`movie_start`/`movie_start_fullscreen` + `config.main_menu_stop_channels` —— 回主菜单是否停 MV 音轨可控；全屏 MV 一条 API。[SDK:renpy/display/video.py:50,61,85]、[SDK:renpy/common/00start.rpy:76]
- `MouseDisplayable` —— 把当前鼠标指针/其周围画面作为一个 displayable，用于检视器、录屏、「把手也画进画面」的 meta 演出；官方还允许 cursor 为 `None`。[SDK:renpy/common/00mousedisplayable.rpy:24]、[DOC:mouse.html]

## 8. pause / camera / window（other.html / 3dstage.html）

```renpy
pause 2.0                  # 停 2 秒（pause 无参=等点击）
pause                      # 等点击
$ renpy.pause(2.0)         # Python 等价（hard=False 可被点击打断）
camera:                    # 3D 镜头（7.4+；会重置 master 层 ATL，注意与 show ... at 冲突）
    z -0.5
window show dissolve       # 显示/隐藏对话框窗口
window hide dissolve
```

## 9. layeredimage（分层立绘 · When 属性组合）

把一张立绘拆成「底 + 服装 + 表情 + 配饰」多层、用属性名切换组合，替代「每个差分存一张图」——四个变量（表情/服装/发型/情绪）组合爆炸时尤其省。§1 的图像属性（`show eileen happy`）在 layeredimage 下升级为「属性→层」的声明式组合（官方 `layeredimage` 语句，Python 等价物 `LayeredImage()`）。

决定「何时露哪层」的是属性布尔表达式（官方示例形状）：

```renpy
When(WhenNot("angry"), WhenOr("smile", "blush"))     # 不生气且(笑或脸红)时才露该层
```

- **属性布尔表达式全家**（正是 L2 layeredimage 空缺的官方答案）：
`When`:141 / `WhenOr`:160 / `WhenAnd`:178 / `WhenNot`:196 / `WhenAttribute`:213 + `Layer`:233 / `Attribute`:310 / `Condition`:396 / `ConditionGroup`:460 / `Always`:496 / `LayeredImage`:540 / `LayeredImageProxy`:1442 + `image_format` 模板化命名（`format_function`:50）+ 官方 lint 集成（`lint_layeredimage`:1391）。
⚠️ **`When` 家族四个名字 117 页文档零命中**（只有 `image_format` 在 layeredimage.html 有据）——签名以源码为准，别按文档臆造。[SDK:renpy/common/00layeredimage_ren.py:50,140,159,177,195,212,232,309,395,482,518,562,1482,1534]、[DOC:layeredimage.html]
- 补演出前先建立绘属性白名单校验（`show` 的属性逐个对照 layeredimage 定义），别等官方 lint 的 `is not an image` 兜底（太晚）——见 SKILL.md「演出密度标尺」。

## 10. 3D Stage（camera 分层运镜 · TransformMatrix · depth）

7.4+ 的 3D 舞台：镜头可挂在任意层上做推拉、旋转、景深、展示台运镜。§8 的 `camera:` 语句是入口（默认作用于 master 层，`camera 层名:` 指定其他层），这里是完整口径：

```renpy
camera:                    # 镜头看向 -Z 轴；z 越大越远（画面变小）
    z 1.5
    perspective True       # 打开深度，立绘前后遮挡/景深渲染才生效
define config.perspective = (100, z, 100000)   # 近/中/远三元组，默认近裁剪面 100 z-units
```

- `Camera()` displayable（可作为 `show`/`add` 对象的**独立** 3D 镜头，不只 `camera:` 语句）+ `renpy.set_physical_size()` —— 角色展示台/转盘/相机抖动的官方三件套（`camera:` 语句已常见，`Camera()` 作为对象则少人知）。[SDK:renpy/display/transform.py:35]、[SDK:renpy/exports/displayexports.py:1133]、[DOC:3dstage.html]、[DOC:other.html]
- **`perspective`** 描述近/远裁剪：默认距离由 `config.perspective = (100, z, 100000)` 定，style 属性 `perspective` 可逐 displayable 覆写；比近裁剪面（默认 100 z-units）更近的会被裁掉。`Swing` 翻牌转场（§4）正是靠 `perspective True` + `RotateMatrix` 实现。[DOC:3dstage.html]
- **`TransformMatrix` 与内置子类**（`OffsetMatrix`/`RotateMatrix`/`ScaleMatrix`）：搭 `matrixtransform` 属性做 ATL 可插值的平滑 3D 姿态变化。矩阵类主条在能力地图附录 D，本节只标它是 3D 运镜的官方工具。[SDK:renpy/common/00matrixtransform.rpy:28,68,73,78]、[DOC:3dstage.html]

## 11. Live2D Cubism

把 Live2D Cubism 模型当 displayable 挂进演出，支持动作淡入、表情、别名。**前置（务必先判断）**：Live2D 非开箱即用，需先在 SDK 目录下载并安装 Cubism SDK for Native（启动器里 "Install Live2D Cubism SDK for Native"），支持 Cubism 3/4/5 格式。**缺失时 `Live2D()` 会让整个项目加载失败**，所以要先 `if renpy.has_live2d():` 分支、回退静态立绘。

```renpy
image hiyori = Live2D("Resources/Hiyori", base=.6, aliases={"idle": "m01"})   # 官方文档示例：目录名自动追加 .model3.json
show hiyori happy m01          # 动作/表情名走属性式（自动转小写）
```

- `Live2D(filename, zoom=None, top=0.0, base=1.0, height=1.0, loop=False, aliases=None, fade=None, motions=None, expression=None, nonexclusive=None, used_nonexclusive=None, seamless=None, sustain=False, attribute_function=None, attribute_filter=None, update_function=None, default_fade=1.0, old_beziers=None, deduplication_key=None, pose=None, **properties)` —— 官方 displayable（类 `Live2D`:873、`Live2DExpression`:443）。
  `aliases` 把动作/表情名映射到别名；`nonexclusive` 列出可叠加的非互斥表情（默认表情互斥、一次一个）；`fade`/`default_fade` 控动作淡入淡出（`_live2d_fade` 全局开关在 defaultstore）。
  ⚠️ **live2d.html 页签名写 `alias={}`、与源码 `aliases=None` 不一致——以源码 [SDK:renpy/gl2/live2d.py:946-969] 为准**。[SDK:renpy/gl2/live2d.py:873,443]、[SDK:renpy/defaultstore.py:185]、[DOC:live2d.html]
- 8.6.0 Live2D 变化（只列入口）：新增 `used_nonexclusive`、`old_beziers`、`deduplication_key`、`pose` 参数；`pose` 由 `config.live2d_pose`（默认 True）控制、旧 Bezier 走 `config.live2d_old_beziers`（默认 False）、mask clipping 走 `config.live2d_mask_clipping`（默认 True）；Cubism 5.3 blend modes/offscreen 见 [DOC:changelog.html]。
- 缩放两套互斥参数：`zoom` 直接给倍率（给了就忽略其余）；否则用 `top`/`base`/`height`——把 top..base 这段映射到屏幕高度 fraction（`height`），图太大就降 `height`。[DOC:live2d.html]
- 动作名/表情名取自 .model3.json，强制小写后可当 `show` 的属性用；`still` 停所有动作、无表情属性回到默认表情；非互斥表情持续到位取反（`show hiyori -smile`）。[DOC:live2d.html]

## 12. Drag 与 DragGroup（拖拽）

官方拖放原语，做换装/卡牌/物品栏/拼图。**是 displayable + screen 语句，不是剧本语句**——纯玩法层，需配合 screen 与回调写。落点（drop target）用 `droppable=True`/`draggable=False` 的 `Drag` 表达，⚠️ **8.5.3 无 `dropzone` screen 语句**（全 SDK 零命中，别按旧记忆写 `dropzone`）。

```renpy
screen cards:
    draggroup:                         # 拖放只在同组内生效、raise 只在组内
        drag:                          # 落点（屋子）：不可拖、可被 drop
            drag_name "odd_house"
            xpos 200 ypos 380          # ⚠️ drag 定位置用 xpos/ypos（或 pos (x,y)），不吃 x/y 简写
            child Solid("#3a2020", xsize=260, ysize=200)
            draggable False
            dropped on_drop            # 回调收 (被拖列表) 或 (落点, 被拖列表)，返回非 None 即结束交互
        drag:
            drag_name "card_1"
            xpos 240 ypos 200
            child Solid("#2a2f36", xsize=90, ysize=90)
            dragged on_move            # 拖起/拖动/落下/点击各有独立回调
```

（完整可跑样例见仓库 `sandbox/renpy-lab/game/ba_screen_minigame.rpy`，8.5.3 实测 lint 零错误。）

- `Drag(d=None, drag_name=None, draggable=True, droppable=True, drag_raise=True, dragging=, dragged=, dropped=, drag_handle=(0,0,1,1), drag_joined=…, clicked=, hovered=, unhovered=, mouse_drop=False, **properties)` —— 即可拖物、亦可当落点（`droppable=True`）；
回调 `activated/dragging/dragged/dropped/clicked/alternate` 收拖放事件，返回值非 None 即结束本次交互；`mouse_drop=True` 时落在光标下第一个可接收物。[SDK:renpy/display/dragdrop.py:62]、[SDK:renpy/defaultstore.py:177]、[DOC:drag_drop.html]
- `DragGroup(*children, **properties)`（`min_overlap` 定最小重叠像素才允许 drop）—— 拖放只在同组内、raise 只在组内；`Drag` 首建即入默认组，一个 `Drag` 只能属一个组（入新组即离旧组）。[SDK:renpy/display/dragdrop.py:1005]、[SDK:renpy/sl2/sldisplayables.py:491,514]、[DOC:drag_drop.html]
- 变换不要直接施加在 `Drag` 上，要施加在其 child；新 `Drag` 位置无法从组确定时用标准布局算一次左上角，之后布局属性被忽略（改位置要重设或用同名 `drag_name` 复用旧位）。[DOC:drag_drop.html]

## 13. assets_map 契约表与多词图像名声明（自 SKILL.md 第 3 步下沉）

> 触发条件：写第 3 步 `assets_map.md` 契约表；或第 4 步 `show`/`scene` 遇多词图像名（`bg dock night`、`eileen happy`）报 `is not an image` 时。
> 适用范围：Ren'Py 8.x（Python 3）目标版本；本仓 `assets_map.md` 契约与 `game/assets.rpy` 声明文件约定（由 [renpy-assets](../../renpy-assets/SKILL.md) 技能生成）。
> 失效条件：官方自动定义规则变更（如启用 `config.automatic_images`、`game/images/` 递归扫描口径改动），或本仓 assets_map 契约改版时。 ｜ 复核到期：绑 SDK 8.6.2 ｜ 180 天。

### 13.1 契约表模板（原 SKILL.md 第 3 步 L30-L46 逐字切片）

```markdown
# assets_map
## backgrounds
| 引用名 | 文件(game/下) | 状态 |
|---|---|---|
| bg school day | images/bg/school_day.webp | ok |
| bg dock night | images/bg/dock_night.png | MISSING |
## sprites
| 引用名 | tag | 文件(game/下) | 状态 |
|---|---|---|---|
| eileen happy | eileen | images/char/eileen/happy.png | ok |
## audio
| 引用名 | 通道 | 文件(game/下) | 状态 |
|---|---|---|---|
| theme_school | music | audio/theme_school.ogg | ok |
| door_slam | sound | audio/sfx/door_slam.wav | MISSING |
```

### 13.2 多词图像名 `image` 声明示例（原 SKILL.md 第 3 步 L52-L55 逐字切片）

```renpy
image bg dock night = "images/bg/dock_night.png"    # 写 game/ 下完整路径（不依赖 images/ 回退，防 config.image_directories 变更）
image eileen happy = "images/char/eileen/happy.png"
```
