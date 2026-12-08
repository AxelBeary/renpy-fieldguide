# -*- coding: utf-8 -*-
r"""标点登记表 punct_registry.json 的生成器与校验器（用户级通用，随 renpy-vn-translation 技能分发）。

**它只生成"零预填骨架"，绝不生成任何默认字形。** 预填＝替用户拍板，是本库铁律禁止的。

- 探测语种：逐字复用 punct_native / audit_all 的口径——`game/tl/*` 里的真实目录名
  （跳过 `None`/`cache`/`.`/`_` 前缀），不引入第二套语言码真相。
- 模板顶层只写三个下划线元键：`_comment` / `_usage` / `_pending`；
  没有任何槽被拍板的语言**整键缺席**（缺席 → 读取侧打 WARN「形未在项目登记，拒绝落盘」且退出码非 0）。
- 槽位三态（本文件与读取侧共用，别再用"空值＝禁用"这种含混说法）：
  * 已拍板（锁定）＝ 槽里是真形，如 `"\u2026\u2026"`、`["\u00ab","\u00bb"]`、`"keep_nbsp"`；
  * 未拍板（未锁定）＝ 槽值为 `null` / 空数组 / 该槽缺失 → 读取侧必须报「未锁定」并给出补键命令，
    **绝不回退去猜技能内置 PROFILES 的默认形**（内置默认形属伪锁定源）；
  * 整语键缺席 ＝ 该语的槽一个都没拍板（读取侧同样按未锁定处理、同样拒绝落盘）。
    登记表里**没有任何一种值表示"禁用这门语言"**；"本轮不碰这门语"由读取侧的 `--lang/--langs` 表达，不由本表表达。
  空串 `""` 不属于三态，它是**数据事故**（会把全篇省略号整段删掉且不报错），校验器零容忍；
  但**空白字符不是空串**——U+00A0／U+202F 正是 `spacing.before_high_punct` 的合法拍板形（法语在高标点前强制不换行空格），
  用 `.strip()` 判空会把它们误拒成"空串"，那等于把这张表最有用的一槽锁死在拍不了板的状态。
- 承载的槽位：`ellipsis`，以及本次新开的**可选**键位 `quotes.outer` / `quotes.inner` /
  `dashes` / `spacing.before_high_punct` / `spacing.nbsp_policy`。可选项在骨架里一律给 `null`，
  键位存在但无值——这既不是"已拍板"也不是"禁用"，就是"还没查得到"。
- 注入拍板形只接受显式参数：
  `--decide <tl目录名>[.<槽>]=<U+XXXX[.n]|\uXXXX|枚举词>`；省略槽名即 `ellipsis`；
  成对槽用逗号分两段（`--decide fr_FR.quotes.outer=U+00AB,U+00BB`），
  `dashes` 用逗号列多个允许形。一律由 `chr(int(hex,16))` 构造、`json.dumps(ensure_ascii=True)`
  以 `\uXXXX` 转义落盘；落盘文件必须**纯 ASCII**（校验器拒收任何非 ASCII 字节）。
- 幂等不覆盖：`--out` 已存在即报错退出，退出码 3（照 termdb_init.py 的先例）。
- 往已存在的表追加拍板形走 `decide` 子命令。纪律：表不在 → `[MISSING]` rc=2；
  原表不合规 → 先修再追加 rc=1；同槽改形 → `[CONFLICT]` rc=3 且文件一字节不动；
  **同槽同形重跑 → `[ALREADY]` 非 0**（幂等但不许报 0：rc=0 会让上层以为"刚拍板了一枚新形"，那是假绿）；
  无 `--basis` → 拒。
- 来历（历史事件，不是现状数字）：2026-09-03 之前，某项目 es/pt/th/ko 四语的**内置默认档案**
  与该项目拍板形冲突，`--lang all --dry` 实测会改写 420 行定稿句。根因＝工具/模板里预填了
  默认字形。本文件把这条钉成可执行不变量：`no_preset_glyph()` + `prefilled_unrequested_slots()`。
- 另一次实测事故（2026-10-05）：把"槽里是 null / 空数组"误读成"这门语禁用"，写入侧拿着
  空串去 `re.sub`，整段省略号被删。所以三态里"未拍板"必须是一等状态，不许再塌进"禁用"。

用法：
  python punct_registry_init.py init --tl <项目>/game/tl --out <项目>/AGENTS/docs/punct_registry.json
  python punct_registry_init.py init --tl <项目>/game/tl --out <登记表> --recommended --project <项目根>
     （推荐模板起表：逐格先过 status 白名单门禁（只有 decided/recommended 可采纳，AMBIGUOUS／未知／缺
       status 降 null，未知值整份拒收非 0），再过字体实测门禁——两道独立，任一不过都不写入形）
  python punct_registry_init.py init --tl <项目>/game/tl --out <登记表> --decide ko_KR=U+2026.2 --basis 'glossary 总纲第 7 条'
  python punct_registry_init.py decide --registry <已存在的登记表> --tl <项目>/game/tl --decide ko_KR=U+2026.2 --basis 'glossary 总纲第 7 条'
  python punct_registry_init.py decide --registry <登记表> --tl <项目>/game/tl --decide fr_FR.quotes.outer=U+00AB,U+00BB --basis '排版规范'
  python punct_registry_init.py check --registry <登记表> --tl <项目>/game/tl
  python punct_registry_init.py selftest

退出码：0 通过；1 校验/自检失败；2 参数或文件非法；3 目标已存在（幂等拒绝覆盖）、decide 改判冲突、
或 decide 幂等重跑（同槽同形、无新写入）。
"""
import argparse, hashlib, io, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PUNCT_NATIVE = os.path.join(HERE, "punct_native.py")
DEFAULT_LANG_MAP = os.path.normpath(
    os.path.join(HERE, "..", "..", "vn-termdb", "scripts", "lang_map.json"))
# 推荐模板（交付物①）：随 vn-termdb 技能分发，init --recommended 从这里起表（可 --template 覆盖）。
DEFAULT_RECOMMENDED_TEMPLATE = os.path.normpath(
    os.path.join(HERE, "..", "..", "vn-termdb", "references", "punct-registry-recommended.json"))
META_KEYS = ("_comment", "_usage", "_pending")

# --- 槽位模型（唯一事实源：读取侧 punct_native / punct_guard / punct_normalize 按同一批键名取值） ---
# kind: form=单一形字符串 | pair=[开,闭] | forms=允许形集合 | form_or_none=形或字面 none | enum=枚举词
SLOT_KINDS = {
    "ellipsis": "form",
    "quotes.outer": "pair",
    "quotes.inner": "pair",
    "dashes": "forms",
    "spacing.before_high_punct": "form_or_none",
    "spacing.nbsp_policy": "enum",
}
SLOT_PATHS = ("ellipsis", "quotes.outer", "quotes.inner", "dashes",
              "spacing.before_high_punct", "spacing.nbsp_policy")
NBSP_POLICIES = ("keep_nbsp", "keep_narrow_nbsp", "keep_plain_space", "as_is")
MISSING = object()

SPEC_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*)(?:\.([A-Za-z_][A-Za-z0-9_.]*))?=(.+)$")
# 字形只能由码点给出：U+XXXX[.n] 或 \uXXXX（后者让用户能直接把表里的转义抄进命令行）
GLYPH_TOKEN = re.compile(r"U\+([0-9A-Fa-f]{4,6})(?:\.(\d{1,2}))?|\\u([0-9A-Fa-f]{4})")

# 生成器源码里禁止出现的"拍板形字面量"（出现即说明有人把某语言的定案字形硬编进了工具）。
# 注：U+2013/U+2014 不列——中文行文本身就用全角破折号，纳入会误伤源码；
# dashes 槽位的零预填由值级断言 prefilled_unrequested_slots() 兜住。
FORBIDDEN_SOURCE_GLYPHS = (0x2026, 0x00b7, 0x201c, 0x201d, 0x2018, 0x2019,
                           0x00ab, 0x00bb, 0x00a0, 0x202f, 0x2009)

COMMENT = ("punct_registry.json：本项目各语标点锁定形的唯一事实源（punct_native / punct_guard / "
           "punct_normalize --registry 吃它）。键名必须逐字等于 game/tl/<目录名>；码点一律写 \\uXXXX 转义，"
           "文件内不得出现任何标点字面量。槽位三态：槽里是实形＝已拍板（锁定）；槽值是 null、空数组或缺该槽＝"
           "未拍板（未锁定，读取侧必须报未锁定并指向 decide，不许回退技能内置默认形）；整语键缺席＝该语一个槽都没拍板，"
           "读取侧同样按未锁定处理。本表没有任何一种值表示\"禁用这门语言\"——不参与本轮施工由读取侧 --lang/--langs 表达。"
           "空串 \"\" 是数据事故（会消掉整段标点），任何情况下都不许写；但空白字符（U+00A0／U+202F 等）不是空串，"
           "它们是 spacing.before_high_punct 的合法拍板形。")
USAGE = ("生成：python <技能>/renpy-vn-translation/scripts/punct_registry_init.py init --tl <项目>/game/tl "
         "--out <项目>/AGENTS/docs/punct_registry.json；拍板注入：--decide '<语>[.<槽>]=U+XXXX[.n]' --basis '<出处>'"
         "（槽位：%s）；复检：同脚本 check 子命令。字段字典见 references/punct-registry-schema.md。"
         % ", ".join(SLOT_PATHS))


def scan_source_for_glyphs(text):
    """源码里的拍板形字面量扫描（可复用于假对照：喂一份含字面量的假源码，必须被抓到）。"""
    return ["U+%04X" % cp for cp in FORBIDDEN_SOURCE_GLYPHS if chr(cp) in text]


def no_preset_glyph():
    r"""可执行不变量：本文件源码里不得出现任何拍板形字面量（预填默认字形的病根）。"""
    with io.open(__file__, encoding="utf-8") as _f:
        _src = _f.read()
    hits = scan_source_for_glyphs(_src)
    if hits:
        raise AssertionError("生成器源码内出现拍板形字面量 %s：预填＝替用户拍板，禁止"
                             % ", ".join(hits))


def detect_tl_langs(tl_root):
    """项目真实语种＝game/tl 下的目录名（与 punct_native / audit_all 同一口径）。"""
    if not os.path.isdir(tl_root):
        raise SystemExit("[!] tl 目录不存在：%s" % tl_root)
    return sorted(
        d for d in os.listdir(tl_root)
        if os.path.isdir(os.path.join(tl_root, d))
        and d not in ("None", "cache")
        and not d.startswith(".") and not d.startswith("_"))


def load_lang_map(path=None):
    """短码 -> locale 形 的桥表（缺省读 vn-termdb/scripts/lang_map.json，可 --lang-map 注入）。"""
    p = path or DEFAULT_LANG_MAP
    if not os.path.isfile(p):
        return {}
    with io.open(p, encoding="utf-8") as f:
        return (json.load(f) or {}).get("langs") or {}


