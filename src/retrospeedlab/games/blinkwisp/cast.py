import pyxel

from retrospeedlab.games.blinkwisp.palette import CLEAR_KEY, DEEP, MIST
from retrospeedlab.games.blinkwisp.sheet import FONT, spot
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import write

HERO, PROP, CLOSE = 2, 1, 3
STRIDE = 4
WALK = ("Nell side", "Nell side stride", "Nell side", "Nell side pass")
IDLE = ("Nell side", "Nell side")
WISP = ("Wisp 1", "Wisp 2", "Wisp 3")
NOTE_RISE, NOTE_SWAY = 56, 5
SNORE_RISE = 40


def nell(
    names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], flip: bool
) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, flip, HERO)


def carried(move: Move, name: str, offset: tuple[int, int]) -> Move:
    start = (move.start[0] + offset[0], move.start[1] + offset[1])
    end = (move.end[0] + offset[0], move.end[1] + offset[1])
    return Move((name,), STRIDE, start, end, move.begin, move.finish, move.hop, False, PROP)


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


def wisp(x: int, y: int, clock: int, scale: int) -> None:
    pyxel.dither(0.3)
    pyxel.circ(x, y - 4 * scale, 5 * scale, DEEP)
    pyxel.dither(1.0)
    blit(WISP[clock // 4 % len(WISP)], x, y, False, scale)


def notes(x: int, y: int, since: int, every: int) -> None:
    if since < 0:
        return
    for note in range(since // every + 1):
        rise = since - note * every
        if rise >= NOTE_RISE:
            continue
        sway = round(pyxel.sin(rise * 6 + note * 70) * NOTE_SWAY)
        blit(("Note", "Notes")[note % 2], x + sway + (note % 3 - 1) * 5, y - rise, False, PROP)


def snores(x: int, y: int, clock: int) -> None:
    for z in range(2):
        rise = (clock + z * SNORE_RISE // 2) % SNORE_RISE
        write(FONT, x + rise // 4 + z * 3, y - rise, "Z", MIST, 1)
