# 自测 1b 夹具 · testcase 入边口径验证：
# ending_a 只被 run Jump 引用，若工具不把 testcase 引用算入边，ending_a 会被误报不可达。

testsuite fixture:

    testcase ending_check:
        run Jump("ending_a")
        advance
        advance
