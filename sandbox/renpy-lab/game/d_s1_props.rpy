# =====================================================================
# d_s1_props.rpy —— D-s1 实测探针 · transform property 组
#
# 覆盖选题：1 xpan/ypan 无缝平移与视差、2 additive/alpha/blur、
#           4 maxsize/mipmap/nearest、7 polar 极坐标走位、
#           6 atl_warper + warp 子句、fps 与 5FPS 回落
#
# 纪律：全部符号带 d_s1_ 前缀；纹理一律 d_s1_png() 现场生成，零外部素材。
# =====================================================================

define d_s1_tick_state = { "tag" : None, "n" : 0, "t0" : 0.0, "at" : [ ] }
define d_s1_hash_state = { "n" : 0, "runs" : [ ] }

init -800 python:

    import math as d_s1_math
    import random as d_s1_random

    # HUD 文本容器：用 dict 可变内容，避开 python 函数里给 store 变量重新赋值
    # 需要写 store. 前缀这个坑（官方 sprites 文档示例正是 store.repulsor_pos = ...）
    d_s1_hud_state = { "tag" : u"" }

    # ---- 定尺寸色块（Solid 本身不认 size，必须套 Transform.xysize）----
    def d_s1_box(color, w, h, **props):
        return Transform(Solid(color), xysize=(w, h), **props)

    # ---- 渲染尺寸探针（判断某属性到底影响了输出还是只存而不用）----
    def d_s1_rsize(tag, d, w=1280, h=720):
        try:
            r = renpy.render(d, w, h, 1)
            d_s1_log(u"RSIZE|{}|{}x{}".format(tag, r.width, r.height))
            return (r.width, r.height)
        except Exception as e:
            d_s1_log(u"RSIZE|{}|EXC={!r}".format(tag, e))
            return None

    # ---- 验“renpy.pause() 期间 screen timer 到底开不开火”----
    def d_s1_timer_fired(tag):
        d_s1_log(u"TIMERPROBE|fired|{}|t={:.2f}".format(tag, d_s1_time.time()))
        renpy.hide_screen(u"d_s1_timerprobe")

    # ---- SplineMotion 构造（实测两坑：points 嵌套格式 + store 层 curry 双包装）----
    # store 里的 Motion 是 renpy.curry 包过的（curry.py:117 Partial(Partial, fn)），
    # 所以 SplineMotion(...) 返回的是 Partial，直接 show expression 报
    # "Not a displayable: <partial ...>"——必须再叫一次 () 才拿到真 displayable。
    def d_s1_spline(points, time, child):
        raw = SplineMotion(points, time, child)
        d_s1_log(u"SPLINE|first_type={!r}|has_render={!r}".format(
            type(raw).__name__, hasattr(raw, u"render")))
        inst = raw()
        d_s1_log(u"SPLINE|after_call_type={!r}|has_render={!r}".format(
            type(inst).__name__, hasattr(inst, u"render")))
        return inst

    # ---- HUD：让每张截图自带说明，避免看图猜题 ----
    def d_s1_hud(s):
        d_s1_hud_state[u"tag"] = s
        renpy.show_screen(u"d_s1_hudscr")
        renpy.restart_interaction()

    # ---- 帧计数探针（Transform function= 官方签名 function(trans, st, at)）----
    def d_s1_tick(trans, st, at):
        s = d_s1_tick_state
        if s["tag"] is not None:
            s["n"] += 1
            if len(s["at"]) < 600:
                s["at"].append(round(at, 4))
        return None

    def d_s1_tick_start(tag):
        d_s1_tick_state["tag"] = tag
        d_s1_tick_state["n"] = 0
        d_s1_tick_state["at"] = [ ]
        d_s1_tick_state["t0"] = d_s1_time.time()

    def d_s1_tick_stop():
        s = d_s1_tick_state
        el = max(1e-6, d_s1_time.time() - s["t0"])
        ats = s["at"]
        deltas = [ round(ats[i + 1] - ats[i], 4) for i in range(len(ats) - 1) ]
        uniq = sorted(set(deltas))
        d_s1_log(u"TICK|{}|calls={}|elapsed={:.2f}|rate={:.2f}/s|at[:8]={}|dstep_uniq[:8]={}|dmin={}|dmax={}".format(
            s["tag"], s["n"], el, s["n"] / el, ats[:8], uniq[:8],
            (min(deltas) if deltas else None), (max(deltas) if deltas else None)))
        s["tag"] = None

    # ---- 截图哈希采样：连续多帧画面是否被"量化"到同一时刻 ----
    def d_s1_hash():
        st = d_s1_hash_state
        try:
            data = renpy.screenshot_to_bytes((96, 54))
            h = d_s1_zlib.crc32(data) & 0xFFFFFFFF
            if st["runs"] and st["runs"][-1][0] == h:
                st["runs"][-1][1] += 1
            else:
                st["runs"].append([h, 1])
            st["n"] += 1
        except Exception as e:
            d_s1_log(u"HASH|EXC={!r}".format(e))

    def d_s1_hash_report(tag):
        runs = d_s1_hash_state["runs"]
        d_s1_log(u"HASH|{}|samples={}|distinct={}|run_lengths={}".format(
            tag, d_s1_hash_state["n"], len(runs), [r[1] for r in runs]))
        d_s1_hash_state["n"] = 0
        d_s1_hash_state["runs"] = [ ]

    # ---- 自定义 warper（官方注册通道：renpy.atl_warper）----
    @renpy.atl_warper
    def d_s1_w_heartbeat(t):
        """双跳缓动：冲到 72% → 回落 12% → 再冲满。模拟心跳/探头。"""
        if t <= 0.30:
            return (t / 0.30) * 0.72
        if t <= 0.55:
            return 0.72 - 0.12 * ((t - 0.30) / 0.25)
        return 0.60 + 0.40 * ((t - 0.55) / 0.45)

    @renpy.atl_warper
    def d_s1_w_backout(t):
        """末端过冲回弹（官方 back 系只在头/尾各一种，这个是纯尾回弹）。"""
        return 1.0 - (1.0 - t) * (1.0 - t) * (d_s1_math.cos(t * 3.14159 * 2.0) * 0.10)


