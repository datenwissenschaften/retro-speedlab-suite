import pyxel

from retrospeedlab.games.hailward import layout as at
from retrospeedlab.games.hailward.beam import Beam, covers
from retrospeedlab.games.hailward.draw import big_text, glow, sprite, tinted
from retrospeedlab.games.hailward.palette import AMBER, CLEAR_KEY, EMBER, FOAM, GULL, ICE, INK, LAMP, MIST, SLATE, STORM
from retrospeedlab.games.hailward.scene import draw_backdrop, draw_light, draw_shore, draw_weather
from retrospeedlab.games.hailward.sheet import FONT, spot
from retrospeedlab.games.hailward.stage import cleared
from retrospeedlab.games.hailward.trig import SINES, STEPS, direction
from retrospeedlab.games.hailward.tuning import HORIZON, HUD_HEIGHT, LANES, SCREEN_WIDTH, SPREADS
from retrospeedlab.games.hailward.village import ALL_LIT
from retrospeedlab.games.hailward.waves import CROWN_ROCK, GULLHAVEN, WAVES
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import ADVANCE, text_width, write, write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import HOOK_Y, LOGO_Y, TitleInk, draw_title_text

CENTER = SCREEN_WIDTH // 2
LOGO = "HAILWARD"
LOGO_SCALE = 4
HINT_Y = 226
NUMBER = 15
HOOK = "MELT THE HAIL. LIGHT THE BOATS HOME."
TITLE_INK = TitleInk(MIST, INK, AMBER)
BLINK = 32
TITLE_DROP = 22
WIN_DROP = 64
SWEEP_CENTER, SWEEP_REACH = -560, 520
TITLE_HAIL = ((96, 0), (150, 70), (200, 30), (124, 120), (232, 95), (176, 150))
HAIL_LOOP = 170
SPLIT_TOP, SPLIT_GAP = 64, 8
DAWN = ((16, STORM), (70, SLATE), (108, GULL), (132, AMBER))
SUN = (184, HORIZON, 16)
PORTRAIT = (202, 68)
PANEL_LEFT = 12


def sweep(clock: int) -> int:
    return SWEEP_CENTER + SINES[clock * 3 % STEPS] * SWEEP_REACH // 256


