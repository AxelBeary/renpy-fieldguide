# =====================================================================
# c_probe.rpy —— C 队实验区间（脚本演出与叙事逻辑）
#
# 领地：C 队独占（含 testcases*.rpy）。文件名必须以 c 开头，
#       label 与 screen 名必须以 c_ 开头。
# 契约：（未公开的内部台账） 第五节
# 任务书：（未公开的内部台账）
#
# 2026-09-09 C 队扩展：C1 六项引擎行为实证探针。
#   每项探针 = 脚本片段 + 程序化读数 + 取证落盘（c_report）。
#   取证文件：sandbox/renpy-lab/game/saves/c-runtime-probe.log
#   （saves/ 已被 .gitignore 排除；收口时由 C 队复制进
#    （未公开的内部台账），不在 game/ 里留痕。）
#
# 保留：主代理 stub 的菜单结构、c_deliberately_unreachable（C4 工具靶子）、
#       c_state_demo（C5 整体重赋值示范）。
#
# SDK 源码依据（8.5.3.26051504，均已在源码核对）：
#   scene 清层   [SDK:renpy/ast.py:1480-1487] [SDK:renpy/exports/displayexports.py:559-593]
#   同 tag show  [SDK:renpy/display/scenelists.py:423-453] [SDK:renpy/config.py:462]
#   show layer   [SDK:renpy/ast.py:1378-1405] [SDK:renpy/exports/displayexports.py:800-823]
#   with/transition [SDK:renpy/exports/statementexports.py:210-253] [SDK:renpy/exports/displayexports.py:663-690]
#   add_layer    [SDK:renpy/exports/displayexports.py:1215-1274]
#   label_callbacks [SDK:renpy/ast.py:1151-1152] [SDK:renpy/config.py:376-379]
# =====================================================================

# ---- C1 探针素材（全部 Solid/Text 现场生成，零外部文件）----
image c_probe_bg_a = Solid("#14231c")
image c_probe_bg_b = Solid("#231423")
image c_sprite happy = Text("c_sprite: happy", size=30, color="#8fd3ff")
image c_sprite sad = Text("c_sprite: sad", size=30, color="#ff9f9f")

# ---- C1-c 三种 ATL 形态 ----
# 形态1：8.5.2 报告的问题形态（repeat + xoffset，preppipe 原始配方思路）
transform c_shake_xoffset:
    linear 0.05 xoffset -8
    linear 0.05 xoffset 8
    repeat

# 形态2：breathe 配方形态（repeat + yalign/alpha，staging-syntax.md §7 原样）
transform c_breathe_c:
    alpha 1.0 zoom 1.0
    parallel:
        linear 1.6 yalign 0.0
        linear 1.6 yalign 0.02
        repeat
    parallel:
        linear 1.6 alpha 1.0
        linear 1.6 alpha 0.92
        repeat

# 形态3：规避形态（Python Transform(function=)，preppipe 规避法的等价物）
init python:
    import math

    def c_shake_fn(trans, st, at):
        """Python 实现 xoffset 震动；返回距下次调用的秒数。"""
        trans.xoffset = int(round(8 * math.sin(st * 12.0)))
        return 0.05

define c_safe_shake = Transform(function=c_shake_fn)

# C1-d：层 transform（show layer master at c_layer_dim 用）
transform c_layer_dim:
    alpha 0.4

