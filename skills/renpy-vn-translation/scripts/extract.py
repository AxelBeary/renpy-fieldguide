# -*- coding: utf-8 -*-
"""renpy-vn-translation 技能：从 tl 文件抽取待翻译条目 → 工作表 JSON

用法: python extract.py <tl_file.rpy> <out.json>
      python extract.py --selftest | --help
工作表格式:
{
  "file": 路径, "lang": 语言, "unparsed_block_lines": [[行号, 原文], ...],
  "blocks": [{"id","speaker","multiline","src":[原文注释行],"current": "str"或["多行"],
              "code_lines":[块内全部译文物理行]}],
  "strings": [{"i":序号,"old","comment","current"}]
}

两条 2026-10-02 交叉辩论 Round C 的修正（本文件是 verify.py 的解析事实源，改这里必同步跑 verify）：

  R1 块头正则放宽 ＋ **未解析登记**（反方格2 D9，🔴 真缺陷）
     旧 `^translate\\s+(\\S+)\\s+(strings|[\\w.]+)\\s*:\\s*$` 要求顶格、块名限 `[\\w.]`、
     行尾必须是冒号。对手写或第三方工具产出的 tl，三种常见形态被**整块静默跳过**：
     ①块名含 `\\w` 之外的字符（`my-id`）②块头带尾随注释（`translate xx_XX strings:  # x`）
     ③translate 行有缩进。后果：下游 `verify.py` 数出 0 槽 ⇒ 报 `RESULT: PASS`、退出码 0，
     即「权威完成度闸门对它解析不了的内容伪造通过」，正面违反本仓「不得静默放过未知」。
     现：字符类放宽到 `[^\\s:]+`、允许缩进与尾随注释；仍解析不上的「看着像块头」的行
     原样记进 `unparsed_block_lines`（行号＋原文），由 verify 计入 FAIL。

  R2 块内按序全量分流（反方格1 D-B，🔴 假绿）
     旧写法只把块首**连续**的 `#` 行当源注释，其后的 `#` 行被划进译文区、再被
     `startswith('#')` 过滤丢弃 ⇒ 「注释/译文交错」的块里第二句的源文彻底丢失，
     2 句只数 1 槽、次句的逐字节预填被当成已译放行。
     现：块体内 `#` 行一律按序进 `src`（是否真是源语句由 verify 按形状与说话人配对判），
     非 `#` 非空行一律按序进 `code_lines`。引擎生成的分组形态与人修的交错形态
     因此得到同一组有序列表。

⚠ 与 `vn-localization-audit/scripts/mech_scan.py` 各有一套块头正则，改动必须两边对齐
  （两份实现哪些形态结论相反，见 mech_scan 顶部「覆盖面不等价」清单）。
"""
import argparse
import io
import json
import os
import re
import sys

# 块头：允许缩进、块名不限字符类（`[^\s:]+`）、行尾允许尾随注释。
BLOCK_RE = re.compile(r'^\s*translate\s+(\S+)\s+([^\s:]+)\s*:\s*(?:#.*)?$')
# 「看着像块头」的启发式：解析不上的它必须被登记，不能当普通行跳过。
TRANSLATE_HINT_RE = re.compile(r'^\s*translate\s+\S')


def read_norm(path):
    """读字节并返回 (归一文本, bom, crlf)。

M8 配套：混族文件（CRLF 与 LF 并存）无法逐字节保真——本函数照旧归一到主族，
但向 stderr 打 WARN 显式声明改族，不再静默（红队核验：静默改行尾违反反面纪律）。
"""
    b = io.open(path, 'rb').read()
    bom = b.startswith(b'\xef\xbb\xbf')
    crlf_n = b.count(b'\r\n')
    lf_only = b.count(b'\n') - crlf_n
    if crlf_n and lf_only:
        sys.stderr.write('WARN read_norm: mixed line-ending family crlf=%d lf=%d in %s '
                         '(normalized to majority family, bytes NOT preserved)'
                         % (crlf_n, lf_only, path) + chr(10))
    crlf = crlf_n > 0 and crlf_n >= lf_only
    s = b.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')
    return s, bom, crlf


