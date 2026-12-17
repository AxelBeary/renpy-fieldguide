# mod 装载通道与多语布局事实卡：引擎给了哪几条路、别人为什么绕

> 建立：2026-10-10（全量蒸馏批 L-KSRE-CI）。一手回读：本机 SDK 8.5.3 的
> `renpy/renpy.py`、`renpy/main.py`、`renpy/loader.py`、`renpy/importer.py`、`renpy/config.py`、
> `renpy/arguments.py`、`renpy/lint.py`、`renpy/python.py`、`renpy/minstore.py`、`renpy/revertable.py`、
> `renpy/display/tts.py`、`renpy/translation/__init__.py`、`renpy/common/00build.rpy`、
> `launcher/game/{distribute,web}.rpy`；三方仓三份（仓库外工作区 `<仓库外工作区>\repos\` 下，**只读**）：
> `ksre\`（MPL-2.0）、`renpy-template\`（MIT）、`cute-demon-crashers\`（MIT，其许可证文件名是英式拼写 `LICENCE`）。
> **引用制式（本卡自订，请主代理裁定是否入 `docs/CONVENTIONS.md`）**：`[SDK:…]` 通道**只留给引擎源码**；
> 三方仓证据一律用"仓名 + 仓内相对路径:行号"的散文形式（例：`ksre/game/nsfw.rpy:184`），
> 不占用 SDK 锚通道——锚点闸 `scripts/check_anchor_refs.py` 的解析根只有 `<SDK>`、`<RenPySDK>\renpy` 与本仓，
> 把三方仓塞进那条通道会被误判或误读成官方件。
> **版权纪律**：ksre 是 MPL-2.0（文件级 copyleft）⇒ 本卡**只写机制读数、点位与判据，不复述其代码**；
> MIT 两份只吸纳方法。三份仓的原文一字节未改（契约 §三.5）。
> **标注口径**：并行期禁启引擎（契约 §三.1）⇒ 静态读数记 ✅，"运行时会/不会"级断言记 ⚠️/❓。
> **与姊妹卡分工**：传输/落盘/更新器判定见 `docs/facts/updater-distribution-facts.md`（下称【卡1】），
> 本卡管**装载通道、发布物切分、多语组织、CI 链**。

## 〇、六条一页结论

1. **引擎自带的装载通道只有四条半**：`config.searchpath`/`RENPY_SEARCHPATH`、`.rpe`/`.rpe.py` 扩展包、
   `game/python-packages/` + `renpy.add_python_directory`、`renpy.importer` 元路径钩子；"半条"是官方 DLC/更新器通道（【卡1】§五）。
   ✅ 逐条给到行号（§一）。派工单点名的 `config.always_recompile` 与 `--mod` **查无**（四通道负证据 + 阳性对照见【卡1】§十二，本卡不双写）。
2. **装载时序是硬闸门**：`renpy/main.py` 在 early init 里按
   `searchpath 组装 → 扫 .rpe → renpy.loader.index_files() → auto_init()` 顺序跑完就再也回不去 [SDK:renpy/main.py:345]–[SDK:renpy/main.py:365]。
   ⇒ **素材**（图/音/视频）事后重扫索引可生效；**脚本**（`.rpy/.rpyc`）事后追加必然无效，只能重启。ksre 的两轨设计正是照着这条缝切的（§三）。
3. **`.rpe` 不是 mod 生态**：构建期就被排除（`**.rpe`、`**.rpe.py` 分类为 None）[SDK:renpy/common/00build.rpy:80]–[SDK:renpy/common/00build.rpy:81]、
   [SDK:renpy/common/00build.rpy:160] ⇒ 发行包里天然没有 `.rpe`，**别把它当玩家可装的 mod 通道**。
4. **发布物切分靠"一张 classify 表 + 一个环境变量"**：同一份 `build.archive`/`build.classify` 描述，
   靠 `KSRE_STORE` 决定 `nsfw` 归档进 `all` 还是进独立包 `nsfw_patch`（`update=False, dlc=True, hidden=True`，`ksre/game/options.rpy:107`、`:110`）。
   ⇒ 可复用：**模式表只写一遍**，离线补丁脚本用正则把同一张表读回去（§四）。
5. **多语不是只有 `game/tl/`**：ksre 是 `tl` 9 语 + `languages` 表 10 键（含 `None`）+ **TTS 音色按平台**（Windows 故意不管）+
   **过场视频字幕烧进像素**（独立管线，`tl` 完全覆盖不到）。⇒ 数语言数不能只 `ls game/tl`（§五）。
6. **CI 侧最值钱的三条**：官方 `lint` 的旗标集是 7 个且 `--no-orphan-tl` **真实存在**（不是臆造名）[SDK:renpy/lint.py:1077]–[SDK:renpy/lint.py:1096]；
   `web_build` 在没装 web 支持时**直接 SystemExit** [SDK:launcher/game/web.rpy:640]–[SDK:launcher/game/web.rpy:641]；
   发行物文件名由 `base_name + "-" + variant` 拼出 [SDK:launcher/game/distribute.rpy:1519]，`directory_name` 只禁空格/冒号/分号不禁连字符 [SDK:launcher/game/distribute.rpy:649]
   ⇒ 一切"按文件名后段路由"的 CI 脚本都吊在这两个字符集差异上（§六-6）。

## 一、引擎自带的装载通道：逐个先证再写

| 通道 | 真名与点位 | 语义 | 生效面 | 限制（判据） |
|---|---|---|---|---|
| A 目录搜索 | `config.searchpath = []` [SDK:renpy/config.py:138]；启动期注入 [SDK:renpy/main.py:345]；环境变量入口 `RENPY_SEARCHPATH`，**`::` 分隔** [SDK:renpy.py:266]–[SDK:renpy.py:267]；消费点 `scandirfiles_from_filesystem` [SDK:renpy/loader.py:434]、`listfiles` 侧 [SDK:renpy/loader.py:833] | 追加的目录被当 game 目录扫（`.rpy/.rpa/图片/音频` 全类型） | **桌面**（移动走 `ANDROID_PUBLIC`/`ANDROID_PACK_FF1..4` 分支 [SDK:renpy.py:240]–[SDK:renpy.py:261]） | ①`::` 不是 `:`（Windows 路径自带冒号）②与 `build.classify` 无关，**不会进包** ③新增条目在 `index_files()` 之后不生效（§二） |
| B 扩展包 | `.rpe` = **zip，内含成员 `autorun.py`**，读出后 `exec`；`.rpe.py` = 裸脚本直接 `exec` [SDK:renpy/main.py:135]–[SDK:renpy/main.py:149]；扫描域＝`(renpy_base, *config.searchpath, gamedir/libs)` [SDK:renpy/main.py:348] | 可执行任意初始化（自己往 store/命名空间塞东西） | 桌面 SDK 与自制发行 | ⚠️ **发行期被剔除**（结论 3）；成员文件名硬编码 `autorun.py`；本版本 SDK 内**无** `renpy/display/autorun.py` 这个模块（旧读数作废） |
| C Python 包目录 | `init_importer()` 默认注册两个前缀：`python-packages/` 与 `""` [SDK:renpy/importer.py:355]–[SDK:renpy/importer.py:361]；公开 API `add_python_directory(path)`（docstring 明写"相对 game 目录"、"**必须在 import 之前调用**"）[SDK:renpy/importer.py:341]–[SDK:renpy/importer.py:352] | 让 `import 包名` 落到 `game/python-packages/包名/` | 全平台 | 只管 **Python 模块**，不管 `.rpy`/素材；时机错不过去就是 ImportError |
| D 元路径钩子 | `class RenpyImporter(MetaPathFinder, InspectLoader)` [SDK:renpy/importer.py:142]，`sys.meta_path` 头插 [SDK:renpy/importer.py:358]，`quit_importer()` 还原备份 [SDK:renpy/importer.py:364] | 接管 `import` 查找/取源码（含从归档里取 `.py`） | 全平台 | 是 C 的底座；**不是** mod 装载 API，改它=改引擎 |
| E 半条：DLC/更新器 | `build.package(..., dlc=True)` [SDK:renpy/common/00build.rpy:335] + `add_dlc_state()` | 引擎自己的"可选内容包"账本 | 需服务器 | 详见【卡1】§五、§六；离线手工投放用不了 |

- **归档不需要专门通道**：`scandirfiles_from_archives` 在 A 的每个目录里自动吃 `.rpa` [SDK:renpy/loader.py:456] ⇒ 素材 mod 的标准形态是"**丢一个 .rpa 进 searchpath 目录**"，不需要注册。
- **查无（不在本卡重复证明过程）**：`config.always_recompile`、`--mod` 旗标、内置命令表里的 mod 子命令——四通道负证据 + 阳性对照记在【卡1】§十二。

## 二、装载时序：为什么脚本轨必须重启，素材轨不用

`renpy/main.py` 的 early init 顺序（一手回读）：

1. `game.basepath = config.gamedir`、`config.commondir`、`config.searchpath = predefined_searchpath(...)` [SDK:renpy/main.py:343]–[SDK:renpy/main.py:345]
2. 扫 `.rpe`/`.rpe.py` 并 exec [SDK:renpy/main.py:348]–[SDK:renpy/main.py:359]
3. `renpy.loader.index_files()` [SDK:renpy/main.py:362] ⇒ 建三类文件索引与归档表
4. `renpy.loader.auto_init()` [SDK:renpy/main.py:365] ⇒ 自动标签扫描
5. 之后才 `load_build_info()` / `log_clock("Early init")` / `RollbackLog()` [SDK:renpy/main.py:367]–[SDK:renpy/main.py:374]

⇒ 三条机制结论（均 ⚠️ 静态读数，未实机验证）：
- **脚本命名空间在 init 期一次成型**：`.rpy` 的编译与 `init` 块执行发生在 3–4 之后、主循环之前的一次性阶段；把新目录塞进 `config.searchpath` 不会让里面的 `.rpy` 被编译。**唯一可行做法是把路径写进 `RENPY_SEARCHPATH` 再重启进程**（引擎在下次 `predefined_searchpath` 才会读到）。
- **素材索引可以重建**：三个容器都在模块级可访问——`archives = []` [SDK:renpy/loader.py:104]、`loadable_cache = {}` [SDK:renpy/loader.py:311]、`index_files()` [SDK:renpy/loader.py:235]；清空 + 重跑即可让新 `.rpa` 里的图片被 `renpy.loadable()` 认到。⚠️ 这三个名字在 8.6.2 文档 117 页里**不是公开 API**（`index_files`/`loadable_cache` 0 命中，`archives` 仅见通用词）（本卡按"引擎内部函数"对待，不写成推荐用法）。
- **正在引用的图像对象不会自动换**：重扫只改"能不能加载"，已渲染的 Displayable 仍持旧 surface——需要 `renpy.restart_interaction()` 或重进场景（与既有 `engine--运行期残留分诊` 一族卡同一口径，不双写）。

## 三、ksre 的双轨挂载 + 第三种"mod"（只读思路，不复述代码）

### 3.1 外挂内容补丁（素材轨 + 脚本轨分离）

| 环节 | 点位（`ksre` 仓内） | 机制读法 |
|---|---|---|
| 挂载目录 | `game/nsfw.rpy:95`–`:98` | 补丁目录取 **`config.savedir` 下的 `game/`**——即"可写目录里造一个 game 子目录"，绕开对安装目录写权限的依赖（与【卡1】§一的写权限探测口径接得上） |
| 移动归档 | `game/nsfw.rpy:176`–`:182` | 把散在 `savedir` 根的 `*.rpa` 用 `os.replace` 归进上表的目录（**只做同盘改名，不复制**），失败静默 |
| 素材轨生效 | `game/nsfw.rpy:184`–`:196` | `config.searchpath.append(pdir)` → 仅当目录真非空才 `loadable_cache.clear()` + `archives.clear()` + `index_files()` ⇒ **先判非空再重扫**（防空目录触发全量重建） |
| 脚本轨生效 | `game/nsfw.rpy:143`–`:152` | 用 `os.walk` 探 `.rpy/.rpyc/.rpym/.rpymc/_ren.py`（`:109`–`:120`），或翻 `renpy.loader.archives` 找归档内 `.rpyc`（`:121`–`:131`）⇒ 有脚本就**只写 `RENPY_SEARCHPATH` 环境变量 + 置 `restart_pending`**，不假装能热装载 |
| 重启提示 | `game/labels.rpy:6`、`game/screens.rpy:301`–`:302` | 启动时若有 `restart_pending` 走重启流程；菜单里显式提示"重启游戏以完成 mod 安装" ⇒ **UI 承认这是两阶段安装**，不糊弄玩家 |
| 判定探针 | `game/nsfw.rpy:81`、`:156`、`:202` | 装没装＝`renpy.loadable(NSFW_PROBE_FILE)`，探针是一个**具体素材名**（`sprites/…/….png`）⇒ 与既有技巧卡 `techniques/save--内容补丁装没装用文件是否参与编译表达-init三档建位覆盖对账-build-archive-classify出独立封包.md` 同族；差别：那张管"封包与本地存在性表达"，这里管"运行期挂载后的可见性" |
| 时机与副作用 | `game/nsfw.rpy:5`（`init -100 python`）、`:216`–`:217`、`:219`–`:221` | 挂载跑在**极早 init**；`init 999` 再依 `nsfw_installed()` 写 `persistent`（未装则禁用某项功能）⇒ 早挂载为的是让后面所有 init 阶段能看到补丁内容 |
| 手动重扫 | `game/screens.rpy:292` | 菜单一个按钮把 `Function(重扫) + Function(准备脚本) + Function(renpy.restart_interaction)` 串成 Action ⇒ **不重启也能认出素材补丁**（脚本补丁仍归 `restart_pending`） |
| 平台分叉 | `game/nsfw.rpy:96`–`:97`、`:103`–`:107`、`:155`–`:158`、`:170`–`:174` | emscripten **不挂载**，只探针；Android 走 `ANDROID_PUBLIC/game`；iOS 由 `scripts/ios_mods_supprt.sh` 用 PlistBuddy 开 `UIFileSharingEnabled` + `LSSupportsOpeningDocumentsInPlace`（**文件 App 可见是 iOS 侧挂载的前提**） |
| 云盘残留识别 | `game/nsfw.rpy:208`–`:210` | 目录里有 `*.icloud` 侧车就单独记一个状态（"没下载下来"而不是"没装"）⇒ iCloud 占位文件会被 `os.scandir` 当有内容，这一手值得抄 |

**为什么绕开官方 DLC 通道**（判据来自仓内可见事实，不外推）：
① 官方路线要求自建更新服务器（`updates.json` + `.ecdsa` + `rpu/` + Range 支持，见【卡1】§三、§十），而这是**玩家自行下载 zip 手工投放**的场景，没有服务器；
② 内容性质（成人补丁）需要 `hidden=True` + 商店侧另发行（`ksre/game/options.rpy:110`）；
③ 官方账本只认 `version` 等值，手工替换文件不会记账 ⇒ 更新器会认为"已装且相同"（【卡1】§六 反向陷阱）。
⇒ 结论：**没有服务器就没有官方 mod 通道**，离线投放必须自建 searchpath 双轨。

### 3.2 第三种形态：`game/mods/` 里的"在库 mod"

- 注册面：store 里两个 dict——`mods = {}`、`mods_with_menus = {}`（`ksre/game/definitions.rpy:16`–`:17`），各 mod 自己的 `definitions.rpy` 里 `$ mods["pxt"] = "pXt"` 之类登记（`ksre/game/mods/pxt/definitions.rpy:28`–`:29`）。
- 展示面：`screen mods()`（`ksre/game/screens.rpy:1217`，`style_prefix "mods"` `:1219`、`size_group` `:1238`、`grid 1 len(mods)` `:1251`），条目 Action 是 `If(lbl in mods_with_menus, true=ShowMenu(lbl), false=Start(lbl))`（`:1254`）⇒ **有菜单的 mod 进菜单，没有的直接进剧情 label**。
- 机制定性：这类 mod **与主游戏同仓、同编译、同打包**，装载＝命名空间注册（image/label 前缀自带 `mods/pxt/…` 路径），不是文件挂载 ⇒ 与 3.1 是两件事，取证与写文档时别混。
- ⚠️ **订正上一轮读数**：`ksre/game/screens.rpy:1252` 用 `mods.iteritems()`，我一度判为 Py2 残留缺陷——**错了**。store 代码里的 `{}` 字面量在编译期被 AST 重写器换成 `__renpy__dict__` [SDK:renpy/python.py:697]–[SDK:renpy/python.py:702]，该名字在 minstore 里就是 `RevertableDict` [SDK:renpy/minstore.py:39]–[SDK:renpy/minstore.py:54]，而 `RevertableDict` 挂了 `iteritems = dict.items` 等 Py2 别名 [SDK:renpy/revertable.py:268]–[SDK:renpy/revertable.py:270] ⇒ **能跑**。
  这是对既有卡 `techniques/engine--Py2老语法…` 的**机制补强**（判据升级版："store 里的 dict 不是真 dict，Py2 迭代方法在 store 命名空间里可用；`init python`/`python` 块内才可能踩真 dict"），本卡不重复那张卡的扫描步骤。

## 四、发布物切分：一张 classify 表出两种发行物

`ksre/game/options.rpy` 的构建描述（点位，不复述内容）：

| 手法 | 点位 | 判据 |
|---|---|---|
| 按类型切 5 个归档 | `:9`–`:13`（`scripts/images/videos/audio/fonts`） | 增量更新的**段是按归档内文件切的**（【卡1】§二 `scan_rpa`）⇒ 多归档＝更细的增量粒度；Android 侧还按扩展名把资源分到 `android` variant（`:112`–`:121`） |
| 剔源码只留 `.rpyc` | `build.classify("**.rpy", None)` `:20`、`**.rpym` `:21`；`:119`–`:120` 收 `.rpyc/.rpymc` | 发布不含源码的最低成本做法（与本仓"发行物审计"口径一致） |
| 剔工具链与工程件 | `:15`–`:19`（`**~`、`**.bak`、`**/.**`、`**/#**`、`thumbs.db`）、`:23`–`:34`（`/fastlane/**`、`/flatpak/*.*`、`/steamdeck/*.*`、`/.woodpecker/*.*`、`/scripts/**`、`/renconstruct/*.*`、`/docs/*.*`、`.git`、sublime 工程）、`:38`（`/game/10`＝开发专用脚本目录整目录剔） | **`**.bak` 与 `**~` 是 `sort_translates` 的侧车产物**（§五），构建描述必须一起剔，否则备份文件进包 ⇒ 抄这条 |
| 环境变量切发行形态 | `:47` `KSRE_STORE` 探测；`:107` 归档归属三元切换；`:109`–`:110` 独立包 `nsfw_patch`（`update=False, dlc=True, hidden=True`） | 同一份源码，**一次构建出商店版或出裸版**由环境决定；`update=False`＝补丁不参与自更新（对应【卡1】§十 内置包表里 android/ios/web 的同一手法） |
| 模式表当单一事实源 | `:49`–`:102` 的 `NSFW_BUILD_PATTERNS`；离线脚本 `scripts/build_nsfw_patch.py` 用正则把这张表**从 options.rpy 里读回去**，自带 glob→regex 编译器（`**`→`.*`、`*`→`[^/]*`），手写 RPA-3.0 头（占位后 `seek(0)` 回填索引偏移与 key），**收尾自检探针文件必须真在归档里，否则 exit 1** | 三条可复用判据：①"打包用的表"与"补丁用的表"必须是同一份，否则漂移；②glob 语义要么复用 `distribute.match`（【卡1】§八）要么自己实现并**注明与 `***` 的差异**；③**任何自造归档的脚本都要有"探针必须在包里"的硬自检**，这是 §三 运行期探针的对偶 |
| 发行物落地后的手工包装 | `scripts/appimage.sh`：解 `dists/KSRE-linux.tar.bz2` 到 `opt/`、生成 AppRun 包一层 `.sh`、写 `.desktop`、`appimagetool --appimage-extract-and-run` | 判据：**不重新构建，只包装官方发行物**（Linux 分发只认一份产物） |

