# =====================================================================
# d-a1-prefs.rpy —— D 路 A1 三件套之③：把开关暴露到"偏好界面"
#                    并做存档往返实测（读档后状态是否保持）
#
# 方法来源（只吸纳做法，代码全部从零写）：
#   _分析/A--tofurocks四包动态背景实现拆解.md  做法 3（把动效开关挂进偏好设置）
#   _分析/E--reddit-wiki两篇提炼.md            A11（persistent 存偏好，不存 per-save 状态）
#
# ---------------------------------------------------------------------
# ★ 收拢轮（2026-09-11）改变了这个文件的主张，先写在这里：
#   收拢前："偏好项就该注入引擎的 Preferences 页"，所以本文件往
#     config.preferences["prefs_left"] 里 append 了一个自定义 render() 对象，
#     并顺手把 style.prefs_slider / style.prefs_volume_slider 的 ymaximum 夹住。
#   收拢后：这两处都是**全局**写操作（前者改官方页内容、后者改官方样式族），
#     全部删掉；替代方案是本文件底部那个自建的 screen d_a1_prefs()——
#     一页只做这一件事的局部偏好页，控件形态一样、写的还是同一个 persistent，
#     但它只在 d_a1_demo 的语境里存在，退出即没。
#   为什么不能改成"运行期把控件注回官方偏好页"：官方偏好页本身是
#     _layout/classic_preferences_common.rpym 这个模块的产物，而
#     exports/scriptexports.py:87-88 明写 renpy.load_module 只能在 init 期用
#     （"Module loading is only allowed in init code."）⇒ 那一页在运行期造不出来，
#     没有页面可注入。详细逐条与代价见 d-a1-menu.rpy 末尾"收拢记录"。
#   被否掉但**必须留下知识**的两条实测结论（这是本仓真金白银挖出来的，删了可惜）：
#     1) config.preferences 是个 RevertableDict，官方渲染循环
#        （_layout/classic_preferences_common.rpym:62-74 _prefs_screen_run）只要求
#        列表里的项有 render()，不要求类型 ⇒ 项目方确实能往官方偏好页加自定义控件；
#        代价就是那一页从此是"全工程共享"的。
#     2) 无 gui.rpy、也没装主题的沙盒里 classic 偏好页纵向会失控：横条不自带厚度
#        （renpy/display/behavior.py:2447 给多高画多高，:2363 的 xyminimums 只往上抬），
#        竖排盒子给每个孩子的是"本列剩余全部高度"（renpy/display/layout.py:1157-1159），
#        唯一的刹车片是 style.x/ymaximum（同文件 1379-1381 的注释），正常项目里这道
#        夹子是主题给的（renpy/common/00themes.rpy:262  style.slider.ymaximum = 24）。
#        实测症状：Text Speed / Auto-Forward / Music Volume 三根 bar 的下边缘全部
#        正好等于 600，排在后面的引擎自带项与自定义项被顶出渲染区、连 focus 表都
#        进不去（点击选择器只能干等到超时）。而且 style.prefs_volume_slider 是
#        Style(style.prefs_slider) 构造时拷贝出来的，事后改父样式不往下传，
#        两个必须各夹一次。
#        ⇒ 收拢后本泳道不再需要知道这件事（不碰那两个样式），但知识留给后面
#          真要在本沙盒开 classic 偏好页的队。
#
# ★ 为什么这个开关放 persistent 而不是普通 default：
#   见本文件底部的 d_a1_roundtrip —— 实测数据写在 d_a1_rt_lines 里，
#   自检屏与 testcase 都会把它摊开（结论：persistent 不进存档文件，
#   因而跨存读、跨退出启动都保持；per-save 状态才该用 default）。
# =====================================================================

# 用于存档往返实测的四类变量（口径与本仓 c5_savegame.rpy 一致，但实现与判据我自己重写）
define d_a1_rt_defined_untouched = u"define-never-touched"
define d_a1_rt_defined_reassigned = u"define-init"
define d_a1_rt_box = {u"mode": u"init"}
default d_a1_rt_default_var = u"default-init"
default d_a1_rt_box_reassigned = {u"mode": u"init"}

# 往返实测的读数（default 列表：它本身也会被记进存档，正好是个附赠观察项）
default d_a1_rt_lines = []

