#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""去 AI 味机械层扫描（只读，不修改任何文件）。

配套 vn-source-polish 的 references/ai-tone-layer.md（v2）。只做脚本能数符号的部分：
句式正则、标点密度、X 级特征计数、语义层候选粗筛。语义判读（规则 10-13）与
人审区（拟人喻体、比喻贴切度）不在本脚本职责内。

输出契约（对齐仓库 CONVENTIONS 第五节）：
  - 结果 JSON 走 stdout，过程日志走 stderr
  - 顶层有 "ok": true/false；参数错误也输出 JSON 并 exit 1
  - 默认只报告，不写任何文件
  - 扫到 0 个文件时 ok=false（防假绿灯）

用法：
  python scripts/scan_ai_tone.py <文件或目录...> [--include-dialogue] [--include-tl]
                                 [--max-hits 20] [--pretty]
"""
import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

TOOL = "vn-source-polish/scan_ai_tone"

try:  # Windows 控制台默认代码页会把中文 JSON 写坏
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

EXTS = {".md", ".txt", ".rpy"}
SKIP_DIRS = {".git", "__pycache__", "cache", "saves", "log"}

HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
TAG = re.compile(r"\{[^{}]*\}")
VAR = re.compile(r"\[[^\[\]]*\]")
QUOTE_DOUBLE = re.compile(r'"((?:[^"\\]|\\.)*)"')
QUOTE_SINGLE = re.compile(r"'([^'\\]*(?:\\.[^'\\]*)*)'")

# ---------------------------------- 规则定义 ----------------------------------

RULES = [
    dict(id=1, name="翻案腔", level="B",
         pat=r"(?:不是|并非|不在于|与其说)[^，。！？\n]{1,20}[，]?(?:而是|而在于|不如说)",
         sug="直接正面下判断，先结论后依据（规则 1）"),
    dict(id=2, name="提示语冒号", level="A",
         pat=r"(?:一句话(?:总结|说|概括)|简单说|总结|结论|核心(?:是|在于)|关键(?:是|在于)"
             r"|重点(?:是)|原因(?:如下|有|在于)|问题(?:是|在于)|答案(?:是)|本质(?:是|上)"
             r"|具体(?:来说|如下)|举例(?:来说))[：:]",
         sug="删提示语直接写内容；前半句承接上文时只换标点（规则 2）"),
    dict(id=3, name="起手式", level="A",
         pat=r"(?:说白了|说穿了|先说结论)[，,]",
         sug="删掉起手式，直接给判断（规则 3）"),
    dict(id=4, name="翻译腔·当…时", level="A",
         pat=r"当[^，。\n]{2,20}时[，,]",
         sug="删「当」和「时」，让从句直接作前一分句（规则 4）"),
    dict(id=4, name="翻译腔·前置话题壳", level="A",
         pat=r"(?:对于[^，。\n]{2,15}来说|对[^，。\n]{2,15}而言|就[^，。\n]{2,15}而言"
             r"|在[^，。\n]{2,12}方面)",
         sug="对象直接放到主语位，删壳子（规则 4）"),
    dict(id=4, name="翻译腔·句首连接词", level="A",
         pat=r"^(?:然而|因此|此外|与此同时)[，,]",
         sug="连接词移到主语后，或换「不过」「其实」（规则 4）"),
    dict(id=4, name="翻译腔·过长前置定语", level="B",
         pat=r"(?:一个|一种|一套|这种|这个)[^，。、；：！？\n]{15,}的[\u4e00-\u9fff]{2,5}",
         sug="拆成两个分句；「的」链连续两个以上同理（规则 4）"),
    dict(id=5, name="顿号罗列过密", level="B",
         pat=r"[^，。！？；：、\n]{1,14}、[^，。！？；：、\n]{1,14}、[^，。！？；：、\n]{1,14}",
         sug="能概括就概括；必须保留时打破其中一项的句法（规则 5）"),
    dict(id=6, name="相邻句结构同款", level="B", pat=None,
         sug="打散其中一句；仅作粗筛，需人工确认是否刻意排比（规则 6）"),
]

X_PATTERNS = [
    ("序数词小标题", "X", r"^#{0,6}\s{0,3}[一二三四五六七八九十][、.]",
     "配对复测反转（人类 8.6% vs AI 4.9%），永不改"),
    ("「这意味着」复述", "X", r"(?:这意味着|这表明|这说明)",
     "配对复测人类更多，永不改"),
    ("空转句引列表", "X", r"^[^，。！？\n]{0,25}[：:]\s*$",
     "配对复测人类高一个量级，永不改"),
    ("概括替代", "X",
     r"(?:显著(?:提升|提高|增长|改善|增加|优势)|大幅(?:提升|增长|提高|改善|下降|减少)"
     r"|明显(?:改善|提升|优势|变化))",
     "对称口径净零（24.7% vs 26.0%），永不改"),
]

SYN_GROUPS = [
    ("使用", "采用", "运用", "利用", "借助"),
    ("方法", "方式", "途径", "路径", "做法"),
    ("提升", "提高", "增强", "强化", "优化"),
    ("显示", "表明", "揭示", "反映", "说明"),
    ("重要", "关键", "核心", "至关重要"),
    ("问题", "难题", "挑战", "困境", "痛点"),
    ("帮助", "协助", "助力", "支持"),
]

RPY_RESERVED = {
    "label", "menu", "jump", "call", "return", "scene", "show", "hide", "play",
    "stop", "queue", "with", "pause", "window", "init", "define", "default",
    "transform", "style", "screen", "image", "translate", "voice", "nvl", "if",
    "elif", "else", "while", "for", "pass", "use", "python", "early", "textbutton",
    "text", "add", "frame", "vbox", "hbox", "grid", "side", "at", "as", "expression",
    "contains", "key", "timer", "bar", "imagebutton", "imagemap", "hotspot",
    "viewport", "fixed", "null", "mousearea", "drag", "draggroup", "on", "event",
    "solid", "camera", "layer", "zorder", "behind", "onlayer", "block", "parallel",
    "choice", "caption", "extend", "layeredimage", "input", "predict", "renpy",
}
NARRATION_SPEAKERS = {"narrator", "centered"}


def log(msg):
    print(msg, file=sys.stderr)


def clean_text(t):
    t = TAG.sub("", t)
    t = VAR.sub("", t)
    t = t.replace("\\n", " ").replace('\\"', '"').replace("\\'", "'")
    return re.sub(r"\s+", " ", t)


QUOTED = re.compile(r"“[^”]*”|「[^」]*」|『[^』]*』|\"[^\"]*\"")


def strip_quoted(t):
    """引文/台词豁免：匹配规则前抹掉引号内容。"""
    return QUOTED.sub(" ", t)


def han_len(t):
    return len(HAN.findall(t))


# ---------------------------------- 取行 ----------------------------------

def iter_rpy(path):
    """产出 (lineno, kind, text)。kind: narration / dialogue。"""
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    in_triple = False
    triple_buf = []
    triple_start = 0
    for i, raw in enumerate(lines, 1):
        s = raw.strip()
        if in_triple:
            if '"""' in s:
                head = s.split('"""')[0]
                if head:
                    triple_buf.append(head)
                text = clean_text(" ".join(triple_buf))
                if text:
                    yield triple_start, "narration", text
                in_triple = False
                triple_buf = []
            else:
                triple_buf.append(s)
            continue
        if not s or s.startswith("#"):
            continue
        if s.startswith('"""'):
            rest = s[3:]
            if '"""' in rest:
                text = clean_text(rest.split('"""')[0])
                if text:
                    yield i, "narration", text
            else:
                in_triple = True
                triple_start = i
                triple_buf = [rest] if rest else []
            continue
        if s.startswith("$"):
            continue
        m = re.match(r"^([A-Za-z_][\w.]*)\s+(.*)$", s)
        speaker, rest = (m.group(1), m.group(2)) if m else (None, s)
        if speaker in RPY_RESERVED:
            continue
        quotes = QUOTE_DOUBLE.findall(rest) or QUOTE_SINGLE.findall(rest)
        if not quotes:
            continue
        text = clean_text(quotes[-1])
        if not text:
            continue
        if speaker is None or speaker in NARRATION_SPEAKERS:
            yield i, "narration", text
        else:
            yield i, "dialogue", text
    if in_triple:
        text = clean_text(" ".join(triple_buf))
        if text:
            yield triple_start, "narration", text


