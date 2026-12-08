# =====================================================================
# d_s2_menu.rpy —— 动态主菜单背景：screen 侧装配 + 探针（实测驱动入口）
#
# 领地：D-s2。所有 label / screen / image / 函数 / 常量带 d_s2_ / D_S2_ 前缀；
#       只依赖 d_s2_core.rpy + d_s2_bg.rpy（删掉 d_s2_* 三个文件即彻底干净）。
#
# 本沙盒的两条既有限制（d-s1 已实测，这里沿用其结论）：
#   * 没有 gui.rpy / screens.rpy ⇒ 没有 screen main_menu ⇒ 00layout.rpy:124 的
#     has_screen("main_menu") 为 False ⇒ 主菜单走 classic 布局。所以「screen 版
#     主菜单」不能在本共享沙盒的 init 期定义（会翻转所有人的路由），本文件改用
#     官方「完全接管」钩子：label main_menu（00start.rpy:334-337）——并且是运行期
#     用 renpy.load_string 注入，进程一退就没了，不留痕。
#   * 没有 CJK 字体 ⇒ 屏内 Text 一律 ASCII（截图不豆腐块），日志里才用中文。
# =====================================================================

# 无障碍 / 低配总开关：存 persistent（跨周目、跨读档恒定），不存 default
default persistent.d_s2_motion = True

init -900 python:
    # ★ 自定义背景层必须在 init 期注册（实测：运行期 renpy.add_layer 只改 config.layers，
    #   当期 SceneLists 不重建 → 马上 show 到该层报 non-existent layer；层集合是在
    #   Context.start() 里由 renpy.display.scenelists.init_layers() 快照的）。
    #   menu_clear=False → 进菜单时不会被 _enter_menu() 清掉（这正是主菜单背景要的）。
    renpy.add_layer(u"d_s2_bglayer", below=u"master", menu_clear=False, sticky=False)

