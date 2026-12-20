from ..common import State
from .config import PAIRS, SWAP_RATE

#====================命运对决魔女====================

class FateWitch:
    #真实牌序与公共记忆分离，四种随机行为使用独立随机源
    def __init__(self, root):
        values = [value for value in range(1, PAIRS+1) for _ in range(2)]
        root.fork("deck").shuffle(values)
        self._values = [0]+values
        self.state = State(PAIRS)
        self.swap_rng = root.fork("swap")
        self.shuffle_rng = root.fork("shuffle")
        self.reveal_rng = root.fork("reveal")
        self.effect_rng = root.fork("effect")

    #返回公共记忆尚未确定的位置
    def uncertain(self):
        return tuple(position for position in self.state.active_positions()
                     if self.state.status_at(position) in ("U", "P"))

    #私有窥视只更新发动者
    def peek(self, player, position):
        player.observe(position, self._values[position])

    #公开展示并更新公共记忆
    def show(self, position):
        value = self._values[position]
        self.state.expose(position, value)
        self.state.complete()
        return value

    #未来逆位只从公共不确定位置中随机抽取
    def reveal_random(self):
        position = self.reveal_rng.choice(self.uncertain())
        return position, self.show(position)

    #配对成功移除，两张不同的牌无论是否交换都建立公开关联
    def finish_turn(self, first, second, matched):
        if matched:
            self.state.remove(first, second)
            return
        self.state.link(first, second)
        if self.swap_rng.random() < SWAP_RATE:
            self._values[first], self._values[second] = self._values[second], self._values[first]

    #仅重排未移除的牌，同时清空全部公共和私有记忆
    def shuffle(self, players):
        active = self.state.active_positions()
        values = [self._values[position] for position in active]
        self.shuffle_rng.shuffle(values)
        for position, value in zip(active, values):
            self._values[position] = value

        #仅保留已移除位置，未知牌池排序后再交给玩家
        for position in active:
            self.state.val[position] = 0
            self.state.par[position] = 0
        self.state.unused = sorted(values)
        self.state.complete()
        for player in players:
            player.state = self.state.copy()