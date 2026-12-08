# -*- coding: utf-8 -*-
"""回归测试样本规格 —— **单一事实源**。

make_fixtures.py 按本文件生成坏样本，run_regression.py 按本文件跑闸门并断言。
两边都只读这里，杜绝"样本与期望漂移"。

设计原则（2026-09-03 用户拍板做档一时定下）：
1. 每个样本埋**一类**已知陷阱，且陷阱全部来自本项目真实事故或真实边界，不臆造。
2. 每个闸门都要有**干净样本**（防过度报警）——只测"能抓到坏的"不测"不误伤好的"是半个回归。
3. 已知闸门抓不到的陷阱也要建样本，标 gate='GAP'：它记录的是"当前无人看守的口子"，
   将来补了闸门就把 gate 改成对应脚本名，样本立刻变成回归用例。
4. 样本自带合成字体（fontTools 生成，约 600 B），不依赖任何项目的真实字体，可跨项目复用。
5. **组合文字硬纪律（2026-09-03 用户拍板 T3 时登记）**：谚文/泰文等组合文字的样本
   一律码点构造 + `unicodedata.normalize` 生成 + `unicodedata.name()` 官方名反查断言，
   脚本内不写谚文/泰文字面量，期望值不得取自记忆（2026-09-03 曾把 `뭘` 算成
   U+BB3E，实为 U+BB58）。
"""
import unicodedata

LANG = "xx_XX"

# 合成字体 A：ASCII + 泰文区 + 常用西文标点，**不含全角问号 U+FF1F、不含汉字**。
# 对应真实世界的 Sarabun-Light（泰文专用，725 字形）。
FONT_A = "mini_no_fullwidth.ttf"
FONT_A_CPS = (
    list(range(0x20, 0x7F))          # ASCII（含半角 ? U+003F）
    + list(range(0x0E01, 0x0E5C))    # 泰文
    + [0x2026, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D]  # … — ‘ ’ “ ”
)

# 合成字体 B：ASCII + 少量汉字。对应真实世界的 AlibabaPuHuiTi（中文字体）。
FONT_B = "mini_cjk.ttf"
FONT_B_CPS = list(range(0x20, 0x7F)) + [
    0x4E2D, 0x6587, 0x540D, 0x5355, 0x9646, 0x5FD7, 0x8FDC,   # 中文名单
    0x8C22, 0x8C22, 0x5236, 0x4F5C, 0x7EC4,                    # 制作组
]

# 合成字体 C：ASCII + 谚文 jamo（初声/中声/终声）+ 谚文音节「각」U+AC01。
# 专为 G4 编码形态陷阱样本造：字体两种形态（NFC 预组合 / NFD 分解）都有字形，
# 陷阱不在字体层而在术语比对层（gen_whitelist.py 精确字面匹配会因编码形态不一致
# 给出假阴性）。
FONT_C = "mini_hangul_jamo.ttf"
FONT_C_CPS = (
    list(range(0x20, 0x7F))          # ASCII
    + list(range(0x1100, 0x1113))    # 初声 jamo U+1100 ᄀ .. U+1112 ᄒ
    + list(range(0x1161, 0x1176))    # 中声 jamo U+1161 ᅡ .. U+1175 ᅵ
    + list(range(0x11A8, 0x11C3))    # 终声 jamo U+11A8 ᆨ .. U+11C2 ᇂ
    + [0xAC01, 0x2026]               # 谚文音节「각」U+AC01 + 省略号 U+2026
)


# ------------------------------------------------------------------ 样板文本

def gui(language="unicode", text_font=FONT_A, name_font=None, extra=""):
    """标准 gui.rpy：字体 + language 通路。"""
    nf = name_font or text_font
    return (
        'define gui.language = "%s"\n'
        'define gui.text_font = "%s"\n'
        'define gui.name_text_font = "%s"\n'
        'define gui.interface_text_font = "%s"\n' % (language, text_font, nf, nf)
    ) + extra


def style_fonts(body):
    """tl/<lang>/style_fonts.rpy：语言级字体覆盖。"""
    return "translate %s python:\n%s" % (LANG, body)


def block(bid, src, trans, anchor="day01.rpy:1"):
    """一个标准 translate 块。格式硬约束（来自 extract.py 的解析口径）：
    translate 行必须顶格；原文注释必须 4 空格 + #；块以顶格 # 或下个 translate 结束。"""
    return ("# game/scripts/%s\n"
            "translate %s %s:\n"
            "\n"
            "    # %s\n"
            "    %s\n"
            "\n" % (anchor, LANG, bid, src, trans))


def strings_block(pairs):
    """translate strings 块（UI 词条，old/new 结构）。"""
    out = "translate %s strings:\n\n" % LANG
    for i, (old, new) in enumerate(pairs):
        out += "    # 00gui.rpy:%d\n    old \"%s\"\n    new \"%s\"\n\n" % (i + 1, old, new)
    return out


def NL(*ls):
    """把若干行拼成文件正文。本轮三次语法错均出在手写转义上（双引号里嵌双引号、
    多行串写成裸换行），所以含引号的样本正文一律走本助手拼，不在字面量里写转义。"""
    return chr(10).join(ls) + chr(10)


Q = chr(34)


def strings_pair_with_tail(old, new, tail_note):
    """一条带**尾随注释**的 old/new 对（注释里放英文双引号）。
    钉反方格3 D1：按首到尾引号取内容会把注释吞进译文 ⇒ strings 通道真未译被报成已译。"""
    return NL('translate %s strings:' % LANG, '', '    # 00gui.rpy:11',
              '    old ' + Q + old + Q,
              '    new ' + Q + new + Q + ' # ' + tail_note)


def say_block_two_statements(src1, trans1, trans2):
    """一个块内两条源注释、三行译文（extend 这类合法写法）。
    钉反方格3 D3：行数不等不等于形变，译文侧多出的行不得误报 unverified。"""
    return NL('# game/scripts/day01.rpy:1',
              'translate %s day01_a_11111111:' % LANG, '',
              '    # hero ' + Q + src1 + Q,
              '    hero ' + Q + trans1 + Q,
              '    extend ' + Q + trans2 + Q)


SRC_DAY01 = ('label day01_start:\n'
             '    scene bg room\n'
             '    "中文旁白一句。"\n'
             '    hero "中文台词一句。"\n'
             '    return\n')
SRC_EMPTY = "label nothing:\n    return\n"

# 原文用三引号跨行写 say 语句（本项目 day03 诗句块的真实形态）。
# Ren'Py 生成翻译模板时会把它压成单行、各段用单个空格连接写进 # 注释。
SRC_TRIPLE = ('label day01_start:\n'
              '    poetry """第一行{p}\n'
              '    第二行{p}\n'
              '    第三行"""\n'
              '    return\n')

