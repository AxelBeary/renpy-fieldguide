# 09 — 成品音乐接入 Ren'Py（8.5.3 一手核证口径）

> 本册全部引擎事实核过 Ren'Py 8.5.3 本地官方文档（`<RenPySDK>\doc\`）与引擎源码（`<RenPySDK>\renpy\`），
> 锚点制式：`[DOC:页名.html]` 不带行号 / `[SDK:相对路径]`。分级：✅一手 / ⚠️存疑 / ❓未证实。
> 与仓库三张 techniques 卡分工：卡 A 管"名字怎么进 audio 命名空间"、卡 B 管"lint 谁能查出缺文件"、
> 卡 C 管"配音跨语言复用"；本册管格式/通道/循环/音量/同步的引擎事实层，不重复抄卡。

## 1. 格式清单 ✅

- 引擎可加载：Opus、Ogg Vorbis、MP3、MP2、FLAC、WAV（**仅未压缩 16-bit signed PCM**）。[DOC:audio.html]
- 自动 define 进 `audio` 命名空间（放 `game/audio/` 及子目录，按扩展名判定）恰好六格式：
  `.wav/.mp2/.mp3/.ogg/.opus/.flac`。[SDK:renpy/common/00audio.rpy:41] ✅ 与技巧卡
  `asset--音频自动定义只有六格式-m4a-与-aac-不在其中.md` 逐字互证。
- **m4a / aac 两头都不沾**（不在可加载列表、不在自动定义列表），不要交付这两种格式。
- ⚠️ 文档滞后：audio.html 正文"Audio Directory and Namespace"句只列五格式（缺 .flac），
  同页开头可加载列表含 FLAC——以源码六格式为准。[DOC:audio.html]
- 命名约束 ✅：自动名 = 去扩展名 + 全小写；文件名必须是合法 Python 标识符（含空格/数字开头/
  连字符的不自动定义）；同名冲突按路径字母序取第一个。
- **发布格式选型口径**（防幻觉：官方**没有**"推荐 ogg"句，不得写成官方推荐）：
  - ❓"官方推荐发布格式"与"可流式"在本地全量文档均查无表述。
  - ✅ 可引的硬事实一：**MP3 读不到时长**——`renpy.music.get_duration()` 对 MP3 返回 0.0，
    要做进度条/同步别用 MP3。[DOC:audio.html]
  - ✅ 硬事实二：Web 构建走快速 webaudio 需浏览器全支持 `config.webaudio_required_types`
    （默认 `["audio/ogg","audio/mpeg"]`）；Safari 不支持 OGG 会回落慢速 wasm 解码器，
    纯 MP3 游戏可 `define config.webaudio_required_types = ["audio/mpeg"]` 让 Safari 也走 webaudio。
    [DOC:web.html] [DOC:config.html] [SDK:renpy/config.py:1211]
  - 桌面发布选 ogg/opus 属**工程惯例**而非文档推荐——向用户说明时口径要分开。

## 2. 通道系统 ✅

- 普通通道默认定义 `music` 与 `sound`。[DOC:audio.html] 源码：注册 8 个编号通道，
  sound=通道0、music=通道7、voice=通道2 别名。[SDK:renpy/common/00mixers.rpy:41-49]
- ❌ **`config.music_channels` / `config.sound_channels` 在 8.5.3 不存在**（文档、源码双通道
  零命中，2026-09-21 复核）。旧版变量，技能与剧本一律不得引用。现行途径：`renpy.music.register_channel()`。
- `renpy.music.register_channel(name, mixer, loop=None, stop_on_mute=True, tight=False,
  file_prefix='', file_suffix='', buffer_queue=True, movie=False, framedrop=True)`
  ——**只能在 init 阶段调用**（源码强校验 [SDK:renpy/audio/audio.py:992-993]）；name 须合法
  标识符才能配 play 语句；自定义 mixer 顺带创建，但要玩家可调须在 preferences 屏自加控件。[DOC:audio.html]
- 特殊通道：`audio`（同刻多文件、不可 queue/stop）与 `voice`。[DOC:audio.html] ✅
- `config.auto_channels` 自动派生 "audio 0/1/…" 空闲通道。[SDK:renpy/config.py:742] ✅

## 3. "Crossfade"：官方词不存在，等效机制要写对 ⚠️→✅

- ⚠️ 全量文档 grep `crossfade|cross-fade` **零命中**——不是官方术语。此前 Hermes 侧技能
  "multi-channel crossfade"的说法要落到以下官方机制（均 [DOC:audio.html] ✅）：
  1. 同通道淡化交接：`play music "new.ogg" fadein 1.0 fadeout 2.0`（fadeout 作用于当前曲、
     fadein 作用于新曲，同时发生）；fadeout 缺省时长取 `config.fadeout_audio`。
  2. `tight`（register_channel 与函数级有，play/queue 语句无）：fadeout 延伸进下一队列曲目。
  3. `synchro_start`：多通道同刻起播（循环通道默认开）。
  4. 跨通道音量渐变：`renpy.music.set_volume(volume, delay, channel)` 带 delay 秒淡化。
  5. `if_changed`：已在播则不打断——场景切换重进同 BGM 不重启。
- queue 语句**无 fadeout 子句**（源码 parse 仅收 channel/loop/noloop/volume/fadein
  [SDK:renpy/common/000statements.rpy:187-228]）——写 `queue music "x" fadeout 1.0` 是语法错误。

## 4. 主题变奏场景切换的官方写法（本册核心配方）✅

普通通道一次只播一个文件；**真·双曲叠化必须两条通道**。变奏通道挂 `"music"` mixer 即受玩家
音乐音量条统一控制。全部子句有官方依据：

