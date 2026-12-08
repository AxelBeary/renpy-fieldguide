# =====================================================================
# bl_probe.rpy —— B 站选题回炉实测（主代理自采批次 2026-10-23）
#
# 领地：bl_* 前缀（主代理自采）。读数一律 print 到 stdout，形如 BL|标签|值。
# 跑法：pwsh 里 <RenPySDK>\lib\py3-windows-x86_64\python.exe <RenPySDK>\renpy.py
#       <本工程> --savedir <私有目录> test bl
# 判据：只认 BL| 哨兵行（退出码与 Status 在该通道不携带成败）。
#
# 纪律（本区已登记）：
#  ⛔ 定义 label start（与宿主撞名＝解析期报错，主菜单都到不了）
#  ⛔ 把 renpy.quit()/Jump 一类控制流包进 try（引擎靠抛异常收尾）
#  ⛔ 用 bytes>N 判取料成功；⛔ 用 screenshot 当证据帧（逐像素回归语义）
#  ⛔ 把 config.periodic_callbacks 常驻注册（会污染别队的跑批）→ 用 bl_watch_start/stop 成对包
# =====================================================================

init python:

    BL_SINK = None

    def bl_sink():
        """读数落点：私有 savedir 下的增量件（stdout 在无头通道不可靠）。"""
        global BL_SINK
        if BL_SINK is None:
            import os as _os
            BL_SINK = _os.path.join(renpy.config.savedir, "bl-readings.txt")
            try:
                # ⛔ "w"：MainMenu/重启会清 store，BL_SINK 复位后一次 "w" 把前面几臂读数整段截掉（本批实撞）
                with open(BL_SINK, "a", encoding="utf-8") as f:
                    f.write("BL|BOOT|savedir=%s\n" % renpy.config.savedir)
                    f.flush()
            except Exception as e:
                print("BL|SINK_FAIL|%r" % (e,))
        return BL_SINK

    def bl_rec(tag, val):
        """读数同时落盘（flush）与 print；异常也如实报，⛔ 静默归零。"""
        line = "BL|%s|%r" % (tag, val)
        try:
            with open(bl_sink(), "a", encoding="utf-8") as f:
                f.write(line + "\n")
                f.flush()
        except Exception as e:
            line += " [SINK_EXC=%r]" % (e,)
        print(line)

    def bl_beat(where):
        """动作前心跳：判"卡在哪一步"只认这条，⛔ 靠退出码猜。"""
        bl_rec("BEAT", where)

    def bl_probe(tag, fn):
        """跑一个取值并打印；抛异常则打印异常原文（判"写死键不报错"靠这条）。"""
        try:
            bl_rec(tag, fn())
        except Exception as e:
            bl_rec(tag, "EXC=%s:%s" % (type(e).__name__, e))

    # ---- 说话人回调：计数与实参清点 ----
    bl_cb_hits = {}

    def bl_cb_all(*a, **kw):
        bl_cb_hits["all"] = bl_cb_hits.get("all", 0) + 1
        kw["seen_keys"] = sorted(kw.keys())
        kw["args_len"] = len(a)
        bl_cb_hits.setdefault("all_kw", (sorted(kw.keys()), len(a), tuple(a)))
        return None

    def bl_cb_char(*a, **kw):
        bl_cb_hits["char"] = bl_cb_hits.get("char", 0) + 1
        return None

    def bl_cb_cfg(*a, **kw):
        bl_cb_hits["cfg"] = bl_cb_hits.get("cfg", 0) + 1
        return None

    def bl_cb_dup(*a, **kw):
        bl_cb_hits["dup"] = bl_cb_hits.get("dup", 0) + 1
        return None

    def bl_hits_reset():
        global bl_cb_hits
        bl_cb_hits = {}
        return None

    def bl_hits_get():
        return dict(bl_cb_hits)

    # ---- 限时菜单：记菜单起始时刻与 timer 触发时刻 ----
    bl_time_marks = {}

    def bl_mark(name):
        import time as _t
        bl_time_marks[name] = _t.time()
        return None

    def bl_marks_get():
        return dict(bl_time_marks)

    def bl_timer_fired():
        import time as _t
        bl_time_marks["fired"] = _t.time()
        renpy.jump("bl_timer_after")

    # ---- CTC 采样：抓屏上实际渲染的文本（一手通道＝tts root） ----
    bl_ctc_samples = []

    def bl_ctc_sample():
        try:
            t = renpy.display.tts.root._tts_all(True)
            hits = [m for m in ("CTCLAST", "CTCPAUSE", "CTCTIMED") if m in t]
            if hits:
                bl_ctc_samples.append(",".join(hits))
        except Exception as e:
            bl_ctc_samples.append("EXC=%s" % type(e).__name__)
        return None

    def bl_watch_start():
        if bl_ctc_sample not in config.periodic_callbacks:
            config.periodic_callbacks.append(bl_ctc_sample)
        return None

    def bl_watch_stop():
        while bl_ctc_sample in config.periodic_callbacks:
            config.periodic_callbacks.remove(bl_ctc_sample)
        return None

    def bl_ctc_samples_get():
        return list(bl_ctc_samples)

    def bl_ctc_samples_reset():
        global bl_ctc_samples
        bl_ctc_samples = []
        return None


