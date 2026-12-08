# =====================================================================
# d_s1_trans.rpy —— D-s1 实测探针 · 转场组（选题 3）
#
# Swing / Pixellate / ImageDissolve / AlphaDissolve / CropMove / PushMove /
# MoveTransition(enter=/leave=) / move_transitions 工厂 / 自定义 ATL 转场，
# 外加一批"拿报错原文"的负向取证。
#
# 转场中途截图的做法（本文件核心手法）：
#   renpy.pause() 让旧场景真正上过屏 → renpy.transition(T, always=True)
#   → 换场景但不交互 → renpy.pause(半程) → renpy.screenshot()
#   因为 renpy.transition 的官方语义就是"设置下一次交互使用的转场"
#   （exports/displayexports.py:663-690）。
#
# 一手事实来源：
#   renpy/common/00definitions.rpy:370  transform Swing(delay=1.0, vertical=False,
#       reverse=False, background="#000", flatten=True, new_widget=None, old_widget=None)
#       ⇒ 没有 angle 参数（想改角度只能自己写 ATL 转场）
#   renpy/common/00definitions.rpy:112  define.move_transitions(prefix, delay,
#       time_warp=None, in_time_warp=None, out_time_warp=None, old=False,
#       layers=['master'], **kwargs)
#   renpy/common/00definitions.rpy:368   ImageDissolve(Tile("x.png"), 1.0, 256)
#       ⇒ 遮罩是任意 displayable，位置参数第三是 ramplen
#
# 实测纠偏（lint l1 原始报错）：say 语句的文本必须是真正的字符串字面量，
#   lab_sys u"..."  →  File "game/d_s1_props.rpy", line 342: expected statement.
# 原因：renpy/parser.py:1590 say_statement 走 l.string()，而 lexer 的 string()
# 正则不认 u 前缀（u"x" 被拆成 word `u` + 裸串），所以 u 前缀只能用在
# `$` 行 / init python 里，不能用在 say、menu、jump 之类的语句文本槽位。
# =====================================================================

init -800 python:

    def d_s1_trans_probe(tag, T, delay, old=u"d_s1_sc_a", new=u"d_s1_sc_b", mid=0.45):
        """通用转场探针：拍 前 / 中途 / 后 三张，并记录转场是否真在跑。"""
        try:
            renpy.scene(u"master")
            renpy.show(old)
            renpy.pause(0.45)
            d_s1_shot(str(tag) + u"_before")
            renpy.transition(T, always=True)
            renpy.scene(u"master")
            renpy.show(new)
            renpy.pause(delay * mid)
            d_s1_shot(str(tag) + u"_mid")
            d_s1_log(u"ONGOING|{}_mid|{!r}".format(tag, renpy.get_ongoing_transition()))
            d_s1_fps(str(tag) + u"_mid")
            renpy.pause(delay * 0.85)
            d_s1_shot(str(tag) + u"_end")
            d_s1_log(u"ONGOING|{}_end|{!r}".format(tag, renpy.get_ongoing_transition()))
            d_s1_fps(str(tag) + u"_end")
        except Exception as e:
            d_s1_log(u"PROBE|{}|EXC|{}: {}".format(tag, type(e).__name__, str(e)[:600]))
        return

    def d_s1_probe(tag, factory, delay, mid=0.45):
        """先构造后探测：构造失败（形参不对）只记日志，不炸整条探针链。"""
        try:
            T = factory()
        except Exception as e:
            d_s1_log(u"BUILD|{}|ERR|{}: {}".format(tag, type(e).__name__, str(e)[:500]))
            return
        d_s1_trans_probe(tag, T, delay, mid=mid)

    # MoveTransition 专用：同一个 tag 换位置，看引擎是否真的"搬"过去
    def d_s1_move_probe(tag, T, delay, at_old, at_new, name=u"d_s1_ball"):
        try:
            renpy.scene(u"master")
            renpy.show(u"d_s1_bg_black")
            renpy.show(name, at_list=[at_old])
            renpy.pause(0.45)
            d_s1_shot(str(tag) + u"_before")
            renpy.transition(T, always=True)
            renpy.show(name, at_list=[at_new])
            renpy.pause(delay * 0.45)
            d_s1_shot(str(tag) + u"_mid")
            renpy.pause(delay * 0.85)
            d_s1_shot(str(tag) + u"_end")
        except Exception as e:
            d_s1_log(u"PROBE|{}|EXC|{}: {}".format(tag, type(e).__name__, str(e)[:600]))
        return

    def d_s1_move_probe_b(tag, factory, delay, at_old, at_new, name=u"d_s1_ball"):
        try:
            T = factory()
        except Exception as e:
            d_s1_log(u"BUILD|{}|ERR|{}: {}".format(tag, type(e).__name__, str(e)[:500]))
            return
        d_s1_move_probe(tag, T, delay, at_old, at_new, name)


