# =====================================================================
# d-a1-menu.rpy —— D 路 A1 三件套之①：可关的菜单背景动效
#                    （persistent 开关 + 背景处 if/else 二选一）
#                    以及承载它的演示屏与"用户走得到"的进入路径
#
# 任务书：2026-09-10「把 D 路调研出的成品 GUI 动态菜单做法在 8.5.3 沙盒里自己重写实现并跑通」
# 任务书（收拢轮）：2026-09-11「把实现里的 6 处全局副作用收拢作用域，只在进入本泳道
#                    自己的演示页/标签时生效，不再污染共享沙盒里其他泳道的实测环境」
# 方法来源（只吸纳做法，代码全部从零写，未搬运任何一行）：
#   _分析/A--tofurocks四包动态背景实现拆解.md  做法 1/2/3/13（"能关"+ 背景屏挂层）
#   _分析/E--reddit-wiki两篇提炼.md            A11 / 坑（背景别用视频、别挡住按钮）
#
# 本文件不含任何"会动的东西"的本体（那在 d-a1-bg.rpy），只做四件事：
#   1) 声明状态          default persistent.d_a1_menu_motion = True   （跨进程开关）
#                        default d_a1_backdrop_dim = 0.0              （页内强度，出厂 0）
#   2) 背景屏 if/else    动效八层 / 一张纯静态图，二选一（外加一层局部压暗）
#   3) 作用域收拢        d_a1_scope_enter() / d_a1_scope_exit() / d_a1_scope_ensure()
#                        只有 label d_a1_demo 会调它们；本文件不再有任何 init 期
#                        对 layout / style / config 的写操作（六条副作用各自的处置与
#                        "为什么必须整条删掉、不能改成运行期再装回去"见文件末尾）
#   4) 演示页            开关、A/B 对照、自检读数、局部偏好页都在这一页里
#                        入口 = 控制台表达式跳转：Shift+O 开官方调试控制台，敲
#                        renpy.jump("d_a1_demo")   ← 不是命令形式 jump d_a1_demo，
#                        为什么必须写成表达式，本文件末尾"进入路径"那段有逐行取证
#                        （收拢前是主菜单按钮，那条顺手能力按任务书让位）
#
# ---------------------------------------------------------------------
# ★ 启动路径取证（收拢后：一行都不改）：
#   00start.rpy:294-308  _invoke_main_menu → call_in_new_context("_main_menu")
#     → label _main_menu_screen（00start.rpy:327-347）四个 has_label 判断
#     （before_main_menu / main_menu / main_menu_screen / _library_main_menu）
#     全不命中 → return → 00start.rpy:306-308  renpy.jump("start")
#   ⇒ 本沙盒的出厂启动路径就是"直接进 label start"（01main.rpy 的冒烟剧本）。
#     收拢前我为了造出"菜单"和"偏好页"把这条路径改成了"先停经典主菜单"，
#     顺带把别的队"沙盒没有主菜单"的前提推翻了（d_s1/d_s2/testcases 三个队的
#     before 钩子都在跑 run MainMenu(confirm=False)）——那一整条现在删掉了。
#   ⇒ 也不再需要 label before_main_menu 这个全局钩子：它只要存在，任何队进
#     主菜单都会把我的背景屏 show 出去，那正是"作用域泄漏"的源头之一。
# ★★ 层序与 API 取证（这一条收拢前后都要用，说明背景屏为什么挂 master）：
#   config.py:152  layers = ["master", "transient", "screens", "overlay"]  自下向上
#   display/screen.py:1128  get_screen(name, layer=None, tag_only=False)
#     ⇒ 第二参就是 layer；name 先按 tag 找、再按屏本名找。
#   display/screen.py:1304  show_screen(_screen_name, *_args, _layer=None, _tag=None, ...)
#   display/screen.py:1464  hide_screen(tag, layer=None, immediately=False)
#     ⇒ hide 必须显式传 layer：layer=None 时它走 get_screen_layer((tag,)) →
#       get_screen_variant("d_a1_bg")，而 d_a1_bg 只是 tag、屏的本名是
#       d_a1_menu_bg ⇒ 查不到 ⇒ 退到 "screens" ⇒ get_screen 拿到 None ⇒
#       整个 hide 成空操作，master 上那张背景永远藏不掉（收拢前实测踩过）。
#   ⇒ 背景屏一律 show 到 master、UI 屏留在默认 screens 层，两者不糊脸；
#     enter / exit / ensure 三处 layer 全部写死 "master"，不图省事交给引擎推。
#   附：config.py:174  sticky_layers = ["master"]、config.py:164
#     context_clear_layers = ["screens", "top", "bottom"] —— master 不随语境切换被清，
#     所以进我自己的局部偏好页（同语境）背景能接着用；但**读档与 scene 语句会把它
#     清掉**（本仓实测：scene 连挂在 master 上的 screen 一起清），所以演示页循环里
#     每圈都调 d_a1_scope_ensure() 自愈，不指望它一直活着。
#   附：本泳道那张背景屏现在**只可能在演示页期间存在**。用户从别的队进不到它，
#     进程里也没有任何常驻东西（没有 init 期写操作、没有全局钩子、没有 show screen
#     在 start 之前跑），所以"中途退出/进程崩掉"都不会留残影。
# ---------------------------------------------------------------------
# =====================================================================

