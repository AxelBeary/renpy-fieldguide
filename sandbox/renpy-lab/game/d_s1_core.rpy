# =====================================================================
# d_s1_core.rpy —— D-s1「官方隐藏能力」沙盒实测探针 · 公共设施
#
# 领地：D-s1（D 路生态调研批 · 沙盒实测子代理）。
#   本文件内所有 label / screen / transform / 函数 / 常量一律带 d_s1_ 或 D_S1_ 前缀。
#
# 素材纪律（本仓红线：素材不入库）：
#   零外部图片/音频/字体。所有纹理由 d_s1_png() 在 Python 里现场算出 PNG 字节，
#   再用 8.5.3 的 im.Data(data, filename) 变成 displayable。
#   （纠偏用事实：8.5.3 的 renpy.display.im 里已无 TupleNoise/TupleBumps 等
#    im.Tuple* 生成器，全库 grep "Tuple" 命中 0，所以程序化纹理只能走 im.Data。）
#
# 运行时产物（截图 + 日志）写到系统临时目录，绝不落仓库：
#   <临时目录>\renpy-lab-d-s1\
#
# 为什么不能靠 01main.rpy 入口：主代理的文件我不能改，所以实测由
#   d_s1_tests.rpy 里的 testsuite 用 run Jump("d_s1_...") 驱动。
# =====================================================================

