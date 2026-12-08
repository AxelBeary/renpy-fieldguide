# -*- coding: utf-8 -*-
"""check_anchor_refs.py —— 证据锚点可核对性体检（常驻推送闸第 3 道）

为什么有它：2026-09～10 三批靠会话内临时脚本人工查锚点，每批重做一次；且旧临时体检器
**与被检文档共用同一个数法**（`text.split("\n")` 在文件末尾带换行时恒为真行数＋1），把
`00splines.rpy:5-128`（文件真 127 行）判成 "HIT"——行号越界永远查不出。本脚本把口径写死
为**按行迭代**，并自带灵敏度自检（正向与反向对照都要有）。

本闸守的三条纪律（`docs/CONVENTIONS.md` §七 第 5–8 条）：
  · 一锚一项一路径：并列项只写文件名（无目录段）＝违规，行号会绑错文件
  · 行号口径＝读者翻得到的行数：越过真行数、区间倒挂，都算失实
  · 判「不可核对」要能给出拼不出的事实：所有解析根都拼不出才算 MISSING

用法：
  python scripts/check_anchor_refs.py [--repo <根>] [--selftest]
                                      [--strict-bare] [--show N]

口径与默认值
  扫描集   = 长期资产：从仓库根递归剔除 sandbox/ 与 __pycache__/ 以及 . 开头的分支。
             排除只看相对段：拿绝对路径的祖先段判，仓库一旦被克隆到带这些名字的
             目录下，扫描集会整片归零而闸门仍报绿（假绿，实测踩过）。
  分母断言 = 扫到 0 份 .md 或 0 个锚 ⇒ 判「扫描范围失效」，退出码 2（不报绿）。
  环境断言 = SDK 根与离线文档根缺失 ⇒ 判「环境不满足」，退出码 2，不混进资产失实。
             SDK 根优先读环境变量 RENPY_SDK，其次按候选表探测 renpy.py 是否存在。
  判定对象 = **工作树**（读磁盘），不是待推送提交；故 `fails[]` 每条带文件路径。
  行号口径 = 按行迭代；`a > b`（倒挂）、`b > 真行数`、`a < 1` 均为 SDK_RANGE_BAD。
  锚的识别 = 行内匹配（锚是行内元素；跨行匹配会把正文里未闭合的格式提及当锚，成片误红），
             长度上限 600；`[SDK:` 前若有反斜杠视为格式示例。同一行内写了锚头却没解析出来
             ⇒ `PARSE_MISMATCH`（FAIL）：宁可响，不许静默跳过。

桶（定义同 §七8；前六个是 FAIL 桶）
  SDK_AMBIG 只写文件名且全仓同名 >1 ┊ SDK_STALE_DIR 目录段拼不出但按名找得回（要人定身）
  SDK_RANGE_BAD 行号越界或倒挂 ┊ SDK_MISSING 哪都拼不出 ┊ DOC_MISSING 文档无此页
  PARSE_MISMATCH 写了锚却没被认出来
  通过桶：SDK_OK / DOC_OK / SDK_DIRLEVEL（目录级）/ *_PLACEHDR（制式占位）/ SDK_UNVERIFIABLE

输出契约（`docs/CONVENTIONS.md` 第五节）：结果 JSON 走 stdout，过程日志走 stderr。
退出码：0＝无 FAIL；1＝有 FAIL（阻断推送）；2＝参数或环境错误（含扫描集为空）。
"""
import argparse
import io
import json
import os
import re
import sys

SDK_ROOT_ENV = "RENPY_SDK"          # 环境变量优先
SDK_ROOT_CANDIDATES = (          # 其次按序探测常见安装位置
    os.path.expanduser("~/renpy"), "C:/renpy", "D:/renpy", "E:/renpy",
)


def _resolve_sdk():
    """返回 SDK 根；找不到返回空串（判环境不满足，不猜路径）。"""
    env = os.environ.get(SDK_ROOT_ENV, "").strip()
    cands = ([env] if env else []) + list(SDK_ROOT_CANDIDATES)
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "renpy.py")):
            return c
    return ""


