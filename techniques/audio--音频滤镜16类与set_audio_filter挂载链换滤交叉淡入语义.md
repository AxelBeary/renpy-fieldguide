# 音频滤镜到底 17 类（8.6.2 新增 Gain；8.5.3 为 16 类，不是 15）；挂在 renpy.music.set_audio_filter，换滤靠 Crossfade 的 duration 防爆音

## 适用场景

要给某条通道的声音加效果（混响 / 回声 / 低通闷感 / 相位 / 增益），或要在**正在播的曲子上换滤镜而不"啪"一声**。

也适用于：数 `renpy.audio.filter` 里有几个类时——**长期台账记 15，另一路清点 16，谁对？** 本卡给一手判据（见"做法"表头）：8.5.3 一手数清是 16 类；8.6.2 复核官方文档定义锚为 17 类（新增 `Gain`）。卡名沿用旧文件名（16类）不拆已有引用链。

不适用：变速/变调、响度归一、混音总线治理——官方滤镜**做不到**，见 `audio--音频滤镜边界官方做不到播放速率与混音治理`。

## 做法

### 一、滤波器类：17 个（8.6.2；8.5.3 为 16 个），参数口径（一手数 `audio_filters.html` 的 `id="renpy.audio.filter.X"` 定义锚，8.6.2 去重计数 = 17；侧栏 TOC 与正文 `<dl>` 块同为 17）

判据写法：`rg -o 'id="renpy\.audio\.filter\.[A-Za-z]+"' audio_filters.html | sort -u | wc -l` → **8.6.2 为 17（8.5.3 为 16）**。8.5.3 台账"15"是漏计（文档把 9 个显示成 `py function`、7 个显成 `py class`，按 dl 类型数易漏一个，实际两类相加=16）；8.6.2 新增 `Gain(db)`（`py function`），类型合计 10 function + 7 class = 17。

| 类（`renpy.audio.filter.`） | 管什么 | 参数（默认值） |
|---|---|---|
| `Allpass` | 全通：所有频率都过，但改各频率间相位关系 | `frequency=350`（相位改变中心）、`q=1.0`（相位越陡值越大） |
| `Bandpass` | 带通 | `frequency=350`（中心频）、`q=1.0`（Q 越大带越窄） |
| `Comb` | 梳状：延迟→滤波→乘→混回输入→再喂回延迟，反复施加 | `delay`（秒，**列表=按子通道分别延迟，每个≥0.01s**）、`filter`（对延迟信号施加，None→Null）、`multiplier`、`wet`（True=输出=输入+滤波乘积；False=只输出滤波乘积） |
| `Delay` | 延迟：输入样本 delay 秒后从输出冒出 | `delay`（秒，列表按子通道，**每个≥0.01s**） |
| `Gain` | 增益：把输入整体调 `db` 分贝（8.6.2 新增） | `db`（分贝，必填） |
| `Highpass` | 高通，12/dB 倍频程滚降 | `frequency=350`（截止频）、`q=1.0`（**此 Q 非传统 Q，是分贝谐振值**） |
| `Highshelf` | 高频搁架抬升 | `frequency=350`（下拐频）、`gain=0`（其以上提升 dB） |
| `Lowpass` | 低通，12/dB 倍频程滚降 | `frequency=350`（截止频）、`q=1.0`（同上，dB 谐振值） |
| `Lowshelf` | 低频搁架抬升 | `frequency=350`（上拐频）、`gain=0`（其以下提升 dB） |
| `Mix` | 分流：输入拆成多路、各路施加不同滤镜、再求和 | 变参：`Mix(af.Null(), af.Delay(.3))` = 原声+延迟回声 |
| `Multiply` | 乘增益 | `multiplier` |
| `Notch` | 带阻（带通的反面） | `frequency=350`（中心频）、`q=1.0`（Q 越大缺口越窄） |
| `Null` | 直通不过滤（占位/组合用） | 无参 |
| `Peaking` | 峰值均衡：全过但抬/切中心频附近 | `frequency=350`、`q=1.0`（峰越锐值越大）、`gain=0`（dB） |
| `Reverb` | 人工混响，近似 Freeverb | `resonance=.5`(0~1，越大越久，过大失控)、`dampening=880`（对每次混响加低通，模拟空气吸高频）、`wet=1.0`、`dry=1.0`(置 0 只剩混响)、`delay_multiplier=1.0`、`delay_times=[.0253..0367]`(8 个)、`delay_subchannel=.001`、`allpass_frequences=[225,556,441,341]` |
| `Sequence` | 按序串联多个滤镜；给"列表"时引擎内部用它 | 变参：子滤镜序列 |
| `WetDry` | 输入与某滤镜输出按比例混合 | `filter`、`wet`(0~1，混入多少滤波)、`dry`(0~1，混入多少原声) |

