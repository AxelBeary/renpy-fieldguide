# MusicRoom 没有 unlock 方法，解锁判据是"这台机器听过没有"；提前解锁只能在 add 期钉死

## 适用场景

用官方 `MusicRoom`（引擎自带的音乐房间/原声带回听界面）时，想让**某一首曲子在玩家还没在游戏里听到它就先出现在列表里**，
或者反过来想**在剧情推进到某处时才解锁某首 BGM**。

也适用于：看到 `Gallery` 有 `unlock()` 就以为 `MusicRoom` 也有、于是写出 `mr.unlock("x.ogg")` 的人——
那会直接 `AttributeError`。

不适用：图像鉴赏（那是 `Gallery`，它**确实有** `unlock()` / `unlock_image()`，两条通路不要混）。

## 做法

**先认清引擎给的两个不对称事实**（8.5.3 源码亲读）：

| | `Gallery`（图像鉴赏） | `MusicRoom`（音乐房间） |
|---|---|---|
| 有没有"解锁"setter | **有**：`unlock(*images)`、`unlock_image(...)` | **没有**，一个都没给（8.6.2 四通道复核 `MusicRoom.unlock` 仍 0/0/0/0；`Gallery.unlock` 仍存在） |
| 判"是否已解锁"的依据 | 自己的解锁集合 | `renpy.seen_audio(filename)` |

`MusicRoom.is_unlocked()` 的全部逻辑就是两条：

1. 该曲在 `self.always_unlocked` 集合里 → 已解锁；
2. 否则 → 问 `renpy.seen_audio(filename)`。

而 `always_unlocked` **只能通过 `add()` 的参数在登记那一刻设定**，没有事后可改的接口。

所以可用的路只有三条，各有明确代价：

- **路 A：登记时就钉死**。`mr.add("song.ogg", always_unlocked=True)`。
  代价是它**无条件永远解锁**（不是"玩到某处才解锁"），因此只适合"原声带全部开放"这类需求。
- **路 B：直接播放一次就自动解锁**。`is_unlocked` 认的是 `seen_audio`，
  所以任何一次真实播放都会让该曲永久出现在音乐房间里。
  ```renpy
  $ renpy.music.play("song.ogg", channel="music")   # 听过一次 = 解锁
  ```
  代价是玩家**必须真的听到**，不能悄悄解锁。
- **路 C：自己做一层门槛**。把"该不该显示这首歌"的判断从 MusicRoom 挪到自己的数据里
  （例如自建 `seen` 集合 + 自定义音乐房间屏），官方 MusicRoom 只当播放引擎用。
  需要"剧情到 X 才解锁 BGM"时，**这是最省事的一条路；另一条候选是直接覆写 `MusicRoom.is_unlocked`（本机实跑 2026-10-10 探针 P8 已证该方法在类上存在，但覆写效果未实机 ❓）**。

**两条必须知道的持久化语义**（决定路 B 能不能用）：

- `seen_audio` 定义在引擎的 **persistent 导出模块**里，官方原话是
  "played at least once on the current user's **system**"——
  ⇒ **解锁状态跟着这台机器/这个用户走，跨存档、开新档也还在**。
  想"每档重新解锁"的玩法不能靠它。
- `seen_audio()` 第一件事是 `re.sub(r"^<.*?>", "", filename)`，
  **把文件名开头的 `<...>` 标记剥掉再比对**。
  ⇒ 用 `<loop 3 to 30>song.ogg` 这类带标记的名字登记与播放时，"听过没有"是按**去掉标记后的名字**算的。
  登记名与播放名一个带标记一个不带，判据仍然对得上；反过来想靠标记区分两个版本则不行。

## 出处

- `[SDK:renpy/common/00musicroom.rpy]` — `MusicRoom.add(filename, always_unlocked=False, action=None)`、
  `is_unlocked()` 的两条判据、`unlocked_playlist()` 的过滤；全类**无 unlock 方法**（2026-10-10 沙盒探针 P8 实跑：`dir(MusicRoom)` 里含 unlock 的只有 `is_unlocked` 与 `unlocked_playlist`；构造签名实测为 `(self, channel='music', fadeout=0.0, fadein=0.0, loop=True, single_track=False, shuffle=False, stop_action=None)`——**无 `name` 形参**，靠 `name=` 构造会 `TypeError`）
- `[SDK:renpy/common/00gallery.rpy]` — 对照组：`Gallery.unlock(*images)` 与 `unlock_image(...)` 确实存在
- `[SDK:renpy/exports/persistentexports.py]` — `seen_audio()` 位于 persistent 导出模块、
  docstring 的 "current user's system" 措辞、以及开头剥 `<...>` 标记的那行正则
- 社区一手：renpy.cn 掘金批 tid 198（小猪），报告"没有 setter、播放即自动解锁"——**本批已升为源码证实**
- 查重记录：本仓 `techniques/`、`docs/official-extracts/`、`skills/` 三目录搜
  `MusicRoom` / `always_unlocked` / `is_unlocked` 此前**零覆盖**
  （仅 `qa--官方-lint-不查-label-可达性…` 提过"官方已实现 MusicRoom，别自己造"、
  `gui--可堆叠背包与商店…` 引用过 `00musicroom.rpy` 的**屏形状**，均非本条）

## 验证状态

✅ **一手（源码级）**：无 unlock 方法、`is_unlocked` 两条判据、`always_unlocked` 只能登记期设定、
`seen_audio` 属 persistent 且剥 `<...>` 标记——四件事全部在 8.5.3 源码上逐行读到，可回读复算。
与 `Gallery` 的不对称也是直接对比两个 common 文件得出。

❓ **未实机跑**：本卡没有做"播一次后音乐房间列表确实多出该曲"的运行时验证；
`persistent` 跨存档行为属源码与官方 docstring 口径，未独立探针。
落地成玩法前建议先跑一次最小复现。

## 反例

1. **`mr.unlock("song.ogg")` 会直接抛 `AttributeError`**——这是本卡存在的头号理由。
   写过的第一反应应是改走路 A/B/C，而不是去找"是不是名字不对"。
2. **不要用"偷偷播 0 秒"来骗解锁**。`seen_audio` 记的是真实播放，
   用极短音量或立刻 stop 去伪造，本批未测是否真能落记录；
   而且它会真的占用该通道的播放状态。要门槛就走路 C。
3. **别把 `always_unlocked=True` 当"默认解锁、后面可关"**。它没有任何配对的关闭接口，
   钉下去就是永远开。需要可关就是路 C。
4. **跨存档共享解锁这件事，对"每章重新收集"类玩法是特性不是 bug**，
   但对"新档从零开始"的设计是硬冲突。用本卡前先确认你要的是哪一种。
5. **图像鉴赏不要照抄本卡结论**：`Gallery` 有 setter，机制完全不同。

## 升级条件

- 若官方给 `MusicRoom` 补上 `unlock()` / `lock()`，本卡的路 C 大半可省，
  降级为"持久化语义"一条；升级判据 = 读该版 `00musicroom.rpy` 有无 unlock 定义。
- 若 `seen_audio` 从 persistent 改为按档记录，本卡"整机持久"那条作废。
- 与 `audio` 主题下的其他卡合并：本仓 `audio` 主题此前**无独立卡**
  （词表注明"音频自动定义那条挂在 `asset--` 下"），本卡是该主题第一张。
  待攒到"通道注册与断点续播""音量曲线响度不一致""循环标记掐头去尾"三条以上时，
  合并成 `skills/renpy-music` 的"引擎音频接口边界"参考页。