# 官方 move_transitions 工厂：一次生成 d_s1_glide / d_s1_glidein* / d_s1_glideout*
init -600 python:
    define.move_transitions("d_s1_glide", 0.6, _warper.ease)


# =====================================================================
# 场景靶与小球
# =====================================================================
init -700:

    image d_s1_sc_a = Fixed(Solid("#0d2a44"), Text("A", size=520, color="#8fd3ff", xalign=0.5, yalign=0.45), Text("OLD 旧场景", size=36, color="#e8e8e8", xalign=0.5, yalign=0.88), xsize=1280, ysize=720)
    image d_s1_sc_b = Fixed(Solid("#3a1220"), Text("B", size=520, color="#ffd28f", xalign=0.5, yalign=0.45), Text("NEW 新场景", size=36, color="#e8e8e8", xalign=0.5, yalign=0.88), xsize=1280, ysize=720)
    image d_s1_ball = Fixed(Solid("#ffe14d"), Text("BALL", size=22, color="#241a00", xalign=0.5, yalign=0.5), xsize=140, ysize=140)

    # AlphaDissolve 专用动画遮罩：实测证明 AlphaDissolve 的 render 里
    # operation_complete 是个常数 0.5（transition.py:700），不随 st 变，
    # 推进完全靠“遮罩自己随时间变”⇒ 静态遮罩会得到全程不变的合成图。
    # 纠偏：ATL 顶层没有 add 语句（lint 报“ATL statement contains two expressions
    # in a row”），要装子 displayable 必须走 contains: 块。
    image d_s1_mask_anim:
        xsize 1280
        ysize 720
        alpha 0.0
        linear 3.0 alpha 1.0
        contains:
            Solid("#ffffff")

    transform d_s1_pos_a:
        pos (180, 260)

    transform d_s1_pos_b:
        pos (980, 520)

    # 自定义 ATL 转场：带 delay + contains 的 transform，官方 Swing 就是这个形态
    # （对照 00definitions.rpy:370 的 Swing，这里加一个官方没有的角度参数）
    # 注意：ATL 的属性值是 lexer.simple_expression 现场收集的"表达式文本"，
    # 括号/运算符/函数调用都可以，但 if/else 这类 ATL 关键字会把收集打断，
    # 所以角度必须在 transform 形参里就算好，不能在 ATL 里写三元式。
    transform d_s1_fx_flip(delay=1.0, ax=0.0, ay=90.0):
        delay delay

        contains:
            perspective True
            events False
            matrixtransform RotateMatrix(0.0, 0.0, 0.0)
            linear (delay / 2.0) matrixtransform RotateMatrix(-ax, -ay, 0.0)

        contains:
            perspective True
            matrixtransform RotateMatrix(ax, ay, 0.0)
            linear (delay / 2.0) matrixtransform RotateMatrix(0.0, 0.0, 0.0)


# =====================================================================
# 探针
# =====================================================================

# ---- Swing（内置 3D 翻面）----
label d_s1_t_swing:
    $ d_s1_hud(u"Swing 默认：绕 Y 轴翻面 1.0s")
    $ d_s1_probe(u"swing", lambda: Swing(), 1.0)
    lab_sys "d_s1 Swing 默认已拍"
    return

