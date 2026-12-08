# -*- coding: utf-8 -*-
r"""标点本族规范工具（用户级通用，随 renpy-vn-translation 技能分发）。

⚠⚠ 跑之前必读（2026-09-03 T1 拍板①已落地项目登记覆盖机制）：
本工具的 PROFILES 是**跨项目通用默认值**，不感知任何项目的标点拍板台账，
且 normalize_line 是**无条件双向改写**（U+2026 连与 ASCII 3+ 点连都会被拉成档案目标形）。
项目若已拍板锁定另一种合法形，一跑就全篇毁定稿句、工具不报错。
实证：《海风友别》项目 es/pt/th/ko 四语档案与该项目拍板形直接冲突
（档案 es/pt/th＝ASCII "..."、ko＝"……"；项目拍板＝U+2026 单字符，
且其台账明写 ASCII 旧口径与两点式均已废止），--dry 实测直接跑 --lang all
会改写 420 行定稿句（es 148／pt 150／th 105／ko 17）。

**T1 拍板①解决方案（2026-09-03 已落地）**：
1. 新增 `--registry <json>` 参数，读项目登记的各语锁定形（格式见下）。
2. **未传 registry、或 registry 里没有该语言、或该语的 `.ellipsis` 槽是 null** →
   打 `WARN …（未锁定）… 不回退内置 PROFILES 默认形` 并附确切补键命令（decide），
   **绝不写盘、也绝不用内置默认形做预览**，退出码非 0。
3. 已登记且与内置 PROFILES 不一致时 → **以登记形为准**，并打印
   `档案已被项目登记覆盖：<内置形> → <登记形>（依据：<basis>）`；内置形从此只作显示对照。
4. **两个保护（实测出的新需求，不做就会毁东西）**：
   - 跳过沉默行（整行只有省略号的行）。实测：ko 有 8 处沉默行是 4 个/6 个
     U+2026 连写，而 normalize_line 的 `re.sub(ELL+"+", target)` 会把**任意长度**
     的连写压成一个 target 形 → 直接毁掉总纲第 7 条的递进节拍。沉默行节拍属
     `punct_normalize.py --mode ellipsis` 的管辖（SKILL 已明写分工），本工具不得碰。
   - 跳过 common.rpy：引擎比较键（如 joystick L595）与 IAP 不可达文本（L923）
     的 ASCII 三点系引擎比较键，09-02 已拍板不动（ko/th/fr 三语均有）。
     现有 --protect 只能按块 id 豁免，本工具直接内置"common.rpy 的 new 行不改"。

纪律：①跑前必须先查项目标点台账确认档案与拍板一致；②不一致则该语禁用本工具，
或先建 --registry 登记表对齐项目拍板；③一律先 --dry 看全量差异再决定；
④定稿句保护用 --protect（块 id）不用 --protect-anchor——后者是纯子串匹配，
  行内含零宽空格 U+200B 或组合字符位序与登记时不同就**静默不命中**（不报错、该行照改），
  th/ko/pt 等含零宽或组合字符的语种禁用 anchor；anchor 只可用于纯 ASCII 拉丁语种短句兜底。

来历：2026-08-26 Jigsaw 巡检批先按"跨语统一单 …"归了三语，用户随后拍板
"按各语最本地化标点"，回退重做——同一批活干了两遍。根因＝没有写死
"每语本族标点档案"的工具。本工具把档案固化，一条命令归一。

本族档案（拍板依据：西语皇家语言学院/巴葡惯例/法俄排版标准/韩泰风格档）：
  es → "..."   西语皇家语言学院（RAE）规范：puntos suspensivos 为三点
  pt → "..."   巴葡 reticências 惯例：三点
  fr → "…"     法语排版标准：单字符
  ru → "…"     俄语出版标准：单字符
  ko → "……"   韩语本族主流：双字符
  th → "..."   泰文数字文本惯例三点
  en → 不内置（亲译/导演文本的项目标点随项目拍板，避免误伤）
  **以 --registry 登记为准；未登记则拒绝落盘**（T1 拍板①，2026-09-03）。

规则：
  - 只处理译文行/strings new 行，注释行（# 原文）与 old 行不碰；
  - 省略号归一：U+2026 连（1+）与 ASCII 点连（3+）→ 本族目标形；
    ASCII 1-2 点不动（多为小数/缩写，非省略号）；
  - **跳过沉默行**（整行只有省略号的行，T1 保护 1）；
  - **跳过 common.rpy**（引擎比较键/IAP 不可达文本，T1 保护 2）；
  - 已拍板定稿句用 --protect（块 id）或 --protect-anchor（行内子串）豁免；
  - --dry 只报数不落盘。

--registry JSON 格式（**码点一律写 \uXXXX 转义，不写省略号字面量**）：
  {
    "es_ES": {"ellipsis": "\u2026", "basis": "glossary 拍板 32"},
    "ko_KR": {"ellipsis": "\u2026\u2026", "basis": "glossary 总纲第 7 条"},
    "en_US": {"ellipsis": "...", "basis": "glossary 总纲第 3 条（EN 用 ASCII）"}
  }
本工具只消费 `.ellipsis` 这一槽。登记表里还有五个**可选**制式槽（本工具不碰，归
 punct_guard / punct_normalize 管）：`quotes.outer`、`quotes.inner`、`dashes`、
 `spacing.{before_high_punct,nbsp_policy}`。三态语义三家逐字同构（实形＝已锁定；
 null/空数组/{}/缺槽/整语键缺席＝**未拍板（未锁定）**，读侧报未锁定、写侧拒落盘）；
 **未拍板 ≠ 禁用该语**——"不参与本轮施工"由 --lang/--langs 的选择表达，不由登记表缺席表达；
 空串 "" 不属三态，是数据事故（会把全篇该标点整段删掉），装载即 rc=2 拒收。

用法：
  python punct_native.py --tl <tl目录> --lang es_ES [--dry] [--registry <json>]
  python punct_native.py --tl <tl目录> --lang ko_KR --protect <块id>
  python punct_native.py --selftest        坏样本自检：未登记必须拒写盘、登记了必须真归一
  python punct_native.py --tl <tl目录> --lang all --dry --registry <项目根>\AGENTS\docs\punct_registry.json
"""
import argparse, glob, io, json, os, re, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tl_tools import ELL, eligible_trans_line, read_tl, write_tl, trans_line