# ---- 三件套①的开关：任务书点名的形式（persistent + default）----
# 选 persistent 而不是 default 普通变量的理由见 d-a1-prefs.rpy 的存档往返实测。
default persistent.d_a1_menu_motion = True

# ---- 局部强度：收拢轮新增，是"偏好项不必注入引擎偏好页"的替代品 ----
# 刻意用 default 而不是 persistent：它是"这一局演示里的观感调节"，不是跨进程偏好，
# 出厂 0.0（=不压暗），离开演示页时 d_a1_scope_exit() 会把它拨回 0.0。
default d_a1_backdrop_dim = 0.0

init -50 python:

    # 屏上文字一律 ASCII：本沙盒默认字体 DejaVuSans 不含 CJK（d_s2 队截图实证中文渲染成方块）
    def d_a1_motion_word():
        """开关状态的英文可读串（读数统一走 d_a1_motion_on()，见 d-a1-prefs.rpy）。"""
        if d_a1_motion_on():
            return u"ON"
        return u"OFF"

    def d_a1_box_mark():
        """勾选控件的方框内容。"""
        if d_a1_motion_on():
            return u"[X]"
        return u"[ ]"

    def d_a1_dim_word():
        """局部强度的可读形式。"""
        return u"{:.2f}".format(max(0.0, min(1.0, float(d_a1_backdrop_dim))))

    def d_a1_dim_step(delta):
        """局部强度写入口（本泳道自己那一页专用）。
        ★ 为什么函数体里要写 store.：init python 里的 def 中直接给裸名字赋值会创建
        **局部**变量（Ren'Py 的 store 改写只作用于语句级的 $ 与 python 块），
        所以"改一个 store 里的 default 变量"必须显式走 store.<name>。
        同一个理由也解释了本仓那条坑：改对象字段不触发存档、整体换绑才触发。"""
        v = float(d_a1_backdrop_dim) + float(delta)
        if v < 0.0:
            v = 0.0
        if v > 0.6:
            v = 0.6
        store.d_a1_backdrop_dim = v
        return None

    def d_a1_dim_reset():
        """局部强度归零（出厂值）。单独留一个入口，是为了给 testsuite 一个
        名字里带唯一词、click 选择器不会撞车的按钮。"""
        store.d_a1_backdrop_dim = 0.0
        return None