init -800 python:

    # =================================================================
    # A) 静态层（动效关掉后的样子）：懒建 + 缓存
    #    刻意保留「分层 + 视差定格角度 + 昼夜配色」，只砍掉时间相关的动——
    #    这就是「无障碍开关」和「低配降级」共用的那一份实现
    # =================================================================
    #   ★★ 实测坑：拿注册表图用裸字符串（会被 renpy.easy.displayable 转），
    #   不能用 Image(u"d_s2_far")——那是 im.Image，按文件名加载，运行期找不到文件。
    def d_s2_static(name):
        if name in d_s2_box:
            return d_s2_box[name]
        t = None
        if name == u"sky":
            t = None
        elif name == u"cloud":
            t = Transform(u"d_s2_clouds", xalign=0.0, yalign=0.0, alpha=0.30,
                          ypan=300.0, matrixcolor=BrightnessMatrix(0.85))
        elif name == u"far":
            t = Transform(u"d_s2_far", xalign=0.0, yalign=0.0, xpan=24.0,
                          matrixcolor=BrightnessMatrix(0.85))
        elif name == u"near":
            t = Transform(u"d_s2_near", xalign=0.0, yalign=0.0, xpan=200.0,
                          matrixcolor=BrightnessMatrix(0.62))
        elif name == u"stars":
            t = Transform(u"d_s2_stars", xalign=0.0, yalign=0.0, alpha=0.55, xpan=120.0)
        elif name == u"gloww":
            t = Transform(u"d_s2_glow", xanchor=0.5, yanchor=0.5, xalign=0.72,
                          yalign=0.28, alpha=0.30, additive=1.0)
        elif name == u"glowc":
            t = Transform(u"d_s2_coolglow", xanchor=0.5, yanchor=0.5, xalign=0.20,
                          yalign=0.62, alpha=0.20, additive=1.0)
        elif name == u"fog":
            t = Transform(u"d_s2_far", xalign=0.0, yalign=0.0, blur=6.0, alpha=0.55,
                          xpan=10.0)
        elif name == u"veil":
            t = Transform(AlphaMask(Solid(u"#000000"),
                                    Transform(u"d_s2_vig", xsize=1.0, ysize=1.0)),
                          xsize=1.0, ysize=1.0, alpha=0.72)
        elif name == u"cheapveil":
            t = Transform(u"d_s2_vig", xsize=1.0, ysize=1.0, alpha=0.72)
        if t is not None:
            d_s2_box[name] = t
        return t

    def d_s2_pick(live, name):
        """动效开 → 返回 ATL 图像名（字符串，会自己动）；关 → 返回缓存的静态 Transform。"""
        if d_s2_motion_on():
            return live
        return d_s2_static(name)

    # =================================================================
    # B) 状态机驱动 + 开关 + 读档恢复
    # =================================================================
    def d_s2_timer_tick(dt=8.0):
        """screen timer 的落点。测帧窗内 tick_on=False ⇒ 一律不动状态，保证读数干净。"""
        if not d_s2_box.get(u"tick_on", True):
            return None
        changed = d_s2_tick(dt)
        if changed:
            renpy.restart_interaction()
        return None

    def d_s2_set_motion(v):
        renpy.store.persistent.d_s2_motion = bool(v)
        d_s2_box.pop(u"hw_tier", None)
        d_s2_drop_weather_disp()
        d_s2_log(u"MOTION|set={}".format(bool(v)))
        renpy.save_persistent()
        renpy.restart_interaction()
        return None

    def d_s2_toggle_motion():
        d_s2_set_motion(not d_s2_motion_pref())
        return None

    def d_s2_cycle_route():
        r = list(D_S2_ROUTES)
        i = r.index(renpy.store.d_s2_route) if renpy.store.d_s2_route in r else -1
        d_s2_set(route=r[(i + 1) % len(r)])
        renpy.restart_interaction()
        return None

    def d_s2_cycle_clock():
        d_s2_set(clock_mode=(u"game" if renpy.store.d_s2_clock_mode == u"system" else u"system"))
        renpy.restart_interaction()
        return None

    def d_s2_cycle_weather():
        w = list(D_S2_WEATHERS)
        i = w.index(renpy.store.d_s2_weather) if renpy.store.d_s2_weather in w else 0
        d_s2_set(weather=w[(i + 1) % len(w)])
        renpy.restart_interaction()
        return None

    def d_s2_after_load():
        """注册进 config.after_load_callbacks：读档后清易碎缓存 + 复核硬件档 + 重画。"""
        n = len(d_s2_box)
        d_s2_box.pop(u"hw_tier", None)
        d_s2_drop_weather_disp()
        d_s2_log(u"AFTERLOAD|boxbefore={}|tier={}|weather={}|route={}|motion={}|clock={}|gt={:.0f}".format(
            n, renpy.store.d_s2_tier, renpy.store.d_s2_weather, renpy.store.d_s2_route,
            d_s2_motion_pref(), renpy.store.d_s2_clock_mode, renpy.store.d_s2_gametime))
        return None

    config.after_load_callbacks.append(d_s2_after_load)

    # =================================================================
    # C) HUD 读数（屏内只放 ASCII）
    # =================================================================
    def d_s2_hud_str():
        try:
            return u"PHASE {} | CLOCK {:02d}:{:02d} ({}) | WEATHER {} | ROUTE {} | TIER {}/{} | MOTION {}".format(
                d_s2_phase_name().upper(),
                int(d_s2_secs() // 3600) % 24, int((d_s2_secs() % 3600) // 60),
                renpy.store.d_s2_clock_mode,
                renpy.store.d_s2_weather.upper(), renpy.store.d_s2_route.upper(),
                d_s2_effective_tier(), d_s2_hw_tier(),
                u"ON" if d_s2_motion_pref() else u"OFF")
        except Exception as e:
            return u"HUD ERR {!r}".format(e)

    # ★★ 坑（本轮实测两次才踩对）：这些返回值会被 screen 的 text/textbutton 再过
    #   一遍文本替换器，所以 "[M]" 会被当成插值表达式求值 → NameError: name 'M' is not
    #   defined；更糟的是：该异常在 renpy.pause() 驱动的那一帧里抛出后，ui 层栈会残留
    #   <Layer: 'transient'>，之后本 label 里每一次 renpy.pause 都永久报
    #   "ui.interact called with non-empty widget/layer stack"（本轮 d_s2b 后半段
    #   因此全挂）。而取字面左方括号的官方写法是 **双写 `[[`**，不是 `\[`——
    #   取证：renpy/substitutions.py:142-150（LITERAL 态见 `[` 时，若下一个字符也是 `[`
    #   则跳过一个，当字面量；否则进 EXPRESSION 态），全文没有 `\[` 这种转义。

    def d_s2_motion_label():
        return u"[[M] MOTION: " + (u"ON" if d_s2_motion_pref() else u"OFF")

    def d_s2_route_label():
        return u"[[R] ROUTE: " + str(renpy.store.d_s2_route).upper()

    def d_s2_clock_label():
        return u"[[C] CLOCK: " + str(renpy.store.d_s2_clock_mode).upper()

    def d_s2_weather_label():
        return u"[[W] " + str(renpy.store.d_s2_weather).upper()

    def d_s2_n_of(kind):
        return int(d_s2_box.get(u"n_" + kind, 140 if kind == u"rain" else 110))

    # 主菜单接管源（运行期注入，见 label d_s2_p_menuhook）
    #   ★ 官方「完全接管主菜单」的钩子就是 label main_menu（00start.rpy:334-337），
    #     它排在 has_label("main_menu_screen") 之前 → 注入即抢路由，并且不会落到
    #     classic 布局那个等人点击的菜单上（testcase 里会卡到超时的就是它）。
    #   ★ 本沙盒是多队共用的：在 init 期定义 screen main_menu 会把
    #     00layout.rpy:124 的 has_screen("main_menu") 翻成 True，整工程主菜单布局
    #     就换人了。所以这里全程用 renpy.load_string 在运行期注入（退进程即没）。
    D_S2_MENU_SRC = u"""
screen d_s2_main_menu():
    add Solid(u"#000000")
    use screen d_s2_menu_bg
    textbutton "START" action Return() xalign 0.5 ypos 0.62
    textbutton "QUIT" action Quit(confirm=False) xalign 0.5 ypos 0.72

label main_menu:
    $ d_s2_log("MMHOOK|store_main_menu={!r}|ctx={!r}|bg_screen_in_ctx={!r}".format(renpy.store.main_menu, renpy.context()._menu, bool(renpy.get_screen("d_s2_menu_bg"))))
    $ d_s2_log("MMHOOK|has_screen_main_menu={!r}|layers={!r}".format(renpy.has_screen("main_menu"), repr(list(renpy.config.layers))))
    show screen d_s2_main_menu
    $ d_s2_frames(24)
    $ d_s2_shot("hook_own_screen")
    $ d_s2_fps2("HOOK_own_screen")
    $ d_s2_watch_report("hook_inside_menu_context")
    hide screen d_s2_main_menu
    return
"""

    def d_s2_install_menu_hook():
        """幂等安装 label main_menu + screen d_s2_main_menu。"""
        if renpy.has_label(u"main_menu"):
            d_s2_log(u"HOOK|already_installed")
            return u"already"
        rv = d_s2_try(u"ls", lambda: renpy.load_string(D_S2_MENU_SRC, u"d_s2_hook.rpy"))
        d_s2_log(u"HOOK|installed|first_stmt={!r}|has_label={!r}".format(rv, renpy.has_label(u"main_menu")))
        return rv

    # 矩阵插值逐帧取真值（证明「同类型 *Matrix 才插值」不是推测而是量出来的）
    #   注意：ATL 的 function 收到的 st 是否递增取决于是否包在 block 里
    #   （atl.py:2014 Function.execute 传的是 st if self.block else 0，另受
    #   config.atl_function_always_blocks 影响）→ 所以抽样按「调用次数」而不是按 st。
    def d_s2_mc_probe(kind):
        def f(trans, st, at):
            mc = getattr(trans, u"matrixcolor", None)
            log = d_s2_box.setdefault(u"mc_" + kind, [])
            n = d_s2_box.setdefault(u"mcc_" + kind, [0])
            n[0] += 1
            if (n[0] % 12 == 1) and len(log) < 26:
                val = getattr(mc, u"value", mc)
                if isinstance(val, (list, tuple)):
                    val = val[0]
                log.append((n[0], round(st, 2), type(mc).__name__,
                            (round(val, 3) if isinstance(val, (int, float)) else repr(val)[:24])))
            return 0.0
        return f

    d_s2_mc_probe_same = d_s2_mc_probe(u"same")
    d_s2_mc_probe_cross = d_s2_mc_probe(u"cross")
    d_s2_mc_probe_bare = d_s2_mc_probe(u"bare")


# =====================================================================
# 背景屏（= 系统的装配图；层级即 add 顺序）
#   档位：<1 空 / >=1 天光底色 / >=2 视差三层 / >=3 星点微动 / >=4 光斑
#        / >=5 雾 / >=6 天气粒子 / >=7 AlphaMask 前景遮罩（否则用便宜暗角）
# =====================================================================
screen d_s2_menu_bg():
    zorder 10

    if d_s2_layer(1):
        add Solid(d_s2_sky_hex())

    if d_s2_layer(2):
        add d_s2_pick("d_s2_cloud_live", "cloud")
        add d_s2_pick("d_s2_far_live", "far")
        add d_s2_pick("d_s2_near_live", "near")

    if d_s2_layer(3):
        add d_s2_pick("d_s2_stars_live", "stars")

    if d_s2_layer(4):
        add d_s2_pick("d_s2_gloww_live", "gloww")
        add d_s2_pick("d_s2_glowc_live", "glowc")

    if d_s2_layer(5) and d_s2_weather == "fog":
        add d_s2_pick("d_s2_farfog_live", "fog")
        add Solid("#dbe4ee55")

    if d_s2_layer(6) and d_s2_motion_on() and d_s2_weather in ("rain", "snow"):
        add d_s2_weather_disp(d_s2_weather)

    if d_s2_layer(7):
        add d_s2_pick("d_s2_veil_live", "veil")
    elif d_s2_layer(2):
        add d_s2_pick("d_s2_cheapveil_live", "cheapveil")


# 前台 HUD + 交互开关（无障碍入口）
screen d_s2_menu_ui():
    zorder 20

    text d_s2_hud_str() xoffset 14 ypos 10 size 22 color "#e8eef8"
    textbutton d_s2_motion_label() action Function(d_s2_toggle_motion) xoffset 14 ypos 44
    textbutton d_s2_route_label() action Function(d_s2_cycle_route) xoffset 214 ypos 44
    textbutton d_s2_clock_label() action Function(d_s2_cycle_clock) xoffset 430 ypos 44
    textbutton d_s2_weather_label() action Function(d_s2_cycle_weather) xoffset 640 ypos 44
    timer 8.0 action Function(d_s2_timer_tick, 8.0) repeat True


# 单层隔离台（性能价目表用：底色 + 恰好一层）
screen d_s2_one(live, key):
    zorder 10
    add Solid(u"#0a0d16")
    if live != "none":
        add d_s2_pick(live, key)


screen d_s2_watch_only():
    zorder 10
    add Solid(u"#0a0d16")
    add "d_s2_watch_layer"


# 价目表清单：(ATL 图像名, 静态层 key)
# ★★ 实测纠偏（lint --error-code 原话）：Ren'Py 8.5 的 script language 没有 for
#   语句——@statement 注册表只有 $/call/camera/default/define/hide/if/image/init/
#   label/jump/menu/pass/python/return/rpy monologue/rpy python/scene/screen/show/
#   show layer/style/testcase/testsuite/transform/translate/while/with。
#   所以 label 里只能 while + 计数，或整段搬进 python: 块（但那样就不能写 show/hide）。
#   for 只在 screen language 里存在，两边不通用。
define D_S2_PRICE_KINDS = [u"rain", u"snow"]
define D_S2_DENSITIES = [60, 140, 300]
define D_S2_FORCED = [u"web", u"small", u"none"]

define D_S2_PRICE = [
    (u"d_s2_cloud_live", u"cloud"),
    (u"d_s2_far_live", u"far"),
    (u"d_s2_near_live", u"near"),
    (u"d_s2_stars_live", u"stars"),
    (u"d_s2_gloww_live", u"gloww"),
    (u"d_s2_glowc_live", u"glowc"),
    (u"d_s2_farfog_live", u"fog"),
    (u"d_s2_cheapveil_live", u"cheapveil"),
    (u"d_s2_veil_live", u"veil"),
]
define D_S2_PRICE_STATIC = [
    (u"d_s2_far_live", u"far"),
    (u"d_s2_stars_live", u"stars"),
    (u"d_s2_gloww_live", u"gloww"),
    (u"d_s2_farfog_live", u"fog"),
    (u"d_s2_cheapveil_live", u"cheapveil"),
    (u"d_s2_veil_live", u"veil"),
]


# =====================================================================
# 探针
# =====================================================================

# ---- P0 环境与 API 验尸 ----
label d_s2_p_env:
    $ d_s2_env(u"p0")
    $ d_s2_cfg(u"p0b", [u"main_menu", u"confirm_screen", u"default_layout", u"clear_layers",
                        u"transient_screens", u"overlay_screens", u"screens",
                        u"gl_enable_image_bounds", u"renpy_version_only"])
    $ d_s2_api(u"p0", u"config.main_menu")
    $ d_s2_api(u"p0", u"config.main_menu_screen")
    $ d_s2_api(u"p0", u"layout.defaults")
    $ d_s2_log(u"LAYOUTPROVIDED|{}".format(repr(d_s2_try(u"lp", lambda: sorted(renpy.store.layout.provided)))))
    $ d_s2_log(u"HASMM|screen_main_menu={!r}|label_main_menu={!r}|label_main_menu_screen={!r}".format(
        renpy.has_screen(u"main_menu"), renpy.has_label(u"main_menu"), renpy.has_label(u"main_menu_screen")))
    $ d_s2_log(u"SESSION|{}".format(repr(d_s2_try(u"ss", lambda: renpy.session.get("_main_menu_screen", "ABSENT")))))
    # blend / gl_blend_func 类型铁律复核（d-s1 结论：档名 vs config 六元组）
    $ d_s2_try(u"blend_add", lambda: Transform(Solid(u"#ffffff"), blend=u"add"))
    $ d_s2_try(u"blend_bogus", lambda: Transform(Solid(u"#ffffff"), blend=u"nope"))
    $ d_s2_try(u"glblend_on_transform", lambda: Transform(Solid(u"#ffffff"),
                                                          gl_blend_func=(u"ONE", u"ONE", u"ZERO", u"ONE", u"ONE", u"ONE")))
    $ d_s2_try(u"blur_tuple", lambda: Transform(u"d_s2_far", blur=(9.0, 9.0)))
    $ d_s2_try(u"blur_float", lambda: Transform(u"d_s2_far", blur=9.0))
    $ d_s2_try(u"alphamask_disp", lambda: AlphaMask(Solid(u"#000000"), u"d_s2_vig"))
    # im.Image 路（预期报找不到文件）——拿它当反例留证据
    $ d_s2_try(u"image_cls_is_file", lambda: renpy.displayable(Image(u"d_s2_vig")))
    $ d_s2_log(u"PRELOAD|tex_ms={}|variants={}".format(D_S2_TEX_MS, repr(list(renpy.config.variants))))
    lab_sys "d_s2 env done"
    return


# ---- P1 档位阶梯（同一套屏幕，逐层加码，动效开/关各一遍）----
label d_s2_p_tiers:
    $ d_s2_box[u"tick_on"] = False
    $ d_s2_watch_reset()
    $ d_s2_set_motion(True)
    $ d_s2_set(tier=0, weather=u"rain", route=u"particles", clock_mode=u"system")
    show screen d_s2_menu_bg
    $ renpy.restart_interaction()
    $ d_s2_fps2(u"TIER0_off_motionON")
    $ d_s2_shot(u"tier0")
    $ d_s2_i = 1
    while d_s2_i < 8:
        $ d_s2_set(tier=d_s2_i)
        $ renpy.restart_interaction()
        $ d_s2_fps2(u"TIER{}_motionON".format(d_s2_i))
        $ d_s2_shot(u"tier{}_on".format(d_s2_i))
        $ d_s2_i += 1
    $ d_s2_set_motion(False)
    $ d_s2_fps2(u"TIER7_motionOFF")
    $ d_s2_shot(u"tier7_off")
    $ d_s2_i = 1
    while d_s2_i < 7:
        $ d_s2_set(tier=d_s2_i)
        $ renpy.restart_interaction()
        $ d_s2_fps2(u"TIER{}_motionOFF".format(d_s2_i))
        $ d_s2_i += 1
    $ d_s2_set_motion(True)
    $ d_s2_set(tier=9)
    $ renpy.restart_interaction()
    $ d_s2_watch_report(u"tiers")
    $ d_s2_tex(u"tiers_end")
    hide screen d_s2_menu_bg
    $ d_s2_box[u"tick_on"] = True
    lab_sys "d_s2 tiers done"
    return


# ---- P2 单层价目表（每层单独上屏，隔离出净代价）----
label d_s2_p_layers:
    $ d_s2_box[u"tick_on"] = False
    $ d_s2_set_motion(True)
    $ d_s2_set(tier=9, weather=u"fog")
    show screen d_s2_one("none", "none")
    $ renpy.restart_interaction()
    $ d_s2_fps2(u"ONE_baseline")
    hide screen d_s2_one
    $ d_s2_k = 0
    while d_s2_k < len(D_S2_PRICE):
        $ d_s2_spec = D_S2_PRICE[d_s2_k]
        show screen d_s2_one(d_s2_spec[0], d_s2_spec[1])
        $ renpy.restart_interaction()
        $ d_s2_fps2(u"ONE_" + d_s2_spec[1] + u"_motion")
        $ d_s2_shot(u"one_" + d_s2_spec[1])
        $ d_s2_tex(u"one_" + d_s2_spec[1])
        hide screen d_s2_one
        $ d_s2_k += 1
    $ d_s2_set_motion(False)
    $ d_s2_k = 0
    while d_s2_k < len(D_S2_PRICE_STATIC):
        $ d_s2_spec = D_S2_PRICE_STATIC[d_s2_k]
        show screen d_s2_one(d_s2_spec[0], d_s2_spec[1])
        $ renpy.restart_interaction()
        $ d_s2_fps2(u"ONE_" + d_s2_spec[1] + u"_static")
        hide screen d_s2_one
        $ d_s2_k += 1
    $ d_s2_set_motion(True)
    $ d_s2_box[u"tick_on"] = True
    lab_sys "d_s2 layer price list done"
    return


# ---- P3 天气三路线 fps 对撞（任务卡点名要的那组数）----
label d_s2_p_routes:
    $ d_s2_box[u"tick_on"] = False
    $ d_s2_set_motion(True)
    $ d_s2_set(tier=6)
    show screen d_s2_menu_bg
    $ d_s2_fps2(u"WBASE_clear")
    $ d_s2_ki = 0
    while d_s2_ki < 2:
        $ d_s2_kind = D_S2_PRICE_KINDS[d_s2_ki]
        $ d_s2_ri = 0
        while d_s2_ri < len(D_S2_ROUTES):
            $ d_s2_rt = D_S2_ROUTES[d_s2_ri]
            $ d_s2_set(route=d_s2_rt, weather=d_s2_kind)
            $ renpy.restart_interaction()
            $ d_s2_fps2(u"RT_{}_{}_n{}".format(d_s2_rt, d_s2_kind, d_s2_n_of(d_s2_kind)), bursts=60)
            $ d_s2_shot(u"rt_{}_{}".format(d_s2_rt, d_s2_kind))
            $ d_s2_tex(u"rt_{}_{}".format(d_s2_rt, d_s2_kind))
            $ d_s2_ri += 1
        $ d_s2_ki += 1
    $ d_s2_ni = 0
    while d_s2_ni < len(D_S2_DENSITIES):
        $ d_s2_n = D_S2_DENSITIES[d_s2_ni]
        $ d_s2_ri = 0
        while d_s2_ri < len(D_S2_ROUTES):
            $ d_s2_rt = D_S2_ROUTES[d_s2_ri]
            $ d_s2_box[u"n_rain"] = d_s2_n
            $ d_s2_set(route=d_s2_rt, weather=u"rain")
            $ renpy.restart_interaction()
            $ d_s2_fps2(u"NS_{}_rain_n{}".format(d_s2_rt, d_s2_n), bursts=60)
            $ d_s2_ri += 1
        $ d_s2_ni += 1
    $ d_s2_box.pop(u"n_rain", None)
    $ d_s2_box.pop(u"n_snow", None)
    hide screen d_s2_menu_bg
    $ d_s2_box[u"tick_on"] = True
    lab_sys "d_s2 routes done"
    return


# ---- P4 昼夜驱动：6 段实测 + 状态机连续跑 ----
label d_s2_p_clock:
    $ d_s2_box[u"tick_on"] = False
    $ d_s2_set_motion(True)
    $ d_s2_set(tier=9, weather=u"clear", clock_mode=u"game")
    show screen d_s2_menu_bg
    show screen d_s2_menu_ui
    $ d_s2_pi = 0
    while d_s2_pi < 6:
        $ d_s2_gametime = d_s2_pi * 4.0 * 3600.0 + 2.0 * 3600.0
        $ renpy.restart_interaction()
        $ d_s2_log(u"PHASEFIX|{}|name={}|sky={}|glow={}|sat={:.3f}|bri={:.3f}".format(
            d_s2_pi, d_s2_phase_name(), d_s2_sky_hex(), d_s2_glow_hex(), d_s2_sat_v(), d_s2_bri_v()))
        $ d_s2_shot(u"phase{}_{}".format(d_s2_pi, d_s2_phase_name()))
        $ d_s2_fps2(u"CLOCK_phase{}".format(d_s2_pi))
        $ d_s2_pi += 1
    $ d_s2_gametime = 3.9 * 3600.0
    $ renpy.restart_interaction()
    $ d_s2_shot(u"cross_in_dawn")
    $ d_s2_gametime = 4.1 * 3600.0
    $ renpy.restart_interaction()
    $ d_s2_shot(u"cross_out_dawn")
    $ d_s2_log(u"CROSS|sky={}".format(d_s2_sky_hex()))
    $ d_s2_box[u"tick_on"] = True
    $ d_s2_watch_reset()
    # 先验「screen timer 在 rpytest 加速时钟下会不会自己走」：纯帧驱动、不手动 tick
    $ d_s2_t_before = renpy.store.d_s2_ticks
    $ d_s2_frames(120, 0.05)
    $ d_s2_log(u"TIMERPROBE|before={}|after={}|advanced={}".format(
        d_s2_t_before, renpy.store.d_s2_ticks, renpy.store.d_s2_ticks - d_s2_t_before))
    # 再把状态机确定性推完一整天（12 段 × 8s），量「段与段切换」的图
    $ d_s2_k = 0
    while d_s2_k < 12:
        $ d_s2_timer_tick(8.0)
        $ d_s2_frames(4)
        $ d_s2_log(u"CLOCKSTEP|{}|ticks={}|phase={}|weather={}|gt_h={:.1f}|sky={}".format(
            d_s2_k, renpy.store.d_s2_ticks, d_s2_phase_name(), renpy.store.d_s2_weather,
            renpy.store.d_s2_gametime / 3600.0, d_s2_sky_hex()))
        $ d_s2_shot(u"clockstep{}_{}".format(d_s2_k, d_s2_phase_name()))
        $ d_s2_k += 1
    $ d_s2_log(u"CLOCKRUN|ticks={}|phase={}|weather={}|gt_h={:.1f}".format(
        renpy.store.d_s2_ticks, d_s2_phase_name(), renpy.store.d_s2_weather,
        renpy.store.d_s2_gametime / 3600.0))
    $ d_s2_shot(u"clockrun_end")
    $ d_s2_watch_report(u"clockrun")
    $ d_s2_box[u"tick_on"] = False
    hide screen d_s2_menu_ui
    hide screen d_s2_menu_bg
    $ d_s2_set(clock_mode=u"system", tier=9)
    $ d_s2_box[u"tick_on"] = True
    lab_sys "d_s2 clock done"
    return


# ---- P5 矩阵漂移插值真相（同类型 vs 跨类型，逐帧取真值）----
label d_s2_p_matrix:
    $ d_s2_box[u"tick_on"] = False
    $ d_s2_set_motion(True)
    $ d_s2_box[u"mc_same"] = []
    $ d_s2_box[u"mc_cross"] = []
    $ d_s2_box[u"mc_bare"] = []
    $ d_s2_box[u"mcc_same"] = [0]
    $ d_s2_box[u"mcc_cross"] = [0]
    $ d_s2_box[u"mcc_bare"] = [0]
    # ★ 验尸（本轮实测）：matrixcolor 要的 renpy.display.matrix.Matrix 只吃 4/9/16 个
    #   元素（报 "Unsupported matrix length 20 (must be 4, 9, or 16)"），而 20/25 元素
    #   那一套属于图像操纵器 im.MatrixColor（im.py:1689-1699）——两条 API 不能混用。
    #   取证顺便进日志，异常不外抛（一外抛就会把整个 suite 带坑，见上面注释）。
    $ d_s2_try("matrix_len20", lambda: Matrix([0.4, 0.3, 0.3, 0.0, 0.0, 0.3, 0.4, 0.3, 0.0, 0.0, 0.3, 0.3, 0.4, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0]))
    $ d_s2_try("matrix_len16", lambda: repr(Matrix([0.4, 0.3, 0.3, 0.0, 0.3, 0.4, 0.3, 0.0, 0.3, 0.3, 0.4, 0.0, 0.0, 0.0, 0.0, 1.0]))[:80])
    $ d_s2_try("immatrixcolor_len20", lambda: repr(im.MatrixColor("d_s2_near", [[0.4, 0.3, 0.3, 0.0, 0.0], [0.3, 0.4, 0.3, 0.0, 0.0], [0.3, 0.3, 0.4, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0, 0.0]]))[:80])
    scene
    show expression "d_s2_mc_same" as d_s2_mcs
    $ d_s2_frames(8)
    $ d_s2_shot(u"matrix_same_a")
    $ d_s2_frames(50)
    $ d_s2_shot(u"matrix_same_b")
    $ d_s2_log(u"MCSAME|calls={}|{}".format(repr(d_s2_box.get(u"mcc_same")), repr(d_s2_box.get(u"mc_same"))))
    $ d_s2_fps2(u"MC_same_type")
    hide d_s2_mcs
    show expression "d_s2_mc_cross" as d_s2_mcq
    $ d_s2_frames(8)
    $ d_s2_shot(u"matrix_cross_a")
    $ d_s2_frames(50)
    $ d_s2_shot(u"matrix_cross_b")
    $ d_s2_log(u"MCXTYPE|calls={}|{}".format(repr(d_s2_box.get(u"mcc_cross")), repr(d_s2_box.get(u"mc_cross"))))
    $ d_s2_fps2(u"MC_cross_type")
    hide d_s2_mcq
    show expression "d_s2_mc_bare" as d_s2_msp
    $ d_s2_frames(60)
    $ d_s2_shot(u"matrix_bare")
    $ d_s2_log(u"MCCTRL|same_types={}|cross_types={}|bare_types={}".format(
        repr(sorted(set([r[2] for r in d_s2_box.get(u"mc_same", [])]))),
        repr(sorted(set([r[2] for r in d_s2_box.get(u"mc_cross", [])]))),
        repr(sorted(set([r[2] for r in d_s2_box.get(u"mc_bare", [])])))))
    $ d_s2_fps2(u"MC_bare_matrix")
    hide d_s2_msp
    scene
    lab_sys "d_s2 matrix done"
    return


# ---- P6 切屏不闪 / 不残留（量化：ATL st 倒退计数 + 层的存活）----
label d_s2_p_flash:
    $ d_s2_box[u"tick_on"] = False
    $ d_s2_set_motion(True)
    $ d_s2_watch_reset()
    $ d_s2_set(tier=9, weather=u"snow", route=u"particles")
    show screen d_s2_menu_bg
    $ d_s2_frames(35)
    $ d_s2_watch_report(u"1_after_show")
    $ d_s2_shot(u"flash_1_shown")
    $ renpy.restart_interaction()
    $ d_s2_frames(18)
    $ d_s2_watch_report(u"2_after_restart_interaction")
    lab_sys "d_s2 flash probe say line"
    $ d_s2_frames(16)
    $ d_s2_watch_report(u"3_after_say")
    show expression Solid(u"#3a2b1a") as d_s2_m1
    $ d_s2_frames(14)
    $ d_s2_shot(u"flash_4_master_shown")
    scene
    $ d_s2_frames(14)
    $ d_s2_shot(u"flash_5_after_scene")
    $ d_s2_log(u"SCENECLEAR|screen_still={}|master_tags={!r}|master_count={}".format(
        bool(renpy.get_screen(u"d_s2_menu_bg")),
        d_s2_try(u"gs", lambda: renpy.get_showing_tags(layer=u"master")),
        d_s2_try(u"cd", lambda: renpy.count_displayables_in_layer(u"master"))))
    $ d_s2_watch_report(u"6_after_scene_on_master")
    # ★ 自定义层（本轮实测两次才走对）：init 期 renpy.add_layer 才真能用；
    #   运行期调 add_layer 只往 config.layers 里插个名字，当期 SceneLists 不重建
    #   （层集合在 Context.start() 里由 scenelists.init_layers() 快照，core.py:629），
    #   所以立刻 show 到该层会报 "Trying to add something to non-existent layer"。
    #   这里用的是文件开头 init python 里注册好的 d_s2_bglayer。
    $ d_s2_log(u"LAYERS|{}".format(repr(list(renpy.config.layers))))
    $ d_s2_log(u"LAYERPROPS|clipping={!r}|menu_clear={!r}|sticky={!r}".format(
        repr(dict(list(renpy.config.layer_clipping.items())[:3])),
        repr(list(renpy.config.menu_clear_layers)),
        repr(list(renpy.config.sticky_layers)[:8])))
    $ renpy.show(u"d_s2_near", layer=u"d_s2_bglayer", tag=u"d_s2_bl")
    $ d_s2_frames(16)
    $ d_s2_shot(u"flash_7_custom_layer")
    # 运行期新增层的验尸结果（本轮实际踩过，故只留文字不留探针）：
    #   renpy.add_layer(u"d_s2_late", below=u"master") 在运行期调用本身不报错，
    #   但之后任何一次 renpy.show(..., layer=u"d_s2_late") 都报
    #   "Trying to add something to non-existent layer 'd_s2_late'."；而且就算把这个
    #   调用包住异常不外抛，下一次交互算帧时仍会在 renpy/display/core.py:1682
    #   compute_scene 里报 KeyError: 'd_s2_late' —— 因为 config.layers 多了一个名字而
    #   SceneLists.layers 没建对应列表。⇒ 运行期 add_layer 不但无效，还会把游戏弄坏，
    #   必须只在 init 期调。（这条探针故意删除，免得把后面的 testcase 全带坑。）
    $ d_s2_watch_reset()
    $ d_s2_log(u"CTXBEFORE|screens={}".format(repr(d_s2_try(u"cs", lambda: sorted(renpy.game.context().screens._screens.keys())[:12]))))
    $ d_s2_install_menu_hook()
    $ renpy.call_in_new_context(u"_main_menu")
    $ d_s2_log(u"CTXAFTER|main_menu={!r}|tier={}".format(renpy.store.main_menu, renpy.store.d_s2_tier))
    $ d_s2_frames(20)
    $ d_s2_watch_report(u"8_back_from_menu_context")
    $ d_s2_shot(u"flash_8_back")
    $ d_s2_log(u"BLAYER|bg_still={!r}".format(
        repr(d_s2_try(u"bl", lambda: renpy.get_showing_tags(layer=u"d_s2_bglayer")))))
    hide screen d_s2_menu_bg
    $ renpy.scene(layer=u"d_s2_bglayer")
    $ d_s2_box[u"tick_on"] = True
    lab_sys "d_s2 flash done"
    return


# ---- P7 读档后恢复（开关 + 背景状态 + 易碎缓存）----
label d_s2_p_saveload:
    $ d_s2_box[u"tick_on"] = False
    $ d_s2_set_motion(False)
    $ d_s2_set(tier=3, weather=u"snow", route=u"spritmgr", clock_mode=u"game", gametime=2.5 * 3600.0)
    $ d_s2_log(u"SL|before_save|motion={}|tier={}|weather={}|route={}".format(
        d_s2_motion_pref(), renpy.store.d_s2_tier, renpy.store.d_s2_weather, renpy.store.d_s2_route))
    $ d_s2_log(u"SL|can_load_probe={!r}".format(d_s2_try(u"cl", lambda: renpy.can_load(u"d_s2_probe"))))
    $ d_s2_try(u"save", lambda: renpy.save(u"d_s2_probe"))
    # ======== 存档点：renpy.load() 会跳回这里（下一条语句） ========
    # ★★ 实测坑两条（本轮连撞两次才弄对）：
    #   1) renpy.load() 不是「原地返回」而是「跳回存档点」，所以「存→改→读」直进到底
    #      就是死循环：同一节点连跑 100 次后 renpy/execution.py:74 check_infinite_loop
    #      报 "Possible infinite loop."（本轮第一版就这么炸）。
    #   2) 拿 persistent 当闸门也不对：读档会把 persistent 一并恢复到快照时刻，
    #      而且重入点就在闸门归零行之后 → 本轮第二版实测 SL|before_save 出现 706 次。
    #      ⇒ 闸门必须用「不会被序列化回滚」的东西：函数对象的 __dict__（d_s2_flag）。
    if not d_s2_flag(u"sl_resumed"):
        $ d_s2_flag(u"sl_resumed", True)
        $ d_s2_set_motion(True)
        $ d_s2_set(tier=9, weather=u"clear", route=u"particles", clock_mode=u"system", gametime=12.0 * 3600.0)
        $ d_s2_log(u"SL|mutated|motion={}|tier={}|weather={}|route={}".format(
            d_s2_motion_pref(), renpy.store.d_s2_tier, renpy.store.d_s2_weather, renpy.store.d_s2_route))
        $ d_s2_log(u"SL|calling_load|control_will_jump_back_to_the_resume_point")
        $ d_s2_try(u"load", lambda: renpy.load(u"d_s2_probe"))
        $ d_s2_log(u"SL|load_DID_NOT_TRANSFER|renpy.load 报错了或被允许返回了")
    $ d_s2_log(u"SL|after_load|tier={}|weather={}|route={}|clock={}|gt={:.0f}|motion_pref={}".format(
        renpy.store.d_s2_tier, renpy.store.d_s2_weather, renpy.store.d_s2_route,
        renpy.store.d_s2_clock_mode, renpy.store.d_s2_gametime, d_s2_motion_pref()))
    show screen d_s2_menu_bg
    show screen d_s2_menu_ui
    $ renpy.restart_interaction()
    $ d_s2_frames(30)
    $ d_s2_shot(u"saveload_restored")
    $ d_s2_fps2(u"SL_after_load")
    hide screen d_s2_menu_ui
    hide screen d_s2_menu_bg
    $ d_s2_set_motion(True)
    $ d_s2_set(tier=9, weather=u"clear", route=u"particles", clock_mode=u"system")
    $ d_s2_box[u"tick_on"] = True
    lab_sys "d_s2 saveload done"
    return


# ---- P8 真·主菜单挂点（官方接管钩子 label main_menu）----
label d_s2_p_menuhook:
    $ d_s2_box[u"tick_on"] = False
    $ d_s2_set_motion(True)
    $ d_s2_set(tier=9, weather=u"rain", route=u"particles", clock_mode=u"game", gametime=5.0 * 3600.0)
    $ d_s2_install_menu_hook()
    $ d_s2_log(u"HOOK|has_label_main_menu={!r}|has_screen_main_menu={!r}|provided={}".format(
        renpy.has_label(u"main_menu"), renpy.has_screen(u"main_menu"),
        repr(d_s2_try(u"lp2", lambda: sorted(renpy.store.layout.provided)))))
    $ d_s2_watch_reset()
    show screen d_s2_menu_bg
    $ d_s2_frames(25)
    $ d_s2_shot(u"hook_0_precall")
    $ d_s2_watch_reset()
    $ d_s2_try(u"mmctx", lambda: renpy.call_in_new_context(u"_main_menu"))
    $ d_s2_watch_report(u"hook_1_back_from_menu_context")
    $ d_s2_log(u"HOOK|screen_after_ctx={!r}".format(bool(renpy.get_screen(u"d_s2_menu_bg"))))
    $ d_s2_fps2(u"HOOK_after_ctx")
    $ d_s2_log(u"HOOK|after_ctx_main_menu={!r}".format(renpy.store.main_menu))
    $ d_s2_watch_reset()
    $ d_s2_frames(20)
    $ d_s2_watch_report(u"hook_3_back_to_game")
    $ d_s2_shot(u"hook_4_back")
    $ d_s2_set(clock_mode=u"system")
    hide screen d_s2_menu_bg
    $ d_s2_box[u"tick_on"] = True
    lab_sys "d_s2 menuhook done"
    return


# ---- P9 screen 装配 vs master 层 show（同内容两种挂法的代价）----
label d_s2_p_host:
    $ d_s2_box[u"tick_on"] = False
    $ d_s2_set_motion(True)
    $ d_s2_set(tier=9, weather=u"rain", route=u"particles")
    show screen d_s2_menu_bg
    $ d_s2_frames(20)
    $ d_s2_fps2(u"HOST_screen_tier9")
    hide screen d_s2_menu_bg
    scene
    show expression Solid(d_s2_sky_hex()) as d_s2_h0
    show expression "d_s2_cloud_live" as d_s2_h1
    show expression "d_s2_far_live" as d_s2_h2
    show expression "d_s2_near_live" as d_s2_h3
    show expression "d_s2_stars_live" as d_s2_h4
    show expression "d_s2_gloww_live" as d_s2_h5
    show expression "d_s2_glowc_live" as d_s2_h6
    show expression d_s2_weather_disp(u"rain") as d_s2_h7
    show expression "d_s2_cheapveil_live" as d_s2_h8
    $ d_s2_frames(20)
    $ d_s2_fps2(u"HOST_master_tier9")
    $ d_s2_shot(u"host_master")
    $ d_s2_watch_reset()
    $ d_s2_frames(16)
    $ d_s2_watch_report(u"host_master_watch")
    $ d_s2_tex(u"host_master")
    hide d_s2_h0
    hide d_s2_h1
    hide d_s2_h2
    hide d_s2_h3
    hide d_s2_h4
    hide d_s2_h5
    hide d_s2_h6
    hide d_s2_h7
    hide d_s2_h8
    scene
    $ d_s2_set(tier=9)
    $ d_s2_box[u"tick_on"] = True
    lab_sys "d_s2 host compare done"
    return


# ---- P10 无障碍 / 降级三连（关掉动效后的观感 + 各硬件档）----
label d_s2_p_a11y:
    $ d_s2_box[u"tick_on"] = False
    $ d_s2_watch_reset()
    $ d_s2_set(tier=9, weather=u"snow", route=u"particles")
    show screen d_s2_menu_bg
    show screen d_s2_menu_ui
    $ renpy.restart_interaction()
    $ d_s2_shot(u"a11y_motion_on")
    $ d_s2_fps2(u"A11Y_motion_on")
    $ d_s2_set_motion(False)
    $ d_s2_frames(20)
    $ d_s2_shot(u"a11y_motion_off")
    $ d_s2_fps2(u"A11Y_motion_off")
    $ d_s2_watch_report(u"a11y")
    $ d_s2_set_motion(True)
    $ d_s2_ti = 0
    while d_s2_ti < len(D_S2_FORCED):
        $ d_s2_tw = D_S2_FORCED[d_s2_ti]
        $ d_s2_log(u"TIERFORCED|{}->{!r}".format(d_s2_tw, d_s2_forced_tier(d_s2_tw)))
        $ d_s2_shot(u"tierforced_" + d_s2_tw)
        $ d_s2_fps2(u"TIERFORCED_" + d_s2_tw)
        $ d_s2_ti += 1
    $ d_s2_box.pop(u"hw_tier_forced", None)
    $ d_s2_box.pop(u"hw_tier", None)
    $ renpy.restart_interaction()
    hide screen d_s2_menu_ui
    hide screen d_s2_menu_bg
    $ d_s2_box[u"tick_on"] = True
    lab_sys "d_s2 a11y done"
    return


# ---- 收尾：把沙盒状态还原 ----
label d_s2_p_teardown:
    $ d_s2_box[u"tick_on"] = False
    $ d_s2_set_motion(True)
    $ d_s2_set(tier=9, weather=u"clear", route=u"particles", clock_mode=u"system", gametime=5.0 * 3600.0)
    hide screen d_s2_menu_bg
    hide screen d_s2_menu_ui
    hide screen d_s2_one
    scene
    $ d_s2_try(u"hidebl", lambda: renpy.hide(u"d_s2_bl", layer=u"d_s2_bglayer"))
    $ d_s2_try(u"hidesmm", lambda: renpy.hide_screen(u"d_s2_main_menu"))
    $ d_s2_log(u"TEARDOWN|box_keys={}".format(repr(sorted([k for k in d_s2_box.keys() if not str(k).startswith(u"w_")][:24]))))
    $ d_s2_box[u"tick_on"] = True
    lab_sys "d_s2 teardown done"
    return


# ---- 收尾退场：让游戏自己结束进程（不需要外部 kill）----
#   实测：rpytest 下 `run Quit(confirm=False)` → renpy.quit() 抛 QuitException 但
#   进程仍不退（本轮实测：两个 suite 各留一个活着的 python pid），而任务卡禁止
#   自行 kill。所以这里先正规 quit（拿它的异常当证据），再 os._exit(0) 兑底。
label d_s2_p_bye:
    $ d_s2_log(u"BYE|rpytest_reported|frames_in_window={}".format(len(renpy.game.interface.frame_times)))
    $ d_s2_try(u"quit_first", lambda: renpy.quit(save=False))
    $ d_s2_time.sleep(0.4)
    $ d_s2_log(u"BYE|hard_exit")
    $ d_s2_os._exit(0)


# =====================================================================
# 矩阵漂移对照实验（带逐帧取真值的 function 探针）
#   官方口径：transform_properties.txt:334-342「Interpolation is only supported
#   when MatrixColors are used, and the MatrixColors are structurally similar」
#   —— 同类型 *Matrix 才真插值；跨类型瞬跳；裸 Matrix 不插值。
#   下面三张图就是拿逐帧 trans.matrixcolor 真值把这句话量出来。
# =====================================================================
image d_s2_mc_same:
    "d_s2_near"
    xalign 0.0
    yalign 0.0
    function d_s2_mc_probe_same
    matrixcolor SaturationMatrix(0.20)
    linear 2.0 matrixcolor SaturationMatrix(1.35)
    linear 2.0 matrixcolor SaturationMatrix(0.20)
    repeat

image d_s2_mc_cross:
    "d_s2_near"
    xalign 0.0
    yalign 0.0
    function d_s2_mc_probe_cross
    matrixcolor SaturationMatrix(0.20)
    linear 2.0 matrixcolor BrightnessMatrix(1.60)
    linear 2.0 matrixcolor SaturationMatrix(0.20)
    repeat

image d_s2_mc_bare:
    "d_s2_near"
    xalign 0.0
    yalign 0.0
    function d_s2_mc_probe_bare
    matrixcolor SaturationMatrix(0.20)
    linear 2.0 matrixcolor Matrix([0.4, 0.3, 0.3, 0.0,
                                   0.3, 0.4, 0.3, 0.0,
                                   0.3, 0.3, 0.4, 0.0,
                                   0.0, 0.0, 0.0, 1.0])
    linear 2.0 matrixcolor SaturationMatrix(0.20)
    repeat
