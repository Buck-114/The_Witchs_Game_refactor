# 魔女的游戏 · The Witch’s Game

项目仓库：https://github.com/Buck-114/The_Witchs_Game

开发语言：Python

图形框架：pygame-ce

本文件用于项目开发交接、跨对话协作及长期代码规范维护。

后续参与开发的AI应当在开始修改代码之前阅读本文件，遵循已经确定的架构、代码风格和交付方式，避免多轮对话导致代码结构与实现风格不一致。

原仓库中的详细游戏规则、数学推导、算法研究及实验记录仍然具有参考价值，应当保留。

---

# 一、AI协作通用要求

## 1.1 开发环境

项目正在新文件夹中进行结构化重构。

原仓库中可能存在尚未完成迁移的代码、资源、算法和测试文件。新目录与原仓库的文件结构可能不同。

后续开发需要遵循以下要求。

1. 使用中文进行交流和编写代码注释。
2. 开始工作前查看当前仓库及相关文件。
3. 涉及最新仓库时，核对实际远端分支及提交版本。
4. 不依赖已经过时的对话记忆猜测当前代码。
5. 优先沿用已经完成重构的结构和接口。
6. 修改文件前检查其调用方、依赖文件和已有实现。
7. 不重复创建已有功能。
8. 用户提出的新要求优先于本文件中的旧约定。
9. 用户说“继续”时，承接上一轮正在进行的工作。
10. 已经确定的设计无需每轮重新讨论。

如果原仓库、新目录和README中的描述存在差异，应当明确区分旧实现、当前实现及目标结构。

涉及尚未确定的游戏规则、胜负条件或者重大架构调整时，应当先向用户确认。

## 1.2 代码交付方式

用户无法下载对话中的附件。

所有代码修改必须直接在对话中以完整代码块提供。

具体要求如下。

1. 不使用脚本批量替换现有源代码。
2. 不提供仅包含局部修改的补丁。
3. 不要求用户自行寻找某几行进行替换。
4. 不使用“其余内容保持不变”省略文件内容。
5. 新增文件和修改文件均提供完整文件内容。
6. 每个文件单独标明相对路径。
7. 每轮修改前提供对应的文件树。
8. 文件树中标明新增、修改、删除、迁移和空文件。
9. 空文件也必须出现在文件树中，可以不提供空白代码块。
10. 一轮选择适量文件完成修改，避免一次输出过多导致代码截断。
11. 未实现的模式和模块按照确定的目录结构提前创建占位文件。
12. 新增或修改资源时明确说明资源来源、名称和目标路径。
13. 需要从原仓库迁移的资源应当一并提醒。
14. 不依赖附件、压缩包、临时下载链接交付代码。

推荐交付结构：

```text
一、文件树
二、结构及修改说明
三、各文件完整代码
四、需要迁移的资源
五、运行与验证方法
六、当前进度及后续工作
```

文件已经在AI工作环境中修改的情况下，仍然需要向用户提供完整代码块，供用户迁移至本地目录。

## 1.3 大规模计算

涉及以下工作的脚本由用户在本地运行。

- 大范围状态枚举。
- 大规模随机模拟。
- 精确概率求解。
- 博弈状态遍历。
- 算法性能统计。
- 大规模数据生成。
- 策略数据库生成。
- 大范围算法对拍。

AI负责提供：

- 完整脚本。
- 文件树和保存路径。
- 运行命令。
- 所需依赖。
- 参数说明。
- 输出文件位置。
- 需要用户回传的结果。

用户在本地运行后提交结果，后续对话继续分析。

允许AI自行执行小规模测试、语法检查、接口检查和有限范围的回归验证。

不得将未运行的测试描述为已经通过，不得将预期结果描述为实际计算结果。

## 1.4 重构原则

结构调整应当保持已有功能和实际表现。

未经用户明确要求，不主动修改以下内容。

- 游戏规则。
- 胜负条件。
- 算法策略。
- Bot难度。
- 记忆模型。
- 随机数生成顺序。
- 卡牌布局。
- UI视觉风格。
- 动画效果。
- 动画时间参数。
- 鼠标和键盘操作方式。
- 原有资源。

发现已有实现存在错误时，应当指出具体问题及影响，再进行针对性修复。

重构过程中避免过度抽象。能够通过直接、清晰的代码表达的逻辑，应当优先保持可读性。

---

# 二、代码风格规范

所有新增及重构后的Python文件统一遵循本节要求。

## 2.1 大模块分隔

大模块使用以下形式分隔。

```python
#====================模块名称====================

```

具体格式为：

```text
# + 20个等号 + 模块名称 + 20个等号
```

模块名称与等号之间不添加空格。

分隔行后保留一个空行。

类内部的大模块同样使用该格式，并按照所在层级缩进。

```python
class Game:
    #====================对局状态====================

    #判断对局是否结束
    def finished(self):
        return self.active == 0

    #====================回合流程====================

    #执行一个完整回合
    def play_one_turn(self):
        pass
```

## 2.2 函数注释

所有def前必须使用中文注释说明函数功能。

包括：

- 普通函数。
- 类方法。
- 实例方法。
- 静态方法。
- 构造函数。
- 属性方法。
- 内部函数。
- 测试函数。

有装饰器时，注释放在装饰器之前。

```python
#根据配置创建对局
@classmethod
def create(cls, config):
    return cls(config)

#返回当前疲倦上限
@property
def limit(self):
    return max(0, self.initial_limit-self.cycle//2)
```

对于非平凡逻辑，可以在功能注释下方继续补充几行实现过程、原因或注意事项。

避免使用大量重复代码本身的无意义注释。

