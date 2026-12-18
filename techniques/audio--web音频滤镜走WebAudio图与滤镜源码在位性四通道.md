# web 音频滤镜走 WebAudio 节点图；`renpy.audio.filter` 源码在位性一手定案 = 不在 `.py`、走编译通道，非缺件

## 适用场景

- 要判"本机 `renpy/audio/` 只有 5 个 .py 无 filter.py，但 `music.py:728` / `webaudio.py:200` 都在调 `renpy.audio.filter.to_audio_filter` —— 到底是不是缺件、能不能证否 API 不存在" —— 本卡给**四通道 + 阳性对照**一手定案。
- 要判"滤镜在 web 端到底怎么落地、桌面 17 类（8.6.2 新增 `Gain`；8.5.3 为 16 类）到 web 还剩几个能真跑" —— 本卡给 `_audio_filter.js` 一手清单与桌面/web 能力差。
- 要判 "`web_cache_preload` / `get_pos` 为何可能为 None / 循环点 / 音频格式支持" 在 web 上的机制侧。

不适用：桌面滤镜与挂载链语义（见 `audio--音频滤镜16类与set_audio_filter挂载链换滤交叉淡入语义`）；音量条/混音 Action 机制（见 `audio--音量条混音Action族00action_audio与三级音量链机制`）。

## 做法

### 一、`renpy.audio.filter` 源码在位性一手定案（§四.3 四通道 + 阳性对照，本批最硬）

**事实摆齐（全部 ✅ 一手，本机 `<RenPySDK>` SDK 树）**：

| 通道 | 具体做了什么 | 读数 | 用途 |
|---|---|---|---|
| 1 `.py` | `Get-ChildItem <RenPySDK> -Recurse -Filter filter.py` | 零命中 | 说明 `.py` 形态不在位 |
| 1 `.py` 复核（换方法） | `Glob **/renpy/audio/*.py` | 恰 5 件：`__init__.py` `audio.py` `music.py` `sound.py` `webaudio.py` | 两独立扫描法一致 |
| 1 `.py` 定义扫描 | `rg -i "def to_audio_filter\|class AudioFilter\|class Crossfade\|class ReverbFilter"` 覆盖 `renpy/`+`launcher/`+`gui/` | exit=1 零命中 | 说明**没有任何 .py 定义**这些类/函数 |
| 2 `.rpy`（common+gui+launcher） | `rg -i "renpy\.audio\.filter\|audio_filter" <RenPySDK>\renpy\common <RenPySDK>\gui <RenPySDK>\launcher` | 只命中 `renpy/common/_audio.js`（JS，非 .rpy），无 .rpy 定义/引用 | 说明 Ren'Py 脚本层不定义该模块 |
| 3 **117 页**文档（8.6.2 复核；8.5.3 为 113 页） | `rg -o 'id="renpy\.audio\.filter\.[A-Za-z]+"' <RenPySDK>\doc\audio_filters.html \| sort -u` | **17 个定义锚**（Allpass/Bandpass/Comb/Delay/Gain/Highpass/Highshelf/Lowpass/Lowshelf/Mix/Multiply/Notch/Null/Peaking/Reverb/Sequence/WetDry；8.5.3 为 16 个） | 证 **API 真实**，官方文档层完全承认 |
| 4 大小写不敏感换方法复核 | 通道 1 的 rg 已 `-i` 再跑一次 | 同上零命中 | 通道 1 的复核 |
| **阳性对照** | `rg "def set_audio_filter" <RenPySDK>\renpy\audio` | **audio.py:769 与 music.py:705 两处命中** | 证明本批通道对"def X/class X"有灵敏度、"零"不是漏扫 |

**规则遵守**：
- 未用 `.py` 单通道证不存在（本例根本就没在证"API 不存在"——恰恰相反，API 由通道 3 证实存在）；
- 未用 `.pyc`/`.dll`/`.so` 证否：`<RenPySDK>\renpy\audio\__pycache__` 有 5 件 pyc 与 5 件 py 一一对应，`lib/py3-windows-x86_64/librenpython.dll` 存在——**只作旁证、不作否定证据**；
- 未启动引擎（§三.1 并行期禁令）。

