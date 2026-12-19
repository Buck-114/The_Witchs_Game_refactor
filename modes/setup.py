#====================准备选项====================

class Setup:
    #保存入口及当前玩法的独立配置
    def __init__(self, online):
        self.online = online
        self.values = {}
        self.refresh()

    #添加一行选项并校正无效值
    def add(
        self,
        key,
        title,
        choices,
        default,
        labels = None,
        unit = "",
        cycle = False
    ):
        #生成选项显示文本
        if labels is None:
            labels = tuple(
                f"{value:g}{unit}"
                for value in choices
            )

        #补充初始值或修正越界值
        if self.values.get(key) not in choices:
            self.values[key] = default

        self.rows.append(
            (key, title, choices, labels, cycle)
        )

    #根据当前配置重建可见选项
    def refresh(self):
        self.rows = []
        self.options()

    #由具体玩法声明选项
    def options(self):
        raise NotImplementedError

    #调整选项并更新依赖它的其他选项
    def adjust(self, index, delta):
        key, _, choices, _, cycle = self.rows[index]
        old = self.values[key]
        target = choices.index(old)+delta

        #循环选项或限制取值范围
        if cycle:
            target %= len(choices)
        else:
            target = max(0, min(len(choices)-1, target))

        #同步配置
        self.values[key] = choices[target]
        self.changed(key, old)
        self.refresh()

    #供玩法处理联动配置
    def changed(self, key, old):
        pass

    #只导出当前显示的配置项
    def export(self):
        return {
            key: self.values[key]
            for key, *_ in self.rows
        }

    #未实现的玩法暂不创建牌桌
    def create(self, app, previous, config):
        return None