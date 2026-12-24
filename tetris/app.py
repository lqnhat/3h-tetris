
"""Cửa sổ game (pygame-ce): trang đăng nhập, menu, bàn chơi, tạm dừng, game over, bảng xếp hạng.

Chỉ vẽ và nhận phím; luật chơi nằm ở game.py, lưu trữ ở database.py, âm thanh ở sound.py.
Phím T đổi giữa ba giao diện:
  Classic  nền xanh, khối vát cạnh (mặc định)
  Neon     nền đen, khối viền phát sáng
  Tiles    hoa văn gạch bông, mỗi khối một mẫu
"""

import math
import os
import random
import time
from dataclasses import dataclass

import pygame

from .game import (FLASH_TIME, HEIGHT, HIDDEN, KINDS, MAX_LEVEL, ROTATIONS, ROWS, WIDTH, Game)
from . import database
from .sound import Sound

W, H = 960, 720
CELL = 32
BOARD = pygame.Rect((W - WIDTH * CELL) // 2, (H - HEIGHT * CELL) // 2, WIDTH * CELL, HEIGHT * CELL)
LEFT_X, RIGHT_X, SIDE_W = 64, 688, 208


# --------------------------------------------------------------------- app
class App:
    def __init__(self, surface):
        self.surf = surface
        self.theme = THEMES[0]
        self.art = Art(self.theme)
        self.sound = Sound()
        database.setup()                   # tạo bảng players nếu MySQL cũ chưa có
        self.user = None                 # tên người chơi đã đăng nhập; None = chưa đăng nhập
        self.name, self.password, self.field = '', '', 'name'   # ô nhập ở trang login
        self.notice = ''                 # thông báo ở trang login (sai mật khẩu, tên đã có...)
        self.rows = None                 # các dòng bảng xếp hạng; None = không mở màn hình xếp hạng
        self.best = database.load_best()
        self.level = 1
        self.game = None                 # None = menu
        self.old_best = self.best
        self.recorded = False            # the current game is already saved
        self.held = {}                   # key -> time of its next repeat
        self.shards = []
        self.shake_until = 0.0
        self.flashing = False
        self.buttons = []                # (rect, action), rebuilt on every draw
        self.mouse = (-1, -1)
        self.running = True
        self.last = time.monotonic()

    # ------------------------------------------------------------- actions
    def start(self):
        self.sound.play('click')
        self.save()
        self.old_best = self.best
        self.game = Game(self.level, now=time.monotonic())
        self.recorded = False
        self.held.clear()
        self.shards.clear()
        self.flashing = False

    def to_menu(self):
        self.sound.play('click')
        self.save()
        self.game = None

    def quit(self):
        self.save()
        self.running = False

    def on_login_page(self):
        return self.user is None and database.using_database()

    def log_in(self, new_player=False):
        self.sound.play('click')
        action = database.register if new_player else database.login
        ok, self.notice = action(self.name, self.password)
        if ok:
            self.user = self.name.strip()
            self.best = database.load_best(self.user)
            self.password = ''

    def log_out(self):
        self.sound.play('click')
        self.user, self.password, self.field, self.notice = None, '', 'name', ''

    def open_ranking(self):
        self.sound.play('click')
        self.rows = database.ranking()

    def close_ranking(self):
        self.sound.play('click')
        self.rows = None

    def save(self):
        """Store the current game once: when it is lost, or left with points (an untouched game is not stored)."""
        game = self.game
        if game is None or self.recorded or not (game.over or game.score > 0):
            return
        self.recorded = True
        self.best = max(self.best, game.score)
        database.save_game(game.score, game.lines, game.level, self.user or 'Player')

    def change_level(self, step):
        self.sound.play('click')
        self.level = max(1, min(MAX_LEVEL, self.level + step))

    def next_theme(self):
        self.sound.play('click')
        self.theme = THEMES[(THEMES.index(self.theme) + 1) % len(THEMES)]
        self.art.use(self.theme)

    def next_sound(self):
        self.sound.next_mode()
        self.sound.play('click')

    def pause(self):
        self.sound.play('click')
        self.game.toggle_pause()
        self.held.clear()

    # --------------------------------------------------------------- input
    def handle(self, event, now):
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.MOUSEMOTION:
            self.mouse = event.pos
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, action in self.buttons:
                if rect.collidepoint(event.pos):
                    action()
                    break
        elif event.type == pygame.WINDOWFOCUSLOST:
            if self.game and not self.game.paused and not self.game.over:
                self.pause()
        elif event.type == pygame.TEXTINPUT and self.on_login_page():
            if self.field == 'name':
                self.name = (self.name + event.text)[:20]
            else:
                self.password = (self.password + event.text)[:40]
        elif event.type == pygame.KEYUP:
            self.held.pop(event.key, None)
        elif event.type == pygame.KEYDOWN:
            self.key(event.key, now)

    def key(self, key, now):
        enter = key in (pygame.K_RETURN, pygame.K_KP_ENTER)
        game = self.game
        if self.on_login_page():                # chữ gõ vào ô nhập đến qua TEXTINPUT ở handle()
            if key == pygame.K_TAB:
                self.field = 'password' if self.field == 'name' else 'name'
            elif key == pygame.K_BACKSPACE:
                if self.field == 'name':
                    self.name = self.name[:-1]
                else:
                    self.password = self.password[:-1]
            elif enter:
                self.log_in()
            elif key == pygame.K_ESCAPE:
                self.quit()
        elif self.rows is not None:             # màn hình bảng xếp hạng
            if key == pygame.K_q:
                self.quit()
            elif key in (pygame.K_ESCAPE, pygame.K_b) or enter:
                self.close_ranking()
        elif key == pygame.K_t:
            self.next_theme()
        elif key == pygame.K_n:
            self.next_sound()
        elif game is None:
            if enter or key == pygame.K_SPACE:
                self.start()
            elif key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.change_level(1 if key == pygame.K_RIGHT else -1)
            elif key in (pygame.K_q, pygame.K_ESCAPE):
                self.quit()
            elif key == pygame.K_l:
                self.open_ranking()
        elif game.over:
            if enter or key == pygame.K_r:
                self.start()
            elif key in (pygame.K_m, pygame.K_ESCAPE):
                self.to_menu()
            elif key == pygame.K_q:
                self.quit()
        elif game.paused:
            if key in (pygame.K_p, pygame.K_ESCAPE) or enter:
                self.pause()
            elif key == pygame.K_r:
                self.start()
            elif key == pygame.K_m:
                self.to_menu()
            elif key == pygame.K_q:
                self.quit()
        elif key in (pygame.K_p, pygame.K_ESCAPE, pygame.K_q):
            self.pause()
        elif key == pygame.K_SPACE:
            if game.hard_drop() > 2:
                self.shake_until = now + 0.1
        elif key in ONCE:
            name, *args = ONCE[key]
            getattr(game, name)(*args)
        elif key in REPEATING:
            name, *args = REPEATING[key]
            getattr(game, name)(*args)
            self.held[key] = now + REPEAT_DELAY

    # -------------------------------------------------------------- update
    def update(self, now):
        dt, self.last = min(0.05, now - self.last), now
        for s in self.shards:
            s['vy'] += 1500 * dt
            s['x'] += s['vx'] * dt
            s['y'] += s['vy'] * dt
            s['life'] -= dt
        self.shards = [s for s in self.shards if s['life'] > 0]
        game = self.game
        if game is None:
            self.sound.music('stop')
            return
        game.tick(now)
        for key, due in list(self.held.items()):
            if now >= due:
                name, *args = REPEATING[key]
                getattr(game, name)(*args)
                self.held[key] = now + REPEAT_RATE
        if game.flash_rows and not self.flashing:
            self.break_rows()
        self.flashing = bool(game.flash_rows)
        for event in game.take_events():
            self.sound.play(event)
        self.sound.music('stop' if game.over else 'pause' if game.paused else 'play')
        if game.over:
            self.save()

    def break_rows(self):
        for y in self.game.flash_rows:
            for x, kind in enumerate(self.game.grid[y]):
                for _ in range(3):
                    self.shards.append({
                        'x': BOARD.x + (x + random.random()) * CELL,
                        'y': BOARD.y + (y - HIDDEN + random.random()) * CELL,
                        'vx': random.uniform(-220, 220), 'vy': random.uniform(-420, -60),
                        'size': random.randint(5, 11), 'color': self.theme.colors[kind],
                        'life': random.uniform(.5, .9)})

    # ------------------------------------------------------------- drawing
    def draw(self, now):
        self.buttons = []
        self.surf.blit(self.art.background, (0, 0))
        if self.on_login_page():
            self.draw_login(now)
        elif self.rows is not None:
            self.draw_ranking()
        elif self.game is None:
            self.draw_menu()
        else:
            self.draw_board(now)
            self.draw_sides()
            for s in self.shards:
                pygame.draw.rect(self.surf, s['color'], (s['x'], s['y'], s['size'], s['size']))
            if self.game.over:
                self.draw_game_over()
            elif self.game.paused:
                self.draw_card('Paused', [], (('Resume', self.pause), ('Restart', self.start),
                                              ('Menu', self.to_menu), ('Q - Quit', self.quit)))

    def button(self, text, rect, action, primary=False):
        rect = pygame.Rect(rect)
        hover = rect.collidepoint(self.mouse)
        fill = self.theme.accent if primary else self.theme.button
        if hover:
            fill = tuple(min(255, v + 18) for v in fill)
        pygame.draw.rect(self.surf, fill, rect, border_radius=8)
        self.art.text(self.surf, text, rect.center, 22,
                      self.theme.accent_text if primary else self.theme.button_text, primary, 'center')
        self.buttons.append((rect, action))

    def draw_title(self, top):
        size = 24
        left = (W - (len(TITLE) * 5 - 1) * size) // 2
        for i, (letter, kind) in enumerate(zip(TITLE, TITLE_KINDS)):
            for y, bits in enumerate(FONT[letter]):
                for x, bit in enumerate(bits):
                    if bit == '#':
                        self.surf.blit(self.art.tile(kind, size), (left + (i * 5 + x) * size, top + y * size))

    def draw_floor(self):
        """A tiled floor along the bottom of the wall."""
        pygame.draw.rect(self.surf, self.theme.panel, (0, 568, W, 8))
        for row in range(3):
            for col in range(W // 48):
                self.surf.blit(self.art.tile(KINDS[(col + row * 3) % 7], 48), (col * 48, 576 + row * 48))

    def draw_login(self, now):
        art, x = self.art, W // 2 - 168
        self.draw_title(64)
        for label, field, top in (('Name', 'name', 214), ('Password', 'password', 300)):
            art.text(self.surf, label, (x, top), 18, self.theme.muted)
            box = pygame.Rect(x, top + 24, 336, 48)
            active = self.field == field
            pygame.draw.rect(self.surf, self.theme.board, box, border_radius=8)
            pygame.draw.rect(self.surf, self.theme.accent if active else self.theme.grid, box, 2, border_radius=8)
            text = self.name if field == 'name' else '•' * len(self.password)
            caret = '|' if active and int(now * 2) % 2 == 0 else ''     # con trỏ nhấp nháy
            art.text(self.surf, text + caret, (box.x + 14, box.centery), 22, anchor='midleft')
            self.buttons.append((box, lambda f=field: setattr(self, 'field', f)))   # bấm vào ô để gõ
        self.button('Log in', (x, 396, 336, 52), self.log_in, primary=True)
        self.button('Sign up', (x, 460, 162, 44), lambda: self.log_in(new_player=True))
        self.button('Esc - Quit', (x + 174, 460, 162, 44), self.quit)
        art.text(self.surf, self.notice, (W // 2, 528), 18, self.theme.accent, True, 'center')
        art.text(self.surf, 'Tab: next box,  Enter: log in,  Esc: quit', (W // 2, 556), 17,
                 self.theme.muted, anchor='center')
        self.draw_floor()

    def draw_menu(self):
        art, surf = self.art, self.surf
        if self.user:
            art.text(surf, self.user, (W - 160, 34), 20, bold=True, anchor='midright')
            self.button('Log out', (W - 148, 14, 128, 40), self.log_out)
        self.draw_title(96)
        art.text(surf, f'Best score  {self.best:,}', (W // 2, 256), 22, self.theme.muted, anchor='center')
        where = 'Saved in MySQL' if database.using_database() else 'No database: saving to a file'
        art.text(surf, where, (W // 2, 282), 16, self.theme.muted, anchor='center')
        art.text(surf, f'Start at level {self.level}', (W // 2, 330), 24, anchor='center')
        self.button('−', (W // 2 - 168, 308, 44, 44), lambda: self.change_level(-1))
        self.button('+', (W // 2 + 124, 308, 44, 44), lambda: self.change_level(1))
        self.button('Play', (W // 2 - 168, 376, 336, 56), self.start, primary=True)
        self.button(f'Look: {self.theme.name}', (W // 2 - 168, 444, 162, 44), self.next_theme)
        self.button(f'Sound: {self.sound.mode.lower()}', (W // 2 + 6, 444, 162, 44), self.next_sound)
        self.button('L - Ranking', (W // 2 - 168, 500, 162, 44), self.open_ranking)
        self.button('Q - Quit', (W // 2 + 6, 500, 162, 44), self.quit)
        art.text(surf, 'Enter to play,  Left / Right for level,  Q to quit',
                 (W // 2, 556), 17, self.theme.muted, anchor='center')
        self.draw_floor()

    def draw_ranking(self):
        art, surf = self.art, self.surf
        art.text(surf, 'Ranking', (W // 2, 70), 44, bold=True, anchor='center')
        table = pygame.Rect(W // 2 - 260, 120, 520, 440)
        pygame.draw.rect(surf, self.theme.panel, table, border_radius=10)
        columns = ((table.x + 30, '#'), (table.x + 80, 'Player'), (table.x + 340, 'Best'), (table.x + 450, 'Games'))
        for cx, title in columns:
            art.text(surf, title, (cx, 140), 18, self.theme.muted, True)
        if not self.rows:
            text = 'No games yet' if database.using_database() else 'Needs MySQL (no database connection)'
            art.text(surf, text, (W // 2, 300), 20, self.theme.muted, anchor='center')
        for i, (player, best, games) in enumerate(self.rows):
            y = 178 + i * 37
            if player == self.user:                     # dòng của người đang chơi
                pygame.draw.rect(surf, self.theme.button, (table.x + 12, y - 6, table.w - 24, 34), border_radius=6)
            color = self.theme.accent if i < 3 else self.theme.text
            for (cx, _), value in zip(columns, (i + 1, player, f'{best:,}', games)):
                art.text(surf, str(value), (cx, y), 20, color, i < 3)
        self.button('Back (Esc)', (W // 2 - 168, 592, 336, 48), self.close_ranking, primary=True)
        art.text(surf, 'Q to quit', (W // 2, 664), 17, self.theme.muted, anchor='center')

    def draw_board(self, now):
        game, surf = self.game, self.surf
        shake = round(5 * math.sin(now * 90)) if now < self.shake_until else 0
        board = BOARD.move(0, shake)
        pygame.draw.rect(surf, self.theme.panel, board.inflate(20, 20), border_radius=6)
        pygame.draw.rect(surf, self.theme.board, board)
        for x in range(1, WIDTH):
            pygame.draw.line(surf, self.theme.grid, (board.x + x * CELL, board.y), (board.x + x * CELL, board.bottom - 1))
        for y in range(1, HEIGHT):
            pygame.draw.line(surf, self.theme.grid, (board.x, board.y + y * CELL), (board.right - 1, board.y + y * CELL))

        def cell_pos(x, y):
            return board.x + x * CELL, board.y + (y - HIDDEN) * CELL

        for y in range(HIDDEN, ROWS):
            if y in game.flash_rows:                # full rows shrink away while the shards fly
                left = max(0.0, (game.flash_until - game.now) / FLASH_TIME)
                h = int(CELL * min(1.0, left))
                pygame.draw.rect(surf, self.theme.accent, (board.x, cell_pos(0, y)[1] + (CELL - h) // 2, board.w, h))
                continue
            for x, kind in enumerate(game.grid[y]):
                if kind:
                    surf.blit(self.art.tile(kind), cell_pos(x, y))

        piece = game.piece
        if piece and not game.flash_rows:
            if not game.over:
                for x, y in piece.cells(y=game.ghost_y()):
                    if y >= HIDDEN:
                        pygame.draw.rect(surf, self.theme.colors[piece.kind],
                                         pygame.Rect(cell_pos(x, y), (CELL, CELL)).inflate(-6, -6), 2, 3)
            for x, y in piece.cells():
                if y >= HIDDEN:
                    surf.blit(self.art.tile(piece.kind), cell_pos(x, y))

    def draw_sides(self):
        art, surf, game = self.art, self.surf, self.game
        art.text(surf, 'Hold', (LEFT_X, 40), 20, self.theme.muted)
        pygame.draw.rect(surf, self.theme.panel, (LEFT_X, 70, SIDE_W, 96), border_radius=4)
        if game.hold:
            art.piece(surf, game.hold, (LEFT_X + SIDE_W // 2, 118), 28, 255 if game.can_hold else 90)

        art.text(surf, 'Score', (LEFT_X, 200), 20, self.theme.muted)
        art.text(surf, f'{game.score:,}', (LEFT_X, 222), 46, bold=True)
        for i, (label, value) in enumerate((('Best', f'{max(self.best, game.score):,}'),
                                            ('Level', game.level), ('Lines', game.lines))):
            y = 306 + i * 40
            art.text(surf, label, (LEFT_X, y), 20, self.theme.muted)
            art.text(surf, str(value), (LEFT_X + SIDE_W, y), 22, bold=True, anchor='topright')
        if game.message:
            art.text(surf, game.message, (LEFT_X, 456), 26, self.theme.accent, True)

        art.text(surf, 'Next', (RIGHT_X, 40), 20, self.theme.muted)
        pygame.draw.rect(surf, self.theme.panel, (RIGHT_X, 70, SIDE_W, 270), border_radius=4)
        for i, kind in enumerate(game.next_kinds):
            art.piece(surf, kind, (RIGHT_X + SIDE_W // 2, 122 + i * 84), 28 if i == 0 else 22)
        for i, (key, what) in enumerate(KEY_HELP):
            art.text(surf, key, (RIGHT_X, 364 + i * 28), 18)
            art.text(surf, what, (RIGHT_X + 112, 364 + i * 28), 18, self.theme.muted)
        self.button('Pause', (RIGHT_X, 632, SIDE_W, 44), lambda: self.pause() if not game.over else None)

    def draw_game_over(self):
        game = self.game
        lines = [f'{game.score:,} points', f'{game.lines} lines, level {game.level}']
        if game.score > self.old_best:
            lines.append('New best score!')
        self.draw_card('Game over', lines, (('Play again', self.start), ('Menu', self.to_menu),
                                                ('Q - Quit', self.quit)))

    def draw_card(self, title, lines, choices):
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((*self.theme.panel, 170))
        self.surf.blit(shade, (0, 0))
        self.buttons = []                           # what is behind the card is not clickable
        height = 104 + 32 * len(lines) + 56 * len(choices)
        card = pygame.Rect(0, 0, 288, height)
        card.center = BOARD.center
        pygame.draw.rect(self.surf, self.theme.card, card, border_radius=10)
        self.art.text(self.surf, title, (card.centerx, card.y + 44), 34, self.theme.card_text, True, 'center')
        y = card.y + 92
        for line in lines:
            self.art.text(self.surf, line, (card.centerx, y), 20, self.theme.card_text, anchor='center')
            y += 32
        y -= 8
        for i, (text, action) in enumerate(choices):
            self.button(text, (card.x + 24, y + i * 56, card.w - 48, 46), action, primary=i == 0)


def main():
    # Game tự tạm dừng khi cửa sổ mất focus. Không có dòng này, cú bấm đầu tiên khi quay lại cửa sổ
    # (thường là bấm Resume) chỉ dùng để focus và bị bỏ qua, nên Resume như không hoạt động.
    os.environ.setdefault('SDL_MOUSE_FOCUS_CLICKTHROUGH', '1')
    pygame.init()
    screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption('CUSSES')
    pygame.key.set_repeat()                         # off: App does its own, faster key repeat
    app, clock = App(screen), pygame.time.Clock()
    while app.running:
        now = time.monotonic()
        app.update(now)
        for event in pygame.event.get():
            app.handle(event, now)
        app.draw(now)
        pygame.display.flip()
        clock.tick(60 if app.game and not app.game.paused else 30)
    pygame.quit()