**定案（写死）**：
- ✅ 可读 Python 源文件 `renpy/audio/filter.py` **不在本机 SDK 树**（三方法一致）。
- ✅ 模块 `renpy.audio.filter` **API 真实、运行时可解析**：
  - `renpy/__init__.py:551` 在 `late_imports()` 顺序 `import renpy.audio.filter`（该段 520-575 无 `try/except` 包裹，`[SDK:renpy/__init__.py:551]`）；真"缺件"→ ImportError → 引擎起不来；
  - `renpy/audio/__init__.py:34` 的 `if typing.TYPE_CHECKING: from . import filter as filter` 声明该模块；
  - `audio.py:782` / `music.py:728` / `webaudio.py:469/510/200` 三处使用 `renpy.audio.filter.Crossfade/.Null/.AudioFilter/.to_audio_filter`；
  - `_audio_filter.js` 在浏览器侧真做了 `renpyAudio.filter.*` 实现（Web 侧落地证据）。
- ⇒ 属"**在别的通道**"（编译/原生形态交付），**不是"缺件"**；同族旁证：`renpy/audio/renpysound.py` 本机 `.py` **亦不在位**，桌面与 filter 走的是同一交付类别。
- ⚠️ 具体编译形态（Cython 进 `librenpython.dll`？嵌入 `lib/python3.12`？`.pyd`？）本批未查证——§三.1 禁跑引擎、§四.3 禁 `.pyc/.dll` 证否，故**不硬编位置**，只写"读源不在位、运行时可解析、由编译通道交付"这三段事实。

**判坑要点**：只看 `renpy/audio/` 目录数 5 个 `.py` 无 `filter.py` 就写"API 缺件/引擎有 bug/该模块不存在"，是典型的**用 `.py` 单通道证不存在**——本例正确结论恰恰相反。

### 二、`webaudio.py` 实现层：给 `renpysound` 打猴子补丁，转发到 JS

`webaudio.py` 通过两个装饰器把原生 `renpysound` 上的同名函数原地替换：
- `proxy_with_channel(func)`：按 channel 分流；当 `video_only`（浏览器只支持视频解码、不支持音频）且 channel ∈ `audio_channels` 时回落原 `renpysound`；否则走 JS。**[SDK:renpy/audio/webaudio.py:90]**
- `proxy_call_both(func)`：给 `init/quit/periodic/advance_time/sample_surfaces` 用；`video_only` 时先调原生再调 JS（`init` 的返回值 `ret1 and ret2` 需两者都真）。**[SDK:renpy/audio/webaudio.py:110]**
- 底层三根桩：`call(name, *args)` / `call_int(...)` / `call_str(...)` 都是 `emscripten.run_script("renpyAudio.<name>.apply(null, <json-args>)")`。**[SDK:renpy/audio/webaudio.py:37]**–60

**关键 web 独有件**（都在 `webaudio.py`）：
- `load_script()`：一次性 eval `_audio.js` 与 `_audio_filter.js`（`renpy.loader.load(...).read()`）。**[SDK:renpy/audio/webaudio.py:646]**
- `video_only` 旗 + `set_movie_channel(channel, movie)`：当浏览器只能解视频不能 WebAudio 时，非电影通道进 `audio_channels` 集合，走原生回落。**[SDK:renpy/audio/webaudio.py:34]**–72
- `set_channel_count(count)`：告诉 JS 建多少条 WebAudio channel。**[SDK:renpy/audio/webaudio.py:75]**
- `global_pause(pause)`：**空实现**，源码注释"Not used on web."。桌面原生支持的整机暂停在 web 无对应。**[SDK:renpy/audio/webaudio.py:344]**
- `periodic()`：20 Hz 从 Python 侧 kick JS `renpyAudio.periodic`。**[SDK:renpy/audio/webaudio.py:684]**
- `can_play_types(types)`：向 JS 询问浏览器 MIME 能力（决定哪些音频格式在 web 可播）。**[SDK:renpy/audio/webaudio.py:709]**

### 三、滤镜在 web 怎么落地：`load_audio_filter` + `_audio_filter.js`

