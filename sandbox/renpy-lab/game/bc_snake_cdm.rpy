# =====================================================================
# bc_snake_cdm.rpy —— B1-1 路径 C：Creator-Defined Displayable 完整游戏循环
#
# 内容：贪吃蛇。方向键/WASD 移动，撞墙/撞己结束，吃到食物变长加速。
#       含 auto=True 无人值守 AI 演示。
#
# 判据（facts §2）：完整游戏循环（STG/音游/贪吃蛇）→ CDM。
# 关键 API（facts §5，[DOC:cdd]）：
#   子类化 renpy.Displayable；render(width,height,st,at) 返回 renpy.Render；
#   event(ev,x,y,st) 返回非 None 即以该值结束交互；忽略事件 raise
#   renpy.IgnoreEvent()；renpy.redraw(self,0) 续帧；renpy.timeout(0) 立即
#   触发 event（Pong 官方模式）；st 时基是唯一可靠时钟。
# 入口用官方推荐的自定义 ui.interact() 循环（save_load_rollback §roll
#   forward）：roll_forward_info → ui.interact(roll_forward=...) → checkpoint。
# self 上只存可 pickle 字段（纯数据 + Solid/Text displayable），
#   不存 Render（Render 炸法在 bd_experiments.rpy 实测）。
# 素材：Solid()/Text() 现场生成，零外部文件（契约 §五）。
# =====================================================================

default b_snake_score = 0        # 最终得分（default：进存档）
default b_snake_frames = 0       # 生命期内 render 调用次数（续帧证据）

