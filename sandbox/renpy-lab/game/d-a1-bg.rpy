# =====================================================================
# d-a1-bg.rpy —— D 路 A1 三件套之②：动效本体（静态大图 + 微动效）
#
# 任务书：2026-09-10「把 D 路调研出的成品 GUI 动态菜单做法在 8.5.3 沙盒里自己重写实现并跑通」
# 方法来源（只吸纳做法，代码全部从零写，未搬运任何一行）：
#   _分析/A--tofurocks四包动态背景实现拆解.md  做法 1/2/4/5/7/13
#   _分析/E--reddit-wiki两篇提炼.md            A11 / 坑 1-6
#
# 本文件只干一件事：把"能动起来的东西"造出来，不含任何菜单逻辑。
#   1) 零素材程序化图层：全部 Solid 拼出来，不读任何外部图片
#   2) 微动效 transform：漂移 / 呼吸 / 明暗脉动 / 星点闪烁，全是 ATL linear+repeat
#   3) 自写粒子工厂：引擎 Particles + 我自己的 create/predict/update 三件
#   4) 一张"纯静态图" d_a1_still：把上述各层按各自起始位相合成一张
#      ⇒ 开关关掉时屏幕上就是这一张图（三件套①的 else 分支）
#
# 任务书两条硬约束：不用视频、不用 shader —— 本文件一个都没用。
#
# 尺寸纪律：全部按 renpy.config.screen_width/height 现算，不写死 1920x1080。
#   共享沙盒没有 options.rpy ⇒ 虚拟分辨率默认 800x600（d_s1/d_s2 实测记录），
#   所以一切几何按 W/H 比例生成；换分辨率只要重跑 init 即可自适应。
#
# ⚠️ 本仓新采集的一条引擎事实（写码时差点踩死）：
#   display/position.py:182-198 compute_raw —— 位置值只认类型不认区间：
#     int / absolute  => 绝对像素
#     float           => 一律 relative * room（哪怕 512.7 也会被当成比例再乘一次）
#   所以绝对像素位置必须是 int，分数位置必须是 float，混了就飞到十万八千里。
#   下面所有 helper 都在入口强制 int()/float() 钉死类型。
# =====================================================================

