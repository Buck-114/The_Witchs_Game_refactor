from bisect import insort
from ..common import Player, State
from ..rng import RNG
from .algorithms.greedy import player_candidates

#====================玩家基类====================

class ClassicPlayerState(State):
    mode = "player"

class ClassicPlayer(Player):
    #由具体玩家决定如何选牌
    def choose(self, candidates, first = None):
        raise NotImplementedError

    #选择第一张牌
    def choose_first(self, candidates):
        return self.choose(candidates)

    #第一张牌的牌值已经写入玩家记忆
    def choose_second(self, position_first, value_first, candidates):
        return self.choose(candidates, position_first)

#====================控制台玩家====================

class ClassicIOPlayer(ClassicPlayer):
    #反复读取输入直到位置合法
    def choose(self, candidates, first = None):
        if not candidates:
            raise ValueError("没有可选位置")
        label = "第一张" if first is None else "第二张"
        while True:
            try:
                position = int(input(f"请选择{label}牌 {candidates} "))
            except ValueError:
                print("请输入整数")
                continue
            if position in candidates:
                return position
            print("该位置不可选")

    #记录并显示第一张牌
    def observe_first(self, position_first, value_first):
        super().observe_first(position_first, value_first)
        print(f"位置{position_first}的牌值为{value_first}")

    #记录并显示第二张牌
    def observe_second(self, position_first, position_second, value_second):
        super().observe_second(position_first, position_second, value_second)
        print(f"位置{position_second}的牌值为{value_second}")

    #移除匹配的牌并显示结果
    def finish_turn(self, position_first, position_second, matched):
        super().finish_turn(position_first, position_second, matched)
        print("配对成功" if matched else "配对失败")

#====================界面玩家====================

class ClassicUIPlayer(ClassicPlayer):
    #允许牌桌创建后再绑定交互接口
    def __init__(self, state, mode, ui = None):
        super().__init__(state, mode)
        self.ui = ui

    #等待界面返回本次选择的位置
    def choose(self, candidates, first = None):
        if self.ui is None:
            raise RuntimeError("尚未绑定玩家界面")
        if not candidates:
            raise ValueError("没有可选位置")
        position = self.ui.choose(tuple(candidates))
        if type(position) is not int or position not in candidates:
            raise ValueError("界面返回了非法位置")
        return position

    #同步记忆后通知界面展示第一张牌
    def observe_first(self, position_first, value_first):
        super().observe_first(position_first, value_first)
        if self.ui is not None:
            self.ui.observe(position_first, value_first)

    #同步记忆后通知界面展示第二张牌
    def observe_second(self, position_first, position_second, value_second):
        super().observe_second(position_first, position_second, value_second)
        if self.ui is not None:
            self.ui.observe(position_second, value_second)

    #等待界面完成观察和收牌动画再移除卡牌
    def finish_turn(self, position_first, position_second, matched):
        if self.ui is not None:
            self.ui.finish_turn(position_first, position_second, matched)
        super().finish_turn(position_first, position_second, matched)

#====================未知位置探索====================

class Explore:
    #保存独立的探索顺序
    def __init__(self, size, rng):
        self.size = 2*size
        self.rng = rng
        self.positions = []

    #沿随机排列寻找合法位置，耗尽后重新排列
    def choose(self, candidates):
        available = set(candidates)
        if not available or min(available) < 1 or max(available) > self.size:
            raise ValueError("探索候选位置无效")
        while True:
            if not self.positions:
                self.positions = self.rng.permutation(self.size)
            position = self.positions.pop()
            if position in available:
                return position

#====================有限记忆====================

