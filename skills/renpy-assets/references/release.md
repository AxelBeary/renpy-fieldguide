# release.md — 资源视角的发布前处理（命名 / 体积 / 封包策略）

> `renpy-assets` 技能库房节。管**资源侧**在"打包发布"这一步该做的处理与选型：命名合规收尾、体积/格式取舍、`build.classify`/`build.archive` 封包策略。
> **职责边界（先划清，避免与既有资产双写）**：
> - 封包的"**装没装/独立可选包**"语义（三档建位-覆盖-对账、补丁目录分类、空归档不生成的**取证判据用途**）→ 归 `techniques/save--内容补丁装没装用文件是否参与编译表达-init三档建位覆盖对账-build-archive-classify出独立封包.md`；**本节只讲发布时的资源封包选型，不复述那套装没装机制**。
> - `progressive_download.txt` / 更新器 / 大文件下载分发 → 归 **L-KSRE-CI**（`docs/facts/mod-and-ci-publish-facts.md`）与 `docs/facts/updater-distribution-facts.md`；**本文件一律不复述、不认领**。
> - 同名"哪份生效"的确定序判据 → `references/duplicate-image-names.md` + `techniques/engine--文件访问读侧族…`（`renpy.list_files()` 与 scan 同口径）。
> - `.rpa` 只是混淆不是加密、封包≠受信任 → `techniques/tooling--包安全执行面…`（发布侧只需知道：rpa 挡"随手提取"，不挡"愿意解包"，别在合规说明里把它当加密）。

## 1. 发布前资源卫生（先过 `scan`，再谈封包）

发布前用 `scripts/renpy_assets.py scan <game目录>` 收口命名侧遗留（细则见 [SKILL.md](../SKILL.md) 命名硬规则）：

- **同名冲突必须清零**：去大小写/扩展名后同名的图像/音频，只有按 `game/` 相对路径字符串序第一个生效，其余**静默丢失、lint 零报**。批处理归位/改名后**务必清旧镜像件**（`duplicate-image-names.md`）。
- **非 ASCII 文件名**：scan 报 WARN——ZIP 打包与跨平台（macOS NFD / Windows NFC）下 decompose 后字节序不同，可能"本地好好的、别人机上找不到"。发布前统一转小写下划线 ASCII。
- **同 stem 的 `.ogg`/`.wav` 并存**：只会有一个自动定义（按路径序），scan 报 ERROR；若全工程靠引号全路径引用则运行不受影响，但要在交付说明里点明。
- **音频名合法性**：作自动定义时须是合法 Python 标识符（`8track`/`my song` ✗）；不合法的要么改名，要么显式 `define audio.名 = "路径"` 再发。

## 2. 体积与格式（发布包大小的主要杠杆）

| 类别 | 发布建议 | 依据 / 注意 |
|---|---|---|
| 背景/大立绘 | 优先 `.webp`；`.avif` 更新但压缩更狠（引擎 8.x 支持 `.jpg .jpeg .png .webp .avif .svg`） | 自动名只按扩展名判定；老引擎/老平台可能不认新格式，跨版本分发前先确认目标 SDK |
| 需透明的立绘/UI | `.png`（webp 也支持 alpha，但兼容性保守时用 png） | — |
| BGM/长音频 | `.ogg`（引擎自动定义六格式 `.wav .mp2 .mp3 .ogg .opus .flac`，仅扫 `audio/` 即 `config.audio_directory`） | "WAV 须 16 位 PCM" 是**播放**约束、不是自动定义条件（8.5 源码 00audio.rpy 核实：只按扩展名判定不查位深）；发布体积首选压缩格式，别留 `.wav` |
| 音效短文件 | 短 `.ogg`/`.opus` | 循环点与淡入行为见 `techniques/audio--*`（L-AUDIO 队领地，本节不展开） |

> **图像体积坑**：发布前若要批量核各图真实像素尺寸（例如防"声明 1920×1080 实为 4K 原图"撑爆包），用 `renpy.image_size()`——但它**不走 image cache、逐张解压、官方明写可能很慢**，只放在**离线批处理**里，别塞渲染热路径（详见 `techniques/engine--文件访问读侧族…`）。

## 3. 封包策略（`build.classify` / `build.archive`，资源侧选型）

写在建工程配置（`options.rpy` 一类）的 `init python:` 里。官方语义（✅ [DOC:build.html]）：

- **匹配是"从头到尾、第一个命中的 pattern 生效"**——**即使后面有更具体的 pattern 也不回头**（`*` 跨不了目录分隔符，`**` 跨一切）。⇒ 想"整体归档 + 个别例外"，**例外那条 `build.classify` 必须写在总规则之前**。
- **未匹配的文件默认进 `all`**（进所有包与 Android 构建）。想**排除开发废稿**：`build.classify("game/images/raw/**", None)`。
- 默认已声明一个 `archive` 归档 → 打进 `archive.rpa`；`build.archive(name, file_list='all')` 可再声明新归档，然后把文件 `classify` 到该归档名。
- **空归档不会生成**（官方明写）——某归档这一趟没匹配到任何文件，产物里就不出现它（不是报错）。
- 官方示例的**资源侧分档**：

