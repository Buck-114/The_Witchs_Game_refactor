from math import ceil, degrees
import pygame as pg
from game.config import DESIGN_SIZE, GOLD
from game.scenes.table import CREAM, text, star
from game.scenes.interactive import InteractiveTable
from ..rng import RNG
from .loop import ClassicGame

#====================回合钟====================

DIFFICULTIES = ("休闲", "简单", "普通", "困难", "地狱")
LINE = (155, 112, 102)
FRAME_WIDTH = 3
DIVIDER_WIDTH = 2

#表盘线宽使用四倍采样画布的像素
RING_WIDTH = 7
TICK_WIDTH = 6
HOUR_WIDTH = 9

#在高分辨率透明层上绘制直杆和内凹四芒星
def pointer(color, width, mid, tip, spread):
    image = pg.Surface((960, 960), pg.SRCALPHA)
    base = mid-(tip-mid)*0.83
    start = 105*0.2
    rod = round(width*4)

    #直杆在星尾达到完全不透明，避免接缝
    for y in range(round(start*4), mid*4+1):
        alpha = min(1, (y/4-start)/(base-start))
        image.fill((*color, round(255*alpha)), (480-rod//2, 480-y, rod, 1))

    #从星尖到侧翼再到星尾，两侧镜像
    points = []
    for side in (1, -1):
        for i in range(-24, 25):
            t = side*i/24
            x = side*spread*(1-abs(t))**2
            y = mid+((tip-mid) if t < 0 else (base-mid))*t*t
            points.append((round(480+4*x), round(480-4*y)))
    pg.draw.polygon(image, color, points)
    return image

#生成静态刻度和外圈弧线
def dial():
    face = pg.Surface((960, 960), pg.SRCALPHA)
    center = pg.Vector2(480, 480)
    for radius in (82, 105):
        pg.draw.circle(face, LINE, center, radius*4, RING_WIDTH)

    #整点刻度比分钟刻度更长更粗
    for i in range(60):
        v = pg.Vector2(0, -4).rotate(i*6)
        major = i%5 == 0
        start = center+v*(87 if major else 96)
        width = HOUR_WIDTH if major else TICK_WIDTH
        pg.draw.line(face, GOLD if major else LINE, start, center+v*102, width)

    #四段外弧标记表盘方向
    for angle in range(0, 360, 90):
        arc = [center+pg.Vector2(0, -440).rotate(angle+i) for i in range(-19, 20)]
        pg.draw.lines(face, GOLD, False, arc, RING_WIDTH)
    return face

#====================经典配对====================

class PairTable(InteractiveTable):
    duel = False

    #按身份镜像分栏，沿用公共牌桌的素材和翻牌状态
    def on_enter(self):
        super().on_enter()
        game = ClassicGame.from_config(self.config, self.human_witch)

        #信息栏以分界线和同侧外框的中点为中心
        w, h = DESIGN_SIZE
        self.frame = pg.Rect(14, 14, w-28, h-28)
        self.bottom = h-86
        side = round(w*0.26)
        self.edge = side if self.human_witch else w-side
        outer = self.frame.left if self.human_witch else self.frame.right
        self.panel_center = (self.edge+outer)//2

        #错位使用独立随机源，不改变发牌顺序
        field = pg.Rect(self.edge+22 if self.human_witch else 36, 27, w-side-58, self.bottom-42)
        self.arrange(field.inflate(-40, 0), game.size*2, RNG(game.seed).fork("spread"))
        self.buttons = [pg.Rect(w*(2*i+1)//8-120, self.bottom+8, 240, 56) for i in range(4)]

        #每局只生成一次表盘和两根指针
        self.face = dial()
        self.needles = (pointer(GOLD, 2.65, 66, 81, 7.7), pointer(CREAM, 1.75, 86, 104, 5.6))
        self.angles = [30, 0]
        self.rendered = None
        self.step = 0

        #绑定真人角色并沿用准备界面的观察设置
        self.start_game(game, game.witch if self.human_witch else game.player)
        self.strict_time = self.delay if self.config.get("strict") else None

    #选择最大可用牌宽，末排独立居中，局内固定错位
    def arrange(self, field, count, rng):
        ratio = self.back.get_height()/self.back.get_width()
        size = 0
        for columns in range(1, count+1):
            rows = ceil(count/columns)
            candidate = min(
                field.w/(1.16*columns+0.24),
                (field.h-20)/(rows*(ratio+0.16)+0.13)
            )
            if candidate > size:
                size, cols = candidate, columns

        #单牌画布为选中标记和悬浮效果留出边距
        width = size*0.955
        shape = round(width), round(width*ratio)
        self.back = pg.transform.smoothscale(self.back, shape)
        self.faces = {
            value: pg.transform.smoothscale(image, shape)
            for value, image in self.faces.items()
        }
        self.tile = pg.Surface((shape[0]+56, shape[1]+56), pg.SRCALPHA)

        #每排分别打乱高度次序，保持整体弧度
        rows = ceil(count/cols)
        self.places = {}
        for row in range(rows):
            n = min(cols, count-row*cols)
            ranks = list(range(n))
            rng.shuffle(ranks)
            for col, rank in enumerate(ranks):
                pos = row*cols+col+1
                x = col-(n-1)/2
                u = 2*x/max(1, n-1)
                jitter = 0.8*(2*rank/(n-1)-1)+0.2*(2*rng.random()-1) if n > 1 else 0
                y = (row-(rows-1)/2)*size*(ratio+0.16)
                y += width*(0.17*(u*u-0.5)+0.083*jitter)
                center = round(field.centerx+x*size*1.16), round(field.centery+y)
                angle = degrees(0.085*u+0.035*(2*rng.random()-1))
                self.places[pos] = center, angle
                self.grid[pos] = pg.Rect(28, 28, *shape)

    #将鼠标逆旋转到单牌画布
    def hit(self, pos, point):
        center, angle = self.places[pos]
        delta = (pg.Vector2(point)-center).rotate(-angle)
        return self.grid[pos].collidepoint(delta+self.tile.get_rect().center)

    #只在魔女视角保存真实牌桌
    def snapshot(self):
        self.turn = self.game.round
        self.active = self.game.active
        self.known = self.game.player.state.copy()
        if self.human_witch:
            self.board = self.game.board.copy()

    #单机只按已揭示张数推进，双人插入魔女选择
    def update(self, dt):
        if self.paused:
            return
        super().update(dt)

        #后台交接期间保留上一节点
        if self.state not in ("wait", "over"):
            self.step = len(self.hand)
            if self.duel:
                self.step *= 2
                if self.state in ("swap", "think") or (self.state == "delay" and not self.human_witch):
                    self.step += 1

        #累积角度使跨回合时指针继续顺时针转动
        count = 5 if self.duel else 3
        targets = self.turn*30, 360*(self.turn-1+self.step/count)
        for i, target in enumerate(targets):
            self.angles[i] += (target-self.angles[i])*(1-0.001**(dt/0.38))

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

    #鼠标与键盘共用合法选项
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
                if self.hit(position, point):
                    self.choose(position)
                    return

    #====================配对界面====================

    #合成指针后统一降采样，静止时复用表盘
    def draw_clock(self, screen, x, y):
        angles = tuple(round(a, 1) for a in self.angles)
        if angles != self.rendered:
            face = self.face.copy()
            for image, angle in zip(self.needles, angles):
                hand = pg.transform.rotate(image, -angle%360)
                face.blit(hand, hand.get_rect(center = face.get_rect().center))
            self.clock = pg.transform.smoothscale(face, (272, 272))
            self.rendered = angles

        #表盘中央始终显示实际回合数
        screen.blit(self.clock, self.clock.get_rect(center = (x, y)))
        text(screen, f"{self.turn:02}", x, y-9, max(20, 88//max(2, len(str(self.turn)))))
        text(screen, "回 合", x, y+27, 14, GOLD)

    #显示身份、回合、当前操作及成绩
    def draw_status(self, screen):
        x = self.panel_center
        game = self.game
        single = game.mode == "single"
        rule = "单次配对" if single else "完全配对"
        minutes, seconds = divmod(int(self.elapsed), 60)
        clock = f"{minutes:02}:{seconds:02}"

        #身份和规则共用表盘中轴
        text(screen, "魔 女" if self.human_witch else "玩 家", x, 83, 20, GOLD)
        for dx in (-69, 69):
            star(screen, x+dx, 83, 7)
        text(screen, "塔罗配对", x, 135, 36)
        text(screen, f"{rule}  ·  {DIFFICULTIES[game.level]}", x, 181, 17, GOLD)
        if self.duel:
            label = f"第二局  ·  首局 {self.player_turns} 回合" if self.human_witch else "双人  ·  第一局"
            text(screen, label, x, 215, 16)
        self.draw_clock(screen, x, 377)

        #操作提示只在观察和换牌阶段显示倒计时
        for y in (539, 640):
            pg.draw.line(screen, LINE, (x-132, y), (x+132, y), DIVIDER_WIDTH)
        messages = {
            "flip": "揭示牌面", "look": "配对成功" if self.matched else "配对失败",
            "close": "回合结算", "over": "对局结束", "wait": "",
            "delay": "玩家选牌" if self.human_witch else "魔女选牌", "think": "保留原牌"
        }
        duration = {"look": self.delay, "swap": self.config.get("reaction", 3)}.get(self.state)
        text(screen, messages.get(self.state, self.prompt()), x, 572 if duration else 588, 21)
        if duration:
            left = max(0, duration-self.timer)
            end = x-113+round(164*left/duration)
            pg.draw.line(screen, LINE, (x-113, 611), (x+51, 611), FRAME_WIDTH)
            pg.draw.line(screen, GOLD, (x-113, 611), (end, 611), FRAME_WIDTH)
            star(screen, end, 611, 5)
            text(screen, f"{left:.1f} s", x+91, 609, 16, GOLD)

        #单次配对只需完成一对
        progress = f"{game.size-self.active} / {1 if single else game.size}"
        pg.draw.line(screen, LINE, (x, 691), (x, 752), DIVIDER_WIDTH)
        for dx, label, value in ((-78, "已配对", progress), (78, "用时", clock)):
            text(screen, label, x+dx, 699, 16, GOLD)
            text(screen, value, x+dx, 739, 25)

        #暂停与结算遮罩保留底部操作入口
        if self.paused or self.state == "over":
            shade = pg.Surface(DESIGN_SIZE, pg.SRCALPHA)
            shade.fill((12, 4, 24, 185))
            screen.blit(shade, (0, 0))
            title = "对局异常" if self.error else "暂停" if self.paused else "对局结束"
            note = "按空格继续" if self.paused else f"共用 {self.turn} 回合 · {clock} · 回车再来一局"
            text(screen, title, 720, 350, 54, GOLD)
            text(screen, self.error or note, 720, 438, 25)

    #整张牌连同标记绕自身中心旋转
    def draw(self, screen):
        screen.blit(self.bg, (0, 0))
        pg.draw.rect(screen, LINE, self.frame, FRAME_WIDTH)
        left = self.frame.left, self.bottom
        right = self.frame.right-1, self.bottom
        pg.draw.line(screen, LINE, left, right, FRAME_WIDTH)
        pg.draw.line(screen, LINE, (self.edge, 44), (self.edge, self.bottom-30), FRAME_WIDTH)
        for y in (44, self.bottom-30):
            star(screen, self.edge, y, 8)

        #复用单牌画布绘制翻牌和辅助标记
        mouse = self.display.to_ui(pg.mouse.get_pos()) or (-1, -1)
        for pos in self.known.active_positions():
            pointed = pos == self.cursor if self.cursor else self.hit(pos, mouse)
            hover = not self.paused and pos in self.choices and pointed
            self.tile.fill((0, 0, 0, 0))
            self.draw_card(self.tile, pos, hover, pos == self.target,
                           strict_time = self.strict_time, **self.hints(pos))
            center, angle = self.places[pos]
            card = pg.transform.rotozoom(self.tile, -angle, 1)
            screen.blit(card, card.get_rect(center = center))

        #操作栏在遮罩之后绘制
        self.draw_status(screen)
        labels = ("Esc   返回准备", "R   重新开始", "M   辅助记忆 · "+("开" if self.assist else "关"),
                  "空格   "+("继续" if self.paused else "暂停"))
        for rect, label in zip(self.buttons, labels):
            text(screen, label, *rect.center, 19, CREAM if rect.collidepoint(mouse) else GOLD)