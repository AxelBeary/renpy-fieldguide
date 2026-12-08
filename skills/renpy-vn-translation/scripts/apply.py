# -*- coding: utf-8 -*-
"""renpy-vn-translation 技能：把译文 JSON 一次性灌回 tl 文件（除译文行外逐字节不变）
用法: python apply.py <tl_file.rpy> <trans.json> [--dry]
                        [--backup DIR] [--audit FILE] [--keep N] [--no-tmp]
trans.json 格式:
{
  "blocks": {"条目id": "译文" 或 ["多行1","多行2",...]},
  "strings": {"序号": "new 行引号内的译文"}
}
多行条目（诗句）的行数必须与原文一致，否则报错拒绝写入。
译文里的双引号必须已转义为 \\"。

写入面护栏（M6，2026-09-07 批 2 施工）：落盘一律走 safewrite.safe_write——
  写前备份 keep-N（默认 5）+ os.replace 原子写 + 写后回读比对（字节数/行尾/BOM/sha256）
  + 校验失败自动从备份回滚 + append-only 审计行。BOM/CRLF 参数化保真由
  safewrite.encode_norm 承担（LF 不会被写成 CRLF、带 BOM 不丢 BOM）。
  备份与审计默认落工程根 AGENTS/artifacts/ 下，绝不落 game/ 与工程根；可用
  --backup/--audit 或环境变量 RVT_BACKUP_DIR/RVT_AUDIT_FILE 指定。
  --no-tmp：不接受原子写在目标目录瞬时出现的毫秒级临时文件时的退路
            （备份 → 直写 → 校验失败回滚）。
M7 拒收：不引入 fcntl 文件锁（Windows 上 import 失败即静默 no-op，永远失效的装饰品），
  详见 safewrite.py 顶部 docstring。
"""
import io, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract import BLOCK_RE, read_norm  # noqa: E402
import safewrite  # noqa: E402  写入面护栏三件套（备份+原子写+回读比对+审计行）


def write_norm(path, s, bom, crlf, backup_dir=None, audit_path=None,
               keep=safewrite.DEFAULT_KEEP, no_tmp=False, meta=None):
    """按 BOM/CRLF 形态编码后走 safewrite 安全落盘（备份+原子写+回读比对+回滚+审计行）。

    编码保真由 safewrite.encode_norm 承担：LF 不写成 CRLF、带 BOM 不丢 BOM。
    返回 safe_write 的结果 dict（ok/status/backup/audit/verify/rolled_back）。
    """
    data = safewrite.encode_norm(s, bom, crlf)
    return safewrite.safe_write(path, data, backup_dir=backup_dir, audit_path=audit_path,
                                keep=keep, no_tmp=no_tmp, meta=meta)


def locate(lines):
    """返回 (blocks: {id: {'trans_idx':[...]}}, strings: [{line_idx, seq}])"""
    blocks, strings, n, i, seq = {}, [], len(lines), 0, 0
    while i < n:
        m = BLOCK_RE.match(lines[i])
        if not m:
            i += 1
            continue
        name = m.group(2)
        j = i + 1
        while j < n and not BLOCK_RE.match(lines[j]) and not lines[j].startswith('#'):
            j += 1
        if name == 'strings':
            for k in range(i + 1, j):
                if lines[k].strip().startswith('new '):
                    strings.append({'line_idx': k, 'seq': seq})
                    seq += 1
        else:
            k = i + 1
            while k < j and lines[k].strip() == '':
                k += 1
            while k < j and lines[k].startswith('    #'):
                k += 1
            while k < j and lines[k].strip() == '':
                k += 1
            trans_idx = []
            while k < j and lines[k].strip() != '':
                trans_idx.append(k)
                k += 1
            blocks[name] = {'trans_idx': trans_idx}
        i = j
    return blocks, strings


def split_quoted(line):
    first = line.index('"')
    last = line.rindex('"')
    return line[:first + 1], line[first + 1:last], line[last:]