define bl_c_plain = Character("甲")
define bl_c_cb = Character("乙", callback=bl_cb_char)
define bl_ctc = Character(
    "丙",
    ctc=Text("<<CTCLAST>>"),
    ctc_pause=Text("<<CTCPAUSE>>"),
    ctc_timedpause=Text("<<CTCTIMED>>"),
)

default bl_speaker = None

screen bl_timer_scr():
    timer 1.5 action Function(bl_timer_fired)


# ---------------------------------------------------------------------
# 1) 静态读数：config/preferences/Character 默认值现读 + 死键实试 + 假名 hasattr 清点
# ---------------------------------------------------------------------
label bl_static:

    python:
        import inspect
        bl_probe("version", lambda: renpy.version())
        bl_probe("sdk_build", lambda: renpy.version_string)
        bl_probe("char_attr_keys", lambda: sorted([k for k in vars(bl_c_plain).keys()
                                                   if ("ctc" in k or "slow" in k or "all_at" in k)]))
        bl_probe("char_attrs", lambda: {k: vars(bl_c_plain)[k] for k in vars(bl_c_plain)
                                        if ("ctc" in k or "slow" in k or "all_at" in k)})
        bl_probe("char_sig_defaults", lambda: {k: str(v.default) for k, v
                                               in inspect.signature(renpy.character.Character.__init__).parameters.items()
                                               if k in ("ctc", "ctc_pause", "ctc_timedpause", "ctc_position",
                                                        "slow", "slow_abortable", "all_at_once", "callback")})
        bl_probe("pref_text_cps", lambda: preferences.text_cps)
        bl_probe("cfg_skipping", lambda: config.skipping)
        bl_probe("cfg_allow_skipping", lambda: config.allow_skipping)
        bl_probe("cfg_skip_delay", lambda: config.skip_delay)
        bl_probe("cfg_auto_choice_delay", lambda: config.auto_choice_delay)
        bl_probe("cfg_modal_blocks_timer", lambda: config.modal_blocks_timer)
        bl_probe("cfg_dismiss_blocking_transitions", lambda: config.dismiss_blocking_transitions)
        bl_probe("cfg_say_allow_dismiss", lambda: config.say_allow_dismiss)
        bl_probe("cfg_say_layer", lambda: config.say_layer)
        bl_probe("cfg_scene_clears_layer_at_list", lambda: config.scene_clears_layer_at_list)
        bl_probe("cfg_character_callback", lambda: config.character_callback)
        bl_probe("cfg_all_character_callbacks", lambda: list(config.all_character_callbacks))
        bl_probe("cfg_fast_skipping", lambda: config.fast_skipping)
        bl_probe("cfg_skip_during_text", lambda: config.skip_during_text)
        bl_probe("cfg_enter_skipping_transition", lambda: config.enter_skipping_transition)
        bl_probe("cfg_skip_after_read", lambda: config.skip_after)
        bl_probe("pref_skip_unseen", lambda: preferences.skip_unseen)
        bl_probe("pref_transitions", lambda: preferences.transitions)
        bl_probe("pref_rollback_sides", lambda: (preferences.desktop_rollback_side,
                                                preferences.mobile_rollback_side,
                                                config.enable_rollback_side,
                                                config.rollback_side_size))
        bl_probe("cfg_keymap_dismiss", lambda: (config.keymap.get("dismiss"),
                                               config.keymap.get("dismiss_unfocused"),
                                               config.keymap.get("dismiss_hard_pause")))
        bl_probe("store_dismiss_pause", lambda: store._dismiss_pause)
        bl_probe("store_skipping_flag", lambda: store._skipping)

        for nm in ("get_saved", "get_save_time", "newest_slot", "slot_mtime",
                   "slot_json", "rename_save", "unlink_save", "save_signature",
                   "list_saved_games", "get_image", "image_exists", "has_image",
                   "get_showing_tags", "showing", "last_say"):
            bl_probe("exports." + nm, lambda nm=nm: hasattr(renpy, nm))
        for cn in ("FileAction", "FileSave", "FileLoad", "FileDelete", "FileNewest",
                   "FileSlotName", "FilePageName", "FileSaveName", "FileTime",
                   "FileJson", "FileCurrentPage", "FileUsedSlots", "QuickSave",
                   "SaveSlotName", "SlotName", "FileLatest", "FileRollback",
                   "PageNameUp", "RestartInteraction", "ToggleTextCps", "FileTakeScreenshot"):
            bl_probe("action." + cn, lambda cn=cn: hasattr(store, cn))

        bl_probe("deadkey_allow_slow_text_write", lambda: setattr(config, "allow_slow_text", False))
        bl_probe("deadkey_skip_after_write", lambda: setattr(config, "skip_after", 5))
        bl_probe("deadkey_enter_skipping_transition_write",
                 lambda: setattr(config, "enter_skipping_transition", "Dissolve(0.5)"))
        bl_probe("deadkey_more_text_write", lambda: setattr(gui, "more_text", "x"))
        bl_probe("deadkey_save_suffix_write", lambda: setattr(config, "save_suffix", "-x"))
        bl_probe("deadkey_readback", lambda: (config.allow_slow_text, config.skip_after,
                                             config.save_suffix))
        bl_probe("sig_save", lambda: str(inspect.signature(renpy.save)))
        bl_probe("sig_newest_slot", lambda: str(inspect.signature(renpy.newest_slot)))
        bl_probe("sig_rename_save", lambda: str(inspect.signature(renpy.rename_save)))
        bl_probe("sig_unlink_save", lambda: str(inspect.signature(renpy.unlink_save)))
        bl_probe("sig_get_transition", lambda: str(inspect.signature(renpy.get_transition)))
        bl_probe("sig_transition", lambda: str(inspect.signature(renpy.transition)))
        bl_probe("save_kwarg_name_reject", lambda: renpy.save("blprobe-namekwarg", name="x"))

    "静态读数已打完"
    return