# =====================================================================
# 静态靶与 ATL 动画变体（全部写在 init -700 块里，确保排在 -800 之后）
# =====================================================================
init -700:

    image d_s1_bg_black = Solid("#04070c")
    image d_s1_bg_mid = Solid("#12304a")

    image d_s1_blurtarget = Fixed(Solid("#12304a"), Text(u"BLUR 模糊", size=120, color="#ffffff", xalign=0.5, yalign=0.40), Text(u"0123456789 · 只糊到自身边界为止", size=40, color="#ffd28f", xalign=0.5, yalign=0.70), xsize=1280, ysize=720)

    # ---- 选题 1：xpan / ypan ----
    image d_s1_v_static_pano:
        "d_s1_pano"
        xysize (1280, 720)
        xpan 0.0

    image d_s1_v_xpan:
        "d_s1_pano"
        xysize (1280, 720)
        xpan 0.0
        linear 8.0 xpan 360.0

    image d_s1_v_xpan_np:
        "d_s1_pano_np"
        xysize (1280, 720)
        xpan 0.0
        linear 8.0 xpan 360.0

    image d_s1_v_ypan:
        "d_s1_vpano"
        xysize (1280, 720)
        ypan 0.0
        linear 8.0 ypan 360.0

    # 视差双层：远景 16s/圈、近景 4s/圈（同一 xpan 机制，只改周期）
    image d_s1_v_pano_far:
        "d_s1_pano"
        xysize (1280, 720)
        alpha 0.45
        xpan 0.0
        linear 16.0 xpan 360.0

    image d_s1_v_pano_near:
        "d_s1_pano_np"
        xysize (1280, 300)
        pos (0, 420)
        anchor (0, 0)
        xpan 0.0
        linear 4.0 xpan 360.0

    # xtile 多副本：一次平移铺 N 张，省 N 个 show
    image d_s1_v_xtile:
        "d_s1_pano"
        xysize (1280, 720)
        xtile 3
        xpan 0.0
        linear 8.0 xpan 360.0

    # ---- 选题 2：blur ----
    image d_s1_v_blur_on:
        "d_s1_blurtarget"
        blur 26.0

    image d_s1_v_blur_anim:
        "d_s1_blurtarget"
        blur 0.0
        linear 1.0 blur 40.0
        linear 1.0 blur 0.0
        repeat

    # ---- 选题 4：maxsize / xysize+fit / nearest / mipmap ----
    image d_s1_v_big_raw:
        "d_s1_big"
        pos (0, 0)
        anchor (0, 0)

    image d_s1_v_big_maxsize:
        "d_s1_big"
        maxsize (640, 360)
        pos (0, 0)
        anchor (0, 0)

    image d_s1_v_big_xysize:
        "d_s1_big"
        xysize (640, 360)
        fit "contain"
        pos (0, 0)
        anchor (0, 0)

    image d_s1_v_nearest_on:
        "d_s1_small"
        xysize (640, 640)
        pos (320, 40)
        anchor (0, 0)
        nearest True

    image d_s1_v_nearest_off:
        "d_s1_small"
        xysize (640, 640)
        pos (320, 40)
        anchor (0, 0)
        nearest False

    image d_s1_v_mip_auto:
        "d_s1_checker"
        xysize (160, 160)
        pos (560, 280)
        anchor (0, 0)

    image d_s1_v_mip_on:
        "d_s1_checker_mip_on"
        xysize (160, 160)
        pos (560, 280)
        anchor (0, 0)

    image d_s1_v_mip_off:
        "d_s1_checker_mip_off"
        xysize (160, 160)
        pos (560, 280)
        anchor (0, 0)

    # ---- 选题 7：polar ----
    image d_s1_v_orbit_int:
        Text(u"●", size=90, color="#ffdd55")
        around (0.5, 0.5)
        anchor (0.5, 0.5)
        radius 240
        angle 0.0
        linear 4.0 angle 360.0
        repeat

    image d_s1_v_orbit_float:
        Text(u"●", size=90, color="#8fd3ff")
        around (0.5, 0.5)
        anchor (0.5, 0.5)
        radius 0.2
        angle 0.0
        linear 4.0 angle 360.0
        repeat

    # ---- 选题 6：warp 子句 + 自定义 warper ----
    image d_s1_v_warp_hb:
        Solid("#ff5a2a")
        xysize (120, 120)
        pos (80, 120)
        anchor (0, 0)
        warp d_s1_w_heartbeat 2.0 pos (1080, 120)

    image d_s1_v_warp_bo:
        Solid("#3ad0ff")
        xysize (120, 120)
        pos (80, 280)
        anchor (0, 0)
        warp d_s1_w_backout 2.0 pos (1080, 280)

    image d_s1_v_warp_official:
        Solid("#7cff9e")
        xysize (120, 120)
        pos (80, 440)
        anchor (0, 0)
        easeout_bounce 2.0 pos (1080, 440)

    # 官方样条口径是 ATL 的 knot 子句（doc_txt/transforms.txt:486-517）：
    #   写法 = 先给终点值，再跟 1~N 个 knot；1 个 knot→二次贝塞尔，
    #   2 个 knot→三次贝塞尔，≥3 个→Catmull-Rom 插值（穿过每个点）。
    #   注意 knot 不是"路径途经点"，而是贝塞尔把手，画面轨迹可能看起来很怪。
    image d_s1_v_knot:
        Solid("#ffd28f")
        xysize (80, 80)
        xanchor 0.5
        yanchor 0.5
        align (0.10, 0.85)
        linear 4.0 align (0.90, 0.85) knot (0.30, 0.55) knot (0.70, 0.98)

    image d_s1_v_knot1:
        Solid("#ff5af0")
        xysize (60, 60)
        xanchor 0.5
        yanchor 0.5
        align (0.10, 0.30)
        linear 4.0 align (0.90, 0.30) knot (0.50, 0.05)

    image d_s1_v_knot3:
        Solid("#7cff9e")
        xysize (60, 60)
        xanchor 0.5
        yanchor 0.5
        align (0.10, 0.55)
        linear 4.0 align (0.90, 0.55) knot (0.30, 0.20) knot (0.50, 0.80) knot (0.70, 0.30)

    # ---- fps 属性 + 5FPS 回落锤 ----
    # function=d_s1_tick 用来拿每帧的 ATL 时间 at，直接看 at 是不是被量化到 0.2s 步进
    # （比“连续截图比哈希”干净：零额外渲染开销，也不依赖交互循环）。
    image d_s1_v_move_smooth:
        Solid("#ffffff")
        function d_s1_tick
        xysize (40, 400)
        pos (60, 200)
        anchor (0, 0)
        linear 2.0 pos (1180, 200)
        repeat
    
    image d_s1_v_move_fps5:
        Solid("#ffe14d")
        function d_s1_tick
        fps 5.0
        xysize (40, 400)
        pos (60, 200)
        anchor (0, 0)
        linear 2.0 pos (1180, 200)
        repeat

    image d_s1_v_idle:
        "d_s1_pano"
        xysize (1280, 720)

    image d_s1_v_pause0:
        "d_s1_pano"
        xysize (1280, 720)
        pause 0
        repeat


