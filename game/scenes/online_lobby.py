from collections import deque
import pygame as pg
from .base import Scene
from .ready_options import ONLINE_MODES, SETUPS
from ..config import DESIGN_SIZE, GOLD
from ..fonts import get_font, get_roman_font
from ..resources import scaled_image
from ..widgets.scene_ui import WHITE, heading, divider

#====================大厅配置====================

MUTED = (210, 186, 222)

CHAT_LIMIT = 160
CHAT_HISTORY = 200
CHAT_VISIBLE = 4

ENTER = (pg.K_RETURN, pg.K_KP_ENTER)

#====================基础绘制====================

#绘制带指定对齐方式的文字
def text(
    screen,
    value,
    size,
    x,
    y,
    color = WHITE,
    anchor = "midleft"
):
    label = get_font(size).render(
        value,
        True,
        color
    )

    screen.blit(
        label,
        label.get_rect(**{anchor: (x, y)})
    )

#绘制分区标题和装饰线
def section(screen, title, y):
    points = [
        (100, y),
        (107, y-8),
        (114, y),
        (107, y+8)
    ]

    pg.draw.polygon(screen, GOLD, points)

    text(
        screen,
        title,
        21,
        130,
        y,
        GOLD
    )

    pg.draw.line(
        screen,
        (157, 103, 98),
        (235, y),
        (580, y)
    )

#====================联机大厅====================