class Forget:
    #初始化长期记忆槽和短期记忆期限
    def __init__(self, size, *, P_slots, D_slots, limit, probability):
        if not 0 <= P_slots <= 2*size or not 0 <= D_slots <= 2*size:
            raise ValueError("记忆槽数量非法")
        if limit < 0 or not 0 <= probability <= 1:
            raise ValueError("遗忘参数非法")
        self.size = size
        self.P_slots = P_slots
        self.D_slots = D_slots
        self.limit = limit
        self.probability = probability
        self.rng = None

        #按位置记录记忆状态，按插入顺序分配记忆槽
        self.memories = [False]*(2*size+1)
        self.types = [None]*(2*size+1)
        self.times = [0]*(2*size+1)
        self.refreshed = set()
        self.order = {}
        self.recent = []
        self.p_memory = set()
        self.d_memory = set()

    #刷新位置的记忆期限
    def remember(self, position):
        if not self.memories[position]:
            self.types[position] = "short"
            self.order[position] = None
        self.memories[position] = True
        self.times[position] = 0
        self.refreshed.add(position)

    #清除位置的记忆和槽位占用
    def discard(self, position):
        if position in self.recent:
            self.recent.remove(position)
        self.order.pop(position, None)
        self.p_memory.discard(position)
        self.d_memory.discard(position)
        self.refreshed.discard(position)
        self.memories[position] = False
        self.types[position] = None
        self.times[position] = 0

    #保留已有P槽，优先将最近确定的位置放入D槽
    def assign_slots(self, state):
        known = {position for position in self.order if state.par[position] > 0}
        determined = {position for position in known if state.par[position] == position}
        self.p_memory &= known
        self.recent = [position for position in self.recent if position in determined]
        for position in self.order:
            if position in determined and position not in self.recent:
                self.recent.append(position)

        #从最近确定的位置开始分配D槽
        candidates = [position for position in reversed(self.recent) if position not in self.p_memory]
        self.d_memory = set(candidates[:self.D_slots])

        #按记忆顺序填补空余P槽
        for position in self.order:
            if len(self.p_memory) >= self.P_slots:
                break
            if position in known and position not in self.d_memory:
                self.p_memory.add(position)
        protected = self.p_memory | self.d_memory
        for position in known:
            self.types[position] = "long" if position in protected else "short"

    #仅对本回合没有刷新的短期记忆执行遗忘
    def age_memory(self):
        for position in range(1, 2*self.size+1):
            if self.types[position] != "short" or position in self.refreshed:
                continue
            self.times[position] += 1
            if self.times[position] > self.limit:
                self.discard(position)
            elif self.probability and self.rng.random() < self.probability:
                self.discard(position)

#====================自动玩家====================

class ClassicAgentPlayer(ClassicPlayer):
    #绑定可选的遗忘模型
    def __init__(self, state, mode, forget = None):
        super().__init__(state, mode)
        self.forget = forget
        if forget is not None:
            if forget.size != self.size:
                raise ValueError("记忆模型与牌组大小不一致")
            self.remember_known()
            forget.assign_slots(state)
            forget.refreshed.clear()

    #将新推断出的位置加入记忆
    def remember_known(self):
        if self.forget is None:
            return
        for position in self.state.active_positions():
            if self.state.par[position] > 0 and not self.forget.memories[position]:
                self.forget.remember(position)

    #刷新翻开位置及观察前与其关联的位置
    def refresh(self, position, partner):
        if self.forget is None:
            return
        self.forget.remember(position)
        if partner > 0 and partner != position:
            self.forget.remember(partner)
        self.remember_known()

    #观察第一张牌并刷新关联记忆
    def observe_first(self, position_first, value_first):
        partner = self.state.par[position_first]
        super().observe_first(position_first, value_first)
        self.refresh(position_first, partner)

    #观察第二张牌并刷新关联记忆
    def observe_second(self, position_first, position_second, value_second):
        partner = self.state.par[position_second]
        super().observe_second(position_first, position_second, value_second)
        self.refresh(position_second, partner)

    #同时遗忘关联位置并归还对应牌值
    def forget_group(self, position):
        partner = self.state.par[position]
        if self.forget is None or partner <= 0:
            return
        positions = (position,) if partner == position else (position, partner)
        for target in positions:
            insort(self.state.unused, self.state.val[target])
            self.state.val[target] = 0
            self.state.par[target] = 0
            self.forget.discard(target)

    #清除过期信息后重新推断剩余牌面
    def update_memory(self):
        if self.forget is None:
            return
        for position in self.state.active_positions():
            if self.state.par[position] > 0 and not self.forget.memories[position]:
                self.forget_group(position)
        self.state.complete()
        self.remember_known()

    #移除匹配位置及其记忆
    def remove(self, position_first, position_second):
        super().remove(position_first, position_second)
        if self.forget is not None:
            self.forget.discard(position_first)
            self.forget.discard(position_second)

    #先结算配对，再分配记忆槽并执行遗忘
    def finish_turn(self, position_first, position_second, matched):
        super().finish_turn(position_first, position_second, matched)
        if self.forget is None:
            return
        self.forget.assign_slots(self.state)
        self.forget.age_memory()
        self.update_memory()
        self.forget.refreshed.clear()

