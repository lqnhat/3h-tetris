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

PREVIEW = 3                 # pieces shown in the NEXT panel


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
        self.start_level = start_level   # ngày sau: giới hạn trong 1..MAX_LEVEL (26/12)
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
    def next_kinds(self):
        self._fill_queue()
        return self.queue[:PREVIEW]

    def fits(self, cells):
        grid = self.grid
        for x, y in cells:
            if (x < 0 or x >= WIDTH or y < 0 or y >= ROWS
                    or grid[y][x] is not None):
                return False
        return True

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
        # ngày sau: hẹn giờ rơi và kiểm tra chạm đáy (25/12)
