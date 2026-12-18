# 无服务器发可选内容补丁：素材轨热挂载 + 脚本轨重启的双轨手法

## 适用场景

要把"可选内容"（成人向补丁、章节扩展、粉丝 mod 包）发给玩家，但**不满足官方 DLC/更新器的前提**时：

- 没有更新服务器（不想搭 `updates.json` + `updates.ecdsa` + `rpu/` + Range 支持，见 `workflow--取证renpy更新源的六问不启引擎也能判.md` 问 1/问 2）；
- 内容政策不允许上架（商店版与裸版必须同一份源码、两种发行物）；
- 玩家自己下载 zip 手工投放（离线、无网络校验）；
- 需要在**不重启**的前提下让新素材生效（否则体验断裂）。

不适用于：走官方 DLC 的路线（那套的安装态判定在 `docs/facts/updater-distribution-facts.md`【卡1】§六）；
也不适用于"在库 mod"（同仓同编译、只在菜单里注册的那种，见 `docs/facts/mod-loading-and-multilang-layout.md`【卡2】§3.2）。

## 做法

**双轨的根本原因**（一句话）：脚本在启动早期一次性编译，素材索引可以重建 ⇒
**素材可以热挂载，脚本只能靠重启**。任何把两者混在一个"mod 装载器"里的设计都会在某一半上失败。

七步，均可自写实现（本卡只给方法与判据，不复述别人的代码）：

1. **挂载目录选可写区，不选安装目录**。
   取 `config.savedir` 下造一个 `game/` 子目录作为补丁根（引擎侧可写性判定要用"写-读-删"三步探，别信 `os.access`，
   与【卡1】§一 同一口径）。判据：安装目录在 macOS 权限模型与 Windows Program Files 下常不可写；存档目录一定可写。
2. **投放物先归位再索引**。
   玩家常把 `.rpa` 直接丢进可写目录根 ⇒ 归位动作要用**同盘改名**（`os.replace`）而不是复制，失败静默不炸。
   判据：改名不复制 ⇒ 大补丁不产生双份占用；跨盘时改名会失败，此时要么回退复制要么明确报错。
3. **素材轨**：`config.searchpath.append(补丁目录)` → **仅当目录真非空**才重建索引三件套
   （清 loadable 缓存、清归档表、重跑 `renpy.loader.index_files()`）。
   引擎侧点位：`config.searchpath` 定义 [SDK:renpy/config.py:138]、消费 [SDK:renpy/loader.py:434]、
   归档扫描 [SDK:renpy/loader.py:456]、三个可访问容器 `archives` [SDK:renpy/loader.py:104] /
   `loadable_cache` [SDK:renpy/loader.py:311] / `index_files` [SDK:renpy/loader.py:235]。
   ⚠️ 判据：这三个名字**不是文档化 API**（8.5.3 的 113 页与 8.6.2 的 117 页均未列为推荐用法；8.6.2 读数：`index_files` py4/doc0、`loadable_cache` py9/doc0、`archives` py20/rpy22/doc21 但 doc 是 build 通用词），用了就要承担版本变动风险，必须整体包在 `try/except` 里并把失败写成"未装"而不是崩。
4. **脚本轨**：探到脚本类载荷（`.rpy/.rpyc/.rpym/.rpymc/_ren.py`，**或归档内有 `.rpyc`**）就**不假装能热装载**——
   把补丁目录追加进 `RENPY_SEARCHPATH` 环境变量（`::` 分隔，不是 `:`）[SDK:renpy.py:266]–[SDK:renpy.py:267]，
   置一个 `restart_pending` 状态，等下次启动由 `predefined_searchpath` 读进去 [SDK:renpy/main.py:345]。
   判据：**必须去重**（已存在就不追加），否则会累积出畸形的多段 `::` 串。
5. **判存在只认探针**。
   选一个**只有补丁里才有的具体素材名**做探针，用 `renpy.loadable(探针)` 判定；不要判目录存在、不要判文件大小。
   对偶要求：**构建补丁的脚本必须自检"探针文件确实在这个归档里"**，否则玩家侧永远判"未装"却查不出原因。
   判据（与既有卡分工）：文件视角（有没有只有补丁里才有的文件参与编译）见
   `techniques/save--内容补丁装没装用文件是否参与编译表达-init三档建位覆盖对账-build-archive-classify出独立封包.md`；
   本条是它的**运行期对偶**；状态视角（更新器账本）在【卡1】§六，三条不要混用。
6. **UI 承认两阶段，别糊弄**。
   未装时在菜单里给"扫描补丁"按钮：把 ①重扫挂载 ②脚本轨准备 ③`renpy.restart_interaction()` 串成一个 Action；
   已装待重启时**显式文案提示"重启游戏以完成安装"**。判据：素材轨点一下就能出内容、脚本轨必须等重启，
   两者混在同一个"安装"提示里会让玩家以为安装坏了。
7. **时机与副作用固定化**。
   挂载跑在**极早 init**（`init -100 python` 级）以便后续所有 init 阶段都能看见补丁内容；
   在**很晚的 init**（`init 999`）依探针结果写 persistent 开关（未装就禁用依赖补丁的功能位）。
   判据：早挂载＝内容可见性，晚判定＝功能开关，反过来会读到空索引。

**平台分叉（必须写进设计的三条）**：
emscripten **不挂载**，只探针（web 端没有可写文件系统这条路，素材要么进包要么走【卡1】§八 的分阶下载）；
Android 用 `ANDROID_PUBLIC` 下的 `game/` [SDK:renpy.py:240]–[SDK:renpy.py:244]；
iOS 必须先让"文件"App 可见——在 Xcode 工程 `Info.plist` 里开 `UIFileSharingEnabled` 与
`LSSupportsOpeningDocumentsInPlace`（🔧 用 `PlistBuddy` 的 `Add … || Set …` 做幂等，别写两遍）。
另：iCloud 目录里会出现 `*.icloud` 占位侧车，`os.scandir` 会把它当"有内容" ⇒ 应单独识别成"还没下载"而不是"没装"。

