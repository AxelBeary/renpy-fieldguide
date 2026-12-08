# 密码锁与名字输入只需 renpy.input 的 mask/allow/exclude/length 四个参数

## 适用场景

- 密码锁：只允许数字/字母、限长、掩码显示。
- 名字输入：限字符集、限长度、按像素宽限宽（适配不同字体/语言）。
- 多行备注/反馈框：`multiline=True`。
- 不想为每个输入场景各造一张 input 屏。

不适用：需要实时联想/搜索过滤的输入——那要在 `InputValue` 上做每键重算（见既有卡）；`renpy.input` 只负责"收一串文本"。

## 做法

1. **函数签名（8.5.3）**：

   ```python
   renpy.input(
       prompt,
       default="",
       allow=None,
       exclude="{}",
       length=None,
       with_none=None,
       pixel_width=None,
       screen="input",
       mask=None,
       copypaste=True,
       multiline=False,
       **kwargs
   )
   ```

2. **密码锁**：

   ```renpy
   $ pw = renpy.input("请输入密码", mask="*", length=4, allow="0123456789")
   if pw == "1234":
       jump unlocked
   ```

   - `mask="*"` 只影响显示，**不是加密**；
   - `allow` 是允许字符集（这里是数字），`exclude` 是禁止字符集（默认 `"{}"` 排除花括号）；
   - `length` 是**字符数**上限，不是像素。

3. **名字输入**：

   ```renpy
   $ name = renpy.input("你的名字", default="", length=12, allow="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ ")
   ```

   中文名不要用 `allow` 限死字母；要么放行中文，要么只做 `length` 限制。

4. **按像素限宽**：`pixel_width=300` 按当前字体把输入限制在 300 像素内；比 `length` 更适合多语言/大字号。

5. **多行**：`multiline=True`；返回的字符串含换行。注意 IME 在 Linux 上不可用（既有坑）。

6. **剪贴板**：`copypaste=False` 可禁粘贴（密码类场景可考虑，但不是安全边界）。

7. **自定义 input 屏**：`screen="my_input"` 指定屏名；**屏里必须保留 `id "input"`**，否则 `length`/`default` 会静默失效（既有卡已记）。

8. **返回值**：返回玩家输入的字符串；玩家取消/空输入时返回 `default` 或空串——不要假设一定非空。

## 出处

- `[DOC:input.html]` — `renpy.input` 参数、文本输入、`InputValue`。
- `[SDK:renpy/exports/inputexports.py:68]` — 函数签名与各参数。
- `[SDK:renpy/exports/inputexports.py:103]` — `length` 是最大字符数。
- `[SDK:renpy/exports/inputexports.py:107]` — `pixel_width` 是按字体像素宽限宽。
- B站线索（只当选题）：黑凤梨「密码锁制作」`BV1PE421N7sw`、「名字输入」`BV16tmyYJE6H` / `BV1pQrgYVEPz`；アキナ「文本效果、输入自定义角色名」`BV1w6tA6DEtK`。

## 验证状态

- ✅ **文档一手**：签名与参数语义逐字读自 8.5.3 `doc/input.html` 与 `inputexports.py`。
- ✅ **源码一手**：`allow`/`exclude`/`length`/`pixel_width`/`mask`/`copypaste`/`multiline` 均在签名里。
- ✅ **静态 lint**：探针里 `renpy.input(..., length=8, allow=..., exclude="{}", pixel_width=300)` 与 `mask="*"` 两处，8.5.3 lint 通过。
- ⚠️ **未实机**：没有真正弹输入框验证掩码、字符集、像素宽、取消返回值。

## 反例

- **把 `mask` 当加密**：它只改屏幕显示；内存/存档里仍是明文，密码校验不要放在客户端明文比较里当安全机制。
- **用 `allow` 限中文名**：`allow` 是逐字符白名单，写字母表会把中文全挡掉；要么放行中文，要么只限 `length`。
- **`length` 当像素宽**：字符数与像素宽是两回事；大字号/等宽差异下会一个太宽一个太窄。
- **自定义 input 屏删掉 `id "input"`**：`length`/`default` 静默失效，输入框看起来能用但不限长/不回填。
- **假设返回值一定非空**：玩家可以直接确认空串；要必填就自己循环校验。
- **在 Linux 上依赖 IME 输中文**：`renpy.input` 在 Linux 不支持 IME，中日韩基本不可用（既有坑）。
- **`multiline=True` 后按单行处理**：返回值含换行，后续显示/存档/翻译要按多行处理。

## 升级条件

- 在沙盒里各做一次密码锁、名字输入、多行备注，验证掩码/字符集/长度/像素宽/取消返回值后，本卡并入 `skills/renpy-ui` 的 references，新增「输入框参数面」一节，并与既有「覆盖官方 input 屏必须留 id input」卡互链。
- 若项目要做"实时搜索/过滤输入"，另起一张卡，走 `InputValue` 钩 `set_text`。