def draw_logo(beam: Beam) -> None:
    advance = ADVANCE * LOGO_SCALE
    left = CENTER - (len(LOGO) * advance - LOGO_SCALE) // 2
    for index, character in enumerate(LOGO):
        x = left + index * advance
        lit = covers(beam, x + advance // 2, LOGO_Y + 14 - TITLE_DROP, 6)
        big_text(x + advance // 2 - LOGO_SCALE // 2, LOGO_Y, character, (LAMP if lit else FOAM, INK), LOGO_SCALE)


def draw_title_hail(beam: Beam, clock: int) -> None:
    for x, phase in TITLE_HAIL:
        y = HUD_HEIGHT + (clock + phase) % HAIL_LOOP
        if covers(beam, x, y, 3):
            glow(x, y, 5, AMBER, 0.35)
            tinted("Hailstone", x - 2, y - 2, {ICE: AMBER, FOAM: LAMP})
        else:
            sprite("Hailstone", x - 2, y - 2)


def draw_title_boat(clock: int) -> None:
    x = 270 - clock // 3 % 200
    sprite("Smack", x - 10, LANES[1] - 14 + clock // 16 % 2)


def draw_title(ram: Memory) -> None:
    clock = word(ram, at.TITLE_CLOCK)
    angle = sweep(clock)
    dx, dy = direction(angle)
    beam = Beam(dx, dy, SPREADS[0], 1)
    pyxel.cls(INK)
    pyxel.camera(0, -TITLE_DROP)
    draw_backdrop(GULLHAVEN, clock, 0)
    draw_title_boat(clock)
    draw_light(angle, 0, 0, clock)
    draw_title_hail(beam, clock)
    draw_shore(GULLHAVEN, ALL_LIT, 0, True)
    draw_weather(GULLHAVEN, angle, 0, clock, 0)
    pyxel.camera()
    pyxel.rect(0, 0, SCREEN_WIDTH, TITLE_DROP + HUD_HEIGHT, INK)
    draw_logo(beam)
    pyxel.dither(0.6)
    pyxel.rect(0, HOOK_Y - 3, SCREEN_WIDTH, 13, INK)
    pyxel.dither(1.0)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), ram[at.FRAME], TITLE_INK)


def draw_dawn() -> None:
    for (top, color), (bottom, _) in zip(DAWN, (*DAWN[1:], (HORIZON, 0))):
        pyxel.rect(0, top, SCREEN_WIDTH, bottom - top, color)
        pyxel.dither(0.5)
        pyxel.rect(0, bottom - 6, SCREEN_WIDTH, 6, color)
        pyxel.dither(1.0)
    x, y, radius = SUN
    glow(x, y, radius + 12, LAMP, 0.3)
    pyxel.circ(x, y, radius, LAMP)


def split_line(ram: Memory, index: int) -> None:
    y = SPLIT_TOP + index * SPLIT_GAP
    write(FONT, 26, y, f"{index + 1} {WAVES[index].name}", MIST, 1)
    text = stopwatch(triple(ram, at.WAVE_SPLITS + index * at.SPLIT_SIZE))
    write(FONT, 186 - text_width(text, 1), y, text, FOAM, 1)


def draw_panel(top: int, height: int) -> None:
    pyxel.rect(PANEL_LEFT, top, SCREEN_WIDTH - 2 * PANEL_LEFT, height, INK)
    pyxel.rectb(PANEL_LEFT, top, SCREEN_WIDTH - 2 * PANEL_LEFT, height, AMBER)


def draw_morning(clock: int, mask: int, dawn: bool) -> None:
    pyxel.cls(INK)
    pyxel.camera(0, -WIN_DROP)
    draw_backdrop(CROWN_ROCK, clock, 0)
    if dawn:
        draw_dawn()
    draw_shore(CROWN_ROCK, mask, 0, not dawn)
    pyxel.camera()


def draw_win(ram: Memory) -> None:
    clock = ram[at.FRAME]
    draw_morning(clock, ALL_LIT, True)
    draw_panel(6, 130)
    write_centered(FONT, 12, "HAILWARD", (AMBER, INK), 1)
    big_text(CENTER, 24, stopwatch(triple(ram, at.TIMER)), (FOAM, STORM), 3)
    write_centered(FONT, 52, "MORNING, KEEPER. KETTLE'S ON.", (LAMP, INK), 1)
    for index in range(len(WAVES)):
        split_line(ram, index)
    stats = f"{word(ram, at.SAVED)} BOATS  {word(ram, at.MELTED)} MELTED  {ram[at.SUNK]} SUNK  {ram[at.RETRIES]} RELIT"
    write_centered(FONT, 126, stats, (GULL, INK), 1)
    placement = spot("Keeper with tea")
    pyxel.blt(*PORTRAIT, 0, placement.x, 0, placement.width, placement.height, CLEAR_KEY, 0, 2)
    if not ram[at.MODE_TIMER] and clock // BLINK % 2 == 0:
        write_centered(FONT, HINT_Y, "PRESS START", (FOAM, INK), 1)


def draw_over(ram: Memory) -> None:
    clock = ram[at.FRAME]
    draw_morning(clock, 0, False)
    draw_panel(14, 110)
    write_centered(FONT, 24, "LIGHTS OUT", (EMBER, INK), 2)
    write_centered(FONT, 48, "SQUALLS WEATHERED", (MIST, INK), 1)
    big_text(CENTER, 62, str(cleared(ram)), (LAMP, STORM), 3)
    write_centered(FONT, 94, f"BOATS {word(ram, at.SAVED)}  MELTED {word(ram, at.MELTED)}", (GULL, INK), 1)
    write_centered(FONT, 106, f"TIME {stopwatch(triple(ram, at.TIMER))}", (SLATE, INK), 1)
    if not ram[at.MODE_TIMER] and clock // BLINK % 2 == 0:
        write_centered(FONT, HINT_Y, "PRESS START", (FOAM, INK), 1)
