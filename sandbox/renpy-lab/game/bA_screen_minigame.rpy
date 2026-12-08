# =====================================================================
# ba_screen_minigame.rpy —— B1-1 路径 A：Screen Language + call screen
#
# 内容：记忆翻牌（纯点选）+ drag/draggroup 配对变体，各自含无人值守
#       自动演示模式（auto=True 时 timer 自动推进，用于交互可达性验证）。
#
# 判据（minigame-capability-facts.md §2）：不需要逐帧动画或连续输入。
# 仪式固化（facts §7.1/§7.2，31 号报告 §6.4）：
#   进入前  renpy.block_rollback() + renpy.free_memory()
#   随机数  一律 renpy.random（与回滚协作）
#   数据    全部 default 进 store、纯数据可 pickle、整体重新赋值触发变更检测
#   收场    call screen 由引擎自动 checkpoint；出口处 block_rollback + checkpoint()
# 素材：Solid()/Text() 现场生成，零外部文件（契约 §五）。
# =====================================================================

# ---- 玩法数据：全部 default 进 store（31 号 §6.1：default 才进存档）----
default b_mem_board = []        # 8 个元素，每个是 pair_id 0..3，renpy.random 洗牌
default b_mem_flipped = []      # 当前翻开的格子索引（0~2 个）
default b_mem_matched = []      # 已配对成功的格子索引
default b_mem_moves = 0         # 翻牌次数
default b_mem_done = False      # 全部配对完成
default b_drag_placed = []      # drag 变体：已正确归位的数字（str）

init python:

    # ---- 洗牌：renpy.random（facts §7.1：标准 random 回退后重掷不一致）----
    def b_mem_new_board():
        pairs = [0, 0, 1, 1, 2, 2, 3, 3]
        renpy.random.shuffle(pairs)
        return pairs

    def b_mem_flip(i):
        """翻第 i 张。数据全部整体重新赋值（31 号 §6.1 规范）。"""
        # 手上已有两张不匹配的：先盖上
        if len(store.b_mem_flipped) >= 2:
            store.b_mem_flipped = []
        if (store.b_mem_done or i in store.b_mem_matched
                or i in store.b_mem_flipped):
            return
        store.b_mem_flipped = store.b_mem_flipped + [i]
        store.b_mem_moves = store.b_mem_moves + 1
        if len(store.b_mem_flipped) == 2:
            a, c = store.b_mem_flipped
            if store.b_mem_board[a] == store.b_mem_board[c]:
                store.b_mem_matched = sorted(store.b_mem_matched + [a, c])
                store.b_mem_flipped = []
                if len(store.b_mem_matched) == 8:
                    store.b_mem_done = True
                    renpy.notify("全部配对完成！")
            else:
                renpy.notify("不匹配：这两张会在下次点击时盖上")

    def b_mem_autopilot():
        """无人值守验证：按棋盘数据直接找配对，保证自动走完全程。"""
        if store.b_mem_done:
            return
        if len(store.b_mem_flipped) >= 2:
            store.b_mem_flipped = []
            return
        if len(store.b_mem_flipped) == 1:
            pid = store.b_mem_board[store.b_mem_flipped[0]]
            for j in range(8):
                if (j != store.b_mem_flipped[0]
                        and store.b_mem_board[j] == pid
                        and j not in store.b_mem_matched):
                    b_mem_flip(j)
                    return
        for i in range(8):
            if i not in store.b_mem_matched and i not in store.b_mem_flipped:
                b_mem_flip(i)
                return

    # ---- drag 变体回调 ----
    def b_drag_dropped(drags, dropped):
        """dropped 回调：兼容两种触发方向（挂在被拖块或目标屋上都工作）。
        返回非 None 值即结束交互（drag_drop 语义），作为 call screen 出口。"""
        names = set()
        for d in drags:
            names.add(d.drag_name)
        if dropped is not None:
            names.add(dropped.drag_name)
        num = None
        house = None
        for n in names:
            if n in ("odd_house", "even_house"):
                house = n
            elif n.isdigit():
                num = int(n)
        if num is None or house is None:
            return None
        correct = ((num % 2 == 1 and house == "odd_house")
                   or (num % 2 == 0 and house == "even_house"))
        if correct:
            if str(num) not in store.b_drag_placed:
                store.b_drag_placed = store.b_drag_placed + [str(num)]
                renpy.notify("%d 归位！（%d/4）" % (num, len(store.b_drag_placed)))
            if len(store.b_drag_placed) == 4:
                renpy.notify("全部归位，配对拖放完成")
                return True
        else:
            renpy.notify("%d 放错屋子了" % num)
        return None

    def b_drag_autopilot():
        """无人值守验证：伪 Drag 对象直接喂 dropped 回调，自动归位 1~4。"""
        if len(store.b_drag_placed) >= 4:
            return
        for n in range(1, 5):
            if str(n) not in store.b_drag_placed:
                house = "odd_house" if n % 2 == 1 else "even_house"

                class _PseudoDrag(object):
                    def __init__(self, name):
                        self.drag_name = name

                b_drag_dropped([_PseudoDrag(str(n))], _PseudoDrag(house))
                return

    # ---- init 阶段纯逻辑自测：断言不过 = 启动即炸（能 FAIL 的自检）----
    def b_mem_selftest():
        for _ in range(20):
            bd = b_mem_new_board()
            assert sorted(bd) == [0, 0, 1, 1, 2, 2, 3, 3], "洗牌丢牌: %r" % bd
        # 模拟一局：连续配对应把 matched 填满
        store.b_mem_board = [0, 0, 1, 1, 2, 2, 3, 3]
        store.b_mem_matched = []
        store.b_mem_flipped = []
        store.b_mem_moves = 0
        store.b_mem_done = False
        for pid in range(4):
            i, j = [k for k, v in enumerate(store.b_mem_board) if v == pid]
            b_mem_flip(i)
            b_mem_flip(j)
        assert store.b_mem_done, "顺序配对未走完: %r" % store.b_mem_matched
        assert b_drag_dropped([], None) is None, "空回调应返回 None"

    b_mem_selftest()