label d_s1_t_swing_variants:
    $ d_s1_hud(u"Swing vertical / reverse / background / flatten=False / delay=2 / angle(不存在)")
    $ d_s1_probe(u"swing_v", lambda: Swing(vertical=True), 1.0)
    $ d_s1_probe(u"swing_rev", lambda: Swing(reverse=True), 1.0)
    $ d_s1_probe(u"swing_bg", lambda: Swing(background=u"#ff00ff"), 1.0)
    $ d_s1_probe(u"swing_flat0", lambda: Swing(flatten=False), 1.0)
    $ d_s1_probe(u"swing_d2", lambda: Swing(delay=2.0), 2.0, mid=0.30)
    $ d_s1_probe(u"swing_angle_kw", lambda: Swing(angle=45.0), 1.0)
    lab_sys "d_s1 Swing 变体已拍"
    return

# ---- Pixellate ----
label d_s1_t_pixellate:
    $ d_s1_hud(u"Pixellate(time, steps)：steps 是否必填；5 vs 32 vs time_warp")
    $ d_s1_probe(u"pix_no_steps", lambda: Pixellate(1.0), 1.0)
    $ d_s1_probe(u"pix5", lambda: Pixellate(1.0, 5), 1.0)
    $ d_s1_probe(u"pix32", lambda: Pixellate(1.0, 32), 1.0)
    $ d_s1_probe(u"pix_timewarp", lambda: Pixellate(1.2, 12, time_warp=_warper.ease), 1.2)
    lab_sys "d_s1 Pixellate 已拍"
    return

# ---- ImageDissolve（遮罩转场）----
label d_s1_t_imagedissolve:
    $ d_s1_hud(u"ImageDissolve(遮罩=任意 displayable, time, ramplen)")
    $ d_s1_try(u"id_solid_mask_build", lambda: ImageDissolve(Solid(u"#808080"), 1.0, 8))
    $ d_s1_try(u"id_tile_mask_build", lambda: ImageDissolve(Tile(u"d_s1_mask_saw64"), 1.0, 8))
    $ d_s1_try(u"id_ramptype_normal", lambda: ImageDissolve(u"d_s1_mask_saw", 1.0, 8, ramptype=u"normal"))
    $ d_s1_try(u"id_ramp_kwarg", lambda: ImageDissolve(u"d_s1_mask_saw", 1.0, 8, ramp=4))
    $ d_s1_try(u"id_bad_mask_build", lambda: ImageDissolve(u"d_s1_no_such_image_at_all", 1.0, 8))
    $ d_s1_probe(u"id_saw_r8", lambda: ImageDissolve(u"d_s1_mask_saw", 1.4, 8), 1.4)
    $ d_s1_probe(u"id_saw_r64", lambda: ImageDissolve(u"d_s1_mask_saw", 1.4, 64), 1.4)
    $ d_s1_probe(u"id_ramp_r8", lambda: ImageDissolve(u"d_s1_mask_ramp", 1.4, 8), 1.4)
    $ d_s1_probe(u"id_saw_rev", lambda: ImageDissolve(u"d_s1_mask_saw", 1.4, 8, reverse=True), 1.4)
    $ d_s1_probe(u"id_tile64", lambda: ImageDissolve(Tile(u"d_s1_mask_saw64"), 1.4, 8), 1.4)
    $ d_s1_probe(u"id_solid", lambda: ImageDissolve(Solid(u"#808080"), 1.4, 8), 1.4)
    $ d_s1_probe(u"id_bad_mask", lambda: ImageDissolve(u"d_s1_no_such_image_at_all", 1.0, 8), 1.0)
    lab_sys "d_s1 ImageDissolve 已拍"
    return

label d_s1_t_imagedissolve_ramptype:
    $ d_s1_hud(u"ImageDissolve ramptype 是否还起作用（linear vs 乱填 vs fit/box）")
    $ d_s1_probe(u"id_rt_linear", lambda: ImageDissolve(u"d_s1_mask_saw", 1.4, 8, ramptype=u"linear"), 1.4)
    $ d_s1_probe(u"id_rt_junk", lambda: ImageDissolve(u"d_s1_mask_saw", 1.4, 8, ramptype=u"totally_bogus"), 1.4)
    $ d_s1_probe(u"id_fit_box", lambda: ImageDissolve(u"d_s1_mask_saw", 1.4, 8, fit=True, box=False), 1.4)
    lab_sys "d_s1 ImageDissolve ramptype 对照已拍"
    return

