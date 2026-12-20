from dataclasses import dataclass
from . import effect

#====================特殊三牌阵====================

@dataclass(frozen = True)
class Combo:
    name: str
    damage: int
    heal: int = 0
    shield_break: int = 0

#使用内部牌值，牌阵只看三张实体牌的组合
COMBOS = {
    (1, 11, 22): Combo("命运轮回", 2),
    (14, 16, 17): Combo("末日降临", 1, shield_break = 2),
    (18, 19, 20): Combo("日月星辰", 1, heal = 2)
}

#====================牌阵识别与结算====================

#允许界面查询未完成的牌阵，不改变对局状态
def match(slots):
    if len(slots) != 3 or None in slots:
        return None
    return COMBOS.get(tuple(sorted(slots)))

#裁判前处理回复与破盾，返回本次群攻的额外伤害
def resolve(player, targets):
    combo = match(player.slots)
    if combo is None:
        return 0
    if combo.heal:
        effect.apply_resource(player, "治疗", combo.heal)
    if combo.shield_break:
        for target in targets:
            effect.apply_resource(target, "破盾", combo.shield_break)
    return combo.damage