# ---------------------------------------------------------------------
# 2) 存档槽位：最新档判据 / 改名 / 删除 / 并列 mtime 取谁
# ---------------------------------------------------------------------
label bl_saves:

    python:
        bl_probe("newest_before", lambda: renpy.newest_slot())
        bl_probe("save_1", lambda: renpy.save("1-save"))
        bl_probe("mtime_1", lambda: renpy.slot_mtime("1-save"))
        bl_probe("save_2", lambda: renpy.save("2-save"))
        bl_probe("mtime_2", lambda: renpy.slot_mtime("2-save"))
        bl_probe("newest_after_two", lambda: renpy.newest_slot())
        bl_probe("newest_regexp_digits", lambda: renpy.newest_slot(r"^\d+"))
        bl_probe("save_auto", lambda: renpy.save("auto-save"))
        bl_probe("save_quick", lambda: renpy.save("quick-save"))
        bl_probe("slots_present", lambda: [(s, renpy.slot_mtime(s)) for s in
                                          ("1-save", "2-save", "auto-save", "quick-save")])
        bl_probe("newest_with_auto_present", lambda: renpy.newest_slot())
        bl_probe("newest_negative_lookahead", lambda: renpy.newest_slot(r"^(?!auto-|quick-)\d"))
        bl_probe("save_extra_info", lambda: renpy.save("3-save", "自定义存档名"))
        bl_probe("json_3_savename", lambda: renpy.slot_json("3-save", "_save_name"))
        bl_probe("rename_save_slots", lambda: renpy.rename_save("3-save", "renamed-3"))
        bl_probe("json_after_rename", lambda: renpy.slot_json("renamed-3", "_save_name"))
        bl_probe("newest_after_rename", lambda: renpy.newest_slot())
        bl_probe("unlink_renamed", lambda: renpy.unlink_save("renamed-3"))
        bl_probe("json_after_unlink", lambda: renpy.slot_json("renamed-3", "_save_name"))
        bl_probe("newest_after_unlink", lambda: renpy.newest_slot())
        bl_probe("file_newest_run", lambda: renpy.run(FileNewest("1-save")))
        bl_probe("used_slots", lambda: FileUsedSlots())
        bl_probe("file_time_2", lambda: str(FileTime("2-save")))
        bl_probe("file_slot_name_1", lambda: str(FileSlotName(1, 5)))
        bl_probe("file_newest_type", lambda: type(store.FileNewest).__name__)
        bl_probe("file_newest_via_exports", lambda: type(renpy.exports.eval("FileNewest")).__name__)
        bl_probe("file_newest_call_direct", lambda: str(store.FileNewest("1-save")))
        bl_probe("save_data_keys", lambda: sorted((renpy.get_save_data("2-save") or {}).keys()))
        bl_probe("list_slots", lambda: renpy.list_slots() if hasattr(renpy, "list_slots") else "NOATTR")

    "存档槽位读数已打完"
    return


