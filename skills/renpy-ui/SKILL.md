---
name: renpy-ui
description: "开发 Ren'Py screen、GUI 与样式；用于新建或修改菜单、存档、设置、对话框、按钮、布局和主题，以及界面报错排查。可改界面代码与资源，布局疑点须实机验证；剧本演出走 renpy-script，素材归位走 renpy-assets，只读体检走 renpy-deep-scan。"
---

# renpy-ui — Ren'Py 界面开发

> 语法基于 Ren'Py 8.5 官方文档考证。目标版本锚定 **Ren'Py 8.x（Python 3）**。

## 何时使用

在 Ren'Py 项目中新建/修改 screen、定制 GUI、改样式、做主菜单/设置/存档/对话框界面，或排查界面报错时。

## 开发流程（按序执行）

### 第 1 步：定位定制路线（不要跳过）

| 需求 | 路线 | 改哪里 |
|---|---|---|
| 改颜色/字体/字号/间距/尺寸 | 简单 | `gui.rpy` 的 `define gui.*` 变量 |
| 改按钮/文本框图片、界面观感 | 中级 | `gui.rpy` 变量 + 替换 `game/gui/` 下图片 |
| 改布局结构、新增组件、新界面 | 高级 | `screens.rpy`（可整文件重写）+ `style` 语句 |
| 整屏／整套界面替换（换一套 UI，剧本与调用点不动） | 整屏替换档 | 一层工程级屏名约定 + 同名覆盖回退；配方见 [references/commercial-recipes.md](references/commercial-recipes.md) 范式 E |

判据：**改"值"动 gui 变量，改"结构"动 screen**。高级定制时先调 `gui.init()` 重置样式再重新定义。查找变量的最快方式是在 `gui.rpy` 里搜 `define` + 变量名。

### 第 2 步：读参考文档（按需）

- 写 screen 骨架/组件前 → 读 [references/screen-language.md](references/screen-language.md)
- 按钮交互/数据绑定 → 读 [references/actions-values.md](references/actions-values.md)
- 样式不生效/要定义 style → 读 [references/styles-gui.md](references/styles-gui.md)
- 定制 say/choice/主菜单/存档等特殊界面 → 读 [references/special-screens.md](references/special-screens.md)
- 自定义 displayable/实时渲染小游戏（CDM、SpriteManager、shader 挂接、续帧） → 读 [references/custom-displayables.md](references/custom-displayables.md)
- 要现成、已在沙盒里跑通的界面配方（shader 应用/自定义语句/单选互斥/图鉴/tooltip/黑边/译文弹性等） → 读 [references/commercial-recipes.md](references/commercial-recipes.md)
- 界面改了不刷新／`use` 传参后看不到外层变量／屏变量自省 → 读 [references/screen-mechanics.md](references/screen-mechanics.md)
- 焦点归谁／方向键导航序／Viewport 滚出可见区点不到／rpytest 点击定位 → 读 [references/focus-navigation-input.md](references/focus-navigation-input.md)
- 改主题要覆盖到哪一层／官方系统屏积木 `_layout` 四套轨与模板 `screens.rpy` → 读 [references/official-layout-anatomy.md](references/official-layout-anatomy.md)
- 官方示例工程里的 style 组合与 screen displayable 写法样本 → 读 [references/official-tutorial-recipes.md](references/official-tutorial-recipes.md)

### 第 3 步：写代码（核心约束，违反必报错）

