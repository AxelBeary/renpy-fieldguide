# -*- coding: utf-8 -*-
"""
punct_normalize.py — Ren'Py 译文"沉默行节拍映射 + 转义引号配对"归一工具（码点级，scan 默认只读，--apply 才写盘）

⚠ 与 punct_native.py 的分工（新手必读，两者不可混用）：
  - punct_native.py（在 renpy-vn-translation 技能）＝【普通行】本族省略号"目标形"归一
      （把整段 U+2026 / ASCII 点连拉成项目登记的单一目标形），它主动跳过沉默行与 common.rpy。
  - punct_normalize.py（本脚本）＝【沉默行节拍映射】(--mode ellipsis：整行只有省略号时按递进节拍
      n<=2→"…"、3-4→"… …"、>=5→"… … …") ＋【转义直引号成对替换】(--mode quotes)。
  普通行归一走 punct_native，沉默行节拍与引号配对走本脚本；选错会静默改写本不该动的行。
  两脚本都要求"项目标点登记表"：punct_native 靠 --registry，本脚本 --apply 靠 --registry（见下）。

来源：2026-09-02 海风友别西语引号批（转义直引号→项目登记引号对 33 对）与泰语省略号批（U+2026 连续段归一 98 处）
两套一次性脚本的通用化合并。

模式：
  --mode quotes    译文行转义直引号 \\" 成对替换为【项目登记表锁定的】quotes.outer [开,闭]
                   （逐行交替配对；本脚本自带默认引号形已被删除——内置默认形属伪锁定源）
  --mode ellipsis  译文行 U+2026 连续段按沉默行节拍映射归一：n<=2→"…"、3-4→"… …"、>=5→"… … …"
                   （单点保持不动；ASCII "..." 不处理——UI 进度串三点本合规且可能是引擎比较键）

纪律（内置，勿绕过）：
  - 【T1 安全网】批量写（--apply）必须带 --registry，且该语的那个**具体槽位**已拍板，
    否则点名并非 0 退出、拒绝落盘（强制转只扫）。拍板与否看【三态】，不看 key 在场：
      实形          -> 已锁定，--apply 可写；已锁定时 --open/--close 只准重复登记形，不准改判
      null/空数组/缺槽 -> 未锁定（未拍板）：拒绝落盘 + 给确切补键命令；**不回退任何默认形**
      整语 key 缺席     -> 同样是未锁定，不是"该语禁用"
      空值/空串         -> 数据事故（会把全篇该标点整段删掉且不报错，2026-10-05 实测）→ rc=2
  - 引号形只能来自登记表：未登记时 --mode quotes 只做统计（报 ESC 计数与配对可行性），不改写任何行
  - 跳过注释行（# 开头，中文原文引文）；跳过 old 行（引擎源串永不动）
  - 奇数个 \\" 的行跳过并报警（不猜配对）
  - 二进制读写：保留原文件 BOM 与行尾（CRLF/LF 原样回写），绝不做 LF↔CRLF 归一
  - --apply 后自动复扫回读（码点计数），输出对称性/残留结论
  - 施工后仍须由主流程跑三道闸门（机械预扫/术语防回退/官方 lint），本工具不替代闸门

用法：
  python punct_normalize.py --tl <tl目录> --lang es_ES --mode quotes --registry <punct_registry.json> --apply
      （开/闭形取登记表 es_ES.quotes.outer；--open/--close 只用于显式声明与登记形一致，带不同形会被拒）
  python punct_normalize.py --tl <tl目录> --lang th_TH --mode ellipsis          # 只扫不改
  python punct_normalize.py --registry <json> --decide 参见 punct_registry_init.py decide 子命令
  python punct_normalize.py --selftest                                        # 安全网哨兵自检
"""
import argparse, json, pathlib, re, sys