## 五、多语布局：9 语之外的三件事

### 5.1 目录与语言表

- `ksre/game/tl/` 实数 9 个语言目录：`de es fr it jp pt_br ru zh_hans zh_hant`（与主代理一手纠正一致；旧记"10 语"**作废**）。
- `languages` 表是 **10 键**：`None`（英文原语言）+ 9 语，每键四个字段 `label / linux_voice / mac_voice / allow_fonts / menu_font`（`ksre/game/i18n.rpy:14`–`:25`，类定义 `:6`–`:12`）。
  ⇒ 判据：**"语言数"分三种口径**——tl 目录数、`languages` 表键数、`renpy.known_languages()` 返回值，三者可以不相等；写事实卡必须先说清用哪个口径。
- 中日语额外带 `menu_font`（VL-PGothic / XiaolaiSC），即**菜单字体随语言切**，正文字体另走 `allow_fonts`。

### 5.2 TTS 音色：Windows 被项目侧故意放弃（引擎其实有这条路）

- 表里每个语言成对写 `linux_voice`/`mac_voice`，`update_tts_voice()` 只在 `renpy.linux` / `renpy.macintosh` 分支赋值，注释原文说明 **Windows 的语音由系统全局设定，程序侧不可靠 ⇒ 不管**（`ksre/game/i18n.rpy:27`–`:36`）。
- 引擎侧互证（**8.6.2 复核：TTS 已改为平台后端 + 新偏好；旧版逐分支读数作历史保留**）：`config.tts_voice = None` 仍定义在 [SDK:renpy/config.py:810]，但 8.6.2 起不再被读取（[DOC:changelog.html] 原文 "The config.tts_voice variable is no longer used."）；音色改由 `preferences.tts_voice` 配合 `renpy.get_tts_voices()` 选择 [DOC:preferences.html]；通道表 `tts_voice_channels = ["voice"]` 仍在 [SDK:renpy/config.py:587]。分支优先级是
  `RENPY_TTS_COMMAND` 环境变量（自定义命令，直接接管）[SDK:renpy/display/tts.py:1166]–[SDK:renpy/display/tts.py:1168] → `platform_tts` 后端由 `init()` 选择：PrismTTS 可用则用 Prism（[SDK:renpy/display/tts.py:1221]–[SDK:renpy/display/tts.py:1227]），否则按平台落 AndroidTTS/AppleTTS/LinuxTTS/WindowsTTS/WebTTS（分派见 [SDK:renpy/display/tts.py:1229]–[SDK:renpy/display/tts.py:1244]；Linux espeak [SDK:renpy/display/tts.py:367]，Android [SDK:renpy/display/tts.py:459]，Apple [SDK:renpy/display/tts.py:520]，**Windows 走 PowerShell + System.Speech(SAPI)** [SDK:renpy/display/tts.py:597]，Web [SDK:renpy/display/tts.py:714]）。
  ⇒ 判据（8.6.2 修正版，三条）：①**"只有 linux/mac 能挑音色"不成立**——引擎各平台都有后端，Windows 由 WindowsTTS 用 PowerShell 调 System.Speech 播放（[SDK:renpy/display/tts.py:597]–[SDK:renpy/display/tts.py:711]），音色列表来自 `renpy.get_tts_voices()` [DOC:self_voicing.html]；ksre 旧代码仍不设 Windows 音色是项目侧选择，不是引擎无能力；写事实卡时报"项目侧不设"而不是"引擎不支持"。②要在无桌面/异机环境固定 TTS 行为，**正解仍是 `RENPY_TTS_COMMAND`**（优先级最高，且不需平台分支）。③音色名按后端格式（如 Windows 的 `Culture.Name: VoiceInfo.Name`），与语言代码不同族 ⇒ **一张表两列分开存是对的**，不要拿一个字段喂两端。

