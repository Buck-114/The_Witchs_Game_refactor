from ..common import State, Witch
from ..rng import RNG
from .algorithms.graph import build_layout
from .algorithms.greedy import single_reply, full_reply

#====================魔女牌桌====================

class ClassicWitchState(State):
    mode = "witch"

    #交换真实牌值，保留位置之间的公开关联
    def swap(self, first, second):
        self.val[first], self.val[second] = self.val[second], self.val[first]

#====================魔女基类====================

class ClassicWitch(Witch):
    #绑定真实牌桌和配对目标
    def __init__(self, state, mode, seed = None, rate = 0):
        if mode not in ("single", "full"):
            raise ValueError("非法游戏目标")
        if not 0 <= rate <= 1:
            raise ValueError("非法概率")
        super().__init__(state, mode)
        self.seed = RNG(seed).seed
        self.rate = rate
        self.decisions = 0
        self.blunders = 0
        self.swaps = 0

    #只有一个合法来源时直接使用该位置
    def choose_source(self, target_position, candidates, first = None):
        if not candidates:
            raise ValueError("没有合法展示来源")
        if len(candidates) == 1:
            return candidates[0]
        return self.choose(target_position, candidates, first)

    #由具体魔女决定展示来源
    def choose(self, target, candidates, first):
        raise NotImplementedError

    #交换真实牌值并更新公开关联
    def reveal(self, target_position, candidates, first = None):
        source = self.choose_source(target_position, candidates, first)
        if type(source) is not int or source not in candidates:
            raise ValueError("非法换牌位置")
        self.state.swap(target_position, source)
        value = self.show(target_position)

        #第二张牌的关联更新需要第一张牌的位置
        if first is None:
            self.state.update_first(target_position, value)
        else:
            self.state.update_second(first, target_position, value)
        return value

    #展示第一张牌
    def show_first(self, position_first, candidates):
        return self.reveal(position_first, candidates)

    #展示第二张牌
    def show_second(self, position_first, position_second, candidates):
        return self.reveal(position_second, candidates, position_first)

#====================控制台魔女====================

class ClassicIOWitch(ClassicWitch):
    kind = "io"

    #展示可用来源及其真实牌值，直到输入合法位置
    def choose(self, target, candidates, first):
        choices = {position: self.show(position) for position in candidates}
        print(f"玩家选择了位置{target}，可用来源及牌值为{choices}")
        while True:
            try:
                source = int(input("请选择展示来源 "))
            except ValueError:
                print("请输入整数")
                continue
            if source in candidates:
                return source
            print("该位置不可选")

    #输出实际展示结果，包括无需选择的翻牌
    def reveal(self, target_position, candidates, first = None):
        value = super().reveal(target_position, candidates, first)
        print(f"位置{target_position}的牌值为{value}")
        return value

    #结算配对并输出结果
    def finish_turn(self, position_first, position_second, matched):
        super().finish_turn(position_first, position_second, matched)
        print("配对成功" if matched else "配对失败")

#====================界面魔女====================

class ClassicUIWitch(ClassicWitch):
    kind = "ui"

    #允许创建对局后再绑定界面
    def __init__(self, state, mode, seed = None, rate = 0, *, ui = None):
        super().__init__(state, mode, seed, rate)
        self.ui = ui

    #等待界面返回交换来源，保留原牌时返回目标位置
    def choose(self, target, candidates, first):
        if self.ui is None:
            raise RuntimeError("尚未绑定魔女界面")
        return self.ui.choose_source(target, tuple(candidates))

    #完成交换后通知界面播放翻牌动画
    def reveal(self, target_position, candidates, first = None):
        value = super().reveal(target_position, candidates, first)
        if self.ui is not None:
            self.ui.observe(target_position, value)
        return value

    #等待收牌动画完成后移除配对成功的牌
    def finish_turn(self, position_first, position_second, matched):
        if self.ui is not None:
            self.ui.finish_turn(position_first, position_second, matched)
        super().finish_turn(position_first, position_second, matched)

#====================自动魔女====================

class ClassicAgentWitch(ClassicWitch):
    #分别初始化概率判定和随机选牌的随机源
    def __init__(self, state, mode, seed = None, rate = 0):
        super().__init__(state, mode, seed, rate)
        root = RNG(self.seed)
        self.probability_rng = root.fork("gate")
        self.source_rng = root.fork("action")

#====================普通魔女====================

class ClassicPlainWitch(ClassicAgentWitch):
    kind = "plain"

    #翻牌时保留目标位置的原牌
    def choose(self, target, candidates, first):
        return target

    #仅在配对失败时按概率交换本回合的两张牌
    def finish_turn(self, position_first, position_second, matched):
        super().finish_turn(position_first, position_second, matched)
        if not matched and self.rate and self.probability_rng.random() < self.rate:
            self.state.swap(position_first, position_second)
            self.swaps += 1

#====================贪心魔女====================

class ClassicGreedyWitch(ClassicAgentWitch):
    kind = "greedy"

    #按概率随机选择来源，否则计算状态图上的响应
    def choose(self, target, candidates, first):
        self.decisions += 1
        if self.rate and self.probability_rng.random() < self.rate:
            self.blunders += 1
            return self.source_rng.choice(candidates)

        #根据配对目标计算响应
        graph_key, position_moves = build_layout(self.state, first)
        action = position_moves[target][0]
        if self.mode == "single":
            reply = single_reply(graph_key, action)
        else:
            reply = full_reply(graph_key, action)

        #按原候选顺序将响应映射回真实位置
        for source in candidates:
            if position_moves[source] == (action, reply):
                return source
        raise ValueError(f"非法魔女响应 {action} {reply}")

#====================创建魔女====================

#根据策略名称或策略与概率的组合创建魔女
def create_witch(state, mode, params = "greedy", seed = None, *, ui = None):
    if isinstance(params, str):
        kind, rate = params, 0
    else:
        kind, rate = params
    if kind == "io":
        return ClassicIOWitch(state, mode, seed, rate)
    if kind == "ui":
        return ClassicUIWitch(state, mode, seed, rate, ui = ui)
    if kind == "plain":
        return ClassicPlainWitch(state, mode, seed, rate)
    if kind == "greedy":
        return ClassicGreedyWitch(state, mode, seed, rate)
    raise ValueError("非法魔女模式")