SDK_ROOT = _resolve_sdk()
SDK_ROOTS = tuple(x for x in (SDK_ROOT, os.path.join(SDK_ROOT, "renpy")) if x)
DOC_DIR = os.path.join(SDK_ROOT, "doc") if SDK_ROOT else ""
EXCLUDE_DIRS = {"sandbox", ".git", "__pycache__"}
EXTS = (".py", ".rpy", ".pyi", ".rpym", ".html", ".md", ".txt", ".json")
FAIL_BUCKETS = ("SDK_AMBIG", "SDK_STALE_DIR", "SDK_RANGE_BAD", "SDK_MISSING",
                "DOC_MISSING", "PARSE_MISMATCH")
ANCHOR_MAX = 600
HEADS = ("[SDK:", "[DOC:")

PLACEHOLDER_RE = re.compile(
    u"^(?:路径|页名|页|文件|文件名|游戏|相对.*?路径|\u2026|\\.\\.\\.|xxx|<[^>]+>|\\[)")
PROSE_RE = re.compile(u"^(?:相对|路径|行号|页名|文件)")
# 行内匹配：[^]\n] 保证不跨行
ANCHOR_RE = re.compile(u"(?<!\\\\)\\[(SDK|DOC):([^\\]\\[]{0,%d})\\]" % ANCHOR_MAX)
ANNOT_RE = re.compile(u"\uFF08[^\uFF08\uFF09]*\uFF09")
NUM_RE = re.compile(r"\d+(?:-\d+)?")
# 并列项分隔：；; ＋，以及「、/,/， 后面直到扩展名之间不再含分隔符」
_EXT = u"[^\u3001\uFF0C,;\uFF1B\uFF0B+\\]]*?\\.(?:rpy|py|rpym|pyi)"
SPLIT_RE = re.compile(u"[\uFF1B;\uFF0B]|\u3001(?=" + _EXT + u")|,(?=" + _EXT +
                      u")|\uFF0C(?=" + _EXT + u")|\\+(?=[^+]*[/\\\\])")


def log(msg):
    sys.stderr.write(u"[anchor] %s\n" % msg)


def err_out(message, code=2):
    """参数/环境错误：stdout 仍给 JSON（契约），退出码非 0——绝不静默返回"0 个问题"。"""
    print(json.dumps({"ok": False, "verdict": "error", "error": message},
                     ensure_ascii=False))
    log(u"\u274c %s" % message)
    sys.exit(code)


def line_count(path):
    """按行迭代口径数行（＝读者翻得到的行数）。"""
    try:
        with io.open(path, "rb") as f:
            return sum(1 for _ in f)
    except OSError:
        return -1


def count_anchor_heads(text):
    """数「同一行内写了锚头且该行后面有闭合 ]」的次数。

    为什么不用全文子串数：正文里常有「只盖 `[SDK:` 开头的锁定式」这种**未闭合提及**，
    拿子串数会把它算成锚，与已解析数不等 ⇒ 成片误红（本仓实测踩过一次）。
    """
    n = 0
    for line in text.splitlines():
        for i, ch in enumerate(line):
            if ch != "[":
                continue
            if i and line[i - 1] == "\\":
                continue
            tag = line[i:i + 6]
            if not any(tag.startswith(h) for h in HEADS):
                continue
            if line.find("]", i) < 0:
                continue
            # 锚体里不许出现左方括号（真锚体从不含它）：本行下一个 `[` 早于 `]` 时，
            # 这串是文档里的格式提及，不是锚——锚头计数与 ANCHOR_RE 必须同口径，
            # 否则 PARSE_MISMATCH 会把纪律正文自己判成漏检（实测踩过）。
            k = line.find("[", i + 1)
            if k >= 0 and k < line.find("]", i):
                continue
            n += 1
    return n


class Index(object):
    def __init__(self, roots):
        self.by_name = {}
        self.total = 0
        for root in roots:
            if not os.path.isdir(root):
                continue
            for dp, dn, fn in os.walk(root):
                dn[:] = [d for d in dn if d not in ("cache", "__pycache__", ".git")]
                for f in fn:
                    if f.endswith(EXTS):
                        self.by_name.setdefault(f, []).append(os.path.join(dp, f))
                        self.total += 1

    def hits(self, name):
        return self.by_name.get(name, [])


