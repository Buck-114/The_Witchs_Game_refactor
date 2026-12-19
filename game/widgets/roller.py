import math
import pygame as pg

#====================滚筒投影====================

HALF = 40
STEP = math.tau/24
RADIUS = HALF/math.tan(STEP/2)
FOCAL = 420

#平滑靠近目标，足够接近时吸附到整数位置
def wheel_step(position, target, dt):
    position += (target-position)*(1-math.exp(-14*dt))
    return target if abs(target-position) < 0.002 else position

#计算单行的投影边界和透明度
def wheel_face(offset, center, scale):
    cosine = math.cos(offset*STEP)
    sine = math.sin(offset*STEP)

    #排除背向观察者的棱面
    if (FOCAL+RADIUS)*cosine <= RADIUS:
        return None

    #按上下边缘各自的深度投影
    depth = FOCAL+RADIUS*(1-cosine)
    y = RADIUS*sine

    top = center+scale*FOCAL*(y-HALF*cosine)/(depth-HALF*sine)
    bottom = center+scale*FOCAL*(y+HALF*cosine)/(depth+HALF*sine)

    #边缘逐渐淡出
    alpha = max(0, 1-(abs(offset)/3.5)**2)

    if bottom-top >= 1 and alpha:
        return top, bottom, alpha

#====================选项滚筒====================

class Roller:
    #联机时为聊天区域留出空间
    def __init__(self, online):
        self.area = pg.Rect(
            100,
            250,
            480,
            240 if online else 462
        )

        self.offset = 0.0
        self.target = 0

        #生成选中行的渐变底纹
        self.bar = pg.Surface(
            (self.area.w, 2*HALF-6),
            pg.SRCALPHA
        )

        bottom = self.bar.get_height()-1

        for x in range(self.area.w):
            intensity = math.sin(math.pi*x/(self.area.w-1))
            color = (168, 98, 220, int(105*intensity))

            pg.draw.line(
                self.bar,
                color,
                (x, 0),
                (x, bottom)
            )

            for y in (0, bottom):
                self.bar.set_at(
                    (x, y),
                    (255, 209, 136, int(190*intensity))
                )

    #====================滚动控制====================

    #循环切换时沿最近方向移动
    def follow(self, count, selected, snap = False):
        if snap or count <= 1:
            self.offset = self.target = selected
            return

        #计算环形列表中的最短移动距离
        delta = (selected-self.target)%count

        if delta > count/2:
            delta -= count

        self.target += delta

    #更新滚动位置
    def update(self, dt):
        self.offset = wheel_step(
            self.offset,
            self.target,
            dt
        )

    #====================棱面计算====================

    #返回可见行的连续编号、矩形和透明度
    def faces(self, count):
        visible = min(count, 7)
        first = math.floor(self.offset-(visible-1)/2+0.5)

        for index in range(first, first+visible):
            offset = index-self.offset

            face = wheel_face(
                offset,
                self.area.centery,
                1.0
            )

            if not face:
                continue

            #生成投影区域
            top, bottom, alpha = face

            rect = pg.Rect(
                self.area.x,
                round(top),
                self.area.w,
                round(bottom)-round(top)
            )

            #短列表的边缘淡出
            if visible%2:
                alpha *= min(
                    1,
                    max(0, (visible/2-abs(offset))*2)
                )

            if alpha and rect.colliderect(self.area):
                yield index, rect, alpha

    #将投影行映射回实际配置索引
    def hit(self, count, pos):
        if self.area.collidepoint(pos):
            for index, rect, _ in self.faces(count):
                if rect.collidepoint(pos):
                    return index%count

        return None