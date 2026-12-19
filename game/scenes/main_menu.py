import math
import random
from functools import lru_cache
import pygame as pg
from .base import Scene
from ..config import ASSETS, DESIGN_SIZE, TITLE
from ..fonts import get_font
from ..resources import image
from ..widgets.roller import STEP, RADIUS, FOCAL, wheel_face, wheel_step

#====================首页配置====================

ITEMS = ("开始游戏", "新手教程", "联机大厅", "收藏与装扮", "回放与统计", "游戏设置", "退出游戏")
GOLD = (255, 208, 74)
WHITE = (255, 242, 220)
DIM = (225, 209, 239)
ENGLISH = "THE WITCH’S GAME"
INTRO = 1.87

#将颜色条缩放成水平或垂直渐变
def gradient(size, colors, vertical = False):
    strip = pg.Surface((len(colors), 1), pg.SRCALPHA)
    for index, color in enumerate(colors):
        strip.set_at((index, 0), color)
    if vertical:
        strip = pg.transform.rotate(strip, -90)
    return pg.transform.smoothscale(strip, size)

#绘制带内凹曲线的四芒星
@lru_cache(maxsize = 64)
def star(radius):
    size = 2*radius+4
    layer = pg.Surface((4*size, 4*size), pg.SRCALPHA)
    tips = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    controls = [(0.16, -0.16), (0.16, 0.16), (-0.16, 0.16), (-0.16, -0.16)]

    #按四条二次曲线采样后缩小抗锯齿
    points = []
    for index, start in enumerate(tips):
        end = tips[(index+1)%4]
        for step in range(24):
            t = step/24
            u = 1-t
            points.append(tuple(
                round(2*size+4*radius*(u*u*a+2*u*t*b+t*t*c))
                for a, b, c in zip(start, controls[index], end)
            ))
    pg.draw.polygon(layer, GOLD, points)
    return pg.transform.smoothscale(layer, (size, size))

#====================主菜单====================

