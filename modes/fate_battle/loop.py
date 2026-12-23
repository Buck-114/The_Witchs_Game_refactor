from collections import deque
from dataclasses import dataclass
from ..rng import RNG
from . import config as rules
from . import combos, effect
from .player import FateBot, FateIOPlayer, FateUIPlayer
from .witch import FateWitch

#====================公开对局信息====================

@dataclass(frozen = True)
class FateView:
    round: int
    turn: int
    current: int
    extra: bool
    chain: int
    order: tuple
    pending: tuple
    players: tuple
    opened: tuple
    uncertain: tuple
    effects: tuple = ()

#====================命运对决====================

class FateGame:
    #绑定角色，开局只随机排列一次基础行动顺序
    def __init__(self, players, witch, root):
        self.players = tuple(players)
        self.witch = witch
        self.seed = root.seed
        order = list(range(len(players)))
        root.fork("order").shuffle(order)
        self.order = tuple(order)
        self.pending = deque(order)
        self.round = 1
        self.turn = self.chain = 0
        self.current = None
        self.extra = False
        self.size = self.active = rules.PAIRS
        self.opened = {}
        self.effect_log = []
        self.listener = None

    #只通知公开事件，未绑定界面时不等待
    def notify(self, event, *data):
        if self.listener is not None:
            self.listener(event, *data)

    #每个席位可指定角色名称或自定义玩家类
    @classmethod
    def create(cls, roles = ("bot", "bot"), seed = None):
        if not 2 <= len(roles) <= 4:
            raise ValueError("命运对决需要2至4名玩家")
        root = RNG(seed)
        types = {"bot": FateBot, "io": FateIOPlayer, "ui": FateUIPlayer}
        players = []
        for seat, role in enumerate(roles):
            factory = types[role] if isinstance(role, str) else role
            players.append(factory(seat, root.fork(f"player{seat}")))
        return cls(players, FateWitch(root), root)

    #====================状态查询====================

    #返回存活席位，可排除攻击者
    def living(self, exclude = None):
        return tuple(player.seat for player in self.players
                     if player.hp > 0 and player.seat != exclude)

    #仅在完整行动边界判断终局
    def finished(self):
        return not self.opened and (self.active == 0 or len(self.living()) <= 1)

    #并列胜者全部返回，全员死亡返回空元组
    def winners(self):
        if not self.finished():
            raise RuntimeError("对局尚未结束")
        highest = max(player.hp for player in self.players)
        return tuple(player.seat for player in self.players
                     if player.hp == highest and highest > 0)

    #排除已移除及本次行动已翻开的位置
    def available(self):
        return tuple(position for position in self.witch.state.active_positions()
                     if position not in self.opened)

    #导出公开资源和特效记录，不包含私有记忆
    def view(self):
        return FateView(
            self.round, self.turn, self.current, self.extra, self.chain, self.order,
            tuple(self.pending), tuple(player.status() for player in self.players),
            tuple(self.opened.items()), self.witch.uncertain(), tuple(self.effect_log)
        )

    #====================行动调度====================

    #优先消耗额外行动，基础行动耗尽后刷新轮次
    def next_player(self):
        previous = self.current
        alive = self.living()
        self.extra = previous in alive and self.players[previous].extra > 0
        if not self.extra:
            while self.pending and self.pending[0] not in alive:
                self.pending.popleft()
            if not self.pending:
                self.round += 1
                self.pending.extend(seat for seat in self.order if seat in alive)
                for seat in alive:
                    self.players[seat].new_round()
            self.current = self.pending.popleft()

        #按实际行动权变化统计连续行动
        self.turn += 1
        self.chain = self.chain+1 if previous == self.current else 1
        return self.players[self.current]

    #仅在翻开第一张牌之前允许连续使用技能
    def skills(self, player):
        while True:
            skill = player.choose_skill(self.view())
            if skill == "翻牌":
                return
            if skill == "窥视":
                position = player.choose("窥视", self.available(), self.view())
            player.use_skill(skill)
            if skill == "窥视":
                self.witch.peek(player, position)
            elif skill == "洗牌":
                self.witch.shuffle(self.players)
            self.notify("技能生效", skill)

    #====================回合流程====================

    #一次调用只执行一次基础行动或额外行动
    def play_one_turn(self):
        if self.finished() or self.opened:
            raise RuntimeError("当前不能开始行动")
        player = self.next_player()
        witch = self.witch
        player.start_turn(self.extra)
        if self.chain >= rules.CHAIN_START:
            for seat in self.living(self.current):
                self.players[seat].gain_dust(1)
        self.notify("行动开始")
        self.skills(player)

        #公开第一张牌
        first = player.choose("翻牌", self.available(), self.view())
        first_value = witch.show(first)
        self.opened[first] = first_value
        for observer in self.players:
            observer.observe(first, first_value)

        #公开第二张牌
        second = player.choose("翻牌", self.available(), self.view())
        second_value = witch.show(second)
        self.opened[second] = second_value
        for observer in self.players:
            observer.observe(second, second_value)

        #结算失配交换或配对移除
        matched = first_value == second_value
        witch.finish_turn(first, second, matched)
        for observer in self.players:
            observer.finish_turn(first, second, matched)
        self.notify("收牌", matched)
        if not matched:
            self.opened.clear()
            return False

        #先结算牌位，再结算卡牌特效
        self.active -= 1
        slot, upright = player.place(first_value, self.view())
        reveal = player.slot_effect(slot, upright, self.view(), bool(witch.uncertain()))
        self.notify("放置", slot, upright)
        if reveal:
            position, value = witch.reveal_random()
            for observer in self.players:
                observer.observe(position, value)
        effect.resolve(self, player, first_value, upright)

        #特效可能致死，重新检查行动者和裁判目标
        judgment = None not in player.slots
        sacrifice_limit = 0
        opponents = self.living(self.current)
        if judgment and player.hp > 0 and opponents:
            count = sum(rules.home(card) == index for index, card in enumerate(player.slots))
            targets = [self.players[seat] for seat in opponents]
            extra_damage = combos.resolve(player, targets)
            damage = rules.JUDGMENT+count+extra_damage
            self.notify("裁判", count, damage+player.bonus)
            player.attack(targets, damage)
            sacrifice_limit = min(3-count, player.hp-1)

        #裁判后重新选择存活目标，基础攻击与献祭共用目标
        opponents = self.living(self.current)
        if player.hp > 0 and opponents:
            self.notify("准备攻击", sacrifice_limit)
            seat = player.choose("目标", opponents, self.view())
            target = self.players[seat]
            amount = 0
            if sacrifice_limit:
                amount = player.choose("献祭", range(sacrifice_limit+1), self.view())
                player.pay_hp(amount)
            damage = rules.ATTACK+player.bonus+amount*rules.SACRIFICE_DAMAGE
            self.notify("锁定", seat, damage, amount)
            before = target.status()
            player.attack([target], rules.ATTACK)
            target.damage(amount*rules.SACRIFICE_DAMAGE)
            self.notify("命中", seat, damage, before)

        #存活者结算裁判补偿，清空翻牌后才允许判定终局
        if judgment and player.hp > 0:
            player.finish_judgment()
            self.notify("清空牌阵")
        self.opened.clear()
        return True

    #运行至终局，可选上限仅用于防止测试失控
    def run(self, max_turns = None):
        while not self.finished():
            if max_turns is not None and self.turn >= max_turns:
                raise TimeoutError("达到测试行动上限")
            self.play_one_turn()
        return self.winners()