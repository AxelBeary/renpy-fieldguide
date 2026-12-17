# -*- coding: utf-8 -*-
"""跑批：对 cases.py 里每个坏样本调用对应闸门，断言"陷阱仍被逮住"。

用法：python run_regression.py [--case F1] [--verbose]
先跑 make_fixtures.py 生成样本；本脚本只读样本与闸门，唯一写盘动作是
补齐缺失的合成字体 .ttf（.ttf 不入库，干净克隆后由 ensure_fonts 现造）。

判定口径：
- 普通用例：闸门退出码 + 输出必须含 expect['contains']、必须不含 expect['absent']。
- GAP 用例（cases.py 里 gate='GAP'）：断言的是**当前所有闸门都抓不到这个陷阱**。
  全绿 → GAP-CONFIRMED（口子还开着，符合预期）；
  一旦有闸门开始报它 → 本用例 FAIL，提示把 gate 从 GAP 改成那个脚本名并补 expect。
  这样闸门能力的演进会被自动追踪到，不会悄悄失效。

退出码：0=全部符合预期；1=有 FAIL（闸门可能退化）；2=未跑成（缺 fontTools，
无法补齐缺失的合成字体；与闸门 FAIL 区分）。
"""
import argparse
import glob
import io
import os
import re
import subprocess
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from cases import CASES, LANG                                    # noqa: E402
from make_fixtures import FontToolsMissing, ensure_fonts         # noqa: E402

SKILLS = os.path.abspath(os.path.join(HERE, "..", ".."))
FIXTURES = os.path.join(HERE, "fixtures")
PY = sys.executable

# 闸门脚本 → 所属技能目录
GATE_HOME = {
    "font_coverage.py": "renpy-vn-translation",
    "verify.py": "renpy-vn-translation",
    "punct_native.py": "renpy-vn-translation",
    "mech_scan.py": "vn-localization-audit",
    "content_match.py": "vn-localization-audit",
    "punct_normalize.py": "vn-localization-audit",
    "mech_lang.py": "vn-localization-audit",  # M28: added to regression matrix
}


def gate_path(name):
    p = os.path.join(SKILLS, GATE_HOME[name], "scripts", name)
    return p if os.path.isfile(p) else None


def run(cmd, cwd=None):
    """跑一条命令，返回 (退出码, 合并输出)。命令不存在返回 (None, 原因)。"""
    try:
        r = subprocess.run(cmd, capture_output=True, cwd=cwd, timeout=300)
    except Exception as exc:                                      # noqa: BLE001
        return None, "执行失败：%s" % exc
    out = r.stdout.decode("utf-8", errors="replace") + r.stderr.decode("utf-8", errors="replace")
    return r.returncode, out


def game_of(case):
    return os.path.join(FIXTURES, case.cid, "game")


# ------------------------------------------------------------------ 各闸门调用

def call_fontcov(game, case=None):
    g = gate_path("font_coverage.py")
    if not g or not os.path.isfile(os.path.join(game, "gui.rpy")):
        return None, "N/A（无 gui.rpy 或闸门缺失）"
    return run([PY, g, game])


def call_verify(game, case=None):
    g = gate_path("verify.py")
    # 2026-10-02 回馈 P0-2 配套修正：旧写法只 glob tl/<lang>/scripts/*.rpy，
    # 而界面文案（strings）住在 common.rpy / screens.rpy —— 测试矩阵自己就把
    # strings 通道丢在射程外，所以“verify 对 strings 零覆盖”这个假绿在本套
    # 回归里根本测不出来。改为递归扫 tl/<lang>/**/*.rpy（与 HANDBOOK「每个 tl 文件」口径一致）。
    tl_root = os.path.join(game, "tl", LANG)
    files = sorted(os.path.join(r, f) for r, _d, fs in os.walk(tl_root)
                   for f in fs if f.endswith(".rpy"))
    if not g or not files:
        return None, "N/A（无 tl/%s/**/*.rpy 或闸门缺失）" % LANG
    code, out = 0, []
    for f in files:
        c, o = run([PY, g, f])
        code = max(code or 0, c or 0)
        out.append("--- %s ---\n%s" % (os.path.basename(f), o))
    return code, "\n".join(out)


