## 自拟测试 tl 文件 —— 仅供 dialogue_tab_tool.py 自测使用。
## 本文件全部内容为自拟测试样本,不代表任何真实游戏译文。
## 同目录的 fixture_dialogue_selfmade.tab 亦为自拟样本。

translate zh_hans demo_1a2b3c4d:

    # guide "demo line one"
    guide "demo line one"

translate zh_hans demo_5e6f7a8b:

    # guide "demo line two"
    guide "demo line two"

translate zh_hans demo_9c0d1e2f:

    # guide "demo line three"
    guide "demo line three"

translate zh_hans demo_dup0001:

    # guide "demo line three"
    guide "demo line three"

translate zh_hans demo_multi0001:

    # menu:
    #     "自拟选项甲":
    #         jump demo_end
    menu:
        "自拟选项甲":
            jump demo_end

translate zh_hans strings:

    old "自拟字符串原文"
    new "自拟字符串译文"
