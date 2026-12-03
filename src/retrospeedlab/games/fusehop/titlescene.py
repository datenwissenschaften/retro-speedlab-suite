import pyxel

from retrospeedlab.games.fusehop.draw import big_sprite
from retrospeedlab.games.fusehop.palette import CLAY, CREAM, DEEP, INK, OCHRE, ROCKY, SHADOW
from retrospeedlab.games.fusehop.tuning import TILE

SCALE = 2
BIG = TILE * SCALE
LEFT, TOP = 16, 128
LANE = 7
PITS = (3, 4)
LIFT_SPOT = 6
DROP_SPOT = 2
LOOP = 240
WALK_END, FUSE_END, FLY_END, ARRIVE_END = 48, 96, 108, 156
FLY_LIFT = 24


def lane_x(tile: int) -> int:
    return LEFT + tile * BIG


def sprite(name: str, x: int, y: int) -> None:
    big_sprite(name, x, y, SCALE)


def draw_lane() -> None:
    for tile in range(LANE):
        sprite("Rock", lane_x(tile), TOP - BIG)
        sprite("Rock", lane_x(tile), TOP + BIG)
    pyxel.rect(LEFT, TOP, LANE * BIG, BIG, DEEP)
    for tile in PITS:
        pyxel.rect(lane_x(tile) + 2, TOP + 2, BIG - 4, BIG - 4, INK)
        pyxel.rectb(lane_x(tile) + 2, TOP + 2, BIG - 4, BIG - 4, SHADOW)
    sprite("Lift", lane_x(LIFT_SPOT), TOP)


def hero_spot(frame: int) -> tuple[int, int, str]:
    if frame < WALK_END:
        return (
            lane_x(0) + frame * DROP_SPOT * BIG // WALK_END,
            0,
            "Ottie step right" if frame // 4 % 2 else "Ottie right",
        )
    if frame < FUSE_END:
        return lane_x(DROP_SPOT), 0, "Ottie right"
    if frame < FLY_END:
        share = frame - FUSE_END
        x = lane_x(DROP_SPOT) + share * 3 * BIG // (FLY_END - FUSE_END)
        return x, min(FLY_LIFT, (FLY_END - frame) * 6), "Ottie fly right"
    if frame < ARRIVE_END:
        share = frame - FLY_END
        x = lane_x(DROP_SPOT + 3) + share * BIG // (ARRIVE_END - FLY_END)
        return x, 0, "Ottie step right" if frame // 4 % 2 else "Ottie right"
    return lane_x(LIFT_SPOT), 0, "Ottie down"


def draw_jar(frame: int) -> None:
    if WALK_END <= frame < FUSE_END:
        x = lane_x(DROP_SPOT) + 4
        if (FUSE_END - frame) < TILE and frame // 2 % 2:
            pyxel.pal(CLAY, OCHRE)
        sprite("Jar", x, TOP + 4)
        pyxel.pal()
        pyxel.rect(x + 12 + frame % 3 * 2 - 2, TOP, 2, 2, CREAM)
    if FUSE_END <= frame < FUSE_END + 10:
        radius = 12 + (frame - FUSE_END) * 4
        pyxel.circ(lane_x(DROP_SPOT) + TILE, TOP + TILE, radius, OCHRE)
        pyxel.circ(lane_x(DROP_SPOT) + TILE, TOP + TILE, radius // 2, CREAM)


def draw_scene(clock: int) -> None:
    frame = clock % LOOP
    draw_lane()
    draw_jar(frame)
    x, lift, name = hero_spot(frame)
    if frame >= ARRIVE_END and frame // 8 % 2:
        pyxel.rectb(lane_x(LIFT_SPOT) - 2, TOP - 2, BIG + 4, BIG + 4, OCHRE)
    if lift:
        pyxel.elli(x + 6, TOP + 22, 22, 10, ROCKY)
    sprite(name, x + 2, TOP + 2 - lift)