# GAP 样本专用原文：只含一句，与译文块引文一一对应。
# 为何需要：GAP 判定要求“所有闸门全绿”，若原文多一句而译文只给一块，
# content_match 会报无关的 [漏译] → GAP 会被误判为“已有闸门抓到”而 FAIL。
# （2026-09-03 收口修正 CLEAN_MARK 假绿后暴露：旧判定“任意一天全 0 就算绿”把这三个
#   无关报警蒙过去了，收紧后就露了出来。）
SRC_ONE_NARRATION = ('label day01_start:\n'
                     '    scene bg room\n'
                     '    "中文旁白一句。"\n'
                     '    return\n')
SRC_ONE_HERO = ('label day01_start:\n'
                '    scene bg room\n'
                '    hero "中文台词一句。"\n'
                '    return\n')

# ------------------- 2026-10-02 回馈批（预填骨架判据）专用素材 -------------------
# 原文与译文必须用**同一个变量**：逐字节相同是本批判据的触发条件，手抄两遍极易
# 写成形近字（回馈 create-skill 条：中文错形要进机检清单，不靠记性）。
PREFILL_SAY = '"中文旁白一句。"'
# 西里尔 тест 一律码点构造（组合文字硬纪律：不写形近字面量、期望值不取自记忆）：
# U+0442 т / U+0435 е / U+0441 с / U+0442 т
CYR = "".join(chr(c) for c in (0x0442, 0x0435, 0x0441, 0x0442))


# ------------------------------------------------------------------ 样本定义

class Case(object):
    def __init__(self, cid, gate, why, expect, files, fonts=None, langs=None, extra=None):
        self.cid = cid            # 样本 ID（也是 fixtures 下的目录名）
        self.gate = gate          # 目标闸门脚本名；'GAP' = 当前无闸门能抓
        self.why = why            # 这个陷阱的来源（真实事故/真实边界）
        self.expect = expect      # 期望：dict(exit=, contains=, absent=, notes=)
        self.files = files        # {相对 game/ 的路径: 内容}
        self.fonts = fonts or {}  # {字体文件名: 码点列表}
        self.langs = langs or [LANG]
        self.extra = extra or {}  # T4：{相对样本目录（非 game/）的路径: 内容}，如 exempt.json


def _f(cid, gate, why, expect, files, fonts=None, extra=None, langs=None):
    return Case(cid, gate, why, expect, files, fonts, langs=langs, extra=extra)


def _nfd(s):
    """NFD 分解形生成器（T3 硬纪律实现）。
    一律用 `unicodedata.normalize('NFD', 预组合字)` 生成，不手敲谚文字面量。
    双重断言：①分解形 ≠ 预组合形（否则本样本无意义）；
               ② NFC 回环能还原（防错拼，堆 U+1100/U+1161/U+11A8 字面量易写错）。
    """
    out = unicodedata.normalize("NFD", s)
    assert out != s, "NFD 分解形应与预组合形不同（否则本样本无意义）"
    assert unicodedata.normalize("NFC", out) == s, "NFC 回环必须还原（防错拼）"
    return out


def _hangul_names(s):
    """反查官方 Unicode 名称（硬纪律：期望值不得取自记忆）。"""
    return ["U+%04X %s" % (ord(c), unicodedata.name(c, "<unnamed>")) for c in s]


