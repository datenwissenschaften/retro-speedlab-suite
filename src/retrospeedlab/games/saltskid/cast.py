import pyxel

from retrospeedlab.games.saltskid.palette import CLEAR_KEY, DUSK, GOLD, HAZE, INK, NIGHT, OCHRE, SALT, UMBER
from retrospeedlab.games.saltskid.sheet import FONT, spot
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk

LAB_INK = LabInk(FONT, INK, UMBER, NIGHT, GOLD, OCHRE, SALT, HAZE, NIGHT, GOLD, DUSK)
FIGURE, CLOSE, PROP = 2, 3, 1
STRIDE = 6
WALK = ("Pell walk 1", "Pell stand", "Pell walk 2", "Pell stand")
NOTE_RISE, NOTE_SWAY = 56, 5
HEART_RISE = 48


def walker(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int]) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, start[0] > end[0], FIGURE)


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


def notes(x: int, y: int, since: int, every: int) -> None:
    if since < 0:
        return
    for note in range(since // every + 1):
        rise = since - note * every
        if rise < NOTE_RISE:
            sway = round(pyxel.sin(rise * 6 + note * 70) * NOTE_SWAY)
            blit("Note", x + sway + (note % 3 - 1) * 6, y - rise, note % 2 == 1, PROP)


def hearts(x: int, y: int, since: int) -> None:
    for beat in range(3):
        rise = since - beat * 14
        if 0 < rise < HEART_RISE:
            blit("Heart", x + round(pyxel.sin(rise * 8) * 4), y - rise, False, PROP)
