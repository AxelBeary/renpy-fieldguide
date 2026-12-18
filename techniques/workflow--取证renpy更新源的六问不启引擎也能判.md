# 取证 Ren'Py 更新源（或别人发行物）的六问：不启引擎也能判

## 适用场景

要回答下面这类问题时（都**不需要**跑游戏、不需要联网打补丁）：

- 某个项目声称"支持增量更新/热更新"，是真的吗？做到了什么程度？
- 手里有一份别人的发行目录（含 `update/` 或 `updates.json`、`*.rpu`、`current.json`），能不能判定它是否自洽？
- 本仓要发"内容补丁"，在"官方更新器路线"与"离线手工投放路线"之间怎么选？
- 用户报"更新后启动不了 / 补丁没生效"，第一刀切在哪里？

不适用于：更新链的**机制细节本身**（那些写在 `docs/facts/updater-distribution-facts.md`【卡1】，本卡只做"取证动作清单"，不复述机制）；
也不适用于 web 分阶下载的取证（【卡1】§八 有专门口径）。

## 做法

**六问按顺序问，每一问都给"看什么文件/字段 → 判据 → 失败时用户会看到什么"。**

**问 1：服务器满足 Range 吗？**
看 `updates.json` 旁边有没有 `rpu/` 目录、`*.rpu` 与 file list（`*.files.rpu`）是否与 json 同级。
判据：官方对服务端的唯一硬要求就是支持 HTTP range 查询 [DOC:updater.html]；引擎请求时**必带 `Accept-Encoding: identity`**
[SDK:renpy/update/download.py:130]——若反代强制 gzip，`Content-Range` 偏移就对不上本地写入位置。
失败表现：**不报错**，非 206 会静默回退整文件下载 [SDK:renpy/update/download.py:209] ⇒ "补丁特别慢"与"补丁失败"是两件事，取证时要分开。

**问 2：信任链在不在？谁验？**
找三样：`updates.ecdsa`、`rpu_digest` 字段、公钥文件。判据：
`rpu_digest` 是对 file list **原始字节**再算一次 sha256，不匹配就抛 `File list digest does not match.`
[SDK:renpy/common/00updater.rpy:423]；公钥按三级回退取（更新目录 `key.pem` → `basedir/public_key.pem` → `basedir/update/key.pem`）
[SDK:renpy/common/00updater.rpy:800]–[SDK:renpy/common/00updater.rpy:809]，取到才把"必须验签"置真 [:812]。
**必查项**：`updates.json` 里的 `monkeypatch` 字段会被 `exec` [SDK:renpy/common/00updater.rpy:874]
⇒ 更新服务端等于远程代码执行入口；审计别人发行物时，这一字段只要出现就要单独记录（不是可选项）。

**问 3：版本口径对不对？**
判据：**只做等值比较**，没有 semver 排序 [SDK:renpy/common/00updater.rpy:919] ⇒ 服务端把 version 写小也照样"有更新"（可降级），
写"版本号必须递增"是失实。本地账本 `update/current.json` **不含哈希也不含尺寸**，只有三类名字数组
[SDK:renpy/update/common.py:277] ⇒ 手工替换文件不会改账本，更新器会认为"已装且相同"，永远不修。
强推通道：`force` 入参或 `RENPY_FORCE_UPDATE` [SDK:renpy/common/00updater.rpy:162]。

**问 4：增量的粒度是什么？**（决定"改一张图要重下多少"）
判据：段（segment）上限 2 MiB [SDK:renpy/update/common.py:171]、块文件上限 50 MiB [SDK:renpy/update/generate.py:39]、
zlib 收益不足 5% 就不压 [SDK:renpy/update/generate.py:130]；**RPA 归档按"归档内文件"切段** [SDK:renpy/update/common.py:181]
⇒ 看发行物是"一个大归档"还是"按类型切了多个归档"，就能预判它的更新粒度（多个归档＝更细，见【卡2】§四 的 5 归档切分）。

