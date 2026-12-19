from functools import lru_cache
from math import ceil, cos, pi
import pygame as pg
from .base import Scene
from ..config import DESIGN_SIZE, GOLD
from ..resources import ASSETS, FONTS, scaled_image

#====================公共绘制====================

CREAM = (255, 241, 209)
INK = (28, 10, 39)
CARDS = ASSETS/"cards"

#缓存牌桌字体
@lru_cache(maxsize = 24)
def font(size):
    return pg.font.Font(
        str(FONTS/"SourceHanSerifSC-Bold.otf"),
        size
    )

#绘制带阴影的居中文字
def text(screen, value, x, y, size, color = CREAM):
    face = font(size)
    label = face.render(str(value), True, color)
    rect = label.get_rect(center = (x, y))

    screen.blit(
        face.render(str(value), True, INK),
        rect.move(1, 2)
    )

    screen.blit(label, rect)

#绘制四角星
def star(screen, x, y, radius):
    points = [
        (0, -4),
        (1, -1),
        (4, 0),
        (1, 1),
        (0, 4),
        (-1, 1),
        (-4, 0),
        (-1, -1)
    ]

    pg.draw.polygon(
        screen,
        GOLD,
        [
            (x+u*radius/4, y+v*radius/4)
            for u, v in points
        ]
    )

#====================卡牌布局====================

