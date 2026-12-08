# =====================================================================
# c2_transitions.rpy —— C2：统一转场配方的"钉点全集"（任务书清单外部分）
#
# 00shared.rpy 已钉 5 处（只有主代理能改）：
#   enter_transition / exit_transition / game_main_transition /
#   say_attribute_transition / intra_transition
# 本文件钉任务书 C2 清单外、官方文档/SDK 里找到的其余跳变点，
# 并在 c2_probe 里把全部配置的运行时取值快照落盘取证。
#
# 消费点证据（8.5.3 SDK common/，每条都已 grep 到源码行）：
#   config.end_game_transition      [SDK:renpy/common/00gamemenu.rpy:60 定义]
#   config.after_load_transition    [SDK:renpy/common/00start.rpy:37 定义、121-122 消费]
#     renpy.transition(config.after_load_transition, force=True)
#   config.end_splash_transition    [SDK:renpy/common/00start.rpy:41 定义、287 消费]
#   config.window_show_transition   [SDK:renpy/common/000window.rpy:27 定义、69 消费]
#   config.window_hide_transition   [SDK:renpy/common/000window.rpy:28 定义、106 消费]
#   config.adv_nvl_transition       [SDK:renpy/common/00nvl_mode.rpy:549 定义、557-560 消费]
#   config.nvl_adv_transition       [SDK:renpy/common/00nvl_mode.rpy:548 定义、562-565 消费]
#   config.enter_replay_transition  [SDK:renpy/common/00action_other.rpy:437 定义、467-468 消费]
#   config.exit_replay_transition   [SDK:renpy/common/00action_other.rpy:438 定义、472-473 消费]
#   config.enter_yesno_transition   [SDK:renpy/common/00layout.rpy:461 定义、469-470/505-506 消费]
#   config.exit_yesno_transition    [SDK:renpy/common/00layout.rpy:462 定义、474-475/497-498 消费]
#   _scene_show_hide_transition     [SDK:renpy/common/00sshtransition_ren.py:41 定义、
#                                    47-75 消费]（store 变量非 config；经
#                                    config.statement_callbacks 对 scene/show/hide
#                                    语句自动 with_statement，即"自动转场"开关）
# [DOC:config] 对应页：docs/official-extracts/config.txt（15 个 *_transition 变量全集）
#
# 为什么统一比多样重要（Carpe Diem 思路，11 号 §1.1，GPL-3.0 只学思路）：
#   玩家对"精致"的感知不是动画多，而是没有一个地方跳变。
# =====================================================================

# ---- 本文件钉的跳变点（c2 字典序在 00 之后，init 覆盖默认 None）----
define config.end_game_transition = Dissolve(0.5)
define config.after_load_transition = Dissolve(0.5)
define config.end_splash_transition = Dissolve(0.5)
define config.window_show_transition = Dissolve(0.25)
define config.window_hide_transition = Dissolve(0.25)
define config.adv_nvl_transition = Dissolve(0.5)
define config.nvl_adv_transition = Dissolve(0.5)
define config.enter_replay_transition = Dissolve(0.5)
define config.exit_replay_transition = Dissolve(0.5)
define config.enter_yesno_transition = Dissolve(0.5)
define config.exit_yesno_transition = Dissolve(0.5)

# store 变量（非 config）：scene/show/hide 自动转场。
# ⚠️ 2026-09-09 实测：开启 Dissolve(0.25) 后官方测试框架崩溃（exit=1），
# 证据 （未公开的内部台账）：
#   run Start() 的 JumpOutException 重启 context 后，start 首句 say 前的
#   自动转场（trans_pause 交互）里测试框架重入 run 节点，再次抛
#   JumpOutException 无外层捕获 -> 全局崩溃。
# 机制（00sshtransition_ren.py:47-72）：自动转场发生在"连续 scene/show/hide
#   之后的下一条语句"开始前；与 test 框架 run Start() 不兼容。
# 结论：沙盒保持 None；真实项目若开此开关，CI 需改用 run Jump() 类入口
#   或在测试 setup 里临时置 None。配方以注释模板交付。
init python:
    _scene_show_hide_transition = None
    # 开启模板（CI 验证后再上）：
    # _scene_show_hide_transition = Dissolve(0.25)

# ---- C2 配置快照探针 ----
label c2_probe:
    python:
        import renpy.config as rc
        c_tr_names = [
            "enter_transition", "exit_transition", "game_main_transition",
            "say_attribute_transition", "intra_transition",
            "end_game_transition", "after_load_transition",
            "end_splash_transition", "window_show_transition",
            "window_hide_transition", "adv_nvl_transition",
            "nvl_adv_transition", "enter_replay_transition",
            "exit_replay_transition", "enter_yesno_transition",
            "exit_yesno_transition",
        ]
        for c_n in c_tr_names:
            c_v = getattr(rc, c_n, "MISSING")
            c_report("C2", "config.{} = {}".format(
                c_n, (type(c_v).__name__ if c_v != "MISSING" and c_v is not None else repr(c_v))))
        c_cbs = [getattr(c_f, "__name__", repr(c_f)) for c_f in renpy.config.statement_callbacks]
        c_sshcb = "_scene_show_hide_transition_callback" in c_cbs
        c_ssh = repr(renpy.store.__dict__.get("_scene_show_hide_transition"))
        c_report("C2", "statement_callbacks 含 _scene_show_hide_transition_callback = {}".format(c_sshcb))
        c_report("C2", "_scene_show_hide_transition(store) = {}".format(c_ssh))
    lab_sys "C2 跳变点配置快照已落盘。statement_callbacks 含 scene/show/hide 自动转场回调：[c_sshcb]"
    python:
        c_report("C2", "实测备忘: _scene_show_hide_transition 开启 Dissolve(0.25) 会让 test 框架 run Start() 崩溃(证据 c-test-output.txt)，沙盒保持 None")
    return
