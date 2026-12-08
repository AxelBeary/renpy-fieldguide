# =====================================================================
# testcases.rpy —— 官方自动化测试样板（C 队领地）
#
# 领地：C 队独占（文件名 testcases*.rpy）。主代理只放最小骨架。
# 任务书：（未公开的内部台账） 的 C4「腿 2」
#
# 为什么需要它（31 号报告 §4.3、§6.2）：
#   官方 **lint 不检查 label 可达性**（已对 113 页官方文档全库 grep 核实，
#   无 unreachable / dead code 类检查）。所以"所有结局都可达、没有死分支"
#   只能靠 testcase 全跑通，或自建静态调用图。这是分支 QA 的唯一官方手段。
#
# 官方定位原文："especially useful for large games, or for games that are
#   frequently updated"  [DOC:testcases.html]
# 官方同时警告："using Lint is not a substitute for thorough testing"
#   [DOC:developer_tools.html]
#
# 官方样板：<RenPySDK>\tutorial\game\testcases.rpy
# 跑法：    <RenPySDK>\renpy.exe <仓库根>\sandbox\renpy-lab test lab
# =====================================================================

testsuite lab:

    # 官方 tutorial 模式（testcases.rpy:4-10 / 24-32）：suite 开始与每个用例
    # 开始前都先回主菜单。原因（SDK 实证）：MainMenu action 走
    # FullRestartException（main 主循环可处理），而 Start action 走
    # JumpOutException —— 它只在主菜单所在的新 context 包装
    # （game.py:344-355 invoke_in_new_context）里被转换成顶层 JumpException；
    # 在顶层 context 直接 run Start() 会无人捕获、全局崩溃
    # （第一次跑批实测：exit=1，崩栈 c-test-output.txt）。
    # ⚠️ 不用 screen "main_menu" 选择器：本沙盒工程无 screens.rpy，
    # 该选择器的 has_screen 存在性检查会直接 raise（实测
    # ValueError: The screen '"main_menu"' does not exist）。
    # 改用 tutorial 验证过的 if eval + renpy.get_screen（只查当前显示）。
    before testsuite:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    before testcase:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    # 全 suite 生效的超时：各探针有 pause/转场，官方默认太短会假超时。
    setup:
        $ _test.timeout = 10.0
        $ _test.transition_timeout = 2.0

    # ---- 冒烟：工程能跑通 ----
    # ⚠️ 2026-09-09 实测：原 run Start() 在本工程崩溃（exit=1，崩栈
    # c-test-output.txt）：Start action 抛 JumpOutException，该异常只在
    # 主菜单所在新 context 的 game.py:344-355 包装里被转换，本最小工程
    # （无 screens.rpy）主菜单链路不可用，顶层无容器捕获。改用 run Jump
    # 达成同一冒烟意图（JumpException 由顶层 run_context 语句循环处理）。
    testcase c_smoke_start:
        run Jump("start")
        advance until "沙盒冒烟测试"

    # ---- C4 腿 2：每条结局线一个 testcase ----
    # 真实项目里这里应该逐条覆盖全部结局与关键分支。
    # 沙盒里先给三个实验区间的入口做样板。
    testcase c_reach_a_probe:
        run Jump("a_probe")
        advance until "A 队实验区间"

    testcase c_reach_b_probe:
        run Jump("b_probe")
        advance until "B 队实验区间"

    testcase c_reach_c_probe:
        run Jump("c_probe")
        advance until "C 队实验区间"

    # ---- C5 状态治理：验复合状态整体重新赋值后能被存档跟踪 ----
    testcase c_state_demo:
        run Jump("c_state_demo")
        advance until "整体重新赋值"

    # ---- A 队要的：参数化多语言回归 ----
    # 官方 tutorial 就是这么用的：parameter language = ["french", None]
    # 一个 testcase 会对列表里每个取值各跑一遍，用来验证多语言下不崩、不缺字。
    # 出处：（未公开的内部台账） §4.3
    #       [DOC:testcases.html] + [SDK:<RenPySDK>\tutorial\game\testcases.rpy]
    testcase a_language_regression:
        parameter language = [None, "english"]
        run Language(language)
        run Jump("a_probe")
        advance until "A 队实验区间"

    # ================================================================
    # C1 六项引擎实证（探针本体在 c_probe.rpy，读数落盘 c-runtime-probe.log）
    # ================================================================
    testcase c1_scene_layer:
        run Jump("c_scene_layer")
        advance until "C1-a scene 后 master 层"

    testcase c1_show_tag:
        run Jump("c_show_tag")
        advance until "C1-b 第四次 show 不带 at"

    testcase c1_atl_loop:
        run Jump("c_atl_loop")
        advance until "C1-c 形态3"

    testcase c1_show_layer:
        run Jump("c_show_layer")
        advance until "C1-d 无 at 的 show layer master"

    testcase c1_with_vs_transition:
        run Jump("c_with_vs_transition")
        advance until "C1-e with_statement 返回值"

    testcase c1_layers_config:
        run Jump("c_layers_config")
        advance until "C1-f 运行时加层结论已落盘"

    # ---- C2：转场跳变点配置快照（探针在 c2_transitions.rpy）----
    testcase c2_config_snapshot:
        run Jump("c2_probe")
        advance until "C2 跳变点配置快照已落盘"

    # ---- C3：label_callbacks 三种到达方式（探针在 c3_callbacks.rpy）----
    testcase c3_label_callbacks:
        run Jump("c_cb_entry")
        advance until "C3 call 已返回"

    testcase c3_label_fallthrough:
        run Jump("c_cb_ft_entry")
        advance until "C3 c_cb_ft_b 经落穿到达"

    # ---- C5：存→读四象限回归（探针在 c5_savegame.rpy）----
    testcase c5_roundtrip:
        run Jump("c5_roundtrip")
        advance until "C5 读档完成"

    # ---- 分支叙事：每条结局线一个 testcase（探针在 c_story.rpy）----
    # 2026-09-09 实测：本工程无 screens.rpy，advance 节点在 menu 上只会空转
    # queue dismiss 等 say（testast.py:1077-1109）→ 10s 超时；click 又因 say
    # 挡路等不到菜单。官方正路（tutorial testcases.rpy:55-56）：
    #   advance until screen "choice" + click "选项" raw
    # choice screen 已由 c_choice_screen.rpy 按官方模板补齐（menu 走
    # show_screen 路径，menuexports.py:327 has_screen 分支）。
    testcase c_story_ending_sync:
        run Jump("c_story")
        advance until screen "choice"
        click "推左门（信标室）" raw
        advance until screen "choice"
        click "跟随节奏敲三下" raw
        advance until "结局A：同步"

    testcase c_story_ending_note:
        run Jump("c_story")
        advance until screen "choice"
        click "推左门（信标室）" raw
        advance until screen "choice"
        click "记下节奏就离开" raw
        advance until "结局B：记录"

    testcase c_story_ending_silence:
        run Jump("c_story")
        advance until screen "choice"
        click "推右门（静默室）" raw
        advance until "结局C：静默"

# =====================================================================
# C 队要补的语法清单（官方全都有，别自己造）
#
# 钩子：  before testsuite / before testcase / setup / teardown
# 动作：  run Jump("lbl") / run Start() / run MainMenu(confirm=False) / run Language(x)
# 推进：  advance
#         advance until screen "choice"
#         advance until "某句台词"
# 交互：  click "文本"
#         click id "xxx" until not screen "yyy"
#         scroll "Bar" until ...
#         pause 0.5
# 断言：  assert <python 表达式>
# 参数化：parameter <name> = [值1, 值2, ...]
# 超时：  _test.timeout / _test.transition_timeout
# 运行时判断：renpy.is_in_test()
#         -> 测试期跳过长演出、联网、等待。真实项目里这条能省大量 CI 时间
#
# 建议做法（31 号 §6.2 方案 A，推荐）：
#   testcases.rpy 里每条结局线一个 testcase，CI 全跑。
#   与方案 B（自建静态调用图，C4 腿 1）互补：
#     静态图查"结构上有没有死角"，testcase 查"实际跑起来能不能到"。
# =====================================================================
