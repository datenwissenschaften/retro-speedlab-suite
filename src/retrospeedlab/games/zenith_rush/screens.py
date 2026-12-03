import pyxel

from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write_centered, write_shadowed
from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text
from retrospeedlab.games.zenith_rush import layout as at
from retrospeedlab.games.zenith_rush.backdrop import draw_backdrop
from retrospeedlab.games.zenith_rush.course import cleared, current_stage, endless_on
from retrospeedlab.games.zenith_rush.endless_screens import draw_endless_over
from retrospeedlab.games.zenith_rush.palette import CRIMSON, CYAN, DUSK, NAVY, ORCHID, SILVER, VOID, WHITE, YELLOW
from retrospeedlab.games.zenith_rush.sheet import FONT
from retrospeedlab.games.zenith_rush.sprites import animation, blit, blit_scaled
from retrospeedlab.games.zenith_rush.stages import STAGES
from retrospeedlab.games.zenith_rush.themes import TITLE_THEME

SHADOW = (WHITE, NAVY)
DEMO_PERIOD = 120
DEMO_PARRY = 60
DEMO_SHIP_Y = 168
DEMO_FOE_Y = 104
DEMO_RING = 22
HERO_SCALE = 2
NUMBER = 3
HOOK = "MEET THE SHOT. SEND IT HOME."
TITLE_INK = TitleInk(WHITE, NAVY, YELLOW)
PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT = 16, 14, 224, 212


def draw_demo(frame: int) -> None:
    clock = frame % DEMO_PERIOD
    blit_scaled(f"Pod {1 + (clock < DEMO_PARRY)}", 128, DEMO_FOE_Y, HERO_SCALE)
    if clock < DEMO_PARRY:
        blit(
            f"Pellet {animation(frame, 2)}",
            128,
            DEMO_FOE_Y + 14 + clock * (DEMO_SHIP_Y - DEMO_FOE_Y - 38) // DEMO_PARRY,
        )
    elif clock < DEMO_PARRY + 14:
        blit(f"Reflected {animation(frame, 2)}", 128, DEMO_SHIP_Y - 24 - (clock - DEMO_PARRY) * 3)
    if DEMO_PARRY - 6 <= clock < DEMO_PARRY + 4:
        pyxel.circb(128, DEMO_SHIP_Y, DEMO_RING, CYAN if frame % 2 else WHITE)
    if DEMO_PARRY <= clock < DEMO_PARRY + 10:
        pyxel.circb(128, DEMO_SHIP_Y, DEMO_RING + (clock - DEMO_PARRY) * 2, YELLOW)
    blit_scaled(f"Wake {animation(frame * 2, 2)}", 128, DEMO_SHIP_Y + 18, HERO_SCALE)
    blit_scaled("Swiftlet", 128, DEMO_SHIP_Y, HERO_SCALE)


def draw_title(ram: bytes) -> None:
    frame = ram[at.FRAME]
    draw_backdrop(TITLE_THEME, frame * 3, 300, frame)
    write_centered(FONT, LOGO_Y, "PARRY", (YELLOW, CRIMSON), 2)
    write_centered(FONT, LOGO_Y + 20, "SWIFT", (CYAN, NAVY), 2)
    draw_demo(frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), frame, TITLE_INK)


def draw_intro(ram: bytes) -> None:
    stage = current_stage(ram)
    heading = f"ENDLESS LEVEL {cleared(ram) + 1}" if endless_on(ram) else f"{ram[at.LEVEL] + 1} OF {len(STAGES)}"
    pyxel.rect(0, 84, 256, 54, VOID)
    pyxel.line(0, 84, 255, 84, CYAN)
    pyxel.line(0, 137, 255, 137, CYAN)
    write_centered(FONT, 90, stage.name.upper(), (YELLOW, NAVY), 2)
    write_centered(FONT, 110, heading, SHADOW, 1)
    write_centered(FONT, 122, stage.motto.upper(), (CYAN, NAVY), 1)


def draw_clear(ram: bytes) -> None:
    pyxel.rect(0, 84, 256, 60, VOID)
    write_centered(FONT, 90, "STAGE CLEAR", (YELLOW, CRIMSON), 2)
    write_centered(FONT, 112, f"TIME {stopwatch(triple(ram, at.SPLIT))}", SHADOW, 1)
    write_centered(FONT, 126, f"BEST CHAIN {ram[at.BEST_CHAIN]}", (CYAN, NAVY), 1)


def draw_defeated(ram: bytes) -> None:
    if ram[at.FRAME] % 20 < 14:
        write_centered(FONT, 100, "THE ZENITH FALLS", (YELLOW, CRIMSON), 2)


def draw_splits(ram: bytes) -> None:
    for index, stage in enumerate(STAGES):
        y = 104 + index * 11
        split = stopwatch(triple(ram, at.SPLITS + index * at.SPLIT_SIZE))
        write_shadowed(FONT, 52, y, f"{index + 1} {stage.name.upper()}", (SILVER, NAVY), 1)
        write_shadowed(FONT, 204 - text_width(split, 1), y, split, (YELLOW, NAVY), 1)


def draw_win(ram: bytes) -> None:
    frame = ram[at.FRAME]
    draw_backdrop(TITLE_THEME, frame * 3, 300, frame)
    pyxel.rect(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, VOID)
    pyxel.rectb(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, DUSK)
    write_centered(FONT, 22, "ZENITH REACHED", (YELLOW, CRIMSON), 2)
    write_centered(FONT, 40, "NOTHING ABOVE YOU NOW BUT STARS.", (CYAN, NAVY), 1)
    write_centered(FONT, 54, "FINAL TIME", (SILVER, NAVY), 1)
    write_centered(FONT, 66, stopwatch(triple(ram, at.TIMER)), (WHITE, ORCHID), 2)
    draw_splits(ram)
    write_centered(FONT, 178, f"SCORE {triple(ram, at.SCORE):07d}", SHADOW, 1)
    write_centered(FONT, 190, f"BEST CHAIN {ram[at.BEST_CHAIN]}  PARRIES {word(ram, at.PARRIES)}", (CYAN, NAVY), 1)
    if not ram[at.MODE_TIMER] and frame % 40 < 28:
        write_centered(FONT, 214, "PRESS ENTER", SHADOW, 1)


def draw_game_over(ram: bytes) -> None:
    if endless_on(ram):
        draw_endless_over(ram)
        return
    pyxel.cls(VOID)
    write_centered(FONT, 96, "GAME OVER", (CRIMSON, NAVY), 2)
    write_centered(FONT, 124, f"SCORE {triple(ram, at.SCORE):07d}", SHADOW, 1)
