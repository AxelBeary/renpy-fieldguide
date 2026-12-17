# -*- coding: utf-8 -*-
"""renpy-vn-translation 技能：校验 tl 文件的**结构保真**与**翻译完成度**

用法: python verify.py <tl_file.rpy> [--same-script zh_TW] [--progress] [--selftest]
      python verify.py --help

两条通道（2026-10-02 依《某在制项目》审计回馈 v2 补齐）：
  say 通道     `translate <lang> <id>:` 块（正文台词），**槽位＝语句**（一个块可含多条
               语句，[SDK:translation/__init__.py:337-388]；旧版按块只判首句，
               "首句已译、次句仍预填"的块会被整块判成已译）
  strings 通道 `translate <lang> strings:` 里的 old/new 对（菜单/按钮/设置文案），槽位＝对
  —— 旧版第 28 行 `if e['kind'] != 'block': continue` 把 strings 整条通道丢在射程外：
     实测 de_DE/common.rpy 报 `blocks 0 / PASS`，而该文件实有 316 条 old；
     screens.rpy 镜像报 0，实有 89 条。界面文案漏译永远不会被"完整性校验"发现。

完成度判据（旧版只认空串，遇预填骨架恒绿＝假绿）：
  引擎 `translate <lang>` **默认把每个槽位预填成源文副本**（filter=null_filter，
  [SDK:renpy/translation/generation.py:565]；strings 侧 `new` 直接写 filter 后的原文
  [SDK:renpy/translation/generation.py:279-284]），只有加 `--empty` 才产空串骨架。
  所以"译文非空"绝不等于"已译"——旧判据在真实骨架上恒真（实测 45,234 槽全预填、
  空串 0 ⇒ 逐文件 434 次调用全 PASS）。v2 判据：**译文逐字节 == 原文 ⇒ 未译**。
  机械豁免（只计数、必须显式报出，绝不计入"已译"）：
    exempt_marks  剥掉 `{…}`/`[…]` 后为空（纯演出标记行，同文是必然）
    exempt_punct  整条不含任何字母（纯标点/数字/符号）
    exempt_latin  含字母但全在拉丁文种（码点 < U+0370）——同文无法区分
                  "故意保留 SAVE"与"还没翻"，交母语审，机械闸门不硬判
  判不了的槽位记 `unverified`（单列，**绝不靠缩小分母把 coverage_gap 装成 0**）：
    shape_gap_blocks  源注释与译文行数对不上的块（增写/漏行）：能配对的逐条判，
                      配不上的那几条计入 unverified
    三引号多行串只占一条源注释时**照常定性**（不记 unverified）；只有"多行串里套多条源注释"
    这种对不齐的情况才把多余的那些计入 unverified。
    unverified 非 0 ⇒ 缺省判 FAIL（闸门不得静默放过未知），确属有意改写时可显式
    `--allow-unverified` 放行（报告里仍如实列出条数）。
  `--same-script <lang,…>`：与源语同文种的路（简↔繁、日↔汉）整条降级为存疑，
  同形字会假报未译——该口径尚未定案（回馈清单列为待验），故只降级不写死结论。

- ⚠ 已知边界（反方格3 D5）：`lang` 与 `--same-script` 的判定取的是文件里**最后一条** translate
  行的语言码——`tl/<语言>/` 一目录一语言的约定下等价，一份文件混多语言属异常形态，需人工分开看。
- ⚠ 译文侧多出的行（extend/增写）按已译计，不记 unverified（那种合法形态归 `content_match`
  的 [增写] 档管）；**源侧多出的**（有原文却没对应译文行）才记 unverified 并缺省判 FAIL。

- ⚠ 已知边界（反方格3 D5）：`lang` 与 `--same-script` 的判定取的是文件里**最后一条**
  translate 行的语言码。`tl/<语言>/` 一目录一语言的约定下两者等价；一份文件混多语言属
  异常形态，此时降级判定只覆盖那个语言码，须人工分开看。
- ⚠ `extend` 行、多行串、`#` 说明行等合法形态与源注释行数不等时，只把**源侧多出来**的
  那些计入 unverified（译文侧多出的行按已译计，交给 content_match 的 [增写] 档去判），
  避免把合法写法误报成形变（反方格3 D3）。

其余检查项：{} / [] 占位符多重集一致（两通道都查）、括号个数配对（悬空 `{`/`[` 单独报，
与 mech_scan 同口径）、译文内未转义引号。
顶层 `untranslated`/`empty` 非 0 时务必连同 `exempt`/`unverified`/`shape_gap_blocks` 一起读：
「已译 N 条」只在 `unverified` 与 `coverage_gap` 都为 0 时才等于「全部翻完」。

交叉辩论 Round C（2026-10-02）又关掉六处——判据换根只解决「空串判据」这一半，
  真正的坑在**源语句识别的形状假设**上，本轮把这些假设全部改成按 Ren'Py 语句实测形态：
    D-A  头记号由「只剥一个说话人」改为「字面量之前**任意多个**记号」：`w calm "…"`
         （角色＋图像属性）是 shipped 语料的主流形态，旧写法把它的源注释判成译者说明，
         实测 2312 块里 1211 块（≈52%）的逐字节预填走不到判据上＝假绿。
    D-B  「注释/译文交错」的块：源注释改按序全量收集（数据面在 extract.py），
         旧写法 2 句只数 1 槽且次句预填被吞＝假绿。
    D-C  `pass` / `nvl clear` 等**不含字面量的结构行**不再占槽：整块无可译内容记
         `structural_blocks`，不判空译文（旧写法把干净文件成片报 FAIL，实测语料 empty=155）。
    D-C′ `voice`/`sfx`/`play`/`show`/`scene`/`jump`/`python` 等**头记号不是说话人**的
         语句按结构行处理：音频与演出指令不是文案，旧写法把 `voice "x.ogg"` 当可译槽
         并落拉丁豁免＝口径噪声（`extend`/`nvl`/`centered` 不在其列，它们带的就是译文）。
    D-D  源注释是否为真源语句，改由**与译文侧配对**判：仅当源注释比译文行多出来、
         且其头记号在译文侧一个都不出现时才当说明剔除（译者手写的 `# "专名保留"`），
         不占槽不造形变；「同文件别处有源注释、这块却没有」的 no_src 块折进 unverified
         并缺省 FAIL（整文件都没有源注释的反编译/手写 tl 仍走 WARN，不成片误报）。
    D-E  同文判定在逐字节之外**再加一次归一化比对**：折叠空白 ＋ NFC 归一——预填后
         多塞一个全角空格、谚文写成 NFD 分解形都不是翻译（旧写法判已译＝假绿）。
    D9   块头解析不上的行由 extract 登记进 `unparsed_block_lines`，本闸门计入同名计数并
         **缺省判 FAIL**——解析不了的东西不得报「0 个问题」（旧写法数出 0 槽直接 PASS）。

退出码：空译文 / 未译 / 占位符不符 / 裸引号 / 判不了（未给 `--allow-unverified` 时）/
        未解析块头行 任一非 0 ⇒ 1；`--progress` 恒 0（施工中途拿它当进度表，不当闸门）；
        路径不存在或参数不认 ⇒ 2（防假绿：绝不静默返回"0 个问题"）。
"""
import argparse
import io
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract import read_norm, parse, split_quoted  # noqa: E402