# =====================================================================
# 作用域三件套：只有 label d_a1_demo 会调
#   enter  = 把背景屏挂上 master + 把局部强度清零
#   ensure = 自愈（读档/scene 都可能把 master 上那一屏清掉）
#   exit   = 藏屏 + 强度归零 ⇒ 本泳道在进程里不留任何还在生效的东西
# 三个函数都不碰 style / config / layout，只碰我自己那张屏和我自己的变量。
# =====================================================================
init -50 python:

    D_A1_BG_TAG = u"d_a1_bg"
    D_A1_BG_SCREEN = u"d_a1_menu_bg"
    D_A1_BG_LAYER = u"master"

    def d_a1_bg_showing():
        """我那张背景屏此刻在不在 master 上（只读）。"""
        try:
            return renpy.get_screen(D_A1_BG_TAG, D_A1_BG_LAYER) is not None
        except Exception:
            return False

    def d_a1_bg_show_word():
        """把上一条翻成屏上可读串（演示页顶上那行用它自证作用域状态）。"""
        if d_a1_bg_showing():
            return u"yes"
        return u"no"

    def d_a1_scope_enter():
        # 先按 tag + layer 精确 hide 再 show：同 tag 再 show 不重置 transform/位置
        # 是本仓登记过的坑，而这里要的恰恰是"每次进页都从零开始跑 ATL"。
        try:
            renpy.hide_screen(D_A1_BG_TAG, D_A1_BG_LAYER)
        except Exception:
            pass
        renpy.show_screen(D_A1_BG_SCREEN, _layer=D_A1_BG_LAYER)
        store.d_a1_backdrop_dim = 0.0
        return None

    def d_a1_scope_ensure():
        if not d_a1_bg_showing():
            try:
                renpy.show_screen(D_A1_BG_SCREEN, _layer=D_A1_BG_LAYER)
            except Exception:
                pass
        return None

    def d_a1_scope_exit():
        try:
            renpy.hide_screen(D_A1_BG_TAG, D_A1_BG_LAYER)
        except Exception:
            pass
        store.d_a1_backdrop_dim = 0.0
        return None