CASES = [

    # ===================== A. 字体覆盖闸门 font_coverage.py =====================

    _f("F1_fullwidth_punct", "font_coverage.py",
       "真实事故（2026-09-03 泰语版已发行）：神秘角色名牌是全角问号 U+FF1F，"
       "泰语字体 Sarabun 无此字形，三章 7 行渲染成空心方块。",
       dict(exit=0, contains=["U+FF1F", "WARN"], absent=["BLOCKED"],
            notes="告警模式退出码必须为 0（不拦发布），但必须报出该码点"),
       {"gui.rpy": gui(),
        "scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: (
            block("day01_a_11111111", '"\uff1f" "\u9646\u5fd7\u8fdc\uff1f"', '"\uff1f" "hero?"')
            + block("day01_a_22222222", '"\u4e2d\u6587\u65c1\u767d"', '"\u0e2a\u0e27\u0e31\u0e2a\u0e14\u0e35 ok?"', "day01.rpy:2")),
        },
       fonts={FONT_A: FONT_A_CPS}),

    _f("F2_thaic90_guard", "font_coverage.py",
       "真实教训（泰文方块案四轮试错）：language=thaic90 会把泰文重编码到私有区 U+F700+"
       "（renpy/text/extras.py），此时 cmap 模型整体失真，天真校验会给假结论。",
       dict(exit=1, contains=["BLOCKED", "thaic90"], absent=["缺字形"],
            notes="护栏必须硬拒判，不许给出 PASS 或 WARN"),
       {"gui.rpy": gui(language="thaic90"),
        "scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: block("day01_a_11111111", '"\u4e2d\u6587"', '"\u0e2a\u0e27\u0e31\u0e2a\u0e14\u0e35"'),
        },
       fonts={FONT_A: FONT_A_CPS}),

    _f("F3_inline_font_no_falsepos", "font_coverage.py",
       "真实边界（本项目实测）：制作名单里未翻的中文名用内联 {font=中文字体} 强制走中文字体。"
       "不解析内联标签会对 ko/th 报出几十个假缺字（实测 ko 13 / th 48）。"
       "这是**防过度报警**样本：将来谁把内联解析简化掉，本样本立刻红。",
       dict(exit=0, contains=["缺字形 0 种"], absent=["U+4E2D", "WARN"],
            notes="内联段用字体 B 校验，默认字体 A 无汉字也不许误报"),
       {"gui.rpy": gui(),
        "scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: block(
            "day01_a_11111111", '"\u8c22\u8c22"',
            '"{font=%s}\u4e2d\u6587\u540d\u5355{/font} ok"' % FONT_B),
        "tl/%s/common.rpy" % LANG: strings_block([("Start", "{font=%s}\u5236\u4f5c\u7ec4{/font}" % FONT_B)]),
        },
       fonts={FONT_A: FONT_A_CPS, FONT_B: FONT_B_CPS}),

    _f("F4_nonrendered_excluded", "font_coverage.py",
       "真实边界：# 注释行是原文键、old 行是 UI 查找键，两者都不渲染给玩家。"
       "把它们计入会产生大量假缺字（外部报告就栽在这个口径上）。",
       dict(exit=0, contains=["缺字形 0 种"], absent=["U+FF1F", "U+4E2D"],
            notes="缺字字符只存在于注释行与 old 行，必须不报"),
       {"gui.rpy": gui(),
        "scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: block(
            "day01_a_11111111", '"\uff1f" "\u4e2d\u6587\u53e5"', '"ok?"'),
        "tl/%s/common.rpy" % LANG: strings_block([("\u4e2d\u6587\u83dc\u5355", "Menu")]),
        },
       fonts={FONT_A: FONT_A_CPS}),

    _f("F5_font_file_missing", "font_coverage.py",
       "工程边界：字体文件被改名/漏打包时，闸门不许静默 PASS——那等于没检查。",
       dict(exit=1, contains=["BLOCKED", "找不到"], absent=["PASS"],
            notes="字体缺失必须 BLOCKED，不能当成 0 缺字放行"),
       {"gui.rpy": gui(text_font="not_packed.ttf"),
        "scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: block("day01_a_11111111", '"\u4e2d\u6587"', '"ok"'),
        },
       fonts={FONT_A: FONT_A_CPS}),

    _f("F6_style_fonts_override", "font_coverage.py",
       "真实结构（本项目 ko/th）：语言级 style_fonts.rpy 覆盖默认字体。"
       "闸门必须按覆盖后的字体判，否则拿中文字体去判泰文会得出全错结论。",
       dict(exit=0, contains=["缺字形 0 种", FONT_B], absent=["U+4E2D"],
            notes="覆盖后汉字由字体 B 渲染，必须不报缺字"),
       {"gui.rpy": gui(),
        "scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/style_fonts.rpy" % LANG: style_fonts(
            '    gui.text_font = "fonts/%s"\n    gui.name_text_font = "fonts/%s"\n' % (FONT_B, FONT_B)),
        "tl/%s/scripts/day01.rpy" % LANG: block("day01_a_11111111", '"\u4e2d\u6587"', '"\u4e2d\u6587\u540d\u5355"'),
        },
       fonts={FONT_A: FONT_A_CPS, FONT_B: FONT_B_CPS}),

    # ===================== B. 完整性校验 verify.py =====================

    _f("V1_empty_translation", "verify.py",
       "真实事故（多批次）：空译文会被引擎注册成空白字符串（空≠未翻译，不回退原文），"
       "玩家看到空白确认框。",
       dict(exit=1, contains=['"empty": 1', "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: block("day01_a_11111111", '"\u4e2d\u6587\u53e5"', '""')}),

    _f("V2_placeholder_mismatch", "verify.py",
       "真实事故：{p}/{w} 等占位符在翻译中被吞掉或多加，导致断行/等待时序错乱。",
       dict(exit=1, contains=['"placeholder_mismatch": 1', "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: block(
           "day01_a_11111111", '"\u4e00\u6bb5{p} \u4e8c\u6bb5{p} \u4e09\u6bb5"', '"one{p} two three"')}),

    _f("V3_unescaped_quote", "verify.py",
       "真实事故（2026-08-25，67 处）：译文里的裸引号未转义，单跑 lint 全漏检，"
       "用户实机启动才炸。这是本闸门存在的理由。"
       "【口径实测】verify 的引号检测是“剔掉转义后数奇偶”，所以只有奇数个裸引号才报；"
       "成对嵌套的偶数个裸引号它会放过去，那是 G3 样本记录的口子。",
       dict(exit=1, contains=['"unescaped_quote": 1', "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: block(
           "day01_a_11111111", '"\u4ed6\u8bf4\u597d\u5427"', '"he said "fine ok"')}),

    _f("V4_clean", "verify.py",
       "防过度报警样本：结构正常、占位符一致、引号已转义的块必须 PASS。",
       dict(exit=0, contains=['"empty": 0', '"placeholder_mismatch": 0',
                              '"unescaped_quote": 0', "RESULT: PASS"]),
       {"tl/%s/scripts/day01.rpy" % LANG: (
           block("day01_a_11111111", '"\u4e00\u6bb5{p} \u4e8c\u6bb5"', '"one{p} two"')
           + block("day01_a_22222222", 'hero "\u4ed6\u8bf4"\u597d"\u5427"',
                   'hero "he said \\"fine\\" ok"', "day01.rpy:2")
           + block("day01_a_33333333", 'poetry "\u8bd7\u53e5{p} \u7b2c\u4e8c\u884c"',
                   'poetry """line one{p}\nline two"""', "day01.rpy:3"))}),

    _f("V5_pass_block", "verify.py",
       "真实边界（2026-08-24 修复）：pass 静默块无引号语句，早期解析器会崩。"
       "本项目 pass 块为 0，但脚本必须防御性处理——跨项目复用时会遇到。",
       dict(exit=0, contains=['"structural_blocks": 1', '"empty": 0', "RESULT: PASS"],
            absent=["Traceback"],
            notes="不许崩。**2026-10-02 Round C 改口径**：pass／nvl clear 这类不含字面量的结构行"
                  "不占可译槽（旧写法记 empty 判 FAIL，在真实语料上成片误红），整块无文案记"
                  " structural_blocks 并放行"),
       {"tl/%s/scripts/day01.rpy" % LANG: (
           "# game/scripts/day01.rpy:1\ntranslate %s day01_a_11111111:\n\n    pass\n\n" % LANG)}),

    _f("V6_prefill_say", "verify.py",
       "**回馈 P0-1（本批存在的理由）**：`renpy.exe <工程> translate <lang>` 生成的骨架把每槽"
       "**预填成源文副本**（filter=null_filter，[SDK:translation/generation.py:565]；strings 侧"
       "[SDK:translation/generation.py:280-284]），只有 `--empty` 才产空串。旧判据只认空串 ⇒"
       "实测 45,234 槽全预填、空串 0、逐文件 434 次调用全 PASS（假绿）。"
       "v2 判据：译文逐字节 == 原文 ⇒ 未译。",
       dict(exit=1, contains=['"untranslated": 1', '"empty": 0', "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: block("day01_a_11111111", PREFILL_SAY, PREFILL_SAY)}),

    _f("V7_second_stmt_prefill", "verify.py",
       "**回馈 P1-4（计数口径）**：一个 translate 块可含多条语句"
       "（[SDK:translation/__init__.py:337-389] create_translate 收到的 block 就是语句列表），"
       "而旧版按块只判首句 ⇒「首句已译、次句仍预填」的块被整块判成已译（又一处假绿）。"
       "v2 按**语句**数槽。",
       dict(exit=1, contains=['"blocks": 1', '"say_slots": 2', '"translated": 1',
                              '"untranslated": 1', "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: (
           "# game/scripts/day01.rpy:1\ntranslate %s day01_a_11111111:\n\n"
           "    # e %s\n    # hero %s\n"
           '    e "第一句已译。"\n    hero %s\n\n'
           % (LANG, PREFILL_SAY, PREFILL_SAY, PREFILL_SAY))}),

    _f("V8_prefill_strings", "verify.py",
       "**回馈 P0-2（整条通道零覆盖）**：旧版 `if e['kind'] != 'block': continue` 把 "
       "strings（界面文案）丢在射程外——实测 de_DE/common.rpy 报 `blocks 0/PASS`，"
       "该文件实有 316 条 old；screens.rpy 镜像报 0，实有 89 条。本样本硬断言"
       "**只含 strings 块的文件必须报非 0**（旧版在这里数不出任何东西）。",
       dict(exit=1, contains=['"blocks": 0', '"strings": 3', '"untranslated": 2',
                              '"latin": 1', "RESULT: FAIL"]),
       {"tl/%s/common.rpy" % LANG: strings_block([
           ("中文旁白一句。", "中文旁白一句。"),
           ("中文旁白二句。", "中文旁白二句。"),
           ("SAVE", "SAVE")])}),

    _f("V9_latin_same_exempt", "verify.py",
       "防过度报警样本（且豁免必须可见）：拉丁同文（SAVE/OK）与纯演出标记同文（{p}）"
       "无法区分故意保留与漏翻，不得判未译；但必须作为豁免计数显式报出——"
       "否则『未译 0』会被读成『全翻完了』。",
       dict(exit=0, contains=['"untranslated": 0', '"latin": 2', '"marks": 1',
                              "RESULT: PASS"]),
       {"tl/%s/scripts/day01.rpy" % LANG: (
           strings_block([("SAVE", "SAVE"), ("OK", "OK")])
           + block("day01_a_11111111", '"{p}"', '"{p}"'))}),

    _f("V10_trailing_note_shape", "verify.py",
       "**反方格1 实跑坐实的假绿（2026-10-02 Round B）**：译者在块内自加一行说明注释时，"
       "旧解析把这条注释也算成译文行 ⇒ 源注释与译文行数不等 ⇒ 退回块级只判首句 ⇒"
       "「次句仍预填」被整块吞掉，而 shape_gap 退回又把槽位缩到 1 ⇒ coverage_gap 装成 0（PASS）。"
       "v2 修正：注释行不占译文槽、配对按语句恢复，缺口只能记 unverified 不得缩分母。",
       dict(exit=1, contains=['"say_slots": 2', '"untranslated": 1', '"unverified": 0',
                              '"shape_gap_blocks": 0', '"coverage_gap": 0', "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: (
           "# game/scripts/day01.rpy:1\ntranslate %s day01_a_11111111:\n\n"
           "    # e %s\n    # e %s\n"
           '    e "first translated."\n'
           "    e %s\n"
           "    # 译者自加的说明行\n\n"
           % (LANG, PREFILL_SAY, PREFILL_SAY, PREFILL_SAY))}),

    _f("V11_missing_line_unverified", "verify.py",
       "**真形变（漏行）不得被当作「已译」**：源注释两句只给一行译文时，配不上的那一槽必须"
       "记 unverified 并默认判 FAIL（闸门不得静默放过未知）；分母仍按 max(源,译) 计，"
       "绝不靠缩小槽位让 coverage_gap 假装为 0。",
       dict(exit=1, contains=['"say_slots": 2', '"unverified": 1', '"coverage_gap": 0',
                              "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: (
           "# game/scripts/day01.rpy:1\ntranslate %s day01_a_11111111:\n\n"
           "    # e %s\n    # e %s\n"
           '    e "only one line translated."\n\n'
           % (LANG, PREFILL_SAY, PREFILL_SAY))}),

    _f("V12_folded_multiline", "verify.py",
       "**反方格2 证伪件（同日第二轮）**：三引号改写块把内容照抄、只把引擎转义的换行"
       "写成空格，旧版逐字节比不等 ⇒ 判「已译」（漏判）。多行串的完成度比对必须同时承认"
       "折叠空白后的同文。",
       dict(exit=1, contains=['"untranslated": 1', '"multiline_blocks": 1', "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: (
           "# game/scripts/day01.rpy:1\ntranslate %s day01_a_11111111:\n\n"
           '    # e "第一行中文\\n第二行中文。"\n'
           '    e """第一行中文 第二行中文。"""\n\n'
           % LANG)}),

    _f("V13_trailing_quote_note", "verify.py",
       "**反方格2 证伪件**：尾随注释里带英文双引号时，`split_quoted` 取「首到尾引号」"
       "会把注释里的引号吞进 payload ⇒ 预填被读成已译（漏判），而 mech_scan 能抓到 ⇒ "
       "两把闸门口径分叉。取 payload 前必须先剪掉字符串外的尾随注释。",
       dict(exit=1, contains=['"say_slots": 1', '"untranslated": 1', "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: (
           "# game/scripts/day01.rpy:1\ntranslate %s day01_a_11111111:\n\n"
           "    # e %s\n" % (LANG, PREFILL_SAY)
           + '    e %s # \u5907\u6ce8\uff1a"\u4fdd\u7559"\n\n' % PREFILL_SAY)}),

    _f("V14_unbalanced_bracket", "verify.py",
       "**反方格2 证伪件**：strings 里 `new \"Salut {a}\"` → `\"Salut {a\"` 这种**悬空括号**，"
       "旧版只比「完整标签多重集」⇒ 两侧都是空集、完全不报（漏判）。必须另做个数配对检查"
       "（与 mech_scan C 档同口径：先剔 [[ 与 {{ 转义再数）。",
       dict(exit=1, contains=['"unbalanced_bracket": 1', "RESULT: FAIL"]),
       {"tl/%s/common.rpy" % LANG: strings_block([("Salut {a}", "Salut {a")])}),

    _f("V15_strings_tail_quote", "verify.py",
       "**反方格3 的硬伤件**：strings 通道当初漏了同一处修复——new 行尾注释里带英文双引号时，"
       "按首到尾引号取内容会把注释一起吞进译文 ⇒ 真未译被报成 PASS、退出码 0，"
       "而同一份文件 mech_scan 判对。教训：一条判据只修 say 不修 strings 等于没修。",
       dict(exit=1, contains=['"strings": 1', '"untranslated": 1', "RESULT: FAIL"]),
       {"tl/%s/common.rpy" % LANG: strings_pair_with_tail(
           u"台词一。", u"台词一。", u"备注：" + Q + u"保留" + Q)}),

    _f("V16_extend_line_no_falsepos", "verify.py",
       "**反方格3 假阳件**：extend 语句这类合法写法会让块内译文行比源注释多出一条，"
       "旧版把行数不等一律当形变并计入 unverified ⇒ 默认 FAIL，把合法块报成缺陷。"
       "现行口径：槽位以源侧为准（一句＝一槽），多重集比对判未译；没人响应的源槽才记 unverified。",
       dict(exit=0, contains=['"say_slots": 1', '"unverified": 0',
                              '"untranslated": 0', "RESULT: PASS"]),
       {"tl/%s/scripts/day01.rpy" % LANG: say_block_two_statements(
           u"中文原文。", u"本番の翻訳。", u"追いの一。")}),

    _f("V17_context_tag_not_placeholder", "verify.py",
       "**反方格3 假阳件**：old 串里的花括号语境标签是引擎查串前就剥除的东西，"
       "译文不写它不是病；旧版按花括号多重集比对 ⇒ 判成占位符缺失（误报一片）。"
       "同时确认：真正的 {p} 与 [var] 丢失仍必须报（与 V2 互为正反对照）。",
       dict(exit=0, contains=['"placeholder_mismatch": 0', '"untranslated": 0',
                              "RESULT: PASS"]),
       {"tl/%s/common.rpy" % LANG: strings_block([
           ("{#musicname}拼图谜题", "パズル問題")])}),

    _f("V18_attr_speaker_prefill", "verify.py",
       "**反方格1 D-A（Round C 头号假绿）**：说话人＋图像属性的两段记号（w calm）是 shipped 语料的主流"
       "台词形态，旧写法只剥**一个**说话人记号 ⇒ 这类源注释被判成译者说明、整块丢源 ⇒ 逐字节预填的未译"
       "根本走不到判据上（真实语料实测 2312 块里 1211 块＝52% 同病）。",
       dict(exit=1, contains=['"say_slots": 1', '"untranslated": 1',
                              '"no_src_comment_blocks": 0', "RESULT: FAIL"],
            notes="判据必须走到，不得退成 WARN 放行"),
       {"tl/%s/scripts/day01.rpy" % LANG: block(
           "day01_a_11111111", 'w calm "中文旁白一句。"', 'w calm "中文旁白一句。"')}),

    _f("V19_interleaved_prefill", "verify.py",
       "**反方格1 D-B**：「注释/译文交错」的块（人修或第三方工具产出），旧 extract 只把块首**连续**"
       "的 `#` 行当源注释，第二条源注释被划进译文区再过滤丢弃 ⇒ 2 句只数 1 槽、次句预填被吞＝假绿。",
       dict(exit=1, contains=['"say_slots": 2', '"untranslated": 1',
                              '"coverage_gap": 0', "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: NL(
           "# game/scripts/day01.rpy:1",
           "translate %s day01_a_11111111:" % LANG, "",
           '    # e "第一句中文。"', '    e "翻訳 one。"',
           '    # e "第二句中文。"', '    e "第二句中文。"', "")}),

    _f("V20_nvl_clear_structural", "verify.py",
       "**反方格1 D-C**：`nvl clear` 这类不含字面量的合法结构块，旧写法记 empty 判 FAIL——"
       "一个完全干净的文件会因为一个结构块整片红（真实语料实测 empty=155）。"
       "现行口径：结构行不占可译槽，整块无文案记 structural_blocks。",
       dict(exit=0, contains=['"structural_blocks": 1', '"empty": 0',
                              '"say_slots": 0', "RESULT: PASS"]),
       {"tl/%s/scripts/day01.rpy" % LANG: NL(
           "# game/scripts/day01.rpy:1",
           "translate %s day01_a_11111111:" % LANG, "",
           "    # nvl clear", "    nvl clear", "")}),

    _f("V21_lead_quote_note", "verify.py",
       "**反方格1 D-D**：译者手写的以引号开头的说明行（`# 「此处专名保留」` 这种形状）旧写法当成一条源语句占槽 "
       "⇒ 干净块被造出 unverified ⇒ 成片 FAIL。现行口径：源注释比译文多且头记号在译文侧完全不出现时"
       "才当说明剔除（真漏行仍走形变判不了，见 V11）。",
       dict(exit=0, contains=['"translated": 1', '"unverified": 0',
                              '"note_lines_ignored": 1', "RESULT: PASS"]),
       {"tl/%s/scripts/day01.rpy" % LANG: NL(
           "# game/scripts/day01.rpy:1",
           "translate %s day01_a_11111111:" % LANG, "",
           '    # "此处专名保留原文"', '    # e "真源句中文。"',
           '    e "本物の翻訳です。"', "")}),

    _f("V22_near_copy_space", "verify.py",
       "**反方格1 D-E**：预填后只多塞一个全角空格（U+3000）——逐字节不等 ⇒ 旧判据判「已译」＝假绿。"
       "现行口径：逐字节之外再比一次「折叠空白 ＋ NFC 归一」的同文。",
       dict(exit=1, contains=['"untranslated": 1', "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: block(
           "day01_a_11111111", 'e "中文台词。"',
           'e "中文台词。' + chr(0x3000) + '"')}),

    _f("V23_unparsed_block_header", "verify.py",
       "**反方格2 D9**：块头解析不上的行（残缺/异形 translate 行）旧写法整块静默跳过 ⇒ 数出 0 槽、"
       "报 PASS、退出码 0——权威闸门对解析不了的内容伪造通过。现行口径：登记 unparsed_block_lines "
       "并缺省判 FAIL（配合 extract.py 放宽的块头正则）。",
       dict(exit=1, contains=['"unparsed_block_lines": 1', "RESULT: FAIL"]),
       {"tl/%s/scripts/day01.rpy" % LANG: NL(
           "translate %s" % LANG, "",
           '    # e "残缺块头。"', '    e "訳。"', "")}),

    # ===================== C. 机械预扫 mech_scan.py =====================

    _f("M1_new_empty", "mech_scan.py",
       "A 项：UI 词条 new 为空 → 玩家看到空白按钮。",
       dict(exit=0, contains=["A-未翻译", "new 为空"]),
       {"tl/%s/common.rpy" % LANG: strings_block([("Start", ""), ("Load", "Load")])}),

    _f("M2_new_equals_old_cjk", "mech_scan.py",
       "A 项（旧口径）：new 与 old 完全相同且含汉字 = 整批漏翻的典型指纹。",
       dict(exit=0, contains=["A-未翻译", "new 与 old 完全相同"]),
       {"tl/%s/common.rpy" % LANG: strings_block([("\u5f00\u59cb\u6e38\u620f", "\u5f00\u59cb\u6e38\u620f")])}),

    _f("M7_dialogue_prefill", "mech_scan.py",
       "回馈 P0-1：旧版 mech_scan 对对话行只做插值检查，对话通道的\"预填未译\"整条在判据外"
       "（14 语骨架全预填时，A 档只数得到 strings 层）。本样本锁住新加的对话预填检测器。",
       dict(exit=0, contains=["A-未翻译", "对话 new 与原文完全相同"]),
       {"tl/%s/scripts/day01.rpy" % LANG: block("day01_a_11111111", PREFILL_SAY, PREFILL_SAY)}),

    _f("M8_prefill_noncjk", "mech_scan.py",
       "回馈 P0-1 判据覆盖面：旧判据是\"相同且**含汉字**\"，泰/韩/俄等非拉丁源语整片漏判。"
       "样本用码点构造的西里尔 тест（组合文字硬纪律：不写形近字面量、期望值不取自记忆）。"
       "拉丁同文不得误报的防过度报警面由 M6_clean 的 (Start, Start) 看护。",
       dict(exit=0, contains=["A-未翻译", "new 与 old 完全相同"]),
       {"tl/%s/common.rpy" % LANG: strings_block([(CYR, CYR)])}),

    _f("M9_dialogue_prefill_multi", "mech_scan.py",
       "**反方格1 证伪件（2026-10-02 Round B）**：一个 translate 块可含多条语句，"
       "旧版把源文装进单个变量（后一条覆盖前一条）且匹配后清空 ⇒ 多语句块里的预填整块漏判。"
       "本样本首句预填、次句真译，必须按语句 1:1 配对逮到首句。",
       dict(exit=0, contains=["A-未翻译", "对话 new 与原文完全相同"]),
       {"tl/%s/scripts/day01.rpy" % LANG: (
           "# game/scripts/day01.rpy:1\ntranslate %s day01_a_11111111:\n\n"
           "    # e %s\n    # e %s\n"
           "    e %s\n"
           '    e "second translated."\n\n'
           % (LANG, PREFILL_SAY, PREFILL_SAY, PREFILL_SAY))}),

    _f("M3_cjk_residue", "mech_scan.py",
       "B 项：译文残留中文。实战教训——英文版曾漏翻 3 处内联说话人标签，靠这条扫描才揪出。"
       "【覆盖面实测】B 项（中文残留）只跑 strings 的 old/new 行——对话行只做 A（预填未译）与 G（插值保真），"
       "所以本样本必须用 strings 结构才测得到（2026-10-02 更新覆盖面描述）。",
       dict(exit=0, contains=["B-中文残留"]),
       {"tl/%s/common.rpy" % LANG: strings_block(
           [("菜单", "translated but 漏了一半")])}),
    
    _f("M4_bracket_unbalanced", "mech_scan.py",
       "C 项：{ } 或 [ ] 不配对 → 引擎解析报错或标签泄漏成正文。同样受“只扫 strings”覆盖面限制。",
       dict(exit=0, contains=["C-括号配对"]),
       {"tl/%s/common.rpy" % LANG: strings_block(
           [("\u4e00\u6bb5{p}\u4e8c\u6bb5", "one{p two")])}),

    _f("M5_triple_unclosed", "mech_scan.py",
       "D 项：三引号多行串未闭合。本项目 day03 诗句用三引号，是稀有但真实存在的结构。",
       dict(exit=0, contains=["D-解析异常"]),
       {"tl/%s/common.rpy" % LANG: (
           "translate %s strings:\n\n    # 00gui.rpy:1\n"
           '    old """line a\nline b"""\n'
           '    new """line a\nline b\n\n' % LANG)}),

    _f("M6_clean", "mech_scan.py",
       "防过度报警样本：干净文件必须报 0 处问题。",
       dict(exit=0, contains=["0 处问题"], absent=["A-未翻译", "B-中文残留", "C-括号配对", "D-解析异常"]),
       {"tl/%s/scripts/day01.rpy" % LANG: block("day01_a_11111111", '"\u4e2d\u6587\u53e5"', '"clean line"'),
        "tl/%s/common.rpy" % LANG: strings_block([("Start", "Start"), ("\u83dc\u5355", "Menu")])}),

    _f("M10_dialogue_prefill_attr_speaker", "mech_scan.py",
       "与 V18 同源的反方格1 D-A：说话人＋图像属性（w calm）的逐字节预填，mech_scan 的对话档"
       "也必须逮住（两把闸门在这一形态上结论必须一致，漂移即缺陷）。",
       dict(exit=0, contains=["A-未翻译", "对话 new 与原文完全相同"]),
       {"tl/%s/scripts/day01.rpy" % LANG: block(
           "day01_a_11111111", 'w calm "中文旁白一句。"', 'w calm "中文旁白一句。"')}),

    _f("M11_only_F_dup_old", "mech_scan.py",
       "**反方格2 死断言自证件①**：只命中 F（重复 old）而 A–E 全 0 的样本。旧 CLEAN_MARK 把"
       "「干净」写死成 A–E 五个档名，F/G 加了判据没跟着改 ⇒ 这种样本会被判「所有闸门都抓不到」，"
       "把已抓到误折算成 GAP-CONFIRMED。本件与 run_regression 的全档位解析互为证明。",
       dict(exit=0, contains=['重复old 2', '未翻译 0', '中文残留 0']),
       {"tl/%s/common.rpy" % LANG: strings_block([
           ("SAVE", "Save"), ("SAVE", "Saved")])}),

    _f("M12_only_G_interp", "mech_scan.py",
       "**反方格2 死断言自证件②**：只命中 G（插值保真）而 A–E 全 0 的样本（对话行把 [name] 丢了）。"
       "同上，专治「干净」预言机漏档。",
       dict(exit=0, contains=['插值保真 1', '未翻译 0']),
       {"tl/%s/scripts/day01.rpy" % LANG: block(
           "day01_a_11111111", 'e "Hello [name]."', 'e "Konichiwa name."')}),

    # ===================== D. 内容级块对账 content_match.py =====================

    _f("C1_missing_translation", "content_match.py",
       "漏译：原文有这句、译文没有任何块承载它。",
       dict(exit=0, contains=["[漏译] 1 条"]),
       {"scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: block("day01_a_11111111", '"\u4e2d\u6587\u65c1\u767d\u4e00\u53e5\u3002"', '"one line"')}),

    _f("C2_ghost_block", "content_match.py",
       "幽灵块：块内引文在原文中不存在（原文已删改/标签改名后的孤儿块）。"
       "实战教训——0.2.3 合并时标签名 morning_linlu→afternoon_linlu 改名产生 55 个孤立块。",
       dict(exit=0, contains=["[幽灵块] 1 个"]),
       {"scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: (
            block("day01_a_11111111", '"\u4e2d\u6587\u65c1\u767d\u4e00\u53e5\u3002"', '"one line"')
            + block("day01_a_99999999", '"\u539f\u6587\u5df2\u7ecf\u5220\u6389\u7684\u53e5\u5b50"', '"ghost"', "day01.rpy:9"))}),

    _f("C3_empty_block", "content_match.py",
       "空块：块内没有任何译文语句。",
       dict(exit=0, contains=["[空块] 1 个"]),
       {"scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: (
            block("day01_a_11111111", '"\u4e2d\u6587\u65c1\u767d\u4e00\u53e5\u3002"', '"one line"')
            + "# game/scripts/day01.rpy:9\ntranslate %s day01_a_99999999:\n\n" % LANG)}),

    _f("C4_clean", "content_match.py",
       "防过度报警样本：原文与译文块一一对应时四项必须全 0。",
       dict(exit=0, contains=["[漏译] 0 条", "[幽灵块] 0 个", "[空块] 0 个",
                          "[增写] 0 个", "[疑似注释行污染] 0 条"]),
       {"scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: (
            block("day01_a_11111111", '"\u4e2d\u6587\u65c1\u767d\u4e00\u53e5\u3002"', '"one line"')
            + block("day01_a_22222222", 'hero "\u4e2d\u6587\u53f0\u8bcd\u4e00\u53e5\u3002"', 'hero "two line"', "day01.rpy:2"))}),

    _f("C5_exempted_overwrite", "content_match.py",
       "**T4 拍板①：台账豁免清单验证**。同样的增写结构（stmts > quotes），"
       "但块 id 在样本目录下的 exempt.json 里被登记豁免 → 期望报 [豁免] 而不报 [增写]。"
       "实战场景：本项目 ko_KR 的 day03_afternoon_xia_23c7de5c 是用户已拍板的韩语专属补句"
       "（台账 K24，ko 块数基准 1404 已登记豁免），必须能通过 --exempt 豁免；"
       "将来若闸门误报未豁免的补句，本样本立刻红。",
       dict(exit=0, contains=["[豁免]", "[增写] 0 个"], absent=["[增写] 1 个"]),
       {"scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: (
            "# game/scripts/day01.rpy:1\ntranslate %s day01_a_11111111:\n\n"
            '    # hero "\u4e2d\u6587\u53f0\u8bcd\u4e00\u53e5\u3002"\n'
            '    hero "one line."\n    hero "extra line the source never had."\n\n' % LANG)},
       extra={"exempt.json": '{"%s": ["day01_a_11111111"]}' % LANG}),

    _f("C6_triple_quoted_source", "content_match.py",
       "真实盲区（2026-09-03 收口修）：原文用三引号跨行写 say 语句时，单行正则提取不到"
       "→ 原文侧缺该句 → 七语译文块全被误判 [幽灵块]（本项目 day03 诗句块造成七语各 1 个假阳性，"
       "当时误定性为「0.2.4 标签改名孤儿块」，实为工具盲区）。同时验证三引号译文行的 stmts 计数"
       "（不计则 [增写] 检测对三引号块失效，en/ru 诗句块即此形）。",
       dict(exit=0, contains=["[幽灵块] 0 个", "[漏译] 0 条", "[增写] 0 个"]),
       {"scripts/day01.rpy": SRC_TRIPLE, "scripts/day02.rpy": SRC_EMPTY,
        "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: (
            "# game/scripts/day01.rpy:2\n"
            "translate %s day01_a_11111111:\n\n"
            '    # poetry "第一行{p} 第二行{p} 第三行"\n'
            '    poetry """line one{p}\nline two{p}\nline three"""\n\n' % LANG)}),

    # ===================== E. 标点本族规范 punct_native.py（T1 拍板①）=====================

    _f("P1_no_registry_refuses", "punct_native.py",
       "**T1 拍板①：未登记拒绝落盘**。不传 --registry → 期望 WARN + 拒绝落盘 + 退出码非 0。"
       "实战教训：punct_native.py 的 PROFILES 是跨项目通用默认值，不感知任何项目的标点拍板台账，"
       "且 normalize_line 是无条件双向改写。项目若已拍板锁定另一种合法形，一跑就全篇毁定稿句、"
       "工具不报错。实证：《海风友别》项目 es/pt/th/ko 四语档案与该项目拍板形直接冲突，"
       "--dry 实测直接跑 --lang all 会改写 420 行定稿句（es 148／pt 150／th 105／ko 17）。",
       dict(exit=1, contains=["WARN", "拒绝落盘"]),
       {"tl/%s/scripts/day01.rpy" % LANG: block(
           "day01_a_11111111", '"\u4e2d\u6587\u65c1\u767d"', '"ok..."')}),

    _f("P2_registry_overrides_profile", "punct_native.py",
       "**T1 拍板①：登记形覆盖内置档案**。传登记表（登记形 ≠ 内置档案）→ 期望按登记形改，"
       "且打印“档案已被项目登记覆盖”。实战场景：《海风友别》项目 es_ES 内置档案是 ASCII `...`，"
       "但项目拍板锁定 U+2026 单字符（glossary 拍板 32），登记表覆盖内置档案。"
       "本样本用 es_ES（在内置 PROFILES 里），登记 U+2026 ≠ 内置 ASCII，测试覆盖分支。",
       dict(exit=0, contains=["档案已被项目登记覆盖"]),
       {"tl/es_ES/scripts/day01.rpy": (
           "# game/scripts/day01.rpy:1\n"
           "translate es_ES day01_a_11111111:\n\n"
           '    # "\u4e2d\u6587\u65c1\u767d"\n'
           '    "ok..."\n\n')},
       langs=["es_ES"],
       extra={"registry.json": '{"es_ES": {"ellipsis": "\\u2026", "basis": "\u6d4b\u8bd5\u767b\u8bb0"}}'}),

    _f("C7_contaminated_source_comment", "content_match.py",
       "源注释行被批处理脚本改坏一个字（一句→一旬）　旧版只给 [幽灵块]+[漏译] 两条误导信号，现由 [疑似注释行污染] 档收口并消除配对的假漏译（2026-09-29 交叉辩论批固化）。",
       dict(exit=0, contains=["[疑似注释行污染] 1 条", "[幽灵块] 0 个", "[漏译] 0 条"]),
       {"scripts/day01.rpy": SRC_DAY01, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: block("day01_a_11111111",
            '"\u4e2d\u6587\u65c1\u767d\u4e00\u65ec\u3002"', '"one line"')
            + block("day01_a_22222222", 'hero "\u4e2d\u6587\u53f0\u8bcd\u4e00\u53e5\u3002"',
                      'hero "two line"', "day01.rpy:4")}),

    # ===================== F. 已知闸门空白（GAP）=====================

    _f("G1_sentence_overwrite", "content_match.py",
       "**T4 拍板①：增写检测转正**（原为 GAP，2026-09-03 content_match.py 加 [增写] 后转正）。"
       "同一 translate 块内译文语句数 > 原文注释句数（译者增写整句台词）。"
       "韩语 day03 孙思通块就是这样被发现的——本项目该处是用户已拍板的韩语专属补句"
       "（台账 K24，块数基准 ko=1404 已登记豁免，走 --exempt），"
       "但**结构指纹本身必须有闸门看守**，否则将来任何语言的未授权增写都会静默溜过。",
       dict(exit=0, contains=["[增写] 1 个"], absent=["[豁免]"]),
       {"scripts/day01.rpy": SRC_ONE_HERO, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: (
            "# game/scripts/day01.rpy:1\ntranslate %s day01_a_11111111:\n\n"
            '    # hero "\u4e2d\u6587\u53f0\u8bcd\u4e00\u53e5\u3002"\n'
            '    hero "one line."\n    hero "extra line the source never had."\n\n' % LANG)}),

    _f("G3_paired_bare_quotes", "GAP",
       "**本轮跑批挖出的真实边界（2026-09-03）**：成对嵌套的裸引号（偶数个）verify.py 不报。"
       "它的引号检测是剔掉转义后数奇偶，一对裸引号剩偶数个就被放过去；"
       "但这种行 Ren'Py 实际会解析错（引擎把前半当一个串，后面变语法错）。"
       "分工事实：官方 lint 与 verify_gate 第四步能抓，verify.py 单跑抓不到——"
       "这正是 SKILL 里“验收不得只跑 lint、也不得只跑 verify”那条纪律的实证依据。",
       dict(exit=None, contains=[],
            notes="GAP·【已裁决不做】（永久保持，2026-09-08 批4 M31 裁决指纹）：活动六语偶数成对裸引号"
                  "候选实测=0（2026-09-08 复证仍 0），纯计数无法区分合法嵌套引号与配平但语义错位、"
                  "落地静态闸门只会造常驻误报源，故明确不建。本样本在静态回归矩阵语义内永久保持 GAP，"
                  "由官方 lint 与 verify_gate 第四步在运行时兜底（GAP 仅指静态矩阵无闸门看守，非无人看守的漏洞）。"
                  "⛔ 勿再提议补偶数引号闸门。指针 _ledger_H.md M31／_ledger_P.md。"),
       {"scripts/day01.rpy": SRC_ONE_NARRATION, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: block(
            "day01_a_11111111", '"\u4e2d\u6587\u65c1\u767d\u4e00\u53e5\u3002"',
            '"he said "fine" ok"')}),

    _f("G2_flush_left_translation", "mech_lang.py",
       "真实边界：译文行顶格（缩进丢失）。Ren'Py 里顶格字符串不属于 translate 块体，"
       "会导致译文不生效或解析错误。extract.py 的解析口径要求原文注释必须 4 空格缩进、"
       "translate 行必须顶格。**2026-09-08 收口**：mech_lang 结构档「顶格译文行」检测器早已存在且 selftest 保护，"
       "本批把回归矩阵的 mech_lang 从「只跑 --selftest」改为「selftest 预检＋扫样本结构档」两层并存，"
       "本样本顶格译文行被真抓到 → 由 GAP 转正为 mech_lang.py 常规回归用例。",
       dict(exit=0, contains=["结构档：", "顶格译文行"],
            notes="G2 已收口（2026-09-08）：扫描口径＝合成 fixtures 的 xx_XX 样本结构档，非全语料；"
                  "活动六语实测 flush_left=0（关掉零误报）。指针 _ledger_P.md／_GAP收口可行性.md 第一节。"),
       {"scripts/day01.rpy": SRC_ONE_HERO, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: (
            "# game/scripts/day01.rpy:1\ntranslate %s day01_a_11111111:\n\n"
            '    # hero "\u4e2d\u6587\u53f0\u8bcd\u4e00\u53e5\u3002"\n'
            'hero "flush left translation"\n\n' % LANG)}),

    _f("G4_nfd_decomposed_hangul", "GAP",
       "**编码形态陷阱（2026-09-03 T3 拍板②：不改闸门，靠本样本登记口子）**："
       "译者写出的谚文视觉与术语库锁定形完全一致，但采用 NFD 分解形"
       "（初声 jamo U+1100 系 + 中声 U+1161 系 + 终声 U+11A8 系），而术语库/闸门白名单"
       "存的是 NFC 预组合音节。字面比对全绿，术语防回退失效。"
       "硬纪律：谚文/泰文等组合文字一律码点构造 + `unicodedata.normalize` 生成 + "
       "`unicodedata.name()` 官方名反查断言，脚本内不写谚文字面量，"
       "期望值不得取自记忆（2026-09-03 曾把 `뭘` 算成 U+BB3E，实为 U+BB58）。",
       dict(exit=None, contains=[],
            notes="GAP·预防性维持登记（不转正、不加 jamo tripwire；延续 2026-09-03 T3 拍板②「不改闸门、靠样本登记口子」）："
                  "点名的术语防回退闸门 gen_whitelist.py 遇编码形态不一致给假阴性，且它根本不在回归矩阵 DETECT_GATES 内；"
                  "真修 gen_whitelist 做编码形态无关比对会撞码点精确纪律（Health Rule #1 禁 NFC/NFKD 归一化）。"
                  "实测证据（2026-09-08 复测 ko_KR 全语料、逐码点区间计数）：预组合音节 U+AC00-U+D7A3=37526、"
                  "NFD 初/中/终声 jamo=0、兼容 jamo U+3130-U+318F=0、filler U+3164/U+FFA0=0 → 当前无暴露面、属预防性。"
                  "不加 jamo tripwire（现语料为零、加了永不触发＝常驻空转；跨项目复用有误伤合法 jamo 的未验证风险）。"
                  "本批只为 M25 区间语法补了 mech_lang --selftest 区间断言（此前区间能力无回归保护）。"
                  "将来接他人译的组合文字批量时再议升级为改闸门。指针 _ledger_P.md／_GAP收口可行性.md 第三节。"),
       {"gui.rpy": gui(text_font=FONT_C),
        "scripts/day01.rpy": SRC_ONE_NARRATION, "scripts/day02.rpy": SRC_EMPTY, "scripts/day03.rpy": SRC_EMPTY,
        "tl/%s/scripts/day01.rpy" % LANG: block(
            "day01_a_11111111", '"\u4e2d\u6587\u65c1\u767d\u4e00\u53e5\u3002"',
            '"%s"' % _nfd("\uac01"))},
       fonts={FONT_C: FONT_C_CPS}),
]
