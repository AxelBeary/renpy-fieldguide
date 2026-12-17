# 商业包验证配方速查（screen 侧，来源：24 号报告 U 系配方 + B 队沙盒验证）

> 配方抽象自闭源商业包（只取方法不取内容，来源包逐条标注），经沙盒验证（init 断言 + lint 双层，无人值守可判定）。
> 状态标注：✅=已实证（注明验证层）；❓=需真机/交互的部分，逐条注明卡点；其余未验证配方（U8/U11 等）在提案档，未落本技能。


## 范式 A · register_shader + ATL uniform（U1，SH 手法）

注册（`init -5` 保证先于应用）：

```renpy
init -5 python:
    renpy.register_shader("my.tear", variables="""
        uniform float u_shift;
        uniform sampler2D tex0;
        attribute vec2 a_position;
        varying vec2 v_tex_coord;
    """, vertex_300="...", fragment_300="...")
```

应用（transform 里 `shader "名"` + 逐行 `u_xxx (值)`）：

```renpy
transform tear_tf:
    shader "my.tear"
    u_shift (0.03 if shader_debug else 0.012)   # 调试 uniform 三元式：全局变量一键开
```

- 机制链（源码级）：注册进 shader_part 注册表 [SDK:gl2/gl2shadercache.py:510]；非 private uniform 经 [SDK:gl2/gl2shadercache.py:628-629] → [SDK:display/transform.py:1427-1441] `add_uniform→add_property` 登记为 ATL 合法属性。
- ❓ 推断项（未实测）：跳过 register_shader 直接在 ATL 写 `u_xxx` 应报 unknown property。
- 验证：✅ B2 init 断言 4/4（注册/类型/uniform/ATL 登记）+ lint ATL 编译通过。来源：SH graphics/shaders.rpy 与 scripts/_day_1/script.rpy:203-272（调试三元式手法）。

## 范式 C · register_sl_statement 自定义语句（U2，SH 手法）

```renpy
# 必须独立文件，且 python early 在文件首位
python early:
    renpy.register_sl_statement("virtual_keyboard", children=0)
```

- screen 内裸写 `virtual_keyboard` 一行，当原生语句用。
- **执行体 = 同名 screen**：注册名缺省就是它要 use 的 screen 名（[SDK:sl2/slparser.py:1144-1231]：`screen` 参数缺省=`name`，`parse` 返回 `SLCustomUse(screen=…)`）——注册后必须提供同名 screen 提供内容，这是"注册名 = 同名 screen 的语法糖 use"。
- 未注册就在 screen 里写该名 → 编译报 unknown statement，lint 即拦。
- 验证：✅ B2 lint 零错 + 机制一手确认。来源：SH 01virtual_keyboard.rpy。

## 范式 E · 整屏可替换的系统槽位（来源：他厂闭源 AVG 引擎 IDE 静态取证，只取方法不取形态）

> 一句话：**布局住声明式配置、行为住代码；调用方只引"槽位"，永不引实现**。
> 本范式服务"整套界面换皮而剧本不动"这一档（即书架第 1 步路线表新增的"整屏替换档"）。

**厂商形态（他厂事实，⛔ 不是我方规范条数）**

- 引擎硬编 11 个系统槽位：`internal.system.{loading,title,toolbar,save,load,settings,history,gallery,input,choice,message}`。
  id 由引擎定义，扩展**不能新增、只能"实现"**；`internal.system.*` 是引擎保留命名空间，注册期校验直接拒绝扩展占用。
- 谁实现由工程级绑定决定：`systemBindings[slotId] = "extensionId/uiId"`；调用方只传 slot id，内部转发给 `ctx.ui.show(uiRef, payload)`。
  ⇒ 换一套界面＝改一行绑定，剧本与工具栏一个字都不动。
- 绑定缺失或失效走 `ULTIMATE_FALLBACK` 兜底到默认外壳；每槽带 `required` 标志，**true 八项／false 三项**：
  true 的槽位兜底必须有 UI 响应，false 的可被作者显式置空，置空时 `invoke` 是 no-op（不弹错也不画东西）。
- 扩展侧用 `supportsSlot` 声明自己实现哪个槽位（可给一个或一列）。
- 同族另有 5 个引擎硬编语义动作（Advance／Skip／AutoToggle／HideDialogue／ReplayVoice），物理按键由工程级绑定或引擎默认决定
  ⇒ **动作与槽位分两张表**是这套设计的关键，别把它们并成一张。
