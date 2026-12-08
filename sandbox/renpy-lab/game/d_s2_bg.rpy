# =====================================================================
# d_s2_bg.rpy —— 动态背景系统本体：时钟/时段、天气状态机、粒子三路线、
#                多层 ATL 背景、雾、光斑、动效开关、Web/移动降级判定
#
# 依赖的官方能力（写代码前逐条在 SDK 源码核过精确名 + 出处）：
#   Solid / Text / im.Data / Image / Transform        renpy/display/im.py, transform.py
#   xpan ypan alpha additive blur matrixcolor xsize ysize crop
#                                       renpy/display/transform.py:1352-1420 add_property 族
#   ATL: parallel / function / linear / repeat / 图像块  renpy/atl.py:2014 Function(trans,st,at)
#   SaturationMatrix / BrightnessMatrix / TintMatrix / SplineMatrix
#                                       renpy/common/00matrixcolor.rpy:151 / 239 / 188 / 54
#   Particles(factory, animation=False) renpy/display/particle.py:426（+ :408 NoRollback）
#   SpriteManager(update,event,predict,ignore_time,animation=True)
#                                       renpy/display/particle.py:192 ★不在 sprite.py
#   SnowBlossom(d,count,xspeed,yspeed,border,start,fast,horizontal,distribution,animation)
#                                       renpy/display/particle.py + docs/sprites.html
#   AlphaMask(child, mask)              renpy/display/im.py:2235
#   renpy.get_renderer_info()           renpy/exports/displayexports.py:1041（init 期 raise :1079）
#   renpy.variant(name)                 renpy/exports/platformexports.py:36；变体名表 renpy/main.py:159-251
#   renpy.get_on_battery()              renpy/exports/platformexports.py:152
#   config.after_load_callbacks         renpy/common/00start.rpy:57（调用点 :116）
#   _enter_menu() / config.menu_clear_layers
#                                       renpy/common/00gamemenu.rpy:72 / 80-96
#                                       ★进菜单会 movie_stop + take_screenshot + 清这些层
# 最低引擎版本：8.5.x（实测 8.5.3.26051504）。distribution / SnowBlossom(animation=)
#   / RendererInfo["models"] / get_on_battery 需 ≥8.2；matrixcolor 族需 ≥6.99.12。
# =====================================================================

# ---------------------------------------------------------------------
# 状态刻意分两类（这一条本身就是被实测的对象）：
#   default  → 进存档，读档自动恢复（开关、模式、天气、档位）
#   define 的 dict / renpy.session → 不进存档（装饰性状态、易碎 displayable 实例）
# ---------------------------------------------------------------------
default d_s2_clock_mode = u"system"
default d_s2_gametime = 5.0 * 3600.0
default d_s2_phase = 0
default d_s2_weather = u"clear"
default d_s2_route = u"particles"
default d_s2_tier = 9
default d_s2_ticks = 0

define d_s2_box = { }

