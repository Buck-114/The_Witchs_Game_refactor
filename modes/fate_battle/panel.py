from functools import lru_cache
import pygame as pg
from game.config import DESIGN_SIZE, GOLD
from game.scenes.table import CARDS, CREAM, font, memory, star, text
from ..tarot_race.ornaments import LINE, MOON, crest, glow
from . import combos, config as rules, effect

#====================绘制资源====================

NAMES = ("日曜", "月影", "晨星", "暮隐")
COLORS = (GOLD, MOON, (162, 229, 222), (255, 183, 196))
PHASES = {
    "星尘": ("行动开始", "技能", "技能生效", "私人窥视"),
    "翻牌": ("翻牌", "翻开第一张", "翻开第二张", "配对成功", "配对失败"),
    "放置": ("牌位", "放置", "公开揭示"),
    "塔罗": ("塔罗", "世界", "特效目标"),
    "裁判": ("裁判", "清空牌阵"),
    "攻击": ("准备攻击", "锁定", "命中")
}
RED = (255, 151, 149)
FRAME = pg.Rect((0, 0), DESIGN_SIZE).inflate(-28, -28)
FIELD = pg.Rect(304, 80, 832, 706)
CX = FIELD.centerx

#从原图直接生成牌位和大图，避免再放大牌桌缩略图
@lru_cache(maxsize = 144)
def face(value, height, upright):
    path = CARDS/"faces/tarot"/f"{value-1:02d}.png"
    image = pg.image.load(str(path)).convert_alpha()
    width = round(height*image.get_width()/image.get_height())
    return pg.transform.scale(pg.transform.flip(image, not upright, not upright), (width, height))

#居中放置图片
def place(screen, image, x, y, flags = 0):
    screen.blit(image, image.get_rect(center = (x, y)), special_flags = flags)

#生成固定尺寸的半透明遮罩
@lru_cache(maxsize = 8)
def shade(size, alpha):
    surface = pg.Surface(size, pg.SRCALPHA)
    surface.fill((21, 4, 26, alpha))
    return surface

#按文字实际宽度缩小长提示
def label(screen, value, x, y, size = 23, color = CREAM, width = 760):
    size = min(size, int(size*width/max(1, font(size).size(str(value))[0])))
    text(screen, value, x, y, max(12, size), color)

#显示塔罗牌名及方向
def title(value, upright):
    return effect.CARDS[value][0]+(" · 正位" if upright else " · 逆位")

#只描述效果，数值始终读取规则表
def description(value, upright):
    if value == effect.WHEEL:
        return "复制一张同向塔罗效果"
    if value == effect.WORLD:
        return "选择一项效果" if upright else "依次发动正位和逆位效果"
    return " · ".join(f"{key} {n}" for key, n in effect.operations(value, upright))

#计算护盾吸收后的生命预览
def forecast(player, damage):
    shield = max(0, player.shield-damage)
    hp = max(0, player.hp-max(0, damage-player.shield))
    return f"护盾 {player.shield} → {shield}　生命 {player.hp} → {hp}"

#====================牌桌与席位====================

