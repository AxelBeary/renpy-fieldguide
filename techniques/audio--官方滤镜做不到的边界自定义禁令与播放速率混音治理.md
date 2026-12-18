# 官方音频滤镜的边界：写死"不许自定义滤镜类"、无播放速率/变调/混音总线治理——这三类需求官方 API 结构性做不到，只能走思路侧的预渲染/自研载体

## 适用场景

- 已经读完滤镜卡那 17 个类（8.6.2；8.5.3 为 16 个），仍要判断"我想倍速/变调/响度归一/给 BGM 做侧链 ducking，官方滤镜能不能凑出来" —— 本卡给**一手边界**：哪些是引擎明写做不到、哪些是 17 类语义够不着。
- 要给"官方做不到"的需求选实现路线（是预处理音频文件、还是自研一个 `AudioData` 子类）——本卡给**判断标准**：官方滤镜是"运行时通道级 DSP，且不可扩类"，凡是要改**素材本身属性**（速率/响度）或**动态混音**的，都不该指望 filter 层。
- 想避免踩坑：把 Comb/Delay/Reverb 对象跨通道复用、或没算到"滤镜激活时会自动补 2s 静音"。

不适用：17 类各自的参数与挂载链（见 `audio--音频滤镜16类与set_audio_filter挂载链换滤交叉淡入语义`）；web 端能力缺口与源码在位性（见 `audio--web音频滤镜走WebAudio图与滤镜源码在位性四通道`）；音量/混音 Action 机制（见 `audio--音量条混音Action族00action_audio与三级音量链机制`）。

## 做法

### 一、最硬的一条：官方**禁止自定义滤镜类**（一手 · 文档写死）

`audio_filters.html` 在"Audio Filters"节列出 17 类之前（8.5.3 为 16 类）有一句原文：

> "Apart from that, the audio filters consist of the following classes. **It's not possible to define your own, for performance reasons.**"

⇒ 判据落点：滤镜不是"开放插件点"，是**封闭枚举的 17 个原生 DSP 核（8.6.2；8.5.3 为 16 个）**。任何"我想加一个 AudioSpeed 滤波器 / AudioLoudness 滤波器 / 自定义卷积混响"的诉求，**在 filter 这一层没有入口**——不能 subclass、不能注册新构造器。凡是声称"用官方音频滤镜实现 X"而 X 不在这 17 类语义内的，都要先怀疑。（`[DOC:audio_filters.html]`）

### 二、17 类够不着的能力面：播放速率 / 变调 / 时间伸缩（一手核：无此类、无此机制）

- 17 类清单（Allpass/Bandpass/Comb/Delay/Gain/Highpass/Highshelf/Lowpass/Lowshelf/Mix/Multiply/Notch/Null/Peaking/Reverb/Sequence/WetDry）里**没有任何一个改播放速率、音高或做时间伸缩**：
  - `Delay` 只加**延迟**（几秒后叠回），不改采样读取速度 → 不是倍速；
  - `Gain(db)` / `Multiply(factor)` 是**静态增益**（`Gain(db)` 定 dB、`Multiply` 乘因子，`GainNode` 那类），不是响度归一，也不动时长；
  - `Comb`/`Reverb` 是染色，不是变速。
- **机制侧一手佐证**：`rg -i "def.*(rate|speed|pitch|tempo|stretch)|playback.?rate|time.?stretch" <RenPySDK>\renpy\audio\*.py` → **0 命中**（8.6.2 语料重跑同一 regex 仍 0）。即整个音频 Python 层没有"播放速率/音高"这一参数面可挂。
- 结论：**倍速播放、变调（不改时长/改时长两种都要）在官方运行时 API 结构上做不到**。上游长期有"控制音频播放速度"的功能请求，说明官方至今未内建（属外部线索、本批未联网核实 → 记 ❓，不作为 SDK 事实）。
- **思路侧（非一手，只学方向，不可当硬引用）**：社区里那一类"AudioSpeed"式的做法，其可行形态是**在素材加载期把变速/变调结果预处理进音频数据**（即针对 `AudioData` 层面做重采样/伸缩后再交给播放），而**不是**在通道上挂 filter。要点是：**改素材属性 ≠ 改滤镜**。

