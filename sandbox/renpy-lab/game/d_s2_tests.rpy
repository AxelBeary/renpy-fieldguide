# =====================================================================
# d_s2_tests.rpy —— D-s2 实测驱动（官方 testsuite）
#
# 领地：D-s2。法度沿用 d_s1_tests.rpy（同沙盒已被 d-s1 跑通的三条约束）：
#   1) 本沙盒无 screens.rpy ⇒ 不能用 screen "main_menu" 选择器（会 raise）
#      → before 里用 if eval not renpy.get_screen("main_menu") + run MainMenu(confirm=False)
#   2) run Start() 在无主菜单工程里抛无人捕获的 JumpOutException ⇒ 只用 run Jump
#   3) 官方默认超时太短 ⇒ setup 里放宽 _test.timeout / _test.transition_timeout
#
# 拆 3 个 suite 的理由同 d-s1：testcase 崩了会中断整个 suite 的后续，
# 分三组让「某组炸」不影响另两组留证据。
#   d_s2a = 环境验尸 + 档位阶梯 + 单层价目表（纯 fps 测量，不含 context 操作）
#   d_s2b = 三路线对撞 + 昼夜时钟 + 矩阵插值真相
#   d_s2c = 切屏残留 + 读档恢复 + 宿主对撞 + 无障碍 + 真主菜单 hook + 收尾
#
# ★ 为什么 P6/P8 单独排在最后一组：它们会 call_in_new_context("_main_menu")，
#   并且运行期注入 label main_menu；注入之后每次 before-testcase 的
#   run MainMenu 都会走我的钩子（多花 ~3s 但可控），所以放最后，免得前两组
#   被这个副作用污染。
#
# 跑法：
#   <RenPySDK>\lib\py3-windows-x86_64\python.exe <RenPySDK>\renpy.py <工程> test d_s2a
#   ... test d_s2b / ... test d_s2c
# =====================================================================

testsuite d_s2a:

    before testsuite:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    before testcase:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    setup:
        $ _test.timeout = 150.0
        $ _test.transition_timeout = 15.0

    testcase d_s2a_env:
        run Jump("d_s2_p_env")
        advance until "d_s2 env done"

    testcase d_s2a_tiers:
        run Jump("d_s2_p_tiers")
        advance until "d_s2 tiers done"

    testcase d_s2a_layers:
        run Jump("d_s2_p_layers")
        advance until "d_s2 layer price list done"

    # ★ 收尾自己退进程：d-s1 纠偏 #24——rpytest 打完 PASSED 常不退出（实测本轮
    #   用 Quit(confirm=False) 也退不掉：testcase 确实跑了 0.028s、renpy.quit 也
    #   抛了 QuitException，但进程仍然活着，被统计成 "1 not run"）。
    #   任务卡禁止自行 kill 残留进程 ⇒ 改成 Jump 到自己的 label，在那里
    #   os._exit(0) 硬退（见 d_s2_p_bye）。
    testcase d_s2z_quit:
        run Jump("d_s2_p_bye")


testsuite d_s2b:

    before testsuite:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    before testcase:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    setup:
        $ _test.timeout = 150.0
        $ _test.transition_timeout = 15.0

    testcase d_s2b_routes:
        run Jump("d_s2_p_routes")
        advance until "d_s2 routes done"

    testcase d_s2b_clock:
        run Jump("d_s2_p_clock")
        advance until "d_s2 clock done"

    testcase d_s2b_matrix:
        run Jump("d_s2_p_matrix")
        advance until "d_s2 matrix done"

    testcase d_s2z_quit:
        run Jump("d_s2_p_bye")


testsuite d_s2c:

    before testsuite:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    before testcase:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    setup:
        $ _test.timeout = 150.0
        $ _test.transition_timeout = 15.0

    testcase d_s2c_flash:
        run Jump("d_s2_p_flash")
        advance until "d_s2 flash done"

    testcase d_s2c_saveload:
        run Jump("d_s2_p_saveload")
        advance until "d_s2 saveload done"

    testcase d_s2c_host:
        run Jump("d_s2_p_host")
        advance until "d_s2 host compare done"

    testcase d_s2c_a11y:
        run Jump("d_s2_p_a11y")
        advance until "d_s2 a11y done"

    testcase d_s2c_menuhook:
        run Jump("d_s2_p_menuhook")
        advance until "d_s2 menuhook done"

    testcase d_s2c_teardown:
        run Jump("d_s2_p_teardown")
        advance until "d_s2 teardown done"

    testcase d_s2z_quit:
        run Jump("d_s2_p_bye")
