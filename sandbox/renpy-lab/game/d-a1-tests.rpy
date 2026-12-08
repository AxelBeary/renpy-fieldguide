# =====================================================================
# d-a1-tests.rpy —— D 路 A1 的实测驱动：像素级证据 + 官方 testsuite
#
# 领地：d-a1-*。法度沿用同沙盒已跑通的 d_s1/d_s2_tests.rpy 五条约束（收拢轮把第 1 条改回原样）：
#   1) 本沙盒无 screens.rpy ⇒ 不能用 screen "main_menu" 选择器；而且**收拢后本队不再
#      调 layout.defaults()**，开机回到出厂的"直接进 label start" ⇒ 六个 suite 全部
#      不写 before 钩子（详细实测依据见下文 suites 小节开头的 ★★★ 那段）
#   2) run Start() 会抛无人捕获的 JumpOutException ⇒ 只用 run Jump
#   3) 官方默认超时太短 ⇒ setup 里放宽 _test.timeout / _test.transition_timeout
#   4) rpytest 的"加速时钟"：一次 renpy.pause(N) 只渲 ~1 帧、ATL 时间几乎不动；
#      要推时间只能用"N 次短 pause = N 帧"（d_s2_core.rpy:80-89 的实测结论）
#   5) 收尾用 os._exit(0) 硬退（rpytest 打完 PASSED 常不退出，本仓纠偏 #24）
#
# 语法全部按 SDK 源码核实过，不靠猜：
#   testcase 里合法语句 = exit/if/pass/advance/click/drag/keysym/move/pause/run/
#                        scroll/skip/type/screenshot/python/$      （testparser.py:52-589）
#   没有 delay 这条语句，等时间只能用 pause。
#   click 的选择器是按 alt 文本做"忽略大小写的子串"匹配、取最短命中
#                        （testfocus.py:30-48），所以按钮文字要留唯一词。
#   screenshot "名字" 落点是 os.path.join(config.basedir, _test.screenshot_directory, 名字)
#                        （testast.py:1486-1501），Windows 的 ntpath.join 遇到带盘符的
#                         第二参数会丢掉第一参数 ⇒ 把该目录设成绝对路径就能把图挪出工程。
#
# 三件被测的事（对应任务书三件套）：
#   M1 静止性  开关关掉 ⇒ 连续多帧 PNG 字节必须完全相同（真·静态图）
#              开关打开 ⇒ 必须不同（真的在动，不是贴图）
#   M2 位移量  同宽靶层 vs 1.7 倍宽靶层，xalign 两端点各在像素上量白色竖条的位置
#              （把 A-- 报告里"未证实项 1：xalign 到底能挪多少"钉死）
#   M3 挂点    演示主页 + 本泳道自建的局部偏好页的实景截图，以及"勾选框按下去背景当场翻面"
#              （收拢前这一条量的是真·主菜单与引擎 Preferences 页；那两页现在在本沙盒
#               里根本不存在，所以同一批判据改量"收拢后仍然能看效果"这件事）
#
# 收拢轮（2026-09-11）加的第四件事，也是本轮真正要交付的那件事：
#   S1 作用域  不打开本泳道演示页时，全局项必须等于出厂值（SCOPE-BOOT-FACTORY）；
#              进了演示页，本泳道那张背景屏确实挂在 master 上且真的在动
#              （SCOPE-DEMO-EFFECTIVE）；出了演示页，全局快照与进页前逐项相等
#              （SCOPE-EXIT-RESTORED）。三条全部走 d_a1_global_snapshot()（只读），
#              比"看代码以为没改"硬。
# =====================================================================

