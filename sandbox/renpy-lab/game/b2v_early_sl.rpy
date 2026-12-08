# =====================================================================
# b2v_early_sl.rpy —— B2 验证批（任务 #4）· register_sl_statement 注册位
#
# 24 号报告配方 U2 / D3 / 范式 C 的最小复现注册位。
# register_sl_statement 必须在 python early 块里调用（早于一切 init），
# 故按 SH 01virtual_keyboard.rpy 的先例单独成文件。
#
# 机制（SDK 实证，<RenPySDK>\renpy\sl2\slparser.py:1043-1130）：
#   CustomParser.parse() 返回 slast.SLCustomUse(loc, self.screen, ...)
#   —— 自定义语句的执行体就是**同名 screen**（screen 参数缺省=name）。
#   screen b2v_vk 定义在 b2v_recipes.rpy，screen 内写裸语句 b2v_vk 即展开它。
#
# （[SDK:24 号报告 §2.5]），本文件只复现注册手法，不搬运 SH 键盘内容。
# =====================================================================

python early:
    renpy.register_sl_statement("b2v_vk", children=0)
