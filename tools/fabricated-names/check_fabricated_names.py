#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_fabricated_names.py —— Ren'Py 臆造 API 名只读防编造闸门（U3 / 原 R2）。

给一个 Ren'Py 工程目录，抽出所有 `renpy.*` / `config.*` / `gui.*` / `preferences.*`
形式的名字，逐个回本机 SDK 源码与官方文档集查在不在，输出高/中/低分级中文报告 + JSON。

防的是 AI 写 Ren'Py 代码时最高频的一类错——引用一个根本不存在的 `config.*` / `renpy.*`
名，且报错往往推迟到运行期（官方 lint 不查这个，见 techniques/qa--臆造API名黑名单）。

用法：
  python check_fabricated_names.py <工程根|game目录|.rpy文件> [选项]

选项：
  --sdk <目录>        SDK 根（默认按环境变量 RENPY_SDK 与常见安装位置探测）
  --json-out <文件>   额外把结果 JSON 落盘（utf-8，推荐用于存证；默认不落盘）
  --report-out <文件> 额外把中文报告落盘（默认只走 stderr）
  --include-tl        连 tl/ 译文目录一起抽名（默认排除）
  --only-code         只出现在字符串/注释里的高危不入门禁（默认它们照样算发现），
                      被排除条数一律写进 counts.skipped_non_code_high，不静默消失
  --fail-on <级别>    退出码门禁级别：high(默认) / medium / none
  --no-bare           不做「裸臆造名」扫描（Pixelate / Flash / ypans 等不带前缀的已知臆造名）
  --list-low          JSON 里附带低危（完全在案）清单明细
  --no-engine-caps    不把「引擎命名空间双无」升为高危（严格按黑名单才算高）
  --quiet             不输出中文报告（只出 JSON）
  --selftest          跑双向自证（带病/合规夹具 + 阳性对照 + 通道灵敏度 + 黑名单新鲜度 + 假绿灯）
  --version           版本

判定分级（口径出处见 ledger.md）：
  高 = 命中臆造名黑名单；或引擎命名空间（renpy/config/preferences）四通道零踪迹且项目未自定义
  中 = 文档无但源码有（H.1b 类）；或仅末段有踪迹、全链点号名未证（疑前缀写错）；
       或 gui.（项目自建命名空间）双无
  低 = 官方文档精确命中点号全名（完全在案）；或项目内 define/default 自定义

出处站点分类：每条发现的 occurrences 拆成 code / string / comment 三类（跳行 docstring
也跟行追踪），默认三类都报；CI 只要给 --only-code 则只出现在字符串/注释里的高危
不入门禁（被跳条数一律写进 counts.skipped_non_code_high，不静默消失）。

输出契约（对齐 AGENTS.md「产出格式契约·脚本」）：
  结果 JSON 走 stdout，过程日志与中文报告走 stderr；顶层必有 "ok"；
  参数错误与**路径不存在**输出 {"ok": false, "error": "..."} 且退出码 1（防假绿灯）；
  退出码：0 = 门禁级别以上零发现；2 = 有发现；1 = 工具自身错误。
  全程只读：不改任何被分析文件、不写 SDK、不跑引擎。

已知局限（诚实声明，详见 README/ledger）：
  - .rpyc/.rpymc/.pyc/.so/.dll 一律不读：二进制通道不得用于证否（B4 批阳性对照实证无灵敏度）。
    因此「只发 .rpyc 的工程」直接判不可并报错退出，不返回「0 个问题」。
  - 末段标识符判定是**全库级**的：`config.foo` 只要 `foo` 这个单词在 SDK 任何角落出现过，
    就不会判高（降为中的「疑前缀写错」）。宁可漏报不误报——铁证级检出靠黑名单。
  - 名字级而非语义级：不能分辨「把假名当 API 调」与「在字符串/文档串里讨论这个假名」，
    只能把站点分开标出来供人判（live_code 字段）。
  - 只覆盖四个前缀 + 7 个裸名；`ui.*` / `store.*` / 其余 displayable 类臆造名不在本闸门射程。
  - 存在性随 SDK 版本变化：换引擎版本后 `--selftest` 的黑名单新鲜度检查会亮，须回填。

许可证：MIT。作者：2026-09-15 集群 批 B（U3 防编造闸门包）。
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

VERSION = "1.0.0"
TOOL = "check_fabricated_names.py"

def _default_sdk():
    """SDK 根：环境变量 RENPY_SDK 优先，其次探测常见安装位置。"""
    env = os.environ.get("RENPY_SDK")
    if env:
        return env
    for c in ("C:\renpy", "D:\renpy", "E:\renpy",
              os.path.expanduser("~/renpy")):
        if os.path.isfile(os.path.join(c, "renpy.py")):
            return c
    return "C:\renpy"


DEFAULT_SDK = ""
PREFIXES = ("renpy", "config", "gui", "preferences")
PROJECT_OWNED_NS = {"gui"}          # 项目自建命名空间：双无不判高
ENGINE_OWNED_NS = {"renpy", "config", "preferences"}

SEV_ORDER = {"high": 3, "medium": 2, "low": 1}

