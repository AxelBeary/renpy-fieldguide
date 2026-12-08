# -*- coding: utf-8 -*-
"""
vn-* 子代理公共块一致性闸门（统一入口 audit_all.py 的 consistency 步）

用途：子代理档案（vn-review-<语>.md / vn-translate-<语>.md）里的公共块——硬性约束、
结构健全检查、标点呈报、机械批安全防线、临时文件红线——是复制粘贴维护的，改一处须
同步全部。本闸门逐块比对并报：漂移 DRIFT、档案文件缺失 MISSING FILE、
项目有该语却无档案 NO PROFILE。

langs 来源（不许拿硬编码表当事实源）：
  1) 给了 --project <项目根>（或 --tl <目录>）→ 从实目录 game/tl/* 的每个语言子目录
     推导，locale 形映射到档案短码（es_ES→es、zh_TW→zhtw、es_419→es419）；
     tl 目录不存在 / 为空 → [FATAL] 退出 1，**绝不**静默改用硬编码表。
  2) 两者都没给 → 用 FALLBACK_LANGS 硬编码表，并打印 [FALLBACK] 点名"本次用了 fallback"。

agents 目录解析（按档案实际存在的位置）：
  未给 --agents 时逐个探测候选，取真正放着**整份** vn-review-*.md 的那一个；全部落空 →
  [FATAL] 逐条打印尝试过的路径并退出 1。
  2026-10-21 起候选首位＝整夹 `~/.agents/agent-profile/translate/identities/review`；
  旧 `~/.agents/agents` 已归档；`~/.qoder-cn/agents` 现在只放**薄指针存根**（正文不在此），
  has_profiles() 会识别存根标记并跳过该目录，防止把存根当档案做公共块对账。

用法：python consistency_check.py [--agents <目录>] [--project <项目根>] [--tl <目录>] [--selftest]
退出码：0 全绿；1 有漂移/缺失/比对不成立/路径不可用；2 用法错误。
机器可读汇总行：drift_or_missing=<N> langs_source=<project-tl|fallback> langs=<K>
"""
import argparse
import contextlib
import io
import os
import re
import sys

# 仅作 fallback：真实口径来自 <项目>/game/tl/* 实目录（2026-10-21 与 24 语阵容同步）
FALLBACK_LANGS = ["de", "en", "es", "es419", "fr", "id", "it", "ja", "ko",
                  "pt", "ptpt", "ru", "th", "vi", "zhtw",
                  "pl", "uk", "tr", "cs", "hu", "fil", "nl", "sv", "fi"]


def agents_candidates():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.normpath(os.path.join(here, "..", "..", ".."))
    home = os.path.expanduser("~")
    # 首位＝可移植整夹（2026-10-21 起的唯一权威正文）；其余为历史落点，仅作兜底。
    return [os.path.join(home, ".agents", "agent-profile", "translate", "identities", "review"),
            os.path.join(root, "agents"),
            os.path.join(home, ".agents", "agents"),
            os.path.join(home, ".qoder-cn", "agents")]


STUB_MARK = "身份正文不在此文件"


def has_profiles(d):
    """目录里真有**整份**身份才 True；注册根薄存根不算（否则会拿存根做公共块对账）。"""
    try:
        names = [n for n in os.listdir(d) if n.startswith("vn-review-") and n.endswith(".md")]
    except OSError:
        return False
    for n in names:
        try:
            with io.open(os.path.join(d, n), encoding="utf-8", errors="replace") as f:
                head = f.read(4000)
        except OSError:
            continue
        if STUB_MARK not in head:
            return True
    return False


def resolve_agents_dir(explicit):
    """(dir, attempted) -- first candidate that really holds vn-review-*.md."""
    cands = [explicit] if explicit else agents_candidates()
    attempted = []
    for c in cands:
        p = os.path.normpath(os.path.abspath(c))
        attempted.append(p)
        if os.path.isdir(p) and has_profiles(p):
            return p, attempted
    return None, attempted


def tl_candidates(project, tl_arg):
    if tl_arg:
        return [os.path.normpath(os.path.abspath(tl_arg))]
    out = []
    if project:
        out.append(os.path.normpath(os.path.join(project, "game", "tl")))
        out.append(os.path.normpath(os.path.join(project, "tl")))
    return out


def profile_stems(dirname):
    """tl 目录名 -> 档案短码候选（zh_TW -> ['zh','zhtw']，es_ES -> ['es','eses']）"""
    base = os.path.basename(dirname.rstrip("/\\"))
    parts = [x for x in re.split(r"[_\-.]+", base) if x]
    cands = []
    if parts:
        cands.append(parts[0].lower())
        if len(parts) > 1:
            cands.append("".join(parts).lower())
    seen = []
    for c in cands:
        if c not in seen:
            seen.append(c)
    return seen


