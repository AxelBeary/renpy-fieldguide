# =====================================================================
# d_s2_core.rpy —— D-s2「动态主菜单背景系统」实测搭建 · 公共设施
#
# 领地：D-s2（D 路生态调研批 · 第二条实测搭建路）。
#   本文件内所有 label / screen / image / transform / 函数 / 常量一律 d_s2_ / D_S2_ 前缀。
#   自包含：不调用任何 d_s1_* 符号（保证「删掉 d_s2_* 即彻底干净」）。
#
# 口径纪律（与 d-s1 可比）：
#   帧率算法与 d_s1_fps2 完全一致（renpy.game.interface.frame_times 滑动窗口 +
#   config.performance_window=5.0；settle 后清空 frame_times 再采 span），
#   日志行格式也保持 `FPS2|<tag>|<fps>|n=<帧数>|span=<秒>`，两路数据可直接并排。
#
# 素材零外部依赖（本仓红线）：所有纹理由纯 Python 现算 PNG 字节 → im.Data()。
#   远景/近景剪影 = 正弦叠加轮廓（整数频率 → 横向严格周期，xpan 才无缝）；
#   星点/云团 = 零填充 + 局部涂抹（中心按 ±w 复制三份 → 平移无缝）。
#
# 运行时产物全部落材料区（跑完可整目录删，不进仓库）：
#   <临时目录>\renpy-lab-d-s2\
# =====================================================================

