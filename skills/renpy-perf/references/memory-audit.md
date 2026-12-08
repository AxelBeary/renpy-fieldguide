# 内存审计三件套与 GC 诊断

触发条件："越长越卡"、"存档越来越大"、"内存膨胀"、需要归因哪些对象占字节。
适用范围：Ren'Py 8.x，`config.developer=True`。
失效条件：引擎改动 store 序列化机制时 ｜ 复核到期：SDK 版本绑定。

---

## 三件套函数

全部在 `renpy/memory.py`。`[SDK:renpy/memory.py]`、`[DOC:other.html]` ✅一手

### 1. `profile_memory(fraction=1.0, minimum=0, skip_constants=False)`

位置：`:316`

- 写 `memory.txt`，按 store 名/模块归类字节
- `fraction` 采样比例（1.0 全量，0.5 采样一半对象）
- `minimum` 最小字节阈值（低于此不上报）
- `skip_constants` 跳过 define 常量（只看可变量）

用法：
```python
$ renpy.memory.profile_memory()
# 游戏目录下生成 memory.txt
```

### 2. `diff_memory(update=True, skip_constants=False)`

位置：`:375`

- 与上次 `profile_memory` 的快照对比，输出增量
- F7 热键直接调用此函数
- `update=True` 时同时更新基线快照

用法：每跑一段剧情按一次 F7，看新增了多少字节来自哪个 store。

### 3. `profile_rollback()`

位置：`:430`

- 回滚内存归因：逐 store 变量列出 rollback buffer 占用
- 场景："玩了两小时之后存档膨胀/回滚卡顿"→ 看哪个变量（常是 list 无限增长）

---

## GC 与循环引用定位

`[SDK:renpy/memory.py]` ✅一手

| 函数 | 行号 | 作用 |
|---|---|---|
| `print_garbage` | :62 | 打印 GC 回收的循环引用对象 |
| `cycle_finder` | :91 | 检测循环引用（gc.get_objects 遍历） |
| `walk_memory` | :215 | 遍历引用树（深度优先） |
| `find_parents` | :500 | 反向查谁引用了某对象 |

典型场景：内存不降反升 → `cycle_finder` 定位循环引用 → 修对象生命周期或加 `NoRollback`。

---

## 导出接口

三件套通过 `renpy.exports` 暴露：
- `[SDK:renpy/exports/__init__.py:209-213]` ✅一手

```python
renpy.memory.profile_memory()
renpy.memory.diff_memory()
renpy.memory.profile_rollback()
```

---

## 诊断流程

### 场景 A："越玩越卡"

1. F7（`diff_memory`）每 10 分钟取一次快照
2. 对比 `memory.txt` 增量最大的 store 条目
3. 检查该 store 中的 list/dict 是否无限增长（常见：history log、图片缓存、persistent）
4. `config.image_cache_size_mb` 是否设置过小导致频繁换入换出

### 场景 B："存档越来越大"

1. `renpy.memory.profile_rollback()` 输出回滚归因
2. 检查 `NoRollback` 类：不需要回滚的运行时状态（如 CDM、音频对象）应继承此类
3. 检查 `config.save_json_callbacks` 是否往存档 JSON 写了冗余数据

### 场景 C："define 变量被改了不生效/改了进不了存档"

机制链：`define` 声明的变量 treated as constant, not saved or loaded, should not be changed。引擎不强制拦截但产生 undefined behavior。详见 `techniques/save--define-与对象字段修改都不进存档只有-default-与顶层赋值进.md`（推论级，不得当配方）。

---

## 与其他层联动

- 图像缓存 → `references/perf-knobs.md`（`image_cache_size_mb`）
- screen 重算 → `references/screen-optimization.md`（缓存不命中导致临时对象堆积）
- `renpy.free_memory()` → 进小游戏/重段前手动释放