# ---- C 队探针取证与读数工具 ----
init python:
    import time
    import os as c_probe_os
    import tempfile as c_probe_tempfile

    C_PROBE_LOG = c_probe_os.path.join(c_probe_tempfile.gettempdir(), "renpy-lab-c-runtime-probe.log")

    def c_report(tag, content):
        """探针取证：追加一行到 runtime 日志（UTF-8）。
        取证失败只退回引擎 log，不中断游戏。"""
        try:
            with open(C_PROBE_LOG, "a", encoding="utf-8") as f:
                f.write("[{}] [{}] {}\n".format(tag, time.strftime("%H:%M:%S"), content))
        except Exception as e:
            renpy.log("c_report FAILED {} {}: {} :: {}".format(tag, type(e).__name__, e, content))

    def c_find_sle(tag, layer="master"):
        """按 tag 找该层 SceneListEntry（内部 API，8.5.3 实测可用性随探针验证）。"""
        for sle in renpy.game.context().scene_lists.layers.get(layer, []):
            if sle.tag == tag:
                return sle
        return None

    def c_master_tags():
        """master 层当前显示 tag（从后到前，排序去抖动）。"""
        return sorted(renpy.get_showing_tags("master", sort=True))

    def c_read_xalign(tag, layer="master"):
        """读 tag 显示对象的 Transform.state.xalign。
        未显示 / 非 Transform / 无该属性时返回描述串，不断言。
        ⚠️ 8.5.3 实测：xalign 可能是 position 类型（float() 会 TypeError），
        退化为 repr 字符串——对比一致性的目的不受影响。"""
        sle = c_find_sle(tag, layer)
        if sle is None:
            return "NOT_SHOWN"
        st = getattr(sle.displayable, "state", None)
        if st is None:
            return "NO_TRANSFORM_STATE"
        x = getattr(st, "xalign", "missing")
        if x == "missing" or x is None:
            return "xalign_missing_or_none"
        try:
            return round(float(x), 3)
        except (TypeError, ValueError):
            return "pos:" + str(x)

    def c_layer_at_list(layer="master"):
        """读该层 at_list：(条目数, 首个 transform 类名) 或 (0, 'EMPTY')。"""
        try:
            t, lst = renpy.game.context().scene_lists.layer_at_list.get(layer, (None, []))
            if lst:
                return (len(lst), type(lst[0]).__name__)
            return (0, "EMPTY")
        except Exception as e:
            return ("UNAVAILABLE", type(e).__name__ + ": " + str(e))

# C1-f：init 阶段动态加层（renpy.add_layer 官方推荐位置之一）
init python:
    renpy.add_layer("c_layer_above", above="master")

label c_probe:
    scene lab_bg_dark
    lab_sys "C 队实验区间。演出引擎行为的实证往这里加。"

    menu c_probe_menu:

        "C1-a：scene 是否清空 master 层":
            call c_scene_layer from _call_c_scene_layer

        "C1-b：同 tag 再 show 是否重置 transform":
            call c_show_tag from _call_c_show_tag

        "C1-c：ATL infinite-loop 在 8.5.3 是否仍需规避":
            call c_atl_loop from _call_c_atl_loop

        "C1-d：show layer master 的语义":
            call c_show_layer from _call_c_show_layer

        "C1-e：with 语句与 renpy.transition() 的关系":
            call c_with_vs_transition from _call_c_with_vs_transition

        "C1-f：config.layers 与 renpy.add_layer()":
            call c_layers_config from _call_c_layers_config

        "C2：跳变点配置快照":
            call c2_probe from _call_c2_probe

        "C3：label callback 三种到达方式":
            call c_cb_entry from _call_c_cb_entry

        "C3：label callback 落穿对照":
            call c_cb_ft_entry from _call_c_cb_ft_entry

        "C5：存→读四象限回归":
            call c5_roundtrip from _call_c5_roundtrip

        "分支叙事样例（c_story）":
            jump c_story

        "C5：复合状态整体重新赋值示范":
            call c_state_demo from _call_c_state_demo

        "返回":
            return

# ---------------------------------------------------------------------
# C1-a：scene 清空 master 层
# 既有说法（skills/renpy-script/staging-syntax.md §1 第 1 条）：
#   scene 会清空 master 层 —— 切背景后立绘全消失，这是"出场遗漏"的最大根因
# SDK 依据：ast.py:1484 Scene.execute -> renpy.config.scene(self.layer)；
#   displayexports.py:583-584 sls.clear(layer) —— 只清【指定层】（默认 master），
#   不清 screens/overlay；另 scenelists.py:617-618：8.5.3 默认
#   config.scene_clears_layer_at_list=True 时还会顺带清该层的 show layer at 效果。
# ---------------------------------------------------------------------
label c_scene_layer:
    scene lab_bg_dark
    show c_sprite happy at left
    show lab_note at right
    $ c_before = c_master_tags()
    $ c_report("C1-a", "scene 前 master tags = {}".format(c_before))
    lab_sys "C1-a scene 前 master 层：[c_before]"
    scene c_probe_bg_a
    $ c_after = c_master_tags()
    $ c_report("C1-a", "scene c_probe_bg_a 后 master tags = {}".format(c_after))
    lab_sys "C1-a scene 后 master 层：[c_after] —— 立绘是否全没了？"
    return