# =====================================================================
# HUD 与采样屏
# =====================================================================
screen d_s1_hudscr():
    frame:
        xsize 1280
        ysize 40
        xalign 0.5
        yalign 0.0
        padding (0, 2)
        background "#000000d0"
        text d_s1_hud_state["tag"] size 22 color "#ffd28f" xalign 0.5 yalign 0.5


screen d_s1_sampler(rate, duration):
    timer float(rate) action Function(d_s1_hash) repeat True
    timer float(duration) action Function(renpy.hide_screen, u"d_s1_sampler")


screen d_s1_timerprobe(delay, tag):
    timer float(delay) action Function(d_s1_timer_fired, tag)


# =====================================================================
# 探针 label
# =====================================================================

# ---- 运行时真值表：属性名 / 官方签名 / warper 名单 ----
label d_s1_p_truth:
    $ d_s1_hud(u"运行时真值表：属性名 + 官方签名 + warper 名单")
    $ d_s1_prop(u"names", [u"xpan", u"ypan", u"ypans", u"xtile", u"ytile", u"maxsize", u"xysize",
                           u"size", u"nearest", u"additive", u"blur", u"fps", u"mipmap",
                           u"blend", u"gl_blend_func", u"around", u"angle", u"radius",
                           u"anchorradius", u"point_to", u"show_cancels_hide", u"perspective",
                           u"mesh", u"shader", u"matrixcolor", u"fit", u"xsize", u"ysize"])
    $ d_s1_warper_table()
    $ d_s1_sig(u"ImageDissolve", ImageDissolve)
    $ d_s1_sig(u"AlphaDissolve", AlphaDissolve)
    $ d_s1_sig(u"Pixellate", Pixellate)
    $ d_s1_sig(u"CropMove", CropMove)
    $ d_s1_sig(u"MoveTransition", MoveTransition)
    $ d_s1_sig(u"Move", Move)
    $ d_s1_sig(u"Motion", Motion)
    $ d_s1_log(u"STORE|ParticleFrame=%r" % hasattr(renpy.store, u"ParticleFrame"))
    $ d_s1_sig(u"SplineMotion", SplineMotion)
    $ d_s1_sig(u"SpriteManager", SpriteManager)
    $ d_s1_sig(u"Particles", Particles)
    $ d_s1_sig(u"SnowBlossom", SnowBlossom)
    $ d_s1_sig(u"Movie", Movie)
    $ d_s1_log(u"IMG|im.TupleNoise=%r" % hasattr(im, u"TupleNoise"))
    $ d_s1_log(u"IMG|im.TupleBumps=%r" % hasattr(im, u"TupleBumps"))
    $ d_s1_log(u"IMG|im.Data=%r|im.Scale=%r|im.Downscale=%r|im.Tile=%r" % (
        hasattr(im, u"Data"), hasattr(im, u"Scale"), hasattr(im, u"Downscale"), hasattr(im, u"Tile")))
    $ d_s1_log(u"WARP|d_s1_w_heartbeat_in_warpers=%r" % (u"d_s1_w_heartbeat" in renpy.atl.warpers))
    lab_sys "d_s1 真值表已落盘"
    return

