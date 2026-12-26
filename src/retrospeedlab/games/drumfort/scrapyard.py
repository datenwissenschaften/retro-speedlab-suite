import pyxel

from retrospeedlab.games.drumfort.orchard import GROUND_Y, grass, wall
from retrospeedlab.games.drumfort.palette import (
    CREAM,
    GOLD,
    INK,
    IRON,
    MAROON,
    NIGHT,
    ORANGE,
    PLUM,
    RUST,
    STEEL,
)
from retrospeedlab.games.drumfort.rust import STREAMS, WALL_TOP, stream
from retrospeedlab.games.drumfort.screens import draw_night
from retrospeedlab.games.drumfort.sheet import spot
from retrospeedlab.games.drumfort.sprites import tinted
from retrospeedlab.games.drumfort.stagehand import HERO, blit, cast, stand
from retrospeedlab.games.shared.cutscene import Move

BURSTS, FALLS = ((128, 120), (176, 104), (150, 140), (196, 132)), 70
SCRAP_X, SCRAP_Y = 164, GROUND_Y - 30
RUSTED = {RUST: STEEL, MAROON: IRON, ORANGE: CREAM, GOLD: CREAM}
SHARDS = tuple(
    Move(
        (f"Shard {index % 2 + 1}",), 4, (160, 130), (92 + index * 30, GROUND_Y - 2), FALLS, FALLS + 30, 50, False, HERO
    )
    for index in range(6)
)
CHEERS = (
    stand(("Pim 1",), (44, GROUND_Y), (0, FALLS), HERO),
    *(Move(("Pim 2",), 8, (44, GROUND_Y), (44, GROUND_Y), at, at + 20, 18, False, HERO) for at in (80, 104, 128)),
    stand(("Pim 1",), (44, GROUND_Y), (148, 255), HERO),
)
RETREAT = 147


def felled(clock: int) -> None:
    if clock // 4 % 2:
        tinted(CREAM)
    blit("Ferrox 2", SCRAP_X, GROUND_Y + min(8, clock // 8), False, HERO)
    pyxel.pal()
    x, y = BURSTS[clock // 10 % len(BURSTS)]
    blit(f"Boom {clock % 10 // 4 + 1}", x, y, False, HERO)


def heap(clock: int) -> None:
    for source, target in RUSTED.items():
        pyxel.pal(source, target)
    piece = spot("Ferrox 1")
    left, top = SCRAP_X - piece.width // 2, SCRAP_Y - piece.height // 2 + min(6, (clock - FALLS) // 10)
    pyxel.blt(left, top, piece.bank, piece.x, piece.y, piece.width, piece.height, INK, rotate=180, scale=HERO)
    pyxel.pal()
    for puff in range(3):
        rise = (clock + puff * 16) % 48
        blit(f"Puff {rise // 24 + 1}", SCRAP_X - 20 + puff * 20, SCRAP_Y - 20 - rise, False, HERO)
    for shard in SHARDS:
        if clock >= shard.finish:
            blit(shard.names[0], *shard.end, False, HERO)


def scrap(clock: int) -> None:
    draw_night(clock)
    pyxel.dither(max(0.0, 0.6 - clock / 250))
    pyxel.rect(0, WALL_TOP - 40, pyxel.width, GROUND_Y - WALL_TOP + 40, RUST)
    pyxel.dither(1.0)
    wall(WALL_TOP, GROUND_Y)
    for x, start in STREAMS:
        stream(x, start + RETREAT - clock, start)
    grass(GROUND_Y, PLUM, NIGHT)
    if clock < FALLS:
        felled(clock)
    else:
        heap(clock)
    cast((*SHARDS, *CHEERS), clock)
