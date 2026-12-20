#====================初始测试参数====================

PAIRS = 22
MAX_HP = 20
MAX_SHIELD = 5
INITIAL_DUST = 1
MAX_DUST = 6
ROUND_DUST = 2
CHAIN_START = 4
SWAP_RATE = 0.5

#====================星尘技能====================

PEEK_COST = 1
HEAL_COST = 2
HEAL_AMOUNT = 2
SHUFFLE_COST = 2

#====================牌位与裁判====================

SLOTS = ("过去", "现在", "未来")
UPRIGHT = (2, 1, 1)
REVERSED = (4, 2, 2)
LIFE_COST = (1, 2, 0)
ATTACK = 1
JUDGMENT = 2
SACRIFICE_DAMAGE = 2
SHIELD_REFUND = 2

#根据内部牌值返回对应的正位牌位编号
def home(value):
    return 0 if value <= 7 else 1 if value <= 15 else 2