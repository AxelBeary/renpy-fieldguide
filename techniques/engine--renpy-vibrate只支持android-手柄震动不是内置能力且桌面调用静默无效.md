# renpy.vibrate 只支持 Android：手柄震动不是内置能力，桌面端调用静默无效

## 适用场景

- 移动端（Android）长按/按钮反馈想加震动。
- 评估"手柄震动反馈"能不能直接用 Ren'Py 做。
- 看到教程说"支持手柄震动"时，先确认它到底走的是哪条通道。

不适用：桌面端/手柄震动的主交互反馈——Ren'Py 没有内置手柄 rumble API；只能靠平台特定代码或第三方，且不在官方承诺内。

## 做法

1. **官方入口**：`renpy.vibrate(duration)`，参数是秒；小于 0.01 秒会被夹到 0.01。

   ```renpy
   $ renpy.vibrate(0.2)
   ```

2. **实现边界**：函数内部只在 `renpy.android` 为真时调用 Android 的 `vibrate`；其他平台**什么都不做，也不报错**。

   ```python
   # renpy/exports/platformexports.py
   def vibrate(duration):
       if duration < 0.01:
           duration = 0.01
       if renpy.android:
           import android
           android.vibrate(duration)
   ```

3. **长按震动是引擎自己用的**：`config.longpress_vibrate` 默认 0.1 秒；按钮/拖放的长按判定会调 `renpy.exports.vibrate(config.longpress_vibrate)`。这是"移动端长按有一下震动"的来源，不是通用手柄反馈。

4. **手柄震动**：Ren'Py 的 controller 模块负责手柄轴/按钮事件映射，但**没有公开的 rumble/vibrate 手柄 API**。要做只能：
   - 平台特定代码（Android 的 vibrator 只震手机，不震手柄）；
   - 第三方/SDL 层自定义（不在官方 API 面，跨平台不保证）；
   - 用画面抖动/音效替代（最稳）。

5. **测试判据**：桌面端调用 `renpy.vibrate()` 不报错也不震——这是"静默无效"，不是"生效但感觉不到"。要验证只能在 Android 真机上。

## 出处

- `[SDK:renpy/exports/platformexports.py:59]` — `def vibrate(duration)` 与 `if renpy.android` 分支。
- `[SDK:renpy/display/behavior.py:1175]` — 长按判定调用 `renpy.exports.vibrate(renpy.config.longpress_vibrate)`。
- `[SDK:renpy/config.py:540]` — `longpress_vibrate` 注释。
- `[SDK:renpy/config.py:541]` — `longpress_vibrate = 0.1`。
- B站线索（只当选题）：アキナ「自定义键盘鼠标手柄快捷键、实时响应，支持手柄震动反馈」`BV1GoWyzxEtT`——"手柄震动"部分未在官方 API 中找到对应入口，标 ❓。

## 验证状态

- ✅ **源码一手**：`vibrate()` 的平台分支、长按调用点、配置默认值逐行核对。
- ✅ **文档一手**：docstring 明写 "Currently, this is only supported on Android."
- ⚠️ **未实机**：没有 Android 真机验证震动；没有验证手柄 rumble 是否可能经第三方通道。
- ❓ **手柄震动**：B站视频所称的"手柄震动反馈"未在 SDK 找到公开 API；不排除作者用了自定义/平台代码，本批未复现。

## 反例

- **在桌面端靠 `renpy.vibrate()` 做反馈**：静默无效，玩家什么都感觉不到，且没有任何报错/日志。
- **把它当手柄 API**：它只震 Android 设备，不震手柄；手柄 rumble 需要另找通道。
- **用震动替代视觉反馈**：不是所有设备都支持/开启震动；关键反馈必须有画面或音效兜底。
- **长按震动的时长当可玩参数乱调**：`config.longpress_vibrate` 是全局长按反馈，不是某个按钮的私有参数；调大影响所有长按。
- **以为 `duration` 可以任意小**：小于 0.01 会被夹到 0.01；想要"极短"做不到。
- **在 Web/iOS 上期待可用**：实现只对 `renpy.android` 生效；其他平台没有这条通路。

## 升级条件

- 在 Android 真机上验证 `renpy.vibrate(0.2)` 与长按震动的实际时长/强度，并确认桌面端静默无效后，本卡并入 `skills/renpy-ui` 的 references，新增「移动端反馈」一节。
- 若项目确实需要手柄 rumble，另起一张"平台特定手柄反馈"卡，标明它不在 Ren'Py 官方 API 内、跨平台不保证。