# ---------------------------------------------------------------------
# 3) 限时菜单：menu 阻塞期间 timer 到底推不推
# ---------------------------------------------------------------------
label bl_timer:

    $ bl_mark("menu_start")
    show screen bl_timer_scr

    menu:
        "选项一":
            $ bl_mark("clicked_1")
        "选项二":
            $ bl_mark("clicked_2")

    # timer 没在菜单期触发才会走到这里（两臂都收到同一收尾句，差异只看读数）
    hide screen bl_timer_scr
    $ bl_rec("timer_reached_after_menu", True)
    $ bl_rec("marks_no_fire", bl_marks_get())
    "限时菜单读数已打完"
    return

label bl_timer_after:

    hide screen bl_timer_scr
    $ _bl_m = bl_marks_get()
    $ bl_rec("timer_delta_during_menu", round(_bl_m["fired"] - _bl_m["menu_start"], 3) if ("fired" in _bl_m and "menu_start" in _bl_m) else "MISSING")
    $ bl_rec("timer_fired_inside_menu", "fired" in _bl_m)
    $ bl_rec("marks_after_fire", _bl_m)
    "限时菜单读数已打完"
    return


# ---------------------------------------------------------------------
# 4) 跳过快进与转场：with 在 fast 下到底进不进渲染队列
# ---------------------------------------------------------------------
label bl_skip:

    # ⚠ 采样点教训：`with` 语句自己会把转场消费掉，"with 之后读 get_transition()" 两臂都是
    # None ＝假阴性（上一趟就这么把对照组测没了）。本臂改量"这一趟交互真吃了多少秒"。
    $ import time as _bl_time
    $ bl_beat("skip_armA_fast")
    $ config.skipping = "fast"
    $ _bl_t0 = _bl_time.time()

    with Dissolve(3.0)

    $ _bl_t1 = _bl_time.time()
    $ bl_probe("armA_fast_with_elapsed_s", lambda: round(_bl_t1 - _bl_t0, 3))
    $ bl_probe("armA_pause_hard_return", lambda: renpy.pause(1.0, hard=True))
    $ bl_probe("armA_skipping_now", lambda: config.skipping)
    $ config.skipping = None
    $ bl_beat("skip_armB_normal")
    $ _bl_t2 = _bl_time.time()

    with Dissolve(3.0)

    $ _bl_t3 = _bl_time.time()
    $ bl_probe("armB_normal_with_elapsed_s", lambda: round(_bl_t3 - _bl_t2, 3))
    $ bl_beat("skip_armC_fast_force")
    $ config.skipping = "fast"
    $ _bl_t4 = _bl_time.time()

    "fast 态占位台词（前面没有 with，交互里跑）"

    $ _bl_t5 = _bl_time.time()
    $ bl_probe("armC_fast_say_elapsed_s", lambda: round(_bl_t5 - _bl_t4, 3))
    $ renpy.transition(Dissolve(3.0), always=True, force=True)
    $ bl_probe("armC_queued_read", lambda: renpy.get_transition())
    $ _bl_t6 = _bl_time.time()

    "fast 态占位台词二（force+always 入队后）"

    $ _bl_t7 = _bl_time.time()
    $ bl_probe("armD_fast_force_always_elapsed_s", lambda: round(_bl_t7 - _bl_t6, 3))
    $ config.skipping = None
    $ renpy.transition(Dissolve(3.0), always=True, force=True)
    $ _bl_t8 = _bl_time.time()

    "正常态占位台词三（同一 force+always 形制的对照组）"

    $ _bl_t9 = _bl_time.time()
    $ bl_probe("armE_normal_force_always_elapsed_s", lambda: round(_bl_t9 - _bl_t8, 3))
    $ bl_probe("transition_sig", lambda: str(__import__("inspect").signature(renpy.transition)))

    "跳过与转场读数已打完"
    return