# --------------------------------------------------------------------------
# 已知臆造名黑名单（只收本闸门四类前缀能抽到的）
#   出处 A：techniques/qa--臆造API名黑名单-写config或renpy前先在SDK-grep.md（2026-09-09 批 D 路
#           在 8.5.3 SDK grep 实测；卡上计 21 名，含不带前缀的 ypans / Context.screens 等；
#           本处取带四类前缀的 17 名，另在裸名黑名单里收 ypans 1 名
#   出处 B：docs/facts/deep-customization-map.md 附录 H.1a（四通道＋阳性对照复核），本处收 3 名
#   出处 C：B4 核查批 2026-09-14 并入的 4 个论坛流传臆造名，本处收带前缀的 2 名
#   → 合计 17 + 3 + 2 = 22 名（条数由 --selftest 现量打印，不靠本注释自报）
#   truth 只在原卡/地图记有真身时才填，未核实一律留空（严禁臆测填空）。
#   第三个字段 mode："" = 名字本身在 8.5.3 不存在；"call" = 名字本身存在但**调用形式**是臆造。
#   新鲜度由 --selftest 自检：任一名单项（mode=""）若在 SDK 语料里精确命中，即判「黑名单失效」并 FAIL。
# --------------------------------------------------------------------------
BLACKLIST = {
    "config.max_fps": ("", "A", ""),
    "config.idle_frames": ("", "A", ""),
    "config.text_cps": ("preferences.text_cps", "A", ""),
    "config.say_wait_timeout": ("", "A", ""),
    "config.say_all_text": ("", "A", ""),
    "config.transitions": ("", "A", ""),
    "config.restart_on_invalidate": ("", "A", ""),
    "config.fadeout_video": ("", "A", ""),
    "config.movie_physical_size": ("", "A", ""),
    "config.video_scale": ("", "A", ""),
    "config.gl_scale": ("", "A", ""),
    "config.render_multisamples": ("", "A", ""),
    "config.main_menu_screen": ("", "A", ""),
    "config.dynamic_background": ("", "A", ""),
    "config.atl_time_warp": ("", "A", ""),
    "renpy.get_image_at": ("", "A", ""),
    # renpy.time 作为 stdlib 模块句柄在引擎自己手里就是活的（本批实测：.rpym/.rpy 通道 7 处，
    # 如 [SDK:renpy/common/00voice.rpy:533] 的 `renpy.time.time()`），臆造的是把它当函数调的
    # 写法 renpy.time()（卡上注：真身 renpy.get_time()）——故只对「带调用括号」的出处判高危。
    "renpy.time": ("renpy.get_time()", "A", "call"),
    "config.text_surrogate_escapes": ("", "B", ""),
    "config.replaced_text_tags": ("config.custom_text_tags + config.self_closing_custom_text_tags", "B", ""),
    "renpy.interact": ("ui.interact()", "B", ""),
    "config.save_name_callback": ("config.save_json_callbacks [SDK:renpy/config.py:532]", "C", ""),
    "renpy.atl.compile": ("renpy.atl.compile_all() [SDK:renpy/atl.py:281]", "C", ""),
}

# 裸名黑名单（不带四类前缀、在 .rpy 里直接当 displayable/ATL 属性写的已知臆造名；除 ypans 外取自地图附录 H.1a）
#   判定方式是「纯名单命中」，不做存在性推断，故不会因通道盲区误报。
BARE_FABRICATED = {
    "Pixelate": ("Pixellate [SDK:renpy/display/transition.py:251]、[DOC:transitions.html]", "B"),
    "Flash": ('转场写法：Fade(0.1, 0.0, 0.5, color="#fff") [SDK:renpy/display/transition.py:224]', "B"),
    "MotionBlur": ("blur transform property + renpy.blur shader", "B"),
    "ThinkingBubble": ("BubbleCharacter", "B"),
    "ImageGrid": ("", "B"),
    "Matrix4": ("Matrix（收 4/9/16 个数）", "B"),
    "ypans": ("ypan", "A"),
}

# H.1b「文档无但源码有」已核实可用名：判到中危时给出精确理由，不当臆造名误删
KNOWN_SRC_ONLY = {
    "config.overlay_functions": "[SDK:renpy/config.py:83]（113 页文档 0 命中，机制可用未文档化）",
    "platform_tts": "无障碍相关（.py 命中 / 文档 0）",
}

# 阳性对照（证通道有灵敏度；行号/命中数由 --selftest 现量打印）
POSITIVE_CONTROLS = [
    ("py", "config.save_json_callbacks"),
    ("py", "renpy.get_time"),
    ("rpy", "preferences.text_cps"),
    ("rpy", "gui.text_size"),
    ("doc", "config.max_texture_size"),
    ("doc", "renpy.slot_json"),
]

# --------------------------------------------------------------------------
RE_IDENT = re.compile(r"[A-Za-z_]\w*")
RE_CHAIN = re.compile(r"[A-Za-z_]\w*(?:\.\w+)+")
RE_STYLE_SCRIPT = re.compile(r"(?is)<(script|style)\b.*?</\1>")
RE_BLOCK_CLOSE = re.compile(
    r"</(?:p|div|li|ul|ol|dt|dd|h[1-6]|pre|table|tr|td|th|dl|section|article|blockquote)\s*>", re.I)
RE_TAG = re.compile(r"<[^>]{0,600}>")
RE_NAME_USE = re.compile(r"\b(renpy|config|gui|preferences)\.([A-Za-z_]\w*(?:\.\w+)*)")
RE_PROJ_DEFINE = re.compile(r"^\s*(?:define|default)\s+([A-Za-z_]\w*(?:\.\w+)*)\s*=")
RE_PROJ_ASSIGN = re.compile(
    r"^\s*(?:\$\s*)?((?:renpy|config|gui|preferences)\.[A-Za-z_]\w*(?:\.\w+)*)\s*(?:=[^=]|\+=|-=|/=|\*=)")
RE_PROJ_DEFCLASS = re.compile(r"^\s*(?:def|class)\s+([A-Za-z_]\w*)")
# 提取噪声抑制：末段是文件扩展名样子的（"gui.rpy" / "config.json"）不当 API 名
RE_EXT_TAIL = re.compile(r"(?i)\.(rpy|rpym|rpyc|py|png|jpg|jpeg|webp|gif|ogv|ogg|mp3|wav|"
                         r"webm|mp4|txt|json|html|md|glsl|vert|frag|ttf|otf|ini|cfg|zip|7z)$")

SKIP_DIRS = {"cache", "saves", "log", ".git", "__pycache__", "node_modules"}


def eprint(msg=""):
    print(msg, file=sys.stderr)


def strip_html(text):
    """文档通道去标签：先整块去 script/style，块级闭合标签换行，其余标签去空。

    制式出处：AGENTS.md「证据标注」与 CONVENTIONS §7-4（文档锚点不带行号；
    文档扫描必须去标签＋空白折叠，否则跨标签的名字得假阴性）。
    """
    text = RE_STYLE_SCRIPT.sub(" ", text)
    text = RE_BLOCK_CLOSE.sub("\n", text)
    text = RE_TAG.sub("", text)
    return text


