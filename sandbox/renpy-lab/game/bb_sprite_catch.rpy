# =====================================================================
# bb_sprite_catch.rpy —— B1-1 路径 B：SpriteManager（多精灵逐帧运动）
#
# 内容：接东西——篮子跟随鼠标，方块按 renpy.random 落下，接住计分，
#       漏 3 个结束。含 auto=True 无人值守演示（篮子自动追最近方块）。
#
# 判据（facts §2）：有逐帧动画，但只是"多精灵各自运动"。
# 关键 API（facts §4 F-20.1）：
#   SpriteManager(update=fn, event=fn, predict=fn)
#   update 每帧回调，返回"距下次调用的秒数"；event 返回非 None 结束交互；
#   Sprite 有 set_child/x/y/zorder/destroy；"displays them at the fastest
#   speed possible"（批量渲染，官方原文）。
#
# 存档纪律实证：Sprite/Render 句柄不可 pickle（facts F-30.4），故本类
#   实现 __getstate__/__setstate__：存纯数据、丢句柄、读档重建——这是
#   "CDM/SpriteManager 玩法可存档"的标准修法，在 bD 实验区实测。
# 素材：Solid()/Text() 现场生成，零外部文件（契约 §五）。
# =====================================================================

default b_catch_score = 0        # 实时镜像进 store（default：进存档）
default b_catch_missed = 0       # 漏掉数

init python:

    class BCatchGame(renpy.display.particle.SpriteManager):
        """接东西玩法。Sprite 句柄不可 pickle，用 getstate/setstate 抛弃重建。"""

        def __init__(self, auto=False):
            renpy.display.particle.SpriteManager.__init__(
                self, update=self.catch_update, event=self.catch_event)
            self.auto = auto
            self.oldst = None
            self.basket_x = 640.0
            self.blocks = []        # [sprite, x, y, vy]；sprite 句柄不可 pickle
            self.spawn_t = 0.0
            self.score = 0
            self.missed = 0
            self.done = False
            self.block_colors = [
                Solid("#8fd3ff", xsize=36, ysize=36),
                Solid("#ffd28f", xsize=36, ysize=36),
                Solid("#ff9d8f", xsize=36, ysize=36),
            ]
            self.basket_solid = Solid("#8fe8a0", xsize=140, ysize=26)
            self.basket = self.create(self.basket_solid)
            self.basket.x = int(self.basket_x) - 70
            self.basket.y = 660

        # 预测加载：visit() 返回用到的 displayable（facts §10 checklist-5）
        def visit(self):
            return [self.basket_solid] + list(self.block_colors)

        # ---- 存档修法（本文件的核心教学点）----
        def __getstate__(self):
            return {
                "auto": self.auto,
                "basket_x": self.basket_x,
                "blocks_data": [[b[1], b[2], b[3]] for b in self.blocks],
                "score": self.score,
                "missed": self.missed,
                "done": self.done,
                "block_colors": self.block_colors,
                "basket_solid": self.basket_solid,
            }

        def __setstate__(self, state):
            renpy.display.particle.SpriteManager.__init__(
                self, update=self.catch_update, event=self.catch_event)
            self.auto = state["auto"]
            self.basket_x = state["basket_x"]
            self.blocks = []            # 句柄已丢；下落块读档后由 spawn 重新补
            self.spawn_t = 0.0
            self.score = state["score"]
            self.missed = state["missed"]
            self.done = state["done"]
            self.oldst = None
            self.block_colors = state["block_colors"]
            self.basket_solid = state["basket_solid"]
            self.basket = self.create(self.basket_solid)
            self.basket.x = int(self.basket_x) - 70
            self.basket.y = 660

        # ---- 逐帧回调：返回"距下次调用的秒数"（F-20.1）----
        def catch_update(self, st):
            if self.oldst is None:
                self.oldst = st
            dt = min(st - self.oldst, 0.1)   # 防切后台回来一大步穿模
            self.oldst = st

            if not self.done:
                self.spawn_t -= dt
                if self.spawn_t <= 0:
                    self.spawn_t = 0.8
                    s = self.create(renpy.random.choice(self.block_colors))
                    x = renpy.random.randint(20, 1180)
                    s.x = x
                    s.y = -40
                    self.blocks.append([s, float(x), -40.0, 230.0])

            for b in self.blocks:
                b[2] += b[3] * dt
                b[0].y = int(b[2])
                if 634 <= b[2] <= 700 and abs(b[1] - self.basket_x) <= 85:
                    self.score += 1
                    store.b_catch_score = self.score     # 镜像进 store
                    self.destroy(b[0])
                    b[2] = 9999.0                        # 标记移除
                elif b[2] > 760:
                    self.missed += 1
                    store.b_catch_missed = self.missed
                    self.destroy(b[0])
                    b[2] = 9999.0
            self.blocks = [b for b in self.blocks if b[2] < 9999.0]

            if self.auto and self.blocks and not self.done:
                # 篮子朝最靠下的方块移动（纯演示，保证无人值守能出结果）
                lowest = None
                for b in self.blocks:
                    if lowest is None or b[2] > lowest[2]:
                        lowest = b
                dx = lowest[1] - self.basket_x
                step = 640.0 * dt
                if abs(dx) <= step:
                    self.basket_x = lowest[1]
                else:
                    self.basket_x += step if dx > 0 else -step
                self.basket.x = int(self.basket_x) - 70

            if self.missed >= 3 and not self.done:
                self.done = True
                renpy.timeout(0)     # 立即触发一次 event，走结束出口（Pong 同款）

            return 0.016

        # ---- 事件回调：返回非 None 即以该值结束交互（F-30.1）----
        def catch_event(self, ev, x, y, st):
            import renpy.pygame as pygame

            if self.done:
                return self.score
            if ev.type == pygame.MOUSEMOTION:
                self.basket_x = max(80.0, min(1200.0, float(x)))
                self.basket.x = int(self.basket_x) - 70
            raise renpy.IgnoreEvent()

    # ---- init 阶段纯逻辑自测：getstate/setstate 往返（pickle 修法的机器验证）----
    def b_catch_selftest():
        g = BCatchGame(auto=True)
        g.score = 2
        g.missed = 1
        g.basket_x = 333.0
        state = g.__getstate__()
        g2 = BCatchGame.__new__(BCatchGame)
        g2.__setstate__(state)
        assert g2.score == 2 and g2.missed == 1
        assert abs(g2.basket_x - 333.0) < 0.001
        assert g2.basket is not None, "setstate 后篮子句柄必须已重建"
        # pickle 级验证：state 本身可被 pickle（纯数据 + Solid）
        import pickle
        data = pickle.dumps(state)
        state2 = pickle.loads(data)
        assert state2["basket_x"] == 333.0

    b_catch_selftest()

