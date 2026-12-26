import pyxel

from retrospeedlab.games.scarabogey.palette import BARK, CLEAR_KEY, CREAM, INK, NIGHT, SAND, SOIL, STONE
from retrospeedlab.games.scarabogey.sheet import spot
from retrospeedlab.games.shared.cutscene import Move

SMALL, HERO, CLOSE = 1, 2, 3
STRIDE = 6
WALK = ("Kessa", "KessaStride")
BALL_RADIUS = 14
RIDE_LIFT = 2 * BALL_RADIUS - 1
# Old photographs: every ink, by its index, fades to one of four browns.
SEPIA = (INK, SOIL, SOIL, BARK, BARK, SAND, SOIL, BARK, SAND, CREAM, BARK, BARK, SAND, SOIL, BARK, SOIL)


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def sepia(name: str, x: int, y: int, scale: int) -> None:
    for color, faded in enumerate(SEPIA):
        pyxel.pal(color, faded)
    blit(name, x, y, False, scale)
    pyxel.pal()


def walker(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int]) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, start[0] > end[0], HERO)


Prop = tuple[str, tuple[int, int], int]


def holding(move: Move, prop: Prop) -> Move:
    name, (dx, dy), scale = prop
    start, end = (move.start[0] + dx, move.start[1] + dy), (move.end[0] + dx, move.end[1] + dy)
    return Move((name,), STRIDE, start, end, move.begin, move.finish, move.hop, move.flip, scale)


def carried(moves: tuple[Move, ...], props: tuple[Prop, ...]) -> tuple[Move, ...]:
    return tuple(each for move in moves for each in (move, *(holding(move, prop) for prop in props)))


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def ball(x: int, y: int, radius: int, clock: int) -> None:
    pyxel.elli(x - radius, y - 2, radius * 2 + 1, 5, NIGHT)
    pyxel.circ(x, y - radius, radius, CREAM)
    pyxel.circb(x, y - radius, radius, STONE)
    for dimple in range(3):
        spin = (clock * 4 + dimple * 120) % 360
        if 90 < spin < 270:
            continue
        pyxel.pset(x + pyxel.sin(spin) * (radius - 3), y - radius + (dimple - 1) * 3, STONE)


def ride(move: Move, clock: int) -> None:
    if not move.shown(clock):
        return
    x, y = move.place(clock)
    ball(x, y, BALL_RADIUS, clock)
    blit(WALK[clock // STRIDE % 2], x, y - RIDE_LIFT, move.flip, CLOSE)