def _glyph_form(tok, ctx):
    r"""把 `U+XXXX[.n]` / `\uXXXX` 序列构形成字符串；掺进任何字面量即拒（字形只能由码点显式给出）。"""
    s = (tok or "").strip()
    out, cur = [], 0
    for m in GLYPH_TOKEN.finditer(s):
        if s[cur:m.start()].strip():
            raise SystemExit("[!] %s：混入了非码点文本 %r —— 字形只能由 U+XXXX 或 \\uXXXX 给出"
                             % (ctx, s[cur:m.start()]))
        if m.group(1) is not None:
            out.append(chr(int(m.group(1), 16)) * (int(m.group(2)) if m.group(2) else 1))
        else:
            out.append(chr(int(m.group(3), 16)))
        cur = m.end()
    if s[cur:].strip():
        raise SystemExit("[!] %s：混入了非码点文本 %r —— 字形只能由 U+XXXX 或 \\uXXXX 给出"
                         % (ctx, s[cur:]))
    if not out:
        raise SystemExit("[!] %s：没有给出任何码点" % ctx)
    return "".join(out)


def parse_decide(spec):
    """`lang[.slot]=形` -> (lang, slot, value)。槽名省略即 ellipsis（向后兼容旧命令）。"""
    m = SPEC_RE.match(spec.strip())
    if not m:
        raise SystemExit("[!] --decide 形如 lang[.slot]=U+XXXX[.n]（可重复），拒绝其他写法：%r"
                         "——字形只能由码点显式给出" % spec)
    lang, slot, rhs = m.group(1), (m.group(2) or "ellipsis"), m.group(3)
    if slot not in SLOT_KINDS:
        raise SystemExit("[!] %s 的槽位 %r 不在本表承载范围：可用槽 %s"
                         % (lang, slot, ", ".join(SLOT_PATHS)))
    kind, ctx = SLOT_KINDS[slot], "%s.%s" % (lang, slot)
    if kind == "form":
        return lang, slot, _glyph_form(rhs, ctx)
    if kind == "form_or_none":
        if rhs.strip().lower() == "none":
            return lang, slot, "none"
        return lang, slot, _glyph_form(rhs, ctx)
    if kind == "enum":
        val = rhs.strip()
        if val not in NBSP_POLICIES:
            raise SystemExit("[!] %s 只接受枚举 %s（要留待拍板就别登记这个槽），收到 %r"
                             % (ctx, "|".join(NBSP_POLICIES), val))
        return lang, slot, val
    parts = rhs.split(",")
    if kind == "pair":
        if len(parts) != 2:
            raise SystemExit("[!] %s 要给成对两形（开,闭），收到 %d 段：%r" % (ctx, len(parts), rhs))
        return lang, slot, [_glyph_form(parts[0], ctx + " 开形"), _glyph_form(parts[1], ctx + " 闭形")]
    return lang, slot, [_glyph_form(p, "%s 第%d形" % (ctx, i + 1))
                        for i, p in enumerate(parts) if p.strip()]


def new_entry():
    """零预填骨架：所有槽位都在、值全是 null（null＝未拍板，不是禁用）。"""
    return {"ellipsis": None,
            "quotes": {"outer": None, "inner": None},
            "dashes": None,
            "spacing": {"before_high_punct": None, "nbsp_policy": None},
            "basis": None, "status": "decided"}


def get_slot(prof, path):
    node = prof
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return MISSING
        node = node[part]
    return node


def set_slot(prof, path, value):
    parts = path.split(".")
    node = prof
    for part in parts[:-1]:
        if not isinstance(node.get(part), dict):
            node[part] = {}
        node = node[part]
    node[parts[-1]] = value


def slot_undecided(v):
    """未拍板判定：缺槽 / null / 空数组 / 子骨架全空。空串不是未拍板——那是数据事故，另判。"""
    if v is MISSING or v is None:
        return True
    if isinstance(v, list) and not v:
        return True
    if isinstance(v, dict):
        return all(slot_undecided(x) for x in v.values())
    return False


def locked_slots(prof):
    return [p for p in SLOT_PATHS if not slot_undecided(get_slot(prof, p))]


def undecided_slots(prof):
    return [p for p in SLOT_PATHS if slot_undecided(get_slot(prof, p))]


def prefilled_unrequested_slots(data, requested):
    """预填检测器：requested 是本次被显式拍板过的 (lang, slot) 集合；
    任何不在集合里却带实形的槽，都是"生成器替用户拍了板"，必须点名。"""
    hits = []
    for lang, prof in (data or {}).items():
        if lang.startswith("_") or not isinstance(prof, dict):
            continue
        for path in SLOT_PATHS:
            if (lang, path) in requested:
                continue
            if not slot_undecided(get_slot(prof, path)):
                hits.append("%s.%s" % (lang, path))
    return hits


def validate(data, raw, tl_langs):
    """结构校验，返回错误列表（空表＝通过）。未拍板槽合法；空串/污染/形状错零容忍。"""
    errs = []
    if not raw.isascii():
        errs.append("登记表必须全 ASCII：码点写 \\uXXXX 转义，文件里不得出现标点字面量（发现非 ASCII 字节）")
    if not isinstance(data, dict):
        return ["顶层必须是 JSON 对象"]
    for key, prof in data.items():
        if key.startswith("_"):
            if key not in META_KEYS:
                errs.append("未知的下划线元键 %r：顶层只允许 %s 加语言目录名键"
                            % (key, " / ".join(META_KEYS)))
            if key == "_pending" and not isinstance(prof, list):
                errs.append("_pending 必须是待拍板语言的目录名数组")
            continue
        if tl_langs and key not in tl_langs:
            errs.append("语言键 %r 不在 game/tl 实际目录里（必须逐字等于 tl 目录名，"
                        "否则 punct_native 拼不出路径并整语静默）" % key)
        if not isinstance(prof, dict):
            errs.append("%s 的值必须是对象，槽位：%s" % (key, ", ".join(SLOT_PATHS)))
            continue
        decided = []
        for path in SLOT_PATHS:
            v = get_slot(prof, path)
            if slot_undecided(v):
                continue                      # 未拍板：合法状态，交给读取侧报「未锁定」
            if path == "spacing.before_high_punct" and v == "none":
                decided.append(path)
                continue
            if path == "spacing.nbsp_policy":
                if not isinstance(v, str) or v not in NBSP_POLICIES:
                    errs.append("%s.spacing.nbsp_policy 必须是枚举 %s（实得 %r）"
                                % (key, "|".join(NBSP_POLICIES), v))
                else:
                    decided.append(path)
                continue
            vals = [v] if isinstance(v, str) else (v if isinstance(v, list) else None)
            if vals is None:
                errs.append("%s.%s 的值类型非法 %r：只能是形字符串、[开,闭]、允许形数组，或 null"
                            % (key, path, v))
                continue
            # 只把**逐字空串**当消字机（与 punct_guard._slot_violation 的 `not p`、
            # punct_normalize.slot_state 的 `== ""` 同口径）；U+00A0／U+202F 是 before_high_punct 的合法形，
            # 绝不能用 .strip() 判空——那会让这一槽在法语等语言上根本拍不了板。
            if isinstance(v, str) and v == "":
                errs.append("%s.%s 是空串：空串会把全篇该标点整段删掉且不报错（2026-10-05 实测事故）。"
                            "要表达未拍板请写 null，要表达本轮不碰这门语请由读取侧 --lang/--langs 表达——空串两者都不是" % (key, path))
                continue
            if isinstance(v, list) and path in ("quotes.outer", "quotes.inner") and len(v) != 2:
                errs.append("%s.%s 必须是 [开,闭] 两形，实得 %d 项" % (key, path, len(v)))
                continue
            bad = False
            for i, item in enumerate(vals):
                if not isinstance(item, str) or item == "":
                    errs.append("%s.%s 第%d项是逐字空串 %r：空串＝消字机（空白字符不算空串，它是合法形）"
                                % (key, path, i + 1, item))
                    bad = True
                elif "\\" in item:
                    errs.append("%s.%s 第%d项含反斜杠 %r：这是双反斜杠污染（写成两个反斜杠加 uXXXX），"
                                "json.load 会得到 %d 个字符的假形" % (key, path, i + 1, item, len(item)))
                    bad = True
            if not bad:
                decided.append(path)
        if decided and not str(prof.get("basis", "") or "").strip():
            errs.append("%s 缺 basis（拍板出处）：已锁定 %s 却无依据的码点形不许登记"
                        % (key, ",".join(decided)))
    return errs


# ============ 落点守卫（2026-10-09 FA-1/FA-4 认证补，纯插入）============
# 病灶：--out/--registry 指进技能目录树时过去**照写不误**（rc=0、父目录还自动新建），
# 而技能目录全机共享，写进去就是跨项目污染；同族 gen_whitelist/audit_all 早有 [POLLUTION]，
# 本脚本是这条防线上唯一的不对称缺口（FA-4 在假项目上实跑 --out 指进技能 scripts 目录，
# 文件真落盘、rc=0、无任何标签，据此证伪了文档里"会被 [POLLUTION] 拒"的说法）。
# 口径：不写死任何用户路径——技能根由 __file__ 反推（HERE/../..），判据走 realpath 前缀，
# 换机、换盘符、技能整体迁移都跟着走；rc=3 与标签名照 gen_whitelist 对齐，好让上层同一套分流。
SKILL_ROOT = os.path.realpath(os.path.normpath(os.path.join(HERE, "..", "..")))


def _canon(p):
    r"""规范化到可比较形态：剥 MS-DOS 长路径前缀（问号式）与 unicode 路径前缀、展开 ~、realpath、统一大小写与分隔符。
    已知上限（GA-3 实测登记，不假装防住）：硬链接指向树内真身在纯 stdlib 下不可判；
    8.3 短名（本机 AGENTS~1 确实存在）与 junction 依赖系统调用，realpath 覆盖不到的那部分算残余风险。"""
    s = os.path.expanduser(p)
    for pre in (u"\\\\?\\UNC\\" if os.name == "nt" else u"\\\\?\\", u"\\\\.\\", u"\\\\?\\" if os.name == "nt" else u""):
        if pre and s.lower().startswith(pre.lower()):
            s = ("\\\\" + s[len(pre):]) if pre.upper().startswith("\\\\?\\UNC") else s[len(pre):]
            break
    try:
        s = os.path.realpath(s)
    except Exception:
        pass
    return os.path.normcase(os.path.normpath(s))


def guard_target(path, kind):
    """落点指进技能目录树即 [POLLUTION] 拒收（rc=3，目标不创建、本轮零写盘）。"""
    tgt = _canon(path)
    root = _canon(SKILL_ROOT)
    if tgt == root or tgt.startswith(root + os.path.sep) or tgt.startswith(root + "/"):
        # 注意：raise SystemExit(字符串) 的退出码是 1，不是 3——要 rc=3 必须自己打印再退。
        print("[POLLUTION] %s 落在技能目录树内（技能根 %s）：技能全机共享，写进去即跨项目污染；"
              "产物一律落项目侧（如 <项目>\\AGENTS\\docs\\）。本轮零写盘，目标未创建。"
              % (kind, SKILL_ROOT))
        raise SystemExit(3)


def dump_json(path, data):
    """落盘：幂等拒绝覆盖（退出码 3）；写完立刻回读校验（纯 ASCII＋码点相等）。"""
    guard_target(path, "起表落点 --out")
    if os.path.exists(path):
        print("[!] 已存在，不覆盖：%s（要改请在原表上逐条登记，或先由人移走旧表）" % path)
        raise SystemExit(3)
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    text = json.dumps(data, ensure_ascii=True, indent=2) + "\n"
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    with io.open(path, encoding="utf-8") as f:
        raw = f.read()
    if not raw.isascii():
        raise SystemExit("[!] 落盘后仍含非 ASCII 字节，拒收：%s" % path)
    if json.loads(raw) != data:
        raise SystemExit("[!] 落盘回读与内存对象不等（码点污染），拒收：%s" % path)
    return path


