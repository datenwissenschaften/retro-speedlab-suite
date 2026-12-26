import pyxel

from retrospeedlab.games.caromfist.cast import HERO, PROP, act, blit, pose, spun
from retrospeedlab.games.caromfist.draw import tinted
from retrospeedlab.games.caromfist.palette import BRASS, CORAL, FOAM, NIGHT, PEACH, RUST, SEA, SLATE, STEEL, WHITE
from retrospeedlab.games.caromfist.scenery import street_scene
from retrospeedlab.games.shared.cutscene import Move

HARBOR_OFFICE, NETLOFTS = 5, 0
GROUND = 190
SEA_TOP = 112
PILLARS = (124, 176)
CHAIN_LINKS = 9
SHIP_X = 220
COINS_EVERY = 14
CREWS = (("Deckhand", 60), ("Hookman", 88), ("Clacker", 176), ("Deckhand", 204))
PUNCH, FOLLOW = 60, 8
FLIGHT, SPEED = 40, 4
STRUCK = (("Deckhand", 136), ("Hookman", 168), ("Deckhand", 200))
THROWN = Move(("Bruiser",), 8, (104, GROUND), (250, GROUND + 10), 10, 90, 110, False, HERO)
SPLASH = 90
CHAIN_DROPS = 104
GATE, GATE_TOP, GATE_HEIGHT = (196, 244), 100, 80


def chain(left: int, right: int, y: int, sag: int, color: int) -> None:
    for link in range(CHAIN_LINKS + 1):
        x = left + (right - left) * link // CHAIN_LINKS
        dip = sag * link * (CHAIN_LINKS - link) * 4 // (CHAIN_LINKS * CHAIN_LINKS)
        pyxel.ellib(x - 3, y + dip - 2, 7, 5, color)


def ship(x: int, y: int) -> None:
    pyxel.tri(x - 24, y, x + 24, y, x + 18, y + 10, RUST)
    pyxel.rect(x - 24, y - 2, 48, 3, WHITE)
    pyxel.rect(x - 6, y - 14, 16, 12, WHITE)
    pyxel.rect(x + 2, y - 26, 3, 12, SLATE)
    pyxel.tri(x + 5, y - 26, x + 5, y - 18, x + 14, y - 22, CORAL)
    blit("Fish", x - 14, y - 4, False, PROP)


def gate(clock: int) -> None:
    pyxel.cls(CORAL)
    pyxel.rect(0, 60, pyxel.width, SEA_TOP - 60, PEACH)
    pyxel.rect(0, SEA_TOP, pyxel.width, 200 - SEA_TOP, SEA)
    for row in range(SEA_TOP + 6, 200, 8):
        shift = (clock // 3 + row * 7) % 24
        for x in range(-shift, pyxel.width, 24):
            pyxel.line(x, row, x + 6, row, FOAM)
    ship(SHIP_X, SEA_TOP + 34 + clock // 20 % 2)
    for x in PILLARS:
        pyxel.rect(x - 8, 70, 16, 130, SLATE)
        pyxel.rect(x - 10, 66, 20, 6, STEEL)
    for row in range(3):
        chain(PILLARS[0], PILLARS[1], 96 + row * 26, 10, STEEL if row % 2 else WHITE)
    lock = (sum(PILLARS) // 2, 136 + 4)
    pyxel.rect(lock[0] - 6, lock[1], 12, 10, BRASS)
    pyxel.circb(lock[0], lock[1], 4, STEEL)


def coins(x: int, y: int, count: int) -> None:
    for coin in range(count):
        pyxel.elli(x - 5, y - coin * 3, 11, 4, BRASS)
        pyxel.line(x - 4, y - coin * 3 + 1, x + 4, y - coin * 3 + 1, PEACH)


def toll(clock: int) -> None:
    street_scene(0, clock, HARBOR_OFFICE)
    for boss, x in (("Crabhulk", 40), ("Bruiser", 216)):
        tinted(NIGHT)
        blit(boss, x, GROUND - 20, x > 128, HERO)
        pyxel.pal()
    for name, x in CREWS:
        blit(name, x, GROUND, x > 128, HERO)
    blit("Bruiser windup" if clock // 30 % 2 else "Bruiser", 128, GROUND, False, HERO)
    coins(150, GROUND - 4, min(12, clock // COINS_EVERY))
    flip = clock % COINS_EVERY
    pyxel.elli(150 - 5, GROUND - 40 - flip * (COINS_EVERY - flip) // 3, 11, 4 - flip % 2 * 3, BRASS)


def punch(clock: int) -> None:
    street_scene(clock // 2, clock, NETLOFTS)
    act(pose(("Tamsin",), (70, GROUND), (0, PUNCH), False), clock)
    act(pose(("Tamsin jab",), (70, GROUND), (PUNCH, PUNCH + FOLLOW), False), clock)
    act(pose(("Tamsin launch",), (70, GROUND), (PUNCH + FOLLOW, 255), False), clock)
    for name, x in STRUCK:
        # Each foe flies off the moment the one before reaches him.
        hit = PUNCH + (x - STRUCK[0][1]) // SPEED
        if clock < hit:
            blit(name, x, GROUND, True, HERO)
            continue
        since = clock - hit
        spun(name, x + since * SPEED, GROUND - 24 - since * (FLIGHT - since) // 6, since * 24, HERO)
        if since < 6:
            pyxel.circb(x, GROUND - 24, 6 + since * 2, WHITE)


def pier(clock: int) -> None:
    street_scene(0, clock, HARBOR_OFFICE)
    drop = max(0, clock - CHAIN_DROPS) * 4
    for row in range(2) if drop < GATE_HEIGHT else ():
        chain(*GATE, GATE_TOP + 14 + row * 26 + drop, 8, STEEL if row else WHITE)
    for x in GATE:
        pyxel.rect(x - 4, GATE_TOP, 8, GATE_HEIGHT, SLATE)
        pyxel.rect(x - 6, GATE_TOP - 4, 12, 5, STEEL)
    act(pose(("Tamsin launch",), (56, GROUND), (0, 255), False), clock)
    if clock < THROWN.finish:
        x, y = THROWN.place(clock)
        spun("Bruiser", x, y - 24, clock * 12, HERO)
    for ring in range(3):
        since = clock - SPLASH - ring * 6
        if 0 <= since < 30:
            pyxel.circb(250, GROUND - since, 3 + since // 3, FOAM)