# =====================================================================
# 只读取证：本泳道之外的全局状态快照
#   收拢轮的核心交付之一——"不打开演示页时全局项必须等于出厂值"这句话
#   要能被机器复核，而不是写在注释里相信。
#   ★ 这个函数**一个字节都不写**：不改 style、不改 config、不 show/hide 任何东西。
#   ★ 刻意不去读 style.prefs_slider 一族：那几个样式名只有在
#     _layout/classic_preferences_common.rpym 的 init 里才被注册，撤掉
#     layout.defaults() 之后它们是否已被注册本身就是待验的事实，
#     而去读一个未注册的样式名会不会顺手把它建出来（StyleLookup 的
#     __getattr__ 行为在 8.5.3 是编译态、源码读不到）我没验，所以不走这条路。
#     改用它的**装载前置条件**作代理判据：layout.provided / 那两个 *_screen 标签 /
#     config.preferences 这个键在不在。这三样都是 classic 布局的产物，
#     它们不在 ⇒ 那两行 ymaximum 根本没有可夹的对象（旧版没有守卫时就是
#     直接 AttributeError），副作用 5 随之为零。
# =====================================================================
init -50 python:

    def d_a1_safe_read(fn, default=u"<exc>"):
        try:
            return fn()
        except Exception as e:
            return default + type(e).__name__

    def d_a1_bg_id(v):
        """把 style 的 background 读数压成一个**不带内存地址**的稳定字符串。
        ★ 为什么不能直接 repr(style.mm_root.background)：这个属性在引擎里是
          background = "#000"（00style.rpy:378-386），但 style 的 getter 会跑
          构造器，返回的是一个 Solid **实例**，而 Displayable 没接 __repr__
          ⇒ repr 出来是 `<renpy.display.imagelike.Solid object at 0xADDR>`（本泳道
          init 里那条实测打印就是这个形状）。地址每次都不同 ⇒ 拿它做
          “等于出厂值”的判据必假，跨进程更不相等。Solid 把颜色存在 .color
          里（imagelike.py:46-52），而 Color 自带稳定 __repr__（color.py:265-266，
          打的是 renpy.color.Color('#000000')），所以打它内部那个即可。
        收拢前那两行写的是 style.*_root.background = None ⇒ None 与
        Solid(...) 两种读数能分清，“被改过”与“没被改过”在对判里可机验。"""
        if v is None:
            return u"None"
        d_a1_c = getattr(v, u"color", None)
        if d_a1_c is not None:
            return u"Solid({!r})".format(d_a1_c)
        return u"<{}>".format(type(v).__name__)

    def d_a1_global_snapshot():
        """返回一个 {读数名: 字符串} 的字典，涵盖本泳道可能碰到的每一个全局位点。
        收拢前/收拢后各点都进这一张表，判据只比这张表（比"看代码"硬）。"""
        snap = {}
        snap[u"mm_root_bg"] = d_a1_safe_read(lambda: d_a1_bg_id(style.mm_root.background))
        snap[u"gm_root_bg"] = d_a1_safe_read(lambda: d_a1_bg_id(style.gm_root.background))
        snap[u"main_menu_labels"] = d_a1_safe_read(
            lambda: repr([e[0] for e in config.main_menu]))
        snap[u"layout_provided"] = d_a1_safe_read(
            lambda: repr(sorted(renpy.store.layout.provided)))
        snap[u"has_before_main_menu"] = d_a1_safe_read(
            lambda: repr(renpy.has_label(u"before_main_menu")))
        snap[u"has_main_menu_screen"] = d_a1_safe_read(
            lambda: repr(renpy.has_label(u"main_menu_screen")))
        snap[u"has_preferences_screen"] = d_a1_safe_read(
            lambda: repr(renpy.has_label(u"preferences_screen")))
        snap[u"prefs_left_names"] = d_a1_safe_read(
            lambda: repr([getattr(x, u"name", type(x).__name__)
                           for x in config.preferences.get(u"prefs_left", [])]))
        snap[u"game_menu_screen"] = d_a1_safe_read(
            lambda: repr(getattr(renpy.store, u"_game_menu_screen", u"<absent>")))
        # 下面三条是本泳道自己的状态，一并进表：进出演示页的对照要连自己一起验
        snap[u"bg_on_master"] = repr(d_a1_bg_showing())
        snap[u"backdrop_dim"] = d_a1_safe_read(lambda: repr(d_a1_backdrop_dim))
        snap[u"persist_motion"] = d_a1_safe_read(
            lambda: repr(getattr(persistent, u"d_a1_menu_motion", u"<none>")))
        return snap


# =====================================================================
# 背景屏：if / else 二选一
#   zorder 刻意不写（取默认 0）：本屏走 master 层，演示页的 UI 在 screens 层（更高），
#   所以背景怎么叠都盖不住按钮；收拢后不再有 legacy ui 树（transient 层）掺和。
#   tag 让重复 show 只替换不叠加（enter 与 ensure 都会 show）。
# =====================================================================
screen d_a1_menu_bg():
    tag d_a1_bg

    # ★ 条件统一走 d_a1_motion_on()：全工程只留这一个读数口（它读的就是上面那个
    #   persistent 字段，外加把 None 当"开"，免得 init 期读到 None 走成静态分支
    #   黑一帧）。顺带一条实测结论：in-process renpy.load() 不会把 persistent
    #   字段回退掉，"拨开关 -> 存档 -> 读档 -> 开关还在"不需要项目侧补偿；
    #   证据（以及先前那个误判是怎么被推翻的）写在 d-a1-prefs.rpy 的
    #   d_a1_motion_on 上方★★那段。
    if d_a1_motion_on():
        # 动效分支：六层微动 + 两层粒子。顺序即叠放顺序（底 → 上）
        add "d_a1_backplate" at d_a1_breathe
        add "d_a1_glowband" at d_a1_pulsate
        add "d_a1_stars" at d_a1_drift_stars
        add "d_a1_stars_hi" at d_a1_twinkle
        add "d_a1_haze_far" at d_a1_drift_far
        add "d_a1_haze_near" at d_a1_drift_near
        add "d_a1_motes_a"
        add "d_a1_motes_b"
    else:
        # 纯静态图分支：一张合成好的图，零 ATL、零粒子、零重绘
        add "d_a1_still"

    # 局部压暗：收拢轮新增。它挂在**我自己这张屏**上，所以不需要动
    # style.slider / style.prefs_slider 一族（收拢前那两行夹高度是给引擎
    # classic 偏好页的滑块擦屁股，那页现在压根不存在了）。
    # 用带 alpha 的十六进制颜色串而不是 alpha 样式属性：Solid 收 8 位色是我
    # 在 d-a1-bg.rpy 里已经用了一整层的那个形式，不赌新 API。
    if d_a1_backdrop_dim > 0.0:
        add Solid(u"#000000" + u"{:02x}".format(int(round(max(0.0, min(1.0, float(d_a1_backdrop_dim))) * 200.0))))