# note 字段是 **display-only**（只用于打印），不参与任何逻辑判断。
# 重 要：以下内置 ellipsis 形是「跨项目默认值」，自本次地基施工起**不再当作目标形**：
# 目标形只能来自 --registry 的已锁定登记形；未锁定→拒绝落盘 + 给补键命令（伪锁定源已排除）。
PROFILES = {
    "es_ES": {"ellipsis": "...", "note": "RAE 三点规范"},
    "pt_BR": {"ellipsis": "...", "note": "巴葡 reticências 三点"},
    "fr_FR": {"ellipsis": "\u2026", "note": "法语排版单字符"},
    "ru_RU": {"ellipsis": "\u2026", "note": "俄语出版单字符"},
    "ko_KR": {"ellipsis": "\u2026\u2026", "note": "韩语本族主流双字符"},
    "th_TH": {"ellipsis": "...", "note": "泰文惯例三点"},
}


def load_registry(path):
    """读项目登记表 JSON。格式：{lang: {"ellipsis": "\\uXXXX", "basis": "..."}}。
    码点一律写 \\uXXXX 转义（JSON 标准支持），json.load 会自动解析为实际字符。
    跳过 _comment/_usage 等元数据键（以 _ 开头）。
    """
    if not os.path.isfile(path):
        print(f"[!] 登记表不存在: {path}")
        sys.exit(2)
    try:
        with io.open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (ValueError, OSError) as e:
        print(f"[!] 登记表读取失败: {path}（{e}）")
        sys.exit(2)
    out = {}
    for lang, prof in data.items():
        if lang.startswith("_"):
            continue
        # 缺 ellipsis 槽 / 槽值为 null = 未拍板（未锁定）：不是禁用，也不许回退内置默认形；
        # 交给 main 打「未锁定」并给补键命令。空串 "" 才是数据事故（会删掉全篇省略号），rc=2 拒收。
        # 判据是**逐字空串**，不是"去空后为空"——与 punct_init.validate / punct_guard / punct_normalize
        # 同一口径（空白字符在 spacing.before_high_punct 上是合法拍板形，拿 .strip() 判空会误拒）。
        _v = prof.get("ellipsis", None)
        if isinstance(_v, str) and _v == "":
            print("[!] registry lang %s has an EMPTY ellipsis value (%r): an empty string would DELETE"
                  " every ellipsis in the text -- that's a data accident, not 'undecided' and not 'disable"
                  " this language'. Write null (or omit the slot) for undecided; a language that should"
                  " not be processed this round is simply not selected by --lang/--langs." % (lang, _v))
            sys.exit(2)
        if _v is None:
            if not str(prof.get("basis", "")).strip():
                print("[~] registry lang %s has neither an ellipsis form nor a basis" % lang)
            out[lang] = {"ellipsis": None, "basis": prof.get("basis", ""), "undecided": True}
            continue
        if not str(prof.get("basis", "")).strip():
            print("[~] registry lang %s has no basis (adjudication source); fill it so future runs can trace why" % lang)
        out[lang] = {"ellipsis": _v, "basis": prof.get("basis", ""), "undecided": False}
    return out


