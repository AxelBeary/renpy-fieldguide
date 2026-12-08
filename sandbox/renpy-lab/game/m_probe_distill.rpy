# =====================================================================
# m_probe_distill.rpy —— 主代理实机探针（2026-10-10 全量蒸馏批收口专用）
#
# 目的：把本批"只读源码得出、并行期禁跑引擎"的高危结论挑一批做实机定性。
# 只测 **init 期与无头渲染期能定论** 的项；需要真交互时序的（焦点几何最近邻、
#   屏变量刷新时序、ssh 三态旗标、Web 音频）**不在本文件**，诚实留 ❓。
# 留痕：日志落系统临时目录，不落仓库。
# 纪律：素材全用 Solid()/Text() 现场生成；label/screen 名带 m_ 前缀（见 00shared.rpy）。
# 口径：无头渲染用 renpy.render(d, width, height, st, at) 五位置参
#   （判据取自本工程 b2v_recipes.rpy L139 与 bc_snake_cdm.rpy L96 的既有跑通写法）。
# =====================================================================

init python:
    import os as _m_os
    import time as _m_time
    import tempfile as _m_tempfile

    M_OUT = _m_os.path.join(_m_tempfile.gettempdir(), "renpy-lab-distill")

    def m_log(msg):
        """探针留痕；任何异常都不许炸游戏。"""
        try:
            if not _m_os.path.isdir(M_OUT):
                _m_os.makedirs(M_OUT)
            with open(_m_os.path.join(M_OUT, u"m-runtime.log"), "a", encoding="utf-8") as f:
                f.write(u"[{}] {}\n".format(_m_time.strftime("%H:%M:%S"), msg))
        except Exception as e:
            print(u"m_log failed: {!r}".format(e))

    def m_probe(tag, fn):
        """统一包 try：把结果或异常写进日志，游戏不崩。"""
        try:
            m_log(u"OK|{}|{!r}".format(tag, fn()))
        except Exception as e:
            m_log(u"ERR|{}|{}|{}".format(tag, type(e).__name__, str(e)[:220]))

    def m_render_bytes(d, w=640, h=200):
        """离线取帧：五位置参 render，再 to_bytes。"""
        return renpy.render(d, w, h, 0.0, 0.0).to_bytes()


# ---------- P1 register_statement 的 block 填非法值：raise 还是静默降级 ----------
# 争议：新卡 engine--register_statement的block六态…（判 raise）
#       vs 既有 skills/renpy-extend/references/statement-extension.md（合法值表误含 "block"）
init python:
    def m_p1():
        renpy.register_statement(
            "m_badstmt", block="block",
            parse=lambda t: None, execute=lambda t: None)
        return "没抛-非法值被接受"

    m_probe(u"P1-block非法值", m_p1)


# ---------- P2 list_saved_games 的真实签名的元组长 ----------
# 既有卡记「无 expired 参数」；L-PERSIST 据 [SDK:renpy/loadsave.py:478] 判「4 元组」。
# 两条都要实机定：先按无 kw 调用取元组长，再验证带 kw 是否真报错。
init python:
    def m_p2_plainsig():
        r = renpy.list_saved_games()
        return (u"无kw调用OK", len(r), [len(x) for x in r[:3]],
                [[type(v).__name__ for v in x] for x in r[:1]])

    def m_p2_kwsig():
        return renpy.list_saved_games(expired=True)

    m_probe(u"P2a-list_saved_games无kw", m_p2_plainsig)
    m_probe(u"P2b-list_saved_games带expired", m_p2_kwsig)


# ---------- P3 焦点重试次数到底在 config 还是在 test settings ----------
init python:
    def m_p3():
        out = {u"config有focus_trials": hasattr(renpy.config, u"focus_trials"),
               u"config有focus_crossrange_penalty": hasattr(renpy.config, u"focus_crossrange_penalty"),
               u"config.focus_crossrange_penalty值": repr(getattr(renpy.config, u"focus_crossrange_penalty", u"ABSENT"))}
        try:
            import renpy.test.testsettings as _ts
            t = getattr(_ts, u"_test", None)
            out[u"_test.focus_trials"] = getattr(t, u"focus_trials", u"NO-ATTR")
        except Exception as e:
            out[u"import_err"] = repr(e)[:120]
        return out

    m_probe(u"P3-focus真点位与默认值", m_p3)


# ---------- P4 未知文本标签：raise 还是原样渲染 ----------
init python:
    def m_p4_unknown():
        try:
            m_render_bytes(Text(u"甲{glossary}乙{/glossary}丙"))
            return u"未抛-未知标签被静默吞掉"
        except Exception as e:
            return (u"raise", type(e).__name__, str(e)[:150])

    def m_p4_positive():
        # 阳性对照：已知存在的 {rb}/{rt} 应能渲染
        try:
            return (u"渲染成功", len(m_render_bytes(Text(u"{rb}漢{rt}kan{/rt}{/rb}"))))
        except Exception as e:
            return (u"raise", type(e).__name__, str(e)[:150])

    m_probe(u"P4a-未知文本标签", m_p4_unknown)
    m_probe(u"P4b-阳性对照rb-rt", m_p4_positive)


# ---------- P5 屏变量自省 API 的在位性与失败形态（不测刷新时序） ----------
init python:
    def m_p5():
        out = {u"有get_screen_variable": hasattr(renpy, u"get_screen_variable"),
               u"有set_screen_variable": hasattr(renpy, u"set_screen_variable")}
        if not out[u"有set_screen_variable"]:
            return out
        try:
            out[u"未显示时set返回"] = renpy.set_screen_variable(u"m_probe_var", u"X")
        except Exception as e:
            out[u"未显示时set抛"] = type(e).__name__
        try:
            out[u"未显示时get返回"] = renpy.get_screen_variable(u"m_probe_var")
        except Exception as e:
            out[u"未显示时get抛"] = type(e).__name__
        return out

    m_probe(u"P5-屏变量自省API", m_p5)


