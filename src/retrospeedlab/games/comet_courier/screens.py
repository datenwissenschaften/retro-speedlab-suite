import pyxel

from retrospeedlab.games.comet_courier import layout as at
from retrospeedlab.games.comet_courier.actors import sprite
from retrospeedlab.games.comet_courier.backdrop import draw_backdrop
from retrospeedlab.games.comet_courier.hero import BLAZE_COLORS, BLAZE_TRAIL, PALETTE_SIZE, RUN_CYCLE
from retrospeedlab.games.comet_courier.palette import (
    BLACK,
    BROWN,
    CLEAR_KEY,
    COMET,
    DUSK,
    EMBER,
    GOLD,
    ROSE,
    SLATE,
    STEEL,
    WHITE,
)
from retrospeedlab.games.comet_courier.sheet import FONT, spot
from retrospeedlab.games.comet_courier.stages import STAGES, Stage
from retrospeedlab.games.comet_courier.themes import THEMES
from retrospeedlab.games.comet_courier.tuning import SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

NUMBER = 1
HOOK = "FAST PARCELS. HOT TAIL. NO BRAKES."
TITLE_INK = TitleInk(WHITE, BLACK, GOLD)
FLOOR_Y = 196
MARQUEE_HEIGHT = 84
HERO_SCALE = 2
HERO_X, HERO_Y = 124, FLOOR_Y - 24
AFTERIMAGE_GAP = 12
PANEL_LEFT, PANEL_TOP, PANEL_HEIGHT = 20, 36, 140
INTRO_EMBLEMS = ("Boltbug walk 1", "Hoverpuff 1", "Comet rock", "Comet orb glow", "Sparkpot firing", "Ironmaw stomp 1")
EMBLEM_SCALE = 2.0
TITLE_SCROLL = 2
SHADOW = (WHITE, BLACK)