def iter_plain(path):
    """Markdown / txt：只取正文行，跳过标题、列表、表格、引用、代码块。
    空行产出一条 'break'，供上层切段。"""
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    in_fence = False
    for i, raw in enumerate(lines, 1):
        s = raw.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not s:
            yield i, "break", ""
            continue
        if s.startswith(("#", ">", "|", "- ", "* ", "+ ")) or re.match(r"^\d+[.、)]\s", s):
            continue
        text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)
        text = re.sub(r"[*_`~]+", "", text)
        text = clean_text(text)
        if text:
            yield i, "narration", text


def iter_file(path):
    return iter_rpy(path) if path.suffix.lower() == ".rpy" else iter_plain(path)


def collect_files(inputs, include_tl):
    files, skipped_tl = [], 0
    for item in inputs:
        p = Path(item)
        if not p.exists():
            raise FileNotFoundError(str(p))
        if p.is_file():
            if p.suffix.lower() in EXTS:
                files.append(p)
            continue
        for f in sorted(p.rglob("*")):
            if not f.is_file() or f.suffix.lower() not in EXTS:
                continue
            parts = {x.lower() for x in f.parts}
            if parts & SKIP_DIRS or ".git" in parts:
                continue
            if not include_tl and "tl" in parts:
                skipped_tl += 1
                continue
            files.append(f)
    return files, skipped_tl


