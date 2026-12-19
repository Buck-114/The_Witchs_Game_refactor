from ..common import State
from .config import FATIGUE_INITIAL, FATIGUE_INTERVAL, FATIGUE_DURATION, SWAP_RATE

#====================魔女牌桌====================

class RaceWitchState(State):
    mode = "witch"

    #仅交换真实牌值，保留公开的位置关联
    def swap(self, first, second):
        self.val[first], self.val[second] = self.val[second], self.val[first]

#====================竞速魔女====================

class RaceWitch:
    #生成真实牌序，分别初始化秘密交换和启示的随机源
    def __init__(self, size, root, initial_limit = FATIGUE_INITIAL):
        if type(initial_limit) is not int or initial_limit < 0:
            raise ValueError("魔女初始上限必须为非负整数")
        values = [value for value in range(1, size+1) for _ in range(2)]
        root.fork("deck").shuffle(values)
        self.state = RaceWitchState(size, [0]+values)
        self.swap_rng = root.fork("swap")
        self.reveal_rng = root.fork("revelation")

        #初始化疲倦周期及回合开始时的未知位置集合
        self.initial_limit = initial_limit
        self.fatigue = 0
        self.cycle = 0
        self.rest = 0
        self._unknown = set()

    #====================魔女状态====================

    #每经过指定数量的周期，疲倦上限降低一点
    @property
    def limit(self):
        return max(0, self.initial_limit-self.cycle//FATIGUE_INTERVAL)

    #当前周期的启示点为疲倦上限的一半向上取整
    @property
    def revelation(self):
        return (self.limit+1)//2

    #疲倦上限降至零后永久疲倦
    @property
    def exhausted(self):
        return self.limit == 0

    #临时疲倦和永久疲倦期间均禁止秘密交换
    @property
    def tired(self):
        return self.exhausted or self.rest > 0

    #====================探索与展示====================

    #在首张牌展示前记录未知位置，避免自动补全影响探索判定
    def start_turn(self):
        self._unknown = set(self.state.status_positions("U"))

    #判断指定位置在回合开始时是否未知
    def was_unknown(self, position):
        return position in self._unknown

    #展示真实牌值并同步魔女维护的公开信息
    def show(self, position):
        value = self.state.val[position]
        self.state.expose(position, value)
        self.state.complete()
        return value

    #从未知位置和关联位置中等概率选择启示位置
    def reveal_random(self):
        candidates = tuple(
            position for position in self.state.active_positions()
            if self.state.status_at(position) in ("U", "P")
        )
        return self.reveal_rng.choice(candidates) if candidates else None

    #====================周期与回合结算====================

    #结束当前周期，永久疲倦后冻结周期计数
    def finish_cycle(self):
        if not self.exhausted:
            self.cycle += 1
            self.fatigue = 0
            self.rest = 0

    #结算配对和疲倦状态，返回本回合是否触发启示
    def finish_turn(self, first, second, matched):
        explored = self.was_unknown(first) or self.was_unknown(second)
        self._unknown.clear()

        #配对成功时按周期切换前的状态判断启示
        if matched:
            self.state.remove(first, second)
            trigger = self.exhausted
            self.finish_cycle()
            return trigger

        #永久疲倦期间每次失配都触发启示
        if self.exhausted:
            return True

        #临时疲倦期间失配只消耗休息回合
        if self.rest > 0:
            self.rest -= 1
            if self.rest == 0:
                self.finish_cycle()
            return False

        #亢奋期间失配必定建立关联，实际交换由独立随机源决定
        self.state.link(first, second)
        if self.swap_rng.random() < SWAP_RATE:
            self.state.swap(first, second)

        #探索未知位置不增加疲倦值
        if explored:
            return False
        self.fatigue += 1
        if self.fatigue == self.limit:
            self.rest = FATIGUE_DURATION
        return self.fatigue == self.revelation