init -90 python:

    # 为什么是 -90：d-a1-bg.rpy 的图层工厂在 init -100，本文件的靶层要复用
    # 它算好的 D_A1_W / D_A1_H，必须排在其后（同一 phase 内按文件名序，
    # d-a1-bg < d-a1-prefs < d-a1-tests，所以 -100 那批里 bg 最先）。
    import os as d_a1_os
    import time as d_a1_time
    import tempfile as d_a1_tempfile

    # ---- 产物落点（临时产物一律进系统临时目录，不落仓库）----
    D_A1_OUT = d_a1_os.path.join(d_a1_tempfile.gettempdir(), "renpy-lab-d-a1")
    D_A1_SHOTS = d_a1_os.path.join(D_A1_OUT, "shots")
    D_A1_RUNTAG = d_a1_os.environ.get(u"D_A1_TAG", u"") or u""
    D_A1_LOG = d_a1_os.path.join(
        D_A1_OUT,
        u"d_a1-runtime" + ((u"-" + D_A1_RUNTAG) if D_A1_RUNTAG else u"") + u".log")

    def d_a1_mkdir():
        # 两个目录都在这儿建：testcase 的 screenshot 节点只是把路径拼出来交给
        # pygame 存盘（testast.py:1493 那个 os.path.join），目录不在它就静默失败，
        # 而我这条跑批现在有一个 suite（d_a1a_factory）的第一个节点就是 screenshot，
        # 不能再指望"前面某个 python 节点顺手建过目录"。
        for p in (D_A1_OUT, D_A1_SHOTS):
            if not d_a1_os.path.isdir(p):
                d_a1_os.makedirs(p)

    def d_a1_log(msg):
        """逐条落盘并 flush：哪怕后面崩了，已经跑出来的证据也不会丢。"""
        try:
            d_a1_mkdir()
            with open(D_A1_LOG, "a", encoding="utf-8") as f:
                f.write(u"[{}] {}\n".format(d_a1_time.strftime("%H:%M:%S"), msg))
                f.flush()
        except Exception as e:
            print(u"d_a1_log failed: {!r} on {!r}".format(e, msg))
        try:
            print(u"D_A1| " + msg)
        except Exception:
            pass

    def d_a1_span():
        """最近这段滑动窗的真实帧数与墙钟跨度（判断 ATL 到底前进了多少秒）。"""
        try:
            ft = renpy.game.interface.frame_times
            n = len(ft)
            return n, (0.0 if n < 2 else float(ft[-1]) - float(ft[0]))
        except Exception as e:
            return -1, -1.0

    def d_a1_frames(n=40, step=0.02, tag=u""):
        """推时间：n 次短 pause = n 帧（见文件头约束 4），并把真实跨度记下来。"""
        try:
            for _ in range(int(n)):
                renpy.pause(step)
        except Exception as e:
            d_a1_log(u"FRAMES|EXC={!r}".format(e))
        c, s = d_a1_span()
        d_a1_log(u"FRAMES|{}|asked={}|window={}|span={:.3f}s".format(tag, n, c, s))
        return int(n)

    def d_a1_shot(tag):
        """PNG 截图落材料区（renpy.screenshot 可以收绝对路径，见 displayexports.py:620-633）。"""
        p = d_a1_os.path.join(D_A1_OUT, u"d_a1_" + str(tag) + u".png")
        try:
            d_a1_mkdir()
            ok = renpy.screenshot(p)
            d_a1_log(u"SHOT|{}|ok={!r}|{}".format(tag, ok, p))
            return p
        except Exception as e:
            d_a1_log(u"SHOT|{}|EXC={!r}".format(tag, e))
            return None

    def d_a1_png():
        """当前帧的 PNG 字节（缩到虚拟分辨率，供逐字节比对）。"""
        try:
            return renpy.screenshot_to_bytes((D_A1_W, D_A1_H))
        except Exception as e:
            d_a1_log(u"PNG|EXC={!r}".format(e))
            return None

    def d_a1_diff_at(a, b):
        """两段字节的第一处不同（-1 = 完全相同；-2 = 有一方取不到）。"""
        if a is None or b is None:
            return (-2, -1, -1)
        n = min(len(a), len(b))
        for i in range(n):
            if a[i] != b[i]:
                return (i, a[i], b[i])
        if len(a) != len(b):
            return (n, len(a), len(b))
        return (-1, len(a), len(b))

    def d_a1_bar_x(tag=u""):
        """在当前帧的中线上找最亮的一列（靶条纯白、底纯黑）⇒ 真实像素位移。
        screenshot_to_bytes 内部会把那张 surf 存进 interface.screenshot_surface
        （display/core.py:1414-1436），所以可以直接 get_at 采样。"""
        try:
            renpy.screenshot_to_bytes((D_A1_W, D_A1_H))
            surf = renpy.game.interface.screenshot_surface
            w = surf.get_width()
            h = surf.get_height()
            D_A1_SURF[u"w"] = w
            D_A1_SURF[u"h"] = h
            y = h // 2
            best = -1
            bestx = -1
            for x in range(w):
                c = surf.get_at((x, y))
                v = int(c[0]) + int(c[1]) + int(c[2])
                if v > best:
                    best = v
                    bestx = x
            d_a1_log(u"BAR|{}|x={}|lum={}|surf={}x{}".format(tag, bestx, best, w, h))
            return bestx
        except Exception as e:
            d_a1_log(u"BAR|{}|EXC={!r}".format(tag, e))
            return -1

    def d_a1_probe_bar(x0, x1, expect, note):
        """把"两端点位移"和理论值打在一条日志里，当场给判定。"""
        d = x1 - x0
        ok = abs(abs(d) - abs(expect)) <= 8
        d_a1_log(u"DRIFT|{}|x0={}|x1={}|travel={}|expect={}|VERDICT={}".format(
            note, x0, x1, d, expect, ok))
        return ok

    D_A1_SURF = {u"w": D_A1_W, u"h": D_A1_H}

    # 等像素判据要先钉住鼠标位置：click 节点会把鼠标留在被点控件上
    # （Click/Move 都是 SelectorDrivenNode，坐标来自 find_position），
    # 不钉住就会把"悬停位置不同"混进"两张图必须字节全等"那条比对里。
    # 语法取证：move 节点的 pos 子句要的是一个 simple_expression
    #   （testparser.py:242-243 配 lexer.py:1382 默认 comma=False ⇒ 括号里的逗号进不去），
    #   而 testast.py:813-816 要求它求值成一个二元组 ⇒ 只能给一个"值是元组的变量名"。
    D_A1_MOUSE = (400, 300)

    def d_a1_flag(name, setit=None):
        """进程内旗标：挂在函数对象自己的 __dict__ 上，不进 store、不进存档。"""
        f = d_a1_flag.__dict__
        if setit is not None:
            f[name] = setit
        return bool(f.get(name, False))

    def d_a1_focus_dump(tag=u""):
        """把当前帧的可点控件连同矩形全部倒出来。
        click 选择器就是在这份表上按 _tts_all() 做子串匹配的
        （renpy/test/testfocus.py:30-48 逆着 renpy.display.focus.focus_list 走），
        所以“click 找不到”只有两种可能：根本不在表里 / 在表但矩形落在有
        效区外（find_position 要 focus_at_point 反查同一个 widget 才算命中）。"""
        try:
            import renpy.display.focus as d_a1_fmod
            fl = list(d_a1_fmod.focus_list)
            for i, f in enumerate(fl):
                try:
                    t = f.widget._tts_all(False)
                except Exception as e:
                    t = u"TTS_EXC:{!r}".format(e)
                d_a1_log(u"FOCUS|{}|{:02d}|x={!r}|y={!r}|w={!r}|h={!r}|tts={!r}".format(
                    tag, i, f.x, f.y, f.w, f.h, t))
            d_a1_log(u"FOCUS|{}|total={}".format(tag, len(fl)))
        except Exception as e:
            d_a1_log(u"FOCUS|{}|EXC={!r}".format(tag, e))
        return None

    def d_a1_api(tag, path):
        """API 存在性核对：本路写进代码的每个精确名都要过这里或 SDK 源码 grep。"""
        try:
            obj = renpy
            for part in path.split(u"."):
                obj = getattr(obj, part)
            d_a1_log(u"API|{}|{}|OK|{}".format(tag, path, type(obj).__name__))
            return True
        except Exception as e:
            d_a1_log(u"API|{}|{}|MISSING|{}".format(tag, path, type(e).__name__))
            return False

    # -----------------------------------------------------------------
    # testcase 的 screenshot 节点产物：算出它的绝对落点 + 两两判等
    # -----------------------------------------------------------------
    def d_a1_shotfile(name):
        return d_a1_os.path.join(D_A1_SHOTS, name + u".png")

    def d_a1_read(p):
        try:
            with open(p, "rb") as f:
                return f.read()
        except Exception as e:
            d_a1_log(u"READ|MISSING|{}|{!r}".format(p, e))
            return None

    def d_a1_grade_pair(na, nb, want_equal, tag=u"M3"):
        """比较两张 testcase 截图的字节。want_equal=True 要求完全一致。"""
        a = d_a1_read(d_a1_shotfile(na))
        b = d_a1_read(d_a1_shotfile(nb))
        if a is None or b is None:
            d_a1_log(u"{}|{} vs {}|NO FILE|VERDICT=UNKNOWN".format(tag, na, nb))
            return None
        eq = (a == b)
        first = d_a1_diff_at(a, b)[0]
        ok = (eq == want_equal)
        d_a1_log(u"{}|{} vs {}|len={}/{}|first_diff={}|equal={}|want_equal={}|VERDICT={}".format(
            tag, na, nb, len(a), len(b), first, eq, want_equal, ok))
        return ok

    # -----------------------------------------------------------------
    # 在屏外预置开关值
    #   收拢前它还要顺手 hide+show 一次背景屏（因为那时背景屏是开机就挂在 master 上、
    #   不重挂就不会重算 if/else）；收拢后背景屏只在演示页期间存在，而进页时
    #   d_a1_scope_enter() 本来就要 show 一次 ⇒ 这里只写值，不再碰屏。
    #   ★ 两条留下的实测结论还是要记着（它们对本文件其余部分仍然成立）：
    #     1) 不用 renpy.restart_interaction()：它的 docstring 明写"只有从 interaction 里调
    #        才有作用"（displayexports.py:723-739），testcase 的 python 节点不在 interaction 里。
    #     2) 屏外 hide+show 改完开关后画面不翻面（收拢前实测：翻完连推 10 帧，两张图
    #        字节全等），所以"翻面真看得见"必须走用户路径（进页 + 点勾选框）。
    #   layer 一律写死 "master"，理由见 d-a1-menu.rpy 文件头★★那段（hide_screen 的
    #   layer=None 会拿 tag 去查屏本名，查不到就退到 screens 层，整个 hide 成空操作）。
    # -----------------------------------------------------------------
    def d_a1_bg_set(v, logtag=u""):
        try:
            # ★ 写值一律走 d_a1_set_motion：与产品上两个勾选入口同一条路（读数口
            #   d_a1_motion_on() 看的也是那一处），这样"预置的值"和"屏上看到的分支"
            #   才是同一个东西；裸写 persistent 在现在这套读数下暂时等价，但测试走
            #   产品同一条代码比"指望两者永远等价"便宜，所以一律走函数。
            d_a1_set_motion(v)
            d_a1_log(u"BGPRESET|{}|motion={!r}|bg_on_master={!r}".format(
                logtag, bool(v), d_a1_bg_showing()))
        except Exception as e:
            d_a1_log(u"BGPRESET|{}|EXC={!r}".format(logtag, e))
        return None
    
    # =================================================================
    # 作用域收拢的三条判据（收拢轮新增，全部只读，不产生任何副作用）
    #   SCOPE-BOOT-FACTORY   开机（没进过本泳道演示页）时全局项 = 出厂值
    #   SCOPE-EXIT-RESTORED  出演示页之后，快照与进页前逐项相等
    #   SCOPE-DEMO-EFFECTIVE 进演示页之后，本泳道那张背景屏确实在 master 上
    #                        且两帧不同（"效果仍可看"这一半用像素说话）
    #   出厂值的来源全部是引擎源码里的行号，不靠"我记得"：
    #     00style.rpy:378-386  style.mm_root / style.gm_root 都是 background "#000"
    #                          （但读数不是 '#000'，原因见下面 D_A1_FACTORY 的 ★ 注）
    #     00layout.rpy:55-61   config.main_menu 出厂 5 项（Start Game/Load Game/
    #                          Preferences/Help/Quit）
    #     00layout.rpy:45      layout.provided = set()
    #     00start.rpy:327-347  before_main_menu / main_menu_screen 两个 has_label
    #                          在本沙盒必须全不命中（命中任何一个就会停在菜单里）
    #     _layout/classic_preferences_common.rpym:25-48
    #                          config.preferences 与 style.prefs_* 一族都只有装了
    #                          classic 偏好页才存在 ⇒ 没装时读数应是一个异常名
    #   ★ 为什么不直接读 style.prefs_slider.ymaximum：那个样式名没注册时读它会不会
    #     顺手把它建出来，我没查证（StyleLookup 在 8.5.3 是编译态、源码读不到），
    #     所以改用它的前置条件作代理：classic 偏好页没装 ⇒ 那两行根本没有可夹的对象
    #     （旧代码没有守卫时在那种状态下就是 AttributeError），副作用 5 随之为零。
    # =================================================================
    D_A1_FACTORY = {
        # ★ 这两个期望值不写成 '#000'：style 的 getter 会把 background 构造成一个
        #   Solid **实例**，而 Displayable 没接 __repr__ ⇒ 裸 repr 是
        #   <renpy.display.imagelike.Solid object at 0xADDR>，地址每次都变，拿它做
        #   “等于出厂值”的判据必假（跨进程更不相等）。所以读数走 d_a1_bg_id()
        #   （d-a1-menu.rpy），打 Solid 内部那个 Color 的稳定 repr（color.py:265-266）。
        #   收拢前那两行写的是 None ⇒ 读数会变成 "None"，与这个期望值一眼区分开。
        u"mm_root_bg": u"Solid(renpy.color.Color('#000000'))",
        u"gm_root_bg": u"Solid(renpy.color.Color('#000000'))",
        u"main_menu_labels": u"['Start Game', 'Load Game', 'Preferences', 'Help', 'Quit']",
        u"layout_provided": u"[]",
        u"has_before_main_menu": u"False",
        u"has_main_menu_screen": u"False",
        u"has_preferences_screen": u"False",
        u"bg_on_master": u"False",
    }
    
    def d_a1_factory_check(tag=u"boot"):
        """逐项打一遍出厂对照表，末行给 SCOPE-BOOT-FACTORY 判据。"""
        snap = d_a1_global_snapshot()
        bad = []
        for k in sorted(D_A1_FACTORY.keys()):
            got = snap.get(k, u"<missing>")
            want = D_A1_FACTORY[k]
            if got != want:
                bad.append(u"{}={!r}".format(k, got))
            d_a1_log(u"SCOPEF|{}|{}|want={}|got={}|ok={}".format(
                tag, k, want, got, got == want))
        # classic 偏好页没装：这一项要的是一个异常名，不是列表
        pl = snap.get(u"prefs_left_names", u"")
        pl_ok = pl.startswith(u"<exc>")
        if not pl_ok:
            bad.append(u"prefs_left_names=" + pl)
        d_a1_log(u"SCOPEF|{}|prefs_left|want=<absent classic prefs>|got={}|ok={}".format(tag, pl, pl_ok))
        # ESC 存档页没被 layout.defaults() 定走（00layout.rpy:146-150 那两个候选名）
        gm = snap.get(u"game_menu_screen", u"")
        gm_ok = gm not in (u"save_screen", u"preferences_screen",
                           u"'save_screen'", u"'preferences_screen'")
        if not gm_ok:
            bad.append(u"game_menu_screen=" + gm)
        d_a1_log(u"SCOPEF|{}|game_menu_screen|want=not-classic|got={}|ok={}".format(tag, gm, gm_ok))
        d_a1_log(u"SCOPE-BOOT-FACTORY|{}|n_items={}|bad={!r}|VERDICT={}".format(
            tag, len(D_A1_FACTORY) + 2, bad, not bad))
        return not bad
    
    D_A1_SNAPS = {}
    
    def d_a1_snap(slot):
        """存一份快照到进程内表里（testcase 的 python 节点之间没有别的便宜办法传值：
        节点里的裸赋值会落到 store，而 store 变量会被读档/回退牵扯，这里只要一个
        进程内的对账本）。"""
        D_A1_SNAPS[slot] = d_a1_global_snapshot()
        d_a1_log(u"SNAP|{}|{}".format(slot, u" ".join(
            u"{}={}".format(k, v) for k, v in sorted(D_A1_SNAPS[slot].items()))))
        return slot
    
    def d_a1_snap_compare(tag, slot_a, slot_b):
        """逐项对两份快照；任何一项不同就把那一项连同两个值打出来。"""
        sa = D_A1_SNAPS.get(slot_a) or {}
        sb = D_A1_SNAPS.get(slot_b) or {}
        keys = sorted(set(sa.keys()) | set(sb.keys()))
        bad = []
        for k in keys:
            va = sa.get(k, u"<absent>")
            vb = sb.get(k, u"<absent>")
            if va != vb:
                bad.append(u"{}: {!r} -> {!r}".format(k, va, vb))
            d_a1_log(u"SNAPCMP|{}|{}|before={!r}|after={!r}|ok={}".format(
                tag, k, va, vb, va == vb))
        d_a1_log(u"{}|n_keys={}|bad={!r}|VERDICT={}".format(tag, len(keys), bad, not bad))
        return not bad

    # =================================================================
    # 收尾复位用的两个读数助手（d_a1z_reset 专用）
    #   ★ 它们必须定在这里而不是 testcase 的 python 节点里：testcase 的 python
    #     节点走的是 scoped_exec（testast.py:1405 → testexecution.py:217），
    #     节点里的 def 落在一个 **局部 scope** 里，函数体内部的自由名字却是按
    #     globals 找（就是 store）——本仓实测：把 d_a1_pv / d_a1_pcopy 都写在
    #     testcase 里，跑起来直接 NameError: name 'd_a1_pv' is not defined。
    #     搬到 init python（也就是本块）后两个名字都在 store 里，互相看得见。
    # =================================================================
    def d_a1_pv(v):
        """给"这个键没被动过"拿一个稳定的比对串。
        ★ set/dict 的迭代序不保证，所以先排序；自定义对象 repr 里带内存
        地址，两次抄会伪报不同，所以只取类型名（并把这个局限当场说在日志里）。"""
        if isinstance(v, (bool, int, float, str)) or v is None:
            return repr(v)
        if isinstance(v, (set, frozenset)):
            return u"{" + u",".join(sorted(repr(x) for x in v)) + u"}"
        if isinstance(v, dict):  # ★ 用 isinstance 而不是 type(v) is dict：persistent 里那些表常常是 RevertableDict 子类
            try:
                return u"{" + u",".join(
                    u"{}={!r}".format(k, v[k]) for k in sorted(v.keys(), key=repr)) + u"}"
            except Exception:
                return u"<dict>"
        if isinstance(v, (list, tuple)):
            return repr(v) if len(v) <= 64 else u"<seq n={}>".format(len(v))
        return u"<{}>".format(type(v).__name__)

    def d_a1_pcopy(obj):
        """把 persistent 里“不是本泳道的”那批键抄一份下来。
        下划线开头那一批是引擎自己的（_seen_ever 跑一次就一定会变），
        刻意排除，不然这条判据永远为 False 等于没有。"""
        out = {}
        for k in sorted(vars(obj).keys()):
            if k.startswith(u"d_a1") or k.startswith(u"_"):
                continue
            out[k] = d_a1_pv(getattr(obj, k))
        return out

    # =================================================================
    # M2 的靶层：纯黑底 + 一根居中纯白竖条。两种唯一差别就是宽度倍数。
    #   同宽（fw=1.0）  => 落点 = xalign*(W-child_w) 恒为 0 ⇒ 位移必须为 0
    #   1.7 倍宽        => 满行程位移 = 0.7 * 屏幕宽
    # 这条推导的依据：display/transform.py set_xalign 同时写 xpos 与 xanchor。
    # =================================================================
    def d_a1_mk_target(fw):
        W, H = D_A1_W, D_A1_H
        lw = int(round(W * fw))
        box = Fixed(xsize=lw, ysize=H)
        box.add(Solid(u"#000000", xsize=lw, ysize=H, xpos=0, ypos=0))
        box.add(Solid(u"#ffffff", xsize=8, ysize=H,
                      xpos=int(round(lw * 0.5 - 4)), ypos=0))
        return box

    D_A1_TGT_SAME = d_a1_mk_target(1.0)
    D_A1_TGT_WIDE = d_a1_mk_target(1.70)

    # 靶屏用"字典开关 + hide/show 重算"来切四种组合，不用 show/at_list 那套：
    # 任务书点名的坑就是"同 tag 再 show 只换属性、不重置 transform/位置"，
    # 而我要的恰恰是每次测量都从零开始。
    D_A1_DRIFT = {u"wide": False, u"a1": True}

    def d_a1_dshow(wide, a1, frames=4):
        D_A1_DRIFT[u"wide"] = bool(wide)
        D_A1_DRIFT[u"a1"] = bool(a1)
        renpy.hide_screen(u"d_a1_tgt")
        renpy.show_screen(u"d_a1_tgt")
        d_a1_frames(frames, 0.02, u"tgt")
        return None