# ---- AlphaDissolve ----
label d_s1_t_alphadissolve:
    $ d_s1_hud(u"AlphaDissolve(遮罩控制 alpha 坡, delay) 各形参存亡")
    $ d_s1_try(u"ad_default", lambda: AlphaDissolve(u"d_s1_mask_ramp", 1.0))
    $ d_s1_try(u"ad_fuzzy", lambda: AlphaDissolve(u"d_s1_mask_ramp", 1.0, fuzzy=True))
    $ d_s1_try(u"ad_add_sizes", lambda: AlphaDissolve(u"d_s1_mask_ramp", 1.0, add_sizes=True))
    $ d_s1_try(u"ad_time_warp", lambda: AlphaDissolve(u"d_s1_mask_ramp", 1.0, time_warp=_warper.ease))
    $ d_s1_try(u"ad_mipmap", lambda: AlphaDissolve(u"d_s1_mask_ramp", 1.0, mipmap=True))
    $ d_s1_probe(u"ad_ramp", lambda: AlphaDissolve(u"d_s1_mask_ramp", 1.4), 1.4)
    $ d_s1_probe(u"ad_saw", lambda: AlphaDissolve(u"d_s1_mask_saw", 1.4), 1.4)
    $ d_s1_probe(u"ad_rev", lambda: AlphaDissolve(u"d_s1_mask_ramp", 1.4, reverse=True), 1.4)
    lab_sys "d_s1 AlphaDissolve 已拍"
    return

# ---- CropMove / PushMove ----
label d_s1_t_cropmove:
    $ d_s1_hud(u"CropMove 内置 mode 逐个真实效果 + custom 全参")
    $ d_s1_try(u"cm_bogus_mode_build", lambda: CropMove(1.0, u"totally_bogus"))
    $ d_s1_try(u"cm_custom_no_args_build", lambda: CropMove(1.0, u"custom"))
    $ d_s1_try(u"cm_custom_full_build", lambda: CropMove(1.0, u"custom",
                                                        startcrop=(0.0, 0.0, 1.0, 1.0), startpos=(0.0, 0.0),
                                                        endcrop=(0.5, 0.5, 1.0, 1.0), endpos=(0.5, 0.5)))
    $ d_s1_probe(u"cm_wipeleft", lambda: CropMove(1.0, u"wipeleft"), 1.0)
    $ d_s1_probe(u"cm_slideright", lambda: CropMove(1.0, u"slideright"), 1.0)
    $ d_s1_probe(u"cm_slideawayup", lambda: CropMove(1.0, u"slideawayup"), 1.0)
    $ d_s1_probe(u"cm_irisout", lambda: CropMove(1.0, u"irisout"), 1.0)
    $ d_s1_probe(u"cm_irisin", lambda: CropMove(1.0, u"irisin"), 1.0)
    $ d_s1_probe(u"cm_bogus_mode", lambda: CropMove(1.0, u"totally_bogus"), 1.0)
    $ d_s1_probe(u"cm_custom", lambda: CropMove(1.2, u"custom",
                                                startcrop=(0.0, 0.0, 1.0, 1.0), startpos=(0.0, 0.0),
                                                endcrop=(0.0, 0.0, 0.35, 0.35), endpos=(0.65, 0.65)), 1.2)
    lab_sys "d_s1 CropMove 已拍"
    return

label d_s1_t_pushmove:
    $ d_s1_hud(u"PushMove 推入式（新旧场景同向平移）")
    $ d_s1_probe(u"pm_right", lambda: PushMove(1.0, u"pushright"), 1.0)
    $ d_s1_probe(u"pm_up", lambda: PushMove(1.0, u"pushup"), 1.0)
    lab_sys "d_s1 PushMove 已拍"
    return

