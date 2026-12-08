# =====================================================================
# bd_experiments.rpy —— B1-2/B1-3/B1-4 沙盒实证实验区
#
# 每个实验都设计成"能自动出结果"或"一眼能看出结果"，结论汇总在
# （未公开的内部台账）。证据标注体系见契约 §3.4。
#
# 实验清单：
#   1. CDM 硬约束炸法：Render 存 self 后 renpy.save() 会怎么炸（F-30.4）
#   2. define/default/$ 存档语义：官方 "only b and c will be saved" 实跑
#   3. config.save_json_callbacks + renpy.slot_json() 往返
#   4. config.after_load_callbacks 触发时机（含回调内 block_rollback）
#   5. gui.variant 判定顺序：config.variants 顺序 vs screen 定义顺序
#   6. 性能：renpy.redraw 续帧帧数对照 / canvas arc+ellipse 未实现 /
#      free_memory / maximum_framerate / get_refresh_rate / start_predict_screen
#   7. 译文膨胀弹性小样例（xmaximum + 字号分级）
#   8. alternate 长按/右键（触屏无 hover 的替代交互，B1-2）
#   9. NoRollback 类：回滚不回退其字段（B1-4）
# =====================================================================

# ---- 实验用 config（B 领地内 define，不碰 00shared）----
init python:

    def b_save_json_cb(d):
        # 往存档 JSON 元数据塞自定义字段（B1-4 实验 3）
        d["b_exp_meta"] = "written-by-team-B-save-json-callbacks"

    def b_after_load_cb():
        # 官方纪律：after_load 回调内必须 block_rollback（31 号 §4.4-③）
        renpy.block_rollback()
        store.b_exp_afterload_marker = "after_load_callback_ran"

    class BExpState(object):
        """define 出来的普通对象：字段改动不进存档（实验 2 的主角）。"""

        def __init__(self):
            self.value = 1

    class BRenderHolder(renpy.Displayable):
        """故意违规样本：把 Render 存到 self 上（实验 1）。"""

        def __init__(self):
            renpy.Displayable.__init__(self)
            self.r = None

        def render(self, width, height, st, at):
            r = renpy.Render(width, height)
            self.r = r          # ← 违规点：Render 进 self
            renpy.redraw(self, 0)
            return r

    class BFrameProbe(renpy.Displayable):
        """帧数探针：1 秒窗口内数 render 次数（实验 6 续帧对照）。"""

        def __init__(self, use_redraw=True):
            renpy.Displayable.__init__(self)
            self.use_redraw = use_redraw
            self.frames = 0
            self.done = False
            self.oldst = None
            self.canvas_results = {}

        def render(self, width, height, st, at):
            self.frames += 1
            if not self.canvas_results:
                # canvas 能力探测只在渲染上下文里做一次（B1-3）
                r0 = renpy.Render(64, 64)
                cv = r0.canvas()
                probes = [
                    ("circle", lambda: cv.circle((255, 255, 255, 255), (32, 32), 16)),
                    ("arc", lambda: cv.arc((255, 255, 255, 255), (8, 8, 48, 48), 0.0, 3.14)),
                    ("ellipse", lambda: cv.ellipse((255, 255, 255, 255), (8, 8, 48, 48))),
                    ("polygon", lambda: cv.polygon((255, 255, 255, 255), [(4, 4), (60, 8), (30, 58)])),
                    ("line", lambda: cv.line((255, 255, 255, 255), (4, 4), (60, 60))),
                ]
                for name, fn in probes:
                    try:
                        fn()
                        self.canvas_results[name] = "OK"
                    except Exception as e:
                        self.canvas_results[name] = type(e).__name__ + ": " + str(e)[:90]
            r = renpy.Render(width, height)
            tag = "续帧 ON" if self.use_redraw else "续帧 OFF"
            txt = renpy.render(Text("帧数探针（%s）正在计数 1 秒……" % tag,
                                    size=30, color="#e8e8e8"),
                               width, height, st, at)
            r.blit(txt, (60, height // 2 - 20))
            if self.oldst is None:
                self.oldst = st
            if st - self.oldst > 1.0 and not self.done:
                self.done = True
                renpy.timeout(0)
            if self.use_redraw and not self.done:
                renpy.redraw(self, 0)
            return r

        def event(self, ev, x, y, st):
            if self.done:
                return self.frames
            raise renpy.IgnoreEvent()

    class BNoRollState(renpy.python.NoRollback):
        """NoRollback 官方基类子类：字段不参与回滚（实验 9）。"""

        def __init__(self):
            self.value = 0

    def b_exp_sem_guard():
        """防死循环哨兵（实验 2）。count 挂在函数属性上：函数 pickle 走
        引用，属性既不进存档也不进回滚 —— load/rollback 都不会恢复它。"""
        pass

    b_exp_sem_guard.count = 0

    def b_exp_al_guard():
        """同上（实验 4 用）。"""
        pass

    b_exp_al_guard.count = 0

    # init 自测：NoRollback 基类存在且实例可 pickle（实验 9 的一部分）
    import pickle as b_exp_pickle
    _nr = BNoRollState()
    _nr.value = 5
    _nr2 = b_exp_pickle.loads(b_exp_pickle.dumps(_nr))
    assert _nr2.value == 5, "NoRollback 实例 pickle 往返失败"
    del _nr, _nr2

    # ---- init 阶段自动化实测（lint 启动即真跑，无需进入交互）----
    # 实验 1 的 pickle 半边：直接 pickle.dumps(Render)。renpy.save() 底层走
    # pickle（外加 rollback log 序列化）；交互版实验 1 测 save 全链路，这里
    # 先在 lint 可触达的 init 阶段拿报错原文，write_log 落 log.txt 留痕。
    def _b_exp_render_probe():
        try:
            r = renpy.Render(8, 8)
        except Exception as e:
            return "init 阶段 Render 构造即失败 → " + type(e).__name__ + ": " + str(e)[:120]
        try:
            b_exp_pickle.dumps(r)
            return "init 实测：Render(8,8) pickle.dumps 未炸（意外，须复核）"
        except Exception as e:
            return type(e).__name__ + ": " + str(e)[:160]

    store.b_exp_render_pickle_msg = _b_exp_render_probe()
    renpy.write_log("B-EXP render pickle: %s", store.b_exp_render_pickle_msg)

    # 实验 6 的 canvas 半边：init 阶段若 Render/canvas 可构造，lint 时即可
    # 拿到 arc / ellipse 未实现的报错原文（交互版实验 6 里有完整五探针）。
    def _b_exp_canvas_probe():
        try:
            r = renpy.Render(32, 32)
            cv = r.canvas()
        except Exception as e:
            return "init 阶段 Render/canvas 构造失败（探测留待交互实验 6）→ " + type(e).__name__ + ": " + str(e)[:110]
        out = {}
        for name, fn in [
            ("circle", lambda: cv.circle((255, 255, 255, 255), (16, 16), 8)),
            ("arc", lambda: cv.arc((255, 255, 255, 255), (4, 4, 24, 24), 0.0, 3.14)),
            ("ellipse", lambda: cv.ellipse((255, 255, 255, 255), (4, 4, 24, 24))),
        ]:
            try:
                fn()
                out[name] = "OK"
            except Exception as e:
                out[name] = type(e).__name__ + ": " + str(e)[:100]
        return "circle=%s · arc=%s · ellipse=%s" % (out["circle"], out["arc"], out["ellipse"])

    store.b_exp_canvas_init_msg = _b_exp_canvas_probe()
    renpy.write_log("B-EXP canvas probe: %s", store.b_exp_canvas_init_msg)

# ---- 实验用 store 变量（全 default，可 pickle）----
default b_exp_define_var = 1                 # 实验 2：define 不进存档
default b_exp_default_var = 1                # 实验 2：default 进存档
default b_exp_pickle_before = "not-run"      # 实验 1：渲染前存档结果
default b_exp_pickle_after = "not-run"       # 实验 1：渲染后存档结果
default b_exp_afterload_marker = "unset"     # 实验 4：after_load 回调产物
default b_exp_var_stage = 0                  # 实验 5：阶段
default b_exp_noroll_state = BNoRollState()  # 实验 9：NoRollback 对象
default b_exp_noroll_norm = 0                # 实验 9：普通对照变量
default b_exp_render_pickle_msg = "init 未执行"  # 实验 1：init 阶段 pickle(Render) 实测
default b_exp_canvas_init_msg = "init 未执行"    # 实验 6：init 阶段 canvas 探测结果

# define 对象：字段改动不进存档（实验 2 主角）
define b_exp_obj = BExpState()

# ---- 实验 1：CDM 硬约束炸法（Render 存 self）----
label b_exp_cdm_pickle:
    python:
        holder = BRenderHolder()
        # 样本 A：尚未渲染（self.r = None）→ 存档应不炸
        try:
            renpy.save("b_exp_holder_a", extra_info="render-holder-before")
            store.b_exp_pickle_before = "未炸（self.r=None 时可正常存档）"
        except Exception as e:
            store.b_exp_pickle_before = type(e).__name__ + ": " + str(e)[:120]
        # 样本 B：手动跑一帧 render（self.r = Render）→ 存档应炸
        try:
            holder.render(64, 64, 0.0, 0.0)
            renpy.save("b_exp_holder_b", extra_info="render-holder-after")
            store.b_exp_pickle_after = "未炸？（意外！Render 存 self 后 pickle 应失败）"
        except Exception as e:
            store.b_exp_pickle_after = type(e).__name__ + ": " + str(e)[:150]
    "实验 1（init 阶段直接 pickle(Render)，lint 启动即真跑）：[b_exp_render_pickle_msg]"
    "实验 1（交互内 renpy.save 全链路，渲染前 self.r=None）：[b_exp_pickle_before]"
    "实验 1（交互内 renpy.save 全链路，渲染后 self.r=Render）：[b_exp_pickle_after]"
    return

# ---- 实验 2：define / default / $ 三者存档语义（官方 "only b and c will be saved"）----
# 设计说明：不假设 renpy.load 的执行点恢复语义（跳回存档处 / 继续执行），
# 两种情形都接住，且用函数属性哨兵（不进存档不进回滚）打破潜在循环。
label b_exp_save_semantics:
    if b_exp_sem_guard.count == 0:
        $ b_exp_default_var = 111
        $ b_exp_define_var = 222
        $ b_exp_obj.value = 333
        "存档前内存值：default=[b_exp_default_var] · define=[b_exp_define_var] · obj.value=[b_exp_obj.value]。现在存档。"
        $ renpy.save("b_exp_sem", extra_info="save-semantics")
    # ↓ 从这里开始是重放路径：每次经过哨兵 +1（load/rollback 均不恢复它）
    $ b_exp_sem_guard.count += 1
    if b_exp_sem_guard.count == 1:
        $ b_exp_default_var = 999
        $ b_exp_define_var = 999
        $ b_exp_obj.value = 999
        "已全部改成 999（哨兵=1）。现在读档 b_exp_sem……"
        $ renpy.load("b_exp_sem")
        "【P3 路径】load 未跳转直接返回：default=[b_exp_default_var] · define=[b_exp_define_var] · obj.value=[b_exp_obj.value]（内存值未被恢复）"
        $ b_exp_sem_guard.count = 0
    else:
        "【读档回归】default=[b_exp_default_var] · define=[b_exp_define_var] · obj.value=[b_exp_obj.value] · 哨兵=[b_exp_sem_guard.count]"
        "预期：default 回到 111（default 进存档被恢复）；define 保持 999（不进存档）；obj.value 保持 999（define 对象字段改动不进存档）——官方原话 'only b and c will be saved'。"
        $ b_exp_sem_guard.count = 0
    return

# ---- 实验 3：save_json_callbacks + slot_json 往返 ----
label b_exp_save_json:
    python:
        renpy.save("b_exp_json", extra_info="json-meta-test")
        meta = renpy.slot_json("b_exp_json")
        store.b_json_meta = str(meta.get("b_exp_meta", "<missing>"))
        store.b_json_std = ", ".join(sorted(k for k in meta.keys() if not k.startswith("b_")))
    "slot_json 读回自定义字段 b_exp_meta = [b_json_meta]"
    "同一存档的标准字段：[b_json_std]"
    return

# ---- 实验 4：after_load_callbacks 触发时机 ----
# 与实验 2 同构：save 是 if 块最后一条（重放点=哨兵行），函数属性哨兵防死循环。
label b_exp_after_load:
    if b_exp_al_guard.count == 0:
        $ b_exp_al_guard.count = 1
        $ b_exp_afterload_marker = "before_load"
        $ renpy.save("b_exp_al", extra_info="after-load-test")
    $ b_exp_al_guard.count += 1
    if b_exp_al_guard.count == 1:
        "已存档（marker=before_load）。现在读档，config.after_load_callbacks 应把 marker 改掉……"
        $ renpy.load("b_exp_al")
        "【P3 路径】load 未跳转：marker=[b_exp_afterload_marker]（保持 before_load → 回调未触发，实验失效）"
        $ b_exp_al_guard.count = 0
    else:
        "【读档回归】b_exp_afterload_marker = [b_exp_afterload_marker]"
        "若为 after_load_callback_ran → renpy.load() 编程调用也触发 config.after_load_callbacks，且回调内 block_rollback 执行过。"
        $ b_exp_al_guard.count = 0
    return

# ---- 实验 9：NoRollback（回滚不回退其字段）----
# init 阶段已实测：renpy.python.NoRollback 基类存在，实例可 pickle 往返。
# 字段回滚行为无法在此自动化（编程 renpy.rollback 的重放语义难以可靠断言，
# 自动调用有死循环风险），标 ⚠️：给出人工验证步骤，见 tmp/b1-sandbox-findings.md。
label b_exp_noroll:
    "NoRollback 实验对象 b_exp_noroll_state.value 当前 = [b_exp_noroll_state.value]，对照变量 b_exp_noroll_norm = [b_exp_noroll_norm]。"
    $ b_exp_noroll_state.value = 7
    $ b_exp_noroll_norm = 7
    "已把两者都设为 7。人工验证步骤：①记下当前值；②按住 Ctrl 或滚轮向上回滚到本实验更早的对话；③再滚回来观察。"
    "预期（官方语义）：普通变量 b_exp_noroll_norm 会随回滚倒回，而 b_exp_noroll_state.value（NoRollback 子类）不参与回滚、保持 7。"
    "（人工验证后本值会留在内存：noroll=[b_exp_noroll_state.value] norm=[b_exp_noroll_norm]）"
    return

# ---- 实验 5：gui.variant 判定顺序 ----
# 官方语义（screens.txt §Screen Variants 1830-1832）：
#   "Ren'Py chooses a screen variant to use by searching variants in the
#    order they are listed in config.variants. The first variant that
#    exists is used."
# 即：按 config.variants 列表顺序找第一个存在的 variant，与 screen 定义顺序无关。
# 本实验定义顺序 mobile 在前、touch 在后；若插入 touch 后命中 touch 版，
# 则同时证明了两个论断：①按 config.variants 顺序而非定义顺序；②运行时改
# config.variants 对后续 call screen 生效。
screen b_var_probe():
    variant "mobile"
    frame:
        xalign 0.5 yalign 0.5
        background Solid("#3a2020")
        vbox:
            spacing 10
            text "variant=mobile 命中" size 30 color "#ffd28f"
            textbutton "继续" action Return()

screen b_var_probe():
    variant "touch"
    frame:
        xalign 0.5 yalign 0.5
        background Solid("#203a2a")
        vbox:
            spacing 10
            text "variant=touch 命中" size 30 color "#8fe8a0"
            textbutton "继续" action Return()

screen b_var_probe():
    frame:
        xalign 0.5 yalign 0.5
        background Solid("#2a2f36")
        vbox:
            spacing 10
            text "variant=无（PC 默认）命中" size 30 color "#e8e8e8"
            text "当前 config.variants = [config.variants]" size 18 color "#9aa4b0"
            textbutton "继续" action Return()

label b_exp_variant:
    if b_exp_var_stage == 0:
        $ b_exp_var_stage = 1
        "桌面默认环境，先直接 call screen。当前 config.variants = [config.variants]"
        call screen b_var_probe
        "第一步命中无 variant 版（PC 默认）。现在把 'touch' 插到 config.variants[0]——注意 mobile 版定义在前、touch 版在后。"
        python:
            if "touch" not in config.variants:
                config.variants.insert(0, "touch")
        "已插入。再 call：若命中 touch 版，则证明按 config.variants 顺序取第一个命中、与定义顺序无关。"
        call screen b_var_probe
        $ b_exp_var_stage = 0
        $ renpy.notify("variant 实验结束（touch 仍在 variants[0]，其他实验不受影响：它们无 variant）")
    return

# ---- 实验 6：性能（续帧对照 / canvas 能力 / 相关 API 调用）----
screen b_probe_screen(probe):
    modal True
    add probe
    timer 4.0 action Return(-1)      # 兑底超时：探针万一不返回也不卡死
    key "K_ESCAPE" action Return(-2)

label b_exp_perf:
    $ renpy.free_memory()            # 官方：minigame 前释放内存（other.txt）
    python:
        store.b_perf_refresh = renpy.get_refresh_rate()
        try:
            renpy.start_predict_screen("b_var_probe")
            store.b_perf_predict = "start_predict_screen OK"
        except Exception as e:
            store.b_perf_predict = type(e).__name__ + ": " + str(e)[:90]
        try:
            renpy.maximum_framerate(1.5)   # 1.5 秒内强制满帧，覆盖探针窗口
            store.b_perf_maxfps = "maximum_framerate(1.5) OK"
        except Exception as e:
            store.b_perf_maxfps = type(e).__name__ + ": " + str(e)[:90]
    "刷新率 [b_perf_refresh] Hz。先跑续帧 ON 探针（预期 render 次数接近刷新率）。"
    $ probe_on = BFrameProbe(use_redraw=True)
    call screen b_probe_screen(probe=probe_on)
    $ b_frames_on = _return
    "续帧 ON：[b_frames_on] 帧/秒。再跑 OFF 探针（预期只有 1~3 帧：Ren'Py 默认有变化才重绘）。"
    $ probe_off = BFrameProbe(use_redraw=False)
    call screen b_probe_screen(probe=probe_off)
    $ b_frames_off = _return
    python:
        store.b_perf_canvas = probe_on.canvas_results
        store.b_perf_circle = b_perf_canvas.get("circle", "?")
        store.b_perf_arc = b_perf_canvas.get("arc", "?")
        store.b_perf_ellipse = b_perf_canvas.get("ellipse", "?")
        store.b_perf_polygon = b_perf_canvas.get("polygon", "?")
        store.b_perf_line = b_perf_canvas.get("line", "?")
    "canvas 探测：circle=[b_perf_circle] · polygon=[b_perf_polygon] · line=[b_perf_line]"
    "canvas 探测：arc=[b_perf_arc] · ellipse=[b_perf_ellipse]（官方称两者未实现，实测报错原文在此）"
    "canvas init 阶段探测（lint 启动即真跑）：[b_exp_canvas_init_msg]"
    "API 调用：[b_perf_predict] · [b_perf_maxfps] · free_memory 无异常。"
    return

# ---- 实验 7：译文膨胀弹性小样例（接 A 队 requests-to-B）----
screen b_elastic_probe():
    modal True
    frame:
        xalign 0.5 yalign 0.5
        background Solid("#2a2f36")
        vbox:
            spacing 8
            text "译文膨胀弹性小样例（EN vs DE ≈ 1.17x）" size 24 color "#e8e8e8"
            text "手法：xmaximum 限宽换行 + 字号分级（德语膨胀基准 1.17）" size 18 color "#9aa4b0"
            hbox:
                spacing 8
                textbutton "New Game" action NullAction() xmaximum 200
                textbutton "Neues Spiel starten" action NullAction() xmaximum 200
                textbutton "Neues Spiel starten (aus der letzten gespeicherten Position)" action NullAction() xmaximum 200 text_size 14
            text "三个按钮同为 xmaximum=200：EN 单行；DE 常规字号换行但不溢出；长文案降字号后接近单行。xmaximum 是硬性箱宽，配合换行永不撑破布局。" size 16 color "#9aa4b0" xmaximum 620
            textbutton "继续" action Return() xalign 0.5

label b_exp_elastic:
    call screen b_elastic_probe
    return

# ---- 实验 8：alternate（触屏无 hover 的替代交互）----
screen b_alternate_probe():
    modal True
    vbox:
        xalign 0.5 yalign 0.5 spacing 12
        text "alternate 动作探针" size 26 color "#e8e8e8"
        text "桌面：右键点击按钮；触屏：长按。触发成功会有 notify。" size 18 color "#9aa4b0"
        textbutton "按我（右键/长按 = alternate）" action NullAction() alternate Notify("alternate 触发成功！")
        textbutton "继续" action Return() xalign 0.5

label b_exp_alternate:
    call screen b_alternate_probe
    return

# ---- 实验区入口 ----
label b_exp_menu:
    menu b_exp_menu_choices:
        "实验 1：CDM 存 Render 怎么炸（F-30.4）":
            call b_exp_cdm_pickle
        "实验 2：define/default/$ 存档语义（only b and c）":
            call b_exp_save_semantics
        "实验 3：save_json_callbacks + slot_json":
            call b_exp_save_json
        "实验 4：after_load_callbacks 触发时机":
            call b_exp_after_load
        "实验 5：gui.variant 判定顺序":
            call b_exp_variant
        "实验 6：性能（续帧对照/canvas/free_memory）":
            call b_exp_perf
        "实验 7：译文膨胀弹性小样例":
            call b_exp_elastic
        "实验 8：alternate 长按/右键":
            call b_exp_alternate
        "实验 9：NoRollback 回滚语义":
            call b_exp_noroll
        "返回":
            return
    return