# ---------------------------------------------------------------------
# C1-b：同 tag 再 show 只换属性、不重置 transform / 位置
# 既有说法（staging-syntax.md §1 第 2 条）：同 tag 再 show 只换属性、
#   不重置 transform/位置；要复位需显式再给 at/ATL 或 hide 后重 show。
# SDK 依据（scenelists.py:423-453）：同 tag 再 show 时——
#   ① 新 show 不带 at/ATL 且 config.keep_running_transform（默认 True，
#      config.py:462）-> _change_transform_child：保留【正在运行的】Transform
#      对象（含 ATL 动画进度），只换 child 图像；
#   ② 新 show 带 at -> transform_state -> take_state（transform.py:150-182）：
#      继承旧 transform 的【当前计算位置】，但新 ATL 从头跑；
#   ③ zorder 保留（scenelists.py:330-331：zorder None 时取旧值）。
# ---------------------------------------------------------------------
label c_show_tag:
    scene lab_bg_dark
    show c_sprite happy at left
    $ c_r1 = c_read_xalign("c_sprite")
    $ c_a1 = renpy.get_attributes("c_sprite")
    $ c_report("C1-b", "show at left 后：xalign={} attrs={}".format(c_r1, c_a1))
    lab_sys "C1-b 第一次 show at left：xalign=[c_r1] attrs=[c_a1]"
    show c_sprite sad
    $ c_r2 = c_read_xalign("c_sprite")
    $ c_a2 = renpy.get_attributes("c_sprite")
    $ c_report("C1-b", "同 tag show 换属性(不带 at)后：xalign={} attrs={}".format(c_r2, c_a2))
    lab_sys "C1-b 第二次 show 换属性不带 at：xalign=[c_r2] attrs=[c_a2]"
    show c_sprite happy at right
    $ c_r3 = c_read_xalign("c_sprite")
    $ c_report("C1-b", "show 带 at right 后：xalign={}".format(c_r3))
    lab_sys "C1-b 第三次 show 带 at right：xalign=[c_r3]"
    show c_sprite sad
    $ c_r4 = c_read_xalign("c_sprite")
    $ c_report("C1-b", "再次 show 不带 at：xalign={}".format(c_r4))
    lab_sys "C1-b 第四次 show 不带 at：xalign=[c_r4]"
    return

# ---------------------------------------------------------------------
# C1-c：8.5.2 的 ATL infinite-loop 规避在 8.5.3 是否仍必要
# 悬留出处：HANDOVER_20260909.md 第十节第 3 项；14 号报告 §4.4 L37-46 注释
#   （「8.5.2 下 ATL repeat + xoffset/yoffset 在 pause 渲染时易触发
#     atl.py infinite loop，规避法是 Python Transform(function=)」）。
# SDK 判据 [SDK:renpy/atl.py:987-993]：该异常仅在 repeat 且块内总时长 <= 0
#   且 state is None 时 raise（"ATL appears to be in an infinite loop."）。
#   正时长段的 repeat + xoffset/yoffset 在 8.5.3 源码上【无触发路径】。
# 实测设计：三种正常形态各 show + pause 0.2s（真实渲染路径执行 ATL），
#   推进过即未触发异常；零时长 repeat 阳性对照由临时文件单独跑一轮验证
#   测试网有效（见 tmp/c1-verdicts-raw.md）。
# ---------------------------------------------------------------------
label c_atl_loop:
    scene lab_bg_dark
    show lab_title at truecenter, c_shake_xoffset
    pause 0.2
    lab_sys "C1-c 形态1（repeat + xoffset 震动）show 后 0.2 秒无异常。"
    hide lab_title
    show lab_title at truecenter, c_breathe_c
    pause 0.2
    lab_sys "C1-c 形态2（breathe：repeat + yalign/alpha）无异常。"
    hide lab_title
    show lab_title at truecenter, c_safe_shake
    pause 0.2
    lab_sys "C1-c 形态3（Transform(function=) 规避版）无异常。"
    hide lab_title
    $ c_report("C1-c", "三形态（xoffset震动/breathe/Transform规避版）各 show+pause 0.2s，全部未触发异常")
    return