# ---------------------------------------------------------------------
# 静态端点 transform：只取 d_a1_drift_far / d_a1_drift_near 的两端取值，
# 不含时间轴 ⇒ 测量与"要不要跑满 170 秒"无关，几何完全等价（ATL 只是在这两端插值）。
# ---------------------------------------------------------------------
transform d_a1_probe_a1:
    xalign 1.0
    yalign 0.0

transform d_a1_probe_a0:
    xalign 0.0
    yalign 0.0

# 专给"ATL 在 screen 里到底会不会自己往前走"这条测量用的快版：
# 周期 1 秒、满行程 0.7W ≈ 560px ⇒ 只要 ATL 真的在推进，位移就一定看得见。
# 与产品用的 d_a1_drift_far 只差周期，机制完全相同（同一个 ATL 引擎、同一个 at 子句）。
transform d_a1_probe_fast:
    xalign 1.0
    yalign 0.0
    block:
        linear 1.0 xalign 0.0
        linear 1.0 xalign 1.0
        repeat


screen d_a1_tgt():
    tag d_a1_tgt
    zorder 100

    if D_A1_DRIFT[u"wide"]:
        if D_A1_DRIFT[u"a1"]:
            add D_A1_TGT_WIDE at d_a1_probe_a1
        else:
            add D_A1_TGT_WIDE at d_a1_probe_a0
    else:
        if D_A1_DRIFT[u"a1"]:
            add D_A1_TGT_SAME at d_a1_probe_a1
        else:
            add D_A1_TGT_SAME at d_a1_probe_a0


screen d_a1_tgt_atl():
    tag d_a1_tgt
    zorder 100

    add D_A1_TGT_WIDE at d_a1_probe_fast


# =====================================================================
# 探针
# =====================================================================