def call_mechscan(game, case=None):
    g = gate_path("mech_scan.py")
    tl = os.path.join(game, "tl")
    if not g or not os.path.isdir(tl):
        return None, "N/A（无 tl/ 或闸门缺失）"
    return run([PY, g, tl, "--langs", LANG])


def call_contentmatch(game, case=None):
    g = gate_path("content_match.py")
    # 不硬编码章节名：content_match 已改为自动发现 <scripts-dir>/*.rpy，
    # 这里只核“原文目录存在且非空”（旧写法钉定 day01.rpy，与闸门口径不一致）
    sdir = os.path.join(game, "scripts")
    if not g or not os.path.isdir(sdir) or not glob.glob(os.path.join(sdir, "*.rpy")):
        return None, "N/A（无原文 scripts/*.rpy 或闸门缺失）"
    cmd = [PY, g, LANG, game]
    # T4：按样本目录找 exempt.json，有则传 --exempt（验证台账豁免机制）
    if case is not None:
        exempt = os.path.join(FIXTURES, case.cid, "exempt.json")
        if os.path.isfile(exempt):
            cmd += ["--exempt", exempt]
    return run(cmd)


def call_punctnative(game, case=None):
    """T1：punct_native.py 是改写工具，不是检测闸门。普通用例（P1/P2）用，GAP 用例跳过。"""
    g = gate_path("punct_native.py")
    tl = os.path.join(game, "tl")
    if not g or not os.path.isdir(tl):
        return None, "N/A（无 tl/ 或闸门缺失）"
    # T1：用 case.langs[0] 而不是 LANG（允许样本指定语言，如 P2 用 es_ES）
    lang = case.langs[0] if case and case.langs else LANG
    cmd = [PY, g, "--tl", tl, "--lang", lang, "--dry"]
    # 按样本目录找 registry.json
    if case is not None:
        registry = os.path.join(FIXTURES, case.cid, "registry.json")
        if os.path.isfile(registry):
            cmd += ["--registry", registry]
    return run(cmd)


def call_mechlang(game, case=None):
    """M28 + G2 收口（2026-09-08）：mech_lang 两层并存，非替换。
    第一层 preflight：--selftest 独立自检，保住 M28 对「检测器不退化」的回归保护；
    第二层 GAP 判定：对样本 game/tl 跑结构档扫描，把唯一能抓 G2「顶格译文行」的检测器
    真正对准样本——此前本函数忽略 game 参数、只跑 selftest，G2 样本从没被喂进 scan_lang。
    ⛔ 未改 mech_lang 任何检测逻辑（顶格译文行检测器与 selftest 断言早已存在）。"""
    g = gate_path("mech_lang.py")
    if not g:
        return None, "N/A（mech_lang.py 缺失）"
    # 第一层：selftest 预检（不依赖样本）。失败＝检测器有盲区，样本扫描结果不可信。
    st_code, st_out = run([PY, g, "--selftest"])
    if st_code is None:
        return None, st_out
    if st_code != 0 or "FAIL" in st_out:
        return st_code, "[mech_lang selftest 预检失败——检测器有盲区，样本扫描不可信]\n" + st_out
    # 第二层：扫样本结构档（G2 收口）。无样本 tl/ 目录时退回纯 preflight 结论。
    tl = os.path.join(game, "tl")
    if not os.path.isdir(tl):
        return 0, "[mech_lang selftest 预检通过；样本无 tl/ 目录，跳过结构档扫描]"
    scan_code, scan_out = run([PY, g, "--tl", tl, "--lang", LANG, "--checks", "structure"])
    if scan_code is None:
        return None, scan_out
    return scan_code, "[mech_lang selftest 预检通过]\n[mech_lang 样本结构档扫描]\n" + scan_out


ALL_GATES = [("font_coverage.py", call_fontcov), ("verify.py", call_verify),
             ("mech_scan.py", call_mechscan), ("content_match.py", call_contentmatch),
             ("punct_native.py", call_punctnative), ("mech_lang.py", call_mechlang)]

# T1：punct_native 是改写工具，不是检测闸门，GAP 用例跳过它
# M28: mech_lang --selftest 是独立自检，不依赖样本，纳入检测闸门
DETECT_GATES = [("font_coverage.py", call_fontcov), ("verify.py", call_verify),
                ("mech_scan.py", call_mechscan), ("content_match.py", call_contentmatch),
                ("mech_lang.py", call_mechlang)]