## 2.3 空行

- 函数之间保留一个空行。
- 大模块分隔行之后保留一个空行。
- 函数内部逻辑成段时，使用一个空行和一行注释分隔。
- 删除其他无意义空行。
- 不在函数定义后无故添加空行。

示例：

```python
#处理配对结果及回合变化
def finish_turn(self, first, second, matched):
    if matched:
        self.state.remove(first, second)
        self.active -= 1

    #清除本回合公开信息
    self.opened.clear()

    #终局保留最后一个回合编号
    if not self.finished():
        self.round += 1
```

## 2.4 变量命名

具有明确业务含义的变量，应当使用能够直接看出含义的名称。

推荐使用：

```python
first_position
second_position
first_value
second_value
target_position
source_position
candidates
player_turns
initial_limit
destiny_score
remaining_pairs
```

在不会产生歧义的上下文中可以使用：

```python
first
second
position
value
source
target
player
witch
```

数学推导、坐标、循环索引等具有明确含义的简单变量可以使用短名称。

避免无意义的单字母变量、大量临时变量及无法直接理解的缩写。

## 2.5 标点与运算符

作为标点的逗号、句点、冒号后添加一个空格。

Python属性访问、小数点、切片、路径、语法要求及行末标点除外。

算术运算符左右不添加空格。

比较、赋值及复合赋值运算符左右各保留一个空格。

默认参数和关键字参数同样使用赋值空格。

正确示例：

```python
value = first+second
width = 2*size+1
index = (position-1)%size
limit = max(0, initial_limit-cycle//interval)

if first == second:
    score += 1

if 0 <= probability <= 1:
    self.probability = probability

values = [1, 2, 3]
config = {"size": 12, "goal": 6}

#根据参数创建玩家
def create_player(state, mode, seed = None):
    return Player(state, mode, seed = seed)
```

避免使用：

```python
value=first + second
score+=1
values=[1,2,3]
config={"size":12,"goal":6}
```

不要使用会自动覆盖本项目代码风格的格式化操作。

---

# 三、项目目录结构

## 3.1 根目录

```text
The_Witchs_Game/
├── README.md
├── main.py
├── game/
├── modes/
├── tests/
├── tools/
└── docs/
```

各目录职责：

| 目录 | 职责 |
|---|---|
| game | 公共应用程序、场景、组件及资源 |
| modes | 各种游戏模式的规则、角色、算法及专属UI |
| tests | 功能测试、回归测试、规则验证 |
| tools | 离线求解、算法研究、统计及数据生成 |
| docs | 原有设计文档及算法研究记录 |

tests、tools和docs可能仍处于迁移过程中，应当检查实际目录。

## 3.2 game目录

```text
game/
├── __init__.py
├── app.py
├── config.py
├── display.py
├── fonts.py
├── resources.py
├── assets/
├── scenes/
│   ├── __init__.py
│   ├── base.py
│   ├── main_menu.py
│   ├── online_lobby.py
│   ├── ready.py
│   ├── ready_options.py
│   ├── table.py
│   └── interactive.py
└── widgets/
    ├── __init__.py
    ├── roller.py
    ├── scene_ui.py
    └── transition.py
```

## 3.3 modes目录

```text
modes/
├── __init__.py
├── common.py
├── rng.py
├── setup.py
├── classic/
│   ├── __init__.py
│   ├── config.py
│   ├── player.py
│   ├── witch.py
│   ├── loop.py
│   ├── pair.py
│   ├── tarot_player.py
│   ├── tarot_witch.py
│   ├── tarot_duel.py
│   └── algorithms/
│       ├── __init__.py
│       ├── graph.py
│       ├── greedy.py
│       ├── optimal.py
│       └── value.py
├── tarot_race/
│   ├── __init__.py
│   ├── config.py
│   ├── player.py
│   ├── witch.py
│   ├── loop.py
│   ├── ui.py
│   └── algorithms/
│       ├── __init__.py
│       ├── arrival.py
│       ├── graph.py
│       ├── greedy.py
│       ├── one_gap.py
│       ├── two_gap.py
│       ├── three_gap.py
│       ├── four_gap.py
│       ├── permanent_boundary.py
│       └── permanent_greedy.py
└── fate_battle/
    ├── __init__.py
    ├── config.py
    ├── player.py
    ├── witch.py
    ├── loop.py
    ├── ui.py
    └── algorithms/
        └── __init__.py
```

各级Python包保留空的`__init__.py`。

尚未实现的逻辑文件提前创建占位。

## 3.4 新模式标准结构

每个具有独立游戏规则的模式必须采用以下基本结构。

```text
mode_name/
├── __init__.py
├── config.py
├── player.py
├── witch.py
├── loop.py
├── ui.py
└── algorithms/
    └── __init__.py
```

如果同一套游戏规则具有多种不同玩法或身份，可以将多个UI文件放入同一个模式目录，共享逻辑层。

禁止因为玩家身份、Bot类型、控制方式或者界面不同而重复实现相同的游戏规则。

## 3.5 已删除内容

`fool_journey`，即愚者之旅，已经决定从当前项目删除。

不进行迁移，不创建占位文件，不添加菜单入口。

---

# 四、文件职责划分

## 4.1 公共文件

### game/app.py

负责：

- Pygame初始化。
- 游戏主循环。
- 事件分发。
- 场景切换。
- 公共快捷键。
- 转场管理。
- 退出清理。

### game/config.py

负责：

- 窗口参数。
- 公共颜色。
- 资源目录。
- 公共显示配置。

不在这里放置某一种游戏模式专属的规则参数。

### game/display.py

负责：