BRACE_RE = re.compile(r'\{[^{}]*\}')
SQUARE_RE = re.compile(r'\[[^\[\]]*\]')
CTX_RE = re.compile(r'\{#[^{}]*\}')      # {#语境标签}，见 tags()
WS_RE = re.compile(r'\s+')
# 语句头记号：说话人名（可带 `.属性`）、带引号的说话人、`变量 =` 前缀、`extend`/`nvl` 等。
# 交叉辩论 Round C 反方格1 D-A：真实 VN 台词的主流形态是**多个**记号
# （`w calm "…"` ＝ 角色＋图像属性，`e happy "…"` 同理），旧写法只剥**一个**说话人，
# 于是这类源注释被判成"译者说明"整块丢源，逐字节预填的未译根本走不到判据上
# （shipped 语料实测 2312 块里 1211 块＝52% 中招）。现按「字面量之前的全部记号」取头。
HEAD_TOKEN_RE = re.compile(r'(?:"(?:\\.|[^"\\])*"|[A-Za-z_][\w\.]*\s*=|[A-Za-z_][\w\.]*|extend|nvl)\s+')
# 头记号是这些的语句**不是文案**（音频／演出／流程指令），不得占可译槽（D-C′）。
# 注意不含 extend／nvl／centered——它们后面跟的正是待翻译文本，是合法可译语句。
NON_TEXT_HEADS = frozenset(['voice', 'sfx', 'play', 'stop', 'queue', 'with', 'show', 'hide',
                           'scene', 'window', 'jump', 'call', 'return', 'python', '$',
                           'if', 'elif', 'while', 'transform', 'image', 'define',
                           'default', 'label', 'menu'])


def stmt_head(line):
    """把一条语句文本拆成 (字面量之前的头记号串, 该行是否以字符串字面量收尾)。

    头记号串用于配对：同一句话换了内容不换说话人，源注释与译文行的头应当一致。
    取不到字面量的行（`pass`、`nvl clear`、`# 注：…` 这类说明文字）has_literal=False。
    """
    s = line.strip()
    i, n, head = 0, len(s), []
    while i < n:
        if s[i] == '"':
            return ' '.join(head), True
        m = HEAD_TOKEN_RE.match(s, i)
        if not m:
            break
        head.append(m.group(0).strip())
        i = m.end()
    return ' '.join(head), False


def head_is_structural(head):
    """首个头记号是非文案指令 ⇒ 这条是结构行，不是可译语句。"""
    return bool(head) and head.split(' ')[0] in NON_TEXT_HEADS


def starts_with_literal(line):
    """兼容旧调用点：等价于「该行确有可取的字面量」。"""
    return stmt_head(line)[1]


def strip_trailing_comment(line):
    """剪掉字符串外的尾随注释（反方格2：尾随注释里带英文双引号时，
    split_quoted 取"首到尾引号"会把注释里的引号吞进 payload ⇒ 预填被读成已译）。"""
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
        else:
            if c == '"':
                in_str = True
                out.append(c)
            elif c == '#':
                break
            else:
                out.append(c)
        i += 1
    return ''.join(out).rstrip()


def unbalanced(text):
    """括号配对（与 mech_scan 同口径：先剔 [[ 与 {{ 转义再数个数）。
    反方格2 实测旧版只比"完整标签多重集"⇒ 悬空括号完全看不见。"""
    t = text.replace('[[', '').replace('{{', '')
    problems = []
    if t.count('[') != t.count(']'):
        problems.append(u'[ ] 不配对 %d/%d' % (t.count('['), t.count(']')))
    if t.count('{') != t.count('}'):
        problems.append(u'{ } 不配对 %d/%d' % (t.count('{'), t.count('}')))
    return problems


def placeholder_delta_squares(src_sq, trans_sq):
    """方括号形态的差集（不参与排版标记白名单：`[quotation]` 一类是语音/引用标记，
    两侧不一致一律算 missing）。"""
    from collections import Counter
    left, right = Counter(src_sq), Counter(trans_sq)
    missing, extra = [], []
    for name in set(left) | set(right):
        if left[name] > right[name]:
            missing += [name] * (left[name] - right[name])
        elif right[name] > left[name]:
            extra += [name] * (right[name] - left[name])
    return missing, sorted(extra)


# Ren'Py 文本排版标记（含闭合形态）：译文**自己加上**这些不算病——目标语常靠
# {size=-4}/{/size} 这类标记排版本行字数，源文没有是必然的。白名单外的新增才可疑。
# 名字取「去掉前导 / 后、= 与空格之前的首段」，故 {size=-4}→size、{/alpha}→alpha、{color=#fff}→color。
FORMAT_TAGS = frozenset([
    'alpha', 'antialias', 'b', 'i', 'u', 's', 'plain', 'font', 'size', 'color',
    'outline', 'outlinecolor', 'shadow', 'reverse', 'st', 'tt', 'ttb', 'k', 'v',
    'n', 'cps', 'w', 'p', 'nw', 'fast', 'clear', 'noheader', 'rb', 'rt', 'rubi',
    'rubb', 'pos', 'xpos', 'ypos', 'xanchor', 'yanchor', 'xfill', 'yfill',
    'xsize', 'ysize', 'space', 'spacewidth', 'indent', 'hanging', 'leftmargin',
    'rightmargin', 'linebreak', 'focusable', 'a', 'alt', 'c', 'hs'])


def tag_name(brace):
    """`{size=-4}` → `size`；`{/alpha}` → `alpha`；`[quotation]` → `quotation`。"""
    body = brace.strip('{}[]').lstrip('/')
    return re.split(r'[=\s]', body, 1)[0].lower()


def is_format_tag(brace):
    return brace.startswith('{') and tag_name(brace) in FORMAT_TAGS


def tags(text):
    # 反方格3 D4：{#语境标签} 是引擎查串前剥除的东西，两侧留不留都不算占位符病
    text = CTX_RE.sub('', text)
    return sorted(BRACE_RE.findall(text)), sorted(SQUARE_RE.findall(text))


def placeholder_delta(src_braces, trans_braces):
    """占位符差集分方向：返回 (missing, added_formatting, added_other)。

    missing        源有、译没有 ⇒ 插值/变量占位丢了，运行期会炸或漏参 ⇒ **必须 FAIL**
    added_formatting 译有、源没有，且是排版标记 ⇒ 目标语排版选择，**只报不拦**
    added_other    译有、源没有，且不是排版标记 ⇒ 疑似打错的占位符 ⇒ FAIL
    按多重集比（同一种标记出现两次就得对上两次），顺序无关。
    """
    from collections import Counter
    left = Counter(src_braces)
    right = Counter(trans_braces)
    missing, added_fmt, added_other = [], [], []
    for name in set(left) | set(right):
        d = left[name] - right[name]
        if d > 0:
            missing += [name] * d
        d = right[name] - left[name]
        if d > 0:
            if is_format_tag(name):
                added_fmt += [name] * d
            else:
                added_other += [name] * d
    return missing, sorted(added_fmt), sorted(added_other)