init -50 python:

    # 直读存档文件里的完整根集合用（renpy.get_save_data 会把键过滤成只剩
    # store.* 前缀，看不清非 store 命名空间的根，见下面 ★★★ persistent 那段）。
    import renpy.loadsave as d_a1_loadsave

    def d_a1_motion_on():
        """开关的唯一读数口：读 persistent，并把 None 当“开”。

        ★★ 这里先前写的是“先看 renpy.session 影子、再看 persistent”，理由是
        “实测证明 in-process renpy.load() 会按字段把 persistent 拨回存档那一刻的
        值”。那个结论后来被三组对照实验推翻了（都打在 d_a1c 的日志里）：
          1) AFTER LOAD persistent.d_a1_disc = 'post-save' —— 这个字段是在更早的
             交互里写好、存档之后才改成 post-save 的，读档回来它还是 post-save
             ⇒ persistent 根本没有被按字段回退。
          2) STAGE1|enter 每个 testcase 打印两遍 ⇒ 读档会把“当前这个交互里的语句”
             重跑一遍；先前看到的那些 False，是重跑的阶段1 又自己写了一次。
          3) CARRIER-R session='stage3-session' ⇒ renpy.session 同样不被回退（这跟
             __init__.py:199-200 给它的定义一致："A dict that persists through utter
             restarts"）；而 store 里的普通变量确实被回退（对照：阶段3 改过、
             重放时被闸门跳过的那些值，读档回来都变回了存档那一刻的样子）。
        ⇒ 影子和为它写的那套优先级是在治一个不存在的病，删掉：真相源只留
          persistent 一处，少一个会各自跑偏的副本。“拨了开关 -> 存档 -> 读档 ->
          开关还在”这件事引擎本来就成立，不需要项目侧补偿。

        仍然留着这个函数（而不是在屏上直写 persistent.d_a1_menu_motion）的原因只
        有一个：default 语句落地前那个属性可能是 None，这里统一把 None 当“开”，
        免得 init 期读到 None 走成静态分支、画面黑一帧。"""
        v = getattr(persistent, u"d_a1_menu_motion", None)
        if v is None:
            return True
        return bool(v)

    def d_a1_rt_flag(v=None):
        """进程内阶段旗标：值挂在函数对象自己的 __dict__ 上。
        ★ 它现在只当**探针**用，不再当控制流闸门（控制流交给磁盘闸门文件，
        见 label d_a1_roundtrip 上方那段 ★★★）。原因：先前把它当过重放识别
        旗标，结果 d_a1c 跑成死循环 —— 而函数 __dict__ 在读档时到底会不会被
        还原，正是那次事故里没分清的一环。所以现在改成可测的形式：
          第一遍：块顶读到 0 -> 置 1 -> 存档 -> 置 7
          重放那遍块顶再读一次：读到 7 = __dict__ 不进存档（活值留着）
                              读到 1 = __dict__ 被还原成存档当时的值
        读数落在 "PASS = ..." 那一行里。
        ★ 实测答案是 0，两个假设都不对：既不是活值（7）、也不是存档那一刻的值（1），
        而是回到刚建出来的样子（0）⇒ 读档把 store 里的这个名字换绑成了另一个函数
        对象。真正让旧版死循环的原因见 label d_a1_roundtrip 上方那 ★★★ 段（重跑）。"""
        if v is not None:
            d_a1_rt_flag.__dict__[u"v"] = v
        return d_a1_rt_flag.__dict__.get(u"v", 0)

    def d_a1_set_motion(v):
        """写开关。两个入口都走这里：演示页那个勾选框、局部偏好页那个勾选框。
        只写 persistent 一处 —— 见 d_a1_motion_on 上方★★那三条实测：读档不会把
        persistent 字段回退掉，所以不需要影子，也不需要 after_load 补偿。"""
        persistent.d_a1_menu_motion = bool(v)
        return None

    def d_a1_toggle_motion():
        """勾选框的动入口：翻一次开关。
        演示页与局部偏好页那两侧共用 d_a1_set_motion，绝不在两处各写各的：读数口只有
        d_a1_motion_on() 一个，写入口也必须只有一条路，否则两处状态会各自跑偏。"""
        d_a1_set_motion(not d_a1_motion_on())
        return None

    # ★ 先前这里有一个 d_a1_after_load_motion()，挂在 config.after_load_callbacks 上，
    #   想把开关“按回”用户刚点的值。它被实测删掉了，两条理由：
    #     1) 没有病可治：persistent 不会被读档回退（AFTER LOAD persistent.d_a1_disc
    #        = 'post-save' 那行）；
    #     2) 就算有病它也治不了：after_load 回调跑得比重跑早（日志里
    #        AFTERLOAD-CB|... 先出现，STAGE1|enter 后出现）。
    #   不给读者留一段“看起来在修一个不存在的问题”的代码，比留着显摆努力更有用。

    def d_a1_safe(s):
        """屏上文本安全化：读数里有 repr(dict) 出来的大括号，Ren'Py 的 text 会把
        花括号当标签语法，所以一律换成圆括号（存档取证内容不受影响，只是屏上显示）。"""
        return s.replace(u"{", u"(").replace(u"}", u")")

    def d_a1_rt_note(s):
        """把一条读数收进列表，并**当场**抄一份进 runtime log。
        为什么要当场抄：d_a1_rt_lines 是个 default 列表，它会被记进存档 ⇒
        "IN SAVE ..." 这几条是在 renpy.save() 之后才追加的，不在存档里 ⇒
        读档回来会被存档里的旧值冲掉（这本身就是任务书那条坑的一条证据，
        所以列表里仍然照常追加，只是不再指望它替我保管证据）。
        日志行带 RTNOTE| 前缀，跟屏上列表逐条对得上。"""
        d_a1_rt_lines.append(s)
        try:
            d_a1_log(u"RTNOTE|" + s)
        except Exception:
            pass
        return None

    def d_a1_rt_clear():
        """清空读数，让重复按同一个按钮也能得到干净结果。"""
        del d_a1_rt_lines[:]
        d_a1_rt_flag(0)
        return None

    def d_a1_rt_line(i):
        """屏上按行取读数；越界给空串，免得自检屏本身把游戏点崩。"""
        if i < len(d_a1_rt_lines):
            return d_a1_rt_lines[i]
        return u"(not run yet)"

    def d_a1_rt_count():
        return len(d_a1_rt_lines)

    def d_a1_rt_diag(tag=u""):
        """把当前回退日志的可回退性探出来。
        为什么探这个：renpy.load() 在 loadsave.py:638 走 log.unfreeze()，
        而 rollback.py:1092 开头就是
            if not self.can_rollback(0, True):
                if not renpy.config.load_failed_label:
                    raise Exception("Could not load the game. Perhaps the script changed ...")
        can_rollback(rollback.py:873-892) 在 checkpoints=0 时只看一件事：
        逐条扫 self.log，要求某条 rb.context.current 过 renpy.game.script.has_label()。
        而 has_label(script.py:1221-1234) 拿它去 namemap 里查 —— 所以 current
        得是个**标签名字串**（execution.py:760 的 Context.start(label) 与
        goto_label(:474-480) 才会把它置成字符串；正常跑节点时 execution.py:623
        置的是 node.name）。把这张表打出来，就能知道失败到底卡在“日志里没有
        带标签的那一条”，而不是别的。"""
        try:
            lg = renpy.game.log.log
            d_a1_log(u"RTLOG|{}|len={!r}|enabled={!r}|length={!r}|can_rollback={!r}".format(
                tag, len(lg), renpy.config.rollback_enabled,
                renpy.config.rollback_length, renpy.game.log.can_rollback(0, True)))
            for i, rb in enumerate(lg):
                try:
                    cur = rb.context.current
                except Exception as e:
                    cur = u"<exc {!r}>".format(e)
                d_a1_log(u"RTLOG|{}|{:02d}|hard={!r}|has_label={!r}|current={!r}".format(
                    tag, i, rb.hard_checkpoint, renpy.game.script.has_label(cur), cur))
        except Exception as e:
            d_a1_log(u"RTLOG|{}|EXC={!r}".format(tag, e))
        return None

    # -----------------------------------------------------------------
    # 收拢前这里有一个 class D_A1_CheckPref（往引擎 classic 偏好页注入的自定义偏好项，
    # 只要求有 render()）与它的实例 d_a1_pref_motion，2026-09-11 收拢轮整段删除。
    # 为什么删、为什么不能改成运行期注入、以及两条被否掉但仍有价值的实测结论，
    # 都在文件头。替代物是这个文件底部的 screen d_a1_prefs()。
    # 顺带把那个方括号坑的结论带走（legacy ui.text 里的文本会过 interpolate，
    # 想字面输出 [X] 必须写 "[[X]"；而 screen 版的 text 把 [X] 放在插值结果里就不会
    # 被二次扫描——收拢后只剩 screen 版，这个坑自动不存在了）。
    # -----------------------------------------------------------------