label d_a1_p_env:

    python:
        d_a1_log(u"ENV|ver={}|tuple={}|basedir={}|virtual={}x{}|test={}|gl2={}".format(
            renpy.version_string, repr(renpy.version_tuple), renpy.config.basedir,
            renpy.config.screen_width, renpy.config.screen_height,
            renpy.is_in_test(), renpy.config.gl2))
        d_a1_log(u"ENV|variants={}".format(repr(list(renpy.config.variants))))
        # ---- 收拢轮改写 ----
        # 这里原先那六行裸读的是 d_a1_pref_installed / d_a1_pref_motion /
        # config.preferences / config.all_preferences —— 前两个符号连同"往引擎偏好页
        # 注入"那一手已经整条删掉，后两个在没有 classic 偏好页时根本不存在
        # （裸读会把这个探针变成一次异常）。现在所有读数一律走
        # d_a1_global_snapshot()（内部逐项 safe_read），并把出厂对照判据
        # SCOPE-BOOT-FACTORY 也落在这里：本 suite 的第一个 testcase 之前没有任何
        # 东西进过本泳道演示页 ⇒ 这就是"不打开演示页时全局项等于出厂值"的正面读数。
        d_a1_log(u"ENV|snapshot|" + u" ".join(
            u"{}={}".format(k, v) for k, v in sorted(d_a1_global_snapshot().items())))
        d_a1_factory_check(u"env")
        d_a1_log(u"ENV|layers={!r}|sticky={!r}|ctx_clear={!r}".format(
            list(renpy.config.layers), list(renpy.config.sticky_layers),
            list(renpy.config.context_clear_layers)))
        d_a1_log(u"ENV|mm_root.bg={!r}|gm_root.bg={!r}".format(
            style.mm_root.background, style.gm_root.background))
        d_a1_log(u"ENV|menu_bg screen={} | motion default={!r}".format(
            renpy.has_screen(u"d_a1_menu_bg"), persistent.d_a1_menu_motion))
        for p in [u"screenshot", u"screenshot_to_bytes", u"get_save_data", u"save", u"load",
                  u"restart_interaction", u"has_label", u"has_screen", u"is_in_test",
                  u"get_screen", u"show_screen", u"hide_screen", u"call_in_new_context",
                  u"config.preferences", u"config.all_preferences", u"config.main_menu",
                  u"config.game_menu", u"pause"]:
            d_a1_api(u"env", p)

    lab_sys "d_a1 env done"

    return


label d_a1_p_layers:

    python:
        d_a1_log(u"LAYERS|virtual={}x{}".format(D_A1_W, D_A1_H))
        for nm, w, h in d_a1_layer_sizes():
            d_a1_log(u"LAYERS|{}|{}x{}|wider_than_screen={}".format(nm, w, h, w > D_A1_W))
        d_a1_log(u"LAYERS|motes_total={}".format(d_a1_motes))

    lab_sys "d_a1 layers done"

    return


label d_a1_p_drift:

    python:
        # 先把产品背景屏撤掉、master 清空，保证画面上只剩靶层
        renpy.scene()
        renpy.hide_screen(u"d_a1_bg", u"master")
        d_a1_log(u"DRIFT|virtual={}x{}".format(D_A1_W, D_A1_H))

        d_a1_dshow(False, True)
        a0 = d_a1_bar_x(u"same_xalign_1.0")
        d_a1_dshow(False, False)
        a1 = d_a1_bar_x(u"same_xalign_0.0")
        d_a1_probe_bar(a0, a1, 0, u"same-width layer expect ZERO travel")
        d_a1_shot(u"tgt_same")

        d_a1_dshow(True, True)
        b0 = d_a1_bar_x(u"wide_xalign_1.0")
        d_a1_dshow(True, False)
        b1 = d_a1_bar_x(u"wide_xalign_0.0")
        d_a1_probe_bar(b0, b1, int(round(0.70 * D_A1_SURF[u"w"])),
                       u"1.70x layer expect 0.70*window travel")
        d_a1_shot(u"tgt_wide")

        renpy.hide_screen(u"d_a1_tgt")
        renpy.scene()

    lab_sys "d_a1 drift done"

    return


label d_a1_p_atl:

    python:
        # 这条测量回答一个设计层面的关键问题：ATL transform 挂在 screen 的 at 子句上，
        # 在 rpytest 的加速时钟下会不会自己往前走？不会的话"漂移/呼吸"就是假的。
        renpy.scene()
        renpy.hide_screen(u"d_a1_bg", u"master")
        renpy.hide_screen(u"d_a1_tgt", u"screens")
        renpy.show_screen(u"d_a1_tgt_atl")
        d_a1_frames(4, 0.02, u"atl_settle")
        p0 = d_a1_bar_x(u"atl_frame0")
        d_a1_frames(120, 0.02, u"atl_run120")
        p1 = d_a1_bar_x(u"atl_after120")
        d_a1_frames(300, 0.02, u"atl_run300")
        p2 = d_a1_bar_x(u"atl_after420")
        d_a1_log(u"ATLWALL|p0={}|p1={}|p2={}|moved120={}|moved420={}|verdict_moving={}".format(
            p0, p1, p2, p1 - p0, p2 - p0, (p0 != p1) or (p0 != p2)))
        d_a1_shot(u"atl_probe")
        renpy.hide_screen(u"d_a1_tgt")
        renpy.scene()

    lab_sys "d_a1 atl done"

    return


label d_a1_p_stillness:

    python:
        # 分支一：开关关掉 => 背景屏只剩一张静态图 => 连续多帧必须字节全等
        d_a1_set_motion(False)
        renpy.scene()
        renpy.hide_screen(u"d_a1_bg", u"master")
        renpy.show_screen(u"d_a1_menu_bg", _layer=u"master")
        d_a1_frames(4, 0.02, u"still_settle")
        a = d_a1_png()
        d_a1_frames(40, 0.02, u"still_a")
        b = d_a1_png()
        d_a1_frames(60, 0.02, u"still_b")
        c = d_a1_png()
        d_a1_log(u"M1|OFF|f0==f40={!r}|f0==f100={!r}|diff={!r}".format(
            a == b, a == c, d_a1_diff_at(a, c)))
        d_a1_shot(u"branch_still")

        # 分支二：开关打开 => 同一个屏、同一套取样 => 必须字节不同（真在动）
        d_a1_set_motion(True)
        renpy.hide_screen(u"d_a1_bg", u"master")
        renpy.show_screen(u"d_a1_menu_bg", _layer=u"master")
        d_a1_frames(4, 0.02, u"motion_settle")
        e = d_a1_png()
        d_a1_frames(40, 0.02, u"motion_a")
        f = d_a1_png()
        d_a1_frames(60, 0.02, u"motion_b")
        g = d_a1_png()
        d_a1_log(u"M1|ON|f0!=f40={!r}|f0!=f100={!r}|diff={!r}".format(
            e != f, e != g, d_a1_diff_at(e, g)))
        d_a1_shot(u"branch_motion")
        d_a1_log(u"M1|VERDICT|still_is_static={!r}|motion_really_changes={!r}".format(
            (a == b) and (a == c), (e != f) or (e != g)))
        renpy.hide_screen(u"d_a1_bg", u"master")
        renpy.scene()

    lab_sys "d_a1 stillness done"

    return


label d_a1_p_roundtrip:

    call d_a1_roundtrip from _call_d_a1_roundtrip_probe

    python:
        # 正常返回（没有触发读档跳转）的那条路也要留证据 + 收尾标记
        for i, s in enumerate(d_a1_rt_lines):
            d_a1_log(u"RT|{:02d}|{}".format(i, s))
        if not d_a1_rt_lines:
            d_a1_log(u"RT|EMPTY (roundtrip did not run)")

    lab_sys "d_a1 roundtrip done"

    return


label d_a1_p_bye2:

    python:
        # 和 d_a1_p_bye 的区别：这一个**不碰 persistent**。
        # 跨进程取证的第二轮（d_a1cr）靠的就是磁盘上那份 persistent 不被
        # 任何收尾代码改动，否则"重启后还保持"就成了自己拨回去的假证。
        d_a1_log(u"BYE2|hard exit, persistent untouched")
        import os as d_a1_os_b2
        d_a1_os_b2._exit(0)

    return


label d_a1_p_dump:

    python:
        # 把前面几个探针打下来的 d_a1_rt_lines / 关键状态再汇总一遍，
        # 方便只看这一份日志就能下结论（suite 之间不共享 label 执行顺序时的兜底）。
        d_a1_log(u"DUMP|motion={!r}|shots_dir={}".format(
            d_a1_motion_on(), D_A1_SHOTS))
        d_a1_log(u"DUMP|snapshot|" + u" ".join(
            u"{}={}".format(k, v) for k, v in sorted(d_a1_global_snapshot().items())))
        try:
            d_a1_log(u"DUMP|shots={!r}".format(sorted(d_a1_os.listdir(D_A1_SHOTS))))
        except Exception as e:
            d_a1_log(u"DUMP|shots EXC={!r}".format(e))

    lab_sys "d_a1 dump done"

    return


label d_a1_p_bye:

    python:
        d_a1_log(u"BYE|hard exit")
        try:
            persistent.d_a1_menu_motion = True
        except Exception:
            pass
        import os as d_a1_os_bye
        d_a1_os_bye._exit(0)

    return


# =====================================================================
# suites：拆三组，一组炸了不牵连另两组留证据
# =====================================================================

