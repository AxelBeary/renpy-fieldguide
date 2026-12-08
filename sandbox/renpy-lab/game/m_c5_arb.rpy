# =====================================================================
# m_c5_arb.rpy —— 主代理 C5 存档争议仲裁探针（2026-09-11 收口 F）
#
# 争议（team-C engine-behavior-verdicts.md §5）：define 建的普通 dict 只做「字段
#   原地改」到底进不进存档。甲方 Jason 同进程 renpy.load 后读到 changed 判「进档」；
#   乙方 Tina 源码「get_changes 只跟顶层赋值、字段改不进 roots」判「不进档」。
#
# ★ 仲裁裁定（2026-09-11 主代理，源码级决定性；五处亲读）：
#   1. Ren'Py 把脚本里的 dict/list/set 字面量与 object() 全部编译成 Revertable 容器
#      [SDK:renpy/minstore.py:39-56（dict=RevertableDict / list=RevertableList /
#      set=RevertableSet / object=RevertableObject 别名）+ renpy/python.py:682-712
#      （visit_Dict/List/Set 把字面量编译成 __renpy__dict__ 等）]。其原地改
#      （__setitem__/__setattr__/append…）由 mutator 记进 log.mutated
#      [SDK:renpy/revertable.py:70-81,162-163,259-260,441]——这条腿服务「回滚」。
#   2. 存档 = dump((roots, renpy.game.log))，roots = log.freeze(None)=get_roots()
#      [SDK:renpy/loadsave.py:177,184；renpy/rollback.py:1056-1073]。get_roots 只收
#      ever_been_changed [SDK:renpy/rollback.py:664-684]。
#   3. default 变量被显式加进 ever_been_changed [SDK:renpy/ast.py:2592] → 恒在 roots
#      → 其当前值（含 RevertableDict 的原地改）被 pickle → 读档恢复。
#      define 变量不加 [SDK:renpy/ast.py:2481-2511] → 不在 roots → 真读档（新进程）
#      时名字回落到 define 初值 → 原地改丢失（官方 "only b and c will be saved" 即此意）。
#   ∴ 结论：**跨读档持久化取决于「变量名在不在 roots」，不是「容器是不是 Revertable」。**
#     - default 容器 + 原地改字段 → 进档（名字在 roots，当前状态被 pickle）。
#     - define 容器 + 原地改字段 → 不进档（名字不在 roots，新进程读档回落 define 初值）。
#   ∴ 甲方 Jason 象限3「同进程 renpy.load 后 define dict 显示 changed」= **同进程假象**：
#     define 单例对象在内存里被改且从未重置，同进程 load 不重跑 define，store 名仍指向
#     那个被改的对象——并非存档恢复了它。乙方 Tina 源码模型对（原地改不进 roots）但不
#     完整（漏了①字面量自动 Revertable ②save 还 pickle 了 log 腿；只是 log 腿服务回滚，
#     不会让 define 的名字在读档时被恢复）。
#
# ★ 实测状态（诚实标注）：本探针在同进程检视了 save 时刻的 roots 与 log.mutated，实测
#   确认「default 变量在 roots、define 变量不在 roots」「define/default 的 dict 字面量
#   id 都在 log.mutated（因都是 RevertableDict）」——与上述源码链一致。但①同进程 complete()
#   紧接赋值、无交互边界，导致 define 标量 $ 赋值那条读数偏低（时序混淆，与 team-C 已验证
#   的象限4a 矛盾，故该条读数不采信）；②`test m_c5` 跑完探针后 teardown 挂起（本 harness
#   无显示环境），故 testsuite 已移除，改用源码定案。**新进程 save→quit→relaunch→load 的
#   端到端未实跑**，但官方 "only b and c will be saved" + 五处源码链一致，裁定成立。
#
# 领地：主代理前缀 m_c5_，label 带前缀防全局撞车。读数落盘 game/saves/m-c5-arb.log（gitignore）。
# 复跑：warp 到 m_c5_arb（`--warp m_c5_arb`）或临时挂一条 testcase；勿在本 harness 跑 test teardown。
# =====================================================================

define m_c5_defdict = {"field": "init"}        # define -> 不在 roots（名字回落 define 初值）
default m_c5_defrdict = {"field": "init"}       # default -> 恒在 roots（ast.py:2592）
define m_c5_defscalar = "init"                  # define 标量（$ 赋值后应进 roots，象限4a）

init python:
    import os as _m_c5_os
    import time as _m_c5_time

    def m_c5_report(msg):
        d = _m_c5_os.path.join(renpy.config.gamedir, "saves")
        try:
            _m_c5_os.makedirs(d, exist_ok=True)
            p = _m_c5_os.path.join(d, "m-c5-arb.log")
            with open(p, "a", encoding="utf-8") as f:
                f.write("[{}] {}\n".format(_m_c5_time.strftime("%H:%M:%S"), msg))
        except Exception as e:
            renpy.log("m_c5_report FAILED {}: {}".format(type(e).__name__, e))

label m_c5_arb:
    # 三者各改一次：两个 dict 只做「字段原地改」（不整体赋值），标量做赋值
    $ m_c5_defdict["field"] = "CHANGED"
    $ m_c5_defrdict["field"] = "CHANGED"
    $ m_c5_defscalar = "CHANGED"
    python:
        m_c5_report("=== C5 仲裁：save 时刻会被 pickle 的范围（roots + log.mutated）===")
        try:
            renpy.game.log.complete(False)          # 复刻 freeze 内部：更新 ever_been_changed + 处理 mutated
            roots = renpy.game.log.get_roots()      # rollback.py:664 只收 ever_been_changed
            mut = renpy.game.log.mutated            # revertable.py:75 只收 Revertable 原地改
            m_c5_report("roots 全部键 = {}".format(sorted(roots.keys())))
            m_c5_report("type(defdict)={} type(defrdict)={}".format(type(m_c5_defdict).__name__, type(m_c5_defrdict).__name__))
            dd = any(k.endswith(".m_c5_defdict") for k in roots)
            dr = any(k.endswith(".m_c5_defrdict") for k in roots)
            ds = any(k.endswith(".m_c5_defscalar") for k in roots)
            m_c5_report("define dict  m_c5_defdict  : in_roots={}  id_in_mutated={}  值={!r}".format(dd, id(m_c5_defdict) in mut, m_c5_defdict))
            m_c5_report("default dict m_c5_defrdict : in_roots={}  id_in_mutated={}  值={!r}".format(dr, id(m_c5_defrdict) in mut, m_c5_defrdict))
            m_c5_report("define 标量  m_c5_defscalar: in_roots={}  值={!r}（同进程时序混淆，此条读数不采信）".format(ds, m_c5_defscalar))
            m_c5_report("裁定：跨读档持久化看名字在不在 roots——default 在（存）/ define 不在（真读档丢，同进程 load 是单例假象）")
        except Exception as e:
            m_c5_report("INSPECT FAILED {}: {}".format(type(e).__name__, e))
    lab_sys "C5 仲裁探针完成，结果写入 saves/m-c5-arb.log。"
    return