sys.stdout.reconfigure(encoding="utf-8")
E = "\u2026"
ESC = chr(92) + chr(34)  # \"
BOM = b"\xef\xbb\xbf"
# 与 punct_registry_init.NBSP_POLICIES / punct_guard.NBSP_POLICIES 逐字同构（枚举不是本脚本的活，
# 但写盘前拿一张烂枚举当"没看见"会让下游闸门拿到一张自己都不认的表）
NBSP_POLICIES = ("keep_nbsp", "keep_narrow_nbsp", "keep_plain_space", "as_is")
SLOT_PATHS = ("ellipsis", "quotes.outer", "quotes.inner", "dashes",
              "spacing.before_high_punct", "spacing.nbsp_policy")


def iter_files(tl_dir, lang):
    root = pathlib.Path(tl_dir) / lang
    if not root.exists():
        sys.exit(f"目录不存在: {root}")
    return sorted(root.rglob("*.rpy"))


def read_lines(path):
    """二进制读，保 BOM 与行尾：返回 (keepends 行列表, 是否带 BOM)。"""
    raw = path.read_bytes()
    had_bom = raw.startswith(BOM)
    text = raw.decode("utf-8-sig") if had_bom else raw.decode("utf-8")
    return text.splitlines(keepends=True), had_bom


def write_lines(path, lines, had_bom):
    """二进制写，原样回写行尾与 BOM，绝不做换行归一。"""
    data = "".join(lines).encode("utf-8")
    path.write_bytes((BOM + data) if had_bom else data)


def load_registry(path):
    """项目标点登记表 JSON（兼容 punct_native / punct_guard 的同一张表）。

    本函数只负责"能不能读"，**不负责**"该槽拍板了没"（那在 slot_* 三个函数里）。
    但空串是个例外：它不是三态之一，它是消字机（2026-10-05 实测：登记值为空串会把全篇
    该标点整段删掉且不报错），所以在装载时就直接 rc=2，不允许它走到改写那一步。
    表不存在 / 坏 JSON / 结构非法 / 空串值 → 点名并 rc=2（绝不当成"没登记所以按默认盲改"）。"""
    p = pathlib.Path(path)
    if not p.is_file():
        print(f"[!] 登记表不存在: {path}")
        sys.exit(2)
    try:
        data = json.loads(p.read_bytes().decode("utf-8-sig"))
    except (ValueError, OSError) as e:
        print(f"[!] 登记表读取失败: {path}（{e}）")
        sys.exit(2)
    if not isinstance(data, dict):
        print(f"[!] 登记表顶层必须是对象 {{lang: {{...}}}}: {path}")
        sys.exit(2)
    out = {}
    for lang, prof in data.items():
        if lang.startswith("_"):
            continue
        if not isinstance(prof, dict):
            print(f"[!] 登记表 {lang} 的值不是对象（应为 {{...}}）: {path}")
            sys.exit(2)
        for _path in ("ellipsis", "quotes.outer", "quotes.inner", "dashes",
                      "spacing.before_high_punct", "spacing.nbsp_policy"):
            _v = slot_value(prof, _path)
            # 只把**逐字空串**当消字机："\xa0"/"\u202f" 这类空白字符本身就是 before_high_punct
            # 的合法形（与 punct_guard._slot_violation 同一口径：`not p` 而非 `not p.strip()`）
            if isinstance(_v, str) and _v == "":
                print(f"[!] 登记表 {lang}.{_path} 是空串：空串会把全篇该标点整段删掉且不报错"
                      f"（未拍板请写 null，不是空串）: {path}")
                sys.exit(2)
            if isinstance(_v, list):
                for _i, _p in enumerate(_v):
                    if isinstance(_p, str) and _p == "":
                        print(f"[!] 登记表 {lang}.{_path} 第 {_i + 1} 形是空串（同上，消字机）: {path}")
                        sys.exit(2)
            if _path == "spacing.nbsp_policy" and isinstance(_v, str) and _v not in NBSP_POLICIES:
                print(f"[!] 登记表 {lang}.{_path} 只接受枚举 {'|'.join(NBSP_POLICIES)}，收到 {repr(_v)}: {path}")
                sys.exit(2)
        if not str(prof.get("basis", "")).strip():
            print(f"[~] 登记表 {lang} 缺 basis（拍板出处），建议补上便于溯源")
        out[lang] = prof
    return out