### 三、混音总线治理：官方只有"静态三级相乘音量"，没有动态处理（一手核：无 duck/压缩/限幅/归一）

- 官方 mixer 模型 = `chan_volume × mixer_volume × main_volume` 三级**静态相乘**（`audio.py:500`–513，见音量条卡），外加 mute 独立判定。
- **机制侧一手佐证**：`rg -i "duck|sidechain|compressor|limiter|normali[sz]e|loudnorm" <RenPySDK>\renpy\audio\*.py` → **0 命中**（8.6.2 语料重跑同一 regex 仍 0；唯一命中的 `busy` 是通道忙查询 `webaudio.py:362`，与"总线 bus"无关）。
- ⇒ **官方无侧链 ducking（说话时压低 BGM）、无压缩/限幅、无形似响度归一的动态处理**。17 类里最接近"总线"的 `Mix`/`Multiply` 也只是**并联求和 / 定增益**，没有"依据一路信号去调制另一路"的能力。
- 常见"语音自动压低背景音乐"这种需求，官方只能靠**脚本手动** `renpy.music.set_volume(..., channel="music")` 在 voice 起停时切换（本质是应用层自己拼二阶音量包络），**没有引擎内建的 sidechain**。
- **思路侧（非一手）**：① 离线用 ffmpeg `loudnorm`（EBU R128）在渲染阶段把素材响度对齐——归一化属于**素材预处理**，落在"二、"同一条判据（改素材不改滤镜）；② 运行时的动态响度/ducking，社区有以 MIT 许可的独立 DSP 库为底座自研 `AudioLoudness` 一路，接法仍是**在 `AudioData` 上处理、load 期生效**，而非扩 filter 类。二者本批均未实机核 → ⚠️/❓，只取"处理放在素材载体侧"这一思路。

### 四、滤镜**激活态自带两条行为约束**（一手 · 文档写死，做边界规划要计入）

- **Filter Reuse（跨通道/重复用同一对象被劝退）**：文档明写 Comb/Delay/Reverb **会把旧音频的状态存在滤镜对象里**，新文件起播后还会持续输出旧文件尾音一段时间；因此"把同一个 filter 对象挂到多个通道、或同通道多次复用同一对象"是 **not a good idea**。⇒ 这是滤镜作为**有状态 DSP** 的结构性边界，不是 bug。
- **Silence Padding（自动补 2s 静音）**：文档明写当有滤镜激活、且通道最后一个排队音源放完后，Ren'Py 会**自动向通道补 2 秒静音**，好让 delay/reverb 尾巴放完；要更多尾巴用 `queue sound "<silence 10">`。⇒ 计时敏感场景（节奏 sting、精确卡点）要知道这 2s 是**滤镜激活时隐式加的、关不掉**。

### 五、跨端边界（一句话引到 web 卡，不展开）

即便退到"能挂 filter"的面上，桌面 17 类到 web 也**非全落地**：`_audio_filter.js` 只实装 9 个构造器，`Reverb` 无同名 JS 实现（❓）、`Delay`/`Comb` 的子通道 delay 列表在 web 只用 `delay[0]`（退化）；8.6.2 新增的 `Gain(db)` 在未变的 `_audio_filter.js` 里也没有同名构造器（⚠️ 未实证；8.6.2 复核：`_audio_filter.js` 与 8.5.3 SHA256 相同、仍 9 个构造器，web 可用性仍 ❓/⚠️）。详见 `audio--web音频滤镜走WebAudio图与滤镜源码在位性四通道`。⇒ 做"跨端一致"设计时，能假定可用的滤镜子集比桌面的 17 类更小。

## 出处

- `[DOC:audio_filters.html]` — "It's not possible to define your own, for performance reasons."（自定义禁令，本卡第一节最硬锚）；Filter Reuse 节（Comb/Delay/Reverb 存旧状态、勿跨通道共享）；Silence Padding 节（激活时自动补 2s 静音、`<silence N>`）
- `[SDK:renpy/audio/audio.py:500]` — mixer 三级**静态相乘**模型（无动态处理入口，反证"三、"）
- `[SDK:renpy/audio/webaudio.py:362]` — `busy(channel)` 是通道忙查询，非"总线"（排除误读）
- 一手负扫描（本批执行，可回读复算）：
  - `rg -i "def.*(rate|speed|pitch|tempo|stretch)|playback.?rate|time.?stretch" <RenPySDK>\renpy\audio\*.py` → 0（证"二、"无播放速率参数面）
  - `rg -i "duck|sidechain|compressor|limiter|normali[sz]e|loudnorm" <RenPySDK>\renpy\audio\*.py` → 0（证"三、"无混音总线动态处理）
