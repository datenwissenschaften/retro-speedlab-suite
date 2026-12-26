import pyxel

from retrospeedlab.games.saltskid.cast import CLOSE, FIGURE, WALK, blit, notes, walker
from retrospeedlab.games.saltskid.loft import ROSA_SEAT, table, walls
from retrospeedlab.games.saltskid.overlays import CONFETTI
from retrospeedlab.games.saltskid.palette import DUSK, GOLD, NIGHT, OCHRE, RED, ROSE, SALT, SKY, SLATE, TEAL, UMBER
from retrospeedlab.games.saltskid.rig import SHIRTS, Sail, finish_post, patched, plain, yacht
from retrospeedlab.games.saltskid.sheet import FONT
from retrospeedlab.games.saltskid.title import draw_flat, draw_sky
from retrospeedlab.games.shared.font import write_shadowed

PELL_GROUND, CHAMP_GROUND = 172, 160
OVERTAKEN, LOOKS_BACK, CROSSED = 90, (24, 84), 86
PAUSES, RESUMES = 64, 150
BUBBLE = (70, 92)
STREET, MARCHES = 176, 150
CROWD = ((-30, RED), (-52, ROSE), (-74, GOLD), (-96, SKY), (-118, SALT))
PARADE = walker(WALK, (-24, STREET), (150, STREET), (0, MARCHES))


def finish(clock: int) -> None:
    draw_sky()
    draw_flat(clock * 3)
    champ = 170 - clock * 50 // 120
    plain(Sail(champ + 14, 70, CHAMP_GROUND - 16, -78, 4), GOLD, SALT)
    yacht(champ, CHAMP_GROUND, 60, (DUSK, GOLD), "Marshal", LOOKS_BACK[0] <= clock < LOOKS_BACK[1])
    if LOOKS_BACK[0] <= clock < LOOKS_BACK[1]:
        write_shadowed(FONT, champ - 26, CHAMP_GROUND - 40 - clock // 4 % 2, "!", (GOLD, NIGHT), 2)
    pell = 80 + min(110, clock * 110 // OVERTAKEN)
    bob = clock // 6 % 2
    patched(Sail(pell + 8, 86 + bob, PELL_GROUND - 16, -46, 7), len(SHIRTS))
    yacht(pell, PELL_GROUND + bob, 38, (TEAL, SKY), "Pell", False)
    finish_post(400 - clock * 2, 70, PELL_GROUND + 6)
    if clock < CROSSED:
        return
    for piece in range(24):
        fall = (clock - CROSSED) * (2 + piece % 3)
        x = (piece * 37 + fall // 3) % 256
        pyxel.rect(x, 44 + (piece * 23 + fall) % 130, 2, 2, CONFETTI[piece % len(CONFETTI)])
    write_shadowed(FONT, pell - 8, 56 - min(8, (clock - CROSSED) // 2), "1ST", (GOLD, NIGHT), 2)


def alone(clock: int) -> None:
    walls(clock, False, 0)
    wondering = PAUSES <= clock < RESUMES
    blit("Rosa" if wondering else "Rosa sad", *ROSA_SEAT, False, CLOSE)
    table(clock, 0 if wondering else 1)
    if not wondering:
        return
    grown = min(3, (clock - PAUSES) // 10)
    for puff in range(grown):
        pyxel.circ(BUBBLE[0] + 24 + puff * 8, BUBBLE[1] + 24 - puff * 8, 2 + puff, SALT)
    if grown == 3:
        pyxel.elli(BUBBLE[0] - 22, BUBBLE[1] - 22, 44, 34, SALT)
        patched(Sail(BUBBLE[0] - 2, BUBBLE[1] - 16, BUBBLE[1] + 6, -14, 0), len(SHIRTS))


def parade(clock: int) -> None:
    draw_sky()
    pyxel.rect(0, 100, 256, STREET - 100, NIGHT)
    for house in range(0, 256, 40):
        pyxel.rect(house, 70 + house % 3 * 12, 36, STREET - 70, (UMBER, OCHRE, DUSK)[house // 40 % 3])
        pyxel.tri(house - 2, 70 + house % 3 * 12, house + 38, 70 + house % 3 * 12, house + 18, 56 + house % 3 * 12, RED)
        for pane in (house + 6, house + 22):
            pyxel.rect(pane, 96 + house % 3 * 12, 8, 10, GOLD)
    pyxel.rect(0, STREET, 256, 64, SLATE)
    for x in range(0, 256, 12):
        pyxel.line(x + STREET % 6, STREET + 4, x + 6, STREET + 4, DUSK)
    x, _ = PARADE.place(clock)
    for offset, color in CROWD:
        pyxel.pal(TEAL, color)
        cheering = (clock // 8 + offset) % 2
        blit("Pell cheer" if cheering else "Pell stand", x + offset, STREET - cheering, False, FIGURE)
    pyxel.pal()
    pyxel.rect(x + 7, 118, 2, STREET - 132, NIGHT)
    patched(Sail(x + 8, 70, 118, -44, round(pyxel.sin(clock * 6) * 5)), len(SHIRTS))
    blit(PARADE.name(clock) if clock < MARCHES else "Pell cheer", x, STREET, False, FIGURE)
    notes(x, STREET - 40, clock, 14)