### 5.3 译文文件排序（`sort_translates`）——在引擎里跑的项目侧工具

`ksre/game/i18n.rpy:39`–`:169`，头部注释**明确标注派生自第三方 TranslationTools 项目**（`Based off: https://github.com/Gouvernathor/renpy-TranslationTools`，`:38`）⇒ 出处留痕的做法值得抄。机制（点位）：

1. 语言合法性用引擎 API 校验：`set_all = set(renpy.known_languages())`（`:53`），越界直接 `ValueError` 列出未知语言（`:63`–`:65`）。API 定义在 [SDK:renpy/translation/__init__.py:951]。
2. 遍历 `renpy.game.script.all_stmts`，按 AST 类分拣：`renpy.ast.Translate` / `TranslateSay` 的 `language is None` 者视为**原文台词**并记 `(filename, linenumber)` 作排序基准；非 None 且属于目标语言的收进 `trans[lang][filename]`；`TranslateString` 藏在 `Init` 块里，需要 `all(isinstance(n, TranslateString))` 才认（`:67`–`:79`）。
3. **孤儿判定**：译块的 `identifier` 不在原文 identifier 集合里 ⇒ 打 `has_orphans` 标记，整文件重写时插入一条 `# TODO: The following nodes are orphans…` 注释段并把孤儿块**沉到文件末尾**；排序键分五组（文件头 → 有效译块（按台词出现序）→ translate strings → 警告 → 孤儿）（`:84`–`:149`）。
4. **无孤儿就跳过整文件**（`:111`–`:113` 打印 `Skipping … no orphans`）⇒ 幂等、且不会把没有问题的文件重排一遍制造假 diff。
5. 写回是 `.new` 临时 → 旧文件转 `.bak` → 双 `os.rename` 顶替（`:155`–`:165`），可关备份（`leave_backup`）。
   ⇒ **与引擎更新器的"影子文件 + 改名"是同一族手法**（【卡1】§四-1、§四-5），也与 §四 的 `**.bak` 剔除项**互为前提**——抄这条排序必须同时抄构建剔除，否则 `.bak` 进包。