init -100 python:

    import math as d_a1_math
    import random as d_a1_random

    # 本沙盒默认字体 DejaVuSans 不含 CJK（d_s2 截图实证：中文渲染成 □□□），
    # 所以画面上一律不依赖字形：圆盘/星点/雾带全用 Solid 逐条切出来。
    D_A1_W = int(renpy.config.screen_width)
    D_A1_H = int(renpy.config.screen_height)

    # -----------------------------------------------------------------
    # 颜色工具
    # -----------------------------------------------------------------
    def d_a1_h2(v):
        """0-255 -> 两位十六进制小写，越界钉住。"""
        return "%02x" % int(max(0, min(255, round(v))))

    def d_a1_mixc(c0, c1, t):
        """两个 (r,g,b) 按 t∈[0,1] 线性插值。"""
        return (c0[0] + (c1[0] - c0[0]) * t,
                c0[1] + (c1[1] - c0[1]) * t,
                c0[2] + (c1[2] - c0[2]) * t)

    def d_a1_rgba(c, a=None):
        """(r,g,b)[+a] -> '#rrggbb[aa]'。"""
        s = "#" + d_a1_h2(c[0]) + d_a1_h2(c[1]) + d_a1_h2(c[2])
        if a is not None:
            s += d_a1_h2(a * 255.0)
        return s

    def d_a1_ramp(stops, t, a=None):
        """多段色标渐变。stops = [(位置, (r,g,b)), ...]，位置升序。"""
        col = stops[0][1]
        if t <= stops[0][0]:
            col = stops[0][1]
        elif t >= stops[-1][0]:
            col = stops[-1][1]
        else:
            for i in range(1, len(stops)):
                p0, c0 = stops[i - 1]
                p1, c1 = stops[i]
                if t <= p1:
                    col = d_a1_mixc(c0, c1, (t - p0) / max(1e-6, p1 - p0))
                    break
        return d_a1_rgba(col, a)

    # 天空色标：天顶冷黑 -> 中段靛蓝 -> 地平线偏暖灰
    D_A1_SKY = [(0.00, (5, 8, 17)),
                (0.34, (13, 25, 48)),
                (0.62, (34, 54, 82)),
                (0.86, (72, 82, 100)),
                (1.00, (104, 96, 104))]

    # -----------------------------------------------------------------
    # 摆件套件
    #   子件一律"xpos/ypos 用 float 比例（相对父层左上角）+ xsize/ysize 用 int 像素"，
    #   绝不碰 xalign/xanchor：align 族与 pos 族互斥（atl.py:1045 incompatible_props），
    #   而本工程 config.check_conflicting_properties=True（00shared.rpy:26）会当场炸。
    #   漂移用的 xalign 只出现在 ATL transform 里、作用在"整层"上，与子件不冲突。
    # -----------------------------------------------------------------
    def d_a1_layer(fw=1.0, fh=1.0):
        """开一张宽 fw*W、高 fh*H 的空画布。"""
        return Fixed(xsize=int(round(D_A1_W * fw)), ysize=int(round(D_A1_H * fh)))

    def d_a1_rect(box, color, fx, fy, w, h):
        """往 box 里放一个矩形。fx/fy 是父层比例（float），w/h 是像素（int）。"""
        box.add(Solid(color, xsize=int(max(1, round(w))), ysize=int(max(1, round(h))),
                      xpos=float(fx), ypos=float(fy)))
        return box

    def d_a1_disc(box, color, cx, cy, radius, rows=34):
        """程序化圆盘：按圆方程逐行切水平条，每行一个 Solid。
        用它顶替一切"圆形素材"（零素材纪律）——月亮、月晕、雾团都出自这一个函数。
        (cx, cy) 是父层比例坐标；rows 固定 => 半径再大也只有 rows 个子件，成本可控。"""
        dia = max(2, int(round(2 * radius)))
        px = int(round(cx * D_A1_W - radius))
        py = int(round(cy * D_A1_H - radius))
        disc = Fixed(xsize=dia, ysize=dia, xpos=px, ypos=py)
        step = float(dia) / rows
        thick = int(d_a1_math.ceil(step)) + 1
        for i in range(rows):
            yc = -radius + (i + 0.5) * step
            half = d_a1_math.sqrt(max(0.0, radius * radius - yc * yc))
            w = int(max(1, round(2 * half)))
            disc.add(Solid(color, xsize=w, ysize=thick,
                           xpos=int(round((dia - w) / 2.0)), ypos=int(round(i * step))))
        box.add(disc)
        return disc

    # =================================================================
    # 底图（既是动效分支的底，也是"纯静态图"的主体）
    #   放的是"不会自己动"的部分：天空渐变、山脊剪影、水面与波光、月亮本体+月晕。
    # =================================================================
    def d_a1_mk_backplate():
        W, H = D_A1_W, D_A1_H
        box = d_a1_layer()
        rnd = d_a1_random.Random(20260910)

        # ---- 天空：24 条水平色带堆出竖向渐变 ----
        # 引擎 8.5.3 没有 LinearGradient / RadialGradient（对 SDK 全树 grep 零命中），
        # 渐变只能自己切带子；相邻带子故意多压 1px，防止整数取整露出接缝细线。
        sky_h = int(round(H * 0.70))
        bands = 24
        band_h = int(d_a1_math.ceil(float(sky_h) / bands))
        for i in range(bands):
            t = float(i) / (bands - 1)
            d_a1_rect(box, d_a1_ramp(D_A1_SKY, t), 0.0, float(i) / bands, W, band_h + 1)

        # ---- 地平线附近：三层山脊剪影，由远及近 progressive 变黑 ----
        d_a1_rect(box, "#101d30", 0.0, 0.575, W, int(H * 0.125))
        d_a1_rect(box, "#0b1526", 0.0, 0.615, W, int(H * 0.105))
        d_a1_rect(box, "#070e1b", 0.0, 0.655, W, int(H * 0.095))
        # 山脊上缘各压一条窄亮带，做出"厚度"而不是三段硬切
        d_a1_rect(box, "#1b2b44", 0.0, 0.575, W, 2)
        d_a1_rect(box, "#131f33", 0.0, 0.615, W, 2)

        # ---- 前景地面与水面 ----
        d_a1_rect(box, "#04070d", 0.0, 0.695, W, int(H * 0.305) + 1)
        d_a1_rect(box, "#0a1522", 0.0, 0.790, W, int(H * 0.210) + 1)
        # 水面波光：横向短亮条，越靠下越疏越暗
        for i in range(22):
            yy = 0.800 + 0.185 * (i / 21.0)
            ww = W * (0.05 + 0.30 * rnd.random())
            xx = rnd.random() * 0.92
            aa = 0.10 * (1.0 - i / 26.0)
            d_a1_rect(box, d_a1_rgba((150, 176, 208), aa), xx, yy, ww, 2)

        # ---- 月亮：本体 + 三层同心月晕（都在底图里 => 跟底图一起呼吸）----
        mx, my = 0.755, 0.150
        mr = max(6.0, H * 0.030)
        d_a1_disc(box, d_a1_rgba((178, 196, 226), 0.05), mx, my, mr * 4.2, rows=20)
        d_a1_disc(box, d_a1_rgba((178, 196, 226), 0.07), mx, my, mr * 3.2, rows=20)
        d_a1_disc(box, d_a1_rgba((196, 210, 234), 0.10), mx, my, mr * 2.2, rows=20)
        d_a1_disc(box, d_a1_rgba((226, 232, 240), 0.16), mx, my, mr * 1.5, rows=20)
        d_a1_disc(box, "#f2e8d4", mx, my, mr, rows=26)
        return box

    # =================================================================
    # 可动层
    # =================================================================
    def d_a1_mk_stars(fw, count, seed, amax, sz):
        """星点层：一层比屏幕略宽的 1~3px 小方块。"""
        W, H = D_A1_W, D_A1_H
        box = d_a1_layer(fw)
        rnd = d_a1_random.Random(seed)
        for _ in range(count):
            x = int(rnd.random() * fw * W)
            y = int(rnd.random() * 0.60 * H)
            a = amax * (0.35 + 0.65 * rnd.random())
            s = max(1, int(round(sz * (0.6 + 0.8 * rnd.random()))))
            box.add(Solid(d_a1_rgba((222, 232, 246), a), xsize=s, ysize=s, xpos=x, ypos=y))
        return box

    def d_a1_mk_haze(fw, count, seed, band_lo, band_hi, amax, thick):
        """雾带层：几条又扁又长的低透明度横带，贴着地平线上下铺开。
        ★ 必须比屏幕宽（fw>1），否则 xalign 0→1 的位移恒等于 0（论证见文件底部 transform 注释）。"""
        W, H = D_A1_W, D_A1_H
        box = d_a1_layer(fw)
        rnd = d_a1_random.Random(seed)
        lw = fw * W
        for i in range(count):
            fy = band_lo + (band_hi - band_lo) * (i / max(1, count - 1)) + 0.012 * rnd.random()
            y = int(fy * H)
            w = int(lw * (0.34 + 0.42 * rnd.random()))
            x = int(rnd.random() * max(1.0, lw - w))
            a = amax * (0.55 + 0.6 * rnd.random())
            h = max(2, int(thick * (0.7 + 0.9 * rnd.random())))
            box.add(Solid(d_a1_rgba((156, 180, 212), a), xsize=w, ysize=h, xpos=x, ypos=y))
            # 每条雾带下面再压一条更暗更窄的，做出厚薄过渡
            box.add(Solid(d_a1_rgba((92, 116, 150), a * 0.6),
                          xsize=int(w * 0.8), ysize=max(1, int(h * 0.7)),
                          xpos=x + int(w * 0.08), ypos=y + h))
        return box

    def d_a1_mk_glowband():
        """地平线暖斑：几条透明度递减的横带。只呼吸明暗、不位移。"""
        W, H = D_A1_W, D_A1_H
        box = d_a1_layer()
        n = 9
        for i in range(n):
            t = float(i) / (n - 1)
            a = 0.14 * (1.0 - abs(t - 0.55) * 1.5)
            if a <= 0.0:
                continue
            d_a1_rect(box, d_a1_rgba((126, 150, 188), a), 0.0, 0.520 + t * 0.150,
                      W, max(2, int(H * 0.022)))
        return box

    D_A1_BACKPLATE = d_a1_mk_backplate()
    D_A1_GLOWBAND = d_a1_mk_glowband()
    D_A1_STARS = d_a1_mk_stars(1.25, 150, 11, 0.55, 2.0)
    D_A1_STARS_HI = d_a1_mk_stars(1.18, 26, 23, 0.95, 3.0)
    D_A1_HAZE_FAR = d_a1_mk_haze(1.70, 6, 37, 0.455, 0.585, 0.055, 6)
    D_A1_HAZE_NEAR = d_a1_mk_haze(1.70, 5, 53, 0.585, 0.690, 0.070, 10)

    # ---- 纯静态图：把各层按"动效起始位相"合成一张 ----
    # 起始位相 = 各 transform 第一帧的取值（xalign 起点、alpha 起点 1.0），
    # 所以理论上"开关关掉"与"开关刚打开的那一帧"是同一张画。
    # 各层本身就是定好尺寸的 Fixed，默认落点就是 (0,0)，所以只有比屏幕宽、
    # 需要右对齐的那一层要额外包一个定位壳 —— 静止合成时它的起点位相
    # 就是 drift_far 的第一帧（xalign 1.0），两边必须一致，否则"关掉动效"与
    # "打开动效的第一帧"就不是同一张画，A/B 对照失去意义。
    #
    # ★★ 本仓第二次 lint 实测到的坑（原始 traceback 已存 _分析/F-- 报告）：
    #   store 里的 Position 不是 displayable。defaultstore.py:191 把它 curry 过：
    #     Position = renpy.curry.curry(renpy.display.layout.Position)
    #   而 curry.py:109-120 的 curry(fn) 返回的是 Partial(Partial, fn) —— 调一次
    #   只拿到"还差一次调用"的 partial。于是 Fixed.add 里 easy.py:143 直接抛：
    #     Exception: Not a displayable: <partial <class 'renpy.display.layout.Position'> ...>
    #   ⇒ 这里绕开 store 的那个名字，显式取 layout.py:338-348 的 non-curried 本体
    #     （它才是 Container 子类，能直接进 add），一次调用即得 displayable。
    d_a1_still_haze_far = renpy.display.layout.Position(D_A1_HAZE_FAR, xalign=1.0, yalign=0.0)

    D_A1_STILL = d_a1_layer()
    D_A1_STILL.add(D_A1_BACKPLATE)
    D_A1_STILL.add(D_A1_GLOWBAND)
    D_A1_STILL.add(D_A1_STARS)
    D_A1_STILL.add(D_A1_STARS_HI)
    D_A1_STILL.add(d_a1_still_haze_far)
    D_A1_STILL.add(D_A1_HAZE_NEAR)

    # =================================================================
    # 自写粒子工厂（做法 5）
    #   引擎只给 Particles/SpriteManager 这套"壳"，粒子怎么生、怎么死、怎么飘
    #   全在自己这三件：
    #     Factory.create(particles, st) -> [particle, ...]   生成（可返回空）
    #     Factory.predict()             -> [displayable,...] 预热渲染
    #     Particle.update(st)           -> (x, y, t, d) 或 None（None = 回收）
    #   ★ 精灵必须自带自然尺寸：particle.py:350 是
    #     render(cache.child_copy, width, height, ...) —— 用管理器的整屏尺寸去渲染
    #     每个 sprite child，拿 Solid 当精灵会一帧糊满全屏。这里用 ASCII 标点 Text。
    #   ★ 续帧（做法 4）：Particles.update_callback 末尾 return 0（particle.py:493），
    #     SpriteManager.render 据此 redraw(self, 0)（particle.py:319-323）——
    #     引擎自带容器自己负责逐帧续帧，我不写 renpy.redraw，也不该写。
    #   ★ 边界读 config.screen_*（做法 7），不写死。
    # =================================================================
    class D_A1_Mote(object):
        """一粒浮尘。坐标用绝对像素（float 内部积分，出图时取整）。"""

        def __init__(self, field, st, spread):
            W, H = field.W, field.H
            self.f = field
            self.last = st
            self.age = 0.0
            self.x = field.rnd.random() * W
            # spread=True：初始高度铺满全屏（开局即有货，避免开关一开画面先空一下）
            # spread=False：统一从画面下沿冒进来
            if spread:
                self.y = field.rnd.random() * H
            else:
                self.y = H * (1.0 + 0.06 * field.rnd.random())
            self.vx = (field.rnd.random() - 0.5) * field.drift
            self.vy = -field.rnd.uniform(field.vmin, field.vmax)
            self.amp = field.rnd.uniform(4.0, 18.0)
            self.freq = field.rnd.uniform(0.15, 0.55)
            self.phase = field.rnd.uniform(0.0, 6.28318)
            self.sprite = field.pick_sprite()

        def update(self, st):
            f = self.f
            lag = st - self.last
            if lag < 0.0:
                lag = 0.0
            self.last = st
            self.age += lag

            self.y += self.vy * lag
            self.x += (self.vx + self.amp * d_a1_math.sin(self.freq * self.age + self.phase)) * lag

            if self.y < -24.0:
                return None                      # 飘出上沿 => Particles 会 destroy 这个 sprite
            if self.x < -80.0 or self.x > f.W + 80.0:
                self.x = f.rnd.random() * f.W    # 横向飘远就重投，保持画面密度稳定

            return (int(round(self.x)), int(round(self.y)), 0, self.sprite)

    class D_A1_MoteField(object):
        """粒子工厂。刻意做成"无状态"：活体数由 Particles 自己维护的 particles
        列表长度决定，本对象只负责补齐差额 —— 这样 Particles._duplicate 换壳时
        不会出现计数错乱（换壳后 len(particles)==0，第一帧自动补满）。"""

        def __init__(self, count, seed, vmin, vmax, drift, glyphs, gsize, gamax):
            self.count = int(count)
            self.rnd = d_a1_random.Random(seed)
            self.vmin = float(vmin)
            self.vmax = float(vmax)
            self.drift = float(drift)
            self.glyphs = glyphs
            self.gsize = int(gsize)
            self.gamax = float(gamax)
            self.sprites = None
            self.sync_size()

        def sync_size(self):
            self.W = float(renpy.config.screen_width)
            self.H = float(renpy.config.screen_height)

        def ensure(self):
            if self.sprites is None:
                # 透明度按 5 档量化 + 字形轮换：种类少 => 引擎渲染缓存命中率高
                out = []
                for g in self.glyphs:
                    for i in range(5):
                        a = self.gamax * (0.25 + 0.75 * i / 4.0)
                        out.append(Text(g, size=self.gsize, color=d_a1_rgba((214, 228, 246), a)))
                self.sprites = out
            if self.W != renpy.config.screen_width or self.H != renpy.config.screen_height:
                self.sync_size()

        def pick_sprite(self):
            self.ensure()
            return self.sprites[int(self.rnd.random() * len(self.sprites))]

        def create(self, particles, st):
            self.ensure()
            need = self.count - len(particles)
            if need <= 0:
                return []
            spread = (st <= 0.0) or (len(particles) == 0)
            out = []
            for _ in range(need):
                out.append(D_A1_Mote(self, st, spread))
            return out

        def predict(self):
            self.ensure()
            return self.sprites

    D_A1_FIELD_A = D_A1_MoteField(34, 771, 9.0, 22.0, 6.0, ["*", "'"], 14, 0.55)
    D_A1_FIELD_B = D_A1_MoteField(20, 903, 4.0, 11.0, 9.0, [".", "*"], 22, 0.30)

    # 供设置页/自检屏显示的读数（init 期一次性赋值，之后再不改 => 不需要 default）
    d_a1_W = D_A1_W
    d_a1_H = D_A1_H
    d_a1_motes = D_A1_FIELD_A.count + D_A1_FIELD_B.count

    # 菜单屏上的字号/间距也一律由 H 推出来（同一套尺寸纪律，换分辨率不自责）
    d_a1_f_title = max(17, int(D_A1_H * 0.033))
    d_a1_f_body = max(12, int(D_A1_H * 0.024))
    d_a1_f_small = max(10, int(D_A1_H * 0.0185))
    # 画中画（把"关掉动效时那张纯静态图"缩到角上作对照）的缩放比
    d_a1_pip_zoom = 0.34

    def d_a1_layer_sizes():
        """把每层的实际渲染尺寸读出来，用来验证"漂移层确实比屏幕宽"。
        只在自检里调，不在 init 调（init 期还没有 interface，render 不可用）。"""
        rv = []
        for nm, d in [("still", D_A1_STILL), ("backplate", D_A1_BACKPLATE),
                      ("glowband", D_A1_GLOWBAND), ("stars", D_A1_STARS),
                      ("stars_hi", D_A1_STARS_HI),
                      ("haze_far", D_A1_HAZE_FAR), ("haze_near", D_A1_HAZE_NEAR)]:
            r = renpy.display.render.render(d, D_A1_W, D_A1_H, 0, 0)
            rv.append((nm, int(r.width), int(r.height)))
        return rv