- 窗口尺寸。
- 全屏切换。
- 虚拟画布。
- 分辨率适配。
- 鼠标坐标转换。

### game/fonts.py

负责字体加载及缓存。

### game/resources.py

负责图片等公共资源的加载和缓存。

### modes/common.py

负责：

- 公共牌桌基础状态。
- 玩家和魔女能够共享的基础操作。
- 信息公开。
- 关联建立。
- 自动补全。
- 卡牌移除。

### modes/rng.py

负责统一随机数生成和随机源派生。

### modes/setup.py

负责设置项的通用操作。

包括选项注册、调整、刷新、联动及导出等。

具体模式有哪些选项，由各自的玩法文件决定。

## 4.2 各模式逻辑文件

### config.py

负责：

- 规则常量。
- 难度配置。
- 策略参数。
- 游戏参数查询。

### player.py

负责：

- 玩家牌桌状态。
- 玩家基类。
- 不同类型玩家的实现。
- 选牌。
- 观察。
- 记忆更新。
- 玩家自身的回合结算。

### witch.py

负责：

- 魔女真实牌桌。
- 魔女基类及不同实现。
- 牌值展示。
- 交换。
- 魔女特殊机制。
- 魔女自身的回合结算。

### loop.py

负责：

- 创建完整对局。
- 绑定所有角色。
- 保存公共对局状态。
- 提供对局状态接口。
- 执行完整回合。
- 处理公共计分。
- 判断终局和胜负。
- 自动运行完整对局。

### algorithms/

负责：

- 状态图编码。
- 贪心算法。
- 最优策略。
- 概率计算。
- 价值计算。
- 各类复杂决策算法。

算法文件不直接依赖Pygame和具体场景。

### ui.py及各玩法专属UI文件

负责：

- 当前玩法的设置选项。
- 当前玩法的默认值。
- 选项联动。
- 当前玩法的场景创建。
- 专属信息绘制。
- 玩家交互。
- 动画及提示。
- 模式特有的界面表现。

---

# 五、逻辑层统一规范

## 5.1 核心设计

所有模式均采用相同的对局执行思想。

游戏规则由Game类组织。

玩家和魔女分别通过各自基类定义的操作参与对局。

具体操作由对应子类完成。

同一模式下，无论是真人、Bot、控制台玩家还是未来的联机玩家，均使用相同的回合流程。

## 5.2 play_one_turn()

统一使用：

```python
play_one_turn()
```

不再使用旧名称`play_turn()`。

该函数必须直接、线性地罗列玩家和魔女基类定义的操作。

要求仅通过阅读该函数，即可了解完整回合执行顺序。

经典配对的核心形式：

```python
#执行一个完整回合
def play_one_turn(self):
    player = self.player
    witch = self.witch

    #第一张牌
    first = player.choose_first(self.available())
    first_value = witch.show_first(first, self.sources(first))
    self.opened[first] = first_value
    player.observe_first(first, first_value)

    #第二张牌
    second = player.choose_second(first, first_value, self.available())
    second_value = witch.show_second(first, second, self.sources(second))
    self.opened[second] = second_value
    player.observe_second(first, second, second_value)

    #双方结算
    matched = first_value == second_value
    player.finish_turn(first, second, matched)
    witch.finish_turn(first, second, matched)

    #更新公共对局状态
    self.active -= int(matched)
    self.opened.clear()
    if not self.finished():
        self.round += 1
    return matched
```

上例用于说明结构，具体实现还需要保留合法性检查。

允许使用游戏规则本身需要的条件判断，例如：

- 是否配对成功。
- 是否触发启示。
- 是否达到胜利条件。
- 是否切换行动方。
- 是否触发特殊技能。

不允许在回合流程中混入：

- 真人与Bot身份判断。
- 鼠标事件处理。
- 键盘事件处理。
- 动画时间判断。
- Pygame绘制。
- 等待界面的状态机。
- 为兼容旧UI而保留的半回合执行逻辑。

避免将整个回合重新隐藏在大量辅助函数中。

## 5.3 完整对局

通过以下形式运行完整对局。

```python
#持续执行完整回合直到游戏结束
def run(self):
    while not self.finished():
        self.play_one_turn()
    return self.result()
```

返回值由具体模式决定。

当前经典配对返回总回合数，竞速模式返回胜者编号。

## 5.4 已删除的旧接口

以下Game层接口已经从当前结构中移除。

```python
game.pick()
game.reveal()
game.settle()
game.play_turn()
```

不再通过这些接口驱动UI。

角色内部用于展示、交换或结算的同名方法不受此限制。

## 5.5 角色操作

玩家和魔女的具体操作应当通过继承实现。

例如：

```text
Player
├── IOPlayer
├── UIPlayer
└── AgentPlayer
    ├── RandomPlayer
    ├── GreedyPlayer
    └── OtherPlayer
```

不同子类对同一个方法进行不同实现。

```python
#控制台输入
def choose(self, candidates):
    return int(input("请选择位置 "))

#UI交互
def choose(self, candidates):
    return self.ui.choose(candidates)

#Bot决策
def choose(self, candidates):
    return choose_position(self.state, candidates)
```

示例仅用于说明职责。

不要将所有角色的决策方式集中写成一个庞大的身份判断分支。

---

# 六、公共牌桌与信息隔离

## 6.1 牌桌独立性

每个玩家独立维护自己的牌桌状态。

魔女维护真实牌序。

即使两名完全记忆玩家当前掌握的信息完全相同，也应当保留独立状态，为未来的有限记忆、技能和信息差机制提供支持。

## 6.2 牌桌状态

当前公共状态主要使用：

