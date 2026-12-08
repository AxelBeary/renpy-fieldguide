# Ren'Py 发行 CI 的四类静默假绿源与逐项闸门

## 适用场景

给 Ren'Py 项目搭或审"构建 → 上传商店/网页"的流水线（GitHub Actions、Woodpecker、自托管 runner 皆适用），
以及**对别人的发行 CI 做取证**（不跑游戏、不出包，只判断"这条流水线到底拦住了什么"）。

不适用于：本地手工点启动器打包（那条路有人看着，不存在假绿）；纯 lint 执行姿势（见
`engine--renpy-exe-不吃-lint-参数必须用内置-python-跑-renpy-py.md` 与 `engine--lint-跑前必须清缓存且空输出不等于通过.md`，本卡不重复）。

## 做法

四类假绿源，每类给"现象 → 判据 → 闸门写法"。

**① 门禁性假绿：step 存在 ≠ 会拦。**

- 现象：CI 里有 lint step 且是绿的，但报告里根本没有内容问题——因为流水线显式声明了"失败不拦"。
- 判据：读 CI 定义找三种逃逸口——`failure: ignore`（Woodpecker）、`continue-on-error:` / `|| true`（Actions）、
  以及**没给 `--error-code`**（官方语义：无错退 0、有错退 1，缺它 lint 一律退 0）。
- 闸门写法：门禁步必须同时满足 `--error-code` 存在 **且** 无 ignore/continue-on-error；审别人流水线时，
  在事实里逐条标"此项非门禁"，不要写"该项目已上 lint 门禁"。
- 加分判据：`--no-orphan-tl` 会让孤儿译块**整类不进报告**，于是"报告干净"与"没有孤儿"是两件事；
  官方 lint 的全部可选参数就 7 个（`filename`、`--error-code`、`--no-orphan-tl`、`--reserved-parameters`、
  `--by-character`、`--check-unclosed-tags`、`--all-problems`）[SDK:renpy/lint.py:1074]–[SDK:renpy/lint.py:1101]，
  超出这 7 个的旗标名一律先证再写。

**② 环境性假绿：web / mac / linux 三条产物线各有"缺了就退化成别的东西"的前提。**

- `web_build` 在没装 web 支持组件时直接 `SystemExit`（不是警告）[SDK:launcher/game/web.rpy:605]–[SDK:launcher/game/web.rpy:606]
  ⇒ 闸门：CI 的 SDK 安装步必须显式带上 web 组件（例：`with: web: true`），并把"产物目录里有 index.html"做成硬断言，
  而不是只看 step 绿。
- 冒烟验收（可直接抄）：用静态服务器起产物再断言 URL 可达（`python -m http.server --directory web` + 一次页面测试）
  ⇒ 判据：**"能被静态服务器打开"才是 web 发行的最小验收**，包打出来 ≠ 能跑。
- mac 线：公证在引擎外做，发行侧只有接收成品的旗标 `--macapp <path to a signed and notarized mac app>`
  [SDK:launcher/game/distribute.rpy:1815] ⇒ 判据：任何"CI 里让引擎自己 notarize"的写法失实。
- linux 线：可执行位靠**名字数组**驱动而非 zip 权限位（`set_xbit()` 用 `chmod 0o755`，失败才抛
  [SDK:renpy/update/update.py:623]–[SDK:renpy/update/update.py:633]；打包侧 `xbit_patterns` 只列 `**.sh` 与
  `lib/py*-linux-*/*`、`lib/py*-mac-*/*` [SDK:renpy/common/00build.rpy:311]）
  ⇒ 闸门：CI 里**不要**在 Windows 上解包再压回 zip（官方明文警告会破坏权限 [DOC:build.html]），
  要改产物就重跑构建。

**③ 命名性假绿：按文件名后段路由，却假设了引擎的拼名规则。**

- 引擎事实：发行物名 = `base_name + "-" + variant` [+ 扩展名] [SDK:launcher/game/distribute.rpy:1501]，
  `base_name` 取 `build.directory_name`（默认空串 [SDK:renpy/common/00build.rpy:440]）[SDK:launcher/game/distribute.rpy:627]，
  入口只禁**空格/冒号/分号**、不禁连字符 [SDK:launcher/game/distribute.rpy:631]。
- 真实写法与风险：某 MIT 模板用 shell 展开 `${filename##*-}`（剥到**最后一个**连字符）把
  `xxx-1.2.3-linux.tar.bz2` 规整成 `linux.tar.bz2` 再喂 butler；一旦 `directory_name` 末端自带 `-`（`-beta2`、`-gog`），
  剥出来就是错名。
- 闸门写法：**用显式后缀匹配代替通配剥名**（`case "$f" in *-linux.tar.bz2) … esac`），
  并在上传步前加"每个通道文件必须存在"的断言；把通道名硬编成与引擎默认映射一致的一张表
  （`build.itch_channels` 默认映射 [DOC:build.html]，包名回落内置包表 [SDK:renpy/common/00build.rpy:421]–[SDK:renpy/common/00build.rpy:432]）。

**④ 版本性假绿：版本号有多份副本，只有一份被自动回写。**

- 引擎事实：更新器判新旧**只做等值比较**，没有 semver 排序 [SDK:renpy/common/00updater.rpy:1030]；
  它读的是服务端 `updates.json` 与本地账本里的 `version` 字段（【卡1】`docs/facts/updater-distribution-facts.md` §〇-1、§六）。