init 5 python:

    # 只读取证：这个 init 块**一个字节都不写**（收拢前它写了两行
    # style.prefs_*.ymaximum 与一次 config.preferences[...].append）。
    # 留着它只为在开机日志里留一条正面读数：本泳道在 init 期没有安装任何东西。
    # ★ 为什么读数全走 d_a1_safe_read：没有 classic 偏好页时 config.preferences
    #   这个属性根本不存在（由 _layout/classic_preferences_common.rpym 的 init 建），
    #   裸读会把这个 init 块变成一次启动崩溃；而"它不存在"恰恰就是收拢后
    #   想要被机器看到的那个事实，所以用异常类名把它打出来，而不是用默认值掩盖。
    d_a1_log(u"INIT5-SCOPE|motion_on={!r}|persistent={!r}|main_menu_n={}|prefs_left={}|layout_provided={}|mm_root.bg={}|gm_root.bg={}".format(
        d_a1_motion_on(),
        d_a1_safe_read(lambda: getattr(persistent, u"d_a1_menu_motion", u"<none>")),
        d_a1_safe_read(lambda: len(config.main_menu)),
        d_a1_safe_read(lambda: repr([getattr(x, u"name", type(x).__name__)
                                     for x in config.preferences.get(u"prefs_left", [])])),
        d_a1_safe_read(lambda: repr(sorted(renpy.store.layout.provided))),
        d_a1_safe_read(lambda: d_a1_bg_id(style.mm_root.background)),
        d_a1_safe_read(lambda: d_a1_bg_id(style.gm_root.background))))


