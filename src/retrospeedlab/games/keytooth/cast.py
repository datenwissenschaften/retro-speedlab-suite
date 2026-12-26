import pyxel

from retrospeedlab.games.keytooth.actors import SHAFT_LEFT, SHAFT_RIGHT, TOOTH_TOP
from retrospeedlab.games.keytooth.palette import BONE, BRASS, CLEAR_KEY, DUSK, GOLD, INK, MIST, NIGHT, PLUM, RUST
from retrospeedlab.games.keytooth.sheet import FONT, spot
from retrospeedlab.games.keytooth.tuning import START_TEETH
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk

LAB_INK = LabInk(FONT, INK, RUST, NIGHT, GOLD, BRASS, BONE, MIST, DUSK, GOLD, PLUM)
ROOM = 12
PROP, HERO, CLOSE = 1, 2, 3
STRIDE = 6
FULL_SET = 7
# One tooth over the run's start, so the bite in the intro leaves her the five she starts with.
UNBITTEN = START_TEETH + 1


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def move(name: str, start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], hop: int, flip: bool) -> Move:
    return Move((name,), STRIDE, start, end, span[0], span[1], hop, flip, HERO)


def walk(
    start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], name: str, flip: bool
) -> tuple[Move, ...]:
    steps = max(1, (span[1] - span[0]) // STRIDE // 2)
    edges = [span[0] + (span[1] - span[0]) * step // steps for step in range(steps + 1)]
    spots = [
        (start[0] + (end[0] - start[0]) * step // steps, start[1] + (end[1] - start[1]) * step // steps)
        for step in range(steps + 1)
    ]
    return tuple(
        Move((name,), STRIDE, spots[step], spots[step + 1], edges[step], edges[step + 1], 3, flip, HERO)
        for step in range(steps)
    )


def act(moves: tuple[Move, ...], clock: int) -> None:
    for each in moves:
        if each.shown(clock):
            x, y = each.place(clock)
            blit(each.name(clock), x, y, each.flip, each.scale)


def tumbler(moves: tuple[Move, ...], clock: int, count: int) -> tuple[int, int] | None:
    for each in moves:
        if each.shown(clock):
            at = each.place(clock)
            key(each.name(clock), at, each.scale, count, each.flip)
            return at
    return None


def teeth(count: int, x: int, y: int, scale: int, flip: bool) -> None:
    left, top = x - 8 * scale, y - 16 * scale
    for index in range(count):
        length = (3 if index % 2 == 0 else 2) * scale
        row = top + (TOOTH_TOP + index) * scale
        start = left + SHAFT_LEFT * scale - length if flip else left + SHAFT_RIGHT * scale
        pyxel.rect(start, row, length, scale, GOLD if index % 2 else BRASS)
        pyxel.rect(start if flip else start + length - scale, row, scale, scale, INK)


def key(name: str, at: tuple[int, int], scale: int, count: int, flip: bool) -> None:
    blit(name, at[0], at[1], flip, scale)
    teeth(count, at[0], at[1], scale, flip)