#====================Case贪心玩家====================

class ClassicGreedyPlayer(ClassicAgentPlayer):
    strategy = "classic"

    #分别初始化决策、探索和遗忘的随机源
    def __init__(self, state, mode, forget = None, *, seed = None):
        super().__init__(state, mode, forget)
        root = RNG(seed)
        self.seed = root.seed
        self.rng = root.fork("player")
        self.explore = Explore(state.size, root.fork("explore"))
        if forget is not None:
            forget.rng = root.fork("forget")
        self.case = ""
        self.positions = ()

    #刷新本次决策使用的牌值及其关联位置
    def refresh_case(self):
        if self.forget is None:
            return
        values = {self.state.val[position] for position in self.positions}
        for position in self.state.active_positions():
            partner = self.state.par[position]
            if partner > 0 and self.state.val[position] in values:
                self.forget.remember(position)
                if partner != position:
                    self.forget.remember(partner)

    #根据策略探索未知位置或从合法候选组中选择
    def choose(self, candidates, first = None):
        self.case, groups = player_candidates(self.state, self.strategy, first)
        if groups is None:
            unknown = tuple(position for position in candidates if self.state.par[position] == 0)
            self.positions = (self.explore.choose(unknown),)
            return self.positions[0]

        #保留候选组的原始顺序以复现随机结果
        available = set(candidates)
        legal = tuple(group for group in groups if group[0] in available)
        if not legal:
            raise ValueError(f"不存在合法候选位置 {self.case}")
        self.positions = self.rng.choice(legal)
        self.refresh_case()
        return self.positions[0]

#====================图贪心玩家====================

class ClassicGraphPlayer(ClassicGreedyPlayer):
    strategy = "graph"

    #图贪心使用完全配对和完整记忆
    def __init__(self, state, *, seed = None):
        super().__init__(state, "full", seed = seed)

#====================创建玩家====================

#根据角色名称或记忆参数创建玩家
def create_player(state, mode, params = "classic", seed = None, *, ui = None):
    if params == "io":
        return ClassicIOPlayer(state, mode)
    if params == "ui":
        return ClassicUIPlayer(state, mode, ui)
    if params == "graph":
        if mode != "full":
            raise ValueError("图贪心仅支持完全配对")
        return ClassicGraphPlayer(state, seed = seed)
    if params == "classic":
        return ClassicGreedyPlayer(state, mode, seed = seed)

    #有限记忆玩家沿用Case贪心，槽位数不超过牌数
    if not isinstance(params, tuple) or len(params) != 4:
        raise ValueError("非法玩家策略")
    p_slots, d_slots, limit, probability = params
    forget = Forget(
        state.size,
        P_slots = min(p_slots, 2*state.size),
        D_slots = min(d_slots, 2*state.size),
        limit = limit,
        probability = probability
    )
    return ClassicGreedyPlayer(state, mode, forget, seed = seed)