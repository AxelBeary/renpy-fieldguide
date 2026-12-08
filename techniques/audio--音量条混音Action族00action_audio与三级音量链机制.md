# 音量条/混音的官方 Action 族在 00action_audio.rpy：SetMixer 落 `_preferences`，音量是三级相乘，dB 换算靠 volume_db_range=40

## 适用场景

要读懂（或改造）官方设置界面的**音量滑条 / 静音开关 / 播放暂停按钮**背后到底调了什么；或要自建一条混音轨并给它配 UI。

也适用于：搞不清 `renpy.music.set_volume`（通道二级音量）和 `_preferences.set_volume`（混音器一级音量）谁乘谁、`GetMixer(db=True)` 那个 `-40` 从哪来、以及"静音和把音量拉到 0 有啥不一样"。

**分工**（别处已有、本卡不复述）：
- `skills/renpy-music/**` = **作曲/制作/渲染侧**（Strudel 打样、MIDI、母带、循环 sting），不含运行时 mixer/Action 机制——本卡只补**引擎机制层**，与之正交。
- `skills/renpy-ui/**` = 界面 screen/GUI 写法（怎么摆 bar/textbutton）——本卡只讲这些 Action/Value **做了什么**，不讲怎么排版。

不适用：音频滤镜链（见滤镜卡）；存档里 `_preferences` 如何持久化（属 L-PERSIST 队领地）。

## 做法

### 一、Action 族清单（一手读 `00action_audio.rpy`，全 280 行，均在 `init -1500 python:` 块内，`:doc: audio_action`＝`screen_actions.html`）

