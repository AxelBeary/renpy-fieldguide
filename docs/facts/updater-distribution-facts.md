# 更新与分发事实卡：自更新链路的判定权、校验口径与 web 分阶下载

> 建立：2026-10-10（全量蒸馏批 L-KSRE-CI）。一手回读：本机 SDK 8.5.3 源码
> `renpy/update/`（update/common/deferred/download/generate）、`renpy/common/00updater.rpy`(2028 行)、
> `renpy/bootstrap.py`、`renpy/loader.py`、`renpy/webloader.py`、`renpy/exports/fetchexports.py`、
> `renpy/common/00build.rpy`、`renpy/common/00obsolete.rpy`、`launcher/game/{web,distribute,updater}.rpy`；
> 官方页 `[DOC:updater.html]` `[DOC:downloader.html]` `[DOC:build.html]` `[DOC:web.html]` `[DOC:cli.html]`。
> **标注口径**：并行期禁启引擎（契约 §三.1）⇒ 源码静态读数记 ✅，"运行时会/不会"级断言一律 ⚠️/❓。
> **分工**：`techniques/save--内容补丁装没装用文件是否参与编译表达-init三档建位覆盖对账-build-archive-classify出独立封包.md` 管"封包与本地存在性表达"；
> 本卡管"更新器眼里的安装态 + 传输与落盘机制"。两卡不重叠，交叉引用在 §六。
> **2026-12 复核**：本卡锚点/行号已按本机 SDK **8.6.2** 全量重标（`00updater.rpy` 现 1410 行；引擎运行时 zsync 通道与 `RPU_UPDATE` 已移除；launcher 的构建工具仍保留旧 zsync 构建格式）；保留的 8.5.3 措辞均为历史读数。

## 〇、八条一页结论

1. **判新旧不看哈希，看版本号等值**：`data["version"] == self.updates[name]["version"]` 相同即跳过 [SDK:renpy/common/00updater.rpy:919]。
   **没有 semver 排序** ⇒ 服务端把 version 写成更小的数同样"有更新"（可降级）。强推通道：`force` 入参或 `RENPY_FORCE_UPDATE` 环境变量 [SDK:renpy/common/00updater.rpy:162]。
2. **哈希只出现在传输侧**：file list 每段一个 sha256 [SDK:renpy/update/common.py:32]；本地 `update/current.json` **不含哈希也不含尺寸**，只有三类名字数组 [SDK:renpy/update/common.py:277]。
3. **信任链三条**：ECDSA（`updates.ecdsa`）、旧式 RSA（`.sig` + `renpy_public.pem`）、`rpu_digest`（对 file list 原始字节再算一次 sha256）[SDK:renpy/common/00updater.rpy:423]。
4. **半成品不删反用**：残留 `*.new.rpu` 被改名为 `*.old.rpu` 当作增量的**数据源** [SDK:renpy/update/update.py:257]。
5. **删不掉的进 deferred**：`update/deferred.txt`（`R`/`D` 两命令）+ `update/deleted/`；下次启动先 `time.sleep(3)` 再消化 [SDK:renpy/update/deferred.py:122]、[SDK:renpy/update/deferred.py:139]。
6. **"补丁装没装"还有第二判定**（状态侧，非文件侧）：`update/version.json` 里各模块的 `renpy_version` 前三段与当前引擎不等 ⇒ base 切回原目录，下载目录整体失效 [SDK:renpy/bootstrap.py:167]。
7. **web 分阶下载只在 `variant=='web' and format=='zip'` 生效**；规则三字段、type 只允许三个值、首匹配生效、扩展名另有硬白名单、**视频恒远程且不受该文件控制** [SDK:launcher/game/web.rpy:55]–[SDK:launcher/game/web.rpy:81]。
8. **派工前提需订正**：`RENPY_UPDATE_*` 家族里只有 `RENPY_UPDATE_SIMULATE` 属更新器；`RENPY_UPDATE_STRINGS`/`RENPY_UPDATE_TRANSLATIONS` 是翻译字符串表回写，与分发无关。更新器侧真名见 §七。

## 一、两份本地状态文件：谁写、谁读、缺了会怎样