### 5.4 `tl` 之外的两条语言载体（本卡最重要的一条"别只数 tl"）

- **离线抽取/回填管线**为不同语言群各写了一份：`scripts/tl_script/`（`extract.py` 25 行、`concat.py` 14 行、`apply.py` 28 行、`env.py` 249 行、`remap.py` 361 行）与 `scripts/tl_script_jp/`（`extract.py` 65、`concat.py` 49、`apply.py` 96、`definitions.py` 626、`merge_lines.py` 102、`translate.sh` 188）。
  ⇒ 判据：`remap.py`（把 identifier 从一个迁到另一个，361 行）是**改原文必然砸译块**这条引擎行为的对策——本仓若允许改已发布剧本，就必须有等价物；`jp` 群额外长出 `definitions.py`/`merge_lines.py` 说明**语序/量词/行合并类语言需要独立工具**，不是加一个 tl 目录就完事。
- **过场视频字幕烧进像素**：`scripts/tl_videos_gen/`（`translation_processor.py` 970 行、`video_processor.py` 375 行、18 份按幕×角色分镜的 `tc_*.yaml` + `opening_schema.yaml`、`assets/` 里 CJK 字体两份与 mask png 若干、`font.sh`、`merge.ff`、`requirements.txt`、`translate.sh`）。
  ⇒ 判据（三条）：①**视频内的字幕不受 `translate` 块与 `config.language` 影响**，换语言必须重编码视频；②因此"某语言是否完整"用 `tl` 目录数**推不出来**，要另数这类管线；③字幕烧录带字体子集/mask 资源 ⇒ 这类产物应像 §四 一样被 `build.classify` 明确归到 `videos` 归档，否则体积失控。