# ---- 选题 1：xpan / ypan 无缝平移与视差 ----
label d_s1_p_xpan:
    $ d_s1_hud(u"xpan 0→360（POT 1024x512）｜中线=0°，左右边缘=∓180°")
    scene d_s1_v_static_pano
    $ renpy.pause(0.4)
    $ d_s1_shot(u"xpan_center0")
    scene d_s1_v_xpan
    $ renpy.pause(0.05)
    $ d_s1_shot(u"xpan_t00")
    $ renpy.pause(0.95)
    $ d_s1_shot(u"xpan_t01")
    $ renpy.pause(0.95)
    $ d_s1_shot(u"xpan_t02")
    $ renpy.pause(0.95)
    $ d_s1_shot(u"xpan_t03")
    $ renpy.pause(0.95)
    $ d_s1_shot(u"xpan_t04_180deg")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"xpan_t05")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"xpan_t06")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"xpan_t07")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"xpan_t08_360deg")
    $ d_s1_fps(u"xpan_pot")
    lab_sys "d_s1 xpan POT 序列已拍"
    return

label d_s1_p_xpan_np:
    $ d_s1_hud(u"xpan 0→360（非 2 的幂 1000x500）")
    scene d_s1_v_xpan_np
    $ renpy.pause(0.5)
    $ d_s1_shot(u"xpan_np_t00")
    $ renpy.pause(1.5)
    $ d_s1_shot(u"xpan_np_t01")
    $ renpy.pause(2.0)
    $ d_s1_shot(u"xpan_np_t02_edge")
    $ renpy.pause(2.0)
    $ d_s1_shot(u"xpan_np_t03")
    $ renpy.pause(2.0)
    $ d_s1_shot(u"xpan_np_t04_wrap")
    $ d_s1_fps(u"xpan_nonpot")
    lab_sys "d_s1 xpan 非POT 序列已拍"
    return