- 两派做法（都可抄，但要补一致性闸）：
  - 标记法：release-please 靠行尾注释标记定位回写点（`# x-release-please-version`），配置里 `extra-files` 列项目文件，
    另有 manifest 与 `version.txt` **各自再存一份** ⇒ 三处冗余、只有一处自动回写。
  - 占位法：CI 里把上个 tag 的 PATCH+1 拼出三个形态（人读 / 游戏内 / 纯数字），`sed` 注入脚本里一个 `0.0.0-localbuild` 占位符。
- 闸门写法：**构建开始前加一步一致性断言**（比较 `config.version` 与上传用的 `version.txt`/manifest/注入值），
  不一致直接红；否则"更新器认为的当前版本"与"商店显示的版本"会静默分叉。

**取证时的通用读法（不出游戏也能判）**：先看 CI 定义有没有 ①的三种逃逸口 → 再看产物清单有没有 ②的硬断言 →
再看上传步是不是按名字后段路由 → 最后跑一遍"版本号三处是否一致"。四条都没踩到才算真绿。

## 出处

- 引擎一手回读：[SDK:renpy/lint.py:1074]、[SDK:renpy/lint.py:1106]–[SDK:renpy/lint.py:1112]（`sys.stdout` 重定向与报告首行带 U+FEFF BOM）、
  [SDK:launcher/game/web.rpy:605]、[SDK:launcher/game/distribute.rpy:627]、[SDK:launcher/game/distribute.rpy:631]、
  [SDK:launcher/game/distribute.rpy:1501]、[SDK:launcher/game/distribute.rpy:1796]–[SDK:launcher/game/distribute.rpy:1802]
  （`TextReporter` 用 `\r` 刷新进度 ⇒ CI 日志里打包进度常塌成一行的原因）、[SDK:launcher/game/distribute.rpy:1815]、
  [SDK:renpy/common/00build.rpy:311]、[SDK:renpy/common/00build.rpy:421]、[SDK:renpy/update/update.py:623]、
  [SDK:renpy/arguments.py:351]–[SDK:renpy/arguments.py:353]（不要求 display 时引擎自己 `setdefault` SDL dummy）、
  [SDK:renpy/arguments.py:285]（`register_command` 是 CLI 唯一扩展点）、[DOC:build.html]、[DOC:cli.html]
- 三方开源件（只吸纳方法，均只读）：GitHub Actions 模板仓 `renpy-template`（MIT）的 `build.yml`、`release-please.yml`；
  Woodpecker 项目 `ksre`（MPL-2.0，只读思路、本卡不复述其代码）的 `.woodpecker/lint.yaml`（`failure: ignore`）、`build.yaml`、`release.yaml`
- 本批事实卡：`docs/facts/updater-distribution-facts.md`（【卡1】）§〇、§十、§十一；
  `docs/facts/mod-loading-and-multilang-layout.md`（【卡2】）§六 1–8 条

## 验证状态

⚠️ **全部为静态读数**，本并行期禁启引擎（契约 §三.1），未跑任何构建或上传步。
已核实的是"源码里这些分支/旗标/字符串确实存在"（一手回读，含行号），以及"三方仓里确实这样写"（直接读到）。
未证实的：各闸门在真实 runner 上的退码行为、`${filename##*-}` 在具体版本串下的实际剥名结果、
`failure: ignore` 在所用 CI 版本上的确切语义（读自该仓 yaml 原文，未对照上游文档版本锁定）。
✅ 阳性对照（证明本卡的负证据通道有灵敏度，不是"没搜到就说无"）：
`--error-code`、`--no-orphan-tl`、`--destination`/`--dest`（同义别名）、`register_command`、`xbit_patterns` 五名同轮扫描全部命中。

## 反例

- **不要**把"CI 里没有红"读成"项目 lint 通过"——先查 `failure: ignore` / `continue-on-error` / 缺 `--error-code`。
- **不要**用 `renpy.exe` 的零输出去判绿（见姊妹卡 `engine--renpy-exe-不吃-lint-参数必须用内置-python-跑-renpy-py.md`，本卡不重做那条）。
- **不要**自造 lint 旗标名或 SDK 路径写法：超出【卡2】§六-4 那 7 个之外的名字，一律先四通道证再写。
- **不要**在 Windows 上解包 mac/linux 发行物再压回，也不要指望 zip 权限位保住 `.sh` 可执行。
- **不要**把 `--dest` 与 `--destination` 当成两个不同旗标写进文档（本队一度误判，回读 `add_argument` 后订正：同义别名）。
- **不要**看到 `web_build` 失败就去改构建脚本——先确认 SDK 装了 web 支持组件。

## 升级条件

- 攒到**实机跑过**的流水线读数（真实退码、真实产物文件名、真实 butler/itch 通道行为）后，本卡应升为
  `renpy-ci` 技能，并把【卡2】§六 的 14 条方法合并成"参考实现清单"。
- 若本仓要真的上发行 CI，则应新建 `scripts/` 闸门脚本做本文四问的静态检查（读 CI 定义 + 读产物清单），
  与既有 `scripts/check_anchor_refs.ps1` 同形（只报告、不改文件）。
- 与 `docs/facts/powershell-silent-failure-pitfalls.md` 存在交叠（同属"静默失败"家族）：
  若后续有第二份发行 CI 事实进来，应把"Windows 侧重定向/捕获陷阱"统一归那张卡，本卡只留 Ren'Py 专属判据。