init -999 python:

    import os as d_s2_os
    import zlib as d_s2_zlib
    import struct as d_s2_struct
    import time as d_s2_time
    import math as d_s2_math
    import random as d_s2_rand
    import tempfile as d_s2_tempfile

    # ---- 产物落点 ----
    D_S2_OUT = d_s2_os.path.join(d_s2_tempfile.gettempdir(), "renpy-lab-d-s2")
    D_S2_RUNTAG = d_s2_os.environ.get("D_S2_TAG", "") or ""
    D_S2_LOG = d_s2_os.path.join(
        D_S2_OUT,
        u"d_s2-runtime{}".format((u"-" + D_S2_RUNTAG) if D_S2_RUNTAG else u"") + u".log")

    d_s2_t0 = d_s2_time.time()

    def d_s2_mkdir():
        if not d_s2_os.path.isdir(D_S2_OUT):
            d_s2_os.makedirs(D_S2_OUT)

    def d_s2_log(msg):
        """留痕。任何异常都不许炸游戏。"""
        try:
            d_s2_mkdir()
            with open(D_S2_LOG, "a", encoding="utf-8") as f:
                f.write(u"[{}] {}\n".format(d_s2_time.strftime("%H:%M:%S"), msg))
        except Exception as e:
            print(u"d_s2_log failed: {!r}".format(e))

    # -----------------------------------------------------------------
    # 读数（与 d-s1 同算法同格式）
    # -----------------------------------------------------------------
    def d_s2_fps2(tag=u"", bursts=40, step=0.02, settle=4):
        """干净帧率——公式与 d-s1 完全一致：(n-1)/(frame_times[-1]-frame_times[0])，
        frame_times 是 interface 每帧 append、按 config.performance_window 修剪的滑动窗
        （display/core.py）。但 d-s1 §4.1 实测出 rpytest 的「加速时钟」：
        一次 renpy.pause(N) 只渲 ~1 帧、墙钟 0.04s、ATL 时间不动 ⇒
        原来那套 pause(settle)+pause(span) 只能采到 n=1、读数恒为 0.00（本轮实测翻车过，
        见报告）。所以改成「用 N 次短 pause 逼出 N 帧再读窗」：每 pause 一帧。
        清空窗口是为了让这一段读数只反映当前上屏内容（d-s1 未清窗，他们的读数
        含前序污染，这里在报告里单独标注两者可比性的边界）。"""
        try:
            for _ in range(settle):
                renpy.pause(step)
            renpy.game.interface.frame_times = []
            for _ in range(bursts):
                renpy.pause(step)
            ft = renpy.game.interface.frame_times
            n = len(ft)
            span = 0.0 if n < 2 else float(ft[-1]) - float(ft[0])
            v = 0.0 if n < 2 else (n - 1) / max(1e-6, span)
            d_s2_log(u"FPS2|{}|{:.2f}|n={}|span={:.2f}|bursts={}".format(tag, v, n, span, bursts))
            return v
        except Exception as e:
            d_s2_log(u"FPS2|{}|EXC={!r}".format(tag, e))
            return -1.0

    def d_s2_frames(n=40, step=0.02):
        """「推进时间」的唯一可靠手段：n 次短 pause = n 帧（d-s1 §4.1：每 pause 一帧）。
        ATL 的 st / screen timer / 状态机都按真实帧前推，所以要看「动起来」的画面
        必须用本函数，不能信 renpy.pause(26.0)。"""
        try:
            for _ in range(int(n)):
                renpy.pause(step)
        except Exception as e:
            d_s2_log(u"FRAMES|EXC={!r}".format(e))
        return int(n)

    def d_s2_shot(tag):
        """全屏截图 → 材料区（观感唯一客观留证）。"""
        p = d_s2_os.path.join(D_S2_OUT, u"d_s2_" + str(tag) + u".png")
        try:
            d_s2_mkdir()
            ok = renpy.screenshot(p)
            d_s2_log(u"SHOT|{}|ok={!r}".format(tag, ok))
            return ok
        except Exception as e:
            d_s2_log(u"SHOT|{}|EXC={!r}".format(tag, e))
            return False

    def d_s2_tex(tag=u""):
        """显存读数（官方 :undocumented: 但可用；d-s1 同法）。"""
        try:
            v = renpy.get_texture_size()
            d_s2_log(u"TEX|{}|{}".format(tag, repr(v)))
            return v
        except Exception as e:
            d_s2_log(u"TEX|{}|EXC={!r}".format(tag, e))
            return None

    def d_s2_flag(name, setit=False):
        """一个「不随读档/回滚恢复」的进程内旗标：挂在函数对象的 __dict__ 上，
        pickle 对函数是按引用存的，所以 renpy.load() 把它带不回去。
        用途：区分「存档点重入」的第一遍与读档后那一遍（见 label d_s2_p_saveload）。"""
        f = d_s2_flag.__dict__
        if setit:
            f[name] = True
        return bool(f.get(name, False))

    def d_s2_cfg(tag, names):
        for nm in names:
            d_s2_log(u"CFG|{}|{}={!r}".format(tag, nm, getattr(renpy.config, nm, "MISSING")))

    def d_s2_try(tag, fn):
        """跑一件可能失败的事，只记录不抛出（拿报错原文当证据）。"""
        try:
            r = fn()
            d_s2_log(u"TRY|{}|OK|{}".format(tag, repr(r)[:300]))
            return r
        except Exception as e:
            d_s2_log(u"TRY|{}|ERR|{}: {}".format(tag, type(e).__name__, str(e)[:500]))
            return None

    def d_s2_api(tag, path):
        """API 存在性核对：从 renpy 包根沿点号走一遍，存在/缺失都落日志。
        本路硬纪律：写进代码的每个精确名必须先经这里或 SDK 源码 grep 核实。"""
        try:
            obj = renpy
            for part in path.split(u"."):
                obj = getattr(obj, part)
            d_s2_log(u"API|{}|{}|OK|{}".format(tag, path, type(obj).__name__))
            return True
        except Exception as e:
            d_s2_log(u"API|{}|{}|MISSING|{}".format(tag, path, type(e).__name__))
            return False

    def d_s2_env(tag=u"env"):
        """环境快照 + 本路用到的全部精确 API 名核对（含 d-a1 声称存在但实际不存在的）。"""
        d_s2_log(u"ENV|{}|ver={}|tuple={}|basedir={}|screen={}x{}|gl2={}|test={}".format(
            tag, renpy.version_string, repr(renpy.version_tuple), renpy.config.basedir,
            renpy.config.screen_width, renpy.config.screen_height,
            renpy.config.gl2, renpy.is_in_test()))
        d_s2_log(u"ENV|{}|variants={}".format(tag, repr(list(renpy.config.variants))))
        # —— 真名（写代码前已逐条在 SDK 源码定位）——
        for p in [u"config.layers", u"config.menu_clear_layers", u"config.context_clear_layers",
                  u"config.sticky_layers", u"config.detached_layers", u"config.transient_layers",
                  u"config.after_load_callbacks", u"config.before_load_callbacks",
                  u"config.after_load_transition", u"config.periodic_callbacks",
                  u"config.per_frame_screens", u"config.performance_window",
                  u"config.fast_redraw_frames", u"config.gl_blend_func",
                  u"config.keep_screenshot_entering_menu", u"config.atl_function_always_blocks",
                  u"config.game_main_transition",
                  u"get_screen", u"show_screen", u"hide_screen", u"has_screen",
                  u"has_label", u"add_layer", u"restart_interaction", u"is_in_test",
                  u"get_showing_tags", u"count_displayables_in_layer", u"showing",
                  u"get_image_bounds", u"scene", u"hide", u"show",
                  u"get_renderer_info", u"get_texture_size", u"screenshot",
                  u"variant", u"get_on_battery", u"vibrate", u"time",
                  u"save", u"load", u"can_load", u"block_rollback", u"dynamic",
                  u"call_in_new_context", u"full_restart", u"random", u"store.main_menu"]:
            d_s2_api(u"env", p)
        # —— 臆造名复核（d-a1 §2.4 / R-07 / R-11 声称可用；这里当场验尸）——
        for p in [u"config.main_menu_screen", u"config.main_menu_cleanup",
                  u"config.dynamic_background", u"config.animated_background",
                  u"config.menu_background", u"config.weather", u"config.day_night_cycle",
                  u"get_image_at", u"get_displayable", u"config.atl_time_warp"]:
            d_s2_api(u"fake", p)
        d_s2_cfg(u"env", [u"layers", u"menu_clear_layers", u"context_clear_layers",
                          u"sticky_layers", u"detached_layers", u"transient_layers",
                          u"per_frame_screens", u"performance_window", u"fast_redraw_frames",
                          u"keep_screenshot_entering_menu", u"atl_function_always_blocks",
                          u"gl_vsync", u"idle_frame", u"image_cache_size_mb", u"max_texture_size"])
        d_s2_log(u"RINFO|keys={}".format(repr(d_s2_try(u"rinfo", lambda: sorted(renpy.get_renderer_info().keys())))))
        d_s2_log(u"RINFO|all={}".format(repr(d_s2_try(u"rinfo2", lambda: renpy.get_renderer_info()))))
        d_s2_log(u"RINFO|additive={!r}|models={!r}|web={!r}|battery={!r}".format(
            d_s2_try(u"ra", lambda: renpy.get_renderer_info().get("additive")),
            d_s2_try(u"rm", lambda: renpy.get_renderer_info().get("models")),
            d_s2_try(u"rw", lambda: renpy.variant(u"web")),
            d_s2_try(u"rb", lambda: renpy.get_on_battery())))
        return True

    # =================================================================
    # 程序化纹理：纯 Python 造 PNG（RGBA8，filter=0），横向严格周期
    # =================================================================
    def d_s2_chunk(tag, data):
        crc = d_s2_zlib.crc32(tag + data) & 0xFFFFFFFF
        return d_s2_struct.pack(">I", len(data)) + tag + data + d_s2_struct.pack(">I", crc)

    def d_s2_png(w, h, rowfn):
        """rowfn(y) → 长度 4*w 的 RGBA bytes。"""
        rows = bytearray()
        for y in range(h):
            rows.append(0)
            rows += rowfn(y)
        ihdr = d_s2_struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + d_s2_chunk(b"IHDR", ihdr)
                + d_s2_chunk(b"IDAT", d_s2_zlib.compress(bytes(rows), 1))
                + d_s2_chunk(b"IEND", b""))

    def d_s2_buf_png(w, h, buf):
        """已算好的 RGBA bytes → PNG 字节。"""
        return d_s2_png(w, h, lambda y: buf[y * 4 * w:(y + 1) * 4 * w])

    CLEAR4 = b"\x00\x00\x00\x00"

    def d_s2_rgb(hexcolor):
        return (int(hexcolor[1:3], 16), int(hexcolor[3:5], 16), int(hexcolor[5:7], 16))

    def d_s2_profile(w, seed, amps, base):
        """横向无缝周期轮廓：amps=[(整数频率, 幅度px), ...]，频率取整 → x=0 与 x=w 同值。"""
        r = d_s2_rand.Random(seed)
        ph = [r.uniform(0.0, 6.28318) for _ in amps]
        out = []
        for x in range(w):
            y = base
            for (f, a), p in zip(amps, ph):
                y += a * d_s2_math.sin(6.28318 * f * x / float(w) + p)
            out.append(int(y))
        return out

    def d_s2_ridge_row(w, prof, y, col, soft=4):
        """剪影带单行（只在轮廓带内调用）：轮廓以下不透明，边界 soft 像素渐隐。"""
        row = bytearray(4 * w)
        for x in range(w):
            hp = prof[x]
            if y >= hp + soft:
                a = 255
            elif y >= hp - soft:
                a = int(255 * (soft - (hp - y)) / float(2 * soft))
            else:
                a = 0
            if a > 0:
                o = x * 4
                row[o] = col[0]
                row[o + 1] = col[1]
                row[o + 2] = col[2]
                row[o + 3] = a
        return bytes(row)

    def d_s2_ridge_buf(w, h, prof, col, soft=4):
        """整幅剪影：带外走「整行常数」快速路径，带内才逐列 → 1600x720 只有约 20 万次运算。"""
        opaque = bytes((col[0], col[1], col[2], 255)) * w
        clear = CLEAR4 * w
        lo = min(prof)
        hi = max(prof)
        buf = bytearray(4 * w * h)
        for y in range(h):
            if y < lo - soft:
                row = clear
            elif y >= hi + soft:
                row = opaque
            else:
                row = d_s2_ridge_row(w, prof, y, col, soft)
            o = y * 4 * w
            buf[o:o + 4 * w] = row
        return bytes(buf)

    def d_s2_sheet_buf(w, h, blobs, base_a=255):
        """零填充 + 局部涂抹的柔光团簇（星点/云斑）；每团按 ±w 复制三份 → 横向平移无缝。"""
        buf = bytearray(4 * w * h)
        for (cx, cy, rad, col, amul) in blobs:
            x0 = int(cx * w)
            y0 = int(cy * h)
            rf = float(rad)
            for dx in (-w, 0, w):
                cxx = x0 + dx
                ylo = max(0, y0 - rad)
                yhi = min(h, y0 + rad + 1)
                for yy in range(ylo, yhi):
                    dy = (yy - y0) / rf
                    dy2 = dy * dy
                    if dy2 >= 1.0:
                        continue
                    rb = yy * w * 4
                    for xx in range(max(0, cxx - rad), min(w, cxx + rad + 1)):
                        ddx = (xx - cxx) / rf
                        d2 = ddx * ddx + dy2
                        if d2 >= 1.0:
                            continue
                        a = int(base_a * amul * (1.0 - d2) ** 2)
                        if a <= 0:
                            continue
                        o = rb + xx * 4
                        if buf[o + 3] < a:
                            buf[o] = col
                            buf[o + 1] = col
                            buf[o + 2] = col
                            buf[o + 3] = a
        return bytes(buf)

    def d_s2_blob_png(w, h, rgb):
        """径向发光斑（中心实、边缘二次衰减到透明）：光斑 / 雪花弹通用。"""
        cx = w / 2.0
        cy = h / 2.0
        rad = min(w, h) / 2.0

        def row(y):
            out = bytearray(4 * w)
            dy = (y - cy) / rad
            dy2 = dy * dy
            if dy2 < 1.0:
                for x in range(w):
                    ddx = (x - cx) / rad
                    d2 = ddx * ddx + dy2
                    if d2 >= 1.0:
                        continue
                    o = x * 4          # ★ out 只有一行，索引必须按行内偏移（这里踩过 IndexError）
                    out[o] = rgb[0]
                    out[o + 1] = rgb[1]
                    out[o + 2] = rgb[2]
                    out[o + 3] = int(255 * (1.0 - d2) ** 2)
            return bytes(out)
        return d_s2_png(w, h, row)

    def d_s2_rain_png():
        """雨丝：4x30 竖亮线（中间最亮两端渐隐），左右对称 → 没有方向性接缝观感。"""
        w = 4
        h = 30

        def row(y):
            a = int(205 * d_s2_math.sin(3.14159 * y / (h - 1)))
            if a < 0:
                a = 0
            if a > 255:
                a = 255
            b = int(a * 0.55)
            e1 = bytes((190, 215, 240, b))
            e2 = bytes((215, 232, 250, a))
            return e1 + e2 + e2 + e1
        return d_s2_png(w, h, row)

    def d_s2_vignette_png(w=256, h=144):
        """前景遮罩：中心透明、四角不透明（喂给 AlphaMask 当 mask 用）。"""
        cx = w / 2.0
        cy = h / 2.0

        def row(y):
            out = bytearray(4 * w)
            dy = (y - cy) / cy
            for x in range(w):
                dx = (x - cx) / cx
                d = min(1.0, (dx * dx + dy * dy) / 1.35)
                o = x * 4
                out[o + 3] = int(255 * max(0.0, (d - 0.35) / 0.65))
            return bytes(out)
        return d_s2_png(w, h, row)

    def d_s2_fog_png(w=640, h=200):
        """雾带：横向拉长的高斯团，低 alpha，叠在 blur 层上当半透明白。"""
        cx = w / 2.0
        cy = h / 2.0

        def row(y):
            out = bytearray(4 * w)
            dy = (y - cy) / cy
            for x in range(w):
                dx = (x - cx) / cx
                d2 = dx * dx * 0.55 + dy * dy
                o = x * 4
                out[o] = 226
                out[o + 1] = 232
                out[o + 2] = 240
                out[o + 3] = int(150 * max(0.0, 1.0 - d2) ** 2)
            return bytes(out)
        return d_s2_png(w, h, row)

    # 分辨率锤：只在「我自己的副本工程」里钉 1280x720；共享沙盒维持默认 800x600 不受影响
    if u"lab-d_s2" in (renpy.config.basedir or u""):
        renpy.config.screen_width = 1280
        renpy.config.screen_height = 720
        d_s2_log(u"RES|forced_1280x720|basedir={}".format(renpy.config.basedir))


