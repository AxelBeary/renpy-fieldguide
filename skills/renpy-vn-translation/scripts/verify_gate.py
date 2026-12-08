# -*- coding: utf-8 -*-
"""译文验收闸门（通用版，改完任何 tl 文件后必跑，一条命令替代"跑 lint"）：
  1. 独立逐行解析器核验全部语言对话行形态（不依赖官方工具）
     —— 一行合法形态＝[说话人 ]+ 至多两个字符串字面量（双串仅限说话人+台词），
        内嵌引号必须 \" 转义；new 行必须恰一个字符串字面量；兼容三引号多行串与台词后尾随注释
  2. 删除全部 tl/*.rpyc 与 game/cache，杜绝旧编译缓存掩盖语法错误；
     随后限时试启动游戏一次触发全量真重编译（有语法错会立即报错退出；
     某些项目 scripts 内自定义命令与 renpy compile 子命令冲突，故用试启动而非 compile）
  3. 官方 lint（退出码以输出文本判定：lint 有发现时退出码不可靠；空输出＝缓存短路＝判失败；
     崩在半途＝报告头已打而块数统计未出，先按瞬态重试、三轮不成同样判失败）
  4. 核对每个 tl 源文件都重新生成了 .rpyc（真解析确认）＋各语块数等于源文块数
     —— 豁免语言（--exempt-blocks）不判不符，但照常打印实际块数，并与上次留档值
        求差写入日志（基线文件默认 <项目根>/gate_block_baseline.json）；
        漂移只登记事实不判失败，供台账事后核定性（2026-09-29 改：豁免但记数）
任一步失败退出码 1 并打印明细；全过打印 GATE PASS。

用法：
  python verify_gate.py --project <项目根> [--renpy <renpy.exe路径>] [--langs ko_KR,pt_BR]
                        [--exempt-blocks en_US] [--help]
  --project        项目根目录（含 game/）；缺省自当前工作目录向上探测
  --renpy          renpy.exe 路径（只用于启动引擎做真重编译）；缺省自动探测 ~/.cache/renforge/sdks 下最新版本
  ⚠ 要捕获 lint 输出请走 SDK 内置解释器 + renpy.py：2026-10-02 实测同一条
    `renpy.exe … lint` 在 1> 文件重定向下拿到 0 字节（管道形态才拿得到），
    拿零输出判「lint 通过」＝静默假绿
  --langs          只验指定语言（逗号分隔）；缺省全部
  --exempt-blocks  块数核对豁免语言（如译本有意增删拍块的语言，逗号分隔）；缺省无豁免
  --baseline       豁免语言块数留档文件；缺省 <项目根>/gate_block_baseline.json
                   （首次跑只记基线无差值，之后每跑与上一轮留档求差）
  --selftest       只跑 lint 判定逻辑自检（含负对照），不碰项目文件、不跑引擎
  --help           只打印本用法说明，零副作用；无法辨认的参数同样打印用法并以退出码 0 结束（绝不进四步主流程）

实战来历：单跑官方 lint 有四大盲区——①编译缓存未清时 lint 读旧 .rpyc 漏检
（曾致 67 处未转义引号全部漏检、用户实机才炸）；②空输出被误读成"零错误"
（实为缓存短路没真解析）；③不核对译文块数（缺块/多块不报）；④lint 崩在半途被误读成
"零错误"——实测 OSError [Errno 22] 打在报告头之后、块数统计之前，此时译文层错误行为空、
块数对账整段被跳过，末尾照打"lint 通过…各语块数均为 None"＝假绿（同行检阅报告点出此坑，
2026-09-11 用本项目两份真实 traceback 喂判定逻辑复现坐实）。四步全堵，判定逻辑另有 --selftest 自证。
"""
import io
import json
import os
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding='utf-8')


def _arg(name, default=None):
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default