def cut_comment(line):
    """剪掉字符串**外**的尾随注释（与 verify.py 的 strip_trailing_comment 同口径）。
    2026-10-02 反方格3 D1：old/new 行尾注释里带英文双引号时，按"首到尾引号"取内容
    会把注释吞进译文 ⇒ strings 通道真未译被报成已译（假绿）。"""
    out = []
    in_str = False
    i = 0
    n = len(line)
    while i < n:
        c = line[i]
        if in_str:
            if c == '\\':
                out.append(line[i:i + 2])
                i += 2
                continue
            if c == '"':
                in_str = False
            out.append(c)
        elif c == '"':
            in_str = True
            out.append(c)
        elif c == '#':
            break
        else:
            out.append(c)
        i += 1
    return ''.join(out).rstrip()


def split_quoted(line):
    first = line.index('"')
    last = line.rindex('"')
    return line[:first + 1], line[first + 1:last], line[last:]


def collect_block(lines, bid, a, b, entries):
    """按序分流（R2）：块体内 `#` 行全部进 src 候选，其余非空行全部进 code_lines。"""
    src_idx, trans_idx = [], []
    for k in range(a, b):
        s = lines[k].strip()
        if s == '':
            continue
        if s.startswith('#'):
            src_idx.append(k)
        else:
            trans_idx.append(k)
    src = [lines[t] for t in src_idx]
    entry = {'kind': 'block', 'id': bid, 'src': src, 'speaker': None,
              'multiline': False, 'current': None,
              # 2026-10-02 加（回馈 P0-1/P1-4）：块内**全部**译文物理行（去缩进）。
              # 一个 translate 块可以装多条语句（[SDK:translation/__init__.py:337-389]
              # create_translate 收到的 block 就是语句列表），而 current 只反映首句——
              # 只看首句会把"首句已译、次句仍是预填源文"的块判成已译（假绿）。
              'code_lines': [lines[t].strip() for t in trans_idx]}
    if trans_idx:
        first = lines[trans_idx[0]]
        sp = re.match(r'^\s*(\w+)\s+(?=")', first)
        entry['speaker'] = sp.group(1) if sp else None
        entry['multiline'] = '"""' in first
        if entry['multiline']:
            p = first.index('"""')
            last = lines[trans_idx[-1]]
            q = last.rindex('"""')
            vals = [first[p + 3:]]
            vals += [lines[t] for t in trans_idx[1:-1]]
            if len(trans_idx) > 1:
                vals.append(last[:q])
            else:
                vals = [vals[0][:vals[0].rindex('"""')] if '"""' in vals[0] else vals[0]]
            entry['current'] = vals
        else:
            # pass 静默块等无引号语句：记为空译文，不崩溃（2026-08-24 修复）
            entry['current'] = split_quoted(first)[1] if '"' in first else ''
    entries.append(entry)


def collect_strings(lines, a, b, entries):
    comment, old, seq = '', '', 0
    for k in range(a, b):
        s = lines[k].strip()
        if s.startswith('#'):
            comment = s
        elif s.startswith('old '):
            old = cut_comment(s[4:].strip())
        elif s.startswith('new '):
            new = cut_comment(s[4:].strip())
            cur = split_quoted(new)[1] if '"' in new else None
            entries.append({'kind': 'strings', 'i': seq, 'old': old,
                            'comment': comment, 'current': cur})
            seq += 1
            old, comment = '', ''


def parse(lines):
    """返回 (语言, 条目列表, 未解析块头行列表 [[行号, 原文], ...])。

    第三项是防假绿的**诚实信号**（R1）：看着像 `translate` 块头却匹配不上 BLOCK_RE 的行
    原样带出，由调用方判 FAIL——绝不静默丢块后报「0 个问题」。
    """
    entries, n, i, lang, unparsed = [], len(lines), 0, None, []
    while i < n:
        m = BLOCK_RE.match(lines[i])
        if not m:
            if TRANSLATE_HINT_RE.match(lines[i]) and not lines[i].strip().startswith('#'):
                unparsed.append([i + 1, lines[i].strip()])
            i += 1
            continue
        lang, name = m.group(1), m.group(2)
        j = i + 1
        while j < n and not BLOCK_RE.match(lines[j]) and not lines[j].startswith('#'):
            j += 1
        if name == 'strings':
            collect_strings(lines, i + 1, j, entries)
        else:
            collect_block(lines, name, i + 1, j, entries)
        i = j
    return lang, entries, unparsed