```renpy
init python:
    renpy.music.register_channel("music_var", "music", loop=True)

label scene_a:
    play music "theme.ogg" fadein 2.0
    "…常态场景…"

label scene_b:
    play music_var "theme_intensity.ogg" fadein 1.5 fadeout 1.5   # 双通道并行变奏层
    "…高潮场景…"

label scene_back:
    stop music_var fadeout 1.0                                     # 收回变奏层
    queue music "theme_b.ogg" fadein 1.0                           # 同通道下一曲淡入（可 loop）
```

多层 loop 音轨对齐：文件名规格 `"<sync music_1>layer_2.opus"` 把本通道起点对齐到另一通道
当前曲。[DOC:audio.html] ✅

## 5. 循环 ✅（三层归属，没有"audio 定义里的循环"）

1. 通道默认：`Channel.default_loop = True` [SDK:renpy/audio/audio.py:324-328]——**music 通道
   不写 loop 子句也循环**；sound 侧另有 `config.default_sound_loop`。
2. 语句子句：`play music "x" loop|noloop`（parser 逐字收关键字
   [SDK:renpy/common/000statements.rpy:97-103]）；queue 亦有 loop；函数级 `loop=True`。
3. 文件名规格：`<loop 6.333>` / `<from 5 to 15.5>`（循环回跳点，秒）。`renpy.music.get_loop(channel)`
   查当前循环列表。[DOC:audio.html] ✅
- ❌ `define audio.x = ...` 上挂不出"循环属性"（值就是字符串/AudioData）——"audio 定义里控制
  循环"的旧表述作废。

## 6. 函数级接口 ✅

```python
renpy.music.play(filenames, channel="music", loop=None, fadeout=None,
                 synchro_start=None, fadein=0, tight=None,
                 if_changed=False, relative_volume=1.0)
```
- 第一参数名是 **`filenames`** 不是 `file`（[SDK:renpy/audio/music.py:36-46]）。
- 函数**不在 audio 命名空间求值**：须写 `audio.sunflower` 全名或字符串路径。[DOC:audio.html] ✅
- `renpy.music.queue(filenames, channel='music', loop=None, clear_queue=True, fadein=0,
  tight=None, relative_volume=1.0)`、`renpy.music.stop(channel='music', fadeout=None)` ✅。
- `renpy.music.get_pos(channel='music')` **可能返回 None**（无音频/未起播/被静音），官方明文
  调用方必须处理 None。[DOC:audio.html] [SDK:renpy/audio/music.py:382-392] ✅
- 多数 renpy.music.* 有 renpy.sound.* 别名（默认 sound 通道、默认不循环）。✅
- ⚠️ 函数级文件名 lint **不检查**（lint 回调只挂语句 [SDK:renpy/common/000statements.rpy:155-182,245-250]），
  与技巧卡 `engine--lint只查语句级音频-函数级与动态拼接名不查.md` 互证——配乐接入改造后须自跑资产对账。

## 7. 音量族 ✅（旧口径全部作废）

- ❌ `preferences.music_volume` 不存在；❌ `initial_volume_music/master/sfx` 不存在
  （8.5.3 文档+源码三处零命中，2026-09-21 复核）；❓"dynamix" 查无此名。
- ✅ 现行三件套：
  - 默认值：`default preferences.volume.music = 0.75`（族：main/music/sfx/voice，仅 default 语句进）
  - 运行时：`preferences.set_mixer(mixer, volume)` / `get_mixer` / `set_mute` / `get_mute`
  - 界面控件：`Preference("music volume")` 等是 **action 键名**（可作 BarValue），不是变量。
    [DOC:preferences.html] [DOC:screen_actions.html]
- 音量合成链 ✅：main mixer × 通道 mixer × 通道音量 × 曲目相对音量 × 文件名相对音量，
  五层 0-1 相乘；mixer 在偏好菜单按 dB 呈现。[DOC:audio.html]
- 主菜单/游戏菜单音乐：`config.main_menu_music` / `config.game_menu_music`；引擎内置
  `if_changed=True` + `config.main_menu_music_fadein` 起播。[DOC:audio.html] [SDK:renpy/common/00start.rpy:269] ✅
- 配音压低音乐（ducking）：`preferences.emphasize_audio` + `config.emphasize_audio_channels`。✅
- preferences 主清单恰 **27 个**（2026-09-21 逐一点数复核，与仓库记录一致）；
  `preferences.volume.*` 四个属 default-only，不计入。[DOC:preferences.html] ✅

## 8. 视频/CG 同步 ✅

- `movie` 通道官方注册：mixer=music、不循环、stop_on_mute=False。[SDK:renpy/common/00mixers.rpy:56]
- `Movie(play=..., channel="movie", mask=/mask_channel=, start_image=...)`；电影自动循环；
  配 `renpy.music.play(..., synchro_start=True)` 起播。[DOC:movie.html]
- `renpy.movie_cutscene(filename, delay=None, loops=0, stop_music=True)`。[DOC:movie.html]

## 9. 配音跨语言（指向卡 C，不重复）

按 tlid 备一份配音全语言复用；tlid 不含语言信息。详见
`techniques/i18n--切语言后配音标识符tlid不变一份音频可跨语言复用.md`。

## 10. 待办与边界

- 本册不含 screen/GUI 音量条改造细节 → 走 `renpy-ui` 技能。
- 音频文件资产导入归位 → 走 `renpy-assets` 技能（assets_map 契约）。
- 交付 WAV→ogg/opus 的转换命令见 `06-midi-render-master.md`（渲染册）。
