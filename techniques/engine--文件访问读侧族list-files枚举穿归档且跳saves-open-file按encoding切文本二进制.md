# 文件访问读侧族：`renpy.list_files` 枚举穿归档且跳过 `saves/`、`open_file` 按 encoding 切文本/二进制、`image_size` 不吃缓存

> 官方 `file_python.html` 蒸出的**读侧**资产访问机制。与既有 `techniques/engine--运行期可写目录只有存档目录那一族…`（写侧：往哪落盘）互补——本卡只管**读自带资源**。`renpy.exists()` 穿不透归档、`renpy.loadable()` 穿归档判存在这两条**已被那张写侧卡（做法第6条/反例）与 `techniques/save--内容补丁装没装…` 卡（第7条）覆盖**，本卡**不复述**，只登记尚未被任何卡收走的 `list_files` / `open_file` / `image_size` / `fsencode·fsdecode` 与 `directory=`/`tl=`/`encoding=` 细节。
> 并行期未跑引擎（§三.1），行为类结论标 ⚠️；API 签名与实现体是源码级一手（✅）。

## 适用场景

- **审计/取证别人包里的资源**：要把 game 目录 + 各 `.rpa` 归档里的文件一次列全、判重名、核尺寸。
- 用引号全路径或 `image` 声明去 `open_file` 读一份自带文本（`.rpy`/`.json`/配置）时，纠结"拿到的是二进制还是文本"。
- 多语言项目里判"某文件是不是只在某个 tl 子目录里存在"。
- 不适用：**写**运行期产物（读那张写侧卡）；读远端下载内容（走 `fetch`/更新器层）；读玩家存档（那是 savedir 一族）。

## 做法

### ① `renpy.list_files(common=False)`——枚举自带资源的唯一正道（✅ 源码级）

`[SDK:renpy/exports/loaderexports.py:133]`：遍历 `renpy.loader.listdirfiles(common)`，**跳过 `saves/` 前缀**，`rv.sort()` 后返回，`/` 作目录分隔符。要点：

- 一次覆盖 **game 目录 + 全部 RPA 归档**（是"自带资源"的全集，不含外部下载）。
- **默认不含引擎 common 目录**，要连 `renpy/common` 一起列才传 `common=True`。
- 输出**已排序且确定**：6.99.13 起官方把 list_files 改成标准序（`[DOC:incompatible.html]`），专门治"images 目录里多个同名文件曾按机器随机挑一个"——⇒ 判重名/同名生效者时，**list_files 的序就是引擎的选取序**，与本仓 `duplicate-image-names.md` 同名清点、`renpy_assets.py scan` 必须用同一口径，否则台账与引擎对不上。
- 反例锚定：`saves/` 被硬跳过，**别指望 list_files 列出玩家存档**；也别用它判"能不能写"（它只反映自带只读资源）。

### ② `renpy.open_file(fn, encoding=None, directory=None)`——返回型由 encoding 决定（✅ 源码级）

`[SDK:renpy/exports/loaderexports.py:72]`：`renpy.loader.load(fn, directory=…)` → `io.BufferedReader` → 若 encoding 非空再包 `io.TextIOWrapper(errors="surrogateescape")`。要点：

- **只读**文件对象（官方定性），走标准搜索：game 目录 / RPA 归档 / Android asset。
- `encoding` 三态：给字符串＝文本模式按该编码；`False`＝显式二进制；`None`（默认）取 `config.open_file_encoding`，**多数情况下等价二进制**。⇒ 想 `read().decode()` 之外直接拿 `str`，必须显式传 `encoding="utf-8"`，别假设 `None` 就是文本。本仓 `00compat.rpy` 读 `script_version.txt` 正是显式 `open_file("script_version.txt","utf-8")`，可当范式。
- `directory` 非 None 时：game 目录里找不到，就把它**前置到文件名再搜一次**（一次回退，不是搜树）。
- `renpy.file(fn, encoding=None)` 只是 `open_file` 的**兼容别名**（`loaderexports.py:112`），新代码统一用 `open_file`。另有一个**未文档**的 `renpy.notl_file(fn)`（`loaderexports.py:123`，`tl=False` 不搜翻译前缀），⚠️ 未文档、勿当 API 抄。

### ③ `renpy.loadable(...)` 的 `directory=` / `tl=` 语义（补，不重复"穿归档"）

