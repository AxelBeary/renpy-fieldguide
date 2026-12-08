# 演出效果配方（小说改编常用场景→代码对照）

每条都是完整可运行模式，可直接按场景套用。变量名按 assets_map 替换。

## 配方 1：场景切换三件套（最常用）

小说"第二天清晨，她来到了码头" →

```renpy
label ch02_sc01_dock:
    scene bg dock morning with dissolve
    play music theme_dock if_changed
    "清晨的码头，雾还没散。"
```

## 配方 2：角色入场/退场/换位

```renpy
show eileen happy at left with moveinleft       # 入场
show marco angry at right with moveinright
marco "你来了。"
show eileen at center with move                 # 换位（同 tag 换属性保留）
hide marco with moveoutright                    # 退场
```

双人对话规则：说话者 `at center` 或向前，听者 `at left/right`；谁说话换谁的位置。

## 配方 3：表情差分连续切换

```renpy
e neutral "是这样吗？{nw}"
show eileen surprised
extend "！"                                     # 话音未落变惊讶
show eileen sad
e "……我知道了。"
```

layeredimage 场景直接用属性：`e surprised "！"`。

## 配方 4：震动 / 闪白 / 冲击（克制使用）

```renpy
with hpunch                                     # 水平震动（自带）
define flashbulb = Fade(0.1, 0.0, 0.5, color="#fff")
with flashbulb                                  # 闪白（雷声/爆炸配 play sound sfx_thunder）
```

持续震动用 ATL（放到脚本头部）：

```renpy
transform quake:
    linear 0.05 xoffset -10
    linear 0.05 xoffset 10
    linear 0.05 xoffset -6
    linear 0.05 xoffset 0

label crash:
    show bg road at quake                       # 整个背景抖
    play sound sfx_crash
    pause 0.3
    show bg road                                # 回正
```

## 配方 5：回忆 / 闪回

```renpy
define flashback = Fade(0.5, 0.5, 0.5)          # 黑场停留的过场

scene bg playground dusk with flashback
play music theme_memory fadein 2.0
"那年夏天……"
scene bg dock night with flashback              # 回到现在
stop music fadeout 1.0
```

回忆滤镜用预制的半透明泛黄蒙版图（assets 里放一张 amber_overlay.png）：

```renpy
scene bg playground dusk with flashback
show amber_overlay behind eileen                # 蒙版盖住背景，位于角色之后
```

需要更复杂的色彩变换时用 `matrixcolor`（见官方文档 matrixcolor.html），不要在 AT 里手写未定义的回调函数。

## 配方 6：时间流逝 / 章节过场

```renpy
label chapter_2:
    scene black with dissolve
    show text "第二章　雨季" with dissolve
    pause 2.0
    hide text with dissolve
    jump ch02_sc01
```

或用 `nvl clear` 做长叙述过渡。日期字幕用 `show text` 即可，无需图。

## 配方 7：BGM 情绪分段（防重启）

```renpy
play music theme_tense if_changed               # 每场开头都写，同曲不重启
# 危机解除：
play music theme_calm fadeout 2.0
```

渐强渐弱用 volume：

```renpy
play sound sfx_heart volume 0.3
```

## 配方 8：环境音循环（audio 通道叠加）

```renpy
play audio amb_rain loop                        # audio 通道可与 BGM 并存
play music theme_rain if_changed
# 雨停：
stop audio fadeout 2.0
```

`audio` 通道支持多文件同时播放但不支持 queue/stop 单个——需要单独停止时用自定义通道：

```renpy
init python:
    renpy.music.register_channel("ambient", mixer="sfx", loop=True)
play ambient amb_rain
stop ambient fadeout 2.0
```

## 配方 9：打字机续行（文本演出）

```renpy
e "门外传来了脚步声——{nw}"
$ renpy.pause(0.8)                              # 悬念停顿（可被点击跳过）
e "{fast}咔哒。门开了。"
```

`{fast}` 让 `{nw}` 断行后前文瞬间重显，形成"话说一半"的演出。纯停顿优先用 `{w=1.0}` 而非 `$ renpy.pause`。

## 配方 10：心跳/低语的强调字

```renpy
e "她的声音{color=#f00}突然低了下去{/color}。"
narrator "{i}（心跳声）{/i}{w=1.0}{nw}"          # 拟声/心理描写用斜体括号
```

拟声词直接进旁白，不要滥用音效；有对应 sfx 资产才加 `play sound`。

## 配方 11：分屏对照（两个地点）

```renpy
scene bg dock night with dissolve
show bg school night as school at left          # 子句可任意顺序，惯例 as 前置
show bg dock night as dock at right
```

慎用；一般用"黑场+字幕"切换地点更稳。

## 配方 12：选项前后钩子

```renpy
menu:
    "推开那扇门":
        play sound sfx_door_open
        jump sc_door
    "转身离开":
        play sound sfx_step_run
        jump sc_leave
```

选项块的音效放分支内第一行，保证选择即反馈。菜单 caption 用小说原文的疑问句。

## 配方 13：多轴关系数值（存档安全写法）

多轴好感/特质系统，统一走「default 集中声明 + 整体重赋值」：

