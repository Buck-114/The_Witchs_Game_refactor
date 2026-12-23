from . import config as rules

#====================大阿卡纳====================

WHEEL = 11
WORLD = 22

#每行依次为牌名、正位操作、逆位操作，内部牌值比塔罗编号大一
CARDS = {
    1: ("愚者", (("追加", 1),), (("支付", 2), ("追加", 2))),
    2: ("魔术师", (("星尘", 2),), (("支付", 1), ("星尘", 4))),
    3: ("女祭司", (("窥视", 2),), (("敌方星尘", 1), ("窥视", 4))),
    4: ("皇后", (("治疗", 2),), (("敌方治疗", 1), ("治疗", 4))),
    5: ("皇帝", (("护盾", 2),), (("支付", 1), ("护盾", 5))),
    6: ("教皇", (("治疗", 1), ("星尘", 1)), (("敌方星尘", 1), ("治疗", 3), ("星尘", 2))),
    7: ("恋人", (("治疗", 1), ("护盾", 1)), (("敌方护盾", 1), ("治疗", 2), ("护盾", 3))),
    8: ("战车", (("单攻", 2),), (("支付", 2), ("单攻", 4))),
    9: ("力量", (("增伤", 1),), (("支付", 2), ("增伤", 3))),
    10: ("隐者", (("窥视", 1), ("护盾", 1)), (("支付", 1), ("窥视", 2), ("护盾", 2))),
    11: ("命运之轮", (), ()),
    12: ("正义", (("破盾", 2), ("单攻", 1)), (("支付", 1), ("破盾", 5), ("单攻", 2))),
    13: ("倒吊人", (("窥视", 1), ("星尘", 1)), (("支付", 2), ("追加", 1), ("星尘", 2))),
    14: ("死神", (("敌方失血", 1),), (("全体失血", 2),)),
    15: ("节制", (("治疗", 1), ("窥视", 1)), (("敌方治疗", 1), ("治疗", 3), ("窥视", 2))),
    16: ("恶魔", (("削尘", 1), ("星尘", 1)), (("支付", 2), ("削尘", 3), ("增伤", 2))),
    17: ("塔", (("群体破盾", 2),), (("全体破盾", 5), ("群攻", 1))),
    18: ("星星", (("星尘", 1), ("护盾", 1)), (("敌方星尘", 1), ("星尘", 3), ("护盾", 2))),
    19: ("月亮", (("窥视", 2), ("星尘", 1)), (("洗牌", 1), ("窥视", 3))),
    20: ("太阳", (("群攻", 1),), (("支付", 2), ("群攻", 2))),
    21: ("审判", (("增伤", 1), ("护盾", 1)), (("敌方护盾", 1), ("增伤", 3))),
    22: ("世界", (), ())
}

#====================效果查询====================

#返回指定方向的基础操作
def operations(value, upright):
    return CARDS[value][1 if upright else 2]

#检查生命代价，失血属于结算结果，允许致死
def allowed(player, value, upright):
    cost = sum(amount for name, amount in operations(value, upright) if name == "支付")
    return player.hp > cost

#从可支付的同方向效果中等概率抽取，禁止递归
def draw(game, player, upright):
    pool = [(value, upright) for value in CARDS
            if value not in (WHEEL, WORLD) and allowed(player, value, upright)]
    return game.witch.effect_rng.choice(pool)

#====================基础操作====================

#对单个角色应用资源变化
def apply_resource(target, name, amount):
    if name == "支付":
        target.pay_hp(amount)
    elif name == "失血":
        target.hp = max(0, target.hp-amount)
    elif name == "治疗":
        target.hp = min(rules.MAX_HP, target.hp+amount)
    elif name == "护盾":
        target.gain_shield(amount)
    elif name == "星尘":
        target.gain_dust(amount)
    elif name == "追加":
        target.extra += amount
    elif name == "窥视":
        target.peeks += amount
    elif name == "增伤":
        target.bonus += amount
    elif name == "破盾":
        target.shield = max(0, target.shield-amount)
    elif name == "削尘":
        target.dust = max(0, target.dust-amount)
    else:
        raise ValueError(f"未知操作 {name}")

#同一张牌的单体操作共用目标，群体失血按同一份存活名单执行
def execute(game, player, value, upright):
    steps = operations(value, upright)
    seats = game.living(player.seat)
    opponents = [game.players[seat] for seat in seats]
    target = None
    if seats and any(name in ("单攻", "破盾", "削尘") for name, amount in steps):
        game.notify("特效目标", value, upright)
        seat = player.choose("目标", seats, game.view())
        target = game.players[seat]

    #记录实际复制的牌和目标，不记录隐藏牌序
    game.effect_log.append((game.turn, player.seat, value, upright,
                            target.seat if target is not None else None))
    for name, amount in steps:
        if name == "洗牌":
            game.witch.shuffle(game.players)
        elif name == "群攻":
            if opponents:
                player.attack(opponents, amount)
        elif name in ("单攻", "破盾", "削尘"):
            if target is None:
                continue
            if name == "单攻":
                player.attack([target], amount)
            else:
                apply_resource(target, name, amount)
        elif name.startswith(("全体", "敌方", "群体")):
            targets = opponents+[player] if name.startswith("全体") else opponents
            for recipient in targets:
                apply_resource(recipient, name[2:], amount)
        else:
            apply_resource(player, name, amount)

#====================卡牌结算====================

#先确认逆位，再抽取效果，复制时不重复询问或发放牌位奖励
def resolve(game, player, value, upright):
    if not allowed(player, value, upright):
        return
    if not upright and not player.choose("逆位特效", (False, True), game.view()):
        return

    #世界逆位先执行正位，再执行逆位，即使正位已击败最后一名对手
    if value == WHEEL:
        effects = [draw(game, player, upright)]
    elif value == WORLD:
        effects = [draw(game, player, True), draw(game, player, False)]
        if upright:
            effects = [player.choose("世界", effects, game.view())]
    else:
        effects = [(value, upright)]

    #正位效果不会降低自身生命，因此已抽取的逆位仍可支付
    for card, direction in effects:
        execute(game, player, card, direction)
        game.notify("塔罗", *game.effect_log[-1][2:])