**问 5：失败与半成品怎么处理？**
按顺序看四个落点：① 影子文件 `<名>.new.rpu`（存在则以 `r+b` 续写、**不截断** [SDK:renpy/update/update.py:459]–[SDK:renpy/update/update.py:472]）；
② 残留的 `.new.rpu` 被改名 `.old.rpu` 当**增量数据源**复用 [SDK:renpy/update/update.py:257]；
③ 只有段哈希不匹配才中止 [SDK:renpy/update/update.py:544]–[SDK:renpy/update/update.py:548]（**已写入的段不回滚**）；
④ 删不掉的进 `update/deferred.txt`（`R`/`D` 两命令）+ `update/deleted/`，下次启动先 `sleep(3)` 再消化
[SDK:renpy/update/deferred.py:139]。⇒ 取证动作：目标目录里若同时存在 `*.new.rpu`、`deferred.txt`、`update/deleted/` 非空，
说明**上一轮没跑完**，此时任何"补丁没生效"的结论都要推迟，先看这一轮收尾。

**问 6：装完之后引擎会不会真用它？**
判据：`get_alternate_base()` 读 `update/version.json` 里各模块的 `renpy_version` **前三段**与当前引擎比较，
不等就退回原 `basedir`（下载目录整体失效）[SDK:renpy/bootstrap.py:102]–[SDK:renpy/bootstrap.py:168]。
⇒ 这一条同时解释"官方 DLC 首次安装为什么会传全部数据"（`add_dlc_state` 把新模块 `version` 写成 0 触发等值不等
[SDK:renpy/common/00updater.rpy:887]）与"下载器游戏必须同引擎版本"的文档要求 [DOC:downloader.html]。
收尾还有 `set_xbit()`（`chmod 0o755`，失败抛错）[SDK:renpy/update/update.py:623] ⇒ "更新成功但 Linux 启动不了"的第一刀在这。

**两路线选型（问 3/问 6 的推论，可直接答）**：

| 需求 | 选 | 判据 |
|---|---|---|
| 要能被更新器修/回滚、可审计安装态 | 官方 DLC/更新器 | 需要服务器（问 1、问 2）；账本 `current.json` + `get_installed_packages()` [SDK:renpy/common/00updater.rpy:987] |
| 玩家自行下载 zip 手工投放（无服务器 / 内容政策不允许上架） | 自建 searchpath 双轨 | 素材轨可热挂载，脚本轨必须重启；无账本 ⇒ 只能靠**探针文件**判存在（手法见 `workflow--无服务器发可选内容补丁的素材脚本双轨挂载法.md`） |
| 只想把首包变小但不想搭服务器 | web 分阶下载 / 下载器游戏 | 前者只在 `variant=='web' and format=='zip'` 生效且需真实 HTTP 源 [SDK:launcher/game/web.rpy:55]；后者是**另一个 Ren'Py 工程**且两包必须同引擎版本 [DOC:downloader.html] |

## 出处

- 引擎一手回读（行号全部本轮或上轮回读核实）：
  [SDK:renpy/common/00updater.rpy:162]、[SDK:renpy/common/00updater.rpy:423]、[SDK:renpy/common/00updater.rpy:874]、
  [SDK:renpy/common/00updater.rpy:800]、[SDK:renpy/common/00updater.rpy:887]、[SDK:renpy/common/00updater.rpy:919]、
  [SDK:renpy/common/00updater.rpy:987]、[SDK:renpy/update/generate.py:130]、[SDK:renpy/update/common.py:171]、
  [SDK:renpy/update/common.py:181]、[SDK:renpy/update/common.py:277]、[SDK:renpy/update/download.py:130]、
  [SDK:renpy/update/download.py:209]、[SDK:renpy/update/generate.py:39]、[SDK:renpy/update/update.py:257]、
  [SDK:renpy/update/update.py:459]、[SDK:renpy/update/update.py:544]、[SDK:renpy/update/update.py:623]、
  [SDK:renpy/update/deferred.py:139]、[SDK:renpy/bootstrap.py:102]、[SDK:launcher/game/web.rpy:55]
