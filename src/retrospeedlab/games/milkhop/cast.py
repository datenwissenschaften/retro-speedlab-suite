import pyxel

from retrospeedlab.games.milkhop.palette import CLEAR_KEY, INK, MILK, MUSTARD
from retrospeedlab.games.milkhop.sheet import spot
from retrospeedlab.games.shared.cutscene import Move

ONE, HERO, CLOSE = 1, 2, 3
HOPPING, STANDING = ("Mila hopping",), ("Mila",)


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def hops(
    names: tuple[str, ...], xs: tuple[int, ...], y: int, begin: int, each: int, height: int, scale: int
) -> tuple[Move, ...]:
    return tuple(
        Move(
            names, 4, (start, y), (end, y), begin + index * each, begin + (index + 1) * each, height, end < start, scale
        )
        for index, (start, end) in enumerate(zip(xs, xs[1:]))
    )


def still(names: tuple[str, ...], spot_xy: tuple[int, int], span: tuple[int, int], scale: int) -> Move:
    return Move(names, 12, spot_xy, spot_xy, span[0], span[1], 0, False, scale)


def overhead(move: Move, name: str, scale: int) -> Move:
    lift = (3 - spot(move.names[0]).height) * move.scale
    start, end = (move.start[0], move.start[1] + lift), (move.end[0], move.end[1] + lift)
    return Move((name,), 4, start, end, move.begin, move.finish, move.hop, False, scale)


def with_crate(moves: tuple[Move, ...], name: str, scale: int) -> tuple[Move, ...]:
    return tuple(each for move in moves for each in (move, overhead(move, name, scale)))


def note(x: int, y: int) -> None:
    pyxel.elli(x - 3, y - 2, 7, 5, MUSTARD)
    pyxel.ellib(x - 3, y - 2, 7, 5, INK)
    pyxel.rect(x + 3, y - 11, 2, 11, INK)
    pyxel.line(x + 5, y - 11, x + 8, y - 6, INK)


def glint(x: int, y: int, size: int) -> None:
    pyxel.line(x - size, y, x + size, y, MILK)
    pyxel.line(x, y - size, x, y + size, MILK)
    pyxel.pset(x, y, MUSTARD)


def clock_face(x: int, y: int, radius: int, minutes: int, ink: tuple[int, int, int]) -> None:
    face, rim, hands = ink
    pyxel.circ(x, y, radius + 2, rim)
    pyxel.circ(x, y, radius, face)
    for hour in range(12):
        pyxel.pset(x + pyxel.cos(hour * 30) * (radius - 2), y + pyxel.sin(hour * 30) * (radius - 2), hands)
    minute, hour = minutes % 60 * 6 - 90, minutes / 2 - 90
    pyxel.line(x, y, x + pyxel.cos(minute) * (radius - 2), y + pyxel.sin(minute) * (radius - 2), hands)
    pyxel.line(x, y, x + pyxel.cos(hour) * (radius - 5), y + pyxel.sin(hour) * (radius - 5), hands)
    pyxel.circ(x, y, 1, rim)
