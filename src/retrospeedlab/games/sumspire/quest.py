import pyxel

from retrospeedlab.games.sumspire.cast import blit, glub
from retrospeedlab.games.sumspire.draw import centered, sprite_scaled
from retrospeedlab.games.sumspire.palette import BROWN, DUSK, GOLD, LIME, NIGHT, ORANGE, PLUM, STONE, WHITE
from retrospeedlab.games.sumspire.pantry import ROOM_FLOOR, draw_pantry
from retrospeedlab.games.sumspire.sheet import spot
from retrospeedlab.games.sumspire.title import draw_stars

PUFF = ((0, 0, 4), (60, 0, 4), (70, 1, 4), (82, 2, 3))
NUDGE = 140
GROUND, TOWER_LEFT, TOWER_RIGHT, TOWER_TOP = 196, 76, 180, -250
PAN_FROM, PAN_FRAMES, PAN = 40, 130, 236
LEDGES = (
    (0, 150, "Puffcap", 1, 2),
    (1, 86, "Scuttle", 1, 6),
    (0, 22, "Boing", 2, 25),
    (1, -42, "Grubling", 2, 90),
    (0, -106, "Warden", 2, 400),
)
LEDGE_WIDTH = 44
PILE_TOP = 142
PILE_ROWS = 4
BANNERS = (24, 72, 184, 232)


def puffing(clock: int) -> None:
    draw_pantry(0, 0, 0, False, clock)
    _, size, scale = next(each for each in reversed(PUFF) if clock >= each[0])
    pose = "gulp" if clock < PUFF[-1][0] + 12 else "squash" if clock // 24 % 2 else "idle"
    blit(glub(size, pose)[0], 150, 192, False, scale)
    if clock >= PUFF[-1][0]:
        for star in range(4):
            angle = clock * 4 + star * 90
            blit("Star", 150 + round(pyxel.cos(angle) * 46), 160 + round(pyxel.sin(angle) * 30), False, 1)
    seed_x = 108 - min(30, max(0, clock - NUDGE)) * 2
    lift = max(0, clock - NUDGE) * max(0, NUDGE + 30 - clock) // 12
    blit("Seed", seed_x, 192 - lift, False, 2)
    blit("Mouse up", 40, 192, False, 2)


def tower(clock: int) -> None:
    pyxel.rect(TOWER_LEFT, TOWER_TOP, TOWER_RIGHT - TOWER_LEFT, GROUND - TOWER_TOP, STONE)
    for row, y in enumerate(range(TOWER_TOP, GROUND, 8)):
        for x in range(TOWER_LEFT - row % 2 * 8, TOWER_RIGHT, 16):
            pyxel.rectb(max(TOWER_LEFT, x), y, min(16, TOWER_RIGHT - max(TOWER_LEFT, x)), 8, DUSK)
    pyxel.circ((TOWER_LEFT + TOWER_RIGHT) // 2, TOWER_TOP, 30 + clock // 8 % 2 * 2, GOLD)
    for side, y, foe, scale, power in LEDGES:
        left = TOWER_LEFT - 24 if side == 0 else TOWER_RIGHT - LEDGE_WIDTH + 24
        pyxel.rect(left, y, LEDGE_WIDTH, 6, BROWN)
        pyxel.line(left, y, left + LEDGE_WIDTH - 1, y, GOLD)
        for crumb in range(4):
            pyxel.rect(left + 6 + crumb * 10, y - 2, 2, 2, ORANGE)
        x = left + LEDGE_WIDTH // 2
        name = f"{foe} {clock // 16 % 2 + 1}"
        blit(name, x, y, side == 1, scale)
        centered(x, y - spot(name).height * scale - 10, str(power), LIME, 1)
    for (_, low, *_), (side, high, *_) in zip(LEDGES, LEDGES[1:]):
        for crumb in range(1, 6):
            x = TOWER_LEFT + 24 + (crumb if side == 1 else 6 - crumb) * (TOWER_RIGHT - TOWER_LEFT - 48) // 6
            pyxel.rect(x, low - (low - high) * crumb // 6, 3, 3, GOLD if (clock // 6 + crumb) % 4 else ORANGE)


def climbing(clock: int) -> None:
    pyxel.cls(NIGHT)
    draw_stars(clock)
    pan = PAN * min(PAN_FRAMES, max(0, clock - PAN_FROM)) // PAN_FRAMES
    pyxel.camera(0, -pan)
    tower(clock)
    pyxel.rect(0, GROUND, pyxel.width, 40, DUSK)
    hop = clock % 20
    blit(glub(0, "jump" if hop < 10 else "idle")[0], 40, GROUND - hop * (20 - hop) // 4, False, 2)
    pyxel.camera()


def hoard(clock: int) -> None:
    pyxel.cls(NIGHT)
    for x in BANNERS:
        pyxel.rect(x - 8, 0, 16, 60, PLUM)
        pyxel.tri(x - 8, 60, x + 8, 60, x, 70, PLUM)
        blit("Star", x, 40 + clock // 20 % 2, False, 1)
    pyxel.rect(0, ROOM_FLOOR, pyxel.width, pyxel.height - ROOM_FLOOR, DUSK)
    pyxel.elli(40, PILE_TOP, 176, 80, BROWN)
    for row in range(PILE_ROWS):
        half = 72 - abs(row - 1) * 14
        for index, x in enumerate(range(128 - half + row % 2 * 5, 128 + half, 11)):
            blit(("Seed", "Raisin", "Seed")[(index + row) % 3], x, PILE_TOP + 12 + row * 9, (index + row) % 2 == 1, 1)
    for glint in range(5):
        if (clock // 6 + glint) % 7 == 0:
            pyxel.pset(64 + glint * 31, PILE_TOP + 12 + glint * 5, WHITE)


def king_on_top(clock: int) -> None:
    hoard(clock)
    gulping = clock // 24 % 3 == 2
    sprite_scaled("Hoard King gulp" if gulping else "Hoard King", 128, PILE_TOP - 28, 2.0)
    if gulping:
        phase = clock % 24
        blit("Seed", 90 + phase * 38 // 24, PILE_TOP + 4 - phase * (24 - phase) // 3, False, 1)
    hop = max(0, clock - 150) % 30
    blit(glub(0, "jump" if 0 < hop < 15 else "idle")[0], 30, 196 - hop * (30 - hop) // 12, False, 2)