# =====================================================================
# 纹理预算：init -950 一次性算 RGBA 缓冲，init -900 只封 PNG
# 横向 1600 > 屏宽 1280（xpan 前提），云带纵向 900 > 屏高 720（ypan 前提）
# =====================================================================
init -950 python:

    _tb = d_s2_time.time()
    D_S2_TW = 1600

    d_s2_prof_far = d_s2_profile(D_S2_TW, 20260910, [(1, 42), (2, 26), (5, 14), (11, 7)], 430)
    d_s2_prof_near = d_s2_profile(D_S2_TW, 777, [(1, 66), (3, 34), (7, 18), (17, 9)], 520)
    d_s2_buf_far = d_s2_ridge_buf(D_S2_TW, 720, d_s2_prof_far, (26, 40, 66))
    d_s2_buf_near = d_s2_ridge_buf(D_S2_TW, 720, d_s2_prof_near, (9, 14, 24))

    _rs = d_s2_rand.Random(4242)
    d_s2_buf_stars = d_s2_sheet_buf(1280, 720, [
        (_rs.random(), _rs.random() * 0.55, 2 + _rs.randint(0, 2), 255,
         0.55 + 0.45 * _rs.random()) for _i in range(160)])

    _rc = d_s2_rand.Random(909)
    d_s2_buf_clouds = d_s2_sheet_buf(1280, 900, [
        (_rc.random(), _rc.random(), 60 + _rc.randint(0, 5) * 26, 255,
         0.30 + 0.22 * _rc.random()) for _i in range(26)])

    D_S2_TEX_MS = int((d_s2_time.time() - _tb) * 1000)
    d_s2_log(u"TEXBUILD|ms={}|far={}|near={}|stars={}|clouds={}".format(
        D_S2_TEX_MS, len(d_s2_buf_far), len(d_s2_buf_near),
        len(d_s2_buf_stars), len(d_s2_buf_clouds)))


