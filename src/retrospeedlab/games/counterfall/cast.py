import pyxel

from retrospeedlab.games.counterfall.palette import BONE, CLEAR_KEY, CYAN, FOG, GOLD, INK, NIGHT, RUST, SLATE
from retrospeedlab.games.counterfall.sheet import FONT, spot
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk

HERO, PROP, CLOSE = 2, 1, 3
STRIDE = 5
RUN_CYCLE = ("Kit stride", "Kit stand", "Kit pass", "Kit stand")
IDLE = ("Kit stand",)
CAP_DROP = {"Hob": 13, "Hob sit": 10, "Kit": 14}
LAB_INK = LabInk(FONT, INK, SLATE, NIGHT, GOLD, RUST, BONE, FOG, NIGHT, GOLD, RUST)
NOTE_RISE, NOTE_SWAY = 56, 5
FLOUR = (BONE, FOG)
RISING = (BONE, CYAN)


def walk(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int]) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, start[0] > end[0], HERO)


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def upside_down(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y + height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, -height, CLEAR_KEY, scale=scale
    )


def lying(name: str, x: int, y: int, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    pyxel.blt(
        x - width // 2,
        y - width * scale // 2 - height // 2,
        placement.bank,
        placement.x,
        placement.y,
        width,
        height,
        CLEAR_KEY,
        rotate=90,
        scale=scale,
    )


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def capped(wearer: str, x: int, y: int, scale: int) -> None:
    blit("Cap", x, y - CAP_DROP[wearer] * scale, False, scale)


def notes(x: int, y: int, since: int, every: int) -> None:
    if since < 0:
        return
    for note in range(since // every + 1):
        rise = since - note * every
        if rise >= NOTE_RISE:
            continue
        sway = round(pyxel.sin(rise * 6 + note * 70) * NOTE_SWAY)
        blit("Note", x + sway + (note % 3 - 1) * 8, y - rise, False, PROP)


def dust(x: int, y: int, since: int, colors: tuple[int, int]) -> None:
    if not 0 <= since < 24:
        return
    for puff in range(5):
        spread = since * (puff - 2)
        pyxel.circ(x + spread // 2, y - since // 3 - puff % 2 * 2, 3 - since // 10, colors[puff % 2])


def hearts(x: int, y: int, since: int, scale: int) -> None:
    for beat in range(3):
        rise = since - beat * 14
        if 0 < rise < 60:
            blit("Heart", x + round(pyxel.sin(rise * 8) * 4) + (beat - 1) * 6 * scale, y - rise, False, scale)


def broom(x: int, y: int, lean: int) -> None:
    pyxel.line(x, y - 34, x + lean, y - 4, RUST)
    pyxel.line(x + 1, y - 34, x + lean + 1, y - 4, RUST)
    for straw in range(-5, 6):
        pyxel.line(x + lean + straw // 2, y - 6, x + lean + straw, y, GOLD)
    pyxel.rect(x + lean - 3, y - 7, 7, 2, NIGHT)
