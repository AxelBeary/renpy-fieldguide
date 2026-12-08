# =====================================================================
# 00shared.rpy —— 沙盒工程共享定义（只有主代理能改）
#
# 本文件放三队共用的 define 与 config。各队自己的实验放 <队前缀>*.rpy：
#   A 队 -> a*.rpy    B 队 -> b*.rpy    C 队 -> c*.rpy + testcases*.rpy
#
# 纪律（见 （未公开的内部台账） 第五节）：
#   1. label 与 screen 名必须带队前缀，label 是全局命名空间，不加前缀必撞车
#   2. 素材一律用 Solid() / Text() 现场生成，不引入任何外部图片音频字体
#   3. 跑 lint 前必须清 game/cache/ 与全部 *.rpyc，空输出不等于通过
#   4. 一切会变的量一律 default；define 只用于真常量
# =====================================================================

# ---- 工程标识 ----
define config.name = "renpy-lab"
define config.version = "0.1.0"

# 存档缩略图尺寸：发版后勿改（官方警告：缩略图按"拍摄时"尺寸显示，不是显示时的设置）
define config.thumbnail_width = 100
define config.thumbnail_height = 75

# 官方 lint 会主动提醒这一条（沙盒实跑得到的原句：
#   "It is advised to set config.check_conflicting_properties to True."）
# 作用：防止 style 属性互相打架。属官方最佳实践九条之一。
# 出处：（未公开的内部台账） 规范一
define config.check_conflicting_properties = True

# ---- 占位素材：全部现场生成，零外部文件 ----
# 用 image 语句定义，Solid() 与 Text() 都是引擎内置 displayable，不需要任何素材文件
image lab_bg_dark = Solid("#101820")
image lab_bg_grey = Solid("#2a2f36")
image lab_bg_warn = Solid("#3a2020")
image lab_title = Text("renpy-lab", size=48, color="#e8e8e8")
image lab_note = Text("沙盒实测工程 · 素材全部现场生成", size=20, color="#9aa4b0")

# ---- 共享角色（真常量，用 define）----
# 名字必须用 _(...) 包裹，否则该角色名在多语翻译里会缺一角
# （反面教材出处：（未公开的内部台账） §4，Carpe Diem 12 语翻译缺角色名）
define lab_n = Character(None, kind=nvl)
define lab_a = Character(_("Alice"), color="#8fd3ff")
define lab_b = Character(_("Bruno"), color="#ffd28f")
define lab_sys = Character(_("System"), color="#b0b8c0")

# ---- 状态治理示范（C 队领地，见任务书 C5）----
# 官方语义（（未公开的内部台账） §6.1）：
#   define a = 1        -> 不保存（define 声明的变量不参与变更跟踪）
#   define o = object() -> 不保存
#   default c = 17      -> 保存
#   $ b = 1             -> 保存
#   $ o.value = 42      -> 不保存！！（改对象的字段不触发保存）
# 官方原话："only b and c will be saved"
#
# 因此：一切会变的量一律 default，且复合状态修改时整体重新赋值以触发变更检测。
default lab_flags = set()          # flag 集合：改法 lab_flags = lab_flags | {"x"}，不要 lab_flags.add("x")
default lab_affinity = {}          # 好感度表：改法整体重新赋值
default lab_visited = []           # 已到达的结局，供回收展示
default lab_probe_log = []         # 各队实测留痕

# ---- 统一转场（B/C 队实验用，见任务书 C2）----
# Carpe Diem 的做法：把引擎所有可能跳变的位置一次性钉成同一个 Dissolve
# 出处：（未公开的内部台账） §1.1（GPL-3.0，只学思路不搬码）
define config.enter_transition = Dissolve(0.5)
define config.exit_transition = Dissolve(0.5)
define config.game_main_transition = Dissolve(0.5)
define config.say_attribute_transition = Dissolve(0.5)
define config.intra_transition = Dissolve(0.5)