# =====================================================================
# screen + 入口：篮子跟随鼠标（触屏为触点），漏 3 个结束
# =====================================================================
screen b_catch_screen(auto=False):
    modal True

    default game = BCatchGame(auto=auto)
    add game

    text "接东西：移动鼠标接住下落方块" size 30 color "#e8e8e8" xpos 40 ypos 24
    text "得分 [b_catch_score] · 漏掉 [b_catch_missed]/3" size 22 color "#9aa4b0" xpos 40 ypos 62

    if game.done:
        timer 0.6 action Return(game.score)
    key "K_ESCAPE" action Return(-1)      # 逃生门：手动模式随时可退


label b_path_b_catch(auto=False):
    # ---- 开场仪式 ----
    $ renpy.block_rollback()      # 逐帧玩法不参与回滚（facts §7.1）
    $ renpy.free_memory()         # 官方：minigame 前释放内存
    $ b_catch_score = 0
    $ b_catch_missed = 0

    call screen b_catch_screen(auto=auto)
    $ b_catch_result = _return

    # ---- 收场仪式 ----
    $ renpy.block_rollback()
    $ renpy.checkpoint()
    if b_catch_result < 0:
        "中途退出。"
    elif auto:
        "自动演示结束：得分 [b_catch_result]。update 每帧回调返回 0.016 秒，篮子/方块全走 Sprite 批量渲染。"
    else:
        "游戏结束：得分 [b_catch_result]。实时分数镜像在 store（default），句柄存读档靠 getstate/setstate 重建。"
    return

