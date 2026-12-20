from dataclasses import dataclass
from ..common import State
from . import config as rules

#====================公开角色信息====================

@dataclass(frozen = True)
class Status:
    hp: int
    shield: int
    dust: int
    peeks: int
    bonus: int
    extra: int
    purchases: int
    slots: tuple

#====================命运对决玩家====================

class FatePlayer:
    #每个席位维护独立记忆、资源和三个牌位
    def __init__(self, seat, rng):
        self.seat = seat
        self.rng = rng
        self.state = State(rules.PAIRS)
        self.hp = rules.MAX_HP
        self.dust = rules.INITIAL_DUST
        self.shield = self.peeks = self.bonus = 0
        self.extra = self.purchases = 0
        self.slots = [None]*3

    #只导出公开资源，牌位按过去、现在、未来排列
    def status(self):
        return Status(self.hp, self.shield, self.dust, self.peeks, self.bonus,
                      self.extra, self.purchases, tuple(self.slots))

    #由具体角色决定操作
    def decide(self, action, choices, view):
        raise NotImplementedError

    #统一校验，禁止负下标、布尔值冒充整数或超出合法范围
    def choose(self, action, choices, view):
        choices = tuple(choices)
        if not choices:
            raise ValueError(f"{action}没有可选项")
        answer = self.decide(action, choices, view)
        for option in choices:
            if type(answer) is type(option) and answer == option:
                return option
        raise ValueError(f"{action}选择无效")

    #====================资源与行动====================

    #增加星尘并应用上限
    def gain_dust(self, amount):
        self.dust = min(rules.MAX_DUST, self.dust+amount)

    #增加护盾并应用上限
    def gain_shield(self, amount):
        self.shield = min(rules.MAX_SHIELD, self.shield+amount)

    #从第二轮开始发放收入并重置购买计数
    def new_round(self):
        self.gain_dust(rules.ROUND_DUST)
        self.purchases = 0

    #基础行动衰减护盾，额外行动消耗一次库存
    def start_turn(self, extra):
        if extra:
            self.extra -= 1
        else:
            self.shield = max(0, self.shield-1)

    #普通伤害先扣护盾，再扣生命
    def damage(self, amount):
        if amount < 0:
            raise ValueError("伤害不能为负")
        blocked = min(amount, self.shield)
        self.shield -= blocked
        self.hp = max(0, self.hp-(amount-blocked))

    #生命代价绕过护盾，支付后至少保留一点生命
    def pay_hp(self, amount):
        if not 0 <= amount < self.hp:
            raise ValueError("生命不足")
        self.hp -= amount

    #列出本次行动开始阶段可以使用的技能
    def choose_skill(self, view):
        choices = ["翻牌"]
        if self.dust >= self.purchases+1:
            choices.append("追加")
        if self.peeks or self.dust >= rules.PEEK_COST:
            choices.append("窥视")
        if self.hp < rules.MAX_HP and self.dust >= rules.HEAL_COST:
            choices.append("回复")
        if self.dust >= rules.SHUFFLE_COST:
            choices.append("洗牌")
        return self.choose("技能", choices, view)

    #支付已选技能并更新个人资源
    def use_skill(self, skill):
        if skill == "追加":
            self.purchases += 1
            self.dust -= self.purchases
            self.extra += 1
        elif skill == "窥视":
            if self.peeks:
                self.peeks -= 1
            else:
                self.dust -= rules.PEEK_COST
        elif skill == "回复":
            self.dust -= rules.HEAL_COST
            self.hp = min(rules.MAX_HP, self.hp+rules.HEAL_AMOUNT)
        elif skill == "洗牌":
            self.dust -= rules.SHUFFLE_COST
        else:
            raise ValueError("未知技能")

    #====================观察与放置====================

    #只更新自己的记忆，窥视不会通知其他玩家
    def observe(self, position, value):
        self.state.expose(position, value)
        self.state.complete()

    #成功移除，失配建立可能交换的关联
    def finish_turn(self, first, second, matched):
        if matched:
            self.state.remove(first, second)
        else:
            self.state.link(first, second)

    #选择空牌位并自动判断正逆位
    def place(self, value, view):
        empty = [index for index, card in enumerate(self.slots) if card is None]
        slot = self.choose("牌位", empty, view)
        upright = slot == rules.home(value)
        self.slots[slot] = value
        if upright:
            self.extra += 1
        return slot, upright

    #正位自动生效，逆位独立确认并按当前生命重新校验
    def slot_effect(self, slot, upright, view, can_reveal):
        if not upright:
            cost = rules.LIFE_COST[slot]
            if self.hp <= cost or (slot == 2 and not can_reveal):
                return False
            if not self.choose("逆位牌位", (False, True), view):
                return False
            self.pay_hp(cost)

        #未来逆位由魔女额外公开一张牌
        amount = rules.UPRIGHT[slot] if upright else rules.REVERSED[slot]
        if slot == 0:
            self.gain_shield(amount)
        elif slot == 1:
            self.bonus += amount
        else:
            self.peeks += amount
        return slot == 2 and not upright

    #一次攻击统一消耗伤害增益，群攻对所有目标生效
    def attack(self, targets, amount):
        damage = amount+self.bonus
        self.bonus = 0
        for target in targets:
            target.damage(damage)

    #清空牌阵并把剩余额外行动转换为有限护盾
    def finish_judgment(self):
        self.slots = [None]*3
        self.gain_shield(min(self.extra, rules.SHIELD_REFUND))
        self.extra = 0

#====================玩家实现====================

class FateUIPlayer(FatePlayer):
    ui = None

    #交给界面选择，只提供自身记忆副本及公开信息
    def decide(self, action, choices, view):
        if self.ui is None:
            raise RuntimeError("尚未绑定命运对决界面")
        return self.ui.decide(action, choices, view, self.state.copy())

    #公开展示和私有窥视均仅通知本席位的界面
    def observe(self, position, value):
        super().observe(position, value)
        if self.ui is not None:
            self.ui.observe(position, value)

class FateIOPlayer(FatePlayer):
    #控制台通过选项序号提交操作
    def decide(self, action, choices, view):
        print(f"座位{self.seat} {action}", list(enumerate(choices)))
        while True:
            answer = input("输入选项序号 ").strip()
            if answer in map(str, range(len(choices))):
                return choices[int(answer)]

    #仅在本地单真人控制台显示该玩家看到的牌
    def observe(self, position, value):
        super().observe(position, value)
        print(f"位置{position} 牌值{value}")

class FateBot(FatePlayer):
    #基础测试策略优先确定配对、正位和低生命目标
    def decide(self, action, choices, view):
        if action == "技能":
            if self.peeks:
                return "窥视"
            return "追加" if "追加" in choices else "翻牌"
        if action == "翻牌":
            known = {}
            for position in choices:
                if self.state.par[position] != position:
                    continue
                value = self.state.val[position]
                if view.opened and value == view.opened[0][1]:
                    return position
                if not view.opened and value in known:
                    return position
                known[value] = position
            unknown = [p for p in choices if self.state.par[p] == 0]
            return self.rng.choice(unknown or choices)
        if action == "牌位":
            slot = rules.home(view.opened[0][1])
            return slot if slot in choices else choices[0]
        if action == "目标":
            return min(choices, key = lambda seat: view.players[seat].hp)
        if action in ("逆位牌位", "逆位特效"):
            return False
        if action == "献祭":
            return choices[-1]
        return self.rng.choice(choices)