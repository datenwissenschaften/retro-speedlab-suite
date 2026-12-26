import pyxel

from retrospeedlab.games.comet_courier.palette import CLEAR_KEY
from retrospeedlab.games.comet_courier.sheet import spot
from retrospeedlab.games.shared.cutscene import Move

HERO, PROP = 2, 1
STRIDE = 4
CARRY, HELD_HIGH = (10, -5), (0, -34)
NOTE_RISE, NOTE_SWAY = 60, 6


def hero(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], hop: int) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], hop, False, HERO)


def holding(move: Move, offset: tuple[int, int]) -> Move:
    start = (move.start[0] + offset[0], move.start[1] + offset[1])
    end = (move.end[0] + offset[0], move.end[1] + offset[1])
    return Move(("Parcel",), STRIDE, start, end, move.begin, move.finish, move.hop, False, PROP)


def with_parcel(moves: tuple[Move, ...], offset: tuple[int, int]) -> tuple[Move, ...]:
    return tuple(each for move in moves for each in (move, holding(move, offset)))


def later(moves: tuple[Move, ...], frames: int) -> tuple[Move, ...]:
    return tuple(
        Move(m.names, m.rate, m.start, m.end, m.begin + frames, m.finish + frames, m.hop, m.flip, m.scale)
        for m in moves
    )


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


def showing(moves: tuple[Move, ...], clock: int) -> Move | None:
    return next((move for move in moves if move.shown(clock) and move.scale == HERO), None)


def notes(x: int, y: int, since: int, every: int) -> None:
    if since < 0:
        return
    for note in range(since // every + 1):
        rise = since - note * every
        if rise >= NOTE_RISE:
            continue
        sway = round(pyxel.sin(rise * 6 + note * 70) * NOTE_SWAY)
        blit(("Note", "Notes")[note % 2], x + sway + (note % 3 - 1) * 6, y - rise, False, PROP)