```python
state.val
state.par
state.unused
```

位置编号从1开始，位置0用于占位。

基本位置状态包括：

| 状态 | 含义 |
|---|---|
| U | 未知位置 |
| P | 存在不确定关联的位置 |
| D | 已确定位置 |
| R | 已移除位置 |

具体状态判断及公共操作由`modes/common.py`实现。

## 6.3 信息隔离

玩家决策只能使用：

- 自己的记忆。
- 当前合法操作范围。
- 已经公开的牌值。
- 游戏规则允许获取的公共状态。

禁止Bot玩家直接读取魔女真实牌序获得额外信息。

禁止玩家辅助记忆显示未公开的真实牌值。

魔女视角可以根据对应玩法规则读取真实牌桌。

UI绘制应使用当前允许展示的状态副本，避免读取后台线程正在修改的数据。

---

# 七、随机数规范

统一使用：

```python
from ..rng import RNG
```

根据独立用途派生随机源。

例如：

```python
root = RNG(seed)

deck_rng = root.fork("deck")
player_rng = root.fork("player")
explore_rng = root.fork("explore")
forget_rng = root.fork("forget")
```

已有模式使用的随机源名称及其用途需要保留。

不同功能使用独立随机源，避免以下情况：

- 修改Bot策略导致初始牌序改变。
- 新增命运牌导致原有洗牌结果改变。
- 修改探索过程导致遗忘概率序列改变。
- UI动画消耗游戏逻辑随机数。
- 修改统计代码导致对局结果改变。

固定种子回归测试需要同时关注：

- 随机源名称。
- 候选位置顺序。
- 随机数调用次数。
- 随机选择顺序。
- 独立随机源状态。

不得在未说明的情况下替换已有随机数生成算法。

---

# 八、UI架构规范

## 8.1 UI归属

所有玩法专属UI放在对应模式文件中。

公共场景放入：

```text
game/scenes/
```

公共组件放入：

```text
game/widgets/
```

同一模块的功能可以集中在一个文件中，例如三个转场统一放入：

```text
game/widgets/transition.py
```

避免为了拆分而拆分，也避免将多个模式的专属功能堆积在同一个公共场景中。

## 8.2 准备界面

准备界面的公共实现位于：

```text
game/scenes/ready.py
game/scenes/ready_options.py
modes/setup.py
```

公共部分负责：

- 玩法选择。
- 展示设置项。
- 滚轮交互。
- 设置项切换。
- 确认开始。
- 联机准备状态。
- 玩法注册和入口映射。

各模式的具体选项必须放在各自的玩法文件中。

例如：

```text
modes/classic/tarot_player.py
modes/classic/tarot_witch.py
modes/classic/tarot_duel.py
modes/tarot_race/ui.py
modes/fate_battle/ui.py
```

每个玩法通过自己的Setup子类实现选项。

```python
class ModeSetup(Setup):
    title = "玩法名称"

    #声明当前玩法设置
    def options(self):
        self.add("n", "卡牌对数", (4, 8, 12), 8)

    #创建当前玩法场景
    def create(self, app, previous, config):
        return ModeTable(app, previous, config)
```

不在公共设置文件中集中编写每种模式的选项和专属参数。

## 8.3 table.py

`game/scenes/table.py`只保留公共牌桌内容。

包括：

- 背景。
- 字体及公共文字绘制。
- 卡牌加载。
- 卡牌尺寸和布局。
- 卡牌绘制。
- 翻牌动画。
- 收牌动画。
- 卡牌高亮。
- 辅助记忆的公共显示方式。
- 公共动画计时。

不在其中编写：

- 经典配对规则。
- 双人对战胜负。
- 竞速得分。
- 魔女疲倦机制。
- 命运对战技能。
- 具体模式设置。
- 大量根据模式名称进行的判断。

## 8.4 interactive.py

`game/scenes/interactive.py`负责交互式牌桌的公共运行机制。

当前主要包含：

```text
Stopped
Session
InteractiveTable
```

负责：

- 后台对局线程。
- UI请求队列。
- 操作回复队列。
- 输入等待。
- 翻牌确认。
- 观察及收牌确认。
- 暂停。
- 退出取消。
- 对局异常通知。
- 终局通知。

具体玩法仍然负责自身的操作提示、特殊动画和界面绘制。

## 8.5 当前UI继承关系

```text
Scene
└── Table
    └── InteractiveTable
        ├── PairTable
        │   ├── PlayerTable
        │   │   └── DuelPlayerTable
        │   └── WitchTable
        │       └── DuelWitchTable
        └── RaceTable
```

双人模式额外通过`DuelTable`混入公共对战功能。

---

# 九、逻辑层与UI交互

## 9.1 线程职责

当前游戏使用独立后台线程执行：

```python
game.run()
```

Pygame主线程负责：

- 事件处理。
- 画面绘制。
- 窗口管理。
- 动画推进。
- 操作提交。
- 场景切换。

后台线程负责：

- 对局流程。
- Bot计算。
- 玩家与魔女操作。
- 规则结算。
- 等待界面回复。

禁止在后台对局线程中直接进行Pygame绘制。

## 9.2 交互流程

```text
game.run()
    └── play_one_turn()
        ├── 请求玩家选择
        │   └── 等待UI提交位置
        ├── 魔女展示
        │   └── 请求翻牌动画
        ├── 玩家观察
        ├── 请求第二次选择
        ├── 第二次展示及观察
        ├── 请求观察和收牌动画
        └── 完成回合结算
```

UI角色根据自己的职责调用以下交互接口。

```python
ui.choose(...)
ui.choose_source(...)
ui.observe(...)
ui.finish_turn(...)
```