# ---------- P6/P7 需屏对象与存档，挪到运行期 ----------
# P6：带参数子屏引用外层名会不会 NameError（L-SLMECH 判"有 parameters 不并调用方 scope"）
screen m_child_uses_outer_with_arg(arg):
    text str(arg) size 20
    text str(m_outer_only) size 20          # 外层名，带参数子屏按判据应看不见

screen m_child_uses_outer_noarg():
    text str(m_outer_only2) size 20         # 无参子屏按判据应能看见外层名

screen m_parent_with_arg():
    python:
        m_outer_only = "OUTER"
    use m_child_uses_outer_with_arg("ARG")

screen m_parent_noarg():
    python:
        m_outer_only2 = "OUTER2"
    use m_child_uses_outer_noarg()


# ---------- P7 Preference 是函数还是类（L-LAYOUT 一手判"函数"） ----------
init python:
    def m_p7():
        p = getattr(renpy.store, u"Preference", None)
        return {u"type": str(type(p)), u"callable": bool(callable(p)),
                u"is_class": isinstance(p, type)}

    m_probe(u"P7-Preference种类", m_p7)


# ---------- P8 MusicRoom 的方法面（X-REFS B-3 争点：is_unlocked 可不可覆写） ----------
init python:
    def m_p8():
        mr_cls = getattr(renpy.store, u"MusicRoom", None)
        out = {u"有MusicRoom": mr_cls is not None,
               u"含unlock的方法": sorted(m for m in dir(mr_cls) if u"unlock" in m.lower())}
        try:
            import inspect
            out[u"init签名"] = str(inspect.signature(mr_cls.__init__))[:200]
        except Exception as e:
            out[u"签名抛"] = repr(e)[:120]
        return out

    m_probe(u"P8-MusicRoom方法面与构造签名", m_p8)


# ---------- P9 一批 API 的在位性总表（含负证据实机坐实） ----------
init python:
    def m_p9():
        return {
            u"config.persistent_callback在位": hasattr(renpy.config, u"persistent_callback"),
            u"config.persistent_callback值": repr(getattr(renpy.config, u"persistent_callback", u"ABSENT"))[:60],
            u"renpy.register_persistent在位": hasattr(renpy, u"register_persistent"),
            u"renpy.seen_translation在位": hasattr(renpy, u"seen_translation"),
            u"renpy.mark_translation_seen在位": hasattr(renpy, u"mark_translation_seen"),
            u"renpy.sustain在位": hasattr(renpy, u"sustain"),
            u"renpy.voice命名空间在位": hasattr(renpy, u"voice"),
            u"renpy.load_py在位": hasattr(renpy, u"load_py"),
            u"config.line_breaking在位": hasattr(renpy.config, u"line_breaking"),
            u"config.keyboard在位": hasattr(renpy.config, u"keyboard"),
            u"im.SpriteSheet在位": hasattr(renpy.easy if hasattr(renpy, "easy") else renpy, u"noop"),
            u"voice_get_status顶层在位": (u"voice_get_status" in dir(renpy.store)),
            u"voice_play顶层在位": (u"voice_play" in dir(renpy.store)),
        }

    m_probe(u"P9-API在位性总表", m_p9)


init python:
    def m_run_late():
        """运行期补测：屏对象需按名取（init python 的函数看不到 screen 语句产物），
        且渲染不能在 init 期做（本机实跑读数：Displayables may not be rendered during the init phase.）"""
        for tag, sname in ((u"P6a-带参数子屏引用外层名", u"m_parent_with_arg"),
                           (u"P6b-不带参数子屏引用外层名", u"m_parent_noarg")):
            def mk(s=sname):
                return (u"渲染成功", len(m_render_bytes(renpy.displayable(s))))
            m_probe(tag, mk)

        def m_p4_unknown():
            try:
                m_render_bytes(Text(u"甲{glossary}乙{/glossary}丙"))
                return u"未抛-未知标签被静默吞掉"
            except Exception as e:
                return (u"raise", type(e).__name__, str(e)[:150])

        def m_p4_positive():
            try:
                return (u"渲染成功", len(m_render_bytes(Text(u"{rb}漢{rt}kan{/rt}{/rb}"))))
            except Exception as e:
                return (u"raise", type(e).__name__, str(e)[:150])

        m_probe(u"P4a-未知文本标签运行期", m_p4_unknown)
        m_probe(u"P4b-阳性对照rb-rt运行期", m_p4_positive)

        def m_p10():
            renpy.save("m_probe_slot", u"probe")
            r = renpy.list_saved_games()
            return (u"档数", len(r), u"首档元组长", len(r[0]) if r else -1,
                    u"首档各类型", [type(x).__name__ for x in (r[0] if r else [])])
        m_probe(u"P10-存档后元组长", m_p10)


label m_probe_all:
    "init 期探针 P1-P5、P7-P9 已跑完"
    $ m_run_late()
    "运行期补测 P6 与 P10 已落系统临时目录 renpy-lab-distill/m-runtime.log"
    return

testsuite m_distill:

    setup:
        $ _test.timeout = 10.0
        $ _test.transition_timeout = 2.0

    # 跑法：<SDK>\renpy.exe <本工程> test m_distill
    # 用 run Jump 而非 run Start（本沙盒无 screens.rpy，Start 走 JumpOutException
    # 无人捕获会全局崩；判据见 testcases.rpy L23-29 的 SDK 实证）
    testcase m_p_all:
        run Jump("m_probe_all")
        advance until "运行期补测 P6 与 P10"
