# 臆造 API 名黑名单：写 config/renpy 前先在 SDK grep

> 2026-09-09 批 D 路实测产出，主代理收口落地。防 AI 编造不存在的 API/config 名。

## 适用场景
AI 写 Ren'Py 代码时最容易犯的错——引用一个不存在的 `config.*` / `renpy.*` 名，且报错往往推迟到运行期。

## 做法
1. 写任何 `config.*` / `renpy.*` 之前，先在**本机 SDK 里 grep 一遍**（`<RenPySDK>\renpy\` 源码 + `<RenPySDK>\doc\` 117 页（8.6.2；8.5.3 时为 113 页））；grep 不到就当不存在
2. 需要批量校验时用官方 `--json-dump` 导出命名空间，把"引用的名字"与"存在的名字"做集合差
3. 记住本批核出的 **21 个臆造名**（黑名单见下）与 B4 核查批并入的 **4 个论坛流传臆造名**，它们看起来都很像真的
4. **另一半同样重要：名字是真的，但整套东西引擎已经有了**——引入任何社区配方（论坛附件、第三方 `.rpy`）前先跑四步核查（2026-09-22 批 lemmasoft Cookbook 蒸馏一次撞出四例）：
   - ①拿外部件与 `renpy/common/` 的候选文件做**行级对照**：连说明注释与**同一处拼写错误**都逐字相同，是最强的"同源/已被吸收"证据（tid 35749 那 27 条缓动曲线与 `common/000atl.rpy` 即此情形）；
   - ②**数独有名字**：把外部件注册的名字集与引擎同名家族的名字集做差集，差集为 0 就是零增量（该例附件独有曲线数 = 0）；
   - ③看它是否**遮蔽内置名**或抄内置库文档串（tid 27031 把自定义函数命名成引擎内置的 `Function`，且说明文本整段来自引擎公共库）；派生自 `common/` 的改造件（tid 27298 派生自 `00obsolete.rpy`、tid 59677 派生自 `00library.rpy`）一律按"引擎已有"处理，最多进反例；
   - ④判"引擎没有某能力"要走**四通道加阳性对照**（`.py` / `common`+`gui`+`launcher` 的 `.rpy` / 117 页（8.6.2；8.5.3 时为 113 页）文档 / 大小写不敏感换扫描方式复核），本批用此法确认 8.5.3 的 `Color` 不认 CSS 具名颜色（四通道全 0、阳性对照同法命中）——所以"要颜色名就自建表，且表要压到 init 负优先级"是真需求，见 `techniques/engine--init-offset-与四类语句的默认-init-优先级-常量表要压到负优先级才能跨文件引用.md`。
   把社区件塞进工程的额外代价：引擎自带版走**具名 early 块并声明不参与存档**，社区散发的同名文件走无名块 → 用旧副本静默盖过引擎默认、还污染 store 命名空间（该差异在 `common/000atl.rpy` 头部可直接读到）。

**黑名单（8.5.3 实测不存在，8.6.2 四通道复核仍 0）**：`config.max_fps`、`config.idle_frames`、`config.text_cps`（真身 `preferences.text_cps`）、`config.say_wait_timeout`、`config.say_all_text`、`config.transitions`、`config.restart_on_invalidate`、`config.fadeout_video`、`config.movie_physical_size`、`config.video_scale`、`config.gl_scale`、`config.render_multisamples`、`config.main_menu_screen`、`config.dynamic_background`、`config.atl_time_warp`、`renpy.get_image_at`、`renpy.time()`（`renpy.time` 是 stdlib time 模块，模块不可调用；要墙钟写 `renpy.time.time()`，如 [SDK:renpy/common/00voice.rpy:533]；游戏内经过时间写 `renpy.get_game_runtime()` [SDK:renpy/exports/contextexports.py:418]；`renpy.get_time()` 亦查无）、`ypans`（真身 `ypan`）、`Context.screens` 等。

**B4 核查批并入（2026-09-14，论坛 t70561 等流传的四名，py/rpy/doc 四通道×双通道 0 命中 + 阳性对照确认；「AttributeError」仅为 t70561 OP 帖内自述＝二手佐证，非本地实测）**：

| 名字 | 真身/正解 | 通道数（py/rpy/doc） |
|---|---|---|
| `config.save_name_callback` | 真身 `config.save_json_callbacks`（列表）[SDK:renpy/config.py:549]；剥前缀 `save_name_callback` 亦 0 | 0/0/0 |
| `FileExists`（文件动作/screen 函数） | 存档判空用 `FileLoadable`/`FileUsedSlots` + `renpy.can_load`；官方两份索引页 `File*` 家族 21 成员无此名；8.5.3 的 113 页与 8.6.2 的 117 页唯一命中 `FileExistsError` 是 Python 内置异常（`[DOC:reserved.html]`，勿混） | 0/0/1（假阳性） |
| `FileSlotInfo` | 真身 `FileJson(name, key=None, empty=…, missing=…)` [SDK:renpy/common/00action_file.rpy:279] + `renpy.slot_json()` [SDK:renpy/loadsave.py:656] + `renpy.get_save_data()` [SDK:renpy/loadsave.py:737] | 0/0/0 |
| `renpy.atl.compile` | **模块级**不存在：模块级只有 `compile_all()` [SDK:renpy/atl.py:305]；`compile` 只作为 ATL 类方法存在（[SDK:renpy/atl.py:650] 等 13 处）；[SDK:renpy/atl.py:682] 是 `self.atl.compile(...)` 方法调用，勿误读为模块函数 | 3（全假阳性）/0/0 |

**假阳性纠正**：`layout.defaults` **是真的**（`common/00layout.rpy` 定义、四处调用），别当臆造名。8.6.2 复核：`layout.defaults` rpy5；`config.overlay_functions` py1/rpy1；`platform_tts` py27，三者 doc 均 0（文档无不代表名字假）。同理勿把 H.1b 类「文档无但源码有」（如 `config.overlay_functions`、`platform_tts`）当臆造名——判之前先按下面「检索陷阱」跑四通道。

### 检索陷阱（2026-09-14 B4 核查批一手，判「不存在」前必读）

1. **子串假阳性**：搜 `renpy.atl.compile` 会命中 `compile_all`/`compile_queue`（3 处；8.6.2 复核同：`renpy.atl.compile` 边界 0、py 子串 3，`compile_all` 边界 3，ATL 类 `compile` 方法 13 处）——名字级判定必须用**带词边界与调用括号**的正则（如 `'\bFileExists\s*\('`），且正则交替分支必须写在**双引号**里（单引号字符串里的 `\|` 是字面竖线，静默 0 命中）。
2. **四通道强制**：`.py`（8.6.2 为 172；8.5.3 为 165）/ `common`+`gui/game`+`launcher/game` 的 `.rpy`（8.6.2 为 136；8.5.3 为 100）/ `doc\*.html`（117 页（8.6.2；8.5.3 时为 113 页），还要加去标签＋空白折叠）/ 大小写不敏感换扫描方式复核一次；另两张局部黑名单要知道：4 件只发 `.rpyc` 的官方库（`.rpy` 通道不可判、**但各配一份 `_ren.py` 明文可判**，2026-10-10 一手核实 + unrpyc 反编译互证；判不存在前先扫 `*_ren.py`）（`00db`/`00layeredimage`/`00sshtransition`/`00textshader`）与 **`.py` 里根本没有的模块**（如 `renpy/display/render.py`，编译扩展件在 `lib/<平台>/`），命中数 0 时必须注明「该通道对此符号不可判」。
3. **`.rpyc`/`.so`/`.dll` 二进制通道不得用于证否**：阳性对照实测 `FileJson`/`FileSlotName`/`save_json_callbacks` 在 61 件 `.rpyc` 里全 0（内嵌 pyc 压缩，无灵敏度）。
4. **`.py` 单通道不得证不存在**：`FileSlotName` 在 `.py` 里 0 命中；8.6.2 为 `.rpy` 1、doc 7（边界合计 8；8.5.3 时 `.rpy`+文档 10 处）（[SDK:renpy/common/00action_file.rpy:747]）。
5. **阳性对照**：判 0 命中前，同一批扫描里必须带一个**已知存在**的名字证明通道有灵敏度（B4 批用 `save_json_callbacks`：py 5 / rpy 1 / doc 13；8.6.2 复核 py 5 / rpy 1 / doc 12）。

## 出处
`（未公开的内部台账）`（12 个）、`lanes/d-s2-dynamic-menu-bg-build.md`（10 个）、`lanes/d-r2-redteam-verify-wave2.md`（复核 21 成立、1 假阳性）。4 名并入与检索陷阱：`（未公开的内部台账）` §1-C10、`verify/_verdict-B.md` §4（含命中数全表）。

## 验证状态
✅ 逐个在 8.5.3 SDK grep 核实（含反证：`Revolve` 曾被误判"已非公开名"，实际存在）。名字存在性随版本变化，升级 SDK 后须重跑 grep。
✅ B4 核查批并入的 4 名经四通道×双通道＋阳性对照复核（2026-09-13 主代理与 B 路子代理各自独立跑过一遍，2026-09-14 施工前再次抽查）；但「某名字从未存在」不可证——当时本地只有 8.5.3 一个版本（2026-12 已有 8.6.2 可复核），历史 changelog 0 命中只能写「8.5.3 不存在」，更早版本 ❓。2026-12 本机 8.6.2 四通道复核：黑名单与 B4 四名仍成立（`renpy.time` 的解释已按上文修正）。

## 反例
- 只看文档不看源码就断言"不存在"：`render.py` 与 `.pyx` 不在源码树里（Cython 编进 dll），"grep 无消费者"**不能**证明某属性是死的（`maxsize` 那条因此降级为待验）
- 把"我没搜到"写成"已核实其不存在"——红队两轮都抓到这类假精确

## 升级条件
把黑名单做成可执行闸门（`requests-to-main.md` R2：`--json-dump` 导命名空间做引用校验），从"人记"升级为"机器拦"。