def resolve_langs(agents_dir, project, tl_arg):
    """(langs, source, findings); langs=None means the caller must refuse."""
    if not project and not tl_arg:
        print("[FALLBACK] 本次用了硬编码 fallback langs 表（%d 语：%s）；"
              "未给 --project/--tl，故未按 game/tl 实目录推导"
              % (len(FALLBACK_LANGS), ",".join(FALLBACK_LANGS)))
        return list(FALLBACK_LANGS), "fallback", 0
    tried = tl_candidates(project, tl_arg)
    tl_root = None
    for p in tried:
        if os.path.isdir(p):
            tl_root = p
            break
    if tl_root is None:
        print("[FATAL] 要求按实目录推导 langs，但 tl 目录都不存在，**拒绝**改用硬编码 fallback：")
        for p in tried:
            print("        %s" % p)
        return None, "fatal", 1
    dirs = sorted(d for d in os.listdir(tl_root)
                  if d != "None" and os.path.isdir(os.path.join(tl_root, d)))
    if not dirs:
        print("[FATAL] tl 目录里没有任何语言子目录，无比对面：%s" % tl_root)
        return None, "empty-tl", 1
    langs, findings = [], 0
    for dd in dirs:
        cands = profile_stems(dd)
        hit = None
        for s in cands:
            if os.path.isfile(os.path.join(agents_dir, "vn-review-%s.md" % s)):
                hit = s
                break
        if hit:
            langs.append(hit)
        else:
            print("[NO PROFILE] tl 目录 %s 在 %s 无对应 vn-review-<语>.md（短码候选：%s）"
                  % (dd, agents_dir, ",".join(cands) or "-"))
            findings += 1
    return sorted(set(langs)), "project-tl", findings