"能从磁盘**或归档内部**加载即为真"这条已被两卡登记，这里只补参数面（`[SDK:renpy/exports/loaderexports.py:33]`）：`tl=True`（默认）会把**当前语言的翻译子目录**一并纳入搜索——多语言包里判"这张图/这个文件是不是靠 tl 覆盖提供的"就靠它；`directory=` 同 open_file 的前置回退。⇒ 判"某资源在不在（含 tl 覆盖）"用 `loadable`，判"在哪个目录"用 `list_files`。

### ④ `renpy.image_size(im)` 与 `fsencode/fsdecode`

- `image_size`（`[SDK:renpy/exports/displayexports.py:755]`）：**从盘读+解压，不走 image cache，官方明写"可能很慢"**。⇒ 批量核图尺寸（审计/生成 assets_map）时放在离线批处理里跑，别塞进渲染热路径或每帧调。
- `fsencode(s, force=False)` / `fsdecode(s)`（`loaderexports.py:159/178`）：unicode↔文件系统编码互转。处理非 ASCII 资源名（本仓 scan 对非 ASCII 图像名报 WARN 的跨平台风险）时，与引擎交互路径前先对齐编码。

## 出处

- [DOC:file_python.html]（六函数官方签名）。
- ✅ 一手（本机 8.5.3 源码级）：`list_files` 跳 `saves/`+排序、`open_file` 的 `BufferedReader/TextIOWrapper` 分支与 `config.open_file_encoding`、`file` 为别名、`loadable(tl/directory)`、`notl_file` 未文档，均在 `[SDK:renpy/exports/loaderexports.py:33-155]` 读到实现体；`image_size` 无缓存 `[SDK:renpy/exports/displayexports.py:755]`。
- [DOC:incompatible.html]（6.99.13 起 list_files 改标准序，治同名随机）。
- 交叉指针：`techniques/engine--运行期可写目录…`（写侧，与本卡读侧互补；exists/loadable 穿归档以其为准）、`techniques/save--内容补丁装没装…`（第7条 loadable 判在）、`skills/renpy-assets/references/duplicate-image-names.md`（同名生效序须与 list_files 同口径）、`skills/renpy-assets/references/release.md`（发布前资源枚举用本卡）。

## 验证状态

- ✅ 一手（源码/文档）：以上四条 API 的签名、返回类型分支、`saves/` 跳过、排序确定性、`image_size` 不走缓存、`notl_file` 未文档——均源码读到。
- ⚠️ 存疑（未实机）：`open_file` 在"归档内大文件 + 指定 encoding"下的实际内存/句柄行为、`loadable(tl=)` 在多语言叠加时的命中优先级——本批未跑引擎。
- ❓ 未证实：`notl_file` 的稳定可用性（官方标 `:undocumented:`，可能随版本消失）。

## 反例

- **用 `os.path.exists`/文件系统判自带资源在不在**：归档里的、Android asset 里的一律看不见→判成"不存在"、功能静默不启用（这条与写侧卡同源，此处再钉一次：读走 `loadable`/`list_files`，别走 os）。
- **以为 `open_file(fn)` 默认返回文本**：`encoding=None` 多半给二进制 `BufferedReader`，直接当 `str` 用会拿到 bytes 或解码错。要文本就显式 `encoding=`。
- **在渲染热路径里调 `image_size`**：它绕过 image cache，逐张解压，帧率被拖。
- **拿 `list_files` 当可写判据或去列存档**：它只反映自带只读资源且硬跳过 `saves/`。
- **同名判据用另一套排序**：判"哪份同名件生效"若不用与 `list_files` 相同的确定序，会和引擎选取对不上（见 duplicate-image-names.md 那条"字母序 vs 后声明覆盖"方向之争）。
- 什么时候别用这张卡：写运行期产物（读写侧卡）；读远端/更新内容（走 fetch/updater 层）。

## 升级条件

- 沙盒串行实机：`open_file` 传 `encoding`/不传 两种返回型打印确认；`loadable(tl=)` 在 `tl/` 覆盖图与主图并存时的命中；`image_size` 走缓存与否的耗时对照。把 ⚠️ 升 ✅。
- 若 `renpy_assets.py scan` 的同名口径与本卡 `list_files` 确定序有偏差，回填技能脚本对齐并在此登记一次 diff。
- `notl_file` 若未来被文档化或移除，据以更新②的最后一条。