def _find_root():
    """项目根：--project 参数 > 当前目录向上探测 > 脚本位置向上探测"""
    given = _arg('--project')
    starts = []
    if given:
        starts.append(os.path.abspath(given))
    starts.append(os.getcwd())
    starts.append(os.path.abspath(os.path.dirname(__file__)))
    for start in starts:
        d = start
        while True:
            if os.path.isdir(os.path.join(d, 'game', 'tl')):
                return d
            parent = os.path.dirname(d)
            if parent == d:
                break
            d = parent
    sys.exit(u'找不到项目根（含 game/tl 的目录）；请用 --project 指定')


def _find_renpy():
    given = _arg('--renpy') or os.environ.get('RENPY_EXE')
    if given:
        if os.path.exists(given):
            return given
        sys.exit(u'--renpy 指定的路径不存在: %s' % given)
    sdkroot = os.path.join(os.path.expanduser('~'), '.cache', 'renforge', 'sdks')
    if os.path.isdir(sdkroot):
        cands = []
        for d in os.listdir(sdkroot):
            exe = os.path.join(sdkroot, d, 'renpy.exe')
            if os.path.exists(exe):
                cands.append((d, exe))
        if cands:
            cands.sort()
            return cands[-1][1]
    sys.exit(u'找不到 renpy.exe：请用 --renpy 指定，或设环境变量 RENPY_EXE')


# lint 自身崩在半途的标志（引擎把 traceback 混进 stdout/stderr）。
# 只用于"该不该重试/该不该判不可信"，不参与译文层错误判定。
CRASH_MARK = re.compile(r"(uncaught exception|Traceback \(most recent call last\)|^\s*OSError:|Errno 22)",
                        re.I | re.M)


def judge_lint(out, exempt_blocks, n_tl_files):
    """纯函数：只吃 lint 的 stdout+stderr 合并文本，吐四元组 (判定, 明细, 源文块数, 各语块数列表)。
    ⚠ 元数是**契约**：调用点按四元组解包，任何分支少返一项都会在"报出真错误的前一刻"把闸门自己炸死（ValueError: not enough values to unpack），真错误随之丢失——2026-09-29 豁免记数改造时三条分支漏改、2026-10-02 项目侧实跑撞到并交接。下方 _selftest 的 jl() 就是锁这个元数的。
    判定 ∈ empty / crash / load_race / errs / incomplete / mismatch / ok
    返回 (判定, 明细, 源文块数, 各语块数列表[(语言, 带千分位原串)])；统计行缺失时后两项为 None/空。
    抽成纯函数就是为了能自检——闸门必须先自证"该报的能报"，
    否则它嘴里那句"零译文层错误"没有任何意义。
    """
    if 'lint report' not in out:
        return 'empty', out[:2000], None, []
    lines = out.split('\n')
    # 真译文错误优先于崩溃判定：别让 traceback 抢走真实错误的注意力
    errs = [l for l in lines
            if ('game/tl/' in l.lower() or 'game\\tl\\' in l.lower())
            or re.search(r'(end of line expected|expected .+ not found|invalid syntax)', l, re.I)]
    if errs:
        load_race = [l for l in errs if 'Could not load' in l]
        if len(load_race) == len(errs):
            return 'load_race', '\n'.join(errs[:10]), None, []
        return 'errs', '\n'.join(errs[:60]), None, []
    crash = [l for l in lines if CRASH_MARK.search(l)]
    if crash:
        return 'crash', '\n'.join(crash[:10]), None, []
    # 报告完整性：块数统计是 lint 跑到最后才会打的，缺它＝没跑完＝不可信
    m = re.search(r'The game contains ([\d,]+) dialogue blocks', out)
    if not m:
        return 'incomplete', u'缺 "The game contains … dialogue blocks" 统计行', None, []
    src = int(m.group(1).replace(',', ''))
    stats = re.findall(r'The (\w+) translation contains ([\d,]+) dialogue blocks', out)
    if n_tl_files and not stats:
        return 'incomplete', u'有 %d 个 tl 文件却一条各语块数统计都没有' % n_tl_files, src, []
    bad = []
    for lang, mm in stats:
        if lang in exempt_blocks:
            continue
        if int(mm.replace(',', '')) != src:
            bad.append(u'%s 译文块数 %s ≠ 源文 %s' % (lang, mm, src))
    if bad:
        return 'mismatch', '\n'.join(bad), src, stats
    return 'ok', src, src, stats