class Channel:
    """一个语料通道：点号链集合 + 标识符集合 + 原始文本（供第四通道换方式复核）。"""

    def __init__(self, key, label):
        self.key = key
        self.label = label
        self.chains = set()
        self.idents = set()
        self.tail_ns = {}
        self.blobs = []
        self.files = 0
        self.chars = 0
        self.raw_chars = 0

    def add(self, text, raw_len=None):
        self.files += 1
        self.chars += len(text)
        self.raw_chars += len(text) if raw_len is None else raw_len
        self.blobs.append(text)
        for m in RE_IDENT.finditer(text):
            self.idents.add(m.group(0))
        for m in RE_CHAIN.finditer(text):
            parts = m.group(0).split(".")
            for i in range(1, len(parts) + 1):
                self.chains.add(".".join(parts[:i]))
            for i in range(len(parts) - 1):
                self.chains.add(".".join(parts[i:]))
            if len(parts) == 2:
                self.tail_ns.setdefault(parts[1], set()).add(parts[0])

    def ci_counts(self, name, tail):
        """第四通道：大小写不敏感 + 换一种扫描方式（原始文本词边界正则，不走索引）。

        返回 (全名命中数, 末段命中数)。名字里带的点按「允许点号两侧空白」匹配，
        以覆盖文档里 `config.` 与成员名被标签/换行分开的写法。
        """
        pat_full = r"\b" + r"\s*\.\s*".join(re.escape(s) for s in name.split(".")) + r"\b"
        re_full = re.compile(pat_full, re.I)
        re_tail = re.compile(r"\b" + re.escape(tail) + r"\b", re.I)
        n_full = n_tail = 0
        for b in self.blobs:
            n_full += len(re_full.findall(b))
            n_tail += len(re_tail.findall(b))
        return n_full, n_tail


class SdkIndex:
    """三通道语料索引（.py / .rpy / 文档 .html），第四通道是复核手段不是独立语料。"""

    def __init__(self, sdk_root):
        self.root = Path(sdk_root)
        self.py = Channel("py", "SDK .py 源码")
        self.rpy = Channel("rpy", "SDK .rpy/.rpym（common + gui/game + launcher/game，排除 tl）")
        self.doc = Channel("doc", "官方文档 113 页 .html（去标签）")
        self.channels = [self.py, self.rpy, self.doc]
        self.src = None          # py ∪ rpy 的合并视图
        self.build_seconds = 0.0

    def build(self, log):
        t0 = time.time()
        if not self.root.is_dir():
            raise FileNotFoundError("SDK 根不存在：%s" % self.root)
        for p in self._walk(self.root / "renpy", {".py"}):
            self.py.add(self._read(p))
        for p in (self._walk(self.root / "renpy" / "common", {".rpy", ".rpym"})
                  + self._walk(self.root / "gui" / "game", {".rpy", ".rpym"})
                  + self._walk(self.root / "launcher" / "game", {".rpy", ".rpym"})):
            self.rpy.add(self._read(p))
        for p in self._walk(self.root / "doc", {".html"}):
            raw = self._read(p)
            self.doc.add(strip_html(raw), raw_len=len(raw))
        s = Channel("src", "源码合并（.py + .rpy）")
        for ch in (self.py, self.rpy):
            s.chains |= ch.chains
            s.idents |= ch.idents
            for k, v in ch.tail_ns.items():
                s.tail_ns.setdefault(k, set()).update(v)
        s.files = self.py.files + self.rpy.files
        s.chars = self.py.chars + self.rpy.chars
        self.src = s
        self.build_seconds = round(time.time() - t0, 2)
        log("  索引完成 %.2fs：%s=%d 文件/%d 字符，%s=%d/%d，%s=%d/%d" % (
            self.build_seconds, self.py.label, self.py.files, self.py.chars,
            self.rpy.label, self.rpy.files, self.rpy.chars,
            self.doc.label, self.doc.files, self.doc.chars))

    @staticmethod
    def _read(p):
        try:
            return p.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            raise RuntimeError("读取 SDK 文件失败：%s（%s）" % (p, e))

    def _walk(self, root, exts):
        if not root.is_dir():
            return []
        out = []
        for dirpath, dirnames, filenames in os.walk(str(root)):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and d != "tl"]
            for fn in filenames:
                if os.path.splitext(fn)[1].lower() in exts:
                    out.append(Path(dirpath) / fn)
        return out

    def lookup(self, name):
        """两级判定：精确点号全名（强）/ 末段标识符（弱，只能证「这词出现过」）。"""
        segs = name.split(".")
        tail = segs[-1]
        ns = segs[0]
        ev = {"name": name, "ns": ns, "tail": tail, "depth": len(segs)}
        for ch in self.channels:
            ev[ch.key + "_exact"] = name in ch.chains
            ev[ch.key + "_tail"] = tail in ch.idents
        ev["src_exact"] = ev["py_exact"] or ev["rpy_exact"]
        ev["doc_exact"] = ev["doc_exact"]
        ev["src_tail"] = ev["py_tail"] or ev["rpy_tail"]
        if len(segs) >= 3:
            # 嵌套链：末段单词太通用（play/draw/...），必须父链真实才算数
            parent = ".".join(segs[:-1])
            parent_real = (parent in self.src.chains) or (parent in self.doc.chains)
            ev["parent_real"] = parent_real
            if not ev["src_exact"]:
                ev["src_tail"] = ev["src_tail"] and parent_real
            if not ev["doc_exact"]:
                ev["doc_tail"] = ev["doc_tail"] and parent_real
        else:
            ev["parent_real"] = None
        ev["exact_hit"] = ev["src_exact"] or ev["doc_exact"]
        ev["any_tail_hit"] = ev["src_tail"] or ev["doc_tail"]
        ev["match"] = ("exact" if ev["exact_hit"]
                       else ("member_only" if ev["any_tail_hit"] else "none"))
        cand = set()
        for ch in self.channels:
            cand |= {p + "." + tail for p in ch.tail_ns.get(tail, set()) if p != ns}
        ev["candidate_qualified"] = sorted(cand)[:6]
        return ev


