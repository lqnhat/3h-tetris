"""Cửa sổ game (pygame-ce): khung chương trình và vòng lặp game."""

import time
from dataclasses import dataclass

import pygame

from .game import HEIGHT, HIDDEN, ROTATIONS, ROWS, WIDTH, Game

W, H = 960, 720
CELL = 32
BOARD = pygame.Rect((W - WIDTH * CELL) // 2, (H - HEIGHT * CELL) // 2, WIDTH * CELL, HEIGHT * CELL)
LEFT_X, RIGHT_X, SIDE_W = 64, 688, 208


@dataclass(frozen=True)
class Theme:
    name: str
    paint: str            # how blocks are painted: 'bevel', 'neon' or 'pattern'
    top: tuple            # background gradient, top to bottom
    bottom: tuple
    panel: tuple          # frame around the board, hold and next boxes
    board: tuple
    grid: tuple
    text: tuple
    muted: tuple
    accent: tuple         # main button, messages, best score
    accent_text: tuple
    button: tuple
    button_text: tuple
    card: tuple
    card_text: tuple
    colors: dict


# The colours most players know: I light blue, O yellow, T purple, S green, Z red, J blue, L orange.
CLASSIC = Theme(
    'Classic', 'bevel', top=(62, 88, 182), bottom=(84, 116, 208), panel=(40, 52, 112),
    board=(32, 38, 72), grid=(44, 52, 92), text=(255, 255, 255), muted=(202, 214, 250),
    accent=(255, 200, 44), accent_text=(58, 40, 0), button=(98, 130, 226), button_text=(255, 255, 255),
    card=(44, 58, 124), card_text=(255, 255, 255),
    colors={'I': (54, 196, 240), 'O': (250, 196, 36), 'T': (164, 84, 226), 'S': (58, 190, 70),
            'Z': (232, 60, 62), 'J': (66, 108, 240), 'L': (250, 126, 36)})
NEON = Theme(
    'Neon', 'neon', top=(4, 6, 18), bottom=(10, 22, 44), panel=(16, 34, 60),
    board=(4, 8, 20), grid=(14, 26, 46), text=(232, 246, 255), muted=(124, 160, 190),
    accent=(80, 226, 240), accent_text=(2, 24, 32), button=(24, 50, 82), button_text=(232, 246, 255),
    card=(10, 22, 44), card_text=(232, 246, 255),
    colors={'I': (70, 220, 255), 'O': (255, 220, 70), 'T': (200, 110, 255), 'S': (90, 240, 120),
            'Z': (255, 84, 100), 'J': (90, 130, 255), 'L': (255, 156, 64)})
TILES = Theme(
    'Tiles', 'pattern', top=(28, 66, 62), bottom=(28, 66, 62), panel=(20, 50, 47),
    board=(243, 235, 218), grid=(226, 215, 193), text=(243, 235, 218), muted=(158, 188, 178),
    accent=(236, 182, 72), accent_text=(32, 38, 40), button=(226, 215, 193), button_text=(32, 38, 40),
    card=(243, 235, 218), card_text=(32, 38, 40),
    colors={'I': (44, 84, 150), 'O': (222, 158, 44), 'T': (62, 128, 84), 'S': (74, 158, 178),
            'Z': (142, 70, 112), 'J': (64, 68, 78), 'L': (196, 78, 54)})
THEMES = (CLASSIC, NEON, TILES)

REPEAT_DELAY, REPEAT_RATE = 0.16, 0.04      # seconds: held key before / between repeats

REPEATING = {pygame.K_LEFT: ('move', -1), pygame.K_a: ('move', -1),
             pygame.K_RIGHT: ('move', 1), pygame.K_d: ('move', 1),
             pygame.K_DOWN: ('soft_drop',), pygame.K_s: ('soft_drop',)}
ONCE = {pygame.K_UP: ('rotate', 1), pygame.K_x: ('rotate', 1), pygame.K_w: ('rotate', 1),
        pygame.K_z: ('rotate', -1)}         # ngày sau: phím C giữ khối (27/12)

KEY_HELP = (('Left / Right', 'move'), ('Down', 'soft drop'), ('Up / X', 'rotate'), ('Z', 'rotate back'),
            ('Space', 'hard drop'), ('C', 'hold'), ('P / Esc / Q', 'pause'), ('T', 'change look'), ('N', 'sound'))


# ------------------------------------------------------------------- tiles
def mix(color, other, amount):
    """Move color towards other; amount 0..1."""
    return tuple(round(a + (b - a) * amount) for a, b in zip(color, other))


def make_tile(theme, kind, size):
    """Paint one tile four times too big, then shrink it for smooth edges."""
    n = size * 4
    s = pygame.Surface((n, n))
    {'bevel': paint_bevel, 'neon': paint_neon, 'pattern': paint_pattern}[theme.paint](
        s, kind, theme.colors[kind], n)
    return pygame.transform.smoothscale(s, (size, size))


def paint_bevel(s, kind, base, n):
    """A raised block: light from the top left, shadow at the bottom right."""
    white, black = (255, 255, 255), (0, 0, 0)
    e = round(n * .16)
    s.fill(base)
    pygame.draw.polygon(s, mix(base, white, .5), ((0, 0), (n, 0), (n - e, e), (e, e)))
    pygame.draw.polygon(s, mix(base, white, .2), ((0, 0), (e, e), (e, n - e), (0, n)))
    pygame.draw.polygon(s, mix(base, black, .2), ((n, 0), (n, n), (n - e, n - e), (n - e, e)))
    pygame.draw.polygon(s, mix(base, black, .38), ((0, n), (e, n - e), (n - e, n - e), (n, n)))
    pygame.draw.rect(s, mix(base, black, .5), (0, 0, n, n), max(2, n // 40))


def paint_neon(s, kind, base, n):
    """A dark block with a glowing outline."""
    dark = (4, 8, 20)
    s.fill(mix(dark, base, .12))
    steps = 8
    for i in range(steps):                      # glow fades towards the middle
        inset = n * (.08 + .035 * i)
        pygame.draw.rect(s, mix(dark, base, .62 * (1 - i / steps) + .12),
                         (inset, inset, n - 2 * inset, n - 2 * inset))
    edge = round(n * .06)
    pygame.draw.rect(s, mix(base, (255, 255, 255), .3), (edge, edge, n - 2 * edge, n - 2 * edge),
                     round(n * .07), round(n * .08))


def paint_pattern(s, kind, base, n):
    """A cement tile: every piece has its own pattern as well as its own colour."""
    c, r = n // 2, n // 2
    light = mix(base, (255, 255, 255), .67)
    s.fill(base)
    corners = ((0, 0), (n, 0), (0, n), (n, n))

    def diamond(radius, color):
        pygame.draw.polygon(s, color, ((c, c - radius), (c + radius, c), (c, c + radius), (c - radius, c)))

    if kind == 'I':
        diamond(int(r * .8), light)
        diamond(int(r * .45), base)
    elif kind == 'O':
        for p in corners:
            pygame.draw.circle(s, light, p, int(r * .7))
        pygame.draw.circle(s, light, (c, c), int(r * .36))
    elif kind == 'T':
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            pygame.draw.circle(s, light, (c + dx * int(r * .4), c + dy * int(r * .4)), int(r * .36))
        pygame.draw.circle(s, base, (c, c), int(r * .22))
    elif kind == 'S':
        for k in (-n // 2, 0, n // 2):
            pygame.draw.line(s, light, (k, n), (k + n, 0), int(n * .13))
    elif kind == 'Z':
        arm = int(n * .2)
        pygame.draw.rect(s, light, (c - arm // 2, n * .14, arm, n * .72))
        pygame.draw.rect(s, light, (n * .14, c - arm // 2, n * .72, arm))
    elif kind == 'J':
        pygame.draw.rect(s, light, (n * .18, n * .18, n * .64, n * .64), int(n * .1))
        pygame.draw.rect(s, light, (n * .41, n * .41, n * .18, n * .18))
    elif kind == 'L':
        for p in (corners[0], corners[3]):
            pygame.draw.circle(s, light, p, int(n * .58), int(n * .13))
            pygame.draw.circle(s, light, p, int(n * .2))
    pygame.draw.rect(s, tuple(v * 3 // 4 for v in base), (0, 0, n, n), max(4, n // 24))


class Art:
    """Fonts, plus a cache of tiles at each size for the current theme."""

    def __init__(self, theme):
        self.use(theme)
        self.fonts = {}

    def use(self, theme):
        self.theme = theme
        self.tiles = {}
        self.background = pygame.Surface((W, H))
        for y in range(H):
            pygame.draw.line(self.background, mix(theme.top, theme.bottom, y / H), (0, y), (W, y))

    def tile(self, kind, size=CELL):
        if (kind, size) not in self.tiles:
            self.tiles[kind, size] = make_tile(self.theme, kind, size)
        return self.tiles[kind, size]

    def text(self, surf, text, pos, size=20, color=None, bold=False, anchor='topleft'):
        if (size, bold) not in self.fonts:
            self.fonts[size, bold] = pygame.font.SysFont(
                'avenirnext,opensans,segoeui,dejavusans,arial', size, bold)
        image = self.fonts[size, bold].render(text, True, color or self.theme.text)
        surf.blit(image, image.get_rect(**{anchor: pos}))

    def piece(self, surf, kind, centre, size, alpha=255):
        cells = ROTATIONS[kind][0]
        xs, ys = [x for x, _ in cells], [y for _, y in cells]
        left = centre[0] - (max(xs) - min(xs) + 1) * size // 2
        top = centre[1] - (max(ys) - min(ys) + 1) * size // 2
        tile = self.tile(kind, size)
        tile.set_alpha(alpha)
        for x, y in cells:
            surf.blit(tile, (left + (x - min(xs)) * size, top + (y - min(ys)) * size))
        tile.set_alpha(255)


# --------------------------------------------------------------------- app
class App:
    def __init__(self, surface):
        self.surf = surface
        self.theme = THEMES[0]
        self.art = Art(self.theme)
        self.level = 1
        self.best = 0                    # ngày sau: self.best = database.load_best()
        self.held = {}                   # key -> time of its next repeat
        self.running = True
        self.start()                     # ngày sau: mở menu trước, chưa vào ván ngay (26/12)

    # ------------------------------------------------------------- actions
    def start(self):
        # ngày sau: lưu ván cũ trước khi tạo ván mới (26/12)
        self.game = Game(self.level, now=time.monotonic())
        self.held.clear()

    def next_theme(self):
        # ngày sau: self.sound.play('click') (27/12)
        self.theme = THEMES[(THEMES.index(self.theme) + 1) % len(THEMES)]
        self.art.use(self.theme)

    # --------------------------------------------------------------- input
    def handle(self, event, now):
        if event.type == pygame.QUIT:
            self.running = False            # ngày sau: gọi quit() để lưu ván trước khi thoát (26/12)
        elif event.type == pygame.KEYUP:
            self.held.pop(event.key, None)
        elif event.type == pygame.KEYDOWN:
            self.key(event.key, now)

    def key(self, key, now):
        # ngày sau: phím ở trang đăng nhập, menu, tạm dừng, game over, bảng xếp hạng (26/12)
        game = self.game
        if key == pygame.K_SPACE:
            game.hard_drop()                # ngày sau: rung khi thả mạnh (26/12)
        elif key == pygame.K_t:
            self.next_theme()
        elif key in ONCE:
            name, *args = ONCE[key]
            getattr(game, name)(*args)
        elif key in REPEATING:
            name, *args = REPEATING[key]
            getattr(game, name)(*args)
            self.held[key] = now + REPEAT_DELAY

    # -------------------------------------------------------------- update
    def update(self, now):
        # ngày sau: mảnh vỡ khi xoá hàng, lưu ván khi thua (26/12), âm thanh (27/12)
        game = self.game
        game.tick(now)
        for key, due in list(self.held.items()):
            if now >= due:
                name, *args = REPEATING[key]
                getattr(game, name)(*args)
                self.held[key] = now + REPEAT_RATE

    # ------------------------------------------------------------- drawing
    def draw(self, now):
        # self.surf.fill((62, 88, 182))       # ngày sau: nền chuyển màu theo giao diện (phần vẽ của Phát)
        self.surf.blit(self.art.background, (0, 0))
        self.draw_board(now)
        self.draw_sides()

    def draw_board(self, now):
        game, surf = self.game, self.surf
        board = BOARD  # ngày sau: rung khi thả mạnh (26/12)
        pygame.draw.rect(surf, self.theme.panel, board.inflate(20, 20), border_radius=6)
        pygame.draw.rect(surf, self.theme.board, board)
        for x in range(1, WIDTH):
            pygame.draw.line(surf, self.theme.grid, (board.x + x * CELL, board.y), (board.x + x * CELL, board.bottom - 1))
        for y in range(1, HEIGHT):
            pygame.draw.line(surf, self.theme.grid, (board.x, board.y + y * CELL), (board.right - 1, board.y + y * CELL))

        def cell_pos(x, y):
            return board.x + x * CELL, board.y + (y - HIDDEN) * CELL

        for y in range(HIDDEN, ROWS):
            # ngày sau: hiệu ứng xoá hàng (26/12)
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
        # ngày sau: self.button('Pause', (RIGHT_X, 632, SIDE_W, 44), lambda: self.pause() if not game.over else None)


def main():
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
        clock.tick(60)
    pygame.quit()
