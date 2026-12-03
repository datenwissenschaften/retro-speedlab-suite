import pyxel

from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text
from retrospeedlab.games.sumspire.art import GLUB_CANVASES
from retrospeedlab.games.sumspire.draw import screen_centered, short_number, sprite
from retrospeedlab.games.sumspire.floors import TOWERS, Tower
from retrospeedlab.games.sumspire.layout import (
    BEST_CHAIN,
    CLOSE_CALLS,
    ENDLESS,
    ENDLESS_CLEARED,
    FRAME,
    LEVEL,
    MODE_TIMER,
    POWER,
    SPLIT,
    SPLIT_SIZE,
    SPLITS,
    TIMER,
    TOTAL_EATEN,
    UNLOCKED,
)
from retrospeedlab.games.sumspire.palette import GOLD, INK, LIME, MINT, MIST, NIGHT, ORANGE, PLUM, RED, STONE, WHITE
from retrospeedlab.games.sumspire.sheet import FONT, glub_name
from retrospeedlab.games.sumspire.title import draw_logo, draw_spire, draw_stars
from retrospeedlab.games.sumspire.tuning import POWER_LIMIT
from retrospeedlab.games.sumspire.world import tower_of

NUMBER = 5
HOOK = "SWALLOW THE SMALLER. GROW. CLIMB."
TITLE_INK = TitleInk(WHITE, INK, GOLD)
SIZE_LABELS = ("SMALL", "MEDIUM", "LARGE")
JUMP_LABELS = ("HIGH JUMP", "MID JUMP", "LOW JUMP")
SIZE_SPOTS = (62, 128, 194)
SPLIT_TOP = 126
SPLIT_STEP = 10


def draw_title(ram: Memory) -> None:
    frame = ram[FRAME]
    pyxel.cls(INK)
    draw_stars(frame)
    draw_spire(frame)
    draw_logo(LOGO_Y, frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[UNLOCKED]), frame, TITLE_INK)


def growth_line(tower: Tower) -> tuple[str, str, str]:
    medium, large = tower.growth
    return f"UNDER {medium}", f"{medium}+", "NOT HERE" if large > POWER_LIMIT else f"{large}+"


def headings(ram: Memory, tower: Tower) -> tuple[str, str]:
    if ram[ENDLESS]:
        return "ENDLESS MODE", f"LEVEL {word(ram, ENDLESS_CLEARED) + 1}"
    final = ram[LEVEL] == len(TOWERS) - 1
    return "FINAL TOWER" if final else f"TOWER {ram[LEVEL] + 1} OF {len(TOWERS)}", tower.name