**Python → JS 序列化**（`webaudio.py`）：
- `audio_filter_ids = {}` 以 **`id(af)`** 为键缓存 afid（一个自增整数）。同一 Python 对象二次挂载不重复分配 JS 资源。**[SDK:renpy/audio/webaudio.py:482]**
- `load_audio_filter(af)`：`None → 0`；否则 `afid = audio_filter_serial++`；**`Crossfade` 特化**（递归把 filter1/filter2 各自换 afid，然后编 `renpyAudio.filter.Crossfade(afid1, afid2, af.duration)`）；其余走 `audio_filter_constructor(af)`；最后 `emscripten.run_script("renpyAudio.allocateFilter(<afid>, <ctor-string>)")`。**[SDK:renpy/audio/webaudio.py:490]**
- `audio_filter_constructor(f)`：**`f.__reduce__()[1]`** 取构造参数（这是**桌面与 web 共用的滤镜对象协议**：类要能 `__reduce__` 返回 `(cls, args)`），对参数里的 `renpy.audio.filter.AudioFilter` 递归内联，`bool → true/false`（JS 字面量），其余 `repr`，产出 `renpyAudio.filter.<f.__class__.__name__>(args…)`。**[SDK:renpy/audio/webaudio.py:455]**–478
- `deallocate_audio_filter(af)`：`__del__` 钩（挂在 `renpysound.deallocate_audio_filter`）用 `renpyAudio.deallocateFilter(afid)` 释放 JS 资源。**[SDK:renpy/audio/webaudio.py:527]**
- `replace_audio_filter(channel, filter, primary)`：桌面 `Channel.set_audio_filter` 通过它把 Crossfade 推下去；web 侧同样先 `load_audio_filter` 拿 afid，再 `call("replace_audio_filter", channel, afid, primary)`。`music.py:725`/`audio.py:793` 那套 Crossfade+primary 语义在 web 是**同构复用**的。**[SDK:renpy/audio/webaudio.py:445]**

**JS 侧（`_audio_filter.js`）实际实现的构造器只有 9 个**（8.6.2 读全文 265 行清点）：

| JS 构造器 | 底层 WebAudio 节点 | 覆盖的桌面滤镜 |
|---|---|---|
| `filter.Null()` | `GainNode(gain:1)` | Null |
| `filter.Crossfade(afid1,afid2,t)` | 两个 `GainNode` 各 1/0 起、`linearRampToValueAtTime(0/1, currentTime + t)` | 桌面 Crossfade（`audio.py:782` 那个内部类，非公开文档） |
| `filter.Biquad(kind, frequency, Q, gain)` | `BiquadFilterNode({type:kind, frequency, Q, gain})` | **靠 `kind` 一网打尽** Allpass/Bandpass/Highpass/Highshelf/Lowpass/Lowshelf/Notch/Peaking 8 个（推断：这些"py function"工厂返回的都是 `Biquad` 实例，`f.__class__.__name__` 序列化即 `"Biquad"`；见下方⚠️） |
| `filter.Sequence(...filters)` | 前一个的 outputs × 后一个的 inputs 全连 | Sequence |
| `filter.Mix(...filters)` | inputs/outputs 并列（WebAudio 天然求和） | Mix |
| `filter.Multiply(factor)` | `GainNode(gain:factor)` | Multiply |
| `filter.Delay(delay)` | `DelayNode(delayTime:delay)`；**`delay` 是列表时只取 `delay[0]`** | Delay（**子通道分延迟在 web 不支持**，桌面文档"每个≥0.01s 且按子通道"这条在 web 退化） |
| `filter.Comb(delay, child, multiplier, wet)` | `DelayNode` + `GainNode(multiplier)` 反馈环，child 内联 | Comb（**⚠️ wet 分支引用未声明的 `inputs`/`outputs` 局部，桌面侧无此耦合**；见反例） |
| `filter.WetDry(child, wet, dry)` | `GainNode(wet)+GainNode(dry)` | WetDry |

**JS 没有的**：`filter.Reverb`（`rg "filter\.(Allpass|Bandpass|Highpass|Highshelf|Lowpass|Lowshelf|Notch|Peaking|Reverb)\s*=" <RenPySDK>\renpy\common` → 零）。Reverb 桌面是内建类，web 无同名 JS 构造器 → **除非其 Python 对象 `__reduce__` 递归内联成 Comb/Allpass/Sequence 图，否则 `renpyAudio.filter.Reverb(...)` 会在 JS 里 undefined**。因桌面 `filter.py` 源码不在位（本卡第一节），无法读其 `__reduce__` 具体形态 → **web 上 Reverb 是否可用 = ❓ 未证实**；8.6.2 新增的 `Gain(db)` 在 `_audio_filter.js`（与 8.5.3 逐字节相同、仍 9 个构造器）里也没有同名构造器，web 上同样 ⚠️ 未实证。

### 四、`web_cache_preload` 机制（本队点名 API，先证再写）

一手：`Preference("web_cache_preload", False)`（`[SDK:renpy/preferences.py:215]`），默认 False。生效点：
- **接口起动态**：`[SDK:renpy/display/core.py:1004]` — `if renpy.emscripten and renpy.game.preferences.web_cache_preload: emscripten.run_script("loadCache()")`。
- **偏好屏开关**：`<RenPySDK>\renpy\common\00preferences.rpy:592`–596，勾上 → `SetField(_preferences, "web_cache_preload", True) + ExecJS("loadCache()")`；取消 → `SetField(..., False) + ExecJS("clearCache()")`。

