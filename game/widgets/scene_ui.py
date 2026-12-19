import math
from functools import lru_cache
from random import Random
import pygame as pg
from ..fonts import get_font
from .roller import Roller

#====================公共标题====================

GOLD = (255, 208, 74)
WHITE = (255, 242, 220)

#绘制从左向右淡出的装饰线
@lru_cache(maxsize = 8)
def divider(width = 424):
    layer = pg.Surface(
        (width, 1),
        pg.SRCALPHA
    )

    for x in range(width):
        layer.set_at(
            (x, 0),
            (*GOLD, round(220*(1-x/width)))
        )

    return layer

#按固定字距生成中英文标题
@lru_cache(maxsize = 4)
def heading(cn, en):
    layer = pg.Surface(
        (480, 124),
        pg.SRCALPHA
    )

    latin = pg.font.SysFont(
        "georgia,timesnewroman,liberationserif",
        16,
        bold = True
    )

    #逐字绘制标题
    def write(face, value, color, y, gap):
        x = 0

        for char in value:
            glyph = face.render(char, True, color)

            layer.blit(
                glyph,
                glyph.get_rect(midleft = (x, y))
            )

            x += glyph.get_width()+gap

    #标题阴影和装饰线
    write(get_font(52), cn, (50, 16, 63), 43, 7)
    write(get_font(52), cn, WHITE, 40, 7)
    write(latin, en, GOLD, 88, 5)

    layer.blit(divider(), (0, 114))

    return layer

#====================月相按钮====================

#在三倍尺寸的图层上绘制月亮、印记和星座
def moon_icons(gold, progress, phase):
    art = pg.Surface(
        (870, 180),
        pg.SRCALPHA
    )

    #月亮主体
    pg.draw.circle(
        art,
        gold,
        (159, 90),
        42
    )

    #月影移动
    shift = round(52*progress)

    pg.draw.circle(
        art,
        (0, 0, 0, 0),
        (174+shift, 78-shift),
        38
    )

    #最后八帧逐渐显示准备印记
    if phase > 16:
        fade = (phase-16)/8

        pg.draw.circle(
            art,
            (*gold, round(175*fade)),
            (159, 90),
            53,
            2
        )

        ink = pg.Color(*gold).lerp(
            (68, 24, 60, 255),
            fade
        )

        pg.draw.lines(
            art,
            ink,
            False,
            [(136, 89), (153, 106), (183, 73)],
            9
        )

    #星座连线
    stars = [
        (218, 44, 3),
        (229, 30, 5),
        (243, 27, 3),
        (257, 17, 7)
    ]

    pg.draw.lines(
        art,
        (*gold, 200),
        False,
        [(3*x, 3*y) for x, y, _ in stars],
        2
    )

    #四芒星
    for x, y, radius in stars+[(72, 20, 3), (29, 34, 2)]:
        shape = [
            (0, -radius),
            (1, -1),
            (radius, 0),
            (1, 1),
            (0, radius),
            (-1, 1),
            (-radius, 0),
            (-1, -1)
        ]

        pg.draw.polygon(
            art,
            gold,
            [
                (3*(x+u), 3*(y+v))
                for u, v in shape
            ]
        )

    return pg.transform.smoothscale(
        art,
        (290, 60)
    )

#缓存按钮帧，固定随机种子使星尘在相邻帧保持稳定
@lru_cache(maxsize = 128)
def action_button(style, title, hover, phase = None):
    if phase is None:
        phase = 24 if style == "ready" else 0

    #月相动画进度
    phase = max(0, min(24, phase))
    progress = phase/24
    progress = progress*progress*(3-2*progress)

    #按钮颜色
    gold = (
        (255, 237, 197)
        if hover else
        (
            255,
            198+round(15*progress),
            110+round(25*progress)
        )
    )

    layer = pg.Surface(
        (290, 60),
        pg.SRCALPHA
    )

    #星云
    for index in range(40, 0, -1):
        ratio = index/40
        alpha = int((210 if hover else 145)*(1-ratio)**1.4)

        bounds = (
            145-140*ratio,
            30-30*ratio,
            280*ratio,
            60*ratio
        )

        pg.draw.ellipse(
            layer,
            (116, 38, 198, alpha),
            bounds
        )

    #静态星尘
    rng = Random(114)

    for _ in range(165):
        x = rng.randrange(10, 280)
        y = round(rng.gauss(30, 9))

        if 4 <= y <= 55 and (
            abs(x-145) > 61 or abs(y-30) > 14
        ):
            layer.set_at(
                (x, y),
                (*gold, rng.randint(65, 255))
            )

    #星轨
    for side in (-1, 1):
        points = [
            (
                145+side*x,
                30+side*(20-(x-32)**2/250)
            )
            for x in range(85)
        ]

        pg.draw.aalines(
            layer,
            (*gold, 190),
            False,
            points
        )

    #月相柔光
    icons = moon_icons(gold, progress, phase)

    for scale, alpha in (
        (8, 180),
        (4, 140),
        (2, 100)
    ):
        halo = pg.transform.smoothscale(
            icons,
            (290//scale, 60//scale)
        )

        halo = pg.transform.smoothscale(
            halo,
            layer.get_size()
        )

        halo.set_alpha(alpha if hover else alpha//2)
        layer.blit(halo, (0, 0))

    layer.blit(icons, (0, 0))

    #叠加按钮文字
    color = (
        (255, 255, 245)
        if hover else (255, 237, 195)
    )

    label = get_font(22).render(
        " ".join(title),
        True,
        color
    )

    layer.blit(
        label,
        label.get_rect(center = (145, 30))
    )

    return layer

#====================动态星尘====================

#在目标画面上叠加动态星尘，保持按钮缓存不变
def draw_dust(screen, rect, clock, phase):
    for index in range(24):
        #粒子位置
        x = 19+index*17%63+(169 if index%2 else 0)
        y = 30+17*math.sin(clock+index*2.4)

        #粒子亮度
        light = (
            (1-phase/24)
            *(0.5+0.5*math.cos(clock*2+index))
        )

        point = (
            rect.x+x+round(3*math.cos(clock+index)),
            rect.y+round(y)
        )

        #混合星尘颜色
        if light > 0.15 and screen.get_clip().collidepoint(point):
            base = screen.get_at(point)

            screen.set_at(
                point,
                base.lerp((255, 210, 135, 255), light)
            )