def slot_value(prof, path):
    """按点分路径取登记槽的值；缺键 / 中间层不是对象 → None（那算未拍板，不是错误）。"""
    node = prof
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def slot_is_undecided(v):
    """三态里的"还没拍板"：缺键 / null / 空数组 / 子骨架全空。空串不在此列（那是事故）。"""
    if v is None:
        return True
    if isinstance(v, (list, dict)) and not v:
        return True
    if isinstance(v, dict):
        return all(slot_is_undecided(x) for x in v.values())
    return False


def slot_shape_error(path, v):
    """已拍板槽的形状把关：返回错误串或 None（None = 形状可用）。"""
    if path.startswith("quotes."):
        if not isinstance(v, list) or len(v) != 2:
            return f"{path} 必须是 [开,闭] 两形，实得 {v!r}"
        for i, c in enumerate(v):
            if not isinstance(c, str) or not c:
                return f"{path} 第 {i + 1} 形是空值（空串是数据事故，未拍板请写 null）"
            if len(c) > 1:
                return f"{path} 第 {i + 1} 形必须是一个字符，实得 {c!r}"
        return None
    if path == "dashes":
        if not isinstance(v, list) or not v:
            return f"dashes 必须是非空允许形数组，实得 {v!r}"
        for i, c in enumerate(v):
            if not isinstance(c, str) or not c:
                return f"dashes 第 {i + 1} 形是空值（空串是数据事故）"
        return None
    if not isinstance(v, str) or not v:
        return f"{path} 必须是形字符串，实得 {v!r}"
    if len(v) > 1 and v != "...":
        return f"{path} 必须是一个码点（ellipsis 也可拍板三点 '...'），实得 {v!r}"
    return None


def decide_hint(lang, path):
    """未锁定时给出的**确切**补键命令（约束 3：不能只说"未锁定"就收尾）。"""
    rhs = ("<U+XXXX,U+XXXX>" if path.startswith("quotes.")
           else ("<U+XXXX[,U+XXXX...]>" if path == "dashes"
                 else ("<keep_nbsp|keep_narrow_nbsp|keep_plain_space|as_is>"
                       if path.endswith("nbsp_policy") else "<U+XXXX>")))
    return ("    补键：python punct_registry_init.py decide --registry \"<登记表>\" "
            f"--decide '{lang}.{path}={rhs}' --basis '<拍板出处>'")


def slot_state(prof, path):
    """把一个登记槽归成三态之一：('locked', 值) / ('undecided', 理由) / ('bad', 理由)。

    与 punct_registry_init.slot_undecided / punct_guard.ingest_registry_slot 同构（同一批键名、
    同一套 null/空数组/缺槽＝未拍板语义），差别只在装载侧不做整轮拒。空串早在 load_registry
    就 rc=2 了，进不到这里。
    """
    if prof is None:
        return "absent", None, "该语言未在项目登记表里出现（key 缺席＝未拍板，不是\"该语禁用\"）"
    v = slot_value(prof, path)
    if slot_is_undecided(v):
        return "undecided", None, "登记值是 null/空数组/该槽缺席"
    err = slot_shape_error(path, v)
    if err:
        return "bad", None, err
    st = prof.get("status")
    if isinstance(st, str) and st.strip() and st.strip() != "decided":
        return "undecided", None, ("条目 status=%r 说明这条还没走完拍板流程"
                                   "（schema 只认 decided；proposed-pending-user 不算锁定）" % st)
    return "locked", v, ""


BEAT_FORMS = (E,)  # 沉默行节拍映射的目标形只有单码点 U+2026 一种


def beat_scope_note(lang, form):
    return (f"{lang}.ellipsis 登记形是 {form!r}，不属本脚本的节拍映射范围（本脚本只把连续段落成 "
            f"{E!r} 的单/双/三连）——那类归一走 punct_native.py --registry；"
            f"拒绝落盘（转只扫），也不拿内置 U+2026 顶替项目拍板形。")



def map_run(m):
    n = len(m.group())
    if n <= 2:
        return E
    if n <= 4:
        return E + " " + E
    return E + " " + E + " " + E