def _selftest():
    """lint 判定逻辑自检：每条新判定都配负对照，证明它真能失败。不跑引擎、不碰项目。
    断言条数由本函数当场数出并打印（共享纪律 §一.9：禁止把用例数写进文档——
    写死的数字必然过期，会被后来的会话当分母照抄）。"""
    def jl(out, ex, n):
        """统一入口：顺手锁元数——judge_lint 少返一项就当场炸给自检看，
        否则元数退化只在真报错时由用户撞出来（本函数历史上下线过一次）。"""
        r = judge_lint(out, ex, n)
        assert isinstance(r, tuple) and len(r) == 4, "judge_lint arity 退化: %r" % (r,)
        return r

    HDR = u'\ufeffRen\'Py 8.5.3 lint report, generated at: xxx\n'
    STATS = (u'The game contains 1,403 dialogue blocks, containing 100 words.\n'
             u'The de_DE translation contains 1,403 dialogue blocks\n')
    TB = (u"I'm sorry, but an uncaught exception occurred.\n"
          u'OSError: [Errno 22] Invalid argument\n'
          u'Traceback (most recent call last):\n'
          u'  File "renpy/lint.py", line 1112, in lint\n')
    ONLY_TOTAL = HDR + u'The game contains 1,403 dialogue blocks\n'
    BAD = HDR + (u'The game contains 1,403 dialogue blocks\n'
                 u'The de_DE translation contains 1,200 dialogue blocks\n')
    j_ok = jl(HDR + STATS, ['en_US'], 8)
    j_ex = jl(BAD, ['de_DE'], 8)
    cases = [
        (u'正对照：完整报告 → ok', jl(HDR + STATS, [], 8)[0] == 'ok'),
        (u'负对照①（历史假绿）：崩在半途、报告头已打 → 必须抓到',
         jl(HDR + TB, [], 8)[0] == 'crash'),
        (u'负对照②：无崩溃标志但统计行缺失（输出被截断）',
         jl(HDR + u'some warning line\n', [], 8)[0] == 'incomplete'),
        (u'负对照③：只有总数没有各语统计（有 tl 文件）',
         jl(ONLY_TOTAL, [], 8)[0] == 'incomplete'),
        (u'正对照③b：同样输出但无 tl 文件时不得误伤',
         jl(ONLY_TOTAL, [], 0)[0] == 'ok'),
        (u'负对照④：完全空输出 → empty', jl('', [], 8)[0] == 'empty'),
        (u'负对照⑤：块数不符 → mismatch', jl(BAD, [], 8)[0] == 'mismatch'),
        (u'正对照⑤b：豁免语言不判不符', jl(BAD, ['de_DE'], 8)[0] == 'ok'),
        (u'正对照⑤c（豁免但记数）：未漂移语言的源文数与各语块数原样带出',
         j_ok[2] == 1403 and j_ok[3] == [('de_DE', '1,403')]),
        (u'正对照⑤d（豁免但记数）：漂移语言的块数原串也必须带出（只登记不判失败）',
         j_ex[2] == 1403 and j_ex[3] == [('de_DE', '1,200')]),
        (u'元数锁：三条真报错分支（errs / load_race / crash）都必须可四元组解包，'
         u'且 detail 里的真错误一行不许丢',
         all(len(jl(x, [], 8)) == 4 and jl(x, [], 8)[1].strip()
             for x in (HDR + u'game/tl/ru_RU/scripts/day03.rpy:12: Unknown string format code.\n',
                       HDR + u'Could not load game/tl/ru_RU/scripts/day03.rpyc.\n',
                       HDR + TB))),
        (u'负对照⑥：真译文错误 → errs',
         judge_lint(HDR + STATS + u'game/tl/de_DE/scripts/day01.rpy:12: end of line expected.\n',
                    [], 8)[0] == 'errs'),
        (u'负对照⑦：全是 Could not load → load_race（可重试）',
         judge_lint(HDR + STATS + u'Could not load game/tl/de_DE/scripts/day01.rpyc.\n',
                    [], 8)[0] == 'load_race'),
    ]
    bad = 0
    print(u'=== verify_gate.py 判定逻辑自检（内置夹具，不跑引擎、不碰项目文件）===')
    for label, ok in cases:
        print(u'  [%s] %s' % (u'PASS' if ok else u'FAIL', label))
        if not ok:
            bad += 1
    print(u'verify_gate selftest %s（断言 %d 项，本数字由自检当场数出，勿抄进文档）'
          % (u'PASS' if not bad else u'FAIL——%d 项不过' % bad, len(cases)))
    return 1 if bad else 0


