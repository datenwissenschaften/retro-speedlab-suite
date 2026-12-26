import pyxel

from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk
from retrospeedlab.games.sumspire.palette import BROWN, CLEAR_KEY, DUSK, GOLD, INK, MIST, NIGHT, STONE, WHITE
from retrospeedlab.games.sumspire.sheet import FONT, glub_name, spot

LAB_INK = LabInk(FONT, INK, STONE, DUSK, GOLD, BROWN, WHITE, MIST, NIGHT, GOLD, BROWN)
STRIDE = 6
RING_EVERY, RING_LIFE = 12, 24
HEART_RISE = 50


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    piece = spot(name)
    width, height = piece.width, piece.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(left, top, piece.bank, piece.x, piece.y, -width if flip else width, height, CLEAR_KEY, scale=scale)


def glub(size: int, *poses: str) -> tuple[str, ...]:
    return tuple(glub_name(size, pose) for pose in poses)


def move(
    names: tuple[str, ...], route: tuple[tuple[int, int], tuple[int, int]], span: tuple[int, int], hop: int, scale: int
) -> Move:
    start, end = route
    return Move(names, STRIDE, start, end, span[0], span[1], hop, end[0] < start[0], scale)


def still(names: tuple[str, ...], spot_at: tuple[int, int], span: tuple[int, int], flip: bool, scale: int) -> Move:
    return Move(names, STRIDE * 5, spot_at, spot_at, span[0], span[1], 0, flip, scale)


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def rings(x: int, y: int, since: int, until: int) -> None:
    for ring in range(max(0, since) // RING_EVERY + 1):
        age = since - ring * RING_EVERY
        if 0 <= age < RING_LIFE and since < until:
            pyxel.circb(x, y, 3 + age // 2, (WHITE, GOLD, MIST)[ring % 3])


def hearts(x: int, y: int, since: int) -> None:
    for beat in range(3):
        rise = since - beat * 14
        if 0 < rise < HEART_RISE:
            blit("Heart", x + round(pyxel.sin(rise * 8) * 4), y - rise, False, 1)


def pile(x: int, y: int, count: int, scale: int) -> None:
    pitch, row, placed = 6 * scale, 0, 0
    while placed < count:
        across = max(1, 4 - row)
        for column in range(across):
            if placed == count:
                return
            left = x + (column * 2 - across + 1) * pitch // 2
            blit("Raisin" if placed % 4 == 3 else "Seed", left, y - row * 5 * scale, column % 2 == 1, scale)
            placed += 1
        row += 1


def candle(x: int, y: int, clock: int) -> None:
    pyxel.rect(x - 2, y - 9, 5, 9, WHITE)
    pyxel.line(x - 2, y - 9, x - 2, y - 1, MIST)
    pyxel.rect(x - 4, y - 1, 9, 2, GOLD)
    sway = clock // 6 % 3 - 1
    pyxel.circ(x, y - 13, 4 + clock // 9 % 2, BROWN)
    pyxel.tri(x - 2, y - 10, x + 2, y - 10, x + sway, y - 17, GOLD)
    pyxel.pset(x, y - 12, WHITE)


def bowl(x: int, y: int) -> None:
    pyxel.elli(x - 9, y - 6, 18, 8, STONE)
    pyxel.rect(x - 9, y - 6, 18, 3, STONE)
    pyxel.elli(x - 8, y - 8, 16, 5, NIGHT)
    pyxel.line(x - 9, y - 6, x + 8, y - 6, MIST)
