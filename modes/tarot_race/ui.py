import pygame as pg
from game.config import GOLD
from game.scenes.table import text, memory
from game.scenes.interactive import InteractiveTable
from ..setup import Setup
from .loop import RaceGame
from .player import RaceBot, RacePlayerState
from .config import FATIGUE_INITIAL

#====================塔罗竞速====================

class RaceSetup(Setup):
    title = "塔罗竞速"

    #根据牌对数设置目标分数和命运牌范围
    def options(self):
        self.add("n", "卡牌对数", (8, 9, 12, 15, 18, 20, 22), 12, unit = " 对")
        if not self.online:
            size = self.values["n"]
            self.add("g", "目标分数 g", range(1, size+1), size//2, unit = " 分")
            self.add("s", "命运牌数 s", range(size+1), 0, unit = " 对")
            self.add("M", "魔女初始上限 M", range(max(22, FATIGUE_INITIAL)+1), FATIGUE_INITIAL)
        self.add("obs_time", "观察时间", (0.1, 0.3, 0.5, 1, 2, 3, 5, 10), 2, unit = " 秒")
        self.add("assist", "辅助记忆", (False, True), False, ("关闭", "开启"), cycle = True)

    #默认目标跟随牌对数，自定义目标只限制上限
    def changed(self, key, old):
        if key == "n" and not self.online:
            size = self.values["n"]
            goal = self.values["g"]
            self.values["g"] = size//2 if goal == old//2 else min(goal, size)
            self.values["s"] = min(self.values["s"], size)

    #创建竞速牌桌
    def create(self, app, previous, config):
        return RaceTable(app, previous, config)

#====================竞速牌桌====================

class TableBot(RaceBot):
    #在选牌前让界面展示最新比分和记忆
    def choose(self, view, candidates):
        self.session.ask("think", 0.85)
        return super().choose(view, candidates)

class RaceTable(InteractiveTable):
    names = ("玩家", "贪心 Bot")

    #初始化公共资源并创建首局
    def on_enter(self):
        super().on_enter()
        self.start(self.config.get("seed"))

    #使用指定种子重开或生成新局
    def start(self, seed = None):
        bot = TableBot(RacePlayerState(self.config["n"]))
        game = RaceGame.create(
            self.config["n"], goal = self.config["g"], seed = seed,
            player1 = "ui", player2 = bot,
            destiny_count = self.config["s"], initial_limit = self.config["M"]
        )
        self.settled = 0
        self.message = "永久疲倦 · 禁止交换 · 每回合启示" if game.witch.exhausted else "等待首张翻牌"
        self.start_game(game, game.players[0], bot)

    #保存公开状态和真人记忆
    def snapshot(self):
        self.view = self.game.view()
        self.known = self.game.players[0].state.copy()

    #用翻牌前的记忆判断探索类型，再展示新的公开信息
    def present(self, action, data):
        if action == "flip":
            position, value = data
            if self.game.round == self.settled:
                self.revelation = position
                self.message += f" · 魔女启示 {position} 号"
            else:
                kind = {"U": "探索", "P": "翻关联牌", "D": "翻已知牌"}[self.known.status_at(position)]
                name = self.names[self.game.current]
                self.message = f"{name} · 第 {len(self.hand)+1} 张 · {kind} · {position} 号"
        elif action == "look":
            self.settled = self.game.round
            first, second = self.hand
            result = "配对得分" if data[0] else "失配"
            self.message = f"{self.names[self.game.current]} · {first} 号与 {second} 号 · {result}"
        super().present(action, data)

    #处理单步、同牌重开、新局和真人选牌
    def handle_event(self, event):
        if event.type == pg.KEYDOWN:
            if event.key == pg.K_ESCAPE:
                self.app.change_scene(self.previous)
            elif event.key == pg.K_SPACE and self.state != "over":
                self.paused = not self.paused
            elif event.key == pg.K_RIGHT and self.state != "over":
                self.paused = True
                if self.state == "wait":
                    self.poll()
                else:
                    self.advance()
            elif event.key == pg.K_r:
                self.start(self.game.seed)
            elif event.key == pg.K_n:
                self.start()
            elif event.key == pg.K_m:
                self.assist = not self.assist
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            point = self.display.to_ui(event.pos)
            if point and not self.paused:
                for position in self.choices:
                    if self.grid[position].collidepoint(point):
                        self.choose(position)
                        return

    #====================竞速界面====================

    #绘制真人记忆、启示和命运牌
    def draw(self, screen):
        screen.blit(self.bg, (0, 0))
        mouse = self.display.to_ui(pg.mouse.get_pos()) or (-1, -1)
        for position in self.known.active_positions():
            hover = not self.paused and position in self.choices and self.grid[position].collidepoint(mouse)
            mark = memory(self.known, position) if self.assist else ""
            self.draw_card(screen, position, hover, mark = mark)

        #启示和命运牌标记
        if self.revelation is not None:
            rect = self.grid[self.revelation].inflate(8, 8)
            pg.draw.rect(screen, (105, 235, 210), rect, 3, 7)
        if self.view.destiny:
            text(screen, f"命运 ×{self.view.destiny_score}", 60, 158, 19, GOLD)
            for index, value in enumerate(self.view.destiny):
                column, row = divmod(index, 11)
                text(screen, value, 60+1320*column, 205+50*row, 23, GOLD)
        self.draw_status(screen)

    #显示双方得分、疲倦状态和操作提示
    def draw_status(self, screen):
        view = self.view
        for index, name in enumerate(self.names):
            color = GOLD if index == view.current else (220, 207, 225)
            text(screen, f"{name}    {view.scores[index]} / {view.goal}", 280+880*index, 48, 32, color)
        phase = f"亢奋 {view.fatigue}/{view.limit}"
        if not view.limit:
            phase = "永久疲倦"
        elif view.rest:
            phase = f"疲倦剩余 {view.rest} 回合"
        title = f"第 {view.turn} 回合    {phase}"
        if self.state == "over":
            title = "平局" if self.result is None else self.names[self.result]+" 获胜"
        text(screen, "对局异常" if self.error else title, 720, 48, 29, GOLD)
        text(screen, self.error or self.message, 720, 102, 21)
        params = f"n {self.config['n']}    g {view.goal}    s {len(view.destiny)}    M {view.initial_limit}"
        text(screen, params, 250, 102, 18)

        #底部快捷键
        status = {"wait": "等待", "choose": "点击选牌", "think": "Bot 选牌", "flip": "翻牌",
                  "look": "观察", "close": "收牌", "over": "已结束"}[self.state]
        if self.revelation is not None:
            status = "魔女启示"
        if self.paused and self.state != "over":
            status = "已暂停"
        assist = "开" if self.assist else "关"
        text(screen, f"{status}    空格 暂停或继续    → 单步    M 记忆 {assist}    R 同牌重开    N 新局    Esc 返回", 720, 849, 21)