| 文件 | 内容 | 写入者 | 读取者 | 缺失后果 |
|---|---|---|---|---|
| `update/current.json` | `{模块: {directories:[…], files:[…], xbit:[…]}}`，**只有名字** [SDK:renpy/update/common.py:277] | `save_state` [SDK:renpy/common/00updater.rpy:929] | `load_state` [SDK:renpy/common/00updater.rpy:750]、`check_versions` 的左侧 | 空 ⇒ `allow_empty` 为假时报错；等价于"本机什么都没装" |
| `update/version.json` | 每模块 `version`/`pretty_version`/**`renpy_version`** | `rpu_update` 末段 [SDK:renpy/common/00updater.rpy:462] | `get_alternate_base` [SDK:renpy/bootstrap.py:102]、`UpdateVersion` 的缓存判定 | 无此文件 ⇒ 引擎认为"没用过下载基目录"，直接用 `basedir` |

`rpu_update()` 的**顺序本身是防御设计**（读态 → 取 file list → 构造 Update → `init()` → 确认 → **先删 `version.json`** → `update()` → 写新态 → 再写回 `version.json`）：
中途崩掉时 `version.json` 处于"不存在"状态，`get_alternate_base` 就不会把人切进半成品目录。⚠️（顺序读自源码，未做崩溃实测）

写权限探测用真实写文件而非 `os.access`：`test_write()` 往 `update/test.txt` 写 [SDK:renpy/common/00updater.rpy:767]，
失败文案分两条（"不能写更新目录" / "不能写更新日志"）——**与 `engine--运行期可写目录只有存档目录那一族` 卡同一口径：可写性要用写-读-删三步探，不要信 `access`**。

## 二、file list 的校验口径：分段 sha256，不是整文件校验和

- `Segment`＝`(hash, size, compressed)` 三元组，相等判据是这三项 [SDK:renpy/update/common.py:63]。
- 分段上限 **2 MiB**：`segment_size = min(size, 2 * 1024 * 1024)` [SDK:renpy/update/common.py:171]；
  块文件（blockfile）单文件上限 **50 MiB**：`max_rpu_size=50 * 1024 * 1024` [SDK:renpy/update/generate.py:39]。
- 压缩判定：zlib（级别 3），且**收益不足 5% 就丢掉压缩**：`if len(cdata) < len(data) * 0.95` [SDK:renpy/update/generate.py:130]；
  两个常量 `COMPRESS_NONE=0` / `COMPRESS_ZLIB=1` [SDK:renpy/update/common.py:59]–[SDK:renpy/update/common.py:60]（读取侧解压 [SDK:renpy/update/update.py:539]–[SDK:renpy/update/update.py:540]）。
- **RPA 归档是"按归档内文件切段"的**：`scan_rpa` 自己解 RPA-3.0 头（读 40 字节、`offset=int(l[8:24],16)`、`key=int(l[25:33],16)`、条目 `name^key`/`offset^key` 排序后逐文件分段）[SDK:renpy/update/common.py:181]。
  ⇒ 机制结论：改 `.rpa` 里一张图，增量只搬那一个文件段，**整个归档不会被重传**（这是选"归档 vs 散文件"时的分发成本判据）。
- 三分法在 `remove_identical_files()`：`f.segments != old_by_name[f.name].segments` ⇒ 同名文件被归为 changed，否则 same；本地没有的归 new [SDK:renpy/update/update.py:343]。
  **不看 mtime、不看整文件校验和、不看大小单指标**（大小只进段表）。
- mtime 的唯一用途：`create_plan()` 登记"块文件"和"本地旧文件"两个来源时对同名项按 mtime 排序、**新者覆盖** [SDK:renpy/update/update.py:373]。
  缺段直接抛：`Segment %s was not found in index.` ⇒ 段表与本地文件集一旦不同源就整体失败，不做部分修补。

## 三、下载通道：HTTP Range、一次最多 10 段

- 请求头 `Range: bytes=…`，**每请求最多取前 10 个 range**：`ranges[:10]` [SDK:renpy/update/download.py:129]；段多时分多轮。
- 必带 `Accept-Encoding: identity` [SDK:renpy/update/download.py:130]、[SDK:renpy/update/download.py:210]——
  **原因机制层**：响应若被 gzip，`Content-Range` 的字节偏移就对不上本地写入位置了。这是自建 CDN/反代配置更新源时的硬约束。
- 逐段落盘：`write_range()` 用正则 `bytes (\d+)-(\d+)/(\d+)` 解析 `Content-Range`，写完 `f.truncate(total)` [SDK:renpy/update/download.py:56]、[SDK:renpy/update/download.py:63]
  ⇒ **截断保证**：文件比预期长时以服务端声明的 total 为准剪掉尾字节，不留脏尾。
- 状态码分诊：`206` 才走 byteranges（`multipart/byteranges` 再分边界）[SDK:renpy/update/download.py:151]；非 206 静默回退整文件下载 [SDK:renpy/update/download.py:209]
  ⇒ 判据：**服务器不支持 Range 时不会报错，只会退化成全量重传**（"补丁失败"与"补丁特别慢"是两件事，取证时要分开）。
- 流式读块固定 `128 * 1024` [SDK:renpy/update/download.py:139]；整文件路径带 `timeout=10` 与 `proxies=renpy.exports.proxies` [SDK:renpy/update/download.py:210]
  ⇒ 代理口径与游戏内 `renpy.fetch` 统一（企业网/代理环境下的分发行为可预测）。
- 官方对服务器唯一硬要求就是 range：`your server must support HTTP range queries` [DOC:updater.html]。
- 更新文件三件套（服务器侧布局）：`updates.json` / `updates.ecdsa` / `rpu/`（`.rpu` 必须在 `rpu/` 里且与之同级）[DOC:updater.html]、[DOC:downloader.html]。

## 四、失败、半成品与 deferred 的完整处理链

1. **写盘目标是 `<name>.new.rpu` 影子文件**：`write_destination()` 先 `filename + ".new.rpu"`；
   若已存在则以 `"r+b"` 打开并 `seek(offset)` 定位写，**不截断** [SDK:renpy/update/update.py:459]–[SDK:renpy/update/update.py:472]
   ⇒ 残留尾字节靠 §二 的段级哈希校验与 §四-4 的 `.old.rpu` 复用共同兜住。
   （旁注：467 行 `open(os.path.join(self.targetdir, filename))` 里 filename 已是绝对路径，
   靠 `os.path.join` "第二参为绝对路径则丢弃第一参"的语义侥幸正确 ⚠️）
2. **段校验失败即中止**：`if hash != p.hash: self.log("Hash mismatch on …"); raise UpdateError(...)` [SDK:renpy/update/update.py:544]–[SDK:renpy/update/update.py:548]
   ⇒ 抛错时**已经写进去的段不会回滚**；下一轮从 §四-3 的"半成品复用"恢复。
3. **半成品被当资产**：`find_incomplete_files()` 扫描目标目录里 `*.new.rpu`，改名 `*.old.rpu` 并登记为可复用旧数据 [SDK:renpy/update/update.py:257]。
4. **源文件删除是保守的**：块文件用完立刻删；本地旧文件只有 `aggressive_removal=True` 才在计划期删，否则留到最后 `remove_old_files()` [SDK:renpy/update/update.py:552]–[SDK:renpy/update/update.py:558]、[SDK:renpy/update/update.py:605]。
   `self.removals = old - new` 在计划期就算好 [SDK:renpy/update/update.py:452]。
5. **收尾四连**：`create_empty_new_files()`（无段的空文件也要造 `.new.rpu`，否则改名会漏 [SDK:renpy/update/update.py:584]）
   → `rename_new_files()`（存在 `.new.rpu` 才改名 [SDK:renpy/update/update.py:595]）
   → `remove_old_files()`（目录按逆序 `os.rmdir`，失败**静默 pass** [SDK:renpy/update/update.py:616]–[SDK:renpy/update/update.py:621]）
   → `set_xbit()`（`0o755`，失败抛 `UpdateError` [SDK:renpy/update/update.py:623]–[SDK:renpy/update/update.py:633]）。
   ⇒ **"更新成功但 Linux 启动不了"的机制位就在最后这一步**：xbit 是名字数组（`current.json`）驱动的，不靠 zip 权限位；
   而官方同时警告 zip 在 Windows 解包再打包会破坏权限 [DOC:build.html] —— 两条口径要一起看。
6. **删不掉的交给 deferred**：`defer_rename()` [SDK:renpy/update/deferred.py:192] / `defer_delete()` [SDK:renpy/update/deferred.py:201] 写 `update/deferred.txt`
   （两命令 `R` 重命名、`D` 删除，见 `process_deferred_line()` [SDK:renpy/update/deferred.py:90]）；
   删除动作实际是把文件移进 `update/deleted/`（`process_deleted()` [SDK:renpy/update/deferred.py:176]）；
   `process_deferred()` 开头 **`time.sleep(3)`** 给上一个进程松手时间 [SDK:renpy/update/deferred.py:139]，失败重试带延迟 `time.sleep(delay)` [SDK:renpy/update/deferred.py:87]，
   日志写 `update/log.txt`，收尾把 `deferred.txt` 改名 `.old`；`init()` 返回"是否发生变更" [SDK:renpy/update/deferred.py:210]。
   ⇒ 可复用判据：**任何"运行期替换自己"的工具都需要这一层（改名入队 + 下启动先消化 + 留日志）**；
   Windows 允许删除打开中的 exe 的错觉来自这里，别指望当场删。
7. **CLI 直跑是半成品**：`update.py` 的 `main()` 扫本地、取 `<url>/game.files.rpu`、构造 `Update(...)` 后**就结束了**，没调 `init()`/`update()` [SDK:renpy/update/update.py:636]–[SDK:renpy/update/update.py:649]
   ⇒ `python -m renpy.update <url> <dir>` 形态不会打补丁（真正驱动是 §五 的 rpy 层）。文件头注释还写着 `Constants from 00updater.py`（实际在 `.rpy`）[SDK:renpy/update/update.py:36]。
8. ⚠️ **8.5.3 的一处可疑调用，8.6.2 已随 zsync 链路移除**：8.5.3 的 `00updater.rpy` `unpack()` zsync 收尾段调用了 `renpy.update.deferred.defer_unlink(i)`，
   但 `renpy/update/deferred.py` 全文**没有 `defer_unlink` 定义**（当时四通道复核：`deferred.py` 只有 `delete/process_deferred_line/process_deferred/process_deleted/defer_rename/defer_delete/init`，
   全 SDK grep `defer_unlink` 只命中那两处调用）⇒ 该分支一旦走到就 `AttributeError`；影响面仅限已标过时的 zsync [DOC:updater.html]，默认 `build.update_formats=["rpu"]` [DOC:build.html] 的正常 rpu 链路碰不到。
   8.6.2 复核：`00updater.rpy` 已无 `unpack()`/zsync 分支，现行 `renpy/` 源码 grep `defer_unlink` **0 命中**（旧调用随 zsync 一并移除）[SDK:renpy/common/00updater.rpy]、[SDK:renpy/update/deferred.py]。⚠️（源码静态读数，未实机触发）

## 五、Python 层与 rpy 层的分工（谁在什么时机做什么）

| 层 | 文件 | 职责 | 关键入口 |
|---|---|---|---|
| 传输/落盘算法 | `renpy/update/update.py` | 段表比对 → 计划 → 下载 → 影子写 → 收尾 | `Update(url, newlists, targetdir, oldlists, …)` [SDK:renpy/update/update.py:77]，`init()` [:155]、`update()` [:182] |
| 段表/哈希/编解码 | `renpy/update/common.py` | `FileList`/`File`/`Segment`、RPA 扫描、zlib(json) 编解码 | `FileList` [SDK:renpy/update/common.py:252] |
| 断点队列 | `renpy/update/deferred.py` | 跨启动改名/删除 | `init()` [SDK:renpy/update/deferred.py:210] |
| Range 下载 | `renpy/update/download.py` | byteranges 合成与回退 | `download(url, ranges, filename, progress)` |
| 服务端产物生成 | `renpy/update/generate.py` | 块文件/段表生成 | `BlockGenerator` [SDK:renpy/update/generate.py:34] |
| **策略/验签/UI** | `renpy/common/00updater.rpy` | 状态文件、签名校验、模块选择、屏幕、重启 | 见下 |
| SDK 自更新与组件安装 | `launcher/game/updater.rpy` | 渠道、DLC、模拟开关 | `check_dlc`/`add_dlc` [SDK:launcher/game/updater.rpy:34]–[SDK:launcher/game/updater.rpy:58] |
| 打包期产出 updates | `launcher/game/distribute.rpy` | 生成 `updates.json` 并签 | `finish_updates` 段 [SDK:launcher/game/distribute.rpy:1685]–[SDK:launcher/game/distribute.rpy:1749] |

rpy 层要点（全部一手回读）：
- 入参面 `Update.__init__(url, base=None, force=False, public_key=None, simulate=None, add=[], restart=True, check_only=False, confirm=True, patch=True, prefer_rpu=True, size_only=False, allow_empty=False, done_pause=True, allow_cancel=True)` [SDK:renpy/common/00updater.rpy:146]
  ⚠️ 两处可疑：`add=[]` 可变默认参；**`allow_cancel=True` 入参被体内 `self.allow_cancel = False` 无条件覆盖** [SDK:renpy/common/00updater.rpy:212] ⇒ 传参无效。
- 状态机四态常量 `PREPARING/DOWNLOADING/UNPACKING/FINISHING` 在 Python 层定义 [SDK:renpy/update/update.py:37]，rpy 层用 `rpu_progress()` 转成 UI 文案 [SDK:renpy/common/00updater.rpy:447]。
- `check_updates()` [SDK:renpy/common/00updater.rpy:781]：取 `updates.json` → 验签 → **`monkeypatch` 字段被 `exec`**（真点位 [:874]；另有测试钩子 `RENPY_TEST_MONKEYPATCH` 也 `exec` [:870]–[:872]）；
  `RENPY_TEST_MONKEYPATCH` 指向的本地文件内容同样被 `exec` [SDK:renpy/common/00updater.rpy:870]–[SDK:renpy/common/00updater.rpy:874]
  ⇒ 安全判据：更新服务端等于**远程代码执行入口**，签名不是可选项；`monkeypatch` 是引擎自己留的后门通道，审计发行物时必查此字段。
- `fetch_files_rpu()` [SDK:renpy/common/00updater.rpy:408]：取 file list 后 `hashlib.sha256(resp.content).hexdigest() != updates[module]["rpu_digest"]` ⇒ `File list digest does not match.` [SDK:renpy/common/00updater.rpy:423]
  ⇒ **段表本身另有一层摘要**（防止签名过的 json 与实际 file list 不配对）。
- `check_versions()` [SDK:renpy/common/00updater.rpy:890]：先处理 `add`（DLC），再对 current_state ∩ updates 做版本等值判定。
- 通道选择（8.6.2）：`add_dlc_state()` 只认 RPU——`has_rpu = "rpu_url" in self.updates[name]`，非 rpu 直接 `raise UpdateError("The update source does not support RPU updates.")`；旧 8.5.3 的 zsync 通道与 `RPU_UPDATE` 环境变量已随运行时 zsync 整体移除（launcher 构建工具仍保留旧 zsync 构建格式），`prefer_rpu` 入参仍保留但文档自标 "No longer used, but kept for backwards compatibility" [SDK:renpy/common/00updater.rpy:876]–[SDK:renpy/common/00updater.rpy:888]、[SDK:renpy/common/00updater.rpy:1081-1082]。
- 可行性闸门：`can_update()` ⇒ `not renpy.mobile` 之外还要求 rsa 可用且能取到已装包 [SDK:renpy/common/00updater.rpy:1007]；文档口径"更新目录被删了就完全不可能" [DOC:updater.html]。
- 频率闸：`UpdateVersion(url, check_interval=3600*6, simulate=None, **kwargs)`——**每 URL 每会话最多联系一次**，且不短于 6 小时；未联系时返回上次缓存值 [SDK:renpy/common/00updater.rpy:1149]，与 [DOC:updater.html] 一致。
- 游戏内命令入口 `update_command()` [SDK:renpy/common/00updater.rpy:1191]；下载型 API `start_game_download(url, **kwargs)` [SDK:renpy/common/00updater.rpy:1240] / `continue_game_download(screen="downloader")` [SDK:renpy/common/00updater.rpy:1270]。
- UI 是两个 screen：`screen updater(u)` 与 `screen downloader(u)`（进度条读 `u.progress`）[DOC:updater.html]。

## 六、"补丁装没装"的判定：把两张卡拼成完整口径

| 问题 | 判据 | 归属 |
|---|---|---|
| 玩家本地有没有这包内容（**文件视角**） | 有没有"只有补丁里才有的文件"参与编译；`renpy.loadable(探针文件)`；init 三档建位；`build.archive`+`build.classify` 出独立封包 | `techniques/save--内容补丁装没装用文件是否参与编译表达-init三档建位覆盖对账-build-archive-classify出独立封包.md` |
| 更新器**认不认**这套装过（**状态视角**） | `update/current.json` 有无该模块条目（`load_state` [:750]）、`get_installed_packages()` 返回的 DLC 包名列表 [SDK:renpy/common/00updater.rpy:987]、`updater.get_installed_state()` [SDK:renpy/common/00updater.rpy:957] | 本卡 |
| 装了之后**引擎会不会真用它** | `get_alternate_base(basedir, always=False)`：`update/version.json` 不存在 ⇒ 回 `basedir`；存在则逐模块比 `renpy_version` 前三段与 `renpy.version_only`，**不等就回 `basedir`** [SDK:renpy/bootstrap.py:102]–[SDK:renpy/bootstrap.py:168]（android→`$ANDROID_PRIVATE/base`，iOS→Application Support，桌面→`<basedir>/base`） | 本卡 |
| 首发安装怎么触发传输 | `add_dlc_state()` 把新模块的 `version` **写成 0** [SDK:renpy/common/00updater.rpy:887] ⇒ 下一轮等值判定必然不等 ⇒ 进入 modules 被真正下载 | 本卡 |

⇒ **给本仓的选型判据（那张卡 §升级条件 邀请的"分发侧选型"就是本节）**：
- 只用 `renpy.loadable()` 判存在会被**空 `.rpa`/占位归档**骗过；状态侧口径（`current.json` / `get_installed_packages()`）才是更新器自己的账本。
- 反向陷阱：状态账本只认 `version` 等值，**手工替换文件不会更新账本** ⇒ 手改内容的补丁在更新器眼里"已装且版本相同"，永远不会被修。要可修就必须走 `add`/DLC 路线或带 `force`。
- 手工挂载（§见另一张卡）与官方 DLC 路线的差别正落在这三个判据上。

## 七、环境变量：逐个给出处，并订正派工前提

| 真名 | 出处 | 作用 |
|---|---|---|
| `RENPY_FORCE_UPDATE` | [SDK:renpy/common/00updater.rpy:162] | 构造期把 `force` 顶成 True ⇒ 版本相同也重打一遍（修复型更新） |
| ~~`RPU_UPDATE`~~ | —（8.6.2 已移除） | 仅 8.5.3 的 `add_dlc_state` 用它强制优先 rpu；8.6.2 运行时已无 zsync 通道（launcher 构建端仍保留旧格式，[DOC:incompatible.html] 称 8.7 才移除创建能力），现行 `renpy/` 源码大小写敏感 0 命中（大小写不敏感 2 处为 `rpu_update()` 方法名 [SDK:renpy/common/00updater.rpy:371,462]） |
| `RENPY_TEST_MONKEYPATCH` | [SDK:renpy/common/00updater.rpy:870] | 指向本地文件，内容被 `exec`（**测试用 RCE 口**） |
| `RENPY_UPDATE_SIMULATE` | [SDK:launcher/game/updater.rpy:26] | launcher 自更新 UI 试装：`None`/`"available"`/`"not-available"`/`"error"`；源码注释原文要求 **release 必须为 None** |
| `RENPY_CHANNELS_URL` | [SDK:launcher/game/updater.rpy:30] | 覆盖 SDK 渠道清单（默认官方 channels.json） |
| `RENPY_SIMULATE_DOWNLOAD` | [SDK:renpy/webloader.py:110]、[SDK:renpy/loader.py:423]、[SDK:renpy/loader.py:618]、[SDK:renpy/loader.py:734] | **桌面复现 web 分阶下载的钥匙**（见 §八） |
| `RENPY_SEARCHPATH` | [SDK:renpy.py:266]、[SDK:renpy.py:267]（`split("::")`） | 装载通道，非更新器变量；详见 `mod-loading-and-multilang-layout.md` |
| ~~`RENPY_UPDATE_STRINGS` / `RENPY_UPDATE_TRANSLATIONS`~~ | 翻译家族（字符串表回写） | **不属更新器**；派工单把它们当"RENPY_UPDATE_* 更新家族"的前提不成立 |

`simulate` 的官方语义（更新 GUI 而不真装）见 [DOC:updater.html]：`updater.update(..., simulate=…)`，与 `UpdateVersion(..., simulate=…)` 关键字透传一致。

## 八、`progressive_download.txt`：真实字段、硬白名单与生效条件

**打包期**（`launcher/game/web.rpy`，`class ProgressiveFilter` [SDK:launcher/game/web.rpy:40]）：

- 生效门：`if variant != 'web' or format != 'zip': return True` [SDK:launcher/game/web.rpy:55]
  ⇒ 只在 web zip 分类阶段起作用；**桌面包完全不受此文件影响**。源码作者在同一行留了 `# useless?` 自注 ⚠️。
- 文件缺失会**被自动创建**（写默认规则到项目根）[SDK:launcher/game/web.rpy:184]–[SDK:launcher/game/web.rpy:197]
  ⇒ **CI 判据**：`web_build` 会改工作树。要么把它纳入版本控制，要么在流水线里容忍脏文件；不要以为它是只读构建。
- 行语法：`line.rstrip("\r\n").split(' ', 3-1)` ⇒ 恰好三字段 `+/- type pattern` [SDK:launcher/game/web.rpy:208]
  - `split(' ', 2)` 意味着**第三个空格之后的内容全部并入 pattern**：多写一列不报错，只是永远匹配不上（静默错配 ⚠️）。
  - 用 Tab 分隔 ⇒ 解包数量不对，`RuntimeError: Missing element at progressive_download.txt:<行号>`（**这条会报错，且带行号**）。
  - 规则字符只认 `+`/`-`，`{'-':False,'+':True}` [SDK:launcher/game/web.rpy:213]；type 只认 `image|music|voice`，越界 `Invalid type` [SDK:launcher/game/web.rpy:217]；`#` 开头与空行跳过。
  ⇒ 结论：**字段名是"sign / type / pattern"三列，没有第四个字段，也没有优先级字段**——优先级就是行序，**首个匹配生效**（`filters_match` 顺序遍历、命中即 return）[SDK:launcher/game/web.rpy:222]–[SDK:launcher/game/web.rpy:229]。
- pattern 匹配复用 `distribute.match` ⇒ 与 `build.classify` 同一 glob 引擎（`**` 跨目录语义）[SDK:launcher/game/web.rpy:227]。
  官方直接指路 build 的归类文档 [DOC:web.html]、[DOC:build.html]。
- **扩展名是硬白名单，先于规则**（注释原文"Assumes prior filtering based on hard-coded list of file extensions" [SDK:launcher/game/web.rpy:181]）：
  - image：`.jpg .jpeg .png .webp .avif .svg` [SDK:launcher/game/web.rpy:62]
  - music：`.wav .mp2 .mp3 .ogg .opus` [SDK:launcher/game/web.rpy:69]（注释明确 **SFX 不做占位**——短非循环音效走不到这条路）
  - voice：同上五音频扩展 [SDK:launcher/game/web.rpy:75]
  - video：`.ogv .webm .mp4 .mkv .avi` ⇒ **无条件远程**，与本文件无关 [SDK:launcher/game/web.rpy:81]
  ⇒ 判据：想瘦身的素材若不在白名单扩展名里（例如 `.webm` 当图片、`.m4a` 当音乐），规则写得再对也留在包内；**先看扩展名再看规则**。
- 产物两份：
  1. `game/renpyweb_remote_files.txt`——**两行一组**（第 1 行是去掉 `game/` 前缀的路径，第 2 行是 `type 尺寸` 或 `type -`）[SDK:launcher/game/web.rpy:107]–[SDK:launcher/game/web.rpy:120]
     图片条目在这里回填真实宽高 `image w,h`，音乐/语音写 `music -` / `voice -`，视频写 `video -`。
  2. `_placeholders/<去 game/ 前缀路径>` 打进 zip [SDK:launcher/game/web.rpy:108-110]，内容由 1/32 缩略图生成：先 `pixellate(surface, …, 32, 32, 32, 32)` 再 `transform_scale(w/32, h/32)`，**宽高不都大于 32 时不缩**（防 0 宽）[SDK:launcher/game/web.rpy:155]–[SDK:launcher/game/web.rpy:174]。
     ⇒ 机制结论：占位图**不是模糊，是马赛克**（作者注释"for better graphic results"），且尺寸固定 1/32，播放期再放大。

**运行期**（`renpy/loader.py` + `renpy/webloader.py`）：

- 远程清单与取文件回调**只在 `renpy.emscripten or os.environ.get("RENPY_SIMULATE_DOWNLOAD", False)` 时注册**
  [SDK:renpy/loader.py:423]（在 `scandirfiles_from_remote_file` [SDK:renpy/loader.py:397] 内）、[SDK:renpy/loader.py:618]（在 `load_from_remote_file` [SDK:renpy/loader.py:607] 内）、反向判点 [SDK:renpy/loader.py:734]
  ⇒ **桌面验证配方**（源码注释里官方自己写的）：解包 web 的 `game.zip` 到临时目录，再以 `RENPY_SIMULATE_DOWNLOAD=1` 启动本地 HTTP 服务下的这份包 [SDK:renpy/webloader.py:110]–[SDK:renpy/webloader.py:112]。⚠️ 本并行期未跑（引擎禁令），仅配方收录。
- 缺件即抛 `DownloadNeeded(relpath, rtype, size)` [SDK:renpy/webloader.py:156]，由 `enqueue()` 入队 [SDK:renpy/webloader.py:178]：
  去重后再限制 **voice 并发上限＝`renpy.config.predict_statements`** [SDK:renpy/webloader.py:197]
  ⇒ 配音密集的项目把这条当性能旋钮，不要另建并发池。
- 全局状态只有两个容器：`queue` [SDK:renpy/webloader.py:39] 与 `to_unlink` [SDK:renpy/webloader.py:42]，互斥用 `RLock` [SDK:renpy/webloader.py:45]。
  过期回收 TTL 分型（image 10s / voice 120s / music 依 `config.web_unload_music`，全局上限 60s ⚠️ 行号未复核，本轮只复读到 `extend()` 在非 emscripten 直接 return）。
- 消费侧表现：图片换占位（`renpy/display/im.py` 占位分支）、音频 `AudioNotReady`（`renpy/audio/audio.py`），下载完成由 `process_downloaded_resources()` 触发重载 [SDK:renpy/webloader.py:204]。
  官方对三类型的用户可见行为描述：image→打码图后替换、music/voice→先静音后播 [DOC:web.html]。

**首包瘦身的另一条腿（移动端，非 web）** [DOC:downloader.html]：

- 主游戏只出"游戏内容更新"：`define build.game_only_update = True` ⇒ launcher 出现 "Game-Only Update for Mobile" 选项；
  引擎侧对应内置包 `package("gameonly", "null", "all", "Game-Only Update for Mobile", hidden=True)` [SDK:renpy/common/00build.rpy:422]
  —— **`null` 格式＝只产更新、不产主包**（`build.package` 的 format 文档还写明"空字符串不建任何格式，这是 dlc 得以实现的方式" [DOC:build.html]）。
- 下载器游戏是**另一个 Ren'Py 工程**：<100MB、`define config.save = False`（否则它的存档会污染主游戏）、`splashscreen` 里
  `updater.start_game_download(URL)` → 交互提示 → `updater.continue_game_download()`，`downloader.download_total` 可换算 MB 给用户看 [DOC:downloader.html]、[SDK:renpy/common/00updater.rpy:1240]。
- 两个包**必须同引擎版本**，否则下载器会先去更新主游戏 [DOC:downloader.html] ⇒ 与 §六 的 `renpy_version` 门是同一件事的两面。
- 信任链做法：把主游戏构建产出的 `public_key.pem` 复制进下载器游戏的 base 目录 [DOC:downloader.html]（对应 `find_update_pem()` 的搜索序，见 §十）。

## 九、`renpy.fetch` 的机制边界（它不是分阶下载的替代）

- 签名：`fetch(url, method=None, data=None, json=None, content_type=None, timeout=5, result="bytes", params=None, headers={})` [SDK:renpy/exports/fetchexports.py:330]
  ⚠️ `headers={}` 是可变默认参（源码原样）；`timeout=5` 默认值偏短，取证/拉大文件时要显式改。
- 两条实现分叉：非 emscripten 走 `fetch_requests()` → 起线程 `threading.Thread(target=make_request)` [SDK:renpy/exports/fetchexports.py:240]、主线程 `while resp[0] is None` 轮询并 `fetch_pause()` [SDK:renpy/exports/fetchexports.py:245]；
  emscripten 走 `fetch_emscripten()`：把请求写成临时文件 `/req-<time>.data` 再取回并 `os.unlink` [SDK:renpy/exports/fetchexports.py:265]、[SDK:renpy/exports/fetchexports.py:317]。
- `fetch_pause()` 决定"会不会卡界面"：init 期直接返回；交互中 pump 事件+音频；否则 `renpy.exports.pause(0)` [SDK:renpy/exports/fetchexports.py:66]
  ⇒ 与官方 docstring 一致：交互外会靠 pause 保持不锁死，**交互内（如在 Action 里）会阻塞显示但音频继续** [DOC:web.html]（fetch 语义在同族文档；行号口径见源码 237-245）。
- 错误对象 `FetchError` 的 `status_code` 用 `re.search` 从异常文本里**抓第一个三位数** [SDK:renpy/exports/fetchexports.py:61]（类定义 [:47]）
  ⇒ 坑：URL/消息里出现任意三位数字（端口、耗时、字节数）就可能误判。写门禁时**不要只信 `status_code`**，要看是否 `FetchError` 本身。
- 与分发域的关系裁决：`renpy.fetch` 属"运行期自取数据"通道（配置、远端清单、统计），**素材自动分阶加载走的是 §八 那条 remote_files 清单**，两者常被混为一谈；
  判据：素材要走占位/预测/回收生命周期就只有 §八 这条路；一次性小数据用 fetch 更直白，但 web 端受 CORS 限制。

## 十、发行侧：内置包表、签名密钥与 xbit

内置包定义（`renpy/common/00build.rpy`，一手回读 [SDK:renpy/common/00build.rpy:422]–[SDK:renpy/common/00build.rpy:433]）：

| 包名 | format | file_lists | 标志 |
|---|---|---|---|
| `gameonly` | `null` | all | hidden（移动"只更内容"） |
| `pc` | zip | windows linux renpy all | |
| `linux` | tar.bz2 | linux linux_arm renpy all | |
| `mac` | app-zip app-dmg | mac renpy all | |
| `win` | zip | windows renpy all | |
| `market` | bare-zip | windows linux mac renpy all | |
| `steam` | zip | windows linux mac renpy all | hidden |
| `android` / `ios` | directory | android/ios all | hidden, **update=False, dlc=True** |
| `web` | zip | web renpy all | hidden, **update=False, dlc=True** |

⇒ 三条直接判据：
1. **`dlc=True` 才是官方"内容补丁包"通道**（zip/tar.bz2 会以"standalone DLC 模式"产出、不带 update 目录 [DOC:build.html]）；
2. 三个隐藏包 `android/ios/web` 全都是 `update=False` ⇒ **引擎自己就是靠"关掉更新、当 DLC 装"来发组件的**（SDK 侧对应 `add_dlc("web")` [SDK:launcher/game/web.rpy:601]）；
3. `pc/market/win/mac/linux` 都有 zip/tar.bz2 对应物 ⇒ 任何 itch 通道映射表都能一比一落回包名（`build.itch_channels` 默认映射见 [DOC:build.html]）。

其它：
- 更新格式开关 `build.update_formats = ["rpu"]`，要兼容旧 zsync 才加 `"zsync"` [DOC:build.html]；`updater.html` 直接称 zsync 为 obsolete [DOC:updater.html]。
- `updates.json` 每 variant 字段：`version` / `pretty_version` / `renpy_version` +（`rpu_url`+`rpu_digest`）或（`zsync_url`/`sums_url`/`sums_size`/`json_url`）；
  ECDSA 签名对**规范化后的 update_data** 产出 `updates.ecdsa` [SDK:launcher/game/distribute.rpy:1685]–[SDK:launcher/game/distribute.rpy:1749]。
- 密钥搜索序（签名侧）：`find_update_pem()` 一条 `if` 分两路——renpy 自身构建取 `<config.renpy_base>/update.pem`，普通项目取 `<project>/update.pem` [SDK:launcher/game/distribute.rpy:1751]–[SDK:launcher/game/distribute.rpy:1755]；
  公钥随发行物走 `shutil.copy(temp_filename("key.pem"), <destination>/public_key.pem)` [SDK:launcher/game/distribute.rpy:1627]。
  验签侧按三级回退取公钥：`<updatedir>/key.pem` [SDK:renpy/common/00updater.rpy:800] → 不存在则 `<basedir>/public_key.pem` [:804]（**下载器游戏的就是走这一级**，与 §八 [DOC:downloader.html] 的"把 public_key.pem 放进 base"互证）→ 仍不存在则 `<basedir>/update/key.pem` [:809]（守卫 [:808]）；命中任一即把 `require_verified` 置真 [SDK:renpy/common/00updater.rpy:812]。
  `update.pem` 由打包期缺失时**自动生成**并弹提示要求备份 [SDK:launcher/game/distribute_gui.rpy:273]–[SDK:launcher/game/distribute_gui.rpy:278]，且被列进构建排除表 `(update.pem, None)` [SDK:renpy/common/00build.rpy:162]。
  ⚠️ `update.pem` 属私钥：任何仓与台账都不得出现其内容或具体路径值，本卡只写变量名与搜索序。
- xbit 口径：`xbit_patterns` 只列 `**.sh`、`lib/py*-linux-*/*`、`lib/py*-mac-*/*` [SDK:renpy/common/00build.rpy:312]（+`build.add_xbit` 追加 [:329]）⇒ 与 `current.json` 的 xbit 名字数组、`set_xbit()` 三处同一口径。
- Mac app 包**更新器不可用**、zip/tar.bz2 的权限位不得在 Windows 上解包重打包 [DOC:build.html]。

## 十一、相关度裁决：放弃项与判据（不为凑答案硬写）

| 对象 | 裁决 | 判据 |
|---|---|---|
| `distributor.html` | **放弃** | 正文只有两段（6.12.0：display 二进制模块放 `_renpy.so` 同目录即自动加载；6.11.0：Py2.6/OpenGL/glew/argparse 依赖清单），是**给发行商打包 SDK 的备忘**，与"发布/分发/更新机制"无关；页名易误认，本轮已全文核读 [DOC:distributor.html] |
| `android-packaging.html` | **放弃（存根）** | 全文一句话："本页信息已移至 android.html#android-building" [DOC:android-packaging.html] |
| `raspi.html` | **放弃** | 三条硬前置：需 **ARM Linux SDK** 单独下载、需 `raspi-config` 改显存切分（建议 256MB）、官方建议**不要用 launcher** [DOC:raspi.html]。本仓无 ARM 目标、无实机，且取证只需读源码 → 结论不可迁移 |
| `chromeos.html` | **放弃主体，留一条读数** | 两条路各自归并到已有域（Android 打包 / 在 Chromebook Linux 里装 SDK），无新机制 [DOC:chromeos.html]。副产品：官方给的 ARM 归档命名 `renpy-<ver>-sdkarm.tar.bz2` 与桌面 `renpy-<ver>.tar.bz2`——**取引擎事实源时按这两个形状核对本地 SDK 是哪一种** |
| `iap.html` | **放弃** | 官方框架只支持 `amazon`/`play`/`ios` 三店的 unlock 型购买，consumable 仅 iOS，另需商店密钥与真机环境 [DOC:iap.html]。本仓是 desktop/web 向取证仓；且它与 `can_update()` 的 `not renpy.mobile` 是同一移动族的另一端，本批只取 desktop/web 侧 |
| 任务点名的 `config.always_recompile` | **查无** | 见 §十二 |
| 任务点名的 `--mod` | **查无** | 见 §十二 |

## 十二、负证据与查无清单（四通道 + 阳性对照）

| 被判"无"的名字 | 扫过的通道 | 结果 |
|---|---|---|
| `config.always_recompile` | ① `<RenPySDK>\renpy/**/*.py` ② `renpy/common` + `launcher` + `gui` 的 `*.rpy` ③ `<RenPySDK>\doc` 全 117 页（8.6.2 复核，同批阳性对照 `emoji_font` 5 页命中）④ `-i` 大小写不敏感并改扫 `always_recompile` 片段，各复核一次 | **四通道零命中** ⇒ 引擎无此配置项。近义真实现：`--compile` 全局旗标（强制重编 [SDK:renpy/arguments.py:127]）、`compile_commands={"compile","add_from","merge_strings"}` 自动置 compile [SDK:renpy/arguments.py:50] |
| `--mod` | 通读 `renpy/arguments.py` 全部 `add_argument`（[SDK:renpy/arguments.py:78]–[SDK:renpy/arguments.py:184]）+ 内置命令表 `pre_init()` [SDK:renpy/arguments.py:327] | **无此旗标**；内置命令只有 `run/lint/compile/rmpersistent/quit`。`distribute/web_build/update_old_game` 等是 **launcher 侧 `register_command` 注册的** [SDK:renpy/arguments.py:281] |
| 阳性对照（证明通道有灵敏度） | `RENPY_SEARCHPATH`、`--warp`、`--savedir`、`renpy.importer`、`add_python_directory`、`.rpe` | 六名在同一轮扫描中**全部命中**（`[SDK:renpy.py:267]`、`[SDK:renpy/arguments.py:159]`、`[SDK:renpy/arguments.py:105]`、`[SDK:renpy/importer.py:341]`）⇒ 上述零命中不是通道失效 |

- `.rpyc`/`.so`/`.dll` 二进制通道未用于证否（契约 §四.3）。
- 本卡所有"运行期行为"均为源码静态读数：并行期禁启引擎（契约 §三.1），**未做正向实测**。

## 十三、诚实边界（本卡没做到什么）

1. `deferred.txt` 的重试上限具体次数、`to_unlink` 各型 TTL 的**精确行号**本轮未复核（读数沿用上轮，标 ⚠️）。
2. RenPyWeb 本体（SDK `web/` 目录与 emscripten 侧 JS）**不可读**：本机未装 web 支持时 `WEB_PATH` 为 None [SDK:launcher/game/web.rpy:125]–[SDK:launcher/game/web.rpy:138]
   ⇒ `renpyweb_remote_files.txt` 与 `_placeholders/` 的 **JS 消费侧**未证，本卡只交付打包侧与 Python 运行期侧。
3. ksre 的 `fastlane/` 与 `flatpak/` 是**未初始化子模块**（工作树里是两个空目录，上游为其外部 forge 上的独立仓，地址见该仓 `.gitmodules`，本卡不转录）
   ⇒ 三平台发布链里 **flatpak / fastlane 两路不可考**，只有 AppImage + Woodpecker + macOS notarize 路径可静态取证（读落在 `mod-loading-and-multilang-layout.md` 与 workflow 卡）。
4. 全程未 `git`、未删任何文件、未改他人原始素材；ksre 为 MPL-2.0，本卡**只写机制读数与判据，不转录其代码**。