# --------------------------------------------------------------------------
class ProjectScan:
    """从目标工程抽名（含出处与 code/comment 位置分类）。"""

    def __init__(self, target, include_tl=False):
        self.target = Path(target)
        self.include_tl = include_tl
        self.files = []
        self.names = {}           # name -> {"count","code","comment","hits":[{file,line,site}]}
        self.defined = {}         # 项目自定义名 -> file:line
        self.bare = {}            # 裸臆造名 -> 同上结构
        self.no_rpy = False

    def run(self, log):
        t = self.target
        if t.is_file():
            files = [t]
        elif t.is_dir():
            game = t / "game"
            root_dir = game if game.is_dir() else t
            files = self._walk(root_dir)
        else:
            raise FileNotFoundError(str(t))
        self.files = [f for f in files if f.suffix.lower() in (".rpy", ".rpym")]
        if not self.files:
            self.no_rpy = True
            return
        for f in self.files:
            rel = self._rel(f)
            text = f.read_text(encoding="utf-8-sig", errors="replace")
            tri = None                      # 跨行三引号状态（文档串/多行字符串）
            for lineno, line in enumerate(text.splitlines(), 1):
                tri = self._scan_line(rel, lineno, line, tri)
        log("  工程抽名完成：%d 个 .rpy/.rpym 文件，%d 个候选名，%d 个项目自定义名" % (
            len(self.files), len(self.names), len(self.defined)))

    def _rel(self, f):
        try:
            return str(f.relative_to(self.target))
        except ValueError:
            return str(f)

    def _walk(self, root):
        out = []
        for dirpath, dirnames, filenames in os.walk(str(root)):
            keep = []
            for d in dirnames:
                if d in SKIP_DIRS:
                    continue
                if not self.include_tl and d == "tl":
                    continue
                keep.append(d)
            dirnames[:] = keep
            for fn in filenames:
                if os.path.splitext(fn)[1].lower() in (".rpy", ".rpym"):
                    out.append(Path(dirpath) / fn)
        return sorted(out)

    def _scan_line(self, rel, lineno, line, tri=None):
        """扫一行，返回新的跨行三引号状态。"""
        comment_at, mask, tri = self._lex(line, tri)
        code_part = line[:comment_at]
        comment_part = line[comment_at:]
        for part, offset, forced in ((code_part, 0, None), (comment_part, comment_at, "comment")):
            if not part:
                continue
            for m in RE_NAME_USE.finditer(part):
                name = m.group(0)
                if RE_EXT_TAIL.search(name):
                    continue
                p = m.start() + offset
                if forced:
                    site = forced
                else:
                    site = "string" if (mask[p] or (p + 1 < len(mask) and mask[p + 1])) else "code"
                rec = self.names.setdefault(
                    name, {"count": 0, "code": 0, "string": 0, "comment": 0, "call": 0, "hits": []})
                rec["count"] += 1
                rec[site] += 1
                if part[m.end():m.end() + 1] == "(":
                    rec["call"] += 1
                if len(rec["hits"]) < 6:
                    rec["hits"].append({"file": rel, "line": lineno, "site": site})
        if code_part:
            for rex, grp in ((RE_PROJ_DEFINE, 1), (RE_PROJ_ASSIGN, 1), (RE_PROJ_DEFCLASS, 1)):
                for m in rex.finditer(code_part):
                    nm = m.group(grp)
                    if nm and nm not in self.defined:
                        self.defined[nm] = "%s:%d" % (rel, lineno)
            for w in RE_IDENT.finditer(code_part):
                nm = w.group(0)
                p = w.start()
                if mask[p] or (p + 1 < len(mask) and mask[p + 1]):
                    continue        # 字符串里的裸名是数据/描述，不当 API 使用
                if nm in BARE_FABRICATED and nm not in self.defined:
                    rec = self.bare.setdefault(
                        nm, {"count": 0, "code": 0, "string": 0, "comment": 0, "call": 0, "hits": []})
                    rec["count"] += 1
                    rec["code"] += 1
                    if len(rec["hits"]) < 6:
                        rec["hits"].append({"file": rel, "line": lineno, "site": "code"})
            for nm in BARE_FABRICATED:
                if nm in self.defined and nm not in self.bare:
                    pass  # 项目自己 define/class 了同名符号 → 不当臆造名（见 grade 的 project_defined）
        return tri

    @staticmethod
    def _lex(line, tri=None):
        """扫一行：返回 (注释起始下标, 字符串内部掩码, 未闭合的三引号)。

        字符串里的 # 不是注释；转义引号不闭合字符串；三引号（文档串、多行串）**跟行追踪**，
        否则一个跳行的 docstring 里的 API 名会被当成活代码——本仓沙盒实测到这一条。
        """
        n = len(line)
        mask = [False] * n
        i = 0
        quote = None
        comment = n

        def mark(a, b):
            for k in range(max(a, 0), min(b, n)):
                mask[k] = True

        while i < n:
            if tri:
                j = line.find(tri, i)
                if j < 0:
                    mark(i, n)
                    i = n
                else:
                    mark(i, j + 3)
                    i = j + 3
                    tri = None
                continue
            if line.startswith('"""', i) or line.startswith("'''", i):
                q3 = line[i:i + 3]
                j = line.find(q3, i + 3)
                if j < 0:
                    mark(i, n)
                    tri = q3
                    i = n
                else:
                    mark(i, j + 3)
                    i = j + 3
                continue
            c = line[i]
            if quote:
                mask[i] = True
                if c == "\\":
                    mark(i + 1, i + 2)
                    i += 2
                    continue
                if c == quote:
                    quote = None
                i += 1
                continue
            if c in "\"'":
                quote = c
                mask[i] = True
                i += 1
                continue
            if c == "#":
                comment = i
                break
            i += 1
        return comment, mask, tri