# =====================================================================
# 勾选控件（演示页与局部偏好页共用同一个，保证两处状态永远一致）
#   写入口与读数口各只留一条：读 d_a1_motion_on()、写 d_a1_set_motion()，两个界面
#   （演示主页、局部偏好页）共用，才不会"控件显示一套、背景走另一套"。
#   为什么用 Function(d_a1_toggle_motion) 而不是引擎的 ToggleField(persistent, ...)：
#   多一个写入口就是多一份能各自跑偏的路径；而当场翻面照样成立——Function 动作的
#   _update_screens 默认真（renpy/common/00action_other.rpy:551-581，docstring：
#   "the interaction restarts and the screens are updated"），与 ToggleField 末尾那句
#   renpy.restart_interaction()（exports/displayexports.py:723-736，docstring 明写它会
#   re-evaluates screens）等价。
#   注意 exports/displayexports.py 里 8.5.3 没有任何"写变量自动让屏变脏"的机制
#   （全树 grep watched / mark_screen_dirty 零命中），所以不能指望裸赋值自己翻面。
#   ★ d_a1_with_state 这个参数是为了让 click 选择器不撞车而存在的，不是为了好看：
#     局部偏好页是用 call screen 叠在演示主页之上的，两张屏此刻**同时存在**，
#     而它们的勾选框如果文案一模一样，renpy/test/testfocus.py:30-48 的
#     find_focus 就是"取最短命中"＋min() 取第一个最小值——同长就无法由文本决定，
#     只能听 focus_list 的渲染顺序（00layout 之外我自己也不该赌它），那样
#     "点偏好页那个框"可能实际点到下面主页那个框（它没被上面的 frame 盖住，
#     因为主页 frame 只占 5%~61% 宽、偏好页 frame 从 20% 起）。
#     所以：偏好页上这一格用**短**文案（严格短于主页那条），状态改由屏上的
#     普通 text 行显示；主页那条保留长文案。这样最短命中永远指向当前那一页。
# =====================================================================
screen d_a1_motion_check(d_a1_with_state=True):
    if d_a1_with_state:
        textbutton u"[d_a1_box_mark()] Backdrop motion   (persistent.d_a1_menu_motion = [d_a1_motion_word()])" xalign 0.0:
            action Function(d_a1_toggle_motion)
    else:
        textbutton u"[d_a1_box_mark()] Backdrop motion" xalign 0.0:
            action Function(d_a1_toggle_motion)