def draw_intro(ram: Memory) -> None:
    tower = tower_of(ram)
    pyxel.cls(INK)
    draw_stars(ram[FRAME])
    overline, name = headings(ram, tower)
    screen_centered(28, overline, STONE, 1)
    screen_centered(44, name, GOLD, 2)
    screen_centered(68, tower.tagline, MINT, 1)
    screen_centered(96, f"START POWER {tower.start_power}", WHITE, 1)
    for size, (x, label, limit) in enumerate(zip(SIZE_SPOTS, SIZE_LABELS, growth_line(tower))):
        width, height = GLUB_CANVASES[size]
        sprite(glub_name(size, "idle"), x - width // 2, 142 - height, False)
        screen_label(x, 150, label, MIST)
        screen_label(x, 160, limit, LIME)
        screen_label(x, 172, JUMP_LABELS[size], STONE)
    screen_centered(204, f"TIME {stopwatch(triple(ram, TIMER))}", STONE, 1)


def screen_label(center_x: int, y: int, text: str, color: int) -> None:
    write(FONT, center_x - len(text) * 3, y, text, color, 1)


def draw_clear(ram: Memory) -> None:
    pyxel.rect(0, 84, pyxel.width, 60, INK)
    pyxel.line(0, 84, pyxel.width, 84, GOLD)
    pyxel.line(0, 143, pyxel.width, 143, GOLD)
    screen_centered(92, "LEVEL CLEARED!" if ram[ENDLESS] else "TOWER CLEARED!", GOLD, 2)
    screen_centered(116, f"SPLIT {stopwatch(triple(ram, SPLIT))}", WHITE, 1)
    screen_centered(128, f"POWER {triple(ram, POWER)}", MINT, 1)


def draw_defeated(ram: Memory) -> None:
    pyxel.rect(0, 70, pyxel.width, 76, INK)
    pyxel.line(0, 70, pyxel.width, 70, GOLD)
    pyxel.line(0, 145, pyxel.width, 145, GOLD)
    screen_centered(78, "THE HOARD KING", ORANGE if ram[FRAME] // 4 % 2 else GOLD, 2)
    screen_centered(98, "IS SWALLOWED!", GOLD, 2)
    screen_centered(124, f"POWER {triple(ram, POWER)}", LIME, 1)
    screen_centered(134, f"TIME {stopwatch(triple(ram, TIMER))}", WHITE, 1)


def draw_win(ram: Memory) -> None:
    frame = ram[FRAME]
    pyxel.cls(INK)
    draw_stars(frame)
    screen_centered(14, "THE KING WENT DOWN IN ONE GULP.", MINT, 1)
    screen_centered(28, "SUMMIT REACHED", GOLD, 2)
    screen_centered(52, "FINAL TIME", MIST, 1)
    screen_centered(64, stopwatch(triple(ram, TIMER)), WHITE, 2)
    screen_centered(88, f"FINAL POWER {short_number(triple(ram, POWER))}", LIME, 1)
    screen_centered(100, f"SWALLOWED {word(ram, TOTAL_EATEN)}  BEST CHAIN x{ram[BEST_CHAIN]}", MINT, 1)
    screen_centered(110, f"CLOSE CALLS {ram[CLOSE_CALLS]}", GOLD, 1)
    for index, tower in enumerate(TOWERS):
        split = stopwatch(triple(ram, SPLITS + index * SPLIT_SIZE))
        y = SPLIT_TOP + index * SPLIT_STEP
        write(FONT, 48, y, tower.name, STONE, 1)
        write(FONT, 168, y, split, WHITE, 1)
    bounce = abs(frame % 40 - 20) // 4
    sprite(glub_name(2, "jump" if bounce > 2 else "idle"), 117, 196 - bounce, False)
    pyxel.line(40, 219, 216, 219, PLUM)
    if not ram[MODE_TIMER] and frame // 30 % 2:
        screen_centered(226, "PRESS ENTER", WHITE, 1)


def draw_game_over(ram: Memory) -> None:
    pyxel.cls(INK)
    screen_centered(96, "GAME OVER", RED, 2)
    screen_centered(126, f"REACHED {TOWERS[ram[LEVEL]].name}", MIST, 1)
    screen_centered(138, f"SWALLOWED {word(ram, TOTAL_EATEN)}", NIGHT if ram[FRAME] // 20 % 2 else STONE, 1)


def draw_endless_over(ram: Memory) -> None:
    frame = ram[FRAME]
    pyxel.cls(INK)
    draw_stars(frame)
    screen_centered(28, "ENDLESS MODE", STONE, 1)
    screen_centered(42, "GAME OVER", RED, 2)
    screen_centered(74, "LEVELS CLEARED", MIST, 1)
    screen_centered(86, str(word(ram, ENDLESS_CLEARED)), GOLD, 2)
    screen_centered(112, f"SWALLOWED {word(ram, TOTAL_EATEN)}  BEST CHAIN x{ram[BEST_CHAIN]}", MINT, 1)
    screen_centered(124, f"CLOSE CALLS {ram[CLOSE_CALLS]}", LIME, 1)
    screen_centered(136, f"TIME {stopwatch(triple(ram, TIMER))}", WHITE, 1)
    width, _ = GLUB_CANVASES[0]
    sprite(glub_name(0, "hurt"), pyxel.width // 2 - width // 2, 150, False)
    if not ram[MODE_TIMER] and frame // 30 % 2:
        screen_centered(172, "PRESS ENTER", WHITE, 1)