# --------------------------------------------------------------------------
def grade(name, ev, idx, blacklist_hit, project_defined, engine_caps=True, call_hit=0):
    """按 AGENTS.md 三档口径给严重度，并返回中文理由。返回 (severity, category, reason)。

    口径次序（2026-09-15 实跑自纠后版）：
      文档精确命中 → 低（完全在案）；仅源码精确命中 → 中（文档无但源码有，H.1b 类）；
      两者都无点号全名但末段有踪迹 → 中（疑前缀写错 / 通道不可判）；
      引擎命名空间四通道零踪迹 → 高；gui. 项目自建命名空间双无 → 中。
    """
    ns = ev["ns"]
    truth_blacklist = ""
    if blacklist_hit:
        truth_blacklist = BLACKLIST[name][0]

    if blacklist_hit and BLACKLIST[name][2] == "call" and not call_hit:
        # 名字本身合法（如 renpy.time 是 stdlib 模块），但没被当函数调用 → 不算臆造，
        # 降回普通判据，但必须把这个例外留在理由里供人看到。
        blacklist_hit = False
        ev["call_only_pass"] = True

    if blacklist_hit:
        extra = ""
        if BLACKLIST[name][2] == "call":
            extra = "（本名作为模块存在，臆造的是 `%s()` 这种调用写法）" % name
        return ("high", "blacklist",
                "命中已知臆造名黑名单（8.5.3 源码与 113 页文档均零命中，出处见《查错》卡/地图附录 H.1a）"
                + extra
                + ("；真身：%s" % truth_blacklist if truth_blacklist else "；真身未核实，不得臆测"))

    if project_defined:
        return ("low", "project_defined",
                "项目内自定义（define/default/赋值/def/class），非引擎名，不算臆造")

    if ev["doc_exact"]:
        return ("low", "in_case",
                "官方文档里精确命中点号全名（完全在案）"
                + ("，源码亦命中" if ev["src_exact"] else "，但 .py/.rpy 源码未命中同名链——"
                   "该符号可能住在 Cython 件或 .rpyc-only 模块里"))

    if ev["src_exact"]:
        return ("medium", "src_only",
                "文档无但源码有精确点号全名（H.1b 类）——机制可用，但只能给 [SDK:路径] 锚点，"
                "不得给 [DOC] 锚点" + ("；本仓已核实：%s" % KNOWN_SRC_ONLY[name]
                                       if name in KNOWN_SRC_ONLY else ""))

    if not ev["any_tail_hit"]:
        if ns in PROJECT_OWNED_NS:
            return ("medium", "untraced_project_ns",
                    "源码与文档均无此名，但 `gui.` 是项目自建命名空间（gui.rpy / gui.init 动态属性），"
                    "双无不判高危——请人工确认是否有对应 define")
        if ns in ENGINE_OWNED_NS and engine_caps:
            return ("high", "untraced",
                    "四通道（.py / .rpy / 113 页文档 / 大小写不敏感换方式复核）全部零踪迹，"
                    "且不在已核实黑名单内——按「源码文档双无」判高危，须人工确认是不是编造的名字")
        return ("medium", "untraced_capped",
                "四通道全部零踪迹，但命名空间不在引擎归属表内，按口径不升高危")

    # 到这里：末段标识符有踪迹，但点号全名在源码与文档都未精确命中
    cands = ev["candidate_qualified"]
    hint = ("；该末段在语料里只以这些点号形式出现过：%s" % "、".join(cands[:4]) if cands else "")
    if ev["src_tail"] and not ev["doc_tail"]:
        note = KNOWN_SRC_ONLY.get(name)
        return ("medium", "src_only_member",
                "文档无但源码有（H.1b 类）——只是末段单词命中，点号全名未证；"
                "机制可用但只能给 [SDK:路径] 锚点" + ("；本仓已核实：%s" % note if note else ""))
    if ev["doc_tail"] and not ev["src_tail"]:
        return ("medium", "doc_only",
                "仅文档命中末段、.py/.rpy 源码未命中——该符号可能住在 Cython 件（lib/<平台>/）"
                "或 .rpyc-only 模块里，源码通道对它不可判，须人工核" + hint)
    return ("medium", "member_only",
            "末段标识符在源码与文档都出现过，但点号全名 `%s` 无踪迹——疑前缀写错或该成员并不存在%s"
            % (name, hint))


def ci_recheck(name, ev, idx):
    """对「判无」的候选跑第四通道：大小写不敏感 + 原始文本正则复核，逐通道给命中数。"""
    out = {}
    for ch in idx.channels:
        full, tail = ch.ci_counts(name, ev["tail"])
        out[ch.key] = {"full": full, "tail": tail}
    ev["ci"] = out
    return out


def check_control(idx, key, name):
    """阳性对照：证明某通道对某已知存在的名字有灵敏度。返回可读 dict。"""
    ch = {"py": idx.py, "rpy": idx.rpy, "doc": idx.doc}[key]
    tail = name.split(".")[-1]
    return {"channel": key, "name": name,
            "exact": name in ch.chains, "tail": tail in ch.idents,
            "sensitive": (name in ch.chains) or (tail in ch.idents)}


