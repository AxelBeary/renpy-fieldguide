# 3D Stage 的 camera 语句不是 show layer 的别名：它不被 scene 清除，透视与深度排序要成对开

## 适用场景

- 想让立绘/背景有**真正的 z 轴**：近大远小、绕 X/Y/Z 旋转、按深度遮挡、相机推拉。
- 想做 360° 场景、分屏景深、镜头语言，而不是只靠缩放和位移伪造。
- 已经在用 `matrixtransform` / `MatrixColor` 这类模型渲染能力，需要一套相机坐标。

不适用：纯 2D 视觉小说、只做淡入淡出/位移的演出——开 3D 会引入坐标与排序的额外心智负担。

## 做法

1. **给层开 3D**（不写层名默认 `master`）：

   ```renpy
   camera:
       perspective True
   ```

   `camera` 语句与 `show layer` 相似，但**层名可省略**，而且**不会被 `scene` 清除**（官方原话：not cleared when a scene statement is run）。这正是"切背景后相机还活着"的原因。

2. **只给某一层开**：`camera background: perspective True`。适合背景走 3D、UI 层保持 2D。

3. **要正确遮挡再开深度排序**：`camera: perspective True` 之后加 `gl_depth True`。默认仍按"后 show 的在上"排，透视会让近处物体压到远处物体后面；`gl_depth` 打开后按 GPU 深度缓冲排。

4. **用 transform 属性摆位置**：`zpos`（正数靠近、负数远离）、`xrotate/yrotate/zrotate`、`matrixtransform`、`matrixanchor`、`point_to`。`point_to` 可让相机或立绘朝向一个 `(x,y,z)` 点或另一台 `Camera()`。

5. **默认相机距离由 `gui.init(width, fov)` 算**：fov 75 时 1280 宽约 z=834、1920 约 1251、3840 约 2502。要改默认透视，用 `perspective` style 属性或 `config.perspective`。

6. **相机对象**：`Camera()` 是 `renpy.display.transform` 里的类，可被 `point_to` 引用；`camera` 语句本身是 AST 节点（`renpy/ast.py` 的 `Camera`）。

## 出处

- `[DOC:3dstage.html]` — 坐标系、`camera` 语句、`perspective`、`gl_depth`、`matrixtransform`、`point_to`、默认 z 计算。
- `[SDK:renpy/parser.py:851]` — `camera_statement` 的解析：层名可省略、`at` 列表、`:` 块走 ATL。
- `[SDK:renpy/ast.py:1415]` — `class Camera(Node)`。
- `[SDK:renpy/display/transform.py:35]` — `class Camera`。
- `[DOC:changelog.html]` — 「Camera Statement」条目挂在 7.4.6；「Camera/Perspective Improvements」在 7.4.9（修 `camera` 与 move 转场的冲突）。
- B站线索（只当选题）：Lyceenee「renpy 引擎 camera 插件介绍」`BV1Y34y1i7kz`（官方 camera 之前的插件路线）；アキナ「360° 环绕场景」`BV1iuM36LE8P`（等距柱状投影思路）。

## 验证状态

- ✅ **文档一手**：`camera` / `perspective` / `gl_depth` / `point_to` / 默认 z 计算逐字读自本机 8.5.3 `doc/3dstage.html`。
- ✅ **源码一手**：`camera` 语句解析与 AST 节点、`Camera` 类在位。
- ✅ **静态 lint**：本批探针 `sandbox/renpy-lab/game/bili_probe.rpy` 含 `camera: perspective True / gl_depth True` + `zpos`，8.5.3 lint 通过。
- ⚠️ **未实机**：没有起游戏看透视、深度排序、转场表现；`gl_depth` 的实际 z-fighting、相机与 `with move` 的交互未复现。

## 反例

- **只开 `perspective True` 不开 `gl_depth`**：默认排序仍是 2D 的"后 show 在上"，近处物体会被远处物体盖住；这不是 bug，是没开深度。
- **同深度物体开 `gl_depth` 会出现 z-fighting**：官方建议把同深度的一批图 flatten 后再显示；不 flatten 就可能在两帧间闪烁。
- **把 `camera` 当 `show layer` 用**：`show layer` 会被 `scene` 清掉，`camera` 不会；反过来 `hide layer` 也不是 `camera` 的收尾方式。要复位相机得显式再 `camera` 设回默认参数。
- **在 2D-only 工程里开 3D 只为一个抖动**：`gl_depth` 与透视会改变所有层的合成路径，老设备/Web 端的性能与兼容性要另测。
- **`point_to` 传错维度**：`(x,y,z)` 三元组，传二元组会报错；`Camera()` 与三元组二选一。
- **不要拿本卡推 `Camera()` 的所有字段**：本卡只核了 `point_to` 接受 `Camera` 对象这一条，其他属性未逐项核。

## 升级条件

- 在沙盒里用一张 3D 场景图 + 两个不同 `zpos` 的立绘，实机截图验证"近大远小 + 正确遮挡 + `gl_depth` 开关对比"后，本卡可并入 `skills/renpy-extend` 的 references，新增「3D Stage / Camera」一节。
- 若把 360° 等距柱状投影跑通，另起一张"360° 场景的三条路线（3D Stage / shader / 预渲染视频）"卡，与本卡对表。
