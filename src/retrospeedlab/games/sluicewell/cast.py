import pyxel

from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.sluicewell.palette import CLEAR_KEY
from retrospeedlab.games.sluicewell.sheet import spot

FIGURE, CLOSE, PROP = 2, 3, 1
STRIDE = 6
WALK = ("Keeper", "Keeper step")
NOTE_RISE, NOTE_SWAY = 70, 5


def walk(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int]) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, False, FIGURE)


def stand(names: tuple[str, ...], spot_at: tuple[int, int], span: tuple[int, int], scale: int) -> Move:
    return Move(names, STRIDE * 3, spot_at, spot_at, span[0], span[1], 0, False, scale)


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


def notes(start: tuple[int, int], drift: int, since: int, every: int) -> None:
    if since < 0:
        return
    for note in range(since // every + 1):
        rise = since - note * every
        if rise >= NOTE_RISE:
            continue
        sway = round(pyxel.sin(rise * 6 + note * 70) * NOTE_SWAY)
        blit("Note", start[0] + drift * rise // NOTE_RISE + sway, start[1] - rise // 2, note % 2 == 1, PROP)
