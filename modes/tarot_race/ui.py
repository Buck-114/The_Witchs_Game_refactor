from math import ceil, degrees
import pygame as pg
from game.config import DESIGN_SIZE, GOLD
from game.resources import image, scaled_image
from game.scenes.table import CARDS, INK, text, memory
from game.scenes.interactive import InteractiveTable
from ..rng import RNG
from ..setup import Setup
from .loop import RaceGame
from .player import RaceBot, RacePlayerState
from .config import FATIGUE_INITIAL
from .ornaments import LINE, VIOLET, TURN_TIME, Panel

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
    names = ("玩家", "对手")
    keys = (pg.K_m, pg.K_SPACE, pg.K_RIGHT, pg.K_r, pg.K_n, pg.K_ESCAPE)

    #保留原始牌图，幕布转场期间使用设计画布
    def on_enter(self):
        self.display.adaptive = False
        self.back = image(CARDS/"backs/simple.png")
        self.faces = {
            value: image(CARDS/"faces/simple"/f"{value-1:02d}.png")
            for value in range(1, self.config["n"]+1)
        }
        self.ratio = self.back.get_height()/self.back.get_width()
        self.buttons = [pg.Rect(24+232*i, 828, 232, 56) for i in range(len(self.keys))]
        self.start(self.config.get("seed"))

    #按有效窗口区域将鼠标还原至设计坐标
    def pointer(self, point):
        area = pg.Rect((0, 0), DESIGN_SIZE).fit(self.display.target.get_rect())
        if area.collidepoint(point):
            return (point[0]-area.x)*1440/area.w, (point[1]-area.y)*900/area.h
        return -1, -1

    #使用独立随机分支安排牌阵，重开不重复缩放素材
    def arrange(self, game):
        count = game.size*2
        ratio = self.ratio
        best = 0
        for columns in range(1, count+1):
            rows = ceil(count/columns)
            size = min(942/(1.17*columns+0.32), 522/((ratio+0.16)*rows+0.22))
            if size > best:
                best, cols = size, columns

        #布局尺寸与实际绘制像素分离
        self.width = best
        self.cache = {}
        self.places = {}
        rng = RNG(game.seed).fork("race_spread")
        rows = ceil(count/cols)
        for i in range(count):
            row, col = divmod(i, cols)
            total = min(cols, count-row*cols)
            x = col-(total-1)/2
            u = 2*x/max(1, total-1)
            y = (row-(rows-1)/2)*(ratio+0.16)
            y += 0.14*(u*u-0.5)+0.09*(rng.random()-0.5)
            center = round(720+x*best*1.17), round(408+y*best)
            angle = degrees(0.07*u+0.045*(rng.random()-0.5))
            self.places[i+1] = center, angle

    #按旋转后的牌面判断点击
    def hit(self, position, point):
        center, angle = self.places[position]
        delta = (pg.Vector2(point)-center).rotate(-angle)
        return abs(delta.x) <= self.width/2 and abs(delta.y) <= self.width*self.ratio/2

    #使用指定种子重开或生成新局
    def start(self, seed = None):
        bot = TableBot(RacePlayerState(self.config["n"]))
        game = RaceGame.create(
            self.config["n"], goal = self.config["g"], seed = seed,
            player1 = "ui", player2 = bot,
            destiny_count = self.config["s"], initial_limit = self.config["M"]
        )
        self.arrange(game)
        self.settled = 0
        self.cycle = 0
        self.turning = 0
        self.message = "请选择第一张牌"
        self.start_game(game, game.players[0], bot)

    #只读取公开视图和真人记忆，周期变化时启动翻转
    def snapshot(self):
        self.view = self.game.view()
        self.known = self.game.players[0].state.copy()
        if self.view.cycle != self.cycle and self.view.limit:
            self.turning = TURN_TIME
        self.cycle = self.view.cycle

    #暂停时冻结落砂和翻转
    def update(self, dt):
        self.display.adaptive = True
        if not self.paused:
            self.turning = max(0, self.turning-dt)
        super().update(dt)

    #同一回合结算后的额外翻牌为魔女启示
    def present(self, action, data):
        if action == "flip":
            if self.game.round == self.settled:
                self.revelation = data[0]
            self.message = "揭示牌面"
        elif action == "look":
            self.settled = self.game.round
            value = next(iter(self.hand.values()))
            bonus = value in self.view.destiny
            points = self.view.destiny_score if bonus else 1
            label = "命运配对" if bonus else "配对成功"
            self.message = f"{label}  +{points}" if data[0] else "配对失败"
        elif action in ("choose", "think"):
            who = "请选择" if action == "choose" else "对手选择"
            self.message = who+("第二张牌" if self.hand else "第一张牌")
        super().present(action, data)

    #统一处理底部按钮和快捷键
    def action(self, key):
        if key == pg.K_ESCAPE:
            self.app.change_scene(self.previous)
        elif key == pg.K_SPACE and self.state != "over":
            self.paused = not self.paused
        elif key == pg.K_RIGHT and self.state != "over":
            self.paused = True
            if self.state == "wait":
                self.poll()
            else:
                self.advance()
        elif key == pg.K_r:
            self.start(self.game.seed)
        elif key == pg.K_n:
            self.start()
        elif key == pg.K_m:
            self.assist = not self.assist

    #仅向当前有效请求提交位置
    def handle_event(self, event):
        if event.type == pg.KEYDOWN:
            self.action(event.key)
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            point = self.pointer(event.pos)
            for rect, key in zip(self.buttons, self.keys):
                if rect.collidepoint(point):
                    self.action(key)
                    return
            if not self.paused:
                for position in self.choices:
                    if self.hit(position, point):
                        self.choose(position)
                        return

    #====================竞速界面====================

    #仅对启示牌的显示副本着色
    def card_image(self, position, strict_time):
        image, width, height = super().card_image(position, strict_time)
        if position == self.revelation:
            image = pg.transform.grayscale(image)
            image.fill((*VIOLET, 255), special_flags = pg.BLEND_RGBA_MULT)
        return image, width, height

    #原图先旋转再缩至最终像素，静止卡牌复用上一次结果
    def draw_tile(self, panel, position, hover):
        center, angle = self.places[position]
        mark = memory(self.known, position) if self.assist and position not in self.hand else ""
        reveal = position == self.revelation
        match = self.matched and self.state == "look" and position in self.hand
        scale = self.width*panel.scale/self.back.get_width()
        key = scale, hover, mark, reveal, match, self.hand.get(position)
        cached = self.cache.get(position)
        moving = position in self.hand and self.state in ("flip", "close")
        if moving or not cached or cached[0] != key:
            source, width, height = self.card_image(position, None)
            size = max(1, round(source.get_width()*width)), max(1, round(source.get_height()*height))
            if size != source.get_size():
                source = pg.transform.scale(source, size)
            unit = self.back.get_width()/self.width
            pad = round(15*unit)
            tile = pg.Surface((size[0]+2*pad, size[1]+2*pad), pg.SRCALPHA)
            rect = pg.Rect(pad, pad, *size)
            if reveal or hover or match:
                color = VIOLET if reveal else GOLD
                for i in range(12, 0, -1):
                    margin = round(2*i*unit)
                    pg.draw.rect(tile, (*color, (13-i)*18), rect.inflate(margin, margin), border_radius = pad//2)
            tile.blit(source, rect)

            #记忆文字与牌面一起旋转
            if mark:
                band = rect.inflate(-round(6*unit), 0)
                band.h = round(rect.w*0.31)
                band.centery = rect.centery+rect.h//4
                pg.draw.rect(tile, INK, band)
                text(tile, mark, *band.center, round(rect.w*(0.22 if len(mark) < 5 else 0.17)), GOLD)
            rotated = pg.transform.rotate(tile.premul_alpha(), -angle)
            result = pg.transform.smoothscale_by(rotated, scale)
            if moving:
                self.cache.pop(position, None)
            else:
                self.cache[position] = key, result
        else:
            result = cached[1]
        x, y = center
        rect = result.get_rect(center = panel.point(x, y-6 if hover else y))
        panel.screen.blit(result, rect, special_flags = pg.BLEND_PREMULTIPLIED)

    #命运牌按数量换行
    def draw_destiny(self, panel):
        values = self.view.destiny
        if not values:
            panel.label("无命运牌", 1015, 745, 21, GOLD)
            return
        panel.label(f"命运牌 · 每对 {self.view.destiny_score} 分", 1015, 704, 21, GOLD)
        rows = ceil(len(values)/8)
        cols = ceil(len(values)/rows)
        for row in range(rows):
            group = values[row*cols:(row+1)*cols]
            for col, value in enumerate(group):
                x = 1015+(2*col-len(group)+1)*min(35, 180//len(group))
                y = 759+14*(2*row-rows+1)
                panel.label(value, x, y, 24 if rows == 1 else 18)

    #在实际窗口内等比绘制，转场快照仍支持设计尺寸
    def draw(self, screen):
        area = pg.Rect((0, 0), DESIGN_SIZE).fit(screen.get_rect())
        if min(area.size) < 1:
            return
        board = screen.subsurface(area)
        panel = Panel(board)
        board.blit(scaled_image("game_bg.png", area.size), (0, 0))
        pg.draw.rect(board, LINE, area.move(-area.x, -area.y).inflate(-2*panel.px(14), -2*panel.px(14)), panel.px(3))
        panel.line(15, 822, 1425, 822)
        for x in (234, 1206):
            panel.line(x, 27, x, 803)
        panel.line(247, 677, 1193, 677, 2)

        #只绘制仍在场的公开位置
        mouse = self.pointer(pg.mouse.get_pos())
        for position in self.known.active_positions():
            hover = not self.paused and position in self.choices and self.hit(position, mouse)
            self.draw_tile(panel, position, hover)

        #身份、回合和结算
        reveal = self.revelation is not None
        over = self.state == "over"
        for index, x in enumerate((124, 1316)):
            active = not over and self.view.current == index
            panel.player(x, index, self.names[index], self.view, active)
        message = "魔女启示" if reveal else self.message
        if over:
            message = "平局" if self.result is None else self.names[self.result]+"获胜"
        elif self.paused:
            message = "已暂停"
        panel.label(f"第 {self.view.turn} 回合", 720, 53, 22, GOLD)
        for x in (520, 808):
            panel.line(x, 53, x+112, 53, 2)
        panel.label(self.error or message, 720, 99, 30, VIOLET if reveal else GOLD)

        #魔女信息和底部操作
        panel.fatigue(self.view, reveal)
        panel.hourglass(self.view, reveal, self.elapsed, self.turning)
        self.draw_destiny(panel)
        labels = (
            "M  辅助记忆 · "+("开" if self.assist else "关"),
            "空格  "+("继续" if self.paused else "暂停"),
            "→  单步", "R  同牌重开", "N  新局", "Esc  返回"
        )
        for rect, label in zip(self.buttons, labels):
            panel.label(label, *rect.center, 19, VIOLET if rect.collidepoint(mouse) else GOLD)