# ---- MoveTransition ----
label d_s1_t_movetransition_enterleave:
    $ d_s1_hud(u"MoveTransition(delay, enter=, leave=)")
    $ d_s1_probe(u"mt_el", lambda: MoveTransition(1.0, enter=offscreenleft, leave=offscreenright), 1.0)
    $ d_s1_probe(u"mt_el_warp", lambda: MoveTransition(1.2, enter=offscreenleft, leave=offscreenright,
                                                       enter_time_warp=_warper.ease), 1.2)
    $ d_s1_probe(u"mt_irisin", lambda: MoveTransition(1.0, enter=irisin, leave=irisout), 1.0)
    lab_sys "d_s1 MoveTransition enter/leave 已拍"
    return

label d_s1_t_movetransition_move:
    $ d_s1_hud(u"MoveTransition 只搬位置变了的同一 tag（官方限制）")
    $ d_s1_move_probe(u"mtm_plain", MoveTransition(1.0), 1.0, d_s1_pos_a, d_s1_pos_b)
    $ d_s1_move_probe_b(u"mtm_ease", lambda: MoveTransition(1.0, time_warp=_warper.ease), 1.0,
                        d_s1_pos_a, d_s1_pos_b)
    $ d_s1_move_probe_b(u"mtm_layers", lambda: MoveTransition(1.0, layers=[u"master", u"screens"]), 1.0,
                        d_s1_pos_a, d_s1_pos_b)
    lab_sys "d_s1 MoveTransition 位移搬运已拍"
    return

label d_s1_t_move_family:
    $ d_s1_hud(u"define.move_transitions 工厂一次生成一族")
    $ d_s1_log(u"MTFAM|names={}".format(sorted(n for n in dir(renpy.store) if n.startswith(u"d_s1_glide"))))
    $ d_s1_move_probe_b(u"glide", lambda: d_s1_glide, 0.6, d_s1_pos_a, d_s1_pos_b)
    $ d_s1_move_probe_b(u"glide_inleft", lambda: d_s1_glideinleft, 0.6, d_s1_pos_a, d_s1_pos_b)
    $ d_s1_move_probe_b(u"glide_outbottom", lambda: d_s1_glideoutbottom, 0.6, d_s1_pos_a, d_s1_pos_b)
    lab_sys "d_s1 move_transitions 家族已拍"
    return

# ---- 自定义 ATL 转场 ----
label d_s1_t_atl_custom:
    $ d_s1_hud(u"自定义 ATL 转场（transform + delay + contains + RotateMatrix 带角度）")
    $ d_s1_probe(u"atl_fx", lambda: d_s1_fx_flip(delay=1.2, ay=75.0), 1.2)
    $ d_s1_probe(u"atl_fx_v", lambda: d_s1_fx_flip(delay=1.2, ax=75.0), 1.2)
    $ d_s1_probe(u"atl_fx_180", lambda: d_s1_fx_flip(delay=1.4, ay=180.0), 1.4)
    lab_sys "d_s1 自定义 ATL 转场已拍"
    return

# ---- 内置转场清单真值 ----
label d_s1_t_inventory:
    $ d_s1_hud(u"内置转场清单（store 里真存在的）")
    $ d_s1_try(u"inventory", lambda: d_s1_log(u"TRANSITIONS|" + u", ".join(d_s1_list_transitions())))
    $ d_s1_sig(u"Swing", Swing)
    $ d_s1_sig(u"dissolve", dissolve)
    lab_sys "d_s1 转场清单已落盘"
    return