# ★★★ 法度（收拢轮 2026-09-11：改回"沙盒没有主菜单"这条原前提）：
#   开机不再停在经典主菜单：本队删掉了 layout.defaults()，启动路径回到出厂的
#   "直接进 label start"（00start.rpy:306-308 那句 renpy.jump("start")）。于是：
#     1) 探针类 testcase 照旧用 run Jump("<probe label>") 进；
#     2) 用户路径类 testcase 现在必须先 run Jump("d_a1_demo") 进本泳道自己的演示页，
#        再 click 页面上的按钮。收拢前那两句 click "D-A1 BACKDROP DEMO" /
#        click "Preferences" 所依赖的两张引擎页面在本沙盒已经不存在了
#        （那正是本轮要的效果），而它们当年能点到的东西现在全在演示页里。
#   仍然**不要**在 before 钩子里写 run MainMenu(confirm=False)：
#     一、本沙盒无 screens.rpy ⇒ 没有 screen "main_menu"，那个 if 恒为真；
#     二、d_s1 / d_s2 / testcases 三个队的 before 钩子全都指着"沙盒没有主菜单"
#         这个前提（收拢前是本队把它推翻了，现在前提回来了）；
#     三、MainMenu 动作本体是 renpy.full_restart(...)（00action_menu.rpy:237），
#         在启动期的 call_in_new_context("_main_menu")（00start.rpy:301）里再嵌
#         一层全重启不可靠（第一次跑 d_a1a 实测崩在 preferences_screen 渲染里）。
#   等画面稳定用 `advance until <selector>` / `pause until <selector>`（Until 节点
#   testast.py:1264-1333：先查右端条件，不满足才把左端节点重跑一遍，超 240s 报
#   RenpyTestTimeoutError），比原来一句 `pause 1.5` 硬猜稳。两者区别只在左端：
#   pause 只等不动，advance 会顺手 dismiss 一遍对话 —— 等"某个 call screen 出现"
#   用 advance（它能把 run Jump 之前那遍对话让开），等"某句台词本身"用 pause
#   （不然会把要截的那一句翻走）。选择器形式见 testparser.py:733-788。
#   ★ 需要"两张图字节全等"的判据，先把鼠标 move pos D_A1_MOUSE 钉到固定坐标再拍。

testsuite d_a1a:

    setup:
        $ _test.timeout = 240.0
        $ _test.transition_timeout = 20.0

    # ==== 新增判据（收拢轮真正要交付的那件事，任务书要求的"≥ 2 条出厂值判据"的前两条）====
    #   本 testcase 是本 suite 的第一个，之前没有任何东西进过 d_a1_demo，
    #   所以它量到的是"共享沙盒刚开机"那个状态。两条判据：
    #     SCOPE-BOOT-FACTORY  逐项比对出厂值（d_a1_factory_check，10 项）
    #     M0-BOOT-STATIC      即使 persistent.d_a1_menu_motion 是"开"，开机画面上
    #                         隔 1.8s 连拍两张也必须字节全等 ⇒ 本泳道的动效根本没有
    #                         装在共享环境里（与收拢前"主菜单必须不同"正好相反）
    testcase d_a1a_factory:
        $ _test.screenshot_directory = D_A1_SHOTS
        python:
            d_a1_mkdir()
            # 把开关拨到出厂值"开"再量：M0-BOOT-STATIC 只有在"开关是开的"前提下
            # 才有意义（否则"画面不动"可以是开关本来就关着）。这一步只写本泳道
            # 自己那个 persistent 字段，不碰任何全局项（全局项由下面 factory_check 量）。
            d_a1_bg_set(True, u"boot_factory_preset")
        pause until "沙盒冒烟测试"
        move pos D_A1_MOUSE
        pause 2.0
        screenshot "a0_boot_sandbox"
        pause 1.8
        screenshot "a0b_boot_sandbox_later"
        python:
            d_a1_log(u"BOOTFACTORY|motion_setting={!r}|bg_on_master={!r}".format(
                d_a1_motion_on(), d_a1_bg_showing()))
            d_a1_factory_check(u"boot")
            d_a1_snap(u"boot")
            d_a1_grade_pair("a0_boot_sandbox", "a0b_boot_sandbox_later",
                            True, u"M0-BOOT-STATIC")

    testcase d_a1a_env:
        run Jump("d_a1_p_env")
        advance until "d_a1 env done"

    testcase d_a1a_layers:
        run Jump("d_a1_p_layers")
        advance until "d_a1 layers done"

    testcase d_a1a_drift:
        run Jump("d_a1_p_drift")
        advance until "d_a1 drift done"

    testcase d_a1a_atl:
        run Jump("d_a1_p_atl")
        advance until "d_a1 atl done"

    testcase d_a1a_stillness:
        run Jump("d_a1_p_stillness")
        advance until "d_a1 stillness done"

    testcase d_a1a_bye:
        run Jump("d_a1_p_bye")


testsuite d_a1b:

    setup:
        $ _test.timeout = 240.0
        $ _test.transition_timeout = 20.0

    # ---- 用户验收路径的实景走查（收拢后的样子）----
    #   进演示页 -> 动效两帧必须不同 -> 点勾选框翻成静态 -> 静态两帧必须全等
    #   -> A/B 对照 -> 自检读数 -> 把开关拨回开 -> 出页回沙盒 -> 出页后必须静止
    #   M1-ON-WALL / M3-DEMOFLIP / M1-OFF-WALL 是收拢前那三条的同名同款判据，
    #   只是量的位置从"经典主菜单"挪到"本泳道演示页"（那两页现在不存在了）；
    #   SCOPE-DEMO-EFFECTIVE / M0-EXIT-STATIC / SCOPE-EXIT-RESTORED 是本轮新增。
    testcase d_a1b_walk:
        $ _test.screenshot_directory = D_A1_SHOTS
        python:
            # 开头强制把开关拨回开：上一个 testcase / 上一次跑批崩在中间时
            # persistent 是不确定值，而这条走查的 b2..b7 序列预设"进来是开、点一下变关"。
            d_a1_bg_set(True, u"walk_enter")
            # 进页前：先量一遍出厂值（本 suite 之前没有任何东西进过演示页），
            # 再存基线快照，出页后逐项对账。
            d_a1_factory_check(u"walk")
            d_a1_snap(u"walk_pre")
        pause until "沙盒冒烟测试"
        # run Jump 的本体就是在当前交互里 behavior.run(Jump(...))（testast.py:988-1005
        # 配 behavior.py:384-411），Jump 是 FlowException，由 Context.invoke 接住
        # ⇒ 与屏上 textbutton 挂 Jump 动作同机制，当场就跳，不需要先 dismiss。
        run Jump("d_a1_demo")
        pause until screen "d_a1_home"
        pause 1.5
        move pos D_A1_MOUSE
        screenshot "b2_demo_page_motion_on"
        python:
            # 新增判据（作用域真的生效）：进页后本泳道那张背景屏确实在 master 上。
            # "效果仍可看"的另一半由下面 M1-ON-WALL 的像素判据说话。
            d_a1_log(u"SCOPE-DEMO-EFFECTIVE|bg_on_master={!r}|home_screen={!r}|motion={!r}|VERDICT={}".format(
                d_a1_bg_showing(),
                renpy.get_screen(u"d_a1_home") is not None,
                d_a1_motion_on(), d_a1_bg_showing()))
        pause 1.8
        screenshot "b2b_demo_page_motion_on_later"
        click "Backdrop motion"
        pause 1.5
        move pos D_A1_MOUSE
        screenshot "b3_demo_page_motion_off"
        pause 1.8
        screenshot "b3b_demo_page_motion_off_later"
        click "Still-image inset"
        pause 1.2
        screenshot "b4_demo_page_inset"
        click "Still-image inset"
        pause 1.0
        click "Self-test readout"
        pause until screen "d_a1_report"
        pause 1.2
        screenshot "b5_layer_readout"
        click "Close"
        pause until screen "d_a1_home"
        # 出页前把开关拨回开（进页时也是开）：一是"持久化开关被用户改过"不算作用域
        # 泄漏，二是这样下面的快照对账可以零忽略项（不然 persist_motion 必不相等）。
        click "Backdrop motion"
        pause 1.2
        click "Back to sandbox"
        pause until "沙盒冒烟测试"
        move pos D_A1_MOUSE
        pause 2.0
        screenshot "b6_back_to_sandbox"
        pause 1.8
        screenshot "b7_back_to_sandbox_later"
        python:
            d_a1_log(u"WALK|b2 vs b2b (demo page, motion ON, 1.8s apart)")
            d_a1_grade_pair("b2_demo_page_motion_on", "b2b_demo_page_motion_on_later",
                            False, u"M1-ON-WALL")
            d_a1_log(u"WALK|b2 vs b3 (flip on the demo page)")
            d_a1_grade_pair("b2_demo_page_motion_on", "b3_demo_page_motion_off",
                            False, u"M3-DEMOFLIP")
            d_a1_log(u"WALK|b3 vs b3b (demo page, motion OFF, 1.8s apart)")
            d_a1_grade_pair("b3_demo_page_motion_off", "b3b_demo_page_motion_off_later",
                            True, u"M1-OFF-WALL")
            # 新增（像素侧）：出页之后沙盒画面必须回到静止（没有残留动效）
            d_a1_log(u"WALK|b6 vs b7 (sandbox after leaving the demo page)")
            d_a1_grade_pair("b6_back_to_sandbox", "b7_back_to_sandbox_later",
                            True, u"M0-EXIT-STATIC")
            # 新增（快照侧）：出页后的全局快照与进页前逐项相等
            d_a1_snap(u"walk_post")
            d_a1_snap_compare(u"SCOPE-EXIT-RESTORED", u"walk_pre", u"walk_post")

    # ---- 本泳道自建的局部偏好页（取代收拢前的"引擎 Preferences 页"）----
    #   同样是"勾一下背景当场翻面 / 再勾回来必须同一张静态图"，但页与控件全在我
    #   自己的 screen 里，不依赖 config.preferences、也不碰 style.prefs_slider 一族。
    #   另外量三条 dim：按一下必须变暗（M3-DIMSTEP）、变暗后本身不颤（M1-DIM-STATIC）、
    #   按 reset 数值必须回到 0.00（DIM-RESET 那条读数是数字判据，不比像素）。
    testcase d_a1b_prefs:
        $ _test.screenshot_directory = D_A1_SHOTS
        python:
            d_a1_bg_set(False, u"prefs_enter")
            d_a1_snap(u"prefs_pre")
        pause until "沙盒冒烟测试"
        run Jump("d_a1_demo")
        pause until screen "d_a1_home"
        pause 1.2
        click "Open local preferences page"
        pause until screen "d_a1_prefs"
        pause 1.5
        move pos D_A1_MOUSE
        screenshot "c1_localprefs_motion_off"
        python:
            # 背景屏在同一语境里跟着进页（master 不随语境切换被清，而这里连语境都没切）
            d_a1_log(u"PREFS|bg_on_master={!r}|prefs_screen={!r}|home_screen={!r}".format(
                d_a1_bg_showing(),
                renpy.get_screen(u"d_a1_prefs") is not None,
                renpy.get_screen(u"d_a1_home") is not None))
            d_a1_focus_dump(u"localprefs")
        click "Backdrop motion"
        pause 1.8
        screenshot "c2_localprefs_motion_on"
        click "Backdrop motion"
        pause 1.5
        move pos D_A1_MOUSE
        screenshot "c3_localprefs_motion_off_again"
        python:
            d_a1_log(u"PREFS|persistent now={!r}".format(persistent.d_a1_menu_motion))
            d_a1_grade_pair("c1_localprefs_motion_off", "c2_localprefs_motion_on",
                            False, u"M3-PREFSFLIP")
            d_a1_grade_pair("c1_localprefs_motion_off", "c3_localprefs_motion_off_again",
                            True, u"M1-PREFS-STATIC")
        # ---- 局部强度：收拢前这个需求是靠夹 style.prefs_slider 高度满足的，现在不需要 ----
        # ★ 选择器跟屏上文案同步改短（d-a1-prefs.rpy 里那段★★：长名字在 hbox 里会
        #   被挤成 1/2/3 行、第三个按钮还会溢出 frame 右边）。minus/plus/reset 三个词
        #   互不包含，testfocus 的“包含匹配 + 取最短”仍然只会命中一个。
        click "Dim plus"
        pause 1.2
        screenshot "c5_localprefs_dim_plus"
        $ d_a1_dim_after_plus = d_a1_dim_word()
        pause 1.8
        screenshot "c5b_localprefs_dim_plus_later"
        click "Dim reset"
        pause 1.2
        move pos D_A1_MOUSE
        screenshot "c6_localprefs_dim_reset"
        python:
            d_a1_log(u"DIM|after_plus={!r}|after_reset={!r}|step_is_020={!r}|reset_to_zero_verdict={!r}".format(
                d_a1_dim_after_plus, d_a1_dim_word(),
                d_a1_dim_after_plus == u"0.20", d_a1_dim_word() == u"0.00"))
            d_a1_grade_pair("c3_localprefs_motion_off_again", "c5_localprefs_dim_plus",
                            False, u"M3-DIMSTEP")
            d_a1_grade_pair("c5_localprefs_dim_plus", "c5b_localprefs_dim_plus_later",
                            True, u"M1-DIM-STATIC")
            # 回到"强度 0.00 + 静态分支"必须与 c3 是同一张图（局部 overlay 真被拆掉了）
            d_a1_grade_pair("c3_localprefs_motion_off_again", "c6_localprefs_dim_reset",
                            True, u"M1-DIM-RESTORED")
        # 开关此刻已经自己回到进页时的 OFF（c1 OFF -> c2 ON -> c3 OFF），所以不再多点一下：
        # 多拨一次会让下面的快照对账在 persist_motion 上必不相等。
        pause 1.0
        click "Back to demo page"
        pause until screen "d_a1_home"
        click "Back to sandbox"
        pause until "沙盒冒烟测试"
        python:
            d_a1_snap(u"prefs_post")
            d_a1_snap_compare(u"SCOPE-EXIT-RESTORED-PREFS", u"prefs_pre", u"prefs_post")

    testcase d_a1b_dump:
        $ _test.timeout = 240.0
        run Jump("d_a1_p_dump")
        advance until "d_a1 dump done"

    testcase d_a1b_bye:
        run Jump("d_a1_p_bye")