USAGE = (
    '用法: python verify_gate.py --project <项目根> [--renpy <renpy.exe路径>]\n'
    '                          [--langs a,b] [--exempt-blocks c,d] [--help]\n'
    '  --project        项目根目录（含 game/）；缺省自当前工作目录向上探测\n'
    '  --renpy          renpy.exe 路径（只用于启动引擎）；缺省自动探测 ~/.cache/renforge/sdks 下最新版本\n'
          '                     ⚠ 要捕获 lint 输出请走内置解释器 + renpy.py（renpy.exe 在 1> 重定向下拿到 0 字节，零输出≠通过）\n'
    '  --langs          只验指定语言（逗号分隔）；缺省全部\n'
    '  --exempt-blocks  块数核对豁免语言（逗号分隔）；缺省无豁免\n'
    '  --baseline       豁免语言块数留档文件；缺省 <项目根>/gate_block_baseline.json\n'
    '  --selftest       只跑 lint 判定逻辑自检（含负对照），不碰项目文件、不跑引擎\n'
    '  --help           只打印本用法说明，零副作用（不删缓存、不启游戏、不跑 lint）\n'
)

# 无副作用用法探测：--help 或无法辨认的参数一律只打印用法并以退出码 0 结束，
# 绝不落入下面的四步主流程（清缓存/试启动/lint 全是有全局副作用的动作）。
# --selftest 与正常调用行为保持不变。
_known_flags = {'--project', '--renpy', '--langs', '--exempt-blocks', '--baseline', '--selftest', '--help'}
if '--selftest' not in sys.argv:
    _rest = sys.argv[1:]
    _unknown = []
    if '-h' in _rest or '--help' in _rest:
        print(USAGE)
        sys.exit(0)
    _i = 0
    while _i < len(_rest):
        tok = _rest[_i]
        if tok in _known_flags:
            # 带值参数：值不算陌生 token（--help 紧跟在值后面仍能被上面整表扫到）
            if tok != '--selftest' and _i + 1 < len(_rest):
                _i += 1
        elif tok.startswith('-'):
            # 只拦"长得像选项却认不出来"的 token（打错/杜撰的参数）；
            # 裸位置参数维持原有"被忽略"行为，防误伤历史调用写法
            _unknown.append(tok)
        _i += 1
    if _unknown:
        print('无法辨认的参数: %s' % ' '.join(_unknown))
        print(USAGE)
        sys.exit(0)

if '--selftest' in sys.argv:
    sys.exit(_selftest())

ROOT = _find_root()


BASELINE_PATH = _arg('--baseline') or os.path.join(
    ROOT if 'ROOT' in dir() else os.getcwd(), 'gate_block_baseline.json')
EXEMPT_STATS = {}  # 运行期收集：豁免语言实际块数（闸全过后回写留档）