def is_silence_line(ln):
    """T1 保护 1：判定沉默行（整行只有省略号的行）。
    Ren'Py 译文行格式：`    "……"` 或 `    hero "……"` 或 `    new "……"`。
    沉默行的节拍映射属 punct_normalize.py --mode ellipsis 管辖，本工具不得碰。
    """
    s = ln.strip()
    # 匹配译文行格式，提取引号内内容
    m = re.match(r'^(?:new\s+|[\w.]+\s+)?"(.*)"$', s)
    if not m:
        return False
    content = m.group(1)
    # 内容非空且全是 U+2026 或 ASCII 点
    return bool(content) and all(ch in (ELL, '.') for ch in content)


def normalize_line(ln, target):
    new = re.sub(r"\.{3,}", target, ln)          # ASCII 3+ 点连 → 目标形
    new = re.sub(ELL + "+", target, new)         # U+2026 连（1+）→ 目标形
    return new


# R1（2026-10-05 E2E）：报错首行必须给"下一步该敲的命令原文"，不许只抛 traceback。
NEXT_CMD = ("[!] %s | 下一步：python punct_native.py --tl %s --lang all --dry "
            "--registry <项目>\\AGENTS\\docs\\punct_registry.json"
            "   （先看项目实际有哪些语言目录：dir %s）")


