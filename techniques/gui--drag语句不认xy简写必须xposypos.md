# gui--drag语句不认xy简写必须xposypos.md

## 适用场景

在 screen 里写 `drag` / `draggroup` 拖放玩法（归类、摆放、卡牌拖拽）给 drag 定初始位置时。

## 做法

- `drag` 的位置参数用全名：`xpos 100 ypos 200`（或 `pos (100, 200)`）
- **不要写 `x 100` / `y 200` 简写**——不是 drag 的合法关键字
- 拖放校验走 `dropped` 回调拿 drag_name 判归属，成功后整体重赋值 store 变量（不要改 screen 内部局部变量）

## 出处

- 一手 lint 报错原文实测如下（沙盒 lint 当轮输出，逐字抄自当轮存证 `lint-out-20260909-192258.txt` L2-L4）：

  ```text
  File "game/bA_screen_minigame.rpy", line 221: 'x' is not a keyword argument or valid child of the drag statement.
      x 200 y 380
       ^
  ```
- 样例：`sandbox/renpy-lab/game/ba_screen_minigame.rpy`（A2 拖放变体）

## 验证状态

✅ 一手实测：改简写→全名后 lint 零错误零警告，拖放变体自动演示可跑完。

## 反例

`drag: x 100 y 200` —— 从 transform/atlas 的 `xysize` 简写习惯类推过来的直觉，drag 不认。lint 会拦住，但如果是在没跑 lint 的草稿里流传，就会以"拖放位置不对"的玄学形式浪费排查时间。

## 升级条件

引擎未来版本若给 drag 补 x/y 别名，此卡作废；升级判据 = lint 接受 `drag: x 100`。