def comet(frame: int) -> None:
    head = (frame * 3) % (SCREEN_WIDTH + 160) - 80
    for tail in range(24):
        color = WHITE if tail < 3 else COMET if tail < 10 else DUSK
        pyxel.pset(head - tail * 3, 50 + (head - tail * 3) // 6, color)


def big_sprite(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(
        x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY, scale=HERO_SCALE
    )


def title_pip(frame: int) -> None:
    name = RUN_CYCLE[frame // 6 % len(RUN_CYCLE)]
    for image, color in reversed(list(enumerate(BLAZE_TRAIL, start=1))):
        for source in range(PALETTE_SIZE):
            pyxel.pal(source, color)
        big_sprite(name, HERO_X - image * AFTERIMAGE_GAP, HERO_Y)
    pyxel.pal()
    for source, target in BLAZE_COLORS:
        pyxel.pal(source, target)
    big_sprite(name, HERO_X, HERO_Y)
    pyxel.pal()


def draw_title(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(BLACK)
    draw_backdrop(THEMES[0], frame * TITLE_SCROLL, frame)
    pyxel.rect(0, 0, SCREEN_WIDTH, MARQUEE_HEIGHT, BLACK)
    pyxel.line(0, MARQUEE_HEIGHT, SCREEN_WIDTH, MARQUEE_HEIGHT, DUSK)
    comet(frame)
    write_centered(FONT, LOGO_Y, "PIP", (GOLD, EMBER), 2)
    write_centered(FONT, LOGO_Y + 20, "EXPRESS", (COMET, DUSK), 2)
    pyxel.rect(0, FLOOR_Y, SCREEN_WIDTH, pyxel.height - FLOOR_Y, BLACK)
    pyxel.line(0, FLOOR_Y, SCREEN_WIDTH, FLOOR_Y, ROSE)
    title_pip(frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), frame, TITLE_INK)


def emblem(name: str, center_x: int, center_y: int) -> None:
    placement = spot(name)
    x, y = center_x - placement.width // 2, center_y - placement.height // 2
    pyxel.blt(
        x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY, scale=EMBLEM_SCALE
    )


def intro_heading(ram: bytes, stage: Stage) -> str:
    if ram[at.ENDLESS]:
        return f"ENDLESS RUN  {word(ram, at.ENDLESS_CLEARED)} CLEARED"
    return "LAST STOP" if stage.boss is not None else f"STOP {ram[at.LEVEL] + 1} OF {len(STAGES)}"


def draw_intro(ram: bytes, stage: Stage) -> None:
    pyxel.cls(BLACK)
    emblem(INTRO_EMBLEMS[stage.theme], SCREEN_WIDTH // 2, 48)
    write_centered(FONT, 84, intro_heading(ram, stage), (STEEL, BLACK), 1)
    write_centered(FONT, 100, stage.name, (GOLD, BROWN), 2)
    write_centered(FONT, 128, stage.tagline, (COMET, BLACK), 1)
    write_centered(FONT, 168, f"TIME {stopwatch(triple(ram, at.TIMER))}", (SLATE, BLACK), 1)


def draw_clear(ram: bytes) -> None:
    write_centered(FONT, 92, "DELIVERED!", (GOLD, BLACK), 2)
    write_centered(FONT, 118, f"SPLIT {stopwatch(triple(ram, at.SPLIT))}", SHADOW, 1)
    if ram[at.BEST_COMBO] > 1:
        write_centered(FONT, 130, f"BEST COMBO x{ram[at.BEST_COMBO]}", (COMET, BLACK), 1)


def draw_defeated(ram: bytes) -> None:
    write_centered(FONT, 92, "IRONMAW DOWN!", (GOLD, BLACK), 2)
    write_centered(FONT, 118, f"TIME {stopwatch(triple(ram, at.TIMER))}", SHADOW, 1)


def draw_win(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(BLACK)
    draw_backdrop(THEMES[1], frame, frame)
    comet(frame)
    pyxel.rect(PANEL_LEFT, PANEL_TOP, SCREEN_WIDTH - 2 * PANEL_LEFT, PANEL_HEIGHT, BLACK)
    pyxel.rectb(PANEL_LEFT, PANEL_TOP, SCREEN_WIDTH - 2 * PANEL_LEFT, PANEL_HEIGHT, ROSE)
    write_centered(FONT, PANEL_TOP + 12, "DELIVERED.", (GOLD, EMBER), 2)
    write_centered(FONT, PANEL_TOP + 34, "FURNACE COLD. PIP CLOCKS OFF.", (COMET, BLACK), 1)
    write_centered(FONT, PANEL_TOP + 56, "FINAL TIME", (STEEL, BLACK), 1)
    write_centered(FONT, PANEL_TOP + 68, stopwatch(triple(ram, at.TIMER)), (WHITE, DUSK), 2)
    write_centered(FONT, PANEL_TOP + 94, f"SCORE {triple(ram, at.SCORE):07d}", SHADOW, 1)
    write_centered(FONT, PANEL_TOP + 106, f"BEST COMBO x{ram[at.BEST_COMBO]}", (COMET, BLACK), 1)
    if not ram[at.MODE_TIMER] and frame // 30 % 2:
        write_centered(FONT, PANEL_TOP + 122, "PRESS ENTER", SHADOW, 1)
    sprite("Pip jump" if frame // 20 % 2 else "Pip idle", 120, 184, False)


def draw_game_over(ram: bytes) -> None:
    pyxel.cls(BLACK)
    write_centered(FONT, 100, "GAME OVER", (ROSE, BLACK), 2)
    write_centered(FONT, 130, f"SCORE {triple(ram, at.SCORE):07d}", SHADOW, 1)
    write_centered(FONT, 142, f"REACHED {STAGES[ram[at.LEVEL]].name}", (SLATE, BLACK), 1)


def draw_endless_over(ram: bytes) -> None:
    pyxel.cls(BLACK)
    write_centered(FONT, 72, "GAME OVER", (ROSE, BLACK), 2)
    write_centered(FONT, 98, "ENDLESS RUN", (STEEL, BLACK), 1)
    write_centered(FONT, 112, f"{word(ram, at.ENDLESS_CLEARED)} CLEARED", (GOLD, BROWN), 2)
    write_centered(FONT, 138, f"SCORE {triple(ram, at.SCORE):07d}", SHADOW, 1)
    write_centered(FONT, 150, f"TIME {stopwatch(triple(ram, at.TIMER))}", (SLATE, BLACK), 1)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // 30 % 2:
        write_centered(FONT, 166, "PRESS ENTER", SHADOW, 1)
