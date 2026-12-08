# =====================================================================
# d_s1_stage.rpy —— D-s1 实测探针 · 粒子/混合/调色/视频/文本节奏
#
# 覆盖选题：8 Particles+SpriteManager+config.gl_blend_func、
#           9 颜色矩阵工厂做情绪色漂移、5 Movie(loop=True)、
#           10 {w}/{p} 停顿
#
# 一手事实来源（写探针前已从 SDK 源码核对）：
#   renpy/display/particle.py:408-502   Particles(factory, animation=False, **properties)
#                                       factory.create(particles, st) → 新粒子列表
#                                       particle.update(st) → (x, y, t, d) 或 None=销毁
#                                       update_callback 末尾 return 0 ⇒ 每帧重绘，
#                                       粒子返回的 t 被丢弃（_t）
#   renpy/display/particle.py:505-535   SnowBlossomFactory 用 renpy.easy.displayable(image)
#                                       ⇒ 可以直接喂 Solid()/im.Data()，不需要图片文件
#   renpy/config.py:1172,1675-1679      config.gl_blend_func 预置 5 档：
#                                       normal / add / multiply / min / max
#   renpy/display/transform.py:1352     add_property("blend", any_object, None)
#   renpy/display/transform.py:1407-1420 一整族 gl_* 属性（gl_blend_func / gl_mipmap /
#                                       gl_anisotropic / gl_depth / gl_pixel_perfect ...）
#   renpy/common/00matrixcolor.rpy      11 个 *Matrix + SepiaMatrix（函数不是类）
#                                       _BaseMatrix.__call__ 里 type(other) is not type(self)
#                                       就直接 return self.get(self.value) ⇒ 跨类型不插值
#   renpy/display/video.py:375 vs 600-617  文档 :args: 是 (*, size=None, ...) 关键字限定，
#                                       真实 __init__ 第一个位置参数是 fps=24，
#                                       另有未写进 :args: 的 keep_last_frame / oversample
# =====================================================================

