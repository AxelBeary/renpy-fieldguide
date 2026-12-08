# =============================================================
# 自测 1b 夹具 · 全发现形态工程
# 预期：unreachable = orphan_label / unreachable_chain / unreachable_tail（3）
#       orphans = orphan_label / unreachable_chain（2；tail 有入边但源不可达，非孤儿）
#       dead_branches = dead_end（menu "走进死路" 指向的 label 无出路）
#       dynamic_jumps = 1（dynamic_hub 的 jump expression）
#       退出码 2
# =============================================================

label start:
    menu:
        "走进死路":
            jump dead_end
        "动态跳转":
            call dynamic_hub from _call_dh

label dynamic_hub:
    jump expression ("ending_" + route)

label ending_a:
    "ending a：本 label 由 testcases.rpy 的 run Jump 引用（testcase 入边口径验证）。"
    return

label orphan_label:
    "orphan：无任何入边且非入口。"
    return

label unreachable_chain:
    "chain head：自身孤儿，但它 jump 出去的 tail 有入边。"
    jump unreachable_tail

label unreachable_tail:
    "tail：入边 1 条（来自不可达的 chain head），应报不可达但不算孤儿。"
    return

label dead_end:
    "no way out：menu jump 进来后无 return 无 jump，且是文件最后一个 label（无落穿）。"
