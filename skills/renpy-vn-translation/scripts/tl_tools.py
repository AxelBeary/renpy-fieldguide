# -*- coding: utf-8 -*-
"""tl 安全编辑工具库（用户级通用，随 renpy-vn-translation 技能分发）。

来历：2026-08-26 Jigsaw 巡检批两起事故——①机械清理把 4 空格缩进当双空格压掉；
②整行替换漏掉缩进被闸门逮住。本库把"按块取行/替换/防线检查"做成带内建
防线的公共件，主线程与子代理施工一律从这里取，不再临时手敲。

核心防线：
1. put_block_line 自动保留原行缩进（传入内容可带可不带缩进，一律归一到原缩进）；
2. 替换前验唯一性（count 断言），替换后验"顶格译文行"不存在；
3. 占位符 {…}/[…] 前后数量一致性校验（tag_balance）；
4. 码点工具（codepoints），泰文等组合字符判定必须码点级。

路径无关：纯文本处理库，不依赖任何项目结构，任何 Ren'Py tl 文件可用。

用法：
    from tl_tools import read_tl, write_tl, trans_line, put_block_line, swap, tag_balance
"""
import re

ELL = "\u2026"


def read_tl(path):
    # newline=""：关闭通用换行翻译，CRLF 原样保留。
    # 2026-09-11 修：旧版用默认文本模式读，\r\n 被吃成 \n，而 write_tl 用 newline="" 写回不还原
    # → 一次 read/write 往返就把整个 CRLF 文件压成 LF-only（实证事故：pt_BR 三个 tl 文件）。
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write_tl(path, text):
    # 显式 newline=""：防 Windows 文本模式把 \n 翻成 \r\n 再叠加（实战出过 \r\r\n 事故）
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def trans_line(text, lang, blk):
    """取 translate 块的译文行（跳过注释行），原样返回（含缩进，**不含行尾 EOL**）。

    CRLF 与 LF 文件均可用：块头后的空行匹配 \r?\n\r?\n，候选行剔掉尾部 \r。
    返回值不带 EOL，故 put_block_line 的 replace 不会误伤行尾。
    """
    m = re.search(r"translate " + lang + r" " + re.escape(blk) + r":.*?\r?\n\r?\n((?:[ \t]+.*\n)+)",
                  text, re.S)
    assert m, f"block not found: {lang} {blk}"
    for x in m.group(1).split("\n"):
        x = x.rstrip("\r")          # CRLF 文件：剥掉行尾 \r
        if x.strip() and not x.strip().startswith("#"):
            return x
    raise AssertionError(f"no trans line: {lang} {blk}")


def put_block_line(text, lang, blk, new_content, tag=""):
    """整行替换指定块的译文行。
    new_content 可带可不带缩进：一律剥掉重写为原行缩进（防线①）。
    替换前验唯一、替换后验无顶格译文行（防线②）。
    """
    old = trans_line(text, lang, blk)
    indent = old[: len(old) - len(old.lstrip())]
    new = indent + new_content.lstrip()
    assert text.count(old) == 1, f"{tag} {blk}: old not unique"
    assert new != old, f"{tag} {blk}: no change"
    t = text.replace(old, new)
    bad = top_level_dialog_lines(t)
    assert not bad, f"{tag} {blk}: top-level lines created: {bad[:3]}"
    return t


def swap(text, old, new, tag=""):
    """全文唯一替换（适合行内锚点）。"""
    assert text.count(old) == 1, f"{tag}: expect 1, got {text.count(old)} for {old[:40]!r}"
    return text.replace(old, new)


def top_level_dialog_lines(text):
    """返回顶格（无缩进）的可疑译文行号列表。
    合法顶格：translate 头/注释/strings:/结构行；其余带引号的顶格行＝缩进被破坏。"""
    bad = []
    for i, ln in enumerate(text.split("\n"), 1):
        if not ln or ln.startswith(("#", "translate ", "label ", "init ", "define ",
                                     "style ", "python ", "strings:", "image ", "screen ")):
            continue
        if ln[:1] not in (" ", "\t") and '"' in ln:
            bad.append(i)
    return bad


def tag_balance(old, new):
    """占位符一致性：{…} 与 […] 的种类计数前后一致（{w}/{size=-8}/[name] 等）。"""
    pat = re.compile(r"\{[^{}]*\}|\[[^\[\]]*\]")
    a = sorted(pat.findall(old))
    b = sorted(pat.findall(new))
    return a == b


def codepoints(s):
    """返回码点序列（十六进制），组合字符拼写判定用。"""
    return [hex(ord(c)) for c in s]


def extract(source, start, end=None, occur=1):
    """从文档提取锚点间字形（供码点安全的词形提取；找不到报 AssertionError）。"""
    i = -1
    for _ in range(occur):
        i = source.find(start, i + 1)
        assert i >= 0, f"anchor not found: {start[:20]!r}"
    i += len(start)
    if end is None:
        return source[i:].split("\n")[0]
    j = source.find(end, i)
    assert j > i, f"end anchor not found: {end[:20]!r}"
    return source[i:j]


def eligible_trans_line(ln):
    """机械批行过滤：只处理译文行/strings new 行，注释/old/块头不碰。"""
    s = ln.lstrip()
    if s.startswith(("#", "translate ", "old ", "strings:", "label ")):
        return False
    return bool(re.match(r'^\s*(?:new\s+"|(?:[\w.]+\s+)?"|")', ln))


# ---------- 自检 ----------
def _selftest():
    sample = (
        'translate xx blk_a:\n\n'
        '    # "原文"\n'
        '    you "译文A"\n\n'
        'translate xx blk_b:\n\n'
        '    "译文B"\n'
    )
    ln = trans_line(sample, "xx", "blk_a")
    assert ln == '    you "译文A"'
    t = put_block_line(sample, "xx", "blk_a", 'you "新译文A"')   # 故意不带缩进
    assert trans_line(t, "xx", "blk_a") == '    you "新译文A"'
    assert not top_level_dialog_lines(t)
    # 防线②验证：顶格译文行必须被检出（模拟缩进被破坏的文件）
    broken = 'translate xx blk_c:\n\n    # "原文"\n"顶格译文"\n'
    assert top_level_dialog_lines(broken) == [4]
    # 防线①验证：非唯一锚点拒绝替换（两个块同文本）
    dup = 'translate xx b1:\n\n    "同文"\n\ntranslate xx b2:\n\n    "同文"\n'
    try:
        swap(dup, '    "同文"', '    "新"', "dup")
        assert False, "should reject non-unique"
    except AssertionError as e:
        assert "dup" in str(e)
    assert tag_balance('a {w} b [name]', 'c {w} d [name]')
    assert not tag_balance('a {w} b', 'a b')
    assert codepoints("ภาษ") == ["0xe20", "0xe32", "0xe29"]
    assert extract("前[词]后", "[", "]") == "词"
    # CRLF 往返安全（2026-09-11 补：旧版正则要求 \n\n，CRLF 文件会直接 AssertionError: block not found）
    crlf = 'translate xx blk_d:\r\n\r\n    # "原文"\r\n    you "译文D"\r\n'
    assert trans_line(crlf, "xx", "blk_d") == '    you "译文D"'
    t3 = put_block_line(crlf, "xx", "blk_d", 'you "新译文D"')
    assert t3 == 'translate xx blk_d:\r\n\r\n    # "原文"\r\n    you "新译文D"\r\n', repr(t3)
    assert not top_level_dialog_lines(t3)
    print("tl_tools selftest PASS")


if __name__ == "__main__":
    _selftest()
