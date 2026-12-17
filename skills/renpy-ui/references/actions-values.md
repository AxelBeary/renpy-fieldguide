# Actions 与 Values 速查（考证自 Ren'Py 8.6.2 官方文档 screen_actions.html）

## 控制流与界面 Action

```renpy
Return(value=None)          # 当前交互返回该值（call screen 的 _return）
Jump(label)                 # label 为字符串
Call(label, *args, **kwargs)
Start(label='start')        # 从菜单进入游戏
MainMenu(confirm=True, save=True)
Quit(confirm=None)
Show(screen, transition=None, *args, **kwargs)
Hide(screen=None, transition=None, _layer=None, immediately=False)
ShowTransient(screen, transition=None, *args, **kwargs)   # 覆盖 game_menu 的临时界面
ShowMenu(screen=_game_menu_screen, *args, _transition=config.intra_transition, **kwargs)
HideInterface()             # 隐藏界面直到点击
With(transition)
Confirm(prompt, yes, no=None, confirm_selected=False, **kwargs)
Notify(message)
Screenshot()
Skip(fast=False, confirm=False)
Rollback(*args, force='menu', **kwargs)
```

## 音频 Action

```renpy
Play(channel, file, selected=None, **kwargs)
Stop(channel, **kwargs)
Queue(channel, file, **kwargs)
PauseAudio(channel, value=True)     # value 可为 "toggle"
SetMixer(mixer, volume)             # mixer: "main" / "music" / "sfx" / "voice"
SetMute(mixer, mute)
ToggleMute(mixer)
```

## 数据 Set / Toggle 族（Toggle 均带 `true_value=None, false_value=None`）

```renpy
SetVariable(name, value)      / ToggleVariable(name, ...)
SetField(object, field, value)/ ToggleField(object, field, ...)
SetScreenVariable(name, value)/ ToggleScreenVariable(name, ...)  # 当前顶层 screen 的变量
SetLocalVariable(name, value) / ToggleLocalVariable(name, ...)   # 被 use 的 screen 内
SetDict(dict, key, value)     / ToggleDict(dict, key, ...)       # dict 或 list（索引）
AddToSet(set, value)          # 目标 list 时 append
RemoveFromSet(set, value)
```

## 逻辑与函数

```renpy
If(expression, true=None, false=None)   # None 表示按钮禁用
SensitiveIf(action)   # 多 action 列表时指定以哪个判定可点
SelectedIf(action)    # 同上，判定选中态
Function(callable, *args, _update_screens=True, **kwargs)  # 点击时调用 callable
```

## 存档 Action

```renpy
FileSave(name, confirm=True, newest=True, page=None, cycle=False, slot=False, action=None)
FileLoad(name, confirm=True, page=None, newest=True, cycle=False, slot=False)
FileDelete(name, confirm=True, page=None, slot=False)
FileAction(name, page=None, **kwargs)   # 读档界面打开时读档，否则存档
FilePage(page)                          # "auto" / "quick" / 整数
FilePageNext(max=None, wrap=False, auto=True, quick=True)
FilePagePrevious(...)
FileTakeScreenshot()
QuickSave(message='Quick save complete.', newest=False)
QuickLoad(confirm=True)
FileJson(name, key=None, empty=None, missing=None, page=None, slot=False)   # 函数，非 action
```

## 偏好与 Bar 值类

```renpy
Preference(name, value=None, range=None)
# 例：Preference("display", "fullscreen")、Preference("music volume", 0.5)、Preference("auto-forward", "toggle")
```

Bar 值类（公共参数 `range=None, max_is_zero=False, style='bar', offset=0, step=None, action=None, force_step=False, min=None, max=None`）：

```renpy
FieldValue(object, field, range=None, ...)
DictValue(dict, key, range=None, ...)
VariableValue(variable, range=None, ...)         # 变量名可含点号 "hero.strength"
ScreenVariableValue(variable, range=None, ...)
LocalVariableValue(variable, range=None, ...)
StaticValue(value=0.0, range=1.0)
AnimatedValue(value=0.0, range=1.0, delay=1.0, old_value=None)
AudioPositionValue(channel='music', update_interval=0.1)
MixerValue(mixer, step=None, force_step=False)   # step 单位分贝
XScrollValue(viewport) / YScrollValue(viewport)  # 按 viewport 的 id；bar 须定义在 viewport 之后
```

## 高频幻觉 API（screen_actions.html 中**不存在**，勿生成）

`DictFieldValue`、`ScreenDictValue`、`ScreenWidthValue`、`Menu`、`AutoForward`、`Language`。
`Replay` 在 rooms.html（画廊回放场景用）。自动前进无独立 action，用 `Preference("auto-forward", ...)`。
