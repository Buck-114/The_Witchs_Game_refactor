from ..setup import Setup

#====================命运对战====================

class FateSetup(Setup):
    title = "命运对战"

    #本地固定一个真人，其余席位分别选择难度
    def options(self):
        #卡牌对数
        self.add(
            "n",
            "卡牌对数",
            (8, 9, 12, 15, 18, 20, 22),
            22,
            unit = " 对"
        )

        #观察时间
        self.add(
            "obs_time",
            "观察时间",
            (0.1, 0.3, 0.5, 1, 2, 3, 5, 10),
            2,
            unit = " 秒"
        )

        #本地席位及人机配置
        if not self.online:
            self.add(
                "players",
                "总席位数",
                (2, 3, 4),
                2,
                unit = " 人"
            )

            for index in range(self.values["players"]-1):
                self.add(
                    f"bot{index}",
                    f"人机 {index+1} 难度",
                    range(4),
                    2,
                    ("简单", "普通", "困难", "地狱")
                )

        #辅助记忆
        self.add(
            "assist",
            "辅助记忆",
            (False, True),
            False,
            ("关闭", "开启"),
            cycle = True
        )

    #将有效席位的难度按顺序导出
    def export(self):
        result = super().export()

        if not self.online:
            result["bots"] = [
                result.pop(f"bot{i}")
                for i in range(result["players"]-1)
            ]

        return result