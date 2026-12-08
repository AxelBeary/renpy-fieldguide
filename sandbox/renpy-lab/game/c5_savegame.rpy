# =====================================================================
# c5_savegame.rpy —— C5：存→读四象限回归（官方 "only b and c will be saved"）
#
# 官方原文 [DOC:docs/official-extracts/save_load_rollback.txt:177-197]：
#   "Variables that have changed since the game started" 才进存档。
#   对应示例语境：define a（不存）/ default b（存）/ $ c（存）。
#   精化：define 变量若被 $ 重新赋值，则「变量变了」——按原文语义
#   同样进存档。本探针即验证这条精化在 8.5.3 是否成立。
#
# 四象限设计：
#   ① c5_pure        define 声明且从不改        -> 预期不存（对照）
#   ② c5_default_var default 声明且被改         -> 预期存
#   ③ c5_dict_def    define 的 dict 只改字段    -> 预期不存（不触发变量变化检测）
#   ④ c5_const       define 变量被 $ 整体重赋值 -> 预期存（精化判据）
#      c5_whole      default 的 dict 整体重赋值 -> 预期存
#
# 防死循环设计（load 语义 [DOC:save_load_rollback.txt:394-405]：
#   读档恢复到当前语句开始执行时且该语句重新执行）：
#   save 与 load 不能线性直连，否则 load 重放 save 语句后再次 load。
#   解法：进程内标志 renpy.exports._c5_loaded（挂在 renpy 模块对象上，
#   不进 store、不进存档），恢复重放 save 块时据此短路进 verify。
#
# 读数方式：PRE 行 = save 时刻内存值；恢复重放同一段代码自然产出
#   "POST-resumed" 行（此时变量已是读档恢复值）；verify 再报终值。
# =====================================================================

define c5_pure = "pure-define-never-touched"
define c5_const = "never-changed-define"
define c5_dict_def = {"field": "init"}
default c5_default_var = "default-initial"
default c5_whole = {"field": "init"}

label c5_roundtrip:
    # ---- 阶段1：制造四象限改动 ----
    $ c5_const = "define-reassigned"
    $ c5_default_var = "default-changed"
    $ c5_dict_def["field"] = "changed-in-place"
    $ c5_whole = {"field": "changed-whole"}
    # ---- 阶段2：存档（恢复后此 python 块整块重放）----
    python:
        c5_stage = "POST-resumed" if getattr(renpy.exports, "_c5_loaded", False) else "PRE-save"
        c_report("C5", "{0} const={1!r} default={2!r} dict={3!r} whole={4!r} pure={5!r}".format(
            c5_stage, c5_const, c5_default_var, c5_dict_def, c5_whole, c5_pure))
        renpy.save("c5-probe", extra_info="c5-quad")
        if c5_stage == "POST-resumed":
            # 走到这里说明是读档恢复后的重放：短路进 verify，不再污染、不再 load
            renpy.jump("c5_verify")
    # ---- 阶段3：改回初始值（模拟新会话 init 后状态）----
    $ c5_const = "never-changed-define"
    $ c5_default_var = "default-initial"
    $ c5_dict_def = {"field": "init"}
    $ c5_whole = {"field": "init"}
    lab_sys "C5 已存档并把四象限改回初始值，现在读档。"
    # ---- 阶段4：读档（永不返回：恢复后重放阶段2 的 python 块）----
    python:
        renpy.exports._c5_loaded = True
        renpy.load("c5-probe")

label c5_verify:
    python:
        c5_quad = {
            "1_pure_define_untouched: expect KEEP": (c5_pure == "pure-define-never-touched"),
            "2_default_changed: expect RESTORED": (c5_default_var == "default-changed"),
            "3_dict_field_edit: expect KEEP": (c5_dict_def == {"field": "init"}),
            "4a_define_reassigned: expect RESTORED": (c5_const == "define-reassigned"),
            "4b_whole_reassign: expect RESTORED": (c5_whole == {"field": "changed-whole"}),
        }
        c_report("C5", "VERIFY 四象限裁定 {}".format(c5_quad))
    lab_sys "C5 读档完成。const=[c5_const] default=[c5_default_var] dict.field=[c5_dict_def['field']] whole.field=[c5_whole['field']]"
    return
