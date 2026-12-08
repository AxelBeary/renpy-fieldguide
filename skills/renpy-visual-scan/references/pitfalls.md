# 坑全表（合并去重，带验证状态）

触发条件：**报任何缺陷之前**先来这里查一遍是不是探针自伤；写新探针前扫一遍；某路截图 0 张或结果诡异时按症状反查
适用范围：Ren'Py 7.x–8.5.x｜Windows｜构造态与导航态通用（标注例外）
失效条件：对应引擎行为被修 ｜ 复核到期：SDK 版本绑定（✅一手项锚 8.5.3，其余按标注）

---

## 验证状态图例

- **✅一手**：本技能建立时在 8.5.3 SDK 源码里核过，给了 `[SDK:路径:行号]` 锚
- **🔁双实证**：两个独立项目各自撞到同一现象（可信度最高的经验级证据）
- **📋单实证**：一个项目实测踩过，本机无复现条件
- **❓未证实**：推理合理但未核
- **🔧作者建议**：配方提案，未经独立复跑；经一次独立复跑后升 📋单实证

## A. 最高优先：探针自伤（会造成"产品缺陷"假象，比真缺陷更贵）

| # | 症状 | 根因 | 处置 | 状态 |
|---|---|---|---|---|
| A1 | 各语齐报"显示中文/漏译"，且形态是"选项是译文、选项后台词是中文" | 在游戏脚本**中段**插了语句做标记 → 行号漂移 → Say 与诗歌块 ID 失配 → 译文静默回落源文。strings 块按文本匹配所以不受影响，才造成这种极迷惑的半截症状 | **禁止**在脚本中段插任何语句。marker 放文件末尾，或干脆不用 | 📋单实证（九语齐报假漏译，差点开出九张假翻译工单） |
| A2 | 子代理报"译文未生效" | 同上，或语言注入通路没生效 | 主代理**必须**先交叉核 tl 源文件再决定要不要开工单 | 🔁双实证 |
| A3 | 日志全 True，但某帧拍的是设置页/标题历史页 | `renpy.screenshot` 返回值只表示"存盘成功"，不表示"当时屏上是目标页" | 验收以图像内容为准，**绝不**以日志为准 | 📋单实证 |
| A4 | 菜单选定后剧情一路冲到章节尾、自动回标题、历史清空 | `until` 循环的点击是 60fps 级，命中后残余点击积压在队列里 | 关键帧紧跟 until 命中立刻拍，或 `pause 5+` 排空 | 📋单实证（导航态） |
| A5 | `until <文本>` 提前命中 | TTS 全文匹配，root tts 含屏上所有文字，译文句子可能包含选项前缀 | pattern 取唯一长串 | 📋单实证（导航态） |
| A6 | `until <文本>` 直接匹配失败 | 法语 nbsp（U+00A0）与弯撇号（U+2019）让全串匹配失败 | pattern 改短前缀避开渲染差异 | 📋单实证（导航态） |
| A7 | 溢出测试只截到首词，长文本没显示完 | `options.rpy` 的 `default preferences.text_cps = 18` 覆盖了 init 里的设置。执行序：`python early` → `init` → `default` → `label` | 要覆盖 default 值**必须**在 label 里设（`preferences.text_cps = 0`） | 📋单实证 |
| A8 | 泰文帧报 tofu 方块，但产品本身没问题 | harness 里硬编码的中文测试串喂给了泰文字体 | 测试串**必须**按语言本地化（补 `translate <lang>:` 块），或按语言换串。报缺字前先确认串的语言与字体匹配 | 📋单实证（假警报） |
| A9 | 部分副本探针炸、部分不炸，症状诡异不一致 | init python 里写了该引擎版本**不存在**的 config 项会当场炸整个探针文件；部分副本因缓存侥幸未炸 | 写 config 前 grep 该版引擎源码确认变量存在；别把这种不一致误判成"某语言特有问题" | 📋单实证（8.4.1 无 `config.pause_on_unfocus`） |

## B. 引擎选择与版本