init -900:

    image d_s2_far = im.Data(d_s2_buf_png(D_S2_TW, 720, d_s2_buf_far), u"d_s2_far.png")
    image d_s2_near = im.Data(d_s2_buf_png(D_S2_TW, 720, d_s2_buf_near), u"d_s2_near.png")
    image d_s2_stars = im.Data(d_s2_buf_png(1280, 720, d_s2_buf_stars), u"d_s2_stars.png")
    image d_s2_clouds = im.Data(d_s2_buf_png(1280, 900, d_s2_buf_clouds), u"d_s2_clouds.png")

    image d_s2_glow = im.Data(d_s2_blob_png(256, 256, (255, 214, 150)), u"d_s2_glow.png")
    image d_s2_coolglow = im.Data(d_s2_blob_png(256, 256, (150, 190, 255)), u"d_s2_coolglow.png")
    image d_s2_flake = im.Data(d_s2_blob_png(22, 22, (255, 255, 255)), u"d_s2_flake.png")
    image d_s2_rain = im.Data(d_s2_rain_png(), u"d_s2_rain.png")
    image d_s2_vig = im.Data(d_s2_vignette_png(), u"d_s2_vig.png")
    image d_s2_fog = im.Data(d_s2_fog_png(), u"d_s2_fog.png")