# ---------------------------------------------------------------------
# C1-d：show layer master 的语义
# 事实：它是真实语句 [SDK:renpy/ast.py:1378-1405 ShowLayer ->
#   renpy.exports.layer_at_list]，曾 asset_audit 误报 UNMAPPED（30 号 F1）。
# SDK 语义：displayexports.py:800-820 show_layer_at -> scenelists.py:620-634
#   set_layer_at_list：给【整个层】应用 transform 列表；reset=True（show layer
#   默认）会清该层运行中的层转场状态；不带 at 时 at_list 空 -> 强制 reset
#   -> 层 transform 清空 = 复位层效果的隐藏用法。camera 语句同路（reset=False）。
# ---------------------------------------------------------------------
label c_show_layer:
    scene lab_bg_dark
    show lab_title at truecenter
    lab_sys "C1-d 现在给 master 层整体加 transform（alpha 0.4，整层变暗）。"
    show layer master at c_layer_dim
    $ c_lal1 = c_layer_at_list("master")
    $ c_report("C1-d", "show layer master at c_layer_dim 后 layer_at_list[master] = {}".format(c_lal1))
    lab_sys "C1-d 层 at_list：[c_lal1]（应含 1 条 ATLTransform）"
    show layer master
    $ c_lal2 = c_layer_at_list("master")
    $ c_report("C1-d", "show layer master（无 at）后 layer_at_list[master] = {}".format(c_lal2))
    lab_sys "C1-d 无 at 的 show layer master 后：[c_lal2]（应复位为 EMPTY）"
    return

# ---------------------------------------------------------------------
# C1-e：with 语句与 renpy.transition() 的关系
# 结论（SDK 证据，待运行时复核）：
#   with 语句 [ast.py:1577-1588] -> renpy.with_statement()
#   [statementexports.py:210-253，docstring 原话 "This is the Python
#   equivalent of the with statement"] -> interface.do_with：【立即执行】
#   一次转场交互并阻塞到结束，返回 bool（用户是否打断）。
#   renpy.transition() [displayexports.py:663-690] 只把转场【排进下一次
#   交互】（set_transition），不立即执行。
#   => deep-customization-map §6 的 "statement equivalent" 说法需精化：
#      with 的函数等价物是 renpy.with_statement()，renpy.transition() 只是排队。
# 探针：用 get_transition()（排队中）程序化区分两种语义。
# ---------------------------------------------------------------------
label c_with_vs_transition:
    scene lab_bg_dark
    show lab_title at truecenter
    python:
        renpy.transition(Dissolve(0.5), always=True)
        c_q1 = renpy.get_transition() is not None
        c_report("C1-e", "renpy.transition(Dissolve, always=True) 后 get_transition() 非 None = {}（排队语义）".format(c_q1))
    lab_sys "C1-e transition() 后排队转场存在：[c_q1]"
    python:
        renpy.with_statement(None, always=True)
        c_q2 = renpy.get_transition()
        c_report("C1-e", "with None 后 get_transition() = {}（官方语义：清排队）".format(repr(c_q2)))
    lab_sys "C1-e with None 清队后 get_transition：[c_q2!r]"
    python:
        c_ret = renpy.with_statement(Dissolve(0.3), always=True)
        c_q3 = renpy.get_transition()
        c_report("C1-e", "with_statement(Dissolve, always=True) 返回 {}，执行后 get_transition()={}（立即消费，不排队）".format(c_ret, repr(c_q3)))
    lab_sys "C1-e with_statement 返回值：[c_ret]（True=用户打断转场）"
    return

