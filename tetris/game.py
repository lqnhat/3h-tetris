"""Rules of the falling-block game.

This module has no drawing code, so the rules can be read and tested on their own.
The board is a grid of rows; each cell holds None (empty) or the kind of the
piece that landed there. Collision checks are O(1) per cell.
"""

from __future__ import annotations

import random

WIDTH = 10
HEIGHT = 20                 # visible rows
HIDDEN = 2                  # extra rows above the field (room to rotate at the top)
ROWS = HEIGHT + HIDDEN

KINDS = 'IOTSZJL'

# Cells of each piece in its first rotation, as (x, y) inside a square box.
SHAPES = {
    'I': ((0, 1), (1, 1), (2, 1), (3, 1)),
    'O': ((0, 0), (1, 0), (0, 1), (1, 1)),
    'T': ((1, 0), (0, 1), (1, 1), (2, 1)),
    'S': ((1, 0), (2, 0), (0, 1), (1, 1)),
    'Z': ((0, 0), (1, 0), (1, 1), (2, 1)),
    'J': ((0, 0), (0, 1), (1, 1), (2, 1)),
    'L': ((2, 0), (0, 1), (1, 1), (2, 1)),
}
BOX = {'I': 4, 'O': 2, 'T': 3, 'S': 3, 'Z': 3, 'J': 3, 'L': 3}


def _rotate_cw(cells, box):
    return tuple(sorted((box - 1 - y, x) for x, y in cells))


def _all_rotations(kind):
    rotations = [tuple(sorted(SHAPES[kind]))]
    for _ in range(3):
        rotations.append(_rotate_cw(rotations[-1], BOX[kind]))
    return tuple(rotations)


# ROTATIONS[kind][r] = cells of rotation r (0..3), computed once.
ROTATIONS = {kind: _all_rotations(kind) for kind in KINDS}

# Offsets tried in order when a rotation does not fit ("wall kicks"),
# so a piece can still turn next to a wall or the stack.
KICKS = ((0, 0), (-1, 0), (1, 0), (0, -1), (-2, 0), (2, 0), (-1, -1), (1, -1))

LOCK_DELAY = 0.5            # seconds a piece may slide on the ground before it locks
MAX_LOCK_RESETS = 15        # moves that restart the lock delay (no endless spinning)
PREVIEW = 3                 # pieces shown in the NEXT panel
LINES_PER_LEVEL = 10
MAX_LEVEL = 20


def gravity_interval(level):
    """Seconds between two one-row falls at a level (0.8 s at level 1)."""
    return max(0.03, 0.8 * 0.83 ** (level - 1))


class Piece:
    __slots__ = ('kind', 'rot', 'x', 'y')

    def __init__(self, kind, rot, x, y):
        self.kind, self.rot, self.x, self.y = kind, rot, x, y

    def cells(self, rot=None, x=None, y=None):
        rot = self.rot if rot is None else rot
        x = self.x if x is None else x
        y = self.y if y is None else y
        return [(x + dx, y + dy) for dx, dy in ROTATIONS[self.kind][rot]]


