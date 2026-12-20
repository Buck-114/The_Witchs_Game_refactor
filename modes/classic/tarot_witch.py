from ..setup import Setup
from .pair import PairTable, DIFFICULTIES

#====================魔女配对====================

class WitchSetup(Setup):
    title = "塔罗配对 · 魔女"

    #设置魔女反应时间和玩家难度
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
            "reaction",
            "反应时间",
            (1, 2, 3, 5, 10, 20, 30),
            3,
            unit = " 秒"
        )

        self.add(
            "difficulty",
            "玩家难度",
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

    #创建魔女牌桌
    def create(self, app, previous, config):
        return WitchTable(app, previous, config)

#====================魔女牌桌====================

class WitchTable(PairTable):
    title = WitchSetup.title
    human_witch = True

    #显示当前操作提示
    def prompt(self):
        return "点击换牌，超时保留原牌"

    #显示真实牌值和玩家记忆中的关联
    def hints(self, position):
        hints = {
            "mark": str(self.board.val[position]),
            "dim": (
                self.state == "swap"
                and position not in self.choices
            )
        }

        if self.assist:
            hints["header"] = str(position)
            partner = self.known.par[position]

            if partner > 0:
                hints["footer"] = (
                    "确定"
                    if partner == position
                    else f"配 {partner}"
                )

        return hints