# --------------------------------------------------------------------------
def analyze(target, idx, opts, log):
    ps = ProjectScan(target, include_tl=opts["include_tl"])
    ps.run(log)
    if ps.no_rpy:
        return {"ok": False,
                "error": "目标下未找到任何 .rpy/.rpym 源文件（.rpyc 等编译件不参与分析，"
                         "二进制通道不得用于证否）：%s —— 拒绝返回「0 个问题」，按不可判报错退出"
                         % target}
    findings = []
    lows = []
    n_projdef = 0
    n_skipped_noncode = 0
    for name in sorted(ps.names):
        ev = idx.lookup(name)
        occ = ps.names[name]
        blacklist_hit = name in BLACKLIST
        # `renpy.store.<项目变量>` / `store.<项目变量>` 是同一项目的 store 写法，
        # 剔掉前缀后回查项目自定义集（否则真项目的 default 变量会被误判臆造）
        bare = re.sub(r"^(?:renpy\.)?store\.", "", name)
        project_defined = name in ps.defined or (bare != name and bare in ps.defined)
        sev, cat, reason = grade(name, ev, idx, blacklist_hit, project_defined,
                                 engine_caps=opts["engine_caps"],
                                 call_hit=occ["call"])
        # 第四通道只服务于「判不存在」的结论：中危不跑（否则真工程的几百条中危会把
        # 1200 万字符原文扫几百遍，闸门慢到不可用）。黑名单项的新鲜度由 --selftest 统一核。
        if sev == "high" and not blacklist_hit:
            ci_recheck(name, ev, idx)
            if ev["match"] == "none" and ci_recheck_hit(ev):
                sev, cat = "medium", "ci_recheck_rescued"
                reason = ("索引判四通道零踪迹，但大小写不敏感换方式复核在原始文本里找到了踪迹——"
                          "索引判定与复核不一致，不升高危，转人工核（复核命中见 channels）")
        rec = {
            "name": name,
            "severity": sev,
            "category": cat,
            "reason": reason,
            "occurrences": occ["count"],
            "sites": {"code": occ["code"], "string": occ["string"], "comment": occ["comment"]},
            "live_code": occ["code"] > 0,
            "match": ev["match"],
            "first_hits": occ["hits"],
            "channels": {
                "py": {"exact": ev["py_exact"], "tail": ev["py_tail"]},
                "rpy": {"exact": ev["rpy_exact"], "tail": ev["rpy_tail"]},
                "doc": {"exact": ev["doc_exact"], "tail": ev["doc_tail"]},
                "ci_recheck": ev.get("ci", {}),
            },
            "candidate_truth": ev["candidate_qualified"],
            "project_defined_at": ps.defined.get(name, ""),
        }
        if blacklist_hit:
            rec["blacklist"] = {"truth": BLACKLIST[name][0], "origin": BLACKLIST[name][1],
                                "mode": BLACKLIST[name][2]}
        if opts["only_code"] and not rec["live_code"] and sev == "high":
            n_skipped_noncode += 1
            continue        # 只在字符串/注释里出现：不入门禁，但必须计数报告（不静默消失）
        if cat == "in_case":
            lows.append({"name": name, "occurrences": rec["occurrences"]})
        else:
            if cat == "project_defined":
                n_projdef += 1
            findings.append(rec)
    # 裸臆造名（纯名单命中，不做存在性推断）
    if not opts["no_bare"]:
        for nm, rec in sorted(ps.bare.items()):
            truth, origin = BARE_FABRICATED[nm]
            findings.append({
                "name": nm, "severity": "high", "category": "blacklist_bare",
                "reason": "命中裸名臆造黑名单（不带前缀的已知臆造 displayable/ATL 属性名）"
                          + ("；真身：%s" % truth if truth else "；真身未核实，不得臆测"),
                "occurrences": rec["count"], "sites": {"code": rec["code"], "string": 0,
                                                      "comment": 0},
                "live_code": rec["code"] > 0,
                "match": "blacklist_only", "first_hits": rec["hits"],
                "channels": {}, "candidate_truth": [], "project_defined_at": "",
                "blacklist": {"truth": truth, "origin": origin},
            })
    counts = {"names": len(ps.names), "high": 0, "medium": 0,
              "low_in_case": len(lows), "low_project_defined": n_projdef,
              "high_blacklist": 0, "high_untraced": 0, "high_bare": 0,
              "skipped_non_code_high": n_skipped_noncode}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
        if f["severity"] == "high":
            cat = f["category"]
            if cat == "blacklist_bare":
                counts["high_bare"] += 1
            elif cat == "untraced":
                counts["high_untraced"] += 1
            else:
                counts["high_blacklist"] += 1
    return {
        "ok": True,
        "tool": TOOL,
        "version": VERSION,
        "target": str(Path(target).resolve()),
        "sdk": str(idx.root.resolve()),
        "scanned_files": len(ps.files),
        "counts": counts,
        "findings": findings,
        "low_in_case": lows if opts["list_low"] else "（省略，加 --list-low 展开）",
        "corpus": {
            "build_seconds": idx.build_seconds,
            "channels": [{"key": c.key, "label": c.label, "files": c.files, "chars": c.chars,
                          "raw_chars": c.raw_chars, "idents": len(c.idents), "chains": len(c.chains)}
                         for c in idx.channels],
            "binary_channels_excluded": [".rpyc", ".rpymc", ".pyc", ".so", ".dll"],
        },
        "caveats": [
            "末段标识符判定是全库级的：某词只要在 SDK 任一处出现过就不判高（宁漏报不误报），"
            "铁证级检出依赖黑名单，黑名单之外的臆造名以中危形式呈现",
            "名字级扫描不区分「把假名当 API 用」与「在字符串/注释里讨论假名」，"
            "只能按 code/string/comment 分类交给人判（live_code 字段）；CI 可用 --only-code",
            "只读闸门：未跑任何引擎动作（不 lint、不 translate、不 test），未改被分析文件一个字节",
            "存在性随引擎版本变化：换 SDK 版本后须重跑 --selftest 的黑名单新鲜度检查",
        ],
    }


def ci_recheck_hit(ev):
    ci = ev.get("ci") or {}
    for _k, v in ci.items():
        if v.get("full", 0) or v.get("tail", 0):
            return True
    return False


# --------------------------------------------------------------------------
def render_report(res, controls):
    """高/中/低分级中文报告（走 stderr，不落仓库）。"""
    out = []
    c = res.get("counts") or {}
    out.append("=" * 72)
    out.append("防编造闸门报告 —— %s" % TOOL)
    out.append("=" * 72)
    out.append("被分析工程：%s" % res["target"])
    out.append("SDK 语料：%s" % res["sdk"])
    for ch in res["corpus"]["channels"]:
        out.append("  通道 %-4s 文件 %-4d 字符 %-9d（原件 %-9d）标识符 %-6d 点号链 %d" % (
            ch["key"], ch["files"], ch["chars"], ch["raw_chars"], ch["idents"], ch["chains"]))
    out.append("  排除的二进制通道：%s（不得用于证否）"
               % "、".join(res["corpus"]["binary_channels_excluded"]))
    out.append("")
    out.append("抽名总数 %s ｜ 高危 %s ｜ 中危 %s ｜ 低危（完全在案）%s ｜ 项目自定义 %s" % (
        c.get("names"), c.get("high"), c.get("medium"), c.get("low_in_case"),
        c.get("low_project_defined")))
    out.append("  高危构成：黑名单命中 %s ＋ 四通道零踪迹 %s ＋ 裸名黑名单 %s"
               "；仅字符串/注释出处而跳出门禁 %s 条"
               % (c.get("high_blacklist"), c.get("high_untraced"), c.get("high_bare"),
                  c.get("skipped_non_code_high")))
    for sev, title in (("high", "【高危】疑似臆造名，须逐条处置"),
                       ("medium", "【中危】拿不准或可用但未文档化，需人工确认"),
                       ):
        items = [f for f in res["findings"] if f["severity"] == sev]
        out.append("")
        out.append("-" * 72)
        out.append("%s（%d 条）" % (title, len(items)))
        out.append("-" * 72)
        if not items:
            out.append("  （无）")
            continue
        for f in items:
            out.append("  · %s  ×%s  [%s]" % (f["name"], f["occurrences"], f["category"]))
            out.append("      判定：%s" % f["reason"])
            if f["first_hits"]:
                hs = "、".join("%s:%d%s" % (h["file"], h["line"],
                                            {"comment": "（注）", "string": "（串）"}.get(h["site"], ""))
                               for h in f["first_hits"][:4])
                out.append("      出处：%s%s" % (hs, "" if f["live_code"] else "  ※ 本名只出现在字符串/注释里"))
            if f["project_defined_at"]:
                out.append("      项目自定义于：%s" % f["project_defined_at"])
            if f["channels"]:
                chn = f["channels"]
                out.append("      通道：py(全名%s/末段%s) rpy(%s/%s) doc(%s/%s)%s" % (
                    _yn(chn["py"]["exact"]), _yn(chn["py"]["tail"]),
                    _yn(chn["rpy"]["exact"]), _yn(chn["rpy"]["tail"]),
                    _yn(chn["doc"]["exact"]), _yn(chn["doc"]["tail"]),
                    "" if sev == "medium" else "  四通道复核=%s" % _ci_summary(chn.get("ci_recheck"))))
    out.append("")
    out.append("-" * 72)
    out.append("【通道灵敏度·阳性对照】（证明「0 命中」是有灵敏度的 0，不是通道坏了）")
    for k in controls:
        out.append("  %-4s %-32s 全名%s 末段%s → %s" % (
            k["channel"], k["name"], _yn(k["exact"]), _yn(k["tail"]),
            "有灵敏度" if k["sensitive"] else "⚠ 无灵敏度（该通道不可判，本轮不据此下「不存在」结论）"))
    out.append("")
    out.append("【已知局限】")
    for cav in res["caveats"]:
        out.append("  - %s" % cav)
    return "\n".join(out)