label d_s1_p_ypan:
    $ d_s1_hud(u"ypan 0→360（垂直 512x1024）")
    scene d_s1_v_ypan
    $ renpy.pause(0.5)
    $ d_s1_shot(u"ypan_t00")
    $ renpy.pause(2.0)
    $ d_s1_shot(u"ypan_t01")
    $ renpy.pause(2.0)
    $ d_s1_shot(u"ypan_t02_edge")
    $ renpy.pause(2.0)
    $ d_s1_shot(u"ypan_t03")
    $ renpy.pause(2.0)
    $ d_s1_shot(u"ypan_t04_wrap")
    lab_sys "d_s1 ypan 序列已拍"
    return

label d_s1_p_parallax:
    $ d_s1_hud(u"视差：远景 16s/圈 + 近景 4s/圈 同用 xpan")
    scene d_s1_bg_black
    show d_s1_v_pano_far
    show d_s1_v_pano_near
    $ renpy.pause(1.0)
    $ d_s1_shot(u"parallax_t1")
    $ d_s1_fps(u"parallax_2layers")
    $ d_s1_tex(u"parallax_2layers")
    $ renpy.pause(3.0)
    $ d_s1_shot(u"parallax_t4")
    $ d_s1_fps(u"parallax_2layers_b")
    lab_sys "d_s1 视差已拍"
    return

label d_s1_p_xtile:
    $ d_s1_hud(u"xtile 3 + xpan（一次平移铺 3 副本）")
    scene d_s1_v_xtile
    $ renpy.pause(1.0)
    $ d_s1_shot(u"xtile3_t1")
    $ renpy.pause(3.0)
    $ d_s1_shot(u"xtile3_t4")
    lab_sys "d_s1 xtile 已拍"
    return

# ---- 选题 2：additive / alpha / blur ----
label d_s1_p_additive:
    $ d_s1_hud(u"additive：不透明底上叠加发光（同一组斑点）")
    scene d_s1_bg_black
    show expression d_s1_blobs(additive=False) as d_s1_blobs_lyr
    $ renpy.pause(0.5)
    $ d_s1_shot(u"additive_off")
    $ d_s1_tex(u"additive_off")
    show expression d_s1_blobs(additive=True) as d_s1_blobs_lyr
    $ renpy.pause(0.5)
    $ d_s1_shot(u"additive_on")
    $ d_s1_tex(u"additive_on")
    show expression d_s1_blobs(additive=False, alpha=0.35) as d_s1_blobs_lyr
    $ renpy.pause(0.5)
    $ d_s1_shot(u"alpha_035")
    show expression d_s1_blobs(additive=True, alpha=0.35) as d_s1_blobs_lyr
    $ renpy.pause(0.5)
    $ d_s1_shot(u"additive_on_alpha035")
    show expression d_s1_blobs(additive=True, color="#ffffff") as d_s1_blobs_lyr
    $ renpy.pause(0.4)
    $ d_s1_shot(u"additive_white")
    hide d_s1_blobs_lyr
    show d_s1_bg_mid
    show expression d_s1_blobs(additive=True) as d_s1_blobs_lyr
    $ renpy.pause(0.5)
    $ d_s1_shot(u"additive_over_mid_after")
    $ d_s1_fps(u"additive")
    lab_sys "d_s1 additive 已拍"
    return