# ---------------------------------- 扫描 ----------------------------------

def split_sentences(text):
    return [s for s in re.split(r"[。！？；!?;]", text) if han_len(s) >= 4]


def scan(path, include_dialogue):
    res = dict(hits=[], x_hits=[], stat=dict(narration=0, dialogue=0, han=0,
                                               sents=[], paragraphs=0))
    para = []
    paras = []
    prev_kind = None

    def flush_para():
        nonlocal para
        if para:
            res["stat"]["paragraphs"] += 1
            paras.append(para)
            para = []

    for lineno, kind, text in iter_file(path):
        if kind == "break":
            flush_para()
            prev_kind = None
            continue
        if kind == "dialogue":
            res["stat"]["dialogue"] += 1
            if not include_dialogue:
                flush_para()
                prev_kind = kind
                continue
        else:
            res["stat"]["narration"] += 1

        res["stat"]["han"] += han_len(text)
        if kind == "narration":
            sents = split_sentences(text)
            res["stat"]["sents"].extend((lineno, s) for s in sents)
            if prev_kind != "narration":
                flush_para()
            para.append((lineno, text))
            # .rpy 每条旁白是一段；md/txt 按空行切段
            if path.suffix.lower() == ".rpy":
                flush_para()

        match_text = strip_quoted(text)
        for rule in RULES:
            if rule["pat"] is None:
                continue
            if re.search(rule["pat"], match_text):
                res["hits"].append(dict(file=str(path), line=lineno, rule=rule["id"],
                                        name=rule["name"], level=rule["level"],
                                        text=text[:160], suggestion=rule["sug"]))
        for name, level, pat, why in X_PATTERNS:
            if re.search(pat, match_text):
                res["x_hits"].append(dict(file=str(path), line=lineno, rule=name,
                                          level=level, text=text[:160], note=why))
        prev_kind = kind

    flush_para()

    # 相邻句同款粗筛：连续两句前两字相同
    sents = res["stat"]["sents"]
    for (_, a), (line_b, b) in zip(sents, sents[1:]):
        if han_len(a) >= 4 and han_len(b) >= 4 and a[:2] == b[:2]:
            res["hits"].append(dict(file=str(path), line=line_b, rule=6, name="相邻句结构同款",
                                    level="B", text=(a[:60] + " ／ " + b[:60]),
                                    suggestion=RULES[-1]["sug"]))

    # 语义层候选：同义重命名（规则 10）
    for block in paras:
        joined = "".join(t for _, t in block)
        for group in SYN_GROUPS:
            used = [w for w in group if w in joined]
            if len(used) >= 2:
                line_no = next((ln for ln, t in block if any(w in t for w in used)), block[0][0])
                res["hits"].append(dict(file=str(path), line=line_no, rule=10,
                                        name="同义重命名·候选", level="SEM",
                                        text=joined[:160],
                                        suggestion="候选词：" + "／".join(used) +
                                                   "；确认是否同指一个概念，统一回原名词（规则 10）"))
    return res


