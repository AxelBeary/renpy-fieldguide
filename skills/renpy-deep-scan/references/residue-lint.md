# 演出残留六查（起而未止／跨场未清）

触发条件：怀疑上一场的幕、相机、音乐、粒子、循环视频、浮动文字留到了下一场；或审计要判断场景切换处有没有清场动作。
适用范围：Ren'Py 8.x；引擎侧结论一手锚 8.5.3 官方文档与本机 SDK 源码，跨大版本需复测。
失效条件：引擎清场语义变更（`scene`／`camera`／`movie` 通道任一改动）即失效 ｜ 复核到期：绑 SDK 8.5.3。

## 先判这条：本维在本项目里成不成立

- 前提：**章节／场景有固定推进序**。网状分支、可乱序进入、或"关卡自选"式项目里，整维一律降级为提示级，不得报高危。
- 依据来自同类商业 AVG 编辑器的设计：它的"跨章连续性警告"在说明里就把非线性排期整段排除，原文末句
  `Advanced Scheduling never shows these warnings because chapters have no fixed order.`
- 那一维在厂商侧只是**编辑器内可开关的警告**（同页另有开关串与"高级排期下不可用"串），不是构建期硬错误
  ⇒ 我方对应物同样只写"提示／疑似"，不抬成高危。
- 厂商侧明细只有六项（逐条枚举齐；同一区间里 `variable` 零命中）：
  Curtain Still Closed／Camera Not Reset／Music Still Playing／Particles Still Visible／Looping Video Still Playing／Floating Text Still Visible。
  ⛔ **不得声称厂商有第七查**，也不得把下面"可选自拟项"挂厂商背书。

## 六查（每条＝跑什么／什么算红／Ren'Py 侧对应物）

### 1 幕／遮罩层仍开或仍关

- 跑什么：把遮罩类 `show`（tag 为 `black`／`white`，或名字含 mask／curtain／cover／wipe，或行内含 `Solid(`）与同 tag 的 `hide`、同层 `scene` 配对。
- 什么算红：一个 label 内起了幕，到该 label 末既没 `hide` 也没同层 `scene`，且紧接的下一处入口 label 不以 `scene` 开演。
- 引擎侧：`scene` 只清它自己那一层——`The scene statement removes all displayables from a layer` [DOC:displaying_images.html]；
  所以挂在 master 层的遮罩多半会被下一场顺手清掉，**挂在 screens／自定义 overlay 层上的遮罩不受 master 层 `scene` 影响** ⇒ 真有残留，优先怀疑非 master 层。
- 厂商侧对这一维的分档比一条更细：整屏幕、上下黑边、左右黑边、四边全黑四种形态各有一条提示串 ⇒ 我方报残留时也带上"哪种幕形"，别只写"幕没关"。

### 2 相机／整层变换未复位

- 跑什么：找 `camera at <变换>` 与 `camera :`（含 ATL 块），回看同一 label 内或后续有没有**裸 `camera`** 收尾。
- 什么算红：设过 `camera` 变换后到 label 末没有裸 `camera`，后续 label 直接开演——画面会整层带着位移／缩放／翻转进下一场。
- 引擎侧一手口径：`camera` 的变换**不会被 `scene` 清掉**。文档给的差异表原话是
  `Camera propagates transform state, while show layer resets transform state.`
  `The transforms applied with show layer are cleared at the next scene statement, while camera transforms last until explicitly cleared.` [DOC:displaying_images.html]
  复位手段就是同页给的 `To stop applying transforms to the layer, use: camera`。
- ⚠ 别按 `reset` 语句找复位点：8.5.3 的 113 页文档全文 `reset` 语句形态零命中（同批阳性对照 `Show Statement` 命中 12 页，通道有灵敏度），`camera` 语句实现里也是写死 `reset=False` [SDK:renpy/ast.py]。

### 3 音乐／环境音跨场漏停