label d_s1_p_blur:
    $ d_s1_hud(u"blur 0→40→0 动态模糊（代价测量）")
    scene d_s1_blurtarget
    $ renpy.pause(0.6)
    $ d_s1_fps(u"blur_none_base")
    $ d_s1_tex(u"blur_none_base")
    $ d_s1_shot(u"blur_none")
    scene d_s1_v_blur_on
    $ renpy.pause(0.6)
    $ d_s1_shot(u"blur_static26")
    $ d_s1_fps(u"blur_static_base")
    scene d_s1_v_blur_anim
    $ renpy.pause(0.6)
    $ d_s1_fps(u"blur_anim_warmup")
    $ renpy.pause(2.0)
    $ d_s1_fps(u"blur_anim_2s")
    $ d_s1_shot(u"blur_anim_mid")
    $ d_s1_tex(u"blur_anim")
    lab_sys "d_s1 blur 已拍"
    return

# ---- 选题 4：maxsize / xysize+fit / nearest / mipmap ----
label d_s1_p_maxsize:
    $ d_s1_hud(u"maxsize vs xysize+fit（2048x2048 源，显存差）")
    scene d_s1_bg_black
    $ d_s1_try(u"free0", lambda: renpy.free_memory())
    $ renpy.pause(0.6)
    $ d_s1_tex(u"base_black")
    scene d_s1_v_big_raw
    $ renpy.pause(1.0)
    $ d_s1_tex_raw = d_s1_tex(u"big_raw")
    $ d_s1_shot(u"big_raw")
    $ d_s1_rsize(u"big_raw", Transform(u"d_s1_big"))
    scene d_s1_bg_black
    $ d_s1_try(u"free1", lambda: renpy.free_memory())
    $ renpy.pause(0.8)
    $ d_s1_tex(u"base_after_raw")
    scene d_s1_v_big_maxsize
    $ renpy.pause(1.0)
    $ d_s1_tex_ms = d_s1_tex(u"big_maxsize")
    $ d_s1_shot(u"big_maxsize")
    $ d_s1_rsize(u"big_maxsize", Transform(u"d_s1_big", maxsize=(640, 360)))
    scene d_s1_bg_black
    $ d_s1_try(u"free2", lambda: renpy.free_memory())
    $ renpy.pause(0.8)
    $ d_s1_tex(u"base_after_maxsize")
    scene d_s1_v_big_xysize
    $ renpy.pause(1.0)
    $ d_s1_tex_xy = d_s1_tex(u"big_xysize")
    $ d_s1_shot(u"big_xysize")
    $ d_s1_rsize(u"big_xysize", Transform(u"d_s1_big", xysize=(640, 360), fit="contain"))
    $ d_s1_log(u"LOADLOG|%r" % (list(renpy.get_image_load_log())[-6:],))
    $ d_s1_log(u"CONC|maxsize|raw={!r}|maxsize={!r}|xysize={!r}|all_equal={!r}".format(
        d_s1_tex_raw, d_s1_tex_ms, d_s1_tex_xy, d_s1_tex_raw == d_s1_tex_ms == d_s1_tex_xy))
    lab_sys "d_s1 maxsize 显存读数已落盘"
    return

label d_s1_p_nearest:
    $ d_s1_hud(u"nearest True / False：16x16 放大到 640")
    scene d_s1_bg_black
    show d_s1_v_nearest_on
    $ renpy.pause(0.6)
    $ d_s1_shot(u"nearest_on")
    hide d_s1_v_nearest_on
    show d_s1_v_nearest_off
    $ renpy.pause(0.6)
    $ d_s1_shot(u"nearest_off")
    $ d_s1_cfg(u"nearest", [u"nearest_neighbor"])
    lab_sys "d_s1 nearest 已拍"
    return

