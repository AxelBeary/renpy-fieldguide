---
name: renpy-assets
description: "整理 Ren'Py 图片、音频与字体；用于素材导入、命名归类、资源清单和资产声明。可整理文件并生成 assets_map.md、assets.rpy；scan 只报告。剧本演出走 renpy-script，界面走 renpy-ui，只读工程体检走 renpy-deep-scan。"
---

# renpy-assets — Ren'Py 资源整理

> 命名规则考证自 Ren'Py 8.5 官方文档（displaying_images.html / audio.html）。与 [renpy-script](../renpy-script/SKILL.md)（脚本改编）、[renpy-ui](../renpy-ui/SKILL.md)（界面）共用同一套资产契约。

## 何时使用

- 把一堆下载/生成的素材导入 Ren'Py 项目并归位
- 生成或更新资源清单（assets_map.md）、声明文件（assets.rpy）
- 排查"图片显示不出来 / 音频放不出 / 名字撞了"类资源问题

## 标准目录结构（约定）

```
game/
├── assets.rpy          # 资产声明（本技能生成/维护）
├── images/
│   ├── bg/             # 背景：<地点>_<时间>.png，如 dock_night.webp
│   ├── char/<tag>/     # 立绘：char/<角色tag>/<表情>.png，如 char/eileen/happy.png
│   └── ui/             # 界面用图（按钮、边框等，gui/ 由模板占用）
├── audio/
│   ├── (根)            # BGM：theme_*.ogg / amb_*.opus 等
│   └── sfx/            # 音效：door_slam.wav 等
└── fonts/              # 字体（引擎无强制，约定放这里）
```

## 命名硬规则（违者资源"隐身"，违反最频繁）

1. **图像自动名 = 文件名去扩展名强制小写**，子目录名**不**并入。`images/bg/dock_night.png` 自动得到的名字是 `dock_night`，**不是** `bg dock night`。
2. **多词引用名必须显式声明**。脚本里要写 `scene bg dock night`，就必须在 assets.rpy 里有 `image bg dock night = "images/bg/dock_night.png"`（decl 子命令自动生成）。
3. **音频引用名必须能作 Python 变量名**：`door_slam` ✓、`8track` ✗、`my song` ✗。合法名免声明；不合法名必须 `define audio.名 = "路径"`。
4. **同名冲突静默丢失**：去掉大小写/扩展名后同名的文件只有按路径字母序第一个生效——scan 会报 ERROR/WARN。
5. 图像支持 `.jpg .jpeg .png .webp .avif .svg`；音频自动定义支持 `.wav .mp2 .mp3 .ogg .opus .flac` 六格式
   （8.5 源码 00audio.rpy 核实：只按扩展名判定，**不查位深**；“WAV 须 16 位 PCM”是**播放**约束不是自动定义条件）；
   且仅扫描 `audio/` 目录（`config.audio_directory`）。
6. 文件名统一小写+下划线，语义化命名（`bg/school_day.webp` 而非 `未命名1.png`）。例外：文件名本身含空格时可自动得到多词图像名（如 `eileen happy.png` → `eileen happy`），但统一改用下划线+声明的方式更可控。
7. 同名冲突的"生效者"按 **game/ 下相对路径的区分大小写字符串序**（与引擎 `renpy.list_files()` 一致）判定，scan/map 与引擎同序。

## 工具（<本技能目录>/scripts/renpy_assets.py）

```bash
# 1. 体检：命名/格式/重复/位置问题（只报告不改文件；ERROR 影响退出码）
python <本技能目录>/scripts/renpy_assets.py scan <game目录>

# 2. 从实际文件生成 assets_map.md 草稿（renpy-script 契约格式，人工补充状态）
python <本技能目录>/scripts/renpy_assets.py map <game目录> -o <game目录>/../assets_map.md

# 3. 生成/更新资产声明 assets.rpy（多词图像名 + 不合法音频名；--merge 保留旧文件里的人工注释）
python <本技能目录>/scripts/renpy_assets.py decl <game目录> -o <game目录>/assets.rpy --merge
```

## 标准流程

1. **导入归位**：把新素材按标准目录放入 images/bg、images/char/<tag>、audio/sfx 等；语义化重命名（小写下划线）。来源文件名不语义时，根据画面/用途推断命名并在交付说明中列出"推断改名"清单。
2. **体检**：`scan`。ERROR（空文件/音频同名冲突）必须处理；WARN（约定外位置/大写文件名/需声明的音频名）逐条判断。
3. **生成声明**：`decl` 生成 assets.rpy；已有文件时加 `--merge`（保留人工注释行，生成的声明始终重建）。
4. **生成清单**：`map` 生成 assets_map.md；状态列默认 ok/EMPTY，缺的素材标 MISSING 交用户确认。
5. **闭环验证**：用 [renpy-script](../renpy-script/SKILL.md) 的审计脚本核对"脚本引用 ↔ 清单 ↔ 实际文件"三者一致：
   `python <本技能目录>/../renpy-script/scripts/asset_audit.py <game目录> <assets_map.md>`（相对技能根定位，跨安装根不断链）

