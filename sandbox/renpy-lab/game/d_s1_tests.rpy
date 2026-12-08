# =====================================================================
# d_s1_tests.rpy —— D-s1 实测驱动（官方 testsuite）
#
# 为什么必须由 testsuite 驱动：主代理的 01main.rpy 里 label start 只挂了
# a/b/c_probe，我不能改别人的文件；testsuite 的 run Jump("d_s1_...") 是唯一
# 不碰他人领地就能把探针跑起来的入口。
#
# 拆成 3 个 suite 的原因：testcase 崩了会中断整个 suite 的后续执行，
# 分三组可以让"某一组炸"不影响另外两组留证据。
#   d_s1a = transform property 组（xpan/additive/blur/maxsize/nearest/
#           mipmap/polar/warper/knot/fps）
#   d_s1b = 转场组
#   d_s1c = 粒子/混合/调色/视频/文本节奏组
#
# 跑法（脚本里用 -2 -notrack 之类无副作用的裸参数）：
#   <RenPySDK>\renpy.exe <工程> test d_s1a
#   <RenPySDK>\renpy.exe <工程> test d_s1b
#   <RenPySDK>\renpy.exe <工程> test d_s1c
#
# 沿用 C 队已实测的三条沙盒约束（见 testcases.rpy:21-45）：
#   1) 本沙盒无 screens.rpy ⇒ 不能用 screen "main_menu" 选择器（会 raise），
#      改用 if eval not renpy.get_screen("main_menu") + run MainMenu(confirm=False)
#   2) run Start() 在无主菜单工程里抛无人捕获的 JumpOutException ⇒ 只用 run Jump
#   3) 官方默认超时太短 ⇒ setup 里放宽 _test.timeout / _test.transition_timeout
# =====================================================================

testsuite d_s1a:

    before testsuite:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    before testcase:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    setup:
        $ _test.timeout = 90.0
        $ _test.transition_timeout = 10.0

    testcase d_s1a_env:
        run Jump("d_s1_env")
        run Jump("d_s1_p_truth")
        advance until "d_s1 真值表已落盘"

    testcase d_s1a_xpan:
        run Jump("d_s1_p_xpan")
        advance until "d_s1 xpan POT 序列已拍"

    testcase d_s1a_xpan_np:
        run Jump("d_s1_p_xpan_np")
        advance until "d_s1 xpan 非POT 序列已拍"

    testcase d_s1a_ypan:
        run Jump("d_s1_p_ypan")
        advance until "d_s1 ypan 序列已拍"

    testcase d_s1a_parallax:
        run Jump("d_s1_p_parallax")
        advance until "d_s1 视差已拍"

    testcase d_s1a_xtile:
        run Jump("d_s1_p_xtile")
        advance until "d_s1 xtile 已拍"

    testcase d_s1a_additive:
        run Jump("d_s1_p_additive")
        advance until "d_s1 additive 已拍"

    testcase d_s1a_blur:
        run Jump("d_s1_p_blur")
        advance until "d_s1 blur 已拍"

    testcase d_s1a_maxsize:
        run Jump("d_s1_p_maxsize")
        advance until "d_s1 maxsize 显存读数已落盘"

    testcase d_s1a_nearest:
        run Jump("d_s1_p_nearest")
        advance until "d_s1 nearest 已拍"

    testcase d_s1a_mipmap:
        run Jump("d_s1_p_mipmap")
        advance until "d_s1 mipmap 已拍"

    testcase d_s1a_polar:
        run Jump("d_s1_p_polar")
        advance until "d_s1 polar 已拍"

    testcase d_s1a_warper:
        run Jump("d_s1_p_warper")
        advance until "d_s1 warp 已拍"

    testcase d_s1a_knot:
        run Jump("d_s1_p_knot")
        advance until "d_s1 knot 已拍"

    # 单独一个 testcase：SplineMotion 上一轮就是在这里报 Not a displayable，
    # 拆开可以让它独吞失败，不拖后腿。
    testcase d_s1a_spline:
        run Jump("d_s1_p_spline")
        advance until "d_s1 spline 已拍"

    testcase d_s1a_fps:
        run Jump("d_s1_p_fps")
        advance until "d_s1 fps 量化采样已落盘"

    testcase d_s1a_idle5:
        run Jump("d_s1_p_idle5")
        advance until "d_s1 5FPS 回落读数已落盘"