def dump_json_inplace(path, data):
    """就地写回登记表。与 dump_json 共用落盘后校验（纯 ASCII＋回读等值），但没有
    "已存在即拒"——`decide` 的语义就是改这张表；不许覆盖的风险由 cmd_decide 逐槽挡住
    （同槽已登记且形不同 → [CONFLICT] 退 3，文件一字节不动）。先校验文本再写，
    绝不允许"写坏了再报错"。"""
    guard_target(path, "写回落点 --out/--registry")
    text = json.dumps(data, ensure_ascii=True, indent=2) + "\n"
    if not text.isascii():
        raise SystemExit("[!] 写回文本含非 ASCII 字节，拒绝落盘：%s" % path)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    with io.open(path, encoding="utf-8") as f:
        raw = f.read()
    if not raw.isascii():
        raise SystemExit("[!] 写回后仍含非 ASCII 字节，拒收：%s" % path)
    if json.loads(raw) != data:
        raise SystemExit("[!] 写回后读与内存对象不等（码点污染），拒收：%s" % path)
    return path


def build_template(langs, decided, basis, termdb_dirs=None):
    """decided 是 {(lang, slot): 形}。只给"被显式拍板过"的语言建条目；
    该条目的其余槽一律 null（零预填）。一槽都没拍板的语言仍整键缺席。"""
    hit_langs = sorted({lg for lg, _ in decided})
    data = {"_comment": COMMENT, "_usage": USAGE,
            "_pending": [l for l in langs if l not in hit_langs]}
    for lang in hit_langs:
        prof = new_entry()
        for (lg, slot), val in decided.items():
            if lg == lang:
                set_slot(prof, slot, val)
        prof["basis"] = basis
        data[lang] = prof
    if termdb_dirs is not None:
        only_dir = [l for l in langs if l not in termdb_dirs]
        only_db = [d for d in termdb_dirs if d not in langs]
        if only_dir:
            print("[!] 目录有库无（术语防回退对这些语言空转）：%s" % ", ".join(only_dir))
        if only_db:
            print("[!] 库有目录无（白名单空挂，译文里根本没有这门语言）：%s" % ", ".join(only_db))
    return data


def read_termdb_dirs(db, lang_map):
    """反查术语库里的语言码，用桥表映射成 tl 目录名（精确匹配，无前缀猜测）。"""
    try:
        import yaml
    except ImportError:
        print("[~] 无 PyYAML，跳过术语库反查（缺依赖就不出对账结论，不猜）")
        return None
    entries = []
    if os.path.isdir(db):
        for n in sorted(os.listdir(db)):
            if (n == "termdb.yaml" or n.startswith("termdb-")) and n.endswith(".yaml"):
                with io.open(os.path.join(db, n), encoding="utf-8") as f:
                    d = yaml.safe_load(f)
                if isinstance(d, list):
                    entries.extend(d)
    else:
        with io.open(db, encoding="utf-8") as f:
            d = yaml.safe_load(f)
        if isinstance(d, list):
            entries = d
    codes = set()
    for e in entries:
        for src in ("forms", "inflections", "bad_forms"):
            v = (e or {}).get(src)
            if isinstance(v, dict):
                codes.update(v.keys())
    return {lang_map.get(c, c) for c in codes}


# ============ 推荐模板 + 状态门禁 + 字体门禁（交付物②：init --recommended）============
# 采纳任何一格之前要连过**两道彼此独立**的门：
#  ① 状态门禁（本段）：模板该格的 status 必须在可采纳白名单里。用户授权原话——「查不到权威或
#    权威两可的一律维持未拍板、不得顶上」，所以 AMBIGUOUS / FONT-CONDITIONAL / 缺 status 的格
#    即使带着形也不许写进登记表；白名单内外都不认识的 status 值 → 当场拒收整份模板（宁可拒，不许猜）。
#  ② 字体门禁：用户 2026-10-06 拍板「显示不出就维持未拍板」——status 通过了还要拿目标项目当前
#    渲染字体 cmap 实测，显示不出的一律降 null 并在 basis 留字体证据（DECIDED 也救不了缺字形）。
FONT_VALUE_RE = re.compile(r'"([^"]+\.(?:ttf|otf|ttc))"', re.I)
FONT_EXT_CANDIDATES = (".ttf", ".otf", ".ttc")

# 可采纳白名单：只有这两类状态声明意味着「权威把这一格拍下来了」。
ADOPTABLE_STATUS = ("decided", "recommended")
# 已知非采纳态：这些值意味着权威没拍下来（查不到／两可／未实测）→ 降 null，不炸模板。
# 白名单与本表都不认识的 status → unknown → 整份模板拒收非 0（新值出现必须显式加表，不许猜）。
NON_ADOPTABLE_STATUS = ("ambiguous", "font-conditional", "pending", "undecided", "unresolved",
                        "no-authority", "unverified", "rejected", "maintain-undecided")


def normalize_status(v):
    """status 归一：大小写与下划线不敏感（AMBIGUOUS／ambiguous／font_conditional 都认）。"""
    if v is MISSING or v is None:
        return ""
    return str(v).strip().lower().replace("_", "-")


def status_gate(cell):
    r"""推荐模板格子的 status 门禁（与字体门禁完全独立，两边各给自己的证据）。
    返回 (kind, evidence)，kind ∈ 'adopt' | 'reject' | 'unknown'：
      adopt   status 在 ADOPTABLE_STATUS 里 —— 允许采纳形（仍须过字体门禁）；
      reject  已知非采纳态，或压根没声明 status —— 维持未拍板（降 null），形绝不写入；
      unknown 白名单内外都不认识的值 —— 由 load 阶段整份拒收并非 0 点名。"""
    raw = (cell or {}).get("status", MISSING)
    s = normalize_status(raw)
    disp = "" if raw is MISSING or raw is None else str(raw).strip()
    if not s:
        return "reject", ("状态门禁：该格没有 status 声明（实得 %r）——没有拍板状态就没有授权，"
                          "按未拍板处理" % (None if raw is MISSING else raw))
    if s in ADOPTABLE_STATUS:
        return "adopt", "状态门禁通过：status=%s ∈ 可采纳白名单 %s" % (disp, "/".join(ADOPTABLE_STATUS))
    if s in NON_ADOPTABLE_STATUS:
        return "reject", ("状态门禁：status=%s 属已知非采纳态（查不到权威／权威两可／未实测）"
                          "→ 维持未拍板，形不得顶上" % disp)
    return "unknown", ("status=%s 既不在可采纳白名单 %s，也不在已知非采纳态 %s"
                       % (disp, "/".join(ADOPTABLE_STATUS), "/".join(NON_ADOPTABLE_STATUS)))


def _tmpl_slot_value(node, path):
    head, _, tail = path.partition(".")
    if not tail:
        return node.get(head, MISSING) if isinstance(node, dict) else MISSING
    sub = node.get(head) if isinstance(node, dict) else None
    if not isinstance(sub, dict):
        return MISSING
    return sub.get(tail, MISSING)


def _form_shape_ok(slot, form):
    kind = SLOT_KINDS[slot]
    if kind == "form":
        return isinstance(form, str) and form != ""
    if kind == "pair":
        return (isinstance(form, list) and len(form) == 2
                and all(isinstance(x, str) and x != "" and "\\" not in x for x in form))
    if kind == "forms":
        return (isinstance(form, list) and len(form) > 0
                and all(isinstance(x, str) and x != "" and "\\" not in x for x in form))
    if kind == "form_or_none":
        return form == "none" or (isinstance(form, str) and form != "")
    if kind == "enum":
        return form in NBSP_POLICIES
    return False


def load_recommended_template(path):
    r"""读推荐模板并硬校验：非 null 格必须同时过
    ①授权白名单（"lang.slot" 在 _decided_keys 里）、②**status 状态门禁**、③form 形状合 SLOT_KINDS、
    ④basis 三件套（org/url/quote）。任一不合 → 停手非 0。
    状态门禁（洞：status 曾经只是装饰）：status 不在 ADOPTABLE_STATUS 的格标 adoptable=False 带出，
    下游一律降 null；未知 status → errs 点名并整份拒收（不许拿"看起来像拍过了"当授权）。
    返回 {lang: {slot: {"form","basis","status","adoptable","status_evidence"}}}（只含非 null 格）。"""
    if not os.path.isfile(path):
        raise SystemExit("[!] 推荐模板不存在：%s" % path)
    with io.open(path, encoding="utf-8") as f:
        raw = f.read()
    try:
        doc = json.loads(raw)
    except ValueError as e:
        raise SystemExit("[!] 推荐模板 JSON 解析失败：%s（%s）" % (path, e))
    if not isinstance(doc, dict) or not isinstance(doc.get("_decided_keys"), list):
        raise SystemExit("[!] 推荐模板缺 _decided_keys 授权白名单：非 null 格只能落在白名单内，无名单即无从校验")
    allow = set(doc["_decided_keys"])
    langs = [k for k in doc if not k.startswith("_")]
    if not langs:
        raise SystemExit("[!] 推荐模板没有任何逐语键")
    out, errs = {}, []
    for lang in langs:
        prof = doc[lang]
        if not isinstance(prof, dict):
            errs.append("%s 的值必须是对象" % lang)
            continue
        for slot in SLOT_PATHS:
            v = _tmpl_slot_value(prof, slot)
            if v is MISSING or v is None:
                continue
            key = "%s.%s" % (lang, slot)
            if key not in allow:
                errs.append("%s 非 null 却不在 _decided_keys 白名单里：推荐模板只可收录已核 DECIDED 格，"
                            "AMBIGUOUS/FONT-CONDITIONAL 不得顺手填形（越权＝拒收）" % key)
                continue
            if not isinstance(v, dict) or "form" not in v:
                errs.append("%s 结构须为 {form, status, basis}，实得 %r" % (key, v))
                continue
            form = v["form"]
            s_kind, s_ev = status_gate(v)
            if s_kind == "unknown":
                errs.append("%s %s：未知拍板状态一律拒收整份模板——猜一个状态顶上＝替用户拍板" % (key, s_ev))
                continue
            adoptable = (s_kind == "adopt")
            b = v.get("basis")
            if adoptable:
                # 只有"这一格真会被采纳"时才要求形与依据齐备；不可采纳的格只是留档，
                # 要求它反而诱导人把 status 删掉来绕过校验。
                if not _form_shape_ok(slot, form):
                    errs.append("%s 的 form 形状不符 SLOT_KINDS[%s=%s]：%r" % (key, slot, SLOT_KINDS[slot], form))
                if not (isinstance(b, dict) and str(b.get("org", "")).strip()
                        and str(b.get("url", "")).strip() and str(b.get("quote", "")).strip()):
                    errs.append("%s 缺完整 basis（org＋url＋quote 三者缺一不可，无出处不得进推荐模板）" % key)
            out.setdefault(lang, {})[slot] = {
                "form": form,
                "basis": b if isinstance(b, dict) else {},
                "status": normalize_status(v.get("status", MISSING)),
                "adoptable": adoptable,
                "status_evidence": s_ev,
            }
    if errs:
        for m in errs:
            print("[!] 推荐模板不合规：%s" % m)
        raise SystemExit(1)
    if not out:
        raise SystemExit("[!] 推荐模板没有任何非 null 的 DECIDED 格可采纳")
    return out


