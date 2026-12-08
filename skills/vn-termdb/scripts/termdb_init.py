#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
termdb_init.py —— YAML 术语库建库 / 结构自检 / 检索（vn-termdb 技能）

用法：
  python termdb_init.py init <termdb.yaml>        建库骨架（已存在则不覆盖）
  python termdb_init.py check <termdb.yaml|目录>  结构自检，有问题退出码 1
  python termdb_init.py find <termdb.yaml|目录> <查询词>
  python termdb_init.py selftest           坏样本自检：每条结构纪律都必须报错
                                                  按编号/原文/任意语言词形检索

支持单文件或目录（目录下读 termdb.yaml + termdb-*.yaml，见 schema 膨胀阈值）。
"""

import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile

STATUSES = {"redline", "locked", "pending", "deprecated"}
TYPES = {"character", "mech", "voice", "speaker", "world", "org",
         "ui", "player", "method", "whitelist"}

SKELETON = u"""# ============================================================
# 术语库 termdb.yaml —— 本项目术语唯一事实源
# 字段语义见技能文档 schema.md；拍板一条＝改一条 + log 追加一行。
# status: redline＝机关红线禁互改 / locked＝已拍板 / pending＝未拍板 / deprecated＝已废止
# ============================================================

# 示例条目（建库后请删除）：
# - id: example-char
#   zh: 示例角色
#   type: character
#   status: pending
#   forms:
#     en: [ExampleName]
#   log:
#     - 2026-01-01 建库
"""


def load_yaml(path):
    import yaml
    with io.open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_allowed_dups(path):
    """从文件头部注释块解析 allowed_duplicates 豁免登记。"""
    import yaml
    buf, in_block = [], False
    with io.open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if s.startswith("# allowed_duplicates:"):
                in_block = True
                buf.append(s[2:])
                continue
            if in_block:
                if s.startswith("#   -") or s.startswith("#     "):
                    buf.append(s[1:])
                    continue
                break
    if not buf:
        return []
    data = yaml.safe_load(u"\n".join(buf))
    dups = data.get("allowed_duplicates") if isinstance(data, dict) else None
    allowed = set()
    for d in dups or []:
        if d.get("lang") and d.get("text") and d.get("ids") and d.get("note"):
            allowed.add((d["lang"], d["text"], tuple(sorted(d["ids"]))))
        else:
            print(u"[warn] allowed_duplicates 登记不完整（需 lang/text/ids/note）：%r" % d)
    return list(allowed)


def _termdb_top_entries(data, where):
    """术语库顶层形态的唯一读侧口径，与 punct_guard.py / gen_whitelist.py 的
    resolve_db 逐字同判（R8 消"校验器安慰"：同一份骨架文件，check 与 scan 必须同向，
    不许一边绿一边红）：
      · list  -> 条目列表（有术语的正常库，schema.md L3"顶层为条目列表"的拍板形）
      · None  -> 注释-only / 空文件的**合法空骨架**，按 0 条处理（termdb_init `init`
                    产物即此态：整份只有 # 注释，safe_load 返回 None，不是缺字段）
      · 其它   -> dict / 标量等结构事故：点名报错——空库请留注释骨架或写 []，勿用映射
    返回条目列表；非法顶层形态 sys.exit（rc=1，与读侧两支同方向）。
    """
    if isinstance(data, list):
        return data
    if data is None:
        return []
    sys.exit(u"术语库格式异常：%s 顶层应为条目列表（读到 %s；空库请留注释骨架或写 []，勿用映射）"
             % (where, type(data).__name__))


def resolve_db(db_path):
    """返回 [(文件名, 条目列表, 路径)]；支持单文件或目录。顶层形态三态见
    _termdb_top_entries，文件分支与目录分支一律同判（以前目录把非列表静默当空、
    文件把注释-only 判红，正是步 2 绿、步 7 红的根因）。"""
    parts = []
    if os.path.isdir(db_path):
        names = sorted(n for n in os.listdir(db_path)
                       if (n == "termdb.yaml" or n.startswith("termdb-"))
                       and n.endswith(".yaml"))
        if not names:
            sys.exit(u"目录里没有 termdb.yaml / termdb-*.yaml：%s" % db_path)
        for n in names:
            p = os.path.join(db_path, n)
            parts.append((n, _termdb_top_entries(load_yaml(p), n), p))
    else:
        if not os.path.isfile(db_path):
            sys.exit(u"术语库不存在：%s" % db_path)
        base = os.path.basename(db_path)
        parts.append((base, _termdb_top_entries(load_yaml(db_path), base), db_path))
    return parts


def langs_of(entries):
    out = set()
    for e in entries:
        out.update((e.get("forms") or {}).keys())
        out.update((e.get("inflections") or {}).keys())
    return sorted(out)


def check(parts):
    errs, warns = [], []
    seen_ids, seen_forms = {}, {}
    allowed = set()
    for fname, entries, fpath in parts:
        for a in load_allowed_dups(fpath):
            allowed.add(a)
        for idx, e in enumerate(entries):
            where = u"%s#%d(%s)" % (fname, idx, e.get("id", u"?"))
            for k in ("id", "zh", "type", "status", "forms"):
                if k not in e:
                    errs.append(u"%s 缺必填字段 %s" % (where, k))
            eid = e.get("id")
            if eid:
                if not re.match(r"^[a-z0-9][a-z0-9\-]*$", str(eid)):
                    warns.append(u"%s id 建议用小写 kebab-case" % where)
                if eid in seen_ids:
                    errs.append(u"id 重复：%s（另见 %s）" % (where, seen_ids[eid]))
                seen_ids[eid] = where
            if e.get("status") == "redline" and not (e.get("origin") or e.get("note")):
                warns.append(u"%s \u673a\u5173\u7c7b\u6761\u76ee\u672a\u6807\u6ce8\u6e90\u5934\u4fa7\uff08\u539f\u6587\u81ea\u751f/\u8bd1\u672c\u81ea\u521b\uff09\uff0c\u5efa\u8bae\u8865 origin \u5b57\u6bb5\u6216 note \u8bf4\u660e" % where)
            if e.get("type") not in TYPES:
                errs.append(u"%s type 非法：%r" % (where, e.get("type")))
            if e.get("status") not in STATUSES:
                errs.append(u"%s status 非法：%r" % (where, e.get("status")))
            # M5: deprecated entries are exempt from form dedup check
            # (they are expected to overlap with their active replacements)
            if e.get("status") == "deprecated":
                continue
            forms = e.get("forms") or {}
            if not isinstance(forms, dict):
                errs.append(u"%s forms 应为映射" % where)
                continue
            for lang, fs in forms.items():
                if not isinstance(fs, list):
                    errs.append(u"%s forms.%s 应为列表" % (where, lang))
                    continue
                if len(fs) > 1:
                    for f in fs:
                        if isinstance(f, dict) and not f.get("scope"):
                            errs.append(u"%s forms.%s 多变体缺 scope：%r"
                                        % (where, lang, f.get("text")))
                for f in fs:
                    t = f["text"] if isinstance(f, dict) else f
                    if not t:
                        errs.append(u"%s forms.%s 有空词形" % (where, lang))
                        continue
                    key = (lang, t)
                    if key in seen_forms and seen_forms[key][0] != eid:
                        pair = tuple(sorted([seen_forms[key][0], eid]))
                        if (lang, t, pair) in allowed:
                            pass  # 已登记豁免的历史事实同形
                        else:
                            errs.append(u"同语同形跨条目：%s/%s 同时出现在 %s 与 %s"
                                        % (lang, t, seen_forms[key][1], where))
                    seen_forms.setdefault(key, (eid, where))
            for lang, fs in (e.get("inflections") or {}).items():
                if not isinstance(fs, list):
                    errs.append(u"%s inflections.%s 应为列表" % (where, lang))
            for b in e.get("bad_forms") or []:
                if not b.get("lang") or not b.get("text"):
                    errs.append(u"%s bad_forms 项缺 lang/text：%r" % (where, b))
                    continue
                if b["lang"] not in forms:
                    warns.append(u"%s bad_forms.%s 该语言无正字词形" % (where, b["lang"]))
                else:
                    legit = [f["text"] if isinstance(f, dict) else f
                             for f in forms[b["lang"]]]
                    for lt in legit:
                        if b["text"] != lt and b["text"] in lt:
                            errs.append(u"%s bad_form %r 是合法词形 %r 的子串，"
                                        u"子串扫描会误伤（改用词边界或改录法）"
                                        % (where, b["text"], lt))
    for w in warns:
        print(u"[warn] " + w)
    for e2 in errs:
        print(u"[err]  " + e2)
    if errs:
        print(u"自检失败：%d 错误 / %d 警告" % (len(errs), len(warns)))
        return 1
    alln = sum(len(es) for _, es, _ in parts)
    if alln == 0:
        # R9（CI-终版认证I H-I3）：空骨架（顶层 None／空文件）以前在这里照打
        # "自检通过：0 条"，与"全部条目干净"同一个句式，于是 0 条也能宣布已验证。
        # rc 语义不动（结构确实无事故 -> 0），只把话说清楚，并留 [EMPTY-DB] 机读标签。
        print(u"[EMPTY-DB] 术语库 0 条（顶层为注释骨架／空文件）＝未录入，非已通过校验")
        print(u"  本档 rc=0 只代表\"没读到结构事故\"，不代表\"术语已拍板\"；"
              u"结构层面没有事故可报（警告 %d 条）就是全部事实。" % len(warns))
        print(u"  若项目 game/tl 下已有译文而库是 0 条，这是事故形态，不是绿。")
        print(u"  下一步：把拍板条目写进库（拍板一条＝改一条 + log 追加一行），"
              u"或确认本项目确实无术语库。")
        return 0
    print(u"自检通过：%d 条，语言 %s（%d 警告）"
          % (alln, u",".join(langs_of([e for _, es, _ in parts for e in es])), len(warns)))
    return 0


def find(parts, query):
    q = query.strip().lower()
    hits = []
    for fname, entries, _ in parts:
        for e in entries:
            hay = [str(e.get("id", "")), str(e.get("zh", "")), str(e.get("note", ""))]
            for fs in list((e.get("forms") or {}).values()) + \
                    list((e.get("inflections") or {}).values()):
                for f in fs:
                    hay.append(f["text"] if isinstance(f, dict) else str(f))
            if any(q in h.lower() for h in hay if h):
                hits.append((fname, e))
    if not hits:
        print(u"未命中：%s" % query)
        return 1
    for fname, e in hits:
        print(u"[%s] %s  %s  (%s/%s)" % (fname, e.get("id"), e.get("zh"),
                                         e.get("type"), e.get("status")))
        for lang, fs in (e.get("forms") or {}).items():
            texts = [f["text"] if isinstance(f, dict) else f for f in fs]
            print(u"    %s: %s" % (lang, u" / ".join(texts)))
        for b in e.get("bad_forms") or []:
            print(u"    bad(%s): %s" % (b.get("lang"), b.get("text")))
    return 0


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "selftest":
        return selftest()
    if len(sys.argv) < 3 or sys.argv[1] not in ("init", "check", "find"):
        print(__doc__)
        return 2
    cmd, target = sys.argv[1], sys.argv[2]
    if cmd == "init":
        if os.path.exists(target):
            print(u"已存在，不覆盖：%s" % target)
            return 0
        d = os.path.dirname(os.path.abspath(target))
        if d and not os.path.isdir(d):
            os.makedirs(d)
        with io.open(target, "w", encoding="utf-8") as f:
            f.write(SKELETON)
        print(u"已建库骨架：%s" % target)
        return 0
    parts = resolve_db(target)
    if cmd == "check":
        return check(parts)
    if cmd == "find":
        if len(sys.argv) < 4:
            print(u"find 需要查询词")
            return 2
        return find(parts, u" ".join(sys.argv[3:]))


def selftest():
    """坏样本必须真能红：每条结构纪律都要有一个"喂进去必须报错"的夹具，
    同时还要一个合规库证明它**不许多报**（一律报错与一律放行同样不可信）。"""
    try:
        import yaml  # noqa: F401
    except ImportError:
        print(u"[MISSING] 无 PyYAML：termdb_init selftest 跑不了（缺依赖就不下结论）")
        return 2
    bad = 0

    def check_(name, cond, note=""):
        nonlocal bad
        print("  [%s] %-26s %s" % ("PASS" if cond else "FAIL", name, note[:96]))
        if not cond:
            bad += 1

    GOOD = (u"- id: aria\n"
            u"  zh: 艾丽娅\n"
            u"  type: character\n"
            u"  status: locked\n"
            u"  forms:\n"
            u"    en:\n"
            u"      - text: Aria\n"
            u"  log:\n"
            u"    - 2026-01-01 \u5efa\u5e93\n")
    DUPFORM = (u"- id: t1\n  zh: \u5854\n  type: world\n  status: locked\n"
               u"  forms:\n    en:\n      - text: Tower\n"
               u"- id: t2\n  zh: \u5854\u697c\n  type: world\n  status: locked\n"
               u"  forms:\n    en:\n      - text: Tower\n")
    EXEMPT = (u"# allowed_duplicates:\n"
              u"#   - lang: en\n"
              u"#     text: Tower\n"
              u"#     ids: [t1, t2]\n"
              u"#     note: \u5df2\u767b\u8bb0\u8c41\u514d\u7684\u540c\u5f62\n")

    def run_check(text, prefix=u""):
        tmp = tempfile.mkdtemp(prefix="tdb_selftest_")
        path = os.path.join(tmp, "termdb.yaml")
        io.open(path, "w", encoding="utf-8").write(prefix + text)
        buf = io.StringIO()
        saved = sys.stdout
        try:
            sys.stdout = buf
            rc = check(resolve_db(path))
        finally:
            sys.stdout = saved
            shutil.rmtree(tmp, ignore_errors=True)
        return rc, buf.getvalue()

    def run_check_at(target):
        u"""直接对 target（文件或目录）跑 check() 并把 stdout 收进来。
        R9 要断言"0 条"那句话的措辞，文件档与目录档都必须能看。"""
        buf = io.StringIO()
        saved = sys.stdout
        try:
            sys.stdout = buf
            rc = check(resolve_db(target))
        finally:
            sys.stdout = saved
        return rc, buf.getvalue()

    def cli(*a):
        p = subprocess.run([sys.executable, os.path.abspath(__file__)] + list(a),
                           shell=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return p.returncode, p.stdout.decode("utf-8", "replace")

    cases = [
        ("missing_field", GOOD.replace(u"  zh: 艾丽娅\n", u""), u"缺必填字段"),
        ("dup_id", GOOD + GOOD, u"id 重复"),
        ("bad_type", GOOD.replace(u"type: character", u"type: chars"), u"type 非法"),
        ("bad_status", GOOD.replace(u"status: locked", u"status: decided"), u"status 非法"),
        ("multi_form_no_scope",
         u"- id: duo\n  zh: x\n  type: world\n  status: locked\n"
         u"  forms:\n    en:\n      - text: A\n      - text: B\n", u"多变体缺 scope"),
        ("same_form_cross_entry", DUPFORM, u"同语同形跨条目"),
        ("empty_form", GOOD.replace(u"- text: Aria", u"- text:"), u"有空词形"),
        ("badform_is_substr",
         GOOD + u"  bad_forms:\n    - lang: en\n      text: Ari\n", u"子串"),
    ]
    for name, text, keyword in cases:
        rc, out = run_check(text)
        check_(name, rc == 1 and any(keyword in l for l in out.split("\n")), "rc=%s" % rc)
    rc, out = run_check(GOOD)
    check_("clean_lib_no_false_alarm", rc == 0, "rc=%s" % rc)
    rc, out = run_check(DUPFORM, prefix=EXEMPT)
    check_("allowed_duplicates_exemption_works", rc == 0, "rc=%s" % rc)
    rc, out = cli("check", os.path.join(tempfile.gettempdir(), "termdb_no_such.yaml"))
    check_("cli_missing_db_named", rc != 0 and u"术语库不存在" in out, "rc=%s" % rc)
    tmp = tempfile.mkdtemp(prefix="tdb_init_")
    try:
        path = os.path.join(tmp, "termdb.yaml")
        io.open(path, "w", encoding="utf-8").write(GOOD)
        keep = hashlib.sha256(open(path, "rb").read()).hexdigest()
        rc, out = cli("init", path)
        check_("init_idempotent_no_overwrite",
               u"已存在，不覆盖" in out
               and keep == hashlib.sha256(open(path, "rb").read()).hexdigest(), "rc=%s" % rc)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # R8（2026-10-08 步七阻断闭合）：顶层形态跨工具一致性。造"另一种顶层形态"文件
    # （注释-only 空骨架=None，以及映射 dict），本 check 与 punct_guard 读侧对同一份文件
    # 必须同向。假对照：dict 若被任一支静默转绿，这条立刻翻红，证明断言不空转。
    # --- R9（CI-终版认证I H-I3）：0 条说"未录入"，两档同色，事故不转绿 ---
    rc, out = run_check(u"# 空骨架：注释 only，无条目\n")
    check_("r9_empty_skeleton_says_not_recorded",
           rc == 0 and u"[EMPTY-DB]" in out and u"未录入" in out
           and u"自检通过" not in out, "rc=%s" % rc)
    _r9d = tempfile.mkdtemp(prefix="tdb_r9dir_")
    try:
        io.open(os.path.join(_r9d, "termdb.yaml"), "w", encoding="utf-8",
                newline="\n").write(u"# 空骨架：注释 only，无条目\n")
        _rc_d, _out_d = run_check_at(_r9d)
        check_("r9_empty_skeleton_dir_mode_same_words",
               _rc_d == 0 and u"[EMPTY-DB]" in _out_d and u"自检通过" not in _out_d,
               "rc=%s" % _rc_d)
        _r9g = os.path.join(_r9d, "good.yaml")
        io.open(_r9g, "w", encoding="utf-8", newline="\n").write(GOOD)
        _rc_f, _out_f = run_check_at(_r9g)
        check_("r9_filled_lib_still_says_pass__neg_control",
               _rc_f == 0 and u"自检通过：1 条" in _out_f and u"[EMPTY-DB]" not in _out_f,
               "rc=%s" % _rc_f)
        _r9x = os.path.join(_r9d, "dict.yaml")
        io.open(_r9x, "w", encoding="utf-8", newline="\n").write(u"foo: bar\n")
        # 结构事故档在 resolve_db 里就 sys.exit(1)：进程内捕获会把异常抛到 selftest
        # 外面（整轮 16 行就断了），所以这一条走 cli —— 子进程隔离，判据不变。
        _rc_x, _out_x = cli("check", _r9x)
        check_("r9_dict_accident_still_red_no_empty_label__neg_control",
               _rc_x != 0 and u"[EMPTY-DB]" not in _out_x, "rc=%s" % _rc_x)
    finally:
        shutil.rmtree(_r9d, ignore_errors=True)

    _pg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "punct_guard.py")
    if os.path.isfile(_pg):
        def _pg_scan(_p):
            _r = subprocess.run([sys.executable, _pg, "scan", "--db", _p,
                                 "--langs", "all", "--layer", "termdb"],
                                shell=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            return _r.returncode
        _xt = tempfile.mkdtemp(prefix="tdb_xconsist_")
        try:
            _xe = os.path.join(_xt, "termdb.yaml")
            io.open(_xe, "w", encoding="utf-8").write(u"# 空骨架：注释 only，无条目\n")
            _xd = os.path.join(_xt, "termdb_dict.yaml")
            io.open(_xd, "w", encoding="utf-8").write(u"foo: bar\n")
            _ti_e = cli("check", _xe)[0]
            _pg_e = _pg_scan(_xe)
            check_("xconsist_empty_skeleton_both_green",
                   _ti_e == 0 and _pg_e == 0,
                   "termdb_init=%s punct_guard=%s（步2 绿、步7 红的安慰已消）" % (_ti_e, _pg_e))
            _ti_d = cli("check", _xd)[0]
            _pg_d = _pg_scan(_xd)
            check_("xconsist_dict_both_red__neg_control",
                   _ti_d != 0 and _pg_d != 0,
                   "termdb_init=%s punct_guard=%s（任一静默放行映射即翻红）" % (_ti_d, _pg_d))
        finally:
            shutil.rmtree(_xt, ignore_errors=True)
    else:
        print(u"[warn] 未找到 punct_guard.py（%s）：跨工具一致性断言跳过" % _pg)
    print("selftest: %s" % ("ALL PASS -- 结构自检可信" if bad == 0 else "%d FAILED" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