def _yn(b):
    return "有" if b else "无"


def _ci_summary(ci):
    if not ci:
        return "未跑（黑名单项按已核实处理，新鲜度见 --selftest）"
    return " ".join("%s:%d/%d" % (k, v.get("full", 0), v.get("tail", 0)) for k, v in ci.items())


# --------------------------------------------------------------------------
FIXTURE_INFECTED_NAMES = [
    "config.save_name_callback", "config.text_cps", "config.max_fps", "renpy.get_image_at",
    "renpy.sprite_cache_purge", "renpy.time",
]
FIXTURE_CLEAN_FORBIDDEN = ("high",)


def run_selftest(args, log):
    """双向自证 + 阳性对照 + 通道灵敏度 + 黑名单新鲜度 + 假绿灯。报不出问题就是假闸。"""
    here = Path(__file__).resolve().parent
    idx = SdkIndex(args["sdk"])
    checks = []
    log("=== 自证开始 ===")
    idx.build(log)

    # 0. 假绿灯：路径不存在必须报错退出
    try:
        analyze(str(here / "__不存在的目录__"), idx, _opts(args, include_tl=False), log)
        checks.append(("假绿灯：不存在的路径必须报错", False, "analyze() 未抛异常"))
    except (FileNotFoundError, RuntimeError) as e:
        checks.append(("假绿灯：不存在的路径必须报错", True, "抛错：%s" % e))

    # 1. 带病夹具必须报高危
    inf = _analyze_dir(str(here / "fixtures" / "infected"), idx, args, log)
    if not inf.get("ok"):
        checks.append(("带病夹具可分析", False, str(inf.get("error"))))
    else:
        got = {f["name"] for f in inf["findings"] if f["severity"] == "high"}
        missing = [n for n in FIXTURE_INFECTED_NAMES if n not in got]
        bare_got = {f["name"] for f in inf["findings"] if f["category"] == "blacklist_bare"}
        ok_bare = "Pixelate" in bare_got and "Flash" in bare_got
        checks.append(("带病夹具：植入的已知臆造名全部报高危",
                       not missing and ok_bare,
                       "报出高危 %d 条；漏 %s；裸名 Pixelate/Flash %s" % (
                           len(got), missing or "无", "命中" if ok_bare else "未命中")))

    # 2. 合规夹具必须零报高危
    cln = _analyze_dir(str(here / "fixtures" / "clean"), idx, args, log)
    if not cln.get("ok"):
        checks.append(("合规夹具可分析", False, str(cln.get("error"))))
    else:
        bad = [f["name"] for f in cln["findings"] if f["severity"] in FIXTURE_CLEAN_FORBIDDEN]
        checks.append(("合规夹具：零高危（不误杀真名字）", not bad,
                       "高危 %d 条 %s；中危 %s 条；在案 %s 条" % (
                           len(bad), bad or "", cln["counts"]["medium"], cln["counts"]["low"])))

    # 3. 阳性对照 / 通道灵敏度
    ctrl = [check_control(idx, k, n) for k, n in POSITIVE_CONTROLS]
    blind = [c for c in ctrl if not c["sensitive"]]
    checks.append(("阳性对照：每条通道对已知存在的名字都有灵敏度", not blind,
                   "%d 条对照，无灵敏度 %s" % (len(ctrl), [b["channel"] + ":" + b["name"] for b in blind] or "0")))

    # 4. 黑名单新鲜度：名单里的名字若在 SDK 精确命中，说明黑名单已失效（会误报）
    #    mode="call" 的项跳过：它的名字本身在语料里存在是已知事实，臆造的只是调用形式
    stale = []
    skipped_call = 0
    for n in sorted(BLACKLIST):
        if BLACKLIST[n][2] == "call":
            skipped_call += 1
            continue
        ev = idx.lookup(n)
        if ev["exact_hit"]:
            stale.append(n)
    checks.append(("黑名单新鲜度：名单项在 8.5.3 语料里仍零精确命中", not stale,
                   "%d 名（跳 call 形式项 %d 名），失效 %s" % (len(BLACKLIST), skipped_call, stale or "0")))

    # 5. 中危档必须有产出（证明「文档无但源码有」这条判据真的在工作，不是摆设）
    mid = _lookup_expect(idx, "config.overlay_functions")
    checks.append(("中危档判据在案：H.1b 名 config.overlay_functions 应判「源码有文档无」",
                   mid == "src_only", "实测归类 %s" % mid))

    # 6. 裸名通道：合规夹具里若没有裸名，不得凭空报出
    bare_clean = [f["name"] for f in (cln.get("findings") or []) if f["category"] == "blacklist_bare"]
    checks.append(("合规夹具：裸名黑名单零误报", not bare_clean, str(bare_clean or "无")))

    # 7. call 形式黑名单项的辨别力：同一名字，加括号→高危，不加括号→不得升高危
    def _cat(res, name):
        for f in (res.get("findings") or []):
            if f["name"] == name:
                return "%s/%s" % (f["severity"], f["category"])
        return "未报出"
    inf_t = _cat(inf, "renpy.time")
    cln_t = _cat(cln, "renpy.time")
    checks.append(("call 形式判别：renpy.time() 升高危，不加括号不得升高危",
                   inf_t.startswith("high") and not cln_t.startswith("high"),
                   "带括号=%s ／ 不带括号=%s（后者因名字在 .rpy 通道精确存在，落中危「源码有文档无」，"
                   "不属臆造名处理）" % (inf_t, cln_t)))

    ok = all(c[1] for c in checks)
    log("=== 自证结束：%s ===" % ("全部通过" if ok else "有未通过项"))
    return {
        "ok": ok,
        "tool": TOOL,
        "version": VERSION,
        "mode": "selftest",
        "sdk": str(idx.root.resolve()),
        "corpus": {"build_seconds": idx.build_seconds,
                   "channels": [{"key": c.key, "label": c.label, "files": c.files, "chars": c.chars,
                                 "raw_chars": c.raw_chars, "idents": len(c.idents),
                                 "chains": len(c.chains)} for c in idx.channels]},
        "checks": [{"name": n, "pass": p, "detail": d} for n, p, d in checks],
        "positive_controls": ctrl,
        "counts": {"checks": len(checks), "passed": sum(1 for c in checks if c[1])},
        "blacklist_size": len(BLACKLIST),
        "bare_blacklist_size": len(BARE_FABRICATED),
    }


