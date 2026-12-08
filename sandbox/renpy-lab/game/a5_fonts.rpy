# =====================================================================
# a5_fonts.rpy —— S8 探针：字体覆盖两派方案在 8.5.3 的实际效力裁定
#
# 背景：实战勘查发现两派互斥——
#   甲派 某在制项目：translate <lang> python: 改 gui.*_font 变量
#   乙派 某在制项目：translate <lang> style: 块重定义 style
#        （其 korean_fonts.rpy:1-4 注释明言甲派无效）
# 裁定问题：甲派在 8.5.3 是否实际生效（style 取值跟不跟着 gui 变量走）。
#
# 素材纪律：只引引擎内置字体 renpy/common/DejaVuSans.ttf（基线）与
#           DejaVuSans-Bold.ttf（覆盖目标），零外部字体文件。
# 判据纪律：不靠肉眼截图，靠切语言后打印 style 对象实际取值（a5_log S8 行）。
#
# 预期判据（跑 test a5 后读 tmp\a5-probe-log.txt 两行 S8）：
#   base 行（lang=None）  ：gui=Sans  styleA=Sans  styleB=Sans   （基线一致）
#   english 行（lang='english'）：
#     gui 变为 Bold       -> translate english python 块本身执行了（甲派赋值发生）
#     styleB 变为 Bold    -> 乙派生效
#     styleA 变为 Bold    -> 甲派生效（style 取值跟随 gui 变量，即 rebuild 重求值）
#     styleA 仍为 Sans    -> 甲派无效（style 属性 init 期求值固化，与 Jigsaw 注释互证）
# =====================================================================

# ---- 甲派复刻：gui 变量 + 引用它的 style ----
# 注：用 define 而非 default（default 语法不支持 gui.属性路径；且甲派原型
# 某在制项目 的 gui.*_font 本就是 define 定义，translate python 的修改
# 恰是被测行为，define 固化与否正是裁定点）
define gui.a5_probe_font = "DejaVuSans.ttf"

style a5_font_style_a is default:
    font gui.a5_probe_font

# ---- 甲派覆盖：切 english 时改 gui 变量（某在制项目 写法形态）----
translate english python:
    gui.a5_probe_font = "DejaVuSans-Bold.ttf"

# ---- 乙派复刻与覆盖：translate style 块直接重定义（某在制项目 写法形态）----
style a5_font_style_b is default:
    font "DejaVuSans.ttf"

translate english style a5_font_style_b:
    font "DejaVuSans-Bold.ttf"

# ---- 取值探针：切语言后打印实际 style 取值 ----
label a5_font_probe:
    python:
        a5_log(
            "S8|lang=%r|gui=%r|styleA=%r|styleB=%r" % (
                renpy.store._preferences.language,
                gui.a5_probe_font,
                renpy.store.style.a5_font_style_a.font,
                renpy.store.style.a5_font_style_b.font,
            )
        )
    lab_a "S8 字体探针句：甲乙两派覆盖后的渲染对照（判据以 S8 日志行为准）。"
    $ a5_shot("a5_fonts_" + ("en" if renpy.store._preferences.language else "base"))
    return