1. **screen 是声明式，label 是命令式**。screen 内只允许 UI 组件与控制语句（`if`/`for`/`use`/`default`/`$`/`python:` 等）；**禁止** `say`（`角色 "文本"`）、`jump`、`call`、`show`、`scene`、`play`、`menu`、`while`。label 内禁止 `vbox`/`textbutton`/`frame` 等组件语句。
2. **缩进只用空格，禁用 Tab**，全文件统一层级宽度（4 空格）。
3. **screen 不得有副作用**：screen 会被预测（predict）阶段多次执行，改存档/全局状态的操作必须放进 Action（如 `Function()`）里，不能写在 screen 求值路径上。
4. **特殊 screen 的必需 id**：`say` 界面必须含 `id "what"`（及 `"who"`、`"window"`），`input` 界面必须含 `id "input"`，NVL 当前行必须含 `id "what"`——缺 id 自动前进/CTC 会失效。
5. 组件属性名是封闭集合，不确定就去参考文档查，**不要发明属性**。
6. 生成器在生成器函数里遍历 UI 时行为未定义，screen 作用域内避免用生成器。
7. `timer 3.0 action Jump("x")` 的秒数是**位置参数**，`key "K_RETURN"` 的按键名是位置参数——别写成 `time=3.0`。
8. Python 3 语法：`print()` 必须带括号；禁 `xrange`/`iteritems`/`raw_input`。⚠️ 这条只管**写新码**；**读老工程时别拿"有 Py2 写法"判死**——引擎编译期有自动改写回退，真判据是语义病（`dict.keys()` 被下标/切片、`list.sort(比较器)`），见 `techniques/engine--Py2老语法在8.x由编译期回退自动改写-排除老件要看语义病不是语法.md`。
9. 同名 screen/style 重复定义会静默叠加或覆盖，追加代码前先搜项目里是否已有同名定义。
10. .rpy **顶层裸 `def`/函数调用是非法语句**（lint 报 `expected statement`）——类定义与工具函数必须包进 `init python:` 块（沙盒实测）。
11. **screen 无参也要写空括号 `screen name():`**——缺参数列表官方 lint 报 `The screen X has not been given a parameter list.`（受 `config.lint_screens_without_parameters` 控制，默认 True）。[SDK:renpy/lint.py:784]、[SDK:renpy/config.py:994]（8.5.3 实测复现）

### 第 4 步：静态检查 + lint

```bash
# 启发式静态检查（screen/label 边界、缩进、Py2 残留、重复定义、空 ATL 块）
# <本技能目录> = 本 SKILL.md 所在目录（相对引用，随仓库/运行时位置自适应）
python <本技能目录>/scripts/renpy_check.py <项目game目录或.rpy文件...> [--json]
# 有 Ren'Py SDK 时跑官方 lint（Windows 路径示例）
<SDK>/lib/py3-windows-x86_64/python.exe <SDK>/renpy.py <项目目录> lint --error-code --all-problems
```

静态检查报 ERROR 必须修复；WARN 需人工判断（"label 内组件语句"类 WARN 由官方 lint 以语法错误兜底确认）。手测建议：游戏内 Shift+R 热重载，Shift+I 检查任意组件的实际样式。

### 第 5 步：交付报告

附：改动文件、所用路线（gui 变量/screen 重写）、检查结果（静态检查 + lint 输出摘要）、遗留 WARN 说明。

## 最小示例（新界面 + 按钮交互）

```renpy
screen stats_screen():
    tag menu                      # 同 tag 界面互相替换
    modal True
    add "gui/overlay/confirm.png"
    vbox:
        spacing 12
        textbutton _("关闭") action Return()
        textbutton _("跳转") action Jump("ch2_start")
        bar value VariableValue("hp", range=100)

label show_stats:
    call screen stats_screen      # call 等待交互，Return() 的值进 _return
    "你选择了 [_return]"
```

`show screen`（持续显示直到 hide）/ `call screen`（等待交互返回 `_return`）/ `use`（编译进当前 screen，无独立生命周期）三者的差异与完整组件速查见参考文档。

## 界面文案能不能被译

- **可提取形态只有四种**：`_ "字面量"`／`__`／`___`／`_p`，且括号内必须是**字符串字面量**（[SDK:translation/scanstrings.py:33-41]）。`_(some_dict.get(key))`（实参不是字面量）与裸字典字面量 `"文本"` **一律不进骨架**——表现为"骨架里没有这些串"，真因是没包 `_()`，不是引擎不支持。
- **正解优先级**：① 写成 `_("字面量")`；② 用 `config.translate_additional_strings_callbacks` 回调把运行期字符串喂进扫描（[SDK:config.py:1531-1532]）；③ 自定义语句实现 `get_translation_strings`（菜单 caption 就是引擎自带这条路，[SDK:ast.py:1880-1886]）；④ 兜底才手写 custom_strings.rpy。字体链与语言级字体见 `references/styles-gui.md`。
- **布局判定不得用静态估算定案**：估宽表推出的溢出只列"疑点"；实际渲染数值走 `renpy-renforge`（bounds/对比度）或 `renpy-visual-scan`（截图判读），报告里把**静态可证**与**必须实机**分开列。
