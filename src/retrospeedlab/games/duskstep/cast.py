import pyxel

from retrospeedlab.games.duskstep.palette import CLEAR_KEY
from retrospeedlab.games.duskstep.sheet import spot
from retrospeedlab.games.shared.cutscene import Move

HERO, CLOSE, PROP = 2, 3, 1
STRIDE = 4
SOCKS = ("Vesper socks running", "Vesper socks striding")
SHOES = ("Vesper shoes running", "Vesper shoes striding")
SITTING = ("Vesper sitting", "Vesper sitting", "Vesper sitting", "Vesper sighing")
FLAPS = ("Magpie wings up", "Magpie wings down")
NOTE_RISE, NOTE_SWAY = 56, 5


def vesper(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int]) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, start[0] > end[0], HERO)


def leap(start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], hop: int, scale: int) -> Move:
    return Move(("Vesper socks jumping",), STRIDE, start, end, span[0], span[1], hop, start[0] > end[0], scale)


def carried(move: Move, name: str, offset: tuple[int, int]) -> Move:
    start = (move.start[0] + offset[0], move.start[1] + offset[1])
    end = (move.end[0] + offset[0], move.end[1] + offset[1])
    return Move((name,), STRIDE, start, end, move.begin, move.finish, move.hop, move.flip, PROP)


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


def tinted_blit(name: str, x: int, y: int, color: int) -> None:
    for each in range(1, 16):
        pyxel.pal(each, color)
    blit(name, x, y, False, PROP)
    pyxel.pal()


def notes(x: int, y: int, span: tuple[int, int], clock: int, color: int) -> None:
    since = clock - span[0]
    if since < 0:
        return
    for note in range(min(since, span[1] - span[0]) // 12 + 1):
        rise = since - note * 12
        if rise >= NOTE_RISE:
            continue
        sway = round(pyxel.sin(rise * 6 + note * 70) * NOTE_SWAY)
        tinted_blit("Note", x + sway + (note % 3 - 1) * 5, y - rise, color)