def src_text(src_lines):
    return ' '.join(l.strip()[1:].strip() for l in src_lines)


def strip_tags(text):
    return SQUARE_RE.sub('', BRACE_RE.sub('', text))


def is_letter(c):
    return unicodedata.category(c).startswith('L')


def same_text_signal(text):
    """译文逐字节等于原文时，这条"相同"能说明什么？
    none     剥掉标记后没内容 / 没有任何字母 ⇒ 同文是必然（纯标记行、纯标点数字）
    latin    有字母但全是拉丁文种（码点 < U+0370）⇒ 同文无法区分故意保留与漏翻
    nonlatin 含希腊及以东文种的字母（汉字/假名/谚文/西里尔/泰文/阿拉伯…）⇒ 同文即未译
    """
    letters = [c for c in text if is_letter(c)]
    if not strip_tags(text).strip() or not letters:
        return 'none'
    if all(ord(c) < 0x370 for c in letters):
        return 'latin'
    return 'nonlatin'


def unclosed(text):
    """这段语句文本里是否还有未闭合的引号（三引号串或单行串）。"""
    if text.count('"""') % 2 == 1:
        return True
    body = text.replace('"""', '')
    n = 0
    i = 0
    while i < len(body):
        if body[i] == '\\':
            i += 2
            continue
        if body[i] == '"':
            n += 1
        i += 1
    return n % 2 == 1


def fold_statements(lines):
    """把物理译文行折成语句：上一条字符串未闭合时，本行算续行并进上一条。
    反方格3 D2：一句拆成多行（三引号串等）是 Ren'Py 合法写法，旧版按物理行数与源注释
    配对 ⇒ 把一条语句数成三条，多的那些被误报成 empty/unverified（假阳）。"""
    out = []
    for ln in lines:
        s = strip_trailing_comment(ln)
        if not s.strip():
            continue
        if out and unclosed(out[-1]):
            out[-1] = out[-1] + chr(10) + s.strip()
        else:
            out.append(s.strip())
    return out


def unquote(code_line):
    """取一条代码行/old 行的字符串字面量内容；不含引号返回 None。"""
    if '"' not in code_line:
        return None
    return split_quoted(code_line)[1]


def unwrap_old(raw):
    """extract.collect_strings 存的 old 带外层引号，剥掉以与 new 同形可比。"""
    if raw is None:
        return None
    s = raw.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1]
    return s


def judge_pair(sid, src_val, trans, downgrade, sink, fold=False):
    """一个槽位的完成度定性。返回桶名，判为未译时把 id 记进 sink。
    `fold=True`（三引号多行串专用）：额外承认"换行被折成空格"的同文——
    反方格2 实跑：照抄源文但把换行写成空格的块旧版判"已译"（漏判）。"""
    if src_val is None:
        return 'unverified'          # 取不到源文＝判不了，绝不按已译放行（D-A 留的旧口子）
    same = trans == src_val
    note = None
    if not same and fold:
        same = WS_RE.sub(' ', trans).strip() == WS_RE.sub(' ', src_val).strip()
        if same:
            note = u'[换行被折叠]'
    if not same:
        # D-E：预填后多塞一个空白、或谚文/泰文写成 NFD 分解形——都不是翻译。
        # 逐字节之外再比一次「折叠空白 ＋ NFC 归一」的同文（判据只可能更严，不会放过漏译）。
        a = unicodedata.normalize('NFC', WS_RE.sub(' ', trans)).strip()
        b = unicodedata.normalize('NFC', WS_RE.sub(' ', src_val)).strip()
        if a == b:
            same, note = True, u'[空白/归一化后同文]'
    if not same:
        return 'translated'
    if note:
        sid = sid + note
    signal = same_text_signal(src_val)
    if signal == 'none':
        return 'exempt_punct' if strip_tags(src_val).strip() else 'exempt_marks'
    if signal == 'latin':
        return 'exempt_latin'
    if downgrade:
        return 'exempt_same_script'
    sink.append(sid)
    return 'untranslated'