```renpy
default rel = {"warm_cold": 0, "honest_deceit": 0}   # 成对反义轴，default 集中声明

label sc_dock_choice:
    menu:
        "陪她等船":
            $ rel = dict(rel, warm_cold=rel["warm_cold"] + 1)      # 整体重赋值
            jump sc_wait
        "先去追那个人":
            $ rel = dict(rel, honest_deceit=rel["honest_deceit"] - 1)
            jump sc_chase
```

- **为什么整体重赋值**：default dict 的整体重赋值 8.5.3 沙盒存→读回归实测可被存档完整跟踪，探针读数原文如下（逐字抄自 C5 存→读四象限回归记录 `c5-raw.md` L28-L32；`4b` 即「default dict 整体重赋值」象限，`3_dict_field_edit: expect KEEP': False` 是「原地改字段」的反向证据）：

  ```text
  [C5] VERIFY 四象限裁定 {'1_pure_define_untouched: expect KEEP': True,
                          '2_default_changed: expect RESTORED': True,
                          '3_dict_field_edit: expect KEEP': False,
                          '4a_define_reassigned: expect RESTORED': True,
                          '4b_whole_reassign: expect RESTORED': True}
  ```

  运行时要改的状态一律 default 声明、经统一入口整体重赋值，不依赖"原地改字段"的存档行为。
- 写法来源：B 队提案 S7（[外部提案:（内部取证记录，未随库公开）]，B2 #17 代码面验证 lint 过；手法源出 SH script.rpy:1461）。与 C5 象限 4b 实测互证后采纳。

## 配方 14：素材屏幕适配（4:3 素材 → 16:9 屏，通用解）

素材宽高与屏幕不符（如 4:3 图铺 16:9 屏）时：背景要「等比铺满、居中裁上下、不留白不过放大」，立绘要「脚不出镜、显示大半身」——视觉小说通用适配。核心是 init 阶段拿到素材真实像素尺寸再算 zoom。**以下代码 8.5.3 真实工程实测跑通。**

**① init 阶段读图尺寸：只解析文件头，禁止完整解码**

```renpy
init -1 python:                          # 必须早于 image 定义（init 0）；config.screen_* 在 gui.rpy(init -2) 已就绪
    def _img_size(path):
        import struct
        with renpy.loader.load(path, directory="images") as f:
            head = f.read(24)
            if head[:8] == b'\x89PNG\r\n\x1a\n':       # PNG：IHDR 宽高在 16-24 字节
                return struct.unpack('>II', head[16:24])
            if head[:2] == b'\xff\xd8':                 # JPEG：前 256KB 扫 SOF marker
                f.seek(0)
                data = f.read(262144)
                i, n = 2, len(data)
                while i + 9 < n:
                    if data[i] != 0xFF:
                        i += 1
                        continue
                    m = data[i + 1]
                    if m == 0xFF:
                        i += 1
                        continue
                    if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                        return struct.unpack('>HH', data[i + 5:i + 9])[::-1]   # SOF 先高后宽 → 反转成 (w,h)
                    if m == 0xD8 or m == 0x01 or 0xD0 <= m <= 0xD7:
                        i += 2
                    else:
                        i += 2 + struct.unpack('>H', data[i + 2:i + 4])[0]
        return (0, 0)
```

- 🔴 **`im.Image(path).get_size()` 不存在**（8.5.3：`im.Image` 是 displayable，无 `get_size` → AttributeError；`get_size()` 是 pygame surface 的方法，不是 Image 的）。`im.cache.get(...).get_size()` 需显示模块已初始化，headless lint 下不稳。**文件头解析绕开这一切，且不解码整图**——`pygame.image.load` 会完整解码，autoreload 每次 init 解码数十张 4K 图会卡好几秒。

**② 背景 cover（等比铺满、居中裁切）**

```renpy
init -1 python:
    def cover_bg(path, tw=None, th=None):
        tw = tw or config.screen_width
        th = th or config.screen_height
        w, h = _img_size(path)
        z = max(tw / float(w), th / float(h))              # 取大者 → 铺满不留白
        return Transform(path, zoom=z, xalign=0.5, yalign=0.5, subpixel=True)

image bg s1 = cover_bg("bg/s1_dock.jpg")
```

**③ 立绘 fit（脚不出镜、大半身、顶边留边）**

```renpy
init -1 python:
    def fit_char(path, ratio=1.3, top_margin=0.03):
        w, h = _img_size(path)
        z = (config.screen_height * ratio) / float(h)      # 立绘高 = 屏高 × ratio，脚超屏底被裁 → 不出镜
        return Transform(path, zoom=z, yalign=0.0, yoffset=config.screen_height * top_margin, subpixel=True)

image eileen body = fit_char("char/eileen/body.png", 1.5)  # ratio：1.3≈膝上 1.5≈腰上 1.8≈胸上
```

- 🔴 **站位 / 进出场 transform 不要写 `yalign 1.0`**：at-transform 会把立绘脚底拉回屏幕底 → 脚又出镜。垂直定位统一交给 `fit_char`（`yalign 0` + 小 `yoffset`），站位 transform 只管 `x`（`xalign`/`xpos`）。
- `Transform(path, ...)` 直接吃路径字符串当 child，**不用 `Frame`**（Frame 是九宫格拉伸，背景用它会变形）；`subpixel=True` 让缩放边缘平滑。