# ---------------------------------------------------------------------
# 图像注册
#   刻意用 image 语句注册、screen 里用字符串引用，而不是 add <函数调用>：
#   sl2/sldisplayables.py:456 对 add 的 child 做 `if d._duplicatable: d._duplicate()`，
#   而 Particles._duplicatable=True（particle.py:440）—— 表达式每次 screen 重建
#   都会换一副新壳、活体列表清零。走图像名 + 只在 if/else 分支里引用，行为可控。
# ---------------------------------------------------------------------
image d_a1_still = D_A1_STILL
image d_a1_backplate = D_A1_BACKPLATE
image d_a1_glowband = D_A1_GLOWBAND
image d_a1_stars = D_A1_STARS
image d_a1_stars_hi = D_A1_STARS_HI
image d_a1_haze_far = D_A1_HAZE_FAR
image d_a1_haze_near = D_A1_HAZE_NEAR
image d_a1_motes_a = Particles(D_A1_FIELD_A)
image d_a1_motes_b = Particles(D_A1_FIELD_B)

# =====================================================================
# 微动效本体：六条 ATL transform
#
# ★★ 关于 xalign 位移量的推导（把 A-- 报告的"未证实项 1"钉死）：
#   display/transform.py:264-271  set_xalign(v) 同时写 xpos=v 与 xanchor=v，
#   于是落点 = xalign*available_w - xalign*child_w = xalign*(W - child_w)。
#   ⇒ 图层宽度 == 屏幕宽度时位移恒等于 0，参数在动、画面不动。
#   调研时看到有成品包把一条长周期的线性水平位移挂在一张与屏幕同宽的
#   覆盖层上，正落在这种"看不见位移"的状态里（只记结论，按授权铁律不复述
#   其代码，做法描述见 _分析/A-- 报告）。
#   我把两条漂移层做成 1.7 倍宽 => 满行程位移 0.7W，确凿可见，
#   并用截图逐帧像素差做了量化验证（数值见 _分析/F--动画菜单三件套实测.md）。
# ★ ATL 的 linear 必须给非零时长：零时长 + repeat 会撞上 atl.py 的内建防护直接崩
#   （本仓技巧卡 staging--ATL零时长repeat触发内建防护-有时长repeat安全）。
# ★ ATL / 引擎自带容器不需要自己 renpy.redraw 续帧
#   （minigame 技巧卡那条"有变化才重绘"不适用于它们），所以这里一个续帧都不写。
# =====================================================================