class Game:
    """State of one game. The caller passes the clock in (tick(now))."""

    def __init__(self, start_level=1, rng=None, now=0.0):
        self.rng = rng or random.Random()
        self.start_level = max(1, min(MAX_LEVEL, start_level))
        self.grid = [[None] * WIDTH for _ in range(ROWS)]
        self.score = 0
        self.lines = 0
        self.bag = []
        self.queue = []
        self.hold = None
        self.can_hold = True
        self.over = False
        self.paused = False
        self.paused_at = 0.0
        self.now = now
        self.piece = None
        self.lock_at = None
        self.lock_resets = 0
        self.next_fall = now
        self.flash_rows = []
        self.flash_until = 0.0
        self.message = ''
        self.message_until = 0.0
        # ngày sau: self.events, danh sách sự kiện cho âm thanh (27/12)
        self.version = 0          # bumped on every visible change; the UI redraws only then
        self._spawn()

    # ------------------------------------------------------------------ info
    @property
    def level(self):
        return min(MAX_LEVEL, self.start_level + self.lines // LINES_PER_LEVEL)

    @property
    def next_kinds(self):
        self._fill_queue()
        return self.queue[:PREVIEW]

    @property
    def active(self):
        return (self.piece is not None and not self.over and not self.paused
                and not self.flash_rows)

    def fits(self, cells):
        grid = self.grid
        for x, y in cells:
            if (x < 0 or x >= WIDTH or y < 0 or y >= ROWS
                    or grid[y][x] is not None):
                return False
        return True

    def ghost_y(self):
        """Row where the current piece would land."""
        p = self.piece
        y = p.y
        while self.fits(p.cells(y=y + 1)):
            y += 1
        return y

    def next_deadline(self):
        """Earliest moment tick() has something to do, or None."""
        if self.over or self.paused or self.piece is None:
            return None
        # ngày sau: tính thêm giờ xoá hàng và giờ tắt thông báo (26/12)
        return self.lock_at if self.lock_at is not None else self.next_fall

    # ------------------------------------------------------------- actions
    # ngày sau: ghi sự kiện âm thanh trong move, rotate, hard_drop (27/12)
    def move(self, dx):
        if self.active and self._try(dx, 0):
            self._after_shift()
            return True
        return False

    def rotate(self, direction=1):
        """direction 1 = clockwise, -1 = counter-clockwise."""
        if not self.active or self.piece.kind == 'O':
            return False
        for dx, dy in KICKS:
            if self._try(dx, dy, direction):
                self._after_shift()
                return True
        return False

    def soft_drop(self):
        if not self.active:
            return False
        if self._try(0, 1):
            self.next_fall = self.now + gravity_interval(self.level)
            self._update_ground()
            return True
        return False

    def hard_drop(self):
        if not self.active:
            return 0
        rows = 0
        while self._try(0, 1):
            rows += 1
        self._lock()
        return rows

    def tick(self, now):
        """Advance the clock: gravity and lock delay."""
        self.now = now
        if not self.active:         # ngày sau: xoá hàng đang chớp, tắt thông báo (26/12)
            return
        if self.lock_at is not None:
            if now >= self.lock_at:
                self._lock()
            return
        if now >= self.next_fall:
            if self._try(0, 1):
                self.next_fall = now + gravity_interval(self.level)
            self._update_ground()

    # ------------------------------------------------------------ internals
    def _fill_queue(self):
        # "7-bag": every 7 pieces contain each kind once, so no long droughts.
        while len(self.queue) < PREVIEW + 1:
            if not self.bag:
                self.bag = list(KINDS)
                self.rng.shuffle(self.bag)
            self.queue.append(self.bag.pop())

    def _spawn(self, kind=None):
        if kind is None:
            self._fill_queue()
            kind = self.queue.pop(0)
            self._fill_queue()
        top = min(dy for _, dy in ROTATIONS[kind][0])
        piece = Piece(kind, 0, (WIDTH - BOX[kind]) // 2, HIDDEN - top)
        if not self.fits(piece.cells()):
            piece.y -= 1
            # ngày sau: vẫn không vừa thì game over (26/12)
        self.piece = piece
        self.lock_at = None
        self.lock_resets = 0
        self.next_fall = self.now + gravity_interval(self.level)
        self._update_ground()

    def _try(self, dx, dy, drot=0):
        p = self.piece
        rot = (p.rot + drot) % 4
        if self.fits(p.cells(rot, p.x + dx, p.y + dy)):
            p.rot, p.x, p.y = rot, p.x + dx, p.y + dy
            return True
        return False

    def _grounded(self):
        return not self.fits(self.piece.cells(y=self.piece.y + 1))

    def _update_ground(self):
        if self._grounded():
            if self.lock_at is None:        # once the extra moves are used up, it locks at once
                used_up = self.lock_resets >= MAX_LOCK_RESETS
                self.lock_at = self.now + (0 if used_up else LOCK_DELAY)
        else:
            if self.lock_at is not None:
                self.next_fall = self.now + gravity_interval(self.level)
            self.lock_at = None

    def _after_shift(self):
        if self.lock_at is not None and self.lock_resets < MAX_LOCK_RESETS:
            self.lock_resets += 1
            self.lock_at = self.now + LOCK_DELAY
        self._update_ground()

    def _lock(self):
        for x, y in self.piece.cells():
            self.grid[y][x] = self.piece.kind
        self.piece = None
        self.lock_at = None
        # ngày sau: xoá hàng đầy, tính điểm, thua khi khối khoá trên hàng ẩn (26/12)
        self._spawn()