```renpy
init python:
    build.archive("scripts", "all")   # 脚本单独一档（含 .rpyc，见下方 old-game 坑）
    build.archive("images",  "all")   # 图像单独一档
    build.classify("game/**.rpy",  "scripts")
    build.classify("game/**.rpyc", "scripts")
    build.classify("game/**.jpg",  "images")
    build.classify("game/**.png",  "images")
    build.classify("game/images/raw/**", None)   # 排除废稿（须排在**总规则无关位置，None 也吃 first-match-wins）
```

**分档的理由（资源侧视角）**：把大体积图像单独成一个 `.rpa`，便于——
- 只换素材不动脚本时，脚本归档字节不变、便于差异分发/校验；
- 平台/体积限制下按需取舍；
- 与 `save--内容补丁装没装…` 的"可选包"选型正交：那是**内容装没装**（补丁目录整体分类），这里是**主包内资源怎么切档**。两者可在同一 `options.rpy` 共存，判据各管各层。

### 3.1 保留 open 文件 vs 全归档（官方劝"三思"）

[DOC:build.html] 原文：**"Please think twice about archiving your game. Keeping files open will help others run your game on future platforms – platforms that may not exist until after you're gone."**
⇒ 本仓立场（🔧 作者建议）：**面向长期留存/模组友好/取证可读性的发布，优先保留未归档的 `game/` 明文资源**（图/音/脚本裸放在 `game/` 下），把 `.rpa` 当**体积与防"随手提取"**的手段、不当存档格式。只有确要压缩分发或轻度防盗时才整体归档。

### 3.2 `.rpyc` 与 old-game 目录（封脚本档时的硬关联）

[DOC:build.html]（The Old-game Directory 节）：`.rpyc` 不只编译产物，还**存着每句对话/场景的唯一 ID，存档依赖这些 ID**；改 `.rpy` 后引擎在启动时更新/新建 `.rpyc`。多次发行（early access / Patreon / 多人协作）时，`.rpy` 改动可能让**老存档对不上**。⇒ 若把 `game/**.rpyc` 分类进 `scripts` 归档（如上例），须与**存档兼容策略**一起想——这已越出资源侧，落到 `techniques/save--*` 与更新器域（L-KSRE-CI），
本节只登记"封脚本档 = 连存档依赖一起封"这条提醒。

## 4. 发布检查单（资源侧，勾选式）

- [ ] `scan` ERROR=0（同名/空文件）、WARN 逐条判（非 ASCII、约定外位置、需声明音频名）
- [ ] 同名旧镜像件已清（`duplicate-image-names.md` 口径）
- [ ] 大体积资源用压缩格式（背景 webp/avif、音频 ogg/opus），`.wav`/4K 原图不留进发布包
- [ ] 封包规则按 first-match-wins 排序，例外在总规则前；开发废稿 `classify(..., None)` 已排除
- [ ] 授权索引表已补齐（来源/授权/署名，[SKILL.md] 授权节；**授权未核实前不标"免版权"**）
- [ ] 若要差异分发/补丁包：封包选型对照 `save--内容补丁装没装…`，本文件不重复其机制
- [ ] `progressive_download.txt` / 更新器 / 平台内购：**不在本文件**，转 L-KSRE-CI

## 5. 出处

- ✅ 一手（官方 [DOC:build.html]）：`build.classify(pattern, file_list)` 与 `build.archive(name, file_list='all')` 签名；"first match takes precedence（即使后面更具体的 pattern 也不回头）"；`*` 不跨目录分隔符、`**` 跨一切、匹配带/不带前导 `/` 各试一次；默认六类 file list（all/linux/mac/windows/renpy/android）+ 默认 `archive`→`archive.rpa`；
  - "If an archive file is empty, it will not be built"；官方 scripts/images 分档示例；"think twice about archiving…keeping files open…"原文；The Old-game Directory 节"`.rpyc` 存对话/场景唯一 ID、存档依赖"。
- 一手（本机 8.5.3 源码级，转引自本域既有卡，不复述）：图像自动名/`config.audio_directory`/非 ASCII WARN 见 [SKILL.md] 与 `references/duplicate-image-names.md`；`renpy.image_size` 不走缓存、`renpy.list_files` 跳 `saves/` 且确定序见 `techniques/engine--文件访问读侧族…`。
- 交叉指针：`techniques/save--内容补丁装没装…`（封包装没装语义，正交）、`techniques/tooling--包安全执行面…`（`.rpa` 非加密）、`techniques/engine--文件访问读侧族…`（发布前枚举/核图）、`docs/facts/updater-distribution-facts.md` 与 L-KSRE-CI 的 `mod-and-ci-publish-facts.md`（更新器/下载/CI，**本文件不复述**）。