testsuite d_a1c:

    setup:
        $ _test.timeout = 240.0
        $ _test.transition_timeout = 20.0

    # ---- 用户路径：进演示页 -> 点 Save / load round-trip check
    #   收拢前这一段的入口是主菜单上那颗我自己 append 进 config.main_menu 的按钮，
    #   现在那颗按钮没了（主菜单本身也没了，config.main_menu 回到出厂 5 项），
    #   所以进页改成 run Jump("d_a1_demo")；从"点页面上那颗按钮"往后全是真人点击。
    #   和下面 run Jump 那条探针的区别只在于"回退日志有多丰富"：真人是经过多次
    #   交互进来的，日志里才可能有带标签的那一条（rollback.py:873-892 只认
    #   标签名字串），in-process renpy.load 才可能成。
    testcase d_a1c_rtclick:
        $ _test.screenshot_directory = D_A1_SHOTS
        python:
            d_a1_bg_set(True, u"rtclick_enter")
            # ★ 判别字段的“存档前基线”：在更早的一个节点里写，后面的阶段1 不碰它，
            #   阶段3 会在存档之后把它改成 post-save。于是 AFTER LOAD 的读数就不带
            #   “被重跑”歧义（见 d-a1-prefs.rpy 阶段3 上方那段）。
            persistent.d_a1_disc = u"in-earlier-interaction"
            d_a1_log(u"RTDISC|baseline written={!r}".format(persistent.d_a1_disc))
            # 进页前的全局快照：出页后逐项对账（本 suite 自带一条作用域回归）
            d_a1_factory_check(u"rt")
            d_a1_snap(u"rt_pre")
        pause until "沙盒冒烟测试"
        run Jump("d_a1_demo")
        pause until screen "d_a1_home"
        pause 1.5
        move pos D_A1_MOUSE
        screenshot "e0_demo_before_rt"
        click "Save / load round-trip check"
        pause 1.5
        screenshot "e1_demo_after_rt"
        advance until "d_a1 roundtrip done"
        screenshot "e2_after_load_motion_now"
        # 推帧用 pause 节点，不用 python 里的 d_a1_frames()：实测后者在
        # testcase 的 python 节点里会撞 Cannot start an interaction in the middle
        # of an interaction（日志 FRAMES|EXC=...），等于一帧没推；而 pause 节点是
        # 驱动自己的交互循环，真在泵帧（本文件头部约束 4 的 b1/b1b 就是这么拿到的）。
        pause 2.0
        screenshot "e3_after_load_motion_later"
        python:
            d_a1_log(u"RTCLICK|lines={!r}".format(len(d_a1_rt_lines)))
            for i, s in enumerate(d_a1_rt_lines):
                d_a1_log(u"RTC|{:02d}|{}".format(i, s))
            d_a1_log(u"RTCLICK|motion={!r}|flag={!r}".format(
                d_a1_motion_on(), d_a1_rt_flag()))
            d_a1_log(u"RTALIVE|bg on master={!r}|readout={!r}|raw persistent={!r}|session has no shadow={!r}".format(
                renpy.get_screen(u"d_a1_bg", u"master") is not None, d_a1_motion_on(),
                getattr(persistent, u"d_a1_menu_motion", u"<none>"),
                renpy.session.get(u"d_a1_menu_motion", u"<none>") == u"<none>"))
            d_a1_grade_pair("e0_demo_before_rt", "e1_demo_after_rt",
                            False, u"M3-RTFLIP")
            d_a1_grade_pair("e2_after_load_motion_now", "e3_after_load_motion_later",
                            False, u"M1-RT-MOTION")
        # ---- 收拢轮补的收尾：让演示循环转完那一圈，再出页对账 ----
        #   d_a1_roundtrip 末尾那句 lab_sys 是停在对话上的，要 advance 一下才能回到
        #   d_a1_demo 的 while；回到 while 时 d_a1_scope_ensure() 会自愈重挂背景屏
        #   （读档把 master 洗过一遍，这就是本仓那条"scene/读档会清 master"的坑），
        #   所以这里顺手量一次 ensure 到底有没有生效。
        advance until screen "d_a1_home"
        python:
            d_a1_log(u"RTENSURE|after_roundtrip_bg_on_master={!r}|home_screen={!r}".format(
                d_a1_bg_showing(), renpy.get_screen(u"d_a1_home") is not None))
        click "Back to sandbox"
        pause until "沙盒冒烟测试"
        python:
            d_a1_snap(u"rt_post")
            d_a1_snap_compare(u"SCOPE-EXIT-RESTORED-RT", u"rt_pre", u"rt_post")

    testcase d_a1c_roundtrip:
        run Jump("d_a1_p_roundtrip")
        advance until "d_a1 roundtrip done"

    testcase d_a1c_bye:
        run Jump("d_a1_p_bye")