# =====================================================================
# 局部偏好页（收拢轮新增，取代"往引擎 Preferences 页注入"那一手）
#   它一页只做一件事：把本泳道的两个偏好项摆在**自己**的屏里。
#   为什么这样不算把功能做少：开关仍然在"偏好设置"这个位置上（只是页是我自己的），
#   写的仍是 persistent.d_a1_menu_motion，背景屏仍是同一个 if/else，
#   所以用户拿到的是同一个功能，区别只是它不再要求全工程先有一张引擎偏好页。
#   尺寸全部写在我自己的控件上（xsize/ysize/xpadding），所以不需要再去夹
#   style.prefs_slider 一族——那两行是收拢前的副作用 5。
#   ★ 按钮文案的选词严格：testcase 的 click 选择器是按 alt 文本做"忽略大小写的
#     子串"匹配、取最短命中（renpy/test/testfocus.py:30-48），所以三个 dim 按钮
#     各自带一个独一无二且互不包含的词（minus / plus / reset）；而“取最短”这一条
#     也意味着屏上不能同时存在两个文案完全相同的可聚焦点（下面★那条就是这件事）。
#   ★ 本页的勾选框故意用短文案（use d_a1_motion_check(False)）：本页是 call screen
#     叠在演示主页之上的，两页的勾选框同时存在，而主页那条带长后缀；只有本页
#     严格更短，"取最短命中"才会稳定指到本页那个框（详见 d-a1-menu.rpy 里
#     d_a1_motion_check 上方★那段）。状态改由下面那行普通 text 显示。
# =====================================================================
screen d_a1_prefs():
    tag d_a1_prf
    zorder 7

    frame:
        background "#050a12e6"
        xpos int(d_a1_W * 0.20)
        ypos int(d_a1_H * 0.12)
        xsize int(d_a1_W * 0.60)
        xpadding int(d_a1_W * 0.026)
        ypadding int(d_a1_H * 0.020)

        has vbox
        spacing int(d_a1_H * 0.012)

        text u"D-A1  LOCAL PREFERENCES PAGE" size d_a1_f_title color "#eef3fb"
        text u"a screen owned by d-a1-*  -  NOT injected into the engine preferences page" size d_a1_f_small color "#93a9c6"
        text u"no config.preferences entry, no style.prefs_slider change, no layout.defaults()" size d_a1_f_small color "#7f93ad"

        null height int(d_a1_H * 0.006)

        use d_a1_motion_check(False)

        text u"backdrop motion = [d_a1_motion_word()]   persistent.d_a1_menu_motion" size d_a1_f_small color "#93a9c6"

        null height int(d_a1_H * 0.004)

        text u"backdrop dim = [d_a1_dim_word()]   (store default d_a1_backdrop_dim, reset to 0.00 on exit)" size d_a1_f_small color "#93a9c6"

        hbox:
            spacing int(d_a1_W * 0.012)

            # ★ 文案为什么不是 "Backdrop dim minus" 那种长名字：hbox 不会换行，
            #   三个长名字的自然宽加起来超过 frame 内宽（实测 frame 右边在 x=640，
            #   而第三个按钮的文字一直顶到 x=682），三个框会被挤成 1/2/3 行高
            #   （FOCUS 日志里 w=227/h=27、w=153/h=54、w=104/h=81 就是这个形状）。
            #   换成 "Dim xxx" 后自然宽降到 ~110px，一行放得下。
            #   click 选择器仍然安全：testfocus 是“包含匹配 + 取最短”，
            #   minus / plus / reset 三个词互不包含，且屏上只有这三个按钮含它们。
            textbutton u"Dim minus" xalign 0.0:
                action Function(d_a1_dim_step, -0.2)

            textbutton u"Dim plus" xalign 0.0:
                action Function(d_a1_dim_step, 0.2)

            textbutton u"Dim reset" xalign 0.0:
                action Function(d_a1_dim_reset)

        null height int(d_a1_H * 0.006)
        text u"the dim overlay lives on my own backdrop screen, so it needs no global style at all" size d_a1_f_small color "#7f93ad"

        textbutton u"Back to demo page" xalign 0.0:
            action Return(True)


# =====================================================================
# 往返实测结果屏
# =====================================================================
screen d_a1_rt_result():
    tag d_a1_rt

    frame:
        background "#050a12e6"
        xpos int(d_a1_W * 0.16)
        ypos int(d_a1_H * 0.10)
        xsize int(d_a1_W * 0.68)
        xpadding int(d_a1_W * 0.024)
        ypadding int(d_a1_H * 0.018)

        has vbox
        spacing int(d_a1_H * 0.007)

        text u"SAVE / LOAD ROUND-TRIP  (slot: d_a1-rt)" size d_a1_f_body color "#eef3fb"
        null height int(d_a1_H * 0.005)

        for d_a1_i in range(0, d_a1_rt_count()):
            text "[d_a1_rt_line(d_a1_i)]" size d_a1_f_small color "#93a9c6"

        null height int(d_a1_H * 0.005)
        textbutton u"Close" xalign 0.0:
            action Return(True)