- 官方页：[DOC:updater.html]、[DOC:downloader.html]、[DOC:build.html]
- 本仓长期资产：`docs/facts/updater-distribution-facts.md`（【卡1】机制层全文）、
  `docs/facts/mod-loading-and-multilang-layout.md`（【卡2】§三、§四 离线挂载与切包）、
  `techniques/save--内容补丁装没装用文件是否参与编译表达-…md`（文件视角，与本卡的状态视角互补）
- 三方开源件：离线补丁包与自造归档的做法读自 `ksre` 仓（MPL-2.0，只读思路、未复述其代码）

## 验证状态

⚠️ **全程静态取证**：本并行期禁启引擎（契约 §三.1），六问都没有实机正向复现。
已核实的是"这些字段/分支/字符串在源码与官方页里确实存在且行号可翻"；
**未证实**的是各失败路径的真实用户可见表现（例如"非 206 静默回退"是从代码分支读出，未抓包验证）。
🔁 两路互证的两条：`public_key.pem` 放进 base（[DOC:downloader.html] 文档要求 × [SDK:renpy/common/00updater.rpy:804] 源码回退）；
`set_xbit` 与 `xbit_patterns`（运行期 [SDK:renpy/update/update.py:623] × 打包期 [SDK:renpy/common/00build.rpy:312]）。

## 反例

- **不要**靠比对文件 mtime 或整文件校验和去判"要不要更新"——引擎不看这两个（段表哈希 + 版本等值才是判据，【卡1】§二）。
- **不要**用 `python -m renpy.update <url> <dir>`（即 `update.py main()`）去打补丁：它构造完 `Update` 就结束了，
  没调 `init()`/`update()`，是半成品 [SDK:renpy/update/update.py:636]–[SDK:renpy/update/update.py:649]。
- **不要**在 zsync 路径上花时间：官方称其过时 [DOC:updater.html]、默认 `build.update_formats=["rpu"]` [DOC:build.html]；
  8.6.2 的引擎运行时已把 zsync/`unpack()` 分支整条移除（launcher 的构建工具与 [DOC:build.html] 文档仍保留旧 zsync 构建格式，官方称 8.7 才移除；8.5.3 该分支曾有一处调用 `renpy.update.deferred.defer_unlink` 而 `deferred.py` **无此定义**，随移除消失，【卡1】§四-8）。
- **不要**把"没有 `update/` 目录"读成"这游戏不支持更新"——mac app 包的更新器本就不可用 [DOC:build.html]，
  而 `android/ios/web` 三内置包全部 `update=False, dlc=True` [SDK:renpy/common/00build.rpy:431]–[SDK:renpy/common/00build.rpy:433]（同表上还有 `gameonly` [:422]）。
- **不要**为了省事手写更新器：`allow_cancel=True` 入参会被体内无条件覆盖成 False [SDK:renpy/common/00updater.rpy:212]（⚠️），
  这类细节只有读源码才知道，抄文档会抄错。

## 升级条件

- 一旦有真实服务器/真实发行物可做**正向实测**（能抓包看 206/整文件回退、能造一个坏 `rpu_digest` 看报错），
  本卡应升为 `renpy-updater` 技能，并把【卡1】降级为"机制参考附录"。
- 若本仓将来真要发自更新包，应先补三项缺一不发布：签名与公钥投放路径、Range 支持的服务器、`version` 递增策略（等人读版本与账本版本一致）。
- 与 `qa--官方-lint-不查-label-可达性必须自建调用图或-testcase-全跑.md` 属同一族"官方工具查不到的要自建取证"，
  若再攒到第三张同类卡（发行物审计），应合并为一份 `docs/facts/` 的"发行物审计口径"节。
