# =====================================================================
# 01main.rpy —— 沙盒工程入口（主代理维护）
#
# 只放最小可跑的 start 入口与各队实验的跳转枢纽。
# 各队的实验内容一律放自己的 <队前缀>*.rpy，不要往这里塞。
# =====================================================================

label start:
    scene lab_bg_dark
    show lab_title at truecenter

    lab_sys "沙盒冒烟测试：如果你看到这句话，说明工程能跑通。"

    hide lab_title
    show lab_note at truecenter

    menu lab_entry_menu:

        "A 队实验（翻译与本地化）":
            call a_probe from _call_a_probe

        "B 队实验（GUI 与引擎增强）":
            call b_probe from _call_b_probe

        "C 队实验（演出与叙事逻辑）":
            call c_probe from _call_c_probe

        "结束":
            jump lab_end

label lab_end:
    scene lab_bg_dark
    lab_sys "沙盒结束。"
    return