def process_quotes(lines, op, cl):
    changed, pairs, warns = 0, 0, []
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("#") or s.startswith("old ") or ESC not in ln:
            continue
        if ln.count(ESC) % 2 != 0:
            warns.append((i + 1, s[:80]))
            continue
        out, n, j = [], 0, 0
        while j < len(ln):
            if ln.startswith(ESC, j):
                out.append(op if n % 2 == 0 else cl)
                n += 1
                j += 2
            else:
                out.append(ln[j])
                j += 1
        lines[i] = "".join(out)
        changed += 1
        pairs += n // 2
    return changed, pairs, warns


def process_ellipsis(lines):
    changed, runs = 0, 0
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("#") or s.startswith("old ") or E not in ln:
            continue
        new, cnt = re.subn(E + "{2,}", map_run, ln)
        if cnt:
            lines[i] = new
            changed += 1
            runs += cnt
    return changed, runs


def count_quotes(lines):
    """只统计（预览）：报有多少行带转义直引号、多少对，奇数行继续报警。

    存在的原因：引号形未拍板时 **不能拿任何默认形去改写**，也不能干脆不说——
    得让人看到"这里有 N 行在等一个拍板"（Health Rule #6：跳过必计数）。
    """
    rows, pairs, warns = 0, 0, []
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("#") or s.startswith("old ") or ESC not in ln:
            continue
        if ln.count(ESC) % 2 != 0:
            warns.append((i + 1, s[:80]))
            continue
        rows += 1
        pairs += ln.count(ESC) // 2
    return rows, pairs, warns