init -900 python:

    # =================================================================
    # 0) ATL 时间线观测器：用 st 是否倒退来量化「切屏/重启交互会不会把动画打回 0」
    #    （这是「闪 / 残留」唯一可数值化的判据，比肉眼盯截图可靠）
    # =================================================================
    def d_s2_watch_f(label):
        def f(trans, st, at):
            e = d_s2_box.setdefault(u"w_" + label, [0, -1.0, 0, 0.0])
            e[0] += 1
            if st + 1e-6 < e[1]:
                e[2] += 1
                d_s2_log(u"WATCH|{}|RESET|from={:.3f}|to={:.3f}|resets={}|calls={}".format(
                    label, e[1], st, e[2], e[0]))
            e[1] = st
            if st > e[3]:
                e[3] = st
            return 0.0
        return f

    d_s2_wf_probe = d_s2_watch_f(u"probe")
    d_s2_wf_far = d_s2_watch_f(u"far")
    d_s2_wf_near = d_s2_watch_f(u"near")

    def d_s2_watch_report(tag=u""):
        out = []
        for k in sorted(d_s2_box.keys()):
            if k.startswith(u"w_"):
                e = d_s2_box[k]
                out.append(u"{}:calls={}|maxst={:.2f}|resets={}".format(k[2:], e[0], e[3], e[2]))
        d_s2_log(u"WREPORT|{}|{}".format(tag, u" ;; ".join(out)))
        return out

    def d_s2_watch_reset():
        for k in list(d_s2_box.keys()):
            if k.startswith(u"w_"):
                del d_s2_box[k]

    # =================================================================
    # 1) 时段表：6 段昼夜；段间漂移用「同类型 *Matrix 插值 + python 侧混色」，不上 GLSL
    #    每段 = (名, 天光色, 光斑色, 饱和, 亮度, 该段允许的天气)
    # =================================================================
    D_S2_PHASES = [
        (u"night",   u"#070b16", u"#9fb6e0", 0.45, 0.42, (u"clear", u"snow", u"fog")),
        (u"dawn",    u"#33284a", u"#ffb27a", 0.72, 0.66, (u"clear", u"rain", u"fog")),
        (u"morning", u"#3f6fa8", u"#ffe6b0", 1.00, 1.00, (u"clear", u"rain")),
        (u"noon",    u"#5d9ad8", u"#fff4d8", 1.06, 1.12, (u"clear", u"rain", u"fog")),
        (u"dusk",    u"#6a3a58", u"#ff9a4d", 0.94, 0.82, (u"clear", u"snow", u"rain")),
        (u"evening", u"#141c33", u"#a8b8e8", 0.66, 0.60, (u"clear", u"snow", u"fog")),
    ]
    D_S2_WEATHERS = (u"clear", u"rain", u"snow", u"fog")
    D_S2_MARKOV = {
        u"clear": (0.58, 0.22, 0.12, 0.08),
        u"rain":  (0.30, 0.40, 0.08, 0.22),
        u"snow":  (0.34, 0.10, 0.40, 0.16),
        u"fog":   (0.44, 0.18, 0.14, 0.24),
    }
    D_S2_ROUTES = (u"particles", u"spritmgr", u"snowblossom")

    def d_s2_mix(c1, c2, k):
        """两个 #rrggbb 线性混色：观感连续的最便宜做法（比矩阵插值还便宜，0 次 GPU 矩阵）。"""
        a = d_s2_rgb(c1)
        b = d_s2_rgb(c2)
        return u"#%02x%02x%02x" % (
            int(a[0] + (b[0] - a[0]) * k),
            int(a[1] + (b[1] - a[1]) * k),
            int(a[2] + (b[2] - a[2]) * k))

    def d_s2_secs():
        if renpy.store.d_s2_clock_mode == u"system":
            lt = d_s2_time.localtime()
            return float(lt.tm_hour * 3600 + lt.tm_min * 60 + lt.tm_sec)
        return float(renpy.store.d_s2_gametime) % 86400.0

    def d_s2_phase_at(secs):
        """86400 秒 6 等分（每段 4 小时）：0=0-4 夜 1=4-8 晓 2=8-12 晨 3=12-16 午 4=16-20 昏 5=20-24 晚"""
        return int((secs % 86400.0) // 14400.0) % 6

    def d_s2_blend():
        """→ (本段, 下段, 段内进度 k)；段内后 60% 起交叉，所以任何时刻都在连续漂移。"""
        s = d_s2_secs() % 86400.0
        i = int(s // 14400.0) % 6
        f = (s % 14400.0) / 14400.0
        return i, (i + 1) % 6, max(0.0, min(1.0, (f - 0.4) / 0.6))

    def d_s2_sky_hex():
        i, j, k = d_s2_blend()
        return d_s2_mix(D_S2_PHASES[i][1], D_S2_PHASES[j][1], k)

    def d_s2_glow_hex():
        i, j, k = d_s2_blend()
        return d_s2_mix(D_S2_PHASES[i][2], D_S2_PHASES[j][2], k)

    def d_s2_sat_v():
        i, j, k = d_s2_blend()
        return D_S2_PHASES[i][3] + (D_S2_PHASES[j][3] - D_S2_PHASES[i][3]) * k

    def d_s2_bri_v():
        i, j, k = d_s2_blend()
        return D_S2_PHASES[i][4] + (D_S2_PHASES[j][4] - D_S2_PHASES[i][4]) * k

    def d_s2_mc_sat():
        """★ 同类型 *Matrix 才会被 ATL 插值（renpy/atl.py:160 只对 Matrix 实例 snap；
        _BaseMatrix 走 :177 callable 分支 → 逐帧调用 self(other, done) 做真插值）。"""
        return SaturationMatrix(d_s2_sat_v())

    def d_s2_mc_bri():
        return BrightnessMatrix(d_s2_bri_v())

    def d_s2_phase_name():
        return D_S2_PHASES[d_s2_phase_at(d_s2_secs())][0]

    # =================================================================
    # 2) 动效总开关 + Web/移动/低配降级
    #    ★ get_renderer_info 在 init 期会 raise（displayexports.py:1079）→ 惰性求值并缓存
    #    ★ 文档写键 "model" 单数、实现用 "models"（core.py:263-271 / :1241）→ 一律 .get()
    # =================================================================
    def d_s2_motion_pref():
        return bool(getattr(renpy.store.persistent, u"d_s2_motion", True))

    def d_s2_hw_tier(cached=True):
        # 伪造平台天花板：Web/移动分支在这台机器上跑不到，用 d_s2_box 注一个档名进来
        # 才能把「降级后的观感 + 降级后的帧率」真的量出来（P10 用，跑完 pop 掉）
        f = d_s2_box.get(u"hw_tier_forced")
        if f:
            return {u"web": 1, u"small": 3, u"none": 9}.get(f, 9)
        if cached and u"hw_tier" in d_s2_box:
            return d_s2_box[u"hw_tier"]
        t = 9
        try:
            if renpy.variant(u"web"):
                t = 1
            elif renpy.variant(u"small") or renpy.variant(u"mobile") or renpy.variant(u"tv"):
                t = 3
        except Exception as e:
            d_s2_log(u"TIER|variant_exc={!r}".format(e))
        try:
            info = renpy.get_renderer_info()
            if not info.get(u"additive", False):
                t = min(t, 4)
            if not info.get(u"models", False):
                t = min(t, 5)
            d_s2_log(u"TIER|renderer={}|models={!r}|additive={!r}|cap={}".format(
                info.get(u"renderer"), info.get(u"models"), info.get(u"additive"), t))
        except Exception as e:
            d_s2_log(u"TIER|rinfo_exc={!r}".format(e))
        try:
            if renpy.get_on_battery():
                t = min(t, 2)
                d_s2_log(u"TIER|on_battery->2")
        except Exception as e:
            d_s2_log(u"TIER|battery_exc={!r}".format(e))
        d_s2_box[u"hw_tier"] = t
        return t

    def d_s2_forced_tier(which):
        """设定伪造档位并立刻返回生效后的硬顶（顺带清缓存，模拟换设备）。"""
        d_s2_box[u"hw_tier_forced"] = which
        d_s2_box.pop(u"hw_tier", None)
        t = d_s2_hw_tier()
        d_s2_log(u"FORCEDTIER|{}->{}|effective={}".format(which, t, d_s2_effective_tier()))
        return t

    def d_s2_effective_tier():
        return min(int(renpy.store.d_s2_tier), d_s2_hw_tier())

    def d_s2_motion_on():
        """总闸门：偏好开关 ∧ 平台天花板。关掉后整套退化为静态分层（无障碍/低配同一开关）。"""
        return d_s2_motion_pref() and d_s2_effective_tier() >= 2

    def d_s2_layer(kind):
        """档位语义：0 空 1 只底色 2 +视差 3 +星点微动 4 +光斑 5 +雾 6 +天气粒子。"""
        return d_s2_effective_tier() >= kind

    # =================================================================
    # 3) 天气状态机（由 screen 的 timer 驱动；不用 periodic_callback 以免污染回滚链）
    # =================================================================
    def d_s2_rng():
        return d_s2_box.setdefault(u"rnd", d_s2_rand.Random(20260910))

    def d_s2_roll_weather():
        w = D_S2_MARKOV[renpy.store.d_s2_weather]
        tot = 0.0
        acc = []
        for x in w:
            tot += x
            acc.append(tot)
        p = d_s2_rng().random() * tot
        nxt = D_S2_WEATHERS[-1]
        for idx, a in enumerate(acc):
            if p <= a:
                nxt = D_S2_WEATHERS[idx]
                break
        allowed = D_S2_PHASES[d_s2_phase_at(d_s2_secs())][5]
        if nxt not in allowed:
            nxt = allowed[0]
        return nxt

    def d_s2_tick(dt=8.0):
        """返回 True = 状态变了（调用方负责 restart_interaction）。"""
        renpy.store.d_s2_ticks = int(renpy.store.d_s2_ticks) + 1
        if renpy.store.d_s2_clock_mode == u"game":
            renpy.store.d_s2_gametime = (float(renpy.store.d_s2_gametime) + dt * 3600.0) % 86400.0
        changed = False
        old = int(renpy.store.d_s2_phase)
        new = d_s2_phase_at(d_s2_secs())
        if new != old:
            renpy.store.d_s2_phase = new
            d_s2_log(u"PHASE|{}->{}|secs={:.0f}|name={}".format(
                old, new, d_s2_secs(), D_S2_PHASES[new][0]))
            changed = True
        if d_s2_rng().random() < 0.45:
            nxt = d_s2_roll_weather()
            if nxt != renpy.store.d_s2_weather:
                d_s2_log(u"WEATHER|{}->{}|phase={}".format(
                    renpy.store.d_s2_weather, nxt, D_S2_PHASES[new][0]))
                renpy.store.d_s2_weather = nxt
                d_s2_drop_weather_disp()
                changed = True
        return changed

    def d_s2_set(**kw):
        """统一改状态：全部走 store 属性赋值 ⇒ default 变量 ⇒ 进存档 ⇒ 读档能恢复。"""
        for k in sorted(kw.keys()):
            setattr(renpy.store, u"d_s2_" + k, kw[k])
        if u"tier" in kw:
            d_s2_box.pop(u"hw_tier", None)
        d_s2_drop_weather_disp()
        return None

    # =================================================================
    # 4) 天气三路线：Particles / SpriteManager / SnowBlossom（同观感参数，便于横向比 fps）
    # =================================================================
    class D_s2_Line(object):
        """一帧雨丝：位置是 (st-born) 的解析式，不做累积积分 ⇒ 重复渲染不会走样。"""

        def __init__(self, born, x, vx, vy, d, w, h):
            self.born = born
            self.x = x
            self.vx = vx
            self.vy = vy
            self.d = d
            self.w = w
            self.h = h

        def update(self, st):
            t = st - self.born
            if t < 0.0:
                return (self.x, -60.0, 0, self.d)
            y = -40.0 + self.vy * t
            if y > self.h + 50:
                return None
            return (self.x + self.vx * t, y, 0, self.d)

    class D_s2_Flake(object):
        def __init__(self, born, x, vx, vy, r, d, w, h):
            self.born = born
            self.x = x
            self.vx = vx
            self.vy = vy
            self.r = r
            self.d = d
            self.w = w
            self.h = h

        def update(self, st):
            t = st - self.born
            if t < 0.0:
                return (self.x, -40.0, 0, self.d)
            y = -30.0 + self.vy * t
            if y > self.h + 40:
                return None
            return (self.x + self.vx * t + 26.0 * d_s2_math.sin(t * self.r), y, 0, self.d)

    class D_s2_Field(object):
        """Particles 的 factory。注意 update_callback 每帧都调 create(particles, st)，
        所以只补差额；返回 [] 是最便宜的路径（particle.py:445-493）。"""

        def __init__(self, n=140, kind=u"rain", seed=7):
            self.n = n
            self.kind = kind
            self.rnd = d_s2_rand.Random(seed)
            self.w = float(renpy.config.screen_width)
            self.h = float(renpy.config.screen_height)
            self.d = renpy.displayable(u"d_s2_rain" if kind == u"rain" else u"d_s2_flake")

        def create(self, particles, st):
            need = self.n - len(particles)
            if need <= 0:
                return []
            rv = []
            r = self.rnd
            for _i in range(need):
                if self.kind == u"rain":
                    rv.append(D_s2_Line(st - r.uniform(0.0, 1.1), r.uniform(-40.0, self.w + 40.0),
                                        r.uniform(60.0, 110.0), r.uniform(760.0, 1120.0),
                                        self.d, self.w, self.h))
                else:
                    rv.append(D_s2_Flake(st - r.uniform(0.0, 6.0), r.uniform(-20.0, self.w + 20.0),
                                         r.uniform(-26.0, 26.0), r.uniform(70.0, 150.0),
                                         r.uniform(0.6, 2.2), self.d, self.w, self.h))
            return rv

        def predict(self):
            return [self.d]

    def d_s2_sm_update(st):
        """SpriteManager 路线：自己维护池（官方 repulsor 例同构：闭包 + 全局表）。"""
        w = d_s2_box.get(u"w") or float(renpy.config.screen_width)
        h = d_s2_box.get(u"h") or float(renpy.config.screen_height)
        sps = d_s2_box.get(u"sprites") or []
        vel = d_s2_box.get(u"vel") or []
        r = d_s2_box.setdefault(u"sm_rnd", d_s2_rand.Random(31337))
        i = 0
        for s in sps:
            if i < len(vel):
                vx, vy = vel[i]
                s.y = s.y + vy * 0.016
                s.x = s.x + vx * 0.016
                if s.y > h + 40:
                    s.y = -40.0
                    s.x = r.uniform(-20.0, w + 20.0)
                if s.x > w + 60:
                    s.x = -60.0
                elif s.x < -60:
                    s.x = w + 60.0
            i += 1
        if not d_s2_box.get(u"smprobed"):
            d_s2_box[u"smprobed"] = True
            d_s2_log(u"SMPROBE|n={}|st={:.2f}|sm_id={}|self_via_box={}".format(
                len(sps), st, id(d_s2_box.get(u"sm")), True))
        return 0.0

    def d_s2_sm_build(n, kind):
        child = renpy.displayable(u"d_s2_rain" if kind == u"rain" else u"d_s2_flake")
        sm = SpriteManager(update=d_s2_sm_update, animation=True)
        d_s2_box[u"sm"] = sm
        d_s2_box[u"w"] = float(renpy.config.screen_width)
        d_s2_box[u"h"] = float(renpy.config.screen_height)
        r = d_s2_rand.Random(4)
        lst = []
        vel = []
        for _i in range(n):
            s = sm.create(child)
            s.x = r.uniform(-20.0, d_s2_box[u"w"])
            s.y = r.uniform(-d_s2_box[u"h"], d_s2_box[u"h"])
            if kind == u"rain":
                vel.append((r.uniform(60.0, 110.0), r.uniform(760.0, 1120.0)))
            else:
                vel.append((r.uniform(-26.0, 26.0), r.uniform(70.0, 150.0)))
            lst.append(s)
        d_s2_box[u"sprites"] = lst
        d_s2_box[u"vel"] = vel
        d_s2_box[u"smprobed"] = False
        d_s2_log(u"SMBUILD|n={}|kind={}|sm_id={}".format(n, kind, id(sm)))
        return sm

    def d_s2_weather_disp(kind):
        """按路线取（并缓存）天气 displayable。缓存是「不闪」的关键：
        每次交互都 new 一个 = 粒子时间线归零 = 视觉上瞬间清空。"""
        key = u"wdisp_" + kind
        route = renpy.store.d_s2_route
        n = int(d_s2_box.get(u"n_" + kind, 140 if kind == u"rain" else 110))
        ck = (route, n)
        if d_s2_box.get(key + u"_k") == ck:
            return d_s2_box[key]
        if route == u"particles":
            d = Particles(D_s2_Field(n=n, kind=kind), animation=True)
        elif route == u"spritmgr":
            d = d_s2_sm_build(n, kind)
        else:
            if kind == u"rain":
                d = SnowBlossom(u"d_s2_rain", count=n, xspeed=(60, 110),
                                yspeed=(760, 1120), border=60, start=1.2, fast=True)
            else:
                d = SnowBlossom(u"d_s2_flake", count=n, xspeed=(-26, 26),
                                yspeed=(70, 150), border=60, start=4.0,
                                distribution=u"gaussian")
        d_s2_box[key] = d
        d_s2_box[key + u"_k"] = ck
        d_s2_log(u"WDISP|{}|route={}|n={}|type={}".format(kind, route, n, type(d).__name__))
        return d

    def d_s2_drop_weather_disp():
        for k in list(d_s2_box.keys()):
            if k.startswith(u"wdisp_"):
                del d_s2_box[k]

    def d_s2_layer_img(which):
        """动效开 = 用 ATL 图像（自带平移/矩阵漂移）；关 = 同一张纹理钉死角度（保留层次与配色）。"""
        if d_s2_motion_on():
            return u"d_s2_" + which + u"_live"
        ang = {u"far": 24, u"near": 200, u"stars": 120, u"cloud": 300}.get(which, 0)
        if which == u"cloud":
            return Transform(u"d_s2_clouds", xalign=0.0, yalign=0.0, alpha=0.30,
                             ypan=float(ang), matrixcolor=BrightnessMatrix(0.85))
        if which == u"stars":
            return Transform(u"d_s2_stars", xalign=0.0, yalign=0.0, alpha=0.55,
                             xpan=float(ang))
        return Transform(u"d_s2_" + which, xalign=0.0, yalign=0.0, xpan=float(ang),
                         matrixcolor=BrightnessMatrix(0.8))


# =====================================================================
# 5) 多层 ATL 背景（每层一个 ATL 图像；层级由 screen 里的 add 顺序决定）
#    天光 Solid → 云带 ypan → 远景 xpan(慢) → 近景 xpan(快=视差) → 星点微动
#    → 光斑 additive → 天气 → 雾(blur+半透明) → 前景遮罩
#    ★ xpan 周期与 matrixcolor 周期刻意互质，避免出现可察觉的呼吸节拍
# =====================================================================

image d_s2_cloud_live:
    "d_s2_clouds"
    xalign 0.0
    yalign 0.0
    alpha 0.30
    parallel:
        ypan 0.0
        linear 200.0 ypan 360.0
        repeat
    parallel:
        matrixcolor SaturationMatrix(0.85)
        linear 20.0 matrixcolor SaturationMatrix(1.10)
        linear 20.0 matrixcolor SaturationMatrix(0.85)
        repeat

image d_s2_far_live:
    "d_s2_far"
    xalign 0.0
    yalign 0.0
    parallel:
        function d_s2_wf_far
        xpan 0.0
        linear 120.0 xpan 360.0
        repeat
    parallel:
        matrixcolor BrightnessMatrix(0.70)
        linear 24.0 matrixcolor BrightnessMatrix(1.05)
        linear 24.0 matrixcolor BrightnessMatrix(0.70)
        repeat

image d_s2_near_live:
    "d_s2_near"
    xalign 0.0
    yalign 0.0
    parallel:
        function d_s2_wf_near
        xpan 0.0
        linear 38.0 xpan 360.0
        repeat
    parallel:
        matrixcolor BrightnessMatrix(0.55)
        linear 17.0 matrixcolor BrightnessMatrix(0.95)
        linear 17.0 matrixcolor BrightnessMatrix(0.55)
        repeat

image d_s2_stars_live:
    "d_s2_stars"
    xalign 0.0
    yalign 0.0
    parallel:
        xpan 0.0
        linear 320.0 xpan 360.0
        repeat
    parallel:
        alpha 0.30
        linear 3.7 alpha 0.85
        linear 5.1 alpha 0.30
        repeat

# 光斑（暖/冷两团，additive + alpha 缓动 + 慢速横漂）
image d_s2_gloww_live:
    "d_s2_glow"
    xanchor 0.5
    yanchor 0.5
    xalign 0.72
    yalign 0.28
    additive 1.0
    parallel:
        alpha 0.10
        linear 9.0 alpha 0.42
        linear 13.0 alpha 0.10
        repeat
    parallel:
        xalign 0.72
        linear 47.0 xalign 0.28
        linear 47.0 xalign 0.72
        repeat

image d_s2_glowc_live:
    "d_s2_coolglow"
    xanchor 0.5
    yanchor 0.5
    xalign 0.20
    yalign 0.62
    additive 1.0
    parallel:
        alpha 0.06
        linear 11.0 alpha 0.28
        linear 7.0 alpha 0.06
        repeat
    parallel:
        xalign 0.20
        linear 61.0 xalign 0.78
        linear 61.0 xalign 0.20
        repeat

# 雾的「真糊」层：同一张远景再画一遍，但整层 blur。两处实测坑（都是当场踩到才改的）：
#   ① blur 是 float_only 属性（transform.py:1353 add_property("blur", float_or_none, None)，
#      文档 type 也是 None or float）→ 写 blur (9.0, 9.0) 会被 ATL 校验拒掉；
#   ② 官方语义「blurs by blur pixels, UP TO THE BORDER of the displayable」+「child is
#      flattened onto a transparent background」→ 边界必然露出一圈透明，所以雾层刻意
#      只画远景剪影（下方实心、上方本来就空），并叠一层 Solid 半透明白补糊感
#   ③ blur 的实现是 mip-map LOD bias（_shaders.rpym renpy.blur / u_renpy_blur_log2），
#      不是真高斯核 → 半径越大越吃 mipmap 层级，NPOT 图无 mipmap 时会有惊喜
image d_s2_farfog_live:
    "d_s2_far"
    xalign 0.0
    yalign 0.0
    blur 9.0
    alpha 0.55
    parallel:
        xpan 0.0
        linear 150.0 xpan 360.0
        repeat

# 前景遮罩（便宜路）：暗角纹理本身「中心透明、四角黑」，直接整幅叠上去即可，
# 不进 mesh、不上 shader → 这是本系统里最便宜的「前景遮罩」实现
image d_s2_cheapveil_live:
    "d_s2_vig"
    xsize 1.0
    ysize 1.0
    alpha 0.80
    parallel:
        linear 14.0 alpha 0.62
        linear 14.0 alpha 0.80
        repeat

# 前景遮罩（AlphaMask 路）：★ 显示able 版 AlphaMask 的「尺寸 = child 的尺寸」，
#   mask 只做 place 不做缩放（layout.py:2364-2375）→ 256x144 的小图必须自己
#   用 Transform(xsize=1.0, ysize=1.0) 顶满，否则只糊到左上角一块。
#   且 render() 里 rv.mesh = True + add_shader("renpy.mask") → 走 model 渲染，
#   低端/Web 上没有 models 就要退到上面那条便宜路。
# ★★ 实测坑（lint 拓出来的）：`Image("xxx")` 不是「取注册表里的图」！
#   它是 renpy.display.im.Image(im.Image)——一个按**文件名**加载的图像操纵器
#   （im.py:698-725 docstring: "This image manipulator loads an image from a file."）。
#   字符串→displayable 的正确规则在 easy.py:113-128：无 '.' 无 '#' → ImageReference（注册表），
#   带 '.' → im.Image（文件）。所以拿注册表图要么直接传裸字符串（会被
#   renpy.easy.displayable 转），要么显式 renpy.displayable("d_s2_vig")。
#   写 Image(u"d_s2_vig") 会在运行期找不到文件而崩。
image d_s2_veil_live:
    AlphaMask(Solid(u"#000000"), Transform(u"d_s2_vig", xsize=1.0, ysize=1.0))
    xsize 1.0
    ysize 1.0
    alpha 0.80
    parallel:
        linear 14.0 alpha 0.62
        linear 14.0 alpha 0.80
        repeat

# ---- 矩阵插值对照实验（纠偏用：同类型可插值 vs 跨类型瞬跳）----
image d_s2_stype_test:
    "d_s2_near"
    xalign 0.0
    yalign 0.0
    matrixcolor SaturationMatrix(0.20)
    linear 4.0 matrixcolor SaturationMatrix(1.30)
    linear 4.0 matrixcolor SaturationMatrix(0.20)
    repeat

image d_s2_xtype_test:
    "d_s2_near"
    xalign 0.0
    yalign 0.0
    matrixcolor SaturationMatrix(0.20)
    linear 4.0 matrixcolor BrightnessMatrix(1.60)
    linear 4.0 matrixcolor SaturationMatrix(0.20)
    repeat

# ---- 「每帧 function 回调 + 强制续帧」净代价靶（画面完全透明静止）----
image d_s2_watch_layer:
    Solid(u"#000000")
    xsize 1280
    ysize 720
    alpha 0.0
    function d_s2_wf_probe
