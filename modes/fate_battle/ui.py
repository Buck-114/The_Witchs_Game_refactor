from math import ceil, sqrt
import pygame as pg
from game.scenes.interactive import InteractiveTable
from ..setup import Setup
from ..rng import RNG
from . import config as rules, effect
from .loop import FateGame
from .player import FateUIPlayer
from .panel import Board

#====================对局入口====================

class FateSetup(Setup):
    title = "命运对决"

    #声明本地对局和联机准备选项
    def options(self):
        self.add("n", "卡牌对数", (rules.PAIRS,), rules.PAIRS, unit = " 对")
        self.add("obs_time", "观察时间", (0.1, 0.3, 0.5, 1, 2, 3, 5, 10), 2, unit = " 秒")
        if not self.online:
            self.add("players", "总席位数", (2, 3, 4), 2, unit = " 人")
            for i in range(self.values["players"]-1):
                self.add(f"bot{i}", f"人机 {i+1} 难度", range(4), 2,
                         ("简单", "普通", "困难", "地狱"))
        self.add("assist", "辅助记忆", (False, True), False, ("关闭", "开启"), cycle = True)

    #保留准备页原有的难度配置
    def export(self):
        result = super().export()
        if not self.online:
            result["bots"] = [result.pop(f"bot{i}") for i in range(result["players"]-1)]
        return result

    #联机准备仍由大厅处理
    def create(self, app, previous, config):
        if not self.online:
            return FateTable(app, previous, config)

class LocalPlayer(FateUIPlayer):
    #复用当前会话的选择队列
    def decide(self, action, choices, view):
        return self.ui.ask("choose", action, choices)

    #公开通知只交给本局的会话
    def notify(self, event, *data):
        self.ui.ask("event", event, *data)

#====================命运牌桌====================