def scan_tl(tl_path, same_script=(), allow_unverified=False):
    """扫单个 tl 文件，返回 (report dict, 是否判 FAIL)。只读，不改任何文件。"""
    text, _, _ = read_norm(tl_path)
    lang, entries, unparsed = parse(text.split('\n'))
    downgrade = lang in set(same_script)

    empty, mismatches, badquote = [], [], []
    untranslated = []
    brackets = []
    counts = {'say_blocks': 0, 'say_slots': 0, 'strings': 0, 'translated': 0,
              'untranslated': 0, 'empty': 0, 'unverified': 0, 'shape_gap': 0,
              'multiline_blocks': 0, 'note_lines': 0, 'no_src_blocks': 0,
              'structural_blocks': 0, 'structural_lines': 0, 'unparsed': len(unparsed),
              'exempt_marks': 0, 'exempt_punct': 0, 'exempt_latin': 0,
              'exempt_same_script': 0}

    def note_payload(pid, payload):
        """对一条已定性的译文 payload 补两条结构检查：括号配对与未转义引号。"""
        if payload is None:
            return
        for pr in unbalanced(payload):
            brackets.append({'id': pid, 'problem': pr})
        if payload.replace('\\"', '').count('"') % 2 != 0:
            badquote.append(pid)

    for e in entries:
        if e['kind'] == 'block':
            counts['say_blocks'] += 1
            sid = e['id']
            cur = e['current']
            # 源注释只取"真的是源语句"的那些（形状不对的 # 行是译者说明，不占槽）；
            # 译文行先剪掉字符串外的尾随注释再取 payload——两处都是反方格2 实跑坐实的
            # 漏判/误报源（尾注里的引号会把 payload 带歪；说明行会虚增槽位）
            # 源注释候选：取 (头记号, 字面量)。取不到字面量的 `#` 行是说明文字，不占槽。
            src_cands = []
            for l in e['src']:
                body = strip_trailing_comment(l.strip()[1:].strip())
                head, has = stmt_head(body)
                v = unquote(body) if has else None
                if v is None or head_is_structural(head):
                    counts['note_lines'] += 1
                else:
                    src_cands.append((head, v))
            # 物理行先折成语句（反方格3 D2），再剔掉不含文案的结构行（D-C／D-C′）
            codes = []
            for c in fold_statements([x for x in (e.get('code_lines') or [])
                                      if not x.strip().startswith('#')]):
                ch, has = stmt_head(c)
                if not has or unquote(c) is None or head_is_structural(ch):
                    counts['structural_lines'] += 1
                    continue
                codes.append(c)
            # D-D：源注释多于译文行时，多出来且**头记号在译文侧完全没有**的那些才是译者说明。
            #     只在" surplus "条件下剔除，保证真漏行（头相同、行数不够）仍走形变判不了。
            code_heads = set(stmt_head(c)[0] for c in codes)
            surplus = len(src_cands) - len(codes)
            srcs = []
            for head, v in src_cands:
                if surplus > 0 and head not in code_heads:
                    surplus -= 1
                    counts['note_lines'] += 1
                else:
                    srcs.append(v)
            if not codes and not srcs:
                # 整块没有可译语句（pass / nvl clear / 纯结构块）＝合法空块，不是空译文
                counts['structural_blocks'] += 1
            elif e['multiline'] and cur and srcs:
                # 三引号多行串：译文占多行，整块算**一条**语句；比对待承认"换行被写成
                # 空格/真换行"两种形态（反方格2 与反方格3 各逮到一种），多出的源注释计 unverified
                counts['multiline_blocks'] += 1
                counts['say_slots'] += max(len(srcs), 1)
                trans_text = '\n'.join(cur) if isinstance(cur, list) else cur
                if trans_text.strip() == '':
                    counts['empty'] += 1
                    empty.append(sid + '#1')
                else:
                    counts[judge_pair(sid + '#1', srcs[0].replace('\\n', '\n'),
                                      trans_text, downgrade, untranslated, fold=True)] += 1
                counts['unverified'] += max(len(srcs) - 1, 0)
            elif srcs and not codes:
                # 有原文却一行译文都没有（译文被整行删掉）＝空译文，不得退成"判不了"蒙过去
                counts['shape_gap'] += 1
                counts['say_slots'] += len(srcs)
                for k in range(len(srcs)):
                    counts['empty'] += 1
                    empty.append('%s#%d[无译文行]' % (sid, k + 1))
            elif srcs and len(srcs) == len(codes):
                # 引擎生成形态：# 源注释与译文行 1:1 ⇒ 逐语句对账
                counts['say_slots'] += len(srcs)
                for k, sv in enumerate(srcs):
                    pid = '%s#%d' % (sid, k + 1)
                    payload = unquote(codes[k])
                    if payload is None or payload.strip() == '':
                        counts['empty'] += 1
                        empty.append(pid)
                    else:
                        counts[judge_pair(pid, sv, payload, downgrade, untranslated)] += 1
                    note_payload(pid, payload)
            elif not srcs and codes:      # 纯结构块（pass / nvl clear）已在上面计 structural_blocks
                # 取不到源语句：有译文内容的按"整文件是否都没有源注释"分流（反方格5 实测：
                # 反编译或手写的 tl 整文件都没有 `# 源注释`，一律记 unverified 会在真实语料
                # 上成片误报 16,735 槽）。整文件同形态属上下文缺失，单列＋响亮 WARN；
                # **别处有源注释、唯独这块没有**才是真异常 ⇒ 收尾时折进 unverified 并 FAIL。
                counts['shape_gap'] += 1
                counts['say_slots'] += 1
                if cur is None or (isinstance(cur, list) and all(v.strip() == '' for v in cur)) \
                        or (isinstance(cur, str) and cur.strip() == ''):
                    counts['empty'] += 1
                    empty.append(sid)
                else:
                    counts['no_src_blocks'] += 1
            else:
                # 形变（增写/漏行/注释错位）：**不再按位置配对**，改用多重集比对——
                # 任何一条译文行逐字节等于某条源文就是未译（反方格3 c01：旧版把译文侧多出的行
                # 一律按已译计，于是"首句已译＋次句预填"又能溜过）；
                # 源侧没人响应的才算 unverified（分母不缩）。
                counts['shape_gap'] += 1
                counts['say_slots'] += len(srcs)
                left = dict()
                for sv in srcs:
                    left[sv] = left.get(sv, 0) + 1
                used = set()
                hit = 0
                for k, cv in enumerate(codes):
                    p = unquote(cv)
                    if p is not None and left.get(p, 0) > 0:
                        left[p] -= 1
                        hit += 1
                        used.add(k)
                        counts[judge_pair('%s#%d' % (sid, k + 1), p, p,
                                          downgrade, untranslated)] += 1
                rest = [unquote(cv) for k, cv in enumerate(codes) if k not in used]
                empty_cnt = sum(1 for p in rest if p is None or p.strip() == '')
                other_cnt = len(rest) - empty_cnt
                remaining = len(srcs) - hit
                e_cnt = min(empty_cnt, remaining)
                for _ in range(e_cnt):
                    counts['empty'] += 1
                    empty.append('%s[空行]' % sid)
                t_cnt = min(other_cnt, remaining - e_cnt)
                counts['translated'] += t_cnt
                counts['unverified'] += remaining - e_cnt - t_cnt
                for k, cv in enumerate(codes):
                    if k in used:
                        continue
                    note_payload('%s#%d' % (sid, k + 1), unquote(cv))
            # 三条主路径（多行串 / 1:1 / 形变）都已逐槽在 note_payload 里查过引号与括号，
            # 只有“取不到源语句”退回块级那一条才补查，否则同一条会被计两次
            slot_judged = bool(srcs)
            if cur:
                sb, ss = tags(src_text(e['src']))
                tb, ts = tags('\n'.join(cur) if isinstance(cur, list) else cur)
                if sb != tb or ss != ts:
                    mismatches.append({'id': sid, 'src': {'{}': sb, '[]': ss},
                                       'trans': {'{}': tb, '[]': ts}})
                if not slot_judged:
                    # 逐语句路径已在 note_payload 里查过引号与括号，退回块级才补查，
                    # 否则同一条会被计两次（把 unescaped_quote 从 1 吹成 2）
                    for seg in (cur if isinstance(cur, list) else [cur]):
                        if seg.replace('\\"', '').count('"') % 2 != 0:
                            badquote.append(sid)
                            break
        elif e['kind'] == 'strings':
            counts['strings'] += 1
            sid = 'strings#%s' % e['i']
            # 反方格3 D1：strings 通道同样有尾随注释问题，old/new 都得先剥注释再取 payload
            src1 = unwrap_old(strip_trailing_comment(e.get('old') or '')) or None
            trans = e['current']
            if trans is None or trans.strip() == '':
                counts['empty'] += 1
                empty.append(sid)
            else:
                counts[judge_pair(sid, src1, trans, downgrade, untranslated)] += 1
            if trans:
                if src1 is not None:
                    sb, ss = tags(src1)
                    tb, ts = tags(trans)
                    if sb != tb or ss != ts:
                        mismatches.append({'id': sid, 'src': {'{}': sb, '[]': ss},
                                           'trans': {'{}': tb, '[]': ts}})
                for pr in unbalanced(trans):
                    brackets.append({'id': sid, 'problem': pr})
                if trans.replace('\\"', '').count('"') % 2 != 0:
                    badquote.append(sid)

    # 整文件都没有源注释 ⇒ 上下文缺失（WARN，不 FAIL）；只是个别块缺 ⇒ 判不了，
    # 计入 unverified 并缺省 FAIL。旧写法两种情况一律落 no_src 且算已覆盖＝虚假安全感
    # （反方格1 复算宣称 #6：coverage_gap 恒 0，可那些槽谁也没判定过）。
    nosrc_total = counts['no_src_blocks']
    no_src_context = bool(nosrc_total) and not (counts['say_slots'] - nosrc_total
                                                + counts['strings'])
    if nosrc_total and not no_src_context:
        counts['unverified'] += nosrc_total
        counts['no_src_blocks'] = 0
    # 占位符差集**分方向**在此统一算一次（两处调用点只存两侧标签，避免各算各的算歪）：
    #   missing          源有译无 ⇒ 插值/变量丢了，运行期会炸或漏参 ⇒ 拦
    #   added_other      译有源无且不是排版标记 ⇒ 疑似打错的占位 ⇒ 拦
    #   added_formatting 译文自己加的排版标记（{size=-4}/{/size} 一类）⇒ 目标语排版选择，
    #                    **只报不拦**——真实开源语料 2312 块里有 16 处全落在这一档，
    #                    旧写法一律拦红＝成片误红（本仓自己踩的，不是理论风险）
    blocking = []
    fmt_only = []
    for m in mismatches:
        mb, mf, mo = placeholder_delta(m['src']['{}'], m['trans']['{}'])
        ms, mx = placeholder_delta_squares(m['src']['[]'], m['trans']['[]'])
        m['missing'] = mb + ms
        m['added_other'] = mo + mx
        m['added_formatting'] = mf
        (blocking if (m['missing'] or m['added_other']) else fmt_only).append(m)
    slots = counts['say_slots'] + counts['strings']
    exempt = {k[len('exempt_'):]: counts[k]
              for k in counts if k.startswith('exempt_')}
    report = {
        'file': tl_path, 'lang': lang,
        # 口径逐条定义（回馈 P1-4：报数必须同时给口径，合计必须守恒）：
        #   blocks            = say 通道 translate 块数（沿用旧键名，兼容既有台账）
        #   say_slots         = say 通道可译槽位数（＝源注释语句数，形变块按 max(源,译) 计）
        #   strings           = strings 通道槽位数（old/new 对）
        #   slots             = say_slots + strings
        #   unverified        = 形态对不上、无法逐字节定性的槽位数（**不得归入已译**）
        'blocks': counts['say_blocks'], 'say_slots': counts['say_slots'],
        'strings': counts['strings'], 'slots': slots,
        'translated': counts['translated'], 'untranslated': counts['untranslated'],
        'empty': counts['empty'], 'exempt': exempt,
        'unverified': counts['unverified'],
        'multiline_blocks': counts['multiline_blocks'],
        'shape_gap_blocks': counts['shape_gap'],
        'note_lines_ignored': counts['note_lines'],
        'structural_blocks': counts['structural_blocks'],
        'structural_lines': counts['structural_lines'],
        'unparsed_block_lines': counts['unparsed'],
        'unparsed_detail': unparsed[:20],
        'no_src_comment_blocks': counts['no_src_blocks'],
        'no_src_context': no_src_context,
        'unbalanced_bracket': len(brackets),
        # 方向分档：missing/added_other 才拦；只加排版标记（{size=-4}/{/size}）不拦
        'placeholder_mismatch': len(blocking),
        'placeholder_formatting_only': len(fmt_only),
        'placeholder_missing': sum(len(m.get('missing') or []) for m in mismatches),
        'placeholder_added_other': sum(len(m.get('added_other') or []) for m in mismatches),
        'placeholder_added_formatting': sum(len(m.get('added_formatting') or [])
                                            for m in mismatches),
        'unescaped_quote': len(set(badquote)),
        'empty_ids': empty[:20],
        'untranslated_ids': untranslated[:20],
        'mismatch_detail': blocking[:20],
        'formatting_only_ids': [m['id'] for m in fmt_only][:20],
        'bracket_detail': brackets[:20],
        'quote_ids': sorted(set(badquote))[:20],
    }
    # 守恒断言：完成度各态必须正好铺满全部槽位（对不上＝判据自身有盲区，如实报出）
    # 注意 unverified 也是**一槽一态**计入 covered：缺口靠它单列表达，
    # 绝不靠把槽位数缩到 1 来让 coverage_gap 看起来是 0（反方格1 实跑揭出的假绿手法）
    covered = (counts['translated'] + counts['untranslated'] + counts['empty']
               + counts['unverified'] + counts['no_src_blocks'] + sum(exempt.values()))
    report['coverage_gap'] = slots - covered
    fail = bool(counts['empty'] or counts['untranslated'] or blocking or badquote
                or brackets or counts['unparsed']
                or (counts['unverified'] and not allow_unverified))
    return report, fail