# =====================================================================
# 演示页
# =====================================================================
screen d_a1_home():
    tag d_a1_home
    zorder 5

    # 屏内 default（不是全局 default）：改它靠 ToggleScreenVariable，
    # 这个组合是引擎自身唯一保证"当场生效"的做法（00action_data.rpy:129-136）
    default d_a1_pip = False

    # A/B 对照：动效开着时，把"关掉动效会看到的那张静态图"缩到右下角
    if d_a1_pip:
        transform:
            zoom d_a1_pip_zoom
            xalign 1.0
            yalign 1.0
            xoffset -10
            yoffset -10
            add "d_a1_still"

    frame:
        background "#050a12d8"
        xpos int(d_a1_W * 0.050)
        ypos int(d_a1_H * 0.070)
        xsize int(d_a1_W * 0.560)
        xpadding int(d_a1_W * 0.026)
        ypadding int(d_a1_H * 0.020)
        yfill False

        has vbox
        spacing int(d_a1_H * 0.013)

        text u"D-A1  ANIMATED BACKDROP (SCOPED DEMO)" size d_a1_f_title color "#eef3fb"
        text u"rewritten from scratch for Ren'Py 8.5.3   |   no video, no shader" size d_a1_f_small color "#93a9c6"
        null height int(d_a1_H * 0.004)
        text u"backdrop: [d_a1_motion_word()]      dim: [d_a1_dim_word()]      layers 6 + 2 particle fields      motes [d_a1_motes]" size d_a1_f_small color "#93a9c6"
        text u"virtual size: [d_a1_W] x [d_a1_H]      bg on master: [d_a1_bg_show_word()]" size d_a1_f_small color "#7f93ad"

        null height int(d_a1_H * 0.008)

        use d_a1_motion_check()

        textbutton u"Still-image inset (A/B compare, bottom-right)" xalign 0.0:
            action ToggleScreenVariable(u"d_a1_pip")
            tooltip u"overlay the static plate on top of the animated one"

        textbutton u"Open local preferences page" xalign 0.0:
            action Return(u"prefs")

        textbutton u"Self-test readout (layer sizes)" xalign 0.0:
            action Return(u"report")

        textbutton u"Save / load round-trip check" xalign 0.0:
            action Return(u"rt")

        textbutton u"Back to sandbox" xalign 0.0:
            action Return(u"quit")

    text u"this backdrop is shown only while the demo label is running - nothing is installed into the main menu or the engine preferences page" xalign 0.5 ypos int(d_a1_H * 0.955) size d_a1_f_small color "#7f93ad"


# =====================================================================
# 自检读数页：把"漂移层确实比屏幕宽"这类几何事实直接打在屏上，
# 免得只有我这边看得到（像素位移的量化验证在 d-a1-tests.rpy）。
# =====================================================================
screen d_a1_report():
    tag d_a1_rep
    zorder 6

    default d_a1_sz = d_a1_layer_sizes()

    frame:
        background "#050a12e6"
        xpos int(d_a1_W * 0.30)
        ypos int(d_a1_H * 0.14)
        xsize int(d_a1_W * 0.46)
        xpadding int(d_a1_W * 0.026)
        ypadding int(d_a1_H * 0.020)

        has vbox
        spacing int(d_a1_H * 0.010)

        text u"LAYER READOUT  (rendered px, virtual [d_a1_W] x [d_a1_H])" size d_a1_f_body color "#eef3fb"
        null height int(d_a1_H * 0.006)

        for d_a1_nm, d_a1_w, d_a1_h in d_a1_sz:
            text u"[d_a1_nm.ljust(12)][d_a1_w] x [d_a1_h]" size d_a1_f_small color "#93a9c6"

        null height int(d_a1_H * 0.006)
        text u"a layer wider than the screen is what makes xalign drift visible" size d_a1_f_small color "#7f93ad"
        text u"same-width layer => travel is exactly 0 px (see d-a1-bg.rpy bottom)" size d_a1_f_small color "#7f93ad"

        textbutton u"Close" xalign 0.0:
            action Return(True)