def resolve_project(tl, project):
    r"""禁写死项目根：给了 --project 就用它；否则从 --tl 反推最近的、含 game/ 的祖先目录。
    多解/零解一律停手非 0。返回项目根绝对路径。"""
    cands = []
    if project:
        cands.append(os.path.abspath(project))
    else:
        cur = os.path.abspath(tl)
        for _ in range(8):
            if os.path.isdir(os.path.join(cur, "game")):
                cands.append(cur)
                break
            parent = os.path.dirname(cur)
            if parent == cur:
                break
            cur = parent
    valid = sorted(set(c for c in cands if os.path.isdir(c)))
    if len(valid) == 0:
        raise SystemExit("[!] --recommended 需要定位项目根以做字体实测：--project <项目根> 或把 --tl 指到 "
                         "<项目>/game/tl；现在零解（既没给 --project，也没从 --tl 反推出含 game/ 的祖先目录）")
    if len(valid) > 1:
        raise SystemExit("[!] 项目根多解（%s）：请用 --project 明确其一，禁止猜项目根" % ", ".join(valid))
    proj = valid[0]
    if not os.path.isdir(os.path.join(proj, "game")):
        raise SystemExit("[!] 项目根 %s 下没有 game/ 目录，读不到字体声明" % proj)
    return proj


