import pygame as pg
from .base import Scene
from .ready_options import GROUPS, SETUPS
from ..config import DESIGN_SIZE, GOLD
from ..resources import FONTS, image
from ..widgets.scene_ui import Roller, heading, action_button, draw_dust

#====================准备场景====================

class Ready(Scene):
    #保存入口和回调，创建公共界面
    def __init__(
        self,
        app,
        previous,
        group = "local",
        mode = None,
        on_start = None,
        on_ready = None
    ):
        super().__init__(app)

        #场景引用
        self.previous = previous
        self.online = group == "online"
        self.chat = previous if self.online else None

        #外部接口
        self.on_start = on_start
        self.on_ready = on_ready

        #玩法及资源缓存
        self.modes = GROUPS[group]
        self.settings = {}
        self.fonts = {}

        #动画状态
        self.moon = 0.0
        self.clock = 0.0

        #背景及左侧遮罩
        self.bg = pg.transform.smoothscale(
            image("ready_bg.png"),
            DESIGN_SIZE
        )

        shade = pg.Surface((800, 900), pg.SRCALPHA)

        for x in range(800):
            pg.draw.line(
                shade,
                (13, 3, 25, min(145, (800-x)//2)),
                (x, 0),
                (x, 899)
            )

        self.bg.blit(shade, (0, 0))

        #交互区域
        self.roller = Roller(self.online)
        self.title = pg.Rect(100, 140, 480, 64)
        self.back = pg.Rect(100, 777, 145, 56)
        self.confirm = pg.Rect(290, 774, 290, 60)

        #初始玩法
        self.load_mode(mode or self.modes[0])

    #====================场景管理====================

    #判断聊天框是否正在输入
    @property
    def typing(self):
        return self.online and self.chat.typing

    #进入准备页
    def on_enter(self):
        self.display.adaptive = False

        if self.online:
            self.chat.focus(False)

    #释放长按和聊天焦点
    def on_exit(self):
        self.hold = None

        if self.online:
            self.chat.focus(False)

    #====================玩法管理====================

    #按玩法保存独立的配置对象
    def load_mode(self, mode):
        if mode not in self.modes:
            raise ValueError(mode)

        #首次进入时创建对应配置
        if mode not in self.settings:
            self.settings[mode] = SETUPS[mode](self.online)

        #绑定当前玩法
        self.mode = mode
        self.setup = self.settings[mode]
        self.ready = False
        self.hold = None
        self.message = ""

        self.select(0, True)

    #本地循环切换，联机由大厅指定
    def change_mode(self, delta):
        if not self.online:
            index = self.modes.index(self.mode)

            self.load_mode(
                self.modes[(index+delta)%len(self.modes)]
            )

    #同步选中行与滚筒位置
    def select(self, index, snap = False):
        count = len(self.setup.rows)
        self.selected = index%count

        self.roller.follow(
            count,
            self.selected,
            snap
        )

    #交由当前玩法调整选项
    def adjust(self, delta):
        self.setup.adjust(self.selected, delta)

        self.select(
            min(self.selected, len(self.setup.rows)-1)
        )

    #====================对局入口====================

    #确认联机准备或创建本地场景
    def confirm_action(self):
        self.hold = None
        config = self.setup.export()

        #联机准备
        if self.online:
            self.ready = not self.ready

            if self.on_ready:
                self.on_ready(
                    self.mode,
                    config,
                    self.ready
                )
            else:
                self.chat.receive(
                    "系统",
                    "已准备" if self.ready else "已取消准备"
                )

            return

        #外部开局回调
        if self.on_start:
            self.on_start(self.mode, config)
            return

        #本地场景由玩法提供
        scene = self.setup.create(
            self.app,
            self,
            config
        )

        if scene is None:
            self.message = "该玩法暂未开放"
        else:
            self.app.change_scene(scene)

    #退出前取消联机准备
    def go_back(self):
        if self.ready:
            self.confirm_action()

        self.app.change_scene(self.previous)

    #====================事件处理====================

    #分发聊天、键盘和鼠标事件
    def handle_event(self, event):
        #取消长按
        if event.type in (
            pg.MOUSEBUTTONUP,
            pg.WINDOWFOCUSLOST,
            pg.KEYDOWN,
            pg.MOUSEWHEEL
        ):
            self.hold = None

        #窗口失去焦点
        if event.type == pg.WINDOWFOCUSLOST:
            if self.online:
                self.chat.focus(False)

        #聊天输入
        elif self.online and event.type in (
            pg.TEXTINPUT,
            pg.TEXTEDITING
        ):
            self.chat.handle_event(event)

        #键盘操作
        elif event.type == pg.KEYDOWN:
            self.handle_key(event)

        #鼠标点击
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            self.click(self.display.to_ui(event.pos))

        #鼠标滚轮
        elif event.type == pg.MOUSEWHEEL:
            pos = self.display.to_ui(pg.mouse.get_pos())

            if pos is None:
                return

            if self.online and self.chat.history.collidepoint(pos):
                self.chat.scroll_chat(event.y)

            elif not self.ready and not self.typing:
                if self.title.collidepoint(pos):
                    self.change_mode(-event.y)

                elif self.roller.area.collidepoint(pos):
                    self.select(self.selected-event.y)

    #====================键盘操作====================

    #处理快捷键和当前玩法重置
    def handle_key(self, event):
        key = event.key

        #聊天输入
        if self.typing:
            self.chat.handle_key(event)

        #返回
        elif key == pg.K_ESCAPE:
            self.go_back()

        #确认
        elif key in (pg.K_RETURN, pg.K_KP_ENTER):
            self.confirm_action()

        #进入聊天
        elif self.online and key == pg.K_TAB:
            self.chat.focus(True)

        #锁定已经准备的配置
        elif self.ready:
            return

        #切换玩法
        elif key in (pg.K_q, pg.K_e):
            self.change_mode(1 if key == pg.K_e else -1)

        #恢复当前玩法默认配置
        elif key == pg.K_r:
            del self.settings[self.mode]
            self.load_mode(self.mode)

        #选择配置项
        elif key in (pg.K_UP, pg.K_DOWN):
            self.select(
                self.selected+(1 if key == pg.K_DOWN else -1)
            )

        #快速定位
        elif key in (pg.K_HOME, pg.K_END):
            self.select(0 if key == pg.K_HOME else -1)

        #调整配置值
        elif key in (pg.K_LEFT, pg.K_RIGHT):
            self.adjust(1 if key == pg.K_RIGHT else -1)

    #====================鼠标操作====================

    #处理聊天、按钮和选项箭头
    def click(self, pos):
        if pos is None:
            return

        #联机聊天
        if self.online:
            if self.chat.send.collidepoint(pos):
                self.chat.submit()
                self.chat.focus(True)
                return

            self.chat.focus(
                self.chat.field.collidepoint(pos)
            )

        #底部按钮
        if self.back.collidepoint(pos):
            self.go_back()

        elif self.confirm.collidepoint(pos):
            self.confirm_action()

        elif self.ready:
            return

        #玩法切换
        elif self.title.collidepoint(pos):
            self.change_mode(-1 if pos[0] < 340 else 1)

        #配置选择及调整
        else:
            index = self.roller.hit(
                len(self.setup.rows),
                pos
            )

            if index is None:
                return

            self.select(index)

            if 302 <= pos[0] <= 348 or 528 <= pos[0] <= 574:
                self.hold = 1 if pos[0] > 500 else -1
                self.adjust(self.hold)
                self.wait = 0.45

    #====================场景更新====================

    #更新月相、滚筒和长按重复
    def update(self, dt):
        self.clock += dt

        #月相动画
        self.moon = max(
            0,
            min(0.35, self.moon+(dt if self.ready else -dt))
        )

        #滚筒动画
        if self.hold is None:
            self.roller.update(dt)

        #长按重复调整
        else:
            self.wait -= dt

            if self.wait <= 0:
                self.adjust(self.hold)
                self.wait = 0.1

    #====================基础绘制====================

    #缓存字体并居中绘制文字
    def text(self, screen, value, size, x, y, color = GOLD):
        if size not in self.fonts:
            self.fonts[size] = pg.font.Font(
                str(FONTS/"SourceHanSerifSC-Bold.otf"),
                size
            )

        label = self.fonts[size].render(value, True, color)
        screen.blit(label, label.get_rect(center = (x, y)))

    #绘制完整准备页
    def draw(self, screen):
        screen.blit(self.bg, (0, 0))
        self.draw_ui(screen)

    #====================界面绘制====================

    #绘制可单独截取的转场图层
    def draw_ui(self, screen):
        rows = self.setup.rows
        mouse = self.display.to_ui(pg.mouse.get_pos()) or (-1, -1)

        #标题
        screen.blit(
            heading("对局准备", "GAME SETUP"),
            (100, 18)
        )

        self.text(
            screen,
            self.setup.title,
            32,
            340,
            172
        )

        #玩法切换箭头
        if not self.online:
            self.text(screen, "◀", 18, 130, 172)
            self.text(screen, "▶", 18, 550, 172)

        #配置序号
        self.text(
            screen,
            f"游戏配置    {self.selected+1:02d} / {len(rows):02d}",
            18,
            340,
            226
        )

        #滚筒区域
        area = self.roller.area
        clip = screen.get_clip()
        screen.set_clip(area)

        screen.blit(
            self.roller.bar,
            self.roller.bar.get_rect(center = area.center)
        )

        #绘制当前玩法的选项
        for index, rect, alpha in self.roller.faces(len(rows)):
            key, name, choices, labels, _ = rows[index%len(rows)]
            layer = pg.Surface((480, 80), pg.SRCALPHA)

            #选项名称
            self.text(
                layer,
                name,
                19,
                102,
                40,
                (255, 242, 220)
            )

            #选项数值
            self.text(
                layer,
                labels[choices.index(self.setup.values[key])],
                19,
                338,
                40
            )

            #调整箭头
            if not self.ready:
                self.text(layer, "◀", 15, 225, 40)
                self.text(layer, "▶", 15, 451, 40)

            #滚筒投影
            layer = pg.transform.smoothscale(layer, rect.size)
            layer.set_alpha(round(255*alpha))
            screen.blit(layer, rect)

        screen.set_clip(clip)

        #联机聊天
        if self.online:
            self.chat.draw_history(screen, "房间聊天")
            self.chat.draw_input(screen, mouse)

        #返回按钮
        self.text(
            screen,
            "返回大厅" if self.online else "返回主菜单",
            19,
            172,
            805
        )

        #确认按钮
        hover = self.confirm.collidepoint(mouse)
        title = "确认准备" if self.online else "开始游戏"

        if self.ready:
            title = "取消准备" if hover else "已准备"

        phase = round(24*self.moon/0.35)

        screen.blit(
            action_button("moon", title, hover, phase),
            self.confirm
        )

        draw_dust(
            screen,
            self.confirm,
            self.clock,
            phase
        )

        #底部操作提示
        hint = (
            "Tab 聊天    Enter 准备    Esc 返回"
            if self.online else
            "Q E 切换玩法    方向键调整    R 重置"
        )

        self.text(
            screen,
            self.message or hint,
            15,
            340,
            857
        )