# =====================================================================
#   进入路径（收拢后只有一条：跳 label）
#   控制台：Shift+O（00keymap.rpy:141  console = ['shift_K_o', 'alt_shift_K_o']）
#           输入表达式   renpy.jump("d_a1_demo")
#   ★ 下面这套是读引擎源码得到的取证，不是交互实测（我只能跑自动化），所以
#     “真手动敲一次看能不能进”这件事没有人替我验过，写报告时已同句标明。
#   ★ 不要写命令形式  jump d_a1_demo —— 取证如下，那条在本沙盒走不通：
#     1) 00console.rpy:985-999 的 @command("jump <label>") 本体是
#        renpy.pop_call(); renpy.jump(label)，且前面挡了一句 console.can_renpy()：
#        992-993 不满足就 raise Exception("Ren'Py script not enabled. Not jumping.")；
#     2) can_renpy() 读的是 renpy.game.context().rollback（00console.rpy:626-631），
#        而控制台是 enter() 末尾 renpy.call_in_new_context("_console") 起的
#        （00console.rpy:744），新 Context 的 rollback=False ⇒ 命令被拦下；
#     3) 即使把 can_renpy 放行，新 Context 的 return_stack 是空表
#        （execution.py:262-272），pop_call() 在 developer 下遇空栈会
#        raise Exception("No call on call stack.")（execution.py:768-782）。
#   表达式形式为什么行得通：控制台自己天天用的退出口就是这么实现的——
#   @command("exit") / quit 的本体是 renpy.jump("_console_return")
#   （00console.rpy:819-825），而 label _console 是 while True: console.interact()
#   （:1139-1146）、label _console_return: return（:1149-1150）——
#   也就是说“从控制台抛的 JumpException 会在控制台的 Context 里被就地接住”，
#   这个机制引擎自己天天在用。jump 出去以后 d_a1_demo 就在控制台那个 Context
#   里跑；演示页退出时那句 if not renpy.get_return_stack() 不会命中（那个
#   Context 的栈非空），所以不会把用户踢回 label start，而是自然 return 回
#   到开控制台前的画面上。再补一条：控制台求值的 try 对上 CONTROL_EXCEPTIONS
#   是 re-raise（:715-716），不会被 :718 那圈吞成错误。
#   本泳道另一条入口（也是真正跑过的条）是 testsuite 里的 run Jump("d_a1_demo")：
#   00action_control.rpy:67-79 的 Jump.__call__ 只有 renpy.jump(self.label)，
#   没有 pop_call，所以测试里当场生效，不受上面第 1/2/3 条影响。
# =====================================================================
label d_a1_demo:

    $ d_a1_scope_enter()

    # 不用 break 退出循环：本文件上一版在 while 里嵌 if 的分支写 break，
    # lint 直接报 "line 230: expected statement"（本仓实测），换成循环变量后过。
    # 具体是哪条解析规则卡的没去钻，这里只记录现象与绕法。
    $ d_a1_go = True

    while d_a1_go:

        # 自愈：读档与 scene 都可能把 master 上那一屏清掉（本仓实测），
        # 收拢后没有"每次回主菜单就整体重建"这种东西替我兜着了。
        $ d_a1_scope_ensure()

        call screen d_a1_home

        $ d_a1_act = _return

        if d_a1_act == u"report":

            call screen d_a1_report

        elif d_a1_act == u"prefs":

            call screen d_a1_prefs

        elif d_a1_act == u"rt":

            call d_a1_roundtrip from _call_d_a1_roundtrip

        else:

            $ d_a1_go = False

    $ d_a1_scope_exit()

    # 收拢前：退出点是 return，靠"主菜单整体重建"把我留下的痕迹洗掉。
    # 收拢后没有主菜单可重建了，所以"回到沙盒原样"必须显式做：
    #   有人 call 我 -> return 回它（正常剧本语义）；
    #   没人 call 我（控制台 jump / testsuite run Jump 进来的）-> 跳回 label start，
    #   让用户回到沙盒本来的冒烟剧本入口，而不是一个"剧本走到头"的黑屏。
    if not renpy.get_return_stack():

        $ renpy.jump(u"start")

    return