def summary_line(r):
    ex = r['exempt']
    return ('完成度口径：槽位 %(slots)d（say 语句 %(say_slots)d ＋ strings %(strings)d，'
            '来自 %(blocks)d 个 translate 块）｜已译 %(translated)d｜'
            '未译(逐字节==原文) %(untranslated)d｜空译文 %(empty)d｜'
            '豁免 %(exempt_total)d（纯标记 %(marks)d／无字母 %(punct)d／拉丁同文 %(latin)d'
            '／同文种降级 %(same_script)d）｜括号不配对 %(unbalanced_bracket)d｜'
            '占位符差：丢失 %(placeholder_missing)d／新增可疑 %(placeholder_added_other)d／'
            '新增排版标记 %(placeholder_added_formatting)d（最后一项不拦）｜'
            '**判不了 %(unverified)d**（三引号 %(multiline_blocks)d、形变块 %(shape_gap_blocks)d；'
            '块内说明行 %(note_lines_ignored)d 行已按非源语句剔除、不占槽；'
            '结构行 %(structural_lines)d／无文案块 %(structural_blocks)d 不占可译槽；'
            '整块无源注释 %(no_src_comment_blocks)d——属上下文缺失，不计未译也不判 FAIL，见 WARN））'
            '｜**未解析块头 %(unparsed_block_lines)d 行**（解析不了＝判不了，缺省 FAIL）'
            '｜结构守恒差 %(coverage_gap)d'
            % dict(r, exempt_total=sum(ex.values()), **ex))