class FateTable(Board, InteractiveTable):
    #加载塔罗素材并开启新局
    def on_enter(self):
        self.config.update(n = rules.PAIRS, deck = "tarot")
        super().on_enter()
        self.original = self.back, self.faces
        self.board = self.bg.copy()
        self.begin(self.config.get("seed"))

    #停用旧会话并绑定本局真人
    def begin(self, seed = None):
        roles = [LocalPlayer]+["bot"]*(self.config["players"]-1)
        game = FateGame.create(roles, seed)
        game.listener = game.players[0].notify
        self.arrange(RNG(game.seed).fork("spread"))
        self.buttons = []
        self.follow = {}
        self.flashes = {}
        self.view = None
        self.page, self.data = "发牌", ()
        self.limit = None
        self.peeking = False
        self.start_game(game, game.players[0])

    #按牌对数确定弧形牌阵，移除后保留位置
    def arrange(self, rng):
        back, faces = self.original
        rows = ceil(sqrt(rules.PAIRS))
        cols = ceil(2*rules.PAIRS/rows)
        ratio = back.get_width()/back.get_height()
        height = int(min(548/rows, 780/cols/ratio)*0.89)
        shape = round(height*ratio), height
        self.back = pg.transform.scale(back, shape)
        self.faces = {v: pg.transform.scale(img, shape) for v, img in faces.items()}
        self.tile = pg.Surface((shape[0]+32, height+32), pg.SRCALPHA)
        self.places = {}
        for index in range(2*rules.PAIRS):
            row, col = divmod(index, cols)
            count = min(cols, 2*rules.PAIRS-row*cols)
            x = col-(count-1)/2
            u = 2*x/max(1, count-1)
            y = 452+(row-(rows-1)/2)*548/rows+10*u*u+5*rng.random()
            center = round(720+x*min(84, 780/cols)), round(y)
            self.places[index+1] = center, -5*u+rng.random()-0.5
            self.grid[index+1] = pg.Rect(16, 16, *shape)

    #仅在后台等待时复制公共信息和本席记忆
    def snapshot(self):
        old = self.view
        self.view = self.game.view()
        self.known = self.game.players[0].state.copy()
        self.left = self.game.active
        self.actor = self.view.current
        if old:
            for i, player in enumerate(self.view.players):
                for key in self.resources:
                    delta = getattr(player, key)-getattr(old.players[i], key)
                    if delta:
                        self.flashes[i, key] = delta, self.elapsed

    #====================请求与动画====================

    #同一次确认包含的后续回答仍交给原逻辑逐个校验
    def present(self, action, data):
        if action == "event" and data[0] == "收牌":
            self.page = "配对成功" if data[1] else "配对失败"
            return super().present("look", data[1:])
        self.snapshot()
        self.buttons = []
        if action == "over":
            self.result = data[0]
            self.page = "对局结束"
            self.phase("over")
        elif action == "flip":
            position, value = data
            if position in dict(self.view.opened):
                self.page = "翻开第一张" if not self.hand else "翻开第二张"
            else:
                self.revelation = position
                self.page = "公开揭示" if self.view.opened else "私人窥视"
            self.flip(position, value)
        elif action == "choose":
            key, self.choices = data
            if key in self.follow:
                return self.reply(self.follow.pop(key))
            self.page = key
            if key == "牌位":
                home = rules.home(self.card)
                self.slot = home if home in self.choices else self.choices[0]
                self.flags = [False, False]
            elif key == "目标":
                self.victim = self.choices[0]
                self.bet = 0
            self.phase("choose")
        else:
            self.page, *self.data = data
            if self.page == "行动开始":
                self.limit = None
                self.follow.clear()
            if self.page == "特效目标":
                self.spell = self.data
                return self.reply()
            if self.page == "准备攻击":
                self.limit = self.data[0]
                if self.actor == 0:
                    return self.reply()
            if self.page == "放置" and self.actor == 0:
                return self.reply()
            if self.page == "技能生效" and self.data[0] == "窥视" and self.actor == 0:
                return self.reply()
            self.thinking = {"裁判": 3.6, "塔罗": 1.9, "命中": 1.9, "准备攻击": 0.78,
                             "行动开始": 1.05, "技能生效": 1.5}.get(self.page, 1.25)
            self.phase("think")

    #给人机的第一张牌留出展示时间
    def advance(self):
        if self.state == "flip" and self.actor and len(self.hand) == 1 and self.revelation is None:
            self.thinking = 0.85
            self.phase("think")
        else:
            super().advance()

    #取出正在放置的实体牌
    @property
    def card(self):
        return self.view.opened[0][1]

    #计算逆位选项的生命支付，失血不属于支付
    def price(self):
        cost = rules.LIFE_COST[self.slot] if self.flags[0] else 0
        if self.flags[1]:
            cost += sum(n for key, n in effect.operations(self.card, False) if key == "支付")
        return cost

    #====================输入====================

    #选牌时一次点击同时完成技能阶段与位置选择
    def pick(self, position):
        if self.page == "技能":
            key = "窥视" if self.peeking else "翻牌"
            self.peeking = False
            self.follow[key] = position
            self.reply(key)
        elif position in self.choices:
            self.reply(position)

    #处理对话框的本地切换和最终确认
    def press(self, key, value):
        if key == "窥视":
            self.peeking = not self.peeking
        elif key == "牌位":
            self.slot = value
            self.flags = [False, False]
        elif key == "勾选":
            self.flags[value] = not self.flags[value]
        elif key == "放置":
            if self.price() < self.view.players[0].hp:
                self.follow.update(逆位牌位 = self.flags[0], 逆位特效 = self.flags[1])
                self.reply(self.slot)
        elif key == "目标":
            self.victim = value
        elif key == "献祭":
            self.bet = value
        elif key == "攻击":
            if self.limit:
                self.follow["献祭"] = self.bet
            self.reply(self.victim)
        else:
            self.reply(value)

    #快捷键与点击都使用当前虚拟画布的坐标
    def handle_event(self, event):
        if event.type == pg.KEYDOWN:
            if event.key == pg.K_ESCAPE:
                self.app.change_scene(self.previous)
            elif event.key == pg.K_m:
                self.assist = not self.assist
            elif event.key == pg.K_SPACE and self.state != "over":
                self.paused = not self.paused
            elif event.key in (pg.K_r, pg.K_n):
                self.begin(self.game.seed if event.key == pg.K_r else None)
        if event.type != pg.MOUSEBUTTONDOWN or event.button != 1 or self.paused:
            return
        point = self.display.to_ui(event.pos)
        if point is None or self.state != "choose":
            return
        for rect, key, value in self.buttons:
            if rect.collidepoint(point):
                return self.press(key, value)
        if self.page in ("技能", "翻牌", "窥视"):
            for pos in self.known.active_positions():
                if pos not in self.hand and self.hit(pos, point):
                    return self.pick(pos)