init -800 python:

    def d_s1_now():
        """一手纠偏（实测 2026-09-10）：脚本命名空间里的 renpy 就是 renpy.exports
        （见 renpy/exports/__init__.py:22-23 的原注释），而该文件第 31 行有一句
        `import time` → renpy.time 拿到的是标准库 time 模块，根本不存在 renpy.time()
        这个函数：调它必报
            TypeError: 'module' object is not callable. Did you mean: 'time.time(...)'?
        要拿真实时间只能自己 import time（renpy.exports 也没导出 get_time）。"""
        import time as _d_s1_time
        return _d_s1_time.time()

    def d_s1_slowmid(tag, factory, delay, old=u"d_s1_sc_a", new=u"d_s1_sc_b", shots=12, step=0.02):
        """慢放中间态取证（第二轮补，因第一轮的 mid/end 帧 MD5 完全相同）。

        为什么要慢放：转场进度是按真实帧时钟（interface.frame_time）算的，
        而“拍照”本身就要花掉几百毫秒（screenshot_to_bytes），上轮用 1.0s
        的转场 + “pause 一半再拍”的节奏，真实耗时已经 ≥ 转场时长 ⇒ mid 就是
        终态（renpy.get_ongoing_transition() 在 _mid 那一刻就已经是 None）。
        这轮把 delay 拉到 3.0s，并只靠每枪本身的真实耗时推进，把每张照片落在
        转场哪一段（frac）反算出来记录到日志。"""
        try:
            T = factory()
        except Exception as e:
            d_s1_log(u"BUILDMID|{}|ERR|{}: {}".format(tag, type(e).__name__, str(e)[:300]))
            return
        try:
            renpy.scene(u"master")
            renpy.show(old)
            renpy.pause(0.3)
            d_s1_shot(str(tag) + u"_s00_before")
            # 不能用 renpy.time()：它在脚本命名空间里是 stdlib 模块（见 d_s1_now 注）。
            t0 = d_s1_now()
            renpy.transition(T, always=True)
            renpy.scene(u"master")
            renpy.show(new)
            for i in range(shots):
                renpy.pause(step)
                el = d_s1_now() - t0
                frac = max(0.0, min(1.5, el / float(delay)))
                d_s1_log(u"SLOWMID|{}|shot={}|elapsed={:.3f}|frac={:.3f}|ongoing={!r}".format(
                    tag, i, el, frac, renpy.get_ongoing_transition() is not None))
                d_s1_shot(u"{}_s{:02d}_f{:03.0f}".format(tag, i, frac * 100))
            d_s1_log(u"SLOWMID|{}|final_elapsed={:.3f}|delay={:.2f}".format(tag, d_s1_now() - t0, delay))
        except Exception as e:
            d_s1_log(u"SLOWMID|{}|EXC|{}: {}".format(tag, type(e).__name__, str(e)[:400]))


# =====================================================================
# 慢放中间态探针（选题 3 的补测）
# =====================================================================
label d_s1_t_slowmid:
    $ d_s1_hud(u"慢放中间态：delay=3.0 连拍 7 枪")
    $ d_s1_slowmid(u"diss3", lambda: Dissolve(3.0), 3.0)
    $ d_s1_slowmid(u"pix5s", lambda: Pixellate(3.0, 5), 3.0)
    $ d_s1_slowmid(u"id8s", lambda: ImageDissolve(u"d_s1_mask_saw", 3.0, 8), 3.0)
    $ d_s1_slowmid(u"ad_s", lambda: AlphaDissolve(u"d_s1_mask_ramp", 3.0), 3.0)
    $ d_s1_slowmid(u"cmwipe", lambda: CropMove(3.0, u"wiperight"), 3.0)
    $ d_s1_slowmid(u"pmpush", lambda: PushMove(3.0, u"pushright"), 3.0)
    $ d_s1_slowmid(u"swing3", lambda: Swing(delay=3.0), 3.0)
    lab_sys "d_s1 慢放中间态已拍"
    return


