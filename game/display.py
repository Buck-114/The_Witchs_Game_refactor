import pygame as pg
from . import config

#====================显示管理====================

class Display:
    #创建可调整大小的窗口和固定尺寸的虚拟画布
    def __init__(self):
        self.fullscreen = False
        self.adaptive = False
        self.windowed = config.WINDOW_SIZE

        #创建真实窗口
        self.window = pg.display.set_mode(
            self.windowed,
            pg.RESIZABLE
        )

        #创建虚拟画布
        self.canvas = pg.Surface(
            config.DESIGN_SIZE,
            pg.SRCALPHA
        )

    #====================窗口控制====================

    #全屏时只记录退出全屏后使用的尺寸
    def set_size(self, size):
        if not self.fullscreen:
            self.window = pg.display.set_mode(
                size,
                pg.RESIZABLE
            )

        self.windowed = size

    #进入全屏前保存实际窗口尺寸
    def toggle_fullscreen(self):
        #恢复窗口模式
        if self.fullscreen:
            self.window = pg.display.set_mode(
                self.windowed,
                pg.RESIZABLE
            )

        #进入全屏模式
        else:
            size = self.window.get_size()

            self.window = pg.display.set_mode(
                (0, 0),
                pg.FULLSCREEN
            )

            self.windowed = size

        self.fullscreen = not self.fullscreen

    #====================坐标转换====================

    #返回当前场景的绘制目标
    @property
    def target(self):
        return self.window if self.adaptive else self.canvas

    #返回画面在窗口中的实际显示区域
    @property
    def area(self):
        window = self.window.get_rect()

        if self.adaptive:
            return window

        return self.canvas.get_rect().fit(window)

    #将窗口坐标映射到场景，忽略画面外的留边
    def to_ui(self, pos):
        area = self.area

        if not area.collidepoint(pos):
            return None

        #先减去留边，再按实际绘制目标缩放
        width, height = self.target.get_size()

        x = (pos[0]-area.x)*width//area.width
        y = (pos[1]-area.y)*height//area.height

        return x, y

    #====================画面提交====================

    #清空上一帧并返回绘制目标
    def begin(self):
        self.window.fill(config.BACKGROUND)

        if not self.adaptive:
            self.canvas.fill((0, 0, 0, 0))

        return self.target

    #将虚拟画布等比缩放到窗口并提交画面
    def present(self):
        if not self.adaptive:
            area = self.area

            #窗口具有有效显示区域时才进行缩放
            if area.width and area.height:
                frame = self.canvas

                if area.size != frame.get_size():
                    frame = pg.transform.smoothscale(
                        frame,
                        area.size
                    )

                self.window.blit(frame, area)

        pg.display.flip()