| # | 症状 | 根因 | 处置 | 状态 |
|---|---|---|---|---|
| B1 | 主菜单 `python hide` 挂死、restart 后卡异常、`ShowMenu("save")` 无响应 | 用新版 SDK（8.5.3）跑按老版（8.4.1）写的游戏：新版 `_layout`（如 screen_main_menu）与游戏自带 screens.rpy 冲突 | 视觉巡检**必须**用项目配套引擎。"能用 SDK 就 SDK"在此场景**不成立** | 📋单实证（烧掉整条 SDK 路线） |
| B2 | 照抄另一代 DSL 语法直接报错 | 两代 testcase DSL 不通用 | 先读目标引擎 `renpy/test/testparser.py` 的 `@test_statement` 清单 | ✅一手（8.5.3 侧）＋📋（8.4 侧） |
| B3 | `Exception: config.xxx is not a known configuration variable` | 凭记忆写配置名 | 改配置前 grep SDK 源码 | 📋单实证 |
| B4 | 8.5+ 想要基线回归却发现 diff 从不触发 | 内置 screenshot 的参考图查找路径在副本内，副本销毁即基线销毁；参考图不存在时只存图不比对、直接通过 | 基线图存副本外稳定目录，每轮复制进副本；并故意改一处 UI 自证 diff 会触发 | ✅一手 `[SDK:renpy/test/testast.py:1471]`、`[SDK:renpy/test/testsettings.py:68]` |

## C. 引擎行为限制（诚实登记为采集缺口，不硬刚）

| # | 限制 | 绕法 | 状态 |
|---|---|---|---|
| C1 | 主菜单/选项上下文里 `ShowMenu("save")` 不生效（引擎禁止无游戏状态开存档页） | 从正常游戏流程内到达（先真实存档），或登记为未覆盖 | 📋单实证（多轮绕法均失败） |
| C2 | `drag` 滚条对 game_menu viewport 只生效一部分，双次拖拽仍到不了真底部；且拖没拖成功**不报错**——相邻帧逐像素相同曾整批作废 | 先跑采集有效性断言（相邻帧同 sha256 即滚动未生效，重采或改显式视口 API），仍到不了底才降级源文侧兜底；缺口写进报告 | ✅一手（8.4.1 拖拽残缺）＋🔧批 3 补断言配方 |
| C3 | `modal True` 屏幕（confirm/input）拦截所有交互，自动化脚本卡死、点按钮无反应 | **禁止**show；改用非 modal 仿制 frame，或登记缺口 | 📋单实证 |
| C4 | 内置 choice 屏要对象属性（`i.caption`）不是字典，喂 dict 报 `AttributeError: 'RevertableDict' object has no attribute 'caption'` | 用 `types.SimpleNamespace(caption=..., action=...)` | 📋单实证 |
| C5 | 覆盖的 screen 里带副作用 timer，在游戏内被 show_screen 重触发 → `JumpOutException` | timer 与键绑定加上下文条件保护（如 `if main_menu:`） | 📋单实证 |
| C6 | `renpy.music.get_pos()` 可能返回 `None` | 必须处理（本仓已有登记） | ✅一手（既有技巧卡） |
| C7 | 默认"有变化才重绘" | 实时画面需主动续帧（本仓已有登记） | ✅一手（既有技巧卡） |

## D. 落盘、路径与 CLI

