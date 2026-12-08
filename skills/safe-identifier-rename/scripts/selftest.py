#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selftest.py — 本技能脚本的验收自测（临时 fixture，全流程，不碰任何真实工程）

  python selftest.py

跑 27 项：三口径清点、dry-run、实写、指纹保持、独立对账、幂等必中断、回滚实试、
不等长/越界/坏映射/重复旧名零写入、死判据不许静默绿、领地分段语义、引号字面量保护
（含三引号块）、非 UTF-8 与 UTF-16 不许假绿、注释行不碰、备份按标记文件认（不误排业务目录）、
rollback 冲突保护、判据缺席必须点名。任何一项不过 → 退出码 1。
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
FAILS = []
CREATED = []
N = [0]


def step(name, ok, detail=""):
    N[0] += 1
    print(("  ok   " if ok else "  FAIL ") + f"S{N[0]} " + name)
    if not ok:
        print("       " + (detail or "").replace("\n", " | ")[:400])
        FAILS.append(name)


def run(script, *a):
    r = subprocess.run([PY, str(HERE / script), *a], shell=False,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


MAP_ROWS = [("bg s3", "bg_s3"), ("bg s30", "bg_s30"), ("bg s37_1", "bg_s37_1"),
            ("bg s16", "bg_s16"), ("bg zero", "bg_hero")]
FILES = {
    "game/a.rpy": (False, "\n", [
        'image bg s16 = cover_bg("bg/s16_kitchen.jpg")',
        "scene bg s16 with dissolve",
        "## 原稿标签：【切换场景，厨房16】→ bg s16（已入库）",
        "scene bg s3 with dissolve",
        "scene bg s30 with fade",
        "scene bg s37_1 with fade"]),
    "game/b.rpy": (True, "\r\n", [
        "scene bg s30 with dissolve",
        "## 顶替：bg zero（暂用）",
        'image bg zero = cover_bg("bg/zero.jpg")',
        "## 【切换场景，河堤3】→ bg s3"]),
    "game/sub/c.rpy": (False, "\r\n", [
        "scene bg s37_1 with fade",
        "scene bg s16 with dissolve",
        "## 【切换场景，卧室37】→ bg s16"]),
    "outside/d.rpy": (False, "\n", ["scene bg s16 with fade"]),
}
JUDGE = ["--invariant", "【[^】]*】", "--rhs", r"^image[ \t]+[^=]+=[ \t](.*)$",
         "--baseline-regex", "【切换场景", "--baseline-count", "3"]


def mk(root: Path):
    for rel, (bom, nl, lines) in FILES.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((("﻿" if bom else "") + nl.join(lines) + nl).encode("utf-8"))
    (root / "mapping.tsv").write_text(
        "old\tnew\n" + "\n".join(f"{o}\t{n}" for o, n in MAP_ROWS) + "\n", encoding="utf-8")


def tmpdir():
    d = Path(tempfile.mkdtemp(prefix="sir_selftest_"))
    CREATED.append(d)
    return d


def main():
    root = tmpdir()
    side = tmpdir()          # 备份放根外（推荐做法）
    extras = [root, side]
    try:
        mk(root)
        bk = side / "bk"
        base = ["--root", str(root), "--map", str(root / "mapping.tsv"), "--include", "*.rpy"]
        scoped = base + ["--exclude", "outside/"] + JUDGE + ["--allow-glob", "game/**"]

        rc, out = run("rename_by_map.py", *scoped, "--inventory")
        step("三口径清点同时报出行/次/名", rc == 0 and all(k in out for k in ("行", "次", "名")), out)
        step("清点给出映射表内零命中名", "零命中" in out, out)

        rc, out = run("rename_by_map.py", *base)
        step("dry-run 无判据也能跑并点名未提供的判据", rc == 0 and "未提供的判据" in out, out)

        rc, out = run("rename_by_map.py", *base, "--exclude", "outside/", *JUDGE,
                      "--allow-glob", "game/*", "--apply", "--backup", str(side / "x1"))
        step("领地用 `game/*` 时深层文件被拦（分段语义，不放行 game/sub/）",
             rc == 1 and "越界" in out and not (side / "x1").exists(), out)

        snap = {rel: (root / rel).read_bytes() for rel in FILES}
        rc, out = run("rename_by_map.py", *scoped, "--apply", "--backup", str(bk))
        step("dry-run 全绿后实写并留备份", rc == 0 and bk.is_dir(), out)
        step("越界目录文件未被碰", (root / "outside/d.rpy").read_bytes() == snap["outside/d.rpy"])
        step("只有领地内 3 个文件被改",
             {r for r in FILES if (root / r).read_bytes() != snap[r]} ==
             {"game/a.rpy", "game/b.rpy", "game/sub/c.rpy"})
        b = (root / "game/b.rpy").read_bytes()
        step("指纹保持（BOM+CRLF 未被改写）",
             b.startswith(b"\xef\xbb\xbf") and b.count(b"\n") == b.count(b"\r\n"))

        rc, out = run("rename_by_map.py", *scoped, "--apply", "--backup", str(side / "x2"))
        step("幂等：复跑零命中必中断且不建备份", rc == 1 and "复跑零命中" in out and not (side / "x2").exists(), out)

        rc, out = run("verify_by_map.py", *base, "--exclude", "outside/",
                      "--backup", str(bk), "--invariant", "【[^】]*】",
                      "--rhs", r"^image[ \t]+[^=]+=[ \t](.*)$", "--allow-glob", "game/**",
                      "--canary-present", "bg_s37_1", "--canary-absent", "bg s37_1")
        step("独立对账全 PASS（含引号保护/非UTF-8/领地/canary）", rc == 0, out)

        rc, out = run("verify_by_map.py", "--root", str(root), "--map", str(root / "mapping.tsv"),
                      "--backup", str(bk), "--include", "*.rpy", "--canary-present", "绝无此串ZZZ")
        step("死判据必须报 SKIP/FAIL，不许静默 PASS", rc != 0, out)

        rc, out = run("rename_by_map.py", *base, "--rollback-test", str(side / "rt"), "--backup", str(bk))
        step("回滚实试：反向映射还原与备份逐字节相同", rc == 0 and "不一致: 无" in out, out)

        a = (root / "game/a.rpy").read_text(encoding="utf-8")
        step("前缀互啃防护：bg s30 未被 bg s3 啃坏",
             "scene bg_s30 with fade" in a and "scene bg_s3 with dissolve" in a and "bg_s3 0" not in a, a)
        step("长名带下划线后缀未被啃", "bg_s37_1" in (root / "game/sub/c.rpy").read_text(encoding="utf-8"))

        (root / "badmap.tsv").write_text("old\tnew\nbg s3\tbg_verylongnew\n", encoding="utf-8")
        rc, out = run("rename_by_map.py", "--root", str(root), "--map", str(root / "badmap.tsv"),
                      "--apply", "--backup", str(side / "x3"))
        step("不等长映射 -> 退出码 2 且零写入", rc == 2 and not (side / "x3").exists(), out)
        rc, out = run("rename_by_map.py", "--root", str(root), "--map", str(root / "不存在.tsv"))
        step("映射表缺失 -> 干净报错退出码 2（不抛裸 traceback）", rc == 2, out)

        # mini fixture：备份在根内也必须被硬排除；行内含旧名的备份副本不得混进三口径
        r2 = tmpdir()
        mk(r2)
        (r2 / "backup").mkdir()
        shutil.copy2(r2 / "game/a.rpy", r2 / "backup/a.rpy")
        (r2 / "backup" / "backup_manifest.tsv").write_text("文件\t替换次数\tsha256\t备份路径\n", encoding="utf-8")
        rc, out = run("rename_by_map.py", "--root", str(r2), "--map", str(r2 / "mapping.tsv"),
                      "--include", "*.rpy", "--inventory")
        step("带 backup_manifest.tsv 标记的根内备份副本被排除（按标记认，不猜目录名）",
             "硬排除" in out and "命中文件 4" in out, out)

        # mini fixture：等号右边路径里带同名 token -> 引号字面量保护必须拦
        r3 = tmpdir()
        (r3 / "g.rpy").write_text('image bg s9 = cover_bg("bg s9.jpg")\n', encoding="utf-8")
        (r3 / "m.tsv").write_text("old\tnew\nbg s9\tbg_x9\n", encoding="utf-8")
        rc, out = run("rename_by_map.py", "--root", str(r3), "--map", str(r3 / "m.tsv"), "--apply",
                      "--backup", str(r3 / "bb"))
        step("路径字面量里同名 token -> 拦下零写入（--allow-in-strings 才放行）",
             rc == 1 and "引号字面量" in out and 'cover_bg("bg s9.jpg")' in (r3 / "g.rpy").read_text(encoding="utf-8"),
             out)

        # mini fixture：非 UTF-8 文件不许被静默跳过
        r4 = tmpdir()
        (r4 / "g.rpy").write_bytes("image bg s9 = x\n".encode("utf-8"))
        (r4 / "gbk.rpy").write_bytes("## 备注 bg s9\n".encode("gbk"))
        (r4 / "m.tsv").write_text("old\tnew\nbg s9\tbg_x9\n", encoding="utf-8")
        rc, out = run("rename_by_map.py", "--root", str(r4), "--map", str(r4 / "m.tsv"), "--apply",
                      "--backup", str(r4 / "bb"))
        step("非 UTF-8 文件在场 -> 不宣布全仓完成（零写入并点名）", rc == 1 and "非 UTF-8" in out, out)

        # mini fixture：注释行完全不碰
        r5 = tmpdir()
        (r5 / "g.rpy").write_text("## 约定 scene bg sN 写法\nscene bg sN with fade\n", encoding="utf-8")
        (r5 / "m.tsv").write_text("old\tnew\nbg sN\tbg_sN\n", encoding="utf-8")
        rc, out = run("rename_by_map.py", "--root", str(r5), "--map", str(r5 / "m.tsv"),
                      "--exclude-line", r"^\s*#", "--apply", "--backup", str(r5 / "bb"))
        g = (r5 / "g.rpy").read_text(encoding="utf-8") if (r5 / "g.rpy").exists() else ""
        step("--exclude-line 让注释行整行不碰", rc == 0 and "## 约定 scene bg sN" in g
             and "scene bg_sN with fade" in g, out + "\n" + g)

        # mini：真业务目录叫 work/ 不能被当成备份副本误排除
        r6 = tmpdir()
        (r6 / "game" / "work").mkdir(parents=True)
        (r6 / "game/work/w.rpy").write_text("scene bg sN with fade\n", encoding="utf-8")
        (r6 / "m.tsv").write_text("old\tnew\nbg sN\tbg_sN\n", encoding="utf-8")
        rc, out = run("rename_by_map.py", "--root", str(r6), "--map", str(r6 / "m.tsv"),
                      "--include", "*.rpy", "--apply", "--backup", str(r6 / "bb"))
        w = (r6 / "game/work/w.rpy").read_text(encoding="utf-8")
        step("真业务目录 game/work/ 不被当备份误排除（按标记文件认备份）",
             rc == 0 and w == "scene bg_sN with fade\n", out + "\n" + w)

        # mini：--exclude-line 正则打错不匹配任何行 = 死判据，必须中止
        r7 = tmpdir()
        (r7 / "g.rpy").write_text("scene bg sN with fade\n", encoding="utf-8")
        (r7 / "m.tsv").write_text("old\tnew\nbg sN\tbg_sN\n", encoding="utf-8")
        rc, out = run("rename_by_map.py", "--root", str(r7), "--map", str(r7 / "m.tsv"),
                      "--exclude-line", r"^\s*###绝不可能###", "--apply", "--backup", str(r7 / "bb"))
        step("--exclude-line 一行都没跳过 -> 死判据中止", rc == 1 and "死判据" in out, out)

        # mini：三引号块里的 token 也受引号保护
        r8 = tmpdir()
        (r8 / "g.rpy").write_text('x = """\nline bg sN here\n"""\nscene bg sN with fade\n', encoding="utf-8")
        (r8 / "m.tsv").write_text("old\tnew\nbg sN\tbg_sN\n", encoding="utf-8")
        rc, out = run("rename_by_map.py", "--root", str(r8), "--map", str(r8 / "m.tsv"), "--apply",
                      "--backup", str(r8 / "bb"))
        step("三引号块里的同名 token 被引号保护拦下", rc == 1 and "引号字面量" in out, out)

        # mini：映射表同一旧名两行不同新名 -> 审批表≠执行表，中止
        r9 = tmpdir()
        (r9 / "g.rpy").write_text("scene bg sN with fade\n", encoding="utf-8")
        (r9 / "m.tsv").write_text("old\tnew\nbg sN\tbg_aN\nbg sN\tbg_bN\n", encoding="utf-8")
        rc, out = run("rename_by_map.py", "--root", str(r9), "--map", str(r9 / "m.tsv"), "--apply",
                      "--backup", str(r9 / "bb"))
        step("映射表重复旧名（两个新名）-> 退出码 2 零写入",
             rc == 2 and "两个新名" in out and "bg sN" in (r9 / "g.rpy").read_text(encoding="utf-8"), out)

        # mini：UTF-16LE 无 BOM 会被 UTF-8 解码成功 -> 必须当非文本拦下
        r10 = tmpdir()
        (r10 / "g.rpy").write_text("scene bg sN with fade\n", encoding="utf-8")
        (r10 / "u16.rpy").write_bytes("scene bg sN 中文\n".encode("utf-16-le"))
        (r10 / "m.tsv").write_text("old\tnew\nbg sN\tbg_sN\n", encoding="utf-8")
        rc, out = run("rename_by_map.py", "--root", str(r10), "--map", str(r10 / "m.tsv"), "--apply",
                      "--backup", str(r10 / "bb"))
        step("UTF-16（无 BOM）文件不被当 UTF-8 静默漏改", rc == 1 and "UTF-8" in out, out)

        # mini：改名之后又被改过 -> --rollback 拒绝整份覆盖
        r11 = tmpdir()
        (r11 / "g.rpy").write_text("scene bg sN with fade\n", encoding="utf-8")
        (r11 / "m.tsv").write_text("old\tnew\nbg sN\tbg_sN\n", encoding="utf-8")
        run("rename_by_map.py", "--root", str(r11), "--map", str(r11 / "m.tsv"), "--apply",
            "--backup", str(r11 / "bb"))
        with open(r11 / "g.rpy", "a", encoding="utf-8") as fh:
            fh.write("## 改名后别人新加的一行\n")
        rc, out = run("rename_by_map.py", "--root", str(r11), "--map", str(r11 / "m.tsv"),
                      "--rollback", "--backup", str(r11 / "bb"))
        refused = rc == 1 and "拒绝回滚" in out
        rc2, out2 = run("rename_by_map.py", "--root", str(r11), "--map", str(r11 / "m.tsv"),
                        "--rollback", "--backup", str(r11 / "bb"), "--force")
        step("--rollback 默认拒绝吃掉改名后的新改动（--force 才覆盖）",
             refused and rc2 == 0 and (r11 / "g.rpy").read_text(encoding="utf-8") == "scene bg sN with fade\n",
             out + "\n" + out2)

        rc, out = run("verify_by_map.py", "--root", str(root), "--map", str(root / "mapping.tsv"),
                      "--backup", str(bk), "--include", "*.rpy", "--exclude", "outside/",
                      "--canary-present", "bg_s3", "--canary-absent", "bg s3zz")
        step("判据没给全时小结必须点名\"本轮未验证\"", out.count("本轮未验证") >= 3, out)

        print("\n结论:", "PASS" if not FAILS else f"FAIL {len(FAILS)} 项: {FAILS}")
        return 0 if not FAILS else 1
    finally:
        for d in CREATED:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