具体参数根据模式决定。

## 9.3 暂停、退出及重开

- 暂停时冻结动画及倒计时。
- 暂停时不接受正常选牌和换牌操作。
- 不重复提交同一次输入。
- 场景退出时解除后台等待。
- 每局拥有独立的请求和回复队列。
- 重开前取消上一局。
- 旧局不得继续影响新局。
- 后台异常应通知主线程并提供可见错误信息。
- 不允许主线程因等待后台计算而阻塞整个窗口。

当前线程取消采用协作方式。正在执行耗时计算的Bot会在下一次交互时响应取消。

---

# 十、首页及游戏入口

首页不再按照单人、双人或多人划分离线模式。

当前一级菜单：

```text
开始游戏
新手教程
联机大厅
收藏与装扮
回放与统计
游戏设置
退出游戏
```

通过“开始游戏”进入离线玩法选择。

```text
开始游戏
├── 塔罗配对 · 玩家
├── 塔罗配对 · 魔女
├── 塔罗配对 · 双人
├── 塔罗竞速
└── 命运对战
```

所有通过离线入口进入的玩法均只有一个真人用户。

其余玩家、魔女或参与者由Bot控制。

联机大厅独立保留。

离线与联机可以具有不同设置项、名称及交互接口，共享能够复用的规则逻辑。

---

# 十一、经典配对 classic

## 11.1 模式分类

以下三种玩法属于同一个经典配对模式。

| 标识 | 离线显示名称 |
|---|---|
| tarot_player | 塔罗配对 · 玩家 |
| tarot_witch | 塔罗配对 · 魔女 |
| tarot_duel | 塔罗配对 · 双人 |

三个玩法共用：

```text
classic/config.py
classic/player.py
classic/witch.py
classic/loop.py
classic/algorithms/
classic/pair.py
```

仅由不同的游戏接口、身份设置及场景决定具体玩法。

不为三个玩法分别复制一套玩家、魔女和回合逻辑。

## 11.2 游戏目标

```text
single    单次配对
full      完全配对
```

单次配对在首次配对成功后结束。

完全配对在全部卡牌移除后结束。

## 11.3 玩家结构

```text
Player
└── ClassicPlayer
    ├── ClassicIOPlayer
    ├── ClassicUIPlayer
    └── ClassicAgentPlayer
        └── ClassicGreedyPlayer
            └── ClassicGraphPlayer
```

主要操作：

```python
choose_first()
observe_first()
choose_second()
observe_second()
finish_turn()
```

辅助结构：

```text
ClassicPlayerState
Explore
Forget
```

已有玩家策略包括：

- 控制台玩家。
- UI玩家。
- 有限记忆Case贪心。
- 完全记忆Case贪心。
- 完全记忆图贪心。

图贪心目前仅支持完全配对。

有限记忆参数依次为：

```python
(P_slots, D_slots, limit, probability)
```

分别表示：

- P槽数量。
- D槽数量。
- 短期记忆期限。
- 遗忘概率。

保留原有记忆槽分配、关联遗忘、记忆刷新、自动补全及随机探索机制。

## 11.4 魔女结构

```text
Witch
└── ClassicWitch
    ├── ClassicIOWitch
    ├── ClassicUIWitch
    └── ClassicAgentWitch
        ├── ClassicPlainWitch
        └── ClassicGreedyWitch
```

主要操作：

```python
choose_source()
choose()
show_first()
show_second()
finish_turn()
```

普通魔女在翻牌时保留原位置的牌值，并在配对失败后按照指定概率交换两张牌。

贪心魔女从合法等价位置中选择展示来源。

只有一个合法来源时跳过决策。

## 11.5 难度配置

难度名称：

```python
("休闲", "简单", "普通", "困难", "地狱")
```

界面下标从0开始，配置表等级从1开始。

现有魔女难度配置：

| 难度 | 策略 | 概率 |
|---|---|---:|
| 休闲 | plain | 0 |
| 简单 | plain | 0.5 |
| 普通 | greedy | 0.5 |
| 困难 | greedy | 0.2 |
| 地狱 | greedy | 0 |

plain的概率表示失配后的交换概率。

greedy的概率表示随机选择展示来源的概率。

玩家难度和魔女难度的详细参数以`classic/config.py`为准。

## 11.6 塔罗配对 · 玩家

文件：

```text
modes/classic/tarot_player.py
```

真人负责玩家选牌。

Bot负责魔女决策。

设置项包括：

- 配对方式。
- 卡牌对数。
- 观察时间。
- 计时方式。
- 牌面样式。
- 魔女难度。
- 辅助记忆。

玩家辅助记忆只能读取玩家自身掌握的信息。

## 11.7 塔罗配对 · 魔女

文件：

```text
modes/classic/tarot_witch.py
```

Bot负责玩家选牌。

真人负责魔女操作。

设置项包括：

- 配对方式。
- 卡牌对数。
- 反应时间。
- 玩家难度。
- 辅助记忆。

魔女能够查看真实牌值。

玩家选定目标位置后，魔女从合法等价位置中选择展示来源。

选择目标位置本身表示保留原牌。

反应时间耗尽时自动保留原牌。

只有一个合法来源时自动展示。

## 11.8 塔罗配对 · 双人

文件：

```text
modes/classic/tarot_duel.py
```

离线名称：

```text
塔罗配对 · 双人
```

联机名称：

```text
双人对战
```

双人模式直接复用`PlayerTable`和`WitchTable`。

已经确认的游戏流程：