init python:

    class BSnakeGame(renpy.Displayable):
        """贪吃蛇 CDM。self 只存可 pickle 字段（facts F-30.4）。"""

        def __init__(self, cell=30, cols=24, rows=14, auto=False):
            renpy.Displayable.__init__(self)
            self.cell = cell
            self.cols = cols
            self.rows = rows
            self.auto = auto
            cx = cols // 4
            cy = rows // 2
            self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]   # 头在前
            self.dir = (1, 0)
            self.next_dir = (1, 0)
            self.food = (cols // 2, rows // 2)
            self.acc = 0.0
            self.interval = 0.15
            self.oldst = None
            self.score = 0
            self.dead = False
            self.frames = 0
            # displayable 成员（Solid/Text 可 pickle，Pong 同款做法）
            self.body_solid = Solid("#8fd3ff", xsize=cell - 2, ysize=cell - 2)
            self.head_solid = Solid("#c8f0ff", xsize=cell - 2, ysize=cell - 2)
            self.food_solid = Solid("#ffd28f", xsize=cell - 2, ysize=cell - 2)
            self.bg_solid = Solid("#101820")

        def visit(self):
            # 预测加载：返回子 displayable（facts §10 checklist-5）
            return [self.body_solid, self.head_solid,
                    self.food_solid, self.bg_solid]

        # ---- 玩法步进：纯逻辑，可被 init 自测直接调用 ----
        def snake_step(self):
            self.dir = self.next_dir
            hx, hy = self.snake[0]
            nx = hx + self.dir[0]
            ny = hy + self.dir[1]
            if (nx < 0 or ny < 0 or nx >= self.cols or ny >= self.rows
                    or (nx, ny) in self.snake):
                self.dead = True
                return
            eat = (self.food == (nx, ny))
            self.snake = [(nx, ny)] + self.snake
            if eat:
                self.score += 1
                self.interval = max(0.06, self.interval * 0.97)
                empty = [(x, y)
                         for x in range(self.cols)
                         for y in range(self.rows)
                         if (x, y) not in self.snake]
                # 随机数一律 renpy.random（facts §7.1）
                self.food = renpy.random.choice(empty)
            else:
                self.snake.pop()

        def auto_think(self):
            """无人值守 AI：朝食物方向走（可能撞己——那也是完整循环的一部分）。"""
            hx, hy = self.snake[0]
            fx, fy = self.food
            if hx < fx and self.dir != (-1, 0):
                self.next_dir = (1, 0)
            elif hx > fx and self.dir != (1, 0):
                self.next_dir = (-1, 0)
            elif hy < fy and self.dir != (0, -1):
                self.next_dir = (0, 1)
            elif hy > fy and self.dir != (0, 1):
                self.next_dir = (0, -1)

        # ---- 渲染循环 ----
        def render(self, width, height, st, at):
            r = renpy.Render(width, height)
            self.frames += 1

            if self.oldst is None:
                self.oldst = st
            dt = st - self.oldst
            self.oldst = st

            if not self.dead:
                self.acc += dt
                while self.acc >= self.interval and not self.dead:
                    self.acc -= self.interval
                    if self.auto:
                        self.auto_think()
                    self.snake_step()

            bg = renpy.render(self.bg_solid, width, height, st, at)
            r.blit(bg, (0, 80))
            head_r = renpy.render(self.head_solid, width, height, st, at)
            body_r = renpy.render(self.body_solid, width, height, st, at)
            food_r = renpy.render(self.food_solid, width, height, st, at)
            for idx, (gx, gy) in enumerate(self.snake):
                r.blit(head_r if idx == 0 else body_r,
                       (gx * self.cell + 1, gy * self.cell + 81))
            r.blit(food_r, (self.food[0] * self.cell + 1,
                            self.food[1] * self.cell + 81))

            title = renpy.render(
                Text("贪吃蛇 CDM · 分数 %d" % self.score,
                     size=28, color="#e8e8e8"),
                width, height, st, at)
            r.blit(title, (20, 16))
            hint = renpy.render(
                Text("方向键/WASD 移动；撞墙或撞己结束" if not self.auto
                     else "自动演示中……",
                     size=18, color="#9aa4b0"),
                width, height, st, at)
            r.blit(hint, (20, 48))

            if self.dead:
                over = renpy.render(
                    Text("游戏结束！分数 %d" % self.score,
                         size=40, color="#ffd28f"),
                    width, height, st, at)
                r.blit(over, (width // 2 - 180, height // 2))
                # 结束后立即触发 event 走返回出口（Pong 官方模式）
                renpy.timeout(0)
            else:
                # 续帧：请求下一帧尽快重绘（facts P-03）
                renpy.redraw(self, 0)
            return r

        # ---- 事件处理 ----
        def event(self, ev, x, y, st):
            import renpy.pygame as pygame

            if self.dead:
                return self.score
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_UP, pygame.K_w) and self.dir != (0, 1):
                    self.next_dir = (0, -1)
                elif ev.key in (pygame.K_DOWN, pygame.K_s) and self.dir != (0, -1):
                    self.next_dir = (0, 1)
                elif ev.key in (pygame.K_LEFT, pygame.K_a) and self.dir != (1, 0):
                    self.next_dir = (-1, 0)
                elif ev.key in (pygame.K_RIGHT, pygame.K_d) and self.dir != (-1, 0):
                    self.next_dir = (1, 0)
                else:
                    raise renpy.IgnoreEvent()
                raise renpy.IgnoreEvent()
            if self.auto and ev.type == pygame.MOUSEMOTION:
                self.auto_think()
            raise renpy.IgnoreEvent()

# ---- init 阶段纯逻辑自测：不吃 displayable 渲染，只验玩法步进 ----
# def 必须包在 init python 块里（.rpy 顶层裸 def 会报 expected statement）。
init python:

    def b_snake_selftest():
        g = BSnakeGame(auto=True)
        assert len(g.snake) == 3
        # AI 追食物：若干步内分数应增长或至少蛇动过
        for _ in range(200):
            g.auto_think()
            g.snake_step()
            if g.dead:
                break
        assert g.score >= 1, "AI 200 步内没吃到食物（snake_step 有 bug?）"
        # 撞墙判定：强制推向左墙
        g2 = BSnakeGame()
        g2.next_dir = (-1, 0)
        g2.snake_step()
        g2.snake_step()
        g2.snake_step()
        assert g2.dead, "撞墙未判死"

    b_snake_selftest()


# =====================================================================
# 入口：自定义 ui.interact() 循环 + 手动 roll-forward（官方推荐流程，
# save_load_rollback.txt §roll forward：
#   roll_forward = renpy.roll_forward_info()
#   rv = ui.interact(roll_forward=roll_forward)
#   renpy.checkpoint(rv)
# ）
# =====================================================================
label b_path_c_snake(auto=False):
    # ---- 开场仪式 ----
    $ renpy.block_rollback()
    $ renpy.free_memory()

    python:
        game = BSnakeGame(auto=auto)
        ui.add(game)
        roll_forward = renpy.roll_forward_info()      # 读档重放时非 None
        store.b_snake_score = ui.interact(roll_forward=roll_forward)
        store.b_snake_frames = game.frames
        renpy.checkpoint(store.b_snake_score)          # checkpoint 之后不再开新玩法交互

    # ---- 收场仪式 ----
    $ renpy.block_rollback()
    "游戏结束：得分 [b_snake_score]，生命期内 render 调用 [b_snake_frames] 次（续帧在起作用的直接证据）。"
    "本次交互走了自定义 ui.interact 循环，roll_forward 已接回，checkpoint(result) 已落。"
    return

