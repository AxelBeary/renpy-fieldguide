# -*- coding: utf-8 -*-
# u3-gate 合规夹具：只用真实存在的引擎名 + 项目自定义名。闸门必须报「零高危」。
#
# 报出高危即为误杀（假闸的另一半：只会喊狼来了的闸门同样没用）。
# 覆盖到的形态：
#   1) 源码与文档都精确在案的名字（config.save_json_callbacks / preferences.text_cps / gui.text_size）
#   2) 源码有、本地文档镜像无的名字（renpy.get_time → 期望落在中危档，不是高危）
#   3) 项目内 define/default 自定义（config.my_flag / gui.brand_color → 期望「项目自定义」）
#   4) 文档里的真名字（config.overlay_functions → H.1b 类，中危）
#   5) 注释里提到文件扩展名（gui.rpy / config.json）——不该被当成 API 名抽出
#   6) 字符串插值里的真名字
#   7) 黑名单里的 call 形式项 renpy.time：不加括号引用它合法（是 stdlib 模块），不得误判高危

define config.my_flag = True
define gui.brand_color = "#7ea8c4"

init python:
    config.overlay_functions.append(my_overlay)
    config.save_json_callbacks.append(_save_extra)

    def my_overlay():
        renpy.jump_out_of_context("notes")

label clean_start:
    $ t0 = renpy.get_time()
    $ _time_mod = renpy.time                                    # 不加括号：合法模块引用，不是臆造
    "语速 [preferences.text_cps]，主菜单 [config.my_flag]"
    show screen clean_screen
    if gui.brand_color:
        "有品牌色"
    $ renpy.music.stop()
    return

screen clean_screen():
    text "合规" color gui.brand_color
    at slow_zoom

transform slow_zoom:
    xalign 0.5
    linear 1.0 xalign 1.0

# 参考文件：gui.rpy / options.rpy / config.json —— 这些不是 API 名，闸门不该抽出来