def parse_targets(body):
    """把一条锚拆成若干 (path, [(a,b)...])；返回 None 表示整条是制式占位。"""
    body = ANNOT_RE.sub(u" ", body).strip()
    out = []
    for part in (p.strip() for p in SPLIT_RE.split(body) if p.strip()):
        m_abs = re.match(r"^([A-Za-z]:[^:]*)", part)
        if m_abs and not m_abs.group(1).rstrip().endswith(":"):
            path = m_abs.group(1).strip().rstrip("\\/")
            tail = part[len(m_abs.group(1)):]
            rest = tail[1:] if tail.startswith(":") else ""
        else:
            head, sep, rest = part.partition(":")
            path = head.strip()
            if not sep:
                rest = ""
        nums = []
        for m in NUM_RE.findall(rest):
            if "-" in m:
                a, b = m.split("-", 1)
                nums.append((int(a), int(b)))
            elif m.isdigit():
                nums.append((int(m), int(m)))
        if path:
            out.append((path, nums))
    return out or None


RANK = ["PARSE_MISMATCH", "SDK_MISSING", "SDK_RANGE_BAD", "SDK_AMBIG",
        "SDK_STALE_DIR", "DOC_MISSING", "SDK_DIRLEVEL", "SDK_UNVERIFIABLE",
        "SDK_PLACEHDR", "DOC_PLACEHDR", "SDK_OK", "DOC_OK"]


def worst(per):
    for b in RANK:
        for got, _det in per:
            if got == b:
                return got, _det
    return per[0]


class Auditor(object):
    def __init__(self, repo):
        self.repo = repo
        self.roots = list(SDK_ROOTS) + [repo]
        self.idx_all = Index(self.roots)

    def _range_or_ok(self, hit, nums):
        n = line_count(hit)
        if nums and n > 0:
            bad = [(a, b) for a, b in nums if b > n or a < 1 or a > b]
            if bad:
                return "SDK_RANGE_BAD", u"%s 行数=%d 越界=%s" % (hit, n, bad)
        return "SDK_OK", hit

    def resolve(self, path, nums):
        rel = path.replace("\\", "/").strip("/")
        if not rel or PLACEHOLDER_RE.match(rel):
            return "SDK_PLACEHDR", rel
        tail = rel.rsplit("/", 1)[-1]
        if rel.endswith("/") or ("." not in tail and not nums):
            if self.is_dir(rel):
                return "SDK_DIRLEVEL", rel
            return "SDK_MISSING", rel + u"（无扩展名，疑为描述性锚）"
        cand = self.try_file(rel)
        if cand:
            return self._range_or_ok(sorted(set(cand))[0], nums)
        name = tail
        if "/" not in rel:
            hits = self.idx_all.hits(name)
            if len(hits) == 1:
                got, det = self._range_or_ok(hits[0], nums)
                return got, det + u"（裸名唯一命中）"
            if len(hits) > 1:
                return "SDK_AMBIG", u"%s 同名命中 %d 处" % (name, len(hits))
        if "." in name:
            # 目录段写错、文件实在别处的情形：按裸名在全解析根里找候选。
            pool = self.idx_all.hits(name)
            if pool:
                if nums:
                    hi = max(b for _, b in nums)
                    pool = [p for p in pool if line_count(p) >= hi] or pool
                return "SDK_STALE_DIR", u"候选 %d 个：%s" % (
                    len(pool), u" | ".join(pool[:3]))
        return "SDK_MISSING", rel

    def is_dir(self, rel):
        trials = [os.path.join(r, rel) for r in self.roots]
        return any(os.path.isdir(t) for t in trials)

    def try_file(self, rel):
        if re.match(r"^[A-Za-z]:", rel):
            p = rel.replace("/", os.sep)
            return [p] if os.path.isfile(p) else []
        cand = [os.path.join(r, rel.replace("/", os.sep)) for r in self.roots]
        cand = [c for c in cand if os.path.isfile(c)]
        if cand:
            return cand
        # 首段 renpy/ 有时指 SDK 安装目录本身（如 renpy/launcher/... 实为 <SDK>/launcher/...）
        if SDK_ROOT and rel.startswith("renpy/"):
            p = os.path.join(SDK_ROOT, rel[len("renpy/"):].replace("/", os.sep))
            if os.path.isfile(p):
                return [p]
        return []
    def resolve_doc(self, body):
        results = []
        pages = [x.strip() for x in re.split(u"[\u3001,\uFF0C;\uFF1B+\uFF0B]",
                                             ANNOT_RE.sub(u" ", body)) if x.strip()]
        if not pages:
            return "DOC_PLACEHDR", body
        for pg in pages:
            pg = re.sub(r"\s+\d.*$", "", pg).strip().replace(".html", "").strip()
            if not pg or PLACEHOLDER_RE.match(pg):
                results.append(("DOC_PLACEHDR", pg))
                continue
            p = os.path.join(DOC_DIR, pg + ".html")
            results.append(("DOC_OK", p) if os.path.isfile(p) else ("DOC_MISSING", pg))
        for want in ("DOC_MISSING", "DOC_PLACEHDR", "DOC_OK"):
            for got, det in results:
                if got == want:
                    return got, det
        return results[0] if results else ("DOC_PLACEHDR", body)