def report_exempt_blocks(src_cnt, stats):
    """豁免但记数：豁免语言照常打印实际块数，并与上次留档值求差写入日志。
    只登记事实不判失败——漂移是合法拆合拍还是翻译损伤，留给台账事后定性。"""
    global EXEMPT_STATS
    if not exempt_blocks or src_cnt is None:
        return
    try:
        base = json.load(io.open(BASELINE_PATH, encoding='utf-8'))
        prev = base.get('gate_block_counts', {})
    except (IOError, OSError, ValueError):
        prev = {}
    stats_map = dict(stats)
    for lang in exempt_blocks:
        got = stats_map.get(lang)
        if got is None:
            print('  豁免语言 %s：本轮 lint 未报出块数（无法记数）' % lang)
            continue
        cnt = int(got.replace(',', ''))
        EXEMPT_STATS[lang] = cnt
        pv = prev.get(lang)
        if pv is None:
            print('  豁免语言 %s 实际块数 %d（源文 %d，差 %s%d；无上次留档，本轮记为基线）'
                  % (lang, cnt, src_cnt, '+' if cnt >= src_cnt else '-', abs(cnt - src_cnt)))
        else:
            arrow = '+%d' % (cnt - pv) if cnt >= pv else '-%d' % (pv - cnt)
            note = '' if cnt == pv else '  ←漂移，需台账定性'
            print('  豁免语言 %s 实际块数 %d（上次留档 %d，差 %s；vs 源文 %d：%s%d）%s'
                  % (lang, cnt, pv, arrow, src_cnt,
                     '+' if cnt >= src_cnt else '-', abs(cnt - src_cnt), note))


def save_baseline():
    """GATE PASS 后回写留档：记录本次豁免语言实际块数，供下轮求差。"""
    if not EXEMPT_STATS:
        return
    try:
        base = json.load(io.open(BASELINE_PATH, encoding='utf-8'))
        if not isinstance(base, dict):
            base = {}
    except (IOError, OSError, ValueError):
        base = {}
    counts = base.get('gate_block_counts', {})
    counts.update(EXEMPT_STATS)
    base['gate_block_counts'] = counts
    io.open(BASELINE_PATH, 'w', encoding='utf-8').write(
        json.dumps(base, ensure_ascii=False, indent=2) + '\n')
    print('  豁免语言块数已留档：%s → %s'
          % (', '.join('%s=%d' % kv for kv in sorted(EXEMPT_STATS.items())), BASELINE_PATH))

TL = os.path.join(ROOT, 'game', 'tl')
CACHE = os.path.join(ROOT, 'game', 'cache')
RENPY = _find_renpy()
langs = _arg('--langs')
langs = langs.split(',') if langs else None
exempt_blocks = _arg('--exempt-blocks')
exempt_blocks = exempt_blocks.split(',') if exempt_blocks else []
SPK = re.compile(r'^([A-Za-z_]\w*)\s+')
SKIP = ('translate ', 'old ', 'label ', 'define ', 'init ', 'style ',
        'menu', 'if ', 'elif ', 'else:', 'jump ', 'call ', 'return', 'scene ',
        'show ', 'play ', 'queue ', 'stop ', 'with ', 'window ', 'python', '$',
        'voice ', 'pause', 'pass')
TAIL_OK = re.compile(r'^(nointeract|with\s+\S+|extend)\s*$')


def analyze(rest):
    """连续切字符串字面量；返回 (个数, 尾部文本)；未闭合 None"""
    cnt, i, n = 0, 0, len(rest)
    while i < n:
        while i < n and rest[i] in ' \t':
            i += 1
        if i >= n:
            break
        if rest[i] != '"':
            break
        j = i + 1
        while j < n:
            if rest[j] == '\\':
                j += 2
                continue
            if rest[j] == '"':
                break
            j += 1
        if j >= n:
            return None
        cnt += 1
        i = j + 1
    return cnt, rest[i:].strip()


bad = []
files = []
for lang in sorted(os.listdir(TL)):
    if langs and lang not in langs:
        continue
    if lang == 'None' or not os.path.isdir(os.path.join(TL, lang)):
        continue
    for r, _, fs in os.walk(os.path.join(TL, lang)):
        for f in fs:
            if f.endswith('.rpy'):
                files.append((lang, os.path.join(r, f)))