机制侧解读：web 打包下资源靠浏览器 HTTP 缓存复用；`loadCache()` 是官方 `_audio.js`/打包 JS 里定义的前端函数，作用是**在游戏接口就绪那一刻，把清单里的资源主动拉进浏览器缓存**，之后进章节/切图/切音乐不再走冷下载。它跟"Web 音频"的耦合点是 `renpy.emscripten`（同一 gate）——**桌面版永远 False、开了也 no-op**。

### 五、`get_pos` 为何可能为 None：桌面/web 机制各表

**桌面**（`renpy/audio/music.py:410`–435，[SDK:renpy/audio/music.py:426]）：
```python
t = c.get_pos()          # 走 renpysound 原生
if not t or t < 0:       # 注意 not t 会把 0 也当 None
    return None
return t
```
返回 None 的**结构性理由**（官方 doc 原话已在源码 docstring）：通道尚未开始播 / 该通道被 muted（`stop_on_mute=True` 的通道 mute 时会停）。另有 Python 侧 quirk：`t == 0` 也会因 `not t` 被吞成 None。

**Web**（`renpy/audio/webaudio.py:372`–383 + `_audio.js:699`–719，[SDK:renpy/audio/webaudio.py:372]）：
```python
rv = call_int("get_pos", channel)   # JS 返毫秒
if rv >= 0: return rv / 1000.0
else:       return None
```
JS 侧：`c.playing === null` 直返 `-1`（→ Python None）。否则 `rv = p.start + (context.currentTime - p.started)`，`rv * 1000`。⇒ web 上 None 就是"**该 channel 现在没在播**"这一种，没有"未起播 / muted"的两分支——因为 mute 在 web 是把 volume 打到 0、`playing` 对象仍在。

**共同点**（两侧都有的调用侧义务）：**调用方必须处理 None**——官方 doc 在 `get_pos` docstring 里就写了这条义务。

### 六、循环点：桌面 vs web

桌面：`renpy.music.play/queue(loop=True)` → `Channel.enqueue(loop=True)` → 原生 `renpysound.queue(..., loop, ...)` 有 sample 级 loop 点，`<loop X to Y>` / `-loop` / `alt-loop` 前缀在 `Channel.split_filename` 处理。

Web：`webaudio.py:play` / `queue` 只把 `audio_filter`、`start`、`end` 等透传 JS。`_audio.js` 全文 `rg loop` 只命中 4 行：`loop: false`（config 默认）、`c.video_el.loop = c.loop`、`renpyAudio.set_video(channel, video, loop, ...)`——**音频侧没有 `source.loop` 之类的 WebAudio 属性设置**。⇒ web 的**音乐循环实际靠 Python 侧的 queue-empty callback / 下轮 refill**，不是 WebAudio sample-level loop。文件级 loop 标记（`<loop>` / `-loop`）在 web 上的表现 = ⚠️ 未证实（并行期禁跑）。

## 出处

- `[SDK:renpy/audio/__init__.py:34]` — `typing.TYPE_CHECKING` 声明 `renpy.audio.filter` 与 `renpy.audio.renpysound`
- `[SDK:renpy/__init__.py:551]` — `late_imports()` 无条件 `import renpy.audio.filter`
- `[SDK:renpy/audio/music.py:728]` `:426` — `to_audio_filter` 调用点、桌面 `get_pos` None 语义
- `[SDK:renpy/audio/audio.py:769]` `:782` `:793` — 换滤恒建 Crossfade、primary 旗
- `[SDK:renpy/audio/webaudio.py]` — 8.6.2 全 717 行：`proxy_with_channel`(90)/`proxy_call_both`(110)/`load_audio_filter`(490)/`audio_filter_constructor`(455)/`deallocate_audio_filter`(527)/`video_only`(34)/`global_pause`(344)/`periodic`(684)/`can_play_types`(709)/`get_pos`(372)
- `[SDK:renpy/common/_audio_filter.js]` — 8.6.2 全 265 行，9 个 JS 构造器 + `allocateFilter/deallocateFilter/getFilter/connectFilter/disconnectFilter`
- `[SDK:renpy/common/_audio.js]` — `get_pos`(699) `get_duration`(766) `loop` 只在视频路径 (290/1006/1009)
- `[SDK:renpy/display/core.py:1004]` `[SDK:renpy/preferences.py:215]` — `web_cache_preload` 生效点与默认值
- `[SDK:renpy/common/00preferences.rpy]` — web_cache_preload 偏好屏开关 + `loadCache()`/`clearCache()` JS 侧动作
- `[DOC:audio_filters.html]` — 17 类定义锚（8.6.2 新增 `Gain`；8.5.3 为 16 类）、Filter Reuse、Silence Padding、"不能自定义滤镜"
- 台账对照：D 路 a2 线台账（施工记录，不留路径）记"15 个滤波器"（8.5.3 一手核=16；8.6.2 为 17，见滤镜卡）
- 查重：`Get-ChildItem techniques -Filter audio--*` 现查无同名"web 音频/在位性"卡

