# =============================================================
# 自测 1a 夹具 · 干净小工程
# 预期：0 不可达 / 0 孤儿 / 0 死分支 / 退出码 0
# 关键验证点：next_label 的唯一入边是 fallthrough_demo 的"落穿"——
#   若工具漏加落穿边，next_label 会被误报为孤儿（假阳性）。
# =============================================================

label start:
    menu:
        "先打个招呼":
            call fallthrough_demo from _call_ft
        "直接结局":
            jump ending

label fallthrough_demo:
    "demo：本 label 结束后没有 return，顺序流入下一个 label。"

label next_label:
    "next：我的唯一入边是上面的落穿。"
    return

label ending:
    "ending。"
    return
