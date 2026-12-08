# =====================================================================
# a_probe.rpy —— A 队实验区间（翻译与本地化）
#
# 领地：A 队独占。文件名必须以 a 开头，label 与 screen 名必须以 a_ 开头。
# 契约：（未公开的内部台账） 第五节
# 任务书：（未公开的内部台账）
#
# 主代理只放了一个能被 `call a_probe` 调到的最小 stub，内容留给 A 队填。
# 下面列出建议的实验骨架，按任务书 A1~A5 展开。
# =====================================================================

label a_probe:
    scene lab_bg_dark
    lab_a "A 队实验区间。往这里加你的探针。"

    # ---- A1 translate 与 tl/ 结构 ----
    # 建好探针后，用官方 CLI 生成翻译模板并核实 ID 格式：
    #   <RenPySDK>\renpy.exe <仓库根>\sandbox\renpy-lab translate english
    #   ... translate english --count        只报缺失不写文件
    #   ... translate english --empty        生成空译文
    #   ... translate english --strings-only 只出界面字符串
    #   ... translate english --common-only  只出引擎公共词条
    # ID 官方算法：<RenPySDK>\renpy\translation\__init__.py:343-358
    #   格式 <label>_<8位十六进制MD5摘要>；撞车后缀 _N 编码为「基准key+N」，计数按 label 独立
    #
    # 建议在这里埋：同一句台词重复出现两次（验撞车后缀 _1）、
    #               一句带变量插值的台词（验插值不自动翻译）、
    #               一个漏包 _(...) 的角色名（验 12 语缺一角）

    # ---- A2 dialogue.tab 导出 ----
    #   <RenPySDK>\renpy.exe <本工程> dialogue english --strings
    # 核实：哪些列有什么、给语言参数时输出译文还是原文、能否回填

    # ---- A3 config.auto_voice ----
    # 建议探针：define config.auto_voice = "voice/{id}.ogg"
    #   核实 {id} 与翻译 ID 是否同一套摘要算法（决定配音能否跨语言复用）
    #   配套：config.voice_filename_format、Character(voice_tag=)、ToggleVoiceMute()、
    #         VoiceReplay()、voice_can_replay()、voice sustain
    # ⚠️ 沙盒不引入任何音频文件（契约红线），只核实「文件存在即播放」的判定逻辑与 {id} 生成

    # ---- A4 多语言切换与 RTL ----
    # 建议探针：Language() action 的确切行为、config.rtl 全局开启对 LTR 排版的影响
    # ⚠️ 界面弹性的具体 screen/style 做法属 B 队领地，需要时在 inbox 留 requests-to-B.md

    # ---- A5 裁定 23 号报告的 8 项未证实 ----
    # 每项给 ✅/⚠️/❓ 裁定 + 命令原文 + 输出片段

    $ lab_probe_log = lab_probe_log + ["a_probe"]
    return