def iter_md(repo):
    """逐份交回长期资产 .md：排除只看**仓根之下**的相对目录段。"""
    base = os.path.abspath(repo)
    for dp, dn, fn in os.walk(base):
        rel = os.path.relpath(os.path.abspath(dp), base).replace("\\", "/")
        segs = [] if rel == "." else rel.split("/")
        if any(s in EXCLUDE_DIRS or (s.startswith(".") and s) for s in segs):
            dn[:] = []
            continue
        dn[:] = [d for d in dn if not d.startswith(".")]
        for f in sorted(fn):
            if f.endswith(".md"):
                yield os.path.join(dp, f)


def audit(repo, strict_bare=False):
    a = Auditor(repo)
    rows = []
    nfiles = 0
    for fp in iter_md(repo):
        nfiles += 1
        relf = os.path.relpath(fp, repo).replace("\\", "/")
        text = io.open(fp, encoding="utf-8", errors="replace").read()
        heads = count_anchor_heads(text)
        pairs = ANCHOR_RE.findall(text)
        if heads != len(pairs):
            rows.append({"file": relf, "kind": "BOTH",
                         "anchor": u"行内锚头 %d 个、可解析 %d 个" % (heads, len(pairs)),
                         "bucket": "PARSE_MISMATCH",
                         "detail": u"要么拆短/补齐锚，要么放宽上限；不许静默跳过"})
        for kind, body in pairs:
            if kind == "SDK" and PROSE_RE.match(body.strip()):
                rows.append({"file": relf, "kind": kind, "anchor": body,
                             "bucket": "SDK_PLACEHDR", "detail": body})
                continue
            subs = parse_targets(body)
            if subs is None:
                bucket, detail = (("SDK_PLACEHDR", body) if kind == "SDK"
                                  else ("DOC_PLACEHDR", body))
            elif kind == "DOC":
                bucket, detail = a.resolve_doc(body)
            else:
                per = [a.resolve(p, n) for p, n in subs]
                bucket, detail = worst(per)
                if strict_bare and bucket == "SDK_OK":
                    bare = [p for p, _ in subs if "/" not in p.replace("\\", "/").strip("/")]
                    if bare:
                        bucket, detail = "SDK_AMBIG", u"严格口径：裸名 %s" % u",".join(bare)
            rows.append({"file": relf, "kind": kind, "anchor": body,
                         "bucket": bucket, "detail": str(detail)[:220]})
    return nfiles, rows, a


# ── 灵敏度自检：正向与反向都要有，否则"全绿"既可能没坏件也可能它看不见坏件 ──────
SELFTEST = [
    (u"SDK", u"renpy/translation/__init__.py:548-566", "SDK_OK"),
    (u"SDK", u"renpy/config.py:1562", "SDK_OK"),
    (u"SDK", u"renpy/common/00start.rpy:119/153/185/217", "SDK_OK"),
    (u"SDK", u"renpy/text/font.py:363\u3001645", "SDK_OK"),
    (u"SDK", u"renpy/substitutions.py:282-283 + renpy/character.py:1442", "SDK_OK"),
    (u"SDK", u"renpy/test/testsettings.py:65/68", "SDK_OK"),
    (u"SDK", u"renpy/launcher/game/front_page.rpy:176-190", "SDK_OK"),
    (u"SDK", u"renpy/exports/menuexports.py:327", "SDK_OK"),
    (u"SDK", u"renpy/this_name_does_not_exist.py:10", "SDK_MISSING"),
    (u"SDK", u"renpy/test/menuexports.py:327", "SDK_STALE_DIR"),
    (u"SDK", u"screens.rpy:10-20", "SDK_AMBIG"),
    (u"SDK", u"renpy/config.py:99999999", "SDK_RANGE_BAD"),
    (u"SDK", u"renpy/common/00splines.rpy:5-128", "SDK_RANGE_BAD"),
    (u"SDK", u"renpy/config.py:900-100", "SDK_RANGE_BAD"),
    (u"SDK", u"renpy/config.py:1562\u3001renpy/nope_here.py:7", "SDK_MISSING"),
    (u"SDK", u"renpy/exports/", "SDK_DIRLEVEL"),
    (u"SDK", u"\u8def\u5f84:\u884c\u53f7", "SDK_PLACEHDR"),
    (u"DOC", u"translation", "DOC_OK"),
    (u"DOC", u"screens.html, screen_actions.html", "DOC_OK"),
    (u"DOC", u"definitely_not_a_page", "DOC_MISSING"),
    (u"DOC", u"\u9875\u540d", "DOC_PLACEHDR"),
]