**发行物切分（同套描述出两种包）**：`build.archive(名, 归属)` 的归属用环境变量三元切换，
商店形态下把补丁归档收进独立包（`build.package(..., update=False, dlc=True, hidden=True)`，
签名 [SDK:renpy/common/00build.rpy:335]，内置包同手法见 [SDK:renpy/common/00build.rpy:422]–[SDK:renpy/common/00build.rpy:433]）；
裸形态下归档直接进 `all`。**模式表（哪些路径属补丁）只写一遍**，离线造归档的脚本要把这张表**从构建描述里读回去**，
不许两处各存一份 ⇒ 否则必然漂移。发布剔除别忘了 `**.bak`、`**~`（排序工具的侧车产物，见【卡2】§5.3）。

## 出处

- 引擎一手回读：[SDK:renpy/loader.py:104]、[SDK:renpy/loader.py:235]、[SDK:renpy/loader.py:311]、[SDK:renpy/loader.py:434]、
  [SDK:renpy/loader.py:456]、[SDK:renpy/config.py:138]、[SDK:renpy.py:240]–[SDK:renpy.py:244]、[SDK:renpy.py:266]–[SDK:renpy.py:267]、
  [SDK:renpy/main.py:345]、[SDK:renpy/common/00build.rpy:335]、[SDK:renpy/common/00build.rpy:422]、
  [SDK:renpy/importer.py:341]（Python 载荷的第三条通道：`game/python-packages/` + `add_python_directory`，
  docstring 明文"必须在 import 之前调用"）
- 官方页：[DOC:build.html]（`build.package` 的 `dlc`/`hidden` 与 "空 format 是 dlc 得以实现的方式"）、[DOC:updater.html]、[DOC:web.html]
- 方法来源（**第三方开源件，仅吸纳方法**）：`ksre` 仓（**MPL-2.0，文件级 copyleft**）的 `game/nsfw.rpy`、`game/options.rpy`、
  `scripts/build_nsfw_patch.py`、`scripts/ios_mods_supprt.sh`——本卡**未复制其任何一行代码**，点位与机制描述均为回读后的自写表述。
  ⚠️ 许可提示：若将来逐文件照抄其 MPL 文件，该文件必须保留 MPL 声明；只抄"双轨 + 探针 + 表只写一遍"这套方法不触发 copyleft。
- 本仓长期资产：【卡1】§一（可写性探测）、§六（三种安装态判定口径）、§八（web 分阶下载）；
  【卡2】§二（装载时序）、§三（本手法的完整读数与行号）、§四（切包与自造归档判据）

## 验证状态

⚠️ **全部为静态读数**（契约 §三.1 禁启引擎）：未挂载过任何补丁、未跑过 `index_files()` 重扫、未验过 iOS/Android 真机。
✅ 已一手核实的是引擎侧点位存在且行号可翻（上表全部）；
✅ 三方仓里这套双轨**确实被使用**（读到调用点：极早 init 挂载、菜单重扫 Action、启动期 `restart_pending` 分支）——标 🔧 作者建议级别。
❓ 未证实：热重扫对**已渲染 Displayable** 的影响（只保证"能否加载"改变，不保证画面自动更新）；
`config.searchpath` 事后追加重扫在多版本引擎上的稳定性。

## 反例

- **不要**指望把目录塞进 `config.searchpath` 就能让补丁里的 `.rpy` 生效——脚本编译在启动早期一次性完成（【卡2】§二）。
- **不要**用 `RENPY_SEARCHPATH` 做单值赋值来"临时挂载"后立刻继续玩：它是**下次启动**才被读的通道。
- **不要**拿 `:` 当分隔符（Windows 路径自带冒号），引擎用 `::`。
- **不要**用 `renpy.loadable()` 判一个"目录名"或"归档名"——它判的是可加载文件名；空归档会骗过存在性判定（【卡1】§六 第一条陷阱）。
- **不要**把 `.rpe` 当 mod 通道：构建期 `**.rpe`、`**.rpe.py` 就被剔除 [SDK:renpy/common/00build.rpy:80]–[SDK:renpy/common/00build.rpy:81]，发行包里天然没有它。
- **不要**把"没有更新器账本"和"没装"混为一谈：手工投放**永远不进** `current.json`，所以更新器会认为"已装且版本相同"而拒绝修（【卡1】§六 反向陷阱）。
- **不要**在 Linux 上指望 zip 权限位保住 `.sh`：可执行位由名字数组驱动、靠 `chmod 0o755` 收尾 [SDK:renpy/update/update.py:623]–[SDK:renpy/update/update.py:633]。

## 升级条件

- 攒到一次**真机正向验证**（桌面 `RENPY_SIMULATE_DOWNLOAD` 或本地投放 `.rpa` 后重扫成功）⇒ 本卡的 ⚠️ 可升级为 ✅/🔁，
  并应把"重扫三件套"的失败模式（哪些异常会静默）补进"验证状态"。
- 若本仓将来真的发可选内容包，应升级为 `renpy-content-patch` 技能（含：探针选取规范、构建期自检脚本、两阶段安装 UI 文案），
  并把本卡的七步变成 `scripts/` 里的可执行校验（只读校验、不改文件）。
- 与 iOS/Android 平台侧的两条（文件 App 可见、`ANDROID_PUBLIC`）目前只有静态出处：
  若 L-* 后续批次取到一手移动侧证据，应把本卡的"平台分叉"节让位给移动专属卡，此处只留交叉引用。