约定（全 `[DOC:audio_filters.html]`）：
- **列表＝Sequence**：`set_audio_filter("music", [af.Reverb(.5), af.Lowpass(440)])` 等价于 `af.Sequence([...])`。
- **不能自定义滤镜类**：官方原文"不可能定义你自己的，性能原因"——想要新算法只能叠现成 17 类（8.6.2；8.5.3 为 16 类）或走第三方 DSP。
- **滤镜对象有内部状态、跨文件续吐**：`Comb`/`Delay`/`Reverb` 会在新文件开始播后一段时间继续输出旧文件信息；所以**别跨通道共享同一滤镜对象、也别在一个通道重复用同一个对象**。
- **静音垫尾**：滤镜生效且通道最后一个排队声音播完时，Ren'Py 给该通道加 **2 秒静音**让 delay/reverb 收尾；要更长就 `queue sound "<silence 10>"`。

### 二、挂载链：只有 `renpy.music.*` 对外，`renpy.sound.set_audio_filter` 不存在

一手核 `sound.py`（8.6.2 为 82 行）：它只 `set_mixer`/`set_queue_empty_callback` 转发 music，**没有** `set_audio_filter`；`audio.html` 全文也**只有** `renpy.music.set_audio_filter()`（`rg renpy\.sound\.set_audio_filter <RenPySDK>\doc` → 零命中）。
⇒ 要给 sound 通道加滤镜，用 `renpy.music.set_audio_filter("sound", ...)`（channel 传 "sound" 即可），**不存在** `renpy.sound.set_audio_filter(...)`。

两层实现（一手源码）：

```
renpy.music.set_audio_filter(channel, audio_filter, replace=False, duration=0.016)   # [SDK:renpy/audio/music.py:705]
  ├─ replace = replace or renpy.game.after_rollback                                   # [SDK:renpy/audio/music.py:725] 回滚后强制 replace=True
  ├─ if audio_filter is not None:
  │      audio_filter = renpy.audio.filter.to_audio_filter(audio_filter)              # [SDK:renpy/audio/music.py:728] 列表→Sequence、原样返回单滤镜
  └─ Channel.set_audio_filter(audio_filter, replace, duration)                        # [SDK:renpy/audio/audio.py:769]
         ├─ 存 raw_audio_filter（给定的裸滤镜）
         ├─ 换滤即 new = Crossfade(旧raw or Null(), 新raw or Null(), duration)         # [SDK:renpy/audio/audio.py:782]
         ├─ context/queue 每条 q.audio_filter = new
         └─ renpysound.replace_audio_filter(number, new, 1 if replace else 0)         # [SDK:renpy/audio/audio.py:793] 末位 = primary 旗
```

### 三、交叉淡入（Crossfade）语义 —— 本队最硬的一条

**关键点：Crossfade 恒被构造，`replace` 不决定"要不要淡入"，只决定"淡入现在就开始、还是等下一个文件"**：
- `duration`（默认 **0.016 秒 ≈ 60fps 一帧**）：旧滤镜→新滤镜的淡变时长，**作用是消除切换时的削波/pop**。旧或新任一为 None 时另一侧用 `Null()` 顶上，只有"旧 None 且新 None"才 new=None。
- `replace=False`（默认）：`primary=0` → 淡变**不在当前正在播的声音上立刻生效**，而是在**下一个排队/播放文件起头**时套用（与文档"By default, the filter takes effect at the start of the next audio file"一致）。
- `replace=True`：`primary=1` → 对**当前正在播与已排队**的声音尽快起效（`as soon as possible`），淡变仍走 duration。
- 回滚态：`music.py:725` 把 replace 强制抬 True（回滚重放不重复排队，需要立即落位）。

`remove filter`＝传 `None`（可配 replace=True）：`renpy.music.set_audio_filter("music", None)`。

### 四、与混音器(mixer)的关系：正交，滤镜是通道级信号链、mixer 是音量分组

- mixer 只管**音量与静音分组**：通道音量三级相乘 `vol = chan_volume × mixer_volume × main_volume`，`mixer_volume = preferences.volumes[mixer]`，mute 走 `preferences.mute[mixer]`（`[SDK:renpy/audio/audio.py:500]`–513）。内置 mixer 常见 `music`/`sfx`/`voice`（`register_channel` doc：`[SDK:renpy/audio/audio.py:985]`）。
- `set_audio_filter` 完全**不看 mixer**，滤镜绑在 `Channel` 对象上，与它归哪个 mixer、音量多少互不相干。改通道归属 mixer 用 `renpy.music.set_mixer`（**只能在 init 块调**，`[SDK:renpy/audio/music.py:648]`）。
- ⇒ "先加滤镜再改 mixer"或反之都不互相覆盖；但滤镜对象仍受"一、约定"里"别跨通道共享"的限制（那是**滤镜对象有状态**，与 mixer 无关）。