```text
第一局
    真人玩家 vs Bot魔女
    记录真人完成所用回合数
        ↓
    幕布转场
        ↓
第二局
    Bot玩家 vs 真人魔女
    记录Bot完成所用回合数
        ↓
    最终结算
```

胜负按照双方各自担任玩家时使用的回合数确定。

- 真人回合数较少，真人获胜。
- Bot回合数较少，Bot获胜。
- 回合数相同，平局。

身份切换时需要转场，目前暂时复用Velvet幕布转场。

幕布完全闭合后才允许展示第二局魔女视角的真实牌面。

当前实现：

- 两局使用同一套配对目标和牌对数量。
- 使用同一个对战种子派生两局独立随机源。
- 第一局使用对手魔女难度。
- 第二局使用对手玩家难度。
- 辅助记忆开关在两局之间保留。
- 第二局顶部显示第一局成绩。
- 重开时重新开始整场对战。

离线模式已经完成基本流程。

联机对战仍需独立实现网络交互。

---

# 十二、塔罗竞速 tarot_race

## 12.1 基本结构

```text
RaceGame
├── players[0]
├── players[1]
└── witch
```

两名玩家轮流行动。

双方独立维护各自的记忆，并观察所有公开翻牌结果及魔女启示。

离线模式由真人玩家对战Bot。

## 12.2 玩家结构

```text
RacePlayer
├── RaceIOPlayer
├── RaceUIPlayer
├── RaceRandomPlayer
└── RaceBot
```

主要操作：

```python
choose()
observe()
finish_turn()
```

公开对局信息由`RaceView`提供。

Bot只能读取自身记忆和公开信息。

## 12.3 魔女结构

```text
RaceWitchState
RaceWitch
```

主要操作：

```python
start_turn()
was_unknown()
show()
reveal_random()
finish_cycle()
finish_turn()
```

竞速魔女当前为固定规则角色，无需额外区分真人与Bot。

## 12.4 回合流程

```text
当前玩家选择第一张牌
魔女记录回合开始时的未知位置
魔女展示第一张牌
双方观察

当前玩家选择第二张牌
魔女展示第二张牌
双方观察

记录结算前的失配关联条件
魔女结算
双方玩家结算

处理计分
判断终局

按规则发动启示
双方观察启示

切换行动方
```

无论配对成功或失败，未终局时均切换行动方。

## 12.5 命运牌

命运牌面通过独立随机源抽取。

命运牌只影响配对得分。

每次配对成功仍然只移除一对卡牌。

目标分数允许被超过。

任意一方达到目标分数或牌桌耗尽时结束。

终局不再发动启示、不切换行动方、不增加回合数。

## 12.6 魔女疲倦机制

当前默认参数：

```python
FATIGUE_INITIAL = 8
FATIGUE_INTERVAL = 2
FATIGUE_DURATION = 4
SWAP_RATE = 0.5
```

疲倦上限：

```python
limit = max(0, initial_limit-cycle//FATIGUE_INTERVAL)
```

启示点：

```python
revelation = (limit+1)//2
```

魔女具有三种状态。

### 亢奋

失配后建立关联，并按照指定概率秘密交换。

探索未知位置仍然可能发生秘密交换，但不增加疲倦值。

未探索未知位置时增加疲倦值。

达到启示点时触发启示。

达到疲倦上限时进入临时疲倦。

### 临时疲倦

禁止秘密交换。

失配时消耗剩余疲倦回合。

休息结束或配对成功时结束当前周期。

### 永久疲倦

疲倦上限降至0后进入永久疲倦。

禁止秘密交换。

冻结周期计数。

每回合尝试发动启示，终局除外。

### 重要判定顺序

探索状态使用本回合第一次展示之前的未知位置集合。

失配后是否建立关联使用魔女回合结算前的疲倦状态。

不得随意改变这两个判定时间。

## 12.7 魔女启示

启示从所有U位置和P位置中等概率选择一个位置。

已确定位置和已移除位置不参与选择。

没有合法启示位置时跳过。

双方均需要观察启示。

启示不占用下一回合的翻牌次数。

## 12.8 算法

竞速模式已经包含多种状态图、贪心策略、分差分析及永久疲倦相关算法。

当前主要文件：

```text
algorithms/
├── arrival.py
├── graph.py
├── greedy.py
├── one_gap.py
├── two_gap.py
├── three_gap.py
├── four_gap.py
├── permanent_boundary.py
└── permanent_greedy.py
```

调整算法之前应当查看已有数学推导、测试及边界反例。

禁止在未验证的情况下用简单启发式策略替换现有算法。

---

# 十三、命运对战 fate_battle

当前已经建立目录结构和准备界面设置。

```text
fate_battle/
├── __init__.py
├── config.py
├── player.py
├── witch.py
├── loop.py
├── ui.py
└── algorithms/
    └── __init__.py
```

其中逻辑文件当前仍为空文件。

已有准备选项包括：

- 卡牌对数。
- 观察时间。
- 总席位数。
- 各Bot难度。
- 辅助记忆。

离线模式固定一个真人用户，其余席位由Bot控制。

计划支持2至4名参与者。

处理该模式前需要阅读原有详细设计文档，并结合用户最新要求确认具体玩法。

不得仅根据当前占位文件自行推测完整规则。

---

# 十四、UI视觉规范

## 14.1 基础显示

当前主要显示参数：

```python
DESIGN_SIZE = (1440, 900)
FPS = 60
```

窗口尺寸：

```python
WINDOW_SIZES = (
    (1024, 640),
    (1280, 800),
    (1440, 900),
    (1600, 1000),
    (1920, 1200)
)
```

公共显示逻辑由`display.py`管理。