def main():
    ap = argparse.ArgumentParser(description="去 AI 味机械层扫描（只读）")
    ap.add_argument("paths", nargs="+", help="文件或目录（.md/.txt/.rpy）")
    ap.add_argument("--include-dialogue", action="store_true", help="连台词一起扫（默认豁免）")
    ap.add_argument("--include-tl", action="store_true", help="扫描游戏 tl 翻译目录（默认跳过）")
    ap.add_argument("--max-hits", type=int, default=20, help="每条规则最多列出命中数（默认 20）")
    ap.add_argument("--pretty", action="store_true", help="缩进输出")
    args = ap.parse_args()

    try:
        files, skipped_tl = collect_files(args.paths, args.include_tl)
    except FileNotFoundError as e:
        print(json.dumps({"ok": False, "tool": TOOL, "error": f"路径不存在：{e}"},
                         ensure_ascii=False), file=sys.stdout)
        return 1

    if not files:
        print(json.dumps({"ok": False, "tool": TOOL, "error": "未扫到任何 .md/.txt/.rpy 文件",
                          "scanned": 0}, ensure_ascii=False), file=sys.stdout)
        return 1

    log(f"[scan] {len(files)} 个文件，跳过 tl {skipped_tl} 个")

    all_hits, all_x = [], []
    total = dict(files=0, narration=0, dialogue=0, han=0, paragraphs=0)
    all_sents = []
    for f in files:
        r = scan(f, args.include_dialogue)
        all_hits.extend(r["hits"])
        all_x.extend(r["x_hits"])
        total["files"] += 1
        for k in ("narration", "dialogue", "han", "paragraphs"):
            total[k] += r["stat"][k]
        all_sents.extend([s for _, s in r["stat"]["sents"]])

    han = max(total["han"], 1)
    # 密度从原始叙述文本重算，避免用截断文本
    raw_text = []
    for f in files:
        for _, kind, text in iter_file(f):
            if kind == "narration" or (args.include_dialogue and kind == "dialogue"):
                raw_text.append(text)
    joined = "".join(raw_text)
    density = {
        "dash_per_1000": round(joined.count("——") * 1000 / han, 2),
        "semicolon_per_1000": round(joined.count("；") * 1000 / han, 2),
        "enumeration_comma_per_1000": round(joined.count("、") * 1000 / han, 2),
    }

    lens = [han_len(s) for s in all_sents if han_len(s) >= 4]
    cv = None
    if len(lens) >= 3:
        mean = sum(lens) / len(lens)
        var = sum((x - mean) ** 2 for x in lens) / len(lens)
        cv = round((var ** 0.5) / mean, 2) if mean else None

    from collections import Counter
    by_rule = Counter(f"{h['rule']} {h['name']}" for h in all_hits)
    trimmed, seen = [], Counter()
    for h in all_hits:
        key = f"{h['rule']} {h['name']}"
        if seen[key] < args.max_hits:
            trimmed.append(h)
        seen[key] += 1
    for h in trimmed:
        h["rule_total"] = seen[f"{h['rule']} {h['name']}"]

    out = {
        "ok": True,
        "tool": TOOL,
        "mode": "report-only",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "scope": {"files": [str(f) for f in files], "skipped_tl": skipped_tl},
        "stats": {
            "files": total["files"],
            "narration_lines": total["narration"],
            "dialogue_lines": total["dialogue"],
            "han_chars": total["han"],
            "paragraphs": total["paragraphs"],
            "sentences": len(all_sents),
            "sentence_len_cv": cv,
        },
        "density_per_1000": density,
        "hits_by_rule": dict(by_rule),
        "hits": trimmed,
        "x_hits": all_x[: max(args.max_hits, 1) * max(len(X_PATTERNS), 1)],
        "x_counts": dict(Counter(h["rule"] for h in all_x)),
        "notes": [
            "脚本只覆盖机械层；规则 10-13 的语义判读、规则 7/9 的人审与降级项不在本脚本内。",
            "正则命中不等于语义确诊：先抽样看 20 条命中，再看计数（元纪律）。",
            "研究显著 ≠ 本篇显著；不得据倍率断言作者是 AI。",
            "X 区特征命中也不得改写。",
        ],
    }
    print(json.dumps(out, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
