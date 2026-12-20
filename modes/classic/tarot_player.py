from game.scenes.table import memory
from ..setup import Setup
from .pair import PairTable, DIFFICULTIES

#====================玩家配对====================

class PlayerSetup(Setup):
    title = "塔罗配对 · 玩家"

    #设置玩家配对规则和魔女难度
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
            4, 
            unit = " 对"
        )
        self.add(
            "obs_time", 
            "观察时间", 
            (0.1, 0.3, 0.5, 1, 2, 3, 5, 10), 
            2, 
            unit = " 秒"
        )
        self.add(
            "strict", 
            "计时方式", 
            (False, True), 
            False, 
            ("标准", "严格"), 
            cycle = True
        )
        self.add(
            "deck", 
            "牌面样式", 
            (0, 1), 
            0, 
            ("简化牌组", "塔罗牌组"), 
            cycle = True
        )
        self.add(
            "difficulty", 
            "魔女难度", 
            range(5), 
            4, 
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

    #创建玩家牌桌
    def create(self, app, previous, config):
        return PlayerTable(app, previous, config)

#====================玩家牌桌====================

class PlayerTable(PairTable):
    title = PlayerSetup.title
    human_witch = False

    #提示当前操作
    def prompt(self):
        if self.state == "wait":
            return "魔女正在思考"
        return "请选择第二张牌" if self.hand else "请选择第一张牌"

    #仅显示玩家已经掌握的牌值
    def hints(self, position):
        if not self.assist:
            return {}
        offset = int(bool(self.config.get("deck")))
        return {"mark": memory(self.known, position, offset)}