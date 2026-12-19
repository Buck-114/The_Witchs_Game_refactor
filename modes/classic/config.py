#====================玩家难度====================

#记忆参数依次为P槽数量、D槽数量、短期记忆期限和遗忘概率
#classic使用完全记忆Case贪心，graph使用完全记忆图贪心
PLAYER_DIFFICULTY = {
    "single": {
        1: (2, 0, 0, 0),
        2: (2, 0, 1, 0.5),
        3: (2, 0, 1, 0),
        4: (4, 0, 0, 0),
        5: "classic"
    },
    "full": {
        1: (2, 0, 0, 0),
        2: (2, 1, 1, 0),
        3: (4, 1, 1, 0),
        4: "classic",
        5: "graph"
    }
}

#====================魔女难度====================

#plain的参数为回合结束后的交换概率，greedy的参数为随机展示来源的概率
WITCH_DIFFICULTY = {
    1: ("plain", 0),
    2: ("plain", 0.5),
    3: ("greedy", 0.5),
    4: ("greedy", 0.2),
    5: ("greedy", 0)
}

#====================难度查询====================

#将界面下标转换为策略表中的难度等级
def difficulty(mode, level):
    if mode not in PLAYER_DIFFICULTY:
        raise ValueError("非法游戏目标")
    if level not in range(5):
        raise ValueError("难度超出范围")
    rank = level+1
    return PLAYER_DIFFICULTY[mode][rank], WITCH_DIFFICULTY[rank]