init -999 python:

    import os as d_s1_os
    import zlib as d_s1_zlib
    import struct as d_s1_struct
    import time as d_s1_time
    import inspect as d_s1_inspect
    import tempfile as d_s1_tempfile
    import renpy.display.transform as d_s1_tmod

    # ---- 产物落点（临时目录，跑完可整目录删）----
    D_S1_OUT = d_s1_os.path.join(d_s1_tempfile.gettempdir(), "renpy-lab-d-s1")
    # 按 suite 分文件（由 d_s1_lab.ps1 的 $env:D_S1_TAG 注入），
    # 避免多轮实跑混进同一份日志后分不清哪条读数是哪一项。
    D_S1_RUNTAG = d_s1_os.environ.get("D_S1_TAG", "") or ""
    D_S1_LOG = d_s1_os.path.join(
        D_S1_OUT, u"d_s1-runtime{}".format((u"-" + D_S1_RUNTAG) if D_S1_RUNTAG else u"") + u".log")

    def d_s1_mkdir():
        if not d_s1_os.path.isdir(D_S1_OUT):
            d_s1_os.makedirs(D_S1_OUT)

    def d_s1_log(msg):
        """探针留痕。任何异常都不许炸游戏。"""
        try:
            d_s1_mkdir()
            with open(D_S1_LOG, "a", encoding="utf-8") as f:
                f.write(u"[{}] {}\n".format(d_s1_time.strftime("%H:%M:%S"), msg))
        except Exception as e:
            print(u"d_s1_log failed: {!r}".format(e))

    def d_s1_cfg(tag, names):
        """安全读 config.*（缺字段不炸，只记 MISSING）。"""
        for nm in names:
            d_s1_log(u"CFG|{}|{}={!r}".format(tag, nm, getattr(renpy.config, nm, "MISSING")))

    def d_s1_shot(tag):
        """全屏截图 → 材料区。这是"观感"唯一客观留证手段。"""
        name = u"d_s1_" + str(tag) + u".png"
        p = d_s1_os.path.join(D_S1_OUT, name)
        try:
            d_s1_mkdir()
            ok = renpy.screenshot(p)
            d_s1_log(u"SHOT|{}|ok={!r}".format(tag, ok))
            return ok
        except Exception as e:
            d_s1_log(u"SHOT|{}|EXC={!r}".format(tag, e))
            return False

    def d_s1_tex(tag=u""):
        """显存读数（字节 + 纹理数）。官方 :undocumented: 但可用。"""
        try:
            v = renpy.get_texture_size()
            d_s1_log(u"TEX|{}|{}".format(tag, repr(v)))
            return v
        except Exception as e:
            d_s1_log(u"TEX|{}|EXC={!r}".format(tag, e))
            return None

    def d_s1_fps(tag=u""):
        """由 interface.frame_times + config.performance_window 反推真实帧率。
        ⚠ 实测：frame_times 是一个 **最近 performance_window(=5s) 的滞动窗口**
        （display/core.py:1293-1296 每帧 append + 修剪），所以本函数拿到的是
        **5 秒滑动平均**，连续多个探针之间会互相污染。要单探针干净读数用 d_s1_fps2。"""
        try:
            ft = renpy.game.interface.frame_times
            n = len(ft)
            if n < 2:
                v = 0.0
            else:
                v = (n - 1) / max(1e-6, float(ft[-1]) - float(ft[0]))
            d_s1_log(u"FPS|{}|{:.2f}|n={}|win={}".format(tag, v, n, renpy.config.performance_window))
            return v
        except Exception as e:
            d_s1_log(u"FPS|{}|EXC={!r}".format(tag, e))
            return -1.0

    def d_s1_fps2(tag=u"", settle=0.5, span=1.5):
        """干净帧率：先稳态 settle（不计入），再清空 frame_times，只采 span 这一窗。
        frame_times 是普通 list（core.py:750），直接置空安全，下一帧会重建。
        前提：测试模式下引擎自己关了 vsync（renpy/test/testexecution.py:1016-1017
        “Disable vsync, to speed up testing.”），所以这里的读数是裸渲染开销。"""
        try:
            renpy.pause(settle)
            renpy.game.interface.frame_times = []
            renpy.pause(span)
            ft = renpy.game.interface.frame_times
            n = len(ft)
            v = 0.0 if n < 2 else (n - 1) / max(1e-6, float(ft[-1]) - float(ft[0]))
            d_s1_log(u"FPS2|{}|{:.2f}|n={}|span={}".format(tag, v, n, span))
            return v
        except Exception as e:
            d_s1_log(u"FPS2|{}|EXC={!r}".format(tag, e))
            return -1.0

    def d_s1_pref(tag, names):
        """读 preferences.*（很多开关实际在 preferences 而不是 config）。"""
        p = renpy.game.preferences
        for nm in names:
            d_s1_log(u"PREF|{}|{}={!r}".format(tag, nm, getattr(p, nm, "MISSING")))

    def d_s1_try(tag, fn):
        """跑一件可能失败的事，只记录不抛出（拿报错原文用）。"""
        try:
            r = fn()
            d_s1_log(u"TRY|{}|OK|{}".format(tag, repr(r)[:400]))
            return True
        except Exception as e:
            d_s1_log(u"TRY|{}|ERR|{}: {}".format(tag, type(e).__name__, str(e)[:600]))
            return False

    def d_s1_sig(tag, obj):
        """把官方构造函数的真实形参表记录到日志——核对报告口径的硬证据。
        注：defaultstore.py:193-209 把多数转场/动作类包成 renpy.curry.Curry，
        直接 inspect 只能拿到 (*args, **kwargs)，必须先脱 .callable；
        而转场类还有另一层 renpy.curry.Partial（实测 SIG 报
        “no signature found for builtin type <class 'renpy.curry.Partial'>”），
        必须再脱 .func；类则退到 __init__。"""
        try:
            target = obj
            depth = 0
            while depth < 8:
                if hasattr(target, "callable"):
                    target = target.callable
                elif hasattr(target, "func"):
                    target = target.func
                else:
                    break
                depth += 1
            try:
                sig = d_s1_inspect.signature(target)
            except (TypeError, ValueError):
                sig = d_s1_inspect.signature(target.__init__)
            d_s1_log(u"SIG|{}|{}|{}".format(tag, type(obj).__name__, str(sig)))
        except Exception as e:
            d_s1_log(u"SIG|{}|EXC={!r}".format(tag, e))

    def d_s1_prop(tag, names):
        """属性名真值表：直接查引擎运行时注册表，而不是查文档。
        注意 all_properties 只收 add_property 的真属性，xysize/pos/around/angle
        这类复合名走 ALIASES（transform.py:1422-1444），两者都会并进
        renpy.atl.PROPERTIES（ATL 词法识别的唯一依据）。"""
        try:
            ap = d_s1_tmod.all_properties
            gp = d_s1_tmod.gl_properties
            al = d_s1_tmod.ALIASES
            pp = renpy.atl.PROPERTIES
            for nm in names:
                d_s1_log(u"PROP|{}|{}|all={!r}|alias={!r}|gl={!r}|atl={!r}".format(
                    tag, nm, nm in ap, nm in al, nm in gp, nm in pp))
        except Exception as e:
            d_s1_log(u"PROP|{}|EXC={!r}".format(tag, e))

    def d_s1_warper_table():
        """把引擎运行时真正可用的 warper 名字表抄进日志（核对“33 个”口径）。"""
        try:
            ks = sorted(renpy.atl.warpers.keys())
            d_s1_log(u"WARPERS|n={}|{}".format(len(ks), u", ".join(ks)))
            return ks
        except Exception as e:
            d_s1_log(u"WARPERS|EXC={!r}".format(e))
            return []

    # -----------------------------------------------------------------
    # 程序化纹理：纯 Python 造 PNG 字节（RGBA8，filter=0）
    # -----------------------------------------------------------------
    def d_s1_chunk(tag, data):
        crc = d_s1_zlib.crc32(tag + data) & 0xFFFFFFFF
        return d_s1_struct.pack(">I", len(data)) + tag + data + d_s1_struct.pack(">I", crc)

    def d_s1_png(w, h, rowfn):
        """rowfn(y) 返回长度 4*w 的 RGBA bytes。"""
        rows = bytearray()
        for y in range(h):
            rows.append(0)
            rows += rowfn(y)
        ihdr = d_s1_struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + d_s1_chunk(b"IHDR", ihdr)
                + d_s1_chunk(b"IDAT", d_s1_zlib.compress(bytes(rows), 1))
                + d_s1_chunk(b"IEND", b""))

    def d_s1_const_row(v, w):
        """整行同一灰阶（含 alpha=255）。"""
        return bytes((v, v, v, 255)) * w

    def d_s1_pano_row(w, h, y):
        """水平全景带：128px 周期的横向渐变 + 左右边缘各 16px 强色标记。
        用来判 xpan 到 ±180° 时到底是不是无缝循环、接缝出现在哪。"""
        period = 128
        tile = bytearray()
        for x in range(period):
            v = int(255.0 * x / (period - 1))
            tile += bytes((v, 60, 180, 255))
        row = bytearray((tile * (w // period + 2))[: w * 4])
        for x in range(0, min(16, w)):
            row[x * 4: x * 4 + 4] = bytes((255, 0, 0, 255))
        for x in range(max(0, w - 16), w):
            row[x * 4: x * 4 + 4] = bytes((0, 255, 0, 255))
        return bytes(row)

    def d_s1_vpano_row(w, h, y):
        """垂直渐变带 + 上下边缘 16 行强色标记，用来判 ypan 的 wrap。"""
        v = int(255.0 * y / max(1, h - 1))
        if y < 16:
            return bytes((255, 0, 0, 255)) * w
        if y >= h - 16:
            return bytes((0, 255, 0, 255)) * w
        return bytes((60, v, 180, 255)) * w

    def d_s1_checker_row(w, h, y, cell=4):
        """4px 细密棋盘——mipmap 开/关的锯齿（摩尔纹）对比靶。"""
        period = 2 * cell
        pat = bytearray()
        for x in range(period):
            v = 255 if (x // cell) % 2 == 0 else 0
            pat += bytes((v, v, v, 255))
        off = (y // cell) % 2
        big = pat + pat
        start = off * cell * 4
        return bytes((big * (w // period + 1))[start: start + w * 4])

    def d_s1_blob_row(w, h, y, cx, cy, rad, rgb):
        """软边圆点（发光体用）：距离越远越暗，边界内 alpha=255。"""
        row = bytearray(w * 4)
        dy = y - cy
        for x in range(w):
            dx = x - cx
            d2 = dx * dx + dy * dy
            if d2 > rad * rad:
                continue
            t = 1.0 - (d2 ** 0.5) / float(rad)
            v = int(255 * t * t)
            o = x * 4
            row[o] = rgb[0]
            row[o + 1] = rgb[1]
            row[o + 2] = rgb[2]
            row[o + 3] = v
        return bytes(row)

    def d_s1_small_row(w, h, y):
        """16x16 四色块——nearest=True 放大后看硬边的靶子。"""
        if y < 8:
            if y == 0 or y == 7:
                return bytes((255, 255, 255, 255)) * w
            return (bytes((255, 0, 0, 255)) * (w // 2)) + (bytes((0, 0, 255, 255)) * (w - w // 2))
        if y == 8 or y == 15:
            return bytes((255, 255, 255, 255)) * w
        return (bytes((0, 255, 0, 255)) * (w // 2)) + (bytes((255, 255, 0, 255)) * (w - w // 2))

    # ---- 遮罩：整行常量灰阶 ⇒ 纵向坡（wipe-down）／锯齿坡（百叶） ----
    def d_s1_ramp_row(w, h, y):
        return d_s1_const_row(int(255.0 * y / max(1, h - 1)), w)

    def d_s1_saw_row(w, h, y, bands=8):
        span = max(1, h // bands)
        return d_s1_const_row(int(255.0 * ((y % span)) / max(1, span - 1)), w)

    # -----------------------------------------------------------------
    # 图像注册（image 语句可以在 init 块里写，官方 00definitions.rpy:323 同构）
    # -----------------------------------------------------------------
    d_s1_DATA = im.Data

    def d_s1_img(w, h, rowfn, name, **props):
        return im.Data(d_s1_png(w, h, lambda y: rowfn(w, h, y)), name, **props)

    # 行函数签名统一为 (w, h, y)，方便上面一行包
    # -----------------------------------------------------------------
    # 组合用微 displayable（全 Solid/Text/im.Data，零外部素材）
    # -----------------------------------------------------------------
    def d_s1_rgb(hexcolor):
        return (int(hexcolor[1:3], 16), int(hexcolor[3:5], 16), int(hexcolor[5:7], 16))

    def d_s1_dot(color=u"#ff5a2a", size=260):
        """软边发光圆斑（alpha 内衰减），additive/blend 实验的子弹。"""
        rgb = d_s1_rgb(color)
        half = size // 2
        return im.Data(
            d_s1_png(size, size, lambda y: d_s1_blob_row(size, size, y, half, half, half, rgb)),
            u"d_s1_dot_%s_%d.png" % (color[1:], size))

    def d_s1_blobs(n=6, additive=False, alpha=0.85, color=u"#ff5a2a"):
        """叠成一排发光斑点的 Fixed，用来对比 additive / alpha 的真实观感。"""
        kids = []
        for i in range(n):
            t = Transform(d_s1_dot(color), xalign=0.08 + 0.16 * i, yalign=0.5,
                          xanchor=0.5, yanchor=0.5, alpha=alpha)
            if additive:
                t = Transform(t, additive=1.0)
            kids.append(t)
        return Fixed(*kids, xsize=1280, ysize=720)

    # -----------------------------------------------------------------
    # 分辨率锤（实测前提）：沙盒工程没有 options.rpy ⇒ 默认分辨率是 800x600
    # （第一轮实测原始日志：ENV|screen=800x600），而全部探针几何都按 1280x720 设计。
    # 只在“我自己的副本工程”里钉分辨率，不污染共享沙盒（别的队跑原目录仍 800x600）。
    # -----------------------------------------------------------------
    if u"lab-d_s1" in (renpy.config.basedir or u""):
        renpy.config.screen_width = 1280
        renpy.config.screen_height = 720
        d_s1_log(u"RES|forced_1280x720|basedir={}".format(renpy.config.basedir))


# =====================================================================
# 纹理资产（程序生成。init -900 保证排在上面的函数之后；
# image 语句可以写在 init 块里，官方 00definitions.rpy:323-324 同构）
# =====================================================================
init -900:

    # 无缝平移靶：2 的幂尺寸
    image d_s1_pano = im.Data(d_s1_png(1024, 512, lambda y: d_s1_pano_row(1024, 512, y)), u"d_s1_pano.png")
    # 无缝平移靶：非 2 的幂尺寸（看纹理寻址模式是否受 POT 限制）
    image d_s1_pano_np = im.Data(d_s1_png(1000, 500, lambda y: d_s1_pano_row(1000, 500, y)), u"d_s1_pano_np.png")
    # 垂直全景靶
    image d_s1_vpano = im.Data(d_s1_png(512, 1024, lambda y: d_s1_vpano_row(512, 1024, y)), u"d_s1_vpano.png")
    # 细密棋盘（mipmap 靶）
    image d_s1_checker = im.Data(d_s1_png(1024, 1024, lambda y: d_s1_checker_row(1024, 1024, y)), u"d_s1_checker.png")
    # 大图（maxsize / xysize 显存靶）
    image d_s1_big = im.Data(d_s1_png(2048, 2048, lambda y: d_s1_checker_row(2048, 2048, y, 2)), u"d_s1_big.png")
    # 小图放大（nearest 靶）
    image d_s1_small = im.Data(d_s1_png(16, 16, lambda y: d_s1_small_row(16, 16, y)), u"d_s1_small.png")
    # 遮罩：纵向坡 / 百叶（全屏尺寸）
    image d_s1_mask_ramp = im.Data(d_s1_png(1280, 720, lambda y: d_s1_ramp_row(1280, 720, y)), u"d_s1_mask_ramp.png")
    image d_s1_mask_saw = im.Data(d_s1_png(1280, 720, lambda y: d_s1_saw_row(1280, 720, y)), u"d_s1_mask_saw.png")
    # 遮罩：百叶小图（验证遮罩是否按归一化 UV 采样，即要不要 Tile 铺满）
    image d_s1_mask_saw64 = im.Data(d_s1_png(64, 64, lambda y: d_s1_saw_row(64, 64, y)), u"d_s1_mask_saw64.png")
    # mipmap 显式开/关两张（图片级属性，不是 transform 属性）
    image d_s1_checker_mip_on = im.Data(d_s1_png(1024, 1024, lambda y: d_s1_checker_row(1024, 1024, y)),
                                        u"d_s1_checker_mip_on.png", mipmap=True)
    image d_s1_checker_mip_off = im.Data(d_s1_png(1024, 1024, lambda y: d_s1_checker_row(1024, 1024, y)),
                                         u"d_s1_checker_mip_off.png", mipmap=False)


# =====================================================================
# 通用 transform（真常量，用 define 不合适——transform 是函数，用 define 也行，
# 官方就是 define 的；这里用普通命名以免与官方重名）
# =====================================================================
transform d_s1_full:
    xysize (1280, 720)
    pos (0, 0)
    anchor (0, 0)

transform d_s1_center:
    truecenter

transform d_s1_spin:
    linear 2.0 rotate 360.0
    repeat


# =====================================================================
# 定时截图屏：能在 say 语句阻塞期间开火（{w}/{p} 探针靠它）
# =====================================================================
screen d_s1_snap(delay, tag):
    timer float(delay) action [Function(d_s1_shot, str(tag)), Function(renpy.hide_screen, u"d_s1_snap")]


# =====================================================================
# 引擎环境快照（一切结论的前提：渲染器 / GL 版本 / 分辨率）
# =====================================================================
label d_s1_env:
    $ d_s1_log(u"ENV|version_string=%r|tuple=%r" % (renpy.version_string, renpy.version_tuple))
    $ d_s1_log(u"ENV|basedir=%r|gamedir=%r" % (renpy.config.basedir, renpy.config.gamedir))
    $ d_s1_log(u"ENV|screen=%dx%d|gl2=%r|renderer=%r" % (
        renpy.config.screen_width, renpy.config.screen_height, renpy.config.gl2, renpy.config.renderer))
    $ d_s1_log(u"ENV|draw_class=%r" % (type(renpy.display.draw).__name__,))
    $ d_s1_try(u"renderer_name", lambda: renpy.game.interface.renderer.name)
    $ d_s1_log(u"ENV|developer=%r|in_test=%r|transitions_pref=%r" % (
        renpy.config.developer, renpy.is_in_test(), renpy.store._preferences.transitions))
    # 实测纠偏：下面标 [不存在] 的名字在全库（*.py + *.rpy）grep 命中 0，
    # 它们是“看起来像官方开关”的臆造名；真正起作用的是右列名字。
    $ d_s1_cfg(u"env", [u"gl2", u"renderer", u"nearest_neighbor", u"mipmap", u"mipmap_dissolves",
                        u"mipmap_movies", u"mipmap_text", u"performance_window", u"enter_transition",
                        u"intra_transition", u"gl_vsync", u"idle_frame", u"default_text_cps",
                        u"image_cache_size_mb", u"max_texture_size", u"physical_width", u"physical_height",
                        u"max_fps[不存在]", u"idle_frames[不存在]", u"text_cps[不存在]",
                        u"say_wait_timeout[不存在]", u"say_all_text[不存在]", u"transitions[不存在]",
                        u"restart_on_invalidate[不存在]", u"fadeout_video[不存在]",
                        u"movie_physical_size[不存在]", u"video_scale[不存在]", u"gl_scale[不存在]",
                        u"render_multisamples[不存在]"])
    $ d_s1_pref(u"env", [u"text_cps", u"transitions", u"show_frame_logs", u"enter_fullscreen"])
    return
