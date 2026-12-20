import pygame as pg
from game.config import DESIGN_SIZE, GOLD
from game.scenes.table import text, star
from game.widgets.transition import Velvet
from ..rng import RNG
from ..setup import Setup
from .pair import DIFFICULTIES
from .tarot_player import PlayerTable
from .tarot_witch import WitchTable

#====================双人配对====================

class DuelSetup(Setup):
    #区分离线与联机名称
    @property
    def title(self):
        return (
            "双人对战"
            if self.online
            else "塔罗配对 · 双人"
        )

    #分别生成联机规则和离线人机设置
    def options(self):
        self.add(
            "pairing",
            "配对方式",
            ("single", "full"),
            "single",
            ("单次配对", "完全配对"),
            cycle = True
        )

        self.add(
            "n",
            "卡牌对数",
            (2, 3, 4, 5, 6, 7, 8, 9, 12, 15, 18, 20, 22),
            12,
            unit = " 对"
        )

        self.add(
            "obs_time",
            "观察时间",
            (0.1, 0.3, 0.5, 1, 2, 3, 5, 10),
            2,
            unit = " 秒"
        )

        #联机不显示人机难度
        if self.online:
            self.add(
                "strict",
                "观察模式",
                (False, True),
                False,
                ("标准", "严格"),
                cycle = True
            )

            self.add(
                "reaction",
                "反应时间",
                (2, 4, 6, 10, 20, 40, 60),
                6,
                unit = " 秒"
            )

        else:
            self.add(
                "deck",
                "牌面样式",
                (0, 1),
                0,
                ("简化牌组", "塔罗牌组"),
                cycle = True
            )

            self.add(
                "reaction",
                "反应时间",
                (1, 2, 3, 5, 10, 20, 30),
                3,
                unit = " 秒"
            )

            self.add(
                "player_bot",
                "对手玩家难度",
                range(5),
                2,
                DIFFICULTIES
            )

            self.add(
                "witch_bot",
                "对手魔女难度",
                range(5),
                2,
                DIFFICULTIES
            )

        self.add(
            "assist",
            "辅助记忆",
            (False, True),
            False,
            ("关闭", "开启"),
            cycle = True
        )

    #离线对战由真人先担任玩家
    def create(self, app, previous, config):
        if self.online:
            return None

        return DuelPlayerTable(app, previous, config)

#====================双人对战公共界面====================

class DuelTable:
    duel = True
    selected = False

    #双人局为另一方的选择保留一个节点
    def think_time(self, action):
        if self.human_witch:
            if (
                action == "swap"
                or (
                    action == "flip"
                    and not self.selected
                )
            ):
                self.turn = self.game.round
                return 0.65

        elif action == "flip":
            return 0.65

        return 0

    #只有唯一来源时仍显示魔女节点，不增加输入请求
    def advance(self):
        if (
            self.state == "delay"
            and self.human_witch
            and self.pending[0] == "flip"
        ):
            self.phase("think")

        elif self.state == "think":
            self.present(*self.pending)

        else:
            super().advance()

    #手动换牌后直接揭示
    def reply(self, answer = None):
        self.selected = self.state == "swap"
        super().reply(answer)

    #保留整场设置，按本局身份选择对手难度和独立牌序
    def __init__(
        self,
        app,
        previous,
        config,
        player_turns = None
    ):
        root = RNG(config.get("seed"))

        self.settings = dict(
            config,
            seed = root.seed
        )

        self.player_turns = player_turns

        opponent = (
            "player_bot"
            if self.human_witch
            else "witch_bot"
        )

        seed = root.fork(opponent).seed

        options = dict(
            config,
            difficulty = config[opponent],
            seed = seed
        )

        super().__init__(app, previous, options)

    #切换身份时使用原有幕布，闭幕后才显示下一局的牌桌
    def switch(self, scene):
        before = self.display.canvas.copy()

        self.draw(before)
        self.app.change_scene(scene)

        after = self.display.canvas.copy()
        scene.draw(after)

        self.app.fx = Velvet(before, after)

    #重开整场对战并保留当前辅助记忆开关
    def action(self, index):
        if index != 1:
            super().action(index)
            return

        settings = dict(
            self.settings,
            assist = self.assist,
            seed = None
        )

        scene = DuelPlayerTable(
            self.app,
            self.previous,
            settings
        )

        if self.human_witch:
            self.switch(scene)
        else:
            self.app.change_scene(scene)

    #局内沿用配对信息栏，局间和终局显示双人对战结果
    def draw_status(self, screen):
        if self.state != "over" or self.error:
            super().draw_status(screen)
            return

        #遮住牌桌，保留底部操作栏
        shade = pg.Surface(
            DESIGN_SIZE,
            pg.SRCALPHA
        )

        shade.fill((12, 4, 24, 205))
        screen.blit(shade, (0, 0))

        text(
            screen,
            "塔罗配对 · 双人",
            720,
            247,
            26,
            GOLD
        )

        for x in (530, 910):
            star(screen, x, 247, 8)

        self.draw_result(screen)

#====================第一局·真人玩家====================

class DuelPlayerTable(DuelTable, PlayerTable):
    title = "双人 · 第一局 · 玩家"

    #首局正常结束后自动换位，异常时留在原牌桌
    def update(self, dt):
        super().update(dt)

        if (
            self.state == "over"
            and not self.error
            and self.app.scene is self
        ):
            settings = dict(
                self.settings,
                assist = self.assist
            )

            scene = DuelWitchTable(
                self.app,
                self.previous,
                settings,
                self.turn
            )

            self.switch(scene)

    #闭幕前展示真人配对成绩和下一局身份
    def draw_result(self, screen):
        text(
            screen,
            f"你用了 {self.turn} 回合",
            720,
            360,
            50,
            GOLD
        )

        text(
            screen,
            "下一局，你将担任魔女",
            720,
            455,
            29
        )

        text(
            screen,
            "让对手花费更多回合即可获胜",
            720,
            521,
            21
        )

#====================第二局·真人魔女====================

class DuelWitchTable(DuelTable, WitchTable):
    title = "双人 · 第二局 · 魔女"

    #塔罗牌面从0开始编号，两局使用相同的牌值标记
    def hints(self, position):
        hints = super().hints(position)

        if self.config.get("deck"):
            hints["mark"] = str(
                self.board.val[position]-1
            )

        return hints

    #比较双方各自担任玩家时的回合数
    def draw_result(self, screen):
        if self.player_turns < self.turn:
            result = "你获胜了"

        elif self.player_turns > self.turn:
            result = "对手获胜"

        else:
            result = "平局"

        text(
            screen,
            result,
            720,
            350,
            54,
            GOLD
        )

        text(
            screen,
            f"你    {self.player_turns} 回合"
            f"        对手    {self.turn} 回合",
            720,
            452,
            29
        )

        text(
            screen,
            "回车再战一场    ·    Esc 返回准备",
            720,
            534,
            21
        )