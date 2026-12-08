# =====================================================================
# bl_testcases.rpy —— B 站选题回炉实测的 test 通道入口（主代理自采批）
#
# 领地：bl_* 前缀。探针本体在 bl_probe.rpy，本件只发牌与收尾。
# 跑法（离线，勿用 PowerShell 1> 接输出；读数件在 --savedir 下）：
#   Start-Process python.exe -ArgumentList renpy.py --savedir <私有> <工程> test bl
#
# 判据纪律（本区已登记，照抄进注释省一轮试错）：
#  · 成败只认 bl-readings.txt 的 BL| 哨兵行＋BL|BEAT| 心跳；退出码与 Status 不携带成败
#  · 用例级 pause 是"测试侧计时且不发包"，正合限时菜单那臂（⛔ 用 advance 猜帧）
#  · 末拍 run Function(renpy.quit) 保证自退（test 通道跑完不退是设计行为）
#  · 案内 ⛔ Python docstring、⛔ if 分支（测试解析器不是 Python DSL），注释只用 #
# =====================================================================

testsuite bl:

    before testsuite:
        $ bl_beat("suite_start")
        # 防越界写入：a5_verdicts.rpy 在 init -10 把 config.auto_voice 接成了 A 队日志
        # （a5-probe-log.txt），本探针的 say 会替别队追加台账。本批实测把它从 398 B 顶到
        # 3263 B（2026-10-23 21:42:46）⇒ 跑探针前先摘钩；⛔ 改别队的文件，只登记。
        $ config.auto_voice = None
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    before testcase:
        if eval not renpy.get_screen("main_menu"):
            run MainMenu(confirm=False)

    setup:
        $ _test.timeout = 25.0
        # ⚠ 必须大于探针里的 Dissolve 时长：test 框架在 ongoing_transition 超过这个值时
        # 自己置 less_updates 掐转场（testast.py:783-789），会把对照组测成假阴性
        $ _test.transition_timeout = 9.0

    testcase bl_static:
        $ bl_beat("case_static_begin")
        run Jump("bl_static")
        advance until "静态读数已打完"

    testcase bl_saves:
        $ bl_beat("case_saves_begin")
        run Jump("bl_saves")
        advance until "存档槽位读数已打完"

    # 限时菜单：菜单挡住交互，用测试侧 pause 放 3 秒真时间过去
    testcase bl_timer:
        $ bl_beat("case_timer_begin")
        run Jump("bl_timer")
        pause 3.0
        advance until "限时菜单读数已打完"

    testcase bl_skip:
        $ bl_beat("case_skip_begin")
        run Jump("bl_skip")
        advance until "跳过与转场读数已打完"

    testcase bl_speaker:
        $ bl_beat("case_speaker_begin")
        run Jump("bl_speaker")
        advance until "说话人回调读数已打完"

    testcase bl_ctc:
        $ bl_beat("case_ctc_begin")
        run Jump("bl_ctc")
        advance until "CTC 读数已打完"

    testcase bl_quit:
        $ bl_beat("case_quit")
        run Function(renpy.quit)
