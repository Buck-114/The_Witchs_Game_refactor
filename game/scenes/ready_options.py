from modes.classic.tarot_player import PlayerSetup
from modes.classic.tarot_witch import WitchSetup
from modes.classic.tarot_duel import DuelSetup
from modes.tarot_race.ui import RaceSetup
from modes.fate_battle.ui import FateSetup

#====================玩法入口====================

#本地玩法注册及显示顺序
SETUPS = {
    "tarot_player": PlayerSetup,
    "tarot_witch": WitchSetup,
    "tarot_duel": DuelSetup,
    "tarot_race": RaceSetup,
    "fate_battle": FateSetup
}

#联机大厅玩法映射
ONLINE_MODES = {
    "duel": "tarot_duel",
    "race": "tarot_race",
    "fate": "fate_battle"
}

#各入口允许选择的玩法
GROUPS = {
    "local": tuple(SETUPS),
    "online": tuple(ONLINE_MODES.values())
}