## 14.2 主菜单

主菜单已经根据原仓库视觉效果进行过恢复。

后续重构时必须避免再次简化以下内容。

- 紫色半透明渐变选中栏。
- 金色上下短线。
- 内凹曲线四芒星。
- 滚筒文字透视投影。
- 双倍采样及逐扫描线投影。
- 白色与金色连续渐变。
- 标题字距与阴影。
- 双层背景渐变。
- 星尘光晕及浮动。
- 魔女立绘动态尺寸。
- 立绘底部渐隐。
- 分层入场动画。
- 透视点击范围。

公共滚筒数学计算位于`widgets/roller.py`。

首页独有的绘制效果保留在`scenes/main_menu.py`。

## 14.3 主菜单入场动画

| 元素 | 开始时间 | 持续时间 |
|---|---:|---:|
| 中文标题 | 0.00 | 0.85 |
| 英文标题 | 0.25 | 0.65 |
| 魔女立绘 | 0.30 | 1.10 |
| 分隔线 | 0.40 | 0.70 |
| 第一行菜单 | 0.60 | 0.55 |
| 后续菜单 | 每行延迟0.12 | 0.55 |
| 选中栏 | 0.96 | 0.55 |
| 页脚 | 1.15 | 0.55 |

完整入场时间为1.87秒。

使用三次缓出函数：

```python
progress = 1-(1-t)**3
```

首次启动播放完整入场动画。

从其他场景返回时保留此前菜单位置。

## 14.4 转场

三个公共转场统一位于：

```text
game/widgets/transition.py
```

现有转场：

| 类名 | 用途 |
|---|---|
| Bats | 主菜单与准备界面、联机大厅之间 |
| Shift | 联机大厅与准备界面之间 |
| Velvet | 进入游戏及双人模式身份切换 |

Velvet幕布转场参数：

| 阶段 | 时长 |
|---|---:|
| 闭幕 | 3.6秒 |
| 停留 | 1.5秒 |
| 开幕 | 1.8秒 |
| 总计 | 6.9秒 |

转场期间暂停场景输入和正常动画推进。

## 14.5 游戏过程动画

当前公共时间参数：

| 内容 | 时长 |
|---|---:|
| 翻牌 | 0.26秒 |
| 收牌 | 0.32秒 |
| 经典魔女模式Bot选牌 | 0.65秒 |
| 竞速Bot选牌 | 0.85秒 |
| 魔女模式默认观察 | 1.2秒 |

其他观察时间与反应时间由玩法设置决定。

---

# 十五、资源目录

当前已经使用的主要资源如下。

```text
game/assets/
├── witch_wave.png
├── fonts/
│   └── SourceHanSerifSC-Bold.otf
├── images/
│   ├── icon.png
│   ├── intro_bg_high.png
│   ├── ready_bg.png
│   ├── online_bg.png
│   └── game_bg.png
├── cards/
│   ├── backs/
│   │   └── simple.png
│   └── faces/
│       ├── simple/
│       │   ├── 00.png
│       │   ├── ...
│       │   └── 21.png
│       └── tarot/
│           ├── 00.png
│           ├── ...
│           └── 21.png
└── animations/
    └── velvet/
        ├── close000.webp
        ├── ...
        ├── close107.webp
        ├── closed.webp
        ├── open000.webp
        ├── ...
        └── open053.webp
```

注意：

- `witch_wave.png`位于assets根目录。
- `icon.png`位于images目录。
- 简化牌组与塔罗牌组各22张。
- 卡牌资源文件编号从00开始。
- 当前共用牌背为`cards/backs/simple.png`。
- 幕布闭幕108帧。
- 幕布停留1帧。
- 幕布开幕54帧。
- 幕布资源共163张。

后续更改资源目录时，必须同步检查所有加载路径及资源迁移说明。

---

# 十六、测试与验证

## 16.1 基础运行

此前验证环境使用Python 3.12和pygame-ce 2.5.8。

安装图形依赖：

```bash
python -m pip install pygame-ce
```

在项目根目录启动：

```bash
python main.py
```

## 16.2 经典配对测试

```bash
python -m modes.classic.loop
```

当前固定样例：

- 22对牌。
- 完全配对。
- 随机种子114。
- 完全贪心魔女。

已有结果：

```text
classic 64
graph 54
```

在游戏规则及算法保持不变的情况下，该结果可以作为基础回归参考。

## 16.3 竞速模式测试

当前已调整至新版接口的测试包括：

```text
tests/
├── __init__.py
└── tarot_race/
    ├── __init__.py
    ├── test_graph.py
    ├── test_destiny.py
    ├── test_permanent.py
    └── test_boundary.py
```

命运牌测试：

```bash
python -m tests.tarot_race.test_destiny
```

已有结果：

```text
命运牌测试通过
```

小规模概率图对拍：

```bash
python -c "from tests.tarot_race.test_graph import verify; verify(1); verify(2)"
```

已有结果：

```text
1 3 3
2 644 2021
```

三列分别表示牌对数量、可达标准状态数量、检查的实际位置数量。

完整检查：

```bash
python -m tests.tarot_race.test_graph
python -m tests.tarot_race.test_permanent
python -m tests.tarot_race.test_boundary
```

后两个脚本依赖：

```text
tools/
├── __init__.py
└── tarot_race/
    ├── __init__.py
    └── solve_exact.py
```

如果新目录尚未迁移，需要从原仓库补齐。

完整概率图遍历及精确求解由用户在本地执行。

测试使用assert进行检查，不使用Python的-O选项。

## 16.4 指定操作重放

新版测试通过临时指定玩家选择结果完成对局重放。