print('[1/4] 独立解析核验 %d 个文件……' % len(files))
for lang, path in files:
    lines = io.open(path, encoding='utf-8').read().split('\n')
    i, N = 0, len(lines)
    while i < N:
        ln = lines[i]
        s = ln.strip()
        i += 1
        if not s or s.startswith('#'):
            continue
        # 三引号多行串（Ren'Py 合法）：new """… / 说话人 """…（如 poetry """…）/ 独立 """…
        # 2026-09-11 修：原只认 `new """` 与裸 `"""`，漏认「说话人＋三引号」的多行诗，
        # 会对 poetry """…""" 误报 exit(1)（实证命中 en_US day03.rpy:571、ru_RU day03.rpy:569）。
        tri = None
        mtri = re.match(r'^(?:new|old|[A-Za-z_]\w*)?\s*(""".*)$', s)
        if mtri:
            tri = mtri.group(1)
        if tri is not None:
            if tri[3:].find('"""') < 0:  # 闭合不在本行，向下找
                closed = False
                while i < N:
                    if '"""' in lines[i]:
                        closed = True
                        i += 1
                        break
                    i += 1
                if not closed:
                    bad.append('%s %s:%d [三引号串未闭合]' % (lang, os.path.basename(path), i))
            continue
        if s.startswith('new '):
            res = analyze(s[4:].strip())
            if res is None or res[0] != 1 or res[1]:
                bad.append('%s %s:%d [new行形态异常] %s' % (lang, os.path.basename(path), i, s[:80]))
            continue
        if any(s.startswith(k) for k in SKIP) or '"' not in s:
            continue
        m = SPK.match(s)
        rest = s[m.end():] if m else s
        if not rest.startswith('"'):
            continue
        res = analyze(rest)
        if res is None:
            bad.append('%s %s:%d [串未闭合/引号未转义] %s' % (lang, os.path.basename(path), i, s[:80]))
            continue
        cnt, tail = res
        if cnt == 1 and tail and not TAIL_OK.match(tail):
            # 容忍台词后尾随注释（"..." #备注 的合法行）：去掉 #注释再判
            tail2 = re.sub(r'#.*$', '', tail).strip()
            if tail2 and not TAIL_OK.match(tail2):
                bad.append('%s %s:%d [串后多余内容] %s' % (lang, os.path.basename(path), i, s[:80]))
        elif cnt >= 3:
            bad.append('%s %s:%d [三串以上] %s' % (lang, os.path.basename(path), i, s[:80]))
if bad:
    print('独立解析发现 %d 处问题:' % len(bad))
    for b in bad:
        print('  ' + b)
    sys.exit(1)
print('  通过，0 处问题')

print('[2/4] 清编译缓存（防缓存掩盖语法错误）……')
n = 0
for lang, path in files:
    c = path + 'c'
    if os.path.exists(c):
        os.remove(c)
        n += 1
if os.path.isdir(CACHE):
    for f in os.listdir(CACHE):
        p = os.path.join(CACHE, f)
        if os.path.isfile(p):
            os.remove(p)
            n += 1
print('  已删 %d 个缓存文件' % n)

# 孤儿编译件探测：.rpyc 对应的 .rpy 已不存在时仍会被引擎加载并覆盖真实定义（实战事故：
# 临时诊断文件的孤儿 rpyc 替换了主菜单屏幕，且删除工具可能静默失败，必须探测兜底）
orphans = []
for r, _, fs in os.walk(os.path.join(ROOT, 'game')):
    if os.path.basename(r) == 'cache':
        continue
    for f in fs:
        if f.endswith('.rpyc') and not os.path.exists(os.path.join(r, f[:-1])):
            orphans.append(os.path.join(r, f))
if orphans:
    print('发现孤儿编译件（.rpyc 无对应 .rpy，会被引擎加载并覆盖真实定义，必须删除）:')
    for o in orphans:
        print('  ' + o)
    sys.exit(1)