def sheet(tl_path):
    """读文件并出工作表 dict（供 verify.py 与外部调用方共用）。"""
    text, _, _ = read_norm(tl_path)
    lang, entries, unparsed = parse(text.split('\n'))
    out = {'file': tl_path, 'lang': lang, 'unparsed_block_lines': unparsed,
           'blocks': [e for e in entries if e['kind'] == 'block'],
           'strings': [e for e in entries if e['kind'] == 'strings']}
    for e in out['blocks']:
        e.pop('kind', None)
    for e in out['strings']:
        e.pop('kind', None)
    return out


SELFTEST_CASES = [
    # (夹具名, 文件正文, 断言(blk, stn), 说明)  断言统一收（块列表, strings 列表）
    ('grouped_two_stmts',
     'translate xx_XX d1:\n\n'
     '    # e "第一句。"\n    # e "第二句。"\n'
     '    e "one."\n    e "two."\n\n',
     lambda blk, st: len(blk[0]['src']) == 2 and len(blk[0]['code_lines']) == 2,
     '引擎分组形态：两条源注释＋两条译文行都要按序拿到'),
    ('interleaved_two_stmts',
     'translate xx_XX d2:\n\n'
     '    # e "第一句。"\n    e "one."\n'
     '    # e "第二句。"\n    e "two."\n\n',
     lambda blk, st: len(blk[0]['src']) == 2 and len(blk[0]['code_lines']) == 2,
     'R2 交错形态：第二条源注释旧版被丢进译文区再过滤掉＝假绿根因'),
    ('attr_speaker',
     'translate xx_XX d3:\n\n    # w calm "有一句。"\n    w calm "有一句。"\n\n',
     lambda blk, st: len(blk[0]['src']) == 1 and len(blk[0]['code_lines']) == 1,
     'R1/D-A 说话人＋图像属性两段记号：块与槽都要数出来'),
    ('strings_tail_note',
     'translate xx_XX strings:  # 尾随注释\n\n    # 00gui.rpy:1\n'
     '    old "开始"\n    new "开始" # 备注："保留"\n\n',
     lambda blk, st: len(st) == 1 and st[0]['current'] == '开始'
     and '备注' not in st[0]['current'],
     'R1 块头带尾随注释必须识别（旧版整块跳过＝PASS 假绿）；'
     '且 new 的尾注不得混进 payload'),
    ('hyphen_block_id',
     'translate xx_XX my-id:\n\n    # e "中文台词。"\n    e "中文台词。"\n\n',
     lambda blk, st: len(blk) == 1 and blk[0]['id'] == 'my-id',
     'R1 块名含连字符（手写/第三方工具）必须识别，不得静默丢块'),
    ('indented_header',
     '    translate xx_XX d5:\n\n    # e "缩进块头。"\n    e "訳。"\n\n',
     lambda blk, st: len(blk) == 1,
     'R1 缩进的 translate 行也要识别'),
    ('multiline_triple',
     'translate xx_XX d6:\n\n    # e "一整段。"\n    e """第一行\n第二行。"""\n\n',
     lambda blk, st: blk[0]['multiline'] is True and isinstance(blk[0]['current'], list),
     '三引号多行串：multiline 标志与 current 形态'),
]


