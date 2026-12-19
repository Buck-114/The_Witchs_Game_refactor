from typing import TYPE_CHECKING
import pygame as pg

if TYPE_CHECKING:
    from ..app import App

#====================场景基类====================

class Scene:
    typing = False

    #保存应用程序引用
    def __init__(self, app: "App"):
        self.app = app

    #取得当前显示管理器
    @property
    def display(self):
        return self.app.display

    #进入场景时初始化资源
    def on_enter(self):
        pass

    #离开场景时释放资源
    def on_exit(self):
        pass

    #处理单个输入事件
    def handle_event(self, event: pg.event.Event):
        pass

    #按经过的秒数更新场景
    def update(self, dt: float):
        pass

    #将场景绘制到指定画面
    def draw(self, screen: pg.Surface):
        raise NotImplementedError