| # | 症状 | 根因 | 处置 | 状态 |
|---|---|---|---|---|
| D1 | 截图不在 saves/、也不在 AppData，找不到 | `renpy.screenshot(相对路径)` 落在**进程工作目录** | 用 `os.path.join(renpy.config.gamedir, "saves", 名字)` 构造绝对路径 | 🔁双实证（两项目独立撞到） |
| D2 | 游戏启动后 1 秒内退出，无 traceback | 在 init 里赋值 `config.savedir` | 回退赋值，改用 `--savedir` CLI 参数 | 📋单实证＋✅一手（`[SDK:renpy/main.py:432]` 证实 CLI 覆盖是官方通路） |
| D3 | 语言没切过去，或切了但字体没跟着变 | 自己写配置文件再调 `renpy.change_language()`，时机与优先级都不如引擎原生通路 | 用环境变量 `RENPY_LANGUAGE`（优先级高于 config 与偏好，且 force） | ✅一手 `[SDK:renpy/common/00start.rpy:84]` |
| D4 | 写日志时 `encoding` 参数不生效、或 `os.open` 行为怪异 | init python 里 `os.open` 是底层 fd 版；`open` 被 renpy.compat 遮蔽不吃 `encoding` | 用 `import io; io.open(path, "ab")` | 📋单实证 |
| D5 | harness 定义的 `label start` 没生效，仍走原 start | 引擎按路径字母序处理文件，重复 label 最后定义者赢；`_visual_scan.rpy` 排在 `scripts/` 之前被覆盖 | 文件名改 `zzz_` 前缀，并开 `config.allow_duplicate_labels = True` | 📋单实证 |
| D6 | `NameError: name 'name' is not defined` | 覆盖 `label start` 时跳过了原 start 里给后续代码用的变量赋值（如 `renpy.input()` 设 `name`） | 覆盖前先读原 start，补齐依赖变量 | 📋单实证 |
| D7 | 内置 screenshot 语句给的绝对路径没生效、图落到别处 | 它把路径强制拼到 `<basedir>/tests/screenshots/`，源码里先 `lstrip("/")` | 导航态用内置语句就接受它的落点；要自定义绝对路径就用 `renpy.screenshot()` | ✅一手 `[SDK:renpy/test/testast.py:1491]` |

## E. 调度与环境

| # | 症状 | 根因 | 处置 | 状态 |
|---|---|---|---|---|
| E1 | `Start-Process` 表面打印成功、实际 0 进程；或第一次成功第二次"拒绝访问" | 沙箱拦 GUI 子进程，且有启动次数限制 | 发射后**必须**数进程；运行时验证交用户本地终端 | 🔁双实证（两项目各自撞到，症状略不同） |
| E2 | 双实例同副本互踩：日志行缺失、时间戳错乱 | 同一游戏目录双实例同跑，引擎启动清 `.rpyc` 与缓存 | 每语独立副本；发射前清场数进程 | 🔁双实证 |
| E3 | persistent / 存档互相污染 | Windows 上落 `%APPDATA%/RenPy/`，多实例共享 | 每语独立 APPDATA 重定向 + `--savedir` 双保险 | 📋单实证（`--savedir` 对 persistent 的隔离效果**待实测**） |
| E4 | 多路并行时耗时远超单路预估 | 首轮全量编译每副本约 1–2 分钟，并行放大磁盘/CPU 竞争 | 轮询超时给足；探针小改只触发增量编译 | 📋单实证 |
| E5 | PowerShell 多行数组 `ParserError: 意外的标记` | PS 数组字面量比 bash 严格：同行多字符串需逗号分隔，robocopy 的 `/XD 路径1 路径2` 每个元素须独占一行 | 每个数组元素独占一行 | 📋单实证 |
| E6 | 管道里 Python 输出的中文全乱 | PowerShell 管道双重编码，仅设 `PYTHONIOENCODING` 无效 | 让脚本自己 `write_text(encoding="utf-8")` | ✅一手（本仓既有登记） |
| E7 | 从顶层 shell 直接调 `Robocopy.exe` / `renpy.exe` 报"拒绝访问" | 沙箱对顶层直接调用的限制 | 从 `pwsh -File` 脚本内部调用则放行 | ✅一手（本仓既有登记） |

## F. 判读阶段的假阳性（主代理必须亲自洗）

低分辨率图上**代理目视不可信**，字形判定以码点为准。实测洗清的三类：

| 疑点 | 真相 | 洗清方法 |
|---|---|---|
| 英文帧出现"全角冒号" | 纯 ASCII 冒号 | 亲跑一行 Python 打印该串逐码点 |
| 法文撇号异常 | U+2019 + U+00A0，法语排版合规 | 同上，比对法文规范 |
| 韩文某行位移 | 居中排版本来的效果，非缺陷 | 看该屏对齐方式，不是看单行 |

⇒ 纪律：任何"字形/标点异常"条目，主代理**必须**码点复核后才能进硬伤档；复核不了的降级为存疑并注明"未复核"。