def read(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read()


def section(txt, header):
    """取 ## header 到下一个 ## 之间的正文"""
    m = re.search(r"^## " + re.escape(header) + r"\s*\n(.*?)(?=^## |\Z)", txt, re.M | re.S)
    return m.group(1).strip() if m else None


def bullet(txt, prefix):
    """取以 prefix 开头的整条子弹行"""
    for ln in txt.splitlines():
        s = ln.strip()
        if s.startswith(prefix):
            return s
    return None


PTR_MARK = "<PROFILE_ROOT>/shared/"
PTR_REQUIRED = ("vn-agent-common.md", "vn-genre-furry-bara.md")
# 指针模式不能只看"文件在不在"——shared 正文的骨架必须还在，否则闸门会把清空/半截的公共块判绿。
SHARED_ANCHORS = {
    "vn-agent-common.md": ("裁决次序", "※※"),
    "vn-review-core.md": ("结构健全检查", "标点类发现按本族规范呈报"),
    "vn-translate-core.md": ("机械批与整行替换的安全防线",),
    "vn-genre-furry-bara.md": ("不加料",),
}


def shared_dir_for(agents_dir):
    """identities/<fam> -> translate/shared（整夹布局）；不在整夹里则返回 None。"""
    cand = os.path.normpath(os.path.join(agents_dir, "..", "..", "shared"))
    return cand if os.path.isdir(cand) else None


def pointer_findings(text, fam, slug, shared_dir):
    """整夹指针模式：每份档案必须指到 common／族核心／圈层语域／本语标点模板，且 shared 真存在。"""
    need = list(PTR_REQUIRED) + ["vn-%s-core.md" % fam, "punctuation/%s.md" % slug]
    miss = [n for n in need if ("<PROFILE_ROOT>/shared/" + n) not in text
            and ("<PROFILE_ROOT>/punctuation/" + slug + ".md") not in text]
    if shared_dir is None:
        miss.append("shared/ 目录")
    else:
        for n in PTR_REQUIRED + ("vn-%s-core.md" % fam,):
            p = os.path.join(shared_dir, n)
            if not os.path.isfile(p):
                miss.append("shared/" + n)
                continue
            body = read(p)
            for anchor in SHARED_ANCHORS.get(n, ()):
                if anchor not in body:
                    miss.append("shared/%s 缺锚 %s" % (n, anchor))
        punct = os.path.join(os.path.dirname(shared_dir), "punctuation", slug + ".md")
        if not os.path.isfile(punct):
            miss.append("punctuation/%s.md（实体缺失）" % slug)
        elif "recommended" not in read(punct).lower():
            miss.append("punctuation/%s.md（缺 recommended 标记）" % slug)
    return miss


def check_pointer_set(files, fam, shared_dir):
    bad = 0
    for f in files:
        if not os.path.exists(f):
            print("[MISSING FILE] %s" % os.path.basename(f)); bad += 1; continue
        slug = os.path.basename(f)[len("vn-%s-" % fam):-3]
        miss = pointer_findings(read(f), fam, slug, shared_dir)
        if miss:
            print("[MISSING POINTER] %s :: %s" % (os.path.basename(f), ", ".join(miss))); bad += 1
    if bad == 0 and files:
        print("[OK] %s 指针集 :: %d 份齐全（common/族核心/语域/本语标点模板 + shared 实体）" % (fam, len(files)))
    return bad


def check_group(files, getter, label, mode="exact"):
    """mode=exact 全行一致；mode=prefix 取公共前缀段比较"""
    vals = {}
    bad = 0
    for f in files:
        if not os.path.exists(f):
            print("[MISSING FILE] %s" % os.path.basename(f))
            bad += 1
            continue
        v = getter(read(f))
        vals[os.path.basename(f)] = v
    ref_name = None
    ref = None
    for name, v in vals.items():
        if v is None:
            print("[MISSING] %s :: %s" % (label, name))
            bad += 1
            continue
        if mode == "prefix":
            # 截到公共前缀终点（"保护名单"）再比
            i = v.find("保护名单")
            v = v[: i + 4] if i >= 0 else v
        if ref is None:
            ref, ref_name = v, name
        elif v != ref:
            print("[DRIFT] %s :: %s 与基准 %s 不一致" % (label, name, ref_name))
            # 指出首个差异位置，方便定位
            for k, (a, b) in enumerate(zip(ref, v)):
                if a != b:
                    print("        首个差异@%d: 基准…%s… / 本件…%s…"
                          % (k, ref[max(0, k - 20):k + 20], v[max(0, k - 20):k + 20]))
                    break
            bad += 1
    if bad == 0 and vals:
        print("[OK] %s :: %d 份一致" % (label, len(vals)))
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description="vn-* 子代理公共块一致性闸门")
    ap.add_argument("agents_pos", nargs="?", help=argparse.SUPPRESS)  # 兼容旧的位置参数
    ap.add_argument("--agents", help="子代理档案目录（默认按候选路径探测实际存放处）")
    ap.add_argument("--project", help="项目根；langs 从 <项目根>/game/tl/* 实目录推导")
    ap.add_argument("--tl", help="直接指定 tl 目录（优先于 --project 推导）")
    ap.add_argument("--selftest", action="store_true",
                    help="内置坏样本，证明本闸门能报 DRIFT / 缺失 / 配置不可用")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()

    d, attempted = resolve_agents_dir(a.agents or a.agents_pos)
    if not d:
        print("[FATAL] 未找到实际存放 vn-review-*.md 的 agents 目录，尝试过：")
        for p in attempted:
            print("        %s" % p)
        return 1

    langs, src, findings = resolve_langs(d, a.project, a.tl)
    if langs is None:
        print("RESULT: CONFIG UNUSABLE")
        print("drift_or_missing=%d langs_source=%s langs=0" % (findings, src))
        return 1

    reviews = [os.path.join(d, "vn-review-%s.md" % s) for s in langs]
    # 整夹布局把两族分目录：translate 在同级 ../translate；平铺旧布局则与 review 同目录。
    tdir = d
    if langs and not os.path.isfile(os.path.join(d, "vn-translate-%s.md" % langs[0])):
        sib = os.path.normpath(os.path.join(d, "..", "translate"))
        if os.path.isdir(sib):
            tdir = sib
    translates = [os.path.join(tdir, "vn-translate-%s.md" % s) for s in langs]
    print("[LANGS] source=%s langs=%d %s review=%s translate=%s"
          % (src, len(langs), ",".join(langs), d, tdir))

    total = findings
    if len(langs) < 2:
        print("[INSUFFICIENT] 仅 %d 语可比对，公共块漂移无从判定 -> 不报 ALL GREEN" % len(langs))
        total += 1

    def family_mode(files):
        present = 0
        for f in files:
            if os.path.exists(f):
                try:
                    with io.open(f, encoding="utf-8", errors="replace") as fh:
                        if PTR_MARK in fh.read(8000):
                            present += 1
                except OSError:
                    pass
        return "pointer" if present == len(files) else ("mixed" if present else "inline")

    rmode, tmode = family_mode(reviews), family_mode(translates)
    if rmode == "pointer" or tmode == "pointer":
        print("[MODE] 整夹指针模式：review=%s translate=%s（公共块正文在 shared/，档案只留指针）"
              % (rmode, tmode))
    if rmode == "pointer":
        total += check_pointer_set(reviews, "review", shared_dir_for(d))
    elif rmode == "mixed":
        print("[MIXED] review 目录里指针档与内嵌档并存 -> 不判绿，先统一"); total += 1
    else:
        total += check_group(reviews, lambda t: section(t, "硬性约束（高于一切）"),
                             "review 硬性约束节")
        total += check_group(reviews, lambda t: bullet(t, "- **结构健全检查**"),
                             "review 结构健全检查子弹")
        total += check_group(reviews, lambda t: bullet(t, "- **标点类发现按本族规范呈报**"),
                             "review 标点呈报子弹(公共前缀)", mode="prefix")
    if tmode == "pointer":
        total += check_pointer_set(translates, "translate", shared_dir_for(tdir))
    elif tmode == "mixed":
        print("[MIXED] translate 目录里指针档与内嵌档并存 -> 不判绿，先统一"); total += 1
    else:
        total += check_group(translates, lambda t: bullet(t, "- **机械批与整行替换的安全防线**"),
                             "translate 机械批安全防线子弹")
        total += check_group(translates, lambda t: bullet(t, "- 工作临时文件不散落"),
                             "translate 临时文件红线子弹")

    print("RESULT: %s" % ("ALL GREEN" if total == 0 else "%d 处漂移/缺失" % total))
    print("drift_or_missing=%d langs_source=%s langs=%d" % (total, src, len(langs)))
    return 0 if total == 0 else 1