# =====================================================================
# 存档往返实测
#   问题：任务书里"define 声明的变量与对象字段修改不进存档，只有 default 与顶层赋值进"
#   到底在 8.5.3 成立到什么程度？以及 persistent 在存读里是什么行为？
#   做法：造四类改动 -> 存档 -> **把存档文件里真正记录的 store 字典读出来**
#        （renpy.get_save_data：exports/__init__.py 已导出，"without actually changing
#         the game state"，比 load 往返硬得多）-> 把值改回初始 -> 读档 -> 报终值。
# =====================================================================
label d_a1_roundtrip:

    # ---- 阶段 1：制造改动 ----
    # ★ 这一行日志是为了钉死一个机制：读档会把“当前这个交互里的语句”重跑
    #   一遍。一个 testcase 里它应该打印两次（第一遍 + 重放那遍）。
    $ d_a1_log(u"STAGE1|enter|persistent=" + repr(getattr(persistent, u"d_a1_menu_motion", u"<none>")))
    $ d_a1_rt_clear()
    $ d_a1_rt_defined_reassigned = u"define-reassigned"
    $ d_a1_rt_default_var = u"default-changed"
    $ d_a1_rt_box[u"mode"] = u"field-edit"
    $ d_a1_rt_box_reassigned = {u"mode": u"whole-reassign"}
    # ★ 走真实用户那条写入口（d_a1_set_motion），而不是裸写 persistent：
    #   产品上用户点的是这条路，测的就应该是这条路（而且只有这里会写的那个
    #   值，才会被下面那遍重跑重新写一遍 —— 这正是“读档后开关为何还是旧值”
    #   的唯一真实原因）。
    $ d_a1_set_motion(False)

    # ---- 阶段2：存档 + 直接读存档内容 + 读档 ----
    #   ★★★ 本仓实测纠偏（推翻本文件先前写在 d_a1_rt_flag 上方的假设）：
    #   原先以为函数对象的 __dict__ "既不在 store 里、也不在存档里"，拿它
    #   当"重放识别旗标"。那一版 d_a1c 跑成了死循环（300s 不退出，日志里
    #   RTLOG 刷到 97KB，已手动 Stop-Process）：
    #     第一遍：flag 0->1 -> save -> load
    #     重放这一遍 flag()!=2 => 又走 PRE-save 分支 => 又 save => 又 load
    #   当时没分清是“flag 被还原”还是“另有原因”。所以这一版不再拿它当控制流，
    #   改用磁盘上的闸门文件作重放信号：它不是 store 变量、不是函数属性、
    #   也不在存档里，load 还原不了它，所以第一遍看不到、重放那一定看得到。
    #   位置选在 renpy.config.savedir 下：跑批驱动本来就会为这几个 suite
    #   重建一个 tmp 目录的 savedir，新一轮跑批从"没有闸门"开始，可复现。
    #   同时把旗标降级成一个探针（0/1/7 三档），让"函数 __dict__ 进不进存档"
    #   这个悬案由实测给出答案，而不是由我的注释断言。
    #   ★★★ 悬案已由实测给出答案（本轮）：真正的原因不是"函数属性被还原"，
    #   而是**读档会把当前交互里的语句重跑一遍**：日志里 STAGE1|enter 每轮出现两次，
    #   重放那遍 d_a1_rt_clear() 又把列表清空了（所以 AFTER LOAD 的 rt_lines 里没有
    #   任何 "IN SAVE ..." 行），而旧版那个“存档前置 1、存档后置 2”的旗标正好被
    #   重跑重置回可再次存档的样子 ⇒ 死循环。磁盘上的闸门文件不在任何可被重跑
    #   /可被回退的地方，所以它能当控制流。
    python:
        d_a1_rt_gate = renpy.os.path.join(renpy.config.savedir, u"d_a1-rt-gate.flag")
        d_a1_rt_replay = renpy.os.path.exists(d_a1_rt_gate)
        d_a1_rt_state = u"REPLAY" if d_a1_rt_replay else u"FIRST"
        # 块顶先读一次旗标（顺带把"函数 __dict__ 进不进存档"这个问题量出来）
        d_a1_rt_note(u"PASS = {}  rt_flag@top={!r}".format(
            d_a1_rt_state, d_a1_rt_flag()))
        d_a1_rt_flag(1)

        if not d_a1_rt_replay:
            d_a1_rt_diag(u"pre-load")
            renpy.save(u"d_a1-rt", extra_info=u"d-a1 roundtrip")

            sd = renpy.get_save_data(u"d_a1-rt") or {}
            d_a1_rt_note(u"IN SAVE  default_var = " + d_a1_safe(repr(sd.get(u"d_a1_rt_default_var", u"<absent>"))))
            d_a1_rt_note(u"IN SAVE  defined_reassigned = " + d_a1_safe(repr(sd.get(u"d_a1_rt_defined_reassigned", u"<absent>"))))
            d_a1_rt_note(u"IN SAVE  box(field edit) = " + d_a1_safe(repr(sd.get(u"d_a1_rt_box", u"<absent>"))))
            d_a1_rt_note(u"IN SAVE  box_reassigned(whole) = " + d_a1_safe(repr(sd.get(u"d_a1_rt_box_reassigned", u"<absent>"))))
            d_a1_rt_note(u"IN SAVE  defined_untouched = " + d_a1_safe(repr(sd.get(u"d_a1_rt_defined_untouched", u"<absent>"))))
            # ★ persistent 怎么探：上一版写的是 (u"d_a1_menu_motion" in sd)，那是个
            #   坏探子 —— sd 的键是**变量名**，persistent 的属性永远不会成为它的键，
            #   所以那条 "persistent? = False" 无论存档里有没有都印 False，什么也没证明。
            #   正确的探法是看 roots 里有没有 store.persistent 这个**变量**。
            #   （注：get_save_data 只透出 store.* 前缀的根，所以 [] 的意思是
            #    "没有任何名字里带 persistent 的 store 变量进根集合"，不是全宇宙证明。）
            #   ★★★ 而下面这一手（不走 get_save_data，直接拿 loadsave.loads()
            #   看全量根键）把本文件上一版写在这里的断言推翻了：
            #     上一版说：“磁盘上已是 True，AFTER LOAD 仍读到 False ⇒ False 只
            #     能来自存档文件 ⇒ persistent 确实进了存档，只是藏在 store.* 过滤后面”。
            #   实测：ALL roots n 与 store.* roots n 相等（本轮 73/73），而且两边
            #   的 ~persistent 都是 [] ⇒ persistent 根本不在存档文件里，
            #   “存档自带一份开关快照”这个前提不成立。于是 AFTER LOAD 那个 False
            #   只可能是重跑的阶段1 自己又写了一遍（对照：STAGE1|enter 每轮两遍、
            #   以及下面那行不带歧义的 persistent.d_a1_disc = 'post-save'）。
            pk = [k for k in sd.keys() if u"persistent" in k.lower()]
            d_a1_rt_note(u"IN SAVE  store.* roots n = " + repr(len(sd)))
            d_a1_rt_note(u"IN SAVE  store.* roots ~persistent = " + d_a1_safe(repr(pk)))
            try:
                d_a1_ld, _d_a1_sig = d_a1_loadsave.location.load(u"d_a1-rt")
                d_a1_rts, _d_a1_lg = d_a1_loadsave.loads(d_a1_ld)
                d_a1_allk = sorted(d_a1_rts.keys())
                d_a1_rt_note(u"IN SAVE  ALL roots n = " + repr(len(d_a1_allk)))
                d_a1_hit = [k for k in d_a1_allk if u"persistent" in k.lower()]
                d_a1_rt_note(u"IN SAVE  ALL roots ~persistent = " + d_a1_safe(repr(d_a1_hit)))
                for d_a1_k in d_a1_hit:
                    d_a1_rt_note(u"IN SAVE  root[" + d_a1_k + u"].d_a1_menu_motion = " + repr(
                        getattr(d_a1_rts[d_a1_k], u"d_a1_menu_motion", u"<no attr>")))
            except Exception as d_a1_e:
                d_a1_rt_note(u"IN SAVE  ROOTS-EXC = " + repr(d_a1_e)[:160])
            if u"store.persistent" in sd:
                sp = sd[u"store.persistent"]
                d_a1_rt_note(u"IN SAVE  store.persistent.d_a1_menu_motion = " + repr(
                    getattr(sp, u"d_a1_menu_motion", u"<no attr>")))
            d_a1_rt_note(u"IN SAVE  rt_lines len = " + repr(len(sd.get(u"d_a1_rt_lines", []))))

            # 存档之后的新值。重放那遍块顶若读到 7，说明函数 __dict__ 不进存档；
            # 若读到 1，说明它被还原成了存档当时的值（两种都不影响这里的控制流，
            # 控制流只看闸门文件 —— 磁盘上的东西 load 动不了）。
            d_a1_rt_flag(7)

            # 把值改回"新会话 init 之后"的样子，好让读档回来的差异看得见（阶段3）
            d_a1_rt_defined_reassigned = u"define-init"
            d_a1_rt_default_var = u"default-init"
            d_a1_rt_box[u"mode"] = u"init"
            d_a1_rt_box_reassigned = {u"mode": u"init"}
            d_a1_set_motion(True)
            d_a1_rt_note(u"AFTER STAGE3 走用户路径把开关拨回 ON: persistent=" + repr(
                getattr(persistent, u"d_a1_menu_motion", u"<no attr>")) +
                u" readout=" + repr(d_a1_motion_on()))
            # ★ 载体探针：开关那个值本身分不清“被回退”还是“被重跑的代码又写了一遍”
            #   （写它的代码正好在会被重跑的那段里），所以另设几个不带歧义的探针：
            #   下面几处全部在存档之后写，读档回来逐个报数。
            #   实测：session / renpy 模块属性 / os.environ 三个都活着（=> 它们不被
            #   读档碰），config 那条根本写不进去（'not a known configuration
            #   variable'，config 只接受已登记的字段），而 __init__.py:199-200 给
            #   renpy.session 的定义就是 "A dict that persists through utter restarts"。
            renpy.session[u"d_a1_carrier"] = u"stage3-session"
            try:
                config.d_a1_carrier = u"stage3-config"
            except Exception as d_a1_ce:
                d_a1_rt_note(u"CARRIER-W config EXC = " + repr(d_a1_ce)[:100])
            try:
                setattr(renpy, u"d_a1_carrier", u"stage3-renpy-module")
            except Exception as d_a1_ce:
                d_a1_rt_note(u"CARRIER-W renpy EXC = " + repr(d_a1_ce)[:100])
            try:
                renpy.os.environ[u"D_A1_CARRIER"] = u"stage3-env"
            except Exception as d_a1_ce:
                d_a1_rt_note(u"CARRIER-W env EXC = " + repr(d_a1_ce)[:100])
            # ★ 判别字段（与上面四个载体不同：它是在**更早的一次交互**里写好的，
            #   所以阶段1 重跑不会碰它）：存档里它定是 in-earlier-interaction，这里
            #   在存档之后把它改成 post-save，而重放那遍阶段3 被闸门跳过。于是：
            #     AFTER LOAD 读到 in-earlier-interaction ⇒ persistent 真的被按字段回退了
            #     AFTER LOAD 读到 post-save            ⇒ persistent 没被回退，前面那些
            #         False 全部是“阶段1 被重跑了一遍”写回去的（两者对用户的含义不同）
            persistent.d_a1_disc = u"post-save"
            d_a1_rt_note(u"AFTER STAGE3 persistent.d_a1_disc = " + repr(persistent.d_a1_disc))
            # ★ 再埋一个全新的字段（存档里从来没出现过）：读档后它如果消失，
            #   说明回滚是"整个 Persistent 实例的字段表被快照覆盖"；如果还在，
            #   说明只按字段逐个回退。两者对用户的含义不一样，所以必须量。
            persistent.d_a1_stage3_only = u"stage3-only"
            d_a1_rt_note(u"AFTER STAGE3 埋了新字段 persistent.d_a1_stage3_only = " + repr(
                persistent.d_a1_stage3_only))
            # ★ 把"读档前本进程期望的值"显式写盘。当初写下的二分法推理是：
            #     读到 True  => 读档没动 persistent（磁盘是新会话的真相源）
            #     读到 False => 读档把开关拨回了"存档那一刻"的值
            #   ★★ 第二个分支的推理被实测推翻了（推翻证据就在上面那段与下面那行
            #   persistent.d_a1_disc）：存档里根本没有 persistent，所以 False 不可能
            #   是“从存档回退出来的”，它是重跑的阶段1 自己写的。但**这一步本身
            #   仍然必须做**：不落盘就分不清 False 是从磁盘读回来的还是内存里
            #   被改回去的，而“跨进程重开还在不在”是用户真正关心的那件事
            #   （那条证据在 testsuite d_a1cw / d_a1cr）。
            #   为什么需要显式落盘：renpy.save() 自己会在 loadsave.py:171-172 调一次
            #   renpy.persistent.update()，而 update(persistent.py:429) 的注释写的是
            #   "Loads the persistent data from persistent files that are newer ...
            #    and merges it" —— 它同时做读写，所以不把这一步钉死就没法归因。
            renpy.save_persistent()
            d_a1_rt_note(u"AFTER STAGE3 persistent.d_a1_menu_motion = " + repr(
                getattr(persistent, u"d_a1_menu_motion", u"<no attr>")) +
                u"  (已 save_persistent 落盘，磁盘与内存一致)")
            # ★ 把"对象身份 + 字段变更时刻"也记下来，给 AFTER LOAD 那边做对照：
            #   如果读档后 id 变了，说明不是"同一个对象被改回旧值"，而是名字
            #   被换绑到了另一个 Persistent 实例；_changed 里的时间戳能说出那个
            #   实例是哪个时刻的快照（persistent.py:183-215 find_changes 负责填它）。
            d_a1_rt_note(u"AFTER STAGE3 id(persistent)=" + repr(id(persistent)) +
                u" is game.persistent=" + repr(persistent is renpy.game.persistent) +
                u" _changed=" + repr(getattr(persistent, u"_changed", {}).get(u"d_a1_menu_motion")))

            # 立闸门，再读档（renpy.load 不返回：恢复后会重放本块，那一次闸门已在）
            with open(d_a1_rt_gate, "w") as d_a1_gf:
                d_a1_gf.write(u"armed")

            #   ★ try/except 也是本仓实测：从测试驱动直接 run Jump 进来时，
            #     回退日志里没有"带标签的那一条"，renpy.load 会在
            #     rollback.py:1094 抛 "Could not load the game..."；抛异常不能
            #     把整条 testcase 带走，所以接住它并转跳 verify。
            try:
                renpy.load(u"d_a1-rt")
            except Exception as e:
                d_a1_rt_note(u"LOAD-EXC = " + repr(e)[:200])
                d_a1_rt_diag(u"after-load-fail")
                d_a1_rt_note(u"FALLBACK = 改用跨进程重启取证（testsuite d_a1cw / d_a1cr）")
                d_a1_rt_state = u"LOAD-FAILED"
                try:
                    renpy.os.remove(d_a1_rt_gate)
                except Exception:
                    pass
                renpy.jump(u"d_a1_rt_verify")

        # ---- 重放那一遍：状态已经是"读档恢复后"的样子，直接去报终值 ----
        d_a1_rt_note(u"RESUMED = load restored the store, now verifying")
        renpy.jump(u"d_a1_rt_verify")

    return

