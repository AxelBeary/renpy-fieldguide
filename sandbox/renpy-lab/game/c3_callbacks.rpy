# =====================================================================
# c3_callbacks.rpy —— C3-6：config.label_callbacks 运行时分支埋点验证
#
# 任务书判据：注册 config.label_callbacks 把到达记录写日志变量，
#   用 jump / call / 落穿三种方式验证第二参数语义，
#   给出「能否做运行时分支埋点」判据。
#
# SDK 依据（8.5.3.26051504，均已在源码核对）：
#   触发点   [SDK:renpy/ast.py:1151-1152] Label.execute 里
#            run_callbacks(renpy.config.label_callbacks, self.name, last_abnormal)
#   第二参数 [SDK:renpy/execution.py:624-625] 每条语句执行前
#            last_abnormal = self.abnormal; self.abnormal = False
#   abnormal [SDK:renpy/execution.py:287-296] 注释原话：jump/call/
#            新 context 启动算 abnormal=True；return 算 normal。
#   官方印证 [SDK:renpy/test/testexecution.py:130-131] 官方测试框架
#            自己就用 label_callbacks（add_reached_label）记录到达。
#
# 设计：回调只记录 c_cb_ 前缀 label（过滤噪声），
#   四条到达路径 ——
#     c_cb_entry        被 menu 的 call 到达   -> 预期 abnormal=True
#     c_cb_jump_target  被 jump 到达           -> 预期 abnormal=True
#     c_cb_call_target  被 call 到达           -> 预期 abnormal=True
#     c_cb_ft_b         从 c_cb_ft_a 顺序落穿  -> 预期 abnormal=False
#   每次到达双落盘：① c_cb_log（store 变量，运行时可见）
#                   ② c_report 取证文件。
# =====================================================================

default c_cb_log = []

init python:
    def c_label_cb(labelname, abnormal):
        """config.label_callbacks 回调：记录 c_cb_ 前缀 label 的到达方式。"""
        if isinstance(labelname, str) and labelname.startswith("c_cb_"):
            c_cb_log.append((labelname, abnormal))
            c_report("C3", "label_callback 到达: label={} abnormal={} ({})".format(
                labelname, abnormal,
                "jump/call/新context" if abnormal else "顺序落穿"))

    # 防重复注册（test 框架 full restart 会重跑 init）
    if c_label_cb not in renpy.config.label_callbacks:
        renpy.config.label_callbacks.append(c_label_cb)

# ---- 主探针：jump / call 两种到达 ----
label c_cb_entry:
    lab_sys "C3 开始。注意本 label 自身是被菜单 call 到达的（abnormal 应为 True）。"
    jump c_cb_jump_target

label c_cb_jump_target:
    # 经 jump 到达：callback 应记 abnormal=True
    lab_sys "C3 jump 到达完成。现在用 call 进入下一层。"
    call c_cb_call_target from _call_c_cb_call_target
    # call 返回后顺序落穿到 return —— 无 callback 记录（return 是 normal 语句）
    $ c_n = len(c_cb_log)
    lab_sys "C3 call 已返回。至今记录 [c_n] 条，收尾。"
    return

label c_cb_call_target:
    # 经 call 到达：callback 应记 abnormal=True
    lab_sys "C3 call 到达完成，即将 return。"
    return

# ---- 对照探针：顺序落穿到达 ----
label c_cb_ft_entry:
    lab_sys "C3 落穿对照开始。"
    call c_cb_ft_a from _call_c_cb_ft_a
    return

label c_cb_ft_a:
    lab_sys "C3 c_cb_ft_a 末尾不写 return，直接落进下一个 label。"

label c_cb_ft_b:
    # 到达方式 = 从 c_cb_ft_a 顺序落穿：callback 应记 abnormal=False
    lab_sys "C3 c_cb_ft_b 经落穿到达（abnormal 应为 False）。"
    return
