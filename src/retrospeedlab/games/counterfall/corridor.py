import pyxel

from retrospeedlab.games.counterfall.cast import HERO, RUN_CYCLE, blit, upside_down
from retrospeedlab.games.counterfall.draw import recolor, tile
from retrospeedlab.games.counterfall.palette import BONE, CYAN, GOLD, INK, ORANGE, TEAL
from retrospeedlab.games.counterfall.scenery import draw_backdrop
from retrospeedlab.games.counterfall.themes import Theme

CEILING, FLOOR = 64, 168
KIT_TALL = 32
FALL_FRAMES, IRON_LAG = 12, 4
RISING_GHOSTS, FALLING_GHOSTS = (BONE, CYAN, TEAL), (GOLD, ORANGE)


def strips(theme: Theme, area: int, clock: int) -> None:
    pyxel.cls(INK)
    draw_backdrop(theme, area, CEILING - 40, clock)
    pyxel.rect(0, FLOOR + 8, pyxel.width, pyxel.height - FLOOR - 8, INK)
    recolor(theme.wall)
    for x in range(0, pyxel.width, 8):
        tile("Wall A" if x % 16 else "Wall B", x, CEILING - 8)
        tile("Wall B" if x % 16 else "Wall A", x, FLOOR)
    pyxel.pal()
    pyxel.line(0, CEILING - 1, pyxel.width, CEILING - 1, theme.glow)
    pyxel.line(0, FLOOR, pyxel.width, FLOOR, theme.edge)


def fallen(clock: int, flips: tuple[int, ...], start_up: bool, low: int) -> tuple[int, bool, bool]:
    top, up = (CEILING if start_up else low), start_up
    for flip in flips:
        if clock < flip:
            break
        start, up = top, not up
        done = min(FALL_FRAMES, clock - flip)
        top = start + ((CEILING if up else low) - start) * done // FALL_FRAMES
    falling = any(0 <= clock - flip < FALL_FRAMES for flip in flips)
    return top, up, falling


def stand(name: str, x: int, top: int, up: bool, tall: int) -> None:
    if up:
        upside_down(name, x, top, False, HERO)
    else:
        blit(name, x, top + tall, False, HERO)


def kit_flipping(x: int, clock: int, flips: tuple[int, ...], start_up: bool, running: bool) -> None:
    top, up, falling = fallen(clock, flips, start_up, FLOOR - KIT_TALL)
    name = "Kit fall" if falling else RUN_CYCLE[clock // 5 % len(RUN_CYCLE)] if running else "Kit stand"
    if falling:
        for ghost, color in enumerate(RISING_GHOSTS if up else FALLING_GHOSTS, start=1):
            for source in range(16):
                pyxel.pal(source, color)
            pyxel.dither(0.6 - ghost * 0.15)
            stand(name, x - ghost * 3, top + (ghost * 9 if up else -ghost * 9), up, KIT_TALL)
            pyxel.dither(1.0)
            pyxel.pal()
    stand(name, x, top, up, KIT_TALL)


def iron(x: int, clock: int, flips: tuple[int, ...], start_up: bool, low: int) -> int:
    top, up, _ = fallen(clock, tuple(flip + IRON_LAG for flip in flips), start_up, low)
    stand("Ballast", x, top, up, KIT_TALL)
    return top