```python
from unittest.mock import patch

#指定当前回合的两次选择
def play(game, first, second):
    player = game.players[game.current]
    with patch.object(player, "choose", side_effect = (first, second)):
        return game.play_one_turn()
```

此操作仅用于测试期间控制玩家选择。

正式对局仍然通过完整的`play_one_turn()`执行。

不要为了测试重新加入旧版Game分步执行接口。

## 16.5 UI验证

修改游戏过程UI时至少检查相关项目。

- 能否从准备界面正常进入。
- 各类玩家和魔女能否正常操作。
- 是否正确显示合法位置。
- 是否存在重复点击。
- 翻牌动画是否完整。
- 收牌动画是否完整。
- 辅助记忆是否泄露隐藏信息。
- 暂停是否冻结倒计时。
- 退出是否解除线程等待。
- 重开时是否清理旧对局。
- 终局是否正确结算。
- 身份切换是否正确播放转场。
- 分辨率变化后是否正确显示。

无窗口自动测试只能验证部分运行逻辑，不能代替实际窗口中的视觉和操作体验检查。

---

# 十七、当前开发进度

本节记录本次结构化重构结束时的进度，后续对话应根据实际代码持续更新。

## 17.1 公共部分

| 模块 | 状态 |
|---|---|
| 主程序 | 已完成基础重构 |
| 窗口及显示 | 已完成基础重构 |
| 资源加载 | 已完成基础重构 |
| 主菜单 | 已完成并恢复原有视觉 |
| 准备界面 | 已完成基础重构 |
| 联机大厅UI | 已有基础实现 |
| 公共滚筒 | 已完成 |
| 公共转场 | 已完成 |
| 公共牌桌 | 已完成 |
| 交互式牌桌 | 已完成 |
| 公共随机源 | 已完成 |
| 公共牌桌状态 | 已完成 |

## 17.2 经典配对

| 模块 | 状态 |
|---|---|
| config.py | 已完成 |
| player.py | 已完成 |
| witch.py | 已完成 |
| loop.py | 已完成 |
| pair.py | 已完成 |
| tarot_player.py | 已完成离线流程 |
| tarot_witch.py | 已完成离线流程 |
| tarot_duel.py | 已完成离线流程 |
| algorithms/ | 已有算法，待进一步规范 |
| 联机对战 | 待完成 |

## 17.3 塔罗竞速

| 模块 | 状态 |
|---|---|
| config.py | 保留原有配置 |
| player.py | 已完成 |
| witch.py | 已完成 |
| loop.py | 已完成 |
| ui.py | 已完成离线流程 |
| algorithms/ | 已有算法，待进一步规范 |
| 算法测试 | 已迁移部分测试 |
| 联机对战 | 待完成 |

## 17.4 命运对战

| 模块 | 状态 |
|---|---|
| 目录结构 | 已创建 |
| 设置选项 | 已创建 |
| config.py | 空文件 |
| player.py | 空文件 |
| witch.py | 空文件 |
| loop.py | 空文件 |
| algorithms/ | 待实现 |
| 游戏过程UI | 待实现 |

## 17.5 其他部分

以下内容仍需根据实际项目继续开发。

- 新手教程。
- 收藏与装扮。
- 回放与统计。
- 游戏设置。
- 网络通信及联机对战。
- 其他尚未完成迁移的工具与测试。
- 算法文件的结构及码风统一。
- 完整视觉回归验证。

---

# 十八、已有验证记录

此前重构过程中已经完成以下有限范围验证。

- 主菜单在统一文字、字体及随机种子条件下进行三个分辨率、30组画面比较。
- 经典配对完成20组固定参数对局回归，共143个回合。
- 塔罗竞速完成16组固定参数对局回归，共656个回合。
- 经典配对玩家、魔女、双人模式完成无窗口游戏流程测试。
- 塔罗竞速完成无窗口游戏流程测试。
- 双人身份切换完成幕布转场检查。
- 双人胜利、失败及平局判断完成检查。
- 命运牌计分测试通过。
- 1对和2对牌的竞速概率图检查通过。
- 部分永久疲倦指定残局重放通过。

尚未完成全部大规模算法验证及实际窗口视觉回归。

以上记录仅代表当时工作环境中的验证情况。

需要区分以下状态：

- 已经提供完整代码。
- 已经在AI工作环境修改。
- 已经由用户在本地迁移。
- 已经实际运行测试。
- 已经提交至远端仓库。

不得将上述状态混为一谈。

---

# 十九、后续开发原则总结

后续所有模式和模块统一遵循：

1. 一套游戏规则对应一套逻辑层。
2. 每个玩法拥有自己的UI文件及设置项。
3. 每个独立模式具有player、witch、config、loop和algorithms。
4. play_one_turn直接描述完整回合。
5. 角色自行实现真人、Bot和控制台操作。
6. UI通过角色接口与游戏逻辑交互。
7. 公共组件只承担真正共用的功能。
8. 游戏规则与复杂算法分离。
9. 游戏逻辑与Pygame绘制分离。
10. 玩家记忆与魔女真实牌桌严格隔离。
11. 固定种子下保持随机行为可复现。
12. 重构时保持原有视觉表现及操作手感。
13. 所有新增及修改文件按全文代码块交付。
14. 所有文件变动提供对应文件树。
15. 所有迁移资源明确说明路径。
16. 大规模运算交由用户在本地执行。
17. 已确认的设计不在后续对话中随意改变。
18. 未完成内容明确标记，禁止虚构完成状态。

项目目标是建立长期可维护、规则清晰、算法独立、界面统一且能够持续扩展的游戏代码结构。