class OnlineLobby(Scene):
    #创建大厅与准备页共用的聊天状态
    def __init__(
        self,
        app,
        previous,
        on_mode = None,
        on_send = None
    ):
        super().__init__(app)

        #场景和回调接口
        self.previous = previous
        self.on_mode = on_mode
        self.on_send = on_send
        self.selected = 0

        #读取各玩法提供的联机名称
        self.modes = [
            (key, SETUPS[mode](True).title)
            for key, mode in ONLINE_MODES.items()
        ]

        #玩法按钮
        self.buttons = [
            pg.Rect(100, 222+91*i, 480, 78)
            for i in range(len(self.modes))
        ]

        #聊天区域
        self.history = pg.Rect(100, 555, 480, 154)
        self.field = pg.Rect(100, 709, 390, 56)
        self.send = pg.Rect(490, 709, 90, 56)
        self.back = pg.Rect(100, 785, 150, 50)

        #输入状态
        self.typing = False
        self.draft = ""
        self.composing = ""
        self.scroll = 0
        self.lines = deque(maxlen = CHAT_HISTORY)
        self.ime_rect = None

        self.build_background()

        #本地预览提示
        if self.on_send is None:
            self.receive(
                "系统",
                "当前为本地预览，消息仅自己可见。"
            )

    #====================背景初始化====================

    #在背景副本上添加遮罩，避免修改缓存
    def build_background(self):
        self.bg = scaled_image(
            "online_bg.png",
            DESIGN_SIZE
        ).copy()

        #左侧渐变遮罩
        shade = pg.Surface(
            (800, DESIGN_SIZE[1]),
            pg.SRCALPHA
        )

        for x in range(800):
            color = (
                13,
                3,
                25,
                min(130, (800-x)//2)
            )

            pg.draw.line(
                shade,
                color,
                (x, 0),
                (x, DESIGN_SIZE[1]-1)
            )

        self.bg.blit(shade, (0, 0))

        #生成聊天区边缘渐隐
        mask = pg.Surface(
            (64, 32),
            pg.SRCALPHA
        )

        for x in range(64):
            for y in range(32):
                opacity = min(
                    1,
                    x/10,
                    (63-x)/10,
                    y/6,
                    (31-y)/6
                )

                mask.set_at(
                    (x, y),
                    (17, 4, 32, round(158*opacity))
                )

        self.chat_shade = pg.transform.smoothscale(
            mask,
            (580, 260)
        )

    #====================场景管理====================

    #使用固定设计画布
    def on_enter(self):
        self.display.adaptive = False
        self.focus(False)

    #退出大厅时释放输入法
    def on_exit(self):
        self.focus(False)

    #====================输入法====================

    #切换焦点时保留草稿并清除未确认的组合文本
    def focus(self, active):
        if active == self.typing:
            return

        self.typing = active
        self.composing = ""
        self.ime_rect = None

        #开启文本输入
        if active:
            pg.key.start_text_input()
            self.reset_cursor()
            self.place_ime()

        #关闭文本输入
        else:
            pg.key.stop_text_input()

    #重置光标闪烁计时
    def reset_cursor(self):
        self.cursor_time = pg.time.get_ticks()

    #输入过长时向左滚动以显示末尾
    def input_layout(self):
        font = get_font(18)

        width = (
            font.size(self.draft)[0]
            +font.size(self.composing)[0]
        )

        x = self.field.left+18-max(
            0,
            width-self.field.w+38
        )

        return x, x+width

    #将光标从虚拟画布转换到实际窗口
    def place_ime(self):
        area = self.display.area
        _, cursor = self.input_layout()

        x = area.x+round(
            cursor*area.w/DESIGN_SIZE[0]
        )

        y = area.y+round(
            (self.field.top-10)*area.h/DESIGN_SIZE[1]
        )

        rect = pg.Rect(x, y, 2, 1)

        #位置发生变化时更新输入法候选框
        if rect != self.ime_rect:
            pg.key.set_text_input_rect(rect)
            self.ime_rect = rect

    #====================聊天记录====================

    #按实际字宽换行，最多保存两百行
    def receive(self, nick, message):
        content = f"{nick}　{message}".replace("\x00", "")[:256]

        font = get_font(18)
        line = ""

        #逐字检查显示宽度
        for char in content:
            if (
                char == "\n"
                or font.size(line+char)[0] > self.history.w-38
            ):
                self.lines.append(line)
                line = ""

            if char != "\n":
                line += char

        #保存最后一行
        if line:
            self.lines.append(line)

        self.scroll = 0

    #提交已确认的文字，没有发送回调时只在本地显示
    def submit(self):
        message = self.draft.strip()

        if not message or self.composing:
            return

        #交给对应的消息处理接口
        if self.on_send is None:
            self.receive("我", message)
        else:
            self.on_send(message)

        self.draft = ""
        self.reset_cursor()

    #限制历史记录滚动范围
    def scroll_chat(self, delta):
        maximum = max(
            0,
            len(self.lines)-CHAT_VISIBLE
        )

        self.scroll = max(
            0,
            min(maximum, self.scroll+delta)
        )

    #====================大厅交互====================

    #向外部传递大厅标识或进入联机准备页
    def choose(self, index):
        self.selected = index
        key, _ = self.modes[index]

        #外部玩法回调
        if self.on_mode is not None:
            self.on_mode(key)
            return

        #进入对应的联机准备场景
        from .ready import Ready

        self.app.change_scene(
            Ready(
                self.app,
                self,
                group = "online",
                mode = ONLINE_MODES[key]
            )
        )

    #====================事件处理====================

    #区分输入法预编辑与正式提交的文字
    def handle_event(self, event):
        #窗口失去焦点
        if event.type == pg.WINDOWFOCUSLOST:
            self.focus(False)

        #输入法组合文本
        elif self.typing and event.type == pg.TEXTEDITING:
            self.composing = event.text
            self.reset_cursor()

        #正式输入的文本
        elif self.typing and event.type == pg.TEXTINPUT:
            self.draft = (self.draft+event.text)[:CHAT_LIMIT]
            self.composing = ""
            self.reset_cursor()

        #键盘操作
        elif event.type == pg.KEYDOWN:
            self.handle_key(event)

        #聊天记录滚动
        elif event.type == pg.MOUSEWHEEL:
            pos = self.display.to_ui(
                pg.mouse.get_pos()
            )

            if pos and self.history.collidepoint(pos):
                self.scroll_chat(event.y)

        #鼠标点击
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            self.handle_click(event.pos)

    #====================键盘操作====================

    #输入时优先处理聊天，退出输入后恢复大厅选择
    def handle_key(self, event):
        key = event.key

        #关闭输入框或返回首页
        if key == pg.K_ESCAPE:
            if self.typing:
                self.focus(False)
            else:
                self.app.change_scene(self.previous)

        #聊天操作
        elif self.typing:
            if self.composing:
                return

            if key == pg.K_BACKSPACE:
                self.draft = self.draft[:-1]
                self.reset_cursor()

            elif key in ENTER:
                self.submit()

            elif key == pg.K_TAB:
                self.focus(False)

        #切换玩法选择
        elif key in (pg.K_UP, pg.K_DOWN):
            step = 1 if key == pg.K_DOWN else -1
            self.selected = (self.selected+step)%len(self.modes)

        #进入准备页
        elif key in ENTER:
            self.choose(self.selected)

        #打开聊天输入
        elif key == pg.K_TAB:
            self.focus(True)

    #====================鼠标操作====================

    #处理发送、返回和玩法按钮
    def handle_click(self, position):
        pos = self.display.to_ui(position)

        if pos is None:
            return

        #发送聊天消息
        if self.send.collidepoint(pos):
            self.submit()
            self.focus(True)
            return

        #调整输入焦点
        self.focus(
            self.field.collidepoint(pos)
        )

        #返回首页
        if self.back.collidepoint(pos):
            self.app.change_scene(self.previous)
            return

        #选择玩法
        for index, rect in enumerate(self.buttons):
            if rect.collidepoint(pos):
                self.choose(index)
                return

    #====================聊天绘制====================

    #大厅和准备页共用同一段聊天记录
    def draw_history(self, screen, title = "大厅聊天"):
        section(screen, title, 525)

        screen.blit(
            self.chat_shade,
            (50, 530)
        )

        #计算当前可见的聊天记录
        end = len(self.lines)-self.scroll
        start = max(0, end-CHAT_VISIBLE)

        for index, line in enumerate(list(self.lines)[start:end]):
            text(
                screen,
                line,
                18,
                118,
                579+index*34,
                MUTED
            )

        #历史消息滚动提示
        if self.scroll:
            text(
                screen,
                f"上翻 {self.scroll} 行",
                15,
                580,
                525,
                GOLD,
                "midright"
            )

    #绘制输入框、组合文字、光标和发送按钮
    def draw_input(self, screen, mouse):
        #输入框分隔线
        line = divider(480).copy()
        line.set_alpha(220 if self.typing else 95)

        screen.blit(
            line,
            self.field.topleft
        )

        #发送按钮
        color = (
            WHITE
            if self.send.collidepoint(mouse) else GOLD
        )

        text(
            screen,
            "发送",
            19,
            *self.send.center,
            color,
            "center"
        )

        #裁剪超出输入框的文字
        x, cursor = self.input_layout()
        y = self.field.centery
        clip = screen.get_clip()

        screen.set_clip(
            self.field.inflate(-28, -8)
        )

        #正式输入内容
        if self.draft:
            text(
                screen,
                self.draft,
                18,
                x,
                y
            )

        #输入法组合文字
        if self.composing:
            start = x+get_font(18).size(self.draft)[0]

            text(
                screen,
                self.composing,
                18,
                start,
                y,
                GOLD
            )

            pg.draw.line(
                screen,
                GOLD,
                (start, y+14),
                (cursor, y+14)
            )

        #空白输入提示
        if not self.typing and not self.draft:
            text(
                screen,
                "输入消息…",
                18,
                x,
                y,
                MUTED
            )

        #更新光标和输入法候选框
        if self.typing:
            elapsed = pg.time.get_ticks()-self.cursor_time

            if (
                self.composing
                or elapsed < 1000
                or (elapsed-1000)%1600 < 1000
            ):
                pg.draw.line(
                    screen,
                    GOLD,
                    (cursor+2, y-11),
                    (cursor+2, y+11),
                    2
                )

            self.place_ime()

        screen.set_clip(clip)

    #====================大厅绘制====================

    #绘制玩法面板和选择状态
    def draw_modes(self, screen, mouse):
        section(screen, "游戏模式", 191)

        for index, rect in enumerate(self.buttons):
            selected = index == self.selected
            active = selected or rect.collidepoint(mouse)

            #玩法面板底色
            panel = pg.Surface(
                rect.size,
                pg.SRCALPHA
            )

            panel.fill(
                (85, 38, 86, 225)
                if active else (29, 12, 45, 220)
            )

            screen.blit(panel, rect)

            #面板边框
            pg.draw.rect(
                screen,
                GOLD if active else (118, 78, 109),
                rect,
                1
            )

            if active:
                pg.draw.rect(
                    screen,
                    (168, 109, 99),
                    rect.inflate(-8, -8),
                    1
                )

            #等宽罗马数字
            number = get_roman_font(22).render(
                chr(0x2160+index),
                True,
                GOLD
            )

            screen.blit(
                number,
                number.get_rect(
                    center = (145, rect.centery)
                )
            )

            #玩法名称
            text(
                screen,
                self.modes[index][1],
                26,
                190,
                rect.centery
            )

            #选择状态
            state = "已选择" if selected else "选择"

            text(
                screen,
                state,
                17,
                550,
                rect.centery,
                GOLD if selected else MUTED,
                "midright"
            )

    #绘制背景和前景
    def draw(self, screen):
        screen.blit(self.bg, (0, 0))
        self.draw_ui(screen)

    #提供错层转场所需的独立前景
    def draw_ui(self, screen):
        mouse = self.display.to_ui(
            pg.mouse.get_pos()
        ) or (-1, -1)

        #标题与玩法
        screen.blit(
            heading("联机大厅", "ONLINE LOBBY"),
            (100, 28)
        )

        self.draw_modes(screen, mouse)

        #聊天区域
        self.draw_history(screen)
        self.draw_input(screen, mouse)

        #返回按钮
        color = (
            WHITE
            if self.back.collidepoint(mouse) else GOLD
        )

        text(
            screen,
            "‹  返回主菜单",
            19,
            100,
            810,
            color
        )

        #底部操作提示
        hint = (
            "Enter 发送   Esc 退出输入"
            if self.typing else
            "Tab 聊天   Esc 返回"
        )

        text(
            screen,
            hint,
            16,
            580,
            810,
            MUTED,
            "midright"
        )