- "11"与"5"都是厂商数字。我方对应物的数量由工程自己定，**不得把它当我方规范条数**。

**Ren'Py 等价路线（我方自己给）**

- **槽位＝一层工程级屏名约定**：剧本与工具栏只调用 `vn_save`／`vn_choice`／`vn_message` 这类固定层名，实现体放各自文件；
  换皮＝换实现文件，调用点零改动。层名清单写进工程的界面约定表，别散在剧本里。
- **默认回退**靠引擎既有的同名覆盖序（工程 `screens.rpy` 覆盖 `common/` 默认屏）＋ `use` 引一层。
  覆盖对话屏必须留住 `id "what"`／`"who"`／`"window"`，覆盖输入屏必须留 `id "input"`——缺 id 是**静默失效**（自动前进与 CTC 失灵），见 `references/special-screens.md`。
- **行为仍住代码**：槽位背后的跳转／存档／设置动作走 Action 与 label，不塞进声明式层——
  screen 会被 predict 阶段重复求值，副作用必须放进 Action（书架第 3 步第 3 条）。
- **整屏换一套的开关落点**：走 `gui.variant`／按 variant 空覆盖官方特殊屏那条既有路
  （`techniques/gui--按variant空覆盖官方特殊屏-一份工程同时出手机与桌面界面.md`，只引用不复述）。

**做不到什么（⚠️／❓，落地方必须实测后才准写进工程约定）**

- ⚠️ Ren'Py **没有**"扩展声明实现某槽位"的注册面，也没有厂商那种"绑定失效自动回落"的引擎级兜底：
  同名覆盖是**加载期的文件覆盖**，绑错不会报"未实现"，而是静默用默认屏。
  这条负证据要按四通道 + 阳性对照复跑后再定级，不得凭本卡一句话就下"引擎无此能力"的结论。
- ❓ 一层间接（`call screen vn_save` → `use save_impl`）在 8.5.3 的覆盖顺序，与 `renpy.call_in_new_context` 的解析时机未实测；
  落地首批必须在真实工程跑 `scripts/renpy_check.py` + 官方 lint，并出一次截图判读才算数。
- ⛔ 不得照搬其 JSON／React 形态（那是它的声明式 UI 载体）：我方的声明式层就是 screen language，
  另造一套 JSON 描述屏属净负债——要的是"调用方只引层名"这一条纪律，不是它的文件格式。

状态：厂商侧 ✅ 直读（该 IDE SDK 明文中的槽位表与 `ULTIMATE_FALLBACK`／`systemBindings`／`supportsSlot` 三处逐字核对，槽位 id 与 `required` 分布为本次复算）；
Ren'Py 侧 ⚠️ 由本技能既有覆盖纪律推得，**整屏替换档未实机跑过**。

## 虚拟键盘与事件注入（U3，SH 手法）

grid 键位布局 + `default key_upper` 大小写态 + `SetLocalVariable` 切换；注入用 `pygame.event.post(pygame.event.Event(pygame.TEXTINPUT, up=False, text=字))`，退格/回车排队走 `renpy.display.behavior.queue_event`。来源：SH 01virtual_keyboard.rpy:8-27。
验证：✅代码面（Action 构造层 + screen lint 零错）；❓ 真机点按（TEXTINPUT 进 input 框、Shift 切换需真实输入事件）。

## 界面配方（商业验证过的模式）

### U4 · imagebutton 单选互斥 ✅代码面（互斥手感 ❓ 真机）

```renpy
imagebutton:
    sensitive (not gender_chosen or male_is_selected)           # 未选过、或正选中它才可点
    action [ToggleScreenVariable("male_is_selected"),
            If(male_is_selected, [SetVariable("gender", "undecided")], [SetVariable("gender", "male")])]
    selected male_is_selected          # 选中态高亮
    alt "He him"                       # 无障碍读屏文本
# 确认按钮：sensitive gender_chosen（没选不能确认）；双选版（traits）加计数器 <2 或自身已选
```

`sensitive` 管互斥、`ToggleScreenVariable` 管"再点取消"、`If` 管状态回滚。来源：SH screens.rpy:1593-1740（gender/traits 屏）。

### U5 · 字典驱动图鉴屏 ✅代码面

```renpy
default current = "键0"
screen notes():
    hbox:
        vbox:
            for k in notes_data:
                textbutton k action SetScreenVariable("current", k)
        frame:
            has viewport draggable True mousewheel True
            text notes_data[current]
```

