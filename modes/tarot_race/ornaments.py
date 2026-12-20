from functools import lru_cache
from math import ceil, sqrt
import pygame as pg
from game.config import GOLD
from game.scenes.table import CREAM, text
from .config import FATIGUE_DURATION

#====================竞速绘制====================

LINE = (181, 139, 97)
MOON = (223, 195, 250)
VIOLET = (214, 154, 255)
TURN_TIME = 0.65

#缓存柔光，轮廓在柔光之上单独绘制
@lru_cache(maxsize = 24)
def glow(color, radius):
    image = pg.Surface((2*radius, 2*radius), pg.SRCALPHA)
    for r in range(radius, 0, -1):
        alpha = round(115*(1-r/radius)**2)
        pg.draw.circle(image, (*color, alpha), (radius, radius), r)
    return image

#====================日月徽记====================

#使用局部画布的实际中心作为坐标原点
class Drawing:
    #建立四倍采样坐标系
    def __init__(self, width, height, color):
        self.image = pg.Surface((width*4, height*4), pg.SRCALPHA)
        self.center = pg.Vector2(self.image.get_rect().center)
        self.color = color

    #将局部坐标换算为画布像素
    def point(self, x, y):
        return self.center+pg.Vector2(x, y)*4

    #绘制连续折线
    def line(self, points, width = 2):
        pg.draw.lines(self.image, self.color, False, points, round(width*4))

    #绘制四芒星
    def star(self, x, y, r):
        points = [(0, -12), (1, -1), (9, 0), (1, 1), (0, 12), (-1, 1), (-9, 0), (-1, -1)]
        pg.draw.polygon(self.image, self.color, [self.point(x+i*r/10, y+j*r/10) for i, j in points])

#对二次或三次贝塞尔曲线采样
def curve(*points):
    result = []
    for i in range(65):
        row = list(points)
        while len(row) > 1:
            row = [a.lerp(b, i/64) for a, b in zip(row, row[1:])]
        result.append(row[0])
    return result

#按同一圆心绘制徽记、刻度和冠弧
@lru_cache(maxsize = 24)
def crest(size, index, active):
    color = MOON if index else GOLD
    art = Drawing(144, 144, color)
    center = art.center
    scale = 4 if active else 3.24
    pg.draw.circle(art.image, color, center, round(41*scale), round(1.8*scale))
    for i in range(48):
        v = pg.Vector2(0, -scale).rotate(i*7.5)
        pg.draw.circle(art.image, color, center+v*46, 3)
        if i%2 == 0:
            length = 30 if i%6 == 0 else 35
            art.line([center+v*length, center+v*39], 1.6)

    #日月图案只缩放相对圆心的距离
    if index:
        moon = pg.Surface(art.image.get_size(), pg.SRCALPHA)
        pg.draw.circle(moon, color, center, round(25*scale))
        offset = pg.Vector2(11, -9)*scale
        pg.draw.circle(moon, (0, 0, 0, 0), center+offset, round(22*scale))
        art.image.blit(moon, (0, 0))
        art.star(19*scale/4, -8*scale/4, 9*scale/4)
    else:
        pg.draw.circle(art.image, color, center, round(13*scale))
        for i in range(12):
            ray = [(-2, -16), (0, -28), (2, -16)]
            points = [center+pg.Vector2(p).rotate(i*30)*scale for p in ray]
            pg.draw.polygon(art.image, color, points)

    #冠弧位于圆心上方，顶部星尖保留裁切余量
    if active:
        for sign in (-1, 1):
            arc = [art.point(sign*x, y) for x, y in ((47, -28), (35, -49), (12, -53))]
            art.line(curve(*arc))
            art.star(sign*30, -47, 4)
        art.star(0, -55, 10)
    return pg.transform.smoothscale(art.image.premul_alpha(), (size, size))

#====================星刻圆腹====================

#以瓶颈为原点，按定稿的三次贝塞尔曲线构建四个对称轮廓
@lru_cache(maxsize = 32)
def glass(progress, tired, reveal):
    color = VIOLET if reveal else GOLD
    sand = VIOLET if reveal else (198, 163, 212) if tired else (244, 202, 131)
    art = Drawing(160, 100, color)
    point = art.point
    right = curve(point(19, -38), point(36, -14), point(3, -10), point(3, 0))
    right += [pg.Vector2(p.x, 2*art.center.y-p.y) for p in right[-2::-1]]
    outline = right+[pg.Vector2(2*art.center.x-p.x, p.y) for p in reversed(right)]

    #砂面和玻璃共用同一轮廓，疲倦期间保持满砂
    pg.draw.polygon(art.image, (33, 12, 37), outline)
    grains = pg.Surface(art.image.get_size(), pg.SRCALPHA)
    bottom = 34-28*sqrt(progress)
    if progress < 1:
        top = -1-31*sqrt(1-progress)
        pg.draw.polygon(grains, sand, [point(-33, top), point(33, top), point(33, 0), point(-33, 0)])
    if progress:
        left = curve(point(-33, bottom+9), point(-10, bottom+7), point(0, bottom))
        pile = left+[pg.Vector2(2*art.center.x-p.x, p.y) for p in reversed(left)]
        pg.draw.polygon(grains, sand, pile+[point(33, 40), point(-33, 40)])
    mask = pg.Surface(grains.get_size(), pg.SRCALPHA)
    pg.draw.polygon(mask, (255, 255, 255, 255), outline)
    grains.blit(mask, (0, 0), special_flags = pg.BLEND_RGBA_MULT)
    art.image.blit(grains, (0, 0))
    pg.draw.lines(art.image, color, True, outline, 10)

    #瓶口、玻璃反光和放射刻度
    for sign in (-1, 1):
        for y, length in ((42, 24), (46, 14)):
            art.line([point(-length, sign*y), point(length, sign*y)], 2.6)
        arc = [point(sign*x, sign*y) for x, y in ((17, 31), (20, 21), (11, 16))]
        art.line(curve(*arc), 1.7)
        art.star(sign*32, 0, 5)
        for i in range(1, 12):
            v = pg.Vector2(sign*4, 0).rotate((i-6)*7.735)
            end = 47 if i%3 == 0 else 42
            art.line([art.center+v*37, art.center+v*end], 1.6)
    if reveal:
        art.star(-41, -18, 6)
        art.star(41, 18, 6)
        art.star(0, 0, 11)
    return art.image.premul_alpha(), bottom, sand