def run(tl_root, lang, dry, protect, anchors, target, note):
    """按【已锁定的登记形】归一普通行。target/note 由 main 从登记表取，本函数不再
    查 PROFILES——未锁定的语言根本不会走到这里（main 已拦为「未锁定」并非 0 退出）。"""
    base = os.path.normpath(os.path.join(tl_root, lang))
    # 缺目录不再 assert 崩栈（实测：--lang all 因 pt_BR 缺目录直接抛裸
    # AssertionError，15 行输出里只有前 4 行有用），改为一行点名 + 命令原文，非 0 退出。
    if not os.path.isdir(base):
        print(NEXT_CMD % (u"语言目录不存在（该项目无此语言目录，无法巡检）: %s" % base,
                          tl_root, tl_root))
        sys.exit(1)

    total_lines = total_files = 0
    for p in sorted(glob.glob(base + os.sep + "**" + os.sep + "*.rpy", recursive=True)):
        # T1 保护 2：跳过 common.rpy（引擎比较键/IAP 不可达文本）
        if os.path.basename(p) == "common.rpy":
            print(f"  [跳过] {os.path.basename(p)}（引擎比较键/IAP 不可达文本，09-02 已拍板不动）")
            continue

        text = read_tl(p)
        # 保护块行集合（整行豁免）
        guard = set()
        for blk in protect:
            try:
                guard.add(trans_line(text, lang, blk))
            except AssertionError:
                print(f"  [!] protect 块不存在: {blk}")
        out, c = [], 0
        for ln in text.split("\n"):
            if eligible_trans_line(ln) and ln not in guard \
                    and not any(a in ln for a in anchors):
                # T1 保护 1：跳过沉默行（整行只有省略号的行）
                if is_silence_line(ln):
                    out.append(ln)
                    continue
                new = normalize_line(ln, target)
                if new != ln:
                    c += 1
                    ln = new
            out.append(ln)
        if c:
            if not dry:
                write_tl(p, "\n".join(out))
            print(f"  {'[dry]' if dry else '     '} {os.path.basename(p)} :: {c} 行")
            total_lines += c
            total_files += 1
    print(f"{lang} ({note}) → 目标形 {target!r}：{total_files} 文件 {total_lines} 行"
          + ("（dry-run 未落盘）" if dry else ""))
    return total_lines


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("--tl", required=True, help="tl 目录路径（含各语言子目录）")
    ap.add_argument("--lang", required=True, help="语言目录名（es_ES/pt_BR/…）或 all")
    ap.add_argument("--dry", action="store_true", help="只报数不落盘")
    ap.add_argument("--protect", default="", help="豁免块 id，逗号分隔（整行豁免）")
    ap.add_argument("--protect-anchor", default="", help="豁免行内子串，逗号分隔（含子串的行整行豁免）。⚠ 纯子串匹配，行内含零宽空格 U+200B 或组合字符位序不同则静默不命中且不报错；th/ko/pt 等语种禁用，定稿句保护一律走 --protect 块 id")
    ap.add_argument("--registry", help="项目登记表 JSON 路径（{lang: {ellipsis, basis}}）。未传或该语言未登记 → WARN + 拒绝落盘 + 退出码非 0")
    args = ap.parse_args()
    protect = [x.strip() for x in args.protect.split(",") if x.strip()]
    anchors = [x.strip() for x in args.protect_anchor.split(",") if x.strip()]

    # T1：加载 registry
    registry = load_registry(args.registry) if args.registry else None

    if args.lang == "all":
        langs = list(PROFILES)
        # --lang all + --registry: merge registry-only languages into iteration
        if registry:
            for lg in registry:
                if lg not in PROFILES:
                    langs.append(lg)
    else:
        langs = [args.lang]

    # 提示串统一走这两个变量（卡点 6：以前补救提示里塞着内置默认形，照抄即伪拍板）
    init_hint = os.path.join(os.path.dirname(os.path.abspath(__file__)), "punct_registry_init.py")
    reg_hint = args.registry or "<项目>\\AGENTS\\docs\\punct_registry.json"
    exit_code = 0
    # P0-3b：--lang all 迭代集合仅取自 PROFILES∪registry，项目 tl 里存在但
    # 未登记/无内置档案的语言会被整语静默跳过（静默假绿，与 punct_guard 同源）。
    # 先按 game/tl/* 枚举实际语言目录，未覆盖者逐个点名 WARN；无一登记则非 0。
    if args.lang == "all" and os.path.isdir(args.tl):
        covered = set(langs)
        actual = sorted(
            d for d in os.listdir(args.tl)
            if os.path.isdir(os.path.join(args.tl, d))
            and d not in ("None", "cache")
            and not d.startswith(".") and not d.startswith("_"))
        # R1a：注册表/PROFILES 里有、项目 tl 里没目录的语言 —— 一行点名跳过（不算错误、
        # 不崩栈）。R1b：待检集合改以 game/tl/* 实际存在的目录为准，不再按内置清单硬跑。
        for lg in [x for x in langs if x not in actual]:
            print("[跳过] %s：注册表/内置档案里有该语，但该项目无此语言目录，"
                  "已跳过（不算错误）：%s" % (lg, os.path.join(args.tl, lg)))
        langs[:] = [lg for lg in langs if lg in actual]
        _unreg = [x for x in actual if x not in covered]
        for lg in _unreg:
            print("WARN --lang all 未覆盖：%s（项目 tl 存在该语言目录，"
                  "但既无内置 PROFILES 档案也未在 --registry 登记，整语被跳过）" % lg)
            exit_code = 1
        if _unreg:
            # 报错必须附"下一步该敲的命令原文"，但**只准给键名与语法占位**（卡点 6）：旧版把
            # 内置默认形硬编码成 `--decide it_IT=U+2026`，照抄就是让工具替项目拍板；它又只点名
            # _unreg[0]，第二、第三个缺槽语言永远没人告诉你。现在逐语一行、形一律 <U+XXXX[.n]>。
            print("    下一步（逐语拍板 .ellipsis；形由项目定，本脚本不给任何建议字形）：")
            for lg in _unreg:
                print("      python %s init --tl %s --out <项目>\\AGENTS\\docs\\punct_registry.json"
                      " --decide '%s.ellipsis=<U+XXXX[.n]>' --basis '<拍板出处>'"
                      % (init_hint, args.tl, lg))
            print("      待拍板语向=%s（punct_native 只消费 .ellipsis 这一枚；quotes/dashes/"
                  "spacing 归 punct_guard 的六槽管）" % ",".join(_unreg))
        if actual and not (covered & set(actual)):
            print("[!] 项目 tl 实际语言 %s 无一登记/内置，--lang all 无可处理语言，"
                  "拒绝落盘" % actual)
            print("    （逐语拍板命令已按实际缺槽在上面给全；形由项目定，本脚本不给建议字形）")
            sys.exit(1)
    grand = 0
    for lg in langs:
        entry = registry.get(lg) if registry is not None else None

        # fail-closed 第一档：registry 缺席 / 该语不在 registry / 整语无档
        # → 未锁定，拒绝落盘，**不回退技能内置 PROFILES 的默认形**（内置默认形属伪锁定源）。
        if entry is None:
            print("WARN %s 省略号形未在项目登记（未锁定），拒绝落盘——不回退内置 PROFILES 默认形"
                  % lg)
            print("    补键：python %s decide --registry %s --tl %s --decide '%s.ellipsis=U+XXXX[.n]' "
                  "--basis '<拍板出处>'" % (init_hint, reg_hint, args.tl, lg))
            exit_code = 1
            continue

        # fail-closed 第二档：键在、.ellipsis 槽为 null（缺槽同此）= 未拍板，不是禁用。
        if entry.get("undecided"):
            print("WARN %s 的 .ellipsis 槽未锁定（登记值为 null）：未拍板≠禁用，"
                  "拒绝落盘，不回退内置 PROFILES 默认形" % lg)
            print("    补键：python %s decide --registry %s --tl %s --decide '%s.ellipsis=U+XXXX[.n]' "
                  "--basis '<拍板出处>'" % (init_hint, reg_hint, args.tl, lg))
            exit_code = 1
            continue

        # 已锁定：严格按登记形比对/归一（PROFILES 只做显示对照，绝不当目标形）。
        target = entry["ellipsis"]
        basis = entry.get("basis", "")
        note = "项目登记（%s）" % basis
        builtin = PROFILES.get(lg, {}).get("ellipsis")
        if builtin and builtin != target:
            print(f"档案已被项目登记覆盖：{builtin!r} → {target!r}（依据：{basis}）")
        elif builtin:
            print(f"项目登记与内置档案一致：{target!r}（依据：{basis}）")
        else:
            print(f"项目登记（无内置档案）：{target!r}（依据：{basis}）")
        grand += run(args.tl, lg, args.dry, protect, anchors, target, note)

    if not args.dry and exit_code == 0:
        if grand == 0:
            print(u"本轮无改写（0 处）：译文已符合各项目登记形，未改动任何文件。")
        else:
            print("落盘完毕。改完译文必须跑项目验收闸门到 GATE PASS。")

    if exit_code:
        sys.exit(exit_code)


