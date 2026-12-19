from ..rng import RNG
from .config import PLAYER_DIFFICULTY, difficulty
from .player import ClassicPlayerState, create_player
from .witch import ClassicWitchState, create_witch

#====================经典配对====================

class ClassicGame:
    #绑定双方并初始化对局状态
    def __init__(self, size, player, witch, mode = "full"):
        if mode not in PLAYER_DIFFICULTY:
            raise ValueError("非法游戏目标")
        self.size = self.active = size
        self.mode = mode
        self.player = player
        self.witch = witch
        self.board = witch.state
        self.round = 1
        self.opened = {}
        self.seed = self.level = self.human_witch = None

    #洗牌并分别创建玩家记忆和魔女牌桌
    @classmethod
    def create(cls, pair_count, mode, seed = None, *, player = "classic", witch = "greedy"):
        if type(pair_count) is not int or pair_count < 1:
            raise ValueError("牌对数量必须为正整数")
        if mode not in PLAYER_DIFFICULTY:
            raise ValueError("非法游戏目标")
        root = RNG(seed)
        values = [value for value in range(1, pair_count+1) for _ in range(2)]
        root.fork("deck").shuffle(values)

        #真实牌值只交给魔女
        memory = ClassicPlayerState(pair_count)
        board = ClassicWitchState(pair_count, [0]+values)
        player_agent = create_player(memory, mode, player, root.seed)
        witch_agent = create_witch(board, mode, witch, root.seed)
        game = cls(pair_count, player_agent, witch_agent, mode)
        game.seed = root.seed
        return game

    #根据配对设置决定双方角色
    @classmethod
    def from_config(cls, config, human_witch):
        mode = config["pairing"]
        level = config["difficulty"]
        player, witch = difficulty(mode, level)
        game = cls.create(
            config["n"], mode, config.get("seed"),
            player = player if human_witch else "ui",
            witch = "ui" if human_witch else witch
        )
        game.level = level
        game.human_witch = human_witch
        return game

    #====================对局状态====================

    #单次配对成功一次即结束，完全配对需要清空牌桌
    def finished(self):
        return self.active < self.size if self.mode == "single" else self.active == 0

    #返回本回合仍可翻开的位置
    def available(self):
        if self.finished() or len(self.opened) >= 2:
            return ()
        return tuple(position for position in self.board.active_positions() if position not in self.opened)

    #校验玩家选择并返回魔女可用的展示来源
    def sources(self, position):
        if type(position) is not int or position not in self.available():
            raise ValueError("非法翻牌位置")
        return self.board.equiv_positions(position)

    #====================回合流程====================

    #依次完成两次选牌、展示、观察和双方结算
    def play_one_turn(self):
        if self.finished() or self.opened:
            raise RuntimeError("当前不能开始新回合")
        player = self.player
        witch = self.witch

        #第一张牌
        first = player.choose_first(self.available())
        first_value = witch.show_first(first, self.sources(first))
        self.opened[first] = first_value
        player.observe_first(first, first_value)

        #第二张牌
        second = player.choose_second(first, first_value, self.available())
        second_value = witch.show_second(first, second, self.sources(second))
        self.opened[second] = second_value
        player.observe_second(first, second, second_value)

        #双方结算
        matched = first_value == second_value
        player.finish_turn(first, second, matched)
        witch.finish_turn(first, second, matched)

        #更新进度，终局保留最后一回合的编号
        self.active -= int(matched)
        self.opened.clear()
        if not self.finished():
            self.round += 1
        return matched

    #运行至终局并返回总回合数
    def run(self):
        while not self.finished():
            self.play_one_turn()
        return self.round

#====================控制台对局====================

#逐回合运行，控制台角色负责输入和展示
def console(game):
    while not game.finished():
        print(f"第{game.round}回合开始")
        game.play_one_turn()
    print(f"对局结束，共用{game.round}回合")
    return game.round

#====================测试入口====================

if __name__ == "__main__":
    for strategy in ("classic", "graph"):
        game = ClassicGame.create(22, "full", 114, player = strategy, witch = "greedy")
        print(strategy, game.run())