init -800 python:

    # 第三轮取证：为什么上一轮 7 个家族 × 12 枪 = 84 张“中间帧”MD5 完全相同？
    # 一手结论（代码级）：顶层转场（ongoing_transition 的 key=None）在
    # renpy/display/core.py:1518-1532 的 end_transitions() 里会在“每次交互结束”时
    # 被**无条件删除**（不像按层转场那样先比 delay），而 renpy.pause() 本身就是一个
    # 会到期结束的交互 ⇒ 用 pause 分段 + screenshot 永远采不到转场中间帧，
    # 只能看到“瞬间切完”的终态。
    # 能撑住转场的只有 trans_pause 交互（with 语句，core.py:1473-1480，并会在
    # 2643-2649 给它塞一个 dismiss=[] 的 SayBehavior 防提前扣掉），所以中间帧只能
    # “从交互内部”抓：这里用 screen 的 timer 在 with 期间回调截图。
    _d_s1_mid_tag = u"none"
    _d_s1_mid_seq = 0
    _d_s1_tw_log = []

    def _d_s1_tw(t):
        """挂在 time_warp 上当“转场进度探器”：它每帧被调用一次，参数就是分数。"""
        _d_s1_tw_log.append(round(t, 4))
        return t

    def _d_s1_mid_reset(tag):
        global _d_s1_mid_tag, _d_s1_mid_seq
        _d_s1_mid_tag = tag
        _d_s1_mid_seq = 0
        return

    def _d_s1_mid_take():
        global _d_s1_mid_seq
        _d_s1_mid_seq += 1
        n = len(_d_s1_tw_log)
        last = _d_s1_tw_log[-1] if n else -1.0
        try:
            d_s1_log(u"MIDTAK|{}|seq={}|tw_n={}|frac={:.3f}|ongoing={!r}".format(
                _d_s1_mid_tag, _d_s1_mid_seq, n, last, renpy.get_ongoing_transition() is not None))
            d_s1_shot(u"m3_{}_g{:02d}_f{:03.0f}".format(_d_s1_mid_tag, _d_s1_mid_seq, last * 100))
        except Exception as e:
            d_s1_log(u"MIDTAK|{}|EXC|{}: {}".format(_d_s1_mid_tag, type(e).__name__, str(e)[:300]))
        return

    def d_s1_midflow(tag, T):
        try:
            _d_s1_mid_reset(tag)
            del _d_s1_tw_log[:]
            renpy.scene(u"master")
            renpy.show(u"d_s1_sc_a")
            renpy.pause(0.3)
            d_s1_shot(u"m3_" + tag + u"_before")
            renpy.show_screen(u"d_s1_mid_scr")
            renpy.with_statement(T)
            renpy.hide_screen(u"d_s1_mid_scr")
            d_s1_log(u"MIDFLOW|{}|shots={}|tw_n={}|tw_head={!r}".format(
                tag, _d_s1_mid_seq, len(_d_s1_tw_log), _d_s1_tw_log[:10]))
            d_s1_shot(u"m3_" + tag + u"_after")
        except Exception as e:
            d_s1_log(u"MIDFLOW|{}|EXC|{}: {}".format(tag, type(e).__name__, str(e)[:400]))
            try:
                renpy.hide_screen(u"d_s1_mid_scr")
                renpy.scene(u"master")
                renpy.show(u"d_s1_sc_a")
                renpy.pause(0.3)
            except Exception:
                pass
        return


screen d_s1_mid_scr():
    timer 0.35 action Function(_d_s1_mid_take)
    timer 0.7 action Function(_d_s1_mid_take)
    timer 1.05 action Function(_d_s1_mid_take)
    timer 1.4 action Function(_d_s1_mid_take)
    timer 1.75 action Function(_d_s1_mid_take)
    timer 2.1 action Function(_d_s1_mid_take)
    timer 2.45 action Function(_d_s1_mid_take)
    timer 2.8 action Function(_d_s1_mid_take)


label d_s1_t_midframe:
    $ d_s1_hud(u"with_statement + screen timer 中途抓拍（第三轮）")
    $ d_s1_sig(u"CropMove_sig", CropMove)
    $ d_s1_sig(u"AlphaDissolve_sig", AlphaDissolve)
    $ d_s1_midflow(u"diss", Dissolve(3.0, time_warp=_d_s1_tw))
    $ d_s1_midflow(u"pix", Pixellate(3.0, 8, time_warp=_d_s1_tw))
    $ d_s1_midflow(u"cm", CropMove(3.0, u"wiperight"))
    $ d_s1_midflow(u"ad", AlphaDissolve(u"d_s1_mask_ramp", 3.0))
    $ d_s1_midflow(u"swing", Swing(delay=3.0))
    lab_sys "d_s1 中途抓拍已拍"
    return


