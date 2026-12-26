import pyxel

from retrospeedlab.games.floeporter.palette import CLEAR_KEY, FROST
from retrospeedlab.games.floeporter.sheet import spot
from retrospeedlab.games.shared.cutscene import Move

SMALL, WIDE, CLOSE = 1, 2, 3
STRIDE = 6
WALK = ("Ilka side", "Ilka walk")
NOTE_RISE, NOTE_SWAY = 60, 6
BREATH_EVERY, BREATH_FRAMES = 48, 20


def move(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int]) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, start[0] > end[0], WIDE)


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def act(each: Move, clock: int) -> None:
    if each.shown(clock):
        x, y = each.place(clock)
        blit(each.name(clock), x, y, each.flip, each.scale)


def notes(x: int, y: int, since: int, every: int) -> None:
    if since < 0:
        return
    for note in range(since // every + 1):
        rise = since - note * every
        if rise >= NOTE_RISE:
            continue
        sway = round(pyxel.sin(rise * 6 + note * 70) * NOTE_SWAY)
        blit(("Note", "Notes")[note % 2], x + sway + (note % 3 - 1) * 6, y - rise, False, SMALL)


def hearts(x: int, y: int, since: int) -> None:
    for beat in range(3):
        rise = since - beat * 14
        if 0 < rise < 60:
            blit("Heart", x + round(pyxel.sin(rise * 8) * 4), y - rise, False, SMALL)


def breath(x: int, y: int, clock: int) -> None:
    phase = clock % BREATH_EVERY
    if phase >= BREATH_FRAMES:
        return
    pyxel.dither(1 - phase / BREATH_FRAMES)
    pyxel.circ(x + phase // 2, y - phase // 4, 1 + phase // 6, FROST)
    pyxel.dither(1.0)