init python 大字典即内容源：键即目录按钮、值即正文，一个 screen 服务全部条目。来源：饲养染的30 DAYS screens.rpy:753-860。

### U6 · 同模板 HUD 屏群 + show/hide 手动生命周期 ✅代码面（dissolve 转场视觉 ❓）

状态即屏名：`show screen day1 with dissolve` →（剧情）→ `hide screen day1` + `show screen day2` 成对切换；状态变体用屏名后缀编码（day13/13P/13A…）。收益：无需变量绑定与 refresh 逻辑；代价：screen 数随状态线性膨胀（商业样本 51 屏同模板）。来源：饲养染 daywindows.rpy 51 屏 + script.rpy:539-1598。

### U7 · 电影黑边屏 ✅代码面（进出场视觉 ❓）

```renpy
init python:
    bar_height = 200          # 参数化
screen black_bars():
    zorder -100               # 压在画面之下
    fixed:
        at top_in             # transform 里 ease bar_time ypos 进场；out 变体做退场
        add Solid("#000000") xsize 1.0 ysize bar_height
```

来源：饲养染 transform.rpy:392-492（top_in/bottom_in/top_out/bottom_out 四 transform + `ease bar_time ypos 0`）。

### U9 · 图鉴双层解锁（seen_image + Gallery）✅代码面 + init 断言

- **引擎层**管"看过即解锁"：`if renpy.seen_image("图名"):` 控格子显隐（未显示过时为 False，可断言）。
- **persistent 层**管"跨周目保留"：`g = Gallery()` + `g.button("名")` / `g.image("路径")` / `g.condition("persistent.X")` + 脚本顶部 `default persistent.X = False`；格子摆 `add g.make_button("名", …)`（未解锁自动显示锁定态）；`g.transition = dissolve`。
- 验证：✅ B2 init 断言（Gallery 链构造 + seen_image 初始 False）；解锁流转 ❓ 真机。来源：饲养染 screens.rpy:613-752。

### U10 · 悬停 tooltip 屏 ✅代码面（悬停行为 ❓ 真机）

```renpy
imagebutton:
    hovered Show("gui_tooltip", my_item=item.name, my_value=item.desc)
    unhovered Hide("gui_tooltip")
```

tooltip 屏内多字段提示用多个 `Text()` 构造器各配字体（第一行普通样式、描述另一字体）。来源：SH screens.rpy:678-720。

### U12 · 延时改值 / 输入封锁 / 确认门 ✅代码面（触发与封锁手感 ❓ 真机）

```renpy
screen timed_variable_change(timed, var, val):      # N 通道延时改值器（同屏可复制多份并发）
    timer timed action SetVariable(var, val)

screen disableclick(time=1.5):                       # 演出期间吞输入
    timer time action Hide("disableclick")           # 自毁
    key "mouseup_1" action NullAction()
    key "K_SPACE" action NullAction()
    key "K_RETURN" action NullAction()
```

内容分级门：敏感入口 `action Confirm("警告文本", Start("目标"))`——Confirm 既当确认框又当门。来源：SH screens.rpy（timed_variable_change ×4、disableclick）+ 饲养染 screens.rpy:835。

## 触屏无 hover → alternate ✅代码面（长按手势 ❓ 真机）

```renpy
textbutton "说明" action NullAction() alternate Notify("长按提示内容")
```

`alternate` 在桌面由右键触发、触屏由长按触发；触屏 variant 的按钮应把 hover 信息迁到 alternate 或 selected 状态。判据：桌面可用右键等价验证 alternate 路径接线（✅ lint 编译过）；触屏长按体验需真机。来源：SH 按钮手法 + B1 实验 8。

## 译文膨胀弹性（多语言 UI）✅ 小样例（视觉效果需人确认）

按钮统一 `xmaximum` 硬箱宽，让长文案换行不撑破布局；长文案降字号分级（如 `text_size 14`）；容器用 `spacing` 而非写死总高。德语膨胀基准 ≈1.17x（调研区既定结论，非本次实测）。来源：B1 实验 7 样例（lint 通过）。

## 玩法界面（背包 / 拖放 / 搜索 / 任务面板 / 地图导航）→ 一律先查技巧卡，别在技能里重写配方

