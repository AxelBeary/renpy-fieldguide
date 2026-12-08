# 生成期字符串扫描只认四函数名与字面量，其余写法一律白包

## 适用场景

判断「这串到底进不进 strings 翻译表」：写要可翻译的界面文案时、跑 `translate` 后发现某串没生成词条时、审代码里 `_()` 用法时。

## 做法

- 生成期扫描只认**四个函数名 + 字符串字面量**：`_` / `__` / `___` / `_p`（STRING_RE [SDK:renpy/translation/scanstrings.py:33-41]，eval 取值 [:133]）。`_(x)` 变量、`_("a" + b)` 拼接、f-string 一律扫不到 → 不进 strings 表 → 不生成词条，且**静默无报错**。
- 四名分工 [SDK:renpy/minstore.py:90-101]：`_` 纯标记、运行时零动作（显示期才翻）；`__` 调用即翻但仍入表（可能二次翻译）；`___` 翻译+按调用点局部变量插值；`_p` 多行段落折叠。
- 插值正解：字面量整串含占位符作键、译文保留占位符；动态值用 `!t` 旗标，插值显示期对取值调 translate_string [SDK:renpy/substitutions.py:282-283]；或先 `__(值)` 取译文再插值（某在制项目 interlude 的合规通路）。
- 同形多义必加 `{#上下文标签}`：生成期参与分键、显示期剥除重查 [SDK:renpy/translation/__init__.py:558-561]。
- 运行期动态查表（`__(title)` 类）生成器收不到，词条须手写进 custom_strings 类文件兜底。
- menu caption 与 Character 显示名经 additional_strings 自动收进扫描 [SDK:renpy/ast.py:1880-1900]。

## 出处

- 源码逐行核对：a1-findings.md §5/§6——[SDK:renpy/translation/scanstrings.py:33-41、43-66、133]、[SDK:renpy/minstore.py:90-101]、[SDK:renpy/substitutions.py:282-283、364-370]、[SDK:renpy/translation/__init__.py:548-566、558-561]、[SDK:renpy/ast.py:1880-1900]。
- 实战佐证（只给路径行号）：某在制项目 interlude 动态查表 game/script.rpy:208-218，靠 tl/en_US/custom_strings.rpy 手写词条兜底（projects-findings.md §一3）；某在制项目 musicroom.rpy:158-172 `_()` 配 `{#…}` 标签用例（projects-findings.md §二3）。

## 验证状态

✅ 源码级逐行核对（8.5.3，扫描机制为纯源码事实）；本批沙盒实测的是姊妹卡的运行时空译文行为，本条「白包即词条缺失」未单独探针，实战两项目的手写词条兜底痕迹佐证机制成立。

## 反例

- 三种白包形态：`_(x)` 变量、`_("前缀" + var)` 拼接、f-string——词条静默缺失，无任何报错，上线才发现。
- `_("...".format(n))` 类内联格式化：插值不自动翻译，别指望生成器替你展开。
- 别以为 `__()` 比 `_()` 更高级就到处用：调用即翻 + 仍入表，有二次翻译风险；SB 用它于 Character 定义是「显示期再翻」的保守选择，动态场景配手写词条才闭环。

## 升级条件

与既有卡 `i18n--可翻译字符串必须用-_-包裹漏包角色名会整语缺失.md` 成对（那张讲「哪些必须包」、本卡讲「怎么包才收得进」）；两卡与 `_p` 用法攒齐实操案例后，合并进 renpy-script「可翻译性写作纪律」节或并入 renpy-vn-translation。
