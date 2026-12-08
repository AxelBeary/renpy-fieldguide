# =====================================================================
# c_story.rpy —— C 队最小分支叙事：3 条结局线（testcases 逐线覆盖）
#
# 任务书：c_story.rpy 2~3 条结局线，每条结局线一个 testcase。
# 结构：
#   c_story（入口，菜单分两门）
#     ├─ 左门 -> c_story_beacon（二选一菜单）
#     │     ├─ ending_sync    结局A：同步
#     │     └─ ending_note    结局B：记录
#     └─ 右门 -> c_story_silence
#           └─ ending_silence 结局C：静默
#
# 状态：c_story_path 记录玩家路径（default 声明，读档/回归可见）。
# 素材：只用 00shared 的 lab_bg_dark / lab_sys，零外部文件。
# =====================================================================

default c_story_path = "none"

label c_story:
    scene lab_bg_dark
    lab_sys "实验记录开始。走廊尽头有两扇门：左门后有微光，右门完全安静。"
    menu c_story_gate:
        "推左门（信标室）":
            $ c_story_path = "beacon"
            jump c_story_beacon
        "推右门（静默室）":
            $ c_story_path = "silence"
            jump c_story_silence

label c_story_beacon:
    lab_sys "信标室里，一盏灯按固定节奏明灭。像在等待回应。"
    menu c_story_beacon_choice:
        "跟随节奏敲三下":
            $ c_story_path = "beacon_knock"
            jump c_ending_sync
        "记下节奏就离开":
            $ c_story_path = "beacon_note"
            jump c_ending_note

label c_story_silence:
    lab_sys "静默室里什么也没有。你安静地站了一会儿，然后转身离开。"
    $ c_story_path = "silence_leave"
    jump c_ending_silence

label c_ending_sync:
    lab_sys "三下之后，灯的节奏变了——它在应答。"
    lab_sys "结局A：同步。实验记录：信标接受交互。"
    return

label c_ending_note:
    lab_sys "你把节奏写进日志，没有打扰它。"
    lab_sys "结局B：记录。实验记录：信标未被打扰。"
    return

label c_ending_silence:
    lab_sys "什么都没发生。也许安静本身也是一种答案。"
    lab_sys "结局C：静默。实验记录：无交互路径。"
    return