def _selftest():
    """解析层自检：每条断言都配正对照，证明「识别得到」与「登记得到」两条通道都活着。
    断言条数由本函数当场数出（禁止把数字抄进文档）。"""
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp(prefix='extract-selftest-')
    checks = []
    try:
        blocks_all, strings_all = [], []
        for name, body, pred, why in SELFTEST_CASES:
            p = os.path.join(tmp, name + '.rpy')
            with io.open(p, 'w', encoding='utf-8', newline='') as f:
                f.write(body)
            _lang, entries, unparsed = parse(io.open(p, encoding='utf-8').read().split('\n'))
            blk = [e for e in entries if e['kind'] == 'block']
            strn = [e for e in entries if e['kind'] == 'strings']
            checks.append((why, pred(blk, strn)))
            blocks_all += blk
            strings_all += strn
        # 阳性对照：全部夹具合起来必须真被解析到（防「夹具写错但断言恒真」）
        checks.append((u'七件夹具合计解析出 6 块/1 strings（通道灵敏度阳性对照）',
                       len(blocks_all) == 6 and len(strings_all) == 1))
        # 未解析登记通道必须能命中：给一条看着像块头但残缺的行
        bad = os.path.join(tmp, 'broken.rpy')
        with io.open(bad, 'w', encoding='utf-8', newline='') as f:
            f.write('translate xx_XX\n\n    # e "残缺块头。"\n    e "訳。"\n\n')
        _l, _e, un = parse(io.open(bad, encoding='utf-8').read().split('\n'))
        checks.append((u'解析不上的块头必须进 unparsed_block_lines（不得静默丢块）',
                       len(un) == 1 and un[0][0] == 1))
        # 防假绿契约：路径不存在必须非 0 且给 JSON
        import subprocess
        r = subprocess.run([sys.executable, '-X', 'utf8',
                            os.path.abspath(__file__), os.path.join(tmp, 'nope.rpy'),
                            os.path.join(tmp, 'x.json')],
                           shell=False, capture_output=True, text=True, encoding='utf-8')
        checks.append((u'路径不存在必须退出码非 0 且 stdout 给 ok:false（防假绿）',
                       r.returncode == 2 and '"ok": false' in (r.stdout or '')))
        bad = 0
        print(u'=== extract.py 自检（内置夹具，不依赖任何项目文件）===')
        for label, ok in checks:
            print(u'  [%s] %s' % (u'PASS' if ok else u'FAIL', label))
            if not ok:
                bad += 1
        print(u'  断言 %d 项（本数字由自检当场数出，勿抄进文档）' % len(checks))
        return 1 if bad else 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(
        description='从 tl 文件抽取待翻译条目生成工作表 JSON（只读，不改 tl 文件）')
    ap.add_argument('tl_file', nargs='?', help='要抽取的 tl .rpy 文件')
    ap.add_argument('out_json', nargs='?', help='工作表输出路径')
    ap.add_argument('--selftest', action='store_true',
                    help='跑内置夹具自证解析口径（不碰任何项目文件）')
    args = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if args.selftest:
        sys.exit(_selftest())
    if not args.tl_file or not args.out_json:
        print(json.dumps({'ok': False, 'error': '用法: extract.py <tl_file.rpy> <out.json>'},
                         ensure_ascii=False))
        sys.exit(2)
    if not os.path.isfile(args.tl_file):
        print(json.dumps({'ok': False, 'error': '路径不存在: %s' % args.tl_file},
                         ensure_ascii=False))
        sys.exit(2)
    out = sheet(args.tl_file)
    if out['unparsed_block_lines']:
        # 防假绿：解析不上的块头必须同时走 stderr 响亮报出，光靠 JSON 字段容易被忽略
        sys.stderr.write('WARN unparsed_block_lines=%d in %s\n'
                         % (len(out['unparsed_block_lines']), args.tl_file))
    with io.open(args.out_json, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({'ok': True, 'blocks': len(out['blocks']),
                      'strings': len(out['strings']),
                      'unparsed_block_lines': len(out['unparsed_block_lines']),
                      'out': args.out_json}, ensure_ascii=False))
    if out['unparsed_block_lines']:
        sys.stderr.write('WARN：%d 行看着像 translate 块头却解析不上，原样列在 '
                         'unparsed_block_lines 里（verify.py 会把它们计入失败）\n'
                         % len(out['unparsed_block_lines']))
    sys.exit(0)


if __name__ == '__main__':
    main()