label d_s1_p_mipmap:
    $ d_s1_hud(u"mipmap auto/True/False：1024 棋盘缩到 160 的摩尔纹")
    scene d_s1_bg_black
    show d_s1_v_mip_auto
    $ renpy.pause(0.7)
    $ d_s1_tex(u"mip_auto")
    $ d_s1_shot(u"mip_auto")
    hide d_s1_v_mip_auto
    show d_s1_v_mip_off
    $ renpy.pause(0.7)
    $ d_s1_tex(u"mip_off")
    $ d_s1_shot(u"mip_off")
    hide d_s1_v_mip_off
    show d_s1_v_mip_on
    $ renpy.pause(0.7)
    $ d_s1_tex(u"mip_on")
    $ d_s1_shot(u"mip_on")
    $ d_s1_try(u"mipmap_as_transform_prop", lambda: Transform(Solid("#fff"), mipmap=True))
    $ d_s1_cfg(u"mipmap", [u"mipmap", u"mipmap_dissolves", u"mipmap_movies", u"mipmap_text", u"nearest_neighbor"])
    lab_sys "d_s1 mipmap 已拍"
    return

# ---- 选题 7：polar 极坐标 ----
label d_s1_p_polar:
    $ d_s1_hud(u"around/angle/radius：int 半径 vs float 半径")
    scene d_s1_bg_black
    show d_s1_v_orbit_int
    show d_s1_v_orbit_float
    $ renpy.pause(0.3)
    $ d_s1_shot(u"polar_a0_top")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"polar_a90_right")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"polar_a180_bottom")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"polar_a270_left")
    $ d_s1_fps(u"polar")
    lab_sys "d_s1 polar 已拍"
    return

# ---- 选题 6：warper / warp 子句 ----
label d_s1_p_warper:
    $ d_s1_hud(u"warp 子句 + 自定义 warper（橙=心跳双跳 青=尾回弹 绿=官方 bounce）")
    scene d_s1_bg_black
    show d_s1_v_warp_hb
    show d_s1_v_warp_bo
    show d_s1_v_warp_official
    $ renpy.pause(0.2)
    $ d_s1_shot(u"warp_t00")
    $ renpy.pause(0.4)
    $ d_s1_shot(u"warp_t04")
    $ renpy.pause(0.4)
    $ d_s1_shot(u"warp_t08")
    $ renpy.pause(0.4)
    $ d_s1_shot(u"warp_t12")
    $ renpy.pause(0.4)
    $ d_s1_shot(u"warp_t16")
    $ renpy.pause(0.5)
    $ d_s1_shot(u"warp_t21_end")
    lab_sys "d_s1 warp 已拍"
    return

label d_s1_p_knot:
    $ d_s1_hud(u"ATL knot：上绿=3 knots(Catmull-Rom) 中紫=1 knot(二次贝塞尔) 下橙=2 knots(三次贝塞尔)")
    scene d_s1_bg_black
    show d_s1_v_knot
    show d_s1_v_knot1
    show d_s1_v_knot3
    $ renpy.pause(0.3)
    $ d_s1_shot(u"knot_t00")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"knot_t10")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"knot_t20")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"knot_t30")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"knot_t40_end")
    hide d_s1_v_knot
    hide d_s1_v_knot1
    hide d_s1_v_knot3
    lab_sys "d_s1 knot 已拍"
    return

