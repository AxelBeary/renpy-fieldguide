# =====================================================================
# a5_verdicts.rpy —— A5 沙盒实测探针：裁定 23 号报告 §10 未证实项
#
# 领地：A 队 A5。文件名 a*，全部 label/screen 函数带 a5_ 前缀。
# 权威清单：（未公开的内部台账） §10
#   本文件覆盖可实测项：#1 #4 #5 #6(8.5.3 部分) #7 + A3 配音探针
#   #2 #3 归属 A4 只读 grep 路；#8 是判断题待用户拍板
#
# 素材纪律：零外部音频/图片/字体；截图与日志为运行时输出产物，收尾删除。
# 三态切换位均在本文件内注释控制，每次切换后必须清缓存再跑。
# =====================================================================

# ---------------------------------------------------------------------
# 探针基础设施（A3 观察路径 + 截图 + 日志）
# ---------------------------------------------------------------------
init -10 python:

    import os
    import tempfile

    def a5_log(msg):
        """探针日志：写系统临时目录（沙盒内不留痕）。"""
        p = os.path.join(
            os.path.join(tempfile.gettempdir(), "renpy-lab-a5"),
            "a5-probe-log.txt",
        )
        try:
            d = os.path.dirname(p)
            if not os.path.isdir(d):
                os.makedirs(d)
            with open(p, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
        except Exception as e:  # 探针绝不炸游戏
            print("a5_log failed:", repr(e))

    def a5_shot(name):
        """截图：落系统临时目录（运行时产物，收尾删除）。"""
        fn = os.path.join(
            os.path.join(tempfile.gettempdir(), "renpy-lab-a5"),
            name + ".png",
        )
        try:
            ok = renpy.screenshot(fn)
            a5_log("SHOT|%s|ok=%r" % (name, ok))
        except Exception as e:
            a5_log("SHOT|%s|EXC=%r" % (name, e))

    def a5_voice_logger(tlid):
        """A3 auto_voice callable 观察路径。

        引擎契约（renpy/common/00voice.rpy:364-367）：
          str  -> config.auto_voice.format(id=tlid)
          其他 -> config.auto_voice(tlid)
        tlid 取 context().translate_identifier / alternate / deferred。
        本探针返回 None -> fn=None -> 不命中 renpy.loadable -> 不播放任何音频。
        """
        a5_log("A3VOICE|lang=%r|tlid=%r" % (renpy.store._preferences.language, tlid))
        return None

    # A3：注册 auto_voice 观察路径（合法取值：str 或 callable）
    config.auto_voice = a5_voice_logger

    # -----------------------------------------------------------------
    # #5 三态切换位（config.py:1636 默认 False；translation/__init__.py:347 唯一消费点）
    # 实测流程：True / False / 注释（不设）三态各跑一次 translate lang_a5_*，
    # 每次切换后清缓存。终态必须保持注释（不设）。
    # [S4-1] TRUE 态跑于 2026-09-09 21:59
    # [S4-2] FALSE 态跑于 2026-09-09 22:00
    # [S4-3] UNSET 态跑于 2026-09-09 22:0x（不设=引擎默认 False）
    # -----------------------------------------------------------------
    # config.tlid_only_considers_say = True
    # config.tlid_only_considers_say = False

    # -----------------------------------------------------------------
    # #1/#7 RTL 切换位。
    # 实测修正：config.rtl 出厂默认就是 True（config.py:388 "Do we support
    # right-to-left languages?"，是 bidi 支持总开关，非「当前是否 RTL」）。
    # 默认态（True）基线截图已得（a5_rtl_ON.png，LTR 布局正常无镜像）。
    # 对照态：取消下一行注释 -> 清缓存 -> test a5_rtl_shot -> 得 BIDI_OFF 对照，
    # 跑完立即恢复注释。
    # -----------------------------------------------------------------
    # config.rtl = False  # [S5] 2026-09-09 22:11 对照态已跑完（a5_rtl_OFF.png 22:11:58），已恢复出厂注释态

# ---------------------------------------------------------------------
# #1/#7：RTL 下的 LTR 文本渲染与界面元素对照 screen
# 设计：同一 screen 同时放纯中文行、中英混合行、标点数字行、阿拉伯行、
#       按钮行（hbox 排列）、滚动条，OFF/ON 各截图一次对比。
# ---------------------------------------------------------------------
screen a5_rtl_probe():
    frame:
        align (0.5, 0.5)
        padding (40, 40)
        vbox:
            spacing 14
            text "纯中文行：海风沙盒实测。"
            text "混合行：中文 mixed with English 123."
            text "标点数字行：2026-09-09 (probe) n.1"
            text "阿拉伯行：مرحبا بالعالم"
            hbox:
                spacing 28
                textbutton "按钮甲" action NullAction() text_size 30
                textbutton "Button B" action NullAction() text_size 30
                textbutton "Кнопка В" action NullAction() text_size 30
            bar value 0.3 xsize 480

label a5_rtl_show:
    show screen a5_rtl_probe
    lab_a "A5 RTL 对照句：English line with 中文后缀 123."
    $ a5_shot("a5_rtl_" + ("ON" if renpy.config.rtl else "OFF"))
    hide screen a5_rtl_probe
    return

# ---------------------------------------------------------------------
# #4：点号 label 的翻译 ID 形态探针（SDK 算法 translation/__init__.py:317-321
#     unique_identifier: label.replace(".", "_") + "_" + digest[:8]）
# 预期（实测为准）：a5_h.who 下的块 -> a5_h_who_<hash>；
#     同 label 同文本两块 -> 第二块后缀 _1；异 label 同文本 -> base 不同不撞。
# ---------------------------------------------------------------------
label a5_h.who:
    lab_a "A5 点号块一行一。"
    lab_b "A5 点号块一行二。"
    $ a5_break = None  # 非 translatable 语句，把块一切二（不用 _ 以免覆盖内置翻译函数）
    lab_a "A5 点号块二。"
    return

label a5_dup:
    lab_a "A5 撞车探针同句。"
    $ a5_break = None  # 块一切二，制造同 label 同 code 两块 -> 第二块 _1 后缀
    lab_a "A5 撞车探针同句。"
    return

label a5_dup2:
    lab_a "A5 撞车探针同句。"
    return

# ---------------------------------------------------------------------
# #5：tlid_only_considers_say 三态对比探针。
# menu 与 say 同块（无空行打断），放大「块内含非 Say 语句」的潜在差异。
# ---------------------------------------------------------------------
label a5_tlid:
    lab_a "A5 tlid 前置句。"
    menu a5_tlid_menu:
        "A5 选项甲":
            jump a5_tlid_after
        "A5 选项乙":
            jump a5_tlid_after

label a5_tlid_after:
    lab_a "A5 tlid 后置句。"
    return

# ---------------------------------------------------------------------
# #6：空译文回退行为（8.5.3 部分）。
# tl/english 里 a5_empty_probe_<hash> 块的译文将被填为空串 ""，
# 切 english 后跑此 say，记录 _last_say_what：
#   == ""      -> 显示层拿到空译文（不回退源文）
#   == 源句    -> 回退源文
# ---------------------------------------------------------------------
label a5_empty_probe:
    "A5 空译文探针：本句英文译文将被填为空串。"
    $ a5_log("A6EMPTY|lang=%r|last_say_what=%r" % (renpy.store._preferences.language, renpy.store._last_say_what))
    return

# ---------------------------------------------------------------------
# A3：配音 {id} 跨语言一致性探针。
# say 执行时 a5_voice_logger 被调用（lang, tlid 成对写入日志），
# parameter language = [None, "english"] 两遍跑完后对比 tlid。
# ---------------------------------------------------------------------
label a5_voice_probe:
    lab_a "A3 配音探针句：验证切语言后 auto_voice 收到的 id。"
    $ a5_log("A3SAY|lang=%r|last_say_what=%r" % (renpy.store._preferences.language, renpy.store._last_say_what))
    return