def main():
    argv = sys.argv[1:]
    tl_path = trans_path = None
    backup_dir = audit_path = None
    keep = safewrite.DEFAULT_KEEP
    dry = no_tmp = False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--dry':
            dry = True; i += 1; continue
        if a == '--no-tmp':
            no_tmp = True; i += 1; continue
        if a == '--backup' and i + 1 < len(argv):
            backup_dir = argv[i + 1]; i += 2; continue
        if a == '--audit' and i + 1 < len(argv):
            audit_path = argv[i + 1]; i += 2; continue
        if a == '--keep' and i + 1 < len(argv):
            keep = int(argv[i + 1]); i += 2; continue
        if tl_path is None:
            tl_path = a
        elif trans_path is None:
            trans_path = a
        i += 1
    if not tl_path or not trans_path:
        sys.stderr.write('usage: apply.py <tl_file.rpy> <trans.json> [--dry] '
                         '[--backup DIR] [--audit FILE] [--keep N] [--no-tmp]\n')
        sys.exit(2)
    text, bom, crlf = read_norm(tl_path)
    lines = text.split('\n')
    blocks, strings = locate(lines)
    import json
    with io.open(trans_path, 'r', encoding='utf-8') as f:
        trans = json.load(f)
    applied_b, applied_s, errors = 0, 0, []

    for bid, val in (trans.get('blocks') or {}).items():
        if bid not in blocks:
            errors.append('未知条目id: %s' % bid)
            continue
        idx = blocks[bid]['trans_idx']
        if not idx:
            errors.append('条目 %s 无译文行可替换' % bid)
            continue
        first_line = lines[idx[0]]
        multiline = '"""' in first_line
        if multiline:
            if not isinstance(val, list):
                errors.append('%s 是多行条目，需要行数组' % bid)
                continue
            if len(val) != len(idx):
                errors.append('%s 行数不符: 原%d 新%d' % (bid, len(idx), len(val)))
                continue
            p = first_line.index('"""')
            lines[idx[0]] = first_line[:p + 3] + val[0]
            for t, v in zip(idx[1:-1], val[1:-1]):
                lines[t] = v
            last = lines[idx[-1]]
            q = last.rindex('"""')
            lines[idx[-1]] = val[-1] + last[q:]
        else:
            if isinstance(val, list):
                errors.append('%s 是单行条目，不要给数组' % bid)
                continue
            prefix, _, suffix = split_quoted(first_line)
            lines[idx[0]] = prefix + val + suffix
        applied_b += 1

    for key, val in (trans.get('strings') or {}).items():
        seq = int(key)
        hit = [s for s in strings if s['seq'] == seq]
        if not hit:
            errors.append('未知strings序号: %s' % key)
            continue
        line = lines[hit[0]['line_idx']]
        prefix, _, suffix = split_quoted(line)
        lines[hit[0]['line_idx']] = prefix + val + suffix
        applied_s += 1

    if errors:
        print('发现 %d 个错误，未写入:' % len(errors))
        for e in errors[:20]:
            print(' -', e)
        sys.exit(1)
    if dry:
        print('[dry] 将写入 blocks=%d strings=%d' % (applied_b, applied_s))
    else:
        r = write_norm(tl_path, '\n'.join(lines), bom, crlf,
                       backup_dir=backup_dir, audit_path=audit_path,
                       keep=keep, no_tmp=no_tmp,
                       meta={'tool': 'apply.py', 'blocks': applied_b,
                             'strings': applied_s, 'bom': bom, 'crlf': crlf})
        if not r['ok']:
            print('写入失败，已回滚=%s 状态=%s 原因=%s'
                  % (r['rolled_back'], r['status'], r['reason']))
            sys.exit(1)
        print('已写入 blocks=%d strings=%d -> %s' % (applied_b, applied_s, tl_path))
        # ASCII 关键字段（避免 Windows 控制台中文 mojibake 影响判读）
        v = r['verify']
        print('WRITE_OK=True MODE=%s BYTES=%d CRLF=%d BOM=%s'
              % (r['mode'], v['actual_bytes'], v['actual_crlf'], v['actual_bom']))
        print('BACKUP=%s' % (r['backup'] or 'NONE'))
        print('AUDIT=%s' % (r['audit'] or 'NONE'))


if __name__ == '__main__':
    main()
