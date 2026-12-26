import pyxel

from retrospeedlab.games.milkhop.cast import CLOSE, HERO, act, blit, glint, note
from retrospeedlab.games.milkhop.home import wall
from retrospeedlab.games.milkhop.palette import INK, MILK, MUSTARD, PLANK, RIPPLE, ROSE, WOOD
from retrospeedlab.games.shared.cutscene import Move

TABLE_Y = 146
GLASS = ((122, 40), (156, 30), (190, 20))
TAPS = ((36, 2), (72, 1), (90, 2), (108, 0), (144, 1), (162, 2))
HAND = (50, 136)
RING, RISE, LIFT = 10, 44, 10
MILA_SPOT = (226, 166)
MILA_BOBS = tuple(Move(("Mila",), 4, MILA_SPOT, MILA_SPOT, time, time + 10, 3, True, CLOSE) for time, _ in TAPS)


def bottle(x: int, fill: int, ringing: bool) -> None:
    pyxel.rect(x - 9, TABLE_Y - 40, 18, 40, RIPPLE)
    pyxel.rect(x - 5, TABLE_Y - 50, 10, 11, RIPPLE)
    pyxel.rect(x - 7, TABLE_Y - fill, 14, fill - 2, MILK)
    pyxel.rect(x - 6, TABLE_Y - 54, 12, 5, ROSE)
    pyxel.line(x - 6, TABLE_Y - 36, x - 6, TABLE_Y - 6, MILK)
    pyxel.rectb(x - 9, TABLE_Y - 40, 18, 40, INK)
    if ringing:
        for side in (-1, 1):
            pyxel.line(x + side * 13, TABLE_Y - 34, x + side * 16, TABLE_Y - 40, MUSTARD)
            pyxel.line(x + side * 14, TABLE_Y - 24, x + side * 18, TABLE_Y - 24, MUSTARD)


def finger_at(clock: int) -> tuple[int, int]:
    previous_time, previous = 0, HAND
    for time, glass in TAPS:
        target = (GLASS[glass][0] - 16, TABLE_Y - 26)
        if clock <= time:
            done = (clock - previous_time) / max(1, time - previous_time)
            lift = round(LIFT * (1 - abs(2 * done - 1)))
            x = previous[0] + round((target[0] - previous[0]) * done)
            return x, previous[1] + round((target[1] - previous[1]) * done) - lift
        previous_time, previous = time, target
    return previous


def tune(clock: int) -> None:
    wall()
    blit("Dad grin", 44, 182, False, 4)
    if not any(move.shown(clock) for move in MILA_BOBS):
        blit("Mila", *MILA_SPOT, True, CLOSE)
    for move in MILA_BOBS:
        act(move, clock)
    pyxel.rect(0, TABLE_Y, pyxel.width, pyxel.height - TABLE_Y, WOOD)
    pyxel.rect(0, TABLE_Y, pyxel.width, 4, PLANK)
    for index, (x, fill) in enumerate(GLASS):
        bottle(x, fill, any(glass == index and 0 <= clock - time < RING for time, glass in TAPS))
    for time, glass in TAPS:
        since = clock - time
        if 0 <= since < RISE:
            note(GLASS[glass][0] + since // 6 % 3 - 1, TABLE_Y - 60 - since)
        if 0 <= since < RING // 2:
            glint(GLASS[glass][0] + 4, TABLE_Y - 30, 3)
    x, y = finger_at(clock)
    for thick in range(-3, 4):
        pyxel.line(HAND[0], HAND[1] + thick, x - 6, y + 3 + thick, INK if abs(thick) == 3 else MILK)
    blit("Finger", x, y + 6, False, HERO)