#根据牌对数生成从一开始的居中布局
def layout(pairs):
    rows = (
        1 if pairs <= 3
        else 2 if pairs <= 8
        else 3 if pairs <= 15
        else 4
    )

    columns = ceil(2*pairs/rows)
    gap = 18 if rows < 4 else 14

    #卡牌尺寸
    height = min(
        310,
        (664-(rows-1)*gap)//rows,
        int((1200-(columns-1)*18)/columns*405/230)
    )

    width = round(height*230/405)
    step = width+min(40, (1200-columns*width)//(columns-1))

    #最后一行单独居中
    grid = {}

    for index in range(2*pairs):
        row, column = divmod(index, columns)
        count = min(columns, 2*pairs-row*columns)

        rect = pg.Rect(0, 0, width, height)
        rect.centerx = 720+(2*column-count+1)*step//2
        rect.centery = 467+(2*row-rows+1)*(height+gap)//2

        grid[index+1] = rect

    return grid

#====================辅助记忆====================

#根据传入的可见记忆生成提示
def memory(state, position, offset = 0):
    partner = state.par[position]

    #未知位置或已移除位置
    if partner <= 0:
        return ""

    #确定位置
    if partner == position:
        return str(state.val[position]-offset)

    #关联位置
    values = sorted(
        (state.val[position], state.val[partner])
    )

    return "/".join(
        str(value-offset)
        for value in values
    )

#====================公共牌桌====================

class Table(Scene):
    flip_time = 0.26
    close_time = 0.32

    #保存场景引用和界面设置
    def __init__(self, app, previous, config):
        super().__init__(app)

        self.previous = previous
        self.config = dict(config)
        self.assist = config.get("assist", False)

        #当前已公开的卡牌及展示时间
        self.hand = {}
        self.age = {}

    #加载背景、卡背和牌面
    def on_enter(self):
        self.display.adaptive = False

        #牌桌背景
        self.bg = scaled_image(
            "game_bg.png",
            DESIGN_SIZE
        )

        #卡牌布局
        pairs = self.config["n"]
        self.grid = layout(pairs)
        deck = "tarot" if self.config.get("deck") else "simple"

        #按当前布局缩放卡牌
        def load(path):
            source = pg.image.load(str(path)).convert_alpha()

            return pg.transform.smoothscale(
                source,
                self.grid[1].size
            )

        #加载卡背
        self.back = load(CARDS/"backs/simple.png")

        #加载当前牌组
        self.faces = {
            value: load(CARDS/"faces"/deck/f"{value-1:02d}.png")
            for value in range(1, pairs+1)
        }

        self.clear_cards()

    #====================动画状态====================

    #切换显示阶段并重置计时
    def phase(self, state):
        self.state = state
        self.timer = 0.0

    #保存已公开的牌值并启动翻牌动画
    def flip(self, position, value):
        self.hand[position] = value
        self.age[position] = 0.0
        self.phase("flip")

    #清除本次展示的卡牌
    def clear_cards(self):
        self.hand.clear()
        self.age.clear()
        self.matched = False

    #推进阶段时间和每张牌的展示时间
    def tick(self, dt):
        self.timer += dt

        for position in self.age:
            self.age[position] += dt

    #====================卡牌动画====================

    #计算卡牌翻转、缩小和渐隐
    def card_image(self, position, strict_time):
        if position not in self.hand:
            return self.back, 1, 1

        width = 1
        height = 1
        front = True

        #翻牌动画
        if (
            self.state == "flip"
            and position == next(reversed(self.hand))
        ):
            width = cos(pi*min(1, self.timer/self.flip_time))
            front = width < 0

        #收牌动画
        elif self.state == "close":
            progress = min(1, self.timer/self.close_time)

            if self.matched:
                width = height = 1-progress*progress
            else:
                width = cos(pi*progress)
                front = width > 0

        #选择牌面
        image = (
            self.faces[self.hand[position]]
            if front else self.back
        )

        #严格计时只改变显示副本
        if front and strict_time:
            elapsed = self.age[position]-self.flip_time
            opacity = max(0, min(1, 2-2*elapsed/strict_time))

            image = image.copy()
            image.set_alpha(round(255*opacity))

        return image, abs(width), height

    #====================卡牌绘制====================

    #绘制一张卡牌及当前视角提供的标记
    def draw_card(
        self,
        screen,
        position,
        hover = False,
        focus = False,
        dim = False,
        mark = "",
        header = "",
        footer = "",
        strict_time = None
    ):
        rect = self.grid[position].copy()
        visible = position in self.hand

        #悬浮效果
        if hover or focus:
            rect.y -= 6

        image, width, height = self.card_image(
            position,
            strict_time
        )

        #降低不可选位置的透明度
        if dim and not visible:
            image = image.copy()
            image.set_alpha(105)

        #以中心为基准缩放
        box = pg.Rect(
            0,
            0,
            max(1, int(rect.w*width)),
            max(1, int(rect.h*height))
        )

        box.center = rect.center

        #卡牌阴影
        pg.draw.rect(
            screen,
            (24, 6, 25),
            box.move(2, 4),
            border_radius = 6
        )

        #选中及配对高亮
        if hover or focus or (
            visible and self.state == "look" and self.matched
        ):
            pg.draw.rect(
                screen,
                CREAM if hover else GOLD,
                box.inflate(7, 7),
                3,
                border_radius = 7
            )

        #绘制牌面
        if box.size != rect.size:
            image = pg.transform.smoothscale(image, box.size)

        screen.blit(image, box)

        #目标位置标记
        if focus:
            star(screen, rect.centerx, rect.top-8, 10)

            pg.draw.rect(
                screen,
                GOLD,
                rect.inflate(12, 12),
                1,
                border_radius = 10
            )

        #已经翻开的牌不绘制牌背信息
        if visible:
            return

        #顶部信息
        if header:
            text(
                screen,
                header,
                rect.centerx,
                rect.top+14,
                13
            )

        #辅助记忆
        if mark:
            y = rect.centery+rect.h//4
            height = max(17, min(30, rect.h//6))

            pg.draw.rect(
                screen,
                INK,
                (rect.x+4, y-height//2, rect.w-8, height),
                border_radius = 3
            )

            text(
                screen,
                mark,
                rect.centerx,
                y,
                min(height-3, max(12, rect.w//4)),
                GOLD
            )

        #底部信息
        if footer:
            text(
                screen,
                footer,
                rect.centerx,
                rect.bottom-15,
                14
            )