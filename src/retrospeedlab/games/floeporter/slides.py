import pyxel

from retrospeedlab.games.floeporter.cast import CLOSE, act, blit
from retrospeedlab.games.floeporter.draw import sea
from retrospeedlab.games.floeporter.palette import FROST, PLANK, ROPE, WHITE, WOOD
from retrospeedlab.games.floeporter.screens import sky
from retrospeedlab.games.floeporter.skerry import dawn
from retrospeedlab.games.shared.cutscene import Move

TILE_SIZE = 16 * CLOSE
TRACK_Y = 128
WALK = ("Ilka side", "Ilka walk")
PUSH_TRACK, PUSH_LEFT = ("Ice", "Thin ice", "Ice", "Ice", "Dock"), 8
PUSH_BANK = ("Snow", "Snow", "Ice", "Snow", "Snow")
PUSHED, DOCKED, CRACKED, LOOKS_BACK = 20, 44, 76, 100
HOME_TRACK, HOME_LEFT = ("Ice", "Ice", "Ice", "Dock"), 24
SHOVED, ASHORE, CHEERS = 40, 58, 70
HOME_DROP = 28
SHORE_X = HOME_LEFT + len(HOME_TRACK) * TILE_SIZE


def spot(left: int, index: int) -> tuple[int, int]:
    return left + index * TILE_SIZE + TILE_SIZE // 2, TRACK_Y


def track(names: tuple[str, ...], left: int, gone: int) -> None:
    for index, name in enumerate(names):
        if index != gone:
            blit(name, *spot(left, index), False, CLOSE)


def banks(names: tuple[str, ...], left: int) -> None:
    for index, name in enumerate(names):
        x, y = spot(left, index)
        blit("Ridge", x, y - TILE_SIZE, False, CLOSE)
        blit(name, x, y + TILE_SIZE, False, CLOSE)


def crate(names: tuple[str, ...], left: int, span: tuple[int, int], clock: int) -> None:
    slide = Move(("Crate",), 4, spot(left, 1), spot(left, len(names) - 1), span[0], span[1], 0, False, CLOSE)
    x, y = slide.place(clock)
    blit("Docked crate" if clock >= span[1] else "Crate", x, y, False, CLOSE)


def shards(x: int, y: int, since: int) -> None:
    for shard in range(8):
        reach = since * (2 + shard % 3)
        pyxel.pset(x + (shard - 4) * reach // 3, y - 24 - reach + since * since // 5, WHITE if shard % 2 else FROST)


def sparkles(x: int, y: int, clock: int) -> None:
    if clock // 4 % 2:
        for dx, dy in ((-20, -40), (18, -44), (-12, -8), (22, -14)):
            pyxel.circb(x + dx, y + dy, 2, ROPE)
            pyxel.pset(x + dx, y + dy, WHITE)


PUSH_MOVES = (
    Move(("Ilka side",), 4, spot(PUSH_LEFT, 0), spot(PUSH_LEFT, 0), 0, 30, 0, False, CLOSE),
    Move(WALK, 6, spot(PUSH_LEFT, 0), spot(PUSH_LEFT, 1), 30, 46, 0, False, CLOSE),
    Move(("Ilka side",), 4, spot(PUSH_LEFT, 1), spot(PUSH_LEFT, 1), 46, 60, 0, False, CLOSE),
    Move(WALK, 6, spot(PUSH_LEFT, 1), spot(PUSH_LEFT, 2), 60, CRACKED, 0, False, CLOSE),
    Move(("Ilka side",), 4, spot(PUSH_LEFT, 2), spot(PUSH_LEFT, 2), CRACKED, LOOKS_BACK, 0, False, CLOSE),
    Move(("Ilka side",), 4, spot(PUSH_LEFT, 2), spot(PUSH_LEFT, 2), LOOKS_BACK, 140, 0, True, CLOSE),
    Move(("Ilka front",), 4, spot(PUSH_LEFT, 2), spot(PUSH_LEFT, 2), 140, 256, 0, False, CLOSE),
)


def pushing(clock: int) -> None:
    sea(clock)
    if CRACKED <= clock < CRACKED + 6:
        pyxel.camera(clock % 2 * 4 - 2, 0)
    banks(PUSH_BANK, PUSH_LEFT)
    track(PUSH_TRACK, PUSH_LEFT, 1 if clock >= CRACKED else -1)
    if CRACKED <= clock < CRACKED + 24:
        shards(*spot(PUSH_LEFT, 1), clock - CRACKED)
    crate(PUSH_TRACK, PUSH_LEFT, (PUSHED, DOCKED), clock)
    for each in PUSH_MOVES:
        act(each, clock)
    pyxel.camera()


HOME_MOVES = (
    Move(WALK, 6, (HOME_LEFT - 30, TRACK_Y), spot(HOME_LEFT, 0), 0, SHOVED, 0, False, CLOSE),
    Move(("Ilka side",), 4, spot(HOME_LEFT, 0), spot(HOME_LEFT, 0), SHOVED, CHEERS, 0, False, CLOSE),
    *(
        Move(("Ilka cheer",), 4, spot(HOME_LEFT, 0), spot(HOME_LEFT, 0), hop, hop + 24, 16, False, CLOSE)
        for hop in range(CHEERS, 256, 24)
    ),
)


def ashore(clock: int) -> None:
    sea(clock)
    sky(clock)
    dawn(4 + clock // 40)
    pyxel.elli(SHORE_X - 8, 92, 90, 70, WHITE)
    pyxel.elli(SHORE_X + 4, 132, 70, 26, FROST)
    pyxel.line(SHORE_X + 22, 96, SHORE_X + 22, 120, WOOD)
    pyxel.rect(SHORE_X + 19, 90, 7, 7, ROPE if clock // 10 % 4 else PLANK)
    pyxel.camera(0, -HOME_DROP)
    track(HOME_TRACK, HOME_LEFT, -1)
    crate(HOME_TRACK, HOME_LEFT, (SHOVED, ASHORE), clock)
    if clock >= ASHORE:
        sparkles(*spot(HOME_LEFT, len(HOME_TRACK) - 1), clock)
    for each in HOME_MOVES:
        act(each, clock)
    pyxel.camera()