label d_a1_rt_verify:

    python:
        # 注意：不做"从进程内阴影抄回列表"这件事。原先那版靠函数 __dict__
        # 当底本（d_a1_rt_restore，已删），而实测证明函数属性在读档这条路上
        # 靠不住（见 d_a1_roundtrip 上方 ★★★ 那段死循环记录）；现在每条读数
        # 在 d_a1_rt_note 里当场就落了日志，不必再抄。
        if d_a1_rt_state == u"LOAD-FAILED":
            # 读档没成，阶段3 已经把值改回初始，这时候再报一遍
            # "AFTER LOAD" 就是假证。只报“未执行”。
            d_a1_rt_note(u"VERIFY SKIPPED = renpy.load raised, see LOAD-EXC above")
        else:
            d_a1_rt_note(u"AFTER LOAD default_var = " + repr(d_a1_rt_default_var) + u"  (expect default-changed)")
            d_a1_rt_note(u"AFTER LOAD defined_reassigned = " + repr(d_a1_rt_defined_reassigned) + u"  (expect define-reassigned)")
            d_a1_rt_note(u"AFTER LOAD box.mode = " + repr(d_a1_rt_box.get(u"mode")) + u"  (expect init => field edit NOT restored)")
            d_a1_rt_note(u"AFTER LOAD box_reassigned.mode = " + repr(d_a1_rt_box_reassigned.get(u"mode")) + u"  (expect whole-reassign)")
            d_a1_rt_note(u"AFTER LOAD persistent.d_a1_menu_motion = " + repr(d_a1_motion_on()) + u"  (读数口=d_a1_motion_on()，它就是读这个字段)")
            # ★ 两个存储各自的读数。这一行当年被我当成“persistent 被按字段回退”
            #   的证据，其实不是：两边都是 False 是因为阶段1 被重跑了一遍、它自己
            #   又写了一次 False（参 STAGE1|enter 每轮两遍）。真正分辨“回退 vs 重跑”
            #   的是下面那行不带歧义的 persistent.d_a1_disc。
            d_a1_rt_note(u"AFTER LOAD shadow(renpy.session) = " + repr(
                renpy.session.get(u"d_a1_menu_motion", u"<none>")) +
                u"  raw(persistent) = " + repr(
                getattr(persistent, u"d_a1_menu_motion", u"<none>")))
            d_a1_rt_note(u"AFTER LOAD id(persistent)=" + repr(id(persistent)) +
                u" is game.persistent=" + repr(persistent is renpy.game.persistent) +
                u" game.persistent.d_a1_menu_motion=" + repr(
                    getattr(renpy.game.persistent, u"d_a1_menu_motion", u"<no attr>")) +
                u" _changed=" + repr(getattr(persistent, u"_changed", {}).get(u"d_a1_menu_motion")))
            d_a1_rt_note(u"AFTER LOAD persistent.d_a1_stage3_only = " + repr(
                getattr(persistent, u"d_a1_stage3_only", u"<gone>")) +
                u"  (实测：还在 —— 但两种回退都没发生，因为存档里根本没有 persistent)")
            # ★ 判别字段读数（阶段1 不碰它，所以这一行不带“重跑”歧义）
            d_a1_rt_note(u"AFTER LOAD persistent.d_a1_disc = " + repr(
                getattr(persistent, u"d_a1_disc", u"<gone>")) +
                u"  (in-earlier-interaction=字段被回退；post-save=没被回退)")
            d_a1_rt_note(u"AFTER LOAD rt_lines len = " + repr(len(d_a1_rt_lines)) + u"  (上方 IN SAVE rt_lines len 就是存档里真正带的条数：save 之后追加的那些都不在里面)")
            # ★ 载体探针读数（与 stage3 那四处写入对照）。实测：三个都活着
            #   ⇒ renpy.session / renpy 模块属性 / 环境变量 都不被读档碰，
            #   真的需要一个“穿过读档但不进存档”的位置时，它们都行。
            def _d_a1_cget(o, k):
                try:
                    return getattr(o, k)
                except Exception:
                    return u"<raise>"
            d_a1_rt_note(u"CARRIER-R session=" + repr(renpy.session.get(u"d_a1_carrier", u"<gone>")) +
                u" config=" + repr(_d_a1_cget(config, u"d_a1_carrier")) +
                u" renpy-module=" + repr(_d_a1_cget(renpy, u"d_a1_carrier")) +
                u" env=" + repr(renpy.os.environ.get(u"D_A1_CARRIER", u"<gone>")))
        # 不管哪条路，收尾都把开关拨回“开”，不拿不确定值给后面的走查
        d_a1_set_motion(True)
        try:
            renpy.os.remove(d_a1_rt_gate)
        except Exception:
            pass

    lab_sys "d_a1 roundtrip done"

    # testcase 里没人点 Close，所以自动跑的时候不弹这张屏（读数已经落日志了）
    if not renpy.is_in_test():
        call screen d_a1_rt_result

    return