### 5.5 规模读数（复核一致）

`ksre/game/` 顶层 `.rpy` 34 个文件共 **73,905 行**；递归全部 `game/**/*.rpy` **1,275,053 行**；`game/tl/` **9 语**。
⇒ 旧记"game 根 9,043 行"**作废**（那更接近单个目录/少数文件的量级）。

## 六、三平台发布脚本链：可复用的 14 条方法与判据

（`renpy-template` 走 GitHub Actions + itch butler + gh-pages/wavedash；`ksre` 走 Woodpecker + 自建 SSH 存储 + AppImage/notarize/fastlane 子模块；`cute-demon-crashers` 走 Makefile + npm 文档链。）

1. **SDK 要用别人写好的入口，不要在 CI 里拼 `renpy.sh` 路径**：`renpy-launcher distribute . --dest ../dists`、`renpy-launcher web_build . --destination web`（`renpy-template/.github/workflows/build.yml:37`、`:40`），底层就是 `register_command` 的两个 launcher 子命令 [SDK:renpy/arguments.py:281] + [SDK:launcher/game/distribute.rpy:1853]；`ksre` 用容器镜像里的 `renutil launch -v 8.5.3 -d . -- lint --error-code --no-orphan-tl`（`.woodpecker/lint.yaml:20`）。
   ⇒ 判据：CI 命令行里出现"SDK 内置解释器绝对路径"的，多半是 Windows 专属坑（已有卡 `engine--renpy-exe-不吃-lint-参数必须用内置-python-跑-renpy-py` 覆盖，本卡不重复）。
