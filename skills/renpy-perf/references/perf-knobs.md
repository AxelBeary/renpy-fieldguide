# config 性能旋钮与图像加载诊断

触发条件：要调性能参数、适配低配/Web/移动端，或定位"首次出现立绘卡顿"。
适用范围：Ren'Py 8.x（8.6.2 SDK 复核；部分实测记录沿用 8.5.3），Python 3 侧操作。
失效条件：引擎大版本改动渲染管线时全部重测 ｜ 复核到期：SDK 版本绑定。

---

## 一、性能旋钮全集（23 项）

所有旋钮在 `renpy/config.py` 中定义。`[SDK:renpy/config.py]`、`[DOC:config.html]` ✅一手

### 图像缓存

| 旋钮 | 默认值 | 作用 | 调参建议 |
|---|---|---|---|
| `image_cache_size` | 待定 | LRU 缓存条目数上限 | 大图多的项目调高 |
| `image_cache_size_mb` | 400 | 缓存 MB 上限（优先于 size） | 低配/Web 降到 200 |
| `debug_image_cache` | False | 读环境变量 `RENPY_DEBUG_IMAGE_CACHE` 开启 | 诊断用 |

### 预测链

| 旋钮 | 默认值 | 作用 | 注意 |
|---|---|---|---|
| `predict_statements` | 32 | 向前预测语句数 | 降此值减少内存但可能加载毛刺 |
| `predict_callbacks` | [] | 预测阶段回调 | 不得有副作用 |
| `expensive_predict_callbacks` | [] | 昂贵预测回调（只跑一次） | 含大量图预测时 |
| `predict_screens` | True | 是否预测 screen | 大量 screen 关此省内存 |
| `conditionswitch_predict_all` | **False**（8.6.2 一手核 `renpy/config.py`） | 开启后才全预测 ConditionSwitch 各分支 | 默认只预测当前项；**要消切换时的首次显示卡顿才开它**，代价是所有分支都被预测一遍 |
| `debug_prediction` | False | 打开预测调试 | 仅开发期 |

### Mipmap / 纹理

| 旋钮 | 默认值 | 作用 |
|---|---|---|
| `mipmap` | True | 全局 mipmap 开关 |
| `mipmap_dissolves` | False | 转场用 mipmap |
| `mipmap_movies` | False | 视频用 mipmap |
| `mipmap_text` | False | 文字用 mipmap |
| `max_mipmap_level` | 1000 | 最大 mipmap 层级 |
| `max_texture_size` | (4096, 4096) | 贴图硬上限（超限会拆分/报错） |

### Profiling

| 旋钮 | 默认值 | 作用 |
|---|---|---|
| `profile` | False | 开启帧级 FPL 写入 |
| `profile_screens` | [] | 要 profile 的 screen 名列表 |
| `profile_time` | 1/50 | 分析窗口（秒） |
| `profile_to_event` | "flip" | FPL 提交时机 |
| `profile_init` | False | 是否 profile 启动期 |
| `per_frame_screens` | [] | 每帧都刷新的 screen（`_performance` 在此） |

### 其他

| 旋钮 | 默认值 | 作用 |
|---|---|---|
| `autosave_frequency` | 待定（env 可调） | 自动存档频率，影响写入开销 |
| `line_log` | False | 逐行记录执行日志 |

---

## 二、图像加载链路可视化

### CLI 诊断

```bash
<RenPySDK>\renpy.exe <工程> --debug-image-cache
# 运行后生成 image_cache.txt
```

`[SDK:renpy/arguments.py:217-231]` ✅一手

### 运行期查询

- `renpy.get_image_load_log()` → 返回图像加载历史列表 `[SDK:renpy/exports/displayexports.py:1169]`
- F4 键（developer 模式）→ 打开 `_image_load_log` 屏 `[SDK:renpy/common/_developer/developer.rpym:524]`
- 显示谁在什么时候被加载、被谁预测、是否被逐出缓存

### 典型诊断场景

**症状**：首次出现某立绘时卡顿
1. 开 `--debug-image-cache` 复现
2. 看 `image_cache.txt` 该图的加载时间戳
3. 检查是否被预测到：若 `predict_statements=32` 范围内未覆盖，增大值或在上一句前加 `renpy.start_predict()`
4. 检查是否被逐出：若 `image_cache_size_mb=400` 不够（大量 CG），调高或减少同时驻留的大图数

### 跨引 API（主条在能力地图附录 D E27）

- `renpy.get_texture_size()`:1351 — 查贴图是否超 `max_texture_size`
- `renpy.free_memory()`:826 — 进小游戏/重段前释放
- `renpy.set_physical_size()`:1105 — 物理分辨率调整