- 17 类清单口径与"每类参数"（见滤镜卡）——本卡仅用其"无速率/无变调/无归一"这一**否证**
- 第三方/上游条目（AudioSpeed、MIT DSP 库、ffmpeg loudnorm、上游播放速度功能请求）＝**只学思路、非一手核实**，本批未联网未跑引擎，标 ⚠️/❓，不作 SDK 事实、不作硬引用

## 验证状态

✅ **一手（源码/文档级）**：
- 自定义禁令原文（文档写死）；
- Filter Reuse 状态保持、Silence Padding 自动 2s（文档写死）；
- mixer 三级静态相乘、无动态处理面（`audio.py:500` + 两路负扫描 0 命中）；
- 17 类里无速率/变调/归一语义（清单否证 + 参数面负扫描）。

⚠️ **存疑**：
- "预处理进 `AudioData` / load 期重采样"作为倍速/响度的可行落地路径，是从"filter 层不可扩"倒推的**方向性建议**，本批未实机跑通一条端到端示例（并行期禁跑）。
- MIT DSP 库作运行时底座的"接法"（是否真能不改 play、只在 load 期挂）——属第三方，未核。

❓ **未证实**：
- 上游"控制音频播放速度"功能请求的确切编号/现状（未联网核）；
- `.rpe` 等第三方扩展的工程版本兼容矩阵（未核）；
- ffmpeg `loudnorm` 归一后在 Ren'Py 具体格式管线里的听感/电平一致性（未做前后对比）。

## 反例

1. **别写"用官方音频滤镜做倍速/变调/响度归一/侧链 ducking"**——① 文档禁止自定义滤镜类；② 17 类无此语义；③ 音频 Python 层无 rate/pitch 参数面（两路负扫描 0 命中）。这类需求不在 filter 层。
2. **别把 `Multiply` 当"响度归一"**：它是**静态增益乘**（固定 factor），不随素材电平自适应；归一是"让不同素材听起来一样响"的动态过程，官方无内建。
3. **别把 `Delay` 当"变速"**：Delay 只加延迟、把信号延后叠加，播放速度不变；`<loop>`/起点终点标记是剪辑不是倍速。
4. **别指望 `Mix` 能"侧链"**：`Mix` 只是把多路**并联求和**（无一条调制另一路的能力）。想做"语音压 BGM"只能脚本层手动 `set_volume` 切包络。
5. **别跨通道共享同一个 Comb/Delay/Reverb 对象**：官方明劝——它们存旧音频状态，共享会让尾音互相污染；每通道各造各的。
6. **别在节奏卡点场景忽略"激活滤镜自动补 2s 静音"**：这 2s 是隐式的、关不掉，会让通道空转 2s；计时敏感处要么不挂染色滤镜，要么把静音计入时间线。
7. **别把第三方（AudioSpeed / DSP 库）当官方能力**：只取"处理放在素材载体（`AudioData`/load 期）、不进 filter 类"这一思路；其存在性/兼容性本批未核。

## 升级条件

- 若某版官方解禁自定义滤镜（提供注册新 DSP 类的公开接口）：第一节"禁令"作废，本卡改写为"如何在 filter 层扩展 X"；判据 = `audio_filters.html` 那句 "not possible to define your own" 被删除/改写。
- 若官方内建播放速率/变调（如给 `Channel`/`play` 加 rate 参数）：第二节负扫描判据（`rg rate|pitch|speed` 由 0→命中）翻转，升 ✅ 并入滤镜卡。
- 若官方加 mixer 侧动态处理（ducking/limiter 的运行时 API）：第三节重写；判据 = `rg duck|compress|limiter` 在 `renpy/audio` 有命中。
- 若本队后续实机跑通一条 load 期变速/归一端到端示例（在允许跑引擎的窗口）：⚠️ 方向性建议升 ✅，并把"预处理进 `AudioData`"写成独立技巧卡（仍不进 filter 层）。