2. **两条 `distribute`/`web_build` 的位置参数不同但目标旗标同源**：`distribute` 是 `project` 位置参 + `--destination/--dest`（同义别名）+ `--packagedest/--no-update/--package/--no-archive/--macapp/--format` [SDK:launcher/game/distribute.rpy:1828]–[SDK:launcher/game/distribute.rpy:1838]；`web_build` 是 `web_project` + `--launch` + `--destination/--dest` [SDK:launcher/game/web.rpy:632]–[SDK:launcher/game/web.rpy:636]。
   ⇒ 判据：**`--dest` 与 `--destination` 不是两个不同的旗标**（本卡曾疑其不一致，回读 `add_argument("--destination", "--dest", …)` 后**订正**）；真正的不一致在位置参名字，跨命令复用 shell 函数时要分开传。
3. **无头环境显式设 SDL dummy**：引擎在不要求 display 的命令上会 `setdefault` 两个 dummy [SDK:renpy/arguments.py:349]–[SDK:renpy/arguments.py:351]，但 `ksre` 仍在 step 的 `environment` 里显式写 `SDL_AUDIODRIVER/SDL_VIDEODRIVER: dummy`（`.woodpecker/lint.yaml:15`–`:16`）。
   ⇒ 判据：`setdefault` 意味着**你设的值优先**，显式设不是冗余而是抗上游行为变更；容器里没 ALSA 设备时这条会救你。
4. **lint 门禁：旗标全集与"只报不拦"**：官方 `lint` 子命令的参数就是 7 个——`filename`（可选输出文件）、`--error-code`、`--no-orphan-tl`、`--reserved-parameters`、`--by-character`、`--check-unclosed-tags`、`--all-problems` [SDK:renpy/lint.py:1075]–[SDK:renpy/lint.py:1102]。
   `--error-code` 语义原文＝"无错 0、有错 1"；给了 `filename` 时 `sys.stdout` 被重定向到该文件 [SDK:renpy/lint.py:1107]–[SDK:renpy/lint.py:1109]，而报告首行**带 U+FEFF BOM** [SDK:renpy/lint.py:1113]。
   `--no-orphan-tl` 不是臆造名：`dest="orphan_tl"` 的 `store_false`，且启动器里还有旧名 `--orphan-tl` 的兼容清理 [SDK:launcher/game/front_page.rpy:280]。
   而 `ksre/.woodpecker/lint.yaml:20` 末尾 `failure: ignore` ⇒ **lint 红了不拦发布**。
   ⇒ 判据（三条）：① 用 `--no-orphan-tl` 时"孤儿译块"根本不进报告，别把"报告干净"当"没有孤儿"；② ⚠️ 解析报告时要容忍 BOM 与 `\r`（`TextReporter.progress` 用 `"\r{} - {} of {}"` 刷新 [SDK:launcher/game/distribute.rpy:1816]–[SDK:launcher/game/distribute.rpy:1822]）；③ 看到 `failure: ignore` 就必须在事实里写"此项非门禁"，否则是在替人做假绿背书。
5. **web 构建有两个硬前提**：`WEB_PATH` 为空直接 `SystemExit("Web support is not available…")` [SDK:launcher/game/web.rpy:640]–[SDK:launcher/game/web.rpy:641]；`renpy-template` 的 setup 步骤里那个 `with: web: true`（`build.yml:21`、`release-please.yml:35`）就是为它服务的。
   ⇒ 判据：**web 支持是可下载组件，不随 SDK 全量装**；CI 里 `web_build` 失败先查组件，别查脚本。另一条冒烟值得抄：`page-test-action` 用 `python -m http.server --directory web` 起静态服务再断言 URL 可达（`build.yml:42`–`:47`）⇒ "包能被静态服务器打开"才是 web 发行的最小验收。
