# 序列帧：spritesheet 靠"均匀切格拼成 Animation 帧表"，官方并无 `im.ImageGrid`

> L-SHADER-B 蒸馏（2026-10-10 批）。上游 **Foxcapades/renpy-spritesheet-animation**（© 2023 Elizabeth Paige Harper，MIT；已复核 license 首段＝MIT）。方法吸纳、实现自写、留出处。

## 适用场景
拿到一张**图集（sprite sheet）**——很多等大的帧排成 X×Y 网格的一张 PNG/JPG，要把它切成一段逐帧动画（爆炸、特效、循环小动效）。这是 `techniques/asset--动图GIF官方只承诺静图支持-动效要走ATL序列帧或movie-sprite.md` 里"第 3 条：帧动画类开源组件"的具体落地件。

## 做法
件的唯一入口是一个函数，返回一个随机 uuid 图片名（已 `renpy.image` 注册好），可直接 `show`：

```
image boom = spritesheet_animation("images/explosion.png", 8, 6,
                                   fps=24, looping=True)   # 8 列 × 6 行
label start:
    show boom
    "轰！"
```

参数：`fps`（默认 30）或 `pause`（每帧秒数）——**二者互斥，同给报错**；`looping`、`hold_last_frame`（默认 False＝播完消失）。

**它走引擎哪个口 / 到底拼的是什么**：件用 `renpy.open_file` 读图 → 手动解 PNG/JPEG 头拿宽高 → 除以列/行得每格尺寸 → 逐格造一个 `Transform(图, crop=(x,y,w,h))`，帧间插一个 `pause` 数字 → 整表塞进 **`Animation(*frames)`**（件从 `renpy.store` 导 `Animation`）。所以本质＝**"裁剪框序列 + 停顿"喂给官方的 `Animation` displayable**，`crop` 是官方图像操作、并非件自造。

**先证名字再写（8.6.2 官方 SDK 四通道读数）**：派工单点名的 `im.ImageGrid` 与 `im.SpriteSheet`，在 `.py`(`renpy/`) / `.rpy`(common+gui+launcher) / 117 页文档 / 大小写不敏感复核四通道**全部零命中**（官方 zip 全树含 tutorial 亦 0）；同批阳性对照 `register_shader`(py18/rpy13/doc18)、`Viewport`(py12/rpy9/doc13)、`Composite`(py11/rpy7/doc12) 均非零 ⇒ 通道有灵敏度。官方 8.6.2 zip 的 `im.py` 为 2428 行（1762 非空行、23 个 class），与解压 SDK 副本 SHA256 一致；`class Animation` 本就不在 im.py（8.6.2 是 [SDK:renpy/display/anim.py:347] 的 `def Animation`，store 绑定见 [SDK:renpy/defaultstore.py:168]）⇒ 旧「SDK 残缺」前提不成立。⇒ 判语：**8.6.2 无 `im.ImageGrid`/`im.SpriteSheet` 公开 API**；不证明更早版本从未存在，历史与在线最新仍限。

**官方能不能替（取舍判据）**：能——官方 `Animation`/ATL 帧表＋`crop` 就是件所用的同一机制；件只多做两件事：①读图头自动算格尺寸、②按 X×Y 自动展开裁剪表。若帧数固定、尺寸已知，直接手写 `image boom: "a.png"; crop(...); pause .04; ...` 或 ATL 即可，**不必引第三方**。件的价值＝"给你一张未知尺寸的图集，免手数像素切格"。

## 出处
上游 MIT 件 `animation_ren.py`（`Animation`+`Transform(crop=…)`+`pause` 拼帧、`__get_image_size` 解 PNG/JPEG 头、fps/pause 互斥、uuid 注册）；README 声明"Requires **Ren'Py 8.3+**"、"all sprites must be the same size"、"does not allow different pause times between frames"。[WEB:https://github.com/Foxcapades/renpy-spritesheet-animation] 官方原语 `Animation`/`im.Crop` [DOC:im.html]、[DOC:displayables.html]。序列帧在官方侧的总述见 `asset--动图GIF…` 卡第 1 条。

## 验证状态
⚠️ **未实机跑**：调用面/参数/内部拼 `Animation(crop)` 帧表/8.3+/等尺寸/等停顿 ＝ ✅ 一手读上游源码与 README。`im.ImageGrid`/`im.SpriteSheet` 8.6.2 官方 SDK 四通道 0（阳性对照通过）＝ ✅；据此对 8.6.2 存在性可下结论，历史版本仍限。帧率代价＝❓ 未实测。

## 反例
- 图集里各帧**尺寸不一** → 件按均匀除法切，会切歪（README 明示必须等大）。
- 想要"前几帧快后几帧慢"的**不等长停顿** → 件不支持（一个 fps/pause 通吃全表，README 列为 caveats）。
- 同时给 `fps` 和 `pause` → 抛异常。
- 传 `images/explosion`（漏扩展名）→ 件按字面路径 `renpy.open_file`，找不到。
- 非 png/jpg（如 webp/gif 图集）→ `__get_image_size` 只认 PNG/JPEG 头，别的抛 "unsupported image type"。
- 拿旧 8.5.3 本机查无当「官方从未有过」写进结论 → 缺 8.6.2 官方 SDK 核对；本次已补 8.6.2 四通道 0（阳性对照通过），可对 8.6.2 下不存在结论，历史版本仍限。

## 升级条件
8.6.2 官方 SDK 核对已完成（四通道 0 + 阳性对照），历史定论需多版本对照或在线文档；若真机测出该切帧表的帧价，并入 `perf--帧率价目表…` 序列帧档位；与 `asset--动图GIF…` 收口时合并成"动图三路线（ATL 序列帧 / movie / 图集切格）"总卡。