| 名字 | 类型 | 干了什么（一手） |
|---|---|---|
| `Play(channel, file, selected=None, **kw)` | Action（`FieldEquality`） | `renpy.music.play(...)` + `renpy.restart_interaction()`；`selected` 默认＝`renpy.music.is_music(channel)`；`get_selected()` 比 `get_playing(channel)==file`；带 `periodic(st)` 每 **.1s** 轮播状态变化就重开交互（驱动按钮选中态） |
| `Queue(channel, file, **kw)` | Action | `renpy.music.queue(...)` + restart_interaction |
| `Stop(channel, **kw)` | Action | `renpy.music.stop(...)` + restart_interaction |
| `SetMixer(mixer, volume)` | Action | **`_preferences.set_volume(self.mixer, self.volume)`** + restart_interaction；`get_selected()` 比 `_preferences.get_volume(mixer)==volume` |
| `GetMixer(mixer, db=False)` | 函数（非 Action） | `rv=_preferences.get_mixer(mixer)`；`db=True` 时 `rv = config.volume_db_range*rv - config.volume_db_range` |
| `SetMute(mixer, mute)` | Action | 逐个 `_preferences.set_mute(i, mute)`；mixer 可传 str 或 list |
| `ToggleMute(mixer)` | Action | 读当前 `get_selected()` 取反再 `set_mute` |
| `PauseAudio(channel, value=True)` | Action | `value` 可为 True/False/**"toggle"** → `renpy.music.set_pause` |

三条共性机制：
1. **一律 `renpy.restart_interaction()` 收尾**——改的是偏好/通道状态，屏不重算就看不到新选中态。
2. **混音类（SetMixer/SetMute）写的是 `_preferences`，不是通道**——所以是"这一组通道的总音量/静音"，持久、跨存档。
3. **播放类（Play/Queue/Stop/PauseAudio）写的是通道运行态**——走 `renpy.music.*`，不进 `_preferences`。

### 二、音量到底怎么合成：三级相乘（一手 `renpy/audio/audio.py:482`–495）

```
mixer_volume = preferences.volumes.get(self.mixer, 1.0)          # 一级：混音器（滑条管的这级）
if 自发声(self-voicing) 且 self.mixer not in config.voice_mixers:
    mixer_volume *= preferences.self_voicing_volume_drop          # 无障碍：非 voice 通道自动压低
vol = self.chan_volume * mixer_volume * main_volume               # 三级相乘：通道二级 × 混音器 × 主音量
if preferences.mute.get(self.mixer, False): ...静音该 mixer...     # mute 独立于 volume 判定
```

⇒ 滑条 `SetMixer("music", 0.5)` 动的是 **mixer_volume**；`renpy.music.set_volume(v, delay, channel)` 动的是该**通道的二级音量 `chan_volume`**（源码：`c.set_secondary_volume(volume, delay)`，`music.py:476`，`[SDK:renpy/audio/music.py:476]`），二者相乘。`main_volume` 对应 `preferences` 的主音量。

### 三、"静音(mute) ≠ 音量 0"的机制区别

- `SetMixer(..., 0.0)` 只把 `mixer_volume` 乘成 0；通道**仍在播**、`get_pos` 有值。
- `SetMute(mixer, True)` 置 `preferences.mute[mixer]=True`：对 `stop_on_mute=True` 的通道（多数 sfx/music 通道注册时默认 true），源码 `audio.py:505` 判定后**直接停播该通道音频**——此时 `get_pos`/`is_playing` 变 None/False，行为与"音量 0"不同。
- 做 UI 时"静音按钮"应走 SetMute/ToggleMute，而不是 SetMixer(0)，否则回滚/音量语义会串。

### 四、`GetMixer(db=True)` 的 dB 换算口径（一手 `00action_audio.rpy:173` + `config.py:1304`）

`config.volume_db_range = 40`（`[SDK:renpy/config.py:1304]`）。公式 `db = volume_db_range * rv - volume_db_range`，`rv∈[0,1]`：
- `rv=1` → `db=0`（满音量＝0 dBFS 参考）
- `rv=0` → `db=-40`
- 线性映射到 `[-40, 0]` dB 显示。做"分贝刻度滑条"就用它，别自己另设量程。
（注：`_preferences` 内部对 mixer 的感知/线性化在 preferences 层，本卡不展开——非 L-AUDIO 领地。）

## 出处

- `[SDK:renpy/common/00action_audio.rpy]` — 全 280 行一手：`init -1500 python:`（22）、Play(28)/Queue(86)/Stop(110)/SetMixer(131，`_preferences.set_volume` 在 151)/GetMixer(157，dB 式在 173)/SetMute(178)/ToggleMute(215)/PauseAudio(250)
- `[SDK:renpy/audio/audio.py:482]` — 三级音量相乘 + self-voicing 压低 + mute 判定（495/505）
- `[SDK:renpy/audio/music.py:476]` — `set_volume`＝通道二级 `set_secondary_volume`（fraction of mixer）
- `[SDK:renpy/config.py:1304]` — `volume_db_range = 40`
- `[DOC:screen_actions.html]` — 上述 Action 族的公开文档页（`:doc: audio_action`）
- 查重：`Get-ChildItem techniques -Filter audio--*` 现查无"音量条/混音 Action"卡；`techniques/` 搜"音量条"零命中

## 验证状态

✅ **一手（源码级）**：8 个 Action/函数名与各自落点（`_preferences` vs `renpy.music.*`）、restart_interaction 收尾、Play 的 .1s periodic、三级音量相乘、mute 走 `stop_on_mute`、`volume_db_range=40` 的 dB 线性式——全部逐行读到，可回读复算。

⚠️ **存疑（未跑引擎）**：mute 与 volume=0 在 `get_pos`/`is_playing` 上的可观测差异，源码推断明确但**未实机对照**。

❓ **未证实**：`_preferences.set_volume` 内部是否对 mixer 做感知曲线（perceptual）线性化——native/preferences 层细节属他队，未展开核。

## 反例

1. **别把"静音"实现成 `SetMixer(mixer, 0.0)`**——音量语义被写进持久偏好、且通道仍在播；要静音用 `SetMute`/`ToggleMute`（还顺带触发 `stop_on_mute` 省资源）。
2. **别指望改完 `_preferences` 界面自动刷新**——Action 里那句 `renpy.restart_interaction()` 是必要的；自己在 python 块裸调 `_preferences.set_volume` 而不 restart，滑条/按钮选中态不会即时更新。
3. **别混用 `renpy.music.set_volume` 与 `SetMixer`**：前者=通道二级音量（不持久跨 mixer、随 delay 淡变、进存档/回滚），后者=混音器一级音量（进 `_preferences`）。想"给整组 music 通道调总音量"用后者，想"单独压低某一条通道"用前者。
4. **别自建 dB 量程**——统一走 `config.volume_db_range`，否则与官方滑条刻度对不上。
5. **`GetMixer` 不是 Action**：它是取值函数，别塞进 `action=` 位；滑条用 `Pref`/`SetMixer` 配 `GetMixer` 读值。

## 升级条件

- 若官方把 mixer 音量曲线（感知/线性）在 Python 层可读化：⚠️ 项升 ✅，并补"感知映射"一节。
- 若新增 mixer 内置名（现常见 music/sfx/voice/main）：判据 = `rg "Preference\(\"volume_" preferences.py` 与 `config.voice_mixers`，变了刷"二、"清单。
- 与 `audio--音频滤镜16类…` 卡"四、mixer 关系"合并：两卡都触及三级音量，待入库房"引擎音频接口边界"参考页时统一口径（本批不改 renpy-music/renpy-ui，只在 ledger 记路标）。