# =====================================================================
# 收拢记录（2026-09-11）：这里曾经是六条全局副作用，现在一条不剩
# ---------------------------------------------------------------------
# 收拢前这个文件里有四段 init 期写操作，加上 d-a1-prefs.rpy 里的两段，一共六处
# 会影响共享沙盒的东西。逐条处置与被否掉的"运行期再装回去"方案：
#
# 1) init -999 python: layout.defaults()            —— 已删
#    污染：把启动路径从"直接进 label start"改成"先停经典主菜单"；把
#    store._game_menu_screen 定成 save_screen（00layout.rpy:146-150，游戏内
#    ESC 从此有存档页）；往 layout.provided 里占位（以后谁 layout.provides
#    ('main_menu') 会撞 00layout.rpy:98-103 的 raise）。
#    为什么不能"收拢成运行期调用"：layout.defaults() 内部逐个调
#    layout.classic_* ，而那些函数体第一句就是 renpy.load_module(...)，而
#    exports/scriptexports.py:87-88 是
#        if not renpy.game.context().init_phase:
#            raise Exception("Module loading is only allowed in init code.")
#    ⇒ classic 主菜单 / classic 偏好页**在运行期根本造不出来**（同文件 117-154
#      的 renpy.load_string 没有这个守卫，所以"运行期注 label"是可行的，d_s2 队
#      走的就是那条；但注不出 layout 模块）。所以只能整条删。
#    代价：主菜单开场即动效这个"顺手"能力没有了 —— 任务书明确许可让位。
#
# 2) init 50 python: style.mm_root.background = None / style.gm_root.background = None
#    —— 已删（连同它服务的对象一起失去意义）
#    污染：全工程两块 legacy 根黑底（出厂值 00style.rpy:378-386 都是 "#000"）。
#    为什么现在不需要：撤黑底只是为了让 **classic** 主菜单与 classic 偏好页透出
#    背景；这两页没了，而本泳道的界面是 screen 版（screens 层，天然在 master 之上），
#    背景屏直接就在它们身后，不需要撤任何东西。
#
# 3) init 5 python: config.main_menu.append((u"D-A1 BACKDROP DEMO", ...))
#    —— 已删
#    污染：官方主菜单条目表多一行，所有队的主菜单跟着变。
#    替代：入口改成跳 label（见上面"进入路径"）。
#
# 4) init 5 python: config.preferences[u"prefs_left"].append(d_a1_pref_motion)
#    —— 已删（在 d-a1-prefs.rpy 里）
#    污染：引擎偏好页左列多一行。
#    替代：本文件与 d-a1-prefs.rpy 里自建的 screen d_a1_prefs()（局部偏好页），
#    控件形态一样、写的是同一个 persistent，但它只在我方语境里存在。
#
# 5) init 5 python: style.prefs_slider.ymaximum = 24 / style.prefs_volume_slider
#    .ymaximum = 24  —— 已删（在 d-a1-prefs.rpy 里）
#    污染：全工程偏好页滑块高度被夹。
#    附带一条必须删的理由：这两个样式名是 _layout/classic_preferences_common.rpym
#    的 init 才注册的；撤掉 layout.defaults() 之后再执行那两行会直接 AttributeError，
#    所以它们不是"该不该收拢"的问题，是**必须消失**。
#
# 6) persistent.d_a1_menu_motion —— 保留（任务书与 §8.2 一致：这是功能本身）
#    出厂值 True，且它按定义就应该是跨进程状态；只在演示页/局部偏好页里可改。
#
# 收拢轮新增的全局位点（自己交代，不等别人来问）：
#   a) 多一个 store 级 default：d_a1_backdrop_dim（出厂 0.0，退出演示页归零）。
#      它会像其他队的 default 一样出现在存档根集合里，仅名字带 d_a1_ 前缀。
#   b) 演示页期间会在 master 层挂一张自己的屏 —— 出页即 hide，且 d_a1_scope_exit()
#      之后快照与进页前逐项相等（这条由 testsuite d_a1b 的 SCOPE-EXIT-RESTORED 判据
#      机器复核，不是注释里说说）。
# =====================================================================