def selftest(repo):
    a = Auditor(repo)
    cases = list(SELFTEST)
    if SDK_ROOT:   # 绝对路径锚按本机 SDK 根现拼，别把某台机器的盘符写死进夹具
        cases.append((u"SDK", os.path.join(SDK_ROOT, "tutorial", "game", "testcases.rpy"),
                      "SDK_OK"))
    bad, skipped = [], 0
    for kind, body, want in cases:
        got = [a.resolve(p, n)[0] if kind == "SDK" else a.resolve_doc(p)[0]
               for p, n in (parse_targets(body) or [(body, [])])]
        bucket = next((w for w in RANK if w in got), None)
        ok = bucket == want
        if not ok:
            bad.append({"anchor": body, "want": want, "got": bucket})
        log(u"  [%s] %-46s 期望 %-14s 实得 %s"
            % ("PASS" if ok else "FAIL", body[:46], want, bucket))
    selftest.total = len(cases)
    return bad, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..")))
    ap.add_argument("--json", action="store_true", help=u"（默认即 JSON）兼容旧调用")
    ap.add_argument("--selftest", action="store_true", help=u"只跑灵敏度自检")
    ap.add_argument("--strict-bare", dest="strict_bare", action="store_true",
                    help=u"更严口径：裸名即使全仓唯一也计 AMBIG（整改清单，默认不拦）")
    ap.add_argument("--show", type=int, default=40, help=u"JSON 里最多列几条 FAIL")
    args = ap.parse_args()

    missing = [r for r in (SDK_ROOTS[0], DOC_DIR) if not os.path.isdir(r)]
    if missing and not args.selftest:
        err_out(u"解析根缺失：%s —— 先跑 scripts\\check-env.ps1。缺这两个根时本闸无法核对，"
                u"既不算资产通过也不算资产失实" % u", ".join(missing))
    if not os.path.isdir(args.repo):
        err_out(u"仓库根不存在：%s" % args.repo)

    if args.selftest:
        bad, skipped = selftest(args.repo)
        print(json.dumps({"ok": not bad, "selftest_total": selftest.total,
                          "selftest_fail": len(bad), "selftest_skipped": skipped,
                          "cases": bad}, ensure_ascii=False))
        sys.exit(1 if bad else 0)

    nfiles, rows, a = audit(args.repo, args.strict_bare)
    if nfiles == 0 or not rows:
        err_out(u"扫描范围失效：%d 份 .md / %d 个锚——口径或仓库路径不对，绝不给绿灯"
                % (nfiles, len(rows)))
    counts = {}
    for r in rows:
        counts[r["bucket"]] = counts.get(r["bucket"], 0) + 1
    fails = [r for r in rows if r["bucket"] in FAIL_BUCKETS]
    print(json.dumps({
        "ok": not fails,
        "verdict": "pass" if not fails else "fail",
        "scope": {"repo": os.path.abspath(args.repo),
                  "excluded_under_repo": sorted(EXCLUDE_DIRS) + [u".开头目录"],
                  "strict_bare": args.strict_bare, "target": u"工作树（非待推送提交）",
                  "index_files": a.idx_all.total},
        "files": nfiles, "anchors": len(rows), "counts": counts,
        "fail_lines": len(fails), "fail_buckets": list(FAIL_BUCKETS),
        "selftest_total": len(SELFTEST) + (1 if SDK_ROOT else 0), "line_count_rule": "iter",
        "fails": fails[:max(args.show, 1)],
    }, ensure_ascii=False, indent=1))
    log(u"扫描 %d 份 .md，锚点 %d 个；FAIL %d 条；桶：%s"
        % (nfiles, len(rows), len(fails),
           u", ".join("%s=%d" % (k, v) for k, v in sorted(counts.items()))))
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main()
