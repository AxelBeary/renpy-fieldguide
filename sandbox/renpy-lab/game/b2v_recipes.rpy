# =====================================================================
# b2v_recipes.rpy —— B2 验证批（任务 #4）· 24 号报告配方沙盒复现主文件
#
# 职责：把 24 号报告标 🔧 的可复现配方逐条落进沙盒，配 init 阶段自测断言
#       （lint 启动即真跑，无人值守可验证；套路沿用 b1 的 bd_experiments.rpy）。
# 配方编号与源标注对齐 （未公开的内部台账） §8。
#
# 实验 R1 范式A shader 经 ATL 应用   —— U1/D2，源 SH graphics/shaders.rpy + script.rpy:203-272
# 实验 R2 范式B 自定义 displayable   —— D1/范式B，源 CSE shader/glitch.rpy:120-209
# 实验 R3 范式C 自定义 SL 语句+虚拟键盘 —— U2/U3/范式C，源 SH 01virtual_keyboard.rpy
#                                         （注册位在本文件 b2v_early_sl.rpy）
# 实验 R4 自定义文本标签             —— S1/D4，源 CSE text_tag/*.rpy 注册手法
# 实验 R5 screen 手法群              —— U4 单选互斥 / U5 字典图鉴 / U7 黑边 /
#                                       U10 tooltip / U12 timed_variable_change+disableclick
# 实验 R6 HUD 屏群 show/hide 生命周期 —— U6，源 饲养染 daywindows.rpy + script.rpy:539-1598
# 实验 R7 脚本层配方                 —— S5 {nw}三组合 / S7 关系向量 / S8 特质门控 /
#                                       S9 _skipping / S10 hardpause / S11 save_persistent /
#                                       S12 len() 测长
# 实验 R8 seen_image 门控图鉴        —— U9，源 饲养染 screens.rpy:613-752
# 存档/回滚配方（实验1/2/3/9）：沿用 bd_experiments.rpy 已验证结论，本批不重做。
#
# 素材纪律：全部 Solid()/Text() 占位，零外部图片音频字体。
# =====================================================================

# ---------------------------------------------------------------------
# R1 前置：注册最小故障 shader（b2v.tear）
# ---------------------------------------------------------------------
# 手法来源：CSE glitch.rpy 的 register_shader 结构（variables + 双代码槽）
# 与 SH shaders.rpy 的 init -5 python 注册时机；GLSL 主体为本批新写的
# 最小变体（行式 sin 位移 + 双偏移采样色散），不复制任何闭源代码。
# 机制实证（<RenPySDK>\renpy\gl2\gl2shadercache.py:33-173）：
#   register_shader → ShaderPart → shader_part[name] 登记；
#   variables 里声明的 uniform 非 private 时经 renpy.display.transform.
#   add_uniform(name, type) 登记为 Transform/ATL 合法属性（transform.py:1321-1335）。
init -5 python:

    renpy.register_shader(
        "b2v.tear",
        variables="""
        uniform float u_shift;
        uniform sampler2D tex0;
        attribute vec2 a_tex_coord;
        varying vec2 v_tex_coord;
        """,
        vertex_200="""
        v_tex_coord = a_tex_coord;
        """,
        fragment_200="""
        float b2v_off = sin(v_tex_coord.y * 40.0) * u_shift;
        vec2 b2v_uv = v_tex_coord + vec2(b2v_off, 0.0);
        vec4 b2v_c0 = texture2D(tex0, b2v_uv);
        vec4 b2v_c1 = texture2D(tex0, b2v_uv + vec2(u_shift * 0.5, 0.0));
        vec4 b2v_c2 = texture2D(tex0, b2v_uv - vec2(u_shift * 0.5, 0.0));
        gl_FragColor = vec4(b2v_c1.r, b2v_c0.g, b2v_c2.b, b2v_c0.a);
        """,
    )