def _lookup_expect(idx, name):
    ev = idx.lookup(name)
    sev, cat, _r = grade(name, ev, idx, name in BLACKLIST, False)
    return cat


def _opts(args, **over):
    o = dict(args)
    o.update(over)
    return o


def _analyze_dir(path, idx, args, log):
    return analyze(path, idx, _opts(args, list_low=True), log)


# --------------------------------------------------------------------------
def build_parser():
    ap = argparse.ArgumentParser(
        prog=TOOL, description="Ren'Py 臆造 API 名只读防编造闸门（U3）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="退出码：0 干净 / 2 有门禁级别以上发现 / 1 工具自身错误（含路径不存在）")
    ap.add_argument("target", nargs="?", help="工程根 | game 目录 | 单个 .rpy 文件")
    ap.add_argument("--sdk", default=DEFAULT_SDK or _default_sdk())
    ap.add_argument("--json-out", default="")
    ap.add_argument("--report-out", default="")
    ap.add_argument("--include-tl", action="store_true")
    ap.add_argument("--only-code", action="store_true",
                    help="只在字符串/注释里出现的高危不计入门禁（条数仍报）")
    ap.add_argument("--fail-on", choices=["high", "medium", "none"], default="high")
    ap.add_argument("--no-bare", action="store_true")
    ap.add_argument("--list-low", action="store_true")
    ap.add_argument("--no-engine-caps", dest="engine_caps", action="store_false", default=True)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--version", action="store_true")
    return ap


def emit(res, args):
    txt = json.dumps(res, ensure_ascii=False, indent=1)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print(txt)
    if args.json_out:
        p = Path(args.json_out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt, encoding="utf-8")
        eprint("[gate] JSON 已落盘：%s" % p)


def fail(msg):
    emit({"ok": False, "tool": TOOL, "version": VERSION, "error": msg}, ArgsLite())
    return 1


class ArgsLite:
    json_out = ""


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(argv)
    log = (lambda m="": eprint(m)) if not args.quiet else (lambda m="": None)
    if args.version:
        emit({"ok": True, "tool": TOOL, "version": VERSION}, ArgsLite())
        return 0

    opts = {"include_tl": args.include_tl, "no_bare": args.no_bare,
            "list_low": args.list_low, "engine_caps": args.engine_caps, "sdk": args.sdk,
            "only_code": args.only_code}

    if args.selftest:
        res = run_selftest(opts, log)
        emit(res, args)
        if args.report_out:
            Path(args.report_out).parent.mkdir(parents=True, exist_ok=True)
            lines = ["自证结果：%s" % ("PASS" if res["ok"] else "FAIL")]
            lines += ["  [%s] %s —— %s" % ("✅" if c["pass"] else "❌", c["name"], c["detail"])
                      for c in res["checks"]]
            Path(args.report_out).write_text("\n".join(lines), encoding="utf-8")
        return 0 if res["ok"] else 2

    if not args.target:
        return fail("缺少目标路径参数（工程根 | game 目录 | .rpy 文件）")
    if not Path(args.target).exists():
        return fail("目标路径不存在：%s（防假绿灯：路径打错不会静默返回 0 问题）" % args.target)

    try:
        idx = SdkIndex(args.sdk)
        log("[gate] 建索引：%s" % idx.root)
        idx.build(log)
        res = analyze(args.target, idx, opts, log)
    except (FileNotFoundError, RuntimeError) as e:
        return fail(str(e))

    if not res.get("ok"):
        emit(res, args)
        return 1

    controls = [check_control(idx, k, n) for k, n in POSITIVE_CONTROLS]
    res["positive_controls"] = controls
    threshold = {"high": 3, "medium": 2, "none": 4}[args.fail_on]
    hit_gate = any(SEV_ORDER[f["severity"]] >= threshold for f in res["findings"])
    res["fail_on"] = args.fail_on
    res["gate_hit"] = hit_gate
    res["exit_code"] = 2 if hit_gate else 0

    if not args.quiet:
        eprint("")
        eprint(render_report(res, controls))
    emit(res, args)
    if args.report_out:
        p = Path(args.report_out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(render_report(res, controls), encoding="utf-8")
        eprint("[gate] 报告已落盘：%s" % p)
    log("[gate] 高危 %s / 中危 %s / 在案 %s → 退出码 %d" % (
        res["counts"]["high"], res["counts"]["medium"], res["counts"]["low"], res["exit_code"]))
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
