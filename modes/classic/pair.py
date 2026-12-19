import pygame as pg
from game.config import DESIGN_SIZE, GOLD
from game.scenes.table import text, star
from game.scenes.interactive import InteractiveTable
from .loop import ClassicGame

#====================经典配对====================

DIFFICULTIES = ("休闲", "简单", "普通", "困难", "地狱")

class PairTable(InteractiveTable):
    #创建对局并将交互接口绑定到真人角色
    def on_enter(self):
        super().on_enter()
        game = ClassicGame.from_config(self.config, self.human_witch)
        self.buttons = [pg.Rect(x-88, 824, 176, 58) for x in (414, 618, 822, 1026)]
        self.start_game(game, game.witch if self.human_witch else game.player)
        self.strict_time = self.delay if self.config.get("strict") else None

    #保存仅供当前身份绘制的信息
    def snapshot(self):
        self.turn = self.game.round
        self.active = self.game.active
        self.known = self.game.player.state.copy()
        if self.human_witch:
            self.board = self.game.board.copy()

    #返回、重开、切换辅助或暂停
    def action(self, index):
        if index == 0:
            self.app.change_scene(self.previous)
        elif index == 1:
            self.app.change_scene(type(self)(self.app, self.previous, self.config))
        elif self.state != "over":
            if index == 2:
                self.assist = not self.assist
            elif index == 3:
                self.paused = not self.paused

    #处理快捷键、键盘选牌和鼠标点击
    def handle_event(self, event):
        choices = () if self.paused else self.choices
        if event.type == pg.KEYDOWN:
            key = event.key
            actions = {pg.K_ESCAPE: 0, pg.K_r: 1, pg.K_m: 2, pg.K_SPACE: 3}
            if key in actions:
                self.action(actions[key])
            elif key in (pg.K_RETURN, pg.K_KP_ENTER):
                if self.state == "over":
                    self.action(1)
                else:
                    self.choose(self.cursor)
            elif choices and key in (pg.K_LEFT, pg.K_RIGHT, pg.K_UP, pg.K_DOWN):
                step = -1 if key in (pg.K_LEFT, pg.K_UP) else 1
                index = choices.index(self.cursor)+step if self.cursor in choices else 0
                self.cursor = choices[index%len(choices)]
        elif event.type == pg.MOUSEMOTION:
            self.cursor = None
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            point = self.display.to_ui(event.pos)
            if point is None:
                return
            for index, button in enumerate(self.buttons):
                if button.collidepoint(point):
                    self.action(index)
                    return
            for position in choices:
                if self.grid[position].collidepoint(point):
                    self.choose(position)
                    return

    #====================配对界面====================

    #显示回合、进度、时间、操作提示和倒计时
    def draw_status(self, screen):
        game = self.game
        single = game.mode == "single"
        rule = "单次配对" if single else "完全配对"
        goal = 1 if single else game.size
        seconds = int(self.elapsed)
        clock = f"{seconds//60:02}:{seconds%60:02}"
        text(screen, self.title, 188, 45, 28)
        text(screen, f"{rule} · {DIFFICULTIES[game.level]}", 188, 85, 17, GOLD)
        progress = f"{game.size-self.active} / {goal}"
        for x, label, value in ((1110, "回合", self.turn), (1220, "已配对", progress), (1340, "用时", clock)):
            text(screen, label, x, 39, 16, GOLD)
            text(screen, value, x, 76, 25)

        #阶段提示和倒计时
        messages = {
            "flip": "揭示牌面", "look": "配对成功" if self.matched else "配对失败",
            "close": "回合结算", "over": "对局结束"
        }
        text(screen, messages.get(self.state, self.prompt()), 720, 57, 28)
        for x in (530, 910):
            star(screen, x, 57, 8)
        duration = {"look": self.delay, "swap": self.config.get("reaction")}.get(self.state)
        if duration:
            left = max(0, duration-self.timer)
            end = 610+round(165*left/duration)
            pg.draw.line(screen, (113, 69, 99), (610, 100), (775, 100), 3)
            pg.draw.line(screen, GOLD, (610, 100), (end, 100), 3)
            star(screen, end, 100, 5)
            text(screen, f"{left:.1f} s", 821, 97, 17, GOLD)

        #暂停或结算遮罩
        if self.paused or self.state == "over":
            shade = pg.Surface(DESIGN_SIZE, pg.SRCALPHA)
            shade.fill((12, 4, 24, 185))
            screen.blit(shade, (0, 0))
            title = "对局异常" if self.error else "暂停" if self.paused else "对局结束"
            note = "按空格继续" if self.paused else f"共用 {self.turn} 回合 · {clock} · 回车再来一局"
            text(screen, title, 720, 350, 54, GOLD)
            text(screen, self.error or note, 720, 438, 25)

    #绘制当前角色的牌面和底部工具栏
    def draw(self, screen):
        screen.blit(self.bg, (0, 0))
        mouse = self.display.to_ui(pg.mouse.get_pos()) or (-1, -1)
        for position in self.known.active_positions():
            pointed = position == self.cursor if self.cursor else self.grid[position].collidepoint(mouse)
            hover = not self.paused and position in self.choices and pointed
            self.draw_card(screen, position, hover, position == self.target,
                           strict_time = self.strict_time, **self.hints(position))

        #按钮文字跟随当前状态
        self.draw_status(screen)
        labels = ("Esc 返回准备", "R 重新开始", "M 辅助 "+("开" if self.assist else "关"), "空格 "+("继续" if self.paused else "暂停"))
        for rect, label in zip(self.buttons, labels):
            pg.draw.rect(screen, (44, 20, 57), rect, border_radius = 9)
            pg.draw.rect(screen, GOLD if rect.collidepoint(mouse) else (152, 113, 103), rect, 2, border_radius = 9)
            text(screen, label, *rect.center, 19)