def verify(tl_dir, lang, mode, op, cl):
    counts = {}
    # op/cl 在无登记表/未拍板的轮次里是 None（本脚本不带内置默认形），不得拿 None 去 count
    for f in iter_files(tl_dir, lang):
        lines, _ = read_lines(f)
        for ln in lines:
            if ln.strip().startswith("#"):
                continue
            for k, ch in (("open", op), ("close", cl), ("U+2026", E), ("ESC", ESC)):
                if ch is None:
                    continue
                counts[k] = counts.get(k, 0) + ln.count(ch)
    print("== 复扫回读（码点级） ==")
    if mode == "quotes":
        print(f"{op!r}: {counts.get('open',0)}  {cl!r}: {counts.get('close',0)}  "
              f"对称: {'✅' if counts.get('open',0)==counts.get('close',0) else '❌'}")
        print(f"译文行残留 \\\" : {counts.get('ESC',0)}（应仅剩 old 行持有——old 行不计入本扫描需人工确认）")
    else:
        runs2 = 0
        for f in iter_files(tl_dir, lang):
            lines, _ = read_lines(f)
            for ln in lines:
                s = ln.strip()
                if s.startswith("#") or s.startswith("old "):
                    continue
                runs2 += len(re.findall(E + "{2,}", ln))
        print(f"U+2026 总数: {counts.get('U+2026',0)}  译文行残留连续段(>=2): {runs2} {'✅' if runs2==0 else '❌'}")


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    ap = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="沉默行节拍映射 + 转义引号配对归一（scan 默认只读，--apply 才写盘）。",
        epilog=("分工：普通行本族省略号形归一走 punct_native.py（renpy-vn-translation，--registry 未登记拒绝落盘）；"
                "本脚本只管【沉默行节拍映射】--mode ellipsis 与【转义直引号配对】--mode quotes，两者不可混用。\n"
                "批量写 --apply 必须带 --registry 且 --lang 已登记，否则点名并非 0 退出、拒绝落盘。"))
    ap.add_argument("--tl", required=True, help="tl 目录（如 game/tl）")
    ap.add_argument("--lang", required=True, help="语言目录名（如 es_ES）")
    ap.add_argument("--mode", choices=["quotes", "ellipsis"], required=True)
    ap.add_argument("--open", default=None,
                    help="quotes 模式开引号：**无内置默认值**。目标形只能来自登记表 "
                    "<lang>.quotes.outer；给了就必须与登记形一致（内置默认形属伪锁定源）")
    ap.add_argument("--close", default=None,
                    help="quotes 模式闭引号：同上，对应 <lang>.quotes.outer 的闭形")
    ap.add_argument("--registry", help="项目标点登记表 JSON；--apply 必须提供且该语言已登记，否则拒绝落盘、退出码非 0")
    ap.add_argument("--apply", action="store_true", help="写盘（缺省只扫描报告）；受 --registry 安全网约束")
    a = ap.parse_args()

    write = a.apply
    exit_code = 0
    op = cl = None
    slot = "quotes.outer" if a.mode == "quotes" else "ellipsis"
    registry = None
    state, val, reason = "noref", None, "没给 --registry（本脚本不带任何默认形可回退）"
    if a.registry:
        registry = load_registry(a.registry)          # 空串等消字机在这里直接 rc=2
        state, val, reason = slot_state(registry.get(a.lang), slot)
        if state == "bad":
            print(f"[!] 登记表 {a.lang}: {reason}")
            sys.exit(2)
        if state == "locked" and a.mode == "quotes":
            op, cl = val[0], val[1]

    if write:
        if not a.registry:
            print("WARN --apply 需要项目标点登记表 --registry（沉默行节拍形/引号形均属拍板项）；"
                  "未提供登记表，拒绝落盘（转只扫）。本脚本不带任何默认形可回退。")
            write = False
            exit_code = 1
        elif state in ("absent", "undecided"):
            print(f"WARN {a.lang}.{slot} 未锁定（{reason}）：未拍板≠禁用，拒绝落盘（转只扫），"
                  f"也不回退任何内置默认形。")
            print(decide_hint(a.lang, slot))
            write = False
            exit_code = 1
        elif state == "locked" and a.mode == "ellipsis" and val not in BEAT_FORMS:
            print("WARN " + beat_scope_note(a.lang, val))
            write = False
            exit_code = 1
        elif a.mode == "quotes" and ((a.open is not None and a.open != op)
                                     or (a.close is not None and a.close != cl)):
            print(f"WARN --open/--close 收到 {a.open!r}/{a.close!r}，而项目登记形（{a.lang}.quotes.outer）"
                  f"是 {op!r}/{cl!r}：改判请回登记表走 decide，不要拿命令行夹带一枚没拍板过的形去"
                  f"批量改写整部译文。拒绝落盘（转只扫）。")
            write = False
            exit_code = 1
        else:
            basis = str(registry[a.lang].get("basis", "")).strip()
            shown = (repr(op) + "/" + repr(cl)) if a.mode == "quotes" else repr(val)
            print(f"项目登记命中：{a.lang} 槽 {slot}＝{shown}（依据：{basis or '未填 basis'}）")
    elif state == "locked" and a.mode == "ellipsis" and val not in BEAT_FORMS:
        # 只扫时也要说清楚：下面的"将改"只是节拍预览，真拿 --apply 会被拦下
        print("[~] " + beat_scope_note(a.lang, val))

    if a.mode == "quotes" and op is None:
        if a.open is not None and a.close is not None:
            op, cl = a.open, a.close
            print("[~] 本轮引号形来自命令行（登记表没这个槽或没给 --registry）：只算预览，"
                  "--apply 会被上面的安全网拦下。")
        else:
            print(f"[NOT LOCKED] {a.lang}.quotes.outer 未拍板且命令行未给形：本轮只统计 "
                  f'转义直引号 {ESC!r} 的分布与配对可行性，不改写任何行（不回退任何内置默认引号形）。')
            print(decide_hint(a.lang, "quotes.outer"))

    total_c = total_n = 0
    all_warns = []
    count_only = a.mode == "quotes" and op is None   # 引号形未拍板：只统计，不报"将改"
    for f in iter_files(a.tl, a.lang):
        lines, had_bom = read_lines(f)
        if a.mode == "quotes":
            if op is None:
                changed, n, warns = count_quotes(lines)
            else:
                changed, n, warns = process_quotes(lines, op, cl)
            all_warns += [(f.name, *w) for w in warns]
        else:
            changed, n = process_ellipsis(lines)
        if changed:
            print(f"{'已改' if write else ('可配对' if count_only else '将改')}: {f.name}  "
                  f"{changed} 行 / {n} {'对' if a.mode=='quotes' else '处'}")
            if write:
                write_lines(f, lines, had_bom)
            total_c += changed
            total_n += n
    for w in all_warns:
        print(f"⚠ 奇数引号跳过 {w[0]} L{w[1]}: {w[2]}")
    print(f"\n{'施工' if write else ('可配对统计' if count_only else '扫描')}合计: "
          f"{total_c} 行 / {total_n} {'对' if a.mode=='quotes' else '处'}")
    if write:
        verify(a.tl, a.lang, a.mode, op, cl)
        print("\n提醒：本工具不替代三道闸门，施工后请跑机械预扫/术语防回退/官方 lint。")
    if exit_code:
        sys.exit(exit_code)