# 漂移：远/近两层反向、周期不同 => 伪视差，但没有视差引擎
transform d_a1_drift_far:
    xalign 1.0
    yalign 0.0
    block:
        linear 170.0 xalign 0.0
        linear 170.0 xalign 1.0
        repeat

transform d_a1_drift_near:
    xalign 0.0
    yalign 0.0
    block:
        linear 95.0 xalign 1.0
        linear 95.0 xalign 0.0
        repeat

# 星点最慢，只给"活着"的暗示
transform d_a1_drift_stars:
    xalign 0.0
    yalign 0.0
    block:
        linear 200.0 xalign 1.0
        linear 200.0 xalign 0.0
        repeat

# 呼吸：整张底图绕自身中心缓慢涨缩。zoom 全程 >= 1.0，
# 只会向内裁切、永远不露屏幕边缘的空黑（满屏图平移露边是常见翻车点）
transform d_a1_breathe:
    xalign 0.5
    yalign 0.5
    block:
        linear 13.0 zoom 1.035
        linear 13.0 zoom 1.0
        repeat

# 明暗脉动：地平线暖斑。起点 alpha=1.0，与静态图首帧对齐
transform d_a1_pulsate:
    alpha 1.0
    block:
        linear 9.0 alpha 0.45
        linear 9.0 alpha 1.0
        repeat

# 星点闪烁：只挑亮星那一层，避免整片天空一起闪显得廉价
transform d_a1_twinkle:
    alpha 1.0
    block:
        linear 6.5 alpha 0.35
        linear 6.5 alpha 1.0
        repeat