# ---------------------------------------------------------------------
# 5) 说话人回调：形参里有没有 who、双挂计次、config.character_callback 被顶掉
# ---------------------------------------------------------------------
label bl_speaker:

    python:
        bl_hits_reset()
        config.character_callback = bl_cb_cfg
        config.all_character_callbacks.append(bl_cb_all)
        config.all_character_callbacks.append(bl_cb_dup)
        config.all_character_callbacks.append(bl_cb_dup)  # 故意重复注册，测去重

    bl_c_cb "回调型角色台词。"
    python:
        bl_rec("hits_after_cb_char_line", bl_hits_get())
        bl_rec("all_cb_kw", bl_cb_hits.get("all_kw"))

    bl_c_plain "普通角色台词。"
    python:
        bl_rec("hits_after_plain_line", bl_hits_get())

    $ bl_speaker = "written-in-python"
    narrator "旁白台词。"
    python:
        bl_rec("hits_after_narrator", bl_hits_get())
        bl_rec("showing_absent", renpy.showing("never-shown-tag"))
        bl_rec("showing_absent_is_false", renpy.showing("never-shown-tag") is False)
        bl_rec("get_showing_tags_master", renpy.get_showing_tags("master"))
        bl_rec("in_rollback_now", renpy.in_rollback())
        config.all_character_callbacks = [c for c in config.all_character_callbacks
                                          if c not in (bl_cb_all, bl_cb_dup)]
        config.character_callback = None
        bl_rec("callbacks_cleaned", (len(config.all_character_callbacks),
                                     config.character_callback))

    "说话人回调读数已打完"
    return


# ---------------------------------------------------------------------
# 6) CTC：出厂无提示 / {p}{w}{fast}{nw} 各走哪个槽 / 字符串被当图片名
# ---------------------------------------------------------------------
label bl_ctc:

    python:
        bl_ctc_samples_reset()
        bl_watch_start()
        renpy.game.preferences.text_cps = 0

    $ bl_beat("ctc_step_plain_say")
    "A 出厂默认角色，无 ctc。"
    $ bl_beat("ctc_step_p")
    "B {p} 中间页断。{p} 末段。"
    $ bl_beat("ctc_step_last")
    bl_ctc "C 末段应出 CTCLAST。"
    $ bl_beat("ctc_step_p2")
    bl_ctc "D {p} 中段应出 CTCPAUSE。{p} 末段应出 CTCLAST。"
    $ bl_beat("ctc_step_w")
    bl_ctc "E {w} 中段应出 CTCPAUSE。{p} 末段 CTCLAST。"
    $ bl_beat("ctc_step_wtimed")
    bl_ctc "F {w 0.4} 带延时中段应出 CTCTIMED。{p} 末段 CTCLAST。"
    $ bl_beat("ctc_step_fast")
    bl_ctc "G {fast} 抑制中段停。{fast} 末段 CTCLAST。"
    $ bl_beat("ctc_step_nw")
    bl_ctc "H {nw}不触发末段 CTCLAST。"
    $ bl_beat("ctc_step_end")

    python:
        bl_rec("ctc_samples", bl_ctc_samples_get())
        bl_watch_stop()

    python:
        # 字符串先查 image 前缀：无点号 → ImageReference（不是文字）
        bl_probe("easy_disp_no_dot", lambda: type(renpy.easy.displayable("▼")).__name__)
        bl_probe("easy_disp_with_dot", lambda: type(renpy.easy.displayable("x.png")).__name__)
        bl_probe("easy_disp_text_tag", lambda: type(renpy.easy.displayable("<<CTCLAST>>")).__name__)
        bl_probe("ctc_char_attr", lambda: [k for k in vars(bl_ctc) if "ctc" in k])
        bl_probe("ctc_char_vals", lambda: {k: vars(bl_ctc)[k] for k in vars(bl_ctc) if "ctc" in k})

    "CTC 读数已打完"
    return
