from copy import copy

#====================公共牌桌状态====================

class State:
    mode = None

    #初始化牌值、关联位置和当前视角的未知牌池
    def __init__(self, size, values = None, partners = None):
        self.size = size
        length = 2*size+1

        #初始化牌值及关联关系
        self.val = (
            [0]*length
            if values is None else list(values)
        )

        self.par = (
            [0]*length
            if partners is None else list(partners)
        )

        #下标零仅作占位，未知位置即使保存真实牌值也不扣除
        self.unused = [
            value
            for value in range(1, size+1)
            for _ in range(2)
        ]

        for position in self.positions():
            value = self.val[position]

            if self.par[position] != 0 and value > 0:
                self.unused.remove(value)

    #复制当前状态，三个可变列表分别独立保存
    def copy(self):
        state = copy(self)

        state.val = self.val.copy()
        state.par = self.par.copy()
        state.unused = self.unused.copy()

        return state

    #====================位置查询====================

    #按编号遍历全部位置，包括已移除位置
    def positions(self):
        return range(1, 2*self.size+1)

    #区分已移除、未知、确定和关联四种状态
    def status_at(self, position):
        partner = self.par[position]

        if partner == -1:
            return "R"
        if partner == 0:
            return "U"
        if partner == position:
            return "D"

        return "P"

    #返回尚未移除的位置
    def active_positions(self):
        return tuple(
            position
            for position in self.positions()
            if self.par[position] != -1
        )

    #按公开状态筛选位置
    def status_positions(self, status):
        return tuple(
            position
            for position in self.positions()
            if self.status_at(position) == status
        )

    #按存储的牌值查询，保留已移除位置
    def value_positions(self, value):
        return tuple(
            position
            for position in self.positions()
            if self.val[position] == value
        )

    #每组关联只返回编号较小的一端及其伙伴
    def pairs(self):
        return tuple(
            (position, self.par[position])
            for position in self.positions()
            if self.par[position] > position
        )

    #按关联关系返回等价来源，目标位置排在关联伙伴之前
    def equiv_positions(self, position):
        partner = self.par[position]

        #已移除位置
        if partner == -1:
            return ()

        #未知位置
        if partner == 0:
            return self.status_positions("U")

        #确定位置
        if partner == position:
            return (position,)

        #关联位置
        return (position, partner)

    #====================关联与补全====================

    #将两个已知且没有其他关联的位置互相关联
    def link(self, first, second):
        self.par[first] = second
        self.par[second] = first

    #剩余一张或两张未知牌时补全可推断的信息
    def complete(self):
        count = len(self.unused)

        if count not in (1, 2):
            return

        #检查未知牌池与未知位置是否一致
        unknown = self.status_positions("U")

        if len(unknown) != count:
            raise ValueError("未知位置数量与未知牌池不一致")

        #玩家按牌池顺序记录候选值，魔女保留真实顺序
        if self.mode != "witch":
            for position, value in zip(unknown, self.unused):
                self.val[position] = value

        #异值只知道两张牌的组合，同值可以分别确定
        if count == 2 and self.unused[0] != self.unused[1]:
            self.link(*unknown)
        else:
            for position in unknown:
                self.par[position] = position

        self.unused.clear()

    #====================翻牌更新====================

    #公开一张牌并解除原关联，补全时机由调用方决定
    def expose(self, position, value):
        partner = self.par[position]

        if partner == -1:
            raise ValueError("不能翻开已移除位置")

        #未知牌扣除一份对应牌值
        if partner == 0:
            self.unused.remove(value)

        #关联牌根据实际展示结果确定另一端
        elif partner != position:
            if self.val[partner] == value:
                self.val[partner] = self.val[position]

            self.par[partner] = partner

        #记录实际展示结果
        self.val[position] = value
        self.par[position] = position

    #经典配对展示第一张牌后立即补全
    def update_first(self, position_first, value_first):
        self.expose(position_first, value_first)
        self.complete()

    #经典配对展示第二张牌后建立本回合关联
    def update_second(
        self,
        position_first,
        position_second,
        value_second
    ):
        self.expose(position_second, value_second)
        self.link(position_first, position_second)
        self.complete()

    #====================配对移除====================

    #配对成功后移除两个位置，保留牌值记录
    def remove(self, position_first, position_second):
        self.par[position_first] = -1
        self.par[position_second] = -1

#====================公共角色====================

class Role:
    #绑定角色自己的牌桌和游戏目标
    def __init__(self, state, mode):
        self.state = state
        self.size = state.size
        self.mode = mode

    #从当前角色的牌桌移除一对牌
    def remove(self, position_first, position_second):
        self.state.remove(
            position_first,
            position_second
        )

    #默认只在配对成功时移除卡牌
    def finish_turn(
        self,
        position_first,
        position_second,
        matched
    ):
        if matched:
            self.remove(
                position_first,
                position_second
            )

#====================玩家接口====================

class Player(Role):
    #在合法位置中选择第一张牌
    def choose_first(self, candidates):
        raise NotImplementedError

    #根据首张牌的展示结果选择第二张牌
    def choose_second(
        self,
        position_first,
        value_first,
        candidates
    ):
        raise NotImplementedError

    #====================观察====================

    #同步首张牌的公开信息
    def observe_first(self, position_first, value_first):
        self.state.update_first(
            position_first,
            value_first
        )

    #同步第二张牌的公开信息
    def observe_second(
        self,
        position_first,
        position_second,
        value_second
    ):
        self.state.update_second(
            position_first,
            position_second,
            value_second
        )

#====================魔女接口====================

class Witch(Role):
    #读取真实牌桌上指定位置的牌值
    def show(self, position):
        return self.state.val[position]

    #从合法来源中决定第一张牌的展示结果
    def show_first(self, position_first, candidates):
        raise NotImplementedError

    #从合法来源中决定第二张牌的展示结果
    def show_second(
        self,
        position_first,
        position_second,
        candidates
    ):
        raise NotImplementedError