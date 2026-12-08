# -*- coding: utf-8 -*-
"""safewrite.py — 写入面护栏三件套（写前备份 + 原子写 + 写后回读比对）+ append-only 审计行。

这是 renpy-vn-translation 技能里「唯一不可逆环节」——直改译文文件——的安全写入层。
apply.py 的落盘、以及任何批量改写译文/符号的脚本（例如符号扫描修复脚本），都应复用
本模块，走同一口径：备份 → 写 → 回读比对 → 失败回滚 → 记审计行。

跨项目可复用（约束一）
----------------------
- 本模块不含任何硬编码项目绝对路径；模块自身位置用 __file__ 推导。
- 目标文件路径、备份目录、审计文件一律经函数参数或环境变量传入，并给合理默认：
    * 备份目录  RVT_BACKUP_DIR   默认：从目标文件向上找含 AGENTS 子目录的工程根，
                                 落 <root>/AGENTS/artifacts/_safewrite_backup/
    * 审计文件  RVT_AUDIT_FILE   默认：<root>/AGENTS/artifacts/_safewrite_audit.jsonl
  绝不落 game/、绝不落工程根本身（双禁区）。既没有参数/env、又推导不出工程根时，
  拒绝改写既有文件（宁可报错，也不在无备份下动原件）。

【统一命名口径】上述 `_safewrite_backup/` 与 `_safewrite_audit.jsonl` 是所有写入类
  工具（本技能 apply.py、vn-termdb 的 punct_guard.py 等）共用的**唯一默认落点与命名**：
  跨项目通用、不写死任何批次名。各工具**不再各自另设备份目录**（历史上的
  `.punct_guard_backup/` 与 per-batch `backup/` 两套并存口径已统一到此一处）；
  需要与默认落点隔离时，一律用 `--backup/--audit` 参数或 `RVT_BACKUP_DIR/RVT_AUDIT_FILE`
  环境变量显式覆盖，绝不新起第二套默认命名。

M6 三件套（只读审核表批 2）
--------------------------
1. 写前备份 keep-N：改任何既有目标文件前先备份，滚动保留最近 N 份（默认 5，keep=0 无限）。
   只删本模块自己造的 *.bak，绝不碰备份目录里的其他文件。
2. 原子写：临时文件 + os.replace 落盘；临时文件与目标同目录（os.replace 要求），
   用 try/finally 确保任何异常路径都清理。
3. 写后回读比对：写完立刻回读，比对字节数、行尾形态、BOM、整文件 sha256；
   任一不一致即判失败并从备份回滚。
4. append-only 审计行：每次写入追加一行 JSON（时间、目标、改动条数、备份路径、校验结果、状态）。

M7 配对拒收（写进本 docstring，避免以后有人再提）
-----------------------------------------------
拒收 AiNiee 系 cache_io.py 的 fcntl 文件锁（advisory lock，基于 fcntl.flock）。
理由：本工具链唯一运行平台是 Windows，而 fcntl 是 POSIX 专属模块，在 Windows 上
`import fcntl` 直接 ImportError；AiNiee 的实现遇 ImportError 即静默 yield（退化为 no-op
空操作），是一个永远失效的装饰品——比没有更危险，因为它给人「已加锁」的错觉。
⛔ 本模块及本技能任何脚本一律不得引入 fcntl。写入安全由「原子写（os.replace）+ 写前备份
+ 回读比对回滚」保证，不依赖任何文件锁。

临时文件取舍（原子写的已知代价，须向用户交代清楚）
------------------------------------------------
os.replace 要求临时文件与目标同目录，因此原子写会在目标目录瞬时出现一个毫秒级的临时文件，
用 try/finally 确保任何异常路径都清理它。若调用方不接受这个瞬时临时文件，用 --no-tmp 退路：
走「备份 → 直写 → 校验失败回滚」，同样有备份与回读比对兜底，只是失去「中途崩溃不留半截文件」
这一层原子保证。

BOM / CRLF 保真（我方相对 MTool 的优点，硬验收点）
-------------------------------------------------
encode_norm(text, bom, crlf) 按目标形态编码：LF 文件不会被写成 CRLF，带 BOM 文件不会丢 BOM。
MTool 会静默把行尾重写成 CRLF——这是我方明文反面纪律，本模块的写后回读比对正是为守住它。

M8 行尾验收反自证（2026-09-29 修复；事故：2026-09-16 日文批次整文件行尾坏但验收报通过）
----------------------------------------------------------------------------
- encode_norm 不再依赖「调用方已归一 \\n」前提：入口自己先把 \\r\\n 与孤立 \\r 全部归一为
  \\n 再按目标形态编码，输出后断言零孤 \\r——「前提」改成「函数自己保证」。
- safe_write 对任意 bytes data 加写前卫生门：检出孤立 \\r（含 \\r\\r\\n 这类脏串）即拒写，
  不备份不动盘；正常文件只有 CRLF/LF 两族，孤 \\r 出现即实锤脏，无需猜原意图。
- 写后回读比对不得由同一个 encode_norm 产出的期望值自证：新增两条绝对硬判——
  ①期望与磁盘任一含孤 \\r 即 FAIL；②期望与磁盘行尾必须各自单族（crlf 与 lf 不并存）
  且族别一致。sha256/字节数照旧。
- --selftest 覆盖 CRLF-only、BOM-only、脏输入（\\r\\r\\n 拒收）、金丝雀注入坏（先证能
  FAIL 再谈通过）四形。

CLI 用法
--------
    python safewrite.py <target> <datafile> [--backup DIR] [--audit FILE] [--keep N] [--no-tmp]
        把 datafile 的原始字节安全写入 target（走完整三件套）。
    python safewrite.py --selftest
        跑内置自检（ASCII 输出）。

函数用法（供 apply.py 与符号扫描修复脚本复用同一口径）
----------------------------------------------------
    import safewrite
    data = safewrite.encode_norm(text, bom, crlf)          # BOM/CRLF 保真编码
    res  = safewrite.safe_write(target, data,               # 一站式：备份+写+回读+回滚+审计
                                backup_dir=..., audit_path=..., keep=5, no_tmp=False,
                                meta={"tool": "apply.py", "blocks": 3, "strings": 2})
    # 也可只用其中一件：
    #   safewrite.backup_file(target, backup_dir, keep=5)
    #   safewrite.atomic_write(target, data) / safewrite.direct_write(target, data)
    #   safewrite.readback_verify(target, data)
    #   safewrite.append_audit(audit_path, {...})
"""
import hashlib
import io
import json
import os
import shutil
import sys
import time

