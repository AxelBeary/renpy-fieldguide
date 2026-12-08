# Py2 老语法在 8.x 由编译期回退自动改写，排除老附件要看语义病不是语法

## 适用场景
判断一份 2012–2017 年的 Ren'Py 老工程／老附件"在 8.5.3 上还能不能用"。典型动作是给外部资源做吸收队列排序、或决定要不要把某个 Cookbook 帖列进"可实测"名单。**本卡存在的理由**：本仓多轮调研一直把"文件里有 Py2 写法"当成"编译期就炸"的硬排除理由，据此误压过若干条其实能跑的件；该判据 2026-09-22 经源码核实后**作废**。

## 做法
1. **不要用"有 Py2 语法"作排除判据**。引擎编译路径是：先按 Py3 正常编译 → 捕获 `SyntaxError` → **回退调用 `renpy.compat.fixes.fix_tokens(source)` 重编** → 再失败则 `fix_ast(tree)` 补一轮。改写器覆盖 `raise X, Y` 式抛出、`print` 语句、八进制字面量、`<>` 比较、反引号 repr 等。锚：`[SDK:renpy/compat/fixes.py]`（`fix_raise` 等）、`[SDK:renpy/python.py]`（SyntaxError 回退分支）。
2. **一批 Py2 名字在 store 里是活的**，不要因为它们判"这是 Py2 代码跑不了"：`basestring` 定义为 `(str,)`，经 `minstore` 白名单播种进 store，`init python` 与 `python` 块里可直接用；同批播种进来的还有 `unicode`、`range`、`open`、`round`、`chr`、`str`、`pystr`、`bchr`、`bord`、`tobytes`、`PY2`（这些是 `minstore.py` 第 23 行那条 import 与第 195 行白名单里**实际列出的**，未列者不要凭印象加）。锚：`[SDK:renpy/compat/__init__.py]`、`[SDK:renpy/minstore.py]`。
3. **真正的判据是语义类 Py2 病**——引擎不会替你修的那些：`dict.iteritems()` / `itervalues()` / `iterkeys()`、`for k, v in some_dict:` 式隐式解包、`/` 整数除法取整语义变化、依赖 Py2 排序比较器（`cmp=` 或返回 -1/0/1 的函数）、以及 `map()`／`filter()` 返回迭代器后被**迭代两次**（表现为静默零产出，不报错，最难查）。
3b. **两条 2026-09-22 一手核出的收窄与补充**：① `iteritems()` 一类不能一刀切判炸——`[SDK:renpy/revertable.py]` 给 Revertable 容器挂了 `itervalues = dict.values` / `iterkeys` / `iteritems` 别名，所以走 `default`/store 的 RevertableDict 上调 `iteritems()` **能跑**，只有普通 dict 才炸；判据要按"这个字典是不是引擎可回滚对象"分。② 真正任何版本都救不回来的是**名字改写**：类体内引用模块级 `__名字` 会被 Python 改写成 `_类名__名字`，运行时必 `NameError`（本机 3.13 复现），这比 Py2 语法硬得多，可直接作排除判据。
4. **落地顺序**：先按第 3 条扫一遍语义病 → 有语义病的标"需返工"并列出具体点位 → 只有语法老的标"可直接进沙盒实测"。别反过来。
5. 语法能自动修 ≠ 行为等价。改写只保证**能编译**，不保证语义与 Py2 时代一致；凡涉及上面第 3 条里"除法/排序/迭代器"的地方，仍要跑一遍才算验过。

## 出处
✅ 一手（本机 8.5.3 源码，2026-09-22 主代理逐锚核实）：`renpy/compat/fixes.py` 内 `fix_raise` 存在且带行号可查；`renpy/python.py` 编译函数中确有"SyntaxError → `fix_tokens` 重编 → `fix_ast` 再编"的三级回退；`renpy/compat/__init__.py` 定义 `basestring = (str,)` 并列入 `__all__`，`renpy/minstore.py` 将其播种进 store。
本卡由 lemmasoft 附件正文蒸馏批触发：多路读手先按"Py2 必炸"下判，RAR-1 路提出异议并给出锚，主代理回源码核后推翻原判据。过程存证 `（内部取证记录，未随库公开）`、`RAR-1.md`，结论落点 `（未公开的内部台账）` §十二 6。

🔧 **本卡判据的一个干净实证件（双向指针）**：`techniques/minigame--网格战术玩法的几何与算法层-一次仿射投影加一张邻接图跑三种查询.md` 的出处件——2012 年前后的战棋几何层，**通篇零 Py2 专属语法**（`raise X, msg`／`print` 语句式／`xrange`／`has_key`／`iteritems` 六式复算 0 命中），**却能编译、只在跑到第 410/521/861 与 60/121 那五处时才炸**。⇒ "语法层全清白、病全在语义层"这件事被这一份件一次性证明，比拿一份满篇 `print "x"` 的老件当例子更有说服力。

## 验证状态
✅ 一手（源码级，三条锚全部复现）。
⚠️ **未跑引擎实测**：本卡是读源码得出的编译路径结论，没有做"拿一份真 Py2 老工程在 8.5.3 上编译通过"的正向实验。要当配方使用前，先在 `sandbox/renpy-lab` 放一份含 `raise X, Y` 与 `print` 语句的老件跑一次 compile/lint 确认。

## 反例
- **别把它读成"老代码都不用改"**。自动改写只兜语法；语义病（第 3 条）一律要人工改，且其中"迭代器被消费两次"是**静默失效**，不报错也不崩，比语法错误危险得多。
- **别拿它当"年代久 = 没问题"的反向依据**。年代仍影响 API 覆盖面（`transclusion`、`LayeredImage`、变体系统等后来才有的东西老件里不可能有）。本卡只废掉"Py2 语法"这一条排除理由，没废掉年代判据本身。
- **别把"未注册音频通道"当 Py2 问题**：`[SDK:renpy/audio/audio.py]` 对既没 `register_channel` 又不匹配 `config.auto_channels` 的通道名直接抛异常（`Audio channel ... is unknown.`），老包里 `Play("自定义名")` 而全工程零注册的一点即炸；这与 Py2 无关，且 **lint 不查函数级音频**，属独立体检项。
- 不要用"文件里搜到 GPL/MIT 字样"就判授权——本批实证 `example` / `sample` / `simple` 这类词会造出大量子串假阳（约 80 行），必须词边界扫。见 `qa--单趟外部抓取的字段缺失否定读数不能当证据.md` 做法 5。
- 反例登记：读手一度据"8.x 已弃 `screen navigation`""有无 `transclusion` 可判代际"下结论，实测官方 the_question 教程工程照用 `navigation` 且同样无 `transclusion` → 两条都被撤回。**"某个写法现在不流行了"不等于"引擎不支持"**。

## 升级条件
① 若在 `sandbox/renpy-lab` 做出正向实测（老件确实编译通过并记录被改写了哪些行），本卡的 ⚠️ 升为 ✅ 一手实测，并把"三级回退"的具体触发顺序写进做法段。② 若攒到 3 例"自动改写后能编译但行为变了"的案例，应拆出独立判据（哪些改写有语义副作用），本卡退化为索引。③ 若未来 Ren'Py 移除 `compat.fixes`（Py2 兼容层退役），本卡整体作废，需在卡头标失效日期。
