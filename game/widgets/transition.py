import math
from pathlib import Path
from random import Random
import pygame as pg

#====================公共计算====================

#将进度限制在单位区间并平滑起止速度
def ease(progress):
    progress = max(0, min(1, progress))
    return progress*progress*(3-2*progress)

#按指定透明度绘制转场专用图层
def blend(screen, layer, opacity, position = (0, 0)):
    layer.set_alpha(round(255*opacity))
    screen.blit(layer, position)

#====================夜蝠迁徙====================

class Bats:
    duration = 0.8

    #生成固定的蝙蝠群和渐变遮罩
    def __init__(self, old, new, back):
        self.old = old
        self.new = new
        self.back = back
        rng = Random(66)
        self.bats = sorted(
            (
                rng.uniform(7, 42),
                rng.uniform(-130, 130),
                rng.uniform(-65, 465),
                rng.random()*6.28
            )
            for _ in range(180)
        )

        #绘制中心较深的竖向遮罩
        width, height = old.get_size()
        veil_width = max(2, width//3)
        self.veil = pg.Surface((veil_width, height), pg.SRCALPHA)

        for x in range(veil_width):
            intensity = math.exp(-((2*x/veil_width-1)*2.4)**2)
            color = (16, 3, 31, round(252*intensity))
            pg.draw.line(self.veil, color, (x, 0), (x, height))

    #按波浪边界逐行显示新场景并绘制蝙蝠
    def draw(self, screen, elapsed):
        width, height = screen.get_size()
        scale_x, scale_y = width/640, height/400
        front = 1100*elapsed/self.duration-230
        veil_width = self.veil.get_width()
        screen.blit(self.old, (0, 0))

        #每六个像素绘制一条水平区域
        for y in range(0, height, 6):
            x = round(scale_x*(front+35*math.sin(y/scale_y/80+5*elapsed)))

            if self.back:
                x = width-x

            start, end = (
                (max(0, x), width)
                if self.back else (0, min(width, x))
            )

            if end > start:
                screen.blit(
                    self.new,
                    (start, y),
                    (start, y, end-start, 6)
                )

            screen.blit(
                self.veil,
                (x-veil_width//2, y),
                (0, y, veil_width, 6)
            )

        #按体型从小到大绘制蝙蝠
        for radius, offset, base_y, phase in self.bats:
            y = base_y+26*math.sin(phase+9*elapsed)
            x = front+offset+35*math.sin(y/80+5*elapsed)

            if self.back:
                x = 640-x

            #根据振翅相位生成左右两翼
            flap = math.sin(23*elapsed+phase)
            wing = [
                (0, 0.34),
                (0.23, 0.09),
                (0.42, 0.16),
                (0.53, -0.02),
                (0.73, 0.03),
                (1, -0.5-0.46*flap),
                (0.57, -0.37-0.28*flap),
                (0.13, -0.07),
                (0.09, -0.27),
                (0, -0.15)
            ]

            points = [
                (
                    scale_x*(x+side*radius*u),
                    scale_y*(y+radius*(v+0.14*u*side))
                )
                for side in (1, -1)
                for u, v in (wing if side == 1 else wing[::-1])
            ]

            color = (int(49-radius), 4, int(78-1.3*radius))
            pg.draw.polygon(screen, color, points)

#====================错层渐隐====================

class Shift:
    duration = 0.56
    bands = (
        (0, 144),
        (144, 360),
        (504, 264),
        (768, 132)
    )

    #在场景仍有效时保存背景和界面分层
    @classmethod
    def capture(cls, scene):
        background = scene.bg.copy()
        interface = pg.Surface(background.get_size(), pg.SRCALPHA)
        scene.draw_ui(interface)

        #按界面区域划分独立图层
        layers = [
            interface.subsurface((0, top, 650, height))
            for top, height in cls.bands
        ]
        return background, layers

    #保存两组快照和滑动方向
    def __init__(self, old, new, back):
        self.old, old_layers = old
        self.new, new_layers = new
        self.layers = (old_layers, new_layers)
        self.direction = -1 if back else 1

    #渐变背景并错开各层的滑动时间
    def draw(self, screen, elapsed):
        progress = elapsed/self.duration
        screen.blit(self.old, (0, 0))
        blend(screen, self.new, ease(progress))

        #第三层只改变透明度
        for incoming, layers in enumerate(self.layers):
            for index, layer in enumerate(layers):
                delay = 0.06*index+0.34*incoming

                amount = (
                    ease(progress)
                    if index == 2 else ease((progress-delay)/0.48)
                )

                opacity = amount if incoming else 1-amount
                distance = self.direction*(2*incoming-1)*80
                x = 0 if index == 2 else round(distance*(1-opacity))

                blend(
                    screen,
                    layer,
                    opacity,
                    (x, layer.get_offset()[1])
                )

#====================丝绒幕布====================

class Velvet:
    close = 3.6
    hold = 1.5
    opening = 1.8
    duration = close+hold+opening
    folder = Path(__file__).resolve().parents[1]/"assets/animations/velvet"

    #保存开局前后的画面及单帧缓存
    def __init__(self, old, new):
        self.old = old
        self.new = new
        self.key = None
        self.frame = None

    #按闭幕、停留和开幕阶段选择帧名
    def name(self, elapsed):
        #闭幕阶段
        if elapsed < self.close:
            index = min(107, int(elapsed*108/self.close))
            return f"close{index:03d}"

        #完全闭合阶段
        elapsed -= self.close+self.hold

        if elapsed < 0:
            return "closed"

        #开幕阶段
        index = min(53, int(elapsed*54/self.opening))
        return f"open{index:03d}"

    #幕布闭合后切换底图，仅在帧变化时读取资源
    def draw(self, screen, elapsed):
        screen.blit(self.old if elapsed < self.close else self.new, (0, 0))

        if elapsed <= 0 or elapsed >= self.duration:
            return

        #加载当前帧并适配画布
        key = self.name(elapsed)

        if key != self.key:
            frame = pg.image.load(
                str(self.folder/(key+".webp"))
            ).convert_alpha()

            if frame.get_size() != screen.get_size():
                frame = pg.transform.smoothscale(
                    frame,
                    screen.get_size()
                )

            self.frame = frame
            self.key = key

        #绘制幕布
        screen.blit(self.frame, (0, 0))