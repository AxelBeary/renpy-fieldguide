# use 带参数的目标屏会断链、看不到外层变量

> 主题词：gui ｜ 特征词：screen 嵌套 / use 作用域 / 变量可见性 ｜ 队：L-SLMECH ｜ 引擎：Ren'Py 8.5.3 一手源码
> 机制层全文（缓存/重建/phase/遮蔽优先级）见 `skills/renpy-ui/references/screen-mechanics.md` §2；本卡只留一条可抄做法与其坑。

## 适用场景

- 在 screen A 里 `use B` 复用子屏，而 B 的显示依赖 A 的循环变量或局部量（`for ... : use B`、或 A 里有 `default x=...` 想让 B 读到 x）。
- 想让嵌套屏"共享变量"或"隔离变量"，但不知道该用 `use` 还是 `add`、要不要给 B 写参数。

## 做法

- 断链分水岭＝**目标屏 B 有没有写 parameters**：
  - `screen B(a, b):` **有参数** → B 的 scope 只装 `parameters.apply(args, kwargs)` 的结果，**不继承调用方 A 的其它变量**（A 的循环变量/`default` 量在 B 里读不到）。要什么就显式传什么：`use B(cur=item)`。
  - `screen B:` **无参数** → B 的 scope = 调用方 `context.scope`（继承 A 全部变量）再被本次 `kwargs` 覆盖。想"随手用外层变量"就让目标屏不带参数。
- 遮蔽优先级（无参数继承路径）：先铺 `context.scope`，再用本次传入 `kwargs` 覆盖 → **同名时就近传入赢过外层变量**。
- 要"嵌一个屏并共享/隔离变量"用 `use`；要"往树里塞一张图/一个显示对象"用 `add`（`add` 不建嵌套 scope，只在当前 scope eval 表达式造对象）。

## 出处

- `[SDK:renpy/sl2/slast.py:2112-2115]`（有参数分支：`ast.parameters is not None` → `scope.update(parameters.apply(...))`，不并 context.scope）、`[SDK:renpy/sl2/slast.py:2123-2125]`（无参数分支：`scope.clear(); scope.update(context.scope); scope.update(kwargs)`）。
- 老式（非 SL2）目标屏同理由运行时兑现：`[SDK:renpy/display/screen.py:1504-1513]`。
- 机制全文：`skills/renpy-ui/references/screen-mechanics.md` §2。

## 验证状态

- ⚠️ 源码亲读（分支条件与 scope 装配逻辑逐行核对），**并行期未实机跑端到端**；"读不到外层变量时的具体表现（静默取默认值 vs NameError）"待主代理串行验证。

## 反例

- 坑：`for x in items:` 里 `use row_screen` 且 `row_screen(name):` 定义了形参 → 以为能直接用到循环里的 `x`，其实 B 只见 `_args/_kwargs`+形参，`x` 不在其 scope，运行期静默用默认值或抛 `NameError`。
- 反用：给一个"就想读外层全局量、不打算传参"的屏加了参数 → 反而断了继承链，全局量还在但 A 的局部/循环量没了。

## 升级条件

- 若主代理实机确认"缺变量恒取默认值不抛错"或相反，据实改判验证状态并把现象补进反例。
- 若他队（L-LAYOUT 官方 screens.rpy 解剖）出现同题 `use` 传参卡，本卡与之以"断链判据=有无 parameters"为唯一事实源，另一方仅引用不重述。
