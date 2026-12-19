import os

#====================输入法配置====================

os.environ.setdefault("SDL_IME_SHOW_UI", "1")

import pygame as pg
from . import config, resources
from .display import Display
from .scenes.base import Scene
from .scenes.main_menu import MainMenu
from .scenes.online_lobby import OnlineLobby
from .scenes.ready import Ready
from .scenes.table import Table
from .widgets.transition import Bats, Shift, Velvet

#====================应用程序====================

class App:
    #初始化窗口、时钟和主菜单
    def __init__(self):
        pg.init()
        self.display = Display()
        pg.display.set_caption(config.TITLE)
        pg.display.set_icon(resources.image("icon.png"))

        #初始化运行状态
        self.clock = pg.time.Clock()
        self.running = True
        self.scene: Scene | None = None
        self.fx = None
        self.change_scene(MainMenu(self))

    #====================场景管理====================

    #按窗口尺寸生成快照，保留虚拟画布的黑边
    def snapshot(self):
        surface = pg.Surface(
            self.display.target.get_size(),
            pg.SRCALPHA
        )
        self.scene.draw(surface)

        if self.display.adaptive:
            return surface.convert()

        #将虚拟画布缩放到窗口显示区域
        window = pg.Surface(self.display.window.get_size())
        window.fill(config.BACKGROUND)
        area = self.display.area
        window.blit(pg.transform.smoothscale(surface, area.size), area)
        return window

    #保存旧场景画面，切换场景并创建转场
    def change_scene(self, scene: Scene):
        old = self.scene
        pair = {type(old), type(scene)}
        bats = MainMenu in pair and bool(pair & {Ready, OnlineLobby})
        velvet = isinstance(old, Ready) and isinstance(scene, Table)

        #退出前保存转场需要的画面
        self.fx = None

        if bats:
            before = self.snapshot()
        elif velvet:
            before = self.display.canvas.copy()
            old.draw(before)
        elif pair == {OnlineLobby, Ready}:
            previous = Shift.capture(old)

        #切换场景
        if old is not None:
            old.on_exit()

        self.scene = scene
        scene.on_enter()

        #进入后捕获新画面
        self.elapsed = 0.0
        self.fx_size = self.display.window.get_size()

        if bats:
            self.fx = Bats(
                before,
                self.snapshot(),
                isinstance(scene, MainMenu)
            )

        elif velvet:
            after = self.display.canvas.copy()
            scene.draw(after)
            self.fx = Velvet(before, after)

        elif pair == {OnlineLobby, Ready}:
            self.fx = Shift(
                previous,
                Shift.capture(scene),
                isinstance(scene, OnlineLobby)
            )

    #====================事件处理====================

    #优先处理退出和全局快捷键，再转交场景
    def handle_event(self, event: pg.event.Event):
        #关闭窗口
        if event.type == pg.QUIT:
            self.running = False
            return

        #转场期间锁定场景输入
        if self.fx is not None:
            return

        #处理全屏及分辨率切换
        if event.type == pg.KEYDOWN:
            try:
                if event.key == pg.K_RETURN and event.mod&pg.KMOD_ALT:
                    self.display.toggle_fullscreen()
                    return

                if pg.K_1 <= event.key <= pg.K_5 and not self.scene.typing:
                    self.display.set_size(
                        config.WINDOW_SIZES[event.key-pg.K_1]
                    )
                    return

            except pg.error as error:
                print("显示模式切换失败", error)
                return

        #交给当前场景
        self.scene.handle_event(event)

    #====================更新与绘制====================

    #转场期间暂停场景，窗口尺寸变化时提前结束转场
    def update(self, dt: float):
        if self.fx is not None:
            self.elapsed += dt

            if (
                self.elapsed < self.fx.duration
                and self.display.window.get_size() == self.fx_size
            ):
                return

            self.fx = None

        #更新当前场景
        self.scene.update(dt)

    #夜蝠使用窗口快照，其他画面交由显示管理器呈现
    def draw(self):
        #自适应窗口转场
        if isinstance(self.fx, Bats):
            self.fx.draw(self.display.window, self.elapsed)
            pg.display.flip()
            return

        #绘制虚拟画布或自适应场景
        screen = self.display.begin()

        if self.fx is None:
            self.scene.draw(screen)
        else:
            self.fx.draw(screen, self.elapsed)

        self.display.present()

    #====================主循环====================

    #依次处理输入、更新和绘制，退出时清理资源
    def run(self):
        try:
            while self.running:
                #计算当前帧时间
                dt = min(self.clock.tick(config.FPS)/1000, 0.1)

                #处理事件
                for event in pg.event.get():
                    self.handle_event(event)

                    if not self.running:
                        return

                #推进一帧
                self.update(dt)
                self.draw()

        finally:
            try:
                self.scene.on_exit()
            finally:
                pg.quit()