# =====================================================================
# 记忆翻牌 screen：数据全在 store，screen 只做视图 + Function 改数据
# =====================================================================
screen b_mem_screen(auto=False):
    modal True

    vbox:
        xalign 0.5
        yalign 0.1
        spacing 10
        text "记忆翻牌：把 4 对数字配成对" size 30 color "#e8e8e8"
        text "已翻 [b_mem_moves] 次" size 20 color "#9aa4b0"

    grid 4 2:
        xalign 0.5
        yalign 0.55
        spacing 12
        for i in range(8):
            if b_mem_done or i in b_mem_matched:
                button:
                    xysize (120, 120)
                    background Solid("#2f5d50")
                    text str(b_mem_board[i]) size 44 color "#e8e8e8" xalign 0.5 yalign 0.5
            elif i in b_mem_flipped:
                button:
                    xysize (120, 120)
                    background Solid("#3a4a66")
                    text str(b_mem_board[i]) size 44 color "#ffd28f" xalign 0.5 yalign 0.5
            else:
                button:
                    xysize (120, 120)
                    background Solid("#2a2f36")
                    action Function(b_mem_flip, i)
                    text "?" size 44 color "#9aa4b0" xalign 0.5 yalign 0.5

    if b_mem_done:
        # 出口：引擎对 call screen 结束自动 checkpoint（facts §7.2）
        timer 0.9 action Return(b_mem_moves)
    elif auto:
        timer 0.35 repeat True action Function(b_mem_autopilot)


label b_path_a_mem(auto=False):
    # ---- 开场仪式（facts §7.1/§7.2）----
    $ renpy.block_rollback()      # 玩家滚轮不能把棋局整体倒回
    $ renpy.free_memory()         # 官方原文：进 minigame 前释放内存
    $ b_mem_board = b_mem_new_board()
    $ b_mem_flipped = []
    $ b_mem_matched = []
    $ b_mem_moves = 0
    $ b_mem_done = False

    call screen b_mem_screen(auto=auto)
    $ b_mem_result = _return

    # ---- 收场仪式：rhythm 样板同款（block_rollback + checkpoint）----
    $ renpy.block_rollback()
    $ renpy.checkpoint()
    if auto:
        "自动演示完成：翻牌 [b_mem_result] 次后全部配对，call screen 正常回传。"
    else:
        "完成！共翻了 [b_mem_result] 次。棋局数据全在 store，读档会回到本局开始。"
    return


# =====================================================================
# drag/draggroup 变体：把 1~4 拖进奇数屋 / 偶数屋
# =====================================================================
screen b_drag_screen(auto=False):
    modal True

    vbox:
        xalign 0.5
        yalign 0.06
        spacing 6
        text "拖放配对：把数字拖进正确的屋子" size 30 color "#e8e8e8"
        text "已归位 [b_drag_placed.__len__()]/4 · 右键=alternate，无 hover 依赖（触屏友好）" size 18 color "#9aa4b0"

    draggroup:

        drag:
            drag_name "odd_house"
            xpos 200 ypos 380
            child Solid("#3a2020", xsize=260, ysize=200)
            draggable False
            dropped b_drag_dropped
            text "奇数屋" size 30 color "#ffd28f" xpos 80 ypos 80

        drag:
            drag_name "even_house"
            xpos 820 ypos 380
            child Solid("#203a2a", xsize=260, ysize=200)
            draggable False
            dropped b_drag_dropped
            text "偶数屋" size 30 color "#8fe8a0" xpos 80 ypos 80

        for i in range(1, 5):
            drag:
                drag_name str(i)
                xpos (240 + i * 160) ypos 200
                child Solid("#2a2f36", xsize=90, ysize=90)
                draggable True
                dragged b_drag_dropped
                dropped b_drag_dropped
                text str(i) size 40 color "#e8e8e8" xalign 0.5 yalign 0.5

    if b_drag_placed.__len__() >= 4:
        timer 0.9 action Return(True)
    elif auto:
        timer 0.5 repeat True action Function(b_drag_autopilot)


label b_path_a_drag(auto=False):
    $ renpy.block_rollback()
    $ renpy.free_memory()
    $ b_drag_placed = []

    call screen b_drag_screen(auto=auto)
    $ b_drag_result = _return

    $ renpy.block_rollback()
    $ renpy.checkpoint()
    "配对拖放完成（返回值 [b_drag_result]）。拖放的实时位置读档会回到 call screen 起点，配对结果存在 store 里。"
    return