# =====================================================================
# 跨进程重启取证（任务书"读档后状态要保持"最硬的一条证据）
#   为什么需要它：in-process renpy.load 在测试驱动下会撞上回退日志那关
#   （见 d_a1_rt_diag 打的 RTLOG 行与 LOAD-EXC），而"拨了开关 -> 关掉游戏 ->
#   重开 -> 开关还在"是用户真正会做的事，也是 persistent 的设计语义。
#   两轮跑批共用一个 --savedir（persistent 就住在 savedir 下：
#   persistent.py:270 + savelocation.py:137），第二轮由驱动加 -KeepSaves
#   不再清空。判据全在日志里，不在退出码里（reporter 不影响退出码）。
# =====================================================================
testsuite d_a1cw:

    setup:
        $ _test.timeout = 240.0
        $ _test.transition_timeout = 20.0

    # 进程 A：拨到"关"+ 留哨兵 + 显式落盘，然后硬退出
    testcase d_a1cw_write:
        $ _test.screenshot_directory = D_A1_SHOTS
        python:
            d_a1_mkdir()
        pause until "沙盒冒烟测试"
        python:
            # 这是"不打开本泳道演示页"的第二个现场（进程 A 刚开机）：先把出厂
            # 对照跑一遍留证，再才去写本泳道自己的 persistent。
            d_a1_factory_check(u"cw-boot")
            # renpy.save_persistent()（exports/persistentexports.py:211）是唯一
            # 把 persistent 写盘的公开入口；平时它只在正常退出时被调，而本仓
            # 收尾用的是 os._exit(0)（rpytest 打完不退出，纠偏 #24），硬退不
            # 会触发它 —— 所以这里必须显式调一次。
            persistent.d_a1_menu_motion = False
            persistent.d_a1_sentinel = u"A1-SENTINEL-42"
            renpy.save_persistent()
            d_a1_log(u"PERSIST-W|savedir={!r}|motion={!r}|sentinel={!r}".format(
                renpy.config.savedir, persistent.d_a1_menu_motion,
                persistent.d_a1_sentinel))
        pause 1.0
        move pos D_A1_MOUSE
        screenshot "d0_written_motion_off"
        python:
            d_a1_log(u"PERSIST-W|bye (persistent already on disk)")
            import os as d_a1_os_w
            d_a1_os_w._exit(0)


testsuite d_a1cr:

    setup:
        $ _test.timeout = 240.0
        $ _test.transition_timeout = 20.0

    # 进程 B（同一个 savedir）：开机先量出厂值，再走用户路径翻面
    #   ★ 两个 screenshot 之间插一个 pause 节点推帧。本仓实测：testcase 的
    #     python 节点里调 d_a1_frames() 会撞 Cannot start an interaction in the
    #     middle of an interaction（它自己包了 try/except，所以只是静默一帧没推），
    #     而 pause 节点走的是驱动自己的交互循环，真在泵帧：同一对判据在开着
    #     动效的演示页上隔 1.8s 两张图字节不同（M1-ON-WALL），在静态分支上全等
    #     （M1-OFF-WALL）—— 一边不等一边相等，才能说“静态分支真的是静态的”。
    #   ★ 翻面一律走用户路径（进演示页点页面上的勾选框），不再用 d_a1_bg_set
    #     在屏外 hide+show：实测那样做画面不跟着翻（见该函数上方★★那段）。
    #     收拢前这里是 click "Preferences" -> click "Toggle motion" -> click "Return"，
    #     那三颗按钮长在 classic 偏好页/主菜单上，现在两张页都不存在了（正是本轮
    #     要的效果），所以同一个语义改在我的演示页上量。
    testcase d_a1cr_read:
        $ _test.screenshot_directory = D_A1_SHOTS
        python:
            d_a1_mkdir()
        pause until "沙盒冒烟测试"
        python:
            v = getattr(persistent, u"d_a1_menu_motion", None)
            s = getattr(persistent, u"d_a1_sentinel", None)
            d_a1_log(u"PERSIST-R|savedir={!r}|motion={!r}|sentinel={!r}".format(
                renpy.config.savedir, v, s))
            d_a1_log(u"PERSIST-R|VERDICT|survived_process_restart={!r}|sentinel_ok={!r}".format(
                v is False, s == u"A1-SENTINEL-42"))
            # 这是"不打开本泳道演示页时全局项 = 出厂值"的第三个现场，而且它比前两个
            # 多证一件事：上一轮把开关写成了 False 并落盘，即使如此，全局项（layout /
            # style / config / master 层）也必须还是出厂样子 —— 开关值与污染无关。
            d_a1_factory_check(u"restart")
            d_a1_snap(u"restart_pre")
        move pos D_A1_MOUSE
        pause 2.0
        screenshot "f1_restarted_motion_off"
        pause 2.0
        screenshot "f2_restarted_motion_off_later"
        python:
            # 画面侧证据：重启后沙盒画面仍是静态的（隔 2.0s 的两张图字节全等）
            d_a1_grade_pair("f1_restarted_motion_off", "f2_restarted_motion_off_later",
                            True, u"M1-RESTART-STATIC")
        # ---- 用户路径翻面：进演示页（此刻开关是关 -> 静态）-> 点勾选框 ----
        run Jump("d_a1_demo")
        pause until screen "d_a1_home"
        pause 1.5
        move pos D_A1_MOUSE
        screenshot "f3_restarted_demo_static"
        click "Backdrop motion"
        pause 1.5
        move pos D_A1_MOUSE
        screenshot "f4_demo_motion_on_after_restart"
        pause 2.0
        screenshot "f5_demo_motion_on_later"
        # 把开关拨回进页时的值（关），再出页：这样下面的快照对账零忽略项
        # （开关被我真的拨过不算作用域泄漏，但不先把说清楚的那条分出来就提不开）
        click "Backdrop motion"
        pause 1.2
        click "Back to sandbox"
        pause until "沙盒冒烟测试"
        move pos D_A1_MOUSE
        python:
            d_a1_log(u"PERSIST-R|motion now={!r}|no session shadow written={!r}".format(
                d_a1_motion_on(),
                renpy.session.get(u"d_a1_menu_motion", u"<none>") == u"<none>"))
            # 动效侧两条：
            #   f4 vs f5 必须不同（跨进程重启后动效分支真在动）
            #   f3 vs f4 必须是两张图（同一页、只翻开关，分支真翻过去了）
            # ★ M2-RESTART-BRANCH 的比对方在收拢后换了一处：收拢前量的是
            #   “重启后的主菜单静态帧 vs 翻面后的主菜单帧”，那两张页现在不存在；
            #   换成“重启后的演示页静态帧 vs 同页翻面后的帧”，同页只换分支，
            #   归因比原来更硬（原那句里“页”与“分支”是提不开的）。
            d_a1_grade_pair("f4_demo_motion_on_after_restart", "f5_demo_motion_on_later",
                            False, u"M1-RESTART-MOTION")
            d_a1_grade_pair("f3_restarted_demo_static", "f4_demo_motion_on_after_restart",
                            False, u"M2-RESTART-BRANCH")
            # 出页后的快照与进页前逐项相等（进页前已把开关拨回关，所以零忽略项）
            d_a1_snap(u"restart_post")
            d_a1_snap_compare(u"SCOPE-EXIT-RESTORED-RESTART", u"restart_pre", u"restart_post")

    testcase d_a1cr_bye:
        run Jump("d_a1_p_bye2")