- 跑什么：`play music`／`play sound`／`play <自定义通道>` 与 `queue music` 记为起，`stop <同名通道>` 记为止。
- 什么算红：label 内起播某通道、label 末未 `stop`，且下一场不接同名播放；带 `loop` 的优先算红（会一直放）。
- 引擎侧：`stop` 语句就是通道级收尾——`The stop statement begins with the keyword stop, followed by the name of a channel to stop sound on.` [DOC:audio.html]；函数级用 `renpy.music.stop(channel=...)`。
- 与步骤 5 的既有分工别混：`play music "x.ogg"` 指向缺失文件 lint 会报，但**函数级** `$ renpy.music.play(...)` 与动态拼接的文件名 lint 不查 ⇒ 起播写成函数调用时，本查只能靠人工核对引用点。

### 4 粒子／动态背景未清

- 跑什么：`show` 出去的持续重绘对象（内置 `Particles()`／`SnowBlossom()`／`Movie()`，名单可在 [SDK:renpy/pyanalysis.py] 的显示对象表里核对）与其 `hide`／`scene` 配对。
- 什么算红：起了自己续帧的对象且同一 label 内没关掉；或只 `hide` 了别的 tag（这类对象常挂在独立 tag 上，`hide` 主立绘不会顺手带走它）。
- 引擎侧提醒（本技能既有口径）：Ren'Py 默认"有变化才重绘"，续帧对象一旦挂上就一直画 ⇒ 不 `hide` 就不会自己消失。

### 5 循环视频未停

- 跑什么：带 `loop` 的视频对象（`Movie(..., loop=True)`，参数表见 [DOC:movie.html]）的 `show`／`hide` 配对；另查有没有停 `movie` 通道的收尾。
- 什么算红：`show expression Movie(...)` 起循环，label 末既无 `hide`，也没有 `renpy.music.stop(channel="movie")` 一类的通道收尾。
- 引擎侧：视频音频挂在名为 `movie` 的通道上，引擎内部收尾用的就是这个调用 [SDK:renpy/display/video.py]。
- ⚠ **不要按 `play movie`／`stop movie` 语句去找**：8.5.3 四通道核对（`renpy/ast.py` 语句类清单／`common/` 的 `.rpy`／文档全页去标签／文档原始 HTML）均未证其存在，
  而同通道阳性对照 `play music` 在 `renpy/common/000statements.rpy` 与文档里各有命中 ⇒ 该形态按**未证实**处理，写进报告就是假判据。

### 6 浮动文字未消

- 跑什么：`show text "…"` 记为起，`hide text` 记为止；NVL 段落另看页末有没有 `nvl clear`。
- 什么算红：`show text` 后同一 label 内无 `hide text`；或 NVL 连续堆块却不写 `nvl clear`（文字会顶出屏幕下沿）。
- 引擎侧一手示例：`show text "Hello, World" at truecenter with dissolve` 后跟 `pause 1` 再 `hide text with dissolve` [DOC:text.html]；
  NVL 分页口径 `To break the script into pages, include an nvl clear statement after each page.` [DOC:nvl_mode.html]

## 可选自拟项（🔧作者建议，无厂商依据，命中必须人工判定）

- 分支两侧变量不对称：`menu` 各分支 set 的 flag 有一条没 set 或没有 `default` 声明。
- ⚠ 这一条与步骤 5 已经管的"flag 是否有 `default`、后续是否正确消费"**重叠**，因此不升格为第七查；
  引用它时只能说"我方自拟"，厂商六项名单里没有它。

## 自动部分与跑法

- 跑什么：`python scripts/check_resources.py <项目根>/game`，其中"演出残留六查"段就是第 1–6 条的起／止配对（启发式，误报需人工复核）。
- 看什么：每条命中带维度名＋文件＋行号＋起／止两侧中缺失的那一侧；报告里按提示级与疑似级分档。
- 什么算红：同一 label 内起而未止 ⇒ 提示级；要跨 label 才能确认（得看下一处入口是否清场）⇒ 疑似级并写明验证方式。
- **零命中不等于干净**：脚本内置 `--selftest`（六个"起而未止"反例夹具＋一个干净夹具），
  自检不绿就不允许写"确实没有"——规则写成死代码时报告也是零命中，那是本维最坏的假绿灯。