init -750 python:

    # -----------------------------------------------------------------
    # 自定义混合档：不 import renpy.uguu（脚本层可能被导入白名单拦），
    # 直接用手上已有的官方预置元组做变换，得到一个新档。
    # -----------------------------------------------------------------
    def d_s1_blend_setup():
        try:
            gbf = renpy.config.gl_blend_func
            d_s1_log(u"GBF|keys={}".format(sorted(gbf.keys())))
            for k in sorted(gbf.keys()):
                d_s1_log(u"GBF|{}={!r}".format(k, gbf[k]))
            add = gbf.get(u"add")
            if add is not None:
                # 把 color 方程与 alpha 方程对调，得到一个真实可运行的新档
                gbf[u"d_s1_swap"] = (add[0], add[3], add[4], add[5], add[1], add[2])
                gbf[u"d_s1_alias_add"] = add
            d_s1_log(u"GBF|after={}".format(sorted(gbf.keys())))
            return True
        except Exception as e:
            d_s1_log(u"GBF|EXC|{}: {}".format(type(e).__name__, str(e)[:400]))
            return False

    # -----------------------------------------------------------------
    # 取证小工具：颜色矩阵元组转储 / 帧哈希复位
    # -----------------------------------------------------------------
    def d_s1_hash_state_reset():
        d_s1_hash_state[u"n"] = 0
        d_s1_hash_state[u"runs"] = [ ]

    def d_s1_mat_dump(m):
        for att in (u"matrix", u"_matrix", u"values"):
            v = getattr(m, att, None)
            if v is not None:
                try:
                    return repr(list(v))[:400]
                except Exception:
                    pass
        try:
            return repr([m[i] for i in range(16)])[:400]
        except Exception as e:
            return u"ERR:" + repr(e)[:160]

    def d_s1_sepia_eq():
        a = SepiaMatrix(u"#ffeec2")
        b = TintMatrix(u"#ffeec2") * SaturationMatrix(0.0)
        ma = a(None, 1.0)
        mb = b(None, 1.0)
        d_s1_log(u"SEPIA|sepia={}".format(d_s1_mat_dump(ma)))
        d_s1_log(u"SEPIA|manual={}".format(d_s1_mat_dump(mb)))
        try:
            d_s1_log(u"SEPIA|eq={!r}".format(ma == mb))
        except Exception as e:
            d_s1_log(u"SEPIA|eq-EXC|{}".format(e))
        return True

    # -----------------------------------------------------------------
    # blend / gl_blend_func 实验台：同一批软边斑点，只换混合档
    # -----------------------------------------------------------------
    def d_s1_blend_layer(mode=None, glmode=None, alpha=0.9):
        kids = []
        for i in range(4):
            p = {u"alpha": alpha}
            if mode is not None:
                p[u"blend"] = mode
            if glmode is not None:
                p[u"gl_blend_func"] = glmode
            kids.append(Transform(d_s1_dot(u"#ff5a2a" if i % 2 == 0 else u"#3ad0ff", 320),
                                  xalign=0.22 + 0.19 * i, yalign=0.5,
                                  xanchor=0.5, yanchor=0.5, **p))
        return Fixed(*kids, xsize=1280, ysize=720)

    # -----------------------------------------------------------------
    # Particles：星点（会生会灭）
    # -----------------------------------------------------------------
    class d_s1_Star(object):
        def __init__(self, x, y, life, d):
            self.x = x
            self.y = y
            self.life = life
            self.d = d

        def update(self, st):
            self.life -= 0.15
            if self.life <= 0:
                return None
            return (self.x, self.y, self.life, self.d)

    class d_s1_StarField(object):
        def __init__(self, target=90, color=u"#8fd3ff", size=10, rate=8):
            self.d = d_s1_dot(color, size)
            self.target = target
            self.rate = rate

        def create(self, parts, st):
            if len(parts) >= self.target:
                return None
            sw = renpy.config.screen_width
            sh = renpy.config.screen_height
            out = []
            for _ in range(self.rate):
                if len(parts) + len(out) >= self.target:
                    break
                out.append(d_s1_Star(d_s1_random.randint(0, max(1, sw - 12)),
                                     d_s1_random.randint(0, max(1, sh - 12)),
                                     d_s1_random.uniform(0.4, 1.6), self.d))
            return out

        def predict(self):
            return [self.d]

    # -----------------------------------------------------------------
    # Particles：雨丝（永不消亡，循环回顶部）
    # -----------------------------------------------------------------
    class d_s1_Drop(object):
        def __init__(self, x, y, spd, d, h):
            self.x = x
            self.y = y
            self.spd = spd
            self.d = d
            self.h = h

        def update(self, st):
            self.y += self.spd
            if self.y > self.h:
                self.y = -40.0
                self.x = float(d_s1_random.randint(0, max(1, renpy.config.screen_width - 4)))
            return (self.x, self.y, 0.0, self.d)

    class d_s1_Rain(object):
        def __init__(self, count=160, color=u"#9fdcff"):
            self.d = d_s1_box(color, 3, 34)
            self.count = count
            self.parts = None

        def create(self, parts, st):
            if parts:
                return None
            sw = renpy.config.screen_width
            sh = renpy.config.screen_height
            out = []
            for _ in range(self.count):
                out.append(d_s1_Drop(float(d_s1_random.randint(0, sw)),
                                     float(d_s1_random.randint(0, sh)),
                                     float(d_s1_random.randint(14, 30)), self.d, sh))
            return out

        def predict(self):
            return [self.d]

    # -----------------------------------------------------------------
    # SpriteManager：直接操纵 sprite + update + event
    # -----------------------------------------------------------------
    def d_s1_sm_state():
        return d_s1_sm_box

    def d_s1_sm_update(st):
        box = d_s1_sm_box
        sprites = box.get(u"s", [])
        mp = renpy.get_mouse_pos()
        if mp is not None:
            px, py = float(mp[0]), float(mp[1])
            box[u"poll"] = box.get(u"poll", 0) + 1
        else:
            px, py = box.get(u"p", (640.0, 360.0))
        w = box.get(u"w", 1280)
        h = box.get(u"h", 720)
        for s in sprites:
            vx = s.x - px
            vy = s.y - py
            vl = (vx * vx + vy * vy) ** 0.5
            if vl < 1.0:
                continue
            if vl < 170.0:
                dist = 4.0 * (170.0 - vl) / 170.0
                s.x += dist * vx / vl
                s.y += dist * vy / vl
            s.x += d_s1_random.uniform(-0.6, 0.6)
            s.y += d_s1_random.uniform(-0.6, 0.6)
            if s.x < 2:
                s.x = 2.0
            if s.x > w - 2:
                s.x = float(w - 2)
            if s.y < 2:
                s.y = 2.0
            if s.y > h - 2:
                s.y = float(h - 2)
        return 0.02

    def d_s1_sm_event(ev, x, y, st):
        d_s1_sm_box[u"p"] = (float(x), float(y))
        d_s1_sm_box[u"ev"] = d_s1_sm_box.get(u"ev", 0) + 1
        return None

    def d_s1_sm_build(n=260):
        sm = SpriteManager(update=d_s1_sm_update, event=d_s1_sm_event)
        d_s1_sm_box[u"sm"] = sm
        d_s1_sm_box[u"s"] = []
        d_s1_sm_box[u"w"] = renpy.config.screen_width
        d_s1_sm_box[u"h"] = renpy.config.screen_height
        child = d_s1_costly_child()
        for _ in range(n):
            s = sm.create(child)
            s.x = d_s1_random.randint(4, max(5, renpy.config.screen_width - 40))
            s.y = d_s1_random.randint(40, max(41, renpy.config.screen_height - 40))
            d_s1_sm_box[u"s"].append(s)
        return sm

    # -----------------------------------------------------------------
    # 性能对照：同一份昂贵 child，200 个 Transform vs 200 个 Sprite
    # -----------------------------------------------------------------
    def d_s1_costly_child():
        return Fixed(Solid(u"#123a5c"),
                     Text(u"SPRITE", size=22, color=u"#ffd28f", xalign=0.5, yalign=0.15),
                     Text(u"0123456789", size=18, color=u"#8fd3ff", xalign=0.5, yalign=0.60),
                     xsize=96, ysize=52)

    def d_s1_jiggle(trans, st, at):
        base = trans._d_s1_base
        trans.xalign = base + 0.05 * (((st * 1.7) % 2.0) - 1.0)
        return 0.0

    def d_s1_xform_grid(n=200):
        child = d_s1_costly_child()
        kids = []
        for i in range(n):
            ax = 0.05 + 0.9 * ((i % 20) / 19.0)
            ay = 0.10 + 0.8 * ((i // 20) / 9.0)
            t = Transform(child, xalign=ax, yalign=ay, xanchor=0.5, yanchor=0.5,
                          function=d_s1_jiggle)
            t._d_s1_base = ax
            kids.append(t)
        return Fixed(*kids, xsize=1280, ysize=720)

    def d_s1_sm_grid_update(st):
        box = d_s1_grid_box
        for i, s in enumerate(box.get(u"s", [])):
            ax = 0.05 + 0.9 * ((i % 20) / 19.0)
            ay = 0.10 + 0.8 * ((i // 20) / 9.0)
            s.x = (ax + 0.05 * (((st * 1.7) % 2.0) - 1.0)) * box[u"w"]
            s.y = ay * box[u"h"]
        return 0.0

    def d_s1_sm_grid(n=200):
        sm = SpriteManager(update=d_s1_sm_grid_update, ignore_time=True)
        d_s1_grid_box[u"s"] = []
        d_s1_grid_box[u"w"] = renpy.config.screen_width
        d_s1_grid_box[u"h"] = renpy.config.screen_height
        child = d_s1_costly_child()
        for i in range(n):
            s = sm.create(child)
            d_s1_grid_box[u"s"].append(s)
        return sm

    def d_s1_grid_report(tag):
        try:
            ft = renpy.game.interface.frame_times
            n = len(ft)
            v = 0.0 if n < 2 else (n - 1) / max(1e-6, float(ft[-1]) - float(ft[0]))
            d_s1_log(u"PERF|{}|fps={:.2f}|n={}|tex={}".format(tag, v, n, renpy.get_texture_size()))
        except Exception as e:
            d_s1_log(u"PERF|{}|EXC|{}".format(tag, e))


define d_s1_sm_box = { }
define d_s1_grid_box = { }


# =====================================================================
# image / ATL 变体
# =====================================================================
init -700:

    # ---- 色条：情绪色漂移的靶（6 条纯色 + 中间白字，方便看通道变化）----
    # 注意：这里不用 Solid(xsize=..) 而是 Solid 外套 Transform(xysize=..)，
    # 因为 Solid 本身不认尺寸形参（display/imagelike.py:34-50）。
    image d_s1_colorbar = Fixed(
        Transform(Solid(u"#e03a3a"), xysize=(213, 720), pos=(0, 0), anchor=(0, 0)),
        Transform(Solid(u"#e0a83a"), xysize=(213, 720), pos=(213, 0), anchor=(0, 0)),
        Transform(Solid(u"#48d16a"), xysize=(213, 720), pos=(426, 0), anchor=(0, 0)),
        Transform(Solid(u"#3ad0ff"), xysize=(213, 720), pos=(639, 0), anchor=(0, 0)),
        Transform(Solid(u"#7a5cff"), xysize=(213, 720), pos=(852, 0), anchor=(0, 0)),
        Transform(Solid(u"#f2f2f2"), xysize=(213, 720), pos=(1065, 0), anchor=(0, 0)),
        Text(u"情绪色漂移 MOOD", size=64, color="#ffffff", xalign=0.5, yalign=0.45),
        xsize=1280, ysize=720)

    transform d_s1_leftpos:
        pos (10, 60)
        anchor (0, 0)

    transform d_s1_rightpos:
        pos (650, 60)
        anchor (0, 0)

    # ---- 同类型插值：饱和度呼吸（官方承诺可插值）----
    image d_s1_v_mood_sat:
        "d_s1_colorbar"
        matrixcolor SaturationMatrix(1.0)
        linear 3.0 matrixcolor SaturationMatrix(0.10)
        linear 3.0 matrixcolor SaturationMatrix(1.0)
        repeat

    # ---- 跨类型：饱和度 → 染色（源码预告会"跳"，实测验证）----
    image d_s1_v_mood_cross:
        "d_s1_colorbar"
        matrixcolor SaturationMatrix(0.15)
        linear 3.0 matrixcolor TintMatrix(u"#4aa3ff")

    # ---- 色相旋转（HueMatrix 是唯一 360° 周期的）----
    image d_s1_v_mood_hue:
        "d_s1_colorbar"
        matrixcolor HueMatrix(0.0)
        linear 6.0 matrixcolor HueMatrix(360.0)
        repeat

    # ---- 亮度呼吸（BrightnessMatrix 的 value 是加法偏移，不是倍率）----
    image d_s1_v_mood_bright:
        "d_s1_colorbar"
        matrixcolor BrightnessMatrix(0.0)
        linear 2.0 matrixcolor BrightnessMatrix(-0.55)
        linear 2.0 matrixcolor BrightnessMatrix(0.25)

    # ---- SplineMatrix：一次 linear 里"经过暗→亮→暗" ----
    image d_s1_v_mood_spline:
        "d_s1_colorbar"
        matrixcolor BrightnessMatrix(0.0)
        linear 3.0 matrixcolor SplineMatrix(BrightnessMatrix(-0.7), [ 0.0, 1.0, 0.0 ])
        repeat

    # ---- SepiaMatrix 与其等价式（灰阶坡做底，矩阵差看得清）----
    # 实测纠偏：跨行表达式 Ren'Py 会用空格拼成一段 Python 源码再 compile，
    # 所以 ATL 属性写法（matrixcolor X）在这里是非法的，必须写关键字形参。
    image d_s1_v_sepia_a = Transform(u"d_s1_mask_ramp", xysize=(600, 600),
                                     matrixcolor=SepiaMatrix(u"#ffeec2"))
    image d_s1_v_sepia_b = Transform(u"d_s1_mask_ramp", xysize=(600, 600),
                                     matrixcolor=TintMatrix(u"#ffeec2") * SaturationMatrix(0.0))

    # ---- 反转与不透明 ----
    image d_s1_v_mood_invert:
        "d_s1_colorbar"
        matrixcolor InvertMatrix(0.0)
        linear 2.0 matrixcolor InvertMatrix(1.0)

    # 混合探针：同一条 ATL 里让 matrixcolor 和 pos 一起 linear。
    # 判读：截图里位置动了而颜色没反 => 实时 ATL 时间在走，只有 matrixcolor 不吃；
    #       位置也没动 => 这条 ATL 的实时时间根本没推进。
    image d_s1_v_matmix:
        "d_s1_colorbar"
        xysize (1280, 720)
        pos (0, 0)
        matrixcolor InvertMatrix(0.0)
        linear 2.0 matrixcolor InvertMatrix(1.0) pos (300, 0)

    # 走 transform + at 的常见写法（属性式 StaticDisplayable 套 ATL transform）
    image d_s1_v_matat = Transform(u"d_s1_colorbar", xysize=(1280, 720))

    transform d_s1_t_matinv:
        matrixcolor InvertMatrix(0.0)
        linear 2.0 matrixcolor InvertMatrix(1.0)

    # 驱动实验用：一个每帧必动位置的小贴图（强制整屏重绘）
    image d_s1_ticker:
        Text(u"T", size=48, color="#ff3b3b")
        pos (0, 40)
        anchor (0, 0)
        linear 1.0 pos (1200, 40)
        repeat

    # 驱动实验用：同一条 ATL 里带一个每帧必变的 alpha（自带重绘）
    image d_s1_v_mat_self:
        "d_s1_colorbar"
        matrixcolor InvertMatrix(0.0)
        alpha 1.0
        linear 2.0 matrixcolor InvertMatrix(1.0) alpha 0.985

    image d_s1_v_mood_opacity:
        "d_s1_colorbar"
        matrixcolor OpacityMatrix(1.0)
        linear 2.0 matrixcolor OpacityMatrix(0.15)

    image d_s1_v_mood_colorize:
        "d_s1_colorbar"
        matrixcolor SaturationMatrix(0.0)
        matrixcolor ColorizeMatrix(u"#123", u"#fd6")

    # ---- 循环视频背景（文件不存在时 Movie 也不会报错，只是不出画面）----
    image d_s1_movie = Movie(play=u"d_s1_media/d_s1_test.webm", loop=True, size=(1280, 720))
    image d_s1_movie_nosize = Movie(play=u"d_s1_media/d_s1_test.webm")
    image d_s1_movie_noloop = Movie(play=u"d_s1_media/d_s1_test.webm", loop=False, size=(1280, 720))


# =====================================================================
# 探针 label
# =====================================================================

# ---- 选题 8：Particles ----
label d_s1_s_particles:
    $ d_s1_hud(u"Particles(自定义 factory)：星点生灭 + 雨丝循环")
    scene d_s1_bg_black
    show expression Particles(d_s1_StarField()) as d_s1_pt
    $ renpy.pause(1.2)
    $ d_s1_shot(u"particles_star_1s")
    $ d_s1_grid_report(u"particles_star")
    $ renpy.pause(2.0)
    $ d_s1_shot(u"particles_star_3s")
    $ d_s1_grid_report(u"particles_star_b")
    hide d_s1_pt
    show expression Particles(d_s1_Rain(200)) as d_s1_pt
    $ renpy.pause(0.8)
    $ d_s1_shot(u"particles_rain_0")
    $ renpy.pause(0.6)
    $ d_s1_shot(u"particles_rain_1")
    $ renpy.pause(0.6)
    $ d_s1_shot(u"particles_rain_2")
    $ d_s1_grid_report(u"particles_rain200")
    $ d_s1_tex(u"particles_rain200")
    $ d_s1_try(u"particles_missing_factory", lambda: Particles())
    $ d_s1_try(u"particles_animation_kw", lambda: Particles(d_s1_StarField(), animation=True))
    lab_sys "d_s1 Particles 已拍"
    return

# ---- 选题 8：SnowBlossom ----
label d_s1_s_snow:
    $ d_s1_hud(u"SnowBlossom：count / fast / horizontal / distribution 对照")
    scene d_s1_bg_black
    show expression SnowBlossom(d_s1_dot(u"#ffffff", 22), count=90) as d_s1_sn
    $ renpy.pause(1.5)
    $ d_s1_shot(u"snow_default_c90")
    $ d_s1_grid_report(u"snow_default")
    hide d_s1_sn
    show expression SnowBlossom(d_s1_dot(u"#ffffff", 22), count=90, fast=True) as d_s1_sn
    $ renpy.pause(0.4)
    $ d_s1_shot(u"snow_fast")
    hide d_s1_sn
    show expression SnowBlossom(d_s1_box(u"#9fdcff", 4, 30), count=140,
                                xspeed=(60, 120), yspeed=(300, 520), border=80) as d_s1_sn
    $ renpy.pause(1.0)
    $ d_s1_shot(u"snow_rain")
    hide d_s1_sn
    show expression SnowBlossom(d_s1_dot(u"#ffd28f", 26), count=70, horizontal=True,
                                xspeed=(40, 90), yspeed=(-10, 10)) as d_s1_sn
    $ renpy.pause(1.0)
    $ d_s1_shot(u"snow_horizontal")
    hide d_s1_sn
    show expression SnowBlossom(d_s1_dot(u"#8fd3ff", 22), count=120, distribution=u"gaussian") as d_s1_sn
    $ renpy.pause(1.2)
    $ d_s1_shot(u"snow_gaussian")
    hide d_s1_sn
    show expression SnowBlossom(d_s1_dot(u"#ff5a2a", 22), count=120, distribution=u"arcsine") as d_s1_sn
    $ renpy.pause(1.2)
    $ d_s1_shot(u"snow_arcsine")
    $ d_s1_try(u"snow_bad_distribution", lambda: SnowBlossom(d_s1_dot(u"#fff", 20), distribution=u"no_such"))
    $ d_s1_grid_report(u"snow_arcsine")
    lab_sys "d_s1 SnowBlossom 已拍"
    return

# ---- 选题 8：SpriteManager + 精灵/变换性能对照 ----
label d_s1_s_sm_perf:
    $ d_s1_hud(u"SpriteManager 260 粒子跟随鼠标排斥 + 200 精灵 vs 200 变换")
    scene d_s1_bg_black
    $ d_s1_sm_build(260)
    show expression d_s1_sm_box[u"sm"] as d_s1_sm
    $ renpy.pause(1.0)
    $ d_s1_shot(u"sm_repulsor_0")
    $ renpy.pause(0.8)
    $ d_s1_shot(u"sm_repulsor_1")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"sm_repulsor_2")
    $ d_s1_log(u"SMEV|event_count={!r}|poll_count={!r}|mouse={!r}".format(
        d_s1_sm_box.get(u"ev", 0), d_s1_sm_box.get(u"poll", 0), renpy.get_mouse_pos()))
    $ d_s1_grid_report(u"sm_repulsor260")
    $ d_s1_tex(u"sm_repulsor260")
    hide d_s1_sm
    $ d_s1_log(u"PERFNOTE|caseA=200xTransform(function) caseB=200xSprite 同一 child")
    scene d_s1_bg_black
    show expression d_s1_xform_grid(200) as d_s1_perf
    $ renpy.pause(1.2)
    $ d_s1_fps(u"warm_xform")
    $ renpy.pause(1.5)
    $ d_s1_grid_report(u"grid_xform200")
    $ d_s1_shot(u"grid_xform200")
    $ d_s1_tex(u"grid_xform200")
    hide d_s1_perf
    scene d_s1_bg_black
    show expression d_s1_sm_grid(200) as d_s1_perf
    $ renpy.pause(1.2)
    $ d_s1_fps(u"warm_sprite")
    $ renpy.pause(1.5)
    $ d_s1_grid_report(u"grid_sprite200")
    $ d_s1_shot(u"grid_sprite200")
    $ d_s1_tex(u"grid_sprite200")
    lab_sys "d_s1 SpriteManager/性能对照已拍"
    return

# ---- 选题 8：config.gl_blend_func 与 blend / gl_* 属性 ----
label d_s1_s_blend:
    $ d_s1_hud(u"blend 属性 x config.gl_blend_func 五档 + 自定义档")
    $ d_s1_blend_setup()
    $ d_s1_prop(u"blend_family", [u"blend", u"gl_blend_func", u"gl_mipmap", u"gl_anisotropic",
                                  u"gl_depth", u"gl_pixel_perfect", u"gl_color_mask",
                                  u"gl_cull_face", u"gl_drawable_resolution"])
    $ d_s1_cfg(u"blend_env", [u"gl2", u"renderer", u"gl_blend_func"])
    scene d_s1_bg_mid
    show expression d_s1_blend_layer() as d_s1_bl
    $ renpy.pause(0.5)
    $ d_s1_shot(u"blend_none")
    hide d_s1_bl
    show expression d_s1_blend_layer(mode=u"normal") as d_s1_bl
    $ renpy.pause(0.5)
    $ d_s1_shot(u"blend_normal")
    hide d_s1_bl
    show expression d_s1_blend_layer(mode=u"add") as d_s1_bl
    $ renpy.pause(0.5)
    $ d_s1_shot(u"blend_add")
    hide d_s1_bl
    show expression d_s1_blend_layer(mode=u"multiply") as d_s1_bl
    $ renpy.pause(0.5)
    $ d_s1_shot(u"blend_multiply")
    hide d_s1_bl
    show expression d_s1_blend_layer(mode=u"min") as d_s1_bl
    $ renpy.pause(0.5)
    $ d_s1_shot(u"blend_min")
    hide d_s1_bl
    show expression d_s1_blend_layer(mode=u"max") as d_s1_bl
    $ renpy.pause(0.5)
    $ d_s1_shot(u"blend_max")
    hide d_s1_bl
    show expression d_s1_blend_layer(mode=u"d_s1_swap") as d_s1_bl
    $ renpy.pause(0.5)
    $ d_s1_shot(u"blend_custom_swap")
    hide d_s1_bl
    $ d_s1_try(u"blend_bogus_name", lambda: Transform(Solid(u"#fff"), blend=u"no_such_mode"))
    $ d_s1_fps(u"blend_family")
    lab_sys "d_s1 blend 已拍"
    return

# gl_blend_func= 单独一个 testcase：传档名字符串会引发引擎级绘制错
# ValueError: need more than 3 values to unpack（renpy/gl2/gl2shader.pyx:375
# Program.draw），且会连带把整个 testsuite run 掉崩（testast.py:1336 次生
# TypeError: 'NoneType' object is not subscriptable）→ 拆出去 + try/finally 清屏。
label d_s1_s_glblend:
    $ d_s1_hud(u"gl_blend_func= 要的是 6 元组，不是档名字符串")
    $ d_s1_glblend_probe()
    lab_sys "d_s1 gl_blend_func 已拍"
    return

init -750 python:
    def d_s1_glblend_one(kind, value, shot):
        """上一版 gl_blend_func 写法，自带清屏防传染。"""
        try:
            renpy.scene(u"master")
            renpy.show(u"d_s1_bg_mid")
            renpy.show(u"d_s1_bl", what=d_s1_blend_layer(glmode=value))
            renpy.pause(0.5)
            d_s1_shot(shot)
            d_s1_log(u"GLBLEND|{}|ok".format(kind))
        except Exception as e:
            d_s1_log(u"GLBLEND|{}|ERR|{}: {}".format(kind, type(e).__name__, str(e)[:300]))
        finally:
            try:
                renpy.scene(u"master")
                renpy.show(u"d_s1_bg_mid")
                renpy.pause(0.3)
            except Exception as e:
                d_s1_log(u"GLBLEND|{}|cleanup-ERR|{}".format(kind, str(e)[:200]))

    def d_s1_glblend_probe():
        # A) 传档名字符串：官方 doc/model.txt:492 明确写 “expected to be a
        #    six-component tuple”，引擎内部直接 6 个目标拆这个值 →
        #    'add' 只有 3 个字符，所以报 ValueError: need more than 3 values
        #    to unpack（数字 3 = 字符串长度，这就是铁证）。
        d_s1_glblend_one(u"str_name", u"add", u"glblendfunc_str")
        # B) 传 config.gl_blend_func 的 value（6 元组）：这才是正确写法。
        tpl = renpy.config.gl_blend_func.get(u"add")
        d_s1_log(u"GLBLEND|tuple={!r}".format(tpl))
        d_s1_glblend_one(u"tuple6", tpl, u"glblendfunc_tuple")
        # C) 与 blend= 同名档对拍，验证两者输出一致
        d_s1_log(u"GLBLEND|note|blend= 走名字查表(doc/model.txt:392)，gl_blend_func= 走元组")

# 真正上屏一次 bogus 档名，看是构造期报错还是渲染期静默降级。
# ⚠ 实测教训（第一轮）：渲染期才抛 KeyError，我的 except 虽然抓到了第一次
# （在 renpy.pause 里），但那个 displayable 还挂在 master 窗口上，下一条
# 语句 interaction 重绘时再抛一次、这次没人抓 ⇒ 整个 testsuite 被拖崩。
# 所以：① 单独一个 testcase 放最后独吞失败；② finally 里无条件清屏。
label d_s1_s_bogusblend:
    $ d_s1_hud(u"bogus blend 档名：构造期不校验，渲染期才炸")
    $ d_s1_show_bogus_probe()
    lab_sys "d_s1 bogus blend 探针已拍"
    return

init -750 python:
    def d_s1_show_bogus_probe():
        try:
            renpy.scene(u"master")
            renpy.show(u"d_s1_bg_mid")
            renpy.show(u"d_s1_bl", what=d_s1_blend_layer(mode=u"no_such_mode"))
            renpy.pause(0.5)
            d_s1_shot(u"blend_bogus_on_screen")
            d_s1_log(u"BOGUS|shown-ok")
        except Exception as e:
            d_s1_log(u"BOGUS|ERR|{}: {}".format(type(e).__name__, str(e)[:500]))
        finally:
            try:
                renpy.scene(u"master")
                renpy.show(u"d_s1_bg_mid")
                renpy.pause(0.3)
                d_s1_log(u"BOGUS|cleanup-ok")
            except Exception as e:
                d_s1_log(u"BOGUS|cleanup-ERR|{}".format(str(e)[:200]))

# ---- 选题 9：颜色矩阵工厂 ----
label d_s1_s_matrix:
    $ d_s1_hud(u"00matrixcolor 全家桶 + 跨类型不插值 + Sepia 等价式")
    scene d_s1_colorbar
    $ renpy.pause(0.4)
    $ d_s1_shot(u"matrix_raw")
    $ d_s1_fps(u"matrix_none_base")
    $ d_s1_tex(u"matrix_none_base")

    scene d_s1_v_mood_sat
    $ renpy.pause(1.5)
    $ d_s1_shot(u"mood_sat_half")
    $ renpy.pause(1.6)
    $ d_s1_shot(u"mood_sat_low")
    $ d_s1_fps(u"mood_sat")

    scene d_s1_v_mood_cross
    $ renpy.pause(0.15)
    $ d_s1_shot(u"cross_t015_early")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"cross_t115_mid")
    $ renpy.pause(2.2)
    $ d_s1_shot(u"cross_t335_end")

    scene d_s1_v_mood_hue
    $ renpy.pause(1.0)
    $ d_s1_shot(u"hue_t10")
    $ renpy.pause(2.0)
    $ d_s1_shot(u"hue_t30")
    $ renpy.pause(3.2)
    $ d_s1_shot(u"hue_t62_end")

    scene d_s1_v_mood_bright
    $ renpy.pause(1.0)
    $ d_s1_shot(u"bright_dark")
    $ renpy.pause(2.0)
    $ d_s1_shot(u"bright_up")

    scene d_s1_v_mood_spline
    $ renpy.pause(0.7)
    $ d_s1_shot(u"splinematrix_a")
    $ renpy.pause(0.8)
    $ d_s1_shot(u"splinematrix_b")
    $ renpy.pause(1.6)
    $ d_s1_shot(u"splinematrix_c")

    scene d_s1_v_mood_invert
    $ renpy.pause(1.0)
    $ d_s1_shot(u"invert_half")
    $ renpy.pause(1.2)
    $ d_s1_shot(u"invert_full")

    scene d_s1_v_mood_opacity
    $ renpy.pause(1.0)
    $ d_s1_shot(u"opacity_half")

    scene d_s1_v_mood_colorize
    $ renpy.pause(0.6)
    $ d_s1_shot(u"colorize_two_props")

    scene d_s1_bg_black
    show d_s1_v_sepia_a at d_s1_leftpos
    show d_s1_v_sepia_b at d_s1_rightpos
    $ renpy.pause(0.6)
    $ d_s1_shot(u"sepia_vs_manual")
    $ d_s1_try(u"sepia_eq_hash", lambda: d_s1_sepia_eq())
    $ d_s1_sig(u"SaturationMatrix", SaturationMatrix)
    $ d_s1_sig(u"TintMatrix", TintMatrix)
    $ d_s1_sig(u"BrightnessMatrix", BrightnessMatrix)
    $ d_s1_sig(u"ContrastMatrix", ContrastMatrix)
    $ d_s1_sig(u"HueMatrix", HueMatrix)
    $ d_s1_sig(u"ColorizeMatrix", ColorizeMatrix)
    $ d_s1_sig(u"SepiaMatrix", SepiaMatrix)
    $ d_s1_sig(u"SplineMatrix", SplineMatrix)
    $ d_s1_try(u"matrix_mul_chain", lambda: repr(TintMatrix(u"#f80") * SaturationMatrix(0.0) * BrightnessMatrix(-0.2))[:120])
    $ d_s1_fps(u"matrix_family_end")
    $ d_s1_tex(u"matrix_family_end")
    lab_sys "d_s1 颜色矩阵已拍"
    return

# ---- matrixcolor 失效定位（实测发现的异常，专门做的四路对照）----
# 现象：invert_full（InvertMatrix(1.0)）的截图与未加矩阵的 matrix_raw 逐像素差
#       最大只有 18/765（≈2%），也就是“反转根本没发生”；SaturationMatrix(0.10)
#       同样几乎无变化。但 blur=26 的截图是实打实糊掉的 ⇒ 不是抓屏丢 shader。
# 四路对照把锅定位到具体环节：
#   A 属性式 matrixcolor + 抓屏   B 属性式 matrixcolor + 离线 render_to_file
#   C ATL 式 matrixcolor + 抓屏    D ATL 式 matrixcolor + 离线 render_to_file
# 再加两个离线基线（同一条管线内比对，排除窗口缩放干扰）。
init -750 python:
    def d_s1_mat_probe():
        try:
            base = Transform(u"d_s1_colorbar", xysize=(1280, 720))
            renpy.render_to_file(base, u"d_s1_off_matbase.png", 1280, 720, st=0.0)
            inv = Transform(u"d_s1_colorbar", xysize=(1280, 720), matrixcolor=InvertMatrix(1.0))
            renpy.render_to_file(inv, u"d_s1_off_matprop.png", 1280, 720, st=0.0)
            renpy.scene(u"master")
            renpy.show(u"d_s1_bg_black")
            renpy.show(u"d_s1_mp", what=inv)
            renpy.pause(0.6)
            d_s1_shot(u"matprop_shot")
            renpy.hide(u"d_s1_mp")
            atl = renpy.easy.displayable(u"d_s1_v_mood_invert")
            renpy.show(u"d_s1_ma", what=atl)
            renpy.pause(3.2)
            d_s1_shot(u"matatl_shot")
            d_s1_log(u"MATPROBE|atl_type={!r}".format(type(atl).__name__))
            renpy.render_to_file(atl, u"d_s1_off_matatl_st0.png", 1280, 720, st=0.0)
            renpy.render_to_file(atl, u"d_s1_off_matatl_st3.png", 1280, 720, st=3.0)
            renpy.render_to_file(atl, u"d_s1_off_matatl_at3.png", 1280, 720, st=3.0, at=3.0)
            # 拆 st / at：看这条 ATL 的 matrixcolor 到底吃哪个时间
            renpy.render_to_file(atl, u"d_s1_off_st3at0.png", 1280, 720, st=3.0, at=0.0)
            renpy.render_to_file(atl, u"d_s1_off_st0at3.png", 1280, 720, st=0.0, at=3.0)
            d_s1_shot(u"matatl_shot_end")
            d_s1_log(u"MATPROBE|done")
        except Exception as e:
            d_s1_log(u"MATPROBE|ERR|{}: {}".format(type(e).__name__, str(e)[:400]))
        finally:
            try:
                renpy.scene(u"master")
                renpy.show(u"d_s1_bg_black")
                renpy.pause(0.3)
            except Exception:
                pass
        return

label d_s1_s_matrender:
    $ d_s1_hud(u"matrixcolor 四路对照：属性/ATL x 抓屏/离线渲")
    $ d_s1_mat_probe()
    lab_sys "d_s1 matrixcolor 定位探针已拍"
    return

# ---- 实时三种写法的最后对照（定位 matrixcolor 异常的第二刀）----
label d_s1_s_matlive:
    $ d_s1_hud(u"实时 matrixcolor：ATL图 / ATL+pos混 / transform+at")
    scene d_s1_colorbar
    $ renpy.pause(0.4)
    $ d_s1_shot(u"mlive_raw")
    scene d_s1_v_mood_invert
    $ renpy.pause(2.5)
    $ d_s1_shot(u"mlive_invert_t25")
    scene d_s1_v_matmix
    $ renpy.pause(2.5)
    $ d_s1_shot(u"mlive_mix_t25")
    scene d_s1_bg_black
    show d_s1_v_matat at d_s1_t_matinv
    $ renpy.pause(2.5)
    $ d_s1_shot(u"mlive_at_t25")
    lab_sys "d_s1 实时矩阵对照已拍"
    return

# ---- 驱动实验：用 function= 记录 ATL 真实 st，并测两种绕行写法 ----
init -749 python:
    def d_s1_mat_drive():
        try:
            renpy.scene(u"master")
            renpy.show(u"d_s1_bg_black")
            renpy.pause(0.3)

            pure = Transform(u"d_s1_v_mood_invert", function=d_s1_tick)

            # 控制组：纯 matrixcolor 的 ATL
            d_s1_tick_start(u"matdrive_pure")
            renpy.show(u"d_s1_md", what=pure)
            renpy.pause(2.5)
            d_s1_shot(u"md_pure_t25")
            d_s1_tick_stop()
            renpy.hide(u"d_s1_md")
            renpy.pause(0.2)

            # 绕行 A：另挂一个每帧动 pos 的贴图，强制整屏重绘
            d_s1_tick_start(u"matdrive_ticker")
            renpy.show(u"d_s1_md", what=pure)
            renpy.show(u"d_s1_ticker")
            renpy.pause(2.5)
            d_s1_shot(u"md_ticker_t25")
            d_s1_tick_stop()
            renpy.hide(u"d_s1_md")
            renpy.hide(u"d_s1_ticker")
            renpy.pause(0.2)

            # 绕行 B：同一条 ATL 里带一个每帧必变的 alpha
            d_s1_tick_start(u"matdrive_self")
            renpy.show(u"d_s1_md", what=Transform(u"d_s1_v_mat_self", function=d_s1_tick))
            renpy.pause(2.5)
            d_s1_shot(u"md_self_t25")
            d_s1_tick_stop()
            renpy.hide(u"d_s1_md")
            d_s1_log(u"MATDRIVE|done")
        except Exception as e:
            d_s1_log(u"MATDRIVE|ERR|{}: {}".format(type(e).__name__, str(e)[:400]))
        finally:
            try:
                d_s1_tick_stop()
            except Exception:
                pass
            try:
                renpy.scene(u"master")
                renpy.show(u"d_s1_bg_black")
                renpy.pause(0.3)
            except Exception:
                pass
        return

label d_s1_s_matdrive:
    $ d_s1_hud(u"matrixcolor 驱动实验：控制 / 外挂重绘 / 自带 alpha")
    $ d_s1_mat_drive()
    lab_sys "d_s1 矩阵驱动实验已拍"
    return

# ---- 选题 5：Movie 循环视频背景 ----
label d_s1_s_movie:
    $ d_s1_hud(u"Movie(loop=True, play=...) 循环视频背景（自备 ffmpeg 小样）")
    $ d_s1_sig(u"Movie", Movie)
    $ d_s1_log(u"MOVIE|loadable={!r}|gl2={!r}".format(
        renpy.loadable(u"d_s1_media/d_s1_test.webm"), renpy.config.gl2))
    $ d_s1_cfg(u"movie", [u"fadeout_video", u"movie_physical_size", u"video_scale",
                          u"single_movie_channel", u"auto_movie_channel", u"mute_all_movies"])
    if not renpy.loadable(u"d_s1_media/d_s1_test.webm"):
        lab_sys "d_s1 缺少自备测试视频，Movie 探针跳过"
        return
    scene d_s1_movie
    $ renpy.pause(0.5)
    $ d_s1_shot(u"movie_t00")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"movie_t01")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"movie_t02")
    $ renpy.pause(1.0)
    $ d_s1_shot(u"movie_t03")
    $ d_s1_fps(u"movie_loop_720p")
    $ d_s1_tex(u"movie_loop")
    $ d_s1_hash_state_reset()
    $ for _i in range(40): d_s1_hash(); renpy.pause(0.05)
    $ d_s1_hash_report(u"movie_advance_loop")
    scene d_s1_movie_nosize
    $ renpy.pause(0.6)
    $ d_s1_shot(u"movie_size_none")
    scene d_s1_movie_noloop
    $ renpy.pause(0.4)
    $ d_s1_shot(u"movie_noloop_t0")
    $ renpy.pause(1.5)
    $ d_s1_shot(u"movie_noloop_t15")
    $ renpy.pause(3.0)
    $ d_s1_shot(u"movie_noloop_t45")
    $ d_s1_fps(u"movie_end")
    lab_sys "d_s1 Movie 已拍"
    return