## 验证状态

✅ **一手（源码级）**：四通道定案全套读数、`__init__.py` TYPE_CHECKING 声明、`renpy/__init__.py:551` 无条件启动导入、三处调用点、`webaudio.py` 代理装饰器与滤镜装载/序列化/释放、`_audio_filter.js` 9 个构造器清单、`get_pos` 桌面/web 两支代码、`web_cache_preload` 三处生效点、`loop` 在 `_audio.js` 只有视频路径命中——全部逐行读到，可回读复算。

⚠️ **存疑（未跑引擎，并行期禁跑）**：
- 桌面 `filter.py` 编译形态具体在哪个模块（librenpython.dll？lib/python3.12？）——§四.3 禁 `.dll/.pyc` 证否，此位不硬编。
- `Allpass`/`Lowpass`/…8 个"py function"是否真为 `Biquad` 实例（`__class__.__name__=="Biquad"`），这是**两文件（webaudio + _audio_filter.js）自洽唯一解**的推断，未能读桌面 `filter.py` 亲验。
- `filter.Comb` 的 `wet` 分支在 JS 里引用了未声明局部 `inputs`/`outputs`（`_audio_filter.js:246-247`），是否真触发 ReferenceError 未实机跑（`inputs`/`outputs` 若走 `Mix` 的外层闭包侥幸可达则不报，但作用域分析不支持此假设）。

❓ **未证实**：`Reverb` 在 web 上究竟是否可用（无同名 JS 构造器）；`<loop>`/`-loop` 标记在 web 实际表现；`web_cache_preload=True` 是否真的能让二周目切章节明显变快（未做前后时间对比）。

## 反例

1. **别拿"目录里只有 5 个 .py、无 filter.py"当 API 不存在的证据**——§四.3 明规：`.py` 单通道不得证不存在。本例真状：API 由 audio_filters.html 17 类文档锚（8.6.2；8.5.3 为 16 类） + 无条件下启动 import + 三处调用点联合证**存在**，只是源码走编译通道。
2. **别拿 `__pycache__/` 里没有 filter.cpython-312.pyc 当"从来没编译过"的证据**——§四.3 明规 `.pyc` 不得证否。
3. **别在 web 目标上假定 Reverb/Comb 子通道 delay 可用**：`_audio_filter.js` 无 `filter.Reverb`、`filter.Delay`/`filter.Comb` 拿到 delay 列表只用 `delay[0]`。要跨端一致的滤镜效果，先只假定 Biquad 家族 + Delay/Null/Multiply/Sequence/Mix/WetDry/Crossfade。
4. **别在 web 假定 `global_pause(True)` 会静音一切**：`webaudio.py:344` 是**空函数**，注释"Not used on web."。要暂停一切音频在 web 得逐通道 `set_pause` 或用 `preferences.mute`。
5. **别把 `web_cache_preload=True` 当"桌面也有效"**：gate 是 `renpy.emscripten`，桌面下 True 也只走 Python 字段、不触发 `loadCache()`。
6. **别写"桌面 `get_pos` 返 None 只是没在播"**：桌面 docstring 明写两种情形（未起播 + muted），且 `music.py:426` 有 `not t` 的 0-falsy 侧道；web 只有一种（`c.playing===null`），两机制要分开写。

## 升级条件

- 若某版 Ren'Py 官方把 `renpy/audio/filter.py` 明文源码放回 SDK 树：本卡第一节"四通道"改判为"在位 ✅"、"编译通道"段作废；此时 `Allpass = Biquad` 的推断可由读源码亲验、升级为 ✅。
- 若 `_audio_filter.js` 补上 `filter.Reverb` 或修 `Comb.wet` 分支的作用域 bug：第三节 ⚠️ 项升 ✅。
- 若 web 侧引入 WebAudio sample-level loop（`AudioBufferSourceNode.loopStart/loopEnd`）：第六节"循环点"重写为"两端均原生 loop"。判据 = `rg "loopStart|loopEnd" _audio.js` 有命中。
- 若 `renpy.audio.filter.to_audio_filter` 语义被改（比如不再 wrap list→Sequence）：`music.py:728` 附近读回原样对齐即可。