# 各闸门"干净"的判定（GAP 用例用：全绿＝陷阱溜过）
# ⚠ content_match 一天一组输出（day01/02/03 各一套），**绝不能用子串包含判定**：
#   旧写法 `"[漏译] 0 条" in o` 只要任意一天为 0 就算绿，day01 有漏译也会被当干净（假绿）。
#   2026-09-03 会话 A 发现、收口修正：改为正则确认**不存在任何非零项**。
#   不计 [块多于原文]（dup）——双分支同句属正常，v1 起就是"仅登记"不算缺陷。
def mech_total_all_zero(out):
    """mech_scan 的「干净」预言机：直接取总计行里**全部**档位的计数，任一档非 0 即不干净。

    2026-10-02 反方格2 抓出旧写法只认 A–E 五个档名、F/G 漏在外＝死断言；
    这里不再枚举档名，新增档位无需再改本函数（自证件：M11 只命中 F、M12 只命中 G）。
    """
    m = re.search(u'总计：(.+)', out)
    if not m:
        return False
    nums = re.findall(r'(\d+)', m.group(1))
    return bool(nums) and all(n == '0' for n in nums)


CLEAN_MARK = {
    "font_coverage.py": lambda c, o: c == 0 and "结论：PASS" in o,
    "verify.py": lambda c, o: c == 0 and "RESULT: PASS" in o and "RESULT: FAIL" not in o,
    # 2026-10-02 反方格2：旧写法把「干净」写死成 A–E 五个档名，判据后来加了 F（重复 old）
    # 与 G（插值保真）没跟着改 ⇒ 只命中 F/G 的样本会被判「所有闸门都抓不到」，
    # 把「已经抓到」误折算成 GAP-CONFIRMED（教科书式死断言）。现改为解析总计行
    # **全部**档位数字，今后再加档位自动纳入；配套自证件 M11（只命中 F）/M12（只命中 G）。
    "mech_scan.py": lambda c, o: mech_total_all_zero(o),
    "content_match.py": lambda c, o: not re.search(
        r'\[(漏译|幽灵块|空块|增写)\]\s+(?!0)', o),
    # M28 preflight（--selftest 退出 0 且无 FAIL）＋ G2 收口（2026-09-08）：样本结构档
    # 未命中「顶格译文行 N≥1」。两层并存——selftest 保护检测器不退化；结构档扫描把唯一能抓
    # G2 的检测器对准样本。render 命中时输出「结构档：顶格译文行 N」，N≥1 即判不干净＝陷阱被逮住。
    "mech_lang.py": lambda c, o: (c == 0 and "FAIL" not in o
                                  and "预检失败" not in o
                                  and not re.search(r"顶格译文行\s+[1-9]", o)),
}


def judge(case):
    """返回 (状态, 详情列表)。状态 ∈ PASS / FAIL / GAP-CONFIRMED / SKIP"""
    game = game_of(case)
    if not os.path.isdir(game):
        return "SKIP", ["样本未生成，请先跑 make_fixtures.py"]
    exp = case.expect
    details = []

    if case.gate == "GAP":
        caught = []
        # T1：GAP 用例只跑检测闸门，跳过 punct_native（改写工具）
        for name, fn in DETECT_GATES:
            code, out = fn(game, case)
            if code is None:
                details.append("%-18s N/A" % name)
                continue
            mark = CLEAN_MARK.get(name)
            clean = mark(code, out) if mark else (code == 0)
            details.append("%-18s 退出码=%s 干净=%s" % (name, code, clean))
            if not clean:
                caught.append(name)
                for line in out.split("\n"):
                    if any(k in line for k in ("缺:", "[!", "[A-", "[B-", "[C-", "[D-",
                                               "漏译]", "幽灵块]", "空块]", "FAIL", "WARN")):
                        details.append("      | %s" % line.strip()[:150])
        if caught:
            return "FAIL", details + [
                "已有闸门能抓这个陷阱：%s" % ", ".join(caught),
                "→ 请把它从 GAP 转正：改 cases.py 的 gate='%s' 并补 expect。" % caught[0]]
        return "GAP-CONFIRMED", details + ["所有闸门全绿 ＝ 陷阱静默溜过（口子仍开着，符合当前预期）"]

    fn = dict(ALL_GATES).get(case.gate)
    if fn is None:
        return "SKIP", ["未知闸门：%s" % case.gate]
    code, out = fn(game, case)
    if code is None:
        return "SKIP", [out]

    bad = []
    want_exit = exp.get("exit")
    if want_exit is not None and code != want_exit:
        bad.append("退出码 期望 %s 实际 %s" % (want_exit, code))
    for s in exp.get("contains", []):
        if s not in out:
            bad.append("输出未含期望片段：%r" % s)
    for s in exp.get("absent", []):
        if s in out:
            bad.append("输出出现了不该有的片段：%r" % s)

    if exp.get("notes"):
        details.append("备注：%s" % exp["notes"])
    for line in out.split("\n"):
        if any(k in line for k in ("缺:", "结论：", "RESULT:", "总计：", "[A-", "[B-",
                                   "[C-", "[D-", "漏译]", "幽灵块]", "空块]", "护栏]", "[!]")):
            details.append("      | %s" % line.strip()[:160])
    if bad:
        return "FAIL", details + ["断言失败：" + b for b in bad]
    return "PASS", details


