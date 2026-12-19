from hashlib import blake2s
from secrets import randbits

#====================对局随机源====================

class RNG:
    MOD = 2147483647
    MUL = 48271

    #保留原始种子，将内部状态映射到一至模数减一
    def __init__(self, seed = None):
        self.seed = randbits(64) if seed is None else seed
        self.state = (self.seed-1)%(self.MOD-1)+1

    #使用原始种子和分支名称派生随机源，不消耗父序列
    def fork(self, name):
        data = f"{self.seed}:{name}".encode("utf-8")

        seed = int.from_bytes(
            blake2s(data).digest(),
            "big"
        )

        return RNG(seed)

    #====================基础随机====================

    #推进一次状态并返回正整数
    def next(self):
        self.state = self.state*self.MUL%self.MOD
        return self.state

    #返回大于等于零且小于一的浮点数
    def random(self):
        return (self.next()-1)/(self.MOD-1)

    #从零至n-1等概率取一个整数
    def randrange(self, n):
        if not 0 < n < self.MOD:
            raise ValueError("随机范围超出限制")

        #舍弃末尾不足一组的取值，避免直接取模产生偏差
        limit = (self.MOD-1)//n*n

        while True:
            value = self.next()-1

            if value < limit:
                return value%n

    #====================序列随机====================

    #从非空序列中随机选择一个元素
    def choice(self, values):
        if not values:
            raise IndexError("候选集合为空")

        return values[self.randrange(len(values))]

    #从后向前原地洗牌
    def shuffle(self, values):
        for end in range(len(values)-1, 0, -1):
            index = self.randrange(end+1)

            values[end], values[index] = (
                values[index],
                values[end]
            )

    #生成从一开始编号的随机排列
    def permutation(self, size):
        positions = list(range(1, size+1))

        self.shuffle(positions)

        return positions