DEFAULT_KEEP = 5
BACKUP_ENV = "RVT_BACKUP_DIR"
AUDIT_ENV = "RVT_AUDIT_FILE"
_BAK_SUFFIX = ".bak"


# --------------------------------------------------------------------------- #
# 路径推导（无硬编码项目绝对路径）
# --------------------------------------------------------------------------- #
def derive_root(target):
    """从 target 向上找含 AGENTS 子目录的工程根，返回其绝对路径；找不到返回 None。"""
    d = os.path.dirname(os.path.abspath(target))
    while True:
        if os.path.isdir(os.path.join(d, "AGENTS")):
            return d
        parent = os.path.dirname(d)
        if parent == d:  # 到文件系统根
            return None
        d = parent


def resolve_backup_dir(target, backup_dir=None):
    """备份目录优先级：显式参数 > 环境变量 RVT_BACKUP_DIR > 从工程根推导。找不到返回 None。"""
    if backup_dir:
        return os.path.abspath(backup_dir)
    env = os.environ.get(BACKUP_ENV)
    if env:
        return os.path.abspath(env)
    root = derive_root(target)
    if root:
        return os.path.join(root, "AGENTS", "artifacts", "_safewrite_backup")
    return None


def resolve_audit_path(target, audit_path=None, backup_dir=None):
    """审计文件优先级：显式参数 > 环境变量 RVT_AUDIT_FILE > 工程根 artifacts 下默认。找不到返回 None。"""
    if audit_path:
        return os.path.abspath(audit_path)
    env = os.environ.get(AUDIT_ENV)
    if env:
        return os.path.abspath(env)
    root = derive_root(target)
    if root:
        return os.path.join(root, "AGENTS", "artifacts", "_safewrite_audit.jsonl")
    if backup_dir:
        return os.path.join(os.path.dirname(os.path.abspath(backup_dir)),
                            "_safewrite_audit.jsonl")
    return None