def main():
    ap = argparse.ArgumentParser(description="闸门回归跑批")
    ap.add_argument("--case", help="只跑 ID 含该子串的样本")
    ap.add_argument("--verbose", action="store_true", help="打印每个样本的完整闸门输出")
    args = ap.parse_args()

    cases = [c for c in CASES if not args.case or args.case in c.cid]
    print("=" * 78)
    print("闸门回归跑批 ｜ 样本 %d 个 ｜ 语言代码 %s" % (len(cases), LANG))
    print("闸门来源：%s" % SKILLS)
    print("=" * 78)

    try:
        ensure_fonts(cases)
    except FontToolsMissing as exc:
        print("\n未跑成：%s" % exc)
        print("本批回归未执行（退出码 2，与闸门退化 FAIL 的退出码 1 区分）。")
        sys.exit(2)

    tally = {}
    for case in cases:
        state, details = judge(case)
        tally[state] = tally.get(state, 0) + 1
        icon = {"PASS": "✅", "FAIL": "❌", "GAP-CONFIRMED": "🕳", "SKIP": "⚪"}[state]
        print("\n%s %-30s [%s]" % (icon, case.cid, state))
        print("   陷阱来源：%s" % case.why[:200])
        for d in details:
            print("   %s" % d)
        if args.verbose and state == "FAIL":
            game = game_of(case)
            for name, fn in ALL_GATES:
                code, out = fn(game)
                if code is not None:
                    print("   ---- %s 完整输出 ----" % name)
                    for line in out.split("\n")[:60]:
                        print("     %s" % line)

    print("\n" + "=" * 78)
    order = ["PASS", "GAP-CONFIRMED", "FAIL", "SKIP"]
    print("汇总：" + "  ".join("%s %d" % (k, tally.get(k, 0)) for k in order if tally.get(k)))
    # GAP 汇总分两档打印（2026-09-08 G3 收口批）：此前把三个 GAP 一起打印成「无人看守的口子」，
    # 把「已裁决不做」与「可关掉／待补」混成一档，诱导后续会话反复重提已裁项。现拆两档。
    # 分档约定：GAP 样本 notes 含哨兵「【已裁决不做】」→ 已裁决档（永久 GAP、有拍板出处、勿再提议）；
    #           其余 GAP → 可关掉／待补档（含预防性维持登记，未来可选收口）。
    gaps = [c for c in cases if c.gate == "GAP"]
    if gaps:
        adj = [c.cid for c in gaps if "【已裁决不做】" in (c.expect.get("notes") or "")]
        openable = [c.cid for c in gaps if c.cid not in adj]
        if openable:
            print("🕳 GAP·可关掉／待补（含预防性维持登记，未来可选收口）：%s" % ", ".join(openable))
            print("   这些样本断言「当前所有静态闸门都抓不到」；哪天有闸门能抓了，它会 FAIL 提醒你转正。")
        if adj:
            print("⚖ GAP·已裁决不做（永久保持，有拍板出处，勿再提议补闸门）：%s" % ", ".join(adj))
            print("   由官方 lint／verify_gate 第四步在运行时兜底；GAP 仅指静态矩阵无闸门看守，非无人看守的漏洞。")
    n_fail = tally.get("FAIL", 0)
    print("结论：%s" % ("全部符合预期" if not n_fail else "%d 个样本不符合预期，闸门可能已退化" % n_fail))
    print("=" * 78)
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