# ---------------------------------------------------------------------
# init 主体：类定义 / 文本标签 / Gallery / init 自测断言
# ---------------------------------------------------------------------
init python:

    # ---- 事件注入（范式 C 配套，SH EmulateKeyboard 最小复现）----
    try:
        import pygame_sdl2 as _b2v_pygame
    except Exception:
        import renpy.pygame as _b2v_pygame

    class B2vEmulateKey(Action):
        """向当前 input 注入 TEXTINPUT 事件（手柄/触屏打字的注入通道）。"""

        def __init__(self, text):
            self.text = text

        def __call__(self):
            _b2v_pygame.event.post(
                _b2v_pygame.event.Event(_b2v_pygame.TEXTINPUT, up=False, text=self.text)
            )

    # ---- R4：自定义文本标签（S1/D4）----
    # CSE 的注册手法是 config.custom_text_tags["名"] = 函数（非 register_text_tag）。
    # 这里写两个最小变体：闭合型（包 color+bold）与逐字符型（交替 alpha），
    # 不搬运 SoDaRa/Kinetic-Text-Tags 的实现。

    def b2v_tag_hl(tag, argument, contents):
        """{b2v_hl=#hex}…{/b2v_hl}：内容整体加色加粗（闭合型最小范式）。"""
        c = argument if argument else "#ffaa44"
        return (
            [(renpy.TEXT_TAG, "color=" + c), (renpy.TEXT_TAG, "b")]
            + list(contents)
            + [(renpy.TEXT_TAG, "/b"), (renpy.TEXT_TAG, "/color")]
        )

    def b2v_tag_flick(tag, argument, contents):
        """{b2v_flick=N}…{/b2v_flick}：逐 N 字符交替透明度（状态标签 per-char 切换）。"""
        step = 1
        if argument:
            try:
                step = max(1, int(argument))
            except Exception:
                step = 1
        rv = []
        idx = 0
        for kind, value in contents:
            if kind != renpy.TEXT_TEXT:
                rv.append((kind, value))
                continue
            for ch in value:
                on = (idx // step) % 2 == 0
                rv.append((renpy.TEXT_TAG, "alpha=" + ("1.0" if on else "0.35")))
                rv.append((renpy.TEXT_TEXT, ch))
                idx += 1
        return rv

    config.custom_text_tags["b2v_hl"] = b2v_tag_hl
    config.custom_text_tags["b2v_flick"] = b2v_tag_flick

    # ---- R2：自定义 displayable（范式 B / D1）----
    # CSE Glitch displayable 的完整链路最小复现：
    # Model().shader().uniform().texture(child) → render() 内 renpy.render
    # + Render + blit + renpy.redraw(self, 0) 续帧 → event() 坐标修正后委托。

    class B2vGlitchDisplayable(renpy.Displayable):

        def __init__(self, child, shift=0.02, **kwargs):
            renpy.Displayable.__init__(self, **kwargs)
            self.child = renpy.easy.displayable(child)
            self.shift = shift
            self.offset = (0, 0)

        def build_model(self):
            m = Model()
            m.shader("b2v.tear")
            m.uniform("u_shift", self.shift)
            m.texture(self.child)
            return m

        def render(self, width, height, st, at):
            mr = renpy.render(self.build_model(), width, height, st, at)
            rv = renpy.Render(width, height)
            rv.blit(mr, (0, 0))
            renpy.redraw(self, 0)
            return rv

        def event(self, ev, x, y, st):
            # 嵌套 displayable 的输入坐标修正范式（CSE event() 的手法）
            return self.child.event(ev, x - self.offset[0], y - self.offset[1], st)

        def visit(self):
            return [self.child]

    # ---- R8 前置：Gallery 实例（U9，饲养染 screens.rpy:660-712 手法）----

    b2v_g = Gallery()
    b2v_g.transition = dissolve
    b2v_g.button("b2v_slot_1")
    b2v_g.image("b2v_cg1")
    b2v_g.condition("persistent.b2v_cg1")
    b2v_g.button("b2v_slot_2")
    b2v_g.image("b2v_cg2")

    # ---- R7 前置：hardpause 包装（S10，MetaWare definitions.rpy:755 手法）----

    def b2v_hardpause(p):
        renpy.pause(delay=p, hard=True)

    # =================================================================
    # init 自测断言（lint 启动即真跑；assert 炸 = lint 炸 = 记 ❌）
    # =================================================================

    # A 组：shader 注册与 uniform 登记
    import renpy.gl2.gl2shadercache as _b2v_sc
    assert "b2v.tear" in _b2v_sc.shader_part, "b2v.tear 未进 shader_part 注册表"
    _b2v_part = _b2v_sc.shader_part["b2v.tear"]
    assert "u_shift" in _b2v_part.uniforms, "u_shift 未进 uniforms"
    assert _b2v_part.variable_types.get("u_shift") == "float", "u_shift 类型不是 float"
    assert _b2v_part.variable_types.get("tex0") == "sampler2D", "tex0 类型不是 sampler2D"
    import renpy.display.transform as _b2v_tf
    assert "u_shift" in _b2v_tf.diff2_properties, "u_shift 未登记进 ATL/Transform 属性表"
    renpy.write_log("B2V A组 shader 断言: 4/4 通过（注册/类型/uniform/ATL 登记）")

    # B 组：自定义文本标签被 check_text_tags 识别（lint.py:478 同源校验器）
    assert renpy.check_text_tags("{b2v_hl=#ff5555}警示{/b2v_hl}") is None, "b2v_hl 未被识别"
    assert renpy.check_text_tags("{b2v_hl}缺省色{/b2v_hl}") is None, "b2v_hl 缺省参数失败"
    assert renpy.check_text_tags("{b2v_flick=2}闪烁{/b2v_flick}") is None, "b2v_flick 未被识别"
    _b2v_neg = renpy.check_text_tags("{b2v_nonexistent}x{/b2v_nonexistent}")
    assert _b2v_neg is not None, "反向对照失效：未注册标签竟通过（校验器未工作）"
    renpy.write_log("B2V B组 标签断言: 3/3 通过 + 反向对照 1/1（未知标签被正确拒绝）")

    # C 组：Model 链式构造探针（构造不渲染；渲染依赖 GL 上下文，留交互 R2）
    def _b2v_model_probe():
        try:
            m = Model(size=(32, 32))
            m.shader("b2v.tear")
            m.uniform("u_shift", 0.02)
            m.texture(Solid("#224488"))
            return "Model().shader().uniform().texture() 链式构造 OK（未渲染）"
        except Exception as e:
            return "构造失败 → " + type(e).__name__ + ": " + str(e)[:140]

    store.b2v_model_probe_msg = _b2v_model_probe()
    renpy.write_log("B2V C组 model 探针: %s", store.b2v_model_probe_msg)

    # D 组：自定义 displayable 类形状断言
    _b2v_cdd = B2vGlitchDisplayable(Solid("#3355aa"))
    assert callable(getattr(_b2v_cdd, "render", None)), "B2vGlitchDisplayable 缺 render"
    assert callable(getattr(_b2v_cdd, "event", None)), "B2vGlitchDisplayable 缺 event"
    assert callable(getattr(_b2v_cdd, "visit", None)), "B2vGlitchDisplayable 缺 visit"
    assert _b2v_cdd.visit() == [_b2v_cdd.child], "visit() 未返回子 displayable"
    renpy.write_log("B2V D组 CDD 形状断言: 4/4 通过（render/event/visit/visit 内容）")

    # E 组：Gallery 构造 + seen_image 查询（未显示过 → False）
    assert b2v_g is not None
    assert renpy.seen_image("b2v_cg1") is False, "b2v_cg1 未显示却 seen=True（异常）"
    renpy.write_log("B2V E组 Gallery/seen_image 断言: 2/2 通过（seen_image 初始 False）")

# ---------------------------------------------------------------------
# 可变状态（全 default）
# ---------------------------------------------------------------------
default b2v_shader_debug = False        # U1：调试 uniform 的全局开关（SH 手法）
default b2v_choice = "未定"             # U4：单选结果（store 级，SH gender 手法）
default b2v_timed_val = "未变"          # U12：timed_variable_change 目标
default b2v_trait_bold = False          # S8：特质门控
default b2v_trait_hot = True
default b2v_skip_restore = True         # S9：_skipping 恢复值
default b2v_rel = {'agreeable': 0, 'adversarial': 5, 'open': 0, 'closed': 4}
                                        # S7：多轴关系数值向量（最小 4 轴演示）
default b2v_model_probe_msg = "init 未执行"
default persistent.b2v_cg1 = False      # U9：persistent 层解锁条件

# ---- 占位素材 ----
image b2v_tear_target = Solid("#3a6ea5")
image b2v_cg1 = Solid("#4a7ab5")
image b2v_cg2 = Solid("#b54a7a")
image b2v_cg_locked = Solid("#2a2a2a")

# ---------------------------------------------------------------------
# R1：shader 经 ATL 应用（范式 A：shader "名" + u_xxx (值) + 调试三元式）
# ---------------------------------------------------------------------
transform b2v_tear_tf:
    shader "b2v.tear"
    u_shift (0.03 if b2v_shader_debug else 0.012)

label b2v_demo_shader:
    lab_a "范式 A：transform 里 shader \"b2v.tear\" + u_shift (值)。当前 u_shift=0.012。"
    show b2v_tear_target at b2v_tear_tf with dissolve
    lab_a "效果本体（横向撕裂+色散）需真机目验——lint 与 init 断言只证范式接线。"
    $ b2v_shader_debug = True
    lab_a "已把 b2v_shader_debug 切 True，u_shift 走调试档 0.03（SH 的全局变量驱动调试 uniform 三元式）。"
    $ b2v_shader_debug = False
    hide b2v_tear_target with dissolve
    return

# ---------------------------------------------------------------------
# R2：自定义 displayable 挂接演示（范式 B）
# ---------------------------------------------------------------------
screen b2v_cdd_host(showing):
    modal True
    add showing xalign 0.5 yalign 0.4 xysize (420, 240)
    timer 3.0 action Return(0)
    key "K_ESCAPE" action Return(-1)
    textbutton "结束" action Return(0) xalign 0.5 yalign 0.9

label b2v_demo_cdd:
    lab_a "范式 B：Model+shader+uniform+texture(child)，render 里 renpy.redraw(self,0) 续帧。"
    $ b2v_gl = B2vGlitchDisplayable("b2v_tear_target", shift=0.02)
    call screen b2v_cdd_host(showing=b2v_gl)
    lab_a "init 探针结果：[b2v_model_probe_msg]"
    return

# ---------------------------------------------------------------------
# R3：register_sl_statement 自定义语句 + 虚拟键盘（范式 C / U2 / U3）
# ---------------------------------------------------------------------
# b2v_vk 语句由 b2v_early_sl.rpy 的 python early 注册；同名 screen 即执行体。
screen b2v_vk():
    default b2v_upper = True
    vbox:
        xalign 0.5
        spacing 4
        if b2v_upper:
            hbox:
                spacing 4
                for ch in "QWERTY":
                    textbutton ch action [B2vEmulateKey(ch), SetLocalVariable("b2v_upper", False)] text_size 18
        else:
            hbox:
                spacing 4
                for ch in "qwerty":
                    textbutton ch action B2vEmulateKey(ch) text_size 18
        hbox:
            spacing 4
            textbutton "Shift" action SetLocalVariable("b2v_upper", True) text_size 18
            textbutton "空格" action B2vEmulateKey(" ") text_size 18

screen b2v_vk_demo():
    modal True
    default b2v_typed = ""
    frame:
        xalign 0.5 yalign 0.4
        background Solid("#101820ee")
        vbox:
            spacing 10
            text "虚拟键盘（范式 C：b2v_vk 自定义语句）" size 22 color "#ffd28f"
            text "已输入：[b2v_typed]" size 18 color "#e8e8e8"
            input value ScreenVariableInputValue("b2v_typed") length 12 xmaximum 320
            b2v_vk
            textbutton "完成" action Return(b2v_typed) xalign 0.5

label b2v_demo_vkbd:
    lab_a "范式 C 演示：screen 里裸写 b2v_vk 一行即展开键盘；点字母经 TEXTINPUT 事件进输入框。"
    call screen b2v_vk_demo
    lab_a "返回值：[_return]。lint 能过 = CustomParser 真接受了裸语句并展开同名屏；事件注入链路需真机点按。"
    return

# ---------------------------------------------------------------------
# R4：自定义文本标签演示（S1/D4）
# ---------------------------------------------------------------------
label b2v_demo_tags:
    lab_a "闭合型：{b2v_hl=#ff8844}这半句被 b2v_hl 包上 color+bold{/b2v_hl}，后文恢复正常。"
    lab_a "逐字符型：{b2v_flick=2}这段文字按两字符一组交替透明度{/b2v_flick}（闪烁感需真机目验）。"
    lab_a "以上台词在 lint 阶段会经 check_text_tags 逐个校验（lint.py:478 同源），init 断言已先行验证标签注册。"
    return

# ---------------------------------------------------------------------
# R5：screen 手法群（U4 / U5 / U7 / U10 / U12）
# ---------------------------------------------------------------------
# ---- U4 单选互斥（SH gender 屏范式：sensitive 互斥 + ToggleScreenVariable 再点取消 +
#      If 状态回滚 + selected 高亮 + 确认钮 sensitive + alt 无障碍）----
screen b2v_single_select():
    modal True
    default b2v_male_sel = False
    default b2v_female_sel = False
    frame:
        xalign 0.5 yalign 0.4
        background Solid("#101820ee")
        vbox:
            spacing 10
            text "选择（未选过可任选；已选时只能改选或再点取消）" size 20 color "#ffd28f"
            textbutton "男方":
                sensitive (not b2v_male_sel and not b2v_female_sel) or b2v_male_sel
                selected b2v_male_sel
                alt "选择男方"
                action [ToggleScreenVariable("b2v_male_sel"),
                        If(b2v_male_sel,
                           [SetVariable("b2v_choice", "未定")],
                           [SetVariable("b2v_choice", "男")])]
            textbutton "女方":
                sensitive (not b2v_male_sel and not b2v_female_sel) or b2v_female_sel
                selected b2v_female_sel
                alt "选择女方"
                action [ToggleScreenVariable("b2v_female_sel"),
                        If(b2v_female_sel,
                           [SetVariable("b2v_choice", "未定")],
                           [SetVariable("b2v_choice", "女")])]
            text "当前 b2v_choice = [b2v_choice]" size 16 color "#9aa4b0"
            textbutton "确认" action Return(b2v_choice) sensitive (b2v_male_sel or b2v_female_sel) xalign 0.5

# ---- U5 字典驱动图鉴（饲养染 notes/ATT 范式：init 大字典即内容源）----
define b2v_notes_data = {
    "系统自检": "（占位正文 A）键即目录按钮、值即正文——一个 screen 服务全部条目。",
    "第 7 天": "（占位正文 B）viewport 可拖拽/滚轮，正文超长也不撑破。",
    "末日志": "（占位正文 C）导航闭环：目录点击 SetScreenVariable 切键。",
}

screen b2v_dict_notes():
    modal True
    default b2v_current = "系统自检"
    frame:
        xalign 0.5 yalign 0.45
        background Solid("#101820ee")
        hbox:
            spacing 16
            vbox:
                spacing 4
                text "日志目录" size 20 color "#ffd28f"
                for k in b2v_notes_data:
                    textbutton k action SetScreenVariable("b2v_current", k)
                textbutton "关闭" action Return()
            frame:
                background Solid("#1c222a")
                xmaximum 460
                viewport:
                    xmaximum 440 ymaximum 260
                    draggable True mousewheel True
                    text b2v_notes_data[b2v_current] size 16 color "#e8e8e8"

# ---- U7 电影黑边（饲养染 transform.rpy 范式：zorder -100 + Solid + ease 进出场）----
define b2v_bar_time = 0.6

transform b2v_bar_top_in:
    ypos -120
    ease b2v_bar_time ypos 0

transform b2v_bar_bottom_in:
    ypos 750
    ease b2v_bar_time ypos 630

screen b2v_black_bars():
    zorder -100
    add Solid("#000000") xsize 1920 ysize 120 at b2v_bar_top_in
    add Solid("#000000") xsize 1920 ysize 120 at b2v_bar_bottom_in

# ---- U10 悬停 tooltip（SH inventory 范式：hovered Show 带参 / unhovered Hide）----
screen b2v_tooltip_panel(item_name="", item_value=""):
    frame:
        xalign 0.98 yalign 0.1
        background Solid("#101820ee")
        vbox:
            text item_name size 20 color "#ffd28f"
            text item_value size 14 color "#e8e8e8" xmaximum 260

screen b2v_tooltip_demo():
    modal True
    vbox:
        xalign 0.5 yalign 0.4 spacing 12
        text "悬停查看右上角提示，移开即消失" size 20 color "#ffd28f"
        textbutton "弹药 x37":
            action NullAction()
            hovered Show("b2v_tooltip_panel", item_name="弹药", item_value="标准配发。剩余 37 发。")
            unhovered Hide("b2v_tooltip_panel")
        textbutton "门禁卡":
            action NullAction()
            hovered Show("b2v_tooltip_panel", item_name="门禁卡", item_value="3 层权限，C 区已失效。")
            unhovered Hide("b2v_tooltip_panel")
        textbutton "继续" action Return() xalign 0.5

# ---- U12a 同屏多路延时改值（SH timed_variable_change 范式）----
screen b2v_timed_change(timed, var, val):
    timer timed action SetVariable(var, val)

# ---- U12b 输入封锁（SH disableclick 范式：timer 自毁 + key 绑 NullAction 吞输入）----
screen b2v_disableclick(time=1.5):
    timer time action Hide("b2v_disableclick")
    key "mouseup_1" action NullAction()
    key "K_SPACE" action NullAction()
    key "K_RETURN" action NullAction()

label b2v_demo_screen_recipes:
    lab_a "R5-1 单选互斥（U4）：sensitive 控互斥、ToggleScreenVariable 控再点取消、If 控回滚。"
    call screen b2v_single_select
    lab_a "确认返回：[_return]。"
    lab_a "R5-2 字典图鉴（U5）：init 大字典即内容源，键即目录、值即正文。"
    call screen b2v_dict_notes
    lab_a "R5-3 tooltip（U10）：hovered Show 带参 / unhovered Hide。"
    call screen b2v_tooltip_demo
    lab_a "R5-4 延时改值（U12a）：台词停留期间 timer 应已改写变量。"
    $ b2v_timed_val = "未变"
    show screen b2v_timed_change(1.0, "b2v_timed_val", "变A")
    lab_a "（本句停留超过 1 秒）点我看结果。"
    "当前 b2v_timed_val = [b2v_timed_val]，若为 变A 则 timer→SetVariable 链路成立。"
    hide screen b2v_timed_change
    lab_a "R5-5 输入封锁（U12b）：1.5 秒内点击/空格/回车被 key→NullAction 吞掉，timer 到点自毁解封。"
    show screen b2v_disableclick(1.5)
    lab_a "刚才 1.5 秒内你的连点应无响应（若你手快的话）。"
    lab_a "R5-6 电影黑边（U7）：zorder -100 的两块 Solid ease 进场。"
    show screen b2v_black_bars
    pause 0.9
    hide screen b2v_black_bars
    return

# ---------------------------------------------------------------------
# R6：HUD 屏群 + show/hide 手动生命周期（U6，饲养染 51 屏手法最小化）
# ---------------------------------------------------------------------
screen b2v_hud_day1():
    frame:
        xalign 0.0 yalign 0.07
        xpadding 12 ypadding 8
        background Solid("#101820cc")
        vbox:
            text "Day 1" size 28 color "#ffd28f"
            text "空闲中" size 16 color "#e8e8e8"

screen b2v_hud_day2():
    frame:
        xalign 0.0 yalign 0.07
        xpadding 12 ypadding 8
        background Solid("#101820cc")
        vbox:
            text "Day 2" size 28 color "#ffd28f"
            text "指针受损" size 16 color "#e8e8e8"

label b2v_demo_hud:
    show screen b2v_hud_day1 with dissolve
    lab_a "第 1 天：左上角 HUD 已挂起（show screen … with dissolve）。"
    hide screen b2v_hud_day1 with dissolve
    show screen b2v_hud_day2 with dissolve
    lab_a "第 2 天：旧屏隐藏、新屏挂起——手动生命周期，状态即屏名（变体后缀编码剧情态）。"
    hide screen b2v_hud_day2 with dissolve
    return

# ---------------------------------------------------------------------
# R7：脚本层配方（S5 / S7 / S8 / S9 / S10 / S12）
# ---------------------------------------------------------------------
label b2v_demo_scripts:
    # S9 编程控制快进（MetaWare demoscript_start.rpy 手法）
    python:
        b2v_skip_restore = _skipping
        _skipping = False
    lab_a "此刻 _skipping 已压为 False（演出段防跳过）。"
    python:
        _skipping = b2v_skip_restore
    "已恢复 _skipping=[b2v_skip_restore]（S9 代码面成立）。"

    # S5 {nw} 三组合（MetaWare 手法）
    lab_a "这句停 1 秒后自动进下一句，不出现继续箭头{w=1}{nw}"
    lab_a "——{w=N}{nw} 定时自动续行。"
    lab_a "我觉得我们可以——{nw}"
    lab_b "不行！（话被掐断）"
    lab_a "SDDG...{nw}"
    lab_b "（乱码尖叫 + {nw} 自动续行，信号故障表现）"

    # S12 台词长度测量驱动 UI（SH 手法）
    $ b2v_line_len = len("这是一条用 len 量过长度的拟定台词")
    "len() 测得拟定台词 [b2v_line_len] 字——choice 屏自适应布局的数据来源（S12）。"

    # S7+S8 关系向量 + 特质门控菜单（SH script.rpy:1460-1500 手法）
    menu b2v_trait_menu:
        extend ""
        "魅力说服（需 bold+hot；当前 bold=[b2v_trait_bold]、hot=[b2v_trait_hot]）" if b2v_trait_bold and b2v_trait_hot:
            $ b2v_rel = dict(b2v_rel, open=b2v_rel['open'] + 2)
            lab_a "（魅力说服成功，open 轴 +2）"
        "平淡回应":
            $ b2v_rel = dict(b2v_rel, closed=b2v_rel['closed'] + 1)
            lab_a "（平淡回应，closed 轴 +1）"
    "关系向量现状：[b2v_rel]（S7：成对反义轴字典，选项整体重赋值触发存档变更检测）。"

    # S10 hardpause（MetaWare definitions.rpy:755 手法）
    lab_a "下面 hardpause 0.6 秒（hard=True，点击不可跳过）。"
    $ b2v_hardpause(0.6)
    "等待结束（S10 代码面成立）。"
    return

# ---------------------------------------------------------------------
# R8：seen_image 门控图鉴 + persistent 双层解锁 + S11 立即落盘
# （U9，饲养染 screens.rpy:613-752 手法；seen 层管"看过即出格子"，
#   persistent 层管"跨周目保留"，两层独立判定）
# ---------------------------------------------------------------------
screen b2v_seen_gallery():
    modal True
    frame:
        xalign 0.5 yalign 0.42
        background Solid("#101820ee")
        vbox:
            spacing 12
            text "图鉴（上格 seen+persistent 双层解锁 / 下格仅 seen 层）" size 18 color "#ffd28f"
            grid 2 1:
                spacing 16
                if renpy.seen_image("b2v_cg1"):
                    add b2v_g.make_button("b2v_slot_1", "b2v_cg1", "b2v_cg_locked") xysize (200, 150)
                else:
                    add Solid("#202020") xysize (200, 150)
                if renpy.seen_image("b2v_cg2"):
                    add b2v_g.make_button("b2v_slot_2", "b2v_cg2", "b2v_cg_locked") xysize (200, 150)
                else:
                    add Solid("#202020") xysize (200, 150)
            textbutton "返回" action Return() xalign 0.5

label b2v_demo_seen:
    lab_a "R8 第一步：两格都是未解锁态（seen_image=False；init 断言已验证初始 False）。"
    call screen b2v_seen_gallery
    show b2v_cg1 with dissolve
    pause 0.3
    hide b2v_cg1 with dissolve
    lab_a "刚 show 过 b2v_cg1——引擎层 seen 已记录。但上格 make_button 仍应显示锁定图："
    lab_a "因为 persistent.b2v_cg1 还是 False（g.condition 的 persistent 层未过）——两层解锁独立生效。"
    call screen b2v_seen_gallery
    $ persistent.b2v_cg1 = True
    $ renpy.save_persistent()
    lab_a "persistent.b2v_cg1 已置 True 并 save_persistent() 立即落盘（S11）。再看图鉴："
    call screen b2v_seen_gallery
    lab_a "上格现在应显示解锁图。seen 层 + persistent 层 + 立即落盘，三链路同屏验证。"
    return

# ---------------------------------------------------------------------
# 入口（不改 b_probe：用开发控制台 shift+O 输入 jump b2v_menu 直达）
# ---------------------------------------------------------------------
label b2v_menu:
    scene lab_bg_grey
    lab_b "B2 验证批：24 号报告配方的沙盒实测区。每项都有对应 init 断言或 lint 全链校验。"
    menu b2v_menu_choices:
        "R1 shader 经 ATL 应用（范式 A / U1）":
            call b2v_demo_shader from _call_b2v_demo_shader
        "R2 自定义 displayable（范式 B / D1）":
            call b2v_demo_cdd from _call_b2v_demo_cdd
        "R3 自定义 SL 语句+虚拟键盘（范式 C / U2/U3）":
            call b2v_demo_vkbd from _call_b2v_demo_vkbd
        "R4 自定义文本标签（S1/D4）":
            call b2v_demo_tags from _call_b2v_demo_tags
        "R5 screen 手法群（U4/U5/U7/U10/U12）":
            call b2v_demo_screen_recipes from _call_b2v_demo_screen_recipes
        "R6 HUD 屏群 show/hide 生命周期（U6）":
            call b2v_demo_hud from _call_b2v_demo_hud
        "R7 脚本层配方（S5/S7/S8/S9/S10/S12）":
            call b2v_demo_scripts from _call_b2v_demo_scripts
        "R8 seen_image 门控图鉴（U9/S11）":
            call b2v_demo_seen from _call_b2v_demo_seen
        "返回":
            return
    return
