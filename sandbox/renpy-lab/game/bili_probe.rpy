# =====================================================================
# bili_probe.rpy —— 2026-11-06 B站蒸馏批的静态语法探针
# 用途：只做 lint/compile 级核验，不接 start 入口，不影响其他队实验。
# 纪律：label/screen/image 全部带 bili_ 前缀；素材现场生成。
# =====================================================================

init python:
    def bili_tick():
        pass

    # 不常驻注册：sandbox 共享区已登记「periodic_callbacks 常驻会污染别队跑批」。
    # 需要实测时用 bili_watch_start/stop 成对包。
    def bili_watch_start():
        if bili_tick not in config.periodic_callbacks:
            config.periodic_callbacks.append(bili_tick)

    def bili_watch_stop():
        while bili_tick in config.periodic_callbacks:
            config.periodic_callbacks.remove(bili_tick)

    bili_gallery = Gallery()
    bili_gallery.button("bili_cg1")
    bili_gallery.image("lab_bg_dark")
    bili_gallery.unlock_image("lab_bg_dark")

image bili_bubble_bg = Solid("#204060")

define bili_bubble_e = Character(None, image="bili_bubble_bg", kind=bubble)
define bili_voice_e = Character(_("Eileen"), voice_tag="eileen")

screen bili_tooltip_test():
    vbox:
        textbutton "North":
            action NullAction()
            tooltip "North tip"
        textbutton "South":
            action NullAction()
            tooltip "South tip"
    $ bili_tip = GetTooltip()
    if bili_tip:
        nearrect:
            focus "tooltip"
            prefer_top True
            frame:
                text "[bili_tip]"

screen bili_dismiss_test():
    frame:
        align (0.5, 0.5)
        text "Popup"
    dismiss:
        action Hide("bili_dismiss_test")

label bili_probe_start:
    $ config.history_length = 100
    scene lab_bg_dark
    camera:
        perspective True
        gl_depth True
    show lab_bg_grey:
        xpos 0.5
        ypos 0.5
        zpos 100
    bili_bubble_e "Bubble line."
    bili_voice_e "One." (multiple=2)
    bili_voice_e "Two." (multiple=2)
    $ bili_name = renpy.input("Name?", default="A", length=8, allow="abcdefghijklmnopqrstuvwxyz", exclude="{}", pixel_width=300)
    return

label bili_input_test:
    $ renpy.input("Password", mask="*", length=8, multiline=False)
    return

label bili_replay_test:
    return
