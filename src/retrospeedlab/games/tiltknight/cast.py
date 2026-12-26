import pyxel

from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.tiltknight.palette import CLEAR_KEY
from retrospeedlab.games.tiltknight.sheet import spot

HERO, CLOSE, PROP = 2, 3, 1
STRIDE = 6
WALK = ("Sir Tatu", "Sir Tatu step")
STRUM = ("Sir Tatu lute", "Sir Tatu strum")
NOTE_RISE, NOTE_SWAY = 64, 5
HEART_RISE = 50
ROLL_TURN = 18


def hero(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], hop: int) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], hop, False, HERO)


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def bust(name: str, x: int, y: int, rows: int, scale: int) -> None:
    placement = spot(name)
    width = placement.width
    left, top = x - width // 2, y - rows * scale // 2 - rows // 2
    pyxel.blt(left, top, placement.bank, placement.x, placement.y, width, rows, CLEAR_KEY, scale=scale)


def roll(x: int, y: int, clock: int, scale: int) -> None:
    ball = spot("Sir Tatu curled")
    left, top = x - ball.width // 2, y - ball.height * scale // 2 - ball.height // 2
    pyxel.blt(
        left, top, ball.bank, ball.x, ball.y, ball.width, ball.height, CLEAR_KEY, rotate=clock * ROLL_TURN, scale=scale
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
        if rise >= NOTE_RISE:
            continue
        sway = round(pyxel.sin(rise * 6 + note * 70) * NOTE_SWAY)
        blit("Note", x + sway + (note % 3 - 1) * 6, y - rise, False, PROP)


def hearts(x: int, y: int, since: int, beats: int) -> None:
    for beat in range(beats):
        rise = since - beat * 14
        if 0 < rise < HEART_RISE:
            blit("Heart", x + round(pyxel.sin(rise * 8) * 4), y - rise, False, HERO)