# =====================================================================
# d_a1d：验"本泳道进出不会把共享沙盒跑坏"
#   收拢前这个 suite 量的是另一件事：我调了 layout.defaults() 把启动路径
#   从"直接进 label start"改成"先停主菜单"，所以必须量"点了 Start Game 还能
#   不能回到主代理的 label start"。那一手现在整条删了，启动路径回到出厂，
#   于是同一个名字量的是本泳道仍然需要证的三件事：
#     1) 开机不需要任何东西就能到 label start（这句台词本身就是证据）；
#     2) 本泳道演示页进得去、画面真的换了（M4-STARTGAME，收拢前的同名判据）；
#     3) ★ 脏退出：不走 d_a1_scope_exit()、从演示页里直接 run Jump("start") 拉走，
#        本泳道那张 master 上的背景屏会不会留下来挂到别的队脸上——收拢前这一条
#        由"主菜单会整体重建"兜着，收拢后没那东西了，必须自己量（本仓已登记的
#        坑是"scene 会清空 master 层"，而 01main.rpy:9 恰好有一句 scene）。
#   本 suite 不改任何业务语义，收尾照旧走 d_a1_p_bye。
# =====================================================================
testsuite d_a1d:

    setup:
        $ _test.timeout = 240.0
        $ _test.transition_timeout = 20.0

    testcase d_a1d_startgame:
        $ _test.screenshot_directory = D_A1_SHOTS
        python:
            d_a1_mkdir()
            d_a1_bg_set(True, u"d_enter")
        pause until "沙盒冒烟测试"
        move pos D_A1_MOUSE
        pause 1.5
        screenshot "h1_boot_sandbox"
        python:
            # 开机就能量到出厂值，这本身就是"启动路径没被本队改过"的正面读数
            d_a1_factory_check(u"d_a1d")
            d_a1_log(u"START|before|bg_screen={!r}|say={!r}".format(
                renpy.get_screen(u"d_a1_bg", u"master") is not None,
                renpy.get_screen(u"say") is not None))
        run Jump("d_a1_demo")
        pause until screen "d_a1_home"
        pause 1.5
        move pos D_A1_MOUSE
        screenshot "h2_demo_page"
        python:
            d_a1_log(u"START|inside_demo|bg_screen={!r}|home={!r}|say={!r}".format(
                d_a1_bg_showing(), renpy.get_screen(u"d_a1_home") is not None,
                renpy.get_screen(u"say") is not None))
            d_a1_grade_pair("h1_boot_sandbox", "h2_demo_page",
                            False, u"M4-STARTGAME")
        # ---- 脏退出：不给 d_a1_scope_exit() 任何机会，直接从演示页里拉走 ----
        #   收拢前这一手不可能发生（退出点是 return，主菜单会整体重建）；收拢后
        #   它变成一个真实的失败模式：用户在页面上改主意、控制台 jump 到别处、
        #   或者别的队的代码直接 jump —— 我那屏在 master 上，而 master 不在
        #   config.context_clear_layers 里（收拢前★★取证那一段）。
        run Jump("start")
        pause until "沙盒冒烟测试"
        pause 1.5
        move pos D_A1_MOUSE
        screenshot "h3_after_dirty_jump"
        python:
            # 量“label start 里那句 scene 能不能替我把 master 上的屏洗掉”。两种
            # 结果都是知识，但只有第一种是可交付的：
            #   不在 ⇒ 本仓那条坑成立，异常走人不留残影；
            #   在   ⇒ 我会挂到别的队脸上，必须补一道“进页后每帧监控”或改挂别的层。
            d_a1_log(u"DIRTYEXIT|bg_still_on_master={!r}|say={!r}|VERDICT={}".format(
                d_a1_bg_showing(), renpy.get_screen(u"say") is not None,
                not d_a1_bg_showing()))
            d_a1_grade_pair("h1_boot_sandbox", "h3_after_dirty_jump",
                            True, u"M0-DIRTYEXIT-IDENTICAL")
        # ↓ 这一句就是“真的在 label start 里”的断言：01main.rpy:12 那句台词
        # 不出现就会在这里超时（报 RenpyTestTimeoutError，日志里也不会有下面那行）。
        # 收拢后它是“开机直接到 label start”的读数，不再需要 click "Start Game"。
        pause 1.0
        python:
            d_a1_log(u"START|VERDICT|reached_label_start=True")

    testcase d_a1d_bye:
        run Jump("d_a1_p_bye")


# =====================================================================
# d_a1z_reset：收尾把本泳道写进 persistent 的东西拨回出厂
#   任务书："沙盒 persistent 收尾要拨回出厂默认，别留下你调试时的开关状态；
#   别动其他泳道的 persistent 属性"。两个要求各自都有机器判据，不靠我保证：
#     RESET|...            只碰 d_a1_* 这一族：菜单开关回出厂 True，取证期间
#                          另埋的三个字段（sentinel / disc / stage3_only）直接
#                          delattr 掉（Persistent 是个普通 object，属性就在
#                          __dict__ 里，persistent.py:37-71），删不掉则退回置 None
#                          并把失败原因打在日志里。
#     RESET-NONA1|VERDICT  非 d_a1_、非下划线开头的那批键（=其他泳道的偏好项）
#                          连名字带值抄两份，改之前 / 存盘之后逐项比，必须全等。
#                          下划线开头那一批是引擎自己的（_seen_ever 跑一次就一
#                          定会变），刻意排除，不然这条判据永远为 False 等于没有。
#     RESET-DISK-VERDICT   把刚写盘那份 persistent 用 renpy.persistent.load()
#                          重新解一遍，以磁盘为准再看一眼（“写完回读核实”）。
#   ★ 为什么必须走 renpy.save_persistent()：本仓收尾用 os._exit(0) 硬退（rpytest
#     打完不退出，纠偏 #24），而正常退出时才会调的那次写盘根本不会发生。
#   ★ 为什么这个 suite 不带 --savedir：要修的正是工程默认那份
#     game/saves/persistent（跑批中间产物用的 tmp savedir 会被整目录删掉）。
# =====================================================================
testsuite d_a1z_reset:

    setup:
        $ _test.timeout = 240.0
        $ _test.transition_timeout = 20.0

    testcase d_a1z_write:
        python:
            # d_a1_pv / d_a1_pcopy 两个助手定在本文件的 init python 块里，
            # 原因见它们定义处上面★★那段（testcase 节点里的 def 互相看不见）。
            before_others = d_a1_pcopy(persistent)
            pd = dict(vars(persistent))
            mine = sorted([k for k in pd.keys() if k.startswith(u"d_a1")])
            d_a1_log(u"RESET-BEFORE|savedir={!r}|n_all_keys={}|d_a1_keys={!r}".format(
                renpy.config.savedir, len(pd), mine))
            for k in mine:
                d_a1_log(u"RESET-BEFORE|{}={!r}".format(k, d_a1_pv(pd[k])))
            # 其他泳道的属性到底有多少个、叫什么，全部落日志（汇报里要拿它说话）
            d_a1_log(u"RESET-BEFORE|n_other_keys={}|other_names={!r}".format(
                len(before_others), sorted(before_others.keys())))

            # ---- 拨回出厂 ----
            persistent.d_a1_menu_motion = True
            gone = []
            for k in mine:
                if k == u"d_a1_menu_motion":
                    continue
                try:
                    delattr(persistent, k)
                    gone.append(k)
                except Exception as e:
                    setattr(persistent, k, None)
                    gone.append(u"{}!<del:{}>".format(k, type(e).__name__))
            renpy.save_persistent()

            after = dict(vars(persistent))
            mine2 = sorted([k for k in after.keys() if k.startswith(u"d_a1")])
            d_a1_log(u"RESET|handled={!r}|keys_left={!r}|motion={!r}".format(
                gone, mine2, after.get(u"d_a1_menu_motion")))
            d_a1_log(u"RESET|VERDICT|factory_motion_true={!r}|no_extra_d_a1_keys={!r}".format(
                after.get(u"d_a1_menu_motion") is True,
                mine2 == [u"d_a1_menu_motion"]))

            after_others = d_a1_pcopy(persistent)
            bad = [k for k in sorted(set(before_others.keys()) | set(after_others.keys()))
                   if before_others.get(k, u"<gone>") != after_others.get(k, u"<gone>")]
            for k in sorted(before_others.keys()):
                if k in bad:
                    d_a1_log(u"RESET-NONA1|CHANGED|{}|{!r} -> {!r}".format(
                        k, before_others.get(k), after_others.get(k)))
            d_a1_log(u"RESET-NONA1|n={}|changed_keys={!r}|VERDICT={}".format(
                len(after_others), bad, not bad))
        pause 1.0
        python:
            # ★ 回读核实（任务书：“写完回读核实”）：上面那些都是内存里的 dict，
            #   不能证明盘上那份真的变了。这里直接拿 renpy.persistent.load()
            #   （persistent.py:218-250，读文件+zlib+loads，不碰内存里那个单例）
            #   把 config.savedir/persistent 重新解一遍，另打一条以磁盘为准的判据。
            #   ★★ 为什么上一轮只靠正则扫字节会看到那三个键名还在：
            #     persistent._changed 这个字典按字段名记“最后一次改动时间”
            #     （find_changes，persistent.py:183-215），删掉的字段名会永远留在
            #     _changed 里——那是引擎自己的账本，不是本泳道残留的开关。
            import renpy.persistent as d_a1_pmod
            d_a1_pf = d_a1_os.path.join(renpy.config.savedir, u"persistent")
            try:
                d_a1_disk = d_a1_pmod.load(d_a1_pf)
                d_a1_dk = sorted(vars(d_a1_disk).keys()) if d_a1_disk is not None else None
                d_a1_mine = [k for k in d_a1_dk if k.startswith(u"d_a1")] if d_a1_dk else None
                d_a1_log(u"RESET-DISK|path={!r}|loaded={!r}|d_a1_keys={!r}|motion={!r}".format(
                    d_a1_pf, d_a1_disk is not None, d_a1_mine,
                    getattr(d_a1_disk, u"d_a1_menu_motion", u"<absent>") if d_a1_disk is not None else u"<n/a>"))
                d_a1_log(u"RESET-DISK-VERDICT|only_factory_key_left={!r}|factory_motion_true={!r}".format(
                    d_a1_mine == [u"d_a1_menu_motion"],
                    bool(d_a1_disk is not None
                         and getattr(d_a1_disk, u"d_a1_menu_motion", None) is True)))
                # 其他泳道的键在盘上到底剩多少、叫什么（与内存那份 RESET-BEFORE 对得上就成）
                if d_a1_disk is not None:
                    d_a1_others = [k for k in d_a1_dk
                                   if not k.startswith(u"d_a1") and not k.startswith(u"_")]
                    d_a1_log(u"RESET-DISK|n_other_keys={}|other_names={!r}".format(
                        len(d_a1_others), d_a1_others))
            except Exception as e:
                d_a1_log(u"RESET-DISK|EXC={!r}|VERDICT=False".format(e))
        pause 1.0
        python:
            d_a1_log(u"RESET|bye")
            import os as d_a1_os_z
            d_a1_os_z._exit(0)
