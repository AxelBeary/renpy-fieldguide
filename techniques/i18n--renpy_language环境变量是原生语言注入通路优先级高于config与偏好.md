# RENPY_LANGUAGE 环境变量是引擎原生语言注入通路，优先级高于 config 与游戏内偏好

## 适用场景

需要**以指定语言启动游戏**的一切自动化场景：多语言视觉巡检批量截图、逐语运行时验证、翻译回归测试、给母语子代理产出各语实机画面。凡是「不想靠点翻译后的按钮切语言」的场合都适用。

不适用于：只想在运行时中途切语言（那用 `renpy.change_language()`），或想改**默认**语言发布给玩家（那用 `config.language`，它是本条通路的第二优先级）。

## 做法

给每个进程设一个环境变量即可，**不需要**写配置文件、不需要在 init 里调 `renpy.change_language()`、不需要点任何翻译后的按钮：

```
RENPY_LANGUAGE=de_DE
```

多语言并行时每进程一个值。引擎源码里的通路（`[SDK:renpy/common/00start.rpy:84]`）：

```python
language = os.environ.get("RENPY_LANGUAGE") or config.language or _preferences.language
renpy.change_language(language, force=True)
```

- 优先级：环境变量 **>** `config.language` **>** 游戏内语言偏好（`_preferences.language`），且是 `force=True` 强制切换
- 函数 `_init_language()` 定义在 `init -1600 python`，**调用点在 `label _start` 进主菜单前**，另在 load / after_warp / replay 后各调一次（`[SDK:renpy/common/00start.rpy:119/153/185/217]`）
- 因为走的是 `change_language`，`translate <lang> python:` 与 `translate <lang> style:` 里的字体覆写会一并生效

**自证语言到底切没切：读 `_preferences.language`，不要读 `config.language`。**
`change_language()` 内部写的是 `renpy.game.preferences.language = language`（`[SDK:renpy/translation/__init__.py]`），
**它不修改 `config.language`**。所以探针里拿 `config.language` 当判据是错的指标——
它即使显示 `None` 也不能说明语言没生效。两道正确自检：

1. `str(_preferences.language)` 应等于目标语言码；
2. 行为级自检：取一个**已知有译文**的串跑 `$("那个串")`，返回译文才算真生效。

另注意 `renpy.list_languages()` **不是 8.5.3 的导出函数**（实测 `AttributeError`），
想枚举可用语言不能靠这个名字。

## 出处

`[SDK:renpy/common/00start.rpy:84]` 与同文件 119/153/185/217 四处调用点，2026-09-22 在 8.5.3.26051504 源码逐行亲读。实战侧：《海风友别》九语巡检批用本通路一次生效；另一项目（某在制项目，十一语）原先自写 `scan_lang.txt` + `renpy.change_language()`，属可用但更绕的替代路径。

## 验证状态

✅ 一手（源码级，8.5.3.26051504 / Windows / 2026-09-22）：优先级链与 `force=True` 均源码亲读坐实，调用时机四处逐个核过。

⚠️ 「设了环境变量就一定切成目标语言」这一步**本机未实机跑通**——需要起 GUI 进程，沙箱拦。实战侧两个项目的成功记录属 📋 单实证级。落地时**必须**回读一张截图确认语言真的切了，不得以「没报错」当成功。

🔁 2026-09-28 追加一例反面教材（renpy.cn 掘金批探针）：在**无 `options.rpy` / 无 `gui.rpy` 的最小探针工程**里设了
`RENPY_LANGUAGE` 并在 label 里直调 `renpy.change_language()`，两次都读到 `config.language` 仍为 `None`，
当时误判为「通路失灵」——**实际是判据选错**（见上）。该例**未推翻本卡的优先级链**
（源码侧 2026-09-22 已逐行亲读），但它说明：在一个连 `gui` 模块都没有的裸工程里，
`change_language` 的 `run_blocks()` 路径会碰 `renpy.store.gui._defaults`，**翻译环境搭不起来的成因本批未查明**。
⇒ 要验证多语言行为，请在**带完整工程模板（含 gui）的工程**里测，不要拿裸探针工程下结论。

## 反例

- **生效时机不是 init 期，是进主菜单前**。后果：init 期读语言来决定字体或配置的分支**不会**自动跟着环境变量走。那类覆写必须写在 `translate <lang> python:` / `translate <lang> style:` 块里才可靠。参见姊妹卡 `i18n--字体覆盖必须用translate-style块gui变量法在8.5.3实测不生效.md`。
- **拿 `config.language` 当「语言切过了没有」的判据**——错指标。`change_language` 只写
  `_preferences.language`，不写 `config.language`。据此误判会把「通路正常」读成「通路坏了」。
- **语言码写错不会报错**，会静默回落到 `config.language` 或偏好值，症状是「截图全是源语言」，极易误判成「译文整语缺失」。发射前先核语言码与项目 `game/tl/` 下的实际目录名一致。
- **别用它做发布默认语言**：环境变量是进程级的，玩家机器上不存在。发布默认语言用 `config.language`。
- 老引擎版本是否同构**未核**：本条只锚 8.5.3。给 8.4 及更早版本套用前须先读该版 `00start.rpy` 确认通路存在。

## 升级条件

已升级进 `skills/renpy-visual-scan/references/harness-template.md` 第三节「语言注入走引擎原生通路」，并登记进本仓 `AGENTS.md`「已知的引擎坑」。单卡继续保留的理由：它的适用面超出视觉巡检（任何逐语运行时验证都用得上），并进技能后会失去被独立检索到的机会。