# --------------------------------------------------------------------------- #
# 编码保真（BOM / CRLF 参数化，等价于旧 apply.write_norm 的字节序列化）
# --------------------------------------------------------------------------- #
def encode_norm(text, bom, crlf):
    """把文本按目标 bom/crlf 形态编码成字节（任意行尾输入均安全，M8）。

    入口先把 \\r\\n 与孤立 \\r 归一为 \\n，再按目标形态编码——
    「调用方已归一 \\n」的外部前提由本函数自己保证，不再依赖调用方自觉。
    LF 文件（crlf=False）不会被写成 CRLF；带 BOM（bom=True）不会丢 BOM。
    输出后断言零孤 \\r（\\r 必与 \\n 成对），否则拒绝产出。
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    nl = "\r\n" if crlf else "\n"
    data = text.replace("\n", nl).encode("utf-8")
    if bom:
        data = b"\xef\xbb\xbf" + data
    assert _cr_bare(data[3 if bom else 0:]) == 0, "encode_norm 内部不变量被破坏：输出含孤立 CR"
    return data


# --------------------------------------------------------------------------- #
# 三件套之一：写前备份 keep-N
# --------------------------------------------------------------------------- #
def _backup_prefix(target):
    """备份文件名前缀：<父目录名>__<文件名>__<abspath 的 6 位 sha1>，稳定且跨语言目录不撞名。"""
    ap = os.path.abspath(target)
    base = os.path.basename(ap)
    parent = os.path.basename(os.path.dirname(ap))
    h = hashlib.sha1(ap.encode("utf-8")).hexdigest()[:6]
    return "%s__%s__%s" % (parent, base, h)


def backup_file(target, backup_dir, keep=DEFAULT_KEEP):
    """写前备份：把 target 复制到 backup_dir/<prefix>.<时间戳>[_n].bak，滚动保留最近 keep 份。

    keep=0 表示无限保留。清理时只删本函数造的、匹配同一 prefix 的 *.bak，绝不碰其他文件。
    target 不存在则抛 FileNotFoundError（既有文件写前必须有原件可备份）。
    返回新建备份文件的绝对路径。
    """
    if not os.path.isfile(target):
        raise FileNotFoundError("备份失败：目标文件不存在 %s" % target)
    backup_dir = os.path.abspath(backup_dir)
    if not os.path.isdir(backup_dir):
        os.makedirs(backup_dir)
    prefix = _backup_prefix(target)
    ts = time.strftime("%Y%m%d_%H%M%S")
    # 同秒第二次写：追加 _n 后缀避免覆盖
    cand = os.path.join(backup_dir, "%s.%s%s" % (prefix, ts, _BAK_SUFFIX))
    n = 1
    while os.path.exists(cand):
        cand = os.path.join(backup_dir, "%s.%s_%d%s" % (prefix, ts, n, _BAK_SUFFIX))
        n += 1
    shutil.copy2(target, cand)
    _rotate_backups(backup_dir, prefix, keep)
    return cand


def _rotate_backups(backup_dir, prefix, keep):
    """只保留匹配 prefix 的最近 keep 份 .bak（按文件名升序＝时间升序）；keep<=0 不清理。"""
    if keep is None or keep <= 0:
        return
    dot = prefix + "."
    mine = [f for f in os.listdir(backup_dir)
            if f.startswith(dot) and f.endswith(_BAK_SUFFIX)
            and os.path.isfile(os.path.join(backup_dir, f))]
    mine.sort()  # 时间戳 + _n 后缀均为可字典序＝时间序
    for old in mine[:-keep] if len(mine) > keep else []:
        try:
            os.remove(os.path.join(backup_dir, old))
        except OSError:
            pass


# --------------------------------------------------------------------------- #
# 三件套之二：原子写（os.replace）+ --no-tmp 直写退路
# --------------------------------------------------------------------------- #
def _tmp_name(target):
    d = os.path.dirname(os.path.abspath(target))
    return os.path.join(d, ".%s.%d.tmp" % (os.path.basename(target), os.getpid()))


def atomic_write(target, data):
    """临时文件 + os.replace 原子落盘。临时文件与 target 同目录（os.replace 要求）。

    try/finally 确保任何异常路径都清理临时文件。写句柄必须先关闭再 replace
    （Windows 上替换仍被打开的文件会 sharing violation）。
    """
    target = os.path.abspath(target)
    tmp = _tmp_name(target)
    try:
        with io.open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def direct_write(target, data):
    """--no-tmp 退路：直接覆写目标（不产生临时文件）。失败留半截文件的风险由
    上层 safe_write 的写前备份 + 写后回读比对回滚兜底。"""
    with io.open(os.path.abspath(target), "wb") as f:
        f.write(data)


def rollback(target, backup_path):
    """从备份精确恢复目标（copy2 保字节与元数据）。"""
    shutil.copy2(backup_path, os.path.abspath(target))


# --------------------------------------------------------------------------- #
# 三件套之三：写后回读比对（字节数 + 行尾形态 + BOM + sha256）
# --------------------------------------------------------------------------- #
def _cr_bare(b):
    """孤立 CR 计数（不后跟 \\n 的 \\r）。\\r\\r\\n 里的第一个 \\r 会被计为孤 \\r（M8）。"""
    return b.replace(b"\r\n", b"").count(b"\r")


def _lineend_counts(b):
    """返回 (crlf, lf, 孤\\r, 是否单族)。单族＝只含 CRLF 或只含 LF（空文件也算单族）。

    M8：旧版只回 (crlf, lf)，\\r\\r\\n 会被计成 1 条 CRLF、孤 \\r 完全不计数，
    与正常 \\r\\n 无法区分——行尾验收因此对脏串结构性失明。
    """
    crlf = b.count(b"\r\n")
    lf = b.count(b"\n") - crlf
    bare = _cr_bare(b)
    single_family = not (crlf and lf)
    return crlf, lf, bare, single_family


def readback_verify(target, data):
    """回读 target 磁盘字节，与期望 data 比对：字节数 / 行尾形态 / BOM / 整文件 sha256。

    除字节数/行尾计数/BOM/sha256 外，另加两条不依赖期望值自证的绝对硬判（M8）：
    ①期望或磁盘任一含孤立 CR 即 FAIL；②期望与磁盘必须各自行尾单族且同族
    （"断言不得自证"——期望值与实际值出自同一 encode_norm 时会一起坏，2026-09-16 日文批次事故即此形态）。

    返回 dict：ok, reason, expected_bytes, actual_bytes, expected_crlf, actual_crlf,
    expected_lf, actual_lf, expected_cr, actual_cr, expected_single, actual_single,
    expected_bom, actual_bom, sha_expected, sha_actual, sha_match。
    """
    with io.open(os.path.abspath(target), "rb") as f:
        got = f.read()
    reasons = []
    byte_ok = len(got) == len(data)
    if not byte_ok:
        reasons.append("byte_count %d!=%d" % (len(data), len(got)))
    e_crlf, e_lf, e_cr, e_single = _lineend_counts(data)
    g_crlf, g_lf, g_cr, g_single = _lineend_counts(got)
    lineend_ok = (e_crlf, e_lf) == (g_crlf, g_lf)
    if not lineend_ok:
        reasons.append("lineend crlf/lf (%d,%d)!=(%d,%d)" % (e_crlf, e_lf, g_crlf, g_lf))
    if e_cr or g_cr:
        lineend_ok = False
        reasons.append("bare_cr expected=%d actual=%d" % (e_cr, g_cr))
    if not (e_single and g_single):
        lineend_ok = False
        reasons.append("eol_mixed_family expected=%s actual=%s" % (e_single, g_single))
    elif (e_crlf > 0) != (g_crlf > 0):
        lineend_ok = False
        reasons.append("eol_family_mismatch expected=%s actual=%s" % (
            "CRLF" if e_crlf else "LF", "CRLF" if g_crlf else "LF"))
    e_bom = data.startswith(b"\xef\xbb\xbf")
    g_bom = got.startswith(b"\xef\xbb\xbf")
    bom_ok = e_bom == g_bom
    if not bom_ok:
        reasons.append("bom %s!=%s" % (e_bom, g_bom))
    sha_e = hashlib.sha256(data).hexdigest()
    sha_g = hashlib.sha256(got).hexdigest()
    sha_ok = sha_e == sha_g
    if not sha_ok:
        reasons.append("sha256_mismatch")
    return {
        "ok": byte_ok and lineend_ok and bom_ok and sha_ok,
        "reason": ";".join(reasons),
        "expected_bytes": len(data), "actual_bytes": len(got),
        "expected_crlf": e_crlf, "actual_crlf": g_crlf,
        "expected_lf": e_lf, "actual_lf": g_lf,
        "expected_cr": e_cr, "actual_cr": g_cr,
        "expected_single": e_single, "actual_single": g_single,
        "expected_bom": e_bom, "actual_bom": g_bom,
        "sha_expected": sha_e, "sha_actual": sha_g, "sha_match": sha_ok,
    }


# --------------------------------------------------------------------------- #
# append-only 审计行
# --------------------------------------------------------------------------- #
def append_audit(audit_path, record):
    """以追加模式写一行 JSON（append-only，绝不覆盖历史行）。audit_path 为空则跳过。

    自动补 ts（本地时间）。record 建议含：target/changes/backup/verify_ok/status/mode/tool。
    """
    if not audit_path:
        return None
    audit_path = os.path.abspath(audit_path)
    d = os.path.dirname(audit_path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    rec = dict(record)
    rec.setdefault("ts", time.strftime("%Y-%m-%d %H:%M:%S"))
    line = json.dumps(rec, ensure_ascii=False, sort_keys=True)
    with io.open(audit_path, "a", encoding="utf-8") as f:  # "a" = append-only
        f.write(line + "\n")
    return audit_path


# --------------------------------------------------------------------------- #
# 一站式编排：备份 → 写 → 回读比对 → 失败回滚 → 审计行
# --------------------------------------------------------------------------- #
def safe_write(target, data, backup_dir=None, audit_path=None, keep=DEFAULT_KEEP,
               no_tmp=False, meta=None):
    """安全写入 target（bytes data）。返回 dict（不抛异常，异常信息记在 status/reason）。

    流程：解析备份目录 → 既有文件先备份 → 原子写(或 --no-tmp 直写) → 回读比对 →
          校验失败则从备份回滚 → 追加审计行。
    返回：ok, target, mode, backup, audit, verify, rolled_back, status, reason。
    """
    meta = dict(meta or {})
    target = os.path.abspath(target)
    result = {
        "ok": False, "target": target, "mode": "direct" if no_tmp else "atomic",
        "backup": None, "audit": None, "verify": None, "rolled_back": False,
        "status": "", "reason": "",
    }
    bdir = resolve_backup_dir(target, backup_dir)
    apath = resolve_audit_path(target, audit_path, bdir)
    existed = os.path.isfile(target)

    # 0) 写前数据卫生门（M8）：孤立 CR（含 CR+CR+LF 脏串）或 CRLF/LF 混族即拒写，
    #    不备份不动盘。正常文件行尾只有 CRLF/LF 两族，孤立 CR 出现即实锤脏。
    if _cr_bare(data) or not _lineend_counts(data)[3]:
        result["status"] = "dirty_data"
        result["reason"] = ("数据含孤立 CR 或 CRLF/LF 混族（疑似 CR CR LF 类脏串）："
                            "拒绝落盘；请改用 encode_norm(text, bom, crlf) 产出 data")
        append_audit(apath, dict(meta, target=target, mode=result["mode"],
                                 backup=None, verify_ok=None,
                                 status=result["status"], reason=result["reason"]))
        result["audit"] = apath
        return result

    # 1) 写前备份（既有文件强制；无备份目录则拒绝改写既有文件）
    if existed:
        if not bdir:
            result["status"] = "no_backup_dir"
            result["reason"] = ("无法确定备份目录：请传 backup_dir/--backup 或设 %s 环境变量"
                                "（拒绝在无备份下改写既有文件）" % BACKUP_ENV)
            append_audit(apath, dict(meta, target=target, mode=result["mode"],
                                     backup=None, verify_ok=None,
                                     status=result["status"], reason=result["reason"]))
            result["audit"] = apath
            return result
        result["backup"] = backup_file(target, bdir, keep=keep)

    # 2) 写（原子 / 直写）
    try:
        if no_tmp:
            direct_write(target, data)
        else:
            atomic_write(target, data)
    except Exception as e:  # 写本身炸了（磁盘满 / 占用 / replace 失败）
        if result["backup"]:
            rollback(target, result["backup"])
            result["rolled_back"] = True
        result["status"] = "write_error"
        result["reason"] = "%s: %s" % (type(e).__name__, e)
        append_audit(apath, dict(meta, target=target, mode=result["mode"],
                                 backup=result["backup"], verify_ok=None,
                                 status=result["status"], reason=result["reason"],
                                 rolled_back=result["rolled_back"]))
        result["audit"] = apath
        return result

    # 3) 写后回读比对；失败则回滚
    v = readback_verify(target, data)
    result["verify"] = v
    if v["ok"]:
        result["ok"] = True
        result["status"] = "ok"
    else:
        result["status"] = "verify_fail"
        result["reason"] = v["reason"]
        if result["backup"]:
            rollback(target, result["backup"])
            result["rolled_back"] = True
            # 回滚后再回读，确认已还原成备份（＝原件）
            with io.open(result["backup"], "rb") as f:
                rb = f.read()
            rv = readback_verify(target, rb)
            result["status"] = "verify_fail_rolled_back" if rv["ok"] else "verify_fail_rollback_broken"
            result["rollback_verify"] = rv["ok"]

    # 4) append-only 审计行
    append_audit(apath, dict(meta, target=target, mode=result["mode"],
                             backup=result["backup"], verify_ok=v["ok"],
                             verify_reason=v["reason"], status=result["status"],
                             rolled_back=result["rolled_back"]))
    result["audit"] = apath
    return result


# --------------------------------------------------------------------------- #
# 内置自检（ASCII 输出；13 项自检自含，另含金丝雀双面与行尾绝对断言）
# --------------------------------------------------------------------------- #
def _selftest():
    import tempfile
    d = tempfile.mkdtemp(prefix="safewrite_st_")
    results = []

    def _chk(name, cond):
        results.append(bool(cond))
        print("SELFTEST %-24s %s" % (name, "PASS" if cond else "FAIL"))

    def _write(tgt_text, in_text, bom, crlf, bdir, apath):
        tgt = os.path.join(d, tgt_text)
        with io.open(tgt, "wb") as f:
            f.write(in_text)
        data = encode_norm(in_text.decode("utf-8-sig"), bom=bom, crlf=crlf)
        return safe_write(tgt, data, backup_dir=bdir, audit_path=apath, keep=3,
                          meta={"tool": "selftest", "case": tgt_text})

    try:
        bdir = os.path.join(d, "bk")
        apath = os.path.join(d, "audit.jsonl")

        # 1) LF 基础形（旧自检原样保留）
        r1 = _write("lf.rpy", b"line1\nline2\n", False, False, bdir, apath)
        _chk("lf_roundtrip_ok", r1["ok"] and r1["mode"] == "atomic")
        with io.open(os.path.join(d, "lf.rpy"), "rb") as f:
            g1 = f.read()
        _chk("lf_no_crlf_bytes", g1.count(b"\r\n") == 0 and g1 == b"line1\nline2\n")

        # 2) CRLF-only（M8 补：自称要保的形必须真测）
        r2 = _write("crlf.rpy", b"line1\r\nline2\r\n", False, True, bdir, apath)
        with io.open(os.path.join(d, "crlf.rpy"), "rb") as f:
            g2 = f.read()
        _chk("crlf_preserved", r2["ok"] and g2 == b"line1\r\nline2\r\n")
        c2 = _lineend_counts(g2)
        _chk("crlf_single_family", c2[0] == 2 and c2[1] == 0 and c2[2] == 0 and c2[3])

        # 3) BOM-only（M8 补）
        r3 = _write("bom.rpy", b"\xef\xbb\xbfl1\nl2\n", True, False, bdir, apath)
        with io.open(os.path.join(d, "bom.rpy"), "rb") as f:
            g3 = f.read()
        _chk("bom_preserved", r3["ok"] and g3.startswith(b"\xef\xbb\xbf")
             and g3 == b"\xef\xbb\xbfl1\nl2\n")

        # 4) 脏输入：含 \r\r\n 的 bytes 直喂 safe_write 必须被写前卫生门拒收
        dirty = b"l1\r\r\nl2\n"
        tgt4 = os.path.join(d, "dirty1.rpy")
        with io.open(tgt4, "wb") as f:
            f.write(b"orig\n")
        r4 = safe_write(tgt4, dirty, backup_dir=bdir, audit_path=apath,
                        meta={"tool": "selftest", "case": "dirty_bare_cr"})
        with io.open(tgt4, "rb") as f:
            g4 = f.read()
        _chk("dirty_bare_cr_refused", (not r4["ok"]) and r4["status"] == "dirty_data"
             and g4 == b"orig\n")

        # 5) 脏输入：CRLF/LF 混族必须拒收
        r5 = safe_write(tgt4, b"l1\r\nl2\n", backup_dir=bdir, audit_path=apath,
                        meta={"tool": "selftest", "case": "mixed_family"})
        _chk("mixed_family_refused", (not r5["ok"]) and r5["status"] == "dirty_data")

        # 6) encode_norm 吃脏文本（\r\r\n）：自身归一后输出必须是干净单族 LF
        #    （\r\r\n 归一为两个 \n——空行是合法内容，不得折叠；缺陷是行尾族不是语义）
        r6 = _write("dirtyin.rpy", b"x\r\r\ny\n", False, False, bdir, apath)
        with io.open(os.path.join(d, "dirtyin.rpy"), "rb") as f:
            g6 = f.read()
        _chk("encode_norm_cleans_dirty", r6["ok"] and g6 == b"x\n\ny\n")

        # 7) 金丝雀（先证能 FAIL 再谈通过）：双面对照——
        #    无注入时验收必须 True，注入孤 CR 后必须 FAIL，两向缺一即假绿。
        tgt7 = os.path.join(d, "canary7.rpy")
        with io.open(tgt7, "wb") as f:
            f.write(b"a\nb\n")
        data7 = encode_norm("a\nB\n", bom=False, crlf=False)
        atomic_write(tgt7, data7)
        v7a = readback_verify(tgt7, data7)
        _chk("canary_clean_baseline_passes", v7a["ok"])
        with io.open(tgt7, "wb") as f:  # 注入坏：追加孤 CR 构造脏行尾
            f.write(data7[:-1] + b"\r\n")
        v7 = readback_verify(tgt7, data7)
        _chk("canary_verify_detects_injection", not v7["ok"])
        bks7 = [x for x in os.listdir(bdir) if x.endswith(".bak")] if os.path.isdir(bdir) else []
        _chk("backups_present", len(bks7) >= 1)

        # 8) 审计行与临时文件残留
        with io.open(apath, "r", encoding="utf-8") as f:
            lines = [ln for ln in f.read().splitlines() if ln.strip()]
        _chk("audit_lines_ge_6", len(lines) >= 6)
        tmps = [x for x in os.listdir(d) if x.endswith(".tmp")]
        _chk("leftover_tmp_zero", not tmps)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    ok = len(results) >= 13 and all(results)  # 下界护栏：用例被删/聚合断链时 0/0 不得判 PASS（红队实测漏洞）
    print("SELFTEST SUMMARY: %d/%d" % (sum(results), len(results)))
    print("SELFTEST RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1
def _cli(argv):
    if "--selftest" in argv:
        return _selftest()
    args = [a for a in argv if not a.startswith("--")]
    opts = {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--backup":
            opts["backup_dir"] = argv[i + 1]; i += 2; continue
        if a == "--audit":
            opts["audit_path"] = argv[i + 1]; i += 2; continue
        if a == "--keep":
            opts["keep"] = int(argv[i + 1]); i += 2; continue
        i += 1
    if len(args) < 2:
        sys.stderr.write("usage: safewrite.py <target> <datafile> "
                         "[--backup DIR] [--audit FILE] [--keep N] [--no-tmp]\n"
                         "       safewrite.py --selftest\n")
        return 2
    target, datafile = args[0], args[1]
    with io.open(datafile, "rb") as f:
        data = f.read()
    r = safe_write(target, data, backup_dir=opts.get("backup_dir"),
                   audit_path=opts.get("audit_path"),
                   keep=opts.get("keep", DEFAULT_KEEP),
                   no_tmp=("--no-tmp" in argv),
                   meta={"tool": "safewrite.cli", "bytes": len(data)})
    # ASCII-only 控制台输出（避免 Windows 中文 mojibake）
    print("STATUS=%s OK=%s MODE=%s BYTES=%d" % (r["status"], r["ok"], r["mode"], len(data)))
    print("BACKUP=%s" % (r["backup"] or "NONE"))
    print("AUDIT=%s" % (r["audit"] or "NONE"))
    if r["verify"]:
        print("VERIFY_OK=%s REASON=%s" % (r["verify"]["ok"], r["verify"]["reason"] or "-"))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
