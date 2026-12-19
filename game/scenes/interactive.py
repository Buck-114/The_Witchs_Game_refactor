from queue import SimpleQueue, Empty
from threading import Event, Thread
from .table import Table

#====================对局交互====================

class Stopped(Exception):
    pass

class Session:
    #每局使用独立的请求和回复队列
    def __init__(self, game, role):
        self.requests = SimpleQueue()
        self.answers = SimpleQueue()
        self.closed = Event()
        role.ui = self
        self.worker = Thread(target = self.run, args = (game,), daemon = True)

    #后台仅执行对局逻辑，所有绘制交给主线程
    def run(self, game):
        try:
            result = game.run()
        except Stopped:
            return
        except Exception as error:
            self.requests.put(("error", (str(error),)))
        else:
            self.requests.put(("over", (result,)))

    #退出时解除等待，旧局的回复不会进入新局
    def stop(self):
        self.closed.set()
        self.answers.put(None)

    #等待主线程提交选择或确认动画结束
    def ask(self, action, *data):
        if self.closed.is_set():
            raise Stopped
        self.requests.put((action, data))
        answer = self.answers.get()
        if self.closed.is_set():
            raise Stopped
        return answer

    #接收经典或竞速玩家的合法位置
    def choose(self, *args):
        return self.ask("choose", args[-1])

    #接收魔女的目标位置和合法来源
    def choose_source(self, target, candidates):
        return self.ask("swap", candidates, target)

    #等待单张牌展示完成
    def observe(self, position, value):
        self.ask("flip", position, value)

    #等待两张牌观察和收牌结束
    def finish_turn(self, first, second, matched, *extra):
        self.ask("look", matched)

#====================交互牌桌====================

class InteractiveTable(Table):
    #重开时先解除上一局的等待
    def start_game(self, game, role, bot = None):
        self.on_exit()
        self.game = game
        self.session = Session(game, role)
        if bot is not None:
            bot.session = self.session
        self.clear_cards()
        self.paused = False
        self.elapsed = 0
        self.delay = self.config.get("obs_time", 1.2)
        self.error = ""
        self.result = None
        self.revelation = None
        self.snapshot()
        self.wait()
        self.session.worker.start()

    #离开场景时取消后台等待
    def on_exit(self):
        if hasattr(self, "session"):
            self.session.stop()

    #清除上一条请求的输入状态
    def wait(self):
        self.choices = ()
        self.cursor = self.target = self.pending = None
        self.phase("wait")

    #先锁定输入，再允许后台推进
    def reply(self, answer = None):
        self.wait()
        self.session.answers.put(answer)

    #仅接受当前请求中的合法位置
    def choose(self, position):
        if not self.paused and position in self.choices:
            self.reply(position)

    #普通翻牌结束后继续逻辑，启示需要单独观察和收牌
    def advance(self):
        if self.state == "think":
            self.reply()
        elif self.state == "delay":
            self.present(*self.pending)
        elif self.state == "flip":
            if self.revelation is None:
                self.reply()
            else:
                self.phase("look")
        elif self.state == "look":
            self.phase("close")
        elif self.state == "close":
            if self.matched:
                self.known.remove(*self.hand)
            self.clear_cards()
            self.revelation = None
            self.reply()
        elif self.state == "swap":
            self.reply(self.target)

    #按请求启动输入、翻牌、结算或终局
    def present(self, action, data):
        if action != "look":
            self.snapshot()
        self.phase(action)
        if action == "think":
            self.thinking = data[0]
        elif action in ("choose", "swap"):
            self.choices = data[0]
            if action == "swap":
                self.target = data[1]
        elif action == "flip":
            self.flip(*data)
        elif action == "look":
            self.matched = data[0]
        elif action == "over":
            self.result = data[0]

    #默认不延迟展示请求
    def think_time(self, action):
        return 0

    #读取请求时后台已暂停，可以安全复制当前牌桌
    def poll(self):
        try:
            action, data = self.session.requests.get_nowait()
        except Empty:
            return
        if action == "error":
            self.error = data[0] or "未知错误"
            self.phase("over")
            return
        self.pending = action, data
        self.thinking = self.think_time(action)
        if self.thinking:
            self.phase("delay")
        else:
            self.present(action, data)

    #推进动画和倒计时，暂停时不确认后台请求
    def update(self, dt):
        if self.paused or self.state == "over":
            return
        self.elapsed += dt
        self.tick(dt)
        if self.state == "wait":
            self.poll()
            return
        if self.state == "choose":
            return
        durations = {
            "delay": self.thinking, "think": self.thinking, "flip": self.flip_time, "look": self.delay,
            "close": self.close_time, "swap": self.config.get("reaction", 3)
        }
        if self.timer >= durations[self.state]:
            self.advance()