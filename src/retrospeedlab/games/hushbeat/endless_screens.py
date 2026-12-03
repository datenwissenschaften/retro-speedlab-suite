import pyxel

from retrospeedlab.games.hushbeat import layout as at
from retrospeedlab.games.hushbeat.clock import bpm
from retrospeedlab.games.hushbeat.draw import faded, scaled_sprite, solid, sprite
from retrospeedlab.games.hushbeat.endless_flow import STRIKE_LIMIT
from retrospeedlab.games.hushbeat.heists import HEISTS
from retrospeedlab.games.hushbeat.palette import BONE, FOG, GOLD, INK, LIME, NIGHT, ORANGE, RED, SLATE
from retrospeedlab.games.hushbeat.screens import draw_sky, themed_band
from retrospeedlab.games.hushbeat.sheet import FONT
from retrospeedlab.games.hushbeat.stage import endless_now
from retrospeedlab.games.hushbeat.themes import THEMES
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word

PRIZE_Y = 112
PRIZE_GAP = 44
PRIZE_SCALE = 2
GLOW_RADIUS = 18
OVER_BLINK = 30


def draw_prizes(ram: Memory, heists: tuple[int, ...]) -> None:
    left = pyxel.width // 2 - (len(heists) - 1) * PRIZE_GAP // 2
    glow = GLOW_RADIUS + ram[at.FRAME] // 8 % 3
    for index, heist in enumerate(heists):
        center = (left + index * PRIZE_GAP, PRIZE_Y)
        faded(0.35)
        pyxel.circ(*center, glow, THEMES[heist].accent)
        solid()
        scaled_sprite(HEISTS[heist].prize, center, PRIZE_SCALE)


def draw_endless_intro(ram: Memory) -> None:
    level = endless_now(ram)
    first = level.heists[0]
    pyxel.cls(INK)
    themed_band(first, 20)
    themed_band(level.heists[-1], 204)
    write_centered(FONT, 46, "ENDLESS MODE", (GOLD, NIGHT), 1)
    write_centered(FONT, 60, f"LEVEL {word(ram, at.CLEARED) + 1}", (THEMES[first].accent, NIGHT), 2)
    draw_prizes(ram, level.heists)
    write_centered(FONT, 140, f"{len(level.rooms)} ROOMS TO CRACK", (BONE, INK), 1)
    write_centered(FONT, 151, f"BUSTS {ram[at.STRIKES]}/{STRIKE_LIMIT}  A CLEAN LEVEL FORGIVES ONE", (RED, INK), 1)
    write_centered(FONT, 162, f"THE SONG STARTS AT {bpm(level.tempo)} BPM", (ORANGE, INK), 1)
    haul = f"HAUL {word(ram, at.LOOT_TOTAL)}   TIME {stopwatch(triple(ram, at.TIMER))}"
    write_centered(FONT, 173, haul, (SLATE, INK), 1)


def draw_endless_over(ram: Memory) -> None:
    draw_sky(ram[at.FRAME])
    write_centered(FONT, 44, "ENDLESS RUN OVER", (GOLD, NIGHT), 2)
    write_centered(FONT, 70, "LEVELS CLEARED", (FOG, INK), 1)
    write_centered(FONT, 82, f"{word(ram, at.CLEARED)}", (BONE, NIGHT), 2)
    write_centered(FONT, 104, f"HAUL {word(ram, at.LOOT_TOTAL)}   BUSTS {word(ram, at.BUSTS)}", (GOLD, INK), 1)
    streak, close = word(ram, at.BEST_STREAK), word(ram, at.CLOSE_CALLS)
    write_centered(FONT, 116, f"BEST STREAK {streak}   CLOSE CALLS {close}", (FOG, INK), 1)
    write_centered(FONT, 128, f"TIME {stopwatch(triple(ram, at.TIMER))}", (BONE, INK), 1)
    sprite("Guard side", 104, 144, False)
    sprite("Juno caught", 128, 144, False)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // OVER_BLINK % 2 == 0:
        write_centered(FONT, 170, "PRESS ENTER", (LIME, INK), 1)