## 6. 验证状态

- ✅ 一手（文档）：第 3 节所有 `build.classify`/`build.archive` 语义、示例、"空归档不生成"、"think twice"、old-game `.rpyc` 存 ID——均在 [DOC:build.html] 读到原文。
- ⚠️ 存疑（未实机）：分档归档后差异分发/校验的实际字节稳定性、`classify(..., None)` 与总规则的 first-match-wins 交互在具体工程里的排除效果——并行期未跑构建（`build` 动作属引擎/launcher 域，§三.1），待主代理收口坐实。
- ❓ 未证实：`.avif` 在低一版 SDK / 旧移动平台的解码可用性（本节按 8.x 支持列表写，跨版本前须实机）。

## 7. 反例 / 坑

- **把例外 `build.classify` 写在总规则之后**：first-match-wins，例外永不生效（官方明说更具体的后置 pattern 也不回头）。
- **指望 `.rpa` 加密内容**：RPA 是索引 XOR 混淆，穿归档即可取；对外合规说明别写"资源已加密"（见 `tooling--包安全执行面…`）。
- **封脚本档却不管存档兼容**：`game/**.rpyc` 进档同时封进了"存档依赖的对话 ID"，改脚本发新版前要对齐 save/old-game 策略。
- **发布包里留同名旧件 / 非 ASCII 名 / 4K 原图 / `.wav`**：分别对应"静默丢失""跨平台找不到""体积爆炸""没压缩"——`scan` 与第 4 节检查单就是拦这个。
- **在本文件里写 `progressive_download.txt`/更新器细节**：越界到 L-KSRE-CI 领地，只指路不复述。

## 8. 升级条件

- 主代理收口实机跑一次 `build`（沙盒夹具），验证分档归档、`classify(...,None)` 排除、空归档不生成三点的实际产物形态，把 ⚠️ 升 ✅。
- 若资源侧发布项膨胀，考虑把"封包选型"单拆一张 `techniques/asset--*.md`；当前体量留在本库房节即可。
- 与 L-KSRE-CI 的 `mod-and-ci-publish-facts.md` 对表后，若出现"本地封包 ↔ 远端下载"选型矩阵，把第 3 节末尾的"正交"关系升级成互指的选型决策表（不复述对方内容）。

## 9. 引擎私有 SDK 与许可随构建登记

> 上游参照：同代商业引擎编辑器对运行时 SDK 与字体许可的处理（本批静态只读复算，锚点见批次台账）。下面只写**判据**，不复述其实现。

- **引擎私有 SDK／运行时核心不复制进工程**：工程侧只记**版本与指纹**，并在导入时**主动清理历史遗留副本**——旧版 Core 残件混进发布包是"本地好好的、别人机上行为不对"的一条成因。我方对应物＝Live2D Cubism Core 一类运行时件；**版本要求本身见 `renpy-script` 的 staging-syntax §11 与本技能既有事实，此处不复述**，本节只定"东西放哪、工程里记什么"。
- **字体／素材许可声明随构建产物一并登记**：许可件（OFL／Apache 之类）在构建时被一并带上，并留下一条"已登记哪些字体文件、许可声明已随包"的可核对结果；发布前须能在门面的**授权与署名索引**（[SKILL.md](../SKILL.md) 那节）里逐条对上，对不上就按"出处待核实"处理，不默认免署名。
- **`assets_map.md` 增设"许可声明文件"一列：人工登记，不由 `scan` 生成**（🔧作者建议）。判据只到"发布前逐条核对得起来"这一层，**不得**写成可自动核验的指标——许可是否真随构建落包是**流程约束**，现有 `scripts/renpy_assets.py` 的 scan 从文件字节判不出这件事，硬让它出一个字段只会造出"显示已登记、其实没进包"的假绿。
- **命名与不可见字符卫生只管名字侧**：项目名／章节名／片段名／文件名／路径要过"保留名＋控制字符＋零宽与双向码点"这道闸；**正文里的零宽空格是合法的换行手段，不得误报**（正文侧只报点、不自动删）。**判据全文与实现不在这里**：单向指向 `ship-gate`（发布包内容卫生），本节只说"资源名字为什么要过这道闸"——名字会进包、进脚本引用、跨机器解压，一个保留名或一个零宽字符就能让文件在别人的机器上"存在但取不到"，而这类问题在打包日志里通常**不报错**。

状态：✅ 一手（上述四条判据均有本批原文直据，锚点在批次台账）；🔧 本节第 3 条「契约表加列」是我方自加约束，未跑通具体工程；❓ 未证实：许可声明随构建落包在 Ren'Py 构建产物里的**实际呈现位置**（未跑 build 验证，与第 6 节 ⚠️ 存疑同源）。