def run_lint():
    # 两类瞬态自动稍候重试，最多 3 轮；真实译文错误不重试直接报：
    #   ① 杀进程后偶发单个 .rpyc "Could not load"（每次文件不同，疑杀进程与写盘竞态）
    #   ② lint 自身崩在半途（实测 OSError [Errno 22]，栈顶在 renpy/log.py 的 flush）——
    #      崩点若在块数统计之前，旧版会因"译文层错误行为空"直接判通过＝假绿
    for attempt in range(3):
        r = subprocess.run([RENPY, ROOT, 'lint'], shell=False, capture_output=True,
                           text=True, encoding='utf-8', errors='replace')
        out = (r.stdout or '') + (r.stderr or '')
        verdict, detail, src_cnt, stats = judge_lint(out, exempt_blocks, len(files))
        if verdict in ('load_race', 'crash') and attempt < 2:
            print('  lint %s（疑瞬态），稍候重试……'
                  % ('遇 "Could not load"' if verdict == 'load_race' else '崩在半途'))
            print('    ' + str(detail).split('\n')[0][:160])
            time.sleep(4)
            continue
        if verdict == 'empty':
            print('lint 空输出（缓存短路或异常，不可信）:')
            print(detail)
            sys.exit(1)
        if verdict in ('errs', 'load_race'):
            print('lint 发现译文层错误:')
            print(detail)
            sys.exit(1)
        if verdict == 'crash':
            print('lint 崩在半途，报告不完整（3 轮重试均未跑完，不可信，不得当作零错误）:')
            print(detail)
            sys.exit(1)
        if verdict == 'incomplete':
            print('lint 报告不完整（%s）——lint 未跑完，不可信:' % detail)
            print(out[-1500:])
            sys.exit(1)
        if verdict == 'mismatch':
            print('!! 译文块数与源文不符（疑似缺块/多块，需排查）:')
            print(detail)
            sys.exit(1)
        print('  lint 通过：零译文层错误，各语块数均为 %s（豁免: %s）'
              % (detail, ','.join(exempt_blocks) or '无'))
        report_exempt_blocks(src_cnt, stats)
        return


print('[3/4] 限时试启动一次，触发全量真重编译（语法错会立即报）……')
err_txt = os.path.join(ROOT, 'errors.txt')
before = os.path.getmtime(err_txt) if os.path.exists(err_txt) else 0
p = subprocess.Popen([RENPY, ROOT], shell=False,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
try:
    out, _ = p.communicate(timeout=75)
    txt = (out or b'').decode('utf-8', 'replace').strip()
    # 快速退出：要么解析报错，要么其它启动失败——都算不过；把输出交给用户看
    if txt:
        print('试启动提前退出，输出如下（有内容即需排查）:')
        print(txt[:4000])
        sys.exit(1)
    print('  试启动无报错输出')
except subprocess.TimeoutExpired:
    # 75 秒仍在运行＝解析全过、游戏已正常启动（窗口还在），收掉它
    p.kill()
    try:
        p.communicate(timeout=15)
    except Exception:
        pass
    print('  75 秒内游戏正常启动未报错（已自动关掉窗口），解析全过')
# 杀进程后稍候，等操作系统放完文件句柄，避免紧接的 lint 偶发单个 .rpyc "Could not load"
# （实战观测：每次文件不同的瞬态误报，复跑即过，疑似杀进程与写盘竞态）
time.sleep(3)
if os.path.exists(err_txt) and os.path.getmtime(err_txt) > before:
    print('errors.txt 有新报错，内容如下:')
    print(io.open(err_txt, encoding='utf-8', errors='replace').read()[:3000])
    sys.exit(1)

print('[4/4] 官方 lint + .rpyc 真解析核对……')
run_lint()
miss = [p for _, p in files if not os.path.exists(p + 'c')]
if miss:
    print('以下文件未生成编译产物（未真正参与解析，必须排查）:')
    for p in miss:
        print('  ' + p)
    sys.exit(1)
print('  %d 个 tl 文件全部重新生成 .rpyc（真解析确认）' % len(files))

save_baseline()
print('GATE PASS —— 独立解析 + 清缓存真重编译 + 官方 lint 全过')