## 出处

- `[DOC:audio_filters.html]` — 17 类清单（8.6.2 新增 `Gain`；8.5.3 为 16 类）与逐参、Filter Reuse、Silence Padding、"不能自定义滤镜"、list=Sequence、None 撤滤
- `[DOC:audio.html]` — 公开 API 仅 `renpy.music.set_audio_filter()`（签名 `channel, audio_filter, replace=False, duration=0.016`）
- `[SDK:renpy/audio/music.py:705]` `:725` `:728` — 对外层与 `to_audio_filter`、after_rollback 抬 replace
- `[SDK:renpy/audio/audio.py:769]` `:782` `:793` `:500` `:985` — Channel.set_audio_filter/Crossfade 构造/primary 旗/三级音量/register_channel
- `[SDK:renpy/audio/sound.py]` — 8.6.2 全文 82 行，证实 sound 侧无 set_audio_filter
- 查重：`Get-ChildItem techniques -Filter audio--*` 现查仅 `audio--MusicRoom…` 一张（MusicRoom 解锁题，与本卡滤镜/交叉淡入题不撞）；`techniques/` 搜"交叉淡入"零命中。

## 验证状态

✅ **一手（源码级）**：16 类计数（rg 定义锚去重）、逐类参数、两层挂载链行号、Crossfade 恒构造与 primary 旗、duration 默认 0.016、after_rollback 抬 replace、sound 无 set_audio_filter、mixer 三级音量——全部在 8.5.3 本地 `<RenPySDK>\renpy\audio\*.py` + `<RenPySDK>\doc\audio_filters.html` 逐行读到，可回读复算。8.6.2 复核：`audio_filters.html` 定义锚已为 17 类（新增 `Gain(db)`，10 function + 7 class），本卡计数/表/清单已按 8.6.2 刷新。

⚠️ **存疑（未跑引擎，并行期禁跑）**：`renpysound.replace_audio_filter(channel, filter, primary)` 的**原生侧**对 primary=1/0 的确切处置，其 `.py` 源不在本机（走编译通道，见 web 音频在位性卡），此卡按 Python 调用点措辞描述为"现在生效 / 下一文件生效"，与文档语义一致但**未实机验证换滤听感是否真无 pop**。
❓ **未证实**：Crossfade 在**极长 duration**（如 >2s）与**正在 loop 的通道**上叠加时的收尾表现。

## 反例

1. **别写 `renpy.sound.set_audio_filter(...)`**——该方法不存在（sound.py 未转发、audio.html 未收录），会 `AttributeError`。要滤 sound 通道就 `renpy.music.set_audio_filter("sound", af)`。
2. **别以为 `replace=False` 就是"不换、不会淡入"**——Crossfade 照样建，只是延迟到下一文件起头套用；想现在就淡到正在播的曲子上须 `replace=True`。
3. **别把 `duration` 留默认 0.016 去切换很端的滤镜**（如无滤↔强 Reverb）——一帧淡变对轻微塑形够用，剧变仍可能听出，必要时显式给大点。
4. **别跨通道复用同一个滤镜实例**：Comb/Delay/Reverb 内部存旧音频，共享会串味；每通道各 new 一个。
5. **别指望滤镜改播放速率/响度**——它只塑形不改时长/不做响度归一（见边界卡）。
6. **别试图自己 class 一个滤镜**——官方明写性能上不开放，只能叠 17 类（8.6.2；8.5.3 为 16 类）。

## 升级条件

- 官方若新增/重命名滤镜类：判据仍是"数 `audio_filters.html` 里 `id="renpy.audio.filter.X"` 定义锚"，变了就刷新表（8.6.2 复核已触发：新增 `Gain`，表已刷新为 17 类）。
- 若官方给 `sound.py` 补上 `set_audio_filter` 转发，反例①撤销。
- 若 native `renpysound.replace_audio_filter` 的 primary 语义被实机探针确认与本文推断不符，"三、"改写。
- 与 `audio--web音频滤镜走WebAudio图…` 合并判据：两卡同源于"滤镜实现层"，待 `skills/renpy-music/references/09-renpy-integration.md` 需要"引擎音频接口边界"参考页时一并挪入库房（本批不改 renpy-music，仅在 ledger 记路标）。
