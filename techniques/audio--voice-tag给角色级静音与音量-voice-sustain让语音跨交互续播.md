# voice_tag 给角色级静音与音量，voice sustain 让语音跨交互续播

## 适用场景

- 多角色语音，需要"单独静音某个角色"或"单独调某个角色音量"。
- 一句语音要跨多个 say 行/多个交互继续播，而不是每句都重新起播。
- 鉴赏/语音回放：点一条历史记录重播该句语音。

不适用：只有一条全局语音音量条的场景——用 mixer 音量即可，不需要 voice_tag。

## 做法

1. **给角色绑 voice_tag**：

   ```renpy
   define e = Character("Eileen", voice_tag="eileen")
   ```

2. **角色级静音/音量**：
   - `ToggleVoiceMute("eileen")`：切静音；
   - `SetVoiceMute("eileen", True/False)`：显式设；
   - `GetCharacterVolume("eileen")` / `SetCharacterVolume("eileen", 0.5)`：读/设该角色语音音量。
   - 实现落在 `persistent._voice_mute` 与 `persistent._character_volume` 两个持久集合里，跨存档保留。

3. **普通语音**：

   ```renpy
   voice "voice/line0001.ogg"
   e "台词"
   ```

   语音默认在下一次交互开始时停止。

4. **跨交互续播**：

   ```renpy
   voice "voice/line0001.ogg"
   e "前半句……"
   voice sustain
   e "……后半句。"
   ```

   `voice sustain` 让正在播的语音穿过这次交互；Python 侧等价 `renpy.voice_sustain()`。

5. **省略路径/扩展名**：`config.voice_filename_format` 默认 `"{filename}"`，可改成 `"voice/{filename}.ogg"`，之后 `voice "line0001"` 即可。

6. **重播当前语音**：`voice_can_replay()` 判是否可重播，`voice_replay()` 重播；历史屏里可配合 `HistoryEntry.voice` 做"重听这句"。

7. **样例语音**：`PlayCharacterVoice("eileen", "sample.ogg")` 以该角色 voice_tag 的音量/静音状态播一条样例（常用于设置界考试听）。

## 出处

- `[DOC:voice.html]` — `voice` 语句、`voice sustain`、`voice_tag`、`ToggleVoiceMute`、`PlayCharacterVoice`、`GetCharacterVolume`、`config.voice_filename_format`。
- `[SDK:renpy/common/00voice.rpy:60]` — `config.voice_filename_format = "{filename}"`。
- `[SDK:renpy/common/00voice.rpy:120]` — `voice_sustain()`。
- `[SDK:renpy/common/00voice.rpy:154]` — `SetVoiceMute`。
- `[SDK:renpy/common/00voice.rpy:182]` — `SetCharacterVolume`。
- `[SDK:renpy/common/00voice.rpy:203]` — `GetCharacterVolume`。
- `[SDK:renpy/common/00voice.rpy:215]` — `PlayCharacterVoice`。
- `[SDK:renpy/common/00voice.rpy:284]` — `ToggleVoiceMute`。

## 验证状态

- ✅ **文档一手**：语句、动作、音量变量、文件名格式逐字读自 8.5.3 `doc/voice.html`。
- ✅ **源码一手**：`voice_tag` 的持久集合、`voice_sustain`、音量读写、样例播放入口均在位。
- ✅ **静态 lint**：探针里 `Character(..., voice_tag="eileen")` 与 `(multiple=2)` 同文件通过 8.5.3 lint。
- ⚠️ **未实机**：没有真正播一条语音验证 sustain 的跨交互、没有验证角色级静音与 mixer 音量的叠加关系、没有验证 `HistoryEntry.voice` 的重播。

## 反例

- **以为 `voice_tag` 自动等于"音量独立"**：它只提供可查询的 tag；音量要显式 `SetCharacterVolume`，否则默认 1.0。
- **把 `voice sustain` 当循环**：它只让当前语音穿过这次交互，不是循环播放；循环用 `play voice ... loop` 或音频通道。
- **每句都 `voice sustain`**：会把本该在新交互停掉的语音一直续下去，导致上一句压住下一句。
- **`config.voice_filename_format` 改太晚**：它是 init 期读的；在 label 里改只影响后续调用，不会回头修已加载的语音，且容易与 tl 目录约定打架。
- **切语言时期望语音自动换**：语音标识符（tlid）不随语言变，一份音频可跨语言复用（见既有卡）；不要按语言拼路径。
- **在 replay/回想里不关 voice**：回想里的语音可能重复触发；按需用 `_voice` 或上下文控制。
- **`PlayCharacterVoice` 当正式台词**：它只用于试听，不进历史/不推动剧情。

## 升级条件

- 在沙盒里放三条短语音，验证"默认停 / sustain 续 / 角色静音 / 角色音量 / 历史重播"五件事后，本卡并入 `skills/renpy-script` 的 references，新增「语音与角色音轨」一节。
- 若项目要做"配音缺失检测/按 tlid 对账"，另起一张卡，与本卡互链。
