# =====================================================================
# c_choice_screen.rpy —— C 队：补内置 choice screen（官方模板）
#
# 为什么需要（2026-09-09 实测链，三次跑批证据见 tmp/c-test-output.txt）：
#   本沙盒无 screens.rpy → renpy.exports.has_screen("choice") 为 False
#   → menu 语句走 menuexports.py:386 的 native ui.menu 路径，而非 :327 的
#     show_screen("choice") 路径。
#   官方测试推进语法 advance until screen "choice" 依赖该 screen 存在：
#     DisplayableSelector.ready（testast.py:616-622）在 has_screen False 时
#     直接 raise ValueError（此前 screen "main_menu" 实测同因崩溃）。
#   而裸 advance 节点（testast.py:1077-1109）在 menu 界面只会持续 queue
#     "dismiss" 等待 say 的 began_newline 字符回调——menu 上永远不来，
#     只能空转到超时（实测：c_story 三用例 advance 卡 menu 10s）。
#
#   官方正路（<RenPySDK>\tutorial\game\testcases.rpy:55-56）：
#       advance until screen "choice"
#       click "Yes." raw
#   ——它要求 choice screen 存在。本文件按官方模板补齐，使 menu 走
#     show_screen 路径，测试即可用官方语法逐菜单推进。
#     只影响菜单渲染路径，不改任何游戏逻辑与分支。
# =====================================================================

screen choice(items):
    style_prefix "choice"

    vbox:
        for i in items:
            textbutton i.caption action i.action