6. **产物文件名规整是 butler 路由的前提**：`distribute` 输出名 = `base_name + "-" + variant` [+ 扩展名] [SDK:launcher/game/distribute.rpy:1519]，`base_name` 取 `build.directory_name`（默认空串 [SDK:renpy/common/00build.rpy:441]，由 launcher 按 `build.name`/`config.version` 派生）[SDK:launcher/game/distribute.rpy:645]，入口只校验**不含空格/冒号/分号**、不校验连字符 [SDK:launcher/game/distribute.rpy:649]。
   `renpy-template/release-please.yml:51`–`:56` 于是用 `${filename##*-}` 剥掉"最后一个连字符之前全部内容"，把 `xxx-1.2.3-linux.tar.bz2` 变成 `linux.tar.bz2`，再喂给 butler 循环。
   ⇒ 判据：**这套写法依赖"variant 段不含连字符"**；一旦自定义 `build.rename`/`directory_name` 末端带 `-`（如 `-beta2`、`-gog`），剥出来的就是错名，butler 找不到文件（`push` 非零退，属响失败不属静默）。要稳就拿 `basename` 的后缀做显式 `case` 匹配。
7. **itch 六通道映射表可与引擎默认表互证**：`for i in "web web" "linux.tar.bz2 linux" "mac.zip osx" "market.zip win-osx-linux" "pc.zip win-linux" "win.zip win"; do butler push ../dists/$1 <repo>:$2 --userversion-file version.txt`（`release-please.yml:65`–`:71`，`BUTLER_API_KEY` 走 secret），与 [DOC:build.html] 的 `build.itch_channels` 默认映射一一对得上，包名回落【卡1】§十内置包表。
   ⇒ 判据：**别自己造通道名**；`--userversion-file` 让 itch 上的版本号与 `config.version` 同源，省一次手工同步。
8. **版本单一事实源的三派**：① `renpy-template`＝release-please（`release-type: simple`、`extra-files: [game/options.rpy]`，靠行尾标记 `# x-release-please-version` 定位回写点，`game/options.rpy:26`；manifest `.release-please-manifest.json` 与 `version.txt` 各自再存一份 → **三处冗余、只有一处自动回写**）；② `ksre`＝`scripts/prepare_env.sh` 无 tag 时 `git -c versionsort.suffix=- ls-remote --tags` 取上个 `v*.*.*` 并把 PATCH+1，派生 `CI_PRETTY_VERSION / CI_KSRE_VERSION / NUMERIC_VERSION` 三份写进 `.env`，有 tag 时直接用 tag；再由 `build.yaml` 用 `sed -i "s#0.0.0-localbuild#…#" game/config.rpy` **构建期注入占位**；③ 引擎默认＝`config.version` 手工。
   ⇒ 判据（三条）：**版本号必须在构建期有唯一写入点**；占位符法（②）对预发布/CI 快照最友好且天然可追（`-<sha:4>`），标记法（①）对人和 GitHub Release 最友好；**三处冗余里若只有一处自动回写，剩下两处要由 CI 显式校验一致**（否则"更新器判新旧"用的是哪一份会说不清——见【卡1】§〇-1）。
   ⚠️ `prepare_env.sh` 的 `if [ -z "${CI_COMMIT_TAG}"]`（引号与 `]` 之间**缺空格**）在 POSIX `test` 语义下不是合法闭合，两个分支的走向取决于变量是否为空与 shell 方言（`bash` 会报 `missing ']'`；该脚本用 `#/bin/sh` 且未 `set -e`）。**判据：`[ … ]` 前必须有空格，CI 里 shell 脚本建议 `set -eu`**；本条标 ⚠️，未实机复现。
9. **跨文件 fan-in 编排**：Woodpecker 用**多个 yaml 文件 + 顶层 `depends_on` 文件名**做汇聚：`release.yaml:1`–`:8` 是 `when: event: tag` + `depends_on: [build, appimage, notarize]`；`build.yaml` 内部再 step 级 `depends_on`（`prepare-storage`、`upload-assets` 各带）。
   ⇒ 判据：**"三个 job 全绿才发" 这类门禁，跨文件比同文件更脆**（漏一个文件或改名就断链）；迁移到 GitHub Actions 时对应 `needs:` + `if: needs.x.outputs…`（`renpy-template/release-please.yml:24`–`:26` 的 `needs: release` + `if: ${{ needs.release.outputs.release_created }}` 是同形物）。
10. **SSH 段用 YAML 锚点复用，密钥一律 `from_secret`**：`build.yaml:11`–`:14` 定义 `&install_ssh`/`&ssh_setup_start_agent`/`&ssh_setup_import_key`/`&ssh_setup_configure` 四个 anchor，各 step 用 `*name` 引用（`:43`–`:46`、`:82`–`:85`）；变量用 `$${VAR}` 转义交给 runner 展开（如 `$${CI_PRIVATE_SSH_KEY}`）。
    ⇒ 判据（可移植性）：迁到 Actions 时锚点没有对应物（Actions 用 composite action 或 reusable workflow）；`$${}` 双写美元是 Woodpecker 特有语法，Actions 里同写法会被当字面量。取证时**看到 `$${` 就认出是 Woodpecker**。
    ⚠️ 同段里的 `StrictHostKeyChecking no`（`:14`）是发布链上的已知弱点，本仓只记现象不推荐抄。
