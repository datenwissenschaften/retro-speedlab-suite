import pyxel

from retrospeedlab.games.cinderhook import layout as at
from retrospeedlab.games.cinderhook.boss import HALF_HEIGHT, HALF_WIDTH, boss_center, hits_taken
from retrospeedlab.games.cinderhook.codes import FINALE
from retrospeedlab.games.cinderhook.drops import drop_bases, drop_spot
from retrospeedlab.games.cinderhook.palette import BARK, BONE, CYAN, FOG, GOLD, NIGHT, RED, SLATE, TEAL, WOOD
from retrospeedlab.games.cinderhook.tuning import PLAYFIELD_TOP

CLOUD_PUFFS = ((-18, 12, 8), (-8, 15, 9), (4, 15, 9), (16, 12, 8), (-26, 8, 5), (25, 8, 5))
CRACKS = ((-12, -6, -7, -1), (10, -8, 14, -2), (-4, -11, 1, -7), (12, 4, 7, 8), (-14, 4, -9, 9), (2, 9, 6, 12))
GLASS_RADIUS = 9


def cloud(x: int, y: int, frame: int) -> None:
    for index, (dx, dy, radius) in enumerate(CLOUD_PUFFS):
        wobble = (frame // 6 + index) % 3 - 1
        pyxel.circ(x + dx, y + dy + wobble, radius, SLATE)
    for index, (dx, dy, radius) in enumerate(CLOUD_PUFFS[:4]):
        pyxel.circ(x + dx, y + dy + 2, radius - 3, NIGHT if index % 2 else SLATE)
    for lane in range(-14, 16, 7):
        drop = (frame * 2 + lane * 5) % 14
        pyxel.line(x + lane, y + 22 + drop, x + lane - 1, y + 25 + drop, CYAN)


def tank(x: int, y: int, frame: int, hits: int) -> None:
    pyxel.rect(x - 3, y - HALF_HEIGHT - 8, 7, 8, BARK)
    pyxel.rect(x - 5, y - HALF_HEIGHT - 10, 11, 3, WOOD)
    pyxel.elli(x - HALF_WIDTH, y - HALF_HEIGHT, HALF_WIDTH * 2, HALF_HEIGHT * 2, BARK)
    pyxel.elli(x - HALF_WIDTH + 2, y - HALF_HEIGHT + 1, HALF_WIDTH * 2 - 4, HALF_HEIGHT * 2 - 4, WOOD)
    pyxel.elli(x - HALF_WIDTH + 6, y - HALF_HEIGHT + 3, HALF_WIDTH - 2, 6, GOLD)
    for side in (-1, 1):
        pyxel.line(x + side * HALF_WIDTH, y, x + side * (HALF_WIDTH + 6), y + 6, SLATE)
        pyxel.circ(x + side * (HALF_WIDTH + 6), y + 7, 2, FOG)
    pyxel.circ(x, y + 3, GLASS_RADIUS + 1, NIGHT)
    pyxel.circ(x, y + 3, GLASS_RADIUS, TEAL)
    level = y + 3 + (frame // 8 % 3) - 1
    pyxel.rect(x - GLASS_RADIUS + 2, level, GLASS_RADIUS * 2 - 3, 2, CYAN)
    pyxel.pset(x - 4, y - 2, BONE)
    for side in (-1, 1):
        pyxel.rect(x + side * 9 - 2, y - 8, 5, 3, RED)
        pyxel.line(x + side * 6, y - 10, x + side * 13, y - 12, NIGHT)
    for crack in CRACKS[:hits]:
        pyxel.line(x + crack[0], y + crack[1], x + crack[2], y + crack[3], NIGHT)


def draw_boss(ram: bytes, camera: int, frame: int) -> None:
    x, y = boss_center(ram)
    x, y = x - camera, y + PLAYFIELD_TOP
    shake = (frame % 2) * 2 - 1 if ram[at.MODE] == FINALE else 0
    cloud(x + shake, y, frame)
    flashing = ram[at.BOSS_FLASH] and frame // 3 % 2
    if flashing:
        for color in range(16):
            pyxel.pal(color, BONE)
    tank(x + shake, y, frame, hits_taken(ram))
    pyxel.pal()


def draw_drops(ram: bytes, camera: int) -> None:
    for base in drop_bases():
        if not ram[base + at.DROP_LIFE]:
            continue
        x, y = drop_spot(ram, base)
        x, y = x - camera, y + PLAYFIELD_TOP
        pyxel.tri(x - 2, y, x + 2, y, x, y - 5, CYAN)
        pyxel.circ(x, y, 2, CYAN)
        pyxel.pset(x - 1, y - 1, BONE)
