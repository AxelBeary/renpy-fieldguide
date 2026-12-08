# lint 只查语句级音频，函数级调用与动态拼接文件名不查

## 适用场景

用官方 `lint` 做音频资源完整性门禁、或判断"缺音频能不能靠 lint 兜住"时。也适用于评估 `asset_audit.py`
这类自建扫描器的必要边界——它不是多余的，但覆盖的确实是另一块。

## 做法

三档写法，lint 行为不同（8.5.3 实测）：

| 写法 | lint 是否报 | 报告形态 |
|---|---|---|
| `play music "x.ogg"`（语句级，字面量文件名） | ✅ 报 | `game/script.rpy:7 'x.ogg' is not loadable` |
| `define audio.x = "y.ogg"` 后 `play music audio.x` | ✅ 报 | 同上，报的是解析后的真实文件名 |
| `$ renpy.music.play("z.ogg", "music")`（函数级） | ❌ 不报 | 无任何提示 |
| 文件名由变量拼接 / 运行时计算 | ❌ 不报 | 同上 |

结论口径：**lint 查的是"能在编译期解析出字面文件名的音频引用"**，不是"音频文件是否存在"这个整体。
所以：走 `play`/`stop`/`queue` 语句 + `define audio.*` 的项目，lint 已经能抓到大部分缺失；
但凡用函数级 API 或动态文件名的部分，必须靠自建清单比对（`assets_map.md` + `asset_audit.py`）兜底。

**典型形态（2026-09-23 并入本批 lemmasoft tid 69050 一路）："逐字符音效池"**——表内第 3、4 行的叠加版，一条链上四个环节各自都避开 lint 的可见面：

1. 候选音名写成一份 Python 列表，运行时用 `renpy.random.choice` 从里面抽一个，抽中的是个**变量**；
2. 播放在**函数级 API** 上做（那个自建函数里调 `renpy.music.play(变量, channel=...)`），不写 `play sound` 语句；
3. 用的 channel 是 `init python:` 里 `renpy.music.register_channel(...)` 自造的，连 mixer 都是新名字，所以它也不属于任何一条内置音频语句会解析的通道；
4. 收尾那一声虽是个字面文件名，但同样走函数级播放 ⇒ 字面量在源码里看得见，lint 仍然不查。

净效果：**缺 ogg 时 lint 零报、发行包里那一声静默不响**，只有资源对账能抓到。要复现这种形态的检测，`asset_audit` 侧得把"字符串常量里带音频扩展名"也算引用面（不限于 `play`/`define audio.*` 两种模式），否则同样漏。⚠️ 本条只是给既有四行表补一个真实世界样本，**未另起靶子工程重跑 lint**。

复现命令（Windows，须用 SDK 内置解释器，见姊妹卡）：

```powershell
Remove-Item <lab>\game\cache -Recurse -Force -EA 0
Get-ChildItem <lab> -Recurse -Include *.rpyc | Remove-Item -Force
& "<RenPySDK>\lib\py3-windows-x86_64\python.exe" "<RenPySDK>\renpy.py" <lab> lint
```

## 出处

- ✅ 本项目 2026-09-10 实测，Ren'Py SDK 8.5.3.26051504，靶子工程
  最小工程三档写法同处一文件，退出码 0、只报两条 `is not loadable`）
- 取证链：D 路人手取料批次的子代理先提出该仓既有记录口径过宽，主代理独立复现后确认
- `[DOC:cli.html]` 对 lint 只有一句能力描述：`This runs a Lint report on the game.`（等价启动器的 "Check Script (Lint)" 按钮），**没有任何音频覆盖范围的承诺**
- lemmasoft Cookbook tid 69050「[Code][Example-Game] Real Typewriter Dialogue/Narration」+ 附件 `typewriter_function.rpy`（授权未细分 → 按版权保留处理，只拆形态、代码一行不搬）——「典型形态：逐字符音效池」那条样本的出处。本批在本机该附件副本上核到四个环节各自的落点：音名候选列表在 Python 函数里由随机抽取取得（列表内是带 `audio/` 前缀的字面文件名）、播放在函数级调用上、所用 channel 与 mixer 由 `init python:` 里注册自建、收尾那一声虽是字面文件名却同样走函数级播放。台账另有一条同族结论未并入本卡（自造 mixer 要让玩家能调必须自己在偏好屏加滑杆），属官方文档明文，见该帖档

## 验证状态

✅ 一手实测。Ren'Py SDK 8.5.3.26051504，Windows，2026-09-10。三档写法同处一文件，一次 lint 跑出两条
`is not loadable`（语句级与 `define audio.*`），函数级那行零提示，差异可重现。
本条是**修正既有记录**而非新增知识：旧口径「lint 不检查音频文件是否存在」过宽，已同步改
`AGENTS.md` 与 `docs/WORKFLOWS.md` 两处活台账；历史快照（`（未公开的内部台账）`、
`（未公开的内部台账）`）仍留旧说法，不追溯改写，引用时以活台账为准。

⚠️ 「典型形态：逐字符音效池」（2026-09-23 并入 tid 69050 一路）：**样本一手**（附件源码读法，四处写法本批已复算），**"lint 对它零报"这一半沿用本卡上面 2026-09-10 那轮实测的口径**，本批未另起靶子工程重跑一次 lint。要升 ✅，在靶子里照这四处写法各加一条、清缓存后跑一次 lint 看是否仍零报即可（顺带能验 `asset_audit` 侧要不要把"字符串常量里带音频扩展名"纳入引用面）。

## 反例

- **不要**把本条理解成"lint 能替代资源对账"。函数级与动态名这两块它完全看不见
- **不要**因为 lint 报了 `is not loadable` 就以为所有缺失都被查过了——同一工程里换种写法就静默
- **不要**照抄本仓旧口径"lint 不检查音频文件是否存在"。该表述 2026-09-10 已修正，
  历史快照（`（未公开的内部台账）`、`（未公开的内部台账）*.md`）
  仍留着旧说法，引用时以 `AGENTS.md` 与 `docs/WORKFLOWS.md` 为准
- ⚠️ 一个新增的假绿灯陷阱：若在靶子 `init python:` 里 `import renpy`，会击穿引擎 common 代码，
  并因 `lint_play_music` 外层 `except Exception: pass` 让缺失音频检查**静默失败**——
  看起来"lint 没报"其实是检查根本没跑完

## 升级条件

与 `engine--lint-跑前必须清缓存且空输出不等于通过.md`、
`engine--renpy-exe-不吃-lint-参数必须用内置-python-跑-renpy-py.md` 共同构成"官方 lint 能力边界"三件套。
若后续实测补出 `label 可达性`、`image 存在性`、`翻译完整性` 各自的"查/不查"分档，应合并成
一张 `lint 能力边界` 事实卡放 `docs/facts/`，本卡退化为其中的音频小节。