class MainMenu(Scene):
    #初始化滚筒和星尘参数
    def __init__(self, app):
        super().__init__(app)
        self.time = self.position = 0.0
        self.target = 0
        self.size = None
        self.stars = [
            (random.random(), random.random(), random.uniform(0.012, 0.038),
             random.uniform(0.6, 1.5), random.uniform(0, math.tau), random.uniform(0.8, 2.2))
            for _ in range(45)
        ]

    #首次播放入场动画，返回时保留菜单位置
    def on_enter(self):
        self.display.adaptive = True
        self.down = None
        self.position = float(self.target)
        if self.size is not None:
            self.time = max(self.time, INTRO)
        if self.size != self.display.window.get_size():
            self.resize()

    #将设计尺寸转换为窗口像素
    def pixels(self, value):
        return max(1, round(value*self.scale))

    #计算各图层独立的三次缓出进度
    def progress(self, delay, duration):
        t = max(0, min(1, (self.time-delay)/duration))
        return 1-(1-t)**3

    #窗口变化时重建各层并清空投影缓存
    def resize(self):
        self.size = width, height = self.display.window.get_size()
        self.scale = min(width/DESIGN_SIZE[0], height/DESIGN_SIZE[1])
        self.left = round(width*0.1)
        self.top = round((height-DESIGN_SIZE[1]*self.scale)/2)
        self.down = None
        self.create_background()
        self.create_title()
        self.create_menu()
        self.create_witch()
        self.create_footer()

    #====================背景与星尘====================

    #裁剪背景并叠加底部和左侧渐变
    def create_background(self):
        width, height = self.size
        source = image("intro_bg_high.png")
        crop = pg.Rect((0, 0), self.size).fit(source.get_rect())
        crop.size = max(1, round(crop.w*0.935)), max(1, round(crop.h*0.935))
        crop.midtop = source.get_width()//2, 0
        self.bg = pg.transform.scale(source.subsurface(crop), self.size)

        #先压暗底部，再叠加左侧紫色渐变
        bottom = gradient((width, max(1, round(height*0.35))), [(22, 6, 32, 0), (22, 6, 32, 217)], True)
        self.bg.blit(bottom, (0, height-bottom.get_height()))
        self.bg.blit(gradient(self.size, [
            (16, 5, 31, 247), (33, 13, 64, 222), (49, 17, 70, 89),
            (57, 21, 86, 60), (66, 25, 102, 37)
        ]), (0, 0))

    #绘制随时间上浮、摆动和闪烁的星尘
    def draw_stars(self, screen):
        width, height = self.size
        for u, v, speed, frequency, phase, radius in self.stars:
            wave = math.sin(self.time*frequency+phase)
            x = round(u*width+wave*12*self.scale)
            y = round(((v-self.time*speed+0.03)%1.06-0.03)*height)
            r = self.pixels(radius)
            alpha = round(110+65*wave)
            color = (255, 220, 157) if phase < math.pi else (215, 177, 255)
            glow = pg.Surface((8*r+1, 8*r+1), pg.SRCALPHA)
            for size, opacity in ((4*r, alpha//10), (2*r, alpha//3), (r, alpha)):
                pg.draw.circle(glow, (*color, opacity), (4*r, 4*r), size)
            screen.blit(glow, (x-4*r, y-4*r))

    #====================标题====================

    #逐字排版并裁去透明边缘
    def render_text(self, font, value, spacing, color):
        glyphs = [font.render(char, True, "white") for char in value]
        gap = round(spacing*self.scale)
        width = sum(glyph.get_width() for glyph in glyphs)+gap*(len(glyphs)-1)
        height = max(glyph.get_height() for glyph in glyphs)
        layer = pg.Surface((width, height), pg.SRCALPHA)
        x = 0
        for glyph in glyphs:
            layer.blit(glyph, (x, 0))
            x += glyph.get_width()+gap
        layer = layer.subsurface(layer.get_bounding_rect()).copy()
        layer.fill(color, special_flags = pg.BLEND_RGB_MULT)
        return layer

    #生成标题、阴影和分隔线
    def create_title(self):
        px = self.pixels
        font = get_font(px(81))
        title = self.render_text(font, TITLE, 8, WHITE)
        shadow = self.render_text(font, TITLE, 8, (50, 16, 63))
        self.title = pg.Surface((title.get_width(), title.get_height()+px(4)), pg.SRCALPHA)
        self.title.blit(shadow, (0, px(4)))
        self.title.blit(title, (0, 0))
        latin = pg.font.SysFont("georgia,timesnewroman,liberationserif", px(18), bold = True)
        self.subtitle = self.render_text(latin, ENGLISH, 6, GOLD)
        self.divider = gradient((px(424), px(1)), [(*GOLD, 220), (*GOLD, 0)])

    #中英文标题依次上移淡入，分隔线从左向右展开
    def draw_title(self, screen):
        px = self.pixels
        for layer, x, y, distance, delay, duration in (
            (self.title, self.left, 188, 24, 0, 0.85),
            (self.subtitle, self.left+px(3), 266, 14, 0.25, 0.65)
        ):
            progress = self.progress(delay, duration)
            offset = round(distance*(1-progress)*self.scale)
            layer.set_alpha(round(255*progress))
            screen.blit(layer, layer.get_rect(midleft = (x, self.top+px(y)+offset)))
        width = round(self.divider.get_width()*self.progress(0.4, 0.7))
        if width:
            screen.blit(self.divider, (self.left, self.top+px(307)), (0, 0, width, self.divider.get_height()))

    #====================菜单滚筒====================

    #生成选中栏和双倍字号的白色、金色文字
    def create_menu(self):
        px = self.pixels
        self.center = self.left+px(216), self.top+px(561)
        self.bar = gradient((px(432), px(74)), [(171, 109, 227, alpha) for alpha in (0, 85, 0)])
        font = get_font(px(64))
        self.labels = [self.render_text(font, name, 12, WHITE) for name in ITEMS]
        self.gold = [self.render_text(font, name, 12, GOLD) for name in ITEMS]
        self.cache = {}

    #分行延迟入场，并将实际位置用于点击检测
    def faces(self):
        center_x, center_y = self.center
        first = math.floor(self.position)
        for index in range(first-3, first+5):
            offset = index-self.position
            face = wheel_face(offset, center_y, self.scale)
            enter = self.progress(0.60+0.12*(index-first+3), 0.55)
            if face and enter:
                top, bottom, alpha = face
                x = center_x-round(32*(1-enter)*self.scale)
                yield index, x, top, bottom, math.cos(offset*STEP), math.sin(offset*STEP), alpha*enter

    #由屏幕纵坐标反求棱面局部高度和宽度比例
    def inverse(self, y, cosine, sine):
        v = (y-self.center[1])/(self.scale*FOCAL)
        depth = FOCAL+RADIUS*(1-cosine)
        local = (v*depth-RADIUS*sine)/(cosine-v*sine)
        return local, FOCAL/(depth+local*sine)

    #逐扫描线投影菜单文字并平滑改变选中色
    def project(self, index, top, bottom, cosine, sine):
        item = index%len(ITEMS)
        focus = max(0, 1-abs(index-self.position))
        source = self.labels[item].copy()
        if focus:
            self.gold[item].set_alpha(round(255*focus))
            source.blit(self.gold[item], (0, 0))

        #双倍采样后缩回实际显示尺寸
        width, height = source.get_size()
        rows = max(1, round(bottom)-round(top))
        layer = pg.Surface((width+4, rows*2), pg.SRCALPHA)
        for scan in range(2*rows):
            y = top+(scan+0.5)*(bottom-top)/(2*rows)
            local, scale = self.inverse(y, cosine, sine)
            row = int(height/2+2*self.scale*local)
            if 0 <= row < height:
                span = min(width+4, max(1, round(width*scale)))
                line = source.subsurface((0, row, width, 1))
                line = pg.transform.smoothscale(line, (span, 1))
                layer.blit(line, ((width+4-span)//2, scan))
        return pg.transform.smoothscale(layer, ((width+4)//2, rows))

    #绘制渐变栏、两侧刻度和可见菜单项
    def draw_menu(self, screen):
        px = self.pixels
        center_x, center_y = self.center
        self.bar.set_alpha(round(255*self.progress(0.96, 0.55)))
        screen.blit(self.bar, self.bar.get_rect(center = self.center))
        if self.time >= 0.96:
            for sign in (-1, 1):
                y = center_y+sign*px(37)
                for side in (-1, 1):
                    start = center_x+side*px(116), y
                    end = center_x+side*px(192), y
                    pg.draw.line(screen, (151, 112, 66), start, end)
                icon = star(px(8))
                screen.blit(icon, icon.get_rect(center = (center_x+sign*px(168), center_y)))

        #只缓存滚筒静止时的投影
        for index, x, top, bottom, cosine, sine, alpha in self.faces():
            key = index%len(ITEMS), index-self.position
            layer = self.cache.get(key)
            if layer is None:
                layer = self.project(index, top, bottom, cosine, sine)
                if self.position == self.target:
                    self.cache[key] = layer
            layer.set_alpha(round(255*alpha))
            screen.blit(layer, layer.get_rect(midtop = (x, round(top))))

    #====================立绘和页脚====================

    #按标题位置和右侧余量确定立绘尺寸
    def create_witch(self):
        width, height = self.size
        px = self.pixels
        source = image(ASSETS/"witch_wave.png")
        title = self.title.get_rect(midleft = (self.left, self.top+px(188)))
        top = title.top+self.title.get_bounding_rect().top
        area = pg.Rect(0, 0, max(1, round((width-title.right)*0.5)), max(1, height-px(52)-top))
        self.rect = source.get_rect().fit(area)
        self.rect.topright = width-px(84), top
        self.witch = pg.transform.smoothscale(source, self.rect.size)

        #立绘底部渐隐
        fade = min(self.rect.h, px(96))
        for row in range(fade):
            line = (0, self.rect.h-1-row, self.rect.w, 1)
            self.witch.fill((255, 255, 255, round(255*row/fade)), line, special_flags = pg.BLEND_RGBA_MULT)

    #生成左右两侧页脚文字
    def create_footer(self):
        px = self.pixels
        width = self.size[0]
        self.footer = pg.Surface((width, px(64)), pg.SRCALPHA)
        font = get_font(px(16))
        hint = "↑ ↓ / 滚轮选择    ·    Enter 确认    ·    Esc 退出"
        right = width-px(30)-sum(font.size(char)[0] for char in hint)
        for value, x, gap in ((ENGLISH, px(27), round(2*self.scale)), (hint, right, 0)):
            for char in value:
                glyph = font.render(char, True, DIM)
                self.footer.blit(glyph, glyph.get_rect(midleft = (x, px(38))))
                x += glyph.get_width()+gap

    #按原始顺序绘制各层并播放独立入场动画
    def draw(self, screen):
        screen.blit(self.bg, (0, 0))
        self.draw_stars(screen)
        self.draw_title(screen)
        self.draw_menu(screen)

        #魔女从右侧移入
        progress = self.progress(0.30, 1.10)
        if progress > 0:
            offset = round(36*(1-progress)*self.scale)
            self.witch.set_alpha(round(255*progress))
            screen.blit(self.witch, self.rect.move(offset, 0))

        #页脚最后淡入
        self.footer.set_alpha(round(255*self.progress(1.15, 0.55)))
        screen.blit(self.footer, (0, self.size[1]-self.footer.get_height()))

    #====================菜单交互====================

    #按棱面透视宽度判断命中
    def hit(self, pos):
        for index, x, top, bottom, cosine, sine, _ in self.faces():
            if top <= pos[1] < bottom:
                _, scale = self.inverse(pos[1], cosine, sine)
                if abs(pos[0]-x) <= 216*self.scale*scale:
                    return index
        return None

    #保留统一的开始游戏入口
    def activate(self):
        name = ITEMS[self.target%len(ITEMS)]
        if name == "开始游戏":
            from .ready import Ready
            self.app.change_scene(Ready(self.app, self))
        elif name == "联机大厅":
            from .online_lobby import OnlineLobby
            self.app.change_scene(OnlineLobby(self.app, self))
        elif name == "退出游戏":
            self.app.running = False
        else:
            print(name, "暂未开放")

    #处理跳过入场、滚轮、键盘和鼠标点击
    def handle_event(self, event):
        if self.size != self.display.window.get_size():
            self.resize()
        key = event.key if event.type == pg.KEYDOWN else None
        click = event.type == pg.MOUSEBUTTONDOWN and event.button == 1
        if self.time < INTRO and (click or key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE)):
            self.time = INTRO
            self.down = None
            return

        #操作菜单时结束入场动画
        if key in (pg.K_UP, pg.K_DOWN, pg.K_RIGHT) or event.type == pg.MOUSEWHEEL:
            self.time = max(self.time, INTRO)
        if key is not None or event.type in (pg.WINDOWFOCUSLOST, pg.MOUSEWHEEL):
            self.down = None
        if key == pg.K_ESCAPE:
            self.app.running = False
        elif key in (pg.K_UP, pg.K_DOWN):
            self.target += 1 if key == pg.K_DOWN else -1
        elif event.type == pg.MOUSEWHEEL:
            self.target -= event.y
        elif key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_RIGHT):
            self.activate()
        elif click:
            self.down = self.hit(event.pos)
        elif event.type == pg.MOUSEBUTTONUP and event.button == 1:
            index, self.down = self.down, None
            if index is not None and index == self.hit(event.pos):
                if index == self.target == self.position:
                    self.activate()
                else:
                    self.target = index

    #更新布局和滚筒位置
    def update(self, dt):
        if self.size != self.display.window.get_size():
            self.resize()
        self.time += dt
        self.position = wheel_step(self.position, self.target, dt)