# ---- 选题 10：{w} / {p} ----
label d_s1_s_textpause:
    $ d_s1_hud(u"{w=} / {p=} / 裸 {w} 三种停顿与截图时机")
    scene d_s1_bg_black
    show screen d_s1_snap(0.4, u"txt_mid_A")
    $ d_s1_try(u"restart_interaction_txt1", renpy.restart_interaction)
    lab_sys "第一段甲{w=1.5}第二段乙{p=1.5}第三段丙"
    show screen d_s1_snap(0.4, u"txt_after_p")
    $ d_s1_try(u"restart_interaction_txt2", renpy.restart_interaction)
    lab_sys "上一句结束后另起一句 用于确认句号位置"
    show screen d_s1_snap(0.3, u"txt_bare_w")
    $ d_s1_try(u"restart_interaction_txt3", renpy.restart_interaction)
    lab_sys "裸大括号 w 前{w}裸大括号 w 后"
    $ d_s1_pref(u"pause", [u"text_cps", u"say_wait_timeout", u"transitions"])
    $ d_s1_cfg(u"pause", [u"text_cps", u"say_wait_timeout", u"say_all_text"])
    $ d_s1_log(u"PAUSEENV|less_pauses={!r}".format(d_s1_os.environ.get(u"RENPY_LESS_PAUSES", u"unset")))
    lab_sys "d_s1 文本停顿探针结束"
    return