def selftest():
    """安全网哨兵：坏样本必须真能红。证明 T1 安全网拦得住盲改（未登记绝不落盘），
    且登记后确实生效（防"全绿是死代码"），并守住行尾不被静默归一。"""
    import os, shutil, subprocess, tempfile
    bad = ran = 0

    def check(name, cond, note=""):
        nonlocal bad, ran
        ran += 1
        print("  [%s] %-30s %s" % ("PASS" if cond else "FAIL", name, note[:92]))
        if not cond:
            bad += 1

    me = os.path.abspath(__file__)

    def cli(tl, lang, mode, apply, registry=None, extra=None):
        args = [sys.executable, me, "--tl", tl, "--lang", lang, "--mode", mode]
        if apply:
            args.append("--apply")
        if registry:
            args += ["--registry", registry]
        if extra:
            args += list(extra)
        p = subprocess.run(args, shell=False,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return p.returncode, p.stdout.decode("utf-8", "replace")

    tmp = tempfile.mkdtemp(prefix="pnorm_selftest_")
    try:
        def regfile(name, obj):
            p = os.path.join(tmp, name)
            with open(p, "wb") as fh:
                fh.write(json.dumps(obj, ensure_ascii=True, indent=2).encode("utf-8"))
            return p

        def blank_entry():
            """零预填骨架（与 punct_registry_init.new_entry() 逐字同构：键全在、值全 null）。"""
            return {"ellipsis": None,
                    "quotes": {"outer": None, "inner": None},
                    "dashes": None,
                    "spacing": {"before_high_punct": None, "nbsp_policy": None},
                    "basis": None, "status": "decided"}

        tl = os.path.join(tmp, "tl")
        d = os.path.join(tl, "th_TH", "scripts")
        os.makedirs(d)
        f = os.path.join(d, "day01.rpy")
        body = ('translate th_TH day01_a_11111111:\n'
                '    "' + E * 4 + '"\n'
                '    "' + E * 3 + '"\n')
        with open(f, "wb") as fh:
            fh.write(body.encode("utf-8"))  # LF，无 BOM
        pristine = open(f, "rb").read()
        # ①--apply 无 registry → 点名拒绝、非 0、字节不变（洞被堵）
        code, out = cli(tl, "th_TH", "ellipsis", True)
        check("apply_no_registry_refuses", code != 0 and "拒绝落盘" in out
              and open(f, "rb").read() == pristine, "rc=%s" % code)
        # ②--apply registry 里没有该语 → 同样拒绝、字节不变
        reg_other = regfile("reg_other.json", {"fr_FR": {"basis": "x"}})
        code, out = cli(tl, "th_TH", "ellipsis", True, reg_other)
        check("lang_absent_in_registry_refuses", code != 0 and "未在项目登记" in out
              and open(f, "rb").read() == pristine, "rc=%s" % code)
        # ③登记表文件不存在 → rc=2 点名，绝不当成"没登记按默认盲改"
        code, out = cli(tl, "th_TH", "ellipsis", True, os.path.join(tmp, "nope.json"))
        check("missing_registry_named_rc2", code == 2 and "登记表不存在" in out
              and open(f, "rb").read() == pristine, "rc=%s" % code)
        # ④登记了具体槽位 → --apply 真改写（防全绿是死代码）；节拍生效
        reg = regfile("reg.json", {"th_TH": dict(blank_entry(), ellipsis=E, basis="selftest")})
        code, out = cli(tl, "th_TH", "ellipsis", True, reg)
        after = open(f, "rb").read()
        check("registered_apply_writes", code == 0 and after != pristine
              and (E + " " + E).encode("utf-8") in after, "rc=%s" % code)
        check("line_endings_preserved", b"\r\n" not in after, "LF 未被动成 CRLF")
        # ⑤只扫（无 --apply）→ 不改盘、rc=0
        with open(f, "wb") as fh:
            fh.write(pristine)
        code, out = cli(tl, "th_TH", "ellipsis", False)
        check("scan_mode_no_write_rc0", code == 0 and open(f, "rb").read() == pristine, "rc=%s" % code)

        # ---------- U3 制式键位：零预填 / 未锁定不猜 / 已锁定严判 / null 不崩 ----------
        # ⑧零预填模板（键全在、值全 null）：旧版只要语键在场就落盘（那等于拿内置形盲改）；
        #   新版必须拒，且 null 不能崩（约束 4）
        reg_blank = regfile("u3_blank.json", {"th_TH": blank_entry()})
        code, out = cli(tl, "th_TH", "ellipsis", True, reg_blank)
        check("u3_unprefilled_template_refuses_no_crash",
              code != 0 and "Traceback" not in out and "未锁定" in out
              and "--decide" in out and "th_TH.ellipsis=" in out
              and open(f, "rb").read() == pristine, "rc=%s" % code)
        # ⑧的假对照：同一张表只把 ellipsis 拍板 → 必须真落盘（证明上面不是死代码）
        code, out = cli(tl, "th_TH", "ellipsis", True, reg)
        check("u3_neg_control_same_table_after_decide_writes",
              code == 0 and (E + " " + E).encode("utf-8") in open(f, "rb").read(),
              "rc=%s" % code)
        with open(f, "wb") as fh:
            fh.write(pristine)
        # ⑨空串不属三态：那是消字机 → rc=2 点名（假对照：null 走的是 rc=1 未锁定，见 ⑧）
        code, out = cli(tl, "th_TH", "ellipsis", True,
                        regfile("u3_empty.json", {"th_TH": dict(blank_entry(), ellipsis="")}))
        check("u3_empty_string_value_is_data_accident_rc2",
              code == 2 and "空串" in out and "Traceback" not in out
              and open(f, "rb").read() == pristine, "rc=%s" % code)
        # ⑩拍板流程没走完（status=proposed-pending-user）不算锁定（假对照：⑧里 status=decided 已拍则写）
        code, out = cli(tl, "th_TH", "ellipsis", True,
                        regfile("u3_pending.json", {"th_TH": dict(blank_entry(), ellipsis=E,
                                                                 status="proposed-pending-user")}))
        check("u3_status_not_decided_is_not_locked",
              code != 0 and "status" in out and open(f, "rb").read() == pristine,
              "rc=%s" % code)
        # ⑪登记形不属本脚本范围 → 拒写并指向 punct_native（不拿内置 U+2026 顶替）
        code, out = cli(tl, "th_TH", "ellipsis", True,
                        regfile("u3_scope.json", {"th_TH": dict(blank_entry(), ellipsis="...",
                                                               basis="selftest")}))
        check("u3_registered_form_outside_beat_scope_refused",
              code != 0 and "punct_native" in out and open(f, "rb").read() == pristine,
              "rc=%s" % code)

        # 引号槽：建一个带转义直引号的 es_ES 样本
        de = os.path.join(tl, "es_ES", "scripts")
        os.makedirs(de)
        fe = os.path.join(de, "day02.rpy")
        ebody = ('translate es_ES day02_b_22222222:\n'
                 '    "' + ESC + 'hola' + ESC + ' mundo"\n')
        with open(fe, "wb") as fh:
            fh.write(ebody.encode("utf-8"))
        p_es = open(fe, "rb").read()
        OPENQ, CLOSEQ = chr(0xab), chr(0xbb)   # 故意不在源码里写成字面量，见下面的零预填断言
        # ⑫引号槽 null：拒写 + [NOT LOCKED] + 给确切补键命令，且只统计不改写
        code, out = cli(tl, "es_ES", "quotes", True, regfile("u3_qblank.json", {"es_ES": blank_entry()}))
        check("u3_quotes_undecided_refuses_and_only_counts",
              code != 0 and "[NOT LOCKED]" in out and "quotes.outer" in out
              and "Traceback" not in out and "可配对统计" in out and "将改" not in out
              and open(fe, "rb").read() == p_es, "rc=%s" % code)
        # ⑬已拍板 → 真改写（假对照：上面的 null 条目拒写）
        reg_pair = regfile("u3_qpair.json", {"es_ES": dict(
            blank_entry(), quotes={"outer": [OPENQ, CLOSEQ], "inner": None}, basis="selftest")})
        code, out = cli(tl, "es_ES", "quotes", True, reg_pair)
        wrote = open(fe, "rb").read()
        check("u3_quotes_registered_pair_writes",
              code == 0 and (OPENQ + "hola" + CLOSEQ).encode("utf-8") in wrote
              and ESC.encode("utf-8") not in wrote.splitlines()[-1], "rc=%s" % code)
        # ⑭命令行夹带一枚没拍板过的形 → 拒写（改判必须回登记表）
        with open(fe, "wb") as fh:
            fh.write(p_es)
        code, out = cli(tl, "es_ES", "quotes", True, reg_pair,
                        extra=["--open", chr(0x22), "--close", chr(0x22)])
        check("u3_cli_form_conflicting_with_registry_refused",
              code != 0 and "--open/--close" in out and open(fe, "rb").read() == p_es,
              "rc=%s" % code)
        # ⑭的假对照：--open/--close 与登记形一致 → 必须照写（证明 ⑭不是把关条件写反）
        code, out = cli(tl, "es_ES", "quotes", True, reg_pair,
                        extra=["--open", OPENQ, "--close", CLOSEQ])
        check("u3_neg_control_cli_form_matching_registry_writes",
              code == 0 and (OPENQ + "hola" + CLOSEQ).encode("utf-8") in open(fe, "rb").read(),
              "rc=%s" % code)
        # ⑮已拍板但形状不对（pair 只一形）→ rc=2 点名，不去猜第二个形
        with open(fe, "wb") as fh:
            fh.write(p_es)
        code, out = cli(tl, "es_ES", "quotes", True, regfile("u3_qbad.json", {"es_ES": dict(
            blank_entry(), quotes={"outer": [OPENQ, None]}, basis="selftest")}))
        check("u3_locked_slot_wrong_shape_rc2", code == 2 and "Traceback" not in out
              and "[!]" in out and open(fe, "rb").read() == p_es, "rc=%s" % code)
        # ⑯兄弟槽（dashes/spacing）在场不得把引号拍板块堵死（未知类 rc=3 那种旧错不能重犯）
        code, out = cli(tl, "es_ES", "quotes", True, regfile("u3_qfull.json", {"es_ES": dict(
            blank_entry(), quotes={"outer": [OPENQ, CLOSEQ], "inner": [chr(0x2018), chr(0x2019)]},
            dashes=[chr(0x2014)], spacing={"before_high_punct": chr(0xa0),
                                          "nbsp_policy": "keep_nbsp"}, basis="selftest")}))
        check("u3_sibling_slots_do_not_block_decided_quotes",
              code == 0 and "[REGISTRY]" not in out
              and (OPENQ + "hola" + CLOSEQ).encode("utf-8") in open(fe, "rb").read(),
              "rc=%s" % code)
        # ⑰零预填的源码级不变量：本脚本源码里不得出现任何内置引号字形，--open/--close 无默认值
        _src = open(me, encoding="utf-8").read()
        _help = subprocess.run([sys.executable, me, "--help"], shell=False,
                               stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")
        check("u3_no_builtin_quote_glyph_anywhere_in_source",
              chr(0xab) not in _src and chr(0xbb) not in _src
              and 'default=None' in _src and "无内置默认值" in _help,
              "源码零预填 + --open/--close 无默认")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("selftest: %d/%d %s" % (ran - bad, ran,
          "ALL PASS -- 登记表安全网可信" if bad == 0 else "%d FAILED -- 安全网失守" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    main()