> 这一簇来自 2026-09-22/23 的 lemmasoft Cookbook 与 itch 功能资源调研批蒸馏，**全部只到"源码级 / 正文级"，没跑过引擎**。能力卡在 `<仓库根>\techniques\`（该仓存在时可按卡名检索，换机器先确认；不存在时以本文件下文配方为准）；每条结论带验证状态，用前按"最小对照件"自己验一次。


- `gui--可堆叠背包与商店把玩法编成-item-的-act-字段.md` —— 背包/商店：物品对象带 `act` 字段分派"自用/交易/算钱"，堆叠走"一条一项改数量"，图标格用 `LiveComposite` 合成数量角标
- `gui--打字即过滤搜索-继承InputValue钩set_text做每键重算-匹配前过translate_string让搜索认译名.md` —— 条目多于十几个的界面要"边打字边滤"：子类化 `InputValue` 覆写 `set_text`，**比对前先过 `renpy.translate_string()` ⇒ 按当前语言的译名也能搜到**（多语言项目这条最值钱）
- `minigame--拖放玩法收口三件套-dragged返回非None才结束交互-snap给回弹终点-落位后draggable-False钉死.md` —— 拖放收口三件套：回调返回非空即结束交互并回传值、`snap` 只管视觉终点、落位后置"不可再拖"；含 `drop_allowable` 挡非法落点与"点一下 vs 拖一下"的位移×时长判据
- `minigame--任务系统三层对象-目标计数加阶段链加改写分支指针-别把flag散进剧本.md` —— 任务/目标系统：目标层＋阶段链＋分支指针改写三层，完成检查只从两个入口收敛，别把 flag 散进剧本
- `minigame--点击式导航把房间图写成数据表-懒登记加屏当视图-门控进表不进代码.md` —— 把房间图/地图写成数据表：懒登记 + 屏当视图 + 门控进表；改布局不改编码
- `minigame--网格战术玩法的几何与算法层-一次仿射投影加一张邻接图跑三种查询.md` —— 战棋/大地图几何与算法层：一次仿射投影出三种观感 + 一张邻接图跑射程/寻路/视线三查询；含 zorder 层内排序判据
- `gui--两级指令菜单把条目做成数据-三态进度用-config-文本片段模板驱动.md` —— 两级指令菜单（看/想/说/用/走）：条目做成数据、三态进度用「模块配置文件成对的文本片段」模板驱动；标题里的 config ≠ `renpy.config`
- `gui--内置choice屏是菜单外观与行为的唯一挂载点-换皮与灰显锁定与动态条数都在这一处做.md` —— 菜单/choice 屏换皮：默认挂载点是工程模板屏，灰显锁定与动态条数都在这一处做
- `gui--动画开关三件套-一个persistent开关全局关停动效.md` —— 动效总开关：一个 persistent 开关全局关停转场/震屏/飘字等动效（无障碍与低配两端都要），落法与判定见卡内
- `staging--条件切图的三条静默坑-顺序即优先级-默认不预取-全不中只在开发模式报错.md` —— 条件切图三条静默坑：顺序即优先级、默认不预取、全不中只在开发模式抛错（`conditionswitch_predict_all` 默认 False）
- `staging--美术随状态字典自动换皮-把ConditionSwitch注册成image且必留恒真兜底.md` —— 让美术随状态字典自动换皮：把 `ConditionSwitch` 注册成 image，必留恒真兜底条
- `minigame--二次进入小游戏必须显式复位-default只在新游戏开局生效一次.md` —— 二次进入玩法必须显式复位：`default` 只在新开局生效一次，不会自动回初值
- `minigame--实时玩法必须主动续帧-renpy-默认有变化才重绘.md` —— 实时玩法必须主动续帧 + "每帧固定增量"等于速度正比刷新率（时基要用 `st`）
- `minigame--CDM的self上存Render会在存档与回滚序列化时必炸.md` —— 自定义 displayable 的 `self` 上禁存 `Render`；被禁的是 Render 不是子 displayable（不写 `visit()` 会同时丢图片预测与 `per_interact`）

**为什么放这儿**：这些能力面（可堆叠背包、拖放收口、按译名过滤搜索、任务三层对象、网格几何/寻路/视线）在本技能的 `actions-values.md` / `custom-displayables.md` 里原本零覆盖，而它们的正确做法与引擎默认行为差异很大（例如拖放回调返回非空即结束交互、`snap` 只给视觉终点不管判定、`dict.keys()` 视图在 Py3 不可下标），凭手感写会静默出错。