# ------------------------------------------------------------------ selftest
ST_REVIEW = (
    "# 档案\n\n"
    "## 硬性约束（高于一切）\n\n1. 只读审计，绝不改文件\n\n"
    "## 附\n\n- **结构健全检查**：块级对账必须跑\n"
    "- **标点类发现按本族规范呈报**：保护名单之外不报\n\n"
)
ST_TRANSLATE = (
    "# 档案\n\n- **机械批与整行替换的安全防线**：写后必须回读\n"
    "- 工作临时文件不散落：一律集中在临时目录\n\n"
)


def _write(p, txt):
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)


def _run(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main(argv)
    return rc, buf.getvalue()


def selftest():
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp(prefix="consistency_check_selftest_")
    try:
        ag = os.path.join(tmp, "agents")
        proj = os.path.join(tmp, "proj")
        os.makedirs(ag)
        for stem in ("aa", "bb"):
            _write(os.path.join(ag, "vn-review-%s.md" % stem), ST_REVIEW)
            _write(os.path.join(ag, "vn-translate-%s.md" % stem), ST_TRANSLATE)
        for dd in ("aa_XX", "bb_YY"):
            os.makedirs(os.path.join(proj, "game", "tl", dd))
        argv = ["--agents", ag, "--project", proj]

        rc, out = _run(argv)
        checks = [("game/tl 实目录推导出 2 语且公共块一致 -> rc 0",
                   rc == 0 and "source=project-tl" in out)]

        _write(os.path.join(ag, "vn-review-bb.md"),
               ST_REVIEW.replace("绝不改文件", "可以改文件"))
        rc, out = _run(argv)
        checks.append(("某档案公共块被改动 -> 必须报 DRIFT 且 rc 1",
                       rc == 1 and "DRIFT" in out))

        _write(os.path.join(ag, "vn-review-bb.md"), ST_REVIEW)
        os.remove(os.path.join(ag, "vn-translate-bb.md"))
        rc, out = _run(argv)
        checks.append(("档案文件缺失 -> 计入发现并 rc 1（旧版在此假报 ALL GREEN）",
                       rc == 1 and "MISSING FILE" in out))

        _write(os.path.join(ag, "vn-translate-bb.md"), ST_TRANSLATE)
        os.makedirs(os.path.join(proj, "game", "tl", "cc_ZZ"))
        rc, out = _run(argv)
        checks.append(("tl 有 cc_ZZ 却无 vn-review-cc.md -> 报 NO PROFILE 且 rc 1",
                       rc == 1 and "NO PROFILE" in out))

        os.rmdir(os.path.join(proj, "game", "tl", "cc_ZZ"))
        rc, out = _run(["--agents", ag, "--project", os.path.join(tmp, "ghost")])
        checks.append(("给了 --project 但缺 game/tl -> [FATAL] 拒绝，不得静默 fallback",
                       rc == 1 and "FATAL" in out and "FALLBACK" not in out))

        rc, out = _run(["--agents", os.path.join(tmp, "ghost-agents"), "--project", proj])
        checks.append(("--agents 指向不存在目录 -> rc 1 且打印尝试过的路径",
                       rc == 1 and "ghost-agents" in out))

        rc, out = _run(["--agents", ag])
        checks.append(("不给 --project -> 必须点名 [FALLBACK]（且缺档案仍算发现）",
                       "FALLBACK" in out and rc == 1))

        print("=== consistency_check.py selftest (built-in bad samples) ===")
        bad = 0
        for label, ok in checks:
            print("  [%s] %s" % ("PASS" if ok else "FAIL", label))
            if not ok:
                bad += 1
        print("selftest: %s (%d/%d)"
              % ("ALL PASS -- gate can hit" if bad == 0 else "%d FAILED" % bad,
                 len(checks) - bad, len(checks)))
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