testsuite d_s1b:

    before testsuite:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    before testcase:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    setup:
        $ _test.timeout = 120.0
        $ _test.transition_timeout = 10.0

    testcase d_s1b_swing:
        run Jump("d_s1_t_swing")
        advance until "d_s1 Swing 默认已拍"

    testcase d_s1b_swing_variants:
        run Jump("d_s1_t_swing_variants")
        advance until "d_s1 Swing 变体已拍"

    testcase d_s1b_pixellate:
        run Jump("d_s1_t_pixellate")
        advance until "d_s1 Pixellate 已拍"

    testcase d_s1b_imagedissolve:
        run Jump("d_s1_t_imagedissolve")
        advance until "d_s1 ImageDissolve 已拍"

    testcase d_s1b_imagedissolve_ramptype:
        run Jump("d_s1_t_imagedissolve_ramptype")
        advance until "d_s1 ImageDissolve ramptype 对照已拍"

    testcase d_s1b_alphadissolve:
        run Jump("d_s1_t_alphadissolve")
        advance until "d_s1 AlphaDissolve 已拍"

    testcase d_s1b_cropmove:
        run Jump("d_s1_t_cropmove")
        advance until "d_s1 CropMove 已拍"

    testcase d_s1b_pushmove:
        run Jump("d_s1_t_pushmove")
        advance until "d_s1 PushMove 已拍"

    testcase d_s1b_movetransition_enterleave:
        run Jump("d_s1_t_movetransition_enterleave")
        advance until "d_s1 MoveTransition enter/leave 已拍"

    testcase d_s1b_movetransition_move:
        run Jump("d_s1_t_movetransition_move")
        advance until "d_s1 MoveTransition 位移搬运已拍"

    testcase d_s1b_move_family:
        run Jump("d_s1_t_move_family")
        advance until "d_s1 move_transitions 家族已拍"

    testcase d_s1b_atl_custom:
        run Jump("d_s1_t_atl_custom")
        advance until "d_s1 自定义 ATL 转场已拍"

    testcase d_s1b_inventory:
        run Jump("d_s1_t_inventory")
        advance until "d_s1 转场清单已落盘"

    # 慢放中间态补测：上一轮 124/233 张截图 MD5 重复（mid==end），
    # 这一轮把 delay 拉到 3.0s 连拍，取真正的转场过程帧。
    testcase d_s1b_slowmid:
        run Jump("d_s1_t_slowmid")
        advance until "d_s1 慢放中间态已拍"

    # 第三轮：用 with_statement（trans_pause 交互）+ screen timer 从交互内部
    # 抓转场中间帧（因为 end_transitions() 会在普通交互结束时无条件删掉顶层转场）。
    testcase d_s1b_midframe:
        run Jump("d_s1_t_midframe")
        advance until "d_s1 中途抓拍已拍"

    # 第四轮：不靠抓屏，直接 renpy.render_to_file(inst, st=...) 离线渲转场进度帧。
    testcase d_s1b_offline:
        run Jump("d_s1_t_offline")
        advance until "d_s1 离线进度帧已拍"


testsuite d_s1c:

    before testsuite:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    before testcase:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    setup:
        $ _test.timeout = 120.0
        $ _test.transition_timeout = 10.0

    testcase d_s1c_particles:
        run Jump("d_s1_s_particles")
        advance until "d_s1 Particles 已拍"

    # 官方 sprites 文档的 repulsor 例子里鼠标靠 event 回调拿；这里改走
    # testsuite 的 move 指令推虚拟鼠标，同时探针里也在轮询 get_mouse_pos()，
    # 两条路都留证据（日志 SMEV 行会写明 event 到底来没来）。
    testcase d_s1c_sm_perf:
        run Jump("d_s1_s_sm_perf")
        pause 1.2
        move pos (400, 300)
        pause 1.0
        move pos (900, 500)
        advance until "d_s1 SpriteManager/性能对照已拍"

    testcase d_s1c_snow:
        run Jump("d_s1_s_snow")
        advance until "d_s1 SnowBlossom 已拍"

    testcase d_s1c_blend:
        run Jump("d_s1_s_blend")
        advance until "d_s1 blend 已拍"

    testcase d_s1c_glblend:
        run Jump("d_s1_s_glblend")
        advance until "d_s1 gl_blend_func 已拍"

    testcase d_s1c_matrix:
        run Jump("d_s1_s_matrix")
        advance until "d_s1 颜色矩阵已拍"

    testcase d_s1c_movie:
        run Jump("d_s1_s_movie")
        advance until "d_s1 Movie 已拍"

    testcase d_s1c_textpause:
        run Jump("d_s1_s_textpause")
        advance until "d_s1 文本停顿探针结束"

    # 实测发现的异常专门开的定位用例：matrixcolor 在截图里看不出效果，
    # 用 属性/ATL x 抓屏/离线渲 四路对照把锅定位到具体环节。
    testcase d_s1c_matrender:
        run Jump("d_s1_s_matrender")
        advance until "d_s1 matrixcolor 定位探针已拍"

    testcase d_s1c_matlive:
        run Jump("d_s1_s_matlive")
        advance until "d_s1 实时矩阵对照已拍"

    testcase d_s1c_matdrive:
        run Jump("d_s1_s_matdrive")
        advance until "d_s1 矩阵驱动实验已拍"

    # 已知会把引擎渲染搞崩的探针（bogus blend 档名）放最后独吞，
    # 它炸了也只影响自己，前面 7 个 testcase 的证据已经落盘。
    testcase d_s1c_bogusblend:
        run Jump("d_s1_s_bogusblend")
        advance until "d_s1 bogus blend 探针已拍"