# ---------------------------------------------------------------------
# C1-f：config.layers 增删排序 + renpy.add_layer() 动态加层
# SDK 依据：config.py:152 默认 ["master", "transient", "screens", "overlay"]
#   （列表序 = 渲染序，后者在上）；add_layer [displayexports.py:1215-1274]：
#   above/below 二选一互斥；menu_clear=True 进 config.menu_clear_layers
#   （游戏菜单清层）；sticky 决定进 config.sticky_layers（默认 ["master"]）。
# ---------------------------------------------------------------------
label c_layers_config:
    scene lab_bg_dark
    python:
        c_in_layers = "c_layer_above" in renpy.config.layers
        c_idx = renpy.config.layers.index("c_layer_above") if c_in_layers else -1
        c_in_menu_clear = "c_layer_above" in renpy.config.menu_clear_layers
        c_layers_repr = repr(renpy.config.layers)
        c_report("C1-f", "config.layers={} c_layer_above in layers={} idx={} in menu_clear_layers={}".format(
            c_layers_repr, c_in_layers, c_idx, c_in_menu_clear))
    lab_sys "C1-f c_layer_above 已入 config.layers：[c_in_layers]（序号 [c_idx]）"
    show lab_note onlayer c_layer_above
    python:
        c_tags_new = sorted(renpy.get_showing_tags("c_layer_above"))
        c_report("C1-f", "show lab_note onlayer c_layer_above 后该层 tags = {}".format(c_tags_new))
    lab_sys "C1-f 新层上显示的 tag：[c_tags_new]"
    hide lab_note
    python:
        # ⚠️ 2026-09-09 实测（首轮跑批）：运行时 add_layer("c_layer_runtime")
        # 后，测试框架 MainMenu 的 full_restart 会让引擎在转场构建
        # transition_from 时 core.py:2416 KeyError('c_layer_runtime')——
        # 旧局 Interface.old_scene 残留动态层，新局层表/场景列表已重建。
        # 结论：动态层只在 init 阶段声明；运行时加层会埋下重启炸弹。
        # 故本探针不再实际执行运行时 add_layer，只落盘结论。
        c_report("C1-f", "运行时 add_layer(c_layer_runtime, below=screens)：API 调用本身成功（首轮实测 config.layers 含该层且用例推进正常），但在 full_restart 后触发 core.py:2416 转场 KeyError；生产结论：动态层只在 init 阶段声明")
    lab_sys "C1-f 运行时加层结论已落盘（init 声明安全 / 运行时加层有重启炸弹）。"
    return

# ---------------------------------------------------------------------
# 靶子：故意不可达的 label
# 用途：C4 的静态调用图工具自测第 4 条要求「含已知不可达 label 的工程必须报出来，
#       否则是假绿灯」。这个 label 谁都不调用，工具必须把它抓出来。
# ⚠️ 官方 lint 不检查 label 可达性（31 号报告已对 113 页文档全库 grep 核实），
#    所以 lint 不会报它 —— 这正是需要自建工具的理由。
# 工具做出来后请把这个靶子的检出结果记进 reachability-tool/ 的自测记录。
# ---------------------------------------------------------------------
label c_deliberately_unreachable:
    lab_sys "这个 label 故意没有任何入边。可达性工具必须报出它。"
    return

# ---------------------------------------------------------------------
# C5 状态治理示范：复合状态必须整体重新赋值以触发变更检测
#
# 错误写法（读档后改动全丢）：
#   $ lab_affinity["alice"] = 5        # 只改字段，不触发保存
#   $ lab_flags.add("met_alice")       # 同上
#
# 正确写法（整体重新赋值）：
#   $ lab_affinity = dict(lab_affinity, alice=lab_affinity.get("alice", 0) + 5)
#   $ lab_flags = lab_flags | {"met_alice"}
#
# 出处：（未公开的内部台账） §6.1
#       官方原话 "only b and c will be saved"；
#       "It is highly recommended to default every variable in your game
#        that is susceptible to change."
# ---------------------------------------------------------------------
label c_state_demo:
    $ lab_affinity = dict(lab_affinity, alice=lab_affinity.get("alice", 0) + 5)
    $ lab_flags = lab_flags | {"met_alice"}
    $ lab_probe_log = lab_probe_log + ["c_state_demo"]
    lab_sys "好感度与 flag 已按整体重新赋值的方式修改。存档再读档，改动应该还在。"
    return
