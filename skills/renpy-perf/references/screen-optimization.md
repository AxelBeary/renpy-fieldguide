# Screen 优化六条与 Const/Pure 机制

触发条件：GUI/HUD 卡顿、screen 每帧重算、缓存不命中。
适用范围：Ren'Py 8.x（screen language + Python 表达式求值链）。
失效条件：引擎改动 pyanalysis 静态分析器时 ｜ 复核到期：SDK 版本绑定。

---

## 官方六条（逐条来自 screen_optimization.html）

`[DOC:screen_optimization.html]` ✅一手

### 1. 带参数列表的 screen 比 add 传参更省

```renpy
# 推荐：参数化
screen test(a, b):
    text "[a]"
    text "[b]"

# 较贵：通过 add 传 displayable
add Expression(some_computation())
```

参数化 screen 引擎能识别不变参数走缓存。

### 2. start_predict_screen / stop_predict_screen

```python
renpy.start_predict_screen("my_screen")   # 提前进入缓存
renpy.stop_predict_screen("my_screen")    # 退出预测（不再需要）
```

适合：即将弹出的 HUD/菜单，提前加载避免首帧卡顿。

### 3. 自定义 Action 必须写 `__eq__` 才能命中缓存

```python
class MyAction(Action):
    def __init__(self, value):
        self.value = value
    def __eq__(self, other):
        return isinstance(other, MyAction) and self.value == other.value
    def __call__(self):
        ...
```

不写 `__eq__` → 每次比较返回 False → 缓存全失效 → 每帧重算。

### 4. `renpy.const()` / `not_const()` / `pure()`

| 函数 | 语义 | 引擎行为 |
|---|---|---|
| `renpy.const(x)` | 标记为常量 | 缓存结果，不重算 |
| `renpy.not_const(x)` | 标记非常量 | 每帧重算 |
| `renpy.pure(x)` | 标记纯函数 | 同输入→同输出，可缓存 |

`[SDK:renpy/pyanalysis.py:187,205,223]` ✅一手

### 5. `define` 即 const；`text "[t]"` 才 const；`_()` 是 pure

- `define foo = 42` → 引擎自动视为常量
- `text "[variable]"` 中 `variable` 来自 `define` → const 路径
- `_("translatable")` → pure（同输入同输出，可缓存）
- `text "hello"`（无插值） → const

### 6. `!i` 转换旗标 + Const Names / Pure Names 白名单

`!i` 在 screen 表达式中跳过一次插值解释（减少一次求值开销）。

引擎内置数百条 Pure Names 白名单（`pyanalysis.py:42` `pure_functions`）：列表推导、`len()`、`str()` 等都在白名单里，被自动当 pure 处理。

---

## 引擎侧关键符号

| 符号 | 位置 | 作用 |
|---|---|---|
| `pure_functions` | `pyanalysis.py:42` | 纯函数集合 |
| `constants` | `pyanalysis.py:178` | 常量集合 |
| `const` | `pyanalysis.py:187` | 标记常量 |
| `not_const` | `pyanalysis.py:205` | 标记非常量 |
| `pure` | `pyanalysis.py:223` | 标记纯函数 |

`[SDK:renpy/pyanalysis.py]`、`[SDK:renpy/exports/__init__.py:223-226]` ✅一手

---

## 诊断步骤

1. F3 打开 `_performance` HUD，观察 FPS 下降时 render 名
2. 把嫌疑 screen 加入 `config.profile_screens`，跑 F8 拿 `profile_screen.txt`
3. 逐条对照六条：
   - 是否用了 Expression/add 传参？→ 改参数化 screen
   - Action 是否写了 `__eq__`？
   - 表达式中是否有 `not_const` 标记的函数在循环？
   - 是否可用 `start_predict_screen` 提前加载？
4. 改后关 `config.profile`，复测确认

---

## 注意事项

- `predict_screens = True` 全局开时，每帧会预测所有注册的 screen → 大量 screen 时考虑关闭
- `config.conditionswitch_predict_all` **默认 False**（8.5.3 一手核 `renpy/config.py`）→ 默认只预测当前分支；**要消除 ConditionSwitch 切换时的首次显示卡顿才开它**，代价是把所有分支都预测一遍（分支多且每支含大图时开销显著）。⚠️ 本行原记"默认 True、分支多时关闭"，方向反了，2026-09-22 由 lemmasoft 附件蒸馏批交叉核出并修正
- 装饰性 `add`（纯背景图不需交互）应写 `predict False` 减少预测开销
