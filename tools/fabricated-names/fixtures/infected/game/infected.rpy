# -*- coding: utf-8 -*-
# u3-gate 带病夹具：故意植入已知臆造名，用来证明闸门报得出来（报不出就是假闸）。
#
# ⚠ 本文件是**测试夹具**，不是可运行代码，永不该进引擎——里面一半的名字是明知不存在的。
# 植入清单（须与 check_fabricated_names.py 的 FIXTURE_INFECTED_NAMES 对齐）：
#   config.save_name_callback  黑名单 C 组（真身 config.save_json_callbacks）
#   config.text_cps            黑名单 A 组（真身 preferences.text_cps，末段单词真实存在，专测「前缀写错」这一类）
#   config.max_fps             黑名单 A 组（四通道全零踪迹）
#   renpy.get_image_at         黑名单 A 组
#   renpy.sprite_cache_purge   非黑名单的编造名（测「双无未列案」是否升高危）
#   renpy.time()               黑名单里的 call 形式项（名字本身是 stdlib 模块，臆造的是调用写法）
#   Pixelate / Flash           裸名黑名单（测不带前缀那条通道；注意实名是双 l 的 Pixellate）
# 阳性对照（必须被判「有踪迹」，不得算臆造）：
#   config.save_json_callbacks / preferences.text_cps / gui.text_size / renpy.get_time

init 0 python:
    # 真名字：阳性对照
    config.save_json_callbacks.append(lambda d: d)
    preferences.text_cps = 30

define config.save_name_callback = lambda name: name          # 臆造：真身 config.save_json_callbacks
default config.text_cps = 50                                   # 臆造：真身 preferences.text_cps
default config.max_fps = 60                                    # 臆造：8.5.3 无此 config
define config.my_project_flag = True                           # 项目自定义：不算臆造

label infected_start:
    $ renpy.music.play("audio/sonata.ogg")                     # 真名字，阳性对照
    "文本速度是 [preferences.text_cps]"
    show screen demo with Pixelate                              # 臆造：实名 Pixellate（双 l）
    $ renpy.get_image_at("layer", (0, 0))                      # 臆造
    $ renpy.sprite_cache_purge(force=True)                     # 臆造（不在黑名单，测未列案升高危）
    $ _wrong = renpy.time()                                    # 臆造调用：真身 renpy.get_time()
    $ _fps_now = renpy.get_time()                              # 真名字（源码有、本地文档镜像无 → 中危档）
    if config.my_project_flag:
        "项目自定义名字用起来了"
    return

image demo = Solid("#fff")

screen demo():
    text "占位" size gui.text_size
    use other_screen

transform slow_zoom:
    yanchor 0.0
    linear 1.0 xalign 1.0

label infected_flash:
    show screen demo with Flash                                # 臆造：闪光是转场写法，无 Flash displayable
    return