## 职责边界与坑位补充

- **scan 是盘点+命名约定体检，不做"脚本引用 ↔ 文件"交叉核对**（那是 asset_audit 的职责）；
  排查"脚本里引用的素材找不到"请直接走 asset_audit，别用 scan 的 0 问题当通过。
- **gui/ 不参与自动名/assets_map 体系**：GUI 图按路径在 style/screen 中引用；scan 会单列提示，
  map/decl 不会把它们塞进 sprites 表或生成无效 image 声明。
- **decl --merge 只保留 `#` 注释行，其余整体重建**：若按 renpy-script 的占位策略手写了
  `image x = Solid("#000")` 之类的声明进 assets.rpy，会被 decl 静默抹掉——占位声明请放**独立文件**
  （如 placeholders.rpy），或decl 后自行补回；无备份无 dry-run，动手前先复制一份。
- **假绿灯防护**：game 目录路径打错时 scan/map/decl 现在报 ERROR 并非零退出；但仍建议核对输出里的
  "图像 N、音频 M" 计数是否符合预期（计数为 0 几乎必然是路径错）。
- scan 会对**图像文件名含非 ASCII 字符**报 WARN（ZIP 打包/跨平台风险，官方 lint 亦提示）；
  音频侧非标识符名同理。同 stem 的 .ogg/.wav 并存只会有一个自动定义（按路径序），scan 报 ERROR——
  若项目靠引号全路径引用则不影响运行，但要在交付说明里点明。

## assets_map.md 契约格式（renpy-script 解析器兼容）

```markdown
# assets_map
## backgrounds
| 引用名 | 文件(game/下) | 状态 |
|---|---|---|
| bg dock night | images/bg/dock_night.png | ok |
## sprites
| 引用名 | tag | 文件(game/下) | 状态 |
|---|---|---|---|
| eileen happy | eileen | images/char/eileen/happy.png | ok |
## audio
| 引用名 | 通道 | 文件(game/下) | 状态 |
|---|---|---|---|
| theme_school | music | audio/theme_school.ogg | ok |
```

状态取值：`ok`（文件在）/ `MISSING`（缺，待补）/ `EMPTY`（0 字节坏文件）/ `DUP`（同名冲突的落选者，引擎不会加载）。**引用名列即脚本中使用的名字**——人和 AI 都以此为准。注意验证边界：官方 lint 校验图像路径但不校验音频路径，音频正确性由第 5 步 audit 闭环保证。

## 授权与署名索引（发布合规）

素材来源与授权是发布前的硬合规项，建议单列一张索引表（与 assets_map.md 并行，或作其扩展列），每条素材记 **来源 / 授权类型 / 署名义务**：

| 来源类型 | 授权标注 | 署名义务 |
|---|---|---|
| 免版权 / CC0 库（itch 免费包、CC0 站等） | 记库名 + 条目页 URL；拿不准标「出处待核实」，别默认免署名 | CC0 无义务；CC-BY 须署名作者 + 附许可证 |
| OFL / Apache 字体 | 许可证全文随包进 `game/fonts/<名>-LICENSE.txt` | OFL 须保留版权与许可证声明 |
| 约稿 / 委托原创 | 记「买断」或授权范围 + 合同/存证位置 | 按约定署名画师（未定先占位 `署名待定`，发布前补齐） |
| AI 生成素材 | 记生成工具与模型 | 部分工具服务条款对商用/署名有要求，须核对 |

原则：**授权状态未核实前不标「免版权」**——宁标「出处待核实」也不要假绿灯。

## 打包提示（发布前）

- 资源侧发布清单（封包策略·体积·命名与 `build.classify`/`build.archive` 分工） → 读 [references/release.md](references/release.md)
- 命名卫生（保留名／控制字符／零宽）与 SDK 私有·许可随构建登记 → 细则读 [references/release.md](references/release.md)

资源打包规则在 options.rpy 的 `init python: build.classify(...)`；未匹配文件默认全进 `all`。想排除开发废稿：`build.classify("game/images/raw/**", None)`。档案化用 `build.archive("images", "all")` + classify 到档案名。

- 同名 `image` 声明**静默覆盖、lint 零报**——归位/改名批必须自建同名清点并清旧镜像件，全文见 `references/duplicate-image-names.md`