def _scan_font_values(rpy_path):
    vals = []
    if not os.path.isfile(rpy_path):
        return vals
    with io.open(rpy_path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            s = ln.strip()
            if s.startswith("#") or "font" not in s.lower():
                continue
            for m in FONT_VALUE_RE.finditer(ln):
                vals.append(m.group(1))
    return vals


def _resolve_font_path(proj, val):
    game = os.path.join(proj, "game")
    for base in (game, proj, os.path.abspath(val) if os.path.isabs(val) else game):
        p = val if os.path.isabs(val) else os.path.join(base, val)
        if os.path.isfile(p):
            return os.path.abspath(p)
    return None


def collect_project_fonts(proj):
    r"""从项目 gui.rpy/options.rpy 与 tl/<lang>/*.rpy 收集渲染字体，逐支读 fontTools cmap。
    返回 [{name, path, cmap:set(int), error?}]。fontTools 缺失 → 停手非 0（字体门禁不能假装通过）。"""
    game = os.path.join(proj, "game")
    raw_vals = _scan_font_values(os.path.join(game, "gui.rpy")) \
        + _scan_font_values(os.path.join(game, "options.rpy"))
    tl = os.path.join(game, "tl")
    if os.path.isdir(tl):
        for d in sorted(os.listdir(tl)):
            dd = os.path.join(tl, d)
            if os.path.isdir(dd):
                for fn in sorted(os.listdir(dd)):
                    if fn.endswith(".rpy"):
                        raw_vals += _scan_font_values(os.path.join(dd, fn))
    paths, seen = [], set()
    for val in raw_vals:
        if not any(val.lower().endswith(e) for e in FONT_EXT_CANDIDATES):
            continue
        p = _resolve_font_path(proj, val)
        if p and p not in seen:
            seen.add(p)
            paths.append(p)
    return _load_cmaps(paths)


def _load_cmaps(paths):
    if not paths:
        return []
    try:
        from fontTools.ttLib import TTFont
    except Exception as e:
        raise SystemExit("[!] --recommended 的字体门禁需要 fontTools 做 cmap 实测，导入失败：%r\n"
                         "    纪律：未取到当前项目字体实证前不得断言任何推荐形可显，故不在无 fontTools 时假装采纳" % e)
    out = []
    for p in paths:
        try:
            f = TTFont(p, fontNumber=0, lazy=True)
            cm = f.getBestCmap() or {}
            f.close()
            out.append({"name": os.path.basename(p), "path": p,
                        "cmap": set(int(x) for x in cm)})
        except Exception as e:
            out.append({"name": os.path.basename(p), "path": p, "cmap": set(),
                        "error": "cmap 读取失败（视作不能证明可显）：%r" % e})
    return out


def font_gate(form, fonts):
    r"""返回 (可显, 证据)。可显＝该形每一枚码点在**所有**已发现渲染字体 cmap 里都在位；
    任一字体缺任一模 → False；fonts 为空 → False（零实证不得断言可显）——即「显示不出就维持未拍板」。"""
    cps = set()
    vals = [form] if isinstance(form, str) else list(form or [])
    for v in vals:
        cps.update(ord(ch) for ch in v)
    if not fonts:
        return False, "未取到当前项目任何渲染字体，无法证明可显 → 维持未拍板"
    missing = []
    for f in fonts:
        absent = sorted(cp for cp in cps if cp not in f["cmap"])
        if absent:
            tag = f["name"] + (("（" + f["error"] + "）") if f.get("error") else "")
            missing.append("%s 缺 %s" % (tag, ",".join("U+%04X" % c for c in absent)))
    if missing:
        return False, "字体门禁（显示不出→维持未拍板）：" + "；".join(missing)
    present = ",".join("U+%04X" % c for c in sorted(cps))
    return True, "字体实测通过：%s 均在位（字体 %s）" % (present, ",".join(f["name"] for f in fonts))


def _recommended_basis(lang, slot, cell, ev, adopt):
    b = cell["basis"]
    src = "依据（推荐模板）：%s｜%s｜「%s」" % (b.get("org", ""), b.get("url", ""), b.get("quote", ""))
    if adopt:
        return "%s.%s 采纳(升 decided)：%s；%s" % (lang, slot, src, ev)
    return "%s.%s 维持未拍板：%s；%s" % (lang, slot, ev, src)


def build_recommended_data(langs, cells, fonts):
    r"""按**两道独立门禁**把推荐模板落成登记表骨架：status 门禁与字体门禁都过的格才写形+status decided；
    任一不过都降 null，basis 只记**没过的那一道**的理由（各写各的，才能证明两条通道真的独立）。
    返回 (data, adopted_n, downgraded_n, adopted_cells)。"""
    data = {"_comment": COMMENT, "_usage": USAGE, "_pending": list(langs)}
    adopted_n = downgraded_n = 0
    adopted_cells = set()
    for lang in sorted(langs):
        slotcells = cells.get(lang)
        if not slotcells:
            continue
        prof = new_entry()
        notes, any_adopt = [], False
        for slot in SLOT_PATHS:
            cell = slotcells.get(slot)
            if not cell:
                continue
            # 状态门禁：adoptable 必须由 load 显式判为 True，缺标记一律按不可采纳处理（默认放行＝fail-open）。
            s_ok = cell.get("adoptable") is True
            s_ev = cell.get("status_evidence") or ("状态门禁：该格未带 status 采纳标记（adoptable=%r）"
                                                   "→ 维持未拍板" % cell.get("adoptable"))
            ok_font, f_ev = font_gate(cell["form"], fonts)
            ok = s_ok and ok_font
            if ok:
                ev = "%s；%s" % (s_ev, f_ev)
            else:
                ev = "；".join([t for t in ((s_ev if not s_ok else None),
                                           (f_ev if not ok_font else None)) if t])
            if ok:
                set_slot(prof, slot, cell["form"])
                any_adopt = True
                adopted_n += 1
                adopted_cells.add((lang, slot))
            else:
                downgraded_n += 1
            notes.append(_recommended_basis(lang, slot, cell, ev, ok))
        prof["status"] = "decided" if any_adopt else "proposed-pending-user"
        prof["basis"] = "；".join(notes)
        data[lang] = prof
        if any_adopt:
            data["_pending"] = [x for x in data["_pending"] if x != lang]
    return data, adopted_n, downgraded_n, adopted_cells


def cmd_init_recommended(args, langs):
    tpath = getattr(args, "template", None) or DEFAULT_RECOMMENDED_TEMPLATE
    cells = load_recommended_template(tpath)
    proj = resolve_project(args.tl, getattr(args, "project", None))
    fonts = collect_project_fonts(proj)
    cand_n = sum(len(v) for v in cells.values())
    unad_n = sum(1 for v in cells.values() for c in v.values() if c.get("adoptable") is not True)
    print("[~] 推荐模板：%s（候选格 %d，其中 status 不可采纳 %d）" % (tpath, cand_n, unad_n))
    print("[~] 项目根：%s；实测渲染字体：%s" % (proj, ", ".join(f["name"] for f in fonts) or "（未发现）"))
    fresh, adopted_n, downgraded_n, adopted = build_recommended_data(langs, cells, fonts)
    # 落盘前的两条不变量（不是 selftest 专属，产品路径自己就得守住）：
    # ①「form 有值但 status 不可采纳 ⇒ 绝不写入形」——谁泄形就整轮拒收；
    leaks = []
    for lang in sorted(cells):
        for slot, cell in cells[lang].items():
            if cell.get("adoptable") is True:
                continue
            if not slot_undecided(get_slot(fresh.get(lang) or {}, slot)):
                leaks.append("%s.%s" % (lang, slot))
    if leaks:
        for m in leaks:
            print("[!] 状态门禁失效：%s 的 status 不可采纳却拿到了形 → 整轮拒收，不落盘" % m)
        raise SystemExit(1)
    # ②零预填：采纳结果里不得出现「没被两道门禁放过却带形」的槽。
    planted = prefilled_unrequested_slots(fresh, adopted)
    if planted:
        for m in planted:
            print("[!] 生成器替用户拍了板：%s 未经采纳却带形 → 整轮拒收，不落盘" % m)
        raise SystemExit(1)
    if os.path.exists(args.out):
        return _merge_recommended(args, fresh, langs, adopted_n, downgraded_n)
    errs = validate(fresh, json.dumps(fresh, ensure_ascii=True), langs)
    if errs:
        for m in errs:
            print("[!] 生成的推荐登记表不合规：%s" % m)
        raise SystemExit(1)
    path = dump_json(args.out, fresh)
    print("[OK] --recommended 起表：%s（状态门禁＋字体实测双通过 %d 格→decided、"
          "任一不过降未拍板 %d 格；待拍板 %d 语）"
          % (os.path.abspath(path), adopted_n, downgraded_n, len(fresh["_pending"])))
    # 零采纳闸门（FA-3 坐实，2026-10-09）：过去一字不采仍回 0，而全链无机读闸在数那三个数——
    # 「绿了其实什么都没落地」。现默认 fail-closed：采纳 0 格且仍有待拍板语 -> [NOT ADOPTED] rc=5。
    if adopted_n == 0:
        print("[NOT ADOPTED] 本轮推荐模板零采纳（字体实测未通过或模板对该语全为 null），"
              "%d 语全部槽仍未拍板：rc=5 不是失败而是『表已建、形未定』的机读点名，"
              "请回步 4 逐槽 decide 或补项目字体。" % len(fresh["_pending"]))
        return 5
    for lang in sorted(k for k in fresh if not k.startswith("_")):
        lk, un = locked_slots(fresh[lang]), undecided_slots(fresh[lang])
        print("     %s 已采纳：%s | 未锁定：%s" % (lang, ", ".join(lk) or "-", ", ".join(un) or "-"))
    return 0


def _merge_recommended(args, fresh, langs, adopted_n, downgraded_n):
    r"""幂等：重跑不覆盖已非空槽、不改判已拍板形（与 --decide 同语义）。无写入 → 非 0、文件一字节不动。"""
    with io.open(args.out, encoding="utf-8") as f:
        raw = f.read()
    try:
        data = json.loads(raw)
    except ValueError as e:
        raise SystemExit("[!] 目标登记表 JSON 解析失败：%s（%s）" % (args.out, e))
    errs = validate(data, raw, langs)
    if errs:
        for m in errs:
            print("[!] 原表已不合规，先修再追加：%s" % m)
        raise SystemExit(1)
    writes, already = [], []
    for lang, prof in fresh.items():
        if lang.startswith("_") or not isinstance(prof, dict):
            continue
        tgt = data.get(lang)
        if not isinstance(tgt, dict):
            tgt = new_entry()
            data[lang] = tgt
        for slot in SLOT_PATHS:
            val = get_slot(prof, slot)
            if slot_undecided(val):
                continue
            cur = get_slot(tgt, slot)
            if not slot_undecided(cur):
                already.append("%s.%s" % (lang, slot))
                if cur != val:
                    print("    注：%s.%s 已拍板形与推荐形不同 → 不改判已拍板形，保留原值" % (lang, slot))
                continue
            set_slot(tgt, slot, val)
            writes.append("%s.%s" % (lang, slot))
    if not writes:
        print("[ALREADY] --recommended 幂等重跑：目标表非空槽一字节未改（推荐形不覆盖已拍板形、null 不覆盖实形）。")
        print("          故退出码非 0：报 0 会让上层以为刚写入新形，那是假绿。")
        return 3
    touched = sorted({w.split(".")[0] for w in writes})
    for lang in touched:
        data["_pending"] = [x for x in (data.get("_pending") or []) if x != lang]
        if not str(data[lang].get("basis", "") or "").strip():
            data[lang]["basis"] = fresh[lang]["basis"]
        if data[lang].get("status") not in ("decided", "proposed-pending-user"):
            data[lang]["status"] = fresh[lang]["status"]
    new_errs = validate(data, json.dumps(data, ensure_ascii=True), langs)
    if new_errs:
        for m in new_errs:
            print("[!] 合并后不合规：%s" % m)
        raise SystemExit(1)
    path = dump_json_inplace(args.out, data)
    print("[OK] --recommended 就地采纳 %d 槽：%s（跳过幂等 %d 槽；候选通过 %d/降未拍板 %d）"
          % (len(writes), ", ".join(writes), len(already), adopted_n, downgraded_n))
    return 0


def cmd_init(args):
    langs = detect_tl_langs(args.tl)
    if getattr(args, "recommended", False):
        return cmd_init_recommended(args, langs)
    if not langs:
        raise SystemExit("[!] %s 下没有语言目录，无语种可登记" % args.tl)
    decided = {}
    for spec in (args.decide or []):
        lang, slot, form = parse_decide(spec)
        if lang not in langs:
            raise SystemExit("[!] --decide 的语言 %r 不在 game/tl 实际目录 %s 里" % (lang, langs))
        decided[(lang, slot)] = form
    if decided and not (args.basis or "").strip():
        raise SystemExit("[!] 有 --decide 就必须给 --basis（拍板出处），无依据的码点形不许落盘")
    termdb_dirs = None
    if args.termdb:
        lang_map = load_lang_map(args.lang_map)
        if not lang_map:
            print("[!] 桥表不可用（%s），术语库码将按原名对账" % (args.lang_map or DEFAULT_LANG_MAP))
        termdb_dirs = read_termdb_dirs(args.termdb, lang_map)
    data = build_template(langs, decided, args.basis or "", termdb_dirs)
    viol = prefilled_unrequested_slots(data, set(decided))
    if viol:
        raise SystemExit("[!] 生成器往没被拍板的槽里塞了字形（预填＝替用户拍板，禁止）：%s"
                         % ", ".join(viol))
    path = dump_json(args.out, data)
    print("[OK] 写出登记表模板：%s（已登记 %d 语 %d 槽，待拍板 %d 语）"
          % (os.path.abspath(path), len({lg for lg, _ in decided}), len(decided),
             len(data["_pending"])))
    if not decided:
        print("     模板不含任何逐语键＝读取侧对每门语言都 fail-closed（WARN 拒落盘）。")
    else:
        for lang in sorted({lg for lg, _ in decided}):
            un = undecided_slots(data[lang])
            if un:
                print("     %s 仍未锁定：%s（未锁定＝读取侧拒绝猜测，不是禁用）" % (lang, ", ".join(un)))
    return 0


def _decide_cmd(registry, tl, lang, slot):
    return ("python %s decide --registry %s --tl %s --decide '%s.%s=U+XXXX[.n]' --basis '<拍板出处>'"
            % (os.path.abspath(__file__), registry, tl, lang, slot))


def cmd_check(args):
    if not os.path.isfile(args.registry):
        raise SystemExit("[!] 登记表不存在：%s" % args.registry)
    with io.open(args.registry, encoding="utf-8") as f:
        raw = f.read()
    try:
        data = json.loads(raw)
    except ValueError as e:
        raise SystemExit("[!] JSON 解析失败：%s（%s）" % (args.registry, e))
    tl_langs = detect_tl_langs(args.tl) if args.tl else []
    errs = validate(data, raw, tl_langs)
    for msg in errs:
        print("[!] %s" % msg)
    if errs:
        return 1
    print("[OK] 登记表结构合规：%s（语言键 %d 个，待拍板 %d 个）"
          % (os.path.abspath(args.registry),
             len([k for k in data if not k.startswith("_")]),
             len(data.get("_pending") or [])))
    for k in sorted([k for k in data if not k.startswith("_")]):
        prof = data[k]
        lk, un = locked_slots(prof), undecided_slots(prof)
        print("     %s 已锁定：%s | 未锁定：%s"
              % (k, ", ".join(lk) or "-", ", ".join(un) or "-"))
        for slot in un:
            print("        补 %s.%s -> %s"
                  % (k, slot, _decide_cmd(args.registry, args.tl or "<项目>/game/tl", k, slot)))
    return 0


def cmd_decide(args):
    """就地追加拍板形。纪律：①字形只能来自 --decide 的码点（不许预填/猜形）；
    ②同槽已登记且码点不同 → [CONFLICT] 非 0 且文件不动（改判必须由人先移走该槽的值）；
    ③同槽同形重跑 → [ALREADY] 非 0（幂等但不报 0，避免"刚拍了板"的假绿）；
    ④本次调用不许把没被 --decide 的槽改成实形（prefilled_unrequested_slots 反证）。"""
    if not os.path.isfile(args.registry):
        print("[MISSING] 登记表不存在：%s —— decide 只往已有表追加；建表请用 init 子"
              "命令（--out 指向不存在的路径）" % os.path.abspath(args.registry))
        raise SystemExit(2)
    if not (args.basis or "").strip():
        raise SystemExit("[!] decide 必须给 --basis（拍板出处），无依据的码点形不许落盘")
    with io.open(args.registry, encoding="utf-8") as f:
        raw = f.read()
    try:
        data = json.loads(raw)
    except ValueError as e:
        raise SystemExit("[!] 登记表 JSON 解析失败：%s（%s）" % (args.registry, e))
    tl_langs = detect_tl_langs(args.tl) if args.tl else []
    errs = validate(data, raw, tl_langs)
    if errs:
        for msg in errs:
            print("[!] 原表已不合规，先修再追加：%s" % msg)
        raise SystemExit(1)
    before_locked = {k: set(locked_slots(v)) for k, v in data.items()
                     if not k.startswith("_") and isinstance(v, dict)}
    writes, already, touched = [], [], set()
    for spec in args.decide:
        lang, slot, value = parse_decide(spec)
        if tl_langs and lang not in tl_langs:
            raise SystemExit("[!] --decide 的语言 %r 不在 game/tl 实际目录 %s 里"
                             % (lang, tl_langs))
        prof = data.get(lang)
        if not isinstance(prof, dict):
            prof = new_entry()
            data[lang] = prof
        cur = get_slot(prof, slot)
        if not slot_undecided(cur):
            if cur == value:
                already.append("%s.%s" % (lang, slot))
                continue
            print("[CONFLICT] %s.%s 已登记 %r，这次要给 %r —— 改判不许静默覆盖：请人工"
                  "确认后把该槽改回 null（或移走旧表重跑 init）再跑本命令；文件未改动"
                  % (lang, slot, cur, value))
            raise SystemExit(3)
        set_slot(prof, slot, value)
        writes.append("%s.%s" % (lang, slot))
        touched.add(lang)
    if not writes:
        if already:
            print("[ALREADY] %s 早已是该形：本次一字节未改，故退出码非 0。" % ", ".join(already))
            print("          理由：报 0 会让上层以为「刚刚拍板了一枚新形」，那是假绿——登记表纪律是")
            print("          「每次非 0 都要有原因」，幂等重跑的原因就是「无事可作」。")
            print("          要改判请先人工把该槽置回 null（移走旧形＝人的决定），再跑本命令。")
            return 3
        raise SystemExit("[!] --decide 没有任何有效注入")
    after_locked = {k: set(locked_slots(v)) for k, v in data.items()
                    if not k.startswith("_") and isinstance(v, dict)}
    strict_drift = ["%s.%s" % (k, s) for k in sorted(after_locked)
                    for s in sorted(after_locked[k] - before_locked.get(k, set()))
                    if "%s.%s" % (k, s) not in writes]
    if strict_drift:
        raise SystemExit("[!] 本次 decide 动了没被 --decide 的槽（预填嫌疑，禁止）：%s"
                         % ", ".join(strict_drift))
    for lang in sorted(touched):
        data["_pending"] = [x for x in (data.get("_pending") or []) if x != lang]
        if not str(data[lang].get("basis", "") or "").strip():
            data[lang]["basis"] = args.basis
    path = dump_json_inplace(args.registry, data)
    print("[OK] 就地登记 %d 槽：%s → %s（表内待拍板 %d 语）"
          % (len(writes), ", ".join(writes), os.path.abspath(path),
             len(data.get("_pending") or [])))
    for lang in sorted(touched):
        un = undecided_slots(data[lang])
        if un:
            print("     %s 仍未锁定：%s —— 未锁定＝读取侧拒绝猜形，不是禁用这门语言"
                  % (lang, ", ".join(un)))
    if writes:
        print("     复跑消费端反证：python punct_native.py --tl <项目>/game/tl --lang <语> "
              "--dry --registry %s 应退出码 0" % os.path.abspath(path))
    return 0


def _run_native(tl, lang, registry):
    proc = subprocess.run([sys.executable, PUNCT_NATIVE, "--tl", tl, "--lang", lang,
                           "--dry", "--registry", registry],
                          shell=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


def _ns(**kw):
    import argparse as _ap
    return _ap.Namespace(**kw)


def _tmpl_codepoints(path):
    """从推荐模板抽出所有非 null 格的形码点（只给 selftest 造字体用；不写任何字形字面量）。"""
    cps = set()
    for _lang, slots in load_recommended_template(path).items():
        for _slot, cell in slots.items():
            form = cell["form"]
            vals = [form] if isinstance(form, str) else list(form)
            for v in vals:
                cps.update(ord(ch) for ch in v)
    return cps


def _all_decided_cps(data):
    """扫登记表里**已采纳槽的值**（不算 basis）用到的码点集——验「不得写入显示不出的形」。"""
    cps = set()
    for lang, prof in (data or {}).items():
        if lang.startswith("_") or not isinstance(prof, dict):
            continue
        for p in SLOT_PATHS:
            v = get_slot(prof, p)
            if slot_undecided(v):
                continue
            vals = [v] if isinstance(v, str) else (v if isinstance(v, list) else [])
            for x in vals:
                if isinstance(x, str):
                    cps.update(ord(c) for c in x)
    return cps


def _selftest_build_font(cps, path):
    """用 fontTools 现造一支只含指定码点的最小 TTF（空轮廓即可，cmap 才是要测的）。"""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    cps = sorted(set(cps))
    order = [".notdef"] + ["u%04X" % c for c in cps]
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({c: "u%04X" % c for c in cps})
    empty = TTGlyphPen(None).glyph()
    fb.setupGlyf({n: empty for n in order})
    fb.setupHorizontalMetrics({n: (500, 0) for n in order})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({"familyName": "Rec Mini", "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=800, sTypoDescender=-200, sTypoLineGap=0,
                usWinAscent=800, usWinDescent=200)
    fb.setupPost()
    fb.save(path)
    return len(cps)


def cmd_selftest(args):
    no_preset_glyph()
    results = []

    def chk(name, ok, detail=""):
        results.append(bool(ok))
        print("  [%s] %-34s %s" % ("PASS" if ok else "FAIL", name, str(detail)[:88]))

    print("--- 负样本：坏登记表必须被拒（每条都配假对照，证明判据真能两向分辨） ---")
    E = chr(0x2026)
    cases = [
        ("double_backslash_rejects", {"es_ES": {"ellipsis": "\\u2026", "basis": "x"}}, "反斜杠", True),
        ("double_backslash_clean_control", {"es_ES": {"ellipsis": E, "basis": "x"}}, "", False),
        ("empty_string_rejects", {"es_ES": {"ellipsis": "", "basis": "x"}}, "空串", True),
        ("null_slot_is_undecided_ok", {"es_ES": {"ellipsis": None, "basis": None}}, "", False),
        ("empty_dashes_is_undecided_ok", {"es_ES": {"dashes": [], "basis": None}}, "", False),
        ("empty_dash_item_rejects", {"es_ES": {"dashes": [E, ""], "basis": "x"}}, "空串", True),
        ("quotes_pair_short_rejects",
         {"es_ES": {"quotes": {"outer": [chr(0x201c)], "inner": None}, "basis": "x"}}, "两形", True),
        ("quotes_pair_ok_control",
         {"es_ES": {"quotes": {"outer": [chr(0x00ab), chr(0x00bb)], "inner": None}, "basis": "x"}}, "", False),
        ("nbsp_policy_bad_rejects", {"es_ES": {"spacing": {"nbsp_policy": "keep_all"}, "basis": "x"}},
         "nbsp_policy", True),
        ("nbsp_policy_ok_control", {"es_ES": {"spacing": {"nbsp_policy": "keep_nbsp"}, "basis": "x"}},
         "", False),
        ("lang_not_in_tl_rejects", {"zh-TW": {"ellipsis": E, "basis": "x"}}, "不在 game/tl", True),
        ("no_basis_rejects", {"es_ES": {"ellipsis": E}}, "basis", True),
        ("all_null_needs_no_basis_control", {"es_ES": {"ellipsis": None}}, "", False),
    ]
    for name, payload, keyword, expect_err in cases:
        raw = json.dumps(payload, ensure_ascii=True)
        errs = validate(payload, raw, ["es_ES", "ja_JP"])
        ok = bool(errs) == expect_err and (not expect_err or any(keyword in e for e in errs))
        chk(name, ok, (errs or ["无错误（未拍板槽合法）"])[0])
    lit = json.dumps({"es_ES": {"ellipsis": E, "basis": "x"}}, ensure_ascii=False)
    errs = validate(json.loads(lit), lit, ["es_ES"])
    chk("literal_glyph_rejects", bool(errs) and any("ASCII" in e for e in errs),
        (errs or ["未被拒"])[0])

    print("--- 零预填：模板与生成器都不许替用户拍板 ---")
    tl = tempfile.mkdtemp(prefix="prip-tl-")
    for lg in ("es_ES", "ko_KR"):
        os.makedirs(os.path.join(tl, lg))
        with io.open(os.path.join(tl, lg, "day01.rpy"), "w", encoding="utf-8", newline="") as f:
            f.write(u'translate es_ES day01_x:\n    new "a' + E + u'b"\n')
    tmpl = os.path.join(tl, "_tmpl.json")
    rc = cmd_init(_ns(tl=tl, out=tmpl, decide=[], basis="", termdb=None, lang_map=None))
    with io.open(tmpl, encoding="utf-8") as f:
        raw = f.read()
    tdata = json.loads(raw)
    key_ok = (rc == 0 and E not in raw and raw.isascii()
              and not any(k in tdata for k in ("es_ES", "ko_KR")))
    chk("template_no_lang_keys", key_ok, "模板纯 ASCII 且无逐语键")
    fake = {"_pending": [], "ko_KR": new_entry()}
    set_slot(fake["ko_KR"], "quotes.outer", [chr(0x00ab), chr(0x00bb)])
    chk("prefill_detector_catches_planted_glyph",
        prefilled_unrequested_slots(fake, set()) == ["ko_KR.quotes.outer"],
        prefilled_unrequested_slots(fake, set()))
    chk("prefill_detector_silent_on_request",
        prefilled_unrequested_slots(fake, {("ko_KR", "quotes.outer")}) == [], "只认显式请求")
    chk("source_glyph_scanner_catches_literal",
        scan_source_for_glyphs("x = \"%s\"" % E) == ["U+2026"], scan_source_for_glyphs("x = \"%s\"" % E))
    chk("source_glyph_scanner_silent_on_escape_text",
        scan_source_for_glyphs(r'x = "\u2026"  # U+201C') == [], "转义文本不是字面量")

    print("--- 端到端：未拍板必须让 punct_native 非 0；登记后转 0 ---")
    code, out = _run_native(tl, "es_ES", tmpl)
    chk("fail_closed_native", code != 0 and "WARN" in out, "punct_native rc=%s" % code)
    decided = os.path.join(tl, "_decided.json")
    cmd_init(_ns(tl=tl, out=decided, decide=["es_ES=U+002E.3"], basis="selftest 依据",
                 termdb=None, lang_map=None))
    code2, out2 = _run_native(tl, "es_ES", decided)
    chk("canary_decided_ok", code2 == 0 and "项目登记" in out2, "显式登记后 rc=%s" % code2)
    with io.open(decided, encoding="utf-8") as f:
        ddata = json.load(f)
    new_slots_null = all(slot_undecided(get_slot(ddata["es_ES"], p))
                         for p in SLOT_PATHS if p != "ellipsis")
    chk("decided_entry_keeps_other_slots_null", new_slots_null,
        "es_ES 其余槽 %s" % {p: get_slot(ddata["es_ES"], p) for p in SLOT_PATHS if p != "ellipsis"})
    chk("decided_unprefilled_check_passes",
        prefilled_unrequested_slots(ddata, {("es_ES", "ellipsis")}) == [], "只有被请求的槽带形")
    try:
        cmd_init(_ns(tl=tl, out=decided, decide=[], basis="", termdb=None, lang_map=None))
        ok3 = False
    except SystemExit as e:
        ok3 = e.code == 3
    chk("idempotent_no_overwrite", ok3, "已存在必须拒写并退 3")

    print("--- 就地追加 decide：缺表 / 追加 / 改判冲突 / 幂等重跑 / 槽位注入 ---")

    def cli(*a):
        proc = subprocess.run([sys.executable, os.path.abspath(__file__)] + list(a),
                              shell=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return proc.returncode, proc.stdout.decode("utf-8", "replace")

    def digest(p):
        return hashlib.sha256(open(p, "rb").read()).hexdigest()

    rc, out = cli("decide", "--registry", os.path.join(tl, "_nope.json"),
                  "--tl", tl, "--decide", "es_ES=U+002E.3", "--basis", "selftest")
    chk("decide_missing_registry", rc == 2 and "[MISSING]" in out, "rc=%s" % rc)
    before = digest(tmpl)
    rc, out = cli("decide", "--registry", tmpl, "--tl", tl,
                  "--decide", "ko_KR=U+2026", "--basis", "selftest 依据")
    with io.open(tmpl, encoding="utf-8") as f:
        after = json.load(f)
    ok_d2 = (rc == 0 and isinstance(after.get("ko_KR"), dict)
             and after["ko_KR"]["ellipsis"] == E
             and "ko_KR" not in (after.get("_pending") or [])
             and "es_ES" not in after and before != digest(tmpl))
    chk("decide_appends_in_place", ok_d2, "空模板就地长出逐语键且 _pending 收敛（rc=%s）" % rc)
    keep = digest(tmpl)
    rc, out = cli("decide", "--registry", tmpl, "--tl", tl,
                  "--decide", "ko_KR=U+002E.3", "--basis", "改判未确认")
    chk("decide_conflict_refuses", rc == 3 and "[CONFLICT]" in out and keep == digest(tmpl),
        "同槽改形必须 [CONFLICT] rc=3 且文件不动（rc=%s）" % rc)
    rc, out = cli("decide", "--registry", tmpl, "--tl", tl,
                  "--decide", "ko_KR=U+2026", "--basis", "同形重跑")
    chk("decide_idempotent_is_nonzero",
        rc != 0 and "[ALREADY]" in out and keep == digest(tmpl),
        "同槽同形重跑必须 [ALREADY] 非 0 且文件不动（rc=%s）" % rc)
    rc, out = cli("decide", "--registry", tmpl, "--tl", tl,
                  "--decide", "ko_KR=U+2026", "--decide", "es_ES=U+002E.3", "--basis", "混合")
    chk("decide_mixed_still_writes_new_slot", rc == 0 and keep != digest(tmpl),
        "幂等槽 + 新槽混合时新槽仍登记（rc=%s）" % rc)
    rc, out = cli("decide", "--registry", tmpl, "--tl", tl, "--decide", "th_TH=U+2026")
    chk("decide_requires_basis", rc != 0 and "basis" in out, "无出处不许登记（rc=%s）" % rc)
    r2 = os.path.join(tl, "_slots.json")
    cli("init", "--tl", tl, "--out", r2)
    rc, out = cli("decide", "--registry", r2, "--decide",
                  "fr_FR.quotes.outer=U+00AB,U+00BB", "--basis", "排版规范")
    with io.open(r2, encoding="utf-8") as f:
        sdata = json.load(f)
    chk("decide_slot_pair_in_place", rc == 0
        and get_slot(sdata["fr_FR"], "quotes.outer") == [chr(0x00ab), chr(0x00bb)]
        and slot_undecided(get_slot(sdata["fr_FR"], "quotes.inner")),
        "quotes.outer 落对，inner 仍 null（rc=%s）" % rc)
    rc, out = cli("decide", "--registry", r2, "--decide", "ru_RU.ellipsis=\\u2026", "--basis", "转义注入")
    with io.open(r2, encoding="utf-8") as f:
        sraw = f.read()
    chk("decide_accepts_uescape_form", rc == 0
        and json.loads(sraw)["ru_RU"]["ellipsis"] == E and E not in sraw,
        "表里的 \\uXXXX 转义能就地写成实形且落盘仍纯 ASCII（rc=%s）" % rc)
    rc, out = cli("decide", "--registry", r2, "--decide", "ja_JP.dashes=U+2014,U+2015", "--basis", "破折号")
    rc2, out2 = cli("decide", "--registry", r2, "--decide", "de_DE.spacing.nbsp_policy=keep_all",
                    "--basis", "非法枚举")
    with io.open(r2, encoding="utf-8") as f:
        sdata = json.load(f)
    chk("decide_dashes_forms", rc == 0 and get_slot(sdata["ja_JP"], "dashes")
        == [chr(0x2014), chr(0x2015)], "dashes 允许形集合就位（rc=%s）" % rc)
    chk("decide_bad_enum_rejects", rc2 != 0 and "nbsp_policy" in out2, "非法枚举必须拒（rc=%s）" % rc2)
    # before_high_punct 的合法形常常**就是一个空白字符**（法语 U+00A0／U+202F 在高标点前是强制的）。
    # 判据必须两向分辨：空白形＝合法拍板形；逐字空串＝数据事故（2026-10-05 消字机）。
    _ws = {"fr_FR": {"spacing": {"before_high_punct": chr(0xa0)}, "basis": "x"}}
    _emp = {"fr_FR": {"spacing": {"before_high_punct": ""}, "basis": "x"}}
    _emp_errs = validate(_emp, json.dumps(_emp, ensure_ascii=True), ["fr_FR"])
    chk("before_high_punct_whitespace_is_a_real_form",
        validate(_ws, json.dumps(_ws, ensure_ascii=True), ["fr_FR"]) == []
        and not slot_undecided(get_slot(_ws["fr_FR"], "spacing.before_high_punct"))
        and "spacing.before_high_punct" in locked_slots(_ws["fr_FR"]),
        "U+00A0 是合法拍板形：validate 零错误且计入 locked_slots")
    chk("before_high_punct_true_empty_string_still_refused",
        any("空串" in e for e in _emp_errs), "假对照：同槽逐字空串仍须判数据事故")
    rc_ws0, out_ws0 = cli("decide", "--registry", r2, "--decide",
                          "fr_FR.spacing.before_high_punct=U+00A0", "--basis", "法语高标点前不换行空格")
    _d_after_ws = digest(r2)
    rc_ws1, out_ws1 = cli("decide", "--registry", r2, "--decide",
                          "fr_FR.spacing.before_high_punct=U+202F", "--basis", "改判试水")
    with io.open(r2, encoding="utf-8") as f:
        _ws_prof = json.load(f)["fr_FR"]
    chk("decide_whitespace_form_then_conflict",
        rc_ws0 == 0 and get_slot(_ws_prof, "spacing.before_high_punct") == chr(0xa0)
        and rc_ws1 == 3 and "[CONFLICT]" in out_ws1 and digest(r2) == _d_after_ws,
        "空白形能就地拍板（rc=%s）；已登记形被改判必须 [CONFLICT] rc=3 且文件不动（rc=%s）"
        % (rc_ws0, rc_ws1))
    code5, out5 = _run_native(tl, "ko_KR", tmpl)
    chk("decide_wired_to_native", code5 == 0 and "项目登记" in out5,
        "就地登记后 punct_native 由 WARN 转 rc=%s（接线反证）" % code5)
    rc, out = cli("check", "--registry", tmpl, "--tl", tl)
    chk("decide_keeps_schema_valid", rc == 0, "追加后的表复跑 check rc=%s" % rc)
    rc, out = cli("check", "--registry", r2)
    chk("check_names_unlocked_slots", rc == 0 and "未锁定" in out and "decide" in out,
        "check 要点名未锁定槽并给补键命令（rc=%s）" % rc)
    print("--- init --recommended：推荐模板 + 字体门禁（三条变异与各自假对照）---")
    if os.path.isfile(DEFAULT_RECOMMENDED_TEMPLATE):
        try:
            _all_cp = _tmpl_codepoints(DEFAULT_RECOMMENDED_TEMPLATE)
            proj = tempfile.mkdtemp(prefix="prip-rec-")
            gdir = os.path.join(proj, "game")
            fdir = os.path.join(gdir, "fonts")
            tld = os.path.join(gdir, "tl")
            os.makedirs(fdir)
            for lg in ("de_DE", "fr_FR"):
                os.makedirs(os.path.join(tld, lg))
            _selftest_build_font(sorted(set(_all_cp)), os.path.join(fdir, "good.ttf"))
            _selftest_build_font(sorted(set(_all_cp) - {0x00ab, 0x00bb}),
                                 os.path.join(fdir, "bad.ttf"))

            def gui(fontfile):
                with io.open(os.path.join(gdir, "gui.rpy"), "w", encoding="utf-8", newline="") as f:
                    f.write(u'define gui.text_font = "fonts/%s"\n' % fontfile)

            # 变异①：模板塞进 NORM-1 判为 AMBIGUOUS 的形（en_US.dashes 不在 _decided_keys）→ 必须拒收非 0
            with io.open(DEFAULT_RECOMMENDED_TEMPLATE, encoding="utf-8") as f:
                _tmpl = json.load(f)
            _bad = dict(_tmpl)
            _bad["en_US"] = {"dashes": {"form": [chr(0x2014), chr(0x2013)], "status": "recommended",
                                        "basis": {"org": "x", "url": "y", "quote": "z"}}}
            _badp = os.path.join(proj, "_bad-template.json")
            with io.open(_badp, "w", encoding="utf-8", newline="") as f:
                json.dump(_bad, f, ensure_ascii=False)
            _out1 = os.path.join(proj, "_reg1.json")
            _empty_tpl = os.path.join(proj, "_empty_tpl.json")
            io.open(_empty_tpl, "w", encoding="utf-8").write(json.dumps({"_decided_keys": [], "_comment": "零采纳夹具：全槽 null"}))
            gui("good.ttf")
            rc1, out1 = cli("init", "--tl", tld, "--out", _out1, "--recommended",
                            "--project", proj, "--template", _badp)
            chk("rec_m1_overreaching_form_rejected",
                rc1 != 0 and "_decided_keys" in out1 and not os.path.exists(_out1),
                "越权形必须 rc=%s 且不留半成品表" % rc1)
            # 假对照：合规默认模板起表 → rc 0
            _out1c = os.path.join(proj, "_reg1c.json")
            _l0 = sorted(x for x in os.listdir(tld) if os.path.isdir(os.path.join(tld, x)))
            _pf = tempfile.mkdtemp(prefix="sb_nofont_")
            [os.makedirs(os.path.join(_pf, "game", "tl", x), exist_ok=True) for x in _l0]
            rc0z, out0z = cli("init", "--tl", os.path.join(_pf, "game", "tl"), "--out", os.path.join(_pf, "r.json"), "--recommended", "--project", _pf)
            chk("rec_zero_adopted_returns_rc5", rc0z == 5 and "NOT ADOPTED" in out0z,
            "零采纳（无字体、全部语向进 _pending）必须 rc=5（实得 rc=%s）" % rc0z)
            rc1c, _ = cli("init", "--tl", tld, "--out", _out1c, "--recommended",
                          "--project", proj, "--template", DEFAULT_RECOMMENDED_TEMPLATE)
            chk("rec_c0_valid_template_accepted", rc1c == 0 and os.path.isfile(_out1c),
                "合规模板 rc=%s" % rc1c)
            # 变异：--out 指进技能目录树必须被落点守卫拦下（rc=3、标签在、目标不创建）
            _pol = os.path.join(HERE, "_pollution_probe.json")
            rcp, outp = cli("init", "--tl", tld, "--out", _pol, "--recommended",
                            "--project", proj)
            chk("rec_pollution_guard_refuses_skill_dir",
                rcp == 3 and "POLLUTION" in outp and not os.path.exists(_pol),
                "落点指进技能目录须 [POLLUTION] rc=3 且不创建（实得 rc=%s）" % rcp)
            # 假对照：同一条命令把落点改回项目侧临时目录 → 必须照常通过
            _pol_ok = os.path.join(proj, "_pollution_ok.json")
            rco, outo = cli("init", "--tl", tld, "--out", _pol_ok, "--recommended",
                            "--project", proj)
            chk("rec_pollution_guard_false_control_project_side",
                rco == 0 and os.path.isfile(_pol_ok) and "POLLUTION" not in outo,
                "项目侧落点不得被守卫误伤（实得 rc=%s）" % rco)
            # 变异②：故意缺字形字体 → 该格降 null + basis 留字体证据，不得写入显示不出的形
            gui("bad.ttf")
            _out2 = os.path.join(proj, "_reg2.json")
            rc2, _ = cli("init", "--tl", tld, "--out", _out2, "--recommended",
                         "--project", proj, "--template", DEFAULT_RECOMMENDED_TEMPLATE)
            with io.open(_out2, encoding="utf-8") as f:
                d2 = json.load(f)
            fr2 = d2.get("fr_FR", {})
            de2 = d2.get("de_DE", {})
            _b2 = str(fr2.get("basis", ""))
            chk("rec_m2_missing_glyph_downgraded",
                rc2 == 0 and fr2.get("quotes", {}).get("outer") is None
                and "字体门禁" in _b2 and "U+00AB" in _b2,
                "缺字形格必须降 null 且 basis 带 U+00AB 缺位证据（rc=%s）" % rc2)
            chk("rec_m2_no_undisplayable_form_value_written",
                (_all_decided_cps(d2) & {0x00ab, 0x00bb}) == set(),
                "任何已采纳槽的值都不得含缺位的 U+00AB/U+00BB")
            chk("rec_m2_present_glyph_still_adopted",
                de2.get("ellipsis") == chr(0x2026) and de2.get("status") == "decided",
                "字体含 U+2026 的 de_DE.ellipsis 仍应采纳升 decided")
            # 假对照：字体含全部字形 → 该格采纳、无降 null、带实测通过证据
            gui("good.ttf")
            _out2c = os.path.join(proj, "_reg2c.json")
            rc2c, _ = cli("init", "--tl", tld, "--out", _out2c, "--recommended",
                          "--project", proj, "--template", DEFAULT_RECOMMENDED_TEMPLATE)
            with io.open(_out2c, encoding="utf-8") as f:
                d2c = json.load(f)
            _b2c = str(d2c["fr_FR"].get("basis", ""))
            chk("rec_c1_full_font_adopts_all",
                rc2c == 0 and d2c["fr_FR"]["quotes"]["outer"] == [chr(0x00ab), chr(0x00bb)]
                and "字体门禁" not in _b2c and "字体实测通过" in _b2c,
                "全字形字体下 fr outer 采纳并带实测通过证据（rc=%s）" % rc2c)
            # 变异③：同一命令重跑两次 → 第二次零写入、sha256 一致
            d_first = digest(_out2c)
            rc3, out3 = cli("init", "--tl", tld, "--out", _out2c, "--recommended",
                            "--project", proj, "--template", DEFAULT_RECOMMENDED_TEMPLATE)
            chk("rec_m3_rerun_idempotent",
                rc3 == 3 and "[ALREADY]" in out3 and d_first == digest(_out2c),
                "重跑必须 rc=%s（ALREADY）且文件 sha256 不变" % rc3)
            # 项目根发现：零解停手（--tl 指向不含 game/ 的目录且不给 --project）
            rc0x, _ = cli("init", "--tl", tl, "--out", os.path.join(proj, "_noreg.json"),
                         "--recommended", "--template", DEFAULT_RECOMMENDED_TEMPLATE)
            chk("rec_c2_project_discovery_zero_stops", rc0x != 0,
                "既无 --project、--tl 又反推不出含 game/ 的项目根→零解停手 rc=%s" % rc0x)

            # ---- 洞 2：status 白名单门禁（与字体门禁两条独立）----
            # 病灶回看：--recommended 采纳只看 _decided_keys 与字体，格子里的 status 改成
            # AMBIGUOUS 也照样 rc=0 落形——拍板状态成了装饰。下面四组各带假对照。
            OUTER_PAIR = [chr(0x00ab), chr(0x00bb)]

            def tmpl_mut(name, status):
                """拷一份默认推荐模板，把 fr_FR.quotes.outer 的 status 换成给定值（None＝删掉该键）。"""
                with io.open(DEFAULT_RECOMMENDED_TEMPLATE, encoding="utf-8") as f:
                    doc = json.load(f)
                if status is None:
                    doc["fr_FR"]["quotes"]["outer"].pop("status", None)
                else:
                    doc["fr_FR"]["quotes"]["outer"]["status"] = status
                p = os.path.join(proj, name)
                with io.open(p, "w", encoding="utf-8", newline="") as f:
                    json.dump(doc, f, ensure_ascii=False)
                return p

            def rec_run(tpath, outname, fontfile):
                gui(fontfile)
                op = os.path.join(proj, outname)
                rcx, outx = cli("init", "--tl", tld, "--out", op, "--recommended",
                                "--project", proj, "--template", tpath)
                dat = None
                if os.path.exists(op):
                    with io.open(op, encoding="utf-8") as f:
                        dat = json.load(f)
                return rcx, outx, op, dat

            def basis_of(dat):
                return str(((dat or {}).get("fr_FR") or {}).get("basis", ""))

            def note_for(dat, key):
                r"""从 prof['basis'] 里切出**指定格那一条**依据。
                逐格 notes 用「；」拼接且每条自带 "lang.slot " 前缀，不切片就会把同语
                其他格的理由连坐进来（m7 第一轮就是这么被别的格「状态门禁通过」假 FAIL）。"""
                s = basis_of(dat)
                i = s.find(key + " ")
                if i < 0:
                    return ""
                end = len(s)
                for p in SLOT_PATHS:
                    k = s.find("%s.%s " % (key.split(".")[0], p), i + 1)
                    if 0 <= k < end:
                        end = k
                return s[i:end]

            # 断言① AMBIGUOUS 不采纳（假对照：同格改成 recommended → 正常采纳）
            p_amb = tmpl_mut("_t_amb.json", "AMBIGUOUS")
            rc_amb, _, _, d_amb = rec_run(p_amb, "_reg_amb.json", "good.ttf")
            n_amb = note_for(d_amb, "fr_FR.quotes.outer")
            chk("rec_m4_ambiguous_status_not_adopted",
                rc_amb == 0 and d_amb is not None
                and slot_undecided(get_slot(d_amb["fr_FR"], "quotes.outer"))
                and "状态门禁" in n_amb and "AMBIGUOUS" in n_amb,
                "AMBIGUOUS 格必须降 null 且 basis 点名状态门禁（rc=%s）" % rc_amb)
            chk("rec_m4_form_never_written_when_status_unadoptable",
                d_amb is not None and "quotes.outer" not in locked_slots(d_amb["fr_FR"]),
                "「form 有值但 status 不可采纳 ⇒ 绝不写入形」：已锁定槽里不得出现 quotes.outer")
            p_rec = tmpl_mut("_t_rec.json", "recommended")
            rc_rec, _, _, d_rec = rec_run(p_rec, "_reg_rec.json", "good.ttf")
            chk("rec_c3_recommended_status_adopted_control",
                rc_rec == 0 and d_rec is not None
                and get_slot(d_rec["fr_FR"], "quotes.outer") == OUTER_PAIR,
                "假对照：只把 status 换成 recommended → 正常采纳（rc=%s）" % rc_rec)
            # 断言② 未知 status 拒收（假对照：已知非采纳态 FONT-CONDITIONAL → 降 null 而不炸模板）
            rc_unk, out_unk, p_unk_out, _ = rec_run(tmpl_mut("_t_unk.json", "TOTALY-SURE-OK"),
                                                    "_reg_unk.json", "good.ttf")
            chk("rec_m5_unknown_status_rejects_nonzero",
                rc_unk != 0 and "status" in out_unk and "fr_FR.quotes.outer" in out_unk
                and not os.path.exists(p_unk_out),
                "未知 status 必须非 0 点名且不留半成品表（rc=%s）" % rc_unk)
            p_fc = tmpl_mut("_t_fc.json", "FONT-CONDITIONAL")
            rc_fc, _, _, d_fc = rec_run(p_fc, "_reg_fc.json", "good.ttf")
            chk("rec_c4_known_nonadoptable_downgrades_not_errors",
                rc_fc == 0 and d_fc is not None
                and slot_undecided(get_slot(d_fc["fr_FR"], "quotes.outer"))
                and "FONT-CONDITIONAL" in note_for(d_fc, "fr_FR.quotes.outer"),
                "假对照：已知非采纳态降 null，不拒整份模板（rc=%s）" % rc_fc)
            # 断言③ DECIDED 正常采纳（假对照：缺 status → 没有授权声明→降 null）
            p_dec = tmpl_mut("_t_dec.json", "DECIDED")
            rc_dec, _, _, d_dec = rec_run(p_dec, "_reg_dec.json", "good.ttf")
            chk("rec_c5_decided_status_adopted",
                rc_dec == 0 and d_dec is not None
                and get_slot(d_dec["fr_FR"], "quotes.outer") == OUTER_PAIR
                and "状态门禁通过" in note_for(d_dec, "fr_FR.quotes.outer"),
                "DECIDED（大写，大小写不敏感）正常采纳并留状态证据（rc=%s）" % rc_dec)
            rc_mis, _, p_mis_out, d_mis = rec_run(tmpl_mut("_t_nostat.json", None),
                                                  "_reg_nostat.json", "good.ttf")
            chk("rec_m6_missing_status_downgraded",
                rc_mis == 0 and d_mis is not None
                and slot_undecided(get_slot(d_mis["fr_FR"], "quotes.outer"))
                and "状态门禁" in note_for(d_mis, "fr_FR.quotes.outer"),
                "缺 status = 没有授权声明 → 降 null 而非默认放行（rc=%s）" % rc_mis)
            # 断言④ 两条门禁独立：缺字形即使 DECIDED 也降 null；字体过关也救不了 AMBIGUOUS
            rc_dbf, _, _, d_dbf = rec_run(p_dec, "_reg_dec_badfont.json", "bad.ttf")
            n_dbf = note_for(d_dbf, "fr_FR.quotes.outer")
            chk("rec_m7_decided_but_missing_glyph_still_downgraded",
                rc_dbf == 0 and d_dbf is not None
                and slot_undecided(get_slot(d_dbf["fr_FR"], "quotes.outer"))
                and "字体门禁" in n_dbf and "状态门禁" not in n_dbf,
                "DECIDED 验不了缺字形：降 null 且 basis 只把锅归到字体门禁（rc=%s und=%s font=%s stat=%s）"
                % (rc_dbf, d_dbf is None or slot_undecided(get_slot(d_dbf["fr_FR"], "quotes.outer")),
                   "字体门禁" in n_dbf, "状态门禁" in n_dbf))
            chk("rec_m8_font_pass_does_not_rescue_unadoptable_status",
                "状态门禁" in n_amb and "字体门禁" not in n_amb,
                "字体全过关也救不了 AMBIGUOUS：两道门各判各的（假对照＝上一条）")
            # 门函本身三态可分辨 + load 阶段就把结论钉在格子上（下游无从"忘记"判）
            kinds = [status_gate({"status": s})[0] for s in
                     ("DECIDED", "recommended", "AMBIGUOUS", "font_conditional", None, "", "nonsense")]
            chk("rec_c6_status_gate_three_way",
                kinds == ["adopt", "adopt", "reject", "reject", "reject", "reject", "unknown"]
                and status_gate({})[0] == "reject",
                "status_gate 三态分辨：采纳 / 降 null / 未知拒收（实得 %s）" % kinds)
            c_amb = load_recommended_template(p_amb)["fr_FR"]["quotes.outer"]
            c_rec = load_recommended_template(p_rec)["fr_FR"]["quotes.outer"]
            chk("rec_c7_loader_marks_adoptable_flag",
                c_amb["adoptable"] is False and c_amb["status"] == "ambiguous"
                and c_rec["adoptable"] is True,
                "load 阶段就带 adoptable 标记，字体/状态两门在 build 里才能各自独立地判")
        except Exception as e:
            chk("rec_block_crashed", False, repr(e))
    else:
        chk("rec_template_present", False, "推荐模板缺失：%s" % DEFAULT_RECOMMENDED_TEMPLATE)

    total = len(results)
    passed = sum(1 for r in results if r)
    print("Selftest result: %d/%d passed" % (passed, total))
    return 0 if passed == total else 1


def main():
    no_preset_glyph()
    ap = argparse.ArgumentParser(description=u"标点登记表生成器（零预填骨架＋显式拍板注入，绝不替用户定形）")
    sub = ap.add_subparsers(dest="cmd")
    p1 = sub.add_parser("init")
    p1.add_argument("--tl", required=True)
    p1.add_argument("--out", required=True)
    p1.add_argument("--decide", action="append",
                    help=u"lang[.slot]=U+XXXX[.n]，可重复；唯一允许的字形来源（槽：%s）"
                         % ", ".join(SLOT_PATHS))
    p1.add_argument("--basis", help=u"拍板出处（给了 --decide 就必填）")
    p1.add_argument("--termdb", help=u"反查术语库语言码，报「目录有库无 / 库有目录无」两类缺口")
    p1.add_argument("--lang-map", help=u"短码 -> locale 桥表 JSON（缺省读 vn-termdb/scripts/lang_map.json）")
    p1.add_argument("--recommended", action="store_true",
                    help=u"从随技能分发的推荐模板 punct-registry-recommended.json 起表：逐格先过 status 白名单门禁"
                         u"（只有 decided/recommended 可采纳，AMBIGUOUS／未知／缺 status 降 null），再过目标项目当前"
                         u"渲染字体 cmap 实测（显示不出也降 null）——两道门禁彼此独立，任一不过都不写形")
    p1.add_argument("--project", help=u"--recommended 定位项目根以做字体实测（不给则从 --tl 反推含 game/ 的祖先；多解/零解停手）")
    p1.add_argument("--template", help=u"推荐模板路径（缺省读 vn-termdb/references/punct-registry-recommended.json）")
    p2 = sub.add_parser("check")
    p2.add_argument("--registry", required=True)
    p2.add_argument("--tl", help=u"给了就用 game/tl 实际目录名校验语言键")
    p3 = sub.add_parser("decide")
    p3.add_argument("--registry", required=True)
    p3.add_argument("--tl", help=u"给了就用 game/tl 实际目录名校验语言键")
    p3.add_argument("--decide", action="append", required=True,
                    help=u"lang[.slot]=U+XXXX[.n]|\\uXXXX|枚举词，可重复；就地追加，"
                         u"同槽已登记且形不同 → [CONFLICT] 拒，同槽同形 → [ALREADY] 非 0")
    p3.add_argument("--basis", required=True, help=u"拍板出处（必填，无依据的码点形不许落盘）")
    sub.add_parser("selftest")
    args = ap.parse_args()
    if args.cmd == "init":
        return cmd_init(args)
    if args.cmd == "check":
        return cmd_check(args)
    if args.cmd == "decide":
        return cmd_decide(args)
    if args.cmd == "selftest":
        return cmd_selftest(args)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