def selftest():
    """坏样本必须真能红。T1 拍板①的三条纪律以前没有任何反证：
    ①未在项目登记 → 绝不写盘；②登记了 → 必须真的归一（防"全绿是死代码"）；
    ③沉默行节拍与空值登记 → 各有专属拒绝路径。本自检逐条造夹具证明它拦得住。"""
    bad = 0
    ran = 0

    def check(name, cond, note=""):
        nonlocal bad, ran
        ran += 1
        print("  [%s] %-30s %s" % ("PASS" if cond else "FAIL", name, note[:92]))
        if not cond:
            bad += 1

    me = os.path.abspath(__file__)

    def cli(tl, lang, registry=None, dry=True):
        args = [sys.executable, me, "--tl", tl, "--lang", lang]
        if dry:
            args.append("--dry")
        if registry:
            args += ["--registry", registry]
        p = subprocess.run(args, shell=False,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return p.returncode, p.stdout.decode("utf-8", "replace")

    def make_tl(root, lang, body):
        d = os.path.join(root, lang)
        os.makedirs(d)
        f = os.path.join(d, "day01.rpy")
        io.open(f, "w", encoding="utf-8", newline="").write(body)
        return f

    def write_reg(name, payload):
        p = os.path.join(tmp, name)
        io.open(p, "w", encoding="utf-8").write(json.dumps(payload, ensure_ascii=True))
        return p

    BODY = (u'translate es_ES day01_x:\n'
            u'    new "alpha..."' + u'\n'
            u'    new "beta' + ELL + u'"' + u'\n'
            u'    new "' + ELL * 4 + u'"' + u'\n')
    SILENCE = u'    new "' + ELL * 4 + u'"'
    tmp = tempfile.mkdtemp(prefix="pnative_selftest_")
    try:
        tl = os.path.join(tmp, "t1")
        f1 = make_tl(tl, "es_ES", BODY)
        pristine = io.open(f1, encoding="utf-8").read()
        # ①内置档案存在但没传 registry：不加 --dry 也不许写盘
        code, out = cli(tl, "es_ES", dry=False)
        check("no_registry_refuses_write",
              code != 0 and u"未在项目登记" in out
              and io.open(f1, encoding="utf-8").read() == pristine, "rc=%s" % code)
        # ②registry 里没有这门语言 → 同样 WARN 不落盘
        code, out = cli(tl, "es_ES", write_reg("reg_other.json", {"fr_FR": {"ellipsis": ELL, "basis": "x"}}), dry=False)
        check("lang_absent_in_registry_warns",
              code != 0 and "WARN es_ES" in out
              and io.open(f1, encoding="utf-8").read() == pristine, "rc=%s" % code)
        # ③空串登记值：load_registry 必须 rc=2 拒收（空串会删掉全篇省略号）
        code, out = cli(tl, "es_ES", write_reg("reg_empty.json", {"es_ES": {"ellipsis": "", "basis": "x"}}), dry=False)
        check("empty_value_exit2", code == 2 and "EMPTY ellipsis" in out
              and io.open(f1, encoding="utf-8").read() == pristine, "rc=%s" % code)
        # 假对照：空白字符不是空串。它当 ellipsis 形很反常，但那是用户拍板的结果，
        # 工具不许拿 .strip() 把它伪装成"数据事故"拒掉（三家同口径的根）。
        code, out = cli(tl, "es_ES", write_reg("reg_ws.json",
                                               {"es_ES": {"ellipsis": "\u00a0", "basis": "x"}}),
                        dry=True)
        check("whitespace_value_is_a_form_not_empty",
              "Traceback" not in out and "EMPTY ellipsis" not in out and code == 0,
              "rc=%s（空白形不得误判成空串）" % code)
        # ④登记表文件本身不存在 → rc=2 点名，不许当成"没登记所以按内置跑"
        code, out = cli(tl, "es_ES", os.path.join(tmp, "nope.json"))
        check("missing_registry_named", code == 2 and u"登记表不存在" in out, "rc=%s" % code)
        # ⑤登记了就必须真改写（接线反证）＋沉默行一拍不许压
        reg_es = write_reg("reg_es.json", {"es_ES": {"ellipsis": ELL, "basis": "selftest"}})
        code, out = cli(tl, "es_ES", reg_es, dry=False)
        after = io.open(f1, encoding="utf-8").read()
        check("registered_really_normalizes",
              code == 0 and u'    new "alpha' + ELL + u'"' in after
              and u'"alpha..."' not in after, "rc=%s" % code)
        check("silence_line_untouched", SILENCE in after, u"长沉默递进节拍归 punct_normalize 管")
        # ⑥--lang all 未覆盖的语言必须点名（静默整语跳过＝静默假绿同源病）
        tl2 = os.path.join(tmp, "t2")
        make_tl(tl2, "de_DE", u'translate de_DE day01_x:\n    new "alpha..."' + u'\n')
        code, out = cli(tl2, "all", reg_es)
        check("all_langs_uncovered_named",
              code != 0 and u"WARN --lang all 未覆盖" in out and "de_DE" in out
              and "punct_registry_init.py" in out, "rc=%s" % code)
        # ⑦语言目录不存在：一行点名＋命令原文，不许抛裸 traceback
        tl3 = os.path.join(tmp, "t3")
        os.makedirs(tl3)
        code, out = cli(tl3, "es_ES", reg_es)
        check("missing_lang_dir_named", code != 0 and u"语言目录不存在" in out
              and u"下一步" in out, "rc=%s" % code)
        # ⑧键在、槽值为 null：不得崩，必须判「未锁定」并给补键命令（假对照：③空串仍 rc=2）
        f2 = make_tl(os.path.join(tmp, "t4"), "es_ES", BODY)
        before2 = io.open(f2, encoding="utf-8").read()
        reg_null = write_reg("reg_null.json", {"es_ES": {"ellipsis": None, "basis": "selftest"}})
        code, out = cli(os.path.join(tmp, "t4"), "es_ES", reg_null, dry=False)
        check("null_value_not_crash_says_unlocked",
              code != 0 and u"未锁定" in out and u"decide" in out and "Traceback" not in out,
              "rc=%s" % code)
        check("null_value_no_write", io.open(f2, encoding="utf-8").read() == before2,
              "null 登记表下 --no-dry 必须一字不改")
        # ⑨不得回退猜内置 PROFILES 默认形：es_ES 内置为 "..."，只登记 fr_FR 时
        # 既不落盘也绝不拿内置形去改写（假对照：⑤ 登记实形时确实归一）
        tl5 = os.path.join(tmp, "t5")
        f5 = make_tl(tl5, "es_ES", BODY)
        code, out = cli(tl5, "es_ES", write_reg("reg_fr.json",
                                                {"fr_FR": {"ellipsis": ELL, "basis": "x"}}), dry=False)
        # ⑩卡点 6 的不变量：补救提示串里**一个具体字形都不许出现**（内置默认形是伪锁定源，
        # 写进提示就等于教用户把工具默认值当拍板）。假对照：同一份输出里必须有占位符。
        _hints = [ln for ln in out.splitlines()
                  if u"下一步" in ln or "--decide" in ln or "punct_registry_init" in ln]
        tl6 = os.path.join(tmp, "t6")
        make_tl(tl6, "de_DE", u'translate de_DE day01_x:\n    new "alpha..."' + u'\n')
        make_tl(tl6, "nl_NL", u'translate nl_NL day01_x:\n    new "alpha..."' + u'\n')
        code6, out6 = cli(tl6, "all", reg_es)
        _hints += [ln for ln in out6.splitlines()
                   if u"下一步" in ln or "--decide" in ln or "punct_registry_init" in ln]
        check("hint_lines_carry_no_concrete_glyph",
              _hints and all(ELL not in ln and "U+2026" not in ln and "..." not in ln
                             for ln in _hints)
              and any("<U+XXXX[.n]>" in ln for ln in _hints),
              "%d 行提示，无一含具体字形" % len(_hints))
        # ⑪卡点 6 的第二面：多个未覆盖语向要**逐个**点名（旧版只报 _unreg[0]，第二个永远漏）。
        check("every_uncovered_lang_gets_its_own_decide_line",
              code6 != 0 and out6.count("--decide 'de_DE.ellipsis=") == 1
              and out6.count("--decide 'nl_NL.ellipsis=") == 1, "rc=%s" % code6)
        # ⑫A⑤ 的真值口径钉住：--lang all 的枚举源是 PROFILES∪registry 与 game/tl 实目录的
        #    **交集**——内置有档案但项目无目录的语向走 [跳过] 行，项目有目录却无覆盖的走 WARN。
        check("lang_all_enumeration_is_profiles_union_registry_intersect_tl",
              u"[跳过]" in out6 and u"WARN --lang all 未覆盖：de_DE" in out6,
              "枚举行与未覆盖行同页出现（文档 §4 第 1 点即以此为准）")
        check("never_falls_back_to_builtin_profiles",
              code != 0 and u"不回退内置 PROFILES" in out
              and io.open(f5, encoding="utf-8").read() == pristine
              and u"目标形" not in out, "rc=%s" % code)
        # R8（2026-10-08）：零命中轮不得报"落盘完毕"（易误读为改了文件），真改写轮仍要说。
        # 假对照：同一 registry 下，改写轮与零改写轮给出相反的收尾自述。
        _tlZ = os.path.join(tmp, "tZ")
        _fZ = make_tl(_tlZ, "es_ES", u'translate es_ES day01_x:\n    new "beta' + ELL + u'"' + u'\n')
        _keepZ = io.open(_fZ, encoding="utf-8").read()
        codeZ, outZ = cli(_tlZ, "es_ES", reg_es, dry=False)
        check("zero_hit_write_round_says_no_rewrite",
              codeZ == 0 and u"本轮无改写" in outZ and "落盘完毕" not in outZ
              and io.open(_fZ, encoding="utf-8").read() == _keepZ, "rc=%s" % codeZ)
        _tlW = os.path.join(tmp, "tW")
        make_tl(_tlW, "es_ES", u'translate es_ES day01_x:\n    new "alpha...' u'"' + u'\n')
        codeW, outW = cli(_tlW, "es_ES", reg_es, dry=False)
        check("real_write_round_still_says_done__neg_control",
              codeW == 0 and "落盘完毕" in outW and u"本轮无改写" not in outW,
              "rc=%s" % codeW)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("selftest: %d/%d %s" % (ran - bad, ran,
          "ALL PASS -- 登记表纪律可信" if bad == 0 else "%d FAILED -- 登记表纪律不可信" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    main()