11. **上传即归档、按版本建目录**：`prepare-storage` 先 `ssh … mkdir -p <prefix>/$${CI_PRETTY_VERSION}`，`upload-assets` 再 `scp ./dists/*` 进该目录（`build.yaml:47`、`:86`–`:87`），GitHub 侧同时 `gh release upload ../dists/*.zip ../dists/*.tar.bz2`（`renpy-template/release-please.yml:75`–`:82`）。
    ⇒ 判据：**每个发行版本一个不可变目录**（便于回滚与取证定位），比覆盖式 `latest` 更适合做审计。
12. **公证与签名在引擎外完成，引擎只接收成品**：`ksre/.woodpecker/notarize.yaml`（92 行）负责 macOS 公证，发行侧对应旗标是 `distribute --macapp <path>`，其 help 原文＝"path to a **signed and notarized** mac app" [SDK:launcher/game/distribute.rpy:1835]。
    ⇒ 判据：**没有"引擎内置公证"这条路**；任何写"Ren'Py 自动 notarize"的说法失实。另 `build.html` 明确 mac 包（app-zip/app-dmg）**更新器不可用**（[DOC:build.html]、【卡1】§十）。
13. **文档与脚本同源（literate programming 一条）**：`cute-demon-crashers/Makefile` 用模式规则把 `game/%.rpy` 经 `dollphie --input python --output sphinx` 生成 `docs/%.rst`，配 `package.json` 的 devDependency（dollphie）与 `node_modules: package.json` 安装守卫、`.PHONY`。
    ⇒ 判据：这是"注释/说明跟着脚本走、文档可重构建"的正解，本仓做"剧本+设计说明同处"时可直接类比；但 **`bin = $(shell npm bin)` 不可抄**——`npm bin` 子命令在新版 npm 已被移除，该 Makefile 在新工具链上取不到路径（标 ⚠️，判定依据是 npm 自身变更，非本轮实测）。
14. **发布件分仓**：`ksre/.gitmodules` 把 `fastlane/`、`flatpak/` 各自独立成仓（本机工作树里是**未初始化空目录**）。
    ⇒ 判据：商店元数据、签名材料与图标分镜这类**易变且含敏感素材**的东西放独立仓，主仓只留构建剔除项（`options.rpy:23`–`:24`）；代价是**离线取证不可考**（本卡 §七）。

## 七、相关度裁决：放弃项与判据（不为凑答案硬写）

| 对象 | 裁决 | 判据 |
|---|---|---|
| `ksre/scripts/tl_videos_gen/` 深读 | **放弃主体，只留结论** | 970 + 375 行 Python + 18 份 yaml + 字体/mask 资产，属**视频字幕烧录管线**，与本队"装载/分发"命题只在 §5.4 的"tl 不是全部"这一点上相关；展开会挤掉机制层，且搬运其配置无许可依据 |
| `renconstruct`（ksre 实际构建驱动，`build.yaml` 里 `renconstruct build -c renconstruct/release.toml`） | **放弃** | 工具本体不在本机盘（仓内只有 `release.toml` 的 sed 注入点，且被 `options.rpy:28` 从发行物剔除）⇒ 无一手出处，任何进一步描述都会变成猜 |
| `fastlane/`、`flatpak/` 内容 | **不可考（非放弃）** | 未初始化子模块，工作树里是空目录（§六-14）；本卡只交付"分仓"这一条方法与判据，**不转录上游仓地址以外的信息** |
| ksre `scripts/tl_script/env.py`（249 行）与 `remap.py`（361 行）逐行读 | **放弃主体** | 与本队命题相关的是"需要 identifier 迁移工具"这一结论（§5.4），实现细节属 i18n 域（已有 `docs/facts/translation-family-map.md` 一族）⇒ 避免双写 |
| Android OBB/Play 打包链 | **放弃** | 归 `android-packaging.html`（已判定为存根，【卡1】§十一）与 `00build` 内置包表；本卡只在 `--keep-orphan-rpyc` 的 compile 预热 [SDK:launcher/game/distribute.rpy:1859] 处顺带取一条读数 |
| itch 之外的商店 CLI（`steamcmd` 等） | **不写** | 三份仓里**没有任何此类脚本**，无出处不落字 |

## 八、诚实边界与未证实清单

1. 三方仓全部读数为**静态阅读**，未运行其中任何脚本、未启动引擎（契约 §三.1）⇒ 本卡所有"会/不会"级结论标 ⚠️。
2. `index_files()` / `archives` / `loadable_cache` 是引擎内部对象，非公开 API：8.6.2 文档 117 页里未见于推荐用法。"运行期重扫安全"这一条**未证实**，本卡只报"ksre 这么用且有 try/except 兜底"（`game/nsfw.rpy:192`–`:200`）。
3. `prepare_env.sh` 的 `[ … ]` 缺空格问题按 POSIX/bash 语义推演，**未实机复现**（§六-8）。
4. `${filename##*-}` 与 `directory_name` 字符集风险为**静态推论**：未跑 `distribute` 产出真实文件名验证（§六-6）。
5. ksre 的实际 mod 装载在 iOS/Android 上的可写性差异，未取到一手平台证据（`ANDROID_PUBLIC` 分支只从源码读，`renpy.py:227`、`:240`–`:245`）。
6. 全程未 `git`、未删改任何文件、未改他人原始素材；ksre（MPL-2.0）部分**只写点位与判据、零代码转录**；MIT 两份只吸纳方法。
