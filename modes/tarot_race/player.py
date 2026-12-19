from dataclasses import dataclass
from ..common import State
from .algorithms.greedy import choose_position
from .config import FATIGUE_INITIAL

#====================玩家牌桌====================

class RacePlayerState(State):
    mode = "player"

#====================公开对局信息====================

@dataclass(frozen = True)
class RaceView:
    turn: int
    scores: tuple[int, int]
    current: int
    goal: int
    fatigue: int
    limit: int
    rest: int
    cycle: int
    opened: tuple[tuple[int, int], ...]
    last_revelation: tuple[int, int] | None
    first_explored: bool = False
    destiny: tuple[int, ...] = ()
    destiny_score: int = 2
    initial_limit: int = FATIGUE_INITIAL

#====================竞速玩家基类====================

class RacePlayer:
    #绑定当前玩家的独立记忆
    def __init__(self, state):
        self.state = state

    #根据当前公开信息和自身记忆选择位置
    def choose(self, view, candidates):
        raise NotImplementedError

    #观察双方翻开的牌和魔女启示，补全可推断的信息
    def observe(self, position, value):
        self.state.expose(position, value)
        self.state.complete()

    #配对成功时移除卡牌，失配且允许秘密交换时建立关联
    def finish_turn(self, first, second, matched, hidden):
        if matched:
            self.state.remove(first, second)
        elif hidden:
            self.state.link(first, second)

#====================控制台玩家====================

class RaceIOPlayer(RacePlayer):
    #读取合法位置，展示与结算信息由控制台统一输出
    def choose(self, view, candidates):
        if not candidates:
            raise ValueError("没有可选位置")
        while True:
            try:
                position = int(input(f"玩家{view.current+1} 选牌 {candidates} "))
            except ValueError:
                print("请输入整数")
                continue
            if position in candidates:
                return position
            print("请选择合法位置")

#====================界面玩家====================

class RaceUIPlayer(RacePlayer):
    #允许创建对局后再绑定界面
    def __init__(self, state, ui = None):
        super().__init__(state)
        self.ui = ui

    #仅在自己行动时等待界面提交位置
    def choose(self, view, candidates):
        if self.ui is None:
            raise RuntimeError("尚未绑定竞速玩家界面")
        if not candidates:
            raise ValueError("没有可选位置")
        position = self.ui.choose(view, tuple(candidates))
        if type(position) is not int or position not in candidates:
            raise ValueError("界面返回了非法位置")
        return position

    #双方行动期间均接收公开牌值，启示也通过此接口展示
    def observe(self, position, value):
        super().observe(position, value)
        if self.ui is not None:
            self.ui.observe(position, value)

    #等待界面完成收牌，再更新自己的配对和关联信息
    def finish_turn(self, first, second, matched, hidden):
        if self.ui is not None:
            self.ui.finish_turn(first, second, matched, hidden)
        super().finish_turn(first, second, matched, hidden)

#====================随机玩家====================

class RaceRandomPlayer(RacePlayer):
    #绑定玩家独立的随机源
    def __init__(self, state, rng):
        super().__init__(state)
        self.rng = rng

    #等概率选择一个合法位置
    def choose(self, view, candidates):
        return self.rng.choice(candidates)

#====================贪心玩家====================

class RaceBot(RacePlayer):
    #使用自己的记忆和公开信息计算选牌位置
    def choose(self, view, candidates):
        return choose_position(self.state, view, candidates)

#====================创建玩家====================

#接受已有玩家实例或根据策略创建独立玩家
def create_player(size, strategy, rng, *, ui = None):
    if isinstance(strategy, RacePlayer):
        return strategy

    #每名玩家分别创建自己的记忆
    state = RacePlayerState(size)
    if strategy == "io":
        return RaceIOPlayer(state)
    if strategy == "ui":
        return RaceUIPlayer(state, ui)
    if strategy == "random":
        return RaceRandomPlayer(state, rng)
    if strategy == "bot":
        return RaceBot(state)
    raise ValueError("非法玩家类型")