init -800 python:

    def d_s1_offline(tag, factory, delay, fracs=(0.05, 0.25, 0.5, 0.75, 0.95),
                     old=u"d_s1_sc_a", new=u"d_s1_sc_b"):
        """离线渲转场任意进度帧（第三轮结论：这才是唯一可靠的手法）。

        renpy.render_to_file(d, filename, width, height, st, at) 是官方 export
        （renpy/exports/displayexports.py:1520），st 可以任意给 ⇒ 不需要抓屏、
        不受 rpytest 交互模型限制。转场实例必须自己按引擎协议喂
        old_widget / new_widget（core.py:2548 用的是关键字参数，不是位置参数）。
        文件名是相对 config.basedir 的，所以图会落在工程根目录。"""
        try:
            T = factory()
        except Exception as e:
            d_s1_log(u"OFFBUILD|{}|ERR|{}: {}".format(tag, type(e).__name__, str(e)[:300]))
            return
        try:
            old_d = renpy.easy.displayable(old)
            new_d = renpy.easy.displayable(new)
            inst = T(old_widget=old_d, new_widget=new_d)
            d_s1_log(u"OFFBUILD|{}|ok|{}".format(tag, type(inst).__name__))
        except Exception as e:
            d_s1_log(u"OFFINST|{}|ERR|{}: {}".format(tag, type(e).__name__, str(e)[:300]))
            return
        for f in fracs:
            try:
                fn = u"d_s1_off_{}_f{:03.0f}.png".format(tag, f * 100)
                renpy.render_to_file(inst, fn, 1280, 720, st=f * delay)
                d_s1_log(u"OFFFRAME|{}|frac={:.2f}|file={}".format(tag, f, fn))
            except Exception as e:
                d_s1_log(u"OFFFRAME|{}|frac={:.2f}|ERR|{}: {}".format(tag, f, type(e).__name__, str(e)[:300]))
        return


label d_s1_t_offline:
    $ d_s1_hud(u"离线渲进度帧：renpy.render_to_file(T(inst), st=...)")
    $ d_s1_offline(u"diss", lambda: Dissolve(3.0), 3.0)
    $ d_s1_offline(u"pix", lambda: Pixellate(3.0, 5), 3.0)
    $ d_s1_offline(u"id", lambda: ImageDissolve(u"d_s1_mask_saw", 3.0, 8), 3.0)
    $ d_s1_offline(u"ad", lambda: AlphaDissolve(u"d_s1_mask_ramp", 3.0), 3.0)
    $ d_s1_offline(u"cm", lambda: CropMove(3.0, u"wiperight"), 3.0)
    $ d_s1_offline(u"pm", lambda: PushMove(3.0, u"pushright"), 3.0)
    $ d_s1_offline(u"swing", lambda: Swing(delay=3.0), 3.0)
    $ d_s1_offline(u"adanim", lambda: AlphaDissolve(u"d_s1_mask_anim", 3.0), 3.0)
    $ d_s1_offline(u"fade", lambda: Fade(1.5, 0.0, 1.5, color=u"#000"), 3.0)
    lab_sys "d_s1 离线进度帧已拍"
    return


init -800 python:

    def d_s1_list_transitions():
        """凡是继承 Transition / MoveTransition 的 store 名字，全部列出来。"""
        import renpy.display.transition as _d_s1_tr
        import renpy.display.movetransition as _d_s1_mt
        names = []
        for k, v in sorted(renpy.store.__dict__.items()):
            try:
                cls = getattr(v, "callable", v)
                if isinstance(cls, type) and issubclass(cls, _d_s1_tr.Transition):
                    names.append(k)
                elif isinstance(cls, type) and issubclass(cls, _d_s1_mt.MoveTransition):
                    names.append(k)
                elif isinstance(v, (_d_s1_tr.Transition, _d_s1_mt.MoveTransition)):
                    names.append(k)
            except Exception:
                continue
        return names