def _selftest():
    """两向自证：既命中坏的，也不误伤好的。断言条数由本函数当场数出来打印。"""
    import shutil
    import tempfile
    NL = chr(10)
    TQ = chr(34) * 3     # 三引号：用 chr 拼，不在字面量里手写转义（本轮三次转义踩坑）
    Q = chr(34)          # 双引号同样用 chr 拼，理由同上
    fixtures = {
        # ① say 预填骨架（译文逐字节 == 原文）→ 必须判未译（旧版在这里恒绿）
        'prefill_say': u'translate ja_JP day01_a_11111111:\n\n'
                       u'    # e "中文台词一句。"\n'
                       u'    e "中文台词一句。"\n\n',
        # ② 块内两条语句：首句已译、次句仍预填 → 旧块级判定整块判已译（假绿），
        #    v2 必须按语句数出 2 槽并逮到那条未译的
        'prefill_second_stmt': u'translate ja_JP day01_e_55555555:\n\n'
                               u'    # e "第一句中文。"\n'
                               u'    # e "第二句中文。"\n'
                               u'    e "最初の文です。"\n'
                               u'    e "第二句中文。"\n\n',
        # ③ 只含 strings 块的文件 → 旧版报 blocks 0 完全不检，v2 必须数出槽位并判未译
        'prefill_strings': u'translate ja_JP strings:\n\n'
                           u'    # 00gui.rpy:1\n'
                           u'    old "开始游戏"\n'
                           u'    new "开始游戏"\n\n'
                           u'translate ja_JP strings:\n\n'
                           u'    # 00gui.rpy:2\n'
                           u'    old "SAVE"\n'
                           u'    new "SAVE"\n\n',
        # ③b（反方格1 实跑坐实的假绿）：块内多出**尾随注释**时，旧写法把注释当译文行
        # ⇒ 形状不 1:1 ⇒ 退回只判首句 ⇒ 次句预填被吞、shape_gap 把分母缩掉。v2 必须逮住
        'trailing_note': u'translate ja_JP day01_f_66666666:\n\n'
                         u'    # e "\u7b2c\u4e00\u53e5\u4e2d\u6587\u3002"\n'
                         u'    # e "\u7b2c\u4e8c\u53e5\u4e2d\u6587\u3002"\n'
                         u'    e "first translated."\n'
                         u'    e "\u7b2c\u4e8c\u53e5\u4e2d\u6587\u3002"\n'
                         u'    # \u8bd1\u8005\u5728\u5757\u5185\u81ea\u52a0\u7684\u8bf4\u660e\u884c\n\n',
        # ③c：真形变（漏了整行译文）⇒ 配不上的那一槽必须记 unverified，
        #     **不得把分母缩到 1 让 coverage_gap 装成 0**；闸门也不得静默放过未知
        'missing_line': u'translate ja_JP day01_g_77777777:\n\n'
                        u'    # e "\u7b2c\u4e00\u53e5\u4e2d\u6587\u3002"\n'
                        u'    # e "\u7b2c\u4e8c\u53e5\u4e2d\u6587\u3002"\n'
                        u'    e "only one line translated."\n\n',
        # ③d（反方格2）：三引号改写拦不动——内容照抄、只把引擎转义的换行写成空格
        'folded_copy': u'translate ja_JP day01_h_88888888:\n\n'
                       u'    # e "第一行中文\\n第二行中文。"\n'
                       u'    e """第一行中文 第二行中文。"""\n\n',
        # ③e（反方格2）：尾随注释里带英文双引号 → 旧版 payload 被注释里的引号带歪（漏判）
        'tail_quote_note': u'translate ja_JP day01_i_99999999:\n\n'
                           u'    # e "台词甲。"\n'
                           u'    e "台词甲。" # 备注："保留"\n\n',
        # ③f（反方格2）：块内说明行带引号 → 不得被当成一条源注释虚增槽位（旧版误报）
        'note_in_comment_area': u'translate ja_JP day01_j_10101010:\n\n'
                                u'    # 注："SAVE"保留\n'
                                u'    # e "台词乙。"\n'
                                u'    e "本当の翻訳。"\n\n',
        # ③g（反方格2）：悬空括号 → 多重集比不到，必须走个数配对检查
        'unbalanced_bracket': u'translate ja_JP strings:\n\n'
                              u'    # 00gui.rpy:9\n'
                              u'    old "Salut {a}"\n'
                              u'    new "Salut {a"\n\n',
        # ③h（反方格3 D1 硬伤）：strings 的 new 带尾注且尾注里含引号 → 旧版整条报 PASS
        'strings_tail_quote': u'translate ja_JP strings:\n\n'
                              u'    # 00gui.rpy:11\n'
                              u'    old "\u53f0\u8bcd\u4e19\u3002"\n'
                              u'    new "\u53f0\u8bcd\u4e19\u3002" # \u5907\u6ce8\uff1a"\u4fdd\u7559"\n\n',
        # ③i（反方格3 D3 假阳）：extend 行比源注释多，合法写法不得报形变/unverified
        'extend_line': u'translate ja_JP day01_k_11111111:\n\n'
                       u'    # e "\u7b2c\u4e00\u53e5\u4e2d\u6587\u3002"\n'
                       u'    e "\u672c\u5f53\u306e\u7ffb\u8a33\u3002"\n'
                       u'    extend "\u8ffd\u3081\u306e\u4e00\u53e5\u3002"\n\n',
        # ③j（反方格3 D4 假阳）：{#语境标签} 引擎查串前就剥，new 不写它不是病
        'ctx_tag_dropped': u'translate ja_JP strings:\n\n'
                           u'    # 00gui.rpy:12\n'
                           u'    old "{#musicname}\u62fc\u56fe\u8c1c\u9898"\n'
                           u'    new "\u30d1\u30ba\u30eb\u554f\u984c"\n\n',
        # ③k（反方格3 D2）：一条语句用三引号拆成三行写 ⇒ 只能算**一条**槽位
        'triple_stmt_three_lines': NL.join([
            u'translate ja_JP day01_m_13131313:', u'',
            u'    # e "源文三句合一。"',
            u'    e ' + TQ + u'訳 one。' + NL + u'訳 two。' + NL + u'訳 three。' + TQ,
            u'']) + NL,
        # ③l（反方格3 c01）：形变块里“首句已译 + 说明行 + 次句预填”——旧版把译文侧多出的行
        # 一律按已译计 ⇒ 预填又能溜过（PASS）。现版改用多重集比对，必须重新拦住
        'shrink_hidden_prefill': NL.join([
            u'translate ja_JP day01_n_14141414:', u'',
            u'    # e "源文不可省。"',
            u'    e "translated one"',
            u'    # 说明行：这句保留原文',
            u'    e "源文不可省。"', u'']) + NL,
        # ③m（反方格5）：整文件没有源注释（反编译/手写 tl）⇒ 不得成片记 unverified 误报，
        # 要单列 no_src_comment_blocks 并打 WARN
        'no_src_comment_file': NL.join([
            u'translate ja_JP day01_o_15151515:', u'',
            u'    e "\u672c\u5f53\u306e\u7ffb\u8a33\u3002"', u'']),
        # ③n（反方格1 D-A）：说话人＋图像属性两段记号的逐字节预填——旧写法把源注释判成
        # 说明行、整块丢源 ⇒ 预填躲过判据报 PASS。本轮要关的头号假绿
        'attr_speaker_prefill': NL.join([
            u'translate ja_JP day01_p_16161616:', u'',
            u'    # w calm "有一句中文。"',
            u'    w calm "有一句中文。"', u'']) + NL,
        # ③o（反方格1 D-B）：注释/译文交错的块，次句仍预填——旧写法 2 句只数 1 槽
        'interleaved_prefill': NL.join([
            u'translate ja_JP day01_q_17171717:', u'',
            u'    # e "第一句中文。"', u'    e "翻訳 one。"',
            u'    # e "第二句中文。"', u'    e "第二句中文。"', u'']) + NL,
        # ③p（反方格1 D-C）：nvl clear 结构块——旧写法记 empty 判 FAIL（干净文件成片误红）
        'nvl_clear_block': NL.join([
            u'translate ja_JP day01_r_18181818:', u'',
            u'    # nvl clear', u'    nvl clear', u'']) + NL,
        # ③q（反方格1 D-C）：pass 静默块同理不得判空译文
        'pass_block_ok': NL.join([
            u'translate ja_JP day01_s_19191919:', u'',
            u'    #', u'    pass', u'']) + NL,
        # ③r（反方格1 D-D）：以引号开头的译者说明不得占槽、不得造 unverified
        'lead_quote_note_clean': NL.join([
            u'translate ja_JP day01_t_20202020:', u'',
            u'    # "此处专名保留原文"', u'    # e "真源句中文。"',
            u'    e "本物の翻訳です。"', u'']) + NL,
        # ③s（反方格1 D-E）：预填后多一个全角空格仍是未译（U+3000 用 chr 拼，不写转义）
        'near_copy_space': NL.join([
            u'translate ja_JP day01_u_21212121:', u'',
            u'    # e "中文台词。"', u'    e "中文台词。' + chr(0x3000) + u'"', u'']) + NL,
        # ③t（反方格2 D9）：块头解析不上的行必须登记并 FAIL，不得报「0 个问题」
        'unparsed_header': NL.join([
            u'translate ja_JP', u'', u'    # e "残缺块头。"', u'    e "訳。"', u'']) + NL,
        # ③n2（Round C 真实语料误红）：译文自己加 {size=-4}/{/size} 排版标记
        'format_tag_added': NL.join([
            u'translate ja_JP day01_v_22222222:', u'',
            u'    # e "一句已译的台词。"',
            u'    e ' + Q + u'翻訳済み。{size=-4}語{/size}' + Q,
            u'']) + NL,
        # ③n3（同族正对照）：源里的插值在译文里丢了 → 必须拦
        'placeholder_lost': NL.join([
            u'translate ja_JP day01_w_23232323:', u'',
            u'    # e "你有 {count} 件。"',
            u'    e "アイテムがあります。"', u'']) + NL,
        # ④ 真空串 → 必须判空译文（证明判据不是死代码）
        'real_empty': u'translate ja_JP day01_b_22222222:\n\n'
                      u'    # e "中文台词二句。"\n'
                      u'    e ""\n\n',
        # ⑤ 真译了 → 一条都不许报（防过度报警）
        'translated': u'translate ja_JP day01_c_33333333:\n\n'
                      u'    # e "中文台词三句。"\n'
                      u'    e "三つの台詞。"\n\n'
                      u'translate ja_JP strings:\n\n'
                      u'    # 00gui.rpy:3\n'
                      u'    old "开始游戏"\n'
                      u'    new "ゲーム開始"\n\n',
        # ⑥ 纯标记 / 纯标点同文 → 豁免，不判未译
        'exempt_marks': u'translate ja_JP day01_d_44444444:\n\n'
                        u'    # e "{p}"\n'
                        u'    e "{p}"\n\n'
                        u'translate ja_JP strings:\n\n'
                        u'    # 00gui.rpy:4\n'
                        u'    old "…"\n'
                        u'    new "…"\n\n',
    }
    tmp = tempfile.mkdtemp(prefix='verify_selftest_')
    checks = []
    try:
        reports = {}
        for name, body in fixtures.items():
            p = os.path.join(tmp, name + '.rpy')
            io.open(p, 'w', encoding='utf-8', newline='\n').write(body)
            reports[name] = scan_tl(p)

        def cnt(name, key):
            return reports[name][0][key]

        r_ps = reports['prefill_say']
        checks.append((u'say 预填骨架必须判未译（旧版假绿的复现）',
                       r_ps[0]['untranslated'] == 1 and r_ps[1] is True))
        r_2s = reports['prefill_second_stmt']
        checks.append((u'多语句块必须按语句数槽（旧块级判定只判首句）',
                       r_2s[0]['say_slots'] == 2 and r_2s[0]['blocks'] == 1))
        checks.append((u'多语句块里"次句仍预填"必须被逮住',
                       r_2s[0]['untranslated'] == 1 and r_2s[0]['translated'] == 1
                       and r_2s[1] is True))
        r_pr = reports['prefill_strings']
        checks.append((u'只含 strings 块的文件必须数出槽位（旧版整条通道零覆盖）',
                       r_pr[0]['strings'] == 2 and r_pr[0]['blocks'] == 0))
        checks.append((u'strings 预填含非拉丁字母必须判未译',
                       r_pr[0]['untranslated'] == 1 and r_pr[1] is True))
        checks.append((u'strings 拉丁同文必须落豁免不判未译',
                       r_pr[0]['exempt']['latin'] == 1))
        r_tn = reports['trailing_note']
        checks.append((u'块内尾随注释不得顶掉语句配对（次句预填必须被逮住）',
                       r_tn[0]['untranslated'] == 1 and r_tn[0]['say_slots'] == 2
                       and r_tn[1] is True))
        r_ml = reports['missing_line']
        checks.append((u'真形变（漏行）必须记 unverified 而不是缩分母',
                       r_ml[0]['unverified'] == 1 and r_ml[0]['say_slots'] == 2
                       and r_ml[0]['coverage_gap'] == 0))
        checks.append((u'判不了的槽位缺省不得放行（闸门不静默放过未知）',
                       r_ml[1] is True
                       and scan_tl(os.path.join(tmp, 'missing_line.rpy'), (), True)[1] is False))
        # 反方格2 三个漏判/误报点
        r_fc = reports['folded_copy']
        checks.append((u'三引号"照抄但换行被写成空格"必须仍判未译（旧版漏判）',
                       r_fc[0]['untranslated'] == 1 and r_fc[1] is True))
        r_tq = reports['tail_quote_note']
        checks.append((u'尾随注释里的引号不得把 payload 带歪（预填必须被逮住）',
                       r_tq[0]['untranslated'] == 1 and r_tq[0]['say_slots'] == 1
                       and r_tq[1] is True))
        r_nt = reports['note_in_comment_area']
        checks.append((u'块内说明行不得虚增槽位（不得把干净块报成形变）',
                       r_nt[0]['say_slots'] == 1 and r_nt[0]['shape_gap_blocks'] == 0
                       and r_nt[0]['unverified'] == 0 and r_nt[0]['translated'] == 1
                       and r_nt[0]['note_lines_ignored'] == 1))
        r_ub = reports['unbalanced_bracket']
        checks.append((u'悬空括号必须单独报出（多重集比不到它）',
                       r_ub[0]['unbalanced_bracket'] == 1 and r_ub[1] is True))
        # 反方格3 三处（其中 D1 是硬伤：strings 通道没剥尾注，真未译报 PASS）
        r_st = reports['strings_tail_quote']
        checks.append((u'strings 的 new 带尾注（尾注含引号）仍必须判未译（反方格3 D1）',
                       r_st[0]['untranslated'] == 1 and r_st[0]['strings'] == 1
                       and r_st[1] is True))
        r_ex = reports['extend_line']
        checks.append((u'extend 行多出一条不得误报形变（槽位以源侧为准：一句一槽，'
                       u'多余译文行不记 unverified）',
                       r_ex[0]['unverified'] == 0 and r_ex[0]['say_slots'] == 1
                       and r_ex[0]['translated'] == 1 and r_ex[1] is False))
        r_ns = reports['no_src_comment_file']
        checks.append((u'整文件无源注释不得成片误报判不了（单列＋不 FAIL）',
                       r_ns[0]['no_src_comment_blocks'] == 1
                       and r_ns[0]['unverified'] == 0 and r_ns[0]['coverage_gap'] == 0
                       and r_ns[1] is False))
        r_sh = reports['shrink_hidden_prefill']
        checks.append((u'形变块里预填的那句不得抵多重集比对溜过（反方格3 c01）',
                       r_sh[0]['untranslated'] == 1 and r_sh[1] is True))
        r_ts = reports['triple_stmt_three_lines']
        checks.append((u'一句拆成三行只算一条槽位（不得按物理行数误报形变）',
                       r_ts[0]['say_slots'] == 1 and r_ts[0]['unverified'] == 0
                       and r_ts[0]['empty'] == 0 and r_ts[0]['translated'] == 1))
        r_ct = reports['ctx_tag_dropped']
        checks.append((u'new 不写 {#语境标签} 不算占位符缺失',
                       r_ct[0]['placeholder_mismatch'] == 0
                       and r_ct[0]['untranslated'] == 0 and r_ct[1] is False))
        checks.append((u'真空串必须判空译文（证明判据能命中）',
                       cnt('real_empty', 'empty') == 1 and reports['real_empty'][1] is True))
        checks.append((u'真译文一条都不许报',
                       reports['translated'][1] is False
                       and cnt('translated', 'untranslated') == 0
                       and cnt('translated', 'translated') == 2))
        checks.append((u'纯标记与纯标点同文必须落豁免',
                       reports['exempt_marks'][0]['exempt']['marks'] >= 1
                       and cnt('exempt_marks', 'untranslated') == 0
                       and reports['exempt_marks'][1] is False))
        # ⑦ 同文种降级开关必须真生效（命中 0 要能区分"确实没有"与"开关没生效"）
        d = scan_tl(os.path.join(tmp, 'prefill_say.rpy'), same_script=('ja_JP',))[0]
        checks.append((u'--same-script 降级必须真生效（存疑计数>=1 且未译=0）',
                       d['untranslated'] == 0 and d['exempt']['same_script'] == 1))
        # ⑧ 守恒：各态必须铺满槽位，coverage_gap 必须为 0
        checks.append((u'完成度分态守恒（coverage_gap==0）',
                       all(r[0]['coverage_gap'] == 0 for r in reports.values())))
        # ⑨ Round C 六处 🔴：每处都必须按新判据命中或放行，缺一条即判据没落地
        r_at = reports['attr_speaker_prefill']
        checks.append((u'说话人＋图像属性的预填必须判未译（D-A，旧版报 PASS 的假绿）',
                       r_at[0]['untranslated'] == 1 and r_at[0]['say_slots'] == 1
                       and r_at[0]['coverage_gap'] == 0 and r_at[1] is True))
        r_il = reports['interleaved_prefill']
        checks.append((u'交错块必须数出 2 槽并逮住次句预填（D-B，旧版 1 槽漏判）',
                       r_il[0]['say_slots'] == 2 and r_il[0]['untranslated'] == 1
                       and r_il[0]['coverage_gap'] == 0 and r_il[1] is True))
        checks.append((u'nvl clear 结构块不得判空译文（D-C，旧版成片误红）',
                       reports['nvl_clear_block'][0]['empty'] == 0
                       and reports['nvl_clear_block'][0]['structural_blocks'] == 1
                       and reports['nvl_clear_block'][1] is False))
        checks.append((u'pass 静默块不得判空译文（D-C，旧版成片误红）',
                       reports['pass_block_ok'][0]['empty'] == 0
                       and reports['pass_block_ok'][1] is False))
        r_lq = reports['lead_quote_note_clean']
        checks.append((u'以引号开头的译者说明不得占槽造 unverified（D-D）',
                       r_lq[0]['unverified'] == 0 and r_lq[0]['translated'] == 1
                       and r_lq[0]['note_lines_ignored'] >= 1 and r_lq[1] is False))
        checks.append((u'预填后多一个空白仍判未译（D-E 归一化比对）',
                       reports['near_copy_space'][0]['untranslated'] == 1
                       and reports['near_copy_space'][1] is True))
        r_up = reports['unparsed_header']
        checks.append((u'解析不上的块头必须登记并判 FAIL（D9，旧版数 0 槽报 PASS）',
                       r_up[0]['unparsed_block_lines'] == 1 and r_up[1] is True))
        # ⑩ 占位符差集必须分方向：只加排版标记不拦，丢失插值必拦
        r_fm = reports['format_tag_added']
        checks.append((u'译文自加 {size}/{/size} 排版标记不得拦红（真实语料 16 处同源误红）',
                       r_fm[0]['placeholder_missing'] == 0
                       and r_fm[0]['placeholder_added_other'] == 0
                       and r_fm[0]['placeholder_mismatch'] == 0
                       and r_fm[1] is False))
        checks.append((u'但新增的排版标记必须仍然报得出（不得静默吞成 0＝假读数）',
                       r_fm[0]['placeholder_added_formatting'] >= 2
                       and r_fm[0]['placeholder_formatting_only'] >= 1
                       and len(r_fm[0]['formatting_only_ids']) >= 1))
        r_pl = reports['placeholder_lost']
        checks.append((u'源里的插值在译文里丢失必须拦（正对照）',
                       r_pl[0]['placeholder_missing'] >= 1 and r_pl[0]['placeholder_mismatch'] >= 1
                       and r_pl[1] is True))
        bad = 0
        print(u'=== verify.py 自检（内置夹具，不依赖任何项目文件）===')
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
        description='校验 tl 文件的结构保真与翻译完成度（只读，不改文件）')
    ap.add_argument('tl_file', nargs='?', help='要校验的 tl .rpy 文件')
    ap.add_argument('--same-script', default='',
                    help='与源语同文种的语言码（逗号分隔），未译判据降级为存疑；缺省无')
    ap.add_argument('--progress', action='store_true',
                    help='进度表模式：照常出数但退出码恒 0（施工中途用，不当闸门）')
    ap.add_argument('--allow-unverified', action='store_true',
                    help='允许“判不了”的槽位通过（三引号改写块等）；缺省非 0 即 FAIL，'
                         '因为闸门不得静默放过未知')
    ap.add_argument('--selftest', action='store_true',
                    help='跑内置夹具自证判据能命中（不碰任何项目文件）')
    args = ap.parse_args()

    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')

    if args.selftest:
        sys.exit(_selftest())

    if not args.tl_file:
        print(json.dumps({'ok': False, 'error': '缺少 tl 文件参数'}, ensure_ascii=False))
        sys.exit(2)
    if not os.path.isfile(args.tl_file):
        print(json.dumps({'ok': False, 'error': '路径不存在: %s' % args.tl_file},
                         ensure_ascii=False))
        sys.exit(2)

    same = [x.strip() for x in args.same_script.split(',') if x.strip()]
    report, fail = scan_tl(args.tl_file, same, args.allow_unverified)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    print(summary_line(report))
    if report.get('no_src_comment_blocks'):
        print('WARN：%d 个块没有可解析的源注释行（反编译或手写 tl 的常见形态）——\n'
              '      这些块【没有】被判定为已译，本闸门只判逐字节预填；完成度要靠\n'
              '      content_match 的块级对账与人工抽检补位。' % report['no_src_comment_blocks'])
    if same:
        print('注意：%s 已按 --same-script 把"逐字节==原文"降级为存疑，'
              '该语言路的完成度未经机械闸门确认。' % ','.join(same))
    print('RESULT:', 'FAIL' if fail else 'PASS')
    sys.exit(1 if (fail and not args.progress) else 0)


if __name__ == '__main__':
    main()
