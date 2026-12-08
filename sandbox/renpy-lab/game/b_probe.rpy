# =====================================================================
# b_probe.rpy —— B 队实验区间（GUI 界面与引擎增强）
#
# 领地：B 队独占。文件名必须以 b 开头，label 与 screen 名必须以 b_ 开头。
# 契约：（未公开的内部台账） 第五节
# 任务书：（未公开的内部台账）
#
# 主代理只放最小 stub，三路径样例留给 B 队按事实卡 §2 决策树实现。
# 2026-09-09 批：三路径样例已实装 ——
#   ba_screen_minigame.rpy（路径 A：记忆翻牌 + drag 变体）
#   bb_sprite_catch.rpy   （路径 B：SpriteManager 接东西）
#   bc_snake_cdm.rpy      （路径 C：CDM 贪吃蛇 + ui.interact 手动 roll-forward）
#   bd_experiments.rpy    （B1-2/3/4 实证实验区，9 个实验）
# =====================================================================

label b_probe:
    scene lab_bg_grey
    lab_b "B 队实验区间。三条小游戏路径的样例往这里加。"

    menu b_path_menu:

        "路径 A：Screen Language + call screen（回合制/UI 型）":
            call b_path_a from _call_b_path_a

        "路径 B：SpriteManager（多精灵逐帧）":
            call b_path_b from _call_b_path_b

        "路径 C：Creator-Defined Displayable（完整游戏循环）":
            call b_path_c from _call_b_path_c

        "实验区：B1-2/3/4 沙盒实证（存档语义/性能/variant 等）":
            call b_exp_menu from _call_b_exp_menu

        "返回":
            return

# ---------------------------------------------------------------------
# 路径 A：判据（事实卡 §2）= 不需要逐帧动画或连续键盘鼠标输入作为玩法核心
#   玩法含拖放/吸附 -> drag / draggroup（卡牌、拼图、换装、物品栏）
#   只有点击/计时/条 -> button / timer / bar / key
#   需要文本输入     -> input（注意 IME 限制：Linux 上不支持 IME，中日韩基本不可用）
# 交互件清单见事实卡 F-10.1；drag 全参数见 F-10.2
# screen 内变量的值属于被保存的内部状态，但**读档会回到 call screen 语句开始时**
#   -> 棋盘/手牌等玩法数据必须放 store 变量，screen 只做视图 + Action 修改（F-10.3）
# 参考样板：冻结区 repos\LLFs-OSRMGP\（纯 screen language 回合制，另受禁商用条款）
# ---------------------------------------------------------------------
label b_path_a:
    menu b_path_a_menu:

        "A1：记忆翻牌（回合制点选，含 auto 自动演示）":
            call b_path_a_mem from _call_b_path_a_mem

        "A2：拖放变体（drag / draggroup 奇偶屋）":
            call b_path_a_drag from _call_b_path_a_drag

        "返回":
            return
    return

# ---------------------------------------------------------------------
# 路径 B：判据 = 有逐帧，但只是"多精灵各自运动"
#   SpriteManager(update=fn, event=fn, predict=fn)
#   update 每帧回调，**返回"距下次调用的秒数"**（官方 400 粒子示例返回 0.01）
#   event 收 pygame 事件，返回非 None 结束交互
#   Sprite 有 set_child / x / y / zorder / destroy
#   附赠 SnowBlossom（定向飘落粒子）
# 适合：接东西、点触反应、粒子玩法；不适合需要复杂遮挡层次/逐精灵着色
# 参考样板：冻结区 repos\renpy-rhythm\
# ---------------------------------------------------------------------
label b_path_b:
    call b_path_b_catch from _call_b_path_b_catch
    return

# ---------------------------------------------------------------------
# 路径 C：判据 = 完整游戏循环（STG / 音游 / 贪吃蛇）
#   子类化 renpy.Displayable，必须实现：
#     render(width, height, st, at) -> 返回 renpy.Render
#     event(ev, x, y, st)           -> 每个 pygame 事件回调一次，返回非 None 即结束交互
#                                      忽略事件用 raise renpy.IgnoreEvent()
#                                      键匹配用 renpy.map_event(ev, keysym)
#   游戏循环 = render() 内调 renpy.redraw(self, 0) 请求下一帧
#   st（显示时基）/ at（动画时基）以秒计，是唯一可靠时钟
#   Render 能力：blit / place / canvas()（**arc 与 ellipse 未实现**）/ subsurface / zoom
#
# ⚠️ 硬约束（F-30.4）：CDM 对象必须可 pickle——self 上禁止存
#   Render、文件对象、socket、生成器、asyncio 任务、内函数/lambda
#   临时值放 python hide: 或局部变量
#   建议 B 队故意存一个 Render 看它怎么炸，把错误信息记进技巧卡
#
# 事件源：import renpy.pygame as pygame（8.5 起 pygame_sdl2 并入引擎，旧名仍兼容）
# 辅助 API：renpy.load_rgba / renpy.is_pixel_opaque / renpy.end_interaction /
#           per_interact()（参与回滚的对象应在此触发重绘）/ visit()（返回子节点以获得预测加载）
# 参考样板：冻结区 repos\renpy-chess\；官方 <RenPySDK>\tutorial\game\indepth_minigame.rpy（Pong）
# ---------------------------------------------------------------------
label b_path_c:
    menu b_path_c_menu:

        "C1：贪吃蛇（方向键/WASD）":
            call b_path_c_snake(auto=False) from _call_b_path_c_snake_kbd

        "C2：贪吃蛇（自动演示 AI，含手动 roll-forward 验证）":
            call b_path_c_snake(auto=True) from _call_b_path_c_snake_auto

        "返回":
            return
    return

# ---------------------------------------------------------------------
# 三条路径共用的「开场收场仪式」（事实卡 §7.1/§7.2，13 号报告称其为社区标准）
#
# 进入前：
#   $ renpy.block_rollback()          # 或 renpy.suspend_rollback(True/False) 挂起
#                                     # ⚠️ 官方警告 block 对用户不友好，勿全局滥用
# 随机数：一律用 renpy.random（与回滚协作；标准 random 会导致回退后重掷不一致）
# 状态：  放 store 变量（default 声明、纯数据、可 pickle），screen/CDM 只是视图
# 退出：  renpy.checkpoint(result)，**checkpoint 之后不得再有交互**
#
# 自定义 ui.interact() 循环须手动 roll-forward：
#   renpy.roll_forward_info() -> ui.interact(roll_forward=...) -> renpy.checkpoint(rv)
#
# ⚠️ fix_rollback() 与 call screen 配合不佳（官方原文），需要锁选择时直接 block
# ⚠️ 玩家在调整类界面存档要保留改动，用 renpy.retain_after_load()
# ⚠️ 避免"未保存变量与已保存变量引用同一对象"（存读档断别名）
#
# 进小游戏前的性能动作：renpy.free_memory()（官方原文注明对 minigame 有用）
# ---------------------------------------------------------------------