class Board:
    resources = ("hp", "shield", "dust", "bonus", "extra", "peeks")

    #逆旋转鼠标坐标，点击区域与倾斜牌面一致
    def hit(self, pos, point):
        center, angle = self.places[pos]
        offset = (pg.Vector2(point)-center).rotate(angle)
        return self.grid[pos].collidepoint(offset+self.tile.get_rect().center)

    #从本席记忆读取编号，只标记已知牌与关联牌
    def cards(self, screen):
        for pos in self.known.active_positions():
            center, angle = self.places[pos]
            hover = self.state == "choose" and self.page in ("技能", "翻牌", "窥视")
            hover = hover and not self.paused and pos not in self.hand and self.hit(pos, self.mouse)
            mark = memory(self.known, pos, 1) if self.assist else ""
            self.tile.fill((0, 0, 0, 0))
            self.draw_card(self.tile, pos, hover, mark = mark)
            place(screen, pg.transform.rotozoom(self.tile, angle, 1), *center)

    #日月使用已有徽记，另两席使用星与眼
    def emblem(self, screen, seat, x, y, size):
        color = COLORS[seat]
        if seat < 2:
            image = crest(size, seat, self.actor == seat)
            place(screen, image, x, y, pg.BLEND_PREMULTIPLIED)
        else:
            radius = size//3
            pg.draw.circle(screen, color, (x, y), radius, 2)
            if seat == 2:
                star(screen, x, y, radius*0.7)
            else:
                pg.draw.ellipse(screen, color, (x-radius, y-radius//2, 2*radius, radius), 2)
                pg.draw.circle(screen, color, (x, y), radius//4)

    #数值变化只在快照更新时触发
    def stat(self, screen, seat, key, value, x, y, size):
        delta, start = self.flashes.get((seat, key), (0, 0))
        progress = (self.elapsed-start)/1.65
        if delta and progress < 1:
            color = GOLD if delta > 0 else RED
            place(screen, glow(color, 33), x, y)
            dx = 100 if key == "hp" else 57
            text(screen, f"{delta:+d}", x+dx, y-round(13*progress), 19, color)
        text(screen, value, x, y, size)

    #多人时按右栏可用高度收紧牌位和资源行
    def seat(self, screen, index, area):
        player = self.view.players[index]
        compact = area.h < FIELD.h
        dense = area.h < FIELD.h//2
        x, y = area.center
        color = COLORS[index]
        active = self.actor == index and player.hp and self.result is None
        if active:
            place(screen, glow(color, min(138, area.h//2)), x, y-area.h//5)
        if index > 1:
            pg.draw.line(screen, LINE, area.topleft, area.topright, 2)
        status = "出局" if not player.hp else "待机"
        if active:
            status = "追加行动" if self.view.extra else "行动中"
        if self.page in ("锁定", "命中") and self.data[0] == index and player.hp:
            status = "攻击目标"
        if compact:
            self.emblem(screen, index, x-99, area.top+36, 76)
            text(screen, NAMES[index], x-27, area.top+36, 23, color)
            text(screen, status, x+70, area.top+36, 19, GOLD if active else CREAM)
            base = area.top+(68 if dense else 79)
        else:
            text(screen, status, x, y-279, 22, color)
            if active:
                for dx in (-65, 65):
                    star(screen, x+dx, y-279, 9)
            self.emblem(screen, index, x, y-186, 160)
            text(screen, NAMES[index], x, y-103, 30, color)
            base = y-42

        #生命与资源
        self.stat(screen, index, "hp", f"生命    {player.hp} / {rules.MAX_HP}", x, base, 23)
        bar = pg.Rect(x-117, base+21, 234, 6)
        pg.draw.rect(screen, (84, 44, 69), bar)
        bar.w = bar.w*player.hp//rules.MAX_HP
        pg.draw.rect(screen, RED, bar)
        gap = 25 if dense else 34
        values = (f"护盾 {player.shield}/{rules.MAX_SHIELD}", f"星尘 {player.dust}/{rules.MAX_DUST}",
                  f"增伤 +{player.bonus}", f"追加 {player.extra}", f"免费窥视 {player.peeks}")
        for i, key in enumerate(self.resources[1:]):
            if key == "peeks" and not player.peeks:
                continue
            offset = 0 if i == 4 else (i%2*2-1)*65
            self.stat(screen, index, key, values[i], x+offset, base+48+i//2*gap, 18 if dense else 20)

        #牌位固定居中，紧凑席位用文字标明方向
        line = area.bottom-(54 if dense else 140 if compact else 221)
        pg.draw.line(screen, LINE, (x-124, line), (x+124, line))
        for i, value in enumerate(player.slots):
            cx = x+(i-1)*86
            text(screen, rules.SLOTS[i], cx, line+18, 17, color)
            upright = value is not None and rules.home(value) == i
            if not dense:
                height = 72 if compact else 120
                cy = line+37+height//2
                if value:
                    place(screen, face(value, height, upright), cx, cy)
                else:
                    rect = pg.Rect(0, 0, height*4//7, height)
                    rect.center = cx, cy
                    pg.draw.rect(screen, (120, 83, 92), rect, 1, 6)
                    star(screen, cx, cy, 8)
            name = ("↑" if upright else "↓")+effect.CARDS[value][0] if value else "空位"
            label(screen, name, cx, area.bottom-(14 if compact else 40), 17, color, 82)
        if not player.hp:
            screen.blit(shade(area.inflate(-4, -4).size, 118), area.move(2, 2))

    #====================选择与结算====================

    #每次绘制同步生成可点击区域，禁用项不加入列表
    def button(self, screen, x, y, width, caption, key, value = None, selected = False, enabled = True):
        rect = pg.Rect(0, 0, width, 52)
        rect.center = x, y
        hover = enabled and rect.collidepoint(self.mouse)
        fill = (120, 64, 76) if selected or hover else (49, 18, 49)
        color = GOLD if enabled else (156, 120, 144)
        pg.draw.rect(screen, fill, rect, border_radius = 15)
        pg.draw.rect(screen, color if selected or hover else (113, 73, 80), rect, 2, 15)
        label(screen, caption, x, y, 21, color, width-14)
        if enabled and self.state == "choose":
            self.buttons.append((rect, key, value))

    #展示正逆位及两个独立开关
    def placement(self, screen):
        value = self.card
        home = rules.home(value)
        upright = self.slot == home
        place(screen, face(value, 206, upright), CX-244, 339)
        text(screen, title(value, upright), CX+73, 272, 30, GOLD)
        for i, name in enumerate(rules.SLOTS):
            direction = "正" if home == i else "逆"
            self.button(screen, CX+73+(i-1)*166, 366, 151, name+" · "+direction,
                        "牌位", i, self.slot == i, i in self.choices)
        amount = (rules.UPRIGHT if upright else rules.REVERSED)[self.slot]
        slot = ("护盾", "增伤", "免费窥视")[self.slot]+f" +{amount}"
        if upright:
            slot += " · 追加行动 +1"
        elif self.slot == 2:
            slot += " · 公开揭示一张"
        else:
            slot += f" · 支付 {rules.LIFE_COST[self.slot]} 生命"
        for i, line in enumerate((slot, description(value, upright))):
            blocked = i == 0 and self.slot == 2 and not self.view.uncertain
            if upright:
                text(screen, line, CX, 481+i*64, 23)
            else:
                prefix = "✓  " if self.flags[i] else "○  "
                self.button(screen, CX, 481+i*64, 618, prefix+line, "勾选", i,
                            self.flags[i], not blocked)
        hp = self.view.players[0].hp
        cost = self.price()
        text(screen, f"生命 {hp} → {hp-cost}", CX-135, 626, 23, RED if cost >= hp else CREAM)
        self.button(screen, CX+124, 626, 233, "放入"+rules.SLOTS[self.slot],
                    "放置", selected = True, enabled = cost < hp)

    #特效单独选目标，基础攻击与献祭共用目标
    def targeting(self, screen):
        count = len(self.choices)
        for i, index in enumerate(self.choices):
            x = CX+(2*i-count+1)*112
            player = self.view.players[index]
            self.emblem(screen, index, x, 294, 106)
            text(screen, f"生命 {player.hp}　盾 {player.shield}", x, 349, 19)
            key = "目标" if self.limit is not None else "提交"
            self.button(screen, x, 405, 192, NAMES[index], key, index, index == self.victim)
        if self.limit is None:
            text(screen, title(*self.spell), CX, 510, 27, GOLD)
            label(screen, description(*self.spell)+"　·　点击目标发动", CX, 588, width = 680)
            return
        if self.limit:
            text(screen, "献祭生命", CX-203, 493, 22)
            for n in range(self.limit+1):
                self.button(screen, CX+53+(2*n-self.limit)*44, 493, 67, n, "献祭", n, n == self.bet)
        hero = self.view.players[0]
        damage = rules.ATTACK+hero.bonus+self.bet*rules.SACRIFICE_DAMAGE
        line = forecast(self.view.players[self.victim], damage)
        text(screen, f"自身生命 {hero.hp} → {hero.hp-self.bet}　{line}", CX, 557, 21)
        self.button(screen, CX, 627, 262, f"攻击 · {damage} 点伤害", "攻击", selected = True)

    #同一块面板连续更新，不重复启动弹出动画
    def dialog(self, screen):
        rect = pg.Rect(348, 204, 744, 478)
        screen.blit(shade((FIELD.w, 546), 145), (FIELD.left, 170))
        pg.draw.rect(screen, (48, 14, 45), rect, border_radius = 28)
        pg.draw.rect(screen, LINE, rect, 2, 28)
        if self.page == "牌位":
            self.placement(screen)
        elif self.page == "目标":
            self.targeting(screen)
        elif self.page == "世界":
            for i, (value, upright) in enumerate(self.choices):
                x = CX+(2*i-1)*172
                place(screen, face(value, 210, upright), x, 352)
                label(screen, description(value, upright), x, 511, 21, CREAM, 320)
                self.button(screen, x, 597, 274, title(value, upright), "提交", (value, upright))
        elif self.page in ("放置", "塔罗"):
            if self.page == "放置":
                slot, upright = self.data
                value = self.card
                line = NAMES[self.actor]+" · "+rules.SLOTS[slot]
            else:
                value, upright, target = self.data
                line = description(value, upright)
                if target is not None:
                    line += " → "+NAMES[target]
            place(screen, face(value, 239, upright), CX, 364)
            text(screen, title(value, upright), CX, 538, 31, GOLD)
            label(screen, line, CX, 606, width = 700)
        elif self.page in ("锁定", "命中"):
            seat, damage, info = self.data
            player = self.view.players[seat]
            self.emblem(screen, self.actor, CX-207, 354, 158)
            self.emblem(screen, seat, CX+207, 354, 158)
            text(screen, NAMES[self.actor]+"  →  "+NAMES[seat], CX, 354, 27, GOLD)
            text(screen, f"{damage} 点伤害", CX, 475, 35)
            if self.page == "锁定":
                line = f"献祭 {info}　"+forecast(player, damage)
            else:
                line = f"护盾 {info.shield} → {player.shield}　生命 {info.hp} → {player.hp}"
            text(screen, line, CX, 565, 25, GOLD)

    #全场展示裁判前的三张牌和群体伤害
    def judgment(self, screen):
        player = self.view.players[self.actor]
        combo = combos.match(player.slots)
        count, damage = self.data
        screen.blit(shade(FRAME.size, 235), FRAME)
        text(screen, "命 运 裁 判", CX, 164, 52, GOLD)
        text(screen, f"{NAMES[self.actor]}　正位 {count} · 逆位 {3-count}", CX, 231, 25)
        for i, value in enumerate(player.slots):
            x = CX+(i-1)*224
            upright = rules.home(value) == i
            place(screen, face(value, 271, upright), x, 421)
            text(screen, title(value, upright), x, 596, 22, GOLD)
        prefix = combo.name+"　" if combo else ""
        text(screen, prefix+f"群体伤害 {damage}", CX, 668, 32)
        targets = [(i, x) for i, x in enumerate(self.view.players) if x.hp and i != self.actor]
        for j, (i, x) in enumerate(targets):
            label(screen, NAMES[i]+"　"+forecast(x, damage), CX+(2*j-len(targets)+1)*214,
                  748, 21, COLORS[i], 410)

    #====================完整画面====================

    #根据阶段绘制技能或公开结果
    def footer(self, screen):
        page = self.page
        if page == "技能" and not self.peeking:
            hero = self.view.players[0]
            costs = (hero.purchases+1, 0 if hero.peeks else rules.PEEK_COST,
                     rules.HEAL_COST, rules.SHUFFLE_COST)
            for i, key in enumerate(("追加", "窥视", "回复", "洗牌")):
                cost = f"星尘 {costs[i]}" if costs[i] else "免费"
                self.button(screen, CX+(2*i-3)*168, 819, 283, key+"　"+cost, key, key,
                            enabled = key in self.choices)
        elif self.peeking:
            self.button(screen, CX, 819, 244, "取消窥视", "窥视")
        else:
            line = {
                "行动开始": "首次翻牌前可使用星尘技能",
                "牌位": "正位自动生效　·　逆位可单独选择效果，支付后至少保留一点生命",
                "配对失败": "两张牌可能互换，原位置保留关联记忆",
                "私人窥视": "仅自己可见",
                "公开揭示": "所有席位同步更新记忆",
                "世界": "选择其中一项发动",
                "目标": "点击一名存活对手选择目标",
                "锁定": "普通攻击与献祭使用同一目标",
                "命中": "护盾优先吸收伤害",
                "清空牌阵": "剩余追加行动按上限转为护盾"
            }.get(page, self.message())
            if page == "行动开始" and self.view.chain >= rules.CHAIN_START:
                line = f"连续行动 {self.view.chain} 次　·　其余存活玩家获得星尘"
            label(screen, line, CX, 819, 23, GOLD, 1250)
        mode = "开" if self.assist else "关"
        text(screen, f"M  辅助记忆 · {mode}　　 空格  暂停　　 R  同牌重开　　 N  新局　　 Esc  返回", CX, 863, 18)

    #生成与当前行动对应的公开提示
    def message(self):
        if self.peeking:
            return "请选择窥视位置"
        if self.page == "目标":
            return "选择特效目标" if self.limit is None else "确认普通攻击"
        if self.page == "技能生效":
            return NAMES[self.actor]+"使用了"+self.data[0]
        if self.page == "行动开始" and self.view.extra:
            return "追加行动开始"
        return {"技能": "请选择第一张牌", "翻牌": "请选择第二张牌", "牌位": "选择命运牌位",
                "世界": "世界 · 选择一种效果", "锁定": "锁定攻击目标", "命中": "攻击结算",
                "放置": "牌位已定", "塔罗": "塔罗效果"}.get(self.page, self.page)

    #特效目标与普通攻击使用各自的进度标记
    def progress(self, screen):
        page = self.page
        if page == "目标":
            page = "特效目标" if self.limit is None else "准备攻击"
        for i, (name, pages) in enumerate(PHASES.items()):
            x = CX+(2*i-len(PHASES)+1)*54
            if i:
                pg.draw.line(screen, LINE, (x-71, 754), (x-37, 754), 2)
            current = page in pages
            if current:
                place(screen, glow(GOLD, 40), x, 754)
            text(screen, name, x, 754, 23 if current else 19, GOLD if current else MOON)

    #绘制固定画布，按钮命中区域和图像始终使用相同坐标
    def paint(self, screen):
        self.mouse = self.display.to_ui(pg.mouse.get_pos()) or (-1, -1)
        self.buttons.clear()
        screen.blit(self.bg, (0, 0))
        screen.blit(shade(DESIGN_SIZE, 104), (0, 0))
        pg.draw.rect(screen, LINE, FRAME, 2)
        for y in (FIELD.top, FIELD.bottom):
            pg.draw.line(screen, LINE, (FRAME.left, y), (FRAME.right, y), 2)
        for x in (FIELD.left, FIELD.right):
            pg.draw.line(screen, LINE, (x, FIELD.top), (x, FIELD.bottom), 2)
        for x in (FRAME.left, FRAME.right):
            for y in (FRAME.top, FRAME.bottom):
                star(screen, x, y, 12)
        text(screen, "命运对决", 146, 47, 27, GOLD)
        order = "  →  ".join("【"+NAMES[i]+"】" if i == self.actor else NAMES[i] for i in self.view.order)
        text(screen, f"第 {self.view.round} 轮　　 "+order, CX, 47, 22)
        text(screen, f"余 {self.left} 对", 1300, 47, 22, GOLD)
        self.seat(screen, 0, pg.Rect(FRAME.left, FIELD.top, FIELD.left-FRAME.left, FIELD.h))
        count = len(self.view.players)-1
        for i in range(count):
            top = FIELD.top+FIELD.h*i//count
            bottom = FIELD.top+FIELD.h*(i+1)//count
            self.seat(screen, i+1, pg.Rect(FIELD.right, top, FRAME.right-FIELD.right, bottom-top))
        self.cards(screen)
        if self.actor is not None:
            text(screen, NAMES[self.actor]+" · 行动", CX, 108, 21, COLORS[self.actor])
        text(screen, self.message(), CX, 147, 31, GOLD)
        if self.page in ("牌位", "世界", "目标", "放置", "塔罗", "锁定", "命中"):
            self.dialog(screen)
        self.progress(screen)
        self.footer(screen)
        if self.page == "裁判":
            self.judgment(screen)

    #后台接收连续回答时保留上一帧，避免选项清空造成闪窗
    def draw(self, screen):
        if self.state != "wait" or self.page == "发牌":
            self.paint(self.board)
        screen.blit(self.board, (0, 0))
        if self.paused or self.state == "over":
            screen.blit(shade(FRAME.size, 218), FRAME)
            result = "已暂停"
            if self.state == "over":
                winners = "、".join(NAMES[i] for i in self.result or ())
                result = self.error or (winners+" 获胜" if winners else "全员出局")
            label(screen, result, CX, 402, 44, GOLD, 1200)
            text(screen, "空格继续" if self.paused else "R 同牌重开　 N 新局　 Esc 返回", CX, 502, 25)