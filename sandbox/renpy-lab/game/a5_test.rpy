# =====================================================================
# a5_test.rpy —— A5 的 testcase（官方 test 框架）
#
# 领地：A 队 A5。文件名 a5_* 不占用 C 队的 testcases* 通配；
# testcase 语句注册进全局表（renpy/test/testexecution.py:42），任意文件可定义。
# 跑法（与 lint 同通道，规避 renpy.exe 不吃 CLI 参数的既有踩坑）：
#   <RenPySDK>\lib\py3-windows-x86_64\python.exe <RenPySDK>\renpy.py <工程> test a5_rtl_shot
#   <RenPySDK>\lib\py3-windows-x86_64\python.exe <RenPySDK>\renpy.py <工程> test a5
# 前置：清 game/cache 与全部 *.rpyc（含 tl/ 下）；tl/english/a5_verdicts.rpy
# 已填好 A3 真译文与 #6 空译文。
# =====================================================================

testsuite a5:

    # ---- #1/#7：RTL 截图对照 ----
    # config.rtl 关/开各跑一次（开关在 a5_verdicts.rpy 切换位，跑前清缓存），
    # 截图落 （未公开的内部台账），日志记 SHOT 行。
    testcase a5_rtl_shot:
        run Jump("a5_rtl_show")
        advance

    # ---- A3：配音 {id} 跨语言一致性 ----
    # parameter 机制（官方 tutorial 用法）：对 [None, "english"] 各跑一遍。
    # a5_voice_logger 以 (lang, tlid) 写日志行 A3VOICE，跑完对比两遍 tlid。
    testcase a5_voice_id:
        parameter language = [None, "english"]
        run Language(language)
        run Jump("a5_voice_probe")
        advance

    # ---- #6：空译文回退（8.5.3） ----
    # 该 say 的英文译文为空串，日志记 A6EMPTY 行：
    #   last_say_what == ''   -> 不回退源文（显示空）
    #   last_say_what == 源句 -> 回退源文
    testcase a5_empty_fallback:
        run Language("english")
        run Jump("a5_empty_probe")
        advance

    # ---- S8：字体覆盖两派效力裁定 ----
    # 探针见 a5_fonts.rpy。两语言各跑一遍，日志记 S8 行（gui/styleA/styleB 取值），
    # 判据全部在取值对比，不靠截图。无需 tl 文件（translate python/style 块随源文件编译注册）。
    testcase a5_font_override:
        parameter language = [None, "english"]
        run Language(language)
        run Jump("a5_font_probe")
        advance