#====================原生分辨率界面====================

class Panel:
    #所有坐标从设计尺寸直接映射到有效显示区域
    def __init__(self, screen):
        self.screen = screen
        self.scale = screen.get_width()/1440

    #换算长度和线宽
    def px(self, length):
        return max(1, round(length*self.scale))

    #换算中心点
    def point(self, x, y):
        return round(x*self.scale), round(y*self.scale)

    #按目标字号直接渲染文本
    def label(self, value, x, y, size, color = CREAM):
        text(self.screen, value, *self.point(x, y), self.px(size), color)

    #绘制对齐像素的线条
    def line(self, x, y, end_x, end_y, width = 3, color = LINE):
        pg.draw.line(self.screen, color, self.point(x, y), self.point(end_x, end_y), self.px(width))

    #居中绘制图像
    def place(self, image, x, y):
        self.screen.blit(image, image.get_rect(center = self.point(x, y)))

    #绘制日月徽记和交错得分行
    def player(self, x, index, name, view, active):
        color = MOON if index else GOLD
        score = view.scores[index]
        if active:
            self.place(glow(color, self.px(91)), x, 286)
        icon = crest(self.px(180), index, active)
        rect = icon.get_rect(center = self.point(x, 286))
        self.screen.blit(icon, rect, special_flags = pg.BLEND_PREMULTIPLIED)
        self.label(name, x, 404, 31, color)
        self.label(f"{score} / {view.goal}", x, 480, 42, color)

        #每行独立居中，长短行相差半格
        rows = ceil(view.goal/7)
        used = 0
        for row in range(rows):
            end = ((row+1)*view.goal+rows//2)//rows
            for col in range(end-used):
                cx = x+(2*col-end+used+1)*12
                cy = 551+row*25
                points = [self.point(cx+i, cy+j) for i, j in ((0, -9), (9, 0), (0, 9), (-9, 0))]
                lit = used+col < score
                if lit:
                    self.place(glow(color, self.px(18)), cx, cy)
                pg.draw.polygon(self.screen, color if lit else (116, 76, 103), points)
            used = end

    #瓶身和落砂在同一画布内合成，统一旋转和缩放
    def hourglass(self, view, reveal, elapsed, turning):
        tired = not view.limit or view.rest > 0
        progress = 1 if tired else view.fatigue/view.limit
        image, bottom, sand = glass(progress, tired, reveal)
        if turning:
            t = turning/TURN_TIME
            image = pg.transform.rotate(image, 180*t*t*(3-2*t))
        elif not tired:
            image = image.copy()
            cx, cy = image.get_rect().center
            y = (elapsed*36)%5.2
            while y < bottom:
                start = cy+round(y*4)
                end = cy+round(min(bottom, y+1.7)*4)
                image.fill(sand, (cx-5, start, 10, max(1, end-start)))
                y += 5.2

        #光晕与旋转后的图像始终共用一个中心
        if reveal:
            self.place(glow(VIOLET, self.px(86)), 720, 745)
        image = pg.transform.smoothscale_by(image, self.px(118)/400)
        rect = image.get_rect(center = self.point(720, 745))
        self.screen.blit(image, rect, special_flags = pg.BLEND_PREMULTIPLIED)

    #首尾分别对应零和满值，启示点只改变颜色
    def fatigue(self, view, reveal):
        rest = view.rest
        limit = FATIGUE_DURATION if rest else view.limit
        value = rest or view.fatigue
        middle = (limit+1)//2
        color = MOON if rest else GOLD
        if reveal:
            label, note = "魔女启示", "双方共同观察"
        elif not limit:
            label, note = "永久疲倦", "每回合尝试启示"
        elif rest:
            label, note = f"疲倦 · 剩余 {rest} 回合", "秘密交换已停止"
        else:
            label = f"魔女 · 亢奋 {value} / {limit}"
            note = f"距启示 {middle-value} 点" if value < middle else f"距疲倦 {limit-value} 点"
        self.label(label, 425, 709, 22, VIOLET if reveal else GOLD)
        self.label(note, 425, 779, 17)

        #进度线与星位使用同一组坐标
        self.line(287, 745, 563, 745, 2)
        step = 276/(limit or 2)
        if limit:
            self.line(287, 745, 287+step*value, 745, 4, color)
        for i in range((limit or 2)+1):
            x = 287+step*i
            tone = color if i <= value or i == limit else LINE
            if not limit:
                tone = MOON
            elif not rest and i == middle:
                tone = VIOLET
            if i == value and limit:
                self.place(glow(tone, self.px(18)), x, 745)
            radius = 11 if i == value else 9 if i in (0, limit) else 6
            radius = min(radius, step*0.45)
            points = [(0, -5), (1, -1), (4, 0), (1, 1), (0, 5), (-1, 1), (-4, 0), (-1, -1)]
            pg.draw.polygon(self.screen, tone, [self.point(x+a*radius/4, 745+b*radius/4) for a, b in points])