# ---- 选题 7b：SplineMotion（官方文档全无，只能靠源码逆向）----
label d_s1_p_spline:
    $ d_s1_hud(u"SplineMotion：points 嵌套格式 + 必须再调一次 () 实例化")
    scene d_s1_bg_black
    # 每个"组"= [ 段终点, (控制点1)?, (控制点2)?, (时间分数)? ]
    #   · 终点在前、贝塞尔把手在后（与直觉相反）
    #   · 组末位若是 float 就被当时间分数，其余元素必须是 len==2 或 4 的坐标序列
    #   · 组长度（含时间位）2=直线 3=二次贝塞尔 4=三次贝塞尔
    # 所以直觉写法 [(x,y),(x,y),...] 会把 0.80 当时间、0.10 当坐标 → len(float) 崩。
    $ d_s1_try(u"spline_flat_wrong_format", lambda: SplineMotion([(0.10, 0.80), (0.35, 0.15), (0.65, 0.90), (0.90, 0.25)], 4.0, d_s1_box("#ff5af0", 80, 80)))
    $ d_s1_spl = d_s1_spline([ [(0.10, 0.80)], [(0.65, 0.90), (0.35, 0.15)], [(0.90, 0.25), (0.85, 0.60), 1.0] ], 4.0, d_s1_box("#ff5af0", 80, 80))
    $ d_s1_try(u"spline_easy_displayable_on_partial", lambda: renpy.easy.displayable(SplineMotion([ [(0.1, 0.8)] ], 1.0, d_s1_box(u"#fff", 20, 20))))
    show expression d_s1_spl as d_s1_spr
    $ d_s1_shot(u"spline_t00")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"spline_t10")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"spline_t20")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"spline_t30")
    $ renpy.pause(1.2)
    $ d_s1_shot(u"spline_t40_end")
    $ d_s1_fps(u"spline")
    # 字符串锚点（left/right/top/bottom/center）必须整个坐标被括号包成一组
    $ d_s1_try(u"spline_string_anchor_render", lambda: repr(d_s1_spline([ [(u"left", u"bottom")], [(u"right", u"top"), 1.0] ], 2.0, d_s1_box(u"#ffffff", 40, 40)).render(1280, 720, 1.0, 1.0))[:80])
    $ d_s1_try(u"spline_flat_string_anchor_wrong", lambda: SplineMotion([(u"left", u"bottom"), (u"right", u"top")], 2.0, d_s1_box(u"#ffffff", 40, 40)))
    $ d_s1_log(u"NOTE|spline_doc|00splines.rpy \u5728 doc_txt \u4ec5 reserved.txt:514 \u51fa\u73b0\uff0c\u5b98\u65b9\u53e3\u5f84\u662f ATL knot")
    lab_sys "d_s1 spline 已拍"
    return

# ---- fps 属性与 5FPS 回落 ----
label d_s1_p_fps:
    $ d_s1_hud(u"fps 属性：白=不限帧 黄=fps 5 量化（看画面哈希连续变化次数）")
    scene d_s1_bg_black
    show d_s1_v_move_smooth
    $ d_s1_hash_state_reset()
    show screen d_s1_timerprobe(0.3, u"during_renpy_pause")
    $ d_s1_try(u"restart_interaction", renpy.restart_interaction)
    $ for _i in range(40): d_s1_hash(); renpy.pause(0.05)
    $ d_s1_hash_report(u"smooth_linear_loop")
    $ d_s1_log(u"TIMERPROBE|checked|after_pause_loop|fired_above_means_timer_runs_in_pause")
    hide screen d_s1_timerprobe
    $ d_s1_fps(u"smooth_40draws")
    hide d_s1_v_move_smooth
    scene d_s1_bg_black
    show d_s1_v_move_fps5
    $ d_s1_hash_state_reset()
    $ for _i in range(40): d_s1_hash(); renpy.pause(0.05)
    $ d_s1_hash_report(u"fps5_quantized_loop")
    $ d_s1_fps(u"fps5_40draws")
    $ d_s1_pref(u"fps_knobs", [u"gl_powersave", u"gl_framerate", u"gl_tearing", u"text_cps"])
    $ d_s1_log(u"TESTKNOBS|maximum_framerate={!r}|timeout={!r}|gl_vsync={!r}|less_updates={!r}".format(
        getattr(_test, u"maximum_framerate", u"MISSING"),
        getattr(_test, u"timeout", u"MISSING"),
        renpy.config.gl_vsync,
        getattr(renpy.game, u"less_updates", u"MISSING")))
    lab_sys "d_s1 fps 量化采样已落盘"
    return

label d_s1_p_idle5:
    $ d_s1_hud(u"5FPS 回落：真身是 preferences.gl_powersave，不是 config.max_fps")
    scene d_s1_v_idle
    $ for _i in range(60): renpy.pause(0.02)
    $ d_s1_fps(u"idle_static")
    scene d_s1_v_pause0
    $ for _i in range(60): renpy.pause(0.02)
    $ d_s1_fps(u"idle_pause0")
    $ d_s1_cfg(u"idle", [u"idle_frame", u"performance_window", u"gl_vsync", u"predict_screens"])
    lab_sys "d_s1 5FPS 回落读数已落盘"
    return
