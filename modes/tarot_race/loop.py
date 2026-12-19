from ..rng import RNG
from .config import FATIGUE_INITIAL
from .player import RaceView, create_player
from .witch import RaceWitch

#====================塔罗竞速====================

class RaceGame:
    #绑定两名玩家和魔女，玩家编号为0和1
    def __init__(self, size, player1, player2, witch, goal, first = 0, *, destiny = (), destiny_score = 2):
        if type(size) is not int or size < 1:
            raise ValueError("牌对数必须为正整数")
        if type(goal) is not int or not 1 <= goal <= size:
            raise ValueError("目标分数必须在1至牌对数之间")
        if type(first) is not int or first not in (0, 1):
            raise ValueError("非法先手编号")

        #检查命运牌面和分值
        destiny = tuple(destiny)
        if type(destiny_score) is not int or destiny_score < 1:
            raise ValueError("命运牌分值必须为正整数")
        if any(type(value) is not int or not 1 <= value <= size for value in destiny):
            raise ValueError("非法命运牌面")
        if len(set(destiny)) != len(destiny):
            raise ValueError("命运牌面不能重复")

        #双方记忆和魔女牌桌相互独立
        states = (player1.state, player2.state, witch.state)
        if len({id(state) for state in states}) != 3:
            raise ValueError("三方必须独立维护牌桌")
        if any(state.size != size for state in states):
            raise ValueError("牌桌大小不一致")
        self.players = (player1, player2)
        self.witch = witch
        self.size = self.active = size
        self.goal = goal
        self.destiny = tuple(sorted(destiny))
        self.destiny_score = destiny_score
        self.seed = None

        #初始化行动方、得分和公开信息
        self.current = first
        self.scores = [0, 0]
        self.round = 1
        self.opened = {}
        self.last_revelation = None
        self.report = None

    #====================创建对局====================

    #使用独立随机源决定先手、命运牌和双方策略
    @classmethod
    def create(cls, size = 12, goal = None, seed = None, *,
               player1 = "random", player2 = "random", first = 0,
               destiny_count = 0, destiny_score = 2, initial_limit = FATIGUE_INITIAL):
        if type(size) is not int or size < 1:
            raise ValueError("牌对数必须为正整数")
        if type(destiny_count) is not int or not 0 <= destiny_count <= size:
            raise ValueError("命运牌数量必须在0至牌对数之间")
        root = RNG(seed)
        if goal is None:
            goal = max(1, size//2)
        if first is None:
            first = root.fork("first").randrange(2)

        #抽取命运牌不改变真实牌序
        destiny = root.fork("destiny").permutation(size)[:destiny_count] if destiny_count else ()
        game = cls(
            size,
            create_player(size, player1, root.fork("player1")),
            create_player(size, player2, root.fork("player2")),
            RaceWitch(size, root, initial_limit),
            goal, first, destiny = destiny, destiny_score = destiny_score
        )
        game.seed = root.seed
        return game

    #====================对局状态====================

    #任意一方达标或牌桌耗尽时结束
    def finished(self):
        return max(self.scores) >= self.goal or self.active == 0

    #返回胜者编号，平局返回None
    def winner(self):
        if not self.finished():
            raise RuntimeError("对局尚未结束")
        if self.scores[0] == self.scores[1]:
            return None
        return 0 if self.scores[0] > self.scores[1] else 1

    #生成公开信息快照，不包含魔女的真实牌序
    def view(self):
        witch = self.witch
        first = next(iter(self.opened), None)
        return RaceView(
            turn = self.round, scores = tuple(self.scores), current = self.current,
            goal = self.goal, fatigue = witch.fatigue, limit = witch.limit,
            rest = witch.rest, cycle = witch.cycle, opened = tuple(self.opened.items()),
            last_revelation = self.last_revelation,
            first_explored = first is not None and witch.was_unknown(first),
            destiny = self.destiny, destiny_score = self.destiny_score,
            initial_limit = witch.initial_limit
        )

    #排除已移除和本回合已翻开的位置
    def available(self):
        if self.finished() or len(self.opened) >= 2:
            return ()
        return tuple(position for position in self.witch.state.active_positions() if position not in self.opened)

    #在魔女展示前校验所选位置
    def check_position(self, position):
        if type(position) is not int or position not in self.available():
            raise ValueError("当前不能翻开该位置")

    #记录普通翻牌并通知公开信息接收方
    def record(self, position, value):
        self.opened[position] = value
        if self.report is not None:
            self.report(position, value)

    #====================回合流程====================

    #完成两次翻牌、三方结算、计分、启示和换手
    def play_one_turn(self):
        if self.finished() or self.opened:
            raise RuntimeError("当前不能开始新回合")
        player = self.players[self.current]
        player1, player2 = self.players
        witch = self.witch

        #第一张牌展示前记录未知位置
        first = player.choose(self.view(), self.available())
        self.check_position(first)
        witch.start_turn()
        first_value = witch.show(first)
        player1.observe(first, first_value)
        player2.observe(first, first_value)
        self.record(first, first_value)

        #第二次选择使用双方观察第一张牌后的信息
        second = player.choose(self.view(), self.available())
        self.check_position(second)
        second_value = witch.show(second)
        player1.observe(second, second_value)
        player2.observe(second, second_value)
        self.record(second, second_value)

        #按魔女结算前的疲倦状态确定失配关联
        matched = first_value == second_value
        hidden = not matched and not witch.tired
        self.last_revelation = None
        trigger = witch.finish_turn(first, second, matched)
        player1.finish_turn(first, second, matched, hidden)
        player2.finish_turn(first, second, matched, hidden)

        #命运牌只改变分值，终局不再启示和换手
        if matched:
            self.active -= 1
            self.scores[self.current] += self.destiny_score if first_value in self.destiny else 1
        self.opened.clear()
        if self.finished():
            return matched

        #启示不占用下一回合的翻牌次数
        if trigger:
            position = witch.reveal_random()
            if position is not None:
                value = witch.show(position)
                player1.observe(position, value)
                player2.observe(position, value)
                self.last_revelation = (position, value)

        #配对成功与失败均切换行动方
        self.current = 1-self.current
        self.round += 1
        return matched

    #连续运行至终局，测试时可以限制回合数
    def run(self, max_turns = None):
        while not self.finished():
            if max_turns is not None and self.round > max_turns:
                raise TimeoutError("达到测试回合上限")
            self.play_one_turn()
        return self.winner()

#====================控制台对局====================

#在下一次选牌前输出刚刚公开的牌值
def print_card(position, value):
    print(f"位置{position} 翻出{value}")

#逐回合显示双方得分、疲倦状态和启示
def console(game):
    if game.destiny:
        print(f"命运牌 {game.destiny}, 每对 {game.destiny_score} 分")
    previous = game.report
    game.report = print_card
    try:
        while not game.finished():
            witch = game.witch
            if witch.exhausted:
                phase = "永久疲倦"
            elif witch.tired:
                phase = f"疲倦剩余{witch.rest}回合"
            else:
                phase = f"亢奋 {witch.fatigue}/{witch.limit} 启示点{witch.revelation}"
            print(f"第{game.round}回合 玩家{game.current+1} {phase}")

            #执行完整回合并展示结果
            matched = game.play_one_turn()
            print("配对成功" if matched else "配对失败", game.scores)
            if game.last_revelation:
                position, value = game.last_revelation
                print(f"启示 位置{position} 牌值{value}")
    finally:
        game.report = previous

    #输出最终结果
    winner = game.winner()
    print("平局" if winner is None else f"玩家{winner+1}获胜")
    return winner

#====================控制台入口====================

if __name__ == "__main__":
    console(RaceGame.create(12, 2, 114, player1 = "io"))